# 订单详情 orders/{id}（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

- 核对版本：规划提交 408f6d3（负责人 2026-10-18 后台第 1 批定稿「全部按推荐」，`docs/changes/20261018-后台第1批定稿.md`；含 #136：已归属订单不提供改给他人，04 §6.6 `orders/{id}/reassign` 只接受未归因）；代码主干 16b6f5aa（rebate-platform 远端 main，2026-10-18 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 1 批」
- 路由：后台资源 `orders/{id}`；从哪来：订单查询（列表【详情】或抽屉【打开整页】）、一框搜、用户详情订单页签（找回审核页 2026-12-18 起停用）；去哪：用户详情（UID）、同步记录、对账与差错（恢复流程）；【返回】回到打开它的那一页，从订单查询进来的，筛选、页码、滚动位置原样（负责人 2026-12-16 定，F1-08ci #1207 已合并）
- 需求：01 F-ADM-05；规则只引编号：BR-FUND-01 细则「订单锁定（展示标记）」、BR-ATTR-20（未归因订单指派与锁定；「找回通过」一支 2026-12-18 起停用）、BR-ATTR-31（未归因订单的后台指派，2026-10-21 自 BR-ATTR-20 拆出）、BR-FUND-06（hold）；验收：AC-ADM-05（同号规则）、10 AC-S2-59、AC-S1-157；任务：05 F1-07e
- 可参考的已合并页面：本页已做（F1-07e 旧 #1066、F1-07ed #644、F1-07ee #842，`apps/admin/src/pages/orders/**`）
- 是否资金或归属页面：是（指定归属、暂停结算）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 正常（已归属 · 预估） | AdmOrderDetail.dc.html（96ab05af89a0） | 打开详情 | adminGetOrder · 200 · example |
| 各状态的按钮区 | AdmOrderActionStates.dc.html（ddad5586e8f8） | 设计说明稿：8 种状态一行一种 | — |
| 暂停结算 / 已暂停 / 恢复结算 | AdmOrderSettleHold（ad94dba09e41）/ HoldDone（66119ad2b064）/ Resume（5ae823de783d） | 点【暂停结算】【恢复结算】 | orders/{id}/hold、unhold；实现用详情内的 Popconfirm / 内嵌表单承载同样字段（F-ADM-05「合并进标记」，Codex 第 1 轮 #10），画板只作字段与后果说明 |
| 指定归属（未归因）：抽屉 / 确认（已付款、已收货）/ 成功 | AdmOrderAssignUnattributed（96459f06f7d8）/ …Confirm（a10ae40dbced）/ …ConfirmReceived（6c6cf9f0583d）/ …Done（327626da0bc1） | `user_id` 为空时点【指定归属】 | orders/{id}/reassign（expected_user_id 空、expected_locked）· 20902 时提示已变更 |
| 1280 窄窗 | AdmAdaptOrderDetail1280.dc.html（128088c3038d） | 视口 ≤ 1280 | 本地 |
| 加载中 / 出错 / 不存在 | 不适用（无画板） | 在途 / 5xx / 20001（订单不存在） | 本地：Skeleton、Result |
| 无权限 | AdmOrderActionStates 末行 | 无 order.hold / order.assign | 按钮隐藏；服务端 10403 |

画板上的订单号、商品、金额、分佣快照数字与 UID 均为样例数据；「天猫 / 淘宝」只以文字标识来源，无平台商标图形。

## 2. 组件（03 §9.1 antd）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 标题行 | Title + 订单号（可复制）+ 平台 + 按钮组【同步此单】【暂停结算 / 恢复结算】【原因细分】【指定归属】 | sub_order_id、platform、user_id、rebate_status、locked、hold、unmapped_pending_open、last_hold_by_name、last_hold_note | 【原因细分】只在原因码有子原因时出现（`order.claim`，取值按 BR-TEXT-05），旁边写明 App 端会展示给用户（编排 D10-818、D10-819；F1-07ee #842 已合并）；【指定归属】的显示条件按 BR-ATTR-31，【暂停结算】【恢复结算】的可用条件按 BR-FUND-06；`unmapped_pending_open` 为 true 时【恢复结算】置灰（编排裁定 D10-155）；置灰时 `aria-describedby` 写原因；恢复对话框显示最近一次暂停的操作人与说明（2026-10-22） |
| 权限说明行 | Typography.Text（12px） | — | 固定文案：order.view / order.hold / order.assign（只对未归因） |
| 状态卡 | Descriptions：平台状态、返利状态、用户侧显示、暂停 / 维权、订单锁定、归属锁定 | platform_status、rebate_status、display_status、hold、rights、locked、attribution_locked | 「已锁定」与「归属已锁定」可同时出现，并列显示；后台不认识的状态编码只显示 `order_status.UNKNOWN` 的文案、不显示编码（BR-TEXT-02、BR-TEXT-05，编排 D10-3247），这时不给任何写按钮，【同步此单】也不给（F1-07ee #842 已合并） |
| 基本信息 / 归属信息 / 分佣快照 / 分佣明细 / 状态历史 / 转链记录 | Card + Descriptions + Table + Timeline | 契约字段 | 分佣明细按受益角色列比例、结算状态、没收标记，不显示金额，金额仍在「分佣快照」里看（F1-07ed #644 已合并）；转链记录的场景显示中文名，编码用小号字跟在下面（F1-08czb #1262 已合并）。原始报文（连同它的【展开全部】）仍要做（01 F-ADM-05），04 §11 还没有查看权限点、契约不返回，排在首单之后、白名单内测前（`docs/changes/20261203-后台运营增强排期.md` §2 第 19 项），做之前不画这一区；【查看金额变更记录】还没有对应接口，接口有之前不出现 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 平台状态 / 返利状态 / 暂停原因中文名（双列，BR-TEXT-18） | BR-TEXT-25 `admin_dict.platform_status.*`、`admin_dict.rebate_status.*`、`admin_dict.order_hold_reason.*`（后台字典已补 `RISK`、`CS` 两行，`UNMAPPED_STATUS` 还没有，先显示编码） |
| 错误、无权限提示 | BR-TEXT-14（10403、20902 按 `contracts/error-codes.yaml`） |
| 其余（卡标题、按钮、置灰原因、权限说明行） | 08 无键，用画板文案，登记 admin.order_detail.* |
| 画板没有的两种置灰 / 提示原因（2026-10-22） | 新键 `admin.order_detail.unhold_disabled.unmapped_pending`（未映射状态待处理未关闭，暂不能恢复）、`admin.order_detail.hold_kept_after_void`（订单已作废，暂停标记保留、无需恢复）；文案契约线补 |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminGetOrder | 进入；20902 后重读一次；「结果未知」的提示消掉后重读一次；写成功直接用响应里的详情，不另读（F1-07ee #842 已合并） | 10001、10403、20001（`data.fields=[order_id]`：订单不存在，契约不设 404；2026-10-22 由 40401 改） |
| adminHoldOrder / adminUnholdOrder | 暂停 / 恢复提交 | 20902（`data.resource=order`：不在预估 / 待结算（BR-FUND-01 表外事件）；已暂停再暂停、未暂停时恢复（同状态，不算表外事件）；系统因未映射状态暂停（UNMAPPED_STATUS）而待处理记录未关闭时恢复（编排裁定 D10-155，详情的 `unmapped_pending_open` 为 true 时【恢复结算】置灰）；版本已变。暂停后订单被作废的，暂停标记保留、不提供恢复（编排裁定 D10-157）。2026-10-22 由 20001 改）、20001（说明缺失或超过 200 字；原因码不合法；暂停时推不出原因码而没选、或所选与推导不符，原因码按所持权限推导、推不出由操作人在 RISK / CS 中选，编排裁定 D10-152 ②；恢复时原因码必填，D10-152 ①）、10403 |
| adminReassignOrder | 指定归属提交（不做二次验证） | 20902（order_attribution 已变更）、20001（目标用户不存在、原因不合规；目标封禁、注销中、已注销时 `data.reason` 为 target_banned / target_deleting / target_deleted） |
| adminSetOrderReasonSub | 【原因细分】提交（不做二次验证） | 20902（`data.resource=order`）、20001（`data.fields=[reason_sub]`：不是当前原因码的子原因）、10403 |
| adminCreateOrderSync | 【同步此单】 | 10403、20001；站长授权暂停期间返回 30156 |

## 5. 权限点与开关（04 §11.1 / §11.2）

`order.view`；`order.hold`；`order.claim`（原因细分）；`order.assign`（step-up 档位与适用范围按 04 §11.2 与 BR-ATTR-31；负责人 2026-10-18 #136，第 1 批定稿 ③ 维持）。

## 6. 稿上没画、实现要做的

加载中 / 出错 / 订单不存在（20001）；「UNMAPPED 未关闭置灰」：`unmapped_pending_open` 为 true 时【恢复结算】置灰，原因用 `admin.order_detail.unhold_disabled.unmapped_pending`（编排裁定 D10-155）；「已作废仍暂停」：rebate_status=VOID 且 hold=true 时不显示【恢复结算】，状态卡按作废 / 已锁定显示并用 `admin.order_detail.hold_kept_after_void` 说明（编排裁定 D10-157）；置灰按钮的原因文字在 1280 不换行到按钮下；状态历史只追加；读屏：按钮名带订单号；抽屉、弹窗关闭后焦点回点开它的按钮。

暂停、恢复、原因细分、指定归属四个写操作提交之后（F1-07ee #842 已合并）：

- 成功：直接用返回的订单详情更新页面，不另外再读，也不在前端推算状态。
- 20902：提示这一订单已被他人处理，自动重读一次详情；不自动重发。
- 超时、断网或 5xx 算「结果未知」，不能说成失败：填写的那个表单关不掉、输入锁住，只给【重试】，按原来的内容重发；直到收到明确答复（成功、20902 或明确拒绝）才放开，收到 10003 也不算明确答复（编排 D10-3234）。
- 结果未知时在同一标签页刷新或重新打开本页：页顶提示「这一订单上次的操作结果未知」，四个写按钮都不出现（【同步此单】照常），也不恢复表单。详情读出来、且上次请求不在途时，才给【放弃这次提交】（先确认）；放弃后，或上次请求自己有了明确答复后，重读一次详情，读出来之前写按钮和【同步此单】都不出现（负责人 2026-11-25 同意，编排 D10-3129；D10-3169、D10-3201）。
- 页面里不做【刷新】按钮，核对靠重新打开页面（负责人 2026-11-25 定，编排 D10-3028）。

## 7. 待定与不一致

- 2026-10-22 摘要同步（`docs/changes/20261022-后台风控联盟订单接口形状.md`）：§1、§4、§6 的订单不存在由 40401 改为 20001（契约没有 40401），暂停 / 恢复被拒由 20001 改为 20902（08 BR-FUND-01、BR-FUND-06 细则为准）；adminCreateOrderSync（【同步此单】）由「10403」补为「10403、20001」与站长授权暂停期间的拒绝（已定 30156；couli #176 r1 去掉原写的 50301）；couli #176 r2 起 §4 按编排裁定 D10-152 ①②③、D10-155、D10-157 补写暂停 / 恢复与指定归属的被拒情形；r3 后 §2 补 `unmapped_pending_open` 与最近一次暂停的操作人和说明，§3 登记两个新 admin.order_detail.* 键，§6 补「UNMAPPED 未关闭置灰」「已作废仍暂停」两种状态；画板不变。
- §1 写暂停、恢复用 Popconfirm 或内嵌表单（01 F-ADM-05「合并进标记」），已合并的页面用的是对话框，规则测试也按对话框写（F1-07ee #842）；以哪个为准待编排定，定之前不要照 §1 去改页面。
- 封存稿 removed/AdmOrderReassign*（改派）不实现；「作废后误判只能驳回重提找回」已按 #136 处理，负责人 2026-10-18 第 1 批定稿维持；若要给超管留纠错通道需改 BR-ATTR-31（属负责人决定）。
- 目标用户为封禁、注销中或已注销账号时的拒绝码（带 `data.reason` 区分三种）已定：20001，`data.fields=[user_id]`（见 §4）。
