---
title: 开发文档与报告（伴生工作台）
linkTitle: 开发文档
description: 负责人与 AI Agent 的核心沟通界面：按目录树集中沉淀架构方案、安全审计与对抗评审、验收台账、阶段报告与工程笔记。
lastmod: 2026-12-10
weight: 40
icon: fa-solid fa-book-open
sidebar_root_for: self
outputs: [HTML, RSS, print, markdown, LLMSFULL]
cascade:
  type: docs
  theme_color: '#26735b'
  theme_color_dark: '#6cc49f'
  search_boost: 1.1
---

本分区是**负责人与编程 Agent 之间的默认沟通工作台**（源码位于 `site/content/devlog/`；除脚本生成的 `lanes.md` 外，**不会被同步脚本覆盖**）。架构方案、安全与审美评审、验收台账与版本演进不再散落成零碎终端输出或临时草稿，而是直接按目录树写进伴生文档站——左侧看目录、右侧看大纲、中间看对比表与架构图，**思路不对直接打回重写，代码不必逐行通读**。

## 协作闭环 {#cockpit-flow}

```mermaid
flowchart LR
  A["任务 / 需求输入\n(读 /decisions/ 与 /plan/，先确认镜像不落后)"] --> B["方案与实现\n(Claude 编排与编码)"]
  B --> C["对抗把关\n实现方之外的一家（默认 Codex）: 安全与测试\nGemini 4 Neon: 防飘逸与审美\n(轮次按 规划/11 §3.5 分档)"]
  C --> D["Gemini 4 Neon 撰稿\n按目录树写入 site/content/devlog/"]
  D --> E["负责人浏览器随时审阅\n(127.0.0.1:1313)"]
  E -->|"思路不对 / 打回"| B
  E -->|"升级边界事项须拍板\n其余自主推进"| F["合入代码与规划主干"]
  F -.->|"脚本生成"| L["开发线总览 /devlog/lanes/"]
```

## 目录树导航 {#directory-map}

| 栏目 | 路径 | 放什么 | 负责人怎么用 |
| --- | --- | --- | --- |
| **记录规范与约束** | [伴生文档站交付规范](/devlog/workflow/) | 风险分级、Gemini 4 Neon 撰稿命令、审美把关、升级边界、文档生命周期与校验命令；落盘规则以其中的 [目录路由表](/devlog/workflow/#where-to-write) 为准 | 约束所有 Agent 行为的统一准绳 |
| **架构方案** | [架构方案与演进](/devlog/architecture/) | 编码前模块设计、读模型方案对比表、系统架构图与回退策略 | **写代码前先看方案，不对直接打回** |
| **审计与评审** | [安全审计与对抗评审](/devlog/audits/) | Codex 安全/逻辑评审、Gemini 4 Neon 防飘逸与视觉审美评审台账 | 确认 P0 是否清零、有无越权飘逸 |
| **验收台账** | [验收台账与闭环证据](/devlog/acceptance/) | `A1–A19` 首单闭环进度、关键路径图、真机/生产实测证据追踪 | 盯真实交付进度，区分「代码已合」与「实测通过」 |
| **阶段报告** | [AI 工作报告与版本演进](/devlog/reports/) | 阶段盘点、深核报告、运营对标差额、里程碑演进与下一步清单 | 2 分钟掌握全局进展与待拍板项 |
| **实现笔记** | [工程实现笔记](/devlog/notes/) | 本地环境搭建、联调排障与工具配置沉淀 | 团队与后续 Agent 复用运维经验 |
| **开发线总览** | [开发线总览](/devlog/lanes/)（脚本生成） | 各线进度、在途 PR、本站镜像是否落后远端主干、文档体检；由 `scripts/sync-dev-lanes.py` 生成，不手改 | 看会变的状态，手写页只给链接不手抄 |
{.wide}

`规划/`、`docs/`、`design/` 与本分区各管什么，见 [目录路由表](/devlog/workflow/#where-to-write)；仓库边界与「查什么去哪」见 [项目地图](/context/project-map/)。
