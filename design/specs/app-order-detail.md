# 订单详情 OrderDetail（App 原生）

> 2026-12-18 起不做订单找回（[变更记录](../../docs/changes/20261218-不做订单找回改为订单帮助.md)）：原因区不再出【去找回】，页尾固定一行「订单帮助」，点开进 `Help`。iOS 已按此实现。

- 核对版本：规划提交 32a9765（负责人 2026-10-21 定稿 App 内高保真第 2 批，`docs/changes/20261021-App内高保真第2批定稿.md`）；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-money/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 2 批定稿」。App 界面二次改进稿（2026-12-04 定稿，2026-12-06 回写，`docs/changes/20261206-App界面二次改进稿回写.md`）画板 `pages/order-detail` 在私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库；本规格里写「改进稿」的行和条目以它为准
- 路由：`OrderDetail`（native，auth login，参数 `order_id` 必填，入口 in_app / push）；从哪来：订单列表、余额流水、Agent 订单卡【查看订单】、推送；去哪：`ProductDetail`（查看商品）、`FindOrder` / `Appeal`（原因码动作）、`Ledger`（查看流水）、`AgentChat`（问问 AI，带订单 context）、企业微信客服（原因码动作，及「入账核对中」说明后的【联系客服】）、比价说明半屏与帮助文章（「查看说明」）
- 需求：01 F-ORD-07、F-ORD-11、F-ORD-12、F-ORD-16；规则只引编号：BR-TEXT-02（映射表、时间线、未知编码；细则「预售单的付款金额」）、BR-TEXT-03（差额行、比价订单标识、比价无返利、比价说明入口）、BR-CALC-16（比价订单识别）、BR-TEXT-04、BR-TEXT-05（原因码字典、未知状态下不显示写动作按钮）、BR-TEXT-10 细则「金额隐藏」「金额缺失」、BR-FUND-17、BR-ID-36（订单申诉）、BR-TEXT-23（APPEAL_RESULT，只管站内信，页面文案见第 3 节）、BR-TEXT-24；验收：AC-ORD-07 / 11 / 12 / 16（同号）、10 AC-S1-27、AC-S1-29-TB、AC-S1-48-TB、AC-S1-104、AC-S2-02～06、AC-S2-09、AC-S2-12-TB；任务：05 APP-08 / HM-06
- 可参考的已合并页面：无（原生仓库不在本次核对范围；组件按 03 §10.2）
- 是否资金或归属页面：是（展示返利与归属，不写）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 已收货，等待联盟结算 | OrderDetailEstimated-v2.dc.html（51b7d8ead898） | display_status=WAITING | getOrder · 200 · example |
| 已结算、部分扣回 | OrderDetailSettled-v2.dc.html（d5e1646896d2）、OrderDetailPartClawed-v2.dc.html（6b0de36a1d3c） | CREDITED、CREDITED_PART_CLAWED | getOrder |
| 已失效（原因直接显示） | OrderDetailNoRebate-v2.dc.html（b3b9ea7e3f33） | INVALID，按 reason | getOrder |
| 已失效·未通过安全校验 | OrderDetailBlacklist-v2.dc.html（c187f91607ae） | INVALID，reason=BLACKLIST，按钮来自 reason_action | getOrder |
| 预售已付定金 | OrderDetailPresale-v2.dc.html（8814fa9aa20e） | DEPOSIT_PAID；时间线首节点 deposit_paid | getOrder |
| 售后处理中 | OrderDetailRightsPending-v2.dc.html（f6089a5fcfe9） | RIGHTS_PENDING | getOrder |
| 入账核对中 | OrderDetailReviewing-v2.dc.html（7afdec019419） | REVIEWING；CREDITING（平台入账开关关闭或 credit_overdue） | getOrder |
| 已扣回 | OrderDetailClawedBack-v2.dc.html（f27d498ed496） | CLAWED_BACK | getOrder |
| 分享单（好友买的其他商品） | OrderDetailShare-v2.dc.html（c8fcfaa75103） | is_other_product=true（无标题、图片、product_key） | getOrder |
| 比价：本单无返利、比价订单（原「风险区间」） | OrderDetailPriceCompareNoRebate-v2.dc.html（d3e09a07335a）、OrderDetailPriceCompareRisk-v2.dc.html（3e4c4c385bc8；画板上的返利区间与「按较低金额计算」2026-11-05 作废，见第 7 节） | is_price_compare=true（NO_REBATE 与其他任一状态） | getOrder |
| 订单申诉：处理中、已通过、维持、次数用完后维持 | OrderDetailAppealPending-v2.dc.html（ccfd7bee0586）、OrderDetailAppealRevoked-v2.dc.html（79b3f2980c0c）、OrderDetailAppealUpheld-v2.dc.html（325fe7da8258）、OrderDetailAppealUpheldFinal.dc.html（dd8f522e2da2） | appeal_pending=true；结果与能否再申诉见第 7 节 | getOrder、listAppeals；结案另有站内信 APPEAL_RESULT |
| 状态更新中（未知编码） | OrderDetailUnknown.dc.html（05d77f4f0a5d） | display_status 不在本端枚举 | getOrder；只留查看与【刷新】 |
| 原因码与差额行一览（证据稿） | OrderDetailReasonStates.dc.html（682cbc32cc22） | 各失效 / 扣回原因、差额行、结算前部分退款；其中 ④「下单时链接已过期」、⑤「订单归其他推广者」两格**不出现在订单详情**：按 08 这两种订单不进用户的订单列表，只用于找回被驳回与 AI 查订单的解释（BR-ATTR-21；负责人 2026-12-04 定 D-19 选 A，不改 08） | getOrder |
| 深色 | OrderDetailDark.dc.html（e9aaec6092d2） | 系统深色（00 D35） | 同 WAITING |
| 不存在或不可见 | 定稿不适用；改进稿 `pages/order-detail` · `gone`（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，本表以下各行同） | 不是本人、超出可见范围、不存在 | 30701；只留返回 |
| 还没结算各态（改进稿） | 改进稿 · `paid`、`waiting`、`deposit`、`rights`、`reviewing`、`unknown` | PAID、WAITING、DEPOSIT_PAID、RIGHTS_PENDING、REVIEWING / CREDITING、未知编码 | getOrder；`reviewing` 说明后带【联系客服】（D-18，第 2 节）；`unknown` 不出金额隐藏的眼睛 |
| 已结算、比价说明（改进稿） | 改进稿 · `settled`、`help-sheet`、`help-article`、`cmp-nohelp`、`part-clawed` | CREDITED（含比价订单）、点「查看说明」、未配帮助文章、CREDITED_PART_CLAWED | getOrder；`help_links.price_compare` |
| 没有返利、比价标识（改进稿） | 改进稿 · `invalid`、`clawed`、`cmp-none`、`no-rebate`、`cmp-tag` | INVALID、CLAWED_BACK、NO_REBATE（比价 / 其他）、未结算的比价订单 | getOrder |
| 申诉（改进稿） | 改进稿 · `blacklist`、`appeal-pending`、`appeal-revoked`、`appeal-upheld`、`appeal-final` | 同定稿申诉各行 | getOrder |
| 原因写法与差额行（改进稿） | 改进稿 · `r-rights`、`r-punish`、`r-zero`、`r-presale`、`r-other`、`claw-punish`、`diff-less`、`diff-more`、`part-refund` | 同证据稿 OrderDetailReasonStates，只看顶部卡片；`r-presale` 实付金额按 BR-TEXT-02 细则「预售单的付款金额」（尾款未付失效的一种，负责人 2026-12-04 定 X-9） | getOrder |
| 分享单（改进稿） | 改进稿 · `share`、`share-other`、`share-settled` | scope=share；is_other_product=true | getOrder |
| 金额隐藏、复制（改进稿） | 改进稿 · `hidden`、`hidden-part`、`hidden-clawed`、`copied` | 本机偏好开启（与订单列表、钱包、「我的」共用）；点【复制】 | 本地 |
| 金额缺失（改进稿） | 改进稿 · `amt-miss`、`amt-allmiss` | 某个金额字段为 null 或缺失（0 不算）；金额区的金额全部缺失 | getOrder；BR-TEXT-10 细则「金额缺失」 |
| 加载中、加载失败、没有网络（改进稿） | 改进稿 · `loading`、`failed`、`offline` | 首次进页 | getOrder；本地 |

画板上的订单号、商品、金额与日期均为样例；证据稿金额不进 sample-data 主时间线。

## 2. 组件

| 区域 | 组件 | 数据（接口字段） | 交互 |
| --- | --- | --- | --- |
| 状态区 | 标题 + 说明 + `AmountGrid`（返利或推广收益 / 实付或已付定金）+「比价订单」标识（2026-11-05）。改进稿：顶部卡片分成三块——状态 → 金额 → 说明（总则 §3「一块讲一件事」）；返利在左、实付在右，返利的数字大一号；「比价订单」标识与订单列表同样子（描边、中性色） | display_status、est_rebate_fen、actual_fen、clawback_fen、pay_amount_fen、expected_credit_period、is_price_compare | 未知编码不显示金额，也不出金额隐藏的眼睛；is_price_compare=true 时显示标识并附「查看说明」（同页已有原因为 PRICE_COMPARE 的差额行或比价无返利 hint 时，入口跟在那一行行尾，标识旁不再出；全页只出一个，BR-TEXT-03）；改进稿：「查看说明」先出摘要半屏，再由【查看完整说明】进帮助文章，返回回到这笔订单（BR-TEXT-03 细则「比价说明入口」，摘要键 2026-11-26 起；定稿画板是直接跳文章）；`help_links.price_compare` 未配置时「查看说明」不出，标识和差额行照常 |
| 「入账核对中」的联系客服（改进稿） | REVIEWING、CREDITING 的说明「如有疑问请联系客服」后面接文字入口【联系客服】 | display_status | 点了打开企业微信客服，与失效原因 action=CONTACT_CS 的【联系客服】同一去处；入口写法只按 BR-TEXT-02 映射表与 BR-TEXT-03（负责人 2026-12-04 定 D-18 选 A） |
| 原因区「为什么没返利？」 | 原因标题与说明 + 按钮 | reason、reason_action | 按钮只来自 reason_action（重新授权、去申诉、联系客服；【去找回】2026-12-18 起不出，见文首）；【去申诉】和它的说明句，在 `appeal_pending`=true，或这笔订单最近一次申诉 `can_resubmit`=false 时不出（BR-TEXT-05）；未知状态一律不显示写动作；改进稿：原因区的按钮跟着说明走，底部不放（已结算的【去提现】除外，见「底部」行）；申诉进度用一块灰底框起来，和失效原因分开 |
| 差额行 | 单行 | 见第 7 节 | 比价单附「查看说明」（`help_links.price_compare`） |
| 商品区 | `PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2）+ 商品图、标题、件数、订单号；改进稿：「查看商品」做成卡底一整行（原来挤在平台名右边） | title、image_url、quantity、order_no / masked_order_no、product_key | 【查看商品】只在 product_key 非空：好友买的其他商品没有，**自购单拿不到商品标识（product_key 为空）时也不显示**（入口见 BR-TEXT-02 细则「详情页的「查看商品」」；这一句是 2026-12-04 收口时定的规格补充，改进稿 X-15 ①，原型有这个分支、不补样张，转开发验收，第 6 节）；自购单号可复制；【复制】【联系客服】【查看说明】【查看申诉进度】等文字按钮字号不变、命中区扩到 44×44，相邻命中区不重叠 |
| 时间线 | 时间线 | timeline[]（未发生节点 at 为空） | 结算后不显示预计月份；改进稿：五种点——走过的、现在停在的（橙）、已结算（绿）、失效或扣回（红）、没发生的（空心、置灰，BR-TEXT-02）；「联盟结算」节点照定稿不写时间（接口不下发） |
| 时间线的入账与扣回金额（改进稿） | 只在 CLAWED_BACK、CREDITED_PART_CLAWED 两种订单：「已结算」节点下写入账金额，「扣回 / 部分扣回」节点下写扣回金额（负责人 2026-12-04 定 D-16 选 B） | 入账金额、扣回金额：getOrder 待补的两个字段（第 4 节、第 7 节） | 写法、取值来源与缺失处理只按 BR-TEXT-02 细则「时间线」；打开金额隐藏时一起显示 `****`；其他状态的时间线不写金额 |
| 底部 | 【问问 AI】 | order_id | 打开 `AgentChat` 并带订单 context；改进稿：CREDITED、CREDITED_PART_CLAWED（含分享单已结算）的状态固有按钮【去提现】固定在底部安全区上方（BR-TEXT-02 映射表），【问问 AI】在页面最下面一整行 |
| 金额隐藏（改进稿） | 眼睛在页头；与订单列表、钱包、「我的」同一个本机开关 | — | 实返、预估返、推广收益、差额行里的金额、状态里的「部分扣回 {z}」、扣回金额与时间线上的两行金额都隐藏，实付金额不隐藏（BR-TEXT-10 细则「金额隐藏」）；本单无返利、已付定金等页面没有可隐藏的金额也照常显示眼睛，点了改变别处的显示；只有「状态更新中」不出眼睛 |
| 金额缺失（改进稿） | 金额位显示「—」；金额区的金额全部缺失时，金额区换成出错块（`state.load_failed.*` 加【重试】），只重取这一块，状态、说明、商品与时间线照常 | est_rebate_fen、pay_amount_fen 等 | 只按 BR-TEXT-10 细则「金额缺失」；本页没有以金额为依据的操作，没有要置灰的按钮；在这里重试成功后，订单列表里这一笔跟着变成取到的金额 |
| 加载与出错（改进稿） | 骨架按三张卡的形状；加载失败、没有网络为整页出错态加【重试】；30701 用空态、只留返回 | — | 只重试这一页；点【重试】后经骨架回到详情 |
| 已有数据后刷新失败（2026-12-06） | 页面顶部提示条 +【重试】，下面仍是已显示的订单数据 | 本地缓存时间 | 已经显示出订单之后再取数失败（点【刷新】、从申诉页返回时重取；断网、超时或带错误码）：保留已显示的数据并附 `net.stale_data` 提示条与【重试】，不整页换成出错态，写法同订单列表、钱包的「断网显示上次数据」（BR-TEXT-14 表 C「通用状态键」：有缓存的页面请求失败时显示旧数据）；重取结果是 30701 时例外，按 30701 的空态显示。画板没有单画这一态（改进稿 X-10，按 规划/11 §7.1 交 Jev 判断后回写，`docs/changes/20261206-App界面二次改进稿回写.md` §8） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 状态标题与说明 | `order_status.<display_status>.label` / `.hint`；未知 `order_status.UNKNOWN` |
| 原因与按钮 | `order_reason.<CODE>.title` / `.desc` / `.action`、`order_reason_sub.<SUB>.desc` |
| 时间线 | `order_timeline.deposit_paid` / `.final_paid`；其余节点键未建（BR-TEXT-12 细则） |
| 比价、查看商品、复制、定金、其他商品 | `order.tag.price_compare`（「比价订单」标识，2026-11-05）、`order.price_compare.hint`、`no_rebate.price_compare.help`、`order_detail.view_product`、`order_detail.copy.done`、`order_list.deposit_amount`、`order_list.other_product` |
| 比价说明摘要半屏（改进稿） | `order_detail.price_compare.summary_title` / `.summary_body` / `.view_article`（BR-TEXT-14 表 C，2026-11-26） |
| 时间线的入账与扣回金额（改进稿） | `order_status.timeline.credited`、`order_status.timeline.clawed_back`（2026-12-06 新增，D-16） |
| 「入账核对中」的【联系客服】（改进稿） | 说明句 `order_status.CREDITING.hint` / `order_status.REVIEWING.hint`（原有）；入口字同 BR-TEXT-05 action=CONTACT_CS（D-18，位置新加、不另设键） |
| 申诉结果说明 | 沿用订单详情定稿 OrderDetailAppealRevoked-v2、OrderDetailAppealUpheld-v2、OrderDetailAppealUpheldFinal 的页面文案；不是 BR-TEXT-23 APPEAL_RESULT 站内信原文（两者措辞不同，2026-12-06 按改进稿 X-3 改准出处）；页面文案与【再次申诉】【查看流水】【刷新】08 里都没有键（第 7 节） |
| 金额缺失、加载与出错（改进稿） | 「—」不进字典，读屏 `state.value_missing.a11y`；`state.loading`（骨架读屏）、`state.load_failed.title` / `.desc` + `state.retry`、`net.unavailable` / `net.unavailable.desc` + `state.retry`；30701 用 `error.30701`；已有数据后刷新失败用 `net.stale_data` + `state.retry`（2026-12-06） |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getOrder | 进页、【刷新】、从申诉页返回；改进稿：加载失败或断网后点【重试】、金额区出错后点【重试】 | 30701 |
| listAppeals | reason=BLACKLIST 时，进页、【刷新】、从申诉页返回 | 无业务码 |

待上游（契约线）：已扣回、部分扣回订单时间线上的入账金额与扣回金额，getOrder 要单独给出这两项（负责人 2026-12-04 定 D-16）；现在契约里还没有，字段名由契约线定。现有的 `actual_fen`、`clawback_fen` 能不能直接对应这两项，由契约线核对，本规格不认定（见 规划/04 §6.4 `GET /v1/orders/{order_id}` 行的标注）。

## 5. 权限点与开关

`credit.enabled.<platform>` 关闭时已收货单按 CREDITING 显示、不写「确认收货后随联盟月度结算入账」（BR-TEXT-04）；`help_links.price_compare` 未配置时不显示「查看说明」。

改进稿各状态的能力前提（都未验证，实测通过前稿上只是示意，不作对用户的承诺）：

- 已付款订单的「确认收货后随联盟月度结算入账」只在 `credit.enabled.<platform>` 打开时写，不要求有预计结算月份；已收货订单的「预计 {月} 结算」还要服务端返回 expected_credit_period，没返回就不写月份（BR-TEXT-04）。
- 「查看说明」要后台配了 `help_links.price_compare` 才出；配了文章不等于平台能识别比价订单。
- 「比价订单」标识：只按联盟订单接口返回的字段识别，识别字段没核实的平台不显示（BR-TEXT-03、BR-CALC-16）；淘宝 CAP-TB-04 进行中、拼多多 CAP-PDD-04 未开始。
- 「好友买了别的商品」：跨商品归因待实测（BR-TEXT-02 细则「订单的检索范围与分享单的投影」；规划/09 目前没有单列编号），不存在就不会出现这种订单。
- 预售「已付定金」的金额与「付定金」节点的时间取决于平台是否返回（CAP-TB-07、CAP-JD-07、CAP-PDD-07 的预售序列待实测）；不返回时不显示金额、节点不带时间（BR-TEXT-02 细则「预售单的付款金额」与「时间线」）。

## 6. 稿上没画、实现要做的

首次遇到未知编码按 03 §4.7 上报一次；读屏顺序（状态 → 金额 → 原因 → 按钮）；金额隐藏同订单列表（实付与定金不隐藏）；大字号（AdaptLargeTextOrderDetail 仍为文字来源标签的旧写法，以本批为准）。

改进稿转开发验收的项（不改画板，`docs/changes/20261206-App界面二次改进稿回写.md`；跨页通用的写法在界面规则，这里只列本页要验的）：

- 「查看商品」（V-9，X-15 ①）：构造一笔没有商品标识（product_key 为空）的自购单，验不显示「查看商品」。
- 骨架与热区（V-7，X-15 ②）：首次加载的骨架接续到详情的过程；【复制】与「查看商品」两块命中区的边界，真机点按验收。
- 轻提示（V-2）：`copied` 的「已复制订单号」出现期间不得遮住页面第一行的平台名、金额、状态字。
- 读屏（V-3）：金额「—」读 `state.value_missing.a11y`，`****` 要读出金额已隐藏、不读星号（这句读屏文字 08 没有键）；时间线的已完成 / 当前 / 未发生不能只靠颜色和圆点区分；比价说明半屏关联标题、焦点移入，关闭后焦点回到「查看说明」。
- 三端控件按画板「三端控件对照」：比价说明摘要 iOS `.sheet`（中等高度）、安卓 `ModalBottomSheet`、鸿蒙半屏；【去提现】为底部系统按钮；复制后的提示 iOS 用统一轻量横幅、安卓 13 起系统自带提示时不重复提示。

## 7. 待定与不一致

- 画板与规则不一致（负责人 2026-11-05 决定，`docs/changes/20261105-返利按接口实际金额展示.md`）：订单页不再出「比价风险」区间与 hint「如被判定为比价订单，返利按较低金额计算」，PriceCompareRisk 画板上的这两处作废；is_price_compare=true 的订单显示「比价订单」标识（`order.tag.price_compare`；订单详情加标识按编排口径，标识与原 hint、差额行并列、「查看说明」只出一个是代理补全的默认），金额与状态 hint 照常按接口返回的实际佣金（BR-TEXT-03、BR-CALC-16）；标识样式没有画板，待设计补稿，改稿前按本条实现。
- 待上游（契约线）：getOrder 没有画板所需的几项字段——差额行与首次预估之差用哪两个字段算未写明（原列的「比价风险的返利区间（PriceCompareRisk）」2026-11-05 随区间作废，不再需要）（现有 est_rebate_fen、actual_fen、clawback_fen、reason）、原列的 PUNISH 子原因与申诉结果几项已有：子原因取 `reason_sub`（CT-24zx、B1-09y，2026-11-08），申诉结果、时间与能否再申诉取 listAppeals 的 `status`、`closed_at`、`can_resubmit`（CT-26e，2026-10-23）。
- 已解决（30418、`error.30418`，CT-26e）：申诉次数用完后再提交的返回码与提示文案（BR-ID-36 细则「维持后再申诉」）。
- 待上游（设计文档）：适配证据稿旧写法随证据稿更新时改。
- 改进稿（2026-12-06 回写）：顶部卡片三块、时间线五种点、「比价订单」标识样式与「查看说明」的摘要半屏、「查看商品」整行、加载与出错各态以改进稿 `pages/order-detail` 为准；本节第 1 条「标识样式没有画板，待设计补稿」由改进稿 `settled`、`cmp-tag`、`cmp-none` 补上。定稿画板未同步，实现按改进稿。
- 待上游（契约线）：时间线入账金额、扣回金额两项（D-16，第 4 节）；字段到位前按 BR-TEXT-02 细则「时间线」的缺失处理。
- 已定（2026-12-06，改进稿 X-10）：已有数据后刷新失败照 08 通用规则保留旧数据并附 `net.stale_data` 提示条与【重试】（第 2 节），30701 例外；按 规划/11 §7.1 交 Jev 判断后回写（照通用规则 0.92、整页出错态 0.06、另写新提示 0.05，`docs/changes/20261206-App界面二次改进稿回写.md` §8），负责人可随时推翻。这一态改进稿没有画，样子照订单列表 `stale`。
- 申诉结果的页面文案（X-3）：页面沿用订单详情定稿的句子，与 BR-TEXT-23 APPEAL_RESULT 站内信原文不同；页面句子在 08 里没有键，本规格不自造键名，交编排定是否在 BR-TEXT-14 补键。
- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`；负责人「列表卡也统一用这种平台标签」，订单卡在列）：订单卡（订单详情为商品区）标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态，`platform.tag.*`，01 F-ORD-07），不再用 14px 官方图标；画板待同步。
