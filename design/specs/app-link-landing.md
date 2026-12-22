# App 内链接落地页 LinkLanding（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」；2026-12-08 起另有 App 界面改进稿第 3 批 `pages/link-landing`（链接落地页）画板（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，负责人 2026-12-07 改定做第 3 批、2026-12-08 拍板定稿，[变更记录](../../docs/changes/20261208-App界面第3批回写.md)），两者不一致时以改进稿为准，状态见 §1 新增各行
- 路由：`LinkLanding`（auth none；参数 `link_id`；入口 in_app、push、deeplink；M-公开）；从哪来：分享中间页【在 App 中打开】；去哪：购买链路（[app-product-buy.md](app-product-buy.md)，用户点购买才调 open）、`Search`（失效页【去搜索】、下架后【搜相似商品】，2026-12-08 改进稿；原写失效回首页，以 08 为准改，X-40）；页面栈里没有上一页（从深链直接打开）时返回回首页
- 需求：01 F-SHARE-07；规则只引编号：BR-ATTR-05 细则、BR-ATTR-10、BR-ATTR-11；验收：AC-SHARE-07（同号规则）；任务：05 APP-13 / HM-10
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：是（购买沿用分享者的 link，不提供换成本人链接的入口）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 好友分享的商品 | LinkLanding-v2.dc.html（76ba94ca952e） | 打开者不是分享者 | getLink · 200（不显示返利金额） |
| 本人分享的商品 | LinkLandingOwner-v2.dc.html（5fe7f48859df） | 打开者是分享者 | 同上；提示 `link_landing.owner_hint` |
| 链接已失效 | LinkLandingInvalid.dc.html（591fd92f64d3） | link 取不到 | 30144 |
| 好友打开 | 改进稿 `pages/link-landing` · `friend`、`friend-coupon`、`friend-jd`、`friend-pdd`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 打开者不是分享者：淘宝有券、点券标签看优惠说明（D-01）、京东无券、拼多多 | getLink · 200（不含返利字段） |
| 好友点购买 | 改进稿 `pages/link-landing` · `friend-tip`、`friend-opening`、`friend-price`、`friend-price-done`、`friend-coupon-gone`、`friend-coupon-gone-after`、`friend-off`、`friend-timeout`（同上） | 下单须知、正在打开、价格变了及取消之后、券已失效及取消之后、商品已下架（本人、非分享链接遇到京东 30121 同一屏，只换那一句，2026-12-09）、网络不稳定；复核到返利为 0 好友、本人都照常外跳，和返利大于 0 时走同一条路（加载层、下单须知、外跳按 03 §4.5、§7.4 与 BR-ATTR-21；D-30） | openLink（分享者身份，BR-ATTR-05 ①）；分支直接用第 1 批购买流程，见 [app-product-buy.md](app-product-buy.md) |
| 本人打开 | 改进稿 `pages/link-landing` · `owner`、`owner-auth`、`owner-declined`（同上） | 打开者是分享者；本人还没授权淘宝（30101）；关掉授权说明之后 | getLink · `viewer_is_sharer=true`；openLink 为本人新登记自购 link（BR-ATTR-11） |
| 别人的商品链接（不是分享） | 改进稿 `pages/link-landing` · `other`（同上） | `link_kind=other` | getLink；点购买按当前用户处理（BR-ATTR-05 ②③④） |
| 链接已失效（两种原因） | 改进稿 `pages/link-landing` · `invalid`、`sharer-opening`、`invalid-sharer`、`invalid-search`（同上） | 进页就找不到这条链接；进页正常、点购买时才发现分享者那边不能用；点【去搜索】 | 30144；openLink 返回 30102 / 30111 且 `data.reason=sharer_auth_invalid`（BR-ATTR-05 细则「别人的分享 link 不可用」） |
| 加载中、加载失败、没有网络 | 改进稿 `pages/link-landing` · `loading`、`failed`、`offline`（同上） | 等接口；接口超时或出错；断网 | 本地；【重试】只重新读取卡片、不转链 |

LinkLandingInvalid 为原稿直接沿用。本批没有深色稿，深色按令牌推导。画板上的商品与价格为样例数据。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 商品卡 | `ProductCard`（大卡）、`PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2）、`PriceTag`、`DisclaimerFooter` | getLink 卡片 | 不显示返利金额；`BuyButton` 不拼「预估返」。2026-12-08 起（改进稿 `pages/link-landing`，照详情 v3）：通栏主图（只有一张，不能滑、不能点开）→ 价格大字只放主价 → 券标签（可点开优惠说明，D-01）→ 价格时间一行 → 分隔线 → 标题前实底平台文字标签；页面底部常驻价格口径一句（有券 `price_basis`、无券 `price_basis.general`）。页头保留「商品」标题栏。不放进详情、收藏、问问 AI（这三条路都会让好友换成自己的链接，BR-ATTR-10） |
| 价格时间 | 文字一行（前面时钟图标），在券标签下面 | getLink `quoted_at`；点购买复核后为复核的时刻 | 2026-12-08 起常驻（D-26 选 A，负责人 2026-12-08 定）：好友、本人两版都显示，键 `link_landing.quoted_at`，时刻怎么取、{time} 怎么写、复核后换成哪个时刻都按 BR-PRICE-11 细则里 App 内链接落地页那一项（2026-12-08 补）；点购买时买不了以后不显示。时刻是快照还是实时取价见 §4、§7（X-42） |
| 优惠说明 | 半屏（和详情 v3 点券标签同一张，D-01） | getLink 卡片 | 只看说明，【知道了】白底描边；价格口径那一句已经在页面底部，半屏里不再写。减额的负号写法按 08 BR-TEXT-10（ASCII「-」放在「¥」前）；改进稿画的是 U+2212 减号，画板不改、开发按 08（改进稿 `gaps.md` X-60，代理按默认定） |
| 购买 | `BuyButton` | link_id | 点了才调 openLink。2026-12-08 起：底栏按钮和详情 v3 底栏同一个按钮，只写 `btn.buy`；点了之后的须知、正在打开、价格变了、券已失效、下架、网络不稳定、本人的授权说明直接用第 1 批购买流程；复核出新报价后整页换成新报价（取消或继续都换），顶上出取消购买的轻提示（`buy.cancelled.price_updated`，见 §3）；这一页本来不显示返利金额，返利同时为 0 时换成新报价也不出现 0 或「无返利」（BR-PRICE-13；返利同时为 0 时确认框里不提返利是代理默认（按 D-30「正常跳转」推出），请负责人过目）；点购买时买不了（下架；本人、非分享链接遇到京东 30121）：整页只留标题（次要色）和表 A 那一句，原购买按钮的位置换成【搜相似商品】（同商品详情「详情里点购买时买不了」），主图、价格、券、价格时间与口径句都去掉（BR-PRICE-14，D-35 c；2026-12-09 起，原「去色主图、下架标签」作废）；点购买时返利为 0 照常外跳（BR-PRICE-13，D-30）；好友从平台回来不出「订单同步中」（好友的订单归分享者，BR-ATTR-10），本人自购回来也不在这一页出 |
| 失效 | `EmptyState` | — | ~~回首页~~ 2026-12-08 起按 08 改为【去搜索】（BR-TEXT-14 表 C `link_landing.invalid`、BR-ATTR-05 细则；规格原写「回首页」作废，改进稿 `gaps.md` X-40）：标题 `link_landing.invalid` 下加一句原因，分两种（§3）；进搜索输入页时搜索框留空，不替好友预填这件商品的标题（好友自己搜、自己买，走自己的自购链接）；不自动重试。分享者那边不能用时不弹授权、不引导好友授权、不重放这条链接、不给无返利购买，也不写「分享者的授权失效了」（不向好友透露别人账号的状态） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 本人提示 | `link_landing.owner_hint` |
| 失效 | `link_landing.invalid` |
| 失效原因（2026-12-08 补登） | 找不到这条链接（30144）`link_landing.invalid_reason.not_found`；别人的分享 link 返回 30102 / 30111 且带 `sharer_auth_invalid` 时 `link_landing.invalid_reason.sharer_auth_invalid` |
| 价格时间（2026-12-08，D-26） | `link_landing.quoted_at` |
| 购买、优惠说明、取消购买的轻提示 | `btn.buy`、`btn.search_similar`；优惠说明 `coupon.detail.*`；`buy.cancelled.price_updated`（2026-12-08 补登，随 BR-PRICE-13、14）；点购买时买不了表 A 30141、30121（2026-12-09） |
| 加载与出错 | `state.loading`、`state.load_failed.title` / `.desc`、`net.unavailable` / `.desc`、`state.retry`；点购买超时 `buy.timeout`（随第 1 批购买流程，见 [app-product-buy.md](app-product-buy.md)） |
| 口径 | `price_basis`、`price_basis.general` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getLink | 进页 | 30144。卡片价格是链接登记时的报价快照还是实时取价，04 `GET /v1/links/{link_id}` 只写了返回 `quoted_at`、没写取价方式，**待上游（契约线）承接**（改进稿 `gaps.md` X-42）；改进稿按快照画（08 BR-PRICE-12、13 已写复核以 link 快照为旧价），若是实时取价，价格时间一行改成当时时刻即可，页面结构不变 |
| openLink | 点购买 | 见 app-product-buy |

## 7. 待定与不一致

- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`）：卡片标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态）；`BuyButton` 只写「购买」（`btn.buy`，2026-11-05 起，原「去购买」；代理补全的默认，BR-TEXT-12 细则「购买按钮」），仍不显示返利金额；画板待同步。（2026-12-08：改进稿 `pages/link-landing` 已按新写法画，画板同步完成，以 §1 新增各行与 §2 为准）
- 2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`）：12-06 曾按「负责人 2026-12-04 定 D-13 选 B，不做第 3 批、本页这一轮不出画板」写，负责人 2026-12-07 改做第 3 批（D-13 改为 A）、2026-12-08 定稿，这半句作废：本页现有改进稿第 3 批「链接落地页」画板（`pages/link-landing`），大卡的排布已在画板上落定（§2「商品卡」行）。商品区开发时直接复用已定稿的共用组件「商品卡」「价格与返利」两张画板（改进稿 `components/product-card`、`components/price-rebate`，私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`）的价格、券标签与平台标签写法（券信息只留券标签、不再有「券前 ¥x · 券 ¥y」一行，D-10）；出现两种写法时按缺陷处理。本页不显示返利金额、`BuyButton` 只写「购买」（`btn.buy`）不变；两张组件画板没有单画本页的大卡，大卡的排布在做本页时按组件规范落位（2026-12-08：已由第 3 批「链接落地页」画板落位，照详情 v3）。
- ~~和商品卡无关的定稿缺陷这一轮没有改进稿（改进稿 `gaps.md` §8 G-H7、G-H8），负责人 2026-12-04 确认接受现状，开发时仍按定稿~~ 2026-12-08 作废（12-06 曾按不做第 3 批写，12-07 改做、12-08 定稿；改进稿 `gaps.md` X-28）：G-H7 失效页加了原因（两种，§3）、「取价」一行改成常驻的价格时间（D-26），G-H8 样例统一，都由第 3 批「链接落地页」画板解决。
- 已定（2026-12-08 回写，App 界面改进稿第 3 批，[变更记录](../../docs/changes/20261208-App界面第3批回写.md)）：D-26 选 A（负责人 2026-12-08 定）——价格时间一行常驻，键 `link_landing.quoted_at`（§2「价格时间」行）；失效页加原因两种、新键 `link_landing.invalid_reason.*`；失效页去向按 08 为【去搜索】（X-40）；优惠说明的减额负号按 08 BR-TEXT-10（X-60，代理按默认定）。本页其余拍板项 D-01、D-10（负责人 2026-12-04 定）沿用。
- 待上游（契约线）：落地页卡片价格是快照还是实时取价，04 `GET /v1/links/{link_id}` 没写（§4，改进稿 `gaps.md` X-42）。
- 2026-12-09 商品卡去掉无返利、下架、失效几种状态（负责人 2026-12-08 在共用组件「商品卡」画板上批注，2026-12-09 定 D-30「正常跳转」、D-31～D-35 按推荐；[2026-12-09 变更记录](../../docs/changes/20261209-商品卡去掉无返利下架失效状态.md)）：点购买时下架（本人、非分享链接遇到京东 30121 同样）整页只留标题和一句话，不再画去色主图和下架标签（BR-PRICE-14，D-35 c）；点购买时返利为 0 好友、本人都照常外跳（BR-PRICE-13，D-30）。链接落地页画板已按这一版改（`pages/link-landing` · `friend-off`）。
- 待定（见变更记录，不在本规格里定；改进稿 `gaps.md` X-41）：好友从这一页购买时，第 1 批购买流程里有几种弹窗对好友不成立或没写——没装淘宝时的未安装降级提示（BR-ATTR-27，BR-TEXT-14 表 C「淘宝未安装」行）；下单须知按账号记已读（BR-ATTR-21），好友可以不登录购买（BR-ATTR-05 ①）时没有账号可记。这几种好友那一版出不出、怎么出，08 没写，待定。（原列的返利归零确认框（BR-PRICE-13）、拼多多比价预判弹窗两问，与「`friend-coupon-gone` 返利同时归零不追加无返利说明只是画板现状」一句，2026-12-09 随 [2026-12-09 变更记录](../../docs/changes/20261209-商品卡去掉无返利下架失效状态.md) 了结：点购买时返利为 0 好友、本人都照常外跳（BR-PRICE-13，D-30），券失效或改价确认框里不提返利（BR-PRICE-13、14；代理默认（按 D-30「正常跳转」推出），请负责人过目）；拼多多下单前不做比价预判（D-33）。）
