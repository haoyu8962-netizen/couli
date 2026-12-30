# Couli 仓库审查地图

基线为 `0e13ef07535ec7f329d82fd1f78c83847cfe9178`，分支为 `docs/oink-site-freshness-20261210`，取样日期为 2026-12-12（北京时间）。按这个提交的文件和行号审查，不拿本机上次取得的主干代替工作树。结果见 [FINDINGS.md](FINDINGS.md)。

**本库能运行的业务**包括规划与工程看板、待决事项分拣、文档镜像和体检、品牌资源生成与静态交互演示。后端、管理端、正式 H5 与原生客户端由其他仓库提供。本库没有实际登录服务、订单落库、结算账本或联盟回调处理器。预览页中的订单、余额与 AI 响应都是样例。

## 1. 从哪里开始读

| 入口与位置 | 谁调用、做什么 | 依赖、输入与产物 |
| --- | --- | --- |
| [根说明](../README.md)、[协作说明](../CLAUDE.md)、[规划总览](../规划/00_总览与决策.md) | 定义各目录用途、运行方式与事实来源。根目录早期 PRD 为历史参考 | 规划 04 提供契约说明，08 管业务取值，09 记录能力证据，10 是验收用例。它们可成为工具输入，不能证明相应服务已经实现 |
| `.claude/launch.json`、`scripts/kanban.py:1665` | 启动本机看板或执行 `--check`、`--json`、`--export` | Python 3.9+ 标准库、Git、规划表、可选代码台账及运行目录。默认本机 8766 端口，`--fetch 0` 关闭拉取 |
| `scripts/kanban/index.html`、`scripts/kanban/kanban.js:765`、`scripts/kanban/kanban.css` | 加载看板、筛选、查看明细和下载任务 CSV | 原生 DOM 和 Fetch。在线使用两个 JSON 路由，单文件快照从 `#board-data` 读取 |
| `scripts/jev-triage.py:357` | 独立 CLI 将看板 JSON 中的负责人待决项分流 | `--dry-run` 只写请求预览。正常模式通过标准库 HTTP 客户端请求 Jev，保存成功、失败和统计。脚本不回写规划 |
| `scripts/sync-dev-lanes.py:1089` | 独立刷新开发线总览，也由文档同步器调用 | 复用看板，结合本地 Git、运行状态、编排开关、可选的 `gh` 查询及文档体检，生成 `site/content/devlog/lanes.md` |
| `scripts/sync-oink-docs.py:2064` | 默认同步，或执行 `--check`、`--build`、`--serve` | Python、Git、POSIX 文件锁。构建/预览额外需要 Hugo 和 Go 模块。`--no-fetch` 使用本地已有引用 |
| `scripts/check-devlog.py:2143` | 独立体检手写页，也为总览和同步检查提供结果 | 读 Markdown、站点资源、镜像地址、已知 Git 事实。输出文本或 JSON，出现 ERROR 时退出 1 |
| `site/hugo.yml`、`site/go.mod`、`site/go.sum` | 站点默认简体中文、上海时区、主题和输出格式 | 声明 Go 1.27.4 和 OINK v1.8.0。站点覆盖主题的页面操作菜单、来源条、表格与头部脚本。首页和页脚使用 `site/data` |
| `scripts/sync-brand.py:437`、`brand.config.json` | 校验并生成两份受版本控制的品牌产物，`--check` 仅读取和比对 | 标准库，依赖令牌、基础 CSS、HTML 入口及登记的素材与文档。输出 `design/tokens/variables.css`、`design/brand/brand-config.js` |
| `design/brand/index.html:39-41` | 本地文件或静态服务器打开，先载入配置，再绑定素材，最后运行演示 | 原生 JS 和 CSS。历史交互验证脚本接受 Playwright 的 page 参数，页面自身无构建工具依赖 |
| `.githooks/pre-commit:3-8`、`.gitleaks.toml`、`.gitignore` | Git 提交时调用已配置的本地钩子，转交暂存区检查，透传退出状态 | 依赖 Git 与 gitleaks。忽略清单区分本机资料、缓存、站点镜像、总览和导出快照 |

## 2. 调用链与数据边界

```mermaid
flowchart TD
  P["规划表与 design/README.md"] --> B["kanban.Board.get"]
  E["外部 Git 台账与运行状态"] --> B
  B --> UI["HTTP 看板或单文件 HTML → CSV"]
  B --> J["看板 JSON → Jev 分拣 → 结果文件"]
  B --> L["sync-dev-lanes.collect"]
  G["Git 提交与引用"] --> L
  G --> S["sync-oink-docs"]
  M["本地规划、docs、design"] --> S
  N["site/content 手写页"] --> C["check-devlog"]
  S -->|"镜像地址清单"| C
  C -->|"体检结果"| L
  C -->|"表格及正文检查"| S
  L --> H["Hugo + OINK"]
  S -->|"三分区、素材、mirror.json"| H
  N --> H
  H --> O["HTML、Markdown、导航与全文包"]
  T["品牌配置、令牌与基础 CSS"] --> A["sync-brand"]
  A --> D["静态 App 演示"]
  A -->|"variables.css"| UI
```

### 看板与分拣

1. `Repo.ref`（`scripts/kanban.py:315–331`）按提交时间在 `refs/kanban/main` 与 `origin/main` 中选择，缺少两者才退到 HEAD。`--local` 只改变规划读取方式。代码库和运行目录由参数、`COULI_CODE_REPO`、`COULI_RUNS_DIR` 或同级目录决定。
2. `Board.get → Docs.use → build`（1525–1585、1260–1503）将文档表格转成周、阶段、任务、规则、能力和待办。工程侧读取 `ops/tasks`、提交标题、运行中的 state 与 claims，经 `join_ledger`（601）合成父子任务。接口、验收 CSV 与 `SPEC_REF` 单独计数。计划、已合并与已验收各有自己的来源。
3. `handler_for`（1602）提供 `/api/version` 和 `/api/board`。JS 的 `tick → load → apply → render` 约每两秒检查变化。另一条路径经 `export_html`（1645）内联数据、样式、脚本和 Logo。两者共用筛选、详情和 `downloadCsv`（JS 612）。
4. Jev 从 `--json` 导出的 `open_items` 选择负责人待决项。`scripts/jev-triage.py:155–191` 用 `select → default_of → state_of` 组成问题上下文。正式路径经 `triage → ask → checked → route → summary → save`（232–354）关联原条目、默认方案、概率、路由和错误。分流结果为 `auto`、`review` 或 `risk_or_manual`。试排模式在网络调用前保存请求预览并返回。

| 输入事实 | 决定哪个输出 | 需要分别核对的状态 |
| --- | --- | --- |
| 05 主任务、整改键、排期 | `tasks[]`、阶段和开发线 | 派工、作废、文档完结、实际工程拆分 |
| 工程台账、提交标题、认领与心跳 | `ledger.entries`、`ledger.orphans`、`tasks[].ledger` | 原始状态、由主干提交补正的状态、是否仍有人处理、依赖是否完成 |
| 00、06、08、12 的决策与默认值 | `open_items`、负责人清单、Jev 试排 | 已结案、同题引用、等待实测、需本人确认或可交给代理 |
| 09 能力与验证计划、10 用例和工程侧验收 CSV | 能力卡、验证任务、必过数、总览验收记录 | 规划中写有用例、启用条件满足、已有实际验收证据 |

### 文档镜像、体检与发布

1. `sync-oink-docs.main → refresh_lanes → sync-dev-lanes.refresh → collect → render → write_page`。总览复用 `kanban.Board`，另读编排状态、近期提交及 PR，并调用 `site_urls` 和 `doc_health`。总览的任务取自提交视图，镜像正文取自本地文件。二者可处于不同版本。
2. `apply_sync → build_target_files → collect_doc_specs / mirror_state → transform_body → render_front_matter`。默认收录现行规划、ADR、模板、置顶变更及按最新记录计算的近期变更和设计页。归档模式扩大清单。脚本重写链接、处理修订说明，管理 `site/content/{plan,decisions,design}`、`site/static/synced-assets` 与 `site/data/mirror.json`。手写页与总览有各自的写入者。
3. `check-devlog.load_pages → parse_page` 读取首页、AGENTS、context 和 devlog，跳过生成的总览。`gather_facts` 从看板的 Git 接口与同步器的地址清单构建外部事实。`run` 逐页校验元数据、状态、必备内容、引用、链接与渲染。同步器也直接复用正文检查。三个脚本用 `importlib` 延迟加载同级脚本，函数复用不等于反复执行 CLI。
4. `--check` 比对预期文件、镜像基线、总览存在性与手写页错误。`--build` 先生成总览，在同步锁内调用 Hugo。预览 `--serve` 带草稿，另有源文件监视与总览刷新线程。模板从 `source_path`、页面标记及 `mirror.json` 决定是否给出编辑和历史链接。生产输出位于 `site/public`，含单页、导航树与按分区配置的全文包。

### 品牌和演示

`build_outputs → flatten_tokens → dark_blocks → write_outputs` 解析令牌、语义别名和资源相对路径。生成 CSS 同时提供给演示和看板。`window.COULI_BRAND → apply-brand.js → preview.js` 将语义角色赋给 CSS 变量，绑定主题、资源和色值，再由内存状态与导航栈驱动搜索、AI、订单、钱包等演示。没有支付请求或持久化账务。

## 3. 互斥审查单元

按 `git ls-tree -r --name-only 0e13ef0` 建清单。下表每行派一名独立审查者。**39 份源码、模板、测试和配置共 15,953 行，每份只归一个单元**。花括号逐项展开，路径相对仓库根。测试单元读对应实现以确认断言是否掩盖真实行为。允许追读调用方和被调方，不重复计入文件覆盖。

| 单元 | 完整阅读的文件 | 文件数 / 行数 | 审查重点 |
| --- | --- | ---: | --- |
| U01 | `scripts/kanban.py` | 1 / 1718 | 规划表解析、Git 读取、任务状态、版本缓存、HTTP 与快照 |
| U02 | `scripts/kanban/{index.html,kanban.js,kanban.css}` | 3 / 1664 | 加载、切页、筛选、明细、导出与异常恢复 |
| U03 | `scripts/jev-triage.py` | 1 / 437 | 入选、默认方案、响应校验、分流、失败结果及退出码 |
| U04 | `scripts/{sync-dev-lanes.py,test-sync-dev-lanes.py}` | 2 / 2064 | 状态来源、依赖、时效、汇总、页面写入和对应测试 |
| U05 | `scripts/sync-oink-docs.py` | 1 / 2265 | 选页、链接、转换、源文件版本、增删、构建与预览 |
| U06 | `scripts/test-sync-oink-docs.py` | 1 / 679 | 同步断言与真实构建入口的差异、错误路径和隔离 |
| U07 | `scripts/check-devlog.py` | 1 / 2157 | 元数据、日期、地址、正文及各检查的错误传播 |
| U08 | `scripts/test-check-devlog.py` | 1 / 1576 | 测试页面、模拟事实和真实校验结果的一致性 |
| U09 | `site/{hugo.yml,go.mod,go.sum,assets/css/project.css,data/footer/zh.yaml,data/home/zh.yaml}` 和 `site/layouts/{_markup/render-table,_partials/actions/page-urls,_partials/hooks/head-end,_shortcodes/source-bar}.html` | 10 / 667 | 主题覆盖、输出格式、导航、来源及菜单 |
| U10 | `scripts/sync-brand.py`、`brand.config.json`、`design/tokens/{design-tokens.json,foundations.css,variables.css}`、`design/brand/brand-config.js` | 6 / 2281 | 配置校验、令牌、主题、资源和两份生成物 |
| U11 | `design/brand/{index.html,preview.css,apply-brand.js,preview.js}` 与 `design/brand/evidence/v{5,6,7,8}-check.js` | 8 / 340 | 交互状态、导航、示例数据、定时器与历史脚本 |
| U12 | `.claude/launch.json`、`.githooks/pre-commit`、`.gitleaks.toml`、`.gitignore` | 4 / 105 | 启动参数、钩子命令接线、错误返回与生成目录约定 |

**另有 474 份输入、资料和占位文件**，包括 348 份 Markdown、61 个 PNG、35 个 SVG、16 份文本记录和 14 个目录占位。它们按下表唯一归档，做输入结构、引用与生成结果核对。业务规则全文、历史评审观点及图片像素不计作逐行代码审查。

| 归属 | 除上表源码外的路径 | 数量 |
| --- | --- | ---: |
| U01 | `规划/**`、`design/README.md` | 36 |
| U05 | `docs/**`、`design/{specs,ui-rules,wireframes,references}/**` | 257 |
| U07 | `site/content/**` 下的手写源页 | 31 |
| U09 | `site/assets/images/**`、`site/static/**` | 4 |
| U10 | `design/{app-icon,colors,icons,illustrations,logo,posters,splash,store,tokens}/**` 中余下的资料与资源 | 75 |
| U11 | `design/brand/**` 中余下的演示素材、历史记录与截图 | 62 |
| U12 | 根目录的 9 份 Markdown | 9 |

核对方法为展开源码路径，检查每项在基线树中恰好出现一次，再将剩余路径按输入表归组。两组交集为空，合计 513 项，无漏项。生成后受 Git 跟踪的 CSS 与 JS 已包含在 U10。未跟踪的本地图标工程、忽略目录、其他检出、外部依赖源码及独立仓库均不扩入基线。

## 4. 独立横切复查

每条链另派一名审查者，只核查模块边界。以下链路会再次经过前述文件，不增加源码覆盖数。

| 链路 | 追踪路线 | 要核对的事实 |
| --- | --- | --- |
| X01 | Git 引用 → 看板与镜像基线 → 总览与菜单 | 提交选择、未知与未合并状态能否如实传递 |
| X02 | 台账、提交和在途状态 → 父子任务 → 看板与开发线总览 | 已合并、过期、作废、依赖就绪等口径是否一致 |
| X03 | 规划原表 → 待决清单 → Jev 请求与分流 → 结果文件 | 是否漏项、串项、丢默认方案或把失败当成功 |
| X04 | 源 Markdown → 镜像路径与改写 → Hugo 产物 → 链接检查 | 页面、锚点与资源是否能从实际产物找到，体检是否如实报告 |
| X05 | 配置、令牌与素材 → 两份生成物 → 演示、看板与 HTML 快照 | 生成检查通过后两个消费者是否都能使用实际资源和语义值 |
| X06 | 文档与状态变动 → 监听、同步、清理 → 预览和生产输出 | 新增、修改、删除、切换模式与失败重试后是否还有旧内容 |

## 5. 复核交接

12 个单元各由一名审查者完整阅读，分批并行。6 条跨模块链各由另一名审查者独立追踪。单元初审提出 88 个候选，横切审查提出 48 个，主审另补 8 个。全部 144 个编号交给同一名未参加初审或横切审查的复核者。最终条目与原编号的对应关系见 [候选编号对照](FINDINGS.md#trace)。

验证使用基线源码、回归测试、临时 Git 仓库、最小样例和隔离的构建产物。Jev、工程状态和外部 PR 采用离线替身。防护相关检查限于入口接线、缺失依赖和错误传播，未开展攻击性测试或漏洞挖掘。具体环境及例外见 [验证记录](FINDINGS.md#verification) 和 [未覆盖范围](FINDINGS.md#limits)。
