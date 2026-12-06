# 热销榜 HotRankList（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 路由：`HotRankList`（画板名 `RankList`，路由不沿用该名：`RankList` 是已删除的团队排行页；无需登录；入口 in_app、push、deeplink；M-公开）；从哪来：公开版首页金刚区；去哪：`ProductDetail`、购买链路
- 需求：01 F-PROD-13；验收：AC-PROD-13（同号规则）；任务：05 APP-16 / HM-12
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：否

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 淘宝 | RankList-v2.dc.html（80aebaa32299） | 默认 | `GET /v1/rank/hot`（04 §6.3；契约未落，见 §7） |
| 切到京东 | RankListPlatform-v2.dc.html（6e4a2376a976） | 切平台 | 同上，`platform` |
| 加载中 | RankListLoading-v2.dc.html（bb899de13495） | 请求在途 | 本地：骨架 |
| 类目暂无数据 | RankListEmpty-v2.dc.html（0a5c7388385c） | items 为空 | 同上，items 置空 |
| 榜单暂不可用 | RankListError.dc.html（6a279ebdb0ae） | 取榜失败 | 50304（`50304.rank_unavailable`） |
| 深色 | RankListDark.dc.html（5ab45ee63ea9） | 系统深色（00 D35） | 同浅色 |

画板上的商品、销量、价格、返利均为样例数据。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 平台切换 | Tab + `PlatformBadge`（20px 官方图标） | `platform` | 切换重新请求 |
| 类目横滑 | 横滑标签 | `categories[]` | 切换带 `category` |
| 榜单 | `ProductCard`、名次、销量文字、`RebateTag`、`BuyButton`、`DisclaimerFooter`（2026-12-06 起商品卡用共用组件「商品卡」的「带名次」形态，返利只写在 `BuyButton` 上、不另放 `RebateTag`；销量行落位待定；见 §7） | `items[]`（`rank`、`sales_text`、`product_card`） | 卡片 → `ProductDetail`；购买见 app-product-buy |
| 榜单说明 | 文本 | `notice_key` | — |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 榜单说明 / 销量 | `rank.notice`、`rank.sales.tb`、`rank.sales.neutral` |
| 出错 | BR-TEXT-14 表 B `50304.rank_unavailable` |
| 口径 | `price_basis`、`price_basis.general` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| `GET /v1/rank/hot`（契约未分配 operationId） | 进页、切平台、切类目、翻页、重试 | 50304 |

## 6. 稿上没画、实现要做的

用词守 BR-TEXT-13（不用「高佣」「收益榜」等榜单类词）；名次读屏读「第 N 名」。

## 7. 待定与不一致

- 待上游（契约）：`GET /v1/rank/hot` 与路由 `HotRankList` 尚未进 `openapi.yaml` / `routes.json`。
- 2026-11-05 商品详情 v3 定稿带出的组件改动（`docs/changes/20261105-商品详情v3定稿.md`；负责人「列表卡也统一用这种平台标签」，并定这类改动按规划好的组件为标准）：卡片标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态，`platform.tag.*`），购买按钮改为一行「购买预估返 ¥x」（`btn.buy.rebate`；拿不到金额「购买可返利」，08 BR-TEXT-12 细则「购买按钮」），卡上不显示「预估返后」（BR-PRICE-09）；券前行等其余写法等列表卡改版时按组件规范统一；列表底部口径句与卡上 i 图标照旧（BR-PRICE-03；列表卡改版时按组件规范复核，变更记录 §7）。本页画板仍是旧写法，按组件实现，画板待同步。
- 无返利商品由服务端过滤（08 BR-PRICE-08，2026-11-05，依据负责人「无返利的商品不会出现在 APP 上」），被过滤的不出卡、名次空缺，`rank` 沿用频道原位次（允许断号）、相对顺序与频道一致；客户端照接口的 `rank` 显示，不自己编号，也不出无返利卡（04 §6.3 `GET /v1/rank/hot`；名次沿用原位次是代理补全的默认，顶部说明「名次与销量来自平台」须如实；同日曾写「从 1 连续编号」，作废）。
- 2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`；负责人 2026-12-04 定 D-13 选 B，不做第 3 批）：本页这一轮不出画板，开发时直接复用已定稿的共用组件「商品卡」「价格与返利」两张画板（改进稿 `components/product-card`、`components/price-rebate`，私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`），用其中的「带名次」形态（列表卡加名次角标）。卡片写法以这两张为准：券信息只留券标签、不再有「券前 ¥x · 券 ¥y」一行（D-10），返利只在购买按钮上写一次、价格行不另放 `RebateTag`，列表卡购买按钮浅橙底（D-15）；上一条「券前行等其余写法等列表卡改版时按组件规范统一」到此落定。本页画板或上一条的旧写法和组件画板出现两种写法时，按缺陷处理。
- 热销榜卡销量行落位待定（负责人 2026-12-06 裁定，改进稿 Gemini 第 2 轮 N-2）：热销榜卡按接口 `sales_text` 有值才显示销量行（`rank.sales.tb` / `rank.sales.neutral`，没有值整行不显示，08 BR-TEXT-14 表 C），这一点不变；销量行落在新商品卡的哪一行，这一轮不在组件画板里定（组件画板「带名次」样张只示意名次角标），留到做热销榜页面时连同画板一起定。**开发热销榜（05 APP-16 / HM-12）之前先补这张画板。**
