# 搜索与结果 Search（App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」；2026-12-06 起另有 App 界面二次改进稿 `search-input`、`search-results` 两张画板（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，负责人 2026-12-04 拍板、2026-12-06 封箱，[变更记录](../../docs/changes/20261206-App界面二次改进稿回写.md)），两者不一致时以改进稿为准，状态见 §1 新增各行
- 路由：`Search`（auth none；参数 `q`、`platform`；入口 in_app、push、deeplink）；从哪来：首页搜索框与类目、【搜相似商品】（BR-PRICE-08 细则）、AI 暂不可用的引导；去哪：`ProductDetail`、`AgentChat`（「试试这样搜」）
- 需求：01 F-PROD-01～04、F-PROD-07、F-PROD-08、F-LINK-01；验收：AC-PROD-xx（同号规则）；任务：05 APP-06 / HM-05
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：否

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 输入页 | SearchTyping-v2.dc.html（29dd9635461d） | 聚焦未输入 | 本地搜索历史（F-PROD-03）；热词、直达来自后台配置（见 §7） |
| 结果正常 | Search-v2.dc.html（402796f6cb95） | 有结果 | searchProducts · 200 · SearchProductsOk |
| 从类目进入 | SearchCategory-v2.dc.html（9c5ad3b4447e） | 首页类目入口 | 同上 |
| 价格区间筛选 | SearchFilterPrice-v2.dc.html（9d8de89a5396） | 打开筛选 | 同上，`price_min_fen` / `price_max_fen` |
| 空结果 | SearchEmpty-v2.dc.html（cb4c74f17080） | items 为空 | 同上，items 置空、带 `fallback_items`（F-PROD-04） |
| 口径说明半屏 | SearchDisclaimerNote-v2.dc.html（f2d9efb27c22） | 点卡片口径按钮 | 本地 |
| 加载中 | SearchLoading.dc.html（5f0eb0c49ac7） | 请求在途 | 本地：骨架 |
| 搜索暂不可用 | SearchError.dc.html（055855a982f9） | 联盟失败且无可用缓存 | 50304（`data.platform`） |
| 三家搜索都关闭 | SearchDisabled.dc.html（2d976b56e954） | 三家 `search.enabled.<platform>` 都关 | 50304，`data.reason=search_disabled` |
| 深色 | SearchTypingDark.dc.html（9bc5e20d791b）、SearchDark.dc.html（e615f24ac771） | 系统深色（00 D35） | 同浅色 |
| 输入页 · 未输入、清空历史 | 改进稿 `search-input` · `idle`、`confirm`、`cleared`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | 聚焦未输入；点历史区【清空】先出确认框，确认后「搜索历史」整段不出现 | 本地搜索历史（全 App 一份）；占位 `search.placeholder` |
| 输入中 · 前缀匹配 | 改进稿 `search-input` · `typing`、`typing-hot`、`typing-none`（同上目录） | 输入框有字 | 本地：本机搜索历史与已下发的热词做前缀匹配，不发请求（01 F-PROD-03，X-1） |
| 粘贴与识别 | 改进稿 `search-input` · `pasted`、`parsing`、`parse-failed`、`parse-unsupported`、`parse-norebate`（同上目录） | 粘贴链接或口令后点【搜索】 | parseInput；识别成功直达 `ProductDetail`；30132、30131；识别到无返利（`rebate_basis=no_rebate`） |
| 改词与搜索历史 | 改进稿 `search-results` · `edit`、`edit-cleared`（同上目录） | 结果页点搜索框或框内清除键 | 本地（输入页盖在结果页上，结果原样保留） |
| 带运营位 | 改进稿 `search-results` · `promo`（同上目录） | 后台给 `page_key=search` 配了置顶位 | 运营位下发（字段待契约，见 §7） |
| 排序与筛选 | 改进稿 `search-results` · `sort`、`sorted`、`sales`、`coupon`、`price`、`price-error`、`priced`、`filter-long`（同上目录） | 打开排序菜单、只看有券、价格半屏、填错、条件生效、条件很长 | searchProducts（`sort`、`has_coupon`、`price_min_fen` / `price_max_fen`）；填错时不请求 |
| 单卡说明半屏 | 改进稿 `search-results` · `info`、`info-general`（同上目录） | 点卡上 ⓘ（有券、无券两种） | 本地 |
| 加载、空、出错 | 改进稿 `search-results` · `loading`、`empty`、`empty-filtered`、`empty-filtered-jd`、`error`、`net`（同上目录） | 请求在途；没有筛选 / 有筛选时无结果；联盟失败；断网 | searchProducts；50304；断网 |
| 搜索开关 | 改进稿 `search-results` · `pf-off`、`pf-off-similar`、`all-off`（同上目录） | 只关一两家；关着时搜相似商品；三家都关 | getConfig `search.enabled.<platform>`；50304 `search_disabled` |
| 往下翻 | 改进稿 `search-results` · `more-loading`、`more-fail`、`end`（同上目录） | 翻页在途、翻页失败、全部加载完 | searchProducts（翻页） |
| 在卡上直接购买 | 改进稿 `search-results` · `buy`、`buy-auth`、`buy-price`、`buy-price-updated`、`buy-price-out`、`buy-price-sorted`、`buy-gone`、`buy-gone-updated`、`buy-gone-new`、`buy-gone-new-updated`、`buy-gone-nor`、`buy-gone-nor-updated`、`buy-nor-ask`、`buy-nor`、`buy-nor-requery`、`buy-off`、`buy-off-requery`、`similar`、`buy-back`、`buy-back-detail`（同上目录） | 点卡上的购买按钮后的各分支 | openLink（见 app-product-buy）；只更新发起购买的那一张卡 |
| 推荐卡点购买 | 改进稿 `search-results` · `rec-buy-price`、`rec-buy-nor`、`rec-buy-off`（同上目录） | 无结果时点推荐卡的购买 | 同上 |
| 会话内商品状态带回 | 改进稿 `search-results` · `detail-price-back`、`buy-off-paste`、`buy-price-paste`（同上目录） | 详情里复核出新价格、下架、没有返利后返回列表；之后再粘贴同一个链接 | 本地会话：同一件商品已知的样子只有一份（BR-PRICE-08、13、14） |

画板上的商品、价格、返利、热词均为样例数据。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 搜索框 | 输入框 + 框内【粘贴】（iOS / 鸿蒙系统控件，有输入时换清除键） | `q` | 粘贴只填入输入框（BR-ID-16 手动粘贴「填入输入框」），粘贴后不出轻提示；链接或口令点【搜索】走 parseInput 直达详情（F-PROD-02）。2026-12-06 改进稿：输入框空着时不放【搜索】，输入第一个字后出现；结果页的【搜索】是文字按钮（D-15，负责人 2026-12-04 定），结果页搜索框不带【粘贴】；输入法组合中按回车不提交（界面总则 §3.7）；输入时只换下面的匹配列表，不重建输入框、光标留在原位 |
| 输入页 | 搜索历史 + 搜索发现 + 输入时的匹配列表 + 识别结果块 | 本地历史、热词 | 历史全 App 一份，放最前、不重复、本地留最近 20 条（01 F-PROD-03）；【清空】先出系统确认框（`search.history.clear_confirm.*`）；输入时按前缀匹配历史与热词，历史在前、同一词只列一次，没有匹配时什么都不列（X-1）；识别中输入框与【搜索】暂不可用；识别不了、不支持给【用商品名搜索】，识别到无返利只出 `no_rebate.notice` 与【搜相似商品】、不出卡（BR-PRICE-08）；返回回到来路页，从结果页进来时等于取消编辑 |
| 平台切换 | Tab + `PlatformBadge`（20px 官方图标） | `platform` | 默认 Tab 按 F-PROD-01；关闭的平台不出 Tab（BR-PROD-10 细则） |
| 排序 / 筛选 | 排序菜单（当前项打勾，按钮上显示当前排序名，默认 `search.sort.default`）、只看有券开关（生效时高亮带勾）、价格按钮（`search.filter.price`，设了价格后显示取值）+ 价格半屏 | `sort`、`has_coupon`、价格区间 | 2026-12-06 改进稿：三项压成一行，放不下时价格整项换到第二行、不截断；价格半屏有四个快捷档位与两个输入框（`search.price.*`），只填一边也可以，输入框只收数字和一个小数点、最多两位小数；下限高于上限或超出范围时输入框标红、下面写错误句、留在半屏不清空、不带错的条件去搜（BR-PRICE-15）；关闭不保存、重置清空；选了排序或改条件立刻重新请求 |
| 搜索结果 | `ProductCard`（横排或双列）、`PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2）、`BuyButton`、`DisclaimerFooter` | items[] | 点商品进入 `ProductDetail`，点金额按钮按 app-product-buy 处理。第 4 批展示与布局见下文。2026-12-06 改进稿：卡上券只留券标签、去掉「券前 ¥x · 券 ¥y」一行（D-10，负责人 2026-12-04 定）；购买按钮浅橙底深橙字（D-15）；列表卡不显示销量；卡上不写「以结算为准」、只留 ⓘ，ⓘ 半屏按有券 / 无券分两句（BR-PRICE-03、BR-PRICE-17），【知道了】白底描边；口径两句在列表底部出现一次，第一句跟着这一屏的卡走（BR-PRICE-03 细则）；标题和主图同时缺失的卡不出（BR-PRICE-08 细则「残缺卡不出」，X-13）；卡上点购买的分支只更新发起购买的那一张卡，这一屏不重排、不重筛（BR-PRICE-13、14、15）；下架或确认没有返利的卡当场留在原位，用户主动再查一次才不再出现（BR-PRICE-08、14） |
| 运营位 | 置顶横卡 + 推广标识 | `page_key=search` 的 section、`ad_label` | 2026-12-06 改进稿补画：列表最上方一张横卡，不混入结果、不参与排序，没配置时不出现；标识照下发的 `ad_label` 原样显示（BR-TEXT-17、BR-TEXT-28 细则「推广标识」） |
| 空、出错、翻页 | 空态两套 + 推荐区；出错块；列表末行 | `fallback_items` | 没有筛选条件时 `search.empty.*`；有筛选条件时 `search.empty_filtered.title` + `filter.current` +【清除筛选条件】（`filter.clear`）；两套下面接推荐区（`search.recommend.*`），推荐当前平台的商品，推荐卡与结果卡同一组件、点购买后同样原卡更新；翻页在途末尾出一张骨架卡，翻页失败末尾一行 `state.load_failed.title` 加【重试】（`state.retry`）、已加载的不动，全部加载完 `list.no_more` |
| 三家都关 | 说明 + 粘贴入口（iOS 写法） | — | 只留返回、说明与粘贴入口；没有输入框、平台切换、排序筛选，也不给【重试】；这时没有输入页，返回回首页；点粘贴按「粘贴查返利」处理 |

### 第 4 批搜索横排与双列（[2026-12-16 已放行](../../docs/changes/20261216-第4批App界面开发放行.md)）

- **单卡**　搜索结果与同页推荐采用 BR-TEXT-12 的第 4 批金额按钮，保留原动作、商品和位置。点击商品、金额和说明分别验收，弹层关闭后焦点回到触发控件。详情主按钮与首页沿用默认写法。另有两处已经合入主干并用上新按钮：iOS 的查返利结果、安卓的 AI 商品卡（截至 2026-12-22，鸿蒙还没接）；三端要不要统一见 §7。
- **布局**　横排与双列复用同一结果集。切换布局不改变搜索词、平台、排序、筛选和分页游标，不重复发起查询。切换及从详情返回时按商品标识恢复可见位置，归属参数按原商品次序传递。验收奇数尾项、第二列点击、翻页、窄屏及大字号，核对两列可见商品均纳入本屏说明。
- **回归**　逐项检查正常报价、金额隐藏、金额未知、下架、加载、重试和购买文案临时覆盖。视觉与读屏都检查，避免原按钮已填入的金额在遮罩下重新出现。按受影响范围核对断言与快照，保留未改场景的验证。

## 3. 文案键

第 4 批金额按钮按 BR-TEXT-12 与 BR-TEXT-14 表 C，保留原动作键。布局切换的无障碍名称取 App 搜索页暂用键 `search.layout.grid`、`search.layout.list`，含义见同表。

占位文字：`search.placeholder`（与首页同一键，2026-11-04 D10-617 定；基本模式进搜索页用 `basic.search.placeholder`，不提粘贴链接；画板 SearchTyping-v2 写「搜商品或粘贴链接」，措辞以 08 BR-TEXT-14 表 C 为准）；列表口径：`price_basis`、`price_basis.general`（BR-PRICE-03 细则「无券商品与混排列表的口径说明」）；出错 / 关闭：BR-TEXT-14 表 A 50304、表 B `50304.search_disabled`；购买按钮：`btn.buy.*`。

2026-12-06 App 界面二次改进稿补登（BR-TEXT-14 表 C，[变更记录](../../docs/changes/20261206-App界面二次改进稿回写.md)）：输入页占位以 `search.placeholder` 为准（改进稿已照这一键画）；清空历史确认 `search.history.clear_confirm.title` / `.desc`；识别中 `state.loading`，识别不了、不支持取表 A 30132、30131（按钮【用商品名搜索】），识别到无返利 `no_rebate.notice` + `btn.search_similar`；排序与价格按钮 `search.sort.default`、`search.filter.price`，只填一边的价格写法 `search.price.at_least` / `.at_most`；价格半屏 `search.price.preset.*`、`search.price.min_label` / `.max_label`、`search.price.note`，填错 `search.price.error.min_gt_max` / `.out_of_range`（标签不用定稿原字，BR-TEXT-13、BR-PRICE-18 细则）；空态 `search.empty.title` / `.desc`、`search.empty_filtered.title`，推荐区 `search.recommend.title` / `.note`；三处共用的 `filter.current`、`filter.clear`、`list.no_more`；翻页失败 `state.load_failed.title` + `state.retry`；断网 `net.unavailable` / `net.unavailable.desc` + `state.retry`。两边都填时的价格写法（如「¥20–50」）、价格半屏标题与【重置】【确定】、历史区的「搜索历史」「清空」「搜索发现」还没有键（见 §7）。

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| searchProducts | 搜索、切 Tab、改排序或筛选、翻页、重试、清除筛选条件 | 50304、42901 |
| parseInput | 输入链接或口令后点【搜索】 | 30131、30132、10405；识别到无返利时不出卡（BR-PRICE-08） |
| openLink | 点卡上的购买（2026-12-06 改进稿：在列表上直接走购买流程，分支见 app-product-buy；没装平台 App、平台维护中、本设备不支持三种先进详情再显示） | 同该规格 |
| getConfig | 启动（`search.enabled.<platform>`、`platform_icons`） | — |

## 5. 开关

`search.enabled.<platform>`（BR-PROD-10 细则「按平台的搜索开关」）。

2026-12-06 改进稿两张画板的能力前提（都没有验证，不写成对用户的承诺；稿上按开关打开的样子画）：
- 平台切换出现哪几家由 `search.enabled.<platform>` 决定，要等那个平台的搜索能力实测通过才打开（默认关）。
- 「搜索发现」热词的下发字段契约里还没有，补齐前只显示、只匹配搜索历史（§7）。
- 从列表或识别直达的详情里的【进店】、拼多多销量与店铺评分：开关与前提同 app-product-detail §2（`shop.entry.enabled.<platform>`、`detail.sales.enabled.<platform>`、`detail.shop_scores.enabled.<platform>`，默认关，BR-PRICE-21 细则「进店」）。
- 拼多多卡上的「规格以下单页为准」：拼多多搜索、推荐的价格在实测前都按规格不确定下发（09 拼多多 §4.6）。
- 预售标签、按总价写的售价与预估返：要等 CAP-TB-02、CAP-JD-02、CAP-PDD-02 实测确认联盟返回预售标识和总价；只拿到定金时按价格异常处理，搜索与推荐里不出卡（BR-PRICE-22、BR-PRICE-01）。

## 6. 稿上没画、实现要做的

键盘弹起时历史与热词区可滚动；~~没有输入联想（01 无此项）~~ 2026-12-06 改正（改进稿 X-1）：按 01 F-PROD-03（2026-11-26 起本期做）输入时在本机做搜索历史与热词的前缀匹配，不发请求、不上传输入的字，服务端联想仍排 P1；大字号、窄屏按 03 §10.4；读屏：平台 Tab 读平台中文名（图标为装饰）。

2026-12-06 改进稿带出、实现要做的：
- 输入法组合中按回车不提交；组合结束后要等这次按键松开或过 300 毫秒，回车才算一次新的提交（画板小取舍，界面总则 §3.7）。
- 从结果页点搜索框改词：输入页盖在结果上，返回等于取消编辑，词、平台、筛选、滚动位置都在；提交新词才换结果，平台不变、排序和筛选回到默认；进详情再返回同样恢复（验收 1.4）。
- 同一件商品在这次使用里已知的样子（复核出的新价格、下架、没有返利）只存一份，列表、详情、粘贴直达、搜相似都读它；比价无返利是那一次点击的结论，不算商品没返利（BR-PRICE-08、13、14）。
- 搜相似商品遇到原平台搜索关着时，落到搜索页的默认平台（第一个还开着的）（BR-PRICE-08 细则「搜相似商品」）。
- 外跳回来列表上不加提示、不插卡；「订单同步中」卡与【开启通知】只在这件商品的详情和订单页出现。
- 转开发验收（改进稿 `decisions.md` 规格回写说明第 5 类，只列本页的部分）：取消购买后的轻提示不得遮住平台切换那一行（V-2）；读屏：价格半屏填错的提示关联到对应输入框、暴露无效状态、能读出金额单位，商品卡的购买与 ⓘ 各自独立聚焦，搜索匹配更新、加载与翻页、报价更新要播报，各半屏关闭后焦点回到触发的控件（V-3）；真机上输入法事件顺序（组合中失焦、点【搜索】、清除键）、返回后的滚动位置、窄屏与大字号（V-4）；iOS、鸿蒙搜索框【粘贴】的实际位置（系统搜索框放不进自定义按钮，稿上画在框内只是示意，V-5）。

## 7. 待定与不一致

- 待上游（契约）：搜索热词、关键词直达（F-PROD-03）在契约里还没有下发字段，补齐前输入页「搜索发现」不实现数据，只留历史。
- 2026-11-20 运营位后台可配（[变更记录](../../docs/changes/20261120-运营位后台可配.md)）：输入框默认词改由服务端下发、未下发时仍用 `search.placeholder`；结果页顶部加一个置顶位（`page_key=search` 的一个 section，不混入自然结果、不改排序，没有配置时与现在一致）；热词与直达有后台编辑页（01 F-PROD-03、F-PROD-16，规则 08 BR-TEXT-28～30，任务 APP-21 / HM-16）。画板没有画置顶位，样式按 banner 卡，待设计补画；字段名待契约线 CT-27。2026-12-06：改进稿 `search-results` · `promo` 已补画位置与推广标识（§2「运营位」行），字段名仍待契约线 CT-27。
- ~~待上游（契约）：`texts.default.json` 暂无 `search.placeholder`、`price_basis*` 键。~~ 2026-11-04 核：代码主干契约已含这两组键，关闭。
- 2026-11-05 商品详情 v3 定稿带出的组件改动（`docs/changes/20261105-商品详情v3定稿.md`；负责人「列表卡也统一用这种平台标签」，并定这类改动按规划好的组件为标准）：卡片标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态，`platform.tag.*`），当时的购买按钮用共享默认文案（自 2026-12-16 起，搜索卡片按本页 §2 与 BR-TEXT-12 第 4 批规则），卡上不显示「预估返后」（BR-PRICE-09）；券前行等其余写法等列表卡改版时按组件规范统一；列表底部口径句与卡上 i 图标照旧（BR-PRICE-03；列表卡改版时按组件规范复核，变更记录 §7）。本页画板仍是旧写法，按组件实现，画板待同步。2026-12-06：改进稿 `search-results` 已按新卡画（券前行去掉 D-10、购买按钮浅橙底 D-15、口径底部一次、卡上只留 ⓘ），画板同步完成，以 §2「搜索结果」行为准。
- 2026-12-06 改进稿屏幕上有、08 还没有键的字（不在改进稿 §9.2 登记范围，回写时没有建键，待编排定要不要补）：价格两边都填时的写法（价格按钮与「当前筛选」里如「¥20–50」）、价格半屏标题「价格区间」与【重置】【确定】、输入页「搜索历史」「清空」「搜索发现」「试试这样搜」。实现时先按 08 已有的通用按钮键与定稿原词，不自造键名。
- 2026-12-22：第 4 批金额按钮的使用范围三端不一致。安卓 AI 商品卡与搜索卡共用新按钮，iOS 的 AI 卡仍用默认、查返利结果用新按钮，鸿蒙都还没接。BR-TEXT-12 只说「在页面显式采用时应用」，没有列出页面。统一到哪几页由编排定，定之前各端保持现状，验收按各端已合入的写法核对。
