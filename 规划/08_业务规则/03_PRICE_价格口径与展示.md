# 08 业务规则 · 3. 价格口径与展示（BR-PRICE）

返回 [README](README.md)（使用规则、术语表、规则索引）

## 3. 价格口径与展示（BR-PRICE）

本节规定：券前价/券后价/预估返利/预估返后价的计算与展示、取价时间与缓存、点击复核与价格变动、禁用词。共 22 条（已确认 12、默认假设 8、待决策 0、待验证 2）。

原先写在这里的 21 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改，效力不变，其中有的仍在说明正文怎么读。新的说明不再写在开头，也不再加进附录（00 §8）。

### 3.1 规则一览

| 编号 | 规则 | 状态 | 影响面 |
| --- | --- | --- | --- |
| BR-PRICE-01 | **价格三字段定义与计算**<br>商品价格只用三个整数分（int64，_fen）字段表达，全部指「默认 SKU、购买 1 件、联盟接口返回」的价格：price_fen = 券前价（平台当前售价，未扣任何券；淘宝为折扣价扣除接口优惠明细中全员可享的平台立减后的价格，2026-10-06）；coupon_fen = 本 App 转链后可用的券面额（选券规则见细则；淘宝为接口优惠明细中券项的合计，2026-10-06），没有可用券时等于 0；final_price_fen = 券后价 = price_fen − coupon_fen，这个恒等式在任何情况下都必须成立。计算只能在服务端 UnionAdapter + packages/domain 完成，禁止浮点，客户端不得重算。元字符串转分只能用 packages/domain.parseYuanToFen()：按字符串做十进制解析，最多两位小数；超过两位小数、非数字、空串、负数一律视为字段缺失，不得四舍五入。final_price_fen 一律自算；平台返回的券后价类字段（如京东 lowestCouponPrice）只存原始报文，与自算值相差 ≥1 分时记日志 PRICE_CALC_DIFF。淘宝例外（2026-10-06）：预估到手价 final_promotion_price 按 BR-PRICE-02 作为计算基准、加回会员专享项后得出 final_price_fen，不进下述白名单。某个平台字段只有经 BR-PRICE-02 实测确认口径与本条一致、列入 specs/union/&lt;platform>.md 的「平台券后价白名单」（初始为空）并在规划/09 登记后，才可以以它为准，此时 coupon_fen 记为 price_fen − 该字段值，保持恒等式。price_fen 缺失、coupon_fen ≥ price_fen 或 final_price_fen ≤ 0 时按数据异常处理：记告警 PRICE_ANOMALY，不得把缺失价格当 0 元；检索类场景（搜索、feeds、Agent 检索）该商品不出卡；inputs/parse、rebate_quote 出一张 availability=price_unavailable 的卡，不显示任何金额，文案「暂时查不到该商品价格」，按钮「稍后再试」，不下发 link_id；open 复核时新价格异常，按 BR-PRICE-13 的复核失败分支处理。 | 默认假设 | product_card.price_fen / coupon_fen / final_price_fen；product_card.availability（新增 price_unavailable）；packages/domain.parseYuanToFen()；GET /v1/products/search；GET /v1/products/{product_key}；POST /v1/inputs/parse；Agent product_list / rebate_quote 卡片；price_snapshot 表；UnionAdapter.&lt;platform>；specs/union/&lt;platform>.md 平台券后价白名单；验收：券门槛、多券选择、过期券、金额解析、价格缺失用例 |
| BR-PRICE-02 | **各平台取价字段映射**<br>UnionAdapter 必须按平台把联盟返回映射到 BR-PRICE-01 的三个字段。映射表以 S0 实测的接口样例为准（映射写入 specs/union/&lt;platform>.md；样例录制按拍板第二批 TECH-02 存私有存储）。对照通过的条件：用一个无会员身份（非 88VIP、非 PLUS）的测试账号，抽取 ≥20 个商品（有券、无券各 ≥5 个；淘宝另须覆盖细则「淘宝对照样本」所列几类），下单页单件、默认 SKU、不含运费、不勾选平台红包和淘金币等可选优惠时的券后价，与 final_price_fen 全部一致（误差 0 分）；任何一个不一致即判不通过，修正映射后整批重测；证据截图与接口报文存私有存储（仓库公开，拍板第二批 TECH-02），specs/union/&lt;platform>.md 只记字段映射与对照结论，由负责人签字。对照通过前，该平台的 convert.enabled.&lt;platform> 不得开启。淘宝映射（负责人 2026-10-06 确认，docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）：以预估到手价 final_promotion_price 为基准，按优惠明细 final_promotion_path_list 把会员专享项加回；明细每项按可配置的名称清单归为券、平台立减、会员专享或未识别（未识别项怎么计价由开关决定，代理默认不出价、待负责人确认）；final_price_fen = 预估到手价 + 加回项，coupon_fen = 券合计，price_fen = final_price_fen + coupon_fen（即折扣价 zk_final_price 扣除平台立减）；不取一口价 reserve_price；明细与到手价对不上时按价格异常处理；分类清单、有效期、核对、回退开关见细则。京东 price_fen 取 priceInfo.price，lowestPrice、lowestCouponPrice 只存原始报文；券从 couponInfo.couponList 按 BR-PRICE-01 的选券规则选取。拼多多 price_fen 取拼单价 min_group_price，不取单买价 min_normal_price，卡片标签按 BR-PRICE-04 显示「拼单」字样。 | 待验证 | UnionAdapter.taobao / jd / pdd；specs/union/&lt;platform>.md；规划/09 平台能力验证表；配置 convert.enabled.&lt;platform>；前端组件 PriceTag（拼单文案）；验收：价格与下单页对照用例 |
| BR-PRICE-03 | **运费与平台外优惠不计入**<br>price_fen、final_price_fen、预估返后价都不得包含运费，也不得包含会员专享优惠（88VIP 价、京东 PLUS 价、店铺会员价，含淘宝优惠明细里的会员项）和联盟接口没有计入的下单页优惠（淘金币抵扣、跨店满减、平台红包、第三方淘礼金等）。淘宝优惠明细里全员可享的券与平台立减（百亿补贴、秒杀直降等）按 BR-PRICE-02 计入（负责人 2026-10-06 确认）；京东、拼多多是否同样计入待实测后另定。凡是展示券后价的地方，disclaimer_keys 都必须包含 price_basis，文案为「券后价按单件计算，不含运费及会员价等优惠，以下单页为准」（配置下发，见 BR-PRICE-17）。呈现形式：分享海报、分享中间页常驻显示全文；商品详情页不展示（负责人 2026-11-05 指着详情页三句口径小字说「这段介绍请移除掉，不适合展示在这里」，docs/changes/20261105-商品详情v3定稿.md；说明放进帮助中心文章「价格与返利说明」，编排补全的默认，见细则「商品详情页不展示口径说明」）；搜索列表、首页物料流、热销榜、收藏夹和 Agent 卡片流每屏在列表底部显示一次全文，单张卡只放 i 图标，点击展开全文（负责人只说了详情页；列表页照旧，Jev 2026-11-05 判照旧，见 §3.3 第 17 项；热销榜、收藏夹与搜索同一列表卡，2026-11-05 补列）。联盟返回包邮标识时可以显示「包邮」标签，但不得据此把运费加减进任何价格字段。 | 默认假设 | product_card.disclaimer_keys；商品详情页（2026-11-05 起不展示口径说明）、搜索卡、Agent 卡、分享海报、分享中间页口径说明；帮助中心文章「价格与返利说明」（2026-11-05）；前端组件 DisclaimerFooter / i 图标；订阅提醒（Watch）价格口径；客服话术：「为什么下单价和 App 显示的不一样」；配置：文案键 price_basis |
| BR-PRICE-04 | **券前价与售价标签**<br>price_fen 在所有用户可见处一律标为「券前价」或「券前 ¥x」，不得使用「原价」「划线价」「日常价」等字样，也不得用删除线样式，因为本 App 无法证明该价格就是平台促销前的成交价（按此默认上线，法务意见出来后改文案字典，拍板第二批 TRADE-18）。coupon_fen > 0 时，主价标「券后 ¥x」（final_price_fen），副行「券前 ¥x · 券 ¥y」（不划线）。coupon_fen = 0 时只显示一个价格，标为「售价 ¥x」，不带「券后」字样，并显示无券状态。拼多多卡片（price_fen 取拼单价，BR-PRICE-02）：有券时主价「拼单券后 ¥x」、副行「拼单券前 ¥x · 券 ¥y」；无券时「拼单价 ¥x」；benefit_tags 不再重复加「拼单价」标签。商品详情页按细则「商品详情的券标签」（负责人 2026-11-05，docs/changes/20261105-商品详情v3定稿.md）：价格大字只放主价，不显示「券前 ¥x · 券 ¥y」副行、无券状态与「有券」标签；有券时主价下方显示券标签「¥y 券 · {失效时刻} 前有效」，无券整块不显示；规格无法确定时的「规格以下单页为准」（BR-PROD-04）与京东 PLUS 提示（BR-CALC-17）放在券标签那一行；搜索卡、AI 卡、分享页等其他位置照旧，列表卡改版时按组件规范统一。 | 已确认 | 前端组件 PriceTag；商品详情页（券标签，文案键 coupon.tag、coupon.valid_until，BR-TEXT-14 表 C；product_card.coupon_end_at，04 §8.3）、搜索卡、Agent 卡、分享海报；分享文案模板变量；禁用词清单（BR-PRICE-18）；术语表（BR-PRICE-05）；验收：PriceTag 快照测试（有券、无券、拼多多有券无券；商品详情只有主价、券标签与按条件显示的规格限定语、京东 PLUS 提示） |
| BR-PRICE-05 | **价格术语统一**<br>界面、接口文档、客服话术必须使用以下固定术语：券前价 = price_fen（coupon_fen>0 时展示）；售价 = coupon_fen=0 时 final_price_fen 的展示名；券 / 券面额 = coupon_fen；券后价 = coupon_fen>0 时的 final_price_fen；预估返利 = rebate_min_fen–rebate_max_fen（2026-11-05 起两者相等、只显示单一金额，BR-PRICE-07；负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md），界面短标签只允许「预估返」且后面直接接金额；预估推广收益 = App 内分享页给分享者看的推广收益估算（BR-PRICE-06；原叫「分享预估赚」，2026-10-05 按负责人确认的用词改，docs/changes/20261005-分享赚与范围调整.md §1）；预估返后价 = est_net_price_fen（BR-PRICE-09），界面短标签「预估返后」（2026-11-05 起界面不展示预估返后价，这个叫法只留在接口文档（est_net_price_fen）；客服不主动使用，用户问到时按帮助中心「价格与返利说明」答复；负责人 2026-11-05，docs/changes/20261105-商品详情v3定稿.md）；素材参考价 = material.claimed_price_fen（BR-PRICE-10）。拼多多在券前价、券后价、售价前加「拼单」（BR-PRICE-04）。其他简称一律不允许。界面上不得把「到手价」或「接口到手价」用作价格标签，因为 final_price_fen 不含运费、会员价和下单页优惠，不等于用户实际付的钱；淘宝 final_price_fen 计入平台立减后（2026-10-06）仍叫「券后价」，理由见细则。「返利后到手价透明」只作卖点表述；落到界面上原为预估返后价，2026-11-05 起改为分开显示券后价与「预估返」金额（BR-PRICE-09）。 | 默认假设 | 规划/01、03、04 文案；配置中心文案键（F-CFG-06）；客服话术；Agent 系统提示词里的术语表；验收：界面文案检查 |
| BR-PRICE-06 | **预估返利计算口径**<br>本条只管展示对象与 buy_type，计算不在本条维护：报价口径（含 N_quote、扣除平台预留比例 reserve_bp 得出 B_quote、splitCommission(B_quote) 本人份额、取较低值、向下取整、规则版本与查看者等级）一律以 BR-CALC-20 为准（报价技术服务费率口径已于 2026-11-22 调整，见 BR-CALC-20，D10-2592 ②、D10-2595）。rebate_min_fen / rebate_max_fen 由 packages/domain.quoteRebate() 按 BR-CALC-20 输出，不得另写估算逻辑。展示对象与 buy_type：搜索卡、详情、inputs/parse、Agent 卡用 buy_type=self，显示「预估返 ¥x」（查看者等级，游客按 BR-CALC-20 的注册默认等级）；buy_type=share 的金额只在 App 内分享页 `ProductShare` 给分享者本人看（查看者即分享者），文案「预估推广收益 ¥x」（2026-10-05 由「分享预估赚 ¥x」改，用词按 BR-TEXT-01，docs/changes/20261005-分享赚与范围调整.md §1），对应分享收益（SHARE_CREDIT，入单一余额，BR-FUND-13、拍板第二批 §8 ADD-06；规划/01 J8、F-ORD-04）；分享中间页、海报、分享文案一律不显示任何返利金额，也不显示预估返后价。只展示查看者本人份额。零值展示见 BR-PRICE-08，比价预判与「下单前只报单一金额、不出比价区间」见 BR-PRICE-07（负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md），金额格式与口径说明文案见 BR-PRICE-17。下单后订单详情只展示基于快照的预估，不与报价比较，页面不得承诺报价金额。 | 已确认 | packages/domain.quoteRebate() / splitCommission()；product_card.rebate_min_fen / rebate_max_fen；App 内分享面板（分享预估赚）；分享中间页、海报、分享文案（不显示返利）；specs/commission-examples.csv 参数化测试；配置：tech_fee_bp[platform]（取值见 BR-CALC-20）、commission_rules.r_own_bp[platform][level][order_type]（BR-CALC-06；别名 r_self_bp，C-29）、commission_rule_reserves.reserve_bp[platform]（BR-CALC-02）；验收：同输入时展示报价 = 入账预估 |
| BR-PRICE-07 | **比价预判与下单前返利展示**<br>（负责人 2026-11-05 改定，docs/changes/20261105-返利按接口实际金额展示.md）下单前的返利（所有下单前的出卡与报价：搜索卡、首页物料流、热销榜、收藏夹、商品详情、inputs/parse、Agent 卡、分享面板、提醒落地页报价，以及 open 响应的 new_rebate_\*）一律按联盟接口返回的佣金字段，用 quoteRebate 算出单一金额（算法只在 BR-CALC-20）：有返利金额时 rebate_basis=normal、rebate_min_fen = rebate_max_fen，显示「预估返 ¥x」（分享面板给分享者看的叫法按 BR-PRICE-06），disclaimer_keys 用 rebate_estimate（BR-PRICE-17）；只有 rebate_max_fen=0 时才判为 no_rebate。no_rebate（含淘礼金不叠加）、拼多多直链的 amount_unknown（BR-PRICE-08）和游客卡的 login_required（BR-AI-11）照原规则处理，本条不按它们算金额，也不新增、不覆盖这些取值。不按来源判定比价风险，不用折算比例估下限，不显示「预估返 ¥a–¥b」区间，也不另显示「保守值」。取得淘宝比价预判定权限、接口在点击复核时直接返回比价后的佣金的，open 的 new_rebate_\* 按接口返回的那个佣金算出单一金额，同样不估区间（取数身份见 BR-PRICE-13 细则「比价预判的取数身份」）；没有权限时不取预判。拼多多下单前不做比价预判，比价只在订单侧按 BR-CALC-16 标注（负责人 2026-12-09 定 D-33：拼多多比价整支去掉，连同负责人 2026-11-26 确认的「一键比价收藏 + 纯本地冷却提醒」；开关 rebate.pdd.compare_precheck.enabled 作废、键名不复用；原写法见细则「取代」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）。以后 CAP-PDD-04 实测通过、要重新启用比价预判时，先按 00 §8 改本条；命中比价时也按 BR-PRICE-13 返利为 0 的写法照常外跳。下单后以订单为准：订单是否比价按联盟订单接口字段识别，识别到的订单在订单列表与订单详情显示「比价订单」标识，金额按接口返回的实际佣金（BR-CALC-16、BR-TEXT-03）。2026-11-05 前的来源判定（粘贴、搜索、Agent、无来源详情判为 price_compare_risk）、按 rebate.taobao.compare_rate_ratio_bp 折算下限的区间展示与 C-22 的处理作废（原文见细则「取代」）；rebate_basis 的 price_compare_risk 取值保留兼容、下单前不再下发。 | 已确认 | product_card.rebate_basis / rebate_min_fen / rebate_max_fen；POST /v1/links/{link_id}/open 的 new_rebate_\*；orders.is_price_compare（BR-CALC-16）；前端组件 RebateTag；配置 rebate.pdd.compare_precheck.enabled（2026-12-09 作废、键名不复用）、rebate.taobao.compare_rate_ratio_bp（2026-11-05 作废）；disclaimer_keys: rebate_estimate（BR-PRICE-17）；links.entry_source 照常登记、不再用于判比价；验收：下单前卡片与详情只显示单一金额（10 AC-S1-01-TB、AC-S1-02-TB、AC-S1-30-TB）；比价订单标识与三处一致（F-ORD-11，AC-S1-29-TB）；拼多多比价预判 AC-S1-72-PDD（2026-12-09 作废，编号保留不复用） |
| BR-PRICE-08 | **无返利与淘礼金返利展示**<br>rebate_max_fen = 0 时，rebate_basis 必须为 no_rebate。搜索、首页物料流、热销榜、Agent 检索结果必须过滤掉 no_rebate 商品（不采用「标无返利放最后」这个选项；热销榜 2026-11-05 补入，过滤依负责人 2026-11-05「无返利的商品不会出现在 APP 上」）；淘礼金商品池里的商品不受这条过滤限制。过滤后不足 page_size 时，最多向上游补拉 1 页补足，仍不足就按实际数量返回；has_more 以上游返回为准；分页游标记录上游页码，不记录过滤后的偏移量。热销榜的名次沿用该商品在频道返回顺序中的原位次（按上游页码与页内序号推出），被过滤的商品不出卡、名次空缺（允许断号），其余商品不重新编号、相对顺序与频道返回一致、不重排；缓存只存频道原始结果，过滤在按当前用户组装卡片时做（同 BR-PRICE-11）（名次沿用原位次是代理补全的默认，2026-11-05：列表顶部说明「名次与销量来自平台，按平台返回的顺序排列」与负责人 2026-10-05「名次按频道返回的顺序、本系统不自己计算」须保持如实，docs/changes/20261004-设计方向第三轮.md §7 A；同日曾写「过滤后从 1 连续编号、游标另记已下发的最后名次」，作废）。无返利商品不出现在 App（负责人 2026-11-05：「无返利的商品不会出现在 APP 上，因为 API 都不会返回相关字段」，docs/changes/20261105-商品详情v3定稿.md）：用户主动粘贴或分享的链接和口令（inputs/parse、rebate_quote，含 Agent 对粘贴链接的查返利，以及素材淘礼金按 unknown 处理的商品，BR-TEXT-15 判定 4）、深链与链接直达详情等入口取到 no_rebate，或联盟答这件商品不可推广（BR-PROD-05 细则「结果分类」④，含「已下架或非淘客」分不开的报错；负责人 2026-12-09：从淘宝、京东复制没有返利的链接，转链失败要提示没有返利）时，只提示「这件商品暂无返利」（BR-TEXT-14 表 C `no_rebate.notice`），不出商品卡、商品详情与购买按钮，不显示价格，提示旁给【搜相似商品】（细则「搜相似商品」，负责人 2026-10-21；放在提示旁与各入口的处理是代理补全的默认，见细则「无返利不出卡」）；这些外部链接来的卡与从外部链接进入的详情点购买时，京东、拼多多转链时联盟答不在推广返回 30148，不外跳，同样只出「这件商品暂无返利」与【搜相似商品】，不给【仍去购买（无返利）】（细则「搜相似商品」第 5 种，2026-12-09；自家商品流点购买时收到 30148 也只说这一句、不外跳，排法同第 3 种，D-36 选 A，负责人 2026-12-17 定）；收藏夹里取到 no_rebate 的商品，以及联盟查不到的收藏（不存在、已下架或不可推广，规划/01 F-PROD-12 ④）同样不出卡（不显示标题、图、价格与购买按钮），不自动删除，只在列表顶部出一条不说原因的汇总提示「有 N 件收藏的商品暂时看不到」（BR-TEXT-14 表 C `favorites.unavailable.notice`，2026-12-09 新增）与【清除】，清除前先确认；不给【搜相似商品】；以后恢复有返利、查得到时照常出卡（负责人 2026-12-09 定 D-32 选 A，取代「有 N 件收藏的商品暂无返利」与查不到时置灰标「已失效」，见细则「无返利不出卡」）；原「照常出卡：显示「暂无返利」，按钮为「去购买（无返利）」」作废。点购买复核时返利为 0，按 BR-PRICE-13 照常外跳，不换卡（负责人 2026-12-09 定 D-30；原「点击时才变成无返利的卡……照旧显示无返利态与「去购买（无返利）」」作废，见细则「取代」）。「去购买（无返利）」（含 50303 与授权失败时的【仍去购买（无返利）】）的目标：转链成功但佣金为 0 时用转链结果；转链失败时，跳到由 product_key 生成、不带任何推广参数的平台商品页（以 no_rebate 身份发起的 open 遇到联盟答不在推广同此，不回 30148，2026-12-09）；不得原样外跳用户粘贴的链接或口令（可能带其他推广者的推广位），不得把原链接当作返利链接返回；该按钮不显示任何预估返利，也不写 links 报价快照。拼多多直链（拍板第二批 TRADE-08）：用户粘贴合法拼多多商品链接或进宝长短链，联盟拿不到商品信息（无 goods_sign 或价格），且直链转链开关 pdd.direct_convert.enabled 打开（默认关，CAP-PDD-01 zs.unit.url.gen 获批后打开；打开前还要先在 CAP-PDD-01 用非多多进宝商品录样，确认 zs.unit.url.gen 对这类商品会报错或能标出无佣金——它的出参没有佣金字段——否则会把没有佣金的商品说成「可返利」，代理默认，请负责人过目，2026-12-09，不改 TRADE-08 的结论）时，出卡 rebate_basis=amount_unknown：rebate_min_fen、rebate_max_fen 为空，不显示任何价格与返利金额，显示「可返利，金额以订单为准」（BR-TEXT-14 rebate_amount_unknown），按钮「购买可返利」（2026-11-05 起，原「去购买」，BR-PRICE-21）；登记 link（product_key 为空、报价快照价格字段为空），点击经 POST /v1/links/{link_id}/open 由服务端带用户参数直链转链（BR-ATTR-05），open 不做价格复核；直链转链时联盟答这件商品不在推广（BR-PROD-05 ④，例如 zs.unit.url.gen 对非多多进宝商品报错）的，和其他外部链接来的卡一样回 30148，按细则「搜相似商品」第 5 种只提示「这件商品暂无返利」与【搜相似商品】、不外跳（代理默认，请负责人过目；开关默认关，打开前随上面的 CAP-PDD-01 录样一起复核，2026-12-09）；其余直链转链失败按本条无返利处理。开关关闭或条件不满足时按 BR-PROD-03 报错，不出该卡。淘礼金（我方或 A/B 类）商品默认不叠加自购返利（后台可按商品配置），此时 rebate_basis=no_rebate，文案为「淘礼金商品不叠加返利」（D7 后续接入；接入时这类卡与上文「无返利商品不出现在 App」的关系随 BR-TEXT-15 判定 1、2 一起另定，首版不出现，2026-11-05）。淘礼金金额只放在 tlj.amount_fen 字段里（随卡下发 tlj.amount_fen、tlj.remain、tlj_kind，cta 类型为 claim_tlj / claim_tlj_and_buy），不得从 final_price_fen 或 est_net_price_fen 中扣减；淘礼金卡的标签、按钮与说明文案见 BR-TEXT-15。C 类淘礼金卡按普通返利计算，不得打「淘礼金」标签。无返利原因 no_rebate_cause（2026-10-03）随拼多多比价预判一起去掉（负责人 2026-12-09 定 D-33）：字段保留兼容、不再下发，原写法见细则「取代」。 | 默认假设 | product_card.rebate_basis / tlj（no_rebate_cause 2026-12-09 起不再下发，保留兼容）；GET /v1/products/search、feeds、rank/hot 过滤与分页游标（rank/hot 2026-11-05 补）；POST /v1/inputs/parse；Agent search_products / get_rebate_quote；前端 RebateTag、CTA 文案键、无返利提示 `no_rebate.notice` 与收藏夹汇总提示、【清除】（2026-11-05；2026-12-09 起提示改为「有 N 件收藏的商品暂时看不到」`favorites.unavailable.notice`、含查不到的收藏、清除前先确认，【清除】仍用 `favorites.no_rebate.clear`，键见 BR-TEXT-14 表 C）、识别结果的【搜相似商品】（`btn.search_similar`；无返利时放在提示旁）；rebate_basis=amount_unknown（拼多多直链）与配置 pdd.direct_convert.enabled；错误码 30148（商品不可推广，2026-12-09，BR-PROD-05 ④）；验收：粘贴、深链取到无返利只提示不出卡与收藏夹汇总提示用例、粘贴与深链时联盟答不可推广只提示「这件商品暂无返利」与点购买 30148 用例（2026-12-09）（2026-11-05；2026-12-09 起收藏夹含查不到的收藏、清除前先确认）、热销榜过滤与名次用例（2026-11-05）、淘礼金卡用例、补拉分页用例、无返利购买不外跳原链接用例、拼多多直链 amount_unknown 用例 |
| BR-PRICE-09 | **预估返后价**<br>est_net_price_fen = final_price_fen − rebate_min_fen（2026-11-05 起下单前 rebate_min_fen = rebate_max_fen，即按单一金额计算，BR-PRICE-07；负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md），只在服务端计算，并在 product_card 中下发。2026-11-05 起界面不展示（负责人 2026-11-05：「设计稿中的预估返后 ¥44.44 这个不需要展示」，商品详情、列表卡、AI 卡都不展示，docs/changes/20261105-商品详情v3定稿.md）：字段照常计算下发（04 §8.3 契约里是必需字段，保留兼容），客户端不读、不显示「预估返后 ¥x」；以后要恢复展示由负责人按 00 §8 决定，恢复时仍只在 rebate_basis ≠ no_rebate 且 rebate_min_fen > 0 时显示，并同时显示 disclaimer_keys 中的 rebate_estimate（2026-11-05 起不再用 rebate_compare，文案键与默认文案见 BR-PRICE-17）。分享中间页、海报、分享文案不显示预估返后价（BR-PRICE-06）。预估返后价不得参与价格筛选、排序、降价提醒触发和「价格已变动」判定，这些一律只用 final_price_fen。 | 已确认 | product_card.est_net_price_fen（新增；2026-11-05 起界面不读）；前端组件 PriceTag / RebateTag（不显示预估返后）；商品详情页、搜索卡、Agent 卡；disclaimer_keys: rebate_estimate（rebate_compare 2026-11-05 起不再下发）；验收：返后价计算用例（接口字段）、界面不显示「预估返后」用例 |
| BR-PRICE-10 | **素材参考价**<br>material.claimed_price_fen 只取自用户粘贴的素材或文案，属于不可信的对照信息，只能出现在素材场景的 rebate_quote 卡上，作为第二行显示：「素材参考价 ¥x（需 &lt;conditions>，仅供参考，以下单页为准）」，该卡 disclaimer_keys 含 material_ref。它不得写入 final_price_fen 或 est_net_price_fen，不得参与筛选、排序、降价提醒、「价格已变动」判定和分享海报，也不得被模型当作报价复述。解析不出数值、数值 ≤ 0，或 conditions 为空时，不显示这一行。卡片主价仍然是联盟接口的券后价。按此默认上线，法务意见出来后用开关 material_ref.enabled 调整（拍板第二批 TRADE-18）。 | 已确认 | rebate_quote.material.claimed_price_fen / conditions[]；前端 rebate_quote 渲染器；Agent 输出过滤（不复述金额）；disclaimer_keys: material_ref；配置 material_ref.enabled（默认 true；法务意见出来后可关）；验收：素材价不写入 final_price_fen |
| BR-PRICE-11 | **取价时间与缓存有效期**<br>quoted_at 等于服务端收到该价格所依据的联盟接口响应的时刻（ISO 8601，+08:00）。命中缓存时必须沿用原 quoted_at，不得改写成当前时间。搜索和详情缓存只存 UnionAdapter 归一化后的价格与券字段（含 quoted_at），缓存键不含用户信息；rebate_\*、est_net_price_fen 和整张卡片每次请求按当前用户与来源重新计算和组装，不得缓存组装好的卡片。有效期：搜索和详情缓存 TTL = 300 秒（search.cache_ttl_sec）；商品池价格每 3600 秒刷新一次（pool.refresh_interval_sec），卡片的 quoted_at 取最近一次成功刷新时间；商品池价格 age > 7200 秒（pool.max_age_sec）时不得展示。联盟超时或限流时，只能返回 age ≤ 300 秒的缓存并标 stale=true；超过 300 秒的缓存不得返回，此时：搜索不拿商品池冒充搜索结果，返回 50304「&lt;平台>搜索暂不可用」（新增码，BR-PROD-07）；详情改走商品池价格降级（结果一律 stale=true），商品池也没有合格数据时提示「××平台暂时查不到」（拍板第二批 TRADE-12）。age 由服务端按响应时刻计算，随卡片下发 age_sec，客户端不用本机时钟判断。客户端展示（负责人 2026-11-05 改，docs/changes/20261105-商品详情v3定稿.md）：详情页正常态不显示取价时间；age_sec > 300 或 stale=true 时在价格区（券标签下方）显示「取价 HH:mm · 价格可能已变化，以下单页为准」（按 +08:00；不是当天则写 MM-DD HH:mm）；原写法见细则「取代」。<br>热销榜与首页信息流（F-PROD-13 ⑥、B1-05o）在联盟超时或限流时只返回 age ≤ `pool.max_age_sec`（默认 7200 秒）的缓存并标 stale；超过时热销榜按该平台暂不可用、信息流走 `feed.fallback_pool_id`（未配置时空列表）；打开购买时照常复核价格（2026-10-31，Jev 回写，`docs/changes/20261031-热销榜与信息流旧缓存上限.md`）。 | 默认假设 | product_card.quoted_at / stale / age_sec；搜索与详情缓存（缓存内容与键）；商品池刷新任务；规划/02 §14 降级；错误码 50304（新增，搜索无缓存）；商品详情页的报价降级提示（正常态不显示取价时间，2026-11-05）；配置 search.cache_ttl_sec、pool.refresh_interval_sec、pool.max_age_sec；验收：缓存命中不刷新 quoted_at；缓存不串等级；商品池超龄不展示 |
| BR-PRICE-12 | **报价快照、比较基准与 link 归属**<br>每次向客户端渲染一张带价格的卡（含详情页刷新、换一批、open 响应里的新价格），都必须随卡下发一个 link_id，该 link 的报价快照（quoted_final_price_fen、quoted_coupon_fen、quoted_coupon_id、quoted_at）写入后不可修改；价格变化时一律新建 link_id，客户端用新 link_id 替换卡片。同一 user_id（游客用 device_id）、product_key、entry_source 且快照价格相同、未过期的 link 可以复用（代理可自定）。出卡只登记 link 与报价快照，任何卡片（含 T1 用户粘贴的链接或口令输入、排名第 1 的卡、游客卡）都不在出卡时转链，也不做后台预转链；卡片价格取检索价、详情价或解析价；点击购买一律经 POST /v1/links/{link_id}/open 实时复核并转链（BR-PRICE-13，拍板第二批 TRADE-03）。游客下发的 link 行 user_id 为空，只保存报价快照。open 时的归属校验按 BR-ATTR-05；为他人 link 新建 link 时比较基准沿用原 link 的 quoted_final_price_fen（G-08，默认处理，已由负责人确认 2026-09-30）。分享 link（pid_scene=share）被他人或游客 open 时价格变化：新 link 沿用原 link 的 identity_snapshot（分享者 user_id、pid_scene=share 与归因参数）登记，links.user_id 为分享者，比较基准同上；打开者换卡后再点仍按分享者身份转链，不改成打开者本人的链接（BR-ATTR-10）（2026-10-07 代理经 Jev 判定，docs/changes/20261007-分享链接变价新link归属.md）。 | 已确认 | links 表：quoted_final_price_fen、quoted_coupon_fen、quoted_coupon_id、quoted_at、entry_source（preconvert_final_price_fen、preconvert_at 与配置 link.sync_convert_timeout_ms 不再使用）；CardAssembler（link 新建与复用，出卡不转链）；POST /v1/links/{link_id}/open（归属校验见 BR-ATTR-05）；规划/02 §9.2；验收：出卡不调用转链接口；旧卡按旧快照比较；A 的 link 由 B 打开时订单归 B |
| BR-PRICE-13 | **点击复核与价格已变动**<br>POST /v1/links/{link_id}/open 必须在外跳前复核价格。old 固定取该 link 的 quoted_final_price_fen（BR-PRICE-12）；amount_unknown 卡（拼多多直链，BR-PRICE-08）没有报价快照，open 只转链、不复核价格。new 默认每次实时调用转链或详情接口取得（规划/01 J3、规划/02 §9.2「点击时实时复核」）；是否允许在新鲜度窗口内复用已有取价见 BR-PRICE-20（已确认 link.open.requote_after_sec=0）。转链链接缓存（link.convert_cache_ttl_sec）的有效期、身份与命中条件见 BR-ATTR-05 细则「缓存键」，不得跨用户复用；价格复核与链接缓存分开计算。（2026-10-03：淘宝的「转链」「转链缓存」「转链失败」指 BR-ATTR-05 淘宝说明中的客户端打开指令及其下发失败，淘宝 new 取详情接口；本条判定、阈值与各分支不变。）diff = \|new − old\|；diff ≥ 100 分，或 diff × 10000 ≥ 500 × old 时 price_changed=true；涨价和降价都触发，全部用整数运算。rebate_max_fen 由 >0 变为 0（含按分向下取整算出 0 分，BR-PRICE-08 细则）时，open 仍返回 200、响应形状不变（new_rebate_max_fen=0）；客户端不弹确认、不出提示、不写无返利，照常外跳，和返利大于 0 时走同一条路（加载层、下单须知、外跳按 规划/03 §4.5、§7.4 与 BR-ATTR-21；负责人 2026-12-09 定 D-30「正常跳转」，取代 2026-10-01 确认的返利归零弹窗，原句见细则「取代」）。下面三处界面写法是代理按 D-30「正常跳转」推出的默认，请负责人过目：① price_changed=false 时原处（列表卡、详情）的返利不改、不更新为 0，这次使用里也不记下来；② price_changed=true、券失效（BR-PRICE-14）或淘宝本次打开方式领不到券（BR-ATTR-27）同时返利为 0 时，确认框照常出，框里只比价格、不提返利；③ 确认或取消后按下文用新价格和 new_link_id 替换卡片，但返利一格保留原显示值、不更新为 0。该商品之后重新取数时按 BR-PRICE-08 走（列表不出；收藏夹计入「暂时看不到」，规划/01 F-PROD-12；再识别出「这件商品暂无返利」）；订单回来按订单侧照旧显示无返利（BR-FUND-17）。其他返利变化只静默更新。price_changed=true 时，客户端先弹窗「价格已变动：¥旧 → ¥新，继续购买？」，确认后才外跳；price_changed=false 时直接外跳。new ≠ old 时，open 响应同时返回 new_link_id（快照为 new），客户端无论确认还是取消，都用新价格和 new_link_id 替换卡片；旧 link_id 再次 open 时仍与旧快照比较。同一 link_id 自首次 open 到达服务端起 3000 毫秒内（含）的重复 open 合并为一次复核（按 link_id 单飞锁），返回相同结果；超过 3000 毫秒的 open 重新复核。复核失败但本次身份下有未过期的转链缓存（BR-ATTR-05 细则「缓存键」）时：用缓存链接外跳，返回 requote_failed=true，客户端提示「暂时无法确认最新价格，以下单页为准」。复核失败且没有缓存，或取价成功但转链失败时：返回 50303（新增：暂时无法确认价格或生成链接），不外跳任何返利链接，主按钮「稍后再试」，次按钮「仍去购买（无返利）」，目标与展示按 BR-PRICE-08。联盟明确答这件商品不在推广（BR-PROD-05 细则「结果分类」④）不算复核或转链失败、不用 50303：京东、拼多多返回 30148，不外跳（BR-PRICE-14；外部链接来的卡与详情的排法在 BR-PRICE-08 细则「搜相似商品」第 5 种，自家商品流收到 30148 的排法在同一项，D-36 选 A，负责人 2026-12-17 定）。（2026-10-08，代理经 Jev 判定：）用户点该次按钮以 no_rebate=true 再次 open 时，不以价格复核成功为前提：复核失败也不再返回 50303，不写报价快照、不弹变价确认、不显示任何返利，按 BR-ID-18 用 self_buy 推广位、不带用户参数转链，转链也失败时下发 BR-PRICE-08 的无推广参数平台商品页（联盟答这件商品不在推广时同此，不回 30148，2026-12-09）；BR-ID-18 的淘宝站长授权失效例外与分享 link 被他人打开时忽略 no_rebate 不变。本条 open 返回的 50301 只用于该平台转链暂停（convert.enabled.&lt;platform> 关闭，或转链依赖的站长授权失效，BR-ID-24；50301 的全部情形见 08 §13.11 50301 行），复核与转链失败不用（搜索无缓存另用 50304，BR-PROD-07）。复核时向平台取比价预判的（淘宝的预判定，BR-PRICE-07；拼多多的比价预判 2026-12-09 去掉），请求必须带本次 open 实际用于转链的归因身份：该 link 的场景推广位与当前用户的归因参数（BR-ATTR-05），不得用查询专用推广位（BR-PROD-07）或其他用户的参数；结果只对这名用户的这次点击有效，不写入不含用户信息的搜索与详情缓存（细则「比价预判的取数身份」，2026-10-03）。阈值维持「或」，不漏报（拍板第二批 TRADE-17）。客户端等待 open 响应最长 8 秒：超时提示「网络不稳定，请重试」，不自动重试、不自动外跳；用户点重试时沿用同一幂等键，服务端已处理过的请求按幂等键返回首次结果（拍板第二批 TRADE-22；幂等键见规划/03 §4.2、规划/04）。 | 已确认 | POST /v1/links/{link_id}/open 响应：price_changed、old/new_final_price_fen、new_link_id、requote_failed、new_rebate_\*、availability；links 表；错误码 50303（新增）；客户端购买流程弹窗（规划/03 §7.4）；配置 link.price_change.\*、link.open.requote_after_sec、link.convert_cache_ttl_sec；客户端 open 超时 8 秒与幂等重试；客服话术：「点进去价格变了」「点进去返利没了」（2026-12-09）；验收：边界值 5%、100 分，涨价与降价用例；返利归零照常外跳（D-30）、界面不显示 0（代理默认，按正文 ①～③ 验；2026-12-09，原「返利归零弹窗」）；3 秒内重复点击只复核一次；复核失败无缓存不外跳 |
| BR-PRICE-14 | **点击时下架或券失效**<br>open 复核发现商品下架时，返回 30141，不外跳；客户端不画下架卡（负责人 2026-12-08 批注、2026-12-09 确认）：列表卡收起，顶部轻提示「商品已下架」带【搜相似商品】；商品详情保留标题与下面一句「商品已下架」，【搜相似商品】在原购买按钮的位置；Agent 场景不改历史卡，在对话末尾追加这句提示与「换一批」【搜相似商品】，用户自己粘贴进对话的查返利卡只带【搜相似商品】（【搜相似商品】见 BR-PRICE-08 细则「搜相似商品」，负责人 2026-10-21；各宿主的排法是代理照批注补全的默认，见细则）。原「卡片置灰（availability=off_shelf）……卡上给【搜相似商品】」作废，见细则「取代」。各平台的下架在接口上怎么报，按 specs/union 各平台归类表用录制样本确认（BR-PROD-05；依赖 CAP-TB-02、CAP-JD-02、CAP-PDD-02），归类定之前不对用户承诺；30141 只在联盟用单义信号确认下架时返回（BR-PROD-05 细则「结果分类」①）。联盟答不可推广（BR-PROD-05 ④，含「已下架或非淘客」分不开的报错）不归 30141：京东、拼多多点购买转链时返回 30148，排法见 BR-PRICE-08 细则「搜相似商品」第 5 种（2026-12-09；原写「各平台的下架、不可推广在接口上怎么报……」把两者写在一起）。coupon_gone 只在 open 复核时判定：快照中 quoted_coupon_fen > 0，而复核时原券不可用（平台给券 ID 时按 ID 比对，否则按面额、门槛、结束时间三项比对）。此时商品仍可购买的，返回 200，availability=coupon_gone，new_final_price_fen 按 BR-PRICE-01 用当前可用的券重算（可能有更小的新券，也可能无券），并且不论价差是否达到阈值，都必须弹窗「券已失效：¥旧 → ¥新，继续购买？」；Agent 场景追加「这个券已领完」并提供「换一批」。多种情况同时成立时优先级为 off_shelf > coupon_gone > price_changed；coupon_gone 同时返利为 0 时照常出这个框，框里不提返利（BR-PRICE-13；代理按负责人 2026-12-09 定的 D-30「正常跳转」推出的默认，请负责人过目；原「在券失效弹窗里追加「当前暂无返利」」作废）。淘礼金卡（cta 为 claim_tlj 或 claim_tlj_and_buy）点击时淘礼金领完，复用 30602（淘礼金已抢光），不外跳；30142 标为废弃，不再返回。检索结果里已下架的商品不出卡；券已过期或领完的商品按 coupon_fen=0 重算后照常出卡（属于「无券有返」，只要仍有返利），只在 has_coupon 等权益筛选时排除。 | 默认假设 | 错误码 30141、30142（废弃）、30602，30148（不可推广，只在本条正文写一句指针，排法在 BR-PRICE-08，2026-12-09）；POST /v1/links/{link_id}/open；product_card.availability；links.quoted_coupon_fen / quoted_coupon_id；客户端购买弹窗、Agent notice 卡、下架时轻提示与详情一句提示上的【搜相似商品】（BR-TEXT-14 表 C `btn.search_similar`）；specs/union 各平台下架与不可推广的归类表（2026-12-09）；GET /v1/products/search、Agent 检索过滤；验收：下架（列表卡收起、详情一句提示、Agent 末尾追加，2026-12-09）、券失效（无新券 / 有新券；同时返利为 0 时框里不提返利，按 BR-PRICE-13 正文 ② 的代理默认验）、淘礼金领完、多情况并存优先级、检索时过期券照常出卡用例 |
| BR-PRICE-15 | **价格筛选与排序口径**<br>price_min_fen / price_max_fen 必须与 final_price_fen 比较，且都含边界（final ≥ min 且 final ≤ max）。服务端校验 0 &lt; 值 ≤ 10,000,000（单位分，即 ¥0.01–¥100000，两端含），且 min ≤ max（相等合法），否则返回参数错误 20001。向上游只透传 price_min_fen 作为券前价下限（券前价 ≥ 券后价，不会漏召回），不透传上限；上限过滤与 sort=final_price_asc 由服务端对本次拉取的结果执行，只保证当页内有序，相同价格按相关性排序；「返利从高到低」同样只对本页结果按预估返下限（rebate_min_fen）降序排，不请求联盟按返利排序（拍板第二批 TRADE-20）。搜索接口 GET /v1/products/search 提供 price_min_fen / price_max_fen 参数（拍板第二批 TRADE-20）。搜索无结果时展示该平台首页物料流的前 10 个商品，不按类目推荐（拍板第二批 TRADE-20）。用户说「50 以内」，就换算成 price_max_fen=5000。「再便宜点」：price_max_fen = min(上一轮 price_max_fen, 上一轮已展示卡片的最低 final_price_fen − 1)，并设 sort=final_price_asc；「上一轮已展示卡片」不含被过滤掉的商品；计算结果 &lt; 1 时不再检索，保留原结果集，由服务端固定文案回复「没有找到比当前结果更便宜的商品」。筛选只以检索时刻的联盟价为准；之后价格变化不回溯剔除卡片（由 BR-PRICE-13 在点击时处理）。 | 已确认 | GET /v1/products/search 参数与校验（补 price_min_fen / price_max_fen）；搜索无结果推荐（该平台物料流前 10 个）；Agent search_products 参数；Agent 固定回复文案键；验收 AF-04、「再便宜点」用例、min>max 用例、最低 1 分边界用例 |
| BR-PRICE-16 | **金额唯一来源**<br>价格、券、返利字段（price_fen、coupon_fen、final_price_fen、rebate_\*、est_net_price_fen）必须来自服务端对联盟接口（搜索、详情、转链、口令解析）的返回，或来自其有效期内的缓存或商品池刷新值（BR-PRICE-11），再经 UnionAdapter 和 quoteRebate 计算，由 CardAssembler 或接口下发；不得来自用户粘贴的文本、素材、网页抓取或模型生成。唯一例外是 BR-PRICE-10 的 material.claimed_price_fen：它只作为用户素材的回显，必须带「素材参考价」标签和条件，是否合规以 BR-PRICE-10 的法务结论为准。模型的回复文本里不得出现金额、链接、口令（BR-AI）。每个带金额的卡片或接口对象，都必须带 quoted_at、source 和 disclaimer_keys。source 枚举为 taobao_union、jd_union、pdd_union，与数据来自实时接口、缓存还是商品池无关；是否为缓存降级数据另用 stale 表示。 | 已确认 | CardAssembler；UnionAdapter；Agent 输出过滤；product_card.quoted_at / source / disclaimer_keys / stale；商品池后台（不开放手工改价）；验收：粘贴文案价格不进入价格字段 |
| BR-PRICE-17 | **金额显示格式与口径说明**<br>金额字符串格式只按 BR-TEXT-10（去末尾 0，如 2990 → ¥29.9；区间 en dash；min=max=0 显示「暂无返利」）。客户端只做格式化，不做计算。product_card.disclaimer_keys 为数组，服务端按以下规则下发并排序：凡展示券后价或售价，先放价格口径说明：有券放 price_basis，无券（只显示售价）放 price_basis.general（BR-PRICE-03 及细则「无券商品与混排列表的口径说明」，2026-10-06）；rebate_basis=normal 时加 rebate_estimate（2026-11-05 起下单前有返利金额的卡都是 normal、单一金额，BR-PRICE-07）；rebate_compare 2026-11-05 起不再下发（原写「rebate_basis=price_compare_risk 时加 rebate_compare（不再加 rebate_estimate）」，随区间展示作废；键保留不删，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md）；素材卡最后加 material_ref（BR-PRICE-10）。客户端按数组顺序拼接显示，呈现位置见 BR-PRICE-03（2026-11-05 起商品详情页不显示，负责人 2026-11-05，docs/changes/20261105-商品详情v3定稿.md；字段照常下发）。文案由配置中心按 key 下发（F-CFG-06），不得写死在客户端或模板里；默认文案：rebate_estimate「预估返利以平台结算为准，未结算或订单失效时不返」，rebate_compare「以结算为准」（保留不下发）。分享海报和分享文案印「券后 ¥x · MM-DD 取价」（x 取生成时刻的 final_price_fen，无券时为「售价 ¥x」），并附价格口径说明（有券 price_basis，无券 price_basis.general）；不显示任何返利金额（BR-PRICE-06）。 | 默认假设 | product_card.disclaimer_keys（由 disclaimer_key 改为数组）；前端组件 PriceTag / RebateTag（格式化工具）；配置中心文案键 price_basis / price_basis.general（2026-10-06）/ rebate_estimate / rebate_compare（2026-11-05 起不下发，键保留）/ material_ref；分享海报模板、分享文案模板（F-SHARE-01/02）；验收：金额格式快照；各场景 disclaimer_keys 组合 |
| BR-PRICE-18 | **价格与返利禁止用语**<br>禁用词的总清单（specs/banned-words.yaml）、匹配方式（字段白名单、NFKC 归一后子串匹配）、适用范围与检查点（CI 扫描、后台保存校验）只由 BR-TEXT-13 维护，本条不另定匹配与扫描规则；Agent 输出过滤见 BR-AI。本条只规定价格与返利类用词必须收录进该清单、以及如何改写：(1) 必须收录：全网最低、历史最低、最便宜、最高返利、稳赚、必返（规划/01 F-PRIV-09 已定）；最低价（BR-TEXT-13 已收录）；返利最高、最高返、原价（按默认启用上线，拍板第二批 TRADE-18；法务意见出来后改词典；BR-TEXT-13 已收录；「原价」随 BR-PRICE-04 一并调整）。清单外的「最低」「最高」「新低」单独出现不算命中，是否扩充由法务决定。(2) 卖点表述不用「比价」「全网最低」（「比价」的字段白名单见 BR-TEXT-13）。(3) 用户自己输入的内容（如「返利最高的」）不受限制，但模型回复要改写为「按返利从高到低」；排序选项显示名用「返利从高到低」「券后价从低到高」。 | 已确认 | specs/banned-words.yaml 词条（清单、匹配与扫描规则归 BR-TEXT-13）；后台模板保存校验；Agent 输出过滤词库；分享文案与海报模板；推送模板；客服话术库；验收：禁用词扫描通过 |
| BR-PRICE-19 | **降价提醒监控的价格口径**<br>降价提醒监控 final_price_fen（按 BR-PRICE-01 自算的券后价），细则只在 BR-WATCH-03 维护，本条不另写口径；状态随 BR-WATCH-03。 | 待验证 | 见 BR-WATCH-03 |
| BR-PRICE-20 | **点击复核的价格新鲜度窗口**<br>link.open.requote_after_sec 决定 open 时是否可以不实时取价。默认 0：每次 open 都实时调用转链或详情接口取价（规划/01 J3、F-AGENT-08，规划/02 §9.2）。若负责人改为 N > 0（候选 300）：该 link 的 quoted_at 的 age ≤ N 时，用 quoted_final_price_fen 作为 new（不再有预转链价格，拍板第二批 TRADE-03），转链仍实时进行；否则实时取价。无论取值如何，old 始终取 quoted_final_price_fen，转链链接缓存（BR-ATTR-05 细则「缓存键」）与价格新鲜度分开计算。 | 已确认 | POST /v1/links/{link_id}/open 取价逻辑；links.quoted_at；配置 link.open.requote_after_sec；联盟调用量与配额监控；验收：N=0 时每次点击都调用联盟；N>0 时窗口内不调用 |
| BR-PRICE-21 | **查返利三态与带返利跳转**<br>查返利结果只有三态，不另设字段，服务端（接口、埋点、统计、Agent 固定话术）与客户端按同一规则由 coupon_fen 与 rebate_basis 推导：有券有返 = coupon_fen > 0 且 rebate_basis ∈ {normal, price_compare_risk}；无券有返 = coupon_fen = 0 且 rebate_basis ∈ {normal, price_compare_risk}；无返利 = rebate_basis = no_rebate（不论有无券）；2026-11-05 起无返利商品不出卡（负责人 2026-11-05，BR-PRICE-08）：「无返利」只作推导与统计，界面上只有提示「这件商品暂无返利」；点购买复核时返利为 0 按 BR-PRICE-13 照常外跳、不换卡（负责人 2026-12-09）。price_compare_risk 2026-11-05 起下单前不再下发（BR-PRICE-07，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md），留在上面的推导里只为兼容；原「price_compare_risk 且 rebate_min_fen = 0 &lt; rebate_max_fen 仍属有返」的情形随之不再出现。availability 为 price_unavailable 或 off_shelf 的卡不属于任何一态，不显示三态标签；rebate_basis=amount_unknown（拼多多直链，BR-PRICE-08，拍板第二批 TRADE-08）与游客卡的「登录查看返利」状态（rebate_basis=login_required，按平台开关启用，判定见 BR-AI-11，拍板第二批 AI-03）也不属于任何一态，各显示专用标签。购买按钮文案（负责人 2026-11-05 改定拍板第二批 TRADE-21 的按钮文案，docs/changes/20261105-商品详情v3定稿.md）：不再按有券 / 无券区分，一行写「购买」加返利状态——有返利金额「购买预估返 ¥x」，amount_unknown「购买可返利」，login_required「登录查看返利」；不显示返利金额的 `LinkLanding` 只写「购买」（代理补全的默认；分享中间页京东、拼多多的购买按钮待 规划/12 §9.3 L-16，不自拟）；文案键与措辞以 BR-TEXT-12 细则与 BR-TEXT-14 表 C 为准。原「有券有返「领券购买」，无券有返与 amount_unknown「去购买」，无返利「去购买（无返利）」」作废。凡显示返利金额或返利状态（「预估返 ¥x」「购买预估返 ¥x」「可返利，金额以订单为准」「购买可返利」）的购买按钮或卡片，点击后必须经 POST /v1/links/{link_id}/open 由服务端复核并转链，外跳带本 App 推广参数的转链结果（BR-PRICE-12、BR-PRICE-13）；不经转链的跳转（直接唤起平台 App 首页、店铺页，或 BR-PRICE-08 的无推广参数商品页）不得在按钮、卡片或跳转提示中显示任何返利金额，购买按钮文案用「去购买（无返利）」。佣金为 0 按 BR-PRICE-13（照常外跳）；转链失败按 50303（BR-PRICE-13；次按钮【仍去购买（无返利）】的目标按 BR-PRICE-08）；联盟答这件商品不在推广按 30148（BR-PRICE-14 指针，排法在 BR-PRICE-08 细则「搜相似商品」第 5 种，2026-12-09）；不得把用户给的原链接或口令当作返利链接返回（2026-12-09 改，原写见细则「取代」）。商品详情的【进店】（负责人 2026-11-05）只在取得带用户归因的店铺推广链接时显示，点击时经服务端转链，入口与跳转不显示返利金额（细则「进店」）。 | 默认假设 | product_card.coupon_fen / rebate_basis / availability（三态推导，不新增字段）；前端组件 RebateTag、CTA 文案键（2026-11-05 起：购买预估返 ¥x / 购买可返利 / 登录查看返利 / 购买；不经转链的跳转为去购买（无返利），2026-12-09 起点购买时返利为 0 不再换成这个按钮）；商品详情【进店】（`shop_entry` 与店铺转链接口，04 §6.3、§8.3；开关 `shop.entry.enabled.<platform>`、来源 `shop.entry.source.<platform>`）；POST /v1/links/{link_id}/open；Agent rebate_quote 卡；埋点与经营看板的查券三态统计（amount_unknown 单独计数）；验收：三态推导用例、带返利按钮外跳为转链结果、不经转链的入口不显示返利金额、进店只在开关打开且取得带归因链接时出现 |
| BR-PRICE-22 | **预售商品价格展示**<br>联盟返回预售标识的商品（判定字段按平台待 CAP-TB-02、CAP-JD-02、CAP-PDD-02 实测，写入 specs/union/&lt;platform>.md），卡片与详情页加「预售」标签，价格按预售总价（定金 + 尾款）显示，仍按 BR-PRICE-01 写入三个价格字段并按同一规则扣可用券；价格旁附说明「定金与尾款以下单页为准」（标签 tag.presale、说明 presale.price_note，文案只在 BR-TEXT-12 细则维护），不单独显示定金或尾款金额，不把定金膨胀等下单页优惠计入价格（BR-PRICE-03）。联盟只返回定金、拿不到总价时按 BR-PRICE-01 价格异常处理，不得把定金当售价。预估返按总价报价（BR-PRICE-06）；下单后定金阶段订单不显示返利金额（BR-FUND-03）。百亿补贴、秒杀等活动价本条不另定，仍按 BR-PRICE-01、BR-PRICE-02 取联盟返回价，下单页差异由 price_basis 说明（BR-PRICE-03）。 | 已确认 | product_card 预售标识（新增，形状由规划/04 §8.3 定）；前端组件 PriceTag（预售标签与说明）；文案键 tag.presale、presale.price_note（BR-TEXT-12）；UnionAdapter 预售字段映射（specs/union/&lt;platform>.md）；验收：预售卡片显示总价、标签与说明，拿不到总价不出价用例 |

### 3.2 细则

#### BR-PRICE-01 细则 · 价格三字段定义与计算

- 状态：默认假设
- 默认值：券门槛按单件判断；多券取可用的最大面额（淘宝除外，按接口优惠明细，见 BR-PRICE-02）；券后价一律自算，平台券后价白名单初始为空；价格异常时检索场景不出卡、主动查询出 price_unavailable 卡
- 决策人：负责人（淘宝三字段的取值口径负责人 2026-10-06 已确认，docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md；本条其余部分仍为默认假设，状态不变）
- 依赖平台能力：无
- 取代：
  - 本条原写（2026-10-06 前）：「price_fen = 券前价（平台当前售价，未扣任何券）；coupon_fen = 本 App 转链后可用的券面额」——对淘宝意味着只扣券、百亿补贴等平台立减不计入；负责人 2026-10-06 选 B 后，淘宝按 BR-PRICE-02「淘宝优惠明细的分类」取值，京东、拼多多不变
  - 参考_花卷云功能查漏底稿 §4 统一商品模型：「原价、券额、券后价（未定义门槛与单件口径）」
  - PRD v2.1 §10.7：「product_card v1 价格字段 price_fen、coupon_fen、final_price_fen（未定义原价口径）」
- 来源：规划/04 §8.3；规划/03 §10.2 PriceTag；规划/01 E04 F-PROD-05；PRD v2.1 §10.7；参考_花卷云功能查漏底稿 §4
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**公式**：`final_price_fen = price_fen − coupon_fen`。

**选券**（京东、拼多多；淘宝不走本段，券项由接口优惠明细直接给出，按 BR-PRICE-02 合计）：候选券 = 同时满足 `coupon_start_at ≤ now < coupon_end_at`、`remain > 0`、`price_fen ≥ coupon_threshold_fen` 的券；取 coupon_amount_fen 最大的一张，面额相同取门槛低的；平台标记的 isBest 只作参考；一张都不满足时 coupon_fen=0。

**时间与剩余量**：平台时间带时区的按其时区解析，不带时区的一律按 +08:00；只给日期的结束时间，coupon_end_at 取该日次日 00:00:00+08:00（开区间）；只给日期的开始时间，取当日 00:00:00+08:00。平台不返回剩余量字段时视为 remain>0（点击时由 BR-PRICE-13/14 复核兜底）；返回剩余量为 0 时该券不可用。

**金额解析**：`"39.9"`→3990；`"39.90"`→3990；`"39.905"`、`""`、`"-1"`、`"abc"`→缺失。JSON 数值型金额先转为最短十进制字符串再走同一解析。平台以分返回的字段直接取整数，单位须在 specs/union/&lt;platform>.md 标注。

**例**
| price_fen | 券 | 门槛 | coupon_fen | final_price_fen |
|---|---|---|---|---|
| 3990 | 10 元 | 39 元 | 1000 | 2990 |
| 3990 | 10 元 | 50 元 | 0（单件没达到门槛） | 3990 |
| 3990 | 10 元，已过期 | — | 0（检索时 availability=ok；只有点击复核时原券失效才是 coupon_gone，见 BR-PRICE-14） | 3990 |
| 3990 | A：10 元门槛 39；B：15 元门槛 50 | — | 1000（B 未达门槛） | 2990 |
| 缺失 | — | — | — | 异常：检索不出卡；粘贴出 price_unavailable 卡 |

- 单件没达到门槛的券：不扣减，不算「有券」（has_coupon 筛选时排除），可以放进 benefit_tags 显示「满 ¥50 减 ¥10」。
- 怎样才算同一商品见 BR-PROD-01；多规格（SKU）取价见 BR-PROD-04：采用联盟返回的商品级价格，规格无法确定时价格旁显示「规格以下单页为准」，联盟返回价格区间或确知为最低规格价时显示「¥x 起」。本主题所说「默认 SKU」即指这个联盟返回的商品级价格；件数不进商品身份，价格一律按购买 1 件。
- 淘礼金金额不计入 coupon_fen，见 BR-PRICE-08。

#### BR-PRICE-02 细则 · 各平台取价字段映射

- 状态：待验证
- 默认值：淘宝以预估到手价为基准加回会员专享项（未识别项按代理默认不出价），券单列，立减计入券前价；京东 priceInfo.price + 按 BR-PRICE-01 选券；拼多多 min_group_price 并标「拼单」；对照 ≥20 个商品误差 0 分全部一致才算通过
- 决策人：负责人（淘宝映射负责人 2026-10-06 已确认；字段映射仍待对照，状态不变）
- 依赖平台能力：淘宝/京东/拼多多：物料搜索、详情、转链、口令解析各接口的价格与券字段实际返回样例；淘宝优惠明细的名称清单是否完整、详情与转链接口的明细是否与搜索一致、满元减与满件折是否按单件给出（final_promotion_price 含 88VIP 折扣项，物料搜索 2026-10-06 实测已答，规划/09 CAP-TB-03）；拼多多拼单价与单买价在下单页的实际差异；京东是否返回 PLUS 价（规划/09 价格口径链路②）
- 取代：
  - 本条原写（2026-10-06 前）：「淘宝 price_fen 取折扣价 zk_final_price，不取一口价 reserve_price；final_promotion_price 等预估到手价类字段只存原始报文」，券取 coupon_amount 等券字段——升级版接口已没有这些券字段（规划/09 CAP-TB-03 2026-10-06 实测），且负责人 2026-10-06 选 B，改为按优惠明细分类
- 来源：规划/04 §8.3；PRD修订_后端功能规划 §2.2 平台佣金口径差异；规划/01 E04 F-PROD-05「卡片金额与联盟接口一致」；docs/changes/20261001-拍板第二批.md（TECH-02）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

| 平台 | price_fen 默认字段 | 只存原始报文 | 券字段 | 待实测点 |
|---|---|---|---|---|
| taobao | 由 final_promotion_price（计算基准）加回会员专享项再加券得出，核对通过时等于 zk_final_price − 平台立减合计（见下文「淘宝优惠明细的分类」） | reserve_price、more_promotion_list、promotion_tag_list | final_promotion_path_list 中归为券的项：promotion_fee（面额）、promotion_start_time / promotion_end_time（毫秒时间戳）、promotion_id；门槛只在 promotion_desc 文案里 | 名称清单是否完整；详情、转链接口的明细是否与搜索一致；满元减与满件折是否按单件 |
| jd | priceInfo.price | lowestPrice（可能含秒杀、拼购价）、lowestCouponPrice | couponInfo.couponList 中各券 discount、quota、有效期 | PLUS 价是否混进返回；lowestCouponPrice 与自算值是否一致 |
| pdd | min_group_price | min_normal_price | coupon_discount、coupon_min_order_amount、coupon_start_time、coupon_end_time、coupon_remain_quantity | 单买价与拼单价的差；goods_sign 转链后价格是否变化 |

以上字段名都来自公开资料，标「待核实」，以各开放平台当前文档和实测返回为准。

**例**：拼多多返回 min_group_price=1990、min_normal_price=2590、coupon_discount=300、门槛 1000 → price_fen=1990，coupon_fen=300，final_price_fen=1690，卡片主价「拼单券后 ¥16.9」。

- 拼多多转链的拼团方式（2026-10-03，功能对照 G-48）：转链固定用单人团，自购与分享相同，不开放给用户设置；参数名与取值按官方接口文档写进 `specs/union/pdd.md`。核对口径（第 1 轮评审后改；原写「卡片的拼单价按单人团的落地页实付单价核对」作废，有券时实付是券后价）：同一 SKU、同样件数与优惠条件下，单人团落地页的实付等于卡片的 final_price_fen（券后价，BR-PRICE-01），落地页给的是单人团还是拼团另行核对（规划/09 CAP-PDD-02 步骤 3）；price_fen、coupon_fen、final_price_fen 三个字段的含义不变。只有核对不一致时，才加多人团的对照实验并回写本条。例：上文 min_group_price=1990、券 300 的商品，通过条件是落地页实付 1690 分（final_price_fen），不是 1990 分。

**淘宝优惠明细的分类**（负责人 2026-10-06 选 B，docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）

- 依据：联盟接口的预估到手价 final_promotion_price 与优惠明细 final_promotion_path_list 的每一项（promotion_title、promotion_fee、起止时间、promotion_id）。不自己拼凑优惠，不把 more_promotion_list（部分用户可领的店铺关注券、店铺会员券、淘金币等）和 promotion_tag_list 计入任何价格字段。
- 归类按 promotion_title 做（实测没有可判断「会员专享」的结构化字段，规划/09 CAP-TB-03），名称先做 NFKC 归一并去首尾空白，按以下顺序判定，命中即停。清单都是服务端配置（随配置版本发布，改清单不改代码），默认值取自 2026-10-06 实测出现过的名称：
  1. 会员专享：名称包含 `price.taobao.member_title_keywords` 中任一词，默认 {88VIP}（只放有实测依据的词）。不计入（加回）。名称只是识别线索；加词前要有该名称只对会员生效的依据（下单页对照或官方说明），并配录制样例（含不该命中的名称）回归。
  2. 券：名称等于 `price.taobao.coupon_titles` 中任一项，默认 {商品券, 店铺券}。
  3. 平台立减：名称等于 `price.taobao.discount_titles` 中任一项，默认 {百亿补贴, 秒杀直降, 限时补贴, 限时优惠, 满元减, 满件折}。
  4. 未识别：以上都不命中。每次出现记告警 PRICE_PROMO_UNKNOWN（带名称，不带商品信息），由运营判断后加进清单。怎么计价由开关 `price.taobao.unknown_promo` 决定：`unavailable`（默认，该商品按价格异常处理，不出价）/ `add_back`（不计入，同会员项一样加回）/ `count`（按负责人 B「其他优惠照单全收」的字面计入，归为平台立减）。默认取 `unavailable`：分类不明时不出价，既不会把可能只有部分用户享有的优惠算成人人可得，也不会因加回而抬高价格与预估返利；这是代理按「不扩大对用户的承诺、不改变返利口径」定的默认，B 原文没有覆盖清单外名称，待负责人确认，改默认只改配置。2026-10-06 实测样本的名称都在清单里。
- 有效期：券与平台立减项按 BR-PRICE-01 的时间规则解析起止时间；没给起止时间的项按接口给出即有效。若接口计入的某项在取数时刻已过期或未开始，说明这份明细不可靠：不单独剔除该项（剔除后剩下的组合接口没有确认过），整条按价格异常处理，记 PRICE_CALC_DIFF；open 复核时按 BR-PRICE-13 的复核失败分支。不按最大面额另选券，接口给出的券全部计入。
- 计算（以接口到手价为基准）：final_price_fen = final_promotion_price + 会员专享项合计（`add_back` 时再加未识别项合计）；coupon_fen = 券项合计；price_fen = final_price_fen + coupon_fen。核对通过时 price_fen 恰好等于 zk_final_price − 平台立减合计（`count` 时含未识别项），所以券前价扣了立减、券只含券，BR-PRICE-01 的恒等式成立，券前价、券两个展示名（BR-PRICE-04、BR-PRICE-05）名实相符。
- 核对与异常（按顺序判，命中即停）：以下任一情况按 BR-PRICE-01 的价格异常处理（检索不出卡，主动查询出 price_unavailable 卡，不显示任何金额），并记 PRICE_CALC_DIFF，不用部分明细拼出价格：① zk_final_price 或 final_promotion_price 缺失或解析失败；② 明细里任一项 promotion_fee 缺失或解析失败（不能当 0 参与求和），或任一券项缺 promotion_id（2026-10-06 实测券项都有），或任一项起止时间格式非法；③ 明细非空，但 zk_final_price − 全部明细合计 ≠ final_promotion_price；④ 明细为空（或没有该字段），但 final_promotion_price ≠ zk_final_price；⑤ 算出的价格触发 BR-PRICE-01 的异常条件。明细列表为空与没有该字段同样处理：两价相等时 price_fen = zk_final_price，coupon_fen = 0。
- 降级开关 `price.taobao.basis`：`promotion_path`（默认，即上述做法）/ `coupon_only`。`coupon_only` 是只扣券的降级口径，不是 B 的分支：price_fen = zk_final_price，coupon_fen = 接口明细里的券项合计，不计任何平台立减，异常判定同上。它与 2026-10-06 前「按单件门槛选最大一张券」的旧规则不完全相同（升级版接口没有结构化门槛，旧规则无法原样恢复；两张券都可用时旧规则只扣一张，本口径扣两张）。切换会改变对外显示的价格口径，须负责人同意（规划/00 §8 第 ② 类），也不能用来让 BR-PRICE-02 的下单页对照通过。
- 报价快照与「原券」（BR-PRICE-12、BR-PRICE-13、BR-PRICE-14）：淘宝 quoted_coupon_fen 存 coupon_fen；quoted_coupon_id 存各张券的 promotion_id 按字典序升序、以英文逗号连接的串（字段形状不变；券项缺 ID 已按上文作价格异常，所以不需要按面额比对）。淘宝判断「报价是否变化」时，除 final_price_fen 外还比较券 ID 串与 coupon_fen：任一不同都视同 new ≠ old，按 BR-PRICE-12 新建快照、不复用旧快照，open 返回 new_link_id（券增加或券换了而券后价没变时也一样）。open 复核时，快照里任一个 ID 不在复核结果的券项里，即判原券不可用（coupon_gone），即使券后价没变；卡片换成新快照，用户确认后再点不再重复弹窗。复核结果里接口仍计入已失效的券时，按上文「有效期」作价格异常，不按 BR-PRICE-14「券过期按无券重算」处理。
- 单件口径：明细里的券、满元减、满件折是否都按购买 1 件给出，待 BR-PRICE-02 的下单页对照实测；实测前按接口明细计入，不自己判断门槛，promotion_desc 只作展示参考。预售商品仍按 BR-PRICE-22（拿不到总价不出价）。
- 价格区间与有券筛选：淘宝物料搜索的 start_price / end_price 比较的是 zk_final_price（规划/09 CAP-TB-03 实测），按券后价筛选的做法只按 BR-PRICE-15；has_coupon 只作粗筛，「有券」以 coupon_fen > 0 为准。
- 淘宝对照样本（BR-PRICE-02 正文的对照条件，淘宝另加）：20 个样本里，明细含平台立减（百亿补贴、秒杀直降、限时类）≥5 个，明细含会员专享项 ≥3 个（无会员账号下单页应比预估到手价高出该项金额），含满元减或满件折 ≥2 个，同时含商品券与店铺券 ≥1 个；按商品 ID 打开、领不到券的路径（BR-ATTR-27「当前购买路径领不到券」）≥2 个，核对这时的无券价（含立减）在下单页是否成立；几类可与有券、无券样本重叠。秒杀、限时类会过期，下单页截图与接口调用间隔不超过 5 分钟，超过的样本作废重取。

**例**（淘宝，金额为分，报价时刻各项都在有效期内，除注明者外）

| zk_final_price | 优惠明细 | final_promotion_price | price_fen | coupon_fen | final_price_fen | 说明 |
|---|---|---|---|---|---|---|
| 3990 | 商品券 500、百亿补贴 1000、88VIP9.5折 125 | 2365 | 2990 | 500 | 2490 | 加回会员项 125 |
| 3990 | 店铺券 300、某个清单外的名称 200 | 3490 | — | — | — | `unavailable`（默认）：价格异常，记 PRICE_PROMO_UNKNOWN；`add_back` 时为 3990 / 300 / 3690；`count` 时为 3790 / 300 / 3490 |
| 3990 | 秒杀直降 800 | 3190 | 3190 | 0 | 3190 | 无券，显示售价 |
| 3990 | 商品券 500（已过期） | 3490 | — | — | — | 明细不可靠，价格异常，记 PRICE_CALC_DIFF |
| 3990 | 商品券 500 | 3390（与 3490 不符） | — | — | — | 价格异常，记 PRICE_CALC_DIFF |
| 3990 | （空） | 3990 | 3990 | 0 | 3990 | |
| 3990 | （空） | 3490 | — | — | — | 价格异常（明细为空但两价不等） |

**异常**：京东、拼多多的必需字段缺失 → 按 BR-PRICE-01 的数据异常处理，不猜值；淘宝哪些缺失算异常、哪些可缺，只按上文「核对与异常」与「有效期」。

**对照失败示例**：20 个中 1 个下单页 2890、final 2990 → 不通过，记录原因（如跨店满减被自动勾选或字段映射错误），修正后 20 个重测。

#### BR-PRICE-03 细则 · 运费与平台外优惠不计入

- 状态：默认假设
- 默认值：不含运费、会员价与接口未计入的下单页优惠（淘宝明细里全员可享的券与立减计入，2026-10-06）；分享常驻全文，商品详情页不展示（负责人 2026-11-05；原「详情与分享常驻全文」），列表每屏底部一次 + 单卡 i 图标；不估算运费
- 决策人：负责人
- 依赖平台能力：三平台是否返回包邮 / 运费字段（待实测）
- 取代：
  - 本条原写（2026-10-06 前）：「也不得包含只在下单页才生效的优惠，包括 88VIP 价、京东 PLUS 价、淘金币抵扣、跨店满减、店铺会员价、平台红包和补贴满减、第三方淘礼金」，price_basis 原文「券后价按单件计算，不含运费及会员价、跨店满减等优惠，以下单页为准」——淘宝优惠明细里的满元减可能就是跨店满减，计入后再写「不含跨店满减」会说错，改为只点名会员价（docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）
  - PRD v2.1 §10.19 通用规则：「订阅提醒价格口径为联盟券后价，不含 88VIP、跨店满减、淘金币（未说明运费）」
  - 本条 2026-11-05 前的呈现写法：「商品详情页、分享海报、分享中间页常驻显示全文」（负责人 2026-11-05 去掉商品详情页）
- 来源：PRD v2.1 §10.19；PRD v2.1 §10.6.1 第四步；规划/04 §8.3（未定义运费）；PRD修订_后端功能规划 §2.3 搜索（未定义运费）；docs/changes/20261105-商品详情v3定稿.md（商品详情页不展示口径说明）
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

- **例 1**：券后价 2990，下单页运费 600 → 卡片显示 ¥29.9，口径说明注明不含运费；不做任何提示或校正。
- **例 2**：券后价 2990，88VIP 用户在下单页看到 2690 → 卡片仍显示 ¥29.9；这不算价格变动，不触发 BR-PRICE-13。
- **例 2a**（淘宝，2026-10-06）：折扣价 39.9 元，优惠明细里有百亿补贴 10 元、商品券 5 元 → 卡片「券后 ¥24.9」，副行「券前 ¥29.9 · 券 ¥5」；百亿补贴已计入券前价，不单独显示为券。
- **例 3**：Agent 返回 5 张卡 → 列表底部一行口径说明，每张卡右上角一个 i 图标。
- 包邮标识的字段是否可用，待 BR-PRICE-02 实测；拿不到时不显示「包邮」，也不显示「不包邮」。
- 降价提醒同样用这个口径，见 BR-WATCH-03。
- **无券商品与混排列表的口径说明**（2026-10-06 代理用 Jev 判断，按 规划/11 §7.1；Jev 置信度 0.83；规划/06「设计方向第三轮待确认」第 7 项，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §9）：price_basis 的「券后价按单件计算…」只用于有券商品（coupon_fen > 0）。无券商品（只显示售价，BR-PRICE-04）用不含「券后」的通用句，键 `price_basis.general`（代理取名），默认文案「价格按单件计算，不含运费及会员价等优惠，以下单页为准」（2026-10-06 随 price_basis 去掉「跨店满减」，docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md），登记在 BR-TEXT-14 表 C；口径与正文相同，只是不写「券后」。
  - 服务端按卡片下发：有券卡的 disclaimer_keys 放 price_basis，无券卡放 price_basis.general，位置与排序同 BR-PRICE-17。
  - 列表底部那一句全文（搜索列表、首页物料流、热销榜、收藏夹、Agent 卡片流）：列表里的卡全是有券卡时用 price_basis；只要有无券卡（含有券无券混排）就用 price_basis.general。客户端按各卡下发的 disclaimer_keys 判断，不自己判断有没有券。
  - 分享海报、分享中间页按该商品有没有券取对应的一句（商品详情页 2026-11-05 起不展示口径句，见下一段）。
  - 例：首页物料流 6 张卡，5 张有券、1 张无券 → 底部一行显示「价格按单件计算…」；有券卡的 i 图标展开「券后价按单件计算…」，无券卡的 i 图标展开「价格按单件计算…」。
  - 正文「凡是展示券后价的地方，disclaimer_keys 都必须包含 price_basis」不变；无券商品不展示券后价，所以不受它约束。
- **商品详情页不展示口径说明**（负责人 2026-11-05 指着详情页那三句口径小字说「这段介绍请移除掉，不适合展示在这里」，docs/changes/20261105-商品详情v3定稿.md）：
  - 商品详情页不显示 price_basis / price_basis.general、rebate_estimate（BR-PRICE-17）与入账说明「确认收货后随联盟月度结算入账」（BR-TEXT-04）这三句；product_card 照常下发 disclaimer_keys（BR-PRICE-16、BR-PRICE-17），详情页不渲染。报价降级时的「取价 HH:mm · 价格可能已变化，以下单页为准」（BR-PRICE-11）、预售说明（BR-PRICE-22）、规格限定语「规格以下单页为准」（BR-PROD-04，已确认）与京东 PLUS 提示（BR-CALC-17）不属于这三句，照常显示（位置见 BR-PRICE-04 细则「商品详情的券标签」）。
  - 说明不删，放进帮助中心文章「价格与返利说明」（编排补全的默认）：正文写这三句的意思，另加拿不到金额的拼多多商品「金额以订单为准」（BR-PRICE-08 amount_unknown；原放在设计稿口径小字里）；由运营在后台帮助中心维护，保存过 BR-TEXT-13 禁用词校验，数值不写死（BR-TEXT-13）；商品详情页不另放入口（代理补全的默认）。入账说明在 PAID 订单页照旧（BR-TEXT-04）。
  - 列表页（搜索列表、首页物料流、热销榜、收藏夹、Agent 卡片流；收藏夹与搜索同一列表卡，按同一判断照旧，同日补列）的「每屏底部一次全文 + 单卡 i 图标」照旧（Jev 2026-11-05 判照旧，见 §3.3 第 17 项）：负责人这句针对的是详情页那块常驻小字（「这里」）；列表与详情同属 `DisclaimerFooter`（规划/03 §10.2），列表形态（每屏底部一次 + 单卡 i 图标）没改，只是详情页不再渲染；按 r8 组件一致本可一并去掉，按 r8「根据规划好的来为标准」则照旧，Jev 判照旧；列表页没有详情页的反馈入口，口径句是列表上唯一的价格说明。列表卡改版时按组件规范复核。分享海报、分享中间页、分享文案的口径句不变。

#### BR-PRICE-04 细则 · 券前价与售价标签

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-18：按当前默认上线，法务意见出来后改文案字典，不改字段与规则结构）
- 默认值：有券：券后 + 券前（不划线）；无券：售价；拼多多加「拼单」前缀；理由是法规对「原价」的用法有限制（待法务核实），推广方无法证明原价的真实性
- 决策人：法务
- 依赖平台能力：规则主体无；细则「商品详情的券标签」的结束时刻取数依赖 CAP-TB-02、CAP-JD-02、CAP-PDD-02（淘宝详情接口的 `promotion_end_time` 2026-11-08 已录到，含义与时区未核实；京东、拼多多券结束时间字段的含义与时区未实测；09 §6 U-92；2026-11-05 补登 15 §15.2）；字段映射随 BR-PRICE-02
- 取代：
  - 规划/03 §10.2：「PriceTag：券后价（主）+ 原价（划线）+ 券额标签」
  - 规划/01 E04 F-PROD-05：「商品详情展示原价」
  - 本条 2026-11-05 前对商品详情的写法：有券时主价下副行「券前 ¥x · 券 ¥y」、无券时「并显示无券状态」（商品详情改为券标签，负责人 2026-11-05；其他位置不变）
- 来源：规划/03 §10.2；规划/01 E04 F-PROD-05；参考_花卷云功能查漏底稿 §4；docs/changes/20261001-拍板第二批.md（TRADE-18）；docs/changes/20261105-商品详情v3定稿.md（商品详情的券标签）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- **例**：price_fen=3990、coupon_fen=1000 → 主价「券后 ¥29.9」，副行「券前 ¥39.9 · 券 ¥10」（不划线）。
- **例**：coupon_fen=0 → 只显示「售价 ¥39.9」，不显示券前价，不出现「券后」。
- **例**：拼多多 1990 券 300 → 「拼单券后 ¥16.9」，副行「拼单券前 ¥19.9 · 券 ¥3」；拼多多无券 1990 →「拼单价 ¥19.9」。
- 理由：规范价格比较用语的法规对「原价」有特定含义（具体条款待法务核实）；无券时写「券后」会暗示已用券。推广方只能拿到平台当下的售价，所以用「券前价」「售价」这类中性说法。
- 分享海报、分享文案模板里的变量也不得命名为「原价」。

**商品详情的券标签**（负责人 2026-11-05 在编排会话里确认：价格大字只放券后价（无券为售价），删去「券前 ¥x · 券 ¥y」整行与「有券」标签，券信息改成紧凑券标签「¥y 券 · {时刻} 前有效」，无券整块不显示；docs/changes/20261105-商品详情v3定稿.md）

- 范围：只用于商品详情页；搜索卡、AI 卡、分享页、海报照旧，列表卡改版时按组件规范统一。
- 显示：coupon_fen > 0 时在主价下方；前半「{amount} 券」（BR-TEXT-14 表 C `coupon.tag`，{amount} = coupon_fen 按 BR-TEXT-10），后半「{end_at} 前有效」（`coupon.valid_until`），两段用「 · 」连接。
- {end_at} 取 product_card.coupon_end_at（选中那张券的结束时刻，口径同 BR-PRICE-01 细则「时间与剩余量」，只给日期的取该日次日 00:00），按 BR-TEXT-11 未来时间写到分钟（同年 MM-DD HH:mm，跨年 YYYY-MM-DD HH:mm）；接口没给结束时刻时只显示前半，不补默认、不写「保证可用」。写到分钟、取不到只显示前半是代理补全的默认。该平台券结束时间字段的含义（券本身失效还是领取截止，如京东 `useEndTime` 与 `getEndTime`）与时区在 规划/09 实测登记前，服务端不下发 coupon_end_at，券标签只显示「¥y 券」；显示结束时刻的写法照录制回放开发，实测登记后按平台打开开关 `detail.coupon_end.enabled.<platform>`（默认关，规划/04 §10.2）（同日审查后补；00 §8 第 ② 类对外承诺，按 规划/11 §7.1 交 Jev 判定：`jev-1.14.0` 实测前只显示「¥y 券」1.00、接口有字段就显示 0.00，置信 1.00；变更记录 §8.2 第 8 项，负责人可随时推翻）。券提前领完由点击复核按 BR-PRICE-14 处理。
- 无券（主价为「售价」或「拼单价」）时不显示券标签，也不写「无券」：负责人定「无券整块不显示」，口径词已经说明没有券。
- 预售标签与「定金与尾款以下单页为准」（BR-PRICE-22）放在券标签这一行。
- 规格限定语（BR-PROD-04 已确认，同日审查后定位置，00 §8 第 ① 类）：商品级价格对应的规格无法确定时，在券标签这一行显示 `spec_min_price_note`「规格以下单页为准」，没有券时这一行只放它；联盟返回价格区间或确知是最低规格价时，主价按 BR-PROD-04 写成「¥x 起」（如「券后 ¥29.9 起」），不另加旁注。
- 京东 PLUS 提示（BR-CALC-17）：京东商品在这一行显示 `jd.plus_note`（文案见 BR-TEXT-14 表 C）；本条只定位置与顺序，是否在详情显示、开关与默认值及 Jev 判断只在 BR-CALC-17（变更记录 §8.2 第 7 项）。
- 这一行的顺序：券标签、预售标签与说明、规格限定语、京东 PLUS 提示；都没有时整行不显示，放不下时折行、不截断（顺序与折行是代理补全的默认）。
- **例**（今天 2026-10-12）：price_fen=5678、coupon_fen=1000、券结束 2026-11-10T23:59:59+08:00 → 主价「券后 ¥46.78」，下方「¥10 券 · 11-10 23:59 前有效」；拿不到结束时刻 →「¥10 券」；coupon_fen=0、final_price_fen=4560 → 只有「售价 ¥45.6」；拼多多 1534 券 300 →「拼单券后 ¥12.34」，下方「¥3 券 · …前有效」；同一拼多多商品多规格、无法确定返回价对应哪个规格 → 下方这一行先「¥3 券 · …前有效」、后「规格以下单页为准」，无券时这一行只有「规格以下单页为准」；京东有券商品 →「¥10 券 · …前有效」后接「PLUS 会员购买部分商品可能无返利」。

#### BR-PRICE-05 细则 · 价格术语统一

- 状态：默认假设
- 默认值：统一用「券后价」，无券用「售价」；返利短标签只用「预估返」；界面不用「到手价」（2026-10-06 淘宝口径改为计入平台立减后仍不改，理由见本细则末条）
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 规划/01 §5 J1：「商品详情展示「到手价」（F-PROD-05 同处用「券后价」）」
  - 规划/01 §5 J2 步骤 4 / 规划/03 §7.4：「「接口到手价」」
- 来源：规划/00 §2；规划/01 §5 J1/J2；规划/01 E04 F-PROD-05；规划/03 §7.4、§10.2；规划/04 §6.3
- 需同步修改的规划文档：4 处（计数仅作记录，落点见 README §0.6）

| 旧叫法（来源） | 统一为 |
|---|---|
| 到手价（规划/01 J1、规划/04 §6.3、00 §1 表） | 券后价（无券时为售价） |
| 接口到手价（规划/01 J2、规划/03 §7.4、PRD v2.1 §10.6.1） | 券后价（素材卡里写作「券后价 · 联盟接口」） |
| 原价（规划/01 F-PROD-05、规划/03 §10.2） | 券前价 |
| 返利后到手价 / 返后价（00 §2） | 预估返后价 |
| 返 ¥x、约返、可返（各处草稿） | 预估返 ¥x |

代码字段名保持不变（final_price_fen 等）。sort 的枚举值 final_price_asc 保持不变，显示文案为「券后价从低到高」。

- **淘宝计入平台立减后仍叫「券后价」**（2026-10-06，docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md）：淘宝的平台立减计入 price_fen（券前价）而不计入 coupon_fen（BR-PRICE-02「淘宝优惠明细的分类」），所以「券后 = 券前 − 券」在字面上仍然成立，「券前 ¥x · 券 ¥y」也不会把百亿补贴写成券。不改叫「到手价」：一是 final_price_fen 仍不含运费、会员价和接口没有计入的下单页优惠，叫「到手价」会让用户以为就是实付；二是保持「券后价」不需要改界面、排序文案、价格走势、分享海报与禁用词，影响最小。三个平台用同一套术语，京东、拼多多的口径以后变化时同样适用。
- 预估返后价界面不展示（负责人 2026-11-05，BR-PRICE-09）：上表「预估返后价」的叫法只留在接口文档（est_net_price_fen），界面上没有这个标签；客服不主动使用，用户问到时按帮助中心「价格与返利说明」答复（同日审查后统一：原写「只用于接口文档与客服答复」，与变更记录 §5「不再提『预估返后』」相反，两处都改为本句，以本条为准）；「预估返」仍是界面上唯一的返利短标签（商品详情在主按钮「购买预估返 ¥x」里，BR-PRICE-21）。

#### BR-PRICE-06 细则 · 预估返利计算口径

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-02；先扣预留的口径依据 docs/changes/20261001-平台预留比例.md，取代 9-30 拍板第一批的「B = N，不扣预留」）
- 默认值：报价与入账用同一函数，B_quote 由 N_quote 先扣报价时刻生效版本中该平台的 reserve_bp（B 的定义以 BR-CALC-02 为准，计算见 BR-CALC-20）；比例按 platform × level × buy_type；分享口径只在分享面板给分享者本人看，分享中间页、海报、文案不显示返利
- 决策人：负责人
- 依赖平台能力：计算侧依赖（佣金率字段口径；报价技术服务费率见 BR-CALC-20）见 BR-CALC-20；淘宝补贴类佣金是否只在分享场景拿得到（后端规划 §2.2 标为假设，待实测）
- 取代：
  - PRD修订_后端功能规划 §2.6：「B = N − floor(N × reserve_bp / 10000)，buyer = floor(B × r_buyer_bp[level] / 10000)（与规划/01 D8 不一致，改为待决策备选）」
  - PRD修订_后端功能规划 §2.3 返利报价口径：「分享中间页、海报、分享文案用分享口径显示预估返」
  - 规划/08 BR-PRICE-06 原默认值（2026-09-30）：「B = N（不扣 reserve_bp，按规划/01 §3 分账口径）」
- 来源：docs/changes/20261001-拍板第二批.md（TRADE-02）；docs/changes/20261001-平台预留比例.md；docs/changes/20260930-拍板第一批.md §2；规划/01 §3 分账口径（D8）；规划/01 §5 J8、F-ORD-04；PRD修订_后端功能规划 §2.3 返利报价口径；PRD修订_后端功能规划 §2.6；PRD修订_后端功能规划 §2.2；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**计算**：公式与算例（含 `tech_fee_bp` 与 `reserve_bp` 扣除）只在 BR-CALC-20 细则维护，本条不重复。

**例**（接 BR-CALC-20 细则对应算例，参数与计算步骤只在 BR-CALC-20 细则维护）：按该算例算得本人份额 ¥2.99 时，搜索卡显示「预估返 ¥2.99」，disclaimer_keys 含 rebate_estimate（BR-PRICE-17）。

- 报价阶段 order_type 取值：自购场景 buy_type=self；分享面板 buy_type=share。
- 规则版本：取值规则见 BR-CALC-20（报价用当前生效版本）与 BR-CALC-11（入账按付款时点版本）；二者可能不同，展示上由 disclaimer_keys 中的 rebate_estimate 说明「以平台结算为准」（BR-PRICE-17）。
- 比例字段名 r_own_bp / r_direct_bp（r_self / r_self_bp 只作别名）见 BR-CALC-06、C-29。
- 分享中间页的查看者经分享链接下单，佣金归分享者推广收益，查看者没有返利，所以中间页不显示返利。
- 预售订单：下单后的订单预估展示按 BR-FUND-01 的双状态表达，platform_status=DEPOSIT_PAID（rebate_status=ESTIMATED）阶段预估计为 0、不向用户展示金额（BR-FUND-03）；对应规划/04 单一 order_status 的 DEPOSIT_PAID（映射见 BR-FUND-01「与 规划/04 单一 order_status 的映射」）。按 C-01 默认处理，已由负责人确认 2026-09-30。

#### BR-PRICE-07 细则 · 比价预判与下单前返利展示

- 状态：已确认（负责人 2026-11-05 在编排会话里明确确认：下单前返利按接口返回的佣金字段显示实际金额、不估区间，docs/changes/20261105-返利按接口实际金额展示.md）。改状态的依据（README §0.3、§0.5）：规则主体——下单前按接口佣金字段报单一金额——由负责人确认，且不再依赖 06 Q-G2 联盟答复、Q-D2 数据或折算比例；仍依赖平台的只有淘宝比价预判定（取得权限、接口在点击复核时返回比价后佣金时）一支，作为待验证子项登记在 15 §15.2（先例 BR-PRICE-13、BR-PRICE-22），验证前淘宝不取预判（原有的拼多多比价预判一支，负责人 2026-12-09 定 D-33 整支去掉）；订单侧比价识别字段属 BR-CALC-16，仍待 CAP-TB-04。
- 状态变更：2026-11-05 前为待验证（区间下限的折算比例与来源判定依赖 CAP-TB-04、06 Q-G2、Q-D2）。
- 默认值：下单前有返利金额的卡按接口佣金字段报单一金额（rebate_min_fen = rebate_max_fen），不按来源判比价风险、不估区间；no_rebate、amount_unknown、login_required 照 BR-PRICE-08、BR-AI-11 不变；取得淘宝预判权限后按接口返回的比价后佣金报单一金额；拼多多下单前不做比价预判（负责人 2026-12-09；原「拼多多比价预判开关默认关」）
- 决策人：负责人
- 依赖平台能力：淘宝比价预判定权限，以及点击复核时接口是否直接返回比价后的佣金、返回时延（CAP-TB-04，待验证子项）；拼多多比价预判 2026-12-09 去掉，本条不再依赖 CAP-PDD-04 的预判字段（订单侧比价识别随 BR-CALC-16）。下单前单一金额所用佣金字段的口径随 BR-CALC-20（CAP-TB-04、CAP-JD-04、CAP-PDD-04）
- 取代：
  - 本条 2026-11-05 前写法（负责人 2026-11-05 指出「这个是错误的…怎么还打上折扣了 非常不严谨」，作废，docs/changes/20261105-返利按接口实际金额展示.md）：正文「MVP 只对 platform=taobao 展示比价区间……有比价预判定权限时，以 link_log.compare_risk 为准；权限存在但结果尚未返回时，先按无权限规则判定，拿到结果后在 open 响应中更新 rebate_\*。无权限时（M-内测默认）按 entry_source 判定：inputs/parse（粘贴链接或口令）、搜索、Agent 卡（含换一批）判为 price_compare_risk；首页物料流、商品池、淘礼金商品池、分享面板与分享中间页判为 normal；商品详情页和由卡片派生的请求继承来源卡片 link 记录的 entry_source，没有来源卡片（直接打开详情）时判为 price_compare_risk；订阅提醒点击继承创建提醒时来源卡的 entry_source，无法确定时判为 price_compare_risk。……rebate_basis=price_compare_risk 时，rebate_max_fen 按正常佣金率计算，rebate_min_fen 按「正常佣金率 × rebate.taobao.compare_rate_ratio_bp / 10000」计算，显示「预估返 ¥a–¥b」，disclaimer_keys 含 rebate_compare（「以结算为准」）。rebate_min_fen=0 且 rebate_max_fen>0 时仍为 price_compare_risk，显示「预估返 ¥0–¥x」……不得只显示上限，也不得在区间以外另显示一个「保守值」」；细则「来源判定表（无预判定权限）」里的「→ rebate_basis」判定列（parse、search、agent → price_compare_risk；feed、pool、tlj_pool、share → normal；detail、watch 继承来源，无法确定 → price_compare_risk；entry_source 的取值与继承不作废，保留在本细则现行的「entry_source 取值」表里）、区间算例（compare_rate_ratio_bp=5000 →「预估返 ¥1.35–¥2.69 · 以结算为准」）、「compare_rate_ratio_bp 的默认值要等 Q-D2 与 Q-G2，5000 只是占位」「占位值只能在 App 内以区间展示，不得用于运营素材、客服话术或对外宣传」两句，以及 C-22 的「下单前比价展示只按本条的区间」
  - 本条 2026-12-09 前的拼多多写法（负责人 2026-12-09 定 D-33：拼多多比价整支去掉，连同 2026-11-26 确认的「一键比价收藏 + 纯本地冷却提醒」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：正文「拼多多：是否存在比价降佣、怎样预判待 CAP-PDD-04（09 附录 A-14），实测通过并打开开关 rebate.pdd.compare_precheck.enabled（默认关）后，点击复核时预判为比价的按 BR-PRICE-08 的无返利原因处理（细则「拼多多的比价预判」，2026-10-03），实测结论与此不同时按 00 §8 改本条」；细则「拼多多的比价预判」整段（2026-10-03 功能对照 G-09 起，2026-10-05 负责人改定等待建议一项）：「开关 rebate.pdd.compare_precheck.enabled，默认 off。CAP-PDD-04 判为「支持」（预判字段的含义、取数身份与比价单的订单表现都有录制样本）之前不得打开……开关打开后，只在 open 复核时取预判……出卡阶段（搜索、详情、inputs/parse、Agent 检索）不取……取预判的范围：开关打开、平台为拼多多、该 link 的报价快照有返利（rebate_max_fen > 0）的 open……预判为比价：open 的复核结果按无返利处理，响应的 new_rebate_min_fen、new_rebate_max_fen 都为 0，并带 no_rebate_cause=price_compare……客户端据此把卡片换成无返利态，并按 BR-PRICE-13「返利由 >0 变为 0 必须弹窗确认」处理；弹窗与卡片的文案、入口按 BR-PRICE-08 细则「无返利原因」。预判为非比价，或预判取不到（超时、报错、平台未返回该字段）：跳过比价预判分支，open 按既有复核规则继续……取不到时不当作比价、不因此阻断购买，记日志 COMPARE_PRECHECK_FAILED……不展示的内容……：不显示「如果不是比价可返 ¥x」「本应返 ¥x」这类假设金额……淘宝不适用本段……」（其中「平台公开的避免做法」所说的比价说明文章仍从订单侧进入，写法只在 BR-TEXT-03 维护；「下单后以订单为准」仍成立，见下文同名一项；预判取不到时的处理移到 BR-PRICE-13 细则「比价预判的取数身份」⑤，只对淘宝）
  - PRD修订_后端功能规划 §2.3 返利报价口径：「有比价风险的订单按佣金率下限展示，并注明「以结算为准」」
  - 规划/01 E04 F-PROD-05、F-ORD-11：「淘宝有比价降佣风险时按区间或保守值」
  - 规划/06 Q-B1（修订前原文）：「需结合 G1 的联盟答复」（原文旧编号 G1，应为 06 Q-G2）
- 来源：负责人 2026-11-05 原话（docs/changes/20261105-返利按接口实际金额展示.md）；负责人 2026-12-09 定 D-33（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；规划/06 Q-B1；规划/01 E04 F-PROD-05、F-ORD-11；规划/04 §1、§2.3、§3.2、§8.3；PRD修订_后端功能规划 §2.3 比价预判定；规划/06 Q-G2、Q-D2
- 需同步修改的规划文档：4 处（计数仅作记录，落点见 README §0.6）；2026-11-05 改定的落点：规划/01 F-PROD-01、F-PROD-05、F-ORD-11、§4.2 `OrderList` / `OrderDetail`；03 §10.2 `RebateTag`、`ProductCard`、`BuyButton`；04 §3.2 `links`（entry_source 取值指向本细则现行表）、§6.4、§8.3、§10.1；05 CT-26d；06 Q-B1、Q-D2、Q-G2；07 §3；09 2_TB CAP-TB-04、3_JD CAP-JD-02 与 CAP-JD-04、4_PDD CAP-PDD-02、README §6 U-01、U-02、U-04 与 §8；08 BR-AI-04、BR-WATCH-14；10 §0.7、AC-S1-01-TB、AC-S1-01-JD、AC-S1-02-TB、AC-S1-02-JD、AC-S1-29-TB、AC-S1-30-TB、AC-S1-47、AC-S1-72-PDD ⑦、§2.9（行名改为「比价」）、§6.2；design/specs app-product-detail、app-order-detail、app-order-list（已同步 2026-11-05，同日按对抗审查补齐）

**例**（参数同 BR-CALC-20 细则算例，只作示意）：final_price_fen=2990，接口佣金率 2000bp → rebate_min_fen = rebate_max_fen = 269 → 显示「预估返 ¥2.69」，disclaimer_keys 含 rebate_estimate；这张卡来自粘贴、搜索、Agent、首页物料流还是直接打开详情，显示都一样。

**例**（以后取得淘宝比价预判定权限时）：同一商品点击复核，接口返回比价后的佣金率 1000bp → open 的 new_rebate_min_fen = new_rebate_max_fen = 135（同一算法：gross=299、fee=29、N=270、B=270）→ 返利没有归零，按 BR-PRICE-13「其他返利变化只静默更新」把卡片换成「预估返 ¥1.35」，不弹窗、不出区间。

**entry_source 取值**（现行。2026-11-05 起只用于 BR-PRICE-12 的 link 复用与统计，不再参与比价风险判定或任何返利计算，docs/changes/20261105-返利按接口实际金额展示.md；规划/04 §3.2 `links` 的 entry_source 取值指向本表）

| entry_source | 含义 | 继承规则 |
|---|---|---|
| parse | 粘贴链接 / 口令（inputs/parse） | — |
| search | 搜索结果 | — |
| agent | Agent 卡（含换一批） | — |
| feed | 首页物料流 | — |
| pool | 商品池 | — |
| tlj_pool | 淘礼金商品池 | — |
| share | 分享面板与分享中间页 | — |
| detail | 商品详情页 | 由卡片派生的请求（商品详情、换卡等）带 from_link_id，继承来源卡 link 的 entry_source；没有来源卡（直接打开详情）时登记 detail（2026-11-05 代理补全的默认，00 §8 第 ① 类） |
| watch | 订阅提醒点击 | 继承创建提醒时来源卡的 entry_source；来源无法确定时登记 watch（2026-11-05 代理补全的默认，00 §8 第 ① 类） |

- entry_source 在登记 link 时写入 links 表。取值与继承沿用 2026-11-05 前的来源判定表，作废的只是其中「→ rebate_basis」那一列（见「取代」）；旧表在 detail、watch 无来源时只给了 rebate_basis，上表两个缺省值是这次补的。
- 下单后以订单为准：订单是否比价按联盟订单接口字段识别（orders.is_price_compare，字段与取值以 09 CAP-TB-04、CAP-PDD-04 实测登记为准，未核实前不置位），识别到的订单在订单列表与订单详情显示「比价订单」标识，金额按接口返回的实际佣金（BR-CALC-16、BR-TEXT-03）。下单前的金额不承诺订单侧金额（BR-PRICE-06）。
- 与 BR-CALC-16 的分工：本条只管下单前展示（含点击复核时的比价预判）；订单侧识别、标识、计算与三处一致只在 BR-CALC-16。C-22（2026-09-30「下单前比价展示只按本条的区间」）已被负责人 2026-11-05 决定取代（14 §14.3 C-22）。
- 文案：下单前只用「预估返 ¥x」与 rebate_estimate；rebate_compare「以结算为准」不再下发，键保留不删（BR-PRICE-17）。06 Q-D2、Q-G2 不再挡下单前展示，只服务订单侧比价识别与收入估算。
- 冲突裁决（2026-11-05 前，已作废）：后端规划写「按佣金率下限展示」，规划/06 Q-B1 写「有风险时展示区间」，规划/01 写「区间或保守值」，曾按规划/ 优先采用区间；负责人 2026-11-05 改为按接口实际金额显示单一金额，三种写法都不再采用。

**拼多多的比价预判**（2026-10-03 功能对照 G-09 起；负责人 2026-12-09 定 D-33 整支去掉，原文见本条细则「取代」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）

- 拼多多下单前不做比价预判：出卡与 open 都不取预判，拼多多卡与 open 的 rebate_basis、rebate_\* 按既有报价规则确定（返利上限为 0 即 no_rebate、拼多多直链的 amount_unknown，BR-PRICE-08；游客卡的 login_required，BR-AI-11；其余为 normal 单值），open 不带 no_rebate_cause。开关 rebate.pdd.compare_precheck.enabled 作废、键名不复用。
- 比价只在订单侧按 BR-CALC-16 标注：识别到的订单显示「比价订单」标识，金额按接口返回的实际佣金；订单侧的比价说明入口与文章（可以转述平台官方公开的避免做法，负责人 2026-10-05）只在 BR-TEXT-03 维护。
- 一起去掉的：比价无返利弹窗、原因行与【看看相似商品】（BR-PRICE-08 细则「无返利原因」），以及负责人 2026-11-26 确认的「一键比价收藏 + 纯本地冷却提醒」。
- 以后 CAP-PDD-04 实测通过（预判字段的含义、取数身份与比价单的订单表现都有录制样本）、要重新启用时，先按 00 §8 改本条；命中比价时也按 BR-PRICE-13 返利为 0 的写法照常外跳，不再出比价弹窗（负责人 2026-12-09）。
- 已知风险：不做预判以后，比价商品下单前照常显示「预估返 ¥x」，订单回来才标比价、返利可能大幅降低；09 里「比价单佣金为 0」仍是二手说法，未经官方或实测证实，不作为事实。

#### BR-PRICE-08 细则 · 无返利与淘礼金返利展示

- 状态：默认假设
- 默认值：检索场景（搜索、首页物料流、热销榜、Agent 检索）过滤无返利商品（规划/01 已定；热销榜 2026-11-05 补入，依负责人 2026-11-05 r11）并最多补拉 1 页，热销榜名次沿用频道原位次、被过滤的名次空缺（代理补全的默认）；主动粘贴、深链等入口取到无返利只提示「这件商品暂无返利」、不出卡，收藏夹不出卡（负责人 2026-11-05；原「主动粘贴的场景出卡并标「暂无返利」」作废），联盟查不到的收藏同样不出卡，收藏夹只给一句「暂时看不到」汇总提示与【清除】、清除前先确认（负责人 2026-12-09 定 D-32 选 A；原「只给汇总提示与【清除】（代理补全的默认）」）；点购买复核时返利为 0 照常外跳、不换卡（BR-PRICE-13，2026-12-09）；外部链接识别、深链与链接直达详情时联盟答不可推广（BR-PROD-05 ④）同样只提示「这件商品暂无返利」，外部链接来的卡与从外部链接进入的详情点购买时 30148 不外跳、只给【搜相似商品】（负责人 2026-12-09 补充逻辑；排法是代理默认），自家商品流收到 30148 排法同已下架、提示句是这一句（D-36 选 A，负责人 2026-12-17 定）；一次复制几条时不出卡的每件各出一行（代理默认，请负责人过目）；无返利购买跳无推广参数商品页；淘礼金不从券后价扣减
- 决策人：负责人
- 依赖平台能力：三平台由 product_key 生成无推广参数商品页 URL 的方式（待实测）；联盟查不到的收藏怎么判（不存在、已下架、不可推广）随 BR-PROD-05 各平台归类（CAP-TB-02、CAP-JD-02、CAP-PDD-02，2026-12-09）；联盟答不可推广在识别、详情、转链时各怎么报（BR-PROD-05 ④ 的条件全部只有文档依据，待 CAP-TB-01、CAP-TB-02、CAP-JD-01、CAP-JD-02、CAP-PDD-01、CAP-PDD-02 录样），淘宝点购买时百川遇到非淘客商品的表现（真机录样，09 登记在 CAP-TB-11 未知项），拼多多直链开关打开前的非多多进宝商品录样（CAP-PDD-01）（2026-12-09）；原「无返利原因 price_compare 依赖拼多多比价预判（CAP-PDD-04），相似推荐频道待 CAP-PDD-10（2026-10-03）」随比价一起去掉（2026-12-09）
- 取代：
  - PRD v2.1 §10.7 过滤：「无佣金商品不展示（或单独标「无返利」，放在最后）」
  - 本条 2026-11-05 前写法：「用户主动粘贴或分享的链接和口令（inputs/parse、rebate_quote）即使无返利也照常出卡：显示「暂无返利」，按钮为「去购买（无返利）」，并另给【搜相似商品】」（负责人 2026-11-05：无返利商品不出现在 App）
  - 本条 2026-11-05 回写当天的收藏夹写法：「收藏夹里取到无返利的商品按 01 F-PROD-12 ④「已失效」的写法显示（只有标题与图、置灰、可删除），标签用同一提示，点开只提示、不进详情」（同日审查后改为不出卡、只给汇总提示与【清除】，与负责人「无返利的商品不会出现在 APP 上」一致）
  - 本条 2026-12-09 前写法（负责人 2026-12-08 在 App 界面改进稿「商品卡」画板上批注去掉「无返利」「已失效」「点购买时才发现下架」几种卡，2026-12-09 确认 D-30～D-35，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：
    - 正文「点击时才变成无返利的卡（BR-PRICE-13 返利归零、BR-PRICE-14 券失效且返利归零、细则「无返利原因」）照旧显示无返利态与「去购买（无返利）」」，细则「无返利不出卡」里同义的「点击时才变成无返利的卡、50303 与授权失败的无返利购买、拼多多比价预判（下文「无返利原因」）不在此列，照旧」（D-30 正常跳转）；
    - 收藏夹：正文「只在列表顶部出一条汇总提示「有 N 件收藏的商品暂无返利」（BR-TEXT-14 表 C `favorites.no_rebate.notice`）与【清除】」，场景表同行，细则「无返利不出卡」里的「【清除】（`favorites.no_rebate.clear`：删除这些收藏记录，与管理态多选删除同一接口，不另弹确认……）」与「已失效（下架或不可推广）的商品仍按 01 F-PROD-12 ④ 置灰标「已失效」，不受本条影响」（D-32 选 A）；
    - 正文「无返利原因（2026-10-03）：rebate_basis=no_rebate 的卡，以及复核结果为无返利（new_rebate_max_fen = 0）的 open 响应，可带 no_rebate_cause，目前只有一个取值 price_compare……带该值时提示文案与【看看相似商品】入口按细则「无返利原因」」；场景表「拼多多商品，点击复核时预判为比价（rebate.pdd.compare_precheck.enabled 开，BR-PRICE-07 细则）｜no_rebate（no_rebate_cause=price_compare）｜弹窗说明这次被判为比价、没有返利；卡片换成无返利态并显示原因……｜【看看相似商品】→ 搜索页；【仍去购买（无返利）】→ 转链结果」一行；细则「无返利原因」整节：「字段：product_card 与 open 响应的 no_rebate_cause，可空，目前只有取值 price_compare……触发：只有 BR-PRICE-07 细则「拼多多的比价预判」一种情形……展示：弹窗用 no_rebate.price_compare.confirm，代替 BR-PRICE-13 的……，按钮【看看相似商品】【仍去购买（无返利）】，可关闭；弹窗另有文字入口「查看说明」（no_rebate.price_compare.help）……用户关闭或选相似商品后，卡片按 open 响应替换为无返利态，原因行显示 no_rebate.price_compare，并保留文字入口【看看相似商品】……【看看相似商品】：进入搜索页，平台同原商品，搜索词取这张卡的标题……【仍去购买（无返利）】：目标按本条正文……「收藏并稍后提醒」（2026-11-26……）：收藏能力上线（M-公开）后，弹窗在「查看说明」旁另加一个文字入口（`pdd.compare_reminder.btn`）……点击后收藏该商品、安排本机提醒并关闭弹窗……「比价」二字只允许出现在 BR-TEXT-13 allow_keys 所列的键里……」（D-33）；
    - 细则「搜相似商品」第 2 种「识别结果为「商品已下架」」时的灰卡、第 3 种「点购买时 open 复核为下架（30141）而置灰的卡片与商品详情购买区」，「按钮」一项里第 2、3 种照定稿 `ProductOffShelf-v3` 的写法（「商品详情购买区与列表卡标「商品已下架」，原购买按钮的位置换成【搜相似商品】，不再留一个不可点的购买按钮；【搜相似商品】不随卡片置灰；详情底栏的【问问 AI】【收藏】照常……下架卡的主体仍可点，进入的是下架态的商品详情」，负责人 2026-10-21 定「做轻」、2026-12-06 确认照定稿），以及例「首页商品卡点购买时商品已下架 → 30141，卡片置灰「商品已下架」，原购买按钮的位置换成【搜相似商品】，卡上只剩这一个按钮」（D-31 与 12-08 批注）。
- 来源：规划/01 §5 J1 步骤 2、J3 步骤 2、E05 F-HOME-03；PRD v2.1 §10.7；PRD修订_后端功能规划 §2.4 无返利态、§2.6 活动单；PRD修订_双品牌与Agent找货 §3.6、§3.6.1；参考_花卷云功能查漏底稿 §5、§16 #25；docs/changes/20261001-拍板第二批.md（TRADE-08）；docs/changes/20261105-商品详情v3定稿.md（无返利不出卡）；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`（D-30～D-33、D-35）；`docs/changes/20261209-粘贴外部链接转链失败提示没有返利.md`（同日负责人补充逻辑：外部链接转链失败要提示没有返利）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

| 场景 | rebate_basis | 展示 | 按钮 |
|---|---|---|---|
| 搜索、首页物料流、热销榜或 Agent 结果中佣金为 0 | — | 过滤掉，不出卡；热销榜被过滤的名次空缺，其余沿用频道原位次（2026-11-05） | — |
| 粘贴链接或口令、深链与链接直达取到佣金为 0（有券无券一样，2026-11-05 起），或联盟答不可推广（BR-PROD-05 ④，2026-12-09） | no_rebate | 不出商品卡与详情，只提示「这件商品暂无返利」，不显示价格（原「券后 ¥29.9 · 暂无返利」卡作废） | 无购买按钮；提示旁【搜相似商品】，取不到标题时换【用商品名搜索】（2026-12-09 代理默认，请负责人过目） |
| 外部链接来的卡或从外部链接进入的详情点购买，京东、拼多多转链时联盟答不在推广（30148，2026-12-09；淘宝只可能来自复核价格时的详情查询） | （卡片收起） | 不外跳；只出「这件商品暂无返利」，排法见细则「搜相似商品」第 5 种 | 【搜相似商品】，取不到标题时换【用商品名搜索】（2026-12-09 代理默认，请负责人过目）；不给【仍去购买（无返利）】 |
| 自家商品流（搜索、首页、热销榜、收藏夹、AI 检索结果）点购买收到 30148（2026-12-09） | （D-36 选 A，负责人 2026-12-17 定） | 排法同 30141（细则「搜相似商品」第 3 种），提示句换成「这件商品暂无返利」 | 同 30141 |
| 收藏夹取到佣金为 0（2026-11-05 起），或联盟查不到（invalid=true，2026-12-09 起） | no_rebate；查不到的为 invalid=true | 不出这条的卡（不显示标题、图与价格），列表顶部汇总提示「有 N 件收藏的商品暂时看不到」（2026-12-09 起，原「……暂无返利」） | 无购买按钮，不给【搜相似商品】；【清除】先确认，再删除这些收藏记录 |
| 有返利的卡点购买，复核或转链失败（50303，BR-PRICE-13；原行「粘贴链接，转链失败」随无返利不出卡改写；联盟答不在推广的不在此列，见本表 30148 两行） | （卡片不变） | 「稍后再试」与次按钮 | 【仍去购买（无返利）】→ 转链成功用转链结果，转链也失败（含联盟答不在推广）用无推广参数商品页 |
| 有返利的卡点购买，复核时返利为 0（2026-12-09 起，BR-PRICE-13） | （卡片不收；返利一格怎么显示见 BR-PRICE-13 正文 ①，代理默认） | 不弹窗、不提示、不写无返利，照常外跳 | 原购买按钮照常 → 转链结果 |
| 粘贴拼多多合法链接，拿不到商品信息，pdd.direct_convert.enabled 开 | amount_unknown | 可返利，金额以订单为准（不显示价格） | 购买可返利（2026-11-05 起，原「去购买」）→ open 直链转链（带用户参数） |
| 我方淘礼金池，tlj.amount_fen=500，不叠加返利（D7 后续接入，首版不出现） | no_rebate | 券后 ¥29.9 · 淘礼金商品不叠加返利；淘礼金标签与说明按 BR-TEXT-15 判定 1 | cta=claim_tlj\*，按钮文案按 BR-TEXT-15 判定 1 |
| C 类素材 | normal | 券后 ¥29.9 · 预估返 ¥2.69；淘礼金说明按 BR-TEXT-15（验证前判定 3′，验证后判定 3） | 按 BR-TEXT-15 |

- 我方淘礼金池卡片的标签、按钮与说明文案见 BR-TEXT-15 判定 1；本条只定 tlj 字段（tlj.amount_fen、tlj.remain、tlj_kind）、rebate_basis 与 cta 类型（G-17）。
- **分页例**：page_size=20，上游第 1 页过滤掉 6 个 → 补拉上游第 2 页，过滤后补足 20 个返回，游标记为上游第 3 页；补拉后仍只有 17 个 → 返回 17 个。
- 查券三态（有券有返、无券有返、无返利）与本表一致。
- quoteRebate 结果为 0 但 gross > 0 时（金额太小被 floor 截掉），同样判为 no_rebate。
- amount_unknown（拍板第二批 TRADE-08）只用于上表拼多多直链一种情形，判定条件三项缺一不可：合法拼多多商品链接或进宝长短链；联盟拿不到商品信息；pdd.direct_convert.enabled 打开。它不进检索结果（搜索、首页物料流、Agent 检索都有商品信息），不进三态（BR-PRICE-21），订单入库后按订单佣金正常分账。
- 残缺卡不出（负责人 2026-12-04 定，`docs/changes/20261206-App界面二次改进稿回写.md`，改进稿「发现的不一致」X-13）：网格形态的商品卡（首页两列）遇到价格取不到、拿不到返利金额（上一项 amount_unknown 这一类），或标题和主图同时缺失时，直接过滤隐藏，不展示残缺卡，也不补降级卡。「拿不到返利金额也不出卡」只限网格形态：列表卡照上表拼多多直链一行，仍显示「可返利，金额以订单为准」与按钮「购买可返利」。价格取不到在检索类场景本来就不出卡（BR-PRICE-01）。标题和主图同时缺失的卡在列表形态同样不出；粘贴链接识别出来的正好是这样一张卡时，不出卡，按识别不到商品处理，沿用 08 已有的提示（拼多多直链为 BR-TEXT-14 表 C `pdd.parse_failed` 与【用商品名搜索】），不新写文案。
- 规划/01 J1 授权失败时的【仍去购买（无返利）】与本条目标一致。
- 无返利不出卡（负责人 2026-11-05：「无返利的商品不会出现在 APP 上，因为 API 都不会返回相关字段」；以下各入口的处理是代理补全的默认）：服务端照常返回识别或详情结果（rebate_basis=no_rebate，供提示、【搜相似商品】取标题与统计），客户端不渲染商品卡与购买按钮——识别结果（剪贴板自动识别与手动粘贴、搜索框输入链接或口令、Agent 对粘贴链接的查返利）只出提示「这件商品暂无返利」与【搜相似商品】；深链或链接直达打开的商品详情页显示同一提示与【搜相似商品】，不显示价格、券与购买区。联盟用报错或空结果表示这件商品不可推广时（BR-PROD-05 细则「结果分类」④，2026-12-09），用户看到的与 no_rebate 相同：服务端同样返回 rebate_basis=no_rebate，标题取不到可以为空（派生不出 product_key 时的形状由契约线定，可以返回 30148；客户端在识别与进详情时收到 30148 也按本项显示），取不到标题时【搜相似商品】换成【用商品名搜索】（细则「搜相似商品」的「按钮」）；客户端在本次运行里记下这件商品，再粘贴同一件还是这一句（代理默认，同 BR-PRICE-14 细则「这次使用里不再出现这件商品」）。我方权限或口径不够（BR-PROD-05 细则「各平台报错的归类」）不是商品没有返利，不按本项，照 30132 或平台级降级。一次复制几条链接（剪贴板识别半屏的多件情形，AgentChat 一次粘贴几条同理；2026-12-09 代理默认，请负责人过目，改进稿 X-31 改为「已出默认，待过目」）：有返利的照常出卡；没有返利（含不可推广）、已下架，以及所在平台处在「暂不支持返利」降级（BR-ID-16 细则，D-35 d）的那几件不出卡，各出一行，复用原句（`no_rebate.notice`「这件商品暂无返利」、表 A 30141「商品已下架」、表 C `platform_no_rebate`「{platform_name}暂不支持返利」，不新写字），按钮同单件规则（前两种是【搜相似商品】，取不到标题时换【用商品名搜索】；平台暂不支持返利那一行不带按钮）；识别不了（30132，含我方权限或口径不够）、拼多多链接解不开（表 C `pdd.parse_failed`）、暂时故障（表 C `state.timeout`）的那几件同样各出一行、复用原句，按钮同单件规则（同一默认）；为分清是哪一件，这一行可以带取得到的商品标题——单件时不显示标题，这是明写的例外；半屏标题里的件数（表 C `clipboard.sheet.title_multi` 的 {count}；AgentChat 一次粘贴几条时来源行同用这一句、同样算，同一默认）按本机提取出的商品链接条数算，店铺、会场等本机就过滤掉的不算，点购买时收起一张后件数不变、只少一张卡。收藏夹不出无返利商品的卡（不显示标题、图、价格与购买按钮；负责人 r11）；联盟查不到的收藏（`GET /v1/me/favorites` 的 `invalid=true`：不存在、已下架或不可推广）同样不出卡（负责人 2026-12-09 定 D-32 选 A，取代 01 F-PROD-12 ④ 置灰标「已失效」）。两类合在一起只出一条不说原因的汇总提示：列表顶部「有 N 件收藏的商品暂时看不到」（BR-TEXT-14 表 C `favorites.unavailable.notice`，2026-12-09 新增，替换原「有 N 件收藏的商品暂无返利」`favorites.no_rebate.notice`；N 为已加载各页里取到 no_rebate 或 invalid=true 的条数，翻页时累加，为 0 时不显示）与【清除】（`favorites.no_rebate.clear`；删除这些收藏记录，与管理态多选删除同一接口；清除前先弹确认，确认后再删，删除后提示 `favorite.removed`；确认框文案见 BR-TEXT-14 表 C），不给【搜相似商品】；不自动删除（同 01 F-PROD-12 ④），这些商品以后取卡时恢复有返利、查得到就照常出卡；某页去掉这两类后没有可显示的卡时接着取下一页；收藏全是这两类时只出这条提示与【清除】、不出空态，清除后没有收藏才出空态；「从收藏夹选」（01 F-SHARE-11 ③）同样不列这些商品，还有可选商品时不出提示；去掉这些商品后没有可选商品、但收藏不为空时，不用 `share_hub.favorites_empty`，只在顶部显示同一句汇总提示（不带【清除】，清理回收藏夹做）；只有收藏本身为空时才用 `share_hub.favorites_empty`（收尾审查后补，代理补全的默认）（2026-11-05 回写当天原写「按 01 F-PROD-12 ④「已失效」的写法显示（只有标题与图、置灰、可删除），标签用同一提示，点开只提示、不进详情」，同日审查后改；2026-12-09 前的「暂无返利」汇总句、【清除】不弹确认与查不到时置灰「已失效」见「取代」）。50303 与授权失败的无返利购买不在此列，照旧；点购买复核时返利为 0 按 BR-PRICE-13 照常外跳、不换卡（2026-12-09，原写见「取代」）；amount_unknown 与 login_required 不受影响。素材淘礼金首版按 unknown 处理（BR-TEXT-15 判定 3′、4）：有返利照常出卡，无返利按本条不出卡、只提示，不提淘礼金；判定 1、2、3、5 与判定 4 的 C 类部分随 D7 后续接入启用（判定 3 的按钮与说明句已与 3′ 同步改写；原写「淘礼金卡（D7 后续接入）接入时另定」）；正文与场景表的淘礼金池写法同此。
- 淘礼金的领取资格、发放规则：淘礼金主题（BR-TLJ）建立前以规划/01 E08 为准，Agent 场景见 BR-AI；我方淘礼金订单的返利计算见 BR-CALC-19。
- 查返利三态的推导与「带返利展示必须经转链」见 BR-PRICE-21。

**无返利原因**（2026-10-03，功能对照 G-09；负责人 2026-12-09 定 D-33 随拼多多比价整支去掉，本节作废，原文见本条细则「取代」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）

- 字段 no_rebate_cause 保留兼容、不再下发（product_card 与 open 响应都不带）。它与 open 请求体里的 no_rebate_reason（用户为什么选了无返利购买，BR-ID-18）不是同一个字段，后者不受影响。
- 比价无返利弹窗、原因行、【看看相似商品】与「收藏并稍后提醒」都不再出现，对应文案键保留不用、键名不复用（BR-TEXT-14 表 C）。点购买复核时返利为 0（含以后拼多多比价预判命中）按 BR-PRICE-13 照常外跳。
- 订单侧的「比价订单」标识与比价说明入口照旧（BR-CALC-16、BR-TEXT-03）。

**搜相似商品**（负责人 2026-10-21 在对话中确认，docs/changes/20261021-首页弹窗动效与搜相似商品.md §1：识别结果为「暂无返利」或「商品已下架」时加【搜相似商品】，用该商品标题在凑狸搜索、列出有返利的同类商品，不是严格同款；去购买时下架的卡片同样加。下列出现位置的划分、按钮主次与平台 Tab 是代理补全的默认）

- 出现位置：
  1. 识别结果为无返利（含联盟答不可推广，BR-PROD-05 细则「结果分类」④，2026-12-09）：2026-11-05 起不出卡，只提示「这件商品暂无返利」（本条正文），【搜相似商品】放在提示旁（代理补全的默认）——剪贴板自动识别与手动粘贴、对话页内的剪贴板查返利（01 F-CLIP-04）、Agent 对用户粘贴的链接或口令的查返利（含素材淘礼金按 unknown 处理且无返利，BR-TEXT-15 判定 4），以及搜索框输入链接或口令直达、深链打开的商品详情（01 F-PROD-02）；收藏夹里的无返利与查不到的商品不出卡，只有「暂时看不到」汇总提示与【清除】，不给本按钮（细则「无返利不出卡」；2026-12-09 起含查不到的，D-32）。原写「识别结果卡显示「暂无返利」：即本条正文「用户主动粘贴或分享的链接和口令照常出卡」的那一类」。
  2. 识别时就已下架（粘贴、深链或直接打开详情时；BR-ID-16 细则所列「商品失效」结果里联盟明确返回下架的那一种，同 BR-PROD-05 细则结果分类 ①——只在联盟用单义信号确认下架时出现，眼下三家都拿不到单义信号，实际很少出现，「已下架或非淘客」分不开的按第 1 种「暂无返利」，2026-12-09；引用失效 30143「商品信息已失效，请重新搜索」不在此列）：不出灰卡与灰色详情，只出一句「商品已下架」与本按钮，排法同第 1 种「这件商品暂无返利」那一屏；取不到标题时按钮换成【用商品名搜索】（负责人 2026-12-09 定 D-31，取代 2026-10-21、2026-12-06 的灰卡写法）。
  3. 点购买时 open 复核为下架（30141，BR-PRICE-14；2026-12-09 起不画下架卡）：列表卡收起后顶部轻提示上的文字按钮；商品详情里放在原购买按钮的位置（标题下面那一句提示配它）；Agent 场景在对话末尾追加的提示上，与「换一批」并列（用户自己粘贴进对话的查返利卡只带本按钮，不带「换一批」）。搜索、首页、热销榜、收藏夹、详情、识别、Agent 各场景通用。
  4. 京东转链返回 30121（该链接暂不支持转链，权限不足）：不再给【仍去购买（无返利）】，改给本按钮（负责人 2026-12-09 定 D-35 c），各宿主的排法与第 3 种完全一样，只是提示句换成表 A 30121 那一句（列表卡收起、顶部轻提示；详情只留标题与那一句；剪贴板识别半屏同 30141；Agent 场景历史卡不改，在对话末尾追加的提示上与「换一批」并列，用户粘贴进对话的查返利卡只带本按钮）。30121 是我方转不了链、拿不到带用户归因的链接，所以不跳转；话术与动作在 BR-TEXT-14 表 A 30121 行。
  5. 点购买时联盟答这件商品不可推广，open 返回 30148（新增，BR-PROD-05 细则「结果分类」④；负责人 2026-12-09 补充逻辑：从淘宝、京东复制没有返利的链接，转链失败要提示没有返利；各宿主的排法是代理默认）：只限外部链接来的卡与从外部链接进入的详情——剪贴板识别半屏的卡、AgentChat 里用户粘贴的查返利卡（01 F-CLIP-04；两者都含拼多多直链 amount_unknown 卡，见本条正文拼多多直链一段，代理默认，请负责人过目）、从粘贴、搜索框输入链接或口令、深链与链接直达进入的商品详情。只在京东、拼多多服务端转链时出现；淘宝点购买由百川客户端转链、服务端不调联盟，30148 对淘宝只可能来自复核价格时的详情查询（百川遇到非淘客商品的表现待真机录样，09 登记在 CAP-TB-11 未知项）。不外跳，不给【仍去购买（无返利）】，排法与第 4 种完全一样，只是提示句换成「这件商品暂无返利」（BR-TEXT-14 表 A 30148，与表 C `no_rebate.notice` 同一句）：剪贴板识别半屏只有这一张卡时整块换成这一句与本按钮，有多张时只收起这一张（件数不变，细则「无返利不出卡」）；详情只留标题与这一句，本按钮在原购买按钮的位置；AgentChat 里用户粘贴的查返利卡，历史卡不改，在对话末尾追加这一句，只带本按钮。以 no_rebate 身份发起的 open（用户点了【仍去购买（无返利）】）遇到不推广不回 30148，按本条正文跳不带推广参数的商品页。自家商品流（搜索结果、首页、热销榜、收藏夹、AI 检索结果）点购买时收到 30148（D-36 选 A，负责人 2026-12-17 定，14 §14.10）：和第 3 种（已下架）同一种排法（不跳转、列表卡收起、顶部轻提示「这件商品暂无返利」带本按钮，详情只留标题与这一句，Agent 检索结果在对话末尾追加这一句并带「换一批」与本按钮），同时把这件商品标给运营复核（BR-PROD-08），商品池不再推它；同样不给【仍去购买（无返利）】。D-30（转链成功、返利算出来是 0 → 照常外跳）不变，也不对外部链接例外。
  - 不出现：淘礼金卡的「淘礼金商品不叠加返利」；搜索、首页物料流与 Agent 检索的结果（本就过滤无返利、不出下架商品）。原列的「比价无返利（已有【看看相似商品】）」随拼多多比价 2026-12-09 去掉。
  - 客户端按已有字段与错误码判断，不新增字段：`availability=off_shelf`（点购买时为 open 返回 30141）→ 第 2、3 种；京东转链返回 30121 → 第 4 种；`rebate_basis=no_rebate`、不带 `tlj` → 第 1 种（`no_rebate_cause` 2026-12-09 起不再下发，原写「`no_rebate_cause` 为空」）；30148（2026-12-09 新增的码，不是新字段）：识别时、进详情时收到 → 第 1 种，点购买时 open 返回 → 第 5 种（外部链接来的卡与从外部链接进入的详情；自家商品流同第 3 种、提示句换成「这件商品暂无返利」，D-36）。
- 按钮：文案键 `btn.search_similar`（BR-TEXT-14 表 C）。第 1、2 种是提示旁唯一的按钮（2026-11-05 起没有【去购买（无返利）】；原写「作为次按钮，与【去购买（无返利）】并列」）；第 1、2 种取不到标题时都换成【用商品名搜索】（第 2 种是 D-31；第 1 种 2026-12-09 照同一写法补，代理默认，请负责人过目：联盟答不可推广时常常拿不到标题，比如淘宝 10000 按文档不给商品 ID 和链接；原写只有「第 2 种取不到标题时换成【用商品名搜索】」）。第 3 种不画下架卡（负责人 2026-12-08 批注「联盟也不会返回这种架的商品。不要这个状态」、2026-12-09 确认）：列表卡收起，本按钮在顶部轻提示上；商品详情保留标题（次要色）与标题下面一句「商品已下架」，本按钮放在原购买按钮的位置（底栏），返回与底栏【问问 AI】照常，不显示图、价格、券、购买按钮与【收藏】；Agent 场景历史卡不改，在对话末尾追加的提示上带「换一批」与本按钮；用户自己粘贴进对话的查返利卡（01 F-CLIP-04）点购买时下架，追加的提示只带本按钮、不带「换一批」（「换一批」只在 AI 检索结果上，照改进稿画板）；详情的排法只写在这里，BR-PRICE-14 正文与细则「点购买时下架怎么显示」只摘要并指向这里（2026-12-09 复核后照改进稿画板改正：原写「标题下面一句「商品已下架」与本按钮」，按钮实际在原购买按钮的位置）。第 4 种（京东 30121）与第 3 种完全一样，提示句换成表 A 30121 那一句：列表轻提示、详情、剪贴板识别半屏上本按钮是唯一的按钮；Agent 场景在对话末尾追加的提示上与「换一批」并列，用户粘贴进对话的查返利卡只带本按钮（复核后照改进稿画板改正：原写「第 4 种是 30121 那句提示上唯一的按钮，位置同第 3 种」，漏了 Agent 场景的「换一批」）。第 5 种（30148，2026-12-09）与第 4 种完全一样，提示句换成「这件商品暂无返利」；取不到标题时按钮换成【用商品名搜索】，与第 1 种同一写法（多见于拼多多直链 amount_unknown 卡；代理默认，请负责人过目，2026-12-09）；它只用在外部链接来的卡与从外部链接进入的详情上，所以 Agent 场景只有用户粘贴的查返利卡这一种，只带本按钮、不带「换一批」；自家商品流同第 3 种、提示句换成「这件商品暂无返利」（D-36）。原写「第 2、3 种照定稿 `ProductOffShelf-v3`……」（2026-12-06）与更早的「第 2、3 种购买按钮不可点，【搜相似商品】是卡上唯一可点的按钮，不随卡片置灰」都作废（见本条细则「取代」）。
- 点击后：打开搜索页（`Search`，入口 in_app），搜索词取该商品的标题（第 1、2 种没有卡片，取识别或详情结果里的标题；客户端不改写）；第 1、2、5 种取不到标题时按钮文字换成【用商品名搜索】（第 2 种 D-31，第 1、5 种 2026-12-09 补，代理默认，请负责人过目），点后搜索框按 30132 的规则（BR-TEXT-14 表 A 30132）从用户粘贴的口令「」内或首行预填，还取不到就留空，深链、直接打开详情没有用户粘贴的原文，留空（照改进稿画板；复核后改，第 3 批起草稿曾写第 2 种也「搜索框留空」）；其余几种取不到标题时搜索框留空；平台 Tab 选原商品的平台；该平台不在搜索 Tab 里时（搜索开关关闭，BR-PROD-10 细则「按平台的搜索开关」）用搜索页的默认 Tab；结果里去掉 product_key 与原商品相同的那一张（客户端过滤）。搜索结果照常按本条过滤无返利商品，所以列出的都是有返利的；不承诺其中任何一件是同款，点购买时仍逐个复核（BR-PRICE-13）。
- 不是同款：只按标题检索，不判定同款，卡片与搜索页不写「同款」「更便宜」；严格的跨平台同款 `find_same_item` 与截图找同款仍为 P1（BR-PROD-09，01 F-AGENT-18 不变）。
- 不动原卡：点【搜相似商品】不发 open、不登记 link、不记 `link_jump`；第 1、2 种没有原卡，回来仍是那条提示；第 3、4、5 种的列表卡已收起，回来也不恢复（2026-11-05；2026-12-09 补第 2、3、4 种，同日补第 5 种；原写「回到原卡后原按钮照常可用（第 1 种的【去购买（无返利）】）」）。
- 例（2026-11-05 起）：复制一条佣金为 0 的淘宝链接切回 App → 不弹商品卡，只提示「这件商品暂无返利」，旁边【搜相似商品】；点后者 → 搜索页选中淘宝 Tab、搜索框是这件商品的标题，结果都是有返利的商品，不含原商品。（原例弹卡「券后 ¥29.9 · 暂无返利」与【去购买（无返利）】作废）
- 例：首页商品卡点购买时商品已下架 → 30141，不外跳；这张卡收起、后面的卡补上来，顶部轻提示「商品已下架」带【搜相似商品】（2026-12-09 按上文「按钮」改写；2026-12-06 的例「卡片置灰「商品已下架」，原购买按钮的位置换成【搜相似商品】，卡上只剩这一个按钮」作废）。
- 例（2026-12-09，负责人补充逻辑；排法是代理默认）：在京东复制一条不在推广的商品链接，切回凑狸 → 我方有 sceneId=2 权限时，识别查这个 SKU 返回空（BR-PROD-05 ④；按文档推断，待录样；没有这项权限时属我方权限不够，照 30132）→ 不弹卡，只提示「这件商品暂无返利」，取不到标题，旁边是【用商品名搜索】（按 30132 的规则从口令「」里或首行预填）。剪贴板里一张有返利的拼多多卡，点购买时联盟答不在推广 → open 返回 30148 → 不外跳，半屏整块换成「这件商品暂无返利」与【搜相似商品】，没有【仍去购买（无返利）】。淘宝数字 ID 链接查详情回 50001 → 属我方口径问题，照 30132「这个链接或口令暂时识别不了」与【用商品名搜索】，不说没有返利。

#### BR-PRICE-09 细则 · 预估返后价

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2；2026-11-05 负责人定界面不展示，docs/changes/20261105-商品详情v3定稿.md）
- 默认值：2026-11-05 起界面不展示；字段仍取 rebate_min_fen 计算、照常下发。原默认「显示，取 rebate_min_fen 计算，尽量避免向用户多承诺；不保证实际返后价；必须附结算说明」只在负责人决定恢复展示时适用
- 决策人：负责人 + 法务
- 依赖平台能力：无
- 取代：
  - 规划/00 §2：「「返利后到手价透明」，没有给出公式」
  - 本条 2026-11-05 前写法：「只有 rebate_basis ≠ no_rebate 且 rebate_min_fen > 0 时才显示，文案为「预估返后 ¥x」」（负责人 2026-11-05：「这个不需要展示」；商品详情、列表卡、AI 卡都不展示）
- 来源：规划/00 §2；规划/01 §1 一句话；规划/04 §8.3（缺少这个字段）；PRD评审_v2 §差异化
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- （作废，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md：下单前不再出比价区间）原例「final_price_fen=2990，rebate 135–269（比价风险）→ est_net_price_fen=2855」与「price_compare_risk，rebate 0–5 → rebate_min=0 → 不显示这一行」不再出现；下单前返利是单一金额，按下面两例。
- **例**：rebate_basis=normal，rebate=269 → est_net=2721（接口字段；2026-11-05 起界面不显示「预估返后 ¥27.21」）。
- **例**：no_rebate → 界面不显示（2026-11-05 起任何情况都不显示）。
- 取 rebate_min_fen 的理由：尽量避免向用户多承诺（2026-11-05 起下单前 rebate_min_fen = rebate_max_fen，即按接口金额的单一值）。实际结算返利仍可能低于预估（订单被平台判为比价订单而降佣、被其他推广者归属、退款维权、结算规则版本不同），所以不作任何保证。
- 这原是规划/00 差异化卖点「返利后到手价透明」在界面上的落地；2026-11-05 起界面分开显示券后价与「预估返」金额，不再显示合并后的数（负责人 2026-11-05）。规划/04 §8.3 已有 est_net_price_fen（契约里是必需字段，保留兼容；原写「规划/04 目前没有这个字段」已过时）。

#### BR-PRICE-10 细则 · 素材参考价

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-18：按当前默认上线，法务意见出来后用 material_ref.enabled 调整）
- 状态变更：原为默认假设；本条是否合规属合规定性、决策人为法务，按 README §0.3 改为待决策（2026-09-30 自查）；2026-10-01 拍板第二批 TRADE-18 改为已确认
- 默认值：只在素材卡显示为第二行，并标明来源与条件；理由：用户已看到素材价，完全不显示反而无法解释差价，标明「素材参考价」与条件可避免被当作本 App 报价。法务或联盟不同意时，改为不显示这一行（配置开关 material_ref.enabled，默认 true）
- 决策人：法务
- 依赖平台能力：无
- 取代：无
- 来源：规划/01 §5 J2 步骤 4；规划/01 E02 F-PRIV-08；规划/03 §7.4；规划/04 §8.3；PRD v2.1 §10.2、§10.6.1；PRD修订_双品牌与Agent找货 §3.2、§3.6.1；docs/changes/20261001-拍板第二批.md（TRADE-18）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- **例**：素材写「券后 28，需 88VIP + 淘金币 + 淘礼金」，联盟接口返回的券后价为 3590 → 第一行「券后 ¥35.9 · 联盟接口」，第二行「素材参考价 ¥28（需 88VIP + 淘金币 + 淘礼金，仅供参考，以下单页为准）」。
- conditions[] 枚举：88vip、taojinbi、taolijin、plus、cross_store 等，用于拼接条件文案。
- 素材金额解析同样用 parseYuanToFen()（BR-PRICE-01），解析失败即不显示。
- 卡下口径说明里的 `material_ref`（2026-12-08，改进稿第 3 批 X-63，代理按默认定，与「剪贴板识别」「AI 找货的商品卡」两张画板一致，`docs/changes/20261208-App界面第3批回写.md`）：这个键不登记卡下文字，素材那层意思由卡内第二行「素材参考价 ¥x（需 …，仅供参考，以下单页为准）」承载；客户端拼卡下口径说明时跳过它，卡下只出价格口径与预估返利口径两句（BR-PRICE-17）。`disclaimer_keys` 照常带这个键，用来标明这是素材卡；第二行不显示时（正文所列三种情形，或 `material_ref.enabled` 关闭）卡下同样不另出一句。
- 与联盟规范红线「展示价来自联盟接口」（F-PRIV-08）之间存在张力：本条的处理方式是把素材价明确标成用户素材的回显，而不是本 App 的报价。是否合规，待法务或联盟确认。BR-PRICE-16 把本条列为唯一例外。

#### BR-PRICE-11 细则 · 取价时间与缓存有效期

- 状态：默认假设
- 默认值：缓存只存归一化价格；TTL 300 秒；商品池 3600 秒刷新、超过 7200 秒不展示；降级结果一律 stale；age 由服务端下发
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 规划/01 E16 F-ADM-10：「定时刷新价格与券（没有给出频率）」
  - 本条 2026-11-05 前写法：「客户端展示：详情页显示「取价 HH:mm」（按 +08:00；不是当天则显示 MM-DD HH:mm）；当 age_sec > 300 或 stale=true 时，追加「价格可能已变化，以下单页为准」」（负责人 2026-11-05 改为正常态不显示，只在 age_sec > 300 或 stale=true 时显示降级提示）
- 来源：规划/01 E04 F-PROD-07；规划/02 §14；PRD修订_后端功能规划 §2.3 商品池、§7 降级表；规划/04 §8.3；PRD v2.1 §10.13；docs/changes/20261001-拍板第二批.md（TRADE-12）；docs/changes/20261105-商品详情v3定稿.md（正常态不显示取价时间）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- **例**（详情页）：10:00:00 联盟返回 → quoted_at=2026-09-29T10:00:00+08:00；10:03 缓存命中 → quoted_at 仍为 10:00:00，age_sec=180，不显示提示；10:06 联盟超时、缓存 age 360 秒不可用 → 从商品池降级（池刷新于 09:30，age 2160 秒 ≤ 7200）→ stale=true，显示「取价 09:30 · 价格可能已变化，以下单页为准」。
- **例**（详情页）：商品池最近成功刷新在 07:30，此刻 10:06（age 9360 秒 > 7200）→ 不展示，提示「淘宝暂时查不到」。
- **例**（搜索）：10:06 联盟超时、没有 age ≤ 300 秒的搜索缓存 → 返回 50304，显示「淘宝搜索暂不可用」，不展示商品池商品（拍板第二批 TRADE-12）。
- **例**：同一商品缓存命中，V1 用户与游客看到的券后价相同，返利按各自等级分别计算。
- 边界：age = 300 秒不提示，age > 300 秒提示。
- 商品详情正常态不显示取价时间（负责人 2026-11-05 删「取价 HH:mm」，docs/changes/20261105-商品详情v3定稿.md）：上例 10:03 不显示任何取价信息；10:06 在券标签下方显示「取价 09:30 · 价格可能已变化，以下单页为准」。
- App 内链接落地页（`LinkLanding`）的价格时间一行常驻（负责人 2026-12-08 定 D-26 选 A，`docs/changes/20261208-App界面第3批回写.md`）：落地页的价格是链接登记时的报价，可能是几天前的，所以和商品详情不同，券标签下面一直显示 BR-TEXT-14 表 C `link_landing.quoted_at`；时刻取 `GET /v1/links/{link_id}` 下发的 `quoted_at`，不是当天写 MM-DD HH:mm、当天只写 HH:mm（按 +08:00，同正文）；点购买复核得到新报价后（BR-PRICE-13，确认或取消都换卡）换成新报价的时刻。商品详情仍按上一项。
  - 例：12-03 10:00 分享的链接，12-05 打开 →「这是 12-03 10:00 的价格，点购买时会重新核对」；12-05 09:41 点购买、价格变了，取消后 →「这是 09:41 的价格，点购买时会重新核对」。
- 转链结果缓存的有效期与身份隔离见 BR-ATTR-05 细则「缓存键」。
- Watch 的观测记录与价格变更历史分开存储，见 BR-WATCH。

#### BR-PRICE-12 细则 · 报价快照、比较基准与 link 归属

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-03：卡片只登记报价快照、不预转链，点击一律走 open 实时转链）
- 默认值：比较基准 = 该 link 快照，快照不可变，价格变化即新建 link_id；出卡不转链、不预转链（含 T1 与第 1 张卡）；open 时的归属校验只在 BR-ATTR-05 维护（G-08，默认处理，已由负责人确认 2026-09-30），本条只定为他人 link 新建 link 时的比较基准
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 规划/01 §5 J3 步骤 4：「价差比较，未定义比较基准」
  - 本条原写（2026-09-30）：「T1 与排名第 1 的卡出卡前同步转链（link.sync_convert_timeout_ms 默认 2000 毫秒），其余卡片后台异步预转链，预转链价格写 preconvert_final_price_fen / preconvert_at」→ 取消（拍板第二批 TRADE-03）
- 来源：规划/02 §9.2（禁止跨用户复用）；规划/04 §3.2 links、§6.3；PRD v2.1 §10.5；PRD修订_双品牌与Agent找货 §3.5 第 1 步；docs/changes/20261001-拍板第二批.md（TRADE-03）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- **例**：卡片下发时 final=2990 → link L1 快照 2990，出卡不转链；10 分钟后用户点击 L1 → open 实时取价得 3050 并实时转链，以 2990 为 old 比较（diff 60，约 2%，不弹窗，静默更新并返回 new_link_id，BR-PRICE-13）。
- **例**：Agent 会话里卡片 L1 显示 2990；用户进详情，刷新得到 3090 → 详情页用新 link L2（快照 3090）；返回会话点 L1 → 仍以 2990 比较，弹窗「¥29.9 → ¥30.9」与用户所见一致。
- **例**：游客搜索得到 L3（user_id 空）→ 登录后点击 → L3 写 user_id=当前用户（只写一次），按其身份转链（BR-ATTR-05 ②）。
- **例**：用户 A 的 L4（非分享 link）被用户 B 打开 → 新建 L5（user_id=B，比较基准沿用 L4 的 quoted_final_price_fen）并按 B 的身份转链，响应带 new_link_id，订单归属 B，A 的缓存链接不被使用（BR-ATTR-05 ③）。
- 「T1」是修订① 定义的输入类型（链接或口令），不是时间点；规划/02 §9.2 没有定义这个词。

#### BR-PRICE-13 细则 · 点击复核与价格已变动

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-17：阈值维持「或」；TRADE-22：客户端 8 秒超时与幂等重试；点击时实时转链见 TRADE-03；返利由 >0 变为 0 照常外跳：负责人 2026-12-09 定 D-30「正常跳转」，取代 2026-10-01 确认的返利归零弹窗；界面不显示 0 的三处写法——原处返利不改成 0、这次使用里不记，确认框里不提返利，换卡时返利一格保留原显示值——是代理按这句推出的默认，请负责人过目，见正文）
- 默认值：≥5% 或 ≥100 分，涨跌都触发；每次 open 实时复核并转链；价格变化即换新 link_id；失败无缓存返回 50303 并给无返利购买次按钮；客户端 8 秒超时提示重试、沿用同一幂等键、不自动外跳；返利由 >0 变为 0 照常外跳、不弹窗（负责人 2026-12-09），界面不显示 0（代理按 D-30 推出的默认）
- 决策人：负责人
- 依赖平台能力：无（规则主体）；细则「比价预判的取数身份」所用的预判接口、参数与时延待 CAP-TB-04（2026-10-03，登记在 15 §15.2；拼多多一支 2026-12-09 去掉，不再依赖 CAP-PDD-04）
- 取代：
  - PRD v2.1 §10.5 / 后端功能规划 §2.4 / 修订① §3.5：「价差「超过」5% 或 1 元」
  - 规划/06 Q-B4：「到手价变动 ≥5% 或 ≥¥1（未说明方向与基准）」
  - 规划/04 §7：「50301 = 该平台维护中（复核失败不再复用此码）」
  - 本条 2026-12-09 前的返利归零写法（负责人 2026-10-01 确认的本条原句；负责人 2026-12-09 定 D-30「正常跳转」取代，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：正文「rebate_max_fen 由 >0 变为 0 时也必须弹窗确认，文案「该商品当前暂无返利，继续购买？」」；判定表原行「2990｜2990，rebate_max 229→0｜0｜弹窗「该商品当前暂无返利，继续购买？」」；验收「返利归零弹窗」。连带作废的：BR-PRICE-14 券失效框里追加「当前暂无返利」、BR-PRICE-08 与 BR-PRICE-21 的「点击时才变成无返利的卡」换成无返利态与「去购买（无返利）」
  - 细则「比价预判的取数身份」里拼多多的一半（负责人 2026-12-09 定 D-33）：「适用于淘宝的预判定（有权限时，BR-PRICE-07）与拼多多的比价预判（开关打开后，BR-PRICE-07 细则）。接口与参数名按 CAP-TB-04、CAP-PDD-04 实测写入……」里的拼多多部分
- 来源：规划/01 §5 J1 步骤 2、J3 步骤 4、F-AGENT-08；规划/02 §9.2；规划/04 §7、§8.4；规划/03 §7.4 购买流程；规划/06 Q-B4；PRD v2.1 §10.5；PRD修订_后端功能规划 §2.4；PRD修订_双品牌与Agent找货 §3.5 第 2 步；docs/changes/20261001-拍板第二批.md（TRADE-17、TRADE-22）；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`（D-30、D-33）
- 需同步修改的规划文档：4 处（计数仅作记录，落点见 README §0.6）

**判定**：`changed = diff >= 100 || diff*10000 >= 500*old`

| old | new | diff | 结果 |
|---|---|---|---|
| 2990 | 3090 | 100 | true（≥1 元） |
| 2990 | 3080 | 90 | false（900000 &lt; 1495000），静默更新并返回 new_link_id |
| 1000 | 950 | 50 | true（500000 ≥ 500000，正好 5%） |
| 1000 | 951 | 49 | false |
| 300000 | 300100 | 100 | true（高价商品变动 1 元也会提示） |
| 2990 | 2990，rebate_max 229→0 | 0 | false：不弹窗，照常外跳（负责人 2026-12-09 定 D-30）；卡片上的返利原处不改、不显示 0（代理按 D-30 推出的默认）；原行见「取代」 |

- 阈值都做成配置：link.price_change.min_fen=100、link.price_change.ratio_bp=500。
- 「或」的取舍（拍板第二批 TRADE-17）：高价商品变 1 元也弹窗（上表 300000 → 300100），便宜商品变几角也可能弹窗（1000 → 950）；负责人选择不漏报，维持「或」，不改「且」、不分价格段。
- **超时例**（拍板第二批 TRADE-22）：用户点购买，8 秒内没有收到 open 响应 → 提示「网络不稳定，请重试」，不外跳；用户点重试 → 用同一幂等键重发，服务端若已转链成功，直接返回首次结果（同一 new_link_id 与外跳链接），没处理过的照常复核。
- 响应字段：price_changed、old_final_price_fen、new_final_price_fen、new_link_id、new_rebate_min_fen、new_rebate_max_fen、availability、requote_failed。
- 下架、券失效与本条同时成立时的优先级见 BR-PRICE-14。
- **例**（返利为 0 与价格变动同时成立；照常外跳是负责人 2026-12-09 定的 D-30，框里不提返利、换卡后返利一格保留原显示值是代理按 D-30 推出的默认，请负责人过目）：卡片「券后 ¥29.9 · 预估返 ¥2.29」，点购买复核得 new=3090、new_rebate_max_fen=0 → price_changed=true，弹「价格已变动：¥29.9 → ¥30.9，继续购买？」，框里不提返利；点【继续购买】照常外跳；不论确认还是取消，卡片都换成 ¥30.9 与 new_link_id，返利一格仍显示「预估返 ¥2.29」，不改成 0、不写无返利；点【取消】时的轻提示见下一项。
- 取消后的轻提示（2026-12-08 补登，`docs/changes/20261208-App界面第3批回写.md`；句子是第 1 批购买流程已定的原句，改进稿第 3 批 `gaps.md` §9.4「新写的字」）：用户在「价格已变动」或券失效（BR-PRICE-14）确认框里点【取消】，卡片照上文换成新报价，并给一句轻提示，文案键 BR-TEXT-14 表 C `buy.cancelled.price_updated`；返利同时为 0 时也只用这一句，提示与卡片都不提返利（本条正文 ②③，代理按 D-30 推出的默认，2026-12-09）。只是提示，不改本条的判定、换卡与 link 规则。
- **比价预判的取数身份**（2026-10-03，功能对照 G-09；2026-12-09 拼多多一半作废）：适用于淘宝的预判定（有权限时，BR-PRICE-07）；原写的「拼多多的比价预判（开关打开后，BR-PRICE-07 细则）」随负责人 2026-12-09 定 D-33 整支去掉（见「取代」）。接口与参数名按 CAP-TB-04 实测写入 specs/union/&lt;platform>.md，本条只定身份：① 与本次 open 的转链用同一组身份，即该 link 的 pid_scene 对应的推广位，加当前用户的归因参数（BR-ATTR-06；身份由服务端注入，BR-ATTR-05）；② 不得用查询专用推广位（pid_scene=query，BR-PROD-07），不得借用运营测试账号或其他用户的参数；③ 两种情形不取预判：open 请求 no_rebate=true（转链不带用户归因参数，BR-ATTR-06）；分享链接由分享者以外的人打开（转链用的是分享者的身份，预判说明不了实际购买者，分享单本来也不向购买者显示返利，BR-ATTR-05 ①、BR-ATTR-10）；④ 每次复核实时取，不随转链缓存复用（同一 link_id 3000 毫秒内的重复 open 合并除外），不写入搜索与详情缓存；⑤ 取预判的耗时计入 open 的处理时间，客户端 8 秒超时规则不变；预判取不到（超时、报错、平台未返回该字段）时不当作比价、不因此阻断购买，open 按既有复核规则继续，记日志 COMPARE_PRECHECK_FAILED（原写「取不到时的处理见 BR-PRICE-07 细则」，所指的那段写在拼多多一支里、2026-12-09 随之作废，这里照原处理写出，不改含义）。
- **单飞与转链缓存按身份键隔离**（2026-10-06，规划/12 §9 L-15 的同步：BR-ID-18 已确认无返利购买不带任何用户参数，本项只把它落到单飞与缓存上）：身份键即 BR-ATTR-05 细则「缓存键」规定的身份（负责人 2026-10-23 决定 R-12：原写「身份主人、推广位与是否带用户参数（no_rebate）」三项，改为指向该细则，项更多、更严）。单飞窗口内身份键相同的重复 open 合并为一次复核，共用复核与转链结果；身份键不同时（如同一用户先正常购买、随后带 no_rebate=true 再点），只共用那一次的价格结论，转链结果或淘宝打开指令按本次身份键另算，取价失败时的缓存降级也只认本次身份键的缓存。无返利请求任何时候都拿不到带用户归因的结果（BR-ID-18），两种身份互不命中见 BR-ATTR-05 细则「缓存键」。
- 冲突裁决：PRD 与修订① 写「超过」，规划/04 写「≥」，采用 ≥。后端规划写「缓存 ≤15 分钟内不复核」，规划/01 J3 与规划/02 §9.2 写「实时复核」，默认按规划/ 实时复核，新鲜度窗口单独列为 BR-PRICE-20。

#### BR-PRICE-14 细则 · 点击时下架或券失效

- 状态：默认假设
- 默认值：券失效不阻断购买，但必须弹窗确认；coupon_gone 只在点击复核时判定；淘礼金领完用 30602，30142 废弃；检索时券过期商品按无券出卡；点购买时下架不画下架卡（负责人 2026-12-08 批注、2026-12-09 确认；列表卡收起、详情一句提示是代理照批注补全的默认）；券失效同时返利为 0 时框里不提返利（BR-PRICE-13，代理按 D-30 推出的默认）
- 决策人：负责人
- 依赖平台能力：三平台券是否带稳定券 ID（待实测，规划/09）；各平台点购买时下架、不可推广怎么报（三家都没实测，按 specs/union 各平台归类表用录制样本确认，BR-PROD-05；CAP-TB-02、CAP-JD-02、CAP-PDD-02，2026-12-09 补登；不可推广归 30148、不归 30141，同日补）
- 取代：
  - 规划/04 §7：「30142 = 券已失效或领完（没区分是否阻断购买）」
  - 规划/01 §5 J3 步骤 2：「服务端过滤（无佣金、禁售类目、券失效）」
  - 本条 2026-12-09 前写法（负责人 2026-12-08 在 App 界面改进稿「商品卡」画板上批注「联盟也不会返回这种架的商品。不要这个状态」，2026-12-09 确认，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：正文「卡片置灰（availability=off_shelf），显示「商品已下架」，卡上给【搜相似商品】（BR-PRICE-08 细则「搜相似商品」，负责人 2026-10-21）；Agent 场景另追加「换一批」」与「coupon_gone 同时返利归零时，在券失效弹窗里追加「当前暂无返利」」（后一句随 BR-PRICE-13 返利为 0 照常外跳改，D-30）；细则「下架卡不再显示价格与返利」整项（2026-10-21 按 `ProductOffShelf-v3` 回写，2026-12-06 按钮位置照定稿）：「与「置灰、只留【搜相似商品】」并列，30141 置灰的卡片与商品详情购买区原位去掉券前价 / 售价、券后价、券、预估返利、预估返后价、价格走势与口径说明（买不到的旧价不留），只显示商品图（去色）、标题（次要色）、「商品已下架」与【搜相似商品】；Agent 卡另有「换一批」……商品详情购买区与列表卡标「商品已下架」，原购买按钮的位置换成【搜相似商品】，不再留一个不可点的购买按钮；【搜相似商品】不随卡片置灰；详情底栏的【问问 AI】【收藏】照常……下架卡的主体仍可点，进入的是下架态的商品详情（同上，不恢复旧价格与购买按钮）」（其中引的 2026-11-14 写法此前已作废）
- 来源：规划/04 §7、§8.3；规划/02 §14；规划/01 §5 J3 步骤 2；PRD v2.1 §10.5 点击后的分支、§10.7；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`（下架不画卡、券失效同时返利为 0）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- **例**：卡片 final=2990（券 10 元），点击时券领完、无其他可用券 → new=3990，availability=coupon_gone → 弹窗「券已失效：¥29.9 → ¥39.9」。
- **例**：原 10 元券领完，但有新 5 元券 → new=3490，coupon_gone，弹窗「券已失效：¥29.9 → ¥34.9」。
- **例**：原券领完且商品下架 → 按 off_shelf 返回 30141。
- **例**（2026-12-09；框里不提返利、换卡后返利一格保留原显示值是代理按 D-30 推出的默认，见 BR-PRICE-13 正文）：卡片 final=2990（券 10 元）、预估返 ¥2.29，点击时券领完、无其他可用券、返利同时为 0 → new=3990，availability=coupon_gone → 弹窗「券已失效：¥29.9 → ¥39.9」，框里不提返利；确认后照常外跳；确认或取消都换成 ¥39.9 与 new_link_id，返利一格仍显示「预估返 ¥2.29」（BR-PRICE-13）。
- 点购买时下架给的【搜相似商品】（负责人 2026-10-21）：出现位置、按钮主次与点击后的搜索只在 BR-PRICE-08 细则「搜相似商品」维护；它不发 open、不改本条的判定与优先级。
- 点购买时下架怎么显示（负责人 2026-12-08 在「商品卡」画板上批注去掉下架卡、2026-12-09 确认；各宿主的排法照改进稿，是代理照批注补全的默认，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：不画下架卡，不显示价格与返利（买不到的旧价不留）。列表卡（搜索、首页、热销榜、收藏夹等）：这张卡收起，后面的卡补上来，顶部轻提示「商品已下架」带【搜相似商品】；热销榜收起后名次空缺，其余名次不变（同 BR-PRICE-08 被过滤的名次）。剪贴板识别半屏：只有这一张卡时整块换成一句「商品已下架」与【搜相似商品】，不留空半屏；有多张时只收起这一张。商品详情：保留标题与一句「商品已下架」，【搜相似商品】在原购买按钮的位置（排法只在 BR-PRICE-08 细则「搜相似商品」的「按钮」一项）。Agent 场景：历史消息里的卡不改、不收起，在对话末尾追加一条提示「商品已下架」，带「换一批」与【搜相似商品】；用户粘贴进对话的查返利卡追加的提示只带【搜相似商品】（BR-PRICE-08 细则「搜相似商品」的「按钮」一项）。这次使用里不再出现这件商品：客户端在本次运行里记下这件商品已下架，列表、详情、粘贴直达与【搜相似商品】的结果都读这份记录，不再出卡、不恢复成能买的样子（代理照改进稿补全的默认；京东 30121 同此，BR-PRICE-08 细则「搜相似商品」第 4 种；30148 同此，第 5 种，2026-12-09）。点购买时联盟答不可推广（30148）不按本项的 30141 处理，排法只在 BR-PRICE-08 细则「搜相似商品」第 5 种（2026-12-09）。只改展示，不改本条的判定、优先级与报价快照（BR-PRICE-12）；30141 的码值、话术与服务端副作用（BR-PROD-05 细则结果分类 ①）不变。原「下架卡不再显示价格与返利」一项作废（见「取代」）。
- **例**：淘礼金卡点击时领完 → 30602，按钮置灰，显示「淘礼金已领完」，给普通购买入口（按 BR-PRICE-08 重算返利）。
- **例**：搜索时某商品券已过期、佣金 >0 → 出卡「售价 ¥39.9 · 预估返 ¥x」。
- 规划/01 J3 步骤 2「过滤券失效」按本条理解为「失效券不计入券额」：否则无券商品能出卡、券过期的同一类商品却被过滤，前后不一致。
- 转链熔断或复核失败时的处理见 BR-PRICE-13。
- 淘宝（2026-10-06）：快照怎么存多张券、「原券」怎么逐张比对、券变了而券后价没变时怎么换快照、报文仍计入已失效券时按价格异常（优先于本条「券过期按无券重算」），只在 BR-PRICE-02 细则「淘宝优惠明细的分类」维护。
- 淘宝按 item_id 打开领不到券（BR-ATTR-27 淘宝行说明「当前购买路径领不到券」，2026-10-06）不是本条的 coupon_gone：判定看的是本次下发的打开路径能不能领到券，不看联盟侧的券是否仍有效；价格按无券价重算、返利按无券价预估、话术说明「这次打开方式领不到券」，都按 BR-ATTR-27 那一项，不返回 availability=coupon_gone，也不用「券已失效」「这个券已领完」。
- 错误码：30142 废弃后码值不回收、不复用；BR-TEXT-14 话术表中的 30142 行随之删除；本条所用码号（30141、30602、50303）以规划/04 §7 与第 13 节错误码表为准。按 C-03 默认处理，代理自定（00 §9，码号分配）。

#### BR-PRICE-15 细则 · 价格筛选与排序口径

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-20：排序只排当页、补价格区间参数、无结果展示该平台物料流前 10 个；AI-14：「再便宜点」与无结果放宽价格接受现有口径）
- 默认值：含边界；上游只透传下限；券后价与返利排序都只排当页；「再便宜点」= min(上一轮上限, 上一轮已展示最低价 − 1 分)，&lt; 1 时不检索
- 决策人：代理可自定
- 依赖平台能力：三平台物料搜索的价格区间与排序参数作用于券前价还是券后价（待实测）
- 取代：
  - PRD v2.1 §10.8：「「再便宜点」把 price_max_fen 设为上一轮最低到手价（会把原卡再选进来）」
- 来源：PRD v2.1 §10.8、§10.11 AF-04；PRD修订_双品牌与Agent找货 §3.3；PRD修订_后端功能规划 §2.3 搜索；规划/01 §5 J3；规划/04 §7（20001）；docs/changes/20261001-拍板第二批.md（TRADE-20、AI-14）

- **例**：「京东 伊利纯牛奶 24 盒 50 以内」→ price_max_fen=5000；final=5000 的卡保留，5001 的不保留（AF-04：所有卡 final ≤ 5000）。
- **例**：上一轮 price_max_fen=5000、已展示最低 final=3990 →「再便宜点」→ price_max_fen=3989，结果中不再出现 3990 这张卡。
- **例**：上一轮已展示最低 final=1 →「再便宜点」→ 结果 0 &lt; 1 → 不检索，固定文案回复。
- **例**：min=5000、max=3000 → 20001。
- 上游是否支持按券前价下限筛选、排序参数作用于哪个价格，待 BR-PRICE-02 实测；不支持时服务端全部自行过滤。
- 固定文案须避开 BR-PRICE-18 禁用词（「最便宜」「最低价」）。
- 预估返后价与素材参考价都不参与筛选和排序（BR-PRICE-09、BR-PRICE-10）。
- 模型负责抽取金额，服务端负责校验（BR-AI-08）。
- **搜索无结果**（拍板第二批 TRADE-20）：用户在某平台 Tab 搜索无结果 → 展示该平台首页物料流的前 10 个商品（按 BR-PRICE-08 过滤无返利商品），不另做类目识别；物料流也取不到时只显示无结果提示。
- **例**：搜索「伊利纯牛奶」按「返利从高到低」→ 服务端只把本页 20 张卡按 rebate_min_fen 降序排，翻到第 2 页时第 2 页内部再排，不保证跨页有序。
- 「再便宜点」的上限公式只在本条维护。BR-AI-05 细则写作「上一轮结果集最低 final_price_fen − 1」，未取 min(上一轮 price_max_fen, …)，也未排除被过滤的商品，与本条不一致，未列入 §14.3（见 3.3 第 14 条）；负责人 2026-10-01 接受本条口径（拍板第二批 AI-14），BR-AI-05 细则按本条修正。BR-AI-08 的「无结果时放宽价格上限」不适用于「再便宜点」（BR-AI-05 细则同样写明不放宽）。

#### BR-PRICE-16 细则 · 金额唯一来源

- 状态：已确认
- 默认值：无（已确认，按规则执行）
- 决策人：负责人
- 依赖平台能力：无
- 取代：无
- 来源：规划/01 E02 F-PRIV-08；规划/01 §5 J3 步骤 2；规划/02 §9.2；PRD v2.1 §10.2、§10.13；PRD修订_后端功能规划 §2.11；PRD修订_双品牌与Agent找货 §3.2
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- **例**：用户粘贴「券后 9.9 速抢」，联盟返回的券后价为 1290 → 卡片显示 ¥12.9；「9.9」只能作为素材参考价（BR-PRICE-10），或者完全不显示。
- **例**：商品池降级返回的京东商品 → source=jd_union，stale=true。
- 模型说「这款才 9.9」→ 输出过滤拦截并改写（BR-AI）。
- 商品池里运营人工录入的价格不得直接展示，必须经联盟刷新后才能展示。

#### BR-PRICE-17 细则 · 金额显示格式与口径说明

- 状态：默认假设
- 默认值：格式引用 BR-TEXT-10（G-01）；disclaimer_keys 为数组、按规则排序下发；海报附 price_basis 且不显示返利
- 决策人：负责人
- 依赖平台能力：无
- 取代：
  - 规划/04 §8.3：「product_card.disclaimer_key（单值）」
  - 本条 2026-11-05 前写法：「rebate_basis=price_compare_risk 时加 rebate_compare（不再加 rebate_estimate）」（随 BR-PRICE-07 区间展示作废，负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md；rebate_compare 键保留不删，键与 BR 编号不复用、不重排）
- 来源：规划/03 §10.2；规划/01 F-CFG-06、F-SHARE-01/02、J8；PRD v2.1 §10.13 disclaimer_key；规划/06 Q-F4（法务审阅文案）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- （作废，负责人 2026-11-05）原例「rebate_min=135、rebate_max=269 → 预估返 ¥1.35–¥2.69，disclaimer_keys=[price_basis, rebate_compare]」：下单前不再出区间，rebate_compare 不再下发。
- **例**：min=max=269 → 「预估返 ¥2.69」，disclaimer_keys=[price_basis, rebate_estimate]。
- **例**：no_rebate 卡 → disclaimer_keys=[price_basis]（2026-11-05 起粘贴的无返利商品不出卡、只提示，BR-PRICE-08；本例只作取值例）。
- **例**：素材卡、normal → [price_basis, rebate_estimate, material_ref]；卡下只显示前两句，`material_ref` 没有卡下文字、由卡内「素材参考价」那一行承载（BR-PRICE-10 细则，2026-12-08，改进稿第 3 批 X-63）。
- 「¥x 起」「规格以下单页为准」何时出现由 BR-PROD-04 决定，其中金额格式按 BR-TEXT-10（例：「券后 ¥29.9 起」）。
- 海报例：09-29 生成，券后 ¥29.9 → 海报上印「券后 ¥29.9 · 09-29 取价」+ price_basis 文案。

#### BR-PRICE-18 细则 · 价格与返利禁止用语

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-18：三个待法务词按默认启用上线，法务意见出来后改 specs/banned-words.yaml）
- 状态变更：原为默认假设；新增词是否禁用属合规定性、决策人为法务，按 README §0.3 改为待决策（2026-09-30 自查）；2026-10-01 拍板第二批 TRADE-18 改为已确认
- 默认值：六个已定词 + 最低价 + 三个待法务确认词（返利最高、最高返、原价）默认启用；匹配与扫描规则按 BR-TEXT-13；理由：宁可多拦，误伤只需改写文案，漏拦有广告法风险
- 决策人：法务
- 依赖平台能力：无
- 取代：
  - 规划/01 E02 F-PRIV-09：「禁用词：全网最低、历史最低、最便宜、最高返利、稳赚、必返（缺「最低价」「原价」）」
  - PRD修订_后端功能规划 §2.3：「返利展示文案禁用「最高」「最低价」」
- 来源：规划/01 §1 卖点表述；规划/01 E02 F-PRIV-09；PRD修订_后端功能规划 §2.3 返利报价口径；规划/06 Q-F4；docs/changes/20261001-拍板第二批.md（TRADE-18）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

- 一处维护：原稿本条另写了一套匹配方式（大小写与全半角归一）与 CI 扫描范围，与 BR-TEXT-13（NFKC 归一、去空白与标点、字段白名单）重复且不一致；现统一以 BR-TEXT-13 为准（NFKC 归一已覆盖全半角与大小写）。本条只保留价格类词的收录要求与改写方式。
- P1 降价提醒与价格历史组件里「自 &lt;开始记录日> 以来观察到的最低价」命中「最低价」。法务确认前的中性模板以 BR-TEXT-13 细则「降价表述」为准（不出现「最低」二字），提醒措辞见 BR-WATCH-14；「新低」类说法在法务答复前不使用，但不列入 CI 扫描词。
- 已知误伤：「最低价格区间」一类说法会命中「最低价」，文案改写为「价格下限」。
- 「到账」「入账」等资金用词见 BR-TEXT-01 与 README §1.2，不在本条。

#### BR-PRICE-19 细则 · 降价提醒监控的价格口径

- 状态：待验证（随 BR-WATCH-03）
- 本条只作指针：提醒监控的价格字段、口径、取价接口、例子与验收依据只在 BR-WATCH-03 维护；查询失败与缺失价格见 BR-WATCH-09，触发比较符见 BR-WATCH-04。本主题只负责 final_price_fen 本身的定义与计算（BR-PRICE-01、BR-PRICE-03）。
- 变更记录：原稿本条另写了一套监控口径（状态默认假设）并含「查询失败记 failed、不当 0 元」一句，与 BR-WATCH-03（待验证）、BR-WATCH-09 重复且状态不一致；按 00 变更流程收拢为一处，口径与状态以 BR-WATCH-03 为准，编号保留不复用。原稿的依赖平台能力（链路⑤按商品取价的成本与频率）、取代的 PRD v2.1 §10.19 与例子已并入或已由 BR-WATCH-03、BR-WATCH-07 覆盖。

#### BR-PRICE-20 细则 · 点击复核的价格新鲜度窗口

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2）
- 默认值：0 秒（每次 open 实时取价，与规划/01 §5 J3 步骤 4、F-AGENT-08 和规划/02 §9.2「点击时实时复核」一致）；候选 300 秒以节省联盟调用；age = N 时仍在窗口内（≤ N 复用）
- 决策人：负责人
- 依赖平台能力：三平台转链与详情接口的 QPS / 日配额（规划/09，待实测）
- 取代：
  - PRD修订_后端功能规划 §2.4：「优先取 ≤15 分钟缓存转链结果，过期才实时重转并复核」
- 来源：规划/01 §5 J3 步骤 4、F-AGENT-08；规划/02 §9.2；PRD修订_后端功能规划 §2.4
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

- **取舍**：N=0 时每次点击一次联盟调用，价格最准；N=300 可减少调用，但 5 分钟内的价格变化在点击时发现不了，只能靠下单页。
- **例（N=300）**：10:00 下发快照 2990；10:03 点击 → age 180 秒 ≤ 300 → new=2990，不调用联盟取价，只实时转链。（原例用预转链价格，预转链已按拍板第二批 TRADE-03 取消。）
- **例（N=300）**：10:00 下发快照 2990；10:08 点击 → age 480 秒 > 300 → 实时取价。
- **例（N=0）**：任何时刻点击都实时取价。
- 决策依据：联盟接口 QPS 与日调用配额（规划/09），以及 M-内测点击量估算。

#### BR-PRICE-21 细则 · 查返利三态与带返利跳转

- 状态：默认假设
- 默认值：三态由 coupon_fen 与 rebate_basis 推导，不新增字段；显示返利金额的购买入口一律经 open 转链；不经转链的入口不显示返利金额；amount_unknown 与「登录查看返利」不进三态；按钮文案为一行「购买 + 返利状态」（负责人 2026-11-05 改定拍板第二批 TRADE-21 的按钮文案；原「按三态区分」）；无返利不出卡（负责人 2026-11-05）；商品详情【进店】只在取得带用户归因的店铺推广链接时显示（负责人 2026-11-05，开关默认关）
- 决策人：负责人
- 依赖平台能力：进店——三平台店铺推广链接能否带上用户归因、在店铺里下单能否归到该用户（淘宝 CAP-TB-06 未知项；京东、拼多多 09 尚无对应条目，由 09 登记），大淘客【店铺转链】接口 2026-11-07 已实测可调，能否归因到用户未验证（09 2_TB §2.11；2026-11-05 补登 15 §15.2）；其余无（无推广参数商品页的生成方式见 BR-PRICE-08，待实测）
- 取代：
  - PRD v2.1「有券有返 / 有返无券 / 无返利」、参考_花卷云功能查漏底稿「有券有佣 / 无券有佣 / 无券无佣」（叫法对照见 08 §13 rebate_basis 行）：统一为本条三态，有券但佣金为 0 也归「无返利」
  - 本条 2026-11-05 前写法：「购买按钮文案按三态取（拍板第二批 TRADE-21）：有券有返「领券购买」，无券有返与 amount_unknown「去购买」，无返利「去购买（无返利）」」（负责人 2026-11-05 改定）
  - 本条 2026-12-09 前写法（负责人 2026-12-09 定 D-30「正常跳转」，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）：正文「点击时才变成无返利的卡照 BR-PRICE-08、BR-PRICE-13 处理」「点击时才变成无返利的卡用「去购买（无返利）」（代理补全的默认）」「转链失败或佣金为 0 时一律落到无返利态，按 BR-PRICE-08 处理」，影响面「点击时变成无返利的卡为去购买（无返利）」，以及例「已显示的卡点购买时返利归零、用户取消后 → 卡片换成无返利态，按钮「去购买（无返利）」（代理补全的默认）」
  - 细则「进店」2026-11-05 前写法：「进店（P1 候选，2026-10-03 功能对照 G-55）：取不到带用户归因的店铺推广链接时，默认不提供「进店」……负责人改选 B（显示，但写明进店购买没有返利）时按本条「不经转链的跳转」处理」（负责人 2026-11-05 改为商品详情的店铺入口）
- 来源：PRD修订_后端功能规划 §2.4 无返利态、§13.2 第 25 条「无返利态；所有带佣金的跳转必须转链」；08 §13 rebate_basis 行「推导规则写入 08」；docs/changes/20261001-拍板第二批.md（TRADE-21、TRADE-08、AI-03）；docs/changes/20261105-商品详情v3定稿.md（按钮文案、无返利不出卡、进店）；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`（点购买时返利为 0 照常外跳）
- 需同步修改的规划文档：规划/04 §8.3 product_card 说明补三态推导（已同步 2026-10-01，见 README §0.6）

例表参数同 BR-CALC-20 细则算例（price_fen=3990、佣金率 2000bp、技术服务费 1000bp、比例 5000bp，只作示意）：

| coupon_fen | rebate_basis | rebate_min–max（分） | 三态 | 卡片展示 |
|---|---|---|---|---|
| 1000 | normal | 269–269 | 有券有返 | 券后 ¥29.9 · 预估返 ¥2.69 |
| 0 | normal | 359–359 | 无券有返 | 售价 ¥39.9 · 预估返 ¥3.59 |
| 1000 | price_compare_risk（作废：2026-11-05 起下单前不再下发，BR-PRICE-07） | 0–269 | （原归有券有返） | （原「券后 ¥29.9 · 预估返 ¥0–¥2.69」，不再出现） |
| 1000 | no_rebate | 0–0 | 无返利 | 不出卡，只提示「这件商品暂无返利」（2026-11-05 起；原「券后 ¥29.9 · 暂无返利」） |
| 0 | no_rebate | 0–0 | 无返利 | 同上（原「售价 ¥39.9 · 暂无返利」） |

- **例**：Agent 卡（有券有返）按钮「购买预估返 ¥2.69」（2026-11-05 起；原「领券购买」）、显示预估返 ¥2.69 → 点击走 open → 外跳转链结果；open 返回 50303 → 按 BR-PRICE-13 给次按钮「仍去购买（无返利）」，该按钮及其跳转提示不显示预估返。
- **例**：首页「打开淘宝」快捷入口直接唤起淘宝 App 首页，不带跟单参数 → 入口不得显示任何返利金额。（2026-10-03 注：这类不带跟单的唤起入口按 规划/07 §3「唤起淘宝 / 京东但不带跟单：不做」并不提供，H5 也不能经桥直接拉起平台 App，BR-ATTR-29 细则「桥方法不留没有归因的打开入口」；本例只说明一旦出现不经转链的跳转，不得显示返利金额。）
- 进店（负责人 2026-11-05 在编排会话里定：店铺名改成可点的店铺入口，点击时转链跳平台店铺页；先用大淘客店铺转链、后台可切换（00:32「先用 用大淘客的店铺转链接，但是保留在运营后台更改的选择」）；不加进店前提示、确保转链（00:34「不同意进店前提示一句 没有必要 确保转链即可」）；拿不到带用户归因的店铺链接就不显示进店。取代 2026-10-03 的「P1 候选」；功能对照 Q-31 默认 A「取不到就不显示」不变，改选 B 的写法作废；docs/changes/20261105-商品详情v3定稿.md「负责人原话」第 2、3 条）：
  - 显示：商品详情店铺块右侧的【进店】（BR-TEXT-14 表 C `shop.enter`）。服务端在详情响应里下发 `shop_entry`（04 §8.3）：该平台开关 `shop.entry.enabled.<platform>` 打开、商品带店铺标识、且所配来源能为这家店生成带用户归因的店铺推广链接时为 true；为 false 时不显示【进店】、店铺块不可点，只显示店名与评分。开关默认关，该平台 09 实测店铺推广链接能带上用户归因、在店铺里下单能归到该用户之后才打开（见本条「依赖平台能力」），不得默认打开（00 §9）。该平台转链开关 `convert.enabled.<platform>` 关闭时（open 返回 50301，即将开放或维护中，BR-PROD-10 细则）同样为 false：店铺推广链接也要转链，转不了就不出【进店】，不出置灰的入口（2026-12-08，改进稿第 3 批 X-44，代理按默认定，`docs/changes/20261208-App界面第3批回写.md`）。
  - 来源：按平台配置 `shop.entry.source.<platform>`；淘宝先用大淘客【店铺转链】（文档核对与 2026-11-07 接口实测见 09 2_TB §2.11；能否归因到凑狸推广位未验证），联盟官方接口可用后在后台切换，不发版；京东、拼多多的来源在 09 登记时定（代理补全的默认）。后台切换需权限点 `config.business`（规划/04 §11.2；2026-11-23 起不做二次验证，BR-ID-34），每次修改写 `config_item_versions` 留审计（代理补全的默认，依据编排 2026-11-05 00:33 通知各线「来源切换做成后台可改的配置项，改动走 step-up 与审计」）。
  - 点击：经服务端实时转链（店铺转链接口，04 §6.3），身份按 BR-ATTR-05 由服务端注入（self_buy 场景推广位与当前用户的归因参数，不用查询专用推广位或他人参数），成功后外跳平台店铺页；入口与跳转过程不显示任何返利金额。未登录先登录（BR-ID-10），平台未授权按 BR-ID-17、BR-ID-22 走授权，成功后再转链（代理补全的默认，第 ② 类：涉及归属 / 授权，改动按 00 §8 第 ② 类；Jev 判断见变更记录 §8.2 第 1 项）。
  - 确保转链（负责人 2026-11-05「确保转链即可」；编排同条转述：转链失败按现有购买链路的失败处理，不得退化成打开不带推广身份的普通店铺网址）：授权被拒或失败时不提供「无返利进店」；转链失败按购买链路的失败处理，只提示、不外跳，不改跳没有推广参数的店铺页（与 BR-ATTR-29 细则「桥方法不留没有归因的打开入口」同一原则）。
  - 不登记 link 与报价快照（代理补全的默认，第 ② 类：涉及归属，改动按 00 §8 第 ② 类；Jev 判断见变更记录 §8.2 第 2 项）；请求不带 scene，服务端固定用 self_buy 推广位。这几点是归因通则的例外，已写进 BR-ATTR-05、BR-ATTR-08 正文（同日审查后补）。没有 link，也不出待跟单卡、不上报 link_jump（BR-ATTR-21 的例外；代理补全的默认，第 ② 类：随变更记录 §8.2 第 2、3 项推出，未单独交 Jev）。
  - 不加进店前提示，不弹 JumpTip、不计入 JumpTip 已读（负责人 2026-11-05「不同意进店前提示一句 没有必要」；编排转述为「不加任何提示，点进店直接转链跳转」，JumpTip 按此不弹，依据是编排转述；BR-ATTR-21 的下单须知讲的是在打开的商品页下单）；这一点是 BR-ATTR-21 的例外，已写进其正文（同日审查后补）。
  - 店铺里下单的订单照常按订单接口与 BR-ATTR 归因；进店点击能否作找回证据待 09 实测后定，定之前不作找回证据（代理补全的默认，第 ② 类：涉及归属，改动按 00 §8 第 ② 类；Jev 判断见变更记录 §8.2 第 3 项）。
  - 没装平台 App 与降级时（负责人 2026-12-04 定，按 App 界面二次改进稿的画法回写，`docs/changes/20261206-App界面二次改进稿回写.md`，改进稿「发现的不一致」X-11）：进店的外跳路径照 BR-ATTR-27 矩阵执行，拿不到有把握带归因的店铺链接就不出【进店】——鸿蒙走网页、本设备不支持时店铺块不显示【进店】；没装淘宝时点【进店】不外跳、留在本页，只提示与购买底栏同一句安装提示；没装京东时和购买一样走系统浏览器，并写明通过浏览器打开。具体写法只在 BR-ATTR-27 细则「进店在未安装与降级时」维护。
- 统计：经营看板的查券三态分布按本条推导；price_unavailable、off_shelf、amount_unknown 单独计数，不并入任何一态；无返利 2026-11-05 起不出卡，仍按推导计入「无返利」。
- **例**（按钮文案，负责人 2026-11-05 改定；原拍板第二批 TRADE-21 例「领券购买」「去购买」「去购买（无返利）」作废）：有券、预估返 ¥2.69 →「购买预估返 ¥2.69」；售价 ¥39.9 无券、预估返 ¥3.59 →「购买预估返 ¥3.59」；拼多多直链 amount_unknown →「购买可返利」；游客卡 login_required →「登录查看返利」；粘贴的无返利商品 → 不出卡；已显示的卡点购买时复核到返利为 0 → 不弹窗、照常外跳（BR-PRICE-13，负责人 2026-12-09 定 D-30），卡上的按钮与返利原处不改（代理按 D-30 推出的默认）；原例见「取代」；`LinkLanding` →「购买」（代理补全的默认）。
- 推广参数只能由服务端注入（BR-ATTR-05）；本条只约束「显示返利金额」与「经转链跳转」必须同时成立。

#### BR-PRICE-22 细则 · 预售商品价格展示

- 状态：已确认（负责人 2026-10-01，拍板第二批 TRADE-10）；预售标识与总价字段的取数为待验证子项（CAP-TB-02、CAP-JD-02、CAP-PDD-02）
- 默认值：加「预售」标签；按预售总价（定金 + 尾款）显示；注明定金与尾款以下单页为准；拿不到总价按价格异常处理，不显示定金
- 决策人：负责人
- 依赖平台能力：三平台物料、详情、解析接口是否返回预售标识、定金、尾款或总价字段；BR-PRICE-02 的 price_fen 默认字段在预售期取的是总价还是定金（CAP-TB-02、CAP-JD-02、CAP-PDD-02）
- 取代：无（原无专门规则，预售商品与普通商品一样按默认规格、买 1 件计算）
- 来源：docs/changes/20261001-拍板第二批.md（TRADE-10）；规划/09 2_TB_淘宝.md CAP-TB-02 实验样本（含预售）；规划/09 README U-83（双11 预售 10-15 开始，与内测重叠）
- 需同步修改的规划文档：规划/04 §8.3 product_card 预售标识；BR-TEXT 预售标签与说明文案键（已在 BR-TEXT-12 细则登记 tag.presale、presale.price_note）；规划/10 预售卡片用例（AC-S1-54）；三处都已同步

- **例**：预售商品定金 ¥50、尾款 ¥249，联盟返回可用券 ¥20 → 卡片带「预售」标签，主价「券后 ¥279」，副行「券前 ¥299 · 券 ¥20」，说明「定金与尾款以下单页为准」；预估返按 final_price_fen=27900 报价。
- **例**：联盟只返回定金 ¥50、没有总价 → 按 price_unavailable 处理（检索不出卡，粘贴出「暂时查不到该商品价格」卡），不显示 ¥50。
- 订单侧：付定金后 platform_status=DEPOSIT_PAID，订单页不显示返利金额，付尾款后才按快照显示（BR-FUND-01、BR-FUND-03，BR-PRICE-06 细则「预售订单」）。

### 3.3 本主题未决问题

1. 【已作废（负责人 2026-11-05，docs/changes/20261105-返利按接口实际金额展示.md）：下单前不再按折算比例估区间，配置键 rebate.taobao.compare_rate_ratio_bp 作废，本项不再需要】比价佣金折算比例 rebate.taobao.compare_rate_ratio_bp 的正式默认值：要等 06 Q-G2（联盟答复）与 06 Q-D2（优券汇 flow_source=1 历史佣金率差），当前 5000 只是占位（BR-PRICE-07）。
2. 拼多多用拼单价（min_group_price）还是单买价，京东是否混入 PLUS 价，淘宝 final_promotion_price 的实际口径，上游价格筛选与排序参数作用于券前价还是券后价：都要等 S0 实测（BR-PRICE-02、BR-PRICE-15）。
3. 【预留部分已由负责人 2026-10-01 确认：B 在 N 之后先扣各平台预留 reserve_bp，报价同样扣除，见 BR-CALC-02、BR-CALC-20】【比例约束已定，见 BR-CALC-07】原问题：比例约束取规划/01 的写法还是后端规划的写法，以 BR-CALC-02（基数 B）、BR-CALC-07（比例合计上限）的决策为准，决策前按规划/01 §3 分账口径（D8 见规划/00 §3.2），BR-CALC-20 随之调整。
4. 【已定（负责人 2026-11-22 拍板，编排裁定 D10-2592 ②、D10-2595，`docs/changes/20261126-裁定与待并入批量回写.md` §1.1）：报价不再单独维护按平台区分的技术服务费率，取值见 BR-CALC-20；三家商品与订单接口佣金字段实测及订单同步兜底键保留，见 BR-CALC-03 与 09 表】原待核实：各平台技术服务费率 tech_fee_bp[platform] 的取值（BR-CALC-20）。
5. 【已由负责人 2026-09-30 确认取 0（拍板第一批）】点击复核的价格新鲜度窗口 link.open.requote_after_sec 取 0（每次实时，规划/ 口径）还是 300（省联盟调用）：负责人决定（BR-PRICE-20）。
6. 【2026-11-05 负责人定界面不展示预估返后价（BR-PRICE-09），本项暂不需要；以后要恢复展示前再问法务】「预估返后 ¥x」把不确定的返利折进价格表述，是否合规：需法务确认（BR-PRICE-09）。
7. 【按默认上线（拍板第二批 TRADE-18），法务意见出来后用 material_ref.enabled 调整】素材参考价与联盟规范「展示价来自联盟接口」（F-PRIV-08）是否冲突：需法务或联盟确认（BR-PRICE-10）。
8. 【按默认上线（拍板第二批 TRADE-18），法务意见出来后改文案字典】「原价」「划线价」对推广方的具体法规限制条款，以及无券时用「售价」是否足够：待法务核实（BR-PRICE-04）。
9. 【按默认启用上线（拍板第二批 TRADE-18），法务意见出来后改词典；并入 BR-TEXT-13 已完成】禁用词新增的四个词（最低价、返利最高、最高返、原价）是否确认，后三个已并入 BR-TEXT-13 清单；P1 降价提醒与价格历史组件的替代说法（法务确认前用 BR-TEXT-13 的中性模板）：法务在 06 Q-F4 审阅时给出（BR-PRICE-18、BR-TEXT-13、BR-WATCH-14）。
10. 【已定：维持「或」，不漏报（拍板第二批 TRADE-17）】价格已变动阈值用「或」时，高价商品变动 1 元也会弹窗（例：¥3000 变 ¥3001）。是否改成「且」或分价格段设阈值？默认沿用规划/ 的「或」，并做成配置（BR-PRICE-13）。
11. 多件、多规格商品按哪一个 SKU 取价：已由 BR-PROD-04 给出（采用联盟返回的商品级价格，规格不确定时显示「规格以下单页为准」，区间或最低规格价显示「¥x 起」），已补进 BR-PRICE-01 细则；BR-PROD-04 已由负责人确认（2026-09-30 拍板第一批），京东 item 模式的粒度待 S0 实测。
12. 三平台是否返回包邮 / 运费字段、券是否带稳定券 ID、如何由 product_key 生成无推广参数商品页：待实测（BR-PRICE-03、BR-PRICE-08、BR-PRICE-14）。
13. 错误码变更已写入规划/04 §7 与 13 §13.11：新增 50303「暂时无法确认价格或生成链接」，30142 标为废弃、淘礼金领完统一用 30602（BR-PRICE-13、BR-PRICE-14；30142 按 C-03 默认处理）；新增 50304「&lt;平台>搜索暂不可用」（拍板第二批 TRADE-12，BR-PRICE-11、BR-PROD-07），码号由代理自定、负责人 2026-10-01 接受。
14. 与其他主题口径不一致的分歧（以下五项都已处理或消解）：
    - 【2026-11-05 C-22 被负责人决定取代：下单前按接口金额报单一金额，不再有区间、保守值或占位比例（BR-PRICE-07，docs/changes/20261105-返利按接口实际金额展示.md）】【已由 C-22 处理，默认处理，已由负责人确认 2026-09-30（财务知悉）】BR-PRICE-07 / BR-PRICE-09 与 BR-CALC-16：取不到比价佣金率时，本主题用占位 compare_rate_ratio_bp 展示区间，BR-CALC-16 不展示金额。处理：下单前比价展示只按 BR-PRICE-07（区间，不另显示保守值，不改为不展示金额）；BR-CALC-16 只保留订单侧计算。
    - 【已由 C-29 处理】BR-PRICE-06 与 BR-CALC-06 / 第 13 节映射表：比例字段名 r_self_bp（映射表「保留规划写法」）与 r_own_bp（BR-CALC-06）。处理：统一为 commission_rules 列名 r_own_bp、r_direct_bp，r_self / r_self_bp 只作别名。
    - 【已由负责人 2026-10-01 接受 BR-PRICE-15 口径（拍板第二批 AI-14），BR-AI-05 随之修正】BR-PRICE-15 与 BR-AI-05：「再便宜点」上限公式（min(上一轮上限, 已展示最低价 − 1) 还是 结果集最低价 − 1）。
    - 【已消解】BR-PRICE-01 / BR-PRICE-19 与 BR-WATCH-03 细则：平台直接返回的券后价是否可直接取用。BR-WATCH-03 细则已写明一律按 BR-PRICE-01 自算、进白名单前平台券后价字段只存原始报文，两处一致；BR-PRICE-19 已改为指向 BR-WATCH-03 的指针。（2026-10-06 起淘宝例外：预估到手价按 BR-PRICE-02 作计算基准，两处同步写明。）
    - 【已消解：BR-TEXT-13 清单已含「返利最高」「最高返」「原价」】BR-PRICE-18 与 BR-TEXT-13：禁用词清单与匹配规则两处维护；本条已改为只列价格类词、匹配规则归 BR-TEXT-13，BR-TEXT-13 需补入「返利最高」「最高返」「原价」。
15. 预售商品的预售标识、定金、尾款与总价字段，以及 price_fen 默认字段在预售期的口径：待 CAP-TB-02、CAP-JD-02、CAP-PDD-02 实测（BR-PRICE-22）；拼多多直链开关 pdd.direct_convert.enabled 依赖 CAP-PDD-01 zs.unit.url.gen 权限（BR-PRICE-08）。
16. 【已作废（负责人 2026-12-09 定 D-33：拼多多下单前不做比价预判，比价只在订单侧按 BR-CALC-16 标注，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）；以后要重新启用时先按 BR-PRICE-07 正文改本条】拼多多比价预判（BR-PRICE-07、BR-PRICE-08、BR-PRICE-13，2026-10-03）：预判字段的含义与取数身份、时延与配额占用、比价单在订单接口的表现待 CAP-PDD-04；开关 rebate.pdd.compare_precheck.enabled 在此之前保持关闭。是否另显示「如果不是比价可返 ¥x」由负责人定（功能对照 Q-05，默认不显示）。
17. 【已定（Jev 2026-11-05，规划/11 §7.1：照旧；`jev-1.14.0` 照旧 0.99、一起去掉 0.01，置信 0.98；docs/changes/20261105-商品详情v3定稿.md §1 末段；负责人可随时推翻）】列表页（搜索列表、首页物料流、热销榜、收藏夹、Agent 卡片流；收藏夹与搜索同一列表卡，按同一判断照旧，同日补列）的口径说明「每屏底部一次全文 + 单卡 i 图标」要不要随商品详情页一起去掉（BR-PRICE-03 细则「商品详情页不展示口径说明」，2026-11-05）：默认照旧。理由：负责人 r13「这段介绍请移除掉，不适合展示在这里」针对的是详情页那块常驻小字（「这里」）；列表与详情同属 `DisclaimerFooter`（规划/03 §10.2），列表形态（每屏底部一次 + 单卡 i 图标）没改、只是详情页不再渲染，按 r8 组件一致本可一并去掉，按 r8「根据规划好的来为标准」则照旧，交 Jev 判照旧；列表页没有详情页的反馈入口，口径句是列表上唯一的价格说明。处理：按 规划/11 §7.1 交 Jev 判断（Key 只从环境变量 `TYPESAFE_API_KEY` 读），所选做法与置信度回写本项、BR-PRICE-03 细则末项与变更记录；规划/06「2026-11-05 商品详情 v3 待确认」第 1 项同步。列表卡改版时按组件规范复核，确实要改时再交 Jev 判断后回写。

---

## 附：历次变更说明

以下 21 段原先写在本文件开头，2026-12-23 原样移到这里：文字和先后顺序没有改，效力与原先相同。其中有的只记录哪次改了哪里，有的仍在说明正文怎么读（某个叫法怎么理解、哪处正文暂未修改、哪项还待确认），还没有逐段分开；核对某一条有疑问时，先在这里按条目编号查。本附录不再追加：变更经过写进 `docs/changes/` 的变更记录或提交说明，仍然有效的保留、裁定与临时口径写进它管的那一条正文（00 §8）。

2026-10-03 功能对照补缺第 2 批（docs/changes/20261003-功能对照补缺.md；「功能对照 G-xx / Q-xx」是该批缺口清单与待确认题的编号，与 规划/10 §6.1 的 G-xx、规划/06 的 Q-xx 不是同一套）：BR-PRICE-07 补拼多多比价预判的处理，BR-PRICE-08 补无返利原因与「看看相似商品」入口，BR-PRICE-13 补比价预判的取数身份（功能对照 G-09，按 Q-05 默认 A 写，开关默认关，2026-10-06 负责人已按默认确认；比价预判 2026-12-09 已去掉，见 §3.3 第 16 项）。三条的状态不变，条数不变。同日按评审修改：比价预判分支不覆盖既有的 rebate_basis；open 响应不设 rebate_basis，无返利由 new_rebate_max_fen = 0 表达（变更记录 §2.8 第 6、10 条）。

2026-10-03 功能对照补缺第 4 批（docs/changes/20261003-功能对照补缺.md「第 4 批」）：BR-PRICE-02 细则加「拼多多转链的拼团方式」（单人团，功能对照 G-48）；BR-PRICE-21 细则加「进店」的 P1 默认（功能对照 Q-31 默认 A），并给「首页打开淘宝快捷入口」的例子加注（这类不带跟单的唤起不提供）。状态都不变。 第 1 轮评审后（同一变更记录 4.8）：BR-PRICE-02 细则的单人团核对口径改为「同一 SKU、同样件数与优惠条件下，落地页实付等于 final_price_fen」，单人团还是拼团另行核对；价格三字段含义不变。

2026-10-05 分享赚与范围调整（docs/changes/20261005-分享赚与范围调整.md §1，负责人 2026-10-05 确认用词保持「预估推广收益 / 推广收益」）：BR-PRICE-05、BR-PRICE-06 里给分享者看的金额由「分享预估赚」改叫「预估推广收益」，展示位置由分享面板改为分享页 `ProductShare`；口径、取值与「文案、海报、中间页不显示金额」不变，状态不变。

2026-10-05 比价说明与界面默认项（docs/changes/20261005-比价说明与界面默认项.md §1，负责人 2026-10-05 确认「这些是公允的规则……请把规划明确禁止写这类等待时长建议移除掉」）：BR-PRICE-07 细则「拼多多的比价预判」删去「不给等待建议」，改为比价说明文章可以转述平台官方公开的避免做法（写法约束在 BR-TEXT-03「比价说明入口」）；假设金额仍不显示，开关默认关与 CAP-PDD-04 前提不变。BR-PRICE-08 细则「无返利原因」的弹窗加「查看说明」入口。状态不变。

2026-10-06（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §9、§10）：BR-PRICE-03 细则补「无券商品与混排列表的口径说明」（新键 price_basis.general，代理用 Jev 判断，规划/06「设计方向第三轮待确认」第 7 项），BR-PRICE-17 正文的 disclaimer_keys 与海报口径说明随之改一句；BR-PRICE-14 细则加一句：淘宝按 item_id 打开领不到券不是 coupon_gone（BR-ATTR-27「当前购买路径领不到券」）。状态不变，没有新增条目。

2026-10-06 淘宝价格口径（docs/changes/20261006-淘宝价格取接口到手价扣除会员项.md，负责人 2026-10-06 选 B）：淘宝的三个价格字段改为按联盟接口的优惠明细取值，以预估到手价为基准加回会员专享项，全员可享的券与平台立减计入，清单外的未识别项默认不出价（代理默认，待负责人确认）；BR-PRICE-01 正文、BR-PRICE-02 正文与淘宝映射、BR-PRICE-03 正文与 price_basis 文案、BR-PRICE-05 术语说明随之修改，京东、拼多多不变。条目状态不变，没有新增条目。

2026-10-06 规划/12 §9 同步类不一致清理（`docs/changes/20261006-流程图不一致同步.md`，00 §8 第 ① 类；原需负责人选择的几处按 规划/11 §7.1 交 Jev）：本文件按 12 §9 的同步项修正引用与细则，条目状态不变；交 Jev 选择、待财务确认与撤回的内容见该记录 §2、§3、§6；逐条见该变更记录。

2026-10-21 首页弹窗动效与搜相似商品（`docs/changes/20261021-首页弹窗动效与搜相似商品.md`，00 §8 第 ② 类，负责人 2026-10-21 在对话中确认）：识别结果为「暂无返利」或「商品已下架」、点购买时下架（30141）的卡片加【搜相似商品】——BR-PRICE-08 正文加一句、细则新增「搜相似商品」（出现位置、按钮主次与搜索参数为代理补全的默认），BR-PRICE-14 正文与细则各加一句。不改价格、返利与复核口径，两条状态不变；比价无返利的【看看相似商品】不变。

2026-10-21 App 内高保真三批定稿回写（docs/changes/20261021-App内高保真定稿回写.md，00 §8 第 ① 类）：BR-PRICE-14 细则补「下架卡不再显示价格与返利」（第 1 批待回写清单第 2 条，按画板 `ProductOffShelf-v3` 的做法，与「置灰、只留【搜相似商品】」并列，只改展示）；BR-PRICE-08 细则「搜相似商品」的「回到原卡后原按钮照常可用」已限定为暂无返利卡的【去购买（无返利）】（第 1 批第 13 条，已具备，未改）。各条状态不变。

2026-10-23 负责人决定 R-12（按实际做法改写；架构评估 R-12，`docs/changes/20261023-R12-转链缓存键.md`，00 §8 第 ② 类，负责人在对话中确认，按 §8 直接回写）：BR-PRICE-13 细则「单飞与转链缓存按身份键隔离」的身份键由「身份主人、推广位与是否无返利」三项改为指向 BR-ATTR-05 细则「缓存键」的身份（项更多、更严）；BR-PRICE-13 正文「转链链接缓存 ≤900 秒、按 user_id 隔离」与「复核失败但存在该用户 ≤900 秒的转链缓存」、BR-PRICE-20 正文与 BR-PRICE-11 细则的转链缓存有效期改为指针。复核流程、阈值与各分支不变，状态不变。

2026-11-01 50301 旧含义残留同步（08 §13.11 50301 行 2026-11-01 扩到「依赖的外部服务处于不可用状态」的后续，编排 2026-11-01 规划小修；00 §8 第 ① 类摘要同步，码值不变）：BR-PRICE-13 正文「50301 只用于该平台转链暂停」改为只说本条 open 返回的 50301，50301 的全部情形指向 §13.11 50301 行。open 的复核与转链失败用 50303、不用 50301 不变，规则与状态不变。

2026-11-05 返利按接口实际金额展示（`docs/changes/20261105-返利按接口实际金额展示.md`，00 §8 第 ② 类，负责人 2026-11-05 在编排会话里明确确认，按 §8 直接回写）：BR-PRICE-07 改写——下单前返利一律按联盟接口返回的佣金字段经 quoteRebate 报单一金额，不按来源判比价风险、不用 compare_rate_ratio_bp 估下限、不再出「预估返 ¥a–¥b」，来源判定表与区间算法作废；以后取得淘宝比价预判定权限时按接口返回的比价后佣金报单一金额；拼多多比价预判不变。标题改为「比价预判与下单前返利展示」，状态由待验证改为已确认（依据见细则「状态」）。BR-PRICE-05、06、09、17、21 去掉区间与 rebate_compare 的现行写法（有返利金额时口径小字统一用 rebate_estimate，rebate_compare 键保留不删），状态不变；§3.3 第 1、14 项同步。同日对抗审查后：BR-PRICE-07 正文写全下单前的出卡与报价范围，并写明 no_rebate、amount_unknown、login_required 照原规则、不按本条算金额；细则恢复现行的「entry_source 取值」表（只作废原来源判定表的「→ rebate_basis」列，detail、watch 无来源时的缺省值是代理补全的默认）。

2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`，00 §8 第 ② 类，负责人 2026-11-04～11-05 在编排会话里逐轮给意见（r2–r13），按 r13 为最后一轮、按 §8 直接回写；代理补全的默认逐处标注）：BR-PRICE-04 正文与细则加「商品详情的券标签」——详情页价格大字只放主价，不再显示「券前 ¥x · 券 ¥y」副行、无券状态与「有券」标签，有券时主价下方显示「¥y 券 · {失效时刻} 前有效」，无券整块不显示；其他位置照旧。BR-PRICE-08 正文与细则：无返利商品不出现在 App，粘贴链接或口令、收藏夹、深链与链接直达详情等入口取到 no_rebate 时只提示「这件商品暂无返利」，不出商品卡、详情与购买按钮（【搜相似商品】放在提示旁、各入口的处理是代理补全的默认）；点击时才变成无返利的卡、50303 与授权失败的无返利购买照旧。BR-PRICE-09：预估返后价界面不展示（商品详情、列表卡、AI 卡），est_net_price_fen 照常计算下发、客户端不读；BR-PRICE-05 术语一句同步。BR-PRICE-11：详情页正常态不显示取价时间，报价降级提示保留。BR-PRICE-03 正文与细则、BR-PRICE-17 正文：商品详情页不再展示口径说明（price_basis / price_basis.general、rebate_estimate 与入账说明三句，负责人 2026-11-05 r13），说明放进帮助中心文章「价格与返利说明」（编排补全的默认）；列表页的「每屏底部一次 + 单卡 i 图标」与分享海报、中间页、文案的口径句照旧（列表页照旧经 Jev 判断，§3.3 第 17 项）；BR-PRICE-17 细则一例加注。BR-PRICE-21：三态里的「无返利」不再出卡；购买按钮文案改为一行「购买预估返 ¥x」「购买可返利」「登录查看返利」（负责人 2026-11-05 改定拍板第二批 TRADE-21 的按钮文案）；细则「进店」由 P1 候选改为商品详情的店铺入口（点击时转链、来源可切换、不加进店前提示、拿不到带用户归因的店铺链接就不显示，开关默认关），「依赖平台能力」补店铺推广链接并补登 15 §15.2。§3.3 第 6 项同步，新增第 17 项（列表页口径说明，Jev 判照旧）。同日对抗审查后：细则「进店」里授权被拒或失败时不提供无返利进店、转链失败不改跳没有推广参数的店铺页、不弹进店前提示与 JumpTip 改记为负责人决定（「确保转链即可」）；登录与授权的顺序、不登记 link、进店点击暂不作找回证据标为第 ② 类的代理默认（Jev 判断见变更记录 §8.2）；`LinkLanding` 的「购买」标为代理补全的默认。同日第二批审查修改：BR-PRICE-08 收藏夹改为不出无返利商品的卡，只在列表顶部给汇总提示与【清除】（不出卡依负责人 r11，提示形式与清理入口是代理补全的默认；同日回写的「按已失效写法置灰」作废），正文与场景表把收藏夹与粘贴、深链分开写；检索过滤清单补热销榜，名次按过滤后连续编号（代理补全的默认）；细则「无返利不出卡」写明素材淘礼金首版按 unknown 处理时有返利照常出卡、无返利不出卡（BR-TEXT-15）；BR-PRICE-21 细则「进店」的来源切换归 `config.business`、留审计。同日审查后（详情显示的残留与矛盾）：BR-PRICE-04 正文、验收与细则「商品详情的券标签」补规格限定语（BR-PROD-04 已确认，只定位置）与京东 PLUS 提示（BR-CALC-17，Jev 判在这一行显示）的位置，BR-PRICE-03 细则照常显示的例外同步；BR-PRICE-05 正文与细则的客服口径统一为「预估返后价」叫法只留在接口文档、客服不主动使用；BR-PRICE-11 正文里的原写法移到细则「取代」、「来源」补本次变更记录；BR-PRICE-21 正文「不显示返利金额的页面」一句写明分享中间页待 规划/12 §9.3 L-16，细则末行改为「已同步 2026-10-01」。各条状态不变，没有新增条目。同日收尾审查后：BR-PRICE-08 热销榜过滤标为依负责人 r11（不再标代理默认），名次改为沿用频道原位次、被过滤的名次空缺（取代同日「过滤后从 1 连续编号」：顶部说明「名次与销量来自平台」须如实，负责人 2026-10-05），默认值把收藏夹不出卡（负责人）与汇总提示、【清除】（代理默认）分开写，「从收藏夹选」补没有可选商品时只出汇总提示，淘礼金池的无返利写法标 D7 后续接入、首版不出现，素材淘礼金一句改为「随 D7 后续接入启用」；BR-PRICE-03 正文与细则的列表页补列热销榜、收藏夹，照旧的理由改为「列表形态没改、只是详情页不再渲染，按 r8 组件一致本可一并去掉，Jev 判照旧」（§3.3 第 17 项同步）；BR-PRICE-04 细则的京东 PLUS 提示只留位置，开关与 Jev 判断只在 BR-CALC-17；BR-PRICE-21 正文「`LinkLanding` 等」改为只指 `LinkLanding`，细则「进店」不出待跟单卡改标为变更记录 §8.2 第 2、3 项推出的代理默认、补不上报 link_jump，例外指针补 BR-ATTR-05。各条状态不变。

2026-11-05 商品详情 v3 审查后（平台依赖与归因例外；`docs/changes/20261105-商品详情v3定稿.md` §3、§8.2 第 8 项）：BR-PRICE-04 细则「依赖平台能力」由「无」改为写明商品详情券标签的结束时刻取数依赖 CAP-TB-02、CAP-JD-02、CAP-PDD-02，补登 15 §15.2；细则「商品详情的券标签」加一句：该平台券结束时间字段的含义与时区在 规划/09 实测登记前不下发结束时刻、只显示「¥y 券」（开关 `detail.coupon_end.enabled.<platform>` 默认关；00 §8 第 ② 类对外承诺，按 规划/11 §7.1 交 Jev 判定）。BR-PRICE-21 细则「进店」两处补指针：不带 scene、不登记 link 的例外写进 BR-ATTR-08 正文，不弹 JumpTip、不出待跟单卡的例外写进 BR-ATTR-21 正文。状态都不变，没有新增条目。

2026-11-14 下架卡购买按钮的写法澄清（编排裁定 D10-1646，00 §8 第 ① 类，不改取值）：BR-PRICE-14 细则「下架卡不再显示价格与返利」写「只显示商品图、标题、『商品已下架』与【搜相似商品】」，BR-PRICE-08 细则「搜相似商品」又写「购买按钮不可点」，两处字面像矛盾。现补一句：购买按钮保留、不可点，按钮文字就是状态字「商品已下架」。（这一句已被下文 2026-12-06 一段取代。）

2026-11-23 后台二次验证三档（`docs/changes/20261123-后台二次验证三档.md`，00 §8 第 ② 类，负责人 2026-11-22 拍板、2026-11-23 确认，编排裁定 D10-2583、D10-2760）：BR-PRICE-21 细则「进店」：切换 `shop.entry.source.<platform>`（权限点 `config.business`）不再要动态码，照旧写审计。各条状态不变，没有新增条目与错误码。

2026-11-26 同类实践对照补缺合并后补（`docs/changes/20261126-同类实践对照补缺.md` §4，00 §8 第 ① 类，不改取值）：BR-PRICE-08 细则「无返利原因」补「收藏并稍后提醒」入口的位置与交互（弹窗里「查看说明」旁的文字入口，不加第三个按钮），与 BR-TEXT-03 细则对齐。状态不变，没有新增条目与错误码。

2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`，00 §8 第 ② 类：负责人 2026-12-04、2026-12-06 确认）：BR-PRICE-14 细则「下架卡不再显示价格与返利」与 BR-PRICE-08 细则「搜相似商品」的按钮一句照定稿 `ProductOffShelf-v3` 改写（原购买按钮的位置换成【搜相似商品】，不再留不可点的购买按钮；下架卡主体仍可点进下架态详情），取代 2026-11-14 那一句；BR-PRICE-08 细则补「残缺卡不出」（网格卡的过滤与列表卡的区别）；BR-PRICE-21 细则「进店」补没装平台 App 与降级时的处理（写法在 BR-ATTR-27 细则）。只改展示与入口，不改判定、报价快照、返利金额与归属。状态不变，没有新增条目与错误码。

2026-12-08 App 界面第 3 批回写（`docs/changes/20261208-App界面第3批回写.md`；负责人 2026-12-07 改定做第 3 批，2026-12-08 定 D-26 选 A；其余几项是第 3 批画板定稿带出、代理按编排给的默认回写，00 §8 第 ① 类）：BR-PRICE-11 细则加一项——App 内链接落地页的价格时间一行常驻（D-26，文案键 BR-TEXT-14 表 C `link_landing.quoted_at`），商品详情仍按正文正常态不显示；BR-PRICE-13 细则加一句指针——确认框点【取消】后的轻提示补登键 `buy.cancelled.price_updated`（第 1 批购买流程原句）；BR-PRICE-10 细则与 BR-PRICE-17 细则的例写明 `material_ref` 没有卡下文字、由卡内「素材参考价」那一行承载（X-63）；BR-PRICE-21 细则「进店」写明该平台转链开关关闭时 `shop_entry` 为 false、不出【进店】（X-44）。只改展示与入口，不改判定、报价快照、返利金额与归属；状态不变，没有新增条目与错误码。

2026-12-09 商品卡去掉无返利、下架、失效三类状态（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`，00 §8 第 ② 类：负责人 2026-12-08 在 App 界面改进稿「商品卡」画板上批注去掉「无返利」「已失效」「点购买时才发现下架」几种卡，2026-12-09 在对话中确认改进稿 D-30「正常跳转」、D-31～D-35 按推荐，按 §8 直接回写）：BR-PRICE-13 正文与细则——点购买复核时返利由 >0 变为 0（含按分向下取整算出 0 分），open 仍返回 200、形状不变，客户端不弹确认、不出提示、不写无返利，照常外跳，和返利大于 0 时走同一条路（D-30）；界面不显示 0——原处返利不改成 0、这次使用里不记，价格变动、券失效或淘宝领不到券同时返利为 0 时照常出确认框、框里只比价格，换卡时返利一格保留原显示值——是代理按 D-30「正常跳转」推出的默认，正文与细则都这样标，请负责人过目；原返利归零弹窗作废、移到细则「取代」；客服话术补「点进去返利没了」；细则「比价预判的取数身份」拼多多那一半作废，「取消后的轻提示」只用 `buy.cancelled.price_updated`。BR-PRICE-14 正文与细则——点购买时下架（30141）不再画下架卡：列表卡收起、顶部轻提示带【搜相似商品】，详情保留标题、下面一句提示，Agent 不改历史卡、在对话末尾追加提示；券失效同时返利为 0 时框里不提返利（代理按 D-30 推出的默认）；补各平台下架与不可推广的归类依赖（CAP-TB-02、CAP-JD-02、CAP-PDD-02）；细则「下架卡不再显示价格与返利」作废。BR-PRICE-07 正文与细则——拼多多下单前不做比价预判，比价只在订单侧按 BR-CALC-16 标注（D-33），细则「拼多多的比价预判」与开关 `rebate.pdd.compare_precheck.enabled` 作废。BR-PRICE-08 正文与细则——点购买复核时返利为 0 按 BR-PRICE-13 照常外跳、不换卡；收藏夹里无返利和联盟查不到的收藏都不出卡，顶部一句「有 N 件收藏的商品暂时看不到」与【清除】，清除前先确认（D-32 选 A，取代「有 N 件收藏的商品暂无返利」与置灰「已失效」）；场景表删比价一行、加返利为 0 照常外跳一行；细则「无返利原因」（比价无返利弹窗、原因行、【看看相似商品】、「收藏并稍后提醒」）整节作废，no_rebate_cause 不再下发；细则「搜相似商品」：识别时就已下架只出一句「商品已下架」与【搜相似商品】、取不到标题时换成【用商品名搜索】（D-31），点购买时下架改为轻提示与详情一句提示上的【搜相似商品】，补京东 30121 改给【搜相似商品】（D-35 c）。BR-PRICE-21 正文与细则——删去「点击时才变成无返利的卡用「去购买（无返利）」」，佣金为 0 按 BR-PRICE-13、转链失败按 50303。§3.3 第 16 项作废。返利计算不变（D-34 选 A，BR-CALC-08 不改，界面上的返利最少是 ¥0.01）；30141、30143 的码值与含义不变；粘贴识别时的「这件商品暂无返利」与出故障时的【仍去购买（无返利）】照旧（D-35 a、b）。复核后补：详情里【搜相似商品】在原购买按钮的位置（照改进稿画板），这一写法只放在 BR-PRICE-08 细则「搜相似商品」的「按钮」一项，BR-PRICE-14 正文与细则改为摘要加指针；「搜相似商品」第 4 种（京东 30121）的排法同第 3 种（Agent 场景同样与「换一批」并列，用户粘贴进对话的查返利卡两种都只带【搜相似商品】），「不动原卡」补第 4 种；「点击后」第 2 种取不到标题时【用商品名搜索】按 30132 的规则预填、深链与直接打开详情留空（照改进稿画板）；BR-PRICE-14 细则「点购买时下架怎么显示」补「这次使用里不再出现这件商品」（代理照改进稿补全的默认）。各条状态不变，没有新增条目与错误码。

2026-12-09 外部链接没有返利要明说（负责人 2026-12-09 补充逻辑：凑狸采集、更新的商品基本都有返利，但用户在淘宝、京东复制没有返利的商品链接到凑狸打开、转链失败的，要提示没有返利；`docs/changes/20261209-粘贴外部链接转链失败提示没有返利.md`。00 §8 第 ② 类，负责人在对话中明确说明、按 §8 直接回写，把这句话接到已有的「这件商品暂无返利」上，不新写字；标「代理默认」的几项请负责人过目，D-36、D-37 负责人 2026-12-17 都定为 A，见 14 §14.10）：BR-PRICE-08 正文、场景表与细则——外部链接识别、深链与链接直达详情时联盟答不可推广（BR-PROD-05 结果分类 ④）同样只提示「这件商品暂无返利」；细则「无返利不出卡」补一次复制几条时不出卡的每件各出一行、可带标题（单件不显示标题的明写例外，代理默认）；细则「搜相似商品」第 1 种取不到标题时也换【用商品名搜索】，新增第 5 种 30148「商品不可推广」（外部链接来的卡与从外部链接进入的详情点购买时，排法同第 4 种、提示句「这件商品暂无返利」、只带【搜相似商品】，取不到标题时换【用商品名搜索】（同第 1 种，代理默认）；自家商品流同第 3 种、提示句换成「这件商品暂无返利」，D-36 选 A，负责人 2026-12-17 定）；拼多多直链 amount_unknown 加开关打开前先用非多多进宝商品录样的前提，并写明直链转链时联盟答不在推广回 30148、按第 5 种提示（都是代理默认，请负责人过目；不改 TRADE-08 结论）；以 no_rebate 身份发起的 open 遇到不推广跳不带推广参数的商品页、不回 30148。BR-PRICE-13 正文加一句：联盟明确答不在推广不算转链失败、不用 50303。BR-PRICE-14 正文把下架与不可推广拆开（不可推广不归 30141），只加一句指向第 5 种。D-30、D-31、D-35 的结论不变，自家商品流的去状态做法不变。各条状态不变，没有新增条目；新增错误码 30148（13 §13.11）。
