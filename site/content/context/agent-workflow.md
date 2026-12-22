---
title: AI Agent 上下文接入指南
linkTitle: Agent 接入指南
description: 介绍如何通过开发线总览、navigation.json、llms.txt、轻量全文包与单页 Markdown 与 AI 高信噪比协作，以及本机预览与正式构建的差别。
weight: 20
lastmod: 2026-12-10
search_keywords: [llms.txt, llms-full.txt, navigation.json, markdown, agent, prompt, lanes]
---

OINK 在构建和本地预览时会自动把整套站点发布成机器友好的纯文本与 JSON，无需额外 API 或解析 HTML。本站默认采用**高信噪比现行模式**，保留 `规划/00` §7 登记的全部生效资料，自动过滤早期已回写的历史变更、旧调研快照与古早修订墙，避免 AI 误读已作废的旧口径。

## 读取顺序 {#read-order}

本页是 Agent 读取顺序的唯一出处，[AGENTS.md](/agents/) 与 [AI 上下文中心](/context/) 只放指针。

1. **看基线与镜像是否落后**：读 [`/devlog/lanes/index.md`](/devlog/lanes/index.md) 的「基线」一节，确认本机规划工作树是否落后远端主干、代码仓库对齐到哪个规划版本。
2. **定位页面**：用 [`/navigation.json`](/navigation.json) 查全站五个分区的逐页目录树（`/llms.txt` 另列 `/plan/` 全部规则页与各分区全文包入口）。
3. **读已合并决议**：读 [`/decisions/llms-full.txt`](/decisions/llms-full.txt)。它镜像的是本机工作树，只有页首没有「落后远端主干」「源文件未合入」或「无法核对」提示时，才等于本机最近一次取到的远端主干（什么时候取的，看第 1 步那一页的页首）；有提示时以 `git show origin/main:<路径>` 为准。
4. **按需读单页**：核对具体业务规则、数据契约或页面规格时，读对应页面的 `/<路径>/index.md`，同样先看页首有没有镜像提示。
5. **报告只作背景**：`/devlog/` 下的报告、评审与方案只作背景，先看 front matter 的 `doc_status`（现行 / 快照 / 已被取代）与 `draft`；报告里写成「待合并」的提案在合入主干前不算已生效的放行范围。
{.steps}

> [!IMPORTANT] 站内镜像不等于远端主干
> `/plan/`、`/decisions/`、`/design/` 镜像的是本机工作树 `HEAD`，只有它与 `origin/main` 同步时才等于已合并基线。同步脚本每次都拿本机工作树与规划仓库远端主干比较：本机落后时，三个分区首页出现「本站镜像落后远端主干 N 个提交」的提示；某一页的源文件在远端主干上有更新版本、含有未合入的改动、或远端主干上还没有这份文件，该页页首各有提示（front matter 带 `mirror_drift` / `unmerged_source`）；被 `.gitignore` 排除、只留本机的资料（如应用安装包研究）页首写的是「本机专有资料，不进远端主干」；本机没有远端主干的提交、比较不了时，每一页页首都写「无法核对这一页是不是已合并的基线」。现状见[开发线总览](/devlog/lanes/#baseline)。
>
> 比较的对象是**本机最近一次取到的**远端主干，不是远端此刻的内容。断网、凭据失效或同步时加了 `--no-fetch`，镜像页页首不会因此多出提示：这时只有[开发线总览](/devlog/lanes/)页首会写明：拉取失败时页首写「本次拉取远端失败，用的是本机已有的提交」，并有一条「数据源告警」（`--serve` 预览期间，下一次拉取成功之前的各次刷新写「最近一次拉取远端失败」；同一进程早先成功拉到过的，会带上那一次的时间）；没有去拉时写「本次没有拉取远端」。所以页首没有提示，说明的是这一页与那一次取到的远端主干一致；要确认远端此刻的内容，联网后重新同步，或 `git fetch` 之后读 `git show origin/main:<路径>`。

## 机器可读端点一览 {#endpoints}

默认本地预览监听 `http://127.0.0.1:1313/`（也可通过 `--bind` / `--port` 自定义，同步服务会自动对齐 `baseURL`）；执行 `--build` 后磁盘产物位于 `site/public/`：

| 入口 | 相对路径 | 磁盘产物路径（`--build` 后） | 覆盖范围与用途 |
| --- | --- | --- | --- |
| **开发线总览** | `/devlog/lanes/`、`/devlog/lanes/index.md` | `site/public/devlog/lanes/index.md` | 脚本生成的现状视图：基线与镜像是否落后、冻结名单、编排线、在途 PR、各线进度、近期合并、文档体检；读取顺序第 1 步 |
| **全站逐页导航树** | `/navigation.json` | `site/public/navigation.json` | 五个分区的完整逐页索引（查 `design/specs/`、`decisions/`、`devlog/` 单页首选） |
| **规划清单与包入口** | `/llms.txt` | `site/public/llms.txt` | 展开 `/plan/` 全部规划与业务规则页 + 顶层分区与轻量全文包清单 |
| Agent 精简入口 | `/agents/index.md` | `site/public/agents/index.md` | 一页纸的读取顺序要点、权威边界与指针 |
| 单页纯 Markdown | `/<页面路径>/index.md` | `site/public/<页面路径>/index.md` | 精准读取单个规则/契约/规格页（纯 Markdown 无 HTML 外壳，含反链） |
| **ADR 与近期变更包** | `/decisions/llms-full.txt` | `site/public/decisions/llms-full.txt` | 本机工作树的决议镜像（ADR + 窗口内与置顶的变更 + 模板 + 品牌接入），与 `origin/main` 同步时才等于已合并基线 |
| 开发与报告全文包 | `/devlog/llms-full.txt` | `site/public/devlog/llms-full.txt` | 阶段盘点、深核报告与开发笔记（须看各页 `doc_status`、`draft`，并核对报告内标注的提交基线与 PR 合并状态） |
| AI 上下文全文包 | `/context/llms-full.txt` | `site/public/context/llms-full.txt` | 项目权威地图、Agent 接入指南与 OINK 写作速查 |
{.wide}

`/plan/` 与 `/design/` 不出全文包（`/plan/llms-full.txt`、`/design/llms-full.txt` 不存在），按单页读取。

> [!TIP] 为什么不对 `/plan/` 开启巨型全文包？
> 现行 `规划/` 合计超过 200 万字，远超常规模型上下文窗口，所以按[读取顺序](#read-order)先定位、再按需读取对应规则页的 `/plan/.../index.md`。如需临时同步历史全量归档，可运行 `python3 scripts/sync-oink-docs.py --include-archive --build`。

## 本机预览与正式构建的差别 {#serve-vs-build}

| 项目 | 本机实时预览（`--serve`） | 正式构建（`--build`） |
| --- | --- | --- |
| 草稿页 | 带 `-D`，`draft: true` 的页面也进 `llms-full.txt` 与 `navigation.json`，HTML 页上没有草稿标识 | 不含草稿 |
| 产物位置 | 内存渲染，不写 `site/public/` | 写入 `site/public/`，它只是最近一次构建的快照 |
| 开发线总览 | 运行期间约每分钟重新生成，约每 5 分钟向远端查一次新提交 | 构建前同步时生成一次 |
| 浏览器自动刷新 | 默认关：打开着的页面不会自己刷新，手动刷新才看到最新内容；加 `--live-reload` 打开 | 不适用 |
| 断链与手写页校验 | 不做 | 不做；断链与手写页校验用 `--check` |
{.wide}

引用 devlog 结论前先看该页 front matter 里有没有 `draft: true`。命令全集与脚本设计见 [OINK 本地文档站基线](/devlog/notes/oink-local-setup/#commands)。

## 三种常用喂上下文方式 {#usage-patterns}

### 1. 给本地编程 Agent（Claude Code / Codex / Antigravity） {#local-agents}

```text {title="提示词示例：高信噪比上下文接入"}
先读 /devlog/lanes/index.md 的「基线」一节，确认本机镜像没有落后远端主干；
再用 /navigation.json 定位页面，读 /decisions/llms-full.txt 掌握决议
（页首有「落后远端主干」或「源文件未合入」提示时，以 git show origin/main:<路径> 为准），
然后按需读取具体业务规则的 /plan/08-rules/<主题>/index.md 核对口径后开始实现。
（本地服务 http://127.0.0.1:1313/，或 --build 后的磁盘路径 site/public/）
如需参考 /devlog/reports/，先看该页 doc_status 与 draft，并核对其标注的提交基线与 PR 合并状态。
完成后，把改动总结与验证结果写入 site/content/devlog/reports/<YYYYMMDD>-<主题>.md
（未定稿可先标 draft: true）。
```

### 2. 把伴生文档站变成负责人 ↔ Agent 的沟通界面 {#live-dashboard}

1. 终端保持运行 `python3 scripts/sync-oink-docs.py --serve`（默认监听 `http://127.0.0.1:1313/`）。
2. 架构方案、对抗评审、验收台账与阶段总结不再散落为终端长文本，按[目录路由表](/devlog/workflow/#where-to-write)写入 `site/content/devlog/` 对应子目录。
3. 重要任务完成后由 Gemini 4 Neon 撰写或更新伴生文档，调用命令（含 PATH 与 `--add-dir`）见[交付规范 §三](/devlog/workflow/#gemini-doc-writer)，必备项见[硬标准](/devlog/workflow/#doc-quality-bar)（含反向质疑区与证据边界表）。
4. 文件落盘后 Hugo 在内存里重建，打开着的页面不会自己刷新：负责人手动刷新一下，再看左侧目录、右侧大纲、中间对比表与架构图定夺或打回，无需逐行翻代码。想让页面自动刷新，启动时加 `--live-reload`。
{.steps}

### 3. 单页复制给网页版对话助手 {#copy-markdown}

在任意文档页标题行右侧点击页面操作菜单中的 **复制 Markdown**，即可获得去除 HTML 外壳与古早修订墙的纯净现行源码与反链列表，直接粘贴进对话框。
