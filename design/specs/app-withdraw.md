# 提现申请 Withdraw（App 原生）

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 2026-11-14 同步：用户提现不再要二次验证（负责人 2026-11-14 当面决定，编排裁定 D10-1665，`docs/changes/20261114-提现免二次验证.md`；规则 BR-WDR-01、BR-ID-08）。本页点【提交】不再弹 `StepUpSheet`、请求不带 `X-Step-Up-Token`；下文二次验证相关的画板、文案键与接口改为本页不用。收款账号变更、换手机号、注销的二次验证不变。定稿画板的登记（design/README.md）是历史记录，不改。
- 2026-12-06 同步：App 界面二次改进稿（画板 `pages/withdraw`，在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；24 张画板负责人 2026-12-04 至 12-06 定稿，`docs/changes/20261206-App界面二次改进稿回写.md`）回写本页：收款账号挪到金额上面；进页就能判断的「现在不能提」原因统一放在余额卡下面，和本次金额有关的提示留在金额框下（X-14）；金额框下常驻限额说明、填的时候就标红（X-20，负责人 2026-12-05 定保留）；「提现已暂停」加【联系客服】、「需有近期自购订单」加【去首页逛逛】；不能提交时不显示时效说明两句（含收款账号取不到，N-1，负责人 2026-12-06 裁定）；提交中可以返回、提交成功后进提现记录并展开这一笔；补进页加载、取不到、断网、提交后被拒和待确认的几种回退。「预计到账」算不出来时这一行不出现、照常能提交（D-23，负责人 2026-12-04 定，照 BR-WDR-04 细则）。规则、文字、校验顺序仍照 08 和定稿。
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`Withdraw`（native，auth realname，入口 in_app / push，params 为空对象、传入参数丢弃并记 `route_params_dropped`，`agent_guide_account` fund）；从哪来：钱包【提现】、「我的」余额卡【提现】、提现记录空态【去提现】；去哪：按 block_code 去 `RealName` / `PayoutAccount` / `LaborAgreement` / 核实身份页（完成后回本页、保留金额、不自动提交），30303 self_purchase_required 的【去首页逛逛】进首页，30303 account_frozen 的【联系客服】去处同 BR-TEXT-05 action=CONTACT_CS；提交成功进 `WithdrawRecords`（带 withdrawal_id，这一笔自动展开）并刷新钱包，本页从页面栈换成提现记录，返回去向按来源（从钱包进的回钱包，从「我的」进的回「我的」；从提现记录空态进来的，那张空的提现记录也一起换掉，返回它下面那一页），页底「提现规则」进 `Help`
- 需求：01 F-WDR-03、F-WDR-04、F-WDR-09、F-WDR-15（微信零钱）；规则只引编号：BR-WDR-01、BR-WDR-02（收款账号取不到不写成未绑定）、BR-WDR-03（含细则 can_withdraw、max_withdrawable_fen）、BR-WDR-04 细则（金额输入、快捷金额档位、估算行）、BR-WDR-05 细则、BR-WDR-06（未成年额度）、BR-WDR-07 细则「前置步骤的回流」、BR-ID-08（提现不要二次验证，2026-11-14；原引其细则「绑定业务摘要」，提现一支已删去）、BR-ID-10 细则「敏感操作的幂等键」、BR-TEXT-07、BR-TEXT-10 细则「金额缺失」、BR-TEXT-14；验收：AC-WDR-03 / 04 / 09 / 15（同号）、10 AC-S2-20、AC-S2-26、AC-S2-27、AC-S2-53、AC-S2-62、AC-S2-80、AC-S2-81；任务：05 APP-09 / HM-08（微信零钱随 B2-14）
- 可参考的已合并页面：无（原生仓库不在本次核对范围；组件按 03 §10.2）
- 是否资金或归属页面：是（资金写操作：签名、幂等；2026-11-14 起不要二次验证）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 正常可提 | Withdraw.dc.html（a7c7c04fce29） | can_withdraw=true | getWithdrawRules · 200 · example；getPayoutAccount · 200 · alipay |
| 改金额后计算中、估算未返回 | WithdrawCalculating.dc.html（08af92b709af）、WithdrawEstimateFailed.dc.html（4bd11f47f2e3） | 金额变化后等新估算；估算失败或迟到被丢弃时隐藏估算行 | getWithdrawRules（amount_fen）；BR-WDR-04 细则「估算响应的归属」 |
| 预计到账说明 | WithdrawNoteNet.dc.html（329f5129c5d7） | 点「预计到账」说明 | 本地 |
| 未实名引导 | WithdrawRealName.dc.html（b99b6a040238） | block_code 30304 | getWithdrawRules |
| 时效说明与页内拦截一览（证据稿） | WithdrawPageStates.dc.html（5457d236a8ff） | 自动到账开关两态、微信零钱时效；30301～30309、10004、30303 各 reason | getWithdrawRules；createWithdrawal 对应码 |
| 二次验证（2026-11-14 起本页不用） | WithdrawStepUp-v2.dc.html（b02df3e6a052） | 不再出现：提现不要二次验证（BR-WDR-01）；原为「点【提交】，无有效 step_up_token」 | —（原为 sendSmsCode（step_up）→ stepUp（action=withdraw），step_up_action 已去掉 withdraw） |
| 提交中 | WithdrawSubmitting.dc.html（5dbce7267e85） | createWithdrawal 在途 | 本地 |
| 被安全校验拦下 | WithdrawBlocked.dc.html（c15aa9639eb0） | 44001 | createWithdrawal · 44001（见第 7 节） |
| 微信零钱 | WithdrawWechat.dc.html（3085b3f60b86） | 当前收款方式为微信零钱（通道开启后） | getPayoutAccount |
| 上一笔结果未知（待确认） | WithdrawPendingConfirm.dc.html（673477043d4b） | 提交结果未知，本机保留原幂等键 | 本地未决记录 |
| 放弃二次确认、放弃请求在途 | WithdrawAbandonConfirm.dc.html（7b6d3c50abc5）、WithdrawPendingBusy.dc.html（6efcfcfad96f） | 点放弃；abandon 请求在途 | 本地 |
| 放弃后仍未决 | WithdrawPendingStill.dc.html（0b062a0c0884） | abandon 返回 40901 | abandonIdempotencyKey · 40901 |
| 已放弃、放弃时上一笔已受理 | WithdrawAbandoned.dc.html（19873fa79463）、WithdrawAbandonCompleted-v2.dc.html（ec2d4b5aa0ea） | outcome=abandoned；outcome=completed（进该单详情） | abandonIdempotencyKey · 200 · abandoned / completed |
| 深色 | WithdrawDark.dc.html（6e66734e1a2a）；WithdrawStepUpDark.dc.html（162f27c819b2）2026-11-14 起本页不用 | 系统深色（00 D35） | 同正常 |
| 正常可提（改进稿版式） | 改进稿 `withdraw` · `default`、`blank`、`chip`、`all`、`est-tax`、`sla-auto`、`wechat`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 能提现。从上到下：余额卡（可提现余额、剩余次数）、收款账号、提现金额、时效说明、【提交】；金额框下常驻限额说明；金额空着时【提交】置灰、不标红；点了的快捷档位有选中的样子；要代扣个税时预计到账用整句 | getWithdrawRules；getPayoutAccount |
| 进页加载、整页取不到 | 改进稿 `withdraw` · `loading`、`failed`、`offline` | 余额、收款账号、提现规则都在取：骨架、【提交】置灰；规则取不到：整页加载失败加【重试】，表单和【提交】都不出；没有网络又没有旧数据（含从钱包有旧数据时进来）：整页断网态加【重试】，点了先出骨架，拿到新结果才算恢复 | getWithdrawRules 失败、断网 |
| 局部取不到 | 改进稿 `withdraw` · `payee-fail`、`bal-miss` | 收款账号那一格换成加载失败加【重试】，不写成未绑定（BR-WDR-02），【提交】置灰；可提现余额取不到时余额卡换成加载失败加【重试】，不写成 ¥0（BR-TEXT-10 细则「金额缺失」），金额框、【全部提现】、【提交】置灰，快捷金额和本次上限不出 | getPayoutAccount 失败；getWithdrawRules 余额缺失 |
| 填金额时就标红 | 改进稿 `withdraw` · `err-min`、`err-step`、`err-max`、`err-bal`、`wechat-max` | 按规则接口下发的限制值在输入时判断；几种同时不对只写第一种，顺序和服务端一样（BR-WDR-03 ⑨ ⑩）；【提交】置灰；超过微信零钱上限时可点上面的收款账号一行去换 | getWithdrawRules 限制值（待上游，见第 7 节） |
| 提交后才出的金额原因 | 改进稿 `withdraw` · `err-net` | 只有服务端算得出的原因（税费后到账过低等），写在金额框下同一位置，已填金额保留 | createWithdrawal · 30303 |
| 提交后被拒、和金额无关 | 改进稿 `withdraw` · `err-payee`、`err-day` | 停在本页期间收款账号当天不能再收、或别处先提了一笔把当天次数用完：按服务端最新数据重画成「现在不能提」，原因出在余额卡下面，改金额解除不了；钱包、「我的」【提现】下面是同一句 | createWithdrawal · 30303 payee_daily_count / payee_daily_users / daily_count |
| 现在不能提（余额卡下面一行） | 改进稿 `withdraw` · `need-real`、`real-done`、`need-payee`、`need-name`、`need-labor`、`minor`、`minor-left`、`cnt-day`、`cnt-month`、`payee-limit`、`self-buy`、`risk`、`neg`、`off`、`empty`、`below-min` | 进页就能判断的原因写在余额卡下面，原因句下给去处；本次上限不到最低额也是不能提现（BR-WDR-03 细则）；不能提时不给快捷金额；办完前置步骤回来提示消失、不自动提交 | getWithdrawRules · block_code / block_reason |
| 提交中、提交成功 | 改进稿 `withdraw` · `submitting`、`submitting-back`、`submitting-reenter`、`submitted` | 提交中可以返回、请求不取消；在途的一笔记在共享的账户状态里，再进本页看到的还是这一笔、发不了第二笔；结果到达时用户已离开本页的，不弹页面、不出提示，只按新数据重画最上面那一页；成功后进提现记录并展开这一笔 | createWithdrawal |
| 待确认的回退 | 改进稿 `withdraw` · `pend-new` 至 `pend-done-rejected`、`abandon-confirm` | 定稿原有几种之外补：确认又没有结果、按原内容确认不了、放弃又没有结果、放弃时发现原结果是被拒；确认和放弃的等待态也记在共享状态里，离开再进来仍是等待态 | createWithdrawal（原键）；abandonIdempotencyKey |

画板上的金额、次数、收款账号（只用脱敏写法）均为样例。改进稿上的最低额、步长、各项上限与未成年额度是按 08 默认值画的样例，实现时只取规则接口下发的值，不写死。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 页头 | 余额行 + 剩余次数 | withdrawable_fen、daily_remaining、monthly_remaining | —；余额取不到时这一块换成加载失败加【重试】（2026-12-06 改进稿 `bal-miss`）；本页不受「隐藏金额」影响 |
| 「现在不能提」一行（2026-12-06 改进稿，X-14） | 余额卡下面的原因句 + 去处按钮，和钱包、「我的」【提现】下面「还差哪一步」是同一个凑狸业务组件 | can_withdraw、block_code、block_reason | 进页就能判断的原因都放这里，一次只写第一个拦住的原因；有待抵扣又还差别的时，先写待抵扣再写原因；去处按钮见第 3 节；能提现时不出 |
| 收款账号行（2026-12-06 起排在金额上面） | 只写文字（支付宝 / 微信官方图标未入库） | payout_method、masked_account | 点行进 `PayoutAccount`；取不到时换成加载失败加【重试】，不写成未绑定，【提交】置灰 |
| 金额输入 | 金额框 +【全部提现】+ 快捷档位 + 常驻限额说明（2026-12-06） | max_withdrawable_fen、quick_amounts_fen；限制值（最低额、步长、单笔上限、按收款方式上限，待上游） | 【全部提现】填服务端上限，和「本次最多可提」是同一个数；档位只显示下发值里不超过本次上限的，不能提时不给，点了有选中的样子；输入时按限制值即时标红，只写第一种不对，顺序同 BR-WDR-03 ⑨ ⑩，金额空着不标红；提交后才知道的金额原因也写在金额框下同一位置；没实名时金额框锁住（照定稿 WithdrawRealName），其他不能提的原因下金额框不锁 |
| 估算行 | 单行（「计算中…」/ 隐藏） | est_fee_fen、est_tax_fen、est_net_fen | 只显示与账号、页面实例、请求序号、金额都对得上的最新一次；估算取不到时整行不出、【提交】照常可点（BR-WDR-04 细则，D-23）；建单时税额随单固化，待确认后再确认建出的记录也和提交前看到的一致 |
| 时效句 + 「提交后不能自行撤销…」一句 | 只写文字 | 时效句按自动到账总开关二选一（BR-TEXT-07），微信零钱换成确认收款的说明 | 只在能提现时显示；不能提现（含本次上限不到最低额）、余额取不到、收款账号取不到时两句都不出（2026-12-06，改进稿 `changes` 第 1 行，N-1） |
| 提交 | 主按钮（2026-11-14 起不弹 `StepUpSheet`） | Idempotency-Key（不带 X-Step-Up-Token） | 结果未知时不换键，进待确认（BR-ID-10 细则）；提交中锁住金额、快捷档位、【全部提现】和收款账号行，允许返回、不取消请求，在途的一笔只记一份，再进本页仍是同一笔（2026-12-06，BR-WDR-07） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 页头、上限、全部提现、估算、计算中、规则入口 | `withdraw.balance_line`、`withdraw.remaining_counts`、`withdraw.max_line`、`withdraw.all`、`withdraw.estimate` / `.estimate.net_only`、`withdraw.estimate.calculating`、`withdraw.rules_link`（`help_links.withdraw_rules`） |
| 时效句 | `config.texts` 的 `withdraw.sla_text` / `withdraw.sla_text_auto`（BR-TEXT-07） |
| 拦截与金额提示 | `error.30301`～`error.30309`、`error.30303.<reason>`、`error.10004`、`error.10005` |
| 金额框下常驻限额说明（2026-12-06，X-20） | `withdraw.max_line`、`error.30303.below_min`、`withdraw.method_max_line.wechat` 排在同一行、用「 · 」隔开；本次上限是 0 时只出 `error.30303.below_min`；排法与取值规则见 BR-TEXT-14 表 B `30303.below_min` 一行 |
| 「现在不能提」的去处按钮（2026-12-06） | 原因句仍取表 A、表 B 原文；30304 配 `withdraw.go_real_name`（D-11 新键），30305、10004（labor_agreement）、30309 配 `withdraw.go_payout_account` / `.go_labor_agreement` / `.go_rules`；`error.30303.account_frozen` 后带【联系客服】（字与去处同 BR-TEXT-05 action=CONTACT_CS）；`error.30303.self_purchase_required` 后带 `favorites.go_home`；`error.30307` 后第二行带【修改收款账号】（BR-TEXT-08 入口词）；都见 BR-TEXT-14 表 C `withdraw.go_*` 一行 |
| 提交中（2026-12-06） | `withdraw.submitting` |
| 取不到、断网（2026-12-06） | 局部与整页加载失败 `state.load_failed.title` / `.desc` + `state.retry`；没有旧数据的断网 `net.unavailable` / `.desc` + `state.retry`；骨架读屏 `state.loading` |
| 二次验证（2026-11-14 起本页不用） | —（原为标题 `error.10003`、倒计时 `login.code.countdown`、`error.20002` / `20003`；这些键仍用于收款账号变更、换手机号与注销的二次验证） |
| 被拦下 | `error.44001`（`risk_msg.<code>`）、`withdraw.risk_blocked.desc`、`cs.appeal_entry` |
| 待确认一族 | `pending_confirm.title`、`pending_confirm.withdraw.*`、`pending_confirm.abandon.*`、`.abandoned`、`.abandon_busy`、`.already_done`、`.retry_later`、`.cannot_confirm`、`error.20903` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getWithdrawRules | 每次进页、从前置页回来、金额变化 | 无业务码；block_code 按 BR-WDR-03；常驻限额说明与输入时标红要它带下各项限制值，待上游（契约线）承接（见第 7 节，规划/04 §6.4 已标注） |
| getPayoutAccount | 进页 | 30304 |
| sendSmsCode / stepUp | 2026-11-14 起本页不调（提现不要二次验证；原为二次验证时调） | — |
| createWithdrawal | 【提交】、待确认时【确认】（原键重发） | 10004、10005、20903、30301～30307、30309、10405、10010（2026-11-14 起不再有 10003） |
| abandonIdempotencyKey | 待确认时放弃（action=withdraw） | 20001、40901、10405 |

## 5. 权限点与开关

`withdraw.enabled`（30306）；`withdraw.auto_payout.enabled` 决定时效句二选一；微信零钱随 `payout.channel_enabled.wechat` 与收款方式开放（BR-WDR-33）。

2026-12-06 改进稿各状态的前提（画板「前提」一栏）：微信零钱一组与 `wechat-max` 要 `withdraw.payout_methods` 含微信且 `payout.channel_enabled.wechat` 打开，两项默认都关，微信转账能力 09 CAP-X-15 未验证，不写成对用户的承诺；`self-buy` 要 `withdraw.self_purchase_90d.enabled` 打开，默认关闭（BR-WDR-04）；`est-tax` 只在这笔要代扣个税时出现；`sla-auto` 只在打开自动打款后出现；填的时候标红与常驻限额说明依赖规则接口下发限制值，接口没有返回的那一项不出、不回落包内默认（BR-TEXT-14 表 B `30303.below_min`；契约缺口见第 7 节）。

## 6. 稿上没画、实现要做的

「手续费 / 税费」问号（01 Wallet 行，`wallet.help.fee_tax`）本批稿上未画；键盘弹起、窄屏、大字号与焦点（AdaptKeyboardWithdraw、AdaptNarrowWithdraw、AdaptLargeTextWithdraw、A11yFocusWithdraw 为既有证据稿；A11yFocusStepUp、AdaptShortStepUp 是提现二次验证的证据稿，2026-11-14 起提现不要二次验证，本页不再用）。

2026-12-06 改进稿转开发验收（不改画板，开发验收时逐条验，见 `docs/changes/20261206-App界面二次改进稿回写.md`）：
- 待确认一族（`pend-*`）的轻提示出现时不得遮住页面第一行的关键信息（金额、状态字），按各端安全区落位后真机验（改进稿 V-2）。
- 金额填错时的提示要关联到金额框并暴露无效状态，金额单位能读出来，不能只靠红边；预计到账说明、安全校验与放弃确认这些弹层关联标题、焦点移入、关闭后焦点回到触发的控件（V-3）。
- 数字键盘「完成」、键盘避让（贴底【提交】跟着上移）、返回手势、窄屏与大字号，三端真机走一遍提现路（V-4）。
- 禁用态按实色令牌实现，不靠降低透明度（V-11）。

## 7. 待定与不一致

- 待上游（契约线）：createWithdrawal 的 x-error-codes 没有 44001（BR-WDR-03 ③a，WithdrawBlocked 画的就是它）；getWithdrawRules 没有最低额、步长、单笔上限、按收款方式上限等限制值（BR-WDR-03 末句），页内提示的变量从哪取未定；（原有一项「stepUp 请求没有绑定业务摘要字段，二次验证标题下的『提现 ¥10 · 收款账号…』依赖它」随 2026-11-14 提现免二次验证不再适用，删去）；旧号加验码（BR-WDR-03 ③b）已定为 10010（CT-26c，2026-10-23；见 `app-withdraw-reverify.md`）。
- 待上游（08 BR-TEXT-14 补键）：「预计到账」说明正文、微信零钱单笔上限句、引导按钮【去绑定收款账号】【去签署劳务协议】【查看提现规则】为画板措辞；表 B 缺 `30303.payee_daily_count`。（2026-12-06 核对：这几项 08 已登记，分别是 `withdraw.net_note.*`、`withdraw.method_max_line.wechat`、`withdraw.go_*`、`30303.payee_daily_count`；【去实名认证】同日补 `withdraw.go_real_name`。）
- 2026-12-06 改进稿：「提交后不能自行撤销，如需撤销请联系客服」是定稿原有的句子（规则见 BR-WDR-10），08 BR-TEXT-14 里还没有键，待上游补键。
- 2026-12-06 改进稿：契约增项「提现规则接口带下各项限制值（最低额、步长、单笔上限、当天和当月剩余次数），钱包与『我的』进页就调」待上游（契约线）承接（D-11、X-6，负责人 2026-12-04 定；规划/04 §6.4 已标注）；和本节第一项「getWithdrawRules 没有限制值」是同一个缺口，本页常驻限额说明与输入时标红都依赖它。
- 已解决（契约线）：`withdraw.risk_blocked.desc`、`cs.appeal_entry`、`login.code.countdown` 已在 08，`contracts/texts.default.json` 也已收录（CT-16f，2026-10-22）。
