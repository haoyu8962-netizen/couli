# 邀请好友 InviteShare（App 内 H5）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 2026-12-22 第 4 批补写（[合并放行](../../docs/changes/20261222-第4批App内H5合并放行.md)）：依据第 4 批界面稿 UI-r3（不公开）的样例 `invite.owner`、`invite.plain`、`inviteMore.poster`、`inviteMore.rules`、`inviteMore.reward`，和已过评审与自动检查（假数据）、尚未合入的第 4 批实现。补邀请预览、海报缩略图与卡内展开、规则摘要的小标题、复制 / 分享 / 打开失败的反馈（标「第 4 批」的部分）；路由、参数、服务端接口和奖励规则不变。
- 路由：`InviteShare`（h5 `/invite`，auth phone，入口 in_app / push，`agent_guide`）；从哪来：「我的」宫格、Agent 页面引导卡；去哪：余额流水 `Ledger`、`Help`（邀请规则、邀请奖励活动规则文章）、系统分享 / 保存图片、联系客服（暂不可邀请时，[app-contact-cs.md](app-contact-cs.md)）
- 需求：01 §4.2 `InviteShare` 行；F-INV-06、F-INV-12；规则只引编号：BR-INV-16、BR-INV-17、BR-INV-18 细则、BR-INV-19、BR-INV-20、BR-INV-24（⑨ 显示位置、有效期）、BR-ID-13（相册权限）、BR-TEXT-13、00 D9 / D34 ③ / D36；验收：AC-INV-06（同号规则）、AC-S2-112、AC-S1-157、AC-S1-185；任务：F1-05、F1-15
- 可参考的已合并页面：`apps/h5/src/entries/app/pages/help/**`（H5 壳与状态组件）
- 是否资金或归属页面：否（只展示邀请码、链接与直邀人数；奖励发放在服务端）

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 可邀请（奖励活动无效） | InviteShare-v2.dc.html（7ae914f590d5）；第 4 批版式按 UI-r3 `invite.plain` | `can_invite` 为真，`invite.reward_enabled` 为假（含默认）；读不到配置，或开关为真但金额缺失、不是正整数，也按无效显示 | getMyInvite · 200（invite_code、landing_url、poster_url、direct_count）；getConfig · invite |
| 可邀请（奖励活动有效） | InviteShareReward.dc.html（832fb8e74acf）；第 4 批版式按 UI-r3 `invite.owner` | `can_invite` 为真，`invite.reward_enabled` 为真 | 同上 + getConfig · invite.reward_amount_fen、eligibility_days |
| 暂不可邀请 | InviteShareUnavailable-v2.dc.html（f2e5d6a104c8） | `can_invite` 为假；邀请码不合契约格式，或链接不是可用的 https 地址时，也按这一态显示（第 4 批） | getMyInvite · 200；活动有效时，奖励活动卡和「不发放」一句都不显示（BR-INV-18 细则；实现差异见 §7） |
| 邀请海报 | PosterInvite-v2.dc.html（169957f8d174）；UI-r3 `inviteMore.poster` | 点海报缩略图预览，点【保存海报】保存 | getMyInvite · poster_url（服务端按固定模板出图，TECH-13） |
| 没有海报 / 海报加载失败（第 4 批改） | 不适用（UI-r3 没有单独的样例编号） | poster_url 为 null / 图片加载失败（主干已有）；不是可用的 https 地址时按没有海报处理（第 4 批） | 同上；邀请码、复制链接和分享链接照常可用 |
| 邀请预览（第 4 批） | UI-r3 `invite.owner`、`invite.plain` 里的【预览邀请并分享】 | 点【预览邀请并分享】 | 用已取得的 invite_code、landing_url、poster_url 和 invite.backfill_hours，不再调接口 |
| 完整规则 / 活动规则 | UI-r3 `inviteMore.rules`、`inviteMore.reward` | 点【完整规则】【活动规则】 | 主干已有：不在本页展开，进帮助文章（[app-help.md](app-help.md)）；目标取 getConfig · help_links.invite_rules、invite_reward_rules。第 4 批起目标只认 `Help` 加单个 `article_id`（第 4 节） |
| 深色 | InviteShareDark.dc.html（471e5285c90a） | 系统深色 | 同可邀请；海报按图片处理不换色 |
| 未成年 | 不适用（无画板；入口在「我的」已隐藏） | 30413 | getMyInvite · 30413 |
| 未绑手机 | 不适用（路由 auth phone 先走 `BindPhone`） | 10005 | getMyInvite · 10005 |
| 加载失败 / 断网 | StateLoadFailed.dc.html（51a3fe3f7729）、StateNetworkError.dc.html（e8acc440f144） | 请求失败 / 无网络 | 50001；本地 |

## 2. 组件

| 区域 | 组件 | 数据 | 交互 |
| --- | --- | --- | --- |
| 邀请码卡 | 卡头「和好友一起省」「购物前，先查优惠和返利」配插画（第 4 批；插画只作装饰，活动有效无效同一张）；「我的邀请码」+ 邀请码 +【复制邀请码】；【复制邀请链接】（第 4 批改为主按钮，原来是【保存海报】）【保存海报】，一行放不下时整颗按钮换行；海报缩略图；【预览邀请并分享】（第 4 批） | invite_code、landing_url、poster_url；链接照服务端给的原样用，不去掉渠道参数 | 复制成功后轻提示；写剪贴板失败时提示「复制失败，请稍后重试。」（第 4 批，原来不提示）；桥没有 `clipboard.write` 时两个复制按钮都不出现（第 4 批） |
| 海报缩略图与保存（第 4 批改） | 缩略图，旁边写「查看海报」，没有原生大图预览时写「展开海报」，展开后写「收起海报」（这几处文字为第 4 批）；【保存海报】 | poster_url | 主干已有：点缩略图走原生大图预览（`media.previewImage`）；图片加载失败时缩略图处写 `state.load_failed.title`、不能点开；保存走桥的相册权限（BR-ID-13），桥每返回一次结果只给一条提示，用哪一句按 BR-TEXT-14 表 C `share.save_images` 行，全部因相册权限被拒时用 `perm.photos.denied_forever`，桥调用本身报错时不提示。第 4 批：桥没有 `media.previewImage` 或调用失败时在卡内展开，再点收起；图片加载失败时【保存海报】置灰，给【重试加载海报】，只重新加载图片、不重取接口；没有海报或桥没有 `media.saveImage` 时不出现【保存海报】（主干在没有海报时是置灰） |
| 邀请预览（第 4 批） | 半屏「好友收到的邀请」：实际要发出的标题、说明和链接；可展开的「好友打开链接后」三句（绑定、补填、隐私；取不到 backfill_hours 时，补填那句换成「如遇到已绑定其他邀请人的提示，请保留原有关系。」）；海报默认收起，【展开海报】【收起海报】，展开后加载失败改给【重试加载海报】；【分享邀请链接】【分享邀请海报】 | 同邀请码卡；补填期限取 invite.backfill_hours | 打开、展开和关闭预览都不分享、不保存、不绑定；点了分享按钮才经桥 `share.open` 调系统分享：链接发预览里显示的那组标题、说明和链接，海报直接发 poster_url 这张图，不用先存相册。没有海报或海报加载失败时不出现【分享邀请海报】。预览打开时下面的页面不可操作。预览和发出去的内容都不写奖励和金额，活动有效无效都一样 |
| 分享结果（第 4 批） | 预览内的提示 | `share.open` 的返回 | shared=true：关闭预览，不写「已发送」（结果语义见 规划/04 §9）；用户取消（90004）或 shared=false：留在预览，不提示；90403：「当前邀请内容无法分享，请检查后再试。」，不自动换渠道；其他失败：「分享未完成，请稍后再试。」，下面补一句「可返回邀请页，复制链接发给好友。」（不能复制时改为「可将上方的邀请码告诉好友。」）。等结果时两个分享按钮都不能点；失败后由用户再点，不自动重试。等结果时关掉预览，这次的结果不再提示；重新打开后，要等上次调用返回才能再点分享。桥没有 `share.open` 时，入口改写【预览邀请消息】，预览里不给分享按钮，只给上面那句补充说明 |
| 人数卡 | 「已邀请好友」「n 人」；「好友带来的推广收益」+【在余额流水里查看】；第 4 批加一句「在余额流水中选择「邀请」，核对入账记录。」（实现写的是「核对已入账的记录」，按 BR-TEXT-01 细则「已入账」不再用于用户侧，改成 UI-r3 的写法；对应流水页的「邀请」筛选，[app-ledger.md](app-ledger.md)） | direct_count | 点【在余额流水里查看】进 `Ledger`；打不开时在卡内提示「暂时无法打开，请稍后重试。」，桥没有 `nav.open` 时不出现入口（均为第 4 批）；本页不显示推广收益的金额，没有好友列表、昵称和层级（`InvitedFriends` 为 P1，BR-INV-16、BR-INV-17、BR-INV-20） |
| 邀请奖励活动卡（仅活动有效） | 品牌浅底奖励句（第 4 批把金额加大）+ 活动规则摘要五条 +「活动规则 ›」 | reward_amount_fen（金额按 BR-TEXT-10）；eligibility_days | 进邀请奖励活动规则文章（[app-help.md](app-help.md)）；`help_links` 没配对应的键时不显示入口；eligibility_days 取不到时不显示下单期限那一条，不填默认天数；打不开时的提示同人数卡（第 4 批） |
| 邀请规则卡 | 规则摘要四条，第 4 批加序号和小标题（邀请绑定、补填邀请码、核对收益、好友隐私）+「完整规则 ›」 | 文本（§7）；补填期限取 invite.backfill_hours，能被 24 整除写天数，否则写小时数（第 4 批） | 活动无效时末条为「不发放红包或现金奖励」一句，有效时不显示（BR-INV-18 细则）；取不到 backfill_hours 时不写期限，改为「未绑定的好友可在凑狸 App 内查看是否能补填邀请码。」（第 4 批）；`help_links` 没配对应的键时不显示「完整规则」；打不开时的提示同人数卡（第 4 批） |
| 暂不可邀请卡 | 图标 + 标题 + 说明 +【联系客服】 | can_invite | 不说明原因（BR-INV-18）；【联系客服】经桥 `cs.open`，只带页面名、不带账号标识（BR-ID-33 细则）；人数卡和邀请规则卡照常显示，没有邀请码卡、海报和邀请预览 |

活动有效与无效的差别（第 4 批核对，BR-INV-18 细则、BR-INV-24 ⑨）：

- 无效时不出现奖励活动卡、奖励句、奖励金额、下单天数和【活动规则】；卡头、邀请预览、分享出去的标题与说明、海报也不写奖励。全页只有规则卡末条「不发放」一句提到红包和现金奖励。
- 有效时多一张奖励活动卡，规则卡去掉「不发放」一句，其他区域不变。奖励句只用给邀请人看的 `invite.reward.tip_inviter`，不用给被邀请人看的 `invite.reward.tip`。
- 规则文字只写 08 已有的条件（绑定 BR-INV-03、BR-INV-05、BR-INV-07、BR-INV-10；可见范围 BR-INV-16；奖励 BR-INV-24）；金额、天数和补填期限都取配置，取不到就不写，不写死数字；不承诺一定绑定成功或一定有收益。

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 奖励句（邀请人看） | BR-TEXT-14 表 C `invite.reward.tip_inviter` |
| 「不发放」一句 | 表 C `invite.share.rule.no_reward` |
| 复制成功 | 表 C `invite.copy_code.done`、`invite.copy_link.done` |
| 按钮与标签 | 表 C `invite.share.copy_code`、`.copy_link`、`.save_poster`、`.invited_count`、`.invited_unit`、`.promo_label`、`.promo_where`、`.rules_title`、`.rules_full`、`.reward_title`、`.reward_rules`；「我的邀请码」`me.invite_code.label` |
| 暂不可邀请 | 表 C `invite.share.unavailable`、`invite.share.unavailable_hint`；【联系客服】`help.contact_cs` |
| 保存海报的结果 | 表 C `share.saved`、`share.save_images.partial`、`share.save_images.failed`；表 D `perm.photos.denied_forever` |
| 海报文字 | 表 C `invite.poster.*`，服务端出图用，本页不渲染 |
| 页标题 | 表 C `invite.title`（外壳设原生标题） |
| 错误 | 表 A `error.30413`、`error.10005`、`error.50001`；加载失败表 C `state.load_failed.title`、`state.load_failed.desc`（有错误码时说明句取表 A 对应码）；断网 `net.unavailable`、`net.unavailable.desc`；【重试】`state.retry` |
| 规则摘要四条、活动规则五条 | 表 C 已留 `invite.share.rule.1`～`.4`、`invite.share.reward_rule.1`～`.5`，正文待提供（06 Q-F4）；提供前用实现里的占位文字，第 4 批改过四条规则摘要的措辞 |
| 第 4 批新增的文字：卡头两句，规则小标题四个，流水提示一句，复制失败、打不开，海报的查看 / 展开 / 收起 / 重试加载，预览里展开图的读屏名，预览入口两种写法，预览标题与【关闭】，「好友打开链接后」和下面几句，发给好友的标题与说明，两个分享按钮，分享失败与补充说明 | 08 无键，以实现里的包内文字（`apps/h5/src/texts/invite.ts`）为准，待回写 BR-TEXT-14 表 C。UI-r3 的规则小标题、预览标题、发给好友的那句话和海报重试按钮写法不同，不作依据。含「入账」「余额」「收益」「返利」的几句（流水提示、小标题「核对收益」、卡头第二句、发给好友的说明）回写时按 BR-TEXT-12 细则归类。缩略图读屏名「预览邀请海报」主干已有，同样没有键，一起回写 |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| issueH5Token（经桥 `auth.getH5Token`） | 进页 | 10405 |
| getMyInvite | 进页、重试 | 10005、30413 |
| getConfig（经桥 `app.getConfig` 读取） | 进页，读 `invite`、`help_links` | —（读不到时按活动无效、两个规则入口不显示） |
| 桥 `clipboard.write` | 点【复制邀请码】【复制邀请链接】 | 任何失败都提示复制失败（第 4 批） |
| 桥 `media.previewImage`、`media.saveImage` | 点海报缩略图；点【保存海报】 | 逐张结果的形状见 规划/04 §9 |
| 桥 `share.open`（第 4 批） | 预览里点【分享邀请链接】【分享邀请海报】，channel 固定用 system | 90004、90403，见第 2 节「分享结果」 |
| 桥 `nav.open` | 点【在余额流水里查看】【完整规则】【活动规则】；文章目标只认 `Help` 加单个 `article_id`，其他形状按没配置处理（第 4 批） | 调用失败或 opened=false 时提示打不开（第 4 批） |
| 桥 `cs.open` | 暂不可邀请时点【联系客服】 | 没装微信或打不开时按 [app-contact-cs.md](app-contact-cs.md) |

## 6. 稿上没画、实现要做的

保存海报的相册权限说明与被拒处理（BR-ID-13）；复制按钮读屏名带对象；大字号下规则卡换行；海报长按保存与分享面板按端。开关：`/v1/config.invite.reward_enabled`（由 `growth.invite_reward.*` 与预算派生，04 §10.1、BR-INV-24）切换活动卡与「不发放」一句；`growth.invite_bind.enabled` 关闭时绑定返回 30408（影响被邀请人，不改本页）。画板上的昵称、邀请码、人数「3 人」、奖励金额与有效天数均为样例。

2026-12-22 补写（没注明的是第 4 批新增）：

- 桥缺哪个方法，就不出现对应的按钮，不留点了没反应的按钮。
- 读屏名：海报缩略图「预览邀请海报」（主干已有），展开后「收起海报」；预览里展开的海报图「专属邀请海报」；卡头插画不朗读。
- 轻提示优先用原生 `ui.toast`；没有或调用失败时在页内播报，最多同时留 3 条（主干已有）。
- 邀请码按契约 `MyInvite.invite_code` 的格式核对；链接和海报只收 https、不带用户信息的地址。能不能分享最后由原生按 BR-ATTR-29 细则判定，H5 不另放行。

## 7. 待定与不一致

- 规则摘要四条与活动规则五条是设计起草，正文待负责人提供（06 Q-F4），待上游。第 4 批改过四条规则摘要的措辞并加了小标题，仍是占位。
- BR-INV-18 细则写「显示 invite.reward.tip」，表 C 与 BR-INV-24 ⑨ 是 `invite.reward.tip_inviter`；本页按后者。已解决：08 BR-INV-18 细则 2026-10-21 已改引 `invite.reward.tip_inviter`（2026-12-22 核对）。
- 暂不可邀请时不显示奖励活动卡是保守默认（08 未写）。已解决：08 BR-INV-18 细则 2026-10-21 已写入（2026-12-22 核对）。
- 海报不写任何奖励说法、活动有效与无效同一张（海报无活动状态变量，BR-INV-18 细则），如需改模板待上游。
- 契约 `texts.default.json` 尚无 `invite.copy_code.done`、`invite.copy_link.done`，待契约线同步。已解决：代码仓库远端主干的契约里两键都有（2026-12-22 核对）。第 3 节的按钮、标签和暂不可邀请说明原写「08 无键」，也已改引登记过的键。
- 第 4 批实现与 08 不一致，以本规格为准，由实现改（2026-12-22 登记）：
  - 暂不可邀请而活动有效时，规则卡仍显示「现阶段邀请好友不发放红包或现金奖励。」（`invite-page.tsx` 用「有没有奖励活动卡」判断这一句）。BR-INV-18 细则：活动有效时不显示这一句。主干上原来就有。
  - 加载失败页的说明句用 `h5.load_failed`，出错时也不带错误码文案和 trace_id 后 6 位。BR-TEXT-14 表 C `state.load_failed` 行：有错误码取 `error.<code>`，没有才用 `.desc`。在共用的失败页组件里，受保护用例 AC-F1-05a-STATES#8 认的是现在这句，要一起改。
  - 「我的邀请码」「联系客服」用同样措辞的包内文字，断网态的【重试】用外壳自带的 `h5.retry`；三处字典都有键（第 3 节），改取字典。包内另有一句没用到的「重试」，删掉。
  - 暂不可邀请时点【联系客服】，桥调用本身报错时页面什么都不提示，而这是该状态下唯一的出路；应和 `nav.open` 打不开时一样给一句提示。主干上原来就有。
  - 外壳还没给本页设原生标题（`nav-bar.ts` 记的是等契约补键），`invite.title` 现在契约里已有。
- 待上游（08 / 契约线）：BR-INV-18 说邀请文案由后台模板配置，并在保存时查禁用词；第 4 批把发给好友的标题和说明写在 H5 包内，后台改不了。契约没有专门的字段，但 `getConfig` 的 `texts` 能按键下发（BR-TEXT-12 的取值顺序）：先在 BR-TEXT-14 表 C 登记键，H5 再改成先读 `texts`（现在的取文案函数只读打包进去的字典）。另补契约字段，或在 08 写明本批用包内文案，也可以；三选一待定。
- 待上游（契约线 / 03）：相册权限被拒后，BR-ID-13 细则要求给【去设置】，桥没有打开系统设置的方法，本页只能提示一句。由 `media.saveImage` 的原生权限组件给，还是给 H5 加方法，待定。
- 待上游（08）：补填期限不是整天时怎么写，08 只在 `invite.post_login.optional_hint` 一键上写了按天向下取整；本页按小时数写，两处会不一样。
- 与 UI-r3 的差别（第 4 批，不影响规则）：`inviteMore.poster` 是单独一页带【分享海报】【保存海报】，实现改为原生大图预览或卡内展开，分享放在邀请预览里；`inviteMore.rules`、`inviteMore.reward` 是本流程内的页，实现仍进帮助文章；人数卡没有做去收益看板的入口；预览的标题和说明不写邀请人昵称（海报图上照服务端出图带昵称，BR-TEXT-14 表 C `invite.poster.from`）。
- 【保存海报】等结果时不置灰，连点会重复调保存；08 表 C `share.saving` 只写了分享页，邀请页要不要照做待定。
