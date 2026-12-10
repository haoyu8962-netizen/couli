---
title: AGENTS.md — 凑狸（Couli）项目 AI 上下文入口
description: 凑狸项目给编程 Agent 的一页纸入口：读取顺序要点、权威边界与各项规则的出处指针。
lastmod: 2026-12-11
type: docs
toc_hide: true
hide_summary: true
---

本文件是面向编程 Agent（Claude Code、Codex、Antigravity 等）的精简入口，只放要点和指针；规则全文在各自的唯一出处。

## 1. 先读哪里 {#read-order}

先看[开发线总览](/devlog/lanes/)确认本机镜像是否落后远端主干，再用 `/navigation.json` 定位、读 `/decisions/llms-full.txt`、按需读单页，`/devlog/` 报告只作背景；五步全文与端点表见 [Agent 接入指南 · 读取顺序](/context/agent-workflow/#read-order)。

- 站内 `/plan/`、`/decisions/`、`/design/` 镜像的是本机工作树，不是远端主干：页首没有「落后远端主干」或「源文件未合入」提示时，才等于本机最近一次取到的远端主干（什么时候取的、有没有取到，看[开发线总览](/devlog/lanes/)页首），有提示时以 `git show origin/main:<路径>` 为准。
- `/decisions/llms-full.txt` 收录已锁定 ADR、置顶的 `20261202-首单闭环聚焦与冻结.md` 与窗口内的近期变更（窗口按最新一份变更记录的日期往前 14 天算）。
- 本机实时预览（`--serve`，带 `-D`）会把 `draft: true` 的页面一并放进 `llms-full.txt` 和 `navigation.json`，页面上不显示草稿标识；`--build` 产物不含草稿。引用 devlog 结论前先看该页 front matter 的 `doc_status` 与 `draft`。报告里写成「待合并」的提案在合入主干前不算已生效的放行范围。
- 仓库边界与「查什么去哪」见[项目权威地图](/context/project-map/)（全文包：[`/context/llms-full.txt`](/context/llms-full.txt)）。

## 2. 权威边界 {#rules}

- **本仓库（`couli`）为公开仓库**：严禁写入密钥、合同、商标申请材料、未公开商业方案、真实个人信息、第三方后台真实地址/账号/经营数据、私有库细节或个人本机绝对路径。
- **业务规则唯一源在 `规划/08_业务规则/`**：其他文档只引用 `BR-xxx` 编号与一句话摘要；`规划/04` 管形状，`规划/08` 管取值（全文见根 `CLAUDE.md`「修改文档的硬约定」）。
- **不要编辑同步生成的文件**：`site/content/{plan,decisions,design}/` 与 `site/content/devlog/lanes.md` 都由脚本生成，清单见[修改文档的铁律](/context/project-map/#hard-rules)；改规则请编辑仓库原路径后重新同步。
- **伴生文档站是负责人与 Agent 的默认沟通界面**：方案、评审、验收台账、阶段总结按[目录路由表](/devlog/workflow/#where-to-write)写入 `site/content/devlog/`，文档生命周期与草稿标记见[交付规范](/devlog/workflow/#lifecycle)。
- **风险分级（L1/L2/L3）与防认知投降两块强制区**：见根 `CLAUDE.md`「反馈循环、三债防护与伴生文档站约束」一节与[交付规范 · 风险分级](/devlog/workflow/#risk-tiers)、[硬标准](/devlog/workflow/#doc-quality-bar)。
- **Gemini 4 Neon 把关与撰稿、前端送审步骤**：调用命令（含 PATH 与 `--add-dir`）见[交付规范 §三](/devlog/workflow/#gemini-doc-writer)；各仓只读红黄绿分区见[代码风险分区总览](/devlog/architecture/code-risk-zones/)。
- **会变的状态不手抄**：哪条线在跑、哪些 PR 开着、镜像是否落后、文档体检结果，一律看[开发线总览](/devlog/lanes/)。
- **代码实现现状**：以独立代码仓库 `../rebate-platform` 及三端原生仓的远端主干、`contracts/`、`db/schema.sql` 与工程台账为准，不凭旧文档推断。
