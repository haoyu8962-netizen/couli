---
title: 伴生文档站交付规范与反馈循环约束
linkTitle: 记录规范与约束
description: 定义「Loop Engineering 风险分级反馈循环 + 防三债（意图/理解/认知投降）+ 伴生文档站沟通界面 + Gemini 4 Neon 撰稿把关 + 文档生命周期与防过时」的项目硬约束。
date: 2026-12-04
lastmod: 2026-12-10
weight: 10
search_keywords: [规范, 约束, gemini, neon, agy, 伴生文档站, 撰稿, 审美, 审查, 反馈循环, 认知投降, 理解债务, 意图债务, doc_status, 后续进展, 生命周期, 防过时]
---

> [!IMPORTANT] 核心原则：用强反馈循环 + 伴生文档站对抗 AI 编程三债
> 本规范对应根目录 `CLAUDE.md`「反馈循环、三债防护与伴生文档站约束」一节（2026-12-04 负责人确认；截至 2026-12-10 该节尚未合入 `origin/main`，以合并后的版本为准）：
> - **伴生文档站即负责人与 Agent 的默认沟通界面**：架构方案、对抗评审、验收台账与版本演进必须按目录树落盘 `site/content/devlog/`，代码不必逐行阅读，思路不对在浏览器扫一眼即打回重写；
> - **研发信任锚点从「人眼看代码」转向「风险分级反馈循环 + 真实闭环证据」**，严防三种隐性债务：**意图债务**（没写清边界靠猜）、**理解债务**（代码膨胀超出人类消化）、**认知投降**（看测试变绿就闭眼合并）。

## 一、三债防护与风险分级反馈循环（Loop Engineering） {#loop-and-debts}

### 三种隐性债务的对治机制 {#three-debts}

| 隐性债务 | 典型症状 | 凑狸硬机制 |
| --- | --- | --- |
| **意图债务（Intent Debt）** | 业务目标、约束与历史决策散落对话，Agent 每轮都在靠猜 | 规则唯一源在 `规划/08` + 已合并决议包 `/decisions/llms-full.txt`；编码前方案先落 `devlog/architecture/` |
| **理解债务（Comprehension Debt）** | PR 与画板产出速度远超人脑消化速度，心智模型滞后 | 完成后强制由 **Gemini 4 Neon** 把 diff 压缩成对比表、Mermaid 架构图与演进时间线落盘 `devlog/` |
| **认知投降（Cognitive Surrender）** | 看到单测变绿或 AI 总结写得顺滑就闭眼点 Merge，放弃独立判断 | 强制每篇重要文档写**「反向质疑区」**与**「已实测 vs 仅静态推断隔离表」**；L3 高风险必须拿真实环境闭环证据 |
{.wide}

### 风险分级反馈循环（L1 / L2 / L3） {#risk-tiers}

```mermaid
flowchart TD
  Start["新任务 / 变更进入"] --> Tier{"按风险分级"}
  Tier -->|"L1 低风险\n文案 / 配置登记 / 只读页 / 工程默认值"| L1["单测 + 1 轮核查\n直接按保守实践落地\n不打扰负责人，文档记一行"]
  Tier -->|"L2 中风险\n新页面 / 跨模块契约 / C1 运营增强"| L2A["先写 devlog/architecture/\n方案对比表 + Mermaid 图"]
  L2A --> L2B["方案页落盘供负责人随时审阅\n(不等确认即开工；打回则返工)"]
  L2B --> L2C["Codex 安全测试 +\nGemini 4 Neon 防飘逸与真图审美\n(最多 2 轮封顶)"]
  Tier -->|"L3 高风险\n资金分佣 A4 / 提现打款 / 月结入账 /\n订单归属 / 授权与合规红线"| L3A["严格评审 (Codex + Gemini)\n+ 业务算例与状态迁移核对"]
  L3A --> L3B["真实环境 / 真机闭环取证\n(严禁拿 Mock 变绿或原型 10 轮当完成)"]
  L1 --> Doc["Gemini 4 Neon 落盘伴生文档\n(含反向质疑区 + 证据隔离表)"]
  L2C --> Doc
  L3B --> Doc
```

> [!NOTE] 负责人 2026-12-10 裁定：一般业务改动的评审最多 2 轮，Codex 之外加 Gemini 4 Neon 把关
> - 此前本节与 规划/11 §3.5「评审分三档」对不上：本节 L2 写两家把关、最多 2 轮，规划/11 写一轮、一家，也没有 Gemini 的角色。负责人 12-10 回「最多 2 轮」，并选把 规划/11 一并改成一致：§3.5 的「一轮」档改为「两轮」档，§1.1 补上 Gemini 4 Neon 把关，见[变更记录](/decisions/changes/2026-12/20261210-gemini-d77ac/)。
> - 没有动的：严格档仍走 RV2 全流程，重要功能 PR 开出前的 Gemini 4 Neon 把关照根 `CLAUDE.md` 另做；门禁没改之前以门禁为准。
> - 两套分级的归类不完全相同（例如文案在本节算 L1，在 规划/11 §3.5 归「两轮」档）。任务归哪一档、谁评审、评几轮，以 规划/11 §3.5 按任务 `paths` 命中的最严一档为准；本节管的是方案页、真实证据和伴生文档怎么做。

## 二、写什么、放哪里（目录路由表） {#where-to-write}

| 内容类型 | 唯一落盘目录 | 站点展示入口 | 谁维护 |
| --- | --- | --- | --- |
| 生效规划、业务规则（`BR-xxx`）、架构与契约 | `规划/` | [规划与规则](/plan/)（自动同步） | 规划会话按 `CLAUDE.md` 维护 |
| 永久技术栈决议（ADR）、改变已确认决定的变更记录 | `docs/adr/`、`docs/changes/` | [架构与变更](/decisions/)（自动同步） | 拍板后正式回写并提 PR |
| 品牌令牌、三端 UI 规范与页面规格 | `design/` | [品牌设计与页面](/design/)（自动同步） | 画板定稿后同步入库 |
| **编码前架构方案、方案对比与读模型设计** | `site/content/devlog/architecture/` | [架构方案](/devlog/architecture/) | L2/L3 编码前沉淀供审阅或打回 |
| **Codex / Gemini 安全审计、防飘逸与审美评审记录** | `site/content/devlog/audits/` | [审计与评审](/devlog/audits/) | 评审完成后同步归档台账 |
| **首单闭环（`A1–A19`）与阶段验收证据追踪** | `site/content/devlog/acceptance/` | [验收台账](/devlog/acceptance/) | 每次关键推进/实测后更新 |
| **阶段汇报、深核盘点、运营差额与版本演进总览** | `site/content/devlog/reports/` | [阶段报告](/devlog/reports/) | 阶段完成由 Gemini 4 Neon 撰写 |
| **本地搭建、联调排障与工具笔记** | `site/content/devlog/notes/` | [实现笔记](/devlog/notes/) | 随时沉淀 |
| 会变的状态：开发线、在途 PR、镜像是否落后、文档体检 | 不手写；`scripts/sync-dev-lanes.py` 生成 `site/content/devlog/lanes.md`（已 gitignore） | [开发线总览](/devlog/lanes/) | 脚本，不手改（见 [§六](#lifecycle)） |
{.wide}

## 三、完成后由 Gemini 4 Neon 撰稿与把关的标准命令 {#gemini-doc-writer}

每当 Claude / Codex 完成一项**重要方案设计、阶段性实现 PR 交付、对抗审查收口或里程碑变更**后，必须触发 **Gemini 4 Neon（`gemini-4-neon-xhigh`）** 撰写或更新伴生文档：

```bash {title="标准调用命令：在 couli 仓库根目录执行，任务完成后调用 Gemini 4 Neon 撰稿"}
PATH="$HOME/.gemini/bin:$PATH" agy -p \
  --model gemini-4-neon-xhigh \
  --add-dir "$PWD" \
  --add-dir "$PWD/../rebate-platform" \
  --add-dir "$PWD/../couli-runs" \
  "请作为凑狸伴生文档站撰稿与把关专家，阅读本次变更的 git diff / 测试记录 / 真实截图，按 site/content/devlog/workflow.md 规范在 site/content/devlog/<architecture|audits|acceptance|reports>/<YYYYMMDD>-<slug>.md 撰写（或更新）中文文档。硬性要求：1）开头用 [!IMPORTANT] 结论先行并标明风险分级（L1/L2/L3）；2）必须包含结构化对比表与 Mermaid 架构或演进图；3）必须包含「反向质疑区：如果当前思路错了，最可能在哪翻车？」与「已实测 vs 仅静态推断隔离表」防认知投降；4）严格脱敏（不含第三方真实网址/账号/经营数据/密钥/个人绝对路径）；5）不改动规划原文。"
```

> [!TIP] 只读对抗审查与前端真机/真浏览器审美把关模式
> 仅需 Gemini 4 Neon 做**防飘逸审查**或**前端审美把关**（不改文件）时，加上 `--mode plan --sandbox` 参数，只输出 `P0 / P1` 清单；**单张 PR 最多审 2 轮即收口**，严禁陷入无限抠像素或静态展示框死循环。
>
> **前端 / 界面改动送审前的 4 步硬门槛**（吸收自通用护栏实践，适用于 `apps/admin`、`apps/h5` 及三端页面）：
> 1. 先跑通代码仓统一验证命令（如 `pnpm run verify:fast`）；
> 2. **真实启动应用**（不是只跑 JSDOM 单测或静态 HTML）；
> 3. **实际操作一遍改动处**（点击表单提交、筛选切换、高风险确认弹窗、异常状态分支），确认**浏览器 Console 0 报错**与网络请求形状符合契约；
> 4. 截取 **1440px 与 1280px** 真实渲染截图，连同源码与 Console 检查结论一起交给 `gemini-4-neon-xhigh` 做审美把关。

> [!NOTE] 关联参考
> - 凑狸代码仓现有门禁与红黄绿分区只读总览：[代码风险分区总览](/devlog/architecture/code-risk-zones/)（唯一真源仍在代码仓 `ops/risk-map.yaml` 与 `tools/guard/protected-paths.json`，不另造冲突文件）。
> - 如需为**未来新建/无护栏独立仓库**从 0 搭建 Agent 护栏，可复用归档模板：[新仓库 0→1 Agent 护栏搭建 Prompt 模板](/devlog/notes/new-repo-agent-guardrails-prompt/)（**禁止在凑狸已有代码仓重跑**）。

## 四、每篇重要伴生文档的 6 条硬标准（防理解债务 & 认知投降） {#doc-quality-bar}

适用范围：`architecture/`、`audits/`、`reports/` 下的每篇文档必须满足（`_index.md` 与 `report-template.md` 除外，与根 `CLAUDE.md` 的防认知投降条款一致）；`acceptance/`、`notes/` 建议满足。栏目首页 `_index.md` 不要求 `date`。

1. **结论先行（`> [!IMPORTANT]`）**：2–4 句交代风险分级（L1/L2/L3）、核心结论、最大风险及是否需要负责人拍板。
2. **元数据卡片（`{.fields}`）**：写明涉及仓库、已合并基线哈希与待合并 PR 边界；`{.fields}` 只用于两列的「项目 | 值」表，多列对比表用 `{.wide}`。
3. **对比表优先于长段落**：方案用「推荐 vs 备选」对比表；台账用「状态 / 归属 / 阻塞 / 下一步」；评审用「P0 / P1 / 处置」。
4. **至少一张 Mermaid 图**：架构链路、状态迁移、关键路径或版本演进（节点含括号用双引号包裹，不用 HTML 标签）。
5. **【防认知投降强制区】反向质疑 + 证据隔离**：
   - 必须写清 **「如果思路错了，最可能在哪翻车？」**（列出未验证假设、盲区与最坏失效场景）；
   - 必须附 **「已实测 vs 仅静态推断」隔离表**，严禁把 Mock 单测绿或读代码静态推演包装成真实闭环已验证。
6. **生命周期、草稿与脱敏纪律**：文件名带日期的页面在 front matter 写 `doc_status`（现行 / 快照 / 已被取代，用法见 [§六](#lifecycle)），`date` 与文件名日期一致；未定稿或含未合并提案标 `draft: true`，提案都已合并或已定稿就去掉；公开仓库脱敏要求见 [AGENTS.md 权威边界](/agents/#rules)。
{.steps}

## 五、四类升级边界（分权止噪） {#escalation-boundary}

| 类别 | 处理方式 | 是否停下来等负责人 |
| --- | --- | --- |
| 资金/分佣/提现口径变更、订单归属或合规红线（含用户授权）、调整放行范围、影响首单里程碑；以及 规划/00 §9 仍由负责人决定的花钱、新增第三方供应商或模型、对外动作 | 在伴生文档写清对比表、反向质疑与推荐项后提请拍板 | **是（必须确认）** |
| 字段长度默认值、默认排序、加载/空态/报错提示、超时防重、保守文案微调、旧画板归档 | 按「L1 工程最小可行 + 保守安全实践 + 不为小交互加新接口」自主定稿落地，在伴生文档留一行备查 | **否（直接推进）** |
{.wide}

## 六、文档生命周期与防过时 {#lifecycle}

伴生文档一旦写下就会过时。防过时靠三件事：带日期的页面声明自己的生命周期状态；会变的状态不手抄、只看脚本生成的页面；用校验脚本把过时写法抓出来。

### 三种 doc_status {#doc-status}

文件名带日期（`YYYYMMDD-`）的页面必须在 front matter 写 `doc_status`。不带日期文件名的页面（台账、规范、目录首页、上下文页）都是活文档，就地改成现状，不写 `doc_status`。

| doc_status | 含义 | 正文怎么改 | 后来的变化写在哪 | 校验脚本怎么判 |
| --- | --- | --- | --- | --- |
| `现行` | 还在跟进的事 | 正文必须与今天的事实一致，随事实就地更新 | 直接改正文 | 把已合并的 PR 写成未合并判错；14 天没改动提醒核对 |
| `快照` | 那一天的记录，事情已收口或已被后来的决定接续 | **不改写正文的结论和叙述** | 文首「后续进展」提示块；过时的待办、下一步、状态表格逐项在行尾补注去向，如 `→ 12-03 已合并（#NN）` | 文首有「后续进展」提示块时，不再报冻结正文里的未合并写法；提示块自己要保持最新，里面把已合并的 PR 写成未合并判错 |
| `已被取代` | 有一页完整取代了它 | 正文开头给出取代页的链接 | 取代页 | 必须写 `superseded_by: /devlog/…/`，且指向的页面存在 |
{.wide}

```mermaid
stateDiagram-v2
  state "现行 (正文随事实更新)" as Live
  state "快照 (正文冻结，文首写后续进展)" as Snap
  state "已被取代 (superseded_by 指向新页)" as Gone
  [*] --> Live: 新建带日期页面
  Live --> Snap: 事情收口或被后来的决定接续
  Live --> Gone: 有一页完整取代它
  Snap --> Gone: 有一页完整取代它
```

「后续进展」提示块的固定写法：放在 front matter 之后、原有第一个内容块之前，标题必须以「后续进展」开头（校验脚本认这个）。

```markdown {title="后续进展提示块（快照页文首）"}
> [!NOTE] 后续进展（截至 YYYY-MM-DD）
> - 一条一件事：后来发生了什么，依据在哪（站内链接或 PR 号）。
> - ……
> 现状看[开发线总览](/devlog/lanes/)与[首单验收台账](/devlog/acceptance/first-loop-a1-a19-ledger/)。
```

### 会变的状态只看开发线总览 {#live-state}

- 哪条线在跑、哪些 PR 开着、本站镜像是否落后远端主干、文档体检结果，一律由 `scripts/sync-dev-lanes.py` 生成到 `site/content/devlog/lanes.md`（已 gitignore，不手改），在站内是 [开发线总览](/devlog/lanes/)。每次运行 `python3 scripts/sync-oink-docs.py` 同步都会重新生成；`--serve` 运行期间约每分钟刷新一次、约每 5 分钟向远端查一次新提交。手写页需要引用这些状态时给链接，不复制表格。
- 验收台账只记每个放行项的状态、证据、阻塞和下一步，并写明核对日期。
- 站内 `/plan/`、`/decisions/`、`/design/` 镜像的是**本机工作树**，不是远端主干。同步脚本每次都拿本机工作树与规划仓库远端主干比较：本机落后时，三个分区首页出现「本站镜像落后远端主干 N 个提交」的提示；某一页的源文件在远端主干上有更新版本、含有未合入的改动、或远端主干上还没有这份文件时，该页页首各有提示（front matter 带 `mirror_drift` / `unmerged_source`）；被 `.gitignore` 排除、只留本机的资料（如应用安装包研究）页首写的是「本机专有资料，不进远端主干」。只有没有这些提示时，页面内容才等于已合并基线；有提示时以 `git show origin/main:<路径>` 为准。
- `/decisions/` 收录的变更记录窗口：以 `docs/changes` 里最新一份变更记录的日期往前 14 天（不是从今天往前 14 天），另加手写的两份置顶记录（`20261114-提现免二次验证`、`20261202-首单闭环聚焦与冻结`）。
- `site/` 下的手写页面、站点配置与布局，以及同步、生成、校验三个脚本和它们的测试，2026-12-10 起随规划仓库提交。同步生成的三个分区、开发线总览页和构建产物不入库（`.gitignore`）。应用安装包研究资料按负责人 2026-12-10 的决定只留本机，不进公开仓库。

### 校验命令与失败条件 {#checks}

| 命令 | 检查什么 | 什么情况下失败 |
| --- | --- | --- |
| `python3 scripts/check-devlog.py` | 手写页面：front matter（`title`、`description`；带日期文件名的页面 `date` 要一致）；带日期页面的 `doc_status`；architecture / audits / reports 的强制区；写成未合并但已合并的 PR；不在任何远端主干上的基线提交；草稿超过 7 天；标着现行却 14 天没改；站内链接与锚点；四列以上的表误用 `{.fields}`；个人本机绝对路径与网络地址 | 有 ERROR 行时退出码为 1；WARN 行只提醒 |
| `python3 scripts/sync-oink-docs.py --check` | 同步产物与本机镜像状态，并调用上一条 | 生成页与源文件不一致；本机工作树落后远端主干；源表格有一行的单元格比表头多（渲染时多出的单元格会被丢掉）；手写页面有错误 |
| 加 `--no-fetch` | 不联网，只按本机已有的远端提交比较 | 同上 |
{.wide}

改完手写页面后两条都要跑：`check-devlog.py` 看自己负责的页面没有 ERROR / WARN，`sync-oink-docs.py --check` 看整站。

## 七、本地实时预览与静态构建 {#local-commands}

```bash {title="保持本地文档站实时监听（默认 http://127.0.0.1:1313/；带 -D，草稿页也会进搜索、llms-full.txt 与 navigation.json）"}
python3 scripts/sync-oink-docs.py --serve
```

预览期间内容随源文件改动自动重新同步，但**打开着的页面不会自己刷新**，看最新内容手动刷新一下。原因：开发线总览约每分钟重新生成，Hugo 每次重建都会刷新所有打开的页面，正在读的长页会被反复打断。写文档时想要自动刷新，加 `--live-reload`。

```bash {title="同步并生产构建离线静态包（site/public/，已 gitignore；不含草稿；不做断链检查，断链与手写页校验用 python3 scripts/sync-oink-docs.py --check）"}
python3 scripts/sync-oink-docs.py --build
```

`site/public/` 只是最近一次 `--build` 的快照，可能落后实时服务。全部命令、脚本设计与已知限制见 [OINK 本地文档站基线 · 常用命令](/devlog/notes/oink-local-setup/#commands)。
