---
title: 架构方案与演进
linkTitle: 架构方案
description: 在写代码之前沉淀模块设计、读模型、跨端方案对比与架构演进图，方便负责人通过浏览器快速审阅或打回。
date: 2026-12-04
lastmod: 2026-12-22
weight: 20
icon: fa-solid fa-diagram-project
cascade:
  toc_hide: true
  search_boost: 1.1
---

> [!NOTE] 2026-12-16 起，这里只放要负责人拍板的一页纸
> 写法见[交付规范 §四](/devlog/workflow/#doc-quality-bar)。之前的方案页保留，不再维护。

本栏目用于存放**编码前或重构前**的架构设计方案、方案对比表与系统演进图。

> [!IMPORTANT] 什么时候写到这里 vs 什么时候写进 `docs/adr/`
> - **方案讨论、模块读模型设计、跨方案对比、阶段演进视图**：写入本目录 `site/content/devlog/architecture/<YYYYMMDD>-<主题>.md`，方便负责人在浏览器里先看结构、对比利弊，思路不对直接打回重写。
> - **锁定技术栈或改变已确认架构基线的永久决议**：正式写入 `docs/adr/NNNN-<主题>.md`（自动同步至 [架构与变更 / ADR](/decisions/adr/)）。

## 架构方案模板约定 {#template}

每篇架构方案（L2 / L3 编码前必写）照 [伴生文档 6 条硬标准](/devlog/workflow/#doc-quality-bar) 写；架构页另须在对比表里写改表 / 改契约成本，并在证据边界里写回退开关或回滚路径。

## 原来的待立项专题 {#upcoming}

这里不再列状态，各项做到哪里看[开发线总览](/devlog/lanes/)。12-10 列的三项，去向如下（截至 2026-12-22）：

- 分佣规则后台（A4）：后端 12-18 已合并（代码仓库 #1220），还没部署，也没验收；后台页面在做。
- 第三批月结读模型（C1）：首单跑通后再做，条目见[后台运营增强排期](/decisions/changes/2026-12/20261203-2d79634e/)第三批第 22–23 条。
- 运营主动推送（`F-MSG-06`）：放在 P1，到时再立项。
