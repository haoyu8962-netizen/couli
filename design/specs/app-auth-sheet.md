# 平台授权说明半屏 AuthSheet（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 路由：`AuthSheet`（auth login；参数 `platform`；入口 in_app）；从哪来：点购买时 openLink 返回 30101 / 30102 / 30111；商品详情点【进店】时 shop/open 返回 30101 / 30102 / 30111（2026-11-05，[app-product-detail.md](app-product-detail.md)）；去哪：平台授权（按 `auth_methods` 或 `auth_jump`），回来后进「正在确认授权结果」，关闭后进「关闭授权说明后的提示」（两者见 [app-product-buy.md](app-product-buy.md)）；由【进店】拉起时，关闭或授权失败后只给【重试】，不给【仍去购买（无返利）】（08 BR-ID-18 例外）
- 需求：01 F-LINK-03、F-LINK-04；规则只引编号：BR-ID-17（授权方式）、BR-ID-18、BR-ID-22；验收：AC-LINK-03、AC-LINK-04（同号规则）；任务：05 APP-06 / HM-05
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：是（授权决定订单能否归属本人）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 淘宝授权说明半屏 | ProductAuthSheet-v2.dc.html（d7c7c4a61f32） | openLink 返回 30101 / 30102（不带 auth_unavailable） | `data.auth_url`、`data.state`、`data.auth_methods`；说明文案取 `config.auth_tips[platform]` |
| 拼多多授权 | 不另出画板（同一版式换拼多多图标与文案，C1-14 S2） | 30111 | `data.auth_jump` |
| 深色 | ProductAuthSheetDark.dc.html（0c9226b0029f） | 系统深色（00 D35） | 同浅色 |
| 淘宝授权说明（v3 详情上重出） | 改进稿 `buy-flow` · `auth`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，下同） | 同第一行；背景详情按 v3（[app-product-detail.md](app-product-detail.md)） | 同第一行 |
| 授权已失效 | 改进稿 `buy-flow` · `auth-expired` | 以前授权过、现在失效（30102） | 同一张半屏，标题换表 A 30102 那一句，三条说明和【去授权】不变；关掉、授权没完成之后的提示和出路与没授权过的一样 |
| 去授权（示意） | 改进稿 `buy-flow` · `auth-away` | 点【去授权】后离开凑狸，在平台 App 或授权网页完成授权 | 平台和系统绘制，凑狸不画；「授权完成」回来先确认授权结果再接着走下单须知，「没有完成」（取消、失败、超时）回来确认结果后出「授权未完成」；两条路都留在原商品 |

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 半屏 | `AuthSheet`（标题前 32px 平台官方图标，授权是平台标识的用途之一；三条说明放在浅灰圆角说明盒里，右上角有关闭钮，照定稿 ProductAuthSheet-v2，2026-12-06 改进稿恢复） | auth_tips、auth_methods | 主按钮按 `auth_methods` 顺序执行（两种方式都实现，BR-ID-17 细则）；关闭（右上角、下滑、点外面）→ 「关闭授权说明后的提示」 |
| 自动弹出次数 | 本地计数 | 平台 × 本次使用 | 点购买和点【进店】拉起的自动弹出合起来算，次数上限与清零条件只按 BR-ID-18；到了上限直接出「未授权将无法获得返利」，【重试】仍可打开本半屏；关掉提示、点【先不买了】（D-09）都不改变没授权的状态，直到授权完成 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 说明正文 | `config.auth_tips[platform]`（后台下发） |
| 错误 | BR-TEXT-14 表 A 30101、30102、30111 |
| 标题 | 没授权用表 A 30101（拼多多 30111），授权已失效用表 A 30102（2026-12-06 改进稿 `auth-expired` 补画，定稿只画了 30101 一种） |
| 授权回来等结果 | 表 C `auth.confirming`（淘宝、拼多多同用，X-19） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getUnionAuthUrl | 需要重新取授权链接时 | 30101、30102、30153、50301 |
| bindUnion | 授权回调后 | 20001、30101、30102、30104、30151、30153、10405 |

## 6. 稿上没画、实现要做的

半屏打开时读屏焦点落在标题；大字号与矮屏按适配稿 `AdaptShortAuthSheet`（证据稿，不在本批）。

授权确认结束要播报结果；关闭后焦点回到触发的控件（2026-12-06 改进稿读屏属性类，V-3，转开发验收）。

## 7. 待定与不一致

- 无。
