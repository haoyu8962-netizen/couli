# 08 业务规则 · 12. 用户可见话术与格式（BR-TEXT）

返回 [README](README.md)（使用规则、术语表、规则索引）

## 12. 用户可见话术与格式（BR-TEXT）

本节规定：收益术语、订单/提现/流水文案、差额提示、预计结算月份、原因码、通知模板、金额时间格式、禁用词、错误话术、AI 与广告标识、报表金额列口径标注、Agent 固定话术、账号与风控站内信、首页弹窗的动效与兜底、运营位的准入、排期、徽标与跳转、后台页面的常驻文字与顶栏搜索。共 30 条（已确认 13、默认假设 15、待验证 2；2026-11-20 运营位后台可配新增 BR-TEXT-28「运营位的位置、准入与不可配项」、BR-TEXT-29「运营位的排期、频次与徽标」、BR-TEXT-30「运营位的跳转目标与图标」，`docs/changes/20261120-运营位后台可配.md`，BR-TEXT-27 已由设计标准整改 DSX-05 预留、本次不用；2026-10-21 首页弹窗动效新增 BR-TEXT-26「首页弹窗的动效与兜底」，`docs/changes/20261021-首页弹窗动效与搜相似商品.md`；2026-10-18 后台缺口审计回写新增 BR-TEXT-25「后台字典」，`docs/changes/20261018-后台缺口审计回写.md`；原「23 条」漏计 2026-10-06 的 BR-TEXT-24）。

原先写在这里的 97 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改，效力不变，其中有的仍在说明正文怎么读。新的说明不再写在开头，也不再加进附录（00 §8）。

订单状态写法：本主题按 BR-FUND-01 双状态书写（platform_status + rebate_status，用户可见状态为服务端按 BR-FUND-17 派生的 display_status）。与 规划/04 单一 order_status 的映射（BR-FUND-01）：DEPOSIT_PAID→(DEPOSIT_PAID, ESTIMATED)，PAID→(PAID, ESTIMATED)，RECEIVED→(RECEIVED, WAITING)，CREDITED→(RECEIVED 或 SETTLED, CREDITED)，SETTLED→(SETTLED, CREDITED 且已补差)，INVALID→(任意, VOID)，CLAWED_BACK→(任意, CLAWED_BACK)；规划/04 的 O1→P1、O2→P2+R2、O3→P3+R4、O4→R6、O5→R7、O6→R5、O7→P4、O8→P4+R10、O9→R8、O10→R9（入账后部分退款改写 CLAWBACK，C-16）、O11→R3。「来源」「取代」中引用的 O 编号是原文档位置，不改。按 C-01 默认处理，已由负责人确认 2026-09-30；不采纳双状态时按上述映射回退。

### 12.1 规则一览

| 编号 | 规则 | 状态 | 影响面 |
| --- | --- | --- | --- |
| BR-TEXT-01 | **收益术语唯一含义**<br>用户可见文案与客服话术中，下列词只能按本表含义使用（后台与报表口径编码见 BR-TEXT-21）。**结算前一律称「预估」**：「预估返 / 预估返利」指自购返利从商品卡下单前估算、订单付款直到联盟结算并经后台核对入账前的全部阶段（订单 rebate_status ∈ {ESTIMATED, WAITING}，BR-FUND-01；含已收货等待联盟结算、售后中、核对中）；「预估推广收益」指分享单与邀请分佣（直推、间推）同阶段金额；「预估收益」是钱包中全部来源（自购、分享、邀请）结算前的合计（用户只有一个余额，拍板第二批 §8 ADD-06）；三者均不可提现；用户侧不再单列「待入账」金额或状态，不使用「待结算」「结算中」。**联盟结算并经后台核对、按月结批次计入可提现余额后（BR-FUND-04）才用确定表达**：订单侧「已结算」（rebate_status=CREDITED，含部分扣回、已补差），已结算金额自购称「实返」、分享与邀请分佣称「推广收益」，都计入同一可提现余额。「可提现」（钱包标题「可提现余额」）等于 withdrawable_fen = max(available_fen, 0)，available_fen &lt; 0 时负数部分显示为「待抵扣」（negative_fen，BR-FUND-18）；「冻结中」等于 frozen_fen（审核中与打款中提现单的金额）；「已到账」只指提现 withdrawal_status ∈ {PAID_API, PAID_MANUAL}；「已提现」等于已到账提现单申请金额 amount_fen 的累计。「入账」只作动作词（结算金额计入可提现余额，如「售后处理中，入账暂停」、流水「自购返利入账」），不作订单状态名。用户可见文案不得出现「返利到账」「佣金」（含推广佣金、比价佣金、确认收货佣金、结算佣金）。口径与花卷云「预估佣金 / 结算佣金；结算状态 未结 / 已结 / 已失效」一致（对照见细则）。按负责人决定（C-02，变更记录 §3），取代原方案 A。 | 已确认 | dict_items（order_status.&lt;display_status>、withdrawal_status、ledger_type 文案）；GET /v1/wallet/summary 字段按 BR-FUND-18（withdrawable_fen、negative_fen、frozen_fen、estimated_total_fen（预估合计）、estimated_fen、pending_credit_fen、pending_credit_paused_fen、next_credit_period（预计结算月份）、credit_overdue、withdrawn_fen、risk_paused_reason；订单预计结算月份 expected_credit_period 见 BR-FUND-04 ⑪），本条只定文案；Wallet、OrderList、OrderDetail、ProductDetail 页面；推送模板 ORDER_TRACKED / CREDITED；客服话术库；08 README 术语表；Agent explain_order 话术；specs/banned-words.yaml（BR-TEXT-13：「预估收益」「已结算」移出用户侧禁用词） |
| BR-TEXT-02 | **订单状态用户文案映射**<br>订单列表与详情的状态文案必须由服务端返回的 display_status（子订单粒度；由 BR-FUND-01 的 platform_status、rebate_status 与 hold、rights_pending、金额按 BR-FUND-17 派生表从上到下取第一个匹配项，本条不另定派生顺序）按下表一一映射，文案取自 /v1/dict 的 order_status.&lt;display_status>；rebate_status=UNATTRIBUTED（未归因池，user_id 为空）的订单不得出现在任何用户接口；buy_type=share 的订单只出现在分享者的 scope=share 列表，金额前缀用「预估推广收益 / 推广收益」；直推分佣（REFERRAL）订单不得以订单形式出现在邀请人的任何列表或详情，只在余额流水按 BR-TEXT-19 显示；详情页按钮 = 状态固有按钮 + reason.action 按钮（BR-TEXT-05），最多 2 个，有 reason.action 时它为主按钮；未知状态编码必须显示 order_status.UNKNOWN 文案，不得显示编码原文。 | 默认假设 | dict_items.order_status（按 display_status 编码）；GET /v1/orders、GET /v1/orders/{order_id}（display_status、reason、reason_action、est_rebate_fen、actual_fen、clawback_fen、expected_credit_period、credit_overdue（BR-FUND-04 ⑪，取代 expected_credit_date）、timeline、is_other_product、is_price_compare（「比价订单」标识，BR-TEXT-03，2026-11-05））；Agent order_status 卡片；OrderList、OrderDetail 页面；验收用例 F-ORD-07（每状态 fixture + 三端截图；share 跨商品；按钮组合）；客服话术库；订单列表的状态分组与查找参数（status_group、platform、q、paid_month）、订单号显示格式（order_no / masked_order_no）、详情的 product_key 与「查看商品」、预售单的定金节点与金额（细则，2026-10-03 功能对照 G-60～G-63） |
| BR-TEXT-03 | **订单差额与异常提示**<br>订单金额与首次预估不同、部分退款、维权中、入账延迟、比价订单（2026-11-05 取代原「比价风险」，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md）时，必须在状态文案下按本表叠加提示或标识；差额 = 当前金额 − initial_est_fen（该用户角色在分佣快照生成时（BR-CALC-10）的金额，单位分；找回单以批准时生成的快照为准，BR-FUND-01 R3）；差额行只在 rebate_status=CREDITED（display_status ∈ {CREDITED, CREDITED_PART_CLAWED}）且 \|差额\| ≥ 1 分时显示；rebate_status ∈ {ESTIMATED, WAITING} 只在部分退款时显示「预估返 ¥{initial} → ¥{current}」，其他预估波动不显示差额；维权中、hold、入账延迟由 display_status（RIGHTS_PENDING、REVIEWING、CREDITING）表达，提示文案按本条；差额原因取该子订单最近一次写入的 diff 类 reason_code，无记录时用 SETTLE_DIFF；同时满足多项时按本条优先级；风控 hold 原因不得向用户透出。 | 默认假设 | orders / commission_splits（initial_est_fen、diff_reason_code、refunded_quantity_at_credit、is_price_compare）；GET /v1/orders/{order_id}（diff_fen、diff_reason、display_status、is_price_compare）；GET /v1/orders（列表项 is_price_compare，2026-11-05）；OrderList、OrderDetail 页面；文案键 order.tag.price_compare（BR-TEXT-14 表 C，2026-11-05）；客服话术库；验收用例：部分退款（入账前 / 后）、比价订单标识、结算补差、维权中、hold 超期、维权与超期同时满足 fixture |
| BR-TEXT-04 | **预计结算月份口径**<br>入账跟随联盟月结（月结账单日按联盟返回的结算数据生成月结账单、后台确认后批量结算入可提现余额，BR-FUND-04），用户侧不再按「收货日 + wait_days」给出预计入账日期，不得承诺具体入账日期或天数。已收货订单（display_status=WAITING）展示**预计结算月份**「预计 {credit_period} 结算」，不显示确认收货月（例：10 月确认收货、联盟一般次月结算 → 「预计 11 月结算」）：credit_period 取服务端返回的 expected_credit_period（YYYY-MM，预计结算月份；取值、何时为 null 与逾期判断 credit_overdue 只由 BR-FUND-04 ⑪ 维护，本条不写算法），客户端只格式化（同年「11 月」，跨年「2027 年 1 月」）、不得推算；字段为 null 时不显示月份；RIGHTS_PENDING、REVIEWING、CREDITING 不展示月份；display_status=PAID 的订单只显示「确认收货后随联盟月度结算入账」（商品详情 2026-11-05 起不显示这句，负责人 2026-11-05，docs/changes/20261105-商品详情v3定稿.md；说明放帮助中心「价格与返利说明」，BR-PRICE-03 细则），不得写具体天数或日期（不得出现「15 天」「满 N 天」），入账开关 credit.enabled.&lt;platform>=off 时不展示（BR-FUND-04）；平台未返回可用收货时间的订单不进 WAITING（BR-FUND-02，G-14）。 | 已确认 | GET /v1/orders/{order_id} expected_credit_period、credit_overdue（BR-FUND-04 ⑪，取代 expected_credit_date 的用户侧展示）；Agent order_status 卡片；GET /v1/wallet/summary 预计结算月份（BR-FUND-18）；OrderList / OrderDetail 中 display_status=PAID 的「确认收货后随联盟月度结算入账」文案（texts，无变量；商品详情 2026-11-05 起不显示，说明放帮助中心「价格与返利说明」）；验收用例：显示的是结算月份而非收货月（10 月收货 →「预计 11 月结算」）、各 display_status 是否展示月份、字段为 null 时不显示、跨年格式、入账开关关闭时不展示入账时点文案、文案不出现天数与日期、商品详情不出现入账时点文案（周期取法与逾期用例归 BR-FUND-04）；客服话术 |
| BR-TEXT-05 | **原因码字典与文案**<br>订单 reason 只能取下表编码（规划/ 命名为准），每个编码必须在 dict_items 配置 kind（void / diff / claim）、title、desc、claimable、action；rebate_status ∈ {VOID, CLAWED_BACK}（display_status INVALID、CLAWED_BACK）的订单只能带 void 类原因，金额变化必须带 diff 类原因；claim 类编码（NOT_TRACKED、RELATION_INVALID）不得写入已归因订单的 orders.reason，只用于 explain_order、找回页查询结果；action 取值枚举 CLAIM（找回页）、REAUTH（AuthSheet）、CONTACT_CS（客服会话页）、APPEAL（申诉页），以数组存储，当前每个编码最多 1 个；reason_sub 存在时用 order_reason_sub.&lt;SUB>.desc 替换 desc，显示为「{title}：{sub.desc}」；其他文档的旧编码在同步 / 导入时映射到本表，不得新增同义编码；用户可见文案不得出现「佣金」；每个编码必须有 fixture 与截图。 | 默认假设 | contracts/enums/order.yaml（order_reason、order_reason_sub）、contracts/openapi.yaml（reason_action 字段）；dict_items.order_reason（kind、title、desc、claimable、action）、dict_items.order_reason_sub；orders.reason、orders.reason_sub；维权导入 rights-imports 映射；OrderDetail、Agent explain_order、找回页；客服话术库；验收用例：每编码 fixture + 截图；claim 类编码不出现在已归因订单 |
| BR-TEXT-06 | **提现状态用户文案**<br>提现记录状态文案必须由 withdrawal_status 按下表映射：PENDING_REVIEW 与 APPROVED 均显示「审核中」；PAYING 显示「打款中」（含结果未知期间）；微信零钱单在等用户确认期间（channel_state=wait_user_confirm、未过确认截止时间且 needs_manual=false，判定顺序见 BR-WDR-25 分支表，BR-WDR-33 ⑥）显示「待确认收款」，附确认截止时间与【去微信确认收款】入口（2026-10-04）；PAID_API 与 PAID_MANUAL 均显示「已到账」；REJECTED 显示「未通过」且附「余额已退回」与原因；FAILED 显示「打款未成功」且附「余额已退回」与原因，【修改收款账号】入口只对账号类失败码显示（BR-TEXT-08）；「已到账」金额显示 net_fen = amount_fen − fee_fen − tax_fen，由服务端返回；PAID_API 与 PAID_MANUAL 的收款渠道名都取该单 payout_channel_name（支付宝、银行卡或微信零钱，BR-WDR-32、BR-WDR-33；PAID_MANUAL 取人工补录记录），不得固定写「支付宝」。 | 默认假设 | dict_items.withdrawal_status；GET /v1/withdrawals、GET /v1/withdrawals/{id}（net_fen、fee_fen、tax_fen、payout_channel_name、masked_account、fail_action）；Withdraw、WithdrawRecord 页面；推送 WD_SUCCESS / WD_REJECTED / WD_FAILED；客服话术库 |
| BR-TEXT-07 | **提现时效与超时进度**<br>提现时效文案按单据审核方式区分（拍板第二批 OPS-17）：withdrawals.review_mode=auto（自动到账规则组判为自动，BR-WDR-30）的单显示「预计几分钟内到账」；review_mode=manual 或尚未判定的审核中单（PENDING_REVIEW、APPROVED）显示「人工审核，工作日 24 小时内处理，节假日顺延」，「处理」指审核结束（口径见 BR-WDR-26）。提现页提交前不预判单据走向：自动到账总开关（BR-WDR-30，默认关）关闭时只显示人工审核文案，开启后显示「符合条件的提现几分钟内自动到账，其余人工审核，工作日 24 小时内处理」。微信零钱收款的单不显示到账时效：提现页在当前收款方式为微信零钱时提示「提交后需到微信确认收款才会到账」，提交后按 BR-WDR-25 的微信分支显示（2026-10-04，BR-WDR-33）。审核超时的进度推送与站内信使用模板 WD_OVERDUE（只用于 manual 单），文案见细则。超时的触发与去重见 BR-WDR-26（deadline 计算、触发状态、检查间隔、夜间顺延、发送前复查、幂等键均只在该条维护）。 | 已确认 | config: withdraw.sla_text、withdraw.sla_text_auto（新增）；withdrawals.review_mode；推送 / 站内信模板 WD_OVERDUE（新增）；Withdraw 页面；客服话术；验收 AC-S2-20、AC-S2-29 |
| BR-TEXT-08 | **提现驳回与失败原因**<br>REJECTED 的用户原因必须取自字典 withdraw_reject_reason 的编码文案，审核人可另填内部备注 reject_note 但不得展示给用户；FAILED 的用户原因必须由打款通道的错误码（支付宝、银行卡、微信零钱各自的码，以及微信零钱单的 fail_code USER_CONFIRM_TIMEOUT、USER_REQUEST_CANCEL，BR-WDR-33 ⑥，2026-10-04；字典项 withdraw_fail_reason.USER_CONFIRM_TIMEOUT「没有在规定时间内到微信确认收款」、withdraw_fail_reason.USER_REQUEST_CANCEL「已按你的要求取消」）经映射表 withdraw_fail_reason 转成用户文案，未命中映射时显示兜底文案；withdraw_fail_reason 映射表只决定展示文案，不决定状态：只有 payout 服务维护的明确失败码白名单才能触发 W6→FAILED 与 WITHDRAW_RETURN，白名单以外的码（含 SYSTEM_ERROR、超时、未收录码）一律保持 PAYING，按 W7 查询，24 小时仍未知转人工，禁止置 FAILED 或退回余额；【修改收款账号】入口只对细则「失败原因映射」表里逐码列出的账号类失败码显示，不按 PAYEE_ 前缀判断，清单以细则为准、沙箱实测后补全（编排裁定 D10-229，2026-10-23；原写「只对账号类失败码（PAYEE_\*）显示」）；原因文案不得包含风控规则细节。 | 默认假设 | dict_items.withdraw_reject_reason、withdraw_fail_reason；payout 服务明确失败码白名单（代码常量 + 测试）；withdrawals.reject_reason（改存编码）、withdrawals.fail_code、新增 reject_note（内部）；后台提现审核页（原因下拉）；WithdrawRecord 页面；推送 WD_REJECTED / WD_FAILED、失败短信；验收用例：白名单外错误码不退回余额 |
| BR-TEXT-09 | **交易通知文案模板**<br>交易类通知必须使用下表模板（notify-templates 可改措辞，变量与含义不得改），标题与首句按 BR-TEXT-20 校验；所有金额变量均为 BR-TEXT-10 格式化后的字符串（已含 ¥ 与负号），模板中不得再写 ¥ 或 -；自购与推广（分享、邀请）收入分别使用各自模板，推广用「推广收益」不用「返利」（按收入来源区分，单一余额，拍板第二批 §8 ADD-06）；术语按 BR-TEXT-01（结算前「预估」，结算后「已结算」）。**推送对象**：跟单与收益类通知（ORDER_TRACKED、ORDER_INVALID、CREDITED、CLAWBACK）发给该子订单全部份额 > 0 的受益人：订单归属用户（自购本人或 share 单分享者）、直推上级、间推上级（C-25 负责人决定，拍板第二批 OPS-02 确认；间推上级只在规则版本 indirect_enabled 开启时存在，docs/changes/20261001-间推二级奖励.md；角色与份额见 BR-CALC-04、BR-CALC-05、BR-CALC-24）；发给直推、间推上级的通知只含金额与状态，不含商品标题、图片、SKU、下级昵称、手机号、订单号等任何订单明细或个人信息，也不带失效或扣回原因（同 BR-TEXT-19、BR-TEXT-18 的 J7 隐私要求）。触发：ORDER_TRACKED 在子订单已归因到用户（BR-FUND-01 R2）且 platform_status 首次 ∈ {PAID, RECEIVED, SETTLED} 时触发（含 DEPOSIT_PAID→PAID（P2）、同步即为 PAID、结算先到时补写的 P5），B_est=0（display_status=NO_REBATE）不触发（BR-FUND-17「跟单成功」条件），该受益人份额为 0 时不发给该受益人，每个 (子订单, 受益人, 角色) 最多 1 次，幂等键 {order_key}:{uid}:{role}:TRACKED（order_key 见 BR-FUND-05）；合并窗口为固定窗口，时长取 notify.tracked_merge_window_seconds（当前默认 10 秒，允许 0–60；负责人 2026-10-03 决定跟单通知越快越好、订单同步回来就通知、最好 1 分钟内，取代原 5 分钟窗口，docs/changes/20261003-拍板第三批.md §1）：自用户第 1 个待推事件时刻 t0 起一个窗口，窗口结束时发送（单笔同样只等这一个窗口），窗口内同类事件合并，按自购、分享（share）、邀请（直推 + 间推）三类分别成条，窗口结束后到达的事件开启新窗口；CREDITED 在结算批次完成后发送（BR-FUND-04：同一月结账单一次确认（首批或补充批次）的批次全部执行完，或因开关停止置 PARTIAL 时对已入账部分），统计这次执行写入的 REBATE_CREDIT / SHARE_CREDIT / REFERRAL_CREDIT（含间推流水，类型名以 BR-FUND-15 为准）流水（SETTLE_ADJUST 不计），每用户汇总 1 条，0 笔不发；完成时刻落在免打扰时段（notify.quiet_hours，BR-WATCH-15，当前默认 [22:00, 08:00)）时顺延到免打扰结束后发送，发送时仍按完成时的统计；幂等键 user_id:CREDITED:{settle_run_id}:{part}（settle_run_id 为该次确认的执行编号，part 为第几次执行完成：正常为 1，PARTIAL 后手动继续执行完为 2，依此类推）；找回通过的订单（BR-FUND-01 R3）不发 ORDER_TRACKED，只发 CLAIM_RESULT（上级仍按本条收到邀请类 ORDER_TRACKED）；platform_status=DEPOSIT_PAID 不推送；频控与免打扰见细则（引用 BR-WATCH-15）。**通知分类**（拍板第二批 OPS-16）：本条全部模板与提现类 WD_\* 均属「服务」类：站内信总是写入；推送按用户的「服务」类开关发送，关闭后只写站内信；MVP 通知设置只显示「服务」一个开关。 | 已确认 | messages.yaml / notify-templates（模板标 category=service）；通知设置页（MVP 只显示服务开关）；（新增 ORDER_TRACKED / ORDER_INVALID / CLAWBACK 的邀请类模板）；领域事件 order.created / order.updated / order.invalidated / order.clawed_back / order.settle_adjusted（SETTLE_ADJUSTED，2026-11-07 D10-773） / settle.run_done / wallet.withdrawal_changed / claim.resolved 消费者（按受益人扇出；CREDITED 只由 settle.run_done 触发（2026-10-31 编排裁定 D10-477 由 settle.batch_done 改指，触发时点与幂等键不变）；事件名以 规划/02 §11 为准）；推送与站内消息；短信模板（BR-TEXT-20）；验收用例：预售单跟单推送、合并窗口边界（窗口内合并、窗口外另发）、自购 / 分享 / 邀请分条、直推与间推上级各收 1 次且不含商品与下级信息、上级份额为 0 不推、结算批次完成即推、完成时刻在免打扰时段顺延到结束、PARTIAL 与继续执行各推 1 次、找回单不重复推送、金额变量无重复符号 |
| BR-TEXT-10 | **金额格式化**<br>接口金额一律为整数分（_fen），前端用整数运算格式化，不得用浮点：展示为可选负号 + 「¥」 + 元，最多两位小数并去掉末尾 0 与多余小数点；不加千分位（App、App 内 H5、站外 H5、推送与短信都按这一写法）；管理后台例外：后台页面的金额列与金额字段固定显示两位小数并加千分位（如 ¥20,000.00、¥0.00、-¥1.20），仍用整数分运算，负号、「+」与「¥」的位置不变（负责人 2026-10-05，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §4）；负数用 ASCII「-」置于「¥」前；流水正数加「+」；返利区间在 min &lt; max 时用「–」（U+2013，前后无空格）连接两端，min = max 时显示单值，min = max = 0 时显示「暂无返利」（列表隐藏返利标签）；返利、价格金额由服务端计算，客户端不得自行乘佣金率；服务端渲染推送、短信时使用同一格式化函数，模板变量为格式化后的字符串。金额字段为 null 或接口没有该字段（0 不算缺失）时不补 0、不推算：金额位显示「—」，同一块的金额全部缺失或缺的是这一块操作的依据时整块进错误态，范围与例外见细则「金额缺失」（2026-11-06，设计标准整改 DSX-01，代理补全的默认，Jev 判断）。 | 已确认 | specs/client/format-vectors.json 测试向量（金额缺失还没写进去，2026-12-22 核对）；PriceTag、RebateTag、AmountGrid、WalletHeroCard 组件（iOS / Android / 鸿蒙 / H5）；推送、短信模板渲染（服务端同一格式化函数）；后台金额列与金额字段（后台格式：两位小数 + 千分位，2026-10-05）；金额缺失的读屏键 state.value_missing.a11y（BR-TEXT-14 表 C）与状态目录 specs/ui-states.yaml 的字段缺失行（2026-11-06） |
| BR-TEXT-11 | **时间与日期格式化**<br>服务端时间字段一律 ISO 8601 带 +08:00，纯日期字段（如价格历史 start_date；订单预计入账为年月字段 expected_credit_period，格式见 BR-TEXT-04）用 YYYY-MM-DD 字符串；客户端展示一律按 Asia/Shanghai 时区换算，不随设备时区变化，使用 24 小时制；列表中的过去时间：与当前日期（+08:00，以服务端校准后的时钟为准）同一天「今天 HH:mm」，前一天「昨天 HH:mm」，同一年「MM-DD」，其他「YYYY-MM-DD」；未来时间：同年「MM-DD HH:mm」，跨年「YYYY-MM-DD HH:mm」，不用「明天」等相对词；纯日期字段：与今天同年显示「MM-DD」，否则「YYYY-MM-DD」，不使用「今天 / 明天」；订单时间线与提现记录详情精确到分钟「YYYY-MM-DD HH:mm」。 | 默认假设 | specs/client/format-vectors.json 测试向量；三端与 H5 时间格式化工具；OrderList、OrderDetail、WithdrawRecord、消息列表 |
| BR-TEXT-12 | **文案来源与字典机制**<br>业务文案取值顺序必须为：/v1/config.texts[key] → /v1/dict[enum][code] → 包内默认（由同一份 contracts/texts.default.json 生成）；接口枚举字段只返回编码；客户端业务页面不得硬编码中文业务文案（lint 规则拦截）；文案变量用 {name} 占位，变量值为 null、未提供或空字符串视为缺失（0 不算缺失），缺失时回落到该 key 的包内默认，包内默认仍含该缺失变量时整条文案不渲染（元素隐藏）并上报埋点 text_var_missing（key、变量名），不得显示「{」原文；字典带版本号，客户端按版本缓存，启动时及 config 中 dict_version 变化时刷新；服务端生成的推送、短信、Agent 话术必须读同一字典。 | 已确认 | GET /v1/dict、GET /v1/config（texts、dict_version、jump_tip、jump_tip.&lt;platform>.claims_enabled）；dict_items、config_items；contracts/texts.default.json（新增）；三端与 H5 文案加载模块、lint 规则、埋点 text_var_missing；JumpTip 已读记录按 BR-ATTR-21（服务端按 user_id + platform）；后台字典 / 文案编辑页 |
| BR-TEXT-13 | **禁用词与合规表述**<br>以下词不得出现在任何用户可见文案（字典、config.texts、推送、短信、分享模板、SDUI 页面、规则文章、商品池自定义标题、Agent 固定话术、应用商店描述）：全网最低、历史最低、最低价、最便宜、最高返利、稳赚、必返、返利最高、最高返、原价（价格与返利类，BR-PRICE-18 只列词、清单在本条维护）；高佣、收益榜（榜单类，2026-10-03 新补，见细则「榜单类词」）；代理、运营商、总代、合伙人、团队业绩、团队奖、分红、下线（分销用语类，词由 BR-INV-20 定，2026-12-30 补入，见细则「分销用语」）；返利到账、佣金、待结算、结算中、返现、充值、备付金（资金类，含 BR-FUND-17 用户侧禁用词；「预估收益」「已结算」按 C-02 负责人决定为用户侧术语，不再禁用，含义见 BR-TEXT-01）；「比价」只允许出现在 allow_keys 所列字段；规则类文案中的数值（入账天数、提现门槛、次数）必须由配置变量渲染；不得展示任何虚拟数据。本条是禁用词清单与匹配规则的唯一维护处，其他条目只引用。匹配顺序：先按字段位置判断白名单（白名单用原文匹配并整体剔除命中片段），再对剩余文本做 NFKC 归一、去掉默认可忽略字符、组合附加符（Mn、Mc、Me，即 Unicode 类别 M 的全部字符）与空白、标点、符号、格式字符（含零宽字符，按 Unicode 字符属性与类别判定，见细则「归一化」，2026-10-03 写明，第 1 轮评审后补默认可忽略字符，第 2 轮评审后补组合附加符 Mn、Me，第 3 轮评审后补间距组合附加符 Mc）、英文转小写后的子串匹配；归一化只用于匹配，展示的原文不变。校验在 CI（扫描仓库文案与模板）和后台保存时同时执行，命中即失败；后台、报表字段不校验资金类词（佣金、待结算、结算中、返现、充值、备付金）与榜单类词（高佣、收益榜），仍校验价格与返利类词和分销用语类词。「佣金」另有一处用户侧例外：Agent 佣金披露文案 agent.disclaimer.commission（BR-AI-10，拍板第二批 AI-17）。后台保存时另做语义预检，只标黄提示、不拦截（JEV-05，见细则）。 | 已确认 | CI 文案扫描脚本（specs/banned-words.yaml，含 scope 与 allow_keys）；后台保存校验（dict_items、config_items、notify-templates、share 模板、pages、articles、pool-items）与语义预检提示（Jev，BR-AI-14）；价格历史组件（BR-PRICE / Watch）；Agent 固定话术；应用商店描述 |
| BR-TEXT-14 | **错误与降级话术**<br>客户端对错误码与降级场景的提示必须使用细则表文案（经字典 error.&lt;code> 下发，带 data.reason 的码另有子键 error.&lt;code>.&lt;reason>，可改措辞不可改动作）；13 §13.11 已分配的每个码（废弃码与 9xxxx 除外）在本条都有 error.&lt;code> 行，reason 子键未命中时回落到 error.&lt;code>；44001 显示字典 risk_msg.&lt;code> 文案，服务端只下发风控提示编码不下发自由文本，未命中时显示「操作未通过安全校验」；服务端 msg 只作后备，内容必须与该码包内默认一致，只在字典与包内默认都没有该键时显示（如旧版本客户端遇到新码），msg 也为空时显示「操作未完成，请稍后再试」；其他 5xxxx 通用错误态必须附 trace_id 后 6 位（不足 6 位显示全部）；50301 按 data.reason 区分「维护中」与「即将开放」；42901 按 Retry-After 禁用按钮，无 Retry-After 时禁用 5 秒；转链熔断时按钮必须置为禁用态「稍后再试」；已废弃的错误码（如 30142，BR-PRICE-14）不得保留话术行，码号以 08 §13.11 为准（04 §7 与之逐行一致）；外跳与未安装降级路径以 BR-ATTR-27 为准，本条只维护按钮与提示文案（含待跟单卡、平台能力降级、剪贴板提示条文案；剪贴板读取时机与方式只按 BR-ID-16）。隐私首启、基本模式、撤回同意与系统权限用途的文案键见细则表 D（2026-10-03 新补，包内默认文案由法务定稿）。 | 默认假设 | contracts/error-codes.yaml（reason 枚举；不设 text_key 字段，文案按 error.&lt;code>[.&lt;reason>] 命名约定取键，与契约头注释一致，2026-11-06 DSX-01 改正）；contracts/texts.default.json（表 A～D 各键，含表 C 通用状态键 state.\*）；specs/ui-states.yaml（状态目录，文案键只取表 A～C，2026-11-06）；dict_items.error（含 error.&lt;code>.&lt;reason> 子键）、dict_items.risk_msg；50301 data.reason（新增，maintenance / not_launched）；ErrorActionMapper（三端与 H5）；EmptyState、ErrorState、Skeleton、Toast（通用状态文案）；BuyButton、Agent 对话页；客服话术（trace id 查询） |
| BR-TEXT-15 | **淘礼金卡片如实话术**<br>首版按 D7 仅使用 unknown 和关闭分支；其余分支后续接入且验证后启用（拍板第二批 AI-01：首版不接入淘礼金，只提示「暂无淘礼金活动」，保留扩展位置）。淘礼金相关卡片必须按判定结果使用下表文案，结论只能是表中 6 种判定之一；素材淘礼金 A/B/C 判定能力在 规划/09 淘宝项验证通过（有接口样例）前，所有素材淘礼金一律按 unknown 处理，B 类能否同时享受我方返利未证实前也按 unknown 展示；tlj_kind=third_party 或 unknown 的卡片不得出现「淘礼金」标签或按钮，不得暗中替换口令；剩余份数必须取接口实时值，查询失败时不显示「剩余 N 份」、按钮保持可点、领取结果以淘宝页面为准，remain=0 按「已领完」处理；{amount} 按 BR-TEXT-10 面额格式（550 → 5.5 元）；池内无匹配或 tlj.enabled=off 时只出 notice agent.notice.tlj_none「暂无淘礼金活动」，不出淘礼金卡，也不出替代的有券商品卡（BR-AI-17；C-24 默认处理，已由负责人确认 2026-09-30）；素材淘礼金（含 tlj_kind=third_party）一律转链，不提供「复制原口令」（D20）。 | 待验证 | Agent rebate_quote / product_card（tlj、cta.text_key）；dict / texts：tlj.\*；商品卡、淘礼金页；config：tlj.kind_detection.enabled（默认 off）（原 tlj.copy_original_tpwd.enabled 按 D20 不再建立）；客服话术 |
| BR-TEXT-16 | **AI 生成内容标识**<br>Agent 对话页必须在每轮 AI 回复区显示统一标识，文案唯一取 texts.ai_label，默认「内容由 AI 生成，仅供参考」；SSE meta.ai_label 必须与该值相同（服务端从同一配置读取），客户端以 meta.ai_label 为准、缺失时用包内默认；tool.status 的 display_text 只描述动作（如「正在搜索淘宝」），不得包含用户输入原文或工具参数；金额、链接、口令只能出现在卡片中，text.delta 出站过滤与 trace 记录按 BR-AI-06；Agent 页顶部与「关于」页公示模型名称与登记编号，公示文案唯一取 config.agent.filing_text（含登记编号；agent.filing_no 只作后台保存校验用，不直接展示，BR-AI-12），未取得时为空且 Agent 入口只对内部测试名单开放（D16、BR-AI-12），不得显示占位或虚构编号。助手对用户的名称唯一取 texts.agent.name，默认「凑狸 AI 助手」（拍板第二批 AI-22），口吻要求见 BR-TEXT-22。BR-AI-06 的 meta.ai_label 按本条取值，不另定（AI-24）。本条是 AI 标识文案、助手名称与配置键的唯一维护处，合规义务见 BR-ID-15。 | 已确认 | SSE meta.ai_label；config.texts.ai_label、config.texts.agent.name、config.agent.filing_text、config.agent.model_label；AiLabel 组件、Agent 页顶部与关于页；Agent tool.status display_text 模板；OutputGuard（BR-AI-06） |
| BR-TEXT-17 | **广告推广标识**<br>product_card.ad_label 字段必须保留，客户端遇到非 null 值必须在卡片角标原样展示，不在客户端判断业务条件；法务定性前按保守默认：首页商品池卡片（运营手选、商家付费或置顶的商品位）、首页活动 Banner 与分享海报返回 ad_label=「推广」（Banner 用 SDUI 卡片的同名字段）；联盟物料信息流、金刚区等其他首页模块、搜索自然结果与 Agent 按相关性排序的卡片返回 null（拍板第二批 OPS-24）；联盟物料信息流返回 null，以该数据源只用不按佣金排序的频道为前提（见细则「联盟物料频道」，2026-10-03 新补）；法务定性后按结论改服务端下发规则并写入本条。 | 已确认 | product_card.ad_label；ProductCard 组件；SDUI 首页运营位；分享海报；config：ad_label 场景规则 |
| BR-TEXT-18 | **客服话术一致性**<br>客服话术库、FAQ、帮助中心、Agent 规则答疑（search_rules）与 explain_order 输出中涉及订单、返利、推广收益、提现状态和原因的表述，必须使用 BR-TEXT-01 术语并引用字典 key 渲染，不得另写同义说法；后台订单与提现详情必须同时显示「内部编码 + 用户看到的文案」；客服不得承诺字典与服务端 expected_credit_period（BR-TEXT-04）以外的入账或到账时间，不得使用 BR-TEXT-13 禁用词，不得向邀请人透露下级的订单信息（J7）；字典或原因码文案变更时，话术库对应条目必须在同一次发布内更新（发布检查项）。 | 默认假设 | 客服话术库（后台 articles 或独立表）；帮助中心 H5；Agent search_rules 规则库、explain_order；后台订单详情、提现详情页；发布检查清单 |
| BR-TEXT-19 | **余额流水用户文案**<br>余额流水的类型名称必须按下表由 ledger_type 映射（字典 ledger_type.&lt;CODE>.name；CLAWBACK 的 sub_type=PART_REFUND 用 ledger_type.CLAWBACK.name_part_refund）；金额按 BR-TEXT-10 带符号显示，符号表示对可用余额的影响；列表范围按 BR-FUND-15：只展示 available 子户分录与每张打款成功提现单的 1 条 WITHDRAW_PAID 汇总条目；WITHDRAW_FEE、TAX_WITHHOLD 不单独成行，只作汇总条目明细（「代扣个税 {tax}」「手续费 {fee}」）；跳转：自购与 share 单的 REBATE_CREDIT / SHARE_CREDIT / CLAWBACK / SETTLE_ADJUST 跳转关联子订单，WITHDRAW_\* 跳转提现单；REFERRAL_CREDIT（sub_type=DIRECT 与 INDIRECT）以及受益角色为 referrer（direct / indirect）的 CLAWBACK / SETTLE_ADJUST / ADMIN_ADJUST 只显示「邀请好友订单」与金额、日期精确到日，不可跳转，不展示下级昵称、层级与任何订单信息（J7）；sub_type=INDIRECT 的名称用 ledger_type.REFERRAL_CREDIT.name_indirect（BR-CALC-05、BR-INV-20，「间推」只作内部术语）；ADMIN_ADJUST 的名称与说明按 sub_type（原因码，BR-FUND-24 ②）取 ledger_type.ADMIN_ADJUST.name_&lt;sub_type>、hint_&lt;sub_type>，调减另发站内信 BALANCE_ADJUSTED（模板见细则；注销用户不发，BR-FUND-24 ⑦⑧）；受益角色为 referrer 的 ADMIN_ADJUST（目前只有 RESTORE）只按 sub_type 取名称，说明写「邀请好友订单」，不显示 hint；除上述 referrer 行外，ADMIN_ADJUST、BAD_DEBT_WRITEOFF 无关联单据时不显示跳转，显示 hint 说明。邀请分佣流水（REFERRAL_CREDIT 直推与间推，及 referrer 角色的 CLAWBACK / SETTLE_ADJUST / ADMIN_ADJUST）的名称、说明与日期精度只在本条维护，BR-INV-17 只引用（拍板第二批 OPS-18）。 | 默认假设 | dict_items.ledger_type（name、hint；ADMIN_ADJUST 按 sub_type 的 name_&lt;sub_type>、hint_&lt;sub_type>）；GET /v1/wallet/ledger（link_type、link_id、masked 标记）；notify-templates BALANCE_ADJUSTED（新增，站内信，category=service）、BALANCE_CORRECTED（2026-11-18 新增，余额缓存按分录重算后可用余额有变化时发，站内信，category=service，见细则）；余额流水 H5；客服话术 |
| BR-TEXT-20 | **推送短信分享渠道约束**<br>推送、短信、分享的标题与首句不得以平台名称开头（正则 ^[【\\[]?(淘宝\|天猫\|京东\|拼多多\|美团\|阿里\|支付宝) 命中即拒），标题任何位置不得出现「官方」；校验在模板保存时与渲染后各做一次：商品标题变量（#标题#、title_short）渲染前去掉开头匹配 ^[【\\[]?(淘宝\|天猫\|京东\|拼多多\|美团\|阿里\|支付宝)[】\\]]? 的前缀并删除「官方」二字，模板不得以 #标题# 开头作为推送标题，渲染后仍命中则不发送并记录 template_render_blocked；App 图标、名称、启动页不得含平台商标；分享文案模板只允许变量 #标题# #券后价# #券前价# #券面额# #口令# #链接#（价格与优惠类变量只用平台接口对该商品实际返回的字段，取不到值的变量所在行整行不出现；负责人 2026-10-05 确认，docs/changes/20261005-分享文案字段与后台改会员信息.md §1），后台可配且过 BR-TEXT-13 校验；微信好友 / 群默认「文案 + 短链」，朋友圈默认海报；短信签名与模板长度、敏感词以短信服务商审核规则为准。 | 待验证 | notify-templates、短信模板；share 模板配置（F-SHARE-02/03）；推送标题与商品标题变量清洗函数；应用商店物料与启动页；后台模板保存校验、埋点 template_render_blocked；站长告警短信模板 UNION_AUTH_EXPIRING / UNION_AUTH_EXPIRED（BR-ID-24，拍板第二批 §8 ADD-08） |
| BR-TEXT-21 | **报表金额列口径与刷新标注**<br>后台页面与报表（含导出文件表头）中每个收益类金额列必须同时标明三项：口径编码（只能取 ESTIMATED 预估收益、WAITING 待入账、CREDITED 已入账、WITHDRAWN 已提现、UNION_SETTLED 联盟结算佣金、UNION_RECEIVED 联盟已回款之一，定义见细则）、数据截至时刻（+08:00，精确到分钟，显示格式按 BR-TEXT-11）、刷新方式（「实时」或实际刷新周期）；不得使用「确认收货佣金」「结算佣金」「预估结算」「未结算」「已返现」等未定义叫法；不同口径的金额不得在同一单元格相加，需要合计时分列展示；同一报表的口径编码与刷新方式由报表定义文件声明，列头由其生成，不手写。 | 默认假设 | 后台报表页与导出表头组件；报表定义文件（specs/reports/\*.yaml，新增 metric_basis、refresh 字段）；08 README 术语表；后台资产快照报表、佣金对账报表、运营日报 |
| BR-TEXT-22 | **Agent 固定话术**<br>Agent 的拒答、需登录、出错与降级、notice、suggestions、条件标记、页面引导卡的说明与按钮（2026-10-05，D31）、收益卡的说明与按钮（2026-10-05，D32）与订单 / 规则模板文本（BR-AI-01、BR-AI-07、BR-AI-08、BR-AI-14、BR-AI-17、BR-AI-18、BR-AI-24）只能取本条细则表的字典键，经 BR-TEXT-12 字典下发，可改措辞、不可改用途与变量；口吻（拍板第二批 AI-22）：以「凑狸 AI 助手」自称（texts.agent.name，BR-TEXT-16），简短口语，每条不超过 2 句，不用表情符号；不写金额、日期原值、链接与 BR-TEXT-13 禁用词（「佣金」只在 agent.disclaimer.commission 例外；价格追问的快捷选项 agent.suggest.clarify.price.1–3 可以写价格区间，说的是商品价格，不是返利或收益，2026-10-22 D10-135，代理补全的默认）。模型生成的说明文字同样按此口吻写入系统提示，出站过滤仍按 BR-AI-06。order_status.&lt;display_status>.summary 与 order_reason.&lt;CODE>.summary 的包内默认按细则拼法给出，单独配置的以细则表为准。 | 默认假设 | dict_items / config.texts（agent.\*（含 agent.guide.\*、agent.earnings.\*）、order_list.\*、\*.summary）；contracts/texts.default.json；CardAssembler、OutputGuard 模板替换；系统提示词口吻段；CI 禁用词扫描；Agent 评测集话术用例 |
| BR-TEXT-23 | **账号与风控站内信**<br>风控状态变更、申诉结果、注销进度三类通知只发站内信，不发推送与短信（拍板第二批 OPS-15），必须使用细则表模板（notify-templates 可改措辞，变量与含义不得改）；内容只写原因类别（字典 risk_reason.&lt;category>），不得写风控规则、命中维度、举报来源或他人信息。封禁说明页显示原因类别与申诉入口；账户被风控冻结时，钱包「提现已暂停」提示显示原因类别、冻结到期时间（有期限时），申诉在它点进去的冻结说明页提交（拍板第二批 OPS-12），文案取同一字典。触发与状态规则只在 BR-ID-27、BR-ID-31、BR-ID-36 维护。 | 已确认 | notify-templates（新增 RISK_STATE_CHANGED、APPEAL_RESULT、DELETION_PROGRESS，category=service、渠道只站内；个人信息副本交付通知另见细则「个人信息副本的交付通知」）；dict risk_reason.&lt;category>；封禁说明页；钱包提现暂停提示；GET /v1/me 风控字段（原因类别、frozen_until）；申诉接口查询结果 |
| BR-TEXT-24 | **平台标识素材的来源与替换**<br>界面里的平台标识（来源、授权、支付 / 收款方式、分享去向）只用平台官方原图；安装包与 H5 产物内置一套作兜底，后台可按平台上传替换图并发布、回滚；远程图缺失、下载失败或校验不通过时显示内置图，不留空白。「内置兜底 + 后台可替换」由负责人 2026-10-06 确认（docs/changes/20261006-平台标识后台可替换.md）；上传格式、SVG 清洗、来源登记、预览与发布方式是代理补全的默认，见细则。凑狸自己的品牌素材仍不得含平台商标（BR-TEXT-20、01 F-PRIV-08）。 | 已确认 | `/v1/config.platform_icons`；后台内容「平台标识」页与权限点 `content.platform_icon`；`PlatformBadge`；授权页、支付 / 收款方式、分享面板 |
| BR-TEXT-25 | **后台字典 / 状态中文名**<br>管理后台里每个枚举值（差错单类型与状态、结算批次状态、调账单状态、提现转人工原因、风险标签、找回驳回原因、导出任务状态、站长授权状态等）显示的中文名只在本条细则表维护，经字典 `admin_dict.<enum>.<code>` 下发（枚举名与编码取 04 原值），页面与画板不得自拟或各自翻译；细则表里标「契约线补」的项在契约落定枚举时由契约线补齐中文名，补齐前后台原样显示编码。后台中文名与用户侧文案是两套：用户看到的仍按 BR-TEXT-02、06、08、19 等映射，后台页面按 BR-TEXT-18 双列同时显示编码与用户文案时，第二列取用户侧字典。 | 默认假设 | 后台各列表与详情、`admin_dict` 字典、design/ 后台画板 |
| BR-TEXT-26 | **首页弹窗的动效与兜底**<br>首页弹窗（`popup` 卡，01 F-HOME-08）除静态图外可配一个 Lottie 动画文件（JSON）；配动画时必须同时配一张静态兜底图，两者都由运营在后台上传。三端用现成的 Lottie 播放库在原生弹窗里播放，播放不超过 3 秒、不循环。动画文件加载失败、弹窗该出现时还没就绪（网速慢），或系统开启了「减弱动态效果」时，只显示静态兜底图、不播放。关闭按钮从弹窗出现时就可点、点一次即关闭，不等动画加载或播完（01 F-HOME-08 原要求不变）。以上由负责人 2026-10-21 确认（docs/changes/20261021-首页弹窗动效与搜相似商品.md）；文件要求与校验、预取与就绪判定、播放细节是代理补全的默认，见细则。 | 已确认 | `home-schema.json` 的 `popup` props（规划/04 §6.2「首页弹窗卡」）；后台首页配置 popup 表单与素材上传（规划/04 §6.6 `pages`，权限点 `content.page`）；三端 SDUI popup 渲染器（规划/03 §6.3）；OSS `media` |
| BR-TEXT-28 | **运营位的位置、准入与不可配项**<br>运营位是页面配置（`GET /v1/pages/{page_key}`，SDUI）里的一个 section：位置由 `page_key` + section id 确定，内容只能是已注册的 section 类型，不另建运营位的表与接口。`page_key` 为 `home`、`me`、`search`、`custom:<slug>`（哪些随批 1 启用见细则「分批」）；每个 `page_key` 有一张准入表，写明允许哪些 section 类型、各几个（见细则），服务端保存与发布时按它校验，不合返回 20001；`me` 只许一个 `icon_grid`，section id 为 `more_services`（「我的」页「更多服务」一组）。下列内容不可配，不得由任何 section 下发、覆盖或隐藏：订单、钱包、提现、设置等核心入口的有无与位置（「我的」页「订单与钱包」「推广与邀请」两组仍由客户端固定）；返利展示口径与提现规则文案；隐私与授权入口；平台来源标识（平台 logo 与名称，BR-TEXT-24）。下发失败、为空、未配置或解码失败时回落客户端包内默认（「我的」回落内置的「更多服务」默认格子）。运营位的修改沿用首页配置的权限点与操作日志，不加二次验证、不加双人审核。推广标识在 06 Q-F7 定之前按 BR-TEXT-17 现有默认。 | 默认假设 | `contracts/home-schema.json` 的 `page_key` 与准入表；`pages` 保存与发布校验（规划/04 §6.6，权限点 `content.page`）；后台「运营位」页（01 F-ADM-09）；三端 SDUI 渲染器与「我的」页 `EntryGrid`（规划/03 §6.3、§10.2）；H5 专题页（01 F-H5-07） |
| BR-TEXT-29 | **运营位的排期、频次与徽标**<br>section 与其中每个条目都可设起止时刻（不设即不限）：服务端只下发当前处在生效区间内的 section 与条目，客户端按本机时间再过滤一次，过了结束时刻立即不展示，不等下一次拉取。首页弹窗、悬浮按钮、开屏图另有每日展示次数上限与每日时段，按设备在本机计数（弹窗沿用 01 F-HOME-08）；悬浮按钮必须带关闭按钮。开屏图指 App 启动后、进首页之前的一屏运营图，不是系统启动屏（iOS LaunchScreen 等），必须可跳过、不阻塞启动，只显示本机已预取并校验过的图片。徽标只有三种：无、红点、最多 2 个字的短文字，可设到期时刻，到期即不显示；数字徽标（如未读数）只来自业务数据，不属运营配置。 | 默认假设 | `home-schema.json` 的 section 与条目起止时间、`icon_grid` 徽标、新 section 类型（建议名 `float_button`、`splash`）；`GET /v1/pages/{page_key}` 下发过滤（规划/04 §6.2）；三端渲染器（规划/03 §6.3）；后台「运营位」页 |
| BR-TEXT-30 | **运营位的跳转目标与图标**<br>适用范围：本次新增的 `page_key`（`me`、`search`、`custom:*`）与本次新增的 section 类型（悬浮按钮、开屏图，放在哪个页面都算）；首页原有的 section 类型（banner、金刚区、弹窗、公告条等）不在此列，照旧可用 `ExternalPage`，仍按 BR-ATTR-29 ① 校验。适用范围内条目的跳转目标只能是：`contracts/routes.json` 已登记、入口含 `in_app` 的 App 路由；或用 `WebPage` 打开的站内 H5（url 在 `bridge_origins` 白名单内）。不允许外部链接（`ExternalPage` 与任何白名单外的地址）。服务端保存与发布时校验，不合返回 20001（`data.fields` 指向该条目）；客户端渲染前按本端路由表与白名单再校验一次，不合的条目不显示、不影响同一 section 的其他条目。已有的跳转校验（BR-ATTR-29、BR-ID-33 细则「外链不带个人数据」、BR-WDR-01 细则）照旧。图标沿用 `design/icons/README.md` 的 `grid/` 规格（首页金刚区），三端共用同一张下发图；iOS 内置默认格子仍用系统线性图标。自家素材不得含平台商标的既有规定不变。 | 默认假设 | `pages` 保存与发布校验（规划/04 §6.6、§10.1 表后「跳转目标」）；三端 Router 入口校验（规划/03 §4.4）；`design/icons/README.md` |
| BR-TEXT-31 | **后台页面的常驻文字与顶栏搜索**<br>管理后台页面上的常驻文字只留三类：不看就可能做错或重复做的提醒（结果未知、不可撤销、会动钱）、功能尚未接入的照实说明、出错时的提示。不写本页给谁看、怎么用、操作会被记录这类说明；不显示权限键、配置键、接口名、内部字段名、业务规则编号（BR-…）和错误码。同一次错误不重复放同义的提示。其他业务规则或规划/01 点名要在后台显示的编码、口径与说明照写，见细则「照常显示的」。顶栏搜索在接口接好之前不显示；命中的用户、订单、提现单都能打开对应详情。版式、控件与具体写法见 `design/ui-rules/admin.md`。 | 已确认 | 后台全部页面（登录、外壳、列表、详情、弹窗）；`apps/admin/src/texts`；design/ui-rules/admin.md；规划/03 §9.2 |

### 12.2 细则

#### BR-TEXT-01 细则 · 收益术语唯一含义

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §3 C-02、BR-TEXT-01 行；入账方式随同表 D11 行改为联盟月结批次；2026-10-01 拍板第二批 OPS-01 再次确认按 9-30 决定执行：结算前叫预估、结算后叫已结算、显示结算月份；2026-10-01 晚 §8 ADD-06 单一余额：钱包只显示一组数）
- 默认值：无（已确认，按规则执行）。负责人决定：结算前一律称「预估」（预估收益 / 预估返利），联盟结算并经后台核对入账后才用确定表达（已结算、可提现），参考花卷云字段口径。落地为：订单侧确定表达用「已结算」，提现侧保留「已到账」；「入账」只作动作词；「返利到账」「佣金」用户侧禁用；分享与邀请收入用「推广收益」前缀；钱包为单一余额（ADD-06），各金额取 BR-FUND-18 字段；已提现按申请额累计。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 本条原默认方案 A（C-02）：「订单侧「已入账 / 已收货，等待入账 / 预计入账日 / 确认收货满 N 天后入账」，提现保留「已到账」；「预估返」只指 ESTIMATED、WAITING 的预估，「待入账」只指 WAITING；「预估收益」「已结算」用户侧禁用」（负责人选「要改」，按变更记录 §3 C-02 行取代；提现侧「已到账」原义不变）
  - 本条原术语表「待入账：已确认收货、等待观察期满（rebate_status=WAITING）」「已入账：已写入该账户可用余额」（逐单观察期满入账改为跟随联盟月结批次入账，变更记录 §3 D11 行）
  - 本条 2026-09-30 月结初稿中依赖收货月的示例与进度行：「预计随淘宝 10 月联盟结算后入账」「预计随 {平台} {月份} 联盟结算后入账」（月份为确认收货月）（负责人 2026-09-30 补充，变更记录 §10：显示预计结算月份，一般为确认收货次月）
  - 规划/04 §2.3 用户侧状态映射：「CREDITED / SETTLED 显示「已到账」；RECEIVED「已收货，等待到账」」
  - 规划/01 §5 J4、J6 与 F-MSG-02：「已收货等待到账 → 已到账；钱包「待到账」；通知「已到账（每日汇总）」」
  - 规划/01 §5 J6 第 1 步、F-WDR-01：「冻结中（附原因）——风控冻结不再计入冻结中，改为顶部「提现已暂停」提示」
  - 规划/04 §4.2 W4/W5/W6：「冻结 → 在途 → 出金（在途不是独立余额字段，属 frozen_fen）」
  - 规划/02 §5.2：「order.credited → 推送「已到账」」
  - PRD修订_后端功能规划 2.16：「预估收益 → 待入账 → 已入账 → 已提现（作为报表口径保留，用户侧不用「预估收益」）」
  - 参考_花卷云功能查漏底稿 §12：「预估（付款）→预估结算→确认收货→已返现，另有未结算」
  - PRD v2.1 §9.3：「credit_status：ESTIMATED → HOLDING → CREDITED → REVERSED」
  - 本条 2026-10-01 写法：「「预估推广收益」指 PROMO 账户…；「预估收益」只作不区分账户时的合计称呼」「钱包汇总口径 SELF / PROMO 每账户分别返回；SELF 显示「预估返」，PROMO 显示「预估推广收益」」（单一余额，拍板第二批 §8 ADD-06）
  - 本条 2026-10-04 前写法：「提现记录中逐单展示「实际到账 {net}」」（不分状态；审核中、打款中改标「预计到账」，负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §1）
- 来源：规划/04 §1 术语表、§2.3、§2.4、§3.2 account_balances、§4.2 W4–W8；规划/01 §1、§5 J4/J6/J7、F-WDR-01、F-WDR-09、F-MSG-02；规划/02 §5.2；PRD修订_后端功能规划 2.16、3.2；PRD v2.1 §9.3；参考_花卷云功能查漏底稿 §12、§16 #33；README §1.2；docs/changes/20260930-拍板第一批.md §3（C-02、BR-TEXT-01 行；D11、BR-FUND-04 行）；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md（OPS-01、§8 ADD-06）
- 需同步修改的规划文档：6 处（计数仅作记录，落点见 README §0.6）

**术语对照表（唯一口径）**：资金术语含义只在本表维护。BR-FUND-17 只维护 display_status 派生条件与「状态和金额只取接口」，BR-WDR-25 只维护提现副文案分支，README §1.2 为索引；三处与本表不一致时以本表为准。承载这些术语的文案键改动要单独的后台权限（2026-11-23 起不做二次验证，BR-ID-34），范围见 BR-TEXT-12 细则「资金术语键」（2026-10-03，功能对照 G-76）。

| 用户词 | 唯一含义 | 内部状态 / 字段 | 后台·报表词 | 能否提现 |
| --- | --- | --- | --- | --- |
| 预估返 ¥x（标签）/ 预估返利（字段名） | 自购返利在结算前的估计值。下单前：按当前佣金率与用户比例估算（来源见 BR-PRICE）；下单后：从付款到联盟结算并经后台核对入账前的全部阶段（含已收货等待联盟结算、售后中、核对中），按当前基数 B_est × 分佣快照比例（BR-FUND-03） | 商品卡 rebate_min_fen/rebate_max_fen；订单 rebate_status ESTIMATED、WAITING | 预估收益（ESTIMATED、WAITING 两个口径编码，BR-TEXT-21） | 否 |
| 预估推广收益 | 分享单与邀请分佣（直推、间推）在结算前的估计值，阶段同上 | 受益角色 share / direct / indirect；rebate_status ESTIMATED、WAITING | 推广收益（预估） | 否 |
| 预估收益 | 钱包中全部来源（自购、分享、邀请）结算前的合计，单一余额下钱包只显示这一个预估数（ADD-06），不是独立状态 | estimated_total_fen（BR-FUND-18），取服务端返回的合计值，客户端不相加 | 预估收益 | 否 |
| 已结算 | 联盟出账后经后台核对、按月结批次计入可提现余额（BR-FUND-04）；订单侧唯一的确定表达 | rebate_status=CREDITED（platform_status 为 RECEIVED 或 SETTLED）；流水 REBATE_CREDIT / SHARE_CREDIT / REFERRAL_CREDIT | 已入账（CREDITED） | 是（计入可提现） |
| 实返 ¥y | 自购订单已结算且未被扣回的金额（含结算补差、减去部分扣回） | actual_fen（BR-TEXT-02） | 实返 | — |
| 推广收益 | 分享单与邀请分佣已结算金额 | 受益角色 share / direct / indirect；CREDITED；流水 SHARE_CREDIT / REFERRAL_CREDIT | 推广收益 | 是 |
| 可提现（钱包标题「可提现余额」） | withdrawable_fen = max(available_fen, 0)；available_fen &lt; 0 时可提现显示 ¥0，另显示「待抵扣 ¥{negative}」并禁止提现（BR-FUND-18、BR-WDR-05） | account_balances.available_fen | 可提现余额 | — |
| 待抵扣 | 余额为负时需由后续结算入账抵扣的金额 | negative_fen = max(−available_fen, 0) | 负余额 | 否 |
| 冻结中 | 提现单处于 PENDING_REVIEW / APPROVED / PAYING 的金额（PAYING 为冻结内的在途，不另设余额字段） | frozen_fen | 冻结 | 否 |
| 已到账 | **仅提现**：支付宝确认成功或人工补录流水号 | PAID_API / PAID_MANUAL；流水 WITHDRAW_PAID「提现到账」 | 已提现 | — |
| 已提现 | Σ 已到账提现单 amount_fen（申请额，含代扣税费） | withdrawals.amount_fen | 已提现 | — |
| 实际到账 | 单笔提现打入收款账户的金额；只用于已到账（PAID_API、PAID_MANUAL）的提现单，审核中、打款中的单同一金额标「预计到账」（负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §1） | net_fen = amount_fen − fee_fen − tax_fen | 实付 | — |
| 跟单成功 | 订单已同步入库且归到该用户（user_id 非空）、platform_status 首次 ∈ {PAID, RECEIVED, SETTLED} 且 B_est > 0 | BR-FUND-01 R2；BR-FUND-17 | 已归因 | 否 |
| 已失效 | 结算前失效，预估作废，余额未变 | rebate_status=VOID（display_status=INVALID） | 失效 | — |
| 已扣回 | 结算后失效，余额已被扣减（可致负） | rebate_status=CLAWED_BACK；流水 CLAWBACK。部分扣回时 rebate_status 仍为 CREDITED，display_status=CREDITED_PART_CLAWED | 扣回 | — |

**术语的通用文案键**（2026-11-19 编排裁定 D10-2122，`docs/changes/20261119-余额更正站内信与注销页文案.md` §2；00 §8 第 ① 类，只登记键名，文案仍以上表为准）：页面上单独作标签显示上表的词时取下列键，全站共用，不在各页面的命名空间下另设同义键——「可提现余额」`term.withdrawable`、「预估收益」`term.estimated`、「待抵扣」`term.negative`；三键都属资金术语键（BR-TEXT-12 细则）。说明句里出现这些词的（如 `deletion.funds.desc`、`deletion.negative.desc`）仍用各自的键。首个用处是注销页资金区（BR-TEXT-14 表 C 注销页各行）。

**「入账」「已入账」「已到账」与原方案 A 的关系**（C-02 负责人选「要改」，新口径取代方案 A）：
- 原方案 A 订单侧「已入账」「待入账」「已收货，等待入账」「确认收货满 N 天后入账」作废：订单结算后的状态词改为「已结算」，结算前一律用「预估」；「待入账」不再作为用户侧金额或状态名。
- 「入账」保留为动作词，只描述「已结算金额计入可提现余额」这一动作（如「售后处理中，入账暂停」、流水名「自购返利入账」），不得单独作状态名；「已入账」不再出现在用户侧状态、金额名与推送标题中，后台与报表仍用 CREDITED「已入账」口径（BR-TEXT-21）。
- 提现侧「已到账」沿用原方案 A 的含义（仅指 PAID_API / PAID_MANUAL），不改为「提现成功」；「返利到账」仍禁用，避免订单与提现同词异义。
- 不设「待结算」「结算中」中间态名：负责人要求结算前一律称「预估」，已收货订单只用说明性短语「已收货，等待联盟结算」（BR-TEXT-02）与「预计 {月份} 结算」（BR-TEXT-04，月份为预计结算月份）表达进度，金额仍叫「预估返」；这两个词继续列在 BR-TEXT-13 禁用词中。

**花卷云口径对照**（只作对照，字段与编码按 D19 不沿用）：预估佣金 ↔ 预估返 / 预估推广收益 / 预估收益（用户侧不出现「佣金」）；结算佣金 ↔ 已结算金额（实返 / 推广收益）；结算状态「未结」↔ 结算前（ESTIMATED、WAITING，用户侧「预估」），「已结」↔ 已结算（CREDITED），「已失效」↔ 已失效（VOID）或已扣回（CLAWED_BACK）。

**钱包汇总口径**（`GET /v1/wallet/summary`，单一余额（拍板第二批 §8 ADD-06）；字段定义与计算只由 BR-FUND-18 维护，本条只定文案）：钱包只显示一组数——可提现余额、待抵扣（为负时）、冻结中、预估收益、已提现；不分「自购返利 / 推广收益」两栏，收入来源在余额流水按类型显示（BR-TEXT-19）。
- 可提现余额 ¥{withdrawable_fen}；negative_fen > 0 时另显示「待抵扣 ¥{negative_fen}」，提现按钮置灰（BR-WDR-05）。冻结中 ¥{frozen_fen}。提现总开关关闭（`withdraw_enabled=false`，BR-WDR-17）时余额照常显示，提现按钮置灰并显示 error.30306 的文案（BR-TEXT-14 表 A），与提交提现得到 30306 时同一句，不另设文案键（2026-10-03，功能对照 G-73）。风控冻结（提现返回 30303 account_frozen）时提现按钮不置灰，点了提示原因（BR-WDR-05 细则「冻结时的【提现】按钮」，负责人 2026-10-06 确认）。
- 风控冻结（risk_state=frozen）与提现冻结记录（withdraw_holds，BR-WDR-05）不改变余额、不计入冻结中，只在钱包顶部显示「提现已暂停：{reason}」；reason 在风控冻结时取 risk_reason.&lt;category>（BR-TEXT-23 细则，和站内信、账号状态页同一句），提现冻结记录用哪一句还没有定（钱包规格 §7）；都不得写风控规则细节；下发字段由 BR-WDR-05 定义。
- 预估：显示「预估收益 ¥{estimated_total_fen}」；预估合计 estimated_total_fen = 该用户全部受益角色结算前份额（BR-FUND-18：estimated_fen + pending_credit_fen，不含定金阶段与未归因订单），由服务端返回合计值，客户端不相加；注「按联盟最新预估计算，以联盟结算金额为准」。
- 预估下附进度行（只作说明，不是独立状态）：「其中已收货 ¥{pending_credit_fen}」；服务端返回 next_credit_period 时另起一项「最早预计 {月份} 结算」（取值按 BR-FUND-18 与 BR-FUND-04 ⑪，是各订单预计结算月份里最早的一个，所以标签用「最早预计」；与「其中已收货」分成两项，不写成「其中已收货 ¥x，预计 x 月结算」一句，那样读起来像已收货金额全部在该月结算；2026-10-05 修正，docs/changes/20261005-比价说明与界面默认项.md §3.1），credit_overdue=true 时附「入账核对中」，未返回时不显示月份；pending_credit_paused_fen > 0 时另附「其中 ¥{pending_credit_paused_fen} 暂缓入账」，不说明是维权还是 hold。保留「其中已收货」分项的理由：告诉用户哪部分会进入下一次联盟月结，金额名仍为「预估」。
- 已提现 ¥{withdrawn_fen}（BR-FUND-18：Σ 该用户 PAID_API / PAID_MANUAL 提现单 amount_fen）；提现记录中逐单展示到账金额 {net}：已到账的单标「实际到账」，审核中、打款中的单标「预计到账」（负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §1；键见 BR-TEXT-14 表 C withdraw_detail.net.*）。
- 不显示累计收益（2026-10-03，功能对照 G-37；按功能对照 Q-11 默认 B，负责人 2026-10-03 未回答、按现状，2026-10-06 随整批确认按此执行，`docs/changes/20261003-拍板第三批.md` §4）：钱包不显示「累计已到账收益」「累计收益」「历史总收益」一类的累计总额，也不为此加字段（BR-FUND-18 不变）。用户问到时客服按 BR-TEXT-18 细则的统一答复回答。负责人改选显示时，口径要另写进 08 资金主题（只计返利、分享、邀请分佣的入账以及售后扣回与结算补差，不计坏账核销；人工调账计不计由负责人定），再加字段与词条，不能直接拿后台月末核对的累计入账净额（BR-FUND-23 的 X1，含坏账核销）当用户收益。

例：用户 A 有 3 笔自购订单：(PAID, ESTIMATED) 预估 ¥2.5、(RECEIVED, WAITING) 预估 ¥4（淘宝订单 10 月确认收货，联盟尚未返回结算时间，expected_credit_period=2026-11）、(RECEIVED, CREDITED) ¥6；无提现。接口返回 withdrawable_fen=600、estimated_total_fen=650、pending_credit_fen=400、estimated_fen=250、next_credit_period=2026-11、withdrawn_fen=0 → 钱包显示「可提现余额 ¥6｜预估收益 ¥6.5（其中已收货 ¥4｜最早预计 11 月结算）｜已提现 ¥0」。用户问「返利到账了吗」，客服回答：「¥6 已结算，可提现；另有预估收益 ¥6.5，其中已收货的 ¥4 预计 11 月结算，¥2.5 待确认收货」。

**收益看板文案**（2026-10-03，功能对照 G-11；统计口径只在 BR-FUND-25 维护，按功能对照 Q-10 默认、负责人 2026-10-06 确认，本条只定文案键，经字典下发，可改措辞、不可改含义）：

| 键 | 默认文案 | 用处 |
| --- | --- | --- |
| earnings.title | 收益看板 | 页面标题与入口文字 |
| earnings.section.self / .share / .referral | 自购返利 / 分享推广收益 / 邀请推广收益 | 三栏标题；不出现「团队」「下线」「二级」等词（BR-INV-20） |
| earnings.period.today / .yesterday / .this_month / .last_month | 今日 / 昨日 / 本月 / 上月 | 期间；邀请栏只有本月、上月 |
| earnings.metric.paid_count.name / .hint | 付款笔数 / 按付款时间统计，不含已失效和已扣回的订单 | 自购、分享两栏 |
| earnings.metric.est.name_self / .name_promo / .hint | 预估返 / 预估推广收益 / 结算前的估计值，以联盟结算金额为准 | 自购栏用 name_self，分享与邀请栏用 name_promo |
| earnings.metric.credited.name / .hint | 已结算 / 按入账日期统计；订单归属被更正时在更正当天冲减，之后的扣回与调整见余额流水 | 三栏；金额可为负数，按 BR-TEXT-10 带符号显示（BR-FUND-25 细则「已结算怎样聚合」） |
| earnings.referral.note | 邀请推广收益只显示本月与上月的合计 | 邀请栏下方说明 |
| earnings.referral.platform_note | 不分平台 | 带平台筛选时显示在邀请栏 |
| earnings.empty_hint（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；措辞取自设计稿） | {period}没有收益 | 接在统计时点那一行后面；当前筛选下各栏的付款笔数都为 0、金额都为 ¥0 时显示；{period} 取所选期间的 earnings.period.\* 文案（稿面例：本月没有收益；怎么归期看「统计说明」；2026-12-30 改，原写「还没有收益，下单并付款后会在这里统计」，选昨日、上月时说不通）；2026-12-06 起这一句下面加【去首页逛逛】，字与去处沿用 BR-TEXT-14 表 C `favorites.go_home`（负责人 2026-12-04 确认，App 界面二次改进稿 D-17） |
| earnings.as_of（2026-10-21，App 内高保真第 2 批定稿，画板 Earnings-v2；措辞取自画板） | 统计截至 {time} | 期间切换下方的统计时点一行，earnings.empty_hint 接在它后面（稿面例：统计截至今天 10:00）；{time} 取接口的 as_of，按 BR-TEXT-11 列表写法（今天 / 昨天带时刻） |
| earnings.view_orders（2026-12-06，App 界面二次改进稿 D-17，负责人 2026-12-04 确认；键名是代理补全的默认） | 查看订单 | 自购、分享两栏的栏头右侧文字入口；点了进订单页并带上当前的子 Tab（自购 / 分享）、月份与平台筛选，返回回到看板；所选期间是本月、上月时显示，今日、昨日不显示（订单页只能按月筛）；邀请栏不显示（看板不显示好友的订单，BR-INV-16、BR-INV-17）。从网页跳原生订单页并带筛选条件的跳转待平台仓（契约线）承接 |

金额按 BR-TEXT-10 格式化；笔数为 0、金额为 0 时照常显示 0 与「¥0」，不隐藏栏目；没有收益时也不换成整页空态，只加 earnings.empty_hint 一句（BR-FUND-25 细则「没有收益时」，负责人 2026-10-05）。看板不显示任何好友的昵称、订单或笔数（BR-INV-16、BR-INV-17）。

**后台 / 报表专用词**：「联盟结算佣金」（联盟月结付给平台的钱）只在后台与报表出现，BR-TEXT-13 按字段范围校验；「预估收益」用户侧与报表均可用，报表中须带口径编码（BR-TEXT-21）。

**负责人决定（C-02，变更记录 §3）**：用预估，结算后才用确定的表达，参考花卷云字段。原待决策的方案 A（订单侧「入账」、提现侧「到账」）与方案 B（订单侧「已到账」、提现改「提现成功」）均不再作为候选；本条按上述新口径取代方案 A，文案经 /v1/dict 下发。

**合稿修订**：钱包字段名以 BR-FUND-18 为准（数据口径归资金主题）：estimated_total_fen、pending_credit_fen、pending_credit_paused_fen、next_credit_period、credit_overdue、estimated_fen、withdrawn_fen、risk_paused_reason（next_credit_date 随月结改为 next_credit_period，新增预估合计 estimated_total_fen，拍板第二批 FUND-01）；本条曾用的 waiting_fen、waiting_paused_fen、next_due_date、due_overdue 已改名，含义不变；BR-FUND-18 已有 withdrawn_fen，钱包首页恢复展示「已提现」（C-19，代理已定）；「可提现」原写「等于 available_fen，可为负」，改为 withdrawable_fen 与「待抵扣」分列，与 BR-FUND-17、BR-FUND-18 一致；「预估中」原写「PAID 订单 rebate_min_fen 取下限」，改为 BR-FUND-18 的 estimated_fen，2026-09-30 随 C-02 再改为「预估返 / 预估推广收益」合计（含原「待入账」部分）。按 C-01 默认处理，已由负责人确认 2026-09-30；C-02 按负责人决定（变更记录 §3），取代方案 A。

需同步修改的规划文档（2026-09-30 C-02 改写；2026-10-01 已随拍板第二批同步）：08 README §1.2 用户话术索引（「已收货，等待入账 / 待入账」「预计 MM-DD 入账」「已入账」行改为本表口径，末段禁用词示例删去「预估收益」「已结算」）；规划/04 §1 术语表「预估返、待入账、已入账、已到账…」行（改为「预估返、预估推广收益、已结算、已到账…」）；规划/04 §6.4 `GET /v1/wallet/summary` 预估合计与预计入账周期字段（随 BR-FUND-18）、`GET /v1/earnings/summary`「预估、待入账、已入账」改为「预估、已结算」；规划/01 §4.1 底部 Tab「我的」行「待入账（BR-FUND-18）」、§4.2 Wallet 页清单「待入账」、§5 J1 第 6 步「预计入账日 → 到期入账 → 推送返利已入账」、J4 订单页文案行、J6 第 1 步钱包、F-WDR-01「待入账」、F-MSG-02「已入账（每日汇总）」；规划/10 AC-S2-33 钱包断言文案；08 §14 C-02 行与 §14.4 第 7 项（改为按负责人决定，取代方案 A）及 §14 BR-FUND-17、BR-WDR-25 行中「C-02 默认方案 A」表述；BR-FUND-17 派生表示意文案（WAITING、CREDITED）与 BR-FUND-18 钱包字段（预估合计、预计入账周期）。

#### BR-TEXT-02 细则 · 订单状态用户文案映射

- 状态：默认假设
- 默认值：状态粒度与文案沿用 规划/04 §2.3（已定），状态名按 BR-FUND-01 双状态换算，用户可见状态取 BR-FUND-17 派生的 display_status（派生顺序归资金主题，本条只定文案）；订单侧用词随 BR-TEXT-01（C-02 负责人决定：结算前称「预估」，结算后称「已结算」，2026-09-30 取代原方案 A 的「到账→入账」）；share 单用「推广收益」前缀、直推分佣不进订单列表（J7）、按钮合并规则、未知编码「状态更新中」、share 跨商品隐去标题为本条新补默认。
- 决策人：负责人
- 依赖平台能力：share 单是否会归入非分享商品（跨商品归因）取决于各平台推广位归因规则（规划/09 订单归属项，待实测）；预售单定金阶段的付款金额与定金时间取决于各平台订单字段（CAP-TB-07、CAP-JD-07、CAP-PDD-07，2026-10-03 功能对照 G-63）
- 取代：
  - PRD修订_后端功能规划 3.2：「按 union_status + rebate_status 组合映射（PAID+ESTIMATED 等）」（双状态按 BR-FUND-01 采纳，字段名以 platform_status + rebate_status 为准；本条改为按派生的 display_status 映射文案）
  - 本条原方案 A 文案（2026-09-30 随 C-02、D11 取代）：PAID hint「确认收货满 {wait_days} 天后入账」；WAITING「已收货，等待入账」+「预计 {expected_credit_date} 入账」；CREDITED「已入账」；CREDITED_PART_CLAWED「已入账（部分扣回 {z}）」；RIGHTS_PENDING hint「售后结束后重新计算入账日」；时间线「预计入账 {expected_credit_date} → 入账 {credited_at}」
  - 本条映射表原 WAITING_SETTLE 行：「WAITING，入账基数低于 settle.daily_min_fen 且结算额未记录 → 已收货，等待联盟结算后入账」（月结口径下停用，BR-FUND-17 第 11 行；拍板第二批 FUND-01）
  - 本条 2026-09-30 月结初稿文案：WAITING hint「预计随 {platform_name} {credit_period} 联盟结算后入账」、时间线「预计随 {platform_name} {credit_period} 联盟结算」（credit_period 为确认收货月）（负责人 2026-09-30 补充，变更记录 §10：改为预计结算月份「预计 {credit_period} 结算」）
  - PRD v2.1 §9.3：「PRESALE_DEPOSIT、RIGHTS_PROTECTING、PLATFORM_SETTLED 状态名」（分别映射 platform_status=DEPOSIT_PAID、display_status=RIGHTS_PENDING、platform_status=SETTLED；原映射「DEPOSIT_PAID、RECEIVED+维权提示、SETTLED」按 C-01 改写）
  - 本条映射表「对应双状态」列 2026-10-03 前写法：REVIEWING「ESTIMATED 或 WAITING，hold=true」；NO_REBATE「或 CREDITED 且无入账凭证（B_credit=0）」（随 BR-FUND-17 第 3 行改按 booked_base_fen 判定、补「查看者本人份额暂缓」说明同步；只改阅读列，文案不变）（2026-10-03 资金规则对齐（负责人批准），方案 §6.6，同-13）
  - 本条映射表 PAID 行 2026-11-05 前写法：金额行「预估返 ¥x 或 ¥a–¥b」，附加说明「……；比价风险提示按 BR-TEXT-03」（比价区间作废；比价订单标识不是 hint、不限于 PAID，改在表后「比价订单标识」一段，docs/changes/20261105-返利按接口实际金额展示.md）
- 来源：规划/04 §2.3、§4.1、§8.3；规划/01 §5 J4、J7 第 5 条、J8、F-ORD-07；PRD修订_后端功能规划 2.5、3.2；PRD v2.1 §9.3；docs/changes/20260930-拍板第一批.md §3（C-02、D11 行）；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md（OPS-01、AI-02）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**映射表**（C-02 负责人决定后的文案，术语见 BR-TEXT-01）

| display_status（BR-FUND-17 派生） | 对应双状态（BR-FUND-01） | 状态文案 | 金额行（自购） | 附加说明（字典 hint） | 状态固有按钮 |
| --- | --- | --- | --- | --- | --- |
| DEPOSIT_PAID | (DEPOSIT_PAID, ESTIMATED) | 已付定金 | 不显示金额 | 尾款付清后计算返利 | — |
| PAID | (PAID, ESTIMATED) | 已付款，返利待确认 | 预估返 ¥x（2026-11-05 起只有单一金额，原「或 ¥a–¥b」作废） | 确认收货后随联盟月度结算入账（BR-TEXT-04） | — |
| WAITING | (RECEIVED 或 SETTLED, WAITING) | 已收货，等待联盟结算 | 预估返 ¥x | 预计 {credit_period} 结算（BR-TEXT-04；credit_period 为预计结算月份，expected_credit_period 为 null 时不显示） | — |
| CREDITING | WAITING，该平台 credit.enabled=off 或 credit_overdue=true（BR-FUND-17 第 10、12 行，BR-FUND-04 ⑪；原按 expected_credit_date 早于今天） | 入账核对中 | 预估返 ¥x | 如有疑问请联系客服（BR-TEXT-03）；后面带文字入口【联系客服】，字与去处同失效原因 action=CONTACT_CS 的【联系客服】（BR-TEXT-05；2026-12-06，负责人 2026-12-04 确认，App 界面二次改进稿 D-18） | — |
| RIGHTS_PENDING | ESTIMATED 或 WAITING，rights_pending=true | 售后处理中，入账暂停 | 预估返 ¥x | 售后结束后按结果处理（BR-TEXT-03） | — |
| REVIEWING | ESTIMATED 或 WAITING，hold=true；或 CREDITED 而查看者本人在该单的份额暂缓、尚未入账（BR-FUND-17 派生表下方「查看者本人份额暂缓」，2026-10-03） | 入账核对中 | 预估返 ¥x | 如有疑问请联系客服，后面带文字入口【联系客服】（同本表 CREDITING 行，D-18）；不显示 hold 原因与预计结算月份（BR-TEXT-03） | — |
| NO_REBATE | ESTIMATED / WAITING 且 B_est=0，或 CREDITED 且 booked_base_fen = 0（BR-FUND-17 第 3 行） | 本单无返利 | 不显示金额 | —（被平台判为比价订单时显示比价说明，BR-TEXT-03「比价无返利」，2026-10-03） | — |
| CREDITED | (RECEIVED 或 SETTLED, CREDITED)，无 CLAWBACK | 已结算 | 实返 ¥y（含结算补差） | 差额行（BR-TEXT-03） | 去提现 |
| CREDITED_PART_CLAWED | CREDITED 且存在 CLAWBACK（部分扣回，含入账后部分退款） | 已结算（部分扣回 {z}） | 实返 ¥y | 差额行（BR-TEXT-03） | 去提现 |
| INVALID | (任意, VOID) | 已失效 | 返利 ¥0 | 原因标题 + 说明（BR-TEXT-05，仅 void 类） | —（按钮只来自 reason.action，如 BLACKLIST→去申诉，PUNISH/OTHER→联系客服） |
| CLAWED_BACK | (任意, CLAWED_BACK) | 已扣回 | 扣回 -¥z | 原因 + 「已从余额扣除」 | 查看流水 |
| 未知编码 | — | 状态更新中 | 不显示 | 请稍后查看 | — |

各行的判定条件与先后顺序只由 BR-FUND-17 派生表维护，上表「对应双状态」列仅供阅读；两处不一致时以 BR-FUND-17 为准，本表只维护文案列。原 规划/04 的 RECEIVED 行对应 WAITING、CREDITED 与 SETTLED 两行合并为 CREDITED（平台是否已结算不影响用户文案）。用户侧「已结算」指我方月结批次核对入账（rebate_status=CREDITED，BR-TEXT-01），不是 platform_status=SETTLED；平台已结算、我方尚未核对入账的订单仍按其 display_status 显示「预估返」。WAITING、CREDITING 的派生条件（原按 expected_credit_date）随 BR-FUND-04 月结改写由 BR-FUND-17 调整，本表只维护文案。

**金额字段**（服务端计算，客户端不推算，单位分）：
- 预估：est_rebate_fen（2026-11-05 起订单侧只用这一个单一金额，按接口返回的实际佣金，BR-CALC-16；原写「或 rebate_min_fen / rebate_max_fen」随比价区间作废，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md）。
- 实返 y = actual_fen = credited_fen + Σ 该子订单本账户 SETTLE_ADJUST 流水金额（带符号）− Σ 该子订单本账户 CLAWBACK 流水金额绝对值（display_status ∈ {CREDITED, CREDITED_PART_CLAWED} 时展示）。
- 扣回 z = clawback_fen = Σ 该子订单本账户 CLAWBACK 流水金额绝对值（含 sub_type=PART_REFUND 的部分扣回，BR-FUND-08）。

**比价订单标识**（订单列表加标识是负责人 2026-11-05 原话，订单详情按编排口径，docs/changes/20261105-返利按接口实际金额展示.md）：is_price_compare=true 的子订单在订单列表与订单详情另显示「比价订单」标识（`order.tag.price_compare`，显示规则见 BR-TEXT-03「比价订单」行，识别见 BR-CALC-16）；标识不是 display_status，不改上表的状态文案、金额行与按钮。

**share 单（分享者视角）**：状态文案同上；金额行「预估推广收益 ¥x」/「推广收益 ¥y」；不展示买家信息。子订单 product_key 与分享时 link_id 登记的商品不一致时，标题显示「好友购买的其他商品」，不展示标题、图片、SKU（服务端不下发这些字段，见下文「订单的检索范围与分享单的投影」；平台是否存在跨商品归因见 规划/09，待实测）。

**时间线**（详情页）：付款 {paid_at} → 收货 {received_at} → 预计 {credit_period} 结算（BR-TEXT-04，credit_period 为预计结算月份；expected_credit_period 为 null 时该节点只显示「联盟结算」）→ 已结算 {credited_at}；display_status 为 INVALID / CLAWED_BACK 时追加「失效 / 扣回 {time}」节点，CREDITED_PART_CLAWED 追加「部分扣回 {time}」节点；未发生的节点置灰；只有 CLAWED_BACK 与 CREDITED_PART_CLAWED 两种订单在节点下多写一行金额（2026-12-06，负责人 2026-12-04 确认，App 界面二次改进稿 D-16）：「已结算」节点下写「入账 {amount}」（BR-TEXT-14 表 C `order_status.timeline.credited`，金额为这笔订单当初入账的金额），「扣回 / 部分扣回」节点下写「扣回 {amount}」（`order_status.timeline.clawed_back`，金额为扣回金额，按 BR-TEXT-10 带负号，如「扣回 -¥4」）；打开「金额隐藏」时这两行的金额与其他金额一起显示「****」；两个金额取订单详情接口单独返回的字段（入账金额、扣回金额），字段待平台仓（契约线）承接，字段缺失时按 BR-TEXT-10 细则「金额缺失」处理；其他 display_status 的时间线不写金额；时间格式见 BR-TEXT-11。预售单（2026-10-03，功能对照 G-63）在最前面加「付定金 {deposit_paid_at}」节点，原「付款」节点改称「付尾款 {paid_at}」，其余不变；deposit_paid_at 取平台返回的定金支付时间（与 BR-ATTR-25 预售单 attr_at 同一来源），平台不返回时该节点只显示「付定金」、不带时间。非预售单没有这个节点。返利金额仍按上表 DEPOSIT_PAID 行不显示。

**预售单的付款金额**（2026-10-03，功能对照 G-63；默认写法，定稿等 CAP-TB-07、CAP-JD-07、CAP-PDD-07 的预售序列实测）：display_status=DEPOSIT_PAID 时，订单接口的实付金额字段 pay_amount_fen 取已付定金金额，列表与详情显示「已付定金 {amount}」（键 `order_list.deposit_amount`）；尾款付清后取实付总额，按普通订单显示。平台不返回定金金额时为 null，不显示金额，不把预售总价当成已付。尾款未付、订单失效的预售单（2026-12-06，负责人 2026-12-04 确认，App 界面二次改进稿 X-9，沿用定稿的口径）：实付金额取实际已付的定金金额，尾款不计入，详情按普通订单的「实付金额」一栏显示；平台不返回定金金额时同上，不显示金额。实测发现平台在定金阶段返回的是别的口径时，按实测改本段与 规划/04 §6.4 的说明。

**订单号的显示**（2026-10-03，功能对照 G-61；自购单完整、分享单脱敏按负责人 2026-10-03 已定，`docs/changes/20261003-拍板第三批.md` §2，本段只补格式）：
- 本人自购单（scope=self）：显示完整订单号 `order_no`，可复制；取用户在平台订单页看到的那个编号（有父单号的平台取父单号，否则取子单号），各平台的取值字段登记在 `specs/union/<platform>.md`。
- 分享单（scope=share）：只显示 `masked_order_no`，不可复制（不给复制按钮，长按也不出复制菜单）。脱敏在服务端完成，分享单的接口响应里不出现完整单号。格式按字符计（含「-」）：长度 ≥ 10 时保留前 4 位与末 2 位，中间不论多少位都换成 4 个「*」；长度 < 10 时只保留末 2 位，前面换成 4 个「*」。例：`3712345678901234567` → `3712****67`；`251003-123456789012345` → `2510****45`；`12345678` → `****78`。
- 为什么末尾只留 2 位：部分平台的订单号尾号可能对应买家账号（BR-ATTR-26 的淘宝订单号尾号维度，待 CAP-TB-07、09 U-42 验证），分享单的下单人是别人，多露尾号可能让分享者把几笔订单关联到同一个买家；保留前 4 位与末 2 位已够分享者与客服对照是哪一笔。
- 发给上级的通知与流水不含任何订单号（BR-TEXT-09、BR-TEXT-19）；任何接口都不向邀请人返回好友的订单号。

**订单列表的状态分组与查找**（2026-10-03，功能对照 G-60）：订单列表（自购、分享两个子 Tab 各自）顶部有状态分组 Tab，默认「全部」；另有平台筛选、按月份筛选与搜索框。分组由服务端按 display_status 归组，客户端只传分组名：

| status_group | 分组名（字典 order_status_group.&lt;group>） | 包含的 display_status |
| --- | --- | --- |
| all | 全部 | 全部，含未知编码 |
| estimating | 预估中 | DEPOSIT_PAID、PAID、WAITING、CREDITING、RIGHTS_PENDING、REVIEWING |
| credited | 已结算 | CREDITED、CREDITED_PART_CLAWED |
| no_rebate | 无返利 | NO_REBATE、INVALID、CLAWED_BACK |

- 分组名不用「待结算」「结算中」（BR-TEXT-13），「已结算」与 BR-TEXT-01 同义；「无返利」指这笔订单没有或不再有返利（含结算前失效与结算后扣回，各单的状态文案仍按上表映射）。未知编码只出现在「全部」。
- 平台筛选：单选一个平台，只作用于当前子 Tab。
- 按月份：按付款时间（+08:00）的年月筛选；只能选可查范围以内的月份（BR-ID-30 细则「订单类记录」的 earliest_visible_date）。
- 搜索：自购单里，输入内容与某笔订单的父单号或子单号完全相同时按单号精确命中，否则按标题包含匹配；分享单只按标题匹配，不按单号匹配。检索范围、单号与标题怎样匹配、分享单返回哪些字段，按下一段「订单的检索范围与分享单的投影」，AI 助手查订单用同一套。
- 筛选条件可以叠加；切换子 Tab 时分组回到「全部」，其余条件清空。

**订单的检索范围与分享单的投影**（2026-10-03 第 4 批第 1 轮评审后补，按编排会话裁定；原来只写在订单列表的搜索里，AI 助手的订单类工具仍能按单号命中分享单、按真实标题匹配好友买的其他商品，等于绕过了上一段。本段是唯一维护处：订单列表的搜索与筛选、订单详情、AI 助手的 `list_my_orders` 与 `explain_order`（BR-AI-07），以及以后新增的任何订单检索入口，都按本段；BR-ATTR-10、BR-AI-07 只引用）：
- 范围：只在当前账号名下的订单里查，即 `GET /v1/orders` 的 scope=self（本人自购）与 scope=share（本人分享）可见的子订单；不含未归因池、直推与间推分佣订单和其他用户的订单；可查范围按 BR-ID-30 细则「订单类记录」。
- 按单号：只匹配本人自购单，输入与父单号或子单号完全相同才算命中。分享单不参与任何按单号的匹配：完整单号、脱敏号、单号片段都不命中。
- 按标题：自购单按商品标题做不区分大小写的包含匹配；分享单只按分享者看得到的标题匹配，实购商品与分享商品不一致的子订单（is_other_product=true）不参与标题匹配。
- 返回的投影：分享单在任何出口（列表、详情、AI 助手的 order_status 卡片与工具返回给模型的内容）都只给分享者可见的字段。订单号只有 masked_order_no（格式见上文「订单号的显示」），不出现完整单号；is_other_product=true 的子订单不下发标题、商品图、SKU 与 product_key（title、image_url 为 null，客户端显示「好友购买的其他商品」，键 `order_list.other_product`）；不下发购买者的任何信息。这些字段在服务端裁掉，不靠客户端隐藏。
- 查不到与不存在不区分：按上面的规则匹配不到的单号或关键词（包括它其实属于本人的分享单），与不存在的单号得到完全相同的结果：订单列表返回空结果；`explain_order` 返回 NOT_TRACKED 与找回入口（2026-12-18 起改为指向「订单帮助」，00 D14，下面的例子同样；BR-AI-07 细则判定规则第 3 条）；`list_my_orders` 不返回该笔。
- 找回（`POST /v1/orders/claims`）是用户自己提交单号与付款日期的申请，不是检索，校验顺序与结论只按 BR-ATTR-17；其中分享单不论申请人是不是分享者，都按不存在处理（与不存在的单号得到同一个错误码与文案、同样计入失败次数，排在付款日期、状态、归属等判断之前，父单号与多子单相同），规则只在 BR-ATTR-17 细则「分享单按不存在处理」（2026-10-03 第 4 批第 2 轮评审后改，原写「不在本段范围」；2026-10-04 第 3 轮评审后由本人的分享单扩到所有分享单）。
- 例：U1 分享商品 X，好友经分享链接买了 X（分享单 O1，单号 3712345678901234567）和另一件商品 Y（分享单 O2，is_other_product=true，Y 的标题含「牙刷」）。U1 在分享子 Tab 搜 `3712345678901234567` → 空结果；搜「牙刷」→ 空结果；搜 X 的标题词 → 命中 O1，单号显示 `3712****67`。U1 问 AI「帮我查淘宝订单 3712345678901234567」→ `explain_order` 返回 NOT_TRACKED，和随便编一个格式正确的单号得到的响应相同；问「上周有没有买牙刷」→ `list_my_orders(keyword=牙刷)` 不返回 O2；问「上周的订单」→ 返回 O1、O2 两张卡，O2 的 title 为 null（卡片显示「好友购买的其他商品」），两张卡与工具返回的内容里都没有完整单号。

**详情页的「查看商品」**（2026-10-03，功能对照 G-62）：订单详情的商品信息区可以点击（入口文字 `order_detail.view_product`「查看商品」），打开该商品的原生详情页（ProductDetail），之后与其他入口进入详情页相同：显示当前价格与预估返利，用户点购买才经 open 转链，是一次新的点击与新的归因（BR-ATTR-05、BR-ATTR-08），不沿用这笔订单的任何链接或归因。
- 显示条件：订单接口返回的 product_key 不为空；本人自购单，或商品与分享时一致的分享单（is_other_product=false）。分享单的实购商品与分享商品不一致（is_other_product=true）时不显示，避免露出好友买了什么；直推、间推分佣的订单本来就不出现在订单列表（上文）。
- 不占详情页底部「最多 2 个按钮」的名额，也不改变按钮规则。
- 商品已下架或信息失效时按详情页现有规则处理（BR-PRICE-14、BR-PROD-05），不在订单页预先判断。

例（2026-11-05 改，原例为区间 320–450 分，随比价区间作废）：子订单 (PAID, ESTIMATED)，预估 450 分 → 列表「已付款，返利待确认｜预估返 ¥4.5」；10 月收货后 (RECEIVED, WAITING)、预估 450 分、联盟尚未返回结算时间、expected_credit_period=2026-11 → 「已收货，等待联盟结算｜预估返 ¥4.5｜预计 11 月结算」；月结批次核对入账后 → 「已结算｜实返 ¥4.5」。(SETTLED, CLAWED_BACK) + PUNISH → 按钮「联系客服」（主）+「查看流水」。

**边界**：部分退款不改变 rebate_status（BR-FUND-01 R7 / R9），入账前只改金额与差额行，入账后写 CLAWBACK（sub_type=PART_REFUND）使 display_status 变为 CREDITED_PART_CLAWED；hold、维权中不是 rebate_status，而是 display_status 的派生条件（REVIEWING、RIGHTS_PENDING），提示文案按 BR-TEXT-03。

按 C-01 默认处理，已由负责人确认 2026-09-30；入账后部分退款按 C-16，已由负责人 2026-10-03 确认默认（资金规则对齐决-04）。

需同步修改的规划文档（2026-09-30 C-02 / D11 改写；规划各处 2026-10-01 已随拍板第二批同步，契约字典里各订单状态的名称与 hint 键还没登记）：规划/01 §5 J4「已收货，等待入账（附预计入账日）→ 已入账」改为「已收货，等待联盟结算（附预计入账周期）→ 已结算」；规划/04 §2.3 `display_status` 行说明「订单侧一律「入账」口径，BR-TEXT-01 方案 A」改为按 BR-TEXT-01 C-02 口径；/v1/dict 字典键 order_status.PAID（hint）、.WAITING、.CREDITED、.CREDITED_PART_CLAWED、.RIGHTS_PENDING（hint）文案（契约建立时写入 contracts/texts.default.json）；规划/04 §6.4 `GET /v1/orders/{order_id}` 与 §8.3 `order_status` 卡片的 `expected_credit_date` 字段（改为 expected_credit_period、credit_overdue，BR-FUND-04 ⑪）；规划/03 §7.4 order_status 卡片「预计入账日（expected_credit_date）」；规划/10 §3.4 状态覆盖表 WAITING、CREDITED 行对应用例与 AC-S2-01-TB / -JD、AC-S2-09、AC-S2-12-TB 中的文案断言。。2026-09-30 补充（变更记录 §10，预计结算月份）：/v1/dict order_status.WAITING hint 与时间线节点文案改为「预计 {credit_period} 结算」；规划/01 §5 J4「附预计入账日」改为「附预计结算月份」；规划/10 AC-S2-01-TB / -JD、AC-S2-12-TB 中 WAITING 文案断言改为「预计 11 月结算」一类（规划/01、规划/10 已于 2026-10-01 改）

#### BR-TEXT-03 细则 · 订单差额与异常提示

- 状态：默认假设
- 默认值：差额基准 = 首次分佣快照金额（2026-11-05 起订单金额都是按接口实际佣金的单一金额，原「区间取上限」不再适用）；阈值 1 分；入账前只对部分退款显示变化；原因取最近一次 diff 类 reason_code；hold 对用户只说「入账核对中」；is_price_compare=true 的订单显示「比价订单」标识。理由：01 J4 与 04 §2.3 要求显示差额原因但未定基准与阈值；以首次快照为基准使用户看到的预估与实返之差都有原因说明，减少客诉。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 本条原文案（2026-09-30 随 C-02、D11 取代）：维权中 hint「售后结束后重新计算入账日」、「隐藏预计入账日」；例 3「已入账（部分扣回 ¥4）」
  - 本条 2026-11-05 前写法（负责人 2026-11-05 改，docs/changes/20261105-返利按接口实际金额展示.md）：正文「首次预估为区间时取上限 rebate_max_fen」；表中「比价风险 ｜ display_status=PAID 且 rebate_basis=price_compare_risk ｜ 金额显示区间 ¥a–¥b，hint「如被判定为比价订单，返利按较低金额计算」」；优先级第 3 条「比价风险只在 display_status=PAID，可与部分退款（入账前）同时显示，部分退款行在上」；比价说明入口 ②「比价风险 hint」；例 2「PAID 区间 320–450 分（initial_est_fen=450）」
  - 本条 2026-11-26 前写法（负责人 2026-11-26 局部调整，docs/changes/20261126-同类实践对照补缺.md）：下文「比价说明文章可写的内容」末条的原句「弹窗、卡片与订单页的文案不写这些做法，只经「查看说明」进入文章」（仅就拼多多比价风险提示场景局部开出「一键比价收藏 + 纯本地冷却提醒」唯一轻交互入口，其余避免做法与订单页文案仍不写；同步局部取代 规划/01 F-PROD-12 ⑨「收藏不触发任何提醒」在此场景的限制）
  - 本条 2026-12-09 前写法（负责人 2026-12-09 定 D-33 拼多多比价整支去掉，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：「比价说明入口」末句「④ 下单前的比价无返利弹窗（BR-PRICE-08 细则「无返利原因」）有同一入口，文案键 no_rebate.price_compare.help（BR-TEXT-14 表 C），打开同一篇文章，没有配置时同样不显示（2026-10-05）。」；「比价说明文章可写的内容」末条与其下四项原文如下，整段作废：
    - 弹窗、卡片与订单页的文案不写这些做法（原写「弹窗、卡片与订单页的文案不写这些做法，只经「查看说明」进入文章」），其余避免做法与订单页仍只经「查看说明」进入文章；不显示假设金额（BR-PRICE-07 细则「拼多多的比价预判」）。唯一允许的轻交互入口（负责人 2026-11-26 确认，`docs/changes/20261126-同类实践对照补缺.md`，局部取代本条 2026-10-05 原句「弹窗、卡片与订单页的文案不写这些做法」与 规划/01 F-PROD-12 ⑨「收藏不触发任何提醒」在此场景的限制）：M-公开阶段随收藏能力，在拼多多下单前的比价无返利弹窗里（依赖 CAP-PDD-04 通过且 `rebate.pdd.compare_precheck.enabled` 开启；入口位置与点击后的交互只在 BR-PRICE-08 细则「无返利原因」维护）提供「一键比价收藏 + 纯本地冷却提醒」入口（`pdd.compare_reminder.btn`，BR-TEXT-14 表 C）：
      1. **提醒间隔定位与配置**：默认提醒间隔为 **60 分钟**（配置键 `pdd.compare_reminder.delay_minutes`，经 `/v1/config.pdd_compare_reminder.delay_minutes` 下发，04 §10.1，不写死在客户端；本数值只在本条维护，其他规划文档只引用本条）。**须明确：这是凑狸的本机提醒间隔，不是平台官方说明建议的等待时长**（比价说明文章里仍须按上条引用平台官方说明原数并注明出处）。
      2. **非承诺文案底线**：入口、轻提示与本机通知文案全部取自 BR-TEXT-14 表 C `pdd.compare_reminder.*`，严禁暗示「等满该时长就能避开比价」或承诺「之后必有返利」，须明示「是否构成比价以平台判定为准」。
      3. **纯本地实现与零服务端提醒写入**：点击后复用既有收藏接口 `PUT /v1/me/favorites/{platform}/{product_key}` 收藏该商品，并仅在本机安排 1 次定时本地通知——**不写入任何服务端提醒/订阅表、不调用 `watch` 模块**（服务端降价提醒仍属 P1 BR-WATCH-01，MVP 不建提醒表，BR-WATCH-19）；点击本机通知回到 App 时打开该商品的 `ProductDetail`：通知带来的 route 属于启动参数直接带来的 route，按 `deeplink` 入口校验（规划/03 §4.4、BR-ID-10 细则「路由入口矩阵」，`ProductDetail` 允许该入口）；之后在详情点购买的转链 `scene=detail`（本机提醒不是服务端推送，不记为 `push`；也不走 P1 的 `watch_alert`），两者同属自购推广位，归因不变（规划/04 §2.2）。
      4. **权限、开关与清理**：系统通知权限按 规划/03 §4.9 处理，未授权或被拒时收藏照常成功并提示 `pdd.compare_reminder.no_perm`；该通知是用户当次主动触发的单次本机定时通知，不受服务端「服务类推送」开关（`/v1/me/notification-settings` 的 service 推送开关，规划/04 §6.1）关闭影响；用户取消该商品收藏，或发生退登、切号、本机会话条目损坏（规划/03 §4.2）、撤回隐私同意、账号注销时，必须立即取消已排程的本机通知（`SessionCleaner`，03 §4.2）；鸿蒙端本机定时提醒的权限与条数上限在 规划/09 U-95 核对通过前不向鸿蒙用户承诺必然弹出（未核对或拒权时按仅收藏降级）。验收见 规划/10 AC-S1-194。
- 来源：规划/01 §5 J4；规划/04 §2.3、§4.1 O5/O7/O10/O11；PRD修订_后端功能规划 2.6（入账金额、失效与扣回）、3.2；PRD v2.1 §9.3 RIGHTS_PROTECTING；docs/changes/20260930-拍板第一批.md §3（C-02、D11 行）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

| 情形 | 判定（服务端） | 提示 |
| --- | --- | --- |
| 部分退款（入账前） | rebate_status ∈ {ESTIMATED, WAITING} 且 refunded_quantity > 0 | 叠加「部分退款，返利按剩余金额计算：预估返 ¥{initial} → ¥{current}」 |
| 实返 ≠ 首次预估（含入账后部分退款） | rebate_status=CREDITED 且 abs(diff) ≥ 1 | 叠加「比预估少 ¥2.1：{reason.title}」或「比预估多 ¥0.5：{reason.title}」；存在 sub_type=PART_REFUND 的 CLAWBACK（入账后 refunded_quantity 大于入账时快照 refunded_quantity_at_credit）时原因取 PART_REFUND |
| 维权中 | display_status=RIGHTS_PENDING（rights_pending=true，BR-FUND-06） | 状态文案「售后处理中，入账暂停」+ hint「售后结束后按结果处理」（退款成功的不会入账，不说一定入账，BR-FUND-07），隐藏预计入账周期 |
| hold | display_status=REVIEWING（hold=true，BR-FUND-06） | 状态文案「入账核对中」+ hint「如有疑问请联系客服」，hint 后面带文字入口【联系客服】（BR-TEXT-02 映射表，2026-12-06 D-18），不显示 hold 原因与预计入账周期 |
| 入账延迟 | display_status=CREDITING（WAITING 且 credit_overdue=true，BR-FUND-04 ⑪；派生条件见 BR-FUND-17） | 状态文案「入账核对中」+ hint「如有疑问请联系客服」，hint 后面带文字入口【联系客服】（同上一行，2026-12-06 D-18） |
| 比价订单（2026-11-05 取代「比价风险」行，负责人 2026-11-05） | orders.is_price_compare=true（只按联盟订单接口字段识别，BR-CALC-16；字段未核实的平台为空、不显示），任一 display_status | 订单列表与订单详情显示「比价订单」标识（`order.tag.price_compare`，BR-TEXT-14 表 C）；金额与状态 hint 照常按 display_status 与接口返回的实际佣金显示（BR-TEXT-02），不显示区间，不加「按较低金额计算」一类假设说明；标识随订单同步更新，见 BR-CALC-16 细则「识别」。归属：订单列表加标识是负责人 2026-11-05 原话，订单详情按编排口径，显示范围与并列规则（优先级第 3 条、比价说明入口 ②）是代理补全的默认；AI 助手的订单卡、推送与站内信不显示该标识（2026-11-05，代理补全的默认） |
| 比价无返利（2026-10-03，功能对照 G-09） | display_status=NO_REBATE 且 orders.is_price_compare=true | 状态文案仍为「本单无返利」，hint 用 order.price_compare.hint「这笔订单被平台判为比价订单，没有返利」 |

**优先级**：
1. hold、维权中、入账延迟是互斥的 display_status，按 BR-FUND-17 派生顺序只取一个（hold → 维权中 → 入账延迟）；hold 与维权同时存在时显示「入账核对中」。
2. 入账后部分退款与实返 ≠ 首次预估不分两行，只显示差额行，原因 PART_REFUND。
3. 「比价订单」标识不占提示行，与状态文案、差额行、部分退款行及「比价无返利」hint 可以同时出现，不受本节其余各条的取舍影响（代理补全的默认，2026-11-05；取代原「比价风险只在 display_status=PAID，可与部分退款（入账前）同时显示，部分退款行在上」）。
4. diff 由多次调整叠加时只显示净差额与最近一个原因；diff = 0 不显示。

**比价说明入口**（2026-10-03，功能对照 G-09）：下列三处加文字入口「查看说明」，打开 /v1/config.help_links.price_compare 配置的帮助文章（规划/04 §10.1）；没有配置时不显示入口，不影响其余文案。① 差额行的原因为 PRICE_COMPARE（行尾）；② 「比价订单」标识（2026-11-05 取代原「比价风险 hint」，放在订单详情的标识旁，代理补全的默认）；③ 比价无返利 hint（行尾）。同一订单详情页只出一个「查看说明」：有 ① 或 ③ 时入口跟在该行行尾，标识旁不再出；两者都没有时才挂在「比价订单」标识旁（②）；订单列表的标识不带入口（2026-11-05，代理补全的默认）。2026-11-26 起（`docs/changes/20261126-同类实践对照补缺.md`）：订单详情点该入口时先弹出本机行内轻弹窗直显简明规则摘要（文案取 BR-TEXT-14 表 C `order_detail.price_compare.summary_title` / `.summary_body`，**只解释什么是比价订单、为何返利变少或没有，严禁写入下方三类避免做法**），再于弹窗内提供【查看完整说明】（`order_detail.price_compare.view_article`）跳转 `/v1/config.help_links.price_compare` 完整帮助文章；外层入口显隐仍严格沿用现行条件（未配置帮助文章时不显示入口）。「查看说明」不占详情页的按钮位（BR-TEXT-02 的「最多 2 个按钮」不变）。is_price_compare 的判定字段按 BR-CALC-16（淘宝待 CAP-TB-04，拼多多待 CAP-PDD-04）；字段没有验证通过的平台该值为空，② ③ 不出现。原 ④（下单前比价无返利弹窗里的同一入口，2026-10-05）2026-12-09 作废：拼多多下单前不再做比价预判、不出这个弹窗（负责人 2026-12-09 定 D-33，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；原文见本条「取代」），`no_rebate.price_compare.help` 保留不用；比价说明只从订单侧 ①②③ 进入。

比价说明文章可写的内容（负责人 2026-10-05 确认，docs/changes/20261005-比价说明与界面默认项.md §1；取代 2026-10-03 的「不写等待时长之类的规避办法」）：

- 解释什么是比价订单、为什么返利会变少或没有。
- 可以转述拼多多官方比价说明里公开的避免做法，只限三类：先收藏、过一段时间再从凑狸进入购买；把凑狸生成的下单链接发给家人或好友下单（【分享赚】没开放时不写这一类，App 里没有地方生成这样的链接）；在凑狸里搜索或粘贴链接后下单。
- 写法：用自己的话转述，注明出处是平台官方说明，不照抄平台原文；具体等待时长只能写成「平台官方说明建议约 x 小时」这种归属于平台的说法，x 取写稿时平台官方说明的原数，平台改了随之改，不写成凑狸的承诺或保证；必须保留「是否构成比价以平台判定为准」一句；不承诺照做就一定有返利。写到发给家人或好友下单时，不另承诺这笔订单的返利归谁、有多少，归属只按 BR-ATTR-10。
- 淘宝没有对应的公开说明，不写淘宝的避免做法；淘宝下单前按 BR-PRICE-07 显示接口金额（2026-11-05 起不出区间，原写「淘宝比价仍按 BR-PRICE-07 的区间展示」）。
- 不出现 BR-TEXT-13 的其他禁用词；「比价」二字在这篇文章里按 BR-TEXT-13 放行。
- 弹窗、卡片与订单页的文案不写这些做法，只经「查看说明」进入文章；不显示假设金额（拼多多下单前不做比价预判，BR-PRICE-07）。2026-11-26 在拼多多下单前比价无返利弹窗里开的唯一轻交互入口「一键比价收藏 + 纯本地冷却提醒」（`pdd.compare_reminder.*`）2026-12-09 随拼多多比价整支去掉作废（负责人 2026-12-09 定 D-33，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；原文移到本条「取代」）：提醒间隔的配置键 `pdd.compare_reminder.delay_minutes` 不再下发、键名不复用，验收 规划/10 AC-S1-194 作废；收藏不再有任何提醒例外（规划/01 F-PROD-12 ⑨）。

例 1：首次预估 520 分，入账时联盟按比价规则给出 310 分 → diff = -210 → 详情「实返 ¥3.1｜比预估少 ¥2.1：比价订单」。
例 2（2026-11-05 改，原例按 PAID 区间 320–450 分写，随比价区间作废）：PAID 时联盟返回的预估佣金对应 450 分（initial_est_fen=450），结算时联盟按比价规则降佣为 320 分，订单 is_price_compare=true → 列表与详情显示「比价订单」标识；入账后「实返 ¥3.2｜比预估少 ¥1.3：比价订单」。
例 3：入账 800 分后买家退 1 件（共 2 件），写 CLAWBACK（sub_type=PART_REFUND）400 分（BR-FUND-08）→ display_status=CREDITED_PART_CLAWED →「已结算（部分扣回 ¥4）｜实返 ¥4｜比预估少 ¥4：部分退款」。

合稿修订：维权中、入账延迟原为本条自定的叠加提示（hold 只在过期后以「入账核对中」出现），现改为 BR-FUND-17 派生的 display_status，hold 在入账前任何阶段即显示「入账核对中」；例 3 原写负向 SETTLE_ADJUST，改为 CLAWBACK。按 C-01 默认处理，已由负责人确认 2026-09-30；按 C-16 默认处理，已由负责人 2026-10-03 确认（资金规则对齐决-04）。

需同步修改的规划文档（2026-09-30 C-02 / D11 改写；2026-10-01 已同步）：规划/10 AC-S2-03（维权中 hint 断言「售后结束后随联盟结算入账」，2026-12-30 起改为「售后结束后按结果处理」）、AC-S2-09（「已结算（部分扣回 ¥4）」）；规划/01 §5 J4 差额与异常行无文案复述，不需改。

#### BR-TEXT-04 细则 · 预计结算月份口径

- 状态：已确认（拍板第二批 OPS-01、AI-02：按 9-30 决定显示预计结算月份，订单页、钱包与 Agent 订单卡同一口径，不写天数）
- 默认值：入账时点对用户只表达为预计结算月份「预计 {月份} 结算」，月份取服务端返回的 expected_credit_period（预计结算月份，按 BR-FUND-04 ⑪ 计算，唯一维护处；负责人 2026-09-30 补充：看联盟返回字段，一般次月结算上月确认收货的订单，变更记录 §10），本条只定展示，不显示确认收货月；不给具体日期、不写天数；拿不到收货时间的订单不进 WAITING（BR-FUND-02；G-14，负责人 2026-09-30 确认，变更记录 §2）；expected_credit_period 返回 null 的情形见 BR-FUND-04 ⑪。理由：负责人把入账改为跟随联盟月结、后台人工核对后批量结算（变更记录 §3 D11 行），按收货日推算的日期已不成立；各平台出账日与核对耗时未定（变更记录 §6「月结结算流程参数」），只给月份可避免对外承诺具体日期。
- 决策人：负责人
- 依赖平台能力：各平台订单接口是否返回联盟结算时间及其语义（是否即联盟向推广者结算的月份，决定预计结算月份以联盟为准的部分）、联盟结算周期与结算日、结算覆盖的订单范围（按确认收货月份还是其他口径），以及京东、拼多多订单接口是否返回确认收货时间（规划/09 订单同步与结算项，待实测）；淘宝收货时间字段同样待接口样例确认
- 取代：
  - 本条原口径（2026-09-30 随 D11、BR-FUND-04 月结改写取代）：「expected_credit_date 由服务端计算，以 YYYY-MM-DD 返回，页面「预计 {expected_credit_date} 入账」；wait_days_snapshot 在进入 WAITING 时写入；商品详情与 PAID 订单显示「确认收货满 {wait_days} 天后入账」」
  - 本条 2026-09-30 月结初稿：「已收货订单展示「预计随 {platform_name} {credit_period} 联盟结算后入账」，credit_period = 该单结算周期 settle_period（确认收货月）；{月份} 表示联盟结算周期（账期），不是出账或入账发生的月份」（负责人 2026-09-30 补充，变更记录 §10：显示预计结算月份，不显示收货月）
  - 规划/04 §2.3、规划/01 §5 J1 第 6 步：「预计到账日 = 收货日 + 15 天」
  - PRD修订_后端功能规划 3.2：「预计到账日 = credit_due_at」
  - PRD v2.1 §9.3：「预计入账日（收货日 + 观察期）」
  - 本条 2026-11-05 前写法：「商品详情与 display_status=PAID 的订单显示「确认收货后随联盟月度结算入账」」（负责人 2026-11-05 去掉商品详情）
- 来源：规划/04 §2.3、§4.1 O3/O6；规划/02 §5.2；规划/00 D11；PRD修订_后端功能规划 2.6、3.2；docs/changes/20260930-拍板第一批.md §3（D11、BR-FUND-04、G-16 行；C-02 行）；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-拍板第二批.md（OPS-01、AI-02）；docs/changes/20261105-商品详情v3定稿.md（商品详情不显示入账说明）
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

- 预计结算月份的取值（联盟返回结算时间时以联盟为准、未返回时的推算）、月结账单日、后台核对与批量结算的时点、维权或 hold 期间返回 null、逾期判断 credit_overdue、入账开关打开后的处理只在 BR-FUND-04 ⑪ 维护，本条不复述、不写算法；wait_days 不再用于用户侧文案。{月份} 表示预计结算月份（预计完成结算、计入可提现余额的月份），不是确认收货月份。

展示：

| 项 | 规则 |
| --- | --- |
| 月份格式 | expected_credit_period 为 YYYY-MM 字符串（+08:00 口径）；与今天同年显示「{M} 月」，否则「{YYYY} 年 {M} 月」；客户端只格式化，不推算、不改写 |
| 文案 | 订单：「预计 {credit_period} 结算」（不带平台名，订单卡片已显示平台）；钱包预估进度行与 Agent 收益卡取的是各订单里最早的月份（取法按 BR-FUND-18），写「最早预计 {credit_period} 结算」，与「其中已收货 ¥x」分成两项（BR-TEXT-01，2026-10-05） |
| 显示月份的 display_status | 仅 WAITING 且月份非 null |
| 不显示月份的 display_status | DEPOSIT_PAID、PAID、RIGHTS_PENDING、REVIEWING、CREDITING（「入账核对中」，BR-TEXT-03），以及结算后各状态；credit_overdue=true 时不得把月份自动改写为下个月（由 BR-FUND-17 派生为 CREDITING「入账核对中」） |
| 入账时点文案 | display_status=PAID 的订单显示「确认收货后随联盟月度结算入账」，不含天数与日期变量；credit.enabled.&lt;platform>=off 时不展示（BR-FUND-04 开关表）。商品详情 2026-11-05 起不显示（负责人 2026-11-05 指着详情页口径小字说「这段介绍请移除掉，不适合展示在这里」，BR-PRICE-03 细则「商品详情页不展示口径说明」；原写「商品详情与 display_status=PAID 的订单显示」） |
| 禁止 | 不得出现「15 天」「满 N 天」「预计 MM-DD 入账」等具体天数或日期承诺；客服与 Agent 同样只说月份（BR-TEXT-18） |

例：淘宝订单 2026-10-08 确认收货，联盟尚未返回结算时间，服务端按 BR-FUND-04 ⑪ 返回 expected_credit_period=2026-11 → 订单「已收货，等待联盟结算｜预估返 ¥4.5｜预计 11 月结算」（不显示「10 月」）；联盟返回结算时间后月份以服务端返回为准，客户端不自行改写；月结账单核对入账后显示「已结算｜实返 ¥4.5」。若 credit_overdue=true（BR-FUND-04 ⑪）→ display_status=CREDITING，显示「入账核对中」，不显示月份。跨年：2026-12 确认收货 → 服务端返回 2027-01 → 「预计 2027 年 1 月结算」。

边界：expected_credit_period 何时返回 null（ESTIMATED、维权中 / hold、credit.enabled.&lt;platform>=off 等）及解除后的恢复见 BR-FUND-04 ⑪；本条只按上表决定是否展示（G-16 随 D11 改为 expected_credit_period，原算法作废，见 BR-FUND-04）。

按 C-01 默认处理，已由负责人确认 2026-09-30。合稿修订：原细则中的 run_at 00:05、00:01～00:30 快照等待与四个计算例已删，以 BR-FUND-04 为准（原复述缺 credit.enabled.&lt;platform>=off 分支）；入账时刻 C-17 只在 BR-FUND-04、BR-FUND-18 维护。2026-09-30 按 D11 月结改写：删去「预计 {expected_credit_date} 入账」与「确认收货满 {wait_days} 天后入账」，改为按 expected_credit_period 展示月份。

需同步修改的规划文档（2026-09-30 D11 / C-02 改写；2026-10-01 已随拍板第二批同步）：08 README §0.3「默认假设 × 平台能力」表 BR-TEXT-04 行（依赖部分改为「联盟出账周期、结算账单覆盖范围与确认收货时间」）、§1.2「预计 MM-DD 入账」行；规划/01 §1 定位表「按订单给出原因码和预计入账日」、§4.2 OrderDetail「预计入账日」、§5 J1 第 1 步「确认收货满 {wait_days} 天后入账」与第 6 步「确认收货 → 预计入账日 → 到期入账」、J4「附预计入账日」、F-AGENT-06「explain_order（原因码 + 预计入账日）」；规划/04 §2.3 display_status 行「文案、预计入账日见 BR-TEXT-02、BR-TEXT-04」、§6.4 `GET /v1/orders/{order_id}`「预计入账日 expected_credit_date」、§8.3 `order_status` 卡片 `expected_credit_date`（均改为 expected_credit_period、credit_overdue，BR-FUND-04 ⑪）；规划/03 §7.4 order_status 卡片「预计入账日（expected_credit_date）」；规划/10 AC-S2-01-TB / -JD（「收货满 15 天自动入账」整条随 BR-FUND-04 改写）、AC-S2-02（预计入账日算法与 wait_days 配置变更断言）、AC-S2-03 ②（expected_credit_date=2026-10-21）、AC-S2-33（next_credit_date 断言）、§6 G-14、G-16 行。。2026-09-30 补充（变更记录 §10，预计结算月份；2026-10-01 已同步）：08 README §0.3 表 BR-TEXT-04 行依赖部分补「联盟结算时间字段及语义」、§1.2「预计 MM-DD 入账」行改为「预计 {月份} 结算」；08 15 BR-TEXT-04 行（依赖平台能力补联盟结算时间）；08 14 §14.2 BR-TEXT-04 行；08_AI 数据来源表 expected_credit_date → expected_credit_period（预计结算月份）（2026-10-01 已同步，拍板第二批 AI-02）；规划/01 §1 定位表与 §4.2 OrderDetail「预计入账日」改为「预计结算月份」；规划/03 §7.4、规划/04 §6.4 与 §8.3 expected_credit_period 含义注明「预计结算月份」；规划/10 AC-S2-02 改为断言结算月份（10 月收货 →「预计 11 月结算」；有联盟结算时间时取联盟）

#### BR-TEXT-05 细则 · 原因码字典与文案

- 状态：默认假设
- 默认值：以 规划/04 §2.3 的 12 个编码为底，新增 PRICE_PROTECT、SETTLE_DIFF、COMMISSION_ZERO（BR-FUND-07）与 kind、action（枚举数组）、reason_sub 字段；claim 类编码只用于解释与找回；NOT_TRACKED、BLACKLIST、REFUND 标题改为不武断、不泄露风控的措辞；RIGHTS、PRICE_COMPARE 说明去掉「佣金」。
- 决策人：负责人
- 依赖平台能力：EXPIRED_CLICK 能否判定依赖各平台订单接口是否返回点击时间 / 失效原因（规划/09 订单归属项，待实测）；PUNISH 子原因依赖联盟处罚 / 维权数据导入字段（待实测）
- 取代：
  - 规划/04 §2.3 原因码：「NOT_TRACKED「不是通过本 App 链接下单」、BLACKLIST「账号或订单命中风控规则」、REFUND「订单已退款」」
  - PRD修订_后端功能规划 3.2：「reason_code 分失效或扣回 / 差额两组（编码并入本表）」
  - PRD v2.1 §9.3：「REFUNDED、CANCELLED、RISK_INVALID、PRICE_COMPARE_DOWNGRADED、ORDER_ATTR_OTHER_TLJ、NOT_FILED、CART_ORDER_UNTRACKED、RIGHTS_SUCCESS、PUNISHED」
- 来源：规划/04 §2.3；规划/01 F-ORD-07；PRD修订_后端功能规划 2.5、3.2；PRD v2.1 §9.3、§10.6.1
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

| 编码 | kind | 标题（默认） | 说明（默认） | 可找回 | action |
| --- | --- | --- | --- | --- | --- |
| REFUND | void | 订单已退款或取消 | 退款或取消后平台不再支付返利 | 否 | [] |
| PART_REFUND | diff | 部分退款 | 返利按剩余金额计算 | 否 | [] |
| RIGHTS | void | 发起售后维权，返利取消 | 售后成功后平台不再支付这笔返利 | 否 | [] |
| PUNISH | void | 订单被联盟判定违规 | 按 reason_sub 细分说明（见下） | 否 | [CONTACT_CS] |
| PRICE_COMPARE | diff | 比价订单 | 联盟按比价订单规则计算，返利相应降低 | 否 | [] |
| PRICE_PROTECT | diff | 商家价保退差 | 返利按价保后实付金额重新计算 | 否 | [] |
| SETTLE_DIFF | diff | 结算金额调整 | 联盟结算金额与预估不同，已按结算金额调整 | 否 | [] |
| NOT_TRACKED | claim | 未找到这笔订单的返利记录 | 可能不是通过本 App 链接下单，或下单前点过其他返利链接 | 是 | [CLAIM]（2026-12-18 起不出，00 D14） |
| EXPIRED_CLICK | void | 下单时链接已过期 | 点击链接超过 {click_valid_days} 天才下单 | 否 | [] |
| RELATION_INVALID | claim | 淘宝授权未完成或已失效 | 重新授权后可提交找回 | 是 | [REAUTH]（授权成功后找回页再显示「去找回」；2026-12-18 起停用，见 BR-TEXT-14 细则「找回停用后的文案」） |
| OTHER_TLJ | void | 订单归其他推广者 | 下单时使用了其他推广者的淘礼金 | 否 | [] |
| BLACKLIST | void | 订单未通过安全校验 | 如有疑问可提交申诉 | 否 | [APPEAL]；申诉处理中、不能再申诉时，按钮和说明句都不出 |
| PRESALE_UNPAID | void | 预售尾款未付 | 尾款未付，订单未成交 | 否 | [] |
| COMMISSION_ZERO | void | 返利已取消 | 平台将这笔订单的返利调整为 0，平台未说明原因 | 否 | [CONTACT_CS] |
| OTHER | void | 其他原因 | 可联系客服查询 | 否 | [CONTACT_CS] |

**子原因 reason_sub**（2026-11-07 负责人给出参照清单并定「后台可选、App 透出给用户看」，取代原「不暴露联盟术语、只用概括文案」的默认；字典 key order_reason_sub.&lt;SUB>.desc，desc 即用户看到的子原因原文，显示为「{title}：{sub.desc}」；编码为凑狸自定，不沿用他家编码，D19）：

| 父编码 | SUB | 用户看到的子原因（desc） |
| --- | --- | --- |
| PUNISH | VIOLATION_PROMO | 违规推广 |
| PUNISH | SHOP_TK | 店铺淘宝客 |
| PUNISH | INSITE_PROMO | 站内推广 |
| PUNISH | PROXY_BUY | 违规代购 |
| PUNISH | FAKE_TRADE | 虚假交易 |
| PUNISH | INSITE_RESALE | 站内二次售卖 |
| PUNISH | OVER_LIMIT | 累计超出上限 |
| PUNISH | MARKET_DISRUPT | 扰乱市场秩序 |
| PUNISH | MULTI_TRADE_ABNORMAL | 多笔交易异常 |
| PUNISH | SINGLE_TRADE_ABNORMAL | 单笔交易异常 |
| PUNISH | RISK_ORDER | 风险订单 |
| PUNISH | PUNISH_ORDER | 处罚订单 |
| REFUND | IN_SALE | 售中退款 |
| REFUND | AFTER_SETTLE | 结算后退款 |
| RIGHTS | AFTER_SALE | 售后退款 |

- 「无」= 不写 reason_sub（只显示父编码标题与说明）；「其他原因」= 父编码 OTHER，不另设子原因。
- 写入来源：① 同步 / 导入自动映射——淘宝（含大淘客）处罚记录 violation_type 文本按上表 desc 逐字匹配（文档列出店铺淘宝客、订单虚假交易两类，「订单虚假交易」映射 FAKE_TRADE；其余实际取值待录制核对）；京东 validCode 的违规订单码（13、25–28、36–43）与「累计件数超出类目上限」（30）**按订单失效处理**（同 30 的现有映射，PLATFORM_INVALID，负责人 2026-11-07「订单失效就好了」），不改走 PUNISH、不写子原因；拼多多 order_status 4（审核失败）、10（已处罚）**按订单失效处理**（PLATFORM_INVALID，负责人 2026-11-08，编排 D10-1069），不写子原因，fail_reason 原值只记日志计数、样本到手再定；淘宝维权：维权时订单已结算（earning_time 有值）→ REFUND / AFTER_SETTLE，确认收货前 → REFUND / IN_SALE，确认收货后、结算前 → RIGHTS / AFTER_SALE；淘宝的订单和维权接口都没有确认收货时间，未结算且 received_at 为空时分不清收货前后，按 REFUND、不写子原因（2026-11-09 编排裁定 D10-1172，Jev 判断，负责人可推翻），等有收货时间来源再区分。对不上任何一项的处罚 → PUNISH / PUNISH_ORDER，原值存入归档并告警，供运营补映射。② 后台人工——运营处理订单失效 / 扣回、维权导入时，从上表（加「无」）单选子原因，选项旁注明「App 端会展示给用户」；人工选择覆盖自动映射，写审计。人工对人工以最新一次为准（2026-11-08 编排裁定 D10-957、D10-969）：同一违规单号重复导入且明确选了子原因时，覆盖原来的人工值（订单已结束也覆盖）；没选的只做自动映射，不动人工值。已存的「处理中」导入记录之后结案时，记录里较早的人工值不覆盖运营在那之后改过的值。每次覆盖人工值都写审计，导入引起的记下来源与导入编号。
- 子原因只改用户看到的说明，不改金额、不改父编码的 kind 与状态迁移；同一订单后续同步得到更具体的子原因时可覆盖 PUNISH_ORDER，人工选过的不被自动覆盖。

**旧编码映射**：PRD v2.1 REFUNDED/CANCELLED→REFUND；RISK_INVALID→BLACKLIST；PRICE_COMPARE_DOWNGRADED→PRICE_COMPARE；ORDER_ATTR_OTHER_TLJ→OTHER_TLJ；RIGHTS_SUCCESS→RIGHTS；PUNISHED→PUNISH；NOT_FILED→RELATION_INVALID、CART_ORDER_UNTRACKED→NOT_TRACKED（这两个只用于 explain_order / 找回查询，不写入已归因订单）。

**找回驳回原因**：CLAIM_RESULT 的驳回原因不用本表，取字典 claim_reject_reason.&lt;CODE>.title（编码表归 BR-ATTR）。

例：订单 CLAWED_BACK、reason=PUNISH、reason_sub=FAKE_TRADE → 详情「已扣回｜扣回 -¥3.2｜订单被联盟判定违规：虚假交易」（子原因取上方子原因表 FAKE_TRADE 的说明；2026-12-06 前例句写「平台判定为异常交易」，与子原因表不一致，按表改正，App 界面二次改进稿 X-2）+ 按钮「联系客服」（主）+「查看流水」。

边界：title/desc 中的变量（如 {click_valid_days}）来自配置，缺失时按 BR-TEXT-12 处理；BLACKLIST 不得向用户说明命中哪条风控规则。

合稿补入：COMMISSION_ZERO 是 BR-FUND-07 定义的 VOID 原因（B_est 由 >0 变 0 而平台未回传失效），原表缺失；本表写入 orders.reason 的 void 类编码与 BR-FUND-07 的原因码清单一一对应（2026-10-06 起 BR-FUND-07 补列 PRESALE_UNPAID、OTHER，规划/12 §9 O-11），BR-FUND-08 CLAWBACK 的 sub_type（FULL / PART_REFUND / RIGHTS / PUNISH）不是原因码，不在本表。「失效 / 扣回」状态名按 BR-FUND-01（VOID、CLAWED_BACK）；按 C-01 默认处理，已由负责人确认 2026-09-30。

- **未知状态下不显示写动作按钮**（试行，2026-10-17，来源：优券汇第四轮复核；`docs/changes/20261017-优券汇第三轮复核借鉴.md` §2 第 7 条；实现细化，本条状态不变，编排可撤回）：订单、提现、找回等详情页收到客户端程序不支持的状态编码（本端业务枚举与处理逻辑里没有的值，通常是新版本服务端下发；判定以客户端支持的枚举为准，不以字典有没有这一项为准——字典缺项只按 BR-TEXT-12 回退，仍按已知状态处理）时，除按 BR-TEXT-02 正文显示 `order_status.UNKNOWN`（提现、找回按 BR-TEXT-12 细则「未知编码」显示各自的 `<enum>.UNKNOWN`）之外，不显示任何写动作按钮——状态固有按钮与 `reason.action` 按钮（本条正文的 CLAIM、REAUTH、CONTACT_CS、APPEAL）都不显示，只保留查看类入口与【刷新】；服务端这时若仍下发了 reason.action，客户端忽略。状态刷新后恢复为可识别的编码时，再按正文与 BR-TEXT-02 的规则显示按钮；未知编码按 规划/03 §4.7 上报一次诊断（只带枚举名与编码，不带业务参数）。客户端因此不会在自己看不懂的状态上提交找回、申诉或重新授权，这些动作在服务端另有校验（BR-ATTR、BR-ID-36、BR-ID-17），本条只管客户端显示。
  - 例：订单详情收到 display_status="SETTLING_V2"（本端枚举没有）→ 标题「状态更新中」，不显示「去找回」「联系客服」，只有【刷新】与「查看流水」；下次刷新返回 CREDITED → 按 BR-TEXT-02 正常显示。
  - 验收：fixture 用一个未登记的状态编码渲染三类详情页，截图里没有任何写动作按钮；字典已下发该新状态的文案但旧客户端不支持 → 仍不显示写动作按钮；刷新为已知编码后按钮恢复（AC-ORD 与 AC-WDR-05 补用例）。

#### BR-TEXT-06 细则 · 提现状态用户文案

- 状态：默认假设
- 默认值：状态映射沿用 规划/04 §2.4（已定）；PAID_\* 措辞随 BR-TEXT-01；扣税展示随 D12（默认决策、待税务师意见）；net_fen 由服务端返回；PAID_MANUAL 按实际渠道展示。
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - PRD修订_后端功能规划 2.9、3.3：「AUTO_SUCCESS / MANUAL_SUCCESS（以 规划/ 的 PAID_API / PAID_MANUAL 为准）」
  - 规划/04 §2.4：「FAILED 用户文案「打款失败」改为「打款未成功」」
- 来源：规划/04 §2.4、§3.2 withdrawals、§4.2 W5–W8；规划/01 §5 J6、F-WDR-09；规划/00 D12；PRD修订_后端功能规划 2.9、3.3
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

| withdrawal_status | 文案 | 附加信息 |
| --- | --- | --- |
| PENDING_REVIEW | 审核中 | 人工审核时效（BR-TEXT-07）；{amount} 已冻结；副文案按 BR-WDR-25 分支 |
| APPROVED | 审核中 | 同上（不暴露批次） |
| PAYING | 打款中 | 副文案按 BR-WDR-25 分支（显示收款账户 {masked_account}） |
| PAID_API | 已到账 | 「已转入{payout_channel_name} {masked_account}，到账 {net}」；有扣税时「已代扣个税 {tax}」 |
| PAID_MANUAL | 已到账 | 「已通过{payout_channel_name}转入 {masked_account}，到账 {net}」；扣税同上 |
| REJECTED | 未通过 | 驳回原因（BR-TEXT-08）+ 退回金额，措辞按 BR-WDR-25；驳回原因为 NEGATIVE_BALANCE 的不写退回金额，按 BR-WDR-25 的 rejected_offset 一行（编排裁定 D10-233 ②，2026-10-23） |
| FAILED | 打款未成功 | 失败原因（BR-TEXT-08）+ 退回金额，措辞按 BR-WDR-25；账号类失败码加【修改收款账号】 |
| 未知编码 | 处理中 | — |

例：申请 1000 分，fee 0、tax 0 → 成功后「已到账｜已转入支付宝 138****5678，到账 ¥10」。申请 1000 分、代扣 80 分 → 「到账 ¥9.2，已代扣个税 ¥0.8」。

边界：PAYING 超 24 小时转人工后用户侧仍显示「打款中」；人工确认结果后按终态显示。流水 WITHDRAW_PAID 名称为「提现到账」（BR-TEXT-19）。扣税展示随 规划/00 D12 税务口径；税率表到位前 tax_fen 记 0、照常累计（拍板第二批 FUND-04，BR-WDR-20），tax_fen=0 时不显示「已代扣个税」。银行卡通道（BR-WDR-32，开关默认关）未开通期间的线下转账按 PAID_MANUAL 显示（拍板第二批 FUND-03）。

提现状态标题（withdrawal_status → 用户状态）只在本条维护：BR-WDR-25 不再列状态标题，只维护非 PAID_\* 状态的副文案分支条件与展示字段，上表「附加信息」列中 PENDING_REVIEW、APPROVED、PAYING、REJECTED、FAILED 行的副文案措辞与分支以 BR-WDR-25 细则表为准，本表只列要素；PAID_\* 行的副文案在本条维护。BR-FUND-17 不再写提现文案。C-02 按负责人决定（变更记录 §3），取代方案 A：新口径只改订单侧用词（结算前「预估」、结算后「已结算」），提现侧 PAID_\* 仍为「已到账」、FAILED 仍为「打款未成功」。

#### BR-TEXT-07 细则 · 提现时效与超时进度

- 状态：已确认（拍板第二批 OPS-17：自动到账的单显示「预计几分钟内到账」，转人工的才显示 24 小时）
- 默认值：自动到账单「预计几分钟内到账」；人工审核单「人工审核，工作日 24 小时内处理，节假日顺延」；提现页通用说明按自动到账总开关二选一；超时推送模板 WD_OVERDUE 文案见下。时限计算、触发状态、检查间隔、夜间顺延、发送前复查与去重见 BR-WDR-26。理由：01 J6 文案已定；触发逻辑只在 BR-WDR-26 维护一处。
- 决策人：运营
- 依赖平台能力：无
- 取代：
  - PRD修订_后端功能规划 2.9 用户侧状态：「审核中=PENDING_REVIEW（工作日 24 小时内完成）」
  - 本条旧版：「处理时限 deadline = 申请时刻起累计 24 个工作小时…超时检查任务每 5 分钟运行…判定时状态仍 ∈ {PENDING_REVIEW, APPROVED} 时推送 1 次进度通知（幂等键 withdrawal_id:OVERDUE），判定时刻在 22:00–08:00 的推送延至 08:00 发送，发送前复查」（与 BR-WDR-26 旧版重复维护且状态集合、幂等键不一致；触发逻辑并入 BR-WDR-26，取值沿用本条旧版）
  - 本条 2026-10-01 前写法：「提现页与审核中状态必须展示「人工审核，工作日 24 小时内处理，节假日顺延」」（拍板第一批 D10 改为 MVP 自动到账后，按拍板第二批 OPS-17 区分自动与人工）
- 来源：规划/01 §5 J6 第 4 步；PRD修订_后端功能规划 2.9；docs/changes/20260930-拍板第一批.md §3 D10、§9 第 14 项；docs/changes/20261001-拍板第二批.md（OPS-17）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 展示位置：提现页、提现记录中 PENDING_REVIEW 与 APPROVED（用户侧均为「审核中」）的单据；review_mode=auto 的单在 PAYING 前同样显示「预计几分钟内到账」，打款结果按 BR-TEXT-06。
- 「处理」对用户的含义：审核结束（口径见 BR-WDR-26）；不含打款到账时长。
- 超时推送模板 WD_OVERDUE 文案：「你的提现 {amount} 仍在审核中，我们会尽快处理，结果会第一时间通知你」。站内 + 推送，不发短信。何时发、发几次见 BR-WDR-26。
- 超时后列表副文案见 BR-WDR-25 用户侧状态表。

例：申请 ¥10，超时判定成立 → 推送与站内信「你的提现 ¥10 仍在审核中，我们会尽快处理，结果会第一时间通知你」。触发时刻的例子见 BR-WDR-26 细则。

#### BR-TEXT-08 细则 · 提现驳回与失败原因

- 状态：默认假设
- 默认值：驳回用编码化原因 + 内部备注分离；失败文案按支付宝码映射；状态只由明确失败白名单决定，白名单外一律按未知处理。理由：防止审核人自由文本泄露风控信息；防止把未知结果当失败退回余额导致重复打款（F-WDR-06、W6/W7）。
- 决策人：财务
- 依赖平台能力：支付宝 alipay.fund.trans.uni.transfer / alipay.fund.trans.common.query 的业务失败码清单与「明确失败」判定（待沙箱实测，规划/09）
- 取代：本条旧编码 INFO_MISMATCH→PAYEE_INFO_INVALID、ACCOUNT_RISK→RISK_SUSPECT、RULE_NOT_MET 废弃（该情形在申请时已由 BR-WDR-03 拦截）（G-03）
- 来源：规划/04 §2.4、§3.2 withdrawals、§4.2 W6/W7；规划/01 F-WDR-06、F-WDR-09；PRD修订_后端功能规划 2.9 payout-worker 规则
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**驳回原因（默认）**：编码以 BR-WDR-10 为准，本条只维护文案（字典 withdraw_reject_reason）。

| 编码 | 用户文案 | 使用方 |
| --- | --- | --- |
| RISK_SUSPECT | 账户存在异常，需要核实，请联系客服 | 人工可选 |
| ORDER_ABNORMAL | 部分订单状态待核实，请稍后重新申请 | 人工可选 |
| PAYEE_INFO_INVALID | 收款信息有误，请核对后重新申请 | 人工可选 |
| USER_REQUEST | 已按你的要求取消本次提现 | 人工可选 |
| OTHER | 其他原因，请联系客服 | 人工可选 |
| NEGATIVE_BALANCE | 有订单被扣回，冻结金额已用于抵扣 | 系统专用（与 BR-FUND-21 推送一致） |

编码统一为代理已定；ORDER_ABNORMAL、USER_REQUEST 为新增对外文案，默认处理，待财务确认（G-03）。

- 原因文案只说原因，不说退回（编排裁定 D10-228 后续，2026-10-23）：上表文案作为 {reason} 代入 BR-WDR-25 REJECTED 副文案「{reason}；{amount} 已退回可提现余额」与 BR-TEXT-09 WD_REJECTED 模板「提现未通过：{reason}，{amount} 已退回余额」，退回金额由模板自己说。USER_REQUEST 原写「已按你的要求取消本次提现，金额已退回余额」，代入后「退回」说两遍，去掉后半句。例：申请 ¥10 后经客服以 USER_REQUEST 驳回 → 记录「未通过｜已按你的要求取消本次提现；¥10 已退回可提现余额」。NEGATIVE_BALANCE 驳回不用 REJECTED 通用副文案「{reason}；{amount} 已退回可提现余额」，改用 BR-WDR-25 分支表的 rejected_offset 一行（编排裁定 D10-233 ②，2026-10-23；原写「NEGATIVE_BALANCE 一句与 REJECTED 副文案的冲突未在此处理（改法会改变对用户的说法，待编排定）」）；本表 NEGATIVE_BALANCE 的原因句不改。NEGATIVE_BALANCE 驳回的 WD_REJECTED 推送同样不用「{amount} 已退回余额」那一版，改用 BR-TEXT-09 细则模板表里不带金额的一行（编排裁定 D10-235，2026-10-23，代理补全的默认）。

**失败原因映射（示例，支付宝错误码名称待沙箱核实）**：
| 支付宝错误码（待核实） | 是否在明确失败白名单 | 用户文案 | 修改收款账号 |
| --- | --- | --- | --- |
| PAYEE_NOT_EXIST | 待实测确认 | 收款支付宝账号不存在 | 显示 |
| PAYEE_USER_INFO_ERROR | 待实测确认 | 收款账号姓名与实名信息不一致 | 显示 |
| PAYEE_ACCOUNT_STATUS_ERROR | 待实测确认 | 收款支付宝账号状态异常 | 显示 |
| 白名单内但未命中文案映射 | 是 | 打款未成功，{amount} 已退回余额，如有疑问请联系客服 | 不显示 |
| SYSTEM_ERROR / 超时 / 未收录码 | 否 | 不进入 FAILED，用户侧仍「打款中」 | — |

- 【修改收款账号】按上表「修改收款账号」一列逐码判定（编排裁定 D10-229，2026-10-23）：只有该列为「显示」的码才显示入口，不按 PAYEE_ 前缀判断；不在表里的码，即使以 PAYEE_ 开头（如 PAYEE_ACCOUNT_FROZEN），也按保守处理、不显示。清单在支付宝沙箱实测后随 BR-WDR-28 的明确失败码清单一起补全，改动走代码评审。

例：打款返回 PAYEE_USER_INFO_ERROR（白名单内）→ FAILED，记录显示「打款未成功｜收款账号姓名与实名信息不一致｜¥10 已退回余额｜修改收款账号」。返回 SYSTEM_ERROR → 保持 PAYING，1 分、5 分、30 分、2 小时查询，不退回余额。

- 兜底句代入 {reason} 时用不带金额的一版（编排裁定 D10-228，2026-10-23）：上表「白名单内但未命中文案映射」一行的文案自带金额与「已退回余额」，而 BR-WDR-25 FAILED（W6）副文案与 BR-TEXT-09 WD_FAILED 模板的 {reason} 后面本来就接「{amount} 已退回…」，照代入会把金额与退回说两遍。凡作为 {reason} 代入的，兜底只说原因：「收款渠道未能完成这笔转账」（代理补全的默认（D10-228），措辞可由负责人调整；「收款渠道」与 BR-TEXT-06 对 payout_channel_name 的叫法一致，不写「打款未成功」，因为 FAILED 的状态标题与 WD_FAILED 模板开头已经说了）；上表原句不改。例：白名单内、未命中映射的码，申请 1000 分 → 记录「打款未成功｜收款渠道未能完成这笔转账；¥10 已退回可提现余额」，推送「提现打款未成功：收款渠道未能完成这笔转账，¥10 已退回余额」。

边界：同一提现单 fail_code 只记最终结果；文案映射表后台可配，变更过禁用词校验（BR-TEXT-13）；明确失败码白名单不在后台可配范围，变更走代码评审。

#### BR-TEXT-09 细则 · 交易通知文案模板

- 状态：已确认（拍板第二批 OPS-02：按 9-30 决定，全部受益人都推、月结批次完成后推；OPS-16：交易与提现消息归「服务」类；模板措辞运营可在 notify-templates 改，变量与含义不变；拍板第三批 2026-10-03：跟单通知越快越好，合并窗口由 5 分钟缩短为 notify.tracked_merge_window_seconds，不改为日汇总）
- 默认值：推送对象按负责人决定（C-25：有收益的都要推送，变更记录 §3）为该子订单全部受益人（归属用户、直推上级、间推上级）；模板措辞随 BR-TEXT-01（C-02 负责人决定）；上级通知只给金额与状态；ORDER_TRACKED 按 platform_status 首次进入 PAID 及之后状态触发、本单无返利不推；合并窗口 notify.tracked_merge_window_seconds（当前默认 10 秒，负责人 2026-10-03），自购 / 分享 / 邀请三类分条；CREDITED 在结算批次完成后每用户汇总 1 条，完成时刻在免打扰时段则顺延到免打扰结束（负责人 2026-09-30 补充后统一口径，与 BR-FUND-04 一致）；DEPOSIT_PAID 不推；找回单本人只发 CLAIM_RESULT。理由：规划/ 只定了通知清单与频控，未定模板、窗口、发送时刻与找回单是否重复推送；上级模板措辞与「邀请」合并分类为代理按 C-25 补的默认，运营可在 notify-templates 改措辞。
- 决策人：运营（推送对象：负责人，C-25 已定）
- 依赖平台能力：无
- 取代：
  - 本条 2026-10-03 前的合并窗口：「合并窗口为固定窗口，自用户第 1 个待推事件时刻 t0 起 5 分钟，在 t0+5min 发送（单笔也延迟到 t0+5min）…t0+5min 之后到达的事件开启新窗口」（负责人 2026-10-03 决定跟单通知越快越好、订单同步回来就通知、最好 1 分钟内，docs/changes/20261003-拍板第三批.md §1）
  - 本条原口径（C-25 默认方案，负责人选「要改」，2026-09-30 按变更记录 §3 取代）：「直推上级不发 ORDER_TRACKED（J7）；直推分佣不发 ORDER_TRACKED；自购受益人与 share 单分享者各推自己的份额，直推上级不推；窗口内同账户类型事件合并，SELF 与 PROMO 分别成条」
  - 本条原方案 A 模板（2026-09-30 随 C-02 取代）：CREDITED「有 {n} 笔返利已入账，共 {sum}，可提现」等「已入账」措辞；「D 日 09:00 入账任务未完成则在任务完成后发送」（随 D11 改为月结结算批次）
  - 本条 2026-09-30 前 CREDITED 发送时点：「CREDITED 日汇总于 D 日 09:00(+08:00) 发送，统计 [D-1 09:00, D 09:00) 内写入的流水，D 日 09:00 有月结结算批次正在执行时在该批次完成后发送，每用户每日 1 条，幂等键 user_id:CREDITED:D」（与 BR-FUND-04「批次执行完成后推送」两种写法并存；2026-09-30 统一为结算批次完成后推送、免打扰时段顺延，变更记录 §9 第 4 项、§10）
  - 规划/02 §5.2：「order.credited → 推送「已到账」（每日汇总）」
  - PRD修订_后端功能规划 2.14：「ORDER_TRACKED 由 order.attributed 触发（以 规划/ 事件名为准，触发条件按本条「首次进入 PAID」）」
  - 本条 2026-10-01 写法：「SELF 与 PROMO 账户分别使用各自模板」「按 SELF、分享、邀请三类分别成条」及模板变体名 SELF / PROMO（单一余额后按收入来源命名，拍板第二批 §8 ADD-06；模板内容不变）
- 来源：规划/01 §5 J1 第 5–6 步、J7 第 5 条、F-MSG-02、F-MSG-04；规划/04 §4.1 O2；PRD修订_后端功能规划 2.14；PRD v2.1 §6、§9.3；docs/changes/20260930-拍板第一批.md §3（C-25 行；D8、BR-INV-12、BR-CALC-05 行；C-02 行；D11 行）；docs/changes/20260930-拍板第一批.md §10（负责人 2026-09-30 补充）；docs/changes/20261001-间推二级奖励.md；docs/changes/20261001-拍板第二批.md（OPS-02、OPS-16）；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 被邀请人知情（2026-10-03，功能对照 G-16）：发给直推、间推上级的通知在订单同步后很快发出（合并窗口见正文），上级能据此大致知道好友的下单时间；通知时效与推送对象不因此改变（拍板第三批 §1：不做日汇总）。对被邀请人的告知内容与位置见 BR-INV-16 细则「对被邀请人的告知」，告知句 invite.notice_inviter 见 BR-TEXT-14 表 C。

| code | 渠道 | 模板 |
| --- | --- | --- |
| ORDER_TRACKED 自购 1 笔 | 推送 + 站内 | 跟单成功：{title_short}，预估返 {rebate} |
| ORDER_TRACKED 自购 合并 n≥2 | 同上 | {n} 笔订单跟单成功，预估返共 {rebate_sum} |
| ORDER_TRACKED 分享（share 单，发给分享者）1 笔 | 同上 | 有好友通过你的分享下单，预估推广收益 {rebate} |
| ORDER_TRACKED 分享 合并 n≥2 | 同上 | 有 {n} 笔好友订单来自你的分享，预估推广收益共 {rebate_sum} |
| ORDER_TRACKED 邀请（发给直推上级）1 笔 | 同上 | 你邀请的好友下单了，预估推广收益 {rebate} |
| ORDER_TRACKED 邀请（发给间推上级）1 笔 | 同上 | 你的好友邀请的用户下单了，预估推广收益 {rebate} |
| ORDER_TRACKED 邀请 合并 n≥2（直推、间推可混合） | 同上 | 有 {n} 笔邀请订单跟单成功，预估推广收益共 {rebate_sum} |
| ORDER_INVALID 自购 | 站内 | 订单已失效：{reason.title} |
| ORDER_INVALID 分享（share 单） | 站内 | 一笔分享订单已失效，不再计算推广收益：{reason.title} |
| ORDER_INVALID 邀请（直推、间推上级） | 站内 | 一笔邀请订单已失效，不再计算推广收益（不带原因，J7） |
| CREDITED 仅自购 | 推送 + 站内 | 有 {n} 笔返利已结算，共 {sum}，已计入可提现余额 |
| CREDITED 仅推广（分享与邀请合计） | 推送 + 站内 | 有 {m} 笔推广收益已结算，共 {promo_sum}，已计入可提现余额 |
| CREDITED 两者都有 | 推送 + 站内 | 有 {n} 笔返利已结算，共 {sum}；推广收益已结算 {promo_sum}，均已计入可提现余额 |
| CLAWBACK 自购 | 推送 + 站内 | 订单返利已扣回 {amount}：{reason.title} |
| CLAWBACK 分享（share 单） | 推送 + 站内 | 一笔分享订单的推广收益已扣回 {amount}：{reason.title} |
| CLAWBACK 邀请（直推、间推分佣） | 推送 + 站内 | 一笔邀请订单的推广收益已扣回 {amount}（不带原因，J7） |
| SETTLE_ADJUSTED 自购 | 推送 + 站内 | 订单返利已按结算金额调整，减少 {amount}：{reason.title} |
| SETTLE_ADJUSTED 分享（share 单） | 推送 + 站内 | 一笔分享订单的推广收益已按结算金额调整，减少 {amount}：{reason.title} |
| SETTLE_ADJUSTED 邀请（直推、间推分佣） | 推送 + 站内 | 一笔推广收益已按结算金额调整，减少 {amount}（不带原因，J7；2026-11-07 D10-803 由「邀请奖励」改为「推广收益」，按 BR-TEXT-01） |
| WD_SUCCESS | 推送 + 站内 | 提现已到账：{net} 已转入{payout_channel_name} |
| WD_REJECTED | 推送 + 站内 | 提现未通过：{reason}，{amount} 已退回余额 |
| WD_REJECTED（驳回原因为 NEGATIVE_BALANCE） | 推送 + 站内 | 提现未通过：{reason}；抵扣后的余额以钱包显示为准（不带金额：冻结金额已用于抵扣，退回多少要看抵扣结果；编排裁定 D10-235，2026-10-23，代理补全的默认，措辞可由负责人调整；其余驳回原因仍用上一行） |
| WD_FAILED | 推送 + 站内 + 短信 | 提现打款未成功：{reason}，{amount} 已退回余额；账号类失败码追加「，可修改收款账号后重试」（{reason} 未命中映射时用 BR-TEXT-08 细则里不带金额的兜底句，编排裁定 D10-228，2026-10-23） |
| CLAIM_RESULT | 站内 | 订单找回成功，预估返 {rebate} / 订单找回未通过：{reason}（claim_reject_reason.&lt;CODE>.title，BR-ATTR 维护；2026-12-18 起停用，见 BR-TEXT-14 细则「找回停用后的文案」） |

- 渠道（2026-10-24）：上表渠道列是各编码的默认渠道；后台可按 BR-TEXT-20 细则「短信渠道登记与后台渠道开关」开关推送与短信，站内信不能由后台增删；08 规定只发站内信的编码（BR-TEXT-23 正文的三个编码，BR-TEXT-19 细则与 BR-FUND-24 ⑦ 的 BALANCE_ADJUSTED，BR-TEXT-19 细则与 BR-FUND-19 细则的 BALANCE_CORRECTED（2026-11-18，D10-2092））不能开推送或短信。
- 改措辞的权限（2026-10-03，功能对照 G-76 第 1 轮评审后补）：本表全部模板都是资金术语，改措辞须有后台权限点 `content.fund_terms`（BR-TEXT-12 细则「资金术语键」；2026-11-23 起不做二次验证，BR-ID-34），只有消息模板权限 `content.article` 的账号改不了；变量与含义照旧不能改。
- CLAWBACK 的 {reason.title}（2026-11-07 编排裁定 D10-817，代理补全的默认）：取事件 `order.clawed_back` 载荷里的 reason，按 BR-TEXT-05 取标题。R8 照旧带原因；R9 扣回原因在扣回时已知，同样写进载荷——联盟维权记录引起的（sub_type RIGHTS）为 RIGHTS，部分退款或佣金下降引起的（sub_type PART_REFUND）为 PART_REFUND。载荷缺 reason 只会出现在旧事件上，此时按 PART_REFUND 显示，仅作防御，不是常态。
- CLAIM_RESULT 的 {rebate}（2026-11-12 编排裁定 D10-1274，代理补全的默认）：取申请人在本次通过的各订单当前金额版本上的份额之和，只计发送那一刻 rebate_status 不在终态（VOID、CLAWED_BACK）的订单，终态订单按 0 计——通知晚于订单作废或扣回才发出时，不把已失效订单的金额说成「预估返」。通过的订单全在终态时照发，金额为 ¥0，不吞通知。模板文字不变。
- SETTLE_ADJUSTED（2026-11-07 编排裁定 D10-773、D10-791，代理补全的默认，措辞可由负责人调整）：入账后结算负差调减（BR-FUND-09 ①，事件 `order.settle_adjusted`）时发；只发给负差记到用户可用余额（user_available）的受益人，记坏账（BAD_DEBT）的与平台侧不发；{reason.title} 取 BR-TEXT-05 的 SETTLE_DIFF / PRICE_PROTECT / PRICE_COMPARE（按订单原因 sub_type）；点击跳转同 CLAWBACK：自购、分享到订单详情，邀请（上级）到余额流水；每个 (子订单, 受益人, 角色, 结算记录 seq) 最多 1 次，幂等键 {order_key}:{uid}:{role}:SETTLE_ADJ:{seq}；正向补差不发（是否发信随 FU-SETTLE-ADJ-POSITIVE 再议）。
- {amount} 在 CLAWBACK 中为负值格式（如 -¥3.2）；在 SETTLE_ADJUSTED 中取调减额的绝对值按 BR-TEXT-10 格式化（如「减少 ¥3.2」，不带负号，避免读成「减少 -¥3.2」；编排裁定 D10-791，代理补全的默认）；合并求和：两单 ¥1 与 ¥3 → 「预估返共 ¥4」。{rebate} 为区间时按 BR-TEXT-10 格式化、合并求和对下限、上限分别求和——2026-11-05 起订单侧只有单一金额（BR-TEXT-02、BR-CALC-16），区间正常不出现，这一句只作兼容（原例「两单 ¥1–¥2 与 ¥3 → 预估返共 ¥4–¥5」，docs/changes/20261105-返利按接口实际金额展示.md）。
- title_short = 商品标题先按 BR-TEXT-20 去平台前缀与「官方」，再按 Unicode 扩展字素簇取前 12 个 + 「…」；原标题 ≤12 个字素时不加「…」。邀请类模板不得使用 title_short 及任何商品、下级变量，模板保存校验只允许 {rebate}、{rebate_sum}、{amount}、{n}。
- 上级隐私：直推、间推上级收到的通知只含金额与状态，点击跳转钱包余额流水（BR-TEXT-19，不可跳订单），不跳订单详情；客服对上级的答复同样不透露下级订单（BR-TEXT-18）。
- 频控与免打扰：通知分类、频控初值与免打扰时段见 BR-WATCH-15（已确认）；跟单、收益与提现类属「服务」类（OPS-16，用户可关推送、站内信照写），不受营销类 22:00–08:00 限制（CREDITED 例外：完成时刻在免打扰时段 notify.quiet_hours 内的顺延到时段结束，同 BR-WDR-26 WD_OVERDUE 的顺延做法），也不计入 BR-WATCH-15 的订阅类每日推送上限；条数由本条合并窗口（notify.tracked_merge_window_seconds）与 (子订单, 受益人, 角色) 去重控制（上级下线多时是否另设每日上限见 12.3 未决问题）。

例 1（窗口取默认 10 秒）：用户 14:00:10、14:00:15 两单跟单 → t0=14:00:10，14:00:20 推 1 条「2 笔订单跟单成功，预估返共 ¥7.3」；14:03:40 第三单 → 新窗口，14:03:50 推「跟单成功：…」。
例 2（假定该平台 08b 已通过，BR-FUND-04 ⑨）：11-24 16:00 finance 确认 2026-10 月结账单并立即结算，16:20 全部批次执行完，用户写入 2 笔 REBATE_CREDIT（¥4.5、¥6）→ 16:20 推「有 2 笔返利已结算，共 ¥10.5，已计入可提现余额」；11-26 11:00 补充批次完成、补入 1 笔 → 11:00 另推 1 条。定时结算 11-25 22:30 执行完 → 顺延到 11-26 08:00 推送。

营销类 22:00–08:00 不发；交易类不受限，但 CREDITED 完成时刻在免打扰时段的顺延到时段结束、WD_OVERDUE 的发送时刻按 BR-WDR-26。

例 3：京东子订单同步时平台已回传「完成」、已归因，B_est=0 → display_status=NO_REBATE，不发 ORDER_TRACKED；同一子订单后续 B_est 变为 >0 也不补发（BR-FUND-03：预估金额后续变化不推送）。

例 4（间推开关开启）：C 的直推上级为 B、间推上级为 A；C 自购一单 14:00:10 跟单，份额 C ¥4、B ¥0.8、A ¥0.3 → 14:05:10 C 收「跟单成功：{title_short}，预估返 ¥4」，B 收「你邀请的好友下单了，预估推广收益 ¥0.8」，A 收「你的好友邀请的用户下单了，预估推广收益 ¥0.3」；B、A 的通知不含商品标题与 C 的昵称。若间推比例为 0（A 份额 0）或规则版本 indirect_enabled 关闭（无间推受益人）→ A 不收推送。

例 5（OPS-16）：用户在通知设置关闭「服务」类推送 → 跟单、结算、提现到账等只写站内信，不发推送；WD_FAILED 短信不受该开关影响（BR-TEXT-20）。

触发条件中的状态名按 BR-FUND-01（原写「首次进入 PAID（O2）」）；按 C-01 默认处理，已由负责人确认 2026-09-30。

ORDER_TRACKED 的推送对象、触发、合并与去重只在本条维护（BR-FUND-03 引用本条）：该子订单全部份额 > 0 的受益人各推自己的份额——归属用户（自购本人或 share 单分享者）、直推上级、间推上级；幂等键由原 order_id:TRACKED 改为 {order_key}:{uid}:{role}:TRACKED（order_key 定义见 BR-FUND-05）。C-25 按负责人决定（变更记录 §3：有收益的都要推送），取代原「直推上级不推」默认。

需同步修改的规划文档（2026-09-30 C-25 / C-02 / D11 改写；2026-10-01 已随拍板第二批同步）：08 §14 C-25 行（改为按负责人决定、推给全部受益人）、C-02 行；BR-FUND-03 推送引用处（原「删去直推上级」说明）；规划/01 §5 J7（补「上级收到跟单与收益通知，只含金额与状态」一句并引用本条）、F-MSG-02「已入账（每日汇总）」改为「已结算（每日汇总）」并注明推送对象含直推、间推上级；规划/01 §5 J1 第 6 步「推送返利已入账」；规划/02 §5.2 时序图「order.credited → 推送 CREDITED 模板」（无文案复述，按受益人扇出时核对）；规划/04 §2.5 `notify_template.code` 行（邀请类模板变体，code 不变）；规划/10 AC-S1-24（补直推、间推上级各收 1 条且不含商品与下级信息、上级份额 0 不推的断言）。。2026-09-30 补充（CREDITED 推送时点统一为结算批次完成后推送、免打扰顺延；2026-10-01 已同步）：规划/01 F-MSG-02「已入账（每日汇总）」改为「已结算（结算批次完成后推送）」；规划/02 §5.2 时序图「推送 CREDITED 模板（每日汇总，BR-TEXT-09）」删「每日汇总」；08 14 §14.2 BR-TEXT-09 行；规划/10 AC-S2 月结用例补推送时点与免打扰顺延断言。2026-10-01 拍板第二批 OPS-16 同步：规划/01 F-MSG-04 通知设置 MVP 只显示「服务」开关，交易与提现消息归服务类、可关推送不关站内信；规划/04 §2.5 notify_template 增加 category；规划/05 B1-12 验收「关闭某分类后不再推送」改为「关闭服务类后只写站内信」

#### BR-TEXT-10 细则 · 金额格式化

- 状态：已确认（后台例外：负责人 2026-10-05「按你的建议，后台保留两位小数和千分位」，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §4）
- 默认值：无（已确认，按规则执行）
- 决策人：代理可自定；后台例外由负责人 2026-10-05 决定
- 依赖平台能力：无
- 取代：
  - 本条 2026-10-05 前写法：后台金额列与 App 同一写法（最多两位小数、去掉末尾 0、不加千分位）
  - 本条细则「金额缺失」2026-12-06 前写法：整块进错误态的例子写「如提现页的可提现余额与提现估算，BR-WDR-04」（与 BR-WDR-04 细则「估算请求失败或超时时估算行隐藏，不影响提交」相反；负责人 2026-12-04 定照 BR-WDR-04 与定稿，删去「提现估算」，BR-WDR-04 细则不动，App 界面二次改进稿 D-23，`docs/changes/20261206-App界面二次改进稿回写.md`）
- 来源：规划/03 §10.2、§10.3；规划/04 §5 金额与比例；金额缺失：设计标准整改 DSX-01（docs/design-standard-fix-program.md，2026-11-06）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

| 输入（分） | 输出 |
| --- | --- |
| 990 | ¥9.9 |
| 1000 | ¥10 |
| 1 | ¥0.01 |
| 0 | ¥0 |
| 123456 | ¥1234.56 |
| -150 | -¥1.5 |
| 流水 +600 | +¥6 |
| 区间 320 / 450 | ¥3.2–¥4.5 |
| 区间 450 / 450 | ¥4.5 |
| 区间 0 / 0 | 暂无返利（界面不用，只作兜底，2026-12-09 D-34：无返利商品不出卡、点购买复核为 0 不改显示，BR-PRICE-08、BR-PRICE-13） |
| 面额格式 550（淘礼金，BR-TEXT-15） | 5.5 元 |
| 缺失：金额位的字段为 null 或没有该字段（0 不算缺失；2026-11-06，见下文「金额缺失」） | — |

算法：yuan = abs(fen) div 100，cent = abs(fen) mod 100；cent = 0 → 「¥{yuan}」；cent mod 10 = 0 → 「¥{yuan}.{cent/10}」；否则 「¥{yuan}.{两位 cent}」。面额格式 = 同一算法去掉「¥」后接「元」。

- 后台格式（2026-10-05，负责人「按你的建议，后台保留两位小数和千分位」，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §4）：管理后台页面上的金额列与金额字段（列表、详情、弹窗、汇总卡、报表页）固定两位小数并加千分位，便于按小数点对齐、扫读大数；理由与代价：后台要对账、比大小，位数对齐更不容易看错；代价是后台与 App 的同一笔金额写法不同（App ¥9.9、后台 ¥9.90），客服对照时以数值为准。
  - 算法：同上取 yuan、cent；yuan 从个位起每三位加英文逗号「,」；输出「¥{带千分位的 yuan}.{两位 cent}」；负数「-」在「¥」前，流水正数加「+」；区间两端各自按后台格式，中间仍用「–」。
  - 不在本例外内：App、App 内 H5、站外 H5（含收益看板等 H5 页面）、推送、短信、站内信，仍按上表；比例（_bp）的写法不变；后台的金额输入框仍按元输入、最多两位小数，不要求输入千分位（解析按 BR-PRICE-01 parseYuanToFen）。导出文件的单元格写法不在本次范围。
  - 后台格式的两处边界（2026-10-05，设计稿审查时代理补全，摘要同步类）：不足一分的单价（如模型调用成本 ¥0.021）保留原有小数位，不补到两位、不截断；图表坐标轴刻度可以只写整数，柱上数值标签、表格与无障碍名称里的同一金额仍按后台格式。

| 输入（分） | 后台输出 |
| --- | --- |
| 2000000 | ¥20,000.00 |
| 123456 | ¥1,234.56 |
| 990 | ¥9.90 |
| 1 | ¥0.01 |
| 0 | ¥0.00 |
| -120 | -¥1.20 |
| 流水 +600 | +¥6.00 |
| 区间 320 / 450 | ¥3.20–¥4.50 |
| 123456789 | ¥1,234,567.89 |

- RebateTag：「预估返 ¥x」或「预估返 ¥a–¥b」（2026-11-05 起下单前与订单侧都只下发单一金额，BR-PRICE-07、BR-CALC-16，正常不再出现区间；区间写法只作格式化规则保留，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md）。
- 推送合并求和对区间取下限 / 上限分别求和（BR-TEXT-09；2026-11-05 起订单侧只有单一金额，区间正常不出现，只作兼容）；钱包「预估中」显示 BR-FUND-18 estimated_fen 单值（BR-TEXT-01）。
- 比例（_bp）只在后台显示：bp/100 + 「%」并去末尾 0（1250 → 12.5%）。
- 三端与 H5、服务端共用同一组测试向量（第一张表），放在 specs/client/format-vectors.json；管理后台另用「后台格式」那张表的向量，由 apps/admin 的格式化单元测试使用（2026-10-05）。2026-12-22 核对：向量文件目前只有三端在用，H5、服务端与后台走 packages/money 的格式化函数和它自己的单元测试，后台那张表还没写进向量。
- 金额隐藏（2026-10-03，功能对照 G-64；可选功能，UI 稿采用时实现）：「我的」、钱包、订单列表与详情这几个原生页的金额区有一个隐藏开关（小眼睛，无障碍标签取 BR-TEXT-14 表 C `amount_mask.hide` / `amount_mask.show`）。打开后，余额、待抵扣、冻结中、已提现、预估收益与其中各分项、订单的预估返、实返、推广收益、扣回金额，以及 Agent 收益卡（earnings_summary，2026-10-05，D32）上的可提现、预估收益与提现金额，都显示为固定的「****」，不显示「¥」、位数与正负号；实付金额是否一起隐藏由 UI 稿定。开关是本机偏好，存在本机、不上传，换账号沿用、卸载即清；不改接口与计算，推送、站内信、H5 页面（如收益看板）不受影响。范围只到上面列的页面与收益卡：商品卡、商品详情、AI 商品卡、识别结果卡上的返利金额与购买按钮（含 `btn.buy.rebate` 的 {amount}）**不在范围内**，开关打开后照常显示——隐藏防的是别人看到自己的余额与订单收益，商品返利是公开报价（2026-11-07 编排裁定 D10-871，澄清，不改范围）。组件若拿到隐藏状态而按钮文案带 {amount}，回落 `btn.buy`「购买」，不显示「****」（防御，生产上走不到）。
- 金额缺失（2026-11-06，设计标准整改 DSX-01，`docs/changes/20261106-通用状态键与金额缺失展示.md`；代理补全的默认，按 规划/11 §7.1 交 Jev 判断：本写法 1.00，「一律整块进错误态」「一律只显示占位」「连标签一起隐藏」都是 0，置信 1.00）：接口里的金额字段（`*_fen`）为 null，或响应里没有这个字段，叫「缺失」；0 是确实为 0，照上表显示「¥0」，不算缺失（与 BR-TEXT-12 文案变量、BR-AI-04 Adapter 的 null / 0 区分一致）。
  - 金额位（单独显示一个金额的位置：钱包与「我的」的余额类数字、订单卡与订单详情的金额、提现记录与详情、余额流水、收益看板等）缺失时显示「—」（U+2014，一个字符），不带「¥」、正负号与「+」；不补 0，不用缓存、其他字段或本机计算推算补位；同一块里的其他金额照常显示。读屏在金额标签后读 BR-TEXT-14 表 C `state.value_missing.a11y`，不读符号。「—」是格式规则，不进字典。
  - 整块进错误态：同一块里的金额全部缺失，或缺的是这一块里操作的依据（如提现页的可提现余额），这一块显示 BR-TEXT-14 表 C 的加载失败（`state.load_failed.*` 与【重试】），依赖它的操作置灰，不让用户在缺数时提交。
  - 照原条、不按本段：商品价格缺失（BR-PRICE-01：检索类不出卡，其余出 price_unavailable 卡）、返利金额未知或无返利（BR-PRICE-08 的 rebate_basis，如 amount_unknown 的「购买可返利」）、预售单 pay_amount_fen 为 null（BR-TEXT-02 细则「预售单的付款金额」）、Agent 卡的必需字段（BR-AI-04）；文案模板里的金额变量（{amount}、{net} 等）为 null 时按 BR-TEXT-12 回落包内默认或整条隐藏，不代入「—」。
  - 「金额隐藏」打开时仍显示「****」。管理后台页面的金额列与金额字段缺失时同样显示「—」，不显示「¥0.00」。
  - 上表「缺失」一行与本段的整块错误态情形写入 specs/client/ 的共用测试向量（2026-12-22 核对：还没有写），三端与 H5 共用；状态目录 specs/ui-states.yaml（UI-STATES）的字段缺失行引用本段。

#### BR-TEXT-11 细则 · 时间与日期格式化

- 状态：默认假设
- 默认值：「昨天」附带 HH:mm；固定 Asia/Shanghai；未来时间与纯日期不用相对词。理由：规划/03 §10.3 示例「昨天」未写是否带时间，且未定设备时区、未来时间与纯日期的处理。
- 决策人：代理可自定
- 依赖平台能力：无
- 取代：
  - 规划/03 §10.3：「列表「今天 14:03 / 昨天 / 09-27 / 2025-12-31」」
  - 本条原纯日期示例「预计 09-29 入账」「预计 10-17 入账」「预计 2027-01-02 入账」（2026-09-30 随 D11 取代）
- 来源：规划/03 §10.3；规划/04 §5 时间；docs/changes/20260930-拍板第一批.md §3（D11 行）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

例（now = 2026-09-29T10:00+08:00）：
| 输入 | 列表 / 文案 | 时间线 |
| --- | --- | --- |
| 2026-09-29T09:05:33+08:00 | 今天 09:05 | 2026-09-29 09:05 |
| 2026-09-28T23:59+08:00 | 昨天 23:59 | 2026-09-28 23:59 |
| 2026-09-27T14:03+08:00 | 09-27 | 2026-09-27 14:03 |
| 2025-12-31T08:00+08:00 | 2025-12-31 | 2025-12-31 08:00 |
| 未来 2026-09-30T08:00+08:00 | 09-30 08:00 | — |
| 未来 2027-01-02T08:00+08:00 | 2027-01-02 08:00 | — |
| 日期 2026-09-29 | 09-29 | — |
| 日期 2026-10-17 | 10-17 | — |
| 日期 2027-01-02 | 2027-01-02 | — |

纯日期示例原写「预计 09-29 入账」等，2026-09-30 随 D11 月结口径删去（订单预计入账改为年月 expected_credit_period，展示与格式只在 BR-TEXT-04 维护，不得出现「预计 MM-DD 入账」）；本表只保留日期格式本身。

边界：
- 设备在 UTC 时区，服务端时间 2026-09-28T23:30+08:00 仍显示「昨天 23:30」。
- 客户端时钟与服务端相差 >5 分钟时，用响应头 Date 校准相对时间基准。

#### BR-TEXT-12 细则 · 文案来源与字典机制

- 状态：已确认
- 默认值：无（已确认，按规则执行）
- 决策人：代理可自定
- 依赖平台能力：JumpTip 中有效天数与几句丢单提醒依赖各平台点击有效期与归因覆盖规则（BR-ATTR、规划/09，待实测）
- 取代：
  - 本条细则「资金术语键」2026-11-23 前写法：「或这次没有完成二次验证，整个请求拒绝」「每次修改都要二次验证」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，文案与资金术语键不做二次验证，权限点与审计照旧，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
  - 本条细则 2026-12-09 前写法（负责人 2026-12-09 定 D-30、D-35 d，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：「购买按钮」里「点击时才变成无返利的卡（open 复核返利归零、拼多多比价预判、券失效且返利归零，BR-PRICE-08、BR-PRICE-13）→ `btn.buy.no_rebate`「去购买（无返利）」（代理补全的默认：负责人去掉的是「无返利商品出卡」，点击时的无返利结果照旧）」；「资金术语键」的「还没有取键名的资金文案」里「返利变为 0 时的确认弹窗「该商品当前暂无返利，继续购买？」（BR-PRICE-13）」（这句从没取过键名，随 D-30 点购买时返利为 0 照常外跳作废，不另立键）
- 来源：规划/03 §4.5、§10.3；规划/04 §5、§10.1；规划/01 F-CFG-02、F-CFG-06；PRD修订_后端功能规划 2.13；PRD v2.1 §6
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）；2026-12-18 AI 助手第 4 批四个键的归类：本目录 BR-TEXT-14 表 C 与 13 的 AI 助手界面文案键一行（已同步 2026-12-18）；`specs/fund-term-keys.yaml` 待契约线入字典时补

- key 命名：`order_status.<display_status>.label|hint`（CODE 为 BR-FUND-17 派生的 display_status）、`order_reason.<CODE>.title|desc|action`、`order_reason_sub.<SUB>.desc`、`claim_reject_reason.<CODE>.title`、`withdrawal_status.<CODE>.label|hint`、`withdraw_reject_reason.<CODE>`、`withdraw_fail_reason.<CODE>`、`ledger_type.<CODE>.name|hint`、`error.<code>`、`risk_msg.<code>`、`tlj.*`、`btn.buy.rebate`（购买预估返 {amount}，2026-11-05）、`btn.buy.rebate_unknown`（购买可返利，2026-11-05）、`btn.buy`（购买；2026-11-05 前为「去购买」）、`btn.buy.no_rebate`（去购买（无返利））、`btn.buy.coupon`（领券购买；2026-11-05 起保留不用）、`tag.rebate`（预估返）、`tag.presale`（预售）、`presale.price_note`、`auth_tips.<platform>`、`jump_tip`、`ai_label`、`pending_track_card.title|desc`（BR-TEXT-14，G-05）、`clipboard.prompt`（BR-TEXT-14，G-20）、`clipboard.invite_prompt`（BR-TEXT-14，OPS-06）、`agent.*` 与 `*.summary`（BR-TEXT-22）、`risk_reason.<category>` 与账号类站内信模板（BR-TEXT-23）、`privacy.*` 与 `perm.<type>.*`（BR-TEXT-14 表 D，2026-10-03）、`app_update.*` 与 `cs.*`（BR-TEXT-14 表 C，2026-10-03）、`term.<词>`（BR-TEXT-01 细则「术语的通用文案键」，2026-11-19）、`a11y.*`（读屏通用，BR-TEXT-14 表 C，2026-11-19）。
- 购买按钮（拍板第二批 TRADE-21；按钮文案由负责人 2026-11-05 改定：主按钮一行「购买预估返 ¥x」、有券无券都用「购买」，docs/changes/20261105-商品详情v3定稿.md）：服务端通过卡片 `cta.text_key` 选择动作键，客户端沿用该键。默认展示如下，采用第 4 批金额按钮的卡片按下一条显示：rebate_basis=normal 且有单一金额 → `btn.buy.rebate`「购买预估返 {amount}」（{amount} 由客户端取同一张卡的返利金额按 BR-TEXT-10 格式化，与卡上的返利金额同一结果）；amount_unknown → `btn.buy.rebate_unknown`「购买可返利」；login_required → `rebate_login_to_view`「登录查看返利」；不显示返利金额的页面（`LinkLanding`）→ `btn.buy`「购买」（2026-11-05 前为「去购买」；代理补全的默认：组件一致，与有券无券都用「购买」同一动词）；分享中间页京东、拼多多的购买按钮仍待补、不自拟（规划/12 §9.3 L-16，规划/01 F-SHARE-07）；不经转链的跳转（BR-PRICE-21）→ `btn.buy.no_rebate`「去购买（无返利）」；2026-12-09 起点购买复核时返利为 0 照常外跳、不换卡（BR-PRICE-13，负责人 2026-12-09 定 D-30），拼多多「暂不支持返利」降级卡去掉（D-35 d），改进稿画板上本键目前没有出现，其他平台降级时不经转链的跳转仍按本键，键名保留（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；原写见本条「取代」）。有券、无券用同一句，不再分「领券购买 / 去购买」；`btn.buy.coupon`「领券购买」与 `btn.buy.rebate_suffix` 2026-11-05 起保留不用、键名不复用。loading、禁用与「稍后再试」只显示状态字。原写「有券（coupon_fen > 0）→ `btn.buy.coupon`「领券购买」；无券 → `btn.buy`「去购买」；用户选择或只能无返利购买时 → `btn.buy.no_rebate`」。错误弹窗里的次按钮仍为「仍去购买（无返利）」（BR-TEXT-14）。淘礼金卡按钮按 BR-TEXT-15。
- **第 4 批商品卡金额按钮（2026-12-16）**　仅在页面显式采用新版金额按钮时应用，含搜索结果和同页推荐的横排、双列。服务端下发 `btn.buy.rebate`，该键成功填入本卡单一、有效、可见的正额返利，且按钮处于正常可用状态、无临时文案覆盖时，可见文本为「预估返 {amount}」。复用 `tag.rebate` 加一个空格和同卡按 BR-TEXT-10 格式化的金额。价格行不再重复同笔返利。无障碍名称保留购买动作，包含同一标签、金额及单位，整张卡只播报一次该笔返利。商品详情主按钮和未采用该展示的调用方沿用默认文案。
  - 保留原动作、有效性和覆盖状态。遮罩下可见文本、读屏及回退文本均不得露出原金额。金额未知、需登录、缺键、下架、变价、不可用、加载、限流与重试沿用各自的状态和提示，禁止补零、推算或重复拼接返利。不得截取服务端字符串、改写共享键或复用已停用后缀。
- 预售（拍板第二批 TRADE-10）：预售商品卡与详情显示标签 `tag.presale`「预售」，价格按定金 + 尾款总价显示（口径见 BR-PRICE），价格旁附 `presale.price_note`「定金与尾款以下单页为准」。
- 文案里叫用户去的页面、入口、开关和动作，在显示它的那个状态下要真的能用。不能用就去掉那半句和对应的按钮，去掉半句的句子在契约字典里另立一个键（本文件没有列键名的，由契约线定）；点了会说明现在为什么不行、还差哪一步的（如【提现】【去提现】），不算不能用。容易漏的几种：强更页只放行规划/03 §4.1 列的几页；封禁期间打不开消息中心；基本模式没有粘贴入口和账号功能；内测包没有注销账号和商品【分享赚】的入口；有的平台关着关键词搜索（2026-12-30，`docs/changes/20261229-去掉误导的设置说法.md`）。
- 未知编码：显示 `<enum>.UNKNOWN`（订单「状态更新中」、提现「处理中」）。
- 后台修改字典或 texts：保存前过禁用词校验（BR-TEXT-13）与变量校验（模板变量必须与包内默认一致），发布时 dict_version +1，写审计。
- `dict_version` 的哨兵值（2026-10-16 编排裁定 F1-02c，`docs/changes/20261017-内容模块实现回写.md`）：字典来源（dict_items 表与 `GET /v1/dict`）尚未建立或配置未发布时，`/v1/config.dict_version` 下发字符串 `"0"` 表示「未发布字典」（同 `specs/link-patterns.yaml` 的 version `'0'`），不因缺它让整个配置不可用；客户端按本条正文的取值顺序退到包内默认。
- 资金术语键（2026-10-03，功能对照 G-76；单设权限点是代理补全的默认假设，负责人 2026-10-06 确认，规划/06「功能对照待确认」；第 1 轮评审后补认定规则与完整清单，原写法只按前缀列范围，漏了 `tag.rebate`；第 2 轮评审后补齐说「有没有返利、钱能不能提」的错误文案与资金状态通知，CI 改为每个键与模板都要明确归类，各写入口共用同一份键级检查）：用户看到的资金措辞改一个字就可能改了含义（BR-TEXT-01 的「预估返」「已结算」「可提现余额」「已到账」），这类键不归普通配置权限。
  - 认定规则：字典、`config.texts` 的键与通知模板（notify-templates）里，满足下列任一条的都是资金术语键：① 文案说的是金额或提现处在什么状态——预估、结算（入账）、扣回、失效、冻结、提现（含提现暂停与恢复）、到账、退回余额、余额为负（待抵扣）；② 文案说有没有返利或推广收益、为什么变了或为什么没有（订单原因码、找回结果、差额行、比价无返利，以及「暂不支持返利」「无法获得返利」「返利已停用」「返利即将开放」这类说法）；③ 显示在返利金额的位置，或代替返利金额标签（RebateTag 及替代它的文案）；④ 模板变量里有按 BR-TEXT-10 格式化的金额（如 {amount}、{rebate}、{rebate_sum}、{sum}、{promo_sum}、{net}、{fee}、{tax}、{max}）；⑤ 文案用到 BR-TEXT-01 术语对照表「用户词」一列的任一个词。认定只看文案说的是什么，不看有没有变量、用没用术语表里的词：「京东这个商品暂不支持返利」「你的账户提现已暂停」既没有金额变量，也不含术语表里的完整词，照样是资金术语键（第 2 轮评审后补）。拿不准的按资金术语键处理。
  - 完整清单（2026-10-03；新增键按上面的规则归类，归入后在这里补一项；第 2 轮评审后逐条核对 BR-TEXT-14 表 A～C、BR-TEXT-15、BR-TEXT-22、BR-TEXT-23 与各条正文里已有的文案后补齐）：
    - 前缀（键名以它开头的全部键）：`order_status.`、`order_reason.`、`order_reason_sub.`、`withdrawal_status.`、`withdraw_reject_reason.`、`withdraw_fail_reason.`、`ledger_type.`、`ledger.`、`earnings.`、`wallet.`、`withdraw.`、`withdraw_detail.`、`pending_confirm.withdraw.`，以及 `error.303`（提现错误文案，含 `error.303xx.<reason>` 子键）。订单详情的差额行与时间线、钱包页与收益看板的金额标签以后建键时，分别用 `order_status.`、`wallet.`、`earnings.` 前缀，落在本范围里。第 2 轮评审后补：`error.302`（找回结果，含 `error.302xx.<reason>` 子键：找不回就拿不到这笔订单的返利）、`claim_reject_reason.`（找回驳回原因，渲染进 CLAIM_RESULT）、`risk_msg.`（风控提示，提现被拦的原因取它；钱包「提现已暂停」的原因见 BR-TEXT-01 细则）、`risk_reason.`（风控原因类别，用在冻结通知与提现暂停提示里）、`tlj.`（淘礼金卡，说的是淘礼金能否领到与有没有返利；2026-11-05 前还含「本 App 预估返 {rebate}」「该商品暂无返利」两句，BR-TEXT-15）、`auth_tips.`（授权说明，讲授权后才能识别订单、拿到返利）。2026-10-04 并入第 4 批后补：`order_status_group.`（订单列表的状态分组：预估中、已结算、无返利）。2026-10-05 补：`agent.earnings.`（Agent 收益卡的说明、按钮与提示，说的是收益与提现，D32；键名见 BR-TEXT-22；2026-11-12 补登的 `agent.earnings.updated_at` 在 BR-TEXT-14 表 C，同在本前缀内）。
    - 单列的键：`agent.tool_status.get_rebate_quote.*`（2026-10-22 D10-135，couli #172 评审 r1：说的是查返利这个动作，拿不准，按资金术语处理）、`tag.rebate`（预估返）、`btn.buy.rebate_suffix`（2026-10-04 设计方向第三轮，带 {amount}，按 ③④ 归入；2026-11-05 起保留不用、仍按本类归类）、`btn.buy.rebate`（2026-11-05 商品详情 v3 定稿，「购买预估返 {amount}」，按 ③④ 归入，docs/changes/20261105-商品详情v3定稿.md）、`btn.buy.rebate_unknown`（「购买可返利」，说的是有返利，按 ② 归入；同上）、`no_rebate.notice`（「这件商品暂无返利」，按 ② 归入；同上）、`favorites.no_rebate.notice`（「有 {count} 件收藏的商品暂无返利」，按 ② 归入；2026-11-05 审查后新增；2026-12-09 起保留不用、仍按本类归类，D-32）、`jd.plus_note`（「PLUS 会员购买部分商品可能无返利」，说的是可能没有返利，按 ② 归入；2026-11-05 商品详情 v3 审查后登记）、`deletion.cooling.readonly_note`（「冷静期内账号只能查看，不能购买、提现和邀请好友」，说的是冷静期内不能提现，按 ① 归入；2026-11-05 收尾审查后补列）、`deletion.funds.title`、`deletion.funds.desc`、`deletion.funds.desc_banned`、`deletion.funds.go_withdraw`、`deletion.negative.desc`（注销页的余额、提现与待抵扣说明，按 ① 归入；代码仓库 `specs/fund-term-keys.yaml` 已这样归类，2026-12-22 补列）、`share.est_promo`、`share_hub.rule_note`（2026-10-05 分享页，说的是推广收益，按 ② 归入，docs/changes/20261005-分享赚与范围调整.md §1）、`rebate_amount_unknown`、`rebate_login_to_view`、`no_rebate_hint`、`platform_no_rebate`、`no_rebate.price_compare`、`no_rebate.price_compare.confirm`（这两个 2026-12-09 起保留不用、仍按本类归类，D-33）、`order.price_compare.hint`、`order.tag.price_compare`（2026-11-05 订单的「比价订单」标识，说的是这笔订单的返利按比价规则计算，按 ② 归入；键名是代理补全的默认，docs/changes/20261105-返利按接口实际金额展示.md）、`rebate_estimate`（下单前返利口径小字，文案见 BR-PRICE-17，按 ①⑤ 归入；2026-11-05 起是所有带返利卡片唯一的口径小字，此前漏列，这次补上）、`rebate_compare`（「以结算为准」，原比价区间后缀；2026-11-05 起不再下发、键保留不删，文案见 BR-PRICE-17，按 ② 归入）、`btn.buy.no_rebate`、`error.30412`（有进行中的提现）、`error.30416`（有待抵扣金额）。第 2 轮评审后补：`error.30103`、`error.30121`、`error.30151`、`error.30153`（这一次或这个账号拿不到返利、返利已停用）、`error.44001`（风控拦截的兜底文案，拦的是提现时说的就是钱提不了）、`error.50301.not_launched` 与同一句的 `platform_coming_soon`（返利即将开放，即现在没有）、`claim_required`（返利要下单后认领）、`external_page.product_unresolved`（这个商品查不了返利）、`link_landing.owner_hint`（自己买按自购返利算）、`jump_tip`（含 `jump_tip.<platform>`，讲怎样下单才不丢返利）。2026-10-04 并入第 4 批后补：`order_list.deposit_amount`（「已付定金 {amount}」，带按 BR-TEXT-10 格式化的金额，按 ④ 归入）；订单时间线里的预计结算、已结算、失效与扣回节点建键时同样归资金术语（键名用 `order_status.` 前缀，或在本项补列），只说付款事件的 `order_timeline.deposit_paid`、`order_timeline.final_paid` 归普通。2026-10-05 Agent 页面引导卡（D31）后补：`agent.guide.Wallet`、`agent.guide.WithdrawRecords`（说的是余额与提现在哪里看，按「拿不准的按资金术语键处理」归入）、`agent.guide.account.fund`（说的是提现与收款账号）。2026-10-19 邀请奖励活动（BR-INV-24，docs/changes/20261019-邀请奖励与登录精简.md）后补：`invite.reward.tip`（带按 BR-TEXT-10 格式化的金额，按 ④ 归入）。2026-11-06 设计标准整改 DSX-01 后补：`state.value_missing.a11y`（「暂时取不到」，金额缺失时代替余额、返利等金额读出，按 ③ 归入）。2026-11-19 注销页文案（编排裁定 D10-2122）后补：`term.withdrawable`、`term.estimated`、`term.negative`（BR-TEXT-01 术语的通用键，按 ⑤ 归入）、`deletion.waiver`（「放弃未提现余额和预估收益」，按 ①⑤ 归入；原列在下一项「还没有取键名的资金文案」）；待契约单补登 `specs/fund-term-keys.yaml`。2026-11-26 同类实践对照补缺（`docs/changes/20261126-同类实践对照补缺.md`）后补：`order_detail.price_compare.summary_title`（「什么是比价订单」，与 `order.tag.price_compare` 同组说明比价返利规则，按 ② 归入）、`order_detail.price_compare.summary_body`（说明比价订单返利降低或不予返利，按 ② 归入）、`pdd.compare_reminder.scheduled`（「是否构成比价以平台判定为准」，涉及比价判定非承诺底线，按 ② 及「拿不准的按资金术语键处理」归入）、`pdd.compare_reminder.notify_body`（「是否构成比价及返利以平台下单判定为准」，仅用于本机本地定时通知、不进服务端通知模板，按 ② 归入）（`pdd.compare_reminder.scheduled`、`.notify_body` 2026-12-09 起保留不用、仍按本类归类，D-33）。2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`）后补：`me.grid.withdraw_records`（「提现记录」，「我的」宫格进提现记录的入口，说的是提现，按 ① 与「拿不准的按资金术语键处理」归入，同 `agent.guide.WithdrawRecords`）、`me.balance.wallet_entry`（「钱包」，余额卡右上角进钱包的入口，同 `agent.guide.Wallet` 按「拿不准的按资金术语键处理」归入）；同批新增的 `order_status.timeline.credited`、`order_status.timeline.clawed_back`（订单时间线的入账与扣回金额，即上文「订单时间线里的……扣回节点」）、`earnings.view_orders`、`wallet.estimate.empty_hint`、`withdraw.go_real_name`、`withdraw.submitting`、`withdraw_detail.submitted`、`withdraw_detail.step.*`、`ledger.line.referral` 落在上一项的前缀里，归资金术语；同日另立的 `auth_manage.purpose`（授权管理页未授权行的用途说明，讲授权后才能识别订单并计算返利，按 ② 归入，同 `auth_tips.` 前缀的归法）归资金术语；以上待契约线入字典时补登 `specs/fund-term-keys.yaml`。2026-12-09 外部链接没有返利要明说（负责人 2026-12-09 补充逻辑）后补：`error.30148`（「这件商品暂无返利」，与已单列的 `no_rebate.notice` 同一句，说的是这件商品没有返利，按 ② 归入；待契约线入字典时补登 `specs/fund-term-keys.yaml`）。2026-12-18 第 4 批补登：`agent.chip.balance`、`agent.chip.balance_send`（AI 助手「查余额」胶囊的短名与点后发出的问句，说的是余额，拿不准，按资金术语处理；待契约线入字典时补登 `specs/fund-term-keys.yaml`）。
    - 还没有取键名的资金文案（第 2 轮评审后补；`contracts/texts.default.json` 已建，还没有这几句的键（注销页那句除外，已有 `deletion.funds.desc`）；取名后补进上一项，一律归资金术语）：RebateTag 的零值「暂无返利」（BR-TEXT-10；2026-12-09 起界面不用，只作兜底）、错误弹窗的次按钮「仍去购买（无返利）」（BR-TEXT-14）、授权面板关闭或授权失败时的「未授权将无法获得返利」（BR-ID-18）、PAID 订单的「确认收货后随联盟月度结算入账」（BR-TEXT-04；2026-11-05 起商品详情不再显示）、注销页申请前先提现的提示（BR-ID-27；勾选句 2026-11-19 已取键名 `deletion.waiver`，移到上一项）、BR-TEXT-14 表 C「淘宝未安装（H5 未验证归因时）」「鸿蒙淘宝降级 H5」「某端全部路径丢归因」三行。
    - 通知模板（按模板编码归类：一个编码下任一变体命中认定规则，这个编码的全部变体都归资金术语，守卫按编码判定）：BR-TEXT-09 表中的全部模板（ORDER_TRACKED、ORDER_INVALID、CREDITED、CLAWBACK、SETTLE_ADJUSTED、WD_SUCCESS、WD_REJECTED、WD_FAILED、CLAIM_RESULT），以及 WD_OVERDUE（BR-TEXT-07）、BALANCE_ADJUSTED（BR-FUND-24）、BALANCE_CORRECTED（BR-FUND-19、BR-TEXT-19 细则，2026-11-18 D10-2092：带更正前后的余额，①④）；第 2 轮评审后补 BR-TEXT-23 的 RISK_STATE_CHANGED（提现暂停与恢复，①）、APPEAL_RESULT（订单申诉通过后「返利将在复核后恢复」，①②）、DELETION_PROGRESS（cancelled_negative 带待抵扣金额，①④）。P1 的订阅提醒模板 watch.price_drop.\*（带「预估返」，BR-WATCH-14）上线时同样归入。
    - 普通：2026-12-30 活动专题页的 `custom_page.open_in_app`、`custom_page.ended`（只说在哪里打开、活动结束，不说金额与返利；待契约线入字典时补登 `specs/fund-term-keys.yaml`）归普通；2026-12-30 新增的 `cs.wechat_unavailable.no_link`、`cs.open_failed.desc_no_link`、`basic.search.disabled` 归普通（只说没装微信、打不开客服、这个平台暂不提供搜索，不说返利和提现）；2026-12-29 邀请文案的 `invite.share.message.title`、`.body`、`.body_with_code`（只请好友来查优惠和返利，不说金额、不说有没有返利；后两条含「返利」，须在例外表写理由；待契约线入字典时补登 `specs/fund-term-keys.yaml`）归普通；2026-12-09 商品卡去掉无返利、下架、失效三类状态新增的 `favorites.unavailable.notice`（「有 {count} 件收藏的商品暂时看不到」，只说有几件收藏暂时看不到，不说原因、不说有没有返利，不含金额变量，也不含关键词扫描列的词；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`，待契约线入字典时补登 `specs/fund-term-keys.yaml`）归普通；2026-12-08 App 界面第 3 批回写新增的 `clipboard.sheet.title`、`clipboard.sheet.title_multi`、`clipboard.sheet.auto_note`（2026-12-29 起保留不用、仍按本类归类）、`clipboard.invite_saved`、`favorites.delete_confirm.title`、`link_landing.quoted_at`、`link_landing.invalid_reason.not_found`、`link_landing.invalid_reason.sharer_auth_invalid`、`rank.empty.title`、`rank.empty.desc`、`rank.empty.all_categories`、`buy.cancelled.price_updated`、`agent.card.quoted_at` 归普通（只说识别结果从哪来、邀请码记下了、删收藏、价格是哪个时刻的、链接为什么失效、榜单为空、价格已更新，不含金额变量，不说返利金额、有没有返利或提现状态；也不含关键词扫描列的「返利」「收益」等词，不需要例外理由；`docs/changes/20261208-App界面第3批回写.md`，待契约线入字典时补登 `specs/fund-term-keys.yaml`）；2026-12-06 App 界面二次改进稿回写新增的 `search.history.clear_confirm.*`、`search.sort.default`、`search.filter.price`、`search.price.*`、`search.empty.*`、`search.empty_filtered.title`、`search.recommend.*`、`filter.current`、`filter.clear`、`list.no_more`、`coupon.detail.*`、`image.*`、`image_viewer.*`、`share.images.*`、`share.copy_text.fixed_note`、`share.copy_text.edited`、`share.saving`、`share.save_images.dedup_all`、`share.save_images.dedup_one`、`share.rule.more`、`share.system_share.copied`、`btn.back_to_product`、`buy.not_now`、`order_list.sync_note`、`order_list.empty_filtered`、`order_list.search.clear`、`order_list.search.result_count`、`order_list.search.share_hint` 归普通（只说搜索与筛选、商品价格的行名、图片、选图与保存结果、分享文案的编辑、订单同步与查找、返回与不买了，不说返利金额、有没有返利或提现状态；`buy.not_now` 所在的确认框正文另有资金术语键，按钮本身只是关框）；同批改文案的 `favorite.added` 仍归普通（待契约线入字典时补登 `specs/fund-term-keys.yaml`）；2026-11-27 D10-3577 新增的 `auth.confirming`、`auth.taobao.completed_tap_again`（只说授权确认中与授权已完成、请再点购买，不含金额、返利或提现状态）归普通；2026-11-26 同类实践对照补缺（`docs/changes/20261126-同类实践对照补缺.md`）新增的 `share.save_images.partial`、`share.save_images.failed`（只说图片保存结果，同 `share.save_images`）、`order_detail.price_compare.view_article`（「查看完整说明」，只是打开文章的入口，同 `no_rebate.price_compare.help`）、`pdd.compare_reminder.btn`、`pdd.compare_reminder.no_perm`、`pdd.compare_reminder.notify_title`（只说收藏、本机提醒动作与系统通知权限状态，不含金额、返利或提现状态）归普通（这三个 2026-12-09 起保留不用、仍按本类归类，D-33）；2026-11-26 D10-2666 新增的 `agent.notice.price_unavailable` 归普通（只说暂时查不到商品价格，无资金关键词；契约 CT-26zq 已归 ordinary）；2026-11-23 D10-2767、D10-2773 新增的 `login.get_code.wait`、`login.get_code.wait_min`、`login.get_code.wait_hour`、`login.code.countdown_min`、`login.code.countdown_hour`、`login.code.can_resend` 归普通（只说多久后能获取验证码）；2026-11-19 D10-2122 新增的 `deletion.title`、`deletion.go_bind_phone`、`a11y.checkbox`、`a11y.checked`、`a11y.unchecked` 归普通（`step_up.title.account_deletion` 句子未定，定了再归类）；2026-10-22 D10-135 新增的 `agent.notice.platform_unrecognized`、`agent.suggest.clarify.*`、`agent.tool_status.search_products.*`、`agent.tool_status.default.*` 与 BR-TEXT-14 表 C 的 `settings.nickname.hint.plain`、`reverify.id.fail_limit.plain` 归普通（`agent.suggest.clarify.price.*` 的价格区间说的是商品价格）；清单以外的现有键与模板，例如 `btn.buy`、`btn.buy.coupon`、`error.30101`、`error.30102`、`error.30111`（只要求先授权，不说有没有返利）、`error.30131`、`clipboard.prompt`、`claim.guide.*`、`app_update.*`，通知模板 `SMS_CODE` 与发给站长的 `UNION_AUTH_EXPIRING`、`UNION_AUTH_EXPIRED`；第 4 批新增的 `order_list.filter.*`、`order_list.search.*`、`order_list.other_product`、2026-11-12 新增的 `order_list.copy_label`、`order_list.copy_spoken`（D10-1275）、同日新增的 `agent.reply.empty`、`agent.suggest.empty.*`（Agent 空回复兜底，只说没听明白与可以怎么问）、`agent.product_list`（商品列表卡的兜底文字）、`agent.card.claim_draft.submit`（找回草稿卡的按钮，同卡其余键已归普通）、`agent.notice.quote_failed`（只说暂时查不到）、`agent.notice.search_disabled.<platform>`（同 `agent.notice.search_disabled`，只是按平台分开）、`order_detail.view_product`、`order_timeline.*`、`amount_mask.*`、`auth_manage.*`、`buy.opening`、`jump.taobao_sdk_unavailable`、`error.50304.search_disabled` 与 `agent.notice.search_disabled`（后两个含「查返利」，例外表写明只是请用户改用粘贴链接）也归普通。BR-TEXT-14 表 D 的 `privacy.`、`perm.` 键另归 `content.agreement`，在本清单里归普通。Agent 固定话术（BR-TEXT-22）里的 `order_status.*.summary`、`order_reason.*.summary` 已在前缀范围内，其余归普通；2026-10-05 新增的页面引导键（D31）中 `agent.guide.Wallet`、`agent.guide.WithdrawRecords` 除外（见上面「单列的键」），2026-10-22 新增的 `agent.tool_status.get_rebate_quote.*` 同样除外（couli #172 r2 N4），`agent.guide.AuthManage`、`agent.guide.OrderList`、`agent.guide.InviteShare`、`agent.guide.Messages`、`agent.guide.open`、`agent.guide.unavailable` 归普通（`agent.guide.unavailable` 2026-10-05 核查后改为通用说法，不再含「提现」）；第 1 轮评审后新增的 `agent.guide.account.phone`、`agent.guide.account.phone_off`、`agent.guide.account.delete` 归普通，`agent.guide.account.fund` 见上面「单列的键」。2026-10-05 比价说明与界面默认项（docs/changes/20261005-比价说明与界面默认项.md）新增的 `no_rebate.price_compare.help`（「查看说明」，只是打开文章的入口；2026-12-09 起保留不用、仍按本类归类，D-33）与 `settings.logout.*` 归普通；同批的 `wallet.help.*` 在 `wallet.` 前缀内，归资金术语。2026-10-05 剪贴板默认开启与文案补登（docs/changes/20261005-剪贴板默认开启与文案补登.md §2）新增的 `order_detail.copy.done`、`invite.copy_code.done`、`invite.copy_link.done`、`login.risk_blocked.desc`、`cs.appeal_entry`、`claim.records.empty` 归普通（只说复制了什么、账号没有创建、去找客服、没有找回申请，不说有没有返利、钱能不能提）；同批的 `withdraw.risk_blocked.desc`（说的是提现没提交、金额没冻结、可提现余额不变）在 `withdraw.` 前缀内、`earnings.empty_hint` 在 `earnings.` 前缀内，归资金术语。2026-10-05 游客剪贴板开关与注册拦截申诉（docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §3）新增的 `phone_change.risk_blocked.desc`、`cs.copy_link.done` 归普通（只说手机号没有更换、复制了客服链接）；同次改写的 `login.risk_blocked.desc` 仍归普通。2026-10-05 被拦请求申诉与剪贴板开关文案（docs/changes/20261005-被拦请求申诉与剪贴板开关文案.md §2）新增的 `settings.clipboard_auto`、`settings.clipboard_auto.desc` 归普通（只说识别复制的商品链接，不说有没有返利、钱能不能提）。2026-10-17 剪贴板自动识别改版（docs/changes/20261017-剪贴板自动识别改版.md）新增的表 D `clipboard.consent.*`（与表 D 其他键一样归 `content.agreement`，本清单里归普通）与表 C `clipboard.paste_hint`、`clipboard.paste_hint.agent` 归普通（只说开启后会读取剪贴板、粘贴查返利，不说有没有返利、钱能不能提）。2026-10-18 登录 v2 画板定稿前（docs/changes/20261018-登录注册改版.md §10）新增的 `login.agree_confirm.body_oauth`、`login.code.countdown`、`login.code.resend_needed`、`login.network_retry`、`login.risk_blocked.desc_send` 与由 `invite.bind_phone_guide.body` / `.body_before_buy` 拆出的 `.benefit`、`.merge_hint`、`.before_buy_warn` 归普通（只说协议与自动注册、倒计时、重新获取、网络重试、验证码没有发送、绑手机的用处与并号、下单后不能再填邀请码，不说金额、提现状态或有没有返利）；其中 `.benefit`（以及保留不用的 `.body`、`.body_before_buy`）含「提现」，例外表理由：只说绑定手机号以后方便提现，不说金额，也不说提现处在什么状态。2026-10-19 邀请奖励与登录精简（docs/changes/20261019-邀请奖励与登录精简.md）新增的 `invite.post_login.optional_hint` 归普通（只说可以以后补填邀请码，不说金额、提现状态或有没有返利）；同批保留不用的键归类不变。2026-10-21 首页弹窗动效与搜相似商品（docs/changes/20261021-首页弹窗动效与搜相似商品.md）新增的 `btn.search_similar`（「搜相似商品」，只是打开搜索页的入口，不说有没有返利）归普通。2026-11-05 商品详情 v3 定稿（docs/changes/20261105-商品详情v3定稿.md）新增的 `coupon.tag`、`coupon.valid_until`、`product.gallery.position`、`product.gallery.position.a11y`、`platform.tag.*`、`shop.enter`、`shop.name.fallback`、`shop.a11y`、`shop.a11y.enter`、`shop.score.*`、`price_trend.current`、`price_trend.mode`、`price_trend.mode.note*`、`price_trend.title.pdd*`、`price_trend.source.pdd*` 与 `feedback.*` 归普通（说的是券、商品图、平台名、店铺、商品价格的统计与反馈，不说返利金额、有没有返利或钱能不能提）；其中 `feedback.entry.question`（「价格或返利不对？」）与 `feedback.reason.rebate`（「返利不对」）含「返利」，例外表理由：只是请用户反馈，不说有没有返利、金额或提现状态；`btn.buy` 2026-11-05 改为「购买」后仍归普通。同日审查后新增的 `favorites.no_rebate.clear`（「清除」，只是删除收藏记录的入口，不说有没有返利；2026-12-09 起接在 `favorites.unavailable.notice` 后面照用）归普通。2026-11-06 设计标准整改 DSX-01（docs/changes/20261106-通用状态键与金额缺失展示.md）新增的通用状态键 `state.loading`、`state.load_failed.title`、`state.load_failed.desc`、`state.timeout`、`state.retry`、`state.empty.default` 归普通（只说加载中、没加载出来、网络不稳定、重试与没有内容，不说金额、提现状态或有没有返利）；它们取代的草稿键里 `wallet.load_failed`、`withdraw.load_failed` 原落在资金术语前缀内，草稿键随各端 FU-DS 删去、不进契约。2026-11-12 裁定回写第八批（编排裁定 D10-1315，docs/changes/20261112-裁定回写第八批.md）在 BR-TEXT-14 表 C 补登的 AI 助手页界面文案键归普通（只说界面状态、操作入口、次数用完后的引导与举报，不说金额、提现状态或有没有返利）：`agent.new_chat`、`agent.examples_title`、`agent.chip.orders`、`agent.input_placeholder`、`agent.stop`、`agent.streaming_hint`、`agent.disconnected`、`agent.disconnected_hint`、`agent.quota.guest_hint`、`agent.quota.phone_hint`、`agent.quota.input_disabled`、`agent.search`、`agent.search_q`、`agent.search_hint`、`agent.login`、`agent.bind_phone`、`agent.report.title`、`agent.report.subtitle`、`agent.report.supplement`、`agent.report.submit`、`agent.report.reported`、`agent.report.toast`、`agent.report.entry`、`agent.report.reason.misleading`、`agent.report.reason.illegal`、`agent.report.reason.vulgar`、`agent.report.reason.infringe`、`agent.report.reason.other`、`agent.report.too_long`、`agent.report.reason_error`、`agent.report.close`、`agent.card.claim_draft.order_no`（同卡其余键已归普通）、`agent.back_to_bottom`、`agent.context.product`、`agent.context.order`、`agent.refresh_batch`、`agent.coupon_gone`（说的是券，不说有没有返利）、`agent.rule.view`、`agent.send`、`agent.too_long`、`agent.stopping`、`agent.stopped`、`agent.cancelled`、`agent.limited`、`agent.incomplete`、`agent.history.earlier`、`agent.history.none`、`agent.history.failed`、`agent.refresh`、`agent.order.title`、`agent.unavailable_hint`、`agent.action_failed`；同批的 `agent.earnings.updated_at`（「更新于 {time}」）在 `agent.earnings.` 前缀内，归资金术语。2026-12-18 第 4 批补登的 `agent.hero_title`、`agent.chip.help`（AI 助手欢迎横幅标题与「订单帮助」胶囊，不说金额与返利）归普通，同样待契约线入字典时补登。
  - 机器可读的清单 `specs/fund-term-keys.yaml`（第 2 轮评审后改为逐项明确归类）：分「资金术语」与「普通」两段，每段列前缀、单列的键与通知模板编码，与本条一致；后台权限守卫与 CI 都读它，不按键名另猜，文件与本条不一致时以本条为准修文件。`contracts/texts.default.json` 的每个键、notify-templates 的每个模板编码都必须恰好落在其中一段：没有归类，或同时落在两段里，CI 失败；新键、新模板必须先归类才能合入。关键词扫描不再决定归不归资金术语，只作辅助核对：归为普通、而文案带金额变量（④）、用到术语表的词（⑤）或含「返利」「收益」「提现」「到账」「余额」「冻结」「扣回」「结算」「入账」「抵扣」之一的，须在例外表写一条理由，没有理由 CI 失败（例：`clipboard.prompt`「检测到商品链接，查返利？」只是请用户去查，不说有没有返利；`link_landing.invalid`「链接已失效」说的是链接；`agent.disclaimer.commission` 说的是平台从商家得到的佣金；`perm.push.card_hint` 是通知权限的用途说明）。归类与例外表的改动按资金类评审。
  - 写入口统一（第 2 轮评审后补）：能改文案键或通知模板的每个入口——字典编辑、字典与 `texts` 的导入（含上传文件）、`texts` 整体更新（一次提交整份）、通知模板编辑、批量修改（批量替换、批量发布）、回滚到历史版本——都调用同一个键级权限检查（同一份实现，读同一份 `specs/fund-term-keys.yaml`）：逐一取这次请求实际改动的键与模板（新增、改值、删去覆盖值都算；整体更新与导入只比较有变化的项），任一项属资金术语而操作人没有 `content.fund_terms`，整个请求拒绝、一项都不保存，审计记下被拒的键；清单里查不到的键或模板按资金术语处理，并提示先归类。导入与整体更新不因「整份提交」放宽，批量修改也没有豁免。
  - 权限：修改清单里的键与模板须有后台权限点 `content.fund_terms`（规划/04 §11.2），审计记录标「资金术语」并存前后值（2026-11-23 起不做二次验证，BR-ID-34）；只有普通配置权限 `config.general` 的账号改不了这些键，只有 `content.article` 的账号改不了这些通知模板，保存被拒并写审计。保存时照常过禁用词与变量校验。帮助中心与返利规则文章不是文案键，仍归 `content.article`，靠禁用词校验与配置变量渲染数值（BR-TEXT-13）约束。BR-TEXT-14 表 D 的隐私与权限文案键另归 `content.agreement`，不在本范围。

**JumpTip**：
- 展示次数与已读记录按 BR-ATTR-21（每用户每平台首次外跳前 1 次，服务端记已读）。（G-13 默认处理，待运营确认；原「前 3 次、设备本地计数、不分平台、prefs.jump_tip_off」已删除。）
- 正文至少含「在打开的商品页直接下单」。「点击后 {click_valid_days} 天内下单有效」与「中途点其他返利链接可能导致丢单」两句，以及 BR-ATTR-21 列的另外两种提醒（不要加购后隔天再买，不要领他人的淘礼金），在对应平台的 规划/09 归因项验证通过后，按平台开关 jump_tip.&lt;platform>.claims_enabled（默认 off）启用；未验证平台不展示有效天数，也不写这几句提醒；开关打开以后，还没有验证的那一句照旧不写。

例：config.texts 未配置 order_reason.EXPIRED_CLICK.desc，字典值为「点击链接超过 {click_valid_days} 天才下单」，接口未下发 click_valid_days（null）→ 变量缺失，回落包内默认；包内默认同样含该变量 → desc 隐藏、只显示 title，并上报 text_var_missing（key=order_reason.EXPIRED_CLICK.desc，变量 click_valid_days）。变量值为 0（如 {n}=0）→ 正常渲染。（原例用 order_status.RECEIVED.hint 与维权中的 null；双状态下维权中是独立的 display_status=RIGHTS_PENDING，WAITING 订单不存在 expected_credit_date 为 null 的分支（BR-FUND-02，G-14），故换例。）

同步落点（第 4 批商品卡金额按钮）　规划 03 §10.2、§10.5，`design/specs/app-search.md` §2、§3（已同步 2026-12-16）。

#### BR-TEXT-13 细则 · 禁用词与合规表述

- 状态：已确认（拍板第二批 TRADE-18：价格与返利类词按当前默认上线，法务意见出来后只改字典与 specs/banned-words.yaml；AI-17：佣金披露文案开例外；JEV-05：语义预检只标黄提示。原为待决策：默认值含待法务确认的词与降价模板）
- 默认值：F-PRIV-09 原清单（全网最低、历史最低、最便宜、最高返利、稳赚、必返）已定；新增「最低价」「返利到账」「佣金」与「比价」字段白名单为默认；「返利最高」「最高返」「原价」（BR-PRICE-18 提出，待法务确认）与「待结算」「结算中」「返现」「充值」「备付金」（资金类用户侧禁用词，原列于 BR-FUND-17，现只在本条维护）确认前默认启用；降价白名单模板待法务确认，确认前使用不含「最低」的中性表述。理由：宁可多拦，误伤只需改写文案，漏拦有广告法风险；清单只在本条维护，避免三处各列一份。
- 决策人：法务
- 依赖平台能力：无
- 取代：
  - 规划/01 F-PRIV-09：「禁用词：全网最低、历史最低、最便宜、最高返利、稳赚、必返（本条补入新增词、字段白名单与归一化规则）」
  - 本条原资金类清单中的「预估收益」「已结算」（2026-09-30 按 C-02 负责人决定移出：结算前称「预估收益 / 预估返利」、结算后称「已结算」为用户侧术语，BR-TEXT-01；变更记录 §3 C-02 行）；「待结算」「结算中」保留禁用，理由见 BR-TEXT-01 细则
- 来源：规划/01 §1、F-PRIV-09、F-SHARE-02；规划/06 Q-F4；PRD v2.1 §10.14、§10.19、§15；参考_花卷云功能查漏底稿 §17；docs/changes/20260930-拍板第一批.md §3（C-02 行）；docs/changes/20261001-拍板第二批.md（TRADE-18、AI-17、JEV-05）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 禁用词表 specs/banned-words.yaml：每个词列出 scope（user_visible）与 allow_keys（dict key 通配），CI 与后台按 key 判定。
- 一处维护：BR-PRICE-18 只列价格与返利类用词及改写方式，资金术语含义只在 BR-TEXT-01 维护（BR-FUND-17 不再列词）；各处提到的禁用词以本条清单为准，新增词只改本条与 specs/banned-words.yaml。「结算补差」「结算金额调整」等字典文案不含上述资金类词（子串不命中），无需白名单。
- 「比价」allow_keys：order_reason.PRICE_COMPARE.title|desc|summary（summary 按 BR-TEXT-22 拼法为「比价订单，详情见卡片。」，Agent 订单模板复述标题，2026-11-08 编排裁定 D10-941 增补）、rebate_basis=price_compare_risk 的订单状态 hint（order_status.PAID.hint 的比价变体；2026-11-05 起停用：订单页不再出比价风险提示，BR-TEXT-03），以及渲染了上述字段的推送 / 站内信（ORDER_INVALID、CLAWBACK）；2026-11-05 增补：订单的「比价订单」标识 order.tag.price_compare（该键只出现在订单列表与订单详情，不进推送与站内信，BR-TEXT-03；docs/changes/20261105-返利按接口实际金额展示.md）；2026-10-03 增补（功能对照 G-09）：下单前的比价无返利文案 no_rebate.price_compare、no_rebate.price_compare.confirm（BR-TEXT-14 表 C；2026-12-09 起保留不用，D-33），订单比价说明 order.price_compare.hint（BR-TEXT-03），以及 /v1/config.help_links.price_compare 指向的那一篇帮助文章的标题与正文（按文章 ID 放行，只这一篇）；2026-11-26 增补（`docs/changes/20261126-同类实践对照补缺.md`）：订单详情比价行内说明弹窗的 `order_detail.price_compare.summary_title`、`order_detail.price_compare.summary_body`（只解释什么是比价订单，不进推送与站内信），以及拼多多比价风险一键收藏与本机冷却提醒的 `pdd.compare_reminder.scheduled`、`pdd.compare_reminder.notify_body`（2026-12-09 起保留不用，D-33；BR-TEXT-03、BR-TEXT-14 表 C；其中 `.notify_body` 仅用于本机本地定时通知、不进服务端通知模板；`specs/banned-words.yaml` 已登记）。卖点、广告位、分享标题、应用商店描述命中。卖点统一表述为「找货 + 返利透明」（2026-12-30 去掉「丢单兜底」：订单找回 2026-12-18 起停用，00 D14）。
- 归一化例：「全 网 最 低！」→ 命中「全网最低」。
- **归一化**（2026-10-03，功能对照 G-95；原写「去空白与标点」，「`~`」这类符号与零宽字符不一定被去掉；第 1 轮评审后加第 ② 步；第 2 轮评审后第 ③ 步加组合附加符 Mn、Me；第 3 轮评审后第 ③ 步再加间距组合附加符 Mc）：白名单剔除之后，按下面的固定顺序处理剩余文本——① Unicode NFKC；② 去掉 Unicode 默认可忽略字符（Default_Ignorable_Code_Point）：组合字形连接符 U+034F、变体选择符 U+FE00–U+FE0F 与 U+E0100–U+E01EF、谚文填充符（U+3164 经 ① 变为 U+1160）等，它们不显示，其中有的不属于下一步的类别（U+1160 是 Lo），漏掉就能夹在词中间绕过；③ 去掉 Unicode 类别为 Z（空白与分隔符）、P（标点）、S（符号：数学符号、货币符号、修饰符号与其他符号，含「`~`」「～」「★」「♥」与表情符号）、Mn（非间距组合附加符，如组合尖音符 U+0301、组合下划线 U+0332）、Mc（间距组合附加符，如天城文元音符 U+093E、泰米尔文元音符 U+0BBE）、Me（围绕组合附加符，如组合圆圈 U+20DD、组合键帽 U+20E3）、Cf（格式字符，含零宽空格 U+200B、零宽非连接符 U+200C、零宽连接符 U+200D、U+2060、U+FEFF）与 Cc（控制字符）的全部字符；④ 英文字母转小写。保留字母、数字与汉字。M 类（Mn、Mc、Me）放在 ① 之后去：能与前一个字母合成的附加符已由 NFKC 合成为一个字母（如 e 加 U+0301 合成 é），不受这一步影响；附加在汉字上的合成不了，看得见却不是默认可忽略字符，第 2 轮评审前会原样保留（「佣\u0301金」显示为「佣」上带一个尖音符再接「金」，命中不了「佣金」），Mc 在第 3 轮评审前同样保留（「佣\u093E金」显示为「佣」后面跟一个天城文元音符再接「金」）。去掉 Mc 也会去掉天城文、泰米尔文等文字里的元音符，只影响拿去匹配的那份文本；禁用词表里没有这些文字，不会因此多命中。例：「`佣~金`」「佣\u200B金」（中间是零宽空格 U+200B）「佣★金」都命中「佣金」；「佣\u034F金」「佣\uFE0F金」（中间分别是 U+034F、U+FE0F）也命中「佣金」，「最\u3164低价」命中「最低价」；「佣\u0301金」「佣\u20DD金」（中间分别是 U+0301、U+20DD）命中「佣金」，「最\u0332低价」命中「最低价」（第 2 轮评审后补）；「佣\u093E金」（中间是 U+093E）命中「佣金」，「最\u0BBE低价」（中间是 U+0BBE）命中「最低价」（第 3 轮评审后补）；「最·低·价」命中「最低价」；「全网 最低！！」命中「全网最低」；不含禁用词、带键帽符号的「1\uFE0F\u20E3 号福利」（数字 1 后面跟 U+FE0F、U+20E3）照常放行；不含禁用词、带 Mc 的印地语词「\u0939\u093F\u0902\u0926\u0940」（Hindi，其中 U+093F、U+0940 属 Mc）照常放行（第 3 轮评审后补）。归一化只作用于拿去匹配的那份文本，展示、保存与下发的仍是原文，一个字符都不改。CI 文案扫描（含 Agent 固定话术与模板）与后台保存校验调用同一个归一化函数（同一份实现、同一版 Unicode 字符属性数据），不在两处各写一版；测试向量与 specs/banned-words.yaml 放在一起（上面各例都在向量里，含 U+034F、U+FE0F 两条，第 2 轮评审后补的 U+0301、U+20DD、U+0332 三条，第 3 轮评审后补的 U+093E、U+0BBE 两条，以及应当放行、原文不变的 U+FE0F、U+20E3 两条与带 Mc 的印地语词一条），两处的单测都跑同一组向量。白名单（allow_keys 与按文章放行）仍按原文匹配，不受本步骤影响。
- **降价表述（待法务确认）**：规划/01 §1 已写明「最低价」有《广告法》与《互联网平台价格行为规则》风险。法务确认前价格历史组件只用「自 {start_date} 以来我们记录到的价格：当前 {current}，曾为 {low}」，不出现「最低」二字，无白名单；法务同意后才启用白名单模板，正则（原文匹配）`^自 ?\d{4}-\d{2}-\d{2} ?以来我们观察到的最低价`，start_date 固定 YYYY-MM-DD 完整格式，不适用 BR-TEXT-11 相对格式。组件本身归 BR-PRICE / Watch。价格走势的「近 30 天最常见价」（负责人 2026-11-04 加，docs/changes/20261105-商品详情v3定稿.md）是中性统计，不是降价表述：与「当前」并排成两个数据块，界面不用任何比较词，不写「划算」「最低」「最佳」，不算涨跌百分比与差额，也不拼进上面的模板句（模板一字不改）；统计口径见 BR-WATCH-19 细则「商品详情价格走势的最常见价」；法务意见出来后按字典改。
- 虚拟数据：虚拟原价、虚拟剩余名额、佣金头条播报、手填浏览数一律不做；淘礼金剩余份数必须来自接口实时值。首页公告条只展示公告 CMS 的内容，收益播报、成交播报、商品弹幕、写死的成团数同样不做（规划/07 §2、§5，规划/03 §6.3；2026-10-03 功能对照 G-33，07 原写「头条播报 P1」已按本条更正）。用真实数据做同类播报不属于虚拟数据，但同样默认不做；要做须负责人决定并先过隐私评估（2026-10-03 按编排会话裁定，负责人 2026-10-06 确认，规划/06「功能对照待确认」）。热销榜页原样展示平台接口返回的销量字段（口径随平台，以 规划/09 登记为准）不属于虚拟数据，也不是上句的播报；不得自算、估算或补造，接口没有该字段时不显示（负责人 2026-10-05 确认，docs/changes/20261004-设计方向第三轮.md §7 A）。商品详情同样只原样展示接口给的销量与店铺评分（拼多多销量 sales_tip 与描述 / 服务 / 物流三项等级、京东店铺等级；负责人 2026-11-04 定先上拼多多，按平台开关、09 实测登记后上线，01 F-PROD-05），不自算、不估算、不补造，没有就不显示（2026-11-05，docs/changes/20261105-商品详情v3定稿.md）。
- 首页公告条的关闭与内容版本（2026-10-03，功能对照 G-91；第 1 轮评审后从 规划/03 §6.3 收拢到本条，条目形状见 规划/04 §6.2 `NoticeItem`）：
  - 条目标识：static 数据源的条目由后台在新建条目时生成 item_id，之后改文字、改时间、调顺序都不变，删掉再建算新条目；api 数据源的条目 item_id 就是公告文章的 id。
  - 内容版本：正整数，从 1 开始，由服务端在保存时维护，运营不手填。用户看得到的内容变了——公告文字、跳转目标——就 +1；把「能否关闭」从可关闭改成不可关闭也 +1，让已经关掉它的用户重新看到这条要紧的通知；只改生效区间、调顺序，或从不可关闭改成可关闭，都不 +1。api 条目的内容版本按同一规则单独维护，不用文章自己的修订版本号。
  - 生效区间：每条有生效时刻，失效时刻可以为空（一直显示到下线或删除）；api 条目分别取公告的发布时刻与下线时刻。不可关闭的条目必须有失效时刻，缺失时后台保存返回 20001（data.fields 指向失效时刻），不能长期占位。服务端只下发当前处在生效区间内的条目，客户端按本机时间再过滤一次，过了失效时刻立即隐藏，不等下一次拉取。
  - api 条目的取值（2026-10-16 编排裁定 F1-02f，`docs/changes/20261017-内容模块实现回写.md`；字段来源见 规划/04 §6.2 `NoticeItem`）：公告条文字取公告文章的标题，跳转目标固定指向该文章本身（帮助文章页加 article_id；文章表没有单独的公告文字与跳转目标列，运营要自定需规划加列）。「已发布」= 文章状态为 published 且发布时刻已到，定时发布未到不下发。生效区间按半开区间 [发布时刻, 下线时刻) 判定，到下线时刻那一刻就不再下发；整篇下线怎么表示由后台写入方定（该文章全部版本都离开 published）。不可关闭又没有下线时刻、或标题为空的脏行不下发、不报错；点进公告条打开的文章详情不受生效区间限制。
  - 关闭记录：可关闭的条目有关闭按钮，不可关闭的没有。用户关掉后在本机按「卡片 id + item_id + 内容版本」记录：内容版本没变就不再出现，变了重新出现，换一条新公告照常出现。记录只在本机，不上报、不跨设备同步；清除缓存不清这项记录（规划/03 §4.3）。全部条目都关闭或过期时整张卡隐藏，不显示空壳（规划/01 F-HOME-05）。
- 榜单类词（2026-10-03，功能对照 G-34；按功能对照 Q-27 默认 A 写，负责人 2026-10-06 确认，规划/06「功能对照待确认」）：「高佣」「收益榜」在用户侧禁用。这两个词说的是按平台能拿多少佣金排序，出现在用户界面等于告诉用户这个榜不是按商品卖得好不好排的。「热销」「热推」「销量榜」不禁。后台与报表字段不校验这两个词（BR-WDR-29 的风险标签名里有「高佣」）。首页物料流与榜单可以选用哪些联盟频道，见 BR-TEXT-17 细则「联盟物料频道」。
- 分销用语（2026-12-30 补入）：清单里这一类的 8 个词来自 BR-INV-20，用户可见文案与后台、报表字段都校验，后台保存或回滚命中即拒。「下线」只对 `error.30701` 放行：那句说的是内容下架，不是层级。后台界面里文章与内容的「下线」同样是下架的意思，不算分销用语；这类字写在界面源码里，不经过后台保存校验。文章、通知模板里要说内容下架，写「下架」。说「法定代理人」「手机运营商」也会命中，要换说法；协议正文不走这项检查。
- 分销用语与 AI 助手的回答（负责人 2026-12-30 选「AI 只过滤五个无歧义词」，`docs/changes/20261230-分销用语过滤范围.md`）：模型的说明文字（BR-AI-06）只按总代、合伙人、团队业绩、团队奖、分红过滤；代理、运营商、下线有日常含义，不用于过滤回答。
- 后台命中返回 20001（data.fields 指出字段与命中词）。Agent 生成内容的禁用词处理见 BR-AI。
- 「佣金」例外（AI-17）：allow_keys 含 agent.disclaimer.commission（「推荐商品含推广链接，购买后本平台可能获得佣金」，BR-AI-10），只按原文整体匹配剔除；其他用户可见位置出现「佣金」仍命中。
- 2026-11-05 商品详情 v3 新增与改定的文案（BR-TEXT-14 表 C 的 `btn.buy.rebate`、`btn.buy.rebate_unknown`、`no_rebate.notice`、`coupon.*`、`product.gallery.*`、`platform.tag.*`、`shop.*`、`price_trend.*` 新键与 `feedback.*`；同日审查后新增或改写的 `favorites.no_rebate.notice`、`favorites.no_rebate.clear`、`jd.plus_note`、`deletion.cooling.readonly_note`，收尾审查后补核）已逐条对本条词表核对，没有命中；负责人原话里的「购买返现」因「返现」是资金类禁用词，改写为「购买预估返」（BR-PRICE-05「预估返」短标签，docs/changes/20261105-商品详情v3定稿.md）。
- 2026-11-06 设计标准整改 DSX-01 新增的通用状态键（BR-TEXT-14 表 C 的 `state.loading`、`state.load_failed.title`、`state.load_failed.desc`、`state.timeout`、`state.retry`、`state.empty.default`、`state.value_missing.a11y`）已逐条对本条词表核对，没有命中。
- 2026-11-26 同类实践对照补缺新增的 10 个文案键（BR-TEXT-14 表 C 的 `share.save_images.partial / .failed`、`order_detail.price_compare.summary_title / .summary_body / .view_article`、`pdd.compare_reminder.btn / .scheduled / .no_perm / .notify_title / .notify_body`）已逐条对本条词表核对：4 个含「比价」的键已登记入上文「比价」`allow_keys`，其余 6 个键无命中（`docs/changes/20261126-同类实践对照补缺.md`）。
- 2026-12-06 App 界面二次改进稿回写新增与改写的文案（BR-TEXT-01 的 `earnings.view_orders`，BR-TEXT-14 表 C 当日新增各行与改写的 `favorite.added`、`ledger.title`、`me.grid.*`，`docs/changes/20261206-App界面二次改进稿回写.md`）已逐条对本条词表核对，没有命中；价格半屏的输入框标签与报错按本条与 BR-PRICE-18 细则写「价格下限 / 价格上限」，没有沿用定稿 `SearchFilterPrice-v2` 的原字「最低价 / 最高价」；表 B `30303.below_min`「单笔最低提现 {min_amount}」扩到提现页常驻限额说明，说的是提现的最低金额，不是商品价格，不含「最低价」，照旧。
- 2026-12-08 App 界面第 3 批回写新增的 13 个文案键（BR-TEXT-14 表 C 的 `clipboard.sheet.*`、`clipboard.invite_saved`、`favorites.delete_confirm.title`、`link_landing.quoted_at`、`link_landing.invalid_reason.*`、`rank.empty.*`、`buy.cancelled.price_updated`、`agent.card.quoted_at`，`docs/changes/20261208-App界面第3批回写.md`）已按本条的归一化规则逐条对词表（含「比价」）核对，没有命中；同批只改用处、不改文字的 `state.timeout`、`settings.clipboard_auto`、`perm.clipboard.purpose`、`agent.disclaimer.commission`、表 A 30131、30132 不涉及新文字。`agent.disclaimer.commission` 加到 AI 推荐卡 ⓘ 说明里仍是同一个键、同一句原文，仍按上文「佣金」例外整体放行，不扩大例外范围。
- 2026-12-09 商品卡去掉无返利、下架、失效三类状态新增的 `favorites.unavailable.notice`「有 {count} 件收藏的商品暂时看不到」（BR-TEXT-14 表 C，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）已按本条的归一化规则对词表（含「比价」）核对，没有命中；同次只改用途、不改文字的表 A 30121、30141 与表 C 各键不涉及新文字。
- 2026-12-09 外部链接没有返利要明说新增的 `error.30148`「这件商品暂无返利」（BR-TEXT-14 表 A，与已登记的 `no_rebate.notice` 同一句，不新写字）已按本条的归一化规则对词表（含「比价」「佣金」「返现」）核对，没有命中；同次只改用途、不改文字的表 A 30132、30141、50303，表 C `pdd.parse_failed`、`platform_no_rebate`、`no_rebate.notice`、`btn.search_similar`、`clipboard.sheet.title_multi`，BR-TEXT-22 `agent.notice.quote_failed`、`agent.notice.price_unavailable` 不涉及新文字。
- 语义预检（JEV-05；原定 W4 随后台配置中心上线，还没做）：运营在后台保存文案（dict、texts、notify-templates、share 模板、pages、articles、商品池自定义标题）时，在禁用词校验之外调用 Jev 判断是否有变相说法（如「史低」「躺着也能返」暗示全网最低或稳赚、团队与层级说法、冒充平台官方）；命中只标黄提示，不拦截保存、不返回错误码；Jev 关闭、超时或不可用时静默跳过。只发送运营文案，不含用户个人信息（BR-AI-14）。禁用词硬拦截仍只按本条词表。
- 已同步（2026-10-01）：08 README §1.2 末段「用户侧禁用词（「返利到账」「佣金」「预估收益」「已结算」「返现」等）」删去「预估收益」「已结算」；specs/banned-words.yaml 建立时按本条现清单；规划/01 F-PRIV-09 只列原 6 个词，不需改。

例：运营在分享模板写「#标题# 全网最低价 #券后价#」→ 保存返回 20001「命中禁用词：全网最低、最低价」。字典 order_reason.PRICE_COMPARE.desc 含「比价」→ 通过；首页 banner 标题「比价神器」→ 命中。

#### BR-TEXT-14 细则 · 错误与降级话术

- 状态：默认假设（原标已确认；与 BR-PRICE-14 在 30142 上冲突（C-03），不满足「无争议」，删行后待 C-03 确认）
- 默认值：下表文案与动作为代理补全的默认值（依据 规划/03 §4.2、规划/04 §7）；码号以 08 §13.11 为准（04 §7 与之逐行一致）；30142 已废弃（BR-PRICE-14），券失效的提示与处理按 BR-PRICE-14，本表不再列 30142；表外码按本条通用规则兜底。
- 决策人：代理可自定（码号分配按 C-03，由负责人确认）
- 依赖平台能力：无
- 取代：
  - 规划/03 §4.2：「30131 显示「暂不支持该平台」；50301「该平台维护中」」
  - PRD修订_后端功能规划 7 降级表：「Agent 搜索故障「××平台暂时查不到」」
  - 本表 2026-12-09 前写法（负责人 2026-12-08 批注去掉无返利、已下架、已失效三类卡，2026-12-09 定 D-30～D-35，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：表 A 30121 的动作「【仍去购买（无返利）】（BR-PRICE-08）」；30141 的动作「不外跳，卡片置灰（availability=off_shelf）；卡上给【搜相似商品】（`btn.search_similar`，不随卡片置灰；BR-PRICE-08 细则「搜相似商品」，2026-10-21）；Agent 场景另追加「换一批」（BR-PRICE-14）」；表 C「淘宝本次打开方式领不到券·确认弹窗」要点末句「无券价下没有返利时另说明当前暂无返利」；`btn.search_similar` 用途「识别结果为「商品已下架」的卡片上，以及点购买时下架（30141）而置灰的卡片上也出现」与「比价无返利仍用上一行的【看看相似商品】」；`agent.refresh_batch` 用途「下架卡与券失效时 Agent 场景追加的【换一批】」。`favorites.no_rebate.notice`、`no_rebate.price_compare.*`、`pdd.compare_reminder.*` 的原用法留在各行「以下是 2026-12-09 前的用法」里，`favorite.invalid`、`favorite.invalid_desc` 的原用法写在各自那一行
- 来源：规划/03 §4.2、§7.2；规划/04 §7；规划/02 §14；PRD v2.1 §10.5、§10.9；PRD修订_后端功能规划 2.12、7；PRD修订_双品牌与Agent找货 3.5、3.9；docs/changes/20261001-拍板第二批.md §8 ADD-01、ADD-02、ADD-07；拍板第二批 §8 ADD-08（30101 / 30102 auth_unavailable 文案与按钮）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）；2026-12-18 AI 助手第 4 批对话页四个键：规划/03 §7.5、本目录 BR-AI-15 细则与 13 的 AI 助手界面文案键一行（已同步 2026-12-18）；`contracts/texts.default.json` 与 `specs/fund-term-keys.yaml` 待契约线入字典时补

**找回停用后的文案**（2026-12-18 起不做订单找回，00 D14，`docs/changes/20261218-不做订单找回改为订单帮助.md`；键名保留、不复用）

- 不再用到新页面上，只留给旧版客户端：表 A 30201～30206，表 B 30202.\*、30203.\*；表 C 的 `claim.guide.*`、`claim.records.*`、`claim_reject_reason.<CODE>.title`、`agent.card.claim_draft.*`、`help.claim_guide.*`、`me.grid.find_order`、`find_order.title`；BR-TEXT-09 的 CLAIM_RESULT。
- 下面几句还在告诉用户可以找回，除 `error.30409` 一行外都要换掉。建议写法是代理起草，实现时补登。

| 用在哪里 | 现在的文字 | 建议 |
| --- | --- | --- |
| 订单页入口、置顶行、「订单同步中」卡（`order_list.claim_entry`） | 未跟单？去找回 | 订单帮助。iOS 已用这个字，键名 `order_list.help_entry` 还没登记进契约字典 |
| AI 查不到订单（BR-TEXT-22 `order_list.empty`） | 没有找到符合条件的订单，可到订单页查看，或提交找回。 | 去掉「，或提交找回」 |
| 鸿蒙版淘宝走网页 | 鸿蒙版可能影响返利跟踪，如未显示订单可申请找回 | 去掉后半句 |
| 淘宝授权失效的说明（BR-TEXT-05 RELATION_INVALID） | 重新授权后可提交找回 | 待补 |
| 识别不了用户的平台（`claim_required`） | {platform_name}返利需下单后提交订单号认领 | 等兜底办法定了再写（BR-ATTR-06） |
| 首页「订单没显示怎么办」卡（文字写在首页配置里，没有文案键） | 订单没显示怎么办｜填订单号找回 | 标题改「订单帮助」，去掉副标题，点开进 `Help`。iOS 已这样显示 |
| 帮助中心的分类名（`help.section.orders_claims.name`） | 订单与找回 | 订单 |
| 订单列表没有订单时的说明（安卓、鸿蒙自带的文字，契约字典没有键） | 通过凑狸领券下单后，订单会显示在这里；下单后没看到，可以点「去找回」提交 | iOS 已改成「通过凑狸下单后，订单会显示在这里。看不到订单？点「订单帮助」查看原因。」 |
| 不能补填邀请人（`error.30409`） | 已有订单、找回申请或邀请记录，不能补填或修改邀请人 | 不改（2026-12-29，原写「去掉「、找回申请」」）：以前提交过的找回申请仍会触发这个码（BR-INV-07），去掉会说错原因 |

**表 A · 错误码文案**（键 error.&lt;code>；码值、含义、可重试以 13 §13.11 为准，本表只维护文案与按钮；「—」表示静默处理、不弹提示；变量缺失按 BR-TEXT-12 回落，带变量的行另给「包内默认」，保证变量缺失时仍有提示）

| 码 | 文案（字典默认） | 包内默认（变量缺失时） | 动作 |
| --- | --- | --- | --- |
| 10001 | 请先登录 | 同左 | 跳 Login，成功后恢复 pending_action；提现等四个敏感操作（BR-ID-10 细则「不适用的动作」）不自动恢复，登录后回到发起页，该次提交结果未知时进入待确认状态（表 C pending_confirm.\*，BR-ID-10 细则） |
| 10002 | — | — | 单飞刷新后重放；刷新失败按 10404 |
| 10003 | 请先完成二次验证 | 同左 | 用户侧弹 StepUpSheet、验证方式按 BR-ID-08（已绑手机号用短信，未绑手机号的注销用第三方重新授权），后台按 data.tier 弹验证（sudo 或 strict，验证方式为本人已开启的短信或动态码，BR-ID-34；2026-11-23 起），验证后重放；data.reason=verify_phone_missing 取表 B 子键。文案不写验证方式，用户侧与后台共用（2026-10-06 Codex 评审后改，代理补全的默认，待负责人确认；原文案「为保障资金安全，请先完成短信验证」） |
| 10004 | 请先阅读并同意相关授权 | 同左 | 按 data.consent_type 弹对应同意组件（组件内文案见 BR-ID-11、BR-ID-12、BR-ID-14；labor_agreement 弹劳务协议签署页，BR-WDR-31）。原请求是提现申请等四个敏感操作时（BR-ID-10 细则「不适用的动作」），不论哪种同意类型，同意或签署后回到发起页（提现回到 Withdraw、保留已输入金额），由用户重新点【提交】，不自动重放（BR-WDR-07 细则，2026-10-03 功能对照 G-12）；该次提交结果未知时回到发起页进入待确认状态（表 C pending_confirm.\*，BR-ID-10 细则） |
| 10005 | 请先绑定手机号 | 同左 | 跳 BindPhone，完成后恢复 pending_action；提现等四个敏感操作同 10001 |
| 10006 | 账号已被限制使用 | 同左 | 封禁说明页（原因类别 + 申诉入口，文案见 BR-TEXT-23） |
| 10007 | 账号注销处理中 | 同左 | data.stage=冷静期时跳注销进度页（可撤回），不弹本提示 |
| 10008（新增，2026-10-06；13 §13.11 登记） | 账号或密码不正确 | 同左 | 后台登录第一步；不区分账号不存在（代理补全的默认，待负责人确认） |
| 10009（新增，2026-10-06；13 §13.11 登记） | 连续输错次数过多，账号已锁定，请在 {unlock_time} 后再试 | 账号已锁定，请稍后再试 | {unlock_time} 取 data.locked_until，按 BR-TEXT-11 的未来时间格式；登录按钮保持可点（代理补全的默认，待负责人确认） |
| 10010（新增，2026-10-22 CT-26c；13 §13.11 登记） | 需要先核实是你本人 | 同左 | 按 data.method 打开 Reverify（表 C reverify.*）；通过后回到原页面，由用户重新提交，不自动重放（BR-WDR-01 细则、BR-WDR-07）；manual 只提示联系客服（代理补全的默认）；并号的 10010 不打开 Reverify，见 BR-ID-06 细则「待加验账号」（2026-11-09，编排裁定 D10-1109） |
| 10401 | 请求已失效，请重试 | 同左 | 不自动重放，上报埋点 |
| 10402 | — | — | 重新注册设备后重放 1 次；仍失败按「其他 5xxxx」 |
| 10403 | 请在 App 内操作 | 同左 | 不跳登录 |
| 10404 | 登录已失效，请重新登录 | 同左 | 清会话，跳 Login；会话过期、被吊销、被踢下线（含后台改手机号后全部设备退出，BR-ID-44，2026-10-22 自 BR-ID-06 细则「客服代办换号」拆出）都只用这一句，不单独说明原因（负责人 2026-10-05 确认，docs/changes/20261005-比价说明与界面默认项.md §2；原文案「登录已过期，请重新登录」） |
| 10405（新增，2026-10-03 功能对照 G-24；13 §13.11 登记） | 当前版本过低，请更新后继续使用 | 同左 | 进入 ForceUpdate 全屏拦截页（规划/03 §4.1）：标题与说明优先用版本检查接口返回的 update_title、update_notes，本文案作兜底；按钮（app_update.go_store）跳应用商店，另有「隐私政策」与「注销账号」（冷静期内为「撤销注销」）两个次要入口（表 C；内测包没有后一个）；本机版本不低于 data.min_supported_version（或它为 null）而会话是受限作用域时，不进入强更页、不显示本文案（版本并不低），先刷新令牌，由用户重新操作（BR-ID-01 细则「受限会话」，第 2 轮评审后补；null 只出现在最低版本配置删除之前签发的受限令牌上，这一分支为第 3 轮评审后补）；不重放原请求；结果未知的那几类提交升级后仍是待确认，由用户确认或放弃上一笔（BR-ID-01 细则「最低支持版本的接口层拦截」、BR-ID-10 细则） |
| 20001 | 填写内容有误，请检查 | 同左 | data.fields 所列字段旁标红 |
| 20002 | 验证码错误，请重新输入 | 同左 | 后台登录第二步与首次绑定按 data.reason 取表 B 子键（2026-10-06） |
| 20003 | 验证码已失效，请重新获取 | 同左 | 后台动态码同码重放按 data.reason 取表 B 子键（2026-12-22） |
| 20004（新增，2026-10-03 功能对照 G-04；13 §13.11 登记） | 授权未完成，请重新授权 | 同左 | 第三方登录或第三方重新授权的凭证或授权尝试无效、已过期或已使用（BR-ID-04、BR-ID-08），对外不区分具体原因；回到登录页或二次验证面板，由用户重新发起第三方授权，不自动重放；data.reason=identity_mismatch 取表 B 子键 |
| 20005（新增，2026-10-22 CT-26c；13 §13.11 登记） | 没有核实通过，还可以再试 {fail_remaining} 次 | 没有核实通过，请检查后再试 | 留在 Reverify；{fail_remaining} 取 data.fail_remaining，取不到用无变量版；次数用完后按 10010 method=manual 显示 reverify.id.fail_limit（代理补全的默认） |
| 20901 | 请求内容有变化，请重新提交 | 同左 | 生成新幂等键，由用户重新提交 |
| 20902 | 状态已变化，请刷新后重试 | 同左 | 刷新详情 |
| 20903（新增，2026-10-03 第 2 批第 3 轮评审后；13 §13.11 登记） | 上一次提交已放弃，没有被处理 | 同左 | 结束该键的待确认状态，恢复提交入口，由用户重新提交（新幂等键）；不重放（BR-ID-10 细则「敏感操作的幂等键」） |
| 30101 | 完成淘宝授权，才能识别你的订单 | 同左 | AuthSheet |
| 30102 | 淘宝授权已失效，请重新授权 | 同左 | AuthSheet |
| 30103 | 当前淘宝账号暂不能获得返利，请联系客服 | 同左 | 【仍去购买（无返利）】【联系客服】 |
| 30104 | 授权已过期，请重新发起 | 同左 | 重新获取 auth_url 后发起授权（BR-ID-17） |
| 30111 | 完成拼多多授权，才能识别你的订单 | 同左 | AuthSheet |
| 30121 | 京东这个商品暂不支持返利 | 同左 | 不外跳，不给无返利购买；给【搜相似商品】（`btn.search_similar`），排法与 30141 完全一样、只是提示句换成这一句：列表卡收起，顶部轻提示是这一句、带【搜相似商品】；详情页保留标题，出这一句，【搜相似商品】放在原购买按钮的位置；剪贴板识别半屏同 30141；以上几处【搜相似商品】是唯一的按钮；Agent 场景不改历史卡，在对话末尾追加这一句与【换一批】【搜相似商品】，用户粘贴进对话的查返利卡只带【搜相似商品】（负责人 2026-12-09 定 D-35 c：30121 是我方转不了链、拿不到带用户归因的链接，所以不跳转；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`，原动作见本条「取代」；BR-PRICE-08） |
| 30131 | 暂不支持这个链接或平台 | 同左 | 按钮「用商品名搜索」：同 30132（拍板第二批 TRADE-07「识别不到具体商品时一律报错并给『用商品名搜索』按钮」；2026-11-05 编排 D10-656 补齐此列）；手动粘贴命中后台按平台关掉识别的链接或口令时（本机过滤、不上传，BR-ID-16 细则「服务端开关」①）也用本句与按钮（2026-12-08，原写「该平台暂不支持」，改进稿第 3 批 X-29） |
| 30132 | 这个链接或口令暂时识别不了（2026-11-06 编排 D10-666 ②：原文只说口令，链接识别不了也用这一句，改为通用说法；契约字典随 D10-664 S-01 同步） | 同左 | 按钮「用商品名搜索」：预填口令文本中「」内或首行商品名，提取不到则搜索框留空；查返利目的的手动粘贴本机提取不出链接或口令（含剪贴板为空）时，不发请求也照常显示本句与按钮，这时不预填、搜索框留空（负责人 2026-12-08 定 D-28 选 A，规则在 BR-ID-16 正文「候选提取与上传」与细则，`docs/changes/20261208-App界面第3批回写.md`）。联盟答这件商品不可推广不用本码，出 `no_rebate.notice`（BR-PROD-05 细则「结果分类」④、BR-PRICE-08）；我方权限或口径不够（没有口令解析等权限、淘宝数字 ID 回 50001、京东没有 sceneId=2 等）、口令过期（含大淘客 200003）仍用本码，不说没有返利（BR-PROD-05 细则「各平台报错的归类」；我方权限或口径不够那一类也用本句、不改说链接级提示，京东、淘宝同理，D-37 选 A，负责人 2026-12-17 定；2026-12-09） |
| 30141 | 商品已下架 | 同左 | 不外跳；不再置灰卡片（负责人 2026-12-08 批注去掉「商品已下架」灰卡，2026-12-09 确认）：列表卡收起，顶部轻提示是这一句、带【搜相似商品】（`btn.search_similar`）；详情页保留标题，出这一句，【搜相似商品】放在原购买按钮的位置；Agent 场景不改历史卡，在对话末尾追加这一句与【换一批】【搜相似商品】，用户粘贴进对话的查返利卡只带【搜相似商品】。做法只按 BR-PRICE-14，按钮的位置与搜索参数按 BR-PRICE-08 细则「搜相似商品」（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`，原动作见本条「取代」）。只在联盟用单义信号确认下架时用（BR-PROD-05 细则「结果分类」①）；联盟答不可推广，以及「已下架或非淘客」分不开的，不用本码，识别与详情时出 `no_rebate.notice`、点购买时用 30148（2026-12-09） |
| 30143 | 商品信息已失效，请重新搜索 | 同左 | 跳搜索（BR-PROD-05） |
| 30144 | 购买链接已失效，正在重新获取 | 同左 | 重新取卡（原生重取商品详情得到新 link，08 §13.11）；App 内链接落地页（LinkLanding）不用本文案，显示表 C 的 link_landing.invalid 空态（2026-10-03） |
| 30145 | 反馈功能暂未开放 | 同左 | — （2026-11-06 编排 D10-686） |
| 30146 | 暂时不能进入这家店铺 | 同左 | 不外跳；转链失败不用本码，按购买链路的失败文案（BR-PRICE-21）（2026-11-06 编排 D10-686） |
| 30149 | 活动暂时不能进入（按 `data.reason` 分：活动还没开始 / 活动已结束 / 暂时不能设置提醒 / 提醒已满，请先取消一些 / 活动已经开始，不用提醒了） | 同左 | 只提示，不外跳，不给无返利购买；以契约 `texts.default.json` 的 error.30149 为默认值（2026-12-27，BR-ATTR-29 ③、BR-WATCH-22） |
| 30148（新增，2026-12-09；13 §13.11 登记） | 这件商品暂无返利（与表 C `no_rebate.notice` 同一句，不新写字） | 同左 | 不外跳，不给无返利购买（不出【仍去购买（无返利）】）；给【搜相似商品】（`btn.search_similar`），排法只在 BR-PRICE-08 细则「搜相似商品」第 5 种：同第 4 种（30121），只是提示句换成这一句，只用在外部链接来的卡与从外部链接进入的详情上（剪贴板识别半屏的卡、AgentChat 里用户粘贴的查返利卡只带【搜相似商品】，详情只留标题与这一句；取不到标题时不出【搜相似商品】、改给【用商品名搜索】，同第 1 种，多见于拼多多直链卡，代理默认，请负责人过目）；自家商品流（搜索、首页、热销榜、收藏夹、AI 检索结果）收到本码同 30141 的排法、提示句是这一句（D-36 选 A，负责人 2026-12-17 定）；识别与进详情时收到本码按 BR-PRICE-08 细则「搜相似商品」第 1 种。负责人 2026-12-09 补充逻辑：从淘宝、京东复制没有返利的链接，转链失败要提示没有返利（BR-PROD-05 细则「结果分类」④、BR-PRICE-14） |
| 30151 | 这个淘宝账号暂时无法绑定到当前账号，本次购买无法获得返利 | 同左 | 【仍去购买（无返利）】【联系客服】；不透露对方账号与冷却原因（BR-ID-18、BR-ID-19） |
| 30153 | 该平台返利已被停用，请联系客服 | 同左 | 【仍去购买（无返利）】【联系客服】（BR-ID-17、BR-ID-18），确认框的第三个出口【先不买了】（表 C `buy.not_now`，2026-12-06 D-09）；授权管理页只给【联系客服】（BR-ID-17 细则「授权管理页」，2026-10-03 功能对照 G-58）；分享页生成时得到本码（2026-12-06，App 界面二次改进稿 X-12）：写本句，给【联系客服】与【返回商品】（表 C `btn.back_to_product`），不给【仍去购买（无返利）】 |
| 30154（新增，2026-10-18；13 §13.11 登记） | 该授权当前状态不支持此操作，请刷新后查看 | 同左 | 只在后台用户详情的联盟授权操作（重置授权、停用返利、恢复返利）出现；刷新用户详情。后台文案，不进 App 包内默认（代理补全的默认，待负责人确认） |
| 30155（新增，2026-10-23 契约 CT-24h；13 §13.11 登记） | 该联盟账号在这个场景已有启用中的推广位，请先停用后再启用 | 同左 | 只在后台推广位的启用出现（同一平台同一联盟账号同一推广位场景至多一条启用，BR-ATTR-02 细则「后台修改与启用的裁定」；按联盟账号与措辞里的「该联盟账号」随编排裁定 D10-231，2026-10-23，原写「同一平台同一推广位场景」「该场景已有启用中的推广位」）；刷新推广位列表。后台文案，不进 App 包内默认（代理补全的默认，待负责人确认） |
| 30201 | 没有找到可以找回的订单，请核对订单号；刚下单的订单可能还未同步，请稍后再试 | 同左 | —；不存在的单号与找回时按不存在处理的分享单用同一文案，不区分原因（BR-ATTR-17 细则「分享单按不存在处理」；2026-10-04 第 4 批第 3 轮评审后改，原为「没有找到这笔订单，请核对订单号；刚下单的订单可能还未同步，请稍后再试」） |
| 30202 | 这笔订单暂不能找回 | 同左 | 按 data.reason 取表 B 子键 |
| 30203 | 今日找回次数已用完，请明天再试 | 同左 | 按 data.reason 取表 B 子键 |
| 30204 | 这笔订单已被认领，无法找回 | 同左 | 不透露认领方信息 |
| 30205 | 你已提交过这笔订单的找回 | 同左 | 跳找回记录 |
| 30206 | 找回功能暂时关闭，请稍后再试 | 同左 | 找回入口置灰 |
| 30301 | 可提现余额不足 | 同左 | — |
| 30302 | 账户有待抵扣金额，抵扣完成前暂不能提现 | 同左 | 展示负余额说明（「待抵扣」口径见 BR-TEXT-01） |
| 30303 | 暂不满足提现条件 | 同左 | 按 data.reason 取表 B 子键 |
| 30304 | 请先完成实名认证 | 同左 | 跳 RealName；实名完成后回到发起页（从提现发起的回 Withdraw，从收款账号页发起的回收款账号页），由用户重新提交，不自动提交（BR-ID-10 细则「不适用的动作」、BR-WDR-07 细则） |
| 30305 | 请先绑定收款账号 | 同左 | 跳 PayoutAccount（支付宝或银行卡，BR-WDR-02、拍板第二批 FUND-03）；完成后回到 Withdraw，由用户重新提交（BR-WDR-07 细则） |
| 30306 | 提现功能暂时关闭，请稍后再试 | 同左 | 提现按钮置灰 |
| 30307 | 收款账号姓名与实名姓名不一致，请修改收款账号 | 同左 | 跳 PayoutAccount |
| 30308 | 该收款账号已被其他实名用户绑定，请更换账号 | 同左 | 跳 PayoutAccount；不透露对方信息 |
| 30309 | 未成年人提现受限 | 同左 | 展示未成年提现规则（BR-WDR-06） |
| 30401 | 邀请码无效 | 同左 | — |
| 30402 | 已绑定邀请人，不能重复绑定 | 同左 | — |
| 30403 | 不能绑定该邀请人 | 同左 | — |
| 30404 | 已超过补填邀请码的期限 | 同左 | — |
| 30405 | 该身份证已被其他账号实名 | 同左 | 不透露对方账号 |
| 30406 | 实名核验未通过，请核对姓名与身份证号 | 同左 | — |
| 30407 | 年龄不满足实名要求 | 同左 | — |
| 30408 | 邀请活动暂停 | 同左 | 落地页引导直接下载注册 |
| 30409 | 已有订单、找回申请或邀请记录，不能补填或修改邀请人 | 同左 | — |
| 30410 | 今日实名次数已用完，请明天再试 | 同左 | 不暴露身份证是否已被占用 |
| 30411 | 该手机号已注册，可退出后用手机号登录 | 同左 | data.reason=mergeable 时按表 B 30411.mergeable 处理（BR-ID-06） |
| 30412 | 有进行中的提现，提现完成后再申请注销 | 同左 | — |
| 30413 | 未满 18 周岁，暂不开放邀请与分享 | 同左 | 隐藏邀请与分享赚入口 |
| 30414 | 暂不支持自助更换手机号，请联系客服 | 同左 | — |
| 30415（新增，代理自定、负责人 2026-10-01 接受；13 §13.11 登记） | 本月昵称修改次数已用完，下月可再修改 | 同左 | —（BR-ID-39） |
| 30416（新增，拍板第二批 §8 ADD-07；13 §13.11 登记） | 账户有待抵扣金额 {amount}，抵扣回正后才能注销 | 账户有待抵扣金额，抵扣回正后才能注销 | {amount} 取 data.amount_fen，按 BR-TEXT-10 格式化；注销页展示该提示与【联系客服】，不进入冷静期（BR-ID-27）；进注销页时余额已为负，同一句直接显示、申请按钮置灰，{amount} 取钱包汇总的 negative_fen，封禁的人取 `GET /v1/me` 的 balance.available_fen 的绝对值（BR-ID-27 细则，负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §7）；2026-11-19 两列的「待扣回」改为 BR-TEXT-01 的「待抵扣」（编排裁定 D10-2122）；包内默认不带 {amount}：依本表表头，包内默认用于变量缺失时，D10-2122 原话「两处都带 {amount}」按此收窄（编排 2026-11-19 确认，见 `docs/changes/20261119-余额更正站内信与注销页文案.md` §2） |
| 30417（新增，2026-10-19；13 §13.11 登记） | 该导出任务当前状态不支持此操作，请刷新列表后查看 | 同左 | 只在后台出现：导出列表的下载与重试（下载只接受已完成、重试只接受失败），以及个人信息副本企业微信路径的下载（2026-10-23 扩展，编排裁定 D10-246；判定见 BR-ID-40 细则）；刷新看最新状态。副本下载用表 B 的子键 `30417.data_copy`，子键未补前回落本句。后台文案，不进 App 包内默认（代理补全的默认，待负责人确认） |
| 30418（新增，2026-10-22 CT-26e；13 §13.11 登记） | 这项申诉的次数已用完，不能再提交申诉 | 同左 | 申诉页隐藏【再次申诉】；次数上限按 BR-ID-36，本句不写数字（BR-TEXT-13；代理补全的默认） |
| 30419（新增，2026-10-23 契约 CT-24q；13 §13.11 登记） | 该用户当前不受理这项客服代办 | 同左 | 只在后台实名更正与个人信息副本登记出现；不受理的原因按 data.reason 另行显示（各值见 13 §13.11 30419 行），子键 `error.30419.<reason>` 未补前回落本句。后台文案，不进 App 包内默认（编排裁定 D10-246，2026-10-23；代理补全的默认，待负责人确认） |
| 30501 | AI 助手暂未开放 | 同左 | 入口隐藏或置灰 |
| 30502 | 今日 AI 次数已用完，明天恢复，可以先用搜索找货 | 同左 | 跳搜索 |
| 30503 | 暂不支持这类内容 | 同左 | — |
| 30504 | 这个对话已结束，请新建对话 | 同左 | 新建会话 |
| 30505 | — | — | 刷新会话消息 |
| 30506 | 上一条还在回复中 | 同左 | 发送按钮保持禁用至当前 run 结束 |
| 30601 | 你已领取过该淘礼金 | 同左 | — |
| 30602 | 淘礼金已领完 | 同左 | 按钮置灰，给普通购买入口（BR-PRICE-14） |
| 30603 | 活动未开始或已结束 | 同左 | — |
| 30604 | 暂不满足领取条件 | 同左 | — |
| 30701 | 内容不存在或已下线 | 同左 | 显示空态 |
| 30801（P1） | 当前已达到目标价，可直接购买或调低目标价 | 同左 | — |
| 30802（P1） | 提醒数量已达上限，请先删除旧提醒 | 同左 | 列表显示已设数量 |
| 30803（P1） | 这个商品已有提醒 | 同左 | 跳到已有提醒（修改目标价） |
| 30804（P1） | 这个商品有已过期的提醒，可续期 | 同左 | 跳到已有提醒（续期） |
| 30805（P1） | 暂时无法获取价格，请稍后再试 | 同左 | — |
| 30806（P1） | 该平台提醒暂停服务 | 同左 | — |
| 30901（新增，2026-10-04） | 暂时无法支付，请稍后再试 | 同左 | 不区分开关、渠道、端的原因（BR-PAY-01） |
| 30902（新增，2026-10-04） | 这笔订单已经支付过了 | 同左 | BR-PAY-02 |
| 40901 | 正在处理，请稍候 | 同左 | 保持加载态，稍后查询结果 |
| 42901 | 操作太频繁，请稍后再试 | 同左 | 按 Retry-After 禁用按钮，缺省 5 秒；登录手机号页、验证码页与绑手机页的获取验证码被限流时不弹轻提示，改为输入框下常驻红字并播报一次，按钮显示剩余等待，见本细则「获取验证码被限流时的等待显示」（2026-11-23） |
| 44001 | risk_msg.&lt;code>；默认「操作未通过安全校验」 | 操作未通过安全校验 | 给申诉入口 |
| 44002 | 设备环境异常，暂不能操作 | 同左 | — |
| 44003 | 请先完成图形验证 | 同左 | 只在后台登录返回（BR-ID-34 细则「登录防护」，2026-12-25）：登录页出图形验证，通过后带结果重新提交账号密码；App 与 H5 仍不返回（负责人 2026-10-06 决定用户侧不开通人机验证），万一收到按未知错误处理 |
| 44004（新增，2026-10-18；13 §13.11 登记） | 该用户当前风控状态不支持此操作，请刷新后查看 | 同左 | 只在后台用户详情的封禁、解封、冻结、解冻出现；刷新用户详情，申诉中的用户改到申诉处理（BR-ID-36）。后台文案，不进 App 包内默认（代理补全的默认，待负责人确认） |
| 50001 | 出了点问题，请稍后再试（{trace6}） | 出了点问题，请稍后再试 | 重试 |
| 50301 | 按 data.reason 取表 B 子键；无 reason 时「{platform_name}维护中，请稍后再试」 | 该平台维护中，请稍后再试 | 见表 B |
| 50302 | AI 暂不可用，可以先用搜索找货 | 同左 | 只在无模型降级的关键词搜索也失败时返回（BR-AI-14，拍板第二批 AI-05）；跳搜索页并预填关键词（Agent 流里关键词在 error 帧的 `fallback_q`，`fallback` 只是去向 `search_page`，04 §8.2；2026-11-12 摘要同步，原写「预填 data.fallback 中的关键词」） |
| 50303 | 暂时无法确认价格，请稍后再试 | 同左 | 不外跳返利链接；主按钮「稍后再试」，次按钮「仍去购买（无返利）」（BR-PRICE-13、BR-PRICE-08）；联盟明确答这件商品不在推广不用本码，用表 A 30148（2026-12-09） |
| 50304（新增，代理自定、负责人 2026-10-01 接受；13 §13.11 登记） | {platform_name}搜索暂不可用，请稍后再试 | 搜索暂不可用，请稍后再试 | 搜索无可用缓存时返回（BR-PROD-07，拍板第二批 TRADE-12）；搜索页显示空态与重试按钮，不改读商品池冒充搜索结果；data.reason=search_disabled 时按表 B 子键（2026-10-03 功能对照 G-47） |
| 50305（新增，2026-10-03 功能对照 G-04；13 §13.11 登记） | {provider_name}授权暂时不可用，请稍后再试 | 该方式暂时不可用，请稍后再试 | 第三方登录服务超时或故障（BR-ID-04）；登录、核实身份、绑定微信零钱和各处二次验证共用这一句，不叫人改用别的方式，后几处不一定有；provider_name 取 微信 / Apple / 华为账号（data.provider）；登录页保留其他登录方式，不自动重试 |
| 50306（新增，2026-10-04） | 支付服务繁忙，请稍后再试或换一种支付方式 | 同左 | BR-PAY-03 |
| 50401 | 出了点问题，请稍后再试（{trace6}） | 出了点问题，请稍后再试 | 重试 |
| 其他 5xxxx | 出了点问题，请稍后再试（{trace6}） | 出了点问题，请稍后再试 | 重试 |
| 表外码（字典与包内默认都没有该键） | 服务端 msg；msg 为空时「操作未完成，请稍后再试」 | 同左 | — |

**表 B · data.reason 子键**（键 error.&lt;code>.&lt;reason>；reason 未收录时用表 A 的 error.&lt;code>；reason 枚举以来源条目为准，新增 reason 必须同时在本表加行。2026-10-21 起本表另收少数**场景子键**（行内标「场景子键」，如 `30411.phone_change`、`30151.auth_manage`、`30101.auth_unavailable.auth_manage`）：不是服务端的 data.reason，由客户端按所在页面选用。取键先后：所在页面登记了场景子键时先取场景子键；没有时取 data.reason 子键；都没有回落表 A 的 error.&lt;code>）

| 码.reason | 文案（字典默认） | 包内默认（变量缺失时） | 动作 / 变量来源 |
| --- | --- | --- | --- |
| 10001.login_ticket_expired（2026-10-06） | 登录步骤已过期，请重新登录 | 同左 | 后台登录、改初始密码或首次绑定的中间凭证过期、已用或无效（BR-ID-34 细则「首次绑定身份验证器」）；回到登录第一步；绑定页说明「中途离开或返回上一步：绑定不生效……二维码和密钥重新生成」照设计稿 AdmLoginTotpBind（代理补全的默认，待负责人确认） |
| 10003.verify_phone_missing（2026-10-06） | 这项操作需要短信验证，请先登记验证手机号 | 同左 | 原用于后台短信档而账号未登记验证手机号；2026-11-23 起没有短信档（BR-ID-34），二次验证守卫不再返回这个 reason，只作短信类操作的业务前置（账号没登记验证手机号时返回，见 13 §13.11 10003 行）；不弹验证（代理补全的默认，待负责人确认） |
| 10403.h5_read_only（2026-10-03 第 3 批第 3 轮评审后） | 暂时无法操作，请稍后再试 | 同左 | 强更检查结果未知时 H5 拿到的只读令牌调用了写接口（BR-ID-32 细则「只读作用域」）；不拉起登录，H5 SDK 丢弃内存里的令牌，这次请求不自动重发（规划/03 §5.4） |
| 10403.admin_ip_not_allowed（2026-10-06；文案 2026-12-25 改，原「仅限公司网络访问」） | 当前网络不允许访问后台 | 同左 | 后台配置了来源名单而来源不在名单内（BR-ID-34 细则「登录防护」，2026-12-25 起默认不配置）；不跳登录 |
| 10403.admin_permission_denied（2026-10-06） | 当前账号没有这项操作的权限，请联系超级管理员开通 | 同左 | 后台已登录账号没有该操作的权限点（服务端再校验，规划/03 §9.2）；不跳登录；设计稿 AdmHomeNoPerm「请联系超级管理员开通权限」（BR-ID-34 细则同句）的同义扩写（代理补全的默认，待负责人确认） |
| 10405.no_account（2026-10-03 第 3 批第 3 轮评审后） | 这个账号还没有注册，请先更新 App 再注册 | 同左 | 客户端版本过低时登录，手机号或第三方账号没有对应的已有账号（受限登录只登录已有账号，BR-ID-01 细则「受限会话」）；没有建号；提示后回到 ForceUpdate，由用户去更新 |
| 20001.nickname_sensitive | 昵称含不允许使用的内容，请修改 | 同左 | BR-ID-39 |
| 20001.phone_invalid | 请输入 11 位中国大陆手机号 | 同左 | 手机号规范化不通过（BR-ID-05 细则「手机号规范化」，2026-10-03 功能对照 G-19）；手机号输入框旁提示，不发短信 |
| 20001.favorites_full | 收藏夹已满，请先删除一些 | 同左 | 收藏数已达 `favorites.max_per_user`（规划/01 F-PROD-12，2026-10-05，docs/changes/20261005-分享赚与范围调整.md §3；reason 名与上限值是代理补全的默认，负责人 2026-10-05 确认）；轻提示，不弹窗 |
| 20001.notify_channel_locked（2026-10-24） | 这个渠道不能在后台开关，请刷新后查看 | 同左 | 后台「消息模板」页开关推送或短信时，该编码的该渠道不能在后台开关（BR-TEXT-20 细则「短信渠道登记与后台渠道开关」；13 §13.11，编排裁定 D10-335 ②）；开关弹回原值并刷新列表。页面本不给这类渠道开关控件，定稿画板没有对应句，措辞是代理补全的默认；后台文案，不进 App 包内默认 |
| 20001.notify_preview_vars_mismatch（2026-10-24） | 保存没有成功：预览正文的变量与该编码定义的不一致。改好后再保存；原配置继续生效。 | 同左 | 后台「短信」编辑抽屉保存时，预览正文的变量与该编码在代码中定义的不一致（BR-TEXT-20 细则「短信渠道登记与后台渠道开关」的保存校验；13 §13.11，编排裁定 D10-335 ②）；抽屉错误条用本句，预览正文字段下另列多了 / 少了哪些变量（句式照画板 AdmNotifySmsEdit，后台前端按列表接口给的该变体变量与正文比对）。措辞取定稿画板 AdmNotifySmsEdit，去掉句中括号里的样例模板 CODE；首次登记（没有原配置）时不显示「；原配置继续生效」半句（BR-TEXT-20 细则，编排裁定 D10-339 ④）；后台文案，不进 App 包内默认 |
| 20001.notify_code_ttl_mismatch（2026-10-24） | 保存没有成功：有效期与验证码规则不一致。原配置继续生效，登录取码不受影响。 | 同左 | 后台「短信」编辑抽屉保存 `SMS_CODE` 时，预览正文写的有效分钟数与 BR-ID-05 的有效期不一致（正文不写有效期的可以保存，BR-TEXT-20 细则「短信渠道登记与后台渠道开关」的保存校验；13 §13.11，编排裁定 D10-335 ②）；抽屉错误条用本句；画板 AdmNotifySmsEditCodeMismatch 预览正文字段下的分钟数对照句要用到 BR-ID-05 的有效期，接口给出该值前不显示该句，不得在前端写死分钟数。措辞取定稿画板 AdmNotifySmsEditCodeMismatch，去掉句中括号里的样例模板 CODE；后台文案，不进 App 包内默认 |
| 20001.reject_attempt_exists（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 这笔提现已有转账记录（处理中、已成功或结果未知），不能驳回，只能按打款结果或「未知结果处置」结束。 | 同左 | 后台驳回提现（adminRejectWithdrawal）：有处理中、成功或未知的转账尝试（BR-WDR-10、BR-WDR-15）。不进 App 包内默认 |
| 20001.reject_query_required（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 这笔单需要先查询打款结果：请点【立即查询】，确认失败后再驳回。 | 同左 | 后台驳回提现：付款方侧失败的单还没有查询结果或结果未知（BR-WDR-17，决-08 A）。不进 App 包内默认 |
| 20001.reject_query_success（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 最近一次查询显示已打款成功，不能驳回，请按迟到成功核销处理。 | 同左 | 后台驳回提现：最近一次查询成功，驳回会重复出款，走 W11（BR-WDR-17）。不进 App 包内默认 |
| 20001.resolve_query_failed（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 最近一次查询显示转账失败，对账也没有成功记录，不能判为已到账。请重新查询或等账单核对后再处理。 | 同左 | 后台未知结果处置判成功（adminResolveUnknownPayout）：BR-WDR-15 细则「判成功的额外防护」。不进 App 包内默认 |
| 20001.resolve_too_early（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 距首次转账还不满 24 小时，不能判为失败。 | 同左 | 后台未知结果处置判失败：条件 ①（BR-WDR-15）。不进 App 包内默认 |
| 20001.resolve_bill_unverifiable（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 还不能确认转账当日与次日的账单都没有这笔单，不能判为失败。 | 同左 | 后台未知结果处置判失败：条件 ②；账单读法落地前一律如此（D10-625）。不进 App 包内默认 |
| 20001.resolve_query_unverifiable（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 最近一次查询还不能确认「订单不存在」，不能判为失败。 | 同左 | 后台未知结果处置判失败：条件 ③；「订单不存在」通道码实测前一律如此（BR-WDR-22 ⑦，D10-625）。不进 App 包内默认 |
| 20001.resolve_paid_at_invalid（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 到账时间不对：不能晚于现在，也不能早于首次转账时间。 | 同左 | 后台未知结果处置判成功：paid_at 超出范围（不晚于当前 + 5 分钟、不早于 T）。不进 App 包内默认 |
| 20001.resolve_order_id_taken（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 这个通道单号已用在另一笔提现上，请核对后再提交。 | 同左 | 后台未知结果处置判成功：channel_order_id 与其他提现重复（含并发由唯一索引判定）。不进 App 包内默认 |
| 20001.resolve_identity_missing（2026-11-05，编排 D10-628；后台文案，代理补全的默认） | 该会员没有已核验的实名，暂不能判为已到账，请转技术处理。 | 同左 | 后台未知结果处置判成功：记个税累计（BR-WDR-20）需要已核验实名，什么都不写。不进 App 包内默认 |
| 20001.resolve_order_id_other_order（2026-11-06，编排 D10-703；后台文案，代理补全的默认） | 这个通道单号在对账里属于另一笔提现，不能用来判这笔为已到账。请核对凭证后再提交。 | 同左 | 后台未知结果处置判成功：凭证交叉核对 ①（BR-WDR-15）。不进 App 包内默认 |
| 20001.resolve_order_id_mismatch（2026-11-06，编排 D10-703；后台文案，代理补全的默认） | 填写的通道单号与这笔提现已有的成功记录不一致，请核对后再提交。 | 同左 | 后台未知结果处置判成功：凭证交叉核对 ②（BR-WDR-15）。不进 App 包内默认 |
| 20001.resolve_amount_mismatch（2026-11-06，编排 D10-703；后台文案，代理补全的默认） | 账单里这笔的金额与实发金额不一致，不能判为已到账，请转技术处理。 | 同左 | 后台未知结果处置判成功：凭证交叉核对 ③（BR-WDR-15）。不进 App 包内默认 |
| 20002.totp_invalid（2026-10-06） | 动态码不正确，请输入验证器上最新的 6 位动态码 | 同左 | 后台登录第二步，清空输入框（代理补全的默认，待负责人确认） |
| 20002.totp_bind_invalid（2026-10-06） | 动态码不正确，绑定没有完成。请确认手机时间准确，再输入验证器上最新的 6 位动态码。 | 同左 | 后台首次绑定，未绑定、未登录；照设计稿 AdmLoginTotpBindInvalid |
| 20003.totp_used（2026-12-22，编排 D10-4322，后台体检剩余项；后台文案，代理补全的默认） | 这个动态码刚刚已经用过，请等验证器换出下一个码后再输入 | 同左 | 后台登录第二步、首次绑定与二次验证：动态码所在步长已用过（BR-ID-34 细则「第二因子」的「同码重放」）；清空输入框，不计入锁定。不进 App 包内默认 |
| 20004.identity_mismatch | 请使用本账号已绑定的{provider_name}验证 | 请使用本账号已绑定的登录方式验证 | 二次验证时重新授权得到的第三方账号不是本账号绑定的那一个（BR-ID-08）；provider_name 取 微信 / Apple / 华为账号 |
| 30101.auth_unavailable | 淘宝暂时无法下单，请稍后再试 | 同左 | 站长授权过期或失效期间、淘宝绑定非 active 的用户（BR-ID-24，拍板第二批 §8 ADD-02、ADD-08）；不拉起 AuthSheet、不外跳，只给【知道了】，不提供【仍去购买（无返利）】；分享页生成时得到同一码与 reason 也用本句，同样只给【知道了】（2026-12-06，App 界面二次改进稿分享编辑画板） |
| 30102.auth_unavailable | 淘宝暂时无法下单，请稍后再试 | 同左 | 同上 |
| 30101.auth_unavailable.auth_manage / 30102.auth_unavailable.auth_manage（2026-10-21，App 内高保真第 3 批定稿 W-15，画板 AuthManageStates ②；措辞取自画板说明里设计起草的建议句） | 淘宝授权暂时不可用，请稍后再试 | 同左 | 场景子键：不是新的 data.reason，客户端在授权管理页（`AuthManage`）点【去授权】得到 30101 / 30102 且 data.reason=auth_unavailable 时取这一键，购买路径仍用上两行；只给轻提示，不拉起授权、不外跳，平台保持「未授权」（BR-ID-17 细则「授权管理页」、BR-ID-24）；键缺失时回落上两行 |
| 30104.credential_invalid | 授权未完成，请重新授权 | 同左 | 淘宝授权凭证（授权码或 SDK 换得的访问令牌）无效、已过期、已使用或不能用于备案（BR-ID-17 细则「授权方式」）；客户端重新获取 auth_url，按新下发的 auth_methods 执行，没有可换的方式时按 BR-ID-18 的授权失败处理 |
| 30151.auth_manage（2026-10-21，App 内高保真第 3 批定稿 W-15，画板 AuthManageStates ③；画板只指出原句按购买写、没有起草新句，本句是去掉表 A 30151 后半句「本次购买无法获得返利」的写法，代理补全的默认） | 这个淘宝账号暂时无法绑定到当前账号 | 同左 | 场景子键：不是 data.reason，客户端在授权管理页完成淘宝授权回来得到 30151 时取这一键，购买路径仍用表 A 30151；只给轻提示，不出购买类按钮，平台保持「未授权」；不透露对方账号与冷却原因（BR-ID-18、BR-ID-19）；键缺失时回落表 A |
| 30202.FACTOR_MISMATCH | 付款日期与订单不符，请核对后重新填写（预售订单填付定金日期） | 同左 | BR-ATTR-17 ④a |
| 30202.CLAIM_EXPIRED | 已超过找回期限，无法提交 | 同左 | BR-ATTR-17 ④b |
| 30202.ORDER_INVALID | 这笔订单已失效，无法找回 | 同左 | BR-ATTR-17 ④c |
| 30202.ALREADY_YOURS | 这笔订单已在你的订单列表中 | 同左 | BR-ATTR-17 ④e |
| 30203.RISK_BLOCKED | 今日暂时无法提交找回，请明天再试 | 同左 | 不透露风控原因（BR-ATTR-19） |
| 30303.account_frozen | 提现已暂停，如有疑问请联系客服 | 同左 | 不透露冻结来源（BR-WDR-05）；提现申请页这一句后面带【联系客服】入口，字与去处同 BR-TEXT-05 action=CONTACT_CS（2026-12-06，App 界面二次改进稿 §9.2） |
| 30303.below_min | 单笔最低提现 {min_amount} | 提现金额低于单笔最低金额 | 变量取 GET /v1/withdrawals/rules 的限制值（对应 withdraw.min_amount_fen），按 BR-TEXT-10 格式化；2026-12-06 起（App 界面二次改进稿，负责人 2026-12-05 定保留，X-20）提现申请页金额框下面常驻的限额说明也用本句，与 `withdraw.max_line`、`withdraw.method_max_line.wechat` 排在同一行、用「 · 」隔开（稿面例：本次最多可提 ¥12 · 单笔最低提现 ¥1），数值只取规则接口、不写死（BR-WDR-04 细则）；规则接口没有返回最低额时常驻说明里不出这一句、不回落包内默认（包内默认是报错句；代理补全的默认） |
| 30303.not_multiple | 提现金额需为 {amount_step} 的整数倍 | 提现金额不符合整数倍要求 | 同上（withdraw.amount_step_fen） |
| 30303.above_max | 单笔最多提现 {max_amount} | 超过单笔最高提现金额 | 同上（withdraw.max_amount_fen） |
| 30303.above_method_max | 当前收款方式单笔最多提现 {method_max_amount}，可以更换收款方式 | 超过当前收款方式的单笔上限 | 同上（withdraw.method_max_amount_fen.<payout_method>；BR-WDR-33 ④，2026-10-04） |
| 30303.net_too_small | 扣除税费后实际到账金额过低，请提高提现金额 | 同左 | BR-WDR-03 ⑨ |
| 30303.daily_count | 今日提现次数已用完（每日 {daily_count} 次），请明天再试 | 今日提现次数已用完，请明天再试 | 同上（withdraw.daily_count_per_user，每人每日，拍板第二批 §8 ADD-06） |
| 30303.monthly_count | 本月提现次数已用完（每月 {monthly_count} 次） | 本月提现次数已用完 | 同上（withdraw.monthly_count_per_user） |
| 30303.payee_daily_count（2026-10-21，App 内高保真第 2 批定稿，画板 WithdrawPageStates 说明；BR-WDR-04 细则要求补的子键。画板没有起草原句，沿用下一行 payee_daily_users 的同一句，代理补全的默认） | 该收款账号今日暂不能再收款，请明天再试 | 同左 | 同一收款账号当日申请次数超限（BR-WDR-04 `withdraw.payee_daily_count`）；不写次数（BR-TEXT-13），不透露其他会员信息；提示位置同其他 30303 金额与次数提示（2026-12-06 前写「金额框下」；App 界面二次改进稿 X-14 起分两处：进页就能判断的原因放在余额卡下面，和这次填的金额有关的放在金额框下，具体位置以提现页规格为准） |
| 30303.payee_daily_users | 该收款账号今日暂不能再收款，请明天再试 | 同左 | 不透露其他会员信息 |
| 30303.self_purchase_required | 需有近期已确认收货的自购订单才能提现 | 同左 | BR-WDR-04（天数与门槛不写入文案，BR-TEXT-13）；钱包、「我的」与提现申请页这一句下面给【去首页逛逛】（表 C `favorites.go_home`，2026-12-06，App 界面二次改进稿 §9.2） |
| 30303.payout_account_change_limit | 本月收款账号变更次数已用完，下月可再变更 | 同左 | BR-WDR-02 |
| 30303.payout_account_verify_limit | 今日收款账号核验次数已用完，请明天再试 | 同左 | BR-WDR-02 细则「核验次数上限」（2026-10-03 功能对照 G-13）；不透露核验结果，不说明次数 |
| 30411.mergeable | 该手机号已注册。可将当前{provider_name}登录并入该手机号账号，并入后当前账号停用 | 该手机号已注册，可将当前登录方式并入该手机号账号 | 按钮【并入】【取消】；【并入】凭 data.merge_ticket 调并号接口（BR-ID-06，拍板第二批 OPS-04）；provider_name 取 微信 / Apple / 华为账号 |
| 30411.phone_change（2026-10-21，App 内高保真第 3 批定稿 W-15，画板 PhoneChangeNew-v2；画板只指出表 A 原句「可退出后用手机号登录」不适用换号、没有起草新句，本句按同页提示句「新手机号不能是其他凑狸账号正在使用的号码」改写，代理补全的默认，2026-10-21 按 规划/11 §7.1 经 Jev（jev-1.13.0：涉资金 0.04、涉账号授权与对外承诺 0.34）判定可直接采用、事后报告） | 该手机号已被其他凑狸账号使用，请换一个手机号 | 同左 | 场景子键：不是 data.reason，客户端在更换手机号第 2 步得到 30411（data.reason 不是 mergeable）时取这一键，留在新手机号页、号码保留；登录与首次绑定仍用表 A 30411 与上一行；可否换成该号只按 BR-ID-06；键缺失时回落表 A |
| 30411.admin_profile（2026-11-01，后台客服代办三对话框定稿第 18 项（Jev A 0.78），`docs/changes/20261101-后台客服代办三对话框定稿.md`；句子取定稿画板 AdmUserEditPhoneTaken 的错误条） | 该手机号已被其他账号使用，不能改到本账号 | 同左 | 场景子键：不是 data.reason（adminEditUserProfile 的 30411 不带 data.reason，后台不并号），后台用户详情「编辑会员信息」对话框保存得到 30411 时取这一键；表 A 30411 原句「…可退出后用手机号登录」不适用后台；可否改成该号只按 BR-ID-44；键缺失时回落表 A。后台文案，不进 App 包内默认 |
| 30417.data_copy（2026-10-23，编排裁定 D10-246；契约 CT-24q） | 该个人信息副本当前状态不支持下载，请刷新后查看 | 同左 | 后台个人信息副本企业微信路径的下载被 30417 拒绝时显示（判定见 BR-ID-40 细则）；子键未补前回落表 A 30417 的主句。后台文案，不进 App 包内默认（代理补全的默认，待负责人确认） |
| 30419.realname_not_verified（2026-11-01，后台客服代办三对话框定稿第 6 项（Jev A 0.73），`docs/changes/20261101-后台客服代办三对话框定稿.md`；本行起 7 行同此） | 该用户还没有实名，请让用户在 App 内自行实名。 | 同左 | 后台实名更正：用户还没有实名（BR-ID-25 细则「实名更正」）。本行起 7 行是 30419 不受理原因的说明句，与表 A 30419 主句同时显示（主句作错误条标题，本句作说明）；用不带业务名的中性句，业务名由对话框标题说明，以定稿画板（AdmUserRealnameErrors、AdmUserRealnameRefused、AdmUserDataExportUndecided、AdmUserDataExportErrors）的句子去掉业务名为底稿（本行去掉「不能用更正代替实名」）；子键缺失时回落表 A 30419 主句。后台文案，不进 App 包内默认 |
| 30419.account_deleting（2026-11-01，同上） | 该账号正在注销（{stage_name}），当前不受理。 | 该账号正在注销，当前不受理。 | 账号在注销冷静期或处理中（BR-ID-27）：实名更正两段都不受理（BR-ID-25 细则「实名更正」），个人信息副本登记只在处理中不受理（BR-ID-40 细则）。stage_name 取 data.stage 的叫法：cooling「冷静期」、processing「处理中」（data.stage 取值同 10007）；data.stage 缺失时用包内默认列的一句。画板原句「…注销流程中不受理实名更正」「…注销处理中，不受理新的副本请求」，中性句不写「注销流程中」（副本登记在冷静期照常受理） |
| 30419.account_deleted（2026-11-01，同上） | 该账号已注销，不再受理。 | 同左 | 账号已注销（BR-ID-27，不带 data.stage）；实名更正与个人信息副本登记都会出现；画板原句「该账号已注销，不受理实名更正 / 新的副本请求」 |
| 30419.withdrawal_in_progress（2026-11-01，同上） | 该用户有未结束的提现单。请先由财务把提现处理到终态（到账、驳回或失败退回）后再提交。 | 同左 | 后台实名更正：用户有 BR-WDR-08 终态以外的提现单（含核验期间新提交的，BR-ID-25 细则「实名更正」）；错误条给「查看提现页签」链接；画板 AdmUserRealnameRefused 原句不含业务名，照录。归资金术语（BR-TEXT-12 细则「资金术语键」①：说的是提现单与到账；规格 §3），该细则清单与 `specs/fund-term-keys.yaml` 的补登随变更说明 §2 第 7 项 |
| 30419.reverify_pending（2026-11-01，同上） | 该账号带「待加验」标记，请先人工清除标记后再提交。 | 同左 | 后台实名更正：账号带「待加验」标记（BR-WDR-01 细则「旧手机号被二次放号时的提现加验」）；画板原句「…后再更正」改为「…后再提交」 |
| 30419.identity_blacklisted（2026-11-01，同上） | 该用户当前实名的身份证号在黑名单中，请转风控处理。 | 同左 | 后台实名更正：当前实名的身份证号在黑名单中（BR-ID-31）；画板原句去掉「不受理更正」 |
| 30419.delivery_undecided（2026-11-01，同上） | 只有一项通道可用。这种情况怎么交付还在等法务确认，暂不受理。 | 同左 | 个人信息副本登记：两项通道情况只有一项「能」（BR-ID-40 细则）；画板 AdmUserDataExportUndecided 原句括号里的「能登录 App、绑定手机号不能收短信」是样例的情形，不进字典 |
| 50301.maintenance | {platform_name}维护中，请稍后再试 | 该平台维护中，请稍后再试 | 购买按钮置灰「稍后再试」；Toast 显示文案 |
| 50301.not_launched | {platform_name}返利即将开放 | 该平台返利即将开放 | 卡片购买按钮置灰并显示该文案（即 platform_coming_soon），不弹 Toast |
| 50301.realname_vendor（2026-11-01，后台客服代办三对话框定稿第 19 项（Jev A 0.60），`docs/changes/20261101-后台客服代办三对话框定稿.md`；句子取定稿画板 AdmUserRealnameErrors） | 实名核验服务暂时不可用，请稍后再试 | 同左 | 场景子键：不是 data.reason（实名核验的 50301 不带 data.platform、data.reason，13 §13.11 50301 行 ②），客户端在 App 实名页（`RealName`，submitRealname）与后台实名更正对话框（adminCorrectUserRealname）得到 50301 时取这一键；不用表 A 50301 的「维护中」句（那句说的是平台转链），键缺失时回落表 A「其他 5xxxx」行；核验服务超时或结果未知是 50401，按表 A。App 与后台共用，进 App 包内默认 |
| 50301.bank_vendor（2026-11-01，同日 50301 扩义的后续，编排 2026-11-01 规划小修；句子照上一行 realname_vendor 的句式，代理补全的默认） | 银行卡核验服务暂时不可用，请稍后再试 | 同左 | 场景子键：不是 data.reason（银行卡核验的 50301 不带 data.platform、data.reason，13 §13.11 50301 行 ③），客户端在收款账号页（`PayoutAccount`）绑定银行卡、保存（`PUT /v1/me/payout-account`，savePayoutAccount）因卡 BIN 来源或银行卡核验服务不可用得到 50301 时取这一键（BR-WDR-02）；不用表 A 50301 的「维护中」句（那句说的是平台转链），键缺失时回落表 A「其他 5xxxx」行；核验服务超时或结果未知是 50401，按表 A。只说核验服务不可用、不说金额与提现状态，按 BR-TEXT-12 细则「资金术语键」归普通。App 文案，进 App 包内默认 |
| 50301.sms_vendor（2026-11-01，同日 50301 扩义的后续，编排 2026-11-01 规划小修；句子以定稿画板 AdmNotifySmsTestSendFailed 的提示句为底稿，代理补全的默认） | 短信服务商没有受理，请核对签名与模板 CODE 是否已审核通过，改好后重新测试 | 同左 | 场景子键：不是 data.reason（短信服务商的 50301 不带 data.platform、data.reason，13 §13.11 50301 行 ④），后台「消息模板」页短信登记的保存并测试发送、重新测试（adminRegisterNotifySms、adminRetestNotifySms）因短信服务商拒收（含签名或模板 CODE 不对）或出错得到 50301 时取这一键，作测试结果弹窗「未受理」态的提示句，弹窗其余内容照定稿画板（`design/specs/_archive/admin/admin-notify-templates.md` §1、§3；未受理时该登记标「测试失败」、原配置继续生效，见 BR-TEXT-20 细则「短信渠道登记与后台渠道开关」）；不用表 A 50301 的「维护中」句（那句说的是平台转链），键缺失时回落表 A「其他 5xxxx」行；超时或结果未知是 50401，同一弹窗照画板显示未受理，不另设子键。画板句里的「阿里云」写作「短信服务商」，去掉提到原配置的半句（首次登记时没有原配置，D10-339 ④）；不承诺恢复时间，不说金额，按 BR-TEXT-12 细则「资金术语键」归普通。后台文案，不进 App 包内默认 |
| 50304.search_disabled | {platform_name}暂不提供搜索，可以粘贴商品链接查返利 | 暂不提供搜索，可以粘贴商品链接查返利 | 该平台搜索开关关闭（BR-PROD-10 细则「按平台的搜索开关」，2026-10-03 功能对照 G-47）；不显示重试按钮，给【粘贴链接查返利】；基本模式没有粘贴入口（BR-ATTR-29 细则），只写「{platform_name}暂不提供搜索」（`basic.search.disabled`，没有平台名时写「暂不提供搜索」）、不给这个按钮；三家都关闭时搜索页用同一句（{platform_name} 缺省按包内默认）；Agent 用 BR-TEXT-22 的 agent.notice.search_disabled |
| 50304.rank_unavailable | {platform_name}热销榜暂不可用 | 热销榜暂不可用 | 该平台没有合规的热销频道或榜单暂取不到（规划/01 F-PROD-13、规划/04 `GET /v1/rank/hot`；2026-10-05，docs/changes/20261005-分享赚与范围调整.md §3；reason 名是代理补全的默认，负责人 2026-10-05 确认；文案是代理补全的默认，已确认：2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.80） |

**表 C · 降级场景文案**（非错误码）

| 场景 | 文案 | 动作 |
| --- | --- | --- |
| Agent 单平台搜索失败 | {platform_name}暂时查不到 | 其他平台结果照常展示；与 BR-TEXT-22 `agent.tool_status.search_products.failed.<platform>` 是同一句，改措辞两处一起改（2026-10-22 couli #172 r2） |
| 淘宝未安装（H5 未验证归因时） | 安装淘宝后下单才有返利｜复制淘口令｜已复制淘口令 | 第一句是常驻说明，显示在【复制淘口令】旁（2026-10-05 采纳设计审查 P3 建议）；第二句是按钮，点击才写入剪贴板，成功后提示第三句；拿不到口令时只显示第一句、不显示按钮（BR-ATTR-27 淘宝行说明）。叫法与分享中间页 share_page.copy_tpwd 统一为「复制淘口令」（复制的是同一种我方推广链接生成的口令，docs/changes/20261005-比价说明与界面默认项.md §3.2；原写按钮「复制口令」、提示「口令已复制」）；键名还没有登进 `contracts/texts.default.json`（2026-12-22 核对：文件已建，三端暂用端内草稿键 `trade.not_installed*`），归资金术语（BR-TEXT-12 细则） |
| 京东/拼多多未安装或鸿蒙降级到网页 | 将通过浏览器打开{platform_name} | — |
| 鸿蒙淘宝降级 H5 | 鸿蒙版可能影响返利跟踪，如未显示订单可申请找回 | —（后半句 2026-12-18 起要去掉，见本条「找回停用后的文案」） |
| 某端全部路径丢归因 | 本设备暂不支持{platform_name}返利 | 隐藏购买按钮 |
| 淘宝客户端 SDK 不可用 jump.taobao_sdk_unavailable | 暂时无法打开淘宝，请稍后再试 | 百川初始化重试后仍失败，或已初始化而拉起失败（SDK 返回失败码），且本次没有可执行的后续步骤时显示；不外跳，不给无返利购买，不另出找回入口（BR-ATTR-27 淘宝行说明，2026-10-03 功能对照 G-50；拉起失败一项与不新增找回资格为负责人 2026-10-06 确认，规划/12 §9 L-05） |
| 淘宝本次打开方式领不到券·确认弹窗（键名待补，编码由契约线按 08 §13.11 分配；2026-10-06，BR-ATTR-27 淘宝行说明「当前购买路径领不到券」） | 要点：这次打开方式领不到券，¥{old} → ¥{new}（无券价），是否继续购买（措辞随键名补） | 不写「券已失效」「券已领完」，Agent 场景也不说「这个券已领完」；确认后才外跳；无券价下返利为 0 时照常出这个框、只比价格、不提返利，确认后照常外跳（BR-PRICE-13 正文 ②；照常外跳是负责人 2026-12-09 定的 D-30，框照常出、不提返利是代理按 D-30 推出的默认，请负责人过目；原要点见本条「取代」）；CAP-TB-11 有结论前不启用 |
| 待跟单卡（pending_track_card；2026-12-29 「同步到这里」改「同步到「我的订单」」：这张卡在商品详情也出，那一页看不到订单，`docs/changes/20261229-去掉误导的设置说法.md`） | 订单同步中｜在{platform_name}下单后，订单通常会在一段时间内同步到「我的订单」，同步可能有延迟（CAP-\*-07 实测后改为「最长约 {n} 分钟」，n 取 order_sync.delay_hint_min.&lt;platform>） | 找回入口「未跟单？去找回」（文案键 order_list.claim_entry，2026-10-21 登记，见本表下文）的出现条件按 BR-ATTR-17、BR-ATTR-21 |
| platform_coming_soon（= error.50301.not_launched，表 B） | {platform_name}返利即将开放 | 卡片按钮；只在 50301 data.reason=not_launched 时出现 |
| platform_no_rebate | {platform_name}暂不支持返利 | 2026-12-09 起拼多多不用：改进稿共用组件「商品卡」上的「拼多多暂不支持返利」+【去购买（无返利）】降级卡去掉，拼多多商品处在这种状态时不出卡（负责人 2026-12-09 定 D-35 d，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；其他平台的用法照旧（规划/09 CAP-TB-05 等降级列，G-06，本表下方「平台能力降级文案」）；键名保留。同日补（负责人 2026-12-09 补充逻辑推出的代理默认，请负责人过目）：用户手动粘贴或剪贴板自动识别到处在这种状态的平台的链接或口令时（拼多多也算），不出卡，只出本句、不带按钮（这时该平台搜索也没有结果）；一次复制几条时这一件各出一行（BR-PRICE-08 细则「无返利不出卡」）；与后台按平台关掉识别（表 A 30131，BR-ID-16 细则「服务端开关」①）是两回事，规则在 BR-ID-16 细则「平台处在「暂不支持返利」降级时」 |
| claim_required（用户键不可用平台，订单页与商品卡） | {platform_name}返利需下单后提交订单号认领 | 走找回（2026-12-18 起停用，见本条「找回停用后的文案」） |
| no_rebate_hint | 当前不计返利 | — |
| pdd.parse_failed（拼多多链接本身解不出商品，CAP-PDD-01；2026-12-09 收窄，原写「拼多多链接识别不到商品」） | 暂时无法识别这个拼多多链接 | 按钮「用商品名搜索」（预填规则同 30132），不自动列候选卡（拍板第二批 TRADE-07）。只用于链接本身解不出拼多多商品（抽不出 goods_id、短链跳不到商品页），以及 BR-PRICE-08 细则「残缺卡不出」那一种（直链开关打开时标题和主图同时缺失）；抽得出 goods_id、直链开关关着（默认）时联盟按 goods_id 查不到推广信息的，用 `no_rebate.notice`（BR-PROD-05 细则「结果分类」④）；goods.search 报 20031、20005、70036 等权限或配置错误的属我方权限或口径不够，按 30132 或平台级降级（BR-PROD-05 细则「各平台报错的归类」）（2026-12-09） |
| rebate_amount_unknown（rebate_basis=amount_unknown，取值与判定见 04 §8.3、BR-PRICE-08） | 可返利，金额以订单为准 | 替代 RebateTag；不显示「预估返」「预估返后」任何金额；购买经 links/open 转链并带用户归因参数（拍板第二批 TRADE-08）；购买按钮为 `btn.buy.rebate_unknown`「购买可返利」（2026-11-05）；这种卡没有 product_key、进不了商品详情（04 §8.3），帮助中心「价格与返利说明」另写「金额以订单为准」（BR-PRICE-03 细则） |
| 购买按钮带金额 btn.buy.rebate_suffix（2026-10-04 设计方向第三轮，docs/changes/20261004-设计方向第三轮.md §4；键名与条件是代理补全的默认，负责人 2026-10-06 确认，规划/06「设计方向第三轮待确认」第 8 项；**2026-11-05 起保留不用**：负责人改为一行「购买预估返 ¥x」，由下一行 `btn.buy.rebate` 取代，键名不复用，docs/changes/20261105-商品详情v3定稿.md） | · 预估返 {amount} | 以下是 2026-11-05 前的用法：接在 `cta.text_key` 的动词（「领券购买」「去购买」，BR-TEXT-12 细则 TRADE-21）后面，组成「领券购买 · 预估返 ¥1.23」；只在同时满足时拼：rebate_min_fen = rebate_max_fen > 0（单一金额）、rebate_basis 不是 no_rebate / amount_unknown / login_required、金额隐藏开关未打开（BR-TEXT-10 细则「金额隐藏」；这一条随本键停用，`btn.buy.rebate` 不沿用，商品页不受金额隐藏影响，2026-11-07 D10-871）、所在页面显示返利金额（`LinkLanding`、分享中间页、海报不显示，BR-ATTR-05 细则、BR-PRICE-06）；{amount} 与同一张卡 RebateTag 的金额是同一个按 BR-TEXT-10 格式化的结果；（2026-11-05 起正常不出现区间，兼容保留：只写动词，不写「起」或上下限）；无返利仍为 `btn.buy.no_rebate`；loading、禁用与「稍后再试」等状态按钮不拼 |
| 购买按钮·带返利金额 btn.buy.rebate（2026-11-05，负责人改定拍板第二批 TRADE-21 的按钮文案：「主按钮改成一行『购买预估返 ¥2.34』连在一起，不要中断吧」，docs/changes/20261105-商品详情v3定稿.md；键名是代理补全的默认） | 购买预估返 {amount} | 第 4 批卡片保留此动作键，可见文案按 BR-TEXT-12「第 4 批商品卡金额按钮」处理。以下为默认用法。商品详情主按钮与列表卡、AI 卡、识别结果卡的购买按钮（同一组件，03 §10.2 `BuyButton`）；服务端在 rebate_basis=normal 且 rebate_min_fen = rebate_max_fen > 0、所在页面显示返利金额时下发（BR-TEXT-12 细则「购买按钮」）；{amount} 与同一张卡的返利金额是同一个按 BR-TEXT-10 格式化的结果；「购买」与「预估返」连写不留空格，金额前留一个空格（负责人原话如此）；有券、无券同一句，券额在券标签与券后价里，点击时转链照常带券；负责人更早一轮原话写「购买返现 + 金额」，「返现」是 BR-TEXT-13 资金类禁用词、金额前也必须带「预估」（BR-PRICE-05），所以用「预估返」；按钮字不截断、不缩小、不折行，放不下时按 03 §10.2 `BuyBar` 换行；loading、禁用与「稍后再试」只显示状态字；资金术语键 |
| 购买按钮·拿不到金额 btn.buy.rebate_unknown（2026-11-05，同上；措辞取定稿画板，键名是代理补全的默认） | 购买可返利 | rebate_basis=amount_unknown（拼多多直链，BR-PRICE-08）的卡；卡上照旧用 rebate_amount_unknown「可返利，金额以订单为准」代替 RebateTag；资金术语键 |
| 无返利商品的提示 no_rebate.notice（2026-11-05，负责人：「无返利的商品不会出现在 APP 上，因为 API 都不会返回相关字段」，docs/changes/20261105-商品详情v3定稿.md；措辞取设计稿说明，键名是代理补全的默认） | 这件商品暂无返利 | 粘贴链接或口令（含 Agent 查返利与素材淘礼金按 unknown 处理的商品，BR-TEXT-15 判定 4）、深链与链接直达详情等入口取到 rebate_basis=no_rebate 时，代替商品卡与详情显示，旁边给【搜相似商品】（`btn.search_similar`）；不显示价格与返利；收藏夹不用本键，改用下一行的汇总提示（同日审查后改，原写「收藏夹里作为该条的标签」；BR-PRICE-08 细则「无返利不出卡」）；2026-12-09 补：联盟答这件商品不可推广（BR-PROD-05 细则「结果分类」④）也用本句，取不到标题时旁边的按钮换成【用商品名搜索】（代理默认，请负责人过目）；表 A 30148 是同一句；一次复制几条时不出卡的那几件各出一行、可带标题（代理默认，请负责人过目，BR-PRICE-08）；资金术语键 |
| 收藏夹·无返利汇总 favorites.no_rebate.notice / favorites.no_rebate.clear（2026-11-05 审查后新增；收藏夹不出无返利商品的卡依负责人「无返利的商品不会出现在 APP 上」，汇总提示与【清除】的写法、措辞与键名是代理补全的默认，docs/changes/20261105-商品详情v3定稿.md §8.1 第 3 条；**2026-12-09 起 `.notice` 保留不用**：由下一行 `favorites.unavailable.notice` 取代，负责人 2026-12-09 定 D-32 选 A，键名不复用，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；`.clear` 照用，用法见下一行） | 有 {count} 件收藏的商品暂无返利｜清除 | 以下是 2026-12-09 前的用法：`Favorites` 列表顶部（「从收藏夹选」去掉无返利后没有可选商品、但收藏不为空时也只出 `.notice`，不带 `.clear`，2026-11-05 收尾审查后补）；{count} 为已加载各页里取到 rebate_basis=no_rebate 的条数，为 0 时整条不显示；【清除】删除这些收藏记录（与管理态多选删除同一接口），不弹确认，删除后提示 favorite.removed；不给【搜相似商品】；已失效商品仍用 favorite.invalid（BR-PRICE-08 细则「无返利不出卡」，规划/01 F-PROD-12 ③）；`.notice` 归资金术语键、`.clear` 归普通（BR-TEXT-12 细则「资金术语键」） |
| 收藏夹·暂时看不到的汇总 favorites.unavailable.notice（2026-12-09，负责人定 D-32 选 A，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；措辞取改进稿画板，键名是代理补全的默认） | 有 {count} 件收藏的商品暂时看不到 | `Favorites` 列表顶部，取代 `favorites.no_rebate.notice`：取卡时联盟查不到（不存在、已下架、不可推广）与返利为 0（rebate_basis=no_rebate）的收藏都不出卡，合在一起数、不说原因；{count} 为已加载各页里这两种的条数，为 0 时整条不显示。后面接【清除】（`favorites.no_rebate.clear`）：先出确认框（标题沿用 `favorites.delete_confirm.title`，{n} 取同一个 {count}），确认后删除这些收藏记录（与管理态多选删除同一接口），删除后提示 favorite.removed；点【取消】什么也不删；服务端不自动删。管理态、「从收藏夹选」（没有可选商品、但收藏不为空时）只出这一句，不带【清除】；不给【搜相似商品】。规则只按 规划/01 F-PROD-12 ③④ 与 BR-PRICE-08 细则；普通（BR-TEXT-12 细则「资金术语键」） |
| rebate_login_to_view（rebate_basis=login_required，BR-AI-11，拍板第二批 AI-03） | 登录查看返利 | 替代 RebateTag，卡片按钮与商品详情主按钮同文案（2026-11-05）；点击走登录，登录后按 BR-ATTR-05 处理；只在开关 agent.guest_login_to_view.&lt;platform> 开启的平台出现 |
| spec_min_price_note（商品级价格对应规格无法确定，BR-PROD-04） | 规格以下单页为准 | 价格旁显示（商品详情放在主价下方券标签那一行，没有券时这一行只放它，BR-PRICE-04 细则「商品详情的券标签」，2026-11-05 审查后定位置）；确知为最低规格价或联盟返回区间时价格写「¥x 起」（BR-PROD-04） |
| 京东 PLUS 提示 jd.plus_note（2026-11-05 商品详情 v3 审查后登记；措辞取 08 BR-CALC-17 原句，键名是代理补全的默认） | PLUS 会员购买部分商品可能无返利 | 只在京东商品详情显示，放在主价下方券标签那一行（BR-PRICE-04 细则「商品详情的券标签」）；开关 detail.jd_plus_note.enabled 默认 on（Jev 判定，docs/changes/20261105-商品详情v3定稿.md §8.2 第 7 项），off 时不显示；其他平台与列表卡不显示；资金术语键（BR-TEXT-12 细则「资金术语键」②） |
| 价格口径说明·通用句 price_basis.general（2026-10-06，代理取名；代理用 Jev 判断，规划/06「设计方向第三轮待确认」第 7 项） | 价格按单件计算，不含运费及会员价等优惠，以下单页为准 | 2026-10-06 随 price_basis 去掉「跨店满减」（docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）。无券商品与有券无券混排的列表用这一句，不出现「券后」；有券商品仍用 price_basis（BR-PRICE-03 正文）；下发与选用只按 BR-PRICE-03 细则「无券商品与混排列表的口径说明」与 BR-PRICE-17 |
| 剪贴板识别提示条 clipboard.prompt（2026-10-17 起保留不用：自动识别命中后直接弹商品卡，三端都不出自有提示条，BR-ID-16 改版） | 检测到商品链接，查返利？ | 键保留、不删、客户端不再显示；读取时机与方式只按 BR-ID-16 |
| 剪贴板邀请提示条 clipboard.invite_prompt | 检测到好友邀请码 {invite_code}，绑定为邀请人？ | 出现条件按 BR-INV-04（商品优先；含落地页链接或「邀请码」字样才提示，拍板第二批 OPS-06），读取方式只按 BR-ID-16；点击后进入绑定确认，不直接绑定 |
| 购买请求超时 buy.timeout | 网络不稳定，请重试 | 重试沿用同一幂等键，不自动外跳（超时时长与重试规则归 规划/03 §4.2，拍板第二批 TRADE-22） |
| 购买请求进行中 buy.opening / buy.opening.cancel | 正在打开{platform_name}｜取消 | 点击购买、open 请求发出后的加载层；只写平台名，不显示金额，不出现返利与券相加的合计（BR-PRICE-05）；点【取消】、离开页面或 App 进入后台后，之后到达的响应只更新卡片、不外跳，用户再点购买才外跳（规划/03 §4.5，2026-10-03 功能对照 G-46）；包内默认：正在打开｜取消 |
| 显示上次数据 net.stale_data | 网络不可用，以下为 {time} 的数据 | 订单、钱包页请求失败时显示缓存数据并附本提示；{time} 按 BR-TEXT-11（拍板第二批 TECH-20，代理起草）；即通用状态的「断网有缓存」（2026-11-06，DSX-01，见表后「通用状态键」） |
| H5 加载失败 h5.load_failed | 页面加载失败，请重试 | 重试按钮（TECH-20，代理起草） |
| 活动专题页提示 custom_page.open_in_app / custom_page.ended（2026-12-30；键名与措辞为代理起草的默认，待契约线入字典） | 请在凑狸 App 内打开｜活动已结束 | 前者在不是从 App 内打开专题页时显示，后者在专题页发布为空页面时显示（规划/01 F-H5-07） |
| 第三方页容器里的平台商品无法识别 external_page.product_unresolved | 该商品暂无法查返利 | 留在当前页，不在容器里继续打开这个商品页（BR-ATTR-29，2026-10-03 功能对照 G-02） |
| 第三方页容器里拦下的平台页面 external_page.union_host_blocked | 这个页面暂不支持在这里打开，可以在 App 内搜索商品 | 按钮只有【去搜索】；不提供「继续访问」，也不提供交给浏览器或平台 App 打开的入口；原页面保持不动；内嵌框架被拦下时同一页面只提示一次（BR-ATTR-29 ②（b），2026-10-03） |
| 第三方页容器不处理下载 external_page.download_blocked | 这里不能下载，请在浏览器中打开后下载 | 容器取消下载请求后提示一次；只在当前页有系统浏览器出口时用，配合标题栏【在浏览器打开】（规划/03 §5.1，2026-10-03 功能对照 G-21） |
| 第三方页容器不处理下载（无浏览器出口）external_page.download_unsupported | 这里不支持下载 | 当前页没有系统浏览器出口时（平台页面、推广链接，BR-ATTR-29 细则）用这一句，不提浏览器（2026-10-03 评审补） |
| 第三方页容器标题栏 external_page.open_in_browser | 在浏览器打开 | 用系统浏览器打开当前页面地址，只在用户点击时触发；当前页命中平台链接形态表任一类别时不显示（BR-ATTR-29 细则「容器内的非 https 跳转、下载与系统浏览器出口」，规划/03 §5.1） |
| 上一次提交待确认·标题 pending_confirm.title | 上一次提交的结果还没有确认 | 提现申请、收款账号变更、换手机号、申请注销四个操作的发起页进入待确认状态时显示；此时新的提交入口置灰（BR-ID-10 细则「敏感操作的幂等键」，2026-10-03 第 2 轮评审补） |
| 待确认·提现 pending_confirm.withdraw.desc / .action | 上一笔提现 {amount} 还没有收到结果，收款账号 {payout_account}，请先确认 / 确认上一笔提现 | {amount} 取本机未决记录，按 BR-TEXT-10 格式化；{payout_account} 取服务端当前绑定的收款账号（脱敏，BR-TEXT-06）；包内默认：上一笔提现还没有收到结果，请先确认。点击后用原幂等键重发（BR-WDR-07 细则「前置步骤的回流」） |
| 待确认·收款账号 pending_confirm.payout_account.desc / .action | 上一次提交的收款账号 {payout_account} 还没有收到结果，请先确认 / 确认上一次提交 | {payout_account} 取本机未决记录的脱敏摘要；包内默认：上一次提交还没有收到结果，请先确认 |
| 待确认·换手机号 pending_confirm.phone_change.desc / .action | 上一次提交的新手机号 {phone} 还没有收到结果，请先确认 / 确认上一次提交 | {phone} 为脱敏后的新手机号；包内默认同上 |
| 待确认·注销 pending_confirm.deletion.desc / .action | 上一次提交的注销申请还没有收到结果，请先确认 / 确认上一次提交 | — |
| 待确认·暂时确认不了 pending_confirm.retry_later | 暂时无法确认，请稍后再试 | 确认或放弃时得到 42901、5xxxx 或没有响应，确认时得到 40901，保持待确认状态（第 3 轮评审后补放弃） |
| 待确认·按原内容确认不了 pending_confirm.cannot_confirm | 按上一次的内容暂时确认不了，可以稍后再试，或放弃后重新提交 | 确认时得到 20903 以外的 2xxxx（例如收款方式已关闭的 20001、换手机号验证码已失效的 20003），键不结束，保持待确认状态，不在表单字段旁标红（BR-ID-10 细则「敏感操作的幂等键」，2026-10-03 第 3 轮评审补） |
| 待确认·放弃按钮 pending_confirm.withdraw.abandon / pending_confirm.abandon | 放弃上一笔提现 / 放弃上一次提交 | 前者用于 Withdraw，后者用于收款账号、换手机号、注销三个发起页；与确认按钮并列，都由用户点击（第 3 轮评审补） |
| 待确认·放弃二次确认 pending_confirm.abandon.confirm / .ok / .cancel | 放弃后，上一次提交如果还没有被处理，以后也不会再被处理；如果已经处理完，会显示处理结果 / 确定放弃 / 再想想 | 点放弃按钮后弹出；点【确定放弃】才调作废接口（第 3 轮评审补） |
| 待确认·已放弃 pending_confirm.abandoned | 上一次提交已放弃，可以重新提交 | 作废接口返回已作废后显示，同时删除未决记录、恢复提交入口；确认得到 20903 时用表 A 的 error.20903（第 3 轮评审补） |
| 待确认·放弃时正在处理 pending_confirm.abandon_busy | 上一次提交正在处理，暂时不能放弃，请稍后再试 | 作废接口返回 40901 时显示，保持待确认状态（第 3 轮评审补） |
| 待确认·放弃时已处理完 pending_confirm.already_done | 上一次提交已经处理完成 | 作废接口返回原结果（outcome=completed）时显示，随后按原结果展示（提现单、换绑结果或原结果的错误文案），删除未决记录、恢复提交入口（第 3 轮评审补） |
| App 内链接落地页·分享者本人提示 link_landing.owner_hint | 这是你分享的商品，自己购买按自购返利计算 | 只在 `GET /v1/links/{link_id}` 返回 viewer_is_sharer=true 时显示；不显示金额（BR-ATTR-11，2026-10-03 功能对照 G-03） |
| App 内链接落地页·链接失效 link_landing.invalid | 链接已失效 | 30144 时显示空态与按钮【去搜索】，不自动重试（BR-ATTR-05 细则）；别人的分享 link 因分享者授权失效返回 30102 / 30111（带表示分享者授权失效的 data.reason）时同样显示，不弹授权（BR-ATTR-05 细则「别人的分享 link 不可用」，负责人 2026-10-06 确认，规划/12 §9 L-14）；2026-12-08 起两种情况在标题下面各加一句原因（`link_landing.invalid_reason.*`，见本表末尾「App 内链接落地页·价格时间与失效原因」一行） |
| 分享中间页按钮 share_page.open_in_app | 在 App 中打开 | App 外浏览器里显示；与【复制淘口令】同时显示时为次按钮（见 share_page.copy_tpwd 行）；微信内不显示；`open_in_app_url` 为 null 时不显示；文案不得带返利、红包等利益表述（BR-ATTR-05 细则，规划/09 CAP-X-03） |
| 分享中间页·微信内引导 share_page.open_in_browser_hint | 请点右上角，选择在浏览器打开 | 只在微信内显示，代替【在 App 中打开】与【复制淘口令】（规划/03 §8.3） |
| 分享中间页按钮 share_page.copy_tpwd | 复制淘口令 | 只在接口响应带 `tpwd_ticket` 时显示（微信内不显示）；点击时才取口令并写入剪贴板，成功后提示「已复制淘口令」（share_page.copy_tpwd.done）（BR-ATTR-10 细则，2026-10-03）；与【在 App 中打开】同时显示时本按钮为主按钮、【在 App 中打开】为次按钮（负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §8） |
| 下载引导页按钮 download_guide.download / download_guide.reopen | 下载 App｜已安装，重新打开 | 非分享链接的深链没有拉起 App 时显示的静态页；【已安装，重新打开】重新访问原深链；页面不展示任何链接内容（BR-ATTR-05 细则，2026-10-03） |
| 第三方新号绑手机引导 invite.bind_phone_guide.title / .benefit / .merge_hint（.benefit、.merge_hint 为 2026-10-18 由 .body 按句拆出，登录 v2 画板（couli-runs design-hifi review-login/v2）） | 绑定手机号｜绑定手机号，方便提现和找回账号。｜之前用手机号注册过？绑定同一号码，符合条件时可并入原账号。 | 整页「绑定手机号」顶部的说明：.title 为标题、.benefit 为副标题、.merge_hint 用提示条显示，三端各取各键、不自行断句；右上【跳过】（2026-10-18 由弹窗改为整页，原按钮【去绑定】【暂不】；措辞同日按登录注册审稿报告改写，原「绑定手机号后，可在期限内填写邀请码。已用手机号注册过的，……可把当前登录方式并入原账号」，填写邀请码放到下一步的页面上说，`docs/changes/20261018-登录注册改版.md`）；出现条件按 BR-INV-03 细则（2026-10-03 功能对照 G-05）；并号条件只按 BR-ID-06，文案不写天数（BR-TEXT-13） |
| 第三方新号绑手机引导·购买前版本 invite.bind_phone_guide.before_buy_warn（2026-10-18 由 .body_before_buy 按句拆出，登录 v2 画板（couli-runs design-hifi review-login/v2）；2026-10-19 起保留不用） | 下单后将不能再填写邀请码，也不能并入原账号 | 2026-10-19 起保留不用、键名不复用：购买触发的登录不再出绑手机页（BR-INV-03 细则「购买触发的登录」，负责人 2026-10-19）。原用处：登录由点击购买触发时，在上一行的标题、副标题与提示条之外多显示这一段，用警告条；右上按钮用 invite.post_login.skip_before_buy（同文复用，不另设 invite.bind_phone_guide.skip_before_buy），点后继续本次购买（BR-INV-03 细则；2026-10-18 改写同上一行） |
| 第三方新号绑手机引导·拆分前的整段 invite.bind_phone_guide.body / .body_before_buy（2026-10-18 起保留不用：已拆分，见上两行的子键） | 绑定手机号，方便提现和找回账号。之前用手机号注册过？绑定同一号码，符合条件时可并入原账号｜绑定手机号，方便提现和找回账号。之前用手机号注册过？绑定同一号码，符合条件时可并入原账号。下单后将不能再填写邀请码，也不能并入原账号 | 键保留、不删、客户端不再显示，键名不复用。拆分原因：画板把这段分副标题、提示条、警告条三处显示，拆成子键后三端不用自己断句。拆分只按句切开、文字一字不改：.benefit、.merge_hint、.before_buy_warn 依次相接即原 .body_before_buy；普通版只用前两段（原 .body 末尾没有句号，.merge_hint 按 .body_before_buy 的切法带句号）（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） |
| 首次购买前邀请码提示 invite.before_buy_tip（2026-10-19 起保留不用） | 下单后将不能再填写邀请码。有邀请码可以先填写 | 2026-10-19 起保留不用、键名不复用：首次购买前提示作废（BR-INV-03 细则，负责人 2026-10-19）。原用处：按钮【先填邀请码】【继续购买】；每个账号一次，服务端记已读 |
| 对被邀请人的告知 invite.notice_inviter | 绑定后，你订单带来的收益金额和状态会通知邀请你的人，不含商品信息 | 只在邀请落地页（协议勾选框上方）显示；只作告知，不加勾选框（BR-INV-16 细则「对被邀请人的告知」、BR-INV-18，2026-10-03 功能对照 G-16）。2026-10-19 起 App 内的填写邀请码页（「我的」补填与登录后新号的一步）、登录页待绑定码提示旁、剪贴板邀请口令的绑定确认都不再显示（负责人 2026-10-19，上线前法务确认，06 Q-F4）；隐私政策与用户协议里的同义表述由法务写（06 Q-F1、Q-F2） |
| 授权管理页 auth_manage.title / .status.authorized / .status.unauthorized / .action.authorize | 授权管理｜已授权｜未授权｜去授权 | 只有这两种状态文案，不显示账号名、昵称、头像与授权时间；blocked 时不给【去授权】，改显示 error.30153 与【联系客服】（BR-ID-17 细则「授权管理页」，2026-10-03 功能对照 G-58） |
| 授权管理页说明 auth_manage.rebind_note | 暂不支持自助更换授权的淘宝账号，需要时请联系客服 | 页面底部固定显示（BR-ID-19） |
| 授权管理页·未授权行的用途说明 auth_manage.purpose（2026-12-06，App 界面二次改进稿；另立键、不取 `config.auth_tips` 的首句，按 规划/11 §7.1 交 Jev 判断后回写，`docs/changes/20261206-App界面二次改进稿回写.md` §8；键名是代理补全的默认） | 授权后，才能识别你在{platform_name}下的订单并计算返利 | 只在未授权的平台行、平台名下面显示，授权成功后和【去授权】一起消失；默认文案取定稿 ProductAuthSheet-v2 授权说明第一条的原句，后台改 `auth_tips` 里对应的说明时本键一并核对；{platform_name} 取平台名；讲的是授权后才能拿到返利，归资金术语（BR-TEXT-12 细则「资金术语键」） |
| 登录页求助入口 login.help_entry | 登录遇到问题 | 登录页文字入口，打开 help_links.login_help 的帮助文章，未配置时打开帮助中心首页；无需登录；从强更页进来时不显示，那时打不开帮助文章（规划/03 §4.1）（BR-ID-02 细则「未登录时的隐私入口」，2026-10-03 功能对照 G-18）。help_links.login_help 指向帮助文章「收不到验证码怎么办」，正文由运营提供；文章页内有【联系客服】（企业微信，经 cs.open，本机没有微信时按上面 cs.wechat_unavailable 一行处理）（负责人 2026-10-05 确认，docs/changes/20261005-比价说明与界面默认项.md §2） |
| 登录页协议句 login.agree.text（2026-10-18） | 我已阅读并同意《用户协议》和《隐私政策》，未注册的手机号验证后将自动注册凑狸账号 | 手机号页：勾选框在句首，整句是一段，两份协议以链接嵌在句中，紧挨主按钮；「自动注册」半句与协议句字号、颜色相同，不缩小、不变淡；从强更页进来的受限登录只登录已有账号（BR-ID-01 细则「受限会话」），这一行和下面三行都去掉「自动注册」半句；勾选框保留、默认不勾（BR-ID-04；负责人 2026-10-18 按推荐，`docs/changes/20261018-登录注册改版.md`） |
| 一键登录页协议句 login.agree.text_carrier / .text_huawei（2026-10-18） | 我已阅读并同意《{carrier_terms}》《用户协议》《隐私政策》，未注册的号码将自动注册凑狸账号｜我已阅读并同意《华为账号用户认证协议》《用户协议》《隐私政策》，未注册的号码将自动注册凑狸账号 | {carrier_terms} 是运营商认证服务条款的名称，随号码认证 SDK 返回；前者用于 iOS / Android 运营商一键登录页，后者用于鸿蒙华为账号一键登录页；写法要求同上一行（BR-ID-04 细则「登录注册改版」）；一键登录能力待 规划/09 CAP-X-20、CAP-X-21 验证 |
| 协议确认框 login.agree_confirm.title / .body / .btn_get_code / .btn_login / .btn_disagree（2026-10-18） | 请阅读并同意以下条款｜《用户协议》《隐私政策》，未注册的号码将自动注册凑狸账号｜同意并获取验证码｜同意并登录｜不同意 | 未勾选协议就点按钮时弹出；主按钮按触发的动作二选一：手机号页【获取验证码】触发时用 .btn_get_code，一键登录与第三方登录按钮触发时用 .btn_login；正文按触发的按钮取：【获取验证码】与一键登录按钮用 .body（一键登录页另列运营商或华为认证协议），第三方登录按钮用 .body_oauth（下一行）；同意后页面勾选框同步为已勾并继续原动作；【不同意】只关闭弹窗、留在本页；三个按钮为负责人 2026-10-18 按推荐所定，标题与正文是代理拟的占位措辞（BR-ID-04） |
| 协议确认框·第三方登录触发 login.agree_confirm.body_oauth（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） | 《用户协议》《隐私政策》，首次登录将自动注册凑狸账号 | 未勾选协议就点第三方登录按钮（微信、通过 Apple 登录、华为账号普通授权；一键登录首屏与手机号页上的都算）时代替 .body：这几种方式没有号码，.body 的「未注册的号码」说不通。标题与按钮同上一行（主按钮 .btn_login）；措辞是代理拟的占位（BR-ID-04） |
| 验证码页求助入口 login.code.help_entry（2026-10-18） | 收不到验证码？ | 验证码页倒计时旁的文字入口，打开 help_links.login_help 的帮助文章（同 login.help_entry）；从强更页进来时不显示，那时打不开帮助文章（规划/03 §4.1）；倒计时结束后发码按钮变为「重新获取」；语音验证码 P1（BR-ID-04 细则「登录注册改版」） |
| 验证码页倒计时 login.code.countdown（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） | {n} 秒后可重新获取 | 验证码页发码后的倒计时，{n} 为剩余秒数；冷却时长与 Retry-After 按 BR-ID-05，结束后变为「重新获取」；倒计时旁是 login.code.help_entry。2026-11-23 起绑手机页的重发倒计时也用本键（不另设 `bind_phone.countdown`）；42901 限流等待在 60 秒以内也用本键，超过 60 秒用下面的分钟、小时键（本细则「获取验证码被限流时的等待显示」） |
| 验证码页重新获取·限流超过 60 秒 login.code.countdown_min / login.code.countdown_hour（2026-11-23，编排裁定 D10-2767、D10-2773；键名与中文取安卓线清单） | {m} 分钟后可重新获取｜{h} 小时后可重新获取 | 验证码页与绑手机页的【重新获取】因 42901 禁用、剩余等待超过 60 秒时的按钮文字；{m}、{h} 为剩余分钟数、小时数，分段与取整见本细则「获取验证码被限流时的等待显示」 |
| 手机号页获取验证码·限流等待 login.get_code.wait / login.get_code.wait_min / login.get_code.wait_hour（2026-11-23，同上） | {n} 秒后可获取验证码｜{m} 分钟后可获取验证码｜{h} 小时后可获取验证码 | 登录手机号页【获取验证码】（首次获取）因 42901 禁用期间的按钮文字，{n}、{m}、{h} 为剩余秒数、分钟数、小时数；分段、取整与契约补键前的过渡见本细则「获取验证码被限流时的等待显示」 |
| 可以重新获取的播报 login.code.can_resend（2026-11-23，同上；安卓草稿键转正，绑手机页草稿键 `bind_phone.can_resend` 同句并入本键） | 可以重新获取验证码 | 只给读屏播报、不显示：验证码页倒计时或限流等待走完、按钮恢复可点时播报一次；手机号页与绑手机页的限流等待走完时也播这一句（编排裁定 D10-2773「can_resend 有就借」，不另设 `login.get_code.ready`） |
| 验证码需要重新获取 login.code.resend_needed（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） | 验证码需要重新获取 | 验证码页提交得到 44001、关闭弹窗后，已清空的格子下方常驻的灰字（【重新获取】被 44001 拦下时不显示，见 login.risk_blocked.desc_send）；倒计时照常，结束后可重新获取；措辞取自 login.risk_blocked.desc |
| 登录流程网络失败 login.network_retry（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） | 网络不稳定，请重试 | 手机号页发码、验证码页提交、登录后的绑手机与填写邀请码请求没有响应或网络失败时的轻提示；按钮恢复可点，验证码页按 BR-ID-04 细则清空格子、键盘保留；超时与重试按 规划/03 §4.2。与 buy.timeout 同文但分开设键（buy.timeout 只属购买） |
| 上次登录标签 login.last_method_tag（2026-10-18） | 上次登录 | 重新登录时加在上一次成功登录所用方式的按钮上，只在本机记方式（BR-ID-04 细则「登录注册改版」） |
| 登录页待绑定码提示 login.pending_invite / login.pending_invite.remove（2026-10-18） | 已识别好友邀请码 {code}｜移除 | 游客点确认剪贴板邀请提示条、或点开邀请链接拉起 App 后，登录页顶部的一行小字；从强更页进来时不显示，那时登录不带邀请码（规划/03 §4.1）（2026-10-19 起旁边不再显示告知句 invite.notice_inviter；邀请奖励活动有效时旁边显示 invite.reward.tip，BR-INV-24 ⑨）；【移除】丢弃待绑定码；措辞只说识别到了、不承诺一定绑定——只在短信或一键登录新建账号时随登录绑定，老账号登录忽略，第三方新号要先绑手机、再在填写邀请码页确认（BR-INV-03、BR-INV-04、BR-INV-06、BR-INV-16 细则）；绑定成功只在收到成功结果后用 invite.bound_toast 提示 |
| 登录后填写邀请码页 invite.post_login.title / .desc / .skip（2026-10-18；.desc 2026-10-19 起保留不用） | 填写邀请码（选填）｜有好友的邀请码可以现在填写，不填也不影响使用｜跳过 | 本次新建、仍可补填的账号在非购买触发的登录成功后出现一次；页面复用「我的」补填页。2026-10-19 起页面只有标题（.title）、输入框与【粘贴】、选填说明一行（invite.post_login.optional_hint，下一行）、【跳过】（.skip）与【确认绑定】；.desc 由 .optional_hint 代替、保留不用、键名不复用；不显示告知句 invite.notice_inviter、截止时间与规则说明行（BR-INV-03 细则「登录成功后的新号步骤」，负责人 2026-10-19） |
| 填写邀请码页·选填说明 invite.post_login.optional_hint（2026-10-19；2026-10-21 按 App 内高保真第 3 批定稿 W-11 改为变量渲染） | 选填，注册 {backfill_days} 天内、首次下单前可到「我的」补填 | 登录后新号的填写邀请码页标题下的一行（负责人 2026-10-19 定的措辞，「推荐」选项）；「我的」补填入口打开的同一页面不显示这一行。天数不写死（BR-TEXT-13）：{backfill_days} 由 `/v1/config.invite.backfill_hours` 按 24 小时向下取整到天（默认 168 小时渲染为「7 天」）；取不到、为 0 或取整后不足 1 天时整行不显示（BR-TEXT-12；写法通则见 BR-INV-21 细则）。补填期限与「有订单不能补填」仍按 BR-INV-07，期限过后「我的」不再显示补填入口；2026-10-19 编排改：原写「选填，下单前都可以在『我的』里补填」，没写 168 小时补填期限，会给用户错误预期；2026-10-21 删去「措辞『都可以』…待看稿时定」一段（现行措辞已不含「都」），原文写死「7 天」 |
| 邀请奖励活动的奖励句·被邀请人看 invite.reward.tip（2026-10-19） | 首单结算后，你和好友各得 {amount} | {amount} 取 /v1/config.invite.reward_amount_fen，按 BR-TEXT-10 格式化（默认 1000 分显示「¥10」；负责人原话写作「10 元」，按 BR-TEXT-10 统一写法）；只在 /v1/config.invite.reward_enabled=true 时显示：登录页待绑定码提示旁、邀请落地页 /i/{code}（协议勾选框上方，2026-10-19 编排审阅加）；活动条件与「预算用完即止」写在邀请页活动规则里（BR-INV-24 ⑨、BR-INV-18 细则）；运营可改措辞，变量与含义不得改，保存过禁用词校验（BR-TEXT-13）；2026-10-19 编排改：原写「好友下单后，双方各得 {amount}」，被邀请人读来「好友」是邀请人，易误解为邀请人下单即发，且没说要等结算 |
| 邀请奖励活动的奖励句·邀请人看 invite.reward.tip_inviter（2026-10-19） | 好友首单结算后，你们各得 {amount} | {amount} 同上；只在 /v1/config.invite.reward_enabled=true 时显示在邀请页（`InviteShare`）规则摘要处；活动条件与「预算用完即止」写在邀请页活动规则里（BR-INV-24 ⑨、BR-INV-18 细则）；运营可改措辞，变量与含义不得改 |
| 登录后填写邀请码页·购买前版本 invite.post_login.skip_before_buy / .before_buy_hint（2026-10-18；2026-10-19 起保留不用） | 跳过，继续购买｜下单后将不能再填写邀请码 | 2026-10-19 起保留不用、键名不复用：购买触发的登录不再出填写邀请码页与绑手机页（BR-INV-03 细则「购买触发的登录」）。原用处：登录由点击购买触发时用这一版；跳过后继续本次购买（同上）；.skip_before_buy 同时用于购买版绑手机页的右上按钮（同文复用，不另设 invite.bind_phone_guide.skip_before_buy；2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） |
| 邀请人绑定成功 invite.bound_toast（2026-10-18） | 已绑定邀请人 | 随登录请求绑定成功、或在填写邀请码页绑定成功后的轻提示，之后回来源页（同上） |
| 随登录带上的邀请码未生效 invite.auto_bind_failed（2026-10-18） | 刚才的邀请码未生效：{reason} | 账号仍可补填时是填写邀请码页顶部的说明，用户可改填或跳过；不可补填时（如 30408）、以及由点击购买触发的登录（2026-10-19 起不出填写邀请码页，BR-INV-03 细则「购买触发的登录」）作轻提示后回来源页或继续购买；{reason} 取 BR-INV-02 各码对应的错误文案（表 A）（BR-INV-06 细则） |
| 邀请落地页·在 App 中打开 invite_landing.open_in_app（2026-10-18） | 已安装凑狸，在 App 中打开 | 落地页的次要按钮，只把本页邀请码带进已安装的 App（路由 `InviteLink`，BR-INV-04 细则「邀请链接拉起 App」、BR-INV-18 细则）；措辞是代理拟的占位 |
| 注册被安全校验拦下 login.risk_blocked.desc（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；同日改为与提现同结构，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §3；措辞取自设计稿） | 账号没有创建，填写的手机号保留在本页，验证码需要重新获取。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 未登录用户用手机号注册、在验证码页提交得到 44001 时弹窗的说明句（不建号，BR-ID-05；验证码已清空，关闭弹窗后格子下显示 login.code.resend_needed，可重新获取）；发码请求得到 44001（手机号页【获取验证码】、验证码页【重新获取】）时改用下一行 .desc_send（2026-10-18）；标题与按钮同 `withdraw.risk_blocked.desc`；申诉由客服按被拦截的请求（注册类）代为登记（BR-ID-36 细则「被拦截请求申诉」，2026-10-05） |
| 发码时被安全校验拦下 login.risk_blocked.desc_send（2026-10-18，登录 v2 画板（couli-runs design-hifi review-login/v2）） | 验证码没有发送，填写的手机号保留在本页。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 发码请求得到 44001（发码判定，BR-ID-05）时弹窗的说明句，按请求动作而不按是否注册选用：手机号页点【获取验证码】被拦时不发码、不进验证码页，留在手机号页；验证码页点【重新获取】被拦时（如首次发码后号码进了黑名单）没有发出新码，留在验证码页，旧码按 BR-ID-05 不受影响，不显示 login.code.resend_needed。与 login.risk_blocked.desc 同结构——标题仍按 risk_msg.&lt;code> 优先（没配时用表 A 44001 默认），按钮同 `withdraw.risk_blocked.desc`（cs.appeal_entry），申诉按 BR-ID-36 细则「被拦截请求申诉」；句式按 2026-10-05 三处 44001 弹窗的统一结构（结果、保留什么、统一的后半句），发码被拦不等于旧码作废（旧码状态按 BR-ID-05；首次发码时还没有验证码），所以不写「验证码需要重新获取」，也不写「账号没有创建」（发码时号码可能已属老账号） |
| 换手机号被安全校验拦下 phone_change.risk_blocked.desc（2026-10-05，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §3；措辞取自设计稿，「验证码需要重新获取」一句按与注册同结构补上） | 手机号没有更换，当前手机号不变，填写的新手机号保留在本页，验证码需要重新获取。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 已登录用户更换手机号、提交新手机号得到 44001 时弹窗的说明句（新号命中黑名单，BR-ID-06；验证码已清空，关闭弹窗后留在验证新手机号这一步）；标题与按钮同 `withdraw.risk_blocked.desc`；申诉由客服按被拦截的请求（换手机号类）代为登记（BR-ID-36 细则「被拦截请求申诉」，2026-10-05） |
| 微信登录拉不起 login.wechat_unavailable | 未安装微信，请使用其他方式登录 | 检测为未安装时不显示微信登录按钮；本提示只在检测结果未知、点击后拉不起微信时出现，登录页保留其他登录方式（BR-ID-04 细则「未安装微信时」，2026-10-03 功能对照 G-31） |
| 微信分享不可用 share.wechat_unavailable | 未安装微信，可以复制后分享 | 未安装时分享面板不列微信渠道，保留复制、保存海报与系统分享；H5 指定微信渠道而本机没有微信时提示一次（BR-ID-04 细则） |
| 客服入口·未安装微信 cs.wechat_unavailable | 未安装微信，无法直接打开客服。可以复制客服链接，在装有微信的设备上打开 | 按钮【复制客服链接】【去帮助中心】；不直接打开客服链接（BR-ID-04 细则） |
| 客服入口·未安装微信与打不开时的按钮 cs.copy_link / cs.go_help（2026-10-21 按 App 内高保真第 3 批定稿 W-14 扩大用途，画板 CsOpenFailed-v2） | 复制客服链接｜去帮助中心 | 在上一行的提示里出现，也在客服打不开时的半屏（cs.open_failed.\*，本表下文）里出现；复制的是 /v1/config kf 里的客服链接，没有链接时不显示【复制客服链接】，两处的说明也不提它：没装微信用 `cs.wechat_unavailable.no_link`「未安装微信，无法直接打开客服」，打不开用 `cs.open_failed.desc_no_link`「请稍后再试」；从帮助中心打开的、封禁期间和强更时不显示【去帮助中心】：前一种本来就在里面，后两种打不开；原写「只在上一行的提示里出现」 |
| 复制反馈·客服链接 cs.copy_link.done（2026-10-05，docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §3；措辞取自设计稿） | 已复制客服链接 | 点【复制客服链接】（cs.copy_link）成功后的轻提示，提示后留在原半屏 |
| 客服申诉入口 cs.appeal_entry（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；措辞取自设计稿） | 联系客服申诉 | 提现、注册、换手机号、绑定或更换收款账号、首次绑定手机号被 44001 拦下时弹窗里的按钮（`withdraw.risk_blocked.desc`、`login.risk_blocked.desc`、`phone_change.risk_blocked.desc`，后者 2026-10-05 加；发码阶段的 `login.risk_blocked.desc_send` 2026-10-18 加；`payout_account.risk_blocked.desc`、`bind_phone.risk_blocked.desc` 2026-10-21 按 App 内高保真第 2、3 批定稿加，收款账号是 BR-ID-36 细则「被拦截请求申诉」已列的类型）；打开客服（`/v1/config.kf`，未安装微信时按 cs.wechat_unavailable）；申诉由客服核对后在后台按被拦截的请求代为登记（BR-ID-36 细则「被拦截请求申诉」，规划/04 §11.2 `risk.appeal`） |
| 更新提示的按钮 app_update.go_store / app_update.later | 去更新｜暂不更新 | 【去更新】跳应用商店，是强更页（ForceUpdate）唯一的按钮，强更页另有下一行的次要入口（第 2 轮评审后改）；【暂不更新】只出现在可关闭的更新提示里，记录方式见 规划/03 §4.1（2026-10-03 功能对照 G-24）。标题与说明取版本检查接口的 update_title、update_notes；没有时强更页用 error.10405，可关闭的更新提示用 app_update.optional.\*（2026-10-21 按 App 内高保真第 3 批定稿 W-07 区分，见本表下文） |
| 强更页的次要入口 app_update.privacy_policy / app_update.delete_account / app_update.cancel_deletion | 隐私政策｜注销账号｜撤销注销 | 只在强更页出现，样式弱于【去更新】。没有注销入口的安装包（BR-ID-27 细则「内测包不显示注销入口」）只有「隐私政策」一项。「隐私政策」打开隐私中心（强更状态下只显示协议、两份清单与【撤回同意】）；「注销账号」进入注销流程，账号在冷静期内时这一项显示「撤销注销」，未登录时先显示「注销账号」、登录后按注销进度进入申请或撤销；完成或取消后回到强更页（规划/03 §4.1，BR-ID-01 细则「受限会话」；2026-10-03 第 3 批第 2 轮评审后补） |
| 暂时无法更新 app_update.unavailable / app_update.retry | 暂时无法更新，应用商店里还没有可以安装的新版本，请稍后再试｜重试 | 强更页点【去更新】时，候选商店（含默认商店）的已上架版本都低于目标、或本机都打不开时显示，不打开任何商店；只有一家商店的端渠道同样适用。【重试】重新取版本检查结果再选一次；不给任何下载地址或下载入口，不在 App 内下载安装包（拍板第二批 TECH-19；BR-ID-01 细则「【去更新】打开哪家商店与保存前的核对」，规划/03 §4.1；2026-10-03 第 5 批第 2 轮评审后补；第 3 轮评审后删去 app_update.official_site「去官网下载」，该键不再新增） |
| 比价无返利弹窗 no_rebate.price_compare.confirm（**2026-12-09 起保留不用**：拼多多下单前不再做比价预判，负责人 2026-12-09 定 D-33，键名不复用，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；本表以下至「相似商品入口」各行同） | 这件商品这次被判为比价，没有返利 | 以下是 2026-12-09 前的用法：只在 open 响应 no_rebate_cause=price_compare 时出现，代替 BR-PRICE-13 原返利归零确认框（见其细则「取代」）；按钮【看看相似商品】（no_rebate.price_compare.similar）【仍去购买（无返利）】，可关闭；另有文字入口「查看说明」（no_rebate.price_compare.help，下一行）；不显示任何返利金额；弹窗本身不写等待时长与其他避免做法，这些只写在比价说明文章里（BR-TEXT-03「比价说明入口」，2026-10-05 负责人确认）（BR-PRICE-08 细则「无返利原因」，2026-10-03 功能对照 G-09；开关默认关） |
| 比价无返利弹窗·说明入口 no_rebate.price_compare.help（2026-10-05，docs/changes/20261005-比价说明与界面默认项.md §1；2026-12-09 起保留不用，同上） | 查看说明 | 以下是 2026-12-09 前的用法：弹窗里的文字入口，打开 /v1/config.help_links.price_compare 配置的比价说明文章（与 BR-TEXT-03 订单侧三处是同一篇）；没有配置时不显示；不占弹窗的按钮位 |
| 比价无返利卡片原因行 no_rebate.price_compare（2026-12-09 起保留不用，同上） | 这次被判为比价，没有返利 | 以下是 2026-12-09 前的用法：卡片按 open 响应换成无返利态后显示在返利位置，旁边保留文字入口【看看相似商品】；其他无返利情形仍显示「暂无返利」 |
| 相似商品入口 no_rebate.price_compare.similar（2026-12-09 起保留不用，同上） | 看看相似商品 | 以下是 2026-12-09 前的用法：进入搜索页，平台同原商品，搜索词取卡片标题，去掉原商品（BR-PRICE-08 细则） |
| 搜相似商品 btn.search_similar（2026-10-21，负责人确认，`docs/changes/20261021-首页弹窗动效与搜相似商品.md` §1） | 搜相似商品 | 识别结果或深链、链接直达的详情取到无返利（rebate_basis=no_rebate，含联盟答不可推广，2026-12-09）时，放在 no_rebate.notice 提示旁（收藏夹除外），取不到标题时不出本按钮、改给【用商品名搜索】（2026-12-09 代理默认，请负责人过目）；识别、深链或直接打开详情时就已下架的，放在「商品已下架」那一句旁，取不到标题时不出本按钮、改给【用商品名搜索】（同表 A 30132 的按钮）（D-31）；点购买时下架（30141）或京东 30121，作列表上顶部轻提示的按钮、详情里那一句提示页的按钮（放在原购买按钮的位置），Agent 场景跟在对话末尾追加的提示后（D-35 c）；点购买时 30148（外部链接来的卡与从外部链接进入的详情，2026-12-09）位置同 30121，Agent 场景只有用户粘贴的查返利卡、只带本按钮，取不到标题时不出本按钮、改给【用商品名搜索】（BR-PRICE-08 细则「搜相似商品」第 5 种，代理默认）；进入搜索页，搜索词取该商品的标题，按搜索结果的过滤列出有返利的商品；不是同款、不写「同款」「更便宜」。出现位置、按钮主次与搜索参数只在 BR-PRICE-08 细则「搜相似商品」（2026-11-05 无返利不出卡后改，原写「识别结果卡显示「暂无返利」」；负责人 2026-12-09 定 D-31、D-35 c 后改，不再放在置灰的卡片上，原句见本条「取代」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`） |
| 订单列表查询范围提示 order_list.history_hint | 只显示 {date} 之后的订单，更早的订单请联系客服 | 包内默认：更早的订单请联系客服。只在服务端返回 earliest_visible_date 时显示在列表底部；{date} 按 BR-TEXT-11 的纯日期格式；默认配置不限制范围，此时不显示（BR-ID-30 细则「订单类记录」，2026-10-03 功能对照 G-14） |
| 订单列表状态分组 order_status_group.all / .estimating / .credited / .no_rebate | 全部｜预估中｜已结算｜无返利 | 订单列表自购、分享子 Tab 下的分组 Tab，成员只按 BR-TEXT-02 细则「订单列表的状态分组与查找」；不得改成「待结算」「结算中」（BR-TEXT-13）（2026-10-03 功能对照 G-60） |
| 订单列表筛选与搜索 order_list.filter.platform / .filter.month / .search.placeholder | 平台｜月份｜搜订单号或商品名 | 分享子 Tab 的搜索框提示改用 order_list.search.placeholder_share「搜商品名」（分享单不按单号搜）（2026-10-03 功能对照 G-60） |
| 分享单里好友买的其他商品 order_list.other_product | 好友购买的其他商品 | 分享单 is_other_product=true 时代替标题显示（服务端不下发标题与商品图），订单列表、订单详情与 AI 助手的订单卡片共用（BR-TEXT-02 细则「订单的检索范围与分享单的投影」，2026-10-03 第 4 批第 1 轮评审后补） |
| 预售单定金金额 order_list.deposit_amount | 已付定金 {amount} | display_status=DEPOSIT_PAID 且 pay_amount_fen 不为 null 时代替实付金额显示；{amount} 按 BR-TEXT-10（BR-TEXT-02 细则「预售单的付款金额」，2026-10-03 功能对照 G-63） |
| 订单行的复制按钮 order_list.copy_label / order_list.copy_spoken（2026-11-12，编排裁定 D10-1248 ⑨、D10-1275，代理补全的默认） | 复制｜复制订单号 {no} | 只在本人自购单上出现（分享单不给复制按钮，BR-TEXT-02 细则「订单号的显示」），订单列表与订单详情共用。copy_label 是看得见的按钮文字；copy_spoken 是读屏名称，{no} 为本行完整订单号 order_no，不缩写、不脱敏（03 §10.5 ②）。复制成功的提示仍用 order_detail.copy.done |
| 比价订单标识 order.tag.price_compare（标识与订单列表由负责人 2026-11-05 确认，订单详情按编排口径；键名、自购与分享子 Tab 都显示是代理补全的默认，用词「比价订单」取负责人原话；docs/changes/20261105-返利按接口实际金额展示.md） | 比价订单 | orders.is_price_compare=true 时显示在订单列表的订单卡与订单详情（自购、分享子 Tab 都显示，代理补全的默认）；不是状态，不代替状态文案与金额，金额照常按接口返回的实际佣金（BR-TEXT-03「比价订单」行、BR-CALC-16）；识别字段未核实的平台该值为空、不显示；AI 助手的订单卡、推送与站内信不显示（2026-11-05，代理补全的默认）；「比价」二字按 BR-TEXT-13 allow_keys 放行；归资金术语键（BR-TEXT-12 细则） |
| 预售单时间线 order_timeline.deposit_paid / order_timeline.final_paid | 付定金 {time}｜付尾款 {time} | 只用于预售单；没有定金时间时 order_timeline.deposit_paid 只显示「付定金」（BR-TEXT-02 细则「时间线」） |
| 订单详情查看商品 order_detail.view_product | 查看商品 | 订单详情商品信息区的入口，显示条件见 BR-TEXT-02 细则「详情页的「查看商品」」（2026-10-03 功能对照 G-62） |
| 金额隐藏开关 amount_mask.hide / amount_mask.show | 隐藏金额｜显示金额 | 「我的」、钱包、订单页金额区小眼睛按钮的无障碍标签；隐藏时金额统一显示「****」（BR-TEXT-10 细则「金额隐藏」，2026-10-03 功能对照 G-64） |
| 找回指引入口 claim.guide.entry | 订单号在哪里找？ | 找回表单订单号输入框下方；打开 help_links.claim_guide.&lt;platform> 的帮助文章，未配置时不显示（BR-ATTR-17 细则「找回页的填写指引」，2026-10-03 功能对照 G-15） |
| 找回指引·订单号 claim.guide.order_no | 请填写{platform_name}订单详情页显示的订单编号，整串填写；主订单号、子订单号都可以 | 包内默认：请填写订单详情页显示的订单编号，整串填写。选定平台后显示 |
| 找回指引·付款日期 claim.guide.paid_date | 请填写付款成功的日期；预售订单填付定金的日期 | 付款日期输入框下方 |
| 找回指引·期限 claim.guide.window | 付款后 {claim_window_days} 天内可以申请找回 | {claim_window_days} 取 `/v1/config` 的 `claim.window_days`（服务端由 claim.window_hours 向下取整到天派生，BR-ATTR-17 细则「找回页的填写指引」）；为 null 时整句不显示（BR-TEXT-12），不写死天数（BR-TEXT-13）；帮助文章里不写期限数字 |
| 找回指引·核对提示 claim.guide.caution | 填错会占用今天的找回次数，请核对后再提交 | 提交按钮上方；不写具体次数 |
| 找回记录空态 claim.records.empty（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；措辞取自设计稿） | 还没有找回申请 | 找回页「找回记录」没有任何记录时显示，版式同有记录时的列表区，不给按钮 |
| 提现记录与详情·到账金额 withdraw_detail.net.expected / withdraw_detail.net.actual | 预计到账 {net}｜实际到账 {net} | 审核中、打款中（PENDING_REVIEW、APPROVED、PAYING）的单用前一句，已到账（PAID_API、PAID_MANUAL）的单用后一句，列表与详情同一规则；{net} 取接口的 net_fen，按 BR-TEXT-10 格式化；未通过、打款未成功的单不用这两个键（BR-TEXT-01 术语表，负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §1）；在 `withdraw_detail.` 前缀内，归资金术语（BR-TEXT-12 细则） |
| 提现详情·交易流水号 withdraw_detail.trade_no / .copy / .copied | 交易流水号｜复制｜已复制交易流水号 | 只在提现详情、PAID_API 或 PAID_MANUAL 且有 channel_order_id 时显示，旁边是【复制】按钮，复制成功后提示第三句；列表不显示；不写「可在支付宝账单中查到」（BR-WDR-25 细则「交易流水号」，2026-10-03 功能对照 G-70） |
| 提现页·页头 withdraw.balance_line / withdraw.remaining_counts | 可提现余额 {amount}｜今日还可提 {daily} 次，本月还可提 {monthly} 次 | {amount} 取 rules 的 withdrawable_fen，按 BR-TEXT-10 格式化；次数取 rules 的今日与本月剩余次数（BR-WDR-04 细则「提现页的金额输入与提交后去向」，2026-10-03 功能对照 G-72，下同） |
| 提现页·本次上限 withdraw.max_line | 本次最多可提 {amount} | 只在 max_withdrawable_fen 小于可提现余额时显示在输入框下方 |
| 提现页·全部提现 withdraw.all | 全部提现 | 填入 max_withdrawable_fen；为 0 或不能提现时置灰 |
| 提现页·预估 withdraw.estimate / withdraw.estimate.net_only | 预计到账 {net}（手续费 {fee}，代扣个税 {tax}），以实际到账为准｜预计到账 {net}，以实际到账为准 | 金额都取 rules 的估算字段；手续费与税额都为 0 时用后一句；估算字段为空时整行不显示 |
| 提现页·估算计算中 withdraw.estimate.calculating | 计算中… | 输入金额一变化就替换旧估算，新估算返回且归属核对通过后换成上一行；清空输入时估算行隐藏，估算请求失败或超时时也隐藏（BR-WDR-04 细则，2026-10-03 第 5 批第 1 轮评审后补） |
| 提现页·规则入口 withdraw.rules_link | 提现规则 | 页底文字入口，打开 help_links.withdraw_rules，未配置时不显示 |
| 提现被安全校验拦下 withdraw.risk_blocked.desc（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；措辞取自设计稿） | 这笔提现没有提交，金额没有冻结，可提现余额不变，已填的金额保留在本页。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 提现提交得到 44001 时弹窗的说明句；弹窗标题取表 A 44001 的文案（risk_msg.&lt;code> 优先，默认「操作未通过安全校验」），按钮【知道了】与【联系客服申诉】（cs.appeal_entry）；不说明命中了什么规则（BR-WDR-03 ③a、BR-ID-31）；申诉由客服按被拦截的请求（提现提交类）代为登记，撤销后本人重新提交，被拦的提现不自动恢复（BR-ID-36 细则「被拦截请求申诉」，2026-10-05） |
| 分享面板·复制 share.copy_full / share.copy_tpwd_only / share.copy_link_only | 复制完整文案｜只复制淘口令｜只复制链接 | 第二个只在淘宝商品出现，第三个用于京东、拼多多；淘宝取不到推广链接或口令时都不出现（BR-ATTR-10 细则；规划/01 F-SHARE-08，2026-10-03 功能对照 G-83，下同） |
| 分享面板·复制后 share.copied / share.open_wechat | 已复制，可以打开微信粘贴给好友｜打开微信 | 复制成功后提示；【打开微信】经微信 SDK 打开，本机没有微信时不显示按钮，提示改用表 C 的 share.wechat_unavailable |
| 分享面板·保存图片 share.save_images / share.saved / share.save_images.partial / share.save_images.failed（后两键 2026-11-26 随架构评估 `RA-05` 补，代理起草默认措辞）/ share.save_images.dedup_all / share.save_images.dedup_one / share.saving（后三键 2026-12-06，App 界面二次改进稿，措辞取画板，键名是代理补全的默认） | 保存图片｜已保存 {n} 张图片到相册｜已保存 {succeeded}/{total} 张图片，其余保存失败｜图片保存失败，请稍后重试｜所选图片已保存到相册，没有重复保存｜这张图片已保存到相册，没有重复保存｜保存中 | 海报与商品主图可多选后一次保存；按 `media.saveImage` 逐张结果渲染：`succeeded === total && total > 0` 用 `share.saved`、`0 < succeeded < total` 用 `.partial`、`succeeded === 0` 用 `.failed`（严禁 0 张成功报成功；用户主动取消不报成功）；首次保存的权限说明按表 D；普通（BR-TEXT-12 细则）。同一次进页已经存过的图，再点保存不重复存（2026-12-06 起，负责人 2026-12-05 同意保留，规则只在本行）：这次所选的图全部已存过时不调保存、提示 `.dedup_all`；在大图里点【保存这张】而这张已存过时提示 `.dedup_one`；所选里有已存过的、也有没存过的，只存没存过的那几张，提示按这次实际保存的张数套上面三键；「存过」只记这一次进页、存成功的图，离开分享页就清空，保存失败的图不算存过。代价：用户在相册里删了图、想在同一次进页里再存，要先离开这一页再进来。`share.saving` 是【保存图片】等待保存结果时的按钮字（按钮置灰） |
| 分享页·预估推广收益 share.est_promo（2026-10-05，docs/changes/20261005-分享赚与范围调整.md §1；本行起至「热销榜·说明」各行的键名与措辞是代理补全的默认：分享页与分享赚入口页各行负责人 2026-10-05 确认（规划/06「分享赚与范围调整待确认」第 2 项），「热销榜·说明」行的措辞负责人 2026-10-05 确认（docs/changes/20261004-设计方向第三轮.md §7 A），键名代理自定（00 §9）；「收藏」行已确认（2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.70）） | 预估推广收益 {amount}｜以平台结算为准 | 只在 `ProductShare` 给分享者本人看，{amount} 取 `POST /v1/shares` 返回的 share 报价，按 BR-TEXT-10 格式化（单一金额；2026-11-05 起正常不出现区间，兼容保留：区间按区间写法）；金额为 0 或拿不到时整行不显示；不进分享文案、海报、中间页（BR-PRICE-06）；用户界面不出现「佣金」 |
| 分享页·包含项 share.include.title / .price / .sale_price / .pre_coupon / .coupon / .tpwd / .link | 标题｜券后价｜售价｜券前价｜券面额｜下单口令｜下单链接 | 文案区的勾选项；`.tpwd` 只在淘宝出现，`.link` 用于京东、拼多多（淘宝另有链接时也可出现）；淘宝的 `.tpwd`、京东和拼多多的 `.link` 必选，显示为已包含、不能取消（BR-TEXT-20 细则「分享页文案」）。价格类勾选项按商品实际返回的字段出现（负责人 2026-10-05 确认，docs/changes/20261005-分享文案字段与后台改会员信息.md §1）：有券时 `.price`、`.pre_coupon`、`.coupon`；无券时只有 `.sale_price`（代替 `.price`）；拼多多的标签按 BR-PRICE-04 加「拼单」 |
| 分享页·文案操作 share.copy_text / share.copy_text.regen_confirm / share.system_share | 复制文案｜会重新生成文案，你的修改不保留｜分享 | 第二句在用户编辑过文案后再改勾选项时弹出，【确定】【取消】沿用通用按钮键；【分享】调起系统分享面板 |
| 分享页·生成失败 share.generate_failed / share.retry | 分享链接生成失败，请稍后重试｜重试 | `POST /v1/shares` 失败且不是授权类错误时；授权类错误（30101、30111）按表 A 走授权引导；淘宝取不到推广链接或口令时按表 A 对应码，不出复制与分享按钮 |
| 分享赚入口页 share_hub.title / .paste / .paste_hint / .go_share / .from_favorites / .favorites_empty / .rule_note | 分享赚｜粘贴｜粘贴商品链接或口令，生成你的分享链接｜去分享｜从收藏夹选｜收藏夹还没有商品，先去逛逛吧｜好友通过你的链接下单，你得推广收益；好友本人不获得返利 | `ShareHub`；识别不到用表 A 的 30132；`.favorites_empty` 只在收藏本身为空时用，收藏里只剩返利为 0 或联盟查不到（invalid=true）的商品时用 favorites.unavailable.notice，不带【清除】（BR-PRICE-08 细则「无返利不出卡」，2026-11-05；负责人 2026-12-09 定 D-32，原写「只剩无返利商品时用 favorites.no_rebate.notice」作废）；`.rule_note` 归资金术语键（BR-TEXT-12 细则） |
| 收藏 favorite.add / .added / .removed / .invalid / favorites.empty | 收藏｜已收藏，可在「我的 - 收藏夹」查看｜已取消收藏｜已失效｜还没有收藏的商品 | `favorite.added` 2026-12-06 前为「已收藏」，负责人 2026-12-06 确认改为定稿 `ProductFavorited-v2` 的原句（App 界面二次改进稿 X-22）；收藏夹已满用表 B 的 20001.favorites_full；商品详情底栏与收藏夹（规划/01 F-PROD-12，docs/changes/20261005-分享赚与范围调整.md §3）；`favorite.invalid`「已失效」2026-12-09 起保留不用、键名不复用：查不到的收藏不出卡、不标「已失效」，计入 `favorites.unavailable.notice`（负责人 2026-12-09 定 D-32，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`） |
| 热销榜·说明 rank.notice / rank.sales.tb / rank.sales.neutral | 名次与销量来自平台，按平台返回的顺序排列｜近 30 天销量 {sales}｜销量（以平台返回为准）{sales} | `HotRankList` 顶部说明与卡片销量行；{sales} 原样显示接口返回值，接口没有该字段时整行不显示（规划/01 F-PROD-13；docs/changes/20261004-设计方向第三轮.md §7 A）；2026-11-05 起 `rank.sales.neutral` 也用于商品详情标题下的销量行（只拼多多，{sales} 取详情接口 `sales_text`，按平台开关、09 实测登记后上线，规划/01 F-PROD-05，docs/changes/20261105-商品详情v3定稿.md；键名不另设） |
| 价格走势 price_trend.title / .source / .empty | 近 30 天券后价｜凑狸记录的券后价｜暂无价格记录 | 商品详情折叠模块（规划/01 F-PROD-14，docs/changes/20261005-分享赚与范围调整.md §3、§4）；摘要句只用 BR-TEXT-13 细则「降价表述」的法务确认前模板；不出现「历史最低」「史低」「全网最低」「最低」 |
| 价格走势·无券商品 price_trend.title.general / price_trend.source.general（代理取名；2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.96） | 近 30 天价格｜凑狸记录的价格 | 详情报价不含券的商品用这两句代替 price_trend.title / .source，不出现「券后」（BR-PRICE-04；口径同 price_basis.general，规划/06「设计方向第三轮待确认」第 7 项）；空状态仍用 price_trend.empty（规划/01 F-PROD-14 ①） |
| 商品详情·券标签 coupon.tag / coupon.valid_until（2026-11-05 商品详情 v3 定稿，docs/changes/20261105-商品详情v3定稿.md；本行起至「商品详情·反馈提交」各行的措辞取定稿画板，键名是代理补全的默认） | {amount} 券｜{end_at} 前有效 | 两段用「 · 」连成「¥10 券 · 11-10 23:59 前有效」；{amount} 按 BR-TEXT-10，{end_at} 按 BR-TEXT-11 未来时间写到分钟；取不到结束时刻只显示前半，无券整块不显示（BR-PRICE-04 细则「商品详情的券标签」）；普通（说的是券，不说返利） |
| 商品详情·主图页码 product.gallery.position / product.gallery.position.a11y | {index}/{total}｜第 {index} 张，共 {total} 张 | 主图 ≥ 2 张时显示在主图右下角；读屏用第二句并进主图名称（「商品图：…，第 1 张，共 5 张」）；只有 1 张不显示（规划/01 F-PROD-05）；普通 |
| 标题前平台标签 platform.tag.taobao / .tmall / .jd / .pdd（负责人 2026-11-05：标题前改实底文字标签，列表卡也统一用） | 淘宝｜天猫｜京东｜拼多多 | 商品详情、列表卡、AI 卡、订单卡等标题前的实底文字标签（规划/03 §10.2 `PlatformBadge` 标题标签形态）；字与 BR-TEXT-24 标识键表的平台中文名一致，淘宝商品 shop_type=tmall 时用 .tmall；以后接唯品会、抖音按标识键补一行；读屏把标签与标题读成一句；普通 |
| 商品详情·店铺块 shop.enter / shop.name.fallback / shop.a11y / shop.a11y.enter | 进店｜店铺｜{platform_name}店铺，{shop_name}｜{platform_name}店铺，{shop_name}，进店 | 「进店」是店铺块右侧的胶囊，只在能进店时显示（BR-PRICE-21 细则「进店」）；店名为空时行标题用「店铺」；读屏名称以平台中文名开头（{platform_name} 取标题标签的字，天猫店为「天猫」，BR-TEXT-24），能进店时用 .a11y.enter、整块读成一个按钮；店铺头像是装饰、不读；普通 |
| 商品详情·店铺评分 shop.score.desc / .serv / .lgst / .level | 描述｜服务｜物流｜店铺等级 | 店铺块店名下一行，每项「标签 + 接口原样值」（拼多多「高 / 中 / 低」，京东店铺等级原样数字），值不进字典；某项为空只隐藏该项，都为空整行不显示；只在平台开关打开、09 实测登记后才下发（规划/01 F-PROD-05，BR-TEXT-13 细则「虚拟数据」）；普通 |
| 价格走势·数据块 price_trend.current / price_trend.mode | 当前｜近 30 天最常见价 | 走势展开区最上面两个并排的数据块，值按 BR-TEXT-10；无券、拼多多同一写法；暂无价格记录时不显示（规划/01 F-PROD-14 ⑧；取值见 BR-WATCH-19 细则「商品详情价格走势的最常见价」）；不拼进摘要模板句（BR-TEXT-13 细则「降价表述」）；普通（说的是商品价格） |
| 价格走势·最常见价口径句 price_trend.mode.note / .note.general / .note.pdd / .note.pdd.general | 最常见价按每天最后一次记录的券后价统计｜最常见价按每天最后一次记录的价格统计｜最常见价按每天最后一次记录的拼单券后价统计｜最常见价按每天最后一次记录的拼单价统计 | 放在走势展开区来源说明下方，与两个数据块同时出现、同时隐藏；有券、无券、拼多多有券、拼多多无券各用一句；最后一句是代理补全的默认（拼多多无券稿没画）；普通 |
| 价格走势·拼多多 price_trend.title.pdd / .source.pdd / .title.pdd.general / .source.pdd.general | 近 30 天拼单券后价｜凑狸记录的拼单券后价｜近 30 天拼单价｜凑狸记录的拼单价 | 拼多多商品分别代替 price_trend.title / .source（有券）与 .title.general / .source.general（无券），与主价口径词「拼单」一致（BR-PRICE-04、BR-PRICE-05）；无券两句是代理补全的默认（稿上没画）；空状态仍用 price_trend.empty；普通 |
| 商品详情·反馈入口 feedback.entry.question / .action（负责人 2026-11-04 定加「反馈」入口，内测期上） | 价格或返利不对？｜反馈给我们 | 价格走势下方一行，整行是一个按钮，点开反馈半屏（规划/01 F-PROD-15）；第二句用强调色加下划线；普通（例外表理由：只是请用户反馈，不说有没有返利、金额或提现状态） |
| 商品详情·反馈半屏 feedback.title / feedback.reason.price / .rebate / .info / .other | 反馈问题｜价格不对｜返利不对｜商品信息有误｜其他 | 原因四选一、必选，默认都不选，没选时【提交】不可点；负责人定加反馈入口；「价格不对 / 返利不对」出自编排提议并获负责人同意，「商品信息有误 / 其他」为代理补全（规划/01 F-PROD-15，docs/changes/20261105-商品详情v3定稿.md「负责人原话」第 1 条）；普通（`.rebate` 的例外理由同上） |
| 商品详情·反馈补充说明 feedback.note.label / .placeholder / .count | 补充说明（选填）｜请不要填写手机号等个人信息｜{count}/100 | 选填，最多 100 字，满后不能再输入；{count} 为已输入字数；普通 |
| 商品详情·反馈提交 feedback.submit / feedback.sent | 提交｜已收到，谢谢反馈 | 提交成功后半屏关闭、页顶轻提示第二句（完成态）；失败时半屏不关、已选已填保留，按通用网络错误提示；超限按表 A 42901（每日上限见 BR-ID-02 细则「商品反馈与进店」，规划/01 F-PROD-15）；普通 |
| 第三方页容器加载失败 external_page.load_failed / external_page.retry / external_page.close | 页面打不开，请检查网络后重试｜重试｜关闭 | `ExternalWebView` 主框架连不上、域名解析失败、超时或证书错误被取消时的原生错误页；不显示出错的完整 URL；网站自己返回的 4xx、5xx 页面照常显示（规划/03 §5.1，2026-10-03 功能对照 G-82） |
| 设置页·清除缓存 settings.clear_cache / .size / .confirm / .confirm_ok / .confirm_cancel / .done | 清除缓存｜{size}｜只清除图片和网页缓存，不会退出登录，也不会清除你的设置｜清除｜取消｜已清除 | {size} 为图片与 WebView 缓存的合计，按 KB / MB 取整显示；点【清除缓存】先出确认框；不清的内容见规划/03 §4.3（2026-10-03 功能对照 G-89）；游客（已同意、未登录）的设置页同样显示（BR-ID-02 细则，2026-10-05） |
| 设置页·退出登录 settings.logout / .confirm / .confirm_ok / .confirm_cancel（2026-10-05，docs/changes/20261005-比价说明与界面默认项.md §2） | 退出登录｜确定退出登录？｜退出登录｜取消 | 只在已登录时显示；点【退出登录】先出确认框，点 .confirm_ok 才退出（退出的处理按规划/01 F-ACC-05），点 .confirm_cancel 或关闭确认框不退出 |
| 设置页·剪贴板开关 settings.clipboard_auto / .desc（2026-10-05 登记，措辞取自设计稿；2026-10-17 副标题随改版改写，`docs/changes/20261017-剪贴板自动识别改版.md`；2026-12-29 副标题去掉「否则可以用粘贴入口；可以随时关闭」：设置页上没有粘贴入口，能不能关看旁边的开关就知道，`docs/changes/20261229-去掉误导的设置说法.md`） | 打开 App 自动识别剪贴板｜系统允许时，识别复制的商品链接或口令 | 设置页开关一行的标题与副标题；`settings.clipboard_auto` 另作鸿蒙剪贴板读取权限说明屏（表 D `perm.clipboard.purpose` 那一屏）的标题，不另设 `perm.clipboard.title`（2026-12-08，改进稿第 3 批 X-52，代理按默认定，`docs/changes/20261208-App界面第3批回写.md`）；什么时候显示只按 BR-ID-16，默认开启（2026-10-30，docs/changes/20261030-剪贴板默认开启.md），已同意隐私政策的游客也显示，基本模式不显示；不再出表 D 的 clipboard.consent.* 弹层（已停用）；不写「一定会自动识别」「不会弹系统提示」之类的承诺（09 CAP-X-02 未验证）；开关的适用范围、读取时机与方式只按 BR-ID-16 |
| 粘贴入口·说明文字 clipboard.paste_hint / .agent（2026-10-17，`docs/changes/20261017-剪贴板自动识别改版.md`；不带后缀的 `clipboard.paste_hint` 2026-12-08 起保留不用） | 粘贴查返利｜让 AI 查返利 | `clipboard.paste_hint` 原用在首页的粘贴入口（iOS UIPasteControl、鸿蒙 PasteButton 旁的说明文字与 Android 自绘粘贴按钮的文字）；负责人 2026-12-08 批注去掉首页粘贴行（D-29，`docs/changes/20261208-App界面第3批回写.md`；降级时首页也不放是负责人 2026-12-17 确认的，见 BR-ID-16 细则「系统拒绝的终态与降级入口」）后别处都不用，照 `clipboard.prompt` 的先例键保留、不删、客户端不再显示。`.agent` 用于 AgentChat 页的胶囊（规划/03 §4.6、§7.5）：iOS UIPasteControl、鸿蒙 PasteButton 旁的说明文字（控件本身用系统文字，BR-ID-16「按钮文字」），Android 自绘胶囊直接写这一句；出现条件只按 BR-ID-16（原写「系统拒绝、不具备资格、开关关闭时的降级入口与常驻入口」） |
| 钱包·说明弹层 wallet.help.estimated / .pending_paused / .frozen / .fee_tax（2026-10-05，同上；措辞是代理起草的默认） | 还没结算的返利和推广收益的估计值，按联盟最新预估计算，以联盟结算金额为准，结算后计入可提现余额｜部分订单暂时不能结算，如有疑问请联系客服｜已申请提现、正在审核或打款的金额，这部分暂时不能再次提现｜提现时扣除的手续费与代扣的个人所得税，每次的金额以提现页显示为准 | 钱包「预估收益」「暂缓入账」「冻结中」与「手续费 / 税费」旁的问号点开的说明，做法沿用收益看板的说明弹层；依次对应 BR-TEXT-01 术语表「预估收益」与 BR-FUND-18、BR-TEXT-01 钱包进度行「暂缓入账」（不说明是维权还是 hold，BR-FUND-06）、术语表「冻结中」、BR-WDR-19 与 BR-WDR-20；只写含义，不写费率、税率、天数、金额门槛等数值；`wallet.` 前缀归资金术语（BR-TEXT-12 细则） |
| 关于页·复制诊断信息 about.copy_diagnostics / .done | 复制诊断信息｜已复制，可以粘贴给客服 | 可选功能（规划/01 F-OBS-06）；复制的内容是固定的英文字段名加值，不经字典；不含密钥、完整设备标识与令牌（2026-10-03 功能对照 G-88） |
| 复制反馈·订单号 order_detail.copy.done（2026-10-05，docs/changes/20261005-剪贴板默认开启与文案补登.md §2；本行与下面两行的措辞取自设计稿，负责人 2026-10-05「其他根据建议来」） | 已复制订单号 | 订单列表与订单详情的订单号【复制】成功后提示；分享单的单号脱敏、不能复制，不出现（BR-TEXT-02、F-ORD-16） |
| 复制反馈·邀请码 invite.copy_code.done（同上） | 已复制邀请码 | 「我的」页本人邀请码旁【复制】成功后提示；写入的内容按 BR-ID-16 记 hash，回前台不再识别；未成年账号不显示本人邀请码与复制按钮（BR-INV-19） |
| 复制反馈·邀请链接 invite.copy_link.done（同上） | 已复制邀请链接 | 邀请页【复制邀请链接】成功后提示；同上记 hash。各处复制提示按复制的对象各用各的键，不共用一句 |
| 余额流水·变动后余额 ledger.balance_after | 余额 {amount} | 每条分录行显示，{amount} 取 balance_after_fen，按 BR-TEXT-10 格式化，可为负；WITHDRAW_PAID 汇总条目不显示（BR-TEXT-19 细则「变动后余额」，2026-10-03 功能对照 G-75） |
| 首页·游客价值卡 home.guest_value.desc / .login（2026-10-21，App 内高保真第 1 批定稿，画板 HomeGuest-v3；本行起至表 C 末尾各行，除行内另注外措辞取自定稿画板，键名是代理补全的默认，规格 design/specs/app-*.md 已引用的键名照用） | 下单前先在凑狸查返利｜登录领返利 | 首页顶部原生区只对游客显示的一张卡（不是首页配置下发的卡片）；按钮是浅底次按钮（2026-12-08 起首页顶部原生区不再有实底主按钮，D-29；原写「本区主按钮仍是【粘贴】」）；点按钮进 `Login`，登录成功回首页后不再出现；不做关闭；不写收益金额与承诺（BR-TEXT-13） |
| 钱包·风控提示条第二行 wallet.risk_paused.sub（第 2 批，画板 WalletRiskFrozen-v2、WalletStates ②） | 浏览、购物照常。查看说明 | 接在「提现已暂停：{reason}」（BR-TEXT-01 钱包汇总口径、BR-TEXT-23 细则）下一行，只在 risk_state=frozen、提示条可点进 `RiskNotice` 冻结态时显示；提现冻结记录（withdraw_holds）引起的暂停提示条不可点，不显示这一行（这种暂停的原因文案见变更记录交编排项） |
| 钱包·预估进度行标签 wallet.estimate.progress_label（第 2 批，画板 WalletStates ④） | 结算进度 | credit_overdue=true、月份处改为「入账核对中」时右栏的标签；有月份时仍为「最早预计」（BR-TEXT-01 钱包进度行） |
| 提现页·预计到账说明 withdraw.net_note.title / .body / .footer（第 2 批，画板 WithdrawNoteNet） | 预计到账｜预计到账 = 提现金额 − 手续费 − 代扣个税；本次有手续费或代扣个税时会列在预计到账后面｜以实际到账为准 | 提现页「预计到账」旁问号点开的说明弹层，按钮【知道了】；只写构成，不写费率、税率与金额门槛（BR-WDR-19、BR-WDR-20） |
| 提现页·按收款方式的单笔上限 withdraw.method_max_line.wechat（第 2 批，画板 WithdrawWechat） | 微信零钱单笔最多提现 {method_max_amount} | 当前收款账号是微信零钱时显示在金额区；{method_max_amount} 取 rules 的限制值 withdraw.method_max_amount_fen.wechat（同表 B 30303.above_method_max），按 BR-TEXT-10 格式化，不写死金额（画板按默认值画「¥200」）；取不到时整行不显示 |
| 提现页·前置引导按钮 withdraw.go_payout_account / withdraw.go_labor_agreement / withdraw.go_rules（第 2 批，画板 WithdrawPageStates ⑥⑦⑧）/ withdraw.go_real_name（2026-12-06，App 界面二次改进稿 D-11，措辞取定稿 `WithdrawRealName`，键名是代理补全的默认） | 去绑定收款账号｜去签署劳务协议｜查看提现规则｜去实名认证 | rules 的 block_code 为 30305、10004（labor_agreement）、30309、30304 时显示在原因句下方（`.go_real_name` 对 30304，进实名认证页）；2026-12-06 起（D-11，负责人 2026-12-04 确认）钱包与「我的」余额卡【提现】下面的「还差哪一步」一行同用这几个按钮，原因句仍取表 A、表 B 的原文；那一行另有两处借用的入口：30303.self_purchase_required 后给【去首页逛逛】（`favorites.go_home`），30307 后给【修改收款账号】（字用 BR-TEXT-08 的入口词，进收款账号页），提现申请页同；钱包与「我的」进页就要取规则接口的限制值，接口下发待平台仓（契约线）承接（规划/04）；前两个进对应页，完成后回到提现页、保留已输入金额、不自动提交（BR-WDR-07 细则「前置步骤的回流」）；第三个打开 help_links.withdraw_rules，未配置时不显示 |
| 收款账号·微信零钱步骤说明 payout_account.wechat.steps_hint（第 2 批，画板 PayoutAccountWechat-v2） | 先完成短信验证，再去微信授权，授权回来后保存为收款账号 | 微信零钱未绑定时【去微信授权】上方；先后顺序只按 BR-ID-08 细则（短信二次验证在前、授权回来直接保存）；微信零钱通道开启后才出现（BR-WDR-33） |
| 收款账号被安全校验拦下 payout_account.risk_blocked.desc（第 2 批，画板 PayoutAccountBlocked） | 收款账号没有保存。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 绑定或更换收款账号得到 44001 时弹窗的说明句，已填内容保留；标题与按钮同 `withdraw.risk_blocked.desc`（cs.appeal_entry）；申诉由客服按被拦截的请求（收款账号类）代为登记（BR-ID-36 细则「被拦截请求申诉」） |
| 劳务协议·改版重签提示 labor_agreement.resign_hint（第 2 批，画板 LaborAgreementResign） | 劳务协议已更新，需要重新阅读并签署后才能提现 | 后台发布需重签的新版本后，已签旧版的用户进签署页时显示在顶部（代替首次签署的说明句）；重签条件与签署凭证只按 BR-WDR-31；协议正文仍待法务 |
| 核实身份（旧号加验）·通用 reverify.title / .heading / .desc（第 2 批，画板 WithdrawReverifyId / Oauth / Manual） | 核实身份｜需要先核实是你本人｜为保障账户资金安全，在这台设备上继续操作前，需要核实一次身份 | 三种方式共用的页头；不说明判定原因；出现条件、方式与有效期只按 BR-WDR-01 细则（判定、位置与有效期）、BR-WDR-03 ③b；加验的返回码、接口与 data.method 已由契约定义（10010、20005、`/v1/me/reverify*`，CT-26c 旧 #1353，2026-10-23），启用前开关为 0、用户看不到本页；通过后回到原页面，由用户重新操作 |
| 核实身份·输入身份证号 reverify.id.label / .placeholder / .note / .fail_limit / .submit（同上，画板 WithdrawReverifyId） | 身份证号｜请输入实名认证时用的身份证号｜只和你已完成的实名认证比对，不会另外核验或保存｜连续 {fail_limit} 次没有核实通过，今天不能再在 App 里核实，可以联系客服处理｜核实 | data.method=id_number；{fail_limit} 按 BR-TEXT-13 由变量渲染，取 BR-WDR-01 细则「加验依据」的连续失败上限（不在本句写死；画板 WithdrawReverifyId 写的是数字，记为设计下次改稿项） |
| 核实身份·失败上限无变量兜底 reverify.id.fail_limit.plain（2026-10-22，#169 评审 r2 N1；代理补全的默认） | 多次没有核实通过，今天不能再在 App 里核实，可以联系客服处理 | 加验错误数据里取不到 `{fail_limit}` 时代替 `reverify.id.fail_limit`（契约随 CT-26c） |
| 核实身份·第三方重新授权 reverify.oauth.title / .desc / .action（同上，画板 WithdrawReverifyOauth） | 用这个账号已绑定的{provider_name}重新授权｜授权回来的{provider_name}必须是这个账号原来绑定的那一个；授权只用于核实身份，不会改变你的登录方式｜去{provider_name}授权 | data.method=oauth；{provider_name} 取 微信 / Apple / 华为账号（画板示例为微信）；不是 BR-ID-08 的第三方二次验证 |
| 核实身份·人工核实 reverify.manual.title / .desc / .action（同上，画板 WithdrawReverifyManual） | 这次需要人工核实身份｜请联系客服，客服核实是你本人后会帮你处理；核实前不能在这台设备上继续这项操作｜联系客服 | data.method=manual；按钮打开客服（cs.open，未安装微信时按 cs.wechat_unavailable） |
| 找回记录·状态与说明 claim.records.status.pending / .auto_tracked / .approved / .rejected、claim.records.desc.pending / .auto_tracked、claim.records.footer（第 2 批，画板 FindOrderRecords-v2） | 审核中｜已自动跟单｜已找回｜未通过；客服正在核对，结果会通过消息通知你｜这笔订单已同步到你的订单列表，无需再找回；只显示你本人提交的找回申请 | 状态与找回子项的对应按 BR-ATTR-30、BR-ATTR-16（「已自动跟单」= 子项被同步自动归属给本人而结束）；「已找回」「未通过」两种的说明句用 CLAIM_RESULT 原文（BR-TEXT-09），未通过的 {reason} 取下一行；底注固定显示在列表末尾；空态仍为 claim.records.empty |
| 找回驳回原因·用户侧 claim_reject_reason.&lt;CODE>.title（第 2 批，画板 FindOrderRecords-v2；第 3 批 MessagesCatalog ⑥） | NO_EVIDENCE：没有找到这笔订单经凑狸下单的记录；NOT_IN_POOL：该订单已由平台记录归属，找回已关闭；EXPIRED_CLICK、NOT_TRACKED、OTHER_TLJ、FRAUD、OTHER、ORDER_INVALID：画板未起草，待补 | 渲染进 CLAIM_RESULT 的 {reason} 与找回记录「未通过」一行；编码表见 BR-TEXT-25 取值表（那里是后台显示名，与本行用户侧文字分开维护）；不透露认领方；两句是设计起草的占位措辞，运营可改 |
| 订单页·找回入口 order_list.claim_entry（第 2 批，画板 OrdersClaimPinned） | 未跟单？去找回 | 订单页常驻入口（平时在右上角），置顶显示的条件只按 BR-ATTR-17（服务端判定后下发）；2026-12-18 起文字改为「订单帮助」，点开进 `Help`，`claims.enabled` 关掉时也不置灰（00 D14，见本条「找回停用后的文案」；原写「找回关闭时置灰（error.30206，BR-ATTR-17 ⓪）」）；本表「待跟单卡」行的入口用同一键 |
| 余额流水·第二行与空态 ledger.line.order_tail / .payout_failed / .withdraw_rejected / .referral、ledger.empty / ledger.empty.hint（第 2 批，画板 Ledger、LedgerEmpty；`.referral` 2026-12-06 补） | 订单尾号 {tail}｜打款未成功｜提现未通过｜邀请好友订单；还没有余额变动｜返利结算入账、提现等变动会显示在这里 | 第二行写作「{说明} · {日期}」，日期按 BR-TEXT-11 列表写法；{tail} 为订单号末 4 位（画板写法；接口字段待契约线补，见 app-ledger 规格第 7 节）；WITHDRAW_RETURN 按退回原因用 .payout_failed 或 .withdraw_rejected；邀请类第二行与可否点击只按 BR-TEXT-19（「邀请好友订单」，2026-12-06 起取键 `ledger.line.referral`，App 界面二次改进稿，键名是代理补全的默认），分享单用脱敏单号（BR-TEXT-02）；`ledger.empty.hint` 下面给【去首页逛逛】（`favorites.go_home`，2026-12-06 起） |
| 余额流水·负余额核销说明 ledger_type.BAD_DEBT_WRITEOFF.hint（第 2 批，画板 LedgerStates ④） | 余额为负的部分已由平台核销 | BR-TEXT-19 表 BAD_DEBT_WRITEOFF 行「显示 hint」用这一句；设计起草的占位措辞，运营可改，含义不得改 |
| AI 助手·需登录 / 需绑手机卡片标题 agent.card.auth_required.title_login / .title_bind_phone（第 2 批，画板 AgentOrderNeedLogin、AgentOrderNeedPhone） | 登录后查订单｜绑定手机号后查订单 | auth_required 卡的标题（04 §8.3 只有 reason）；卡上的文本仍按 BR-TEXT-22 agent.need_login / agent.need_phone，按钮文字同登录、绑定手机号入口；问收益时的卡片标题画板未单独起草 |
| AI 助手·找回草稿卡 agent.card.claim_draft.title / .open_times / .paid_date / .submit（第 2 批，画板 AgentOrderNotFound；`.submit` 为 2026-11-12 补登，卡片 `submit_action.text_key` 取它，包内默认此前缺失） | 找回这笔订单｜你最近在凑狸打开{platform_name}的时间：{times}｜付款日期｜提交找回 | {times} 是本人最近打开该平台的时间，按 BR-TEXT-11 列表写法、用「、」连接；付款日期由用户自己选（AI 不猜、不预填），提示与核对句沿用 claim.guide.paid_date / .caution；卡片字段带 paid_date 待 04 §8.3 同步；提交后的承接同找回页（表 A 30201～30206） |
| AI 助手·客服卡 agent.card.handoff.title / .desc（第 2 批，画板 AgentOrderEmpty） | 联系客服｜打开企业微信客服 | handoff 卡；说明句与 规划/03 §7.4 的写法一致；点击打开客服（cs.open），未安装微信时按 cs.wechat_unavailable |
| AI 助手·对话页骨架 agent.new_chat / agent.examples_title / agent.chip.orders / agent.input_placeholder / agent.stop（2026-11-12 补登，编排裁定 D10-1315，`docs/changes/20261112-裁定回写第八批.md`；措辞取自 App 内高保真第 1 批定稿画板 Agent-v2、AgentStreaming-v2；键名是代理补全的默认：沿用安卓、鸿蒙本地草稿表 `agent.draft.*` 里的后缀，去掉 `.draft` 一段。本行起至「AI 助手·举报半屏的校验与操作失败」各行同为这一批补登，出处各行另注） | 新对话｜你可以这样问我｜查订单｜说说想买什么，或粘贴商品链接｜停止 | 顶部【新对话】、空态示例分组名、输入框上方的「查订单」胶囊、输入框占位、发送中的【停止】（规划/03 §7.5）；粘贴胶囊仍取 clipboard.paste_hint.agent |
| AI 助手·生成中与断线 agent.streaming_hint / agent.disconnected / agent.disconnected_hint（同上，画板 AgentStreaming-v2、AgentDisconnected-v2） | 还在生成，其他商品查到后会继续显示｜连接中断｜已生成的内容保留在上面，点「重试」继续查询 | 断线的判定与【重试】的做法见 规划/03 §7.2，【重试】文字取 state.retry；本行取代原「Agent SSE 断线」行（原行只有「连接中断」一句，没有键名） |
| AI 助手·次数用完 agent.quota.guest_hint / .phone_hint / .input_disabled（同上，画板 AgentQuotaGuest-v2、AgentQuotaPhone-v2） | 登录并绑定手机号后，每天可以多问几次。｜绑定手机号后，每天可以多问几次。｜今日次数已用完，明天恢复 | 收到 30502 时显示：前两句是游客、已登录未绑手机号两种身份下的引导句，第三句显示在停用的输入框里；正文仍取表 A error.30502，已绑手机号的用户没有引导句、只显示 error.30502；额度数值只在 BR-AI-15，本行不写数字 |
| AI 助手·去搜索 agent.search / agent.search_q / agent.search_hint（同上，画板 AgentQuotaGuest-v2、AgentQuotaPhone-v2、AgentUnavailable-v2） | 去搜索｜去搜索「{q}」｜会带上你这次输入的关键词，到搜索页继续找。 | 30502 时的【去搜索】用 agent.search；50302 时（Agent 流 error 帧的 fallback 为 search_page）：有可用关键词时按钮用 agent.search_q，并在按钮上面显示说明句 agent.search_hint，{q} 是带去搜索页的关键词（来源见表 A 50302 行）；没有可用关键词时按钮改用 agent.search、不显示说明句，仍然可以点去搜索页，不按 BR-TEXT-12 的缺变量规则把按钮隐藏 |
| AI 助手·登录与绑手机按钮 agent.login / agent.bind_phone（同上，画板 AgentQuotaGuest-v2、AgentQuotaPhone-v2，第 2 批画板 AgentOrderNeedLogin、AgentOrderNeedPhone） | 登录｜绑定手机号 | 次数用完时的引导按钮，以及 auth_required 卡（login、bind_phone 两种）的按钮，即上面 agent.card.auth_required 一行所说的按钮文字；点击进 `Login` / `BindPhone` |
| AI 助手·举报 agent.report.title / .subtitle / .supplement / .submit / .reported / .toast（同上，画板 AgentReport-v2、AgentReported-v2） | 举报这条回复｜选择原因后提交，我们会核实处理｜补充说明（选填）｜提交举报｜已举报｜举报已提交，我们会核实处理 | 举报半屏的标题、副标题、补充说明输入框的标签与提交按钮，提交后该条回复上的状态字与轻提示（BR-ID-15 ④）；原因选项见下面「AI 助手·举报原因的预设选项」一行，入口文字 agent.report.entry 见「AI 助手·规划已有叫法的界面字」一行 |
| AI 助手·收益卡更新时间 agent.earnings.updated_at（同上，第 2 批画板 AgentEarningsCard） | 更新于 {time} | 收益卡上 `as_of` 的显示，{time} 只显示时刻「HH:mm」（规划/03 §7.4「更新于 hh:mm」，画板示例「更新于 10:03」）；时区与 24 小时制按 BR-TEXT-11，不加「今天」「昨天」与日期；键在 `agent.earnings.` 前缀下，按 BR-TEXT-12 细则归资金术语；收益卡其余键见 BR-TEXT-22 |
| AI 助手·找回草稿卡订单号标签 agent.card.claim_draft.order_no（同上，第 2 批画板 AgentOrderNotFound；并到已有的 agent.card.claim_draft 前缀下） | 订单号 | 找回草稿卡上订单号一行的标签，后接卡上回显的订单号；同卡其余键见上面「AI 助手·找回草稿卡」一行 |
| AI 助手·规划已有叫法的界面字 agent.back_to_bottom / agent.context.product / agent.context.order / agent.refresh_batch / agent.coupon_gone / agent.rule.view / agent.report.entry（同上；字面取自规划原文：规划/03 §7.5、§7.4，BR-PRICE-14 正文，BR-ID-15 ④） | 回到底部｜关于这个商品｜关于这笔订单｜换一批｜这个券已领完｜查看完整规则｜举报 | 依次是：上滑后的回到底部入口；带 `context` 打开时输入框上方的情境提示（商品、订单两种，规划/03 §7.5「情境入口」）；点购买时下架（30141，京东 30121 同）与券失效时 Agent 场景追加的【换一批】（2026-12-09 起下架时不改历史卡，跟在对话末尾追加的提示后，原写「下架卡」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；券失效（availability=coupon_gone）时 Agent 场景追加的提示句，只用于这一种情形，淘宝「本次打开方式领不到券」不用这一句（见本表该行），出现条件只按 BR-PRICE-14；rule_ref 卡的按钮；长按回复后的举报入口 |
| AI 助手·举报原因的预设选项 agent.report.reason.misleading / .illegal / .vulgar / .infringe / .other（同上，画板 AgentReport-v2；按 规划/11 §7.1 先问 Jev、事后报告，负责人可推翻，`jev-1.14.0`：登记为界面上的预设选项 0.85，必须先等法务逐句确认 0.19） | 内容不实或有误导｜含违法违规内容｜含低俗、冒犯内容｜侵犯他人权益｜其他问题 | 举报半屏上的原因选项，用户选一个，可再填补充说明；只是界面上的预设选项：契约的 reason 仍是自由文本、不加枚举，08 不另定举报原因的取值；所选项与补充说明拼成 reason 时用的标点不进字典，由三端在代码里按格式化写法处理；举报的受理与处理时限只按 BR-ID-15 ④ |
| AI 助手·输入与发送 agent.send / agent.too_long（同上；规划与定稿画板都没有原句，照安卓、鸿蒙客户端现文登记，代理补全的默认，随 规划/05 B3-13 交负责人过目，不卡上线；按 规划/11 §7.1 先问 Jev、事后报告，`jev-1.14.0` 逐句判是否涉及金额、承诺、授权或权利状态，本行起 5 行共 17 句各为 0.03–0.23） | 发送｜最多输入 500 字 | 输入框的发送按钮；输入超过上限时的轻提示，消息不发出：500 是输入长度上限，数值以 BR-AI-23 ⑤ 为准，那一条改了本句同改，不得单独改成别的数 |
| AI 助手·停止与回复状态 agent.stopping / agent.stopped / agent.cancelled / agent.limited / agent.incomplete（同上；客户端代拟句，代理补全的默认） | 正在停止｜已停止｜已停止生成｜回复内容过长，后面的内容不再显示｜这条回复不完整，正在重新获取 | 依次是：点【停止】后、这条回复结束前的状态字；历史里一条已停止且没有文字的回复显示的字；用户停止的那条回复末尾的状态字；回复到了输出上限、后面不再显示时的状态字（规划/03 §7.2「累计上限」）；流缺号、等历史接口拉回完整回复期间的状态字（规划/03 §7.2「缺号」）。生成中的提示取上面「AI 助手·生成中与断线」一行的 agent.streaming_hint，不另设「回复中」一类的键。只说明界面状态，判定与做法只按 规划/03 §7.2 |
| AI 助手·历史消息与刷新 agent.history.earlier / .none / .failed、agent.refresh（同上；客户端代拟句，代理补全的默认） | 加载更早的消息｜没有更早的消息｜加载失败，点此重试｜刷新 | 前三句是消息列表顶部加载更早消息的入口、已经到头、加载更早的消息失败（点这一行重试）；对话记录整页没有加载出来时不另设键，按本表通用状态取 state.load_failed.title、说明句与 state.retry；【刷新】是重复发送得到 30506、要稍后再拉会话历史时的入口，不重发消息（规划/03 §7.2 `meta.duplicate` 一条），其余的重试入口仍取 state.retry |
| AI 助手·卡片标签与未开放说明 agent.order.title / agent.unavailable_hint（同上；客户端代拟句，代理补全的默认） | 订单｜可以先用搜索找货。 | order_status 卡进订单详情这个点击动作的名称（规划/03 §7.4「查看订单详情」）：整卡可点的做法里只作读屏的点击名称、卡面上不显示，卡内另设按钮的做法里作按钮上的字；安卓、鸿蒙现在的做法不同，用哪一种、这个键要不要改挂到读屏键下，随 规划/05 DSX-30 定读屏写法时一并定；进到对话页得知 AI 助手未开放（30501）时标题下的说明句，标题取表 A error.30501 |
| AI 助手·举报半屏的校验与操作失败 agent.report.too_long / .reason_error / .close、agent.action_failed（同上；客户端代拟句，代理补全的默认） | 补充说明太长了，请删减后再提交｜请重新选择举报原因｜关闭｜操作没有成功，请稍后再试 | 举报半屏里补充说明超长时的提示；举报接口返回 20001 且 data.fields 含 reason 时显示在原因选项旁的提示；半屏的关闭按钮；点赞、点踩、举报得到 30504 时的轻提示——这两个接口的 30504 表示消息不存在或它所在的会话不是本人的（两者不区分，BR-AI-20），表 A error.30504 的「对话已结束」一句不贴合，所以只在这一种情形用这一句代替它：点赞、点踩恢复点击前的状态，举报关闭半屏，都不清会话、不新建会话；其余失败不用这一句，照本条正文与表 A 各码的行处理（取 error.&lt;code>，5xxxx 附 trace_id 后 6 位）；补充说明的长度上限随契约举报接口对 reason 的长度限制，本句不写数字 |
| AI 助手·第 4 批对话页 agent.hero_title / agent.chip.help / agent.chip.balance / agent.chip.balance_send（2026-12-18 补登，00 §8 第 ① 类文案键登记；前三个键的措辞取第 4 批 App 界面设计基线 B4-20261213-01 的 AI 助手画板，`agent.chip.balance_send` 取 BR-AI-01 细则「判定顺序」已有的例句（画板上示意的问句是「我的余额和预估收益」，没有采用）；键名是代理补全的默认：沿用安卓本地草稿表 `agent.draft.*` 里的后缀，去掉 `.draft` 一段） | 今天想买什么？｜订单帮助｜查余额｜我余额还有多少 | 空态欢迎横幅的标题（副标题取 BR-TEXT-22 `agent.welcome`，不另建键）；输入框上方的「订单帮助」「查余额」两个胶囊，排在粘贴胶囊与「查订单」之后（规划/03 §7.5）；`agent.chip.balance_send` 是点「查余额」后作为用户消息发出的正文，不显示在胶囊上；两个胶囊点了做什么、何时置灰只按 BR-AI-15 细则；`agent.chip.balance`、`agent.chip.balance_send` 按 BR-TEXT-12 细则归资金术语 |
| 申诉提交页 appeal.form.target / .type / .type.account / .type.order / .current_status / .note_title / .submit（第 2 批画板 AppealOrder；第 3 批画板 Appeal、AppealFrozen） | 申诉对象｜类型｜账户｜订单｜当前状态｜申诉说明｜提交申诉 | `Appeal` 提交页的标签与按钮；订单类另显示订单号与原因（order_reason.&lt;CODE>.title），账户类显示原因类别（risk_reason.&lt;category>）；一条处理中的唯一性与可申诉类型只按 BR-ID-36 |
| 申诉提交页说明句 appeal.form.desc.order / .banned / .frozen（同上） | 我们会尽快处理，结果会通过站内信通知你，也可以在这笔订单的详情里查看。处理期间这笔订单显示「申诉中」，不影响你的其他订单和提现。同一笔订单同一时间只能有一条处理中的申诉｜我们会尽快处理。处理期间账号限制保持不变；限制期间不能使用消息中心，处理进度和结果在「账号状态」页查看。同一时间只能有一条处理中的申诉｜我们会尽快处理，结果会通过站内信通知你，也可以在申诉进度页查看。处理期间提现仍暂停。同一时间只能有一条处理中的申诉 | 依次用于订单申诉、封禁与冻结的账户申诉；不写处理时限（BR-TEXT-23 细则） |
| 申诉进度页 appeal.progress.title / .processing / .step.submitted / .step.processing / .step.result / .content_title / .no_repeat（第 2 批画板 AppealProgressOrder-v2；第 3 批画板 AppealProgress-v2、AppealProgressFrozen-v2） | 申诉进度｜申诉处理中｜已提交｜处理中｜处理结果｜申诉内容｜处理中的申诉不能重复提交，有疑问可以 | .no_repeat 后接【联系客服】；再次提交只返回原申诉单（BR-ID-36）；不显示处理时限（BR-TEXT-23 细则） |
| 申诉进度页·按对象的说明 appeal.progress.desc.order / .banned / .frozen、appeal.progress.scope.order / .banned / .frozen、appeal.progress.result_pending.order / .banned / .frozen（同上） | 说明：我们会尽快处理，结果会通过站内信通知你，也会在本页和订单详情显示｜我们会尽快处理，结论出来后会在本页和「账号状态」页显示｜我们会尽快处理，结果会通过站内信通知你，也会在本页显示；处理中一行：只影响这一笔订单，其他订单和提现照常｜处理期间账号限制保持不变｜处理期间提现仍暂停；处理结果一行：站内信通知，也会在本页显示｜结论出来后在本页显示｜站内信通知，也会在本页显示 | 三组依次对应订单、封禁、冻结；封禁期间不能使用消息中心，所以封禁组不提站内信（BR-ID-31） |
| 申诉结果页 appeal.result.handled / .upheld / .conclusion / .passed / .handled_at、appeal.result.lifted.title / .hint / .start / .view_messages、appeal.result.lifted_frozen.title / .hint / .go_wallet（第 3 批，画板 AppealResultLifted-v2、AppealResultLiftedFrozen-v2、AppealResultUpheld-v2） | 已处理｜维持原处理结果｜申诉结论｜已通过｜处理时间；账号限制已解除｜限制期间的通知已放进消息中心，现在可以查看。｜开始使用｜查看消息；提现已恢复｜结果也已通过站内信通知你。｜去钱包 | 正文用 BR-TEXT-23 APPEAL_RESULT 对应原文；解封页「想拿淘宝返利，购买前需要重新完成淘宝授权。」与 RISK_STATE_CHANGED unbanned 的 {need_reauth} 同一判定（BR-TEXT-23）；【开始使用】去首页、【查看消息】去消息中心 |
| 申诉结果页·接下来可以 appeal.result.next.title / .resubmit / .ask_cs / .leave / .leave_beta / .frozen_others（第 3 批，画板 AppealResultUpheld-v2、AppealResultUpheldFrozen-v2） | 接下来可以｜可以再次提交申诉；同一时间只能有一条处理中的申诉。｜对结论有疑问，可以联系客服。｜不再使用，可以注销账号；也可以退出登录。｜不再使用，可以退出登录。｜浏览、购物等其他功能照常使用；到期后提现会自动恢复，恢复时会发站内信通知你。 | 维持后的结果页；.leave 只在公开版用，内测包不显示注销入口时用 .leave_beta（BR-ID-27 细则；.leave_beta 是按画板说明「去掉注销账号」的写法）；.frozen_others 只用于冻结且有到期时间（冻结不定期的写法画板未单独出稿）；同一处罚第 3 次被维持后不显示 .resubmit 与【再次申诉】（BR-ID-36 细则「维持后再申诉」） |
| 申诉按钮 appeal.submit_entry / appeal.view_progress / appeal.resubmit（第 3 批，画板 RiskNotice*、AppealResultUpheld-v2、HelpArticleAppealPending） | 提交申诉｜查看申诉进度｜再次申诉 | 账号状态页、申诉结果页与申诉文章里的按钮；能否再申诉只按 BR-ID-36 |
| 账号状态页·封禁 risk_notice.title / .banned.desc / .banned.desc_beta / .reason_label / .period_label / .period_none / .withdrawal_label / .banned.appeal_hint（第 3 批，画板 RiskNoticeBanned-v2）/ .data_copy_entry（2026-10-23 couli #178 r2，编排裁定 D10-185，代理起草、画板待补） | 账号状态｜限制期间只能查看本页、提交申诉、联系客服、注销账号或退出登录；有个人信息副本时也可以在本页下载。｜限制期间只能查看本页、提交申诉、联系客服或退出登录；有个人信息副本时也可以在本页下载。｜原因｜限制期限｜不设期限，直到解除｜进行中的提现｜如对处理结果有疑问，可以提交申诉。限制期间不能使用消息中心，申诉的处理进度和结果、进行中提现的处理进度都在本页查看。｜下载个人信息副本 | .data_copy_entry 只在本人有可下载的副本时显示，点按打开 `DataCopy`（BR-ID-40 细则「在 App 内下载」），两句 .banned.desc 的后半句为同日代理补写；页内大标题用 error.10006「账号已被限制使用」，原因取 risk_reason.&lt;category>（BR-TEXT-23）；.banned.desc_beta 用于内测包（不显示注销入口，BR-ID-27 细则；按画板说明去掉「注销账号」的写法）；进行中的提现只显示还没到终态的单（BR-ID-31 细则）；申诉处理中、不能再提交申诉时（30418），两句 .banned.desc 去掉「提交申诉、」，.banned.appeal_hint 去掉第一句 |
| 账号状态页·封禁的申诉状态 risk_notice.appeal_label / .appeal_last_label / .appeal_processing / .banned.appealing / .banned.upheld / .banned.upheld_final（第 3 批，画板 RiskNoticeBannedAppealing-v2、RiskNoticeBannedUpheld-v2、RiskNoticeStates ②） | 申诉｜最近一次申诉｜处理中｜申诉处理中，处理期间账号限制保持不变，不能重复提交。结论出来后会在本页显示，也可以在申诉进度页查看。｜申诉已处理，维持原处理结果。可以再次提交申诉。｜申诉已处理，维持原处理结果。 | .banned.upheld_final 用于同一处罚第 3 次被维持后（不再显示【提交申诉】，BR-ID-36 细则「维持后再申诉」）；维持结果的标签用 appeal.result.upheld；不显示处理时限（BR-TEXT-23 细则） |
| 账号状态页·冻结 risk_notice.frozen.title / .frozen.desc / .frozen.until_label / .frozen.hint / .frozen.hint_no_until / .frozen.appealing（第 3 批，画板 RiskNoticeFrozen、RiskNoticeFrozenAppealing、RiskNoticeStates ①） | 提现已暂停｜暂停只影响提现，浏览、购物等其他功能照常使用。｜预计恢复｜到期后会自动恢复，恢复时会发站内信通知你。如有疑问，可以提交申诉。｜恢复时会发站内信通知你。如有疑问，可以提交申诉。｜申诉处理中，处理期间提现仍暂停，不能重复提交。结果会通过站内信通知你，也可以在申诉进度页查看。 | 冻结有到期时间时显示「预计恢复」一行与 .frozen.hint，没有到期时间时不显示该行、改用 .frozen.hint_no_until；申诉处理中、不能再提交申诉时（30418）两句都去掉「如有疑问，可以提交申诉。」；{frozen_until} 按 BR-TEXT-11；不向用户显示内部告警时限（BR-TEXT-23 细则） |
| 我的·游客卡 me.guest.title / .desc / .login（第 3 批，画板 MeGuest） | 还没有登录｜登录后可以查看返利、提现和邀请好友｜登录 / 注册 | 未登录时代替身份卡；按钮进 `Login`（BR-ID-02 细则） |
| 我的·身份卡 me.invite_code.label / me.inviter.label / me.inviter.bound / me.inviter.unbound（第 3 批，画板 Me、MeInviteBackfill-v2） | 我的邀请码｜邀请人：｜已绑定｜未绑定 | 不显示邀请人的昵称、邀请码与等级（BR-INV-18）；未满 18 周岁不显示本人邀请码（BR-INV-19）；复制成功仍用 invite.copy_code.done |
| 我的·宫格分组与格名 me.group.orders_wallet / .promo / .more、me.grid.orders / .withdraw_records / .ledger / .find_order / .invite / .favorites / .help / .cs / .settings、me.balance.wallet_entry（第 3 批，画板 Me、MeEarningsEntry；2026-12-06 App 界面二次改进稿 D-21 改，负责人 2026-12-04 确认，`.withdraw_records` 与 `me.balance.wallet_entry` 的键名是代理补全的默认） | 订单与钱包｜推广与邀请｜更多服务；我的订单｜提现记录｜余额流水｜找回订单｜邀请好友｜收藏夹｜帮助中心｜联系客服｜设置；钱包 | 「订单与钱包」三格依次为我的订单、提现记录、余额流水（2026-12-18 起去掉第四格「找回订单」，00 D14；2026-12-06 前第 2 格是 `me.grid.wallet`「钱包」）；「钱包」改作余额卡右上角的入口字 `me.balance.wallet_entry`，右边的箭头是图标、不进文案；`me.grid.wallet` 保留不用，键名不复用；`.withdraw_records` 进提现记录，`me.balance.wallet_entry` 进钱包，两键归资金术语（BR-TEXT-12 细则）；「分享赚」「收益看板」「授权管理」三格用 share_hub.title、earnings.title、auth_manage.title；各格显隐（公开版、未成年、游客）只按 01 §4.2 `Me` 行与 BR-INV-19、BR-ID-02 细则 |
| H5 页面标题 find_order.title / ledger.title / messages.title / invite.title / rules.title / help.title / notice.title / agreement.title（2026-11-06，编排 D10-745，CT-26w；代理补全的默认：取 contracts/routes.json 的页面名，help 去掉括号注释、agreement 取已登记的 settings.agreements） | 订单找回｜余额流水｜消息中心｜邀请好友｜返利规则｜帮助中心｜公告｜用户协议与隐私政策 | H5 外壳按路由设原生标题用（F1-01x，与 earnings.title 同为页面标题）；`ledger.title` 2026-12-06 前为「收益明细与余额流水」，负责人 2026-12-04 定页头就是「余额流水」、和入口名统一（App 界面二次改进稿 X-18）；和「我的」宫格格名是两个键：me.grid.find_order「找回订单」、me.grid.ledger「余额流水」是入口文字，本组是进页后的页面标题，两者并存（`ledger.title` 与 `me.grid.ledger` 现在同字，仍分开设键）；ledger.title 属资金术语前缀 ledger.（BR-TEXT-12），rules.title 含「返利」按 BR-TEXT-13 例外 |
| 我的·补填提示条 me.backfill.hint / .go（第 3 批，画板 MeInviteBackfill-v2） | 有邀请码？可以补填｜去填写 | 只在 `GET /v1/me` 表示仍可补填时显示（BR-INV-07），不显示截止时刻；【去填写】进填写邀请码页 |
| 邀请页·按钮与标签 invite.share.copy_code / .copy_link / .save_poster / .invited_count / .invited_unit / .promo_label / .promo_where / .rules_title / .rules_full / .reward_title / .reward_rules（第 3 批，画板 InviteShare-v2、InviteShareReward） | 复制邀请码｜复制邀请链接｜保存海报｜已邀请好友｜{n} 人｜好友带来的推广收益｜在余额流水里查看｜邀请规则｜完整规则｜邀请奖励活动｜活动规则 | `InviteShare`；人数取 direct_count（BR-INV-16），不可点；【完整规则】【活动规则】打开对应帮助文章；奖励活动卡只在活动有效时显示（BR-INV-18 细则、BR-INV-24 ⑨），奖励句仍是 invite.reward.tip_inviter；复制成功提示用 invite.copy_code.done / invite.copy_link.done |
| 邀请页·规则摘要 invite.share.rule.1～.4 / invite.share.rule.no_reward（第 3 批，画板 InviteShare-v2） | .1～.4：正文待提供（06 Q-F4，负责人提供、法务确认；画板 InviteShare-v2 的四条是设计占位，不入字典）；.no_reward：现阶段邀请好友不发放红包或现金奖励。 | .no_reward 的出现条件与原文按 BR-INV-18 细则「邀请页规则摘要明说不发奖励」（活动无效时显示、有效时不显示）；摘要里的天数等数值由配置渲染（BR-TEXT-13） |
| 邀请页·活动规则摘要 invite.share.reward_rule.1～.5（第 3 批，画板 InviteShareReward、HelpArticleInviteReward） | 正文待提供（06 Q-F4：运营起草、法务确认；画板五条是设计占位，不入字典） | 至少写明 BR-INV-18 细则要求的五项；天数取 growth.invite_reward.eligibility_days、金额取 invite.reward_amount_fen，由配置渲染（BR-TEXT-13），不写成按人数阶梯或团队奖励（BR-INV-20） |
| 邀请页·暂不可邀请 invite.share.unavailable / .unavailable_hint（第 3 批，画板 InviteShareUnavailable-v2） | 暂不可邀请｜如有疑问可以联系客服 | can_invite=false（未成年 30413 与封禁 10006 以外）时代替邀请码区，旁边给【联系客服】；不展示原因（BR-INV-18 细则） |
| 邀请页·发给好友的文案 invite.share.message.title / .body / .body_with_code（2026-12-29，`docs/changes/20261229-运营后台补齐提前.md`；键名为代理补全的默认，待契约线入字典） | 邀请你一起用凑狸｜购物前先查返利，打开邀请链接了解如何加入。｜和我一起用凑狸，购物前先查优惠和返利。我的邀请码是 {invite_code}。 | 初始值沿用邀请页包内的措辞，对真实用户使用前由负责人确认；变量、改法与兜底见 BR-INV-18 细则「发给好友的文案」 |
| 邀请海报文字 invite.poster.from / .headline / .slogan / .code_label / .scan_hint / .bind_note（第 3 批，画板 PosterInvite-v2） | 来自「{nickname}」的邀请｜好友邀请你注册凑狸｜购物前查一查优惠券和返利｜邀请码｜扫码注册，或在凑狸 App 里填写邀请码｜用邀请链接注册，或在凑狸 App 里填写邀请码，可与邀请人绑定；绑定后不能自行更改。 | 服务端按固定模板出图，端上只展示与保存；.headline 在海报上分两行排（「好友邀请你」「注册凑狸」）；海报不带收益金额与奖励（BR-INV-20、BR-TEXT-13），不随奖励活动变化 |
| 填写邀请码页·输入框与粘贴 invite.backfill.placeholder / invite.paste_not_found（第 3 批，画板 InviteBackfillErrorStates ⑧；占位句见登录 v2 画板 LoginInviteFill） | 6 位邀请码｜未识别到邀请码 | .placeholder 是输入框占位；.paste_not_found 是点【粘贴】没识别到 6 位邀请码时的轻提示，不清空已有输入（BR-INV-04 正文同句，规则仍在 BR-INV-04） |
| 收藏夹 favorites.manage / .done / .delete / .select_all / .delete_n、favorite.invalid_desc、favorites.empty_hint / favorites.go_home（第 3 批，画板 Favorites-v2、FavoritesManage-v2、FavoritesEmpty-v2） | 管理｜完成｜删除｜全选｜删除（{n}）｜商品已失效，不能购买｜在商品详情点「收藏」，商品会保存在这里｜去首页逛逛 | 管理态点【删除（{n}）】先出系统确认框、确认后再删（负责人 2026-12-04 确认，`docs/changes/20261206-App界面二次改进稿回写.md`；确认框标题 2026-12-08 补键 `favorites.delete_confirm.title`，见本表末尾「收藏夹·删除确认」一行，原写「确认框文案待补键」），删除后提示 favorite.removed；`favorites.go_home` 2026-12-06 起（App 界面二次改进稿）同字同去处另用于：收益看板新用户（`earnings.empty_hint` 下面，D-17）、钱包新用户、余额流水空态、提现「还差哪一步」里 30303.self_purchase_required 的下一步，各处只登记这一个键；`favorite.invalid_desc`「商品已失效，不能购买」2026-12-09 起保留不用、键名不复用：查不到的收藏不出卡、计入 `favorites.unavailable.notice`（规划/01 F-PROD-12，负责人 2026-12-09 定 D-32；原写「失效商品置灰、只能删除」）；空态标题仍为 favorites.empty |
| 消息中心 messages.read_all / messages.unread / messages.load_more / messages.empty / messages.empty_hint（第 3 批，画板 Messages-v2、MessagesEmpty） | 全部已读｜未读｜上拉加载更多｜暂时没有消息｜跟单、返利结算和提现的通知会出现在这里 | 「全部已读」与记已读都用 `POST /v1/messages/read`（04 §6.4，形状见契约）；冷静期内是否显示「全部已读」按 BR-ID-27 细则 |
| 消息标题 inbox.title.&lt;code>[.&lt;变体>]（第 3 批，画板 Messages-v2、MessagesCatalog、MessagesDeletion-v2 等） | ORDER_TRACKED：自购「跟单成功」、分享「分享订单」、邀请「邀请订单」；ORDER_INVALID：自购「订单失效」、分享「分享订单失效」、邀请「邀请订单失效」；CREDITED：仅自购「返利结算」、仅推广「推广收益结算」、两者都有「收益结算」；CLAWBACK：自购「返利扣回」、分享与邀请「推广收益扣回」；SETTLE_ADJUSTED（2026-11-07 D10-773，契约 CT-26za）：自购「返利已调整」、分享「推广收益已调整」、邀请「推广收益已调整」（2026-11-07 D10-803 由「邀请奖励已调整」改，按 BR-TEXT-01；契约 CT-26zb）；WD_SUCCESS「提现到账」；WD_REJECTED「提现未通过」；WD_FAILED「提现打款未成功」；WD_OVERDUE「提现审核中」；CLAIM_RESULT「找回结果」；RISK_STATE_CHANGED「账号状态」；BALANCE_ADJUSTED「余额调整」；BALANCE_CORRECTED「余额更正」（2026-11-18 D10-2092，契约 CT-24zzu）；APPEAL_RESULT「申诉结果」；DELETION_PROGRESS「注销进度」 | 站内信的标题（04 inbox_messages.title），变体与 BR-TEXT-09、BR-TEXT-23 模板的变体一一对应（邀请类直推、间推同一标题）；正文仍只按模板；标题不带金额与商品 |
| 公告列表到底 notice.no_more（第 3 批，画板 Notice-v2） | 没有更多公告了 | 公告列表加载完时的末行 |
| 通知设置 notify_settings.service_push / .service_push.desc（第 3 批，画板 NotifySettings、NotifySettingsOn） | 服务类推送｜跟单成功、返利结算、提现结果等消息。关闭后不再推送，消息中心里照常可以看到 | 开关关闭即时生效、不弹确认；站内信照常写入（规划/01 F-MSG-03、F-MSG-04）；iOS 从未申请时的提示句见表 D perm.push.not_asked_hint |
| 设置·分组与行名 settings.group.account / .privacy / .general、settings.nickname / .phone / .delete_account / .privacy_center / .agreements / .notify / .reshow_jump_tip / .help / .about（第 3 批，画板 Settings-v2、SettingsGuest-v2、SettingsBasic） | 账号与安全｜隐私｜通用；昵称｜手机号｜注销账号｜隐私中心｜用户协议与隐私政策｜通知设置｜重新显示下单须知｜帮助中心｜关于凑狸 | 「授权管理」行用 auth_manage.title；剪贴板、清除缓存、退出登录行用已有 settings.\* 键；各行显隐（游客、基本模式、内测包不显示注销）只按 BR-ID-02 细则、BR-ID-27 细则 |
| 设置·提示与游客 settings.reshow_jump_tip.done / settings.phone.unbound / settings.guest_hint / settings.guest_login / settings.agreements.sheet_title（第 3 批，画板 Settings-v2、SettingsGuest-v2、SettingsAgreementSheet-v2） | 已重新显示下单须知｜未绑定｜登录后可以管理账号、授权和通知｜去登录｜用户协议与隐私政策 | .reshow_jump_tip.done：点「重新显示下单须知」重置各平台下单须知已读记录后的轻提示，不跳页（BR-ATTR-21）；.phone.unbound：账号未绑手机号时手机号行右侧；.sheet_title：协议选择半屏的标题，半屏两行用「用户协议」「隐私政策」 |
| 设置·修改昵称 settings.nickname.saved / settings.nickname.hint（第 3 批，画板 SettingsNicknameSaved-v2、SettingsNickname） | 昵称已修改｜{min_len}–{max_len} 个字，保存前会做内容检查；每月最多修改 {monthly_limit} 次。头像暂不支持修改 | 长度与次数按 BR-TEXT-13 由变量渲染：{min_len} / {max_len} / {monthly_limit} 取 BR-ID-39 的取值（不在本句写死；画板 SettingsNickname 写的是数字，记为设计下次改稿项）；超限与内容不通过仍用 error.30415、error.20001.nickname_sensitive |
| 修改昵称说明·无变量兜底 settings.nickname.hint.plain（2026-10-22，#169 评审 r2 N1；代理补全的默认） | 保存前会做内容检查，每月修改次数有限。头像暂不支持修改 | `/v1/config.nickname` 缺省或取不到时代替 `settings.nickname.hint`（04 §10.1） |
| 撤回注销后的轻提示 deletion.withdrawn_toast（第 3 批，画板 SettingsDeletionWithdrawn-v2） | 已撤回注销申请，账号不会注销 | 冷静期内点【撤回注销】成功后回设置页的轻提示；与站内信 DELETION_PROGRESS cancelled 同句，分开设键（原借用站内信原句） |
| 绑定手机号 bind_phone.bound_toast、bind_phone.merge.title / .target_label / .target（第 3 批，画板 BindPhone-v2、BindPhoneMerge-v2） | 已绑定手机号｜并入原账号｜并入到｜手机号账号 {phone} | 绑定成功的轻提示，之后按 BR-ID-10 恢复原动作；并入弹窗的标题与目标一行，正文仍为表 B 30411.mergeable；{phone} 脱敏 |
| 首次绑定手机号被安全校验拦下 bind_phone.risk_blocked.desc（第 3 批，画板 BindPhone-v2 说明；画板没有起草正文，本句按 2026-10-05 三处 44001 弹窗的统一结构补全，代理补全的默认；Jev 判定涉账号安全与风控（0.89），登记 06「2026-10-21 App 内高保真定稿回写待确认」第 1 项，负责人确认前按本句实现） | 手机号没有绑定，填写的手机号保留在本页，验证码需要重新获取。如有疑问，可以联系客服申诉，客服核实后会帮你登记。 | 绑定手机号提交得到 44001 时弹窗的说明句（phone_change.risk_blocked.desc 的「当前手机号不变」不适用首次绑定）；发码阶段被拦仍用 login.risk_blocked.desc_send；标题与按钮同 `withdraw.risk_blocked.desc`；申诉按 BR-ID-36 细则「被拦截请求申诉」（换手机号类） |
| 更换手机号·步骤与说明 phone_change.step1 / .step2 / .current_label / .intro / .old_unavailable / .new_label / .new_hint / .submit_hint（第 3 批，画板 PhoneChange-v2、PhoneChangeNew-v2） | 验证当前手机号｜验证新手机号｜当前手机号｜先验证当前手机号，再验证新手机号。更换后，用手机号登录时请使用新手机号｜原手机号不能用了？联系客服｜新手机号｜新手机号不能是其他凑狸账号正在使用的号码｜提交后，当前手机号会换成新手机号 | 「原手机号不能用了？联系客服」打开客服，旧号不可用只能由客服人工办理（BR-ID-06）；能换成哪些号码只按 BR-ID-06 |
| 更换手机号·完成与待确认 phone_change.done.title / .done.desc、phone_change.pending.no_repeat / .pending.abandon_note（第 3 批，画板 PhoneChangeDone、PhoneChangePending*-v2） | 手机号已更换｜当前手机号 {phone}。以后用手机号登录时，请使用新手机号｜结果确认前不能再次更换手机号｜如果上一次提交已经处理完，手机号会显示为新手机号；放弃不会把它改回原手机号 | {phone} 为脱敏后的新手机号；待确认卡其余文字仍为 pending_confirm.\*；.abandon_note 显示在放弃二次确认框里 |
| 二次验证弹层的本次内容 step_up.summary.phone_change / step_up.summary.deletion（第 3 批，画板 PhoneChangeStepUp、DeleteAccountStepUp） | 更换手机号 · 新手机号 {phone}｜申请注销账号 | 二次验证弹层标题（error.10003）下一行；{phone} 脱敏；提现 2026-11-14 起不再二次验证（BR-ID-08），提现的同类摘要（原画板另有写法、未登记）不再登记 |
| 二次验证·短信发往的号码 step_up.sms.sent_to（2026-11-14，编排裁定 D10-1679；代理补全的默认） | 验证码将发送至 {masked_phone} | 已绑手机的账号在二次验证弹层（收款账号变更、更换手机号、申请注销）里显示，说明验证码发往哪个号码；{masked_phone} 取 `GET /v1/me` 的 masked_phone，脱敏格式按 BR-ID-33 细则（前 3 后 4，如 138****5678），客户端不自行拼号码；masked_phone 为 null（未绑手机，或服务端读不出号码）时不显示本句，未绑手机按 BR-ID-08 走 step_up.oauth.* 或 step_up.no_available_method |
| 二次验证·第三方重新授权 step_up.oauth.desc / .action（第 3 批，画板 DeleteAccountStepUpOauth） | 这个账号没有绑定手机号，需要用登录时的{provider_name}重新授权一次，确认是你本人操作｜用{provider_name}重新授权 | 未绑手机号的账号申请注销时的二次验证（BR-ID-08）；只列本端支持的方式；失败用表 A 20004 与表 B 20004.identity_mismatch |
| 淘宝授权·确认中 auth.confirming（2026-11-27，编排裁定 D10-3577；措辞取 BR-ID-17 细则原文，代理补全的默认） | 正在确认授权结果 | 淘宝 web_code 授权从浏览器跳回 App 后、服务端换绑定结果回来之前显示（安卓乙 / iOS / 鸿蒙同用）；拼多多授权回到 App、等服务端结果时同样用本句（BR-ID-17 细则「授权结果只以服务端响应为准」写明拼多多按同一口径；2026-12-06 补，文案不变，App 界面二次改进稿 X-19）；购买路径与授权管理页都用，授权管理页确认期间状态字仍是「未授权」；只说在确认，不说已授权、不提返利 |
| 淘宝授权·晚到回跳 auth.taobao.completed_tap_again（2026-11-27，编排裁定 D10-3577；措辞经 Jev 判断：说清下一步 0.96、无不实承诺 0.97、简短 1.92 / 2、与【购买】按钮一致 0.96，代理补全的默认） | 淘宝授权已完成，请再点一次购买 | App 被系统回收后冷启动、或回跳晚于授权页超时才到达，绑定已成功但不自动重放打开商品时提示一次；只用于点购买发起的授权，从授权管理页、分享页、进店发起的，晚到时只刷新授权状态，不出这句；不暗示已下单、不提返利 |
| 二次验证无可用方式提示 step_up.no_available_method（第 3 批，画板 DeleteAccountStates ⑥） | 请在支持该登录方式的设备上操作，或联系客服 | 本端一个都不支持账号绑定的登录方式时显示（可以绑手机时，另给【去绑定手机号】，见下文「注销页·标题、勾选句与绑手机入口」一行），不给授权按钮（BR-ID-08 正文的提示句，文案以本行为准） |
| 注销页·页头与资金区 deletion.top_notice / deletion.funds.title / .desc / .desc_banned / .go_withdraw（第 3 批，画板 DeleteAccount-v2、DeleteAccountStates ②） | 注销完成后无法恢复，请先确认下面的内容｜账户资金｜注销后余额和预估收益都会放弃，建议先提现｜注销后余额和预估收益都会放弃｜去提现 | 资金区金额取钱包汇总（BR-TEXT-01），封禁的人（含封禁后申诉中的）取 `GET /v1/me` 的 balance；提现规则接口答现在能提现（`can_withdraw`=true）的，才用 .desc、显示【去提现】。其余一律用 .desc_banned、不显示【去提现】：接口答不能提的（不管哪种原因）、没有调或没取到的、封禁的、从强更页进来的；`.go_withdraw` 2026-12-06 起（App 界面二次改进稿）同字同去处另用于提现记录空态的按钮（进提现申请），只登记这一个键；放弃余额的勾选句与条件只按 BR-ID-27 |
| 注销页·负余额说明 deletion.negative.desc（第 3 批，画板 DeleteAccountNegative-v2） | 待抵扣是余额为负时、需要由之后的结算入账抵扣的金额，抵扣回正后可以申请注销 | 进页时余额已为负、显示 error.30416 时资金区「待抵扣」下的说明卡；释义与 BR-TEXT-01 术语表「待抵扣」一致，以 BR-TEXT-01 为准 |
| 注销页·须知 deletion.notice.title / deletion.notice.item.1～.6 / deletion.notice.full_link（第 3 批，画板 DeleteAccount-v2） | 注销须知｜.item.1～.6：正文待法务定稿（画板六条是设计占位，不入字典）｜查看完整《注销须知》 | .full_link 先不显示：六条须知就在本页，完整《注销须知》还没有可以打开的页面，法务要求给全文时再定打开哪一页；须知里的天数与时限按 BR-ID-27 取值渲染，不写死（BR-TEXT-13；天数取 `/v1/config` 的 `compliance.deletion.cooling_days` / `process_workdays`，BR-ID-27 细则「天数的下发」，2026-11-19）；封禁用户进入时不适用的条目由法务定稿时一并处理 |
| 注销页·申请与待确认 deletion.agree_hint / deletion.apply、deletion.pending.action_label / .action / .checked_label / .submitted_at_label / .no_repeat / .apply_blocked / .abandon_note（第 3 批，画板 DeleteAccount-v2、DeleteAccountPending*-v2） | 勾选后才能申请，提交前需要验证身份｜申请注销；提交的操作｜申请注销账号｜已勾选｜提交时间｜结果确认前不能再次申请注销｜上一次提交的结果确认前，不能再次申请｜如果上一次提交已经处理完，会进入注销冷静期；放弃不会撤回注销，冷静期内可以在注销页撤回 | 待确认卡其余文字仍为 pending_confirm.\*；「提交时间」后的时间写法待 BR-TEXT-11 补过去时间写法后统一（第 3 批 W-33） |
| 注销页·冷静期 deletion.cooling.badge / .title / .deadline / .withdraw_note / .readonly_note / .withdraw、deletion.timeline.submitted / .cooling / .cooling_desc / .processing / .processing_desc（第 3 批，画板 DeleteAccountCooling-v2） | 冷静期中｜注销申请已提交｜{cancel_deadline} 前可以撤回注销｜撤回后账号不会注销｜冷静期内账号只能查看，不能购买、提现和邀请好友｜撤回注销；提交注销申请｜冷静期 {cooling_days} 天｜至 {cancel_deadline}，期间可以撤回｜注销处理｜自提交起 {process_workdays} 个工作日内完成 | 天数与时限不写死（BR-TEXT-13），按 BR-ID-27 的取值渲染（画板按默认值画「7 天」「15 个工作日」）；{cooling_days}、{process_workdays} 取 `/v1/config` 的 `compliance.deletion.cooling_days` / `process_workdays`，getDeletion 不下发天数（BR-ID-27 细则「天数的下发」，编排裁定 D10-2122，2026-11-19）；{cancel_deadline} 按 BR-TEXT-11 未来时间格式；冷静期已过点撤回用 error.10007；`deletion.cooling.readonly_note` 封禁的人从账号状态页进来、从强更页进来时不显示：那时本来就不能这样用；注销页用「撤回」，强更页次要入口仍是 app_update.cancel_deletion「撤销注销」；`deletion.cooling.readonly_note` 2026-11-05 起写「不能购买」：购买按钮不再叫「领券购买」（BR-TEXT-12 细则「购买按钮」，TRADE-21，docs/changes/20261105-商品详情v3定稿.md），原写「不能领券购买、提现和邀请好友」；注销页各画板（含深色、负余额、二次验证、待确认各态，见 design/specs/app-delete-account.md §1）里的旧写法记为设计下次改稿项，以本行为准 |
| 注销页·标题、勾选句与绑手机入口 deletion.title / deletion.waiver / deletion.go_bind_phone（2026-11-19，编排裁定 D10-2122；措辞按 w1 盘点的建议，编排裁定采用） | 账号注销｜放弃未提现余额和预估收益｜去绑定手机号 | .title 是注销页的页标题（与 01 页面清单 `DeleteAccount` 同名）；.waiver 是申请前必须勾选的那一句，文字与勾选条件只按 BR-ID-27 正文，属资金术语键（BR-TEXT-12 细则）；.go_bind_phone 是注销页「去绑定手机号」按钮的文字，封禁的人从账号状态页进来、从强更页进来时不显示（那时打不开绑手机页）；不借用 agent 命名空间的 `agent.bind_phone`。注销页其余文字用现有键，不另设注销语境的键：资金区三项标签取 BR-TEXT-01 细则「术语的通用文案键」的 `term.withdrawable` / `term.estimated` / `term.negative`；【联系客服】取 `cs.sheet.title` 或 `help.contact_cs`；撤回结果未知取 `pending_confirm.retry_later`；整页或资金区加载失败取 `state.load_failed.title` / `.desc`（配 `state.retry`）。勾选句与待确认卡的两条读屏朗读由代码拼接，不入字典 |
| 注销的二次验证标题 step_up.title.account_deletion（2026-11-19，编排裁定 D10-2122；其余 step_up.title.&lt;action> 按需再加） | 待定（盘点与裁定都没有给句子） | 申请注销时二次验证弹层的标题。句子定之前，弹层标题照旧用 error.10003（本表「二次验证弹层的本次内容」一行）；表 A 10003 的字典默认 2026-10-06 起已是「请先完成二次验证」、不提资金，代码仓库 texts 里还是旧句「为保障资金安全，请先完成短信验证」，见 `docs/changes/20261119-余额更正站内信与注销页文案.md` §3。句子定了再按 BR-TEXT-12 细则归类 |
| 读屏通用·复选框 a11y.checkbox / a11y.checked / a11y.unchecked（2026-11-19，编排裁定 D10-2122；措辞按 w1 盘点的建议，编排裁定采用） | 复选框｜已选中｜未选中 | 读屏朗读复选框的控件类型与选中状态，全站共用，不挂在页面命名空间下；首个用处是注销页的勾选句（`deletion.waiver`）。与 `deletion.pending.checked_label`「已勾选」不同：后者是待确认卡的摘要标签，不是读屏状态 |
| 帮助中心·分类 help.section.&lt;help_section>.name / .desc（第 3 批，画板 Help-v2） | 新手教程｜第一次用凑狸看这里；返利与结算｜预估、结算与入账；订单｜订单没显示怎么办（分类名 2026-12-22 由「订单与找回」改，编排裁定 D10-4381，见本条「找回停用后的文案」）；提现｜收款账号与提现；邀请好友｜邀请规则、邀请码与绑定；账号与隐私｜登录、授权与注销 | 分类编码已由契约定（04 §3.2 help_section，分类清单按本画板） |
| 帮助中心·页面文字 help.faq.title / help.no_answer.title / .desc / help.contact_cs / help.article.more_help（第 3 批，画板 Help-v2、HelpArticle-v2） | 常见问题｜没找到答案？｜联系客服，人工帮你看｜联系客服｜还有问题，联系客服 | 【联系客服】打开客服（cs.open），未安装微信与打不开时按 cs.wechat_unavailable、cs.open_failed.\*；常见问题标题与 BR-TEXT-18 FAQ 一致 |
| 帮助文章·找回指引 help.claim_guide.order_no / .paid_date / .window / .window_desc / .fig_order_no / .fig_paid_time / .fig_note / .go_claim（第 3 批，画板 HelpArticle-v2、HelpArticleJd-v2、HelpArticlePdd-v2） | 订单号｜付款日期｜可以申请多久｜以找回页显示的期限为准。｜订单编号：整串照填｜付款时间：只填日期（年-月-日）｜示意图，实际界面以平台 App 为准｜去找回订单 | 三平台文章共用的小标题、图注与按钮；文章里的核对提示复用 `claim.guide.caution`（不另建键，免得两处分别改；画板 HelpArticle-v2 的句式差异记为设计下次改稿项）；各平台正文段落由运营在内容后台维护；不写期限数字与次数（BR-ATTR-17 细则「找回页的填写指引」、BR-TEXT-13）；从找回页点进来时【去找回订单】为返回 |
| 帮助文章·申诉状态句 help.appeal.state_frozen / .go_appeal / help.appeal.state_pending（第 3 批，画板 HelpArticleAppeal、HelpArticleAppealPending） | 你的提现已暂停，可以提交申诉｜去申诉｜你有一条申诉正在处理，不能重复提交 | 按账户状态显示在申诉文章正文下方：冻结且可申诉时前两项，有处理中的申诉时第三项配 appeal.view_progress；账户正常或游客不显示；文章正文由运营提供 |
| 联系客服·半屏标题与打不开时 cs.sheet.title、cs.open_failed.title / .desc / .retry（第 3 批，画板 CsWechatMissing-v2、CsOpenFailed-v2） | 联系客服｜暂时打不开客服｜微信没有成功打开。可以再试一次，或复制客服链接后在微信里打开｜重试 | .sheet.title 是未安装微信半屏的标题（正文仍为 cs.wechat_unavailable）；cs.open 拉不起（opened=false）时出 .open_failed 半屏，【重试】再调一次，另有 cs.copy_link / cs.go_help |
| 客服安全提示 cs.no_code_notice（第 3 批，画板 CsWechatMissing-v2、CsOpenFailed-v2） | 客服不会向你索要验证码或密码 | 两张客服半屏里常驻显示 |
| 关于页 about.filing_no.label / about.ai_filing.title / about.copy_diagnostics.desc（第 3 批，画板 About-v2、AboutBeforeFiling） | App 备案号｜生成式 AI 服务公示｜只复制版本、机型等排查信息，不含账号和手机号，可粘贴给客服 | 备案号取配置，没配置时整行不显示（06 Q-C4）；AI 公示正文取 agent.filing_text，登记前整节不显示（BR-TEXT-16）；.desc 在【复制诊断信息】下方 |
| 可选更新提示 app_update.optional.title / .body（第 3 批 W-07，画板 MainUpdatePrompt-v2；画板这两句是 update_title / update_notes 的示例，用作没有下发时的兜底，代理补全的默认） | 凑狸 {version} 已发布｜修复了一些问题，体验更稳定。 | 可关闭的更新提示在版本检查接口没有 update_title、update_notes 时用这两句，不再退回 error.10405（那一句只用于强更页）；{version} 取版本检查返回的推荐版本，取不到时标题去掉版本号（「凑狸新版本已发布」）；按钮仍是 app_update.later / app_update.go_store |
| 通用断网 net.unavailable / net.unavailable.desc（第 3 批，画板 StateNetworkError；WebPage 规格） | 网络不可用｜请检查网络后重试 | 没有可显示的缓存数据时的整页断网态，配【重试】（state.retry）；有缓存时仍用 net.stale_data；即通用状态的「断网无缓存」，取代三端草稿键 `order_list.network_error`（iOS、安卓）与 `order.network_error`（鸿蒙）（2026-11-06，DSX-01）；2026-12-08 起另用作首页商品位置的块级断网提示：没有网络时首页配置用缓存或包内默认照常出，商品要联网取、取不到时在商品的位置出这两句，配 `state.retry`，不留空壳；只是某一块没取到时仍按隐藏处理（改进稿第 3 批「首页」画板 `offline`、`card-fail`，X-24，编排定，`docs/changes/20261208-App界面第3批回写.md`） |
| 通用状态·加载中 state.loading（2026-11-06，设计标准整改 DSX-01；代理补全的默认） | 加载中 | 首次加载、页面还没有可显示的数据时用 `Skeleton`，骨架不显示文字，本键作骨架区域的读屏名称；按钮内的 loading 与等待外部结果时的转圈（`LoadingProgress`）没有场景键时用本键作可见文字或读屏名称，有场景键的用场景键（`buy.opening`、`withdraw.estimate.calculating`、`withdraw.submitting`、`share.saving` 等）；2026-12-06 起（App 界面二次改进稿）补两处用法：局部【重试】点了之后按钮字换成本键、等待中不再重复请求（钱包与「我的」的预估收益块、余额流水单行），多图预览图名行里还没加载好的图写本键（`image_viewer.caption` 的 {state}）；加载态有时长上限（取值在状态目录 `specs/ui-states.yaml`），到时仍没有结果转下一行的加载失败，不无限转圈；取代三端草稿键 `home.loading`（「正在加载」）与各模块的 `*.loading`；普通 |
| 通用状态·加载失败 state.load_failed.title / state.load_failed.desc（2026-11-06，设计标准整改 DSX-01；代理补全的默认，标题取定稿画板 StateLoadFailed） | 加载失败｜内容没有加载出来，请重试 | 整页或整块 `ErrorState` 的标题与说明，配主按钮 state.retry；说明句：有错误码时取该码的 error.&lt;code>（带 data.reason 的取表 B 子键，5xxxx 附 trace_id 后 6 位，如画板的「出了点问题，请稍后再试（a1b2c3）」），没有错误码时（拿不到统一外壳的响应、响应解码失败、加载态到了时长上限仍没有结果）用 `.desc`，不借用 error.50001；读请求超时用 state.timeout，断网用 net.unavailable（无缓存）或 net.stale_data（有缓存）；金额缺失需要整块进错误态时也用本组（BR-TEXT-10 细则「金额缺失」；2026-12-06 起写明的位置：钱包与「我的」的预估收益一块全部取不到时只这一块出错、可提现余额与【提现】照常，余额流水一行的金额全部取不到时在这一行里出错）；列表翻页失败时列表底部只出 `.title` 加【重试】，分享选图格子加载失败时只出 `.title` 加 `image.tap_retry`（2026-12-06，App 界面二次改进稿）；取代三端草稿键 `wallet.load_failed`、`me.load_failed`、`withdraw.load_failed`（原措辞「加载失败」「资料没有加载出来」「提现信息没有加载出来」不再用）；普通（只说没加载出来，不说金额与提现状态） |
| 通用状态·超时与结果未知 state.timeout（2026-11-06，设计标准整改 DSX-01；代理补全的默认） | 网络不稳定，请重试 | 读请求超时（规划/03 §4.2：读接口超时并自动重试 1 次后仍超时）且设备没有断网：作 `ErrorState` 的说明句，标题仍为 state.load_failed.title、配 state.retry，有缓存的页面改为显示旧数据并附 net.stale_data；写请求发出后没有拿到带统一外壳的响应（超时或连接中断，结果未知）、又没有场景键时作轻提示，已填内容保留，重试沿用同一幂等键（规划/03 §4.2、BR-ID-10 细则），App 内 H5 的桥调用返回 90003（规划/03 §5.3）同此；有场景键的用场景键：购买 buy.timeout，登录流程 login.network_retry，提现等四个敏感操作进入待确认 pending_confirm.\*（BR-ID-10 细则「敏感操作的幂等键」）；与 buy.timeout、login.network_retry 同文、分开设键；2026-12-08 起（改进稿第 3 批 X-26）首页下拉刷新失败时也用本键作轻提示：已经显示的内容不清空、不动，只出这一句（规划/03 §6.2 第 2 条「刷新失败保留已有列表并轻提示」）；普通 |
| 通用状态·重试 state.retry（2026-11-06，设计标准整改 DSX-01；代理补全的默认） | 重试 | `ErrorState` 与断网整页态的主按钮、提示条上的重试入口；场景里已有的重试键照旧（external_page.retry、share.retry、cs.open_failed.retry、app_update.retry，同为「重试」）；取代三端各模块草稿里的 `*.retry`；普通 |
| 通用状态·空态 state.empty.default（2026-11-06，设计标准整改 DSX-01；代理补全的默认） | 暂无内容 | 列表或模块没有数据、又没有自己的空态键时 `EmptyState` 的标题；有场景空态键的照旧（favorites.empty、messages.empty、ledger.empty、claim.records.empty、order_list.empty、price_trend.empty、share_hub.favorites_empty 等）；没有数据不是加载失败，不配【重试】，引导按钮按页面规格；普通 |
| 通用状态·金额缺失的读屏 state.value_missing.a11y（2026-11-06，设计标准整改 DSX-01；代理补全的默认） | 暂时取不到 | 金额位按 BR-TEXT-10 细则「金额缺失」显示「—」时，读屏在金额标签后读本句（如「可提现余额，暂时取不到」），不读符号；「—」是格式规则、不进字典；资金术语键（BR-TEXT-12 细则，按 ③：出现在余额与返利金额的位置） |
| 页面维护中 web_page.maintenance / web_page.back（第 3 批，画板 WebPageMaintenance） | 这个页面正在维护，请稍后再试｜返回 | 页面级开关 h5.route.&lt;page>.enabled=false 时原生容器直接显示，不加载 H5（规划/03 §8.3） |
| 首页搜索框占位 search.placeholder（2026-10-22 编排裁定 D10-115 G-V09，App 内高保真第 1 批 `Main-v3`；首页视觉 APP-11v、HM-07v） | 搜商品名，或粘贴商品链接 | 首页顶部搜索行的占位文字；搜索页输入框也用本键（2026-11-04 编排裁定 D10-617，即 D10-119 H-V03 留给搜索页视觉任务的那件；基本模式进搜索页改用 basic.search.placeholder）；契约随 CT-16 收录 |
| 基本模式首页搜索框占位 basic.search.placeholder（2026-10-22 编排更正 D10-115 G-V09：基本模式不能调识别接口（BR-ATTR-29 细则），占位不提粘贴链接） | 搜索商品 | 基本模式首页顶部搜索框的占位文字（BR-ID-11）；基本模式进搜索页时输入框也用本键（2026-11-04 D10-617）；契约随 CT-16 收录 |
| 订单详情·比价说明摘要 order_detail.price_compare.summary_title / .summary_body / .view_article（2026-11-26，`docs/changes/20261126-同类实践对照补缺.md`；代理起草默认措辞） | 什么是比价订单｜当平台判定这笔订单属于比价订单时，返利会按平台规则降低或不予返利，是否构成比价以平台判定为准。｜查看完整说明 | 订单详情点击「查看说明」后弹出的行内轻弹窗标题、摘要正文与跳完整帮助文章按钮；只解释什么是比价订单，严禁写入避免做法（BR-TEXT-03）；`.summary_title`、`.summary_body` 含「比价」已登记 BR-TEXT-13 `allow_keys`，按 BR-TEXT-12 细则归资金术语键；`.view_article` 归普通 |
| 拼多多比价风险·一键收藏与本机提醒 pdd.compare_reminder.btn / .scheduled / .no_perm / .notify_title / .notify_body（2026-11-26，负责人确认，`docs/changes/20261126-同类实践对照补缺.md`；代理起草默认措辞；**2026-12-09 起保留不用**：拼多多比价整支去掉，连同这个入口，负责人 2026-12-09 定 D-33，键名不复用，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`） | 收藏并稍后提醒｜已收藏，将在 {minutes} 分钟后提醒你查看；是否构成比价以平台判定为准｜已收藏商品（未开启系统通知，请稍后在收藏夹查看）｜收藏商品提醒｜你收藏的商品可以回凑狸查看了，是否构成比价及返利以平台下单判定为准 | 以下是 2026-12-09 前的用法：拼多多比价风险提示场景（M-公开，依赖 CAP-PDD-04 与 `rebate.pdd.compare_precheck.enabled`）；`{minutes}` 取 `/v1/config.pdd_compare_reminder.delay_minutes`（默认取值只在 BR-TEXT-03 细则维护，不写死）；严禁暗示等待后必免比价或必有返利；`.scheduled`、`.notify_body` 含「比价」已登记 BR-TEXT-13 `allow_keys`，按 BR-TEXT-12 细则归资金术语键（`.notify_body` 仅用于本机本地定时通知，不进服务端通知模板）；`.btn`、`.no_perm`、`.notify_title` 归普通 |
| 搜索输入·清空历史确认 search.history.clear_confirm.title / .desc（2026-12-06，App 界面二次改进稿；措辞取画板，键名是代理补全的默认，本表以下至「提现记录·提交反馈与进度」各行同） | 清空搜索历史？｜清空后不能恢复 | 搜索输入页点历史区「清空」时的确认框；【取消】沿用通用按钮键，确认按钮的字与历史区入口同为「清空」，随搜索页其余定稿词建键时一并登记；普通 |
| 搜索结果·排序与价格按钮 search.sort.default / search.filter.price | 综合排序｜价格 | 排序菜单的默认项（定稿原字「综合」，这一轮改为「综合排序」）与价格筛选按钮在没设价格时的字；设了价格后价格按钮显示价格写法（下一行）；普通 |
| 搜索结果·布局切换 search.layout.grid / search.layout.list（2026-12-16，App 搜索页暂用键） | 切换到双列｜切换到单列 | 布局切换按钮的无障碍名称，按按下后到达的布局取值。单列时用前者，双列时用后者。普通界面用语，使用搜索页本地文案解析，接入共享字典后按同名键读取。 |
| 搜索结果·只填一边的价格写法 search.price.at_least / search.price.at_most | {min} 以上｜{max} 以下 | 价格区间只填下限或只填上限时，价格按钮与 `filter.current` 里价格条件的写法；{min}、{max} 按 BR-TEXT-10 格式化（稿面例：¥100 以上、¥48 以下；当前筛选里价格条件前加「券后」，如「券后 ¥100 以上」）；筛选口径只按 BR-PRICE-15；普通 |
| 价格半屏（搜索结果与筛选排序组件共用） search.price.preset.under_20 / .20_50 / .50_100 / .over_100、search.price.min_label / .max_label、search.price.note | 20 以下｜20–50｜50–100｜100 以上；价格下限｜价格上限；按券后价筛选，单位元。只填一边也可以。关闭不保存本次改动 | 快捷档位是这一轮新加的（单位元、按券后价）；两个输入框的标签按 BR-TEXT-13、BR-PRICE-18 细则用「价格下限 / 价格上限」，不用定稿 `SearchFilterPrice-v2` 的原字「最低价 / 最高价」（「最低价」是用户侧禁用词）；底部说明定稿只有前半句「按券后价筛选，单位元」，这一轮补后两句；普通 |
| 价格半屏·填错 search.price.error.min_gt_max / search.price.error.out_of_range | 价格下限不能高于价格上限｜请输入 0.01 到 100000 之间的金额 | 填错时输入框标红、本句写在输入框下面，留在半屏、输入不清空，改对了再点【确定】，不带着错的条件去搜；两种错同时出现时用第二句；第二句的数值与 BR-PRICE-15 的服务端校验范围一致，范围改了本句同步改；普通 |
| 搜索结果·没有结果 search.empty.title / search.empty.desc / search.empty_filtered.title | 没有找到相关商品｜换个关键词，或换个平台试试｜没有找到符合条件的商品 | 定稿 `SearchEmpty-v2` 只有一套（「没有找到符合条件的商品」「换个关键词，或放宽价格区间再试试」），这一轮拆成两套：没有筛选条件时用前两句；有筛选条件（价格、只看有券）时用第三句，下面接 `filter.current` 与【清除筛选条件】（`filter.clear`）；两套下面都接推荐区（下一行）；只有一家开着关键词搜索时没有别的平台可换，第二句写「换个关键词试试」（`search.empty.desc_one`）；普通 |
| 搜索结果·推荐区 search.recommend.title / search.recommend.note | 看看{platform_name}的其他商品｜{platform_name}推荐商品，不受当前关键词和筛选条件限制 | 搜索没有结果时推荐区的标题与说明；标题是定稿原词（08 原来没有键）；说明句定稿原为「…和价格区间限制」，筛选条件不止价格，改为「筛选条件」；推荐哪些商品只按 BR-PRICE-15 细则；普通 |
| 列表共用·当前筛选、清除筛选与到底 filter.current / filter.clear / list.no_more | 当前筛选：{conditions}｜清除筛选条件｜没有更多了 | 搜索结果、订单列表与「空态与出错态」组件三处共用，各只登记这一次。{conditions} 是当前生效的各筛选条件的显示字，按页面上的顺序用「、」连起来（稿面例：当前筛选：只看有券、券后 ¥100 以上；当前筛选：已结算、拼多多）；【清除筛选条件】只清筛选条件，不清搜索词（订单列表另有 `order_list.search.clear`）；`list.no_more` 是列表全部加载完时的末行（订单列表定稿 `Orders-v2` 原为「上拉加载更多」），AI 助手里同一次查询前面给过商品、「换一批」没有新商品时也用这一句（BR-AI-08 细则，2026-12-29），翻页失败时列表底部用 `state.load_failed.title` 加【重试】；普通 |
| 商品详情·优惠说明半屏 coupon.detail.title / .pre_coupon / .coupon / .final / .auto_apply | 优惠说明｜券前价｜优惠券｜券后｜点购买时自动带上这张券。 | 负责人 2026-12-04 定（App 界面二次改进稿 D-01）：有券商品的「优惠说明」半屏，三行依次是券前价、优惠券、券后，金额按 BR-TEXT-10；行名只按 BR-PRICE-04、05（有券时一律叫券前价，不用「售价」，负责人 2026-12-05 同意按 08 改画面；拼多多加「拼单」，如「拼单券前价」）；尾句后面不接价格口径说明（BR-PRICE-03 商品详情页不展示口径说明）；【知道了】沿用通用按钮；普通 |
| 商品图·加载失败与图名 image.load_failed / image.tap_retry、image.name.main / .other / .other_n / .poster | 图片加载失败｜点一下重试｜商品主图｜商品图｜商品图 {n}｜分享海报（含二维码） | 商品详情主图与大图、分享编辑选图区与多图预览共用。图片取不到：商品详情主图滑动区写 `image.load_failed` 与 `image.tap_retry`，点一下重取这张；多图预览大图正中写 `image.load_failed` 加【重试】（`state.retry`）；选图格子写 `state.load_failed.title` 加 `image.tap_retry`。图名：接口只给图片地址，分得出的只有主图和其余的商品图（BR-ATTR-10 细则）；商品详情大图底下写 `.main` 或 `.other_n`（{n} 为这张在主图里的序号，稿面：商品图 3），分享里写 `.poster`（分享海报）、`.main`、`.other`；「分享海报（含二维码）」「商品主图」是定稿原词；普通 |
| 多图预览（分享编辑里点图看大图） image_viewer.caption / .order / .unselected / .not_loaded / .save_one / .done / .selected / .select | 图 {index} · {name} · {state}｜发出去时排第 {n} 张｜未选｜没有加载出来｜保存这张｜完成｜已选｜选择 | 图名行：{index} 是这张在选图区的位置，{name} 取 `image.name.*`，{state} 已选时取 `.order`（{n} 是发出去的顺序）、没选取 `.unselected`、还没加载好取 `state.loading`、加载失败取 `.not_loaded`（和 `state.load_failed.desc`「内容没有加载出来」同一说法；大图正中的出错块另用 `image.load_failed`）；勾选按钮已选写 `.selected`、没选写 `.select`；【保存这张】只存当前这张，已存过时按 `share.save_images` 行的规则提示；【完成】关闭大图回到分享编辑（和收藏夹管理态的 `favorites.done` 同字、做的事不同，分开设键）；普通 |
| 分享编辑·选图区 share.images.hint / .hint_not_ready / .deselect_all / .none_selected | 图片来自平台商品信息；点图片看大图。圈里的数字是发出去的顺序｜图片来自平台商品信息；点图片看大图。圈里的数字是发出去的顺序。还没加载好的图片暂时不能选｜取消全选｜先选至少 1 张图片，才能保存图片；现在分享只带文案 | 选图区下方提示：定稿原句只到「点图片看大图」，这一轮接上「圈里的数字是发出去的顺序」；有图还没加载好时换 `.hint_not_ready`（还没加载好的图不能勾选）；全选之后「全选」换成【取消全选】；一张图都没选时提示 `.none_selected`（定稿 `ProductShareNoImage-v2` 原句是「…才能保存图片、发朋友圈；现在分享只带文案」，以本稿为准）；分享组件 `share-kit` 同；普通 |
| 分享编辑·文案编辑 share.copy_text.fixed_note / share.copy_text.edited | {code_name}与价格说明固定接在文案末尾，不能修改或删除｜已编辑 | 编辑文案时输入框下面的说明，{code_name} 淘宝为「淘口令」、京东与拼多多为「链接」（固定部分只按 BR-TEXT-20 细则「分享页文案」）；用户改过文案后「分享文案」标题旁的标记；两句是定稿 `ProductShareEdit-v2`、`ProductShareEdited-v2` 的原词，08 原来没有键；普通 |
| 分享编辑·分享规则半屏尾句 share.rule.more | 完整规则见帮助中心「分享规则」 | 分享规则半屏的最后一句；帮助文章入口受 /v1/config 的 `help_links` 配置控制，没有配置分享规则文章时不显示这一句；普通 |
| 返回商品 btn.back_to_product | 返回商品 | 分享编辑生成失败（返利已被停用 30153，以及还没授权、授权失效等不能继续的情况）与转链外跳里点【分享赚】遇到返利停用时，回到商品详情；两处共用，只登记这一次（表 A 30153 行，X-12）；从「分享赚」入口页进来时回的是来路页，按钮写「返回」（`web_page.back`）；普通 |
| 购买确认框的第三个出口 buy.not_now | 先不买了 | 负责人 2026-12-04 定（App 界面二次改进稿 D-09）：授权没完成（关闭授权说明后的「未授权将无法获得返利」、授权未完成「授权未完成，请重新授权」，BR-ID-18）与返利已被停用（表 A 30153）两类确认框里，和原有按钮并列的第三个出口；点了关闭确认框、留在原来的商品页，不外跳；不改变授权状态，再点购买仍按 BR-ID-18 先过授权；普通 |
| 系统分享·复制提示 share.system_share.copied | 文案已复制，可在目标应用粘贴 | 负责人 2026-12-04 定（App 界面二次改进稿 D-06）：分享页点【分享】时先把文案复制到剪贴板并给本句轻提示，再打开系统分享面板（`share.system_share`）；没选图时同样；普通 |
| 订单列表·常驻小字、筛选与搜索结果 order_list.sync_note / order_list.empty_filtered / order_list.search.clear / order_list.search.result_count / order_list.search.share_hint | 下单后订单通常会在一段时间内同步到这里｜没有找到符合条件的订单｜清除搜索｜找到 {n} 笔订单｜分享订单只按商品名搜索 | `.sync_note` 是有订单时列表最上面的常驻小字；`.empty_filtered` 是筛选后为空的标题，下面接 `filter.current` 与 `filter.clear`（AI 助手的 `order_list.empty` 后面还接「可到订单页查看，或提交找回。」，订单页只用前半句，另设键）；【清除搜索】在搜索没有结果时出现，只清搜索词，同时有筛选时与【清除筛选条件】并列；`.result_count` 是搜索有结果时的命中笔数（定稿 `OrdersSearch-v2` 原词；AI 助手的 `order_list.summary` 是另一句）；`.share_hint` 是分享子 Tab 搜不到时的说明（定稿 `OrdersSearchEmpty` 原词，检索规则只按 BR-TEXT-02 细则「订单的检索范围与分享单的投影」）；列表末尾用 `list.no_more`；普通 |
| 订单时间线·入账与扣回金额 order_status.timeline.credited / order_status.timeline.clawed_back | 入账 {amount}｜扣回 {amount} | 负责人 2026-12-04 定（App 界面二次改进稿 D-16）：只用于 CLAWED_BACK、CREDITED_PART_CLAWED 两种订单的详情时间线，写在「已结算」与「扣回 / 部分扣回」节点下；{amount} 按 BR-TEXT-10，扣回带负号（稿面例：入账 ¥5.4、扣回 -¥4），打开金额隐藏时为「****」；规则与取值来源只在 BR-TEXT-02 细则「时间线」；在 `order_status.` 前缀内，归资金术语（BR-TEXT-12 细则） |
| 钱包·新用户的预估说明 wallet.estimate.empty_hint | 下单并付款后，预估收益会显示在这里 | 钱包预估卡在新用户各项都是 0 时的说明，下面接【去首页逛逛】（`favorites.go_home`）；在 `wallet.` 前缀内，归资金术语 |
| 提现申请·提交中 withdraw.submitting | 提交中… | 【提交】等待结果时的按钮字（定稿 `WithdrawSubmitting` 原词，08 原来没有键）；结果未知时按 `pending_confirm.*`；在 `withdraw.` 前缀内，归资金术语 |
| 提现记录·提交反馈与进度 withdraw_detail.submitted / withdraw_detail.step.review / .pay / .arrive | 已提交｜审核｜打款｜到账 | `.submitted` 是从提现申请提交成功进到提现记录时的轻提示，刚提的这一笔自动展开；三步进度在每一笔展开后显示，状态文案仍只按 BR-TEXT-06，各状态停在哪一步以提现记录规格为准；空态按钮【去提现】沿用 `deletion.funds.go_withdraw`；在 `withdraw_detail.` 前缀内，归资金术语 |
| 剪贴板识别·半屏标题与说明 clipboard.sheet.title / clipboard.sheet.title_multi / clipboard.sheet.auto_note（2026-12-08，App 界面第 3 批，`docs/changes/20261208-App界面第3批回写.md`；措辞取定稿画板，键名是编排定的默认，本表以下至「AI 助手·缓存价格的时间」各行同；**`.auto_note` 2026-12-29 起保留不用**，键名不复用，`docs/changes/20261229-去掉误导的设置说法.md`） | 你复制的商品｜你复制的 {count} 件商品｜回到凑狸时自动识别，可以在设置里关闭（保留不用） | 剪贴板识别半屏的标题（原半屏没有标题，看不出为什么弹出）：识别出一件的各种结果都用 `.title`——识别到商品、拿不到返利金额、线报素材（含素材淘礼金）、暂无返利、已下架、查不到价格、识别不了（含拼多多 `pdd.parse_failed`）、断网、识别中；手动粘贴提取不出链接或口令（BR-ID-16，D-28）、平台不支持（表 A 30131）只出在手动粘贴，也用这一句（手动粘贴的入口只按 BR-ID-16：2026-12-08 负责人批注去掉首页常驻的粘贴行，D-29，系统拒绝、不具备资格时首页放不放按 BR-ID-16 细则「系统拒绝的终态与降级入口」；「剪贴板识别」画板的半屏都是自动弹出的）；识别不了与断网也用这一句，不另设「你复制的内容」（代理按默认定）；AgentChat 页剪贴板查返利卡上方的来源行同用 `.title`。一次复制几条链接、服务端按列表返回几件时，首页半屏用 `.title_multi`，{count} 为件数，几件都出卡时就是卡的张数（定稿画板只画了这种）；几件里有不出卡的时（暂无返利含联盟答不可推广、已下架、平台暂不支持返利，以及识别不了、拼多多链接解不开、暂时故障的几件，范围以 BR-PRICE-08 细则「无返利不出卡」为准）：{count} 按本机提取出的商品链接条数算（店铺、会场等本机就过滤掉的不算），点购买时收起一张后不变；不出卡的那几件各出一行（2026-12-09 代理默认，请负责人过目，规则只在 BR-PRICE-08 细则「无返利不出卡」；改进稿 X-31 改为「已出默认，待过目」；原写「{count} 怎么计、怎么显示……都随改进稿 X-31 待定」）；AgentChat 页一次粘贴几条时，剪贴板查返利卡上方的来源行同用 `.title_multi`，{count} 的算法、没出卡的每件各出一行都同首页半屏（2026-12-09 代理默认，请负责人过目；原写「AI 页来源行要不要也用这一句仍随 X-31，见变更记录」）。标题下面不加说明句，自动弹出与手动粘贴一样（负责人 2026-12-29：iOS 的粘贴询问是系统强制的，半屏上写「可以在设置里关闭」会让人以为能关掉它；`.auto_note` 停用，客户端不显示）；自动识别的开关只写在设置页（`settings.clipboard_auto`）与隐私政策。读取与弹出只按 BR-ID-16；普通 |
| 剪贴板邀请·游客记下邀请码 clipboard.invite_saved | 已记下好友邀请码 {invite_code} | 游客在剪贴板邀请提示条（`clipboard.invite_prompt`）点【绑定】后的轻提示：邀请码记为本机的待绑定码，不提交、不要求登录、不跳页，提示条收起；只说记下了、不说已绑定，之后登录页顶部出 `login.pending_invite`。不复用 `login.pending_invite`：那句用在登录页、时机不同（代理按默认定）。{invite_code} 为 6 位邀请码；绑定规则只按 BR-INV-04；已登录可补填的用户点【绑定】进填写邀请码页，不出本句；普通 |
| 收藏夹·删除确认 favorites.delete_confirm.title | 从收藏夹删除选中的 {n} 件商品？ | 管理态点【删除（{n}）】弹出的系统确认框标题，{n} 与按钮里的同数；确认键用 `favorites.delete`「删除」（警示样式），【取消】沿用通用按钮键，点【取消】回到管理态、勾选不变（先确认是负责人 2026-12-04 定的，本句是第 3 批「收藏夹」画板新写）。2026-12-09 起收藏夹顶部 `favorites.unavailable.notice` 的【清除】也先出这个确认框，{n} 取那一句的 {count}（负责人 2026-12-09 定 D-32，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；普通 |
| App 内链接落地页·价格时间与失效原因 link_landing.quoted_at / link_landing.invalid_reason.not_found / link_landing.invalid_reason.sharer_auth_invalid | 这是 {time} 的价格，点购买时会重新核对｜没有找到这条链接对应的商品｜分享者的链接已不能使用，请联系分享者重新分享 | `.quoted_at`：负责人 2026-12-08 定 D-26 选 A，`LinkLanding` 券标签下面一直显示，好友打开与分享者本人打开都显示，取代定稿 `LinkLanding-v2` 的「取价 10:00」；{time} 取 `GET /v1/links/{link_id}` 的 `quoted_at`，不是当天写 MM-DD HH:mm、当天只写 HH:mm，点购买复核换成新报价后改为新报价的时刻（BR-PRICE-11 细则）。`.invalid_reason.not_found`：30144（link 不存在或不属于本 App）时 `link_landing.invalid` 标题下面的原因。`.invalid_reason.sharer_auth_invalid`：别人的分享 link 返回 30102 / 30111 且 data.reason 为 `sharer_auth_invalid` 时的原因，后半句取 BR-ATTR-05 细则里 H5 中间页那一句；不写「分享者的授权失效了」，不向打开者透露别人账号的状态。两种都配【去搜索】（BR-ATTR-05 细则）；普通 |
| 热销榜·类目空态 rank.empty.title / rank.empty.desc / rank.empty.all_categories | 这个类目暂无榜单数据｜换个类目看看｜看全部类目 | `HotRankList` 当前类目的榜为空时显示（定稿 `RankListEmpty-v2`，08 原来没有键，补登；第二句 2026-12-30 去掉「或平台」，和画板不同）；【看全部类目】切到「全部」类目，已经在「全部」时不出这个按钮；榜单取不到、又没有缓存时仍用表 B `50304.rank_unavailable`；普通 |
| 购买·取消后的轻提示 buy.cancelled.price_updated | 已取消购买，价格已更新为最新 | 点购买复核后，用户在价格已变动或券失效（BR-PRICE-14）的确认框点【取消】、留在原处时的轻提示，卡片已按 BR-PRICE-13 换成新报价（BR-PRICE-13 细则「取消后的轻提示」；定稿 `ProductPriceChangedCancelled-v2` 原文，08 原来没有键，补登）；返利同时为 0 时也只用这一句、不提返利（BR-PRICE-13 正文 ②③，代理按负责人 2026-12-09 定的 D-30「正常跳转」推出的默认，请负责人过目，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；热销榜、收藏夹、链接落地页等列表宿主沿用第 1 批购买流程；普通 |
| AI 助手·缓存价格的时间 agent.card.quoted_at | 价格更新于 {time} | AI 推荐卡命中搜索缓存、出卡时距 `quoted_at` 超过 60 秒时，写在价格下面一行（BR-AI-04 细则「搜索缓存」②；原来只有细则原文、没有键，改进稿第 3 批 X-46）；{time} 取 `quoted_at`，只写 HH:mm（+08:00，24 小时制）；60 秒以内与实时取到的卡不写；点购买复核换成新报价后这一行不再出现；规格限定语照常保留；普通 |

**表 D · 隐私与权限文案**（2026-10-03，功能对照 G-25、G-26、G-28；键名与用途由本表定，包内默认文案由法务定稿，规划/06 Q-F14。「要点或占位措辞」一列里的成句文字是代理起草的占位措辞，供开发与内测包使用，法务定稿后替换；占位稿不得用于提审与公开版本）

| 键 | 用在哪里 | 要点或占位措辞 | 说明 |
| --- | --- | --- | --- |
| privacy.first_launch.title / .summary / .summary_beta | 首启隐私弹窗的标题与摘要 | 要点：收集哪些个人信息、各自的用途；接入了哪些第三方 SDK；用户可以查阅、撤回同意、注销（没有注销入口的安装包不写注销）；《隐私政策》《用户协议》链接。全文由法务提供。占位措辞（2026-10-21，App 内高保真第 3 批定稿，画板 LaunchPrivacy-v2）：个人信息保护提示｜欢迎使用凑狸。使用前请阅读以下说明：同意后，我们会收集设备信息，并在你登录时收集手机号等，用于登录、查找商品、记录订单和发放返利；不同用途收集哪些信息，见《个人信息收集清单》。App 接入了推送、联盟、崩溃统计、微信、号码认证等第三方 SDK，它们只在你同意后才会启动，详见《第三方共享清单》。你可以随时在「设置 → 隐私中心」查看清单、撤回同意。如需注销账号，请到「设置 → 账号与安全」申请。（没有注销入口的安装包用 `privacy.first_launch.summary_beta`，不写「如需注销账号」这一句，BR-ID-27 细则「内测包不显示注销入口」；原写「，也可以申请注销账号」，接在隐私中心后面，像是在那里申请，2026-12-29，`docs/changes/20261229-去掉误导的设置说法.md`；鸿蒙端没有号码认证，SDK 一句按本端实际集成写） | 按钮固定为【同意】【不同意】（BR-ID-11；键见下文 privacy.btn.\*）；同意前显示，只能取包内默认或已缓存的配置 |
| privacy.second_notice.body | 点【不同意】后的二次说明 | 要点：不同意时只能用基本模式浏览，不能登录、不能获得返利；之后可以随时开启完整功能。全文由法务提供。占位措辞（2026-10-21，画板 LaunchSecondNotice-v2）：不同意的话，只能用基本模式浏览首页、搜索和商品详情，不能登录，也拿不到返利。之后随时可以点【开启完整功能】重新选择。 | 按钮【同意】【仍不同意】；Android、鸿蒙可另给【退出 App】，iOS 不提供（BR-ID-11；键见 privacy.btn.\*） |
| privacy.second_notice.title（2026-10-21，App 内高保真第 3 批定稿 W-06，画板 LaunchSecondNotice-v2；本行起新增的表 D 各行同为第 3 批 W-06 或第 2 批实名稿，键名是代理补全的默认，规格已引用的照用） | 点【不同意】后的二次说明的标题 | 占位措辞：温馨提示 | 正文仍是上一行 privacy.second_notice.body |
| privacy.list.collect / privacy.list.share（画板 LaunchPrivacy-v2、PrivacyCenter、PrivacyCollectList-v2、PrivacyShareList-v2） | 两份清单的名称：首启弹窗链接、隐私中心条目、清单页标题共用 | 个人信息收集清单｜第三方共享清单 | 各处只取这两个键，不各自写名称；正式名称以法务定稿为准（06 Q-F1）；清单正文待法务 |
| privacy.personalization.title / .desc（画板 PrivacyCenter） | 隐私中心「个性化推荐」开关一行 | 个性化推荐｜关闭后，首页推荐不再参考你的浏览、搜索和点击记录 | 开关的含义只按 BR-ID-13；基本模式与从强更页进入的隐私中心不显示这一行 |
| privacy.system_permissions.push.name / .push.desc / .photos.name（画板 PrivacyCenter） | 隐私中心「系统权限」一节的条目名与通知用途 | 通知｜跟单成功、返利结算和提现到账时提醒你｜相册（仅保存图片） | .push.desc 代替原先截短的 perm.push.card_hint；相册条目的用途仍取 perm.photos.purpose；状态取 privacy.system_permissions.status.\* |
| perm.push.not_asked_hint（通知设置未申请提示；画板 NotifySettingsNotAsked） | iOS 从未申请过通知权限时的通知设置页 | 购物后回到 App 时，可以在订单同步提示里开启通知 | 不给【去设置】、不在本页申请；服务类推送关着时不出；首次申请时机和不出的情形都只按 BR-ID-13 细则「通知权限的申请时机」；Android、鸿蒙与已拒绝过的情形仍用 perm.push.denied_forever + 【去设置】，「系统设置里也开不了的」除外（同一细则） |
| real_name.consent.title / .point.1～.3 / .body / .agree / .continue / .cancel（第 2 批，画板 RealNameConsent-v2） | 实名认证前的单独同意弹层（type=id_verification） | 实名认证需要你单独同意｜占位要点：会收集你的姓名和身份证号，用于提现前核验身份｜核验时，姓名和身份证号会提交给实名核验服务方比对｜核验没有通过时，不保存你的姓名和身份证号｜.body：同意书正文待法务｜我已阅读并同意以上说明｜同意并继续｜暂不认证 | 默认不勾选，未同意不能提交实名（BR-ID-25）；勾选行画法同协议勾选行；同意版本的记录按 BR-ID-12 |
| privacy.btn.agree / .disagree / .still_disagree / .exit_app | 首启弹窗与二次说明的按钮 | 同意｜不同意｜仍不同意｜退出 App | 按钮的含义与出现位置按 BR-ID-11，不因文案调整而改变；.exit_app 只在 Android、鸿蒙出现 |
| privacy.basic_mode.notice / .enable | 基本模式页的说明与按钮 | 当前为基本模式，只能浏览。开启完整功能后可以登录、查返利｜开启完整功能 | 点按钮重新展示首启弹窗（BR-ID-02、BR-ID-11） |
| privacy.withdraw.confirm.title / .body / .body_beta / .body_guest / .body_update | 隐私中心【撤回同意】的确认框 | 撤回同意｜撤回后本机会退出登录并进入基本模式，只能浏览。账号和数据不会删除；如需注销账号，请到「设置 → 账号与安全」申请 | 按钮【确认撤回】【取消】（键 privacy.withdraw.confirm.ok / .cancel），【取消】为主按钮、【确认撤回】为次按钮（负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §6）；规则见 BR-ID-13；用哪一句按这个先后定：从强更页进来的用 `.body_update`「撤回后，更新完要重新同意隐私政策才能使用完整功能。已登录的会退出登录，账号和数据不会删除」（那时进不了基本模式，也打不开设置）；没登录的用 `.body_guest`「撤回后本机会进入基本模式，只能浏览」；已登录的，公开版用 `.body`，没有注销入口的安装包用 `.body_beta`，去掉「；如需注销账号，…」半句，「账号和数据不会删除」照写（BR-ID-27 细则「内测包不显示注销入口」，2026-12-29，`docs/changes/20261229-去掉误导的设置说法.md`） |
| perm.push.card_hint / perm.push.cta | 待跟单卡里的通知说明行与按钮 | 开启通知，跟单成功、返利结算和提现到账时会及时提醒你｜开启通知 | 出现条件与时机见 BR-ID-13 细则「通知权限的申请时机」（功能对照 G-25；按功能对照 Q-21 默认 A，负责人 2026-10-06 确认）；不写「开启后才有返利」之类的话，不承诺通知的具体时限。card_hint 同时是通知权限的用途说明键：权限申请组件申请 push 时（含经桥方法申请）取这一句，不另设 perm.push.purpose（规划/03 §4.9 的映射） |
| perm.push.guide_bar | 「我的」页的通知引导条 | 通知没有开启，跟单和提现到账的消息可能收不到。去开启 | 可关闭；点击跳到系统里本 App 的通知设置（BR-ID-13 细则） |
| perm.push.denied_forever | 通知权限已被拒绝、系统不再询问时的引导 | 通知权限已关闭，可以在系统设置中开启 | 配【去设置】 |
| perm.photos.purpose | 保存图片前的用途说明 | 用于把商品海报、邀请海报保存到你的相册 | photos 类型的用途说明键（规划/03 §4.9 的映射）；只申请写入相册，不读取相册里的内容（BR-ID-13） |
| perm.btn.continue | iOS、鸿蒙权限说明页上的按钮 | 继续 | 点后立刻弹系统授权框；不写「允许」「同意」这类冒充系统选项的字样；Android 用顶部浮层，不需要这个按钮（规划/03 §4.9；2026-10-03 评审后补） |
| perm.photos.system_purpose | 写进系统权限声明的用途说明（iOS 的相册写入用途说明） | 用于把你选择保存的海报图片存入相册 | 构建时由生成器从 contracts/texts.default.json 写入工程，不随配置下发；与权限清单 specs/system-permissions.yaml 的条目一一对应（规划/03 §4.9，功能对照 G-28）。SDK 带进来、需要补用途说明的权限按同样方式加键，写这个 SDK 的真实用途 |
| perm.photos.denied_forever | 相册权限已被永久拒绝时的引导 | 没有相册权限，无法保存图片。可以在系统设置中开启 | 配【去设置】 |
| perm.go_settings | 权限引导里的按钮 | 去设置 | 跳到系统里本 App 的设置页 |
| perm.clipboard.purpose（2026-10-17，`docs/changes/20261017-剪贴板自动识别改版.md`；仅鸿蒙） | 鸿蒙申请剪贴板读取权限前的用途说明 | 用于在你回到 App 时自动读取剪贴板，识别复制的商品链接、口令或好友邀请码 | clipboard_read 类型的用途说明键（规划/03 §4.9 的映射）；只在本应用具备申请资格、首次满足自动读取门槛时由权限组件出这一屏，何时再出按 BR-ID-16 细则「系统拒绝的终态与降级入口」（另见 BR-ID-13 细则的鸿蒙例外）：这一屏标题借用表 C `settings.clipboard_auto`，按钮只有【继续】（`perm.btn.continue`），点关闭等于这一轮不申请（2026-12-08 改，改进稿第 3 批 X-48，`docs/changes/20261208-App界面第3批回写.md`；原写「用户已在用途弹层点【开启】后出现一次」，用途弹层 2026-10-30 已停用、功能默认开启）；不写「不会弹系统提示」之类的承诺 |
| perm.clipboard.denied_forever（同上，仅鸿蒙） | 剪贴板读取权限已被拒绝、系统不再询问时的引导 | 没有剪贴板读取权限，回到 App 时不能自动识别；可以用粘贴按钮，或在系统设置中开启 | 配【去设置】（perm.go_settings）；手动粘贴入口照常（BR-ID-16） |
| perm.clipboard.system_purpose（同上，仅鸿蒙） | 写进鸿蒙模块配置的剪贴板读取权限用途说明 | 用于在你回到应用时读取剪贴板，识别复制的商品链接、口令或好友邀请码 | 构建时由生成器从 contracts/texts.default.json 写入工程，只在本应用具备申请资格、权限清单登记了该项后才存在（规划/03 §4.9；BR-ID-13 细则鸿蒙例外）；与权限清单条目一一对应 |
| perm.vibrate.system_purpose（2026-11-09，编排裁定 D10-1160；仅鸿蒙） | 写进鸿蒙模块配置的震动权限用途说明 | 用于操作时的轻微震动反馈 | 构建时由生成器从 contracts/texts.default.json 写入工程，与权限清单 specs/system-permissions.yaml 的条目一一对应（规划/03 §4.9）；该权限是系统授权、不弹窗，所以没有申请前的用途说明键和永久拒绝引导键，也不列入隐私中心「系统权限」一节（BR-ID-13 细则） |
| privacy.system_permissions.title / .hint | 隐私中心「系统权限」一节的标题与说明 | 系统权限｜以下是本 App 会用到的系统权限 | 没有条目时标题和说明都不显示；条目只列本端实际会申请的权限，来自权限清单（BR-ID-13 细则「隐私中心的系统权限一节」，2026-10-03 功能对照 G-86，下同） |
| privacy.system_permissions.status.granted / .denied / .not_asked | 每条权限的当前状态 | 已允许｜未允许｜未申请 | 只查状态，不触发申请；点条目跳系统设置（用 perm.go_settings 的同一个跳转）；iOS 上「未申请」的不能点（BR-ID-13 细则） |
| clipboard.consent.title / .body（2026-10-30 停用：BR-ID-16 改默认开启、不再弹首次用途说明；键保留不用。原 2026-10-17，`docs/changes/20261017-剪贴板自动识别改版.md`；键名与用途由本表定，占位措辞由法务定稿） | 剪贴板自动识别的首次用途说明弹层（三端） | 要点（BR-ID-16 细则「首次用途说明弹层」）：开启后回到可用页面时会读取剪贴板、在这台设备上提取商品链接或口令与好友邀请码；商品候选提交到凑狸的服务查询商品和优惠，邀请码只在用户确认后才绑定；系统支持并允许时才自动识别，不支持或未允许的设备上用粘贴入口；可随时在设置关闭。占位措辞：开启回到 App 自动查返利？｜开启后，回到可用页面时会读取剪贴板，在这台设备上提取商品链接、口令或好友邀请码：商品会提交到凑狸的服务查询优惠，邀请码要你确认后才绑定。系统支持并允许时才会自动识别，否则可以用粘贴入口；可以随时在设置里关闭 | 出现时机、同意版本的记录与读取门槛只按 BR-ID-16；读取前不得写「检测到商品」之类的断言；不承诺所有设备都能自动识别或都不弹系统提示；邀请码用途与 06 Q-F1 的披露一致 |
| clipboard.consent.enable / .not_now（2026-10-30 停用，同上） | 同一弹层的按钮 | 开启｜暂不开启 | 【开启】才写功能同意版本与开关开启；【暂不开启】只是不启用自动读取，手动粘贴按 BR-ID-16 执行；不写「允许」「同意」这类冒充系统选项的字样 |
| AI 助手单独同意弹窗各键（2026-11-12，编排裁定 D10-1315，`docs/changes/20261112-裁定回写第八批.md`；只建指针：键名与正文在法务定稿时一并登记，这一行不定键名、不写句子） | AI 助手首次进入的单独同意弹窗（`AgentConsent`，BR-ID-14）：标题、说明各行、勾选句、【同意并使用】【暂不使用】，拒绝后的说明与【重新同意】，同意没有保存成功时的提示 | 要点：必须写明的内容见 BR-ID-14（对话内容和搜索词发给谁、对话日志保存期限）与 BR-AI-14 细则（提示不要输入他人姓名、地址等个人信息）；保存期限的天数取 BR-ID-30，不在文案里写死；全文由法务提供（规划/06 Q-F3）。本行不给占位措辞 | 安卓、鸿蒙现在用本地草稿表里的 12 个草稿键（`agent.draft.consent.*`），法务定稿前沿用，不得用于提审与公开版本；定稿后在本行登记键名与句子，再入契约字典、三端改读；弹窗的出现条件与同意版本只按 BR-ID-14、BR-AI-13 |
| 设置页撤回 AI 服务同意各键（同上，只建指针） | 设置页【撤回 AI 服务同意】：入口名、确认弹窗的标题与正文、两个按钮、撤回后的提示 | 要点：入口名照 BR-AI-13 细则的叫法；确认弹窗要说清的撤回后果以 BR-AI-13 为准，不写留存天数（BR-ID-30）；正文随同意文本一并由法务定稿（规划/06 Q-F3）。本行不给占位措辞 | 安卓、鸿蒙现在用本地草稿表里的 6 个草稿键（`agent.draft.withdraw.*`），法务定稿前沿用，不得用于提审与公开版本；定稿后在本行登记键名与句子 |

- 包内默认必须齐全：首启弹窗在同意之前显示，那时不能依赖网络。
- 改这些键的文案按协议类内容管理：后台归 `content.agreement` 权限点（规划/04 §11.2），保存时填法务确认人并写审计；只有普通配置权限的账号改不了。这一归属是代理补全的默认假设，负责人 2026-10-06 确认（规划/06「功能对照待确认」）。表 C 的 `real_name.consent.*`（实名认证前的单独同意弹层，`.body` 待法务）同按本条管理，归 `content.agreement`（编排裁定 D10-204，2026-10-23，代理补全的默认，与隐私权限文案同类）。
- 文案同样过 BR-TEXT-13 校验；系统权限怎样申请、被拒后怎样处理见 BR-ID-13 与 规划/03 §4.9，本表只管文案。

**表 E · 客服代办核验文案**（**已作废**：负责人 2026-10-05 取消客服核验流程，BR-ID-41 作废，docs/changes/20261005-分享赚与范围调整.md §2；下列键与模板 `CS_VERIFY_REQUEST` 不进 `contracts/texts.default.json` 与 notify-templates，键名不复用；以下仅作历史保留）（2026-10-04，docs/changes/20261004-审查闭环决定.md §1；本表先登记键名与用途，文案取值待设计稿定稿后回填；规则只在 BR-ID-41，本表只管文案。键名是代理补全的默认，待负责人确认）

| 键 | 用在哪里 | 要点 | 说明 |
| --- | --- | --- | --- |
| 站内信模板 CS_VERIFY_REQUEST 的标题与正文 | 客服发起核验后发给用户的站内信与推送 | 要点：客服正在为你办理某项事务，请在 App 里确认是不是你本人申请的；不出现验证码 | 文案取值待设计稿定稿后回填；事项名取下一行 |
| cs_verify.action.realname_fix / .phone_change / .data_export | 确认页与站内信里的事项名 | 实名更正、更换手机号、导出个人信息副本 | 文案取值待设计稿定稿后回填 |
| cs_verify.title / .body | 确认页标题与说明 | 要点：说明事项与发起时间；如果你没有联系过客服，请点【不是我】 | 文案取值待设计稿定稿后回填 |
| cs_verify.no_code_notice | 确认页常驻提示 | 要点：客服不会向你索要验证码或密码 | 必须显示（BR-ID-41）；文案取值待设计稿定稿后回填 |
| cs_verify.btn.confirm / .reject | 确认页按钮 | 【确认】【不是我】（「不是我」为负责人认可的叫法） | 文案取值待设计稿定稿后回填 |
| cs_verify.result.passed / .rejected / .expired / .cancelled | 确认后或打开已结束的请求时的结果提示 | 已确认；已拒绝；请求已过期，如需办理请重新联系客服；客服已取消该请求 | 文案取值待设计稿定稿后回填 |

- 包内默认必须齐全（确认页可能在弱网下打开）；文案过 BR-TEXT-13 校验；不属资金术语键（BR-TEXT-12 细则），按普通配置管理。
- 后台的发起页与人工核对页的界面文案不进本表（后台不走用户字典）。

例：京东转链开关关闭（原因 maintenance）→ 接口返回 50301、data.reason=maintenance → Toast「京东维护中，请稍后再试」，卡片按钮变灰显示「稍后再试」。拼多多因备案互斥或权限未批保持关闭（原因 not_launched）→ 50301、data.reason=not_launched → 不弹 Toast，卡片按钮置灰显示「拼多多返利即将开放」。trace_id 以 …c3d4e5 结尾 → 显示「（c3d4e5）」；trace_id=abc → 显示「（abc）」。30416 且 data.amount_fen=500 →「账户有待抵扣金额 ¥5，抵扣回正后才能注销」。30303 reason=below_min、rules 返回最低 100 分 →「单笔最低提现 ¥1」；rules 未返回该值 →「提现金额低于单笔最低金额」。

- 50301 的 data.reason（新增，默认处理，代理自定：00 §9，BR-TEXT-14 决策人为代理可自定）：maintenance = 维护或熔断（运营临时关闭、转链熔断）；not_launched = 该平台权限未批、验证未通过或备案互斥等尚未放量的关闭。服务端按配置 convert.off_reason.&lt;platform> ∈ {maintenance, not_launched}（新增，未配置时按 not_launched，与 04 §10 features.platform_status 同源；2026-11-09 编排裁定 D10-1145）填写，熔断触发的关闭一律 maintenance；50301 仍只用于该平台转链暂停（convert.enabled.&lt;platform> 关闭，或转链依赖的站长授权失效，BR-ID-24；含义见 13 §13.11，BR-PRICE-13）。需同步：13 §13.11 与 规划/04 §7 的 50301 行加 data.reason，04 §10.2 加 convert.off_reason.&lt;platform>，10 AC-S1-28-PDD 断言 reason=not_launched 与「即将开放」文案（AC-S1-15 保持 maintenance）；四处都已同步（2026-12-22 核对）。
- 文案来源一律为字典 error.&lt;code> / error.&lt;code>.&lt;reason>（BR-TEXT-12）；13 §13.11「客户端动作」列中「显示服务端 msg」的码，文案同样取本表 error.&lt;code>，该列已改为引用 BR-TEXT-14 `error.<code>`（2026-12-22 核对）。服务端返回的 msg 由同一份 contracts/texts.default.json 生成，与包内默认一致，只在客户端没有该键时显示。
- 规则正文中已写的提示句（BR-ID-17 的 30104、30153，BR-PRICE-13 的 50303 按钮，BR-PROD-05 的 30143 等）以本表为文案唯一维护处，措辞不一致时以本表为准，来源条目只保留判定与动作。

- risk_msg 字典后台可编辑，保存过 BR-TEXT-13 校验，不得写风控规则细节。
- 表 A～C 里哪些键属资金术语只看 BR-TEXT-12 细则「资金术语键」的清单（如 `error.302`、`error.303` 两个前缀，`error.30103`、`error.30121`、`error.30151`、`error.30153`、`error.44001` 与 `risk_msg.`、`error.50301.not_launched`），改这些键须有 `content.fund_terms`，经字典编辑、导入、整体更新或批量修改都一样（第 2 轮评审后补）。
- 错误码编号以 08 §13.11 为准（04 §7 与之逐行一致）；后端功能规划 30201–30209 的映射见 BR-WDR-03 细则（非逐号对应，如 30206→30307、30207→30303）。
- 30142 原行「这个券已领完｜展示当前价」已删除：码值废弃后不回收、不复用；客户端收到 30142（旧版本服务端）按表 A「表外码」行处理（显示服务端 msg）。
- 44001 在本表只指风控拦截；更换手机号开关关闭改用 30414（BR-ID-06），不走 risk_msg。
- 30152 随取消用户自助换绑废弃（拍板第二批 §8 ADD-01），原行「暂不能换绑，{available_at} 后可再次换绑」已删除；客户端收到 30152（旧版本服务端）按表 A「表外码」行处理。
- 外跳与未安装降级（G-04）：路径（平台 × 端 × 已装/未装的首选与降级）以 BR-ATTR-27 为准，本表只维护按钮与提示文案；每条路径在对应 CAP-\*-11 验证通过前是条件项，不得对外承诺；只有点击时才外跳（BR-ATTR-21）。「淘宝未安装」原文案「口令已复制，打开淘宝即可领券」已取代（09 A-27：未安装时该提示无法继续）；CAP-TB-11 证实 H5 下单保留归因时改为系统浏览器打开 H5，不出该提示。默认处理，负责人 2026-09-30 确认（规划/10 §6.1 G-04）。
- 待跟单卡（G-05）：显示与消失条件只按 BR-ATTR-21，找回入口出现条件只按 BR-ATTR-17，本表不复述时长；CAP-\*-07 实测前同步延迟不写具体分钟数。默认处理，待运营（BR-ATTR-21 决策人）确认。
- 平台能力降级文案（G-06，代理已定）：platform_coming_soon、platform_no_rebate、claim_required、no_rebate_hint 沿用 规划/09 CAP-TB-05、CAP-TB-07、CAP-JD-05、CAP-MT-05「不支持时怎么办」列原措辞；pdd.parse_failed、rebate_amount_unknown、spec_min_price_note 取自 CAP-PDD-01 降级列，其中「多规格商品显示最低规格价，以拼多多下单页所选规格为准」统一为 BR-PROD-04 写法「规格以下单页为准」+「¥x 起」。只换维护位置；09 该列只描述行为，以键名引用本表（09 CAP-PDD-01 降级列已改引用这三个键，2026-12-22 核对）。platform_coming_soon 只由 50301 data.reason=not_launched 触发（见上）。
- rebate_amount_unknown（已确认，拍板第二批 TRADE-08：启用「可返利，金额以订单为准」，经 links/open 转链带用户参数，不显示金额）：卡片状态「可返利但金额未知」对应 rebate_basis=amount_unknown（rebate_min_fen、rebate_max_fen 为 null）；本表只维护文案，判定条件只在 BR-PRICE-08 维护。已同步：04 §8.3 rebate_basis 取值加 amount_unknown，BR-PRICE-08 补判定条件（如 CAP-PDD-01 拿不到 goods_sign、经 zs.unit.url.gen 转链成功），BR-PRICE-21 三态补该取值的归属。
- pdd.parse_failed（TRADE-07）：与 30132 / AC-S1-08 统一为「报错 + 用商品名搜索」，京东无权限、拼多多识别失败都不自动列候选卡；原写「按 CAP-PDD-01 用文案标题检索并列出候选卡」作废。
- 购买按钮文案按 BR-TEXT-12 细则（TRADE-21）；本表各错误码动作中的「仍去购买（无返利）」只用于错误弹窗次按钮。
- 剪贴板（原 G-20，2026-10-17 作废）：读取时机、门槛、三端方式与降级只按 BR-ID-16；本表只维护 clipboard.prompt（保留不用）、clipboard.invite_prompt 与 clipboard.paste_hint（不带后缀的 2026-12-08 起保留不用，D-29）的文案，用途说明弹层的键在表 D。
- 获取验证码被限流时的等待显示（2026-11-23，编排裁定 D10-2767、D10-2773；三端同一口径，用在登录手机号页的【获取验证码】、验证码页的【重新获取】、绑手机页的重发三处；代理补全的默认）：
  - 剩余等待取 42901 的 `Retry-After`（BR-ID-05），每秒重算；剩余 ≤ 60 秒按秒显示，60 秒 < 剩余 < 60 分钟按分钟显示，剩余 ≥ 60 分钟按小时显示；分钟、小时向上取整（剩 61 秒显示「2 分钟后」），不让用户提前点了又被拒。
  - 按钮文字：手机号页用 `login.get_code.wait`、`.wait_min`、`.wait_hour`；验证码页与绑手机页用 `login.code.countdown`、`.countdown_min`、`.countdown_hour`（表 C）。
  - 提示方式：不弹 2 秒轻提示；输入框下常驻红字 `error.42901`，出现时读屏播报一次；等待走完时红字消失、按钮恢复可点，读屏播报一次 `login.code.can_resend`。
  - 契约键已补（CT-26zr #653，2026-11-24），三端改读前的过渡：剩余 ≤ 60 秒三处都用 `login.code.countdown`；超过 60 秒时按钮保持禁用、显示原来的按钮文字（不显示秒数），只靠常驻红字 `error.42901` 说明，不出现「86400 秒后」这类长数字。
  - 本次不做：日限额（次日 00:00 释放）改说「今天的获取次数已用完」，要等服务端在 42901 里带上限额类型。
- 通用状态键（2026-11-06，设计标准整改 DSX-01）：状态目录 `specs/ui-states.yaml`（UI-STATES）各状态行的文案键只取本条表 A～C，对应如下——首次加载 `state.loading`（骨架读屏）；加载失败 `state.load_failed.title` + 说明句（有错误码取 error.&lt;code>[.&lt;reason>]，没有错误码取 `state.load_failed.desc`）+ `state.retry`；读请求超时 `state.load_failed.title` + `state.timeout` + `state.retry`；断网无缓存 `net.unavailable` / `net.unavailable.desc` + `state.retry`；有缓存的页面（规划/03 §4.2：订单、钱包）请求失败时显示旧数据并附 `net.stale_data`；写请求结果未知按表 C `state.timeout` 一行（四个敏感操作走 `pending_confirm.*`，购买 `buy.timeout`，登录流程 `login.network_retry`）；金额缺失按 BR-TEXT-10 细则「金额缺失」与 `state.value_missing.a11y`；空态 `state.empty.default` 或场景空态键；页面维护 `web_page.maintenance`，平台维护 error.50301 及表 B 子键；强更 error.10405（`ForceUpdate`）。`contracts/texts.default.json` 收录的 state.\* 键与取值须与表 C 一致；三端各模块的 `*.load_failed`、`*.network_error`、`*.loading`、`*.retry` 草稿键随 FU-DS 删去，改取上述键，不再自拟。

2026-10-03 功能对照补缺第 1 批新增（代理按 13 §13.11 的分配规则取号，已同步 13 §13.11 与 规划/04 §7）：20004「第三方授权凭证无效」、50305「第三方登录服务暂不可用」，子键 20004.identity_mismatch、30104.credential_invalid；表 C 新增的文案为代理起草的默认措辞，可在字典中改，不改用途。

2026-10-03 功能对照补缺第 3 批新增（docs/changes/20261003-功能对照补缺.md「第 3 批」；代理按 13 §13.11 的分配规则取号，已同步 13 §13.11 与 规划/04 §7）：10405「客户端版本低于最低支持版本」（功能对照 G-24）。表 C 新增未安装微信时登录、分享、客服的三个文案键与客服提示里的两个按钮键（功能对照 G-31）、更新提示的两个按钮键（功能对照 G-24），为代理起草的默认措辞，可在字典中改，不改用途。新增表 D「隐私与权限文案」（功能对照 G-26），键名与用途已定，文案由法务定稿（规划/06 Q-F14）。第 2 轮评审后表 C 加强更页的三个次要入口键（app_update.privacy_policy、app_update.delete_account、app_update.cancel_deletion），为代理起草的默认措辞，可在字典中改，不改用途。第 3 轮评审后表 B 加子键 10403.h5_read_only、10405.no_account（没有新增码，已同步 13 §13.11 与 规划/04 §7），同样是代理起草的默认措辞。

2026-10-06 后台登录错误码新增（CT-02f 前置；代理按 13 §13.11 的分配规则取号，已同步 13 §13.11 与 规划/04 §7）：10008「后台账号或密码不正确」、10009「后台账号已锁定」，子键 10001.login_ticket_expired、10003.verify_phone_missing、20002.totp_invalid、20002.totp_bind_invalid、10403.admin_ip_not_allowed、10403.admin_permission_denied；10003 文案改为不限定验证方式（Codex 评审后改）。20002.totp_bind_invalid、10403.admin_ip_not_allowed 照设计稿原文，其余为代理补全的默认措辞，待负责人确认，可在字典中改，不改用途。

按 C-03 默认处理，代理自定（00 §9）。新增码 30415、50304 与 20001.nickname_sensitive、30411.mergeable 子键（2026-10-01 拍板第二批 OPS-13、TRADE-12、OPS-04），以及 30416（§8 ADD-07）与 30101 / 30102 的 auth_unavailable 子键（§8 ADD-02；文案与按钮按 §8 ADD-08 改为「淘宝暂时无法下单，请稍后再试」、只给【知道了】）已同步 13 §13.11 与 规划/04 §7；码号与枚举改名（admin_unbind → admin_disable 等）由代理自定，负责人 2026-10-01 接受。

同步落点（第 4 批金额按钮、布局切换暂用键）　规划 03 §10.2、§10.5，`design/specs/app-search.md` §2、§3（已同步 2026-12-16）。

#### BR-TEXT-15 细则 · 淘礼金卡片如实话术

**范围（D7）**：首版保留判定 3′（素材 unknown）、4 中的 unknown 无返利分支及 6（未接入 / 关闭）；判定 1、2、3、5 与判定 4 的 C 类部分留待后续接入且对应能力验证后启用。2026-11-05 起首版分支的按钮按 BR-TEXT-12 细则「购买按钮」取，判定 4 的 unknown 无返利分支按 BR-PRICE-08「无返利不出卡」只提示、不出卡（docs/changes/20261105-商品详情v3定稿.md）。未接入、查询失败或口令失效均不能单独证明“已领完”。

- 状态：待验证
- 默认值：能力未验证前所有素材淘礼金按 unknown 展示（无标签、按钮按 BR-TEXT-12 细则「购买按钮」取（2026-11-05 前为「去购买」）、「可能领不到」；无返利时不出卡、只提示，BR-PRICE-08）；A/B/C 区分文案在后续纳入接入范围且 规划/09 淘宝项有接口样例后启用；素材淘礼金一律转链，不提供「复制原口令」（D20，负责人 2026-09-30 确认）。
- 决策人：负责人
- 依赖平台能力：素材淘礼金 A/B/C 判定依赖淘宝口令解析能否返回淘礼金创建方；B 类（brand_open）经我方推广位下单能否同时领到淘礼金并归因给我方；我方池淘礼金依赖淘礼金创建权限与剩余份数查询接口（均为 规划/09 淘宝项，待实测）
- 取代：
  - 本条原写「「复制原口令（领淘礼金、无返利）」按钮由后台开关 tlj.copy_original_tpwd.enabled 控制，默认关（修订① D8，默认假设，负责人确认）」及未决问题中「D20 待确认」的表述（2026-09-30 按 D20 负责人决定取代：不提供复制原口令，一律转链）
- 来源：规划/01 §1、§5 J2；规划/04 §2.5 tlj_kind、§8.3；PRD v2.1 §10.6、§10.6.1、§10.11；PRD修订_双品牌与Agent找货 3.6、3.6.1；规划/00 D20；docs/changes/20260930-拍板第一批.md §3（D20 行）；docs/changes/20261001-拍板第二批.md（AI-01：首版不接入淘礼金，只提示「暂无淘礼金活动」，保留扩展位置）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

| 判定 | 标签 | 按钮 | 说明文案 |
| --- | --- | --- | --- |
| 1 我方池淘礼金 | 淘礼金 | 领 {amount}淘礼金 | 剩余 {remain} 份（查询失败不显示） |
| 2 素材 A（ours）/ B（brand_open），验证通过后启用 | 淘礼金 | 领淘礼金并购买 | — |
| 3 素材 C（third_party），验证通过后启用 | 无 | 按 BR-TEXT-12 细则「购买按钮」取 cta（rebate_basis=normal 且单一金额时为 `btn.buy.rebate`「购买预估返 {amount}」） | 这条素材里的淘礼金是第三方发的，通过本 App 购买领不到它 |
| 3′ unknown（验证前所有素材） | 无 | 同判定 3 | 这条素材里的淘礼金通过本 App 购买可能领不到 |
| 4 unknown 且无返利（首版在用） | — | — | 不出卡、不出购买按钮，按 BR-PRICE-08「无返利不出卡」只出 `no_rebate.notice`「这件商品暂无返利」与【搜相似商品】；不提淘礼金，不显示素材参考价 |
| 4 C 且无返利（后续接入） | — | — | 随 D7 后续接入时按 BR-PRICE-08「无返利不出卡」同一原则定 |
| 5 可靠接口已确认领完（remain=0；后续接入） | 无 | — | 这个淘礼金已领完，以下是同款有券商品 |
| 6 池内无结果或 tlj.enabled=off | 无 | — | 只出 notice agent.notice.tlj_none「暂无淘礼金活动」，不出替代商品卡（BR-AI-17，C-24 默认，已确认） |

- 2026-11-05 改（docs/changes/20261105-商品详情v3定稿.md §8.1 第 15 条）：判定 3、3′ 的按钮原为「去购买」，说明原带后半句「；本 App 预估返 {rebate}」。按钮改为按 BR-TEXT-12 取以后，说明句去掉与按钮金额重复的后半句，返利金额只在按钮（与卡上返利标签）出现（代理补全的默认；Jev 判断：删去 0.97、保留 0.03，置信 0.94）。判定 4 原为一行「C / unknown 且无返利｜无｜去购买｜同上前半句；该商品暂无返利」，现拆为两行：unknown 首版在用，按负责人 2026-11-05「无返利的商品不会出现在 APP 上」不出卡，提示里不提淘礼金——本 App 不给这件商品购买入口，「通过本 App 购买可能领不到」已没有对应的动作（代理补全的默认；Jev 判断：不提 0.95、追加说明 0.05，置信 0.90）；C 类随 D7 后续接入。
- 判定 6（C-24）：按 BR-AI-17（已确认），本条只维护 agent.notice.tlj_none 的文案；按 C-24 默认处理，已由负责人确认 2026-09-30。若负责人改为「继续出有券商品」，只改本条判定 6 与 Agent 编排。
- D20 结论（负责人 2026-09-30，变更记录 §3 D20 行；即修订① D8，与 规划/00 D8 分销决策编号冲突，已在 00 登记为 D20）：第三方（C 类，tlj_kind=third_party）淘礼金素材一律转链，不提供「复制原口令（领淘礼金、无返利）」按钮，也不设控制该按钮的后台开关（原 tlj.copy_original_tpwd.enabled 不再建立）；unknown 素材同样只转链。负责人预期转链后淘礼金参数保留（用户经我方转链下单仍能领到该淘礼金），该预期待 06 Q-G3、CAP-TB-09 实测确认；**实测前话术不变**，判定 3、3′ 仍按上表如实告知「领不到 / 可能领不到」，不得写成能领到（判定 4 的 unknown 无返利分支 2026-11-05 起不出卡、不提淘礼金）。
- 待验证后续（D20）：若 CAP-TB-09 实测证实转链后仍保留第三方淘礼金（且订单归我方、返利可计），判定 3 的话术（「通过本 App 购买领不到它」）需改写，判定 3′、4 与 C 类的标签、按钮一并复核；改写走 00 §8 变更流程，并登记到 15 待验证汇总。实测证实不保留时维持现话术。

例：验证前，用户粘贴含 5 元淘礼金的素材，商品预估返 180 分 → 卡片无淘礼金标签，说明「这条素材里的淘礼金通过本 App 购买可能领不到」，按钮「购买预估返 ¥1.8」（2026-11-05 起；原说明带「；本 App 预估返 ¥1.8」、按钮「去购买」）；同一素材的商品佣金为 0 → 不出卡，只提示「这件商品暂无返利」与【搜相似商品】，不提淘礼金。我方池淘礼金面额 550 分、剩余查询超时 → 按钮「领 5.5 元淘礼金」，不显示剩余份数。

需同步修改的规划文档（2026-09-30 D20；2026-12-22 核对：08 §15 与 规划/10 已同步；09 CAP-TB-09 步骤 3 会截图看淘礼金还在不在，通过标准还没补这一条）：08 §15 待验证汇总登记「D20 转链后是否保留第三方淘礼金 → 判定 3 话术改写」（依赖 CAP-TB-09、06 Q-G3）；规划/09 2_TB CAP-TB-09 通过标准补「第三方淘礼金素材经我方转链后淘礼金是否保留」；规划/10 AC-S1-38-TB、AC-S1-53-TB 补「卡片不出现复制原口令按钮」断言；规划/00 D20 已写明结论，不需改。

#### BR-TEXT-16 细则 · AI 生成内容标识

- 状态：已确认（拍板第二批 AI-24：标识按本条统一；AI-22：助手名称与口吻；AI-06：登记前只对内部测试名单开放。标识的法定措辞若法务另有意见，按 00 §8 改本条）
- 默认值：标识两处统一为「内容由 AI 生成，仅供参考」，由同一配置下发；text.delta 出站过滤按 BR-AI-06；登记前 model_label「内测模型」、filing_text 为空、入口只对内部测试名单开放；助手名称「凑狸 AI 助手」。理由：规划/03 §10.2 与 04 §8.2 措辞不同；D16 与 F-PRIV-07 要求登记前不对公众开放并公示登记编号。
- 决策人：法务
- 依赖平台能力：无
- 取代：
  - 规划/04 §8.2：「meta.ai_label「内容由 AI 生成」」
  - 规划/03 §10.2：「AiLabel「内容由 AI 生成，仅供参考」（两处并存）」
  - 规划/01 F-PRIV-07：「每条回复「内容由 AI 生成」（措辞改取 texts.ai_label）」
  - 08 BR-ID-15 原文：「显式展示「内容由 AI 生成」…登记编号（取配置 agent.filing_no）」（文案与配置键统一到本条；BR-ID-15 只保留合规义务）
  - 08 BR-AI-06 细则原写：「meta.ai_label 固定为“内容由 AI 生成”」（拍板第二批 AI-24 按本条统一）
  - 规划/01 Tab 名称「AI 助手」作为助手名称的写法（AI-22：助手名称为「凑狸 AI 助手」）
- 来源：规划/03 §10.2、§7.5；规划/04 §8.2；规划/00 D16；规划/01 F-PRIV-07；PRD v2.1 §10.13；docs/changes/20261001-拍板第二批.md（AI-06、AI-22、AI-24）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 例：meta = {ai_label: 「内容由 AI 生成，仅供参考」}；用户搜「伊利纯牛奶 250ml」→ tool.status display_text 为「正在搜索淘宝」，不是「正在搜索伊利纯牛奶 250ml」。
- 出站过滤（G-15，代理已定）：只按 BR-AI-06（已确认）——金额类命中替换为「见卡片」（相邻合并）；URL、scheme、口令、短链删除命中的连续非空白串；trace 记 output_filtered=true 与命中类型。本条不另定过滤规则与埋点，只维护 AI 标识与公示文案。
- model_label：登记前显示「内测模型」，登记后取登记名称，不写供应商品牌宣传语。
- 助手名称（AI-22）：Agent 页顶标题、AgentConsent 说明与固定话术中的自称统一取 texts.agent.name「凑狸 AI 助手」；底部 Tab 标签是否用简称由 规划/01 页面清单定，文字仍从字典取（01 已写，2026-12-22 核对）。
- AgentConsent 单独同意（F-PRIV-07）未完成时不展示对话。
- PlatformBadge 仅作来源说明（文字 + 小图标；标题前的实底文字标签只有文字，2026-11-05，规划/03 §10.2），不作品牌宣传。
- 标识的法定要求（显式标识位置与措辞）以法务意见为准。

#### BR-TEXT-17 细则 · 广告推广标识

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2；范围按拍板第二批 OPS-24 细化）
- 默认值：法务定性前：首页商品池卡、活动 Banner 与分享海报显示「推广」，联盟信息流、搜索自然结果与 Agent 相关性卡片不显示；客户端实现「非 null 即展示」。理由：《互联网广告管理办法》要求付费推广内容可识别，定性前应保守；字段已在 规划/04 §8.3 预留，开关在服务端。
- 决策人：法务
- 依赖平台能力：规则主体不依赖平台；细则「联盟物料频道」的白名单要等 规划/09 CAP-TB-10、CAP-JD-10、CAP-PDD-10 逐个记录各频道的排序依据后才能填全（2026-10-03）
- 取代：本条原范围「首页运营位（运营手选、商家付费或置顶）与分享海报」（信息流、Banner 未写；拍板第二批 OPS-24 定为商品池卡与活动 Banner 标推广、联盟信息流不标）
- 来源：规划/04 §8.3；规划/00 D3；PRD v2.1 §10.13、§15；规划/03 §7（首页卡片注册表）；docs/changes/20261001-拍板第二批.md（OPS-24）；docs/changes/20261003-功能对照补缺.md「第 3 批」（功能对照 G-34）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 待定内容：标识措辞（「广告」/「推广」）、范围（首页运营位、搜索结果、Agent 卡片、分享海报）、是否按付费置顶与自然结果区分。
- ad_label 下发规则只在本条维护；Agent 卡片的佣金披露文案与“付费位不得参与 Agent 排序”见 BR-AI-10。
- 法务结论是 W8 公开上架（规划/00 D3）前的阻塞项，需在 W5 白名单内测前给出。
- 例：默认阶段，服务端对首页商品池卡片与活动 Banner 返回 ad_label=「推广」，首页联盟物料信息流与搜索结果返回 null；法务若定为首页运营位用「广告」→ 只改服务端配置，不发版。
- **联盟物料频道**（2026-10-03，功能对照 G-34；按功能对照 Q-27 默认 A 写，负责人 2026-10-06 确认，规划/06「功能对照待确认」；docs/changes/20261003-功能对照补缺.md「第 3 批」）：联盟物料信息流不标「推广」，前提是它的排序与平台能拿多少佣金无关。
  - 适用范围：首页 `feed_infinite`、`product_scroll`、`product_grid` 的 `union_material` 数据源；P1 的榜单页、品牌页立项时同样适用。
  - 可选频道：只用按销量、热度或「猜你喜欢」这类方式排序的频道。可选频道登记在频道白名单 `specs/material-channels.yaml`（平台、频道标识、排序依据、是否可选）；后台的数据源选项只列白名单内可选的频道，服务端保存首页配置时再校验一次，不在白名单的返回 20001。
  - 取数时再查一次：服务端每次为数据源取物料之前都核对白名单，频道不在白名单或已标为不可选的，不取这个数据源，对应区块按没有数据处理（首页的空态与兜底规则不变）并告警。白名单变更时，后台列出仍引用被移出频道的已发布配置，由运营改配置；保存时的校验管不到之后的白名单变更，所以取数时这一道不能省。
  - 不进白名单：平台文档写明按佣金或收益排序、或带佣金权重的频道与排序参数（各平台的高佣榜、收益榜一类）。排序依据说不清的频道，在 规划/09 CAP-TB-10、CAP-JD-10、CAP-PDD-10 逐个记下「是否含佣金权重」之前也不进白名单。
  - 本系统在物料的合并与混排层不加佣金或返利权重（Agent 的同类要求见 BR-AI-09）。
  - 热销榜页的名次按所选频道接口返回的顺序，本系统不重排（负责人 2026-10-05 确认，docs/changes/20261004-设计方向第三轮.md §7 A）；无返利商品按 BR-PRICE-08 过滤，被过滤的名次空缺、其余沿用频道原位次，写法只在该条（2026-11-05）。
  - 确实要用按佣金排序的频道时：须负责人决定（功能对照 Q-27 改选 B，或逐个频道放行）；放行的数据源，其卡片一律下发 ad_label=「推广」，并在模块标题处说明排序依据，说明文案由法务定稿后写入本条。在此之前白名单里没有这类频道，后台选不到。
  - 用户侧文案不出现「高佣」「收益榜」（BR-TEXT-13 细则「榜单类词」）。
  - 例：运营想在首页加一个按收益排序的榜单模块 → 后台频道下拉里没有这个频道，直接调后台接口保存也被拒（20001）；改选「实时热销」一类的频道 → 可以保存，卡片 ad_label=null。
  - 需同步修改的规划文档（2026-10-03）：规划/01 F-HOME-03；规划/03 §6.3；规划/04 §6.6；规划/07 §3 榜单页行；规划/09 CAP-TB-10、CAP-JD-10、CAP-PDD-10；规划/10 AC-S1-90（已同步 2026-10-03）。

#### BR-TEXT-18 细则 · 客服话术一致性

- 状态：默认假设
- 默认值：话术库引用字典 key、后台双列显示编码与用户文案、字典变更同发布更新话术、不向邀请人透露下级订单。理由：PRD v2.1 §10.6.1 只要求 OTHER_TLJ「客服话术同步更新」，未形成通用机制。
- 决策人：运营
- 依赖平台能力：无
- 取代：本条原写「客服不得承诺字典与 expected_credit_date 以外的入账或到账时间」及例「预计 10-17 入账」（2026-09-30 随 C-02、D11 月结口径改写）
- 来源：PRD v2.1 §10.6.1 第五步；规划/01 §5 J7 第 5 条、F-AGENT-06、F-AGENT-07；规划/06 Q-F4；README §1.2；docs/changes/20260930-拍板第一批.md §3（C-02、D11 行）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 话术库条目结构：{场景, 引用 dict key 列表, 标准回复模板, 可执行动作（重新授权 / 申诉 / 转财务；原列的「找回」2026-12-18 起停用，00 D14）}。
- 例：用户问「我的返利怎么还没到」，订单 (RECEIVED, WAITING)、display_status=WAITING、expected_credit_period=2026-11 → 标准回复「这笔订单已收货，预估返 ¥4.5，预计 11 月结算，结算后可在钱包提现」（2026-09-30 随 C-02、D11 改写，原「预计 10-17 入账」；同日按负责人补充改为预计结算月份，原「预计随淘宝 10 月联盟结算后入账」，变更记录 §10）。订单 display_status=INVALID、reason=OTHER_TLJ → 「下单时使用了其他推广者的淘礼金，订单归对方，这笔没有返利」。
- 例：邀请人问「我邀请的好友买了什么」→ 「为保护好友隐私，只能看到推广收益金额，看不到好友的订单」。
- 面向有返利经验用户的常见问题（2026-10-03，功能对照 G-65；D25：同时面向返利新用户与已有返利经验的用户）：帮助中心与客服话术库各放一组，措辞按本条引用字典键，不写死流水名称，不用「团队」「下线」「粉丝」等词（BR-INV-20），也不提其他 App：
  - 「为什么看不到我邀请的好友买了什么？」→ 为保护好友隐私，只显示好友带来的推广收益，不显示好友的订单、商品和下单时间（BR-INV-16）。
  - 「邀请带来的收益在哪里看？」→ 结算前计入钱包的「预估收益」合计，不逐笔列出；结算后在余额流水里逐笔显示，名称取 ledger_type.REFERRAL_CREDIT.name（间推开启时另有 ledger_type.REFERRAL_CREDIT.name_indirect），日期只到日（BR-INV-17、BR-TEXT-19）；收益看板上线后另可看本月、上月的合计（BR-FUND-25）。
  - 「订单里的「分享」是什么？」→ 别人通过你分享的商品链接下的单，收益记在你名下（预估推广收益 / 推广收益）；下单的人这单拿不到返利；你只看到商品、实付、件数、状态和脱敏订单号（BR-ATTR-10、BR-TEXT-02）。
- 例（2026-10-03，功能对照 G-37）：用户问「我一共拿到过多少返利」→「钱包不提供累计收益合计。已结算的每一笔都在余额流水里，可以按时间查看；提现成功的总额是钱包里的「已提现」」（收益看板上线后另加一句「本月、上月的已结算金额可以在收益看板看」，BR-FUND-25）。不说「到账收益」：「已到账」只指提现（BR-TEXT-01）。
- BLACKLIST 与 hold：客服后台可见内部原因，但对用户只说字典文案。BLACKLIST 在订单详情还有【去申诉】时，可以引导去点；hold 不能申诉（BR-ID-36），只说「入账核对中」，由客服跟进。
- 验收：抽取话术库全部条目跑禁用词扫描与 dict key 存在性校验。
- 话术库按 display_status（BR-FUND-17）建场景，不按单一 order_status；按 C-01 默认处理，已由负责人确认 2026-09-30。
- 例（提现对账，2026-10-03，功能对照 G-70）：用户问「提现显示已到账，支付宝里找不到这笔钱」→ 先按提现详情核对收款账号（脱敏）、到账金额 {net} 与到账时间，请用户在支付宝账单或银行流水里按金额和时间查找；查不到时客服拿提现详情里的「交易流水号」向通道核查（BR-WDR-25 细则「交易流水号」）。在 规划/09 CAP-X-06、CAP-X-14 核对之前，不对用户说「这个流水号能在支付宝账单里搜到」。

#### BR-TEXT-19 细则 · 余额流水用户文案

- 状态：默认假设
- 默认值：税费从冻结扣除，不单独成行，只作 WITHDRAW_PAID 汇总条目明细（BR-FUND-15，C-26 默认，待财务确认）；直推分佣流水不可跳转且不展示下级信息；无关联单据的调账显示说明。理由：与后端功能规划分录（税费借记冻结子账户）一致；J7 规定上级看不到下级订单。税务口径待 D12 税务师意见。
- 决策人：财务
- 依赖平台能力：无
- 取代：
  - PRD修订_后端功能规划 分录表：「TAX_WITHHELD 借 U_\*_FROZEN（映射为 规划/ 的 TAX_WITHHOLD，口径一致）」
  - 本条 2026-10-01 写法：站内信 BALANCE_ADJUSTED「你的{account_name}余额调减…」，{account_name} 取「自购返利账户」或「推广收益账户」（单一余额，拍板第二批 §8 ADD-06）
- 来源：规划/04 §2.4 流水类型、§3.2 withdrawals；规划/01 §5 J7 第 5 条、F-WDR-01；规划/00 D12；docs/changes/20261001-间推二级奖励.md（INDIRECT 名称）；PRD修订_后端功能规划 资金分录；docs/changes/20261001-拍板第二批.md（OPS-18、FUND-13）；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

| ledger_type | 名称 | 符号（可用余额视角） | 跳转 |
| --- | --- | --- | --- |
| REBATE_CREDIT | 自购返利入账 | + | 子订单 |
| SHARE_CREDIT | 分享收益入账 | + | share 子订单 |
| REFERRAL_CREDIT | 邀请分佣入账（显示「邀请好友订单」）；sub_type=INDIRECT 显示「好友推广奖励」（2026-10-01 负责人确认，key ledger_type.REFERRAL_CREDIT.name_indirect） | + | 不跳转 |
| CLAWBACK | 订单扣回（sub_type=PART_REFUND 时显示「部分退款扣回」） | - | 子订单；referrer 角色不跳转，第二行同 REFERRAL_CREDIT 写「邀请好友订单」（`ledger.line.referral`），不带订单尾号，日期只到日（2026-12-06 写明，App 界面二次改进稿余额流水画板） |
| SETTLE_ADJUST | 结算补差（只表示联盟结算额差异，sub_type SETTLE_DIFF / PRICE_COMPARE / PRICE_PROTECT；入账后部分退款不用此类型） | ± | 子订单；referrer 角色不跳转，第二行写法同上一行 CLAWBACK |
| WITHDRAW_FREEZE | 提现冻结 | - | 提现单 |
| WITHDRAW_FEE | 提现手续费 | 不单独成行（WITHDRAW_PAID 汇总条目明细） | 提现单 |
| TAX_WITHHOLD | 代扣个税 | 不单独成行（WITHDRAW_PAID 汇总条目明细） | 提现单 |
| WITHDRAW_PAID | 提现到账 | 0（列表显示「{net} 已转入{payout_channel_name}」，展开明细含申请额、代扣个税、手续费） | 提现单 |
| WITHDRAW_RETURN | 提现退回 | + | 提现单 |
| ADMIN_ADJUST | 按原因码取名称（见下方「ADMIN_ADJUST 原因码文案」；OTHER 为「人工调账」） | ± | 有关联单据时跳转，否则显示 hint；referrer 角色不跳转、不显示 hint，第二行同 REFERRAL_CREDIT 写「邀请好友订单」（`ledger.line.referral`），日期只到日 |
| BAD_DEBT_WRITEOFF | 负余额核销 | + | 显示 hint（ledger_type.BAD_DEBT_WRITEOFF.hint，BR-TEXT-14 表 C，2026-10-21 登记） |
| REWARD | sub_type=invite 显示「邀请奖励」，说明「邀请好友活动奖励」（key ledger_type.REWARD.name_invite、hint_invite；2026-10-19 随 BR-INV-24 补，代理起草的占位措辞，运营可改）；newbie、checkin 随 P1 再补 | + | 不跳转；邀请人与被邀请人看到同一名称，不显示对方昵称、订单或触发的商品（同 J7 隐私要求） |

例 1：提现 1000 分、无税费成功 → 「提现冻结 -¥10」「提现到账 ¥10 已转入支付宝」。
例 2：提现 1000 分、代扣 80 分成功 → 「提现冻结 -¥10」「提现到账 ¥9.2 已转入支付宝」（明细：申请 ¥10，代扣个税 ¥0.8，手续费 ¥0）。
例 3：驳回 → 「提现冻结 -¥10」「提现退回 +¥10」。
例 4：下级订单入账给上级 150 分 → 「邀请分佣入账｜邀请好友订单｜+¥1.5｜10-17」，不可点击。
例 4b（间推开关开启）：间推份额 61 分 → 「好友推广奖励｜邀请好友订单｜+¥0.61｜10-17」，不可点击，不显示层级或「二级」「间推」字样。名称与邀请奖励活动（REWARD sub_type=invite，BR-INV-24；2026-10-19 前写「P1 邀请奖励，BR-INV-22」）区分。
例 6（2026-10-19，邀请奖励活动）：好友首单入账后，邀请人与被邀请人的流水各出现一条「邀请奖励｜邀请好友活动奖励｜+¥10｜11-25」，不可点击。
例 5：自购订单入账 800 分后退 1 件（共 2 件）→ 流水「部分退款扣回｜-¥4」，点击跳转该子订单（BR-FUND-08）。

**ADMIN_ADJUST 原因码文案**（原因码含义与调账流程只在 BR-FUND-24 维护；文案为代理起草，负责人 2026-10-01 授权按推荐（拍板第二批 FUND-13），运营可改措辞，变量与含义不得改）

| sub_type | 名称 name_&lt;sub_type> | 说明 hint_&lt;sub_type> |
| --- | --- | --- |
| RESTORE | 订单恢复补发 | 订单经核实恢复，补发对应金额（referrer 角色的行不显示这句） |
| RECON_FIX | 结算核对更正 | 按联盟结算核对结果更正 |
| PAYOUT_RECOVERY | 重复到账追回 | 追回重复或异常到账的提现金额 |
| ACCOUNT_CLOSED | 注销放弃余额 | 注销时放弃的余额（注销后用户不可见，只供客服与对账） |
| OTHER | 人工调账 | 如有疑问请联系客服 |

站内信 BALANCE_ADJUSTED（只在调减时发送，只发站内信，category=service；注销用户不发，BR-FUND-24 ⑦⑧）：「你的余额调减 {amount}，原因：{adjust_reason}。如有疑问，请联系客服。」（单一余额，拍板第二批 §8 ADD-06）；{amount} 为调整金额绝对值，按 BR-TEXT-10 格式化（含 ¥）；{adjust_reason} 取上表名称；不写内部说明、操作人与关联单据号。调增不另发站内信。

例 6：财务以 RECON_FIX 调减 120 分（关联子订单）→ 流水「结算核对更正｜-¥1.2」，点击跳转该子订单；站内信「你的余额调减 ¥1.2，原因：结算核对更正。如有疑问，请联系客服。」

站内信 BALANCE_CORRECTED「余额更正」（负责人 2026-11-18 在编排会话里回「要通知」，编排裁定 D10-2091；落实方案为编排裁定 D10-2092、D10-2093 ②、D10-2097，细节按 规划/11 §7.1 先问 Jev，负责人可推翻；`docs/changes/20261119-余额更正站内信与注销页文案.md` §1）：余额缓存按分录更正（BR-FUND-19 细则「差异以分录为准修正」：2026-11-20 起由系统在日终校验里自动更正，被护栏拦下时是有权限者人工触发的重算，两种都算；此前写「差错单里按分录重算余额缓存」）使可用余额 available_fen 前后不等时，与写余额行同一事务给该用户写一条站内信，事务回滚则不发；调增、调减都发。
- 渠道：只发站内信，category=service；不发推送与短信，后台的推送、短信两个开关恒为关（BR-TEXT-20 细则）。
- 不发：自动更正被护栏拦下没有执行、人工触发的重算被拒绝、前后相同、只有冻结金额 frozen_fen 变化而可用余额不变。users.status 为 deleting（注销处理中，账号已不能登录）或 deleted（已注销）的会员不发，更正照做；仍在注销冷静期内的会员（能登录、只读）照发（D10-2097，依据 BR-FUND-24 ⑧「注销用户不发站内信」的上下文与 BR-ID-27 细则「站内信」一条）。
- 余额由正转负、按 BR-WDR-05 驳回在途提现时，每张提现单的驳回通知照旧另发，与本条不合并。
- 默认标题「余额更正」（`inbox.title.BALANCE_CORRECTED`，BR-TEXT-14 表 C 消息标题一行）；默认正文：「核对账目时发现你的余额显示与流水明细不一致，已按流水明细更正：可提现余额由 {before} 调整为 {after}。如有疑问，请联系客服。」（用户词按 BR-TEXT-01；D10-2092 原句写「可用余额」，编排 2026-11-19 按术语同步改，意思不变）默认正文放服务端渲染器常量、不进 texts（同 BALANCE_ADJUSTED 的现有放法，D10-2093 ②）。
- 变量只有 {before}、{after}：更正前（锁内读到的）与更正后（写入的）可用余额 available_fen，按 BR-TEXT-10 带符号格式化（负数「-」在「¥」前，如 -¥3.2；正数不加「+」）。余额为负时这样显示与钱包「可提现余额 ¥0、待抵扣 ¥x」的说法不一致，是已知的小不一致，先照此执行，另行再定（`docs/changes/20261119-余额更正站内信与注销页文案.md` §3）。不写差错单号、操作人与内部原因。运营可改标题与正文的措辞，不能改变量；属资金术语（BR-TEXT-12 细则「资金术语键」）。
- 与 BALANCE_ADJUSTED 是两个编码：重算不写凭证、不出余额流水（BR-FUND-19 细则），不是人工调账；BALANCE_ADJUSTED 仍只在调减时发。

例 7：日终校验自动按分录更正用户 42 的余额缓存（人工触发的重算相同），available 由 5000 改为 4900 → 同一事务写站内信，标题「余额更正」，正文「核对账目时发现你的余额显示与流水明细不一致，已按流水明细更正：可提现余额由 ¥50 调整为 ¥49。如有疑问，请联系客服。」；只有 frozen 由 1000 改为 900、available 不变 → 不发；用户 42 已进入注销处理（deleting）→ 照样更正，不发。

上级视角的名称、说明与日期粒度只在本条维护（拍板第二批 OPS-18：「邀请分佣入账」+ 说明「邀请好友订单」、日期只到日，更难反推好友下单时间）；BR-INV-17 原写「邀请好友购物分佣」、时间到分钟，已改为引用本条。

入账后部分退款写 CLAWBACK（sub_type=PART_REFUND），不写负向 SETTLE_ADJUST；C-16 已由负责人 2026-10-03 确认默认（资金规则对齐决-04）。名称「部分退款扣回」的字典 key 为 ledger_type.CLAWBACK.name_part_refund。

列表范围按 BR-FUND-15：用户余额流水只展示 available 子户分录，外加每张打款成功提现单 1 条 WITHDRAW_PAID 汇总条目（名称「提现到账」，含实际到账、代扣个税、手续费明细，不改可提现余额、不带 balance_after）；WITHDRAW_FEE、TAX_WITHHOLD 不单独成行，名称键保留供汇总条目明细使用；本条只维护名称与明细文案。按 C-26 默认处理，待财务确认。

变动后余额（2026-10-03，功能对照 G-75；写法澄清，口径仍按 BR-FUND-15）：除 WITHDRAW_PAID 汇总条目外，用户流水的每一条分录行都显示变动后余额，取接口返回的 balance_after_fen（这条分录记账后的可用余额，BR-FUND-15），文案键 ledger.balance_after「余额 {amount}」（BR-TEXT-14 表 C），按 BR-TEXT-10 格式化，余额为负时带负号；WITHDRAW_PAID 汇总条目不改变可用余额，不显示这一项。邀请分佣类（masked=true）的行照样显示余额，余额本身不含下级信息。功能对照 G-75 的建议是「用户端一律不显示变动后余额」，与 BR-FUND-15 冲突，按规则以 08 为准，只补了接口字段与本段；要改为不显示，须先按 00 §8 修改 BR-FUND-15（决策人财务）。

#### BR-TEXT-20 细则 · 推送短信分享渠道约束

- 状态：待验证
- 默认值：首部平台名与「官方」规则按本条执行（保存时 + 渲染后）；短信字数上限暂按 68 字设计模板，实测后更新。
- 决策人：运营
- 依赖平台能力：阿里云短信签名与模板审核规则（签名字数、单条计费长度、驳回词）；各手机厂商交易类消息分类申请条件（规划/09 待实测）
- 取代：本条细则「短信渠道登记与后台渠道开关」2026-11-23 前写法：「读不要动态码；改开关、登记与测试发送要 `notify.channels` 并过动态码…启用新配置同样要（定稿画板带动态码标识）；【放弃新配置】…不要动态码」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，通知渠道与短信模板不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）；表 UNION_AUTH_EXPIRING 触发列 2026-11-23 前只写按天节点（2026-11-22 编排裁定 D10-2585、D10-2587 增按小时节点，BR-ID-24）
- 来源：规划/01 F-PRIV-08、F-SHARE-02、F-SHARE-03；PRD修订_后端功能规划 2.14；参考_花卷云功能查漏底稿 §9；拍板第二批 §8 ADD-08（站长告警短信）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- 例：分享模板「【淘宝】#标题# 券后 #券后价#」→ 保存拒绝；改为「#标题# 券后 #券后价#，复制 #口令# 打开淘宝」通过。
- 例：商品标题「【天猫】伊利官方旗舰店纯牛奶」→ 渲染用「伊利旗舰店纯牛奶」。
- 商品分享文案不带邀请码与下载地址（2026-10-03，功能对照 G-41；按功能对照 Q-17 默认 A 写，负责人 2026-10-06 确认）：分享模板的变量白名单不加 #邀请码#、#下载地址#（当时白名单为 #标题# #券后价# #口令# #链接# 四个；2026-10-05 负责人确认加入 #券前价# #券面额#，见下文「分享页文案」，docs/changes/20261005-分享文案字段与后台改会员信息.md §1）。理由：买的人从分享单拿不到返利（BR-ATTR-10），文案里带邀请码和下载地址，容易被读成「下载就能返利」；《微信外部链接内容管理规范》2.3.1 条禁止以利益诱导下载或跳转外部 App（规划/09 CAP-X-03）。邀请码只用于邀请文案（BR-INV-18 的 {invite_code}；下载地址变量 2026-12-29 起不开放）。负责人改选 B（做成可选项、默认关闭）时：只加这两个变量，做成模板级开关、默认关闭，保存时同样过 BR-TEXT-13 与 BR-INV-20 校验，不得出现「下载即可返利」一类对购买者的承诺，微信好友与群渠道是否开放 #下载地址# 按 CAP-X-03 的结论定；展示收益金额或店铺的变量一律不引入。
- **分享页文案**（2026-10-05，docs/changes/20261005-分享赚与范围调整.md §1；负责人确认文案含标题、券后价、下单链接 / 口令并可勾选；以下取值原为代理补全的默认，负责人 2026-10-05 确认按默认执行（同一记录 §7）；可用变量按商品实际返回的字段，负责人 2026-10-05 确认，docs/changes/20261005-分享文案字段与后台改会员信息.md §1）：
  - 可用变量（负责人 2026-10-05 确认「请根据商品实际返回字段显示」，docs/changes/20261005-分享文案字段与后台改会员信息.md §1）：本条白名单 #标题# #券后价# #券前价# #券面额# #口令# #链接#。价格与优惠类变量只取平台接口对该商品实际返回、按 BR-PRICE-01 映射出的字段：有券（coupon_fen > 0）时可用券后价、券前价（price_fen）、券面额（coupon_fen）；无券商品只有售价（#券后价# 渲染为售价写法，不出现「券后」），#券前价#、#券面额# 取不到值。取不到值的变量所在行整行不出现，分享页也不出现对应的勾选项；不得用别的字段或估算值补。标签与写法只按 BR-PRICE-04、05（「券前价」，拼多多加「拼单」；不用「原价」「划线价」，BR-TEXT-13），价格口径与取价日期按 BR-PRICE-01、17，不另定。
  - 默认模板：分享页（规划/01 F-SHARE-13）用每个平台的「完整」模板生成默认文案，按勾选项逐行拼：标题一行；「券后 ¥x · MM-DD 取价」一行（BR-PRICE-17，无券为「售价 ¥x · MM-DD 取价」）；有券时「券前价 ¥x」一行、「券面额 ¥y」一行（拼多多「拼单券前价 ¥x」）；口令或链接一行（淘宝「复制 #口令# 打开淘宝」，京东、拼多多「下单链接 #链接#」）；最后一行固定为价格口径说明，有券用 `price_basis`、无券用 `price_basis.general`（选用与文案只按 BR-PRICE-17，本条不复述），放在口令或链接之后，不设勾选项、不随勾选变化，编辑态与口令一起作为固定部分、不能删改（2026-10-21 按 App 内高保真第 1 批定稿补，画板 ProductShare-v2 等，与 BR-PRICE-17「分享文案附价格口径说明」一致）。例（有券）：「伊利纯牛奶 250ml×24 盒\n券后 ¥49.9 · 10-05 取价\n券前价 ¥59.9\n券面额 ¥10\n复制 ₤AbCd1234₤ 打开淘宝\n〔price_basis 的文案〕」；例（无券）：「伊利纯牛奶 250ml×24 盒\n售价 ¥59.9 · 10-05 取价\n复制 ₤AbCd1234₤ 打开淘宝\n〔price_basis.general 的文案〕」，没有券前价、券面额两行与勾选项。
  - 可勾选项的默认：全部勾选（含券前价、券面额，出现时）；淘宝的口令、京东和拼多多的链接必选，不能取消。勾选项只改本机拼出的文案，不改服务端模板。
  - 用户编辑：分享者在分享页改的文字只留在本机、不上传、不保存为模板，服务端不校验（是分享者自己发出的话）；客户端不在其中补入任何收益金额。编辑后再改勾选项时先提示会覆盖修改（BR-TEXT-14 表 C `share.copy_text.regen_confirm`）。不对用户编辑做本机禁用词提示（负责人 2026-10-05 确认按默认，规划/06「分享赚与范围调整待确认」第 7 项）。离开分享页时编辑过的文案直接丢弃，不弹确认框，下次进入按默认模板重新生成；App 切到后台（如去微信粘贴）不算离开，页面还在时修改仍在（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §3；规划/06「2026-10-05 设计审查待确认」第 6 项）。
  - 禁用词：模板保存与渲染照常过 BR-TEXT-13（如「原价」「最低价」「历史最低」）；「史低」不在 BR-TEXT-13 硬禁用词表里，只由语义预检标黄（BR-TEXT-13 细则「语义预检」），默认模板不使用；是否把「史低」加入硬禁用词表，属 BR-TEXT-13 的取值，未经负责人决定不改。
  - 预售与规格不确定的商品（2026-12-06，负责人 2026-12-04 定，App 界面二次改进稿 X-16）：分享文案和海报不加「定金与尾款以下单页为准」（`presale.price_note`）、「规格以下单页为准」（`spec_min_price_note`）这类额外限定语，只让价格数字与商品卡一致（起价按 BR-PROD-04 带「起」），末尾的价格口径说明本来就有「以下单页为准」；分享页上方的商品摘要卡照商品卡带预售标签与限定语（BR-PRICE-22、BR-PROD-04）。
  - 收益金额：文案、海报、素材图一律不带任何收益金额（BR-PRICE-06）；分享页给分享者本人看的「预估推广收益」只是页面提示（BR-TEXT-14 表 C `share.est_promo`），不能被勾选进文案。
- 短信（待验证）：签名 ≤8 字、签名 + 模板 ≤68 字按 1 条计费，「红包」「下载」等词易被驳回——来源为花卷云查漏底稿，需在阿里云短信控制台实际报备验证。
- 交易类推送挂厂商消息分类（小米通知类别、OPPO「个人账号与资产变化」、华为「帐号动态」）——同为待验证。
- WD_FAILED 短信示例：「【{签名}】你的提现打款未成功，¥10 已退回余额，请在 App 内查看原因。」须实测字数与审核结果。
- 站长告警短信（BR-ID-24，拍板第二批 §8 ADD-08）：发给后台配置的站长手机号（union.auth_alert_phones，可多个），不发用户，不受用户通知开关与免打扰约束；何时发、发几次只按 BR-ID-24。

| code | 触发（见 BR-ID-24） | 模板 |
| --- | --- | --- |
| UNION_AUTH_EXPIRING | 到期前 union.auth_alert_days 与 union.auth_alert_hours 各节点（默认 14、7、1 天与 6、1 小时；提前量不小于本次授权总时长的节点跳过，见 BR-ID-24） | 【凑狸】你的{platform_name}联盟授权将于{expires_at}到期，请登录后台重新授权，过期后新用户将无法下单。 |
| UNION_AUTH_EXPIRED | 到期，或探测 / 调用检测到授权失效 | 【凑狸】你的{platform_name}联盟授权已过期或失效，新用户暂时无法下单，请尽快登录后台重新授权。 |

- 变量：{platform_name} 取平台中文名（淘宝 / 京东 / 拼多多）；{expires_at} 按 BR-TEXT-11 未来时间写法「YYYY-MM-DD HH:mm」。首句以「你的」开头，避开本条「不得以平台名称开头」；按上文 68 字核对，含签名约 55 字与 42 字。
- 短信签名「凑狸」与这两条模板在阿里云短信的报备由负责人办理；审核要求改措辞时只改文字，变量与触发不变。审核通过的签名与模板 CODE 在后台登记（2026-10-24 起，`docs/changes/20261024-短信模板与通知开关后台编辑.md`），站长告警短信在后台只能换模板、不能关。

- **短信渠道登记与后台渠道开关**（负责人 2026-10-24 提出，`docs/changes/20261024-短信模板与通知开关后台编辑.md`；下列取值为代理补全的默认；2026-10-24 以负责人定稿的后台消息模板页画板为依据补四处——模板类型锁定、「待测试」登记与启用、短信开关的就绪条件、列表读取与写操作的权限（编排裁定 D10-337，00 §8 第 ① 类）；同日再补六处细节——稍后启用、放弃新配置、资金类编码的启用、首次登记的措辞、保存时没有验证手机号、默认含短信的编码未就绪（编排裁定 D10-339，以定稿画板为准，00 §8 第 ① 类））：
  - 范围：MVP 只对「服务」类编码与 `SMS_CODE`、`UNION_AUTH_EXPIRING` / `UNION_AUTH_EXPIRED` 开放短信渠道；订阅类不发短信（BR-WATCH-15），营销短信仍为 P1（规划/07 §2「营销短信」），所以模板类型只有「验证码」「通知」两种；08 规定只发站内信的编码（BR-TEXT-23 正文的三个编码，BR-TEXT-19 细则与 BR-FUND-24 ⑦ 的 BALANCE_ADJUSTED，BR-TEXT-19 细则与 BR-FUND-19 细则的 BALANCE_CORRECTED（2026-11-18，D10-2092））不能开推送或短信。
  - 登记：按 `notify_templates` 的 code × variant 一行登记签名、阿里云模板 CODE、模板类型与预览正文。预览正文由操作人照阿里云审核通过的正文填写，MVP 不向阿里云回查（规划/09 CAP-X-09 待实测）。触发、变量集合与含义由代码定义，后台不能改；前所未有的短信场景要新编码，属开发任务。模板类型后台不能选：`SMS_CODE` 锁「验证码」，其余服务类编码锁「通知」（定稿画板评审第 7 条，编排裁定 D10-337）；站长告警两个编码照定稿画板同为「通知」，`DATA_COPY_CODE` 锁「通知」（正文含提取码与有效期两个变量，按通知类报备，以阿里云审核结果为准；原写「类型见 BR-TEXT-23 细则」而细则未写，2026-10-29 编排裁定 D10-410 补明）。
  - 保存校验：预览正文的变量集合须与该编码在代码中定义的变量集合完全一致；`SMS_CODE` 正文若写了有效分钟数，须等于 BR-ID-05 的有效期，正文没写有效期的允许保存；预览正文照过 BR-TEXT-12、BR-TEXT-13、本条的校验。
  - 测试发送：首次登记或换签名、模板 CODE 时，新的签名与模板 CODE 先存为一条「待测试」登记，不替换在用配置；保存时同步用样例变量向操作人自己的验证手机号（BR-ID-45）发一条；阿里云接口受理成功才可启用（受理不等于送达），启用以这条「待测试」登记的测试已受理为准，不要求启用者本人登记验证手机号（2026-10-24 编排裁定 D10-342 ②），受理后可以当场启用，也可以稍后启用；未受理时这条登记标「测试失败」，原配置继续生效，改后可重试（编排裁定 D10-337 ①）。保存时操作人没有验证手机号（含页面加载后才失效）的，仍存为「待测试」、不发测试短信，保存结果带「未发送：未登记验证手机号」的测试状态；只有单独点【测试发送 / 重新测试】且没有验证手机号时，才返回 10003 `data.reason=verify_phone_missing`（编排裁定 D10-339 ⑤，D10-335 ④ 借用 10003 收窄到这一处）。选「稍后再启用」后状态仍为「待测试」，旁注「测试已受理」；【启用新配置】放在该编码的短信编辑页，不新增状态词与列表按钮（D10-339 ①）。首次登记（没有原配置）时，测试弹窗与 BR-TEXT-14 表 B `20001.notify_preview_vars_mismatch` 里提到「原配置」的半句不显示（D10-339 ④）。测试发送计入该号码的阿里云频控，可能影响本人随后的短信验证（后台登录第二步与二次验证，BR-ID-34）。
  - 后台开关只管推送与短信；站内信不能由后台增删——含站内信的编码照旧总是写入（BR-TEXT-09「通知分类」、BR-WATCH-15），不含站内信的（如 `SMS_CODE`、站长告警）不能加。各编码的默认渠道就是 BR-TEXT-09 细则模板表的渠道列（如 WD_FAILED 为推送 + 站内 + 短信）；后台关闭的渠道不再发；给表里原本没有短信的服务类编码打开短信渠道（逐条计费）前二次确认。一个编码的所有变体都已登记并启用后，才能打开该编码的短信渠道；`SMS_CODE` 用部署配置兜底时不受此限（定稿画板评审第 3 条，编排裁定 D10-337 ②）。默认渠道含短信的编码（如 WD_FAILED）在各变体全部登记并启用前，短信开关显示「开（未就绪）」，服务端不发短信、只记日志，推送与站内信照发；就绪后自动按默认发短信（D10-339 ⑥）。`SMS_CODE`、站长告警与 `DATA_COPY_CODE`（BR-TEXT-23 细则「个人信息副本的交付通知」）的短信渠道只能换模板、不能关。用户的「服务」类开关只管推送，短信不受它影响（同 BR-TEXT-09 例 5）；后台打开短信的编码，发送时刻照该编码推送的免打扰做法（BR-TEXT-09 细则「频控与免打扰」）。
  - 签名与模板在阿里云申请审核，后台只登记；后台直接提交审核、按回执查询送达结果为 P1。消息模板页的列表持 `content.article` 或 `notify.channels` 任一即可读；改开关、登记与测试发送、启用新配置要 `notify.channels`（04 §11，编排裁定 D10-337 ④），2026-11-23 起都不做二次验证（BR-ID-34；此前要动态码，定稿画板上的动态码标识随之不用）；【放弃新配置】只丢「待测试」登记、不动在用配置，要 `notify.channels`（D10-339 ②）。资金类编码（BR-TEXT-12 细则「资金术语键」）改短信渠道的签名、模板 CODE 与预览正文，以及启用新配置，还须有 `content.fund_terms`（启用同口径，D10-339 ③），只开关渠道不需要。
  - 过渡：后台登记上线前，`SMS_CODE` 用部署配置的签名与模板 CODE；上线后以后台已启用的登记为准，部署配置只在该编码没有已启用的登记时兜底（「待测试」「测试失败」的登记不顶替部署配置，D10-337 ①）。AccessKey 只走部署配置，不进后台与数据库。

#### BR-TEXT-21 细则 · 报表金额列口径与刷新标注

- 状态：默认假设
- 默认值：口径编码 6 个（见下表）；每列列头格式「{列名}（{口径编码}）｜截至 {as_of}｜{刷新方式}」，as_of 按 BR-TEXT-11 显示为 YYYY-MM-DD HH:mm（+08:00），导出文件表头同样写入；实时计算列标「实时」，缓存或快照列标实际周期；联盟侧数据（UNION_SETTLED、UNION_RECEIVED）的刷新周期在 规划/09 实测前标「待核实」。理由：花卷云查漏底稿指出收益口径多级且叫法混用（「确认收货佣金」「结算佣金」「未结算」），运营与财务对数时因口径与刷新时点不一致产生误判；BR-TEXT-01 已统一用户侧术语，本条补齐后台与报表侧。
- 决策人：财务
- 依赖平台能力：各联盟结算明细与回款数据的可取得频率（规划/09 订单同步与结算项，待实测）；实测前 UNION_SETTLED、UNION_RECEIVED 的刷新方式标「待核实」，不得标具体周期
- 取代：
  - 参考_花卷云功能查漏底稿 §12：「预估（付款）→预估结算→确认收货→已返现，另有未结算；统一「确认收货佣金」「结算佣金」叫法」
  - PRD修订_后端功能规划 2.16：「预估收益 → 待入账 → 已入账 → 已提现；禁止并用确认收货佣金、结算佣金」（本条沿用并补刷新标注）
- 来源：参考_花卷云功能查漏底稿 §12、§16 #33；PRD修订_后端功能规划 2.16；BR-TEXT-01；BR-FUND-18（快照与缓存周期）
- 需同步修改的规划文档：规划/01 后台报表相关功能的列头说明（F-ADM-26 已引用本条，F-ADM-20 还没有，登记于 README §0.6）

| 口径编码 | 显示名 | 定义（单位分） | 数据来源与时点 |
| --- | --- | --- | --- |
| ESTIMATED | 预估收益 | rebate_status=ESTIMATED 且 platform_status≠DEPOSIT_PAID 的受益人份额合计（与 BR-FUND-18 的钱包 estimated_fen 不完全相同：后者只计 platform_status=PAID 的；两者只在「平台已收货、但取不到收货时间，返利状态仍为 ESTIMATED」的订单上不同——本列计入，钱包 estimated_fen 不计。原写「与 BR-FUND-18 estimated_fen 同口径」是引用写错，2026-11-13 改正，本列与钱包的取值都没有改；编排裁定 D10-1403 Q1） | 订单与分佣快照计算值；报表取值时刻即 as_of |
| WAITING | 待入账 | rebate_status=WAITING 的受益人份额合计（含维权中与 hold） | 同上；日报取 asset_snapshots.total_waiting_fen（D+1 00:01 写入 D 日） |
| CREDITED | 已入账 | REBATE_CREDIT、SHARE_CREDIT、REFERRAL_CREDIT 流水合计，另列 CLAWBACK、SETTLE_ADJUST 净额，不合并进本列 | 分录，按 accounting_date 汇总 |
| WITHDRAWN | 已提现 | PAID_API、PAID_MANUAL 提现单 amount_fen 合计（含代扣税费；实付另列 net_fen） | 提现单，按成功时刻 |
| UNION_SETTLED | 联盟结算佣金 | 联盟结算明细中的结算额（order_settlements） | 联盟结算明细导入时刻（待核实） |
| UNION_RECEIVED | 联盟已回款 | UNION_RECEIVABLE 核销金额（BR-FUND-20） | 回款录入时刻 |

花卷云旧叫法对照：预估（付款）→ ESTIMATED；确认收货 → WAITING；已返现 → CREDITED；预估结算、未结算 → 无对应口径，不得使用，需要时分列 ESTIMATED 与 WAITING；确认收货佣金、结算佣金 → 分别按 WAITING、UNION_SETTLED 命名。

例：运营日报 10-17 09:00 打开，两列列头分别为「自购预估收益（ESTIMATED）｜截至 2026-10-17 09:00｜实时」与「自购待入账（WAITING）｜截至 2026-10-17 00:00｜每日 00:01 快照」；不得出现「未结算合计」一列把两者相加。

边界：
- 同一报表内 as_of 不同的列（快照列与实时列）各自标注，不得在表头共用一个「数据截至」。
- 快照标记 waiting_comparable=false（BR-FUND-18，入账任务未等到快照完成）的日期，WAITING 列在该日数值旁标「口径未对齐」。
- 本条只约束后台与报表；用户可见文案仍按 BR-TEXT-01，用户侧不得出现口径编码。
- 报表中的「预估收益」「联盟结算佣金」不受 BR-TEXT-13 资金类词校验（后台字段豁免），价格与返利类禁用词仍校验。
- AI 助手报表的「成交」（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §3；规划/06「2026-10-05 设计审查待确认」第 18 项；报表见 规划/01 F-ADM-20 的 Agent 看板）：按订单归属到用户时统计——来源回填为 Agent 的子订单（BR-ATTR-15）在 user_id 写入、归属到用户时计 1 笔，计入归属写入时刻（+08:00）所在的统计日，不等结算。这是笔数，不是收益类金额列，不标口径编码；列头写明「按归属到用户统计」与截至时刻、刷新方式（同本条）。已作废、已扣回的订单不算成交（2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.50，两项概率 0.75 / 0.25）：报表每次按订单当前状态重算，不保存按日增减的流水——一笔订单计入它归属到用户的那一统计日，当前处于作废或已扣回状态的不计；扣回后又恢复（BR-FUND-22）的重新计入原统计日；订单按 BR-ATTR-15 在首次归属到用户（同步、找回通过或后台指派未归因订单）时回填的来源计；已归属订单 2026-10-18 起不再改给他人（BR-ATTR-31），来源不再变化（原写「改派使来源回填变化（BR-ATTR-15）的按新来源计，原来源不再计」，docs/changes/20261018-改归属指编辑会员信息.md）。所以历史统计日的数字会随订单后续状态变化，列头注明「按当前状态统计」。

#### BR-TEXT-22 细则 · Agent 固定话术

- 状态：默认假设（代理起草，负责人 2026-10-01 授权按推荐；已按 BR-TEXT-13 自查禁用词，交负责人过目后改为已确认，拍板第二批 AI-21、AI-22；2026-10-05 新增的页面引导键（D31）与收益卡键（D32）同为代理起草的默认，随 05 B3-13 交负责人过目）
- 默认值：下表；口吻为简短口语、不用表情，每条不超过 2 句
- 决策人：负责人（上线后措辞可由运营在字典中改）
- 依赖平台能力：无
- 取代：
  - BR-AI-07 原写「summary 逐码维护在 BR-TEXT-05、BR-TEXT-02 映射表的 summary 列」（改为在本条集中维护，不给映射表加列）
  - BR-AI 各条细则中给出的示例文字（以本表为准，BR-AI 只保留键名与用途）
- 来源：BR-AI-01、BR-AI-05、BR-AI-07、BR-AI-08、BR-AI-10、BR-AI-14、BR-AI-17、BR-AI-18、BR-AI-24；规划/01 E07；docs/changes/20261001-拍板第二批.md（AI-05、AI-07、AI-13、AI-15、AI-17、AI-21、AI-22）；docs/changes/20261005-Agent页面引导卡.md（D31）；docs/changes/20261005-Agent只读收益工具.md（D32）
- 需同步修改的规划文档：contracts/texts.default.json 建立时按本表写入（已写入，2026-12-22 核对本表各键都在）；规划/03 §7 Agent 对话页不得硬编码上述文字

**固定话术表**（键 → 默认文案；变量按 BR-TEXT-12 处理）

| 键 | 用途（规则） | 默认文案 |
| --- | --- | --- |
| agent.name | 助手名称（BR-TEXT-16） | 凑狸 AI 助手 |
| agent.welcome | 新对话首屏；无模型时用户只发了问候语的回复（BR-AI-14 细则「无模型降级」⑥，2026-11-12） | 我是凑狸 AI 助手。说说想买什么，我帮你找货、查返利。 |
| agent.need_login | 游客问订单（BR-AI-01） | 登录后才能查你的订单，点下方按钮登录。 |
| agent.need_phone | 未绑手机问订单（BR-AI-01） | 绑定手机号后才能查订单，点下方按钮去绑定。 |
| agent.refuse.out_of_scope | 意图白名单外（BR-AI-18） | 这个问题我答不了。我可以帮你找货、查返利、查订单，或者解答返利规则。 |
| agent.refuse.advice | 问诊、用药、法律、投资建议（BR-AI-18，AI-15） | 这类问题请咨询医生、律师等专业人士。想买相关商品的话，直接告诉我商品名。 |
| agent.refuse.unsafe | 输入审核命中（BR-AI-18） | 这条内容没法处理，换个说法试试。 |
| agent.refuse.safety_unavailable | 输入审核超时（BR-AI-18） | 暂时处理不了这条消息，请稍后再发一次。 |
| agent.refuse.output_blocked | 输出审核命中、替换后结束（BR-AI-18） | 部分内容无法显示。 |
| agent.refuse.safety_timeout | 输出审核再超时（BR-AI-18） | 说明文字暂时无法显示。 |
| agent.refuse.prohibited | 禁售（BR-AI-18） | 这类商品不在可推荐范围内。 |
| agent.degraded | 无模型降级出卡（BR-AI-14，AI-05） | 先按关键词为你找到这些商品，详情见卡片。 |
| agent.degraded.empty | 无模型降级、关键词搜索无结果（BR-AI-14） | 没找到相关商品，换个关键词试试。 |
| agent.timeout | 单轮到时结束（BR-AI-14） | 这次回复超时了，可以再问一次。 |
| agent.rule.found | 规则命中（BR-AI-07） | 规则见下方卡片。 |
| agent.rule.not_found | 规则未命中（BR-AI-07） | 没有找到相关规则，可以联系客服确认。 |
| agent.order.lookup_limited | 按订单号查询超限（BR-AI-07） | 今日按订单号查询的次数已用完，请到订单页查看，或明天再试。 |
| agent.guide.Wallet | 页面引导：钱包（BR-AI-01 细则「页面引导」，D31，2026-10-05） | 余额和提现入口都在钱包页。 |
| agent.guide.WithdrawRecords | 页面引导：提现记录（同上） | 提现进度在提现记录里查看。 |
| agent.guide.AuthManage | 页面引导：授权管理（同上） | 淘宝、拼多多的授权状态在授权管理页查看。 |
| agent.guide.OrderList | 页面引导：订单列表（同上） | 你的订单和跟单提示都在订单页。 |
| agent.guide.InviteShare | 页面引导：邀请好友（同上） | 邀请码和邀请海报在邀请好友页。 |
| agent.guide.Messages | 页面引导：消息中心（同上） | 通知消息都在消息中心。 |
| agent.guide.open | 页面引导卡按钮（同上） | 去看看 |
| agent.guide.unavailable | 不出页面引导卡时的中性说明：名单外路由、URL 与外链、校验不通过、开关关闭、输入来源不允许（同上；第 1 轮评审后改为不承诺入口） | 这个我没法直接帮你打开。 |
| agent.guide.account.phone | 问换手机号，`account.phone_change_enabled` 打开时（BR-AI-01 细则「页面引导」，第 1 轮评审后补；BR-ID-06） | 更换手机号要你本人在设置里操作并验证身份，我不能代办。 |
| agent.guide.account.phone_off | 问换手机号，`account.phone_change_enabled` 关闭时（同上；与 error.30414 同义） | 暂不支持自助更换手机号，可以联系客服处理。 |
| agent.guide.account.delete | 问注销（同上；不说入口在哪里，内测包不显示注销入口，BR-ID-27 细则） | 注销账号要你本人申请，我不能代办。 |
| agent.guide.account.fund | 问实名、收款账号、提现申请、劳务协议（同上） | 实名、收款账号和提现都要你本人操作，我不能帮你打开或代办。 |
| agent.earnings.summary | 出收益卡时的文本（BR-AI-01 细则「收益查询」，D32，2026-10-05） | 你的收益情况见下方卡片，以钱包页为准。 |
| agent.earnings.unavailable | 收益查询失败、不出卡（同上） | 暂时查不到收益信息，可以稍后再试，或到钱包页查看。 |
| agent.earnings.history | 历史对话里的收益卡（不再显示金额，同上） | 这是之前查的收益，最新情况以钱包页为准。 |
| agent.earnings.fallback | 收益卡的 `fallback_text`：不认识这张卡的客户端只显示这句，所以不提卡片与按钮（同上；第 1 轮评审 R-07） | 请到钱包页查看收益与提现进度。 |
| agent.earnings.applied_amount | 收益卡上最近一笔提现数字的标注（同上；第 1 轮评审 R-06：卡上只放主状态标题与申请金额） | 申请金额 |
| agent.earnings.last_withdrawal | 收益卡上最近一笔提现一栏的标题（2026-10-21，App 内高保真第 2 批定稿，画板 AgentEarningsCard；措辞取自画板） | 最近一笔提现 |
| agent.earnings.open_wallet | 收益卡按钮（同上） | 去钱包 |
| agent.earnings.open_records | 收益卡按钮（同上） | 看提现记录 |
| agent.earnings.need_login | 游客问收益（同上；BR-AI-01 主体过滤） | 登录后才能查你的收益，点下方按钮登录。 |
| agent.earnings.need_phone | 未绑手机问收益（同上） | 绑定手机号后才能查你的收益，点下方按钮去绑定。 |
| order_list.summary | 多笔订单（BR-AI-07） | 找到 {n} 笔订单，详情见卡片。 |
| order_list.empty | 0 笔订单（BR-AI-07） | 没有找到符合条件的订单，可到订单页查看，或提交找回。（「，或提交找回」2026-12-18 起要去掉，见 BR-TEXT-14 细则「找回停用后的文案」） |
| agent.notice.link_limit | 链接超过 3 个（BR-AI-01） | 一次最多识别 3 个链接。 |
| agent.notice.ordinal_default | 指代追问后仍无法解析（BR-AI-01） | 已按第 1 个商品处理。 |
| agent.notice.price_unrecognized | 价格条件追问后仍无法解析（BR-AI-08） | 未识别价格条件，已按其他条件查找。 |
| agent.notice.platform_unrecognized | 平台条件追问后仍无法解析（BR-AI-01 追问 `clarify` 平台槽位；2026-10-22 编排裁定 D10-135，代理补全的默认，句式同上一行） | 未识别平台条件，已按全部平台查找。 |
| agent.notice.relaxed_spec | 放宽规格（BR-AI-08） | 已放宽规格条件。 |
| agent.notice.relaxed_price | 放宽价格（BR-AI-08） | 已放宽价格条件。 |
| agent.notice.no_result | 两次放宽仍无结果；同一次查询前面给过商品、「换一批」没有新商品时用 `list.no_more`（BR-TEXT-14 表 C，BR-AI-08 细则），不用本键 | 没有找到符合条件的商品。 |
| agent.notice.no_cheaper | 再便宜点无结果（BR-AI-05，同 BR-PRICE-15） | 没有找到比当前结果更便宜的商品。 |
| agent.notice.more_orders | 订单超过本次上限（BR-AI-07） | 更多订单请到订单页查看。 |
| agent.notice.tlj_taobao_only | 非淘宝平台问淘礼金（BR-AI-17） | 淘礼金仅支持淘宝。 |
| agent.notice.search_disabled | 用户只要某个搜索开关已关闭的平台的商品（BR-PROD-10 细则「按平台的搜索开关」，2026-10-03 功能对照 G-47） | {platform_name}暂不提供搜索，可以把商品链接发给我查返利。（notice 卡没有变量位，04 §8.3：下发时用按平台分开的键 `agent.notice.search_disabled.<platform>`，包内默认按本句把平台名写死，做法同 `agent.tool_status.*` 的平台后缀键；2026-11-12） |
| agent.notice.title_based | 比较或适用性问题（BR-AI-18，AI-07）；由服务端按 BR-AI-18 细则「比较与适用性的提示」附在模型说明之后，模型不输出这句（2026-11-12） | 以上只根据商品标题判断，具体以商品详情为准。 |
| agent.product_list | 商品列表卡的 `fallback_text`：不认识这类卡的客户端只显示这句（BR-AI-06 细则；2026-11-12 补登，代码已在用这个键、包内默认此前缺失；代理起草的默认） | 找到了一些商品，更新 App 后可以查看。 |
| agent.notice.quote_failed | 链接、口令或商品情境入口的报价因服务端原因（上游超时、5xx、熔断）失败时的提示，不带变量：每个因此失败的链接一条；只有每个链接都因服务端原因失败时才不出本提示，run 以 error 帧结束（BR-AI-15 细则、04 §8.3；2026-11-12，代理起草的默认；此前用的是带 `{platform_name}` 的 error.50301）。无返利，以及联盟答这件商品不可推广（BR-PROD-05 细则「结果分类」④，2026-12-09），都用 `no_rebate.notice`，不用本键；其余商品本身的原因用 BR-TEXT-14 现有的对应文案 | 这件商品暂时查不到，请稍后再试。 |
| agent.notice.price_unavailable | 确定性路径与商品情境入口里 `price_unavailable`、`no_card` 两个商品原因分支的提示，不带变量，替换带 `{platform_name}` 的 `error.50301`；仍属商品原因、照常计数（编排裁定 D10-2666，2026-11-22；契约 CT-26zq 先行，BR-TEXT-12 归普通）。联盟答这件商品不可推广时用 `no_rebate.notice`，不用本键（BR-PROD-05 细则「结果分类」④，2026-12-09） | 暂时查不到这件商品的价格，请稍后再试。 |
| agent.reply.empty | 本轮正常结束却既没有文字也没有卡片时的兜底（BR-AI-01 细则「意图兜底与不空回复」，2026-11-12；代理起草的默认）；无模型降级时用户的话里没有商品词、不搜索的也用这句（BR-AI-14 细则「无模型降级」⑥） | 没太听明白。可以说说想买什么，或者把商品链接发给我。 |
| agent.suggest.empty.1–3 | 空回复兜底时的 3 个快捷问法（同上；不写金额与资金用词） | 帮我找蓝牙耳机｜查一下我的订单｜怎么联系客服 |
| agent.suggest.no_result.1–3 | 无结果建议（BR-AI-08）；最后一次检索不带价格条件时不出第 1 条，点了等于原样再搜一遍；`{q_short}` 取本次检索词的前 8 个字符，检索词为空时不出第 2 条（2026-11-12 补，此前没有定义取值、实现也没有替换）；开着关键词搜索的平台不到两家时不出第 3 条，没有别的平台可换（2026-12-30，`docs/changes/20261229-去掉误导的设置说法.md`）；检索词来自模型时，填入前先过与说明文字相同的 OutputGuard（BR-AI-06），命中就不出第 2 条（编排裁定 D10-1469，2026-11-13；2026-12-22 补记） | 去掉价格条件再找｜只搜{q_short}｜换个平台看看 |
| agent.suggest.clarify.reference.1–3 | 指代追问的快捷选项（BR-AI-01 追问 `clarify`；2026-10-22 D10-135，代理补全的默认）；最近结果集不足 3 张卡时不出「第 3 个」（2026-10-22 编排裁定 D10-136；不足 2 张时「第 2 个」同理，是代理补全的默认），只出点了能解析的项 | 第 1 个｜第 2 个｜第 3 个 |
| agent.suggest.clarify.price.1–3 | 价格追问的 3 个快捷选项（BR-AI-08「只出 clarify（3 个快捷价格选项）」；2026-10-22 D10-135，代理补全的默认：选项只是用户可点的话术，点后作为用户输入照常解析；价格区间是本条正文写明的例外） | 100 元以内｜100 到 300 元｜300 元以上 |
| agent.suggest.clarify.platform.1–3 | 平台追问的快捷选项，只列开着关键词搜索的平台，只剩一家时不追问、直接搜那一家（BR-AI-01、BR-PROD-10；2026-10-22 D10-135，代理补全的默认；平台名照 BR-TEXT-24） | 淘宝｜京东｜拼多多 |
| agent.tool_status.&lt;tool>.&lt;phase>（[.&lt;platform>]） | `tool.status` 的 display_text 模板（BR-TEXT-16：只描述动作，不说有没有返利（BR-AI-06），不含用户输入原文或工具参数；2026-10-22 D10-135，couli #172 评审 r1 后按定稿画板 AgentStreaming-v2、AgentPartialFail-v2 改写，键形已由契约定稿）：phase ∈ start / end / failed，平台后缀放在最后（如 `agent.tool_status.search_products.start.taobao`）；有合法 platform 时先取带平台后缀的键，没有再取通用键；未登记的工具用 `agent.tool_status.default.<phase>`；BR-TEXT-16 的例句「正在搜索淘宝」与画板措辞不同时以画板为准；同一工具、同一阶段有几个平台时合并成一行，用多平台模板键 `agent.tool_status.search_products.<phase>.multi`（占位 `{platform_names}`：同一阶段的平台名按淘宝、京东、拼多多的固定顺序、名称照 BR-TEXT-24、用「、」连接）；只有一个平台时仍用 `.<platform>` 后缀键，拿不到合法平台时用通用键；不同阶段分行显示（2026-10-22 编排裁定 D10-151，修正同日 D10-150「不另设合并键」）；failed 的「{平台}暂时查不到」与 BR-TEXT-14 表 C「Agent 单平台搜索失败」是同一句，改措辞两处一起改 | search_products.&lt;phase>.&lt;platform>：正在查询淘宝商品｜已查询淘宝商品｜淘宝暂时查不到（京东、拼多多同样换平台名，平台名照 BR-TEXT-24）；search_products.&lt;phase>.multi：正在查询{platform_names}商品｜已查询{platform_names}商品｜{platform_names}暂时查不到（D10-151）；search_products 通用：正在查询商品｜已查询商品｜暂时查不到商品；get_rebate_quote：正在查询返利｜查询完成｜查询没有完成；default：正在处理｜处理完成｜没有完成 |
| agent.disclaimer.commission | 佣金披露（BR-AI-10，BR-TEXT-13 例外）；Agent 页顶与每组卡片下方各一处照定稿不变，另放在每张 AI 推荐卡（含游客「登录查看返利」卡）点 ⓘ 打开的价格与返利说明末尾，用户粘贴进对话的查返利卡与从 AI 卡点进的商品详情不放（负责人 2026-12-08 定 D-27 选 B，BR-AI-10 细则，`docs/changes/20261208-App界面第3批回写.md`） | 推荐商品含推广链接，购买后本平台可能获得佣金。 |
| agent.match.matched | 卡片条件标记（BR-AI-24） | 符合条件 |
| agent.match.title_shows | 规格经代码匹配（BR-AI-24） | 标题显示为{spec} |
| agent.match.relaxed | 放宽后入选（BR-AI-24） | 已放宽条件 |
| agent.match.spec_unconfirmed | 规格未确认（BR-AI-24） | 规格待确认 |
| order_reason.NOT_TRACKED.summary | T5；这种情形没有卡片，不套下方拼法（2026-12-18 起不出找回草稿卡，00 D14） | 未找到这笔订单的返利记录，可以看看「订单帮助」。 |
| order_status.PAID.summary | T5（BR-AI-07） | 订单已跟踪到，详情见卡片。 |
| order_status.WAITING.summary | T5 | 已收货，等待联盟结算，详情见卡片。 |
| order_status.CREDITED.summary | T5 | 这笔返利已结算，详情见卡片。 |
| order_status.CREDITED_PART_CLAWED.summary | T5（2026-11-07 编排裁定 D10-882，代理补全的默认：状态文案「已结算（部分扣回 {z}）」带金额变量，summary 不许带金额，不套下方拼法） | 这笔返利已结算，其中部分已扣回，详情见卡片。 |

- agent.notice.tlj_none「暂无淘礼金活动」只在 BR-TEXT-15 判定 6 维护，本表不重复。
- agent.guide.&lt;路由名> 的路由名与 BR-AI-01 细则「页面引导」的候选路由一一对应（配置 agent.page_guide.routes 只能在其中选）；候选集扩大时在本表加行（2026-10-05，D31）。
- 页面引导的话术写法（2026-10-05 核查后补）：agent.guide.&lt;路由名> 同时用作卡片说明和 `fallback_text`，旧客户端或被拦下的卡片只显示这句、没有按钮，所以不写「点下方按钮」；按钮文字只放在 agent.guide.open。agent.guide.unavailable 用于账户安全类以外所有不出卡的情形（含开关关闭），只用中性说法，不点名具体页面，也不说「可以在某处找到入口」（第 1 轮评审后改：外链、未知路由不一定有对应入口）；账户安全类按 agent.guide.account.\* 选用，换手机号的两条由服务端按 account.phone_change_enabled 当时的值选，注销一条不提入口；手机号、注销、实名、收款账号的具体位置随最终设计稿再定（注销入口内测包不显示，BR-ID-27 细则；手机号自助更换受 account.phone_change_enabled 控制，BR-ID-06）。agent.refuse.out_of_scope 不提页面引导，与 agent.page_guide.enabled 的状态无关。
- 其余 order_status.&lt;display_status>.summary 与 NOT_TRACKED 以外的 order_reason.&lt;CODE>.summary 的包内默认 = 「{BR-TEXT-02 状态文案或 BR-TEXT-05 标题}，详情见卡片。」（即 BR-AI-07 的兜底拼法，例：order_reason.REFUND.summary =「订单已退款或取消，详情见卡片。」，AC-S1-44 ② 断言不变）；需要单独措辞时在上表加行。状态文案或标题带金额、日期等变量的不套拼法，必须在上表单列一行（2026-11-07 D10-882，如 CREDITED_PART_CLAWED）。这些包内默认要逐键写进契约字典 contracts/texts.default.json，不靠运行时拼。
- 自查：上表不含 BR-TEXT-13 禁用词（「佣金」只出现在 agent.disclaimer.commission 例外键），不含金额与日期变量（agent.suggest.clarify.price.\* 的固定价格区间是正文写明的例外）；summary 只说状态，不说「已返」「没返」类结论以外的推断（BR-AI-07）。agent.guide.\* 只说页面在哪里，不提页面里的数字、状态与链接（2026-10-05，D31）；agent.guide.account.\* 不承诺入口一定存在；agent.earnings.\* 不含数字与月份，金额只在收益卡上（D32）。
- 例：游客问「我昨天的订单返了吗」→ auth_required(login) 卡 + 「登录后才能查你的订单，点下方按钮登录。」。
- 例：模型与备用模型都超时 → 关键词出卡 + 「先按关键词为你找到这些商品，详情见卡片。」，不出现错误提示。
- 例（2026-10-05，D31、D32）：用户问「钱包在哪」→ 1 张 page_guide 卡（route=Wallet）显示「余额和提现入口都在钱包页。」与【去看看】，本轮没有其他文本；已绑手机用户问「我余额还有多少」→ 1 张 earnings_summary 卡 + 「你的收益情况见下方卡片，以钱包页为准。」；问「怎么改手机号」→ 不出卡，开关打开时文本为 agent.guide.account.phone，关闭时为 agent.guide.account.phone_off；「打开 https://…」→ 不出卡，文本 agent.guide.unavailable。

#### BR-TEXT-23 细则 · 账号与风控站内信

- 状态：已确认（拍板第二批 OPS-15：补风控状态变更、申诉结果、注销进度模板，只发站内信；OPS-12：说明页显示原因类别与申诉入口。模板与类别文字为代理起草，运营可改措辞）
- 默认值：下表
- 决策人：负责人（措辞：运营）
- 依赖平台能力：无
- 取代：无（规划/04 notify_template.code 原只有交易与提现类）
- 来源：BR-ID-27、BR-ID-31、BR-ID-36；规划/01 F-RISK-04、F-MSG；规划/04 §2.5；docs/changes/20261001-拍板第二批.md（OPS-12、OPS-15）；docs/changes/20261001-拍板第二批.md §8 ADD-07
- 需同步修改的规划文档：规划/04 §2.5 notify_template.code 增加 RISK_STATE_CHANGED、APPEAL_RESULT、DELETION_PROGRESS；规划/01 §4.2 页面清单补封禁说明页、申诉页；GET /v1/me 返回原因类别与 frozen_until（04 §6.1）（三处都已同步，2026-12-22 核对）

**原因类别**（字典 risk_reason.&lt;category>；后台封禁、冻结与订单风控作废时必选一项，内部原因与规则编号只在后台可见）

| category | 用户文案 |
| --- | --- |
| malicious_rights | 异常售后维权 |
| fraud_invite | 异常邀请行为 |
| abnormal_trade | 异常交易 |
| account_security | 账户安全核验 |
| other | 违反用户协议 |

**模板**（均为站内信，category=service，不受推送开关影响）

| code / 变体 | 触发（规则） | 模板 |
| --- | --- | --- |
| RISK_STATE_CHANGED frozen | risk_state 变为 frozen、未设到期（BR-ID-36） | 你的账户提现已暂停，原因：{reason_category}。详情可到钱包页查看。 |
| RISK_STATE_CHANGED frozen_until | risk_state 变为 frozen 且设了到期时间 | 你的账户提现已暂停至 {frozen_until}，原因：{reason_category}。详情可到钱包页查看。 |
| RISK_STATE_CHANGED unfrozen | frozen 到期或人工解除 → normal | 你的账户提现已恢复。 |
| RISK_STATE_CHANGED banned | risk_state 变为 banned（BR-ID-31） | 你的账号曾被限制使用，原因：{reason_category}。 |
| RISK_STATE_CHANGED unbanned | 解封（BR-ID-31、BR-ID-36）；申诉撤销封禁不发本变体，见 BR-ID-31 细则（D10-141）；`{need_reauth}` 在生成这条通知时用户的淘宝绑定为 invalid（解封后 ban 改为 invalid、需用户重新授权，BR-ID-20）时为「想拿淘宝返利，购买前需要重新完成淘宝授权。」（没授权也能买，只是没有返利，BR-ID-18）；淘宝绑定已重新授权（active）、仍被后台停用返利（blocked、admin_disable，只能由后台「恢复返利」解除）、没有淘宝绑定时都为空（其他联盟解封直接回 active，BR-ID-20，负责人 2026-10-18；2026-10-19 同步，原模板不分平台；2026-10-19 澄清触发条件，原写「在用户有淘宝绑定时」，按字面会在已重新授权或被停用返利时误提示，B1-12g） | 你的账号限制已解除。{need_reauth} |
| APPEAL_RESULT account_revoked | 账户申诉撤销（BR-ID-36）；撤销的是封禁时只发本条（BR-ID-31 细则），载荷带 need_reauth，`{need_reauth}` 取值同 RISK_STATE_CHANGED unbanned 那一句（复用同一文案键；2026-10-22 编排裁定 D10-141，代理补全的默认） | 你的申诉已通过，相关限制已解除。{need_reauth} |
| APPEAL_RESULT order_revoked | 订单申诉撤销（BR-ID-36） | 你对一笔订单的申诉已通过，返利将在复核后恢复。 |
| APPEAL_RESULT upheld | 申诉维持 | 你的申诉已处理，维持原处理结果。如有疑问请联系客服。 |
| DELETION_PROGRESS requested | 注销申请进入冷静期（BR-ID-27） | 注销申请已提交，{cancel_deadline} 前可在「设置 → 账号与安全」撤回。 |
| DELETION_PROGRESS cancelled | 撤回注销（BR-ID-27） | 已撤回注销申请，账号不会注销。 |
| DELETION_PROGRESS cancelled_negative | 冷静期满时余额为负，系统撤销注销（BR-ID-27，拍板第二批 §8 ADD-07，代理补全） | 你的账户有待抵扣金额 {amount}，注销申请已撤销。后续返利抵扣回正后可重新申请，如有疑问请联系客服。（2026-11-19 前写「待扣回金额」，按 BR-TEXT-01 改，编排追加裁定） |

- {frozen_until}、{cancel_deadline} 按 BR-TEXT-11 未来时间格式；{reason_category} 取上表文案；{amount} 按 BR-TEXT-10 格式化（待抵扣金额，BR-TEXT-01）。
- 改措辞的权限（第 2 轮评审后补，功能对照 G-76）：RISK_STATE_CHANGED、APPEAL_RESULT、DELETION_PROGRESS 三个模板（含全部变体）与原因类别 `risk_reason.<category>` 都是资金术语——提现暂停与恢复、返利恢复、待抵扣金额——改措辞须有后台权限点 `content.fund_terms`（BR-TEXT-12 细则「资金术语键」；2026-11-23 起不做二次验证，BR-ID-34），只有 `content.article` 的账号改不了；变量与含义照旧不能改。
- 封禁期间用户只能调 10006 白名单接口（BR-ID-31），banned 通知在解封后可见；封禁说明页显示「账号已被限制使用」、原因类别与【申诉】入口，申诉进度与结果在说明页经申诉接口查看；本人有可下载的个人信息副本时，说明页另显示副本入口（`risk_notice.data_copy_entry`，打开 `DataCopy`；副本的站内信在封禁期间看不到，BR-ID-40 细则「在 App 内下载」，编排裁定 D10-185，2026-10-23）。冻结只影响提现，钱包顶部提示按 BR-TEXT-01（「提现已暂停：{reason}」）；risk_state=frozen 时 {reason} 显示本条原因类别文案，有到期时间时附「，预计 {frozen_until} 恢复」。账户被风控冻结（risk_state=frozen）时，这条提示可以点击，进入 `RiskNotice` 的冻结态说明页（原因类别、有到期时间时的到期时间、申诉入口；封禁态与冻结态是同一页的两种状态，负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §4）；提现冻结记录（BR-WDR-05）等其他原因的提现暂停提示不在本句范围。
- 申诉结果站内信的落地（2026-11-09 编排裁定 D10-1183）：订单申诉（target_type=order）的 APPEAL_RESULT 点开进 OrderDetail{order_id}，order_revoked 与 upheld 都是；账户申诉没有落地。
- 不向用户显示申诉处理时限（负责人 2026-10-04 确认，docs/changes/20261004-设计稿第二批拍板.md §2）：申诉提交页、申诉进度（含处理中）与封禁 / 冻结说明页不显示申诉的处理时限或截止时刻，只说明会尽快处理；结果怎么告诉用户，订单和冻结的申诉写站内信（APPEAL_RESULT），封禁的申诉写在申诉进度页和「账号状态」页看（封禁期间打不开消息中心；APPEAL_RESULT 照发，解封后能看到）；BR-ID-36 的结案时限与 appeals.deadline_at 只作内部时限与超时告警，不变。冻结说明页的冻结到期时间（frozen_until）不是处理时限，照常显示。
- 注销进入 processing 后账号不能登录（BR-ID-27），不再发 DELETION_PROGRESS，也不另做免登录的进度查询；用户有疑问经企业微信联系客服，由客服在后台查（BR-ID-27 细则「注销处理中不另做免登录查询」，负责人 2026-10-06 确认；原写「进度只在注销进度页查询」，processing 时登不上、查不到）。
- 例：风控冻结用户并设 frozen_until=2026-11-30 00:00、类别 abnormal_trade → 站内信「你的账户提现已暂停至 11-30 00:00，原因：异常交易。详情可到钱包页查看。」；到期恢复后另发「你的账户提现已恢复。」。

- **个人信息副本的交付通知**（2026-10-24，admin 线 B1-27h 前置；代理补全的默认；不属于本条正文「只发站内信」的三类）：副本以 in_app_sms 方式交付（BR-ID-40 细则「交付（默认）」「在 App 内下载」）、状态变为 ready 时发下面两条；wecom_session 交付不发。两条都属「服务」类，正文都不带下载链接（BR-ID-40）。

| code | 渠道 | 模板 |
| --- | --- | --- |
| DATA_COPY_READY | 推送 + 站内（跳转 `DataCopy`） | 你申请的个人信息副本已生成，请在 {expires_at} 前进入副本页下载，提取码已通过短信发到你的绑定手机号。 |
| DATA_COPY_CODE | 短信（发到绑定手机号） | 【凑狸】你的个人信息副本提取码为：{code}，{expires_at}前有效，请勿告诉他人。 |

  - 变量：{expires_at} 按 BR-TEXT-11 未来时间写法，取副本过期时刻（BR-ID-30 ⑨）；{code} 为提取码。短信按 BR-TEXT-20 细则 68 字核对（含签名约 50 字）；模板须由负责人在阿里云申请（暂按「通知」类型，待实测，规划/09 CAP-X-09：若阿里云要求含提取码的模板走验证码类型、只许一个变量，就去掉 {expires_at}），审核通过后在后台登记（BR-TEXT-20 细则「短信渠道登记与后台渠道开关」），审核要求改措辞时只改文字、变量不变。
  - DATA_COPY_CODE 的短信不受用户「服务」类开关影响，后台只能换模板、不能关（同 `SMS_CODE`）；DATA_COPY_READY 的推送照常受用户「服务」类开关约束，站内信总是写入。

#### BR-TEXT-24 细则 · 平台标识素材的来源与替换

- 状态：已确认（负责人 2026-10-06 在对话中选「内置一套 + 后台可替换」，docs/changes/20261006-平台标识后台可替换.md）。**负责人确认的只有这一方向**；本细则其余内容（标识键、格式与大小、SVG 清洗、来源登记、预览、按平台出版本与立即发布不灰度、存储命名、客户端兜底与 H5 显示方式）都是代理补全的默认，可按 00 §8 第 ① 类调整；可在后台配置里调整的只有单张大小上限
- 默认值：下表
- 决策人：负责人（素材来源与是否替换：负责人或其指定的运营）
- 依赖平台能力：无；各平台品牌使用规范的具体要求以 `design/icons/platform/README.md` 登记的官方链接为准

标识键（`platform_icons` 的键与内置文件名的对应；新增平台按同样规则补行）：

| 标识键 | 平台 | 内置文件名 |
| --- | --- | --- |
| `taobao` | 淘宝 | `taobao` |
| `tmall` | 天猫 | `tmall` |
| `jd` | 京东 | `jd` |
| `pdd` | 拼多多 | `pinduoduo` |
| `wechat` | 微信 | `wechat` |
| `wechat_pay` | 微信支付 | `wechat-pay` |
| `alipay` | 支付宝 | `alipay` |
| `wecom` | 企业微信 | `wecom` |

上传与发布：

- 格式：后台上传的替换图为 SVG，或边长不小于 512px 的透明底 PNG；单张不超过 200KB（配置键 `content.platform_icon.max_bytes`，默认 204800）。内置兜底图（`design/icons/platform/`，随安装包与 H5 产物发布）用负责人提供的官方原图，SVG 或边长不小于 96px 的 PNG（界面最大 32pt，按 3 倍屏），保留原分辨率、不放大；小于 96px 的不用（2026-10-19 改，00 §8 第 ① 类：负责人提供的官方图多数小于 512px；原写法「格式：SVG，或边长不小于 512px 的透明底 PNG；单张不超过 200KB（配置键 `content.platform_icon.max_bytes`，默认 204800）」，内置文件与后台替换图用同一要求）。
- SVG 清洗分两步，先保真转换、再按白名单清洗：
  1. 转换：文档内的 `<use href="#id">`（含 `xlink:href`）展开成被引用元素的副本（带上 `x`、`y` 换算的变换），引用链有循环或指向外部的整份拒收；展开边复制边计数，累计元素超过 5000、引用嵌套超过 8 层、转换产物超过上传大小上限的 4 倍或转换耗时超过 2 秒，立即停止并整份拒收（不先生成完整副本再检查；均为代理补全的默认）；`style` 属性与 `<style>` 元素里的声明（只认简单的元素、类、id 选择器）改写成同名表现属性（`fill`、`stroke`、`stroke-width`、`stroke-linecap`、`stroke-linejoin`、`stroke-miterlimit`、`stroke-dasharray`、`opacity`、`fill-opacity`、`stroke-opacity`、`fill-rule`、`clip-rule`、`stop-color`、`stop-opacity`、`transform`）；出现上述以外的声明、复杂选择器、`@` 规则，或值里有本文档片段以外的 `url(...)`，无法保真改写的整份拒收，后台提示「请换一份不含样式表或外部引用的官方 SVG，或改传 PNG」。
  2. 白名单清洗：只保留绘图元素（`svg`、`g`、`path`、`rect`、`circle`、`ellipse`、`line`、`polyline`、`polygon`、`defs`、`linearGradient`、`radialGradient`、`stop`、`clipPath`、`mask`、`title`、`desc`）与它们的几何、填充、描边、变换属性；其余元素一律删除（含 `script`、`style`、`foreignObject`、`image`、已展开后的 `use`、`a`、`animate` / `set` 等动画元素、`font` 类元素），`on*` 事件属性与 `style` 属性删除。所有属性值里的地址引用（`href`、`xlink:href`、任何 `url(...)`，含 `fill`、`stroke`、`clip-path`、`mask`、`filter` 等表现属性）解析并规范化后只允许本文档内片段 `#id`，其余引用删除所在属性。
- 清洗后与原件不同的，后台显示「已清除不安全内容」并让操作人确认预览后再保存；不能解析的文件拒收。
- 显示上下文：后台预览与客户端都只把清洗后的文件当图片显示（H5 与后台用 `<img>`，原生用图片解码库），不内联进页面 DOM，不用 `<object>` / `<iframe>`；验收含：一张带外部 `url(...)` 与脚本的 SVG，清洗后渲染时不发出任何外部请求；一张用文档内 `use` 与样式类着色的正常 SVG，清洗前后在 16、24、32px 下逐像素比对无差异（允许抗锯齿误差）；一张无循环但层层成倍引用的 SVG（如 30 层、每层引用上一层两次），在上限内被拒收，转换进程内存与耗时不超出上述上限。
- 必填登记：来源页地址（官方品牌或素材下载页）与下载日期；缺任一项只能存草稿，不能发布。标注「仅限签约商户」「不得公开分发」的素材不上传（公开 CDN 可读）。
- 预览：浅色与深色底上的 16、24、32px 三档，旁边并排显示内置图，便于核对没有变形、裁切或改色。
- 发布与回滚：按平台各自出版本，发布即生效（不分灰度）；可回滚到任一历史版本，或「恢复内置」（下发里去掉该键）。发布、回滚、恢复内置都写审计。
- 存储：OSS `media` bucket，文件名用内容 SHA-256，长缓存；下发里带同一摘要。

客户端显示：

- 取 `/v1/config.platform_icons` 中对应键：有替换图时显示替换图，否则显示内置图。
- 原生（iOS、Android、鸿蒙）：下载图片字节，校验 SHA-256 一致后按摘要缓存再显示。
- H5：不读取图片字节，直接用 `<img src>` 加载下发的 `url`（文件名即内容摘要，取值由服务端保证）；`media` CDN 域名要写进 App 内入口内容安全策略的 `img-src`（03 §8.3），`connect-src` 不放宽；`img` 的 `error` 事件触发时换成内置图。
- 原生：下载失败、HTTP 非 200、摘要不符、解码失败时显示内置图。H5：图片加载或解码失败（`error` 事件）时显示内置图；不判 HTTP 状态与摘要。各端：替换图加载完成前先显示内置图，不留空白；不在本次会话内反复重试（下次取配置时再试），不提示用户。
- 读屏名称始终是平台中文名（如「淘宝」），不随图片变化。
- 标题前的实底平台文字标签（规划/03 §10.2 `PlatformBadge` 标题标签形态，负责人 2026-11-05，docs/changes/20261105-商品详情v3定稿.md）是文字加底色，不是标识图，不走本条的图片替换；字取上表平台中文名（BR-TEXT-14 表 C `platform.tag.*`）。商品详情店铺块的头像在没有店铺 logo 时用本条的平台标识图（天猫图暂缺时用通用店铺图标，规划/06 Q-E7）。

例：运营上传新版 `alipay` SVG，登记来源页与下载日期后发布 → 用户下次取配置后看到新图；CDN 故障时仍看到包内支付宝图；运营点「恢复内置」→ 下发去掉 `alipay`，全部回到包内图。

#### BR-TEXT-25 细则 · 后台字典 / 状态中文名

- 状态：默认假设（2026-10-18 后台缺口审计 §3-7 新增，`docs/changes/20261018-后台缺口审计回写.md`；183 张后台画板各自拟名，没有归属处）
- 默认值：下表；表里没有的枚举先显示编码
- 决策人：代理可自定（措辞属实现选择；用户可见文案不在本条）
- 依赖平台能力：无
- 来源：规划/04 §2.3、§2.4、§2.5 各枚举（本条只给中文名，不新增、不改写任何枚举值）；BR-FUND-04、12、22、24；BR-WDR-10、29、30；BR-ATTR-02、18、30；BR-ID-24、31、36；BR-CALC-22；BR-CALC-04、05；BR-PAY-01、05、06、07；BR-ID-01；BR-PROD-10；规划/04 §2.1；规划/03 §4.1；01 F-ADM-03、06、07、08、16、18（2026-12-22 补 BR-CALC、BR-PAY、BR-ID-01、BR-PROD-10、04 §2.1 与 03 §4.1，编排 D10-4322，后台体检剩余项）

规则：

- 字典键 `admin_dict.<enum>.<code>`：`<enum>` 用 规划/04 §2 的枚举名或「表.列」原名，编码取 04 的原值、原大小写；本条不定义枚举，04 改枚举时本表随之改行。下发走后台字典只读接口（形状 规划/04 §6.6 `dict`），缺键时显示编码并在开发态告警。
- 修改走内容「字典」页（该页已在「配置中心」里，规划/01 F-ADM-14）；权限按 BR-TEXT-12 细则「资金术语键」的键级归类执行：本表里命中资金术语认定的键（提现、打款、调账、核销、差错单、月结等状态名）归 `content.fund_terms`、存前后值（2026-11-23 起不做二次验证，BR-ID-34），其余归 `config.general`；每个 `admin_dict.*` 键同样要落在 `specs/fund-term-keys.yaml` 的某一段，未归类的按资金术语保守处理（BR-TEXT-12 细则）。本条不给后台中文名任何整组豁免。
- 画板与前端只能引用本表；新增枚举值时先在 04 加值、本表加行（可标「契约线补」），再出画板。
- 同一编码在不同页面用同一个中文名；需要缩写时用本表「短名」列，不另起名。
- 后台前端只经字典取枚举中文名（2026-12-22 补，编排 D10-4322，后台体检剩余项）：字典已有键的枚举，页面一律按 `admin_dict.<enum>.<code>` 取名，缺键照上文显示编码；代码仓库后台的页面文案文件不得为这些枚举另设中文名表，作回退、作单元测试对照都不行（测试直接读后台字典的默认文件）。枚举名嵌进句子、开关名或对话框选项时嵌入字典名；本表该行没有「短名」的用全称，不另起简称。字典与本表不一致时以本表为准，改字典。

取值表（已知项；「契约线补」= 编码尚未在契约落定，补齐前显示编码）：

| 枚举（规划/04 原名） | 编码（04 原值） | 后台中文名 | 短名 | 备注 |
| --- | --- | --- | --- | --- |
| `admin_adjustments.status` | PENDING / APPROVED / REJECTED / CANCELLED | 待批准 / 已生效 / 已驳回 / 已撤回 | — | 红冲是关联原单的另一张调账单，不是状态（BR-FUND-24）；详情页对已被红冲的原单加「已红冲」标记 |
| `settle_batch.status` | DRAFT / CONFIRMED / EXECUTING / PARTIAL / DONE / CANCELLED | 待确认 / 已确认 / 执行中 / 部分完成 / 已完成 / 已取消 | — | BR-FUND-04 细则「结算批次迁移表」 |
| `settle_batch.kind`（结算批次类型；规划/04 §3.2 `settle_batches.kind`） | main / supplement | 首批 / 补充批次 | — | BR-FUND-04 细则「确认人权限」「补充批次」：首批由系统在月结账单日随账单生成，补充批次由 finance 对同一账单手动发起；月结账单页批次列用（2026-12-22 补登，编排 D10-4326，后台体检剩余项；00 §8 第 ① 类） |
| `settle_mode` | IMMEDIATE / SCHEDULED | 立即执行 / 定时执行 | 立即 / 定时 | BR-FUND-04 |
| `recon_diff_type` | union_mismatch / channel_mismatch / ledger_mismatch / platform_restore / month_end_unbalanced / settle_amount_mismatch / settle_missing / appeal_restore / estimate_changed_after_credit / pay_mismatch / pay_anomaly / blacklist_after_credit | 联盟对账不一致 / 通道对账不一致 / 账实不符 / 平台恢复 / 月末三项不平 / 月结金额不一致 / 应结未结 / 申诉恢复 / 入账后预估变化 / 收款对账不一致 / 收款异常 / 已入账订单命中黑名单待复核 | — | 04 §2.5 全集；BR-FUND-22、23、BR-WDR-23、BR-PAY-07、BR-ATTR-26（`blacklist_after_credit` 2026-11-20 补登，中文名取契约 `contracts/enums/fund.yaml` 现有说明） |
| `recon_diffs.source` | R1 / R2 / R3 / R4 | 联盟对账 / 通道对账 / 内部日终 / 收款对账 | — | — |
| `recon_diff_status` | open / processing / adjusted / written_off / closed | 待处理 / 处理中 / 已调账 / 已核销 / 已关闭（不处理） | — | BR-FUND-22 |
| `withdrawals.review_mode` | auto / manual | 自动到账 / 人工审核 | 自动 / 人工 | BR-WDR-30 |
| `withdrawals.auto_decision.failed_conditions[]`（转人工原因列） | disabled / max_amount / outside_window / first_withdrawal / frozen_balance / same_day / payee_daily_count / payee_monthly_count / user_daily_count / user_monthly_count / warn_high_commission / warn_invalid_ratio / warn_withdraw_received / platform_daily_max / minor / channel_disabled / risk_flag:&lt;code> / w2_guard | 自动到账关闭 / 超单笔自动上限 / 不在自动时段 / 首次提现 / 有冻结金额 / 当日已有提现到账 / 收款账号当日次数超 / 收款账号当月次数超 / 本人当日次数超 / 本人当月次数超 / 高佣预警 / 失效占比预警 / 提现收益比预警 / 平台当日上限 / 未成年 / 通道关闭 / 阻断标签（后接标签中文名） / 执行前置未过 | — | 编码沿用 BR-WDR-30 细则「判定顺序与记录」，本表只补中文名；契约字典已有（CT-02w 旧 #947，2026-10-20） |
| `withdrawal_status` | PENDING_REVIEW / APPROVED / PAYING / PAID_API / PAID_MANUAL / REJECTED / FAILED | 待审核 / 已通过待打款 / 打款中 / 接口打款成功 / 线下打款成功 / 已驳回 / 打款失败 | — | 用户侧文案另按 BR-TEXT-06 |
| `withdrawals.risk_flags[].code` | first_withdrawal / credited_today / same_device_multi_account / invalid_ratio_60d / high_commission_ratio_60d / withdraw_vs_received / had_negative / recon_diff / blacklist_hit / payee_prev_other_user / risk_calc_failed | 首次提现 / 当日有入账 / 同设备多账号 / 60 天失效占比高 / 60 天高佣占比高 / 30 天提现额与 60 天确认收货返利比例异常 / 曾负余额 / 有对账差错 / 命中黑名单 / 收款账号曾属他人 / 风险计算失败 | — | BR-WDR-29 ①–⑩ 与 risk_calc_failed；命中 `withdraw.auto_payout.risk_block_flags` 的另标「转人工」（BR-WDR-30 ⑫） |
| `claim_status` | submitted / auto_matched / manual_review / approved / rejected / cancelled | 已提交 / 自动匹配待确认 / 人工审核中 / 已通过 / 已驳回 / 已取消 | — | BR-ATTR-18、BR-ATTR-30 |
| `claim_reject_reason` | NO_EVIDENCE / EXPIRED_CLICK / NOT_TRACKED / OTHER_TLJ / FRAUD / OTHER / NOT_IN_POOL / ORDER_INVALID | 缺少证据 / 点击已过期 / 未跟单 / 他人淘礼金 / 欺诈 / 其他 / 不在未归因池（系统专用） / 订单已失效（系统专用） | 用户侧取字典 `claim_reject_reason.<CODE>.title`（BR-TEXT-09 CLAIM_RESULT） | BR-ATTR-30；编码表与契约 `contracts/enums/order.yaml` 一致；前 6 个客服可选，后 2 个系统专用（2026-10-19 回写，后台第 1 批 CT-24） |
| `export_status` | pending / running / done / failed / expired / cancelled | 排队中 / 生成中 / 已完成 / 失败 / 已过期 / 已取消 | — | 规划/04 §6.6 `exports`；取值 BR-ID-42 |
| `union_accounts.auth_status` | active / expiring / expired | 有效 / 即将到期 / 已过期 | — | BR-ID-24；规划/04 §3.2 `union_accounts` |
| `union_accounts.last_probe_ok`（探测结果） | true / false | 探测正常 / 探测失效 | — | 失效时并列显示 `last_probe_error` 原文与 `last_probe_at`；ADD-08 |
| `risk_state` | normal / frozen / appealing / banned | 正常 / 已冻结 / 申诉中 / 已封禁 | — | BR-ID-31、36；后台用户列表、详情与风控筛选同用本行（2026-12-22 统一，编排 D10-4322，后台体检剩余项）；状态名用「已冻结」「已封禁」，与同一行的【冻结】【封禁】操作按钮区分（2026-12-22 改，编排 D10-4333） |
| `appeal_status` | processing / upheld / revoked | 处理中 / 维持 / 已撤销 | — | BR-ID-36 |
| `risk_action` | pass / manual_review / block / void_commission | 通过 / 转人工 / 拦截 / 作废佣金 | — | BR-ID-36；规则清单页的「处置」列 |
| `bad_debt_writeoff.status` | PENDING / APPROVED / CANCELLED | 待批准 / 已核销 / 已取消 | — | BR-FUND-12 |
| `commission_rules.status` | draft / published / revoked | 草稿 / 已发布 / 已撤销 | — | BR-CALC-22 |
| `union_pids.status` | pending / active / retired | 待确认 / 启用 / 停用 | — | BR-ATTR-02 |
| `pid_scene`（推广位场景；契约 trade.yaml 名） | self_buy / agent / share / taolijin / fallback / query | 自购 / AI 助手 / 分享 / 淘礼金 / 兜底 / 查价 | — | BR-ATTR-08；联盟账号页「推广位」页签的场景列、筛选与登记下拉；列表里编码作次要文字同格保留（2026-12-20 补登，F1-08cx，体检 A2-11；六个都已在契约字典 `admin_dict.pid_scene`，后四个由 F1-08cx #1253 补进；「AI 助手」沿用认领审核页同名来源的叫法；00 §8 第 ① 类） |
| `buy_type`（购买类型；契约 trade.yaml 名） | self / share | 自购 / 分享 | — | BR-ATTR-08；订单详情「归属信息」，编码作次要文字同格保留；叫法照契约 `contracts/enums/trade.yaml`（2026-12-29 补登，B1-08zzp；00 §8 第 ① 类） |
| `scene_basis`（来源依据：购买类型凭什么判定；契约 trade.yaml 名） | pid / param / link / fallback | 推广位 / 推广参数 / 转链记录 / 兜底 | — | BR-ATTR-09；订单详情「归属信息」，编码作次要文字同格保留；叫法照契约 `contracts/enums/trade.yaml`（2026-12-29 补登，B1-08zzp；00 §8 第 ① 类） |
| `user_basis`（归属依据：归属用户从哪里来；契约 trade.yaml 名） | param / claim / admin | 推广参数 / 找回 / 管理员 | — | BR-ATTR-09；订单详情「归属信息」，编码作次要文字同格保留；叫法照契约 `contracts/enums/trade.yaml`（2026-12-29 补登，B1-08zzp；00 §8 第 ① 类） |
| `scene`（转链来源；契约 trade.yaml 名） | search / detail / home_card / feed / clipboard / agent / share / h5 / push / taolijin / watch_alert / share_ext / wechat_bot / mcp | 搜索结果 / 商品详情 / 首页卡片 / 信息流 / 剪贴板识别 / AI 助手 / 分享 / H5 / 推送 / 淘礼金 / 关注提醒 / 分享扩展 / 微信入口 / MCP | — | BR-ATTR-08；订单详情「转链记录」的场景列，编码作次要文字同格保留；watch_alert 为预埋（开关关闭），share_ext、wechat_bot、mcp 为 P1，先登名字不代表已上线（2026-12-22 补登，体检收尾 (k)；「AI 助手」与 `pid_scene` 同名；找回审核页的来源列同用本行，2026-12-22 统一；00 §8 第 ① 类） |
| `risk_rules.scene`（风控规则场景；契约为开放文本，没有固定清单） | register / withdraw / withdrawal / payout_account / blocked_request / invite_relation / order | 注册与登录 / 提现 / 提现 / 收款账户 / 其他请求 / 邀请关系 / 订单 | — | BR-ID-36；风控规则清单的「场景」列，编码作次要文字同格保留；表里没有的取值照本条缺键规则显示编码。取值按代码仓主干各写入方盘点（2026-12-22）：register 同时用于登录（登录请求按注册类型记）；提现入口统一写 withdraw（BR-ID-36 细则「规则的场景编码」，2026-12-22，编排 D10-4322，后台体检剩余项），withdrawal 是旧写法，迁移后不再写入，字典键保留作兜底；00 §8 第 ① 类 |
| `export_resource`（导出任务来源；契约 admin.yaml 名） | users / audit_logs / tax_withdrawals / ledger / orders | 用户列表 / 操作日志 / 涉税季度导出 / 余额流水 / 订单列表 | — | 规划/04 §6.6 `exports`；导出记录页的来源筛选与「资源」列；与后台现有文案逐字相同（F1-08cx），导出记录页已改读后台字典（F1-08czb #1262，2026-12-22）（2026-12-22 补登；00 §8 第 ① 类） |
| `risk_rules.status` | enabled / disabled | 启用 / 停用 | — | BR-ID-36 细则「规则清单的启停」；规划/04 §3.2 `risk_rules`（2026-10-22，代理补全的默认） |
| `order_sync_requests.mode` | window / order_nos | 按时间窗 / 按订单号 | — | 规划/04 §6.6 `order-syncs`（2026-10-22，代理补全的默认） |
| `order_sync_requests.status` | queued / running / done / failed | 排队中 / 同步中 / 已完成 / 失败 | — | 同上 |
| `rights_imports.kind` | rights / punish / channel | 维权单 / 违规单 / 渠道单 | — | 规划/01 F-ORD-10；规划/04 §6.6 `rights-imports`（2026-10-22，代理补全的默认） |
| `rights_imports.time_basis` | paid / received | 付款时间 / 收货时间 | — | BR-FUND-06 细则「维权导入任务」（同上） |
| `rights_imports.status` | queued / running / done / failed | 排队中 / 导入中 / 已完成 / 失败 | — | 同上 |
| `rights_import_failure_reason` | invalid_row / order_not_found / sub_order_no_missing / received_at_missing / platform_mismatch | 行格式不对 / 订单不在本系统 / 缺子订单号 / 无收货时间 / 平台不符 | — | BR-FUND-06 细则「维权导入任务」；编码已入契约（CT-24n 旧 #1400，2026-10-23；代理补全的默认） |
| `admin_union_auth_sessions.status` | pending / succeeded / failed / expired | 授权中 / 已完成 / 失败 / 已过期 | — | BR-ID-24 细则；规划/04 §3.2（2026-10-22，代理补全的默认） |
| `personal_data_copy_status` | pending / running / ready / delivered / failed / expired / cancelled | 排队中 / 生成中 / 待交付 / 已交付 / 失败 / 已过期 / 已取消 | — | BR-ID-40 细则、BR-ID-30 ⑨；规划/04 §2.5；编码照契约 `contracts/enums/identity.yaml`（2026-11-01，后台客服代办三对话框定稿第 7 项（Jev A 0.78），照定稿画板叫法，`docs/changes/20261101-后台客服代办三对话框定稿.md`） |
| `personal_data_copy_delivery` | in_app_sms / wecom_session | 站内信 + 短信提取码 / 企业微信会话 | — | BR-ID-40 细则；规划/04 §2.5（同上） |
| `admin_adjust_sub_type`（调账原因码） | RESTORE / RECON_FIX / PAYOUT_RECOVERY / ACCOUNT_CLOSED / OTHER | 订单恢复 / 对账修正 / 打款追回 / 注销余额转平台收入 / 其他 | — | 含义与流程只在 BR-FUND-24 维护；RESTORE 含申诉恢复（BR-FUND-22）（2026-11-02 D10-534 ⑬，代理补全的默认） |
| `union_receipt_method`（联盟回款登记方式；契约 fund.yaml 名） | ADMIN_ENTRY / R1_RECON | 后台录入 / 对账确认 | — | BR-FUND-20 细则「联盟回款凭证」；同一笔回款只登记一条（2026-11-02 D10-538 ⑭，同上） |
| `union_receipt_cash_account`（回款账户；契约 fund.yaml 名） | CASH_ALIPAY / CASH_BANK | 企业支付宝 / 企业对公银行账户 | 支付宝 / 对公账户 | BR-FUND-20；银行卡通道未开通时不接受 CASH_BANK（同上） |
| `admin_fund_water_level`（资金台账水位结论；契约 fund.yaml 名） | normal / low | 正常 / 水位低 | — | BR-WDR-18；字段为 null（W 或 P 缺、W 过期）时不下结论、显示「—」，未回款超告警线不在此枚举（同上） |
| `agreements.type`（协议类型；契约 openapi `AgreementType`） | privacy / agreement / labor_agreement / sdk_list / collect_list | 隐私政策 / 用户协议 / 劳务协议 / SDK 清单 / 个人信息收集清单 | — | BR-ID-12、BR-WDR-31；规划/04 §3.2 `agreements`、§6.2；后台「协议版本」页用（2026-12-18 D10-4202 ⑦，代理补全的默认；叫法取 01 §4.2 `Agreement` 行与 BR-WDR-31） |
| `pay_anomaly_status`（异常收款状态，即 `pay_anomalies.status`；后台代码用名，契约线补进 pay 枚举） | open / refunded / closed | 待退款 / 已退款 / 已关闭 | — | BR-PAY-05、06、07；open 含部分已退（未退完前一直是 open，已退多少看「已退」列，不另设状态），refunded 为已全额退回；closed 何时进入由 BR-PAY 定（目前没有写入方），本行只给中文名；「已退款」与支付单页按已退金额推导的叫法同字（2026-12-22，编排 D10-4322，后台体检剩余项；00 §8 第 ① 类，代理补全的默认） |
| `pay_query_attempt_result`（渠道请求记录的结果，即 `pay_query_attempts.result`；04 §2.4 为自由字符串、不作枚举，本行只给服务端已知写入值的中文名） | prepay / paid / not_paid / closed / not_exist / accepted / success / processing / failed / unknown | 已下单 / 已支付 / 未支付 / 已关闭 / 渠道无此单 / 已受理 / 成功 / 处理中 / 失败 / 结果未知 | — | 与同一记录的 `pay_query_attempt_kind` 一起看：prepay 只见于下单（下单记在 kind=query 的记录上，请求摘要里区分），accepted 只见于退款提交，success、processing、failed 只见于退款查询，unknown 为渠道无应答或调用异常；已支付、已关闭与 `pay_order_status` 同名，成功、处理中、失败与 `pay_refund_status` 同名；表外的值照常显示编码，不当错误（同上） |
| `pay_biz_type`（支付单业务类型，即 `pay_orders.biz_type`；后台代码用名） | 生产无；非生产只有 test_item（BR-PAY-01 细则，只用于联调与验收） | test_item 照缺键规则显示编码 | — | 每新增一个生产业务类型（BR-PAY-01 细则「业务类型登记的内容」），与它自己的规则条目同批在本表补一行中文名；补齐前显示编码（同上） |
| `app_store`（商店键，即 `app_versions.default_store` 与 `store_listings[].store` 的取值；键表在代码仓库商店对照表） | 契约线补（iOS、华为、鸿蒙三家的键都未定） | App Store / 华为应用市场 / 鸿蒙系统应用市场 | — | BR-ID-01 细则「【去更新】打开哪家商店与保存前的核对」；规划/03 §4.1；键按各商店官方文档定下后由契约线补 `admin_dict.app_store.<key>`；Android 通用包上架哪些商店未定，定了再逐家加行（同上） |
| `platform`（平台编码；契约 platform 枚举名） | taobao / jd / pdd / meituan / vip / douyin / eleme / kuaishou / suning | 淘宝 / 京东 / 拼多多 / 美团 / 唯品会 / 抖音 / 饿了么 / 快手 / 苏宁 | — | 叫法取 04 §2.1「平台」列；天猫商品同属 taobao、按 shop_type 区分（BR-PROD-10），平台名只写「淘宝」，与后台各页现有平台名逐字相同；平台标识键（含 tmall）另见 BR-TEXT-24（同上） |
| `pay_channel`（收款渠道；契约 pay 枚举名） | wechat_pay / alipay | 微信支付（APP 支付） / 支付宝（App 支付） | — | BR-PAY-01；规划/04 §2.4；支付单页渠道列与紧急开关页 `pay.channel_enabled.<pay_channel>` 的开关名（嵌入时用全称）；与提现打款通道无关（2026-12-22 补登，中文名取契约与后台字典现有写法；同上） |
| `beneficiary_role`（受益角色；契约 fund 枚举名） | self / share / direct / indirect | 本人自购 / 分享者 / 直推上级 / 间推上级 | — | BR-CALC-04、05；规划/04 §2.5；订单详情「分佣明细」与月结账单的受益角色列（2026-12-22 补登，同上） |
| `withdraw_reject_reason`（提现驳回原因；契约 fund 枚举名） | RISK_SUSPECT / ORDER_ABNORMAL / PAYEE_INFO_INVALID / USER_REQUEST / OTHER / NEGATIVE_BALANCE | 风险嫌疑 / 订单异常 / 收款信息无效 / 用户申请撤销 / 其他 / 余额为负（系统专用） | — | BR-WDR-10；规划/04 §2.4；前 5 个审核人可选，NEGATIVE_BALANCE 系统专用；用户侧文案另见 BR-TEXT-08；提现详情与驳回对话框的原因名（2026-12-22 补登，同上） |
| `admin_withdrawal_display_status`（后台提现列表的显示状态；契约 admin 枚举名） | pending_review / waiting_auto_payout / pending_handle / paying / paid_auto_system / paid_auto_review / paid_manual / rejected / failed | 等待审核 / 等待自动打款 / 等待处理 / 打款中 / 自动成功 · 系统自动 / 自动成功 · 审核自动 / 手动成功 / 审核驳回 / 提现失败 | — | BR-WDR-08 细则；由状态、审核方式与挂起原因推导，不是新的提现状态（2026-12-22 补登） |
| `withdrawal_hold_reason`（执行受阻退回待打款的原因，即 `withdrawals.hold_reason`） | payout_disabled / queue_paused / channel_disabled / member_blocked / single_cap / daily_cap / payer_side_after_transfer | 打款开关关闭 / 打款队列暂停 / 该收款方式的打款通道关闭或暂停 / 用户受限 / 单笔上限 / 单日上限 / 转账后付款方问题 | — | BR-WDR-13、17、33；规划/04 §2.4（2026-12-22 补登） |
| `withdrawal_blocked_reason`（即 `withdrawals.blocked_reason`） | NEGATIVE_BALANCE | 用户余额为负 | — | BR-WDR-05 (a)；规划/04 §2.4（2026-12-22 补登） |
| `withdraw_hold_kind`（提现冻结类别，即 `withdraw_holds.reason`） | manual / recon_diff / ledger_mismatch / manual_failed_watch | 人工冻结 / 对账差异 / 账务差异 / 人工失败观察 | — | BR-WDR-05、BR-WDR-15、BR-FUND-19；规划/04 §2.4（2026-12-22 补登） |
| `ledger_type`（用户流水类型） | REBATE_CREDIT / SHARE_CREDIT / REFERRAL_CREDIT / CLAWBACK / SETTLE_ADJUST / REWARD / ADMIN_ADJUST / WITHDRAW_FREEZE / WITHDRAW_RETURN / WITHDRAW_PAID / WITHDRAW_FEE / TAX_WITHHOLD / BAD_DEBT_WRITEOFF | 自购返利入账 / 分享收益入账 / 邀请分佣入账 / 订单扣回 / 结算补差 / 活动奖励 / 人工调账 / 提现冻结 / 提现退回 / 提现出金 / 提现手续费 / 代扣个税 / 负余额核销 | — | BR-FUND-15；规划/04 §2.4；用户侧名称另见 BR-TEXT-19（2026-12-22 补登） |
| `ledger_sub_account`（流水所在子户） | available / frozen | 可用 / 冻结 | — | BR-FUND-15、BR-FUND-16（2026-12-22 补登） |
| `referral_credit_sub_type`（邀请分佣入账的细分） | DIRECT / INDIRECT | 直推 / 间推 | — | BR-FUND-15；规划/04 §2.4（2026-12-22 补登） |
| `clawback_sub_type`（扣回的细分） | FULL / PART_REFUND / RIGHTS / PUNISH | 全额扣回 / 入账后部分退款 / 维权 / 处罚 | — | BR-FUND-08；规划/04 §2.4（2026-12-22 补登） |
| `settle_adjust_sub_type`（结算补差的细分） | SETTLE_DIFF / PRICE_COMPARE / PRICE_PROTECT | 结算差异 / 比价 / 价保 | — | BR-FUND-09、BR-CALC-14；规划/04 §2.4（2026-12-22 补登） |
| `reward_sub_type`（活动奖励的细分） | newbie / checkin / invite | 新人 / 签到 / 邀请 | — | BR-FUND-15；规划/04 §2.4（2026-12-22 补登） |
| `settle_bill.status`（月结账单状态；契约 `admin_settle_bill_status`） | generating / issued / scheduled / settling / settled | 出账中 / 已出账 / 待结算 / 结算中 / 已结算 | — | BR-FUND-04 细则「月结账单状态」；由批次推导、不入库（2026-12-22 补登） |
| `settle_batch_item.item_type`（批次明细类型） | order / beneficiary | 子订单行 / 受益人补记项 | — | BR-FUND-04 ⑫；规划/04 §2.5（2026-12-22 补登） |
| `settle_batch_item.result`（批次明细结果） | credited / skipped / deferred | 已入账 / 已跳过 / 受益人暂缓，待补记 | — | BR-FUND-04 ⑫；规划/04 §2.5；还没执行时该列为空，不是一个取值（2026-12-22 补登） |
| `platform_status`（联盟侧订单状态） | DEPOSIT_PAID / PAID / RECEIVED / SETTLED / INVALID | 预售已付定金 / 已付款 / 已收货 / 联盟已结算 / 已失效 | — | BR-FUND-02；规划/04 §2.3；SETTLED 不表示已回款（2026-12-22 补登） |
| `rebate_status`（返利状态） | UNATTRIBUTED / ESTIMATED / WAITING / CREDITED / VOID / CLAWED_BACK | 未归因 / 预估 / 等待结算 / 已结算入账 / 已作废 / 已扣回 | — | BR-FUND-01；规划/04 §2.3；用户侧文案另按 BR-TEXT-02（2026-12-22 补登） |
| `order_hold_reason`（订单暂停入账的原因，即 `orders.hold_reason`） | RISK / CS / UNMAPPED_STATUS | 风控暂停入账 / 客服暂停入账 / 平台状态码未识别 | — | BR-FUND-06、BR-FUND-02；规划/04 §2.3；第三个后台字典还没有，这里的叫法是代理补全的默认，契约线补（2026-12-22 补登） |
| `pay_order_status`（支付单状态，即 `pay_orders.status`） | PENDING / PAID / CLOSED | 待支付 / 已支付 / 已关闭 | — | BR-PAY-02；规划/04 §2.4（2026-12-22 补登） |
| `pay_refund_status`（退款状态，即 `pay_refunds.status`） | PROCESSING / SUCCESS / FAILED | 处理中 / 成功 / 失败 | — | BR-PAY-06；规划/04 §2.4（2026-12-22 补登） |
| `pay_refund_target_type`（退款对象） | pay_order / pay_anomaly | 支付单 / 异常收款 | — | BR-PAY-06 ①；规划/04 §2.4（2026-12-22 补登） |
| `pay_refund_reason`（退款原因码，即 `pay_refunds.reason_code`） | USER_REQUEST / DUPLICATE_PAYMENT / ANOMALY_RECEIPT / RECON_DIFF / OTHER | 用户申请退款 / 重复支付 / 异常收款退回 / 对账差错 / 其他 | — | BR-PAY-06；后台退款必须选原因码（2026-12-22 补登） |
| `pay_query_attempt_kind`（渠道请求记录的类别，即 `pay_query_attempts.kind`） | query / close / refund / refund_query | 查询 / 关单 / 退款 / 退款查询 | — | BR-PAY-04、05、06；规划/04 §2.4（2026-12-22 补登） |
| `notify_template_code`（通知模板编码） | ORDER_TRACKED / ORDER_INVALID / CREDITED / CLAWBACK / SETTLE_ADJUSTED / WD_SUCCESS / WD_REJECTED / WD_FAILED / WD_OVERDUE / CLAIM_RESULT / BALANCE_CORRECTED / BALANCE_ADJUSTED / RISK_STATE_CHANGED / APPEAL_RESULT / DELETION_PROGRESS / DATA_COPY_READY / DATA_COPY_CODE / SMS_CODE / UNION_AUTH_EXPIRING / UNION_AUTH_EXPIRED / CAMPAIGN_STARTING（活动即将开始，只发站内信，2026-12-27） | 订单已跟单 / 订单失效 / 月结批次入账 / 扣回 / 结算调整 / 提现成功 / 提现驳回 / 提现失败 / 提现审核超时 / 找回结果 / 余额被重算纠正 / 人工调账调减 / 风控状态变化 / 申诉结果 / 注销进度 / 个人信息副本已生成 / 个人信息副本提取码 / 短信验证码 / 站长授权即将到期 / 站长授权已过期 | — | 规划/04 §2.5 `notify_template.code`；模板正文只在 BR-TEXT-09、20、23 维护（2026-12-22 补登） |
| `client_platform`（客户端平台） | ios / android / harmony / h5 / admin | iOS App / Android App / 鸿蒙 App / App 内或 App 外 H5 / 管理后台 | — | 规划/04 §5（2026-12-22 补登） |
| `install_channel`（安装包渠道；请求头 X-Channel） | appstore / official / huawei / agc | iOS App Store / Android 通用包 / 华为渠道 Android 包 / 鸿蒙 AGC | — | 规划/04 §5（2026-12-22 补登） |

- 例：差错单列表「类型」列显示「通道对账不一致」，详情页按 BR-TEXT-18 双列显示 `channel_mismatch`「通道对账不一致」；用户侧看不到差错单。
- 例：契约线把 `claim_reject_reason` 定为 5 个编码 → 在本表补 5 行中文名，前端不改代码、画板按本表更新。
- 需同步修改的规划文档：规划/01 F-ADM-06、08（已同步 2026-10-18）；规划/04 §6.6 字典指针与 `dict` 资源（已同步 2026-10-18）；design/ 后台画板（状态文字按本表统一，待补画板时处理）。

#### BR-TEXT-26 细则 · 首页弹窗的动效与兜底

- 状态：已确认（负责人 2026-10-21 在对话中确认，docs/changes/20261021-首页弹窗动效与搜相似商品.md §1）。**负责人确认的是**：弹窗可配 Lottie 动效并配静态兜底图、两者由运营在后台上传、三端用现成播放库、播放不超过 3 秒、加载失败 / 网速慢 / 系统「减弱动态效果」三种情形显示兜底图、关闭按钮从弹窗出现时就可点。本细则其余内容（文件要求与校验、预取与就绪判定、播放细节、各端读取「减弱动态效果」的方式、后台预览）是代理补全的默认，可按 00 §8 第 ① 类调整
- 默认值：下文
- 决策人：负责人（动效方向、3 秒上限、兜底情形）；文件要求与播放细节代理可自定
- 依赖平台能力：无联盟能力。三端 Lottie 播放库的选型与版本、各端读取「减弱动态效果」设置的接口，在 APP-11 / HM-07 接入时按官方文档核对，结果登记在 规划/03 §6.3；未核对的不写成能力
- 来源：负责人 2026-10-21 对话；01 F-HOME-08（拍板第二批 TECH-12）；03 §6.2 第 5 步预取；BR-TEXT-24（同类「远程素材 + 本地兜底」的做法）

素材与校验（后台上传时服务端按下列要求校验文件，保存首页配置时再核对引用；不合格返回 20001，`data.fields` 指向该字段；形状见 规划/04 §6.2「首页弹窗卡 `popup`」与 §6.6 `pages`）：

- 动画文件：Lottie JSON（After Effects 经 Bodymovin 导出）一份，不超过 300KB；能解析为 JSON 对象且含 `v`、`fr`、`ip`、`op`、`w`、`h`、`layers`；时长 =（`op` − `ip`）÷ `fr`，须大于 0 且不超过 3 秒；不得引用外部文件——`assets` 里的图片只能内嵌（data URI）或不用，出现网址或相对路径的整份拒收。dotLottie 等打包格式不收。
- 静态兜底图：要求与只配静态图时的弹窗图相同；配了动画就必须有兜底图。只配静态图、不配动画的弹窗照旧。
- 宽高比：动画画布 `w`:`h` 与兜底图宽高比相差超过 2% 时，后台表单提示、不拦截；客户端按兜底图的宽高比定弹窗尺寸，动画按比例缩放、居中显示。
- 存储：OSS `media`，文件名用内容 SHA-256，长缓存；下发带同一摘要（同 BR-TEXT-24）。

客户端（三端原生；首页弹窗只由原生渲染，H5 不涉及）：

- 预取：拿到首页配置后，与首屏图片一起预取兜底图与动画文件（规划/03 §6.2 第 5 步）；动画文件下载后校验 SHA-256、解析成功才算就绪，按摘要缓存。只播放 App 自己下载并校验过的文件，不用播放库按地址自行下载。
- 出现时机：人群、每日次数与时间段的判定不变（F-HOME-08）；兜底图就绪后弹窗才出现，兜底图也加载不出来的本次不弹、不计入每日次数。
- 播放：弹窗出现时动画已就绪、且系统没有开启「减弱动态效果」→ 从第一帧播放一次，到动画结尾或满 3 秒（先到者为准）停在当前帧，不循环、不重播；其余情况显示兜底图，本次展示中途不再换成动画（避免闪动）；播放中出错立即换成兜底图。动画没有声音。点弹窗图区域照常按卡片的 `action` 跳转，与是否在播放无关。
- 「减弱动态效果」：iOS 读系统的「减弱动态效果」开关；Android 读系统动画时长缩放为 0（「移除动画」）；鸿蒙读系统对应的动画或无障碍设置。各端接口在接入时按官方文档核对；某端读不到这项设置时，该端只按「加载失败」「未就绪」两项判断。
- 关闭按钮：与弹窗同时出现，在动画层之上、不被遮挡，出现即可点；点一次即关闭并停止播放。不以动画播完作为关闭或跳转的前提（F-HOME-08）。

后台：

- 首页配置的 popup 表单有两个上传位（动画文件、兜底图），各自显示校验结果；删去动画文件即回到只有静态图的弹窗。
- 近似预览只显示兜底图；动画效果以测试包扫码看草稿为准（TECH-11）。

例：

- 运营上传 2.4 秒、180KB 的动画与兜底图并发布 → 用户打开首页，弹窗出现即播放一次，2.4 秒后停在最后一帧；用户在第 1 秒点关闭 → 立即关闭。
- 同一配置，用户弱网首次打开，弹窗该出现时动画还没下完 → 显示兜底图，本次不再切换；下次打开（已缓存）播放动画。
- iPhone 开了「减弱动态效果」→ 只显示兜底图。
- 运营上传 4 秒的动画 → 上传返回 20001，后台在动画上传位旁提示时长超过 3 秒，props 不变。
- 需同步修改的规划文档：规划/00 §4 首页弹窗位行、§7；01 F-HOME-08、F-ADM-09；03 §6.1、§6.3；04 §6.2、§6.6（已同步 2026-10-21）

#### BR-TEXT-28 细则 · 运营位的位置、准入与不可配项

- 状态：默认假设（负责人 2026-11-20 晚在编排会话里要求把编排建议的「后台可配」清单交账号 3 执行，`docs/changes/20261120-运营位后台可配.md`；本条的准入表、不可配清单与权限做法是编排按该清单定的口径，负责人可推翻）
- 默认值：下文
- 决策人：负责人
- 依赖平台能力：无联盟能力
- 来源：`docs/changes/20261120-运营位后台可配.md` §2；01 F-ADM-09（首页配置）、F-HOME-01～09；规划/03 §6、§10.2；`couli-runs/OPS-CONFIG-1120/assessment.md`（现状核对）

位置与内容：

- 运营位不另建表与接口：位置 = `page_key` + section id；内容 = 已注册的 section 类型（规划/03 §6.3 卡片注册表），新类型按「注册 type 与 props schema → 三端渲染器 → golden 样例」加。版本、发布（立即或定时）、灰度、回滚、草稿预览照首页配置现有做法（01 F-HOME-07）。
- 字段名与枚举以 `contracts/home-schema.json` 为准，形状的规划与指针在 规划/04 §6.2；本条只定能放什么、不能放什么。

分批（范围裁决在 规划/00 §4，本段只说明本条与 BR-TEXT-29、BR-TEXT-30 的哪些部分先用上；负责人 2026-11-21 决定，编排裁定 D10-2317 ④）：批 1 只启用 `home` 的 `popup`（补后台表单）、`me` 的 `more_services`、`search` 的结果页置顶位，以及热词与默认词；悬浮按钮、开屏图两个 section 类型属批 2，下文关于它们的准入、频次与跳转规则保留不改，批 2 排期时随契约一起启用。批 1 期间 `home` 的准入表不收这两个新类型，`custom:*` 的现行校验不因本条改变。2026-12-29 起后台表单的批 1 位置见 规划/01 F-ADM-09：在上面几处之外，给 `home` 原有的首页轮播、金刚区、公告补上表单；只是补表单，这几类的准入与校验不变。`custom:<slug>` 活动专题页原属批 2，负责人 2026-12-29 提前到本期（`docs/changes/20261229-运营后台补齐提前.md`）：按下表准入，随 05 F1-18a 的契约启用，启用前沿用现行校验；启用前已经存下的内容照常下发，再保存或再发布时按下表校验。

准入表（服务端保存与发布时按它校验，不合返回 20001，`data.fields` 指向该 section；表外的 `page_key` 与类型一律拒收；新增 `page_key` 或放宽准入改本表）：

| page_key | 允许的 section 类型（个数） | 说明 |
| --- | --- | --- |
| `home` | 现有各类型照旧（`banner`、`icon_grid`、`product_scroll`、`product_grid`、`activity_entry`、`notice_bar`、`feed_infinite`，个数与位置沿用现有校验）；`popup` 至多 1 个（原有）；悬浮按钮至多 1 个；开屏图至多 1 个 | 悬浮按钮、开屏图是 2026-11-20 新增的两个类型（建议名 `float_button`、`splash`，以契约为准）；规则见 BR-TEXT-29 |
| `me` | `icon_grid` 1 个，section id 为 `more_services`，数据源只用 `static` | 只管「我的」页「更多服务」一组；条目数（1–12 条）与列数（4 列）已由契约定稿（CT-27 #521，2026-11-22） |
| `search` | 结果页置顶位 1 个（`banner` 或接商品池的 `product_scroll`，以契约为准） | 只出现在搜索结果页顶部、自然结果之上，不混入自然结果、不改变结果排序；按搜索词定向本批不做 |
| `custom:<slug>` | `banner`（可多个）、接商品池（`product_pool` 数据源）的商品列表 `product_grid`（可多个）；可以为空，空页即下架 | 活动专题页，用 H5 渲染（01 F-H5-07）；其他类型（`popup`、`product_scroll`、悬浮按钮、开屏图、`feed_infinite` 等）不收；`banner` 的跳转按 BR-TEXT-30，推广标识由服务端下发时补「推广」 |

不可配清单（任何 `page_key`、任何 section 都不得下发、覆盖或隐藏下列内容；服务端准入表里没有能表达它们的类型，客户端也不提供被覆盖的位置）：

- 订单、钱包、提现、设置等核心入口的有无与位置。「我的」页「订单与钱包」「推广与邀请」两组仍由客户端固定，入口显隐只按既有开关（如收益看板 `features.earnings.dashboard.visible`）。
- 返利展示口径（BR-PRICE-21、BR-TEXT-01）与提现规则文案（BR-WDR 各条、BR-TEXT-06～08）。
- 隐私与授权入口（隐私中心、授权管理 `AuthManage`、协议入口，BR-ID-02 细则）。
- 平台来源标识（平台 logo 与名称，只按 BR-TEXT-24 下发与替换）。自家品牌素材不得含平台商标的既有规定不变（BR-TEXT-30）。
- 订单页、钱包页不设运营位（资金与归属页，不放运营内容）。

回落：

- 下发失败、为空、未配置、整页解码失败：首页照 01 F-HOME-04 三级兜底；「我的」回落客户端内置的「更多服务」默认格子；`search` 不出置顶位。
- 单个条目被客户端校验掉（BR-TEXT-30）或已过期（BR-TEXT-29）：只去掉该条目；一个 section 的条目全没了就隐藏整个 section，不显示空壳（01 F-HOME-05）。
- 首次需要发一版原生：读 `me`、`search` 页与认新类型的能力随一次原生发版带上；之前的客户端不请求这些页，照旧显示内置布局。

权限与日志：运营位的修改沿用首页配置的权限点 `content.page`（规划/04 §11.2）与服务端操作日志，不加二次验证、不加双人审核（编排口径，依负责人 11 月「后台可编辑、规则从简」的说法）。

推广标识：首页运营位要不要标「广告」是 规划/06 Q-F7 的待决问题，本条不改它的状态。定之前，本次新增的运营位按 BR-TEXT-17 现有默认处理：同类卡片同口径（banner 与商品池商品卡下发「推广」）；「我的 · 更多服务」、悬浮按钮、开屏图归 BR-TEXT-17 所说的「其他首页模块」。Q-F7 定了以后只改服务端下发规则（BR-TEXT-17），不改本条。

例：

- 运营在后台给「我的 · 更多服务」加一格「签到说明」（跳 `Help` 的一篇文章）并发布 → 已装新版本的三端下次进入「我的」即出现，不发版；旧版本客户端照旧显示内置格子。
- 运营在 `me` 页再加一个 `banner` → 保存返回 20001（`me` 只许 `more_services`）。
- 运营想在「更多服务」放一格「提现」→ 跳转目标本身合法，但核心入口不可配：该格保存被拒（20001），提现入口仍只在余额卡与「订单与钱包」组。
- `me` 页配置被回滚到空版本 → 客户端回落内置默认格子。
- 需同步修改的规划文档：规划/00 §4；01 F-ADM-09、F-HOME-10、F-H5-07、§4.2 `Me`；03 §6.3、§10.2；04 §6.2、§6.6；05 CT-27、B1-36、F1-16、APP-20；07 §2；10 AC-S1-191、AC-S1-193（已同步 2026-11-20）；2026-11-21 分批调整同步 00 §4、01、03、04、05、07、10 AC-S1-192

#### BR-TEXT-29 细则 · 运营位的排期、频次与徽标

- 状态：默认假设（同 BR-TEXT-28；开屏图的时长上限、首次启动隐私弹窗前与基本模式下不出现、只用已预取的图，悬浮按钮关闭后当天不再出现，徽标文字按字符计数与过禁用词检查，这几项是代理补全的默认）
- 默认值：下文
- 决策人：负责人；开屏图与悬浮按钮的展示细节代理可自定
- 依赖平台能力：无联盟能力。开屏图在三端何时能显示（冷启动首帧之后的哪一刻、能否在首页数据到达前显示）与「减弱动态效果」等系统设置的读法，在批 2 开屏图接入时（任务待排）按官方文档核对，未核对的不写成能力
- 来源：`docs/changes/20261120-运营位后台可配.md` §2.2、§2.5；01 F-HOME-02（公告条的生效与失效）、F-HOME-08（弹窗每日次数与时段）；BR-TEXT-13 细则「首页公告条的关闭与内容版本」（同类的本机再过滤做法）；BR-TEXT-26（远程素材的预取与校验）

起止时间：

- section 与条目都可设起止时刻（ISO 8601 带 +08:00，BR-TEXT-11；建议名 `start_at` / `end_at`，以契约为准），都不设即不限；条目的区间不得超出所在 section 的区间（保存时校验，不合 20001）。
- 服务端下发时只给当前在区间内的 section 与条目；客户端按本机时间再过滤一次，过了结束时刻立即隐藏，不等下一次拉取；还没到开始时刻的不会下发，客户端不做提前缓存展示。
- 与灰度、人群、`min_app_version` 的过滤并列，任一不满足即不下发。
- 首页公告条（`notice_bar`）条目已有的生效与失效时刻照旧（BR-TEXT-13 细则），不重复加一套。

每日次数与时段（弹窗、悬浮按钮、开屏图）：

- 三种都带每日展示次数上限与每日时段，按设备在本机计数，跨天按本机日期清零；弹窗的人群条件、次数与时段沿用 01 F-HOME-08，动效与兜底沿用 BR-TEXT-26。
- 悬浮按钮：固定在首页一角，必须带关闭按钮，关闭按钮出现即可点；用户关闭后当天不再出现（代理补全的默认）。点击按条目的跳转目标走 Router（BR-TEXT-30）。
- 开屏图：App 启动后、进首页之前的一屏运营图，不是系统启动屏——iOS 的 LaunchScreen 是静态的、不受运营配置，安卓与鸿蒙的系统启动页同理；三端各用原生实现。代理补全的默认：首次启动隐私弹窗之前、基本模式下不出现；只显示本机已预取并按摘要校验过的图片，当次没有就绪的图就不显示、不等待、不计次数（新配置一般在下一次启动才出现）；右上角常驻【跳过】，展示时长由 section 属性给出、上限 5 秒，到时或点跳过进首页；点图片按跳转目标走 Router；不阻塞首页加载。

徽标：

- 只有三种：无、红点、最多 2 个字的短文字（如「新」「热卖」）；文字计字按 Unicode 字符，超过 2 个字保存被拒（20001）。文字过 BR-TEXT-13 禁用词检查。
- 可设到期时刻，到期即不显示徽标（条目本身照常显示）；客户端同样按本机时间再过滤。
- 数字徽标（未读数、待处理数等）只来自业务数据，由客户端按业务接口显示，不属运营配置，运营位里不能填数字徽标。
- 本批徽标只用于 `icon_grid` 条目（「我的 · 更多服务」与首页金刚区）。

例：

- 运营给「更多服务」新加一格并设徽标「新」、到期 11-30 24:00 → 12-01 起该格照常显示、徽标消失。
- 一个双十一活动格设 `end_at`=11-12T00:00:00+08:00 → 11-11 23:59 用户正停在「我的」页，到 00:00 该格立即消失。
- 运营在徽标里填「限时3天」→ 超过 2 个字，保存被拒。
- 开屏图配了次数 1、时段 08:00–23:00 → 用户当天第二次冷启动不再出现；23:30 冷启动不出现；新配置发布后的第一次启动只在后台预取，下一次启动才显示。
- 需同步修改的规划文档：规划/01 F-HOME-10、F-HOME-11、F-HOME-12；03 §6.3；04 §6.2；10 AC-S1-192（已同步 2026-11-20）

#### BR-TEXT-30 细则 · 运营位的跳转目标与图标

- 状态：默认假设（同 BR-TEXT-28）
- 默认值：下文
- 决策人：负责人
- 依赖平台能力：无
- 来源：`docs/changes/20261120-运营位后台可配.md` §2.5；规划/04 §10.1 表后「跳转目标」；规划/03 §4.4、§5.1；BR-ID-10 细则「路由入口矩阵」；BR-ATTR-29；`design/icons/README.md`

跳转目标：

- 只允许两类：① `contracts/routes.json` 已登记、`entry` 含 `in_app` 的 App 路由（`{route, params}`，params 按该路由的参数定义校验）；② `WebPage` 打开的站内 H5，url 必须是 `bridge_origins` 白名单内的 https 地址（与 规划/03 §4.4 `WebPage` 路由的要求一致）。
- 不允许外部链接：`ExternalPage` 与任何白名单外的地址都拒收。适用范围只是本次新增的 `page_key`（`me`、`search`、`custom:*`）与本次新增的 section 类型（悬浮按钮、开屏图，放在哪个页面都算）。首页原有的 section 类型（banner、`icon_grid` 金刚区、`popup`、`notice_bar`、`activity_entry` 等）照旧可用 `ExternalPage`，仍按 BR-ATTR-29 ① 与 规划/04 §10.1 表后「跳转目标」的现行写法校验，本条不改；站内信、文章、消息模板、热词与关键词直达等其他资源的跳转也不受本条影响（2026-11-20 编排核对后收窄：负责人只要求新增可配位置，没有要求改首页现有行为）。
- 服务端：对适用范围内的条目在保存与发布时校验，不合返回 20001，`data.fields` 指向该条目的跳转字段；已有的校验（BR-ATTR-29 ①、BR-ID-33 细则「外链不带个人数据」、BR-WDR-01 细则「指向提现等路由不得带参数」）照旧；不可配的核心入口（BR-TEXT-28）另行拒收。
- 客户端：对适用范围内的条目，渲染前按本端生成的路由表（含 `since` 门槛）与 `bridge_origins` 再校验一次，不合的条目不显示（不弹错、不影响同一 section 的其他条目），并上报 `sdui_card_error`（规划/03 §6.2）。点击时照常过 Router 的入口守卫（规划/03 §4.4）。

图标：

- 图标规格沿用 `design/icons/README.md` 的 `grid/`（首页金刚区，PNG 120×120 或 SVG），「我的 · 更多服务」与首页金刚区共用；三端共用同一张下发图，客户端按端缩放，不另出各端版本。
- iOS 内置默认格子（下发失败或为空时的回落）仍用系统线性图标（00 D37）；安卓、鸿蒙的内置默认格子用各端组件库的线性图标。
- 下发图片存 OSS `media`，下发带摘要（同 BR-TEXT-24、BR-TEXT-26 的做法）；加载失败显示该格的占位图标，不隐藏入口文字。
- 自家品牌素材不得含淘宝、天猫、京东、拼多多、美团等平台商标或近似元素（`design/` 既有规定）；平台来源标识只按 BR-TEXT-24，不作运营图标。

图片上传规格（2026-12-29，`docs/changes/20261229-运营后台补齐提前.md`；数值是代理补全的默认；后台表单先查一遍，服务端以文件内容为准再查，接口形状见 规划/04 §6.6 `image-assets`）：

| 用途 | 格式 | 大小 | 尺寸 |
| --- | --- | --- | --- |
| `page_image`（轮播等运营图） | PNG、JPEG | 不超过 1,000,000 字节 | 两边各 1–4096 像素 |
| `page_icon`（金刚区、「我的 · 更多服务」图标） | PNG、SVG | 不超过 102,400 字节 | PNG 正好 120×120；SVG 不限 |

- SVG 入库前清洗，做法同 BR-TEXT-24 细则，清洗不了的拒收；返回的摘要与字节数按清洗后的内容算。
- 这一版只有上传：没有媒体库的列表、复用与审核，不裁剪、不压缩。弹窗的动画与兜底图仍按 BR-TEXT-26 的规格与接口。

例：

- 运营给「更多服务」配一格跳 `https://example.com/活动`（外部网站）→ 保存被拒（20001）；同一地址配在首页 banner 上 → 照旧可以保存（只按 BR-ATTR-29 ① 校验）。
- 配一格跳 `WebPage`、url 为站内 H5 域名下的专题页 → 可以保存；某端白名单里还没有这个 origin（旧配置快照）→ 该端不显示这一格，其他格照常。
- 配一格跳一个新路由，但某端版本低于该路由的 `since` → 该端不显示这一格。
- 需同步修改的规划文档：规划/01 F-HOME-09、F-HOME-10；03 §10.2；04 §6.6、§10.1；`design/icons/README.md`；10 AC-S1-193（已同步 2026-11-20）

#### BR-TEXT-31 细则 · 后台页面的常驻文字与顶栏搜索

- 状态：已确认（负责人 2026-12-25）。**负责人确认的是**：后台页面不写不言自明的说明、登录页只留品牌名、步骤、输入框与按钮；移除旧设计稿、按标准重做；以及 `docs/changes/20261225-后台界面按标准重做.md` §4 所列用例的新预期。**代理补全的默认**（可按 00 §8 第 ① 类调整）：把 §4 所列页面的做法推广到后台全部页面——哪些编码不显示、出错不附错误码、同义的错误提示不重复、确认弹窗写什么——以及「照常显示的」清单
- 默认值：下文
- 决策人：负责人（常驻文字留哪三类、登录页留什么、顶栏搜索何时显示与点开去哪）；其余代理可自定
- 依赖平台能力：无
- 来源：`docs/changes/20261225-后台界面按标准重做.md`；规划/03 §9.2

常驻文字：

- 登录页不写「请使用后台账号登录」这类标题句、访问范围、锁定规则、首次登录说明、找回办法、绑定完成后的去向说明和「操作会记入操作日志」页脚；锁定、来源受限、频率限制只在发生时按 BR-TEXT-14 提示。绑定页「中途离开绑定不生效」的提醒（BR-TEXT-14）和上次是怎么退出的（规划/03 §9.2）照写。
- 其他页不写「本页只读」「仅某类账号可见」「需要某权限」「本次操作会记入操作日志」和用法说明。不写不等于不做：权限校验、二次验证与操作日志照 BR-ID-34 执行。
- 确认弹窗保留操作对象、影响范围、不可撤销等后果；去掉的只是权限键、「不需二次验证」和「写入操作日志」。
- 文件要求、填写格式这类会让人填错的限制照写，只写数值，不写它来自哪个配置键。
- 出错时说清发生了什么、有没有生效，不附错误码；已在输入框下提示的，不再另放一条同义的提示；错误条写结论、字段下写具体差在哪里的（BR-TEXT-14 点名的两处通知模板错误），不算重复。

照常显示的：

- 本来就要核对编码的地方：开关与配置项自己的键、操作日志、拒绝原因、批次结果原因、业务规则点名要并列编码的字段（BR-TEXT-18 等）；中文名在前，编码作次要文字。
- 规划/01 点名要展示的内容：配置项的说明、适用范围与生效信息（F-ADM-12），风控规则自己的编号与阈值配置键（F-ADM-18），订单详情的原始报文（F-ADM-05）。
- 金额列的口径编码、数据截至、刷新方式与统计口径（BR-TEXT-21），补充批次合计口径的注明（BR-FUND-04）。
- 字典还没有中文名的编码（BR-TEXT-25）；权限点补上中文名之前，「后台账号与权限」与操作日志里显示权限点编码。
- 通用错误态附的 trace_id 后 6 位（BR-TEXT-14）。
- BR-WDR-30 要求注明的分组说明。

顶栏搜索：

- 搜索接口没接好时顶栏不放搜索框，也不发请求；不放置灰或标着「功能开发中」的假框。菜单和页面里尚未接入的入口仍保留并照实说明。
- 只命中一个用户时直接打开用户详情；订单、提现单即使只命中一条也先列出，选中后打开详情页，除详情页自己的读取外不多发请求。无命中时的提示仍按 BR-ID-34 细则「一框搜」，不区分没有与没权限。

例：

- 平台标识的【发布】确认弹窗写「发布后版本 1 的来源登记锁定，不能再改」，不写所需权限与「发布写入操作日志」；版本冲突时写「本次没有做任何修改」，不带 20902。
- 绑定验证器时动态码输错：只有输入框下一条错误，不再另出「绑定未完成」。
- 需同步修改的规划文档：规划/03 §9.2；规划/01 F-ADM-04；BR-ID-34 细则「一框搜」的规格路径；00 §7；`design/ui-rules/admin.md`（已同步 2026-12-25）

### 12.3 本主题未决问题

1. 已关闭（C-02，负责人 2026-09-30，变更记录 §3）：原「BR-TEXT-01 方案 A/B（订单侧用「入账」还是继续用「到账」）」；负责人决定结算前一律称「预估」、结算后用「已结算」，取代方案 A，提现侧保留「已到账」（BR-TEXT-01）。
2. 入账时刻：D11 改为跟随联盟月结批次后，原 C-17「00:01 快照 → 00:05 每日入账」随 BR-FUND-04 改写，批次时点只在 BR-FUND-04、BR-FUND-18 维护（负责人 2026-10-01 已确认，拍板第二批 FUND-07）；BR-TEXT-04 不含时刻与算法，时刻变更不改本主题；CREDITED 推送时点按 BR-TEXT-09（2026-09-30 统一为结算批次完成后推送、免打扰时段顺延，与 BR-FUND-04 一致）。
3. 入账改为跟随联盟月结（D11，变更记录 §3），wait_days 不再用于用户侧文案；各平台联盟出账周期与出账日、结算账单覆盖的订单范围、京东与拼多多是否返回确认收货时间需在 规划/09 核实，结算周期取法与 expected_credit_period 只在 BR-FUND-04 ⑪ 维护（BR-TEXT-04；月结流程参数为变更记录 §6 遗留项）。2026-09-30 负责人补充（变更记录 §10）：用户侧显示预计结算月份（联盟返回结算时间时以联盟为准，否则确认收货月 + 1），不再显示收货月；联盟「结算时间」字段语义未实测，若实为确认收货时间，显示月份会早于实际结算月份（见 BR-FUND 6.3 第 19 条）。
4. EXPIRED_CLICK 能否判定、click_valid_days 每平台取值、后点击是否覆盖归因（BR-ATTR、规划/09）；决定 JumpTip 的天数与几句丢单提醒何时启用。
5. 支付宝转账业务失败码清单与「明确失败」白名单（BR-TEXT-08）需沙箱实测；白名单确定前所有失败码按未知处理。
6. 代扣个税、手续费的展示与分录（BR-TEXT-06、BR-TEXT-19）随 规划/00 D12 税务师意见确认。
7. 「最低价」降价白名单模板是否合规需法务确认（BR-TEXT-13）；确认前价格历史用不含「最低」的中性表述。按拍板第二批 TRADE-18，其余价格与返利类禁用词按当前默认上线，法务意见出来后只改字典。
8. ad_label 措辞与范围（BR-TEXT-17）已由负责人按保守默认确认（2026-09-30，变更记录 §2，决策人含法务由负责人确认），范围按拍板第二批 OPS-24 细化；AI 标识措辞与位置（BR-TEXT-16）已按拍板第二批 AI-24 统一，法务另有意见时按 00 §8 修改。
9. 淘礼金 A/B/C 判定、B 类能否同时返利、我方池淘礼金剩余份数接口（BR-TEXT-15）待 规划/09 淘宝项实测。 D20 已定：素材淘礼金一律转链、不提供复制原口令；转链后是否保留第三方淘礼金待 CAP-TB-09 / 06 Q-G3 实测，证实保留时改写判定 3 话术（BR-TEXT-15）。
10. share 单是否存在跨商品归因（好友经分享进店后买其他商品）待 规划/09 实测（BR-TEXT-02）。
11. 2026–2027 年法定节假日与调休日历的录入责任人与时间（BR-WDR-26 workday_calendar）。
12. 修订① 的 D8（C 类素材是否给「复制原口令」）与 规划/00 的 D8（分销计酬）编号冲突，需在文档登记表中重新编号。
13. ~~PUNISH 子原因对用户透出粒度需负责人与运营确认~~ 已定（负责人 2026-11-07 给出参照清单）：子原因按 BR-TEXT-05 子原因表原文透出给用户，后台可单选。
14. 找回驳回原因字典 claim_reject_reason 的编码表由 BR-ATTR 给出（BR-TEXT-09 CLAIM_RESULT 引用）。已补（2026-10-19，BR-TEXT-25 取值表 `claim_reject_reason` 行，8 个编码的后台显示名与契约枚举描述一致）。
15. 订单状态按 C-01 改用 BR-FUND-01 双状态与 BR-FUND-17 派生的 display_status（BR-TEXT-01/02/03/04/05/09/18），已由负责人确认 2026-09-30；不采纳时按本主题开头的映射回退。
16. 已关闭：BR-FUND-17 已删去术语表，派生表文案列改为「示意」并声明以 BR-TEXT-02 为准，只保留派生条件与「状态和金额只取接口」；现派生表示意文案已用「入账核对中」「售后处理中，入账暂停」「已收货，等待联盟结算后入账」。原记录：BR-FUND-17 文案列与本主题不一致、未列入 §14.3：REVIEWING「返利审核中」对本主题「入账核对中」（本主题不透露 hold）；RIGHTS_PENDING「返利暂缓到账」、CREDITING「到账处理中」、WAITING_SETTLE「等待联盟结算后到账」对方案 A 的「入账」；BR-FUND-04 推送「¥x 已到账」对 BR-TEXT-09「已入账」。建议随 C-02 一并裁决，文案以本主题为准（BR-FUND-17 只保留派生条件）。
17. 已关闭（C-25，负责人 2026-09-30 决定，变更记录 §3：有收益的都要推送）：ORDER_TRACKED 的对象、触发、合并与去重只在 BR-TEXT-09 维护；跟单与收益通知发给该子订单全部份额 > 0 的受益人（归属用户、直推上级、间推上级），上级通知只含金额与状态（J7 隐私）；去重键 {order_key}:{uid}:{role}:TRACKED（BR-FUND-05）；BR-FUND-03 推送段引用 BR-TEXT-09。取代原默认「直推上级不推」。
18. 已关闭（C-19）：withdrawn_fen 由 BR-FUND-18 提供，钱包首页展示已提现（BR-TEXT-01）。
19. BR-TEXT-21 中 UNION_SETTLED、UNION_RECEIVED 的刷新周期取决于各联盟结算明细可取得频率（规划/09 待实测）。
20. BR-TEXT-14 新增 50301 data.reason（maintenance / not_launched）与配置 convert.off_reason.&lt;platform>，13 §13.11、规划/04 §7 与 §10.2 已同步，10 AC-S1-28-PDD 已同步（2026-12-22）；新增 rebate_basis=amount_unknown 已同步 04 §8.3、BR-PRICE-08、BR-PRICE-21（启用已由拍板第二批 TRADE-08 确认）；13 §13.11「显示服务端 msg」已改为引用 BR-TEXT-14 `error.<code>`。50301 data.reason 为默认处理，代理自定（00 §9，BR-TEXT-14 决策人为代理可自定）。
21. 上级（直推、间推）跟单与收益通知属交易类，不计入 BR-WATCH-15 订阅类每日推送上限；下线较多的上级每日可能收到较多「邀请」类推送。已关闭（负责人 2026-10-03，docs/changes/20261003-拍板第三批.md §1）：不改为日汇总，跟单通知越快越好，合并窗口缩短为 notify.tracked_merge_window_seconds（BR-TEXT-09）；邀请类每日上限不设，之后如有打扰投诉由运营再提。
22. 用户侧「已结算」与 platform_status=SETTLED（联盟已结算）不同：联盟已结算、我方尚未核对入账期间用户仍看到「预估返」。WAITING、CREDITING 的派生条件（改按 BR-FUND-04 ⑪ credit_overdue）与钱包预计结算月份字段已随 BR-FUND-04 月结改写同步：BR-FUND-17 第 10、12 行，BR-FUND-18 next_credit_period、estimated_total_fen（拍板第二批 FUND-01；BR-TEXT-01、BR-TEXT-02、BR-TEXT-04 已按此改）。
23. Agent 固定话术（BR-TEXT-22）为代理起草（拍板第二批 AI-21），待负责人过目后改为已确认；新增码 30415、50304 由代理自定、负责人 2026-10-01 接受，规划/04 §7 与 13 §13.11 都已登记。

---

## 附：历次变更说明

以下 97 段原先写在本文件开头，2026-12-23 原样移到这里：文字和先后顺序没有改，效力与原先相同。其中有的只记录哪次改了哪里，有的仍在说明正文怎么读（某个叫法怎么理解、哪处正文暂未修改、哪项还待确认），还没有逐段分开；核对某一条有疑问时，先在这里按条目编号查。本附录不再追加：变更经过写进 `docs/changes/` 的变更记录或提交说明，仍然有效的保留、裁定与临时口径写进它管的那一条正文（00 §8）。

2026-10-01 晚负责人补充决定（docs/changes/20261001-拍板第二批.md §8）：ADD-06 用户只有一个余额，钱包只显示一组数（可提现余额、待抵扣、冻结中、预估收益、已提现），收入来源（自购返利、分享收益、邀请分佣、好友推广奖励）只在订单、通知与流水中按类型区分（BR-TEXT-01、09、19 已改写）；ADD-07 新增错误码 30416 与注销撤销站内信（BR-TEXT-14、23）；ADD-01 30152 废弃、删除话术行；ADD-02 站长授权过期期间 30101 / 30102 的 data.reason=auth_unavailable 文案（BR-TEXT-14）；ADD-08 该文案改为「淘宝暂时无法下单，请稍后再试」、不给无返利购买按钮（BR-TEXT-14），新增站长告警短信模板 UNION_AUTH_EXPIRING / UNION_AUTH_EXPIRED（BR-TEXT-20）。状态均不变。

2026-10-01 用语同步（docs/adr/0001-技术栈基线.md §3，规划/11 §9.1；00 §8 第 ① 类）：BR-TEXT-09 影响面里的事件叫法改为「领域事件」。规则含义、取值与状态均不变。

2026-10-03 功能对照补缺第 1 批（docs/changes/20261003-功能对照补缺.md；「功能对照 G-xx」是该批缺口清单的编号，与 规划/10 §6.1 的 G-xx 不是同一套）：BR-TEXT-14 表 A 新增 20004、50305 两行，表 B 新增 20004.identity_mismatch、30104.credential_invalid，表 C 新增第三方页容器、App 内链接落地页、分享页打开方式与邀请码提醒的文案键。BR-TEXT-14 状态不变。

2026-10-03 功能对照补缺第 2 批（同一变更记录的「第 2 批」，功能对照 G-09～G-21）：逐条改动在各条细则里注「2026-10-03，功能对照 G-xx」，各条状态不变。本批不新增 BR-TEXT 条目。同日按评审补文案键 external_page.download_unsupported，改 10004、claim.guide.window、earnings.metric.credited.hint 等行的说明（变更记录 §2.8）；第 2 轮评审后补 pending_confirm.\* 各键，改表 A 的 10001、10004、10005、30304 行；第 3 轮评审后表 A 加 20903，表 C 加放弃上一笔的各键（pending_confirm.withdraw.abandon、pending_confirm.abandon、pending_confirm.abandon.confirm、pending_confirm.abandoned、pending_confirm.abandon_busy、pending_confirm.already_done）与 pending_confirm.cannot_confirm，删去随本机有效期取消的 pending_confirm.expired（变更记录 §2.8 第 3 轮第 1、2 条）。

2026-10-03 功能对照补缺第 3 批（同一变更记录的「第 3 批」，功能对照 G-22～G-34；同日按评审与编排会话裁定：表 D 加 perm.btn.continue、写明用途键按权限类型映射、权限点标为代理补全的默认假设，BR-TEXT-13 细则补真实数据播报默认不做，变更记录 3.9）：BR-TEXT-13 新增榜单类词「高佣」「收益榜」（G-34，按功能对照 Q-27 默认 A）并补首页公告条不做收益播报的说明（G-33）；BR-TEXT-14 表 A 新增 10405（G-24），表 C 新增未安装微信时的三个键与两个按钮键（G-31）、更新提示的两个按钮键（G-24），新增表 D「隐私与权限文案」（G-25、G-26、G-28，文案由法务定稿）；BR-TEXT-17 细则新增「联盟物料频道」（G-34）。各条状态不变，本批不新增 BR-TEXT 条目。第 2 轮评审后（变更记录 3.10）：表 A 的 10405 行补强更页的次要入口与受限会话，表 C 加强更页的三个次要入口键。第 3 轮评审后（变更记录 3.11）：表 B 加 10403.h5_read_only、10405.no_account；表 A 的 10405 行补 data.min_supported_version 为 null 时的分支。

2026-10-03 功能对照补缺第 4 批（docs/changes/20261003-功能对照补缺.md「第 4 批」，功能对照 G-35～G-65）：逐条改动在各条细则里注「2026-10-03，功能对照 G-xx」，各条状态不变，不新增 BR-TEXT 条目。BR-TEXT-01 细则（不显示累计收益）、BR-TEXT-02 正文影响面与细则（订单分组与查找、订单号显示、查看商品、预售节点与金额）、BR-TEXT-10 细则（金额隐藏）、BR-TEXT-18 细则（累计收益的答复、三个常见问题）、BR-TEXT-20 细则（分享文案不带邀请码）；BR-TEXT-14 表 A 30153 与 50304 两行、表 B 新增 50304.search_disabled、表 C 新增购买加载、百川不可用、授权管理、订单分组与筛选、预售、查看商品、金额隐藏各键；BR-TEXT-22 新增 agent.notice.search_disabled。 第 1 轮评审后（同一变更记录 4.8，按编排会话裁定）：BR-TEXT-02 细则新增「订单的检索范围与分享单的投影」（订单列表、订单详情与 AI 助手共用的唯一维护处），「订单列表的状态分组与查找」的搜索一项与「share 单」一段改为引用；BR-TEXT-14 表 C 加 order_list.other_product。状态不变，不新增条目。 第 2 轮评审后（同一变更记录 4.9）：BR-TEXT-02 细则「订单的检索范围与分享单的投影」的找回一项由「不在本段范围」改为引用 BR-ATTR-17 细则「本人的分享单按不存在处理」。状态不变，不新增条目。 第 3 轮评审后（同一变更记录 4.10）：BR-TEXT-02 细则找回一项改为所有分享单都按不存在处理（引用 BR-ATTR-17 细则「分享单按不存在处理」）；BR-TEXT-14 表 A 30201 的文案改为不区分原因的「没有找到可以找回的订单，…」。状态不变，不新增条目。

2026-10-03 资金规则对齐（docs/changes/20261003-资金规则对齐.md，负责人批准）：BR-TEXT-02 映射表的阅读列随 BR-FUND-17 第 3 行与「查看者本人份额暂缓」同步；BR-TEXT-02、BR-TEXT-19 的 C-16 改为已确认（决-04）。文案与条目状态不变。

2026-10-03 功能对照补缺第 5 批（同一变更记录的「第 5 批」，功能对照 G-66～G-96）：BR-TEXT-13 正文与细则写明匹配前的归一化（G-95）；BR-TEXT-12 细则新增「资金术语键」（G-76，单设后台权限点是代理补全的默认，待负责人确认；2026-10-06 已确认）；BR-TEXT-01 细则补提现关闭时的钱包文案与资金术语键指针（G-73、G-76）；BR-TEXT-18 细则补提现对账的答复（G-70）；BR-TEXT-19 细则补「变动后余额」（G-75，按 BR-FUND-15，没有采用清单「一律不显示」的建议）；BR-TEXT-14 表 C 新增提现详情、提现页、分享面板、第三方页容器加载失败、设置页清除缓存、关于页诊断信息、余额流水变动后余额的文案键，表 D 新增隐私中心系统权限的文案键。各条状态不变，没有新增条目与错误码。同日按第 1 轮评审修改（变更记录 5.9）：BR-TEXT-12 细则「资金术语键」改为认定规则加完整清单（补 `tag.rebate`、返利位与无返利文案、资金类通知模板，机器可读清单 `specs/fund-term-keys.yaml`）；BR-TEXT-09 细则加改措辞的权限一句；BR-TEXT-13 正文与「归一化」加去掉默认可忽略字符一步与 U+034F、U+FE0F 的向量，新增「首页公告条的关闭与内容版本」；BR-TEXT-14 表 C 新增 withdraw.estimate.calculating。各条状态不变，没有新增条目与错误码。 第 2 轮评审后（变更记录 5.10）：BR-TEXT-12 细则「资金术语键」补齐无返利的错误文案、找回与风控提示、淘礼金与授权说明、账号类资金通知与还没有取键名的资金文案，`specs/fund-term-keys.yaml` 改为「资金术语」「普通」两段、每个键与模板都要归类，写入口共用一个键级检查；BR-TEXT-23、BR-TEXT-14 各加一句指针；BR-TEXT-13 正文与「归一化」再去组合附加符（Mn、Me），补 U+0301、U+20DD、U+0332 的向量；BR-TEXT-14 表 C 新增 app_update.unavailable、app_update.official_site、app_update.retry。各条状态不变，没有新增条目与错误码。 2026-10-04 并入第 4 批后（变更记录 5.8）：BR-TEXT-12 细则「资金术语键」补归第 4 批新增的文案键（`order_status_group.`、`order_list.deposit_amount` 归资金术语，其余归普通）。 第 3 轮评审后（变更记录 5.11）：BR-TEXT-13 正文与「归一化」再去间距组合附加符（Mc），补 U+093E、U+0BBE 的向量与一条带 Mc、应当放行的文案；BR-TEXT-14 表 C 删去 app_update.official_site。各条状态不变，没有新增条目与错误码。

2026-10-04 设计稿第二批拍板（docs/changes/20261004-设计稿第二批拍板.md，负责人 2026-10-04 确认）：BR-TEXT-01 术语表「实际到账」行、钱包汇总口径与细则「取代」——提现单在审核中、打款中时金额标签用「预计到账」，已到账才用「实际到账」（§1），BR-TEXT-14 表 C 新增 withdraw_detail.net.expected / .actual；BR-TEXT-23 细则——申诉页、申诉进度与封禁 / 冻结说明页不显示处理时限（§2），钱包「提现已暂停」提示可点进 RiskNotice 的冻结态（§4）；BR-TEXT-14 表 D 撤回同意确认框的按钮主次（§6）、表 A 30416 行的进页提示（§7）、表 C 分享中间页按钮主次（§8）。各条状态不变，没有新增条目与错误码。

2026-10-04 审查闭环决定（docs/changes/20261004-审查闭环决定.md §1，负责人 2026-10-04 确认）：BR-TEXT-14 细则新增表 E「客服代办核验文案」，只登记键名与用途（BR-ID-41），文案取值待设计稿定稿后回填。状态不变，没有新增条目与错误码。

2026-10-04 设计方向第三轮（docs/changes/20261004-设计方向第三轮.md §4，负责人 2026-10-04 确认界面写法）：BR-TEXT-14 表 C 新增 `btn.buy.rebate_suffix`（列表卡与详情主按钮在动词后拼「· 预估返 ¥x」的登记位与拼接条件），BR-TEXT-12 细则「资金术语键」单列的键补这一个。键名与拼接条件是代理补全的默认，待负责人确认（2026-10-06 已确认）。用词不变（自购「预估返」、推广「推广收益」「预估推广收益」，用户界面不出现「佣金」，法定披露原文除外）。状态不变，没有新增条目与错误码。

2026-10-05 负责人补充决定（docs/changes/20261004-设计方向第三轮.md §7 A）：BR-TEXT-13 细则「虚拟数据」补一句（热销榜原样展示接口返回的销量不属于虚拟数据），BR-TEXT-17 细则「联盟物料频道」补一句（热销榜名次按频道返回顺序、不重排）。

2026-10-05 分享赚与范围调整（docs/changes/20261005-分享赚与范围调整.md，负责人 2026-10-05 确认）：BR-TEXT-14 表 B 新增 20001.favorites_full、50304.rank_unavailable，表 C 新增分享页、分享赚入口页、收藏、热销榜、价格走势的文案键登记位（§1、§3，键名与措辞为代理补全的默认，待负责人确认；2026-10-05、10-06 已定），`share.est_promo`、`share_hub.rule_note` 归入 BR-TEXT-12 细则「资金术语键」单列；表 E「客服代办核验文案」随 BR-ID-41 作废（§2）；BR-TEXT-20 细则新增「分享页文案」（§1，代理补全的默认，待负责人确认；2026-10-05 已确认）。BR-TEXT-13 只加指针，禁用词表不变。

2026-10-05 分享文案字段（docs/changes/20261005-分享文案字段与后台改会员信息.md §1，负责人 2026-10-05 确认「请根据商品实际返回字段显示」）：BR-TEXT-20 分享模板变量白名单加 #券前价#、#券面额#，价格与优惠类变量只用平台接口对该商品实际返回的字段，取不到值的行与勾选项不出现；BR-TEXT-20 细则「分享页文案」的默认取值改为已确认；BR-TEXT-14 表 C `share.include` 行加 `.pre_coupon`、`.coupon`、`.sale_price`。状态不变（BR-TEXT-20 仍为待验证，只因短信与厂商分类待实测）。

2026-10-05 Agent 只读收益工具（docs/changes/20261005-Agent只读收益工具.md，负责人 2026-10-05 确认，00 D32）与页面引导卡第 1 轮评审：BR-TEXT-22 一览行与细则表新增 agent.earnings.\*（收益卡的说明、按钮、取不到与历史重载、需登录与需绑手机）与 agent.guide.account.\*（账户安全类的文字说明，按现行入口与开关选用），agent.guide.unavailable 改为不承诺入口的中性说法，例子按查收益与页面引导的分工改写；BR-TEXT-12 细则「资金术语键」单列补 agent.earnings.\* 与 agent.guide.account.fund；BR-TEXT-10 细则「金额隐藏」加 Agent 收益卡。新键措辞是代理起草的默认，随 05 B3-13 交负责人过目；状态不变，没有新增条目与错误码。同日按 D31/D32 第 1 轮评审（docs/changes/20261005-Agent只读收益工具.md §10）：BR-TEXT-22 再加 agent.earnings.fallback（不提卡片的兜底）与 agent.earnings.applied_amount（「申请金额」标注），按前缀归资金术语。

2026-10-05 Agent 页面引导卡（docs/changes/20261005-Agent页面引导卡.md，负责人 2026-10-05 确认，00 D31）：BR-TEXT-22 一览行与细则表新增 agent.guide.&lt;路由名>（6 个目标页各一条）、agent.guide.open、agent.guide.unavailable；BR-TEXT-12 细则「资金术语键」单列补 agent.guide.Wallet、agent.guide.WithdrawRecords，其余新键归普通。新键措辞是代理起草的默认，随 05 B3-13 交负责人过目；状态不变，没有新增条目与错误码。同日按核查：agent.guide.&lt;路由名> 去掉「点下方按钮」半句（也用作 fallback_text），agent.guide.unavailable 改为通用说法并覆盖开关关闭，agent.refuse.out_of_scope 保持原措辞不提页面引导。

2026-10-05 比价说明与界面默认项（docs/changes/20261005-比价说明与界面默认项.md，负责人 2026-10-05 确认「这些是公允的规则……」与「待定的几项都按你的建议来」）：BR-TEXT-03「比价说明入口」改为文章可以转述平台官方公开的避免做法并写明约束，补第 ④ 处入口（下单前比价无返利弹窗）；BR-TEXT-01 钱包进度行与 BR-TEXT-04「文案」行把「其中已收货」与预计结算月份分成两项，月份标签用「最早预计」（§3.1，修正把两件事写成一句的示例）；BR-TEXT-14 表 A `error.10404` 文案改为「登录已失效，请重新登录」（登录失效与被踢下线一律用这一句），表 C 新增 `no_rebate.price_compare.help`、`settings.logout.*`、`wallet.help.*`，改 `no_rebate.price_compare.confirm`、`login.help_entry` 两行的说明，「淘宝未安装」行改为常驻说明 +【复制淘口令】（与分享页统一叫法，§3.2）；BR-TEXT-12 细则「资金术语键」给新键归类（`wallet.help.*` 按前缀归资金术语，其余归普通）。新键措辞是代理起草的默认；状态不变，没有新增条目与错误码。

2026-10-05 剪贴板默认开启与文案补登（docs/changes/20261005-剪贴板默认开启与文案补登.md §2，负责人 2026-10-05「其他根据建议来」）：把设计稿里自拟、还没有键的几处文案登记进字典——BR-TEXT-01 收益看板文案表新增 `earnings.empty_hint`（没有收益时保留三张 0 值汇总卡、不做整页空态）；BR-TEXT-14 表 C 新增三个复制反馈 `order_detail.copy.done`、`invite.copy_code.done`、`invite.copy_link.done`，44001 弹窗的说明句 `withdraw.risk_blocked.desc`、`login.risk_blocked.desc` 与按钮 `cs.appeal_entry`，找回记录空态 `claim.records.empty`；BR-TEXT-12 细则给新键归类。状态不变，没有新增条目与错误码。

2026-10-05 游客剪贴板开关与注册拦截申诉（docs/changes/20261005-游客剪贴板开关与注册拦截申诉.md §3、§4）：BR-TEXT-14 表 C `login.risk_blocked.desc` 改为与提现同结构（补「验证码需要重新获取」，后半句统一为「如有疑问，可以联系客服申诉，客服核实后会帮你登记。」），新增 `phone_change.risk_blocked.desc`、`cs.copy_link.done`，`cs.appeal_entry` 的使用处加换手机号；BR-TEXT-12 细则给新键归类（负责人 2026-10-05「其他根据建议来」）。BR-TEXT-10 正文与细则加管理后台例外：后台金额列与金额字段固定两位小数并加千分位，App、H5、推送与短信不变，细则补后台测试向量（负责人 2026-10-05「按你的建议，后台保留两位小数和千分位」）。状态不变，没有新增条目与错误码。

2026-10-05 后台金额边界（设计稿审查时代理补全，摘要同步类）：BR-TEXT-10 细则「后台格式」补不足一分的单价与图表坐标轴刻度两处写法；状态不变，没有新增条目与错误码。

2026-10-05 被拦请求申诉与剪贴板开关文案（docs/changes/20261005-被拦请求申诉与剪贴板开关文案.md §2、§3，负责人 2026-10-05 对设计审查待定项「按建议来」）：BR-TEXT-14 表 C 新增设置页剪贴板开关的标题与副标题 `settings.clipboard_auto`、`settings.clipboard_auto.desc`（措辞取自设计稿），BR-TEXT-12 细则归为普通；三处 44001 弹窗说明句（`withdraw.risk_blocked.desc`、`login.risk_blocked.desc`、`phone_change.risk_blocked.desc`）与 `cs.appeal_entry` 措辞不改，用处一列改为指向 BR-ID-36 细则「被拦截请求申诉」（「客服核实后会帮你登记」现在有后台的登记对象承接）。状态不变，没有新增条目与错误码。

2026-10-06 写入 规划/12 §9 已确认的保守默认（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §6.3）：BR-TEXT-14 表 C `jump.taobao_sdk_unavailable` 的显示条件补「已初始化而拉起失败」、写明不另出找回入口（12 L-05）；`link_landing.invalid` 补「别人的分享 link 因分享者授权失效」（12 L-14）。没有新增文案键，状态不变。

2026-10-06（docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）：BR-TEXT-14 表 C `price_basis.general` 默认文案随 BR-PRICE-03 的 price_basis 去掉「跨店满减」，含义不变。

2026-10-06（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §3、§9、§10）：BR-TEXT-14 表 C 新增 `price_basis.general`（无券商品与混排列表的价格口径说明，代理取名）与「淘宝本次打开方式领不到券·确认弹窗」（键名待补）两行，`btn.buy.rebate_suffix` 行改注为已确认；BR-TEXT-20 细则「分享页文案」补离开分享页即丢弃编辑、不弹窗；BR-TEXT-21 细则补 AI 助手报表的「成交」口径；BR-TEXT-01 细则补风控冻结时提现按钮不置灰的指针。状态不变，没有新增条目。

2026-10-06 剩余旧标注处理（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §14；00 §8 第 ① 类同步，原需负责人确认的默认按 规划/11 §7.1 交 Jev 判断）：BR-TEXT-14 表 B `50304.rank_unavailable` 文案、表 C「收藏」行按默认确认，「热销榜·说明」行改注负责人 2026-10-05 已确认；表 C 新增 `price_trend.title.general`、`price_trend.source.general`（无券商品的价格走势标题与说明，代理取名）；50301 data.reason 与 C-03 改注代理自定（00 §9），G-04 改注负责人 2026-09-30 已确认。状态不变，没有新增条目与错误码。

2026-10-06 后台登录错误码（CT-02f 前置；00 §8 第 1 类：§13.11 分配规则写明新码由负责当前接口任务的代理按码段顺序分配，只配码不改 BR-ID-34 规则）：BR-TEXT-14 表 A 新增 10008、10009 两行，10003 文案改为不限定验证方式，20002 动作补子键；表 B 新增 10001.login_ticket_expired、10003.verify_phone_missing、20002.totp_invalid、20002.totp_bind_invalid、10403.admin_ip_not_allowed、10403.admin_permission_denied（码值见 13 §13.11；同日按 Codex 评审改：动态码错误由 10008 改归 20002，10009 的解锁时刻按 BR-TEXT-11、包内默认不写时长）；设计稿有原文的照抄设计稿，其余措辞是代理补全的默认，待负责人确认；新键都不属 BR-TEXT-12 细则「资金术语键」，归普通。状态不变，没有新增条目。

2026-10-06 规划/12 §9 同步类不一致清理（`docs/changes/20261006-流程图不一致同步.md`，00 §8 第 ① 类；原需负责人选择的几处按 规划/11 §7.1 交 Jev）：本文件按 12 §9 的同步项修正引用与细则，条目状态不变；交 Jev 选择、待财务确认与撤回的内容见该记录 §2、§3、§6；逐条见该变更记录。

2026-10-17 优券汇第四轮复核借鉴（`docs/changes/20261017-优券汇第三轮复核借鉴.md`，00 §8 第 ① 类，按 D19 只借鉴做法；试行细则，实现期发现不合适由编排撤回）：BR-TEXT-05 细则补「未知状态下不显示写动作按钮」（详情页遇到未知状态编码时只显示 UNKNOWN 文案与查看、刷新，不显示含 reason.action 在内的任何写动作按钮）。状态不变，不新增、不作废条目；UNKNOWN 文案本身仍在 BR-TEXT-02 正文与 BR-TEXT-12 细则维护。

2026-10-17 剪贴板自动识别改版（`docs/changes/20261017-剪贴板自动识别改版.md`，00 §8 第 ② 类，负责人 2026-10-17 选「全按新稿改」）：BR-TEXT-14 表 D 新增首次用途说明弹层 `clipboard.consent.title / .body / .enable / .not_now`（占位措辞，法务定稿）；表 C 新增 `clipboard.paste_hint / .agent`，`settings.clipboard_auto.desc` 副标题改写、适用范围改三端默认关闭，`clipboard.prompt` 保留不用（三端都不再出自有提示条，原 G-20 作废）；BR-TEXT-12 细则归类补这些键。各条状态不变。第 2 轮评审后：表 D 加鸿蒙专用 `perm.clipboard.purpose / .denied_forever`（perm. 前缀，归类沿用表 D 规则），`clipboard.consent.not_now` 的说明改为只不启用自动读取；第 3 轮后表 D 再加 `perm.clipboard.system_purpose`。

2026-10-18 规划同步积压（`docs/changes/20261018-规划同步积压.md` §1，00 §8 第 ① 类，代码仓库契约 CT-02j 已定）：BR-TEXT-14 表 A 新增 30154、44004 两行（只在后台返回，码值见 13 §13.11）；措辞是代理补全的默认，待负责人确认；后台文案不进 App 包内默认（规划/03 §9）。状态不变，没有新增条目。

2026-10-18 登录注册改版（`docs/changes/20261018-登录注册改版.md`，00 §8 第 ② 类，负责人 2026-10-18 对登录注册审稿报告第 6 节「全部按推荐」）：BR-TEXT-14 表 C 新增登录页协议句 `login.agree.text`、一键登录页协议句 `login.agree.text_carrier` / `.text_huawei`、协议确认框 `login.agree_confirm.*`（按钮按动作命名为负责人所定，标题与正文为占位措辞）、验证码页 `login.code.help_entry`、`login.last_method_tag`、登录页待绑定码提示 `login.pending_invite`、登录后填写邀请码页 `invite.post_login.*`、`invite.bound_toast`、`invite.auto_bind_failed`；`invite.bind_phone_guide.*` 改为整页说明并改写措辞，`invite.notice_inviter` 的出现位置随登录页取消邀请码输入框改写。新键都归普通（BR-TEXT-12 细则「清单以外」），状态不变，没有新增条目与错误码。

2026-10-18 登录 v2 画板定稿前的文案键（`docs/changes/20261018-登录注册改版.md` §10「补充」，00 §8 第 ① 类；依据登录注册 v2 高保真画板三轮 Codex 对抗审查后的「建议改字典」，编排 2026-10-18 裁定采纳 7 条、不采纳 1 条）：BR-TEXT-14 表 C 新增 `login.agree_confirm.body_oauth`、`login.code.countdown`、`login.code.resend_needed`、`login.network_retry`、`login.risk_blocked.desc_send`；`invite.bind_phone_guide.body` / `.body_before_buy` 按句拆为 `.benefit` / `.merge_hint` / `.before_buy_warn`（文字不改，原两键保留不用）；购买版绑手机页右上按钮复用 `invite.post_login.skip_before_buy`，不另设键。`login.risk_blocked.desc` 的改写未采纳（三处 44001 弹窗同结构、措辞不改，2026-10-05 已定，等三处设计稿一起定）。新键都归普通，BR-TEXT-12 细则「资金术语键」的普通一项补登，`.benefit` 含「提现」、写了例外理由；状态不变，没有新增条目与错误码。

2026-10-19 邀请奖励与登录精简（`docs/changes/20261019-邀请奖励与登录精简.md`，00 §8 第 ② 类，负责人 2026-10-19 在对话中确认）：BR-TEXT-14 表 C——`invite.notice_inviter` 只在邀请落地页显示（App 内三处取消）；`login.pending_invite` 旁不再显示告知句、邀请奖励活动有效时显示新键 `invite.reward.tip`；填写邀请码页新增 `invite.post_login.optional_hint`，`invite.post_login.desc` 保留不用；`invite.before_buy_tip`、`invite.bind_phone_guide.before_buy_warn`、`invite.post_login.skip_before_buy`、`.before_buy_hint` 随购买不再触发插页保留不用（键名不复用）。BR-TEXT-12 细则：`invite.reward.tip` 归资金术语（带 {amount}），`invite.post_login.optional_hint` 归普通。BR-TEXT-19 表加 `REWARD`（sub_type=invite）的名称。状态都不变，没有新增条目与错误码。

2026-10-21 首页弹窗动效与搜相似商品（`docs/changes/20261021-首页弹窗动效与搜相似商品.md`，00 §8 第 ② 类，负责人 2026-10-21 在对话中确认）：新增 BR-TEXT-26「首页弹窗的动效与兜底」（已确认；文件要求、预取与播放细节是代理补全的默认，见细则）；BR-TEXT-14 表 C 新增 `btn.search_similar`「搜相似商品」（普通键），表 A 30141 行的动作加这个按钮（规则在 BR-PRICE-08 细则「搜相似商品」）。剪贴板邀请提示条（BR-INV-04、`clipboard.invite_prompt`）负责人同日确认保留，不改。没有新增错误码。

2026-10-21 App 内高保真三批定稿回写（docs/changes/20261021-App内高保真定稿回写.md，00 §8 第 ① 类；依据 `docs/changes/20261021-App内高保真第1批定稿.md`、`…第2批定稿.md`、`…第3批定稿.md` 的「待回写清单」，文案取自定稿画板里设计起草的原句，各行注明画板名）：BR-TEXT-14 表 B 新增 `30303.payee_daily_count`（BR-WDR-04 细则要求的子键）与按所在页面选用的场景子键 `30101.auth_unavailable.auth_manage`、`30102.auth_unavailable.auth_manage`、`30151.auth_manage`、`30411.phone_change`（W-15）；表 C 新增第 1 批游客价值卡，第 2 批钱包、提现页、收款账号、劳务协议改版、核实身份（旧号加验）、找回记录与找回驳回原因的用户侧文字、订单页找回入口、余额流水、订单申诉、AI 助手卡片的界面文字，第 3 批「我的」、邀请、收藏夹、消息中心、公告、通知设置、设置、绑定与更换手机号、二次验证摘要、注销、账号状态与账户申诉、帮助中心、客服、可选更新提示、通用断网与页面维护各键（W-01～W-07）；表 C 改 `cs.copy_link` / `cs.go_help` 的用途（加客服打不开时的半屏，W-14）、`cs.appeal_entry` 的用处（加收款账号）、`invite.post_login.optional_hint` 改为按 BR-TEXT-13 由 backfill_hours 渲染并删去过时备注（W-11）；表 D 新增 `privacy.second_notice.title`、两份清单名称、隐私中心个性化与通知用途、通知设置未申请提示、实名单独同意弹层各键，首启弹窗与二次说明两行补画板占位措辞；BR-TEXT-01 收益看板文案表新增 `earnings.as_of`；BR-TEXT-22 表新增 `agent.earnings.last_withdrawal`；BR-TEXT-19 表 BAD_DEBT_WRITEOFF 行的 hint 指向新键；BR-TEXT-20 细则「分享页文案」默认模板与例子补最后一行价格口径说明（键按 BR-PRICE-17）。由负责人、运营或法务提供正文的（邀请规则摘要与活动规则、注销须知、实名同意书）只建键并注明待提供，不起草正文；画板没有原句、由代理补全的几处在行内注明。新键的资金术语归类按 BR-TEXT-12 细则「资金术语键」的认定规则：已有前缀覆盖的照前缀（`wallet.`、`withdraw.`、`ledger.`、`earnings.`、`claim_reject_reason.`、`agent.earnings.`、`error.303` 等），其余待编排补登 `specs/fund-term-keys.yaml`（2026-10-22 已随 CT-16f～CT-16i 补登）。只登记键与文案，不改规则；各条状态不变，不新增 BR-TEXT 条目与错误码。

2026-10-22 编排裁定 D10-115 G-V09 及其更正（第 ① 类文案键登记）：BR-TEXT-14 表 C 末尾新增 `search.placeholder`（首页）与 `basic.search.placeholder`（基本模式首页）。状态不变。

2026-10-22 CT-26c、CT-26e 码号与路由登记（第 ① 类，依据 identity 线形状稿，CT-26c 待 funds 评审（两张契约 2026-10-23 已合并：CT-26c 旧 #1353、CT-26e 旧 #1272）；码号与路由是契约线建议、代理补全的默认）：BR-TEXT-14 表 A 新增 error.10010、error.20005、error.30418。状态不变。

2026-10-22 编排裁定 D10-150、D10-151（第 ① 类）：BR-TEXT-22 `agent.tool_status.*` 行的多平台合并显示写定（原写交契约线定）：新增多平台模板键 `agent.tool_status.search_products.<phase>.multi`（带 `{platform_names}`），单平台仍用平台后缀键（D10-151 修正 D10-150「不另设合并键」）。状态不变。

2026-10-22 编排裁定 D10-141（第 ① 类）：BR-TEXT-23 RISK_STATE_CHANGED unbanned 的触发不含申诉撤销，申诉撤销封禁只发 APPEAL_RESULT account_revoked，模板加 `{need_reauth}`（代理补全的默认）。状态不变。

2026-10-22 编排裁定 D10-136 与 couli #172 评审 r2（第 ① 类）：BR-TEXT-22 `agent.suggest.clarify.reference.1–3` 写明「第 3 个」只在最近结果集至少有 3 张卡时出现；`agent.tool_status.*` 行注明多个平台合并显示的写法交契约线随 CT-16 续段定，`{平台}暂时查不到` 与 BR-TEXT-14 表 C「Agent 单平台搜索失败」互相指向；BR-TEXT-12 细则「资金术语键」的「其余归普通」一句补 `agent.tool_status.get_rebate_quote.*` 除外。状态不变。

2026-10-22 编排裁定 D10-135 ① 与 #169 评审 r2 N1（第 ① 类文案键登记）：BR-TEXT-22 表新增 `agent.notice.platform_unrecognized`、`agent.suggest.clarify.{reference,price,platform}.1–3` 与 `agent.tool_status.*` 模板（同日按 couli #172 评审 r1 改为定稿画板措辞，三阶段都有带平台的键；价格快捷选项在 BR-TEXT-22 正文写明例外；新键在 BR-TEXT-12 细则「资金术语键」归类）；BR-TEXT-14 表 C 新增 `settings.nickname.hint.plain`、`reverify.id.fail_limit.plain`（变量取不到时的不写数字措辞）。均为代理补全的默认，状态不变。

2026-10-22 couli #176 r1 评审修改（`docs/changes/20261022-后台风控联盟订单接口形状.md` §4）：BR-TEXT-25 取值表补 8 行新枚举的后台中文名（risk_rules.status、order_sync_requests.mode / status、rights_imports.kind / time_basis / status、rights_import_failure_reason、admin_union_auth_sessions.status），代理补全的默认，编码以契约为准。

2026-10-23 couli #178 r2 评审修改（编排裁定 D10-185）：BR-TEXT-14 封禁说明页加 `risk_notice.data_copy_entry`，两句 `.banned.desc` 补「有个人信息副本时也可以在本页下载」（代理起草）；BR-TEXT-23 细则封禁一句补副本入口。

2026-10-23 couli #178 r3 收尾（编排裁定 D10-192）：BR-TEXT-14 封禁页与 BR-TEXT-23 细则的 D10-185 标注删去「Jev 判断」；封禁页副本入口的画板已登记待补（couli-runs/ADMIN-backend/followups-ledger.md）。

2026-10-23 编排裁定回写（`docs/changes/20261023-d10-writeback.md` §3，编排裁定 D10-176，第 ① 类码号登记）：BR-TEXT-14 表 A 在 30154 之后新增 30155（后台推广位启用被拒，后台文案，代理补全的默认，待负责人确认）。

2026-10-23 提现副文案措辞修正（编排裁定 D10-228 ③，内容线 CT-16m 核对时报来；00 §8 第 ① 类）：BR-TEXT-08 细则补「兜底句代入 {reason} 时用不带金额的一版」（「收款渠道未能完成这笔转账」，代理补全的默认，用于 BR-WDR-25 FAILED 副文案与 WD_FAILED 模板的 {reason}；原兜底句不改），避免金额与退回说两遍。状态不变，不新增条目与错误码。

2026-10-23 提现原因文案、改账号入口与 30155 文案（编排裁定 D10-228 后续、D10-229、D10-231；00 §8 第 ① 类：措辞同步与指针更正，不改资金规则、分支条件与对用户的承诺）：BR-TEXT-08 驳回原因表 USER_REQUEST 去掉与 REJECTED 副文案重复的「金额已退回余额」，细则补「原因文案只说原因」一段与例子（NEGATIVE_BALANCE 一句未改，待编排定）；BR-TEXT-08 正文「【修改收款账号】只对 PAYEE_\* 显示」改为指向细则逐码清单，细则补逐码判定一句。另按编排裁定 D10-231：BR-TEXT-14 表 A 30155 的后台文案与说明改为按联盟账号（同账号同场景至多一条启用）。状态不变，不新增条目与错误码。

2026-10-23 负余额驳回的副文案分支（编排裁定 D10-233 ②；00 §8 第 ① 类：编排裁定回写，不改分录与原因文案）：BR-TEXT-08 细则「原因文案只说原因」末句的待定事项改为指向 BR-WDR-25 新增的 rejected_offset 一行（NEGATIVE_BALANCE 原因句本身不改）；BR-TEXT-06 表 REJECTED 行补同一指针。状态不变。

2026-10-23 负余额驳回的推送模板、30419 文案与 30417 扩展（编排裁定 D10-235、D10-246；00 §8 第 ① 类：编排裁定回写与码号登记，不改分录与原因文案）：BR-TEXT-09 细则模板表在 WD_REJECTED 下加一行——驳回原因为 NEGATIVE_BALANCE 时用「提现未通过：{reason}；抵扣后的余额以钱包显示为准」，不带金额（代理补全的默认，措辞可由负责人调整），其余驳回原因不变；BR-TEXT-08 细则「原因文案只说原因」补同一指针；BR-TEXT-14 表 A 在 30418 之后新增 30419（后台客服代办不受理，后台文案，代理补全的默认，待负责人确认；契约 CT-24q）。状态不变。另：表 A 30417 行的适用范围扩到个人信息副本企业微信路径的下载，表 B 新增子键 30417.data_copy（编排裁定 D10-246，2026-10-23；代理补全的默认，待负责人确认）。

2026-10-24 短信渠道登记与后台渠道开关（负责人 2026-10-24 提出，`docs/changes/20261024-短信模板与通知开关后台编辑.md`）：BR-TEXT-20 细则新增「短信渠道登记与后台渠道开关」（取值为代理补全的默认），BR-TEXT-09 细则加渠道列为默认渠道的一句指针。状态不变，没有新增条目与错误码。

2026-10-24 个人信息副本交付文案（admin 线 B1-27h 前置，00 §8 第 ① 类补齐文案，代理补全的默认）：BR-TEXT-23 细则新增「个人信息副本的交付通知」（DATA_COPY_READY 推送 + 站内、DATA_COPY_CODE 短信），BR-TEXT-20 细则「短信渠道登记与后台渠道开关」把 DATA_COPY_CODE 列入只能换模板不能关。状态不变，没有新增条目与错误码。

2026-10-24 后台消息模板页定稿回写（负责人 2026-10-24「设计稿 没问题」；编排裁定 D10-335 ②，00 §8 第 ① 类码号与文案登记）：BR-TEXT-14 表 B 新增 `20001.notify_channel_locked`、`20001.notify_preview_vars_mismatch`、`20001.notify_code_ttl_mismatch` 三行（后台文案；后两句取定稿画板原文，前一句画板没有对应原文，代理补全的默认），reason 登记见 13 §13.11。同日按编排裁定 D10-337（以负责人定稿画板为依据），BR-TEXT-20 细则「短信渠道登记与后台渠道开关」补模板类型锁定、「待测试」登记与启用、短信开关的就绪条件、列表读取与写操作的权限四处；又按编排裁定 D10-339 补六处细节（稍后启用、放弃新配置、资金类编码的启用、首次登记的措辞、保存时没有验证手机号、默认含短信的编码未就绪），表 B `20001.notify_preview_vars_mismatch` 行同步首次登记的写法。BR-TEXT-14 与 BR-TEXT-20 的状态都不变，没有新增条目与错误码。

2026-11-01 后台客服代办三对话框定稿回写（`docs/changes/20261101-后台客服代办三对话框定稿.md` §2 第 3–6 项，规格 `design/specs/admin-user-assist.md` §3、§7；定稿第 6、7、18、19 项由 Jev 判断后回写（规划/11 §7.3 第 13 项），负责人 2026-10-31 整稿通过；00 §8 第 ① 类文案键登记）：BR-TEXT-14 表 B 新增 `30419.<reason>` 七行（realname_not_verified、account_deleting、account_deleted、withdrawal_in_progress、reverify_pending、identity_blacklisted、delivery_undecided；不带业务名的中性句，以定稿画板句去掉业务名为底稿，account_deleting 一并登记 data.stage 的叫法冷静期 / 处理中）与场景子键 `30411.admin_profile`、`50301.realname_vendor`；BR-TEXT-25 取值表补 `personal_data_copy_status`、`personal_data_copy_delivery` 两行（编码照契约 `contracts/enums/identity.yaml`）。50301 含义的扩大见 13 §13.11。状态不变，没有新增条目与错误码。

2026-11-01 银行卡核验服务不可用的提示（同日 50301 扩义的后续，编排 2026-11-01 规划小修；00 §8 第 ① 类文案键登记，句子是代理补全的默认）：BR-TEXT-14 表 B 新增场景子键 `50301.bank_vendor`「银行卡核验服务暂时不可用，请稍后再试」，用于收款账号保存（`PUT /v1/me/payout-account`，savePayoutAccount）在卡 BIN 来源或银行卡核验服务不可用时返回的 50301（BR-WDR-02），不再回落表 A 50301 的「维护中」句；13 §13.11 50301 行客户端动作同步。状态不变，没有新增条目与错误码。

2026-11-01 短信服务商不可用的后台提示（同日 50301 扩义的后续，编排 2026-11-01 规划小修；00 §8 第 ① 类文案键登记，句子是代理补全的默认）：BR-TEXT-14 表 B 新增场景子键 `50301.sms_vendor`「短信服务商没有受理，请核对签名与模板 CODE 是否已审核通过，改好后重新测试」，用于后台「消息模板」页短信登记的保存并测试发送与重新测试（adminRegisterNotifySms、adminRetestNotifySms）在短信服务商拒收或出错时返回的 50301（13 §13.11 50301 行 ④，BR-TEXT-20 细则「短信渠道登记与后台渠道开关」），不再回落表 A 50301 的「维护中」句；句子以定稿画板 AdmNotifySmsTestSendFailed 的提示句为底稿。13 §13.11 50301 行客户端动作、`design/specs/admin-notify-templates.md` §3 同步。状态不变，没有新增条目与错误码。

2026-11-05 后台提现驳回与未知结果处置的拒绝原因文案（编排 D10-628，契约 CT-24zp、CT-24zs 的 20001 子原因；00 §8 第 ① 类文案键登记，句子是代理补全的默认）：BR-TEXT-14 表 B 在 20001 子键处新增 reject_attempt_exists、reject_query_required、reject_query_success 与 resolve_query_failed、resolve_too_early、resolve_bill_unverifiable、resolve_query_unverifiable、resolve_paid_at_invalid、resolve_order_id_taken、resolve_identity_missing 十行，都是后台文案、不进 App 包内默认。状态不变。

2026-11-06 W10 凭证交叉核对的拒绝文案（编排 D10-703；00 §8 第 ① 类文案键登记，句子是代理补全的默认）：BR-TEXT-14 表 B 在 20001 子键处新增 resolve_order_id_other_order、resolve_order_id_mismatch、resolve_amount_mismatch 三条后台文案。

2026-11-04 搜索页输入框占位（编排裁定 D10-617，APP-06x 三端搜索视觉任务书 Q11；00 §8 第 ① 类：文案键用法登记，不新增键、不改取值）：BR-TEXT-14 表 C `search.placeholder` 行把「搜索页输入框暂沿用本键，到搜索页视觉任务再定（D10-119 H-V03）」定为搜索页输入框也用本键；`basic.search.placeholder` 行补「基本模式进搜索页时输入框也用本键」（基本模式不能调识别接口，BR-ATTR-29 细则，占位不提粘贴链接）。高保真画板 SearchTyping-v2 占位写「搜商品或粘贴链接」，措辞以本表为准。状态不变。

2026-11-05 返利按接口实际金额展示（`docs/changes/20261105-返利按接口实际金额展示.md`，00 §8 第 ② 类，负责人 2026-11-05 在编排会话里明确确认）：BR-TEXT-03 的「比价风险」行（PAID 时显示区间 + hint「如被判定为比价订单，返利按较低金额计算」）作废，改为「比价订单」行——is_price_compare=true 的订单在订单列表与详情显示标识，金额与状态 hint 照常按接口返回的实际佣金；「比价无返利」行与「查看说明」入口保留；正文去掉「首次预估为区间时取上限」。BR-TEXT-02 PAID 行金额改为单一金额、细则补「比价订单标识」一段；BR-TEXT-10 RebateTag 一句注明区间不再出现；BR-TEXT-14 表 C 新增 `order.tag.price_compare`「比价订单」（键名是代理补全的默认，用词取负责人原话），BR-TEXT-12 细则「资金术语键」单列这个键，BR-TEXT-13「比价」allow_keys 加这个键、原比价变体 hint 停用。同日对抗审查后：BR-TEXT-03 影响面补订单列表接口与 OrderList；「比价订单」行写明归属（订单列表为负责人原话、订单详情按编排口径、显示范围与并列规则为代理补全的默认）、标识随订单同步更新、AI 订单卡与推送不显示；「比价说明入口」补「同一订单详情页只出一个『查看说明』」的去重规则（代理补全的默认）；BR-TEXT-02 PAID 行附加说明去掉标识一句（表后已有专段）；BR-TEXT-09、BR-TEXT-10 与表 C btn.buy.rebate_suffix、share.est_promo 的区间写法注明只作兼容；BR-TEXT-12 资金术语键单列补 rebate_estimate、rebate_compare（「以结算为准」从未取名清单移出）；BR-TEXT-13 把 order.tag.price_compare 移到推送分句之后并注明不进推送。各条状态不变，没有新增条目与错误码。

2026-11-06 H5 页面标题补登（编排 D10-745，00 §8 第 ① 类）：BR-TEXT-14 表 C 新增「H5 页面标题」一行，8 个页面的 .title 取页面名（代理补全的默认），与「我的」宫格格名并存。

2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`，00 §8 第 ② 类，负责人 2026-11-04～11-05 在编排会话里逐轮给意见（r2–r13），按 r13 为最后一轮、按 §8 直接回写）：BR-TEXT-14 表 C 新增 `btn.buy.rebate`「购买预估返 {amount}」、`btn.buy.rebate_unknown`「购买可返利」（负责人改定拍板第二批 TRADE-21 的按钮文案；原话里的「返现」按 BR-TEXT-13 改为「预估返」）、`no_rebate.notice`「这件商品暂无返利」，以及商品详情的券标签、主图页码、标题前平台标签、店铺块与店铺评分、价格走势最常见价与拼多多走势、反馈入口与反馈半屏各键（措辞取定稿画板，键名是代理补全的默认）；`btn.buy.rebate_suffix` 与 `btn.buy.coupon` 保留不用、键名不复用，`btn.buy` 改为「购买」、只用于 `LinkLanding`（分享中间页京东、拼多多的购买按钮仍按 规划/12 §9.3 L-16 待补），`btn.buy.no_rebate` 只用于点击时才变成无返利的卡（代理补全的默认）；`rank.sales.neutral` 扩到商品详情的拼多多销量行，`rebate_amount_unknown`、`rebate_login_to_view` 两行补按钮写法。BR-TEXT-12 细则「购买按钮」改写，「资金术语键」补新键归类与例外理由；BR-TEXT-13 细则「虚拟数据」扩到商品详情的销量与店铺评分，「降价表述」写明最常见价是中性统计，另补新文案的禁用词核对；BR-TEXT-04 正文与细则：商品详情不再显示入账说明（负责人 2026-11-05：「这段介绍请移除掉，不适合展示在这里」），PAID 订单照旧；BR-TEXT-16、BR-TEXT-24 细则各加一句标题前文字标签的范围。同日对抗审查后：BR-TEXT-12 细则「购买按钮」的 `btn.buy`「购买」只用于 `LinkLanding`、标为代理补全的默认，分享中间页京东、拼多多的购买按钮仍待补（规划/12 §9.3 L-16）；表 C「商品详情·反馈半屏」行写明原因的归属（负责人定加反馈入口，「价格不对 / 返利不对」出自编排提议并获负责人同意，「商品信息有误 / 其他」为代理补全）。同日第二批审查修改：BR-TEXT-14 表 C 新增收藏夹无返利汇总 `favorites.no_rebate.notice`「有 {count} 件收藏的商品暂无返利」与 `favorites.no_rebate.clear`「清除」（收藏夹不出无返利商品的卡依负责人 r11，措辞与键名是代理补全的默认），`no_rebate.notice` 不再用于收藏夹，`btn.search_similar` 行的用法改为放在提示旁；BR-TEXT-15 细则：首版 unknown 分支的按钮按 BR-TEXT-12 细则「购买按钮」取（原「去购买」），判定 3、3′ 说明句去掉与按钮金额重复的「本 App 预估返 {rebate}」，判定 4 拆为 unknown 无返利（首版在用，按 BR-PRICE-08 不出卡、只提示、不提淘礼金）与 C 类无返利（随 D7 后续接入），例子改写（两处取舍经 Jev 判断，代理补全的默认）；BR-TEXT-12 细则「资金术语键」补两个新键的归类，`tlj.` 前缀的说明同步；BR-TEXT-17 细则热销榜名次一句加 BR-PRICE-08 过滤的指针。同日审查后（详情显示的残留与矛盾）：BR-TEXT-04 影响面改为 PAID 订单的入账时点文案、验收补「商品详情不出现」，细则「取代」「来源」补 2026-11-05 的旧写法与变更记录；BR-TEXT-14 表 C `spec_min_price_note` 写明商品详情的位置（券标签那一行），新增 `jd.plus_note`（京东 PLUS 提示，Jev 判在详情显示，BR-CALC-17），`deletion.cooling.readonly_note` 改为「不能购买、提现和邀请好友」（购买按钮不再叫「领券购买」）；BR-TEXT-12 细则「资金术语键」单列补 `jd.plus_note`。各条状态不变，没有新增条目与错误码。同日审查后（取值落点）：BR-TEXT-13 细则「降价表述」与 BR-TEXT-14 表 C `price_trend.current` / `.mode` 一行里最常见价的统计口径改指 BR-WATCH-19 细则，`feedback.submit` / `.sent` 一行的每日上限改指 BR-ID-02 细则；文案不变。同日收尾审查后：BR-TEXT-12 细则「资金术语键」单列补 `deletion.cooling.readonly_note`（说的是冷静期内不能提现，按 ① 归入），表 C 该行删去自定的「仍归普通类」，画板改稿范围改为注销页各画板；BR-TEXT-13 细则补核同日新增与改写的四个键（没有命中）；BR-TEXT-14 表 C `favorites.no_rebate.*` 与 `share_hub.*` 两行补「从收藏夹选」没有可选商品时的用法；BR-TEXT-17 细则热销榜名次改为被过滤的名次空缺、其余沿用频道原位次。文案取值不变。

2026-11-06 通用状态键与金额缺失展示（设计标准整改 DSX-01，`docs/changes/20261106-通用状态键与金额缺失展示.md`；文案键登记与影响面改正属 00 §8 第 ① 类，金额缺失的显示按 规划/11 §7.1 由 Jev 判断、事后报告）：BR-TEXT-14 表 C 新增通用状态键 `state.loading`、`state.load_failed.title` / `.desc`、`state.timeout`、`state.retry`、`state.empty.default`、`state.value_missing.a11y`（键名、措辞与用法是代理补全的默认，「加载失败」取定稿画板 StateLoadFailed），断网沿用 `net.unavailable`、`net.stale_data` 并在两行注明，取代三端各模块的草稿键（`wallet.load_failed`、`me.load_failed`、`withdraw.load_failed`、`home.loading`、`order_list.network_error`、`order.network_error` 等）；表 C 之后的说明补「通用状态键」一段，供状态目录 `specs/ui-states.yaml`（UI-STATES）逐行引用；BR-TEXT-14 影响面里 error-codes.yaml 的写法改为「reason 枚举；不设 text_key 字段，按 error.&lt;code>[.&lt;reason>] 命名约定取键」（与契约头注释一致）；BR-TEXT-10 一览行与细则新增「金额缺失」（不补 0，金额位显示「—」，同一块全缺或缺的是操作依据时整块进错误态）；BR-TEXT-12 细则「资金术语键」归类（`state.value_missing.a11y` 单列为资金术语，其余归普通）；BR-TEXT-13 细则核对新键，没有命中。各条状态不变，没有新增条目与错误码。

2026-11-07 入账后结算负差调减通知（编排裁定 D10-773、D10-791；契约 CT-26za 已合并；00 §8 第 ① 类，模板句与 {amount} 写法是代理补全的默认）：BR-TEXT-09 模板表新增 SETTLE_ADJUSTED 自购 / 分享 / 邀请三行，细则写明收信人、原因、跳转、幂等键与「{amount} 取调减额绝对值」；通知模板资金术语清单与 inbox.title 表各补一项。

2026-11-07 SETTLE_ADJUSTED 邀请变体用词（编排裁定 D10-803，按 BR-TEXT-01 修正，属同步缺陷）：邀请分佣（直推、间推）是「推广收益」，「邀请奖励」专指邀请双方奖励活动；BR-TEXT-09 模板表邀请行正文与 inbox.title 表 SETTLE_ADJUSTED 邀请短标题由「邀请奖励」改为「推广收益」，与 CLAWBACK 邀请变体一致；契约文案键随 CT-26zb 改（2026-11-07 已改，实际由 B1-12zd 落地，旧 #2663）。

2026-11-07 订单子原因清单（负责人 2026-11-07 给出参照清单并定「后台可选、App 透出给用户」，00 §8 第 ② 类负责人确认，对话中确认直接回写）：BR-TEXT-05「PUNISH 子原因」三项扩为「子原因 reason_sub」表——PUNISH 12 项、REFUND 两项（售中退款、结算后退款）、RIGHTS 一项（售后退款），desc 即用户看到的原文；写清自动映射来源（淘宝 / 大淘客 violation_type、京东 validCode、拼多多 fail_reason、淘宝维权按结算 / 收货时点）与后台人工单选；对不上的处罚归 PUNISH_ORDER 并告警。取代原「不暴露联盟术语」默认；待确认第 13 项关闭。

2026-11-07 京东违规码按订单失效（负责人 2026-11-07「订单失效就好了」，编排 D10-867）：子原因表写入来源里京东 validCode 13、25–28、36–43 与 30 由「映射到 PUNISH 子原因」改为按订单失效处理（同 30，PLATFORM_INVALID），不写子原因；代码仓库 FU-JD-VIOLATION-CODES-MAP 补 jd.csv（2026-11-08 已补，B1-04zga，旧 #2712）。

2026-11-08 拼多多状态 4 / 10 按订单失效（负责人 2026-11-08「这种单子出现时，只要联盟返回没有佣金 全部算失效 不返回则不显示订单」，编排 D10-1069）：子原因表写入来源里拼多多由「按 fail_reason 能对上的映射」改为按订单失效处理，不写子原因；fail_reason 没有取值枚举、也没有真实样本。BR-FUND-02 的同一改动见本提交。

2026-11-07 扣回通知的原因来源与金额隐藏的范围（编排裁定 D10-817、D10-871；00 §8 第 ① 类，澄清与代理补全的默认，不改范围与文案）：BR-TEXT-09 细则补一条——CLAWBACK 的 {reason.title} 取 order.clawed_back 载荷里的原因，R9 维权扣回为 RIGHTS、部分退款扣回为 PART_REFUND，缺原因只作旧事件的防御；BR-TEXT-10 细则「金额隐藏」写明商品卡、商品详情、AI 商品卡、识别结果卡的返利金额与购买按钮不在范围内，组件拿到隐藏状态时购买按钮回落「购买」；表 C btn.buy.rebate_suffix 行注明「金额隐藏开关未打开」条件随该键停用，btn.buy.rebate 不沿用。

2026-11-07 Agent 订单模板 summary 键补齐（编排裁定 D10-882；00 §8 第 ① 类，代理补全的默认）：BR-TEXT-22 表加 order_status.CREDITED_PART_CLAWED.summary「这笔返利已结算，其中部分已扣回，详情见卡片。」（状态文案带金额变量，不套拼法）；拼法一条补「带变量的不套拼法、须单列；包内默认逐键写进契约字典」。其余状态与原因的 summary 仍按拼法。条目状态不变。

2026-11-08 子原因人工值的覆盖次序（编排裁定 D10-957、D10-969；00 §8 第 ① 类，代理补全的默认，不改子原因表、金额与状态迁移）：BR-TEXT-05 细则「写入来源」② 补一句——人工对人工以最新一次为准（重复导入明确选了子原因的覆盖、没选的不动人工值；旧的处理中导入记录结案时不覆盖运营后改的值），每次覆盖都写审计。

2026-11-09 并号 10010 的处理指针（编排裁定 D10-1109；docs/changes/20261109-裁定回写批次.md §10；00 §8 第 ① 类指针同步）：BR-TEXT-14 表 A error.10010 的处理列加并号例外，指向 BR-ID-06 细则「待加验账号」。文案不变，状态不变。

2026-11-09 convert.off_reason 未配置时的取值（编排裁定 D10-1145；BR-TEXT-14 此项本为代理可自定的默认值，00 §8 第 ① 类）：细则由「默认 maintenance」改为未配置时按 not_launched，与 04 §10 features.platform_status 的派生规则、配置登记表同源：开关默认 off 时没配原因的多半是尚未放量的平台，按 maintenance 会把未开放平台提示成「维护中」。熔断触发的关闭仍一律 maintenance。

2026-11-09 鸿蒙震动权限的用途键（编排裁定 D10-1160；docs/changes/20261109-裁定回写第三批.md §2；00 §8 第 ① 类）：BR-TEXT-14 表 D 补 `perm.vibrate.system_purpose`，默认文案与 contracts/texts.default.json 现值一致。

2026-11-09 淘宝维权分不清收货前后时不写子原因（编排裁定 D10-1172；docs/changes/20261109-裁定回写第三批.md §5；00 §8 第 ② 类，按 规划/11 §7.1 先问 Jev，事后报告，负责人可推翻）：BR-TEXT-05 细则「写入来源」① 补这一种情况。只影响展示，不改金额、分录和状态迁移。状态不变。

2026-11-09 申诉结果站内信的落地（编排裁定 D10-1183；docs/changes/20261109-裁定回写第四批.md §2；00 §8 第 ① 类：代理补全的默认，只加落地，不改文案与发送渠道）：BR-TEXT-23 细则补一条。状态不变。

2026-11-12 Agent 设计补全（`docs/changes/20261112-Agent模型路径与缺口补全.md` §2.4；00 §8 第 ① 类文案键登记，措辞是代理起草的默认）：BR-TEXT-22 表新增 `agent.reply.empty`、`agent.suggest.empty.1–3`（空回复兜底，规则在 BR-AI-01 细则「意图兜底与不空回复」），`agent.notice.title_based` 一行写明由谁触发（BR-AI-18 细则）；补登代码已在用、包内默认缺失的 `agent.product_list` 与 `agent.card.claim_draft.submit`；`agent.notice.search_disabled` 注明 notice 卡不带变量位时的下发写法；新增 `agent.notice.quote_failed`；`agent.suggest.no_result` 写明 `{q_short}` 的取值；`agent.welcome` 加一种用途；表 A error.50302 的关键词位置按 04 §8.2 同步；BR-TEXT-12 细则「资金术语键」把新键归普通。状态不变。

2026-11-12 裁定回写第八批（编排裁定 D10-1315 ②(a)，`docs/changes/20261112-裁定回写第八批.md`；00 §8 第 ① 类文案键登记，不改规则；客户端代拟句与举报原因选项能否先登记，按 规划/11 §7.1 先问 Jev、事后报告）：BR-TEXT-14 表 C 补登三端 AI 助手页的界面文案键，分三部分——定稿画板与规划正文里有出处的 31 个；安卓、鸿蒙代拟、Jev 判为不涉及金额、承诺、授权与权利状态、且安卓或鸿蒙的代码里确有引用的 17 个（照客户端现文登记，标代理补全的默认，随 规划/05 B3-13 交负责人过目，不卡上线）；举报原因的 5 个预设选项（契约的 reason 仍是自由文本，不加枚举）。原「Agent SSE 断线」一行并入新行。另有 6 句代拟句因涉及承诺、授权、权利状态或资金术语，不登记、不新建键；另有 4 句也不登记——`material.title`「素材参考」（报价卡素材一行只用 BR-PRICE-10 的固定写法，自带「素材参考价」字样、没有单独的标题）、`history.load_failed`（对话记录整页加载失败按本条细则的通用状态键 `state.load_failed.*`）、`paste_hint` 与 `replying`（安卓、鸿蒙代码里除草稿表外没有引用，规划与定稿画板里也没有它们的位置）。各句去向见变更记录。表 D 末尾加两行指针（AI 单独同意弹窗、设置页撤回 AI 服务同意：键名与正文待法务定稿，规划/06 Q-F3）。BR-TEXT-12 细则「资金术语键」写明 `agent.earnings.updated_at` 在 `agent.earnings.` 前缀内、其余新键归普通。状态不变。

2026-11-13 裁定回写第九批（`docs/changes/20261113-裁定回写第九批.md`；00 §8 第 ① 类，记录性修正与错引用改正，不改任何取值）：上一段第八批说明里「两端确有使用」改为「安卓或鸿蒙的代码里确有引用」、6 句不登记的原因补「或资金术语」；表 C「AI 助手·输入与发送」一行删去末尾指向不存在的键 `clipboard.paste_hint.agent` 的半句；BR-TEXT-21 细则 ESTIMATED 一行把「与 BR-FUND-18 estimated_fen 同口径」改为写明两者的差别（编排裁定 D10-1403 Q1）。状态不变。

2026-11-14 提现免二次验证（`docs/changes/20261114-提现免二次验证.md`，负责人 2026-11-14 当面决定，编排裁定 D10-1665；本文件只做摘要同步，00 §8 第 ① 类）：BR-TEXT-14 表 A 10001、10004、10005 三行，表 C 写请求结果未知一行与表后「通用状态键」一条，把「提现等四个需要二次验证的操作」改称「四个敏感操作」（BR-ID-10 细则「不适用的动作」），这一组仍含提现申请；表 C「二次验证弹层的本次内容」一行末尾「提现的同类摘要画板另有写法，未在本次登记」改为提现不再二次验证、不再登记。没有为提现单设的二次验证文案键，不新增、不作废任何键；10003 的文案与「二次验证」相关键照旧用于收款账号变更、换手机号与注销。状态不变。

2026-11-14 二次验证短信号码提示（编排裁定 D10-1679，00 §8 第 ① 类：为已定的展示补登文案键，不改任何取值）：表 C 新增 `step_up.sms.sent_to`「验证码将发送至 {masked_phone}」一行。展示「验证码将发往哪个号码」是编排裁定 D10-1566 W-2 定的，`GET /v1/me` 的 masked_phone 由代码仓库 B1-02zzza 下发；句子是代理补全的默认，状态不变。

2026-11-19 余额更正站内信与注销页文案（`docs/changes/20261119-余额更正站内信与注销页文案.md`）：① 余额更正站内信属 00 §8 第 ② 类——负责人 2026-11-18 在编排会话里回「要通知」（编排裁定 D10-2091：余额缓存按分录重算纠正后要告知用户），落实方案是编排裁定 D10-2092、D10-2093 ②、D10-2097（细节按 规划/11 §7.1 先问 Jev，负责人可推翻）：BR-TEXT-19 细则新增「站内信 BALANCE_CORRECTED」一段与例 7；BR-TEXT-09 细则「渠道」、BR-TEXT-20 细则「范围」两处只发站内信的编码清单加 BALANCE_CORRECTED；BR-TEXT-12 细则「资金术语键」的通知模板加 BALANCE_CORRECTED；表 C 消息标题一行加「余额更正」；12.1 表 BR-TEXT-19 行的影响面补该模板。② 注销页文案属第 ① 类（编排裁定 D10-2122，文案键登记与用词同步）：BR-TEXT-01 细则登记三个术语通用键 `term.withdrawable`、`term.estimated`、`term.negative`；表 A 30416 两列的「待扣回」改为 BR-TEXT-01 的「待抵扣」（包内默认不带 {amount}，D10-2122「两处都带」按表 A 表头收窄，编排确认），BR-TEXT-14 细则 30416 的渲染例与 BR-TEXT-12 细则资金术语清单里对 error.30416 的说明同步；BR-TEXT-23 DELETION_PROGRESS cancelled_negative 模板及其说明、资金术语清单里的同一说明也按 BR-TEXT-01 改为「待抵扣」（编排 2026-11-19 追加）；BALANCE_CORRECTED 默认正文用 BR-TEXT-01 的用户词「可提现余额」（编排 2026-11-19 追加）；表 C 注销页·须知、注销页·冷静期两行写明天数变量取 `/v1/config` 的 `compliance.deletion.*`（BR-ID-27 细则「天数的下发」），新增注销页标题与勾选句、注销的二次验证标题（文案待定）、读屏通用复选框三行，注销页复用的现有键写在新行里；BR-TEXT-12 细则 key 命名补 `term.<词>`、`a11y.*`，资金术语键清单补登新键。不新增、不作废 BR 条目，各条状态不变。

2026-11-20 账务自检自动更正与差错单分类（`docs/changes/20261120-账务自检自动更正与差错单分类.md`；负责人 2026-11-20 对账本复审题 1 回「B」，编排裁定 D10-2219）：BR-TEXT-19 细则「站内信 BALANCE_CORRECTED」与例 7 里「差错单里按分录重算」的说法改为同时覆盖系统自动更正与人工触发的重算，发送条件、渠道、变量与措辞都不变。同批补登（00 §8 第 ① 类）：BR-TEXT-25 `recon_diff_type` 行加 `blacklist_after_credit`（契约与数据库已有，规划漏登）。各条状态不变。

2026-11-20 运营位后台可配（`docs/changes/20261120-运营位后台可配.md`，00 §8 第 ② 类：负责人 2026-11-20 晚在编排会话里要求把编排建议的「后台可配」清单交账号 3 执行；规则细节是编排按该清单定的口径，负责人可推翻）：新增 BR-TEXT-28（运营位的位置、准入与不可配项）、BR-TEXT-29（运营位的排期、频次与徽标）、BR-TEXT-30（运营位的跳转目标与图标），均为默认假设。BR-TEXT-27 编号已由设计标准整改 DSX-05 预留给「品牌语气」（`docs/design-standard-fix-program.md`），本次不占用。BR-TEXT-17、BR-TEXT-24、BR-TEXT-26 只被新条目引用，正文与状态不变。2026-11-21 调整：负责人 2026-11-21 决定（编排裁定 D10-2317 ④）批 1 只留三项，BR-TEXT-28 正文「本期 `page_key`」改为指向细则新加的「分批」一段，BR-TEXT-29 细则的核对任务指针改为批 2；三条的规则取值与状态不变。

2026-11-23 后台二次验证三档（`docs/changes/20261123-后台二次验证三档.md`，00 §8 第 ② 类，负责人 2026-11-22 拍板、2026-11-23 确认，编排裁定 D10-2583、D10-2760）：BR-TEXT-12 细则「资金术语键」（资金术语键与模板的修改）、BR-TEXT-20 细则（通知渠道开关、短信登记、测试发送与启用新配置）改为不做二次验证，细则「取代」登记旧写法；BR-TEXT-01、BR-TEXT-09、BR-TEXT-23、BR-TEXT-25 里改资金术语措辞的「每次二次验证」随之去掉；BR-TEXT-14 表 A 10003 的说明改为按 sudo / strict 弹验证、表 B 10003.verify_phone_missing 注明随三档改造由契约线调整（文案不动；契约 CT-24zzv #752、服务端 B1-18lb #1097 已合并，2026-12-01）。另：2026-11-22 编排裁定 D10-2585、D10-2587（代理可定的默认值）——BR-TEXT-20 表 UNION_AUTH_EXPIRING 的触发列补按小时节点 union.auth_alert_hours（默认 6、1 小时）与跳过规则（见 BR-ID-24）。各条状态不变，没有新增条目与错误码。

2026-11-23 获取验证码被限流时显示剩余等待（编排裁定 D10-2767、D10-2773；00 §8 第 ① 类：补充文案与显示口径，不改已确认决定；键名与中文取安卓线交的清单）：BR-TEXT-14 表 C 新增 `login.get_code.wait`、`.wait_min`、`.wait_hour`、`login.code.countdown_min`、`.countdown_hour`、`login.code.can_resend`，`login.code.countdown` 行注明绑手机页与 60 秒以内的限流等待也用它；表 A 42901 行的动作与细则新增「获取验证码被限流时的等待显示」（秒 / 分钟 / 小时分段、向上取整、常驻红字与播报一次、契约补键前的过渡）；BR-TEXT-12 细则「资金术语键」把这 6 个键归普通。状态不变，没有新增条目与错误码。

2026-11-26 Agent 价格暂不可查文案键（`docs/changes/20261126-裁定与待并入批量回写.md` §2，编排裁定 D10-2666；00 §8 第 ① 类文案键补登）：BR-TEXT-22 固定话术表新增 `agent.notice.price_unavailable`（「暂时查不到这件商品的价格，请稍后再试。」），BR-TEXT-12 细则「资金术语键」归普通（代码仓库契约 CT-26zq 已先行落地）。状态不变。

2026-11-27 淘宝授权两个文案键（00 §8 第 ① 类，代理补全的默认，编排裁定 D10-3577；TB-WEBCODE-AUTH 契约小单 CT-17l 用）：BR-TEXT-14 表 C 新增 `auth.confirming`「正在确认授权结果」（措辞取 BR-ID-17 细则原文）与 `auth.taobao.completed_tap_again`「淘宝授权已完成，请再点一次购买」（五个候选经 Jev 判断后取最短、无括号的一条）；BR-TEXT-12 细则把两键归普通。条目状态不变，没有新增 BR 编号与错误码。

2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`；改进稿 24 张画板已定稿，依据是负责人 2026-12-04 对 D 编号各项与 X-8～X-18 的拍板、2026-12-05 对 D-01 行名、X-20 与分享保存新规则的意见、2026-12-06 对 X-22 的确认；改已确认的文案与写法属 00 §8 第 ② 类，按负责人在对话里的确认直接回写；新键的键名与措辞取画板，是代理补全的默认）：BR-TEXT-01 收益看板文案表新增 `earnings.view_orders`「查看订单」，`earnings.empty_hint` 下面接【去首页逛逛】（D-17）；BR-TEXT-02 映射表与 BR-TEXT-03 的「入账核对中」两种在「如有疑问请联系客服」后面带【联系客服】入口（D-18），细则「时间线」补已扣回、部分扣回订单的入账与扣回金额（`order_status.timeline.*`，D-16），细则「预售单的付款金额」补尾款未付失效后取已付定金（X-9）；BR-TEXT-05 例句的子原因按子原因表改为「虚假交易」（X-2）；BR-TEXT-10 细则「金额缺失」删去「提现估算」这个例子（D-23，原写法记入取代）；BR-TEXT-14 表 A 30153 补第三个出口【先不买了】（D-09）与分享页的按钮（X-12），表 B `30303.below_min` 扩到提现页常驻限额说明（X-20）、`30303.account_frozen` 与 `.self_purchase_required` 补后面的入口、`30303.payee_daily_count` 的提示位置改指提现页规格（X-14）、`30101.auth_unavailable` 补分享场景；表 C 改三处文案——`favorite.added` 由「已收藏」改为定稿句「已收藏，可在「我的 - 收藏夹」查看」（负责人 2026-12-06，X-22）、`ledger.title` 由「收益明细与余额流水」改为「余额流水」（负责人 2026-12-04，X-18）、「我的」宫格第 2 格由 `me.grid.wallet`「钱包」改为新键 `me.grid.withdraw_records`「提现记录」并新增余额卡入口 `me.balance.wallet_entry`「钱包」（`me.grid.wallet` 保留不用，D-21）；补用途：`auth.confirming` 补拼多多（X-19）、`share.save_images` 补「同一次进页已存过的图不重复存」的规则、两句提示与代价（负责人 2026-12-05 同意保留）、`withdraw.go_*` 补 `withdraw.go_real_name`「去实名认证」并扩到钱包与「我的」的「还差哪一步」（D-11）、`ledger.line.*` 补 `.referral`「邀请好友订单」、`state.loading` / `state.load_failed.*`、`favorites.go_home`、`deletion.funds.go_withdraw` 补新的使用位置；按改进稿 `gaps.md` §9.2 在表 C 末尾新增搜索输入、搜索结果与价格半屏、列表共用（`filter.current`、`filter.clear`、`list.no_more`，搜索结果、订单列表与空态组件三处共用）、优惠说明半屏（D-01）、商品图与多图预览、分享编辑选图区与文案编辑、【返回商品】、【先不买了】（D-09）、系统分享复制提示（D-06）、订单列表、钱包新用户、提现提交中、提现记录各行；价格半屏的标签与报错按 BR-TEXT-13、BR-PRICE-18 细则写「价格下限 / 价格上限」。BR-TEXT-19 表 CLAWBACK、SETTLE_ADJUST 两行写明邀请人视角第二行写「邀请好友订单」；BR-TEXT-20 细则「分享页文案」补预售与规格不确定商品不加额外限定语（X-16）；BR-TEXT-12 细则「资金术语键」补新键归类，BR-TEXT-13 细则补新文案的禁用词核对（没有命中）。授权管理未授权行的用途句另立键 `auth_manage.purpose`（取 `config.auth_tips[platform]` 首句还是另立键，按 规划/11 §7.1 交 Jev 判断：另立键 0.88、取首句 0.11，记录见变更记录 §8）；收益看板 `earnings.metric.credited.hint` 原句不改（改进稿 X-7，Jev：不改 0.91）；分享赚入口进来时【返回商品】的按钮字来源未定，本次不登记。各条状态不变，没有新增 BR 编号与错误码；钱包与「我的」进页取提现限制值、订单详情的入账与扣回金额字段、收益看板跳原生订单页带筛选三项待平台仓（契约线）承接。

2026-12-08 App 界面第 3 批回写（`docs/changes/20261208-App界面第3批回写.md`；第 3 批六张画板已定稿，依据是负责人 2026-12-07 改定做第 3 批（D-13 改为 A）与 2026-12-08 对 D-12、D-24～D-28 的拍板；改披露位置与手动粘贴提示属 00 §8 第 ② 类，按负责人在对话里的确认直接回写；补登文案键与补用处属第 ① 类，新键的键名是编排定的默认，措辞取画板）：BR-TEXT-14 表 C 末尾新增剪贴板识别半屏的标题与说明（`clipboard.sheet.*`）、游客记下邀请码（`clipboard.invite_saved`）、收藏夹删除确认框标题（`favorites.delete_confirm.title`）、链接落地页的价格时间（`link_landing.quoted_at`，D-26）与两句失效原因（`link_landing.invalid_reason.*`）、热销榜类目空态（`rank.empty.*`，定稿原文补登）、购买取消后的轻提示（`buy.cancelled.price_updated`，第 1 批定稿原句补登）、AI 卡缓存价格的时间（`agent.card.quoted_at`，BR-AI-04 细则原句建键）；补用处：`state.timeout` 补首页下拉刷新失败（X-26）、`settings.clipboard_auto` 补鸿蒙剪贴板权限说明屏标题（X-52）、收藏夹一行与 `link_landing.invalid` 一行改指新键；表 A 30131 补手动粘贴命中被关掉的平台（X-29），30132 补手动粘贴提取不出链接或口令时不预填（D-28）；表 D `perm.clipboard.purpose` 的出现时机改为首次满足自动读取门槛时（X-48，用途弹层 2026-10-30 已停用）；BR-TEXT-22 `agent.disclaimer.commission` 补「AI 推荐卡 ⓘ 说明末尾」（D-27，文字不变）；BR-TEXT-12 细则「资金术语键」补新键归类，BR-TEXT-13 细则补禁用词核对记录（没有命中）。各条状态不变，没有新增 BR 编号与错误码。同日后补（同一记录；D-29 是负责人 2026-12-08 在首页画板上的批注，X-24 是编排定，都只改用途列，00 §8 第 ① 类）：表 C 不带后缀的 `clipboard.paste_hint` 随首页去掉粘贴行标「保留不用」（键不删，照 `clipboard.prompt` 的先例），`.agent` 的用途写明 Android 自绘胶囊直接写这一句，`home.guest_value` 删去「本区主按钮仍是【粘贴】」（D-29，改进稿 X-69）；`clipboard.sheet.title` 写明手动粘贴的入口只按 BR-ID-16、首页常驻的粘贴行已去掉（D-29）；`net.unavailable` 补首页商品位置的块级断网提示（X-24）。措辞都不改，没有新增键。

2026-12-09 商品卡去掉无返利、下架、失效三类状态（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；负责人 2026-12-08 在 App 界面改进稿「商品卡」画板上批注去掉这三类卡，2026-12-09 定改进稿 D-30「点购买时返利为 0 照常跳转」、D-31～D-35 按推荐；改已确认的展示口径与文案属 00 §8 第 ② 类，2026-12-09 负责人确认，直接回写）：BR-TEXT-14 表 A 30141 的动作改为不置灰卡片——列表卡收起、轻提示带【搜相似商品】，详情保留标题出一句提示，Agent 场景在对话末尾追加（规则按 BR-PRICE-14），30121 不再给【仍去购买（无返利）】、改给【搜相似商品】、不外跳，排法与 30141 完全一样（Agent 场景同样带【换一批】，用户粘贴进对话的查返利卡两者都只带【搜相似商品】；D-35 c），两句话术都不变，30143 不动；表 C 新增 `favorites.unavailable.notice`「有 {count} 件收藏的商品暂时看不到」（D-32 选 A，取代 `favorites.no_rebate.notice`，【清除】改为先确认，确认框沿用 `favorites.delete_confirm.title`），`favorites.no_rebate.notice`、`favorite.invalid`、`favorite.invalid_desc` 与拼多多比价的 `no_rebate.price_compare.*`、`pdd.compare_reminder.*`（D-33）改为保留不用、键名不复用；`btn.search_similar`（D-31、D-35 c）、`agent.refresh_batch`、`buy.cancelled.price_updated`、淘宝领不到券确认弹窗（不再提返利为 0；这两处返利同时为 0 时不提返利是代理按 D-30「正常跳转」推出的默认，请负责人过目，BR-PRICE-13 正文 ②③）、`platform_no_rebate`（D-35 d，只限拼多多不用、其他平台照旧）改用途；`share_hub.*` 用途里「从收藏夹选」只剩看不到的收藏时改指 `favorites.unavailable.notice`（D-32，复核后补）；BR-TEXT-12 细则「购买按钮」删去点击时才变成无返利的卡，`btn.buy.no_rebate` 只留不经转链的跳转、改进稿画板上目前没有出现、键名保留（D-30、D-35 d），「资金术语键」删去「还没有取键名」里的返利归零确认弹窗（这句从没取过键名，随 D-30 作废），比价各键注明保留不用，新键归普通；BR-TEXT-03 细则比价说明入口 ④ 与「一键比价收藏 + 本机提醒」入口作废（D-33，原文移「取代」），订单侧「比价订单」与「查看说明」不动；BR-TEXT-10 例表「区间 0 / 0 → 暂无返利」注明界面不用、只作兜底（D-34）；BR-TEXT-13 细则「比价」allow_keys 注明比价各键保留不用，补新键禁用词核对（没有命中）。第 3 批起草稿登记、还没发布的 `buy.cancelled.rebate_updated`、`buy.cancelled.both_updated`、`favorites.pick.invalid` 随本次直接删去（上一段同步改）；推荐 A 新写的那一句没有采用，不新增购买相关的键。各条状态不变，没有新增 BR 编号与错误码，30141、30121、30143 的码值与含义不变。

2026-12-09 外部链接没有返利要明说（负责人 2026-12-09 补充逻辑：凑狸采集、更新的商品基本都有返利，但用户在淘宝、京东复制没有返利的商品链接到凑狸打开、转链失败的，要提示没有返利；`docs/changes/20261209-粘贴外部链接转链失败提示没有返利.md`；00 §8 第 ② 类，负责人在对话中明确说明、按 §8 直接回写；不新写用户可见的字，一律复用已有句子）：BR-TEXT-14 表 A 新增 30148「商品不可推广」一行，句子与表 C `no_rebate.notice`「这件商品暂无返利」同一句，动作是不外跳、不给无返利购买、给【搜相似商品】（排法只在 BR-PRICE-08 细则「搜相似商品」第 5 种；自家商品流同 30141 的排法、提示句是这一句，D-36 选 A，负责人 2026-12-17 定）；30132 的动作补「联盟答不可推广不用本码，我方权限或口径不够、口令过期仍用本码」，30141 补「只在单义下架信号时用」，50303 补「联盟答不在推广不用本码」；表 C `pdd.parse_failed` 的用途收窄到链接本身解不出拼多多商品（抽不出 goods_id），`platform_no_rebate` 补粘贴与自动识别时出这一句、不带按钮（代理默认，请负责人过目），`no_rebate.notice`、`btn.search_similar` 补不可推广与 30148 的用法，`clipboard.sheet.title_multi` 的件数口径指向 BR-PRICE-08、AgentChat 页一次粘贴几条时来源行同用这一句（代理默认，请负责人过目，X-31 改为已出默认、待过目）；BR-TEXT-22 `agent.notice.quote_failed`、`agent.notice.price_unavailable` 的用途各补一句（联盟答不可推广用 `no_rebate.notice`）。BR-TEXT-12 细则「资金术语键」单列补 `error.30148`（按 ② 归入）；BR-TEXT-13 细则补新键禁用词核对（没有命中）。各条状态不变，没有新增 BR 编号；新增错误码 30148（13 §13.11），30121、30131、30132、30141、30143 的码值与含义不变。

2026-12-16 第 4 批 App 界面开发放行（`docs/changes/20261216-第4批App界面开发放行.md`）。负责人确定商品卡金额按钮的简式展示。BR-TEXT-12 补场景条件，BR-TEXT-14 表 C 补动作键用法及两个搜索布局切换暂用键。保持共享字典默认文案、金额口径和接口不变。

2026-12-18 AI 助手第 4 批对话页文案补登（00 §8 第 ① 类文案键登记，不改已有规则；负责人 2026-12-16 放行第 4 批 App 界面开发（含必要文案），2026-12-18 在对话里要求把这批补登进规划）：BR-TEXT-14 表 C 新增一行「AI 助手·第 4 批对话页」，登记 `agent.hero_title`、`agent.chip.help`、`agent.chip.balance`、`agent.chip.balance_send` 四个键，前三个的措辞取第 4 批 App 界面设计基线 B4-20261213-01 的 AI 助手画板，发送正文取 BR-AI-01 细则「判定顺序」已有的例句，键名是代理补全的默认；BR-TEXT-12 细则「资金术语键」把后两个按「拿不准的按资金术语键处理」归资金术语，前两个归普通。两个新胶囊点了做什么在 BR-AI-15 细则，页面骨架在 规划/03 §7.5。各条状态不变，没有新增条目与错误码。

2026-12-22 后台字典补行与只取字典（编排 D10-4322，后台体检剩余项 FU-ADMIN-DICT-MISSING-GROUPS、FU-ADMIN-DICT-DUP-TABLES、FU-RISK-RULE-SCENE-CONSISTENCY、FU-TOTP-REPLAY-AS-WRONG；00 §8 第 ① 类：只补后台中文名与实现口径、补漏登的取值行，不新增、不改写任何枚举值，不涉及金额、归属与授权）：BR-TEXT-25 细则规则加一条「后台前端只经字典取枚举中文名」，页面文案文件不再另设同一枚举的中文名表（回退或测试对照都不行）；取值表新增 `pay_anomaly_status`、`pay_query_attempt_result`、`pay_biz_type`、`app_store`、`platform` 五行（`pay_biz_type` 尚无已登记的业务类型、只写补行时机，`app_store` 的商店键待契约线补），补登 `pay_channel`、`beneficiary_role`、`withdraw_reject_reason` 三行（中文名取契约与后台字典现有写法，此前漏登）；`risk_rules.scene` 行改为提现入口统一写 `withdraw`（BR-ID-36 细则「规则的场景编码」）；`risk_state`、`scene` 两行注明后台各页同用本行（找回审核页曾另写五个来源简称，按本表统一；`risk_state` 的 frozen、banned 同日改为「已冻结」「已封禁」，与操作按钮区分，后台用户页原写法即此，字典随之改，编排 D10-4333）。BR-TEXT-14 表 B 增 `20003.totp_used`（BR-ID-34 细则「同码重放」）。各条状态不变，没有新增条目与错误码。

2026-12-22 后台字典补 `settle_batch.kind`（编排 D10-4326，后台体检剩余项，F1-08czd 走查时月结页开发态缺键告警；00 §8 第 ① 类，只补中文名）：BR-TEXT-25 取值表在 `settle_batch.status` 后补一行，叫法取 BR-FUND-04 细则的「首批」「补充批次」。状态不变。

2026-12-22 后台字典再补登 24 行（文档同步，00 §8 第 ① 类：契约与后台字典里已有、BR-TEXT-25 取值表漏登的行，中文名照抄现有写法，只有 `order_hold_reason` 的 UNMAPPED_STATUS 字典里还没有、叫法是代理补全的默认；不改取值与规则）：从 `admin_withdrawal_display_status` 到 `install_channel`，各行末尾标「2026-12-22 补登」。

2026-12-23 第 4 批 H5 补句（编排 D10-4606、D10-4609，00 §8 第 ① 类）：BR-TEXT-19 正文、细则表 ADMIN_ADJUST 行与原因码表 RESTORE 行写明邀请人视角的恢复补发第二行写「邀请好友订单」、不跳转、不显示 hint；BR-TEXT-14 表 C `invite.post_login.optional_hint` 补「取整后不足 1 天时不显示」。状态不变，没有新增条目与文案键。
