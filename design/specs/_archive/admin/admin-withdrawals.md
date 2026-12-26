# 提现审核列表与自动到账设置 withdrawals（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

- 核对版本：规划提交 8c91f67（负责人 2026-10-18 后台第 2 批定稿「全部按推荐」，`docs/changes/20261018-后台第2批定稿.md`）；代码主干 2fdbf110（rebate-platform 远端 main，2026-10-18 核对，当时尚无后台财务契约，其后契约与页面都已合并（正式接口名见 §4）；派发前再核对一次，对不上的写进第 7 节）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 2 批」
- 路由：后台资源 `withdrawals`（菜单「资金 / 提现审核」），页面内四个页签：审核列表（本规格）、打款队列与结果待确认（[admin-payouts.md](admin-payouts.md)）、自动到账设置（本规格 §2 末段）；从哪来：侧栏、工作台「待审提现」卡（带状态筛选）、批准核销被拦时的【去处理提现单】（带用户筛选，F1-08fe #336 已合并）、一框搜命中提现单号（接口还没实现，顶栏搜索框现在显示「功能开发中」）；去哪：提现单详情（[admin-withdrawal-detail.md](admin-withdrawal-detail.md)）、用户详情、导出记录、紧急开关页
- 需求：01 F-ADM-07、F-ADM-12（自动到账设置）；规则只引编号：BR-WDR-08（展示状态映射）、BR-WDR-10（审核与驳回、批量审核）、BR-WDR-11（权限与批次归属）、BR-WDR-12（批次执行、【批量自动打款】、一键组批）、BR-WDR-16（【批量手动打款】）、BR-WDR-29（风险标签）、BR-WDR-30（自动到账判定与设置）；验收：AC-ADM-07（同号规则）、10 AC-S2-20、AC-S2-53、AC-S2-102、AC-S2-28、AC-S2-59、AC-S1-157；任务：05 F1-08a（列表、批量审核、一键组批）、F1-08c（批量手动打款）、F1-10（自动到账设置随配置中心）
- 可参考的已合并页面：`apps/admin/src/pages/admins/**`（列表 + 对话框写法）
- 是否资金或归属页面：是（审核、批量打款、线下补录都改变提现单状态）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 列表正常 | AdmWithdrawList.dc.html（2b326dedc37a） | 持 `withdraw.review` 或 `fund.view` 进入 | adminListWithdrawals · 200 · example |
| 筛选已改未应用 | AdmWithdrawListFilterDraft.dc.html（39a5ae2fe593） | 改了筛选控件、未点【查询】 | 本地：表单脏状态 |
| 筛选已应用 | AdmWithdrawListFilterApplied.dc.html（bf239451d85b） | 点【查询】后 | 同上接口，带新参数；已选项清空 |
| 批量通过确认 | AdmWithdrawBatchApprove.dc.html（0449ce4d809d） | 勾选后点【批量通过】 | adminBatchApproveWithdrawals（预览为本地按状态分组） |
| 批量手动打款 | AdmWithdrawManualBatch.dc.html（6ee4e6cf34a6） | 勾选后点【批量手动打款】 | 逐单填写、本地校验（模板下载与导入还没做，D10-1998）；提交 adminBatchManualPaid |
| 自动到账设置 | AdmWithdrawAutoSettings.dc.html（09074dd1194d） | 页签「自动到账设置」 | adminGetAutoPayoutSettings · 200；保存 adminUpdateAutoPayoutSettings |
| 1280 窄窗 | AdmAdaptWithdrawList1280.dc.html（5adb09595914） | 视口 ≤ 1280 | 本地 |
| 720 宽（200% 缩放） | AdmAdaptWithdrawList720.dc.html（ffddb67afc09） | 视口 < 1280 或 200% 字号 | 本地 |
| 空 / 加载中 / 出错 | 不适用（无画板；按 AdmUsersStates 的三态写法） | 无结果 / 在途 / 失败 | 同上置空 / 本地 |
| 无权限 | 不适用 | 无 `withdraw.review` 且无 `fund.view` | 审核列表的位置写无权限说明；10403。侧栏菜单另按 `withdraw.review`、`payout.execute`、`payout.manual_entry` 任一显示：只有 `payout.execute` 的能进，看打款概览与结果待确认；只有 `fund.view` 的看不到菜单，用地址能直接打开（F1-08a 旧 #1851、F1-08ba #180 已合并） |

画板上的提现单号、UID、金额、风险标签、操作人「财务小狸」、自动到账阈值与前置检查状态均为样例数据；手机号、姓名只以脱敏样式出现。

## 2. 组件（03 §9.1 antd；二次验证按 03 §9.2 StepUpModal）

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 标题行 | Typography.Title + Badge「待审 N」+ Button【导出】【导出记录】 | 待审计数（F-ADM-07） | 导出还没做，冻结到内测之后（`docs/changes/20261203-后台运营增强排期.md`，B2-08g）；做时走异步任务（`export`），记录页见 [admin-ledger.md](admin-ledger.md) §2 |
| 页签 | Tabs：审核列表 / 打款队列（Badge）/ 结果待确认（Badge）/ 自动到账设置 | 各页签计数；打款队列、结果待确认的 Badge 还没做（没点进去前不读这两处数据） | 切换时写进地址参数 `tab`（默认「审核列表」不写），供返回和刷新时还原；后三个页签点进去才读数据；打款队列与结果待确认要 `fund.view` 或 `payout.execute`，自动到账设置要 `config.business`，没有权限的不出现（F1-08ba #180、F1-08ap #550、F1-08ci #1207 已合并） |
| 状态页签 | Tabs + Badge：全部 / 待审 / 驳回 / 手动 / 自动 | 按 BR-WDR-08 细则的快捷筛选计数，不按 `review_mode` 分；页签旁有一句话说明「待审」包含哪两类单（F1-08ci #1207 已合并）；页签数字是该页签在全部单据下的总数，不叠加地址参数（如 `?status=`）或筛选栏条件（2026-11-20 编排裁定 D10-2184） | 切换即筛选 |
| 筛选卡 | Form：Select（提现状态 `status`、审核方式 `review_mode`、收款方式 `payout_channel`、风险标签 `risk_flag`；按展示状态筛用状态页签）、Input（提现单号、用户 ID）、申请开始与结束日期、【重置】【查询】；条件改动未应用时 Alert 列出改了哪些、说明结果仍对应旧条件 | 查询参数 | 点【查询】应用并清空已选；受阻原因筛选见 §7 ③ |
| 批量栏 | 已选统计（待执行 / 待审核张数、合计实付）+ Button【批量通过】（`withdraw.review`）【批量手动打款】（`payout.manual_entry`）【批量自动打款】（`payout.execute`） | 已选 items | 三个都弹确认对话框，列出将处理与跳过的单；二次验证按 BR-ID-34 分开：【批量通过】是 sudo，点确认先直接提交，服务端要求验证时才弹窗，验过后用同一份请求接着发，窗口内不重问（负责人 2026-12-16 定，F1-08ci #1207 已合并）；【批量自动打款】是 strict，每次提交验证一次；【批量手动打款】不验证 |
| 列表 | Table：勾选、提现单号、用户 / 收款（用户 ID、脱敏手机号、收款方式；长编号只显示开头几位，悬停看全文）、申请金额、实付金额、展示状态（第二行放「暂停」「执行受阻」原因）、风险标签、原因 / 执行结果（转人工原因、审核人与时间、批次号、驳回原因中文名后跟小号灰色编码；批量自动打款后另写「本次执行结果」，只记这一次的回执，点【查询】【重置】或换状态页签就清掉）、申请时间、操作（只有【详情】，审核在详情里办） | items[]：`status`、`review_mode`、`auto_decision.failed_conditions[]`、`risk_flags[]`、`reject_reason_code`、`batch_id` | 行操作进详情；驳回内部备注悬停显示 |
| 批量通过对话框 | Modal + Table（单号、用户、金额、本次处理：将通过 / 跳过及原因）+ 后果说明 + StepUpModal（sudo，窗口内不弹） | 本地分组 | 只处理 PENDING_REVIEW 单（BR-WDR-10 细则）；通过后不自动打款；表尾写将通过几张、合计实付（受阻的不计），提交后在原对话框逐单显示已通过或跳过原因（F1-08ci #1207 已合并） |
| 批量手动打款对话框 | Modal：逐单填写 Table（单号、收款方式、应付，每行填通道流水号、实付时间、实付金额，最后一列写跳过原因或执行结果）；三项打开时都是空的，页面不预填，也不给填入应付、填入当前时间之类的快捷入口；微信零钱单只标「跳过」，不能填（不做二次验证） | 已选待执行单 | 每行都填对才能点【确认录入】；提交后服务端逐单判定，没通过的单只影响它自己，结果在原对话框逐单显示（BR-WDR-16 细则）；【下载流水号模板】与导入还没做，留作后续（F1-08al #288 已合并，裁定 D10-1998、D10-2004、D10-2012） |
| 自动到账设置 | Card「开启前置检查」（只列条目，不显示是否满足，D10-2017；BR-WDR-30 细则「开启前置检查」）+ Form 分组 ①–⑧「对应花卷云」、⑨⑫「本系统附加」、⑩⑪⑬「固定条件只读」+ 规则版本 + 【保存】（`config.business`；只有改自动到账上限要 strict 二次验证；【恢复默认值】先不做，D10-2017） | `withdraw.auto_payout.*`、`rule_version` | ① 总开关只读显示状态 + Button【去紧急开关页】（负责人 2026-10-18 第 2 批定稿 ①：总开关只在紧急开关页改，需 `switch.all`）；保存校验与版本递增按 BR-WDR-30；改了没保存就点侧栏菜单、关闭或刷新页面，先问一次是否放弃（F1-08cv #1248 已合并）；读到的设置里缺某一项时，该项禁用并写明没读到（F1-08cy #1255 已合并）；保存没收到确定回答时锁住表单，不自动重发，只给【原样重试】【刷新核对】，核对后仍没变化才给【放弃这次提交】（D10-2493，F1-08ap #550 已合并） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 提现状态、审核方式、转人工原因、风险标签中文名 | BR-TEXT-25 `admin_dict.withdrawal_status.*`、`withdrawals.review_mode.*`、`withdrawals.auto_decision.failed_conditions[].*`、`withdrawals.risk_flags[].code.*`（已有行直接用） |
| 展示状态（待审核 / 暂停 / 执行受阻等派生态） | BR-WDR-08 细则映射；中文名取后台字典 `admin_withdrawal_display_status.*`（契约已补）；「暂停」「退回待执行」的原因名取 `withdrawal_blocked_reason`、`withdrawal_hold_reason`（F1-08ci #1207 已合并） |
| 驳回原因码中文名 | BR-TEXT-25 `withdraw_reject_reason`（已补）；用户可见文案另按 BR-TEXT-08 |
| 金额 | BR-TEXT-10（后台格式） |
| 错误、无权限提示 | BR-TEXT-14（10403、20001 按 `contracts/error-codes.yaml`） |
| 其余（筛选说明、批量栏说明、设置页各项说明） | 08 无键，写在代码仓库 `apps/admin/src/texts/withdrawals.ts`；状态、原因等枚举名只从后台字典取，不在页面文案里另写一份，缺键显示编码（BR-TEXT-25 细则，编排 D10-4322） |

## 4. 接口（契约已合并；正式名：列表 `listAdminWithdrawals`，自动到账设置 `adminListConfigItems` / `adminBatchUpdateConfigItems`，其余同下表）

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminListWithdrawals | 进入、筛选、切页签、切页、重试 | 10001、10403、20001 |
| adminBatchApproveWithdrawals | 批量通过确认 | 10403、step-up 失效（BR-ID-34）；逐单结果在响应里（不通过的条件只按 BR-WDR-10 与 BR-WDR-05 的 W2 守卫；风控冻结或有提现冻结记录的会员可以通过） |
| adminBatchManualPaid | 批量手动打款确认 | 10403；流水号重复、金额不等于应付等逐单返回（BR-WDR-16） |
| adminCreatePayoutBatch | 批量自动打款确认（对勾选 APPROVED 单建 kind=manual 批次并 EXECUTE，BR-WDR-12） | 整批拒绝的原因（开关、队列暂停；本批只有一个通道时还有水位）与逐单结果在响应里；混通道的批次，水位只拦没过的那个通道的单，其他通道照常执行（BR-WDR-18 细则，裁定 D10-285、D10-288、D10-290） |
| adminGetAutoPayoutSettings / adminUpdateAutoPayoutSettings | 进入设置页 / 保存 | 20001（保存校验，BR-WDR-30）、10403 |
| adminCreateExport | 【导出】 | 10403 |

## 5. 权限点与开关（04 §11.1 / §11.2 / §10.2）

`withdraw.review`（审核、驳回、批量通过，sudo）；`payout.execute`（批量自动打款，strict）；`payout.manual_entry`（批量手动打款，不验证）；`config.business`（保存自动到账设置，改上限为 strict）；`switch.all`（改 `withdraw.auto_payout.enabled`，strict，只在紧急开关页，本页只放入口）；`fund.view`（只读进入）；`export`。开关：批量自动打款的整批前置只有 `payout.enabled`、`payout.queue_paused`（BR-WDR-12 ①），`payout.channel_enabled.<channel>` 逐单判断（②）；`withdraw.auto_payout.enabled` 只影响判定（BR-WDR-30），不参与 EXECUTE；本页只显示结果。服务端校验为准，前端按权限点隐藏按钮。

## 6. 稿上没画、实现要做的

状态名一律取 BR-TEXT-25（见 §7 ①）；列表顶部按本账号的权限只写一行说明，全文收在【展开说明】里，只能查看的账号只有一句（F1-08ci #1207 已合并）；批量操作提交中禁用三个按钮，完成后清空已选并刷新计数；没收到确定回答（断网、服务端出错、同一请求还在处理）按「结果未知」处理：不自动重发，再试沿用原来的幂等键和内容；【批量手动打款】【批量自动打款】此时锁住对话框，只留【重试】【去列表核对】，登录过期后重新登录的，页顶提示「有一笔提交结果未知，请先到列表核对」（F1-08al #288、F1-08as #315、F1-08at #368、F1-08an #443、F1-08atb #589 已合并，裁定 D10-1731、D10-2060、D10-2075、D10-2508）；筛选修改后未应用的提示在点【查询】或【重置】时消失；表格列宽固定、容器内横向滚动，勾选与单号固定左侧、操作列固定右侧（1280 稿）；低于 1280 侧栏收成抽屉，每行加【展开】竖排次级信息（720 稿）；读屏：行操作名「查看 W… 详情」（每行只有【详情】一个按钮，审核在详情里办），批量栏统计用 `aria-live`；金额千分位两位小数；设置页只读项用 `aria-readonly`。从详情返回、浏览器后退或刷新时，页签、已应用的筛选、页码和滚动位置原样还原，勾选不还原；这些条件记在地址里（像手机号、邮箱的值不写进地址），新打开的地址只认 `status` 与 `user_id`；再点一次侧栏当前菜单回到初始状态（负责人 2026-12-16 定「返回原样」，F1-08ci #1207 已合并）。

## 7. 待定与不一致

- ① 画板列表的状态名（等待审核 / 自动成功 · 系统自动 / 手动成功 / 审核驳回）就是 BR-WDR-08 细则映射表里的展示状态名，后台字典 `admin_withdrawal_display_status` 已按此登记（见 §3），列表与详情按它显示；BR-TEXT-25 `withdrawal_status`（待审核 / 接口打款成功 / 线下打款成功 / 已驳回）只用在直接显示原始状态的地方。原写「画板为旧名，实现按 `withdrawal_status`」已不适用。
- ② 【批量手动打款】与【录入并确认】按钮的档位在部分画板仍标「短信」（AdmWithdrawBatchApprove、AdmWithdrawManualBatch、AdmAdaptWithdrawList720）：2026-11-23 起 `payout.manual_entry` 不做二次验证（04 §11.2），两种标注都不适用。
- ③ F-ADM-07 2026-10-18 新增的「按受阻原因筛选 → 一键组批」本轮未画（review-log 第 1 轮 #25）。【一键组批】已合并（F1-08an #443）：放在状态页签右侧，不用先勾选，点一下只勾中本页能执行的待执行单、不发请求，再点【批量自动打款】走同一个确认对话框。受阻原因里，筛选卡现在只有风险标签一项，转人工原因与通道暂停还没做，做时按 F-ADM-07 放筛选卡；补画板时按本规格 §2 核对。
- ④ 自动到账设置页的金额、次数、前置检查「未满足」状态为 BR-WDR-30 默认值与 09 现状的示意；配置项合法范围按 08 §14.7 第 3 行由契约线登记。总开关能否开启仍须 BR-WDR-30 细则「开启前置检查」全部通过并经负责人确认，本页不提供开关；紧急开关页也只能关、不能开，后台没有开启入口（契约 `adminUpdateKillSwitch`，提交开启返回 20001，CT-02i 旧 #600）。
- ⑥ 批量通过对话框画板写「余额为负、冻结 / 封禁、收款账号命中黑名单的单不会通过」，与 BR-WDR-10（风控冻结或有 withdraw_holds 时也可以审核通过；不得通过的只有 W2 守卫所列）不完全一致：实现与响应文案按 BR-WDR-10 / BR-WDR-05，画板待改。
- ⑤ 列表「展示状态」的派生逻辑与字段名（BR-WDR-08 细则映射、`execute_blocked`）契约已定为服务端下发的 `display_status`（CT-24y，2026-10-30），前端直接用，不再本地派生。
