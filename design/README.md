# 凑狸 · 品牌与设计素材

品牌设计待办（规划/06 §E Q-E1–Q-E6）的素材位置。项目统一入口是根目录 [brand.config.json](../brand.config.json)，使用与修改流程见 [品牌接入](../docs/brand-integration.md)。素材继续在本目录维护，不在根目录复制第二套 Logo 或配色。

2026-10-01：第二版 Logo、语义配色和设计令牌已作为项目当前采用基线，视觉方案沿用已有修订。先看 [品牌概览](brand/brand-overview.png) 与 [可点击展示页](brand/index.html)，再看 [Logo 使用规范](logo/README.md)、[配色](colors/colors.md)及[五个 App 参考](references/README.md)。当前展示页通过根配置生成的 CSS / JS 消费品牌；三端工程已创建，令牌与 App 图标都已接入（代码已合并，2026-12-22 核对），不代替真机验收。

2026-11-07：新增 [ui-rules/](ui-rules/README.md)（界面与交互规则：总则 + iOS / Android / 鸿蒙细则；组件先行流程与 UI 完成定义），清单第 17 项。

2026-11-07（00 D37）：三端功能一致、界面不求一致——画板是信息结构与品牌参照，不是三端像素标准；系统已有的控件（标签栏、导航栏、弹窗、底部弹层等）各端用平台原生组件，iOS 底栏为系统标签栏（iOS 26 起 Liquid Glass 悬浮样式）。

令牌数值唯一维护于 [design-tokens.json](tokens/design-tokens.json)；[variables.css](tokens/variables.css) 与 [brand-config.js](brand/brand-config.js) 由根目录 `python3 scripts/sync-brand.py` 生成，`python3 scripts/sync-brand.py --check` 只读检查生成物漂移。H5 基础控件样式源为 [foundations.css](tokens/foundations.css)，同步时追加进生成 CSS。不要手改生成文件。

展示页可直接在浏览器打开；需要本地 HTTP 预览时，在仓库根目录运行 `python3 -m http.server 8765 --bind 127.0.0.1 --directory design`，访问 `http://127.0.0.1:8765/brand/index.html`。页面无外部脚本或字体依赖，示例数据不会调用商品、AI、支付服务；官方参考链接由点击打开。

**所有素材都不得包含淘宝、天猫、京东、拼多多、美团等平台的商标或近似元素**（规划/01 F-PRIV-08）；平台来源小图标只能放在 `icons/platform/`，并按联盟商标使用规范使用（06 Q-F8）；界面可以使用 `icons/platform/` 里的官方平台标识作来源、授权、支付与分享去向标识（2026-10-05，负责人统一准备）。

本仓库公开，放进来的文件任何人都能看到。未公开的方案、商标申请材料、合同等不要放这里。单个文件不超过 100 MB（GitHub 限制）。

## 清单

| # | 事项 | 放哪里 | 截止 | 状态 |
| --- | --- | --- | --- | --- |
| 1 | 英文名、Slogan | `brand/name.md` | 尽快 | 中文名「凑狸」、英文名 Couli 已定（2026-10-06）；Slogan 待填 |
| 2 | 商标查询与注册 | 不放仓库（只在 `brand/name.md` 记录注册号与类别） | 建议现在 | 待办 |
| 3 | Logo 源文件 | `logo/source/` | W1（10-11） | 第二版作为当前基线：图形、横版、竖版、单色、反白 SVG；对应 PNG 在 `logo/export/`，根配置统一引用 |
| 4 | App 图标 | `app-icon/` | W1（10-11） | 1024 SVG/PNG 与分层源已交付；三端工程资源已接入（BRAND-01，2026-10-19：rebate-ios d0ca07c、rebate-android cd38146 + fdd8265、rebate-harmony c8a30ec，模拟器主屏已核对）；`.icon` 与真机验收待后续 |
| 5 | 启动页 | `splash/` | W1（10-11） | 待办 |
| 6 | 品牌主色、辅色、功能色 | `colors/colors.md` | **10-06** | 第二版作为当前基线；数值唯一源在 `tokens/design-tokens.json`，此文档维护语义与对比度记录 |
| 7 | 参考 App UI/UX 3–5 个 | `references/` | **10-06** | 已交付 5 个官方参考及实看画面记录；包含一淘、返利网，详见参考证据索引 |
| 8 | 设计令牌 | `tokens/` | 10-07 | 当前基线 JSON 已接入本仓库展示页；CSS / 浏览器配置可生成与查漂移，三端、H5 与后台都已按[品牌接入](../docs/brand-integration.md)接入（代码已合并，未真机验收；锁定的令牌版本以各仓为准） |
| 9 | 7 个关键页确认 | `wireframes/`（原安排：代理出线框，你确认） | — | 2026-10-04 起不再逐页确认线框，页面改在高保真稿上确认，见第 15 项与[变更记录](../docs/changes/20261005-出图范围补登.md)；7 页线框已出稿，在本机分支 `design/key-page-wireframes`（未合并，远端没有），只作高保真稿的内容来源 |
| 10 | Tab 与金刚区图标 | `icons/tab/`、`icons/grid/` | 随第 15 项 | 待办 |
| 11 | 平台标识素材（来源、授权、支付 / 收款、分享去向） | `icons/platform/`（要求见该目录 README） | W1 | 部分已交付（2026-10-19：淘宝、京东、拼多多与 6 个后续平台的官方图入库，天猫、微信、微信支付、支付宝、企业微信待提供；2026-10-05 起负责人统一准备，规划/06 Q-E7、Q-F8；2026-10-06 改为本目录作内置兜底、上线后在后台替换，BR-TEXT-24） |
| 12 | 空态、错误态插画 | `illustrations/` | W3（10-25） | 待办 |
| 13 | 分享海报、邀请海报 | `posters/` | W3（10-25） | 待办：`posters/` 出图；画板 2026-10-21 已定稿（`PosterShare-v2`、`PosterInvite-v2`） |
| 14 | 商店上架素材 | `store/` | W7 提审前（11-22） | 待办 |
| 15 | 定稿的高保真稿 | App 与 H5 页面放 `hifi/`，**关键页定稿稿含深色版**（规划/00 D35，2026-10-18：登录 4 张先出；首页、详情、订单、钱包、我的在各自定稿批次加深色版；其余页面由实现按令牌推导、评审抽查深色截图）；管理后台稿入库前先逐张核对样例数据与风控规则标识，核对前不放进本公开仓库（代理默认，你可以改） | 随各页定稿 | 部分已交付：管理后台第 1 批（工作台、一框搜、用户查询与详情、订单查询与详情、找回审核）负责人 2026-10-18 定稿「全部按推荐」，画板清单与 sha256 见下方「管理后台第 1 批定稿」；管理后台第 2 批（财务：提现审核与打款、月结账单与对账差错、调账与核销、余额流水与导出、资金看板）负责人 2026-10-18 定稿「全部按推荐」，画板清单与 sha256 见下方「管理后台第 2 批定稿」，规格 `specs/admin-{withdrawals,withdrawal-detail,payouts,settle-bills,recon,adjustments,ledger,fund-dashboard}.md`（2026-10-18）；两批规格都在 `specs/admin-*.md`，画板文件本身留在本机运行目录不入库；App 内高保真第 1 批（2026-10-21 负责人定稿，以 v1.1 为准；购物路径：首页与剪贴板识别、搜索、AI 找货、商品详情、去购买、分享、链接落地页、热销榜，108 张含深色 13 张），画板清单与 sha256 见下方「App 内高保真第 1 批定稿」，规格 `specs/app-*.md` 11 份（2026-10-21）；App 内高保真第 2 批（2026-10-21 负责人定稿；钱：钱包与流水、订单、找回、提现、AI 订单进度，含 15 张深色稿），画板清单与 sha256 见下方「App 内高保真第 2 批定稿」，规格 `specs/app-*.md` 14 份（2026-10-21）；App 内高保真第 3 批（「我的」与其他：我的、邀请、收藏与消息、设置与账号、注销与账号受限、隐私与协议、帮助与客服、基本模式与更新、容器、AI 页面引导，168 张含深色 29 张）负责人 2026-10-21 定稿「全部定稿吧 先开发 后面在微调」，画板清单与 sha256 见下方「App 内高保真第 3 批定稿」，规格 `specs/app-*.md` 26 份（2026-10-21）；后台消息模板页（渠道开关与短信登记，9 张）负责人 2026-10-24 定稿「设计稿 没问题」，画板清单与 sha256 见下方「后台消息模板页定稿（2026-10-24）」，规格 `specs/admin-notify-templates.md`（2026-10-24）；商品详情 v3（负责人 2026-11-04～11-05 逐轮给意见（r2–r13），按 r13 为最后一轮回写，6 张，取代第 1 批的商品详情 5 张），画板清单与 sha256 见下方「商品详情 v3 定稿（2026-11-05）」，规格 `specs/app-product-detail.md` 重写（2026-11-05）；App / H5 其余页面以各批定稿登记为准，未登记的草稿在 claude.ai 画布与本机运行目录，未入库。稿件版本以页面规格里记的文件名与 sha256 为准 |
| 16 | 页面规格（一页一份，给实现者照做） | `specs/` | 各页定稿后 | 进行中：已有 70 份（含 2026-11-27 的后台协议页 [admin-agreements.md](specs/admin-agreements.md)）——首份 [specs/admins.md](specs/admins.md)（F1-06i 后台账号列表，2026-10-10，规划/11 §2.6）、管理后台第 1 批 7 份 `specs/admin-{dashboard,search,users,user-detail,orders,order-detail,claims}.md`（2026-10-18）与第 2 批 8 份 `specs/admin-{withdrawals,withdrawal-detail,payouts,settle-bills,recon,adjustments,ledger,fund-dashboard}.md`（2026-10-18）、后台消息模板页 1 份 [specs/admin-notify-templates.md](specs/admin-notify-templates.md)（2026-10-24）、后台客服代办三对话框 1 份 [specs/admin-user-assist.md](specs/admin-user-assist.md)（2026-11-01）；App 内高保真第 2 批 14 份 `specs/app-{wallet,ledger,earnings,order-list,order-detail,appeal-order,find-order,withdraw,withdraw-reverify,withdraw-records,real-name,payout-account,labor-agreement,agent-chat-orders}.md`（2026-10-21）、第 3 批 26 份 `specs/app-*.md`（2026-10-21，清单见下方「App 内高保真第 3 批定稿」）、第 1 批 11 份 `specs/app-{home,search,agent-chat,product-detail,auth-sheet,jump-tip,product-buy,product-share,share-hub,link-landing,hot-rank-list}.md`（2026-10-21）；模板 [page-spec.md](../docs/templates/page-spec.md)；全部规格都已按这份模板写，试行结论还没写（规划/11 §2.6） |
| 17 | 界面与交互规则（原生组件对照、交互手感、页面质感、组件先行流程、UI 完成定义） | `ui-rules/`（[总则](ui-rules/README.md)、[iOS](ui-rules/ios.md)、[Android](ui-rules/android.md)、[鸿蒙](ui-rules/harmony.md)） | 2026-11-07 | 已交付（00 D37；以后 UI 改动先读总则与本端细则） |

完成一项后，把「状态」改为「已交付」，或者直接告诉 Claude。

**画板哈希（2026-12-02 同步）。** 负责人 2026-11-25 选定的近中性页面底（令牌 v0.5.3，[变更记录](../docs/changes/20261125-App页面底改近中性.md)）已应用到全部定稿画板：本机运行目录 `couli-runs/design-hifi/` 用 `fix-v053-colors.py` 把页面底、次要分组底、占位与禁用底、装饰分隔线换成现值，深色画板里取深色值 `#F2EEE6` 的正文、价格与激活描边不变；画板的布局、文字与状态都没有改动。下列各节与 `specs/` 里登记的 sha256 已同步为换色后的值（547 条完整值、规格里 578 处前 12 位）；每张画板换色前后的对照在 `couli-runs/design-hifi/v053-sha-map.json`，换色前原件在 `couli-runs/design-hifi/_backup-before-v053-20261202/`。历史变更记录里引用的旧值保持原样。

## 管理后台第 1 批定稿（2026-10-18）

负责人 2026-10-18 21:3x 定稿：「第 1 批定稿，全部按推荐」。第 1 批 = 管理后台每天用的 7 页：工作台 / 待办中心、顶栏一框搜、用户查询、用户详情、订单查询、订单详情、找回审核。三条按推荐的决定（工作台「未关闭告警」卡本期不做、位置保留；一框搜无命中不区分「没有」与「没权限」；找回通过后归属锁定、误判只能驳回让用户重提）的落点见 [变更记录](../docs/changes/20261018-后台第1批定稿.md)。2026-12-18 起不做订单找回（00 D14，[变更记录](../docs/changes/20261218-不做订单找回改为订单帮助.md)）：下表「找回审核」3 张与用户详情的 AdmUserDetailClaims 不再照它开发，留作历史。

- 规格：[admin-dashboard.md](specs/admin-dashboard.md)、[admin-search.md](specs/admin-search.md)、[admin-users.md](specs/admin-users.md)、[admin-user-detail.md](specs/admin-user-detail.md)、[admin-orders.md](specs/admin-orders.md)、[admin-order-detail.md](specs/admin-order-detail.md)、[admin-claims.md](specs/admin-claims.md)。
- 定稿后的改动（F1-08ci #1207 已合并）：工作台待办按先做什么排、0 件的排最后并变淡，各列表返回时筛选、页码和滚动位置原样（这两条负责人 2026-12-16 定）；工作台卡上不印权限点编码，说明卡改成大白话。与画板不同的，以规格和 03 §9.2 为准。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`，1 倍 PNG 在 `couli-runs/design-hifi/review-admin/png/`；Codex 对抗审查 3 轮的记录在 `couli-runs/design-hifi/review-admin/review-log.md`。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准。
- 入库前核对（2026-10-18，逐张，共 51 张）：样例数据不含真实手机号、证件号与真实个人信息（手机号、身份证只以脱敏样式出现）；风控规则编号、处置与阈值为样例（规格里已标）；平台只以文字标识来源，无平台商标图形。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 工作台 | AdmDashboard.dc.html | `5ac285f8fdee298239d43643958cafed569776b5ff18f616fda9ee14fcb4d140` |
| 工作台 | AdmDashboardFinance.dc.html | `db681d49dbacf9bc268a6b0576eac799925982aadfa0ede5ea4fdac36aa4ab34` |
| 工作台 | AdmDashboardStates.dc.html | `f305c09de6ef5d0283a53408c562cb4199c0ca32a1243ae3c4df6a789e834818` |
| 工作台 | AdmAdaptDashboard1280.dc.html | `d29c2b1734917947ec066c7be3535f791dfdf0b804f2de7fdb827a5742726f5f` |
| 工作台 | AdmHomeNoPerm.dc.html | `eb3074ef53e3831589ce96067e1a9cad7a060ef9ebb501e5735616e1448bc032` |
| 一框搜 | AdmSearchMulti.dc.html | `2f964b76160241708106ceeb0ea13e5d31b847c04c9df9516af2db0e699c9330` |
| 一框搜 | AdmSearchNoHit.dc.html | `79a4d337c8173df3b3bb20969572ae111e824fed347b606cfcb4f86b45eced2a` |
| 用户查询 | AdmUsers.dc.html | `3bd36e599aec2d56c7c79539b2cb276855a23005a2465f8c5cbfa07d12482464` |
| 用户查询 | AdmUsersStates.dc.html | `9451306f33d4203f2a5027832e31c085650e79e5f5dc9b046bf28542763c38b4` |
| 用户详情 | AdmUserDetail.dc.html | `9edaafbf53de25d25b23c818b01ee00803e894b2cc46f7931941952e66632313` |
| 用户详情 | AdmUserDetailFunds.dc.html | `a72b6fac4adf8586fd91a3e769e18ea34a29f298ed67af2891fbb6c259c0c158` |
| 用户详情 | AdmUserDetailOrders.dc.html | `d5e89652cdc3b5e37b360e646b120421feb8bbc1e3ddcc7fe33bdc0a1500d5ad` |
| 用户详情 | AdmUserDetailClaims.dc.html | `fde6951e207940c56f8a4068c88399d12944d23737f7049848b46191566b21ed` |
| 用户详情 | AdmUserDetailWithdrawals.dc.html | `f70467f2556330d232e2cab47742376fc7e19019d08fe18b822ea9685429b9f9` |
| 用户详情 | AdmUserDetailWithdrawalsList.dc.html | `5a6004982698a086776aea0a1fbbbba05697f3606a585c735138ea3d40b00e9b` |
| 用户详情 | AdmUserDetailTabStates.dc.html | `6b5efc1bc7b54334539ed1ab24d036b31f9cab3bc632d32691bfa069251f99e1` |
| 用户详情 | AdmUserDetailRisk.dc.html | `aceaa8f09efc51e4fbe4b2eeba51795b2dc1afc884a25f961d34bcef054fec7c` |
| 用户详情 | AdmUserDetailNoPerm.dc.html | `a98e98ea4642b6729f4902cd73a192b395910794d5b8a390bb46377b2f1cd01e` |
| 用户详情 | AdmUserDetailDeleting.dc.html | `40c95a087965de9d9de5b433249352adb095abf3473c1181201b12a7fd4219c6` |
| 用户详情 | AdmUserDetailDeleted.dc.html | `44ff3d591c2ae7804f7ea2c9387df4720e4833a7818aefb8b54dd66d97836b2b` |
| 用户详情 | AdmUserLevelChange.dc.html | `25f3d9e85add4966c3face8f2001ad0594cc67f956f8dbe0dd5305a3294f48e9` |
| 用户详情 | AdmUserInviterChange.dc.html | `a08a8e0fc0afbd6097cec80dfe1623f11f8e32a960f3c44937e6b02877b5b486` |
| 用户详情 | AdmUserInviterChangeOk.dc.html | `d11959658e0f860ec47b59336af01ed18f58cd7d7e80d24739b5f689d26bb3bd` |
| 用户详情 | AdmUserInvitees.dc.html | `2b26c632123f371b9390baf064619cfc046aa781dd4afe789cba9e38a2daffd0` |
| 用户详情 | AdmUserBalanceAdjust.dc.html | `5934367b5692d09edb856b2d2862f5c337a9578117e4798a91ca6fbd51831700` |
| 用户详情 | AdmUserUnionReset.dc.html | `b9024d6d5d8455d7288f3b5d2320aa854dd6d997cb57eae5da2c8ca257967f6b` |
| 用户详情 | AdmUserUnionDisable.dc.html | `df9a420a2c139da44840b623aa9cfd0ff349d0ff52710ab6382a2738a6a1adbb` |
| 用户详情 | AdmUserFreeze.dc.html | `b6d90526c83d0e6f1c0cc4a5b25f3c1b23495fa99d62613da106ae4aae954641` |
| 用户详情 | AdmUserUnfreeze.dc.html | `ac95f7172e1fe20df365d18536f464d548c982a417979e073ebb28cbd70c406b` |
| 用户详情（旧入口稿，2026-11-01 被 AdmUserRealname* 取代，留作历史） | AdmUserRealnameFix.dc.html | `2ff7a14f7aeae7ba974491577a33601a086696176471d40744cf15684af049b8` |
| 用户详情 | AdmUserEdit.dc.html | `94d6b757449993c6524acc82e93bc2c1aaa1325a1cf88eab785e9d4e3ce56e0f` |
| 用户详情（旧入口稿，2026-11-01 被 AdmUserDataExport* 请求抽屉取代，留作历史） | AdmUserDataExport.dc.html | `3daf610040fcf72e2fb5ac1ed16a136dbda8e38fda0c277740e2e7d90eae025b` |
| 订单查询 | AdmOrders.dc.html | `9bdc21f018eb171b9ecb06ee95b90edd477a68ff6115a104d2313f5a4ecc3d0d` |
| 订单查询 | AdmOrdersStates.dc.html | `c5c5fb4eaea2fcc4b1cddd55e67afe1de9939aec69dbb57e60e06311df00b19d` |
| 订单查询 | AdmAdaptOrdersWideTable.dc.html | `c7b889caa117f3297a7c7c433b934e2a2c343ee50f71e285b4b79a0204217a90` |
| 订单查询 | AdmOrderSync.dc.html | `f41d73a9041d25f36ab29265517a575df23b713a0f8e7096cb4c4a3e05658a60` |
| 订单查询 | AdmOrderSyncRecords.dc.html | `110a832423e0ac671f08a67921f934e6b6ef14feaa14d023c7fe79cc373f43da` |
| 订单查询 | AdmRightsImport.dc.html | `baf46715ca096c113d84092eac2ac1ccd6efaa9ff7c8b04f04bfced6a586cf4b` |
| 订单详情 | AdmOrderDetail.dc.html | `96ab05af89a0c5e30756f2de456e35513205ab1abe32ffdd63df4962e72861bf` |
| 订单详情 | AdmOrderActionStates.dc.html | `ddad5586e8f882fd24d94065246220cfa37ee87da37769c08741fc4ced5bc592` |
| 订单详情 | AdmOrderSettleHold.dc.html | `ad94dba09e41c48b81840139e74d44820511c43fac0d7ae9dce4ed91992f4d96` |
| 订单详情 | AdmOrderSettleHoldDone.dc.html | `66119ad2b0646e45280b03cf4efd45628fb030da86cab0f77b17c33dfc99815d` |
| 订单详情 | AdmOrderSettleResume.dc.html | `5ae823de783db78a5d529c64f17c08de9377a4a1145ef5e615f9a9cdf62dc9f3` |
| 订单详情 | AdmOrderAssignUnattributed.dc.html | `96459f06f7d88672efaed183bd1d9c1d028b5ec6ee6ba37673ffaa7f1d87ab0e` |
| 订单详情 | AdmOrderAssignUnattributedConfirm.dc.html | `a10ae40dbced1e9a82228dfad41619f5e07251ef6e711192b0a212e3e5314e9e` |
| 订单详情 | AdmOrderAssignUnattributedConfirmReceived.dc.html | `6c6cf9f0583d51737544997d01c3c995c0fbd5f366708b6efc72fcf61217603d` |
| 订单详情 | AdmOrderAssignUnattributedDone.dc.html | `327626da0bc1dac57beaf4f441551a792c0c0a959aaf64d88c67da13a28bb42a` |
| 订单详情 | AdmAdaptOrderDetail1280.dc.html | `128088c3038ddbcc2d7b16f78d2a492df46ee7d805eef06f93b9a7323d5b941d` |
| 找回审核 | AdmClaims.dc.html | `fad2d12b6f12571ce514456303f8a4425150c283d0f2effb4f42adba4a8dd0d0` |
| 找回审核 | AdmClaimsStates.dc.html | `4a623149f9ea8c6a681f9235829f84cbe943a16409a91c5aa69ea260b7af307a` |
| 找回审核 | AdmClaimReview.dc.html | `1976f20173436d2d6294cbf3ef4ca5d28f96211ffce03d94c2d8e9b103f33efa` |

## 管理后台第 2 批定稿（2026-10-18）

负责人 2026-10-18 22:1x 定稿：「第 2 批定稿，全部按推荐」。第 2 批 = 管理后台财务页：提现审核与打款（列表、详情、驳回、补录、批量手动、自动到账判定与设置、打款队列、打款记录、余额录入）、月结账单与对账差错、人工调账与核销、余额流水与导出、资金看板。三条按推荐的决定（自动到账总开关只在紧急开关页改、需 `switch.all`；调账一步提交、待批列表只留系统预填单；打款延迟不另加主动通知、维持 BR-WDR-26）的落点见 [变更记录](../docs/changes/20261018-后台第2批定稿.md)。

- 规格：[admin-withdrawals.md](specs/admin-withdrawals.md)、[admin-withdrawal-detail.md](specs/admin-withdrawal-detail.md)、[admin-payouts.md](specs/admin-payouts.md)、[admin-settle-bills.md](specs/admin-settle-bills.md)、[admin-recon.md](specs/admin-recon.md)、[admin-adjustments.md](specs/admin-adjustments.md)、[admin-ledger.md](specs/admin-ledger.md)、[admin-fund-dashboard.md](specs/admin-fund-dashboard.md)。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`，1 倍 PNG 在 `couli-runs/design-hifi/review-admin/png/`，总览 `review-admin/overview-2a-finance.png`、`overview-2b-finance.png`；Codex 对抗审查记录在 `review-admin/review-log.md`。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准。用户详情【调整余额】抽屉 AdmUserBalanceAdjust.dc.html 已在第 1 批登记，本批只引用。
- 入库前核对（2026-10-18，逐张，共 45 张）：样例数据不含真实手机号、证件号与真实个人信息（手机号、收款账号、卡号、姓名只以脱敏样式出现，微信收款标识不显示）；自动到账阈值、水位比例与时效、核销阈值、支付宝 / 微信响应码与状态值为样例或占位（规格里已标）；平台只以文字标识来源，无平台商标图形。
- 画板与规划不一致、实现以规划为准的项（提现状态名与差错单类型名按 BR-TEXT-25、调账单「待批」应为「待批准」且人工发起的【保存待批】【撤回】不实现、按钮上的动态码 / 短信标记是旧档位（2026-11-23 起以 BR-ID-34 三档为准）、受阻原因筛选与一键组批未画、结算明细上传页本期不做）已逐条写在各规格第 7 节；画板改名另立一轮。
- 定稿后的改动（F1-08ci #1207 及其后各单已合并）：返回列表保持原样、提现审核在窗口内不重复要动态码（这两条负责人 2026-12-16 定）；差错单与月结账单的写操作结果未知时提示并重读、不说成失败（F1-08co #1234、F1-08cp #1236）；新建调账结果未知后，先看过调账单列表才给空白表单（F1-08cq #1238、F1-08cr #1240）。与画板不同的，以各规格和 03 §9.2 为准。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 提现审核 | AdmWithdrawList.dc.html | `2b326dedc37a059b0624a1855af9f31a15e04a9986afcfb21fe8eb920fb0724e` |
| 提现审核 | AdmWithdrawListFilterDraft.dc.html | `39a5ae2fe5934fc5ee13b1f3b0c762f6ba3182bdeac4ea3c5847ae3f584320e3` |
| 提现审核 | AdmWithdrawListFilterApplied.dc.html | `bf239451d85b486df24a12bac671506bbf0e09802b5049da15869c68b034c22a` |
| 提现审核 | AdmWithdrawBatchApprove.dc.html | `0449ce4d809dc3bfeac2d1e2ef247f4dd07ea204ef8bfffb7cebfcc261ab1752` |
| 提现审核 | AdmWithdrawManualBatch.dc.html | `6ee4e6cf34a675d9cd8d2641479b618dcc247232a49cd833f9592bb321b51ecb` |
| 提现审核 | AdmWithdrawAutoSettings.dc.html | `09074dd1194dc6a2d654e2ac93db7b3244e04ec91e71a985f1d194665a9096d4` |
| 提现审核 | AdmAdaptWithdrawList1280.dc.html | `5adb095959141385096a5688b424e03619a55364db389104ea6e639964b16135` |
| 提现审核 | AdmAdaptWithdrawList720.dc.html | `ffddb67afc0945576950c84610daacfe2d1d20045a4dc06c2fce456b81e1fb9b` |
| 提现单详情 | AdmWithdrawDetail.dc.html | `0a2d69796a5917d0e662a2ad0a55dd74260a1095f386ce7625bcb14544867dc4` |
| 提现单详情 | AdmWithdrawReject.dc.html | `85387268a71f02665bc7f5da0790bca52f77491e579e746aad13709a6556859b` |
| 提现单详情 | AdmWithdrawAutoDecision.dc.html | `1d4ab9106fd4222fb9ab2a8a95fe6750a28a3a0b4745be178334ca8f0b9d597e` |
| 提现单详情 | AdmWithdrawManualEntry.dc.html | `381fde2a6b708d0cb7df435ba3202b3b15ea847415d80a7cfd50899d320c177f` |
| 提现单详情 | AdmWithdrawDetailWechat.dc.html | `160b4da3fe73fd26f35c992fefd575606f314f1e4505ce52b8de0f2e4f9f5928` |
| 打款队列与记录 | AdmPayoutQueue.dc.html | `0c8a8ab97afc650a5cb2fea043d946fb05c2e345d02bfeeae31b4eefbb01177b` |
| 打款队列与记录 | AdmPayoutQueuePaused.dc.html | `8c4da5bb063121eedb248289e868f477f2c821d788cbb740f2476daf5bb2f511` |
| 打款队列与记录 | AdmPayoutExecuteConfirm.dc.html | `9e3ad851bf6df1fbe8fd27be13941fcb5c3d35860fa03d73ff225707657b94e7` |
| 打款队列与记录 | AdmPayoutExecuteDone.dc.html | `7addd07a104b1106aca58cba4a9fd61fda0b1bf9e169e981dc7b00d4b6065910` |
| 打款队列与记录 | AdmPayoutUnknown.dc.html | `f95069270f35bc09e2f080b558ac9e23582c6a66b182fd285d9448eb0747b8c0` |
| 打款队列与记录 | AdmPayoutAttempts.dc.html | `1101217e2cf935a2adf81bab5c5d3587fdd60a5755164a74b2b8cd4df56c66c1` |
| 打款队列与记录 | AdmPayoutBalanceEntry.dc.html | `f5fa1c5e41d134735d668716c240bfe2845b1932638ba8bcac9e7fa9f25c54ab` |
| 打款队列与记录 | AdmPayoutBalanceEntryInvalid.dc.html | `4fff3f2dad4f71871cbd7db7399fb980602e1b079b5201c4f66c5c6b8c08f1a7` |
| 月结账单 | AdmSettleBills.dc.html | `bd2dd6fa5defab300ad5bc56ec178d2b6d6b3155328f58c50ce4e4c318d5bac2` |
| 月结账单 | AdmSettleBillDetail.dc.html | `c766301d6bf36ee6b2d8e1202dfde323cc38b73c99eced689a7eaf3ed4045a66` |
| 月结账单 | AdmSettleBillConfirm.dc.html | `dfebec713b0d1cc3523b0634fb9828f852d87d54323708e272fea42270d6f77f` |
| 月结账单 | AdmSettleBillRunning.dc.html | `a4d5fb91ef65bb8bb2cdef9ccdc033010e2b569a34bd97a153237d29c97fcf72` |
| 月结账单 | AdmSettleSupplementLaunch.dc.html | `8731cb75bdeeb70747c1f8b87793d153eb2598c5b8d95a3ac66888d430b230fb` |
| 月结账单 | AdmSettleSupplementCreated.dc.html | `7844c37629af059d5125df2dd05240dd3568123941d20798e7b24bf7aabc3f33` |
| 月结账单 | AdmSettleSupplementEmpty.dc.html | `6d39a05b89460d4bc3f165441b6d8eb90144e3deb3e27b9c4fc6414a51d90153` |
| 月结账单 | AdmSettleStatementUpload.dc.html | `331dd97d20d088ee8664d7f8b8690006c6e984b17793a4201918ae9e02120e4c` |
| 月结账单 | AdmSettleStatementUploadReady.dc.html | `b53fdb9a9337a8184e9c31999c2786ae129cb8682cff786243aa9f44c3eb691b` |
| 月结账单 | AdmSettleStatementUploaded.dc.html | `48a1982226905843fedd4ea26c381b1762413d1546aabd6a8df802f73c712339` |
| 对账与差错 | AdmRecon.dc.html | `5fdb05b941a37dfb3dcf563725eb3139e0652b13d0c5fd2af4db2afe30b5324f` |
| 对账与差错 | AdmReconDiffsList.dc.html | `9af5226f9dedbe7cfe0d0116309946c9ec6c17735f096db8edcf225c71e68bee` |
| 对账与差错 | AdmReconDiffs.dc.html | `3ef0783a0a840a2bbafe78a1e851f81cbb6feae6143e31c3b0350420388929de` |
| 调账与核销 | AdmAdjust.dc.html | `715d8f96a074d28c531c82062f27ec18a0c0e3e9fd499dd79cf9b747015739f9` |
| 调账与核销 | AdmAdjustApprove.dc.html | `55134c66b4c2195937bf9bb3028820116752b67b67ead195a16e46d4f9491ba2` |
| 调账与核销 | AdmAdjustReverse.dc.html | `cb32872317f7bfc83a10885cbb88c09865223f0c675111496d6c2c263a5bbc20` |
| 调账与核销 | AdmAdjustReversed.dc.html | `57e9a4d2600914b86bcc40b1ad63273e17938666b16a9ced3be49726fc5687b1` |
| 调账与核销 | AdmWriteoff.dc.html | `53337d432027aaec257cf6c86d46c96f6babd3eace9c9cfb06da960fd0b35e00` |
| 调账与核销 | AdmWriteoffBlocked.dc.html | `04960ca576bbc6ef85c1b0f9847c421aed91950cd11eb233697d02b8d4275bf5` |
| 调账与核销 | AdmWriteoffDone.dc.html | `c3135583fee0db117158815906afb4d5a8041eba3ef2f6952411efa1e2e098c3` |
| 余额流水与导出 | AdmLedger.dc.html | `438ad0fe0a35ec66be621ab5ca490a4e8887d8a732156bc194117f40bbee3f83` |
| 余额流水与导出 | AdmExportTasks.dc.html | `9f7f3185dd8ac6aa3b498677e8fc37731c3fa5a07d526193aa6bc27c95319bd4` |
| 资金台账与看板 | AdmFundLedger.dc.html | `3b19bb0c9d05bed107fa1455d78cdac261a59ea26e836f6838119d57c689ae8f` |
| 资金台账与看板 | AdmReportFunds.dc.html | `27e8a5ccb4f3f3e2dc880fae390058829eed6f27c4aca2c12de4972bf737dace` |

## App 内高保真第 1 批定稿（2026-10-21）

负责人 2026-10-21 在对话中定稿：「全部定稿吧 先开发 后面在微调」（应用内高保真三批全部定稿，本节登记第 1 批，以按负责人 10-21 意见修改后的 v1.1 为准）。第 1 批 = 购物路径：首页（含首页弹窗与剪贴板识别）、搜索与结果、AI 助手找货、商品详情、授权半屏、下单须知、去购买的各状态、分享商品与海报、分享赚入口、链接落地页、热销榜，共 108 张画板（95 张浅色 + 13 张深色）。v1.1 另存的 `-v3` 与新增画板取代旧版，被取代的 `-v2` / 无版本号旧稿不登记。登记、入库前核对与待回写清单见 [变更记录](../docs/changes/20261021-App内高保真第1批定稿.md)。

- 规格（11 份，按页面）：[app-home.md](specs/app-home.md)、[app-search.md](specs/app-search.md)、[app-agent-chat.md](specs/app-agent-chat.md)、[app-product-detail.md](specs/app-product-detail.md)、[app-auth-sheet.md](specs/app-auth-sheet.md)、[app-jump-tip.md](specs/app-jump-tip.md)、[app-product-buy.md](specs/app-product-buy.md)、[app-product-share.md](specs/app-product-share.md)、[app-share-hub.md](specs/app-share-hub.md)、[app-link-landing.md](specs/app-link-landing.md)、[app-hot-rank-list.md](specs/app-hot-rank-list.md)。深色稿列在对应规格第 1 节。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`，1 倍 PNG 在 `couli-runs/design-hifi/review-shop/v1/png/`，浏览页 `review-shop/v1/shop-boards.html`，逐张改动与依据见 `review-shop/v1/README.md`；v1 Codex 对抗审查 3 轮（r3 PASS），v1.1 独立审查 2 轮（r2 PASS，留 2 条 S2 写进 `app-home.md`、`app-product-buy.md`）。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准。
- 入库前核对（2026-10-21，逐张，共 108 张）：无 11 位手机号、18 位证件号与银行卡号样式的真实号码；嵌入图片只有 `icons/platform/` 的淘宝、京东、拼多多官方图标 96px 缩样（94 张画板用到，只在来源标签、平台切换、金刚区与授权半屏），没有其他位图与外链图片；分享海报与凑狸自有插图不含平台商标或近似元素（海报来源只写文字）。
- 画板与规划、契约对不上的地方已逐条写在各规格第 7 节，标「待上游」；需回写规划与设计规范的 13 条列在变更记录「待回写清单」，本次不改规划取值。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 首页 | Main-v3.dc.html | `300045b9886ad90d982087ea9325a21adb956035a9ee221edd27f5a0de5b9699` |
| 首页 | MainRankEntry-v3.dc.html | `61b5214388032592fcf25a5ae4ab1be37d3d0cb232c5051d34e9a9959e634d71` |
| 首页 | HomeGuest-v3.dc.html | `753f993d8beeaa19cda9b0945d4ac788c395ac816d2119ff5fe823d64a9d8624` |
| 首页 | MainPopup-v3.dc.html | `1c6f429424a757576fd0c77f5563726146bb55f1abadeac8989590bcc33cec69` |
| 首页 | MainPopupStatic.dc.html | `bbabcd3cb52aa0f5f61f11c04292b701e4e140bc5b05c53c1d6b39f7ccb970fa` |
| 首页 | HomeClipboardInvite-v3.dc.html | `819cbdda4af194ac34609422056e908a768b06931e46a610c88ac90e637aca7e` |
| 首页 | HomeClipboardConsent-v3.dc.html | `b043c0c43f6e1bf893eb25a3a25fa546411c0c6d6f9a428becc9617ec8d2566a` |
| 首页 | HomeClipboardCard-v3.dc.html | `fd4d3ee5cc558f49c5041159989c1c6004cad936e58efed8fa81376be9002768` |
| 首页 | HomeClipboardResults-v3.dc.html | `1db0d0f54c503bb727d8ebfa9928a0be50acb9883158398c2cb2fac14f0677ba` |
| 首页 | MainDark-v3.dc.html | `1ff11ef16df4411f813b4267a201cd0c495dccfb98305030590d58be32242ff8` |
| 首页 | HomeClipboardCardDark-v3.dc.html | `a462e2f80d2f0c5a26217b347691b563d8e4d9557719a70496ad135d888f960c` |
| 首页 | MainPopupDark.dc.html | `87ab7733e14b9226b6ee0c912f6af4be1899b2457a84fa64ab0f13e69c7dffe8` |
| 搜索 | SearchTyping-v2.dc.html | `29dd9635461deaba07acef1cb1bfe23b65112d461f0ce07d47d5f6d4b28f40c0` |
| 搜索 | Search-v2.dc.html | `402796f6cb95e4e08065025c609a0c450ce912353a47b4b032d8362fd76ed911` |
| 搜索 | SearchCategory-v2.dc.html | `9c5ad3b4447ea024d26de220a8ad32faf4154b5f1251c5cc39f9c743ac9be9ee` |
| 搜索 | SearchFilterPrice-v2.dc.html | `9d8de89a5396deeb022ef704b5c42c59680dfccc878c01766155ba8a2867fbe2` |
| 搜索 | SearchEmpty-v2.dc.html | `cb4c74f1708056331c1654f88d20d7d05d65a2fa30da894b8ae0cb5cc47fcd80` |
| 搜索 | SearchDisclaimerNote-v2.dc.html | `f2d9efb27c22c3a63a70f956208675aadc5fbcaf75a9eb05f4e752a9a42716a1` |
| 搜索 | SearchLoading.dc.html | `5f0eb0c49ac7200c458ff1b115eb711b41b847bf10c63a44ae46672b32f6f412` |
| 搜索 | SearchError.dc.html | `055855a982f9b6558cc0c64cada04f5ad72f08fad887a4c44ce4d41d3ecd1a95` |
| 搜索 | SearchDisabled.dc.html | `2d976b56e9540ba1ba6265eaec94e0a84ee28daca8b3b29e2aff05d48ce45a0b` |
| 搜索 | SearchTypingDark.dc.html | `9bc5e20d791b473b2d6e0a64ff6870a4e35ae2cd32ac4355323ebe87e840742d` |
| 搜索 | SearchDark.dc.html | `e615f24ac771977c75b306a3b29b737e85fee28de52af83f9dab55c516d82352` |
| AI 助手（找货） | Agent-v2.dc.html | `8d92d431aa34810147f12074d273409c78c2665fb9525b776ac35d92b0c87681` |
| AI 助手（找货） | AgentConsent.dc.html | `fc00e0420fb3588c6ad1e4fb3f4d933ae19aabe10f13a8bda40aa94663ecdab5` |
| AI 助手（找货） | AgentStreaming-v2.dc.html | `375228b02e29c45f11471942c1279f74218a2d6164b5fe8a1a45eacbda10d841` |
| AI 助手（找货） | AgentResult-v2.dc.html | `149c0e3b4db5c04ec2ecf5a600a1c9b3f74cd73dab34346f9291aa66ea3847fe` |
| AI 助手（找货） | AgentNoResult-v2.dc.html | `dfe940215ec8105551cda2ee4a1e289afa915d66fdde2822f8beb3b8f6b18c17` |
| AI 助手（找货） | AgentDegraded-v2.dc.html | `cfde6a6289dbdfa515f8e3d9ea18552834f0c62f7cd087203832bc2c32175e0f` |
| AI 助手（找货） | AgentPartialFail-v2.dc.html | `9950595c5f23b8e6260264b78864e1b55cee1266b1685a4462ca3042ce7c1803` |
| AI 助手（找货） | AgentUnavailable-v2.dc.html | `73665dea06a3f1ea5a56f268e280e632b163ff2d433826e81eeea7c8e5e75c6e` |
| AI 助手（找货） | AgentDisconnected-v2.dc.html | `198969550099a692fea87dbf1a5f3e91dd95204d1680043a4525428f78f39017` |
| AI 助手（找货） | AgentQuotaGuest-v2.dc.html | `27c0cbab09ba537f7a0dcdb20742992efe476ccd7297f7318affb70e5ef4c078` |
| AI 助手（找货） | AgentQuotaPhone-v2.dc.html | `bd67542057845172104d9d1e40e1364c270a6865ffaea7b561126fae2704ce02` |
| AI 助手（找货） | AgentReport-v2.dc.html | `ecbd7d4f1fb0a591469f08ac97304728166d87b8df2a1ca8ed7761ed1c7c6ddb` |
| AI 助手（找货） | AgentReported-v2.dc.html | `d5cf7cb399871bfcafc3a911f20186357add074497aa65725448af4ce62f8607` |
| AI 助手（找货） | AgentClipboardCard.dc.html | `a4df4d5f5d0b17e0b8dc00dd4e8102fb2d2772b74be9286328a73a999513851a` |
| AI 助手（找货） | AgentResultDark.dc.html | `845dda39f1ed6426fd2203bdbe1168c303a63145301b994426f2f1fa9e5469a4` |
| 商品详情（2026-11-05 起由「商品详情 v3 定稿」取代，留作历史） | Product-v2.dc.html | `d30e2c0b8428db9af448a57b15eb0f02c01ed6c57faeec70f9e705e8bdd48a8a` |
| 商品详情（2026-11-05 起由「商品详情 v3 定稿」取代，留作历史） | ProductPublic-v2.dc.html | `fc03fcc2c43b70c9c3e6e3628a3ea03a931972154b322d082fa69dee6c4fdc1a` |
| 商品详情 | ProductFavorited-v2.dc.html | `55a6e05d2679ac2e9655d15d93cf9066bb03819aed7671d347cd21af1eafde02` |
| 商品详情 | ProductFavoriteFull.dc.html | `d07e9cef930261a13c077ecd71d4bb09f797441e9af1a07e5e8448867cbe6757` |
| 商品详情（2026-11-05 起由「商品详情 v3 定稿」取代，留作历史） | ProductPriceTrend-v2.dc.html | `a8c258c594a838cb9386d113c9bee16b9eeb4a175e93a623501d16f9e133f0a3` |
| 商品详情 | ProductPriceTrendEmpty-v2.dc.html | `61d19fabe9e3d77bb47bf15dd03668319efa10cf40c20d756c2d6d09f8170a82` |
| 商品详情（2026-11-05 起由「商品详情 v3 定稿」取代，留作历史） | ProductJd.dc.html | `956fdc7027c7d56c7268a7af5ef9ba3e771604f05dedd05e6ae8b6cf80dcd67f` |
| 商品详情（2026-11-05 起由「商品详情 v3 定稿」取代，留作历史） | ProductDark.dc.html | `26de4528147f2c278eeb48bc46e7db495717766b0e49e362cc419fb512f622fd` |
| 授权半屏 | ProductAuthSheet-v2.dc.html | `d7c7c4a61f32557ccf056487000a2133f42f221230dfdc03d8184afa120603a4` |
| 授权半屏 | ProductAuthSheetDark.dc.html | `0c9226b0029f3a3a1743a034cbd60edcef578f5c6094cdc3a5eb6496b5a4ec79` |
| 下单须知 | ProductJumpTip-v2.dc.html | `9e7c4f55ce6e811661f99a20b3bb71f29f99f4ae1eddf826bcff30c895fbbe5b` |
| 下单须知 | ProductJumpTipDark.dc.html | `b6745d7081105cd8d762b3ae3f9b15d637d99d2024c5735e07267339b07f24a8` |
| 去购买 | ProductAuthConfirming.dc.html | `a1020885bf52c1126c782fe14c9822324077e92482d58abaf6537d4301a78096` |
| 去购买 | ProductAuthDeclined-v2.dc.html | `44efd3c8e9e23799afa2b1597a7821127822a12d6f2e78fd69454b28ae2b0916` |
| 去购买 | ProductAuthFailed-v2.dc.html | `cca74066d409d928f5364cc730da52ba6e855f8f6987ea892228d2ddbeb06c29` |
| 去购买 | ProductAuthUnavailable-v2.dc.html | `92cdc539eedfb1c4abf84e988cada9d620f088756b234f6fc1786daf12441f6a` |
| 去购买 | ProductAuthBlocked.dc.html | `cd5ad71cbc9416120c52d39c6943e13715c6cc7d464650c8b1c379013cd78995` |
| 去购买 | ProductBuyOpening-v2.dc.html | `64e8cf6dd500c3e8eabb9944bd1a877730b2e497ad614aa0aca95d1811281cd1` |
| 去购买 | ProductBuyTimeout-v2.dc.html | `5c4fe5dfdca199a7085bc2a87a297c00073c2a495f43dcf05bf16602724e5dd8` |
| 去购买 | ProductRequoteCached.dc.html | `ba308dc924b76453cd4073d1a978a48cb0b9b5b87910c8664130925eaaccf4ae` |
| 去购买 | ProductPriceUnconfirmed.dc.html | `e27ba95f178e782e6eab6931168597ac23732fa74d8f112fc7ec8ec07be538f5` |
| 去购买 | ProductConvertPaused-v2.dc.html | `4145480f4e269af5e5e77e6475c5ab1ce8f8d382c8a8bb87636ad1a4e7873712` |
| 去购买（2026-12-09 起作废，留作历史：点购买时下架不画灰卡，负责人 2026-12-08 批注） | ProductOffShelf-v3.dc.html | `c752573c3a8bd8623ed4fdd8c846d43e69b00e555742316e51963e8d52431af1` |
| 去购买 | ProductJumpNotInstalled-v2.dc.html | `b7eea1508e00ef683b20fb01931ba83fae70e2106f593c28684c877af9528890` |
| 去购买 | ProductJumpBrowser-v2.dc.html | `b91e4b0fde5af727cfbdf60ce71253504e170e2461d933811286f086bb4b8502` |
| 去购买 | ProductJumpHarmonyH5-v2.dc.html | `1ce1b25d4030962d23af47ecc167dc8045d88340f9ba966f6ad29dcb6c0827d2` |
| 去购买 | ProductJumpSdkFailed-v2.dc.html | `ddcffb6ef296a3720e78bc38b832d3245d5ef66bc9c8d1553a6383196d609591` |
| 去购买 | ProductJumpUnsupported-v2.dc.html | `b814a5de2cce1105bfeed7151b452e4c7a63481125d9d443b44699035c0bba99` |
| 去购买 | ProductPendingTrack-v2.dc.html | `0a2124cc412ea9406c6722f465f2ad55b2a04bd4496f1365bd7d58353e4254ea` |
| 去购买 | ProductPendingTrackDecided-v2.dc.html | `a0c44284f7cba8ab2574a17440858e90ef92455c46230cfe289526f653fdb438` |
| 去购买 | ProductPendingTrackClaim.dc.html | `69b3b4be5b0ebe077095fad8c3c74baa7915f693636a002950314ee9e55279e1` |
| 去购买 | ProductPriceChanged-v2.dc.html | `f36a5de1ea82abcab79a47772df77b82e106018c67203405e92100f977a69a07` |
| 去购买 | ProductPriceChangedCancelled-v2.dc.html | `958ad0570495f01b5c400c17a58c33c22bbb06fd5aa0b4ab6e8005c16734a71a` |
| 去购买（2026-12-09 起作废，留作历史：返利为 0 照常外跳，D-30） | ProductPriceChangedRebateGone-v2.dc.html | `6a8d9d38addf0ac0bce19f5cc4c1865e62369f5a4c40a0648cf68a8a68c82e32` |
| 去购买 | ProductCouponGone.dc.html | `0c456b6783a1327b592867c2c178133c59c363951a2723dd4ce438d88aaa2f1a` |
| 去购买（2026-12-09 起作废，留作历史：返利为 0 照常外跳，D-30） | ProductPriceChangedRebateGoneCancelled-v2.dc.html | `b1b1c4a58c6085fbfb19de1f79ed572496841ccebd8bd45fa5280eb86f5870a7` |
| 去购买（2026-12-09 起作废，留作历史：返利为 0 照常外跳，D-30） | ProductRebateGone-v2.dc.html | `1a2a60879ac00ff6fd86b75f75e980074d6375865ebb5c1e97f8aa1292bceb0c` |
| 去购买（2026-12-09 起作废，留作历史：返利为 0 照常外跳，D-30） | ProductRebateGoneCancelled-v2.dc.html | `c96b46dae32248e14038984e12f56f728ae4fae1042b96b322d28ba26e82a458` |
| 去购买（2026-12-09 起作废，留作历史：拼多多比价整支去掉，D-33） | ProductPriceCompareNoRebate-v2.dc.html | `090e62dae4d4ed24523eb5ead606839bb1da774e42ebf48c3a05449cc20dfa57` |
| 去购买（2026-12-09 起作废，留作历史：拼多多比价整支去掉，D-33） | ProductPriceCompareCancelled-v2.dc.html | `244f1535a767eaa870b44d9a1aeba52ae6c321ab059a38ef13d8df505c9175c9` |
| 去购买（其中「拼多多暂不支持返利」一张 2026-12-09 起不用，D-35 d） | ProductCardDegrade-v2.dc.html | `1552e77d3e4f16a1dcc701081bccdb17b0a35fcdfacc5f660bfe4d4e12466743` |
| 去购买 | ProductPriceChangedDark.dc.html | `3bc9d9a530cb6c22d6fac23501ecdd91b42a8bbe75527b2b64a4c22669299095` |
| 去购买（2026-12-09 起作废，留作历史：点购买时下架不画灰卡，负责人 2026-12-08 批注） | ProductOffShelfDark.dc.html | `8ceedbd9049edb66b900f914d5928c74e61cfb2f10ddb92e500074fb98e1a588` |
| 分享商品 | ProductShareConverting-v2.dc.html | `f34ca80b9f44c357acc251bbfdbccbda17a52cff44b3ef9943a6076a51edbce3` |
| 分享商品 | ProductShareUnavailable-v2.dc.html | `fb7b172fce11ad27a3d38f04d69887973475dfaa929353aab9830f2c4f325b7c` |
| 分享商品 | ProductShare-v2.dc.html | `4616db86f7ac3db1c77d19d525d26e57a407fee8e88970642b4f792525551664` |
| 分享商品 | ProductShareJd-v2.dc.html | `d917ac4034e118a1ca919aa825a1c61bccdef8eb2138ad12903849eeb023c90d` |
| 分享商品 | ProductShareCopied-v2.dc.html | `972cc1b3947c907a2d07fc45761239712eccfec0711650119df3f0ee014cf48e` |
| 分享商品 | ProductShareEdit-v2.dc.html | `a8e692d81d27cf889c7f94f9ede6fef149a7749e687058b9ddc77f1b5082e463` |
| 分享商品 | ProductShareEdited-v2.dc.html | `7a7c991af1e0bac32c93e85fbffd253eb3660c2ef700239e01637ff28d7fb900` |
| 分享商品 | ProductShareEditOverwriteConfirm-v2.dc.html | `e63f9d93d8c0e2131d939d7c94a960da39b5fde8c60dcb4126b8286278322a5a` |
| 分享商品 | ProductShareNoImage-v2.dc.html | `99b7a821af92aad12fd84abbc11a49602a492e0969977dad8cffaa73820889fb` |
| 分享商品 | ProductShareNoWechat-v2.dc.html | `f23b4c6d5cb173d65a1c7370dcb84b58012de25206891d8710e80f6b5f0afe26` |
| 分享商品 | ProductSharePhotoPermission-v2.dc.html | `d0dd29ca2e5dfeb5435f9c756c9c76857b25142262b325eaad98bac464221184` |
| 分享商品 | ProductShareSaved-v2.dc.html | `59bba9d21fb0f3790c853f7e857b68dcb3f9c346b8faebe0140318288a8fbca1` |
| 分享商品 | ProductShareSaveDenied-v2.dc.html | `e22fcae437dd2b1fa196d6e8714463079f3fb33b0bece849be3947c3a8caee0a` |
| 分享商品 | PosterShare-v2.dc.html | `da382db1f79083b6018c86d88827f6b57415756af7e7fb87dad5be89c4cf798c` |
| 分享商品 | ProductShareDark.dc.html | `305565b9572ecdd37c8552f99aa01e37112301d06432580deba5b883511c40f6` |
| 分享赚入口 | ShareHub.dc.html | `e14400817376d02de048d7807c136ac323962fb04a4bab08ecc5f82b63db5e79` |
| 分享赚入口 | ShareHubConverting.dc.html | `d08844657e55cd7e6bd031282f6e20b34cf82f71e8548ea9776ec5681948d459` |
| 分享赚入口 | ShareHubInvalid.dc.html | `028f872add156b70e8032dd7106ba850dc1e11b88b98d85d3ad464a2bead9f3c` |
| 链接落地页 | LinkLanding-v2.dc.html | `76ba94ca952e58dd1c4c9af545e276dd9fbf9daa4b07e17b7337a79610b2cde4` |
| 链接落地页 | LinkLandingOwner-v2.dc.html | `5fe7f48859df8d9dc7d4ad14be8f7eb6690bc89f0a72e2a3acf9db0820031f25` |
| 链接落地页 | LinkLandingInvalid.dc.html | `591fd92f64d3abf176af6c4039a225dbb2e920a0cfc91bd288ceaaee9a618486` |
| 热销榜 | RankList-v2.dc.html | `80aebaa3229988eff51ab7da0e0e3e04f5aeda3a79a6697a7d39343aadb8c559` |
| 热销榜 | RankListPlatform-v2.dc.html | `6e4a2376a97668f2c8cff3911fe1db34db8ccd1d375b15acb32f3e4b6cdf32b7` |
| 热销榜 | RankListLoading-v2.dc.html | `bb899de1349580fc1aa97afc408391ab081c8903ad474dbc60d1254259445d4f` |
| 热销榜 | RankListEmpty-v2.dc.html | `0a5c7388385ceadea52a5998f3275be0a8e68b54bd297fa972b79082fcc85675` |
| 热销榜 | RankListError.dc.html | `6a279ebdb0aec581a39c9d81cd05cce544dc23ac49c0e7b001ec99d2947b1555` |
| 热销榜 | RankListDark.dc.html | `5ab45ee63ea926d92bb3b312f4eeaaf10f8139197c7fad8fbd761516ca2f35d1` |

## App 内高保真第 2 批定稿（2026-10-21）

负责人 2026-10-21 在对话中定稿：「全部定稿吧 先开发 后面在微调」（应用内高保真三批全部定稿，本节登记第 2 批）。第 2 批 = 钱：钱包与余额流水、收益看板、订单列表与详情、订单申诉、订单找回、提现申请与核实身份、提现记录、实名认证、收款账号、劳务协议签署、AI 助手的查订单与查收益，共 132 张画板（117 张浅色 + 15 张深色；93 张本批新写或另存 -v2，39 张原稿沿用）。登记与待回写清单见 [变更记录](../docs/changes/20261021-App内高保真第2批定稿.md)。2026-12-18 起不做订单找回（00 D14，[变更记录](../docs/changes/20261218-不做订单找回改为订单帮助.md)）：下表「订单找回」7 张不再照它开发，留作历史；其余画板上的「去找回」「未跟单？去找回」改为「订单帮助」，没返利原因下面的【去找回】去掉。

- 规格：[app-wallet.md](specs/app-wallet.md)、[app-ledger.md](specs/app-ledger.md)、[app-earnings.md](specs/app-earnings.md)、[app-order-list.md](specs/app-order-list.md)、[app-order-detail.md](specs/app-order-detail.md)、[app-appeal-order.md](specs/app-appeal-order.md)、[app-find-order.md](specs/app-find-order.md)、[app-withdraw.md](specs/app-withdraw.md)、[app-withdraw-reverify.md](specs/app-withdraw-reverify.md)、[app-withdraw-records.md](specs/app-withdraw-records.md)、[app-real-name.md](specs/app-real-name.md)、[app-payout-account.md](specs/app-payout-account.md)、[app-labor-agreement.md](specs/app-labor-agreement.md)、[app-agent-chat-orders.md](specs/app-agent-chat-orders.md)。深色稿列在对应规格第 1 节。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`，1 倍 PNG 在 `couli-runs/design-hifi/review-money/v1/png/`，浏览页 `review-money/v1/money-boards.html`；Codex 对抗审查 3 轮（第 3 轮 PASS）记录在 `review-money/v1/codex-review-r*.md`。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准。
- 入库前核对（2026-10-21，逐张，共 132 张）：手机号只以脱敏样式出现（138****5678、139****0000），无 18 位证件号与银行卡号样式的真实号码（银行卡只有「6214 **** **** 1234」与「尾号 1234」）；12 位以上的数字串只有示例订单号与交易流水号；嵌入图片 98 处全部是 `icons/platform/` 淘宝、京东、拼多多原图的 96px 缩样（装饰，alt 为空），其余图形为自绘线性图标与商品示意图，凑狸自家品牌元素无平台商标或近似元素；支付宝、微信只写文字（官方图标未入库）。
- 画板与规划、契约对不上的地方（契约缺字段或错误码、08 缺字典键等）已逐条写在各规格第 7 节，标「待上游」，实现以规划与契约为准。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 钱包 | Wallet.dc.html | `eb580728ad540baa55d80f6cbb1ca0d679bb201e3c41f60e078766e16870dffe` |
| 钱包 | WalletHidden.dc.html | `ebb36feace15908c543c710b3cc6b647d6332fe9585f90b1a4a986ad8d77cfbd` |
| 钱包 | WalletFrozen.dc.html | `9e22c824aae647c2c890fb6f14a705102002f1bb8c10f11d8f1b298b049c639c` |
| 钱包 | WalletNegative-v2.dc.html | `8f64409ee5c3aeb75421f4ccd6bb87ff61a7b8f9e6e54505e91cffbb4a620b3c` |
| 钱包 | WalletRiskFrozen-v2.dc.html | `0ab7532906502069e2816b34bc5134a272947afc5dd493783460279a17236a8a` |
| 钱包 | WalletRiskFrozenTap.dc.html | `122a94ee00874f37201149b5667e3df2035809df4dba5967c71170aa3e31fdad` |
| 钱包 | WalletStates.dc.html | `6c3991c07ea8f0828f8ee90188e8a50f679fc5eddcda55e3d0807605457e397b` |
| 钱包 | WalletEarningsEntry.dc.html | `a9f0f8eb5d1fcbb55dea077f19e9aa6de86efa9ce41ec3b98508f5229cb97f65` |
| 钱包 | WalletStale.dc.html | `571c3a2243bdc080dcbbea066637c7fc87c8aab434b5918784fee05aed0c1a16` |
| 钱包 | WalletNoteEstimate.dc.html | `6d6cca86d5b9a6f5f17119172aaac7de877de2ee3ac58957259071b59964d407` |
| 钱包 | WalletNoteFrozen.dc.html | `890967edffbea5a5172d5470b7bd4515db8c31a1fff35fd65b74349f27536d84` |
| 钱包 | WalletNotePaused.dc.html | `9dee501dbc2f2c051c39ecc1ad98b3404cbd24a2a71463bd2a2c30cd724f413e` |
| 钱包 | WalletDark.dc.html | `a1ad89c383fe11109a76e6eab9ef6a9767a78127eee65672f9b5ace7b5dda74d` |
| 余额流水 | Ledger.dc.html | `7dcfd8e3eddf50274aa16f62fc5d97ccba2d180f238e49c43a9e02b20bed8002` |
| 余额流水 | LedgerInviteReward.dc.html | `1cd08ece921b761406fef3687904a342611c822ff6806041350f7b44b5fda448` |
| 余额流水 | LedgerStates.dc.html | `404ee839730593b0d44b2b0de4a8214fe452bec380d4c5f461cd774cfea2975a` |
| 余额流水 | LedgerEmpty.dc.html | `24d23f79fe7825c7737e5389d9033e80746ed3e5e259a7a975e60181bbcee340` |
| 余额流水 | LedgerDark.dc.html | `e88168aa29d804a4a9454ef0fbc4ac4a140b7d79191a599750812e268672a0f9` |
| 收益看板 | Earnings-v2.dc.html | `6ad3692a1b4527e4ff8c427c2209cdfc94aa7c245eeb40271ba691cbad358aad` |
| 收益看板 | EarningsPlatform-v2.dc.html | `abc8e9275bf3bd8b87b5c61a40f1a2d3d3cf8ec6fe46e74ed6bebf7f2da3987f` |
| 收益看板 | EarningsEmpty-v2.dc.html | `109b7d4ea30739a6d17a1c6459ae9f6d960a5b9bc6c705c9a1dd48bf6ebbb4c9` |
| 收益看板 | EarningsMetricNote-v2.dc.html | `f94c86ecadf18d7dde60d54f418e6deaa25951eacbd21eff0bfb05c240dc1422` |
| 收益看板 | EarningsDark.dc.html | `4c0b22e47ee5e4eee8386c7d8819b875af821f940f874de39c0f194376c9c290` |
| 订单列表 | Orders-v2.dc.html | `13366c734e475129d04c4d0690def8bf28b85e0cd85eb0d0bafa43424c2f026f` |
| 订单列表 | OrdersShare-v2.dc.html | `c1a153bf8de233bfd8b55fb6ac299f8d8465e888c56631aafc7e7f16926be4b9` |
| 订单列表 | OrdersEmpty.dc.html | `f11c7997d6a07c48585c1fd078ffa3895e80ba5c6302cc26f12571ecff794093` |
| 订单列表 | OrdersShareEmpty.dc.html | `35306c08df21d3f4d6ad20d79c4d3f13d2535410ed94d6b02766ee58bf40535f` |
| 订单列表 | OrdersFilterMonth-v2.dc.html | `cabd73f5af419b9bcbe7d184751fcae795c54b14e8b587f08cdcf0bf42a0e5b3` |
| 订单列表 | OrdersFilterPlatform-v2.dc.html | `6d27091935e77b2aace8a54f453253438c70876d34b0f2553c251a5d50ea7ec1` |
| 订单列表 | OrdersSearch-v2.dc.html | `c576a41389a6c96c854c03026642dbfea8af2ffb80cf3c7d1a10ba3b113ae990` |
| 订单列表 | OrdersSearchEmpty.dc.html | `62f0ee64fffdf1b776248df3529d7c07d9fc98d0e20d39fa4764b864afabea77` |
| 订单列表 | OrdersStale-v2.dc.html | `291b6e7b3ec882dee1cbed04fa2e1178f8beae795ae7edfbed4a721e1a7e7a56` |
| 订单列表 | OrdersClaimPinned.dc.html | `18ce424f07fe2e47a47cf4d99f4d9a3349e7fccbfc3d2706250e4fee132b09bf` |
| 订单列表 | OrdersHidden.dc.html | `a13cda64410a8d5ee280ba9a484660573d841d20d221d47cbac1e1f0cc86da5d` |
| 订单列表 | OrdersDark.dc.html | `86bc10f8cdf53d39c12aebc55df3625089d553b61e6f119be029d9198e2366aa` |
| 订单详情 | OrderDetailEstimated-v2.dc.html | `51b7d8ead8986efd8019cd237448b4bef7314f851d00f08c6f3982220dbb3f55` |
| 订单详情 | OrderDetailSettled-v2.dc.html | `d5e1646896d25aebbe4141ad08992ead4739e74460a30dbf5493b22c619f9905` |
| 订单详情 | OrderDetailNoRebate-v2.dc.html | `b3b9ea7e3f33df26892ea63facd645aa0ebc7b33f3acd25b4c4ce6d626fd3b6f` |
| 订单详情 | OrderDetailPresale-v2.dc.html | `8814fa9aa20ea5c08bb7a096756ee5c5aa004aee2083c77a6319654870070e22` |
| 订单详情 | OrderDetailRightsPending-v2.dc.html | `f6089a5fcfe96f038be8bc6070c08c94a48cbfdbcee8f803cbbe9f1854a34730` |
| 订单详情 | OrderDetailReviewing-v2.dc.html | `7afdec019419759cd2e85f2826e21ec2e634340c2436a980aa1a7896bffb97af` |
| 订单详情 | OrderDetailClawedBack-v2.dc.html | `f27d498ed496341084ce167e62d0fe319f9778ec820ebe65724c083c7630f162` |
| 订单详情 | OrderDetailPartClawed-v2.dc.html | `6b0de36a1d3c99d8c7a82bb751ff88aa3ca4d738408ca8fef91e6e29a82db669` |
| 订单详情 | OrderDetailShare-v2.dc.html | `c8fcfaa7510371928b00dd11fee30aac7f9121b7229bfc5ae0361eb100907658` |
| 订单详情 | OrderDetailPriceCompareNoRebate-v2.dc.html | `d3e09a07335ab83152b52f1f4f5a2d56f69362978a904e0393d880f8a4cef715` |
| 订单详情 | OrderDetailPriceCompareRisk-v2.dc.html | `3e4c4c385bc8b8099175452dbdf0448e12c4484dfa864964ed55f91abde3ad18` |
| 订单详情 | OrderDetailBlacklist-v2.dc.html | `c187f91607ae91b075cd2f4fee826798b0bc2f1d160efda06e7abb5634872ee0` |
| 订单详情 | OrderDetailAppealPending-v2.dc.html | `ccfd7bee05861635eaec5d20d61004e955da6d58670c458ff7c5ea3610553dcb` |
| 订单详情 | OrderDetailAppealRevoked-v2.dc.html | `79b3f2980c0c63a695a908c1c2884b9cf093ebd74b18e9f349b5465fe4e119c9` |
| 订单详情 | OrderDetailAppealUpheld-v2.dc.html | `325fe7da825836d30dd7053ef87c7f7e55b34ea958cbed336c0ba13145ec8306` |
| 订单详情 | OrderDetailAppealUpheldFinal.dc.html | `dd8f522e2da245a497df47bfd6c4a7d38bd60c8bec27de049aee3031ceb760a5` |
| 订单详情 | OrderDetailUnknown.dc.html | `05d77f4f0a5d1aa490c4bf76130b2ed9ed975ad7be5345d17705dd5c285e883b` |
| 订单详情 | OrderDetailReasonStates.dc.html | `682cbc32cc22cd215586472f774d073ae6dff58ff1c53a61e038d0b9ed741a50` |
| 订单详情 | OrderDetailDark.dc.html | `e9aaec6092d2a906c18a7a97593bd705046678c708fd6c7d5098be20699cd062` |
| 订单申诉 | AppealOrder.dc.html | `1e15882b14232e5454409224c39562df4c4870cadd1d33bd22c537f95ba6abd4` |
| 订单申诉 | AppealProgressOrder-v2.dc.html | `5b5ab54c5f40aaaaf9173ea2744d1776cbe1f3c6c554e9b73ff99904d6f06bdd` |
| 订单找回 | FindOrder-v2.dc.html | `0c5f3c9fc77727791a71642250d56d27de901f1541209ec1e8ceaca9fd92b806` |
| 订单找回 | FindOrderNotFound-v2.dc.html | `79824844e904f90c124aecf45b52ea8140c8ead98222b8ea0621f0c15d1610c4` |
| 订单找回 | FindOrderRecords-v2.dc.html | `feb86fa48d30b73bdb3e077b6f6a723ad07c0fdab1d2e7c38ba760237686af8b` |
| 订单找回 | FindOrderRecordsEmpty.dc.html | `282da74aba21224783cc709ed32f381298debef2bb7801fae9848b8b85a75e03` |
| 订单找回 | FindOrderErrors.dc.html | `2e4b65d41f8b415b1667addd51fb27e7a714af796a653b577a28f49acd6b0f16` |
| 订单找回 | FindOrderDark.dc.html | `ca6cb2d82cd0fbebf79522d6ecf1da9444ba6e1bef734573ae5a39b4730850fd` |
| 订单找回 | FindOrderRecordsDark.dc.html | `3af2588c6050141b6ec39681f196f45fcec027b056193702939bc2f2dc60db7c` |
| 提现申请 | Withdraw.dc.html | `a7c7c04fce29a751303ac25bb265b5a508d12d73263522b100799a68fb37da18` |
| 提现申请 | WithdrawCalculating.dc.html | `08af92b709afb149177e9d277a004138a273e1c1ca367354ccc9ecfb7d2e0439` |
| 提现申请 | WithdrawEstimateFailed.dc.html | `4bd11f47f2e38c2d2e017f2076eeb819e1841733b094283a437b9272ac281171` |
| 提现申请 | WithdrawNoteNet.dc.html | `329f5129c5d79f388ccbd8bc362e86866df7d147fbe373590c9e0e7cfa229875` |
| 提现申请 | WithdrawRealName.dc.html | `b99b6a040238a058b3b199fed587fcb42de6a0f5ede0fa172f2c8213465edfc4` |
| 提现申请 | WithdrawStepUp-v2.dc.html | `b02df3e6a052a312b11c6995513b0412c002132c36d90986dd433f0cbd7b84ed` |
| 提现申请 | WithdrawSubmitting.dc.html | `5dbce7267e85e8ab47114beeff854bc788b56b69c328c59c2eeb14fe31b6844c` |
| 提现申请 | WithdrawBlocked.dc.html | `c15aa9639eb0db7de3d1e5424fad03876aaacc5f0eab48009de8872a3e987fb0` |
| 提现申请 | WithdrawWechat.dc.html | `3085b3f60b86a90050c07e714e25502ec65750a0804e191c38f7415c8d4d6810` |
| 提现申请 | WithdrawPendingConfirm.dc.html | `673477043d4b664e28b05a78aa45c3dc0b2c3669ca7f0ef916c0a6044d99ef27` |
| 提现申请 | WithdrawPendingBusy.dc.html | `6efcfcfad96fe38f408230a95aef54a1278c80c2bbbebcb34288ab7d4b35a2d7` |
| 提现申请 | WithdrawPendingStill.dc.html | `0b062a0c0884c7314868d1d687e85c511924b96d0404a28a6cc01001832aebe9` |
| 提现申请 | WithdrawAbandonConfirm.dc.html | `7b6d3c50abc5b8e8fcfcf8ff10f4b70541b12666b1b49f6b4eb6b7e5f1232bf9` |
| 提现申请 | WithdrawAbandoned.dc.html | `19873fa79463b70e97530eae9c4620d584a9595fd21daa101385ea2ddc7ad360` |
| 提现申请 | WithdrawAbandonCompleted-v2.dc.html | `ec2d4b5aa0ea08aeda3a5f08c51eef80868fcfbd9fb38bd1e8305c89fb40209a` |
| 提现申请 | WithdrawPageStates.dc.html | `5457d236a8fff9e05f2d956290f0bbd4ac770abd417ec6f8a8a3b25b1c5e8a0c` |
| 提现申请 | WithdrawDark.dc.html | `6e66734e1a2af93144a96b16210dd84f3463679d70d7d97f5efaf19f7f6f1d10` |
| 提现申请 | WithdrawStepUpDark.dc.html | `162f27c819b28889acbecd91f98de77d181e6f74ccdad9ea6f0a4016948dc51d` |
| 核实身份（旧号加验） | WithdrawReverifyId.dc.html | `51b1be2b792d2ec533e9bebcf5f0c4b570d04e42f76d43def5f415320704198b` |
| 核实身份（旧号加验） | WithdrawReverifyOauth.dc.html | `bafdb11d61429c81fb00491e94805bef07a389a61f0b748b151a9c601227a538` |
| 核实身份（旧号加验） | WithdrawReverifyManual.dc.html | `fe3e214a7f3cc590b3a838ba8744926cf797e0496ab0e7da112a71f9df1bc197` |
| 提现记录 | WithdrawRecords-v2.dc.html | `e16c140a07a2baee9fc5291926fa31193d9c7cd68332b55de2494c3c8bba5948` |
| 提现记录 | WithdrawRecordsPending-v2.dc.html | `7832f16a6a77293970ace111b85aec87f9a67337bbfdde625e95103bc818c0c2` |
| 提现记录 | WithdrawRecordsPaid-v2.dc.html | `b6619ee1d6c3d5cf90ffd74bfc8992d193f3ccc137924a4d0b0d8acb446c43f8` |
| 提现记录 | WithdrawRecordsFailed-v2.dc.html | `e1b023557549a9dd180f612a5239b262fc5851e878be5a05dd3c63c206ebab8c` |
| 提现记录 | WithdrawRecordsAutoDeciding-v2.dc.html | `2a357f03a722372bdf98cb35226d56ef26aabb830bf6175d82321a2e82800327` |
| 提现记录 | WithdrawRecordsAutoWaiting-v2.dc.html | `8a39196dce6891d179545972c3f3c284bb6362e78777a8d3747d1a8797e3538b` |
| 提现记录 | WithdrawRecordsPaying-v2.dc.html | `9b7802b5ac3b37594b4523fb3c5d127cf52483b921855943f16ff1e13f6fa7db` |
| 提现记录 | WithdrawRecordsDelayed-v2.dc.html | `b7f1f176a6eb1d66dd35c0170bf63972af997749068d5cb9e2cce928ee7782d6` |
| 提现记录 | WithdrawRecordsReviewOverdue-v2.dc.html | `54e1d88b414e5654eef73e63b29b10bb3537dfd14db15e01594df529cb811a1b` |
| 提现记录 | WithdrawRecordsEmpty.dc.html | `861393e0c7208b39975f8666fcd01b0f999d7ba53682ff315ee804381d38ed37` |
| 提现记录 | WithdrawRecordsWechatConfirm-v2.dc.html | `e68c6d541f2c49b1df4dea77b4d1f961e70f80f396a62d4044e75b8f159049e6` |
| 提现记录 | WithdrawRecordsWechatTimeout-v2.dc.html | `f3e9ac2d802db05dfad8e2fe84cc2e923487a2791ccd6bbd474523d9e1d5394d` |
| 提现记录 | WithdrawRecordsStates-v2.dc.html | `6d9f8c2aa74ffc62d4dab4402e267c06bec88a9cefb01283e381a32a18bebb5b` |
| 提现记录 | WithdrawRecordsMore.dc.html | `d6bc37f63ba5c6e8269f678ac1ddfbb92f44d2df8af6ba9a4907e0e637932ab1` |
| 提现记录 | WithdrawRecordsDark.dc.html | `c366325421358e519f6356717e7c6967c9d4d9e21567dc543e49da1e67fb695d` |
| 实名认证 | RealName.dc.html | `ec29736a99eac811b754138db5c618d2ed11dfbd9bc7effa0eb6179a681bc523` |
| 实名认证 | RealNameConsent-v2.dc.html | `67667494b3f0d1f7e4f6c8250c07556c9d50df0ab1ed680bdadae98cb5bbb82b` |
| 实名认证 | RealNameErrors.dc.html | `90678b92b858bc05f2b78eed98f7d7156886c8448ff8081410b42567d09d25eb` |
| 实名认证 | RealNameDark.dc.html | `965184c78df2e640dbff29766aa2f0307607b014db4406a087cb7d0647add269` |
| 收款账号 | PayoutAccount.dc.html | `9bac3d27fd39ef5814f0b17cb617c64decadca8aa384ec36ff4cf527154a2b04` |
| 收款账号 | PayoutAccountBank-v2.dc.html | `e15575d7088bd1381efcabd90e670c350981af57c3f7f958b5dcdfddf392c907` |
| 收款账号 | PayoutAccountBound.dc.html | `b00cb513c5b281145b2a7a9093aa337ae0e7889205ebefc02488f137112b9e23` |
| 收款账号 | PayoutAccountBoundBank.dc.html | `553d0310df1bc307fbe2958708ed2e7bbea6c82a9925311768a2b6ad8ad11686` |
| 收款账号 | PayoutAccountBlocked.dc.html | `85055669b972388e79592d12fa91fd96eeb020f638d01572572a1773ced8d4a3` |
| 收款账号 | PayoutAccountPendingConfirm.dc.html | `ad410b7b918bf66786a5b70cd30931c2c0a4ad92fe4b9bfaad223b44af51f87c` |
| 收款账号 | PayoutAccountPendingAbandonConfirm.dc.html | `e2777294e8147faee4a3558ef78ccb9f7c965a6f811d88bc389760b4fa2be5e5` |
| 收款账号 | PayoutAccountPendingBusy.dc.html | `1c14982add95969ad90e20d0ef2b10a68ae7ef3e91026b1cd4746d217bb53f7f` |
| 收款账号 | PayoutAccountPendingCompleted.dc.html | `5722df7795b007019ee5f06b07ce4b22680519f6ec29f2f3cfc6012658b8aa89` |
| 收款账号 | PayoutAccountPendingAbandoned.dc.html | `2142fa7cb92cbe743865ba91420e75243ea9c82912b2ef3b255476d5ea77f281` |
| 收款账号 | PayoutAccountPendingStill.dc.html | `2fc8577e063c94046312491324160cf7f18cc2a14132be1f6c8dee87db3652a8` |
| 收款账号 | PayoutAccountWechatBound.dc.html | `a3593d804862ba656928d8b19b4e87052d3ffa641669531be6b399b310957aa4` |
| 收款账号 | PayoutAccountWechat-v2.dc.html | `18cb3803dc522c07e4607cfc4f46819a3e33b2e3667f892fb757c15e9367709c` |
| 收款账号 | PayoutAccountWechatAuthorizing-v2.dc.html | `61712f0cc592805364687fabc9c9c1b1c4fb71e1fc1eec2d58403c9809d06971` |
| 收款账号 | PayoutAccountWechatAuthFailed-v2.dc.html | `379a12e8b4567f1a20aeef569ca827112fe3be2447143333667f377346ca9b60` |
| 收款账号 | PayoutAccountErrors.dc.html | `e70d4d275e5fd43041e769ba76f7ec66d717174abcdc2f7eccfe7a86f031cd50` |
| 收款账号 | PayoutAccountBoundDark.dc.html | `de5bee5a79d1466afd83a36ee8cdf679b41b3bef07c533a3e36b345183c420a3` |
| 劳务协议签署 | LaborAgreement-v2.dc.html | `7401ccf7233d91e0d47ef3c87831baa20b30ae1d99da03ff25ab8c7408a4d9b6` |
| 劳务协议签署 | LaborAgreementResign.dc.html | `b17bd9a2b4d050bb08b8abec94e9dddd7acbb59c5a27632fd0375aceca0ed729` |
| 劳务协议签署 | LaborAgreementDark.dc.html | `bf72c943032cf14d7eba43764b735d7960de849dacff90a67163bb49748c07f3` |
| AI 助手（查订单与收益） | AgentOrderAnswer-v2.dc.html | `bd810dbeb7229d411f52500e67d7b86d2a8bed312d34ce2c8b0ab272c14d9867` |
| AI 助手（查订单与收益） | AgentOrderNeedLogin.dc.html | `c06b5312ec04d86b6dcd2f10fe399aaad475e0e00552f8cf8a83183ccc114219` |
| AI 助手（查订单与收益） | AgentOrderNeedPhone.dc.html | `7826f157b066eae56269ae3cef1c87c4227ea9e1ccf86dc3c5f1dea8c9b6c604` |
| AI 助手（查订单与收益） | AgentOrderNotFound.dc.html | `9f67c39b74ac8cef76cc7279192a9803ff9398f1b11cd5d07fa556a6e2212f4f` |
| AI 助手（查订单与收益） | AgentOrderEmpty.dc.html | `af9efa2508f2199bbcbb7ea735f04034259009b522fea9178635e0dc3f6d39be` |
| AI 助手（查订单与收益） | AgentEarningsCard.dc.html | `d1eb7e58b93578ca10d677cd3f031f012c588fd4700ac0e3df910ff02a7587b2` |
| AI 助手（查订单与收益） | AgentEarningsHistory.dc.html | `62c3a95bf92efe794df9bf01a6b6cb47920f604e485eeca57226bcae8df0365a` |
| AI 助手（查订单与收益） | AgentOrderAnswerDark.dc.html | `61fcc233a51a1a48146fea4019e5a6b0a3be262f578d04cdb5a1ad833488ea91` |
| AI 助手（查订单与收益） | AgentEarningsCardDark.dc.html | `4676fcb1474d9e08235642699792786966d6b0bcfb8a6bedc66b179f7cdaa9f2` |

## App 内高保真第 3 批定稿（2026-10-21）

负责人 2026-10-21 在对话中定稿：「全部定稿吧 先开发 后面在微调」（应用内高保真三批全部定稿）。第 3 批 =「我的」与其他：我的、邀请好友与填写邀请码、收藏夹、消息中心与公告、通知设置、设置与修改昵称、授权管理、绑定 / 更换手机号、账号注销、账号状态与申诉、启动隐私弹窗、隐私中心、协议、关于、帮助中心与返利规则、联系客服、基本模式、版本更新、可信容器与第三方页容器、AI 页面引导卡。登记、入库前核对与待回写清单见 [变更记录](../docs/changes/20261021-App内高保真第3批定稿.md)。

- 规格（26 份，按页面）：[app-me.md](specs/app-me.md)、[app-invite-share.md](specs/app-invite-share.md)、[app-invite-backfill.md](specs/app-invite-backfill.md)、[app-favorites.md](specs/app-favorites.md)、[app-messages.md](specs/app-messages.md)、[app-notice.md](specs/app-notice.md)、[app-notify-settings.md](specs/app-notify-settings.md)、[app-settings.md](specs/app-settings.md)、[app-auth-manage.md](specs/app-auth-manage.md)、[app-bind-phone.md](specs/app-bind-phone.md)、[app-phone-change.md](specs/app-phone-change.md)、[app-delete-account.md](specs/app-delete-account.md)、[app-risk-notice.md](specs/app-risk-notice.md)、[app-appeal.md](specs/app-appeal.md)、[app-launch.md](specs/app-launch.md)、[app-privacy-center.md](specs/app-privacy-center.md)、[app-agreement.md](specs/app-agreement.md)、[app-about.md](specs/app-about.md)、[app-help.md](specs/app-help.md)、[app-rules.md](specs/app-rules.md)、[app-contact-cs.md](specs/app-contact-cs.md)、[app-basic-mode.md](specs/app-basic-mode.md)、[app-force-update.md](specs/app-force-update.md)、[app-web-page.md](specs/app-web-page.md)、[app-external-page.md](specs/app-external-page.md)、[app-agent-chat-page-guide.md](specs/app-agent-chat-page-guide.md)。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`，1 倍 PNG 在 `couli-runs/design-hifi/review-me/v1/png/`，浏览页 `review-me/v1/me-boards.html`，逐张改动与依据见 `review-me/v1/README.md`；Codex 对抗审查 2 轮（r2 PASS）记录在 `review-me/v1/codex-review-r*.md`。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准。
- 入库前核对（2026-10-21，逐张，共 168 张）：无 11 位手机号、18 位证件号与银行卡号样式的真实号码（手机号只以 138****5678 等脱敏样式出现；帮助文章示意图里的 19 位数字是 `sample-data.md` 登记的淘宝订单号样例）；嵌入图片只有 4 种——`icons/platform/` 的淘宝、京东、拼多多官方图标缩样（只用在来源标签与授权行）和 `app-icon/icon-1024.png` 缩样（关于、强更、邀请页与海报），凑狸自家素材不含平台商标或近似元素；没有外链图片。
- 作废不实现（文件留在运行目录，不登记）：`InviteBackfillDone`、`InviteBackfillBound`、`InviteBackfillExpired`、`InviteBackfillHasOrders`、`CsHandoff`、`CsVerify*`、`MessagesCsVerify`。
- 底稿首页同步（第 1 批 v1.1 对抗评审 V1-14）：`MainUpdatePrompt-v2`、`MainUpdatePromptDark` 背后的首页以第 1 批 `Main-v3` 为准，`BasicMode-v2` 的游客首页底稿以 `HomeGuest-v3` 为准；规格已注明，画板下次改稿时同步，sha256 照原样登记。
- `StateLoadFailed`、`StateNetworkError` 是通用加载失败 / 断网态，登记在「通用状态」，各页规格第 1 节引用。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 我的 | Me.dc.html | `cb1e37f3d2e899f7207958746f22889f7304c08b29846fcbaf5888a7d063d7a6` |
| 我的 | MeEarningsEntry.dc.html | `662059c61e1a860f9ec0e4da4282e82412fe9108ae3d486275f4123c517a1e8a` |
| 我的 | MeGuest.dc.html | `38d4c976259ae210f84b3f9622eb5e8c4b81422276111aea33117dc9452d1afc` |
| 我的 | MeHidden.dc.html | `e4edf3eb12d7e1186d04a66e01b1a0c5414e56063d54968ff57c614d0bad2fd2` |
| 我的 | MeInviteBackfill-v2.dc.html | `962f44f4e25cdf8879bd481726a814cb022e1ed5bc5fb6ac1b919d2f9018f28e` |
| 我的 | MeInviteBound.dc.html | `33a5399ae91399a7c421e51641dd1aeb87e86e9d6e07c621b19ca086bb117bef` |
| 我的 | MeMinor.dc.html | `6da6a98be93037941f281cee727b780ad83dcf5232ac8a4edf2d6569f1c89dc3` |
| 我的 | MeStates.dc.html | `0fe70670157deaae3bb174082d3c9d02cadef8b328e27362750c9fef6be6ff93` |
| 我的 | MeDark.dc.html | `4f4f1c1064b16d15d6010cb4e8c789c4a5e14b3bb086c35333c54a199bf61f35` |
| 邀请好友 | InviteShare-v2.dc.html | `7ae914f590d53e0b80fb2f7529de1133461ef1f0ded4685a25b7bdec75b9d540` |
| 邀请好友 | InviteShareReward.dc.html | `832fb8e74acf13906a5b5c8d1806374fb5302bd264f7dbe5f2cc79cf2f981e36` |
| 邀请好友 | InviteShareUnavailable-v2.dc.html | `f2e5d6a104c81db38a66d26df7b0e137a5b4760d0cbc6c874ffb9204caf6cbc5` |
| 邀请好友 | PosterInvite-v2.dc.html | `169957f8d1747dc10791d8a43a552c83af3d8a54e0eba275a0aa2a5f9a3ab5e2` |
| 邀请好友 | InviteShareDark.dc.html | `471e5285c90a39334033040d3ba00cf83683a05c6b426631a51c65924940a443` |
| 填写邀请码 | InviteBackfill-v2.dc.html | `8bc0c4a6bd35223a3958d97b5a87dc2e85a1901ff69f65053c5bea6c315f929c` |
| 填写邀请码 | InviteBackfillError-v2.dc.html | `a658d5bf8632a829fd9f1562f3fa33a076a690edae12e80d0344f8cded80b697` |
| 填写邀请码 | InviteBackfillErrorStates.dc.html | `8ea25bc0873458b9082eea6c90c1355eb5157be4c8c685aca505735e23db17a5` |
| 填写邀请码 | InviteBackfillDark.dc.html | `7d1d104977579e63d4615c531a30682beef41fdc7684bb61abcb3f8cb9344a61` |
| 收藏夹（稿上的「已失效」卡 2026-12-09 起作废，D-32） | Favorites-v2.dc.html | `1c380c7ab949774ef346d2ba6d6d744d9ee10088ff27854cae23398faf9d9e00` |
| 收藏夹 | FavoritesEmpty-v2.dc.html | `9efc99b793fb94cd627d81524c7bf1bf7d9a7a5e7f2115b3de351bda4c709c42` |
| 收藏夹 | FavoritesManage-v2.dc.html | `abf4f36d34f747ed2378b50f2fc7a924701cc753340adf78a32077c3cc090ad2` |
| 收藏夹 | FavoritesPickShare.dc.html | `54bf7378ee6972338418b71a399739b6a545ea4ed32b8e4f56408b3486d7e046` |
| 收藏夹 | FavoritesDark.dc.html | `df8ee64ca94d29ef305d7b567543116a17be4bef871de2d03191b8a4336bd251` |
| 消息中心 | Messages-v2.dc.html | `9d63e3afeb2152a6f22d5c3f12e0505ed1493cca815236f5b5d61c865c48a22f` |
| 消息中心 | MessagesEmpty.dc.html | `a4663176531946c6d5b71c46800408f12cf670d4c7a1168fa60f703e0f1283d0` |
| 消息中心 | MessagesDeletion-v2.dc.html | `bcb50dbde4f2a492458dd8bcd8af41e648ecddf6e82c7d6c1ecd86ad47581636` |
| 消息中心 | MessagesDeletionNegative.dc.html | `ff02dd421775008003580f3cfb1240066aab932a6a657a5bd030301fc4805ea1` |
| 消息中心 | MessagesOrderAppeal-v2.dc.html | `10adb50f4826693fe10bf225268ac664fc5383b5f2ae56662e4359bed18832a6` |
| 消息中心 | MessagesRiskFrozen-v2.dc.html | `660023e78ce5e33ffb717f05a60e93c1f3ee8bf92e5ae6a669dcc7c63ff4ac03` |
| 消息中心 | MessagesUnbanned-v2.dc.html | `ebd1c71a509e4d2ed004b59d0df1178575427f5496e9bdf8f030b485cbaa382c` |
| 消息中心 | MessagesCatalog.dc.html | `153dfe997ea846edf602e297203a4683c2198c69d79c1ce6f81ec1aa7cd5d375` |
| 消息中心 | MessagesDark.dc.html | `51f8ca538177f38c48bb770dc49e5bd0b312cdf1d21fde6ce9abc5dba76b837e` |
| 公告 | Notice-v2.dc.html | `b2b1c9c5faca110ed8ccbdf762275c387087ec6b7adcd4074895a44ee42a775c` |
| 公告 | NoticeDetail-v2.dc.html | `600a914b3cb60bce61d255faa9a33c9ff5e10f9e056cadce7cb04422f37e173f` |
| 公告 | NoticeDark.dc.html | `b6ae6bcef2ac8d805686b3108e5e6b7fd5d60ab389bebe0ccd9710c6c4b5b0ee` |
| 通知设置 | NotifySettings.dc.html | `de0f3525c84d798e23ef01f306754682abc49a9dc8a08a456f94168439d5deff` |
| 通知设置 | NotifySettingsOn.dc.html | `87f1cd86aac4a74cd5988b76f328ac48e8a590fbd4be3866801c7b73c4d37fc2` |
| 通知设置 | NotifySettingsNotAsked.dc.html | `75f9d2d832f9bb14620d8614673e5a836168dc030936ac84d4457190da62f626` |
| 通知设置 | NotifySettingsDark.dc.html | `3007df59a80efff297a4e64162d4d3ccd822808c70e2534619e7dfb0eaf3860c` |
| 设置 | Settings-v2.dc.html | `3414fc34309d50caabbb7040873a834595a052c6c926677af757cb9757bea7eb` |
| 设置 | SettingsGuest-v2.dc.html | `c182796240e3ae009134c92346e37f1c7cfc1648ed6540909d63e508ef959082` |
| 设置 | SettingsBasic.dc.html | `9dfb9edf390a4a4ef28129f2e3003c8f8361d29a9d9f10c596672601fb356ece` |
| 设置 | SettingsClipboardConsent.dc.html | `3d1088d72a5d1063d8d65760a47f1002189d8acf36d3ead2ca0323e6f5056d9b` |
| 设置 | SettingsAgreementSheet-v2.dc.html | `1f723eec79ab2351fc48a17795f4a351ced83d3f8133307527c6254209966d20` |
| 设置 | SettingsClearCache-v2.dc.html | `e90fc681a8d27430da742fcf12c58a20eff06ad5aba87ba60d9b57c8df1bb119` |
| 设置 | SettingsCacheCleared-v2.dc.html | `19ddb4f46def8b144d76220ef5753bed57fe74514859e18129c1833ac94b3969` |
| 设置 | SettingsLogoutConfirm-v2.dc.html | `67c6fd673cc586eac023a8298ea10e294b1aefd3fe6051ee602360b759b33ef8` |
| 设置 | SettingsDeletionWithdrawn-v2.dc.html | `c66561c6177a7f8882fd960097537c1cb79d30596d1f52e4c88a59ccd6892fb6` |
| 设置 | SettingsNickname.dc.html | `0637983af36e4ac3ac6101ed959e2c62ed79ff8e6d4859230b27548615485442` |
| 设置 | SettingsNicknameSaved-v2.dc.html | `ac9bb6e01bde2515df7d33a772245787736441dc9d190e9bc49b8fce3a88f17d` |
| 设置 | SettingsNicknameLimit.dc.html | `509a20a4ed6e7ac53f85e6952d9cbeee783a38d6a4e63bf598857cfdc95d420d` |
| 设置 | SettingsNicknameSensitive.dc.html | `1972c4b9d7a4b46615af90be7eab8d4cd70cdc0e8077291294e1eb71aaa2b76d` |
| 设置 | SettingsDark.dc.html | `9f3e98579cd3c2d85d173f595e0ebe1ccf5abc3bd9ee08e09550edcc39766616` |
| 授权管理 | AuthManage-v2.dc.html | `27895b9a387e194806f7b9c8d23d8d25a21e61195bafd4b57bb2380b3524371d` |
| 授权管理 | AuthManageBlocked-v2.dc.html | `b02f974f1acf0946659e1cbe0c53477edc9097091a887e13de180904796ee650` |
| 授权管理 | AuthManageStates.dc.html | `cf4f7c368755f1335f614f3e9d9c1447ece5ecbe14ac4b702843f737507441d6` |
| 授权管理 | AuthManageDark.dc.html | `11247c64a9e41596a9fd75482bee8824b8dc779e4ac223c21b51b31a65cdfc16` |
| 绑定手机号 | BindPhone-v2.dc.html | `1d5c7cfd9801989b4699fedea07a828099f9d17776cac4047e71c4fc717f695e` |
| 绑定手机号 | BindPhoneMerge-v2.dc.html | `fed2d0634b9e5ff82144247fe169e8d53e3dbddf45f27bfeeae0ecf7be084b02` |
| 绑定手机号 | BindPhoneDark.dc.html | `6fea214bbe578e6aef3ecc36c5da38e3496538c016153b270c83ab6e7e4cef0e` |
| 更换手机号 | PhoneChange-v2.dc.html | `06689b1b2e6a3414d24d51bf61b08c5990183a9060b11fcafd76f409de8343ce` |
| 更换手机号 | PhoneChangeCode.dc.html | `bf63d29641fb685aaf932d961c8ceba635ad993ec8476368139693c6be5e61cd` |
| 更换手机号 | PhoneChangeCodeError.dc.html | `dc353f9bc7b4dd3544b2e671b44499bd501db68f9a4f8ad82944a03436e508af` |
| 更换手机号 | PhoneChangeNew-v2.dc.html | `958c4eb18418d7be2655daebfbc58da2d7e2b957736758ddf39fa47fc78960a8` |
| 更换手机号 | PhoneChangeNewCode.dc.html | `95be8b1f7110d363b2189d74bb918df3c7caf058d1c37b2eeb8a0b337dbd6e40` |
| 更换手机号 | PhoneChangeStepUp.dc.html | `031a6f737df698c5bd3f9fff7551f2b2a3f6d7a8318abbc0adb33c2c5a347d75` |
| 更换手机号 | PhoneChangeDisabled.dc.html | `7c479c1ac3fd0fff84c44ae1ae04cfe4920d75122d2d17611d81c6b1754b823d` |
| 更换手机号 | PhoneChangeNewBlocked-v2.dc.html | `068487a6e280bae89f5a7ba1422534d9b6b7f22c97922b8fc45033bc98d564f5` |
| 更换手机号 | PhoneChangeDone.dc.html | `d429b1bd346a63a2d612508261bbccb4abc54e3876c161f444c2ef901b29a272` |
| 更换手机号 | PhoneChangePendingCompleted.dc.html | `935e6671687a69ddce96dfb25b8094d3e9fe6cdd0d696d01b7dd41664f0f518b` |
| 更换手机号 | PhoneChangePendingConfirm-v2.dc.html | `76178da9c4c088b05dabd9e85e6c8cdfd1e7bf49a515d94ba3e09402abeb2a9b` |
| 更换手机号 | PhoneChangePendingBusy-v2.dc.html | `c5d9da8ff7740a52102d725e49fedc7345ab8701621e7384508bad823e81b6a2` |
| 更换手机号 | PhoneChangePendingStill-v2.dc.html | `b31394852826058020cd57bc6f3a9070553b31dc320764ae90baf1cc23391b98` |
| 更换手机号 | PhoneChangePendingAbandonConfirm-v2.dc.html | `ffc09ec43ebc63bbfb685eb3aac838a084ea5c0f34e5a1d27e84a6e5e7ff7983` |
| 更换手机号 | PhoneChangePendingAbandoned-v2.dc.html | `ba5405f73f07dfa396c96494f23dc73235692909a57e6afed8f0444a229f514c` |
| 更换手机号 | PhoneChangePendingStates.dc.html | `926237f1c1071b372cf51df797550b1a7d55aecc774d6d8a489456040df788bf` |
| 更换手机号 | PhoneChangeCodeDark.dc.html | `ed623ffa34a16942322461bcbb9aa4f7fb355b85c833ca743a48c34054927cf0` |
| 账号注销 | DeleteAccount-v2.dc.html | `371ecc47572b16022dd10a506a71f60b6c532270438c96932e3661ad377cc95b` |
| 账号注销 | DeleteAccountNegative-v2.dc.html | `1ca649a456cbe88958ba08e9c291d17ce8f2ca9f2e090ac6f21c8c97e463feea` |
| 账号注销 | DeleteAccountStepUp.dc.html | `63bf596b958f60f98bae85ce0131794132988aa08cefd19ccaee5b494f860894` |
| 账号注销 | DeleteAccountStepUpOauth.dc.html | `ce074581758c31d75bd7a7b5158a206588aede18e4244c25dcac73133185a4e4` |
| 账号注销 | DeleteAccountCooling-v2.dc.html | `3c3156102d4f6b5309644271e8c9ab1b397156c1b29f0e8666243034a5e0d107` |
| 账号注销 | DeleteAccountStates.dc.html | `0ed5176bb8ab521840319e87928ca5e58f77ec86bcf1b255768558d66f271fde` |
| 账号注销 | DeleteAccountPendingConfirm-v2.dc.html | `9c3174aed2f97cc77cb60e133dea8cee9c895e37e3e45e2d02baedcbdf1f900e` |
| 账号注销 | DeleteAccountPendingAbandonConfirm-v2.dc.html | `85fe5468cbb2f8566507c17dacad34e8ba56d75f2a63db2db12b4edc0310ec02` |
| 账号注销 | DeleteAccountPendingBusy-v2.dc.html | `49afc2baf819b876386aa4500bfe49a7ce11842ab79a94a0a3847c09ee180ba3` |
| 账号注销 | DeleteAccountPendingStill-v2.dc.html | `ed50b3a0d6fc3783ff361936daa584cf5f0de7713c0200a3b04936f560f215ef` |
| 账号注销 | DeleteAccountPendingAbandoned-v2.dc.html | `e8bdc555f5f04fc07d8e5fbcbfa4f1d8e0a76b914efb236ff424c96827086b32` |
| 账号注销 | DeleteAccountPendingCompleted-v2.dc.html | `2a30895156faa1422c8eb889fad7a25160117b05c38cbb443a9c228b7a9202a0` |
| 账号注销 | DeleteAccountPendingStates.dc.html | `06e9e6f551af5f871c1da4fd4edf5e01a1b283ba33c2e8fd2b36a434f1d5d040` |
| 账号注销 | DeleteAccountDark.dc.html | `c06a134335b21cc9c02ed06c950d6f98d74c020dd421ca3c2ad3aecdc86fb2eb` |
| 账号注销 | DeleteAccountCoolingDark.dc.html | `7c0857aaf2867454c54da5556a0f0a9834a73696496012ebaa5f023ead32c7ad` |
| 账号状态 | RiskNoticeBanned-v2.dc.html | `dbdf5db4282dcf256463a9b8af2bb57eacc08d0602b6ab974ccaad994892f772` |
| 账号状态 | RiskNoticeBannedAppealing-v2.dc.html | `a5abd401b11738261a28a7da2003c826eeea9e5a65f349f0554b1c1052a14138` |
| 账号状态 | RiskNoticeBannedUpheld-v2.dc.html | `894546aac8d2c813679211542759516a48a31d46a0c2dcd3d663ecac28a1649b` |
| 账号状态 | RiskNoticeFrozen.dc.html | `1a92241a01e6e8ae93a91e358fa5b03e211c64517ed2ed75a5115379720e08e5` |
| 账号状态 | RiskNoticeFrozenAppealing.dc.html | `197ae3f6b509e4b4880725d6e464fdcbb32282fdadf6724d4f979ac06338b6a6` |
| 账号状态 | RiskNoticeStates.dc.html | `825f729ec2c24b0068599e8e8fb53fec9858f88981b37d15fd917d0e6ab34501` |
| 账号状态 | RiskNoticeDark.dc.html | `b2b2ffe5a00cc2fb6950c71a07c48c25d894cb432c4838878475069273b78bff` |
| 申诉 | Appeal.dc.html | `195a7ea33bb2a5e1a537ef4c7bcb5bed9f23e4c53f5182122a76d71420dece90` |
| 申诉 | AppealFrozen.dc.html | `d0b59234090ac3cedb23a9500a111ecb96587282ce7e384a5ecc3d0d8872d5c6` |
| 申诉 | AppealProgress-v2.dc.html | `5500dc6c061e0b0f5b6110c6caaffcc0d91e4f1fa55bd392a2ded5a68815b9f5` |
| 申诉 | AppealProgressFrozen-v2.dc.html | `1ecdd1c318de96ac6032ff22cec132f4562a6ce0278e80dd23e8b09bcabed0f2` |
| 申诉 | AppealResultLifted-v2.dc.html | `6cffb9baf4a09835728bd3dff48d7cd6be9859b24af328e121bdf4cd7b1f1263` |
| 申诉 | AppealResultLiftedFrozen-v2.dc.html | `919869423b3745bbec19299f8d4e8fa8e055919c59f6d90f2e2cb82e48443fd2` |
| 申诉 | AppealResultUpheld-v2.dc.html | `e27802d9aeeba92a6208026a36048de15ddad399718d6632c45962aa4a4694ab` |
| 申诉 | AppealResultUpheldFrozen-v2.dc.html | `66b5dded3e679ceedef770d1c7e6accb0ce1930a75e2903e51871b203d78a4ca` |
| 申诉 | AppealDark.dc.html | `6cd5509c25b161961c184f38c98e5c33c99022407947d4aecf7246be4254db5d` |
| 申诉 | AppealProgressDark.dc.html | `95c0cbb24bdbee23117e0068e6fff7e13a2789e8d211120401653bcfe46e79ed` |
| 启动 | LaunchPrivacy-v2.dc.html | `8799a64cc527dd37ec75b7efdb4f82f2292dfe18b0441e0fe1e29f16bed6fa38` |
| 启动 | LaunchSecondNotice-v2.dc.html | `55dce6f5fc349043671a35de9019a3894e1a41041c3a293692bb1c3daa025ffd` |
| 启动 | LaunchPrivacyDark.dc.html | `37371c31bf9ff2ddfe788ff003fdc4d8fd181e0dea6cfd84881164aed23b904e` |
| 隐私中心 | PrivacyCenter.dc.html | `b9c1800686f664df36f9b95399c80fe327b8937400f29b2edf25940868cd0953` |
| 隐私中心 | PrivacyCenterBasic-v2.dc.html | `57f28d9134b0b44a0afe1eb624a583c3c135969c554b9c9994961441d586a024` |
| 隐私中心 | PrivacyCenterWithdraw.dc.html | `c581987ee11e284f7c1b751f8196dcf0b35a84a5260a44a4f94d8fbe04151723` |
| 隐私中心 | PrivacyCenterForceUpdate.dc.html | `aa6413cd59240896c9af7ca1e5115ae01b9119ba3fc62fccbc9bf424a128a45c` |
| 隐私中心 | PrivacyCollectList-v2.dc.html | `7e5ca9b1d68f3a27c60cd64c5c8122d4c49197143b18c20d43a5335bb332fcc3` |
| 隐私中心 | PrivacyShareList-v2.dc.html | `421aaaed57f1cee75703e9cd73ff78bd5db426e5c3a25f9fb409c556b1cf3b73` |
| 隐私中心 | PrivacyCenterDark.dc.html | `c1a41ee0f346e0111af81036998c054d4677cc9fa5c936de5957333d10e88813` |
| 协议 | Agreement-v2.dc.html | `c92e846afcf1fd06af8b52e14b01a4c701ad589eb1b002bc00eade504ac81ba3` |
| 协议 | AgreementDark.dc.html | `0c3db43f27f0f65d3e9e1e3b2713bace4194310292f772eae18bbf32b33aa267` |
| 关于 | About-v2.dc.html | `a1d615fe0dd0eed35581426cd1a01c84d3b11343bd470db91a3f0de957574b82` |
| 关于 | AboutBeforeFiling.dc.html | `0ddcc31773e4dfbb61afb9699bb7031937cde7e5fa15806afc4107628a1e1d6b` |
| 关于 | AboutDark.dc.html | `49aa7bae2ee61b0a59372e36b3d9f745d7510e29d066901e27a57ea8fffd0fbc` |
| 帮助中心 | Help-v2.dc.html | `d7d6d4e8bc177e56f4d27df992fdee1b931740f916bae23fa5b6e01a34b0310a` |
| 帮助中心 | HelpCategory.dc.html | `a452ee94e3a67b17b099a154f6f99fbe62362d8e202b2271ea7b31df641ce31e` |
| 帮助中心 | HelpArticle-v2.dc.html | `ee1e57c227b56b19afb7edb0a1643af0e3087b7c6a0b94d2bb10e344658f36cb` |
| 帮助中心 | HelpArticleJd-v2.dc.html | `e4bb6543348189fde8e2129df7512deac7372367b8bd29e24b7f609209b43cfd` |
| 帮助中心 | HelpArticlePdd-v2.dc.html | `9f31d6076cb9e62f242f7d59b07fdd0c21ae4e1f50210d9c8e98ccdc2631bf98` |
| 帮助中心 | HelpArticleAppeal.dc.html | `fa43d4de3a7f18374b53d182239f7be5373293a50d48631e56926464e58c183f` |
| 帮助中心 | HelpArticleAppealPending.dc.html | `01bb539bd2f2fec4870d84a97c0f3d28fd118f69f67a57e936e4a631244ba3ed` |
| 帮助中心 | HelpArticleAppealNormal.dc.html | `df584f56d1467afe8491d8d22a18a7c815d1497e3e3f95eeb01dc906b03db0e7` |
| 帮助中心 | HelpArticleInviteRules-v2.dc.html | `4b4cff8d0dc7baf40bfda035b6764e89a9130ba8e29a7f9d7c6c37673b9872d0` |
| 帮助中心 | HelpArticleInviteReward.dc.html | `c6617a3d1fd18b7035b5764bedea09183213df320c7a9a0293b54d28a929fd3b` |
| 帮助中心 | HelpArticleLogin.dc.html | `3e6bf4e5f6276eb5d4d38df444a89aeea6a6f0ea56f4b2bd060e708c1722dafd` |
| 帮助中心 | HelpArticleNewbie.dc.html | `2c29e71057675de402e1585417180ce90126b469ec81c15105fb56ef80310e37` |
| 帮助中心 | HelpArticleShareRules.dc.html | `da26d2afea183cb6bb144c9a87ac2ad018650f8eb3a52c1af79fe7ade94c529a` |
| 帮助中心 | HelpArticleWithdrawRules-v2.dc.html | `a003d149fd6fade6644a85d1af27a51469452b38913a95c8694fec8bde250143` |
| 帮助中心 | HelpArticlePriceCompare-v2.dc.html | `02eb5bf81fdefec8f57ce52892e953eb80a13b6707002ba459c1d64a8babf196` |
| 帮助中心 | HelpDark.dc.html | `a341505f6e71a64d1e296824089aadc6c827462a70ee113bacdb86cda80ec76a` |
| 帮助中心 | HelpArticleDark.dc.html | `6fd9cc2ecaedb64d99dd705883edeaef4bce0f9f805e71c3e0d309aaf0dba224` |
| 返利规则 | Rules-v2.dc.html | `e876944ad3558a2194842534d69e1169e7c8e820e56082eec346582da25067fa` |
| 返利规则 | RulesDark.dc.html | `e00a91d4a8b97441c4b7195a2baca9c951551e6451ecbd5959119c460e28f357` |
| 联系客服 | CsOpenFailed-v2.dc.html | `5950e9599fd2b8a675da4f1625c4563f00f1bda65b24a8cee0ad7ea71236bd9a` |
| 联系客服 | CsWechatMissing-v2.dc.html | `b6c6f54eac7ed110d4d5b56b7e92560c12aefff3cbf4fed8277e460dda5c0dba` |
| 联系客服 | CsWechatMissingDark.dc.html | `6b8302b828073fe20943f5e8908f535185a135b24fa28dcf4ec19939071933d8` |
| 基本模式 | BasicMode-v2.dc.html | `efe4f136e68b228c9effd25b65ba7ed532b622095ec0aa535ed056979fb895e7` |
| 基本模式 | BasicModeDark.dc.html | `7d66efc5909b7e00ae258c2aa2f562411fbce09e47844b79c8fc54d5fc992ea7` |
| 版本更新 | MainUpdatePrompt-v2.dc.html | `36ce9cf766d5ea83a46967df2dac56b6fa76cba64c67d2eccdc5b589a1f10508` |
| 版本更新 | ForceUpdate-v2.dc.html | `3088f77f2abef7fdb3710c1b80b753f7511140a710e309aa44c09750a4b8c9ad` |
| 版本更新 | ForceUpdateUnavailable-v2.dc.html | `af64cf04d51d100a68d6f4f832fea3664acba631b4284c939eb9b102821b1c54` |
| 版本更新 | ForceUpdateDark.dc.html | `b3f285fcc3a64552859bc76877d460fe8a786484c0263ac7b74d1ec8018ef193` |
| 版本更新 | MainUpdatePromptDark.dc.html | `52ea40e3c138c42079a33a992955e91465a1410f5d2c8e48c18d74322857fc78` |
| 可信容器 | WebPage.dc.html | `374ef56042d42d6e866a303740aaa18b2579c9c98a00911e44c8660a4bb5b63f` |
| 可信容器 | WebPageLoading.dc.html | `dd4637bda0acecd3ba70ff8739851aa4def532a3b3bd90f022ecf08d2b2336b2` |
| 可信容器 | WebPageError.dc.html | `2acf0a6c141af721b6504830053cc6619d90e732e1536144cc44cdad5290ba93` |
| 可信容器 | WebPageMaintenance.dc.html | `ff02111037b38ec33fc16c8952b14190c637558cb8da4d37938b0c6c86823054` |
| 通用状态 | StateLoadFailed.dc.html | `51a3fe3f7729f64621086480170b6a719db6be9dd669f78391704574ea4fd502` |
| 通用状态 | StateNetworkError.dc.html | `e8acc440f144abf075d96fcbf6e01d95c7f97e3a9116d532cd429c785a3320c9` |
| 第三方页容器 | ExternalPage.dc.html | `41c35a31d47cb2862e7e7f400a19c71d5ea6dd60d603c30a1975b9b1ae9b1c3e` |
| 第三方页容器 | ExternalPageBlocked.dc.html | `80e3c5ad7d6bc4ab3e2db228c158934a9acb6a562727858f2b5bd685ef60fca1` |
| 第三方页容器 | ExternalPageDownloadBlocked.dc.html | `b92c2703802cee324705a30a454d1cefa66cb2a76efe1cfd2feaca2d146ef5b8` |
| 第三方页容器 | ExternalPageError.dc.html | `5d4201fef2188ac19ec6d459cca11c74e7f2378ca67ff48a9eaa59ea86e196c0` |
| 第三方页容器 | ExternalPageProductUnresolved.dc.html | `469f937067390126bce4eacbe2968cc4a9000d5016c61bbc05ca96c1e928e2a5` |
| 第三方页容器 | ExternalPageDark.dc.html | `039fb3e8b5edbfc60342c508a72ebfdb5ba523a96304770d376f9bf9fb57f814` |
| AI 页面引导 | AgentPageGuide.dc.html | `ec361e4003b6e2251aabe842f23f058ef7b746dda50b758be96e03fe065a48a2` |
| AI 页面引导 | AgentPageGuideStates.dc.html | `a1e812d4559a166aee1062b5531f06f1188cb30044046026fc78c1cd52da4a5e` |
| AI 页面引导 | AgentPageGuideDark.dc.html | `2485a10eb7c2472d89d51233e5fc94eca2e4c9015beaf94c5e536fd25f7f4756` |

## 后台消息模板页定稿（2026-10-24）

负责人 2026-10-24 在对话中定稿：「设计稿 没问题」（编排裁定 D10-316 ③「设计先行」）。范围 = 后台「运营 / 消息模板」页的渠道开关与短信登记：模板列表的站内信 / 推送 / 短信三渠道、「短信」页签、编辑短信抽屉的两种保存被拒、测试发送四态、打开短信的二次确认。评审时定下：页面名沿用「消息模板」；提示语照画板原文；另 12 条按评审页的建议（要点与画板和契约对不上的地方见规格第 7 节）。规则取值见 08 BR-TEXT-20 细则「短信渠道登记与后台渠道开关」，来由见 [变更记录](../docs/changes/20261024-短信模板与通知开关后台编辑.md)。

- 规格：[admin-notify-templates.md](specs/admin-notify-templates.md)。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`（宽 1440），前端草稿规格在 `couli-runs/F1-frontend/design-drafts/admin-notify-channels.md`。画板**不入本公开仓库**，版本以下表 sha256 为准。
- 定稿后改动：AdmNotifySmsTestSendNoPhone 定稿后按样例账号权限裁剪侧栏（fe，2026-10-24），正文未改；下表登记的是改后的文件。
- 入库前核对（2026-10-24，逐张，共 9 张）：没有 11 位手机号样式的号码，手机号只以 138****5678 的脱敏样式出现；签名「凑狸」与 08 BR-TEXT-20 一致，阿里云模板 CODE（全零占位）、回执编号与阿里云错误都是样例或占位，不是真实登记值；没有嵌入图片与外链。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 模板列表 · 渠道开关 | AdmNotifyTemplatesChannels.dc.html | `461879814bba93c3e92a5e5e69eee641fa4d66578b80ee31b97ca5e91dd163da` |
| 「短信」页签 | AdmNotifyTemplatesSms.dc.html | `9c565342ced7bc80c3efc5e8bd05a8e30a68297c252463e588d680775df3a83f` |
| 编辑短信 · 变量不一致 | AdmNotifySmsEdit.dc.html | `06ce37801ce507990d69f1e3c0a870936e8f561f57b50a65a973eea9808c25a0` |
| 编辑短信 · 有效期不一致 | AdmNotifySmsEditCodeMismatch.dc.html | `59a7a7fb34feeaa915510f885c68b3a7175924c0e02acc9e5beff8595ef8b56a` |
| 测试发送 | AdmNotifySmsTestSend.dc.html | `db6409e235b36c1ad39852794ba24215c40207fbecd145233537f0d6ce352b66` |
| 测试发送 · 未登记验证手机号 | AdmNotifySmsTestSendNoPhone.dc.html | `28efa58e976e723dae6a2711e7334b77d2040a95294c20f4bf3ebf1cc6adf160` |
| 测试发送 · 已受理 | AdmNotifySmsTestSendOk.dc.html | `59d341c5b884e7a8c89ae74e3eef8709223f7a86fd8b925f3c1244414510901f` |
| 测试发送 · 未受理 | AdmNotifySmsTestSendFailed.dc.html | `cf7a60e4fa3434f7eca30c42dc43f9e2e9006e0ee095894eadf035762bca8c1a` |
| 打开短信 · 二次确认 | AdmNotifySmsEnableConfirm.dc.html | `86a6aa91d8014b6bc0e4d13d26a48489c4a6a5d278a9a3f56c22977a45613fb4` |

## 后台客服代办三对话框定稿（2026-11-01）

负责人 2026-10-31 17:47 在审阅页对 admin-user-assist 整稿选「通过」（无备注、未逐条答待定项）。范围 = 后台用户详情「客服代办」区三个对话框：实名更正、编辑会员信息、个人信息副本（请求抽屉、登记、下载）。草稿 19 条待定按默认值处理，取值与方案选择由 TypeSafe Jev 判断后回写（规划/11 §7.3 第 13 项），概率与结论见规格 §7 与[变更说明](../docs/changes/20261101-后台客服代办三对话框定稿.md)；其中第 8 项（后台显示脱敏实名、实名状态与收款账号状态）由编排确认 A（D10-517）。

- 规格：[admin-user-assist.md](specs/admin-user-assist.md)；入口改指见 [admin-user-detail.md](specs/admin-user-detail.md) §1 末行，旧入口稿 AdmUserRealnameFix、AdmUserDataExport 留作历史（上方第 1 批表已标注）。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`（宽 1440），草稿、两轮独立审查与 Jev 结果在 `couli-runs/F1-spec-drafts/admin-user-assist/`。画板**不入本公开仓库**，版本以下表 sha256 为准。
- 待修：规格 §9 列的 8 条画板修正（AdmUserEdit 换版去必填星号、相关四张统一写法、只改昵称的保存确认、AdmUserDetail 副本卡改字等）交前端线，改完按新 sha 更新下表与已登记的 AdmUserEdit、AdmUserDetail 两行。
- 2026-11-23 起这三个对话框都不做二次验证（BR-ID-34）：下表两张动态码画板（AdmUserRealnameStepUp、AdmUserDataExportDownloadStepUp）和各稿按钮上的盾牌图标不再实现，只留作对照；按钮直接提交，保存确认框保留（见规格 §6「动态码时机」）。
- 入库前核对（2026-11-01，逐张，新增 28 张）：完整手机号只有客服在输入框里输入的样例新号 13900005678，完整身份证号只有国家标准 GB 11643 的示例号 11010519491231002X 及其改错一位的校验失败样例，其余手机号、身份证、姓名都以 BR-ID-33 脱敏样式出现；没有嵌入图片与外链；平台只以文字出现。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 实名更正 · 填写 | AdmUserRealnameForm.dc.html | `8da59c8a8be0a6f8b6aa03a77c86eccdebd48b3737812a5b38e8192fea22f479` |
| 实名更正 · 动态码 | AdmUserRealnameStepUp.dc.html | `22ffaa16934c551af1223d3c61f4b6d700abc8ae335dbdece9726d5c4a64b469` |
| 实名更正 · 核验中 | AdmUserRealnameSubmitting.dc.html | `9d6a36375e90ec9aa7635e161737bce975785fa284f33c4da380bbe878c27977` |
| 实名更正 · 成功 | AdmUserRealnameDone.dc.html | `4877142f1cf8c08adc2bab775ad41538fbcc1483a6246266bca429755b418a0a` |
| 实名更正 · 身份证号不对 | AdmUserRealnameInvalid.dc.html | `be03a93cd16ce2e19912b494ac6423612107cf4bd44f0403bf17f259c89519dd` |
| 实名更正 · 不受理 | AdmUserRealnameRefused.dc.html | `98f3b61d971bbf091b03a2268df3f236957cd72d6d9da5fa3518aa3b94477081` |
| 实名更正 · 核验不一致 | AdmUserRealnameMismatch.dc.html | `f7494c235b2b3a4f58af776fa4f651bc451c894fba4ad640c4d8ed58add3c2c9` |
| 实名更正 · 其余返回码对照表 | AdmUserRealnameErrors.dc.html | `f9c8bd01fb7e42ff5145056483e43e6e2283c8086628eaf41db78b514d8a8ae7` |
| 编辑会员信息 · 保存确认 | AdmUserEditConfirm.dc.html | `13361834ad51eb73b28fae8ce83387aceb60affb182807c202645aec4f0f3a07` |
| 编辑会员信息 · 确认里查看完整新号 | AdmUserEditConfirmReveal.dc.html | `323b772e97bfe58c724c8c05ccdfe42b66a1d7f37b3e233d338e385e89076707` |
| 编辑会员信息 · 保存中 | AdmUserEditSubmitting.dc.html | `d9fdd8cae121db6eb6db4c173354e56c6486c265c1b6b7c60db0f49779e3de86` |
| 编辑会员信息 · 保存成功 | AdmUserEditDone.dc.html | `89a23938b99adfafb1a44e16081bfc8767cb261fff68e0413851237288e161c3` |
| 编辑会员信息 · 手机号已被占用 | AdmUserEditPhoneTaken.dc.html | `7a1d9ea73f2c60fc9c1f87dcd55536440a1a7934b6e45a55d7d28409e1295383` |
| 编辑会员信息 · 昵称未过审 | AdmUserEditNicknameInvalid.dc.html | `d6d858e8467a50a6d7b8db8e72120ec82e94a630ba421cfc361cd72a22e35746` |
| 编辑会员信息 · 其余返回码对照表 | AdmUserEditErrors.dc.html | `11d90d65556a9e91a1c8782362e23b0b9a963227a0f32723bd0e4e6097b7ac59` |
| 个人信息副本 · 列表为空 | AdmUserDataExportListEmpty.dc.html | `882dc1eb52b9fafdbd0a9efa83c0dbad569c2cea0505f93ddfba6214a0cb50e0` |
| 个人信息副本 · 请求列表 | AdmUserDataExportList.dc.html | `f4a4f0e0b6fd0d451753af7927009c563c57ca2b204339ea18642262366de0a4` |
| 个人信息副本 · 登记请求 | AdmUserDataExportForm.dc.html | `cda8bce58a64481b7aceefd971af08982d31c153696a9d1b578d2028b3e0499f` |
| 个人信息副本 · 登记成功（企业微信） | AdmUserDataExportCreated.dc.html | `6929a7d72b9234e799102db89d3bc3d19e422bb68fdb6b7a5901a855ae7269f8` |
| 个人信息副本 · 登记成功（站内信 + 短信提取码） | AdmUserDataExportCreatedInApp.dc.html | `265140166d5f5f707ba071ec46c4274a3c26c3f5e070ed3bcccd89fdb6baa8f7` |
| 个人信息副本 · 他人登记只读 | AdmUserDataExportListOther.dc.html | `8ea3fedeaf5ffa27148b26deae5ab36a4dec5d74553d978488b6722b88c98675` |
| 个人信息副本 · 返回原请求 | AdmUserDataExportReused.dc.html | `2dd409036b5fae5da8ad235a9da8fd63a5f95fb8c3f1a0e154950859207a4bf7` |
| 个人信息副本 · 暂不受理 | AdmUserDataExportUndecided.dc.html | `f40276364ed4c24266a2ca5085356defff2d612cd76a878dbdc4167e847408f2` |
| 个人信息副本 · 下载前动态码 | AdmUserDataExportDownloadStepUp.dc.html | `ef983594b859bcdfe2c3fc9688b886fb758df00c1febceec0bca6163a278e7fb` |
| 个人信息副本 · 首次下载 | AdmUserDataExportDownload.dc.html | `c20f8e764f62ac66f3b33fbe510d4733496b44b85abfb7cef4b1132b5047c9d6` |
| 个人信息副本 · 重新生成 | AdmUserDataExportRegenerate.dc.html | `39ddfff85d722c2d82810eeb0e99d37b0aa8df50b86fbf869cc6a97f36380273` |
| 个人信息副本 · 不能下载 | AdmUserDataExportNotDownloadable.dc.html | `53cd96884ca677c8cc706a57ac4a719db32b7d042d56b168b4966dbebdec9852` |
| 个人信息副本 · 其余返回码对照表 | AdmUserDataExportErrors.dc.html | `f65b702acdec98d61129f4ecce8feb830580ff8c18e76aec81a3f46c09813e55` |

## 商品详情 v3 定稿（2026-11-05）

负责人 2026-11-04 定「补一版详情稿」，2026-11-05 在编排会话里逐轮给意见（r2–r13：三平台同一骨架；价格大字只放主价，下面是券标签；返利放进右下角一行主按钮「购买预估返 ¥x」；【分享赚】与主按钮拼成组合胶囊；标题前改实底平台文字标签，列表卡也统一用；店铺块改成「头像 + 店名 + 评分 + 【进店】」；预估返后价与口径小字不展示；无返利商品不出现在 App），按 r13 为最后一轮回写；编排 11-05 14:00 已告知负责人不再单独等「定稿」，负责人没有反对。规则取值与回写见 [变更记录](../docs/changes/20261105-商品详情v3定稿.md)。本批 6 张取代第 1 批的 Product-v2、ProductJd、ProductDark、ProductPriceTrend-v2 与 ProductPublic-v2（公开版底栏），上方第 1 批表里这 5 行留作历史、不再作实现依据。

- 规格：[app-product-detail.md](specs/app-product-detail.md)（按 v3 重写）；列表卡、订单卡、购买链路、链接落地页与分享页相关规格的第 7 节加了平台文字标签与按钮句式的指针。
- 画板存放：本机运行目录 `couli-runs/design-hifi/project/<文件名>.dc.html`；1 倍 PNG、逐轮意见、字段显隐表与 r1–r8 的 Codex 对抗审查记录在 `couli-runs/design-hifi/review-detail/v3/`。画板与 PNG **不入本公开仓库**，版本以下表 sha256 为准（2026-11-05 r13 改稿后实算）。
- 入库前核对（2026-11-05，逐张，共 6 张）：没有手机号、证件号样式的号码，没有外链；嵌入图片只有 `icons/platform/` 的淘宝、京东官方图标 96px 缩样（店铺块头像兜底），拼多多样例的店铺 logo「云朵柔」是虚构的自绘图；四种平台标签色与图上控件的半透明底同日审查后已登记进令牌源（v0.5.0：`color.platform.tag.*`、`color.overlay.on-image`），实现只引用令牌名；天猫标识图暂缺（Q-E7），见变更记录 §7。
- 待同步：以详情为背景的各状态画板（去购买各状态、授权、下单须知、分享加载等，约 40 张）与首页、搜索、收藏、热销榜、AI、订单的列表卡画板按新组件同步，见变更记录 §7；同步前按规格与组件实现。

| 页面 | 画板文件 | sha256 |
| --- | --- | --- |
| 商品详情 · 淘宝有券（多图） | Product-v3.dc.html | `4b85b00f807ccbdea90f7b2475eda74ea40e0519576fc79a5de7b2e3629431e0` |
| 商品详情 · 拼多多有券（销量、店铺评分） | ProductPdd.dc.html | `dc42309ca578f882ec75ee7fb8c53200b644eab687a39e6f1f7e8bd2754633ec` |
| 商品详情 · 京东无券（单张图） | ProductJd-v2.dc.html | `2fba462d62ce2de942a2a64387ac21967acb5f238d7f2a6516d3beee4c3496db` |
| 商品详情 · 深色 | ProductDark-v2.dc.html | `40425246ea807edfdc2d5493c5243aeb8bdc84ef618db0ff185c8ae71e49001a` |
| 商品详情 · 价格走势展开（最常见价） | ProductPriceTrend-v3.dc.html | `494eadcda58e28493aa20c8ceba534cac9e2960e3a9cfae9eff400bb931e8e83` |
| 商品详情 · 反馈半屏 | ProductFeedbackSheet.dc.html | `f71fb46cdf5249eaec7ca05fb5dcc37a6591c420595dd213287f5f31a5fe2ead` |

## 管理后台 · 协议版本（规格先行，2026-11-27）

- 规格：[admin-agreements.md](specs/admin-agreements.md)（01 F-ADM-14 协议部分；编排 D10-3511 / D10-3513）。生产发布正式用户协议、隐私政策依赖本页，属上线前必需；劳务协议 2026-12-22 起先由单独一页「内容管理 / 劳务协议」发布（代码任务 F1-08czf，未合并）。画板 2026-12-03 已出，等负责人定稿；定稿后在这里登记文件名与 sha256。

## 本次交付验证

项目接入检查（2026-10-01）：根配置校验通过 80 个令牌、14 个资产、20 个颜色角色，两份生成文件与源一致；70 项生成器正反例检查通过。展示页的 33 组浏览器检查及 14 组补充检查覆盖 HTTP / 直接打开 HTML、资源绑定、色值复制、图标切换、按钮实际按下与状态语义、键盘焦点、重复绑定无资源重载，以及 390px / 320px 和 200% 字号布局，控制台无错误。上述是品牌预览与生成工具检查，正式三端工程和真机验收仍按清单推进。

2026-10-04 设计方向第三轮（[变更记录](../docs/changes/20261004-设计方向第三轮.md) §1）：令牌升到 v0.3.0，根配置校验通过 87 个令牌、14 个资产、29 个颜色角色，两份生成文件与源一致；展示页经本机 HTTP 打开，页面底为新值、返利标签为新配色、控制台无错误。只核对了色块与返利标签两处，没有重跑上面的整套浏览器检查。

2026-11-05 商品详情 v3 审查后（[变更记录](../docs/changes/20261105-商品详情v3定稿.md) §7 待跟进第 5 项）：令牌升到 v0.5.0，新增 `color.platform.tag.*` 四个与 `color.overlay.on-image`；`python3 scripts/sync-brand.py --check` 通过 114 个令牌（51 个带深色值）、14 个资产、40 个颜色角色，两份生成文件与源一致、两个深色块与 JSON 一致。品牌展示页不引用这 5 个新令牌，展示页没有改动；新令牌的效果待三端与 H5 按组件实现后验收。

完整检查脚本、结果与截图按项目协作约定保存在本机同级运行目录 `../couli-runs/brand-apply-20261001/`，未加入公开仓库；此处只记录本次检查结论。任一检出环境可执行 `python3 scripts/sync-brand.py --check` 重核当前源与生成物，浏览器效果需按 [接入指南](../docs/brand-integration.md) 另行验证。

第一版历史记录见 [初版交付](brand/delivery-20261001.md)，当前修订与复评见 [第二版交付](brand/delivery-v2-20261001.md)。品牌 Logo 的中文字标已转曲；默认 App 图标的 1024 PNG 背景全不透明、未裁圆角，分层前景保留透明。英文名已定为 Couli（2026-10-06）；正式 Slogan、启动页及完整关键页验收保持原待办状态。

## 命名

- 文件名用英文小写和短横线，如 `logo-horizontal.svg`、`icon-1024.png`；不用中文、空格。
- 同一素材有多个版本时加日期后缀，如 `logo-v20261005.svg`；最终版去掉后缀或放在该文件夹根目录，旧版移到 `_archive/`。
