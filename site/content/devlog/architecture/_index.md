---
title: 架构方案与演进
linkTitle: 架构方案
description: 要负责人拍板的一页纸，以及 2026-12-16 以前写的方案页。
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

> [!IMPORTANT] 什么写到这里，什么写进 `docs/adr/`
> - **要负责人选方案**：写到本目录 `site/content/devlog/architecture/<YYYYMMDD>-<主题>.md`，一屏以内。不用负责人选的，直接按规划实现，不写页面。
> - **锁定技术栈或改变架构基线的决议**：写进 `docs/adr/NNNN-<主题>.md`（自动同步到[架构与变更 / ADR](/decisions/adr/)）。

## 原来的待立项专题 {#upcoming}

这里不再列状态，各项做到哪里看[开发线总览](/devlog/lanes/)。12-10 列的三项，去向如下（截至 2026-12-22）：

- 分佣规则后台（A4）：后端 12-18 已合并（代码仓库 #1220）并部署到测试环境，生产没部署，也没验收。后台页面评审三轮没过，停着，等负责人定要不要再改一轮。
- 第三批月结读模型（C1）：首单跑通后再做，条目见[后台运营增强排期](/decisions/changes/2026-12/20261203-2d79634e/)第三批第 22–23 条。
- 运营主动推送（`F-MSG-06`）：放在 P1，到时再立项。
