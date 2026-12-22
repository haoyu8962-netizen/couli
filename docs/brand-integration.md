# 凑狸品牌接入

2026-10-01。现有第二版 Logo、语义配色和设计令牌作为项目当前采用基线，本次整理接入入口与维护方式，不改变视觉方案。2026-10-04 令牌升到 v0.3.0（设计方向第三轮：App 页面底、返利强调、来源标签、图片占位），接入方式不变。2026-10-18 令牌升到 v0.4.0：全部颜色令牌与 `shadow.card` / `shadow.floating` 带深色取值（其余复用 `value`）、新增组件令牌（规划/00 D35），生成 CSS 多出两个深色块，接法见 §7。2026-11-05 令牌升到 v0.5.0：新增标题前平台文字标签的实底色 `color.platform.tag.*` 与商品主图浮层控件底 `color.overlay.on-image`（商品详情 v3，[变更记录](changes/20261105-商品详情v3定稿.md)），接入方式不变。2026-11-25 令牌升到 v0.5.3：App 页面底与同层级的次要分组、待定浅底、图片占位、禁用底、描边改为近中性取值，令牌名不变（[变更记录](changes/20261125-App页面底改近中性.md)），接入方式不变。2026-12-18 令牌升到 v0.5.4：新增首页叠卡插画底 `color.deck.*`（只加键、不改已有值），接入方式不变。当前仓库是规划、设计素材和品牌展示页仓库；本仓库内的消费方是 `design/brand/index.html`；三端、H5 与后台已在各自代码仓库接入令牌（位置见 §4），三端的 App 图标与 Logo 也已接入（2026-12-22 核对）。代码接入不等于商店提交或真机验收完成。

## 1. 入口与唯一来源

从根目录 [brand.config.json](../brand.config.json) 进入品牌配置。它登记名称、素材路径、令牌源、语义别名和展示页输出位置，**不另存一套色值**。中文名为「凑狸」，英文名为 `Couli`（2026-10-06，`englishName`）；Slogan 仍未定，`tagline` 保持 `null`。

| 位置 | 职责 | 编辑方式 |
| --- | --- | --- |
| [brand.config.json](../brand.config.json) | 品牌名称、资产与文档入口、语义角色到令牌路径的映射 | 修改路径或映射；金额、状态规则不放这里 |
| [Logo SVG 源文件](../design/logo/source/) | 图形、横版、竖版、单色与反白标志 | 编辑矢量源；尺寸、留白与字体来源见 [Logo 规范](../design/logo/README.md) |
| [Logo PNG 导出](../design/logo/export/) | 位图消费文件 | 从相应 SVG 重新导出，不以改 PNG 替代源文件修改 |
| [design-tokens.json](../design/tokens/design-tokens.json) | 语义颜色、字体、尺寸、状态等令牌的唯一机器数值源；颜色与阴影的浅色值在 `value`、深色值在 `dark` | 修改值或语义时先改这里（改颜色两套都要给）；版本由 `metadata.version` 标识 |
| [foundations.css](../design/tokens/foundations.css) | H5 可选基础控件样式源，同步时追加进生成 CSS | 手写维护；只消费语义令牌，不再定义另一套品牌色；消费端不必单独加载 |
| [sync-brand.py](../scripts/sync-brand.py) | 根据根配置和令牌源生成 H5 消费文件 | Python 3.9+ 标准库脚本，支持生成与只读漂移检查 |
| [variables.css](../design/tokens/variables.css)、[brand-config.js](../design/brand/brand-config.js) | 生成的 CSS 变量、浏览器品牌配置 | 不直接编辑；通过同步脚本更新 |
| [配色规范](../design/colors/colors.md)、[令牌规范](../design/tokens/README.md) | 使用边界、对比度记录、格式及单位映射 | 解释源数据；与源变动同步，不成为第二套可编辑数值源 |

语义别名用于说明用途，例如主行动、价格、待结算和成功状态；它们指向 JSON 中的令牌路径。组件消费对应的语义名，不把当前颜色名称当成业务状态。

## 2. 当前展示页如何消费

```text
brand.config.json
  ├─ 资产路径、品牌信息与语义映射
  ├─ tokens.source → design-tokens.json
  └─ tokens.foundations → foundations.css
             ↓ scripts/sync-brand.py
  design/brand/brand-config.js + design/tokens/variables.css
             ↓
  design/brand/index.html
```

展示页加载生成的品牌配置和一份 `variables.css`，按根配置引用 Logo、图标与语义颜色；基础控件样式已追加在该 CSS 中，消费同一组变量。展示页跟随系统深色（`<meta name="color-scheme" content="light dark">`），色块与状态标签随 CSS 变量换值，横版 Logo 在深色下换反白版（`data-brand-asset-dark`），色值卡同时显示浅 / 深两个值。配置由本地文件生成，不依赖远程主题服务、运行时联盟数据或生产账号。已有方向示意继续使用虚构商品和订单数据，不代表完整 App 已实现。

在仓库根目录运行：

```sh
python3 scripts/sync-brand.py
python3 scripts/sync-brand.py --check
python3 -m http.server 8765 --bind 127.0.0.1 --directory design
```

随后打开 [本地品牌展示页](http://127.0.0.1:8765/brand/index.html)。`--check` 只核对源与生成物是否一致，不写文件，也不代替视觉和无障碍检查。浏览器直接打开 HTML 时同样使用已生成的本地配置；不要求浏览器自行读取仓库根 JSON。

## 3. 修改与校验流程

1. **选择唯一源**：更换素材路径或名称改根配置；改名称时同步令牌文件的 `metadata.name`，校验器会拒绝两者不一致。改变令牌值改 `design-tokens.json`；改变标志轮廓改 SVG 源文件。不要直接改生成 CSS / JS 来修正展示效果。
2. **同步说明和导出**：令牌变化时维护版本及相关描述，并更新配色规范中的受影响对比度记录（浅色 §3.1、深色 §3.2 各一张表）。Logo 变化时重新导出对应 PNG；若背景或图形色变化，按素材规范同步 SVG / PNG。同步脚本不代替矢量编辑或位图导出。
3. **生成消费文件**：运行 `python3 scripts/sync-brand.py`，查看生成物差异；再运行 `python3 scripts/sync-brand.py --check` 检查漂移。
4. **查看实际效果**：在展示页检查 Logo 比例、色块、按钮与状态标签，浅色与深色各看一遍（系统外观切换，或在 `<html>` 上临时加 `data-theme="dark"`），不能出现一半深一半浅或不可读；并按 [令牌验收说明](../design/tokens/README.md#验收与来源) 检查文字放大、键盘焦点和非颜色线索。改变素材时另查小尺寸与不同背景；改文档不能代替这些检查。
5. **记录采用版本**：代码工程锁定采用的源版本，按工程的契约发布流程更新消费方；不让各端从浮动文件自行取值。

品牌配置只控制视觉和资产引用。业务文案、金额口径、订单归属、授权与资金状态继续引用 `规划/08_业务规则/`；本次接入不增加 MVP 能力。

## 4. 后续代码工程的接入位置

以下均来自 [前端架构 §2、§3.4、§8、§10](../规划/03_前端架构.md)，对应工程都已创建并接入令牌（2026-12-22 核对，未真机验收）。

| 工程位置 | 接入方式 |
| --- | --- |
| `rebate-platform/contracts/design-tokens.json` | 接收当前令牌源的固定版本快照，不手工维护另一套数值；令牌版本与来源提交记在同仓的 `contracts/README.md` |
| `rebate-platform/packages/ui-tokens/scripts/generate.ts`、三个原生仓库各自的 `tools/codegen/gen.py` | 按锁定版本产出各端令牌资源，并查生成物漂移 |
| `rebate-platform/packages/ui-tokens` | 输出 H5 / 后台消费的 CSS 变量与 Tailwind 预设，供 `apps/h5` 等工程使用 |
| `rebate-ios/Packages/DesignSystem/` | 将固定契约版本映射到 SwiftUI 颜色、文本样式、间距和组件；字号响应 Dynamic Type |
| `rebate-android/core/designsystem/` | 将同版令牌映射到 Compose 主题、尺寸与字体单位，并核对字号缩放 |
| `rebate-harmony/common/designsystem/` | 将同版令牌映射到 ArkUI 资源与常量，并核对字号缩放 |

原生工程按现有 `contract.lock` 锁定契约版本；契约发布与 `SPEC_REF` 的规则见前端架构 §2 及 [开发协作 §5](../规划/11_开发协作与自主推进.md)。本仓库同步脚本目前只生成品牌展示页所需的 CSS / JS，Swift、Kotlin、ArkTS 与 Tailwind 的生成器在各代码仓库（见上表）。

资产也按固定版本随各端构建交付；Logo SVG 的路径引用不等于平台工程已能直接加载该格式。具体资源转换、密度、缓存与打包在真实工程中实现和验证，不在此创建空工程冒充接入。

## 5. Logo、系统图标与主题边界

Logo 用于页面和品牌传播，系统 App 图标有独立的背景、留白、图层和平台资源要求。使用 [Logo 规范](../design/logo/README.md) 选择横版、竖版或图形；系统启动器使用 [App 图标规范](../design/app-icon/README.md) 中的对应素材，不能把横版 Logo 当作系统图标，也不能将展示页的模拟圆角写回提交源文件。

UI 跟随系统深色（规划/00 D35，接法见 §7）；App 图标的 dark / tinted 构图独立于 UI 主题，不是「App 内已支持深色」的证据。分层源素材和 Icon Composer 导入记录不代表已交付 `.icon` 文件、系统材质效果或真机验收；三端工程的图标资源已接入（BRAND-01，2026-10-19，代码已合并）。当前完成与待验证范围以 App 图标规范为准。

## 6. 语义和可访问性

实际令牌值以 JSON 唯一源为准；语义使用说明与对比度计算记录见 [配色规范](../design/colors/colors.md)，单位、字号和基础控件约定见 [令牌规范](../design/tokens/README.md)。接入时特别保留：

- 主色用于主要行动；普通小字或链接使用文字语义令牌，不能直接复用主按钮底色。
- 价格通过文字层级突出；返利金额与其标签使用返利强调语义（`color.rebate.*`，2026-10-04 设计方向第三轮，见[变更记录](changes/20261004-设计方向第三轮.md) §1）；「预估中」「等待结算」状态标签使用待定语义，只有已结算 / 已完成使用成功语义；错误同时给出原因与可执行的恢复入口。
- App 页面用 `color.background.canvas`，管理后台页面用 `color.background.admin-canvas`；平台来源标签用 `color.source.*`（白底、描边、中性文字），图片占位用 `color.background.placeholder`。2026-11-05 起标题前的平台标签改为实底文字标签，底色用 `color.platform.tag.*`、字用 `color.text.inverse`（规划/03 §10.1、§10.2 `PlatformBadge`「标题标签形态」，[变更记录](changes/20261105-商品详情v3定稿.md)），`color.source.*` 白底描边只留给标题前以外的来源标识（如有）；商品主图上的浮层控件底用 `color.overlay.on-image`（规划/03 §10.2 `ProductGallery`）。组件只引用令牌名，不从变更记录或画板抄色值。
- 状态保留可读文字与图形线索，颜色不是唯一信息；焦点环、状态徽标和装饰分隔线各有用途。
- 控件保持足够的命中区；字体响应用户缩放，禁用态使用真实禁用行为；强制颜色样式只是回退，不等于已通过系统测试。
- 工程接入后继续验证大字号、读屏、键盘 / 辅助输入、对比与真实素材叠加，以及各平台真机效果。展示页检查不代替这些验收。

## 7. 深色接入

令牌 v0.4.0 起（2026-10-18，规划/00 D35），每个颜色令牌与 `shadow.card` / `shadow.floating` 在唯一源里带 `value`（浅）与 `dark`（深）两个值（`shadow.none` 与尺寸类不带 `dark`，读不到时回退 `value`）；语义令牌名只有一套，组件只引用令牌名、不写死色值、不判断主题，业务代码不感知主题。本节只写接法与指针，各端的实现由规划/05 DS-02 交付，三端、H5 与后台代码都已读浅、深两套取值（2026-12-22 核对；iOS 整 App 仍锁浅色，等 DSX-127），**不代表已真机验收**。

| 消费端 | 接法 | 指针 |
| --- | --- | --- |
| 生成 CSS | `scripts/sync-brand.py` 输出 `:root` 浅色块 + `@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) }` + `:root[data-theme="dark"]` 两个同值深色块（只覆盖带 `dark` 的令牌，`color-scheme: dark`）；`--check` 校验两个深色块与 JSON 一致 | [variables.css](../design/tokens/variables.css) |
| H5 / 后台 | 默认跟随系统；App 内 H5 由宿主在 `<html>` 写 `data-theme` 与原生同主题；后台经 antd `ConfigProvider theme` 映射同一套取值、优先级最低 | 规划/03 §8.1、§9.1 |
| iOS | 令牌颜色不进 Asset Catalog：`gen.py` 生成 `DesignTokens.colors`（`value`）与 `colorsDark`（`dark`），视图经 `CouliColor` 按令牌名取动态颜色；正式包现锁浅色，等 DSX-127 | 规划/03 §3.4、[令牌规范](../design/tokens/README.md#浅--深两套取值与各端消费) |
| Android | Compose 两套 ColorScheme 取自生成的 Kotlin 令牌；`values/`、`values-night/` 只放窗口底色，`values/` 另有启动图标底色 | 同上 |
| 鸿蒙 | `resources/base/element/color.json` 与 `resources/dark/element/color.json` 同名资源；八位色与 Android 一样换成 `#AARRGGBB` | 同上 |
| 契约快照 | `contracts/design-tokens.json` 是含 `dark` 字段的固定版本快照，供 H5 与后台生成；三个原生仓库不经它，由各自的 `contract.lock` 直接锁本仓库的令牌源 | 规划/03 §10.1 |

验收：组件两态截图（规划/03 §10.2），关键页深色可读与对比度（规划/10 AC-S1-185），对比度数值记录在 [配色规范 §3.2](../design/colors/colors.md#32-深色2026-10-18)。
