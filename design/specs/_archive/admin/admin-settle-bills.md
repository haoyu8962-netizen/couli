# 月结账单 settle-bills（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

- 核对版本：规划提交 8c91f67（负责人 2026-10-18 后台第 2 批定稿「全部按推荐」，`docs/changes/20261018-后台第2批定稿.md`）；代码主干 2fdbf110（rebate-platform 远端 main，2026-10-18 核对，当时尚无后台财务契约，其后契约与页面都已合并（正式接口名见 §4）；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 2 批」
- 路由：后台资源 `settle-bills`（菜单「资金 / 月结账单」）、`settle-bills/{month}`（详情）、批次明细是详情页里的抽屉，没有单独地址；从哪来：侧栏、工作台「待确认月结」卡；去哪：差错单列表（[admin-recon.md](admin-recon.md)）、订单详情、紧急开关页（结算总开关）
- 需求：01 F-ADM-08（月结部分）；规则只引编号：BR-FUND-04（③–⑫ 流程、月结账单状态、结算批次迁移表 SB1–SB10、补充批次、上传备用）、BR-FUND-05（入账金额）、BR-FUND-09（结算记录版本）、BR-FUND-01 R5a / BR-CALC-13（受益人补记项）、BR-FUND-20（入账开关）；验收：AC-ADM-08（同号规则）、10 AC-S2-01-TB、AC-S2-03、AC-S2-11、AC-S2-51、AC-S2-57、AC-S2-59、AC-S1-157；任务：05 F1-08d
- 可参考的已合并页面：`apps/admin/src/pages/admins/**`；配置中心页的 Card 写法
- 是否资金或归属页面：是（确认即批量入账）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 列表 | AdmSettleBills.dc.html（bd2dd6fa5def） | 持 `settle.bill` 或 `fund.view` | adminListSettleBills · 200 · example |
| 详情（已出账） | AdmSettleBillDetail.dc.html（c766301d6bf3） | 存在待确认批次 | adminGetSettleBill · 200 |
| 确认结算对话框 | AdmSettleBillConfirm.dc.html（dfebec713b0d） | 点【确认立即执行】【定时执行】 | adminConfirmSettleBatches |
| 详情（结算中 / 部分完成）+ 批次明细 | AdmSettleBillRunning.dc.html（a4d5fb91ef65） | 批次 EXECUTING / PARTIAL（结算总开关关闭时） | adminGetSettleBill + adminListSettleBatchItems |
| 发起补充批次 | AdmSettleSupplementLaunch.dc.html（8731cb75bdee） | 点【发起补充批次】 | createAdminSettleSupplementBatches（一次调用，没有单独的预校验接口） |
| 补充批次已生成 | AdmSettleSupplementCreated.dc.html（7844c37629af） | 生成成功 | 成功 Alert + 刷新详情 |
| 补充批次无可纳入数据 | AdmSettleSupplementEmpty.dc.html（6d39a05b8946） | 没有可纳入的数据 | createAdminSettleSupplementBatches 返回的 `batch_ids` 为空；不生成空批次 |
| 上传结算明细（校验未通过） | AdmSettleStatementUpload.dc.html（331dd97d20d0） | 「上传」来源平台点【上传结算明细】 | 本地逐行校验 + adminValidateSettleStatement |
| 上传结算明细（可导入） | AdmSettleStatementUploadReady.dc.html（b53fdb9a9337） | 全部行通过 | adminImportSettleStatement |
| 结算明细已导入 | AdmSettleStatementUploaded.dc.html（48a198222690） | 导入成功 | 成功 Alert；来源表状态「已上传」 |
| 空 / 加载中 / 出错 | 不适用（无画板；按三态写法） | — | 本地 |
| 无权限 | 不适用 | 无 `settle.bill` 且无 `fund.view` | 菜单隐藏；10403 |

画板上的账单月、子订单数、金额、批次号、差错单数、平台名与「财务小狸」均为样例；平台只以文字标识。

## 2. 组件（03 §9.1 antd）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 下一期卡 | Card：下一期账单月、账单日说明 + Table（平台、结算数据来源、状态、操作【上传结算明细】/【重新上传】） | `settle.bill_day`、`settle.statement_source.<platform>` | 上传只对来源为 upload 的平台显示（`settle.statement_upload`，不需二次验证） |
| 筛选 | Form：账单月起 / 止（YYYY-MM）、Select 账单状态、Checkbox【只看待确认】+【重置】【查询】 | 查询参数；从工作台「待确认月结」卡进来时【只看待确认】已勾上（F1-08dc #33 已合并） | 条件、页码、滚动位置从详情返回或刷新后原样（负责人 2026-12-16 定，F1-08ci #1207 已合并） |
| 列表 | Table：账单月、账单状态、生成时间、子订单数、联盟结算佣金、受益人份额、平台留存、差错单、暂缓、操作【查看】 | 账单聚合字段 | 进详情 |
| 详情标题 | Title + Tag（账单状态，BR-FUND-04 细则「月结账单状态」派生）+ Button【定时执行】【确认立即执行】（`settle.bill`，不做二次验证；有待确认批次才出现，【驳回】在每个待确认批次那一行，F1-08db 旧 #1997）+ 说明 Alert（确认一次覆盖本账单全部待确认批次；驳回后果） | 账单状态、待确认批次数 | 按钮按状态显示；结算总开关关闭时 Alert 说明已停止、可继续 |
| 统计卡 | Statistic × 6：子订单数（口径说明）、已入账 / 待入账、差错单、暂缓、联盟结算佣金、受益人份额、平台留存 | 聚合字段 | 口径文字只读 |
| 一致性校验结果 | Table：平台、范围内子订单、进批次候选、账单金额不一致、应结未结、状态不符、暂缓、说明（入账开关关闭的平台只保留校验） | BR-FUND-04 ④、`credit.enabled.<platform>` | 「状态不符」数链接到差错单列表；「账单金额不一致」是系统重生成快照后仍不一致、已告警给工程的单数，「应结未结」只是计数，两者都不生成差错单、本页不给处理按钮，超宽限期的应结未结标出提示（负责人 2026-11-21 确认，BR-FUND-04 ④） |
| 结算批次 | Table：批次号、平台、类型（首批 / 补充）、子订单数（+ 补记项数）、联盟结算佣金、批次状态、结算方式（定时含时刻）、确认人、确认时间、操作【明细】，再按批次状态出【驳回】【继续执行】【撤销定时】+ Button【发起补充批次】（账单已出完、没有待确认批次时才出现，F1-08db 旧 #1997） | `settle_batch.status`、`settle_mode`、`scheduled_at` | 继续执行 / 撤销定时按 SB3、SB8（不做二次验证） |
| 批次明细 | 详情页里的 Drawer：Select 明细类型、Select 处理结果 +【重置】【查询】；Table：子订单 / 补记项、类型、受益人、联盟结算佣金、入账金额、结果、原因；进度文字 | 批次成员 | 只读；子订单行的入账金额写「不适用」（契约对这类行不给金额，只有受益人补记项行有，F1-08ci #1207 已合并） |
| 确认结算对话框 | Modal：【确认立即执行】与【定时执行】各开各的，没有 Radio；都列出本次覆盖的全部待确认批次，定时那个另填执行时间（校验说明），立即那个写明确认后不能撤销（F1-08db 旧 #1997、F1-08ci #1207 已合并）；不弹二次验证 | `settle_mode`、`scheduled_at` | 定时时刻限制按 BR-FUND-04 ⑥⑦ |
| 发起补充批次对话框 | Modal：适用条件说明、平台 Radio（一次只能选一个，契约如此；入账开关关闭的由服务端拒绝并提示）、预校验结果 Table（来源 × 平台 × 金额、已在批次中的不重复、受益人补记项）、将生成批次数、后果说明 + Button【确认发起】（不弹二次验证）；空结果态列出未纳入原因与去处理的链接 | BR-FUND-04 ⑧⑫ | 预校验为空时禁用生成（画板与原设计；契约没有单独的预校验接口，后台现在是选好平台直接提交，没有可纳入的数据时提示并不生成，2026-12-22 核对） |
| 上传结算明细对话框 | Modal：Select 平台（只列 upload 来源）、Select 账期、【下载模板】、Upload、逐行校验结果 Table（行号、子订单号、结算佣金、结算时间、原因）、【下载未通过的行】、通过 / 未通过计数、【确认导入】 | BR-FUND-04 ③ upload 来源、BR-FUND-09 | 有未通过行整份不导入；重新上传记新结算记录 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 批次状态、结算方式 | BR-TEXT-25 `admin_dict.settle_batch.status.*`、`settle_mode.*` |
| 月结账单状态（出账中 / 已出账 / 待结算 / 结算中 / 已结算） | BR-FUND-04 细则「月结账单状态」派生；中文名取 BR-TEXT-25 `settle_bill.status` |
| 批次明细结果（已入账 / 跳过 / 暂缓 / 未处理）、一致性校验列名 | 明细结果取后台字典 `settle_batch_item.result`（08 BR-TEXT-25 已补行），列名仍无键、用画板文案；差错单类型取 `recon_diff_type.*` |
| 金额、时间 | BR-TEXT-10、BR-TEXT-11、BR-TEXT-21（收益类金额列口径编码） |
| 错误提示 | BR-TEXT-14（10403、20001、20902） |
| 其余（口径说明、适用条件、模板说明） | 08 无键，写在代码仓库 `apps/admin/src/texts/settle-bills.ts`，不进后台字典 |

## 4. 接口（契约已合并；正式名：`listAdminSettleBills` / `getAdminSettleBill`、`confirmAdminSettleBill`、`rejectAdminSettleBatch` / `cancelAdminSettleBatchSchedule` / `resumeAdminSettleBatch`、`createAdminSettleSupplementBatches`（没有单独的预校验接口）、`listAdminSettleBatchItems`；结算明细上传的两个接口还没有）

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminListSettleBills / adminGetSettleBill | 进入、筛选、写操作后刷新 | 10001、10403、20001 |
| adminConfirmSettleBatches | 确认立即 / 定时 | 账单还没出完（20001，`data.reason=bill_not_ready`）、定时时刻不合法（20001）、待确认批次已变化（20902，重新读取后再来） |
| adminRejectSettleBatches / adminCancelSchedule / adminResumeSettleBatch | 驳回（必填原因）/ 撤销定时 / 继续执行 | 状态不允许（SB3、SB4、SB8 守卫） |
| createAdminSettleSupplementBatches | 发起补充批次（一次调用里校验并生成，没有单独的预校验） | 无可纳入数据（`batch_ids` 为空，不报错）；20001（平台入账开关关闭、账单未就绪、还有待确认批次，看 `data.reason`）；10403 |
| adminListSettleBatchItems | 【明细】 | 20001 |
| adminValidateSettleStatement / adminImportSettleStatement | 上传校验 / 导入 | 20001（逐行原因）；账单已开始生成后拒绝 |

## 5. 权限点与开关（04 §11.2 / §10.2）

`settle.bill`（确认、撤销定时、驳回、继续执行、补充批次，单人确认，不做二次验证：BR-ID-34 none，04 §11.2）；`settle.statement_upload`（上传，不需二次验证）；`fund.view`（只读）；`export`。开关：`settle.auto.enabled`（执行中关闭的处理按 BR-FUND-04 ⑦ 与结算批次迁移表，本页只显示并提示去紧急开关页）、`credit.enabled.<platform>`（关闭的平台不生成批次）。

## 6. 稿上没画、实现要做的

没有待确认批次时【确认立即执行】【定时执行】不出现（F1-08db 旧 #1997）；没通过一致性校验的子订单不进批次（BR-FUND-04 ④），不挡其余批次的确认；驳回弹输入原因（必填，按 SB4，不做二次验证）；定时执行到时自动执行，页面轮询或手动刷新；统计卡口径文字折叠为帮助图标 + Tooltip 且可聚焦；批次表子订单数与补记项数分两段读出；上传对话框的逐行结果表可键盘遍历；1280 以下校验结果表横向滚动。

写操作结果未知（F1-08co #1234、F1-08cp #1236、F1-08czd #1268 已合并）：

- 确认、驳回、撤销定时、继续执行遇到断网、超时、读不懂的应答或 5xx 时，不说「失败」，也不自动重发：对话框关掉，页面上常驻一条提示，标题写明是哪项操作「结果未知」，正文写明可能已经生效，同时重新读取账单。
- 账单读回来之前，不显示旧的批次状态，也不给任何写入口。提示里有只读的【重新读取】；管理员关掉它，或之后某次写操作有了明确结果，它才消失。
- 这四个操作没有幂等键，靠批次版本号防重，所以要先看读回来的状态，再决定要不要再做。【发起补充批次】有自己的幂等键：出错时留在对话框里，同一对话框再提交沿用原来的键。
- 写成功后到账单读回来之前，写入口都是加载中、点了不发请求（F1-08cy #1255 已合并）。

## 7. 待定与不一致

- 联盟结算明细上传只做后端接口，前端页面延后到 P1（01 F-ADM-08 §4-9、05 F1-08d）：三张上传画板本期不实现，只作接口形状与 P1 参考；来源表的【上传结算明细】按钮本期不渲染。
- 月结账单状态与批次明细结果的后台中文名已进后台字典与 08 BR-TEXT-25（2026-12-22 补行）；画板名为示意。
- 一致性校验结果的列「状态不符」对应差错单类型沿用 BR-FUND-09（BR-FUND-04 细则表），就是联盟对账不一致（`union_mismatch`，BR-FUND-09 细则「联盟对账差错单的处理」），月结任务已按这个类型登记（B2-04n 旧 #1359 已合并）。
- 画板样例把「确认一次覆盖本账单全部待确认批次」写成固定做法，与 BR-FUND-04「超出拆多批，随账单一次确认」一致；按批次单独确认不提供。
- 补充批次预校验的分类（差错单已处理 / 维权关闭 / hold 解除 / 结算数据后到）为稿面分组，契约没有对应字段，现在的页面不显示这一分组（2026-12-22 核对）；不自定枚举。
- 2026-12-03 摘要同步（`docs/changes/20261203-后台运营增强排期.md` §3，第 ① 类）：二次验证档位改与 BR-ID-34 三档（2026-11-23）、04 §11.2 一致。`settle.bill` 的五个写操作都不做二次验证；画板上的动态码弹窗不实现。
