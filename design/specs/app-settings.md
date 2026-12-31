# 设置 Settings（App 原生，含修改昵称子页）

- 核对版本：规划提交 32a9765；代码主干 f1cd662c（rebate-platform 远端 main，2026-10-21 核对；派发前再核对一次，对不上的写进第 7 节）
- 定稿：负责人 2026-10-21「全部定稿吧 先开发 后面在微调」（[变更记录](../../docs/changes/20261021-App内高保真第3批定稿.md)）；画板在 `couli-runs/design-hifi/project/<文件名>`（1 倍 PNG 在 `review-me/v1/png/`），不入公开仓库，完整 sha256 见 [design/README.md](../README.md)「App 内高保真第 3 批定稿」；逐张改动与依据见 `review-me/v1/README.md` §3
- 路由：`Settings`（auth none，游客与基本模式可达，入口 in_app / push）；从哪来：「我的」、基本模式首页；去哪：修改昵称（本页子页）、`PhoneChange` / `BindPhone`、`AuthManage`、`DeleteAccount`（公开版）、`PrivacyCenter`、`Agreement`、通知设置、`Help`、`About`、`Login`
- 需求：01 §4.2 `Settings` 行；F-ACC-05、F-ACC-13、F-CFG-09、F-PRIV-04；规则只引编号：BR-ID-02 细则「未登录时的隐私入口」、BR-ID-11、BR-ID-16、BR-ID-27 细则（注销入口只在公开版）、BR-ID-39、BR-ATTR-21；验收：AC-S1-61、AC-S1-77、AC-S1-137、AC-S1-03、AC-S1-158、AC-S1-185；任务：APP-12、HM-08
- 可参考的已合并页面：原生三端仓库派发前核对
- 是否资金或归属页面：否

## 1. 画板与状态

| 状态 | 画板文件（sha256 前 12 位） | 什么时候出现 | 数据来源 |
| --- | --- | --- | --- |
| 已登录（公开版） | Settings-v2.dc.html（3414fc34309d） | 已登录；内测包去掉「注销账号」行 | getMe · 200（nickname、手机号脱敏）；本地缓存大小、剪贴板开关；【撤回 AI 服务同意】看 getCurrentAgentSession（第 4 节） |
| 游客 | SettingsGuest-v2.dc.html（c182796240e3） | 未登录、已同意隐私政策 | 本地；【撤回 AI 服务同意】看 getCurrentAgentSession（第 4 节）；只显示非账号条目 |
| 基本模式 | SettingsBasic.dc.html（9dfb9edf390a） | 未同意隐私政策 | 本地；不显示剪贴板与清除缓存，只发 BR-ID-11 允许的匿名请求 |
| 剪贴板用途说明（2026-10-30 停用，不实现） | SettingsClipboardConsent.dc.html（3d1088d72a5d） | 首次打开剪贴板开关 | 不画、不实现；开关只写本机设置，不调 recordConsent |
| 协议选择半屏 | SettingsAgreementSheet-v2.dc.html（1f723eec79ab） | 点「用户协议与隐私政策」 | 本地；选中后开 `Agreement` |
| 清除缓存确认 / 已清除 | SettingsClearCache-v2.dc.html（e90fc681a8d2）、SettingsCacheCleared-v2.dc.html（19ddb4f46def） | 点「清除缓存」/ 确认后 | 本地（只清图片与 WebView HTTP 缓存，F-CFG-09）；清除后该行为 0 KB |
| 退出登录确认 | SettingsLogoutConfirm-v2.dc.html（67c6fd673cc5） | 点【退出登录】 | 确认后调 logout，回「我的」游客态 |
| 已撤回注销申请 | SettingsDeletionWithdrawn-v2.dc.html（c66561c6177a） | 从 `DeleteAccount` 撤回成功返回 | cancelDeletion · 200 后重取 getMe |
| 修改昵称 / 已修改 | SettingsNickname.dc.html（0637983af36e）、SettingsNicknameSaved-v2.dc.html（ac9bb6e01bde） | 点「昵称」/ updateMe · 200 | 本地校验长度（BR-ID-39），空值时【保存】置灰；成功回设置页轻提示 |
| 昵称：次数用完 / 未通过检查 | SettingsNicknameLimit.dc.html（509a20a4ed6e）、SettingsNicknameSensitive.dc.html（1972c4b9d7a4） | updateMe · 30415 / 20001 reason=nickname_sensitive | 30415、20001 |
| 深色 | SettingsDark.dc.html（9f3e98579cd3） | 系统深色 | 同已登录；关闭态开关滑块保持白色 |

## 2. 组件

| 区域 | 组件（03 §10.2） | 数据 | 交互 |
| --- | --- | --- | --- |
| 分组列表 | 账号与安全 / 隐私 / 通用三组，行高随副标题；「重新显示下单须知」是动作行（无 ›） | — | 游客与已登录同一分组顺序；动作行调 resetTip 后轻提示、不跳页（BR-ATTR-21）；「注销账号」行只在公开版（BR-ID-27 细则） |
| 剪贴板开关 | 开关行（2026-10-30 起默认开启，品牌色轨道） | 本机设置；鸿蒙另看剪贴板读取权限状态 | 什么时候显示只按 BR-ID-16；不再出用途说明弹层；用户关闭后保持关闭；基本模式不显示（BR-ID-16）。2026-12-08 补（App 界面改进稿第 3 批「剪贴板识别」画板 `hm-perm` 说明，改进稿 `gaps.md` X-53；设置页这一轮没有画板，按说明写）：仅鸿蒙、本应用具备剪贴板读取权限申请资格时（09 CAP-X-02、06 Q-G11 未验证），权限已被拒绝、系统不再询问的，在这一行出表 D `perm.clipboard.denied_forever` 加【去设置】（`perm.go_settings`，跳到系统里本 App 的设置页），出现条件以 08 表 D 该键为准；这条引导只放在设置页这一行，首页回到前台不出、识别半屏不出；手动粘贴入口照常（2026-12-08 起首页不放粘贴入口（D-29），手动查返利走 AgentChat 粘贴胶囊（[app-agent-chat.md](app-agent-chat.md)）或首页搜索框进搜索输入页框内【粘贴】（[app-search.md](app-search.md)）；原指 [app-home.md](app-home.md)） |
| 基本模式 | 提示条 + 通栏【开启完整功能】 | — | 重新展示首启隐私弹窗（[app-launch.md](app-launch.md)） |

## 3. 文案键

| 位置 | 字典键 |
| --- | --- |
| 剪贴板开关 | BR-TEXT-14 表 C `settings.clipboard_auto` / `.desc`；鸿蒙永久拒绝引导表 D `perm.clipboard.denied_forever` + `perm.go_settings`（2026-12-08，X-53）。`settings.clipboard_auto` 另作首页鸿蒙剪贴板权限说明屏的标题（2026-12-08，08 补这一用处，X-52；见 app-home） |
| 清除缓存、退出登录 | 表 C `settings.clear_cache` / `.size` / `.confirm` / `.confirm_ok` / `.confirm_cancel` / `.done`；`settings.logout` / `.confirm` / `.confirm_ok` / `.confirm_cancel` |
| 基本模式 | 表 D `privacy.basic_mode.notice` / `.enable` |
| 昵称错误 | 表 A `error.30415`；表 B `error.20001.nickname_sensitive` |
| 分组名与行名、「已重新显示下单须知」「未绑定」、游客提示与【去登录】、协议半屏标题、「昵称已修改」与昵称说明句、撤回注销轻提示 | `settings.*`（「授权管理」行用 `auth_manage.title`）；撤回注销轻提示 `deletion.withdrawn_toast` |

## 4. 接口

| operationId | 什么时候调 | 本页会遇到的错误码 |
| --- | --- | --- |
| getMe / logout | 进页（已登录）/ 退出登录确认 | 10001 |
| updateMe | 修改昵称【保存】 | 20001（nickname_sensitive）、30415、10405 |
| getCurrentAgentSession | 进页时（基本模式、本机已经知道 AI 助手没开放时不查，BR-AI-13 细则），查 AI 助手对不对这个人开放、AI 服务的同意现在有没有效：正常返回是有效，30501、10001、10005 是没对这个人开放，10004 且 `consent_type=ai_third_party` 是没有有效的同意（没同意过、撤回过，或者同意的是旧版本），其余算没查到；答哪个码都不弹窗、不跳转。出不出【撤回 AI 服务同意】按 BR-AI-13 细则 | 30501、10001、10005、10004 |
| recordConsent | 【撤回 AI 服务同意】点确认后，`type=ai_third_party`、`accepted=false`，`version` 用 `/v1/config` 的 `legal.ai_third_party.version`；没有成功不算撤回，这一行还在 | 20001 |
| resetTip | 「重新显示下单须知」 | 20001、10405 |

## 6. 稿上没画、实现要做的

弹层焦点进入与关闭后回到触发行，确认框按钮按动作命名；画板上的昵称、号码与缓存大小为样例，按实际值显示；退出后推送解绑（F-ACC-05）；「账号与安全 → 登录方式」（F-ACC-14）为 P1，本期不做；【撤回 AI 服务同意】一行，什么时候出只按 BR-AI-13 细则，字取 08 BR-TEXT-14 表 D「设置页撤回 AI 服务同意各键」，接口见第 4 节。

## 7. 待定与不一致

- 撤回注销后的轻提示用 `deletion.withdrawn_toast`（08 BR-TEXT-14 表 C 已登记，与站内信 DELETION_PROGRESS cancelled 同句）。
- 契约 `texts.default.json` 已收录 `settings.clipboard_auto*`、`clipboard.consent.*`、`settings.logout.*`。
- 2026-12-08 App 界面改进稿第 3 批回写（[变更记录](../../docs/changes/20261208-App界面第3批回写.md)）：剪贴板开关一行补鸿蒙永久拒绝后的引导（§2、§3，X-53）。设置页这一轮没有画板，引导在这一行里的具体落位与样式没有画，开发时按鸿蒙设置页的系统写法定、验收时补看；契约 `texts.default.json` 已有 `perm.clipboard.denied_forever`、`perm.go_settings`。
