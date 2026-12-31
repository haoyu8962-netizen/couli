# 下单须知浮层 JumpTip（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 路由：`JumpTip`（auth login；参数 `platform`；入口 in_app）；从哪来：购买链路首次外跳前（每用户每平台一次，BR-ATTR-21）；去哪：继续外跳（[app-product-buy.md](app-product-buy.md)）
- 需求：01 §4.2 `JumpTip` 行、F-LINK-06、F-LINK-07；验收：AC-LINK-06、AC-LINK-07（同号规则）；任务：05 APP-06 / HM-05
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：否（提示归属注意事项，不改归属）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 下单须知 | ProductJumpTip-v2.dc.html（9e7c4f55ce6e） | 该平台首次外跳前，服务端没有已读记录（BR-ATTR-21） | getTips（`jump_tip` 按平台）；看过后 markTipRead |
| 深色 | ProductJumpTipDark.dc.html（b6745d708110） | 系统深色（00 D35） | 同浅色 |
| 下单须知（v3 详情上重出） | 改进稿 `buy-flow` · `tip`；先出须知、价格没复核上的提示留到打开时再出：`cached-tip`、`cached-tip-go`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | 同第一行；任何「接着去买」的按钮（授权完成后、改价后【继续购买】、各处【仍去购买（无返利）】）都先看是否已读，没读过先出本浮层 | 同第一行 |
| 不出须知的两种 | 改进稿 `buy-flow` · `noapp`（没装淘宝时点【复制淘口令】）、`noapp-shop` / `browser-shop`（进店） | 没装淘宝点【复制淘口令】：直接复制，不出须知、不计已读（BR-ATTR-21 细则，负责人 2026-12-04 定，D-20，`docs/changes/20261206-App界面二次改进稿回写.md`）；【进店】不出须知、不计已读（BR-ATTR-21 进店例外） | 本地 |

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 浮层 | `JumpTip`（纯文字标题，标题前不放平台图标；两条要点用中性圆点，不用绿色对勾、红色叉号，照定稿 ProductJumpTip-v2，2026-12-06 改进稿恢复）；右上角加关闭钮（改进稿自行取舍：每一步都能关，与授权说明半屏一致） | platform | 主按钮继续外跳并记已读，点了就记，之后即使在「正在打开」里取消，再点购买也不再出现；只是关掉（右上角关闭、下滑、点外面）不记已读，留在原商品、不外跳，下次点购买还会出现；按钮文案按画板与 §3 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 须知正文 | BR-TEXT-12 细则「JumpTip」段（正文至少一句；有效天数和几句丢单提醒写不写，按 `jump_tip.<platform>.claims_enabled`） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getTips | 外跳前判断是否展示 | — |
| markTipRead | 点主按钮（body 带 platform） | 20001、10405 |

外跳与 `link_jump` 上报在购买链路。设置页「重新显示下单须知」（resetTip）见 [app-settings.md](app-settings.md)。

## 5. 权限点与开关

`jump_tip.<platform>.claims_enabled`（默认 off；未验证平台不展示有效天数，也不写丢单提醒）。

## 6. 稿上没画、实现要做的

浮层打开时读屏焦点落在标题；大字号时正文可滚动、按钮固定在底部。

## 7. 待定与不一致

- 设计自定（可微调）：右上角关闭钮是 2026-12-06 改进稿加的（定稿 ProductJumpTip-v2 没有），关掉不记已读；深色稿这一轮没有重出，版式同浅色。
