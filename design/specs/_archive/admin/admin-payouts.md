# 打款队列、打款记录与结果待确认 payout-batches（管理后台）

> **已归档（2026-12-25）**：负责人要求移除后台旧设计稿、按标准重新设计。本页的画板、布局、文案排法作废，界面以 [后台界面标准](../../../ui-rules/admin.md) 为准；接口、权限点、状态与返回码的对照仍可查，与 08、04 不一致时以 08、04 为准。

- 核对版本：规划提交 8c91f67（负责人 2026-10-18 后台第 2 批定稿「全部按推荐」，`docs/changes/20261018-后台第2批定稿.md`）；代码主干 2fdbf110（rebate-platform 远端 main，2026-10-18 核对，当时尚无后台财务契约；其后契约与打款页签已合并（F1-08ba 起，2026-11-16），正式接口名见 §4；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../../../README.md) 第 15 项「管理后台第 2 批」
- 路由：后台资源 `withdrawals` 的页签「打款队列」「结果待确认」（契约子编号 `payout-batches`、`withdrawals/{id}/attempts`，CT-24）；从哪来：提现审核页签、工作台「打款队列」状态卡、资金看板「待打款」卡；去哪：提现单详情、平台资金台账（[admin-fund-dashboard.md](admin-fund-dashboard.md)）、紧急开关页
- 需求：01 F-ADM-07、F-ADM-26（状态卡）；规则只引编号：BR-WDR-11（执行权限）、BR-WDR-12（批次执行三步）、BR-WDR-13（先记后发、打款前复核）、BR-WDR-14（只查不重提、查询节奏）、BR-WDR-15（未知结果人工处置 W10）、BR-WDR-17（开关、队列暂停、付款方异常）、BR-WDR-18（水位与限额）、BR-WDR-23（通道对账）、BR-WDR-24（告警）、BR-WDR-28（结果判定清单）、BR-WDR-32 / BR-WDR-33（银行卡、微信通道与按通道暂停）、BR-FUND-20（W 录入入台账）；验收：AC-ADM-07、10 AC-S2-24、AC-S2-25、AC-S2-102、AC-S2-103、AC-S2-109、AC-S2-50、AC-S1-157；任务：05 F1-08b
- 可参考的已合并页面：`apps/admin/src/pages/admins/**`；配置中心页的 Card 写法
- 是否资金或归属页面：是（执行打款、处置、核销）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 队列运行中 | AdmPayoutQueue.dc.html（0c8a8ab97afc） | `payout.enabled=on`、`payout.queue_paused=false` | adminGetPayoutOverview + adminListPayoutQueue · 200 · example |
| 队列已暂停（付款方余额不足） | AdmPayoutQueuePaused.dc.html（8c4da5bb0631） | `payout.queue_paused=true`（系统置位，BR-WDR-17） | 同上；批次成员带 `hold_reason` |
| 执行确认 | AdmPayoutExecuteConfirm.dc.html（9e3ad851bf6d） | 勾选待执行单后点【执行所选】 | 本地预览 + adminCreatePayoutBatch 返回逐单结果 |
| 已执行 | AdmPayoutExecuteDone.dc.html（7addd07a104b） | 执行成功 | 原对话框改成「执行结果」：新批次号 + 逐单结果，同时刷新队列与概览（F1-08bb #189 已合并） |
| 结果待确认（W10 处置） | AdmPayoutUnknown.dc.html（f95069270f35） | 页签「结果待确认」；`needs_manual=true` 的 PAYING 单 | adminListUnknownPayouts；处置 adminResolveUnknownPayout |
| 打款记录（单笔尝试明细） | AdmPayoutAttempts.dc.html（1101217e2cf9） | 行操作【打款记录】 | adminListPayoutAttempts |
| 录入企业支付宝余额 | AdmPayoutBalanceEntry.dc.html（f5fa1c5e41d1） | 点【录入企业支付宝余额】 | adminCreatePayoutWatermark（联盟回款已拆为 adminCreateUnionReceipt，编排 D10-538；同一写法用于微信运营账户余额） |
| 录入校验未通过 | AdmPayoutBalanceEntryInvalid.dc.html（4fff3f2dad4f） | 必填为空、取数时间超时效或倒退 | 本地校验 + 20001 |
| 空 / 加载中 / 出错 | 不适用（无画板；按三态写法） | — | 本地 |
| 无权限 | 不适用 | 无 `payout.execute` 且无 `fund.view` | 页签隐藏；10403；两个页签都看得到时，队列表要 `withdraw.review` 或 `fund.view`，「结果待确认」要 `payout.execute`，缺的那块写无权限说明 |

画板上的 W、P、限额、比例、时效、响应码、状态值、批次号、单号均为样例或占位（支付宝实测前不作为事实，BR-WDR-22、BR-WDR-28）；姓名、账号只以脱敏样式出现。

## 2. 组件（03 §9.1 antd）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 标题行 | Title + Badge + Button【录入企业支付宝余额】（`fund.cash_entry`）【暂停队列】/【解除暂停】（`switch.payout` 或 `switch.all`） | `payout.queue_paused` | 解除暂停不做二次验证；解除后执行仍过水位检查；没收到确定回答的不自动重发，再试前先重读开关，已经是要改成的值就提示「上次提交已生效」、不再发（F1-08bd #220、F1-08be #242 已合并） |
| 状态卡 | Row × 4 Card + Statistic：企业支付宝可用余额 W（录入人、时间、时效）、垫资水位 P（告警线 / 拒绝线）、今日已发出 / 单日限额、队列状态 | BR-WDR-18 的 W、P、限额；`payout.enabled`、`payout.queue_paused` | 数值只读；阈值取配置，不在前端写死 |
| 通道卡 | Card × 3（企业支付宝 / 银行卡 / 微信零钱）：开通与暂停状态、触发单、【解除通道暂停】（不做二次验证）、微信运营账户余额【录入运营账户余额】 | `payout.channel_enabled.<channel>`、`payout.channel_paused.<channel>` | 通道暂停与队列暂停分开解除（BR-WDR-33 ①） |
| 已暂停说明 | Alert：暂停时刻、触发批次与单、已发出 / 未发出的分段说明、用户侧不提示余额不足 | 系统置位记录 | 决定 ③：不加用户通知（BR-WDR-26 维持） |
| 队列 | Tabs（全部 / 打款中 / 待执行）+ 批量栏【执行所选】（`payout.execute`）+ Table：单号（提现单号就是商户转账单号 `out_biz_no`，不另列一列）/ 用户、实付金额、状态、来源（人工审核 / 自动 / 执行受阻 / 退回 + 批次号）、最近一次尝试、下次查询（最近一次尝试与下次查询这两列队列里先不显示：列表接口不给，归到批次成员明细，裁定 D10-2017，CT-24zzo #325、B2-07g #372 已合并）、操作【打款记录】【详情】 | `payout_batches`、`withdrawals.{batch_id, executor_id, execute_seq}`、`payout_attempts` | 打款中的单不可勾选、不可重新执行（BR-WDR-14） |
| 执行确认对话框 | Modal：将执行清单 Table + 「执行前检查」清单（开关与队列、W 时效、可用额度、限额）+ 后果说明 + StepUpModal | 本地预览；服务端再查一次（BR-WDR-12 ①–③） | 开关或队列不过，或本批只有一个通道而水位不过：整批不执行；单张不过只留下那一张；混通道的批次只留下水位没过的那个通道的单，其他通道照常执行（BR-WDR-18 细则，裁定 D10-285、D10-288、D10-290）。本地检查只作提示，没满足也能提交，以服务端结果为准；整批被拒时原因写在原对话框里，勾选保留（F1-08bb #189 已合并） |
| 已暂停批次表 | Table：序号、单号 / out_biz_no、实付、状态、停住原因 `hold_reason`、最近尝试、下次查询、操作；折叠相同原因的区段 | 批次成员明细 | 已发出转账的单（含付款方侧失败）不能重新执行，只能走 W9 / W10 / W11 的处置路径，行操作【查询通道结果】【手动成功】【驳回】按 BR-WDR-08、BR-WDR-15、BR-WDR-17 的条件显示；【重新执行】只对未发出转账的单（`hold_reason=queue_paused`，无 kind=transfer 尝试记录），且须解除暂停并重新通过 BR-WDR-12 ①–③ |
| 结果待确认 | Table（提现单号、用户 / 收款方式、实付金额、首次转账时间、最近一次查询、判为失败尚缺、操作【处置】）；【处置】打开提现单详情整页，在详情标题行点【立即查询】或【人工处置】；人工处置对话框：单据摘要、Radio 已到账 / 转账失败、TextArea 粘贴支付宝侧文字凭证（不传文件），选已到账还要填通道流水号与实付时间；不做二次验证 | `needs_manual`、`fail_blockers`、文字凭证 | 立即查询只提交查询、不改状态，结果稍后记入转账记录；能不能判失败由服务端核验，条件不够就拒绝并写明原因；判失败后的冻结与后续核对按 BR-WDR-15 细则（F1-08aj #139、F1-08ba #180 已合并，裁定 D10-595、D10-625） |
| 打款记录抽屉 | Drawer：单据摘要（out_biz_no、实付、收款、来源、`execute_seq`、首次转账 T、转人工处置时点、用户侧显示）+ 尝试记录 Table（时间、类型、响应码 / 状态、结果、耗时）+ 「先记后发」说明 | `payout_attempts[]` | 转账与查询记录的条数与节奏按 BR-WDR-13、BR-WDR-14，前端只按记录渲染 |
| 余额录入对话框 | Modal：账户、当前 W、用途、InputNumber 可用余额、DatePicker 取数时间、TextArea 备注 + 校验说明；不做二次验证 | BR-WDR-18 W、BR-FUND-20 台账 | 取数时间对不对由服务端判：太早、太晚或早于该通道上一次的不收，略微超前按时钟误差放行（BR-WDR-18 细则，裁定 D10-241、D10-592）；页面只查有没有填、格式对不对，被拒时原因写在该栏下（F1-08bc #203 已合并）；录入写台账历史 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 提现状态、审核方式 | BR-TEXT-25 `admin_dict.withdrawal_status.*`、`withdrawals.review_mode.*` |
| 批次类型 `payout_batches.kind`、成员结果、`hold_reason`、尝试类型与结果、通道子状态、处置判定 | `hold_reason` 已有后台字典 `withdrawal_hold_reason`；其余仍无行，补齐前显示编码（支付宝状态值待 09 实测） |
| 用户侧显示（抽屉里的「用户侧显示」行） | BR-TEXT-06、BR-TEXT-07 |
| 金额、时间 | BR-TEXT-10、BR-TEXT-11 |
| 错误提示 | BR-TEXT-14（10403、20001、整批拒绝原因） |
| 其余（卡片说明、检查清单文案、先记后发说明） | 08 无键，写在代码仓库 `apps/admin/src/texts/withdrawals.ts`；状态、原因等枚举名只从后台字典取，不在页面文案里另写一份，缺键显示编码（BR-TEXT-25 细则，编排 D10-4322） |

## 4. 接口（契约已合并；队列用 `listAdminWithdrawals`，开关 `adminUpdateKillSwitch`，打款记录在 `getAdminWithdrawal` 的 `payout_attempts`，W 录入 `adminCreatePayoutWatermark`，其余同下表）

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminGetPayoutOverview | 进入、执行 / 录入 / 解除后刷新 | 10001、10403 |
| adminListPayoutQueue / adminListUnknownPayouts | 切页签、筛选、切页 | 10403 |
| adminCreatePayoutBatch | 【执行所选】确认 | 整批拒绝（`payout.enabled`、`queue_paused`；本批只有一个通道时还有水位、W 时效）与逐单未通过原因在响应（BR-WDR-12；混通道批次的水位只拦没过的通道，BR-WDR-18 细则） |
| adminUpdateSwitch（`payout.queue_paused`、`payout.channel_paused.<channel>`） | 解除暂停 | 10403 |
| adminQueryPayoutResult | 【立即查询】【查询通道结果】 | 通道错误按 BR-WDR-28 记录为凭证 |
| adminResolveUnknownPayout | 处置判定 | 凭证缺失、条件不满足（BR-WDR-15） |
| adminListPayoutAttempts | 【打款记录】 | 20001 |
| adminCreatePayoutWatermark | 余额录入 | 20001（取数时间校验）、10403 |

## 5. 权限点与开关（04 §11.2 / §10.2）

`payout.execute`（执行打款 strict；W10 处置、W11 核销、撤销微信转账不验证；可为本单审核人，ADD-05）；`switch.payout` 或 `switch.all`（解除 `payout.queue_paused` / `payout.channel_paused.<channel>`，不验证）；`fund.cash_entry`（录入 W 与微信运营账户余额，不验证）；`fund.view`（只读）。开关：`payout.enabled`、`payout.queue_paused`、`payout.channel_enabled.<channel>`、`payout.channel_paused.<channel>`，本页显示状态，修改只有暂停 / 解除两项，其余在紧急开关页。

## 6. 稿上没画、实现要做的

状态卡阈值与时效文字从配置与接口取，不写死；打款开关关闭、队列暂停或概览没读到时，不出【执行所选】，原位写明原因；执行中按钮禁用，完成后在原对话框逐单显示结果并刷新队列与概览（F1-08bb #189 已合并）；没收到确定回答（断网、服务端出错、同一请求还在处理）按「结果未知」处理：不自动重发，再试沿用原来的幂等键和内容，取回第一次的结果，对话框锁住、只留重试与核对（裁定 D10-1731、D10-1739；锁住这一步【执行所选】还没做到）；结果待确认列表的「判为失败尚缺」列逐项写出还没满足的条件，没有就写「无」；处置只收粘贴的文字凭证，不传文件（D10-595，F1-08aj #139 已合并）；折叠区段键盘可展开；1280 以下状态卡 2 列、通道卡纵排；从详情返回、后退或刷新时回到原来的页签、子页签、页码和滚动位置（负责人 2026-12-16 定；页签与滚动已合并，F1-08ci #1207，子页签与页码还没还原）。

## 7. 待定与不一致

- 支付宝转账与查询的响应码、状态值、受理码（含微信 WAIT_USER_CONFIRM 等）在 09 CAP 实测前均为占位（BR-WDR-22、BR-WDR-28、BR-WDR-33 ⑦）；画板写「待实测 / 待验证」，实现用编码显示，不得写成事实。
- `payout_batches.kind`、尝试结果、通道子状态的后台中文名仍没有（`hold_reason` 已补），画板名为示意。
- 画板【解除暂停】标「短信」：2026-11-23 起解除暂停不做二次验证（04 §11.2）。
- 已暂停说明与已暂停批次表页面还没做（批次只读接口已合并：CT-24zzo #325、B2-07g #372）；队列里的【查询通道结果】【驳回】排到内测之后（F1-08ao，冻结清单 C2），【重新执行】先不做（裁定 D10-2017）。已暂停批次表的「W9 退回」行操作与微信零钱卡的在途口径由 BR-WDR-08 / BR-WDR-33 与 B2-14 定；画板只作字段说明。
- 决定 ③（负责人 2026-10-18）：打款延迟不另加主动通知，用户侧仍只按 BR-WDR-26 超时一次通知；画板「用户侧不提示余额不足」与之一致。
