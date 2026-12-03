# 平台资金台账与资金看板 fund-ledger / reports（管理后台）

- 核对版本：规划提交 8c91f67（负责人 2026-10-18 后台第 2 批定稿「全部按推荐」，`docs/changes/20261018-后台第2批定稿.md`）；代码主干 2fdbf110（rebate-platform 远端 main，2026-10-18 核对，尚无后台财务契约；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（PNG 在 `review-admin/png/`），不入公开仓库；完整 sha256 登记在 [design/README.md](../README.md) 第 15 项「管理后台第 2 批」
- 路由：后台资源 `fund-ledger`（菜单「资金 / 平台资金台账」）、`reports`（菜单「数据 / 报表」，页签「资金看板」；漏斗与 Agent 两页签为 Grafana 入口态，F1-14b）；从哪来：侧栏、工作台「平台资金台账」状态卡、打款队列状态卡；去哪：打款队列（[admin-payouts.md](admin-payouts.md)）、用户详情（负余额用户）、导出记录
- 需求：01 F-ADM-08（平台资金台账、资产快照）、F-ADM-20（资金看板，`fund.view`，留在后台不进 Grafana）；规则只引编号：BR-FUND-18（资产快照口径）、BR-FUND-20（垫资敞口、联盟回款录入、告警线）、BR-FUND-23（月末三项，见对账规格）、BR-WDR-18（W、P、水位告警线与拒绝线、数据时效）、BR-WDR-24（告警）、BR-TEXT-21（报表金额列口径编码与刷新标注）、BR-TEXT-10；验收：AC-ADM-08、10 AC-S2-109（水位）、AC-S2-07（负余额）、AC-S2-59、AC-S1-157；任务：05 F1-08g（台账、快照、资金看板）、F1-14b（报表入口态）
- 可参考的已合并页面：配置中心页的 Card 写法；图表用 AntV G2（03 §9.1）
- 是否资金或归属页面：是（联盟回款与 W 录入写凭证与台账）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 平台资金台账 | AdmFundLedger.dc.html（3b19bb0c9d05） | 持 `fund.view` 进入 | adminGetFundLedger（概览）、listAdminAssetSnapshots（按日台账）、adminListUnionReceipts（联盟回款记录）· 200 · example（编排 D10-538 拆分） |
| 资金看板 | AdmReportFunds.dc.html（27e8a5ccb4f3） | 持 `fund.view` 进入报表「资金看板」页签 | adminGetFundsReport · 200 · example |
| 录入企业支付宝余额 / 录入联盟回款 | 不适用（无独立画板；对话框同 AdmPayoutBalanceEntry.dc.html（f5fa1c5e41d1）写法，见 [admin-payouts.md](admin-payouts.md) §2） | 点【录入…】 | 联盟回款 adminCreateUnionReceipt（CT-24zh）；企业支付宝余额 W 的录入操作由 withdraw 另定（原暂拟 adminCreateCashEntry） |
| 空 / 加载中 / 出错 | 不适用（无画板；Card 骨架；Result + 【重试】） | — | 本地 |
| 无权限 | 不适用 | 无 `fund.view` | 菜单隐藏；资金看板页签不渲染（04 §11.1 `fund.view` 备注）；10403 |

画板上的 W、P、未回款、负余额、告警线、比例、时效、日期序列均为样例（已标「样例」）；平台只以文字标识。

## 2. 组件（03 §9.1 antd；图表 AntV G2）

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 台账标题行 | Title + Button【录入企业支付宝余额】【录入联盟回款】（`fund.cash_entry`，动态码） | — | 两个对话框同一写法：金额、取数 / 回款日期、平台（回款）、备注 + StepUpModal |
| 台账概览卡 | Row × 4 Card + Statistic：已入账未回款（按平台拆分）、企业支付宝可用余额 W（录入人与时间）、预计提现 P（口径文字按 BR-WDR-18）、负余额总额（用户数） | BR-FUND-20、BR-WDR-18、BR-FUND-18 | 只读 |
| 垫资水位卡 | Card + Descriptions：水位结论 Tag、告警线 / 拒绝线（按配置算出）、待打款、水位可用比例、未回款告警线配置、W 数据时效 | BR-WDR-18、BR-FUND-20 | 阈值与比例从配置取 |
| 按日台账 | RangePicker + Table：日期、各平台已入账未回款、合计、当日联盟回款、W、P、状态（正常 / 水位低 / 未回款超告警线） | 资产快照（BR-FUND-18） | 导出走 `export` |
| 联盟回款记录 | Table：回款日期、平台、金额、方式（后台录入 / R1 对账确认）、凭证号、录入人 | BR-FUND-20 凭证 | 凭证号链接余额流水 |
| 看板标题行 | Tabs（转链与成交漏斗 / 资金看板 / Agent 看板）+ RangePicker（只作用于两张趋势图）+ 已应用说明 Alert + Button【导出】【导出记录】 | — | 另两页签为 Grafana 入口态（F1-14b） |
| 实时卡 | Row × 4 Card + Statistic：已入账未回款、负余额、待打款、水位 W / P（倍数与结论）+ 刷新时间标注 | 实时快照 | BR-TEXT-21 刷新标注 |
| 垫资水位趋势 | G2 折线（W 与告警线）+ 关键事件标注 +【以表格查看】切换 | 每日日终取值 | 悬停与方向键读值；表格切换为读屏替代 |
| 每日待打款 | G2 柱状（每日日终已审核未打款）+ 表格切换 + 口径说明（历史日终值与实时卡时点不同） | 每日日终取值 | 同上 |
| 负余额用户 | Table：用户、负余额起始日、余额 +【查看全部】 | BR-FUND-10 | 链接用户详情 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 收益类金额列口径编码与刷新标注 | BR-TEXT-21（口径编码、刷新时间；导出表头同） |
| 水位状态（正常 / 水位低 / 未回款超告警线）、回款方式 | BR-TEXT-25 无行，契约线补；画板名为示意 |
| 金额、时间 | BR-TEXT-10、BR-TEXT-11 |
| 错误提示 | BR-TEXT-14（10403、20001） |
| 其余（口径说明、图表标注、页签说明） | 08 无键，用画板文案，登记 admin.fund_ledger.* / admin.reports.* |

## 4. 接口（operationId 为暂拟，由 CT-24 `fund-ledger` / `asset-snapshots` / `reports` 分配）

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| adminGetFundLedger | 进入台账、改日期范围、录入后刷新 | 10001、10403 |
| adminCreateUnionReceipt（联盟回款；W 录入见 admin-payouts.md） | 录入对话框确认 | 20001（回款日期晚于今天、通道未开通）、10003、10403、20901 |
| adminListUnionReceipts | 台账「联盟回款记录」页签、录入对话框里该平台近 30 天回款 | 10001、10403、20001（日期区间或页大小） |
| adminReverseUnionReceipt | 回款记录行【红冲】（只能整笔、每条一次，必填原因，D10-538；行上显示红冲时间与红冲人 reversed_by_name，D10-539） | 10003、10403、20001（原因、回款记录不存在）、20902（已红冲） |
| adminGetFundsReport | 进入资金看板、改日期范围 | 10403 |
| adminCreateExport | 【导出】 | 10403 |

## 5. 权限点与开关（04 §11.1 / §11.2）

`fund.view`（台账与资金看板；未勾选看不到资金看板，漏斗与 Agent 看板不设权限点）；`fund.cash_entry`（录入 W 与联盟回款，动态码）；`export`。告警（水位、未回款超告警线）由服务端按 BR-WDR-24 / BR-FUND-20 发出，本页只显示。

## 6. 稿上没画、实现要做的

录入联盟回款对话框按 W 录入写法补字段（平台、回款日期、方式固定「后台录入」），对话框里先列该平台近 30 天回款防重复录入；回款记录行有【红冲】（`fund.cash_entry`，动态码，必填原因，只能整笔，要改金额就红冲后重录，编排 D10-538）；图表配色用令牌、不只靠颜色区分系列；每张图提供表格替代与 `aria-label` 摘要（03 §10.5）；实时卡与趋势图时点不同的说明常显；1280 以下卡片 2 列、图表全宽；数值每小时刷新时不打断焦点。

## 7. 待定与不一致

- 水位可用比例、W 数据时效、单日限额、告警线倍数等为 BR-WDR-18 / BR-FUND-20 默认值示意，前端只显示服务端算出的结论与配置值；配置项合法范围按 08 §14.7 第 3 行由契约线登记。
- 「资产快照」页（F1-08g）未单独画板；按日台账即快照视图，字段以 04 `asset-snapshots` 为准。
- 看板趋势图里 P 的计算窗口固定按 BR-WDR-18，日期筛选只改展示区间不改 P 的计算窗口；画板口径文字与之一致。
- 资金看板留在后台（F-ADM-20，负责人 2026-10-09 确认），不随漏斗与 Agent 看板进 Grafana；第 2 批定稿未改此项。
