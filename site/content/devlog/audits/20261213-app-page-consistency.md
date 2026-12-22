---
title: "凑狸 App 第 4 批设计稿 · 57 页组件一致性复核"
linkTitle: "12-13 App 逐页复核"
description: "逐页对照第 4 批交互稿与组件中心，记录按钮、菜单、弹层、状态和跨页返回的修订及浏览器实测结果。"
date: 2026-12-13
lastmod: 2026-12-22
doc_status: 快照
weight: 4
search_keywords: [凑狸, 组件中心, 通用组件, 逐页检查, 设计稿, 页面一致性, 返回交互, 运营配置]
---

> [!NOTE] 后续进展（截至 2026-12-22）
> 第 4 批稿子已经定稿。负责人 12-16 放行界面开发（[变更记录](/decisions/changes/2026-12/20261216-4-app-33445/)），截至当天，安卓仓库的 #14、#15、#17、#18、#19（12-18 至 12-19）和 iOS 仓库的 #12（12-21）已合入各自主干，鸿蒙还没有。合入主干不等于已经发给用户，也不等于验收过。
> 之后的进度看[安卓](https://github.com/haoyu8962-netizen/rebate-android/pulls?q=is%3Apr+is%3Amerged)、[iOS](https://github.com/haoyu8962-netizen/rebate-ios/pulls?q=is%3Apr+is%3Amerged)、[鸿蒙](https://github.com/haoyu8962-netizen/rebate-harmony/pulls?q=is%3Apr+is%3Amerged)仓库的合并记录。

> [!IMPORTANT] L2 · 本机交互稿
> **第 4 批的 17 个目录页和 40 个子页都能从画板打开对应组件样例。** 修订前有 14 个页面从「组件中心」跳到了「颜色与排版」，包括月度账单、授权管理和收款账号。其他页面也有错跳到相邻业务、选择行样式不同、返回丢失操作位置等问题。
>
> [逐页对照](#pages) · [检查结果](#evidence) · [组件与运营配置](/devlog/architecture/20261212-app-component-library/#ops) · [打开第 4 批交互稿](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck) · [组件中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/)

## 这次统一了什么 {#changes}

| 原问题 | 修订后 | 怎么复查 |
| --- | --- | --- |
| 多个页面各自定义按钮、行高和圆角 | 主次按钮共享 12 像素圆角、44 像素最小高度及焦点、禁用、提交中状态。底栏、搜索框和平台标志保留各自形状 | 切换[按钮状态](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#buttons.busy)，再看提现和分享页 |
| 菜单行有时像跳转，有时看不出已选项 | 选择项用勾选和文字强调，带出子页用箭头。统一弹层标题、关闭按钮和键盘返回 | 比较[商品排序](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#query.sort)、下单平台和月度账单的月份 |
| 多个入口展示同一商品时状态不同 | 共用商品报价、返利说明和收藏控件。优惠券失效后更新报价，下架后停止购买 | 从搜索收藏，再看收藏夹。尝试[券失效](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#price.expired)和下架 |
| 空列表、筛选无结果和请求失败的操作不统一 | 分开提供下一步、重置筛选、重试当前内容。足迹清空前可取消 | 从[足迹清除确认](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#saved.clear)退出，再确认清除，检查收藏 |
| 编辑、取消、返回容易丢掉当前位置 | 支持按关闭键或 Esc 退出弹层，恢复触发入口的焦点。子页返回保留原列表状态。重复点当前目录回到顶部 | 选账期进入详情再返回，或开购买弹层后按 Esc |
| 评审入口错位，窄屏横向目录可能藏住当前页 | 页面与组件状态按用途登记。目录自动显示当前项，互动卡片的圆点点击区加宽 | 从月度账单、隐私清单、邀请规则分别点「组件中心」 |

```mermaid
flowchart LR
  A[在画板打开指定页面] --> B[定位对应组件样例]
  B --> C[单独检查样式]
  B --> D[进入完整页面]
  D --> E[选择或修改内容]
  E --> F[检查返回位置和焦点]
  F --> G[切换异常样例]
  G --> D
```

**保留的业务差异**　平台入口只展示有依据的参考比例。单件商品展示预估返利金额，自购与分享收益各用相应数据。钱包的金额显隐按原有范围处理，独立交易页和收益看板继续按各自规则展示。订单尚未同步时仅提供说明，不增加按订单号查找或找回入口。

**运营边界**　沿用[组件中心配置表](/devlog/architecture/20261212-app-component-library/#ops)。运营可维护已登记的卡片内容、投放顺序、教程和邀请规则。主次按钮、弹层、错误恢复、返回路径与资格校验由客户端或业务服务负责。本轮没有新增后台开关，也没有调整结算规则。

## 逐页对照 {#pages}

每行左侧打开独立画板，第二列定位组件中心的对应样例。第三列列出复核重点。切换样例会重置演示数据，连续操作请在同一个画板内完成。跨页操作与异常分支的抽测范围见[实测记录](#evidence)。

### 画板目录的 17 页 {#main}

| 交互稿 | 组件中心样例 | 检查重点 |
| --- | --- | --- |
| [首页](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=home.member#rates) | [返利首页 · 已登录](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#home.member) | 平台显示参考比例，商品才展示单件预估返利。卡片切换有选中反馈 |
| [新手指南](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=lessons.guide#guide) | [教程与帮助 · 指南目录](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#lessons.guide) | 目录、已读进度、练习和返回位置 |
| [全部分类](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=picks.categories#categories) | [精选与清单 · 全部分类](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#picks.categories) | 大类选中态与子类搜索，返回保留大类 |
| [搜索与结果](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=query.start#search) | [搜索与筛选 · 输入](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#query.start) | 排序勾选、价格校验、收藏和单列双列切换 |
| [商品详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=price.normal#detail) | [价格与返利 · 商品报价](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#price.normal) | 优惠明细、变价确认、下架后收起购买 |
| [热销榜](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=rank.full#rank) | [热销榜 · 完整榜单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#rank.full) | 分平台选择和名次，失效商品改为找相似 |
| [活动日历](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=events.now#campaign) | [活动日历 · 进行中](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#events.now) | 月份导航、可选日期、预告与空日期 |
| [AI 助手](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=assistant.start#ai) | [AI 对话 · 快捷问句](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#assistant.start) | 推荐卡沿用当前报价，失败后可重试 |
| [我的订单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=orders.self#orders) | [订单与进度 · 自购](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#orders.self) | 平台筛选与月份共用勾选行，自购和分享订单分开 |
| [订单帮助](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=orders.help#order-help) | [订单与进度 · 订单帮助](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#orders.help) | 保留已有订单的上下文，未同步时只提供说明 |
| [月度账单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=statements.bill#bill) | [账单与流水 · 月度账单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#statements.bill) | 选择月份、切换统计口径、从订单返回 |
| [消息中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=notices.all#inbox) | [消息与未读 · 全部消息](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#notices.all) | 未读、分类切换与消息目标 |
| [我的](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=balance.me#me) | [余额与隐私 · 个人页](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#balance.me) | 头像及设置入口，查看余额与隐藏金额 |
| [我的钱包](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=balance.wallet#wallet) | [余额与隐私 · 钱包](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#balance.wallet) | 余额遮罩、异常重试与提现入口 |
| [设置](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.settings#settings) | [设置与授权 · 设置](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.settings) | 区分子页、开关与需确认的操作 |
| [分享赚 · 编辑](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=share.edit#share) | [分享赚 · 选图](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#share.edit) | 选图和排版影响预览，生成失败后可重试 |
| [帮助中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=lessons.help#help) | [教程与帮助 · 帮助中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#lessons.help) | 问题目录与答案页的返回路径 |

### 设置、隐私与服务 {#account}

| 交互稿 | 组件中心样例 | 检查重点 |
| --- | --- | --- |
| [修改昵称](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.nickname#settings) | [设置与授权 · 修改昵称](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.nickname) | 空值校验、保存与取消 |
| [更换手机号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.phone#settings) | [设置与授权 · 更换手机号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.phone) | 退出验证回上一步，未确认不改变绑定 |
| [授权管理](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.auth#settings) | [设置与授权 · 授权管理](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.auth) | 已授权和未授权的状态与动作匹配 |
| [注销账号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.delete#settings) | [设置与授权 · 注销账号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.delete) | 风险操作与普通导航分开，取消保留账号 |
| [隐私中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.main#settings) | [隐私与协议 · 隐私中心](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.main) | 个人信息、协议与清单有各自入口 |
| [用户协议](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.terms#settings) | [隐私与协议 · 用户协议](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.terms) | 阅读区域和返回入口 |
| [隐私政策](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.policy#settings) | [隐私与协议 · 隐私政策](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.policy) | 长文滚动和标题层级 |
| [个人信息收集清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.collection#settings) | [隐私与协议 · 个人信息收集清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.collection) | 长标题、清单分组、窄屏换行 |
| [第三方共享清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.sharing#settings) | [隐私与协议 · 第三方共享清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.sharing) | 清单内容与隐私中心的返回路径 |
| [通知设置](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=account.notifications#settings) | [设置与授权 · 通知设置](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#account.notifications) | 开关状态可读，切换时不进入子页 |
| [关于凑狸](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=privacy.about#settings) | [隐私与协议 · 关于凑狸](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#privacy.about) | 说明和协议入口 |
| [联系客服](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=service.normal#contact) | [客服与反馈 · 服务入口](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#service.normal) | 无法打开和复制失败时的替代操作 |
| [意见反馈](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=service.feedback#feedback) | [客服与反馈 · 意见反馈](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#service.feedback) | 输入校验、模拟提交与退出 |

### 提现、认证与流水 {#cash}

| 交互稿 | 组件中心样例 | 检查重点 |
| --- | --- | --- |
| [提现](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cashForm.entry#wallet) | [提现与认证 · 提现申请](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cashForm.entry) | 填写金额、条件校验、提交防重复 |
| [提现须知](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cash.rules#withdrawRules) | [提现进度 · 须知](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cash.rules) | 从申请页进入后原路返回 |
| [提现记录](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cash.records#wallet) | [提现进度 · 提现记录](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cash.records) | 处理阶段、时间和失败退回 |
| [余额流水](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=statements.ledger#wallet) | [账单与流水 · 余额流水](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#statements.ledger) | 记录来源、时间和查看关联记录 |
| [实名认证](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cashForm.verify#me-real) | [提现与认证 · 实名认证](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cashForm.verify) | 身份状态和验证入口 |
| [收款账号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cashForm.payee#wallet) | [提现与认证 · 收款账号](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cashForm.payee) | 保存和取消区分，未保存时返回上一层 |
| [劳务协议](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=cashForm.agree#wallet) | [提现与认证 · 劳务协议](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#cashForm.agree) | 阅读与确认分开，返回保留原流程 |

### 分享、邀请、收益与公告 {#share}

| 交互稿 | 组件中心样例 | 检查重点 |
| --- | --- | --- |
| [邀请好友](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=invite.owner#invite) | [邀请好友 · 邀请人](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#invite.owner) | 资格、活动条件、邀请码与个人结果 |
| [补填邀请码](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=invite.code#me-backfill) | [邀请好友 · 补填](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#invite.code) | 校验失败可修改，确认前能退出 |
| [分享赚 · 选品](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=share.select#shareHub) | [分享赚 · 选品](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#share.select) | 多条链接纠错，选品的报价和收藏状态与列表一致 |
| [分享链接预览](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=share.friend#share) | [分享赚 · 好友打开](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#share.friend) | 好友看到的报价与链接失效状态 |
| [收益看板](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=earnings.normal#earn-demo) | [收益看板 · 有记录](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#earnings.normal) | 按周期和来源切换，空记录、缺字段和请求失败分开 |
| [公告详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=notices.bulletin#inbox) | [消息与未读 · 公告详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#notices.bulletin) | 从消息进入正文，返回保留已读状态 |
| [邀请海报预览](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=inviteMore.poster#invite) | [邀请海报与规则 · 海报预览](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#inviteMore.poster) | 取消预览不执行发送或保存 |
| [好友打开邀请链接](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=invite.guest#invite-preview) | [邀请好友 · 好友视角](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#invite.guest) | 展示好友视角和当前活动条件 |
| [邀请好友规则](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=inviteMore.rules#invite) | [邀请海报与规则 · 邀请规则](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#inviteMore.rules) | 区分邀请关系和活动奖励 |
| [邀请奖励活动规则](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=inviteMore.reward#invite) | [邀请海报与规则 · 活动规则](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#inviteMore.reward) | 规则与海报使用同一活动内容 |
| [分享订单详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=orders.shareDetail#share-orders) | [订单与进度 · 分享订单详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#orders.shareDetail) | 分享收益、订单进度与自购详情区分 |

### 查返利、商品、订单与教程 {#detail}

| 交互稿 | 组件中心样例 | 检查重点 |
| --- | --- | --- |
| [查返利](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=parse.empty#rebateCheck) | [链接识别 · 待输入](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#parse.empty) | 编辑输入后清除旧结果，重新查询与查看商品分主次 |
| [我的收藏](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=goods.star#favorites) | [商品卡 · 收藏](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#goods.star) | 选中状态、批量管理和下架商品 |
| [浏览足迹](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=saved.history#rates) | [收藏与足迹 · 浏览足迹](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#saved.history) | 清空前确认，取消回原处，清空后保留收藏 |
| [订单详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=orders.detail#orders) | [订单与进度 · 进度](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#orders.detail) | 状态、进度和对应订单帮助 |
| [课程详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=lessons.article#guide) | [教程与帮助 · 图文教程](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#lessons.article) | 练习沿用当前商品状态，返回显示已读进度 |
| [帮助详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=lessons.answer#help) | [教程与帮助 · 问题详情](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#lessons.answer) | 答案正文、关联操作与回到问题列表 |
| [活动商品](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=events.topic#campaign) | [活动日历 · 活动商品](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#events.topic) | 从日历进入商品，返回对应日期 |
| [平台教程](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=stores.lesson#learn-jd) | [平台入口 · 京东教程](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#stores.lesson) | 从首页带入平台，教程与练习目标一致 |
| [主题清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/?layout=deck&sample=picks.budget#list-budget) | [精选与清单 · 预算清单](http://127.0.0.1:1313/apk-practice/couli-b4/batch4/library/#picks.budget) | 筛选和件数随有效报价同步变化 |

## 反向质疑区 · 如果当前思路错了，最可能在哪翻车？ {#challenge}

- 直接打开子页能显示内容，仍可能漏掉上一步传入的商品、账期或平台。复测需从真实入口进入并返回，对比操作前后的选项和位置。
- 组件单独看很清楚，放入完整页面后可能被底栏、键盘、弹层或长标题挤压。窄屏复核要滚动到最后一项，再尝试关闭。
- 一个页面可以包含多个组件。表中记录的是代表样例，不能据此认为任意状态组合、原生系统控件或真实服务已验收。

## 已实测 vs 仅静态推断 {#evidence}

| 范围 | 结果 |
| --- | --- |
| 页面逐项加载 | 在 320、390、765、1280、1440 像素窗口各打开全部 57 页，共 285 次。核对页面标识、组件链接、当前导航、底栏或返回入口、横向溢出及重复元素标识，均通过。检查范围内无浏览器控制台报错 |
| 返回与目录 | 390 像素窗口逐一点击 53 个非底栏页面的返回按钮，均回到预期上一级。4 个底栏页核对当前选中项。另在 7 种窗口宽度切换 4 个首页方案，检查目录首尾可达 |
| 组件与独立画板 | 29 组共 141 个样例，按 320、390、430 像素预览宽度分别加载，共 423 次。另将 134 个业务样例分组独立打开。未见空白、容器横向溢出或弹层末尾操作无法到达 |
| 重点交互抽测 | 排序和订单筛选，月份与账单口径切换，商品收藏、下架和优惠券失效，分享素材与邀请资格，提现校验、账号修改与取消，足迹清空，弹层焦点和键盘退出。未逐一穷举所有输入值、角色和接口组合 |
| 视觉复核 | Gemini 4 Neon 对照 1440 像素下的「下单平台」与 1280 像素下的「商品排序」真图。选中行、关闭入口与操作层级一致，最后一行未被裁切，未发现需要阻断评审的遮挡问题 |
| 尚未验证 | 本次范围为第 4 批本机交互稿。未验证真实联盟、授权、分享、资金操作及后台下发。各端的系统键盘、字体放大、读屏和深色模式需在原生实现后另行检查 |
