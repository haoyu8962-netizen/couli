# 消息中心 Messages（App 内 H5）

- 核对版本：规划提交 1a7da4f（2026-11-01；定稿时为 32a9765）；代码主干 cea2f9b0（rebate-platform 远端 main，2026-11-01 核对；定稿时为 f1cd662c，2026-10-21；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 2026-12-22 第 4 批补写（[合并放行](../../docs/changes/20261222-第4批App内H5合并放行.md)）：依据第 4 批界面稿 UI-r3 的样例 `notices.all`、`notices.money`，和已过评审与自动检查（假数据）、尚未合入的第 4 批实现，补类别筛选、未读汇总和消息行的新排法（第 1～3、6 节标「第 4 批」的部分）。模板、接口、落点不变。实现与 08、契约或本页规格不一致的地方记在第 7 节，由实现改；代码合入后补提交号。
- 路由：`Messages`（h5 `/messages`，auth login，入口 in_app / push，`agent_guide`）；从哪来：「我的」、推送点击回查不到落点或未登录时（BR-ID-10 细则「推送点击的落点」）、Agent 页面引导卡；去哪：消息的 `route`（订单详情、提现记录、余额流水、账号状态、注销页等；订单申诉结果进订单详情，账户申诉结果没有落点，BR-TEXT-23 细则）
- 需求：01 §4.2 `Messages` 行；F-MSG-02、F-MSG-03；规则只引编号：BR-TEXT-09（交易通知模板）、BR-TEXT-23（账号与风控站内信）、BR-TEXT-05、BR-TEXT-11（时间写法）、BR-ID-10 细则、BR-ID-27 细则（冷静期）、BR-ID-30（留存）、BR-TEXT-14（通用状态键、页面标题）；验收：AC-MSG-03（同号规则）、AC-S1-81、AC-S1-157、AC-S1-185；任务：F1-04（H5）、APP-12（入口）
- 可参考的已合并页面：`apps/h5/src/entries/app/pages/notices/**`（列表与时间写法）
- 是否资金或归属页面：否（只读通知，金额只为展示）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 列表（交易通知） | Messages-v2.dc.html（9d63e3afeb21） | 有消息 | listMessages · 200（items[].code、title、body、created_at、read_at、route） |
| 类别筛选（第 4 批） | UI-r3 `notices.all`（全部）、`notices.money`（提现消息） | 已加载的消息分属两类以上，或正选着某一类 | 同列表；类别在前端归类，见第 2 节 |
| 空态 | MessagesEmpty.dc.html（a46631765319） | 没有消息 | listMessages · 200，items 置空 |
| 注销进度（撤回后） | MessagesDeletion-v2.dc.html（bcb50dbde4f2） | 有 DELETION_PROGRESS 消息 | 同上；模板 BR-TEXT-23 |
| 注销被系统撤销（余额为负） | MessagesDeletionNegative.dc.html（ff02dd421775） | 冷静期满时余额为负（BR-ID-27） | 同上；DELETION_PROGRESS cancelled_negative |
| 订单申诉结果 | MessagesOrderAppeal-v2.dc.html（10adb50f4826） | 订单申诉结案 | 同上 |
| 账号与风控（冻结用户 / 解封后） | MessagesRiskFrozen-v2.dc.html（660023e78ce5）、MessagesUnbanned-v2.dc.html（ebd1c71a509e） | RISK_STATE_CHANGED；解封时淘宝绑定为 invalid 才带 `{need_reauth}` 一句 | 同上；BR-TEXT-23（unbanned）、BR-ID-20 |
| 其他消息类型一览（设计证据） | MessagesCatalog.dc.html（153dfe997ea8） | 不是真实页面，按 code 取模板 | 同上；金额与日期只为展示写法 |
| 深色 | MessagesDark.dc.html（51f8ca538177） | 系统深色 | 同列表 |
| 加载失败 / 断网 | StateLoadFailed.dc.html（51a3fe3f7729）、StateNetworkError.dc.html（e8acc440f144） | 请求失败 / 无网络 | 50001；本地 |

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 导航栏 | 原生导航栏标题 | — | — |
| 页首一行 | 左边未读汇总（第 4 批，读屏礼貌播报），右边【全部已读】（14px），放不下就换行；骨架、首屏失败和空态时都不显示 | 已加载消息的 read_at | 未读汇总的写法见下文。【全部已读】调 markMessagesRead `{all: true}`，标记全部未读，包括没加载的和被筛选挡住的；选了某一类时按钮写【全部已读（所有类别）】（第 4 批）；没有未读时按钮仍在，点了照样发一次请求；冷静期内的处理见 §7 |
| 类别筛选（第 4 批） | 一组筛选标签，放不下就换行，点击区不小于 44px，选中的加下划线 | 已加载消息的 code、route | 「全部」加上已加载消息里出现过的类别，顺序固定为订单、收益、公告、账号、其他。单选，默认「全部」。只有一类、又没选着它时，整排不显示。归类见下文 |
| 消息行 | 第 4 批起：左边类别图标（归类同筛选；未读是品牌浅底，已读是灰底）；中间依次是标题、正文、时间，各占一行；行尾未读是圆点，已读且能点是箭头，已读又不能点就空着。已读的标题变灰。原来是未读点、标题、时间同一行，正文在下一行 | title、body、created_at、read_at | 有 `route` 才可点，经 `nav.open`；App 没有 `nav.open` 时都不可点。时间按 BR-TEXT-11：今天 / 昨天带时刻，同年更早写月-日。标题按字素截取显示（契约没有 title_short 字段） |
| 加载更多 | 列表底 | next_cursor | 游标翻页。「全部」时滑到底自动取下一页；选了类别时改成按钮【加载更多消息】（第 4 批），点一次取一页，这一页里可能没有所选的类别；正在刷新或刷新失败时按钮不可点。全部加载完有一句到底提示；下一页失败时已显示的保留，底部给加载失败和【重试】。文字见第 3 节 |

**归类**（第 4 批）。只看 code 和落点，不读标题和正文，按下面的顺序判，先中先得：

1. code 是 APPEAL_RESULT：落点是 `OrderDetail` 的归**订单**，其余（包括没有落点）归**账号**。订单申诉结果点开进订单详情，账户申诉结果没有落点（BR-TEXT-23 细则），所以这样能分清。
2. 落点是 `Notice` 的归**公告**，不看 code。现有模板都不指向 `Notice`，所以这一类现在不会出现。
3. 再按 code：
   - **订单**：ORDER_TRACKED、ORDER_INVALID、CLAIM_RESULT。邀请类的跟单和失效也在这里，虽然点开的是余额流水（BR-TEXT-09）。
   - **收益**：CREDITED、CLAWBACK、SETTLE_ADJUSTED、BALANCE_ADJUSTED、BALANCE_CORRECTED、WD_SUCCESS、WD_FAILED、WD_REJECTED、WD_OVERDUE。
   - **账号**：RISK_STATE_CHANGED、DELETION_PROGRESS。
4. 没列出的 code 归**其他**，新模板先落这里。DATA_COPY_READY（个人信息副本已生成，BR-TEXT-23 细则）现在也在这一类，见第 7 节。

**筛选**（第 4 批）：只筛已加载的消息，不另取数。刷新成功后列表只剩第一页，第一页里没有所选类别就回到「全部」；刷新失败时已加载的消息和所选类别都不变。离开本页再进来回到「全部」。

**未读汇总**（第 4 批）：数的是全部已加载的消息，不随所选类别变。全部加载完时写「有 N 条未读」或「消息均已读」；还有下一页时写「已加载消息中有 N 条未读」或「已加载的消息均已读」。listMessages 没有按类型或按未读筛的参数，本页也不另调 getUnreadMessageCount。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 交易通知正文 | BR-TEXT-09 模板（服务端渲染，`body`） |
| 账号、风控、申诉、注销正文 | BR-TEXT-23 模板（服务端渲染） |
| 首屏加载失败 | 标题 `state.load_failed.title` + 说明 + `state.retry`；说明有错误码时取 `error.<code>`（带 `data.reason` 的取子键），读请求超时取 `state.timeout`，都没有时取 `state.load_failed.desc`；断网时标题和说明一起换成 `net.unavailable` / `net.unavailable.desc`（表 C 通用状态键；实现的说明句固定用 `h5.load_failed`，见第 7 节） |
| 翻页失败 | `state.load_failed.title` + `state.retry`（表 C「通用状态·加载失败」行；实现写「更多消息加载失败」，见第 7 节） |
| 到底提示 | 08 没有本页专用的键；列表共用的是 `list.no_more`（表 C，契约字典还没收）。实现写「没有更多消息了」，用哪个见第 7 节 |
| 刷新失败 | 10405 取表 A `error.10405`；其余写「刷新失败」，08 无键，待回写。【重试】`state.retry` |
| 正在刷新（页面上看得见，读屏也播报）、正在取下一页（只给读屏） | `state.loading`（表 C：没有场景键时用它；实现用包内文字，见第 7 节） |
| 各类消息标题 | BR-TEXT-14 表 C `inbox.title.<code>[.<变体>]`（第 3 批回写；站内信标题即 04 `inbox_messages.title`，页面显示接口返回的 `title`；变体与 BR-TEXT-09、BR-TEXT-23 模板一一对应） |
| 「全部已读」、未读、上拉加载更多、空态两句 | 表 C `messages.read_all`、`messages.unread`、`messages.load_more`、`messages.empty`、`messages.empty_hint` |
| 页标题「消息中心」 | 表 C `messages.title`（2026-11-06 登记，编排 D10-745；原写「08 无键」已过时）。给读屏的标题主干上就用同字的包内文字，第 4 批没改，这次落地时顺带改取字典；原生导航栏的标题见第 7 节 |
| 类别名（全部、订单、收益、公告、账号、其他）、筛选组的读屏名「按消息类型筛选」、未读汇总四句、「（所有类别）」、【加载更多消息】（第 4 批） | 08 无键，用实现里的包内文字（`apps/h5/src/texts/messages.ts`），待回写 BR-TEXT-14 表 C |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| issueH5Token（经桥） | 进页 | 10405 |
| listMessages（已实现） | 进页、翻页、重试 | 10001 |
| getMessage（已实现） | 推送回查后定位一条 | 30701 |
| markMessagesRead（已实现） | 「全部已读」、点开一条 | 20001、10405 |
| getUnreadMessageCount（已实现） | 「我的」角标 | — |

## 6. 稿上没画、实现要做的

未读状态读屏播报；时间按 BR-TEXT-11 替换样例（固定 Asia/Shanghai，不随设备时区；2026-12-22 改正，原写「按设备时区」与 08 矛盾）；点开后未读点消失的焦点处理；长列表虚拟化。开关：无本页开关；推送开关在通知设置（[app-notify-settings.md](app-notify-settings.md)）。画板上的消息时间线按 `couli-runs/design-hifi/sample-data.md` §12；扣回金额写负值（BR-TEXT-02 写法）。

第 4 批：类别筛选、未读汇总和新的消息行只用假数据跑过，真机只在自建测试壳看过显示和触摸；真实接口、凑狸 App 内打开和读屏都还没验证。

## 7. 待定与不一致

- 已定（08 BR-ID-27 细则「冷静期内的消息中心」，W-20；契约 markMessagesRead 同写）：`POST /v1/messages/read` 不进 10007 白名单，冷静期内隐藏「全部已读」，点开消息照常看内容但不记已读，客户端此时不调该接口（原写「待上游（编排 / Jev）」）。
- 2026-11-01 编排裁定 D10-542：H5 拿不到冷静期状态（H5 令牌不能读 `/v1/me/deletion`，BR-ID-32），本页不预判——点开或「全部已读」照常调 markMessagesRead，收到 10007 后隐藏「全部已读」、之后不再调，静默不弹错；与画板 W-20「预先隐藏」的差异待 FU-H5-DELETION-STATE（原生经桥带注销状态）后消除，契约 markMessagesRead 描述届时一并改。
- 已定（契约，cea2f9b0 核对）：markMessagesRead 请求体二选一，`{message_ids: [...]}` 标记所列消息或 `{all: true}` 标记全部未读，响应带 `marked_count`、`unread_count`；getUnreadMessageCount 的 `unread_count` 即消息入口角标（原写「请求形状、显示位置未定，待上游（契约线）」）。
- 已定（BR-ID-27 细则「注销处理中不另做免登录查询」，负责人 2026-10-06 确认）：BR-TEXT-23 细则末尾原写的「进度只在注销进度页查询」2026-12-22 已改成一致。cancelled_negative 模板「后续返利抵扣回正」与 BR-TEXT-01「待抵扣」释义不一致，仍待上游（08 内部同步）。
- 邀请类消息的跳转：flow-map §23.2.21 写「不跳转」，BR-TEXT-09 为进余额流水；本页按 08，待上游（设计文档回写）。
- 2026-11-01 摘要同步（编排派工，按 08 与契约修正）：第 3 节消息标题改引 `inbox.title.<code>[.<变体>]`，「全部已读」、未读、上拉加载更多与空态两句改引 `messages.*`，导航栏页标题 08 仍无键；第 4 节四个接口注明已实现（契约 planned 名单里没有）；第 2 节补一句 title_short 不是契约字段；本节前两条待上游已解决。画板不变。
- 2026-12-22 第 4 批补写：类别筛选、未读汇总与消息行新排法按 UI-r3 与第 4 批实现补进第 1～3 节；第 6 节时间写法改按 BR-TEXT-11；页标题改引 `messages.title`（上一条写的「08 仍无键」已过时）。类别名等新文字 08 无键，待回写。
- 与 UI-r3 不同的地方，本页先按实现写，要照稿须改实现：① 稿上的未读数跟着所选类别走，实现固定数全部已加载的消息；② 稿上页首还有【通知设置】，实现没有；③ 稿上没有未读时不显示【全部已读】，实现一直显示；④ 稿上固定是全部、订单、收益、公告四个标签，选到没有消息的类别显示「暂无{类别}消息」，实现只显示已加载消息里有的类别，另加账号、其他。
- 主干上就有、这次落地时顺带改的差异（2026-12-22 登记）：给读屏的页标题用的是同字的包内文字，改取 `messages.title`。
- 主干上就有、第 4 批没有改的差异（2026-12-22 登记，由实现另行安排）：
  1. 出错与加载的文字没有按 BR-TEXT-14 取键：首屏失败的说明固定用 `h5.load_failed`，不分错误码和断网（受保护用例也这么断言，要一起改）；翻页失败写「更多消息加载失败」；「正在刷新…」「正在加载…」没有用 `state.loading`；【重试】用的是同字的包内文字。
  2. H5 外壳没有把 `messages.title` 传给原生导航栏（BR-TEXT-14 表 C「H5 页面标题」行）；键已在契约字典里，外壳还当作缺键。
- 待定：到底提示用列表共用的 `list.no_more`，还是另设本页的键（公告页就另设了 `notice.no_more`），随这批文字回写 08 时定。
- 待定：DATA_COPY_READY 归「其他」还是「账号」。08 没有规定消息中心的类别，现在按「没列出的归其他」处理。
