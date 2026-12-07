# 授权管理 AuthManage（App 原生）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 路由：`AuthManage`（auth login，入口 in_app / push，不能由深链打开，`agent_guide`）；从哪来：设置「账号与安全」、「我的」「更多服务」里的「授权管理」格（二次改进稿 `pages/me` · `to-auth`，返回回到「我的」）、Agent 页面引导卡；去哪：与购买同一授权流程（`AuthSheet` / 淘宝备案、拼多多备案），授权完回本页刷新、不重放购买；联系客服
- 需求：01 §4.2 `AuthManage` 行；F-LINK-03；规则只引编号：BR-ID-17 细则「授权管理页」、BR-ID-18、BR-ID-19、BR-ID-22、BR-ID-24、BR-TEXT-24、03 §10.2 `PlatformBadge`；验收：AC-S1-102、AC-S1-146、AC-S1-158、AC-S1-185；任务：APP-06、HM-05
- 可参考的已合并页面：原生三端仓库派发前核对
- 是否资金或归属页面：是（授权决定后续订单归属的前提）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 正常 | AuthManage-v2.dc.html（27895b9a387e） | 进页 | listUnionBindings · 200（items[].platform、status）；样例为淘宝已授权、拼多多未授权 |
| 淘宝返利被停用 | AuthManageBlocked-v2.dc.html（b02f974f1acf） | 该平台被停用 | listUnionBindings；不给【去授权】，给【联系客服】（表 A 30153） |
| 其他结果一览（设计证据） | AuthManageStates.dc.html（cf4f7c368755） | ① 授权完成回来刷新；② 站长授权暂不可用；③ 30151 | ① listUnionBindings；② getUnionAuthUrl · 30101 / 30102 reason=auth_unavailable（不拉起授权、不外跳）；③ bindUnion · 30151（保持未授权） |
| 深色 | AuthManageDark.dc.html（11247c64a9e4） | 系统深色 | 同正常；平台图标按图片处理 |
| 授权中途取消 | 不适用（无画板） | 用户取消或未完成 | 保持「未授权」，不另提示（BR-ID-18） |
| 加载失败 / 断网 | StateLoadFailed.dc.html（51a3fe3f7729）、StateNetworkError.dc.html（e8acc440f144） | 请求失败 / 无网络 | 50001；本地 |
| 看状态（二次改进） | 改进稿 `pages/auth-manage` · `default`、`all`、`none`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | 进页；未授权的行在平台名下面多一句用途说明（`auth_manage.purpose`，第 3 节） | listUnionBindings |
| 点【去授权】 | 改进稿 `pages/auth-manage` · `away`（同上） | 打开平台授权页（平台绘制，稿上只是示意） | getUnionAuthUrl |
| 授权回来 · 确认中 | 改进稿 `pages/auth-manage` · `checking`（同上） | 凭证已提交、服务端结果未到；淘宝、拼多多同用（X-19）；状态字仍是「未授权」，【去授权】收起 | bindUnion 等待中（BR-ID-17 细则「授权结果只以服务端响应为准」） |
| 授权完成回来 | 改进稿 `pages/auth-manage` · `done`（同上） | 服务端确认绑定成功；不重放购买 | listUnionBindings |
| 授权回来 · 确认没有结果 | 改进稿 `pages/auth-manage` · `check-failed`（同上） | 提交绑定后没有拿到结果；状态按服务端上一次给的写「未授权」，【去授权】可再点 | bindUnion 超时或连接中断 |
| 授权回来 · 授权已过期、凭证无效 | 改进稿 `pages/auth-manage` · `expired`、`cred-invalid`（同上） | 服务端返回 30104 / 30104 reason=credential_invalid；状态字保持「未授权」，【去授权】可再点（重新取授权信息发起，不沿用这次的凭证） | bindUnion · 30104 |
| 中途取消、暂时授权不了、账号绑不上 | 改进稿 `pages/auth-manage` · `cancelled`、`unavail`、`conflict`（同上；定稿 AuthManageStates ①②③ 做成可点） | 同上面「其他结果一览」与「授权中途取消」两行 | 同左 |
| 淘宝返利被停用（二次改进） | 改进稿 `pages/auth-manage` · `blocked`（同上） | 同定稿 AuthManageBlocked-v2：状态字仍写「未授权」（D-22，负责人 2026-12-04 定照 08） | listUnionBindings |
| 加载中、加载失败、没有网络 | 改进稿 `pages/auth-manage` · `loading`、`failed`、`offline`（同上） | 首次加载；请求失败；断网且没有缓存 | 本地 |

## 2. 组件

| 区域 | 组件（03 §10.2） | 数据 | 交互 |
| --- | --- | --- | --- |
| 平台行 | `PlatformBadge`（20px 官方图标，读屏读平台中文名）+ 状态「已授权 / 未授权」+【去授权】 | platform、status | 【去授权】只能由用户点击发起（routes.json 注）；不显示淘宝账号名、昵称、头像 |
| 平台行（2026-12-06 二次改进稿补充） | 同上；「已授权」带对勾图标，不只靠颜色区分；【去授权】是行内描边次级按钮（两个平台都未授权时也不并排两个实底主按钮）；未授权时平台名下面一行用途说明 | platform、status；用途说明用文案键 `auth_manage.purpose`（第 3 节） | 状态字只有「已授权 / 未授权」（BR-ID-17 细则，负责人 2026-10-03 定），被停用时也写「未授权」（D-22）；用途说明只在未授权时出现，授权成功后和【去授权】一起消失；确认中时【去授权】的位置换成 `auth.confirming` 一句（390 宽与平台名同一行，放不下时整段换到平台名下面），不露出【去授权】、发不出第二次 |
| 底部说明 | 一行说明 | — | 不支持自助更换授权的淘宝账号（BR-ID-19） |
| 结果提示 | 轻提示 | 错误码 | 不出购买类按钮 |
| 授权回来的结果（2026-12-06 二次改进稿） | 轻提示 | bindUnion 结果 | 确认没有结果、授权已过期、凭证无效与账号绑不上同一呈现：只出一句、状态字保持「未授权」、【去授权】可再点；结果只以服务端响应为准（BR-ID-17 细则）。确认中的状态按平台记在全局，离开再进来仍是确认中；结果到达时只刷新当时在最上面的那一页，用户已不在本页时不出轻提示，再进来显示结果后的样子 |
| 停用提示 | 一行红底说明 +【联系客服】 | status=blocked | 不给【去授权】（BR-ID-17 细则、表 A 30153） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 标题、状态、按钮 | BR-TEXT-14 表 C `auth_manage.title` / `.status.authorized` / `.status.unauthorized` / `.action.authorize` |
| 底部说明 | 表 C `auth_manage.rebind_note` |
| 被停用 | 表 A `error.30153` |
| 暂不可用 | 表 B 场景子键 `30101.auth_unavailable.auth_manage` / `30102.auth_unavailable.auth_manage`（2026-12-06 改：原写购买路径的 `error.30101.auth_unavailable`、`error.30102.auth_unavailable`；08 已为本页登记专用句，`gaps.md` X-5 按 08） |
| 绑定冲突 | 表 B 场景子键 `30151.auth_manage`，键缺失时回落表 A `error.30151`（2026-12-06 改，同上 X-5） |
| 授权回来 · 确认中 | 表 C `auth.confirming`（淘宝、拼多多同用，`gaps.md` X-19） |
| 授权已过期、凭证无效 | 表 A `error.30104`、表 B `error.30104.credential_invalid` |
| 确认没有结果 | 表 C `state.timeout`（轻提示） |
| 加载中、加载失败、没有网络 | `state.loading`（骨架读屏）；`state.load_failed.title` / `.desc` + `state.retry`；`net.unavailable` / `net.unavailable.desc` + `state.retry`（表 C 通用状态键） |
| 未授权行的用途说明（2026-12-06，二次改进稿） | 表 C `auth_manage.purpose`（2026-12-06 另立键，带平台名变量；不取 `config.auth_tips[platform]` 的首句，见第 7 节） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| listUnionBindings | 进页、授权回来 | 10001 |
| getUnionAuthUrl | 点【去授权】 | 30101、30102、30153、50301 |
| bindUnion | 授权回调后 | 20001、30101、30102、30104、30151、30153、10405 |

## 5. 权限点与开关

平台状态与站长授权按 `/v1/config.features.platform_status` 与 BR-ID-24；京东无需用户授权，不列行（BR-ID-22）。

能力前提（2026-12-06，取二次改进稿 `pages/auth-manage` 的前提）：淘宝、拼多多授权要等 `规划/09` CAP-TB-05、CAP-PDD-05 实测通过、负责人确认后才对用户开放（BR-ID-17；状态以 09 为准，不写成已验证），鸿蒙上的淘宝授权另看 06 Q-G11；开放前【去授权】及授权回来的各种结果（含「暂时授权不了」「账号绑不上」）都不会遇到。

## 6. 稿上没画、实现要做的

授权回跳（`apps.json` 入站回调）后刷新与焦点；授权状态读屏；从 Agent 卡片打开时先过统一入口守卫（03 §4.4）。

二次改进稿（2026-12-06 回写）另要做、要验的：

- 授权回来的结果都以服务端响应为准：确认中、确认没有结果、授权已过期、凭证无效四种都保持「未授权」，后三种【去授权】可再点（每次重新取授权信息）；没有可换的授权方式时按 BR-ID-18 的授权失败处理（改进稿没有单画）。
- 确认中按平台记在全局：离开本页再进来仍是确认中，不露出【去授权】；结果到达时用户在别的页，只改授权状态、不出轻提示。
- 确认结束要播报结果；返回回到来路页（从「我的」进来回「我的」）。
- `unavail`、`check-failed` 等轻提示出现时不得遮住平台名和状态字（`gaps.md` V-2，真机验收）。

## 7. 待定与不一致

- `30101.auth_unavailable`「淘宝暂时无法下单…」与 30151「…本次购买无法获得返利」都按购买写，用在授权管理页不贴切，建议加授权管理页子键，待上游（BR-TEXT-14）。（已解决：08 2026-10-21 已登记场景子键 `30101.auth_unavailable.auth_manage`、`30102.auth_unavailable.auth_manage`、`30151.auth_manage`，第 3 节 2026-12-06 改引，`gaps.md` X-5）
- 已定（2026-12-06 回写，App 界面二次改进稿，`docs/changes/20261206-App界面二次改进稿回写.md`）：D-22（负责人 2026-12-04 定）平台返利被停用时状态字照 08 写「未授权」，状态字只有「已授权 / 未授权」两种；X-19 确认中的一句淘宝、拼多多同用（08 表 C `auth.confirming` 已补用途）。
- 已定（2026-12-06）：未授权行的用途说明另立文案键 `auth_manage.purpose`，不取 `config.auth_tips[platform]` 的首句（`auth_tips` 在契约里是自由格式的对象，没有规定哪一条是「首句」，配置为空或改了顺序时这一行会空着或变成别的句子）。取哪一种来源要求回写时写清、负责人没有单独定，按 规划/11 §7.1 交 Jev 判断后回写（另立键 0.88、取首句 0.11，`docs/changes/20261206-App界面二次改进稿回写.md` §8）；负责人可随时推翻。授权说明半屏（`app-auth-sheet.md`）仍读 `auth_tips`，不受影响。
