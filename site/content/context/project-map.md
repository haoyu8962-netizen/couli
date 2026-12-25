---
title: 项目权威地图与仓库边界
linkTitle: 项目权威地图
description: 说明 couli 规划仓库、rebate-platform 代码仓库与 couli-runs 运行目录的职责分工，以及各类问题的唯一权威出处。
weight: 10
search_keywords: [claude, agents, authority, rebate-platform, couli-runs, 权威源]
lastmod: 2026-12-25
---

## 多仓库与目录边界 {#repo-boundaries}

| 位置 | 性质 | 负责什么 |
| --- | --- | --- |
| `couli`（本仓库，公开） | 规划、业务规则与品牌设计库 | `规划/` 生效规格、`docs/` ADR 与变更记录、`design/` 品牌资产与页面规范、`site/` OINK 文档站 |
| `../rebate-platform` | 工程代码仓库 | `apps/api`（NestJS）、`apps/h5`、`apps/admin`、`packages/domain`、`packages/money`、`contracts/`、`db/schema.sql` 与 `ops/tasks/*.yaml` 工程台账 |
| `../couli-runs` | 运行期与编排目录 | 自动化执行、在途任务状态与验收过程产物 |
{.wide}

> [!WARNING] 公开仓库安全红线
> `couli` 是公开 GitHub 仓库（`haoyu8962-netizen/couli`）。公开库红线见 [AGENTS.md 权威边界](/agents/#rules)（提交前逐项自查）。

## 查什么去哪（唯一权威源） {#lookup-table}

| 你想确认什么 | 站点路径 | 仓库事实源 |
| --- | --- | --- |
| 产品范围、已确认决定（`D` 编号）、阶段裁决 | [00 总览与决策](/plan/00-overview/) | `规划/00_总览与决策.md` |
| 页面、用户旅程、功能需求与验收编号（`F-`、`AC-`） | [01 需求规划](/plan/01-requirements/) | `规划/01_需求规划.md` |
| 后端模块边界、链路、安全与部署 | [02 系统架构](/plan/02-system-architecture/) | `规划/02_系统架构.md` |
| 三端原生分层、契约代码生成、JSBridge、H5 与后台 | [03 前端架构](/plan/03-frontend-architecture/) | `规划/03_前端架构.md` |
| 字段、枚举、表、状态机、API、错误码的**形状** | [04 数据模型与契约](/plan/04-data-contracts/) | `规划/04_数据模型与契约.md`（代码侧以 `rebate-platform/contracts/` 与 `db/schema.sql` 为准） |
| 周计划、代理分线与按线任务表 | [05 里程碑与任务拆分](/plan/05-milestones-tasks/) | `规划/05_里程碑与任务拆分.md`（实际完成度以工程台账与代码主干为准） |
| 待负责人提供的信息、账号、资质与外部前置 | [06 待补信息清单](/plan/06-open-questions/) | `规划/06_待补信息清单.md` |
| 花卷云功能逐项对照底稿 | [07 功能对照清单](/plan/07-feature-comparison/) | `规划/07_功能对照清单.md`（仅作功能查漏参考，搜索已降权） |
| 业务规则的**取值与含义**（`BR-xxx`） | [08 业务规则](/plan/08-rules/) | `规划/08_业务规则/` |
| 平台能力实测事实（`CAP-xxx`） | [09 平台能力验证](/plan/09-platform-capabilities/) | `规划/09_平台能力验证/` |
| 首个完整流程验收用例、出门标准与验收模板 | [10 首个完整流程验收](/plan/10-e2e-acceptance/) | `规划/10_首个完整流程验收用例.md` |
| 协作分工、评审与上下文规则 | [11 开发协作与自主推进](/plan/11-collaboration/) | `规划/11_开发协作与自主推进.md` |
| 关键链路时序图、状态图与判定路由 | [12 关键流程与状态图](/plan/12-diagrams/) | `规划/12_关键流程与状态图.md` |
| 已锁定技术栈与重要技术决定的背景、后果与后来的变化（索引可按编号、维度、时间线、状态、标签查） | [架构决策 ADR](/decisions/adr/) | `docs/adr/`（索引 `docs/adr/README.md` 由 `scripts/adr-index.py` 生成） |
| 历史变更决议与影响评估 | [变更记录](/decisions/changes/) | `docs/changes/` |
| 品牌令牌、三端 UI 规范与页面规格 | [设计与页面](/design/) | `design/` |
| 伴生文档（方案 / 评审 / 验收 / 报告 / 笔记） | [目录路由表](/devlog/workflow/#where-to-write) | `site/content/devlog/` |
| 等负责人做的事、首单走到哪一步（负责人只看这一页，脚本生成） | [现在要你做的事](/devlog/now/) | `site/data/owner.json` 与工程台账 |
| 开发线、在途 PR、镜像是否落后、文档体检（脚本生成） | [开发线总览](/devlog/lanes/) | `scripts/sync-dev-lanes.py` 生成，不手改 |
{.wide}

## 修改文档的三条铁律 {#hard-rules}

1. **业务规则单一源、04 管形状 / 08 管取值等修改硬约定**：见根目录 `CLAUDE.md`「修改文档的硬约定」与 08 README §0。
2. **站内镜像不等于远端主干**：`/plan/`、`/decisions/`、`/design/` 镜像的是本机工作树，页首没有镜像提示时才等于本机最近一次取到的远端主干；判断方法、取不到远端时怎么看，见[读取顺序](/context/agent-workflow/#read-order)。
3. **不要编辑同步生成的副本**：`site/content/plan/`、`site/content/decisions/`、`site/content/design/` 由 `scripts/sync-oink-docs.py` 生成，`site/content/devlog/` 下的 `lanes.md` 和 `now.md` 由 `scripts/sync-dev-lanes.py` 生成；`.gitignore` 已把它们排除，不入库。改规则请编辑仓库原路径后重新同步。
{.steps}
