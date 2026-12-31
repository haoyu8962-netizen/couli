# 我的 Me（App 原生）

> 2026-12-18 起不做订单找回（[变更记录](../../docs/changes/20261218-不做订单找回改为订单帮助.md)）：「订单与钱包」去掉第四格「找回订单」，剩我的订单、提现记录、余额流水三格。iOS 已按此实现。

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 2026-11-20 运营位后台可配（[变更记录](../../docs/changes/20261120-运营位后台可配.md)，00 §8 第 ② 类）：「更多服务」一组改为后台下发（`page_key=me` 的 `more_services`，01 F-HOME-10，规则 08 BR-TEXT-28～30），「订单与钱包」「推广与邀请」两组仍由客户端固定；画板没有改，下发的格子沿用画板的宫格样式；任务 APP-20 / HM-16，验收 AC-S1-191～193
- 路由：`Me`（Tab「我的」，auth none，入口 in_app / push）；去哪：钱包与提现（第 2 批 [app-wallet.md](app-wallet.md)、[app-withdraw.md](app-withdraw.md)；2026-12-06 起余额卡右上角「钱包 ›」进 `Wallet`，宫格「提现记录」进 `WithdrawRecords`，D-21）、「还差哪一步」一行的入口（实名、收款账号、劳务协议、首页，D-11）、订单、`InviteShare`、`InviteBackfill`、`Favorites`、`ShareHub` / `Earnings`（公开版）、`Messages`、`Help`、`Settings`、联系客服（[app-contact-cs.md](app-contact-cs.md)）、`Login`
- 需求：01 §4.1「我的」、§4.2 `Me` 行；F-INV-02、F-INV-06、F-MSG-07、F-WDR-01（余额卡口径）；规则只引编号：BR-TEXT-01、BR-TEXT-10 细则「金额隐藏」、BR-INV-03 细则、BR-INV-07、BR-INV-18、BR-INV-19、BR-WDR-05 细则、BR-ID-02 细则、BR-ID-13 细则；验收：AC-S1-62、AC-S1-105、AC-S1-84、AC-S1-158、AC-S1-185；任务：APP-12、HM-08（深色 DS-02）
- 可参考的已合并页面：原生三端仓库派发前核对
- 是否资金或归属页面：否（只读显示余额摘要；提现在 `Withdraw`，见 [app-withdraw.md](app-withdraw.md)）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 已登录（内测版） | Me.dc.html（cb1e37f3d2e8） | 已登录、内测包 | getMe · 200 · example（balance、invite_code、inviter_bound） |
| 已登录（公开版） | MeEarningsEntry.dc.html（662059c61e1a） | 公开版：宫格多「分享赚」「收益看板」 | 同上；宫格显隐见 §5 |
| 游客 | MeGuest.dc.html（38d4c976259a） | 未登录 | 不调 getMe；只有帮助中心、设置（BR-ID-02 细则） |
| 金额已隐藏 + 通知引导条 | MeHidden.dc.html（e4edf3eb12d7） | 本机偏好隐藏金额；通知权限被拒后（BR-ID-13 细则） | 本地：金额隐藏偏好、系统通知权限状态；getNotificationSettings · service_push |
| 可补填邀请码 | MeInviteBackfill-v2.dc.html（962f44f4e25c） | `invite_backfill` 表示仍可补填（BR-INV-07） | getMe · invite_backfill；截止时刻只用于判断提示条显隐，不显示 |
| 补填成功回到本页 | MeInviteBound.dc.html（33a5399ae913） | 从 `InviteBackfill` 绑定成功返回 | bindInviter · 200 后重取 getMe；顶部轻提示 |
| 未满 18 周岁 | MeMinor.dc.html（6da6a98be930） | 不能邀请（BR-INV-19） | getMe · invite_code=null（见 §7） |
| 余额卡【提现】其他状态 | MeStates.dc.html（0fe70670157d） | 待抵扣、提现关闭、风控冻结 | getMe · balance、risk；提现关闭的判定同 [app-wallet.md](app-wallet.md)；冻结时【提现】不置灰，点了留在本页轻提示 30303.account_frozen |
| 深色 | MeDark.dc.html（4f4f1c1064b1） | 系统深色（00 D35） | 同已登录 |
| 加载失败 / 断网 | StateLoadFailed.dc.html（51a3fe3f7729）、StateNetworkError.dc.html（e8acc440f144） | getMe 失败 / 无网络 | 50001、5xxxx；本地断网 |
| 已登录（二次改进：余额卡「钱包 ›」、宫格「提现记录」） | 改进稿 `pages/me` · `default`、`public`、`hidden`、`backfill`、`bound`、`minor-user`、`guest`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | 同上各行；余额卡与钱包主卡是同一个组件、同一份数据（D-21，负责人 2026-12-04 定） | getMe；预估三行与钱包预估卡同一份数据 |
| 还差哪一步（D-11） | 改进稿 `pages/me` · `need-real`、`need-payee`、`cnt-day`（同上） | 可提现余额 > 0 而规则接口给出拦住的原因时，【提现】下面一行只写第一个原因，能办的带入口；余额为 0、风控冻结时不出（负责人 2026-12-04 定） | getWithdrawRules（进页就调，待上游，见第 4 节） |
| 不能提现（定稿原有，二次改进重画） | 改进稿 `pages/me` · `neg`、`neg-real`、`off`、`risk`、`risk-tap`（同上） | 有待抵扣（即使同时缺实名，也只写待抵扣）、提现关闭：【提现】置灰加一句；风控冻结：不置灰、不加提示条，点了留在本页出一句轻提示（负责人 2026-10-06 定） | getMe · balance、risk；同钱包 |
| 金额取不到 | 改进稿 `pages/me` · `miss-one`、`miss-bal`、`miss-est`（同上） | 单个预估金额缺失；可提现余额缺失；**预估收益一块全部取不到**（预估收益、其中已收货两个金额都没返回） | getMe（BR-TEXT-10 细则「金额缺失」） |
| 去别的页 | 改进稿 `pages/me` · `to-wallet`、`to-auth`（同上） | 点「钱包 ›」、点「授权管理」；返回回到「我的」、滚动位置不变 | — |
| 加载中、加载失败、没有网络 | 改进稿 `pages/me` · `loading`、`failed`、`offline`（同上） | 首次加载；getMe 失败；断网且没有缓存 | 本地 |

## 2. 组件

| 区域 | 组件（03 §10.2） | 数据 | 交互 |
| --- | --- | --- | --- |
| 身份卡 | 昵称 + 默认头像、我的邀请码（复制）、「邀请人：已绑定 / 未绑定」 | nickname、invite_code、inviter_bound | 复制邀请码轻提示，复制按钮点击区 44×44；不显示等级（BR-INV-18） |
| 可提现余额卡 | 狸橙实底主卡 + 【提现】+ 小眼睛 | balance.*（口径 BR-TEXT-01） | 金额隐藏只改本机显示（BR-TEXT-10 细则）。2026-12-06 起（App 界面二次改进稿）：和钱包主卡是同一个组件、同一份数据，两页对能不能提的说法一致；右上角加文字入口「钱包 ›」进 `Wallet`，不做整卡可点（D-21）；下面三行仍是预估收益、其中已收货、最早预计几月结算，不显示冻结中、已提现（定稿原样） |
| 「还差哪一步」一行（2026-12-06，D-11） | 【提现】下面一行原因句 + 可选入口 | getWithdrawRules 的 block_code 与限制值（待上游） | 只写第一个拦住的原因，办完一步换下一步；能办的带入口（实名、收款账号、姓名不一致、劳务协议、先有自购订单），次数用完等只写原因；【提现】照常可点，进提现页是同一句、同一入口；余额为 0、风控冻结、游客不出；有待抵扣时只写待抵扣那一句，不被别的原因顶掉。句子、入口与顺序只按 BR-TEXT-14 表 C `withdraw.go_*` 一行和 BR-WDR-03，与钱包同一判断 |
| 预估收益一块（金额取不到） | 余额卡下半部单独一块 | 预估收益、其中已收货 | 只缺一个时那一格写「—」；两个都没返回时这一块换成整块出错加【重试】，只重取预估，可提现余额与【提现】照常、不置灰；可提现余额缺失时余额那一块整块出错、【提现】置灰，预估照常（BR-TEXT-10 细则「金额缺失」）；隐藏金额时一律 ****；等待中的状态和钱包预估卡共用 |
| 补填提示条 | 提示条 +「去填写」 | invite_backfill | 进 `InviteBackfill`（「我的」来源） |
| 通知引导条 | 提示条 + 去设置 | 系统权限、service_push | 只在被拒后出现（BR-ID-13 细则）；样式照定稿 `MeHidden` 的中性样式（浅灰底、正文色字、灰色图标，「去开启」用强调色带下划线），不用提醒黄底；【去开启】与关闭按钮的点击区各 44×44、互不重叠（二次改进稿，Gemini 第 1 轮后恢复定稿样式） |
| 分组宫格 | 订单与钱包 / 推广与邀请 / 更多服务 | 前两组客户端固定；「更多服务」读 getPage(`me`) 的 `more_services`（图标、名称、顺序、徽标无 / 红点 / 最多 2 字、跳转、起止时间），拉取失败或为空回落内置默认格子（iOS 系统线性图标）（2026-11-20，BR-TEXT-28～30） | 按路由跳转，跳转目标不合本端路由表或 `bridge_origins` 的格子不显示（BR-TEXT-30）；授权状态摘要不放本页（06 第 9 项）。2026-12-06 起「订单与钱包」四格依次为我的订单、提现记录、余额流水、找回订单，原第 2 格「钱包」改作余额卡上的入口（D-21，负责人 2026-12-04 定，`docs/changes/20261206-App界面二次改进稿回写.md`） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 通知引导条 | BR-TEXT-14 表 D `perm.push.guide_bar` |
| 小眼睛 | 表 C `amount_mask.show` / `.hide` |
| 补填成功轻提示 | 表 C `invite.bound_toast` |
| 提现置灰说明 | 表 A `error.30302`、`error.30306`；表 B `error.30303.account_frozen` |
| 余额卡标签 | BR-TEXT-01 术语 |
| 游客卡、补填提示条 | BR-TEXT-14 表 C `me.guest.*`、`me.backfill.hint` / `.go`（原写「08 无键，用画板文案」，08 第 3 批已登记，2026-12-06 摘要同步） |
| 宫格分组与格名、余额卡「钱包 ›」 | BR-TEXT-14 表 C `me.group.*`、`me.grid.orders` / `.withdraw_records` / `.ledger` / `.find_order` 等、`me.balance.wallet_entry`（箭头是图标，不进文案）；`me.grid.wallet` 保留不用（2026-12-06，D-21） |
| 「还差哪一步」一行 | 原因句取表 A、表 B 的原文（如 `error.30304`、`error.30305`、`error.30303.daily_count`）；入口 `withdraw.go_real_name`、`withdraw.go_payout_account`、`withdraw.go_labor_agreement`、`withdraw.go_rules`，借用 `favorites.go_home`（30303.self_purchase_required 后）与 BR-TEXT-08 的【修改收款账号】（30307 后）（BR-TEXT-14 表 C `withdraw.go_*` 一行，2026-12-06，D-11） |
| 风控冻结时点【提现】 | 表 B `error.30303.account_frozen`，只出轻提示，这里不带【联系客服】 |
| 金额取不到 | 金额位「—」，读屏 `state.value_missing.a11y`；整块出错 `state.load_failed.title` / `.desc` + `state.retry`，按钮等待时 `state.loading`（BR-TEXT-10 细则「金额缺失」） |
| 加载中、加载失败、没有网络 | `state.loading`（骨架读屏）；`state.load_failed.title` / `.desc` + `state.retry`；`net.unavailable` / `net.unavailable.desc` + `state.retry`（BR-TEXT-14 表 C 通用状态键） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getMe（getConfig 启动时已取：宫格开关、邀请配置） | 进入、回前台、从子页返回 | 10001（会话失效转游客态）、50001 |
| getPage（`page_key=me`，2026-11-20） | 进入、下拉；有缓存先显示缓存 | 失败或空数组：「更多服务」回落内置默认格子，不提示错误 |
| getNotificationSettings | 已登录，判断出不出开启通知的引导时（BR-ID-13 细则「通知权限的申请时机」） | 10001 |
| getWithdrawRules（2026-12-06，D-11；「我的」进页就调、并带下各项限制值，**待上游（契约线）承接**，见 `规划/04` §6.4 已有标注；现在只在点【提现】时调） | 已登录且可提现余额 > 0 时进入、回前台、从子页返回 | 无业务码；block_code 按 BR-WDR-03，「还差哪一步」只取第一个 |

## 5. 权限点与开关

（2026-12-06 补本节，内容取二次改进稿 `pages/me` 的能力前提；开关的取值只在 08 与 04 §10）

- 「分享赚」「收益看板」：公开版、对应开关打开才出现（见第 6 节）；「更多服务」的格子由后台下发。
- 「有邀请码？可以补填」：getMe 的 `invite_backfill` 表示仍可补填才出现（BR-INV-07）；通知引导条按 BR-ID-13 细则。
- 点进「授权管理」后的【去授权】：淘宝、拼多多授权要等 `规划/09` CAP-TB-05、CAP-PDD-05 实测通过才对用户开放（状态以 09 为准，不写成已有能力；BR-ID-17），鸿蒙上的淘宝授权另受 06 Q-G11 影响。
- 余额卡「最早预计 x 月结算」：只在该平台入账开关打开且有符合条件的已收货订单时显示（BR-FUND-04、BR-FUND-18）；内测期各平台入账开关默认关闭，这一行不出现，稿上画的是开关开启后的样子。
- 从这里进余额流水看到的「好友推广奖励」一行：间推开关打开后才有，默认关闭（BR-INV-12）。
- 「还差哪一步」：依赖提现规则接口进页即调并带下限制值（第 4 节，待上游）。

## 6. 稿上没画、实现要做的

金额隐藏后读屏播报「金额已隐藏」类提示；轻提示播报顺序；大字号与窄屏下宫格换行；深色下余额卡按令牌不变（review-me README §4 第 23 条）。开关：公开版宫格「分享赚」随分享在公开版显示（TRADE-21）；「收益看板」受 `features.earnings.dashboard.visible`；收藏夹格不做开关隐藏（F-PROD-12）。画板上的昵称、邀请码、金额与「最早预计 10 月结算」均为样例（同第 2 批 Wallet）。

二次改进稿（2026-12-06 回写）另要做、要验的：

- 余额卡与钱包主卡用同一个组件、取同一份数据，「还差哪一步」与钱包同一判断；预估一块重试的等待状态和钱包预估卡共用，结果回来只重画当时在最上面的那一页，重试没成功保持出错。
- 从「我的」进钱包、授权管理等子页再返回，回到「我的」且滚动位置不变；提现提交中离开去了别的页，迟到的结果不弹掉当时最上面的那一页。
- 橙色余额卡里的【提现】和取不到数时的局部【重试】按令牌 `button.inverse` 实现（改进稿局部【重试】画成白底墨色字，以令牌为准；`gaps.md` V-10）。
- 风控冻结时点【提现】的那一句轻提示出在屏幕下半部（和钱包同一个位置），出现时不得盖住入口卡的字（`gaps.md` V-2，真机验收）。
- 默认头像图设计还没交付，稿上用系统人像符号占位。

## 7. 待定与不一致

- getMe 只用 `invite_code=null` 表示不能邀请，不区分未成年（`MeMinor`：隐藏邀请码与「推广与邀请」组）与其他暂不可邀请（`InviteShareUnavailable-v2` 仍从宫格进入）；契约已加 `invite_blocked_reason`（self_minor / unavailable，CT-26a，2026-10-22），服务端还没返回；返回 `self_minor` 时隐藏整组。
- 已解决（01 §4.1 已改，2026-10-21）：01 §4.1「我的」行原写「淘宝 / 拼多多授权状态」，已被 §4.2 `Me` 行（06 第 9 项）取代。
- 「更多服务」改读下发（2026-11-20）：`icon_grid` 已随 CT-27 定稿（2026-11-22）：4 列、1–12 条、徽标 none / dot / text；游客态是否也显示下发的「更多服务」格子（现画板游客只有帮助中心与设置）待上游，定之前游客态不显示下发格子。
- 游客卡、宫格与补填提示条的文案 08 无键，待上游（BR-TEXT-14 补键）；契约 `texts.default.json` 尚无 `invite.bound_toast`，待契约线同步。（2026-12-06 核对：前半句已由 08 BR-TEXT-14 表 C `me.guest.*`、`me.group.*`、`me.grid.*`、`me.backfill.*` 解决；2026-12-22 再核：契约已收录 `invite.bound_toast`，D-21 两个新键仍未收录）
- 已定（2026-12-06 回写，App 界面二次改进稿，`docs/changes/20261206-App界面二次改进稿回写.md`）：D-21（负责人 2026-12-04 定）余额卡加「钱包 ›」、宫格第 2 格换成「提现记录」；D-11（负责人 2026-12-04 定）【提现】下面加「还差哪一步」一行。风控冻结时【提现】不置灰、不加提示条、点了只出一句轻提示（负责人 2026-10-06 定）照旧。
- 待上游（契约线）承接（D-11、`gaps.md` X-6）：「还差哪一步」要「我的」进页就调提现规则接口，并要接口带下最低额等各项限制值；现在接口只在点【提现】时调、也不带这些值（`规划/04` §6.4 `GET /v1/withdrawals/rules` 行已标注）。承接前这一行不能完整实现。
