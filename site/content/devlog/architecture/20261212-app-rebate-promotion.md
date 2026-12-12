---
title: "第 4 批 App 设计稿 · 返利首页与推广服务"
linkTitle: "12-12 返利首页与推广服务"
description: "核对平台返利说明、查商品返利、分享赚、邀请好友、收益看板的操作与运营配置。"
date: 2026-12-12
lastmod: 2026-12-12
doc_status: 现行
draft: true
weight: 4
search_keywords: [返利, 首页, 分享赚, 邀请好友, 收益看板, 平台入口, 比例, 运营配置, 推广收益, 收益明细]
---

> [!IMPORTANT] L2 · 交互设计提案，待看稿
> **先让用户查自己要买的商品能返多少，再给选品和推广入口。** 平台栏保留横滑图标和醒目的副标题。普通商品按报价展示单品预估金额。没有可核实的活动规则时不展示百分比。仅修改本机设计稿，未调整报价、分账、邀请归属和上线范围。
>
> [修订前后对照](http://127.0.0.1:1313/apk-practice/couli-b4/review/promotion/) · [返利首页](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#amount) · [比例对照](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#rates) · [分享赚](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#shareHub) · [邀请好友](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#invite) · [收益看板](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#earnings) · [运营与发版](#operations)

## 方案选择 {#decision}

| 方案 | 收益 | 取舍 |
| --- | --- | --- |
| 为每个平台固定填写百分比 | 扫读快 | 平台内不同商品和用户的实际报价可能不同，容易当成全站承诺，舍弃 |
| 展示单品预估金额与返利入口 | 可直接查同款、查看具体条件 | 默认使用，按 BR-PRICE-06、07 和 BR-TEXT-13 处理口径 |
| 特定活动展示比例 | 便于比较同类活动 | 只做可选对照。须有明确范围、口径、时间与审核数据，失效回退，当前未放行 |

```mermaid
flowchart TD
  A[首页] --> B[查商品返利]
  A --> C[平台返利说明]
  C --> B
  B --> D[商品报价与购买]
  D --> E[已同步自购订单]
  A --> J1[我的返利与推广入口]
  J1 --> E
  J1 --> G
  J1 --> H
  J1 --> I
  F[我的] --> G[分享赚]
  F --> H[邀请好友]
  F --> I[收益看板]
  G --> J[预览素材并主动分享]
  H --> K[活动规则与邀请海报]
  I --> E
  I --> L[分享订单]
  H <--> I
  I --> T[余额流水]
```

## 从实测线稿看缺口 {#comparison}

本机图册为 12 月 1 日保存的省推已登录实测线稿。本轮逐页对照。分享相关操作分散在多个页面，图册没有证明存在一个覆盖这些操作的同名入口。

| 参考路径 | 凑狸修订前 | 本轮采用的交互 |
| --- | --- | --- |
| [商品](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-product)、[转链](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-link)、[素材圈](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-material)、[查看图片](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-pr-gallery)、[渠道选择](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-pr-share) | 样例弹窗和列表，缺少从自己的商品到发给好友的连续操作 | [分享赚对照](http://127.0.0.1:1313/apk-practice/couli-b4/review/promotion/#share)串起链接识别、收藏选品、授权、生成、编辑、选图、预览、重试与订单回查。只分享所选的一件，不做批量群发 |
| [邀请](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-invite)、[粉丝页](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-fans) | 可复制，难以判断好友会看到什么、何时绑定以及怎样查结果 | [邀请对照](http://127.0.0.1:1313/apk-practice/couli-b4/review/promotion/#invite)展示邀请函、消息和落地页预览、规则、直属人数与入账入口。粉丝页实测为空，仅参考页面结构，不引入好友名单、层级或排行 |
| [全部收益](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-earn)、[订单](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-orders)、[筛选](http://127.0.0.1:1313/apk-practice/atlas/sheng.html#st-order-filter) | 汇总与订单联系弱，分享缺少非空明细，扣回影响已结算展示 | [看板对照](http://127.0.0.1:1313/apk-practice/couli-b4/review/promotion/#earnings)按时间和平台分开查自购与分享，解释付款笔数、预估、已结算，按账期进入订单并保留筛选 |
{.wide}

## 首页先解决能返多少 {#home}

[单品金额](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#amount)采用 PayPal 截图中的横排圆标、平台名、醒目数字和简短限定语。沿用凑狸的强调色。三平台均分，接入后才加入横滑栏。[五平台预览](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#five)中的抖音和唯品会只标明预览能力，不预留空格、不展示虚构报价。

| 平台栏状态 | 用户看到什么 | 点击后与失效处理 |
| --- | --- | --- |
| 默认有报价 | 同屏标明单品示例。每个平台显示一件商品的预估金额、商品简称和推广标记 | 打开[淘宝](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#learn-tb)、[京东](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#learn-jd)或[拼多多](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#learn-pdd)的条件、同一商品、操作步骤和常见问题。点单品进详情，底部进入对应平台专区或搜索 |
| [活动比例对照](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#rates) | 仅以虚构活动展示品类与比例，紧邻限定商品说明 | 点开看适用范围、时段、计算基础和上限。关闭「活动在投」恢复单品。未批准活动时禁止对外投放此模式，不给平台填固定数，不以售价和单品返利反推比例 |
| [无可用报价](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#plain) | 不出现数字 | 有平台能力时保留查询与教程。能力也失效时撤掉该入口。缺失字段不能显示成零 |
{.wide}

普通报价按 BR-PRICE-06、07、08 和 BR-CALC-20。文案按 BR-TEXT-13，参考图中的「返现」不进入用户界面。比例对照仅讨论信息排版。若将来有独立活动，服务端须提供已审核的活动引用、适用品类与商品、资格、规则版本、计算基础、上限和有效时间，还需确认与常规报价的关系。任一条件缺失或过期就退回常规形态。

- **查自己的商品**　顶部与首张卡直达[查返利](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#rebateCheck)。也可在搜索框提交示例。沿用 `POST /v1/inputs/parse` 的识别思路。多件先去重再选一件，单件显示同一报价和价格依据。修改输入立即撤掉旧结果。无返利可搜同类，无法识别可重试或按名称搜。画板只识别给定样例，不读取剪贴板、不上传内容。
- **跟进自己的订单**　「我的返利」直达已同步订单详情，遵循金额隐藏设置。无待跟进订单时给首单教程，游客显示登录提示，个人数据加载失败时不展示旧账号记录。禁止恢复按外部订单号查询、补录或找回的入口。
- **推广与邀请**　首页和「我的」复用同一资格判断。分享赚、邀请好友可直接打开。看板不可用时保留钱包。精选、清单与榜单排在服务之后，投放与撤下详见[首页卡组](/devlog/architecture/20261212-app-home-operations/#card-home)。

## 分享赚，从选品到发送前确认 {#share}

1. 打开[分享赚](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#shareHub)，读分享规则，试填商品链接或口令，或按平台筛选收藏。无内容、失效、无返利给出下一步。多条只用于选择商品，识别完成不自动创建分享。
2. 进入[分享商品](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#share)后，按 F-SHARE-10 至 13 和 BR-ATTR-10 校验分享权限。需要授权时可取消或模拟返回。`POST /v1/shares` 生成当前分享者的专属物料，失败后保留所选商品并允许重试。预估推广收益只在本人的分享页出现，不提前填入收藏列表。
3. 按 `copy.parts` 切换可选字段，编辑推荐语和附言，固定口令或链接与价格说明。选择素材、调整顺序、预览好友及朋友圈排版。原图保留原样，自有授权素材可试模板、拼图和长图。检查最终文字、海报、保存图片和接收视角均不自动包含 `est_promo`。
4. 复制、图片保存和系统分享各自确认。无微信可手动复制。相册权限不足可去设置。部分保存失败只重试失败项。交给系统不显示已送达。可从页头进入[分享订单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#share-orders)或看板，订单为空可回到选品。

## 邀请好友，先看受邀方会看到什么 {#invite}

[邀请好友](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#invite)对应应用内邀请页。规则见 BR-INV-18、19、20、24。使用 `GET /v1/invites/me` 提供的 `can_invite`、`invite_code`、`landing_url`、`poster_url` 与 `direct_count`。邀请码和链接可分别复制。邀请消息与打开链接后的注册说明可以切换预览，明确绑定条件、可补填时机、绑定影响和可见信息。点开预览不产生绑定。

| 右侧样例 | 应有行为 |
| --- | --- |
| 常规、无人受邀 | 邀请人数可为零。可读完整规则，点收益看板定位邀请汇总，点余额流水核对入账 |
| 有奖励活动 | 单独展示活动条件和完整规则。活动奖励与邀请推广收益分别解释。奖励资格和预算由服务端校验 |
| 无海报、海报失败 | 为空时收起预览。加载失败可重试，仍能复制。示例成图可预览、模拟保存与系统分享，码不可扫描 |
| 无资格、规则缺失、请求失败 | 无资格不展示码、链接和海报，不泄露原因。缺少文章隐藏对应链接，网络失败可重试。被识别为未成年时隐藏推广和邀请 |
{.wide}

文案与规则可使用文章 API 和现有受控容器。注册、邀请关系、奖励核验、相册权限及系统分享保留在已鉴权的业务流程中。H5 预览共享给系统的动作待桥接和端上验收。运营不能输入任意外链替代该流程。海报字段在当前接口按 `poster_url` 处理，规划中的模板描述与实际返回形态须在联调前统一。

## 收益看板，区分付款月和入账月 {#earnings}

[默认状态](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#earnings)与[含推广订单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck#earn-demo)可直接切换。按 BR-FUND-25、BR-TEXT-01、10、19 和 `GET /v1/earnings/summary` 的 `as_of`、`self`、`share`、`referral` 展示。正式客户端只读服务端统计，禁止从当前一页订单或余额流水合成汇总。

| 核对项 | 本机操作与预期 |
| --- | --- |
| 自购 | 本月样例预估 ¥2.34，已结算 ¥3.63。退款扣回 ¥1.10 另列在账单与流水。旧看板误将其抵减到已结算，本轮修正展示。归属更正出现的负数另有独立示例 |
| 分享 | 打开推广样例，本月预估 ¥1.26。上月付款的示例单本月入账 ¥0.86。点「已结算」说明可进余额流水，点分享入账看同一笔分享订单。钱包预估随样例切换，已收货部分不重复增加 |
| 对账 | 自购与分享分开切换今日、昨日、本月、上月和平台。月度订单按付款月查看，带入来源、平台和月份，返回保留筛选。账期明细切换自购和分享。日视图不伪造按日跳转。上月付款本月入账不能用本月付款列表解释 |
| 邀请 | 只显示本月与上月全平台合计，不参与上方日期和平台筛选。可去邀请页或查余额流水。邀请入账仅按授权字段显示，无个人订单详情 |
| 隐私 | `GET /v1/orders` 的 `scope=share` 使用 `masked_order_no`。`is_other_product=true` 时移除商品名、图片和详情跳转。分享订单不显示好友身份。邀请人数不下钻到名单 |
| 异常 | 缺字段显示未知，确实没有记录才显示空态。单栏失败局部重试，离线可恢复。隐藏邀请栏后邀请页仍有流水。关闭看板时保留钱包、订单和余额流水 |
{.wide}

## 运营可配置到哪里 {#operations}

**可维护内容、展示开关和已支持的跳转。金额、归属、用户资格和结算记录来自业务服务。** 以下区分已有契约和提案。画板右侧的切换器只改本地样例。

| 模块 | 已有配置或接口 | 仍需开发、审核或验收 |
| --- | --- | --- |
| 首页平台和卡组 | 复用平台、商品引用、内容素材和帮助文章。现有 `icon_grid` 和静态横幅不足以完整表达此稿 | 先增加组件、下发契约和后台预览。建议字段为稳定编号、平台、素材、商品或文章引用、目标类型、顺序、生效区间、版本范围和启停。查返利作为登记动作。模板和动作已支持后，运营增删卡片、排序、换图、改排期可免发版。新增原生动作、平台授权或新组件仍需开发 |
| 分享赚 | `share.taobao_enabled` 属于 `config.business`，`share.open_in_app.enabled` 属于 `config.general`。`share_domains` 管理分享域名。`help_links.share_rules` 指向审核文章 | 上述开关分别控制淘宝分享与回到 App，不能据此推断全部渠道已可用。生成、复制、相册、微信缺失回退、系统分享结果需逐端验收 |
| 邀请内容 | `help_links.invite_rules`、`help_links.invite_reward_rules`、`help_links.faq.invite_code_bind` 是文章引用。见[文章与 WebView](/devlog/architecture/20261212-app-home-operations/#guide-content) | 按允许变量编辑模板，审核背景图、禁用词和跳转。当前分享及邀请服务的 `poster_url` 均返回空，成图、背景替换与多模板需要实际接通，不能以画板预览代替 |
| 邀请奖励 | `growth.invite_reward.enabled` 与同前缀的 `amount_fen`、`daily_budget_fen`、`total_budget_fen`、`min_paid_fen`、`eligibility_days` 由相应权限控制 | 客户端使用服务端派生的 `invite.reward_enabled`、`reward_amount_fen`、`eligibility_days`。资格、预算不足、活动撤回以服务端结果为准。禁止用内容发布修改分佣或启用真实奖励 |
| 收益看板 | `config.general` 中 `earnings.dashboard.enabled` 派生 `features.flags['earnings.dashboard.visible']`。`earnings.dashboard.referral_visible` 控制邀请栏 | 同步首页、我的、邀请与分享入口。受版本和身份控制。跨页携带来源、平台和付款月需补全 `nav.open` 及接收页校验。邀请栏开关不等于邀请奖励开关 |
{.wide}

发布前按终端、版本、用户资格和时间预览，审核通过后分批发布。撤下时同时验证入口和旧链接。回退到上一份可用内容配置，复核有效期和权限。不得撤销已发生的邀请绑定、订单归属或账本记录。

## 反向质疑区 · 如果当前思路错了，最可能在哪翻车？ {#challenge}

- 用户可能把示例比例当作全平台的统一比例。范围不明确时应移除数字。
- 推广流程可能抢占自购路径。首屏优先查返利，推广与邀请保留明确入口和退出路径。
- 看板可能泄露其他用户信息或把预估误当作余额。只看本人有权查看的汇总，分别说明统计口径。

## 已实测 vs 仅静态推断 {#evidence}

| 范围 | 证据 |
| --- | --- |
| 真机留档 | 对照本机已有线稿与采集记录，未重新发起真实交易、授权、分享或邀请 |
| 浏览器实际运行 | 在本机第 4 批交互稿上，用 320、390、901、1280、1440 像素五种宽度逐一检查 46 个页面与状态，共 230 组。未见整页横向溢出或脚本报错。平台教程、查返利、多条选择、游客和未成年入口、邀请规则、授权回跳、生成重试、好友预览、筛选返回和钱包联动分别走查 |
| 交互评审与补证 | 首轮发现平台数字容易被当成全站比例，且邀请与看板未互通。第二轮截图确认范围提示、单品与订单区分、双向入口和筛选说明，指出邀请入账截图缺失和一处旧说明。已修订说明，补存[邀请汇总与流水](http://127.0.0.1:1313/apk-practice/couli-b4/review/promotion/#privacy)。浏览器复测在今日与单平台筛选下仍显示全平台月度合计，邀请行只保留通用类型、说明、日期、本人金额和余额，无好友标识、订单号或跳转。另验跨商品分享订单隐藏商品和详情入口 |
| 静态核对 | 对照 `rebate-platform` 的 `origin/main` 快照 `a1ae25f70`，检查 `contracts/openapi.yaml`、`content/domain/config-registry.ts`、`client-config.ts`、`growth/application/my-invite.ts` 和 `linking/application/shares.ts`。契约存在不等于 App 各端和后台均已上线 |
| 尚未验证 | 画板中的订单、报价、奖励及活动为合成样例。尚未接入后台发布、真实授权、转链、成图、系统分享、邀请绑定或收付款。账户、分享及邀请需按契约验证登录、绑手机、版本和业务资格。不得仅据原型放行 |
{.wide}
