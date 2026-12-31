# 订单列表 OrderList（App 原生）

> 2026-12-18 起不做订单找回（[变更记录](../../docs/changes/20261218-不做订单找回改为订单帮助.md)）：本页的「未跟单？去找回」都改成「订单帮助」，点开进 `Help`；置顶、同步卡里出入口、一屏只留一个的条件不变。`claims.enabled` 关闭时的置灰与 `error.30206` 不再需要。iOS 的入口文字和去向已改，一屏只留一个还没做。

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」；画板名为 `Orders*`。App 界面二次改进稿（2026-12-04 定稿，2026-12-06 回写，`docs/changes/20261206-App界面二次改进稿回写.md`）画板 `pages/order-list` 在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；本规格里写「改进稿」的行和条目以它为准，与定稿画板不一样的地方逐条写在各节
- 路由：`OrderList`（native，auth login，参数可选 `scope`=self / share，入口 in_app / push，`agent_guide`）；从哪来：Tab 或「我的」宫格、钱包「订单」、推送、Agent 引导卡、收益看板「查看订单」（带筛选条件，待上游，第 7 节）；去哪：`OrderDetail`（order_id）、`FindOrder`（「未跟单？去找回」）
- 需求：01 F-ORD-07、F-ORD-15、F-ORD-09（找回入口）、F-ORD-11（比价订单标识，2026-11-05）；规则只引编号：BR-TEXT-02 细则「订单列表的状态分组与查找」「订单号的显示」「订单的检索范围与分享单的投影」「比价订单标识」「预售单的付款金额」、BR-TEXT-03「比价订单」行、BR-CALC-16、BR-ATTR-17（置顶条件；细则「订单页的找回入口一屏只留一个」）、BR-ATTR-21 ①–③（待跟单卡）、BR-TEXT-10 细则「金额隐藏」「金额缺失」、BR-TEXT-24、BR-ID-30 细则「订单类记录」、BR-ID-13 细则「通知权限的申请时机」；验收：AC-ORD-07 / AC-ORD-15（同号）、10 AC-S1-103、AC-S1-73、AC-S1-25、AC-S1-106、AC-S1-29-TB；任务：05 APP-08 / HM-06
- 可参考的已合并页面：无（原生仓库不在本次核对范围；组件按 03 §10.2）
- 是否资金或归属页面：是（展示归属与返利，不写）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 自购列表 | Orders-v2.dc.html（13366c734e47） | scope=self（默认） | listOrders · 200 · example |
| 分享列表 | OrdersShare-v2.dc.html（c1a153bf8de2） | scope=share；单号脱敏、不可复制，好友买的其他商品无图无标题 | listOrders（scope=share） |
| 自购为空、分享为空 | OrdersEmpty.dc.html（f11c7997d6a0）、OrdersShareEmpty.dc.html（35306c08df21） | items 为空 | 同上，列表置空 |
| 付款月份筛选 | OrdersFilterMonth-v2.dc.html（cabd73f5af41） | 点「月份」 | listOrders（paid_month）；可选月份限于 earliest_visible_date 之后 |
| 平台筛选 | OrdersFilterPlatform-v2.dc.html（6d27091935e7） | 点「平台」，半屏列表项带 20px 官方图标 | listOrders（platform） |
| 搜索结果、无结果 | OrdersSearch-v2.dc.html（c576a41389a6）、OrdersSearchEmpty.dc.html（62f0ee64fffd） | 输入 q；分享单只按标题 | listOrders（q） |
| 「未跟单？去找回」置顶 | OrdersClaimPinned.dc.html（18ce424f07fe） | claim_entry_pinned=true（只在 scope=self） | listOrders |
| 金额隐藏 | OrdersHidden.dc.html（a13cda64410a） | 本机偏好开启（与「我的」、钱包共用） | 本地 |
| 断网显示上次数据 | OrdersStale-v2.dc.html（291b6e7b3ec8） | 请求失败且有上次数据 | 本地缓存 |
| 深色 | OrdersDark.dc.html（86bc10f8cdf5） | 系统深色（00 D35） | 同自购列表 |
| 加载、加载更多、无缓存时出错 | 定稿无画板（Skeleton / ErrorState）；改进稿 `pages/order-list` · `loading`、`failed`、`offline`、`more-loading`、`more-fail`、`end`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，本表以下各行同） | 首次加载：骨架与订单卡同形，标题、分段、筛选先出、不整页转圈；无缓存时失败或断网：列表区出错态加【重试】，只重试列表这一块；滑到底自动加载下一页，末尾一张骨架卡；翻页失败：末尾「加载失败」加【重试】，已加载的订单不动；全部加载完：末尾「没有更多了」，设了查询范围时下面接查询范围提示 | listOrders；本地 |
| 自购、分享、金额隐藏、复制订单号、点卡进详情（改进稿） | 改进稿 `pages/order-list` · `ok`、`share`、`hidden`、`copied`、`to-detail` | 同定稿各行；订单卡改为新排法（第 2 节）；从详情返回时列表停在原位置，筛选与搜索词保留 | listOrders |
| 金额缺失、一笔订单的金额全部缺失 | 改进稿 · `amt-miss`、`amt-allmiss` | 某个金额字段为 null 或没有这个字段（0 不算）；一笔订单的金额全部缺失 | listOrders；显示只按 BR-TEXT-10 细则「金额缺失」（第 2 节） |
| 状态分组 | 改进稿 · `g-est`、`g-done`、`g-none` | 点「预估中」「已结算」「无返利」 | listOrders（status_group）；分组成员只按服务端（BR-TEXT-02 细则「订单列表的状态分组与查找」） |
| 平台、月份筛选与叠加（改进稿） | 改进稿 · `pf-sheet`、`pf-jd`、`mon-sheet`、`mon-9`、`combo` | 点「平台」「月份」；选中后按钮上直接写选中的值；状态、平台、月份可叠加 | listOrders（platform、paid_month） |
| 筛选后为空 | 改进稿 · `filter-empty` | 有筛选条件且 items 为空（不是「还没有订单」） | listOrders |
| 搜索（改进稿）：按商品名、结果多时翻页、按订单号、搜不到、搜不到且有筛选、分享单搜不到 | 改进稿 · `search`、`search-many`、`search-no`、`search-empty`、`search-filter-empty`、`search-share-empty` | 输入 q 后点键盘「搜索」；可与筛选叠加 | listOrders（q）；检索范围只按 BR-TEXT-02 细则「订单的检索范围与分享单的投影」 |
| 断网显示上次数据（改进稿） | 改进稿 · `stale` | 同定稿 OrdersStale-v2；黄条右侧加【重试】 | 本地缓存 |
| 自购为空、分享为空（改进稿） | 改进稿 · `empty-self`、`empty-share` | 同定稿，沿用定稿文字 | listOrders |
| 「未跟单？去找回」置顶（改进稿）、置顶 · 筛选后为空 | 改进稿 · `pinned`、`pinned-empty` | claim_entry_pinned=true；置顶行放进列表首行，分段和搜索不下移；筛选、搜索没有结果时仍在空态上方 | listOrders |
| 找回暂时关闭 | 改进稿 · `claims-off`、`claims-off-tap` | `claims.enabled` 关闭：入口置灰仍可点，点了出 30206 提示，不进找回页 | 本地 + listOrders |
| 订单同步中（待跟单卡） | 第 1 批画板 ProductPendingTrack*；改进稿 · `track`、`track-ask`、`track-decided`、`track-claim`、`track-two`、`track-two-closed`、`track-search-empty`、`empty-track` | 有未完成、未关闭、未超时的外跳尝试（BR-ATTR-21 ①③）；每个平台最多一张，可分别关闭（BR-ATTR-21 ②）；服务端按 BR-ATTR-21 判定后下发找回入口（show_claim_entry=true）时卡里出「未跟单？去找回」；与订单结果无关，搜索、筛选没有结果时仍在空态上方 | listPendingTracks |

画板上的订单号、商品、金额均为样例；商品图为自绘示意。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 顶部 | 自购 / 分享子 Tab + 状态分组 + 平台、月份筛选 + 搜索框；改进稿：状态分组和平台、月份并成一行（原来两行），平台、月份选中后按钮上直接写选中的值（如「京东」「9 月」）；金额隐藏的眼睛挪到标题旁（管整页金额，不属于筛选行） | status_group、platform、paid_month、q | 切换即重查；状态分组成员只按服务端；平台、月份各为单选，只作用于当前子 Tab；切换自购 / 分享时分组、筛选与搜索词按 BR-TEXT-02 细则「订单列表的状态分组与查找」复位；自购单按订单号还是按标题查找、分享单只按标题，只按 BR-TEXT-02 细则「订单的检索范围与分享单的投影」 |
| 订单卡 | 卡片：`PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2）+ 标题、商品图、件数、订单号；`AmountGrid`（左实付或已付定金，右返利或推广收益）；状态标签单独一行。改进稿（G-O1、L-ORD-1、L-ORD-2）：卡高约 150（原约 205），首屏能看到三张；从上到下为平台标签加标题 → 时间与件数同一行 → 订单号 → 实付与返利同一行（标签在数字左边，总则 §4）→ 状态胶囊，预计结算月份跟在胶囊后面、不另起一行；返利只写一个金额（`docs/changes/20261105-返利按接口实际金额展示.md`）；卡上时间只到「今天 09:05」「09-20」这一级（BR-TEXT-11），完整时间在详情时间线 | platform、title、image_url、quantity、order_no / masked_order_no、pay_amount_fen、est_rebate_fen 等、display_status、expected_credit_period、is_price_compare | 点卡进 `OrderDetail`；自购单号【复制】（`order_detail.copy.done`），分享单不可复制；【复制】字号不变、命中区扩到 44×44，点在命中区内只复制、不进详情；is_price_compare=true 时显示「比价订单」标识（BR-TEXT-03，2026-11-05），改进稿画成描边中性色，列表上不带「查看说明」 |
| 订单卡金额缺失（改进稿） | 金额位显示「—」；一笔订单的金额全部缺失时，只把这张卡的金额区换成一行出错块（`state.load_failed.*` 加【重试】），商品、订单号、状态与其他订单照常 | pay_amount_fen、est_rebate_fen 等为 null 或缺失 | 只按 BR-TEXT-10 细则「金额缺失」；【重试】只重取这一笔的金额；在列表或详情任一处重试成功，另一处回来看到同一结果；金额隐藏打开时仍显示 `****` |
| 找回入口 | 右上角常驻入口；置顶时为列表首行整行入口、右上角不重复；改进稿：列表上方已有带找回入口的「订单同步中」卡时，右上角也不出；置顶条件与同步卡里的入口同时成立时只留卡里的，置顶行不出（负责人 2026-12-04 定去重，X-8；写法只在 BR-ATTR-17 细则「订单页的找回入口一屏只留一个」，本规格不另写） | claim_entry_pinned；listPendingTracks 的 show_claim_entry | 进 `FindOrder`；`claims.enabled` 关闭时置灰、仍可点，点了出 `error.30206` 提示、不进找回页；置顶行不随筛选、搜索结果消失 |
| 常驻小字（改进稿，L-ORD-3） | 列表最上面一行 | — | 有订单时显示；有搜索词、有筛选，或列表上方已有「订单同步中」卡时不出 |
| 列表末尾（改进稿） | 全部加载完时一行；有搜索词时这一行换成命中笔数；查询范围提示在它下面 | earliest_visible_date | 滑到底自动加载下一页，不写「上拉加载更多」（画板上的「继续加载」按钮只是网页原型的替代）；搜索笔数只在全部加载完后出现，接口是游标翻页、不给总数，不向接口另要总数（定稿 OrdersSearch-v2 的位置，Gemini 第 1 轮 t07 P0-2、t08 P0-1 后放回） |
| 查询范围提示 | 列表底部一行 | earliest_visible_date | 设了范围时显示 |
| 筛选后为空、搜不到（改进稿，L-ORD-4） | 和搜索结果页同一种写法（第 1 批「空态与出错态」组件）：筛选后为空写出当前筛选条件并给【清除筛选条件】，不出【去首页逛逛】；搜不到给【清除搜索】；搜索词和筛选一起导致没有结果时两个按钮都给；分享子 Tab 搜不到多一句只按商品名搜的说明 | status_group、platform、paid_month、q | 【清除筛选条件】只清筛选、不清搜索词；【清除搜索】只清搜索词 |
| 待跟单卡 | 第 1 批画板（ProductPendingTrack*），本批不重出；改进稿 `track*` 补了多平台与找回入口：每个平台最多一张（BR-ATTR-21 ②），各自能关、关的是那个平台这一次外跳；【开启通知】一行什么时候出只按 BR-ID-13 细则「通知权限的申请时机」，要出时只在最上面那张卡里，关掉那张后跟到剩下的最上面一张（首次申请通知权限只在这张卡里、由用户自己点，F-MSG-07）；服务端下发找回入口时卡里出「未跟单？去找回」，点了进 `FindOrder`（画板说明写「预选这一平台」，见第 7 节） | listPendingTracks（show_claim_entry 等） | 关闭带 attempt_id（dismissPendingTrack）；订单页与商品详情读同一份服务端记录，关了这里，商品详情那张也不再出（BR-ATTR-21 ①）；卡的出现与消失只按 BR-ATTR-21 ③ |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 分组、筛选、搜索框 | `order_status_group.*`、`order_list.filter.platform` / `.filter.month`、`order_list.search.placeholder` / `.placeholder_share` |
| 状态标签 | `order_status.<display_status>.label`；未知编码 `order_status.UNKNOWN` |
| 比价订单标识 | `order.tag.price_compare`（2026-11-05，BR-TEXT-14 表 C） |
| 好友买的其他商品、已付定金、查询范围 | `order_list.other_product`、`order_list.deposit_amount`、`order_list.history_hint` |
| 「未跟单？去找回」 | `order_list.claim_entry`（BR-TEXT-14 表 C，2026-10-21 登记；置顶行、右上角与待跟单卡里共用） |
| 金额隐藏、断网、复制反馈 | `amount_mask.*`、`net.stale_data`、`order_detail.copy.done` |
| 金额、日期 | BR-TEXT-10、BR-TEXT-11 |
| 常驻小字（改进稿） | `order_list.sync_note`（2026-12-06 新增） |
| 筛选后为空（改进稿） | `order_list.empty_filtered`、`filter.current`、`filter.clear`（后两键与搜索结果、「空态与出错态」组件共用；2026-12-06 新增） |
| 搜索（改进稿） | `order_list.search.clear`、`order_list.search.result_count`、`order_list.search.share_hint`（2026-12-06 新增，后两句是定稿原词） |
| 列表末尾、翻页失败（改进稿） | `list.no_more`（2026-12-06 新增，三处共用）；`state.load_failed.title` + `state.retry` |
| 加载中、加载失败、断网无缓存（改进稿） | 骨架（`state.loading` 只作读屏）；`state.load_failed.title` / `.desc` + `state.retry`；`net.unavailable` / `net.unavailable.desc` + `state.retry`；断网有缓存仍用 `net.stale_data`，黄条右侧【重试】为 `state.retry` |
| 金额缺失（改进稿） | 「—」是格式规则、不进字典；读屏 `state.value_missing.a11y`；整块出错 `state.load_failed.*` + `state.retry`（BR-TEXT-10 细则「金额缺失」） |
| 找回关闭的提示 | `error.30206`（BR-TEXT-14 表 A） |
| 待跟单卡 | 表 C 待跟单卡（pending_track_card）行；`perm.push.card_hint` / `perm.push.cta`；找回入口 `order_list.claim_entry` |
| 自购为空、分享为空、搜不到的标题 | 沿用定稿文字，08 没有键（第 7 节） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| listOrders | 进页、切 Tab / 分组 / 筛选、搜索、翻页 | 无业务码（x-error-codes 为空） |
| listPendingTracks / dismissPendingTrack | 显示 / 关闭待跟单卡（第 1 批规格） | dismiss：20001、10405 |
| getNotificationSettings | 已登录，判断出不出开启通知的引导时（BR-ID-13 细则「通知权限的申请时机」） | 10001 |

## 5. 权限点与开关

`claims.enabled`（关闭时找回入口置灰，error.30206）；平台筛选可选项按契约 `platform` 枚举与平台开关（BR-TEXT-24）。

改进稿各状态的能力前提（都未验证，实测通过前稿上只是示意，不作对用户的承诺）：

- 「预计 {月} 结算」：只有该平台 `credit.enabled.<platform>` 打开、服务端给了 expected_credit_period 的订单才写，没给就只写状态（BR-TEXT-02、BR-TEXT-04）。
- 「比价订单」标识：只按联盟订单接口返回的字段识别，识别字段没核实的平台不显示（BR-TEXT-03、BR-CALC-16）；淘宝 CAP-TB-04 进行中、拼多多 CAP-PDD-04 未开始。
- 分享单「好友购买的其他商品」：平台是否把好友买的其他商品也归到分享推广位上待实测（BR-TEXT-02 细则「订单的检索范围与分享单的投影」；规划/09 目前没有单列编号），不存在就不会出现这种卡。
- 「已付定金 {amount}」：取决于平台在定金阶段是否返回金额（CAP-TB-07、CAP-JD-07、CAP-PDD-07 的预售序列待实测），不返回时不显示金额（BR-TEXT-02 细则「预售单的付款金额」）。

## 6. 稿上没画、实现要做的

加载更多与到底提示；金额隐藏同时覆盖读屏名称（实付、已付定金不隐藏，画板结论）；32 高胶囊与复制按钮命中区 ≥ 44；平台图标不重复播报、筛选项播报选中；大字号与窄屏（适配证据稿 AdaptNarrowOrders、A11yHitOrders 仍为文字来源标签的旧写法，以本批画板为准）。

改进稿转开发验收的项（不改画板，`docs/changes/20261206-App界面二次改进稿回写.md`；跨页通用的写法在界面规则，这里只列本页要验的）：

- 读屏（V-3）：金额「—」读 `state.value_missing.a11y`，`****` 要读出金额已隐藏、不读星号（这句读屏文字 08 没有键）；订单卡整卡可点，卡里的【复制】和金额区的【重试】各自独立聚焦、互不串触；加载、翻页、局部重试的结果要播报；同步卡的关闭按钮带平台名。
- 真机（V-4）：返回后的滚动位置与筛选、搜索词保留；窄屏与大字号下分组、平台、月份这一排最右边的胶囊不被裁掉。
- 三端控件按画板「三端控件对照」：平台、月份在 iOS 用系统下拉菜单（稿上画成半屏只是 HTML 示意），安卓、鸿蒙用半屏单选；复制后的提示 iOS 用统一轻量横幅、安卓 13 起系统自带提示时不重复提示。

## 7. 待定与不一致

- 稿上没画（负责人 2026-11-05 决定，`docs/changes/20261105-返利按接口实际金额展示.md`）：联盟订单接口字段标识为比价单的订单（is_price_compare=true）在订单卡上显示「比价订单」标识，金额照常按接口返回的实际佣金（BR-TEXT-03、BR-CALC-16）；标识字段未核实的平台为空、不显示。标识样式没有画板，待设计补稿，改稿前按本条实现；自购、分享两个子 Tab 都显示是代理补全的默认，订单卡上的标识不带「查看说明」入口（BR-TEXT-03）。
- 已解决（CT-26p、B1-09t，2026-11-06）：listOrders 列表项原缺 `is_price_compare`（04 §6.4 已登记形状，2026-11-05）。
- ~~待上游（08 BR-TEXT-14 补键）：「未跟单？去找回」只在 BR-ATTR-17 正文，未登记字典键。~~ 已关闭：BR-TEXT-14 表 C 2026-10-21 已登记 `order_list.claim_entry`（2026-12-06 回写时核对，第 3 节已改）。
- 改进稿（2026-12-06 回写）：订单卡新排法、筛选并一行、常驻小字、列表末尾与搜索笔数的位置、筛选为空与搜不到的出路、多平台同步卡、找回入口去重、加载与出错各态以改进稿 `pages/order-list` 为准；定稿 `Orders*` 画板未同步，实现按改进稿。找回入口去重是负责人 2026-12-04 定的（X-8，写法 2026-12-06 按 Gemini 第 1 轮 t09 P0-1 改准），只在 BR-ATTR-17 细则维护。
- 待上游（契约线）：收益看板（App 内网页）的「查看订单」要打开本页并带上自购 / 分享子 Tab、月份与平台筛选（负责人 2026-12-04 定 D-17）；现在路由参数只有 `scope`，网页跳原生并带筛选条件由契约线承接，见 规划/04 §9 `nav.open` 行的标注，参数名由契约线定。
- 稿上有、08 没有键（2026-12-06 回写时核对）：自购为空、分享为空的标题与说明、搜不到时的「没有找到相关订单」沿用定稿文字，BR-TEXT-14 里没有键；本规格不自造键名，交编排定是否补键。
- 待定：改进稿 `track-claim` 说明写待跟单卡里的「未跟单？去找回」进找回页时「预选这一平台」，但 `FindOrder` 路由现在没有平台参数，`app-find-order.md` 也没写预选；找回页不在改进稿这一轮，实现前由编排定要不要补路由参数（属契约，待上游）。
- 待定：一笔订单金额全部缺失时，金额区【重试】「只重取这一笔」读哪个接口（listOrders 没有按单号取一笔的参数），画板与 08 都没写，实现前由编排定。
- 待上游（设计文档）：适配与读屏证据稿里的来源标签旧写法，随证据稿更新时改（变更记录待回写清单）。
- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`；负责人「列表卡也统一用这种平台标签」，订单卡在列）：订单卡（订单详情为商品区）标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态，`platform.tag.*`，01 F-ORD-07），不再用 14px 官方图标；画板待同步。
