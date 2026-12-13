---
title: 代码风险分区总览（只读视图：绿 / 黄 / 红区）
linkTitle: 代码风险分区总览
description: 将 rebate-platform 现行 ops/risk-map.yaml、tools/guard/protected-paths.json、REVIEW.md 与三端仓护栏汇总为一页人类可读的绿/黄/红区对照图（只读映射，不另造第二套真源）。
date: 2026-12-04
lastmod: 2026-12-10
weight: 10
search_keywords: [风险分区, 红黄绿区, risk-map, protected-paths, REVIEW, RV0, RV1, RV2, L1, L2, L3]
---

> [!IMPORTANT] 结论先行（只读映射，不另造冲突真源）
> 1. **唯一机器真源在代码仓**：`rebate-platform` 已经通过 `ops/risk-map.yaml`（`RV0 / RV1 / RV2`，默认失败关闭为 `RV2`）、`tools/guard/protected-paths.json`（三类受保护路径）与 `REVIEW.md` 实施机械门禁；三端原生仓各自已具备 34–36 行精简 `AGENTS.md` 与 `tools/ci/` 守卫。
> 2. **本页定位**：供负责人在伴生文档站 1 分钟看清「哪些目录 Agent 可直接改、哪些必须先审方案与补测、哪些属红线强门禁」，**绝不在代码仓额外新建 `docs/agent-zones.md` 制造双口径冲突**。
> 3. **无新增待拍板项**。

## 一、元数据与权威源指针 {#sources}

| 维度 | 事实来源（代码仓远端 `origin/main`） | 机器强制检查 |
| --- | --- | --- |
| 风险分级规则 | `rebate-platform/ops/risk-map.yaml`（`RV0 / RV1 / RV2`） | `tools/guard/risk-map-coverage.ts`（强制全模块覆盖，未匹配默认 `RV2`）与 `tools/guard/agents-table.ts` |
| 受保护路径（三类） | `rebate-platform/tools/guard/protected-paths.json` + `.github/workflows/protected-paths.yml` | PR 触发检查，要求仓库所有者显式加 `owner-approved-<12位SHA>` 标签 |
| 评审高风险区与免查物 | `rebate-platform/REVIEW.md` §1、§3 | `codex-run.sh review` / `claude-run.sh review` 从可信根拼入提示词 |
{.wide}

伴生站这一侧的对应规范在规划仓库 `couli` 的 `site/content/devlog/workflow.md`，不属于代码仓：见[伴生文档站交付规范与反馈循环约束](/devlog/workflow/)。

## 二、红 / 黄 / 绿分区对照总表 {#zone-table}

RV 级是代码仓机器按路径算出的评审分工，L 级是根 CLAUDE.md 按业务风险定的验证门槛，两者不一一对应：凡涉及资金、订单归属、用户授权与合规红线的改动，不论落在哪个 RV 级，都按 L3 验收。

```mermaid
flowchart LR
  P["改动路径"] --> M["ops/risk-map.yaml 首条匹配"]
  M --> G["绿区 RV0：评审方 codex"]
  M --> Y["黄区 RV1：评审方 codex"]
  M --> R["红区 RV2（未列路径默认）：评审方 claude+codex"]
  P --> X["tools/guard/protected-paths.json 三类"]
  X --> O["须仓库所有者加 owner-approved 标签"]
  B["业务风险：资金、订单归属、用户授权、合规红线"] --> L3["不论 RV 级，一律按 L3 验收"]
  T["各 L 级的验证门槛"] --> W["只见 devlog/workflow.md 的风险分级一节"]
```

| 分区（RV 级） | 代表路径（来自 `ops/risk-map.yaml` 与 `tools/guard/protected-paths.json`） | Agent 操作边界 | 机器侧要求 |
| --- | --- | --- | --- |
| **绿区（`RV0`）** | `docs/**`、`ops/tasks/**`（代码仓 risk-map 仅这两条为 RV0） | 可按保守工程实践直接修改与落地。规划仓库 `couli` 的 `site/content/devlog/**` 不受代码仓 risk-map 管辖，按根 CLAUDE.md 的 L1 处理；文案与配置微调按它所在路径的 RV 级定 | risk-map 评审方：`codex` |
| **黄区（`RV1`）** | `contracts/**`、`packages/{contracts-ts,evals,bridge-sdk,ui-tokens}/**`、`apps/api/src/modules/{health,identity,risk,catalog,parsing,notification,feedback,agent}/**`、`apps/admin/**`（提现与调账页除外）、`apps/h5/**` | 禁止修改已合并契约破坏客户端兼容。identity 的实名与授权改动按 L3（例：B1-13o 台账要求合并后在 staging 做一次真实调用闭环）；`agent/guard/**`、`agent/tools/registry/**` 属 REVIEW.md §1 的评审高风险区，出站过滤按负责人 2026-12-04 的要求照资金单严格评审（L3），派评审须显式写 `--review-type money`（见 [12-05 出站过滤修法核查](/devlog/audits/20261205-output-guard-line-tail-redteam/)） | risk-map 评审方：`codex` |
| **红区 · 业务核心（`RV2`，未列路径默认落此区）** | `apps/api/src/modules/{union,commission,ledger,settlement,payment,payout,orders,linking,growth,admin,content,analytics,platform}/**`、`packages/{money,domain,db,testing}/**`、`db/**`、`test/**`、`apps/admin/src/**/{withdrawals,adjustments}`；未列路径一律 `RV2`。`apps/api/src/modules/platform/**` 整体为 `RV2`（REVIEW.md §1 另把 crypto / config / masking / logging 列为高风险区） | **失败关闭默认区**：资金口径、订单归属、授权与合规红线严禁擅自更改；涉及四类红线决策必须先请负责人拍板 | risk-map 评审方：`claude+codex`；规则测试资产（`test/**`、`packages/testing/**`、`db/invariants/**`）由 codex 写、评审方 `claude` |
| **红区 · 门禁与基线资产（Protected Class 1 / 2 / 3）** | 代表项，全量见 `tools/guard/protected-paths.json`（class1 9 项、class2 18 项、class3 20 项，主干 `557dd05`）：<br>• **Class 1（只增不删改）**：`test/{spec,acceptance,properties,replay}/**`、`packages/testing/**`、`db/migrations/**`、`db/invariants/**`、`specs/commission-examples.csv`、`test-manifest.json`<br>• **Class 2（验证配置）**：`**/vitest*.config.*`、`**/eslint.config.*`、`.dependency-cruiser.cjs`、`tsconfig*.json`、`turbo.json`、`pnpm-lock.yaml`、`.squawk.toml`、`**/package.json#scripts`<br>• **Class 3（护栏本体）**：`tools/**`、`.github/**`、`.githooks/**`、`**/AGENTS.md`、`**/CLAUDE.md`、`.claude/**`、`.codex/**`、`.mcp.json`、`ops/{risk-map,approvals}.yaml`、`ops/branch-protection.json`、`.gitleaks.toml`、`SPEC_REF`、`packages/db/scripts/{snapshot,gen-pgboss-migration}.ts`、`**/scripts/*check*` | 禁止私自放宽检查、改写历史迁移或绕过钩子；严禁通过通用护栏模板脚本批量覆盖 | 须仓库所有者显式加 `owner-approved-<12位SHA>` 标签放行 |
| **免逐行审（自动生成物）** | `**/*.gen.ts`、`db/schema.sql`、`pnpm-lock.yaml`、`**/dist/**`、`ops/evidence/**` | **禁止手改**，仅通过对应 codegen / `db:snapshot` 命令重新生成 | 由 CI 漂移检查（`contracts:check`、`db:check`）自动守门 |
{.wide}

各 L 级要过哪些验证，只见[伴生文档站规范 · 风险分级](/devlog/workflow/#risk-tiers)；本表第四列只写代码仓机器侧的评审分工与审批要求。

## 三、反向质疑：如果这张分区视图想错了，最可能在哪翻车？ {#devil-advocate}

> [!WARNING] 防认知投降强制自问
> 1. **对照表与真源脱节**：本页是从 `rebate-platform` 远端主干人工提炼的只读总览；若后续 `ops/risk-map.yaml` 或 `tools/guard/protected-paths.json` 新增模块或调整等级而未同步本页，读者会误以为某路径属于绿区或黄区、少派一种评审或漏掉所有者审批。2026-12-04 的初版就因只读了 risk-map 前 90 行，漏掉了 payout、orders、linking 等红区模块。发现办法：改动前用 `git show origin/main:ops/risk-map.yaml` 与 `tools/guard/protected-paths.json` 对一遍本页，或在代码仓跑 `tools/guard/risk-of-paths.ts <路径>` 取机器判定。**裁决原则：任何时候发生分歧，一律以代码仓 `ops/risk-map.yaml` 和 `tools/guard/protected-paths.json` 的机器判定为唯一权威。**
> 2. **「黄区前端页」暗藏资金写操作**：`apps/admin/**` 整体为 `RV1`，只有提现与调账页单列为 `RV2`；分佣规则发布页（A4）、月结确认页按路径仍是 `RV1`，实际触发的是资金写操作——这类页面必须按 **L3 高风险**标准（真实交互 + 严格评审 + 真实环境闭环）验收，派评审要显式指定评审类型，不能因路径落在 `RV1` 就降成普通黄区。

## 四、证据边界：已实测 vs 仅静态推断 {#evidence-split}

| 核查项 | 已真实核验（代码仓实查） | 仅静态核对 / 待补齐 |
| --- | --- | --- |
| `ops/risk-map.yaml`（全文 246 行）、`tools/guard/protected-paths.json`（三类清单唯一出处；`.github/workflows/protected-paths.yml` 内嵌其逐字副本并校验 `owner-approved` 标签）、`REVIEW.md` §1 §3 | 已按 `git show origin/main:<路径>` 逐行核对（2026-12-10，主干 `557dd05`） | 未跑 `tools/guard/risk-of-paths.ts` 对具体路径做机器判定 |
| 三端原生仓（Android / iOS / Harmony）门禁现状 | 已核实三仓均有 34–36 行 `AGENTS.md` + 一行 `@AGENTS.md` 的 `CLAUDE.md` + 各自 `tools/ci/` 静态检查 | 未逐仓拉起 Gradle / Xcode / hvigor 本地实跑；2026-12-10 未复核 |
{.wide}
