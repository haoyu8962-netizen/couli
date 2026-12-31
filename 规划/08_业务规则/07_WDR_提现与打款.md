# 08 业务规则 · 7. 提现与打款（BR-WDR）

返回 [README](README.md)（使用规则、术语表、规则索引）

## 7. 提现与打款（BR-WDR）

本节规定：提现入口与鉴权、收款账号（支付宝 / 银行卡 / 微信零钱）、劳务协议、校验顺序、限额、冻结、状态机与分录、自动到账与人工审核打款、审核风险标签、打款通道与结果判定、对账与文案。共 33 条（已确认 13、默认假设 17、待决策 0、待验证 3）。

原先写在这里的 53 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改，效力不变，其中有的仍在说明正文怎么读。新的说明不再写在开头，也不再加进附录（00 §8）。

### 7.1 规则一览

| 编号 | 规则 | 状态 | 影响面 |
| --- | --- | --- | --- |
| BR-WDR-01 | **提现入口与鉴权**<br>提现申请 `POST /v1/withdrawals` 与收款账号变更 `PUT /v1/me/payout-account` 只能由原生 App（iOS/Android/鸿蒙）发起，并且必须同时满足以下条件：access_token 有效；请求签名通过（`X-Timestamp` 与服务器时间差 ≤300 秒，`X-Nonce` 10 分钟内未用过，`X-Sign` 校验通过）；带 `Idempotency-Key`。收款账号变更另须带有效的 `step_up_token`；提现申请不要（负责人 2026-11-14 当面决定，用户已登录，BR-ID-08）。step_up_token 由短信二次验证签发，5 分钟有效，绑定 user_id + device_id + action。本条范围内 action 只有 payout_account_change，必须与所调接口一致。token 只能用一次：请求成功（收款账号已变更）时，在同一事务内把它的 jti 记为已用。`h5_token`（aud=h5）、JSBridge、Agent 工具一律不得调用这两个接口，也不得调用任何写钱包的接口。 | 默认假设 | POST /v1/withdrawals；PUT /v1/me/payout-account；step_up_token 签发与 jti 消费记录；h5_token 作用域；bridge.schema.json；Agent 工具注册表 CI 检查；Withdraw 页；AC-WDR-01 |
| BR-WDR-02 | **收款账号绑定与变更**<br>收款方式有三种：支付宝、本人银行卡（D12，负责人 2026-09-30）、微信零钱（负责人 2026-10-04；绑定方式及与本条的差异只在 BR-WDR-33 ② 维护）；对用户开放哪几种由 `withdraw.payout_methods` 配置（默认 {alipay, bank_card}，不含 wechat，按 D12；负责人 2026-10-01 确认两种都建，拍板第二批 FUND-03；对应花卷云「收款方式」，见细则）。每个会员同一时刻只有 1 个当前收款账号，`payout_method ∈ {alipay, bank_card, wechat}`。MVP 只提供绑定和换绑（含在两种方式之间切换），不提供解绑。绑定或换绑时有以下要求，①–⑤ 两种方式共用，下文“收款账号 HMAC”指支付宝的 alipay_hmac 或银行卡的 bank_card_hmac（微信零钱为 wechat_openid_hmac，BR-WDR-33 ②）。⓪ 新账号的收款账号 HMAC 命中黑名单（BR-ID-31）→ 44001。① 收款人姓名（支付宝 `payee_name`、银行卡户名，同存 payee_name）与实名姓名都先规范化，再逐字比较，必须相等，否则返回 30307。规范化步骤：NFKC；去掉首尾空白（含 U+3000、U+00A0）；把 ‘•’‘.’‘．’‘・’ 统一为 ‘·’（U+00B7）。数据库存规范化后的值。② 支付宝登录号、银行卡号加密存储，并计算 HMAC。当前有效绑定上 `(app_id, alipay_hmac)`、`(app_id, bank_card_hmac)` 各自唯一（部分唯一索引，WHERE is_current=true）；该账号已被其他会员当前绑定时返回 30308。③ 每次换绑必须带有效 step_up_token（action=payout_account_change）。④ 换绑成功且新账号（payout_method + 收款账号 HMAC）≠ 当前绑定时，才计 1 次变更；两种方式共用同一个计数。每个自然月（+08:00）的变更次数 ≤ `withdraw.payout_account_change_per_month`（默认 2）。首次绑定、失败的请求、提交同一个账号都不计次。超出上限返回 30303，且 `data.reason=payout_account_change_limit`。⑤ 提现单创建时快照收款人（payout_method、规范化姓名、账号密文、HMAC；银行卡另含开户行）；之后换绑不影响已创建的提现单。<br>⑥ 银行卡另有以下要求（按 9-30 拍板 D12，负责人 2026-10-01 确认，拍板第二批 FUND-03，见细则）：卡号只含数字、长度 12–19 位且通过 Luhn 校验，否则 20001（data.fields=[card_no]）；只支持本人名下借记卡，卡 BIN 识别为贷记卡或无法识别 → 20001（data.fields=[card_no]）；绑定时做银行卡三要素核验（实名姓名 + 身份证号 + 卡号），不一致 → 30307。⑦ 付费核验每用户每自然日有次数上限 `withdraw.payout_account_verify_per_day`（默认 3，后台可改）：调用供应商之前先原子预占当日额度，在途与结果未知的核验都占额度；在途记录有租约，结果未知的复核有期限，到期记终态，不会把同一账号一直挡住；核验结果与保存分开，后台复核不写收款账号，「一致」的结果在有效期内可复用；核验记录绑定发起它的幂等键，同一个键再次提交复用这次核验、不再收费（收尾核对后补）；预占、超限码、复核与额度是否退还见细则「核验次数上限」（功能对照 Q-12 默认，2026-10-03；负责人 2026-10-06 确认，额度是否退还待财务定）。 | 已确认 | payout_accounts（payout_method、alipay_logon_id_cipher、alipay_hmac、bank_card_no_cipher、bank_card_hmac、bank_name、card_bin、payee_name、is_current；两个部分唯一索引）；payout_account_changes（新表）；payout_account_verify_attempts（新表，核验预占与结果，绑定原请求的幂等键，2026-10-03）；配置 withdraw.payout_account_verify_per_day、withdraw.payout_account_verify_inflight_timeout_sec、withdraw.payout_account_verify_recheck_minutes、withdraw.payout_account_verify_reuse_hours；核验记录的接管与复核任务；withdrawals 收款人快照字段；realname.name 规范化存储；PUT /v1/me/payout-account；配置 withdraw.payout_account_change_per_month、withdraw.payout_methods；risk_flags：payee_prev_other_user；blocklist 命中校验（44001，BR-ID-31，含收款银行卡 HMAC）；卡 BIN 表与银行卡三要素核验；绑定收款账号页（支付宝 / 银行卡两种方式）；AC-WDR-02 |
| BR-WDR-03 | **申请校验顺序与错误码**<br>`POST /v1/withdrawals` 的判断顺序固定，命中第一条即返回：<br>前置（全局中间件）：access_token 与作用域；签名与防重放（10401）；参数格式（amount_fen 为正整数，否则返回 20001，并在 data.fields 列出出错字段）；缺少 Idempotency-Key（20001）。<br>⓪ 幂等查找（BR-WDR-07）：同 key、同请求体、已完成 → 原样返回首次响应；同 key、不同请求体 → 20901；同 key 仍在处理中 → 40901。<br>⓪a 客户端版本低于最低支持版本 → 10405，不写幂等结果（BR-ID-01 ④a，2026-10-03 功能对照 G-24；只是把全局判定顺序写到本条，提现规则不变）。<br>① `withdraw.enabled=off` → 30306（30306 只表示提现开关关闭）。`POST` 时本步紧接 ⓪a、先于 ③，BR-ID-01 其余平台阶段（含 ④ 的 30304）在 ③ 之后判定，rules 接口仍按本条顺序，见细则「提交接口的检查顺序」（编排裁定 D10-217、D10-233 ①，2026-10-23；推翻 D10-166 的「平台阶段（含 10003）先于本步」）。<br>②（2026-11-14 取消，编号保留不复用：提现申请不要二次验证，负责人当面决定，BR-WDR-01、BR-ID-08；原为「step-up → 10003」）。<br>③ risk_state=banned，或 appealing 且 prev_risk_state=banned → 10006。<br>③a 命中黑名单（BR-ID-31：手机号 HMAC、身份证 HMAC、收款账号 HMAC（支付宝、银行卡或微信零钱）、设备哈希任一命中；设备哈希指发起本次请求的设备，2026-11-02 代理经 Jev 判定，D10-571，0.99）→ 44001。<br>③b 账号有「待加验」标记、且当前设备不是已加验设备（旧手机号被二次放号时的提现加验，BR-WDR-01 细则；2026-10-06）→ 10010（2026-10-22 CT-26c，契约线建议、代理补全的默认），`data.method` 给出可用的加验方式。<br>④ 未实名 → 30304。<br>⑤ 未绑收款账号 → 30305。<br>⑥ 收款人姓名 ≠ 实名姓名（规范化后比较）→ 30307。<br>⑥a 未签署当前有效版本的劳务协议（BR-WDR-31）→ 10004，`data.consent_type=labor_agreement`。<br>⑦ 会员处于提现冻结（risk_state=frozen 或 appealing 且 prev_risk_state=frozen，或有生效的 withdraw_holds，含账务差异冻结 reason=ledger_mismatch，见 BR-WDR-05）→ 30303 reason=account_frozen。<br>⑧ available_fen &lt;0 → 30302。<br>⑨ 金额不合规 → 30303，本步内按 below_min → not_multiple → above_max → above_method_max（超过当前收款方式的单笔上限，BR-WDR-04，2026-10-04）→ net_too_small 取第一个命中的原因。<br>⑩ available_fen &lt; amount_fen → 30301。<br>⑪ 次数超限 → 30303，本步内按 daily_count → monthly_count → payee_daily_count → payee_daily_users 取第一个命中的原因。<br>⑫ 未成年月额度（BR-WDR-06）→ 30309。<br>⑬ 近 90 天自购门槛（开启时）→ 30303 reason=self_purchase_required。<br>⑭ 风控命中 → 不拒绝，按 BR-WDR-29 打 risk_flags；哪些标签使该单不得自动打款、转人工审核，按 BR-WDR-30 ⑫ 判定。<br>`GET /v1/withdrawals/rules` 复用同一个校验器，只要求 access_token 有效，跳过以下各项：前置中的签名与幂等，⓪、⓪a（只读接口不受最低支持版本拦截），以及 ⑨⑩⑫ 中与本次金额有关的比较。其余步骤按原顺序判断，返回：can_withdraw、首个阻断的 block_code 与 block_reason、max_withdrawable_fen、剩余次数、各项限制值。 | 默认假设 | POST /v1/withdrawals；GET /v1/withdrawals/rules 响应结构；全局鉴权与参数校验中间件；错误码表 规划/04 §7；/v1/dict 的 withdraw_reason 枚举；Withdraw 页错误提示；客服话术：提现失败原因；AC-WDR-03 |
| BR-WDR-04 | **金额与次数限制默认值**<br>提现金额与次数限制全部可配，默认值如下：单笔 amount_fen ≥ `withdraw.min_amount_fen`（默认 100 分，即 ¥1）；amount_fen % `withdraw.amount_step_fen` = 0（默认 100 分，即整元）；amount_fen ≤ `withdraw.max_amount_fen`（默认 500000 分，即 ¥5,000）；每个会员每自然日 ≤ `withdraw.daily_count_per_user`（默认 1）、每自然月 ≤ `withdraw.monthly_count_per_user`（默认 10）（拍板第二批 §8 ADD-06）；同一收款账号（按快照中的收款账号 HMAC：支付宝 alipay_hmac、银行卡 bank_card_hmac）每自然日被不同会员使用 ≤ `withdraw.payee_daily_distinct_users`（默认 1）；同一收款账号每自然日的提现申请次数（不分会员，按快照中的收款账号 HMAC）≤ `withdraw.payee_daily_count`（默认 2，占位值、上线前超管在后台填写，负责人 2026-10-01 确认，拍板第二批 §8 ADD-03；取值依据见私有材料）；可提现的会员等级 `withdraw.allowed_member_levels`（默认空，即不限；会员等级体系定义前只接受空值）。“0 表示不限”只适用于 daily_count_per_user、monthly_count_per_user、payee_daily_distinct_users、payee_daily_count。配置保存时校验：min_amount_fen ≥1；amount_step_fen ≥1；min_amount_fen ≤ max_amount_fen ≤ payout.single_cap_fen。计数口径：created_at 落在该自然日或自然月（00:00 +08:00 日切），且状态不属于 {REJECTED, FAILED} 的提现单；比较方式为“已有数 + 本次 ≤ 上限”。并发下计数一致由 BR-WDR-07 的锁保证。按收款方式的单笔上限 `withdraw.method_max_amount_fen.<payout_method>`（2026-10-04 新增）：amount_fen 超过当前收款方式的上限 → 30303 reason=above_method_max；取 0 表示该方式不另设上限、只受 max_amount_fen 约束；默认 alipay、bank_card 为 0，wechat 为 20000 分（¥200，BR-WDR-33 ④）。某种方式实际生效的申请上限 = 该值非 0 时取 min(该值, max_amount_fen)，为 0 时取 max_amount_fen。保存时校验：非 0 的值 ≥ min_amount_fen；每种方式实际生效的申请上限 ≤ 该方式通道的 payout 单笔上限（微信为 `payout.wechat.single_cap_fen`）；修改 max_amount_fen、本配置或通道单笔上限中的任何一个都重新做这项校验（第 2 轮评审后补）。以上默认值为开发期占位值，上线前由超管在后台填写，之后可随时修改、立即生效（拍板第二批 §8 ADD-03）。 | 已确认 | 配置 withdraw.min_amount_fen / amount_step_fen / max_amount_fen / daily_count_per_user / monthly_count_per_user / payee_daily_distinct_users / payee_daily_count / allowed_member_levels / level_limit_tip / self_purchase_90d.enabled / self_purchase_90d.min_fen 及保存时校验；withdrawals 索引 (user_id, created_at)、(payee_hmac, created_at)；GET /v1/withdrawals/rules；Withdraw 页金额输入与提示；后台 提现设置；AC-WDR-03 |
| BR-WDR-05 | **提现阻断：负余额与冻结**<br>“提现阻断”指以下任一情况：risk_state ∈ {frozen, banned, appealing}（appealing 按 appeals.prev_risk_state 取 frozen 或 banned 的效果，BR-ID-36；订单申诉只标记该订单申诉中、不改 risk_state，不构成阻断，拍板第二批 OPS-07）；存在生效的提现冻结记录（withdraw_holds）；available_fen &lt; 0。<br>申请时（BR-WDR-03）：banned 或 appealing(prev=banned) → 10006；frozen、appealing(prev=frozen) 或有生效冻结 → 30303 reason=account_frozen；余额为负 → 30302（BR-FUND-11，拍板第二批 §8 ADD-06）。<br>已存在的非终态单按阻断来源分两类处理：<br>(a) 负余额（本款是负余额处理非终态提现单的唯一维护处，BR-FUND-21 只保留编号指向本款）：W2、W4、W8 的守卫在锁定余额行的同一事务内检查“available_fen ≥ 0”；扣回或负向调整使 available 由 ≥0 变为 &lt;0 的事务内入队领域事件 account.went_negative，提现模块消费后立即处理（事件只加快处理，守卫是硬约束）。该用户 PENDING_REVIEW、APPROVED 且没有任何 kind=transfer 尝试记录的单，由系统执行 W3（reject_reason_code=NEGATIVE_BALANCE，BR-WDR-10），写 WITHDRAW_RETURN，冻结额退回 available 抵扣负数（拍板第二批 §8 ADD-06）。已有转账尝试记录的 APPROVED 单（经 W9 退回）不自动驳回，置 blocked_reason=NEGATIVE_BALANCE 并告警，由财务按 BR-WDR-10 处理；余额恢复 ≥0 后自动清空。PAYING 且尚未发出转账的单在 payout 复核（BR-WDR-13 ③）走 W9（hold_reason=member_blocked），回到 APPROVED 后立即按本款处理：payout 复核因会员阻断走 W9 时，在同一事务内入队一次负余额处理任务（与 account.went_negative 同一个消费者），消费者每次都在锁内重验当前余额，仍为负才处理，已回正则只做清理；已发出转账的 PAYING 单照常查询与完成。使 available_fen 由负变为不为负的那笔记账事务（即清空 negative_since 的同一事务，BR-FUND-12）内，清空该用户提现单上的 blocked_reason=NEGATIVE_BALANCE。<br>(b) 风控冻结（risk_state ∈ {frozen, banned, appealing}）与 withdraw_holds：不自动改变单据状态。W2 审核通过与 W3 驳回不受影响。EXECUTE（BR-WDR-12）与 W8 手动成功（BR-WDR-16）遇到阻断时拒绝。payout 复核遇到阻断时走 W9，hold_reason=member_blocked。<br>提现冻结只记在 withdraw_holds 表（唯一冻结记录；不使用 users.withdraw_blocked_reason），字段：user_id、reason ∈ {manual, recon_diff, ledger_mismatch, manual_failed_watch}、source_ref、created_by、created_at、hold_until（可空）、released_at、released_by。一条记录在 released_at 为空、且 hold_until 为空或 > now 时生效。多个原因可以叠加，逐条解除。新增和解除都记审计，且与 BR-WDR-07 一样先锁 users 行。不设账户级冻结。R2 与日终校验只追加 withdraw_holds，不改 risk_state。 | 已确认 | account_balances；users.risk_state；withdraw_holds（新表，reason 含 ledger_mismatch）；withdrawals.blocked_reason；事件 account.went_negative 消费者；W2 / W4 / W8 守卫；reject_reason_code NEGATIVE_BALANCE；POST /v1/withdrawals；后台审核列表 blocked 标识；后台批次执行结果；payout 进程复核；后台 冻结/解冻操作（权限点：人工新增与解除 risk.freeze，差错单关闭时随单解除 fund.recon，规划/04 §11.2；2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.45，规划/12 §9 W-06）；推送「提现未通过」；客服话术：余额为负为何不能提现；AC-WDR-03 |
| BR-WDR-06 | **未成年人提现限制**<br>本条是未成年人提现限额、计数口径与错误码的唯一维护处；年龄计算、满 18 周岁时刻 adult_at（由 realname.birth_date 推导，BR-ID-25）与识别时点只在 BR-ID-26 维护，本条调用同一推导函数。申请时刻 now &lt; adult_at 即为未成年；未满 14 周岁不能实名（BR-ID-26），因此在 ④ 即被拦截（30304）。已实名且未满 18 周岁时（拍板第二批 §8 ADD-06：提现整体受月额度约束，不区分收入来源）：<br>① 本自然月已申请额 + 本次 amount_fen 必须 ≤ `withdraw.minor_monthly_cap_fen`（默认 20000 分，即 ¥200；开发期占位值，上线前超管在后台填写，ADD-03），否则 30309，`data.remaining_fen` = max(0, 上限 − 本自然月已申请额)。本自然月已申请额 = 该用户 created_at 落在当前 +08:00 自然月内、status ∉ {REJECTED, FAILED}（即 PENDING_REVIEW、APPROVED、PAYING、PAID_API、PAID_MANUAL）的提现单 amount_fen 合计。<br>② 该配置为 0 时，等同于未满 18 周岁一律禁提。<br>③ ① 的复核按 BR-WDR-07 在同一事务、同一组锁（users 行 → 余额行）内与建单、写 WITHDRAW_FREEZE 一起完成，不另加锁。<br>满 18 周岁时刻起本条限制自动失效，无需人工操作。 | 已确认 | 配置 withdraw.minor_monthly_cap_fen；realname.birth_date（加密，替代 birth_year；adult_at 由其推导）；POST /v1/withdrawals（30309）；GET /v1/withdrawals/rules；Withdraw 页未成年提示；用户协议未成年条款；AC-WDR-03 |
| BR-WDR-07 | **提现单创建、并发锁与幂等**<br>校验通过后，在同一个数据库事务内按固定顺序加锁并复核：① `SELECT … FROM users WHERE id=? FOR UPDATE`；② 对该会员的 account_balances 行（每用户一行，BR-FUND-13）`FOR UPDATE`；③ `pg_advisory_xact_lock(hashtext(app_id\|\|':'\|\|payee_hmac))`（快照中的收款账号 HMAC，支付宝为 alipay_hmac、银行卡为 bank_card_hmac）；④ 在锁内重新执行 BR-WDR-03 的 ⑤⑥⑦⑧⑩⑪⑫（⑤⑥ 在锁内重读当前收款账号与实名、重取收款人快照，重取的账号（HMAC 与收款方式）与 ③ 所锁的不同时整笔回滚、从 ① 起重跑，最多重跑 2 次（共 3 遍）；第 3 遍仍不同返回 50001，不建单、不冻结、不写幂等成功结果（D10-3590）；BR-WDR-03 ⑥ 比对收款人姓名时实名已失效（无当前实名）按 30304 拒绝，实名有效但姓名不一致才是 30307（D10-3594）；挡住实名更正已使收款账号失效后、锁外排队的申请仍带旧账号与旧姓名建单，BR-ID-25 细则「实名更正」，2026-10-23 couli #178 r3，编排裁定 D10-192）；⑤ 计算 fee_fen（BR-WDR-19）、tax_fen（BR-WDR-20），`net_fen = amount_fen − fee_fen − tax_fen`；⑥ 插入提现单（PENDING_REVIEW）；⑦ 写 `WITHDRAW_FREEZE` 凭证（BR-WDR-09）；⑧ 写幂等结果（该 key 已有作废记录时整笔回滚，返回 20903，BR-ID-10 细则「敏感操作的幂等键」）。凡是会修改一个会员余额行或其提现冻结的写操作（包括 BR-FUND 扣回、BR-WDR-05 冻结），都必须先锁 users 行，再锁余额行，避免死锁。<br>幂等沿用 规划/04 的 `idempotency_keys`，唯一键 (app_id, user_id, method, path, key)：<br>- 在签名校验之后、BR-WDR-03 ① 之前查找（⓪）。<br>- 请求体哈希 = sha256(键名排序、无空白的规范化 JSON)；请求体含姓名、证件号、银行卡号、收款账号等个人敏感信息的幂等操作（如实名提交、收款账号绑定）改用带密钥摘要 HMAC-SHA256（密钥同 FieldCrypto 盲索引，按密钥版本记录），防止库内摘要被穷举还原（2026-10-19，身份线 B1-01zzf；不含个人敏感信息的操作仍用 sha256）。<br>- 同 key、同哈希、已完成 → 原样返回首次响应（包括业务错误）；同 key、不同哈希 → 20901；同 key 的首个请求还没完成 → 40901；同 key 已作废 → 20903，不比较哈希、不执行业务（作废只用于结果未知的 key，BR-ID-10 细则「敏感操作的幂等键」）。<br>- 成功和 3xxxx 业务错误写入幂等结果；1xxxx、2xxxx 不写。缺少 Idempotency-Key → 20001。<br>- `POST /v1/withdrawals` 与 `PUT /v1/me/payout-account` 的幂等记录不按 30 天清理，保留期 ≥ 提现单保留期。<br>`out_biz_no` 在插入提现单时生成，`(app_id, out_biz_no)` 唯一，之后任何代码和 SQL 都不得修改（数据库触发器拒绝对该列的 UPDATE）。 | 默认假设 | withdrawals（out_biz_no 唯一及禁止 UPDATE 的触发器、net_fen、fee_rule_id、tax_rule_version、income_type）；idempotency_keys 保留策略；users 行锁、account_balances 行锁顺序；BR-FUND 扣回的锁顺序；ledger_vouchers / ledger_entries；POST /v1/withdrawals；AC-WDR-04；SM-WDR-W1 |
| BR-WDR-08 | **提现状态机**<br>提现状态只有 7 个：PENDING_REVIEW、APPROVED、REJECTED、PAYING、PAID_API、PAID_MANUAL、FAILED。终态为 REJECTED、PAID_API、PAID_MANUAL、FAILED；进入终态后，状态与金额都不得再改。状态迁移只允许下表 W1–W11（W11 为负责人 2026-10-03 资金规则对齐决-08 选 A 新增）。每次迁移用 `UPDATE … WHERE id=? AND status=?` 做比较并交换（CAS）；影响 0 行即视为并发冲突，不写任何分录，后台接口返回 20902（状态已变化，请刷新后重试；`data.resource=withdrawal`）。needs_manual=true 的单只能经 W10 结束。W2（APPROVE）与 W4（EXECUTE）可由系统按自动到账规则组执行（actor=system:auto_payout，BR-WDR-30），守卫与人工执行相同，不新增状态。后台提现列表的展示状态（对照花卷云「会员提现管理」：等待审核并显示原因、审核驳回、手动成功、自动成功（系统自动 / 审核自动）、打款中、提现失败）由 status + review_mode + auto_decision / hold_reason 推导，映射见细则，同样不新增状态。微信零钱单在 PAYING 期间另记通道子状态（withdrawals.channel_state，如等用户确认），只细分 PAYING，不新增提现状态与迁移（BR-WDR-33 ⑤，2026-10-04）。 | 默认假设 | withdrawals.status 枚举、execute_seq、hold_reason、hold_at、blocked_reason、review_mode；W11 事件 CHANNEL_SUCCESS_PROVEN 与开关 payout.proven_success_writeoff.enabled；specs/state-machines/withdrawal.yaml；后台 withdrawals / payout-batches 接口；后台提现列表展示状态与快捷筛选（所有 / 待审 / 驳回 / 手动 / 自动）；错误码 20902（data.resource=withdrawal）；SM-WDR-W1…W11；AC-WDR-05 |
| BR-WDR-09 | **各状态的资金分录**<br>本条是提现分录模板（记账时点、ledger_type、借贷科目）的唯一维护处；frozen 子户性质、不设在途科目、风控冻结不移动资金、不变量 frozen = Σ 非终态提现单见 BR-FUND-14。<br>用户申请提现后，冻结金额一直留在 `USER_BALANCE.frozen`，直到单据进入终态；EXECUTE（W4）时不写任何分录。分录只在以下时点写，并与状态迁移在同一事务内完成：<br>- W1（APPLY，进入 PENDING_REVIEW）：写 WITHDRAW_FREEZE（available −amount，frozen +amount）。<br>- W3（驳回，含系统驳回 NEGATIVE_BALANCE）、W6（通道明确失败）、W10 判 FAILED：写 WITHDRAW_RETURN（frozen −amount，available +amount）。<br>- W5（通道成功 → PAID_API）、W8（手动成功录入并确认 → PAID_MANUAL，BR-WDR-16）、W10 判 PAID_API、W11（付款方侧失败而通道已成功，凭证据核销为 PAID_API，BR-WDR-08）：写一张凭证，含 WITHDRAW_PAID（借 USER_BALANCE.frozen net_fen，贷 CASH_ALIPAY）、WITHDRAW_FEE（借 USER_BALANCE.frozen fee_fen，贷 FEE_INCOME）、TAX_WITHHOLD（借 USER_BALANCE.frozen tax_fen，贷 TAX_PAYABLE）。金额为 0 的分录不写，三者合计必须等于 amount_fen。微信零钱通道成功时贷方科目为 CASH_WECHAT（BR-WDR-33 ⑨，2026-10-04）。<br>- W2、W4、W7、W9：不写分录。 | 默认假设 | ledger_entries / ledger_vouchers；account_balances.frozen_fen；账务不变量 SQL（`db/invariants/ledger/*.sql`）；specs/ledger-rules.md；钱包页“冻结中”金额；SM-WDR-W1…W11；AC-WDR-05 |
| BR-WDR-10 | **审核与驳回**<br>提现单先经自动到账规则组判定（BR-WDR-30）：判为自动的，由系统执行 W2 并自动执行打款；未命中自动规则、命中风控标签或自动执行前置未通过的，留在人工审核，按本条执行。系统不会自动驳回。人工 APPROVE（W2）与 REJECT（W3）只能由超管或被勾选提现审核权限的账号执行（拍板第二批 §8 ADD-04），执行前须通过后台二次验证（sudo，窗口内不重问，BR-ID-34）。APPROVE 写 reviewer_id、reviewed_at；会员处于风控冻结或有生效 withdraw_holds 时也可以审核通过，余额为负或 blocked_reason 非空时不得审核通过（BR-WDR-05）。REJECT 必须选择原因码 `reject_reason_code`（人工可选：RISK_SUSPECT、ORDER_ABNORMAL、PAYEE_INFO_INVALID、USER_REQUEST、OTHER；系统专用：NEGATIVE_BALANCE），可以填写内部备注；NEGATIVE_BALANCE 只由系统按 BR-WDR-05 (a) 写入（操作人记 system，不需 step-up，记审计），人工不可选；用户只看到原因码对应的文案，看不到内部备注。从 APPROVED 驳回时：该单存在 result ∈ {pending, success, unknown} 的转账尝试时，拒绝驳回，只能走 BR-WDR-15；只有 result=fail 尝试的单可由驳回人一人 step-up 驳回（拍板第二批 §8 ADD-05）。驳回在同一事务内写 WITHDRAW_RETURN 并入队通知任务，提交后发通知。MVP 用户不能自行撤销提现；需要撤销时经企业微信联系客服，由有提现审核权限的账号在提现审核页以 USER_REQUEST 驳回，原因说明必填（拍板第二批 FUND-20；客服工单已取消，负责人 2026-10-04 确认，docs/changes/20261004-后台设计稿拍板.md §2）。 | 默认假设 | withdrawals.reviewer_id、reviewed_at、reject_reason_code、reject_note、risk_flags、review_mode、auto_decision（删除 reject_confirmed_by）；后台 withdrawals 审核接口与页面（展示自动判定结果与转人工原因）；通知模板：提现未通过；客服话术：如何撤销提现；AC-ADM-07；SM-WDR-W2、W3 |
| BR-WDR-11 | **操作权限与批次归属**<br>提现审核（W2 / W3）、执行打款（W4，含批量）、手动成功录入与确认（W8）、24 小时未知处置（W10）都由超管或被勾选对应权限点的后台账号完成，一人即可完成整个流程，全程写审计日志；二次验证按 BR-ID-34 三档——提现审核为 sudo、执行打款为 strict，手动成功录入与确认、24 小时未知处置不做（2026-11-23）；不要求执行人 ≠ 审核人、录入人 ≠ 确认人，不设批次第二人批准（拍板第二批 §8 ADD-04、ADD-05）。一张 APPROVED 单同一时刻只挂在一个批次上（withdrawals.batch_id）；批次的每个成员都有了执行结果（进入 PAYING、跳过、受阻、已移出）即为已完成（换批次见 BR-WDR-12）。所有校验都在服务端执行，界面按权限点隐藏按钮只是辅助。自动到账路径（审核与执行均为系统）的风险控制见 BR-WDR-30。 | 已确认 | withdrawals.reviewer_id、executor_id、manual_entry_by、manual_confirm_by（只记录，不做互斥校验）；后台权限点（规划/04 §11.2：提现审核 withdraw.review、执行打款 payout.execute（含 24 小时未知处置，2026-10-06）、线下打款补录 payout.manual_entry）；后台 payout-batches 执行；audit_logs；上线检查清单；AC-ADM-07（删除 payout_batches.approver_id、approved_at、approved_member_ids、approved_total_fen 与配置 payout.second_approval_single_fen / second_approval_batch_fen） |
| BR-WDR-12 | **批次执行**<br>批次只是一组 APPROVED 提现单的集合（一张单同一时刻只挂在一个批次上，见 BR-WDR-11），不影响单据状态。人工组建批次时勾选的 APPROVED 单如果已挂在别的批次上（自动批次里执行受阻的单、经 W9 退回的单），在同一事务内以 CAS（status=APPROVED 且 batch_id=原批次）改挂到新批次，原批次的成员明细记「已移出」并保留；review_mode 不变，仍表示审核方式，执行方式看所在批次的 kind。EXECUTE 分三步：<br>① 批次级前置检查，任一不满足则整批拒绝：`payout.enabled=on`；`payout.queue_paused=false`。<br>② 逐单判断：状态仍为 APPROVED；会员没有提现阻断（BR-WDR-05）；该单没有任何 kind=transfer 的 payout_attempts 记录；该单快照收款方式对应的通道已开通（`payout.channel_enabled.<channel>`=on，BR-WDR-32）。通过的单组成本次可执行集合。<br>③ 对可执行集合做水位检查（BR-WDR-18），不满足则整批拒绝，不迁移任何单。<br>检查通过后，每单以 CAS 迁到 PAYING，写 executor_id、batch_id、executed_at，execute_seq +1。同一事务内为每单入队一个 payout 任务（事务提交后才可被取走），jobId = `{withdrawal_id}:{execute_seq}`（实现用队列的去重键）。未通过的单保持 APPROVED，并在结果中列出原因。重复点击执行靠状态 CAS 去重：已经是 PAYING 或终态的单不再投递。自动到账的单由系统为每单建 1 个 kind=auto 批次并按同样的 ①–③ 执行（BR-WDR-30）；任一步不满足时该单留在 APPROVED，转人工批次执行。后台【批量自动打款】（对应花卷云同名操作）即对勾选的 APPROVED 单组建 kind=manual 批次并按本条 EXECUTE，逐单结果写入列表「执行结果」列；勾选中的 PENDING_REVIEW 单不在本操作中审核（见细则）。 | 默认假设 | payout_batches（kind ∈ {manual, auto}）与成员明细（批次、提现单、结果、原因、移入的批次）；后台提现列表【批量自动打款】与「执行结果」列；withdrawals.executor_id、batch_id、executed_at、execute_seq；payout 队列 jobId；同事务入队的任务；后台 payout-batches 执行接口与页面；AC-WDR-06；SM-WDR-W4 |
| BR-WDR-13 | **payout 进程与打款前复核**<br>只有 payout 进程能读取打款通道密钥（支付宝应用私钥；银行卡通道密钥，BR-WDR-32；KMS，仅 prod）。该进程没有公网入站；出站只允许访问已启用通道的网关、PG 与 KMS 的内网地址（KMS 一项负责人 2026-12-17 加，用于读打款通道密钥与解字段密钥；通道关闭后仍有已发出转账的在途单时，保留该通道的出站直到这些单结束，BR-WDR-33 ①）（开关直读 PG，不连 Redis；ADR-0001 §4.2 第 20 项）；固定 1 个实例，转账队列 concurrency=1。非 prod 环境只能走通道沙箱或 dry-run。`PAYOUT_MODE` 默认 dry_run，改为 live 只能由人经生产发布完成。<br>处理每个转账任务的步骤：<br>① 单据状态 ≠ PAYING，或任务的 execute_seq ≠ 单据当前的 execute_seq → 直接结束。<br>② 该单已存在任何 kind=transfer 的尝试记录 → 不转账，转入查询（BR-WDR-14）。<br>③ 在 `pg_advisory_xact_lock('payout_daily')` 内按顺序复核，任一不满足即走 W9 回到 APPROVED，并写 hold_reason：payout_disabled（payout.enabled=off）→ queue_paused → channel_disabled → member_blocked（BR-WDR-05）→ single_cap（net_fen > payout.single_cap_fen）→ daily_cap（当日已发出合计 + 本单 net > payout.daily_cap_fen）。这里不复核水位，水位只在 EXECUTE 时检查（BR-WDR-18）。<br>④ 在同一把锁内写 payout_attempts（kind=transfer，result=pending）并提交，之后才发起转账（先记后发）。<br>⑤ 转账请求超时时间为 10 秒。<br>转账任务 attempts=1，队列不得自动重试转账。W9 时清空 executor_id、executed_at，保留 batch_id，写 hold_reason 和 hold_at。hold_reason 完整枚举：payout_disabled、queue_paused、channel_disabled（该单所属通道的开关为 off 或该通道暂停；2026-10-04，BR-WDR-33 ①）、member_blocked、single_cap、daily_cap、payer_side_after_transfer（BR-WDR-17）。 | 默认假设 | payout 进程与部署（ECS、安全组、RAM、KMS、队列 concurrency）；payout_attempts（result 枚举增加 pending）；配置 payout.single_cap_fen / daily_cap_fen、PAYOUT_MODE；withdrawals.hold_reason、hold_at、execute_seq；B2-06 验收用例；SM-WDR-W9；实现上 payout 进程不连 Redis，开关直读 PG 配置表，出站只剩通道网关、PG 与 KMS 内网地址（ADR-0001 §4.2 第 20 项） |
| BR-WDR-14 | **打款结果判定与只查不重提**<br>转账或查询的结果按 BR-WDR-28 的清单判定：成功 → W5（PAID_API，记 channel_order_id 与 paid_at）；明确失败 → W6（FAILED）；付款方侧失败 → W9 + 暂停队列（BR-WDR-17）。不在清单内的情况一律视为结果未知，包括：超时、网络错误、HTTP 5xx、SYSTEM_ERROR、未列入清单的码或状态、查询返回“订单不存在”或处理中。结果未知时单据保持 PAYING，以首次转账尝试时间 T 为基准，在 T+1 分、+5 分、+30 分、+2 小时各查询一次，之后每 2 小时查询一次。到 T+24 小时仍未知，则置 needs_manual=true、告警，并停止自动查询；此后只能经 BR-WDR-15（W10）结束。任何情况下，系统都不得自动再次调用转账接口，也不得换新的 out_biz_no 重打。微信零钱单的「等用户确认」「撤销中」是已知的中间状态，不算结果未知，不按本条的 T+24 小时计时，时限与撤销见 BR-WDR-33 ⑥（2026-10-04）。 | 已确认 | payout 进程查询调度；配置 payout.query_schedule；withdrawals.fail_code、channel_order_id、paid_at、needs_manual；W10 处置页【立即查询】；通知模板：提现成功/失败；SM-WDR-W5…W7；AC-WDR-07 |
| BR-WDR-15 | **24 小时未知人工处置**<br>needs_manual=true 的 PAYING 单只能通过 W10 结束。处置人必须上传支付宝侧凭证，可以是查询接口返回的 JSON（处置页【立即查询】的结果），或含该 out_biz_no 的支付宝账务明细或账单行。然后由超管或被勾选执行打款权限点（`payout.execute`，规划/04 §11.2；24 小时未知处置不另设权限点，2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.73，规划/12 §9 W-06）的账号确认，一人即可完成（拍板第二批 §8 ADD-05；2026-11-23 起不做二次验证，BR-ID-34）。<br>- 凭证显示已成功 → PAID_API，按 BR-WDR-09 记成功分录。<br>- 只有同时满足以下三点才可判 FAILED：距 T 已 ≥24 小时；T 当日及次日的支付宝账单都已下载，且都没有该 out_biz_no；最近一次查询为“订单不存在”。判 FAILED 时写 WITHDRAW_RETURN，并在同一事务内为该会员新增 withdraw_holds（reason=manual_failed_watch，hold_until = 判定时刻 + `withdraw.manual_failed_hold_days` 天，默认 7 天）。<br>needs_manual 单不得转 PAID_MANUAL，也不得重发转账。微信零钱单 W10 的凭证与判 FAILED 的条件见 BR-WDR-33 ⑧（2026-10-04）。 | 默认假设 | withdrawals.needs_manual、manual_resolution、resolver_ids、proof_file；withdraw_holds（manual_failed_watch）；配置 withdraw.manual_failed_hold_days；后台 needs_manual 处置页；文件存储（凭证）；audit_logs；SM-WDR-W10 |
| BR-WDR-16 | **手动成功（线下打款）**<br>PAID_MANUAL 只能从 APPROVED 进入（W8），守卫如下：该单不存在 result ∈ {pending, success, unknown} 的转账尝试记录；会员没有提现阻断（BR-WDR-05）；由超管或被勾选线下打款补录权限的账号录入并确认，录入人、确认人与审核人可为同一人，录入与确认可在同一次提交中完成（拍板第二批 §8 ADD-05；2026-11-23 起都不做二次验证，BR-ID-34）。录入时必填：通道流水号（支付宝流水号或银行转账流水号，按单据快照的收款方式；`(app_id, channel_order_id)` 唯一，同一个流水号不得用于两张单）、实付时间、实付金额，实付金额必须 = net_fen。成功后按 BR-WDR-09 写成功分录、更新 tax_ytd、通知用户。手动成功与接口打款的互斥由状态 CAS 保证：EXECUTE 与 MANUAL_PAID 都要求 status=APPROVED，先提交的一方生效。后台【批量手动打款】（对应花卷云同名操作）是本条的批量录入：逐单仍须满足上述守卫与必填项，逐单 CAS，逐单结果写入列表「执行结果」列（见细则）。微信零钱单不开放 W8（BR-WDR-33 ⑧，2026-10-04）。 | 默认假设 | withdrawals.channel_order_id 唯一约束、manual_entry_by、manual_confirm_by；后台 手动成功录入/确认页（含批量手动打款与流水号批量导入）；R2 对账匹配规则；SM-WDR-W8 |
| BR-WDR-17 | **开关、权限与付款方异常**<br>`withdraw.enabled=off` 时，新申请返回 30306，已有单不受影响。<br>`payout.enabled=off` 时：EXECUTE 整批拒绝，APPROVED 单保持原状；已投递但还没发出转账的任务，在复核时走 W9（payout_disabled）；已发出转账的 PAYING 单继续查询，查询不会因开关而暂停。<br>转账返回 payer_side_codes 清单内的码时（BR-WDR-28，验证前清单为空）：该单走 W9 回到 APPROVED，hold_reason=payer_side_after_transfer，不退回用户余额；系统置 `payout.queue_paused=true` 并告警。这类单已有转账记录，在 BR-WDR-22 ④ 验证为“同一 out_biz_no 重提幂等”并经负责人批准之前，不得再次执行（BR-WDR-12），只能走 W8 手动成功，或 W3 驳回（BR-WDR-10）；执行 W3、W8 之前，该单最近一次查询的结果必须是「订单不存在」或清单内的明确失败，查询成功的走 W11（BR-WDR-08），查询结果未知的不得处理（负责人 2026-10-03 资金规则对齐决-08 选 A；开关 payout.proven_success_writeoff.enabled，默认 on）。<br>权限（拍板第二批 §8 ADD-04、ADD-05）：本条开关与 withdraw.\*、payout.\*、tax.\* 的阈值与清单（包括 single_cap_fen、daily_cap_fen、watermark_\*、BR-WDR-28 的三份清单）由超管或被勾选对应权限点的账号修改，一人即生效，写审计并告警；二次验证按 BR-ID-34：只有 withdraw.auto_payout.enabled、自动到账的六个上限与打款单笔 / 单日上限（single_cap_fen、daily_cap_fen，含微信通道另配的两项）为 strict，其余开关、阈值与清单不做（2026-11-23）；withdraw.auto_payout.enabled 的开启另需负责人确认（BR-WDR-30），关闭属安全方向、有权限者即可；BR-WDR-28 的清单还需负责人确认。 | 默认假设 | 配置 withdraw.enabled、payout.enabled、payout.queue_paused、payout.proven_success_writeoff.enabled（W11 与 W3、W8 先查询守卫，BR-WDR-08）（删除 withdraw.account_enabled.SELF / PROMO）；kill-switches 后台与配置变更（权限点、审计；自动到账开关与上限为 strict 二次验证）；payout 进程；告警规则；SM-WDR-W9 |
| BR-WDR-18 | **垫资水位与打款限额**<br>每小时整点计算两个量：企业支付宝可用余额 W（取数时刻记为 t_W；由打款进程定时向通道查询后自动写入，查不到时财务可手工录入，见细则「W 的自动取数」），以及未来 3 日预计提现 P = 近 7 个完整自然日（不含当日，+08:00）提现申请 amount_fen 的日均值 × 3（不含 REJECTED）。W &lt; 1.5P 时告警财务。<br>水位只在 EXECUTE 时检查（多通道时按通道分别取 W、P 并分组计算，混通道批次中某通道不满足 ①②③ 任一项只拦该通道，见细则「多通道的 W」，编排裁定 D10-285、D10-288、D10-290）。以下任一情况都整批拒绝、不迁移任何单，并提示“可用水位不足或数据过期，请拆分批次或刷新”，不做部分执行（混通道批次按通道分别拦除外，见细则）：<br>① W &lt; P；<br>② t_W 距今超过 2 小时；<br>③ Σ(本次将迁到 PAYING 的单的 net_fen) + Σ(status=PAYING 的单的 net_fen) + Σ(t_W 之后到达 PAID_API / PAID_MANUAL 的单的 net_fen) > W × `payout.watermark_usable_bp` / 10000（默认 9000）。<br>已进入 PAYING 的单不再按水位复核（BR-WDR-13 ③）。<br>payout 进程内的限额：单笔 net_fen ≤ `payout.single_cap_fen`（默认 500000 分）；当日已发出合计 ≤ `payout.daily_cap_fen` = 通道日限额 × 80%。 | 默认假设 | 配置 payout.single_cap_fen / daily_cap_fen / watermark_usable_bp / watermark_\*；watermark 定时任务（每小时）；后台 水位看板与手工录入；EXECUTE 接口；告警规则；AC-WDR-06 |
| BR-WDR-19 | **提现手续费**<br>MVP 所有提现的 `fee_fen = 0`。`fee_rules` 表按“通道 × 金额区间 × 会员等级 × 活跃度”建全字段，但 MVP 计算器只支持“比例 ratio_bp 或固定金额 fixed_fen”，其余维度必须为空，否则保存配置时拒绝。同一时刻只能有 1 条生效规则（effective_from ≤ now &lt; effective_to，区间不得重叠，保存时校验）；ratio_bp 与 fixed_fen 必须恰好一个非空。计算方式：fee_fen = fixed_fen，或 round_half_up(amount_fen × ratio_bp / 10000)，且 0 ≤ fee_fen &lt; amount_fen。手续费在申请时计算，并与 fee_rule_id 一起固化到提现单。 | 已确认 | fee_rules 表（effective_from、effective_to 与保存校验）；withdrawals.fee_fen、fee_rule_id；后台 费率配置；提现确认页手续费展示 |
| BR-WDR-20 | **税额计算与年度台账**<br>凡佣金收入（自购返利、分享收益、直推分佣、间推分佣）一律按推广服务所得（劳务报酬）处理，所得类型统一为 SERVICE_FEE（负责人 2026-09-30 补充：自购也属于推广，有佣金的都属于推广）。用户只有一个余额（BR-FUND-13，拍板第二批 §8 ADD-06），全部提现单 income_type 为 SERVICE_FEE，SELF_REBATE 不再使用。INCIDENTAL（活动奖励）放 P1。每类所得的计税方法 `tax.<income_type>.method ∈ {none, flat_rate, cumulative}` 与税率全部配置化，代码中不得硬编码税率。tax_fen 在申请时计算，并与 tax_rule_version 一起固化；四舍五入到分，tax_fen ≥ 0。计税年度取提现单 created_at 的 +08:00 自然年。累计方法下：本次税额 = max(0, 应扣(本年已到账累计收入 + 同年度在途同类申请额 + 本次 amount) − 本年已扣累计 − 同年度在途同类税额)；“同类”按 income_type 判断，因此全部佣金提现合并累计。`tax_ytd(user_id, year, income_type, cum_income_fen, cum_withheld_fen, continuous_months)` 只在 PAID_API / PAID_MANUAL 时累加，year 取该单 created_at 的年份，cum_income 加 amount_fen；驳回与失败不累加。税率表生效前 tax.SERVICE_FEE.method=none（tax_fen 记 0、tax_ytd 照常累加），照常可提现（拍板第二批 FUND-04）。 | 已确认 | 配置 tax.\*（tax.SERVICE_FEE.\*；tax.income_type_map 中佣金类流水均映射 SERVICE_FEE）；tax_ytd 表；withdrawals.tax_fen、income_type、tax_rule_version；ledger TAX_WITHHOLD / TAX_PAYABLE；提现确认页“预计到账 = 金额 − 手续费 − 代扣税”；B2-08；开发任务拆解 BF-12 算例验收 |
| BR-WDR-21 | **涉税导出与报送**<br>后台必须提供按自然季度（+08:00，按 paid_at）导出已到账提现的涉税明细，字段：姓名、证件号、所得类型、收入额（amount_fen）、已扣税额（tax_fen）、到账时间、收款账户（脱敏）、out_biz_no。含完整证件号的版本只有超管或被勾选涉税全量导出权限的账号能导出（拍板第二批 §8 ADD-04），要求如下：导出前经二次验证（sudo，属「查看完整证件号」，BR-ID-34），并填写用途；文件存放在 OSS exports 私有桶、保留 24 小时，下载链接每次重新签发、5 分钟有效（沿用后台导出框架口径，编排裁定 D10-546，2026-11-01）；文件首行写明导出人与导出时间；每次导出记审计（导出人、行数、用途）。其他有导出权限的账号只能导出脱敏版，证件号只保留前 6 位和后 4 位。报送时限（开展业务 30 日内报送平台基本信息、每季度终了次月报送）属于外部法规要求，在税务师书面意见确认前只作为上线检查项，不写成已确认的义务。 | 默认假设 | 后台 exports（涉税季度导出，全量 / 脱敏两种）；OSS exports 私有桶与签名 URL；audit_logs；上线检查清单；数据保留策略 |
| BR-WDR-22 | **支付宝通道能力待验证**<br>以下支付宝能力在沙箱实测并留下接口样例之前，不得写成事实，相关配置按保守默认运行：① 企业支付宝能否开通“单笔转账到支付宝账户”，以及适用的业务场景（默认按“佣金报酬”申请）；② 单笔、单日转账限额；③ 转账是否强制校验收款人姓名，姓名不符时返回什么码；④ 超时后用同一 out_biz_no 再次提交的官方语义（是否幂等返回原单）；⑤ 明确失败码清单、付款方侧失败码清单、查询接口各状态的含义（包括“订单不存在”“处理中”，以及成功后又被退回的状态，如果存在）；⑥ out_biz_no 的长度与字符集；⑦ 企业账户余额查询接口；⑧ 按日下载的账单能否包含 out_biz_no。 | 待验证 | 规划/09 CAP-X-06（支付宝行）；配置 payout.biz_scene、definite_fail_codes、query_status_map、payer_side_codes、single_cap_fen、daily_cap_fen；AlipayChannel 适配器；specs/alipay-error-map.csv；B2-06 |
| BR-WDR-23 | **通道对账对提现的影响**<br>每日 T+1 对前一自然日（+08:00）的支付宝账务明细与提现单做核对：接口打款单按 out_biz_no 匹配，手动成功单按 channel_order_id 匹配；金额用账单金额对比 net_fen。差异处理：<br>① 支付宝成功、内部为 PAYING 且 needs_manual=false → 立即查询；查询返回成功才走 W5。查询结果不是成功 → 置 needs_manual=true，生成差错单并告警，之后按 BR-WDR-15 处理。<br>② 支付宝成功、内部为 PAYING 且 needs_manual=true → 只生成待处置提示并附上账单行，由 BR-WDR-15 的 W10 结束。<br>②′ 同一提现单在账单里出现第二条成功行（不论哪一天的账单、按 out_biz_no 还是 channel_order_id 匹配到），而内部仍为 PAYING（不论 needs_manual）→ 立即照 ③ 生成差错单、告警，并为该会员新增 withdraw_holds（reason=recon_diff，不自动到期）；该单置 needs_manual=true（已为 true 的不变），只能经 BR-WDR-15 的 W10 由人凭凭证定终态；登记时不预填 PAYOUT_RECOVERY 追回单，W10 定下终态的同一事务内，系统再按细则「确有多付」判定并预填（负责人 2026-11-22）。只有一条成功行的照 ① ②。<br>③ 以下情况生成差错单、告警，并为该会员新增 withdraw_holds（reason=recon_diff，不自动到期）：支付宝成功，而内部为 APPROVED / FAILED / REJECTED 或没有对应单；内部为 PAID_\*，而支付宝没有记录；金额不一致。内部为付款方侧失败经 W9 退回的 APPROVED 单时，差错单附账单行，可按 BR-WDR-08 W11 凭账单行把原单核销为 PAID_API（2026-10-03 资金规则对齐决-08 A）。其中确有多付的（细则「确有多付」），系统在登记差错单的同一事务内预填一张 PAYOUT_RECOVERY 待批追回单，财务核对账单后批准（BR-FUND-24 ⑨；负责人 2026-11-21 方案 B）；内部记已付而通道没付或少付的属系统异常，只登记、告警给工程，不出财务处理入口（细则「内部记已付、通道没付或少付」，负责人 2026-11-21）。<br>终态提现单不得修改状态或金额，更正只能经差错单：多付经系统预填的追回单（BR-FUND-24 ⑨），付款方侧失败经 W9 退回的按 W11 核销；不受理由人发起、关联通道对账差错单的调账（2026-11-21）。 | 默认假设 | recon_channel；差错单；withdraw_holds（recon_diff）；告警规则；B2-07 验收用例 |
| BR-WDR-24 | **提现打款告警**<br>以下情形必须告警（通知财务和负责人）：<br>- 自然日内（按状态迁移时间，+08:00）W6 次数 ÷ (W5 + W6 次数) > 2%，且分母 ≥20；不含 W8、W10、W11。<br>- 按 W5 / W6 迁移时间排序，连续 3 次 W6。<br>- 任一单被置 needs_manual。<br>- 转账同步返回未识别的业务码（BR-WDR-28）。<br>- payout.queue_paused 被置位。<br>- W &lt; 1.5P（告警），或 W &lt; P（暂停）。<br>- EXECUTE 因水位被拒。<br>- 任一单走 W9。<br>- W10 判定 FAILED。<br>- 审核超时（BR-WDR-26）。<br>- R2 出现差异。<br>- 从未发出的单被补投，或执行满 24 小时仍没有转账尝试（BR-WDR-13 细则，2026-12-22）。<br>- 修改 withdraw.\* / payout.\* 的开关或配置。 | 默认假设 | 告警规则配置；可观测看板；规划/02 §13 |
| BR-WDR-25 | **用户侧状态文案**<br>withdrawal_status 到用户状态标题的映射与措辞只在 BR-TEXT-06 维护，资金术语含义只在 BR-TEXT-01 维护，本条不另写。本条只规定：①副文案的分支条件（见细则表：按 withdrawal_status、review_mode（自动到账 / 人工，BR-WDR-30）、review_deadline、首次转账尝试后时长、needs_manual、失败类型 W6/W10、失败码是否账号类选择副文案 key）；REJECTED、FAILED 的副文案必须含原因与退回金额，【修改收款账号】入口只对账号类失败码显示（BR-TEXT-08）；②展示字段：提现记录必须展示申请金额 amount、手续费、代扣税、实际到账 net，以及各个时间点。PAYING 分支中的 T 取首次转账尝试时间；还没有尝试记录时取 executed_at。 | 已确认 | /v1/dict withdrawal_status 副文案 key；WithdrawRecords 页；提现详情页；通知模板；客服话术：提现到哪一步了；AC-WDR-08 |
| BR-WDR-26 | **审核时效与结果通知**<br>审核时效承诺为“工作日 24 小时”（只对转人工的单展示，自动到账的单展示「预计几分钟内到账」（编排裁定 D10-228，2026-10-23：统一为「预计几分钟内到账」），BR-WDR-25，拍板第二批 OPS-17；超时判定对所有仍处于 PENDING_REVIEW、APPROVED 的单照常适用）：只在工作日内计时（配置 workday_calendar，含法定节假日与调休，+08:00，工作日按全天 24 小时计；非工作日提交从下一个工作日 00:00 起算），`review_deadline = created_at + 24 个工作日小时`。“审核结束”指单据进入 PAYING、PAID_MANUAL 或 REJECTED。<br>超时判定：超时检查任务每 5 分钟运行一次，review_deadline 到达后 ≤5 分钟内判定；判定时状态仍 ∈ {PENDING_REVIEW, APPROVED} 即为审核超时，此时 ① 告警财务（BR-WDR-24，不受夜间限制）；② 向用户发 1 次推送 + 站内信（模板 WD_OVERDUE，文案按 BR-TEXT-07；不发短信）。判定时刻落在免打扰时段内的用户通知顺延到该时段结束时刻发送（时段取配置 notify.quiet_hours，定义与维护处见 BR-WATCH-15，本条不另写时段数值；若该配置改为按通知分类配置，本通知取交易/资金类的值）；发送前复查状态仍 ∈ {PENDING_REVIEW, APPROVED}，否则不发。每单只判定一次，用户通知幂等键 `withdrawal_id:OVERDUE`。<br>结果通知任务与状态迁移同一事务入队，提交后发出：REJECTED、PAID_API、PAID_MANUAL 发推送 + 站内信；FAILED 发推送 + 站内信 + 短信。同一张单的同一个状态只通知一次，按 withdrawal_id + status 去重。 | 默认假设 | withdrawals.review_deadline；配置 workday_calendar、notify.quiet_hours（BR-WATCH-15）；scheduler 超时检查任务（5 分钟）；notify 模板与通知任务（含 WD_OVERDUE，幂等键 withdrawal_id:OVERDUE）；短信模板：提现失败；验收 AC-S2-20、AC-S2-29；后台 超时待审核列表；GET /v1/withdrawals/{id} |
| BR-WDR-27 | **MVP 不做的提现能力**<br>以下能力 MVP 不实现，相关开关默认关闭，客户端不出现入口：风险标签与三项提现预警指标（60 天高佣订单占比、60 天失效含维权占比、30 天提现额 / 60 天确认收货返利）用于自动驳回或自动拦截——MVP 只计算、作为审核标签展示，并在命中时阻止自动打款、转人工（BR-WDR-29、BR-WDR-30）；灵工通道 FlexLaborChannel；手续费全矩阵与条件模式；奖励类收益的提现门槛。自动到账规则组不再属于本条，MVP 实现（BR-WDR-30）。通道层必须抽象为 PayoutChannel 接口，MVP 实现 AlipayChannel 与银行卡通道 BankCardChannel（BR-WDR-32），另有微信零钱通道 WechatChannel（BR-WDR-33，2026-10-04）。 | 已确认 | PayoutChannel 接口（AlipayChannel、BankCardChannel、WechatChannel）；规划/05 P1 清单 |
| BR-WDR-28 | **打款结果判定清单**<br>打款结果只能按三份配置清单判定：`payout.definite_fail_codes`（转账同步返回码 → W6）；`payout.query_status_map`（查询返回的状态 → success / fail / unknown，映射为 fail 时走 W6）；`payout.payer_side_codes`（转账同步返回码 → W9 + 暂停队列，见 BR-WDR-17）。<br>BR-WDR-22 ⑤ 验证完成之前：definite_fail_codes 与 payer_side_codes 为空；query_status_map 只把官方文档中的成功状态（暂记为 SUCCESS，待实测）映射为 success，其余状态一律为 unknown；转账同步返回任何非成功的业务码时，该单按结果未知处理（BR-WDR-14），同时系统置 payout.queue_paused=true 并告警。<br>清单每加入一个码或状态，都必须附沙箱或生产的请求/响应样例（存 规划/09 CAP-X-06 证据路径），由 finance 提议、super 确认后生效（2026-11-23 起不做二次验证，BR-ID-34），并经负责人确认。<br>成功时 paid_at 取支付宝返回的成交时间；没有返回时，取收到成功响应时的服务器时间（+08:00）。fail_code 在“失败码 → 用户文案”映射表中查不到时，按 BR-TEXT-08 的兜底文案显示（编排裁定 D10-228，2026-10-23：措辞只在 BR-TEXT-08 维护；原写「显示“支付宝处理失败”」，与 BR-TEXT-08 的兜底句是两种写法）。微信零钱通道的三份清单单独一套，查询状态另有「等用户确认」「处理中」两类已知中间状态（BR-WDR-33 ⑦，2026-10-04）；fail_code 未命中映射时同样用 BR-TEXT-08 的兜底文案（编排裁定 D10-228，2026-10-23：原写「兜底文案按通道（BR-WDR-33 ⑦、BR-TEXT-08）」，两处都没有按通道分的兜底句）。 | 待验证 | 配置 payout.definite_fail_codes / query_status_map / payer_side_codes；AlipayChannel 适配器；specs/alipay-error-map.csv；失败码 → 用户文案映射表；payout.queue_paused；告警规则；SM-WDR-W5、W6、W9 |
| BR-WDR-29 | **审核风险标签与提现预警指标**<br>风险标签供审核人参考，不自动驳回、不改变校验结果；命中 BR-WDR-30 ⑫ 所列阻断标签（`withdraw.auto_payout.risk_block_flags`，默认 ③⑦⑧⑩ 与 risk_calc_failed，另实时检查 ⑨）的单不得自动打款，转人工审核。①②④⑤⑥ 照常计算并在审核页展示，对自动到账的作用改由 BR-WDR-30 的花卷云对应项判定（首提限制、当日提现、订单佣金预警，阈值独立配置）。计算时点：BR-WDR-03 ⑭（加锁前）按申请时刻 t 计算下列 ①–⑧、⑩，结果（code、实际值、阈值）与计算时刻写入 withdrawals.risk_flags、risk_flags_at，随 W1 同事务插入，之后不自动重算；⑨ 在自动到账判定时（BR-WDR-30）、审核页加载时与 W2 提交前实时检查。窗口一律为 [t − N×24 小时, t]，时刻按 +08:00，金额单位分，比例单位 bp。<br>① first_withdrawal：该会员没有 status ∈ {PAID_API, PAID_MANUAL} 的提现单。<br>② credited_today：t 所在自然日 00:00 至 t，该会员有 REBATE_CREDIT、SHARE_CREDIT 或 REFERRAL_CREDIT 分录。<br>③ same_device_multi_account：判定口径（login_logs.device_hash、720 小时滑动窗口、按首次登录排序第 3 个及以后的账号才打标）与阈值 `risk.device_login_accounts_limit` 只在 BR-ID-37 维护；本条在 BR-WDR-03 ⑭ 时点调用同一判定函数，命中即写本标签，本条不另设计数口径与配置项。<br>④ invalid_ratio_60d（失效含维权占比）：分母 = 该会员 buy_type=self、已归属、paid_at 在 60 天窗口内的子订单数；分子 = 其中 rebate_status ∈ {VOID, CLAWED_BACK} 或存在 status=SUCCEEDED 的 order_rights 的子订单数；分子 × 10000 / 分母 > `risk.withdraw.invalid_ratio_bp`（默认 3000）且分子 ≥ `risk.withdraw.invalid_min_count`（默认 3）时命中。<br>⑤ high_commission_ratio_60d（高佣订单占比）：分母同 ④；单个子订单佣金率 = 联盟预估佣金 × 10000 / 计佣金额（均取订单同步回传值，向下取整）；分子 = 佣金率 ≥ `risk.withdraw.high_commission_rate_bp`（默认 5000）的子订单数；分母 ≥ `risk.withdraw.min_orders`（默认 5）且分子 × 10000 / 分母 > `risk.withdraw.high_commission_ratio_bp`（默认 5000）时命中。<br>⑥ withdraw_vs_received（30 天提现额 / 60 天确认收货返利）：分子 = 该会员 created_at 在 30 天窗口内、status ∉ {REJECTED, FAILED} 的提现单 amount_fen 合计（含本单）；分母 = 该会员作为受益人（自购、分享、直推）在 received_at 落在 60 天窗口内、rebate_status ∈ {WAITING, CREDITED} 的子订单上的返利份额合计（WAITING 取当前预估份额，CREDITED 取已入账净额）；分母 = 0，或分子 × 10000 / 分母 > `risk.withdraw.withdraw_received_ratio_bp`（默认 10000）时命中。<br>⑦ had_negative：该会员存在 balance_after_fen &lt; 0 的分录。<br>⑧ recon_diff：该会员存在 reason=recon_diff 的 withdraw_holds 记录（含已解除；未解除的已在 BR-WDR-03 ⑦ 被拒绝申请）。<br>⑨ blacklist_hit：申请之后才登记、且命中该会员手机号、身份证、收款账号 HMAC（支付宝、银行卡或微信零钱）或设备哈希的黑名单（BR-ID-31）；「该会员的设备」指该会员会话关联过的所有设备，含已吊销的会话（2026-11-02 代理经 Jev 判定，D10-571，0.90，同 BR-ID-28 注销取设备的口径）。<br>⑩ payee_prev_other_user：见 BR-WDR-02。<br>任一项计算失败（查询超时或报错）时写 risk_calc_failed 标签，不阻断申请。 | 默认假设 | withdrawals.risk_flags、risk_flags_at；配置 risk.withdraw.invalid_ratio_bp / invalid_min_count / high_commission_rate_bp / high_commission_ratio_bp / min_orders / withdraw_received_ratio_bp（③ 的阈值用 BR-ID-37 的 risk.device_login_accounts_limit）；BR-ID-37 同设备多账号判定函数（login_logs.device_hash，720 小时）；ledger_entries；orders、order_rights、commission_splits 查询索引；blocklist；后台审核列表与详情标签；BR-WDR-03 ⑭；BR-WDR-30 ⑫ 自动到账判定（risk_block_flags）；BR-WDR-30 ⑧ 复用 ④⑤⑥ 的计算函数；AC-ADM-07 |
| BR-WDR-30 | **自动到账规则组与风控转人工**<br>MVP 实现自动到账（D10，负责人 2026-09-30：全部人工不现实，开发自动到账规则与风控规则）。条件项按花卷云后台「自动到账设置」逐项设计，另加本系统已有风控的附加条件（负责人 2026-09-30 补充）；不区分收入来源（单一余额，拍板第二批 §8 ADD-06）。提现单 W1 提交后，系统按规则组判定一次：同时满足下列全部条件的判为 auto，由系统执行 W2（APPROVE）并自动执行打款（W4，按 BR-WDR-12 ①–③、BR-WDR-13、BR-WDR-14）；任一条件不满足的判为 manual，单据留在 PENDING_REVIEW，按 BR-WDR-10、BR-WDR-11 人工审核与执行（只查不重提等机制不变）。系统不自动驳回。<br>花卷云对应项（配置键前缀 `withdraw.auto_payout.`；默认值由负责人 2026-10-01 确认按 9-30 稿默认（取值依据见私有材料），拍板第二批 FUND-02、FUND-08；总开关默认 off，内测稳定后再开；见细则）：① 自动到账开关 `enabled`=on。② 金额上限：amount_fen ≤ `max_amount_fen`。③ 时段：`window_limit_enabled`=on 时，created_at 的时刻（+08:00）须落在 [`window_start`, `window_end`] 内。④ 首提限制：`first_withdrawal_limit_enabled`=on 时，该会员须已有 PAID_API / PAID_MANUAL 提现单。⑤ 冻结金额不自动到账（`frozen_balance_policy`=no_auto）：会员无冻结金额（口径见细则）。⑥ 当日提现不自动到账（`same_day_policy`=no_auto）：会员当日（+08:00）没有已到账的提现（见细则）。⑦ 次数：同一收款账号当日 / 当月自动到账次数（含本单）≤ `payee_daily_max_count` / `payee_monthly_max_count`；同一会员 ≤ `user_daily_max_count` / `user_monthly_max_count`。⑧ 订单佣金预警未命中：60 天内佣金率 > `warn.high_commission_rate_bp` 的订单占总订单 > `warn.high_commission_order_ratio_bp`；60 天失效（含维权失效）订单占比 > `warn.invalid_ratio_bp`；30 天内提现金额 > 60 天确认收货佣金 × `warn.withdraw_received_ratio_bp`；任一命中即转人工。<br>本系统附加（花卷云无此项）：⑨ 全平台当日自动到账合计（含本单）≤ `platform_daily_max_fen`；⑩ 会员已满 18 周岁（adult_at 按 BR-ID-26）；⑪ 快照收款方式对应的打款通道已开通（`payout.channel_enabled.<channel>`=on，BR-WDR-32、BR-WDR-33 ①）；微信零钱单自动执行后先进入「等用户确认」，到账以用户确认为准（BR-WDR-33 ⑥，2026-10-04）；⑫ 未命中阻断类风险标签：risk_flags 与 `risk_block_flags` 无交集，且判定时实时检查 BR-WDR-29 ⑨ blacklist_hit 未命中；⑬ W2 守卫通过（BR-WDR-05、BR-WDR-10：会员无提现阻断、available_fen ≥ 0、blocked_reason 为空）。保存配置时另校验：`max_amount_fen` ≤ `withdraw.max_amount_fen`；`platform_daily_max_fen` ≤ `payout.daily_cap_fen`。<br>判定结果（auto / manual、全部未满足条件的 code、⑧ 三项实际值、规则版本、判定时刻）写入 withdrawals.auto_decision，review_mode 记 auto 或 manual，审核人可见。判为 auto 后，EXECUTE 前置任一不满足时，单据留在 APPROVED，auto_decision 追加 execute_blocked 与原因：属于开关、暂停、通道、水位的，由系统定时自动重试，不进待审；属于会员或单据本身的，转人工（见细则「EXECUTE 未通过」）。 | 已确认 | 配置 withdraw.auto_payout.enabled / max_amount_fen / window_start / window_end / window_limit_enabled / first_withdrawal_limit_enabled / frozen_balance_policy / same_day_policy / payee_daily_max_count / payee_monthly_max_count / user_daily_max_count / user_monthly_max_count / warn.high_commission_rate_bp / warn.high_commission_order_ratio_bp / warn.invalid_ratio_bp / warn.withdraw_received_ratio_bp / platform_daily_max_fen / risk_block_flags 及保存时校验、规则版本 rule_version；withdrawals.review_mode、auto_decision；payout_batches.kind；自动判定 worker（领域事件 withdrawal.created 消费者）；advisory lock auto_payout_daily；BR-WDR-29 风险标签与 ④⑤⑥ 计算函数；后台 提现设置（自动到账设置）与审核列表「转人工原因」；告警规则；上线检查清单；验收 10 AC-S2-53、AC-S2-102 |
| BR-WDR-31 | **劳务协议签署**<br>个人用户首次提现前须在原生 App 内在线签署劳务协议（D12，负责人 2026-09-30）；适用于所有提现用户的全部提现，不区分收益来源（负责人 2026-09-30 补充：有佣金的都属于推广；单一余额，拍板第二批 §8 ADD-06）。未签署当前有效版本时不能提交提现：`POST /v1/withdrawals` 按 BR-WDR-03 ⑥a 返回 10004、`data.consent_type=labor_agreement`，`GET /v1/withdrawals/rules` 返回 can_withdraw=false、block_code=10004。签署前提：已登录、已实名（签署主体为实名本人，BR-ID-25）。签署方式：提现流程内展示协议全文，用户主动勾选（默认不勾选）后点【同意并签署】；H5、JSBridge、Agent 不得代签。每次签署写一条只插入的签署记录，留存：协议版本号、协议文本摘要（正文文件的 sha256，见细则「后台发布与下发」）、签署时间（服务器时间，+08:00）、签约主体（平台运营主体名称与统一社会信用代码；用户 user_id、实名记录 ID 与脱敏姓名快照）、渠道、device_id。协议文本与签署流程由法务提供（变更记录 §6）；协议由管理后台远程下发（负责人 2026-12-22）：后台发布一版即对 App 生效，不另改配置；发布规则见细则「后台发布与下发」。首版必须签署；之后的新版本标记为需重签时，旧版本签署对之后的提现不再有效。凡佣金收入均按推广服务所得（劳务报酬）处理，所得类型与税额计算按 BR-WDR-20，本条不复述。 | 已确认 | consent_records（type 增加 labor_agreement；另存 text_sha256、签约主体快照）；签署接口（POST /v1/consents 或专用接口，仅原生 App）；后台 协议版本管理（labor_agreement，含需重签标记；发布时生成正文文件并写 `legal.labor_agreement.*` 四键）；BR-WDR-03 ⑥a；GET /v1/withdrawals/rules；错误码 10004 字典与签署组件；Withdraw 流程「签署劳务协议」步骤（三端原生）；数据保留策略（与涉税记录同期）；验收 10 AC-S2-21、AC-S2-55、AC-S2-62 |
| BR-WDR-32 | **银行卡打款通道**<br>打款通道为企业支付宝（AlipayChannel）与银行卡（BankCardChannel），均实现 PayoutChannel 接口（D12，负责人 2026-09-30）；2026-10-04 起另有微信零钱通道（WechatChannel，规则只在 BR-WDR-33 维护）；提现单按快照的 payout_method 选择通道，写入 withdrawals.payout_channel。银行卡通道的供应商与接入方式未定（变更记录 §6）；以下由负责人 2026-10-01 确认（拍板第二批 FUND-03：两种都建，银行卡通道开关默认关、先线下转账补录）：<br>① 通道开关 `payout.channel_enabled.bank_card` 默认 off，直到供应商选定且通道能力（单笔 / 单日限额、户名校验、同一业务单号重提语义、明确失败码与查询状态、余额查询、按日对账单）在 规划/09 登记并验证（通道能力见 CAP-X-14（V-41））。off 期间：银行卡收款的提现单可以申请、人工审核，EXECUTE 逐单跳过（原因「银行卡通道未开通」，BR-WDR-12 ②），只能由财务从企业对公账户线下转账后按 BR-WDR-16 走 W8 手动成功（录入银行转账流水号），并按流水号进入对账；不参与自动到账（BR-WDR-30 ⑪）。<br>② 通道开通后：BR-WDR-13 先记后发与复核、BR-WDR-14 只查不重提、BR-WDR-18 水位与上限、BR-WDR-23 对账、BR-WDR-28 判定清单按通道分别配置（`payout.<channel>.*`）；未验证前沿用 BR-WDR-28 的保守默认（清单为空，未识别码按结果未知处理并暂停该通道队列）。<br>③ 用户侧展示的通道名按快照通道显示（支付宝账号或银行名 + 卡号尾号），措辞在 BR-TEXT-06、BR-TEXT-08 维护。 | 已确认 | PayoutChannel 接口与 BankCardChannel 适配器；withdrawals.payout_channel ∈ {alipay, bank_card, wechat}；配置 payout.channel_enabled.&lt;channel>、payout.&lt;channel>.\*；payout 进程出站白名单与密钥（KMS）；企业对公账户线下转账与 W8 录入；银行流水对账；规划/09 CAP-X-14 银行卡代付通道（V-41）；BR-TEXT-06、08 通道名 |
| BR-WDR-33 | **微信零钱打款通道**<br>提现可以打到用户本人的微信零钱（负责人 2026-10-04，微-01～微-06）。通道为 WechatChannel（微信支付「商家转账」，转账场景按「佣金报酬」申请），实现 PayoutChannel 接口。微信侧能力在 规划/09 CAP-X-15 登记并实测之前不得写成事实，相关配置按下面的保守默认运行。<br>① 开关：`payout.channel_enabled.wechat` 默认 off；`withdraw.payout_methods` 默认不含 wechat。商户号、转账场景与额度批下来，且 CAP-X-15 的必测项判为支持后，才由超管或被勾选 `switch.payout` 权限点的账号打开（规划/04 §11.2；一人操作、写审计，BR-WDR-17；2026-11-23 起不做二次验证，BR-ID-34）。通道为 off 而已有微信收款的提现单时：可以申请和审核，EXECUTE 逐单跳过（原因「微信通道未开通」，BR-WDR-12 ②），不参与自动到账（BR-WDR-30 ⑪）。开关只禁止发起新的转账：已投递但还没有发出转账的任务在 payout 复核时走 W9（hold_reason=channel_disabled，BR-WDR-13 ③）；已有转账尝试的单继续查询、到期撤销和对账，这些单结束之前 payout 进程保留微信网关的出站与密钥访问。通道暂停用 `payout.channel_paused.wechat`（系统置位、人工解除），不动全局的 payout.queue_paused：暂停期间的处理与开关为 off 相同，其他通道不受影响。<br>② 绑定：只能在原生 App 内由用户做一次微信授权，授权凭证交服务端换取 openid（换取与校验按 BR-ID-04），不接受客户端上送的 openid；需要 step-up（action=payout_account_change，BR-WDR-01）。授权尝试的用途为 payout_bind（BR-ID-04 细则「收款授权」）：绑定当前会员、设备与本 App，只用于收款，不建号、不写登录绑定、不签发令牌。payee_name 不由用户填写，由服务端取实名姓名写入，并固化进提现快照。保存 openid 密文、wechat_openid_hmac 与所属微信 AppID；当前有效绑定上 `(app_id, wechat_openid_hmac)` 唯一，已被其他会员当前绑定 → 30308。BR-WDR-02 的 ⓪（黑名单）、③、④（每月换绑次数，三种方式共用）、⑤（快照，另含微信 AppID）适用；①（姓名逐字比较）不在绑定时做，由 ③ 在打款时交微信核对；⑥⑦（银行卡校验与付费核验）不适用。本机没有安装微信时不显示这种收款方式（BR-ID-04 细则「未安装微信时」）。<br>③ 姓名：每笔转账都传实名姓名（规范化后的 realname.name）让微信核对（微-04）；微信判为姓名不一致属账号类失败（BR-TEXT-08）。<br>④ 单笔上限：`withdraw.method_max_amount_fen.wechat`（默认 20000 分；以商户平台实际批复的额度为准，由超管调整），申请时超过 → 30303 reason=above_method_max，提示改用其他收款方式（微-05，BR-WDR-03 ⑨、BR-WDR-04）。payout 进程的 `payout.wechat.single_cap_fen`、`payout.wechat.daily_cap_fen` 按通道另配（BR-WDR-13 ③、BR-WDR-18）；保存配置时校验微信方式实际生效的申请上限 ≤ `payout.wechat.single_cap_fen`（口径见 BR-WDR-04；`withdraw.payout_methods` 含 wechat 时该值不能靠填 0 绕过这项校验）。`GET /v1/withdrawals/rules` 的 max_withdrawable_fen 与快捷金额按当前收款方式的上限取小（BR-WDR-03 细则）。建单时在用户级锁内读取当前绑定，同一份绑定既用于重验 above_method_max，也用于收款快照（BR-WDR-07）。<br>⑤ 通道子状态：微信单进入 PAYING 后记 `withdrawals.channel_state ∈ {processing, wait_user_confirm, canceling}` 与 `confirm_deadline`；只细分 PAYING，不新增提现状态（BR-WDR-08）。<br>⑥ 用户确认与时限（微-02、微-03、微-06）：采用「用户确认收款」模式。转账发起后查询结果为等用户确认 → channel_state=wait_user_confirm，confirm_deadline = 首次转账尝试时间 + `payout.wechat.confirm_timeout_minutes`（默认 1440，即 24 小时，微-03），同一事务入队通知，提交后发推送与站内信。用户在原生 App 点【去微信确认收款】时，客户端向服务端取本单的拉起参数，再调微信 OpenSDK；取参数的接口只有原生 App 可调、只返回给提现单本人、只在 wait_user_confirm 且未过 confirm_deadline 时返回，H5、JSBridge、Agent 不得调用；从微信返回后服务端立即查询一次，客户端带回的结果不作为依据。过了 confirm_deadline：payout 进程先查询，仍是等用户确认才对该单调撤销接口，channel_state=canceling，继续查询；判定为明确失败后走 W6、写 WITHDRAW_RETURN，fail_code=USER_CONFIRM_TIMEOUT。计时规则：(a) 从未查到过等用户确认的单（结果未知或 pending），按 BR-WDR-14 以首次转账尝试时间 T 起满 24 小时仍未结束 → needs_manual=true；(b) 查到过等用户确认的单不再适用 (a)，只看 confirm_deadline 与撤销等待：从 confirm_deadline 起 `payout.wechat.cancel_wait_hours`（默认 24）后仍未结束 → needs_manual=true；(c) 某次查询超时或失败时保留上一次可靠的 channel_state，不改变适用哪一条计时。「结束」指我方提现单离开 PAYING，不是微信侧出现终态。needs_manual 之后停止自动查询与自动迁移，迟到的结果只作为凭证，单据只能经 W10 结束（⑧）。W6 的单不计入当日、当月提现次数（BR-WDR-04 计数口径不变）。用户确认前要求取消的走客服（BR-WDR-10），后台对该单发起撤销，处理同上，fail_code=USER_REQUEST_CANCEL。<br>⑦ 结果判定：`payout.wechat.*` 的三份清单单独一套（BR-WDR-28、BR-WDR-32 ②）。查询状态映射比 BR-WDR-28 多两类已知中间态：wait_user_confirm、pending。验证前的保守默认：只把微信文档的成功状态映射为 success、「待用户确认」映射为 wait_user_confirm、文档列出的其余非终态映射为 pending；失败与已撤销两种终态在实测留样进入清单之前按结果未知处理；转账同步返回任何非成功的业务码按结果未知处理，并暂停微信通道队列。结果未知时只查不重提（BR-WDR-14），不使用微信文档允许的「原单号重试」。不接收微信回调，结果只靠查询（payout 进程没有公网入站，BR-WDR-13）。<br>⑧ 人工路径：微信单不开放 W8 手动成功；W3、W11 按原条件适用，W11 的凭证为微信查询结果或运营账户资金账单行。needs_manual 的微信单经 W10 结束，凭证为处置页【立即查询】得到的微信查询响应或运营账户资金账单行：凭证为成功 → PAID_API；判 FAILED 的条件（代替 BR-WDR-15 的三点）是距首次转账尝试已满 24 小时，且最近一次查询返回失败或已撤销（或返回单据不存在，同时当日与次日的资金账单都没有该单）。判 FAILED 与 BR-WDR-15 一样在同一事务内做状态 CAS 并写 WITHDRAW_RETURN，不得用人工调账代替；凭证为已撤销（用户超时未确认或要求取消）的不加 manual_failed_watch，其余情况照加。后台【撤销微信转账】（客服受理用户取消时用）归执行打款的权限点，写审计；它不在 BR-ID-34 的 sudo、strict 清单里，2026-11-23 起不做二次验证。<br>⑨ 账务、水位与对账：成功分录贷方为 CASH_WECHAT（微信支付运营账户，BR-WDR-09）；水位 W 取运营账户可用余额，按通道单独计算、不与支付宝相加（BR-WDR-18，取数方式验证前由财务手工录入）；T+1 对账用运营账户资金账单按 out_biz_no 匹配（BR-WDR-23 按通道套用）。<br>⑩ 密钥与出口：商户 API 证书私钥、APIv3 密钥、微信支付公钥只存 KMS，只有 payout 进程可读；payout 进程出站白名单加微信支付网关，出口 IP 固定并登记到商户平台（BR-WDR-13）。 | 待验证 | PayoutChannel 接口与 WechatChannel 适配器；payout_accounts（wechat_openid_cipher、wechat_openid_hmac、wechat_app_id；部分唯一索引）；withdrawals.payout_channel 增 wechat、channel_state、confirm_deadline、收款人快照的微信字段；配置 payout.channel_enabled.wechat、payout.wechat.\*（single_cap_fen、daily_cap_fen、confirm_timeout_minutes、cancel_wait_hours、三份清单、转账场景与报备信息）、withdraw.method_max_amount_fen.&lt;payout_method>；取拉起参数的接口（形状见 规划/04 §6）；通知「去微信确认收款」；科目 CASH_WECHAT；fail_code USER_CONFIRM_TIMEOUT、USER_REQUEST_CANCEL；三端微信 OpenSDK；后台提现列表展示状态、水位看板、对账；规划/09 CAP-X-15（V-42）；BR-TEXT-06、08；AC-S2-81 |

### 7.2 细则

#### BR-WDR-01 细则 · 提现入口与鉴权

- 状态：默认假设（提现申请不要二次验证、收款账号变更照旧要一项已确认，见下行；其余为默认值）
- 提现免二次验证（已确认：负责人 2026-11-14 在编排会话里当面决定，原话「用户提现 不需要二次验证了 因为用户已经登录了」；编排裁定 D10-1665；`docs/changes/20261114-提现免二次验证.md`）：`POST /v1/withdrawals` 不再要 step_up_token；`PUT /v1/me/payout-account` 照旧要（action=payout_account_change）。只限原生 App、access_token、签名与防重放、Idempotency-Key、h5_token / JSBridge / Agent 工具不得调用都不变；本细则「旧手机号被二次放号时的提现加验」（BR-WDR-03 ③b）照旧；后台审核、打款的二次验证（BR-ID-34）不受影响。
- 默认值：已确认部分：只限原生 App、签名、幂等、step-up 5 分钟且绑定 action（来源 规划/02 §12.1、04 §6.4；2026-11-14 起 step-up 只用于收款账号变更，见上行）。本条新增：绑定 device_id；一次性使用，只在成功时消费。资金与实名页面不接受路由参数、不能被预填（2026-10-03 新补，功能对照 G-69）。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 本条 2026-11-14 前写法：「提现申请与收款账号变更……带有效的 `step_up_token`……action ∈ {withdraw, payout_account_change}」（负责人 2026-11-14 去掉提现）
- 来源：规划/04 §6.1、§6.4；规划/03 §1、§5.3；规划/02 §12.1、§12.2；规划/01 F-ACC-07、F-AGENT-10、F-RISK-01；PRD v2.1 §6 鉴权；docs/changes/20261114-提现免二次验证.md
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 校验失败的返回：签名或重放 → 10401；收款账号变更的 step-up 缺少、过期、action 不符、user_id 或 device_id 不符、jti 已用 → 10003（提现申请不校验 step-up，不返回 10003）；用 h5_token 调用 → 越权 10403（令牌作用域不含提现，见 BR-ID-32）；缺少 Idempotency-Key → 20001。
- 何时消费 token（收款账号变更）：只有请求成功才消费。返回 3xxxx 业务错误，或签名、网络失败时不消费；用户在 5 分钟内修正后重试，不必重新收短信。同一 Idempotency-Key 的重放在幂等查找处直接返回首次结果，不再校验 token。提现申请没有 token 要消费，同键重放照旧在 BR-WDR-03 ⓪ 返回首次结果。
- H5 钱包页和流水页只读；H5 上的【提现】按钮只能跳到原生 `Withdraw` 页。
- 资金与实名页面不接受外部预填（2026-10-03，功能对照 G-69）：`Withdraw`、`PayoutAccount`、`LaborAgreement`、`RealName` 四个路由与核实身份页 `Reverify`（2026-10-22 起，契约 CT-26c）的参数为空（`routes.json` 里是不带任何字段的对象，不接受额外字段），金额、收款账号、收款人姓名、身份证号只能由用户在原生页面里输入或从服务端读取。Router 打开这些页面时丢弃调用方传来的全部参数——不论来自 JSBridge `nav.open`、推送回查得到的 route，还是首页卡片、站内信里配置的跳转目标——照常打开空白页面，并记一条埋点 `route_params_dropped`（只有路由名与被丢弃的参数个数，不带参数值）；后台保存跳转目标时，指向这五个路由且带参数的配置拒绝保存（20001，`data.fields` 指向跳转字段）。这五个路由本来就不能由深链打开（BR-ID-10 细则「路由入口矩阵」）。页面之间的内部流转（提现页按 block_code 引导到前置页、完成后回到导航栈里的发起页并保留已输入的金额，BR-WDR-07 细则「前置步骤的回流」）在原生内存里完成，不经路由参数，不受本条影响。
- Agent 工具注册表中出现 withdraw、payout-account 或 wallet 写接口时，CI 失败（F-AGENT-10 的 grep 检查）。
- 例（2026-11-14 前以提现为例，随提现免二次验证改为收款账号变更）：用户 10:00:00 完成短信验证，拿到 step_up_token（action=payout_account_change）。10:05:01 提交换绑 → 10003，需重新验证；10:04:59 提交 → 通过这一项。
- 例：10:00 验证（action=payout_account_change）后换绑成功，10:02 用同一个 token 再换绑一次 → 10003（token 已用）；10:03 不做二次验证直接提交提现 → 通过这一项（2026-11-14 起提现不要 step-up）。
- 边界：有效期为签发时刻 + 300 秒，`now < exp` 即有效。
- **旧手机号被二次放号时的提现加验**（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md；规划/12 §9 A-11）：运营商回收旧号后，新机主能用短信验证码直接登录旧账号（BR-ID-05），短信二次验证也由他收码，所以 step_up_token 证明不了是原账号主人。
  - 被判为高风险的旧账号，在提现前要加验原实名或既有的可信身份：账号已实名的，由用户重新输入身份证号，与已存的实名记录比对一致才通过（只比对，不另调二要素核验接口，BR-ID-25）；没有实名、但绑定了第三方登录身份的，用该第三方身份重新授权，服务端核对授权回来的身份与账号已绑定的一致才通过——这是单独的「验证既有第三方身份」加验流程，已绑手机的账号也能用，不是 BR-ID-08 的第三方二次验证，不沿用 BR-ID-08「第三方方式只给未绑手机的账号用」的适用限制，也不签发 step_up_token；流程与适用条件（授权尝试的用途、接口与返回码）已由契约定义（CT-26c），可用作依据的身份范围见下面「判定、位置与有效期」（2026-10-06 按 Codex 对抗评审改，原写「做法同 BR-ID-08 的第三方二次验证」，已绑手机的账号按 BR-ID-08 会被 20001 拒绝）；两样都没有的，不能自助通过，转人工核验。加验不代替 step_up_token，正文的要求不变（2026-11-14 起提现申请不要 step_up_token；被打标的账号提现前照旧要加验，本项不因此放宽）。
  - 首版不接入付费的号码状态检测服务（运营商二次放号查询一类），只用本系统已有的数据判断。
  - 判定、位置与有效期（2026-10-06 代理按 规划/11 §7.1 用 Jev 判断后补齐，经 Codex 对抗评审两轮修改，docs/changes/20261006-旧号提现加验细则.md；规划/12 §9 A-11）：
    - 判定（Jev 置信度 0.93）：建立会话（任一登录方式）时判断：账号的「最近活动时刻」（最近一次登录或令牌刷新）距本次 ≥ `withdraw.dormant_reverify_days` 天（默认 180，0 表示关闭本项），并且本次登录所用设备的 device_hash 与账号「上次登录设备」不同 → 给账号打「待加验」标记，记下打标时刻，同时固定「可信身份」：打标这一刻之前账号上已完成的实名、已绑定的第三方身份。判定用的两项记在账号上、每次登录或刷新时覆盖，不依赖 login_logs（它的留存短于判定期，BR-ID-30）。标记打上后，之后的登录与活动不清除它；已有标记的账号不再重新判定，打标时刻与可信身份保持首次的值，直到人工清除。不看余额。账号上还没有「最近活动时刻」或「上次登录设备」记录时（首次登录、0111 之前建的账号），两个条件无从判断，按不满足处理：只写入、不打标（2026-11-02 编排 D10-567，代理补全的默认；产品未上线，影响限于测试数据）。开关改为 0 只停止以后新打标记，已打的标记照旧生效：③b 与下面「位置与返回码」所列同条件的操作照旧拦截，已加验设备照旧放行，直到人工清除（2026-11-02 编排 D10-580 ⑤，Jev 0.99，置信 0.98，代理补全的默认）。
    - 并号（BR-ID-06，Jev 0.99）：手机号账号被并入时，在迁移第三方身份之前对手机号账号做上一项判定；本次并号迁入的第三方身份不进入可信身份。
    - 已加验设备（第 1 轮 Jev 选「通过即长期有效」0.34；按 Codex 对抗评审改为按设备，Jev 复判 0.91）：加验通过只把完成加验的那台设备记为「已加验设备」，长期有效；账号的标记保留。原因：号码在冒名者手里，他随时能用短信重新登录，整账号清除标记或吊销会话都挡不住。
    - 位置与返回码（0.97）：BR-WDR-03 ③b，在 ③a 黑名单之后、④ 未实名之前：账号有标记、且当前设备不是已加验设备 → 返回 10010（2026-10-22 CT-26c，契约线建议、代理补全的默认），`data.method` 按优先级只给一种：可信身份含实名 → `id_number`；否则含第三方身份 → `oauth`；都没有 → `manual`。`GET /v1/withdrawals/rules` 不跳过这一步，作为 block_code 返回。同一条件下以下操作同样返回该码（Jev 0.88）：收款账号变更 `PUT /v1/me/payout-account`（在 step-up 校验之后）、新绑第三方身份、首次实名、申请注销（BR-ID-27：注销会放弃余额，冒名者不得替原主人放弃）。受限会话（BR-ID-01 的 deletion_only，以及 BR-ID-31 封禁白名单内的注销）里不提供自助加验，申请注销遇到本项一律返回该码且 `data.method=manual`，两份白名单不因本项增加接口。申请注销的这一步在二次验证之后（与收款账号相同；2026-10-22 CT-26c，代理补全的默认）。本码属 1xxxx，不写幂等结果（BR-WDR-07）。
    - 加验依据（0.98）：只用打标时固定的可信身份；第三方核对要求授权回来的身份与可信身份中的一致，已绑手机的账号也能用，不签发 step_up_token，不代替任何 step_up_token。身份证比对与第三方核对合计连续失败 5 次后，当天（+08:00 自然日）不再自助，`data.method` 改为 `manual`。核对不符返回 20005（带 `data.fail_limit`、`data.fail_remaining`），第三方凭证或授权尝试本身无效返回 20004、不计入失败（2026-10-22 CT-26c，契约线建议、代理补全的默认）。每一次实际执行的比对失败都计一次，不按幂等键去重（按键去重会让同一个键换证件号无限重试）；20005 照 BR-WDR-07 不写幂等结果，不破例（2026-10-22 编排裁定 D10-149，取代 D10-148 ①，代理补全的默认）。失败计数按账号计，不按设备、不按幂等键，换设备、重装、换键都不重置；计数在每天 +08:00 零点归零，加验通过时也清零，`data.fail_remaining` 与 BR-TEXT-14 `reverify.id.fail_limit` 都按这个口径。同一账号的「判断上限或当天锁定 → 比对 → 记失败或清零」不得先读后写，采用原子预占：比对前用条件更新预占一次失败名额（未达上限才 +1，影响 0 行就返回 10010），比对通过则清零，没有实际比对（如第三方服务不可用 50305、凭证无效 20004）就退回预占，所以并发请求的比对次数不会超过剩余次数（2026-10-22 编排裁定 D10-161，代理补全的默认）。退回只撤销本次的预占：仅当仍是预占时的同一个自然日、且期间没有被清零（通过或零点归零）时才 −1，计数不低于 0（2026-10-22 couli #174 r5，代理补全的默认）。
    - 清除标记只走人工：用户（通常是原主人，旧号已不在手里）联系客服，客服核实身份后在后台改为原主人现在的手机号（BR-ID-44，2026-10-22 自 BR-ID-06 细则「客服代办换号」拆出；改号同一事务作废全部会话），同时解绑可信身份以外的第三方身份，再清除标记；只核实身份、不改号的，客服只能把用户指定的设备记为已加验设备，不清除标记；「用户的设备」指该用户会话关联过的设备（含已吊销的会话，与 BR-WDR-29 ⑨ 同口径；2026-11-03 编排 D10-585，代理补全的默认）。必填原因并写审计。改号清标的同一事务把判定用的「最近活动时刻」置为清除时刻，「上次登录设备」不动，免得原主人换设备第一次登录又被打标；之后再休眠满开关天数且换设备登录照常打标（2026-11-03 编排 D10-584，Jev 0.78，置信 0.67，代理补全的默认）。改号清标时解绑的第三方身份含 Apple 身份的，照 BR-ID-28（删 user_oauth 行前先撤销 Apple 授权）同样撤销授权，但外部调用不进事务：改号事务内删除绑定并写一条撤销作业（与改号同一事务入队，带重试；先取出 refresh_token 再删行），提交后再调 Apple 撤销接口，撤销失败只重试并告警，不回滚改号（编排裁定 D10-513 ④，2026-11-01）。自助更换手机号仍按 BR-ID-06 与 BR-ID-08，不因加验放宽。
    - 客户端：上面各被拦截的页面（Withdraw、PayoutAccount、RealName、注销页、绑定第三方身份）按 `data.method` 打开加验页 `Reverify`（一页按方式切换（2026-10-22 CT-26c，契约线建议、代理补全的默认）；id_number 输入身份证号、oauth 拉起对应第三方授权、manual 只提示联系客服）；通过后回到原页面，保留已输入的内容，由用户重新操作。提现与收款账号页的回流按 BR-WDR-07 细则「前置步骤的回流」。例外：并号的 10010 不打开 `Reverify`，处理见 BR-ID-06 细则「待加验账号」（2026-11-09，编排裁定 D10-1109）。
    - 删除：标记、打标时刻、可信身份快照、已加验设备、连续失败计数及其所属日期与判定用的两项随注销按 BR-ID-28 删除（BR-ID-28 细则「待加验记录」）。
    - 启用：新错误码、上述字段、身份证比对与第三方核对的流程与接口、后台清除与登记操作及权限点已由契约定义（CT-26c、CT-26j），服务端代码已合并；加验页规格见 `design/specs/app-withdraw-reverify.md`；三端客户端支持加验页后本项启用，开关 `withdraw.dormant_reverify_days` 在此之前保持 0。

#### BR-WDR-02 细则 · 收款账号绑定与变更

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md FUND-03：支付宝与本人银行卡两种都建，银行卡卡号校验、仅本人借记卡、三要素核验按 9-30 拍板 D12；原为默认假设）
- 默认值：每月变更上限 2 次（规划/06 Q-B3）。不提供解绑、计次口径、姓名规范化为本条新定。收款方式增加银行卡为负责人决定（D12，2026-09-30）；⑥ 银行卡卡号校验、仅借记卡、绑定时三要素核验、每人同一时刻只有 1 个当前收款账号、两种方式共用变更计数为本条新定，按 9-30 拍板 D12 写入，负责人 2026-10-01 确认（拍板第二批 FUND-03）。
- 决策人：财务（收款方式范围：负责人，已定）
- 依赖平台能力：支付宝转账是否校验收款人姓名（BR-WDR-22 ③）；银行卡三要素核验（实名核验供应商，随 规划/09 CAP-X-08 一并验证）；银行卡通道是否校验户名（BR-WDR-32 ①）
- 取代：
  - PRD v2.1 §11.6：「每月改收款账号 1 次」
  - PRD v2.1 §11.6：「支付宝账号实名须与平台实名一致（用支付宝接口校验姓名）」
  - 本条旧版：「收款通道只支持支付宝」；「当前有效绑定上 (app_id, alipay_hmac) 唯一」「换绑成功且新 alipay_hmac ≠ 当前绑定时才计 1 次变更」（改为按收款方式 + 收款账号 HMAC）
  - 本条细则「落结果」的「不一致 → ……写入该键的 30307 幂等结果，一起提交后返回 30307」对锁内判到账号已进入注销的情形不再适用（该情形返回 10007、不写幂等结果，见「落结果时账号已进入注销」；2026-12-22 编排裁定 D10-4358，`docs/changes/20261222-数据同步注销与退款细则.md`）
- 来源：规划/01 F-WDR-02；规划/04 §3.2 payout_accounts、§7；规划/06 Q-B3；后端功能规划 §2.1 收款账号；PRD v2.1 §11.6；docs/changes/20260930-拍板第一批.md §3 D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §3.2 提现基础设置（本地原始资料，不进仓库）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 绑定时平台只做本地比对：姓名 = 实名姓名。转账时必传收款人姓名；支付宝是否据此校验、校验失败返回什么码，待 BR-WDR-22 ③ 验证。验证前，姓名不符类的返回按结果未知处理（BR-WDR-14、28），不自动置 FAILED。如果验证结果是支付宝不校验姓名，由负责人决定：在绑定环节加支付宝侧实名核验，或调低首次提现的上限（见 7.3 第 7 条）。
- PRD 所说“绑定时用支付宝接口校验姓名”，在接口能力验证前不做（BR-WDR-22）。
- 支付宝登录号的规范化（2026-10-03 评审后改写；原写「去空格；邮箱转小写；手机号只保留数字」与 BR-ID-05 细则「手机号规范化」会给同一个号码算出两个 HMAC，作废）：先做 Unicode NFKC、去掉全部空白与零宽字符，再按形式分两类。规范化后的值用于加密存储、计算 alipay_hmac，也是转账时的收款人登录号。实现写进 payout_accounts 的迁移说明。
  - 邮箱形式（含「@」）：整体转小写；须是由一个「@」分开的非空本地部分与域名，否则 20001（data.fields 指向登录号字段）。邮箱不套用手机号规则。
  - 手机号形式（不含「@」）：调用与登录同一个 normalize_phone（BR-ID-05 细则「手机号规范化」），结果必须是中国大陆 11 位手机号，否则 20001（data.fields 指向登录号字段，data.reason=phone_invalid）。「+86 138 0013 8000」「8613800138000」「13800138000」因此得到同一个 alipay_hmac。
  - 带其他国家或地区码的手机号形式登录号 MVP 不接受，明确拒绝，不做「只保留数字」这类猜测性处理。转账通道对手机号形式登录号的格式要求（是否接受国家码）属 规划/09 CAP-X-06 的未知项；负责人决定支持境外号码（功能对照 Q-24）时与 BR-ID-05 一并回写。
  - 用到 alipay_hmac 的地方都只用规范化后的值：当前绑定的唯一约束（30308）、变更计次里「是否同一个账号」的判断、黑名单的收款账号维度（BR-ID-31；后台登记与批量导入时先按本条规范化，规范化不通过的行拒绝并列入失败明细）、近 90 天曾被其他会员绑定的判断、同一收款账号的每日计数（BR-WDR-04）、提现单快照与并发锁键（BR-WDR-07）。任何地方不得对未规范化的登录号直接计算 HMAC。
  - 测试向量：手机号形式的用例并入 `specs/phone-normalize.vectors.json`（同一份向量，标注同样适用于收款账号）；邮箱形式的用例放在同目录的 `payout-logon-normalize.vectors.json`。
  - 银行卡号的规范化不变（去空格与连字符后只留数字，见下文）。
  - 例：甲用「13800138000」绑定了支付宝；乙提交「+86 138-0013-8000」→ 规范化后相同 → 30308（已被其他会员绑定）。黑名单里登记的是「86 13800138000」→ 两人提交任一写法都命中 44001。提交「+852 5123 4567」→ 20001（phone_invalid）。提交「Zhang.San@Example.com」→ 按「zhang.san@example.com」存储与计算 HMAC。
- 存储：每个会员在 payout_accounts 中只有 1 条当前行（is_current=true）。换绑时旧行置 is_current=false，并写 payout_account_changes（user_id、old_hmac、new_hmac、changed_at）。本月变更次数 = 本月 payout_account_changes 的条数，每月 1 日 00:00 +08:00 起自然重置，不依赖定时任务清零。
- 保存在用户级锁内（2026-10-03 第 2 批第 3 轮评审后补；原写法只要求在同一事务里先查再写，两个事务可能都读到「本月已变更 1 次」再各写一次，越过月上限）：所有写收款账号的路径——支付宝的绑定与换绑，银行卡核验当场一致、请求内复核得到一致、复用有效期内已有「一致」记录之后的保存、同一个幂等键已有「一致」记录之后的保存（下文「核验次数上限」）——都在一个事务里先 `SELECT … FROM users WHERE id=? FOR UPDATE`（与 BR-WDR-07 ① 是同一把锁，也是核验预占用的那一把），在锁内重读当前绑定与本月变更次数，校验二次验证、本月变更次数（④）、黑名单（⓪）、是否已被其他会员绑定（30308）与当前绑定状态，全部通过后写 payout_account_changes（计次时）、写 payout_accounts、把 step_up_token 的 jti 记为已用（BR-WDR-01）、写该请求的幂等结果（该 key 已作废则整笔回滚，BR-ID-10 细则「敏感操作的幂等键」），这次请求当场核验或在请求里复核得到「一致」的，把核验记录改为 matched 也在这个事务里（下文「落结果」），一起提交；哪一项不通过就按原码返回，step_up_token 不核销。加锁顺序与 BR-WDR-07 一致：先 users 行；这个事务不锁余额行，也不取收款账号的 advisory lock，与提现建单（users 行 → 余额行 → 收款账号 advisory lock）不会交叉等待。调用核验供应商不在这个事务里。
- 例（并发换绑，第 3 轮评审的反例）：月上限 2、本月已变更 1 次；A、B 两个账号都可以直接保存（支付宝，或复用有效期内已有「一致」记录的银行卡）。两台设备用两枚不同的有效 step_up_token 同时提交 A、B → 两个保存事务依次取得 users 行锁；先到的保存成功、计第 2 次；后到的在锁内重读到本月已变更 2 次 → 30303（payout_account_change_limit），它的 step_up_token 不核销，「一致」记录保留。本月最终 2 次，不是 3 次。
- 会员换走的旧账号可以被其他会员绑定。若某 alipay_hmac 近 90 天内曾被其他会员绑定过，允许绑定，但之后的提现单打 risk_flag `payee_prev_other_user`，审核人可见。
- 例：用户 10 月 3 日首次绑定（不计次），10 月 8 日第 1 次变更，10 月 20 日第 2 次变更，10 月 25 日再变更 → 30303（payout_account_change_limit）；11 月 1 日 00:00 起可以再变更。10 月 25 日提交的账号与当前相同 → 不算变更，也不报超限。
- 实名更正后的失效与重绑（2026-10-23 couli #178 r2，编排裁定 D10-181 ③、D10-185 ⑥；代理补全的默认）：客服实名更正成功时该用户的收款账号全部失效（BR-ID-25 细则「实名更正」），这次失效与其后第一次重新绑定不计入每月变更次数（用户非自愿）；`payout_account_changes` 用 `limit_exempt_reason`（规划/04 §3.2，2026-10-24）区分这类变更。
- 例：实名为“阿依古丽•买买提”，用户填“阿依古丽·买买提 ”（带全角空格）→ 规范化后相等，通过。
- 1 个身份证最多对应 1 个可提现会员，属于实名规则，见 BR-ID-25（(app_id, id_no_hmac) 在 verified 中唯一）。
- 银行卡与支付宝要求的对齐（负责人 2026-10-01 确认，拍板第二批 FUND-03）：户名比对、HMAC 与加密存储、跨会员唯一（30308）、换绑 step-up、每月变更上限、提现单快照、黑名单（44001）、近 90 天曾被其他会员绑定时打 payee_prev_other_user，全部与支付宝一致。银行卡另加：
  - 卡号规范化：去空格与连字符后只留数字，再做格式校验与 HMAC；长度 12–19 位、Luhn 校验通过，否则 20001（data.fields=[card_no]）。
  - 只支持本人名下借记卡：按卡 BIN 表识别卡类型与开户行（BIN 表来源代理可自定，写入迁移说明）；识别为贷记卡或无法识别 → 20001（data.fields=[card_no]）。开户行由 BIN 自动带出，用户不手填支行。
  - 绑定时经实名核验服务做银行卡三要素核验（实名姓名 + 身份证号 + 卡号）：不一致 → 30307；核验服务不可用 → 不保存，按服务端错误返回，用户稍后重试。供应商是否支持三要素、单次成本，随 规划/09 CAP-X-08 验证；验证前只做本地户名比对与卡号校验，并由人工审核兜底（银行卡通道开通前不参与自动到账，BR-WDR-30 ⑪、BR-WDR-32 ①）。
  - 每个会员同一时刻只有 1 个当前收款账号：从支付宝切到银行卡（或反之）算 1 次变更，旧行置 is_current=false。
  - **核验次数上限**（2026-10-03，功能对照 G-13；按功能对照 Q-12 默认 3 次写，负责人 2026-10-06 确认（额度是否退还待财务定，见下），规划/06「功能对照待确认」；同日按评审改为调用前预占）：三要素核验按次计费，而 3xxxx 错误不核销 step_up_token（BR-WDR-01），没有上限时 5 分钟内可以反复触发收费核验。每用户每自然日（+08:00）可用于收费核验的额度为 `withdraw.payout_account_verify_per_day` 次（默认 3，后台「提现设置」可改，F-ADM-12）。
    - 额度按「已占用」算：已占用 = 当日已预占的核验次数，包括在途（已预占、供应商还没返回）、结果明确（一致 / 不一致）与结果未知的。原写法「先查次数、调用后拿到明确结果才计次」在并发提交和超时重试时限制不住实际调用次数，作废。
    - 顺序：本地校验 → 重查这个请求的幂等键、看绑定这个键的核验记录（下文「同一个键再次提交」）→ 都没有才看同一指纹已有的核验记录（复用、40901 或复核，见下文「同一账号再次提交」）→ 预占额度 → 调用供应商 → 落结果，与该键的业务结果在同一个事务里提交（一致时就是保存的事务，在里面把本地校验再做一遍，见「核验结果与保存分开」）。其中从「重查幂等键」到「创建核验记录」在同一个用户级临界区里完成（下一条）。本地校验拦下的不预占、不调用：20001（卡号格式或卡 BIN）、44001（黑名单）、30308（已被他人绑定）、本地户名比对不等的 30307、变更次数超限的 30303、提交的账号与当前账号相同。
    - 预占（2026-10-03 第 2 批第 3 轮评审后补临界区，收尾核对后在锁内先查幂等键；原写法把同一指纹的检查放在预占之外，同一张卡用不同幂等键同时首发时，几个请求都读到「没有记录」，各占一个额度、各调一次供应商）：调用供应商之前，在一个短事务里先锁该用户的 users 行（`SELECT … FROM users WHERE id=? FOR UPDATE`，即按 (app_id, user_id) 的用户级锁，与 BR-WDR-07 ①、上文「存储」一条的保存用的是同一把锁），在锁内依次：① 重查这个请求的幂等键（BR-ID-01 ④ 已查过一次，锁内再查，防止原请求在这期间已经提交）：已完成或已作废就按 ④ 返回（原样返回原响应；已作废返回 20903），不再核验；② 查有没有绑定这个键的核验记录，有就按下文「同一个键再次提交」复用，不论状态，不新建核验；③ 都没有，才重查这个指纹最近一条记录，按下文「同一账号再次提交」判定复用、40901、请求内复核或新的核验；需要新的核验时数当日已占用，未满就插入一条 reserved 记录（生成新的请求标识，记上原操作与这个幂等键），然后提交、释放锁。调用供应商与按请求标识查询都在锁外进行，不得在持锁的事务里等供应商。不得先读次数、后调用、再记次。已占用达到上限 → 30303 `data.reason=payout_account_verify_limit`，不调用供应商。并发提交（不同幂等键）时，实际发往供应商的请求数不超过剩余额度；同一张卡并发首发时只有第一个请求预占并调用，其余在锁内看到租约内的 reserved，返回 40901，不新占额度。另加两个部分唯一约束兜底：同一 (app_id, user_id, 请求指纹) 处于 reserved 或 unknown 的记录至多一行；同一 (app_id, user_id, 幂等键) 的核验记录至多一行，不论状态（收尾核对后补）；插入违反任一约束时按 40901 处理。后台任务与请求里的接管、复核都是带原状态条件的更新（例如只把仍是 reserved 的改为 unknown），互不覆盖。
    - 核验记录 payout_account_verify_attempts，一次预占一行：user_id、核验日期、状态（reserved 在途 / matched 一致 / mismatched 不一致 / unknown 结果未知、复核中 / expired_unresolved 到期仍未查明 / released 已退还）、供应商请求标识 vendor_request_id（预占时生成，这次核验的调用与之后的查询都用它）、请求指纹（实名记录 ID 加卡号 HMAC，不存明文卡号）、预占时刻 reserved_at、转为结果未知的时刻 unknown_at、得到结果的时刻 resolved_at；收尾核对后另记发起它的原操作 origin_action（固定为收款账号变更 payout_account_change）与原请求的幂等键 idempotency_key，同一个键至多一条记录（上一条）。
    - 落结果（收尾核对后改：核验结果与该键的业务结果在同一个事务里提交，同一个键后到的请求在锁内要么两者都看到，要么都看不到）：一致 → 在这次请求的保存事务里（上文「保存在用户级锁内」）把记录改为 matched，与保存、该键的幂等结果一起提交；保存的校验不通过时按原码返回，记录照样改为 matched（3xxxx 连同该键的幂等结果一起提交，其余码不写幂等记录）。不一致 → 同样先锁 users 行，把记录改为 mismatched、写入该键的 30307 幂等结果，一起提交后返回 30307（锁内判到账号已进入注销的除外，见下一条）。超时、网络错误或供应商返回无法判定 → unknown，不保存收款账号，按服务端错误返回（50401 / 50301），5xxxx 不写幂等记录。三种都保留占额。供应商调用期间该键已被作废的（BR-ID-10 细则「敏感操作的幂等键」），写该键的结果时冲突，这个事务整笔回滚并返回 20903，核验记录另用一个事务落下结果。
    - 落结果时账号已进入注销（2026-12-22 编排裁定 D10-4358，代理补全的默认，00 §8 第 ① 类；负责人可改）：供应商答「不一致」、而锁住 users 行后判到账号已进入注销的，核验记录照样改为 mismatched、占额照记，返回 10007（BR-ID-27 细则「写库时再判一次账号状态」），不写该键的幂等结果；撤回注销后用同一个键再提交，按已有结果应答（下文「同一个键再次提交」），不再调用供应商。答「一致」的照上一条原写法：记录改为 matched，保存不通过按原码返回，不写幂等记录。
    - 核验记录是另一个键留下的（2026-12-22 编排裁定 D10-4367，代理补全的默认，00 §8 第 ① 类；负责人可改）：这次请求复核或复用了别的键的核验记录，因账号已进入注销返回 10007 的，撤回注销后用这次请求的键再提交，也按那条记录的结果应答，不再调用供应商、不新占额度：matched → 走保存（不看复用有效期）；mismatched → 返回 30307，并写入这个键的幂等结果。只限同一用户、同一张卡（请求指纹与核验要素都相同），且自最近一次返回 10007 起不超过 30 天（与幂等记录的一般保留期相同，BR-ID-30 ⑤；撤回后再提交、又用到那条记录并再次返回 10007 的，从这一次重新起算，没有用到记录就被拦下的不重新起算，2026-12-23 编排裁定 D10-4435）；有一项不符就按一次新的核验处理。没有用过这条记录的其他键，照下文「同一账号用另一个幂等键再次提交」。
    - 在途租约（2026-10-03 第 2 轮评审后补；原写法没有规定预占之后进程中断怎么办，记录会永远停在 reserved）：reserved 记录自 reserved_at 起 `withdraw.payout_account_verify_inflight_timeout_sec` 秒内算在途（默认 60 秒，代理补全的默认假设：供应商接口的单次调用按不超过 10 秒计，留出余量）。超过这个时间仍是 reserved 的，说明处理它的进程没有走完——预占已提交但还没调用供应商，或供应商已经返回但结果没来得及落库。后台任务接管这类记录：置为 unknown、记 unknown_at，进入复核；请求处理中碰到租约已过的 reserved 记录，同样先接管。接管不退还占额。
    - 结果未知的复核：对 unknown 记录，用原 vendor_request_id 向供应商查询那次请求的结果，不重发核验请求（重发可能再计一次费）。查到一致 → matched；查到不一致 → mismatched；供应商明确答复没有这次请求 → 直接记为终态 expired_unresolved。后台任务定时复核，同一账号再次提交时也在请求里同步复核一次（见下文「同一账号再次提交」）。后台的接管与复核只更新核验记录，不写收款账号。
    - 复核的终点：自 unknown_at 起 `withdraw.payout_account_verify_recheck_minutes` 分钟内（默认 30 分钟，代理补全的默认假设）仍查不到结果的，记为终态 expired_unresolved，并向运营告警（含用户 ID、核验日期与请求标识，不含卡号；夜间按规划/01 F-OBS-02 的分类处理）。供应商不支持按请求标识查询时（规划/09 CAP-X-08 未知项），复核无从进行，同样到期记终态。到期记终态的记录不退还当日已占的额度。
    - 同一账号用另一个幂等键再次提交（请求指纹相同，不论是不是同一天；收尾核对后，幂等键相同的先按下一条「同一个键再次提交」处理，不走这一条）：看该用户这个指纹最近一条记录的状态。reserved 且在租约内 → 40901，不新占额度、不调用供应商。unknown（复核中）→ 先在这次请求里按请求标识复核一次：得到一致就继续走这次请求的保存，得到不一致返回 30307，仍没有结果 → 40901。matched 且在复用有效期内 → 复用这条记录，不调用供应商、不新占额度，继续走这次请求的保存。其余状态（mismatched、expired_unresolved、released、已过复用有效期的 matched）或没有记录 → 按一次新的核验处理，新预占 1 个额度、生成新的请求标识。40901 只出现在前两种情形，而租约与复核期限都有终点，所以同一个账号不会一直被挡在 40901。
    - 同一个键再次提交（收尾核对后补；原写法只按指纹判定：原请求 R1 用键 K 核验时客户端超时，用户确认产生同键 R2，R2 在幂等检查处查不到记录、停在临界区之前；R1 随后提交「不一致」与 K 的 30307；R2 进了临界区只看到这个指纹最近一条是 mismatched，按新的核验再预占、再收一次费，最后的幂等冲突挡得住第二次保存，撤不回第二次收费）：带同一个键的请求在「预占」① 没有拿到该键的结果时，找绑定这个键的核验记录，有就复用，不论状态——reserved 或 unknown（租约已过的 reserved 照常先接管为 unknown）→ 40901，不调用供应商，也不在请求里复核，等后台复核落下结果；matched → 用这条记录走保存（不看复用有效期，这是这个请求自己的核验结果）；mismatched → 返回 30307，与原请求的结果相同，在同一事务里写入该键的 30307 幂等结果（原请求自己落下的不一致已在 ① 原样返回，走到这里的是后台复核或别的请求在请求里复核落下的，以及「落结果时账号已进入注销」的）；expired_unresolved → 按服务端错误返回 50401，键仍未决，用户可以再确认或放弃，放弃之后用新键提交才按一次新的核验处理。任何情况都不为同一个键新建核验记录、新占额度或再向供应商发核验请求。
    - 核验结果与保存分开（2026-10-03 第 2 轮评审后补；原验收让后台复核拿到「一致」后直接保存收款账号，会把用户之后完成的换绑改回去）：核验记录只回答「这张卡与实名是否一致」，不代表一次绑定。后台的接管与复核只改核验记录，不写 payout_accounts，不代替用户完成绑定或换绑。保存只发生在用户自己的请求里：这次请求拿到「一致」之后（当场调用供应商得到、请求内复核得到、复用已有的 matched 记录，或用同一个键已有的 matched 记录），按上文「保存在用户级锁内」在 users 行锁里重读并校验二次验证（step_up_token，成功时核销）、当月变更次数、黑名单、是否已被其他会员绑定（30308）与当前绑定状态，全部通过才写入；哪一项不通过就按原码返回，核验记录保持 matched，有效期内还能再用。
    - 复用有效期：matched 记录自 resolved_at 起 `withdraw.payout_account_verify_reuse_hours` 小时内，可以被同一用户、同一指纹的提交复用（默认 24 小时，代理补全的默认假设），不再调用供应商、不再计费、不占额度。过了有效期按新的核验处理。mismatched 不复用，再次提交就是一次新的核验。
    - 额度是否退还（待财务定）：不一致、超时或报错的核验要不要退还额度，取决于供应商对这些请求是否计费（规划/09 CAP-X-08 步骤 4 的计费口径，尚未实测），实测后由财务定（规划/06 功能对照 Q-12，2026-10-06）。默认不退还：每条预占过的记录都占它核验日期当天的 1 个额度，不论最后落到哪个状态（含 expired_unresolved），到次日 00:00 +08:00 自然恢复；状态 released 留给以后定为退还的情形，默认不使用。这样在供应商对超时也计费的最坏情况下，「每人每天最多 N 次收费调用」仍然成立。
    - 供应商是否支持自带请求标识去重、按标识查询结果，同属 CAP-X-08 待验证项；验证前上限只靠预占保证，不依赖这两项能力。查不了结果时的处理就是上面的「到期记终态、解除拦截」。
    - 次日 00:00 +08:00 自然恢复，不设人工解锁；超限不核销 step_up_token、不算风控命中。以后若按 7.3 第 7 条启用支付宝侧实名核验，同样计入这一个上限。
    - 例：当日已占用 2 次，用户用 3 个不同的幂等键同时提交 3 张不同的卡 → 只有 1 个请求预占成功并发往供应商，另外 2 个直接返回 30303（payout_account_verify_limit）。
    - 例（同一张卡并发首发，第 3 轮评审的反例）：当日没有占用，用户用 3 个不同的幂等键同时提交同一张卡 → 三个请求依次取得用户级锁：第一个在锁内看到没有记录，预占 1 个额度、插入 reserved 记录后释放锁，再调用供应商；另外两个在锁内看到这条租约内的 reserved → 40901。供应商只收到 1 次调用，当日已占用 1。
    - 例（同一个键跨过结果转态，收尾核对的反例）：用户用键 K 提交卡 A，供应商 3 秒后才答复，客户端 1 秒超时，收款账号页进入待确认；用户点确认，同键同体的 R2 通过幂等检查（K 还没有记录）后停在临界区前；R1 拿到「不一致」，在 users 行锁里把记录改为 mismatched 并写入 K 的 30307，一起提交；R2 取得锁，① 重查到 K 的 30307 → 原样返回，K 结束。供应商只收到 1 次核验请求，当日已占用 1。若 R2 在 R1 的供应商调用返回之前就进了临界区：① 没有 K 的结果，② 找到绑定 K 的 reserved 记录 → 40901，R1 随后照常落结果。
    - 例（超时）：提交后供应商超时 → 50401，记录为 unknown、占 1 个额度；用户立刻再提交同一张卡 → 不新占额度，请求里按原请求标识复核：得到「一致」→ 这次请求经二次验证、变更次数等校验后保存收款账号，当日已占用仍是原来的数；仍没有结果 → 40901。
    - 例（预占后进程中断）：10:00:00 预占成功，进程在调用供应商之前退出，记录停在 reserved。10:00:30 用户再提交同一张卡 → 40901（租约内）。10:01:00 之后后台任务接管，置为 unknown 并按请求标识查询：供应商答复没有这次请求 → 记为 expired_unresolved；此后再提交同一张卡 → 按新的核验处理，不再是 40901。供应商不支持查询时，10:31 前后到期记终态并告警，之后同样可以重新核验。
    - 例（跨日）：23:58 预占后进程中断，23:59 后台任务接管为 unknown（供应商不支持查询）。次日 00:05 用户再提交同一张卡 → 复核没有结果 → 40901；00:29 复核到期，记为 expired_unresolved 并告警。00:40 再提交 → 新的核验，占的是次日的额度；前一天占的那 1 个额度不退。
    - 例（结果迟到）：用户提交卡 A，供应商超时，A 的记录为 unknown。用户改提交卡 B，核验一致，绑定成功，当前收款账号是 B。几分钟后后台复核查到 A 的结果是「一致」→ 只把 A 的记录改为 matched，当前收款账号仍是 B。之后用户在复用有效期内再提交 A → 不再调用供应商，这次请求经二次验证、当月变更次数、黑名单等校验通过后才换成 A，并计 1 次变更。
  - 30305 的用户文案不再写“收款支付宝账号”（BR-TEXT-14 字典，见末行同步落点）。
- 开放的收款方式 `withdraw.payout_methods`（2026-09-30 负责人补充，对照花卷云「提现基础设置 · 收款方式」）：取值为 {alipay, bank_card, wechat} 的非空子集（wechat 为 2026-10-04 新增，BR-WDR-33），默认 {alipay, bank_card}（按 D12）。D12 已由负责人定为「企业支付宝 + 银行卡」，本条不改 D12，负责人 2026-10-01 确认两种都建（拍板第二批 FUND-03），7.3 第 18 条收款方式一项随之结案。关闭某方式后（默认处理）：不能新绑定或换绑到该方式（20001，data.fields=[payout_method]）；已绑定该方式的会员提交提现返回 30305（视为未绑定可用收款账号），已创建的提现单不受影响。配置变更按 BR-WDR-17 阈值流程。
- 与花卷云「提现基础设置」对照（2026-09-30）：「每月最多改提现账号 N 次」与本条 ④ `withdraw.payout_account_change_per_month` 对应，默认值见 ④。
- 同步落点（2026-09-30 负责人补充）：规划/04 §10 配置键增加 withdraw.payout_methods；规划/01 F-ADM-12 配置中心「提现设置」增加收款方式开关；规划/06 Q-B3 收款方式行按 D12 写明两种方式。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §3.2 payout_accounts / payout_account_changes 增加 payout_method、bank_card_no_cipher、bank_card_hmac、bank_name、card_bin 与 (app_id, bank_card_hmac) WHERE is_current 部分唯一索引，withdrawals 收款人快照增加 payout_method、payee_hmac；规划/04 §6.1 `PUT /v1/me/payout-account` 请求体增加 payout_method 与银行卡字段；规划/01 F-WDR-02、§4.2 页面 `PayoutAccount`（「收款账号（支付宝）」改为支付宝 / 银行卡）、J6 第 2 步；08 10_ID BR-ID-31 黑名单 HMAC 增加收款银行卡；08 12_TEXT 错误码表 30305「请先绑定收款支付宝账号」改为不限收款方式；规划/10 AC-S2-21 ③ 补银行卡绑定（卡号校验、贷记卡拒绝、户名不一致 30307、跨会员 30308、跨方式换绑计次）；规划/09 5_X CAP-X-08 未知项补银行卡三要素核验。
- **客户端查询失败与二次验证提交一致性约束**（2026-11-26，`docs/changes/20261126-同类实践对照补缺.md`）：① `GET /v1/me/payout-account` 网络或服务失败时，页面进入错误重试态，**严禁当作空结果落入「未绑定」引导流程**；② 钱包/提现页余额查询失败时按 BR-TEXT-10 保留有效快照或错误态，**严禁将余额覆盖显示为 `¥0.00`**；③ 绑定或换绑收款账号的服务端账号一致性校验复用既有 `step_up_token` 业务摘要绑定 `bsum`（收款方式 + 规范化账号 HMAC，不符返回 `10003`，见 BR-ID-08 细则「绑定业务摘要」、规划/04 §5 `step-up`）与实名姓名校验（BR-WDR-02 正文 ①），**不新增额外服务端安全机制**；客户端须在发起二次验证后锁定待提交收款方式与账号输入，或在用户修改收款方式 / 账号时由客户端丢弃已取得的 `step_up_token`（只是本机不再使用，不新增服务端吊销）并要求重新完成二次验证后方可提交（避免因摘要不符被 `10003` 拒绝）。

#### BR-WDR-03 细则 · 申请校验顺序与错误码

- 状态：默认假设
- 默认值：错误码本身已在 规划/04 §7 确认。以下为本条新定：校验顺序、步内优先级、reason 枚举、前置与 ⓪ 的位置、rules 接口跳过哪些步骤。
- 决策人：代理可自定
- 依赖平台能力：无
- 取代：
  - 后端功能规划 §2.9 申请校验：「失败码 30201–30209 与 GET /v1/withdrawals/precheck」
  - PRD v2.1 §11.5：「申请条件只列实名、余额、最低额、无负余额（未列收款账号与 step-up）」
  - 本条旧版 ⑭：「风控命中 → 不拒绝，按 BR-WDR-29 打 risk_flags，进入人工审核」（旧口径所有单都人工审核，D10 旧版）
  - 本条旧版 ③a：「收款支付宝 HMAC」（扩为收款账号 HMAC，含银行卡）
  - 本条 2026-09-30 第一批版 ⑭：「命中任一标签的单不得自动打款，转人工审核」（改为按 BR-WDR-30 ⑫ 的阻断标签判定）
  - 本条 2026-09-30 第一批版 ⑪：「daily_count → monthly_count → payee_daily_users」（增加 payee_daily_count，BR-WDR-04）
  - 本条 2026-10-01 写法：「参数 account_type ∈ {SELF, PROMO}」「① withdraw.account_enabled.<account_type>=off → 30306」「⑧ 任一账户 available_fen <0」「⑩ 申请账户 available_fen」「⑫ 先判 PROMO 禁提，再判月额度」「rules 接口逐账户返回」（单一余额，拍板第二批 §8 ADD-06）
- 来源：规划/04 §4.2 W1、§5 幂等、§7、§6.4；规划/01 F-WDR-03；后端功能规划 §2.9 申请校验；PRD v2.1 §11.5、§14.4；docs/changes/20260930-拍板第一批.md §3 D10、D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- max_withdrawable_fen = can_withdraw ? floor_to_step(min(available_fen, withdraw.max_amount_fen, 当前收款方式的单笔上限, 未成年本月剩余额度))（当前收款方式的单笔上限取 withdraw.method_max_amount_fen.<payout_method>，为 0 或还没绑定收款账号时不计；2026-10-04） : 0。floor_to_step 按 amount_step_fen 向下取整。结果 &lt; min_amount_fen 时，返回 can_withdraw=false、block_code=30303、block_reason=below_min、max_withdrawable_fen=0。次数用尽、被冻结或存在负余额时，can_withdraw=false，max 为 0。
- 鉴权放在开关之前：签名未通过的请求不应得到业务状态信息，这样也与全局中间件的执行顺序一致。
- `data.reason` 为枚举，客户端从 `/v1/dict` 取文案。取值：`account_frozen`、`below_min`、`not_multiple`、`above_max`、`above_method_max`（2026-10-04）、`net_too_small`、`daily_count`、`monthly_count`、`payee_daily_count`、`payee_daily_users`、`self_purchase_required`、`payout_account_change_limit`、`payout_account_verify_limit`（收款账号接口专用，BR-WDR-02 细则「核验次数上限」，2026-10-03）。
- ⑤⑥⑦⑧⑩⑪⑫ 在 BR-WDR-07 的锁内再执行一次（⑤⑥ 由 D10-192 加入，2026-11-27 编排核对 D10-3494 时补写此处）。先查询、后加锁的做法不够。
- ③a 与 BR-ID-31 对齐：黑名单命中在申请时直接拒绝（44001，提示语可配），不再只作为审核标签；申请之后才登记的黑名单，已有单据由审核人按 BR-WDR-29 的 blacklist_hit 标签处理。
- 30306 只表示开关关闭；账务差异冻结（BR-FUND-19）不再返回 30306，统一记为 withdraw_holds（reason=ledger_mismatch），在 ⑦ 返回 30303 reason=account_frozen，因此自然先于 ⑧ 的 30302。
- 例：用户余额 −¥2.00（有订单被扣回），申请 ¥1 → 在第 ⑧ 步返回 30302。
- 例：申请 ¥0.50 且当日已提 1 次 → 30303 below_min（⑨ 在 ⑪ 之前；⑨ 内 below_min 在 not_multiple 之前）。申请 ¥5,000.50 → not_multiple。
- 例：amount_fen=-100 → 20001，不进入 ⑨。
- 例：withdraw.enabled 已关，客户端重放此前成功的同 key 请求 → 返回首次的成功结果（⓪ 在 ① 之前）。
- 提交接口的检查顺序（编排裁定 D10-217、D10-233 ①，2026-10-23；B2-05d 按此实现并经 Codex money r4 逐项核对）：`POST /v1/withdrawals` 过了前置与 ⓪ 之后，依次判定 ⓪a 最低支持版本（BR-ID-01 ④a，10405）→ ① 提现开关（30306，按 BR-WDR-07 随幂等键保存）→ ③ 封禁（10006，即 BR-ID-01 ⑤）→ BR-ID-01 ⑥–⑪ 中适用于本接口的各步（含 ⑨ 未实名 30304；提现申请不要二次验证，没有 ② 与 BR-ID-01 ⑫）→ BR-ID-01 ⑬ 限流 → 本条 ③a 起的其余各步（④ 已在平台阶段判过）。2026-11-14 前在 ① 与 ③ 之间还有「② step-up（10003，不写幂等结果）」，随提现免二次验证取消（负责人 2026-11-14，`docs/changes/20261114-提现免二次验证.md`）。
  - 所以 `withdraw.enabled=off` 时提交直接返回 30306；同键重放得到同一个 30306（⓪ 在 ① 之前）。开关关闭且用户被封禁时同样返回 30306。
  - 未实名 30304 先于 ③a、③b 判定，与 D10-166 时相同，本次不变。
  - 只有提现申请这样排；`PUT /v1/me/payout-account` 等其他接口仍按 BR-ID-01 的顺序，不受影响。
  - rules 接口照旧按本条原文顺序判定、跳过 ②，开关关闭时直接以 block_code=30306 显示关闭状态（BR-WDR-07 细则「前置步骤的回流」）。
  - 推翻的写法（编排裁定 D10-166，2026-10-22）：「`POST /v1/withdrawals` 先按 BR-ID-01 的顺序过平台阶段（含 ⑨ 30304、⑫ 10003），通过后才进入本条 ① 起的处理器校验，与 `PUT /v1/me/payout-account` 一致；所以 `withdraw.enabled=off` 而请求没带 step-up 时，提交接口先返回 10003，不是 30306」。D10-233 ① 推翻其中「平台阶段（含 10003）先于 ①」那半句，原因是开关关闭时不该先让用户做二次验证。
- 后端功能规划中的 30201–30209 编号作废，以 规划/04 §7 的 3030x 为准。映射：30201→30301、30202→30302、30203→30303、30204→30304、30205→30305、30206→30307、30207→30303（daily_count 等）、30208→30306（提现总开关）或 30303 reason=account_frozen（会员禁止提现 withdraw_disabled，本主题记为 withdraw_holds reason=manual）、30209→30309。
- ⑥a 劳务协议（BR-WDR-31，D12 负责人 2026-09-30）：放在收款账号与姓名校验之后、冻结与金额校验之前，与 J6 流程顺序（实名 → 绑定收款账号 → 签署劳务协议 → 输入金额）一致。复用 10004 + `data.consent_type`（与 BR-ID-11、BR-ID-12 同一机制），不新分配 3xxxx 码：码号分配由代理自定（00 §9，C-03；7.3 第 16 项）。rules 接口不跳过 ⑥a。
- ⑭ 与自动到账的衔接（D10 负责人 2026-09-30；2026-09-30 负责人补充后修订）：风控命中仍不拒绝申请；risk_flags 中属于 BR-WDR-30 ⑫ 阻断标签的，该单判为转人工；首提、当日入账与三项预警对自动到账的作用由 BR-WDR-30 ④⑥⑧ 判定。
- 同步落点（2026-09-30 负责人补充）：08 12_TEXT 错误码表与 /v1/dict withdraw_reason 增加 30303.payee_daily_count 文案；规划/04 §7 30303 的 reason 枚举增加 payee_daily_count。
- C-03（码号分配）由代理自定（00 §9），C-09（冻结记录方式）已由负责人 2026-10-01 确认（拍板第二批 FUND-12）。⑦ 纳入 appealing(prev=frozen)、③ 的 banned 含 appealing(prev=banned)（BR-WDR-05）：按 C-28 默认处理，已由负责人确认 2026-09-30。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §7 错误码 10004 行来源条目增加 BR-WDR-03、BR-WDR-31；规划/04 §6.4 `GET /v1/withdrawals/rules` 说明补 block_code=10004（labor_agreement）；08 12_TEXT 错误码表 10004 的客户端动作补 consent_type=labor_agreement → 弹劳务协议签署组件；规划/10 AC-S2-21 补「未签劳务协议 → 10004」步骤；规划/01 J6 第 2 步补签署劳务协议。

#### BR-WDR-04 细则 · 金额与次数限制默认值

- 状态：已确认（负责人 2026-10-01，拍板第二批 §8 ADD-06：每人每日 1 次、每月 10 次；ADD-03：限额等经营数值开发期用占位值，上线前由超管在后台填写，之后随时可改、立即生效；原为默认假设）
- 默认值（占位值）：最低 ¥1、整元步长、单笔上限 ¥5,000、每人每日 1 次 / 每月 10 次、同一支付宝每日 1 个会员、90 天自购门槛关闭。来源：沿用 规划/06 Q-B3；步长沿用后端功能规划。
- 决策人：负责人（机制）；数值由超管在后台填写
- 依赖平台能力：无
- 取代：
  - 后端功能规划 §2.9：「同一支付宝账号每天 2 次」
  - PRD v2.1 §11.6：「提现限制初值：每月改收款账号 1 次（其余与规划/06 相同）」
  - 本条旧版：「同一收款支付宝（按快照 alipay_hmac）每自然日被不同会员使用」（扩为收款账号 HMAC）
  - 本条 2026-10-01 前写法：「每个会员每自然日 ≤ daily_count_per_user（默认 1）、每自然月 ≤ monthly_count_per_user（默认 10），均按 SELF+PROMO 两账户合计」（每日次数改为按账户分别计，拍板第二批 FUND-19；每月次数仍两账户合计）
  - 本条 2026-10-01 写法：「每个会员每个账户每自然日 ≤ daily_count_per_user（默认 1，SELF、PROMO 分别计，拍板第二批 FUND-19）」（单一余额，§8 ADD-06 改为每人每日 1 次，FUND-19 不再适用）
- 来源：规划/06 Q-B3；规划/01 F-WDR-03、J6；规划/02 §8.1 日切；后端功能规划 §2.9；参考_花卷云查漏底稿 §7；docs/changes/20260930-拍板第一批.md §3 D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §3.2 提现基础设置、§3.4 条件模式（本地原始资料，不进仓库）；docs/changes/20261001-拍板第二批.md FUND-19、§8 ADD-03、ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 驳回和打款失败不占次数，保证“打款失败 → 改账号 → 当日重提”走得通（BR-WDR-25 对账号类失败码提示可以改账号重试）。
- 提现页的金额输入与提交后去向（2026-10-03，功能对照 G-72；金额与次数的取值不变，本条只规定页面怎样用 `GET /v1/withdrawals/rules` 的结果，字段形状见 规划/04 §6.4）：
  - 页头：显示可提现余额（rules 返回的 withdrawable_fen，与钱包同一口径，BR-FUND-18）与今日、本月还可提现的次数；max_withdrawable_fen 小于可提现余额时，输入框下另显示「本次最多可提 {max}」（差额来自单笔上限、当前收款方式的上限、步长或未成年人额度，BR-WDR-03 细则）；can_withdraw=false 时不显示这一行，按 block_code 显示原因并引导（BR-WDR-07 细则「前置步骤的回流」）。
  - 【全部提现】：直接填入 rules 返回的 max_withdrawable_fen——服务端已按 BR-WDR-03 细则取可提现余额、单笔上限、当前收款方式的上限与未成年人剩余额度中的最小值，并按步长向下取整；客户端不自己重算，为 0 或 can_withdraw=false 时按钮置灰。
  - 金额输入：按元输入，换算成分时只用整数运算（BR-TEXT-10），不用浮点；客户端按规则接口返回的限制值做输入时提示和金额框下的限额说明，不写死数值；提交时仍以 BR-WDR-03 ⑨ 为准（负责人 2026-12-05 定，`docs/changes/20261206-App界面二次改进稿回写.md`；限制值由规则接口下发待契约补齐，见 规划/04 §6.4 `GET /v1/withdrawals/rules`。原写「最低额、步长与上限的校验以提交时 BR-WDR-03 ⑨ 为准，客户端不另写一套」）。
  - 预估：用户输入金额后（停顿约 0.5 秒），客户端带 `amount_fen` 再取一次 rules，显示服务端估算的手续费、代扣个税与预计到账（est_fee_fen、est_tax_fen、est_net_fen；算法按 BR-WDR-19、BR-WDR-20），并注明以实际到账为准；手续费与税额都为 0 时只显示预计到账。客户端不自行计算税费。估算不校验金额，金额合不合规仍以提交结果为准；can_withdraw=false 时估算字段为空。
  - 估算响应的归属（2026-10-03 第 1 轮评审后补）：提现页每次请求 rules 都在本页面实例里编一个递增的请求序号（输入框里有合法金额时请求都带 amount_fen，包括从前置步骤回到本页时的重新取数），并记下发请求时的账号与金额。估算只取带 amount_fen 的响应，且四项都对得上才显示：① 当前登录的账号与发请求时相同；② 仍是发请求的那个提现页实例——提现页关闭（返回上一页或退出登录）后再进来算新实例，旧实例的响应一律丢弃；去前置步骤再回来时提现页还在导航栈里，仍是同一实例；③ 序号是这个页面实例最新发出的一次；④ 发请求时的金额等于输入框当前换算出的金额。任一项对不上就丢弃这条响应，页面不变。
  - 输入一变化旧估算立即失效（2026-10-03 第 1 轮评审后补）：改数字、点【全部提现】或快捷档位时，估算行马上换成「计算中…」（withdraw.estimate.calculating），停顿后再发新请求；清空输入、或换算后不是正整数分时不发请求，估算行隐藏。估算请求失败或超时时估算行隐藏，不影响提交，输入再变化时重新请求。页头、上限与档位取本页面实例已经应用过的最新序号的结果，序号更旧的响应不覆盖它。估算只是参考：申请成功后，以提现单固化的手续费、税额和净额为准（BR-WDR-19、BR-WDR-20）。
  - 快捷金额档位（可选，UI 稿采用时实现）：只显示服务端在 rules 里给出的档位（quick_amounts_fen，可为空数组）；服务端只给满足最低额、步长且不超过 max_withdrawable_fen 的档位，客户端不另加。
  - 规则入口：页底链接帮助中心的提现规则文章（`/v1/config.help_links.withdraw_rules`，未配置时不显示）；文章里的数值由配置变量渲染（BR-TEXT-13）。
  - 提交成功：进入刚提交的这张提现单的详情（打开 `WithdrawRecords`，参数 `withdrawal_id` 定位到该单，规划/01 §4.2），同时刷新钱包摘要；没有收到结果时不跳转，按 BR-ID-10 细则「敏感操作的幂等键」进入待确认状态；被拒时按错误码处理（BR-WDR-03、BR-WDR-07 细则「前置步骤的回流」）。
  - 文案键见 BR-TEXT-14 表 C（withdraw.\*）。
- 同账号跨会员的规则只数“其他会员”：同一会员的提现不触发这一条。
- 例（默认值）：会员 10-12 09:00 提 ¥50（审核中），11:00 再提 ¥20 → 30303 reason=daily_count（每人每日 1 次，ADD-06）。如果 09:00 那笔在 10:30 被驳回，11:00 再提也可以提交。
- 例：¥12.50 → 30303 reason=not_multiple；¥5,000 通过；¥5,001 → above_max。
- 近 90 天自购门槛 `withdraw.self_purchase_90d.enabled` 默认 false。开启后，要求存在 buy_type=self、归属于该会员的子订单，其 received_at（确认收货时间）∈ [申请时刻 − 90×24 小时, 申请时刻]，且当前状态满足 BR-FUND-01 的 platform_status ∈ {RECEIVED, SETTLED} 且 rebate_status ∈ {WAITING, CREDITED}（不含 VOID、CLAWED_BACK；部分退款后仍为 WAITING / CREDITED 的计入）；否则返回 30303 reason=self_purchase_required。映射说明：对应 规划/04 单一 order_status 的 RECEIVED、CREDITED、SETTLED（不含 INVALID、CLAWED_BACK），换算按 BR-FUND-01「与 规划/04 单一 order_status 的映射」。
- 门槛金额 `withdraw.self_purchase_90d.min_fen`（默认 0 分，表示只要求存在 1 单）：开启且 >0 时，另要求上述子订单中该会员自购返利份额（入账前取当前预估，入账后取已入账金额，单位分）合计 ≥ 该值，否则同样返回 30303 reason=self_purchase_required。来源：后端功能规划 §2.9 申请校验「或自购收货佣金低于阈值」。
- max_amount_fen 不允许为 0 或超过 payout.single_cap_fen。超过单笔打款上限的单在 payout 复核时只会反复 W9，永远打不出去。
- 按会员等级设置不同限制放到 P1。
- 配置变更由超管或被勾选该权限的账号修改后生效（BR-WDR-17；二次验证按 BR-ID-34）。
- 按 C-01 默认处理，已由负责人确认 2026-09-30。
- 2026-09-30：同一收款账号跨会员的计数由 alipay_hmac 扩为收款账号 HMAC（含银行卡，BR-WDR-02），取值不变。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §3.2 withdrawals 索引 (payee_alipay_hmac, created_at) 改为 (payee_hmac, created_at)。
- 同一收款账号每日申请次数 `withdraw.payee_daily_count`（2026-09-30 负责人补充，对照花卷云「同一支付宝账号每天最多申请 N 次」）：默认 2，占位值、上线前超管在后台填写（负责人 2026-10-01 确认，拍板第二批 §8 ADD-03；取值依据见私有材料）；0 表示不限。计数口径与本条其他次数相同（created_at 落在该自然日、status ∉ {REJECTED, FAILED}，按快照收款账号 HMAC 跨会员合计，含本次）；超限返回 30303 reason=payee_daily_count，在 BR-WDR-03 ⑪ 内排在 monthly_count 之后、payee_daily_users 之前；锁内复核依靠 BR-WDR-07 ③ 的收款账号 advisory lock。说明：在默认 payee_daily_distinct_users=1、daily_count_per_user=1 下，同一账号当天最多 1 单，本项默认 2 不会先于前两项命中；放宽前两项时才起作用。
- 会员等级限制（对照花卷云「等级限制」「限制提示」，两项在花卷云标「定」）：`withdraw.allowed_member_levels`（可提现的会员等级集合）默认空，表示不限；`withdraw.level_limit_tip` 默认空。本系统 MVP 尚未定义会员等级体系，定义前保存时只接受空值；等级体系定义时（P1）再定拒绝码与校验位置。
- 与花卷云「提现基础设置」「条件模式」其余各项的对照（2026-09-30，未改本条默认值，差异登记 7.3 第 18 条；数值按拍板第二批 §8 ADD-03 为占位值、上线前超管在后台填写，负责人 2026-10-01 确认）：
  - 倍数限制：对应 `amount_step_fen`（默认 100 分，即整元）。
  - 金额限制（单笔至少）：对应 `min_amount_fen`（默认 100 分，即 ¥1）。
  - 同一会员每天 / 每月最多申请次数：对应 `daily_count_per_user` / `monthly_count_per_user`（花卷云未写明 0 的含义，本条写明 0 表示不限）；本条默认 1 / 10（每人，拍板第二批 §8 ADD-06；FUND-19 按账户分别计已不适用）。
  - 每月最多改提现账号次数：见 BR-WDR-02（一致）；收款方式：见 BR-WDR-02 `withdraw.payout_methods`。
  - 条件模式（两档「本月确认收货佣金 / 订单笔数」门槛、不满足时禁止提现或收手续费、近 30 天订单限制、提现扣费）：MVP 不限制、不收费，与 BR-WDR-19（手续费 0，已确认）、BR-WDR-27（条件模式不在 MVP，已确认）一致，本次不新增配置。近 30 天订单限制与本条近 90 天自购门槛（self_purchase_90d）窗口不同，未合并。
- 同步落点（2026-09-30 负责人补充）：规划/04 §10 配置键增加 withdraw.payee_daily_count、withdraw.allowed_member_levels、withdraw.level_limit_tip；规划/04 §7 30303 reason 枚举增加 payee_daily_count；08 12_TEXT 30303.payee_daily_count 文案；规划/01 F-WDR-03 与 F-ADM-12 提现设置补上述配置项；规划/06 Q-B3 金额与次数限制行同步本条默认值；规划/10 AC-S2 补同一收款账号每日申请次数用例。

#### BR-WDR-05 细则 · 提现阻断：负余额与冻结

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md FUND-12：负余额禁提、未打款单自动驳回抵扣；§8 ADD-06 改为单一余额：余额为负即禁提，未打款的提现单自动驳回并抵扣，不再有「另一账户」挂起；原为待决策，C-08）
- 默认值：余额为负即禁提（与 BR-FUND-11 一致）。负余额引起的阻断按 (a) 自动驳回未打款单并抵扣；风控冻结与 withdraw_holds 引起的阻断不改单据状态、审核照常；冻结只用 withdraw_holds 表记录，账务差异冻结（BR-FUND-19 的 LEDGER_MISMATCH）作为其 reason=ledger_mismatch。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - 本条旧版：「阻断（含负余额）不会自动改变单据状态，W2 审核通过不受影响」（负余额部分改按 (a)）
  - BR-FUND-21 旧正文（负余额时未打款提现单的守卫、事件、驳回、PAYING 处理与例子，2026-09-30 并入 (a) 与本细则，BR-FUND-21 只保留编号）
  - 规划/04 §4.2 W2：「APPROVE 守卫：审核人有权限且已 step-up（未校验账户非负）」（原登记于 BR-FUND-21）
  - 规划/04 §4.2 W4：「EXECUTE 守卫：执行人 ≠ 审核人；超额需第二人审批；企业账户水位充足（未校验账户非负）」（原登记于 BR-FUND-21）
  - BR-FUND-19：「冻结方式：写 users.withdraw_blocked_reason=LEDGER_MISMATCH，提现申请返回 30306」（改为 withdraw_holds reason=ledger_mismatch，申请返回 30303 reason=account_frozen）
  - 本条旧版 reason 值 `invariant_fail`（改名为 ledger_mismatch，含义不变：日终不变量校验或入账证实核对发现差异）
  - 本条 2026-10-01 写法：「SELF 或 PROMO 任一账户 available_fen < 0」「为负账户下…单 W3 驳回；另一账户（未变负）的 PENDING_REVIEW、APPROVED 单不驳回，置 withdrawals.blocked_reason=NEGATIVE_BALANCE_OTHER…两个账户 available_fen 都 ≥ 0 时自动清空」「30302 带 data.account 指明为负的账户」（单一余额，拍板第二批 §8 ADD-06）
  - 本条 (a) 2026-10-03 前写法：「PAYING 且尚未发出转账的单在 payout 复核（BR-WDR-13 ③）走 W9（hold_reason=member_blocked），回到 APPROVED 后立即按本款处理」「余额恢复 ≥0 后自动清空」（account.went_negative 被消费时单据还在 PAYING、之后才经 W9 回到 APPROVED 时，由什么再触发驳回没有写；余额回正由什么触发清空 blocked_reason 也没有写，读法不同会出现「先核销坏账、之后又把这张单付出去」）（2026-10-03 资金规则对齐（负责人批准），方案 §6.16，同-21）
  - 本条细则「解除 manual、recon_diff、ledger_mismatch」2026-11-23 前写法：「需 step-up 并记审计…档位为动态码档——关闭差错单随单解除 recon_diff、ledger_mismatch 冻结，与后台人工解除提现冻结同档」「由持 `risk.freeze` 的账号在提现冻结记录上逐条解除（同为动态码档，04 §11.2）」（2026-11-23 定后台二次验证三档：关闭差错单随单解除冻结与人工解除提现冻结记录都为 sudo，属「解除提现冻结」，前者与解除提现冻结同效、防绕过，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/01 F-SET-04、F-SET-06；规划/02 §8.4；规划/04 §3.2 users、§4.2 W1、§7；PRD v2.1 §11.7、§14.4；后端功能规划 §2.9；08 §6 BR-FUND-11、BR-FUND-19、BR-FUND-21；docs/changes/20261001-拍板第二批.md FUND-12、OPS-07、§8 ADD-06；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 负余额是用户欠平台的钱，余额为负即禁提，未打款单的冻结额直接抵扣负数。
- `available_fen = 0` 不算负余额。
- risk_state=frozen 仍表示风控冻结，由风控模块维护，与 withdraw_holds 各自独立判断。
- 例：因扣回余额变成 −¥3.20 → 申请返回 30302；后续入账补到 ¥0 后恢复。
- 例（未打款单）：available=0、frozen=¥10（PENDING_REVIEW 单 ¥10），订单扣回 ¥3 → available=−¥3 → 系统 W3 驳回该单（NEGATIVE_BALANCE），WITHDRAW_RETURN ¥10 → available=¥7、frozen=0；推送「提现未通过」，原因文案「有订单被扣回，冻结金额已用于抵扣」；提现记录的副文案按 BR-WDR-25 分支表 rejected_offset 一行，不说「已退回可提现余额」（编排裁定 D10-233 ②，2026-10-23）。
- 例（部分扣回）：available=0、frozen=¥10，扣回 ¥3 → available=−¥3 → 驳回 → available=¥7；用户可重新申请 ¥7。
- 例（PAYING 未发出）：available=0、frozen=¥10，单据已 PAYING 但 payout 进程尚未写 kind=transfer 尝试记录，此时扣回 ¥10 → available=−¥10 → payout 复核走 W9 回到 APPROVED（member_blocked）→ 提现模块随即 W3 驳回：WITHDRAW_RETURN ¥10，available=0。若扣回时已写 transfer 尝试记录 → 不拦截，按打款结果完成，available 保持 −¥10。
- 例（W9 之后的第二次触发，2026-10-03 资金规则对齐 E-31）：available=0、frozen=1000（一张 PAYING 单，尚未写转账尝试），订单扣回 1000 → available=−1000；account.went_negative 被消费时单据还是 PAYING，不处理；随后 payout 复核发现会员阻断，W9 回到 APPROVED，同一事务入队负余额处理任务 → 消费者在锁内重读余额仍为负 → W3 驳回（NEGATIVE_BALANCE），WITHDRAW_RETURN 1000，available=0。没有坏账，也不会在之后核销后又把这张单付出去。
- 例（回正清理）：有转账尝试的 APPROVED 单置了 blocked_reason=NEGATIVE_BALANCE；之后一笔入账使 available 由 −300 变为 +200 → 同一事务清空 negative_since 与该单的 blocked_reason。
- 为何驳回而不是暂停：冻结额直接抵扣负数，敞口立即消失，无需维护解除逻辑。已提交支付宝的单拦截会造成结果未知，所以已发出转账的 PAYING 不拦截。
- 例（风控冻结）：R2 发现该会员有重复打款差错单 → 追加 withdraw_holds（reason=recon_diff）。该会员的单据状态不变，审核人仍可审核通过；APPROVED 单在执行批次时被跳过。
- 解除 manual、recon_diff、ledger_mismatch：由财务在差错单关闭后操作并记审计（ledger_mismatch 的解除时点与 BR-FUND-19「差错单关闭时解除」一致）；关闭差错单随单解除 recon_diff、ledger_mismatch 冻结，须 sudo 二次验证，属「解除提现冻结」（与解除提现冻结同效，防绕过；2026-11-23 起取代 2026-11-20 定的动态码档，BR-ID-34）。余额缓存与分录合计不一致、被系统自动更正成功的情形不新增 ledger_mismatch 冻结，没有冻结可解（BR-FUND-19 细则「差异以分录为准修正」）。差错单经调账置为 adjusted 的（2026-11-21 方案 B，BR-FUND-24 ⑨），冻结不随调账解除，也不能再经关闭差错单解除，由持 `risk.freeze` 的账号在提现冻结记录上逐条解除（sudo 二次验证，属「解除提现冻结」，BR-ID-34；04 §11.2）。manual_failed_watch 到期后自动失效（BR-WDR-15）。
- 后端功能规划 §2.9 的「会员禁止提现 withdraw_disabled（风控或客服设置）」在本主题记为 withdraw_holds reason=manual。
- appealing（申诉中）按申诉前状态取效果（BR-ID-36）：prev_risk_state=banned → 申请返回 10006；prev_risk_state=frozen → 申请返回 30303 reason=account_frozen，已有非终态单按 (b) 处理。与 BR-CALC-13 对 appealing 延后入账一致。
- 冻结时的【提现】按钮（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §3；规划/06「2026-10-05 设计审查待确认」第 10 项）：提现被冻结阻断时（risk_state=frozen，含申诉前为 frozen 的 appealing；withdraw_holds 造成的冻结对外同样是 account_frozen，做法相同），钱包页【提现】不置灰，用户可以点，点了提示原因，文案取 BR-TEXT-14 表 B `error.30303.account_frozen`（不透露冻结来源），不能提交申请。客户端按 `GET /v1/withdrawals/rules` 返回的 can_withdraw=false、block_code=30303（原因 account_frozen）判断；提示出在钱包页还是进入提现页后出，按设计稿。负余额（30302）与提现总开关关闭（30306）仍按 BR-TEXT-01 置灰，不受本项影响；封禁（10006）按 BR-ID-31。
- C-08 已由负责人决定（拍板第二批 FUND-12），与默认一致，单一余额后按 §8 ADD-06 简化；C-09（冻结只记 withdraw_holds）已由负责人 2026-10-01 确认（拍板第二批 FUND-12）。appealing 纳入提现阻断按 C-28 默认处理，已由负责人确认 2026-09-30；2026-10-01 拍板第二批 OPS-07：订单申诉只标记该订单申诉中、不改 risk_state，只有账户申诉（封禁、冻结）进入 appealing 并构成阻断（BR-ID-36）。

#### BR-WDR-06 细则 · 未成年人提现限制

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md §8 ADD-06：14–18 周岁用户提现整体受每月 ¥200 上限约束，入账时已识别为未成年的推广份额归平台（沿用 BR-ID-26 (b)）；原为待决策，决策人法务；满周岁口径 C-15 仍按 BR-ID-26）
- 默认值：14–18 周岁每月提现合计 ≤ ¥200（占位值，上线前超管在后台填写，ADD-03）；配为 0 即未满 18 周岁一律禁提（PRD v2.1 与开发任务拆解 BT-18 的选项），代码不变。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - PRD v2.1 §15 合规：「未满 18 周岁不得提现」
  - 开发任务拆解 BT-18：「实名认证接入后未满 18 岁禁提现」
  - 规划/04 §3.2 realname：「birth_year 字段（按年份判断会把接近 18 岁的未成年人判为成年）」
  - 本条 2026-10-01 写法：「① 不得提 PROMO → 30309」「② SELF：本自然月已申请额…account_type=SELF…」「④ 先判 ①、再判 ②…users 行 → SELF → PROMO 余额行」；默认值「14–18 周岁自购返利每月上限 ¥200，推广收益禁提」（单一余额，拍板第二批 §8 ADD-06）
- 来源：规划/01 §4.3 未成年规则、F-ACC-08；规划/06 Q-B3；规划/04 §3.2 realname、§7 30309、30407；后端功能规划 §12.1 B14；PRD v2.1 §15；开发任务拆解 BT-18；docs/changes/20261001-拍板第二批.md FUND-10、§8 ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 例：16 岁用户 10 月已提 ¥150（已到账），再申请 ¥60 → 150+60=210 > 200 → 30309；申请 ¥50 → 通过（余额中含识别前已入账的推广收益也一样计入同一额度）。
- 例：用户 2008-10-20 出生，2026-10-20 23:59 申请按 17 岁处理；2026-10-21 00:00 起按成年处理。
- 例：用户 2008-02-29 出生，2026 年不是闰年，adult_at = 2026-03-02T00:00+08:00。
- 存储：按 BR-ID-25 存 realname.birth_date（加密），adult_at 由其推导（可存为派生列，或校验时解密计算），不另存明文出生日期；14 周岁判定（BR-ID-26）、邀请限制（BR-INV-19）与本条共用同一 birth_date。adult_at 只供提现校验读取，后台不展示。
- 满周岁口径只在 BR-ID-26 维护（生日次日 00:00，从严），本条的 adult_at 调用同一推导函数。按 C-15 默认处理，待法务确认。
- 例：14–18 用户 10 月已申请 150 元（APPROVED）+ 已到账 40 元（PAID_API）→ 再申请 20 元 → 150+40+20=210 > 200 → 30309，remaining_fen=1000。
- 例：同一 14–18 用户并发提交 2 笔各 150 元 → 两笔都在 BR-WDR-07 的 users 行锁上排队，后到的一笔锁内复核时已申请额为 150 → 只有 1 笔成功，另一笔 30309，remaining_fen=5000。
- 例：14–18 用户 10 月一笔 100 元被驳回（REJECTED）→ 不计入，本月仍可申请 200 元。
- 限额、计数口径、加锁与 30309 只在本条维护；BR-ID-26 (d) 已改为引用本条。取代 BR-ID-26 (d) 旧写法：「计入状态 PENDING_REVIEW、APPROVED、PAYING、PAID_API、PAID_MANUAL…对该用户 ledger_accounts（account_type=SELF）行 SELECT … FOR UPDATE」（状态集合与本条 ∉ {REJECTED, FAILED} 等价，BR-WDR-08 只有 7 个状态；加锁以 BR-WDR-07 为准）。
- `max_withdrawable_fen`（BR-WDR-03 rules 接口）对未成年人：取 min(按其他规则算出的值, 本自然月剩余额度)。
- 14–18 岁本来就不开放推广收益（规划/01 §4.3）；实名识别前已入账的推广收益留在余额中，不冻结、不转移，与其他余额一起受 ① 的月额度约束，满 18 周岁时刻起不再受限（拍板第二批 FUND-10、§8 ADD-06；BR-ID-26 (c)、BR-FUND-14 ⑤）。
- 按 C-15 默认处理，待法务确认。

#### BR-WDR-07 细则 · 提现单创建、并发锁与幂等

- 状态：默认假设
- 默认值：已确认部分：同一事务内锁行、复核、建单、冻结；out_biz_no 固定不变；幂等落 PG（来源 规划/00 §6、02 §5.3、04 §5）。本条新定：先锁 users 行与加锁顺序、advisory lock、业务错误也写幂等、提现类接口的幂等记录不按 30 天清理。
- 决策人：负责人
- 依赖平台能力：out_biz_no 长度与字符集（BR-WDR-22 ⑥）
- 取代：
  - PRD v2.1 原稿（规划/00 §6 所列）：「幂等结果缓存 24 小时」
  - 规划/04 §3.2 idempotency_keys：「保留 30 天（对提现与收款账号接口不再适用）」
  - 后端功能规划 §2.9 创建：「tax_base_fen、tax_withheld_fen 字段名（统一为 tax_fen，计税基数由 amount_fen 与 tax_rule_version 推出）」
  - 本条旧版 ③：「pg_advisory_xact_lock(hashtext(app_id||':'||alipay_hmac))」（扩为收款账号 HMAC）
  - 本条旧版快照字段：「income_type（SELF→SELF_REBATE，PROMO→SERVICE_FEE）」（佣金收入统一为 SERVICE_FEE，BR-WDR-20）
  - 本条 2026-10-01 前例与验收：「同时提交 SELF ¥50 和 PROMO ¥20 → 恰好 1 单成功」（每日次数改为按账户分别计，拍板第二批 FUND-19）
  - 本条 2026-10-01 写法：「② 按 SELF → PROMO 的顺序，对该会员的两个 account_balances 行 FOR UPDATE」「快照字段 account_type」「同时提交 SELF ¥50 与 PROMO ¥20 → 两单都成功」（单一余额，拍板第二批 §8 ADD-06）
- 来源：规划/00 §6；规划/01 F-WDR-04；规划/02 §5.3、§8.1、§8.4；规划/04 §3.2 withdrawals、idempotency_keys、§4.2 W1、§5 幂等；后端功能规划 §2.9 创建；开发任务拆解 BF-06；docs/changes/20260930-拍板第一批.md §3 D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

- 客户端规则：用户每点一次【提交】生成一个新 key；同一个请求的传输重试复用原 key。请求发出后结果未知的，不得生成新 key，见下面「结果未知时」。
- 锁内再判注销状态（2026-12-22 编排裁定 D10-4358，代理补全的默认，00 §8 第 ① 类；负责人可改）：正文 ④ 列的是 BR-WDR-03 的复核项；锁住 users 行之后另按 BR-ID-27 细则「写库时再判一次账号状态」判一次，命中返回 10007，不建单、不冻结、不写幂等结果。
- **前置步骤的回流**（2026-10-03，功能对照 G-12；同日按评审改为按原始操作判定）：
  - Withdraw 页每次进入、每次从前置页返回，都重新请求 `GET /v1/withdrawals/rules`，按 block_code 引导：30304 → RealName；30305、30307 → PayoutAccount；10004 → 按 data.consent_type 打开对应的同意或签署组件（labor_agreement → LaborAgreement）；③b 待加验码 → 按 data.method 打开加验页（BR-WDR-01 细则，2026-10-06）；其余码只提示（BR-TEXT-14）。
  - 原则：提现申请被「需要用户补办才能继续」的前置条件拦下后，补办完成只回到 Withdraw，保留用户已输入的金额，不自动提交、不重放原请求；用户再次点【提交】才发起申请，用新的 Idempotency-Key（指从未出现过结果未知的 key；结果未知时不换 key，见下面「结果未知时」）。判断依据是原始操作是提现申请，不看拦下它的码属于哪一段。
  - 属于「需要用户补办」的码：10001（重新登录）、10004（任何 consent_type：隐私政策或用户协议重新同意、实名授权、劳务协议等）、10005（绑手机）、30304、30305、30307，以及 BR-WDR-03 ③b 的待加验码（BR-WDR-01 细则「旧手机号被二次放号时的提现加验」，2026-10-06）。3xxxx 的结果已写入幂等记录，用原 key 重放只会再拿到同一个错误；1xxxx 不写幂等记录，用原 key 重放会真的创建提现单，所以更不允许自动重放。
  - 可以沿用原 key 自动重发的只有不需要用户操作的 10002（单飞刷新令牌）与 10402（设备重新注册），各至多 1 次，它们不改变用户已确认的内容。重发后如果又被上一项的码拦下，按上一项处理。提现申请 2026-11-14 起不要二次验证（BR-WDR-01），不会遇到 10003；原写「10003（二次验证是同一次提交的一部分，验证通过后沿用原 key 重放）」一类只对收款账号变更等要二次验证的操作适用（BR-ID-10 细则「不适用的动作」）。
  - 提现的前置步骤不登记为 pending_action（BR-ID-10 细则「不适用的动作」）。任何情况下，用户没有再次点【提交】就不得创建提现单。
  - 原有一句「重新提交时，5 分钟内未核销的 step_up_token 可以继续用，不必重新收短信」随提现免二次验证删去（2026-11-14）。
  - 结果未知时（2026-10-03 第 2 轮评审后补，同日第 3 轮评审后加【放弃上一笔提现】、取消 24 小时过期；通用规则只在 BR-ID-10 细则「敏感操作的幂等键」维护，这里只写提现页怎么表现）：提现申请发出后没有拿到明确响应（超时、断网、进程被杀、网关错误页），这个 key 可能已经建了单，也可能没有到达服务端。此时不得换 key、不得自动重发。Withdraw 页进入「上一笔提现待确认」状态：展示上一笔的金额（取本机未决记录）与当前收款账号（脱敏，取服务端当前绑定的——确认时如果要新建，用的就是它），【提交】置灰，只有两个由用户点击的动作：【确认上一笔提现】用原 key、原请求体重发，服务端已有这个 key 的结果就原样返回（BR-WDR-03 ⓪），没有就在这一次按 BR-WDR-03 的全部校验建单；【放弃上一笔提现】经二次确认后调作废接口，服务端没有这个 key 的结果就作废它，之后先前的请求即使迟到也不会建单，已有结果就返回原结果。
  - 确认或放弃时被 10001、10004、10005 拦下的，补办完回到 Withdraw 仍是待确认状态，【提交】仍置灰。只有三种结果结束这个 key、恢复【提交】：建单成功；写入幂等记录的 3xxxx（说明这个 key 没有建单：提现单与幂等记录在同一事务里写入，BR-WDR-07 正文）；已作废（作废接口返回已作废，或确认得到 20903）。20001 等其余 2xxxx、40901、42901、5xxxx 与没有响应都不结束。
  - 未决记录不按时间过期，一直保留到 key 结束。别的账号在这台设备上登录时，上一个账号的未决 key 不发送（确认与作废都不发）。
  - 收款账号变更（`PUT /v1/me/payout-account`）按同一规则（另有 10003：二次验证通过后沿用原 key 重放，BR-ID-08）：被上述码拦下后回到收款账号页，由用户重新点保存；结果未知时收款账号页同样进入待确认状态，同样有确认与放弃两个动作。从收款账号页发起、因未实名得到 30304 的，实名完成后回到收款账号页，不去 Withdraw（08 §13.11 的 30304 行）。
  - 例：用户进 Withdraw 时规则正常，停留期间后台调高了 legal.privacy.min_version。用户点【提交】→ 10004（consent_type=privacy，BR-ID-01 ⑦）→ 弹隐私政策重新同意 → 同意后回到 Withdraw，金额还在，没有提现单 → 用户再点【提交】（新 key）→ 建单（2026-11-14 前这里还有「→ 10003 → 短信验证后沿用这一次的 key 重放」一步）。
  - 例（已建单但响应丢失）：用户提交 ¥5（key K1），服务端已建单，响应在网络里丢了。页面进入待确认状态。用户点【确认上一笔提现】时会话恰好失效 → 10001（令牌校验在幂等检查之前，说明不了 K1 有没有结果）→ 重新登录 → 回到 Withdraw，仍是待确认状态，【提交】置灰 → 再点确认 → 幂等检查命中 K1，返回原提现单。全程只有 1 笔。
  - 例（跨午夜）：同上，首次提交在 23:59，确认在次日 00:01 → 返回的仍是 23:59 那一笔，不会因为每日次数已重置而再建一笔。
  - 例（请求没有到达）：K1 在到达服务端之前就丢了。用户点确认 → 幂等检查没有命中 → 在这一次受理、建单，恰好 1 笔（2026-11-14 前这里还有「→ 10003 → 短信验证后沿用 K1 重放」一步）。
  - 例（放弃，第 3 轮评审后补）：K1 在到达服务端之前就丢了。用户点【放弃上一笔提现】并确定 → 服务端没有 K1 的记录 → 插入作废记录，返回已作废 → 页面提示上一笔已放弃，【提交】恢复。之后丢失的 K1 被送到服务端 → 20903，不建单。用户再提交（新 key K2）→ 建 1 单。
  - 例（放弃时上一笔已建单）：K1 已建单、响应丢失。用户点放弃 → 返回 outcome=completed 与原提现单 → 页面按原结果显示上一笔已提交，【提交】恢复，不插入作废记录；全程 1 单。原请求的事务已写入幂等结果、还没提交时点放弃 → 40901，页面仍待确认，稍后再点；原请求还没写到幂等结果时点放弃 → 作废成功，原请求随后写幂等结果时冲突，整笔回滚并返回 20903，不建单。
  - 例（临界时刻，第 3 轮评审的反例）：K1 创建于前一天 23:59:30。用户当天 23:59:20 点确认，请求延迟，客户端先超时。按原「24 小时过期」写法，23:59:30 记录到期、页面查不到提现就恢复【提交】，迟到的 K1 在 23:59:50 建单，用户次日 00:00 后用 K2 再提交，每日上限为 1 也能再建一单。现行规则没有按时间的解除：越过 23:59:30 与午夜，页面仍是待确认状态，【提交】置灰；用户 00:01 再点确认 → 返回 23:59:50 那一笔，K1 结束；用户看到这一笔之后再提交，才是有意的第二笔。
- `out_biz_no` 格式由代理决定，但须满足：只含 ASCII 字母和数字，长度 ≤32，全局唯一，不含用户信息，例如 `W20261012A7K3P9Q2M5X8`。支付宝实际允许的长度和字符集以 BR-WDR-22 ⑥ 的验证结果为准。
- 快照字段：`income_type`（全部为 SERVICE_FEE，BR-WDR-20，负责人 2026-09-30 补充）、收款人快照、`fee_rule_id`、`tax_rule_version`（删除 account_type，ADD-06）。
- 不变量：并发提现不会让 available 变负（规划/02 §8.4 第 6 条）。
- 例：用户可用 ¥100，两个请求（不同幂等键）同时各申请 ¥80 → 一个成功（PENDING_REVIEW，available=20，frozen=80），另一个在锁内复核失败，返回 30301。
- 例：同一会员同时提交两笔 ¥50、¥20（不同 key，daily_count=1）→ 两个事务都要先锁 users 行，因此串行执行；恰好 1 单成功，另一单返回 30303 daily_count。
- 例：同一幂等键因网络重试并发 2 次 → 首个请求未完成时，后到的请求得到 40901；客户端用同一个 key 重放后，拿到与首次相同的 withdrawal_id；只生成 1 张单。
- 例：用户用某个 key 申请得到 30301，之后余额入账，再用同一个 key 重放 → 仍返回 30301（首次结果）。
- 验收：真实 PG（不用 mock）上并发 50 次同键请求 → 只有 1 单；并发 20 个不同键 → 冻结总额 ≤ 原可用余额；同一用户当日并发 2 单 → 恰好 1 单成功。
- 2026-09-30：③ 的 advisory lock 键由 alipay_hmac 扩为快照收款账号 HMAC（含银行卡，BR-WDR-02）；快照字段增加 payout_method。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §3.2 withdrawals 收款人快照增加 payout_method、payee_hmac（与 BR-WDR-02 同一处）。

#### BR-WDR-08 细则 · 提现状态机

- 状态：默认假设
- 默认值：保留 规划/04 的 APPROVED 中间态；W8 只能从 APPROVED 进入；新增 W9（退回待执行）与 W10（24 小时未知时人工处置，一人即可，拍板第二批 §8 ADD-05；2026-11-23 起不做二次验证，BR-ID-34）。理由：APPROVED 是批次执行的前提；W8、W9、W10 的设定用于消除重复打款路径。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - PRD v2.1 §11.5：「6 态状态机，审核通过直接 PAYING（无 APPROVED）；状态名 SUCCESS_AUTO / SUCCESS_MANUAL」
  - 后端功能规划 §3.3：「通过后直接 PAYING；状态名 AUTO_SUCCESS / MANUAL_SUCCESS」
  - 规划/02 §5.3 时序图：「→ AUTO_SUCCESS」
  - 规划/04 §4.2 W8：「APPROVED / PAYING（人工确认未打出）→ PAID_MANUAL」
  - 规划/00 D10 旧版：「全部人工审核」（W2、W4 只由人执行；改为也可由系统按 BR-WDR-30 执行）
  - 本条 2026-10-01 写法：「W10（24 小时未知时双人处置）」「W3 有 fail 尝试需第二人确认」（拍板第二批 §8 ADD-05）
  - 本条细则 2026-10-03 前写法：「已有转账尝试的单不回到待审核，是为了避免重复出款（BR-WDR-12、BR-WDR-17）」与映射表「等待审核」含「经 W9 退回」的单（付款方侧失败的单其实会经 W9 回到 APPROVED，列表显示「等待审核」，与说法相反）（2026-10-03 资金规则对齐（负责人批准），方案 §6.14，同-20）
  - 本条正文 2026-10-03 前写法：「状态迁移只允许下表 W1–W10」（通道其实已成功、内部为付款方侧失败的 APPROVED 单没有迁移可走，财务再线下付或驳回都会让用户拿两份；负责人选决-08 A 新增 W11，W3、W8 加先查询守卫）（2026-10-03 资金规则对齐（负责人批准），方案 §6.14，决-08）
  - 本条 2026-11-23 前写法：默认值「W10（24 小时未知时人工处置，一人 step-up 即可…）」、W11 守卫「有权限者 step-up（权限点同 W10 未知处置）」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，W10、W11 不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/04 §2.4、§4.2；规划/01 F-WDR-05；规划/02 §5.3；后端功能规划 §3.3；PRD v2.1 §11.5；docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §4 会员提现管理（本地原始资料，不进仓库）；docs/changes/20261001-拍板第二批.md §8 ADD-05；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

| # | 从 | 事件 | 守卫 | 到 |
|---|---|---|---|---|
| W1 | — | APPLY | BR-WDR-03 全部通过 | PENDING_REVIEW |
| W2 | PENDING_REVIEW | APPROVE | BR-WDR-10；available_fen ≥ 0 且 blocked_reason 为空（BR-WDR-05 (a)）；风控冻结与 withdraw_holds 不影响审核通过 | APPROVED |
| W3 | PENDING_REVIEW / APPROVED | REJECT | 必填原因码；从 APPROVED 驳回时不得有 pending/success/unknown 转账尝试（BR-WDR-10）；hold_reason=payer_side_after_transfer 的单须先有一次查询结果为「订单不存在」或清单内的明确失败（BR-WDR-17）；系统驳回 NEGATIVE_BALANCE 只针对没有任何转账尝试的单（BR-WDR-05 (a)） | REJECTED |
| W4 | APPROVED | EXECUTE | BR-WDR-11、12（含该单没有任何转账尝试、available_fen ≥ 0、blocked_reason 为空）；execute_seq +1 | PAYING |
| W5 | PAYING 且 needs_manual=false | CHANNEL_SUCCESS | BR-WDR-14、28 | PAID_API |
| W6 | PAYING 且 needs_manual=false | CHANNEL_FAIL | BR-WDR-14、28 | FAILED |
| W7 | PAYING | CHANNEL_UNKNOWN | — | PAYING（排入查询；T+24h 置 needs_manual 并停止自动查询） |
| W8 | APPROVED | MANUAL_PAID | BR-WDR-16；hold_reason=payer_side_after_transfer 的单须先有一次查询结果为「订单不存在」或清单内的明确失败（BR-WDR-17） | PAID_MANUAL |
| W9 | PAYING | HOLD | 发出转账前复核未过（BR-WDR-13 ③），或转账返回付款方侧码（BR-WDR-17、28） | APPROVED（写 hold_reason、hold_at；清空 executor_id、executed_at） |
| W10 | PAYING 且 needs_manual=true | MANUAL_RESOLVE | BR-WDR-15 | PAID_API / FAILED |
| W11 | APPROVED 且 hold_reason=payer_side_after_transfer | CHANNEL_SUCCESS_PROVEN | 该单唯一的转账尝试 result=fail；通道成功凭证（查询返回成功，或含该 out_biz_no 的账单行，金额 = net_fen）；有权限者（权限点同 W10 未知处置；2026-11-23 起不做二次验证，BR-ID-34）；开关 payout.proven_success_writeoff.enabled=on | PAID_API（写成功分录，BR-WDR-09；追加一条 kind=query、result=success 的尝试记录，不改原记录） |

- 每条迁移对应的分录见 BR-WDR-09；测试 ID 为 `SM-WDR-W1…W11`。
- W11（负责人 2026-10-03 资金规则对齐决-08 选 A；开关 payout.proven_success_writeoff.enabled，默认 on，off 时不启用 W11，W3、W8 也不加「先查询」守卫，回到原做法：差错单、冻结会员、事后调账追回）：付款方侧失败的单已经 W9 回到 APPROVED、冻结额未动，通道其实已成功时，凭原通道的成功证据把原单核销为 PAID_API，用户只收到一次钱。例（E-29）：提现单 net 10000，转账返回付款方侧码 → W9 回到 APPROVED，冻结 10000；之后查询返回成功 → W11：借 用户冻结 10000 / 贷 CASH_ALIPAY 10000，原单 PAID_API；查询前财务点驳回或手动成功 → 拒绝。
- 例：财务 A 点“驳回”，执行人 B 同时执行批次，两边都以 status=APPROVED 为条件 → 只有先提交的一方生效，另一方得到 20902（data.resource=withdrawal）。
- 并发冲突码：原写 30310，改用与订单同义的 20902，以 `data.resource` 区分 order / order_attribution / withdrawal；30310 不再分配。
- W2、W3、W4、W8 守卫中与负余额有关的部分（available_fen ≥ 0、blocked_reason、系统驳回）来自 BR-WDR-05 (a)。
- 状态机定义写入 `specs/state-machines/withdrawal.yaml`。属性测试需覆盖：任意事件序列下，frozen 合计 = 非终态单金额合计。
- 按 C-03（并发冲突码，代理自定，00 §9）默认处理；C-08（负余额守卫）已由负责人决定（拍板第二批 FUND-12），与默认一致。
- 系统执行的迁移（2026-09-30，D10）：W2、W4 可由自动判定 worker 以 actor=system:auto_payout 执行（BR-WDR-30），守卫、CAS、分录与人工执行完全相同；withdrawals.review_mode ∈ {manual, auto} 记录审核方式，auto 时 reviewer_id 为空。状态集合与 W1–W10 不变（2026-10-03 起另有 W11，决-08）。
- 与花卷云「会员提现管理」状态的映射（2026-09-30 负责人补充）：后台列表按下表由 status + review_mode + auto_decision / hold_reason / blocked_reason 推导展示状态与原因，不新增状态枚举，W1–W10 不变（2026-10-03 起另有 W11，决-08；「等待处理」一行同日补）。

| 花卷云状态 | 本系统表达 | 列表显示的原因 / 说明 |
|---|---|---|
| 等待审核 | PENDING_REVIEW；以及尚未执行、也没有转账尝试、又不属于下一行的 APPROVED（人工审核通过待执行、判 auto 后转人工、发出转账前经 W9 退回） | 判 manual：「转人工原因」取 auto_decision.failed_conditions；判 auto 后执行受阻：auto_decision.execute_blocked；W9 退回：hold_reason；blocked_reason 非空另标「暂停」 |
| 等待自动打款（花卷云无此项，2026-12-30） | APPROVED、review_mode=auto、blocked_reason 为空，且受阻原因属于 BR-WDR-30 细则「EXECUTE 未通过」的「等系统重试」 | auto_decision.execute_blocked 或 hold_reason；不计入待审，不用人处理 |
| 等待处理（2026-10-03） | APPROVED 且 hold_reason=payer_side_after_transfer（已发出转账、结果为失败，经 W9 退回） | hold_reason 与原因；不可再次执行，只能按 BR-WDR-17 先查询，再走 W11、W8 或 W3 |
| 审核驳回（悬停显示原因） | REJECTED | reject_reason_code 对应文案与内部备注（BR-WDR-10） |
| 手动成功 | PAID_MANUAL | W8，含批量手动打款（BR-WDR-16） |
| 自动成功 · 系统自动 | PAID_API 且 review_mode=auto | 自动到账规则组判 auto，系统审核并经接口打款（BR-WDR-30） |
| 自动成功 · 审核自动 | PAID_API 且 review_mode=manual | 人工审核通过后经接口打款成功（含批量自动打款，BR-WDR-12） |
| 打款中 | PAYING | 含 needs_manual=true 的单（BR-WDR-15） |
| 提现失败 | FAILED | W6 通道明确失败或 W10 判失败；fail_code 对应文案 |

- 快捷筛选（对照花卷云「所有 / 待审 / 驳回 / 手动 / 自动」）：待审 = 上表「等待审核」（不含「等待自动打款」）；驳回 = REJECTED；手动 = PAID_MANUAL；自动 = PAID_API（可再按 review_mode 区分系统自动与审核自动）。待审数量按同一口径计数。
- 与花卷云「自动打款失败时回到等待审核并显示原因」的差异：本系统只有在发出转账之前受阻（EXECUTE 前置未过、BR-WDR-13 ③ 复核走 W9）才回到 APPROVED 并显示原因，等同花卷云的「等待审核」；已发出转账后，通道明确失败走 W6 → FAILED（WITHDRAW_RETURN 退回余额，用户可重新申请），结果未知保持 PAYING、只查不重提（BR-WDR-14）。已发出转账且结果为成功或未知的单不回到 APPROVED；付款方侧失败（结果为失败）的单经 W9 回到 APPROVED，列表显示「等待处理」与原因，不可再次执行（BR-WDR-12、BR-WDR-17），是为了避免重复出款，属有意差异，见 7.3 第 19 条。
- 同步落点（2026-09-30 负责人补充）：规划/01 F-ADM-07 审核列表的状态筛选、待审计数与「原因 / 执行结果」列按上表；规划/04 后台 withdrawals 列表接口返回推导的展示状态与原因（不改 withdrawal_status 枚举）。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §4 状态机 4.2 行补「W2、W4 可由系统按 BR-WDR-30 执行」；`specs/state-machines/withdrawal.yaml` 的 W2、W4 增加 actor=system:auto_payout；规划/04 §3.2 withdrawals 增加 review_mode、auto_decision。
- **客户端的状态显示只按服务端下发**（试行，2026-10-17，来源：优券汇第三轮复核；`docs/changes/20261017-优券汇第三轮复核借鉴.md` §2 第 5 条；实现细化，本条状态不变，编排可撤回）：客户端提现记录与详情的状态标题只按 BR-TEXT-06 映射（含微信零钱「待确认收款」分支的全部条件）、副文案只按 BR-WDR-25 分支表，文案来源、覆盖与缓存按 BR-TEXT-12（config.texts → dict → 包内默认）。「已到账」只对应 PAID_API 与 PAID_MANUAL；PAYING、APPROVED 等中间态按两表显示，REJECTED / FAILED 带服务端返回的原因（BR-TEXT-08）。禁止的是客户端另建状态到文案的映射：不得把任何中间态显示成「已到账」，不得按通道回调、推送或本地计时推断到账；客户端程序不支持的状态值不猜终态——按 BR-TEXT-12 细则「未知编码」显示 withdrawal_status.UNKNOWN 并上报诊断（规划/03 §4.7），字典缺某个文案项只按 BR-TEXT-12 回退，不等于未知状态。
  - 例：服务端返回 status=PAYING 的微信零钱单 → 是否显示「待确认收款」只按 BR-TEXT-06 写的条件（channel_state、确认截止时间、needs_manual）判定，不满足就是「打款中」+ BR-WDR-25 对应副文案；无论哪种都不显示「已到账」。
  - 例：客户端收到 WD_SUCCESS 推送 → 只刷新记录，标题仍按刷新后的 status 显示。
  - 验收：按 7 种状态 × BR-WDR-25 分支构造 fixture，三端渲染结果与 BR-TEXT-06 / BR-WDR-25 两表逐行一致；构造程序不支持的状态值 → 显示 UNKNOWN 文案而不是崩溃或「已到账」；只去掉字典里某个文案项 → 按 BR-TEXT-12 回退到包内默认（AC-WDR-05 补用例）。

#### BR-WDR-09 细则 · 各状态的资金分录

- 状态：默认假设
- 默认值：冻结金额留在用户 frozen 子户直到终态，不经过在途科目。理由：这与三处现有写法一致——规划/04 §2.4 的流水类型定义（WITHDRAW_PAID = 冻结减少，WITHDRAW_RETURN = 冻结转回可用）、后端功能规划、PRD v2.1；只需改 规划/02 §8.3 一处，并且能得到可校验的不变量 frozen = 非终态单合计。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - 规划/02 §8.3：「进入打款：借 USER_\*.frozen 贷 WITHDRAW_IN_TRANSIT；打款成功：借 WITHDRAW_IN_TRANSIT 贷 CASH_ALIPAY」
  - 规划/04 §4.2 W4–W6：「冻结 → 在途；在途 → 出金；在途 → 可用」
  - PRD v2.1 §11.5：「WITHDRAW_UNFREEZE / WITHDRAW_PAYOUT 流水名」
  - 后端功能规划 §2.9：「UNFREEZE、TAX_WITHHELD 流水名」
  - 本条正文 2026-10-03 前写法：「W5（通道成功 → PAID_API）、W8（…）、W10 判 PAID_API：写一张凭证」「SM-WDR-W1…W10」（随 BR-WDR-08 新增 W11 补成功分录的适用迁移）（2026-10-03 资金规则对齐（负责人批准），方案 §6.14，决-08）
  - 本条细则 2026-10-18 前写法：「每条分录的 `uniq_key = wd:{withdrawal_id}:{FREEZE|RETURN|PAID|FEE|TAX}`，重放时不会重复记账。」（把键写到了分录级，成功凭证出现 PAID / FEE / TAX 三个键，与本条正文「写一张凭证」、BR-FUND-16「每个 uniq_key 对应 1 张凭证」及 04 `ledger_vouchers.uniq_key` 唯一键不一致；2026-10-18 改为凭证级键，`docs/changes/20261018-提现凭证键同步.md`，00 §8 第 ① 类）
- 来源：规划/04 §2.4、§4.2；规划/02 §8.2、§8.3、§8.4；后端功能规划 §2.9 payout-worker 规则 3；PRD v2.1 §11.5；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：4 处（计数仅作记录，落点见 README §0.6）

- 凭证键（uniq_key）在凭证级，不在分录级（BR-FUND-16：每个 uniq_key 对应 1 张凭证 + ≥2 条分录，(app_id, uniq_key) 唯一）：W1 的冻结凭证 `wd:{withdrawal_id}:FREEZE`；W3、W6、W10 判 FAILED 的退回凭证 `wd:{withdrawal_id}:RETURN`；W5、W8、W10 判 PAID_API、W11 的成功凭证 `wd:{withdrawal_id}:PAID`——只有这一张、只有这一个键，WITHDRAW_PAID、WITHDRAW_FEE、TAX_WITHHOLD 是同一张凭证内的分录，以 ledger_type 与分录序号（line）区分，不按分录各设 `:FEE`、`:TAX` 键。重放时 uniq_key 冲突视为已记账、跳过且结果与首次相同（BR-FUND-05）；更正按 BR-FUND-16 写 `{原 uniq_key}:REVERSE` 整张红冲（2026-10-18 同步，`docs/changes/20261018-提现凭证键同步.md`）。
- 不变量 frozen_fen = Σ 非终态提现单 amount_fen、不使用 `WITHDRAW_IN_TRANSIT` 科目：见 BR-FUND-14，本条分录模板必须使该不变量在任意迁移后成立。
- 例：available=5000，申请 ¥30 → W1 后 available 2000、frozen 3000；W5 成功，fee 0、tax 0 → 只写 WITHDRAW_PAID 3000 一条用户分录（贷 CASH_ALIPAY 3000），frozen=0，已提现累计 +3000；若 W6 明确失败 → 写 WITHDRAW_RETURN 3000，available 回到 5000。
- 例：申请 ¥100，fee ¥1，tax ¥2 → W5（或 W8、W10 判 PAID_API）写一张凭证：用户 frozen 三条借方分录 WITHDRAW_PAID 9700、WITHDRAW_FEE 100、TAX_WITHHOLD 200，合计 10000；对方 贷 CASH_ALIPAY 9700、FEE_INCOME 100、TAX_PAYABLE 200。
- 科目表与舍入以 BR-FUND（BR-FUND-13、BR-FUND-15）与 specs/ledger-rules.md 为准；提现的记账时点、ledger_type 与借贷科目只在本条维护。

#### BR-WDR-10 细则 · 审核与驳回

- 状态：默认假设
- 默认值：本条新定：原因码枚举、用户不能自撤、有转账尝试时的驳回限制。审核权限按权限点（拍板第二批 §8 ADD-04），一人即可审核或驳回（ADD-05），审核与驳回为 sudo 二次验证（BR-ID-34）。先经自动到账规则组判定、再人工审核为负责人决定（D10，2026-09-30），规则与阈值见 BR-WDR-30（负责人 2026-10-01 确认，拍板第二批 FUND-02、FUND-08）。用户不能自撤、需撤销时经客服由财务以 USER_REQUEST 驳回，由负责人 2026-10-01 确认（拍板第二批 FUND-20）。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - 本条正文 2026-10-04 前写法：「需要撤销时联系客服（客服建工单 type=withdraw_cancel，拍板第二批 OPS-08、FUND-20），由财务以 USER_REQUEST 驳回」（客服工单取消，docs/changes/20261004-后台设计稿拍板.md §2）
  - 本条旧版：「MVP 的提现单全部人工审核」（D10 旧版）
  - 本条 2026-10-01 写法：「只能由 super 或 finance 角色执行」「存在 result=fail 的转账尝试时，驳回需第二人确认后生效，第二人为 super 或 finance、≠ 驳回人、需 step-up」（拍板第二批 §8 ADD-04、ADD-05）
  - 本条 2026-11-23 前写法：正文「执行前需持有 5 分钟内有效的后台 step-up token」、默认值「一人 step-up 即可审核或驳回」、细则「批量审核…一次 step-up 覆盖本次操作」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，提现审核为 sudo、180 分钟窗口内不重问，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/04 §4.2 W2、W3、§11；规划/01 F-ADM-07、F-RISK-03；规划/02 §12.5；后端功能规划 §2.9 审核；docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20261001-拍板第二批.md FUND-02、FUND-20、§8 ADD-04、ADD-05
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 审核列表必须展示风控标签 `risk_flags`（定义、窗口与阈值见 BR-WDR-29）：首次提现、当日有入账、同设备多账号（口径见 BR-ID-37）、命中黑名单、近 60 天失效（含维权）占比高、近 60 天高佣订单占比高、30 天提现额与 60 天确认收货返利之比高、有过负余额、R2 差异、payee_prev_other_user。这些标签都不会自动驳回；blocked_reason 非空的单另以“暂停”标识展示。
- 各编码的用户文案只在 BR-TEXT-08 维护（字典 withdraw_reject_reason）；NEGATIVE_BALANCE 的文案与 BR-WDR-05 (a) 的推送一致。旧编码 INFO_MISMATCH、ACCOUNT_RISK、RULE_NOT_MET 废弃，编码以本条为准（G-03）。ORDER_ABNORMAL、USER_REQUEST 的对外文案为新增，按 G-03 默认处理，待财务确认。
- 批量审核：界面可以多选，sudo 窗口内不重问，窗口已过时验证一次覆盖本次操作（BR-ID-34）；服务端逐单做 W2 的 CAS，部分失败时逐单返回结果。
- 例：用户申请 ¥200，财务以 PAYEE_INFO_INVALID 驳回 → 状态 REJECTED，available +20000，推送“提现未通过：收款信息有误，¥200.00 已退回可提现余额”。
- 例：某单转账返回付款方侧码后经 W9 回到 APPROVED（有 result=fail 的尝试），财务甲 step-up 驳回 → REJECTED 并退回余额。
- APPROVED 的单在 EXECUTE 之前仍可驳回；进入 PAYING 后不可驳回。
- C-08 已由负责人决定（拍板第二批 FUND-12），与默认一致。
- 人工审核队列（2026-09-30）：只含 BR-WDR-30 判为 manual 的单；审核列表与详情展示 auto_decision 中未满足的条件（如 max_amount、outside_window、first_withdrawal、same_day、risk_flag:recon_diff，code 见 BR-WDR-30 细则；2026-09-30 负责人补充后按新条件改名），作为「转人工原因」。判为 auto 的单也保留在列表中可查，但不需要人工审核；审核人仍可在其 APPROVED 期间（EXECUTE 前）驳回，规则同上。
- 同步落点（2026-09-30 拍板第一批）：规划/00 §3.2 D10「全部人工审核…自动到账规则组 P1」改为「自动到账规则组 + 风控转人工（MVP）」；规划/00 §4 范围裁决表「自动到账规则组 MVP | 人工审核 + 接口批量打款」行改为 MVP 实现；规划/00 §4 资金行「人工审核」补自动到账；规划/01 F-WDR-10 拆出自动到账规则组改为 M-内测，F-ADM-07 补自动判定结果与转人工原因；规划/05 B2-05、B2-09、F1-08 补自动判定；08 12_TEXT BR-TEXT-07「人工审核，工作日 24 小时内处理」措辞需按自动 / 人工两条路径复核（2026-10-01 拍板第二批 OPS-17 已定：自动到账的单显示「预计几分钟内到账」（编排裁定 D10-228，2026-10-23：统一为「预计几分钟内到账」），转人工的才显示 24 小时；分支条件见 BR-WDR-25）。

#### BR-WDR-11 细则 · 操作权限与批次归属

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md §8 ADD-04、ADD-05：资金操作一人可完成，超管拥有全部权限，其他账号按勾选的权限点操作，须 step-up、写审计；原为默认假设）
- 默认值：审核、执行打款、线下补录、未知处置都可由同一名有权限的管理员完成；不设人员互斥与批次第二人批准；一张 APPROVED 单同一时刻只属于一个未完成批次。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - PRD v2.1 §13.2：「财务审核与财务出纳分成两个角色；超管不可审核或打款」
  - 后端功能规划 §12.1 B13：「A、B 待拍板」
  - 规划/00 D10 旧版：「全部人工审核」（每单都有人工审核人与执行人；自动到账路径改由 BR-WDR-30 替代控制）
  - 本条 2026-10-01 写法（标题「职责分离与第二人审批」）：「执行打款人 executor_id ≠ 审核人 reviewer_id；W8 录入人 ≠ reviewer_id，确认人 ≠ 录入人；W10 由一名 super 和一名 finance 两名不同管理员确认，凭证上传人必须是其中之一；批次中任一单 amount_fen ≥ payout.second_approval_single_fen（默认 ¥500）或批次合计 ≥ payout.second_approval_batch_fen（默认 ¥20,000）时须第二人批准，批准锁定成员」（拍板第二批 §8 ADD-05）
  - 本条正文 2026-10-03 前写法：「一张 APPROVED 单同一时刻只能属于一个未完成的批次（批次内还有 APPROVED 单即为未完成）。」（判 auto 后执行受阻、经 W9 退回的单让原批次永远未完成，它自己又进不了人工批次）（2026-10-03 资金规则对齐（负责人批准），方案 §6.13，同-19）
  - 本条 2026-11-23 前写法：正文「一人即可完成整个流程，每次操作须 step-up」、细则「风险控制改由：权限点、每次操作 step-up、审计日志…」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档：提现审核 sudo、执行打款 strict，手动成功录入与确认、24 小时未知处置不做，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/04 §4.2 W4、§11；规划/02 §12.5；规划/01 F-WDR-07、F-ADM-07；规划/06 Q-B3；后端功能规划 §2.9 审核、§3.3；PRD v2.1 §13.2；docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20261001-拍板第二批.md §8 ADD-04、ADD-05；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：规划/04 §11 权限点、payout_batches 删除批准字段、§10 删除 payout.second_approval_\*；规划/01 F-WDR-07、F-ADM-07；规划/10 AC-ADM-07（随 ADD-05 同步）

- 例：财务甲审核单 X 后把 X 放进自己执行的批次 → 照常执行（原「执行人不能是审核人」取消）。
- 例：批次 30 单合计 ¥20,000 → 不需第二人批准，执行人 step-up 后执行。
- 风险控制改由：权限点、二次验证（BR-ID-34：提现审核 sudo、执行打款 strict）、审计日志、BR-WDR-18 水位与单日上限、BR-WDR-13 打款前复核、BR-WDR-14 只查不重提承担。
- 运营前提：内测前至少有 1 名超管（或被勾选相应权限点的账号）可完成审核、执行、W8 与 W10；写入上线检查项。
- 自动到账路径（2026-09-30，D10）：审核与执行均为系统，风险控制见 BR-WDR-30。判为 auto 但 EXECUTE 未通过、转人工执行的单按本条执行。

#### BR-WDR-12 细则 · 批次执行

- 状态：默认假设
- 默认值：已确认部分：批次内逐单独立、不整批重跑、只投递 APPROVED 单（规划/02 §5.3 硬规则、规划/01 F-WDR-07）。本条新定：jobId 带 execute_seq、有转账记录即拒绝执行、批次级检查。各守卫的阈值和口径，按所引用条目的状态执行。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 后端功能规划 §2.9 payout-worker 规则 1：「transfer 任务 jobId=out_biz_no」
  - 规划/02 §5.3 时序图：「每单一个任务 jobId = withdrawal_id」
  - 本条旧版：「批次由人组建并执行；逐单判断不含通道开通」（D10、D12 旧版）
  - 本条 2026-10-01 写法：「① …第二人审批有效（BR-WDR-11）」「② …executor ≠ reviewer」（拍板第二批 §8 ADD-05）
  - 本条正文 2026-10-03 前写法：「批次只是一组 APPROVED 提现单的集合（一张单同一时刻只属于一个未完成批次，见 BR-WDR-11），不影响单据状态。」（没有写已挂在别的批次上的单怎么转入人工批次）（2026-10-03 资金规则对齐（负责人批准），方案 §6.13，同-19）
- 来源：规划/04 §4.2 W4；规划/02 §5.3；规划/01 F-WDR-07；后端功能规划 §2.9 审核；docs/changes/20260930-拍板第一批.md §3 D10、D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §4 会员提现管理（本地原始资料，不进仓库）；docs/changes/20261001-拍板第二批.md §8 ADD-05；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 不整批重跑：一个批次 50 单中 3 单失败，对这 3 单各自处理（用户改账号后重提，或人工处理），不把 50 单重新执行。
- 为什么 jobId 带 execute_seq：队列按 jobId 去重（实现用队列的去重键，ADR-0001 §4.2 第 19 项），同 jobId 的任务还在排队、重试或执行时，新任务会被静默丢弃（2026-12-22 按代码改写：`payout` 队列用 exclusive 策略，已完成或已失败的任务不再挡新任务；原写「已完成或已失败的同 jobId 任务还留在队列里时」）。如果 jobId 只用 withdrawal_id，经 W9 退回后再执行的单，在旧任务还没结束时会卡在 PAYING。payout 进程收到 execute_seq 与单据当前值不一致的旧任务时直接结束（BR-WDR-13 ①）。
- 已有转账记录的单被拒绝，原因为“已有转账记录，只能手动成功（BR-WDR-16）或驳回（BR-WDR-10）”。要取消这一限制，须等 BR-WDR-22 ④ 验证“同一 out_biz_no 重提幂等”，并经负责人批准。
- 例：批次 10 单，其中 1 单会员被冻结、1 单银行卡通道未开通 → 8 单进入 PAYING，2 单留在 APPROVED，结果页显示 2 条原因。
- 验收：一张单经 W9 回到 APPROVED 后再次执行 → 生成新任务（execute_seq=2），并被 payout 进程处理。
- 例（换批次，2026-10-03 资金规则对齐 E-28；2026-11-04 编排裁定 D10-609 改为走得到的情形，金额、单据状态与转账次数不变）：提现单 net 28000 判为自动，系统建 kind=auto 批次执行，逐单检查 ② 判该单的打款通道未开通（BR-WDR-32）→ 留在 APPROVED，并挂在这个自动批次上；通道开通后财务勾选它组建人工批次 → 同一事务改挂到新批次，原自动批次的成员明细记「已移出」，原批次随之为已完成；水位足够时执行，转账 1 次；水位不足则整批拒绝、什么都不写，单据留在 APPROVED、仍挂在原自动批次上，转账 0 次。全程只有 1 条转账尝试。经 W9 退回 APPROVED 的单（仍挂在原批次上）再组新批次时同样改挂、原批次记「已移出」。原写法以「执行时水位不足 → 留在 APPROVED」开头：水位不足是整批拒绝、什么都不写，单据从没挂上那个自动批次，后面的「已移出」不会发生。
- 2026-09-30：自动到账的单由系统为每单建 1 个 kind=auto 批次，按 ①–③ 执行；② 增加「通道已开通」（BR-WDR-32）。
- 后台【批量自动打款】（2026-09-30 负责人补充，对照花卷云「会员提现管理」同名操作：先勾选、二次确认后执行、结果写入「执行结果」列）：执行人勾选 APPROVED 单 → 系统按勾选集合组建 1 个 kind=manual 批次 → step-up 与二次确认后 EXECUTE（本条 ①–③）。逐单结果（进入 PAYING，或留在 APPROVED 及原因，如「银行卡通道未开通」「已有转账记录」）写入列表「执行结果」列，之后的打款结果按 BR-WDR-14 更新。「原因 / 执行结果」列记的是本次执行的回执，不随后续到账改写；之后的打款结果由状态列按 BR-WDR-14 更新（2026-11-20 编排裁定 D10-2214，00 §8 第 ① 类澄清）。勾选中的 PENDING_REVIEW 单不在本操作中审核、结果列显示「未审核」：须先按 BR-WDR-10 审核（可由同一人完成，拍板第二批 §8 ADD-05），保留审核记录。这与花卷云可对待审单一步打款不同，属有意差异（7.3 第 19 条）。默认处理，已确认（2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.95）。
- 同步落点（2026-09-30 负责人补充）：规划/01 F-ADM-07、F-WDR-07 后台提现列表增加【批量自动打款】与「执行结果」列；规划/04 payout_batches 成员逐单执行结果的存放位置（供「执行结果」列读取）。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §3.2 payout_batches 增加 kind ∈ {manual, auto}；规划/05 B2-06 补自动批次与通道开通检查；规划/10 AC-S2 补自动到账用例（见 BR-WDR-30）。

#### BR-WDR-13 细则 · payout 进程与打款前复核

- 状态：默认假设
- 默认值：已确认部分：规划/02 §5.3 硬规则（转账不重试、out_biz_no 不变）与“固定 1 个实例”（02 §3.1）。本条新定：先记后发、10 秒超时、concurrency=1、复核顺序、hold_reason 枚举、W9、不在进程内复核水位。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 规划/02 §5.3 时序图：「payout 进程再校验单笔上限、单日总额、企业账户水位（水位改为只在 EXECUTE 检查）」
  - 本条旧版：「只有 payout 进程能读取支付宝应用私钥；出站只允许访问支付宝网关、PG、Redis；非 prod 只能走支付宝沙箱」（扩为已启用通道）
- 来源：规划/02 §2、§3.1、§5.3、§12.6、§12.7；规划/04 §3.2 payout_attempts；规划/05 §3.3 B2-06；后端功能规划 §2.9 payout-worker 规则 1、4、5；PRD v2.1 §4.2 A7、§14.2；docs/changes/20260930-拍板第一批.md §3 D12
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

- 先记后发的作用：进程在“请求已发出、响应未收到”时崩溃，重启后看到 pending 记录，只会走查询，不会再转一次。
- 从未发出的单补投（2026-12-22 编排裁定 D10-4344，代理补全的默认，00 §8 第 ① 类；负责人可改）：数据库没有丢过写入时，先记后发保证「不存在任何 kind=transfer 尝试记录」等于「从没向通道发出过」；正文「不得自动重试转账」与 BR-WDR-14「不得再次调用转账接口」指已有尝试记录的单。恢复扫描对同时满足下列条件的单，在该单行锁内逐条重新核对后，用本次执行的 execute_seq 重投一次转账任务：
  - 状态为 PAYING，needs_manual=false；不存在任何 kind=transfer 尝试记录（不论 result 是 pending、success、fail 还是 unknown，也不论属于哪次 execute_seq）；
  - payout.enabled=on 且 payout.queue_paused=false；没有配置行时按登记的默认值，值无法识别或读取失败时不补投；不满足时不补投、不改单据，也不因此走 W9；
  - now − executed_at ≥ 2 小时，且该 withdrawal_id 与 execute_seq 没有排队、等待重试或正在运行的打款任务（转账、复核、退回三种都算）；
  - 该 out_biz_no 没有出现在通道账单里（不论账单上的状态）；出现了只告警，由人工核对。对账要把未成功的账单行也留存可查，这一项才核得全；接入账单下载之前做完，在那之前一律按「账单未核」。
  - 不设补投次数上限：每次补投都告警；满 24 小时仍没有尝试记录的，告警升级为需人工排查，这一条不以当次有补投为前提（开关关着、任务还在排队时也告警，但不补投、不改单据）。这两种告警要真正通知到人（BR-WDR-24），只写日志不算；正式开放真实打款之前须接好。不因此置 needs_manual（W10 的凭证与判定都以首次转账尝试为准，处置不了没有尝试记录的单，而且排队中的任务不看这个标记）。
  - 2 小时与账单两项只是辅助信号，不能证明没付过；防重只靠锁内重查尝试记录与「每单至多一条 transfer 尝试」的唯一约束。账单还没出或没接入时，告警里写明「账单未核」，不当作已核。
  - 从备份恢复过的库不适用上面的「等于」：恢复点之后付出去的款在库里没有记录，恢复出来的旧任务也可能再跑。ADR-0002 §4 的对齐完成之前，不只是关着 payout.enabled，payout 进程与执行打款复核的 worker 也不启动；PAYING、APPROVED、PENDING_REVIEW 的单都要用通道账单逐单对齐后再开放。
  - 补投不改单据状态、金额与 out_biz_no，任务照常从本条 ① 起重走全部复核。已有尝试记录的单只查询，永不补投。
- 转账参数：out_biz_no；金额 = net_fen/100，保留 2 位小数；收款人登录号与姓名取提现单快照；业务场景读配置 payout.biz_scene（BR-WDR-22）。
- 每次调用 payout_attempts 都要记录：kind、请求摘要（登录号脱敏）、响应 code/sub_code、result（pending/success/fail/unknown）、耗时、时间。
- “当日已发出”= 当日 transfer 尝试中 result ∈ {pending, success, unknown} 的 net 合计。未知也算已占额度，口径偏保守。
- 例：daily_cap=¥50,000，当日已发出 ¥49,800，本单 net ¥300 → 不转账，W9 回 APPROVED，hold_reason=daily_cap，告警财务。
- 例：单子进入 PAYING 后会员余额因扣回变负 → ③ 命中 member_blocked，W9。
- 验收：模拟转账超时 3 次（进程崩溃重启 3 次）后查询成功 → 支付宝沙箱侧该 out_biz_no 只有 1 笔。
- 2026-12-17（负责人定，`docs/changes/20261217-后台验证方式二次验证与打款出站.md`）：出站加 KMS 的内网地址，原文「只允许访问已启用通道的网关与 PG」读不到只存在 KMS 里的密钥。同机期间用专用 RAM 子账号的凭据文件，只挂给 payout；dry_run 启动也要解字段密钥，同样需要这一项。其余出站照旧拒绝。
- 2026-09-30：密钥与出站白名单扩为「已启用通道」（企业支付宝 + 银行卡，BR-WDR-32）；本条复核步骤对两个通道相同，自动到账的单同样经过本条复核。
- 同步落点（2026-09-30 拍板第一批）：规划/02 §12.6、§12.7 payout 进程出站白名单与 KMS 密钥补银行卡通道（供应商定后）。

#### BR-WDR-14 细则 · 打款结果判定与只查不重提

- 状态：已确认
- 默认值：来自 规划/02 §5.3：查询时点前 4 次、24 小时转人工、转账不重试。本条补充：2 小时后每 2 小时查询一次；needs_manual 后停止自动查询。判定清单见 BR-WDR-28（待验证）。
- 决策人：负责人
- 依赖平台能力：判定清单与查询状态语义见 BR-WDR-28、BR-WDR-22 ⑤（06 Q-G8 待验证）
- 取代：
  - PRD v2.1 §11.5：「查询每 5 分钟一次持续 24 小时」
- 来源：规划/02 §5.3 硬规则；规划/04 §4.2 W5–W7；规划/01 F-WDR-06；后端功能规划 §2.9 payout-worker 规则 2；PRD v2.1 §11.5、§14.2
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 查询调用本身失败时可以重试：每个查询时点最多 3 次，间隔 10 秒，不计入转账次数。
- “订单不存在”不自动判失败，因为超时的请求可能还在支付宝排队。
- needs_manual 之后：W10 处置页提供【立即查询】按钮，查询结果只存为凭证，不自动迁移状态。R2 每日对账仍覆盖这类单（BR-WDR-23）。
- 例：T=10:00:00 转账超时；10:01 查询为处理中；10:05 查询成功 → W5，在 10:05 这次事务里写分录并通知用户。
- 例：从 T 起 24 小时内每次查询都是“订单不存在” → 次日 10:00 置 needs_manual=true，转 BR-WDR-15，不再自动查询。
- 本条对自动到账的单（BR-WDR-30）同样适用，不因自动审核而放宽（2026-09-30 D10 说明，规则不变）。

#### BR-WDR-15 细则 · 24 小时未知人工处置

- 状态：默认假设
- 默认值：凭证必传，来自后端功能规划 §3.3；确认由有权限者一人完成（拍板第二批 §8 ADD-05，取代后端功能规划的「super + finance 双人」；2026-11-23 起不做二次验证，BR-ID-34）。本条新增：判失败需两天账单都为空；判失败后冻结 7 天。
- 决策人：财务
- 依赖平台能力：支付宝账单下载接口可按日取得含 out_biz_no 的明细（BR-WDR-22 ⑧，06 Q-G8/Q-C20 待验证）
- 取代：
  - 本条 2026-10-01 写法：「由一名 super 和一名 finance 确认：两人不同，均需 step-up，上传人必须是二者之一」（拍板第二批 §8 ADD-05）
  - 本条 2026-11-23 前写法：正文「的账号 step-up 后确认，一人即可完成」、默认值「确认由有权限者一人 step-up 完成」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，24 小时未知处置不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：后端功能规划 §3.3；规划/04 §4.2 W7；规划/02 §5.3、§8.5；docs/changes/20261001-拍板第二批.md §8 ADD-05
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 判 FAILED 后冻结 7 天的原因：余额退回后，用户如果马上重提，而支付宝那笔又迟到成功，就会重复出款。这 7 天内，每日 R2 继续核对该 out_biz_no。
- 7 天内 R2 发现迟到成功：按 BR-WDR-23 生成差错单，追加不会自动到期的 recon_diff 冻结；经调账（ADMIN_ADJUST，原因码 PAYOUT_RECOVERY，一人 step-up，BR-FUND-24）从该用户余额扣回——2026-11-21 起这张调账单由系统预填、财务核对账单后批准（BR-WDR-23 细则「确有多付」①、BR-FUND-24 ⑨），余额可能为负（BR-FUND）。manual_failed_watch 到期后自动失效，并记审计。
- 同一提现单出现第二条成功行的 PAYING 单（BR-WDR-23 ②′，负责人 2026-11-22）：对账时已置 needs_manual=true 并冻结该会员提现；W10 定下终态的同一事务内，系统按 BR-WDR-23 细则「确有多付」判定并预填追回单。这种单已有成功行，W10 只能判成功（PAID_API），不判 FAILED。判成功的凭证交叉核对（下文 D10-702）在这种单上按「本单有多条成功行」调整：② 人填的通道单号是本单成功行之一即可，本单其余成功行不据此拒绝；③ 只核人填那一行的金额。人填的那一行是主单的付款凭证，其余成功行即「多出的成功行」（2026-11-23 更正：原写「W10 本身的凭证与判定条件不变」，与交叉核对 ② 相撞，这种单会被 W10 永久拒绝）。
- 例：T=10-12 10:00 转账超时，10-13 10:00 仍未知 → needs_manual。10-13 下午 R2 下载 10-12 账单，发现该 out_biz_no 成功 → 财务甲上传账单行并确认 → PAID_API。
- 处置期间，用户侧状态标题仍为“打款中”（BR-TEXT-06）；提现记录列表与提现详情的副文案按 BR-WDR-25 分支表「PAYING（≥ T+2h 或 needs_manual）」一行显示（sub_text_branch 为 paying_delayed），与打款满 2 小时仍未到账时是同一处、同一句，措辞只在该表维护（编排裁定 D10-228，2026-10-23；原写“副文案为‘到账有延迟，我们正在核实’”，比分支表少后半句）。
- 判成功的额外防护与首版范围（2026-11-05 编排裁定 D10-628，W10 契约 CT-24zs；00 §8 第 ① 类：比本条更严的实现补充，不改金额与归属）：最近一次 kind=query 尝试的结果为失败、且对账（recon_channel）没有该 out_biz_no 的成功行时，拒绝判成功（20001，reason=resolve_query_failed）——通道已答失败且没有反证时，告诉会员「已到账」可能不实，而 R2 按 paid_at 选候选、当日已跑完时事后核不到；新的查询结果或账单行出现后解除，期间钱继续冻结。判失败的三个条件全部由服务端核验、请求里的任何内容都不能代证；「订单不存在」的通道码（BR-WDR-22 ⑦）与按日账单读法落地之前，条件 ② ③ 一律不成立，判失败一律拒绝、不写任何东西（D10-625 / 626），判失败的退款路径随两项能力另立任务、在支付宝通道正式开放前完成。判成功 / 线下补录倒填的 paid_at 让 R2 也覆盖到的复核（FU-RECON-W10-BACKFILL）代码已合并（线下补录 B2-09t，旧 #2369；判成功 B2-09u，旧 #2443）。拒绝原因的后台文案见 BR-TEXT-14 表 B 的 20001.resolve_*。
- 判成功的凭证交叉核对（2026-11-06 编排裁定 D10-702 ②、D10-703，FU-W10-VOUCHER-CROSSCHECK；00 §8 第 ① 类：比本条更严的实现补充，不改金额与归属）：防止把别的提现单的付款凭证填给这张单（钱付给 A、账记 B 已付）。判成功时服务端按下列顺序核对，任一条不过就拒绝（20001），不写任何东西，只写审计（操作人、提现单、冲突类别）：① 人填的通道单号在对账（recon_channel）里是成功行、而该行的 out_biz_no 属于另一张提现单 → resolve_order_id_other_order；out_biz_no 为空的账单行（线下转账）不算另一张单，不据此拒绝；② 本单已有成功的查询结果或成功账单行，其通道单号与人填的不同 → resolve_order_id_mismatch；③ 本单成功账单行的金额 ≠ 实发金额 net_fen → resolve_amount_mismatch。本单有多条成功行的（BR-WDR-23 ②′）按上文「同一提现单出现第二条成功行的 PAYING 单」一条调整 ② ③（2026-11-23）。本单没有任何查询或账单证据时照旧（只按上一条与 paid_at 范围核）。到账时间不作拒绝条件：本单成功查询带的 paid_at 与人填的相差超过 5 分钟（同 W8 默认）时只告警并在审计里备注，照常判成功。冲突不转人工：W10 本来就是人工判定，拒绝后由处置人换正确的凭证再提交。

#### BR-WDR-16 细则 · 手动成功（线下打款）

- 状态：默认假设
- 默认值：只能从 APPROVED 进入。理由：从 PAYING 进入，可能与已发出但未确认的接口转账重复出款；从 PENDING_REVIEW 进入，会绕过审核与职责分离。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - 规划/04 §4.2 W8：「APPROVED / PAYING（人工确认未打出）→ PAID_MANUAL」
  - 后端功能规划 §2.9、§3.3：「手动成功只允许从 PENDING_REVIEW 进入」
  - PRD v2.1 §11.5：「PENDING_REVIEW 或 PAYING（人工确认未出款）→ SUCCESS_MANUAL」
  - 本条旧版：「录入时必填：支付宝流水号」（扩为通道流水号，含银行转账流水号）
  - 本条 2026-10-01 写法：「录入人为 super 或 finance，且 ≠ reviewer_id；确认人为 super 或 finance，且 ≠ 录入人（可以是 reviewer）；两人都需 step-up」（拍板第二批 §8 ADD-05）
  - 本条 2026-11-23 前写法：正文「录入与确认都需 step-up（可在同一次提交中完成…）」、细则「二次确认并 step-up 后一次提交」「也可另行批量确认（step-up）」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，手动打款补录与确认不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/04 §4.2 W8；规划/01 F-WDR-05、F-ADM-07；后端功能规划 §2.9、§3.3；PRD v2.1 §11.5；开发任务拆解 BF-09；docs/changes/20260930-拍板第一批.md §3 D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §4 会员提现管理（本地原始资料，不进仓库）；docs/changes/20261001-拍板第二批.md §8 ADD-05
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 例：支付宝接口场景未开通期间，财务线下转账 ¥98.00（net_fen=9800），录入流水号 2026101222001… → 甲录入并确认 → PAID_MANUAL。若录入金额为 ¥100.00，与 9800 不等 → 拒绝。
- 例：某单执行后，转账返回付款方余额不足，经 W9 回到 APPROVED（尝试记录 result=fail，属于付款方侧码）→ 允许手动成功。这种情况只会在 BR-WDR-28 验证后、付款方侧码清单不为空时出现。若该单曾超时（result=unknown）→ 不允许手动成功，只能走 BR-WDR-15。
- R2 按流水号核对手动成功单。
- 银行卡收款的单在银行卡通道开通前只能走本条（BR-WDR-32 ①）：财务从企业对公账户转账，录入银行转账流水号，实付金额 = net_fen，对账按银行流水进行。
- 后台【批量手动打款】（2026-09-30 负责人补充，对照花卷云「会员提现管理」同名操作）：录入人勾选 APPROVED 单，逐单填写或按模板导入通道流水号、实付时间、实付金额，二次确认后一次提交；服务端逐单校验本条守卫（无 pending / success / unknown 转账尝试、会员无提现阻断、实付金额 = net_fen、流水号唯一）并逐单 CAS，任一单不通过只影响该单。确认可与录入在同一次提交中完成，也可另行批量确认，确认通过的单进入 PAID_MANUAL。逐单结果写入列表「执行结果」列。默认处理，已确认（2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.96）。
- 同步落点（2026-09-30 负责人补充）：规划/01 F-ADM-07 增加【批量手动打款】（含流水号模板导入）与「执行结果」列。
- 同步落点（2026-09-30 拍板第一批）：规划/01 F-ADM-07「手动成功补录流水号」注明支付宝 / 银行两种流水号；规划/02 §8.5 对账补银行流水。

#### BR-WDR-17 细则 · 开关、权限与付款方异常

- 状态：默认假设
- 默认值：开关语义沿用 规划/04 §10.2。修改权限按权限点（拍板第二批 §8 ADD-04），一人即生效（ADD-05；二次验证按 BR-ID-34，只有自动到账开关、自动到账的六个上限与打款单笔 / 单日上限为 strict，2026-11-23）；payer_side_after_transfer 的处理为本条新定。
- 决策人：负责人
- 依赖平台能力：付款方侧失败码（BR-WDR-22 ⑤、BR-WDR-28）
- 取代：
  - 规划/04 §11 紧急开关行：「finance 可改 payout.\*、withdraw.\*（收窄为三个开关，其余阈值须 super 生效）」
  - 本条 2026-10-01 写法：「finance 可以直接切换的只有三项…withdraw.account_enabled.\* 只能由 super step-up 修改…其余阈值与清单由 finance 提议、super step-up 后生效」（拍板第二批 §8 ADD-04、ADD-05；withdraw.account_enabled.\* 随单一余额删除，ADD-06）
  - 本条正文 2026-10-03 前写法：「…不得再次执行（BR-WDR-12），只能走 W8 手动成功，或 W3 驳回（BR-WDR-10）。」（通道其实已成功时，再线下付或驳回后用户重提都会重复付；负责人选决-08 A：先查询，成功的走 W11）（2026-10-03 资金规则对齐（负责人批准），方案 §6.14，决-08）
  - 本条 2026-11-23 前写法：正文「由超管或被勾选对应权限点的账号修改，一人 step-up 即生效」、影响面「（权限点、step-up、审计）」、默认值「一人 step-up 即生效」、细则「置位与解除都需要 step-up」「withdraw.auto_payout.enabled 关闭属于安全方向，有权限者 step-up 即可」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档：只有自动到账开关、自动到账的六个上限与打款单笔 / 单日上限为 strict，其余开关、阈值与清单不做，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/04 §10.2、§11；规划/02 §14；后端功能规划 §2.9 payout-worker 规则 7；docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20261001-拍板第二批.md §8 ADD-04、ADD-05、ADD-06；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 例：批次 20 单执行到第 8 单时返回付款方余额不足（假设该码已按 BR-WDR-28 验证并列入清单）→ 第 8 单 W9，hold_reason=payer_side_after_transfer；第 9–20 单在复核时看到 queue_paused，也走 W9（hold_reason=queue_paused）；第 1–7 单已发出，照常查询。财务充值后解除暂停：第 9–20 单没有转账记录，可以重新执行；第 8 单只能手动成功或驳回。
- 付款方侧码验证之前，余额不足类返回按未知处理，并由 BR-WDR-28 的“未识别业务码暂停队列”规则停住后续转账。
- 置位 queue_paused 是停止出款、属于安全方向；置位与解除都不做二次验证（2026-11-23 起，BR-ID-34；此前都需要 step-up）。
- 用户侧：回到 APPROVED 的单仍按 APPROVED 显示（标题见 BR-TEXT-06，副文案见 BR-WDR-25），不单独告知用户平台余额不足。
- withdraw.auto_payout.enabled 关闭属于安全方向，有权限者即可（并告警）；开启与其余 withdraw.auto_payout.\* 阈值按本条权限修改，开启另需负责人确认（BR-WDR-30）；这个开关的开与关、以及自动到账的六个上限，每次都做 strict 二次验证，其余自动到账阈值不做（BR-ID-34，2026-11-23）。
- 同步落点（2026-09-30 拍板第一批）：规划/04 §10.2 紧急开关表增加 withdraw.auto_payout.enabled（默认 off）与 payout.channel_enabled.bank_card（默认 off）；规划/04 §11 紧急开关权限行同步。

#### BR-WDR-18 细则 · 垫资水位与打款限额

- 状态：默认假设
- 默认值：单笔上限 ¥5,000（规划/06 Q-B3）；通道日限额验证前 daily_cap = ¥50,000。本条新增：W 过期阈值 2 小时、可用比例 90%、在途扣减口径、水位只在 EXECUTE 检查。
- 决策人：财务
- 依赖平台能力：支付宝企业账户余额查询接口与单日转账限额（BR-WDR-22 ②⑦，06 Q-G8、Q-C20 待验证）
- 取代：无
- 来源：规划/02 §5.3、§8.5、§14；规划/06 Q-B3；后端功能规划 §2.9 payout-worker 规则 4
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 公式：P = round_half_up(Σ_{d=−7..−1} apply_amount_d / 7) × 3。
- ③ 把全部 PAYING 单都算作尚未扣款（其中有些可能已在 t_W 前扣款），会重复扣减，结果偏保守。PAID_MANUAL 计入 ③ 的前提是线下打款也从同一个企业支付宝账户付出，需财务确认。
- 例：近 7 日申请合计 ¥49,000 → 日均 ¥7,000 → P=¥21,000。W=¥30,000 &lt; 1.5P=¥31,500 → 告警；W=¥20,000 &lt; P → 拒绝执行新批次。
- 例：W=¥40,000，P=¥21,000，当前 PAYING 合计 ¥8,000，t_W 后已到账 ¥2,000，本批 ¥27,000 → 37,000 > 36,000（W 的 90%）→ 整批拒绝，提示拆分批次。
- 例：W 于 09:00 取数，11:30 执行批次 → 数据已过去 2.5 小时，拒绝执行。
- 通道日限额未知期间，daily_cap 默认 ¥50,000（内测 ≤500 人，按 B=¥20,000 的 2.5 倍取整）。
- 多通道的 W（编排裁定 D10-223 后续，2026-10-23；按通道分别算为编排裁定 D10-285，2026-10-24）：目前只开企业支付宝通道，W 即企业支付宝可用余额；W 的录入记在 `payout_watermarks`，按通道分行（形状见 规划/04 §3.2）。①②③ 三项检查**按通道分别算**：每个通道的打款只动该通道自己商户账户的余额，各通道分别取 `payout_watermarks` 中该通道最新一行 W；某通道没有 W 行，或该行超过本条的 W 过期阈值，按 W 过期处理（fail-closed，同单通道时的做法）。预计提现 P 也按通道拆：每个通道用自己的 P 与自己的 W 比（编排裁定 D10-288 Q2，2026-10-24；负责人 2026-10-24 授权由 Jev 判断，A 0.84）。一批里混有多个通道、某通道 W 过期时，只拦该通道的单，其他通道照常执行（编排裁定 D10-288 Q3，2026-10-24；负责人 2026-10-24 授权由 Jev 判断，A 0.90）；被拦的单保持待执行并记原因（编排 D10-288 原文补充）。混通道批次中某通道不满足 ① 或 ③ 时同样只拦该通道的单（保持待执行、记原因），其他通道照常执行（编排裁定 D10-290，2026-10-24；负责人 2026-10-24 授权由 Jev 判断，A 0.90）。银行卡（BR-WDR-32）、微信零钱（BR-WDR-33）通道开放前补各通道 W 从哪取。
- W 的自动取数（负责人 2026-12-30：打款以自动化为主，不靠人每天录数、对账单；`docs/changes/20261230-提现以自动打款为主.md`）：打款进程启动时查一次企业支付宝可用余额，之后每 15 分钟查一次，查到就在 `payout_watermarks` 插入一行（entered_by=`system:payout`，t_W 取发出查询之前的时刻）。查询失败、超时、返回缺字段或金额不合法时不写入，只记日志，沿用上一行，超过 2 小时按 W 过期拒绝执行（fail-closed）；不会用旧值或 0 顶替。比库里最新一行更早的读数不写。企业账号标识没有配置时不查询、记一条警告，手工录入照常可用。每轮先看库再查：支付宝通道开关为 off 时不发出查询（出站范围见 BR-WDR-13）；有支付宝提现单的 app_id 多于一个时也不查询、不写入，记一条警告，改由财务手工录入，因为同一笔余额不能给每个 app_id 各算一遍。这个接口在 规划/09 实测之前按官方文档接入，不算已验证能力。W 的比较规则（①②③）不变。
- W 的取数时刻（编排裁定 D10-241，2026-10-23；容差为代理补全的默认）：录入 W 时，水位录入接口按注入时钟（Clock）校验取数时刻 t_W（`payout_watermarks.measured_at`）：t_W 晚于当前时刻超过 5 分钟即拒绝、不写入，防止把取数时刻录成未来，让 W 一直显得新鲜、躲过上文 2 小时过期的拒绝执行；5 分钟以内的超前视为两边时钟的正常偏差，照常写入。这项校验只在录入接口做，不在库上加 CHECK——库上的 created_at 用库时钟，与注入时钟不可比，假时钟测试会全部撞上（编排裁定 D10-241 撤回 D10-237 S2③ 的那条 CHECK）。拒绝返回 20001、data.fields=[measured_at]（编排裁定 D10-248，2026-10-23，代理补全的默认；原写「拒绝码由契约线随 B2-09 按 13 §13.11 分配」）。例：当前 10:00，录入 t_W=10:04 → 写入；录入 t_W=10:06 → 拒绝。

#### BR-WDR-19 细则 · 提现手续费

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2 业务参数「Q-B3 手续费 = 0（与默认一致）」）
- 默认值：手续费 0（规划/06 Q-B3、规划/01 F-WDR-08）
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - PRD v2.1 §11.6：「specs/fee-rules.csv 全矩阵手续费规则（MVP 即启用）」
  - 本条 2026-10-01 写法：「通道 × 账户类型 × …；MVP 计算器只支持“账户类型 × (比例或固定金额)”；同一账户类型同一时刻只能有 1 条生效规则」（单一余额删除账户类型维度，拍板第二批 §8 ADD-06）
- 来源：规划/01 F-WDR-08；规划/06 Q-B3；后端功能规划 §2.9 费率表；PRD v2.1 §11.6；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 例（假设以后配置比例 100bp，即 1%）：amount ¥123 → fee = round_half_up(12300×100/10000) = 123 分；税为 0 时 net = 12177 分。
- 只要求 net_fen ≥ 1 分，否则返回 30303 reason=net_too_small。
- “活跃”的定义（近 30 天有有效订单）和全矩阵放到 P1。

#### BR-WDR-20 细则 · 税额计算与年度台账

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2）；决策人为财务，由负责人一并确认（变更记录 §2 注 ³）。负责人 2026-09-30 补充修订（依据 docs/changes/20260930-拍板第一批.md §10，负责人原话「自购也是属于推广，有佣金都属于推广」）：所得类型由「自购返利、推广服务费两类」改为佣金收入统一按推广服务所得（劳务报酬），状态保持已确认。
- 默认值：SERVICE_FEE（含自购返利、分享、直推、间推的全部佣金收入）：按 D12（平台自建累计预扣）用 cumulative，按劳务报酬预扣，税率表由财务在 M-内测 前依据税务师意见书面给出。税率表给出前（负责人 2026-10-01 决定，拍板第二批 FUND-04「全部按劳务报酬合并计；税率表到位前税额记 0、照常累计」）：照常可提现（单一余额后不设按账户的提现开关，§8 ADD-06）；tax.SERVICE_FEE.method=none、tax_fen 记 0、tax_ytd 照常累加；税率表生效后改为 cumulative，累计预扣会在同年度下一次提现时按本年累计收入补扣。无论哪种情况，所得类型、tax_ytd、TAX_WITHHOLD 分录都要全部建好。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 后端功能规划 §2.9 创建：「PROMO 按 2025 年第 16 号公告累计预扣、INCIDENTAL 按 20%（作为默认写死的说法；改为配置，外部法规待核实）」
  - PRD v2.1 §11.8：「若由灵工平台代报，推广收益提现须在灵工通道上线后才开放（D12 方案 A 已定 MVP 走企业支付宝）」
  - 本条 2026-09-30 第一批确认版：「所得类型按账户固定：SELF→SELF_REBATE，PROMO→SERVICE_FEE」「SELF_REBATE：method=none，等税务师意见 06 Q-F6」（自购返利与推广服务费两种所得类型；负责人 2026-09-30 补充后改为凡佣金收入统一按推广服务所得 SERVICE_FEE，SELF_REBATE 不再使用）
  - 本条 2026-09-30 默认值：「税率表给出前 withdraw.account_enabled.PROMO 默认 off；负责人书面接受 method=none 的风险后才可开启」「税率表给出前 SELF 是否也须关闭，待负责人确认（7.3 第 5 条）」（负责人 2026-10-01 定为两个账户都开、税额记 0、照常累计，拍板第二批 FUND-04）
  - 本条 2026-10-01 写法：「SELF、PROMO 两个账户继续分开记余额，只用于展示与对账…两个账户的提现单 income_type 都为 SERVICE_FEE」「withdraw.account_enabled.SELF、PROMO 默认均为 on」（单一余额，拍板第二批 §8 ADD-06）
- 来源：规划/00 §3.2 D12；规划/01 F-SET-07；规划/04 §2.4；后端功能规划 §2.9 创建、税务落点；PRD v2.1 §11.8；开发任务拆解 BF-12；规划/06 Q-F6；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md FUND-04、§8 ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 在途 = 同一用户、同一计税年度、同类所得、状态 ∈ {PENDING_REVIEW, APPROVED, PAYING} 的单。
- 计税年度用 created_at：保证计算与台账落在同一年度。例如 12 月申请、次年 1 月到账的单，计算和入账都记在申请那一年。涉税导出（BR-WDR-21）仍按 paid_at 分季度。如果税务师要求按支付年度计算，改为统一按 paid_at，并在跨年到账时重算。
- 例（假设 SERVICE_FEE 配为 flat_rate 2000bp，即 20%）：申请 ¥100 → tax 2000 分，net 8000 分；到账后 tax_ytd.cum_income +10000、cum_withheld +2000。
- 例（method=none）：tax_fen=0，但 tax_ytd 照常累加收入，保证日后补算有底数。
- 实名更正后的累计（2026-10-23 couli #178 r2，编排裁定 D10-181 ②、D10-185 ⑥）：客服更正实名后，年度累计自更正起按新身份起算（BR-ID-25 细则「实名更正」）；tax_ytd 怎样加身份维度、怎样消费 identity 的 `user.realname_corrected`（领域事件与业务写入同一事务入队，规划/02 §11），实现方案见规划/05 B2-08；提现建单计算 tax_fen 不得依赖该事件已被消费（规划/02 §11 资金不依赖事件）；财务确认见规划/06 Q-F16。
- 在途单失败导致后续单多扣时，累计方法会在下一次提现自动冲回（本次税额可以为 0）；年度差额由用户汇算，不单独退税。
- 所得定性（负责人 2026-09-30 补充）：自购返利也属于推广所得，与分享、直推、间推一样按推广服务所得（劳务报酬）处理，不再单列 SELF_REBATE；06 Q-F6 中「自购返利税目」一项已由负责人定性。税率表、预扣方法细节、平台是否属于互联网平台企业及报送义务仍依赖税务师书面意见 06 Q-F6。“2025 年第 16 号公告”等外部法规引用待核实。
- 单一余额（BR-FUND-13，拍板第二批 §8 ADD-06）：收入来源只由流水类型区分，不影响所得类型与税额；同一会员同一年度的全部提现合并计入 tax_ytd(user_id, year, SERVICE_FEE)。例：会员 10 月提 ¥100、¥200，均已到账 → tax_ytd.cum_income 合计 30000 分，下一次提现按该累计计算。
- 活动奖励（INCIDENTAL，P1）入余额时如何与佣金收入区分所得类型，P1 设计时按 BR-FUND-13 的 tax.income_type_map 处理，MVP 不涉及。
- 同步落点（2026-09-30 负责人补充）：规划/04 §2 所得类型 `income_type` 定义（「SELF_REBATE、SERVICE_FEE（分享与分佣）」改为佣金收入统一 SERVICE_FEE、SELF_REBATE 停用），§3.2 withdrawals.income_type 与 ledger_entries.income_type 取值说明，§10 withdraw.account_enabled.SELF 说明；08 06_FUND BR-FUND-13「所得类型」段 tax.income_type_map 默认值（REBATE_CREDIT、SHARE_CREDIT、REFERRAL_CREDIT 各 sub_type 均映射 SERVICE_FEE）；08 13_命名与编码对照 income_type 行注明 SELF_REBATE 停用；规划/06 Q-F6 去掉「自购返利税目」（已由负责人定性），保留税率表与报送义务；08 12_TEXT BR-TEXT-06、BR-TEXT-19 的代扣个税展示复核为两个账户都可能代扣（经 grep，BR-TEXT-01、05、07 中「自购返利」只作收益名称，无税务表述，不需改）；规划/05 B2-08 所得类型改为单一 SERVICE_FEE。

#### BR-WDR-21 细则 · 涉税导出与报送

- 状态：默认假设
- 默认值：季度导出字段如上；全量只限超管或被勾选涉税全量导出权限的账号（拍板第二批 §8 ADD-04，原写「只有 finance 可导出全量，super 只能导出脱敏版」）；报送时限待税务师确认
- 决策人：财务
- 依赖平台能力：无
- 取代：无
- 来源：规划/01 F-SET-07；规划/04 §11；后端功能规划 §2.9 税务落点；PRD v2.1 §11.8；规划/06 Q-F6；docs/changes/20261001-拍板第二批.md §8 ADD-04
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 例：Q4 导出范围 = paid_at ∈ [2026-10-01T00:00+08:00, 2027-01-01T00:00+08:00) 的 PAID_API / PAID_MANUAL 单。
- 用户注销后，涉税记录在去标识之前须保留（规划/01 数据保留，期限由财务确认）。

#### BR-WDR-22 细则 · 支付宝通道能力待验证

- 状态：待验证
- 默认值：验证完成前：转账必传收款人姓名；BR-WDR-28 三份清单为空（只把查询成功状态映射为 success）；未识别业务码按结果未知处理并暂停队列；single_cap_fen=500000 分（¥5,000）；daily_cap_fen=5000000 分（¥50,000）；禁止任何形式的重复提交（含同一 out_biz_no）；企业账户余额 W 由财务手工录入；业务场景按「佣金报酬」申请。
- 决策人：财务
- 依赖平台能力：支付宝 06 Q-G8/Q-C20：场景开通、限额、姓名校验、同一 out_biz_no 重提语义、失败码与查询状态、余额查询、账单下载、沙箱支持
- 取代：
  - 参考_花卷云查漏底稿 §7：「普通转账单笔最高 5000 元（外部限额，未验证）」
  - 后端功能规划 §2.9 payout-worker 规则 6：「必传收款人姓名，由支付宝做姓名校验（写成事实，改为待验证）」
  - 规划/09 CAP-X-06 降级列：「姓名不符：显示“收款人姓名与实名不一致，请修改收款账号”，余额已退回（30307）」
- 来源：规划/06 Q-B3、Q-C20、Q-G8；规划/09 CAP-X-06、§5.2；后端功能规划 §2.9 规则 1、6；PRD v2.1 §11.6；参考_花卷云查漏底稿 §7；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 验证完成前的默认：转账必传收款人姓名；BR-WDR-28 的三份清单为空（只把查询成功状态映射为成功）；转账同步返回未识别的业务码时，按结果未知处理并暂停队列；单笔上限 ¥5,000；daily_cap ¥50,000；④ 未验证前禁止任何形式的重复提交（包括同一 out_biz_no）；W 由财务手工录入。
- 验证产出：每一项留一份接口请求/响应样例，存到 规划/09 CAP-X-06 的证据路径；清单写入配置后，需负责人确认。
- ① 的场景：后端功能规划 §2.9 payout-worker 规则 6 写「推广收益和自购返利走佣金报酬，活动奖励走现金营销」。活动奖励（INCIDENTAL）为 P1；「现金营销」场景是否需要单独签约、能否与「佣金报酬」并存，随 ① 一并验证，结果写入 `payout.biz_scene`（单一余额后不按账户区分，§8 ADD-06；活动奖励 P1 另设），验证前不写成已开通。
- 如果 ④ 验证结果为“同一 out_biz_no 重提幂等”，可以在 P1 评估用“人工触发同号重提”替代部分人工处置，以及放开 BR-WDR-12 对有 fail 尝试记录的单的执行限制，由负责人决定。
- 如果 ⑤ 发现存在“成功后退回”状态，需另行定义该状态对 PAID_API 单的处理，在此之前不得映射。

#### BR-WDR-23 细则 · 通道对账对提现的影响

- 状态：默认假设
- 默认值：有差异即冻结该会员提现，来自 PRD v2.1 §11.7（规划/02 未写）。本条新定：needs_manual 单不自动迁移、金额按 net_fen 核对。
- 决策人：财务
- 依赖平台能力：支付宝按日账单下载（BR-WDR-22 ⑧）
- 取代：
  - 本条 ③ 2026-10-03 前没有写内部为付款方侧失败、经 W9 退回的 APPROVED 单在支付宝显示成功时怎么收口（只生成差错单并冻结会员；负责人选决-08 A：可按 W11 凭账单行核销原单）（2026-10-03 资金规则对齐（负责人批准），方案 §6.14，决-08）
  - 本条 ① ② 2026-11-22 前没写内部 PAYING 时同一提现单出现第二条成功行怎么办；细则「确有多付」② 当时不分内部状态，照字面 PAYING 单在登记时就会预填追回单（负责人 2026-11-22「甲」：先登记、告警、冻结，主单终态由人核清后再预填，`docs/changes/20261122-打款中第二笔成功流水.md`）
  - 本条末句与例 2026-11-21 前写法：「终态提现单不得修改状态或金额，更正只能经差错单 + 调账（BR-FUND-24）」「财务 step-up 发起并执行 ADMIN_ADJUST −¥100（原因码 PAYOUT_RECOVERY，BR-FUND-24）」（负责人 2026-11-21 方案 B，编排裁定 D10-2317 ②：改为系统预填、财务核对后批准，不再由人自由填写，`docs/changes/20261121-对外差错单方案B.md`）
- 来源：规划/02 §8.5；规划/05 §3.3 B2-07；PRD v2.1 §11.7；docs/changes/20261003-资金规则对齐.md；docs/changes/20261121-对外差错单方案B.md；docs/changes/20261122-打款中第二笔成功流水.md
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）；2026-11-21：规划/12 §5.6、规划/10 AC-S2-50、`design/specs/_archive/admin/admin-recon.md`（已同步 2026-11-21）；2026-11-22：规划/12 §5.6（已同步 2026-11-22）

- “内部 PAID_\*、支付宝无记录”：paid_at 靠近日界时，要 paid_at 当日和次日两份账单都没有记录，才算差异。
- **确有多付**（负责人 2026-11-21 方案 B，编排裁定 D10-2317 ②；复审 `couli-runs/RECON-REVIEW-1121/review.md` ② R2-③a / ③b / ③e、⑤）：只有下面三种情形，系统才在登记差错单时预填 PAYOUT_RECOVERY 待批追回单（流程、只读、一张差错单一张已执行调账单见 BR-FUND-24 ⑨ 与细则「对外差错单的调账」）：
  - ① 支付宝成功，而内部已把这笔钱退回余额（内部为 FAILED，或 REJECTED；两者都已写 WITHDRAW_RETURN，BR-WDR-09）→ 多付额 = 该成功账单行的金额。
  - ② 同一提现单在账单里有两条成功行（如接口付了一次、又线下补付一次）→ 多付额 = 多出的那一条成功行的金额。内部仍为 PAYING 时例外：登记时不预填，照正文 ②′ 由 W10 定下终态，在 W10 的同一事务内再按本段判定并预填（负责人 2026-11-22）；这时 W10 人填的那一行是主单凭证，多付额 = 本单其余成功行金额之和，几条行金额不同也照此算，同一差错单只预填一张（BR-FUND-24 ⑨；2026-11-23 补）。
  - ③ 成功账单行的金额大于该单 net_fen → 多付额 = 账单金额 − net_fen。
  - 预填的用户取自登记差错单时匹配到的提现单。差错单的关联单据不一定是提现单：代码仓库主干对同一提现单的第二条成功行、没有对应提现单的成功行，ref_type 记账单行的 `channel_order_id`，其余记 `withdrawal`；登记与预填在同一事务，匹配到的提现单此时已知；正文 ②′ 的单在 W10 的同一事务内预填，用户同样取自该提现单。预填金额取上面算出的多付额（实际多付出去的现金）。当前 MVP 手续费为 0（BR-WDR-19）、税额在税率表到位前记 0（拍板第二批 FUND-04，本主题 §7.3 第 5 项），多付额与退回余额时的 amount_fen 相等；手续费或税额不为 0 之后改取哪一个、tax_ytd 与年度税额台账要不要补记，待定（变更记录 §5），定之前按多付的现金额预填、不补记税额台账。
  - **内部记已付、通道没付或少付**（负责人 2026-11-21 回话、编排裁定 2026-11-21；同日 Jev 判定的「系统预填 PAYOUT_RECOVERY 调增单」被负责人否决，`docs/changes/20261121-对外差错单方案B.md` §5-5）：内部 PAID_\* 而 paid_at 当日与次日两份账单都没有记录，或成功账单行的金额小于 net_fen，属系统异常——照 ③ 登记 channel_mismatch 差错单、冻结该会员提现，并按 BR-FUND-19 细则「账务自检异常」的做法告警给工程（BR-WDR-24「R2 出现差异」的告警照旧）；不出财务处理入口，不预填任何调账。正常情况下不会出现：通道没有付成功时，结果只按 BR-WDR-14 与 BR-WDR-28 判定——通道明确失败走 W6（FAILED，退回余额，记失败原因）；企业账户余额不足等付款方侧失败走 W9 回到 APPROVED，人工备款后按 BR-WDR-17 重新执行；收款账号或姓名有误的在审核页按 W3 驳回。已进入 PAID_\* 的单是终态（BR-WDR-08），现有 W1–W11 没有从 PAID_\* 改回可重新打款的迁移，本条不新增；这类单需工程按事故逐单处理，是否加迁移待定（变更记录 §5-5）。
  - 不预填的：支付宝成功而没有对应提现单（没有用户可调，谁处理、怎样结案待定）；支付宝成功而内部为 APPROVED（付款方侧失败经 W9 退回的按 W11 核销，其余照原写法登记差错单）；内部 PAYING 的按 ① ②、②′ 与 BR-WDR-15 处理（②′ 的单登记时不预填，W10 定下终态后再判）。这些差错单照旧生成、告警、冻结（③），不出调账入口。
- 例（2026-11-21 改写）：out_biz_no W2026… 内部为 FAILED，已退回 ¥100，支付宝账单显示成功 ¥100 → 有重复出款风险：生成差错单，冻结该会员提现（recon_diff）；属确有多付 ①，系统同时预填待批的 PAYOUT_RECOVERY 调减单 ¥100（BR-FUND-24 ⑨）。财务核对账单行后 step-up 批准，同一事务差错单置为 adjusted、写 ADMIN_ADJUST −¥100；余额可以为负，按负余额规则处理。冻结不随调账解除，按 BR-WDR-05 另行解除。
- 例：内部 PAYING（needs_manual=false），账单显示成功，即时查询仍为“处理中” → 置 needs_manual=true，生成差错单，由 W10 凭账单行处置。
- 例（2026-11-22，正文 ②′）：out_biz_no W2026… 内部为 PAYING（needs_manual=false），同一天的账单里有两条指向这张单的成功行：接口转账成功 ¥100、线下补付成功 ¥100 → 当次对账生成差错单、告警、冻结该会员提现（recon_diff），该单置 needs_manual=true，不预填追回单。财务凭查询结果经 W10 判 PAID_API；同一事务内系统按「确有多付」② 预填待批的 PAYOUT_RECOVERY 调减单 ¥100，财务核对账单后批准。只有接口那一条成功行时照 ①：立即查询，成功即 W5。
- 验收：注入 1 笔重复打款和 1 笔漏单，次日对账全部发现（B2-07）。注入 1 笔 PAYING 单同日两条成功行：当次对账生成差错单、冻结、needs_manual=true、没有预填单；W10 判 PAID_API 后同一事务出现一张多付额的预填追回单（2026-11-22；其中自动预填追回单联动留待上线后再议，适用阶段见下方「上线前实施范围」旁注，上线前不作阻断验收）。（2026-12-02 加注：本句的「次日对账全部发现」以通道账单下载已接入为前提，BR-WDR-22 ⑧；接入之前生产由人工核账，见下方旁注。）
- 旁注 · 上线前实施范围（负责人 2026-11-25 确认，编排裁定 D10-3162，2026-11-25，`docs/changes/20261126-裁定与待并入批量回写.md` §1.3）：PAYING 单出现第二条成功流水属极低概率兜底，上线前只落实最简原则——事前防重（`out_biz_no` 幂等 + 只查不重提）叠加初期小额人工对账；现行主干的对账逻辑仅能识别同账单日重复成功行、查不出跨账单日的重复成功流水（原 B2-07h 范围）；并且生产环境在通道账单下载接入之前没有账单端口，对账日跑只记「部分完成」，同账单日的重复同样不能自动识别（2026-12-02 核对代码后更正）。所以上线初期须由人工按 `out_biz_no` 跨账单日汇总复核，覆盖本条正文的全部比对内容（匹配、金额、重复、漏单），列入上线检查单，不视为系统已自动兜住，发现同一提现单多条成功流水即告警、冻结该会员提现、转人工；B2-07h / B2-07i / B2-07j 移出上线前阻断，自动预填追回单联动留待上线后另行评估裁定（正文 ②′ 与上文「确有多付」的终态规则不变）。

#### BR-WDR-24 细则 · 提现打款告警

- 状态：默认假设
- 默认值：比例告警按自然日统计、分母 ≥20、只统计 W5/W6，为本条新增，用于避免小样本误报
- 决策人：代理可自定
- 依赖平台能力：无
- 取代：无
- 来源：规划/02 §13、§8.5；后端功能规划 §2.9 规则 2、7
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 例：当日 30 笔 W5/W6 迁移中有 1 笔 W6，失败率 3.3% > 2%，分母 30 ≥20 → 告警。当日 10 笔中 1 笔 W6 → 分母不足，不按比例告警；但如果连续 3 次 W6，仍然告警。
- W11（2026-11-09 编排裁定 D10-1170）：W11 是付款方侧失败后凭成功凭证核销，不是一次新的转账结果，所以不算 W5，也不算 W6；连续 3 次 W6 的序列只看 W5 / W6，W11 不计数也不打断。
- 告警通道与去重窗口（同类告警 30 分钟内合并）见可观测规范。

#### BR-WDR-25 细则 · 用户侧状态文案

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2）（原为待决策：“到账 / 入账”用词属 §14.3 C-02；C-02 已由负责人在变更记录 §3 作出修改决定，用词只落在 BR-TEXT-01、06，本条分支条件不受影响）；2026-10-01 负责人决定自动到账与人工两条路径分别展示时效（docs/changes/20261001-拍板第二批.md OPS-17），本条按此补分支
- 默认值：状态标题随 BR-TEXT-06、术语随 BR-TEXT-01（C-02 默认方案 A），本条不写；PENDING_REVIEW、APPROVED、PAYING 的副文案分支为本条新定，REJECTED、FAILED 副文案的原因与退回金额要素沿用 规划/01 F-WDR-09。C-02 改选方案 B 时只改 BR-TEXT-01、06 与 /v1/dict 字典，本条分支条件不变。
- 决策人：负责人（原为运营；用词属 C-02，由负责人拍板）
- 依赖平台能力：无
- 取代：
  - 本条旧版：「PAID_API / PAID_MANUAL 显示“已到账支付宝”；FAILED 显示“打款失败”；经 W6 失败的单均附【修改收款账号】」
  - 规划/04 §2.4：「FAILED 用户文案“打款失败”」
  - 本条 2026-10-01 前：「在支付宝处理时长实测之前，不写“几分钟内到账”这类时效承诺」；PENDING_REVIEW 不区分自动 / 人工（自动到账路径按 OPS-17 改为显示「预计几分钟内到账」（编排裁定 D10-228，2026-10-23：统一为「预计几分钟内到账」））
- 来源：规划/01 F-WDR-09、J6；规划/04 §2.4；后端功能规划 §2.9 用户侧状态；docs/changes/20261001-拍板第二批.md OPS-17
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

下表只规定每种分支用哪条副文案及其要素；状态标题由 withdrawal_status 按 BR-TEXT-06 映射，本表不列；最终措辞以 /v1/dict 字典为准。第三列是服务端按本表算出、随提现记录下发的分支值（契约 `contracts/enums/fund.yaml` 的 withdrawal_sub_text_branch，CT-20b），只作对照，枚举的形状以契约为准，本表不改枚举（编排裁定 D10-228，2026-10-23）；rejected_offset 一值已由契约线在 CT-20b 加进该枚举（编排裁定 D10-233 ②，2026-10-23）。

| 分支条件（内部状态） | 副文案 | sub_text_branch |
|---|---|---|
| PENDING_REVIEW 且自动判定尚未完成（auto_decision 为空） | 处理中，结果会通知你 | processing |
| PAYING，微信零钱单，needs_manual=false，channel_state=wait_user_confirm 且 now &lt; confirm_deadline（2026-10-04，BR-WDR-33；以下四行微信分支不写到账时效；只有本行显示【去微信确认收款】，条件与取拉起参数的接口相同） | 请在 {confirm_deadline} 前到微信确认收款，逾期未确认会退回可提现余额 | wechat_wait_confirm |
| PAYING，微信零钱单，needs_manual=false，channel_state=wait_user_confirm 且 now ≥ confirm_deadline | 确认时间已过，正在取消这笔转账，结果会通知你 | wechat_confirm_expired |
| PAYING，微信零钱单，needs_manual=false，channel_state=canceling | 这笔转账正在取消，结果会通知你（超时与用户要求取消用同一句） | wechat_canceling |
| PAYING，微信零钱单，needs_manual=false，其余情况（&lt; T+2h） | 微信处理中，结果会通知你 | wechat_processing |
| 非微信零钱单，PENDING_REVIEW，review_mode=auto 且已判定自动到账（auto_decision 非空），auto_decision 无 execute_blocked（编排裁定 D10-228，2026-10-23：补原表漏列的一行，与 BR-TEXT-07「review_mode=auto 的单在 PAYING 前同样显示」一致） | 预计几分钟内到账（OPS-17；措辞以 BR-TEXT-07 为准） | auto_expected_soon |
| 非微信零钱单，review_mode=auto，APPROVED 或 PAYING（&lt; T+2h），needs_manual=false，auto_decision 无 execute_blocked | 预计几分钟内到账（OPS-17；措辞以 BR-TEXT-07 为准；原写「预计几分钟到账」，编排裁定 D10-228，2026-10-23） | auto_expected_soon |
| PENDING_REVIEW（review_mode=manual）且 now &lt; review_deadline | 预计 {review_deadline} 前完成审核（人工审核，工作日 24 小时，BR-TEXT-07） | manual_review_pending |
| PENDING_REVIEW（review_mode=manual）且 now ≥ review_deadline | 审核时间较长，我们正在处理，结果会通知你 | manual_review_overdue |
| APPROVED（含 W9 退回） | 处理中，结果会通知你 | processing |
| PAYING（&lt; T+2h） | {payout_channel_name}处理中，到账后会通知你（原写「支付宝处理中…（通道名按该单的收款通道）」，只改为变量写法，编排裁定 D10-228，2026-10-23） | channel_processing |
| PAYING（≥ T+2h 或 needs_manual；BR-WDR-15 人工处置期间也是这一行（编排裁定 D10-228，2026-10-23）） | 到账有延迟，我们正在核实，结果会通知你 | paying_delayed |
| PAID_API / PAID_MANUAL | 按 BR-TEXT-06（两种状态分句，不带 {paid_at}；到账时间在记录行按 BR-TEXT-11 显示） | paid_api / paid_manual（按状态分开） |
| REJECTED，且驳回原因码为 NEGATIVE_BALANCE（负余额时系统 W3 驳回，BR-WDR-05 (a)；编排裁定 D10-233 ②，2026-10-23） | {reason}；抵扣后的余额以钱包显示为准（代理补全的默认（D10-233），措辞可由负责人调整） | rejected_offset |
| REJECTED（驳回原因码为 NEGATIVE_BALANCE 的走上一行 rejected_offset，不用本行，编排裁定 D10-233 ②，2026-10-23） | {reason}；{amount} 已退回可提现余额 | rejected |
| FAILED（W6，账号类失败码） | {reason}；{amount} 已退回可提现余额，可修改收款账号后重新提现 | failed_account |
| FAILED（W6，其他失败码） | {reason}；{amount} 已退回可提现余额 | failed_other |
| FAILED（W10），判 FAILED 时加了 manual_failed_watch 冻结（BR-WDR-15）（编排裁定 D10-228，2026-10-23：原一行的括注「通道名按该单的收款通道；微信零钱单凭已撤销结案的不写『暂不可提现』一句，BR-WDR-33 ⑧」（内层引号原为「」）改为 {payout_channel_name} 写法与下一行） | {payout_channel_name}未完成转账；{amount} 已退回可提现余额，核实期间 {hold_days} 天内暂不可提现 | failed_manual |
| FAILED（W10），没有加 manual_failed_watch 冻结（微信零钱单凭已撤销结案，BR-WDR-33 ⑧）（编排裁定 D10-228，2026-10-23：由原一行拆出） | {payout_channel_name}未完成转账；{amount} 已退回可提现余额（代理补全的默认（D10-228），措辞可由负责人调整：即上一行去掉「暂不可提现」一句） | failed_manual |

- 表内自上而下取第一条匹配的行（自动到账两行先于 APPROVED、PAYING 通用行）。人工路径不写到账时效；自动到账路径按负责人 2026-10-01 决定（拍板第二批 OPS-17）显示「预计几分钟内到账」（编排裁定 D10-228，2026-10-23：统一为 BR-TEXT-07 的写法，原写「预计几分钟到账」），只用「预计」表述、不写具体分钟数（支付宝处理时长待 BR-WDR-22 实测）；判 auto 后 EXECUTE 受阻（execute_blocked）或到 T+2h 仍未到账时改按通用行显示。
- 表中变量（编排裁定 D10-228，2026-10-23）：
  - `{amount}` 取该单申请金额 amount_fen，和 `{net}`、`{tax}` 一样是按 BR-TEXT-10 格式化后的字符串，已带「¥」，文案里不再写「¥」（REJECTED、FAILED 四行原写「¥{amount}」，照抄会显示成「¥¥10」）。
  - `{reason}`：REJECTED 两行（rejected_offset、rejected）取字典 withdraw_reject_reason 里该单驳回原因码的用户文案（BR-TEXT-08「驳回原因」表，原写「{原因文案}」；原因文案只说原因、不说退回，编排裁定 D10-228 后续，2026-10-23）；FAILED（W6）两行取该单 fail_code 经字典 withdraw_fail_reason 映射出的用户文案（BR-TEXT-08「失败原因映射」，原写「{失败原因}」），未命中映射时用 BR-TEXT-08 给 {reason} 用的不带金额的兜底句。
  - `{payout_channel_name}` 取该单的收款渠道名，与 BR-TEXT-06 同一字段；`{hold_days}` 是该单判 FAILED 时所加 manual_failed_watch 冻结的天数（BR-WDR-15）。
- REJECTED 且原因为 NEGATIVE_BALANCE 一行（编排裁定 D10-233 ②，2026-10-23）：这类驳回的冻结额经 WITHDRAW_RETURN 退回 available、直接抵扣负数（BR-WDR-05 细则），抵扣后可提现余额可能为正、为 0，也可能仍有待抵扣（BR-FUND-18），所以不用通用行的「{amount} 已退回可提现余额」，也不写退回或剩余金额，只说抵扣后的余额看钱包。文案键 `withdraw_detail.sub_text.rejected_offset`（按 D10-228 ① 的键名规则），由内容线在本行回写后建键。例：available=0、frozen=¥10，订单扣回 ¥3 后系统驳回 → 记录「未通过｜有订单被扣回，冻结金额已用于抵扣；抵扣后的余额以钱包显示为准」，钱包可提现 ¥7；扣回 ¥30 时同一句，钱包可提现 ¥0、待抵扣 ¥20。
- FAILED（W10）两行（编排裁定 D10-228，2026-10-23）：分支值都是 failed_manual，不新增枚举值；按该单判 FAILED 时有没有加 manual_failed_watch 冻结选句（接口字段见契约 CT-20b），分两个文案键：有冻结用 `withdraw_detail.sub_text.failed_manual`，无冻结用 `withdraw_detail.sub_text.failed_manual.no_hold`（其余分支的键为 `withdraw_detail.sub_text.<sub_text_branch>`，D10-228 ①）。
- 账号类失败码的清单随 BR-WDR-28 的 definite_fail_codes 验证结果确定（BR-TEXT-08 维护码到文案的映射）；验证前 definite_fail_codes 为空，不会出现 W6，上表两行 W6 只在验证后生效。
- 客服话术的状态标题按 BR-TEXT-06、副文案按上表；客服后台可以看到内部状态。
- 文案经 `/v1/dict` 下发，客户端按版本缓存。
- C-02 已由负责人裁决（变更记录 §3：结算前一律称「预估」，联盟结算并经核对入账后才用确定表达）；用词落在 BR-TEXT-01、06 与 /v1/dict 字典，本条分支条件不变。
- 交易流水号（2026-10-03，功能对照 G-70；本条 ② 展示字段的补充）：提现单为 PAID_API 或 PAID_MANUAL、且记有通道流水号 channel_order_id（接口打款为通道返回的转账单号，BR-WDR-14；手动成功为补录的流水号，BR-WDR-16）时，提现详情显示一行「交易流水号」，用户可以长按或点按钮复制；提现记录列表不显示，其他状态不显示，channel_order_id 为空时这一行隐藏。文案键见 BR-TEXT-14 表 C（withdraw_detail.trade_no）。这个号码用于客服向通道核查与用户自己对账；它会不会原样出现在收款方的支付宝账单或银行流水里、对应接口返回的哪个字段，待 规划/09 CAP-X-06（支付宝）、CAP-X-14（银行卡）核对，核对前页面不写「可在支付宝账单中查到」之类的说法，客服的对账说明按 BR-TEXT-18 细则。

#### BR-WDR-26 细则 · 审核时效与结果通知

- 状态：默认假设
- 默认值：工作日 24 小时（规划/06 Q-B3）。计时口径、超时状态集合 {PENDING_REVIEW, APPROVED}、检查间隔 5 分钟、每单只通知 1 次、免打扰时段内顺延到时段结束（时段按 notify.quiet_hours，见 BR-WATCH-15，当前默认 [22:00, 08:00)）且发送前复查为本条新定；超时推送用户对应 规划/01 J6 第 4 点。
- 决策人：运营
- 依赖平台能力：无
- 取代：
  - 本条旧版：「超时推送文案“提现审核排队中，我们会尽快处理，余额已冻结保留”」（与 BR-TEXT-07 重复维护且措辞不同，改为引用 BR-TEXT-07）
  - 本条旧版：「到期仍为 PENDING_REVIEW 时…按 withdrawal_id + ‘review_overdue’ 去重」（与 BR-TEXT-07 旧版的状态集合、幂等键不一致；状态集合改为 {PENDING_REVIEW, APPROVED}，因为 APPROVED 尚未进入 PAYING，审核环节未结束；幂等键统一为 withdrawal_id:OVERDUE，与 10 AC-S2-29 一致）
  - BR-TEXT-07 旧版中的超时触发逻辑（deadline 计算、5 分钟检查、状态集合、幂等键、22:00–08:00 顺延与发送前复查）并入本条，BR-TEXT-07 只保留展示文案与推送模板
  - 本条旧版：「判定时刻在 22:00–08:00（+08:00）的用户通知延至当日或次日 08:00 发送」（时段写死，与 notify.quiet_hours 重复维护；改为引用 BR-WATCH-15 的 notify.quiet_hours）
- 来源：规划/06 Q-B3；规划/01 F-MSG-02、J6、指标表；后端功能规划 §2.9 用户侧状态；08 §12 BR-TEXT-07；docs/changes/20261001-拍板第二批.md OPS-17
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 工作日日历：配置项 workday_calendar（含国务院公布的放假与调休），每年 12 月录入次年；未录入的日期按周一至周五为工作日。workday_calendar 是规划里的统称，代码与配置注册表按年拆成两个键：`calendar.cn_holidays.<年>`（放假日）与 `calendar.cn_makeup_workdays.<年>`（调休上班日），见 13 §13.2（2026-11-25 补实际键名，编排 D10-2946）。
- PAYING 的进度不在本时限内（由支付宝结果决定，见 BR-WDR-14）。
- 例：周五 20:00 提交 → 周五剩 4 小时，再加周一 20 小时 → deadline 为周一 20:00；20:05 前判定仍 PENDING_REVIEW 或 APPROVED → 告警财务并通知用户 1 次。
- 例：周三 10:00 提交 → deadline 周四 10:00。
- 例：国庆假期 10-03 提交 → 从第一个工作日 00:00 起算 24 小时。
- 例：周六 15:00 提交（非工作日从下一个工作日 00:00 起计）→ deadline 周二 00:00 → 判定在 00:00–00:05 → 财务告警即时发出，用户通知延至周二 08:00；若周二 07:30 已进入 PAYING → 用户通知不发。
- 例：周三 10:00 提交，周四 09:50 审核通过（APPROVED），到 10:05 判定时仍未执行（未进入 PAYING）→ 按超时处理，告警并通知 1 次；之后该单经 W9 退回 APPROVED 也不再通知。
- 指标：工作日 24 小时处理率 ≥95%（规划/01）。
- 审核超时不会自动通过，也不会自动驳回。
- 负责人 2026-10-18 决定（后台第 2 批定稿 ③，`docs/changes/20261018-后台第2批定稿.md`；原为 2026-10-18 后台缺口审计 C 待决定，08 §14.7 已关闭）：平台支付宝余额不足等原因导致打款延迟时不另加主动通知，维持本条现状——只在超时发一次通知（文案 BR-TEXT-07），不加新通知、不对外承诺到账时间；后台打款队列、提现列表与工作台（01 F-ADM-26）显示队列暂停与余额过期状态，只给内部看（规格 `design/specs/_archive/admin/admin-payouts.md`）。

#### BR-WDR-27 细则 · MVP 不做的提现能力

- 状态：已确认（2026-09-30 负责人修改 D10、D12，本条范围随之改写：自动到账规则组移出本条、MVP 实现；通道增加银行卡。依据 docs/changes/20260930-拍板第一批.md §3）
- 默认值：—
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 本条旧版：「自动到账规则组（金额阈值 ≤X 元、时段、首提不自动、当日入账不自动、次数）MVP 不实现」（D10 旧版，改为 MVP 实现，见 BR-WDR-30）
  - 本条旧版：「三项提现预警指标用于自动决策（自动转人工、自动拦截或自动到账判定）MVP 不实现」（改为：命中即阻止自动打款、转人工；自动驳回与自动拦截仍不实现）
  - 本条旧版：「MVP 只实现 AlipayChannel」（D12 旧版，改为 AlipayChannel 与 BankCardChannel）
  - 本条旧版细则：「MVP 所有提现都人工审核（D10）」「withdraw.auto_payout.enabled 存在但为 false，接口拒绝把它设为 true（P1 之前不能开启）」
- 来源：规划/00 §3.2 D10、§4；规划/01 F-WDR-10；后端功能规划 §2.9 通道；PRD v2.1 §2、§14.4；参考_花卷云查漏底稿 §7；docs/changes/20260930-拍板第一批.md §3 D10、D12

- 风险标签与三项预警指标在 MVP 的用途：以 risk_flags 提示审核人（BR-WDR-10、BR-WDR-29），并作为自动到账的风控条件，命中即转人工（BR-WDR-30 ⑫）；不用于自动驳回或自动拦截申请。
- 例：配置项 `withdraw.auto_payout.enabled` 按 BR-WDR-30 可以开启；灵工通道 FlexLaborChannel 的配置项不存在，不能开启。
- 同步落点（2026-09-30 拍板第一批）：规划/01 F-WDR-10 只保留灵工通道与条件模式（P1），自动到账规则组拆出为 M-内测；规划/05 P1 清单去掉自动到账规则组；规划/00 §4 范围裁决表对应行。

#### BR-WDR-28 细则 · 打款结果判定清单

- 状态：待验证
- 默认值：验证前三份清单为空，只有查询成功状态映射为 success；遇到未识别的业务码即暂停队列（本条新增）
- 决策人：负责人
- 依赖平台能力：支付宝失败码、付款方侧码、查询状态语义（BR-WDR-22 ⑤，06 Q-G8 待验证）
- 取代：
  - 规划/02 §5.3 时序图：「明确失败（姓名不符、账号不存在等）→ FAILED（改为：只有码在已验证清单内才判失败）」
  - 本条正文 2026-11-23 前写法：「由 finance 提议、super step-up 后生效，并经负责人确认」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，清单修改不做二次验证，负责人确认照旧，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：规划/02 §5.3；规划/09 CAP-X-06；后端功能规划 §2.9 payout-worker 规则 2、6
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 验证前遇到未识别业务码就暂停队列，原因：余额不足一类的码在识别之前，后续的单会一个接一个同样失败，并全部在 24 小时后落入人工处置。暂停后，尚未发出转账的单在复核时走 W9（queue_paused），没有转账记录，恢复后可以重新执行。代价是某个收款人自身的错误（例如账号不存在）也会暂停整个队列，内测规模下可以接受。
- 例（验证前）：T=10:00 转账同步返回“收款人姓名不符”一类的码 → 保持 PAYING，按 BR-WDR-14 查询；queue_paused=true 并告警；24 小时仍未知 → needs_manual，按 BR-WDR-15 处置。
- 例（假设 BR-WDR-22 验证后已把该码列入 definite_fail_codes）：同样的返回 → W6，写 WITHDRAW_RETURN，推送 + 短信“打款未成功：收款账号实名与你的实名不一致，¥x 已退回”（措辞以 BR-TEXT-06、BR-TEXT-08 为准），不暂停队列。
- 例：查询返回 SUCCESS → W5；查询返回 FAIL（验证前映射为 unknown）→ 继续按节奏查询。

#### BR-WDR-29 细则 · 审核风险标签与提现预警指标

- 状态：默认假设
- 默认值：三项提现预警指标在 MVP 计算并打标，不自动驳回；对自动到账的作用由 BR-WDR-30 ⑧ 按独立的预警阈值判定（2026-09-30 负责人补充后，本条 ④⑤⑥ 的阈值只用于审核标签），命中即阻止自动打款、转人工（与 BR-WDR-27、BR-WDR-30 一致；2026-09-30 D10 修改前的依据为后端功能规划 §2.12「全人工期间只打标」）。③ 的口径与阈值以 BR-ID-37 为准（默认第 3 个账号起打标）；④ 的 30% 且 ≥3 单沿用 规划/01 F-RISK-03；⑤ 的 5000bp / 5000bp / 最少 5 单、⑥ 的 10000bp 为本条新定（花卷云只给出“超 X%”，未给值），理由：只作提示，偏宽松以减少审核噪音，内测后按命中率调整。
- 决策人：财务
- 依赖平台能力：无（⑤ 只用订单同步已有的预估佣金与计佣金额，不依赖单独的佣金率字段）
- 取代：
  - BR-WDR-27 旧版规则一览：「三项提现预警指标 MVP 不实现」（改为自动决策不实现、打标实现）
  - BR-WDR-10 旧版：「近 60 天维权失效占比高」等标签只列名称、未定义窗口与阈值
  - 本条旧版：「风险标签只供审核人参考，不自动驳回、不自动放行、不改变校验结果」「全人工期间只打标」（D10 旧版；改为命中即阻止自动打款、转人工）
  - 本条 2026-09-30 第一批版：「命中任一标签（含 risk_calc_failed）的单不得自动打款，转人工审核」（负责人 2026-09-30 补充自动到账按花卷云字段设计后，改为只有 BR-WDR-30 ⑫ risk_block_flags 所列标签阻止自动打款；①②④⑤⑥ 对自动到账的作用由 BR-WDR-30 ④⑥⑧ 判定，避免两套阈值叠加使花卷云对应项失去作用）
  - 本条旧版 ③：「本次请求的 device_id 在 30 天窗口内登录过的不同 user_id 数（含本人）≥ risk.withdraw.same_device_accounts（默认 3）」（与 BR-ID-37 的键 device_hash、720 小时窗口、只标第 3 个起的账号、配置 risk.device_login_accounts_limit 均不一致；旧写法会把同设备前 2 个账号也打标。改为引用 BR-ID-37，删除 risk.withdraw.same_device_accounts；分歧登记 14 §14.3）
  - 本条细则 2026-11-23 前写法：「阈值修改按 BR-WDR-17：有权限者 step-up 后生效」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，阈值修改不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：参考_花卷云查漏底稿 §7 提现预警、§16 #19；后端功能规划 §2.12 风控（同设备多账号、恶意维权、提现预警）、§2.6 会员口径（首提、当日入账）；规划/01 F-RISK-03；08 §10 BR-ID-31；docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）
- 需同步修改的规划文档：2 处（规划/04 §3.2 withdrawals 增加 risk_flags_at 并定义 risk_flags 结构；规划/01 F-RISK-03 补三项预警指标，引用本条），已同步 2026-10-01（README §0.6）

- 边界：比较一律用“>”（④⑤⑥）或“≥”（⑤ 的单笔佣金率与最少单数），按上表；③ 的边界按 BR-ID-37；恰好 3000bp 不命中 ④。
- 例（③，口径见 BR-ID-37）：同一 device_hash 在 720 小时内先后登录 A、B、C 三个账号 → A、B 申请提现不打 same_device_multi_account，C 申请时打标。
- 口径：④⑤ 只看自购单（buy_type=self），因为维权与高佣自买由购买者本人造成；⑥ 的分母含自购、分享、直推三类受益份额，因为提现额来自同一余额（各类收入合计）。
- 快照：risk_flags 是申请时刻的快照，审核人看到的值不随之后的订单变化而变；审核详情页可提供【重新计算】按钮（代理可自定），结果另存，不覆盖快照。
- 例：t=2026-10-12 10:00 申请 ¥300。近 60 天自购子订单 10 单，其中 4 单 VOID → 4000bp > 3000bp 且 4 ≥ 3 → invalid_ratio_60d。近 30 天提现（含本单）¥500，近 60 天确认收货的返利份额 ¥320 → 500×10000/320=15625bp > 10000bp → withdraw_vs_received。
- 例：近 60 天自购子订单 4 单且全部佣金率 ≥50% → 分母 4 &lt; 5，不计 ⑤。
- 例：会员首次申请 ¥10，余额来自 70 天前确认收货、已入账的订单，近 60 天没有确认收货订单（分母 0）→ 同时打 first_withdrawal 与 withdraw_vs_received。
- 阈值修改按 BR-WDR-17：有权限者修改后生效，并记审计（2026-11-23 起不做二次验证，BR-ID-34）。
- 与自动到账的衔接（2026-09-30，D10；同日负责人补充后修订）：自动判定（BR-WDR-30 ⑫）读取 W1 时写入的 risk_flags 快照，并实时检查 ⑨；快照中属于 `withdraw.auto_payout.risk_block_flags`（默认 same_device_multi_account、had_negative、recon_diff、payee_prev_other_user、risk_calc_failed）的标签，或实时 blacklist_hit 命中 → 判 manual，auto_decision 记录命中的标签 code（`risk_flag:<code>`）。① first_withdrawal、② credited_today、④ invalid_ratio_60d、⑤ high_commission_ratio_60d、⑥ withdraw_vs_received 照常计算并在审核页展示，但默认不在 risk_block_flags 中：它们对自动到账的作用分别由 BR-WDR-30 ④ 首提限制、⑥ 当日提现、⑧ 订单佣金预警（阈值独立配置，计算复用本条 ④⑤⑥ 的函数）承担；有权限者可把它们加入 risk_block_flags（BR-WDR-17）。标签仍不自动驳回。原「⑤⑥ 阈值偏宽松意味着更多单可自动打款」的顾虑随之转为 BR-WDR-30 ⑧ 预警阈值的取值问题（见 7.3 第 12 条）。
- 同步落点（2026-09-30 拍板第一批）：规划/01 F-RISK-03 补「提现风险标签命中即不自动打款、转人工（BR-WDR-29、BR-WDR-30）」；规划/04 §3.2 withdrawals 的 risk_flags 结构定义与 auto_decision 一并定义（与 README §0.6 已登记的 risk_flags_at 同一处）。

#### BR-WDR-30 细则 · 自动到账规则组与风控转人工

- 状态：已确认（负责人已定方向：MVP 就做自动到账规则组与风控规则，命中自动规则且未命中风控的提现自动打款，其余转人工审核，规则与阈值由后台配置。2026-09-30 负责人补充：自动到账条件按花卷云后台「自动到账设置」的字段设计（默认值的取值依据见私有材料）；「仅自购账户可自动到账」取消。各项默认值与条件含义由负责人 2026-10-01 确认按 9-30 稿默认，总开关默认关、内测稳定后再开，依据 docs/changes/20261001-拍板第二批.md FUND-02、FUND-08；原为待决策，变更记录 §6「自动到账规则阈值」、§10）
- 默认值：下表，负责人 2026-10-01 确认（FUND-08；取值依据见私有材料）；「本系统附加」指花卷云无此项、属本系统已有风控或资金控制的条件。

| # | 花卷云设置项（自动到账设置） | 配置键（前缀 `withdraw.auto_payout.`）与取值范围 | 默认值 | 默认值来源 |
|---|---|---|---|---|
| ① | 自动到账：关闭 / 开启 | `enabled` ∈ {off, on} | off | 负责人 2026-10-01 确认默认关、内测稳定后再开（FUND-02） |
| ② | 金额限制：提现金额不高于 N 元自动到账（0–10000） | `max_amount_fen`，0–1000000 分；0 表示任何金额都不自动到账 | 30000（¥300） | 已确认（FUND-08） |
| ③ | 开启时段：[9:00–22:00 整点] 至 [9:59:59–22:59:59] | `window_start` ∈ {09:00:00, 10:00:00 … 22:00:00}；`window_end` ∈ {09:59:59, 10:59:59 … 22:59:59}；window_end > window_start | 09:00:00 / 22:59:59 | 已确认（FUND-08） |
| ③ | 时段限制：关闭 / 开启 | `window_limit_enabled` ∈ {off, on} | off | 已确认（FUND-08）（与开启时段的关系见下文） |
| ④ | 首提限制：关闭 / 开启 | `first_withdrawal_limit_enabled` ∈ {off, on} | off | 已确认（FUND-08） |
| ⑤ | 冻结金额：不自动到账（花卷云只有这一个选项） | `frozen_balance_policy` ∈ {no_auto} | no_auto | 本系统口径见下文（已确认，FUND-08） |
| ⑥ | 当日提现：不自动到账（花卷云只有这一个选项） | `same_day_policy` ∈ {no_auto} | no_auto | 含义见下文（2026-12-30 改口径） |
| ⑦ | 次数限制：同一支付宝账号最多自动到账 N 次/天、N 次/月；同一会员 N 次/天、N 次/月 | `payee_daily_max_count` / `payee_monthly_max_count` / `user_daily_max_count` / `user_monthly_max_count`，整数 ≥0，0 表示不限 | 1 / 2 / 1 / 1 | 已确认（FUND-08） |
| ⑧ | 订单佣金（预警）：60 天内佣金比例 > X% 的订单占总订单 > Y% 预警；60 天失效（含维权失效）订单占比 > Z% 预警；30 天内提现金额 > 60 天确认收货佣金 W% 预警 | `warn.high_commission_rate_bp`（X）/ `warn.high_commission_order_ratio_bp`（Y）/ `warn.invalid_ratio_bp`（Z）/ `warn.withdraw_received_ratio_bp`（W），单位 bp，0–10000 | 10000 / 10000 / 10000 / 0（即 100% / 100% / 100% / 0%） | 已确认（FUND-08） |
| ⑨ | —（花卷云无此项，本系统附加） | `platform_daily_max_fen`，≤ `payout.daily_cap_fen`；0 表示任何金额都不自动到账（与 ② 同口径，2026-10-27 编排裁定 D10-377） | 200000（¥2,000） | 本系统附加，沿用本条前版保守默认，已确认（FUND-08） |
| ⑩ | —（花卷云无此项，本系统附加） | 固定条件，不设配置 | 未满 18 周岁不自动 | 本系统附加（BR-WDR-06、BR-ID-26） |
| ⑪ | —（花卷云无此项，本系统附加） | 不设配置，读 `payout.channel_enabled.<channel>` | — | 本系统附加（BR-WDR-32；取代前版 channels={alipay}） |
| ⑫ | —（花卷云无此项，本系统附加） | `risk_block_flags`，取值为 BR-WDR-29 标签 code 的集合 | {same_device_multi_account, had_negative, recon_diff, payee_prev_other_user, risk_calc_failed}，另实时检查 blacklist_hit（固定，不可移除） | 本系统附加（BR-WDR-29） |
| ⑬ | —（花卷云无此项，本系统附加） | 不设配置 | — | 本系统附加（BR-WDR-05、BR-WDR-10） |
| 校验 | —（花卷云无此项，本系统附加） | 保存时：`max_amount_fen` ≤ `withdraw.max_amount_fen`；`platform_daily_max_fen` ≤ `payout.daily_cap_fen` | — | 本系统附加（原「max_amount_fen < 第二人审批单笔阈值」随拍板第二批 §8 ADD-05 取消第二人审批而删除） |

- 决策人：负责人、财务（阈值）；负责人（开启）
- 依赖平台能力：打款结果判定按 BR-WDR-28（待验证）；自动到账不放宽 BR-WDR-14 只查不重提
- 取代：
  - 规划/00 §3.2 D10 旧版：「全部人工审核 + 后台批量调用支付宝接口打款；自动到账规则组 P1」
  - BR-WDR-27 旧版：「自动到账规则组（金额阈值 ≤X 元、时段、首提不自动、当日入账不自动、次数）MVP 不实现」
  - BR-WDR-10 旧版：「MVP 的提现单全部人工审核」
  - BR-WDR-29 旧版：「风险标签只供审核人参考，不自动放行」
  - 本条 2026-09-30 第一批版条件与默认值（负责人同日补充后按花卷云字段改写，逐项去向见下文「前版条件的去向」）：「② account_types 默认 {SELF}（仅自购账户）；③ channels 默认 {alipay}；④ single_max_fen 默认 5000 分（¥50）；⑤ user_daily_max_fen 默认 5000 分；⑥ platform_daily_max_fen 默认 200000 分；⑦ min_account_age_days 默认 30；⑧ min_paid_count 默认 1；⑨ payee_change_cooldown_hours 默认 168；⑩ hours 默认 [09:00, 21:00)；⑪ 未满 18 周岁不自动；⑫ risk_flags 为空（全部 BR-WDR-29 标签）」
  - 本条 2026-09-30 写法：「各项默认值与部分条件的含义仍待负责人确认」「不承诺“秒到”或具体时效（对外承诺由负责人决定）」（负责人 2026-10-01 确认默认，FUND-02、FUND-08；判 auto 的单显示「预计几分钟内到账」（编排裁定 D10-228，2026-10-23：统一为「预计几分钟内到账」），OPS-17）
  - 本条 2026-10-01 写法：「SELF、PROMO 两个账户都适用（PROMO 仍受 withdraw.account_enabled.PROMO 约束）」「保存校验 max_amount_fen < payout.second_approval_single_fen」「⑤(b) 两个账户 frozen_fen 合计」「⑦ SELF 与 PROMO 合计」「职责分离的替代控制」（拍板第二批 §8 ADD-05、ADD-06）
  - 本条细则 2026-10-03 前没有开启总开关的前置检查（对账能力没验证时打开自动出款，结果未知的单没法判失败，重复打款与漏单发现不了；负责人选决-09 A）（2026-10-03 资金规则对齐（负责人批准），方案 §6.15，决-09）
- 来源：docs/changes/20260930-拍板第一批.md §3 D10；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；花卷云后台资料 09_财务管理 §3.3 自动到账设置、§4 会员提现管理（本地原始资料，不进仓库；只参照功能与取值，不沿用其字段编码与接口路径，D19）；规划/00 §3.2 D10、§4；规划/01 F-WDR-10；后端功能规划 §2.9 通道、§2.12 风控；参考_花卷云查漏底稿 §7 自动到账规则组；docs/changes/20261001-拍板第二批.md FUND-02、FUND-08、OPS-17、§8 ADD-05、ADD-06

- 判定顺序与记录：①–⑬ 全部检查，不在第一个不满足处停止；auto_decision.failed_conditions 记录全部未满足条件的 code：disabled（①）、max_amount（②）、outside_window（③）、first_withdrawal（④）、frozen_balance（⑤）、same_day（⑥）、payee_daily_count / payee_monthly_count / user_daily_count / user_monthly_count（⑦）、warn_high_commission / warn_invalid_ratio / warn_withdraw_received（⑧）、platform_daily_max（⑨）、minor（⑩）、channel_disabled（⑪）、risk_flag:&lt;code>（⑫）、w2_guard（⑬）。① 为 off 时只记 disabled。
- ② 金额上限：比较 amount_fen（申请额，含手续费与税），边界含等号：¥300.00 自动、¥300.01 转人工。0 按花卷云字面「不高于 0 元」处理，即全部转人工。花卷云允许到 10000 元，本系统上限为 `withdraw.max_amount_fen`（第二人审批阈值随 ADD-05 取消）。
- ③ 时段：时刻取 created_at（+08:00）的时分秒，闭区间 [window_start, window_end]。花卷云「开启时段」与「时段限制」两项并列，关系未写明；负责人 2026-10-01 确认按候选 A 实现（FUND-08）：window_limit_enabled=off 时不限时段（开启时段不生效，全天自动到账）；=on 时只有时段内提交的单可自动，时段外提交的单转人工，不在下一个时段开始时补判。候选 B：开启时段始终生效；时段限制开关只决定时段外提交的单是转人工（on），还是排队到下一个时段开始时再判定（off）。按默认值（off）即全天含夜间都可自动到账。
- ④ 首提：口径同 BR-WDR-29 ① first_withdrawal（该会员没有 status ∈ {PAID_API, PAID_MANUAL} 的提现单）。默认 off 表示首次提现也可自动到账（前版默认为首提不自动）；first_withdrawal 标签仍在审核页展示。
- ⑤ 冻结金额：花卷云「冻结金额：不自动到账」未写明冻结金额的定义；本系统没有「部分余额冻结」子户（BR-FUND-14 的 frozen 只放非终态提现单金额）。负责人 2026-10-01 确认（FUND-08）：判定时满足任一即视为「有冻结金额」：(a) 存在生效的 withdraw_holds，或 risk_state ∈ {frozen, appealing}（申请时已按 BR-WDR-03 ⑦ 拦截，判定异步，再查一次）；(b) 该会员 frozen_fen > 本单 amount_fen（除本单外还有未完结的提现单占用冻结额）。
- ⑥ 当日提现（2026-12-30 改口径，`docs/changes/20261230-提现以自动打款为主.md`）：会员在判定时刻所在的 +08:00 自然日内已有提现到账（status ∈ {PAID_API, PAID_MANUAL} 且 paid_at 落在当日，不分收款方式和自动 / 人工）→ 不自动。当天有收益入账不再影响自动到账：月结批次入账的当天正是集中提现的日子，旧口径会让这一天的单全部转人工，而入账的钱已经跟联盟账单核对过。credited_today 标签照常计算并在审核页展示（BR-WDR-29 ②）。取代本条 2026-10-01 写法（FUND-08）：「申请当日（+08:00 自然日 00:00 至申请时刻）该会员有收益入账即不自动」。
- ⑦ 次数：计数对象为 review_mode=auto、status ∉ {REJECTED, FAILED} 的提现单，按 reviewed_at 落在当前 +08:00 自然日 / 自然月，含本单，比较「已有数 + 1 ≤ 上限」。同一收款账号按快照收款账号 HMAC（支付宝、银行卡或微信零钱）跨会员合计；同一会员按 user_id。0 表示不限（与 BR-WDR-04 一致；花卷云未写明 0 的含义，负责人 2026-10-01 确认，FUND-08）。按默认值，同一会员每月只有第 1 笔可自动到账。前版「单用户单日自动合计 ≤ ¥50」删除，由本项次数与 ② 单笔上限替代（默认每会员每日最多 1 笔 × ¥300）。
- ⑧ 订单佣金预警：窗口、分子分母与计算函数复用 BR-WDR-29 ⑤（高佣订单占比）、④（失效含维权占比）、⑥（30 天提现额 / 60 天确认收货佣金），以 t = created_at 在判定时计算，阈值读本组配置；与 BR-WDR-29 的差异：一律用「>」（花卷云「超过」），单笔佣金率也用「> X」；不适用 BR-WDR-29 的最少单数条件（invalid_min_count、min_orders，花卷云无此项）。分母为 0 时，高佣占比与失效占比不命中，提现额 / 确认收货佣金命中（与 BR-WDR-29 ⑥ 一致）。Y、Z、W 为 0 时对应预警项不启用：照字面「> 0%」会使几乎所有单都命中，W 的默认值 0 按「不启用」理解，负责人 2026-10-01 确认（FUND-08）。按默认值，三项实际都不会命中（占比不可能 > 100%，W=0 不启用）。三项实际值写入 auto_decision，审核人可见。
- ⑨ 全平台日累计：口径为 review_mode=auto、reviewed_at 落在当前 +08:00 自然日、status ∉ {REJECTED, FAILED} 的单的 amount_fen 合计，含本单。按默认值（单笔 ≤ ¥300、全平台 ≤ ¥2,000），每天约 6–7 笔后转人工；是否随 ② 调高由负责人、财务确认。
- ⑪ 通道：快照收款方式对应通道未开通（如银行卡通道 off，BR-WDR-32 ①）→ 判 manual，不再先判 auto 再在 EXECUTE 时跳过。
- ⑫ 风控：risk_block_flags 只能取 BR-WDR-29 已定义的标签 code，保存时校验；blacklist_hit 的实时检查固定执行，不可移除。①②④⑤⑥ 标签默认不在集合中，理由见 BR-WDR-29 细则「与自动到账的衔接」。
- 前版条件的去向（负责人 2026-09-30 补充后）：仅自购账户 → 取消（「有佣金都属于推广」；单一余额后不再区分账户，ADD-06）；仅支付宝 → 改为 ⑪ 通道已开通；单笔 ≤ ¥50 → ② 花卷云金额上限（¥300）；单用户单日 ≤ ¥50 → 删除，由 ⑦ 次数替代；全平台单日 ≤ ¥2,000 → 保留为 ⑨（本系统附加）；注册 ≥30 天 → 删除（花卷云无此项，也不属本系统已有风控）；已成功提现 ≥1 次 → ④ 首提限制（默认关）；换收款账号后 7 天 → 删除（花卷云无此项；换绑频次由 BR-WDR-02 每月上限与 BR-WDR-29 ⑩ payee_prev_other_user 约束）；09:00–21:00 → ③ 花卷云时段；未满 18 周岁不自动 → 保留为 ⑩（本系统附加）；全部风险标签 → ⑫ 阻断标签集合（本系统附加）；单笔上限 &lt; 第二人审批阈值 → 曾保留为保存校验，随 ADD-05 取消第二人审批而删除。
- 判定时点与并发：由与 W1 同一事务入队的领域事件 withdrawal.created 在提交后触发，每单只判定一次。判定在 BR-WDR-07 同样的锁顺序下进行（先锁 users 行，再锁余额行），⑦ 的收款账号次数与 ⑨ 的全平台累计在 `pg_advisory_xact_lock('auto_payout_daily')` 内计算，然后以 CAS（status=PENDING_REVIEW）执行 W2；CAS 影响 0 行（人工已先处理）即结束，不再改 auto_decision 以外的字段。
- 自动路径的风险控制：自动路径的 W2、W4 均由系统执行（reviewer_id 为空，executor 记 system:auto_payout），每单独立 kind=auto 批次；风险由 ② 单笔上限、⑦ 次数上限、⑨ 全平台日累计上限、⑫ 风控转人工控制。负责人 2026-10-01 确认（按 9-30 稿默认，FUND-02）；人工路径的人员互斥与批次第二人审批已随拍板第二批 §8 ADD-05 取消（BR-WDR-11）。
- EXECUTE 未通过（2026-12-30 改为自动重试，`docs/changes/20261230-提现以自动打款为主.md`）：判 auto 并已 W2 的单，EXECUTE 前置不满足时留在 APPROVED，auto_decision 追加 execute_blocked 及原因，分两类处理：
  - **等系统重试**：payout_disabled、queue_paused、channel_disabled、watermark_stale、watermark_below_forecast、watermark_usable_exceeded；以及发出转账前经 W9 退回、hold_reason ∈ {payout_disabled, queue_paused, channel_disabled, daily_cap} 的。这些都不是这张单的问题，条件恢复后就该继续打。worker 每 5 分钟扫一次，按 reviewed_at 从早到晚逐单重试，每张单一个独立事务，每轮有数量上限，上一轮没跑完不开下一轮，多个 worker 进程并存时也只有一轮在跑。逐单判断用取得该单行锁之后的时刻，不用整轮开始的时刻。一轮做不完的，下一轮从停下的地方接着往后做，做到末尾后下一轮再从最早的开始，持续受阻的单因此不会一直挡住后面的单。停下的位置和 5 分钟的间隔由每个 worker 进程各自记、各自算，不做跨进程共享：部署只有一个 worker，切换版本时才短暂并存；重启或换进程后从最早的开始，最多是多查一遍、晚几轮轮到，不会漏单，也不会重复打款。轮到的每张单都完整检查一遍（总开关、实时黑名单、各开关、会员阻断与水位），不因为同通道前一张刚被水位拒绝就跳过。hold_reason=daily_cap 的单从退回的次日（+08:00）起才重试，当天不占名额。两种原因都有时，两种都属于本类才重试（例：留着旧的 watermark_stale、又以 single_cap 退回 → 转人工），免得反复执行、反复退回。
  - **转人工**：member_blocked、has_transfer_attempt、not_approved、hold_reason ∈ {member_blocked, single_cap}，以及重试时才发现的两种情况：总开关已关（execute_blocked=auto_disabled）、命中实时黑名单（execute_blocked=blacklist_hit）。写成这几个原因后不再自动重试，进入待审，由人按 BR-WDR-11、12 处理。
  - 重试前在同一事务内按判定时的锁顺序加锁并重读单据，只处理仍为 APPROVED、review_mode=auto、没有转账尝试的单；先查总开关、实时黑名单、payout.enabled、queue_paused 和通道开关，过了才走 BR-WDR-12 的 EXECUTE，由它再查会员阻断与水位。开关、暂停、通道没恢复时什么都不写，不留空批次。原因变了就更新 execute_blocked；执行成功就去掉它。
  - 不重新判定 ①–⑬，也不重复计入 ⑦ ⑨（按 reviewed_at 计数，不变）。只查不重提不受影响：已经有转账尝试的单永远不会被重试（BR-WDR-14）。积压的单集中恢复时，由 BR-WDR-18 的水位、单笔与单日上限兜底。
  - 人工随时可以把等重试的单勾进人工批次，或驳回；谁先拿到锁谁生效，另一方因状态已变而结束。
- 可追溯：auto_decision = {result, failed_conditions[], warn_values, rule_version, decided_at}；rule_version 为保存配置时递增的版本号，配置快照随版本留存，便于事后复盘为何自动打款。
- 后台配置页：「自动到账设置」分组按上表 ①–⑧ 的顺序与花卷云一一对应展示，⑨–⑫ 另列「本系统附加」分组并注明花卷云无此项；⑤⑥ 只读显示「不自动到账」。① 总开关 `enabled` 在本页只读显示状态并放【去紧急开关页】入口，修改只在紧急开关页（规划/04 §10.2）、需 `switch.all`（负责人 2026-10-18 后台第 2 批定稿 ①，`docs/changes/20261018-后台第2批定稿.md`；规格 `design/specs/_archive/admin/admin-withdrawals.md`）。只参照花卷云的功能与取值，配置键与接口按本系统命名（D19）。
- 用户侧：不向用户展示自动规则与阈值，不承诺“秒到”；判 auto 的单按负责人 2026-10-01 决定显示「预计几分钟内到账」（拍板第二批 OPS-17，分支条件见 BR-WDR-25；编排裁定 D10-228，2026-10-23：统一为 BR-TEXT-07 的写法）；状态标题与副文案按 BR-TEXT-06、BR-WDR-25，自动到账的单同样经过「审核中 → 打款中 → 已到账」。
- 告警：当日自动到账合计达到 platform_daily_max_fen 的 80% 时告警财务（并入 BR-WDR-24 告警清单，默认处理）。
- 开启前置检查（负责人 2026-10-03 资金规则对齐决-09 选 A；2026-12-30 去掉账单与对账天数两项，`docs/changes/20261230-提现以自动打款为主.md`）：把 ① `enabled` 改为 on 之前，系统校验 BR-WDR-22 ②（单笔与单日限额）、⑤（失败码与查询状态）已在 规划/09 判为支持，任一不满足不得开启。这两项各验证一次即可，不是每天的工作。⑧（按日账单含 out_biz_no）与每日通道对账连续跑通天数（BR-WDR-23）改为参考项：照常读取和列出，不影响开启。理由：打款结果由转账返回和按 out_biz_no 查询得出，防重复打款靠一单至多一次转账尝试（BR-WDR-12、13、14），都不依赖账单；要求人每天核对支付宝账单不现实（负责人 2026-12-30）。账单对账接通后仍作为事后核对。开启仍须负责人确认（BR-WDR-17）。取代：「任一不满足不得开启」原含 ⑧ 与连续跑通天数。
- 以下例子假设 `enabled`=on，其余取默认值：
- 例：会员已有 2 笔已到账提现，本月尚无自动到账，无阻断标签，10:30 申请 ¥280 → auto：系统 W2，建 kind=auto 批次执行，进入 PAYING，其后按 BR-WDR-14 判定结果。
- 例：申请 ¥350 → ② 不满足 → manual，failed_conditions=[max_amount]。
- 例：首次提现 ¥50，首提限制 off → 不因首提转人工，审核页仍显示 first_withdrawal 标签；若财务把首提限制改为 on → manual，failed_conditions=[first_withdrawal]。
- 例：会员 10 月 3 日已有 1 笔自动到账，10 月 20 日再申请 ¥100 → ⑦ user_monthly_max_count=1 不满足 → manual，failed_conditions=[user_monthly_count]。
- 例：10 月 24 日月结批次给该会员入账，当天 15:00 申请、当天还没有到账的提现 → ⑥ 满足，可自动到账。当天 10:00 已有一笔人工审核的提现到账，15:00 再申请 → ⑥ 不满足 → manual，failed_conditions=[same_day]。
- 例：23:30 申请，时段限制 off → 不因时段转人工；若改为 on → manual，failed_conditions=[outside_window]，次日由人工审核。
- 例：会员用银行卡收款，银行卡通道 off → ⑪ 不满足 → manual，failed_conditions=[channel_disabled]。
- 例：risk_flags 含 had_negative → ⑫ 不满足 → manual，failed_conditions=[risk_flag:had_negative]。
- 例：判 auto 后水位数据过期（BR-WDR-18）→ 单据留 APPROVED、execute_blocked=watermark_stale，后台显示「等待自动打款」与原因，不计入待审；打款进程查到新余额后，worker 下一轮重试 → 进入 PAYING，execute_blocked 去掉，转账 1 次。
- 例：判 auto 后总开关被关掉 → 下一轮重试时写 execute_blocked=auto_disabled，进入待审，由人处理；再打开总开关也不会自动重试这张单。
- 同步落点（2026-09-30 负责人补充）：规划/04 §10 配置键 withdraw.auto_payout.\* 按上表替换（删除 account_types、channels、single_max_fen、user_daily_max_fen、min_account_age_days、min_paid_count、payee_change_cooldown_hours、hours；新增 max_amount_fen、window_start、window_end、window_limit_enabled、first_withdrawal_limit_enabled、frozen_balance_policy、same_day_policy、payee_daily_max_count、payee_monthly_max_count、user_daily_max_count、user_monthly_max_count、warn.\*、risk_block_flags；保留 enabled、platform_daily_max_fen），§3.2 withdrawals.auto_decision 结构增加 warn_values 与新条件 code；规划/01 F-WDR-10、F-ADM-12「提现设置」按花卷云分组列出自动到账设置与本系统附加项；规划/06 Q-B3「自动到账规则阈值」行改为按本条默认、待确认；08 14 §14.1 BR-WDR-30 行的默认值摘要改为本条新默认（原写「单笔与单用户单日 ≤ ¥50、全平台单日 ≤ ¥2000、注册 ≥30 天…」）；规划/10 AC-S2 自动到账用例改为：命中自动 → PAID_API（含 PROMO）；超金额上限 / 时段限制开启且时段外 / 首提限制开启且首提 / 当日入账 / 次数超限 / 阻断标签 / 银行卡通道未开通 → 转人工；判 auto 后水位不足 → 转人工批次；自动路径超时仍只查不重提；docs/changes/20260930-拍板第一批.md §9 第 9 项的当前默认已被本条取代。
- 同步落点（2026-09-30 拍板第一批）：规划/00 §3.2 D10 行、§4 资金行与范围裁决表「自动到账规则组 MVP」行；规划/01 F-WDR-10（自动到账规则组改 M-内测）、F-ADM-07、F-ADM-12 配置中心「提现设置」补自动到账规则、F-RISK-03；规划/04 §3.2 withdrawals 增加 review_mode、auto_decision，payout_batches 增加 kind，§4 状态机 4.2 行，§10 配置键 withdraw.auto_payout.\*；规划/05 B2-05（自动判定 worker）、B2-06（自动批次）、B2-09、F1-08（后台自动规则配置与转人工原因）；规划/06 Q-B3 增加「自动到账规则阈值」行（负责人、财务）；规划/10 AC-S2 新增自动到账用例；08 14 §14.1 登记本条；08 README 规则索引增加本条；08 12_TEXT BR-TEXT-07 时效说明措辞复核。

#### BR-WDR-31 细则 · 劳务协议签署

- 状态：已确认（负责人已定方向：个人用户须签劳务协议，打款走企业支付宝与银行卡，具体在 UI / UX 中体现；2026-09-30 负责人补充：适用于所有提现用户、所有账户，不再区分。负责人 2026-10-01 确认所有人首次提现前签、协议改版标记需重签，依据 docs/changes/20261001-拍板第二批.md FUND-05；协议文本、签署流程细节与是否需第三方电子签名仍待法务，变更记录 §6「劳务协议」；原为待决策）
- 默认值（适用范围、签署时点与改版重签由负责人确认，FUND-05；签署方式与留存细节为默认处理，待法务确认）：
  - 适用范围（负责人 2026-09-30 补充，已定）：所有提现用户的所有提现都须先签署，不区分收益来源——自购也属于推广，有佣金的都属于推广（单一余额，拍板第二批 §8 ADD-06）。签一次对后续提现持续有效，直到后台发布需重签的新版本。
  - 签署方式：App 内点击签署（勾选 + 按钮），服务端留存签署记录；是否需要接入第三方电子签名（CA 证书、签署存证）由法务决定，决定前按本条留存。
  - 签署入口：提现流程内，实名 → 绑定收款账号 → 签署劳务协议 → 输入金额 → 提交（2026-11-14 起提交前不再有二次验证一步，BR-WDR-01）；也可在「我的 → 设置 → 协议」查看已签版本。签署本身不需要 step-up（原理由「提交提现时已有 step-up」随提现免二次验证不再成立；本条照旧不要，按负责人 2026-11-14「用户已经登录了」的同一口径，BR-WDR-01）。
  - 记录存储：沿用 consent_records（只插入），type=labor_agreement，另存 text_sha256 与签约主体快照；撤回不适用（签署后不提供在线解除，解除走客服与法务）。
  - 保留期：与涉税记录同期（BR-WDR-21），用户注销后在去标识前保留。
- 决策人：法务（协议文本、签署方式、未成年人）；负责人（适用范围与重签机制，2026-09-30、2026-10-01 已定）
- 依赖平台能力：无（若法务要求第三方电子签名，新增供应商能力登记）
- 取代：
  - 规划/00 §3.2 D12 旧版：「方案 A：MVP 全部走企业支付宝，平台自建累计预扣」（未要求劳务协议）
  - 本条 2026-09-30 第一批版：「适用范围：所有提现（SELF 与 PROMO）都须先签署」列为默认处理待确认；「所得类型（SELF→SELF_REBATE、PROMO→SERVICE_FEE）…两者如何对应（例如 SELF_REBATE 是否也按劳务报酬计税）待税务师意见（06 Q-F6）与法务协议文本一并确认」（负责人 2026-09-30 补充：适用范围已定为全部用户、全部账户；凡佣金收入均按劳务报酬，见 BR-WDR-20）
  - docs/changes/20260930-拍板第一批.md §9 第 10 项：「劳务协议适用范围：自购返利是否也按劳务报酬；当前默认：两个账户都要求签署，自购返利的税目仍按 BR-WDR-20」
  - 编排裁定 D10-465 中劳务协议的部分与 D10-4202 ④：「劳务协议发布不动 `legal.*`，另去配置中心手填四项」（负责人 2026-12-22 改为后台远程下发；D10-465 中 SDK 清单与个人信息收集清单的部分不变）
- 来源：docs/changes/20260930-拍板第一批.md §3 D12；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；规划/00 §3.2 D12；规划/04 §3.2 consent_records；08 BR-ID-12（同意记录机制）；BR-WDR-20；docs/changes/20261001-拍板第二批.md FUND-05；docs/changes/20261001-拍板第二批.md §8 ADD-06；docs/changes/20261222-劳务协议后台远程下发.md

- 未签署或所签版本已要求重签：`POST /v1/withdrawals` → 10004 `data.consent_type=labor_agreement`（BR-WDR-03 ⑥a），客户端弹劳务协议签署页；签署成功后回到 Withdraw，保留已输入的金额，不自动重放，用户重新点【提交】（新的 Idempotency-Key，BR-WDR-07 细则「前置步骤的回流」；08 §13.11 的 10004 行、规划/10 AC-S2-21 ⑤ 与 AC-S2-55 ② 原写「以原键重放」，已于 2026-10-03 按本条统一，功能对照 G-12）。
- 签约主体快照：平台方取后台配置的运营主体名称与统一社会信用代码（签署时读取，写入记录，之后主体变更不改旧记录）；用户方取 user_id、realname 记录 ID 与脱敏姓名。签署时未实名 → 不允许签署（先走 BR-WDR-03 ④ 30304）。
- 未成年人（14–18 周岁，BR-ID-26）能否签署劳务协议、是否需监护人同意，由法务决定；决定前按本条同样要求签署，月额度仍按 BR-WDR-06。
- 所得性质：负责人口径为「所得按劳务报酬处理」，且凡佣金收入（自购、分享、直推、间推）都属推广所得（负责人 2026-09-30 补充）；所得类型、计税方法与税额计算只在 BR-WDR-20 维护，本条不复述。协议文本按「推广服务、劳务报酬」一种口径起草，不按账户或收益来源分版本。
- 例：用户首次提现，已实名、已绑卡，未签协议 → 提交返回 10004（labor_agreement）→ 签署 v1 → 重新提交通过。
- 例：后台发布 v2 并标记需重签 → 已签 v1 的用户下次提交返回 10004 → 签署 v2 后可提交；v2 发布前已创建的提现单不受影响。
- 同步落点（2026-09-30 拍板第一批）：规划/00 §3.2 D12 行补「个人用户首次提现前签劳务协议」；规划/01 J6 第 2 步、§4.2 页面清单增加劳务协议签署页（或 Withdraw 流程内步骤）、F-WDR 增加签署功能行；规划/04 §3.2 consent_records 的 type 增加 labor_agreement 与 text_sha256、签约主体快照，§6.1 签署接口，§7 10004 行来源条目；规划/05 APP-09、B2-05 补签署步骤；规划/06 增加劳务协议文本与签署方式（法务）行；规划/10 AC-S2-21 补签署步骤；08 10_ID BR-ID-12 同意类型增加 labor_agreement；08 12_TEXT 10004 客户端动作与签署页文案；08 14 §14.1 登记本条；08 README 规则索引增加本条。
- 同步落点（2026-09-30 负责人补充）：08 14 §14.1 BR-WDR-31 行「协议文本与适用范围待定」改为「适用范围已定（全部用户、全部账户），协议文本与签署方式待法务」；规划/06 劳务协议行注明协议按推广服务一种口径起草；docs/changes/20260930-拍板第一批.md §9 第 10 项已由负责人补充决定。
- **签署组件与签署凭证**（试行，2026-10-17，来源：优券汇第三轮复核；`docs/changes/20261017-优券汇第三轮复核借鉴.md` §2 第 3 条；实现细化，本条状态不变，编排可撤回）：
  - 勾选框默认未选中（与 BR-ID-04「协议勾选框默认不勾选」同一口径），须用户主动勾选；勾选前后都能点开协议全文（全文页与勾选框在同一流程内，不能只给标题或摘要）；未勾选时【同意并签署】不可用，不发请求。
  - 客户端的勾选状态只是界面状态，不是同意凭证：签署是否成功以服务端写入的签署记录（协议版本、文本摘要、签署时刻、用户，本条正文）为准。签署请求失败（网络、超时、非 2xx）时界面回到未签署，勾选可以保留，不得显示「已签署」；提现能否提交仍按 `GET /v1/withdrawals/rules` 与 10004 判，客户端不缓存「已签」状态来跳过这一步。
  - 每个需签署的协议版本各签一次：后台标记需重签的新版本发布后，客户端不得沿用旧版本的勾选，重新展示全文并要求再次勾选；签署请求带客户端展示的协议版本，与服务端当前有效版本不一致时不写记录、返回 10004（data.consent_type=labor_agreement），客户端重新拉取全文再签。
  - 例：用户勾选后点【同意并签署】，请求超时 → 界面仍是未签署、保留勾选；再点一次 → 成功 → 服务端有记录后才进入输入金额。
  - 例：v2 标记需重签 → 已签 v1 的用户进入提现 → rules 返回 block_code=10004 → 重新展示 v2 全文，勾选框为未选中；客户端若仍带 v1 提交签署 → 10004，不写记录。
  - 需同步修改的规划文档：规划/04 §6.1 签署接口请求体带协议版本（已同步，契约也已带版本）；规划/10 AC-S2-21 补「签署超时不得显示已签署」用例（还没补）。
- **后台发布与下发**（2026-12-22，`docs/changes/20261222-劳务协议后台远程下发.md`；远程下发由负责人决定，下列做法按代码任务 F1-08czf 的实现写，属代理补全的细节）：
  - 正文文件：发布时把标题与正文转成一份纯文本文件（UTF-8，不超过 1 MiB）存下来，公开提供，App 展示的、核对的、用户签署的都是这一份。文件只插入、不改不删，网址按内容的 sha256 命名，所以同一网址的内容永远不变，旧版本的文件也一直能取到。App 只显示文字；后台预览与存下来的文件用同一套转换。
  - 四项配置：版本号、正文网址、正文文件的 sha256、重签起始版本（`legal.labor_agreement.version`、`text_url`、`text_sha256`、`resign_from_version`），与协议记录、正文文件、配置修改历史、审计在同一事务写入，任一步失败全部不写。发布成功后 App 下一次读取就是新版本。
  - 谁要重签：重签起始版本等于发布时填的最低有效版本，签过的版本低于它就要重签。标记需重签等于把最低有效版本定为本次的新版本号；不标记时沿用更早的版本，签过那一版或更新版本的用户不用再签。首版的最低有效版本只能是 1，所有人都要签。最低有效版本不能低于上一版的。
  - 拒绝发布，什么都不写：① 配置里的版本号已不低于这次的新版本号（可能已有人按那一版签过，不覆盖），或别人刚发布了新版 → 20902；② 配置中心已把重签起始版本调高，而这次填的最低有效版本比它低（否则该重签的人会被免签）→ 20001；③ 正文没有文字、含图片，或生成的文件超过上限 → 20001；④ API 的公网地址没有配置 → 50001。
  - 每次发布都记法务确认人、说明与确认日期，权限与 BR-ID-12 的协议发布相同，不做二次验证（BR-ID-34）。
  - 签约主体名称与统一社会信用代码不随协议发布，仍在配置中心维护（上文「签约主体快照」）。
  - 其他协议不受影响：隐私政策、用户协议按 BR-ID-12；SDK 清单与个人信息收集清单不参与同意、发布不动配置（D10-465）。
  - 例：后台发布第 1 版 → App 立即读到，所有人提现前要签；发布第 2 版、不标需重签 → 签过第 1 版的不用再签，没签过的签第 2 版；发布第 3 版、标需重签 → 所有人都要签第 3 版。全程不去配置中心改这四项。
  - 例：配置里手填过版本号 1 → 第一次从后台发布返回 20902，手填的值不变；由运维核对有没有人签过、清理后再发布。

#### BR-WDR-32 细则 · 银行卡打款通道

- 状态：已确认（负责人已定方向：打款走企业支付宝与银行卡；负责人 2026-10-01 确认两种都建、银行卡通道开关默认关、开通前线下转账补录，依据 docs/changes/20261001-拍板第二批.md FUND-03；银行卡通道供应商与接入方式仍待负责人确定，变更记录 §6「银行卡打款通道」；原为待决策）
- 默认值（负责人 2026-10-01 确认，FUND-03）：`payout.channel_enabled.bank_card` 默认 off；off 期间银行卡收款的单只能人工审核后线下对公转账并走 W8；开通后按通道分别配置结果判定清单、限额、水位与对账，未验证前沿用 BR-WDR-28 的保守默认。`payout.channel_enabled.alipay` 默认 on（与现行口径一致）。
- 决策人：负责人（供应商与接入方式）；财务（限额与水位）
- 依赖平台能力：银行卡代付通道（供应商未定）：单笔 / 单日限额、户名校验、同一业务单号重提语义、明确失败码与查询状态、余额查询、按日对账单、沙箱；规划/09 CAP-X-14（验证任务 V-41，供应商选定后执行）
- 取代：
  - BR-WDR-27 旧版：「通道层抽象为 PayoutChannel 接口，MVP 只实现 AlipayChannel」
  - 规划/00 §3.2 D12 旧版：「MVP 全部走企业支付宝」
- 来源：docs/changes/20260930-拍板第一批.md §3 D12；规划/00 §3.2 D12；规划/04 §3.2 withdrawals.payout_channel；BR-WDR-13、14、18、22、23、28；docs/changes/20261001-拍板第二批.md FUND-03；docs/changes/20261001-拍板第二批.md §8 ADD-05

- 通道选择只看提现单快照（BR-WDR-02 ⑤），之后用户换绑不改变已创建单据的通道。
- 企业支付宝通道的水位 W 取企业支付宝余额（BR-WDR-18）；银行卡通道的水位取对应付款账户余额，按通道分别计算与告警，不相加。
- out_biz_no（BR-WDR-07）对两个通道都作为业务单号，长度与字符集取两个通道的交集，银行卡通道的约束随供应商验证确定。
- 线下对公转账（off 期间）：由有权限的账号录入并确认（BR-WDR-16，一人可完成，拍板第二批 §8 ADD-05），实付金额 = net_fen；R2 对账按银行流水核对流水号与金额（BR-WDR-23 规则按通道套用）。
- 例：用户绑定银行卡后申请 ¥100 → 进入人工审核（BR-WDR-30 ⑪ 不满足）→ 审核通过 → 批次执行时跳过，原因「银行卡通道未开通」→ 财务对公转账 ¥100、录入银行流水号并确认 → PAID_MANUAL。
- 同步落点（2026-09-30 拍板第一批）：规划/00 §3.2 D12 行改为「企业支付宝 + 银行卡」；规划/01 F-WDR-06、F-WDR-07 引用本条，F-WDR-10 去掉「通道仅支付宝」的隐含前提；规划/02 §5.3、§12.6、§12.7 payout 进程与通道适配器、§8.5 对账补银行流水；规划/04 §3.2 withdrawals.payout_channel 取值 {alipay, bank_card}，§10.2 增加 payout.channel_enabled.&lt;channel>；规划/05 B2-06、B2-07 补银行卡通道；规划/06 Q-B3 增加「银行卡打款通道供应商」行（负责人）；规划/09 5_X 新增银行卡代付通道 CAP 条目；08 12_TEXT BR-TEXT-06、08 与 README §1.2「已到账：支付宝确认成功」措辞补银行卡；08 14 §14.1 登记本条；08 README 规则索引增加本条。

#### BR-WDR-33 细则 · 微信零钱打款通道

- 状态：待验证（方向已由负责人 2026-10-04 确定：微-01 加微信零钱，契约与表结构现在留位，实现排在支付宝通道沙箱跑通之后，开关默认关；微-02 每笔由用户确认收款；微-03 超时未确认退回余额、不计次数；微-04 每笔核对姓名；微-05 超过微信额度在申请时拦下；微-06 人工审核通过后通知用户回来确认。微信侧能力未实测）
- 默认值：`payout.channel_enabled.wechat`=off；`withdraw.payout_methods` 不含 wechat；`withdraw.method_max_amount_fen.wechat`=20000 分；`payout.wechat.single_cap_fen`=20000 分；`payout.wechat.daily_cap_fen`=4000000 分（按微信文档的默认单日额度 5 万元 × 80%）；`payout.wechat.confirm_timeout_minutes`=1440；`payout.channel_paused.wechat`=false；`payout.wechat.cancel_wait_hours`=24；三份判定清单按正文 ⑦ 的保守默认。额度类数值以商户平台实际批复为准，上线前由超管填写（拍板第二批 §8 ADD-03）。
- 决策人：负责人（开通与模式）；财务（额度、水位、运营账户充值）
- 依赖平台能力：规划/09 5_X CAP-X-15（验证任务 V-42）：商家转账能否开通「佣金报酬」场景与实际额度；openid 归属与姓名核对；各单据状态与用户确认时限；撤销；超时后按商户单号查询的结果；错误码；运营账户余额取数；资金账单是否含商户单号；三端拉起确认页
- 取代：
  - BR-WDR-02 旧版：「收款方式有两种：支付宝、本人银行卡」
  - BR-WDR-32 旧版：「打款通道为企业支付宝（AlipayChannel）与银行卡（BankCardChannel）」（现另有微信零钱）
  - 规划/00 §3.1 D12 旧版：「打款通道：企业支付宝 + 本人银行卡」
  - 本条正文 2026-11-23 前写法：① 打开微信通道「一人 step-up、写审计」、⑧ 后台【撤销微信转账】「需 step-up 并写审计」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，这两项不在 sudo、strict 清单里，不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：docs/changes/20261004-微信零钱提现通道评估.md（负责人 2026-10-04「全部按推荐」）；微信支付商家转账官方文档（2026-10-04 读取，清单在该评估 §1，未实测）；BR-WDR-02、08、12、13、14、15、17、18、23、28、30、32；BR-ID-04

- 为什么要用户确认（以下是 规划/09 5_X §5.6 登记的官方文档写法，没有实测）：微信支付的商家转账默认要收款用户在微信里确认后才到账，过期未确认由微信关单并把资金退回商户。「用户授权一次、以后免确认」的模式在佣金报酬场景能否使用还没查清，查清并实测后另写变更，本条不预设。
- 子状态与查询：channel_state 只由 payout 进程按查询结果写。wait_user_confirm 期间的查询节奏沿用 BR-WDR-14 的时间点（T+1 分、+5 分、+30 分、+2 小时，之后每 2 小时），另加两个触发：用户取拉起参数后从微信返回时、到 confirm_deadline 时。
- 拉起参数：服务端在首次查到等用户确认时保存微信返回的拉起信息（加密存储，不进日志），取参数的接口原样返回商户号、微信 AppID 与该信息；不返回给后台页面。单据离开 wait_user_confirm 后该接口返回 20902（data.resource=withdrawal）。
- 确认截止时间取 24 小时，与负责人批准的口径一致（第 1 轮评审后由 23 小时改回）。到点先查询，仍是等用户确认才发撤销；文档称微信侧到期会自动关单且可能晚于 24 小时，我方撤销与微信关单可能同时发生，都以查询结果为准。
- 撤销与确认同时发生：撤销只表示已受理。撤销后查询为成功的，按成功处理（W5），不退回余额。
- 转人工审核的单：审核通过并执行后才进入等用户确认，通知里写明截止时间；用户没在截止前确认的，按超时处理，可重新申请。
- 换绑不影响已创建的单：通道与 openid 取提现单快照（BR-WDR-02 ⑤）。快照里的微信 AppID 与发起转账时用的 AppID 必须一致；双品牌下每个 App 的 AppID 不同，openid 不能跨 App 使用。
- 未成年人、负余额、冻结、劳务协议、税、提现次数：与其他收款方式相同，本条不另设规则。
- 银行卡条目里「两种方式共用同一个计数」「在两种方式之间切换」等写法，现在读作三种方式；`withdraw.payout_methods` 的合法取值集合已在 BR-WDR-02 细则改为含 wechat。
- 计时举例：T+10 分查到等用户确认 → 之后只按 (b)；T+24 小时到点查询仍是等用户确认 → 撤销；T+25 小时一次查询超时 → 仍记撤销中，不因 BR-WDR-14 的 T+24 小时转人工；T+48 小时仍未结束 → needs_manual。另一单从发起就一直查询超时或一直是处理中 → 按 (a)，T+24 小时转人工。
- 例：用户绑定微信后申请 ¥100，判为自动到账 → 系统审核并执行 → 查询为等用户确认 → App 提现详情显示【去微信确认收款】→ 用户确认 → 查询成功 → PAID_API。
- 例：用户申请 ¥100 转人工 → 次日审核通过并执行 → 推送通知 → 用户 24 小时内没有确认 → 系统撤销 → 查询为已撤销（已进入明确失败清单）→ FAILED，¥100 退回可用余额，不计当日与当月次数。
- 例：用户绑定微信后申请 ¥300 → 30303 reason=above_method_max，提示改用支付宝或银行卡。
- 同步落点（2026-10-04）：规划/00 §3.1 D12、§3 范围表；规划/01 F-WDR；规划/02 §4 模块表、§5.3、§12.6；规划/03 §3.5 SDK 表；规划/04 §3.2 payout_accounts 与 withdrawals、§6.1 接口、§10.2 配置；规划/05 CT-20、B2-14 与 F1-08、APP-09、HM-08；规划/06 Q-C28、Q-G17；规划/09 5_X CAP-X-15 与 README；规划/10 AC-S2-81；规划/12 §9；08 README 规则索引与状态计数、06_FUND BR-FUND-24、10_ID BR-ID-31、12_TEXT BR-TEXT-06 与 08、13 开关清单、15 §15.1。

### 7.3 本主题未决问题

1. 【已被取代：拍板第二批 §8 ADD-06 单一余额，每人每日 1 次、每月 10 次（此前 FUND-19 按账户分别计）】每人每日 1 次按 SELF+PROMO 两账户合计计数（BR-WDR-04 默认），这意味着同一天不能分别提两个账户；是否改为按账户分别计数，需财务确认。
2. （已由 BR-ID-27 规定，本条仅留指引）注销申请时存在 PENDING_REVIEW / APPROVED / PAYING 提现单 → 拒绝注销并返回 30412；因封禁被人工冻结的提现不适用 30412，由财务在冷静期内处理到终态。BR-ID-27 为默认假设，改动走 00 变更流程。
3. 【已由负责人确认 2026-10-01，拍板第二批 FUND-20：不能自撤，走客服】MVP 是否允许用户自行撤销“审核中”的提现（BR-WDR-10 默认不允许，经客服由财务驳回）。
4. 税务师书面意见（规划/06 Q-F6）到位前，推广服务所得（SERVICE_FEE，2026-09-30 起含自购返利）的税率表与预扣细节、涉税报送时限都无法定稿（BR-WDR-20、21）；INCIDENTAL 随 P1。
5. 【已由负责人确认 2026-10-01，拍板第二批 FUND-04：全部按劳务报酬合并计，两个账户都可提现，税率表到位前税额记 0、tax_ytd 照常累计】内测期推广收益是否代扣个税：默认 withdraw.account_enabled.PROMO=off，直到财务给出税目与税率表，或负责人书面接受 method=none 的风险（BR-WDR-20）。2026-09-30 负责人补充「有佣金都属于推广」后，SELF 与 PROMO 同为 SERVICE_FEE：税率表给出前 SELF 是否也须同样关闭（候选 A：两个账户同一门槛，均关闭；候选 B：维持现行，SELF 开、PROMO 关，SELF 期间按 method=none 不扣税，税率表生效后累计预扣在同年度下次提现补扣），待负责人确认；确认前按 B（现行默认）。
6. 支付宝通道 8 项能力（BR-WDR-22）尚未实测，尤其是同一 out_biz_no 重提的语义与明确失败码清单；验证结果决定 BR-WDR-14/15/17/28 能否放宽人工处置。
7. 如果验证结果是支付宝不校验收款人姓名：是在绑定环节加支付宝侧实名核验，还是调低首次提现上限（负责人，BR-WDR-02）。2026-10-03 补（功能对照 G-38；按功能对照 Q-13 默认 A：先比较付费核验服务再定）：绑定时核验手段的候选、单次成本、限额与错误码登记在 规划/09 5_X CAP-X-06 未知项与步骤 4，状态未验证；本条两种做法都还没有启用，提现限额与本条正文不变，比较结果出来后仍由负责人选。
8. 【已被取代：拍板第二批 §8 ADD-05 资金操作一人可完成，取消人员互斥与批次第二人批准（BR-WDR-11）】第二人批准人可以是审核人、W8 确认人可以是审核人，这是为了让两人团队能运转；团队 ≥3 人后是否要求更多不同的人（财务，BR-WDR-11）。
9. 【已由负责人确认 2026-10-03，资金规则对齐决-08 选 A：新增 W11（APPROVED 且 hold_reason=payer_side_after_transfer → PAID_API，凭通道成功证据，step-up），W3、W8 须先查询】支付宝账单显示成功、而内部是经 W9 退回的 APPROVED 单（付款方侧码误判）时，没有对应的状态迁移路径（APPROVED → PAID_API）。目前只生成差错单并冻结会员；付款方侧码清单验证前不会出现这种情况，验证后需补定义（BR-WDR-23）。
10. PRD v2.1 §14.4“奖励类首单确认收货后才可提现”随活动奖励放到 P1，P1 设计时需重新定义。
11. 受 §14.3 跨主题分歧影响、已按「建议」列默认处理的条目：C-03（BR-WDR-03、08，负责人）、C-08（BR-WDR-05、08、10，财务）、C-09（BR-WDR-03、05，财务）、C-15（BR-WDR-06，法务；满周岁口径默认取 BR-ID-26 的生日次日 00:00）。裁决结果与默认不同时，按条目中的「按 C-xx 默认处理」标注逐处回改。2026-09-30 已结：C-01（BR-WDR-04）、C-28（BR-WDR-03、05）按默认由负责人确认（变更记录 §2）；C-02（BR-WDR-25）由负责人作出修改决定（变更记录 §3），用词落在 BR-TEXT-01、06。 2026-10-01 已结：C-08、C-09 由负责人决定（拍板第二批 FUND-12），与默认一致；C-03 码号由代理自定（00 §9）；只剩 C-15 待法务。
12. BR-WDR-29 的 ⑤⑥ 阈值为新定默认值，内测一个月后由财务按命中率与实际驳回率复核。2026-09-30 负责人补充后，④⑤⑥ 标签只用于审核提示，自动到账改由 BR-WDR-30 ⑧ 订单佣金预警按独立阈值判定；⑧ 取默认值（100% / 100% / 100% / 0%）时三项实际都不会命中，开启自动到账前是否收紧由负责人、财务确认。（2026-10-01 拍板第二批 FUND-08 确认按现默认；开启自动到账前是否收紧仍由负责人、财务定。）
13. 【已由负责人确认 2026-10-01，拍板第二批 FUND-02、FUND-08：按下列默认，总开关默认关、内测稳定后再开】自动到账规则组（BR-WDR-30）按花卷云「自动到账设置」字段改写后（负责人 2026-09-30 补充），各项默认值（取值依据见私有材料）待负责人确认：开关关、金额上限 ¥300、开启时段 09:00:00–22:59:59、时段限制关、首提限制关、冻结与当日提现不自动到账、次数 1 / 2 / 1 / 1、订单佣金预警 100% / 100% / 100% / 0%；本系统附加项待确认：全平台每日 ¥2,000、阻断标签集合、未满 18 周岁不自动、单笔上限 &lt; 第二人审批阈值；以及自动路径的职责分离替代控制（变更记录 §6、§10）。注意按这组默认值，首次提现与夜间提现都可自动到账（前版默认均转人工）。
14. 银行卡打款通道的供应商与接入方式（BR-WDR-32，负责人，变更记录 §6）；确定前银行卡收款的单只能线下对公转账后走 W8。银行卡绑定的三要素核验依赖实名核验供应商能力（BR-WDR-02、规划/09 CAP-X-08）。（2026-10-01 拍板第二批 FUND-03：两种都建、通道开关默认关、先线下转账补录，已确认；供应商仍待定。）
15. 劳务协议（BR-WDR-31，法务，变更记录 §6）：协议文本、是否需第三方电子签名、未成年人能否签署。适用范围与所得对应已由负责人 2026-09-30 补充确定（全部用户、全部账户；凡佣金收入按劳务报酬，BR-WDR-20），不再待定。（2026-10-01 拍板第二批 FUND-05：所有人首次提现前签、改版标记需重签，已确认；协议文本与签署方式仍待法务。）
16. 未签劳务协议复用 10004 + consent_type=labor_agreement，而非新分配 303xx 码（BR-WDR-03 ⑥a），码号分配代理自定（00 §9，C-03）。
17. 【已由负责人确认 2026-10-01，拍板第二批 FUND-08：均按默认理解】花卷云「自动到账设置」中含义未写明、按默认理解实现的项（BR-WDR-30，负责人确认）：③「开启时段」与「时段限制」开关的关系（默认候选 A：限制关则不限时段）；⑤「冻结金额」在本系统的对应口径（默认：生效冻结记录或风控冻结，或另有未完结提现单占用冻结额）；⑥「当日提现」的含义（默认：申请当日有收益入账；候选：当日第 2 笔起、申请当日一律不自动）；⑦ 次数填 0 的含义（默认不限）；⑧ 预警占比阈值填 0 的含义（默认不启用）。
18. 本文件默认值与花卷云「提现基础设置」对照资料里的取值不同、本次未改的项（负责人确认是否改；对照资料的取值见私有材料）：收款方式（本文件按 D12 支付宝 + 银行卡，BR-WDR-02）；单笔最低金额（本文件 ¥1，BR-WDR-04）；同一会员每天 / 每月最多申请次数（本文件 1 / 10，BR-WDR-04）；支付宝转账场景（本文件按「佣金报酬」申请，BR-WDR-22 ①）。已补为可配项：同一收款账号每天最多申请次数（withdraw.payee_daily_count，默认 2）、会员等级限制（默认不限）、收款方式开关（withdraw.payout_methods）。（2026-10-01：收款方式按 D12 两种都建，FUND-03 确认；每日、每月次数按 §8 ADD-06 为每人 1 / 10；数值为占位值、上线前超管在后台填写（ADD-03）；其余两项：单笔最低金额同为占位值、上线前超管在后台填写（BR-WDR-04，ADD-03，负责人 2026-10-01 确认）；支付宝转账场景按 BR-WDR-22 ① 默认按「佣金报酬」申请，随实测结果定。）
19. 与花卷云「会员提现管理」的有意差异（BR-WDR-08、BR-WDR-12，负责人确认；其中【批量自动打款】只执行已审核单一项已确认：2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.95，见 BR-WDR-12 细则）：已发出转账后的打款失败不回到待审核，而是 FAILED 并退回余额（结果未知只查不重提）；【批量自动打款】只执行已审核（APPROVED）的单，待审单须先审核（可由同一人完成，拍板第二批 §8 ADD-05）。
20. 收款账号付费核验的额度（BR-WDR-02 细则「核验次数上限」，2026-10-03 功能对照 G-13）：每日上限 3 次按功能对照 Q-12 默认写，负责人 2026-10-06 确认；不一致、超时或报错的核验是否退还额度，待 CAP-X-08 实测计费口径后由财务定，默认不退还。
21. 微信零钱通道（BR-WDR-33，2026-10-04）：商户号、佣金报酬场景与实际额度待负责人申请后填写；「用户授权免确认」模式能否用于佣金报酬场景未查清，查清前只做用户确认收款；失败、已撤销两种终态与各错误码要实测留样后才进入判定清单；运营账户余额能否自动取数待验证（规划/09 CAP-X-15）。

---

## 附：历次变更说明

以下 53 段原先写在本文件开头，2026-12-23 原样移到这里：文字和先后顺序没有改，效力与原先相同。其中有的只记录哪次改了哪里，有的仍在说明正文怎么读（某个叫法怎么理解、哪处正文暂未修改、哪项还待确认），还没有逐段分开；核对某一条有疑问时，先在这里按条目编号查。本附录不再追加：变更经过写进 `docs/changes/` 的变更记录或提交说明，仍然有效的保留、裁定与临时口径写进它管的那一条正文（00 §8）。

2026-10-01 晚负责人补充决定（docs/changes/20261001-拍板第二批.md §8，优先于本主题此前写法）：ADD-06 用户只有一个余额（BR-FUND-13），提现不再区分 SELF / PROMO 账户：删除请求参数 account_type 与开关 `withdraw.account_enabled.<account_type>`，每人每日 1 次、每月 10 次，余额为负即禁提、未打款单自动驳回抵扣，14–18 周岁用户全部提现合计受每月 ¥200 上限；ADD-05 审核、执行打款、线下补录、24 小时未知处置、配置修改都可由超管或被勾选对应权限的账号一人完成，须 step-up、写审计，取消「执行人 ≠ 审核人」「录入人 ≠ 确认人」、W10 双人与批次第二人审批（BR-WDR-11）；ADD-03 提现限额等数值开发期用占位值、上线前超管在后台填写。本主题中 super、finance 等后台角色名按 ADD-04 读作「超管，或被勾选该操作权限点的后台账号」（权限点清单见 规划/04 §11）。

2026-10-01 用语同步（docs/adr/0001-技术栈基线.md §3，规划/11 §9.1；00 §8 第 ① 类）：BR-WDR-05、BR-WDR-10、BR-WDR-12、BR-WDR-26、BR-WDR-30 及 BR-WDR-30 细则里事件、通知与打款任务的投递写法改为「与业务写入同一事务入队、提交后发出」，保留同事务与提交后才触发的保证。规则含义、取值与状态均不变。

2026-10-01 晚按 ADR-0001 §4.2 第 19、20 项加实现注记（00 §8 第 ① 类）：BR-WDR-12 的 jobId 注明实现用队列的去重键；BR-WDR-13 影响面注明 payout 进程不连 Redis、开关直读 PG 配置表。规则的保证、取值与状态均不变。

2026-10-03 功能对照补缺第 2 批（docs/changes/20261003-功能对照补缺.md「第 2 批」；「功能对照 G-xx / Q-xx」是该批缺口清单与待确认题的编号，与 规划/10 §6.1 的 G-xx、规划/06 的 Q-xx 不是同一套）：逐条改动在各条细则里注「2026-10-03，功能对照 G-xx」；本批不新增、不作废 BR-WDR 条目，各条状态不变。同日按评审修改 BR-WDR-02 细则（核验额度预占、支付宝登录号的规范化）与 BR-WDR-07 细则「前置步骤的回流」（变更记录 §2.8 第 2、4、7 条）；第 2 轮评审后补核验记录的在途租约、复核终点、核验结果与保存分开，以及提现结果未知时不换幂等键（变更记录 §2.8 第 2 轮第 3、4、5、6 条）；第 3 轮评审后 BR-WDR-07 正文的幂等与 ⑧ 加作废（20903）、细则「前置步骤的回流」加【放弃上一笔提现】并取消 24 小时过期（变更记录 §2.8 第 3 轮第 1、2 条）；BR-WDR-02 细则补同一指纹的检查与预占在用户级临界区内、所有保存路径在同一把用户级锁内（变更记录 §2.8 第 3 轮第 5、6 条）；收尾核对后 BR-WDR-02 正文 ⑦ 与细则「核验次数上限」改为核验记录绑定发起它的幂等键：临界区里先重查该键的结果、再复用绑定该键的核验记录，同一个键不再新建核验或收费，核验结果与该键的业务结果同一事务提交（变更记录 §2.8 收尾核对 B1）。

2026-10-03 功能对照补缺第 3 批（同一变更记录的「第 3 批」）：BR-WDR-03 加 ⓪a，把全局判定顺序里的最低支持版本拦截（10405，BR-ID-01 ④a）写到提现的校验顺序里，`GET /v1/withdrawals/rules` 跳过这一步；提现规则、金额与状态都不变。

2026-10-03 功能对照补缺第 4 批（docs/changes/20261003-功能对照补缺.md「第 4 批」）：§7.3 第 7 条加指针——绑定时姓名核验的候选与成本登记在 规划/09 CAP-X-06（功能对照 G-38，按功能对照 Q-13 默认 A）；本批不改任何 BR-WDR 条目与提现限额。

2026-10-03 资金规则对齐（docs/changes/20261003-资金规则对齐.md，负责人批准）：BR-WDR-08 新增 W11（付款方侧失败而通道已成功时凭证据核销原单，决-08 A），W3、W8 前须先查询（BR-WDR-17）；BR-WDR-11、12 写明批次「已完成」与换批次；BR-WDR-05 (a) 补负余额处理的两个触发点；BR-WDR-30 补开启自动出款的前置检查（决-09 A）；BR-WDR-23 ③ 指向 W11。条目状态不变；旧写法登记在各条细则「取代」。

2026-10-03 功能对照补缺第 5 批（同一变更记录的「第 5 批」，功能对照 G-66～G-96）：BR-WDR-01 细则补「资金与实名页面不接受外部预填」（G-69），BR-WDR-04 细则补「提现页的金额输入与提交后去向」（G-72），BR-WDR-25 细则补「交易流水号」（G-70）；三条状态不变，没有新增或作废条目，没有改金额、次数、校验顺序与状态迁移。资金规则对齐（docs/changes/20261003-资金规则对齐.md）改动的条目本批没有碰。同日并入资金规则写回后按第 1 轮评审修改（变更记录 5.9）：BR-WDR-04 细则加「估算响应的归属」与「输入一变化旧估算立即失效」两项，并写明申请成功后以提现单固化的手续费、税额和净额为准；按公开表述的裁定，BR-WDR-02、BR-WDR-04、BR-WDR-30 的正文与细则及 7.3 第 12、13、18 条删去现有 App 的配置取值与「取自现行配置」的来源说法，只留本项目的默认值与负责人确认（取值依据见私有材料）。取值、状态与条目都不变。

2026-10-04 后台设计稿拍板（docs/changes/20261004-后台设计稿拍板.md，负责人 2026-10-04 确认）：BR-WDR-10 的提现撤销不再经客服工单，改为客服经企业微信接入后在提现审核页以 USER_REQUEST 驳回（§2）。手动打款录入、修改自动到账设置、解除队列暂停的二次验证档位见 BR-ID-34（§3）。支付宝余额不足与防重复打款的现有规定已在该变更记录 §8 整理，本主题规则不变。各条状态不变，没有新增条目与错误码。

2026-10-04 提现增加微信零钱（docs/changes/20261004-微信零钱提现通道评估.md，负责人 2026-10-04 在对话中选「全部按推荐」，微-01～微-06）：新增 BR-WDR-33（待验证）。微信通道与其他通道不同的地方只在 BR-WDR-33 维护；BR-WDR-02、03、04、08、09、14、16、28、30、32 各加一句指向，或把收款方式、通道的取值补上 wechat，这些条目的状态不变。通道开关 `payout.channel_enabled.wechat` 默认 off，`withdraw.payout_methods` 默认不含 wechat；两者打开之前，支付宝、银行卡的规则、取值与状态迁移都不变。7 个提现状态、分录时点、提现次数、税与劳务协议不变；校验顺序只在 ⑨ 内加一个原因 above_method_max。微信侧能力都还没有实测（规划/09 CAP-X-15）。

2026-10-06 写入 规划/12 §9 已确认的保守默认（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §6.3）：BR-WDR-01 细则补「旧手机号被二次放号时的提现加验」（12 A-11）：高风险旧账号提现前加验原实名或既有的可信身份，首版不接入付费的号码检测；判定条件、校验位置与返回码未定，补齐前不启用。状态不变。

2026-10-06 按 Codex 对抗评审修改（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §10）：BR-WDR-01 细则「旧手机号被二次放号时的提现加验」里第三方身份的加验不再写「做法同 BR-ID-08」，改为单独的加验流程（已绑手机的账号也可用），流程与适用条件由契约线随本项启用时定义（后来已由契约定义，CT-26c）；BR-WDR-05 细则补「冻结时的【提现】按钮」（规划/06 已定的做法）。状态不变。

2026-10-06 补齐旧号提现加验（docs/changes/20261006-旧号提现加验细则.md，规划/11 §7.1 交 Jev 判断，经 Codex 对抗评审两轮；规划/12 §9 A-11）：BR-WDR-01 细则「旧手机号被二次放号时的提现加验」补判定、并号、已加验设备、校验位置（BR-WDR-03 新增 ③b）、加验依据、人工清除、客户端、删除与启用；BR-WDR-07 回流加该码。开关在客户端支持前保持关闭。状态不变。

2026-10-06 剩余旧标注处理（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §14；00 §8 第 ① 类同步，原需负责人确认的默认按 规划/11 §7.1 交 Jev 判断）：BR-WDR-12【批量自动打款】只执行已审核单、BR-WDR-16【批量手动打款】流程按默认确认；BR-WDR-04 的 payee_daily_count 默认值与 7.3 第 18 条的数值改注为占位值、上线前超管填写（ADD-03，负责人 2026-10-01）；C-03 码号改注代理自定（00 §9）。状态不变，没有新增条目与错误码。

2026-10-06 规划/12 §9 同步类不一致清理（`docs/changes/20261006-流程图不一致同步.md`，00 §8 第 ① 类；原需负责人选择的几处按 规划/11 §7.1 交 Jev）：本文件按 12 §9 的同步项修正引用与细则，条目状态不变；交 Jev 选择、待财务确认与撤回的内容见该记录 §2、§3、§6；逐条见该变更记录。

2026-10-17 优券汇第三轮复核借鉴（`docs/changes/20261017-优券汇第三轮复核借鉴.md`，00 §8 第 ① 类，按 D19 只借鉴做法；试行细则，实现期发现不合适由编排撤回）：BR-WDR-08 细则补「客户端的状态显示只按服务端下发」（「已到账」只对应 PAID_API / PAID_MANUAL，中间态不得按本地字典显示成已到账）；BR-WDR-31 细则补「签署组件与签署凭证」（勾选框默认未选中、全文可打开，签署成功以服务端记录为准，每个版本各签一次）。两条状态不变，不新增、不作废条目；文案仍只在 BR-TEXT-06、BR-TEXT-08 与 BR-WDR-25 维护。

2026-10-18 提现凭证键同步（`docs/changes/20261018-提现凭证键同步.md`，资金线 2026-10-18 起草 specs/ledger-templates.csv（B2-01l）时报来；00 §8 第 ① 类）：BR-WDR-09 细则的 uniq_key 由分录级（`wd:{withdrawal_id}:{FREEZE|RETURN|PAID|FEE|TAX}`）改为凭证级（`wd:{withdrawal_id}:FREEZE` / `:RETURN` / `:PAID`），成功凭证一张一键，WITHDRAW_PAID、WITHDRAW_FEE、TAX_WITHHOLD 在凭证内以 ledger_type 与分录序号区分，以本条正文「写一张凭证」与 BR-FUND-16 为准。记账时点、ledger_type、借贷科目、金额与不变量都不变；条目状态不变。

2026-10-22 CT-26c、CT-26e 码号与路由登记（第 ① 类，依据 identity 线形状稿，CT-26c 待 funds 评审；码号与路由是契约线建议、代理补全的默认）：BR-WDR-03 ③b 与 BR-WDR-01 细则「位置与返回码」的待加验码定为 10010（data.method 等见 13 §13.11），核对不符为 20005；加验页路由 `Reverify`；同日按 couli #174 评审：申请注销的待加验在二次验证之后，连续失败每次实际比对都计一次（编排裁定 D10-149，取代 D10-148 ①；并发与归零见 D10-161），「不接受外部预填」的路由列表补 Reverify。状态不变。

2026-10-23 couli #178 r2 评审修改（编排裁定 D10-185 ⑥，补写 D10-181 ②③）：BR-WDR-02 细则补「实名更正后的失效与重绑」不计次（代理补全的默认，区分字段由契约线补；2026-10-24 已补为 `limit_exempt_reason`）；BR-WDR-20 细则补「实名更正后的累计」指针（规划/05 B2-08）。状态不变。

2026-10-23 couli #178 r3 收尾（编排裁定 D10-192）：BR-WDR-07 正文 ④ 锁内复核加 BR-WDR-03 ⑤⑥（快照在锁内重取）；BR-WDR-20 细则「实名更正后的累计」补事件的入队叫法与「建单不得依赖该事件已被消费」。状态不变。

2026-10-23 提交接口先过平台阶段（`docs/changes/20261023-d10-writeback.md` §1，编排裁定 D10-166，2026-10-22；00 §8 第 ① 类，BR-WDR-03 决策人为代理可自定）：BR-WDR-03 正文 ① 后加一句指针，细则新增「提交接口先过平台阶段」——`POST /v1/withdrawals` 先按 BR-ID-01 的平台阶段判定（含 30304、10003），再进入本条 ① 起的校验，与 `PUT /v1/me/payout-account` 一致；关闭态由 rules 接口前置展示。rules 接口的顺序、错误码、金额与次数规则都不变，状态不变。

2026-10-23 提现副文案措辞修正（编排裁定 D10-228 ③，内容线 CT-16m 核对时报来；00 §8 第 ① 类：错引用、措辞同步与代理补全的默认，不改已有分支的条件；新增的一行使审核中且已判自动到账的单从兜底的「处理中」改为显示 BR-TEXT-07 已定的「预计几分钟内到账」，与 OPS-17 一致，不新增承诺）：BR-WDR-25 细则分支表加「sub_text_branch」对照列（契约 withdrawal_sub_text_branch，不改枚举）；补漏列的「非微信零钱、PENDING_REVIEW 且已判定自动到账 → auto_expected_soon」一行；REJECTED、FAILED 行的「¥{amount}」改为「{amount}」（BR-TEXT-10 格式化已带「¥」），「{原因文案}」「{失败原因}」改为 `{reason}` 并写明取自哪个字典；「支付宝…（通道名按该单的收款通道）」改为 `{payout_channel_name}` 写法；FAILED（W10）拆为有冻结 / 无冻结两行（同一分支值 failed_manual、两个文案键），无冻结一句是代理补全的默认；全文「预计几分钟到账」统一为 BR-TEXT-07 的「预计几分钟内到账」；BR-WDR-15 细则「到账有延迟」改为指向 BR-WDR-25 分支表的 paying_delayed 一行，不另写句子；BR-WDR-28 正文「映射表查不到时显示“支付宝处理失败”」改为指向 BR-TEXT-08 的兜底文案（两处原是两种写法，措辞只在 BR-TEXT-08 维护）。各条状态不变，不新增、不作废条目。

2026-10-23 驳回原因文案只说原因（编排裁定 D10-228 后续；00 §8 第 ① 类：措辞同步，不改分录、分支条件与对用户的承诺）：BR-WDR-25 细则 `{reason}` 一条补「原因文案只说原因、不说退回」（BR-TEXT-08 USER_REQUEST 一句已按此改）。各条状态不变。

2026-10-23 提交顺序、负余额驳回副文案与多通道水位（编排裁定 D10-233 ①②、D10-223 后续；00 §8 第 ① 类：编排裁定回写与代理补全的默认，不改金额、分录、次数、错误码与状态迁移）：BR-WDR-03 正文 ① 的指针与细则「提交接口先过平台阶段」改为「提交接口的检查顺序」——`POST /v1/withdrawals` 在 ⓪a 之后先判 ① 30306（随幂等键保存），再判 ② 10003、③ 10006，BR-ID-01 其余平台阶段在其后（编排裁定 D10-217、D10-233 ①，推翻 D10-166「平台阶段（含 10003）先于 ①」那半句；30304 先于 ③a、③b 不变）；BR-WDR-25 分支表加「REJECTED 且驳回原因为 NEGATIVE_BALANCE」一行（sub_text_branch=rejected_offset，枚举值由契约 CT-20b 加；副文案是代理补全的默认），REJECTED 通用行注明 NEGATIVE_BALANCE 不走该行；BR-WDR-05 细则「例（未打款单）」补副文案指针；BR-WDR-18 细则补「多通道的 W」（银行卡、微信零钱通道开放前补口径，不定取值）。各条状态不变。

2026-10-23 W 的取数时刻不得在未来（编排裁定 D10-241，2026-10-23；00 §8 第 ① 类：编排撤回自己加的库约束后改由应用层校验，容差为代理补全的默认，不改 W 的用法与三项检查）：BR-WDR-18 细则新增「W 的取数时刻」——水位录入接口按注入时钟拒绝未来的取数时刻，容差 5 分钟；不在库上加 CHECK。状态不变。

2026-10-23 本批（1023c）回写（编排裁定 D10-248，2026-10-23；00 §8 第 ① 类码号登记，代理补全的默认）：BR-WDR-18 细则「W 的取数时刻」的拒绝码定为 20001、data.fields=[measured_at]。状态不变。

2026-10-24 多通道的 W 按通道分别算（编排裁定 D10-285；00 §8 第 ① 类，编排裁定回写，不改数值与公式）：BR-WDR-18 细则「多通道的 W」由「本条现不定取值」改为三项检查按通道分别算、各取该通道最新 W、某通道没有 W 或 W 过期按本条的 W 过期处理（fail-closed）；同句把「W 只指企业支付宝可用余额」改为「目前只开企业支付宝通道」的限定写法。状态不变。

2026-10-24 多通道的 P 与混通道批次（编排裁定 D10-288 Q2 / Q3、D10-290，Jev 判断；00 §8 第 ① 类，本条仍是默认假设，编排裁定回写，不改数值与公式）：BR-WDR-18 细则「多通道的 W」补两句——P 也按通道拆；混通道批次某通道 W 过期只拦该通道的单，其他通道照常；正文「整批拒绝」前补指针，说明多通道按通道分组判断；同日按 D10-290（Jev 判断）补：混通道批次某通道不满足 ① 或 ③ 同样只拦该通道。状态不变。

2026-11-01 改号清标时撤销 Apple 授权（编排裁定 D10-513 ④，2026-11-01，CT-26j 草稿评审时定；00 §8 第 ① 类，编排裁定回写）：BR-WDR-01 细则「清除标记只走人工」加一句——解绑的第三方身份含 Apple 身份时照 BR-ID-28 撤销授权，外部调用不进事务（改号事务内删绑定并写撤销作业，提交后调用，失败只重试告警、不回滚改号）。状态不变。

2026-11-01 涉税导出下载链接时效（编排裁定 D10-546，admin CT-24zi 契约草稿；00 §8 第 ① 类代理默认调整，不涉资金与报送义务）：BR-WDR-21 原写「签名 URL 24 小时过期」，与后台导出框架（文件保留 24 小时、每次下载重新签发 5 分钟链接）不一致；改为沿用框架口径，长期有效的下载链接不再发放，更利于含证件号的文件保密。

2026-11-02 代理补全的默认（编排 D10-567、D10-571；00 §8 第 ① 类，后者按 规划/11 §7.1 经 Jev 判定）：BR-WDR-01 细则「判定」补「无最近活动或上次设备记录时只写入、不打标」；BR-WDR-03 ③a 的设备哈希取发起本次请求的设备（直接拒绝取窄），BR-WDR-29 ⑨ 的「该会员的设备」取其会话关联过的所有设备、含已吊销（只转人工取宽）。

2026-11-02 代理补全的默认（编排 D10-580 ⑤；00 §8 第 ① 类，按 规划/11 §7.1 经 Jev 判定）：BR-WDR-01 细则「判定」补「开关改为 0 只停止新打标记，已打的标记照旧生效」，原文只写了「0 表示关闭本项」，没说已有标记怎么办。

2026-11-03 代理补全的默认（编排 D10-584；00 §8 第 ① 类，按 规划/11 §7.1 经 Jev 判定）：BR-WDR-01 细则「清除标记」补「改号清标同一事务把最近活动时刻置为清除时刻、上次登录设备不动」，原文没写清除时判定用的两项怎么处理，不写的话原主人换设备第一次登录可能马上被再次打标。

2026-11-03 代理补全的默认（编排 D10-585；00 §8 第 ① 类，沿用 D10-571 已经 Jev 判定的口径）：BR-WDR-01 细则「清除标记」补「用户的设备」= 该用户会话关联过的设备（含已吊销的会话）。devices.user_id 生产不写（设备按安装共享），按这一列判断会让后台登记已加验设备永远失败。

2026-11-04 例子改为走得到的情形（编排 D10-609，B2-09n 旧 #2337 合并后回写；00 §8 第 ① 类：例子与实现对齐，规则不变）：BR-WDR-12 细则的「换批次」例（E-28）原以「执行时水位不足 → 留在 APPROVED」开头，但水位不足是整批拒绝、什么都不写，单据挂不上那个批次，例中的「已移出」走不到；改为逐单检查 ② 受阻、留在 APPROVED 并挂在原批次上的单，金额、单据状态与转账次数不变。整批拒绝仍什么都不写（自动、人工批次一样）。

2026-11-05 W10 判成功的额外防护（编排 D10-628，CT-24zs 评审提出；00 §8 第 ① 类：比原规则更严的实现补充）：BR-WDR-15 细则加一条——最近查询明确失败且对账无成功行时拒绝判成功（resolve_query_failed），并写明首版判失败一律拒绝的范围与后续任务。规则状态不变。

2026-11-06 W10 判成功的凭证交叉核对（编排 D10-702 ②、D10-703；00 §8 第 ① 类：比原规则更严的实现补充）：BR-WDR-15 细则加一条——人填的通道单号属于另一张提现单、与本单已有成功证据不符、或本单成功账单行金额与实发不符时拒绝判成功（resolve_order_id_other_order / resolve_order_id_mismatch / resolve_amount_mismatch）；到账时间只告警不拒绝。规则状态不变。

2026-11-09 并号 10010 的客户端例外（编排裁定 D10-1109，更正 D10-1103 的重试说法；docs/changes/20261109-裁定回写批次.md §3；00 §8 第 ① 类指针同步）：BR-WDR-01 细则「客户端」清单补一个例外，指向 BR-ID-06 细则「待加验账号」。拦截规则与返回码不变，状态不变。

2026-11-09 打款告警不计 W11（编排裁定 D10-1170；docs/changes/20261109-裁定回写第三批.md §4；00 §8 第 ① 类：默认假设条目的澄清，只影响告警统计，不改金额、状态迁移与分录）：BR-WDR-24 正文的比例告警补 W11，细则写明连续 W6 的序列也不含 W11。状态不变。

2026-11-14 提现免二次验证（`docs/changes/20261114-提现免二次验证.md`，00 §8 第 ② 类：用户授权边界；负责人 2026-11-14 在编排会话里当面决定「用户提现 不需要二次验证了 因为用户已经登录了」，编排裁定 D10-1665，按 00 §8 直接回写）：BR-WDR-01 正文改为提现申请不要 step_up_token，收款账号变更照旧要，本条范围内 action 只剩 payout_account_change；细则状态行注明这一项已确认，校验失败的返回、何时消费 token 与例子同步改；BR-WDR-03 ② 取消（编号保留不复用），rules 接口跳过项与细则「提交接口的检查顺序」同步；BR-WDR-07 细则「前置步骤的回流」去掉提现的 10003 与 step_up_token 复用，例子同步；BR-WDR-31 细则签署入口去掉二次验证一步。提现仍只能由原生 App 发起，access_token、请求签名、Idempotency-Key 照旧必须；风控加验（BR-WDR-01 细则「旧手机号被二次放号时的提现加验」、BR-WDR-03 ③b）与后台审核、打款的二次验证（BR-ID-34）不变。条目状态不变（BR-WDR-01 仍为默认假设，索引注明这一项已确认），计数不变。

2026-11-20 账务自检自动更正与同日裁定（`docs/changes/20261120-账务自检自动更正与差错单分类.md`）：① BR-WDR-05 细则「解除 manual、recon_diff、ledger_mismatch」写明档位为动态码档（00 §8 第 ② 类：负责人 2026-11-20 对账本复审题 3 回「B」，编排裁定 D10-2219；原文只写 step-up、没写档位），并注明余额缓存被系统自动更正成功的情形不新增冻结。② BR-WDR-12 细则补一句「执行结果」列的口径（编排裁定 D10-2214，00 §8 第 ① 类澄清）：记的是本次执行的回执，不随后续到账改写。各条状态不变。

2026-11-21 对外差错单取方案 B（`docs/changes/20261121-对外差错单方案B.md`；00 §8 第 ② 类：负责人 2026-11-21 对编排给的建议回「都按你的建议」，编排裁定 D10-2317 ②）：BR-WDR-23 ③ 与末句——通道对账差错单只在确有多付时由系统预填 PAYOUT_RECOVERY 待批追回单、财务核对账单后批准（流程在 BR-FUND-24 ⑨），不再由人发起关联它的调账；细则新增「确有多付」（哪些情形、预填金额怎么取），例改写。BR-WDR-15 细则「7 天内 R2 发现迟到成功」与 BR-WDR-05 细则「解除 manual、recon_diff、ledger_mismatch」各补一句指针。同日细则新增「内部记已付、通道没付或少付」（负责人 2026-11-21：属系统异常，登记差错单并告警给工程，不出财务处理入口；同日 Jev 判定的系统预填调增单被负责人否决）。不改金额计算公式、分录模板与冻结规则，各条状态不变。

2026-11-22 打款中出现第二笔成功流水（`docs/changes/20261122-打款中第二笔成功流水.md`；00 §8 第 ② 类：负责人 2026-11-22 对话回「甲」并写明衔接）：BR-WDR-23 正文新增 ②′——内部 PAYING 时同一提现单出现第二条成功行，当场登记差错单、告警、冻结该会员提现并置 needs_manual=true，登记时不预填追回单，W10 定下终态的同一事务内再按「确有多付」预填；细则「确有多付」②、预填用户一句、「不预填的」、取代、来源、例、验收同步；BR-WDR-15 细则补一句指针。不改金额计算、分录与冻结规则，各条状态不变。

2026-11-23 后台二次验证三档（`docs/changes/20261123-后台二次验证三档.md`，00 §8 第 ② 类，负责人 2026-11-22 拍板、2026-11-23 确认，编排裁定 D10-2583、D10-2760）：BR-WDR-10（提现审核与驳回改为 sudo，窗口内不重问，取代「5 分钟内有效的后台 step-up token」）、BR-WDR-11（二次验证按三档：提现审核 sudo、执行打款 strict，手动成功录入与确认、24 小时未知处置不做）、BR-WDR-15（W10 未知处置）、BR-WDR-08（W10、W11 守卫）、BR-WDR-16（手动打款补录与确认）、BR-WDR-17（开关、阈值与清单只有自动到账开关、自动到账的六个上限与打款单笔 / 单日上限为 strict，其余不做；队列暂停置位与解除不做）、BR-WDR-28（清单修改）、BR-WDR-29（阈值修改）、BR-WDR-33（打开微信通道、撤销微信转账）、BR-WDR-05 细则（关闭差错单随单解除冻结与人工解除提现冻结记录都为 sudo，属「解除提现冻结」，取代 2026-11-20 的动态码档）改写，各条细则「取代」登记旧写法；BR-WDR-21 涉税全量导出注明 sudo；BR-WDR-04 细则配置变更指向 BR-ID-34。各条状态不变，没有新增条目与错误码。

2026-11-26 上线前实施范围旁注（`docs/changes/20261126-裁定与待并入批量回写.md` §1.3；负责人 2026-11-25 确认，编排裁定 D10-3162）：BR-WDR-23 细则补上线前只落实最简原则、初期人工按 `out_biz_no` 跨账单日复核及自动预填追回单联动留待上线后另行裁定的旁注，并给自动预填验收标明适用阶段（终态规则与状态不变）。

2026-11-27 锁内复核清单补写（00 §8 第 ① 类摘要同步，编排核对 D10-3494）：BR-WDR-03 细则「锁内再执行一次」的步骤由 ⑦⑧⑩⑪⑫ 补为 ⑤⑥⑦⑧⑩⑪⑫，跟上 D10-192 已加入的 ⑤⑥；规则与取值不变。

2026-11-28 提现锁内重跑上限与实名失效码补写（00 §8 第 ① 类实现细节，编排裁定 D10-3590、D10-3594）：BR-WDR-07 ④ 写明锁内账号不一致的重跑上限与返回码、⑥ 实名已失效按 30304；锁内清单仍为 ⑤⑥⑦⑧⑩⑪⑫，规则与状态不变。

2026-12-02 上线前实施范围旁注的事实更正（`docs/changes/20261202-首单闭环聚焦与冻结.md` §1.7；00 §8 第 ① 类，只改事实表述，不改负责人 2026-11-25 确认的范围；负责人 2026-12-02 同意回写）：BR-WDR-23 细则的旁注原写「现行主干仅能识别同账单日重复成功行」，核对代码后补一句——生产环境在通道账单下载接入之前没有账单端口，同账单日的重复也不能自动识别，上线初期的人工核账要覆盖本条正文的全部比对内容；同一细则的验收句加注适用条件。状态不变。

2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`，00 §8 第 ② 类：负责人 2026-12-05 定）：BR-WDR-04 细则「提现页的金额输入与提交后去向」里「金额输入」一句改写为客户端按规则接口返回的限制值做输入时提示和金额框下的限额说明、不写死数值，提交时仍以 BR-WDR-03 ⑨ 为准。只改客户端提示的写法；BR-WDR-03 的校验规则、金额与次数取值、金额口径都不变。状态不变，没有新增条目与错误码。

2026-12-17 payout 出站加 KMS 内网地址（`docs/changes/20261217-后台验证方式二次验证与打款出站.md`，00 §8 第 ② 类；负责人 2026-12-17 定）：BR-WDR-13 正文与细则。复核步骤、限额与 `PAYOUT_MODE` 不变。状态不变。

2026-12-22 劳务协议由管理后台远程下发（`docs/changes/20261222-劳务协议后台远程下发.md`，00 §8 第 ② 类；负责人 2026-12-22 定）：BR-WDR-31 正文写明后台发布即对 App 生效、签署记录的文本摘要取正文文件，细则新增「后台发布与下发」，取代、来源、例同步。谁要签、签署时点与签署方式不变；状态不变，没有新增条目与错误码。

2026-12-22 核验与提现遇到注销（`docs/changes/20261222-数据同步注销与退款细则.md`；编排裁定 D10-4358、D10-4367，00 §8 第 ① 类，代理补全的默认，负责人可改；不改金额、次数与核验规则）：BR-WDR-02 细则「核验次数上限」加「落结果时账号已进入注销」「核验记录是另一个键留下的」，「落结果」「同一个键再次提交」两项补指针；BR-WDR-07 细则加一句指向 BR-ID-27 细则「写库时再判一次账号状态」。各条状态不变，没有新增条目与错误码。

2026-12-23 核验结果的 30 天从哪天算（`docs/changes/20261223-细则补句.md`；编排裁定 D10-4435，00 §8 第 ① 类，代理补全的默认，负责人可改；不改金额、次数与核验规则）：BR-WDR-02 细则「核验记录是另一个键留下的」写明从最近一次返回 10007 起算。各条状态不变，没有新增条目与错误码。
