# 商品详情 ProductDetail（App 原生）

- 核对版本：规划提交 0949b0a 加本次回写（负责人 2026-11-04～11-05 逐轮给意见、按 r13 为最后一轮回写的商品详情 v3，`docs/changes/20261105-商品详情v3定稿.md`）；代码主干未核对（派发前核对）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（v3 的 PNG 在 `review-detail/v3/png/`，逐轮意见与字段显隐表在同目录 `README.md`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「商品详情 v3 定稿」；v3 取代第 1 批的 Product-v2、ProductJd、ProductDark、ProductPriceTrend-v2 与 ProductPublic-v2（公开版底栏），这几张不再作实现依据；画板上的商品、店铺（拼多多店「云朵柔」是虚构）、价格、返利、走势均为样例数据；2026-12-06 起另有 App 界面二次改进稿 `product-detail` 画板（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，负责人 2026-12-04 拍板、2026-12-06 封箱，[变更记录](../../docs/changes/20261206-App界面二次改进稿回写.md)），v3 的骨架、价格区、店铺块、走势、底栏不动，补的状态见 §1 新增各行；2026-12-08 App 界面改进稿第 3 批（[变更记录](../../docs/changes/20261208-App界面第3批回写.md)）没有重出详情，只在「收藏夹」「AI 找货的商品卡」两张画板里借用详情，补了转链暂停（`not_launched`）与游客两种形态，见 §1 末两行与 §2 底栏
- 路由：`ProductDetail`（auth none；参数 `platform`、`product_key`、`item_ref`；入口 in_app、push、deeplink）；从哪来：首页、搜索、热销榜、收藏夹、AI 卡片、识别弹卡、链接直达（F-PROD-02）；去哪：购买链路（[app-product-buy.md](app-product-buy.md)）、`AgentChat`（【问问 AI】）、`ProductShare`（公开版【分享赚】，[app-product-share.md](app-product-share.md)）、平台店铺页（【进店】外跳）
- 需求：01 F-PROD-05、F-PROD-12（收藏）、F-PROD-14（价格走势）、F-PROD-15（反馈）；验收：10 AC-S1-01-*、AC-S1-54、AC-S1-141、AC-S1-186、AC-S1-187、AC-S1-188；任务：05 APP-06 / HM-05、APP-16 / HM-12，新增部分由编排派工
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：否（展示预估；购买与进店的归因在服务端）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 正常 · 淘宝有券（多图） | Product-v3.dc.html（4b85b00f807c） | 有券、单一金额、≥ 2 张图 | getProduct · 200 · ProductOk（含详情专用字段，04 §8.3） |
| 正常 · 拼多多有券（销量、店铺评分） | ProductPdd.dc.html（dc42309ca578） | 拼多多；销量与评分按平台开关 | 同上 |
| 正常 · 京东无券（单张图） | ProductJd-v2.dc.html（2fba462d62ce） | 无券（售价）、只有 1 张图 | 同上（无券字段按 product_card 置空） |
| 价格走势展开（含最常见价） | ProductPriceTrend-v3.dc.html（494eadcda58e） | 展开折叠模块 | getProductPriceTrend · 200（含 `mode_price_fen`） |
| 反馈半屏 | ProductFeedbackSheet.dc.html（f71fb46cdf52） | 点反馈入口 | submitProductFeedback |
| 深色 | ProductDark-v2.dc.html（40425246ea80） | 系统深色（00 D35） | 同浅色 |
| 已收藏 / 收藏夹已满 / 走势暂无记录 | ProductFavorited-v2（55a6e05d2679）、ProductFavoriteFull（d07e9cef9302）、ProductPriceTrendEmpty-v2（61d19fabe9e3）沿用；背景是旧版详情，按 v3 骨架实现 | 收藏成功；超上限；记录不足 | addFavorite；20001（`20001.favorites_full`）；getProductPriceTrend（no_data） |
| 无返利 | 不适用（无专用画板）；2026-12-06 补画：改进稿 `product-detail` · `first-norebate`、`first-norebate-requery`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | getProduct 返回 `rebate_basis=no_rebate`；2026-12-09 起包括深链、链接直达时联盟明确答这件商品不推广（报错码或表示不推广的字段，BR-PROD-05 ④，负责人 2026-12-09：从淘宝、京东复制没有返利的链接，转链失败要提示没有返利） | 只显示 `no_rebate.notice` 与【搜相似商品】，不显示主图、标题、价格、券与购买区，也没有底栏（BR-PRICE-08；这一句 2026-12-09 定保留，D-35 a）；取不到标题时按钮换成【用商品名搜索】，深链没有原文，搜索框留空（2026-12-09 代理默认，请负责人过目）；这个结论记进这次使用的商品状态，搜相似后改词也不再出这件商品。进页时有返利、点购买时才算出返利为 0 的不到这一屏，照常外跳（BR-PRICE-13，D-30） |
| 拿不到金额（amount_unknown） | 不适用 | 不进详情 | —（拼多多直链降级卡没有 product_key，见 §7） |
| 商品失效 | 不适用 | 进页即失效 | 30143；进页即下架 30141 见下面「已下架」行（2026-12-09 起不再有置灰写法）；已有 product_key 重解析、只是查询返回空时仍按 30143（BR-PROD-05 ②），联盟明确答不推广时不报 30143，走上面「无返利」行（2026-12-09） |
| 沿用 v3 的各平台与默认态 | 改进稿 `product-detail` · `tb`、`coupon-end`、`pdd`、`pdd-plain`、`jd`、`multi`、`presale`、`beta`、`noshop`、`pdd-from`（同上目录） | 淘宝有券；券带结束时间（开关开）；拼多多开关开 / 都没开；京东无券；规格不确定；预售；内测期；进店开关没开；主价带「起」 | getProduct；开关见 §2 |
| 进店开关打开后的分支 | 改进稿 `product-detail` · `shop-auth`、`shop-declined`、`shop-third`、`shop-blocked`、`shop-fail`（同上目录） | 进店开关打开后点【进店】：没授权、授权没完成、第 3 次起不再自动弹、返利被停用、转链失败 | openProductShop；10001、30101、30102、30111、30153 |
| 主图与大图 | 改进稿 `product-detail` · `swiped`、`zoom`、`zoom3`、`img-failed`（同上目录） | 横滑；点主图全屏看大图；单张图取不到 | images[]；本地 |
| 优惠说明半屏 | 改进稿 `product-detail` · `coupon`（同上目录） | 点券标签（D-01，负责人 2026-12-04 定） | 本地（读 getProduct 已返回的价格与券字段） |
| 价格走势 | 改进稿 `product-detail` · `trend-loading`、`trend-empty`、`trend-failed`、`trend`（同上目录） | 展开走势后加载中、暂无记录、失败、正常（滚过主图后换白底导航条） | getProductPriceTrend |
| 收藏 | 改进稿 `product-detail` · `fav`、`fav-full`（同上目录，按 v3 骨架重出，取代上面「已收藏 / 收藏夹已满」行的旧背景） | 收藏成功；收藏夹已满 | addFavorite；20001 |
| 已下架（进页就已下架） | 改进稿 `product-detail` · `off`、`off-similar`、`off-requery`（同上目录；2026-12-09 起不出灰色详情，定稿 `ProductOffShelf-v3` 的写法作废） | 进页即下架（只在联盟用单义信号确认下架时出现，眼下三家都拿不到单义信号，实际很少出现；分不开的走上面「无返利」行，2026-12-09）；点【搜相似商品】；搜相似后改词 | 30141；整页只有表 A 30141 那一句与【搜相似商品】，排法同上面「无返利」行，取不到标题时按钮换成【用商品名搜索】（D-31）；进页即下架也记进这次使用的商品状态（BR-PRICE-08、14） |
| 详情里点购买时买不了（2026-12-09） | 改进稿 `product-detail` · `buy-stop`（同上目录） | 进页时还能买，点购买时联盟答下架（30141），或京东这个链接我方转不了链（30121）；从粘贴、搜索框链接、深链进入的详情点购买时联盟答不在推广（30148）同样排法，那一句换成「这件商品暂无返利」，只带【搜相似商品】（BR-PRICE-08 细则「搜相似商品」第 5 种，2026-12-09；样子见改进稿 `buy-flow` · `notpromoted`）；从首页、搜索结果、热销榜、收藏夹、AI 推荐卡进来的收到 30148 也是这一排法，并把这件商品标给运营复核（D-36 选 A，负责人 2026-12-17 定） | openLink（30141、30121、30148）；不外跳、不弹窗：整页只留标题（次要色）和表 A 那一句，【搜相似商品】在原购买按钮的位置，返回和【问问 AI】照常，不显示图、价格、券、购买按钮和【收藏】（BR-PRICE-14，D-35 c）；返回列表时那张卡已收起。点购买时返利为 0 不到这一屏，照常外跳 |
| 首次加载、加载失败 | 改进稿 `product-detail` · `loading`、`load-failed`（同上目录） | 进页请求在途；请求失败（联盟答不推广不落到这里，走「无返利」行，2026-12-09） | getProduct；断网换 `net.unavailable` 一组 |
| 平台返利即将开放（转链暂停 `not_launched`，2026-12-08） | 改进稿第 3 批 `favorites` · `convert-off-detail`（同上目录；原型借第 1 批详情现成的「转链暂停」写法、只换按钮字，正式做时详情加这一种形态） | 这个平台的转链开关关闭、降级写法是 `platform_coming_soon`（50301 `not_launched`）时进详情（从收藏夹、搜索等任何入口进来都一样，BR-PROD-10） | getProduct；按钮按表 B `50301.not_launched`；维护中（`50301.maintenance`）仍用现成的「稍后再试」，见 [app-product-buy.md](app-product-buy.md)「维护中」行 |
| 游客（2026-12-08） | 不适用（没有这一形态的详情稿；写法在改进稿第 3 批 `agent-cards` · `guest` 的说明里） | 游客进详情；卡片 `rebate_basis=login_required`（开关 `agent.guest_login_to_view.<platform>` 打开的平台，BR-AI-11）时主按钮换字 | getProduct；点购买、进店、【分享赚】先拉登录（BR-ID-02 细则身份能力矩阵；服务端码 10001，客户端按 BR-ID-10 保存 pending_action） |

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 主图 | `ProductGallery` | image、images[]（≤ 9） | 左右滑；≥ 2 张显示页码；图上只浮返回键。2026-12-06 改进稿：点主图进全屏大图（与分享共用的大图组件）：深色底、页码、左右滑、只看不提供保存，从第几张点进来就停在第几张，关闭后通栏停在刚看的那一张；大图底下的图名 `image.name.main` / `image.name.other_n`；单张图取不到时只这一格写 `image.load_failed` 与 `image.tap_retry`，点一下重取这张，价格、标题、购买照常 |
| 页头 | 浮空返回圆钮 / 白底导航条 | — | 2026-12-06 改进稿：主图底边滚到导航条下沿时，顶上换成白底导航条（返回 +「商品详情」，与加载失败态同一条），浮空圆钮隐藏；滚回顶部恢复圆钮（Gemini 第 1 轮 s01 P0-1，第 2 轮 N-3 统一说法）。主图是深色时状态栏文字用浅色，往上滚后状态栏垫底色、文字换深色 |
| 价格区 | `PriceTag`（详情形态） | final_price_fen、coupon_fen、coupon_end_at、is_presale；stale、age_sec、quoted_at；规格不确定与「¥x 起」的判定（`price_spec_hint`，BR-PROD-04）；platform 与 `features.flags.jd_plus_note` | 主价 + 券标签那一行：依次为券标签（无券不显示）、预售标签与说明、规格限定语「规格以下单页为准」（规格无法确定时）、京东 PLUS 提示（只京东、开关 on），都没有时整行不显示，放不下时折行；联盟返回区间或确知最低规格价时主价带「起」、不另加规格限定语；报价降级时这一行下方显示取价提示（BR-PRICE-11）；位置与顺序见 08 BR-PRICE-04 细则「商品详情的券标签」。2026-12-06 改进稿（D-01，负责人 2026-12-04 定）：券标签末尾加小箭头，点开「优惠说明」半屏，三行依次是券前价、优惠券、券后，加一句自动带券的说明，行名按 BR-PRICE-04、05（有券时叫券前价，拼多多加「拼单」，负责人 2026-12-05 同意按 08 改画面），不接价格口径说明（BR-PRICE-03 细则），【知道了】白底描边；首屏仍只有一个大价格。2026-12-08（改进稿 `gaps.md` X-60，代理按默认定）：「优惠说明」半屏里优惠券那一行的减额照 BR-TEXT-10 的负数写法（ASCII「-」在「¥」前）；第 1 批定稿画板用的是 U+2212 减号，画板不改，开发按 08 |
| 标题 | `PlatformBadge`（标题标签）+ 标题 | platform、shop_type、title；sales_text（只拼多多） | 标签与标题同一段文字、两行省略；销量一行为空不显示 |
| 店铺块 | `StoreCard` | shop_name、shop_logo、shop_scores[]、shop_entry | `shop_entry=true` 整块点击 → 店铺转链 → 外跳；头像：拼多多店铺 logo（`mall_img_url`，官方文档依据、未实测，为空用拼多多标识图），淘宝、京东平台标识图（官方文档：商品接口不给店铺 logo），天猫通用店铺图标；评分：拼多多三项等级，京东店铺等级原样数字，淘宝不放。2026-12-08（改进稿 `gaps.md` X-44，代理按默认定）：店铺推广链接也要转链，这个平台转链开关关闭时 `shop_entry` 推为 false、不出【进店】（BR-PRICE-21 细则「进店」） |
| 价格走势 | `PriceTrendPanel` | price-trend（含 mode_price_fen） | 默认折叠、展开才请求；拼多多与无券换标题 |
| 反馈 | 走势下方文字入口 + `FeedbackSheet` | link_id、券后价、返利金额、quoted_at | 规则见 F-PROD-15；提交身份与每日上限 08 BR-ID-02 细则「商品反馈与进店」，收集与留存 BR-ID-30 细则「商品反馈记录」 |
| 底栏 | `BuyBar`：【问问 AI】【收藏】+ 组合胶囊（【分享赚】+ `BuyButton`） | cta、rebate_min_fen | 购买见 app-product-buy；内测期与未满 18 周岁不出【分享赚】。2026-12-06 改进稿：首次加载时底栏在、主按钮写 `state.loading` 不能点；已收藏星标用实心、未收藏空心，不只靠颜色；~~已下架照定稿 `ProductOffShelf-v3`：标题卡标「商品已下架」，主图去色、标题次要色，价格、券、店铺入口、走势不显示，主按钮换成【搜相似商品】，【问问 AI】【收藏】照常，不外跳、不弹窗、不出轻提示（X-21，负责人 2026-12-06 确认照定稿；BR-PRICE-14 细则「下架卡不再显示价格与返利」）~~ 2026-12-09 起（D-31、D-35 c）：进页就已下架见 §1「已下架」行，点购买时买不了见 §1「详情里点购买时买不了」行，都没有底栏的【收藏】与购买按钮；返利被停用时购买、进店、【分享赚】读同一份停用状态（BR-ID-17、BR-ATTR-10）。2026-12-08 改进稿第 3 批补两种形态：① 转链暂停 `not_launched`（改进稿 `gaps.md` X-43）：底栏右边只留一个置灰的 `platform_coming_soon`（表 B `50301.not_launched`，和列表卡同一句），不显示返利金额、点不了、不弹提示；不出【分享赚】（分享要转链）；店铺块不出【进店】（见店铺块行）；价格、券照常，【问问 AI】【收藏】照常；平台维护中仍是现成的「稍后再试」（app-product-buy「维护中」）。② 游客（X-38）：游客身份跟着页面走，在详情里点购买、店铺块【进店】、【分享赚】都先拦去登录，不出下单须知、不外跳（BR-ID-02 细则身份能力矩阵，【分享赚】游客不能用）；登录成功后点购买的直接接着走购买（00 D36 ②），其余动作按 BR-ID-10 恢复；从 `rebate_basis=login_required` 的卡（游客「登录查看返利」卡）进来时，主按钮写 `rebate_login_to_view`、不显示返利金额（表 C `rebate_login_to_view`：卡片按钮与详情主按钮同文案），其他游客详情的主按钮照常带金额 |
| 进店提示 | 系统确认框 / 轻提示 | shop_entry | 2026-12-06 改进稿：没授权时出与购买同一张授权说明，授权状态和自动弹出次数与购买合起来算（BR-ID-18）；授权没完成只给【重试】、右上角可关，不给【仍去购买（无返利）】、不提供无返利进店（BR-ID-18 进店例外）；返利被停用只给【联系客服】（表 A 30153）；转链失败只出轻提示、留在本页、不改跳无推广参数的店铺页，再点【进店】即重试；进店不出下单须知，入口和跳转都不显示返利金额 |

不显示（首屏）：券前价（2026-12-06 起只在「优惠说明」半屏里出现，D-01）、「有券」标签、预估返后价、正常态取价时间、口径小字（`DisclaimerFooter`，BR-PRICE-03 细则「商品详情页不展示口径说明」）。三平台模块顺序一致，字段没有就整块不显示，平台差异只在口径词（拼多多「拼单」）；另有按条件显示的限定语（规格以下单页为准，BR-PROD-04；京东 PLUS 提示，BR-CALC-17），放在券标签那一行，不属于口径小字。开关：`shop.entry.enabled.<platform>`（默认 off）与来源 `shop.entry.source.<platform>`；`detail.sales.enabled.<platform>`、`detail.shop_scores.enabled.<platform>`（默认 off，先拼多多）；`feedback.enabled`（派生 `/v1/config.features.flags.product_feedback`）；`detail.jd_plus_note.enabled`（默认 on，派生 `/v1/config.features.flags.jd_plus_note`）；内测期按 TRADE-21 不出【分享赚】。2026-12-06 改进稿的能力前提（都没有验证，不写成对用户的承诺）：现在的默认是「进店开关没开」「拼多多 · 开关都没开」两个状态（改进稿 `noshop`、`pdd-plain`），其余画了【进店】、销量、评分的状态都是开关打开后的样子；券结束时间只在 `detail.coupon_end.enabled.<platform>` 打开后出现（`coupon-end`）；主价带「起」要等服务端按 09 拼多多 §4.6 实测后下发（`pdd-from`，BR-PROD-04）；多图张数与可用性要等 CAP-TB-02、CAP-PDD-02 实测（京东要等 `goods.query` 权限），拿不到多图时只显示主图；预售标签与按总价写的售价、预估返要等 CAP-TB-02、CAP-JD-02、CAP-PDD-02 确认返回预售标识与总价，只拿到定金时按价格异常处理（BR-PRICE-22、BR-PRICE-01）；搜相似商品后结果页出现哪几家按 `search.enabled.<platform>`（BR-PROD-10 细则）。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 主按钮 | `btn.buy.rebate`、`rebate_login_to_view`（08 BR-TEXT-12 细则「购买按钮」）；~~点击时变成无返利后 `btn.buy.no_rebate`~~（2026-12-09 作废：点购买时返利为 0 照常外跳，D-30；按钮不换是代理默认（按 D-30「正常跳转」推出），请负责人过目）；`btn.buy.rebate_unknown` 不用于详情（§7） |
| 主图与价格区 | `product.gallery.position`、`product.gallery.position.a11y`；`coupon.tag`、`coupon.valid_until`；`tag.presale`、`presale.price_note`；`spec_min_price_note`（BR-PROD-04）；`jd.plus_note`（只京东，BR-CALC-17） |
| 标题与店铺 | `platform.tag.*`；`rank.sales.neutral`（拼多多销量）；`shop.enter`、`shop.name.fallback`、`shop.a11y`、`shop.a11y.enter`、`shop.score.*` |
| 价格走势 | `price_trend.title`、`.title.general`、`.title.pdd*`、`price_trend.source*`、`price_trend.empty`、`price_trend.current`、`price_trend.mode`、`price_trend.mode.note*` |
| 反馈、无返利、下架与买不了、收藏 | `feedback.*`；`no_rebate.notice`、`btn.search_similar`（取不到标题时表 A 30132 那一条的【用商品名搜索】，代理默认，请负责人过目）；表 A 30141、30121（2026-12-09）；点购买时 30148 用 `error.30148`（与 `no_rebate.notice` 同一句，2026-12-09，不新写字）；`favorite.add`、`favorite.added`、`favorite.removed`、`error.20001.favorites_full`（`favorite.added` 2026-12-06 起照定稿 `ProductFavorited-v2` 的长句，负责人 2026-12-06 确认，X-22） |
| 优惠说明半屏（2026-12-06，D-01） | `coupon.detail.title`、`.pre_coupon`、`.coupon`、`.final`、`.auto_apply`；【知道了】沿用通用按钮 |
| 主图与大图（2026-12-06） | `image.load_failed`、`image.tap_retry`；`image.name.main`、`image.name.other_n` |
| 转链暂停与游客（2026-12-08） | 转链暂停 `not_launched` 底栏表 B `50301.not_launched`（即 `platform_coming_soon`）；维护中同 app-product-buy；游客主按钮 `rebate_login_to_view`（只 `rebate_basis=login_required` 时） |
| 加载与出错（2026-12-06） | 首次加载骨架与主按钮 `state.loading`；整页失败与走势失败 `state.load_failed.title` / `.desc` + `state.retry`；断网 `net.unavailable` / `net.unavailable.desc`；进店返利被停用表 A 30153；进店授权没完成沿用 BR-ID-18 那一句（键名随 BR-TEXT-12 细则「还没有取键名的资金文案」） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getProduct | 进页、重试 | 30141、30143；深链、链接直达时联盟明确答不推广按 BR-PROD-05 ④ 出「这件商品暂无返利」，不报 30141、30143（回 200 + `rebate_basis=no_rebate` 还是回 30148 待契约线定，见 04 §6.3；两种都按 BR-PRICE-08 显示，2026-12-09） |
| getProductPriceTrend | 展开价格走势 | — |
| openProductShop（`POST /v1/products/{product_key}/shop/open`） | 点【进店】 | 10001、30101、30102、30111（拉起 AuthSheet；关闭或授权失败只给【重试】，不给【仍去购买（无返利）】，08 BR-ID-18 例外）；30153（只给【联系客服】，不外跳；2026-12-06 改进稿 `shop-blocked`）；不能进店为 30146（`data.reason` 为 `shop_entry_disabled` / `shop_unavailable`） |
| submitProductFeedback（`POST /v1/products/{product_key}/feedback`） | 点【提交】 | 20001、30144、30145、42901、10405 |
| addFavorite / removeFavorite | 点【收藏】 | 20001、10405 |
| openLink | 点购买（见 app-product-buy） | 同该规格 |

## 6. 稿上没画、实现要做的

报价降级提示、规格限定语、京东 PLUS 提示、拼多多无券走势标题、京东店铺等级、天猫店头像、无返利提示页没画；走势图另给文字摘要；字号放大或屏窄时底栏改两层、按钮字不截断（03 §10.4）；读屏：主图名称带页码，标题标签与标题读成一句，店铺入口以平台名开头，组合胶囊先读「分享赚」再读购买。

2026-12-06 改进稿带出、实现要做的：
- 同一件商品在这次使用里已知的样子（进页即下架、进页即无返利（含联盟答不可推广）、点购买时复核出的新价格 / 买不了（下架、京东 30121、联盟答不在推广 30148））只存一份，列表、详情、粘贴直达、搜相似都读它（点购买时返利为 0 照常外跳，D-30；不记下来是代理默认（按 D-30「正常跳转」推出），请负责人过目）；从下架或无返利的详情搜相似再改词，这件商品不再出现，从别的入口再进还是下架或无返利那一屏（BR-PRICE-08、14）。
- 【搜相似商品】：平台同原商品、搜索词取标题、结果里去掉原商品，返回回到原来那一屏（BR-PRICE-08 细则「搜相似商品」）。
- 走势加载失败只在走势这一块重试，不出整页错误；加载失败的整页用带标题的普通页头（没有主图可浮返回键）。
- 收藏成功、收藏夹已满、进店转链失败用轻提示，不弹窗。
- 转开发验收（改进稿 `decisions.md` 规格回写说明第 5 类，只列本页的部分）：「优惠说明」半屏、大图、进店提示框关联标题、焦点移入、背景不可误访问、关闭后焦点回到触发的控件，报价更新要播报（V-3）；系统返回手势、返回后的滚动位置、窄屏与大字号真机走一遍（V-4）；轻提示出现时不得遮住页面第一行的关键信息（V-2）；深色大图里的禁用态按实色令牌（V-11）。

## 7. 待定与不一致

- 原缺口已补（2026-11-06～08，契约与后端都已合并）：详情专用字段、`mode_price_fen`、店铺转链与商品反馈两个接口、v3 的文案键；2026-12-06 起新增的 `coupon.detail.*`、`image.*` 与 `error.30148` 还没进文案字典（04 §6.3、§8.3；`texts.default.json`）；天猫标识图暂缺（06 Q-E7）；反馈的后台查看接口与权限点 `feedback.view` 已有（04 §6.6、§11.1），后台页面还没做，上线前补齐。四种平台标签色与图上控件的半透明底已登记进令牌源（`color.platform.tag.*`、`color.overlay.on-image`，令牌 v0.5.0），反馈记录的留存与注销处理已登记 08 BR-ID-30、BR-ID-28（措辞待法务，06 Q-F1）（同日审查后）。
- 字段与开关都已进契约（`price_spec_hint`、`features.flags.jd_plus_note`），原缺口：规格无法确定与「¥x 起」的判定字段 04 §8.3 `product_card` 还没有（BR-PROD-04 已确认、早于 v3 的缺口），由契约线补，客户端不自己判断规格；`jd.plus_note` 与开关 `detail.jd_plus_note.enabled` 待进契约。设计稿 README 0.2 字段显隐表缺规格限定语与京东 PLUS 提示两行，以本规格 §2 与 08 BR-PRICE-04 细则为准，下次改稿补。
- 待 09：拼多多 sales_tip 原样格式与 desc / serv / lgst 取值、mall_img_url 是否有值与能否直接展示、京东 shopLevel 满分与 goods.query 权限、三平台券结束时间字段的含义与时区（开关 `detail.coupon_end.enabled.<platform>` 默认关，关时券标签只显示「¥y 券」）、多图张数、三平台店铺推广链接能否带上用户归因（09 §6 U-90、U-92，CAP-TB-06）；验证前对应开关保持关。
- 画板设计说明里留有早轮写法（两行主按钮「领券购买 / 预估返」、「购买 预估返」中间留空格、口径小字三句等），以画面与 README R12、R13 为准：主按钮一行「购买预估返 ¥x」，详情不显示口径小字。
- 画板 Product-v3 设计说明中的「拼多多拿不到金额：购买可返利」示例，以及设计稿 README 0.2 底栏行拼多多列的「购买 可返利」，都不适用于商品详情：amount_unknown 是拼多多直链降级卡（开关 `pdd.direct_convert.enabled`，默认关），没有 product_key，进不了详情（04 §8.3、08 BR-PRICE-08、BR-TEXT-14 `rebate_amount_unknown`）；`btn.buy.rebate_unknown` 只用在这类卡自己的购买按钮上，详情页不实现这个状态（§1「拿不到金额」行）。
- 2026-12-06 改进稿（[变更记录](../../docs/changes/20261206-App界面二次改进稿回写.md)）：已下架的购买区照定稿 `ProductOffShelf-v3`，与 08 原写「购买按钮保留、不可点」不一致的那一句已在 BR-PRICE-14、BR-PRICE-08 细则改写，下架态详情可从下架卡主体点进（X-21）；收藏提示照定稿，08 `favorite.added` 已改（X-22，负责人 2026-12-06 确认）；「优惠说明」行名与尾句按 08 改画面、不改 08（D-01）。§1 原「已收藏 / 收藏夹已满 / 走势暂无记录」行的旧背景与「无返利」「已下架」无专用画板的说法，已由改进稿按 v3 骨架补齐。（已下架照定稿 `ProductOffShelf-v3` 这一半 2026-12-09 作废，见 §1「已下架」「详情里点购买时买不了」两行。）
- 「优惠说明」半屏按 D-01 只用平台接口已返回的价格与券金额，不新增口径，字段形状以 04 §8.3 `product_card` 为准；大图图名只分主图和其余商品图（接口只给地址，BR-ATTR-10 细则）；店铺转链不能进店的错误码为 30146（08 BR-TEXT-14、13 §13.11）。
- 2026-12-08 App 界面改进稿第 3 批回写（[变更记录](../../docs/changes/20261208-App界面第3批回写.md)）：详情本身没有重出画板。第 3 批借用详情时补的两种形态写在 §1 末两行与 §2 底栏：转链暂停 `not_launched` 的底栏（X-43；原型借第 1 批详情现成的「转链暂停」写法换按钮字，08 和规格原来都没单写）、游客形态与 `login_required` 主按钮（X-38；第 1 批没有这一形态的详情稿，按 §2 文字实现）；转链开关关闭时不出【进店】（X-44）与「优惠说明」减额写法（X-60）是代理按默认定的。AI 推荐卡 ⓘ 里加的佣金披露（D-27 选 B）只在 AI 卡上，从 AI 卡点进的详情不加（X-45）。
- 2026-12-09 商品卡去掉无返利、下架、失效几种状态（负责人 2026-12-08 在共用组件「商品卡」画板上批注，2026-12-09 定 D-30「正常跳转」、D-31～D-35 按推荐；[2026-12-09 变更记录](../../docs/changes/20261209-商品卡去掉无返利下架失效状态.md)）：进页就已下架不出灰色详情，只出一句与【搜相似商品】（D-31）；点购买时下架或京东 30121 整页只留标题和一句话（BR-PRICE-14，D-35 c）；点购买时返利为 0 照常外跳（BR-PRICE-13，D-30），按钮与预估返不变（代理默认（按 D-30「正常跳转」推出），请负责人过目）；「这件商品暂无返利」那一屏保留（D-35 a）。商品详情画板已按这一版改（`product-detail` · `off`、`buy-stop`）。
- 2026-12-09 粘贴外部链接转链失败要提示没有返利（负责人 2026-12-09 补充的逻辑，[变更记录](../../docs/changes/20261209-粘贴外部链接转链失败提示没有返利.md)）：从粘贴、搜索框链接、深链进入的详情是外部链接，进页时联盟明确答不推广按 BR-PROD-05 ④ 出「这件商品暂无返利」（§1「无返利」行），只是查询返回空、已有 product_key 重解析的仍按 30143；「商品已下架」只在单义下架信号时出现；点购买时 30148 按 BR-PRICE-08 细则「搜相似商品」第 5 种（§1「详情里点购买时买不了」行）。从自家商品流进来的详情点购买时收到 30148 同已下架排法、说「这件商品暂无返利」（D-36 选 A，负责人 2026-12-17 定）；以 no_rebate 身份发起的购买（点了【仍去购买（无返利）】）遇到不推广，按 BR-PRICE-08 跳不带推广参数的商品页，不出这一屏（见 [app-product-buy.md](app-product-buy.md)）。商品详情画板按这一版改了 `first-norebate`、`off`、`load-failed`、`buy-stop` 的说明，没有新增状态。
- 待定（2026-12-08 第 3 批，见变更记录，不在实现里自定）：京东详情固有的 PLUS 提示（`jd.plus_note`，BR-CALC-17）在转链暂停时和底栏的 `platform_coming_soon` 意思重叠，降级详情要不要藏这一行没定（X-56）；原型照第 1 批详情保留，定之前照 §2 价格区现写法（按开关 `detail.jd_plus_note.enabled` 显示）。
