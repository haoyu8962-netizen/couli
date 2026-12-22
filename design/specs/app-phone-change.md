# 更换手机号（App 原生，`Settings` 子页）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 路由：无独立路由（设置「账号与安全 → 手机号」进入，已绑手机时；未绑走 [app-bind-phone.md](app-bind-phone.md)）；去哪：成功【完成】回 `Settings`；44001 联系客服申诉
- 需求：01 §4.2 `Settings` 行；F-ACC-07、F-ACC-11；规则只引编号：BR-ID-05、BR-ID-06、BR-ID-08 细则「绑定业务摘要」、BR-ID-10 细则「敏感操作的幂等键」、BR-ID-36 细则「被拦截请求申诉」、03 §4.2（不自动恢复的操作、未决键）；验收：AC-ACC-11（同号规则）、AC-S1-158、AC-S1-185；任务：APP-05、APP-12、HM-08
- 可参考的已合并页面：登录 v2 验证码组件、第 2 批提现待确认与二次验证（原生仓库派发前核对）
- 是否资金或归属页面：否（账号安全操作，需二次验证与幂等键）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 第 1 步：当前手机号 | PhoneChange-v2.dc.html（06689b1b2e6a） | 进页 | getMe（脱敏号码）；【获取验证码】调 sendSmsCode（purpose=step_up，action=phone_change） |
| 第 1 步：验证码 / 验证码错误 | PhoneChangeCode.dc.html（bf63d29641fb）、PhoneChangeCodeError.dc.html（dc353f9bc7b4） | 发码成功 / 20002 | 输满调 stepUp → step_up_token；20002 时格子清空标红 |
| 第 2 步：新手机号 | PhoneChangeNew-v2.dc.html（958c4eb18418） | step_up_token 取得 | 本地；空输入时按钮置灰；sendSmsCode（purpose=bind） |
| 第 2 步：验证码 | PhoneChangeNewCode.dc.html（95be8b1f7110） | 发码成功 | 输满调 bindPhone（X-Step-Up-Token、Idempotency-Key） |
| 提交时二次验证 | PhoneChangeStepUp.dc.html（031a6f737df6） | bindPhone · 10003（token 过期） | `StepUpSheet` 后沿用原键重发（03 §4.2） |
| 暂不支持自助更换 | PhoneChangeDisabled.dc.html（7c479c1ac3fd） | 30414：第 1 步 sendSmsCode（step_up / phone_change）、stepUp（phone_change）或第 2 步 bindPhone 返回（见 §7） | 30414 |
| 新号被安全校验拦下 | PhoneChangeNewBlocked-v2.dc.html（068487a6e280） | 44001 | 【知道了】为主、【联系客服申诉】为次 |
| 更换成功 / 放弃时上一次已完成 | PhoneChangeDone.dc.html（d429b1bd346a）、PhoneChangePendingCompleted.dc.html（935e6671687a） | bindPhone · 200 / 放弃时得知原请求已成功 | 重取 getMe；后者先轻提示 `pending_confirm.already_done` |
| 上一次提交结果未知 | PhoneChangePendingConfirm-v2.dc.html（76178da9c4c0） | 未决键存在（BR-ID-10 细则） | 本地未决键；【确认】用原键重发 bindPhone |
| 放弃请求在途 | PhoneChangePendingBusy-v2.dc.html（c5d9da8ff774） | abandonIdempotencyKey 在途 | 两个动作都置灰 |
| 确认不了（保持待确认） | PhoneChangePendingStill-v2.dc.html（b31394852826） | 重发仍无终结结果 | 保持待确认 |
| 放弃（二次确认）/ 已放弃 | PhoneChangePendingAbandonConfirm-v2.dc.html（ffc09ec43ebc）、PhoneChangePendingAbandoned-v2.dc.html（ba5405f73f07） | 点「放弃」/ abandonIdempotencyKey 得到已作废 | 本地确认框；已作废后回第 1 步并轻提示 |
| 待确认其他结果一览 | PhoneChangePendingStates.dc.html（926237f1c107） | ① 放弃得到 40901；② 确认得到 20903 | abandonIdempotencyKey · 40901；bindPhone · 20903 |
| 深色 | PhoneChangeCodeDark.dc.html（ed623ffa34a1） | 系统深色 | 同第 1 步验证码 |

## 2. 组件

步骤条「验证当前手机号 → 验证新手机号」；`CodeInput`（6 格，格高与圆角同登录 v2 r6，输满自动提交）+ 倒计时 + 求助入口；`StepUpSheet`（标题下一行本次操作摘要）；待确认卡（`pending_confirm.*`）+ 下方表单置灰；44001 弹窗。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 倒计时、求助入口 | BR-TEXT-14 表 C `login.code.countdown`、`login.code.help_entry` |
| 待确认卡 | 表 C `pending_confirm.title`、`.phone_change.desc` / `.action`、`.abandon`、`.abandon.confirm` / `.ok` / `.cancel`、`.abandon_busy`、`.abandoned`、`.already_done`、`.cannot_confirm`、`.retry_later` |
| 被拦 | 表 C `phone_change.risk_blocked.desc`、`cs.appeal_entry`；表 A `error.44001` |
| 错误 | 表 A `error.10003`、`.20002`、`.20003`、`.20903`、`.30414`；30411 用表 B 的场景子键 `error.30411.phone_change` |
| 步骤名、各说明句、二次验证摘要、成功页说明句 | `phone_change.*`、`step_up.summary.phone_change` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| sendSmsCode | 两步各发码 | 20001、44001、44003、42901、10405；第 1 步（step_up / phone_change）另有 30414 |
| stepUp | 第 1 步输满 | 20001、20002、20003、10405、30414 |
| bindPhone | 第 2 步输满、待确认【确认】 | 10003、20002、20003、20903、30411、30414、44001、10405 |
| abandonIdempotencyKey | 待确认「放弃」 | 20001、40901、10405 |

## 6. 稿上没画、实现要做的

原幂等键恢复、请求在途双按钮禁用、终结与非终结结果分流、换账号隔离（BR-ID-10 细则）；验证码错误与按钮禁用原因的读屏顺序；键盘与安全区遮挡。开关：`account.phone_change_enabled`（服务端判定，关闭时返回 30414；`/v1/config` 另有只作展示的客户端副本，见 §7）。样例号码只用脱敏写法（138****5678 当前、139****1234 成功、136****4411 被拦，`sample-data.md` §12）。

## 7. 待定与不一致

- 换号开关关闭时的 30414（2026-11-20 同步；BR-ID-05、BR-ID-06 细则，04 §6.1，编排裁定 D10-2189）：二次验证发码（`POST /v1/auth/sms-codes` purpose=step_up、action=phone_change）、二次验证（`POST /v1/auth/step-up` action=phone_change）与换号提交（`POST /v1/me/phone`）三处都可能返回，服务端实现任务 B1-20b；本页任一处收到都进「暂不支持自助更换」状态（画板不变）。开关的判定只在服务端；`/v1/config` 的 `features.account.phone_change_enabled` 是只作展示的客户端副本，缺键与为 false 时设置页怎样处理见 BR-ID-06 细则。本规格 2026-10-21 写的「不下发客户端、30414 只能在第 2 步提交时得到」已被 2026-10-22 CT-26e 与本次同步取代。界面行为随 B1-20b 与 APP-13a-2 落地。
- 自助换号成功后的会话（2026-11-20 同步；BR-ID-06 细则，编排裁定 D10-2192）：该账号其他设备的会话失效，当前设备保留、不需要重新登录；成功页不提示「请重新登录」，【完成】照旧回 `Settings`。其他设备的被动退出按 BR-ID-07，随 B1-20b 与 APP-13a-2 落地。新号等于当前号时 bindPhone 返回 20001（`data.fields=[phone]`，BR-ID-06 细则，编排裁定 D10-2216），画板没有画，提示方式随 APP-13a-2 落地。
- 换手机号遇到 30411「…可退出后用手机号登录」不贴切，用子键 `error.30411.phone_change`（08 已补，2026-10-21）。
- 跨批：二次验证格子规格（第 2 批 `WithdrawStepUp-v2` 与本页不同）、44001 弹窗按钮主次（第 2 批相反）、待确认卡「提交时间」过去时间写法 BR-TEXT-11 未列，随各批定稿统一，待上游。
