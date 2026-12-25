# 提现单详情与审核 withdrawals/{id}（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

- 核对版本：规划提交 8c91f67（负责人 2026-10-18 后台第 2 批定稿「全部按推荐」，`docs/changes/20261018-后台第2批定稿.md`）；代码主干 2fdbf110（rebate-platform 远端 main，2026-10-18 核对，当时尚无后台财务契约；契约与页面其后已合并，还缺的两项见 §4；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 2 批」
- 路由：后台资源 `withdrawals/{id}`；从哪来：审核列表【详情】、打款队列【详情】、结果待确认【处置】、用户详情提现页签、余额流水的关联单据、一框搜（接口还没实现，顶栏搜索框现在显示「功能开发中」）；整页打开，从审核列表、打款队列、结果待确认、用户详情进来的，点【返回列表】回到打开它的那一页，审核列表的筛选、页码、滚动位置原样（负责人 2026-12-16 定「详情保持整页、返回原样」，F1-08ci #1207 已合并；打款队列的子页签和页码、结果待确认的页码、用户详情的页签还没还原），其他入口（余额流水、直接打开地址）回到提现审核列表；去哪：用户详情、打款记录（[admin-payouts.md](admin-payouts.md)）、自动到账设置
- 需求：01 F-ADM-07；规则只引编号：BR-WDR-05（阻断）、BR-WDR-08（状态机）、BR-WDR-10（审核与驳回）、BR-WDR-16（手动成功）、BR-WDR-26（审核时限展示）、BR-WDR-29（风险标签）、BR-WDR-30（判定结果 `auto_decision`）、BR-WDR-33（微信零钱「等用户确认」）、BR-TEXT-08（驳回原因用户可见文案）；验收：AC-ADM-07、10 AC-S2-20、AC-S2-23、AC-S2-28、AC-S2-53、AC-S2-81、AC-S1-157；任务：05 F1-08a（详情、审核 / 驳回）、F1-08c（手动成功补录）
- 可参考的已合并页面：`apps/admin/src/pages/admins/**`（Descriptions + 对话框）
- 是否资金或归属页面：是

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 待审核（转人工） | AdmWithdrawDetail.dc.html（0a2d69796a59） | `status=PENDING_REVIEW`、`review_mode=manual` | adminGetWithdrawal · 200 · example |
| 驳回对话框 | AdmWithdrawReject.dc.html（85387268a71f） | 点【驳回】 | adminRejectWithdrawal |
| 自动到账判定（两张对照） | AdmWithdrawAutoDecision.dc.html（1d4ab9106fd4） | 详情「自动到账判定」区展开，或从列表「转人工原因」进入 | `auto_decision`（BR-WDR-30 细则「可追溯」） |
| 已通过待执行 · 银行卡通道未开通 → 手动成功 | AdmWithdrawManualEntry.dc.html（381fde2a6b70） | `status=APPROVED`，收款方式对应通道关闭，点【手动成功】 | adminManualPaidWithdrawal |
| 微信零钱 · 等用户确认收款 | AdmWithdrawDetailWechat.dc.html（160b4da3fe73） | `status=PAYING`，通道子状态为等用户确认（BR-WDR-33 ⑥） | 同 adminGetWithdrawal；【撤销微信转账】adminCancelWechatTransfer |
| 其他状态（打款中 / 成功 / 驳回 / 失败）、提交中、结果 | 不适用（无画板；同一布局，按钮按状态隐藏） | — | — |
| 加载中 / 出错 / 不存在 | 不适用（Descriptions 骨架；Result + 【重试】；未知单号 20001） | — | 本地 |
| 无权限 | 不适用 | 无 `withdraw.review` 且无 `fund.view` | 10403 |

画板上的单号、UID、金额、判定实际值、转账记录、确认截止时间均为样例；手机号、收款账号、卡号、姓名只以脱敏样式出现，微信收款标识不显示。

## 2. 组件（03 §9.1 antd）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 标题行 | Title（单号）+ Tag（展示状态，附加态第二行）+ Button 组：【驳回】【审核通过】（`withdraw.review`）、【执行打款】（`payout.execute`）、【手动成功】（`payout.manual_entry`）；结果未知转人工的单另有【立即查询】【人工处置】（`payout.execute`，做法见 [admin-payouts.md](admin-payouts.md) §2「结果待确认」，F1-08aj #139 已合并）；【撤销微信转账】（`payout.execute`）先不出现（D10-2017） | `status`、`review_mode`、`payout_method`、`channel` | 按状态与权限点显示；【审核通过】【驳回】为 sudo：点确认先直接提交，服务端要求验证时才弹窗，验过后用同一份请求接着发，窗口内不重问（负责人 2026-12-16 定，F1-08ci #1207 已合并）；【执行打款】为 strict，每次验证；其余不验证 |
| 基本信息 | Descriptions：单号（就是 `out_biz_no`，没有另外的外部业务单号）、提现状态、展示状态、申请时间、审核时限（只对 `review_mode=manual` 显示，BR-WDR-26）、审核方式、审核人与时间、批次 | — | — |
| 金额明细 | Descriptions：申请金额、手续费、代扣个税、实付金额 | `amount_fen`、`fee_fen`、`tax_fen`、`net_fen` | BR-TEXT-10 |
| 自动到账判定 | Card：结论 Tag、规则版本与判定时刻、未满足条件 Tag 列表、⑧ 三项实际值；展开为 ①–⑬ 逐条 Table（条件 / 配置、实际值、结果）+【查看自动到账设置】 | `auto_decision.{result, failed_conditions[], warn_values, rule_version, decided_at}` | 只读；总开关关闭时只显示 disabled 一条 |
| 风险标签 | Tag 列表 + 快照时刻说明 + Button【重新计算】 | `risk_flags[]`（BR-WDR-29） | 【重新计算】还没做，排到内测之后（CT-24zzq、B2-11za）；做时只写新快照，不改状态 |
| 用户 | Descriptions：UID（链接用户详情）、手机号（脱敏 + 【查看】`pii.reveal_phone`）、实名姓名（脱敏）、风控状态、提现冻结、可提现余额、冻结中 | 用户摘要 | 【查看】每次记审计 |
| 收款账号（申请时快照） | Descriptions：收款方式、账号（脱敏 + 【查看】`pii.reveal_identity`）、收款人、打款通道 | 快照字段 | — |
| 转账记录 / 处理记录 | Table（时间、类型、结果）/ Timeline | `payout_attempts[]`、审计摘要 | 打款记录完整视图见 [admin-payouts.md](admin-payouts.md) |
| 驳回对话框 | Modal：说明 + Radio.Group（人工可选原因码，每项下方显示用户可见文案）+ TextArea 内部备注 + StepUpModal（sudo，先提交，服务端要求时才弹） | `reject_reason_code`、`reject_note` | 原因必选；USER_REQUEST 用于客服受理撤销，选它时内部备注必填（BR-WDR-10）；从 APPROVED 驳回的限制按 BR-WDR-10 |
| 手动成功对话框 | Modal：单号、收款方式、应付金额，三个 Input（通道流水号、实付时间、实付金额）+ 校验说明 | BR-WDR-16 必填项 | 三项打开时都是空的，页面不预填应付或当前时间，也不给一键填入（裁定 D10-2004、D10-2050，F1-08am #357 已合并）；录入即确认，一人可完成，结果在原对话框显示；微信零钱单不显示本按钮（BR-WDR-33 ⑧） |
| 微信等用户确认 | Alert（截止时间、到期处理说明）+ 通道子状态行 | 通道子状态、确认截止 | 【撤销微信转账】填原因后提交（不做二次验证） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 状态、审核方式、转人工原因、风险标签 | BR-TEXT-25 `admin_dict.withdrawal_status.*`、`withdrawals.review_mode.*`、`withdrawals.auto_decision.failed_conditions[].*`、`withdrawals.risk_flags[].code.*` |
| 驳回原因码后台中文名 | BR-TEXT-25 `withdraw_reject_reason`（已补）；对话框里「用户看到」一栏取 BR-TEXT-08 的用户文案字典 |
| 微信通道子状态中文名 | BR-WDR-33 待实测（CAP-X-15）；契约线补，补齐前显示编码 |
| 金额、时间 | BR-TEXT-10、BR-TEXT-11 |
| 错误提示 | BR-TEXT-14（10403、20001、step-up 失效） |
| 其余（区块标题、快照说明、到期处理说明） | 08 无键，写在代码仓库 `apps/admin/src/texts/withdrawals.ts`；状态、原因等枚举名只从后台字典取，不在页面文案里另写一份，缺键显示编码（BR-TEXT-25 细则，编排 D10-4322） |

## 4. 接口（契约已合并；正式名：详情 `getAdminWithdrawal`、审核通过 `adminBatchApproveWithdrawals`、手动成功 `adminBatchManualPaid`、查看全量 `adminRevealUserField`，驳回同下表；重新计算等 CT-24zzq，撤销微信转账还没有接口）

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminGetWithdrawal | 进入、每次写操作后刷新 | 10001、10403、20001 |
| adminApproveWithdrawal / adminRejectWithdrawal | 审核通过 / 驳回 | 状态已变（CAS 失败）、W2 守卫不通过（只按 BR-WDR-10 / BR-WDR-05，风控冻结或有提现冻结记录的会员可以通过）、存在非失败转账尝试不得驳回（BR-WDR-10）；具体码按 `contracts/error-codes.yaml` |
| adminManualPaidWithdrawal | 手动成功 | 流水号重复、金额不等于实付、存在转账尝试（BR-WDR-16 守卫） |
| adminRecalcRiskFlags | 【重新计算】 | 10403 |
| adminCancelWechatTransfer | 【撤销微信转账】 | 状态不是等用户确认；通道结果待实测（BR-WDR-33） |
| adminRevealUser（`users/{id}/reveal`） | 【查看】全量；接口目前只支持手机号，收款账号、姓名与证件号还没有（CT-02j 旧 #647、F1-07a 旧 #682） | 10403；每次写审计 |

## 5. 权限点与开关（04 §11.2）

`withdraw.review`（通过 / 驳回，sudo）；`payout.execute`（执行打款 strict，撤销微信转账不验证）；`payout.manual_entry`（手动成功，不验证）；`pii.reveal_phone` / `pii.reveal_identity`（查看全量，sudo）；`fund.view`（只读）。一人可完成全部环节（BR-WDR-11）；二次验证按三档（BR-ID-34，2026-11-23；08 §14.7 审计 D 已关闭）。

## 6. 稿上没画、实现要做的

按钮随状态隐藏而不是置灰（终态无写操作）；审核通过对话框列出申请金额、实付金额、收款方式与当前状态（F1-08ci #1207 已合并），会员有生效的提现冻结时，通过与驳回两个对话框都写明条数；提交中禁用并保留对话框；没收到确定回答（断网、服务端出错、同一请求还在处理）按「结果未知」处理：不自动重发，再试沿用原来的幂等键和内容；【审核通过】与【驳回】按接口和内容各记各的键，关掉再打开、内容没改就沿用，改了内容才换新键；【执行打款】【手动成功】此时锁住对话框，只留【重试】【刷新详情核对】，登录过期后重新登录的，页顶提示先到列表核对（F1-08am #357、F1-08at #368、F1-08atb #589、F1-08ci #1207 已合并，裁定 D10-1731、D10-2060、D10-2075）；对话框关闭后焦点回触发按钮（03 §10.5）；判定表 ①–⑬ 用真实表格语义；审核时限超时后不改颜色以外的语义，附带文字；1280 以下 Descriptions 改单列；展示状态、驳回原因、执行受阻等主文字显示中文名，编码用小号灰字跟在后面，没有中文名的只显示编码（负责人 2026-12-16 定主文字只显示中文，编码按 BR-TEXT-18 保留，F1-08ci #1207 已合并）。

## 7. 待定与不一致

- 微信零钱通道的状态值、受理码与撤销结果在 09 CAP-X-15 实测前只作占位（BR-WDR-33 ⑦），画板写「待实测」；不得写成对用户的承诺。
- 画板【手动成功】【录入并确认】标「短信」，2026-11-23 起 `payout.manual_entry` 不做二次验证（同 [admin-withdrawals.md](admin-withdrawals.md) §7 ②）。
- 驳回对话框的「用户看到」文案为示意，实现取 BR-TEXT-08 字典；人工可选的原因码集合以 BR-WDR-10 为准，系统专用码不出现在对话框里。
- 状态名同列表，展示状态取后台字典 `admin_withdrawal_display_status`（见 [admin-withdrawals.md](admin-withdrawals.md) §7 ①）。
- 「审核时限」只对转人工的单显示（BR-WDR-26、BR-WDR-25）；自动到账单不显示，画板两张均为转人工样例，无冲突。
