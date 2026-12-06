# App 内链接落地页 LinkLanding（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 路由：`LinkLanding`（auth none；参数 `link_id`；入口 in_app、push、deeplink；M-公开）；从哪来：分享中间页【在 App 中打开】；去哪：购买链路（[app-product-buy.md](app-product-buy.md)，用户点购买才调 open）、首页
- 需求：01 F-SHARE-07；规则只引编号：BR-ATTR-05 细则、BR-ATTR-10、BR-ATTR-11；验收：AC-SHARE-07（同号规则）；任务：05 APP-13 / HM-10
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：是（购买沿用分享者的 link，不提供换成本人链接的入口）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 好友分享的商品 | LinkLanding-v2.dc.html（76ba94ca952e） | 打开者不是分享者 | getLink · 200（不显示返利金额） |
| 本人分享的商品 | LinkLandingOwner-v2.dc.html（5fe7f48859df） | 打开者是分享者 | 同上；提示 `link_landing.owner_hint` |
| 链接已失效 | LinkLandingInvalid.dc.html（591fd92f64d3） | link 取不到 | 30144 |

LinkLandingInvalid 为原稿直接沿用。本批没有深色稿，深色按令牌推导。画板上的商品与价格为样例数据。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 商品卡 | `ProductCard`（大卡）、`PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2）、`PriceTag`、`DisclaimerFooter` | getLink 卡片 | 不显示返利金额；`BuyButton` 不拼「预估返」 |
| 购买 | `BuyButton` | link_id | 点了才调 openLink |
| 失效 | `EmptyState` | — | 回首页 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 本人提示 | `link_landing.owner_hint` |
| 失效 | `link_landing.invalid` |
| 口径 | `price_basis`、`price_basis.general` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getLink | 进页 | 30144 |
| openLink | 点购买 | 见 app-product-buy |

## 7. 待定与不一致

- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`）：卡片标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态）；`BuyButton` 只写「购买」（`btn.buy`，2026-11-05 起，原「去购买」；代理补全的默认，BR-TEXT-12 细则「购买按钮」），仍不显示返利金额；画板待同步。
- 2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`；负责人 2026-12-04 定 D-13 选 B，不做第 3 批）：本页这一轮不出画板，商品区开发时直接复用已定稿的共用组件「商品卡」「价格与返利」两张画板（改进稿 `components/product-card`、`components/price-rebate`，私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`）的价格、券标签与平台标签写法（券信息只留券标签、不再有「券前 ¥x · 券 ¥y」一行，D-10）；出现两种写法时按缺陷处理。本页不显示返利金额、`BuyButton` 只写「购买」（`btn.buy`）不变；两张组件画板没有单画本页的大卡，大卡的排布在做本页时按组件规范落位。
- 和商品卡无关的定稿缺陷这一轮没有改进稿（改进稿 `gaps.md` §8 G-H7 失效页只有「链接已失效」、没有原因，「取价 10:00」没说是什么时间；G-H8 样例数据不一致），负责人 2026-12-04 确认接受现状，开发时仍按定稿；要改另行安排。
