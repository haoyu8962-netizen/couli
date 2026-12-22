# 钱包 Wallet（App 原生）

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 2026-12-06 同步：App 界面二次改进稿（画板 `pages/wallet`，在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；负责人 2026-12-04 至 12-06 定稿，`docs/changes/20261206-App界面二次改进稿回写.md`）回写本页：【提现】下面加一行「还差哪一步」（D-11，负责人 2026-12-04 定）；补新用户、预估卡几种样子、预估收益一块全部取不到、金额取不到、加载与出错；断网黄条加【重试】。版式与文字沿用定稿；风控冻结照负责人 2026-10-06 定的不动：【提现】不置灰、不加「还差哪一步」，点了只出一句。
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`Wallet`（native，auth login，入口 in_app / push，`agent_guide`）；从哪来：「我的」余额卡与宫格、Agent 引导卡与收益卡【去钱包】、推送；去哪：`Withdraw`、`WithdrawRecords`、`OrderList`、`Ledger`、`Earnings`（公开版）、`RiskNotice`（冻结提示条，第 3 批）；2026-12-06 起「还差哪一步」一行的入口去 `RealName`、`PayoutAccount`、`LaborAgreement`，新用户与 30303 self_purchase_required 的【去首页逛逛】去首页
- 需求：01 F-WDR-01、F-WDR-14（入口）；规则只引编号：BR-FUND-18、BR-TEXT-01、BR-TEXT-04、BR-TEXT-10（金额隐藏）、BR-WDR-05 细则「冻结时的【提现】按钮」、BR-WDR-17、BR-TEXT-23；2026-12-06 起另引 BR-WDR-03（「还差哪一步」按服务端判断顺序只写第一个原因）、BR-TEXT-10 细则「金额缺失」、BR-TEXT-14 表 C `withdraw.go_*`；验收：AC-WDR-01（同号）、10 AC-S2-33、AC-S2-27、AC-S2-30；任务：05 APP-09 / HM-08
- 可参考的已合并页面：无（原生仓库不在本次核对范围；组件按 03 §10.2）
- 是否资金或归属页面：是（只读展示，不写资金）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 正常 | Wallet.dc.html（eb580728ad54） | 进入页面 | getWalletSummary · 200 · example |
| 有冻结中 | WalletFrozen.dc.html（9e22c824aae6） | frozen_fen > 0 | 同上 |
| 待抵扣，【提现】置灰 | WalletNegative-v2.dc.html（8f64409ee5c3） | negative_fen > 0 | 同上；置灰说明 `error.30302` |
| 风控冻结，【提现】可点 | WalletRiskFrozen-v2.dc.html（0ab753290650） | risk_paused_reason 非空 | getWalletSummary；frozen_until 取 getMe（04 §6.1） |
| 风控冻结时点【提现】 | WalletRiskFrozenTap.dc.html（122a94ee0087） | 点【提现】，getWithdrawRules 返回 block_code 30303、block_reason account_frozen | getWithdrawRules · 200；留在本页出轻提示 |
| 其他状态一览（证据稿） | WalletStates.dc.html（6c3991c07ea8） | ① withdraw_enabled=false；② 冻结无期限；③～⑤ next_credit_period 为空、credit_overdue=true、pending_credit_paused_fen > 0 | getWalletSummary；① 文案 `error.30306` |
| 金额隐藏 | WalletHidden.dc.html（ebb36feace15） | 本机偏好开启（与「我的」、订单页共用） | 本地 |
| 收益看板入口（公开版） | WalletEarningsEntry.dc.html（a9f0f8eb5d1f） | `features.earnings.dashboard.visible` 为真 | getConfig |
| 断网显示上次数据 | WalletStale.dc.html（571c3a2243bd） | 请求失败且本机有上次数据 | 本地缓存 |
| 三个问号说明 | WalletNoteEstimate.dc.html（6d6cca86d5b9）、WalletNoteFrozen.dc.html（890967edffbe）、WalletNotePaused.dc.html（9dee501dbc2f） | 点「预估收益」「冻结中」「暂缓入账」旁问号 | 本地 |
| 深色 | WalletDark.dc.html（a1ad89c383fe） | 系统深色（00 D35） | 同正常 |
| 加载、无缓存时出错 | 不适用（无画板；按 Skeleton / ErrorState）；2026-12-06 起见改进稿 `wallet` · `loading`、`failed`、`offline`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 进页取数中；取不到且没有旧数据；没有网络且没有旧数据 | 本地 |
| 断网显示上次数据 · 带【重试】（改进稿） | 改进稿 `wallet` · `stale` | 同 WalletStale；黄条后加【重试】，点了按钮变「加载中」、黄条不消失，拿到新结果才清掉；旧数据是钱包、「我的」、提现记录、余额流水共享的状态，任何一页拿到新结果就一起恢复；这时点【提现】，提现申请是它自己的断网态，不拿旧数据提交 | 本地缓存；getWalletSummary |
| 新用户（都是 0） | 改进稿 `wallet` · `new` | 没有流水、没有提现记录、各金额都是 0：预估卡里换成一句新用户说明加【去首页逛逛】；余额为 0 不出「还差哪一步」 | getWalletSummary |
| 有一笔提现在路上、带收益看板入口 | 改进稿 `wallet` · `frozen-amt`、`board`、`default`、`hidden` | 同定稿 Wallet、WalletFrozen、WalletEarningsEntry、WalletHidden；改进稿把「最早预计 x 月结算」字重降一档 | getWalletSummary；getConfig |
| 预估卡的几种样子 | 改进稿 `wallet` · `est-nomonth`、`est-overdue`、`est-mixed`、`est-nogot` | 同 WalletStates ③～⑤；`est-mixed`：既有有效预计结算月份、又有逾期订单时，月份照常写，「入账核对中」放在月份下面一行（位置 2026-12-06 定，词按 BR-TEXT-01） | getWalletSummary · next_credit_period、credit_overdue |
| 还差哪一步（D-11） | 改进稿 `wallet` · `need-real`、`need-payee`、`need-name`、`need-labor`、`cnt-day`、`cnt-month`、`payee-limit`、`self-buy`、`below-min`、`real-done` | 余额大于 0、能判断出第一个拦住的原因时，【提现】下面一行写原因，有去处的带入口；【提现】照常可点；办完一步回来自动换成下一步，不一次列全；余额不到最低额用灰色、不用警告色；未成年月额度不在这里写 | getWithdrawRules（进页即调，待上游，见第 7 节） |
| 有待抵扣、提现关闭的组合 | 改进稿 `wallet` · `neg`、`neg-real`、`off`、`neg-off` | 只要有待抵扣就写「待抵扣 ¥x」和原因、【提现】置灰，不被别的原因顶掉；有待抵扣又提现关闭时只出待抵扣这一条，抵扣完才出关闭那一句；余额是 0 不出「还差哪一步」 | getWalletSummary · negative_fen、withdraw_enabled |
| 风控冻结（改进稿） | 改进稿 `wallet` · `risk`、`risk-noend`、`risk-tap` | 同 WalletRiskFrozen-v2、WalletRiskFrozenTap；没有到期时间时只写原因 | 同上两行定稿 |
| 金额取不到 | 改进稿 `wallet` · `miss-one`、`miss-bal`、`miss-est` | 单个金额缺失写「—」；可提现余额缺失时整张余额卡换成加载失败加【重试】、【提现】置灰，【重试】重取整张余额卡；预估收益一块的金额全部缺失时这一块换成加载失败加【重试】、只重取这一块，余额主卡与【提现】照常（BR-TEXT-10 细则「金额缺失」）；隐藏金额打开时仍是「****」、不出错块 | getWalletSummary 字段缺失 |

画板上的金额、月份、冻结原因与到期时间均为样例（`couli-runs/design-hifi/sample-data.md` §12）。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 主卡 | `WalletHeroCard`（和「我的」余额卡是同一个组件，2026-12-06 改进稿） | withdrawable_fen；withdraw_enabled、negative_fen 决定【提现】置灰；可提现余额缺失时也置灰（BR-TEXT-10 细则「金额缺失」） | 可提现余额缺失时整张卡换成加载失败加【重试】，重取整张卡（可提现余额、冻结中、已提现同一个接口）；置灰不可点；可点时先调 getWithdrawRules：account_frozen 留本页出 Toast，其余进 `Withdraw`（该页按 block_code 引导，BR-WDR-07 细则）；「提现记录」进 `WithdrawRecords` |
| 「还差哪一步」一行（2026-12-06，D-11） | 【提现】下面一行文字 + 描边小按钮；和「我的」余额卡、提现申请页「现在不能提」一行是同一个凑狸业务组件 | getWithdrawRules 的 can_withdraw、block_code、block_reason（进页即调，待上游） | 只写第一个拦住的原因，顺序同服务端（BR-WDR-03）；原因句长时按钮放第二行；余额为 0、风控冻结、有待抵扣、提现关闭时不出这一行；【提现】照常可点，进提现页是同一句、同一个入口 |
| 风控提示条 | 顶部提示条 | risk_paused_reason、frozen_until | risk_state=frozen 时可点进 `RiskNotice`；提现冻结记录引起的不可点（第 7 节） |
| 预估区 | `AmountGrid`（两列 + 问号） | estimated_total_fen、pending_credit_fen、pending_credit_paused_fen、next_credit_period、credit_overdue | 问号开说明 `Sheet`；客户端不自行相加（BR-TEXT-01）；2026-12-06 起：新用户各项都是 0 时换成一句说明加【去首页逛逛】；结算月份和「入账核对中」分开判断，两者都有时「入账核对中」在月份下面一行；这一块金额全部缺失时整块出错加【重试】，只重取这一块，点了按钮字换成加载中、等待中不重复请求，和「我的」余额卡里的预估是同一份数据、同一次重试，结果到达时只重画当时在最上面的那一页；只缺一个时那一格写「—」，「其中 ¥x 暂缓入账」缺金额时整句不出 |
| 冻结中、已提现、待抵扣 | `AmountGrid` | frozen_fen、withdrawn_fen、negative_fen | — |
| 入口行 | 列表行 | — | 订单、余额流水、收益看板（开关）；返回回到「我的」 |
| 断网黄条（2026-12-06 加【重试】） | 顶部提示条 + 文字按钮 | 本地缓存时间 | 【重试】点了变加载中、黄条留着，拿到新结果才清；旧数据标记钱包、「我的」、提现记录、余额流水共享 |
| 金额隐藏 | 小眼睛按钮 | 本机偏好 | 隐藏时金额显示「****」，月份照常 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 金额名称（可提现余额、预估收益、其中已收货、暂缓入账、最早预计、冻结中、已提现、待抵扣） | BR-TEXT-01 术语；键未建，建键时用 `wallet.` 前缀（BR-TEXT-12 细则） |
| 问号说明 | `wallet.help.estimated`、`wallet.help.frozen`、`wallet.help.pending_paused` |
| 置灰说明、轻提示 | `error.30302`、`error.30306`、`error.30303.account_frozen` |
| 风控提示条 | BR-TEXT-01 钱包汇总口径的暂停提示（模板以该条为准）+ `risk_reason.<category>`、到期时间附句（BR-TEXT-23 细则）；第二行 `wallet.risk_paused.sub` |
| 金额隐藏、断网 | `amount_mask.hide` / `amount_mask.show`、`net.stale_data`；黄条后的【重试】`state.retry`，等待时按钮字 `state.loading`（2026-12-06）；没有旧数据的断网 `net.unavailable` / `.desc` |
| 「还差哪一步」一行（2026-12-06，D-11） | 原因句取 BR-TEXT-14 表 A、表 B 原文（`error.30304`、`error.30305`、`error.30307`、`error.10004`、`error.30303.<reason>` 等）；按钮 `withdraw.go_real_name`（新键）、`withdraw.go_payout_account`、`withdraw.go_labor_agreement`；30303 self_purchase_required 配 `favorites.go_home`，30307 配【修改收款账号】（BR-TEXT-08 入口词）；余额不到最低额只写 `error.30303.below_min`、不带按钮；见表 C `withdraw.go_*` 一行 |
| 新用户的预估卡（2026-12-06） | `wallet.estimate.empty_hint` + `favorites.go_home` |
| 预估卡「入账核对中」（`est-mixed`） | 沿用 BR-TEXT-01 `credit_overdue` 的原词，2026-12-06 只定位置：月份下面一行 |
| 加载失败（整页、余额卡、预估块） | `state.load_failed.title` / `.desc` + `state.retry`；点了按钮字 `state.loading`；单个金额缺失写「—」、读屏 `state.value_missing.a11y`（BR-TEXT-10 细则「金额缺失」） |
| 金额、月份、时间 | BR-TEXT-10、BR-TEXT-04、BR-TEXT-11 |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getWalletSummary | 进页、回到前台、下拉刷新、从提现相关页返回 | 无业务码（x-error-codes 为空）；公共码按 `contracts/error-codes.yaml` |
| getWithdrawRules | 点【提现】；2026-12-06 起进页也调，用来写「还差哪一步」（D-11，待上游，见第 7 节） | 无业务码；block_code 按 BR-WDR-03 |
| getMe | 有风控暂停时取 frozen_until | — |

## 5. 权限点与开关

`withdraw.enabled`（经 withdraw_enabled 下发）；收益看板入口 `features.earnings.dashboard.visible`（由 `earnings.dashboard.enabled` 派生，04 §10.1）；`credit.enabled.<platform>` 关闭时已收货订单按「入账核对中」、不显示月份（WalletStates ③）。

2026-12-06 改进稿各状态的前提（画板「前提」一栏）：「最早预计 x 月结算」只在有未暂缓、未逾期、且该平台入账开关打开的已收货订单时显示，内测期各平台入账开关默认关闭，这时就是 `est-nomonth` 的样子（BR-FUND-04、BR-FUND-18）；`self-buy` 要 `withdraw.self_purchase_90d.enabled` 打开，默认关闭（BR-WDR-04）；「还差哪一步」依赖规则接口进页即调并带下限制值（契约缺口，见第 7 节）；从这里进余额流水看到的「好友推广奖励」要间推开关打开，默认关闭（BR-INV-12）。

## 6. 稿上没画、实现要做的

加载骨架与无缓存出错态（2026-12-06 改进稿已画，见第 1 节）；金额隐藏同时覆盖读屏名称；问号、小眼睛命中区 ≥ 44；大字号与窄屏（适配证据稿 AdaptLargeTextWallet 未在本批重出）；深色只经令牌切换。

2026-12-06 改进稿转开发验收（不改画板，开发验收时逐条验，见 `docs/changes/20261206-App界面二次改进稿回写.md`）：
- 风控冻结时点【提现】的那一句轻提示出在屏幕下半部（定稿 WalletRiskFrozenTap 的位置），是共用轻提示出在顶部的唯一例外；出现时不得盖住入口卡的字，按各端安全区落位后真机验（V-2）。
- 橙色主卡里的【提现】和取不到数时的局部【重试】统一按令牌 `button.inverse`（白底、深橙字）；改进稿局部【重试】画成白底墨色字，以令牌为准（V-10）。
- 金额取不到的「—」读「暂时取不到」（`state.value_missing.a11y`），隐藏金额的「****」读「金额已隐藏」，余额缺失后再隐藏不能还读「暂时取不到」；三个说明半屏关联标题、焦点移入、关闭后焦点回到触发的控件（V-3）。
- 禁用态（置灰的【提现】）按实色令牌实现，不靠降低透明度（V-11）。

## 7. 待定与不一致

- 已解决（`wallet.risk_paused.sub`、`wallet.estimate.progress_label`）：风控提示条第二行「浏览、购物照常。点这里查看说明或申诉」、WalletStates ④ 月份处「结算进度」标签为画板措辞，无字典键。
- 待上游（08 BR-TEXT-23 / 契约线）：提现冻结记录（withdraw_holds）引起的暂停用什么原因文案未写；risk_paused_reason 只是原因键，客户端据什么区分「可点进 RiskNotice」与「不可点」未定义。
- 已解决（契约线）：`wallet.help.*` 已在 08 表 C，`contracts/texts.default.json` 也已收录。
- 待上游（契约线）：「还差哪一步」要钱包进页就调 getWithdrawRules，并由它带下各项限制值（最低额、步长、单笔上限、当天和当月剩余次数）；现在只在点【提现】时调、返回里也没有这些值（D-11、X-6，负责人 2026-12-04 定；规划/04 §6.4 已标注，待平台仓承接）。契约补齐前这一行不能按设计显示。
