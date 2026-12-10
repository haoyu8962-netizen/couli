---
title: AI 工作报告与版本演进
linkTitle: 阶段报告
description: 集中沉淀阶段盘点、深核报告、运营对标差额、里程碑演进与下一步行动清单，支持浏览器即时审阅与 AI 复用。
lastmod: 2026-12-10
weight: 50
icon: fa-solid fa-wand-magic-sparkles
cascade:
  search_boost: 1.0
---

当阶段里程碑完成、重大调研收口或需要全局复盘时，由 **Gemini 4 Neon（`gemini-4-neon-xhigh`）** 或对应 Agent 按 [伴生文档站交付规范](/devlog/workflow/) 将结构化报告写入 `site/content/devlog/reports/`，新报告从 [报告模板](/devlog/reports/report-template/) 复制骨架。必备的强制区、`doc_status` 与草稿规则见 [6 条硬标准](/devlog/workflow/#doc-quality-bar)。

- **报告是带日期的记录**：收口后一般转为快照，按 [文档生命周期与防过时](/devlog/workflow/#lifecycle) 处理；当前进度看 [开发线总览](/devlog/lanes/)。
- **草稿与纳入机制**：`--build` 产物只收未标 `draft: true` 的报告；`--serve`（带 `-D`）的本机 1313 预览、搜索与 `/devlog/llms-full.txt` 会把草稿一起收进来，而且不带草稿标记。Agent 引用前须核对该页 front matter 的 `draft` 字段。
- **公开库红线**：见 [AGENTS.md 权威边界](/agents/#rules)（提交前逐项自查）。
