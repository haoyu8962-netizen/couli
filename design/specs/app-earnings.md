# 收益看板 Earnings（App 内 H5，M-公开）

- 核对版本：规划提交 1a7da4f（2026-11-01；定稿时为 32a9765，负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 cea2f9b0（rebate-platform 远端 main，2026-11-01 核对；定稿时为 f1cd662c，2026-10-21；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」
- 路由：`Earnings`（h5，`h5_path` /earnings，auth login，参数可选 `platform`，各端 `since` 尚为 null）；从哪来：钱包、「我的」页入口（开关打开时）；去哪：自购、分享两栏栏头的「查看订单」进原生订单页 `OrderList`（带上子 Tab、月份与平台筛选，返回回到看板）、新用户「没有收益」时的【去首页逛逛】进首页（2026-12-06 起，App 界面二次改进稿 D-17，负责人 2026-12-04 定，`docs/changes/20261206-App界面二次改进稿回写.md`；原写「无（只读）」，页面本身仍只读）
- 需求：01 F-WDR-14；规则只引编号：BR-FUND-25（口径、期间、没有收益时）、BR-TEXT-01（术语与 `earnings.*` 键）、BR-TEXT-24（平台图标）、BR-INV-16 / BR-INV-17（邀请栏不可反推）；验收：AC-WDR-14（同号）、10 AC-S2-61；任务：05 F1-12（H5）、B2-13（接口）
- 可参考的已合并页面：`apps/h5/src/entries/app/pages/help/**`（H5 三态）、`apps/h5/src/components/platform/PlatformBadge.tsx`
- 是否资金或归属页面：是（只读展示，不参与资金计算）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 全部平台（本月） | Earnings-v2.dc.html（6ad3692a1b45） | 进入页面，不带 platform | getEarningsSummary · 200 · example |
| 按平台筛选 | EarningsPlatform-v2.dc.html（abc8e9275bf3） | 选中某平台胶囊（只筛自购、分享两栏） | getEarningsSummary（platform=taobao 等） |
| 没有收益 | EarningsEmpty-v2.dc.html（109b7d4ea307） | 各期间全为 0（不做整页空态，BR-FUND-25 细则「没有收益时」） | 同上，各项为 0 |
| 指标说明 | EarningsMetricNote-v2.dc.html（f94c86ecadf1） | 点指标旁问号 | 本地 |
| 深色 | EarningsDark.dc.html（4c0b22e47ee5） | 系统深色（00 D35） | 同全部平台 |
| 今日 / 昨日 / 上月、邀请栏关闭、已结算为负 | 不另出（版式同上，README 第 1 节） | 切期间；referral 为 null；credited_fen < 0 | 同上 |
| 看板关闭 | 不适用 | 总开关关闭 | 30701（入口本应已隐藏） |
| 加载、出错 | 不适用（无画板；按 H5 三态） | — | 本地；`h5.load_failed` |
| 全部平台 · 本月（二次改进） | 改进稿 `pages/earnings` · `month`、`notes`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`） | 进入页面，不带 platform；`notes` 是滑到底的口径说明，平台与期间两排筛选留在页头 | getEarningsSummary |
| 今日 / 昨日 / 上月 | 改进稿 `pages/earnings` · `today`、`yest`、`last`（同上） | 切期间（只换显示，不重新请求）；今日、昨日不出「查看订单」；昨日自购、分享为 0 而邀请栏有数时不出 `earnings.empty_hint` | 同上 |
| 按平台筛选 | 改进稿 `pages/earnings` · `pf-tb`、`pf-jd-last`（同上） | 选中某平台胶囊，可与期间叠加 | getEarningsSummary（platform） |
| 指标说明 | 改进稿 `pages/earnings` · `hint`、`hint-cred`、`hint-count`（同上） | 点预估、已结算、付款笔数旁的 ⓘ | 本地 |
| 还没有收益（新用户） | 改进稿 `pages/earnings` · `empty`（同上） | 当前筛选下各栏都为 0；`earnings.empty_hint` 下面加【去首页逛逛】（D-17） | 同上，各项为 0 |
| 已结算为负 | 改进稿 `pages/earnings` · `neg`（同上） | credited_fen < 0（BR-FUND-25 细则「已结算怎样聚合」） | 同上 |
| 某个金额缺失、某一栏金额全缺 | 改进稿 `pages/earnings` · `amt-miss`、`col-failed`（同上） | 某个金额字段为空或缺失（0 不算）；一栏的金额全缺（BR-TEXT-10 细则「金额缺失」） | 同上 |
| 邀请栏关闭 | 改进稿 `pages/earnings` · `no-ref`（同上） | referral 为 null | 同上 |
| 点「查看订单」 | 改进稿 `pages/earnings` · `to-orders`（同上；落地的样子以订单列表规格为准） | 本月、上月时点自购或分享栏头的「查看订单」（D-17） | 原生订单页按带入的筛选取数 |
| 加载中、加载失败、没有网络 | 改进稿 `pages/earnings` · `loading`、`failed`、`offline`（同上） | 首次加载；请求失败；断网且没有可显示的数据 | 本地 |
| 看板已关闭 | 改进稿 `pages/earnings` · `gone`（同上） | 从旧入口进来时总开关已关闭 | 30701 |

画板上的金额与笔数为样例。二次改进稿自购、分享两栏的样例数字按订单列表的样例订单重算，样例统计时刻由 10:00 改为 10:30，口径没变（BR-FUND-25）；`neg` 的负数是另加的情景数据，不能和订单样例逐笔对。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 期间切换 | 分段控件 | 期间枚举 | 切换只换显示，不重新算；和平台筛选两排一起固定在页头，往下滑时不随页面滚走（二次改进稿，2026-12-06 回写） |
| 平台筛选 | 32 高胶囊 + 16px 官方平台图标（`PlatformBadge` 图标，装饰、读屏读平台中文名） | platform | 重新请求带 platform；邀请栏不受筛选（BR-FUND-25） |
| 自购、分享两栏 | `AmountGrid`（付款笔数、预估、已结算 + 问号） | self / share 下各期间 {paid_count, est_fen, credited_fen} | 问号开说明 `Sheet`；问号图标 16、点击区 44×44。二次改进稿起：预估带时钟图标、数字橙色，已结算带对勾图标、数字用正文色，两者靠图标和指标名区分（BR-TEXT-01 术语：预估与已结算必须区分）；付款笔数单独占第二行；某个金额缺失时这一格写「—」，一栏金额全缺时只这一栏换成整块出错加【重试】、只重取这一栏，其他栏与筛选保留（BR-TEXT-10 细则「金额缺失」）；已结算为负只带负号、不标红、不另加提示（BR-TEXT-10） |
| 自购、分享栏头「查看订单」（2026-12-06，D-17） | 栏头右侧文字入口 | 当前期间、平台与栏别 | 期间是本月、上月时显示，今日、昨日不显示（订单页只能按月筛）；点了进原生订单页并带上子 Tab（自购 / 分享）、月份与平台筛选，返回回到看板；邀请栏不出（BR-TEXT-01 `earnings.view_orders` 用处，BR-INV-16、BR-INV-17）。跳转方式见第 4 节 |
| 邀请栏 | `AmountGrid`（只有金额） | referral.this_month / last_month {est_fen, credited_fen}；null 时整栏不显示 | 栏内说明 `earnings.referral.note` 放在栏头（二次改进稿由页面底部提到栏头，文字不变；页面底部不再重复），带平台筛选时后面接 `.platform_note` |
| 统计时点行 | 副文字 | as_of | 没有收益时后接 `earnings.empty_hint`，下面接【去首页逛逛】（D-17），放在三栏之前 |
| 口径说明（页面最下面） | 副文字 | 本地 | 三个指标的 `.hint` 原文各一行，和 ⓘ 里的同一句；邀请栏的说明已在栏头，这里不重复 |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 标题、栏名、期间、指标名与说明、邀请栏说明 | `earnings.title`、`earnings.section.*`、`earnings.period.*`、`earnings.metric.paid_count.name` / `.hint`、`earnings.metric.est.name_self` / `.name_promo` / `.hint`（预估的指标名分两键：自购栏用 `name_self`，分享与邀请栏用 `name_promo`）、`earnings.metric.credited.name` / `.hint`、`earnings.referral.note` / `.platform_note`（BR-TEXT-01） |
| 没有收益 | `earnings.empty_hint` |
| 「统计截至今天 10:00」 | `earnings.as_of`（BR-TEXT-01，2026-10-21 回写；{time} 取 as_of，按 BR-TEXT-11） |
| 金额 | BR-TEXT-10（已结算为负带负号） |
| 自购、分享栏头「查看订单」 | `earnings.view_orders`（BR-TEXT-01 收益看板文案表，2026-12-06 登记，D-17） |
| 没有收益时的【去首页逛逛】 | `favorites.go_home`（BR-TEXT-14 表 C，沿用；用法写在 BR-TEXT-01 `earnings.empty_hint` 一行，D-17） |
| 金额缺失 | 金额位「—」，读屏 `state.value_missing.a11y`；一栏全缺 `state.load_failed.title` / `.desc` + `state.retry`，按钮等待时 `state.loading`（BR-TEXT-10 细则「金额缺失」、BR-TEXT-14 表 C 通用状态键） |
| 加载中、加载失败、没有网络 | 骨架（读屏 `state.loading`）；`h5.load_failed` + `state.retry`；`net.unavailable` / `net.unavailable.desc` + `state.retry`（BR-TEXT-14 表 C） |
| 看板已关闭 | `error.30701`（BR-TEXT-14 表 A），只留返回 |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| issueH5Token（桥 `auth.getH5Token`） | 进页取令牌 | 10405 |
| getEarningsSummary（已实现，代码仓库 B2-13a #1764） | 进页、切平台、下拉 | 30701（`earnings.dashboard.enabled` 关闭） |
| 桥 `nav.open`（目标 `OrderList`，带子 Tab、月份、平台筛选）——**待上游（契约线）承接**（D-17，负责人 2026-12-04 定；现在契约里没有这种带筛选的跳转，参数名与路由参数由契约线定，见 `规划/04` §9 `nav.open` 行的标注） | 点「查看订单」 | — |

## 5. 权限点与开关

入口 `features.earnings.dashboard.visible`（由 `earnings.dashboard.enabled` 派生，04 §10.1）；邀请栏 `earnings.dashboard.referral_visible`（关闭时 referral 为 null）。各端 `since` 为 null，W6 随 F1-12 开放。从「查看订单」进订单页、再进订单详情后看到的入账说明、比价订单标识、跨商品归因的分享单、预售定金等，能力前提与开关同 `app-order-list.md`、`app-order-detail.md`（引用 `规划/09` CAP-TB-04、CAP-PDD-04、CAP-TB-07、CAP-JD-07、CAP-PDD-07，均未验证完，不写成已有能力）。

## 6. 稿上没画、实现要做的

今日 / 昨日 / 上月与邀请栏关闭的显示（版式同已有稿）；已结算为负的写法；胶囊命中区 ≥ 44、筛选项播报选中；大字号与窄屏。

- 二次改进稿已补画上面几种情况以及加载、出错、金额缺失（第 1 节），实现以改进稿为准。
- 从「查看订单」进订单页后，列出的订单可能比看板的「付款笔数」多（只付定金、已失效的订单在订单页看得到，不计入付款笔数，BR-FUND-25）；这是两页口径不同，不是算错，验收时不按条数相等判定。
- 看板不受金额隐藏开关影响，页面上没有眼睛（BR-TEXT-10 细则「金额隐藏」）。
- 下拉刷新用网页容器自带的，画板不演示。

## 7. 待定与不一致

- 已定（2026-10-21 回写）：统计时点行用 08 BR-TEXT-01 的 `earnings.as_of`「统计截至 {time}」，数值取 as_of（原写「待上游补键」）。
- 已定：`earnings.empty_hint`、`earnings.as_of` 已收进契约 `contracts/texts.default.json`（cea2f9b0 核对；原写「尚未收录」）。
- 2026-11-01 摘要同步（编排派工，按 08 与契约修正）：第 3 节预估指标名按 08 BR-TEXT-01 改为 `earnings.metric.est.name_self` / `.name_promo` 两键、统计时点行改引 `earnings.as_of`；第 4 节注明 getEarningsSummary 已实现（不在契约 planned 名单）；上面两条待上游已解决。画板不变。
- 已定（2026-12-06 回写，App 界面二次改进稿 D-17，负责人 2026-12-04 定，`docs/changes/20261206-App界面二次改进稿回写.md`）：加「查看订单」与新用户【去首页逛逛】两个出口；网页跳原生订单页并带筛选条件属契约增项，**待上游（契约线）承接**（`规划/04` §9 `nav.open` 行已标注）。
- 已定（2026-12-06，改进稿 X-7）：`earnings.metric.credited.hint` 原句不改。句里讲归属更正时冲减的半句对应的操作自 2026-10-18 起不开放（BR-FUND-25 仍保留这一算法定义），改不改按 规划/11 §7.1 交 Jev 判断后回写：不改 0.91、删去 0.06（`docs/changes/20261206-App界面二次改进稿回写.md` §8）；画板也照原文，负责人可随时推翻。
