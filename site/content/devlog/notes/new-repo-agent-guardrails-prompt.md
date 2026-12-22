---
title: 新仓库 0→1 Agent 护栏搭建 Prompt 模板（归档备用）
linkTitle: 新仓库护栏 Prompt 模板
description: 面向从零起步或缺少工程护栏的独立仓库的 6 步 Agent 护栏初始化 Prompt；明确标注严禁在凑狸已有代码仓原样执行，以及凑狸已吸收的两条精华去向。
date: 2026-12-04
lastmod: 2026-12-10
weight: 20
search_keywords: [agent-guardrails, prompt模板, 护栏, verify, 分区, 特征测试, 新仓库]
---

> [!CAUTION] 严禁在凑狸（Couli）已有代码仓直接执行本模板！
> 经 2026-12-04 实查，凑狸的 4 个代码仓（`rebate-platform`、`rebate-android`、`rebate-ios`、`rebate-harmony`）**已具备比本模板更完备的机械门禁**：
> - 全 4 仓已落地 `AGENTS.md` + 单行 `@AGENTS.md` 的 `CLAUDE.md`（且 `tools/guard/agents-pair.ts` 强制子目录 `AGENTS.md` ≤60 行）；
> - `rebate-platform` 已有 `ops/risk-map.yaml`（`RV0/RV1/RV2`）、`tools/guard/protected-paths.json`、`REVIEW.md`、`eslint --max-warnings 0`、`dependency-cruiser`、`squawk`、`gitleaks`、`tools/guard/hooks/pretooluse.ts` 及 `pnpm run verify:fast` / `pnpm run verify`。
>
> 在凑狸仓原样跑本模板第 2–6 步，**会与现有门禁打架、破坏 `AGENTS.md` 生成表，并在首单冻结期造成严重偏航**。本页仅作为**未来新建项目或接手裸奔老仓库时的 0→1 复用资产**保存。

## 一、凑狸已吸收的 2 条精华去向 {#absorbed}

经过 2026-12-04 评审，本模板中真正对凑狸有增量的 2 条实践已经安全落地，无需重跑整套模板：

| 吸收精华 | 凑狸落盘位置 | 落地方式 |
| --- | --- | --- |
| **前端界面改动须真实启动、实点操作、确认 Console 0 报错** | 根目录 `CLAUDE.md`「反馈循环、三债防护与伴生文档站约束」一节（待合入主干）与 [伴生文档站交付规范](/devlog/workflow/#gemini-doc-writer) | 嵌入 Gemini 4 Neon 审美把关前置硬门槛：先 `verify:fast`，再真启应用实操并确认浏览器 Console 0 报错，最后截 1440px/1280px 真图送审 |
| **面向人类的一页纸红 / 黄 / 绿风险分区视图** | [代码风险分区总览](/devlog/architecture/code-risk-zones/) | 以只读映射方式汇总代码仓既有 `ops/risk-map.yaml`、`tools/guard/protected-paths.json` 与 `REVIEW.md`，不在代码仓另造 `docs/agent-zones.md` |
{.wide}

## 二、原版 6 步 Prompt 全文（仅供未来新仓库 0→1 复用） {#template-prompt}

```markdown {title="通用 Prompt：给无护栏仓库从 0 到 1 搭建 Agent 工程护栏"}
你在这个仓库的根目录。任务：把一套 agent 工程护栏落到本仓库，让后续 agent 改代码时有约束、可验证、可回滚。
全程自主完成，不要中途提问；拿不准的事项记到最后的报告里。

边界
- 不改业务逻辑，不改对外行为，不升级依赖。
- 不删除文件；要替换的旧配置先复制到 .agent-archive/<日期>/。
- 新建分支 chore/agent-guardrails，按下面每一步单独提交，不 push。
- 命令跑不通就如实记录，不要写"已通过"。

第 1 步：只读调研（不改文件）
查清并记下：技术栈与目录结构；安装、构建、测试、lint、类型检查的实际命令（逐个执行确认能跑）；现有的 AGENTS.md / CLAUDE.md / .claude/ / .codex/ / hooks / CI 配置；测试覆盖哪些目录、哪些没有。

第 2 步：代码分区
新建 docs/agent-zones.md，把顶层模块按路径分成三类，每条写出依据：
- 绿区：有测试、耦合低。agent 可直接改。
- 黄区：测试薄弱或耦合高。改之前必须先补特征测试，固定现有行为。
- 红区：鉴权、支付/结算/返利金额计算、权限、密钥与签名、数据迁移、发布脚本。只能出方案，必须人确认后才动。
分不清的归入更严的一类。

第 3 步：精简 agent 说明文件
以 AGENTS.md 为唯一正文，CLAUDE.md 只保留一行引用它（没有就新建）。正文只保留模型从代码里推断不出的内容：
- 第 1 步确认可用的各项命令
- 耗时或有副作用的操作
- 禁止手改的文件（生成物、锁文件、迁移历史）
- 本仓库的反常约定及其原因
- 指向 docs/agent-zones.md 的链接
删掉通用编码建议、README 已有内容、对代码结构的文字复述。目标 60 行以内。

第 4 步：把硬规则变成机器检查
说明文件里凡是"必须/禁止"类的规则，逐条迁到能自动拦截的位置，迁完后从正文删除：
- 可静态判断的 → lint 规则或类型约束
- 提交前要保证的 → pre-commit hook 和 CI 步骤
- 红区路径和密钥文件 → agent 权限配置里的 deny 或 ask 规则（.claude/settings.json；Codex 用对应配置）
迁不了的才留在 AGENTS.md。

第 5 步：统一验证入口
新增一个命令（scripts/verify.sh 或 package.json / Makefile 里的 verify），依次跑 lint、类型检查、测试、构建，任一失败即非零退出，失败信息指明文件和原因。
在 AGENTS.md 写明：声明完成前必须跑 verify 并贴出结果；有界面的改动还要启动应用、实际操作改动处、检查控制台无报错。
如果仓库支持 skills，把这套流程写成一个 verify skill。

第 6 步：给黄区补特征测试
挑被依赖最多的 3 个黄区模块，为其现有行为写特征测试，包括现有的怪异行为，照实固定，不要"顺手修正"。发现疑似 bug 记入报告，不改。

完成条件
- verify 命令在当前分支全绿，或失败项全部在报告中列出原因。
- 第 2 到第 6 步各有一次提交。

最终报告（写入 docs/agent-guardrails-report.md，并在回复里贴出）
1. 每步改了什么文件
2. 分区表
3. 被迁成机器检查的规则清单，和仍留在文字里的规则
4. 跑不通或无法验证的项
5. 需要我裁决的事项：分区存疑的模块、疑似 bug、建议下一步补测试的模块
```
