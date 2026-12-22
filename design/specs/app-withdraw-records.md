# 提现记录 WithdrawRecords（App 原生）

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 2026-12-06 同步：App 界面二次改进稿（画板 `pages/withdraw-records`，在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；负责人 2026-12-04 至 12-06 定稿，`docs/changes/20261206-App界面二次改进稿回写.md`）回写本页：提交成功进来提示「已提交」、刚提的一笔自动展开；展开后加三步进度「审核 → 打款 → 到账」；展开后卡头保持「提现 ¥x」；每笔一张卡，收起时露出【修改收款账号】【去微信确认收款】；空态加【去提现】；补加载、出错、翻页、金额取不到。状态名和副文案仍照 08 原文。
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`WithdrawRecords`（native，auth login，可选参数 `withdrawal_id`：定位本人这张单并展开详情，不是本人的按不存在处理，入口 in_app / push，`agent_guide`）；从哪来：钱包「提现记录」、「我的」宫格「提现记录」（2026-12-06，D-21）、提交提现成功、提现类站内信与推送、Agent 引导卡与收益卡【看提现记录】；去哪：`PayoutAccount`（账号类失败【修改收款账号】）、微信（【去微信确认收款】）、企业微信客服、`Withdraw`（2026-12-06 起空态【去提现】；从这里进去提交成功后，这张空的提现记录与表单一起换成新的提现记录，返回的是它下面那一页）
- 需求：01 F-WDR-05、F-WDR-09、F-WDR-15；规则只引编号：BR-WDR-08、BR-WDR-25（用户侧状态表与分支）、BR-TEXT-06、BR-TEXT-07、BR-TEXT-08、BR-WDR-26、BR-WDR-32、BR-WDR-33、BR-TEXT-12 细则「未知编码」；验收：AC-WDR-05 / 09 / 15（同号）、10 AC-S2-20、AC-S2-80、AC-S2-81；任务：05 APP-09 / HM-08（微信零钱随 B2-14）
- 可参考的已合并页面：无（原生仓库不在本次核对范围）
- 是否资金或归属页面：是（只读展示提现结果）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 列表 | WithdrawRecords-v2.dc.html（e16c140a07a2） | 有记录；收起行的「未通过」「打款未成功」都带原因 | listWithdrawals · 200 · example |
| 审核中详情（提交成功后） | WithdrawRecordsPending-v2.dc.html（7832f16a6a77） | PENDING_REVIEW、review_mode=manual、未到审核期限 | getWithdrawal · 200 · example |
| 审核超时 | WithdrawRecordsReviewOverdue-v2.dc.html（54e1d88b414e） | 人工审核已过审核期限 | 同上 |
| 自动判定中、自动到账等待 | WithdrawRecordsAutoDeciding-v2.dc.html（2a357f03a722）、WithdrawRecordsAutoWaiting-v2.dc.html（8a39196dce68） | review_mode 未定或 auto | 同上 |
| 支付宝处理中、到账延迟 | WithdrawRecordsPaying-v2.dc.html（9b7802b5ac3b）、WithdrawRecordsDelayed-v2.dc.html（b7f1f176a6eb） | PAYING 未超过 BR-WDR-25 的时限；超过时限或转人工核实 | 同上 |
| 已到账详情 | WithdrawRecordsPaid-v2.dc.html（b6619ee1d6c3） | PAID_API / PAID_MANUAL；交易流水号可复制 | getWithdrawal（channel_order_id） |
| 打款未成功（账号类） | WithdrawRecordsFailed-v2.dc.html（e1b023557549） | FAILED，fail_action 为修改收款账号 | 同上 |
| 微信零钱待确认、超时 | WithdrawRecordsWechatConfirm-v2.dc.html（e68c6d541f2c）、WithdrawRecordsWechatTimeout-v2.dc.html（f3e9ac2d802d） | 微信零钱单等用户确认收款；过确认截止后撤销 | 同上（通道开启后） |
| 空 | WithdrawRecordsEmpty.dc.html（861393e0c720） | items 为空 | 同上，列表置空 |
| 状态一览、其他结果一览（证据稿） | WithdrawRecordsStates-v2.dc.html（6d9f8c2aa74f）、WithdrawRecordsMore.dc.html（d6bc37f63ba5） | ①～⑰ 各状态分支；代扣个税、线下转账、扣回驳回、人工驳回原因、未知状态 | 同上 |
| 深色 | WithdrawRecordsDark.dc.html（c36632542135） | 系统深色（00 D35） | 同已到账详情 |
| 单号不是本人或不存在 | 不适用 | 带 withdrawal_id 打开 | getWithdrawal · 30701 → 只显示列表 |
| 列表（改进稿） | 改进稿 `withdraw-records` · `list`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 按月分组、最新在上，每笔一张卡；收起时金额、状态、日期与收款账号、一句进展；已到账的收起行只写实际到账，「已转入…，到账…」只在展开后的主句 | listWithdrawals |
| 刚提交成功进来 | 改进稿 `withdraw-records` · `just` | 从提现申请提交成功进来：轻提示「已提交」，这一笔自动展开并滚到这一笔 | getWithdrawal（withdrawal_id） |
| 展开后各状态（带三步进度） | 改进稿 `withdraw-records` · `pending`、`deciding`、`auto-review`、`overdue`、`approved`、`autowait`、`paying`、`delayed`、`paid`、`copied`、`paid-tax`、`paid-manual`、`rejected`、`rejected-offset`、`failed-acct`、`failed-other`、`failed-verify`、`wx-confirm`、`wx-done`、`wx-processing`、`wx-expired`、`wx-canceling`、`wx-timeout`、`wx-manual` | 定稿一览里用文字列出的结果逐种可点开；状态名与副文案按 BR-TEXT-06、BR-WDR-25 分支表；`approved` 对用户仍是「审核中」，底栏和其他审核中一样（BR-TEXT-06）；`rejected-offset` 按 BR-WDR-25 rejected_offset（X-4，按 08，不用定稿 WithdrawRecordsMore ③ 的旧句） | getWithdrawal |
| 金额取不到 | 改进稿 `withdraw-records` · `miss-one`、`miss-all`、`miss-deduct` | 申请金额、手续费、代扣个税、到账金额四个字段各缺各的：缺的写「—」，带金额变量的句子整条不出，不相减推算、不补 0；四个都缺时这一笔的金额块换成加载失败加【重试】，重新取这一笔 | getWithdrawal / listWithdrawals 字段缺失 |
| 不认识的状态 | 改进稿 `withdraw-records` · `unknown` | 同 WithdrawRecordsStates-v2 未知状态；不出进度、不出按钮 | 同上 |
| 空态（带【去提现】） | 改进稿 `withdraw-records` · `empty`、`empty-bal` | 定稿两句不动，下面加【去提现】进提现申请 | listWithdrawals 置空 |
| 加载、翻页、出错、断网 | 改进稿 `withdraw-records` · `loading`、`more-loading`、`more-fail`、`failed`、`offline`、`stale` | 骨架；滑到底自动翻页，底部骨架卡；翻页失败底部加载失败加【重试】；整页加载失败；没有网络且没有旧数据；有旧数据时黄条加【重试】，旧数据是和钱包共享的状态，拿到新结果才一起清掉 | listWithdrawals；本地缓存 |

画板上的金额、时间、流水号与收款账号（只用脱敏写法）均为样例。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 月份分组 + 记录行 | 列表行：金额、状态标签、时间 · 渠道 + 脱敏账号、副文案；2026-12-06 起每笔一张卡，收起时右箭头朝右、贴卡片顶部，展开后朝下（改进稿，定稿是同月合一张卡） | status、review_mode、amount_fen、payout_channel_name、masked_account、reason_code、fail_action、created_at | 点行展开详情；未知状态标题「处理中」、不显示任何写操作；收起时只把要用户自己去办的【修改收款账号】【去微信确认收款】露在外面（2026-12-06）；已到账的收起行只写 `withdraw_detail.net.actual`，不写「已转入…」主句（Gemini 第 1 轮 B14）；带 withdrawal_id 进来时展开并滚到这一笔 |
| 三步进度（2026-12-06） | 审核、打款、到账三个点；凑狸业务组件 | status（各状态停在哪一步见本行交互） | 只做阶段分组，不代替状态名；审核中（含 APPROVED 等待打款）停在「审核」，打款中与待确认收款停在「打款」，已到账三步走完；没成功的在卡住的那一步打叉、后面保持灰色（未通过在「审核」，打款未成功与微信逾期退回在「打款」）；不认识的状态不出进度 |
| 详情 | 字段表：申请金额、手续费、代扣个税（为 0 不写）、实际 / 预计到账、收款账号、申请时间、到账时间、交易流水号；2026-12-06 起展开后卡头保持「提现 ¥x」，不再重复申请金额 | fee_fen、tax_fen、net_fen、channel_order_id | 流水号【复制】；四个金额字段各自独立，缺失按 BR-TEXT-10 细则「金额缺失」，不相减推算 |
| 操作 | 按状态只出现画板上的按钮：联系客服（撤销走客服）、修改收款账号（只对账号类失败）、去微信确认收款 | fail_action | 「已到账」只对应 PAID_API / PAID_MANUAL（BR-WDR-08 细则） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 状态标题与副文案 | `withdrawal_status.<CODE>.label` / `.hint`（BR-TEXT-06；副文案分支按 BR-WDR-25 表）；未知 `withdrawal_status.UNKNOWN` |
| 驳回、失败原因 | `withdraw_reject_reason.<CODE>`、`withdraw_fail_reason.<CODE>`（BR-TEXT-08） |
| 时效 | BR-TEXT-07（`withdraw.sla_text` / `.sla_text_auto`） |
| 到账金额、流水号 | `withdraw_detail.net.expected` / `.net.actual`、`withdraw_detail.trade_no` / `.copy` / `.copied` |
| 金额、时间 | BR-TEXT-10、BR-TEXT-11 |
| 提交反馈与三步进度（2026-12-06） | `withdraw_detail.submitted`（进页轻提示）；`withdraw_detail.step.review` / `.pay` / `.arrive` |
| 空态按钮（2026-12-06） | `deletion.funds.go_withdraw`（【去提现】，进提现申请） |
| 加载、翻页、出错、断网（2026-12-06） | 骨架读屏 `state.loading`；`state.load_failed.title` / `.desc` + `state.retry`（整页、翻页失败、单笔金额全缺）；`net.unavailable` / `.desc`；`net.stale_data` + `state.retry`；金额缺失写「—」、读屏 `state.value_missing.a11y` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| listWithdrawals | 进页、下拉、翻页（2026-12-06 改进稿：滑到底自动翻页） | 无业务码 |
| getWithdrawal | 带 withdrawal_id 进页、展开详情、从微信返回立即查一次；2026-12-06 起某一笔金额全部缺失时点【重试】只重取这一笔 | 30701 |

## 5. 权限点与开关

微信零钱相关状态随 `payout.channel_enabled.wechat` 与收款方式开放（BR-WDR-33）；银行卡通道关闭期间银行卡单按 PAID_MANUAL 显示（BR-WDR-32）。

## 6. 稿上没画、实现要做的

「加载更多」骨架（README 第 1 节不另出；2026-12-06 改进稿 `more-loading` 已画）；状态变化只播报一次；复制与按钮命中区 ≥ 44；大字号与窄屏。

2026-12-06 改进稿转开发验收（不改画板，开发验收时逐条验，见 `docs/changes/20261206-App界面二次改进稿回写.md`）：
- 「已提交」「已复制交易流水号」等轻提示出现时不得遮住页面第一行的关键信息（金额、状态字），按各端安全区落位后真机验（V-2）。
- 每一笔的展开入口各自独立聚焦，读得出日期、收款账号、确认期限；三步进度的已完成 / 当前 / 未发生不能只靠颜色和圆点；金额「—」读「暂时取不到」（V-3）。
- 本页不受「隐藏金额」影响（08 的隐藏范围不含提现记录）。

## 7. 待定与不一致

- 已解决（CT-20b、B2-05f，2026-10-24 代码已合并）：服务端直接下发 `sub_text_branch`，下列字段也都有了，只有 needs_manual 不下发。原记录：BR-WDR-25 副文案分支要用的 review_deadline、首次转账尝试后时长、needs_manual、channel_state、confirm_deadline、hold_days，以及详情里的到账时间（paid_at），在 Withdrawal 形状里都没有（只有 status、review_mode、reason_code、fail_action、created_at、channel_order_id）；由服务端下发副文案键还是这些字段未定。
- 待上游（08）：BR-TEXT-08 兜底句写「已退回余额」、BR-WDR-25 分支表写「已退回可提现余额」（本批按后者）；`withdraw_reject_reason.USER_REQUEST` 原句含「金额已退回余额」，与「{原因}；¥x 已退回可提现余额」拼接后重复（2026-10-23 已在 08 BR-TEXT-08 去掉后半句，编排裁定 D10-228 后续）；BR-TEXT-06 PAID_MANUAL 在银行卡线下转账时 payout_channel_name 取什么未列（画板写「银行卡」）；BR-WDR-32 未写通道未开通期间要不要提示「银行卡到账会慢一些」（画板不加）。
- 待上游（08 BR-ID-33）：微信零钱的脱敏显示格式未定。
- 2026-12-06 改进稿：负余额驳回定稿 WithdrawRecordsMore ③ 写「已退回可提现余额」，改进稿 `rejected-offset` 已按 08 BR-WDR-25 rejected_offset 画（X-4），和上一条 D10-233 ② 一致。
- 待上游（08 BR-TEXT-14 补键）：翻页到底的「没有更多记录了」（改进稿 `more-loading`）08 里没有键，和 `list.no_more`「没有更多了」不是同一句；用哪一个键待编排定。
- 2026-12-06 改进稿：「审核通过、等待打款」（APPROVED）的底栏是「提交后不能自行撤销，如需撤销请联系客服」，和其他审核中一样（Gemini 第 1 轮 B15，依据 BR-TEXT-06、BR-WDR-10）；这一句 08 BR-TEXT-14 还没有键，同提现申请规格第 7 节。
- 08 已定（编排裁定 D10-233 ②，2026-10-23）：扣回驳回（驳回原因 NEGATIVE_BALANCE）的副文案不用「{原因}；¥x 已退回可提现余额」，按 BR-WDR-25 分支表新增的 rejected_offset 一行；证据稿里扣回驳回一态如按通用 REJECTED 句画，实现时以 08 为准。
