---
title: OINK 文档写作速查
linkTitle: OINK 写作速查
description: 在 site/content/devlog/ 与 site/content/context/ 编写新文档时可直接使用的 OINK 原生 Markdown 组件语法。
weight: 30
search_keywords: [markdown, mermaid, callout, steps, fields, wide, frontmatter, doc_status]
lastmod: 2026-12-10
---

在原生目录（`site/content/devlog/`、`site/content/context/`）撰写文档时，优先使用 OINK 的**原生 Markdown 扩展**——它们在 GitHub 与纯文本编辑器里同样可读，并在 `.md` 与 `llms-full.txt` 输出中保留干净源码。

## Front Matter 字段 {#front-matter}

```yaml {title="新页面头部模板（带日期文件名的记录）"}
---
title: 页面完整标题
linkTitle: 侧栏短标题（可选）
description: 一句话摘要，会进入栏目卡片、搜索摘要与 llms.txt
date: 2026-12-01          # 与文件名 YYYYMMDD- 的日期一致
doc_status: 现行          # 现行 / 快照 / 已被取代
lastmod: 2026-12-10       # 当天改过才加，写改动日期
draft: true               # 仍含未合并提案或未定事项时才保留
weight: 20
search_keywords: [同义词, 缩写, 模块名]
---
```

| 字段 | 什么时候写 | 怎么写 |
| --- | --- | --- |
| `title`、`description` | 所有页面必填 | `description` 一句话说清本页内容 |
| `date` | 只对文件名带日期（`YYYYMMDD-`）的记录必填 | 与文件名日期一致；不带日期的活文档（台账、规范、目录首页、上下文页）不写 |
| `doc_status` | 带日期文件名的页面必填 | 三个取值之一：`现行`、`快照`、`已被取代` |
| `superseded_by` | `doc_status: 已被取代` 时必填 | 写取代它的页面路径，如 `/devlog/reports/<文件名>/`，正文开头同时给出链接 |
| `lastmod` | 页面被修改的当天 | 写修改日期 |
| `draft` | 仍含未合并提案或未定事项 | 写 `draft: true`；提案都已合并或已定稿就删掉 |
{.wide}

每个取值的含义、「后续进展」提示块的固定写法与防过时规则见[交付规范 · 文档生命周期](/devlog/workflow/#lifecycle)，这里只讲怎么写。

> [!TIP] 给标题加上显式锚点 `{#id}`
> 写 `## 接口时序 {#api-sequence}` 可以让跨页面引用与反向链接保持稳定，不因标题微调而失效。

## 常用组件速查 {#components}

### 提示块（Alerts） {#alerts}

```markdown
> [!NOTE] 背景说明
> [!TIP] 实践建议
> [!IMPORTANT] 必须遵守的约束
> [!WARNING] 潜在风险或兼容提醒
> [!CAUTION] 破坏性操作警告
```

### 步骤列表（`{.steps}`） {#steps}

在有序列表紧接着的下一行写 `{.steps}`，即可渲染带编号步骤条：

```markdown
1. 先核对业务规则与契约。
2. 编写实现与单元测试。
3. 将排查结论记录到 `site/content/devlog/`。
{.steps}
```

### 参数与字段表（`{.fields}`） {#fields}

在普通 Markdown 表格下一行写 `{.fields}`，首列字段名会自动加锚点并进入本地搜索直达条目：

> [!WARNING] 三列及以上的对比表不要用 `{.fields}`
> `{.fields}` 只用于「项目 / 值」这类两列卡片；三列及以上的对比表、台账一律写 `{.wide}`，否则会被拆成字段列表、丢失列头。

```markdown
| 字段 | 说明 |
| --- | --- |
| `product_key` | 规范商品唯一键 |
| `rebate_fen` | 预估返利金额（单位：分） |
{.fields}
```

### 宽表（`{.wide}`） {#wide}

三列及以上的对比表、台账，在表格下一行写 `{.wide}`，按宽表渲染并保留全部列头：

```markdown
| 方案 | 优点 | 缺点 |
| --- | --- | --- |
| A | 改动小 | 需要人工核对 |
| B | 自动判错 | 要补脚本 |
{.wide}
```

### 图表与文件树 {#diagrams}

- **流程图 / 时序图 / 状态图**：直接使用 ```` ```mermaid ```` 围栏，按页自动离线渲染。
- **统计图表**：使用 ```` ```echarts ```` 围栏编写 JSON 配置。
- **思维导图**：使用 ```` ```markmap ```` 围栏（本站已在 `hugo.yml` 开启 `markmap: true`）。
- **目录树**：使用 ```` ```filetree ```` 围栏，每行可用 `# 注释` 自动对齐说明列。
