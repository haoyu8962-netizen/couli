# 任务台账格式

用途：`rebate-platform/ops/tasks/<编号>.yaml`，一任务一文件（格式支持四个代码仓库，目前只登 `rebate-platform` 的任务）；每个文件建议不超过 40 行（规划/11 §5.1；代码仓库的台账校验改掉之前仍会拦）。规则见 `规划/11` §2.1。

- 编号沿用 `规划/05` §3 的原编号和原含义；拆分加小写字母后缀。入账脚本校验编号前缀在 `SPEC_REF` 版本的 05 里存在。
- 入库的 `status` 只有 `todo`、`done` 和 `void`（作废，首行注释写原因）；`done` 在本任务自己的 PR 里改，或由紧接着的台账 PR 改。
- 在途状态不进仓库，存 `couli-runs/state/<编号>.json`（见下文）。
- 不归档：台账文件入库后不移动、不删除（规划/11 §2.1，2026-11-07）。

## 1. 入库字段

| 字段 | 必填 | 取值 | 说明 |
| --- | --- | --- | --- |
| `id` | 是 | 05 的任务编号，可带后缀 | 文件名与它一致 |
| `repo` | 是 | `rebate-platform` / `ios` / `android` / `harmony` | 任务落在哪个仓库 |
| `title` | 是 | 一行 | 与 05 对应行含义一致 |
| `type` | 是 | `impl` / `contract` / `migration` / `deps` / `test-change` / `guard-change` / `sync` | `contract`、`migration`、`deps` 各自全局串行；`migration` 分两段做：实现者只写 SQL，编排者在沙箱外执行并生成类型（规划/11 §2.3） |
| `refs` | 是 | BR / AC 编号列表 | 任务书按它抽规则原文 |
| `refs_hash` | 是 | 编号 → 条目正文哈希 | 由入账脚本从规格索引填；正文变了任务标 `stale` |
| `contract_sections` | 否 | 04 的节号列表，如 `['2', '7']`、`['6.1', '8.4']` | 只用于 `type: contract`：任务书逐字带这些节，BR 只列编号与标题（规划/11 §5.3） |
| `deps` | 是 | 任务编号列表，可空 | 全部 `done` 才就绪 |
| `paths` | 是 | glob 列表 | 实现阶段允许改动的路径；与在途任务相交则不派发 |
| `test_paths` | 有测试作者时必填 | glob 列表，只能在保护路径第一类之内（`test/{spec,acceptance,properties,replay}/**` 等） | 测试阶段允许写的测试资产路径（规划/11 §2.3 第 2、3 步）；`tester: none` 时不填 |
| `mechanical_paths` | 否（只有 `impl: codex` 的任务能写） | glob 列表，取值只限代码仓库 `tools/guard/codex-impl-tasks.json` 列出的契约与生成物（`contracts/openapi.yaml`、`packages/contracts-ts/src/openapi.gen.ts`、`route-schemas.gen.ts`） | Codex 实现的接口任务里，由 Claude 另一提交做的机械改动（只删该接口的 `x-implementation: planned` 行并重生成生成物；提交信息带 `Couli-Mechanical: contract-codegen`）允许改的文件；`paths` 里仍不得写契约（2026-10-16，rebate-platform approvals 第 31 条） |
| `reuse` | `impl` / `contract` / `migration` 必填 | 字符串列表；没有可复用项写 `[none]` 并在注释说明 | 本任务必须用的现成库、组件、仓库里已有的端口或原语（来源：05 任务行「开源接入要点」、03 技术栈表与 §9.1、ADR-0001 §2、各模块 `index.ts` 导出）；任务书渲染成「必须复用」小节，自写等价物按 规划/11 §3.1 记 S1（2026-10-09）。**CT-06 复用门禁任务合并前不写本字段**（现有解析器判未知字段），由编排者在任务书里手工补；合并后才必填（规划/11 §2.1「切换步骤」） |
| `impl` | 是 | `claude` / `codex` | 三端原生和 App 内自有 H5 的 UI 子任务写 `codex`，配 `tester: claude`。按规划/11 §7.3 第 17 项同步工程批准及名单校验，任务放行另核。其他任务默认 `claude`（Claude Opus 子代理，型号派工时定，规划/11 §1.1；困难任务由编排指定 Opus 高推理或 Fable 时仍写 `claude`，模型写注释，2026-10-17）；`codex` 用于 RV0 / RV1 超限换家（规划/11 §2.5），以及 规划/11 §1.1「例外：改由 Codex 实现的任务」所列子任务与 2026-10-16 至 10-17 间已开工的 Codex 任务（此时 `tester: claude`；第 16 项的冻结对非 App UI 任务仍有效） |
| `tester` | 是 | `codex` / `claude` / `claude-independent` / `none` | 规则 / 验收测试作者。App UI 写 `claude`，实现交 GPT / Codex，新 Claude 会话评审。其余有测试作者的默认 `codex`（实现前先写、先红）；改由不带实现上下文的独立 Claude 子代理写规则测试时，写 `claude-independent`（规划/11 §0 硬规则 3）；不需要规则测试的任务（文档、台账等）保持 `none`；三端的快照与模拟器冒烟随同线写；资金与归属不得是写实现的那个会话（`impl: claude` 配 `claude-independent` 可以，配 `claude` 不行）。2026-10-05 前入账的任务按真实作者记 |
| `accept` | 是 | 命令或测试 ID 列表 | 完成判定 |
| `status` | 是 | `todo` / `done` / `void` | `void` = 作废，不派工、不算完成 |
| `protected_paths` | 改保护路径时必填 | 块列表，每行一条：精确路径，或至少两级目录的 `<目录>/<目录>/**`；第一类冻结文件只认精确路径 | 写了才放行（规划/11 §4.4）；改已有冻结用例写在 `modify_existing`。同时仍要列进 `paths` / `test_paths` |
| `owner_approval` | 只在改 `.gitleaks.toml` 时 | 主干 `ops/approvals.yaml` 里的批准编号 | 那条批准须带 `files: ['.gitleaks.toml']` |
| `red_exempt` | 否（只在先红整份入列时用） | 条目列表，每条 `file`（测试文件路径）、`test`（用例全名）、`reason`（≥ 10 字）；不支持按文件或通配放行 | 先红检查（代码仓库 `tools/guard/red-check`）把「测试体未变、只因读到 `test_paths` 内改动的夹具 / 数据文件」的用例整份入列时，在此逐条声明可以不红；声明的用例测试体必须与主干一致，新增 / 改动 / 其他原因入列的用例照旧必须先红，全部声明视为失败。证据文件须带 `spec_test_review.red_exempt_confirmed: true`（规则测试评审逐条确认）。该段不计入任务文件行数上限，另限 ≤ 300 条、与 `modify_existing` 合计（CT-06r / CT-06t，2026-10-19；编排裁定 D10-344 由 20 提到 50，D10-624 提到 300；豁免仍须规则测试评审方在证据里确认） |
| `pr` | 否 | PR 号 | 合并时填 |

风险级不写在台账里：由 `tools/guard/risk-of-paths.ts` 按 `paths` 和 `ops/risk-map.yaml` 算出。

## 2. 示例

```yaml
id: B2-02a
repo: rebate-platform
title: ledger：凭证与分录写入、余额缓存、账户行锁
type: impl
refs: [BR-FUND-13, BR-FUND-16, BR-FUND-19]
refs_hash:
  BR-FUND-13: <12 位哈希>
  BR-FUND-16: <12 位哈希>
  BR-FUND-19: <12 位哈希>
deps: [B2-01]
paths:
  - "apps/api/src/modules/ledger/**"
test_paths:
  - "test/spec/ledger/**"
# reuse 段等代码仓库的复用门禁合并后再写，现在写了解析器会报未知字段：
#   - "packages/money（金额运算，不用 number）"
#   - "platform/idempotency（幂等执行，不自写去重）"
impl: claude
tester: codex
accept:
  - "pnpm verify"
  - "test/spec/ledger/**"
status: todo
pr: null
```

同一任务的一行摘要（`pnpm ops:status` 的输出格式）：

| 编号 | 仓库 | 标题 | 风险级 | 实现 / 测试 | 依赖 | 在途状态 | 尝试 | PR |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| B2-02a | rebate-platform | ledger：凭证与分录写入、余额缓存、账户行锁 | RV2 | claude / codex | B2-01（done） | review | 1 | #37 |

## 3. 在途状态（不入库）

`couli-runs/state/<编号>.json`，先写临时文件再改名；私有库 `ops-state/` 建好后再每天同步过去（2026-12-22 还没建）。

| 字段 | 说明 |
| --- | --- |
| `state` | `ready` / `spec` / `doing` / `verify` / `review` / `longrun` / `pr` / `blocked` / `ask` / `stale` |
| `attempts` | 按阶段分开的已用次数：`test`（写测试，默认 Codex）、`impl`（主实现，默认 Opus）、`handover`（换家实现）、`spec-test`（规则测试评审）、`code`（代码评审）；派发前加一（规划/11 §2.5）。规划/11 §1.1 的 App UI 及历史例外子任务里 `test` 是 Claude、`impl` 是 Codex，执行者以 `runs` 的代理为准 |
| `opus_failures` | Opus 无产出、超时、容量错误的次数（连续与累计各记一个数）；连续 3 次或累计 5 次即按规划/11 §2.5 换家，RV2 则 `blocked` |
| `runs` | 每次运行的阶段、代理（`codex` / `claude`）、模型、起止时间、结果文件路径；验证运行另记 `mode`（`container` / `ci` / `host`） |
| `spec_commit` | 规则测试提交号；此后规则测试不得改动 |
| `pid`、`started_at` | 当前后台运行 |
| `owner_session`、`lease_until` | 哪个会话持有、租约到期时间（20 分钟，续期） |
| `ask_created_at` | 进入 `ask` 的时间，用于 24 / 72 小时跟进 |
| `last_error` | 上一轮失败输出文件的路径 |
