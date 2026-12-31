# 联系客服（App 原生半屏，不是独立路由）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 路由：无独立路由；「联系客服」入口在「我的」宫格、帮助中心底部、账号状态页、授权管理（被停用）、44001 弹窗等，点了直接打开企业微信客服（H5 内经桥 `cs.open`）；只有打不开或没装微信时才出本页的半屏
- 需求：01 §4.2 `CsVerify` 行（作废说明：联系客服直接跳企业微信）；F-ACC-15（作废，编号保留）；规则只引编号：BR-ID-40、BR-TEXT-18、BR-ID-04 细则（未装微信）；验收：AC-S1-88、AC-S1-134、AC-S1-158、AC-S1-185；任务：APP-12、HM-08
- 可参考的已合并页面：原生三端仓库派发前核对
- 是否资金或归属页面：否

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 打不开时（可重试） | CsOpenFailed-v2.dc.html（5950e9599fd2） | 拉起企业微信失败（`cs.open` 返回 opened=false） | 本地；客服链接取 `/v1/config.kf.url`（缺失用上次成功的配置，真没有链接时不显示【复制客服链接】） |
| 未安装微信 | CsWechatMissing-v2.dc.html（b6c6f54eac7e） | 本机没装微信 | 本地 |
| 深色 | CsWechatMissingDark.dc.html（6b8302b82807） | 系统深色 | 同未安装微信 |
| 正常 | 不适用（直接跳企业微信，不出页面） | 已装微信、拉起成功 | — |

背后的「我的」页同 [app-me.md](app-me.md) 已登录稿。作废不实现：`CsHandoff`（打开前确认半屏）、`CsVerify*`、`MessagesCsVerify`。

## 2. 组件

半屏：标题 + 说明 + 安全提示句 + 按钮（打不开时【重试】【复制客服链接】【去帮助中心】；未装微信时【复制客服链接】【去帮助中心】）；什么时候不显示【复制客服链接】【去帮助中心】按 BR-TEXT-14 表 C `cs.copy_link` / `cs.go_help` 一行。复制成功轻提示后留在半屏。企业微信、微信的官方图标未入库，只写文字。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 未装微信说明 | BR-TEXT-14 表 C `cs.wechat_unavailable`（没有客服链接时 `.no_link`） |
| 按钮与复制成功 | 表 C `cs.copy_link`、`cs.go_help`、`cs.copy_link.done` |
| 打不开时标题与说明、安全提示句 | `cs.open_failed.*`、`cs.no_code_notice` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getConfig | 启动时已取（本页读 kf.url） | — |

客服链接不带账号与设备标识（AC-S1-134）。

## 5. 权限点与开关

无。

## 6. 稿上没画、实现要做的

半屏焦点进入与关闭回到「联系客服」入口；复制成功读屏播报；没装微信的判定按端（BR-ID-04 细则同一判定）。

## 7. 待定与不一致

- 表 C `cs.copy_link` / `cs.go_help` 的用途写「只在未安装微信的提示里出现」，打不开时的半屏也用，08 已于 2026-10-21 扩大用途（已解决）。
- 基本模式不显示「联系客服」（微信 SDK 未初始化），见 [app-help.md](app-help.md) §2。
- 契约 `texts.default.json` 已收录 `cs.copy_link.done`；企业微信、微信官方图标待负责人提供（`design/icons/platform/README.md`）。
