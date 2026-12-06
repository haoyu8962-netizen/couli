# 余额流水 Ledger（App 内 H5）

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 2026-12-06 同步：App 界面二次改进稿（画板 `pages/ledger`，在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；负责人 2026-12-04 至 12-06 定稿，`docs/changes/20261206-App界面二次改进稿回写.md`）回写本页：「提现到账」不再常驻展开，和别的行一样是一行、明细收成一行小字、点了进那一笔提现；空态加【去首页逛逛】；补加载、出错、翻页、金额取不到；邀请人视角的「订单扣回」「结算补差」第二行写「邀请好友订单」、不能点、日期只到日；页头是「余额流水」（X-18，负责人 2026-12-04 定）。每一行的名称、正负号、能不能点仍照定稿和 08 BR-TEXT-19。
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`Ledger`（h5，`h5_path` /ledger，auth login，入口 in_app / push）；从哪来：钱包「余额流水」、「我的」宫格「余额流水」、订单详情扣回后的【查看流水】；去哪：行内跳转到 `OrderDetail`（订单类）或 `WithdrawRecords`（提现类，带 withdrawal_id，进去展开并滚到那一笔；返回时流水保持原来的滚动位置和已加载页数），经桥 `nav.open`；2026-12-06 起空态【去首页逛逛】去首页
- 需求：01 F-WDR-01（余额流水 H5）、F-INV-12（邀请奖励流水）；规则只引编号：BR-FUND-15、BR-TEXT-19（名称、符号、跳转、变动后余额、例 6）、BR-INV-24、BR-FUND-24（ADMIN_ADJUST 原因码）、BR-TEXT-10、BR-TEXT-11；验收：10 AC-S1-23、AC-S2-07、AC-S2-112；任务：05 F1-04（收益明细）、F1-15（REWARD 行）
- 可参考的已合并页面：`apps/h5/src/entries/app/pages/help/**`（H5 三态与 `components/base`）
- 是否资金或归属页面：是（只读展示）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 列表 | Ledger.dc.html（7dcfd8e3eddf） | 有流水 | listWalletLedger · 200 · example |
| 邀请奖励入账 | LedgerInviteReward.dc.html（1cd08ece921b） | 有 ledger_type REWARD、sub_type invite 的分录（活动开启后才产生） | 同上 |
| 其他流水类型一览（证据稿） | LedgerStates.dc.html（404ee8397305） | CLAWBACK、SETTLE_ADJUST、ADMIN_ADJUST（按原因码）、BAD_DEBT_WRITEOFF、WITHDRAW_PAID 明细与代扣个税 | 同上 |
| 空 | LedgerEmpty.dc.html（24d23f79fe78） | items 为空 | 同上，列表置空 |
| 深色 | LedgerDark.dc.html（e88168aa29d8） | 系统深色（00 D35） | 同列表 |
| 加载、加载更多、出错 | 不适用（无画板；「加载更多」骨架同列表行，README 第 1 节「不另出」）；2026-12-06 起见下面改进稿各行 | — | 本地；H5 加载失败 `h5.load_failed` |
| 列表（改进稿） | 改进稿 `ledger` · `default`、`end`、`after-wd`、`to-record`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 按月分组、最新在上，滑到底自动翻页，到底出到底提示；「提现到账」是普通一行、名称下一行小字写申请金额、代扣个税、手续费，右边写到账金额，不写余额；刚提交的提现冻结行出现在最上面，和钱包、提现记录是同一笔 | listWalletLedger |
| 其他流水类型、邀请奖励（改进稿） | 改进稿 `ledger` · `types`、`reward` | 同 LedgerStates、LedgerInviteReward；补邀请人视角的「订单扣回」「结算补差」（第二行「邀请好友订单」、不能点、日期只到日）；「重复到账追回」能点进对应那一笔提现 | 同上 |
| 金额取不到 | 改进稿 `ledger` · `miss-row`、`miss-wd`、`miss-rowall` | 每一个金额各缺各的：缺的写「—」，不写 ¥0、不相减推算；一行的金额全部缺失时这一行金额位置换成行内加载失败加【重试】，名称、来源和日期照常，点了重新取这一页（契约只有分页列表接口，没有单行重取） | listWalletLedger 字段缺失 |
| 空态（带【去首页逛逛】） | 改进稿 `ledger` · `empty` | 定稿两句不动，下面加【去首页逛逛】 | 同上，列表置空 |
| 加载、翻页、出错、断网 | 改进稿 `ledger` · `loading`、`more-loading`、`more-fail`、`failed`、`offline` | 骨架；翻页时底部一行骨架；翻页失败底部加载失败加【重试】、已加载的不动；整页加载失败；没有网络（从钱包有旧数据时进来也是这个样子，拿到新结果才算恢复） | 本地 |

画板上的金额、日期、订单尾号与邀请码均为样例。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 月份分组 + 流水行 | 列表行（H5 `components/base`） | ledger_type、sub_type、amount_fen、accounting_date、balance_after_fen、masked、link_type / link_id | link 非空才可点；masked=true（邀请分佣）与 REWARD 行不可点、日期只到日（BR-TEXT-19）；邀请人视角的 CLAWBACK、SETTLE_ADJUST 同样不可点、日期只到日，当天写「今天」不带时分（2026-12-06 改进稿，BR-TEXT-19 表 CLAWBACK、SETTLE_ADJUST 行）；不可点的行行尾留一个箭头宽的空位，金额上下对齐 |
| 变动后余额 | 行内副文字 | balance_after_fen（可为负，带负号）；WITHDRAW_PAID 汇总行为 null 不显示 | — |
| 提现到账汇总行 | 列表行 + 明细；2026-12-06 起不再常驻展开，明细收成名称下面一行小字（申请金额 · 代扣个税 · 手续费） | WITHDRAW_PAID：fee_fen、tax_fen；到账额、申请额、代扣个税、手续费四个字段各自独立 | 点进对应提现单 |
| 金额颜色 | 令牌 | 返利类入账用返利强调色；REWARD、扣回、调账、核销、提现用墨棕（画板设计说明） | — |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 流水名称与说明 | `ledger_type.<CODE>.name` / `.hint`（BR-TEXT-19 表）；间推 `ledger_type.REFERRAL_CREDIT.name_indirect`；邀请奖励 `ledger_type.REWARD.name_invite` / `.hint_invite` |
| ADMIN_ADJUST 按原因码 | `name_<sub_type>` / `hint_<sub_type>`（BR-TEXT-19「ADMIN_ADJUST 原因码文案」；ACCOUNT_CLOSED 对用户不可见） |
| 变动后余额 | `ledger.balance_after` |
| 第二行「订单尾号 xxxx」「打款未成功」「提现未通过」、空态两句 | 08 无键（第 7 节）；2026-12-06 核对：08 已登记 `ledger.line.order_tail` / `.payout_failed` / `.withdraw_rejected`、`ledger.empty` / `ledger.empty.hint` |
| 邀请类第二行（2026-12-06） | `ledger.line.referral`（邀请分佣入账、好友推广奖励，以及邀请人视角的订单扣回、结算补差） |
| 页头（2026-12-06，X-18） | `ledger.title`（负责人 2026-12-04 定，和入口名统一） |
| 空态按钮（2026-12-06） | `favorites.go_home`（接在 `ledger.empty.hint` 下面） |
| 加载、出错、断网（2026-12-06） | 骨架读屏 `state.loading`；整页 `h5.load_failed` + `state.retry`；翻页失败、一行金额全缺 `state.load_failed.title` / `.desc` + `state.retry`，点了按钮字 `state.loading`；`net.unavailable` + `state.retry`；金额缺失写「—」、读屏 `state.value_missing.a11y` |
| 金额、日期 | BR-TEXT-10、BR-TEXT-11 |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| issueH5Token（桥 `auth.getH5Token`） | 进页取令牌 | 10405 |
| listWalletLedger | 进页、下拉、翻页 | 无业务码（x-error-codes 为空） |

## 5. 权限点与开关

无本页开关；REWARD 行只在邀请奖励活动（`growth.invite_reward.enabled`，BR-INV-24）发放后出现，本页不读开关。

## 6. 稿上没画、实现要做的

加载更多骨架与到底提示；H5 加载失败重试页（F1-01）（2026-12-06 改进稿已画，见第 1 节）；行的读屏名称包含名称、金额正负与日期；不靠颜色区分正负；大字号与窄屏。

2026-12-06 改进稿转开发验收（不改画板，开发验收时逐条验，见 `docs/changes/20261206-App界面二次改进稿回写.md`）：
- **REWARD 行日期只到日，必须用当天入账的邀请奖励验证不显示时分**（R5-01，负责人 2026-12-04 定转开发验收；`gaps` V-1）：这一行当天只显示「今天」、不带时分，邀请人、被邀请人两个视角都验，这一行不可点。依据是定稿 LedgerInviteReward 和本规格第 2 节；改进稿原型在这一处是错的（「邀请好友活动奖励」当天入账时会多显示时分），不能当实现依据。
- 金额「—」读「暂时取不到」（`state.value_missing.a11y`）；读屏逐行过一遍（V-3）。

## 7. 待定与不一致

- 待上游（08 BR-TEXT-19 / BR-TEXT-14 补键）：BAD_DEBT_WRITEOFF 的说明（hint）08 只写「显示 hint」，画板用设计起草的「余额为负的部分已由平台核销」占位；流水第二行与空态两句为原稿写法，无字典键（2026-12-06 核对：这几句 08 已登记，见第 3 节；BAD_DEBT_WRITEOFF 的 hint 仍待补）。
- 待上游（08 BR-TEXT-14 补键）：到底提示「没有更多记录了」（改进稿 `end`）08 里没有键，和 `list.no_more`「没有更多了」不是同一句；用哪一个键待编排定。
- 待上游（契约线）：画板第二行的「订单尾号 4444」、分享单脱敏号「订单 3790****88」与当天的「今天 09:05」，在 listWalletLedger 里没有对应字段（只有 accounting_date 与 link_id）。
