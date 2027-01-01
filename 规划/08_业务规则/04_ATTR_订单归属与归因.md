# 08 业务规则 · 4. 订单归属与归因（BR-ATTR）

返回 [README](README.md)（使用规则、术语表、规则索引）

## 4. 订单归属与归因（BR-ATTR）

本节规定：订单归到 App 与用户（推广位白名单、relation_id/归因参数）、自购分享判定、时间窗口、来源回填、未归因池与找回、流水线黑名单、外跳路径与未安装降级、花卷云侧过滤与 AF-07 双向验证。共 32 条（已确认 8、默认假设 14、待决策 0、待验证 6、废弃 4）。

原先写在这里的 42 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改，效力不变，其中有的仍在说明正文怎么读。新的说明不再写在开头，也不再加进附录（00 §8）。

订单状态一律按 BR-FUND-01 的双状态书写：`platform_status`（平台订单状态）+ `rebate_status`（返利状态）。与 规划/04 单一 order_status 的对应见 BR-FUND-01 细则「与单一 order_status 的映射」（例如 PAID ↔ (PAID, ESTIMATED)，INVALID ↔ (任意, VOID)）；本主题前稿引用的 04 §4.1 迁移编号对应为：O2 ↔ P2（付款，含预售付尾款），O11 ↔ R3（未归因订单找回通过 / 管理员变更）。按 C-01 默认处理，已由负责人确认 2026-09-30。

### 4.1 规则一览

| 编号 | 规则 | 状态 | 影响面 |
| --- | --- | --- | --- |
| BR-ATTR-01 | **归因流水线顺序**<br>每条联盟子订单在同步拉到时（首次出现，或 content_hash 变化时），必须在同一事务内按固定顺序判定并写库；判定先于写库：① 的 App 归属与 ⑦ 的迁移表判定（见本条「乱序」段）都在写订单之前完成，再按判定结果 upsert 订单（① 失败、表外事件与倒退时不落 orders 的列，02 §5.2）。顺序：① App 归属（BR-ATTR-02，含同步起点过滤；归因时点 attr_at 见 BR-ATTR-25）→ ② 用户归属（BR-ATTR-06/07，只在 user_id 为空时执行）→ ③ 黑名单（BR-ATTR-26）→ ④ buy_type（BR-ATTR-08）→ ⑤ 来源回填（只在本次同步把 user_id 由空写为非空时执行，见 BR-ATTR-15）→ ⑥ 分佣快照（见下）→ ⑦ 状态迁移（platform_status、rebate_status，按 BR-FUND-01）+ 领域事件入队（与状态迁移同一事务）。① 失败：不入库，只计数；② 失败：入库进入未归因池（BR-ATTR-16，rebate_status=UNATTRIBUTED），继续执行 ③④⑦，跳过 ⑤⑥。⑥ 排在 ⑦ 之前只是编号，⑥ 的条件按本次 ⑦ 迁移后的 platform_status、rebate_status 判断：同一事务内先做 ⑦ 的迁移、再按迁移结果生成快照（02 §5.2），最终结果与上面的顺序相同。<br><br>⑥ 分佣快照（生成时点按 BR-CALC-10）：子订单首次同时满足「已归因到用户（user_id 非空）」与「platform_status ∈ {PAID, RECEIVED, SETTLED} 且 rebate_status ∉ {VOID, CLAWED_BACK}」（即单一 order_status 的 PAID/RECEIVED/CREDITED/SETTLED）时，在该次处理的同一事务内生成，只生成一次（commission_splits 以 order_id 唯一）。三种来源（同步归属、找回通过、管理员变更）规则相同。platform_status=DEPOSIT_PAID 时不生成、不计预估；预售单在付尾款（BR-FUND-01 P2）且已归因时生成。未归因订单（user_id 为空）在管理员变更时 rebate_status 已为 VOID → 只写 user_id 与 user_basis，不生成快照（BR-FUND-01 R3b；未归因订单不会进入 CLAWED_BACK，BR-CALC-10；找回不受理 VOID 订单，BR-ATTR-17 ④c，负责人 2026-10-03 资金规则对齐决-07 选 A）；已归属订单（user_id 非空，不论 rebate_status）后台不提供改给其他用户（BR-ATTR-31，负责人 2026-10-18）。快照中本人等级、上级等级与直推上级取 paid_at 时刻的值（BR-CALC-12；预售单 paid_at 为付尾款时刻），分佣规则版本见 BR-CALC-11；因此入库、找回、管理员指派的时刻不影响快照结果。未归因订单不生成快照。<br><br>user_id 只在三个时点写入：首次归属成功、找回通过、管理员指派未归因订单（BR-ATTR-20）。已有 user_id 的订单在后续同步中不重跑 ②，也不覆盖 pid、relation_id、sub_union_id、custom_params；新值与库内不同时，写 order.attr_param_changed 事件并发 P2 告警，其余字段照常更新。<br><br>并发：同一子订单的同步处理、找回通过、管理员变更都必须先取 pg_advisory_xact_lock(hash(platform, sub_order_id))，三者用同一把锁，拿到锁后重读订单再写。<br><br>乱序：平台订单更新时间（platform_modified_at）是否可靠、是否单调，由 09 逐平台核实，结果写入配置 attr.mtime_ordering.&lt;platform>（默认 false）。配置为 true 时：新数据的 platform_modified_at &lt; 库内值 → 丢弃，不改任何字段；两者相等且 content_hash 不同 → 照常处理；平台没有返回该字段 → 按 content_hash 处理，并累加 order_sync_no_mtime(platform, date)。配置为 false 时不丢弃，只看 content_hash 是否变化。两种配置下，状态迁移都要经过 BR-FUND-01 迁移表校验（platform_status P1–P15、rebate_status R1–R14（含 R3a、R3b、R5a、R9b））：判定先于写库，先按迁移表判定本次事件再写订单；平台状态倒退（例如 platform_status 由 SETTLED 回到 PAID）按 P10 不迁移、写待处理表并告警，整条报文不落 orders 的任何列（负责人 2026-10-03 资金规则对齐决-12 选 A）；迁移表外的事件一律拒绝，同样不更新订单的任何列；与当前状态相同不算表外事件（P15），本次报文的其余数据照常处理。倒退与表外两种情况都记 order.illegal_transition 事件，与待处理表记录在本次事务内写入并提交。 | 默认假设 | orders（platform_modified_at、attr_at、platform_status、rebate_status）；order_status_history（field=platform/rebate）；commission_splits（BR-CALC-10）；领域事件任务（同事务入队）；订单同步 worker（05 B1-08）；配置 attr.mtime_ordering.&lt;platform>；事件 order.attr_param_changed、order.illegal_transition；02 §7.3 归因流水线图；BR-FUND-01 P2、P10–P15、R1–R3（原 04 §4.1 O2、O11）；验收用例：乱序、重复同步、未归因重跑、预售快照 |
| BR-ATTR-02 | **App 归属：推广位白名单**<br>一笔订单属于本 App，当且仅当它的推广位命中 union_pids 中 app_id=本 App 的记录，status 为 pending、active、retired 都算。匹配键：淘宝 (platform, union_account_id, site_id, adzone_id)；京东 (platform, union_account_id, positionId)；拼多多 (platform, union_account_id, pid)。淘宝订单 adzone_id 命中、但 site_id 不符时不入库，reason='SITE_MISMATCH'，并发 P1 告警。完全不命中的订单不入库，reason='PID_NOT_OURS'。命中、但 attr_at（BR-ATTR-25）早于 union_accounts.sync_start_at 的订单不入库，reason='BEFORE_SYNC_START'。sync_start_at 取本 App 在该联盟账号下第一个推广位的创建时刻，不取对外上线日。<br><br>丢弃计数：写 order_sync_drop_keys(platform, sub_order_id, reason)（留存见 BR-ID-30 ⑭），同一个键已经存在时不重复计数；第一次写入时，order_sync_drops(platform, date=attr_at 的 +08:00 日期, reason) 加 1。<br><br>推广位 status：pending（已登记、未转链，见 BR-ATTR-28）→ active（可以转链）→ retired（停止新转链，仍留在白名单里）。union_pids 不得物理删除。新增或修改白名单必须由 super 角色操作，做二次验证（sudo，属「改推广位 PID」，BR-ID-34），并写审计。转链时，推广位必须按 app × platform × pid_scene 从 union_pids 读取 status=active 的记录，不得写死在代码里。 | 默认假设 | union_pids（status: pending/active/retired；淘宝 site_id）；union_accounts.sync_start_at；order_sync_drops、order_sync_drop_keys 表；后台 union-pids 页面（super + step-up）；订单同步 worker；审计日志；验收用例 AF-07 |
| BR-ATTR-03 | **双品牌隔离（原则）**<br>新 App 在淘宝、京东、拼多多各自使用独立的媒体和推广位，任何推广位都不得与优券汇共用；淘礼金推广位也不得与本 App 的其他推广位共用。<br><br>不得调用花卷云 dhcc.oauth.link.\*、dhcc.oauth.order.\* 为新 App 转链或拉单。用户、关系链、余额、积分不跨 App 共享；同一个人可以在两个 App 各注册一次；登录后 app_id 只能从 token 读取。<br><br>本条只管隔离原则（来自已确认决策 D1）。防止同一订单在两个 App 同时返利所依赖的花卷云侧过滤机制、pending → active 关卡与 AF-07 双向验证，依赖未实测的外部行为，拆到 BR-ATTR-28（待验证）维护。 | 已确认 | 所有业务表 app_id；union_pids（独立推广位）；后台推广位新增流程；花卷云侧过滤与放量前置条件见 BR-ATTR-28 |
| BR-ATTR-04 | **共用联盟账号可靠性**<br>MVP 默认新 App 与优券汇共用联盟推广者账号，只新建媒体和推广位。某个平台要对外放量（BR-PROD-10 细则「转链与搜索不设开关」），必须先在 W1 真机验证通过该平台对应的条目：淘宝 06 Q-G1——同一淘宝买家在两个媒体备案后 relation_id 是否相同，订单里的 adzone_id 是否总能区分 App；拼多多 06 Q-G7——两个 App 授权后 custom_parameters 是否互相覆盖；京东 06 Q-G6——订单能否原样回传 subUnionId（含 n_ 前缀）。<br><br>判定标准：<br>- 淘宝 06 Q-G1：3 组订单中任意 1 笔 adzone_id 缺失或串位 → 不通过。<br>- 拼多多 06 Q-G7：两个 App 都授权后，3 组订单中任意 1 笔的 custom_parameters 不是下单 App 的值 → 不通过。<br>- 京东 06 Q-G6：按端分别验证（App 原生唤起、H5、scheme、鸿蒙），每端 3 笔。某个端出现任意 1 笔 subUnionId 缺失或被截断 → 该端不通过：该端改为不外跳，或提示用户换端，其他端照常放量。App 原生唤起不通过时，京东整体判为不通过。<br><br>整个平台验证不通过时，该平台改为新开联盟账号（由负责人拍板，代价是高级权限要重新申请）；改完之前该平台不对外放量，其他平台不受影响。 | 待验证 | 06 Q-A4、Q-G1、Q-G6、Q-G7；09 平台能力验证表；京东分端外跳降级配置（contracts/apps.json）；union_accounts |
| BR-ATTR-05 | **归因身份只由服务端注入**<br>UnionIdentity（推广位、relation_id、subUnionId、custom_parameters、sid）只能由 linking 模块根据 token 中的 user_id 和请求的 scene 构造。客户端、Agent 模型、外部入口传入的身份字段一律忽略，Adapter 不接受外部身份。每次转链或出卡都必须登记 link_id，并在 links.identity_snapshot 中固化 {user_id, platform, pid, pid_scene, 归因参数, agent_session_id}。例外：商品详情进店（`POST /v1/products/{product_key}/shop/open`，BR-PRICE-21 细则「进店」）不带 scene、不登记 link、不写 identity_snapshot，由 linking 模块按当前用户 token 注入 self_buy 推广位与归因参数，客户端传入的身份字段同样忽略（见 BR-ATTR-08 例外；2026-11-05，代理补全的默认，`docs/changes/20261105-商品详情v3定稿.md` §8.2 第 2 项）。<br><br>POST /v1/links/{link_id}/open 的处理规则：<br>① pid_scene=share 的链接，任何人（包括未登录用户）都可以打开，使用快照里分享者的身份。例外：当前登录用户等于 snapshot.user_id 时，按 BR-ATTR-11 处理（改走自购位）。<br>② 其他链接，快照 user_id 等于当前登录用户，或为空（游客 link）时按当前用户打开；为空时写 links.user_id=当前用户（只写一次），不校验 device_id。<br>③ 登录用户打开别人的非分享链接时，服务端用当前用户身份、按同一 scene 重新登记 link_id 并转链，不得使用原链接主人的身份。当前用户在该平台未授权时，返回 30101（淘宝）或 30111（拼多多）+ auth_url，state 绑定新登记的 link_id。原链接 pid_scene=taolijin 时，不为当前用户创建淘礼金，改按 scene=detail 走自购位重新转链，并提示“该淘礼金仅限原用户使用”。比较基准沿用原 link 的 quoted_final_price_fen（BR-PRICE-12），响应带 new_link_id。<br>④ 未登录用户打开非分享链接 → 返回 10001。<br>⑤ link_id 不存在或不属于本 App → 30144。<br>open 的归属校验只在本条维护；BR-AI-11、BR-PRICE-12 引用本条（G-08）。<br><br>转链结果与有效期：每次 open 都按 identity_snapshot 取转链结果。转链结果可以缓存，有效期、身份与命中条件见细则「缓存键」（禁止跨用户复用，缓存不替代授权校验；负责人 2026-10-23 已确认，R-12）；缓存未命中时实时转链。<br><br>**2026-10-03 淘宝（docs/changes/20261003-淘宝转链改客户端百川.md；2027-01-01 负责人改为点击时由服务端转链，docs/changes/20270101-核心功能不设开关.md）**：platform=taobao 时 open 下发百川打开指令：服务端照上文 ①–⑤ 做归属校验与授权校验，按 identity_snapshot 构造 UnionIdentity（pid 按 pid_scene 取 active 推广位，relation_id 取快照 user_id 的 active 绑定），用它转成我方推广链接写入 jump 的百川步骤；转链失败或没给链接时退回 openByCode，由客户端百川 SDK 完成淘客转链（路径与降级见 BR-ATTR-27 淘宝行）。客户端只原样执行指令，不得替换或补填 pid、relation_id；本条「转链结果」「转链缓存」对淘宝指已下发的打开指令（缓存按细则「缓存键」）。open 照常写 link_log（event=open，result_code=0 表示指令已下发），点击证据口径不变；SDK 是否拉起成功只看 link_jump 上报。京东、拼多多不变。links.expire_at 只表示本次返回给客户端的联盟 URL 可以直接使用的期限：自购和 Agent 链接为登记后 15 分钟；分享链接为登记后 7 天，对应分享文案里的口令或短链（联盟口令、短链的实际有效期待 09 核实）。expire_at 不限制 link_id 被 open：过了 expire_at 仍然可以 open，沿用同一个 link_id，不续期、不新登记，按快照实时转链，link_log 记 expired=true。<br><br>按快照转链前，先校验快照 user_id 的授权：淘宝需要 active 绑定（分享链接另要求 relation_id 与生成分享时相同，见细则「别人的分享 link 不可用」），拼多多需要备案有效，京东不校验。分享链接校验不通过时，返回 30102（淘宝）或 30111（拼多多），H5 中间页统一显示“分享链接已失效，请联系分享者重新分享”。<br><br>淘宝授权回跳用的 state 绑定待继续的 link_id，有效期 10 分钟；回跳时必须校验 link_id 属于当前用户。 | 默认假设（细则「缓存键」已确认，负责人 2026-10-23） | links.identity_snapshot、expire_at 语义；POST /v1/links/convert；POST /v1/links/{link_id}/open（分享链接可匿名打开）；POST /v1/products/{product_key}/shop/open（进店，按当前用户注入、不登记 link，2026-11-05）；Agent register_links；转链缓存 Redis 键；错误码 10001、30101、30102、30111、30144；open 响应 new_link_id；links.user_id（游客 link 首次登录回写）；BR-AI-11、BR-PRICE-12（引用本条）；H5 分享中间页失效态；验收用例：跨用户打开链接、分享链接过期后打开 |
| BR-ATTR-06 | **用户归属参数格式**<br>每个用户注册时生成 attr_code：8 位 [0-9a-z] 随机串，在本 App 内唯一（建唯一索引），生成后不再改变。联盟参数里只放 attr_code，不放 user_id。<br><br>转链时，归因参数按以下格式注入：<br>- 淘宝：relation_id 取该用户在本 App + 该联盟账号下 status=active 的绑定。没有绑定时返回 30101 + auth_url，绑定已失效时返回 30102；不得不带 relation_id 转链。例外：open 请求 no_rebate=true（BR-ID-18）时不带 relation_id，也不做绑定校验（用 self_buy 位，BR-ATTR-08）。special_id 在 MVP 只存储、不使用。<br>- 京东：subUnionId = "n_{attr_code}"；attr.click_code.jd=true 时为 "n_{attr_code}_{lk}"（BR-ATTR-15）。no_rebate=true 时不带 subUnionId。用户键方式由开关 attr.jd.user_key_mode ∈ {sub_union_id, private_position, claim_only} 决定，默认 sub_union_id；另两种为 CAP-JD-05 不通过时的降级，见下方“京东降级”。<br>- 拼多多：custom_parameters = {"app":"n","uid":"&lt;attr_code>","sc":"&lt;pid_scene>","lk"?:"&lt;lk>"}，lk 只在 attr.click_code.pdd=true 时出现（BR-ATTR-15）；2026-11-25 起拼多多转链一律带 lk，不受该开关约束（BR-ATTR-08 拼多多单推广位）。首次转链前必须完成授权备案，否则返回 30111。no_rebate=true 时不带 custom_parameters.uid 与 lk，也不做备案校验（不带 uid 能否转链待 CAP-PDD-06 核实）。<br><br>京东降级（attr.jd.user_key_mode，由负责人按 CAP-JD-05 结论切换）：<br>- private_position：subUnionId 未获批时，用私域推广位（position.create unionType=3）给每个用户分配 1 个 positionId 作用户键，映射存 user_union_positions(app_id, user_id, platform, union_account_id, position_id, created_at)，唯一 (app_id, platform, position_id) 与 (app_id, user_id, platform)。首次京东转链时分配。私域推广位视同 pid_scene=self_buy、status=active 计入 BR-ATTR-02 京东白名单（匹配键 (platform, union_account_id, positionId) 同时查 union_pids 与 user_union_positions），buy_type 按 BR-ATTR-08 ① 判 self（scene_basis=pid）；该模式下 BR-ATTR-15 ② ③ 不按 pid_scene 过滤（同 fallback 位）；京东分享（scene=share）不可用，京东分享入口隐藏（已确认：2026-10-06 代理按 规划/11 §7.1 用 Jev 判断，置信度 0.86）。上限每联盟账号 5000 个（来源 09 CAP-JD-05，共用账号时含优券汇已占用数，待实测）。用户键解析：订单 positionId 反查 user_union_positions 得 user_id，不看 subUnionId。已分配数达到上限后，新用户不再分配，这些用户的京东转链改走 claim_required：用 self_buy 位、不带用户键，订单进未归因池，只能经订单找回（BR-ATTR-17）认领（找回 2026-12-18 起停用，00 D14：这条兜底没有了，要用到 claim_only 时另定办法），京东商品卡与订单页显示 BR-TEXT-14 claim_required 文案。<br>- claim_only：私域推广位也不可用时，全部京东用户按上述 claim_required 处理，订单只做 App 归属（positionId）。<br>- 京东转链接口（拍板第二批 TRADE-11）：默认 common.get（APP 媒体 + siteId；投放应用须与 siteId 备案一致，否则订单判无效，09 CAP-JD-05）；W1 对 common.get 与 bysubunionid.get（社交媒体）都实测，按 subUnionId 在哪个接口可用（转链可传、订单原样回传）定最终接口，结论写入 09 CAP-JD-05。<br><br>订单入库时的解析规则：<br>- 京东（user_key_mode=sub_union_id）：subUnionId 必须匹配 ^n_([0-9a-z]{8})(?:_([0-9a-z]{1,16}))?$，第二个捕获组是 BR-ATTR-15 的 lk。private_position 模式按上方“京东降级”用 positionId 反查。<br>- 拼多多：custom_parameters 必须能解析为 JSON 对象，app=="n"，uid 是 8 位 [0-9a-z] 字符串；uid 为 JSON number 类型时按解析失败处理；lk 字段可缺省，存在时作为 BR-ATTR-15 的 lk。<br>- 按 attr_code 能反查到本 App 已存在的用户，才算解析成功。<br><br>解析失败或反查不到时，订单进入未归因池，并累加 attr_param_invalid(platform, date)，这个计数只统计京东和拼多多。淘宝 relation_id 为空或找不到绑定时，累加 attr_binding_miss(platform, date)。美团 sid 格式见 4.3 第 4 条。 | 待验证 | users.attr_code（唯一索引）；UnionIdentity 构造（linking 模块，含 no_rebate 例外）；orders.relation_id / sub_union_id / custom_params；union_bindings；user_union_positions（新增，京东降级）；配置 attr.jd.user_key_mode、attr.click_code.&lt;platform>；错误码 30101、30102、30111；订单同步解析；计数 attr_param_invalid、attr_binding_miss；京东转链接口按 CAP-JD-05 实测定（拍板第二批 TRADE-11） |
| BR-ATTR-07 | **淘宝按付款时点绑定归属**<br>淘宝订单的 user_id，取 union_bindings 中同时满足以下条件的那条绑定的 user_id：app_id=本 App；union_account_id=订单所属联盟账号；relation_id=订单上的 relation_id；bound_at ≤ attr_at（BR-ATTR-25）；归属截止时刻 attr_end_at 为空，或 attr_at &lt; attr_end_at。attr_end_at = COALESCE(cooldown_until, released_at)：释放的绑定（注销释放、后台重置授权，BR-ID-20）在释放时写入 cooldown_until = released_at + bind.rebind_cooldown_days（BR-ID-19）；active、invalid、blocked 绑定两者都为空，区间不封闭。所有有 bound_at 的绑定都按这个区间参与判定，不看当前 status，包括已 released 的，这样同步晚到的历史订单也能归属。<br><br>命中多条：user_id 相同时，归属该用户；user_id 不同时，不归属，订单进未归因池，写 order.attr_binding_conflict 事件并发 P1 告警。找不到绑定：进未归因池，并累加 attr_binding_miss。订单上的 relation_id 原样存入 orders.relation_id；重新授权或绑定释放之后，历史订单不改归属。<br><br>用户淘宝授权一次绑定、永久有效，不提供用户自助换绑，绑定只在注销时释放（拍板第二批 §8 ADD-01）；唯一性、释放后冷却与恢复见 BR-ID-19；冷却天数 bind.rebind_cooldown_days 须 ≥ attr.click_window_days.taobao（BR-ATTR-13；该值核实前下限暂取 30 天），保证释放前点击、冷却期内付款的订单仍落在原绑定区间内。 | 已确认 | union_bindings（bound_at、released_at、cooldown_until）；绑定状态机与错误码 30151（BR-ID-19；30152 随取消换绑废弃）；orders.relation_id；订单同步用户归属步骤；事件 order.attr_binding_conflict、计数 attr_binding_miss；资损对账：订单归因键与付款时点有效绑定 |
| BR-ATTR-08 | **自购与分享判定**<br>转链请求的 scene 必填；scene 缺失或不在枚举内时，返回 20001，不转链。例外：商品详情进店（`POST /v1/products/{product_key}/shop/open`，BR-PRICE-21 细则「进店」）不带 scene、不登记 link，服务端固定用 self_buy 推广位与当前用户的归因参数（2026-11-05，代理补全的默认，`docs/changes/20261105-商品详情v3定稿.md` §8.2 第 2 项）。服务端由 scene 推出 pid_scene：search/detail/home_card/feed/clipboard/h5/push → self_buy；agent → agent；share → share；taolijin → taolijin。fallback（兜底）推广位不用于转链，只作白名单保留位：申请后登记进 union_pids，万一有订单落在兜底位上，按下方 ② ③ 判定 buy_type（拍板第二批 TRADE-19）。no_rebate 购买（BR-ID-18）用 self_buy 位、不带用户参数，也不做绑定或备案校验（BR-ATTR-06 的例外）。<br><br>订单的 buy_type 按以下优先级判定：<br>① 订单推广位在 union_pids 中的 pid_scene 不是 fallback 时，直接取这个值（scene_basis=pid）。<br>② 推广位 pid_scene=fallback 时，读取订单参数中的场景（拼多多 custom_parameters.sc），取值在 {self_buy, agent, share, taolijin} 内时采用（scene_basis=param）。<br>③ 以上都取不到时（包括 sc 缺失、取值非法、sc=fallback），buy_type=self，scene_basis=fallback。<br><br>**拼多多单推广位**（负责人 2026-11-25 确认，编排裁定 D10-2970 第 6 条，`docs/changes/20261125-负责人确认项回写.md` §3）：拼多多只用一个推广位——上述各 scene 的转链与商品查询（BR-PROD-07 查询专用）共用同一个 active 推广位（即该 App active 且 pid_scene='self_buy' 的那一行，D10-3583）；转链时照常由 scene 推出 pid_scene 并记在服务端登记的 link 上，拼多多转链一律带 lk（不受 attr.click_code.pdd 开关约束，BR-ATTR-15）。拼多多订单的 buy_type 不按上面 ①–③ 判，而以服务端转链时登记的 link 为准：订单回传的 custom_parameters.lk 在本 App 登记的 link 里找到一条，且同时满足 ⓐ 该 link 的 user_id 等于本单按 uid 归属的用户、ⓑ 该 link 是拼多多的且商品（goods_sign）与订单一致、ⓒ 该 link 的创建时刻不晚于订单付款时刻，则 buy_type 按该 link 的 pid_scene 依下方映射取值，scene_basis=link；没有 lk、查不到或任一项对不上，一律 buy_type=self、scene_basis=fallback。回传的 sc 不参与资金判定，只作排查字段。本段生效前已判定 buy_type 的订单不重判。<br><br>映射到流水类型（都入订单 user_id 的单一余额 USER_BALANCE，BR-FUND-13，拍板第二批 §8 ADD-06）：share → buy_type=share → SHARE_CREDIT；self_buy/agent/fallback → buy_type=self → REBATE_CREDIT；taolijin → buy_type=self，但默认不生成用户返利分录（快照中用户份额为 0）。淘礼金订单是否叠加返利由负责人按 BR-TLJ 决定，决定之前不入账。<br><br>预留的 scene（与 13 §13.2 一致）：watch_alert 为 MVP 预埋（开关关闭、不对用户展示，BR-WATCH-19），share_ext、wechat_bot、mcp 为 P1；share_ext、watch_alert、wechat_bot → self_buy；mcp → agent。提醒细分类型 digest、new_arrival、promo_reminder、replenish 不扩 scene：转链时 scene=watch_alert，细分类型记在 sub_scene 或 watch.type（字段由 BR-WATCH 定）。 | 默认假设 | orders.buy_type、scene_basis；union_pids.pid_scene；POST /v1/links/convert scene 枚举与 20001；流水类型 REBATE_CREDIT / SHARE_CREDIT（单一余额 USER_BALANCE）；分佣快照（淘礼金用户份额）；验收 F-ORD-04；拼多多单推广位与按登记的 link 判 buy_type（links.lk / user_id / raw_item_id / created_at / pid_scene；orders.scene_basis 取值 link，2026-11-25） |
| BR-ATTR-09 | **归因依据字段拆分**<br>orders.attribution_basis 必须拆成两个字段。scene_basis ∈ {pid, param, link, fallback}，表示 buy_type 的判定依据（link：拼多多按服务端登记的 link 判，BR-ATTR-08，2026-11-25 新增取值）。user_basis ∈ {param, claim, admin}，表示 user_id 的来源：param=联盟参数自动归属，claim=找回，admin=后台指派未归因订单（BR-ATTR-31；已归属订单 2026-10-18 起不提供改给他人）；未归因订单的 user_basis 为 NULL。两个字段互不覆盖：找回通过时只写 user_basis=claim，scene_basis 保持不变。 | 默认假设 | orders 表结构；订单详情接口；后台订单列表筛选；报表：兜底判定占比、找回占比 |
| BR-ATTR-10 | **转链者、分享者与购买者**<br>一笔联盟订单只携带一个归因身份：生成这条链接的会员（转链者）。分享链接的转链者就是分享者，购买者的身份不会进入联盟订单。因此分享单的判定是：user_id=分享者，buy_type=share，佣金记入分享者余额（SHARE_CREDIT）；上级分佣按分享者的关系链计算（见 BR-INV）。购买者无论是否本 App 用户，都不能从这笔订单获得返利、积分或首单奖励。<br><br>分享者必须已完成该平台授权，才能生成分享链接（淘宝需要 active 绑定，拼多多需要完成备案），否则返回 30101/30111；分享链接被打开时还会再校验一次（BR-ATTR-05）。<br><br>分享者看到的订单信息只有商品（标题、商品图）、实付金额、件数、状态、脱敏订单号（与订单列表字段一致，按付款时间倒序，拍板第二批 TRADE-06；脱敏格式见 BR-TEXT-02 细则「订单号的显示」，2026-10-03 功能对照 G-61），不得包含购买者的手机号、昵称、收货信息。订单列表、订单详情与 AI 助手查分享单时的检索范围、匹配方式与返回字段是同一条规则，见 BR-TEXT-02 细则「订单的检索范围与分享单的投影」（2026-10-03 第 4 批第 1 轮评审后补）。分享中间页不显示“购买者可得返利”，也不提供把链接换成购买者本人链接的入口。 | 默认假设 | 分享中间页（H5 share-landing）；订单列表（分享单视图）；F-SHARE-05 脱敏；POST /v1/links/convert scene=share；客服话术：好友下单我能拿返利吗 |
| BR-ATTR-11 | **分享者通过自己链接下单**<br>本条优先于 BR-ATTR-05 ①。<br><br>分享者在已登录的 App 内打开自己的分享链接时（open 请求中当前 user_id 等于 snapshot.user_id，且 pid_scene=share），服务端为当前用户新登记一个 link_id（scene=detail，pid_scene=self_buy，identity_snapshot 取当前用户），用新 link_id 走自购位转链，并写 open 日志（link_id=新 id，user_id=opener_user_id=当前用户）；原分享 link_id 不变。订单按自购计（REBATE_CREDIT），不产生推广收益。当前用户淘宝没有 active 绑定时，返回 30101 + auth_url，state 绑定新 link_id；拼多多未备案时返回 30111。<br><br>在 App 外（例如微信中间页）打开时无法识别身份，按分享单处理。事后识别推广自买时，只使用联盟订单接口实际返回、并且已在隐私政策中说明用途的字段做比对，不另外收集购买者信息。可用字段在 09 中逐平台核实；核实之前，App 外的自买不做自动作废，只进人工复核（见 BR-RISK）。 | 已确认 | POST /v1/links/{link_id}/open；links（新登记 link_id）；风控规则（BR-RISK）与人工复核队列；隐私政策；等级晋升统计；验收 F-ORD-04 |
| BR-ATTR-12 | **多次点击、多入口、他人链接**<br>订单的 user_id 和 buy_type 只以联盟回传订单上的推广位和归因参数为准；最终由哪条链接计佣，由联盟按它自己的规则决定。本系统不得根据 link_log、点击先后或用户申诉，改写已归属订单的 user_id 或 buy_type；后台也不提供把已归属订单改给其他用户，管理员只指派 user_id 为空的订单（BR-ATTR-31，负责人 2026-10-18）。<br><br>典型情形的处理：<br>① 同一用户多次点击自己的链接（入口不同）→ buy_type 按回传的推广位判定，source_scene 按 BR-ATTR-15 回填。<br>② 用户先点自己的链接，后点本 App 另一会员的分享链接再下单 → 如果回传的是分享者的参数，订单归分享者，是 share 单；用户提交找回时，分享单按单号不存在处理，返回 30201（BR-ATTR-17 ③，细则「分享单按不存在处理」；2026-10-04 第 4 批第 3 轮评审后由 30204 改）。<br>③ 点了其他推广者或其他 App（包括优券汇）的链接 → 订单不在本 App 推广位上，不入库；找回返回 30201，诊断提示 NOT_TRACKED。<br>④ 用了其他推广者的淘礼金 → 同 ③，诊断提示 OTHER_TLJ。<br>⑤ 从本 App 跳转后，在平台内经 AI 助手引导下单 → 归因是否保留，待 06 Q-G4 核实。 | 默认假设 | 订单同步归属逻辑；找回错误码 30201/30204；JumpTip 文案；客服话术；explain_order（Agent 解释订单） |
| BR-ATTR-13 | **四个时间窗口**<br>以下四个窗口相互独立，不得混用。<br>① 点击有效期 W_click：由联盟决定，本系统不计算，也不据此改动订单。配置项 attr.click_window_days.&lt;platform> 三家均待核实（CAP-TB-05、CAP-JD-05、CAP-PDD-05 与 06 Q-G13；09 U-17），默认值为空（未配置）；核实后只用于 JumpTip 天数句（受 BR-TEXT-12 的 jump_tip.&lt;platform>.claims_enabled 控制）、找回驳回原因，以及 BR-ATTR-07 冷却期的下限。核实前：文案不写具体天数，不用于找回驳回原因，冷却期下限暂取 30 天。<br>② 链接 URL 有效期 W_link（links.expire_at，见 BR-ATTR-05）：返回给客户端的联盟 URL 可以直接使用的期限。自购和 Agent 链接 15 分钟；分享链接 7 天。过期后 link_id 仍然可以 open，按快照实时转链，不新登记、不续期；快照主人的授权已失效时，按 BR-ATTR-05 返回“分享链接已失效”。<br>③ 来源回填窗口 W_backfill：link_log.created_at ∈ [attr_at − 360 小时, attr_at]，两端都是闭区间，配置 attr.backfill_window_hours=360（360 小时是按未核实的“点击有效期 15 天”取的暂定值，待 CAP-*-05 点击有效期结果回写后调整）。<br>④ 找回窗口 W_claim（2026-12-18 起停用，00 D14）：提交时刻 now ≤ attr_at + 720 小时，只在提交时校验，审核不受这个时限约束。<br><br>所有窗口一律按绝对时长计算，不按自然日；只有“每日次数”类统计按 +08:00 自然日计算。attr_at 见 BR-ATTR-25。 | 默认假设 | 配置 attr.click_window_days.&lt;platform>、attr.backfill_window_hours、claim.window_hours；links.expire_at；JumpTip 文案；POST /v1/links/{link_id}/open；找回校验 |
| BR-ATTR-14 | **link_log 记录与保留**<br>link_logs 的 event 取值为 {convert, precompute, register, open}：<br>- convert：只记用户主动发起的 POST /v1/links/convert（生成分享、按 url 转链），成功、失败都记；点“去购买”走 open，记 open。<br>- precompute：保留取值，不再产生（出卡不预转链，BR-PRICE-12，拍板第二批 TRADE-03）。<br>- register：记 Agent 或提醒出卡时登记 link_id。<br>- open：每次 POST /v1/links/{link_id}/open 都记一条，无论是否命中缓存（cache_hit）、是否已过 expire_at（expired）；同一幂等键的回放不再记（细则「同键回放」）。<br><br>字段：event、link_id、user_id（归因身份的主人；分享链接被打开时记分享者）、opener_user_id（可空）、client ∈ {ios, android, harmony, h5, web}（服务端根据签名头或 UA 写入）、platform、product_key、raw_item_id、shop_id、scene、pid_scene、spm、pid、relation_id / sub_union_id / custom_params、agent_session_id、agent_message_id、prompt_version、model、quoted_price_fen、cache_hit、expired、result_code、latency_ms、created_at。<br><br>只有 event∈{convert, open} 且 result_code=0 的记录才算点击证据；precompute 和 register 只用于统计和 Agent 追踪。<br><br>保留：表按日分区，按分区删除；被 claim、联盟维权、对账差错单引用的 link_log，在其分区删除前复制到 link_log_evidence 表。两者的留存期见 BR-ID-30 ②（link_logs 留存期不得短于 W_claim + W_backfill，BR-ATTR-13）。 | 默认假设 | link_logs 表结构与分区；link_log_evidence 表；跟单率统计；找回证据计算；Agent 成交归因报表 |
| BR-ATTR-15 | **来源回填**<br>来源回填在订单 user_id 被写入时执行：同步首次归属成功、找回通过、管理员指派未归因订单（BR-ATTR-31；已归属订单 2026-10-18 起不提供改给他人，user_id 写入后不再改写）。回填按当时的 user_id 匹配，写入 source_scene、link_id、agent_session_id、source_match 这四个字段。订单已经有 source_match（包括 none）之后，同步更新不再重跑回填。回填不得影响 user_id、buy_type 和任何金额。<br><br>匹配按以下顺序，命中即停：<br>① exact：订单参数中带有 link 短码 lk（京东 subUnionId 后缀、拼多多 custom_parameters.lk、美团 sid），且该 link 属于订单的 user_id → 直接取这个 link。<br>② product：在 link_logs 中找满足以下全部条件的记录：user_id=订单 user_id；platform 相同；product_key 相同；event∈{convert, open}；result_code=0；pid_scene=订单推广位的 pid_scene（订单推广位是 fallback 时不限）；created_at 在 W_backfill 内（以 attr_at 为基准）。取 created_at 最大的一条，相同时取 id 最大的。<br>③ shop：条件同 ②，只是把“product_key 相同”换成“shop_id 相同”。<br>④ none：以上都没有 → 三个来源字段置空，source_match=none。<br><br>lk（link 短码）定义：links 表单独发号的 base36 短码，默认 6 位 [0-9a-z]（36⁶≈21.8 亿），随机生成，冲突重试（最多 3 次，仍冲突报警），存 links.lk（可空），唯一索引 (app_id, lk)（按“业务唯一键以 app_id 开头”约定；exact 匹配另要求 link 属于订单 user_id）。lk 与 link_id、attr_code 无推导关系。只在该平台开关 attr.click_code.&lt;platform>=true 时，于登记 link（convert、register、BR-ATTR-05 ③ 与 BR-ATTR-11 的新登记）时生成并注入联盟参数；开关默认 false，CAP-JD-05、CAP-PDD-05 验证长度与字符集通过后由负责人打开；未打开的平台 links.lk 为空，直接从 ② 开始匹配。拼多多例外：2026-11-25 起拼多多登记 link 时一律生成并注入 lk，不受该开关约束（BR-ATTR-08 拼多多单推广位，负责人确认，编排裁定 D10-2970 第 6 条）。no_rebate 购买（BR-ID-18）不下发 lk。 | 默认假设 | orders.source_scene、link_id、agent_session_id、source_match；links.lk（新增，唯一索引 (app_id, lk)）；配置 attr.click_code.&lt;platform>；link_logs 索引 (user_id, platform, product_key, created_at)；Agent 成交归因报表；跟单成功率统计 |
| BR-ATTR-16 | **未归因池**<br>未归因池里的订单，是通过了 App 归属、但用户归属失败的子订单。入库时 user_id=NULL、user_basis=NULL、locked=false，rebate_status=UNATTRIBUTED（BR-FUND-01 R1）。这类订单的 platform_status 照常迁移（PAID/RECEIVED/SETTLED/INVALID 等；平台失效时 rebate_status 按 R6 置 VOID），但不生成分佣快照，不产生任何用户侧分录。<br><br>每次同步更新都要重跑用户归属（BR-ATTR-01 ②）。归属成功后：写 user_basis=param；rebate_status 由 UNATTRIBUTED 迁到 ESTIMATED（platform_status 已为 RECEIVED/SETTLED 时直接到 WAITING，settle_period 按原 received_at 取，BR-FUND-04 ②），迁移结果与 BR-FUND-01 R3 相同，但事件为同步归属、不置 locked（BR-FUND-01 R3a）；执行来源回填，并按 BR-ATTR-01 ⑥ 的条件生成快照；然后处理该子订单所有未决的找回子项（claim_items 中 decision 为空的）：<br>- 归属到的 user_id 等于申请人 → 子项置为 cancelled，通知申请人“订单已自动跟单”；<br>- 不等于申请人 → 子项置为 rejected（NOT_IN_POOL），通知“该订单已由平台记录归属，找回已关闭”，不透露对方信息。<br>claim 的整体状态按 BR-ATTR-30 由各子项汇总；claim 中还有未决子项时，继续审核。<br><br>未归因订单只能通过找回（提交时 now ≤ attr_at + 720 小时；2026-12-18 起停用，00 D14）或管理员变更认领；管理员变更不受找回窗口限制。超过找回窗口仍未认领的订单：rebate_status 保持 UNATTRIBUTED，不生成快照，不入任何用户账户；其佣金的会计处理（是否及何时确认为平台收入）BR-FUND 尚未定义，待财务决策，默认联盟回款核销时整笔计平台留存（4.3 第 3 条）。<br><br>监控：未归因率 = 当日（+08:00，按 orders.created_at）首次入库时 user_id 为 NULL 的订单数 ÷ 当日首次入库的本 App 订单数，按平台统计。每小时计算一次，统计范围为当日 00:00 到计算时刻；分母 ≥20 且比率 >5%（attr.unattributed_rate_alert_bp=500）时告警，同一平台每天最多告警 1 次。 | 已确认 | orders（user_id 可空、user_basis、rebate_status=UNATTRIBUTED）；claim_items（decision 增加 cancelled）；后台未归因订单列表；告警配置 attr.unattributed_rate_alert_bp；站内消息与推送模板；对账（BR-FUND） |
| BR-ATTR-17 | **找回受理与即时校验**<br>2026-12-18 起不做订单找回（负责人定，`docs/changes/20261218-不做订单找回改为订单帮助.md`）：本条只留下面第一段的置顶条件，入口文字改为「订单帮助」，点开进 `Help`；第二段起的表单、受理与校验停用，原文留作记录。细则里还有两段照用：「订单页的找回入口一屏只留一个」；拼多多单号去掉连字符再比对，AI 助手查订单时用。<br><br>入口：订单页常驻“未跟单？去找回”。当用户最近一次外跳距今 ≥30 分钟且 ≤72 小时，并且在那之后没有新订单归属到该用户时，这个入口置顶显示。“外跳”指本人发起、event∈{convert, open}、result_code=0、pid_scene≠share 的 link_log；其中无返利购买（no_rebate=true，BR-ID-18）只有 no_rebate_reason ∈ {auth_declined, auth_failed} 且用户此后已完成该平台授权时才计入置顶条件（拍板第二批 TRADE-09）。<br><br>表单为 H5，接口 POST /v1/orders/claims，入参：platform；order_no（去掉空格后按字符串精确匹配）；paid_date（YYYY-MM-DD，+08:00，作为第二因子；预售单填付定金日期，即 attr_at 的日期）；可选的诊断包。<br><br>同一用户的找回提交按 (app_id, user_id) 加 advisory 锁串行执行，各项计数都在锁内读取。<br><br>校验按以下顺序执行，遇到第一个失败即返回：<br>⓪ 紧急开关 claims.enabled=off → 30206（找回功能暂时关闭；客户端找回入口置灰），不计入当日失败次数。<br>① 当日已被风控禁止 → 30203，data.reason=RISK_BLOCKED。<br>② 当日已创建的找回 ≥5 条 → 30203。<br>③ 匹配订单，限定 orders.app_id = token.app_id：order_no 先匹配 sub_order_id，匹配不到再匹配 parent_order_id（取该父单下的全部子订单）；两次匹配都先去掉分享单（BR-ATTR-10：buy_type=share、归属分享者的子订单；不论申请人是不是分享者），按去掉后的结果判断有没有匹配到，被去掉的子订单不进入 ④（细则「分享单按不存在处理」；2026-10-03 第 4 批第 2 轮评审后补，当时只去掉申请人本人的分享单，2026-10-04 第 3 轮评审后扩到所有分享单）；都匹配不到 → 30201。<br>④ 对匹配到的每个子订单依次校验：<br>a. 付款日期：attr_at 按 +08:00 取日期后不等于 paid_date → 30202，reason=FACTOR_MISMATCH；<br>b. 找回窗口：now > attr_at + 720 小时 → 30202，reason=CLAIM_EXPIRED；<br>c. 订单 rebate_status=VOID（单一 order_status 的 INVALID）→ 30202，reason=ORDER_INVALID；<br>d. 去重：申请人在 claim_items 中已有该子订单（platform, sub_order_id）的记录（任何状态）→ 30205；<br>e. 已有 user_id：属于本人 → 30202，reason=ALREADY_YOURS；属于他人 → 30204，不透露对方信息（走到这里的都是自购单，分享单已在 ③ 去掉）；<br>f. locked=true → 30204。<br><br>通过全部检查的子订单纳入同一个 claim（写 claim_items），claim 状态为 submitted，随后立即计算证据（BR-ATTR-18）。一个子订单都没通过时，按 sub_order_id 升序，返回第一个子订单的错误码。③④ 的失败计入当日失败次数（BR-ATTR-19）。唯一约束：claim_items(app_id, applicant_user_id, platform, sub_order_id)（子订单按 BR-ATTR-22 的 (platform, sub_order_id) 识别）。 | 默认假设 | POST /v1/orders/claims；claims 表（paid_date、order_no_type）与新表 claim_items；配置 claims.enabled；错误码 30201–30206 及 30202 data.reason 枚举；H5 找回页（含预售日期提示）；订单页入口显示条件；客服话术 |
| BR-ATTR-18 | **找回证据与审核**<br>已废弃（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`），编号保留、不复用，没有替代条目。以下原文留作记录：<br>证据等级按每个子订单（claim_items）、针对申请人本人计算。时间窗为 W_backfill：[attr_at − 360 小时, attr_at]；只看 event∈{convert, open} 且 result_code=0 的 link_log。<br>- strong：同平台、product_key 相同的记录。<br>- weak：没有 strong，但有同平台、shop_id 相同的记录，或同平台的其他记录。<br>- none：以上都没有。<br><br>无返利购买（BR-ID-18，link_logs.no_rebate=true）的记录，只有同时满足以下条件才计入申请人的证据（拍板第二批 TRADE-09）：no_rebate_reason ∈ {auth_declined, auth_failed}；计算证据时申请人在该平台已完成授权（淘宝绑定 active，拼多多备案有效）；attr_at 时该用户在该平台没有未解决的 30151 冲突日志，绑定也不是 blocked。relation_conflict、binding_blocked 的记录永不计入。不满足时该记录按不存在处理；满足时与普通记录一样按 strong / weak 判定。<br><br>claim 的状态按子项中最弱的证据确定：全部为 strong → auto_matched；否则 → manual_review。<br><br>后台审核（客服确认、子项审核与汇总、驳回原因码、通过加锁、自动通过开关与结果通知）见 BR-ATTR-30（2026-10-19 拆出，内容未改）。 | 废弃 | claims.status、claim_items.evidence；后台找回审核页（证据展示）；后台审核见 BR-ATTR-30 |
| BR-ATTR-19 | **找回限流与风控**<br>已废弃（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`），编号保留、不复用，没有替代条目。以下原文留作记录：<br>按用户、按 +08:00 自然日计数，00:00 清零；计数在 BR-ATTR-17 的用户级 advisory 锁内读写。当日已创建的 claim（进入 submitted 的）上限 5 条，第 6 次提交返回 30203。当日即时失败（BR-ATTR-17 ③④ 的失败，包括 30201、30202、30204、30205）次数 ≥10 时，记风控事件 claim_fail_burst，当日剩余时间内的找回请求一律返回 30203，data.reason=RISK_BLOCKED。通过找回获得的订单，不计入首单奖励和新人任务（见 BR-REWARD）。 | 废弃 | Redis 计数键 claim:{app_id}:{user_id}:{yyyymmdd}；风控事件表；错误码 30203；首单奖励判定（BR-REWARD） |
| BR-ATTR-20 | **找回通过、未归因订单指派与锁定**<br>「找回通过」一支 2026-12-18 起停用（00 D14），本条只对管理员指派生效。<br>找回子项通过，或管理员指派未归因订单（后台 orders/{id}/reassign，只接受 user_id 为空的订单），都必须在同一个事务中完成，步骤如下：<br>① 事务开始先取 pg_advisory_xact_lock(hash(platform, sub_order_id))（与 BR-ATTR-01 同一把锁），再用 SELECT … FOR UPDATE 重读订单。<br>② 复查：找回通过时的复查（订单已被归属则不写订单、子项结案）见 BR-ATTR-32；管理员指派时的复查（expected_user_id / expected_locked、20902）见 BR-ATTR-31（2026-10-21 自本条拆出，内容未改）。<br>③ 复查通过后：写 user_id；写 user_basis=claim/admin；locked=true；platform_status 不变；rebate_status 按 BR-FUND-01 R3 由 UNATTRIBUTED 迁到 ESTIMATED（platform_status 已为 RECEIVED/SETTLED 时直接到 WAITING，settle_period 按原 received_at 取（BR-FUND-04 ②）；已为 VOID 时只对管理员指派成立：状态不变，只写归属（BR-FUND-01 R3b）；找回不受理 VOID 订单（BR-ATTR-17 ④c、BR-ATTR-30，负责人 2026-10-03 资金规则对齐决-07 选 A）），并按 BR-ATTR-01 ⑥ 的条件生成分佣快照；order_status_history 记 field=rebate、source=claim/admin；审计记录新会员、操作人、原因（必填，≥5 字）；在本事务内入队领域事件 claim.resolved 或 order.reassigned；执行来源回填（BR-ATTR-15）。<br><br>管理员指派的权限（未归因订单的指派、已归属订单不提供改给其他用户、目标用户）见 BR-ATTR-31（2026-10-21 自本条拆出，内容未改）。<br><br>锁定之后：用户找回一律返回 30204；后台也不能把订单改给其他用户（见上）。 | 已确认 | orders.locked、user_basis；BR-FUND-01 rebate_status R3、R3b（原 04 §4.1 O11）；审计日志；领域事件；管理员指派见 BR-ATTR-31，找回通过的复查见 BR-ATTR-32 |
| BR-ATTR-21 | **丢单原因码与防呆提示**<br>2026-12-18 起不做订单找回（00 D14）：本条里“未跟单？去找回”的入口改叫「订单帮助」，出现条件不变；找回驳回与诊断包停用。<br><br>NOT_TRACKED、EXPIRED_CLICK、OTHER_TLJ 这三个原因码，只能用于找回驳回、explain_order 和诊断展示，不得写入 orders.reason，因为对应的订单不在本 App 推广位上，根本不会入库。RELATION_INVALID 同样不写入 orders.reason（BR-ATTR-07 规定 invalid 绑定仍计入归属，订单不会因此丢失），只用于转链时返回 30102 和授权状态提示。<br><br>JumpTip：每个用户、每个平台首次外跳前展示一次，按 user_id + platform 在服务端记录已读；之后用户可以在设置中重新打开。进店外跳（BR-PRICE-21 细则「进店」）不弹 JumpTip、不计入已读（负责人 2026-11-05「不同意进店前提示一句 没有必要」），也不出待跟单卡（进店不登记 link，没有可挂的打开尝试；代理补全的默认，第 ② 类，随 `docs/changes/20261105-商品详情v3定稿.md` §8.2 第 2、3 项推出，未单独交 Jev）。文案后台可配（key jump_tip.&lt;platform>）：哪句必写、哪几句要等平台验证通过才写，只按 BR-TEXT-12 细则「JumpTip」；平台验证通过后可以提醒的内容有：不要加购后隔天再买；中途不要点其他返利链接，也不要领他人的淘礼金；有效期按 BR-ATTR-13 配置。外跳返回 App 后展示“待跟单”卡。卡片按该次外跳的 link_id 展示，规则如下：<br>① 计算在服务端，按打开尝试算：本人发起的每一次成功的 open 是一次打开尝试（口径同 BR-ATTR-17 的“外跳”link_log：event∈{convert, open}、result_code=0、pid_scene≠share），服务端为它签发尝试编号并记下 open 成功的时刻；卡片的外跳时刻 jumped_at 取 ② 选中的那次尝试的 open 成功时刻（2026-10-03 第 4 批第 2 轮评审后改；原取该 link 最近一条“外跳”link_log 的 created_at）。是否显示、是否出找回入口都由服务端按服务端当前时刻计算后下发，客户端不用本机时钟计算。接口：GET /v1/orders/pending-tracks 返回 [{link_id, attempt_id, platform, jumped_at, show_claim_entry, dismissed}]，attempt_id 是 ② 选中的那次尝试；POST /v1/orders/pending-tracks/{link_id}/dismiss 带卡片的 attempt_id，只记录用户手动关闭了这次尝试（记在打开尝试记录上，幂等），同一 link 的其他尝试不受影响（2026-10-04 第 4 批第 3 轮评审后改；原写 links.track_dismissed_at，按 link 记）。<br>② 每个平台只显示 1 张卡，显示被选中那次打开尝试所属的 link：先在有实际外跳上报的尝试里取 open 成功时刻最晚的一次，没有这种尝试时才在其余尝试里取（相同取尝试编号最大；细则「待跟单卡按实际外跳选」，2026-10-03 第 4 批第 1 轮评审后补，第 2 轮评审后改为按每次打开尝试判断，不再按 link 上「曾经有过上报」）；同一用户最多同时 N 张卡，N=已外跳的平台数。<br>③ 消失条件（任一满足，只以本条为准；都按 ② 选中的那次尝试判断，2026-10-04 第 4 批第 3 轮评审后改，原按 link 判断）：这次尝试已完成，即有订单回填到它所属的 link 并归属到当前用户（orders.link_id=该 link 且 user_id=当前用户，BR-ATTR-15，source_match≠none），且该订单的 attr_at（BR-ATTR-25，预售单为付定金的时刻，即订单最早的付款时刻）不早于这次尝试的 open 成功时刻减完成容差（细则「待跟单卡的完成与关闭按尝试」）；自 jumped_at 起超过 72 小时；用户手动关闭了这次尝试（dismissed=true，客户端不展示）。其他订单归属到该用户、同一 link 上更早付款的订单、对其他尝试的关闭，都不使卡片消失。<br>外跳 ≥30 分钟且 ≤72 小时仍未消失时，show_claim_entry=true，卡片出“未跟单？去找回”入口（BR-ATTR-17）；该 link 为无返利购买时，只有 no_rebate_reason ∈ {auth_declined, auth_failed} 且用户此后已完成该平台授权才 show_claim_entry=true（拍板第二批 TRADE-09）。卡片文案进 BR-TEXT-14，默认标题“订单同步中”，说明“在{platform_name}下单后，订单通常会在一段时间内同步到「我的订单」，同步可能有延迟”；无返利购买的订单不进「我的订单」（BR-ID-18），这一句对它不成立，那种购买回来出不出这张卡待负责人定（`docs/changes/20261229-去掉误导的设置说法.md`）；CAP-*-07 实测前不写具体分钟数，实测后改为“最长约 {n} 分钟”，n 取配置 order_sync.delay_hint_min.&lt;platform>（G-05）。<br><br>找回页提供“一键上传诊断”，内容为：最近 20 次 link_log、跳转方式、授权状态，以及淘宝、京东、拼多多、美团这几个目标 App 是否可唤起。检测方式：iOS 只查 LSApplicationQueriesSchemes 白名单内的 scheme；Android 只查 queries 中声明的包名；鸿蒙同理；不读取完整应用列表。上传前弹窗逐项展示内容，用户点击同意后才上传；诊断包留存见 BR-ID-30 ④，隐私政策中单列这一用途。<br><br>只有用户点击时才触发外跳；不得做不带跟单参数的直接唤起。 | 默认假设 | 04 §2.3 order_reason 字典；claim_items.reject_reason；JumpTip 组件、配置与已读记录（服务端）；待跟单卡（显示与消失条件、BR-TEXT-14 文案）；GET /v1/orders/pending-tracks、POST /v1/orders/pending-tracks/{link_id}/dismiss（04 §6.4 新增；卡片项与关闭请求带 attempt_id，第 4 批第 3 轮评审后补）；打开尝试记录 link_open_attempts（含关闭时刻 dismissed_at，第 3 轮评审后取代 links.track_dismissed_at）、open 响应与 link_jump 的 attempt_id（04 §3.2、§8.4，第 4 批第 2 轮评审后补）；配置 attr.track_complete_tolerance_sec（第 3 轮评审后新增）；10 AC-S1-25、§0.3 时钟；配置 order_sync.delay_hint_min.&lt;platform>（CAP-*-07 实测后填）；H5 找回页诊断上传（同意弹窗）；隐私政策；客服话术 |
| BR-ATTR-22 | **订单唯一键**<br>订单唯一性由不分区的 order_keys 表保证：主键 (platform, sub_order_id)，另有列 order_id、app_id（NOT NULL）、created_at。同步 upsert 时，在同一事务中先插入或读取 order_keys，拿到 order_id，再写分区表 orders。orders 按 attr_at 月分区（attr_at 首次入库后不再改变，见 BR-ATTR-25），主键为 (order_id, attr_at)，分区表上不建业务唯一键。<br><br>order_keys 的主键不以 app_id 开头，是“业务唯一键以 app_id 开头”这条规则的唯一例外；orders.app_id 仍为 NOT NULL。order_keys 冲突时，如果已存的 app_id 与本次计算出的 app_id 不同，不得更新订单，并发 P1 告警。<br><br>各平台 sub_order_id 的构造方式（淘宝 trade_id；京东 orderId+skuId，或订单行 id；拼多多 order_sn）在 09 核实之前为待验证。<br><br>实现约定（拍板第二批 TECH-09；ADR-0001 §4.2）：保留分区；分区表（orders 等）的建表与分区用手写 SQL 迁移，与其他表同一迁移序列，不由工具自动生成；order_keys 另存 attr_at（与 orders.attr_at 同值，写入后不变），按 order_id 查订单时先取它做分区裁剪；需要引用订单的外键一律指向不分区的 order_keys（order_keys.order_id 建唯一约束），不指向分区表 orders。 | 已确认 | order_keys 表（新增；order_id 唯一约束供外键引用；attr_at 供分区裁剪）；orders 分区键与主键；02 §12.3 数据保护例外说明；手写 SQL 迁移脚本（分区表）；订单同步 upsert |
| BR-ATTR-23 | **跟单成功率与跟单率**<br>跟单成功率是 MVP 验收指标，每个平台单独验收。计算方式：测试真实订单中，同时满足 user_id=下单测试账号对应的用户、buy_type 正确、source_match≠none 的笔数，除以测试真实订单总笔数；目标 ≥95%。某平台订单不能派生 product_key（product_key.order_derivable.&lt;platform>=false，BR-PROD-03）且无 lk（attr.click_code.&lt;platform>=false 或该平台无点击级透传，如淘宝，09 U-37）时，source_match 不计入分子，该平台只按 user_id 与 buy_type 正确率考核，≥95% 目标改由负责人按实测重定（依赖 CAP-TB-07、CAP-JD-07、CAP-PDD-07，见细则）。每个平台样本 ≥20 笔；S1 出门样本覆盖 self_buy、agent 两种场景；share 在分享功能（M-公开）上线后另补 ≥20 笔单列统计，不计入 S1 出门；样本覆盖 iOS、Android、鸿蒙、H5 中已上线的端（订单的端取回填到的 link_log.client）。<br><br>跟单率是线上监控指标：<br>- 分子：当日（+08:00，按 attr_at）付款、已入库的本 App 订单数（含未归因）。订单的端取回填到的 link_log.client，没有回填的记为 unknown。<br>- 分母：当日 link_logs 中 event∈{convert, open}、result_code=0 的记录数，按 client 分组。<br>按平台、按端统计；每日 10:00 计算前一日数据（留出同步延迟），比前 7 日均值下降 ≥30% 时告警。 | 默认假设 | 05 分阶段验收（S0/S1）；02 §13 业务告警；link_logs.client；看板：跟单率、截流比例；10 首个完整流程验收用例 |
| BR-ATTR-24 | **淘礼金订单归属**<br>首版按 D7 不接入淘礼金（拍板第二批 AI-01 确认）；以下 A/B/C 归属处理仅在后续接入且能力验证后适用，第三方淘礼金素材一律转链、不提供「复制原口令」（00 D20）首版即适用。用户下单时使用了他人的淘礼金，订单大概率归淘礼金的创建者（淘宝佣金归属优先级待 06 Q-G3 核实）。素材中的淘礼金按接口实测结果分类，不看素材文案：<br>- A 类：解析出的推广位在本 App 白名单内 → 保留，归我方。<br>- B 类：品牌开放，用我方 adzone_id + relation_id 转链后仍带权益 → 保留，归我方；实测通过之前按 unknown 展示（BR-TEXT-15 判定 3′）。<br>- C 类：其他推广者创建 → 一律给出本 App 转链后的商品卡（scene=agent），不提供「复制原口令」（00 D20，负责人 2026-09-30）；不改写用户剪贴板中的原口令；按 BR-TEXT-15 如实提示该淘礼金可能领不到（OTHER_TLJ）。负责人预期转链后淘礼金保留，待 CAP-TB-09 实测。<br>话术不得把未核实的平台规则说成事实，不得承诺返利金额或价格。淘礼金推广位专用，不得与任何其他推广位共用（包括优券汇的）。 | 待验证 | parse_input / 淘礼金判定；Agent explain_order 与话术；Agent 商品卡（C 类给本 App 转链后的商品卡）；union_pids（taolijin 位）；客服话术 |
| BR-ATTR-25 | **归因时点 attr_at**<br>归因时点 attr_at = COALESCE(deposit_paid_at, paid_at)：预售单取付定金的时刻，普通单取付款时刻。attr_at 只在首次入库时确定，写入 orders.attr_at，之后不再修改。<br><br>本主题中凡是涉及“付款时点”的比较，一律用 attr_at 计算：BR-ATTR-02 的 sync_start_at 过滤与丢弃计数日期、BR-ATTR-07 的绑定区间、BR-ATTR-13 的 W_backfill 与 W_claim、BR-ATTR-17 的付款日期因子与找回窗口、BR-ATTR-18 的证据窗口、BR-ATTR-22 的分区键、BR-ATTR-23 的跟单率日期。BR-INV-24 判断「期限内下单」也用 attr_at（负责人 2026-12-23 定按付款时间；预售单取付定金时刻是按本条补全的默认）。<br><br>deposit_paid_at 与 paid_at 都为空的订单不入库，记 order_sync_drops reason='NO_PAY_TIME' 并告警；后续同步带上付款时间后照常入库。orders.paid_at 仍按平台原值保存（预售单为付尾款的时刻），用于展示、资金规则（见 BR-FUND）和分佣快照的等级与上级取值（BR-CALC-12）；归属判定不用 paid_at。 | 默认假设 | orders.attr_at（新增，分区键）；订单同步 worker；order_sync_drops reason NO_PAY_TIME；BR-ATTR-02/07/13/17/18/22/23 的时间比较；H5 找回页预售提示 |
| BR-ATTR-26 | **归因流水线黑名单步骤**<br>BR-ATTR-01 ③ 对每条入库或更新的子订单检查 blocklist（BR-ID-31）中的两类名单，命中任一即按下方命中处理（① 尾号维度未启用时除外）：<br>① 订单号尾号黑名单（只适用淘宝）：订单父订单号（trade_parent_id，按字符串）的末 6 位字符，与名单中 dimension=order_no_suffix、platform=taobao、status=active 的值逐字符相等。该维度在 CAP-TB-07（09 U-42）验证通过、且配置 attr.blacklist.order_suffix_void_enabled（默认 false）打开前，命中只写 risk_hits（risk_action=manual_review），不改 rebate_status、用户侧无变化；打开后按下方命中处理。<br>② 渠道黑名单（渠道单）：订单 relation_id 与名单中 dimension=channel、同 union_account_id、status=active 的记录相等，且 start_at ≤ attr_at，end_at 为空或 attr_at &lt; end_at（半开区间，绝对时刻比较）。渠道单由后台导入（01 F-ORD-10）；导入时 start_at=导入时刻，end_at 可空（空=持续生效）。<br><br>命中后的处理：rebate_status ∈ {UNATTRIBUTED, ESTIMATED, WAITING} → 按 BR-FUND-01 R6（BR-FUND-07）置 VOID，reason_code=BLACKLIST，写 risk_hits（risk_action=void_commission）（流水线事件名 BLACKLIST_HIT；用户侧说明与申诉入口见 BR-TEXT-05）；rebate_status=CREDITED → 不自动扣回，写风控事件 order.blacklist_hit_after_credit 并进人工复核（复核确认后按 BR-FUND-01 R8（BLACKLIST_CONFIRMED）扣回）；rebate_status 已为 VOID 或 CLAWED_BACK → 不处理。黑名单只让订单失效，不改 user_id、buy_type。<br><br>检查时点：只在 BR-ATTR-01 流水线运行时（首次入库，或 content_hash 变化）检查。名单新增后，存量订单在其下一次同步更新时被检查；不做全表回扫。名单统一用 BR-ID-31 的 blocklist，不另建表；名单的新增、停用由运营管理员操作，写审计（2026-11-23 起不做二次验证，BR-ID-34）；名单记录不物理删除，停用置 status=inactive；名单维护、申诉与命中记录按 BR-ID-31、BR-ID-36。订单侧黑名单只在本条维护，BR-ID-38 已废弃并指向本条（C-18）。<br><br>申诉撤销后的再命中（编排裁定 D10-1093，Jev 判断，置信度 0.92，负责人可推翻）：撤销订单申诉不改名单。订单有结案为撤销的申诉时，申诉结案前已对该订单留下 risk_hits 记录的全部名单值（不论当时是作废还是进人工复核，BR-ID-36），此后不再对这一单生效；之后新增的其他名单值、其他订单照常命中。 | 待验证 | blocklist（BR-ID-31；dimension 新增 order_no_suffix、channel，字段 platform、union_account_id、value、start_at、end_at、status）；配置 attr.blacklist.order_suffix_void_enabled；risk_hits；订单同步流水线 ③；orders.reason_code=BLACKLIST；风控事件 order.blacklist_hit_after_credit；后台名单管理与渠道单导入（F-ORD-10、F-ADM-18）；审计日志；09 U-42、CAP-TB-07 |
| BR-ATTR-27 | **外跳路径与未安装降级**<br>“平台 × 端（iOS、Android、鸿蒙、H5）× 已装/未装”的首选路径（primary）与降级路径（fallbacks）只在本条维护，由服务端在 convert / open 响应中下发 primary、fallbacks，客户端只按顺序执行、不自行拼 scheme；按钮与提示文案进 BR-TEXT-14。默认矩阵见细则（取 09 U-59 与 CAP-TB-11、CAP-JD-11、CAP-PDD-11、CAP-X-04 降级列）。<br><br>路径选择的输入：<br>① 已装状态由客户端上报：convert 与 open 请求体带 installed ∈ {true, false, unknown}。iOS 用 canOpenURL 查 contracts/apps.json 声明的 scheme（在 LSApplicationQueriesSchemes 内）；Android 查 &lt;queries> 中声明的包名；鸿蒙查 querySchemes 声明的 scheme；H5 固定为 unknown；检测失败或未声明时报 unknown。端取请求头 X-Platform，不信任请求体。缺省 installed 按 unknown 处理。<br>② 服务端按 (platform, 端, installed) 查 specs/platform-matrix.csv 下发 primary、fallbacks；installed=unknown 时按“已安装”列下发，并在 fallbacks 末尾追加“未安装”列路径。没装时的说明（如“安装淘宝后下单才有返利”）和【复制淘口令】只在 installed=false 时于点击前展示；unknown 时在全部路径失败后展示。<br>③ 放行范围：每条路径在对应 CAP-*-11（鸿蒙另含 CAP-X-04）验证通过前是条件项。非生产环境，以及生产环境的 agent / 内测白名单用户（agent.whitelist_user_ids），按细则“默认矩阵”下发；生产对外用户只下发已验证路径，不得对外承诺“可返利”；某平台某端对外用户没有已验证路径时，该端该平台按下方“全部路径丢归因”处理。某条路径验证丢归因 → 从矩阵删除；某端某平台全部路径丢归因 → 该端隐藏该平台购买按钮并提示（按平台 × 端开关）。只有用户点击时才外跳（BR-ATTR-21）。每次外跳客户端上报 link_jump（路径、是否拉起成功）；商品详情进店（shop/open，BR-PRICE-21 细则「进店」）没有 link 与 attempt_id，外跳路径照本条矩阵执行，但不上报 link_jump（代理补全的默认，2026-11-05，变更记录 §8.2）。 | 待验证 | contracts/apps.json；specs/platform-matrix.csv（键 platform × 端 × installed；2026-12-22 核对：文件还没建，现由 linking 模块按本条默认矩阵下发）；convert / open 请求体 installed（04 §6.3 新增）；请求头 X-Platform；convert / open 响应 primary、fallbacks；03 §4.5 TradeJump（改为按本条执行）；非生产 / 白名单放行默认矩阵；link_jump 上报；BR-TEXT-14 降级文案（取代“口令已复制，打开淘宝即可领券”）；CAP-TB-11、CAP-JD-11、CAP-PDD-11、CAP-X-04；按平台 × 端购买按钮开关 |
| BR-ATTR-28 | **花卷云侧过滤与 AF-07 双向验证**<br>花卷云侧过滤（运营动作）：在花卷云“忽略的 PID / 不入库的 PID”中登记新 App 的推广位。默认做法（待验证）：淘宝填新 App 的媒体级 mm_a_b，京东、拼多多按推广位逐个填写。以下两点是未实测的外部行为，不得当作事实实现或对外承诺：① 淘宝一条媒体级 mm_a_b 能覆盖该媒体下现有和将来的全部推广位；② 京东、拼多多各最多 100 条（来源：花卷云功能查漏底稿 §3，以花卷云后台实际为准）。在 ① 被 AF-07 证实之前，淘宝每新增一个推广位也必须当天在花卷云逐条补填（与京东、拼多多相同）。W0 必须完成花卷云忽略配置并截图留档。<br><br>新增的推广位先处于 pending：计入 BR-ATTR-02 的归属白名单，但不用于转链。填写 hjy_ignore_confirmed_at 和截图路径之后，才能由 super 经二次验证（sudo，BR-ID-34）改为 active；淘宝在 ① 证实后，推广位填媒体级配置对应的那条记录。<br><br>每个平台在对外放量之前，必须完成 AF-07 双向验证（权限已批的平台按 W1 安排；联盟权限获批晚于 W1 的平台顺延至获批后，按 09 README §7.0 处理）：新 App 链接的真实订单在新 App 入库、在花卷云不入库；优券汇链接的真实订单在新 App 不入库（drops 计数加 1）。核对时刻为付款后 T_check = 该平台 CAP-*-07 实测付款到可查询延迟 P95 + 余量（默认 P95 × 2，且不少于 30 分钟）；CAP-*-07 未出结果前，核对截止取付款后 24 小时，期间任一系统查到该笔即可判定。某平台 AF-07 未通过前，该平台不得对外放量（BR-PROD-10 细则「转链与搜索不设开关」）。 | 待验证 | union_pids（pending → active 关卡、hjy_ignore_confirmed_at）；花卷云后台配置（运营动作）；05 W0/W1 清单；验收用例 AF-07；CAP-TB-05、CAP-JD-05、CAP-PDD-05（U-10）；CAP-TB-07、CAP-JD-07、CAP-PDD-07（U-18） |
| BR-ATTR-29 | **第三方页容器内的平台页面与商品链接**<br>第三方页容器（路由 ExternalPage，容器 ExternalWebView，规划/03 §5.1）里不留「看起来能买、订单却不带用户归因」的入口。<br><br>① 配置侧（活动转链上线前）：后台保存任何可配置的跳转目标或外链（首页卡片与弹窗的跳转、公告条、推送与站内信模板的跳转、帮助 / 规则 / 公告文章里的外链）时，目标是 ExternalPage 且 url 主机命中「平台链接形态表」里联盟平台网页域名（category=union_host）的，拒绝保存，提示改用商品详情跳转或等活动转链上线。开关 external_page.union_host_block 默认 on，关闭须写审计（2026-11-23 起不做二次验证，BR-ID-34）。活动转链（③）上线后本项照旧：联盟活动页只经 ③ 的入口打开，仍不得配置成外链。<br><br>② 运行侧：第三方页容器里的一切文档级导航与新窗口请求都按「平台链接形态表」判定，范围包括：主框架导航（容器打开的第一个 URL、页内点击、重定向的每一跳）、子框架（内嵌框架）加载的文档、页面请求打开的新窗口（window.open、target=_blank）。凡主机命中联盟平台网页域名（category=union_host）的一律不在容器里加载，分两种处理：<br>（a）主框架导航或新窗口请求指向商品页形态（category=product）：客户端取消这次导航，把该 URL（去掉 # 之后的部分）交 POST /v1/inputs/parse 识别。识别成功 → 打开原生 ProductDetail，之后与其他入口进入详情页相同：用户点购买才经 open 转链，scene=detail、pid_scene=self_buy（BR-ATTR-08），不新增 scene 取值，来源记在 spm 的页面段 external_page。识别失败（30131、30132、30141 或 5xxxx）→ 留在当前页并提示（BR-TEXT-14 external_page.product_unresolved）。<br>（b）其余命中的情况：主框架或新窗口去往其他平台页面（会场、店铺、搜索、购物车、结算页等）→ 取消这次导航，留在当前页并提示（BR-TEXT-14 external_page.union_host_blocked），只给【去搜索】一个去向，不提供「继续访问」，不提供把这个地址交给系统浏览器或平台 App 打开的入口；子框架要加载平台页面（不论是不是商品页）→ 这个框架不加载，页面其余部分照常显示，并出一次同样的提示。容器要打开的第一个 URL 就命中时，不进入容器，直接出提示。不命中的新窗口请求在当前容器里打开，仍受本条约束。<br>基本模式下，或客户端开关 features.external_page.product_intercept 关闭时，（a）不做识别，按（b）处理；任何情况下都不得变成直接加载平台页面。某一端做不到可靠拦截子框架的文档请求时，该端必须采用保守降级（细则「拦不到子框架时的保守降级」），不得因为拦不到就放行。只上传本地命中的商品页 URL，不上传页面内容与 Cookie；不向第三方页面注入脚本、不改写页面。每次命中记一条埋点（平台、类别、框架类型与处理结果，不带完整 URL）。<br><br>规则表的取用：客户端依次用 /v1/config.link_patterns 的当前版本、上一次成功拉取的版本、包内内置的规则表快照；内置快照至少含各联盟平台网页的注册域，按整域判定（宁可多拦）。拉取失败不得导致不拦截。<br><br>开关 external_page.union_host_block（默认 on）同时管 ① 与 ②（b）：服务端用它做保存校验，并随 /v1/config.features 下发给客户端；客户端取不到时按 on。只有负责人选定备选 B 并补齐页面提示之后才能关闭。<br><br>③ 活动转链（负责人 2026-12-27 要求开发，`docs/changes/20261227-营销活动采集日历转链提醒.md`）：联盟活动会场只能由登录用户点击、经服务端转链打开，身份要求与点购买相同（BR-ATTR-05，本人 self_buy 推广位与归因参数），每次转链登记一个 link_id。会场地址取服务端自己的活动记录或登记的长期会场（BR-WATCH-22 细则「营销活动」），不收客户端传入。拿不到带归因参数的地址就不打开，不提供「仍去购买（无返利）」，也不返回任何上游原始地址；页面不承诺返利金额（BR-PRICE-21）。不做活动分享。开关 campaign.open.enabled.&lt;platform> 逐平台默认关，该平台用真实下单核对订单能带回用户归因后，由负责人打开。<br><br>平台链接形态表只有一份（platform × category × 模式，category ∈ {product, promo, union_host}）：服务端 parsing 与后台保存校验直接读，客户端取得后只用于本地判定导航去向，商品识别一律以服务端结果为准。promo（推广链接形态）一类不用于 ①②，只用于系统浏览器出口的判定（细则「容器内的非 https 跳转、下载与系统浏览器出口」）与桥方法的规则。识别覆盖的限制与留待决定的事项见细则「覆盖限制与待定事项」。 | 已确认 | 后台保存校验（pages、notify-templates、articles 等含跳转目标或外链的资源）；配置 external_page.union_host_block（服务端与 /v1/config.features）、features.external_page.product_intercept、/v1/config.link_patterns；specs/link-patterns.yaml 与包内内置快照；ExternalWebView 导航回调（三端）；POST /v1/inputs/parse；ProductDetail；BR-TEXT-14 external_page.product_unresolved、external_page.union_host_blocked；埋点 external_page_union_host、external_page_nav_host（抽样）；配置 external_page.nav_host_sample_bp；01 §4.2 ExternalPage、F-LINK-11；03 §5.1；07 联盟活动转链行；04 §9 trade.openUnionActivity（P1）；10 AC-S1-70；06「功能对照待确认」Q-02 |
| BR-ATTR-30 | **找回后台审核**<br>已废弃（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`），编号保留、不复用，没有替代条目。以下原文留作记录：<br>MVP 阶段所有 claim 都必须由客服确认：auto_matched 在后台置顶，展示命中的 link_log，并提供“一键通过”。<br><br>审核以子订单为单位进行，claim_items 记录 (claim_id, sub_order_id, evidence, decision, reject_reason)，客服可以逐个通过或驳回。claim.status 在全部子项已决后汇总：至少 1 个 approved → approved；否则至少 1 个 rejected → rejected；否则 → cancelled。<br><br>驳回原因码：<br>- 客服可选：NO_EVIDENCE、EXPIRED_CLICK（申请人只有 >360 小时前的同商品记录）、NOT_TRACKED、OTHER_TLJ、FRAUD、OTHER。<br>- 系统专用，客服不可选：NOT_IN_POOL（子订单已被其他 claim 通过、被管理员变更，或被同步自动归属给他人）；ORDER_INVALID（审核时订单 rebate_status 已为 VOID，系统自动驳回；客服点【驳回】时订单恰好已为 VOID，子项同样记 ORDER_INVALID，客服所选原因与说明照写审计——同一订单状态下用户看到的原因不随客服点的是通过还是驳回而变，2026-10-19 编排补，CT-24l）。<br><br>审核通过按 BR-ATTR-20 加锁执行（找回通过时的复查见 BR-ATTR-32）：同一子订单有多个待审子项时，先提交的通过，其余自动 rejected（NOT_IN_POOL）。<br><br>开关 claim.auto_approve_strong 默认 false；P1 开启后，strong 子项直接 approved；开启前必须先评估同商品证据的冒领率。审核结果通过站内消息 + 推送通知申请人。<br><br>证据等级与 claim 的 auto_matched / manual_review 判定见 BR-ATTR-18（本条 2026-10-19 自 BR-ATTR-18 正文拆出，内容未改）。 | 废弃 | claims.status、claim_items.decision/reject_reason；后台找回审核页（按子订单审核、证据展示、一键通过、驳回原因码）；配置 claim.auto_approve_strong；站内消息与推送模板；客服话术 |
| BR-ATTR-31 | **未归因订单的后台指派**<br>管理员指派时，请求必须携带 expected_user_id（只能为空）、expected_locked；重读到 user_id 非空（已归属的订单，或提交前已被同步、找回或另一次指派归属），或重读值与期望值不一致 → 返回 20902（状态已变化，请刷新后重试；data.resource=order_attribution），不做任何修改。<br><br>权限：<br>- 未归因订单的管理员指派：运营管理员即可操作，写审计（2026-11-23 起不做二次验证，BR-ID-34）。<br>- 已归属订单（user_id 非空，无论是否锁定）：后台不提供改给其他用户（负责人 2026-10-18：后台「改归属」指编辑会员信息，不是把订单改给他人；BR-FUND-01 R14 不开放），接口按 ② 返回 20902。<br>- 目标用户（管理员指派）：封禁账号（BR-ID-31）不能作为目标用户，在 ② 复查时一并重读目标用户的风控状态，为封禁则拒绝、不做任何修改；冻结账号可以作为目标（负责人 2026-10-05 确认，细则「改归属的目标用户」）。<br><br>本条是 BR-ATTR-20 事务中管理员指派未归因订单的一支：第一段为 BR-ATTR-20 ② 复查中管理员指派时的处理，上文「② 复查」「按 ②」均指 BR-ATTR-20 ②；加锁重读（①）、复查通过后的写入（③）与锁定之后见 BR-ATTR-20（本条 2026-10-21 自 BR-ATTR-20 拆出，内容未改）。 | 已确认 | BR-FUND-01 R14（已归属订单改派，2026-10-18 起不开放）；后台 orders/{id}/reassign（只接受 user_id 为空的订单；权限点、expected_user_id/expected_locked）；错误码 20902（data.resource=order_attribution） |
| BR-ATTR-32 | **找回审核通过的复查**<br>已废弃（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`），编号保留、不复用，没有替代条目。以下原文留作记录：<br>找回通过时，如果重读到 user_id 非空，则不写订单、不生成快照，子项按 BR-ATTR-16 处理（等于申请人 → cancelled，否则 → rejected NOT_IN_POOL），并提示客服“订单已被自动归属”。<br><br>本条是 BR-ATTR-20 ② 复查中找回通过时的处理；加锁重读（①）、复查通过后的写入（③）与锁定之后见 BR-ATTR-20，后台审核（客服确认、子项审核与汇总、驳回原因码、同一子订单多个待审子项先通过者胜）见 BR-ATTR-30（本条 2026-10-21 自 BR-ATTR-20 拆出，内容未改）。 | 废弃 | claim_items.decision/reject_reason；后台找回审核页（通过时的提示）；加锁、写入与锁定见 BR-ATTR-20 |

### 4.2 细则

#### BR-ATTR-01 细则 · 归因流水线顺序

- 状态：默认假设
- 默认值：未归因订单每次更新都重跑用户归属；已归属订单不重跑，也不覆盖归因参数；快照按 BR-CALC-10 在首次「已归因且 platform_status 已到 PAID 及之后（非定金、未作废）」时生成，等级与上级取 paid_at 时刻（BR-CALC-12）；按更新时间丢弃旧数据的逻辑，只在平台核实后按平台开启
- 决策人：负责人
- 依赖平台能力：各平台订单更新时间字段是否总会返回、是否单调递增（09 核实）
- 取代：
  - 02_系统架构.md §7.3：「流水线没有说明未归因订单在后续同步中是否重跑、已归属订单是否会被改写；“分佣快照（首次入库时）”→ 首次同时满足已归因与已付款（非定金）时（BR-CALC-10）」
  - 04_数据模型与契约.md §4.1 O2：「PLATFORM_PAID 时生成分佣快照（无“已归因”条件）→ 按本条 ⑥：已归因才生成，对应 BR-FUND-01 P2 与 R2/R3」
  - 01_需求规划.md §3 分账口径：「快照：订单首次入库时 → 首次同时满足已归因与已付款（非定金）时」
  - 本主题前稿 BR-ATTR-01 ⑥：「user_id 首次由空变非空时生成、DEPOSIT_PAID 也生成、关系链与等级取生成时刻 → 按 C-06 改为 BR-CALC-10 时点 + BR-CALC-12 paid_at 取值」
  - 本条正文 2026-10-03 前写法：「两种配置下，状态迁移都要经过 BR-FUND-01 迁移表校验（platform_status P1–P10、…）：平台状态倒退…按 P10 不迁移、写待处理表并告警；迁移表外的事件一律拒绝。两种情况都记 order.illegal_transition 事件。」（被拒绝时本次报文的其余列是否落库、倒退报文里的金额记不记、order.illegal_transition 与待处理表记录是否同一事务都没有规定；同状态更新会被当成表外事件）（2026-10-03 资金规则对齐（负责人批准），方案 §5，同-07、决-12）
  - 本条 ⑥ 2026-10-03 前写法：「找回通过或管理员变更时 rebate_status 已为 VOID 或 CLAWED_BACK → 只写 user_id 与 user_basis，不生成快照。」（找回不受理 VOID 订单，负责人选决-07 A）（2026-10-03 资金规则对齐（负责人批准），方案 §6.11，决-07）
  - 本条正文开头 2026-10-06 前写法：「每条联盟子订单在同步 upsert 后（首次入库，或 content_hash 变化时）必须按固定顺序执行」（与「① 失败：不入库」、判定先于写库自相矛盾；⑥ 的条件实际用的是 ⑦ 迁移后的状态）（2026-10-06 同步，规划/12 §9 S-01；只改措辞，不改各步的结果）
  - 本条 ⑥ 2026-10-06 前写法：「管理员变更时 rebate_status 已为 VOID 或 CLAWED_BACK → 只写 user_id 与 user_basis，不生成快照」（没有限定未归因订单，与 BR-FUND-01 迁移表不一致：R3b 只覆盖 user_id 为空的 VOID，R14 的「从」不含 VOID、CLAWED_BACK；规划/12 §9 O-16，负责人 2026-10-06 确认已归属的不得改派，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md）
  - 本条 ⑥ 2026-10-18 前写法：「已归属订单为 VOID 或 CLAWED_BACK 时不得改派（BR-ATTR-20 细则，负责人 2026-10-06 确认）。」「因此入库、找回、改归属的时刻不影响快照结果。未归因订单不生成快照。已归属订单改归属时的快照处理见 BR-ATTR-20。」；正文「user_id 只在三个时点写入：首次归属成功、找回通过、管理员变更（BR-ATTR-20）。」（负责人 2026-10-18：后台不提供把已归属订单改给他人，管理员只指派未归因订单，docs/changes/20261018-改归属指编辑会员信息.md）
- 来源：02_系统架构.md §7.1、§7.3；04_数据模型与契约.md §3.2 orders、§4.1 O2、O11；01_需求规划.md §3 分账口径（快照）；PRD修订_后端功能规划 §2.5、§1.7；BR-FUND-01；BR-CALC-10、BR-CALC-12；docs/changes/20261003-资金规则对齐.md
- 需同步修改的规划文档：5 处（计数仅作记录，落点见 README §0.6）

**时点**：由订单同步 worker 触发（05 B1-08），不由客户端触发。

**例**：淘宝子订单 S1 在 2026-10-20T12:00+08:00 付款，推广位属于新 App 分享位，relation_id=R9 在付款时点对应用户 A 的绑定：①通过 → ②user_id=A → ③未命中 → ④share → ⑤回填 A 的 share link_log → ⑥生成快照（等级与上级取 10-20T12:00 的值）→ ⑦platform_status=PAID、rebate_status=ESTIMATED（BR-FUND-01 P2、R2）。

**未归因订单重跑**：S2 首次同步时没有 relation_id，进入未归因池（rebate_status=UNATTRIBUTED），不生成快照。10 分钟后同步到的更新带上了 R9，此时重跑 ②，归属 A，user_basis=param，rebate_status→ESTIMATED，执行 ⑤⑥，并按 BR-ATTR-16 处理这个子订单的找回子项。

**预售**：10-15T20:00 付定金时入库并当即归属 A（platform_status=DEPOSIT_PAID，rebate_status=ESTIMATED 且不计预估），此时不生成快照；10-20T09:00 付尾款（P2，platform_status→PAID），此时生成快照，等级与上级取 paid_at=10-20T09:00 的值。如果定金阶段未归因、11-01 找回通过，快照在找回通过时生成，等级与上级仍取 10-20T09:00 的值。

**找回时已作废**：未归因订单 S4 已 rebate_status=VOID，管理员变更给 A → 只写 user_id=A、user_basis=admin，不生成快照（BR-CALC-10）。

**参数变化**：已归属 A 的 S1 在后续同步中带回 relation_id=R7 → 不改 user_id，也不改参数字段；写 order.attr_param_changed，发 P2 告警。

**乱序**（attr.mtime_ordering.taobao=true）：库内 platform_modified_at=10:05，新到一条是 10:03 → 丢弃。新到一条同为 10:05、但 content_hash 不同 → 照常处理。

**状态名映射**：本条按 BR-FUND-01 双状态书写；前稿与 规划/04 的「O2」对应 BR-FUND-01 P2（付款）及同事务的 R2（入库已归因），「O11」对应 R3，「状态机未定义的迁移」对应 P10（倒退）与迁移表外事件。按 C-01、C-06 默认处理，已由负责人确认 2026-09-30。

#### BR-ATTR-02 细则 · App 归属：推广位白名单

- 状态：默认假设
- 默认值：推广位分 pending/active/retired 三种状态，都计入白名单；sync_start_at 取本 App 在该联盟账号下第一个推广位的创建时刻
- 决策人：负责人
- 依赖平台能力：—
- 取代：
  - PRD修订_后端功能规划 §2.2：「表名 promotion_positions、scene 值 tlj → 统一为 union_pids、pid_scene=taolijin」
  - 02_系统架构.md §6.3：「union_pids 字段名 scene → pid_scene」
- 来源：00_总览与决策.md §3.1 D1；01_需求规划.md E09 F-ORD-02、E05 F-LINK-02；02_系统架构.md §6.3、§7.3；PRD修订_后端功能规划 §2.2、§2.5；参考_花卷云功能查漏底稿 §3
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**判定伪代码**：`pid = union_pids.find(app_id, match_key)`；`pid==null → drop(PID_NOT_OURS)`；淘宝 `adzone 命中但 site 不符 → drop(SITE_MISMATCH)`；`attr_at < sync_start_at → drop(BEFORE_SYNC_START)`；其余情况入库，并记 `orders.pid`。

**例**：共用联盟账号下，adzone 1001 属于优券汇，2001 属于新 App 分享位；新 App 第一个推广位在 2026-09-29T00:00+08:00 创建，sync_start_at 就取这个时刻。同步拉到 3 笔订单：1001、2001、2001（付款时间 2026-09-01）。结果：入库 1 笔；drops 表记 PID_NOT_OURS=1、BEFORE_SYNC_START=1。下一轮时间窗口有重叠，又拉到 1001 这一笔 → drop_keys 里已有，不再计数。W0/W1 的 AF-07、06 Q-G1 验证订单付款时间都晚于 09-29，能够入库。

**为什么保留 retired**：用户 10-01 点了自购位 2002 的链接，10-03 这个推广位停用，10-10 付款。如果把 2002 移出白名单，这笔订单会被丢弃，用户丢单。

**告警**：按平台统计，滚动 24 小时内本 App 入库订单数为 0，且同期 link_logs 中 event∈{convert, open}、result_code=0 的记录 ≥50（阈值可配）时告警。

**后台登记与启停**（2026-10-22，CT-24h，代理补全的默认；接口形状见 规划/04 §6.6 `union-pids`）：新登记的推广位一律 pending；迁移只有正文这一条路径——启用 pending → active（须已填 hjy_ignore_confirmed_at 与截图路径，BR-ATTR-28）、停用 active → retired；不提供 pending 直接停用，也不提供 retired 恢复为 active。三种状态都留在白名单里，启停只影响能否用于转链，不改已入库订单的归属。同一 (app_id, platform, pid) 不能重复登记。登记、启用、停用都须 `union.pid` 并经二次验证（sudo，窗口内不重问，BR-ID-34）、写审计，原因选填；查看推广位列表只需 `union.pid`。sync_start_at 按正文取本 App 在该联盟账号下第一个推广位的创建时刻，在登记这第一个推广位的同一事务写入，之后再登记不改。

**后台修改与启用的裁定**（编排裁定 D10-152，Jev 判断；修改范围按 编排裁定 D10-159 更正）：
- 只有 pending 的推广位可以修改各字段（platform、union_account_id、site_id、pid、pid_scene），须 `union.pid` 并经二次验证（sudo，BR-ID-34），审计记前后值（编排裁定 D10-159）。active、retired 的推广位不能改：要换就先登记新的一条（pending）并完成花卷云忽略登记（BR-ATTR-28），再停用原来那条、随即启用新的，使该联盟账号该场景没有 active 推广位的空档只剩两次操作之间（couli #176 r3 后改顺序；「该联盟账号该场景」按编排裁定 D10-231，2026-10-23，原写「该场景」）。原因：订单同步按推广位表的当前记录匹配（本条正文），buy_type 取同步时的 pid_scene（BR-ATTR-08）；改 active 或 retired 行会让已发出链接带来的后续订单被丢弃（PID_NOT_OURS），或改变返利类型与份额。修改 pending 行不改已写入的 sync_start_at；改到一个还没有 sync_start_at 的联盟账号时，以修改时刻写入该账号的 sync_start_at（代理补全的默认）。
- 同一 app × platform × union_account_id × pid_scene 只允许一条 active（编排裁定 D10-231，2026-10-23，修正 D10-152 ⑦；Jev B 0.88，需负责人 0.19）：同一联盟账号同一场景启用第二条被拒绝，返回 30155（13 §13.11 登记，契约 CT-24h 按 301 段顺序取号，编排裁定 D10-176，2026-10-23 回写；编号不变，只改触发条件）。不同联盟账号可以各有一条同场景的 active；同一平台可有多个联盟账号、用户按联盟账号绑定（BR-ID-19），转链时取哪个账号的推广位见 BR-ATTR-05 细则「open 业务校验的先后」⑦（编排裁定 D10-233 ③，2026-10-23；原写「转链时按用户绑定的联盟账号取推广位的现有做法不变」）。换推广位按上一项的顺序，新的一条在同账号旧的停用之后再启用。原写「同一 app × platform × pid_scene 只允许一条 active」，没有区分联盟账号。
- 花卷云忽略确认时刻与截图随启用请求一并提交，写入后才完成 pending → active；截图只收 PNG、JPEG，≤ 5 MB，存 OSS 私有 bucket（代理补全的默认）。

#### BR-ATTR-03 细则 · 双品牌隔离

- 状态：已确认
- 默认值：—
- 决策人：负责人
- 依赖平台能力：—（花卷云侧过滤机制已拆到 BR-ATTR-28）
- 状态变更（2026-09-30）：原条目把花卷云侧过滤（媒体级覆盖、100 条上限、AF-07 付款后 30 分钟核对）与隔离原则一并标为已确认；按 README §0.3，未实测的外部行为不能标已确认，拆出为 BR-ATTR-28（待验证）。本条只保留隔离原则，状态仍为已确认
- 取代：
  - PRD评审（F-29）：「经花卷云降级转链/拉单——作废」
- 来源：00_总览与决策.md §3.1 D1；02_系统架构.md §6.3、§12.3；PRD v2.1 §3.1、§3.2 硬规则 1–4；PRD修订_后端功能规划 §2.2；07_功能对照清单.md §4 #8
- 需同步修改的规划文档：00_总览与决策.md §3.1 D1「影响」列改为「花卷云填'忽略的 PID'（效果待 AF-07 验证，BR-ATTR-28）」；README 规则索引新增 BR-ATTR-28、状态计数待验证 +1；15 §15.1 登记 BR-ATTR-28，§15.2 删去 BR-ATTR-03 行（已同步，2026-12-22 核对）

**权限未批前**：只能用录制回放开发，不得借用花卷云接口过渡。

#### BR-ATTR-04 细则 · 共用联盟账号可靠性

- 状态：待验证
- 默认值：共用联盟账号（保留已有高级权限）；验证不通过的平台单独改为新开账号；京东单个端不通过时只停该端
- 决策人：负责人
- 依赖平台能力：淘宝 06 Q-G1：同一买家两媒体备案后 relation_id 是否相同、adzone_id 能否可靠区分；拼多多 06 Q-G7：两 App 授权后 custom_parameters 是否互相覆盖；京东 06 Q-G6：subUnionId 回传完整性（App 原生、H5、scheme、鸿蒙分别验证）
- 取代：无
- 来源：06_待补信息清单.md Q-A4、Q-G1、Q-G6、Q-G7；PRD v2.1 §3.2 待真机验证、§18；PRD修订_后端功能规划 §12.2 V1；PRD修订_双品牌与Agent找货 §1.2
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**验证方法**：同一买家账号先在优券汇完成备案并下单 1 笔，再在新 App 备案并下单 1 笔。对比两笔订单的 relation_id、adzone_id（拼多多对比 custom_parameters，京东对比 subUnionId），确认新 App 只入库第二笔。每个平台至少 3 组账号。

**结果**记录在 规划/09 对应行，并附接口响应样例的路径。

#### BR-ATTR-05 细则 · 归因身份只由服务端注入

- 状态：默认假设（细则「缓存键」一项已确认，见下行）
- 默认假设与已确认的拆分（写法同 BR-AI-04 细则「已确认与待验证的拆分」）：本次新增的已确认部分是细则「缓存键」一项（负责人 2026-10-23 在对话中确认架构评估 R-12「按实际做法改写」，`docs/changes/20261023-R12-转链缓存键.md`）：转链缓存的有效期、禁止跨用户与跨场景复用、缓存不替代授权校验、身份组成、归因参数或推广位变化即不命中与后台重置时的清除、无返利与带归因两种身份互不命中、单飞与缓存降级同一身份、淘礼金领取链接不进此缓存。这一项不按默认假设交 Jev 判断，改动须负责人决定（规划/11 §7.1）。本条正文与细则里另有已注明负责人确认的内容（G-08 默认处理：open 的归属校验只在本条维护（合并 BR-AI-11、BR-PRICE-12 的校验）与正文 ②③⑤ 的取舍，负责人 2026-09-30 确认；「App 内打开链接的入口」「别人的分享 link 不可用」，负责人 2026-10-06 确认），按各自注明处理，本行不改变它们的状态；没有注明负责人确认的其余内容仍为默认假设
- 默认值：按上述 ①–④ 处理；③ 选择“为当前用户重新转链”而不是报错，理由是不丢单，也不会把订单记到链接主人名下；link_id 不设打开期限，expire_at 只管返回的 URL
- 决策人：负责人
- 依赖平台能力：联盟口令、短链的实际有效期（09 核实），决定分享 URL 7 天是否可用
- 取代：
  - 01_需求规划.md E05 F-LINK-10：「分享类链接过期后自动重新转链 → 过期后经 open 按快照重新转链，link_id 不变、不续期」
  - 以下 2026-10-23 由细则「缓存键」取代（负责人决定 R-12）：本细则原写「`convert:{app_id}:{snapshot_user_id}:{platform}:{product_key}:{pid_scene}`，TTL ≤900 秒……键末尾另加 `:nr`」；BR-AI-04 细则「转链缓存」原写「不带用户归因参数的转链结果不得缓存，也不得返回给 `links/open`」「用户授权、重新授权、绑定释放……时清除该用户全部转链缓存」；BR-PRICE-13 细则原写「身份键由身份主人、推广位与是否带用户参数（no_rebate）组成」；BR-ID-17 正文原写「不得复用授权前或其他身份下的 convert_result 缓存」
- 来源：02_系统架构.md §6.1、§9.2；04_数据模型与契约.md §1、§3.2 links、§7；PRD修订_后端功能规划 §1.6、§2.2、§2.4；PRD v2.1 §10.4、§10.5；01_需求规划.md E05 F-LINK-10、E07 F-AGENT-08
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**要防的资损**：订单记到别人名下（后端 §1.6）。

**例**：用户 A 的 Agent 卡片链接 L1（scene=agent）被截图转发，B 在自己的 App 里通过深链打开 L1 → 服务端新登记 L2（user_id=B, scene=agent），用 B 的 relation_id 转链；L1 仍归 A，不受影响。B 的淘宝没有 active 绑定时 → 返回 30101 + auth_url，state 绑定 L2。

**例**：A 的淘礼金链接 L4 被 B 打开 → 为 B 按 scene=detail 走自购位转链，提示“该淘礼金仅限原用户使用”，不消耗淘礼金预算。

**例**：A 分享的 L3（share）被未登录的 C 在微信里打开 → 用 A 的身份和分享位转链，订单归 A（BR-ATTR-10）。10 天后 D 再打开 L3 → 已超过 expire_at，仍是 L3，按 A 的快照实时转链，link_log 记 expired=true。如果此时 A 的淘宝绑定已不是 active → 中间页显示“分享链接已失效”。

**缓存键**（已确认：负责人 2026-10-23，R-12，`docs/changes/20261023-R12-转链缓存键.md`。本项是转链缓存的唯一出处，BR-AI-04、BR-PRICE-13、BR-ID-17、BR-PROD-07 等处只写指针）：
- 转链缓存（含淘宝的打开指令）≤900 秒，禁止跨用户、跨场景复用；淘宝转链失败退回的 openByCode 只缓存 1 分钟，之后点击重新转链（2027-01-01）。
- **缓存不替代授权校验**：命中缓存与取价失败时的缓存降级，都只在本次授权校验之后才读。带归因的 open 须校验通过（淘宝有 active 绑定、拼多多备案有效、绑定不是 blocked；分享 link 判分享者），校验不通过的照常返回 30101 / 30102 / 30111 / 30153，读不到缓存；无返利购买按 BR-ID-18 跳过授权门，只读无返利身份下的条目。
- 一个条目只服务同一身份，身份由以下各项共同确定：app_id、身份主人（快照 user_id）、平台、product_key、pid_scene、实际选中的推广位（联盟账号与 pid）、归因参数（淘宝为绑定的联盟账号与 relation_id；拼多多为绑定与 custom_parameters；京东为 subUnionId，私域推广位模式下为用户的私域推广位；京东、拼多多在点击码开关打开时含点击码；special_id 启用时计入；其他平台接入时补）、是否无返利。实现可以把后几项放进与条目同存的版本标签，标签不同即不命中；实现另加更细的项（如原始商品 ID、外跳方案变体）只会更严。
- 归因参数或推广位有任何变化时，旧条目不得命中；后台重置绑定时尽力清除该用户的条目，清除失败不影响重置。
- **两种身份互不命中**：无返利请求任何时候拿不到带归因的结果（BR-ID-18），带归因的请求也拿不到无返利结果；非无返利的 open 不得返回不带用户归因参数的结果。原「无返利结果键末尾另加 `:nr`、两种结果互不命中」（2026-10-06，规划/12 §9 L-15 的同步）并入本项。
- 单飞（身份相同的重复 open 合并为一次复核、共用结果，BR-PRICE-13 细则「单飞与转链缓存按身份键隔离」）与取价失败时的缓存降级用同一身份。
- 淘礼金领取链接不进此缓存。

**例（游客 link）**：游客在设备 D1 生成 L6（user_id 为空），登录为 U 后在设备 D2 打开 L6 → 按 U 打开，写 L6.user_id=U（只写一次），不比对 device_id。之后 V 登录打开 L6 → 属他人，按 ③ 为 V 新登记 L7，比较基准沿用 L6 的 quoted_final_price_fen，响应带 new_link_id=L7。

**例（无效 link）**：link_id 不存在或属于其他 App → 30144。

**为什么不拒绝换设备或转发的 link**：按当前身份重新转链，订单归属正确、用户可以买；直接拒绝只会让用户买不了。

按 G-08 默认处理（合并 BR-AI-11、BR-PRICE-12 的校验），已由负责人确认 2026-09-30。

**open 业务校验的先后**（2026-10-06，规划/12 §9 L-13 的同步：按 规划/02 §5.1 与 规划/12 §2.1 已画的顺序和各条现行文字归拢，不改各项的判定与返回码）：BR-ID-01 ①–⑭ 通过后，open（含 H5 的 convert）的 ⑮ 业务校验按下列顺序，同一请求只返回第一个命中的。
- ① link_id 存在且属于本 App，否则 30144（正文 ⑤）。
- ② 定身份主人：分享 link 按正文 ① 与 BR-ATTR-11；非分享 link 未登录返回 10001（④），本人、游客、他人的 link 按 ②③。
- ③ 生产环境里该端没有已验证的跳转路径返回 50301（08 §13.11 50301 行 ①；原为平台开关一步，2027-01-01 起没有开关，BR-PROD-10）。
- ④ 站长授权过期或失效（BR-ID-24）：淘宝、身份主人是当前用户而绑定不是 active 也不是 blocked → 30101 / 30102（data.reason=auth_unavailable），带 no_rebate=true 也一样；该平台转链依赖这项授权 → 50301（data.reason=maintenance）。别人的分享 link 不在这一步判，按细则「别人的分享 link 不可用」在 ⑥ 判分享者的绑定。
- ⑤ 无返利购买分流（BR-ID-18）：身份主人是当前用户时跳过 ⑥；别人的分享 link 忽略 no_rebate。
- ⑥ 授权门：30101、30102、30153（BR-ID-17）、30111（BR-ID-22）；分享 link 判分享者的授权。
- ⑦ 推广位：按 BR-ATTR-08 由 scene 推出 pid_scene；按最终有效身份与平台模式找不到可用推广位时不转链（union_pids 里该场景 active 的推广位；京东降级为私域推广位时按 BR-ATTR-06 取 user_union_positions 里该用户 active 的私域推广位，视同 self_buy；no_rebate 按 BR-ATTR-08 改用 self_buy 位，不沿用原 scene），不得改用 fallback 位、其他场景的推广位或任何默认值。返回 50301（见下文「取哪个联盟账号下的那条」；规划/12 §9 L-13）。
  - 取哪个联盟账号下的那条（编排裁定 D10-233 ③，2026-10-23；照现有实现 B1-19d 登记，是代理补全的默认；同一场景不同联盟账号可各有一条 active，BR-ATTR-02 细则、D10-231）：
    - 淘宝、拼多多：身份主人在该平台有未释放的联盟绑定（BR-ID-19，status 为 pending_auth、active、invalid、blocked 之一的那一条，至多一条）时，用该绑定所属的联盟账号，取这个账号在该场景 active 的推广位。
    - 身份主人在该平台没有未释放的绑定时，按现有实现：先取该平台 self_buy 场景当前生效的推广位（不分账号、启用最早的 active 那条）所属的联盟账号；该平台没有 active 的 self_buy 推广位时，取该平台排序第一的联盟账号（按 union_accounts 的 created_at、id 升序，即最早登记的那个；编排裁定 D10-239 ①，2026-10-23，B1-22l 实现，代理补全的默认；原按 updated_at、created_at、id 升序，updated_at 会随重新授权等更新变化）。再取这个账号在该场景 active 的推广位。拼多多在这种情况下查询备案和随后写入的绑定也用这个账号（BR-ID-22）。
    - 选定的账号在该场景没有 active 推广位 → 不转链（50301），不借用其他账号的推广位；生成分享（`POST /v1/shares`）没有生效的分享推广位时同此，返回 50301（2026-12-22 编排裁定 D10-4358，代理补全的默认，00 §8 第 ① 类；负责人可改）。本细则 ④ 的站长授权是否过期也按这里选定的账号判（BR-ID-24 ④）。
    - 京东：没有用户联盟绑定，不按账号筛选，取该场景启用最早的 active 推广位（现有做法）。
  - 登记哪一条（2026-12-23 编排裁定 D10-4438、D10-4441，代理补全的默认，00 §8 第 ① 类；负责人可改；分批实现）：同一次请求里既登记 link 又转链的，identity_snapshot 里的推广位就是这次实际转链所用的那一条，登记与转链之间换了推广位的也算。本人的 link 因价格变化换新 link_id 的，记这次实际所用的推广位，不沿用旧 link 的。他人打开分享 link 的不变，沿用原 link 的 identity_snapshot（BR-PRICE-12）。已登记的 link 不回写。
  - 登记时怎么选、对不上怎么办（2026-12-23 编排裁定 D10-4523，代理补全的默认，00 §8 第 ① 类；负责人可改；分批实现）：
    - 出卡登记当时不转链，按登记那一刻的「取哪个联盟账号下的那条」选；选定的账号在该场景没有 active 推广位时记空，不借用其他账号的。之后换推广位、换绑定不回写，点击购买时照常按当时的推广位转链。
    - 游客卡没有身份主人：不分账号，取该场景启用最早的 active 推广位；登录认领时不改。
    - 授权没过而 link 照样入库的（⑥ 的 30101、30102、30111、30153）：登记按上文算出的那个账号的推广位。
    - 本次请求里新登记的 link，推广位与实际转链要用的对不上时（两次读取之间换了推广位或换了绑定）：返回 50303，本次登记与备案写入一起回滚，重试按新的走。打开已有的本人 link、他人打开分享 link、无返利购买都不做这个比对。
    - 拼多多激活绑定时，返回的绑定属于另一个联盟账号的（期间并发绑定）：同样返回 50303 并回滚，不沿用旧账号的查询结果；重试按新账号核对备案（BR-ID-22）。
- ⑧ 价格复核与转链（BR-PRICE-13；淘宝转链失败不返回 50303，见正文「2026-10-03 淘宝」）。

**App 内打开链接的入口**（2026-10-03，功能对照 G-03；按功能对照 Q-03 默认 A「做，放进第一版的分享任务」写，负责人 2026-10-06 已确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §4；docs/changes/20261003-功能对照补缺.md。open 的归属处理不变）：

- 入口：路由 `LinkLanding`（规划/01 §4.2），参数只有 link_id；可由深链 `https://<链接子域>/r/LinkLanding?link_id=…`（规划/03 §4.4）进入，分享中间页的【在 App 中打开】用的就是这条深链。
- 页面先调 `GET /v1/links/{link_id}` 取卡片：只读，不登记新 link、不写 link_log、不转链；卡片字段与分享中间页相同，不含返利金额（BR-PRICE-06、BR-ATTR-10）。用户点购买才调 `POST /v1/links/{link_id}/open`，open 的归属处理只按本条 ①–⑤ 与 BR-ATTR-11，本入口不另设规则。
- 分享 link：任何人都可以打开，未登录也可以点购买（①）；页面不显示打开者可得的返利，也不提供把链接换成打开者本人链接的入口（BR-ATTR-10）。
- 分享者本人打开自己的分享 link：`GET /v1/links/{link_id}` 返回 viewer_is_sharer=true，卡片上方显示一句提示（BR-TEXT-14 link_landing.owner_hint）；点购买后按 BR-ATTR-11 由服务端新登记自购 link。
- 非分享 link（例如别人的卡片链接被做成深链转发）：同样先出卡片，点购买时按 ②③④ 处理（未登录 10001；他人的 link 由服务端为当前用户新登记并返回 new_link_id）。
- link 不存在或不属于本 App：`GET /v1/links/{link_id}` 与 open 都返回 30144。本页没有卡片数据可供重新转链，显示空态（BR-TEXT-14 link_landing.invalid），标题下面一句原因 `link_landing.invalid_reason.not_found`（2026-12-08 补键，改进稿第 3 批「链接落地页」画板），不自动重试。
- 分享中间页（App 外 H5）：`GET /v1/share-pages/{link_id}` 多返回 `open_in_app_url`（即上面的深链；开关 share.open_in_app.enabled 默认 on，关闭时为 null、页面不显示按钮）。微信内不显示这个按钮，改为引导用浏览器打开（BR-TEXT-14 share_page.open_in_browser_hint）；按钮与引导文案不得带返利、红包等利益表述（规划/09 CAP-X-03 记录的微信外链规范）。深链的关联文件只放链接子域，不放分享页域名（规划/02 §3.4）。
- App 没有被拉起时（未安装，或系统没有接管这条深链），链接子域按 link 类型分流（规划/02 §3.4；2026-10-03 按评审补）：分享 link 回到它的分享中间页，页面改为显示下载入口；非分享 link 到下载引导页，link_id 不存在时同样到下载引导页，对外不区分这两种情况。下载引导页是不取任何 link 数据的静态页：匿名访问者只看到应用名称与图标、下载入口和【已安装，重新打开】按钮，看不到商品、价格、返利，也看不到链接主人的任何信息；该页不调用 `GET /v1/share-pages/{link_id}`（它对非分享 link 返回 30144），也不调用 `GET /v1/links/{link_id}`。安装并登录后重新打开同一条深链，仍按上面的规则进 LinkLanding。
- 淘宝：App 外仍按 BR-ATTR-10 细则（负责人 2026-10-03 确认）用预先转好的推广链接与淘口令；在 App 内经本入口打开时，open 按本条「2026-10-03 淘宝」说明下发带分享者身份的打开指令。两条路并存。

**例**：A 分享的 L3，C 在浏览器里的分享页点【在 App 中打开】→ C 的 App 进入 LinkLanding，看到商品、券与券后价（没有返利金额）→ C 点购买 → open 用 A 的身份与分享位 → 订单归 A（BR-ATTR-10）。A 自己点同一个按钮 → 页面提示这是自己分享的商品 → 点购买 → 新登记 L5，走自购位（BR-ATTR-11）。

**别人的分享 link 不可用**（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md；规划/12 §9 L-14）：分享 link 只用分享者的身份打开，不在原分享 link 里换成打开者的身份。以下只管打开者不是分享者的情形；分享者本人打开自己的分享 link 仍按 BR-ATTR-11。
- 分享者的授权已失效（淘宝绑定不是 active，拼多多备案失效）：open 按正文返回 30102（淘宝）或 30111（拼多多），不带 auth_url 与 state，并在 data.reason 带 `sharer_auth_invalid`（表示失效的是分享者的授权；2026-10-09 代码仓库 CT-02g 分配，见 08 §13.11），客户端据此与打开者本人待授权区分。站长授权失效期间（BR-ID-24）同样按分享者的绑定判断、按本项返回，不返回 data.reason=auth_unavailable。
- 分享者换绑淘宝之后的旧分享（负责人 2026-12-23 确认，`docs/changes/20261223-分享换绑与邀请奖励时限.md`）：旧分享不再可用，提示重新分享。以下答法是代理补全的默认，负责人可改：
  - 分享者现在的淘宝绑定是 active，但联盟账号或 relation_id 与这条分享 link 生成分享时用的不同（后台重置授权后重新授权得到另一个 relation_id，BR-ID-19、20）→ App 外中间页与 App 内 open 都按上一项返回 30102（data.reason=`sharer_auth_invalid`）；取淘口令不返回口令，按 BR-ATTR-10 细则「票据与限频」返回 20001（data.fields=[ticket]）。重新授权得到相同 relation_id 的照常可用。
  - 生成时没有留下 relation_id，或者分享者现在的绑定没有可用的 relation_id，对不出是否相同的，按不同处理。
  - 只管淘宝。只决定旧分享还能不能打开，不改订单归属：已经发出去的链接或口令带来的订单，包括换绑之后、冷却期内付款的，仍只按 BR-ATTR-07 判定。其他文档写的「分享者授权失效」都包含这一种。
- 本次到此结束：客户端不弹授权、不引导打开者授权、不重放这条分享 link，也不提供无返利购买。App 内 LinkLanding 显示 link_landing.invalid 空态（BR-TEXT-14 表 C，带【去搜索】），原因一句用 `link_landing.invalid_reason.sharer_auth_invalid`（2026-12-08 补键，后半句取 H5 中间页这一句；不向打开者说是分享者的授权失效）；H5 中间页按正文显示「分享链接已失效，请联系分享者重新分享」。打开者要买，自己搜索或粘贴这个商品，另建本人的自购 link（BR-ATTR-10 细则「如果 B 想自己拿返利」）。
- 打开者对别人的分享 link 带 no_rebate=true：忽略这个参数，按 no_rebate=false 处理，仍用分享者的身份与分享位，订单归分享者（BR-ATTR-10），link_logs 不记 no_rebate；分享者授权已失效或换绑后旧分享不可用时，按上面各项结束。
- 例：A 的淘宝绑定已失效，B 在 App 内打开 A 分享的 L3 并点购买 → 30102（data.reason 为分享者授权失效）→ B 的 App 不弹授权，LinkLanding 显示「链接已失效」与【去搜索】；B 搜到同一商品后点购买，用的是 B 自己新登记的自购 link，B 未授权淘宝时按 30101 走 B 本人的授权。

#### BR-ATTR-06 细则 · 用户归属参数格式

- 状态：待验证
- 默认值：attr_code 为 8 位 [0-9a-z]；京东用 n_{attr_code}（attr.jd.user_key_mode=sub_union_id）；拼多多 JSON 含 app、uid、sc 三个字段，lk 按开关可选；no_rebate 购买不带任何用户参数、不做绑定或备案校验；京东转链接口默认 common.get，W1 两个接口实测后按 subUnionId 可用性定（拍板第二批 TRADE-11）
- 决策人：负责人
- 依赖平台能力：京东 06 Q-G6：subUnionId 长度、字符集（是否接受小写字母），以及 H5/scheme/鸿蒙下单时能否回传；拼多多 06 Q-G7：两 App 授权后 custom_parameters 是否互相覆盖，以及长度上限；CAP-JD-05：subUnionId 是否获批、私域推广位上限与工具商权限（决定 attr.jd.user_key_mode）；CAP-TB-06、CAP-PDD-06：self_buy 位不带 relation_id / uid 能否转链（no_rebate 例外）
- 取代：
  - PRD v2.1 §3.2 / 修订① §1.2：「拼多多 custom_parameters 只有 app、uid——以 规划/04 为准，加 sc」
  - PRD修订_后端功能规划 §2.4：「未备案错误码 30002 → 规划/04 的 30101/30102」
  - 01_需求规划.md E05 F-LINK-04、F-LINK-05：「uid=&lt;user_id>、subUnionId=n_{user_id} → 改用 attr_code」
  - 09_平台能力验证/3_JD_京东.md CAP-JD-05 降级列与“待决策”：「京东降级方案与 common.get / bysubunionid.get 二选一只写在 09」→ 规则在本条维护（attr.jd.user_key_mode、user_union_positions）；接口选择已由拍板第二批 TRADE-11 定（默认 common.get，W1 实测后按 subUnionId 可用性定），09 只保留实验与结论
- 来源：04_数据模型与契约.md §1 术语表、§7；01_需求规划.md E05 F-LINK-04、F-LINK-05、E09 F-ORD-03；PRD v2.1 §3.2、§8.1；PRD修订_后端功能规划 §2.2 备案绑定；09 CAP-JD-05；BR-ID-18、BR-ATTR-08（no_rebate）；docs/changes/20261001-拍板第二批.md（TRADE-11）
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）；另 04_数据模型与契约.md §3.2 新增表 user_union_positions；14 §14.1“京东转链接口 common.get vs bysubunionid.get”改为已定（拍板第二批 TRADE-11）；09 CAP-TB-06 验证项加“self_buy 渠道推广位不带 relation_id 能否转链”，CAP-PDD-06 加“不带 custom_parameters.uid 能否转链”（04 已加表，14 已不再列；09 这两条没有单列，现由 CAP-TB-07、CAP-PDD-07 里不带用户参数的测试订单一并验证，2026-12-22 核对）

**例**：用户 attr_code=k3m9x2qa。京东 → subUnionId=`n_k3m9x2qa`；拼多多自购 → `{"app":"n","uid":"k3m9x2qa","sc":"self_buy"}`（44 字节）；attr.click_code.pdd=true 时最长样例 `{"app":"n","uid":"k3m9x2qa","sc":"taolijin","lk":"a1b2c3"}`（58 字节，≤64 字节控制值）。

**no_rebate 例外**：BR-ATTR-08 规定 no_rebate 购买（BR-ID-18）用 self_buy 位、不带用户参数，与本条“淘宝不得不带 relation_id 转链”是例外关系，不是冲突：UnionIdentity 构造时先判 no_rebate，为 true 则跳过绑定 / 备案校验与用户参数注入，不返回 30101、30102、30111。self_buy 位不带 relation_id 能否转链，在 09 CAP-TB-06 验证（需同步在 CAP-TB-06 验证项中加一条“self_buy 渠道推广位不带 relation_id 能否转链”）；拼多多不带 custom_parameters.uid 同理在 CAP-PDD-06 验证。

**京东降级例**：CAP-JD-05 结论为 subUnionId 未获批、工具商权限已批 → 负责人把 attr.jd.user_key_mode 改为 private_position。用户 U 首次京东转链 → position.create 得 positionId=9001，写 user_union_positions(U, jd, 9001)，用 9001 转链；订单回传 positionId=9001 → App 归属命中、反查得 U。第 5001 个需要分配的用户 V → 不再分配，V 的京东转链用 self_buy 位、不带用户键，订单进未归因池，V 在订单页看到 claim_required 文案并提交找回。

**为什么不用 user_id**：分享链接会被发到微信群，URL 里的参数谁都能看到。放 user_id 会暴露内部 ID 和注册规模，也把联盟参数和 ID 生成方式绑死了。

**异常**：京东订单 subUnionId 为空 → 进未归因池（常见于 H5/scheme 下单时参数丢失，待 06 Q-G6 验证）。拼多多 uid=zz000000，但本 App 没有这个 attr_code → 进未归因池并告警（可能是参数被篡改，或与其他 App 串号）。拼多多 uid 为数字 880123 → 解析失败。

**扩展**：京东、拼多多的点击级 link 短码（lk）见 BR-ATTR-15，验证前不下发。

**不做 PID 池**：按场景分推广位（BR-ATTR-08）+ 用户级归因参数识别用户，不做拼多多“每人一个 PID”的 PID 池（来源：PRD修订_后端功能规划 §13.2 #4）。

**与 BR-ID-22 的关系**：BR-ID-22 把联盟参数中的用户标识写成 ext_uid（HMAC-SHA256 截断 16 位 hex，京东 `n_{ext_uid}`，拼多多 uid=ext_uid）。按 C-04 建议默认采用本条的 attr_code：8 位比 16 位短，给 BR-ATTR-15 的 lk 留出长度；两者都不放 user_id 明文。最终以 06 Q-G6/Q-G7 实测的长度上限与字符集为准；实测前拼多多 custom_parameters 总长按 ≤64 字节控制（BR-ID-22，待核实）。按 C-04 默认处理，已由负责人确认 2026-09-30。

#### BR-ATTR-07 细则 · 淘宝按付款时点绑定归属

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md §8 ADD-01：用户淘宝授权一次绑定、永久有效，不提供用户自助换绑，绑定只在注销时释放、释放后冷却 30 天，C-05 结案；原为待决策）
- 负责人意见（2026-09-30，docs/changes/20260930-拍板第一批.md §3）：遵循淘宝联盟官方开发文档实践；官方文档核对（09 V-06）后按文档定稿
- 状态变更：默认假设 → 待决策（2026-09-30，C-05）→ 已确认（2026-10-01，ADD-01）
- 默认值：按 attr_at 落在 [bound_at, COALESCE(cooldown_until, released_at)) 内的绑定归属；绑定释放（注销释放、后台重置授权）后 relation_id 冷却 30 天，冷却期内继续按区间归属原用户、不可被他人占用；冷却用 released + cooldown_until 表达，不新增 cooling 状态。理由：保留前稿“冷却期内旧链接订单仍归原用户”的效果，少一个状态值
- 决策人：负责人
- 依赖平台能力：淘宝点击有效期（09 核实），决定冷却期下限
- 取代：
  - PRD修订_后端功能规划 §2.2：「relation_id 冲突错误码 30003 → 30151；换绑每 90 天最多 1 次 → 30 天间隔与 30 天冷却（BR-ID-19）」
  - PRD v2.1 §8.3：「旧 relation_id 失效后订单按原用户归属截至换绑时刻——并入本条的归属区间规则（截至冷却结束）」
  - 04_数据模型与契约.md §4 绑定状态机：「换绑冷却 30 天后 → released（冷却期内状态未定义）→ 换绑成功即 released，冷却由 cooldown_until 表达（BR-ID-19）」
  - 本主题前稿 BR-ATTR-07：「解绑或换绑时旧绑定立即进入 cooling（新增状态），released_at=unbound_at+30 天，每小时扫描改 released；30152=名下已有 cooling 绑定 → 按 C-05 并入 BR-ID-19：新授权成功才替换，released_at=换绑时刻，cooldown_until=+30 天，归属截止取 cooldown_until；30152 按 BR-ID-19（距 activated_at 不足 30 天）」
  - 本条 2026-10-01 写法：「被换绑替换的绑定取 cooldown_until（由 BR-ID-19 在换绑成功时写入）；注销释放的绑定取 released_at（BR-ID-20 规定其 cooldown_until=released_at）」「换绑、冷却与恢复见 BR-ID-19」（拍板第二批 §8 ADD-01：取消用户自助换绑，释放后统一冷却）
- 来源：04_数据模型与契约.md §1、§2 union_binding_status、§3.2 union_bindings、§4 绑定状态机；01_需求规划.md F-ACC-10（注销置 blocked）；PRD修订_后端功能规划 §2.2、§2.5 第 4 步、§1.6；PRD v2.1 §8.3；参考_花卷云功能查漏底稿 §3、§16 #5；BR-ID-19、BR-ID-20；08 §14.3 C-05；docs/changes/20261001-拍板第二批.md §8 ADD-01
- 需同步修改的规划文档：4 处（计数仅作记录，落点见 README §0.6）

**时间比较**：统一存 timestamptz，比较用绝对时刻；展示时用 +08:00。区间左闭右开：attr_at = bound_at 归新绑定，attr_at = cooldown_until 不归旧绑定。

**例**：A 在 2026-10-01T10:00+08:00 绑定 R；A 反映错把家人的淘宝号授权给了自己，10-06T00:00 客服在后台「重置授权」（BR-ID-20）→ R 那条 released_at=10-06T00:00、cooldown_until=11-05T00:00；A 下次购买重新授权得到 R2 → 新行 active（bound_at=该时刻）。
- 10-10 付款、订单带 R（A 点过的旧链接）→ A（attr_at &lt; cooldown_until）
- 10-20 B 备案得到 R → 30151（R 冷却中，不透露原因）
- 11-06T09:00 B 绑定 R（冷却已结束）
- 付款 2026-11-04T23:59:59 → A
- 付款 2026-11-05T12:00 → 找不到绑定，进未归因池
- 付款 2026-11-06T09:00:00 → B（bound_at ≤ attr_at，边界含等号）
- 11-10 才同步到一笔 attr_at=10-03 的订单 → 命中 A 已 released 的那条绑定的区间 → A
- 用户不能自助换绑：A 在 App 内没有「更换淘宝账号」入口；A 用另一个淘宝账号重新授权时按 BR-ID-19、BR-ID-21 处理（不替换已有绑定）。

**为什么冷却 30 天**：淘宝点击有效期没有来源（09 U-17，待 CAP-TB-05 与 06 Q-G13 核实），BR-ATTR-13 规定核实前冷却期下限暂取 30 天；30 天的用意是覆盖旧链接的有效期，使 A 旧链接带来的订单不会在 B 绑定之后付款时落到 B 名下。平台核实后，如果点击有效期超过 30 天，必须同步调大冷却期。

**注销用户**：见 4.3 第 2 条（BR-ID-20）。

C-05 已由负责人决定（拍板第二批 §8 ADD-01）：一次绑定永久有效，不提供用户自助换绑，绑定只在注销时释放（释放后冷却 30 天）；后台「重置授权」（拍板第二批 OPS-11）保留，用于错绑纠正。

#### BR-ATTR-08 细则 · 自购与分享判定

- 状态：默认假设（其中「拼多多单推广位、buy_type 按服务端登记的 link 判」为负责人 2026-11-25 确认，编排裁定 D10-2970 第 6 条，单独标已确认；条目状态仍为默认假设，计数不变）
- 默认值：按上表映射；淘礼金订单用户份额默认为 0；fallback 位不用于转链，只作白名单保留位（拍板第二批 TRADE-19 已确认）
- 决策人：负责人
- 依赖平台能力：拼多多订单回传的 custom_parameters（含 lk）在各下单路径（H5、未安装拼多多、隔日加购、转发）是否完整保留——未核实（09 CAP-PDD-05）；若存在「uid 在而 lk 丢」，分享单会按 self 入账，上线验收单列「拼多多分享单 scene_basis=link 的比例」（BR-ATTR-23），门槛由负责人定
- 取代：
  - 本条 2026-11-25 前对拼多多的做法：按场景各用一个推广位（self_buy / share / agent / query），buy_type 按订单推广位的 pid_scene 判（①），推广位为兜底位时读回传的 custom_parameters.sc（②）（负责人 2026-11-25 确认改为单推广位、按服务端登记的 link 判，回传的 sc 不参与资金判定；依据多多进宝官方问答「同一推手用多个 pid 需逐个授权备案」，见 规划/09 4_PDD §4.7）
  - 02_系统架构.md §7.3：「反查不到记 self_buy（pid_scene 值）→ 统一为 buy_type=self、scene_basis=fallback」
  - PRD修订_后端功能规划 §2.4：「scene 值 self_buy、h5_activity → 规划/04 的 scene 枚举（detail/h5 等）」
  - PRD v2.1 §10.18、§10.21：「link_log.scene 预留值未给出 pid_scene 映射——在本条补齐」
  - 本主题前稿 BR-ATTR-08：「P1 scene 含 digest、new_arrival、promo_reminder、replenish → 按 13 §13.2 不扩 scene，改记 sub_scene 或 watch.type」
  - 本条 2026-10-01 写法：「映射到入账账户：share → USER_PROMO；self_buy/agent/fallback → USER_SELF」（单一余额，拍板第二批 §8 ADD-06）
- 来源：04_数据模型与契约.md §2.2、§7；02_系统架构.md §6.3、§7.3；01_需求规划.md §3 分账口径、E09 F-ORD-04、J8；13 §13.2 scene 新增（P1）行；PRD v2.1 §8.2、§9.2、§10.21；PRD修订_后端功能规划 §2.5 第 4 步；docs/changes/20261001-拍板第二批.md（TRADE-19）；docs/changes/20261001-拍板第二批.md §8 ADD-06
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

| pid_scene | buy_type | 流水类型（入单一余额，BR-FUND-13） |
|---|---|---|
| self_buy | self | REBATE_CREDIT |
| agent | self | REBATE_CREDIT |
| taolijin | self | 默认不入账用户返利（用户份额 0，见 BR-TLJ/BR-FUND） |
| share | share | SHARE_CREDIT（分享者） |
| fallback | self | REBATE_CREDIT |

**为什么淘礼金默认不返利**：淘礼金已经从佣金里补贴过用户（记 MKT_EXPENSE），再按自购返利入账会重复补贴，导致预算超发。这与 01 分账口径“淘礼金商品默认不叠加自购返利”一致。

**例**：拼多多订单 pid=P-fallback，custom_parameters.sc=share → buy_type=share，scene_basis=param。sc 缺失 → buy_type=self，scene_basis=fallback。（2026-11-25 起拼多多按下一例判，本例只说明 ② 的一般写法。）

**例（拼多多单推广位，2026-11-25）**：用户 A 在 App 内分享商品 G，服务端登记 link（pid_scene=share，lk=q7w2e9，user_id=A，商品 goods_sign=G）并转链；好友打开下单，订单回传 custom_parameters 带 uid=A 的 attr_code、lk=q7w2e9，付款晚于 link 创建 → buy_type=share，scene_basis=link，记 SHARE_CREDIT。有人把链接上的 lk 改成别人的码 → link 的 user_id 不是 A → self、scene_basis=fallback；改成 A 另一商品的分享码 → 商品对不上 → self；回传里没有 lk → self。把 sc 从 self_buy 改成 share 不起作用（sc 不参与判定）。App 外打开自己的分享链接下单，lk 指向 A 自己的分享 link、三项对得上 → 仍按分享处理并按 BR-ATTR-11 细则人工复核，与按推广位判时相同。

**旁注 · 过渡口径（四推广位并存期间，编排裁定 D10-3278，2026-11-26；已事后报负责人、负责人可推翻，规划已合并）**：实现 ①（B1-08zza，#925，2026-11-27 已合并；实现 ② B1-08zzg 未合并，冻结到生产首单之后）先在四个推广位并存期间上线——拼多多订单回传带 lk 时按上文「按链接判」执行；回传完全缺 lk 时仍按订单推广位判（scene_basis=pid），由规则表 / 配置开关（缺 lk 时的依据 = `pid` | `self`，默认 `pid`）控制。正文「没有 lk 一律 self」的正式口径留到实现 ②（切为单推广位且必带 lk）落地时切开关生效；本旁注属分步上线过渡，不改变负责人 2026-11-25 确认的单推广位终态（D10-2970 第 6 条）。

**例**：淘宝订单 adzone 属于 Agent 位 → buy_type=self，scene_basis=pid，记 REBATE_CREDIT；source_scene=agent 由回填得出（BR-ATTR-15）。

**例（P1）**：摘要提醒里的商品被点击 → 转链 scene=watch_alert、pid_scene=self_buy，细分类型 digest 记在 sub_scene 或 watch.type，不作为 scene 取值。BR-WATCH 中把 digest 等写成 scene 的地方以 13 §13.2 与本条为准。

**第三方页容器回流**（2026-10-03，功能对照 G-02）：用户在 ExternalPage 里点到平台商品页、被转回本 App 商品详情后的购买，scene=detail、pid_scene=self_buy，不新增 scene 取值，来源只记在 spm（BR-ATTR-29）。

**no_rebate 购买**：用户在 BR-ID-18 选【仍去购买（无返利）】→ 用该平台 pid_scene=self_buy 的推广位转链，不带 relation_id、attr_code、sid 等任何用户参数；订单只做 App 归属、进未归因池，按 BR-ID-18 的找回证据规则处理。负责人若改为专用 fallback 位，只改推广位选择。按 G-07 默认处理，已由负责人确认 2026-09-30。

#### BR-ATTR-09 细则 · 归因依据字段拆分

- 状态：默认假设
- 默认值：拆成 scene_basis + user_basis；scene_basis 2026-11-25 加取值 link（BR-ATTR-08 拼多多单推广位，负责人确认，编排裁定 D10-2970 第 6 条）
- 决策人：代理可自定
- 依赖平台能力：—
- 取代：
  - 04_数据模型与契约.md §2.3：「attribution_basis：pid/param/fallback/claim/admin 单字段」
  - 本条正文 2026-10-18 前写法：「admin=后台变更（包括改派已归属订单）」（负责人 2026-10-18：后台不提供把已归属订单改给他人，BR-ATTR-20，docs/changes/20261018-改归属指编辑会员信息.md）
- 来源：04_数据模型与契约.md §2.3、§4.1 O11
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**原问题**：04 的 attribution_basis 把“场景依据”（pid/param/fallback）和“用户依据”（claim/admin）放在同一个字段里。找回通过后写成 claim，原来的 fallback 标记就丢了，“兜底判定为自购”的统计会失真。

**例**：订单 buy_type 按 fallback 判为 self，之后通过找回归属 → scene_basis=fallback、user_basis=claim。

#### BR-ATTR-10 细则 · 转链者、分享者与购买者

- 淘宝分享实现（负责人 2026-10-03 确认，docs/changes/20261003-淘宝转链改客户端百川.md §6-1）：分享时在 App 内用分享者身份转成我方推广链接并生成淘口令，分享内容带淘口令或推广链接；H5 分享中间页提供「复制淘口令」。取不到推广链接或口令时不生成淘宝分享，不以原链接代替。归属规则本身不变。
- 中间页的口令按打开环境区分（2026-10-03，按评审补，保守写法；第 2 轮修订）：
  - 展示：在系统浏览器里打开时显示【复制淘口令】；在微信内置浏览器里打开时不显示这个按钮，只显示「用浏览器打开」引导，到系统浏览器后再出现【复制淘口令】与【在 App 中打开】（BR-ATTR-05 细则「App 内打开链接的入口」；《微信外部链接内容管理规范》2.17，规划/09 CAP-X-03）。
  - 页面与首次响应不带口令：分享中间页的页面内容，以及 `GET /v1/share-pages/{link_id}` 的响应，在任何环境下都不含口令。口令只在用户点【复制淘口令】时才单独请求：`POST /v1/share-pages/{link_id}/tpwd`，带首次响应下发的短时票据 `tpwd_ticket`。
  - 票据与限频：票据只在服务端按请求的 UA 判断为非微信环境、且这个 link 有口令时下发，否则为 null（没有 UA 的请求按微信处理）。票据绑定 link_id，600 秒有效，最多换 3 次口令；取口令的请求按 IP 与 link_id 限频（默认同一 IP 对同一 link 每分钟 5 次，配置 share.tpwd_rate_per_min，超限 42901）。取口令的请求若 UA 是微信内置浏览器或没有 UA，或票据无效、过期、用尽 → 一律 20001（data.fields=[ticket]），不返回口令。 口令本身是公开的分享材料：票据与限频只用来降低被微信识别的概率和接口被滥用的程度，不承诺防止对多个分享链接批量取口令（第 3 轮评审）。
  - 缓存：这两个接口的响应都带 `Cache-Control: no-store`，不经 CDN 缓存；静态页面对所有环境是同一份，本身不含口令，按钮显示与否只取决于有没有票据。
  - 如实说明：UA 只用来适配展示，是客户端的声明，不能当作内容隔离的保证。伪装成普通浏览器的请求（包括平台的检测程序）能拿到票据并换到口令。这套做法只是降低分享页被识别为含口令的概率，不是保证；分享域名仍可能被微信封禁，一旦封禁所有分享链接在微信内都打不开。风险与取舍并入功能对照 Q-34（规划/06「功能对照待确认」，默认微信内不提供），负责人 2026-10-06 按默认确认：微信内置浏览器里不提供复制淘口令（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §4；规划/12 §9 L-12）。负责人确认的「H5 可以复制淘口令」按此在微信外生效。本项只管中间页展示什么，归属规则不变。

- 状态：默认假设
- 默认值：购买者不获得返利；中间页不引导购买者改用自己的链接。理由：联盟订单只能带一个身份；引导改链会直接拿走分享者的收益，损害分享积极性
- 决策人：负责人
- 依赖平台能力：—
- 取代：
  - 04_数据模型与契约.md §2.2 注：「分享单里的购买者自己能不能拿返利没有定义——本条定为不能」
- 来源：01_需求规划.md §2、J8、E13 F-SHARE-05；04_数据模型与契约.md §2.2；PRD v2.1 §9.2；docs/changes/20261001-拍板第二批.md（TRADE-06）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**例**：A 分享商品 X（券后价 9900 分，联盟佣金率 1000bp，预估佣金 990 分），B 在微信打开中间页后下单 → 订单 user_id=A，buy_type=share；A 的推广收益按 BR-FUND 的分成比例从 990 分中计算；B 在本 App 看不到这笔订单。

**如果 B 想自己拿返利**：B 必须在本 App 里自己搜索或粘贴商品转链（scene=clipboard 等），用的是 B 自己的链接。如果 B 点了 A 的链接之后又点了自己的链接，最终归属由联盟决定（BR-ATTR-12）。

**分享链接过期**：见 BR-ATTR-05、BR-ATTR-13（link_id 不变，按 A 的快照实时转链）。

**分享页与分享赚入口页**（2026-10-05，docs/changes/20261005-分享赚与范围调整.md §1；负责人确认「分享赚是转链后的分享链接，有商品素材」；以下实现约束是代理补全的默认，负责人 2026-10-05 确认，归属规则本身不变）：
- 生成：分享页 `ProductShare`（规划/01 F-SHARE-10）进页时调 `POST /v1/shares`，服务端用当前用户（分享者）的身份、以 share 场景登记一个新 link（pid_scene=share）并实时转链，同一请求返回分享链接 / 口令、海报、素材图地址、默认文案与 share 报价。授权前置与失败码按本条正文（30101 / 30111）；没有生效的分享推广位返回 50301（BR-ATTR-05 细则「open 业务校验的先后」⑦），拼多多备案查询失败返回 50303（BR-ID-22 细则），都不生成（2026-12-22 编排裁定 D10-4358）；分享者的拼多多绑定已停用（blocked）、同时站长授权又失效的，先答 30153（与 BR-ID-24 ④ 淘宝的先后一致；2026-12-23 编排裁定 D10-4515，代理补全的默认）；淘宝取不到推广链接或口令时整次不生成（上文「淘宝分享实现」）。本页内复制、保存、系统分享都用这一次生成的 link；再次进入分享页重新生成一个 link，不复用旧的（旧 link 照常有效、按 BR-ATTR-05 / 13 处理；分享者换绑淘宝后的旧分享除外，见 BR-ATTR-05 细则「别人的分享 link 不可用」，负责人 2026-12-23 确认）。
- 与 `inputs/parse`、`links/convert` 的关系：分享赚入口页 `ShareHub` 粘贴链接或口令时只调 `POST /v1/inputs/parse` 识别并出卡（只登记 link 与报价快照、不转链，拍板第二批 TRADE-03）；用户点【去分享】后由分享页按上一项生成分享 link，parse 登记的那条 link 不改成分享 link，也不用于分享。`POST /v1/links/convert` 只供没有 link_id 的 H5 购买入口，分享不经它。从收藏夹选商品同样只带 platform 与 product_key 进分享页。
- 素材图：只取联盟商品接口返回的图片地址（主图与多图字段，各平台能否用于分享以 规划/09 实测为准），在 `POST /v1/shares` 响应里原样下发，最多 9 张；服务端不下载转存、不改图、不加水印，也不把图片地址写入任何业务表（平台幂等模块按保留期缓存的整份响应不算，同键重放原样返回，2026-10-30 编排 D10-439）；拿不到多图时只给主图。海报仍按 TECH-13 由服务端出图。
- 收益提示：分享页给分享者本人显示的「预估推广收益」按 BR-PRICE-06（buy_type=share）计算，只出现在本页；分享出去的文案、海报、中间页与 `LinkLanding` 一律不显示（本条正文、BR-PRICE-06）。
- 范围：只对已登录、已绑手机、已完成该平台授权、满 18 周岁（BR-INV-19）的用户开放；内测期入口隐藏（拍板第二批 TRADE-21）。

**P1 备注：整段文案转链与素材库的默认约束**（2026-10-03，功能对照 G-35、G-42；第 4 批第 1 轮评审后从 规划/01 F-SHARE-06、规划/07 素材中心行移入，那两处只写目标、依赖与待确认事项。P1 立项前只是默认约束，不排开发，立项时按 规划/00 §8 细化）：
- 生成：链接一律按发起转换的人（整段转链的分享者，复制、保存或分享素材的人）的身份、以 share 场景实时生成（本条正文）；素材库只存商品引用（product_key）与文案模板，不存做好的链接或口令；官方选品清单与素材列表（01 F-SHARE-09）只下发公开摘要，用户点分享时再按当前身份现取限时分享方案（架构评估 `RA-09`，2026-11-26 补）。
- 全成全败：一段文案或一条素材里，任何一条链接转换失败，或它的平台发起人还没授权（按正文返回 30101 / 30111 的授权提示，授权后整段重新转换），整段不输出、整条不复制，不留未转换的购买链接，但**逐条返回每条失败链接的具体失败原因**，便于用户修改或补办授权（功能对照 Q-08 默认 A，负责人 2026-10-06 确认；选 B「没授权的那段保持原样」时改本项，并在转换结果里说明那段不带归因；逐条失败原因为架构评估 `RA-11`，2026-11-26 补）。
- 淘宝部分：取我方推广链接与淘口令的做法同上文「淘宝分享实现」，取不到就不生成、不以原链接代替；口令解析与口令生成权限获批前（规划/09 2_TB §2.5），含淘宝链接或口令的文案按上一项整段不输出。素材库的淘宝口令同此；功能对照 Q-09 默认 A 的题面写「取不到时只给分享页链接」，与此不同，立项时请负责人一并确认。
- 模板变量只用 BR-TEXT-20 的白名单，不出现收益金额。

#### BR-ATTR-11 细则 · 分享者通过自己链接下单

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2）
- 默认值：App 内自己打开 → 改为自购；App 外打开 → 按分享处理，字段核实前只做人工复核。理由：App 内能准确识别身份，不会误伤；App 外无法识别，只能靠风控
- 决策人：负责人
- 依赖平台能力：联盟订单是否返回可用于比对的买家信息（设备、支付宝、收货手机号），以及隐私政策是否已覆盖这一用途，在 09 中逐平台核实
- 取代：
  - 01_需求规划.md E09 F-ORD-04 验收：「同一会员从详情和分享面板各下一单，分别入两个账户（负责人确认本条后作废）」
  - PRD修订_后端功能规划 §2.12：「推广自买单作废——判定细则移到 BR-RISK，本条只管 App 内改链和数据使用限制」
- 来源：01_需求规划.md E09 F-ORD-04；PRD修订_后端功能规划 §2.12；PRD v2.1 §14.4；06_待补信息清单.md 等级条件
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**理由**：推广订单数计入等级晋升（L2：近 30 天推广订单 ≥10 笔），推广收益与自购返利的比例也可能不同。允许分享者自买，会被用来刷单套利。

**例**：A 在 App 内点自己分享卡片上的“去购买” → 新登记 L5（scene=detail），走自购位，按自购计入 A 的余额（REBATE_CREDIT）；原分享链接 L3 不受影响。A 把分享链接发到微信，自己在微信里打开并下单 → 先按分享单入账；如果联盟返回的字段与 A 一致，进人工复核，由风控决定是否作废推广收益。

**入口**（2026-10-03，功能对照 G-03）：App 内打开分享链接的页面是 `LinkLanding`（BR-ATTR-05 细则「App 内打开链接的入口」）。`GET /v1/links/{link_id}` 的 viewer_is_sharer 只用来显示提示（BR-TEXT-14 link_landing.owner_hint）；是否改走自购位，仍只由 open 时服务端按本条判定。

#### BR-ATTR-12 细则 · 多次点击、多入口、他人链接

- 状态：默认假设
- 默认值：联盟回传参数是唯一依据，系统不改写
- 决策人：负责人
- 依赖平台能力：淘宝 06 Q-G3：佣金归属优先级；淘宝 06 Q-G4：平台内 AI 助手下单是否保留归因；京东、拼多多：多次点击的归属规则（09 逐平台核实）
- 取代：无（02_系统架构.md §7.3 与 PRD v2.1 §9.2 都没有写多次点击、多入口、他人分享链接的处理，本条为补充；02 §7.3 没有相应的注，不需要删除）
  - 本条正文 2026-10-18 前写法：「改写已归属订单的 user_id 或 buy_type（唯一例外是管理员变更，见 BR-ATTR-20）」（负责人 2026-10-18：后台「改归属」指编辑会员信息，不是把订单改给他人，docs/changes/20261018-改归属指编辑会员信息.md）
- 来源：01_需求规划.md J1 步骤 3；02_系统架构.md §7.3；PRD v2.1 §9.2、§10.6.1；PRD修订_后端功能规划 §12.2 V8；06_待补信息清单.md Q-G3、Q-G4
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**联盟侧规则（待核实，不作为系统逻辑）**：公开资料显示多为“最后一次点击有效”；淘宝的佣金归属优先级为 预售 > 淘礼金 > 超级红包 > 口令（06 Q-G3）。这些信息只用于客服话术；JumpTip 写不写，按 BR-TEXT-12 细则「JumpTip」。

**例**：用户 U 在 10-01 通过 Agent 卡片点击商品 X，10-03 又从搜索页点击 X，10-03 付款。淘宝回传的是自购位 → buy_type=self；回填时取 pid_scene=self_buy 的最近一条（10-03 的 search 记录），source_scene=search。

**客服话术**：“订单归属以平台记录为准；下单前最后点的是谁的链接，订单通常就归谁。”

#### BR-ATTR-13 细则 · 四个时间窗口

- 状态：默认假设
- 默认值：W_click 三家均未配置（待 CAP-*-05、06 Q-G13 核实；核实前冷却期下限暂取 30 天，文案不写天数，不用于找回驳回原因）；W_link 自购和 Agent 15 分钟、分享 7 天；W_backfill 360 小时（暂定值，待点击有效期结果回写）；W_claim 720 小时（只在提交时校验）
- 决策人：负责人
- 依赖平台能力：淘宝、京东、拼多多各自的点击有效期（跟单周期），以及加购后下单是否计佣——在 09 中逐平台核实
- 取代：
  - PRD v2.1 §9.4：「找回范围为付款后 7 至 60 天 → 付款后 ≤30 天（规划/04、06 Q-B4）」
  - 01_需求规划.md J1 步骤 3：「对所有平台都写“点击后 15 天内有效” → 按平台配置，未核实的平台不写天数」
  - 01_需求规划.md E05 F-LINK-10：「分享链接 7 天与 JumpTip 15 天口径冲突 → 两者是不同的窗口，并存；分享链接过期后 link_id 不变」
- 来源：01_需求规划.md J1、J5、E05 F-LINK-10；04_数据模型与契约.md §2.3 EXPIRED_CLICK、§4.3；06_待补信息清单.md Q-B4、Q-G13；PRD修订_后端功能规划 §2.4、§2.5；PRD v2.1 §9.4；09 README U-17、附录 A-24
- 状态变更说明（2026-09-30）：删去“淘宝默认 15 天”与 JumpTip 写“15 天”的写法（三家点击有效期均无来源，09 U-17）；条目状态仍为默认假设
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）；另 14 §14.2 BR-ATTR-13 默认值列改为本条细则默认值；10_ID BR-ID-21 “付款前 15 天内点击”注明「待 CAP-*-05 点击有效期结果回写」（已同步，10_ID 后来改为引用 BR-ATTR-13 ③，2026-12-22 核对）

**例**（attr_at=2026-10-20T12:00:00+08:00）：
- link_log 2026-10-05T12:00:00 → 在回填窗口内（刚好 360 小时）；2026-10-05T11:59:59 → 在窗口外
- 找回可以提交到 2026-11-19T12:00:00，到 12:00:01 返回 30202 reason=CLAIM_EXPIRED；11-19T11:00 提交、11-21 客服审核 → 仍可以通过

**分享链接例**：A 在 10-01 生成分享链接 L3，B 在 10-09 打开 → 已超过 7 天，仍是 L3，按 A 的快照实时转链，写 link_log（event=open, expired=true）。

**JumpTip**：天数句按 BR-TEXT-12 的 jump_tip.&lt;platform>.claims_enabled 控制，默认 off；三家在 CAP-*-05 与 06 Q-G13 书面答复前不写天数，正文按 BR-TEXT-12 细则「JumpTip」（09 U-17、附录 A-24）。

**依赖同一未核实数值的规则**（点击有效期结果回写时一并复核）：W_backfill 360 小时（本条 ③）；BR-ATTR-18 证据窗口与 BR-ATTR-30 驳回原因 EXPIRED_CLICK 的“>360 小时”判据（点击有效期核实前，EXPIRED_CLICK 的用户文案不得写具体天数；这两条随订单找回 2026-12-18 已废弃）；BR-ATTR-07 冷却期下限；BR-ID-21 巡检条件（已改为直接引用本条 ③ 的窗口）——均待 CAP-*-05 点击有效期结果回写。

#### BR-ATTR-14 细则 · link_log 记录与保留

- 状态：默认假设
- 默认值：按日分区，留存见 BR-ID-30 ②；被工单引用的记录在分区删除前复制到 link_log_evidence（留存见 BR-ID-30 ②）；新增 event、pid_scene、opener_user_id、client、cache_hit、expired 字段
- 决策人：代理可自定
- 依赖平台能力：—
- 取代：
  - PRD修订_后端功能规划 §2.4、§8：「按月分区保留 180 天 → 规划/01、04 的 90 天按日分区，另设证据表」
  - 02_系统架构.md §9.2 / 01 E07 F-AGENT-08：「预转链未区分事件类型 → 记为 precompute，不算点击证据」
  - 本条旧写法：「保留 90 天（≥ W_claim 30 天 + W_backfill 15 天）……link_log_evidence 保留到对应工单关闭后 180 天」（天数并入 BR-ID-30 ②）
- 来源：01_需求规划.md E05 F-LINK-08、E07 F-AGENT-08；02_系统架构.md §9.2 转链时机；04_数据模型与契约.md §3.2 link_logs；PRD v2.1 §8.2、§10.20；PRD修订_后端功能规划 §2.4；docs/changes/20261001-拍板第二批.md（TRADE-03）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**为什么排除 precompute 和 register**：Agent 出卡时会登记、也会预转链，但用户可能根本没点。拿这些当证据，会让找回审核把“看过”误判成“点过”。

**为什么 open 命中缓存也要记**：用户在第二个 Agent 会话里点了同一个商品，如果因为命中缓存而不记，回填会落到旧会话上。

**例**：Agent 给出 5 张卡 → 5 条 register；出卡不预转链（拍板第二批 TRADE-03），没有 precompute；用户点了第 2 张 → 1 条 open（result_code=0，实时转链）。只有这条 open 能用于回填和找回证据。

**分享**：A 生成分享链接 → convert（user_id=A）；C 在微信打开 → open（user_id=A，opener_user_id=null，client=h5）。

**淘宝 open 的 result_code**（2026-10-06，规划/12 §9 L-05 的同步；docs/changes/20261003-淘宝转链改客户端百川.md §1）：淘宝的 open 下发百川打开指令即 result_code=0，转链失败退回 openByCode 时也一样（BR-ATTR-05「2026-10-03 淘宝」），不表示淘宝已被拉起；拉起结果只看客户端的 link_jump 上报。点击证据口径不变：这条 open 记录照常算点击证据，百川没有拉起也不扩大找回资格（BR-ATTR-27 淘宝行说明「百川拉起失败」）。

**同键回放**（2026-10-06，规划/12 §9 L-02 的同步）：同一 Idempotency-Key 的回放（BR-ID-01 ④，8 秒超时后的【重试】，拍板第二批 TRADE-22）在业务处理之前原样返回首次结果，不再写 link_logs：它是同一次点击的传输重试，首次请求已经记过一条，与 BR-ATTR-21 细则「打开尝试」里重放不算新尝试同一口径。正文「每次 open 都记一条」指每次进入业务处理的 open，命中转链缓存的照记（新的点击用新的幂等键）。

**pid 记哪一个**（2026-12-23 编排裁定 D10-4441，代理补全的默认，00 §8 第 ① 类；负责人可改；分批实现）：link_logs.pid 在成功时记这次发出的链接实际所用的推广位；失败的一律记该 link 的 identity_snapshot 里的那一个（含已选到推广位但取价或转链失败的，以及 link 随请求一起回滚的）；没有登记过 link 就失败的，记空。无返利购买成功的，pid 记实际所用的 self_buy 推广位，同一行的 pid_scene 也记 self_buy；转链失败、改跳不带推广的商品页的没有用推广位，pid 记空、pid_scene 记 self_buy（2026-12-23 编排裁定 D10-4523 补：失败一律记快照与无返利两句）。来源回填按 pid_scene 匹配（BR-ATTR-15），不看 pid。

#### BR-ATTR-15 细则 · 来源回填

- 状态：默认假设
- 默认值：MVP 先启用 product/shop 匹配；exact 在 CAP-JD-05、CAP-PDD-05（06 Q-G6/Q-G7）核实后按平台开启（配置 attr.click_code.&lt;platform>，布尔，默认 false）；lk 为 links 单独发号的 6 位 base36 短码，唯一索引 (app_id, lk)
- 决策人：代理可自定
- 依赖平台能力：京东 06 Q-G6：subUnionId 长度与字符集；拼多多：custom_parameters 长度上限；淘宝：订单 item_id 与转链 item_id 是否同一口径（商品身份见 BR-PROD）
- 取代：
  - 02_系统架构.md §7.3 / 01 E09 F-ORD-08：「多次点击取最近一条（不区分推广位场景）→ 先按订单推广位的 pid_scene 过滤，再取最近一条」
  - PRD修订_后端功能规划 §2.5：「同店铺匹配仅淘宝 → 三平台都可用（规划/04 §4.3 口径）」
  - 本条正文 2026-10-18 前写法：「来源回填在订单 user_id 被写入或改写时执行：同步首次归属成功、找回通过、管理员变更（包括改派已归属的订单）。回填按当时的 user_id 重新匹配，覆盖 source_scene、link_id、agent_session_id、source_match 这四个字段；改写的情况下，覆盖前的旧值写入审计。」；影响面「审计日志（改派时的来源旧值）」；细则「**改派例**：管理员把订单从 A 改给 B → 按 B 的 link_logs 重新回填；A 时的 source_scene、link_id 写入审计。」（负责人 2026-10-18：后台不提供把已归属订单改给他人，user_id 不再被改写，docs/changes/20261018-改归属指编辑会员信息.md）
- 来源：01_需求规划.md E09 F-ORD-08；02_系统架构.md §7.3；PRD修订_后端功能规划 §2.4 点击级透传、§2.5 第 5 步；PRD v2.1 §9.2
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**例**：订单 user_id=U，淘宝，product_key=tb:123，推广位 pid_scene=agent，attr_at=10-20T12:00。U 的 link_logs：10-10 search/self_buy/tb:123；10-18 open/agent/tb:123（session S7）；10-19 search/self_buy/tb:123；10-19 precompute/agent/tb:123（session S8）。结果：precompute 不算点击；pid_scene 与订单一致的只有 10-18 那条 → source_scene=agent，agent_session_id=S7，source_match=product。

**为什么过滤 pid_scene**：如果只取“最近一条”，10-19 的 search 会把这笔 Agent 成交记到搜索名下。

**拼多多单推广位下的已知影响**（2026-11-25，BR-ATTR-08「拼多多单推广位」；只说明影响，不改匹配规则）：拼多多订单的推广位恒为保留的那一个（pid_scene=self_buy），所以 lk 缺失或 ① 不命中的拼多多订单，② ③ 只能匹配到 pid_scene=self_buy 的 link：分享、Agent 来源回填不上——窗口内同一用户另有同商品（或同店铺）的自购 link 时回填到那条自购 link（source_match=product 或 shop），没有时 source_match=none。来源回填不影响 user_id、buy_type 与金额（正文），buy_type 仍按 BR-ATTR-08 判。

**指派例**（2026-10-18 改写，原「改派例」见「取代」）：管理员把未归因订单指派给 B → 按 B 的 link_logs 回填，没有旧值需要覆盖。

**lk 格式（待验证）**：京东 `n_{attr_code}_{lk}`，如 `n_k3m9x2qa_a1b2c3`（17 字符；京东转链入参上限 80 字符，来源 09 CAP-JD-05，订单侧回传待实测）；拼多多加 `"lk":"<6位>"`，最长样例 `{"app":"n","uid":"k3m9x2qa","sc":"taolijin","lk":"a1b2c3"}` 为 58 字节（sc 取值最长 8 字符），≤ BR-ID-22 的 64 字节控制值（64 字节为后端规划写法，平台实际上限待 CAP-PDD-05 核实）。解析时京东 lk 捕获组接受 1–16 位（BR-ATTR-06），以便将来调长；按 lk 反查不到 link 或 link 不属于订单 user_id → 不算 exact，继续 ②。

**为什么单独发号而不用 link_id 派生**：link_id 是内部主键，派生短码会暴露发号规律与规模（与 attr_code 不放 user_id 同理）；单独发号还能按平台限制调整长度而不动主键。

**需同步修改的规划文档（lk）**：04_数据模型与契约.md §3.2 links 增加 lk 列（可空）与唯一索引 (app_id, lk)（已同步 2026-10-06）。

#### BR-ATTR-16 细则 · 未归因池

- 状态：已确认（负责人 2026-09-30，依据 docs/changes/20260930-拍板第一批.md §2）
- 状态变更：默认假设 → 待决策（2026-09-30）。依据：默认值含待财务确认的金额口径（超窗未认领订单的佣金处理），按 README §0.3 应为待决策
- 默认值：告警阈值 5%、分母至少 20 笔；超窗未认领订单保持 UNATTRIBUTED、不入任何用户账户，联盟回款核销时整笔计平台留存。理由：超窗后已无用户可认领，不计平台收入会让应收长期挂账；收入确认时点由财务定
- 决策人：负责人（超窗佣金的会计处理：财务）
- 依赖平台能力：—
- 取代：无
- 来源：04_数据模型与契约.md §1 未归因池、§4.1 O11；02_系统架构.md §7.3、§13；PRD修订_后端功能规划 §2.5、§3.4；BR-FUND-01 R1、R3、R6
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**常见来源**：淘宝订单没有 relation_id，或 relation_id 找不到对应绑定；京东 H5/scheme 下单时 subUnionId 丢失；拼多多参数解析失败。

**例**：10-20 截至 15:00，京东入库 200 笔，其中 14 笔入库时没有 subUnionId → 未归因率 7%，超过 5%，告警，并按端和跳转方式拆分排查。同一天之后再次超标，不再重复告警。

**找回子项被取消的例**：U 用父单号提交找回，claim 含 S1、S2（submitted）；10 分钟后同步到的 S1 更新带上了参数、自动归属 U → S1 子项 cancelled，通知“订单已自动跟单”；S2 子项继续审核。如果 S1 被自动归属给 V → S1 子项 rejected(NOT_IN_POOL)，通知“该订单已由平台记录归属，找回已关闭”。

**同步归属时的返利状态**：S5 未归因期间平台已确认收货（platform_status=RECEIVED，rebate_status=UNATTRIBUTED，received_at=10-22T10:00）；10-23 同步带回参数、归属 U → rebate_status 直接到 WAITING，settle_period 按 10-22T10:00 的 received_at 取 2026-10（BR-FUND-04 ②），不从归属时刻重算。该迁移即 BR-FUND-01 R3a：写 user_id、user_basis=param，不置 locked，无分录；platform_status≠DEPOSIT_PAID 时同事务生成快照。按 C-27 (a) 默认处理，负责人 2026-09-30 确认。

#### BR-ATTR-17 细则 · 找回受理与即时校验

- 状态：默认假设（只剩置顶条件、一屏只留一个入口与拼多多单号的比对写法）
- 默认值：第二因子为付款日期（预售为定金日期）；支持父单号匹配；按子订单去重
- 决策人：负责人
- 依赖平台能力：三平台订单接口能否返回父单号（淘宝 trade_parent_id 等），在 09 中核实
- 取代：
  - 01_需求规划.md J5 步骤 2：「只提交平台 + 完整订单号、精确匹配子订单 → 增加付款日期第二因子，并支持父单号」
  - PRD v2.1 §9.4：「淘宝另需付款金额或下单时间 → 三平台统一用付款日期」
  - PRD修订_后端功能规划 §2.5：「拒绝原因 NOT_FOUND/NOT_IN_POOL/EXPIRED → 映射到 30201/30204/30202(CLAIM_EXPIRED)」
  - 本条正文 2026-10-06 前写法：「申请人在 claim_items 中已有该 sub_order_id 的记录」「唯一约束：claim_items(app_id, applicant_user_id, sub_order_id)」（缺 platform，与 BR-ATTR-22 的订单键 (platform, sub_order_id) 不一致，不同平台的同号子订单会被误判为重复）（2026-10-06 同步，规划/12 §9 S-09）
- 来源：01_需求规划.md J5、E19 F-OBS-05；04_数据模型与契约.md §3.2 claims、§4.3、§7；PRD修订_后端功能规划 §2.5 订单找回、紧急开关 claims.enabled、错误码 30104；13 §13.3 30206；PRD v2.1 §8.5、§9.4；开发任务拆解 BT-14；docs/changes/20261001-拍板第二批.md（TRADE-09）
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

2026-12-18 起不做订单找回（`docs/changes/20261218-不做订单找回改为订单帮助.md`）：本细则只有两段继续有效——「订单页的找回入口一屏只留一个」，入口文字改为「订单帮助」；「拼多多订单号去掉连字符再比对」，只用于 AI 助手按单号查订单。其余留作记录。

**为什么先校验付款日期**：先校验日期，再检查归属，不知道付款日期的人就无法通过返回码区分“已被他人认领”和“在未归因池中”，从而无法枚举订单归属。

**30201 文案**：只在 BR-TEXT-14 表 A（`error.30201`）维护。30201 同时用于不存在的单号与按不存在处理的分享单（下文「分享单按不存在处理」），文案不区分原因（2026-10-04 第 4 批第 3 轮评审后改为指针；原写「暂未查到该订单。订单一般在付款后 5 分钟内同步，请 30 分钟后再试；如果仍查不到，可能是下单前点了其他链接，或用了他人的淘礼金。」，与 BR-TEXT-14 不一致）。

**例**：U 输入父单号 P1（下有 S1、S2；S1 在未归因池，S2 已归属 U），paid_date=2026-10-20，attr_at=2026-10-20T23:30+08:00 → claim 只包含 S1，S2 不受影响。U 随后又用子单号 S1 提交 → 30205。

**例**：attr_at=2026-10-20T00:10+08:00（UTC 为 10-19），用户填 10-19 → FACTOR_MISMATCH（按 +08:00 取日期）。

**例**：预售单 10-15 付定金、10-20 付尾款，用户应填 10-15；找回页在预售说明里提示“预售单请填写付定金的日期”。

**拼多多订单号去掉连字符再比对**（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §3；规划/06「2026-10-05 设计审查待确认」第 17 项）：拼多多的订单编号中间带一个连字符，用户可能不带连字符输入。凡用户输入拼多多订单号、由服务端与订单比对的地方（本条 ③ 的找回匹配；AI 助手 explain_order 的 order_no，BR-AI-07 与 08_AI 工具表），比对前把输入与库内的订单号都去掉连字符，再按原规则精确匹配；匹配顺序、其余格式校验不变，库内存的与对外显示的订单号格式不因此改变。本项只管拼多多。这条要写进找回接口与订单号相关接口的规格（规划/04 §6.4 订单号入参的说明，由契约线随契约同步，字段与校验写法以 contracts 为准）。例（示意值）：库内拼多多子订单号 `231006-1234567890`，用户填 `2310061234567890` 或 `231006-1234567890` → 都匹配到这笔订单。

**订单页的找回入口一屏只留一个**（负责人 2026-12-04 定去重，`docs/changes/20261206-App界面二次改进稿回写.md`，改进稿「发现的不一致」X-8；写法 2026-12-06 按 Gemini 第 1 轮评审改准）：常驻的「未跟单？去找回」平时在订单页标题右上角；列表上方已有置顶行（本条正文的置顶条件）或带找回入口的「订单同步中」卡（BR-ATTR-21，show_claim_entry=true）时，标题右上角的入口不重复出现；置顶条件与同步卡里的找回入口同时成立时，只留同步卡里的入口，置顶行不出。卡被关闭或卡里没有找回入口时，按前面两种情形照常出现。只改入口怎么摆，置顶条件、show_claim_entry 的判定与找回受理都不变。

**开关关闭**：客服积压时运营关闭 claims.enabled → 提交返回 30206，不校验订单、不计失败次数；已提交的 claim 照常审核。

**第二因子为什么选日期**：订单截图上能直接看到付款日期，用户填写成本低；同时能防止只拿到订单号的人冒领未归因订单。

**分享单按不存在处理**（2026-10-03 第 4 批第 2 轮评审后补，当时只管申请人本人的分享单，标题为「本人的分享单按不存在处理」；2026-10-04 第 3 轮评审后按编排会话裁定扩到所有分享单）：分享单的付款日期与脱敏单号在分享者的订单列表里看得到（BR-TEXT-02）。原来 ④e 对本人的分享单返回 30202 ALREADY_YOURS，日期不对时 ④a 返回 FACTOR_MISMATCH，都与不存在的单号（30201）不同，手里有一个候选完整单号的分享者提交一次找回，就能确认它是不是自己的某笔分享单，等于绕过了 BR-TEXT-02 细则「订单的检索范围与分享单的投影」在订单列表与 AI 助手里消除的响应差异。第 2 轮只去掉申请人本人的分享单，仍留一个缺口：分享者再用同一 App 的另一个正常账号提交同一个单号，别人的分享单会走到 ④e 得到 30204，而不存在的单号得到 30201，两个账号的响应一比就能确认。所以分享单不论谁来提交，都按不存在处理：
- 范围：分享单指 buy_type=share、归属分享者的子订单（BR-ATTR-10：user_id=分享者），不看申请人是不是分享者。③ 的两次匹配（先子单号、再父单号）都先去掉全部分享单，再按剩下的结果判断有没有匹配到：子单号只匹配到分享单时，按「子单号匹配不到」接着匹配父单号；父单下的子订单全是分享单时，按「都匹配不到」返回 30201。
- 这一步排在 ④ 的付款日期、找回窗口、作废状态、去重、归属与锁定判断之前，这些判断因此不会对分享单给出与不存在不同的结果。被去掉的子订单不写 claim_items，找回记录（`GET /v1/orders/claims`）里也没有它。
- 对外结果与不存在完全相同：同一个错误码 30201（HTTP 状态也相同）、同一段文案（BR-TEXT-14 表 A，不区分原因）、同样不带 data；同样计入当日失败次数，同样受每日失败上限约束（BR-ATTR-19）。父单下还有别的子订单时，只有它们进入 ④，claim、响应与找回记录和这些分享单不存在时逐字段相同。分享者本人、分享者的另一个账号、经分享链接下单的买家或任何其他账号提交同一个单号，得到的结果都相同。
- 买家：经别人的分享链接下单的买家对这笔订单发起找回，原来得到 30204（已被认领），现在得到 30201（未找到可以找回的订单）；两种结果都是不可找回，订单仍归分享者（BR-ATTR-10、BR-ATTR-12 ②）。
- 客服按 30201 的口径答复（BR-TEXT-18），不替用户确认某个单号是不是分享单、是谁的分享单；服务端内部日志可以记真实原因（供风控与排查），不进任何对用户的响应。
- 不在本项范围：自购单仍按 ④ 原规则（本人的返回 ALREADY_YOURS，自购单的完整单号本来就显示在本人的自购列表里；他人的返回 30204）；未归因池里的订单（user_id 为空，不是分享单，推广位场景为 share 的也一样）与本人作为邀请人拿分佣的订单（归属是被邀请人的自购单），都按 ③④ 原规则处理。本项不改任何订单的归属与找回的证据规则。
- 例：U1 的分享单 O1，单号 `3712345678901234567`，付款日期 10-20，分享列表显示 `3712****67` 与付款日期。U1 提交 O1 的完整单号 + 10-20 → 30201（第 2 轮之前是 30202 ALREADY_YOURS）；O1 + 10-19 → 30201（原来是 FACTOR_MISMATCH）；一个格式正确但不存在的单号 + 10-20 → 30201；三次响应逐字段相同，当日失败次数各加 1。U1 的另一个账号 U2 提交 O1 + 10-20 → 30201（第 3 轮之前是 30204），与 U1 的结果、与不存在的单号逐字段相同；经 U1 的分享链接买下 O1 的买家 B 提交同样的内容，结果也一样。O1 的父单 P1 下另有未归因池里的子订单 O3（付款日期同为 10-20）：U1 或 U2 提交 P1 + 10-20 → claim 只含 O3，响应与找回记录里没有 O1，与 O1 不存在时相同。

**找回页的填写指引**（2026-10-03，功能对照 G-15）：找回要填订单号和付款日期，填错会计入当日失败次数（BR-ATTR-19），所以表单要告诉用户这两样去哪里找。

- 位置：`FindOrder` 表单在用户选定平台后，于订单号输入框下方显示该平台的简短提示，并给入口「订单号在哪里找？」，打开帮助中心里该平台的图文指引（/v1/config.help_links 的 claim_guide.&lt;platform>；未配置时不显示入口）。淘宝、京东、拼多多各一份，平台未开放（platform_status≠on）时不显示该平台。
- 必须讲清的四点（文案键见 BR-TEXT-14 表 C `claim.guide.*`）：① 订单号填平台订单详情页显示的订单编号，整串照填；主订单号、子订单号都可以填，系统按本条 ③ 先匹配子订单、再匹配主订单。② 付款日期填付款成功那一天；预售订单填付定金的日期（本条正文）。③ 可申请找回的期限：不写死数字（BR-TEXT-13），按下面「期限从哪里来」渲染。④ 填错会占用当天的找回次数，请核对后再提交；不写具体次数（次数是风控阈值，BR-ATTR-19）。
- 期限从哪里来（2026-10-03 评审后补；原写法要求按配置渲染，却没有给客户端取值的出口）：claim.window_hours 本身不下发。服务端把它向下取整换算成天数，放在 `/v1/config` 的 `claim.window_days` 里公开下发（整数；不足 1 天或未配置时为 null）。找回表单取这个值渲染 claim.guide.window，值为 null 时整句不显示（BR-TEXT-12）。帮助中心的分平台指引文章不写期限数字，需要提到期限时写「以找回页显示的期限为准」；期限只在表单这一处展示，表单与文章因此不会各说各的。提交时的校验仍以 BR-ATTR-13 ④ 的绝对时长为准，页面显示的天数只是说明。claim.window_hours 未配置时两处口径并存（2026-10-16 编排裁定 F1-02c，按本条派生为 null，`docs/changes/20261017-内容模块实现回写.md`）：页面不显示期限句，提交校验仍按 BR-ATTR-13 ④ 的默认时长执行；claim.window_hours 不是正整数（含小数、字符串、≤ 0）同样按未配置派生为 null，不四舍五入。
- 图示：只用自绘的示意图（线框加文字标注），不用平台 App 的界面截图，图里不出现任何平台的商标、图标或品牌色块，平台名用文字（规划/01 F-PRIV-08 与 BR-TEXT-20 对平台商标的约束；design/README 的素材约束）。示意图与正文放帮助中心 CMS，由运营维护，不打进安装包。
- 各平台订单详情页上订单编号与付款时间的具体位置属于平台界面，会随平台改版变化：正文由运营按当前版本填写，上线前与每次平台大改版后由人对照真机核对一次（规划/05 F1-04 的验证列）。
- 买家看到的订单编号对应联盟订单接口的哪个字段、主订单号能否取到，各平台都还在核实（依赖平台能力一行；CAP-TB-07、CAP-JD-07、CAP-PDD-07）。某平台实测发现买家可见的订单编号匹配不上时，先改本条 ③ 的匹配方式，再改该平台的指引，不得让指引写着「都可以填」而实际匹配不到。
- 指引只解释怎么填，不解释审核标准与证据规则（BR-ATTR-18、BR-ATTR-30），不承诺找回一定成功。

#### BR-ATTR-18 细则 · 找回证据与审核

**已废弃**（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`；编号保留、不复用，没有替代条目）。以下仅作历史保留。

- 状态：废弃（原：默认假设）
- 默认值：同店铺证据只算 weak；无返利购买记录仅在事后已授权且无冲突时计入（拍板第二批 TRADE-09 已确认）；后台审核的默认值（MVP 全部由客服确认、strong 自动通过属于 P1）见 BR-ATTR-30（2026-10-19 拆出）
- 决策人：负责人
- 依赖平台能力：—
- 取代：
  - 01_需求规划.md J5 步骤 3：「满足证据条件（未定义）进待客服确认 → 按 strong/weak/none 定义」
  - PRD修订_后端功能规划 §2.5：「同店铺证据仅淘宝，且可作为自动匹配依据 → 三平台都可用，但只算 weak」
  - PRD修订_后端功能规划 §3.4：「claim 状态 PENDING/APPROVED/REJECTED/CANCELLED → 规划/04 状态名」
- 来源：00_总览与决策.md §3.2 D14；04_数据模型与契约.md §4.3；PRD修订_后端功能规划 §2.5、§3.4、§0.4 B9；PRD v2.1 §9.4；docs/changes/20261001-拍板第二批.md（TRADE-09）
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**为什么同店铺只算 weak**：大店铺（天猫超市、京东自营）里点过任意一个商品，就能对同店铺别人的未归因订单拿到 strong；P1 开启自动通过后会被直接冒领。

**例**：申请人 U 的订单 attr_at=10-20T12:00，商品 tb:123。U 在 10-12 有 tb:123 的 open（result_code=0）→ strong → auto_matched → 客服一键通过。

**例**：U 只有 10-01 的 tb:123 记录（距付款超过 360 小时）→ none → manual_review；客服可以用 EXPIRED_CLICK 驳回。

**例（无返利购买，拍板第二批 TRADE-09）**：C 拒绝淘宝授权后点「仍去购买（无返利）」（no_rebate_reason=auth_declined），10-20 付款 tb:123，订单进未归因池；10-23 C 完成授权（active）后提交找回 → 10-20 前那条 no_rebate open 计入证据，同商品 → strong → auto_matched，客服确认。若 C 的淘宝账号当时已被本 App 其他用户绑定（relation_conflict）→ 该记录永不计入，证据为 none，客服以 NO_EVIDENCE 驳回。C 尚未授权就提交 → 该记录不计入，同样 none。

**站长授权过期或失效期间（拍板第二批 §8 ADD-08）**：淘宝未绑定用户点购买只得到 30101 / 30102（data.reason=auth_unavailable），不外跳、没有无返利购买（BR-ID-24），不会产生 no_rebate_reason=auth_failed 的记录，这期间的订单没有找回路径；auth_failed 只指用户自己的授权失败。

**状态映射**：规划/04 的 submitted/auto_matched/manual_review/approved/rejected/cancelled 对应后端规划的 PENDING/APPROVED/REJECTED/CANCELLED。

#### BR-ATTR-19 细则 · 找回限流与风控

**已废弃**（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`；编号保留、不复用，没有替代条目）。以下仅作历史保留。

- 状态：废弃（原：默认假设）
- 默认值：每日 5 条；失败 10 次封当日
- 决策人：运营
- 依赖平台能力：—
- 取代：无
- 来源：01_需求规划.md J5 步骤 4；04_数据模型与契约.md §3.2 claims、§7；06_待补信息清单.md Q-B4；PRD修订_后端功能规划 §2.5、§2.12
- 需同步修改的规划文档：1 处（计数仅作记录，落点见 README §0.6）

**例**：U 在 10-20 创建 5 条 claim 后，第 6 次提交 → 30203。另一用户 V 在 10-20 连续输错订单号或付款日期 10 次 → 当天被禁，10-21T00:00+08:00 解除。

**为什么两个计数分开**：“5 条”用来限制审核工作量；“10 次失败”用来识别撞库式冒领。付款日期约有 30 种可能取值，每天 10 次失败的上限让逐日试探在一天内无法完成。

**与填写指引的关系**（2026-10-03，功能对照 G-15）：失败次数会让认真填写但填错的用户当天无法再提交，所以找回页必须先给出分平台的填写指引并提示核对（BR-ATTR-17 细则「找回页的填写指引」）；指引不透露两个上限的具体数值。

#### BR-ATTR-20 细则 · 找回通过、未归因订单指派与锁定

- 状态：已确认（负责人 2026-10-01，依据 docs/changes/20261001-拍板第二批.md §8 ADD-05：资金操作一人可完成，须 step-up、写审计；原为默认假设。负责人 2026-10-18 更正：ADD-05 的「改归属」指编辑会员信息，已归属订单改给他人一支取消，docs/changes/20261018-改归属指编辑会员信息.md）
- 默认值：找回通过与未归因订单的管理员指派只对 user_id 为空的订单，指派写审计（2026-11-23 起不做二次验证，BR-ID-34）；已有 user_id 的订单后台不提供改给其他用户，接口返回 20902（data.resource=order_attribution）
- 决策人：负责人
- 依赖平台能力：—
- 取代：
  - 04_数据模型与契约.md §4.1 O11：「只覆盖未归因订单的 CLAIM_APPROVED/ADMIN_REASSIGN → 补充已归属订单的变更、并发复查与锁定后的纠错」
  - 参考_花卷云功能查漏底稿 §6：「锁定后不能再找回、改归属、重算分佣 → 保留 super + 双人复核的纠错通道」
  - 本主题前稿 BR-ATTR-20：「并发冲突返回 30206 → 20902（data.resource=order_attribution），C-03」
  - 本条 ③ 2026-10-03 前写法：「已为 VOID 时不变（BR-FUND-01 R3b）」（读作找回通过与管理员变更都适用；找回在提交与审核时都拒绝 VOID 订单，负责人选决-07 A：只对管理员变更成立）（2026-10-03 资金规则对齐（负责人批准），方案 §6.11，决-07）
  - 本条 2026-10-01 写法（权限）、本条正文 2026-10-18 前写法（去掉已归属订单改归属一支）与本条细则 2026-10-18 前的例子三项，2026-10-21 随管理员指派移到 BR-ATTR-31 细则「取代」，原文未改
  - 本条细则默认值 2026-11-23 前写法：「指派经二次验证、写审计」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，未归因订单指派不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：01_需求规划.md J5 步骤 4、E09 F-ORD-14；02_系统架构.md §12.5；04_数据模型与契约.md §4.1 O11、§7；PRD修订_后端功能规划 §2.5、§3.4；参考_花卷云功能查漏底稿 §6、§16 #14；docs/changes/20261001-拍板第二批.md §8 ADD-05；docs/changes/20261003-资金规则对齐.md；docs/changes/20261018-改归属指编辑会员信息.md
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

**拆出的细则**（2026-10-21，`docs/changes/20261021-找回指派与审核通过拆编号.md`，内容未改）：找回通过的两例（通过即写归属、与同步并发）见 BR-ATTR-32 细则；管理员指派的例子与细则（已归属订单、后台「改归属」的含义、并发冲突例、已入账订单改派、VOID 且未归因的订单、改归属的目标用户、已作废或已扣回的已归属订单不得改派）见 BR-ATTR-31 细则。

**错误码**：前稿写 30206（订单归属已变化）；按 C-03 统一为 20902 + data.resource=order_attribution（与订单、提现的并发冲突同码）；30206 改为“找回功能暂时关闭”（BR-ATTR-17 ⓪）。按 C-01、C-03、C-06 默认处理，C-01、C-06 已由负责人确认 2026-09-30（C-03 已处理）。

#### BR-ATTR-21 细则 · 丢单原因码与防呆提示

- 状态：默认假设
- 默认值：三个原因码与 RELATION_INVALID 只用于诊断、驳回和授权提示；JumpTip 按用户 × 平台展示一次；诊断包只检测目标 App 是否可唤起
- 决策人：运营
- 依赖平台能力：—
- 取代：
  - 04_数据模型与契约.md §2.3：「NOT_TRACKED、EXPIRED_CLICK、OTHER_TLJ、RELATION_INVALID 作为订单原因码且“可找回”的标注」
  - 10_首个完整流程验收用例.md AC-S1-25 ④：「订单归属到 U1 后消失（任意订单）」→ 卡片消失只看该 link 回填到的订单归属到本人（本条 ③）；② 的订单页找回入口置顶仍按 BR-ATTR-17（任意新订单归属即不置顶），与卡片消失条件是两件事
  - 10_首个完整流程验收用例.md §0.3：「外跳后时长 08 未规定在哪端计算」→ 服务端计算（本条 ①），验收用 CLOCK_NOW 推进服务端时钟
- 来源：01_需求规划.md J1、J5、E19 F-OBS-05；03_前端架构.md §4.5、§5.6；04_数据模型与契约.md §2.3；PRD v2.1 §8.5；PRD修订_双品牌与Agent找货 §3.6.1 第五步；07_功能对照清单.md §3；docs/changes/20261001-拍板第二批.md（TRADE-09）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）；另 04 §6.4 新增 GET /v1/orders/pending-tracks 与 POST /v1/orders/pending-tracks/{link_id}/dismiss，§3.2 links 增加 track_dismissed_at（第 4 批第 3 轮评审后改为 link_open_attempts.dismissed_at，links.track_dismissed_at 删除）；10 AC-S1-25 ④ 改为“该 link 回填到的订单归属到 U1 后消失”，§0.3 改为“服务端计算，用 CLOCK_NOW 推进”（04、10 都已同步，2026-12-22）

**例**：U 的找回因为“领了他人淘礼金”被驳回 → claim_items.reject_reason=OTHER_TLJ，用户看到“下单时可能使用了其他推广者的淘礼金，订单通常归对方”；orders 表中并没有这笔订单。

**例**：U 第一次跳淘宝前看到 JumpTip，之后跳淘宝不再显示；第一次跳京东前仍会显示京东的 JumpTip。

**没装淘宝时复制淘口令不出 JumpTip**（负责人 2026-12-04 定，D-20，`docs/changes/20261206-App界面二次改进稿回写.md`）：没装淘宝、按 BR-ATTR-27 淘宝行未安装列点【复制淘口令】时，不弹 JumpTip（下单须知）、不计入已读，直接复制；须知讲的是在打开的商品页直接下单，这里没有打开商品页。

**订单页找回入口的去重**（负责人 2026-12-04 定，X-8）：待跟单卡里出「未跟单？去找回」时，订单页标题右上角与置顶行的同一入口不重复出现，只留卡里的；写法只在 BR-ATTR-17 细则「订单页的找回入口一屏只留一个」维护。

**UI 测试**：不点击就不外跳（03 §4.5）；用户取消购买加载、离开页面或 App 进入后台之后才到达的 open 响应不外跳，回来后要再点一次（03 §4.5，2026-10-03 功能对照 G-46）；诊断上传前的弹窗必须逐项列出内容，拒绝时不上传。

**例（待跟单卡）**：外跳 10:00，10:20 该 link 回填到的订单（10:08 付款）归属到本人 → 卡片消失。外跳 10:00 一直没有订单 → 10:30 起卡片出“未跟单？去找回”入口；超过 72 小时（3 天后 10:00）卡片消失。

**例（多次外跳）**：U 10:00 跳淘宝（L1）、10:05 跳京东（L2）、10:10 再跳淘宝（L3）→ pending-tracks 返回 L3（淘宝）与 L2（京东）两项，L1 不再返回。10:20 U 另一笔淘宝订单（回填到 L1）归属到 U → L3 卡片不消失；L3 回填到的订单归属后才消失。U 关闭 L2 卡片 → POST …/L2/dismiss（带 L2 卡片的 attempt_id），之后 L2 项 dismissed=true、客户端不展示。

**待跟单卡按实际外跳选**（2026-10-03 第 4 批第 1 轮评审后补，按编排会话裁定；第 2 轮评审后改为按每次打开尝试判断，原来记在 link 上的 `links.jump_reported_at` 作废）：用户取消购买、离开页面或让 App 进入后台之后，迟到的 open 响应不外跳（03 §4.5），但服务端那次 open 照常成功，点击证据（link_logs）与幂等结果照常保留，不删、不改（BR-ATTR-05、BR-ATTR-14）。只按成功的 open 选卡，这样的 open 会顶替用户真正外跳过的那张卡，之后还会对一次没发生的购买出「未跟单？去找回」。第 1 轮评审后改成「link 收到过外跳上报的优先」，但上报记在 link 上：BR-ATTR-05 允许复用同一个 link_id，同一个 link 先真实外跳、后来再点一次又取消时，它仍算「有过上报」，jumped_at 却取了后来那次 open，于是取消的那次顶替了之后另一个 link 的真实外跳；迟到的旧上报也会被算到新的 open 上。所以改为按每一次打开尝试判断：
- 打开尝试：本人发起的每一次成功的 open（含 H5 经 `POST /v1/links/convert` 拿到的同一种响应）是一次尝试。服务端为它签发尝试编号 `attempt_id`，随响应下发，并记下 open 成功的时刻（规划/04 §3.2 `link_open_attempts`、§8.4）。同一个 link 每 open 一次就是一个新编号；同一 Idempotency-Key 的重放（8 秒超时后的【重试】，拍板第二批 TRADE-22）返回原编号，不算新的尝试；响应带 new_link_id 时，这次尝试记在新 link 上。open 返回错误码时不产生尝试。
- 外跳上报：客户端每一步的 `link_jump` 都带本次响应里的 `attempt_id`（03 §4.5）。服务端只认带本人令牌、且这个编号属于该用户的上报（尝试由他本人发起；上报里的 link_id 与尝试所属的 link 不一致的不认）。第一次收到某次尝试至少一步执行成功（拉起了目标 App 或页面，或已复制口令）的外跳类上报时，在这次尝试上记外跳上报时刻，之后不改。同一次尝试的多步上报、客户端重发都只记第一次；不同尝试的上报谁先到、谁迟到，都只落在各自那次尝试上。不带编号、编号不存在、编号属于别人或不带本人令牌的上报只当埋点，不参与选卡。「至少一步执行成功」自 2026-10-10 起按上报的 `result` 判定：`requested`（系统 / SDK 接受启动，或已复制口令）与 `unknown`（结果不确定）都算，`failed` 不算——unknown 时用户可能已经跳出去，宁可出卡让他能找回（规划/03 §4.5，`docs/changes/20261010-AI商品卡片任务书对照补缺.md` §2 第 5 条）。
- 选卡：每个平台在 72 小时内（③ 的时限，按各次尝试的 open 成功时刻算）的尝试分两档——第一档有外跳上报，第二档没有。有第一档时只在第一档里取 open 成功时刻最晚的一次（相同取尝试编号最大），卡片显示它所属的 link，jumped_at 取它的 open 成功时刻；这张卡已按 ③ 消失或被用户关闭的，该平台不显示卡，不退回第二档，也不退回更早的第一档尝试。没有第一档时才在第二档里按同样方法取，因为上报可能因为进程被杀、断网而迟到或丢失，不能因此连待跟单卡与找回入口都没有。第二档的尝试后来收到了外跳上报，就进入第一档，仍按 open 成功时刻比较：迟到的上报不会让旧尝试排到更晚的、已有上报的尝试前面；当前卡片只是第二档的时候，补进来的真实外跳会取代它。③ 的消失条件与找回入口的计时都跟着选中的那次尝试与它所属的 link 走。订单页「未跟单？去找回」入口的置顶条件仍按 BR-ATTR-17。
- 如实登记：服务端分不清「用户取消了」与「上报丢了」，所以某个平台此前没有第一档的尝试时，取消的那次 open 仍会按第二档出卡；已有第一档的卡时，后一次真实外跳的上报如果丢了，它不会顶替那张卡，这一单的找回走订单页常驻的「未跟单？去找回」（BR-ATTR-17）。伪造上报只能用本人令牌与本人的尝试编号，最多影响本人卡片的显示。
- 例（不同 link，加载中取消）：U 10:00 点淘宝商品 L1 并真的跳到淘宝（尝试 a1，`link_jump` 上报拉起成功）；10:10 点另一个淘宝商品 L2，加载中点了【取消】，L2 的 open 在服务端成功（尝试 a2），客户端没有外跳也没有上报 → 10:15 pending-tracks 只返回 L1（jumped_at=10:00），show_claim_entry=false；L1 一直没有订单时，10:30 起 L1 的 show_claim_entry=true（按 a1 的 10:00 计时）；L1 回填到的订单 10:25 归属到 U 时，L1 按 ③ 消失，之后也不返回 L2，不会出现 L2 的「未跟单？去找回」。如果 U 10:20 再点 L2 并真的外跳（尝试 a3，有上报）→ 卡片换成 L2，jumped_at=10:20。
- 例（同一 link 再点并取消，第 2 轮评审的反例）：10:00 L1 真实外跳（a1，有上报）；10:05 同平台的 L2 真实外跳（a2，有上报）→ 卡片为 L2（jumped_at=10:05）；10:10 再点 L1，加载中取消，open 在服务端成功（a3，没有上报）→ 第一档是 a1、a2，取最晚的 a2，卡片仍是 L2，jumped_at 仍为 10:05，a3 不改变任何卡片。按 link 记上报的旧写法下，L1 因 10:00 的上报算「有过外跳」、jumped_at 取 10:10，会顶替 L2。
- 例（迟到的上报）：接上例，10:20 才收到 a1 的一条重发上报 → a1 早已记过外跳上报，不改；即使 a1 此前从没收到过上报，它的 open 成功时刻 10:00 也早于 a2 的 10:05，卡片仍是 L2。另一种情形：10:00 L1 真实外跳但上报一直没到（a1），10:05 L2 加载中取消（a2）→ 两次都在第二档，按 a2 显示 L2（jumped_at=10:05）；10:30 a1 的上报补到 → a1 进入第一档，卡片改为 L1（jumped_at=10:00），这是把真实外跳补回来。

**待跟单卡的完成与关闭按尝试**（2026-10-04 第 4 批第 3 轮评审后补，按编排会话裁定）：第 2 轮评审后选卡已按每次打开尝试，③ 的完成与手动关闭却仍按 link。BR-ATTR-05 允许复用同一个 link_id：经某个 link 买过一单、订单已回填到这个 link 并归属本人之后，用户再经同一个 link 真的外跳买第二次，新选中的卡会因为第一单立即消失，这次购买没有待跟单卡，也没有卡内的找回入口；该 link 上旧卡的关闭记录、另一台设备对旧卡迟到的关闭请求，也会关掉新卡。所以完成与关闭也按尝试判断：
- 完成：订单 O 完成尝试 a，要同时满足两条：O 回填到 a 所属的 link 并归属到当前用户（③ 的条件）；O 的 attr_at 不早于 a 的 open 成功时刻减完成容差。容差取配置 `attr.track_complete_tolerance_sec`，默认 120 秒（代理补全的默认假设）。用户在 open 成功之后才外跳、付款，这次购买的订单的 attr_at 本应晚于 open 成功时刻；attr_at 来自平台订单的付款时刻，open 成功时刻来自服务端时钟，容差只吸收两边时钟的偏差，不用来放进更早的订单。CAP-*-07 实测平台付款时刻与服务端时钟的偏差后，按实测调整默认值。订单完成了哪次尝试不另存，查询待跟单卡时按本条计算。
- 旧订单不完成新尝试：attr_at 早于新尝试 open 成功时刻减容差的订单（包括同一 link 上的第一单）完成不了新尝试；新尝试的卡留到它自己的订单回填，或按 ③ 自然过期。
- 预售按订单最早的付款时刻判断：预售单的 attr_at 是付定金的时刻（BR-ATTR-25）。定金经一次尝试付、尾款经同一 link 的新尝试支付时，这笔订单完成不了新尝试，新卡按 ③ 的 72 小时自然过期，期间照常出「未跟单？去找回」；这笔订单已归属本人，从找回入口提交得到 ALREADY_YOURS（BR-ATTR-17 ④e）。如实登记为已知限制。
- 关闭：关闭请求带卡片项里的 attempt_id（规划/04 §6.4）。这次尝试属于当前用户、且属于路径里的 link 时，服务端在这次尝试上记关闭时刻（只写一次，重复调用幂等）；否则不写任何记录，错误码按 04。关闭只对这一次尝试生效，同一 link 上更早或更晚的尝试都不受影响。另一台设备迟到的关闭请求带的是它当时显示的那张卡的尝试编号，只关那一次；那一次已不是当前选中的尝试时，当前卡片不变。
- 选卡规则不变：② 选中的尝试已完成或已被关闭时，该平台不显示卡，不退回第二档，也不退回更早的第一档尝试。
- 如实登记：同一 link 上第一单付款后不到容差的时间里就再次打开、真的外跳买第二单时，第一单的 attr_at 仍在容差内，会完成第二次尝试，卡片提前消失；这一单的找回走订单页常驻的「未跟单？去找回」（BR-ATTR-17）。
- 例（同一 link 再次购买，第 3 轮评审的反例）：10:00 经 L1 真实外跳（a1，有上报），10:05 付款 O1；10:20 O1 回填到 L1 并归属本人 → a1 完成，卡片消失。10:30 再点 L1（新的幂等键），open 成功（a2），真实外跳并上报成功 → 卡片为 L1，attempt_id=a2，jumped_at=10:30；O1 的 attr_at 10:05 早于 10:30 减容差，完成不了 a2，卡片保留。10:40 付款的 O2 在 10:50 回填到 L1 并归属本人 → a2 完成，卡片消失；O2 一直没有回填时，11:00 起出「未跟单？去找回」，a2 之后 72 小时卡片自然消失。按 link 判断的旧写法下，10:30 选中 a2 的同时就因 O1 消失。
- 例（迟到的关闭）：接上例，设备 D2 在 10:15 显示的是 a1 的卡（O1 还没回填），用户在 D2 上关闭，请求因为断网 10:35 才到达，带的是 a1 → 只在 a1 上记关闭时刻；当前选中的 a2 不受影响，pending-tracks 仍返回 a2 的卡，dismissed=false。按 link 记关闭的旧写法下，这条迟到的请求会关掉 a2 的卡。
- 例（预售）：10-15 10:00 经 L1 打开（a1）并付定金，O1 的 attr_at=10-15 10:05，回填后 a1 完成；10-20 20:00 再经 L1 打开（a2）真实外跳付尾款 → O1 的 attr_at 早于 a2，完成不了 a2；卡片显示 a2，20:30 起出找回入口，10-23 20:00 自然消失。

待跟单卡里的通知权限说明（2026-10-03，功能对照 G-25）：满足 BR-ID-13 细则「通知权限的申请时机」的条件时，待跟单卡内带一行用途说明与【开启通知】按钮；出现条件、点击后的处理与被拒后的引导只在那一处维护（按功能对照 Q-21 默认 A，负责人 2026-10-06 确认），本条的显示与消失条件不变。

按 G-05 默认处理，待运营确认。

#### BR-ATTR-22 细则 · 订单唯一键

- 状态：已确认（负责人 2026-10-01，拍板第二批 TECH-09：保留分区，分区表用手写 SQL 迁移，外键指向不分区的 order_keys）；各平台 sub_order_id 的构造为待验证子项（09 核实）
- 默认值：order_keys(platform, sub_order_id) 全局唯一；orders 按 attr_at 月分区；分区表手写 SQL 迁移；外键指向 order_keys
- 决策人：负责人
- 依赖平台能力：各平台 sub_order_id 的构造方式与唯一性（淘宝 trade_id、京东 orderId+skuId 或订单行 id、拼多多 order_sn），09 核实
- 取代：
  - 04_数据模型与契约.md §3.2 orders：「唯一 (app_id, platform, sub_order_id)；按 paid_at 月分区 → order_keys 全局唯一，orders 按 attr_at 月分区」
- 来源：04_数据模型与契约.md §3.2；02_系统架构.md §12.3；PRD v2.1 §3.2 硬规则 3；PRD修订_双品牌与Agent找货 §1.2 硬规则 3；PRD修订_后端功能规划 §4；docs/changes/20261001-拍板第二批.md（TECH-09）
- 需同步修改的规划文档：3 处（计数仅作记录，落点见 README §0.6）

**为什么要有单独的 order_keys**：PostgreSQL 分区表上的唯一约束必须包含分区键，所以在 orders 上建不出 (platform, sub_order_id) 唯一键。如果把付款时间加进唯一键，预售单付尾款后 paid_at 会变，同一个子订单可能在两个分区各写一行，upsert 的 ON CONFLICT 拦不住，导致重复计佣。

**为什么不带 app_id**：同一联盟子订单只能属于一个 App。如果唯一键带 app_id，将来多 App 同库、推广位配置出错时，同一笔订单可能以两行入库，被重复计佣，造成资损。

**例**：S1 已作为 app_id=n 写入 order_keys；错误配置让它又被算成 app_id=m → 冲突，不更新，告警。

**预售例**：S3 在 10-15 付定金入库，attr_at=10-15，落在 10 月分区；11-02 付尾款时更新 paid_at，但 attr_at 不变，行不跨分区移动。

**外键例**（拍板第二批 TECH-09）：commission_splits 等需要引用订单的表，外键写 REFERENCES order_keys(order_id)；orders 分区表的建表写在手写 SQL 迁移里，月分区的预建按 ADR-0001 §4.2 执行；数据访问层的类型由已有表结构生成，不反向生成迁移。

#### BR-ATTR-23 细则 · 跟单成功率与跟单率

- 状态：默认假设
- 默认值：每平台样本 ≥20 笔（S1 出门只含 self_buy、agent；share 另补单列）；跟单率每日 10:00 计算前一日；订单不能派生 product_key 且无 lk 的平台，source_match 不计入分子
- 决策人：负责人
- 依赖平台能力：CAP-TB-07、CAP-JD-07、CAP-PDD-07（订单商品 ID 能否派生 product_key、是否返回 shop_id；U-32、U-37）
- 取代：无
- 来源：PRD v2.1 §1 MVP 成功标准、§8.5；01_需求规划.md E05 F-LINK-08；02_系统架构.md §13；开发任务拆解 BT-12
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**例**：京东测试 20 笔（attr.click_code.jd=true），19 笔归属正确且回填到了 link_log，1 笔进了未归因池 → 95%，达标。

**source_match 能否计入分子（按平台）**：BR-ATTR-15 ① exact 只适用于带 lk 的平台（京东、拼多多、美团，且 attr.click_code.&lt;platform>=true）；② product 要求订单 product_key 非空，而 product_key.order_derivable.&lt;platform> 默认 false（BR-PROD-03），为 false 时订单 product_key=null；③ shop 要求订单返回 shop_id，未验证。三者都不可用的平台（当前默认下的淘宝：无点击级透传 U-37，订单派生默认关闭 U-32），source_match 必然为 none，不计入分子，该平台只按「user_id 正确且 buy_type 正确」的笔数 ÷ 总笔数考核；≥95% 目标改由负责人按 S0/S1 实测重定，重定前 S1 出门对该平台按 10 §0.2 条件项处理。CAP-TB-07 / CAP-JD-07 / CAP-PDD-07 实测确认订单商品 ID 可派生同一 product_key（order_derivable 改为 true）或订单返回 shop_id 后，恢复计入 source_match。

**例（淘宝，order_derivable.taobao=false）**：测试 20 笔，20 笔 user_id 与 buy_type 正确，source_match 全为 none → 按 user_id 与 buy_type 正确率计 100%；source_match 不作为该平台 S1 出门条件。

**S1 出门样本**：只含 self_buy、agent 场景（每平台 ≥20 笔，覆盖已上线的端）；share 场景在分享功能（M-公开）上线后另补 ≥20 笔单列统计，不计入 S1 出门。按 G-10 默认处理，已由负责人确认 2026-09-30。

**注意**：跟单率的分母是点击，不是下单，正常值远低于 100%，只看趋势。平台内 AI 截流（06 Q-G4）会拉低跟单率。未回填（unknown）的订单占比高时，分端数据不可信，需要先排查回填。

**淘宝的分母**（2026-10-06，规划/12 §9 L-05 的同步）：淘宝 open 的 result_code=0 表示百川打开指令已下发（BR-ATTR-14 细则），分母照常计入这些记录，包括百川没有拉起淘宝的打开，不按 link_jump 扣除。百川拉起失败另按 link_jump 上报统计次数与占比；拉起大面积失败时淘宝跟单率随之下跌，按正文告警。S1 出门看的是跟单成功率（按测试订单计），不受这个分母影响。

#### BR-ATTR-24 细则 · 淘礼金订单归属

- 状态：待验证
- 默认值：首版不接入淘礼金（拍板第二批 AI-01 确认：只提示「暂无淘礼金活动」，保留以后接入的位置）；实测前素材一律按 unknown 展示（BR-TEXT-15 判定 3′），给出本 App 转链后的商品卡（有返利时；无返利按 BR-PRICE-08 只提示、不出卡，BR-TEXT-15 判定 4，2026-11-05），不宣称已判为第三方淘礼金；不改写用户剪贴板中的原口令，不提供「复制原口令」（00 D20）。
- 决策人：负责人
- 依赖平台能力：淘宝 06 Q-G3：佣金归属优先级（预售/淘礼金/超级红包/口令）；品牌开放淘礼金经我方转链后是否保留权益；≥30 条口令实测
- 取代：无
- 来源：PRD v2.1 §10.6.1；PRD修订_双品牌与Agent找货 §3.6.1；06_待补信息清单.md Q-G3；07_功能对照清单.md §4 #8；docs/changes/20261001-拍板第二批.md（AI-01）

**实测（后续接入前）**：从 3–5 个发单群收集 ≥30 条淘礼金口令，逐条转链，确定区分字段，结果做成 fixture；无法区分时保留 unknown，不以未知冒充 C 类。

**例**：用户粘贴一条淘礼金口令，尚无已验证的判定字段、该商品有返利 → unknown → 出本 App 普通商品卡，说明权益可能无法保留（该商品无返利时只提示「这件商品暂无返利」、不出卡，BR-PRICE-08，2026-11-05）；文案只引用 BR-TEXT-15 判定 3′。后续接入并验证判定能力后，才可按证据使用 A/B/C 分支，不能仅凭未知来源或字段缺失断言 C 类。

#### BR-ATTR-25 细则 · 归因时点 attr_at

- 状态：默认假设
- 默认值：attr_at = COALESCE(deposit_paid_at, paid_at)，首次入库后不变
- 决策人：负责人
- 依赖平台能力：各平台预售订单是否返回付定金时间字段，付定金阶段的订单是否会同步下来（09 核实）
- 取代：
  - 本主题前稿 BR-ATTR-02/07/13/17/18：「统一用 paid_at 比较，预售单 paid_at 可能为空 → 统一用 attr_at」
- 来源：04_数据模型与契约.md §3.2 orders（is_presale、deposit_paid_at、paid_at）、§4.1；05_里程碑与任务拆分.md（双11 预售 10-15、尾款 10-20）
- 需同步修改的规划文档：2 处（计数仅作记录，落点见 README §0.6）

**为什么取定金时刻**：预售单的推广归属在付定金、生成订单时就已确定；如果取尾款时刻，绑定区间和回填窗口会整体往后偏移，旧绑定释放后付尾款的订单会被判给错误的人，或进未归因池。

**例**：S3 在 2026-10-15T20:00+08:00 付定金（platform_status=DEPOSIT_PAID，paid_at 为空），11-02 付尾款 → attr_at=10-15T20:00；绑定区间、回填窗口、找回窗口都按 10-15 计算；找回页的付款日期填 10-15。分佣快照在 11-02 付尾款时生成，等级与上级取 11-02 的 paid_at（BR-ATTR-01 ⑥、BR-CALC-12），与归属用的 attr_at 不同。

**例**：普通单 attr_at=paid_at。

**京东例外：付款时点用下单时刻近似**（2026-11-01，编排裁定 D10-520 ③、D10-529 ②，规划/11 §7.3 第 13 项经 Jev 判断、事后报告；`docs/changes/20261101-京东付款时点近似.md`）：京东订单行查询不返回付款时间（文档列的 orderPayTime 实测不出现，09 CAP-JD-07），付定金与付款时刻按 validCode 由下单时刻 orderTime 推出：

- 24（已付定金）：deposit_paid_at = orderTime，paid_at 为空。
- 15（待付款）：两者都为空，照本条正文不入库、记 order_sync_drops reason='NO_PAY_TIME'，之后同步显示已付款再照常入库；平台已明示待付款、不是异常，**只计数、不告警**。其他两者都为空的订单照旧告警。
- 其余（16 已付款、17 已完成与各类无效码）：paid_at = orderTime，作付款时刻的近似；无效码的订单分不出是否付过款，照常入库，状态按映射表判定（BR-FUND-02）。

影响：京东订单的 attr_at 与 orders.paid_at 都是下单时刻、不是平台原值，可能比真实付款（预售单为付尾款）略早；本条正文所列各项付款时点的比较，以及分佣快照取等级与上级的时刻（BR-CALC-12），都按下单时刻算——在下单之后、付款之前才生效的绑定或上级关系不计入这笔订单。

#### BR-ATTR-26 细则 · 归因流水线黑名单步骤

- 状态：待验证
- 默认值：尾号维度（只对淘宝，比对父订单号末 6 位）验证前只记 manual_review、不作废；渠道维度（relation_id + 半开时间区间）命中未入账订单置 VOID(BLACKLIST)；已入账只进人工复核；存量订单下次同步更新时检查
- 决策人：负责人（已入账订单命中后的扣回：财务）
- 依赖平台能力：淘宝订单出参的 trade_parent_id 是否等于买家可见订单号、末 6 位能否用于识别买家（规划/09 U-42、CAP-TB-07，待实测）；京东、拼多多是否有等价字段（未调研，MVP 不启用）
- 取代：
  - 本主题前稿 BR-ATTR-01 ③：「黑名单（见 BR-RISK）」——BR-RISK 主题未建立，名单内容与命中处理无处可查，在本条补齐
  - BR-ID-38（已废弃，C-18）：「订单首次入库时判定一次、不追溯；原因码 BLACKLIST_HIT；维度 taobao_order_suffix」→ 检查时点按本条（首次入库或 content_hash 变化时）；原因码 reason_code=BLACKLIST，BLACKLIST_HIT 只作流水线事件名；维度名 order_no_suffix（platform=taobao）；名单表用 BR-ID-31 blocklist，不另建 risk_blacklists
  - 本条 2026-11-23 前写法：正文「名单的新增、停用由运营管理员经二次验证操作」、细则「渠道单导入…并做一次动态码（整份文件一次）」「复核结论为扣回时由有权限者 step-up 确认」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，名单维护、渠道单导入与黑名单扣回不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：02_系统架构.md §7.3（黑名单：买家订单号后 6 位、渠道黑名单 → INVALID(reason=BLACKLIST)）；01_需求规划.md E09 F-ORD-10（渠道单持续失效到结束时间）、F-ORD-12、E17 F-RISK-03、F-ADM-18；04_数据模型与契约.md §2.3 BLACKLIST、§4.1 O4 BLACKLIST_HIT；PRD修订_后端功能规划 §2.5 维权与处罚（渠道单持续失效、淘宝号黑名单含存量订单）、§13.2 #12、#21；规划/09 README U-42；docs/changes/20261001-拍板第二批.md §8 ADD-05
- 需同步修改的规划文档：规划/01 F-ORD-12、规划/02 §7.3 归因流水线、规划/04 §2.3 BLACKLIST 行改为引用本条（已同步 2026-09-30，见 README §0.6）

**例**：名单有 dimension=order_no_suffix、platform=taobao、value=`123456`。淘宝子订单父单号 `3301987654123456`、rebate_status=ESTIMATED → 末 6 位 `123456` 命中：
- 尾号维度未启用时（CAP-TB-07 未通过或 attr.blacklist.order_suffix_void_enabled=false）：只写 risk_hits（risk_action=manual_review），ESTIMATED 不变，用户侧无变化。
- 启用后：VOID，reason_code=BLACKLIST，写 risk_hits（risk_action=void_commission），订单详情显示原因与申诉入口。
父单号 `3301987654012345` → 不命中。

**例（渠道单）**：2026-10-10T15:00 导入渠道单 relation_id=R8、end_at 为空 → 名单 start_at=10-10T15:00。attr_at=10-10T14:59:59 的订单不命中；attr_at=10-10T15:00:00 的新订单命中（边界含等号）。之后设 end_at=10-31T00:00 → attr_at=10-31T00:00:00 的订单不再命中。

**例（已入账）**：名单新增后，已 CREDITED 的存量订单 S6 因退款触发同步更新 → 命中，不自动扣回，写 order.blacklist_hit_after_credit，由风控人工处理；复核结论为扣回时由有权限者确认（一人可完成，拍板第二批 §8 ADD-05；2026-11-23 起不做二次验证，BR-ID-34），按 BR-FUND-01 R8（事件 BLACKLIST_CONFIRMED）写 CLAWBACK；同一次更新中的退款仍按 BR-FUND 正常处理。

**渠道单导入**（编排裁定 D10-152，Jev 判断；接口形状见 规划/04 §6.6 `rights-imports`）：渠道单导入就是新增 dimension=channel 的名单记录，按正文「名单的新增由运营管理员操作」，后台导入渠道单须同时持 `order.claim` 与 `risk.blocklist`，写审计（2026-11-23 起不做二次验证，BR-ID-34；此前整份文件一次动态码）；每行按 ② 取 start_at=导入时刻，end_at 可空，之后改 end_at 或停用在黑名单管理里做（BR-ID-31）。维权单、违规单导入不写名单，不受本段约束。

**为什么不做全表回扫**：名单命中会让订单作废、用户收益消失；全表回扫一次改动大量历史订单，误加名单的影响面不可控。存量订单随正常同步逐步检查，与后端功能规划“存量订单在下一次同步更新时强制失效”一致。

**为什么尾号维度先只记复核**：订单号末 6 位能否识别买家（CAP-TB-07 / U-42）未验证，未验证能力不得据此处置用户资金；验证通过并由负责人打开 attr.blacklist.order_suffix_void_enabled 后才作废。

按 C-18 默认处理（合并 BR-ID-38），已由负责人确认 2026-09-30；已入账命中后的扣回路径按 C-27 (f) 默认处理，待财务确认。

#### BR-ATTR-27 细则 · 外跳路径与未安装降级

- 状态：待验证
- 默认值：按下表矩阵；每条路径在对应 CAP-*-11 验证通过前为条件项，不进 primary、不对外承诺
- 决策人：负责人（路径与文案涉及订单归属与对外文案）
- 依赖平台能力：CAP-TB-11、CAP-JD-11、CAP-PDD-11（各端已装/未装的拉起与归因保持）；CAP-X-04（鸿蒙唤端归因）
- 取代：
  - BR-TEXT-14 / 01 J1 第 4 步：「未安装淘宝复制口令，提示“口令已复制，打开淘宝即可领券”」→ 未安装时用户打不开淘宝（09 A-27），改为本条未安装降级
  - 本条淘宝行原写（2026-09-30）：「已安装：百川 openByUrl(s.click) → taobao:// → Universal Link / App Link → H5」（s.click 由服务端转链产出）→ 改为客户端百川转链（2026-10-03，链接 API 为邀请制，09 2_TB §2.5）
  - 本条淘宝行说明 2026-10-06 前写法：「淘宝分享链接如何带上分享者 relation_id 见变更记录待负责人确认事项，确认前本条不改分享规则」（负责人已于 2026-10-03 决定并写进 BR-ATTR-10 细则，规划/12 §9 L-12 ④）
  - 「当前购买路径领不到券」返利一项 2026-12-09 前写法：「无券价下返利为 0 时，确认弹窗里另说明当前暂无返利（同 BR-PRICE-14 对 coupon_gone 返利归零的做法）」（负责人 2026-12-09 定点购买时返利为 0 正常跳转，BR-PRICE-13 原「返利归零弹窗」作废，`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`）
- 来源：01_需求规划.md E05 F-LINK-06；09 README U-59、A-27；09 CAP-TB-11、CAP-JD-11、CAP-PDD-11、CAP-X-04 降级列；09 2_TB §2.5、5_X §5.5（2026-10-03 淘宝行）
- 需同步修改的规划文档：BR-TEXT-14 降级文案行、09 各 CAP-*-11 结论回填 specs/platform-matrix.csv；03_前端架构.md §4.5 删去「iOS 不做“先检测是否安装再跳”，直接 open(url) 按回调降级」与「全部失败时淘宝走“复制口令 + 提示打开淘宝”，其他平台走内置 ExternalPage 打开 H5」两句，改为「已装检测、路径与兜底按 BR-ATTR-27」（LSApplicationQueriesSchemes 只声明 apps.json 生成的 ≤20 条保留）；04_数据模型与契约.md §6.3 convert 与 open 请求体登记 installed（true / false / unknown，缺省 unknown）（03、04 已同步；09 的实测结论还没回填）
- 与 03 的差异（按 08 为准）：03 §4.5 原规定 iOS 不预检测、失败后才降级，服务端因此拿不到“是否已装”，未装时的按钮文案无法在点击前展示；兜底原为“复制口令 + 提示打开淘宝 / 内置 ExternalPage”，与本条“安装提示 / 系统浏览器”不一致。canOpenURL 只查 apps.json 已声明的 scheme，不读取应用列表，与 BR-ATTR-21 诊断包的检测范围相同

| 平台 | 已安装：primary → fallbacks | 未安装 | 鸿蒙 |
| --- | --- | --- | --- |
| 淘宝（2026-10-03 改为百川打开；2027-01-01 起点击时由服务端转链） | 百川打开指令：有我方推广链接时（分享 link 自带，或点击时转链取得）openByUrl(我方推广链接)，不传 pid 等分佣参数；转链失败或没给链接时 openByCode(商品详情, item_id) + AlibcTaokeParams(pid, relationId)，由 SDK 转链 → taobao:// → Universal Link / App Link → H5（后三步只在有我方推广链接时下发，打开的都是该链接） | CAP-TB-11 证实 H5 下单保留归因 → 有我方推广链接时系统浏览器打开该链接（或百川 SDK 的 H5 打开方式，以 CAP-TB-11 选定）；否则显示说明“安装淘宝后下单才有返利”，拿得到口令时另给【复制淘口令】 | 百川鸿蒙版指令同左；百川不可用 → 有我方推广链接时 H5，并提示“鸿蒙版可能影响返利跟踪”（原来后面还有“，如未显示订单可申请找回”，2026-12-18 起去掉，00 D14）；没有该链接或 H5 也丢归因 → 按 CAP-TB-11 / CAP-X-04 降级列 |
| 京东 | openApp.jdMobile → 通用链接 → u.jd.com 短链 | 系统浏览器打开 u.jd.com，提示“将通过浏览器打开京东” | scheme 不可用 → 系统浏览器打开 u.jd.com |
| 拼多多 | schema_url → mobile_url | mobile_url | schema 不可用 → mobile_url，提示“将打开拼多多网页版下单” |

- 任一平台在某端全部路径丢归因 → 该端隐藏该平台购买按钮，显示“本设备暂不支持{platform_name}返利”（BR-TEXT-14），其他端不受影响。
- 进店在未安装与降级时（负责人 2026-12-04 定，按 App 界面二次改进稿的画法回写，`docs/changes/20261206-App界面二次改进稿回写.md`，改进稿「发现的不一致」X-11）：商品详情【进店】（BR-PRICE-21 细则「进店」）与购买读同一份已装状态、照本矩阵执行；拿不到有把握带归因的店铺链接就不出【进店】，而不是点了再报错。
  - 淘宝未安装：不外跳，留在本页，只提示与购买底栏同一句「安装淘宝后下单才有返利」（BR-TEXT-14 已有文案，不新写）；店铺没有口令可复制。
  - 京东未安装：和购买一样用系统浏览器打开，提示「将通过浏览器打开京东」。
  - 鸿蒙走网页（上表淘宝鸿蒙列百川不可用、改走 H5 的情形）与本设备不支持（该端该平台全部路径丢归因）：店铺块不显示【进店】。鸿蒙降级那句带「如未显示订单可申请找回」的提示不用于进店：进店点击暂不作找回证据（BR-PRICE-21 细则「进店」），照搬会多承诺。
- **淘宝行说明（2026-10-03，实现方案，docs/changes/20261003-淘宝转链改客户端百川.md）**：
  - pid、relationId 由服务端按 BR-ATTR-05 构造后写进指令，客户端不改不补。
  - 百川 SDK「未装淘宝时默认引导下载」必须关闭：进商店或下载页只能由用户点击触发；未装导致 sdk 步骤失败时按一步失败处理、继续执行 fallbacks（03 §4.5）；关闭后的实际行为以 CAP-TB-11 实测为准（2026-10-14，`docs/changes/20261014-问一问深挖更正.md`）。百川 5.x 已取消 adzoneId + appkey 方式，只用 pid（09 2_TB §2.5）。
  - 「我方推广链接」只取联盟基础 API（物料搜索升级版等）在带本次快照 user 的 relation_id、并以该 pid_scene 推广位调用时返回的链接（coupon_share_url 优先，其次 click_url），随 link 登记；**2026-10-31 起（负责人 D10-503，`docs/changes/20261031-淘宝搜索与转链经大淘客.md`）也可取大淘客「高效转链」`get-privilege-link` 以该 pid、channelId=该 user 的 relation_id 返回的链接（coupon_click_url 优先，其次 short_url）**；生成时点、只读快照身份与失败兜底见编排 D10-510（分享在 POST /v1/shares 里同步取、取不到不生成；2026-10-31 原定自购 / Agent 在商品详情异步预取，2027-01-01 改为点击 open 时转链、不在后台预取，见下一条）；不跨用户、不跨推广位复用；实际有效期未核实前按 BR-ATTR-13 ② 的 W_link 判定，过期后点击时重新转链。
  - 点击时转链（负责人 2027-01-01，`docs/changes/20270101-核心功能不设开关.md`；BR-PRICE-12）：link 自带未过期的我方推广链接（分享）时直接用它；否则用本次的推广位与 relation_id 转链，成功即 openByUrl、不传 pid。转链失败或没给链接时退回 openByCode，只缓存 1 分钟；h5 / web 没有百川，返回 50301。no_rebate 不转链，直接 openByCode（self_buy 推广位，不带用户参数）。
  - 任何 s.click / uland 链接（包括我方推广链接）用 openByUrl 打开时都不传 pid（SDK 不支持二次转链，09 5_X §5.5）；用户粘贴的原链接、口令一律不交给百川打开，也不当作返利链接（BR-PRICE-21），只用于解析出 item_id 后走 openByCode。
  - 口令只能由我方推广链接经 `taobao.tbk.tpwd.create` 生成，或取大淘客高效转链对我方推广链接同次返回的 tpwd（D10-503 / D10-510）（权限包「淘宝客【公用】淘口令生成」凑狸应用已有权限，2026-10-31 调通，09 CAP-TB-06）；拿不到时未安装兜底只显示安装提示、不复制口令。
  - App 外 H5（分享中间页）没有百川，只能打开分享链接自带的我方推广链接或口令；淘宝分享链接怎样带上分享者 relation_id 已由负责人 2026-10-03 决定，见 BR-ATTR-10 细则「淘宝分享实现」；微信内置浏览器里不提供复制淘口令（功能对照 Q-34，负责人 2026-10-06 确认，同一细则）。
  - 本行全部路径在 CAP-TB-11 验证前按上文 ③ 放行范围执行（生产对外用户只下发已验证路径）；openByCode 按 item_id 打开时联盟券能否领取、新版字符串 item_id 能否被百川识别，一并在 CAP-TB-11 验证。
  - 按 item_id 打开领不到券时（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md；规划/12 §9 L-12）：CAP-TB-11 若证实 openByCode 按 item_id 打开领不到联盟券，报价含券（coupon_fen > 0）的淘宝商品停用 openByCode，只下发已验证的我方推广链接（open_by=url）；不以 openByCode 兑现券后报价。无券商品不受影响。这类含券商品没有可用的我方推广链接时，不拦下购买，让买家确认无券价后用 openByCode 继续打开（仍带我方归属）（2026-10-06 代理用 Jev 判断，按 规划/11 §7.1；Jev 选此项的置信度 0.96），按下一项「当前购买路径领不到券」处理。CAP-TB-11 有结论前不启用本项。
  - 当前购买路径领不到券（2026-10-06 按 Codex 对抗评审单独定义，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §10；原写「按 BR-PRICE-14 的『券失效』处理」）：指上一项的情形——本次 open 只能下发 openByCode，而 CAP-TB-11 已证实这条路径领不到券。是否适用按每次 open 实际下发的购买路径判断，不看旧报价快照是否含券：走 openByCode 的每一次 open（包括用户取消后再次点击替换出的新链接）报价都不计这条路径领不到的券；旧快照是否含券只决定要不要按下面弹窗确认（旧快照已是无券价、复核仍是无券价的，按 BR-PRICE-13 的一般规则处理，不再弹本项的确认）。它不是 BR-PRICE-14 的 coupon_gone：联盟接口里的券可能仍然有效，按 BR-PRICE-14 复核会得出含券价，但买家经这条路径拿不到。
    - 价格：new_final_price_fen 按无券价重算（BR-PRICE-01 的计算取 coupon_fen=0，price_fen 取复核时的值），不用联盟侧仍可用的券；new_link_id 的报价快照按无券价记（BR-PRICE-12、BR-PRICE-13）。
    - 返利：按无券价重新预估（BR-PRICE-06）；无券价下返利为 0 时按 BR-PRICE-13 处理：下一项的确认弹窗照常出、框里不另说明返利，确认后照常外跳（照常外跳是负责人 2026-12-09 定的 D-30「正常跳转」；确认框照常出、框里不提返利是代理按这句推出的默认，请负责人过目，见 BR-PRICE-13 正文 ②；`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；原写法见本细则「取代」）。
    - 确认：不论价差是否达到 BR-PRICE-13 的阈值，都先弹窗确认，确认后才外跳（确认与外跳的方式同 BR-PRICE-13 的价格变动弹窗）；话术说明「这次打开方式领不到券」并给出 ¥旧 → ¥新，不写「券已失效」，Agent 场景也不说「这个券已领完」。文案键在 BR-TEXT-14 表 C 登记为待补键名。
    - 并存：商品下架仍先按 off_shelf（30141）；与 coupon_gone 同时成立时按本情形（这条路径上任何券都领不到，coupon_gone 按当前可用的券重算的价格同样兑现不了）；价格本身也变了的，并入同一个确认弹窗，新价按上面的无券价。
    - 返回形状：open 响应怎样标出本情形（availability 的新取值或另一字段）与相关编码由契约线按 08 §13.11 分配，不复用 coupon_gone；补齐前与 CAP-TB-11 有结论前一样不启用。
  - 百川初始化失败与回跳（2026-10-03，功能对照 G-50）：
    - 回跳地址只用本 App 自己的回跳 scheme（在契约里统一登记，由生成器写进三端工程，不手写，规划/03 §4.5），不用其他 App 或 SDK 示例里的 scheme。在淘宝里点返回能不能回到本 App、要不要另设回跳地址，以 CAP-TB-11 的回跳检查为准，实测前不写成能力。
    - 百川 SDK 只在用户同意隐私政策后初始化（BR-ID-11）。初始化失败时客户端记下失败，在下一次淘宝购买执行 sdk 步骤之前重试初始化 1 次；仍失败就跳过 sdk 步骤，按本次下发的 fallbacks 继续（scheme、Universal Link / App Link、H5 三步只在有我方推广链接时才有，见本行）。
    - 没有可执行的后续步骤时，提示 BR-TEXT-14 表 C `jump.taobao_sdk_unavailable`，不外跳；不改用未转链的地址或用户粘贴的原链接（BR-PRICE-21），不另给「无返利购买」，也不因此新增找回资格（规划/12 §9 L-05 的默认，负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md）。
    - 百川拉起失败（2026-10-06，负责人确认，规划/12 §9 L-05）：SDK 已初始化而打开时返回失败码（含电商 SDK 尚未开通）与初始化失败同样处理：有后续步骤就按本次下发的 fallbacks 继续；没有就提示 `jump.taobao_sdk_unavailable`，不外跳；不改用未转链的地址或用户粘贴的原链接，不另给无返利购买，不新增找回资格，找回仍只按 BR-ATTR-17、BR-ATTR-18 现有的条件。link_jump 的 sdk 步骤记百川回调的错误码。
    - 每次初始化失败与重试都上报 `link_jump`，sdk 步骤的结果记 `sdk_init_failed`，与「已初始化但拉起失败」分开（`specs/events.yaml` 的结果取值）。
    - 例：iOS 首次启动后百川初始化失败 → 用户点淘宝商品的购买按钮 → 重试初始化 1 次仍失败 → 这次 open 带我方推广链接，按 taobao:// → Universal Link 继续，拉起淘宝；link_jump 依次记 sdk_init_failed 与 scheme 成功。没有我方推广链接时（openByCode）→ 提示「暂时无法打开淘宝，请稍后再试」，不外跳。
- 验证通过的路径按 CAP-*-11 结论写入 specs/platform-matrix.csv，由 contracts/apps.json 生成三端配置（F-LINK-06）；表中路径顺序为默认值，以实测结论为准。
- 微信小程序外跳步骤预留与 P1 平台备注（2026-10-03，功能对照 G-51、G-53；2026-11-26 负责人确认更新，`docs/changes/20261126-同类实践对照补缺.md`）：`JumpStep.type` 现在预留 `mini_program` 步骤位（可选 `mini_program: {user_name, path?, mini_program_type?}`，`value` 重复 `user_name`，形状与配对约束见 规划/04 §8.4；取代原「现在不改契约，P1 立项时再加」一句）。兼容性由两条硬前提共同保障：① 首发前即要求三端解码器将未知 `JumpStep.type` 映射为 `UNKNOWN` 并在执行时跳过继续后续 `fallbacks`（规划/03 §4.5），避免封闭枚举导致整包解码失败；② 服务端按客户端版本门控，仅对声明支持该步骤的客户端版本且按平台开关 `jump.mini_program.enabled.<platform>`（默认 off，04 §10.2）开启时才下发。京东、拼多多及后续美团等平台在用户未装平台 App、已装微信时，须待微信开放平台资质与三端应用过审上架（06 Q-C12）及各平台经微信拉起小程序的归因实测通过（规划/09 CAP-X-03、CAP-JD-11、CAP-PDD-11、CAP-MT-11）后，才按平台开启下发，未实测前一律不下发、不作承诺；小程序原始 ID（`user_name`）与路径走配置，`ext.openMiniProgram` 桥方法仍为 P1（规划/04 §9）。唯品会（购买与搜索前要用户授权）、抖音（没装时可能整条路径丢归因）、快手（两个包名）等平台的依赖登记在 规划/07，立项时按本条统一定义已装、未装与降级顺序，不在各入口各写一套。

**例**：iOS 未装淘宝、CAP-TB-11 尚未给出 H5 结论 → 显示说明“安装淘宝后下单才有返利”，拿得到口令时给【复制淘口令】；不显示“打开淘宝即可领券”。CAP-TB-11 证实 H5 保留归因后 → 改为系统浏览器打开 H5 推广链接。

**例（installed 上报）**：iOS 客户端 canOpenURL("taobao://") 返回 false → open 请求体 installed=false，X-Platform=ios → 服务端取 (taobao, ios, false) 行；H5 中间页打开 → installed=unknown，服务端下发“已安装”列路径，fallbacks 末尾追加“未安装”列路径。

**例（S1 开发与内测）**：CAP-TB-11 尚未开始 → staging 环境与 agent.whitelist_user_ids 内的内测用户按上表默认矩阵下发，用于跑通 AC-S1-18 等用例并产出 CAP-TB-11 证据；生产对外用户在该路径验证通过前不下发该路径。

按 G-04 默认处理，已由负责人确认 2026-09-30。

#### BR-ATTR-28 细则 · 花卷云侧过滤与 AF-07 双向验证

- 状态：待验证
- 默认值：淘宝填媒体级 mm_a_b，但在 AF-07 证实前淘宝新增推广位仍逐条补填；京东、拼多多逐条填写，条数上限以花卷云后台实际为准；新推广位 pending → active 关卡保留；AF-07 核对时刻 = CAP-*-07 实测 P95 × 2（≥30 分钟），实测前核对截止为付款后 24 小时
- 决策人：负责人
- 依赖平台能力：CAP-TB-05、CAP-JD-05、CAP-PDD-05（09 U-10：花卷云“忽略 PID”实际过滤效果，含淘宝媒体级 mm_a_b 是否覆盖将来的推广位、京东和拼多多条数上限）；CAP-TB-07、CAP-JD-07、CAP-PDD-07（09 U-18：付款到可查询延迟 P95）
- 状态变更：2026-09-30 由 BR-ATTR-03（已确认）拆出，新建为待验证
- 取代：
  - BR-ATTR-03 原第 2–4 段（2026-09-30 前）：「淘宝一条媒体级 mm_a_b 即可覆盖全部推广位；京东、拼多多各最多 100 条；AF-07 付款后 30 分钟内核对」→ 均改为待验证，核对时刻按 CAP-*-07 实测 P95 + 余量
  - 本主题前稿：「淘宝按 mm_a_b_c 逐个填写、AF-07 在 W0 09-30 完成 → 淘宝默认按媒体级 mm_a_b 填写（AF-07 证实前仍逐条补填），AF-07 按平台在放量前完成（最迟 W1）」
  - 2026-09-30 前稿：「AF-07 最迟 W1」→ 时限为该平台 `convert.enabled.<platform>` 打开前；联盟权限获批晚于 W1 的平台顺延（09 README §7.0：淘宝万能转链等为邀约制、获批日未知）
- 来源：00_总览与决策.md §3.1 D1；05_里程碑与任务拆分.md §5 W0；06_待补信息清单.md Q-H5；参考_花卷云功能查漏底稿 §3；09 README U-10、U-18
- 需同步修改的规划文档：README 规则索引与状态计数；15 §15.1；00 D1「影响」列（同 BR-ATTR-03）（已同步，2026-12-22 核对）

**AF-07 验收步骤**（每个平台分别做）：①测试买家账号在新 App 自购位下单 1 笔，在优券汇下单 1 笔；②付款后到 T_check 时核对（T_check 见规则行；CAP-*-07 未出结果前以付款后 24 小时为截止）：新 App orders 表只有第一笔，花卷云只有第二笔；③截图与订单号归档到 05 的验证证据路径。淘宝的 AF-07 同时用来确认媒体级 mm_a_b 过滤确实生效：另在该媒体下新建 1 个未在花卷云逐条登记的推广位（保持 pending，只用 tools/probe 直接调联盟转链，不经 /v1/links/convert），用它下 1 笔，花卷云不入库才算媒体级覆盖成立；成立后才停止淘宝逐条补填。

**例**：CAP-TB-07 实测 P95=4 分钟 → T_check=max(8, 30)=30 分钟；P95=25 分钟 → T_check=50 分钟。

**为什么 AF-07 放到 W1**：测试买家账号（06 Q-H5）在 W1 才能准备好；W0 只完成配置和截图。W1 是权限已批平台的安排，不是硬截止：联盟权限未批的平台无法真实下单，AF-07 顺延至获批后，期间该平台不对外放量，不影响其他平台。

**异常**：花卷云忽略配置漏填或不生效时，同一笔订单会在两个系统同时返利，造成资损。在 AF-07 证实之前，三家都靠逐条登记 + pending → active 关卡防漏；淘宝媒体级过滤证实后，淘宝新增推广位才可免逐条补填。某平台 AF-07 不通过 → 该平台不放量，由负责人决定是否改为新开联盟账号（同 BR-ATTR-04），其他平台不受影响。

#### BR-ATTR-29 细则 · 第三方页容器内的平台页面与商品链接

- 状态：已确认（负责人 2026-10-06，按默认 A，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md）；原为待决策（功能对照 Q-02：活动转链上线前，首页活动位能不能直接放淘宝、京东、拼多多的官方活动页；本条按默认 A 写，2026-10-03）
- 默认值：A——活动转链上线前不放，后台保存时拦下指向联盟平台网页域名的外链；第三方页容器里凡是去往联盟平台网页域名的文档级导航与新窗口请求都不加载（含内嵌框架）：点到平台商品页时转回本 App 的商品详情（点购买才转链），其他平台页面一律拦下并提示。理由：未转链的平台页面里下单，订单不带用户归因（不在本 App 推广位上，或落进未归因池，BR-ATTR-16），用户拿不到返利也无从找回；与「不得做不带跟单参数的直接唤起」（BR-ATTR-21）是同一原则。备选 B：允许放，页面顶部一直显示「在本页直接下单不计返利」（改变对外说法，须负责人选定后另行回写）
- 决策人：负责人
- 依赖平台能力：—（各平台商品页与推广链接的 URL 形态由 parsing 任务按真实样本整理，不属联盟接口能力；P1 活动转链各平台可用的接口与权限待核，淘宝链接 API 为邀请制，规划/09 2_TB §2.5）
- 取代：
  - 规划/01 §4.2 ExternalPage 行：「联盟活动页、商家页」（MVP 不再用于联盟平台页面）
  - 规划/03 §5.1 ExternalWebView 行：「联盟活动页、商家页、任何第三方 URL」「任意 https」
  - 本条 2026-11-23 前写法：正文与细则「关闭须 step-up 并写审计」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，开关修改不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：docs/research/20261003-功能对照缺口清单.md（G-02）、docs/research/20261003-功能对照待确认问题.md（Q-02）；docs/changes/20261003-功能对照补缺.md；规划/01 §4.2、F-HOME-09；规划/03 §5.1；规划/04 §9 trade.openUnionActivity；规划/07 §3；BR-ATTR-08、BR-ATTR-12、BR-ATTR-16、BR-ATTR-21、BR-PRICE-21
- 需同步修改的规划文档：规划/01 §4.2 ExternalPage 行与 F-LINK-11；规划/03 §4.3、§5.1；规划/04 §6.6 后台保存校验、§10.1 link_patterns 与两个开关；规划/06「功能对照待确认」Q-02；规划/07 联盟活动转链行；规划/10 AC-S1-70；BR-TEXT-14 表 C（已同步 2026-10-03）

**平台链接形态表**（`specs/link-patterns.yaml`，由 parsing 任务维护；本条只定类别和各类别的用途，具体域名与路径模式按真实样本整理、随平台变化更新，不写进本条）：

| category | 含义 | 谁用 |
| --- | --- | --- |
| `union_host` | 联盟平台的网页域名（按注册域匹配，含子域）。MVP 覆盖淘宝 / 天猫、京东、拼多多；其他平台接入时加进同一张表 | ① 后台保存校验；② 运行侧判定哪些导航不在容器里加载 |
| `product` | 平台商品详情页的 URL 形态（主机 + 路径模式） | ②（a）哪些被拦下的导航交服务端识别、转回原生商品详情 |
| `promo` | 推广链接形态（联盟短链、推广落地域名） | ①② 不用；系统浏览器出口的判定（细则「容器内的非 https 跳转、下载与系统浏览器出口」，功能对照 G-21）；桥方法 `ext.openBrowser`、`share.open` 的判定（细则「桥方法不留没有归因的打开入口」，功能对照 G-45；`share.open` 为第 4 批第 1 轮评审后补） |

- 匹配只看主机与路径。客户端用的规则表随 /v1/config 下发并带版本；取用顺序：当前版本 → 上一次成功拉取的版本 → 包内内置快照（构建时由 `specs/link-patterns.yaml` 生成）。内置快照至少含各联盟平台网页的注册域，只按整域判定：拿不到商品页形态时，商品页也按「其他平台页面」拦下。任何情况下都有规则可用，拉取失败不得导致不拦截。
- ① 的校验点：保存或发布时由服务端校验，不能只在后台前端校验。被拒时返回 20001，data.fields 指向该跳转字段，后台提示「联盟平台页面要等活动转链上线后才能配置；商品请改用商品详情跳转」（后台文案，不进用户侧字典）。指向这些平台的商品一律配置为 `{route: "ProductDetail", params}`。
- ② 的细节：判定在导航或加载发起时做，重定向的每一跳、每一个子框架的文档请求、每一个新窗口请求都判，命中即取消，不等页面加载。（a）同一个 URL 在一次识别完成前不重复请求；识别请求按 `POST /v1/inputs/parse` 的现有规则签名与限流；识别成功后原生详情页压在容器之上，返回即回到原页面。基本模式没有设备签名、不能调识别接口，商品页同样按（b）拦下并提示；基本模式禁止的只是本 App 的购买接口，管不到第三方网页里的下单，所以不能放行。
- ②（b）的提示（BR-TEXT-14 external_page.union_host_blocked）只给【去搜索】；容器的「在浏览器打开」之类入口对被拦下的地址不可用。被拦下后原页面保持不动。
- ② 不区分这次导航是不是用户点击触发的：转回的是本 App 内的原生页面，不是外跳；外跳仍只在用户点击购买时发生（BR-ATTR-21）。
- 开关：external_page.union_host_block（默认 on）同时管 ① 的保存拒绝与 ② 的阻断，只应在负责人选定备选 B 并补齐页面提示之后关闭，关闭须写审计（2026-11-23 起不做二次验证，BR-ID-34）；客户端从 /v1/config.features 取它，取不到按 on。features.external_page.product_intercept=off 只是停掉（a）的识别回流，商品页改按（b）拦下，不会变成放行。
- 例：公告文章里放了一个品牌官网链接 → 可以保存，App 内用 ExternalPage 打开。运营想在首页 banner 放某平台的大促会场链接 → 保存被拒，提示改用商品详情跳转或等活动转链上线。
- 例：用户在品牌官网页里点了一个指向某平台商品详情页的链接 → 容器取消这次跳转 → 识别成功 → 进入本 App 的商品详情，显示券、券后价与预估返利 → 点购买按钮，经 open 转链外跳，订单归该用户。识别返回 30132 → 提示「该商品暂无法查返利」，仍停在官网页。
- 例：品牌官网页里的「去旗舰店」按钮指向某平台的店铺页，或页面自动重定向到平台会场 → 容器取消这次导航 → 提示「这个页面暂不支持在这里打开」并给【去搜索】，官网页保持不动。规则表拉取失败、只有包内快照时结果相同。
- 例：第三方页面用内嵌框架装了一个平台商品页，或用 window.open 打开平台会场 → 框架不加载、新窗口不打开，出同样的提示；用 target=_blank 打开的平台商品链接按（a）交识别，成功进原生商品详情。

**拦不到子框架时的保守降级**（2026-10-03，第 2 轮评审补）：三端各自选用能拦到主框架导航、子框架文档请求与新窗口请求的回调来实现 ②（具体接口接入时按官方文档核对，规划/03 §5.1、§5.6）。某一端做不到可靠拦截子框架的文档请求时，该端按下面的顺序处理，并写进该端的实现说明与验收（第 3 轮评审改：不设外链白名单作为替代，运营事前检查不能代替运行时阻断）：

- 整页拦截：页面发出的任何请求，只要去往联盟平台网页域名，不论资源类型，就停止加载整页并出（b）的提示。
- 连整页拦截也做不到的端：该端不在 App 内打开第三方页面，ExternalPage 一律提示用户改用系统浏览器。

**覆盖限制与待定事项**（2026-10-03，第 2 轮评审改写；取代原「尚未闭合的边界」）：

- 子框架与新窗口：属于本条 ② 的要求，必须做到，不是待确认项。
- 规则表之外的域名（识别覆盖的限制，如实登记）：平台新启用的域名、第三方短链的落地域名，在补进规则表之前拦不住。只在命中后才记的埋点发现不了它们，所以另设抽样埋点 external_page_nav_host：对容器内全部文档级导航（主框架、子框架、新窗口）按 external_page.nav_host_sample_bp（默认 1000，即 10%）抽样，只记注册域、框架类型与是否命中规则，不带路径、参数与来源页；parsing 任务定期回看未命中的域名并更新规则表。这项埋点属于浏览相关信息，上线前写进个人信息收集清单（06 Q-F1）。在此之外没有别的办法保证不漏，不把这一项写成已解决。
- 平台上不含购买入口的页面（帮助、协议、客服页等）：现在全部拦下，符合默认 A。只有将来要加放行白名单时才需要负责人决定（属于对默认 A 的放宽）。
- 容器内的非 https 跳转、下载与系统浏览器出口（2026-10-03，功能对照 G-21；同日按评审改）：默认 A 下，这三样同样不得成为没有归因的购买入口。本条只定归因原则，容器怎样拦截、上报、提示，下载怎样处理，只在 规划/03 §5.1 维护；提示文案见 BR-TEXT-14 表 C。
  - 非 https 跳转：第三方页面里指向平台 App 的自定义 scheme、`intent://` 等非 https 跳转一律不执行，无论是页面自动跳还是用户点了页面里的「打开 App」，主框架与子框架相同。平台 App 只能经 商品详情 → open → 外跳 打开（BR-ATTR-21「只有点击购买时才外跳」、BR-ATTR-27），否则就是不带归因的唤起，与本条要堵的是同一个口子。某一端拦不住子框架发起的非 https 跳转，或系统 WebView 会自行拉起 App 时，按上面「拦不到子框架时的保守降级」同样处理，不得放行（逐端核对登记在 规划/03 §5.6）。
  - 系统浏览器出口：把地址交给系统浏览器的入口（容器标题栏的【在浏览器打开】、下载被取消后的引导、保守降级的端提示「改用系统浏览器」时附带的按钮）只对不命中平台链接形态表的 https 地址提供。当前页或要交出去的地址命中 union_host、product、promo 任一类别时，不显示也不执行这个入口；被 ② 拦下的导航目标不会成为当前页，②（b）的提示里也没有这个入口。
  - 开关 external_page.union_host_block 关闭（负责人改选备选 B 之后）时，平台页面会在容器里加载，系统浏览器出口对它们仍不提供。要不要放开，由负责人在选定 B 时一并决定，不能由标题栏按钮顺带放宽。
  - 管不到的部分（如实登记）：这一条只管本 App 交出去的地址。用户到了系统浏览器之后去哪里，App 管不到，与用户自己打开浏览器相同；规则表之外的域名同样受上面「规则表之外的域名」一项的限制。两者都不写成已杜绝。
  - promo 类别在本条只用于系统浏览器出口与桥方法 `ext.openBrowser`、`share.open` 的判定（下一节）。
- 品牌官网等非联盟平台页面里的下单与本 App 的返利无关，不拦截、不提示。

**桥方法不留没有归因的打开入口**（2026-10-03，功能对照 G-45；第 1 轮评审后补 `share.open`）：自有 H5 只在可信容器里运行、只能通过桥做外跳与分享（规划/03 §5.1），桥方法同样不得成为没有归因的购买入口或分享出口，归因身份只由服务端注入（BR-ATTR-05）。
- `ext.openApp`：`contracts/apps.json` 外跳目标里的电商平台（淘宝、京东、拼多多，以后接入的平台同样）标 `trade_only`。H5 对 `trade_only` 目标调 `ext.openApp` 一律返回 90403、不打开，不论传来的 url 是商品页、推广链接还是平台首页；H5 要让用户去平台买东西只能调 `trade.convertAndOpen`，由原生走登录、授权、转链与外跳（BR-ATTR-27）。
- `ext.openBrowser`：要打开的地址先过平台链接形态表，命中 union_host、product、promo 任一类别就返回 90403、不打开；判定与规则表取用顺序同上文「系统浏览器出口」。以规划为准取三类：缺口清单建议只拦 product 与 promo，但默认 A 下平台的非购买页面也全部拦下（上文「覆盖限制与待定事项」），桥方法与系统浏览器出口按同一口径，避免 H5 经浏览器打开容器里打不开的平台页面。
- `share.open`（2026-10-03 第 4 批第 1 轮评审后补，按编排会话裁定；原来只校验 https，H5 可以把带其他推广者参数的平台链接直接交给系统或微信分享，收到的人照这个链接买，归因就不是服务端注入的。第 2 轮评审后补判定顺序与规范化：原写法的两类许可互相重叠，自有分享域上的任何路径都能按「普通 https」放行，大小写与编码变体也没写怎样比对）：`content.type=link` 时，`content.url` 按下面的顺序判定，前一步有结论就不再往下：
  1. 规范化：用标准的 URL 解析取出各部分，解析不了、不是 https、带用户信息（`user@host` 形式）的一律 90403。主机名转小写、去掉末尾的「.」；端口是 443 时去掉；路径做一次百分号解码后再参与匹配，只解码一次，解码后剩下的「%」编码按字面比对。
  2. 查平台链接形态表：规范化后的地址命中 union_host、product、promo 任一类别 → 90403、不弹分享面板；规则表取用顺序同 `ext.openApp`、`ext.openBrowser`。
  3. 查自有分享域：主机名在 `/v1/config.share_domains` 里（按完整主机名匹配）时，只放行分享页的路径——商品分享中间页（路径带服务端签发的 link_id，页面打开后按这个 link_id 向服务端取内容，不接受地址里另带的跳转目标）、邀请落地页、下载引导页；路径模式与这几个页面的路由同源，在契约里登记一份、由生成器写进三端（规划/04 §9）。带非默认端口或路径不符合这几种形态的，一律 90403，不再按第 4 步放行。查询参数与片段不改变这一步的结论，分享页也不按它们跳转。
  4. 其余 https 地址（如品牌官网）放行，照常弹出分享面板。
  平台商品的分享只能用服务端生成的分享物料（`POST /v1/links/convert` scene=share 登记的 link 与它的分享页地址、口令，BR-ATTR-10 细则「淘宝分享实现」），H5 不能把自己拼的或页面上抓到的平台链接拿去分享。`ext.openBrowser` 查平台链接形态表之前同样先按第 1 步规范化。
- 三项都在原生桥层判定，与 origin、frame、级别校验在同一处（规划/03 §5.3）；拒绝时记一条 `bridge_call` 埋点（方法名与 90403，不带 url）。
- 管不到的部分与上文「系统浏览器出口」相同：规则表之外的域名（如第三方短链落地后再跳到平台）在补表前拦不住，用户到了系统浏览器之后去哪里 App 也管不到；`share.open` 只判 `content.url`，`title`、`desc` 里的文字和 `type=image` 图片里的二维码不在判定范围内。如实登记，不写成已杜绝。自有 H5 的外链与分享内容由我方维护，上线前按同一张规则表自查。
- 例：自有帮助页里的按钮调 `ext.openApp(target=taobao, url=商品链接)` → 90403，页面改为调 `trade.convertAndOpen`，用户点击后走登录、授权与转链。帮助页调 `ext.openBrowser` 打开某平台的规则说明页（命中 union_host）→ 90403；打开品牌官网 → 照常交给系统浏览器。
- 例（`share.open`）：H5 调 `share.open`，`content.url` 是某平台的推广短链或商品页 → 90403，不弹分享面板；是本 App 分享页域名上带 link_id 的商品分享中间页地址，或邀请落地页地址 → 照常弹出分享面板。（第 2 轮评审后补）某平台商品页地址的主机名改成大写、末尾加「.」或带 `:443`，只靠路径识别的推广链接（主机不在 union_host 里）把路径里的字母写成百分号编码 → 规范化后命中形态表，90403；分享页域名上的非分享页路径（如 `/r?u=<平台商品地址>`、`/x/abc`）、带 `:8443` 的分享页地址、`https://<分享页域名>@<平台域名>/…` → 90403；主机名写成大写的商品分享中间页地址 → 规范化后符合分享页形态，照常弹出。

#### BR-ATTR-30 细则 · 找回后台审核

**已废弃**（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`；编号保留、不复用，没有替代条目）。以下仅作历史保留。

- 状态：废弃（原：默认假设）
- 默认值：MVP 全部由客服确认（D14 默认）；strong 自动通过属于 P1
- 决策人：负责人
- 依赖平台能力：—
- 取代：无新增取代（2026-10-19 自 BR-ATTR-18 正文原样拆出，内容未改；拆出前的取代记录仍在 BR-ATTR-18 细则）
- 来源：BR-ATTR-18 正文（2026-10-19 拆出，`docs/changes/20261019-后台导出与找回审核细则拆编号.md`）；00_总览与决策.md §3.2 D14；04_数据模型与契约.md §4.3；PRD修订_后端功能规划 §3.4
- 需同步修改的规划文档：规划/00 D14；01 J5 步骤 3、F-ORD-09、F-ADM-06、F-ADM-26；04 §2.3 找回枚举、§3.2 `claims` / `claim_items`、§4.3 `claim_status`、§11 `order.claim`；05 CT-10、B1-10、F1-07、F1-07f；06 B9；08 BR-FUND-01 R3b 行、BR-TEXT-25 取值表、13 找回枚举行；10 AC-S1-06、AC-S1-43；12 §0 索引、§3.3；design/specs/admin-claims.md、design/references/interaction-patterns.md（已同步 2026-10-19）

**例**（2026-10-19 随拆分自 BR-ATTR-18 细则移来）：父单 claim 含 S1(strong)、S2(none) → claim 为 manual_review；客服通过 S1、以 NO_EVIDENCE 驳回 S2 → claim.status=approved，S2 的驳回原因记录在 claim_items。

#### BR-ATTR-31 细则 · 未归因订单的后台指派

- 状态：已确认（随 BR-ATTR-20：负责人 2026-10-01 拍板第二批 §8 ADD-05，2026-10-18 更正；2026-10-21 自 BR-ATTR-20 原样拆出，状态不变）
- 默认值：见 BR-ATTR-20 细则「默认值」（2026-10-21 拆出，取值未改）
- 决策人：负责人
- 依赖平台能力：—
- 取代：
  - 本条 2026-10-01 写法：「由 super 角色经二次验证发起，第二人复核（发起人 ≠ 复核人，与 02 §12.5 调账复核相同）」「只能走“super 发起 + 第二人复核”的纠错通道」（拍板第二批 §8 ADD-05）
  - 本条正文 2026-10-18 前写法：标题「找回通过、改归属与锁定」；开头「找回子项通过，或管理员变更（后台 orders/{id}/reassign）」；②「管理员变更时，请求必须携带 expected_user_id、expected_locked；重读值与之不一致 → 返回 20902（状态已变化，请刷新后重试；data.resource=order_attribution），不做任何修改。」；③「订单原来没有 user_id 时，rebate_status 按 BR-FUND-01 R3…」「审计记录原会员、新会员、操作人、原因（必填，≥5 字）」；权限「- 未归因订单的管理员变更：运营管理员经二次验证即可操作。 - 已归属订单改归属（前稿 O12，无论是否锁定）：由超管或被勾选改归属权限的账号经二次验证发起并确认，一人可完成，写审计（拍板第二批 §8 ADD-05）；确认后才执行上述事务。platform_status、rebate_status 都不变。 - 目标用户（两种管理员变更都适用）：…」；「 红冲：原快照产生的全部分录（原会员的返利或推广收益、上级分佣、平台留存）按 BR-FUND 全部红冲。同一事务内先红冲，再按新 user_id 生成新快照（等级与上级仍取 paid_at 时刻，BR-CALC-12）和分录；不得在红冲之前给新会员记账。红冲与重记必须作为该子订单 rebate_status 的自迁移执行（BR-FUND-01 要求订单相关分录只随 rebate_status 迁移变更；按 BR-FUND-01 R14）。原会员余额不足时允许出现负余额，按 BR-FUND 的负余额规则追扣或核销。 锁定之后：用户找回一律返回 30204；只能走上述后台改归属纠错通道。订单已 SETTLED、且原会员相关金额已被提现的，同样只能走这个通道。」；影响面「已归属订单改归属的 rebate_status 自迁移（前稿 O12，BR-FUND-01 R14）」「账务红冲与负余额（BR-FUND）」；细则默认值：已归属订单改归属由超管或被勾选改归属权限的账号经二次验证一人完成并写审计；允许原会员出现负余额，按 BR-FUND 处理（负责人 2026-10-18：后台「改归属」指管理员编辑会员信息，不是把订单改给另一个用户，docs/changes/20261018-改归属指编辑会员信息.md）
  - 本条细则 2026-10-18 前的例子：「例：super 把已归属 A 的订单 S2（platform_status=PAID，rebate_status=ESTIMATED）改给 B，原因“A 与 B 为同一人换号，客服已核实”，超管 step-up 确认 → A 的预估分录、A 上级的分佣、平台留存全部红冲，B 生成新快照（B 与 B 上级的等级取 S2 paid_at 时刻），S2 锁定，两个状态都不变。」「并发冲突例：管理员甲打开 S2 详情时 user_id=A、locked=false，提交改派时带 expected_user_id=A、expected_locked=false；提交前另一笔改派已把 S2 改给 C 并锁定 → 重读 user_id=C、locked=true，与期望不符 → 返回 20902（data.resource=order_attribution），后台提示刷新，不做任何修改。」「例：管理员把订单 S3 从 A 改给 B，B 已被封禁 → 被拒，S3 仍归 A，A 的分录不动；改给被冻结的 C → 照常改派，C 的余额增加，但 C 在解冻前不能提现。」（同上，2026-10-18 改写）
  - 其余取代记录仍在 BR-ATTR-20 细则（2026-10-21 拆出时未移动）
  - 本条 2026-11-23 前写法：正文「未归因订单的管理员指派：运营管理员经二次验证即可操作」、影响面「权限点、step-up、expected_user_id/expected_locked」（负责人 2026-11-22 / 2026-11-23 定后台二次验证三档，指派不做二次验证，BR-ID-34，`docs/changes/20261123-后台二次验证三档.md`）
- 来源：BR-ATTR-20 正文 ② 管理员指派一支、「权限」一节、影响面三项与细则七段（2026-10-21 拆出，`docs/changes/20261021-找回指派与审核通过拆编号.md`）；docs/changes/20261001-拍板第二批.md §8 ADD-05；docs/changes/20261005-后台保守规则与适配范围.md §2；docs/changes/20261006-待确认事项整批确认与交由Jev判断.md；docs/changes/20261018-改归属指编辑会员信息.md
- 需同步修改的规划文档：规划/01 F-ORD-14、F-ADM-05；02 §7.3、§8.3；04 §4 `rebate_status` 行、§6.6 `orders/{id}/reassign`、§7 20902、§11.2 `order.assign`；05 F1-07、F1-07e；06「2026-10-05 设计审查待确认」第 5 项；08 BR-ATTR-01、09、12、15，BR-FUND-01 细则（R14 行、O12 行与两处说明）、BR-FUND-10，BR-TEXT-21 细则，13 §13.11 20902 行；10 AC-S2-106；11 §4.2；12 §0 索引、§4.13；design/specs/admin-order-detail.md（已同步 2026-10-21）

本条「取代」各项与细则各段里的「本条」「正文」「本条 ②」「正文 ③」均指拆出前的 BR-ATTR-20（步骤 ①③ 现仍在 BR-ATTR-20，② 的管理员指派一支与「权限」一节现在本条正文）；「见「取代」」指本条细则「取代」（2026-10-21 拆出时保留原文，未改写）。

**例（已归属订单，2026-10-18 起）**：运营要把已归属 A 的订单 S2 改给 B → 后台订单详情不显示该操作；直接调接口返回 20902（data.resource=order_attribution），S2 仍归 A，快照与分录都不变。原例（把已归属订单改给他人并红冲重记）见「取代」。

**后台「改归属」的含义**（负责人 2026-10-18）：后台「改归属」按负责人 2026-10-18 解释为编辑会员信息与人工调账，见 01 F-ADM-04（编辑会员信息：手机号、昵称）/ BR-FUND-24（人工调账，ADMIN_ADJUST）；两者的口径不在本条维护，本次不变。

**并发冲突例**（2026-10-18 改写，原例见「取代」）：管理员甲打开未归因订单 S2 的详情时 user_id 为空、locked=false，提交指派时带 expected_user_id 为空、expected_locked=false；提交前另一笔指派已把 S2 指派给 C 并锁定 → 重读 user_id=C、locked=true，与期望不符 → 返回 20902（data.resource=order_attribution），后台提示刷新，不做任何修改。

**已入账订单改派（BR-FUND-01 R14）**（2026-10-18 起不开放，本段只作记录）：rebate_status 自迁移不变。ESTIMATED/WAITING：作废旧快照、按新 user_id 生成新快照，无分录。CREDITED：同事务先红冲原凭证（uniq_key `{order_key}:{old_uid}:{role}:REASSIGN_REV:{reassign_id}`），再按新快照记账（`{order_key}:{new_uid}:{role}:REASSIGN_CREDIT:{reassign_id}`）。按 C-27 (b) 默认处理，负责人 2026-09-30 确认；负责人 2026-10-18 更正后不开放。

**VOID 且未归因的订单**：管理员指派（R3b）时 rebate_status 保持 VOID，只写 user_id、user_basis、locked=true，不生成快照、无分录；找回不受理 VOID 订单（正文 ③，决-07 A；原写「找回通过或改派」）。按 C-27 (c) 默认处理，负责人 2026-09-30 确认。

**改归属的目标用户**（负责人 2026-10-05 确认「根据建议执行」，docs/changes/20261005-后台保守规则与适配范围.md §2；2026-10-18 起只用于未归因订单的管理员指派）：
- 目标用户的风控状态为封禁（规划/04 §2.5 `risk_state=banned`，BR-ID-31）时拒绝：适用于未归因订单的管理员指派（原写「未归因订单的管理员变更与已归属订单改归属都适用」，后者 2026-10-18 起不提供）；不写订单、不生成快照，写审计（被拒原因）。找回不受本项影响（找回的申请人是本人，封禁用户登不上 App，BR-ID-31）。
- 冻结（`frozen`，含有期限的冻结）的账号可以作为目标：照常写归属、生成快照和分录；之后能否提现仍按 BR-ID-31 与提现冻结规则处理。申诉中（`appealing`）按冻结处理、可以作为目标（代理补全的默认，负责人 2026-10-06 确认，规划/06「2026-10-05 设计审查待确认」第 5 项）。
- 已进入注销（冷静期 cooling 或处理中 processing，BR-ID-27）或已注销的账号不能作为目标，与封禁同一个拒绝码（编排裁定 D10-152，Jev 判断；「处理中」并入是代理补全的默认），在同一次复查里一并读注销状态。
- 判定时点：在本条 ② 的同一事务里读目标用户的风控状态（与订单一起复查），避免提交后、执行前目标被封禁。
- 错误码：20001（`data.fields=[user_id]`，`data.reason` 取 target_banned / target_deleting / target_deleted）；后台界面在选目标用户时即提示「该账号已封禁，不能作为归属对象」。
- 例：管理员把未归因订单 S3 指派给 B，B 已被封禁 → 被拒，S3 仍在未归因池；指派给被冻结的 C → 照常指派，S3 归 C 并生成快照，之后的入账与提现按 BR-CALC-13 与 BR-ID-31 处理。

**已作废或已扣回的已归属订单不得改派**（负责人 2026-10-06 确认，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md；规划/12 §9 O-16。2026-10-18 起被正文「已归属订单不提供改给其他用户」涵盖：已归属订单不论 rebate_status 一律在 ② 拒绝，返回 20902（data.resource=order_attribution，不再是 order）；下列各项只作记录，第 3 项仍有效）：
- 已归属订单（user_id 非空）的 rebate_status 为 VOID 或 CLAWED_BACK 时不能改派：BR-FUND-01 R14 的「从」只有 ESTIMATED、WAITING、CREDITED，这是迁移表外事件，按 BR-FUND-01 的表外事件处理（后台 API 返回 20902，data.resource=order），归属、快照、分录与锁定标记都不变。
- 在 ② 的同一事务里随订单一起重读 rebate_status 判定，避免打开详情后、提交前订单被作废或扣回。后台订单详情对这类订单不显示改派操作，接口仍按上一项拒绝。
- 未归因订单（user_id 为空）为 VOID 时的管理员变更不受本项影响，仍按正文 ③ 与 BR-FUND-01 R3b 只写归属。
- 例：订单 S5 归 A，联盟处罚后 rebate_status=VOID；运营提交把 S5 改给 B → 20902（data.resource=order），S5 仍归 A，没有快照或分录变化。

#### BR-ATTR-32 细则 · 找回审核通过的复查

**已废弃**（负责人 2026-12-18 定不做订单找回，`docs/changes/20261218-不做订单找回改为订单帮助.md`；编号保留、不复用，没有替代条目）。以下仅作历史保留。

- 状态：废弃（原：已确认，随 BR-ATTR-20；2026-10-21 自 BR-ATTR-20 原样拆出，状态不变）
- 默认值：见 BR-ATTR-20 细则「默认值」（2026-10-21 拆出，取值未改）
- 决策人：负责人
- 依赖平台能力：—
- 取代：无新增取代（2026-10-21 自 BR-ATTR-20 原样拆出，内容未改；拆出前的取代记录仍在 BR-ATTR-20 细则）
- 来源：BR-ATTR-20 正文 ② 找回通过一支与细则两例（2026-10-21 拆出，`docs/changes/20261021-找回指派与审核通过拆编号.md`）；00_总览与决策.md §3.2 D14；01_需求规划.md J5
- 需同步修改的规划文档：规划/01 F-ORD-09；05 CT-10、B1-10、F1-07；08 BR-ATTR-30，13 §13.11 20902 行；12 §3.3；design/specs/admin-claims.md、design/references/interaction-patterns.md（已同步 2026-10-21）

**例**：客服通过 U 对 S1 的找回 → 加锁重读，S1 的 user_id 仍为 NULL → user_id 改为 U，user_basis=claim，locked=true；platform_status 仍为 RECEIVED，rebate_status 由 UNATTRIBUTED 直接到 WAITING（R3，settle_period 按原 received_at 取）；该结算周期的月结账单已出账或批次已执行的，随补充批次或下一期账单按 BR-FUND-01 R5 入账（BR-FUND-04 ③⑧）。

**并发例**：客服点“通过”的同时，同步 worker 按参数把 S1 归给了 V。两边争同一把锁：同步先拿到锁 → 写 V；客服事务随后拿到锁，重读到 user_id=V → 子项 rejected(NOT_IN_POOL)，不生成第二份快照。

### 4.3 本主题未决问题

1. 【已定（拍板第二批 TRADE-19）：兜底位不用于转链，只作白名单保留位，落在兜底位的订单按 BR-ATTR-08 ② ③ 判定 buy_type】fallback（兜底）推广位的用途没有定义：04 §2.2 写“不下发给用户”，06 Q-C16 却要求申请兜底位。哪些订单会落在兜底位上（服务端内部物料？场景推广位缺失时的替补？）需要负责人明确。在此之前，BR-ATTR-08 规定 fallback 位不用于转链；万一有订单落在兜底位上，按 sc 参数或 fallback 规则判定 buy_type
2. 【已定（拍板第二批 §8 ADD-01，C-05 结案）】用户注销后的归属：F-ACC-10 把注销用户的绑定置为 blocked，released_at 为空，relation_id 永远被占用。按 BR-ID-20 处理：注销绑定置 blocked(deletion)，注销 done_at 满 180 天后由每日 04:00 任务置 released，并冷却 bind.rebind_cooldown_days（默认 30 天，ADD-01）；冷却结束前付款、带该 relation_id 的订单按 BR-ATTR-07 区间归到墓碑用户、佣金归平台（BR-ID-28），不得被找回认领（找回返回 30204）；冷却结束后同一淘宝账号可被新用户备案
3. 超过找回窗口仍未认领的未归因订单，佣金的会计处理（平台收入确认时点）需要财务确认（2026-12-18 起不做订单找回，00 D14，「超过找回窗口」这个起算点也要一起重定）；BR-FUND 目前没有对应条目。默认：保持 UNATTRIBUTED，联盟回款核销时整笔计平台留存（BR-ATTR-16）
4. 美团（P1，D15）sid 的格式和长度、是否也使用 attr_code，以及 App 归属键（推广位还是 sid 前缀）尚未定义
5. 淘宝订单接口回传的 item_id 与转链时的 item_id 是否同一口径（加密 ID 差异），会影响 BR-ATTR-15 回填的命中率（原也影响 BR-ATTR-18 证据，该条 2026-12-18 已废弃），需要在 09 中实测（2026-10-31 已初测：大淘客订单 item_id 的最后一段与凑狸口径 4/4 一致，大淘客搜索结果要先换口径，见 09 2_TB §2.10；真实订单的回填仍待 CAP-TB-07）
6. 用户从本 App 跳转后，在淘宝内经千问等 AI 助手下单，归因是否保留（06 Q-G4/V8），影响找回驳回原因和跟单率口径
7. 各平台付定金阶段的预售订单是否同步、是否返回定金时间（BR-ATTR-25），如果不返回，预售单的归因时点需要改用其他字段
8. 【已由 C-27 处理：① → BR-FUND-01 R3a；② → R14（2026-10-18 起不开放，BR-ATTR-20）；VOID 且 user_id 为空的找回/改派 → R3b；R3 取值时点随 C-06】BR-FUND-01 的 rebate_status 迁移表缺两项，需在 BR-FUND-01 补齐（本主题按下述结果书写）：① 未归因订单经后续同步按参数归属（user_basis=param）时 UNATTRIBUTED → ESTIMATED / WAITING（R3 只列了 CLAIM_APPROVED、ADMIN_REASSIGN）；② 已归属订单改归属（前稿 O12）的红冲与重记，需要一个 rebate_status 不变的自迁移，承载同事务内的分录变更。另外 BR-FUND-01 R3 写“比例与用户关系取批准时刻”，与 BR-CALC-12（paid_at）不一致，按 C-06 应随之修订
9. 【已由 C-27 (f) 处理：复核确认后由有权限者 step-up 确认（一人可完成，拍板第二批 §8 ADD-05），按 BR-FUND-01 R8（BLACKLIST_CONFIRMED）写 CLAWBACK；与 BR-ID-38 的重复维护已由 C-18 处理（并入 BR-ATTR-26）】已入账（rebate_status=CREDITED）订单命中黑名单（BR-ATTR-26）时是否扣回、按什么流水类型扣回，BR-FUND-01 R8 未列“黑名单”事件；在财务决定前只进人工复核
10. 【已确认：负责人 2026-10-06 按默认 A，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md】活动转链上线前，首页活动位能不能直接放淘宝、京东、拼多多的官方活动页（功能对照 Q-02，2026-10-03）：BR-ATTR-29 按默认 A 写（不放、后台保存时拦截；第三方页容器里去往联盟平台网页域名的导航都不加载，商品页转回本 App 商品详情，其他平台页面拦下并提示）；子框架与新窗口已纳入阻断范围；规则表之外的域名属识别覆盖的限制，靠抽样埋点与样本更新来发现（细则「覆盖限制与待定事项」）；平台的非购买页面现在全部拦下，将来要开白名单才需负责人决定；P1 活动转链各平台可用的接口与权限待核
11. 【已确认：负责人 2026-10-06 按默认 A，docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §4（规划/06「功能对照 Q-03」行）】分享链接能不能在本 App 内直接打开（功能对照 Q-03，2026-10-03）：BR-ATTR-05 细则按默认 A 写（做 LinkLanding 与分享中间页的【在 App 中打开】）

---

## 附：历次变更说明

以下 42 段原先写在本文件开头，2026-12-23 原样移到这里：文字和先后顺序没有改，效力与原先相同。其中有的只记录哪次改了哪里，有的仍在说明正文怎么读（某个叫法怎么理解、哪处正文暂未修改、哪项还待确认），还没有逐段分开；核对某一条有疑问时，先在这里按条目编号查。本附录不再追加：变更经过写进 `docs/changes/` 的变更记录或提交说明，仍然有效的保留、裁定与临时口径写进它管的那一条正文（00 §8）。

2026-10-01 晚负责人补充决定（docs/changes/20261001-拍板第二批.md §8）：ADD-01 用户淘宝授权一次绑定、永久有效，不提供用户自助换绑，绑定只在注销时释放、释放后冷却 30 天，C-05 结案（BR-ATTR-07 改为已确认；后台「重置授权」用于错绑纠正，保留，BR-ID-20）；ADD-02 站长联盟授权到期管理见 BR-ID-24，过期期间不影响已绑定用户的归属记录；ADD-08 过期或失效期间淘宝未绑定用户不能下单、不提供无返利购买，因此不产生可作找回证据的 no_rebate 记录，也没有找回（BR-ID-24、BR-ATTR-18）；ADD-05 已归属订单改归属与黑名单扣回确认由超管或被勾选该权限的账号一人 step-up 完成（BR-ATTR-20 改为已确认）；ADD-06 用户只有一个余额，buy_type 只决定流水类型（REBATE_CREDIT / SHARE_CREDIT），不再映射 SELF / PROMO 账户。本主题中 super 等后台角色名按 ADD-04 读作「超管，或被勾选该操作权限点的后台账号」。

2026-10-03 实现方案调整（docs/changes/20261003-淘宝转链改客户端百川.md；00 §8 第 ① 类）：淘宝链接 API（万能转链按链接转换等）为邀请制、新 App 首版拿不到（09 CAP-TB-06、2_TB §2.5），淘宝改由客户端百川 SDK 按服务端下发的 pid + relation_id 完成淘客转链；京东、拼多多仍在服务端转链。改动只在 BR-ATTR-05（淘宝 open 下发客户端打开指令）与 BR-ATTR-27（淘宝路径矩阵）两处的「2026-10-03」说明；归因身份仍只由服务端构造，订单归属判定（推广位白名单 + relation_id）、自购分享判定、时间窗口、找回证据均不变，条目状态不变。

2026-10-03 功能对照补缺第 2 批（docs/changes/20261003-功能对照补缺.md「第 2 批」；「功能对照 G-xx / Q-xx」是该批缺口清单与待确认题的编号）：BR-ATTR-17 细则补「找回页的填写指引」（G-15），BR-ATTR-29 细则补第三方页容器对非 https 链接、下载与系统浏览器出口的归因原则（G-21；与第 1 批评审后的 BR-ATTR-29 对齐：平台页面一律不加载，系统浏览器出口不对平台页面与推广链接提供）。归属、证据、窗口与次数规则都不变，条目状态不变，没有新增条目。

2026-10-03 功能对照补缺第 3 批（同一变更记录「第 3 批」）：BR-ATTR-21 细则加一句指针——待跟单卡内的通知权限说明行见 BR-ID-13 细则「通知权限的申请时机」（功能对照 G-25）。规则含义与状态不变。

2026-10-01 用语同步（docs/adr/0001-技术栈基线.md §3，规划/11 §9.1；00 §8 第 ① 类）：BR-ATTR-01、BR-ATTR-20、BR-ATTR-22 及 BR-ATTR-22 细则的实现措辞改为中立说法（领域事件写作「与业务写入同一事务入队」，迁移不再点名具体库）；BR-ATTR-22 实现约定补 order_keys.attr_at（ADR-0001 §4.2）。规则含义、取值与状态均不变。

2026-10-03 功能对照补缺第 1 批（docs/changes/20261003-功能对照补缺.md；缺口编号写作「功能对照 G-xx」，待确认题写作「功能对照 Q-xx」，与 规划/10 §6.1 的 G-xx、规划/06 的 Q-xx 不是同一套编号）：新增 BR-ATTR-29「第三方页容器内的平台页面与商品链接」（G-02，待决策，按 Q-02 默认 A 写）；BR-ATTR-05 细则补「App 内打开链接的入口」（G-03，按 Q-03 默认 A 写，open 的归属规则不变）；BR-ATTR-08、BR-ATTR-11 细则各加一句指针。原有条目的状态与归属判定都不变。

2026-10-03 功能对照补缺第 4 批（docs/changes/20261003-功能对照补缺.md「第 4 批」）：BR-ATTR-10 正文加脱敏格式的指针（功能对照 G-61）；BR-ATTR-21 细则「UI 测试」加一句（取消后到达的响应不外跳，G-46）；BR-ATTR-27 淘宝行说明加「百川初始化失败与回跳」（G-50）与 P1 备注（小程序类型与其他平台，G-51、G-53）；BR-ATTR-29 细则新增「桥方法不留没有归因的打开入口」，链接形态表 promo 行同步（G-45）。状态都不变，不新增条目。 第 1 轮评审后（同一变更记录 4.8，按编排会话裁定）：BR-ATTR-10 正文加一句指针（订单检索与分享单投影见 BR-TEXT-02 细则），细则末尾加「P1 备注：整段文案转链与素材库的默认约束」（从 规划/01 F-SHARE-06、规划/07 素材中心行移入）；BR-ATTR-21 正文 ② 加一句、细则加「待跟单卡按实际外跳选」；BR-ATTR-29 细则「桥方法不留没有归因的打开入口」加 `share.open`，链接形态表 promo 行同步。归属判定不变，状态不变，不新增条目。 第 2 轮评审后（同一变更记录 4.9，按编排会话裁定）：BR-ATTR-17 正文 ③④e 与细则新段「本人的分享单按不存在处理」；BR-ATTR-21 正文 ①② 与细则「待跟单卡按实际外跳选」改为按每次打开尝试判断（`links.jump_reported_at` 作废，换成 `link_open_attempts`）；BR-ATTR-29 细则 `share.open` 写明规范化与判定顺序，`ext.openBrowser` 同样先规范化。归属判定不变，状态不变，不新增条目。 第 3 轮评审后（同一变更记录 4.10，按编排会话裁定）：BR-ATTR-17 正文 ③④e 与细则改为所有分享单（不论申请人是不是分享者）都按不存在处理，细则段名改为「分享单按不存在处理」，「30201 文案」改为指向 BR-TEXT-14；BR-ATTR-12 ② 的找回结果由 30204 改为 30201；BR-ATTR-21 正文 ①③、影响面与细则新段「待跟单卡的完成与关闭按尝试」（完成容差 `attr.track_complete_tolerance_sec`，关闭带 `attempt_id`，`links.track_dismissed_at` 作废）。归属判定不变，状态不变，不新增条目。

2026-10-03 资金规则对齐（docs/changes/20261003-资金规则对齐.md，负责人批准）：BR-ATTR-01 写明判定先于写库、P15 同状态不算表外事件、倒退报文整条不落库（决-12 A）；BR-ATTR-01 ⑥ 与 BR-ATTR-20 ③ 随决-07 A 改为找回不受理 VOID 订单。条目状态不变；旧写法登记在各条细则「取代」。

2026-10-04 后台设计稿拍板（docs/changes/20261004-后台设计稿拍板.md）：BR-ATTR-20 细则例子里的改归属原因去掉工单号（客服工单已取消，§2）。后台订单详情另有按状态推导的「已锁定」标记，与本主题的归属锁定（orders.locked，界面叫「归属已锁定」）是两回事，见 BR-FUND-01 细则「订单锁定（展示标记）」（§7）。推广位的后台操作补权限点 union.pid（规划/04 §11，§4），BR-ATTR-02 的要求不变。规则与状态不变。

2026-10-05 分享赚与范围调整（docs/changes/20261005-分享赚与范围调整.md §1，负责人 2026-10-05 确认）：BR-ATTR-10 细则新增「分享页与分享赚入口页」（分享物料由 `POST /v1/shares` 按分享者身份生成；与 `inputs/parse`、`links/convert` 的关系；素材图来源与不留存；实现约束为代理补全的默认，待负责人确认；2026-10-05 已确认）。归属规则与状态不变。

2026-10-05 后台保守规则（docs/changes/20261005-后台保守规则与适配范围.md §2，负责人 2026-10-05 确认「根据建议执行」）：BR-ATTR-20 权限一节与细则补「改归属的目标用户」——封禁账号不能作为改归属的目标用户，冻结账号可以。状态不变，没有新增条目；拒绝时的错误码待契约线定（2026-10-23 已定：20001，`data.reason=target_banned`，旧 #1400）。

2026-10-06 待确认事项整批确认（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md，负责人 2026-10-06「全部按建议走吧 不要限制的太死了」）：BR-ATTR-29 由待决策改为已确认（功能对照 Q-02 按默认 A），正文、细则与两个开关的默认值不变。

2026-10-06 写入 规划/12 §9 已确认的保守默认（同一变更记录 §6.3）：BR-ATTR-20 细则补「已作废或已扣回的已归属订单不得改派」，BR-ATTR-01 正文 ⑥ 的「管理员变更时已为 VOID 或 CLAWED_BACK」限定为未归因订单（12 O-16）；BR-ATTR-05 细则补「别人的分享 link 不可用」（12 L-14）；BR-ATTR-27 淘宝行说明补「按 item_id 打开领不到券时」与「百川拉起失败」，BR-ATTR-14、BR-ATTR-23 细则写明淘宝 open 的 result_code=0 与跟单率分母（12 L-05、L-12）；BR-ATTR-10 细则的功能对照 Q-34、BR-ATTR-05 细则与 §4.3 第 11 项的功能对照 Q-03 改注为已确认。各条状态不变，没有新增条目。

2026-10-06 按 Codex 对抗评审修改（同一变更记录 §10）：BR-ATTR-27 淘宝行说明里「按 item_id 打开领不到券」没有我方推广链接时，不再套用 BR-PRICE-14 的「券失效」，改为单独定义「当前购买路径领不到券」（价格与返利按无券价、确认话术说明这次打开方式领不到券）；BR-ATTR-17 细则补「拼多多订单号去掉连字符再比对」（规划/06 已定的做法）。状态不变，没有新增条目。

2026-10-06 剩余旧标注处理（docs/changes/20261006-待确认事项整批确认与交由Jev判断.md §14；00 §8 第 ① 类同步，原需负责人确认的默认按 规划/11 §7.1 交 Jev 判断）：BR-ATTR-06 京东私域推广位模式下京东分享不可用、入口隐藏，按默认确认；两处 C-27 (a)(b)(c) 引用改注负责人 2026-09-30 已确认。状态不变，没有新增条目与错误码。

2026-10-06 规划/12 §9 同步类不一致清理（`docs/changes/20261006-流程图不一致同步.md`，00 §8 第 ① 类；原需负责人选择的几处按 规划/11 §7.1 交 Jev）：本文件按 12 §9 的同步项修正引用与细则，条目状态不变；交 Jev 选择、待财务确认与撤回的内容见该记录 §2、§3、§6；逐条见该变更记录。

2026-10-18 负责人更正（`docs/changes/20261018-改归属指编辑会员信息.md`，00 §8 第 ② 类，负责人在对话中确认，按 §8 直接回写并注明日期）：拍板第二批 §8 ADD-05 里后台的「改归属」指管理员编辑会员信息（手机号、昵称等，01 F-ADM-04）与人工调整金额（BR-FUND-24 人工调账），不是把已归属的订单改给另一个用户。BR-ATTR-20 去掉「已归属订单改归属」一支，标题改为「找回通过、未归因订单指派与锁定」：找回通过与未归因订单的管理员指派照旧，二者都只对 user_id 为空的订单；已有 user_id 的订单后台不提供改给其他用户，接口返回 20902（data.resource=order_attribution）。BR-ATTR-01 ⑥、BR-ATTR-09、BR-ATTR-12、BR-ATTR-15 中「改派已归属订单」「唯一例外是管理员变更」的写法同步去掉，BR-FUND-01 R14 标为不开放。各条状态不变，没有新增条目与错误码；旧写法登记在各条细则「取代」。

2026-10-19 后台导出与找回审核细则拆编号（`docs/changes/20261019-后台导出与找回审核细则拆编号.md`，00 §8 第 ① 类，只调结构、不改规则）：BR-ATTR-18 正文里后台审核的部分（客服确认、按子订单审核与 claim 汇总、驳回原因码含系统专用 NOT_IN_POOL / ORDER_INVALID、通过加锁、claim.auto_approve_strong 与结果通知）原样拆为新条目 BR-ATTR-30「找回后台审核」（默认假设），细则里的父单审核一例随之移过去；BR-ATTR-18 留证据部分与指针句，状态不变；任何取值未改。

2026-10-21 找回指派与审核通过拆编号（`docs/changes/20261021-找回指派与审核通过拆编号.md`，00 §8 第 ① 类，只调结构、不改规则）：BR-ATTR-20 正文 ② 中管理员指派一支、「权限」一节、影响面三项与细则里管理员指派的七段（连同三项取代记录）原样拆为新条目 BR-ATTR-31「未归因订单的后台指派」；正文 ② 中找回通过一支与细则两例原样拆为新条目 BR-ATTR-32「找回审核通过的复查」；两条状态随 BR-ATTR-20 为已确认。BR-ATTR-20 留事务步骤 ①③、锁定之后、其余取代记录与错误码说明，原处留指针句，标题与状态不变；BR-ATTR-01、09、12、15、30 的引用随之改指新编号；任何取值未改。

2026-10-22 后台推广位接口形状（`docs/changes/20261022-后台风控联盟订单接口形状.md`，00 §8 第 ① 类；CT-24h 契约前置）：BR-ATTR-02 细则新增「后台登记与启停」，为代理补全的默认，按正文已有的迁移路径推出；归属规则、白名单范围与状态都不变，没有新增条目与错误码。

2026-10-22 CT-24h / CT-24n 裁定（编排裁定 D10-152，Jev 判断；`docs/changes/20261022-后台风控联盟订单接口形状.md` §3）：BR-ATTR-02 细则「后台登记与启停」补登记后可改、同场景只一条 active、花卷云确认随启用提交；BR-ATTR-26 细则新增「渠道单导入」（另需 risk.blocklist 与动态码）；BR-ATTR-31 细则「改归属的目标用户」加注销中与已注销拒绝。截图格式与大小、改联盟账号时的 sync_start_at 为代理补全的默认。状态不变，没有新增条目与错误码。

2026-11-08 BR-ATTR-26 补「申诉撤销后的再命中」（编排裁定 D10-1093，Jev 判断，负责人可推翻；docs/changes/20261108-申诉恢复快照与再命中豁免.md）：只豁免这一单、申诉结案前已命中的名单值，名单本身不变。

2026-10-22 couli #176 r2 评审修改（`docs/changes/20261022-后台风控联盟订单接口形状.md` §5，编排裁定 D10-159）：BR-ATTR-02 细则「后台修改与启用的裁定」改为只有 pending 推广位可改各字段，active / retired 不能改、要换先停用再登记新的一条；删去「已发出的链接……不受影响」。归属规则与白名单范围不变，没有新增条目与错误码。

2026-10-22 couli #176 r3 后修改（`docs/changes/20261022-后台风控联盟订单接口形状.md` §6）：BR-ATTR-02 细则「后台修改与启用的裁定」换推广位的顺序改为先登记新的一条并完成花卷云忽略登记，再停用原来那条、随即启用新的。规则不变。

2026-10-23 编排裁定回写（`docs/changes/20261023-d10-writeback.md` §3，编排裁定 D10-176，00 §8 第 ① 类码号登记）：BR-ATTR-02 细则「后台修改与启用的裁定」里「启用第二条被拒绝」的码由「契约线按 §13.11 分配」改为已登记的 30155；推广位版本冲突的 20902 `data.resource=union_pid` 登记在 13 §13.11。规则与状态不变。

2026-10-23 推广位唯一性按联盟账号（编排裁定 D10-231，修正 D10-152 ⑦ 与 D10-221；Jev B 0.88，需负责人 0.19；00 §8 第 ① 类形状裁定更正）：BR-ATTR-02 细则「后台修改与启用的裁定」的「同一 app × platform × pid_scene 只允许一条 active」改为同一 app × platform × union_account_id × pid_scene，换推广位的空档说法改为「该联盟账号该场景」；30155 编号不变，只改触发条件；跨账号按用户绑定账号取推广位的现有做法不变。状态不变。

2026-10-23 转链取哪个联盟账号的推广位（编排裁定 D10-233 ③；00 §8 第 ① 类：照现有实现 B1-19d 登记，代理补全的默认，不改归属判定与白名单）：BR-ATTR-05 细则「open 业务校验的先后」⑦ 补一段——淘宝、拼多多按身份主人在该平台未释放的绑定所属账号取推广位；没有这种绑定时按现有实现取该平台当前 self_buy 推广位所属账号、再没有则取排序第一的联盟账号；京东不按账号筛选。BR-ATTR-02 细则「现有做法不变」一句改为指向 ⑦。状态不变。

2026-10-23 负责人决定 R-12（按实际做法改写；架构评估 R-12，`docs/changes/20261023-R12-转链缓存键.md`，00 §8 第 ② 类，负责人在对话中确认，按 §8 直接回写）：BR-ATTR-05 细则「缓存键」改写为转链缓存的唯一出处并单独标已确认——缓存不替代授权校验、身份由完整归因参数与实际推广位共同确定、归因参数或推广位变化即不命中、后台重置尽力清除、无返利与带归因两种身份互不命中（原 `:nr` 一句并入）；细则头部加「默认假设与已确认的拆分」与「取代」记录；正文「缓存键必须包含快照中的 user_id」与淘宝段「缓存键、≤15 分钟、按 user_id 隔离不变」改为指针。有效期、禁止跨用户与跨场景复用、BR-ID-18 不变；条目状态仍为默认假设，计数不变。

2026-10-23 兜底联盟账号的排序（编排裁定 D10-239 ①，2026-10-23；00 §8 第 ① 类：照 union 线 B1-22l 的实现回写，代理补全的默认，不改归属判定与白名单）：BR-ATTR-05 细则「open 业务校验的先后」⑦ 中「取该平台排序第一的联盟账号」改为按 union_accounts 的 created_at、id 升序，删去「updated_at 是现有实现的排序键、待 union 线评估」一句。状态不变。

2026-11-01 京东付款时点近似（编排裁定 D10-520 ③、D10-529 ②，按 规划/11 §7.3 第 13 项经 Jev 判断后回写、事后报告；00 §8 第 ② 类；`docs/changes/20261101-京东付款时点近似.md`）：BR-ATTR-25 细则新增「京东例外」——京东订单行查询不返回付款时间（09 CAP-JD-07），validCode 24 以下单时刻作付定金时刻，15 待付款照正文不入库、只计数不告警，其余以下单时刻近似付款时刻。条目正文与状态（默认假设）不变，没有新增条目。

2026-11-05 商品详情 v3 审查后（`docs/changes/20261105-商品详情v3定稿.md`；00 §8 第 ① 类同步：不弹 JumpTip 依负责人「不同意进店前提示」（编排转述）；不带 scene、不登记 link、固定 self_buy 推广位与不出待跟单卡是变更记录 §8.2 第 2、3 项的代理默认（第 ② 类），这里只把例外写进通则）：BR-ATTR-08 正文 scene 必填句后加进店例外（不带 scene、不登记 link，服务端固定用 self_buy 推广位）；BR-ATTR-21 正文 JumpTip 句后加进店例外（不弹、不计入已读、不出待跟单卡）。BR-ATTR-14 的 link_logs 不改。同日收尾审查后：BR-ATTR-05 正文「每次转链或出卡都必须登记 link_id」句后同样加进店例外（不带 scene、不登记 link、不写 identity_snapshot，按当前用户 token 注入），影响面补 `shop/open`；BR-ATTR-21 不出待跟单卡的依据改为 §8.2 第 2、3 项推出的代理默认；BR-ATTR-24 默认值与例子补「有返利时出卡、无返利只提示」（BR-PRICE-08、BR-TEXT-15 判定 4），15 §15.2 同步。状态不变，没有新增条目与错误码。

2026-11-23 后台二次验证三档（`docs/changes/20261123-后台二次验证三档.md`，00 §8 第 ② 类，负责人 2026-11-22 拍板、2026-11-23 确认，编排裁定 D10-2583、D10-2760）：BR-ATTR-26（名单新增与停用、渠道单导入、黑名单复核扣回）、BR-ATTR-29（external_page.union_host_block 关闭）、BR-ATTR-31 与 BR-ATTR-20 细则（未归因订单指派）改为不做二次验证，细则「取代」登记旧写法；BR-ATTR-02、BR-ATTR-28（推广位登记、修改、启用、停用）注明 sudo，窗口内不重问。各条状态不变，没有新增条目与错误码。

2026-11-25 拼多多单推广位（`docs/changes/20261125-负责人确认项回写.md` §3；00 §8 第 ② 类：订单归属与资金口径，负责人 2026-11-25 在编排会话里对编排的建议回「都按建议办」，编排裁定 D10-2970 第 6 条；方案依据 couli-runs `PDD-lane/pid-consolidation-plan.md`「A′ 定稿」，编排 D10-2910、D10-2912）：BR-ATTR-08 正文与细则新增「拼多多单推广位」——各 scene 与查询共用同一个 active 推广位，拼多多订单的 buy_type 以服务端转链时登记的 link 为准（lk 找到本 App 的 link，且用户、商品 goods_sign、创建不晚于付款三项都对上才采用，否则 self），回传的 sc 不参与资金判定；BR-ATTR-09 scene_basis 加取值 link；BR-ATTR-06、BR-ATTR-15 写明拼多多转链一律带 lk、不受 attr.click_code.pdd 开关约束。各条状态不变，没有新增条目。

2026-11-26 旁注回写（`docs/changes/20261126-裁定与待并入批量回写.md`；00 §8 第 ① 类，分步上线过渡口径，不改终态）：BR-ATTR-08 细则补四推广位并存期间拼多多订单缺 lk 仍按推广位判的过渡旁注（编排裁定 D10-3278，已事后报负责人、负责人可推翻，规划 2026-11-26 已合并；不改变负责人 2026-11-25 确认的单推广位终态，到实现 ② 切换）。状态不变。

2026-11-28 拼多多共用推广位澄清（00 §8 第 ① 类澄清，编排裁定 D10-3583）：BR-ATTR-08 写清拼多多共用推广位即 active 且 pid_scene='self_buy' 的那一行；不改规则含义与状态。

2026-12-06 App 界面二次改进稿回写（`docs/changes/20261206-App界面二次改进稿回写.md`，00 §8 第 ② 类：负责人 2026-12-04 定）：BR-ATTR-17 细则补「订单页的找回入口一屏只留一个」（X-8）；BR-ATTR-21 细则补没装淘宝时复制淘口令不出 JumpTip（D-20）与找回入口去重的指针；BR-ATTR-27 细则补「进店在未安装与降级时」（X-11）。只改界面上入口与提示怎么出，置顶条件、待跟单卡的判定、找回受理、外跳矩阵与归属规则都不变。状态不变，没有新增条目与错误码。

2026-12-08 App 界面第 3 批回写（`docs/changes/20261208-App界面第3批回写.md`；00 §8 第 ① 类：照第 3 批「链接落地页」画板补登文案键的指针）：BR-ATTR-05 细则「App 内打开链接的入口」与「别人的分享 link 不可用」两处写明 `LinkLanding` 失效空态下面各加一句原因（BR-TEXT-14 表 C `link_landing.invalid_reason.not_found`、`.sharer_auth_invalid`），按钮仍是【去搜索】。open 的归属校验、分享 link 的身份、不弹授权与不给无返利购买都不变；状态不变，没有新增条目与错误码。

2026-12-09 商品卡去掉无返利、下架、失效状态（`docs/changes/20261209-商品卡去掉无返利下架失效状态.md`；00 §8 第 ① 类：跟着负责人 2026-12-09 定的改进稿 D-30「点购买时返利变成 0 正常跳转」同步，规则在 BR-PRICE-13）：BR-ATTR-27 细则「当前购买路径领不到券」的返利一项，无券价下返利为 0 时改为按 BR-PRICE-13：确认后照常外跳（负责人 2026-12-09 定 D-30）；确认弹窗照常出、框里不另说明返利是代理按 D-30「正常跳转」推出的默认，请负责人过目；原写法移入该细则「取代」；同一段「并存」里商品下架先按 off_shelf（30141）不变。外跳矩阵、归属规则与找回证据都不变；状态不变，没有新增条目与错误码。

2026-12-18 不做订单找回，入口改为「订单帮助」（`docs/changes/20261218-不做订单找回改为订单帮助.md`，00 §8 第 ② 类：负责人 2026-12-18、12-19 在对话中确认，2026-12-22 回写）：BR-ATTR-18、19、30、32 改为废弃，编号保留、没有替代条目（已确认 9 → 8，默认假设 17 → 14）；BR-ATTR-17 只留第一段的置顶条件，用来决定「订单帮助」什么时候置顶，其余各段与填写指引停用（细则里「一屏只留一个」和拼多多单号去掉连字符两段照用），状态不变；BR-ATTR-20 的「找回通过」一支停用，管理员指派照旧；BR-ATTR-06、13、16、21、27 加注。各条细则与「取代」原文留作记录。归属算法、未归因池与后台指派都不变。

2026-12-22 生成分享的返回码（`docs/changes/20261222-数据同步注销与退款细则.md`；编排裁定 D10-4358，00 §8 第 ① 类，代理补全的默认，负责人可改；不改归属）：BR-ATTR-05 细则「open 业务校验的先后」⑦ 写明生成分享同此，BR-ATTR-10 细则「生成」一项加两个返回码的指针。各条状态不变，没有新增条目与错误码。

2026-12-23 登记的推广位（`docs/changes/20261223-细则补句.md`；编排裁定 D10-4438、D10-4441，00 §8 第 ① 类，代理补全的默认，负责人可改；不改归属）：BR-ATTR-05 细则「open 业务校验的先后」⑦ 加「登记哪一条」，BR-ATTR-14 细则加「pid 记哪一个」。各条状态不变，没有新增条目与错误码。

2026-12-23 登记推广位的补充（`docs/changes/20261223-登记推广位补充.md`；编排裁定 D10-4523，00 §8 第 ① 类，代理补全的默认，负责人可改；不改归属）：BR-ATTR-05 细则「open 业务校验的先后」⑦ 加「登记时怎么选、对不上怎么办」；BR-ATTR-14 细则「pid 记哪一个」改为失败一律记快照，并补无返利购买的 pid 与 pid_scene。另据编排裁定 D10-4515，BR-ATTR-10 细则「生成」补拼多多绑定停用与站长授权失效同时成立时的先后。各条状态不变，没有新增条目与错误码。
