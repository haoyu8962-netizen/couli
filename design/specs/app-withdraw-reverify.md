# 核实身份（旧号提现加验页，App 原生）

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`Reverify`（native，auth login，无参数，入口 in_app；CT-26c，2026-10-23）；从哪来：`Withdraw`、`PayoutAccount`、`RealName`、注销页、绑定第三方身份时服务端返回加验码与 `data.method`；去哪：通过后回到原页面、保留已输入内容、由用户重新操作；`manual` 打开企业微信客服
- 需求：规则只引编号：BR-WDR-01 细则「旧手机号被二次放号时的提现加验」（判定、位置与有效期、加验依据、清除标记只走人工、客户端、启用）、BR-WDR-03 ③b、BR-WDR-07 细则「前置步骤的回流」、BR-ID-25、BR-ID-44（2026-10-22 自 BR-ID-06 细则「客服代办换号」拆出）；验收：10 未立用例（启用时由契约线随本项补）；任务：05 APP-09 / HM-08（启用前不做）
- 可参考的已合并页面：无
- 是否资金或归属页面：是（提现与收款账号的前置校验）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 输入身份证号 | WithdrawReverifyId.dc.html（51b1be2b792d） | data.method=id_number（打标前已实名） | 10010（按 `data.method`）；getReverify 取方式，身份证号交 reverifyByIdNumber，第三方授权交 reverifyByOauth |
| 用已绑定的第三方账号重新授权 | WithdrawReverifyOauth.dc.html（bafdb11d6142） | data.method=oauth（未实名、打标前已绑第三方身份）；示例为微信，Apple、华为同版式 | 同上 |
| 需要人工核实 | WithdrawReverifyManual.dc.html（fe3e214a7f3c） | data.method=manual：两样都没有、当天自助连续失败达到上限、受限会话里申请注销（BR-WDR-01 细则） | 同上 |
| 提交中、比对不一致 | 不适用（无画板） | — | 比对不一致 20005（带 `data.fail_limit`、`data.fail_remaining`） |
| 深色 | 无深色稿（按令牌推导，00 D35） | — | — |

画板上的说明与输入示例为样例；开关 `withdraw.dormant_reverify_days` 启用前保持关闭，用户看不到本页。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 页面骨架 | 同 `RealName`：顶部说明卡 + 按 data.method 换内容 + 底部主按钮；标题「核实身份」，不说明判定原因 | data.method | — |
| 身份证号 | 输入框 + 比对说明 | — | 只与已存实名比对，不另调二要素接口 |
| 第三方授权 | 按钮（只写文字，微信图标入库后加） | provider | 拉起对应第三方授权；不签发 step_up_token、不代替二次验证 |
| 人工 | 说明 +【联系客服】 | `/v1/config.kf` | 未安装微信按 `cs.wechat_unavailable` |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 全部文案（标题、说明卡、输入提示、比对说明、连续失败提示、授权说明、人工说明、按钮） | `reverify.*`（08 BR-TEXT-14） |
| 客服 | `cs.wechat_unavailable`、`cs.copy_link`、`cs.go_help` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getReverify / reverifyByIdNumber / reverifyByOauth | 进页取方式 / 身份证比对 / 第三方核对 | 10010、20001、20004、20005、50305、10405 |
| createOauthAttempt | oauth 方式拉起授权前（purpose=reverify） | 10001、20001、50001、10405 |

## 5. 权限点与开关

`withdraw.dormant_reverify_days`（三端支持本页后才启用，取值按 BR-WDR-01 细则）。

## 6. 稿上没画、实现要做的

通过后的回流与已输入内容保留；受限会话里不提供自助加验；读屏顺序与错误关联。

## 7. 待定与不一致

- 已解决（CT-26c，2026-10-23；接口已实现，三端支持本页前开关 `withdraw.dormant_reverify_days` 保持 0）。原写：本页没有路由名，加验错误码、`data.method`、身份证比对与第三方核对的接口及 createOauthAttempt 的用途都未定义（BR-WDR-01 细则「启用」写明由契约线定义）；定义前本页不实现。
- 已解决（08 已补 `reverify.*`，2026-10-21）：本页全部文案是设计起草的措辞，需建键。
