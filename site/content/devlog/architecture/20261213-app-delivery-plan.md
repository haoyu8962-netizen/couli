---
title: "凑狸 App UI 由 GPT 开发 · 第 4 批派单与验收"
linkTitle: "12-13 App 派单与 Prompt"
description: "GPT 直接实现三端原生和 App 内自有 H5 界面，Claude 独立验收与评审。附原生与 H5 分工、后台发布和回滚路径、可复制的任务提示词。"
date: 2026-12-13
lastmod: 2026-12-22
doc_status: 快照
weight: 2
search_keywords: [GPT, Prompt, 派单, App, 组件, 后台下发, H5, 原生, 设计稿, 任务书, SDUI]
---

> [!NOTE] 后续进展（截至 2026-12-22）
> 第 4 批稿子已经定稿。负责人 12-16 放行界面开发（[变更记录](/decisions/changes/2026-12/20261216-4-app-33445/)），截至当天，安卓仓库的 #14、#15、#17、#18、#19（12-18 至 12-19）和 iOS 仓库的 #12（12-21）已合入各自主干，鸿蒙还没有。合入主干不等于已经发给用户，也不等于验收过。
> 正文里的「工程派单待同步」和各条派单是 12-13 的安排。之后的进度看[安卓](https://github.com/haoyu8962-netizen/rebate-android/pulls?q=is%3Apr+is%3Amerged)、[iOS](https://github.com/haoyu8962-netizen/rebate-ios/pulls?q=is%3Apr+is%3Amerged)、[鸿蒙](https://github.com/haoyu8962-netizen/rebate-harmony/pulls?q=is%3Apr+is%3Amerged)仓库的合并记录。

> [!IMPORTANT] L2 · 主开发已确认，工程派单待同步，涉及资金、归属、授权的工作另按 L3 验收
> **GPT / Codex 直接负责 App UI 开发。** 已实现的页面按新稿修改，未完成的接着开发。Claude 独立写验收测试，新的 Claude 会话审代码。
> [工程编排与登记](#start) · [给 GPT 的开发指令](#scope) · [先改安卓商品卡](#patch) · [续做查返利](#new)
>
> [任务顺序](#queue) · [原生与 H5](#ownership) · [后台怎么发](#ops) · [八条 Prompt](#prompts) · [57 项逐页分工](#matrix) · [验收](#acceptance)

本次设计基线为 **B4-20261213-01**，派单材料更新到 **UI-r2**。画板与组件样例不变。使用[固定画板](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck)、[组件中心](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#goods)、[逐页清单 CSV](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/pages.csv) 和 [GPT 读取清单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/manifest.json)。这些是本机资料。主画板以后仍会更新，已派任务继续按指定版本验收，修订时记录替代范围。[上轮浏览器复核](/devlog/audits/20261213-app-page-consistency/#evidence)仅证明交互稿在所测环境下可运行。

## 1. 给工程编排会话 · 登记分工并派给 GPT {#start}

```text
请按规划 11 §1.1 和 §7.3 第 17 项执行负责人 2026-12-13 的决定
「让 GPT 直接负责 App UI 开发」。角色已确认，按实际任务核对开工条件。
本机 http://127.0.0.1:1313 下的交接资料为
/devlog/architecture/20261213-app-delivery-plan/
/apk-practice/couli-b4/handoff/20261213-ui-r2/manifest.json
离线可查 UI-r2 交接包中的 DELIVERY.md 与 manifest.json。

核对规划与各仓主干、工程批准记录、受保护路径、派工工具和实现名单。
已有记录沿用，缺项按工程流程同步，保留非 UI 的原有规则。
核查在途分支、作者与验收测试，保护已有修改，冲突文件串行交接。
对已放行的 App UI 子任务登记 impl: codex、tester: claude
或原生端等价分工。Claude 独立写验收测试，先按规定过审、验证先红。
把真实任务号、工作树、允许路径、设计版本、交互样例和基线证据
随第 3 条交给 GPT 直接实现。新 Claude 会话只读审实现。

优先核对安卓已有搜索横排卡，双列布局单独登记。
有其他已放行的 UI 任务就按依赖继续派发。冻结项与未同步的工程校验
列明具体阻塞、归属和下一步。不得跳过校验、扩大权限或直接上线。
交回登记记录、已派任务与待处理项，严格区分三者。
```

## 先派什么 {#first}

1. **现在能做**。同步工程分工，核对原生仓主干与在途工作、页面宿主、接口、任务编号及设计冲突。给每页填证据列。已有工作接着做，避免让两个会话同时改同一个组件。
2. **满足放行条件后**。一次只改一个可验收的切片。以商品卡为例，先查旧文案键和映射，再对比同一商品在横排、双列和详情里的结果。试点通过后再迁移其他使用方。
3. **新流程按入口到返回验收**。先确认服务端能给什么、客户端在哪里接，再做正常、空、失效和取消路径。可从已有的单条解析起步，批量纠错另核接口。承接页不可用时不先露出首页入口。

[开发线总览](/devlog/lanes/#freeze)和[首单冻结范围](/decisions/changes/2026-12/20261202-d7e62369/)决定是否能开工。核对时首单仍聚焦安卓、拼多多先行、淘宝第二。仅影响观感的改版没有自动放行。原生新端、运营位、收藏和榜单等按各自范围排队。**这里的组号为建议，不写入实际任务台账。**

[规划 11 §1.1、§7.3 第 17 项](/plan/11-collaboration/)已记录[本次分工决定](/decisions/changes/2026-12/20261213-app-gpt-cd9e5/)。工程仓的批准记录、可派实现的任务名单和对应校验还需同步。编排负责登记、运行测试、提交和合并。GPT 在分配的工作树内写 UI 代码，业务逻辑仍由原负责方处理。

| 任务范围 | 主实现 | 交接要求 |
| --- | --- | --- |
| Android、iOS、鸿蒙原生页面和组件 | GPT / Codex | 主干与在途实现分开核实，复用已有组件，交付界面状态、交互、焦点与返回路径 |
| App 内自有 H5 与混合页面的展示部分 | GPT / Codex | 教程、消息、邀请和收益等页面消费已有接口，复核有桥、无桥、内容失效和返回 |
| 接口、文案契约、后台编辑与下发、站外 H5、系统桥、资金与授权 | 原负责方 | 与 UI 分开派，按原风险级和发布流程验收 |

**在途任务**保留原分支、作者和验证记录。已经由 GPT 编写规则测试的工作，按原隔离流程重建独立验收基线或拆续单。避免同一个实现者验收自己的改动。

## 如何拆任务 {#queue}

| 代码现状 | 交给实现者的任务 | 验收依据 |
| --- | --- | --- |
| 已有并能进入 | 在现有组件或页面做最小修改，列出不得改变的动作、数据和权限 | 同场景改前、改后、未受影响的反例 |
| 在途、只有部分页面或只有路由 | 核对原任务、差异和未完成步骤。优先续作，不覆盖工作树 | 从入口到目标再返回，记录版本、开关和提交 |
| 没找到可用实现 | 先查已有宿主与数据源。缺契约先补契约，缺视图才开新视图 | 正常与失败分支均有真实落点，旧版本可用 |
| 现有运营模块能满足 | 编辑内容、预览、发布、撤回演练 | 比对发布版本、接口结果及端上展示 |
| 设计与生效规范不一致 | 单列变更提案，分别标明设计意图、旧行为和兼容方案 | 先确认生效版本，再验新旧客户端 |

```mermaid
flowchart TD
  V[固定设计样例] --> I[查主干与在途任务]
  I --> D{已有实现吗}
  D -->|已有| P[列最小差异与回归用例]
  D -->|部分| R[续接已有工作]
  D -->|缺少| C[查数据和路由缺口]
  P --> G{规格一致且在放行范围}
  R --> G
  C --> G
  G -->|否| Q[记录依赖与待决定项]
  G -->|是| T[拆到单仓与单项任务]
  T --> E[验证入口、状态、返回和回退]
```

**先 00，再 01。** 后续编号表示负责范围，不代表全部串行。05 中已有的帮助正文可与客户端工作分开安排。06 的接口样例定下来后，表单和渲染可以分别推进，最终须用同一版配置联调。

| 建议组 | 前置 | 交付边界 |
| --- | --- | --- |
| B4-00 主干盘点与规格对齐 | 先核对分工与开工条件 | 核实版本、旧任务、冲突、证据。没有放行的工作只输出建议 |
| B4-01 商品卡试点 | 对应规格、文案契约及单项放行 | 01a 改已有搜索横排卡。01b 单独核实双列布局、切换和返回位置。详情保留购买 |
| B4-02 查返利与购物 | 01 通过，识别增量另核 C1 | 复用搜索、原生识别和报价复核。先拼多多，再淘宝。AI 按端拆单 |
| B4-03 订单、我的与设置 | 对应范围放行，卡片依赖 01 | 订单列表与详情分组，账户与设置另组。新稿不加找回功能，旧入口另评 |
| B4-04 钱包与提现 | 逐项放行，涉及资金与身份单独评审 | 区分改版和业务变更。只改展示，保持真实数据、授权及原操作 |
| B4-05 指南、消息和内容 | 帮助正文可独立拆分，新增能力须定契约 | 先用帮助正文，再补课程、进度和练习。消息、公告、协议分别验收 |
| B4-06 新版首页与后台投放 | 确认首页取舍并放行新增范围 | 先定模板与兼容样例，再分别派服务端、编辑表单与客户端。接入 02、03、05 已可用目标 |
| B4-07 我的更多服务与搜索顶部 | 核对 CT-27a、B1-36 等 C2 旧单 | 查已有任务再续，不重复建单。服务端、管理后台与客户端缺一项都不能算已接通 |
| B4-08 分享赚、邀请与收益 | 核在途及阶段限制，奖励另核 C2 | 分拆选品、素材、站外落地、邀请、看板。每项按版本和资格开入口 |
| B4-09 榜单、收藏与发现 | 榜单与收藏核 C2，新增页先定数据源 | 按榜单、收藏、足迹、清单、类目、活动拆分。先交付承接页，后投放入口 |
| B4-10 月度账单 | 按 P1 独立评估 | 账期、明细来源和数据权限明确后再开工，与收益看板、余额流水分开 |
| B4-11 iOS 与鸿蒙逐端跟进 | 对应端解冻、同功能规格稳定 | 沿用同一组样例和业务断言，分别实现系统控件并验收。不能把安卓通过当成三端完成 |
{.wide}

## 原生、H5 和运营分别负责什么 {#ownership}

**原生负责画面和操作，后台可以决定其中的内容。** 例如首页卡片由原生绘制，后台选择素材、顺序和已登记的去向。卡片点开后，可以进入原生查返利，也可以进入自有 H5 教程。无需为每条运营内容开发独立页面。

| 建议承接 | 第 4 批范围 | 具体分工 |
| --- | --- | --- |
| 原生 32 项 | 首页、搜索、详情、AI、订单、我的、钱包、提现、设置、分享选品和编辑等 | iOS 用 SwiftUI，安卓用 Compose，鸿蒙用 ArkUI。沿用系统导航、弹层、输入、分享和现有设计令牌。各端维护自己的公共组件 |
| 自有 H5 18 项 | 指南、帮助、协议、消息、公告、流水、邀请、收益看板等 | 复用一套内容页面。通过可信容器打开，只有已登记、当前版本支持的动作可交给原生。月度账单等新增项为建议 |
| 混合 5 项 | 订单帮助、提现须知、邀请海报、活动商品、平台教程 | 原生管交易上下文、账户状态及系统操作。正文和可更新内容由可信页面或内容接口承接 |
| 外部浏览器 H5 2 项 | 好友打开分享链接、好友打开邀请链接 | 提供无桥路径。分享和邀请的归属分开核实。App 内链接落地单独核原生宿主 |
| 不计入页面数的工程能力 | 运营后台、页面服务、配置中心、内容与业务接口 | 后台管可编辑内容和投放，业务服务给事实数据。系统权限、跳转与授权仍由客户端按规则执行 |

以上是对 57 个画板状态的**建议主责**，包含子页、阅读态与半屏，不等于新增 57 个路由。以[页面清单](/plan/01-requirements/)、[前端架构](/plan/03-frontend-architecture/)和各端生效路由为准。第三方页面走隔离容器，不注入 App 桥。劳务协议的文本可以更新，签署必须原生完成。

## 开发前先解决的冲突 {#conflicts}

| 画板意图 | 派单前需要核对 |
| --- | --- |
| 商品卡只显示「预估返 ¥2.34」，详情保留购买 | 既有 `btn.buy.rebate` 被多个场景共用。先按 BR-TEXT-12、BR-TEXT-14、BR-TEXT-10 对齐卡片和详情两种展示，再更新字典、兼容样例与端上快照。格式走已有金额规则，金额未知、不可见、无返利或失效时分别处理 |
| 首页采用互动卡片 | 旧规格仍有十格方案。明确新版替代哪些区域、旧包用什么布局。保留搜索和返回，不能让旧包因不识别新模板出现空首页 |
| 新订单帮助无输入订单号和找回入口 | 旧 H5 与路由表仍有 `FindOrder`。本轮不恢复入口，另核旧消息链接、存量记录与旧端兼容。删除接口或改变订单归属不在 UI 单内 |
| 简化卡片角标和说明 | 不再硬编码重复角标。服务端有披露要求的 `ad_label`、价格口径及 AI 提示按 BR-TEXT-17、BR-PRICE-17、BR-AI-10 核对，不能按截图批量删除 |
| 新平台、收益与邀请 | 展示样例不能开通平台、发奖或改变分佣。收益看板、分享赚、榜单、收藏等需检查路由版本、实际宿主、身份与开关，样例中的金额不可作业务默认值 |
{.wide}

## 后台如何下发 {#ops}

先复用现有首页配置服务。建议在已有编辑器上增加运营人员可直接使用的表单，分成平台栏、互动卡片、精选、教程与投放记录。首页编排、文章管理、配置开关和订单服务分别维护自己的版本和权限。

| 场景 | 静态核对到的基础 | 还需做什么 | 何时需要发版 |
| --- | --- | --- | --- |
| 首页已有模块 | 已有整页草稿、预览、灰度、版本历史与回滚，服务端另有整页定时接口。原生可识别横幅、图标网格、商品横滑与网格、活动入口、公告、信息流、弹窗八类 | 先核对本次使用的字段、素材和目标在目标端均生效。整页排期与单卡排期分别验证 | 用已支持的模块和合法目标换内容，一般不用发 App 版 |
| 新版互动卡 | 现有商品横滑与图片横幅不能完整表达混排卡组 | 先登记模板、卡片标识、顺序、标题、图片、按钮、目标、受众、时间窗、最低端版本与失败处理，补原生渲染和后台表单 | 第一次支持需发客户端版。之后同模板第六张卡可下发。新增交互或动作需再评估版本 |
| 平台横栏与比例 | 已有部分平台能力与帮助文章，参考比例仍为[配置提案](/devlog/architecture/20261212-app-rebate-promotion/#platform-rate) | 平台标识、顺序、依据、适用范围、有效期、教程共用一个审核版本。缺依据不显示数字，无目标不占位 | 已支持平台改顺序或有效比例可按配置发布。接入抖音、唯品会等新能力还需接口、路由及端上适配 |
| 精选与主题清单 | 商品池、横滑及分段取数有基础 | 选商品引用，不填价格。清单承接、换组去重与预算重算单独验证 | 已有商品池换品与新增清单交互分开判断 |
| 我的更多服务、搜索顶部 | `me.more_services`、`search.search_top` 已有契约。核对时存储范围、下发和客户端接线尚未齐全 | 复查现有任务及迁移。入口先按版本过滤，再核路由和可用状态。固定的钱包、隐私、设置不受投放影响 | 首次端上接入要发版，之后只换合格条目可下发 |
| 指南、平台教程、公告与规则 | 有文章读写接口、帮助页和可信 WebView | 先上帮助文章。课程目录、练习、进度和可视化编辑另核。正文外放受控动作，外链不能自行发起交易 | 内容更新可单独发布。新增桥方法或系统能力需发客户端版 |
| 商品、订单、收益、提现 | 由对应业务服务提供 | 运营可引用已审核的规则说明，不能在页面配置里直接写金额、改资格、状态或结算 | 业务能力按各服务和客户端依赖单独验收 |

**一次完整投放演练**　以已有五张互动卡，再新增一张新手教程为例。以下流程是目标验收场景。

1. 运营选择已登记的教程模板，填写标题，选择已审核素材、文章及有效时段。通过选择器指定落点，后台生成结构化配置。无需手写 JSON 或粘贴脚本。
2. 保存为草稿。服务端核对模板、字段、图片、文章状态、受众、版本和跳转白名单。新模板缺兼容策略、文章已撤下或目标未登记时指出具体问题。
3. 用预览令牌在目标安卓版本和一个旧版本检查。新版横滑到第六张，点击看教程，完成练习后回到第六张。旧版继续显示能用的布局。切换游客状态不得带出个人信息。
4. 在获准的测试环境发布。比对后台页面版本、客户端收到的模块和实际展示。模拟目标过期、配置失败、离线、撤下到一张和全部撤下。剩一张隐藏翻页点，零张收起该组，搜索仍可用。
5. 回滚页面版本并核查缓存失效。回退时重新校验文章、活动、商品和平台状态，已失效目标不能复活。文章单独撤稿，开关单独回退。真实生产发布另行授权。

**开发定位**　首页读取 `GET /v1/pages/home`，核对 `version`、`ttl_sec` 和 `sections`。商品分段取数用 `GET /v1/pages/{page_key}/sections/{section_id}/items`。全局开关读 `GET /v1/config`。帮助目录与正文用 `GET /v1/articles` 和 `GET /v1/articles/{article_id}`。管理端复用 `/admin/v1/pages/{page_key}` 及其预览、发布、灰度、定时与回滚接口。字段以所用版本契约为准，新增字段不能先写入生产配置。

参看[首页模块与运营入口](/devlog/architecture/20261212-app-home-operations/#entry)、[教程与 WebView](/devlog/architecture/20261212-app-home-operations/#guide-content)、[我的与钱包](/devlog/architecture/20261212-app-me-review/#operations)、[分享与收益](/devlog/architecture/20261212-app-rebate-promotion/#operations)。

## 后续可复制的 Prompt {#prompts}

[第 1 条在文首](#start)。第 2 条处理规格冲突，第 3 条是 GPT 主开发指令。第 4、5、7 条是具体实现示例，第 6 条给后台编排，第 8 条给独立 Claude 评审会话。每个开发会话只领一个范围明确的子任务。清单地址只对运行本机站的环境有效。

### 2. 给规划与契约负责人 · 先消除冲突 {#align}

```text
以下路径相对于 http://127.0.0.1:1313 。
请以 B4-20261213-01 为候选设计，按
/devlog/architecture/20261213-app-delivery-plan/#conflicts
核对生效的规划、设计规格、业务规则、文案字典、路由、
服务端返回和三端锁定快照。
输出一份最小变更提案和新旧客户端用例。
重点处理商品卡与详情共用文案键、首页旧布局、历史 FindOrder、
价格口径和推广标记。卡片有明确报价时只显示预估返和金额，
详情保留购买。无金额、隐藏、下架、券失效、缺旧键、
读屏与真实价格来源逐项说明。
先查是否能复用已有合法文案及展示变体，
必要时提议独立文案键和兼容策略。禁止改全局文字、
截掉服务端字符串、手改生成文件或用运营文案承载金额。
标清需回写和需决定的范围，未获批不改正式规则，不放行功能。
```

### 3. 给 GPT · 直接实现 App UI {#scope}

已确定由 GPT 主开发。工程侧按[第 1 条](#start)同步派工后，随真实任务书使用下方指令。已有实现与新增页面都适用。

```text
你是凑狸 App UI 主开发 GPT / Codex。直接实现本次任务书中
已放行的界面与交互，按允许的路径交付代码和可复核的变更。
从任务书读取真实任务号、工作树、目标端、允许路径、设计版本、
交互样例和验收用例。B4-20261213-01 对照清单可在本机读取。
http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/manifest.json

先对照目标仓规范、在途改动、路由实际挂载、组件、接口和锁定版本。
已有页保留路由与状态，只改有差异的部分。未完成页沿原结构补完。
新增页复用组件和接口，补齐入口、返回、空态、错误、重试与无障碍。
后台内容只消费已登记模板和动作。混合页仅实现分给你的展示交互。
契约缺口与业务判断单列交回，继续完成不依赖它们的已放行部分。
不覆盖他人改动，不改验收测试、业务契约、归属、资金、权限和发布配置。

写实现及任务允许的单元测试，按仓库规则做类型检查和静态检查。
把构建、实跑测试、设备及截图对照列给编排执行，按返回结果修复。
交回变更文件、复现步骤、实测与待验清单、回退办法。
不自行提交、合并或发布。交全新 Claude 会话独立评审。
```

### 4. 给 GPT · 修改安卓搜索横排商品卡 {#patch}

```text
按第 3 条的开发分工执行已放行的安卓搜索横排商品卡子任务 B4-01a。
目标样例和详情反例见本机组件中心。
http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#goods.list
另看 #price.normal。先核对 BR-TEXT-12、BR-TEXT-14 和文案键。
若卡片与详情还共用一条购买文案，先按第 2 条处理正式契约冲突。

从 SearchScreen 的 ProductCardList 查起，沿 ProductCard、
ProductCardMapper 和 PriceModels 定位搜索横排的展示逻辑。
有明确单一报价时，金额按钮只显示「预估返」和金额。详情保留购买。
保留 onBuyIntent、已有覆盖文案、隐藏金额、无报价与失效行为。
不得改全局 BuyButton、默认搜索展示、价格算法和交易动作。
图片进详情、信息按钮看说明、金额按钮走原流程。取消返回保留筛选与位置。
读屏只播报一次金额。对照明暗、最大字号、长金额与下架状态。
交回代码差异、测试要求和回退办法，由编排安排设备取证。
搜索双列布局另派 B4-01b，不要把首页网格预览当成已接好的搜索双列。
```

### 5. 给 GPT · 补完安卓查返利界面 {#new}

```text
以下路径相对于 http://127.0.0.1:1313 。
按第 3 条直接实现 B4-02 的一个安卓查返利界面子任务，
仅在范围和契约已经放行后实施。参考以下样例。
/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#parse.batch
另对照 #parse.ok。
先查已有输入识别、剪贴板同意、搜索与解析接口和在途工作，
能复用就接入。交付首页搜索和互动卡共用的查返利操作。单条正确、
重复、多条混合、无返利、无法识别、编辑失效、重试、
取消登录分别给出路径。编辑后旧报价失效，重查后才可进入详情，
返回保留原文和位置。
核对服务端能否提供逐条结果，不支持的分支单列契约缺口，
不自行拆成批量请求。没有可用目标就不投放对应卡片。
验收需录屏或截图、解析用例、入口一致性和返回断言。
不得改变授权范围、自动外跳、写入真实订单或用样例补接口。
```

### 6. 给编排者 · 后台下发拆单 {#dispatch-ops}

```text
以下路径相对于 http://127.0.0.1:1313 。
按以下派单说明的后台章节，
/devlog/architecture/20261213-app-delivery-plan/#ops
为 B4-06、07 拆任务。先读 home-schema、routes、
页面读取和管理端现有实现，查 CT-27a、B1-36 以及相关在途任务，
复用已有后台和发布能力。
原生模板渲染及 App 内自有 H5 界面交给 GPT，独立 Claude 写验收，
新 Claude 会话审实现。契约、下发服务与后台编辑器按原分工。
分别输出契约与正反样例、服务端校验及版本过滤、运营表单与预览、
安卓原生渲染、后续双端适配、联调回滚六类任务。区分现有能力、
待补及仅提案。每项给依赖、允许字段、拒绝条件、发布范围、
旧版本回退和实验证据。无任务放行时只出计划。
试验用例为新增第六张同模板卡，调整顺序，撤下一张，
过期到仅剩一张和全部撤下，再回滚。
验证平台参考比例在首页与教程同版，过期只撤比例。
用旧版客户端确认仍能搜索。禁止把商品金额、订单结果、授权、
任意脚本或未登记跳转交给运营。不得发布到生产。
```

### 7. 给 GPT · 实现 App 内自有 H5 新手指南 {#web}

```text
以下路径相对于 http://127.0.0.1:1313 。
按第 3 条实现已放行的 B4-05 自有 H5 界面子任务。参照课程目录。
/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#lessons.guide
再切换 #lessons.article。先复用 Help 分类、
单篇文章与现有内容接口，按目录、步骤、问答、练习、返回续读验收。
区分文章可更新与课程编排、进度同步尚缺的能力。
原生保留导航、会话和系统操作。练习按钮置于正文外，
检查桥能力并调用已登记的目标。浏览器无桥时给手动步骤，
取消登录回原课，文章失效可回目录。不得给第三方网页开桥、
读取任意账号字段或从正文执行脚本。
输出内容配置项、原生依赖、已有页面复用证据、无桥与过期测试、
截图、未验项和撤回办法。
```

### 8. 给全新 Claude 会话 · 只读复核 GPT 的实现 {#review}

```text
以下路径相对于 http://127.0.0.1:1313 。
你独立于本单实现和验收测试作者。只读复核 GPT 交回的一个 UI 变更。
/devlog/architecture/20261213-app-delivery-plan/#acceptance
对照任务书、有效规范、B4-20261213-01 的同一样例、
提交差异和实际运行产物。从独立验收证据核对结果，缺实测时交编排补跑。
先核对编排交回的验收测试基线、文件哈希与实现差异，确认未修改冻结用例、
未超出允许路径。缺证据时列为待验，越界修改退回。
检查路由能否进入和返回，显示与动作是否一致，权限和版本是否正确，
空数据、断网、过期、退出账号、旧客户端和回滚是否安全。
涉及后台时对照发布的版本、实际响应、客户端展示与撤回后的结果。
涉及资金、归属和授权时分开列真实闭环证据。
输出按严重度排序的问题，逐项给复现步骤、预期、实测、路径和证据。
最后标明可验收、需修改、未验证，
不能用浏览器交互稿或 Mock 代替真机结论。不要改代码、合并或发布。
```

## 单项交付与验收 {#acceptance}

每张 App UI 任务书明确 GPT 主实现、独立 Claude 验收测试作者和全新的 Claude 评审会话。用真实任务号替换建议组号，附上可访问的目标版本和具体样例。编排确认依赖、目标仓与可写范围后再分派。

| 字段 | 安卓商品卡试点的填写示例 |
| --- | --- |
| 目标与反例 | [横排卡（01a）](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#goods.list)、[双列卡（01b）](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#goods.grid)只保留预估返金额。[详情页](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/library/#price.normal)保留购买 |
| 范围 | 01a 只改已有安卓搜索横排卡展示与映射。01b 另行核实并接入双列。先确认公共组件使用方，未经确认不改其他端或交易流程 |
| 前置 | 正式文案场景已对齐，任务获准。记录基线提交、锁定契约版本、设备和开关 |
| 操作证据 | 同一商品分别点图片、信息按钮和预估返按钮。核对详情、说明、原有授权或下单确认流程互不串触。取消后位置和筛选不丢 |
| 状态与视觉 | 检查有券、无券、无金额、金额隐藏、异常与失效。浅深色、默认和最大字号、最长内容下核查价格行、返利标签、主按钮和金额格。沿用三端视觉验收表 |
| 完成与恢复 | 附改前改后截图、测试名与结果、未测项、回退步骤。若旧包文案错误、误触转链或金额异常，停止扩大范围，回退对应展示变更，不回滚订单 |
{.wide}

## 逐页分工 {#matrix}

57 项中，32 项原生、18 项 App 内自有 H5、5 项混合页面的**界面部分**由 GPT 负责，2 项站外 H5 沿用原分工。后端、桥与交易行为单独验收。清单已逐项标注实现、测试与评审角色。

左列打开固定画板，第二列给出建议主责与可复用宿主，第三列为派单重点。横排与双列商品卡作为共用组件另列 01，「更多服务」与搜索顶部另列 07。子页标注父级路由的，不应因此新增同名路由。**表内的新增、扩展都是待核计划。**

### B4-02 查返利与购物 {#pages-02}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [搜索与结果](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=query.start#search) | 原生 · `Search` | **改造**　复用商品卡和已有检索。核对排序范围与平台能力，不用展示样本替代全量排序 |
| [商品详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=price.normal#detail) | 原生 · `ProductDetail` | **改造**　保留详情购买按钮、已有授权和外跳流程，补报价变化与下架态 |
| [AI 助手](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=assistant.start#ai) | 原生 · `AgentChat` | **分端**　安卓与鸿蒙核对现有商品卡，iOS 先核主干占位及在途实现，不合并改模型 |
| [查返利](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=parse.empty#rebateCheck) | 原生 | **扩展**　复用原生识别与解析。独立入口、批量纠错和重新查询需补，不改变读取同意 |
{.wide}

### B4-03 订单、我的与设置 {#pages-03}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [我的订单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=orders.self#orders) | 原生 · `OrderList` | **改造**　核对现有自购与分享筛选、月份和状态回显 |
| [订单帮助](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=orders.help#order-help) | 混合 · `Help` | **扩展**　原生保留订单上下文，帮助正文走可信 H5。新稿无找回表单，历史入口单列兼容 |
| [我的](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=balance.me#me) | 原生 · `Me` | **改造**　固定账号与钱包入口，更多服务另接配置，不用运营内容覆盖个人数据 |
| [设置](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.settings#settings) | 原生 · `Settings` | **改造**　按身份展示操作，开关与进入子页分开 |
| [修改昵称](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.nickname#settings) | 原生 · `Settings` | **改造**　已有设置子页，检查校验、保存和取消 |
| [更换手机号](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.phone#settings) | 原生 · `Settings` | **改造**　复用换绑验证，核实端上入口，未确认不保存 |
| [授权管理](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.auth#settings) | 原生 · `AuthManage` | **改造**　按实际平台授权状态展示，保留撤销和返回 |
| [注销账号](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.delete#settings) | 原生 · `DeleteAccount` | **改造**　保留身份及公开版门槛，验证取消和退出 |
| [隐私中心](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.main#settings) | 原生 · `PrivacyCenter` | **改造**　沿用系统权限与固定协议入口，清单正文复用协议页 |
| [通知设置](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=account.notifications#settings) | 原生 · `Settings` | **改造**　区分系统通知权限和应用内偏好 |
| [关于凑狸](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.about#settings) | 原生 · `About` | **改造**　按安装版本与备案信息展示 |
| [联系客服](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=service.normal#contact) | 原生 | **改造**　复用客服唤起及失败半屏，保留手动重试，不新建等价路由 |
| [分享订单详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=orders.shareDetail#share-orders) | 原生 · `OrderDetail` | **扩展**　按分享订单权限核验明细与脱敏，缺字段时不可推算 |
| [订单详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=orders.detail#orders) | 原生 · `OrderDetail` | **改造**　保留订单时间线、进度与上下文帮助 |
{.wide}

### B4-04 钱包与提现 {#pages-04}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [我的钱包](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=balance.wallet#wallet) | 原生 · `Wallet` | **改造**　保留金额显隐范围和缺失重试，关联流水 |
| [提现](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cashForm.entry#wallet) | 原生 · `Withdraw` | **改造**　金额和资格由服务决定，完成前置后回填，不自动提交 |
| [提现须知](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cash.rules#withdrawRules) | 混合 · `Withdraw` | **扩展**　原生展示实际限制，通用说明可引用已审核的帮助文章 |
| [提现记录](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cash.records#wallet) | 原生 · `WithdrawRecords` | **改造**　复用提现记录与状态，核实消息定位 |
| [余额流水](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=statements.ledger#wallet) | H5 · `Ledger` | **改造**　复用余额流水，查看来源和按账期返回 |
| [实名认证](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cashForm.verify#me-real) | 原生 · `RealName` | **改造**　身份判断保留在原流程，失败后可返回提现 |
| [收款账号](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cashForm.payee#wallet) | 原生 · `PayoutAccount` | **改造**　原生验证收款账号，核对取消不覆盖旧值 |
| [劳务协议](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=cashForm.agree#wallet) | 原生 · `LaborAgreement` | **改造**　正文按有效版本读取，签署和确认在原生 |
{.wide}

### B4-05 指南、消息和内容 {#pages-05}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [新手指南](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=lessons.guide#guide) | H5 · `Help` | **扩展**　先用帮助文章承接，课程顺序、跨课进度和练习需扩展 |
| [消息中心](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=notices.all#inbox) | H5 · `Messages` | **改造**　复用消息和未读数据，核对跨端已读与落点 |
| [帮助中心](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=lessons.help#help) | H5 · `Help` | **改造**　既有帮助列表与详情，核实分类和练习返回位置 |
| [用户协议](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.terms#settings) | H5 · `Agreement` | **改造**　复用协议版本与包内副本，核验离线回退 |
| [隐私政策](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.policy#settings) | H5 · `Agreement` | **改造**　核对线上版本和本地可读副本，保留首启访问 |
| [个人信息收集清单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.collection#settings) | H5 · `Agreement` | **复用**　同一协议阅读器，按类型展示收集清单 |
| [第三方共享清单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=privacy.sharing#settings) | H5 · `Agreement` | **复用**　同一协议阅读器，按类型展示共享清单 |
| [意见反馈](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=service.feedback#feedback) | H5 | **新增**　建议可信 H5 表单。先确认反馈受理、隐私与失败重试，不能假报成功 |
| [公告详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=notices.bulletin#inbox) | H5 · `Notice` | **改造**　复用公告正文，过期保留返回 |
| [课程详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=lessons.article#guide) | H5 · `Help` | **扩展**　正文复用文章，练习按已登记动作，取消后留在本课 |
| [帮助详情](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=lessons.answer#help) | H5 · `Help` | **复用**　使用已有单篇文章，返回问题列表原位置 |
| [平台教程](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=stores.lesson#learn-jd) | 混合 · `Help` | **扩展**　原生展示平台操作与同版比例，帮助文章承载教程和问答 |
{.wide}

### B4-06 新版首页与后台投放 {#pages-06}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [首页](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=home.member#rates) | 原生 · `Home` | **改造**　现有首页渲染器保留搜索和兜底。新增平台栏、互动卡组，个人进度独立读业务接口 |
{.wide}

### B4-08 分享赚、邀请与收益 {#pages-08}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [分享赚 · 编辑](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=share.edit#share) | 原生 · `ProductShare` | **待接通**　找回在途编辑与系统分享工作，核实合并状态和开放版本 |
| [邀请好友](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=invite.owner#invite) | H5 · `InviteShare` | **改造**　复用邀请页，活动奖励按资格、阶段和开关另验 |
| [补填邀请码](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=invite.code#me-backfill) | 原生 · `InviteBackfill` | **待接通**　核对原生宿主与账号资格，路由登记不代表可达 |
| [分享赚 · 选品](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=share.select#shareHub) | 原生 · `ShareHub` | **待接通**　检查在途选品实现与链接识别，公开版入口按版本开放 |
| [分享链接预览](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=share.friend#share) | 外部 H5 | **改造**　分享中间页已有代码，浏览器不注入桥。App 内 LinkLanding 另核 |
| [收益看板](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=earnings.normal#earn-demo) | H5 · `Earnings` | **待接通**　已有 H5 代码，路由版本未开放。只读汇总跳回原生订单 |
| [邀请海报预览](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=inviteMore.poster#invite) | 混合 · `InviteShare` | **扩展**　邀请页渲染海报，保存和系统分享只调用已支持动作 |
| [好友打开邀请链接](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=invite.guest#invite-preview) | 外部 H5 | **待核**　分开核验邀请落地、邀请码传递及原生拉起，不能复用商品落地归属 |
| [邀请好友规则](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=inviteMore.rules#invite) | H5 · `InviteShare` | **复用**　同一邀请流程展开审核规则，区分邀请关系和奖励 |
| [邀请奖励活动规则](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=inviteMore.reward#invite) | H5 · `InviteShare` | **扩展**　只展示有效活动条款，奖励能力另行放行 |
{.wide}

### B4-09 榜单、收藏与发现 {#pages-09}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [全部分类](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=picks.categories#categories) | 原生 · `Search` | **新增**　建议在搜索内增加分类层级，需类目树与可用搜索词 |
| [热销榜](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=rank.full#rank) | 原生 · `HotRankList` | **待接通**　路由版本未开放，核对榜源和名次。预览与完整榜单分开 |
| [活动日历](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=events.now#campaign) | H5 | **新增**　建议先做只读活动日历，需活动源、时区、过期状态及落点 |
| [我的收藏](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=goods.star#favorites) | 原生 · `Favorites` | **待接通**　核对收藏接口、路由版本、批量移除和失效状态 |
| [浏览足迹](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=saved.history#rates) | 原生 | **新增**　先定记录范围、跨账号隔离与清除策略，清空不影响收藏 |
| [活动商品](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=events.topic#campaign) | 混合 | **新增**　建议活动介绍用 H5，商品与返利复用原生结果和详情。须先登记目标 |
| [主题清单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=picks.budget#list-budget) | 原生 | **新增**　建议复用结果列表，新增清单引用和按有效报价重新筛选 |
{.wide}

### B4-10 月度账单 {#pages-10}

| 页面 | 建议承接 | 如何处理 |
| --- | --- | --- |
| [月度账单](http://127.0.0.1:1313/apk-practice/couli-b4/handoff/20261213-ui-r2/batch4/?layout=deck&sample=statements.bill#bill) | H5 | **新增**　建议只读月账单，属 P1。先核实账期和专属接口，不从收益汇总推算 |
{.wide}

## 反向质疑区 · 如果当前思路错了，最可能在哪翻车？ {#challenge}

- 规划已经调整，旧派单工具仍可能沿用原分工。核对实际生成的任务书、实现者身份与允许路径，用后台、站外页和资金写入任务反向测试，防止 UI 权限外溢。
- 只搜到页面文件就判为已实现，可能忽略未挂载宿主、占位或版本未开放。至少保留一次从真实入口进入和返回的证据。
- 整页发布成功容易掩盖新版卡组、参考比例和旧端兼容缺口。必须比较发布版本、响应内容与实际展示三处。后台预览通过不能代替旧端回退测试。
- 为追求统一而替换共用文案，可能误改详情、无金额或隐私状态。把同一商品的详情当作必须保持不变的对照。
- 减少前台入口不等于删除存量行为。订单帮助要核对旧消息、外链和旧客户端的返回路径。涉及业务规则时单独记录决定。

## 已实测 vs 仅静态推断 {#evidence}

| 项目 | 本轮证据 | 仍需验证 |
| --- | --- | --- |
| 分工与派单 | 2026-12-13 更新规划、任务模板及交接包。在 1440 和 1280 像素宽度核对 8 条指令和复制按钮、57 项页面链接、页内跳转及控制台，未见报错。清单分工和画板文件已校验 | 工程批准登记和校验尚未切换。需核对实际派单、独立验收和评审记录 |
| 本机固定稿 | 在 390 像素宽度逐一打开 57 项，检查指向的组件，点击 53 个非底栏页的返回。另载入 29 组共 141 个样例，检查空白、溢出和控制台错误 | 只证明交接资料可用。不能推断原生三端交付进度 |
| 代码与接口 | 2026-12-13 核对本次获取的规划、平台及三端远端主干、关键工作树、路由、文案、页面配置和任务记录。Gemini 4 Neon 对脱敏分工摘要补充了验收风险 | 属静态核查。派工时重读台账、版本与在途变更，逐端补运行证据 |
| 新能力与生产 | 互动卡组、平台参考比例、新课程进度、月度账单等均按提案处理。未修改 App、后台或生产配置，未创建真实任务 | 尚未进行线上下发、客户端实机联调或资金、归属、授权闭环验收 |
