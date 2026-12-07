# 去购买（商品详情与各处商品卡上的购买链路，App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 改进稿（2026-12-06 回写，`docs/changes/20261206-App界面二次改进稿回写.md`）：App 界面二次改进稿 `buy-flow`（负责人 2026-12-04 拍板 D 编号各项，私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库）把定稿「去购买」35 张里的 30 张浅色状态放到 v3 详情上重出，并串成一条能从头点到尾的流程：除「正在确认授权结果」外每一步都能关，取消、关闭后都回到原来这件商品。定稿各层的文案不改；4 张深色稿这一轮不重出（版式同浅色，只换颜色取值），商品卡能力降级 1 张归商品卡组件。§1 状态表「画板文件」一栏写成「改进稿 `buy-flow` · `<状态 id>`」的都指这张画板
- 页面：不是独立路由，状态画在 `ProductDetail` 上，首页、搜索、热销榜、AI、识别卡上的购买共用；授权半屏与下单须知另见 [app-auth-sheet.md](app-auth-sheet.md)、[app-jump-tip.md](app-jump-tip.md)；登录成功后直接继续购买、不插页（00 D36 ②）
- 需求：01 F-LINK-01、F-LINK-03～07、F-PROD-07；规则只引编号：BR-PRICE-08、BR-PRICE-13、BR-PRICE-14、BR-PRICE-21（进店）、BR-ATTR-10、BR-ATTR-17、BR-ATTR-21、BR-ATTR-27、BR-ID-17～19、BR-ID-24；验收：AC-LINK-xx（同号规则）；任务：05 APP-06 / HM-05
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：是（open 决定 link 与归属；价格、返利以复核为准）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 整条流程 | 改进稿 `buy-flow` · `flow`、`away`（已离开，示意） | 点购买后按没授权的情况走：授权说明 → 去授权 → 确认授权结果 → 下单须知 → 正在打开 → 离开 → 回来 | 各步见下面各行；离开后的平台页面不画 |
| 授权说明 / 去授权 | 见 [app-auth-sheet.md](app-auth-sheet.md)；改进稿 `buy-flow` · `auth`、`auth-expired`、`auth-away`（示意） | openLink 返回 30101 / 30102 / 30111 | 同 AuthSheet 规格 |
| 正在确认授权结果 | ProductAuthConfirming.dc.html（a1020885bf52）；改进稿 `buy-flow` · `confirming` | 授权回来到继续购买之间 | bindUnion；失败或超时按授权失败处理 |
| 关闭授权说明后 / 授权未完成 | ProductAuthDeclined-v2.dc.html（44efd3c8e9e2）、ProductAuthFailed-v2.dc.html（cca74066d409）；改进稿 `buy-flow` · `declined`、`auth-failed` | 关闭半屏 / 授权失败 | 本地；【仍去购买（无返利）】【重试】，加第三个出口【先不买了】（表 C `buy.not_now`；负责人 2026-12-04 定，D-09）（由商品详情【进店】拉起时不适用：只给【重试】，08 BR-ID-18 例外，2026-11-05） |
| 自动弹出到上限 / 购买后再点进店 | 改进稿 `buy-flow` · `auth-third`、`auth-then-shop` | 同一平台本次使用里授权说明的自动弹出已到 BR-ID-18 的上限（点购买和点【进店】合起来算）仍没授权 | 本地计数（BR-ID-18）；直接出「未授权将无法获得返利」的三个出口，【重试】仍可打开授权说明；关掉提示、点【先不买了】都不改变没授权的状态 |
| 淘宝暂时无法下单 | ProductAuthUnavailable-v2.dc.html（92cdc539eedf）；改进稿 `buy-flow` · `auth-unavailable` | 站长授权失效期间；按平台记在本次使用里，【进店】【分享赚】读同一份 | 30101 / 30102 `reason=auth_unavailable`（表 B，BR-ID-24）；进店出同一句与【知道了】，分享页见 [app-product-share.md](app-product-share.md) |
| 返利已停用 | ProductAuthBlocked.dc.html（cd5ad71cbc94）；改进稿 `buy-flow` · `auth-blocked` | 30153；30103、30151 同版式 | 30153、30103、30151；加第三个出口【先不买了】（D-09） |
| 返利已停用 · 再点进店 / 分享赚 | 改进稿 `buy-flow` · `blocked-then-shop`、`blocked-then-share` | 在「返利已停用」点【先不买了】后再点【进店】或底栏【分享赚】 | 停用按平台记在本次使用里，购买、进店、分享三个入口读同一份（BR-ID-17）：进店只给【联系客服】（BR-ID-18 进店例外）；分享页生成不了分享链接（BR-ATTR-10），写表 A 30153，给【联系客服】与【返回商品】（`btn.back_to_product`），不放【仍去购买（无返利）】（X-12） |
| 正在打开 / 超时 | ProductBuyOpening-v2.dc.html（64e8cf6dd500）、ProductBuyTimeout-v2.dc.html（5c4fe5dfdca1）；改进稿 `buy-flow` · `opening`、`timeout` | open 在途 / 超时 | openLink · OpenLinkUnchanged；本地超时 |
| 复核失败但有缓存 | ProductRequoteCached.dc.html（ba308dc924b7）；改进稿 `buy-flow` · `cached`、`cached-tip`、`cached-tip-go` | requote_failed（BR-PRICE-13）；下单须知没读过时先出须知，提示留到真正打开时随「正在打开」一起出 | openLink · 200 |
| 价格无法确认 | ProductPriceUnconfirmed.dc.html（e27ba95f178e）；改进稿 `buy-flow` · `unconfirmed` | 复核失败且无缓存 | 50303 |
| 维护中 | ProductConvertPaused-v2.dc.html（4145480f4e26）；改进稿 `buy-flow` · `paused` | 转链暂停 | 50301；维护期间点【进店】只出同一句提示，不转链、不外跳 |
| 商品已下架 | ProductOffShelf-v3.dc.html（c752573c3a8b）；深色 ProductOffShelfDark.dc.html（8ceedbd9049e）；改进稿 `buy-flow` · `offshelf`、`offshelf-similar` | open 复核为下架 | 30141；列表卡、AI 卡写法在同一画板说明；【搜相似商品】进搜索结果（平台同原商品、搜索词取标题、去掉原商品），返回回到下架详情 |
| 外跳降级 | ProductJumpNotInstalled-v2（b7eea1508e00）、ProductJumpBrowser-v2（b91e4b0fde5a）、ProductJumpHarmonyH5-v2（1ce1b25d4030）、ProductJumpSdkFailed-v2（ddcffb6ef296）、ProductJumpUnsupported-v2（b814a5de2cce）；改进稿 `buy-flow` · `noapp`、`noapp-nocode`、`browser`、`h5`、`sdk-failed`、`unsupported` | 未装淘宝 / 京东、鸿蒙降级网页、SDK 打不开、本设备不支持 | `contracts/apps.json` 降级链（F-LINK-06）；本地；降级路径取消后再买仍走同一条路（BR-ATTR-27） |
| 没装淘宝 · 复制淘口令 | 改进稿 `buy-flow` · `noapp`、`noapp-nocode` | 没装淘宝；拿得到淘口令时主按钮换成【复制淘口令】，拿不到时只留安装提示、没有按钮 | BR-ATTR-27 淘宝行；点了直接复制，不出下单须知、不计入已读（BR-ATTR-21 细则，负责人 2026-12-04 定，D-20） |
| 进店遇到未安装与降级 | 改进稿 `buy-flow` · `noapp-shop`、`browser-shop`；`h5`、`unsupported` 里店铺块不出【进店】 | 没装淘宝 / 京东时点店铺块【进店】；鸿蒙走网页、本设备不支持 | 进店和购买读同一份安装情况与外跳路径，写法只引 BR-ATTR-27 细则「进店在未安装与降级时」、BR-PRICE-21 细则「进店」（负责人 2026-12-04 定，X-11）；进店不出下单须知、不显示返利金额 |
| 待跟单卡 ×3 | ProductPendingTrack-v2（0a2124cc412e）、ProductPendingTrackDecided-v2（a0c44284f7cb）、ProductPendingTrackClaim（69b3b4be5b0e）；改进稿 `buy-flow` · `pending`、`notify-ask`、`pending-decided`、`pending-decided-no`、`pending-claim` | 外跳回来；通知权限未定 / 已定；满条件出「未跟单？去找回」 | listPendingTracks（`show_claim_entry`，BR-ATTR-21 ②③）；dismissPendingTrack；【开启通知】拉起系统询问，选允许或不允许后这一行都不再出现（01 F-MSG-07） |
| 价格变动确认 / 取消 | ProductPriceChanged-v2（f36a5de1ea82）、ProductPriceChangedCancelled-v2（958ad0570495）；深色 ProductPriceChangedDark（3bc9d9a530cb）；改进稿 `buy-flow` · `price`、`price-updated`、`price-continued` | 复核价差达阈值 | openLink · OpenLinkPriceChanged；继续或取消，页面价格与按钮上的预估返都换成新报价，继续后再取消也不退回旧价（BR-PRICE-13） |
| 价格变动且返利变 0 / 取消 | ProductPriceChangedRebateGone-v2（6a8d9d38addf）、ProductPriceChangedRebateGoneCancelled-v2（b1b1c4a58c60）；改进稿 `buy-flow` · `price-nor`、`price-nor-updated` | 两者同时 | 同上 |
| 返利变 0 / 取消 | ProductRebateGone-v2（1a2a60879ac0）、ProductRebateGoneCancelled-v2（c96b46dae322）；改进稿 `buy-flow` · `rebate-gone`、`rebate-gone-updated` | new_rebate_max_fen=0 | openLink · 200 |
| 券已失效 | ProductCouponGone.dc.html（0c456b6783a1）；改进稿 `buy-flow` · `gone`、`gone-updated` | availability=coupon_gone（BR-PRICE-14） | openLink · 200 |
| 券已失效 · 另三种 | 改进稿 `buy-flow` · `gone-same`、`gone-same-updated`、`gone-same-continued`（价格没变）；`gone-new`、`gone-new-updated`（换成小券）；`gone-nor`、`gone-nor-updated`（同时没有返利） | 定稿只在 ProductCouponGone 说明里写到的几种 | openLink · 200；价格没变也要先确认（BR-PRICE-14） |
| 比价无返利 / 取消 | ProductPriceCompareNoRebate-v2（090e62dae4d4）、ProductPriceCompareCancelled-v2（244f1535a767）；改进稿 `buy-flow` · `compare`、`compare-updated`、`compare-similar` | no_rebate_cause=price_compare | openLink · OpenLinkPriceCompare；提示一出来后面的商品就不再显示返利金额（BR-PRICE-08 细则「无返利原因」）；【看看相似商品】进搜索结果，返回回到这件商品 |
| 比价 · 收藏并稍后提醒 | 改进稿 `buy-flow` · `compare-remind`、`compare-remind-noperm`、`compare-remind-hm`、`compare-remind-full` | 比价提示里点「收藏并稍后提醒」：有通知权限 / 没有 / 鸿蒙未核对 / 收藏夹已满 | BR-PRICE-08 细则「无返利原因」、BR-TEXT-03 细则；表 C `pdd.compare_reminder.*`；收藏夹已满用表 B `20001.favorites_full`，收藏没成功、不安排提醒，比价提示不关 |
| 商品卡能力降级 | ProductCardDegrade-v2.dc.html（1552e77d3e4f） | 五种平台能力降级，条件出现 | product_card 字段 |

文件名省略的后缀均为 `.dc.html`。画板上的商品、价格、返利、订单均为样例数据。「改进稿 `buy-flow` · `<状态 id>`」指 App 界面二次改进稿的转链外跳画板（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`）；下单须知（`tip`）见 [app-jump-tip.md](app-jump-tip.md)。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 购买按钮 | `BuyButton`（loading、禁用、「稍后再试」）；「去购买（无返利）」用白底描边、深色字，不用橙色实底（同商品卡组件，BR-TEXT-12 细则「购买按钮」） | cta | 点击调 openLink；在途可取消；所有「接着去买」的按钮（授权完成后、改价后【继续购买】、各处【仍去购买（无返利）】）都先看下单须知读没读过（BR-ATTR-21），例外只有【进店】和没装淘宝时的【复制淘口令】 |
| 确认 | `Dialog`（主次按钮按 08 表 A / 细则）；授权没完成、返利已停用两类确认框是三个出口（D-09），三个按钮竖排：主出路在上，【先不买了】在最下、不带底色的文字按钮；只有一个出路的告知框（淘宝暂时无法下单、拉不起平台 App）就一个【知道了】，橙色实底 | open 响应 | 继续 / 取消后卡片更新为最新值；【先不买了】关框、留在原商品，不外跳、不改变授权状态 |
| 底栏【分享赚】 | 按 [app-product-detail.md](app-product-detail.md) §2（公开版功能，内测期与未满 18 周岁不显示，TRADE-21） | — | 没装平台 App、平台维护中、本设备不支持三种状态底栏不出【分享赚】，照定稿 ProductJumpNotInstalled-v2、ProductConvertPaused-v2、ProductJumpUnsupported-v2（负责人 2026-12-06 确认照定稿，X-23） |
| 下架 | 原位置灰（图片去色、标题次要色、不显示价格与返利）+「商品已下架」+【搜相似商品】 | availability | 【搜相似商品】是唯一可点（AI 卡另有【换一批】） |
| 待跟单卡 | 卡片 + 开启通知 +「去找回」入口 | pending-tracks | 去找回 → `FindOrder`（[app-find-order.md](app-find-order.md)） |

## 3. 文案键

错误与拦截：BR-TEXT-14 表 A 30101～30153、30141、50301、50303；打开中 / 超时：`buy.opening`、`buy.opening.cancel`、`buy.timeout`；`jump.taobao_sdk_unavailable`；下架：表 A 30141、`btn.search_similar`；按钮：`btn.buy.*`。

2026-12-06 改进稿补：确认框第三个出口表 C `buy.not_now`（D-09）；授权回来等结果表 C `auth.confirming`；返利已停用后点【分享赚】表 A 30153 与 `btn.back_to_product`；没装淘宝表 C · 降级场景文案「淘宝未安装」行（安装提示、【复制淘口令】、复制成功提示，进店不外跳时用同一句安装提示）；比价提醒表 C `pdd.compare_reminder.*`、表 B `20001.favorites_full`，鸿蒙未核对时只收藏、提示用 `favorite.added`。

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| openLink | 点购买 | 10001、30101、30102、30103、30111、30121、30141、30143、30144、30151、30153、50301、50303、10405 |
| listPendingTracks / dismissPendingTrack | 外跳回来、关闭卡片 | 20001、10405 |

## 5. 权限点与开关

- 「通过浏览器打开」「鸿蒙走网页」两条降级路径：对应平台能力（09 各平台 CAP-*-11 的降级列；鸿蒙网页跟单 CAP-X-04）实测通过前不对外放开，只有内测白名单会走到（BR-ATTR-27 ③）；不写成已验证。
- 比价一组（含「收藏并稍后提醒」）：CAP-PDD-04 实测通过且 `rebate.pdd.compare_precheck.enabled` 打开后才出现（默认关）；鸿蒙的本机定时提醒在 09 U-95 核对通过前只收藏、不安排提醒。
- 店铺块【进店】：进店开关打开后才出现（默认关，见 [app-product-detail.md](app-product-detail.md)）；鸿蒙走网页、本设备不支持时即使开关打开也不出。
- 底栏【分享赚】：公开版功能，内测期和未满 18 周岁不显示（TRADE-21）。

## 6. 稿上没画、实现要做的

- 平台维护结束后怎么恢复（改进稿小取舍，定稿没写）：重新进这一页，或 App 从后台回到前台时重新取一次平台状态，恢复了按钮自己变回「购买预估返」，不需要用户手动刷新。
- 「暂时无法确认最新价格」的提示只在那一次复核失败时带（原型为了反复看到提示每次都按复核失败走，不作实现依据）。
- 轻提示的位置与样子：稿上是 iOS 的顶部横幅；Android 用 `Snackbar`、鸿蒙用系统 Toast，文字相同。轻提示出现时不得遮住页面第一行的关键信息（V-2，开发按各端安全区落位后真机验收）。
- 半屏、确认框：关联标题、焦点移入、背景不可误访问、关闭后焦点回到触发的控件（V-3，读屏属性类转开发验收）。
- iOS 的比价确认框：系统 `.alert` 放不下正文里的两个文字入口，用 `.sheet` 小半屏，内容和顺序同稿，右上角关闭换成下滑关闭。

## 7. 待定与不一致

- 待上游（规划）：下架后不显示价格、返利、券与价格走势是画板做法，BR-PRICE-14 细则只写置灰与【搜相似商品】（待回写清单第 2 条）。（2026-12-06 核对：BR-PRICE-14 细则「下架卡不再显示价格与返利」已写，已一致）
- 画板说明与细则：ProductOffShelf-v3 不是「回到原卡后原按钮照常可用」的情形——下架卡回来后仍只有【搜相似商品】可点（BR-PRICE-08 细则；清单第 13 条）。2026-12-06 起按钮照定稿写（负责人 2026-12-06 确认，X-21）：原购买按钮的位置换成【搜相似商品】，不留不可点的购买按钮；详情底栏【问问 AI】【收藏】照常；下架卡主体仍可点进下架态详情（BR-PRICE-14、BR-PRICE-08 细则「搜相似商品」）。
- 设计自定（可微调）：30153 弹窗【联系客服】为主、【仍去购买（无返利）】为次、无右上关闭；「正在确认授权结果」不给【取消】。2026-12-06 起购买拉起的 30153 弹窗加第三个出口【先不买了】（D-09）；进店拉起的那一版只有【联系客服】，右上角可以关，关掉留在这件商品（改进稿 `blocked-then-shop`）。
- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`）：各状态画板的背景详情页按 v3（[app-product-detail.md](app-product-detail.md)）实现，画板待同步（设计稿 README 第 4 节所列的详情状态画板；2026-12-06 改进稿 `buy-flow` 已把 30 张浅色状态放到 v3 上重出，4 张深色稿未重出）；按钮文案按 08 BR-TEXT-12 细则「购买按钮」（一行「购买预估返 ¥x」，点击时变成无返利的卡用「去购买（无返利）」）；识别到的无返利商品不出卡、只提示（BR-PRICE-08）。
