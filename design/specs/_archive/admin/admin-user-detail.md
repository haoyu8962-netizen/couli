# 用户详情 users/{id}（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

> 2026-12-18 起不做订单找回（[变更记录](../../../../docs/changes/20261218-不做订单找回改为订单帮助.md)）：「找回」页签停用，随代码清理下线。

- 核对版本：规划提交 408f6d3（负责人 2026-10-18 后台第 1 批定稿「全部按推荐」，`docs/changes/20261018-后台第1批定稿.md`）；代码主干 16b6f5aa（rebate-platform 远端 main，2026-10-18 核对，后端详情、reveal 已 done；其后（2026-12-22 核）联盟授权、封禁冻结的前后端已合并；编辑会员信息、实名更正、副本导出的后端已实现、页面未接；调等级、改上级、直推名单页面已做、接口仍 planned；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 1 批」
- 路由：整页详情，地址 `users?user_id=<UID>`（只放 UID，不放手机号；刷新后还在这个用户），【返回用户查询】回到打开它的列表，筛选、页码、滚动位置原样（负责人 2026-12-16 定，F1-08ci #1207 已合并）；六个页签 `?tab=overview|funds|orders|claims|withdrawals|risk`；从哪来：用户查询、一框搜、工作台卡、订单 / 提现详情里的 UID；去哪：调账与核销（调整余额）、余额流水、订单详情、找回审核、提现单详情、风控命中
- 需求：01 F-ADM-04（含 2026-10-18 回写的直推名单、调等级、改上级）；规则只引编号：BR-ID-20 细则（联盟授权）、BR-INV-10、BR-ID-27 / 28、BR-FUND-24 细则「后台入口」；验收：AC-ADM-04（同号规则）、10 AC-S2-59、AC-S2-56（调账）、AC-S1-51-TB（重置授权）、AC-S1-157；任务：05 F1-07c/d、F1-07g
- 可参考的已合并页面：`apps/admin/src/pages/users/**`（若已有详情骨架）；StepUpModal
- 是否资金或归属页面：是（调整余额走调账单；改上级影响归属；联盟授权重置 / 停用）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 概览 | AdmUserDetail.dc.html（9edaafbf53de） | 打开详情 | adminGetUser · 200 · example |
| 余额与流水 / 订单 / 找回 / 提现 页签 | AdmUserDetailFunds（a72b6fac4adf）/ Orders（d5e89652cdc3）/ Claims（fde6951e2079）/ Withdrawals（f70467f25563，空态）/ WithdrawalsList（5a6004982698，有数据） | 切页签 | adminListLedgerEntries / adminListOrders / adminListClaims / listAdminWithdrawals（带 user_id）· 200 |
| 页签加载中 / 出错 | AdmUserDetailTabStates.dc.html（6b5efc1bc7b5） | 请求在途 / 失败 | 本地 |
| 风控命中 | AdmUserDetailRisk.dc.html（aceaa8f09efc） | 切页签 | 契约还没有按用户查风控命中的接口；画板上的规则编号（R-REG-01、R-ORD-01 / 03、R-WDR-02、R-CLM-01）、处置与阈值均为样例，不是 08 BR-RISK 的取值 |
| 无操作权限 | AdmUserDetailNoPerm.dc.html（a98e98ea4642） | 只有 user.lookup / order.view | 按权限点隐藏六类按钮 |
| 注销处理中 / 已注销 | AdmUserDetailDeleting（40c95a087965）/ Deleted（44ff3d591c2a） | `deletion_status ∈ processing / done` | adminGetUser（状态字段） |
| 调等级 | AdmUserLevelChange.dc.html（25f3d9e85add） | 点【调等级】 | adminChangeUserLevel（不做二次验证） |
| 改上级（不可改 / 可改） | AdmUserInviterChange（a08a8e0fc0af）/ ChangeOk（d11959658e0f） | 点【改上级】；30409 时只显示原因 | adminChangeInviter（30409 / 30401 / 30403） |
| 直推名单 | AdmUserInvitees.dc.html（2b26c632123f） | 点【查看直推名单】 | adminListInvitees · 分页 |
| 调整余额 | AdmUserBalanceAdjust.dc.html（5934367b5692） | 点【调整余额】 | 同调账单 adminCreateAdjustment（strict） |
| 联盟授权重置 / 停用 | AdmUserUnionReset（b9024d6d5d84）/ AdmUserUnionDisable（df9a420a2c13） | 淘宝行【重置授权】；各行【停用返利】 | union-bindings reset / disable / enable |
| 冻结 / 解冻 | AdmUserFreeze（b6d90526c83d）/ AdmUserUnfreeze（ac95f7172e1f） | 标题行【冻结】【解冻】；【封禁】【解封】没有另画，照同款对话框、去掉期限（F1-07jd 旧 #2141 已合并） | adminUpdateUserRiskState（`risk.freeze`、`risk.ban`） |
| 客服代办入口（实名更正 / 编辑会员信息 / 个人信息副本） | AdmUserRealnameForm（8da59c8a8be0）/ AdmUserEdit（94d6b7574499）/ AdmUserDataExportList（f4a4f0e0b6fd）；旧稿 AdmUserRealnameFix（2ff7a14f7aea）、AdmUserDataExport（3daf610040fc）留作历史，被取代 | 点对应卡 | 对话框规格见 [admin-user-assist.md](admin-user-assist.md)（2026-11-01 定稿；入口改指与旧稿取代见其 §7 第 1–3 项），本页只登记入口 |

画板上的 UID、昵称、脱敏手机号 / 身份证、收款账号、余额、上级与直推数均为样例数据，不对应真实用户；平台名只以文字出现，无平台商标图形。

## 2. 组件（03 §9.1 antd）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 标题行 | Title + UID + Tag（risk_state）+ 按钮组（正常出【冻结】【封禁】，已冻结出【解冻】【封禁】，已封禁只出【解封】；【加入黑名单】仍要做，契约还没有黑名单接口（`docs/changes/20261203-后台运营增强排期.md` §2 第 18 项），补之前不出现）+【返回用户查询】 | user_id、risk_state、frozen_until | 按权限点显示；申诉中的用户，冻结、解冻、封禁、解封都不出现（BR-ID-36）；注销中 / 已注销不显示按钮。成功、状态已变（20902）或状态不允许（44004）时重新读一次详情；其他失败留住已填内容、不自动重发（F1-07jd 旧 #2141 已合并） |
| 页签 | Tabs（六个） | — | 按权限出现，点开才读，切换只换下方内容。已做概览、订单、提现（F1-07jb 旧 #2094 已合并）；余额与流水、风控命中还没做；「找回」2026-12-18 起停用 |
| 基本信息 | Descriptions（4 列）+ 【查看】（pii.reveal_*）+ 等级旁【调等级】 | 昵称、phone_masked、实名、身份证脱敏、收款账号、邀请码、level、状态、注册方式 / 渠道 / 时间 | 【查看】为 sudo（窗口内不重问），每次查看写审计 |
| 联盟授权 | Table：平台 / 状态 / 授权时间 / 解除时间 / 冷却到期 / 操作（联盟侧的绑定标识契约有意不返回，不设这一列；F1-07i 旧 #797、F1-07jc 旧 #2118） | union_bindings[]（三家平台各一行） | 每行可做的操作按 BR-ID-20 细则（哪家有【重置授权】、何时不显示），按钮由响应字段决定，不在前端写死 |
| 上级与直推 | Card + Descriptions +【改上级】【查看直推名单】 | inviter_user_id（绑定方式、绑定时间、直推人数，adminGetUser 契约还没有，先不显示） | 改上级对话框；直推名单抽屉。接口做好前，这两个按钮和【调等级】置灰并标「功能开发中」（编排 D10-284；F1-07g 旧 #1089、F1-06zu 旧 #1445） |
| 余额 | Card + Statistic +【调整余额】【查看流水】 | available_fen、frozen_fen、negative_since、withdraw_block | 调整余额打开调账抽屉（UID 固定） |
| 风控与名单 | Card | risk_state、hits_30d、blacklist、appeal | 【查看命中记录】切到风控页签 |
| 客服代办 | 三张卡（实名更正 / 编辑会员信息 / 个人信息副本） | — | 各自对话框 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 风控状态、申诉状态、提现状态、找回状态、流水类型中文名 | BR-TEXT-25 `admin_dict.risk_state.*`、`admin_dict.appeal_status.*`、`admin_dict.withdrawal_status.*`、`admin_dict.claim_status.*`、`admin_dict.ledger_type.*` |
| 错误、step-up、无权限提示 | BR-TEXT-14（10003、10403.admin_permission_denied、30409 等按 `contracts/error-codes.yaml`） |
| 其余（卡标题、按钮、对话框说明） | 08 无键，用画板文案，登记 admin.user_detail.* |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminGetUser | 进入、操作后刷新 | 10001、10403、20001 |
| adminGetUserFundSummary | 余额卡（可用、冻结、负余额起始日、已提现、提现拦截）；后端已合并（旧 #2934），用户详情这张卡还没接 | 10001、10403、20001 |
| adminRevealUserField | 【查看】：先填查看原因（必填，写审计）再提交；契约现在只有完整手机号一项（身份证号、收款账号还没有），完整号码只在本页显示，离开就没了 | 10003（sudo，窗口内不重问）、10403、20001（原因不合规，或该用户没有绑定手机号） |
| adminListLedgerEntries / adminListOrders / adminListClaims / listAdminWithdrawals（风控命中还没有接口） | 切页签、切页 | 10403（缺对应权限；只持 user.lookup 时内部字段置空而非 10403，见 §5） |
| adminListInvitees | 直推名单 | 10403 |
| adminChangeUserLevel | 调等级提交 | 20001（不做二次验证，不再有 10003） |
| adminChangeInviter | 改上级提交 | 30409、30401、30403（不做二次验证，不再有 10003） |
| adminCreateAdjustment | 调整余额提交 | 10003（strict，用本人已开启的任一第二因子）、20001、30416 |
| union-bindings reset / disable / enable | 联盟授权操作（原因必填，带该行 `row_version`） | 10003（只有重置授权，sudo；停用、恢复 2026-11-23 起不做二次验证，BR-ID-20、BR-ID-34）、10403、20001（非淘宝调 reset，`data.fields=[platform]`；原因不合规）、20902（`data.resource=union_binding`）、30154（当前状态不能做）；后两种提示后重新读详情（F1-07jc 旧 #2118 已合并） |
| adminUpdateUserRiskState | 冻结 / 解冻 / 封禁 / 解封（原因必填，带 `risk.row_version`；冻结、封禁另选原因类别） | 10003（只有解冻，sudo；冻结、封禁、解封不做二次验证，BR-ID-34）、10403、20001、20902（`data.resource=user_risk_state`）、44004（当前状态不允许）；后两种提示后重新读详情（F1-07jd 旧 #2141 已合并） |

## 5. 权限点与开关（04 §11.1 / §11.2）

`user.lookup` / `user.list`（看）；`pii.reveal_phone`、`pii.reveal_identity`（查看，sudo）；余额、流水、提现页签：`user.lookup` 只读，内部字段置空（驳回备注、风险标签与阈值、自动审核条件、冻结来源、调账备注等手写文字，D10-1042 / D10-1048 / D10-1049，与 04 §11.1 一致），`withdraw.review` / `fund.view` 看全量；`user.level`、`user.inviter`（不做二次验证）；`fund.adjust`（strict）；`union.binding_reset`（只淘宝）、`union.binding_disable`；`risk.freeze`、`risk.ban`、`risk.blocklist`；`user.realname_fix`、`user.phone_change`、`user.data_export`。二次验证用本人已开启的任一第二因子，不再有「短信档」，也不因未登记验证手机号置灰按钮（BR-ID-34 细则「第二因子」，2026-11-23）。

## 6. 稿上没画、实现要做的

页签内列表的空态按 AdmUserDetailTabStates 的写法；调账抽屉与「调账与核销」页共用组件，只多「UID 固定」与返回页签；改上级在 30409 时按钮仍可点、对话框只给说明；对话框关闭后焦点回触发按钮；读屏：联盟表 `aria-label=联盟授权`，行操作名带平台。

## 7. 待定与不一致

- 调账抽屉原稿余额与概览余额为不同时点的样例，实现以接口为准。
- 直推名单字段按 04 §6.6 `users/{id}/invitees`（不含会员口径字段，BR-INV-23 本期不展示）。
- 注销中 / 已注销保留哪些字段按 BR-ID-28，稿只示意。
- 调等级的升降级条件在 08 BR-INV，稿不显示；接口与错误码契约已定（CT-24e，2026-10-21），服务端仍 planned。
- 京东 / 拼多多停用 / 恢复返利的完成态未另画，复用 AdmUserUnionDisable 确认稿，平台分支文案由实现按 BR-ID-20 取（Codex 第 1 轮 #27）。
- 2026-12-03 摘要同步（`docs/changes/20261203-后台运营增强排期.md` §3，第 ① 类）：二次验证档位改与 BR-ID-34 三档（2026-11-23）、04 §11.2 一致。调等级、改上级不做二次验证；查看完整手机号与证件号是 sudo，调整余额是 strict；§1 画板表里的动态码字样是画板记录。
