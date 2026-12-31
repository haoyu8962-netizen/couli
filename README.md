# 凑狸

<img src="design/logo/source/logo-horizontal.svg" width="280" alt="凑狸 Logo">

凑狸的规划与设计仓库。当前项目采用第二版「环尾」品牌方案，包含 Logo、语义配色、设计令牌和可交互展示页。后端、H5 与管理后台在独立的 `rebate-platform` 仓库开发，三端原生在各自的仓库开发；实际完成度以代码主干、工程台账与验收证据为准。

## 品牌入口

根目录的 [brand.config.json](brand.config.json) 是统一配置入口：登记品牌名称、Logo / App 图标路径、令牌来源和颜色语义。实际素材保留在根目录下的 `design/`，每种内容只维护一份源文件。

| 内容 | 项目内位置 | 使用说明 |
| --- | --- | --- |
| 品牌统一配置 | [brand.config.json](brand.config.json) | 文件路径相对仓库根目录；颜色角色引用令牌路径 |
| Logo SVG | [design/logo/source/](design/logo/source/) | 图形、横版、竖版、单色、反白；[使用规范](design/logo/README.md) |
| Logo PNG | [design/logo/export/](design/logo/export/) | 2048px 宽的透明底导出 |
| 系统 App 图标 | [design/app-icon/](design/app-icon/) | 方形底图、透明分层与外观构图；系统接入说明在目录内 |
| 语义配色 | [design/colors/colors.md](design/colors/colors.md) | 主行动、价格、待定、成功、警告、错误的边界与对比度 |
| 设计令牌唯一数值源 | [design/tokens/design-tokens.json](design/tokens/design-tokens.json) | 颜色、字体、间距、圆角、阴影、焦点、交互、动效与组件令牌；版本与个数见 [令牌说明](design/tokens/README.md) |
| H5 样式 | [design/tokens/variables.css](design/tokens/variables.css) | 自动生成的 CSS 变量与基础控件样式 |
| 跨端接入指南 | [docs/brand-integration.md](docs/brand-integration.md) | 现有页面用法、修改流程与各工程接入位置 |

## 生成、校验与预览

在仓库根目录运行，依赖 Python 3.9+ 标准库，无需安装前端依赖：

```sh
python3 scripts/sync-brand.py
python3 scripts/sync-brand.py --check
python3 -m http.server 8765 --bind 127.0.0.1 --directory design
```

打开 [品牌与交互展示页](http://127.0.0.1:8765/brand/index.html)。也可以直接打开 [design/brand/index.html](design/brand/index.html)；品牌配置通过本地生成的 JavaScript 加载，不需要在线 API。

修改颜色、字号或尺寸时先改令牌 JSON，修改资源选用或颜色角色时改根配置，再运行生成与校验命令。`--check` 只检查，不修改文件；发现资源缺失、无效令牌或生成物漂移时返回非零退出码。基础控件规则维护在 [foundations.css](design/tokens/foundations.css)，会合入生成的 `variables.css`。不要直接编辑生成文件。

展示页的 Logo、下载链接、图标外观、色块和复制色值读取统一配置；页面与交互样式消费同一套 CSS 令牌。历史评审稿与证据保留在 `design/brand/`，不作为当前数值源。

令牌源有浅 / 深两套取值（每个颜色的 `value` 与 `dark`，v0.4.0，2026-10-18），生成的 `variables.css` 含深色块，展示页跟随系统深色；三端与 H5 开发时一起支持深色（规划/00 D35），各端接法见 `design/tokens/README.md`；三端、H5 与后台代码都已接入（2026-12-22 核对，未真机验收），其中 iOS 整 App 仍锁浅色，等 DSX-127。图标的深色 / 单色构图独立于 UI 主题；系统材质、原生辅助功能和真机验收仍在后续工程阶段完成。中文品牌名为「凑狸」，英文名为 Couli（2026-10-06），Slogan 待定。

## 规划与任务看板

本机看板：把 `规划/` 里的任务表、待补信息、业务规则、平台能力验证，和代码仓库 `rebate-platform` 的工程台账合在一个页面上看。依赖 Python 3.9+ 标准库，不装别的东西：

```sh
python3 scripts/kanban.py
python3 scripts/kanban.py --check --local
python3 scripts/kanban.py --export ~/Desktop/couli-board.html
```

打开 [http://127.0.0.1:8766/](http://127.0.0.1:8766/)。页面分规划完成度、开发任务看板、待办与未决、平台能力验证、任务清单（可导出 CSV）几页；来源一有变化，页面两三秒内自己更新，不用刷新。

- **读的是各仓库的远端主干。** 规划文档、工程台账和客户端提交都经 git 读各自的远端 `main`，所以 PR 一合并看板就跟着变，本机检出落后也不影响。默认每 5 分钟把规划、代码和三个客户端仓库的远端 `main` 拉到各自的私有引用 `refs/kanban/main`，不动任何分支、`origin/main` 和工作区文件；`--fetch 0` 关闭拉取，只用本机已有的提交。
- **`--local` 看还没合并的改动。** 加上它，规划文档改读脚本旁边的本机文件，改一个字页面就变；台账仍读远端主干。
- **任务的状态不写在规划里。** 任务清单取自 [规划/05 §3](规划/05_里程碑与任务拆分.md#3-按线任务清单)，状态由台账 `ops/tasks/*.yaml` 和运行目录 `couli-runs` 的在途状态合出来。「现有拆分都已合并」只说明台账里现有的拆分都合并了，整项任务是否完成看验收记录。例外是 §3.11 设计标准整改：编号是整改计划的键、对不上台账，看板把它读成「DSX」一条线，台账有拆分之前，状态取自该表「周」列里手写的待排、进行中、已完成、等负责人。
- 代码仓库和运行目录默认取本仓库的同级目录 `../rebate-platform`、`../couli-runs`，可用 `--code-repo`、`--runs-dir` 改；找不到时页面会写明读不到台账、开发状态未知。
- **客户端任务（APP、HM）看提交标题。** 三个客户端仓库没有台账，看板读代码仓库同级目录下 `rebate-ios`、`rebate-android`、`rebate-harmony` 的远端 `main`：标题以任务编号开头（或括号里以编号开头）的代码提交算证据，只有测试或文档的不算。该有的端都有，显示「客户端主干已有代码」；只有部分端有，算进行中。鸿蒙任务在 05 里写了「同 APP-xx」的，也认那个编号。这只说明主干上有代码，不代表做完。
- **认领过期不等于没人做。** 认领 20 分钟不续就算过期，但脚本链跑长步骤时不续认领；任务目录近 90 分钟还在写文件的，会标「仍有运行记录，接手前先核实」。
- `--check` 解析一遍并打印各项计数：本仓库的整张表、小节或关键列读不到、规划仓库的远端拉取失败时打印 `WARN` 并返回非零（个别列改名有时只表现为数字变化，改表头后对照计数看一眼）；`NOTE` 只是提示（状态文字没能归类、表格某行少了格，以及其他仓库和运行目录的问题，如台账里的任务编号在 05 里找不到、拉取失败），不影响退出码，所以旁边有没有代码仓库，通过与否都一样。`--check`、`--json`、`--export` 运行前也会先拉取一次，不想联网就加 `--fetch 0`。
- 状态文字按开头的词归类（已定、待确认、进行中等），归不了类的按待办计并列在提示里。有状态列的条目，详情里显示文档原文；所在的表没有状态列的，会标明是看板归纳的。

除 `--export` 指定的文件外，看板不写规划仓库里的任何文件；快照里有本机路径和台账内容，导出到仓库外面。页面样式取 [设计令牌](design/tokens/variables.css)，脚本与页面在 [scripts/kanban.py](scripts/kanban.py)、[scripts/kanban/](scripts/kanban/)。

## 规划文档的大小

规划文件的开头（第一个小节之前）只放这份文件是什么、怎么用、现在什么状态，变更说明不写在那里；此前在开头独立成段的说明已原样移到各文件末尾的「附：历次变更说明」，不再追加（[规划/00 §8](规划/00_总览与决策.md#8-变更流程)）。各文件第一段来源说明里串写的历史这次没有动。开头和附录各有两个上限（字数、以日期开头的段数，一行计一段），逐个文件登记在 [scripts/doc-limits.json](scripts/doc-limits.json)：

```sh
python3 scripts/check-doc-size.py
python3 scripts/check-doc-size.py --report
python3 scripts/check-doc-size.py --tighten
```

不带参数时检查工作区里全部规划文件，超限或登记文件缺失、写坏时返回 10。提交钩子（`.githooks/pre-commit`）用 `--staged` 检查暂存区：这次提交改到的规划文件、以及这次改了上限的文件，超限就拦；别的文件原本就超限的（合并带进来的）只提示、不拦；登记文件被删或写坏也拦；没有 python3、脚本自己出错或工作区里缺了这个脚本，不拦，只提示一句。`--report` 只报数、不判失败：各文件、最长的行、每条业务规则（规则一览的一行加细则）的字数，这三项暂时没有硬上限。`--tighten` 把登记的上限调低到现在的大小，不会调高。

换个写法也算变更说明：

- 日期写成 `2026-12-24`、`2026/12/24`、`2026年12月24日`、`2026-1-2` 都算；前面带列表符号、序号、引用符号，或写在表格第一列、加粗、加括号，同样算。
- 第一个正文小节之前的「修订记录」「更新日志」一类标题，或以日期开头的标题，不算正文小节，它和它下面的内容都算开头。写在后面的，「修订记录」「2026-12-24 更新」一类标题下面以日期开头的段计入附录的段数（标题自己带日期的也算一段）；「2026-10-05 新增资料」这种不是讲变更的标题按普通小节算。
- 附录的标题改了名、检查脚本找不到它，也判超限；确实归档了附录的，运行 `--tighten` 更新登记。

合并、变基、摘取：有冲突的合并解决后提交，走 `pre-commit`；没有冲突、自动生成合并提交的 `git merge` 走 `.githooks/pre-merge-commit`，只查字数、不重扫密钥，原样取自对方分支的文件只提示、不拦。快进合并（包括 `git pull` 快进）、没有冲突的变基和摘取，Git 不运行这些钩子，GitHub 网页上的合并也不运行：做完要手工运行一次不带参数的 `python3 scripts/check-doc-size.py`，超限的先改好再推送。

提交时用哪一份钩子由该检出的 `core.hooksPath` 决定。指向主检出 `.githooks` 的工作树，用的是主检出里的那一份：钩子改动合并后，要等主检出更新到新的主干才生效；钩子再去运行正在提交的那个工作树自己的检查脚本，分支上还没有这个脚本的不检查。

上限不为放进变更说明而调高。手改登记文件调高只用于三种情况，并在 PR 说明里写理由：开头里「这份文件是什么、怎么用」确实要写长；给文件改了名（把原来那一项的键改成新路径）；修订附录里的错字或链接后变长。

## 文档、脚本与页面的一致性检查

以前出过的错各写成一条检查，由 `scripts/check.sh` 带着跑（CI 同样），也可以单独运行：

```sh
python3 scripts/check-refs.py
python3 scripts/check-code.py
python3 scripts/test-pages.py
```

- `check-refs.py`：编号、章节、锚点、文件路径指向不存在的东西，汇总与条数对不上，变更记录没登记，表格多格、裸尖括号等网页会吞掉的写法。每条规则对应的错写在脚本开头。`docs/changes/` 等历史记录可以提到已经搬走的东西。
- `check-code.py`：`scripts/` 里的 Python 不许再犯的几种写法。确有理由的，在那一行上面写 `# lint: 规则名 原因`；理由失效后这条注释本身会报错。
- `test-pages.py`：用无界面的 Chrome 打开看板和品牌预览实际操作，页面脚本报错也算失败。检查内容在 [scripts/page-checks/](scripts/page-checks/)。本机没有 Chrome 就跳过，CI 上没有则判失败。

新修一个错，先问哪条规则能拦住它，再考虑单独的测试；加规则时同时在对应的 `test-check-*.py` 里埋一处错。

## 架构决策记录

重要技术决定各写成一篇 ADR，放在 `docs/adr/`；[索引](docs/adr/README.md) 可以按编号、维度、时间线、状态、标签和取代关系查。索引里两个标记之间的部分由脚本从每篇 ADR 的头部（状态、日期、维度、标签、摘要、取代、被取代）和「演进」表生成，不手改：

```sh
python3 scripts/adr-index.py
python3 scripts/adr-index.py --check
python3 scripts/adr-index.py --json
```

第一条重新生成索引；`--check` 不写文件，头部缺字段、状态或维度不在登记范围、取代关系没有两边都写、索引没有重新生成时返回非零，`python3 scripts/sync-oink-docs.py --check` 也会调用它；`--json` 把各篇的元数据打印出来，供脚本或代理检索。新写一篇照 [docs/templates/adr.md](docs/templates/adr.md)。业务规则的取值不进 ADR，仍只在 `规划/08_业务规则/` 维护。

## 运行记录的备份

`couli-runs`（交接、公告、任务书、评审结果）不在 git 里，误删或清空就找不回来。下面这条先备份一次，再装上每晚 04:30 的自动备份：

```sh
python3 scripts/backup-runs.py --install
```

备份放在个人文件夹的 `couli-runs-backup.noindex`，一天一个文件夹，留最近 14 份；要找回文件，直接从里面拖出来。它和原件在同一块磁盘上，防误删，不防磁盘坏。停掉用 `--uninstall`。

## 项目文档

- [规划总览与已确认决定](规划/00_总览与决策.md)
- [架构决策记录（ADR）索引](docs/adr/README.md)
- [循序推进的开发顺序](规划/05_里程碑与任务拆分.md#01-按依赖推进与分段验收)
- [2026-10-04 项目阶段核查（版本快照）](docs/research/20261004-项目阶段核查与执行建议.md)
- [开发计划与 Claude Code 接入步骤](规划/05_里程碑与任务拆分.md#310-本批规划的开发接入)
- [花卷云功能整理与收益优先级](docs/research/20261004-花卷云迭代功能收益评估.md)
- [文章方法对照与页面任务做法](docs/research/20261005-文章方法对照.md)
- [前端架构与设计系统](规划/03_前端架构.md)
- [品牌与设计素材清单](design/README.md)
- [业务规则索引](规划/08_业务规则/README.md)
- [开发协作规则](规划/11_开发协作与自主推进.md)

有效业务规则以 `规划/` 为准；早期 PRD 与评审文件在 [_archive/](_archive/README.md)，只作历史参考。
