# 账号注销 DeleteAccount（App 原生）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 路由：`DeleteAccount`（auth login，入口 in_app / push，M-公开，`agent_guide_account: delete`）；从哪来（前三处的入口只在公开版，BR-ID-27 细则）：设置「账号与安全」、账号状态页底部出口、强更页「注销账号 / 撤销注销」（受限会话，BR-ID-01 细则）、冷静期内被拦的写操作；去哪：`Withdraw`（去提现，什么时候有按 BR-TEXT-14 表 C「注销页·页头与资金区」）、`BindPhone`（去绑定手机号，什么时候有按同表「注销页·标题、勾选句与绑手机入口」）、`Settings`（撤回成功）、联系客服、返回来源页
- 需求：01 §4.2 `DeleteAccount` 行、J9；F-ACC-07、F-ACC-10；规则只引编号：BR-ID-08、BR-ID-10 细则「敏感操作的幂等键」、BR-ID-27（细则）、BR-ID-28、BR-ID-29、BR-ID-31、BR-TEXT-01「待抵扣」、BR-TEXT-11、BR-TEXT-23 DELETION_PROGRESS、03 §10.2 `AgreementCheckRow`；验收：AC-ACC-10（同号规则）、AC-S1-99、AC-S2-46、AC-S2-58、AC-S2-60、AC-S1-158、AC-S1-185；任务：APP-13、HM-10
- 可参考的已合并页面：第 2 批提现待确认与二次验证（原生仓库派发前核对）
- 是否资金或归属页面：是（放弃余额与预估收益）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 说明与条件确认 | DeleteAccount-v2.dc.html（371ecc47572b） | 未申请 | getDeletion · 200；getWalletSummary（封禁的人取 getMe · balance）；勾选后【申请注销】 |
| 有待扣回金额 | DeleteAccountNegative-v2.dc.html（1ca649a456cb） | 进页时余额为负（BR-ID-27 细则） | getWalletSummary · negative_fen（封禁的人取 getMe · balance.available_fen）；【申请注销】置灰；点申请时服务端仍返回 30416 |
| 申请时二次验证 | DeleteAccountStepUp.dc.html（63bf596b958f） | 点【申请注销】（已绑手机） | sendSmsCode（purpose=step_up，action=account_deletion）→ stepUp → requestDeletion |
| 未绑手机号的二次验证 | DeleteAccountStepUpOauth.dc.html（ce074581758c） | 账号未绑手机（BR-ID-08） | createOauthAttempt（purpose=step_up）→ 本端支持的第三方重新授权 → stepUp |
| 冷静期中 | DeleteAccountCooling-v2.dc.html（3c3156102d4f） | getDeletion · status 为冷静期 | apply_at、cooling_until、can_cancel；【撤回注销】调 cancelDeletion |
| 其他结果一览（设计证据） | DeleteAccountStates.dc.html（0ed5176bb8ab） | ① 30412；② 从账号受限页、强更页进入，或现在提不了（不显示去提现）；③ 冷静期已过撤回得到 10007；④ 20004 identity_mismatch；⑤ 20004；⑥ 本端不支持账号的登录方式 | requestDeletion · 30412；cancelDeletion · 10007；stepUp · 20004 |
| 上一次申请结果未知 | DeleteAccountPendingConfirm-v2.dc.html（9c3174aed2f9） | 未决键存在 | 本地未决键；【确认】用原键重发 requestDeletion |
| 放弃（二次确认） | DeleteAccountPendingAbandonConfirm-v2.dc.html（85fe5468cbb2） | 点「放弃」 | 本地确认框 |
| 确认请求在途 | DeleteAccountPendingBusy-v2.dc.html（49afc2baf819） | 请求在途 | 两个动作都置灰 |
| 确认没有结果 | DeleteAccountPendingStill-v2.dc.html（ed50b3a0d6fc） | 重发仍无终结结果 | 保持待确认 |
| 已放弃 | DeleteAccountPendingAbandoned-v2.dc.html（e8bdc555f5f0） | abandonIdempotencyKey 得到已作废 | 恢复申请入口，勾选重置 |
| 放弃时已受理 | DeleteAccountPendingCompleted-v2.dc.html（2a30895156fa） | 放弃时得知原申请已成功 | 进冷静期页 |
| 待确认其他结果一览 | DeleteAccountPendingStates.dc.html（06e9e6f551af） | ① 放弃得到 40901；② 确认得到 20903 | abandonIdempotencyKey · 40901；requestDeletion · 20903 |
| 深色（说明 / 冷静期） | DeleteAccountDark.dc.html（c06a134335b2）、DeleteAccountCoolingDark.dc.html（7c0857aaf286） | 系统深色 | 同上 |
| 被系统撤销 | MessagesDeletionNegative.dc.html（ff02dd421775，登记在 [app-messages.md](app-messages.md)） | 冷静期满时余额为负 | 站内信 |

## 2. 组件

资金区（可提现余额、预估收益 +「去提现」，命中区 44）；注销须知列表（「查看完整《注销须知》」先不显示，BR-TEXT-14 表 C）；`AgreementCheckRow`（圆形、默认不勾选、命中区 44）；`StepUpSheet`（标题下一行本次操作摘要）；冷静期时间线（时间写法 BR-TEXT-11）；待确认卡（`pending_confirm.*`）。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 待确认卡 | BR-TEXT-14 表 C `pending_confirm.title`、`.deletion.desc` / `.action`、`.abandon*`、`.abandon_busy`、`.abandoned`、`.already_done`、`.cannot_confirm` |
| 错误 | 表 A `error.10003`、`.10007`、`.20004`、`.20903`、`.30412`、`.30416`；表 B `error.20004.identity_mismatch` |
| 金额术语 | BR-TEXT-01（「待抵扣」等） |
| 顶部提示、资金区说明、须知、负余额说明卡、申请与待确认、冷静期各句、二次验证摘要、本端不支持的句子 | BR-TEXT-14 表 C `deletion.top_notice`、`deletion.funds.*`、`deletion.notice.*`（须知六条正文待法务定稿）、`deletion.negative.desc`、`deletion.agree_hint` / `deletion.apply` / `deletion.pending.*`、`deletion.cooling.*`、`deletion.timeline.*`、`step_up.summary.deletion`、`step_up.oauth.*`、`step_up.no_available_method`、`deletion.go_bind_phone`；画板文案与 08 不一致时以 08 为准（2026-11-05 更正，原写「08 无键，用画板文案，待回写」已过时） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getDeletion / requestDeletion / cancelDeletion（均已实现） | 进页 / 二次验证后 / 【撤回注销】 | requestDeletion：10003、20903、30412、30416、10010；cancelDeletion：10007 |
| getWalletSummary、getWithdrawRules | 进页先调 getMe。`risk` 是封禁、或封禁后申诉中的，这两个都不调（10006 白名单里没有，BR-ID-31），金额取 getMe 的 `balance`；从强更页进来的（受限会话）只调前一个；其余两个都调。规则接口答 `can_withdraw`=true 才写「建议先提现」、显示【去提现】，别的情况都不写（BR-TEXT-14 表 C「注销页·页头与资金区」）。钱包汇总没取到时，资金区按加载失败写（同表 `state.load_failed.*`） | 无业务码 |
| sendSmsCode、stepUp、createOauthAttempt | 二次验证 | 20002、20003、20004、50305 |
| abandonIdempotencyKey | 待确认「放弃」 | 40901 |

## 6. 稿上没画、实现要做的

勾选与置灰原因的读屏播报；原幂等键恢复与换账号隔离；封禁用户从账号状态页进入时返回回账号状态页；冷静期内被拦写操作直接跳本页、不弹提示。开关：入口只在公开版（BR-ID-27 细则）；强更受限会话 `deletion_only` 可调 getMe、requestDeletion（契约 x-session-scopes）。画板上的金额、时间与须知条目为样例与版式稿（须知全文待法务定稿）。

## 7. 待定与不一致

- 须知第 6 条「有进行中的提现时不能申请」对封禁用户（提现被人工冻结，不返回 30412，BR-ID-31）不适用，正式文本由法务定稿时处理，待上游。
- 30416 与 cancelled_negative 模板「后续返利抵扣回正」与 BR-TEXT-01「待抵扣」释义不一致，待上游（08 内部同步）。
- 没有可用的二次验证方式时的提示已有键 `step_up.no_available_method`（BR-TEXT-14 表 C），可关（2026-11-05 核对）。
- 冷静期一句：画板（含深色、负余额、二次验证、待确认各态）里的「冷静期内账号只能查看，不能领券购买、提现和邀请好友」以 08 `deletion.cooling.readonly_note` 为准（2026-11-05 起「不能购买、提现和邀请好友」，购买按钮不再叫「领券购买」），画板下次改稿时同步（`docs/changes/20261105-商品详情v3定稿.md` §7 待跟进第 7 项）。
- 余额摘要是否含预估收益：README 待回写项；核对 2026-10-21 契约 `MeBalance` 已有 `estimated_total_fen`，由编排确认后可关。
