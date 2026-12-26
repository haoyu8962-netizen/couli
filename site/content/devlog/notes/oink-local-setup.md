---
title: 本地部署 OINK 文档站与 AI 上下文基线
linkTitle: OINK 本地文档站基线
description: 在 couli 仓库 site/ 目录下接入 OINK v1.8.0、同步规划与设计文档、生成开发线总览与校验手写页面的脚本设计、全部命令与已知限制（持续维护）。
date: 2026-12-01
lastmod: 2026-12-25
weight: 10
search_keywords: [oink, hugo, llms.txt, llms-full.txt, navigation.json, 文档站, sync-dev-lanes, check-devlog, lanes]
---

## 背景与目标 {#background}

`couli` 仓库已沉淀超过 200 份规划文档、业务规则、变更记录与页面规范，同时还有依赖 `规划/` 目录与表格结构的 `scripts/kanban.py` 看板。本轮改造的目标是：

- 在本地快速启动可搜索、可切换深浅色与外观预设、支持 Mermaid 与图表的阅读站；
- **零侵入现有仓库结构**：不动 `规划/`、`docs/`、`design/` 源文件，不破坏 `scripts/kanban.py` 与 `CLAUDE.md` 的唯一事实源规则；
- **面向 AI 上下文优化**：原生生成 `llms.txt`、`navigation.json`、各分区 `llms-full.txt` 与每页 `.md`，并提供可直接写入的开发文档与 AI 报告栏目。

## 架构设计 {#architecture}

本页是文档站脚本设计与命令的唯一出处，其他页面只放指针。

```mermaid
flowchart LR
  subgraph Sources["规划仓库本机工作树（只读）"]
    P["规划/"]
    D["docs/"]
    G["design/"]
  end
  Remote["规划仓库远端主干\n（只用来比较）"]
  Ledger["代码仓库远端主干台账\n+ couli-runs 在途状态"]

  S["scripts/sync-oink-docs.py"]
  L["scripts/sync-dev-lanes.py"]
  C["scripts/check-devlog.py"]

  subgraph Site["site/（OINK v1.8.0）"]
    Gen["content/plan, decisions, design\n（自动同步，本机 .gitignore 排除）"]
    Lanes["content/devlog/lanes.md\n（自动生成，不手改）"]
    Native["content/devlog, context, AGENTS.md\n（手写 / AI 写入，随仓库提交）"]
    Hugo["Hugo v0.171 + OINK v1.8.0"]
  end

  subgraph Outputs["人机双读产物"]
    Web["本地实时预览\n127.0.0.1:1313"]
    AI["AI 上下文产物\nllms.txt · llms-full.txt\nnavigation.json · index.md"]
  end

  P & D & G --> S --> Gen
  Remote -.->|"比较是否落后"| S
  S --> L
  Ledger & Remote --> L --> Lanes
  S -.->|"--check 调用"| C
  C -.->|"校验"| Native
  Gen & Lanes & Native --> Hugo --> Web & AI
```

## 关键设计决策 {#decisions}

| 决策项 | 选型 | 理由 |
| --- | --- | --- |
| 站点目录 | `site/` | 避开已有的 `docs/`（含 `adr/`、`changes/` 等），且与主仓库保持清晰边界 |
| 主题引入方式 | Hugo Module 固定 `github.com/pgsty/oink@v1.8.0` | 官方推荐，由 `go.sum` 锁定校验和，不把主题源码混入仓库 |
| 同步策略 | `scripts/sync-oink-docs.py` 生成到本机 `.gitignore` 排除的子目录 | 保证业务规则只在 `规划/` 维护一处，同时支持相对 `.md` 链接重写与反向链接图谱 |
| 镜像来源 | 镜像本机工作树，每次同步拿它与规划仓库远端主干比较 | 本机落后时三个分区首页提示「本站镜像落后远端主干 N 个提交」；单页源文件在远端主干上有更新版本、含未合入改动或远端还没有这份文件时，页首各有提示（front matter 带 `mirror_drift` / `unmerged_source`）；被 `.gitignore` 排除的本机专有资料另有一条说明；本机没有远端主干的提交、比较不了时，每一页页首都写「无法核对」（`source_unverified`） |
| 开发线总览 | `scripts/sync-dev-lanes.py` 生成 `site/content/devlog/lanes.md` 和负责人看的 `site/content/devlog/now.md`，每次同步都重新生成 | 会变的状态（基线、冻结名单、在途 PR、各线进度、文档体检）由脚本从台账、在途状态与远端主干生成，手写页只给链接 |
| 手写页校验 | `scripts/check-devlog.py`，由 `--check` 调用 | 把过时状态、缺强制区、断链、公开库红线交给脚本判，而不是靠人读 |
| 变更记录收录窗口 | 最新一份变更记录的日期往前 14 天，另加四份置顶，以及带日期的页面还链着的旧记录 | 置顶名单手写在脚本里：`20261114-提现免二次验证`、`20261202-首单闭环聚焦与冻结`、`20261203-后台运营增强排期`、`20261205-生产内测起单机`（后两份是验收台账当依据的）。带日期的页面记当天的事、之后不重写，所以它们链着的旧记录也留下（2026-12-22 起），免得窗口一移就断链。常驻页面链到没有置顶的记录时，`check-devlog.py` 会提醒 |
| 品牌一致性 | 复用 `design/` 的环尾 Logo、App 图标与深橙强调色 `#A83B1F` / `#F0956B` | 与 `brand.config.json` 视觉统一，且满足 OINK 对比度校验 |
| 变更记录与规格分组 | `docs/changes/` 按月份折叠，`design/specs/` 按 App / 后台分组 | 避免上百篇历史变更撑爆侧栏，提升阅读与检索体验 |
| ADR 索引 | `docs/adr/README.md` 作「ADR 架构决策」栏目的首页；每篇 ADR 头部的「标签」写进该页的 `search_keywords`（2026-12-25） | 索引两个标记之间由 `scripts/adr-index.py` 从各篇头部生成，源文件只在 `docs/adr/` 维护一处；站内搜索能按标签找到对应的 ADR |
| 搜索加权 | `/decisions/` 1.4、`/plan/` 1.3 最高；devlog 根 1.1、architecture 1.1、acceptance 1.2、audits 1.0、reports 1.0、context 1.2 | 已合并的决定与规则排在带日期的报告前面 |
{.wide}

## 常用命令 {#commands}

`--check`、`--build`、`--serve` 为互斥运行模式，`--include-archive` 与 `--no-fetch` 可与任一模式组合：

```bash {title="仓库根目录执行"}
# 仅同步（默认高信噪比现行模式：保留全部生效规划与模板、ADR、最新一份变更日期前 14 天内、置顶以及带日期页面还链着的变更，每页最多留 3 条修订），并重新生成开发线总览
python3 scripts/sync-oink-docs.py

# 校验，六种情况失败：生成页与源文件不一致；本机工作树落后远端主干，或没有远端主干的提交可比；
# 开发线总览页不存在；源文件里有渲染后会丢的文字（表格某一行的单元格比表头多，或尖括号里的占位符写在反引号外）；
# 手写页面有错误（调用 check-devlog.py）；ADR 头部字段有错或 ADR 索引没有重新生成（调用 adr-index.py --check）。
# 不写站点文件，但默认会联网把远端主干取到 .git 里的一个私有引用；加 --no-fetch 才是什么都不写
python3 scripts/sync-oink-docs.py --check

# 同步 + 监听 规划/、docs/、design/ 源文件改动 + 内存模式本地预览（默认 http://127.0.0.1:1313/）
# 带 -D：draft: true 的页面也进 llms-full.txt 与 navigation.json；
# 运行期间约每分钟重新生成开发线总览，约每 5 分钟向远端查一次新提交；
# 打开着的页面不会自己刷新（否则每次重建都会刷新所有打开的页面），看最新内容手动刷新
python3 scripts/sync-oink-docs.py --serve

# 写文档时想让浏览器随每次重建自动刷新
python3 scripts/sync-oink-docs.py --serve --live-reload

# 同步 + 生产构建（输出静态站点与 llms.txt / navigation.json / 轻量 llms-full.txt 到 site/public/）
# 产物不含草稿；site/public/ 只是最近一次构建的快照；不做断链检查，断链与手写页校验用 --check；
# 开发线总览生成失败时不构建，退出码非 0
python3 scripts/sync-oink-docs.py --build

# 不联网，只按本机已有的远端提交比较（可组合任一模式）；与 --check 合用时什么都不写，没有写权限的检出上也能跑
python3 scripts/sync-oink-docs.py --check --no-fetch

# 临时切回全量历史归档（可组合 --check / --build / --serve）
python3 scripts/sync-oink-docs.py --include-archive --serve

# 单独校验手写页面（Hugo 读不了的 front matter、doc_status、五块必备内容是否有正文、已合并却写成未合并的 PR、
# 找不到的基线提交、草稿超过 7 天、标着现行却 14 天没改、站内链接与锚点（含生成文件与相对链接）、定稿页链到草稿页、
# 常驻页面链到窗口里的变更记录、四列以上的表误用 {.fields}、个人本机绝对路径与网络地址）
python3 scripts/check-devlog.py

# 单独生成开发线总览（--no-fetch 不联网；--stdout 只打印；--check 只报告镜像是否落后）
python3 scripts/sync-dev-lanes.py
```

## 已知限制 {#limitations}

- **哪些入库、哪些不入库**：`site/` 下的手写页面（`devlog/`、`context/`、`AGENTS.md`）、站点配置与布局，以及 `scripts/sync-oink-docs.py`、`scripts/sync-dev-lanes.py`、`scripts/check-devlog.py` 和三份测试，2026-12-10 起随规划仓库提交。同步生成的 `content/plan/`、`content/decisions/`、`content/design/`、`content/devlog/lanes.md`、`content/devlog/now.md`、`data/mirror.json` 与构建产物由 `.gitignore` 排除。应用安装包研究资料（`devlog/apk-practice.md`、`static/apk-practice/` 与 `docs/guides/apk-practice/`）按负责人 2026-12-10 的决定只留本机：同样由 `.gitignore` 排除，本机站点照常能看，页首标「本机专有资料」。
- **编辑与历史菜单按远端主干上核实过的路径显示**。镜像的来源尚未合并或无法核实时，页面带 `unmerged_source` 或 `source_unverified`，不显示这两项操作。手写页只有列在 `data/mirror.json` 的 `native_on_remote` 清单中才显示。远端清单暂时不可读时，预览会重试。不同收录范围的常驻预览需要分开目录，临时构建结束后，原预览会恢复自己的页面和总览。
- **侧栏的根要各栏目自己声明**：五个栏目首页的 front matter 都带 `sidebar_root_for: self`（`plan/`、`decisions/`、`design/` 由同步脚本写入，`devlog/`、`context/` 手写）。少了它，那个栏目的页面左侧显示的是全站目录（五个栏目并列），不再是本栏目的目录树。新增一级栏目时记得加。不属于任何栏目的文档页现在只有 `/agents/`：`hugo.yml` 写了 `docs_sidebar_root: home`，它左侧显示全站目录；不写这一项，主题会退回到 `docs_section` 指的「规划与规则」。主题在全站目录上方仍会放一个标着第一个栏目名字的切换框，`project.css` 第 11 条把它收了起来。
- **横向滚动的表靠两处提示**：正文栏放不下的表在表内横向滚动。macOS 平时不显示滚动条，所以 `project.css` 第 10 条让这类表下面一直显示一条细滚动条（Chrome、Safari、Edge 有效；Firefox 仍按系统设置，可能不显示），并给右上角的「展开表格」按钮加上「展开」两个字。很长的表滚动条在表的最下面，表头那里能看到的提示只有按钮和被截住的那一列。
- **主题里一条样式规则会拖慢图表**：OINK v1.8.0 的 `experimental-presets.css` 里，Ink 预设给博客和书页首字下沉的那条规则在 `:is()` 里嵌了 `:has()`。Chromium 因此每插入一个节点就重算整页样式，`规划/12` 这样的大页约 29 毫秒一次；Mermaid 量文字时每段文字插入一次，一张时序图约 10 秒，期间页面卡住。本站没有博客和书页，这条规则不起任何样式作用，所以 `site/layouts/_partials/hooks/head-end.html` 在页面加载时把它从样式表里去掉（2026-12-10 实测：单次插入约 1.3 毫秒，同一张时序图约 0.65 秒）。只去这一个选择器：主题以后要是把它和别的选择器并成一条规则，别的照留。升级主题后如果图表又变慢，先看这条规则是不是换了写法；还没有报给主题上游。
- **镜像读本机工作树**：`/plan/`、`/decisions/`、`/design/` 的内容来自本机工作树，不是远端主干；只有页首没有镜像提示时才等于本机最近一次取到的远端主干，有提示时以 `git show origin/main:<路径>` 为准；本机一个远端提交都没有、比较不了的时候每一页也有提示，不会悄悄当成基线。取不到远端（断网、凭据失效、`--no-fetch`）时比较用的是上一次取到的提交，镜像页不多出提示，开发线总览页首会写明，见[读取顺序](/context/agent-workflow/#read-order)。现状见[开发线总览](/devlog/lanes/#baseline)。
- **`--build` 的产物里，定稿页链到草稿页的链接打不开**：正式构建不含草稿。`check-devlog.py` 对这类链接给提醒（不算错误：本机预览带草稿，链接是通的）；目标页定稿、去掉 `draft` 后提醒自动消失。
- **体检脚本不是 YAML 解析器，也不跑 Hugo**：它查得出没有结束的 `---`、不是「键: 值」的行、该加引号没加的值这类常见写错；日期和顶层的键按本站的写法约定判（日期只写 `2026-12-10` 这一种，键用普通文字，见[工作流 §六](/devlog/workflow/#checks)）；嵌套里更偏门的 YAML 写法是否能构建，以 `python3 scripts/sync-oink-docs.py --build` 的结果为准。下面是已知读不准的写法，2026-12-11 最后一次自检逐条拿真实 Hugo 对过：
  - **Hugo 构建失败、体检不报**（`--build` 当场能看到）：多行普通值（如 `description`）里出现注释行、下面又接一行缩进的续写；方括号或花括号列表里该加引号没加的单项（以反引号、`@`、`%`、`#`、`!`、`|` 开头，连续的逗号，没有定义的别名），体检只核对括号是否配对；锚点写在注释、块标量正文或标签后面时，引用它的别名；块标量（`|`、`>`）里比第一行正文缩进得浅的行；写成花括号的 `cascade`（`cascade: {date: …}`）里的日期。
  - **Hugo 能构建、体检多报**：引号或括号收尾后紧跟 `#`（`x: "a"#c`，在 `#` 前加一个空格就不报）；列表项的短横后面用制表符；结束行写成四个以上短横（`----`）；`description` 第一行缩进 4 格以上（页面上显示成代码块，体检仍按正文查尖括号）。
  - **栏目 `cascade`**。体检读取本页无条件块映射、列表项及其 `params` 中的发布日期、到期日和草稿值。本页直接填写的同名键优先。多条无条件级联取先给出的值，同一条中 `params` 的值优先于直接写在该条下的同名键。上级栏目传给子页的值、指定目标的规则和花括号写法还需要核对 Hugo 产物。
  - **标题与锚点**：用 `===` / `---` 画底线的标题只认顶格、单独一行文字的，写在引用块或列表项里、或者上面连着几行文字的认不出，链到它的锚点会得到一条不该有的提醒（本站标题都用 `#` 写）。体检推算的锚点有几种写法与 Hugo 生成的不同：标题里用下划线写的强调、结尾的一串 `#`、`&amp;` 这类实体、会被排成长破折号的 `---`；链到这类标题时在标题后面写 `{#id}`。
  - **生成页和输出格式**。体检按 Hugo 的 HTML 链接检查源文件、根目录回退和主题资源，其余相对地址按页面发布位置解析。Markdown 副本和全文包可能保留原链接，需另行核对。`outputs` 的非空列表覆盖站点默认值，空列表沿用默认值。自定义地址用 `.html` 结尾时只开 HTML 输出，避免不同格式写入同一个文件。核对镜像页锚点前先比对来源路径和内容摘要，缺页或摘要不符时提醒无法核对。总览生成时使用本轮标题，独立体检读取磁盘上的总览。
  - **站内链接**。只查行内写法 `[文字](目标)`，引用式链接（`[文字][名]`）和 HTML 的 `<a href>` 不查。文件名或目录名里空格以外的标点和全角空格，Hugo 会去掉或换成连字符，体检仍按原字符拼地址，链到这类页面可能误报；文件名只用小写字母、数字和连字符。
  - **结论提示块有没有内容**，只看里面有没有字母或数字：只写 `&nbsp;` 这类显示为空白的实体、一条分隔线或一个空链接，会被当成有内容；用反斜杠转义的 `\<!-- … -->` 在页面上是看得见的文字，体检却当成注释、报「没有内容」。
  - **删除线**：体检只认成对的两个波浪线（`~~文字~~`）。页面上两个单独的波浪线之间的文字也会被划掉（`~已合并~`，以及一段里两处「1~2 天」这样的范围之间），体检不认这种写法，里面的话照常读：单个波浪线多半是范围，认了它反而会把看得见的字读丢。状态词后面紧跟波浪线（`~~~在途~~~`、`\~~在途~~`）时，体检不把它当成对前面 PR 的说法，不报。嵌套的删除线、长短不一的标记（`~a~~`）、转义反斜杠后面的结束符，体检读到的文字可能和页面不同，状态词恰好落在这些地方时可能多报或漏报。
  - **开发线总览的链接**：总览页给手写页面拼链接时，front matter 的 `url` 里带大写字母、或文件名带空格的页面会拼错；现在没有这样的页面。
  - 键里用 `\u` 转义拼出来的 `description` 不当成摘要查。
- **尖括号里的占位符会被当成 HTML 标签**：站点配置开着 `unsafe: true`（表格里的 `<br>` 要用），写在反引号外的 `<platform>` 在页面上不显示，没闭合的 `<code>` 会让它后面的整页变成等宽字。2026-12-11 全站爬出 10 页有这个问题（8 页丢字、2 页整页变样），源文件已改；两条校验命令现在都查这一条，写法见[写作格式](/context/writing-for-oink/#angle-brackets)。
- **本机预览含草稿**：`--serve` 带 `-D`，草稿页与定稿页一起进机器可读产物，页面上没有草稿标识；区别见 [Agent 接入指南](/context/agent-workflow/#serve-vs-build)。
