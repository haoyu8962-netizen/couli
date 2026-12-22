# 分享商品 ProductShare（含分享海报，App 原生）

- 核对版本：规划提交 b8b7dac（负责人 2026-10-21 定稿，`docs/changes/20261021-App内高保真第1批定稿.md`）；代码主干 67d7a4df（2026-10-21 核对；派发前再核对一次）
- 画板存放：`couli-runs/design-hifi/project/<文件名>.dc.html`（PNG 在 `review-shop/v1/png/`），不入公开仓库；完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 1 批定稿」
- 改进稿（2026-12-06 回写，`docs/changes/20261206-App界面二次改进稿回写.md`）：App 界面二次改进稿 `share-edit`（分享编辑）、`share-preview`（多图预览）、`share-system`（系统分享）三张画板（负责人 2026-12-04 拍板 D-02～D-08，私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`，不入公开仓库）：页面从两屏压到一屏多一点，同一个动作只留一个入口；等待、失败、保存图片、复制后打开微信、系统分享、点图看大图这几条路都接通。§1 状态表「画板文件」一栏写成「改进稿 `<画板名>` · `<状态 id>`」的都指这三张
- 路由：`ProductShare`（参数 `platform`、`product_key`，可带来源 `link_id`；需要登录、已绑手机、已完成该平台授权；入口 in_app；M-公开，内测期与【分享赚】一起隐藏，TRADE-21）；从哪来：商品详情【分享赚】、`ShareHub`；去哪：微信、系统分享、相册
- 需求：01 F-SHARE-01～03、F-SHARE-08、F-SHARE-10、F-SHARE-12、F-SHARE-13；验收：AC-SHARE-xx（同号规则）；任务：05 APP-13 / HM-10
- 可参考的已合并页面：无（派发前按代码主干核对）
- 是否资金或归属页面：是（分享链接带分享者归因，BR-ATTR-05、BR-ATTR-10）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 生成中（详情页加载卡） | ProductShareConverting-v2（f34ca80b9f44）；改进稿 `share-edit` · `gen` | 点【分享赚】后 | `POST /v1/shares`（createShare，04 §6.3）；2026-12-06 起等待放进分享页里、先出骨架，从详情进和从分享赚入口进是同一个画面 |
| 分享链接生成失败 | ProductShareUnavailable-v2（fb7b172fce11）；改进稿 `share-edit` · `fail` | 生成失败（授权类错误另走授权引导） | 同上，失败；表 C `share.generate_failed` 加【重试】，在页内重试 |
| 生成失败 · 还没授权 / 授权失效 | 改进稿 `share-edit` · `fail-auth`、`fail-auth-sheet`、`fail-auth-away`、`fail-auth-reshare`、`fail-auth-buy`；`fail-auth-expired`、`fail-auth-expired-sheet` | 30101 / 30102 / 30111（不带 auth_unavailable） | 写表 A 对应那一句（没授权与授权失效分两句），不给【重试】，给【去授权】与【返回商品】（`btn.back_to_product`）；【去授权】出和购买同一张授权说明（[app-auth-sheet.md](app-auth-sheet.md)），授权完成回来先「正在确认授权结果」（`auth.confirming`）再接着生成，没完成回到本屏；分享页里点【去授权】是用户自己点的，不计入自动弹出次数（BR-ID-18）；没授权按平台记在本次使用里，与购买、进店共用，返回商品再点【分享赚】仍是本屏 |
| 生成失败 · 暂时无法下单 | 改进稿 `share-edit` · `fail-unavail` | 30101 / 30102 且 `reason=auth_unavailable` | 表 B `30101.auth_unavailable`（分享场景同用），只给【知道了】，不引导授权、不给【重试】（BR-ID-24）；不用 `share.generate_failed` |
| 生成失败 · 返利被停用 | 改进稿 `share-edit` · `fail-blocked`（转链外跳一侧见 [app-product-buy.md](app-product-buy.md) `blocked-then-share`） | 30153 | 不出推广收益、口令，也没有复制、保存、分享；写表 A 30153，给【联系客服】与【返回商品】，不给【重试】和【仍去购买（无返利）】（BR-ATTR-10、BR-ID-17；表 A 30153 分享场景，X-12） |
| 淘宝口令 | ProductShare-v2（4616db86f7ac）；改进稿 `share-edit` · `ok` | 生成成功（淘宝有券） | 同上 · 200 |
| 京东短链（无券） | ProductShareJd-v2（d917ac4034e1）；改进稿 `share-edit` · `jd` | 京东无券 | 同上 |
| 淘宝无券 / 拼多多 / 起价 / 预售 | 改进稿 `share-edit` · `nocoupon`、`pdd`、`from`、`presale` | 下单方式跟平台走（淘宝、天猫给淘口令，京东、拼多多给链接），价格行跟商品实际有的字段走 | 同上 · 200；取不到值的行和勾选项不出现（BR-TEXT-20 细则「分享页文案」）；拼多多叫法加「拼单」（BR-PRICE-04）；起价与规格不确定按 BR-PROD-04，预售按 BR-PRICE-22（摘要卡带标签与限定语，文案与海报不加，见 §2） |
| 已复制 | ProductShareCopied-v2（972cc1b3947c）；改进稿 `share-edit` · `copied`、`wx-away`（示意） | 点【复制文案】 | 本地；提示里带【打开微信】，只是拉起微信，回来页面原样、不提示「分享成功」 |
| 编辑 / 已编辑 / 改勾选前确认 | ProductShareEdit-v2（a8e692d81d27）、ProductShareEdited-v2（7a7c991af1e0）、ProductShareEditOverwriteConfirm-v2（e63f9d93d8c0）；改进稿 `share-edit` · `editing`、`editing-kept`、`edited`、`overwrite` | 编辑文案、编辑后改勾选 | 本地；勾选项只按 `copy.parts` 实际返回的段出现 |
| 未选图 | ProductShareNoImage-v2（99b7a821af92）；改进稿 `share-edit` · `noimg` | 素材图一张都没选 | 本地；只有【保存图片】置灰，原因写在选图区下面（`share.images.none_selected`），分享和复制照常、只带文案 |
| 图片加载中、失败 | 改进稿 `share-edit` · `imgload`、`imgload-all` | 商品图还没加载好或加载失败 | 本地；没加载好的格子是骨架、不能勾选，失败的格子点一下重试；【全选】只选已加载好的，选满后变【取消全选】 |
| 未装微信 | ProductShareNoWechat-v2（f23b4c6d5cb1）；改进稿 `share-edit` · `copied-nowx` | 本机无微信 | 本地；2026-12-06 起没有「分享到」四格，未装微信只体现在复制提示里（`share.wechat_unavailable`，不带按钮）；系统分享面板只列装了的应用 |
| 相册用途说明 / 已保存 / 保存失败 | ProductSharePhotoPermission-v2（d0dd29ca2e5d）、ProductShareSaved-v2（59bba9d21fb0）、ProductShareSaveDenied-v2（e22fcae437dd）；改进稿 `share-edit` · `perm`、`perm-sys`（示意）、`saved`、`denied`、`denied-settings`（示意） | 保存图片前（iOS / 鸿蒙）/ 成功 / 无相册权限 | 本地（BR-TEXT-14 表 D 权限用途）；系统询问选「不允许」不保存、不报成功 |
| 保存中 / 部分失败 / 全部失败 / 不重复存 | 改进稿 `share-edit` · `saving`、`saving-view`、`saved-partial`、`partial-again`、`partial-all`、`partial-view`、`partial-single`、`partial-single-last`、`saving-changed`、`save-failed`、`saved-again`、`single-again` | 一次存多张；按逐张结果反馈；同一次进页已存过的图再点保存 | 本地；按 BR-TEXT-14 表 C `share.save_images` 行（逐张结果、不重复存的规则都只在那一行），见 §6 |
| 分享规则 | 改进稿 `share-edit` · `rule` | 点分享规则入口 | 本地；原页面底部讲「好友下单收益归谁」的说明移进这张半屏，讲各渠道带什么的说明随「分享到」四格去掉（D-02）；尾句 `share.rule.more` 指向帮助中心「分享规则」（[app-help.md](app-help.md)，`help_links` 没配就不显示） |
| 点【分享】（系统分享） | 改进稿 `share-system` · `sys`、`sys-cancel`、`sys-away`（示意）、`sys-back`、`noimg-sys` | 点底部主按钮【分享】 | 本地；先复制文案并提示 `share.system_share.copied`，再打开系统分享面板（D-06）；在面板点取消或点外面不提示、页面原样（D-07）；交给应用后回来页面原样，不说「分享成功」；没选图时只带文字，同样先复制 |
| 多图预览（点图看大图） | 改进稿 `share-preview` · `ok`、`view2`、`view4`、`view4sel`、`kept`、`poster`、`reorder`、`view-loading`、`view-fail` | 点选图区里的图片 | 本地；能滑到全部素材（D-03），大图里能直接勾选（D-05），显示发出去排第几（D-04）；关闭后回到网格原位，勾选和顺序不变；没加载好的图大图里也是加载中或失败，不能勾选、不能保存 |
| 分享海报 | PosterShare-v2（da382db1f790）；改进稿 `share-preview` · `poster` | 选海报 | `poster_url`（服务端出图，TECH-13）；海报底部说明按有券、无券分两句（BR-PRICE-17） |
| 深色 | ProductShareDark（305565b9572e） | 系统深色（00 D35） | 同浅色（改进稿这一轮没有重出深色；多图预览浅色、深色模式都用深色底） |

文件名省略的后缀均为 `.dc.html`。画板上的商品、价格、口令、短链均为样例数据（改进稿里的推广收益、拼多多样例域名、8 张商品图同为占位）。「改进稿 `<画板名>` · `<状态 id>`」指 App 界面二次改进稿的分享编辑、多图预览、系统分享画板（私有运行目录 `couli-runs/design-hifi/uiux-rev-20261203/`）。

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 商品摘要 | `ProductCard`（大卡）、`PlatformBadge`（标题标签形态：实底文字标签，底色 `color.platform.tag.*`、字 `color.text.inverse`，文案表 C `platform.tag.*`；03 §10.2） | product_card | —；摘要卡就是商品卡：预售标签与「定金与尾款以下单页为准」（BR-PRICE-22）、「规格以下单页为准」与起价「起」（BR-PROD-04）和商品卡、详情取同一处 |
| 素材图 | `ShareMaterialPicker` | images[] | 多选、全选、保存张数提示；2026-12-06 起：选择圈显示序号，按勾选先后排，就是发出去的顺序（D-04）；进页默认选中海报加主图（D-08）；选中的格子加 2px 品牌色边框再加序号，不只靠颜色；点图片进大图、点右上角的圈是勾选，圈的可点区域 44、和看大图的区域分开；下方提示 `share.images.hint`（有图没加载好时 `.hint_not_ready`），计数分母仍写总张数 |
| 大图预览 | `ImageViewer`（与商品详情共用；全屏深色底、页码、左右滑、双指缩放） | images[] | 能滑到全部素材（D-03）；右上角勾选按钮（`image_viewer.selected` / `.select`，D-05）；底下图名行 `image_viewer.caption`，图名只用接口分得出的叫法 `image.name.poster` / `.main` / `.other`（BR-ATTR-10 细则）；底部【保存这张】（只存当前这张）、【完成】 |
| 文案 | `ShareCopyEditor` | copy.parts | 勾选、编辑；末尾固定口令 / 链接与价格口径句（不能删）；2026-12-06 起：勾选从 2 列 3 行勾选框改成横排胶囊、放不下时折行（改进稿自行取舍）；必选的口令 / 链接胶囊不透明，用实色禁用配色表示「已包含、不能取消」（不靠降低透明度，V-11）；文案框里固定接在末尾的口令行和价格说明用次要色；编辑时底部动作栏换成键盘，点「完成」或「取消」后才能复制和分享，编辑中去勾图、看大图再回来草稿不丢；勾选下面的说明与选图区下面的说明照定稿两句都保留 |
| 操作 | 复制、去微信、系统分享、保存图片 | — | 2026-12-06 起只留底部一排（D-02，去掉中间「分享到」四格、口令单独一行和文案区的【复制文案】）：三个次要动作【只复制淘口令】（京东、拼多多为【只复制链接】）【复制文案】【保存图片】，描边、照定稿带 16 号线性图标（复制、文稿、下载）；主按钮【分享】实底，调起系统分享面板（09 U-91 未实测，不承诺一键发朋友圈）；保存中底部四个按钮暂时不能点 |
| 查看分享订单 | 一行文字链接（品牌色 14 号字加箭头，居中，放在内容最后，点击区 44 高） | — | 去处同定稿；定稿是白底圆角卡，改进稿改成文字链接（本轮自行取舍） |
| 预估推广收益提示 | 文本 | share 报价 | 不进分享文案 |

## 3. 文案键

生成失败：`share.generate_failed`、`share.retry`；复制 / 保存 / 微信：`share.copy_full`、`share.copy_link_only`、`share.copy_tpwd_only`、`share.copied`、`share.save_images`、`share.saved`、`share.open_wechat`、`share.wechat_unavailable`、`share.system_share`；勾选与覆盖：`share.include*`、`share.copy_text.regen_confirm`；推广收益提示：`share.est_promo`；文案末尾口径句：`price_basis`、`price_basis.general`（BR-PRICE-17）。

2026-12-06 改进稿补（BR-TEXT-14 表 C，键名见 08）：选图区 `share.images.hint`、`.hint_not_ready`、`.deselect_all`、`.none_selected`；选图格子加载失败 `state.load_failed.title` 加 `image.tap_retry`；文案编辑 `share.copy_text.fixed_note`、`share.copy_text.edited`；保存 `share.saving`、`share.saved`、`share.save_images.partial` / `.failed` / `.dedup_all` / `.dedup_one`；系统分享 `share.system_share.copied`（D-06）；分享规则半屏尾句 `share.rule.more`；多图预览 `image_viewer.*`、`image.name.poster` / `.main` / `.other`、`image.load_failed`、`state.loading`、`state.retry`；生成失败 `share.generate_failed`（只用于非授权类错误）、表 A 30101 / 30102 / 30111 / 30153、表 B `30101.auth_unavailable` / `30102.auth_unavailable`、`btn.back_to_product`、授权回来等结果 `auth.confirming`。

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| `POST /v1/shares`（createShare） | 进页生成物料 | 授权类 30101 / 30102 / 30111 走授权引导；30101 / 30102 带 `reason=auth_unavailable` 只给【知道了】；30153 只给【联系客服】【返回商品】（见 §1）；其余以契约为准 |

## 5. 权限点与开关

- 分享是公开版功能，内测期与【分享赚】一起隐藏（TRADE-21）。
- 商品多图字段的张数、可用性、能否再分享没有实测（09 U-90；CAP-TB-02、CAP-PDD-02，京东要等 `goods.query` 权限）：对外只说「商品图片来自平台」，拿不到多图时只给海报与主图，画板上的 8 张是示意。
- 系统分享面板没有实测（09 U-91）：【分享】只说调起系统分享面板，不承诺一键发朋友圈；目标应用最后怎么排图由它决定。
- 摘要卡、文案与海报上的「起」和「规格以下单页为准」：要服务端下发「最低规格价」或「规格不确定」才有（BR-PROD-04；拼多多实测前都按规格不确定下发）；预售标签与按预售总价写的售价要等 CAP-TB-02、CAP-JD-02、CAP-PDD-02 里预售一项实测确认（BR-PRICE-22）。

## 6. 稿上没画、实现要做的

键盘弹起时编辑区可见（适配稿 `AdaptKeyboardProductShareEdit` 为证据稿，不在本批）；海报不放平台图标、来源只写文字（凑狸自有素材）。

- 保存图片：同一次进页已经存进相册的图，再点保存不重复存（负责人 2026-12-05 同意保留；规则全文只在 BR-TEXT-14 表 C `share.save_images` 行）。代价：用户在相册里删了图、想再存一份，要先离开分享页再重新进来。缩略图上不加「已保存」角标，存过没存过由提示里的张数说明。
- 保存中：同一时间只有一个保存任务，底栏与大图里的【保存这张】一起停用（显示 `share.saving`），结束后所有保存入口一起恢复；保存中选图不锁，新加的图在下一次保存时补上，不漏。
- 从系统设置开了相册权限回来，不自动接着保存，等用户再点一次；回来后选的图、文案、滚动位置都在。
- 生成失败页内重试不多生成一条分享记录（开发按幂等键实现）。
- 预售、规格不确定的商品：文案和海报不加额外限定语，只保持起价带「起」和末尾价格说明里的「以下单页为准」（负责人 2026-12-04 定，X-16；BR-TEXT-20）。
- 海报上的字不得进二维码区：价格一行先收小金额字号，还放不下改成上下两行；券信息一行放不下时平台来源另起一行。开发用真实字体以长标题、高价、长券信息各出一张核对不重叠（V-6）。
- 三端：Android 新版本系统写入相册不弹权限询问，没有用途说明和询问两步（写入方式开发时核实）；Android 13 起系统自己会提示已复制，不再叠凑狸的复制提示；鸿蒙带【打开微信】的提示不用系统 Toast，改用能带一个操作的控件，具体控件待核实（V-5）。
- 转开发验收：轻提示不得遮住页面第一行的关键信息（V-2）；选图与大图勾选读「已选，分享顺序第 N 张」和不可选原因，半屏、确认框、大图关闭后焦点回到触发的控件（V-3）；大图双指缩放与左右滑的手势让位逐端验收（V-4）。

## 7. 待定与不一致

- 已解决（路由 CT-22c；接口 CT-15t、B1-15w，2026-10-30）。原写：`POST /v1/shares` 与路由 `ProductShare` 尚未进 `openapi.yaml` / `routes.json`。
- 待上游（规划）：分享文案末尾附价格口径句按 BR-PRICE-17 画；08 BR-TEXT-20 细则「分享页文案」默认模板与例子没有这一行（待回写清单第 5 条）。（2026-12-06 核对：BR-TEXT-20 细则「分享页文案」默认模板已写最后一行固定为价格口径说明，已一致）
- 2026-11-05 商品详情 v3 定稿（`docs/changes/20261105-商品详情v3定稿.md`）：商品摘要标题前的平台标识改为实底文字标签（03 §10.2 `PlatformBadge` 标题标签形态）；分享页其余写法（券前 · 券、文案、海报、口径句）不变；画板待同步。（2026-12-06 改进稿 `share-edit` 已换实底平台标签，「券前 · 券」照规格保留）
- 【返回商品】的按钮字：从商品详情进来时回到商品详情；从「分享赚」入口页（[app-share-hub.md](app-share-hub.md)）进来时回的是来路页，那时按钮字用不用 `btn.back_to_product` 还没有定，定之前沿用（BR-TEXT-14 表 C `btn.back_to_product` 行）。
- 生成失败 · 暂时无法下单点【知道了】之后回到哪里，08 只写「只给【知道了】」；改进稿原型按「回到进来的那一页」处理，实现照此，规则定了以 08 为准。
- 设计自定（可微调）：文案勾选改横排胶囊（鸿蒙用系统方形勾选框）、「查看分享订单」改文字链接、固定末尾两行用次要色、编辑时底栏换键盘，都是改进稿自行取舍，不是负责人拍板项。
