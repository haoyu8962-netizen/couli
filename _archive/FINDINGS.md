# Couli 仓库审查发现

基线为 [`0e13ef07535ec7f329d82fd1f78c83847cfe9178`](https://github.com/haoyu8962-netizen/couli/tree/0e13ef07535ec7f329d82fd1f78c83847cfe9178)，取样日为 2026-12-12（北京时间）。[审查地图](REVIEW_MAP.md) 给出模块、依赖、数据流和完整分片。行号以该提交计。

**复核后共 93 项。** 其中高 3 项、中 53 项、低 37 项。12 名审查者分别读完互斥单元，另 6 名各追一条跨模块链路。加上主审补充，共 144 个候选编号。由一名未参与前两轮的复核者逐条重读、验证，合并 48 个重复提报，剔除 3 个候选。按主要验证条件，14 项可使用基线原文观察，9 项通过交互复现，另外 70 项需要隔离样例、缺失数据源或模拟故障。

**2026-12-13 修复与验收**　[PR #55](https://github.com/haoyu8962-netizen/couli/pull/55) 分支已修复 93 项，对应 Issue 均已回填并关闭。Claude Opus 5.5（xhigh）第一轮通过 78 项，第二轮通过 12 项。[F03](#f03)、[F28](#f28)、[F51](#f51) 经两轮评审后按负责人裁定验收。

下文保留审查基线的现象、复现步骤和优先级。源码链接固定到当时的提交，每条均附 Issue、修复提交和验收评论。跨模块回归与验证边界见[工具验收记录](../site/content/devlog/acceptance/tooling-regressions.md)。

**审查时优先处理的三处问题**

- 默认文档站会删掉两句仍在生效的派工要求。先保护现行正文，再恢复发布产物。见 [F03](#f03)。
- Git 测试在继承调用方仓库定位变量时能改写外层仓库的历史或暂存区。见 [F01](#f01)。
- 品牌输出路径一旦误指向手写页面脚本，生成器会覆盖源码，并在复查时报成功。见 [F02](#f02)。

此外，建议先看 [F04](#f04) 的 C-35 暂停条件、[F05](#f05) 的“新人-01”漏分流、[F06](#f06) 的 DS-02 清单漏项和 [F37](#f37) 的构建窗口错配。工具中的合并、验收与路由结论只反映本仓库的输出，没有据此推定线上状态。

## 阅读索引

严重性按已验证的影响分级。**高**涉及错误写入、可能丢失源文件或默认发布裁掉现行指令。**中**会影响任务决策、批量结果、版本可信度或检查能否正确完成。**低**涉及影响范围有限的展示、交互、诊断及特殊输入。每级内按模块归组，点击编号进入原文。

| 领域 | 高 | 中 | 低 |
| --- | --- | --- | --- |
| 规划与待决事项 | — | [F04](#f04)–[F10](#f10) | [F57](#f57) |
| 台账、认领与验收 | — | [F11](#f11)–[F22](#f22) | [F58](#f58)–[F59](#f59) |
| 看板与 CSV | — | [F23](#f23) | [F60](#f60)–[F63](#f63) |
| Jev 分拣 | — | [F24](#f24)–[F29](#f29) | [F64](#f64)–[F69](#f69) |
| Git 基线与开发线总览 | — | [F30](#f30)–[F36](#f36) | [F70](#f70)–[F73](#f73) |
| 镜像、监听与发布 | [F03](#f03) | [F37](#f37)–[F44](#f44) | [F74](#f74)–[F81](#f81) |
| 文档体检 | — | [F45](#f45)–[F53](#f53) | [F82](#f82)–[F86](#f86) |
| 品牌与演示 | [F02](#f02) | [F54](#f54)–[F56](#f56) | [F87](#f87)–[F92](#f92) |
| 测试隔离 | [F01](#f01) | — | [F93](#f93) |

[修复验收](#repair-checks) · [基线验证与复现](#verification) · [候选编号对照](#trace) · [剔除理由](#rejected) · [未覆盖范围](#limits)

## 严重性高（3 项）

<a id="f01"></a>

### F01 · Git 测试能改动调用仓库的提交历史和暂存区

[Issue #56](https://github.com/haoyu8962-netizen/couli/issues/56) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/56#issuecomment-7654413523)

**隔离样例**　[`scripts/test-check-devlog.py:455–470`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L455-L470) · [`scripts/test-sync-oink-docs.py:245–263`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-oink-docs.py#L245-L263) · [`scripts/test-sync-dev-lanes.py:29–41`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-dev-lanes.py#L29-L41)、[`339–349`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-dev-lanes.py#L339-L349)、[`753–769`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-dev-lanes.py#L753-L769)

三个测试套件都用 `git -C` 指向临时库，却保留调用方的 Git 定位变量。外层仓库可能收到样例提交，或留下只在临时对象库里存在的索引条目。普通干净环境下的测试不触发。

- **验证**　仅在一次性外层库里暂存样例文件。让测试子进程的 `GIT_DIR` 和 `GIT_WORK_TREE` 指回它，运行 `RunTests.test_only_the_new_numbering_counts_as_merged`。外层提交数从 1 变 6，首个样例提交带入暂存文件。另用外层的临时绝对 `GIT_INDEX_FILE` 跑后两套的 Git 用例，索引分别多 2、1 项，再暂存独立文件后两次 `git write-tree` 均退出 128。
- **修复方向**　为所有测试 Git 子进程统一清除仓库、工作树、索引及对象库定位变量。断言一次性外层库的 HEAD、索引条目和可写性均不变。

<a id="f02"></a>

### F02 · 品牌生成器误覆盖手写源码后仍能通过检查

[Issue #57](https://github.com/haoyu8962-netizen/couli/issues/57) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/57#issuecomment-7654423353)

**隔离样例**　[`brand.config.json:91`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L91) · [`scripts/sync-brand.py:294–298`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L294-L298)、[`322–329`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L322-L329)、[`357–361`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L357-L361)、[`429–431`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L429-L431) · [`design/brand/index.html:7–8`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/index.html#L7-L8)、[`39–41`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/index.html#L39-L41)

把生成目标误配成 HTML 已引用的手写脚本或样式时，入口引用检查和输入保护都能通过。下一次生成会替换交互代码，尚未提交的内容也会丢失。

- **验证**　只在临时副本将 `preview.browserConfig` 改成 `design/brand/preview.js`，运行生成器再加 `--check` 复查。两次都退出 0，原 27,144 字节的脚本变成 10,631 字节的配置。`apply-brand.js` 和 `preview.css` 也能被对应输出覆盖。
- **修复方向**　将配置脚本、令牌样式与手写依赖分开登记，写前拒绝覆盖没有对应生成标记的文件。加入手写文件字节不变的回归测试。

<a id="f03"></a>

### F03 · 默认镜像在裁剪修订记录时删掉现行派工规则

[Issue #58](https://github.com/haoyu8962-netizen/couli/issues/58) · [修复 69babb66](https://github.com/haoyu8962-netizen/couli/commit/69babb66209581c5142e3ef39c3e8d57764c4fa1) · [按负责人裁定验收](https://github.com/haoyu8962-netizen/couli/issues/58#issuecomment-7655472798)

**基线**　[`规划/05_里程碑与任务拆分.md:3`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L3) · [`规划/09_平台能力验证/README.md:3`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/09_%E5%B9%B3%E5%8F%B0%E8%83%BD%E5%8A%9B%E9%AA%8C%E8%AF%81/README.md?plain=1#L3) · [`scripts/sync-oink-docs.py:1098–1107`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1098-L1107)、[`1264–1283`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1264-L1283)、[`1329–1344`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1329-L1344)、[`1361–1365`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1361-L1365)

修订分段只认少数起首词。与旧日期同段的现行正文被归为历史记录，超过默认三条后一起丢失。规划 05 的改动顺序和 BR、CAP、AC 编号引用约束在正式站都读不到，09 的来源说明也消失。

- **验证**　在原文、默认构建的 `/plan/05-milestones-tasks/` 及其 Markdown 输出、归档构建中检索“任何决策被推翻，先改本文再派任务”。原文和归档能找到，默认两种输出均找不到。
- **修复方向**　只裁剪明确标记的修订段，保留范围、规则、约束及无法确认归属的文字。对默认、零条和归档模式断言现行正文相同。

## 严重性中（53 项）

<a id="f04"></a>

### F04 · 总览把要求暂停的依赖概括成“不阻塞开发”

[Issue #82](https://github.com/haoyu8962-netizen/couli/issues/82) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/82#issuecomment-7654750104)

**基线**　[`规划/08_业务规则/14_待决策汇总.md:267`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L267) · [`docs/changes/20261113-裁定回写第九批.md:93`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/docs/changes/20261113-%E8%A3%81%E5%AE%9A%E5%9B%9E%E5%86%99%E7%AC%AC%E4%B9%9D%E6%89%B9.md?plain=1#L93) · [`scripts/kanban.py:1015–1024`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1015-L1024) · [`scripts/sync-dev-lanes.py:636–643`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L636-L643)、[`769`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L769)、[`775–776`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L775-L776)

C-35 明定“暂不处理，依赖它的部分不做”。看板保留了该处理意见，总览摘录时舍弃相关字段，给所有待负责人确认项加了同一个无阻塞结论。读者可能提前安排应暂停的工作。

- **验证**　生成总览，在负责人清单找到 C-35，再对照摘要和该小节开头。16 项被统一描述为不阻塞。该限制只涉及依赖 C-35 的部分。
- **修复方向**　保留条目的默认处理和限制信息，按项给出受影响范围。去掉没有逐项依据的统一承诺。

<a id="f05"></a>

### F05 · 明确要求交给 Jev 的“新人-01”没有进入待决清单

[Issue #83](https://github.com/haoyu8962-netizen/couli/issues/83) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/83#issuecomment-7654753012)

**基线**　[`规划/08_业务规则/14_待决策汇总.md:338–359`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L338-L359) · [`规划/06_待补信息清单.md:478`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L478) · [`scripts/kanban.py:1005–1042`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1005-L1042)、[`1419–1422`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1419-L1422) · [`scripts/jev-triage.py:155–171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L155-L171)

规则解析器只读几个固定小节，跳过 §14.8，06 又明确不重复登记，导致看板、负责人总览和 Jev 都缺少“新人-01”。§14.9 的六个字段问题也没有待验证记录。

- **验证**　对基线运行看板检查、导出 JSON 并试排。检查退出 0，`open_items` 找不到上述 7 行，16 个试排请求中没有“新人-01”。字段问题要先等 V-48 至 V-50 的实测，不能把 7 项全部加入本批分拣。
- **修复方向**　按表头和问题编号读取新表，分别记录已定、待验证和可送审状态。补上小节缺失告警，分拣前校验实测条件。

<a id="f06"></a>

### F06 · 直接派工任务 DS-02 从看板和 CSV 消失

[Issue #84](https://github.com/haoyu8962-netizen/couli/issues/84) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/84#issuecomment-7654754614)

**基线**　[`规划/05_里程碑与任务拆分.md:348`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L348)、[`441`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L441) · [`scripts/kanban.py:50–52`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L50-L52)、[`483–506`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L483-L506)、[`545–554`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L545-L554)

常规任务只接收固定线名前缀。三端组件目录任务 DS-02 有独立的依赖、验收和“进行中”标记，却没有被登记，无法从任务清单追踪。

- **验证**　对照 05 第 348 行和 345 个任务的 `id`，无 DS-02，`--check` 也没有报告。第 3.11 节的分端整改条目有不同的编号和范围。
- **修复方向**　为独立派工行增加有依据的任务线和状态映射，对无法归类的行报出源文件和行号，保留已明确归属父任务的子行。

<a id="f07"></a>

### F07 · 作废的 G-20 仍进入法务待办和未处理缺口

[Issue #85](https://github.com/haoyu8962-netizen/couli/issues/85) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/85#issuecomment-7654756429)

**基线**　[`规划/08_业务规则/14_待决策汇总.md:299`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L299) · [`规划/10_首个完整流程验收用例.md:790`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/10_%E9%A6%96%E4%B8%AA%E5%AE%8C%E6%95%B4%E6%B5%81%E7%A8%8B%E9%AA%8C%E6%94%B6%E7%94%A8%E4%BE%8B.md?plain=1#L790) · [`scripts/kanban.py:1025–1031`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1025-L1031)、[`1131–1133`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1131-L1133)、[`1387–1391`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1387-L1391)

§14.5 统一把所有条目标成进行中，验收表又把未识别的处理说明归到待办。两份原表已记录同一处理撤销，工具却继续催办并影响进度。

- **验证**　在 `open_items` 找到“规则缺口 G-20”，期限含“作废”，状态仍为“已按默认处理，待确认”，责任人为法务。§6.1 的缺口统计仍有 1 项待办。
- **修复方向**　按 G 编号归并两处处理结论，显式识别作废的优先级，保留历史明细并从活动清单和有效分母剔除。

<a id="f08"></a>

### F08 · 验收统计把明确的条件项计入必过项

[Issue #86](https://github.com/haoyu8962-netizen/couli/issues/86) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/86#issuecomment-7654761821)

**基线**　[`规划/10_首个完整流程验收用例.md:93–103`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/10_%E9%A6%96%E4%B8%AA%E5%AE%8C%E6%95%B4%E6%B5%81%E7%A8%8B%E9%AA%8C%E6%94%B6%E7%94%A8%E4%BE%8B.md?plain=1#L93-L103)、[`362`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/10_%E9%A6%96%E4%B8%AA%E5%AE%8C%E6%95%B4%E6%B5%81%E7%A8%8B%E9%AA%8C%E6%94%B6%E7%94%A8%E4%BE%8B.md?plain=1#L362) · [`scripts/kanban.py:1114–1130`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1114-L1130)、[`1387–1391`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1387-L1391)

统计只判断 CAP 单元格是否以长横线开头。AC-S1-58 的标题写明开关默认关，CAP 又说明开启前不计入出门，仍被纳入看板必过数。

- **验证**　检查 `parse_acceptance` 对第 362 行的判定，S1 的 95 项和合计 207 项都含这一行。临时移除这一行后两者均减 1。仓库没有足够的运行条件推算真实放行总数。
- **修复方向**　先按阶段、范围和启用条件筛选。无法确定开关时单列条件项，或将该计数准确标为 CAP 栏以长横线起始的记录数。

<a id="f09"></a>

### F09 · 两张已确认卡片仍计入待确认

[Issue #87](https://github.com/haoyu8962-netizen/couli/issues/87) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/87#issuecomment-7654764083)

**基线**　[`规划/00_总览与决策.md:267–268`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/00_%E6%80%BB%E8%A7%88%E4%B8%8E%E5%86%B3%E7%AD%96.md?plain=1#L267-L268) · [`scripts/kanban.py:1153–1162`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1153-L1162)、[`1377–1378`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1377-L1378)

§3.2 的行序号同时作为待确认计数，在判断“已确认”之前就加一。卡片状态和汇总给出相反结论。

- **验证**　看板的两张卡片都是 `done`，产品决策汇总却为 44 已完成、2 待确认、96%。按同一卡片口径应为 46 已确认、0 待确认。试排没有重复发送它们。
- **修复方向**　分开维护展示序号和状态计数，从最终卡片状态聚合进度。

<a id="f10"></a>

### F10 · 整节默认决策漏读时，看板检查仍成功

[Issue #88](https://github.com/haoyu8962-netizen/couli/issues/88) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/88#issuecomment-7654766197)

**隔离样例**　[`README.md:56`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/README.md?plain=1#L56) · [`规划/00_总览与决策.md:261`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/00_%E6%80%BB%E8%A7%88%E4%B8%8E%E5%86%B3%E7%AD%96.md?plain=1#L261) · [`scripts/kanban.py:1145–1164`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1145-L1164)、[`1696–1699`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1696-L1699)

解析器能发现已匹配小节的首列变化，却没记录是否找到 3.2 节。标题改变后整张表消失，检查未履行文档承诺。

- **验证**　只在副本把 00 的 3.2 小节号换成未匹配的编号，保留表格。`--local --check` 仍退出 0，只剩 44 个已完成项。
- **修复方向**　对必需小节分别记录表是否存在、表头是否有效及有效行数，区分缺表和空表。

<a id="f11"></a>

### F11 · 合法的台账依赖被读成空列表或一串单字符

[Issue #110](https://github.com/haoyu8962-netizen/couli/issues/110) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/110#issuecomment-7655579458)

**隔离样例**　[`docs/templates/task-ledger.md:21`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/docs/templates/task-ledger.md?plain=1#L21)、[`47`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/docs/templates/task-ledger.md?plain=1#L47) · [`scripts/kanban.py:254–278`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L254-L278)、[`360–374`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L360-L374) · [`scripts/sync-dev-lanes.py:595–603`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L595-L603)、[`945–946`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L945-L946)

块列表要求连字符前有空白，行内列表又在去注释前判断右括号。后续直接迭代解析结果，可能跳过未完成的依赖，也可能把已完成的依赖判为不存在。

- **验证**　令 B1-01a 未完成。把 `deps:` 下一行的 `- B1-01a` 顶格写会得到空列表和“可开工”，缩进两格则正确等待。`deps: [B2-01a] # first` 被拆成 8 个字符。
- **修复方向**　先处理引号和注释，再识别两种列表形式。逐项校验类型，报错指明文件，无法判定依赖的任务暂停推荐，独立数据照常展示。

<a id="f12"></a>

### F12 · 同一条任务既在近期合并列表又被推荐开工

[Issue #111](https://github.com/haoyu8962-netizen/couli/issues/111) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/111#issuecomment-7655580370)

**隔离样例**　[`scripts/kanban.py:611–616`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L611-L616)、[`723–732`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L723-L732)、[`1315–1324`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1315-L1324) · [`scripts/sync-dev-lanes.py:60–73`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L60-L73)、[`595–613`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L595-L613)、[`945–946`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L945-L946) · [`scripts/test-sync-dev-lanes.py:293–300`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-dev-lanes.py#L293-L300)

总览接受带常规提交前缀和 DSX 编号的合并标题，看板补正台账时只认行首裸编号且不含 DSX。台账晚于提交更新时，已完成的工作会被重复安排，下游仍被阻塞。

- **验证**　让台账保持 `todo`，主干提交标题为 `feat(agent): B3-03v 已合并 (#2)`。同页列入近期合并和可开工。用 B3-03t 作依赖时 B3-04a 仍在等待，`DSX-03a: finish (#1144)` 也未被补正。
- **修复方向**　统一使用实际支持的标题解析规则，保留作废优先和排除纯台账维护提交的约束。

<a id="f13"></a>

### F13 · 父任务已取消，残留子项仍被建议开工

[Issue #112](https://github.com/haoyu8962-netizen/couli/issues/112) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/112#issuecomment-7655581730)

**隔离样例**　[`规划/05_里程碑与任务拆分.md:212`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L212) · [`scripts/kanban.py:514`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L514)、[`533`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L533)、[`623–626`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L623-L626) · [`scripts/sync-dev-lanes.py:552–554`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L552-L554)、[`595–603`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L595-L603)、[`945–946`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L945-L946)

总览展开子任务时丢掉父任务的作废状态。若两处数据尚未同步，遗留台账行就会重新进入推荐清单。

- **验证**　对已取消且编号不复用的 B1-21，加入无依赖的 `todo` 子项 B1-21a。看板 CSV 显示父项已作废，总览却给子项标“可开工”。
- **修复方向**　保留父项状态，遇到已作废父项与活动子项的冲突时先提示核对，暂停推荐。

<a id="f14"></a>

### F14 · 无法匹配规划父项时，总览丢失子项的有效状态

[Issue #113](https://github.com/haoyu8962-netizen/couli/issues/113) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/113#issuecomment-7655582895)

**隔离样例**　[`scripts/kanban.py:611–620`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L611-L620)、[`1487`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1487) · [`scripts/sync-dev-lanes.py:551–560`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L551-L560)、[`586–603`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L586-L603)

看板把找不到父项的记录放进 `ledger.orphans`，仍能按提交和认领计算状态。总览只接收这批记录的原始状态，依赖会被误判为未满足，认领也会漏报。

- **验证**　令 QA-99a 台账仍是 `todo`，主干标题证明它已合并。看板给出 `state=done`，依赖它的 B3-03u 仍在等。另给 QA-99b 认领，单独查看总览仍称无人认领。
- **修复方向**　对已归组、未归组条目统一使用有效状态，未归组条目单列并保留异常提示。

<a id="f15"></a>

### F15 · 租约自然到期不会使看板缓存失效

[Issue #114](https://github.com/haoyu8962-netizen/couli/issues/114) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/114#issuecomment-7655584056)

**隔离样例**　[`scripts/kanban.py:703–708`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L703-L708)、[`717–719`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L717-L719)、[`1549–1578`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1549-L1578) · [`scripts/kanban/kanban.js:180–189`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L180-L189) · [`scripts/sync-dev-lanes.py:541–550`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L541-L550)、[`590–594`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L590-L594)

状态读取判断 `lease_until`，版本指纹只检查持有者的心跳是否过期。只有状态文件而没有持有者文件时，租约过期不改变版本，缓存会继续显示旧认领。

- **验证**　给一个进行中子项写入 1 分钟后到期的租约，保持文件不变，同日把时钟推进 2 分钟。旧看板版本相同、仍为“实现中”，新建看板识别为过期。
- **修复方向**　在版本中纳入有效状态租约的到期标志，或在最近一个到期时间让缓存失效。总览和任务明细使用同一时点的状态。

<a id="f16"></a>

### F16 · 新持有者继承了旧会话的过期结论

[Issue #115](https://github.com/haoyu8962-netizen/couli/issues/115) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/115#issuecomment-7655585462)

**隔离样例**　[`scripts/kanban.py:703–719`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L703-L719) · [`scripts/sync-dev-lanes.py:586–594`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L586-L594)、[`865–879`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L865-L879)

代码用新持有者覆盖会话名，却把两份记录的过期标志取逻辑或。一次正常交接也可能被提示为无人处理或可再次接手。

- **验证**　旧 `state` 的租约已过期，新 `holder` 来自另一会话且刚发心跳。结果同时出现新会话名、`expired=True` 和“其他会话可接手”。只验证展示判断，不推断任务锁已经被改动。
- **修复方向**　按会话身份和认领时间选出当前租约，跨会话冲突显示待核实，禁止拼接前任的过期状态。

<a id="f17"></a>

### F17 · 缺失的工程数据在清单、CSV 和总览里变成确定的进度结论

[Issue #116](https://github.com/haoyu8962-netizen/couli/issues/116) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/116#issuecomment-7656041381)

**缺源样例**　[`README.md:55`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/README.md?plain=1#L55) · [`scripts/kanban.py:1303–1328`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1303-L1328)、[`1347–1348`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1347-L1348)、[`1467–1470`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1467-L1470) · [`scripts/kanban/kanban.js:448–454`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L448-L454)、[`473–477`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L473-L477)、[`616–618`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L616-L618)、[`654–655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L654-L655) · [`scripts/sync-dev-lanes.py:550–563`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L550-L563)、[`798–800`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L798-L800)、[`881–883`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L881-L883)、[`945–946`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L945-L946)、[`963–965`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L963-L965)、[`985–988`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L985-L988)

台账或认领目录缺失时，部分区域说明未知，其他区域用空集合断定没有合并、没有认领、任务未入账或逾期。单独导出的 CSV 丢掉了告警。

- **验证**　缺源样本的 345 条 CSV 中，324 条标为“未入账”，其中 164 条没有规划状态可作依据。取样日有 126 项标记落后，总览同时声称无人认领、无待开工、近 7 天无合并。只移走运行目录也会把已认领样例列为可开工。
- **修复方向**　把仓库可读、台账可读、日志可查和认领可知分别传到消费处。只有成功读到空集合才写 0，保留规划已知状态和纯日历信息，认领未知时不直接建议开工。

<a id="f18"></a>

### F18 · 常设做法与文档结案在清单中被表示为已有代码合并

[Issue #117](https://github.com/haoyu8962-netizen/couli/issues/117) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/117#issuecomment-7656046581)

**基线**　[`规划/05_里程碑与任务拆分.md:170`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L170)、[`440`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L440)、[`453–455`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L453-L455) · [`scripts/kanban.py:394–395`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L394-L395)、[`536–543`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L536-L543)、[`621–630`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L621-L630) · [`scripts/kanban/kanban.js:14`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L14)、[`616–618`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L616-L618)、[`654–655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L654-L655)、[`688–705`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L688-L705)

“常设做法”和文档“已完成”被编码为 `merged`。前端按工程合并解释，零拆分任务也会显示“现有拆分都已合并”。

- **验证**　查看 CT-12、DETAIL-V3-WB、DSX-117、DSX-01，实际导出的已拆分数均为 0。CT-12 的详情又说明无交付物、不入台账。给其他任务提供有效台账后这四条仍有同样表现。
- **修复方向**　携带状态的依据，区分常设做法、文档结案和已有工程拆分合并，清单、卡片及 CSV 使用相同规则。

<a id="f19"></a>

### F19 · 作废拆分混入部分进度统计的分母

[Issue #118](https://github.com/haoyu8962-netizen/couli/issues/118) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/118#issuecomment-7656048020)

**隔离样例**　[`scripts/kanban.py:622–631`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L622-L631)、[`1415–1418`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1415-L1418)、[`1436–1438`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1436-L1438) · [`scripts/kanban/kanban.js:608`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L608)、[`616–619`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L616-L619)、[`654–655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L654-L655) · [`scripts/sync-dev-lanes.py:573–581`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L573-L581)

父任务状态和总览子项数排除作废项，清单、排序和 CSV 使用包括作废历史的列表长度。仅有作废项时，父项还能被计入已拆分总数。

- **验证**　用一个 `done` 和一个 `void` 子项，概览为 1/1，清单和 CSV 为 1/2，同时标为全部已合并。只有作废子项时，任务显示未入账却有 1 个拆分。
- **修复方向**　有效拆分、已合并数与已拆分父项使用同一组过滤条件。历史明细保留，另列作废数量。

<a id="f20"></a>

### F20 · 设计整改有台账后，规划摘要仍只读原表状态

[Issue #119](https://github.com/haoyu8962-netizen/couli/issues/119) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/119#issuecomment-7656049121)

**隔离样例**　[`规划/05_里程碑与任务拆分.md:440`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L440)、[`457`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L457) · [`scripts/kanban.py:621–641`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L621-L641)、[`1371–1372`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1371-L1372)、[`1409–1411`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1409-L1411)

任务卡已按台账更新，设计整改维度仍从 `doc_state` 汇总。同一任务在两个区域出现不同进度，违反有拆分后以台账为准的说明。

- **验证**　将 DSX-02 的唯一实现子项 DSX-02a 从 `todo` 改为 `done`。任务卡变为已合并，开发线合并数从 3 到 4，整改摘要仍是完成 3、待排 160。
- **修复方向**　用合并台账后的任务状态计算摘要，无有效拆分时才回退到规划。分开显示已有拆分合并与整体验收。

<a id="f21"></a>

### F21 · 代码仓库可打开但台账读取失败时，状态仍标为可用

[Issue #120](https://github.com/haoyu8962-netizen/couli/issues/120) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/120#issuecomment-7656051417)

**故障注入**　[`scripts/kanban.py:281–287`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L281-L287)、[`1303–1324`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1303-L1324)、[`1436–1442`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1436-L1442) · [`scripts/kanban/kanban.js:468–477`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L468-L477)

可用性取自仓库是否存在。批量读取失败被当成空台账，虽有“没有读到”的告警，后续视图仍按有效数据发布进度下降。

- **验证**　保持工程提交不变，只让工程库 `cat-file` 失败。`sources.ledger.available` 仍为真，已拆数由 9 变成 0，已合并的 DSX-02 回到待排。
- **修复方向**　分开表示仓库存在、引用可解析与台账读取成功。批量失败时保留上次可信状态及时间，或明确显示未知。

<a id="f22"></a>

### F22 · 单行错误台账让整个看板和总览无法使用

[Issue #121](https://github.com/haoyu8962-netizen/couli/issues/121) · [修复 92ff1134](https://github.com/haoyu8962-netizen/couli/commit/92ff11341e6c75cf14e6e81756c0a4b1e2b2119b) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/121#issuecomment-7655586739)

**隔离样例**　[`scripts/kanban.py:242–243`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L242-L243)、[`373`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L373)、[`1278–1284`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1278-L1284)、[`1313`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1313)、[`1631–1635`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1631-L1635) · [`scripts/sync-dev-lanes.py:544`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L544)、[`1085–1086`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1085-L1086)

依赖字段没有先校验类型，读取台账又在各来源的异常隔离之外。非零整数会被当成可迭代对象，导致任意一条坏记录阻断所有规划数据。

- **验证**　将临时台账的一个字段改为 `deps: 1`。看板检查抛出 `TypeError` 且没有输出报告，内存 HTTP 请求返回 500，总览采集也抛出相同异常。
- **修复方向**　逐条校验结构并报告文件路径，错误依赖保持未知。即使局部台账无效，也应允许查看独立的规划数据。

<a id="f23"></a>

### F23 · 重叠轮询让旧响应覆盖新看板

[Issue #123](https://github.com/haoyu8962-netizen/couli/issues/123) · [修复 fb034162](https://github.com/haoyu8962-netizen/couli/commit/fb03416210190a409e9ff07d83b9307569e8f83f) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/123#issuecomment-7656124388)

**交互复现**　[`scripts/kanban/kanban.js:150–158`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L150-L158)、[`166–191`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L166-L191)、[`781–782`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L781-L782)

定时器和页面重新可见都能发起取数，各轮没有顺序保护。较早请求最后完成时，页面和可下载的数据会一起倒退，直到下轮成功。

- **验证**　在浏览器让版本 A 正常加载，延迟 B 的看板响应，先让 C 返回，再放行 B。实测显示顺序为 A → C → B → C。使用真实计时器和本地模拟响应，未访问远端。
- **修复方向**　串行执行并合并重入，或为整轮请求分配序号，应用数据、时间和错误前校验序号。版本指纹本身没有大小顺序。

<a id="f24"></a>

### F24 · 邀请奖励中明确由负责人决定的发放规则没有随请求传递

[Issue #70](https://github.com/haoyu8962-netizen/couli/issues/70) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/70#issuecomment-7654654202)

**基线**　[`规划/06_待补信息清单.md:442`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L442)、[`448`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L448)、[`450`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L450) · [`scripts/kanban.py:951–953`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L951-L953)、[`972–980`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L972-L980) · [`scripts/jev-triage.py:13–22`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L13-L22)、[`169–191`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L169-L191)、[`280–293`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L280-L293)

“花钱的口径由负责人定”只在表前。解析后丢掉这条限制，奖励 #3 和 #5 与普通待选方案一样依赖分类结果。`review` 允许代理核查后继续交给 Jev，无法保证原文规定的决定权。

- **验证**　在基线试排中查“另一方还发不发”。对该条用离线桩返回“影响金额”和“有默认方案”为 1，其余为 0，结果为 `review`。仅证明这条路由可达，没有进行决策或回写。
- **修复方向**　为明确保留给负责人的题目传递结构化限制，优先路由到 `risk_or_manual`，保留分类和人工决策的区别。

<a id="f25"></a>

### F25 · 输出目标是目录时，整批请求完成后才发现无法保存

[Issue #71](https://github.com/haoyu8962-netizen/couli/issues/71) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/71#issuecomment-7654656597)

**隔离样例**　[`scripts/jev-triage.py:347–354`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L347-L354)、[`371–373`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L371-L373)、[`410–418`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L410-L418)

预检只检查父目录。结果路径本身已是目录时，最后一次文件替换才失败，整批结果无处可取，重跑会重复请求。

- **验证**　让输出指向可写目录里的现有子目录。4 条入选请求均到达离线替身，再因 `Is a directory` 退出 2，无结果文件。
- **修复方向**　分发前拒绝目录和其他不适用目标，输出准备失败时断言调用次数为 0。

<a id="f26"></a>

### F26 · 单条异常响应使整批分拣结果无法写出

[Issue #72](https://github.com/haoyu8962-netizen/couli/issues/72) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/72#issuecomment-7654659230)

**故障注入**　[`scripts/jev-triage.py:232–233`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L232-L233)、[`269–272`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L269-L272)、[`302–318`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L302-L318)、[`347–354`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L347-L354)、[`415–418`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L415-L418)

应答字段中的孤立 Unicode 代理码能被 JSON 解码。错误详情保留了该字符，最后写 UTF-8 时抛出未捕获的 `UnicodeEncodeError`，连其他成功项也丢失。

- **验证**　让第 2 条响应的概率为 JSON 转义字符串 `"\ud83d"`，其余 3 条正常。共处理 4 条，无结果文件，留下 1 个 `.part`。按约定应保存 3 条成功与 1 条失败并退出 1。
- **修复方向**　在记录错误时转义不可编码文本，保存时使用能表示孤立代理码的 JSON 转义，并在异常路径清理临时文件。

<a id="f27"></a>

### F27 · 负数试跑上限会选中接近整批的条目

[Issue #73](https://github.com/haoyu8962-netizen/couli/issues/73) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/73#issuecomment-7654660942)

**隔离样例**　[`scripts/jev-triage.py:363`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L363)、[`374`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L374)、[`383–385`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L383-L385)、[`410`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L410)

`--limit` 未拒绝负数。`-1` 成为 Python 切片的倒数终点，正式模式会向服务提交除最后一条以外的所有入选项。

- **验证**　基线试排原有 16 条，加 `--limit -1` 后为 15 条，加 `--limit 0` 后为 0。另给 4 条合格输入和上限 -1，离线替身收到 3 次调用，退出 0。
- **修复方向**　在参数解析阶段拒绝负整数，测试负数、0、1 和超出总数的上限。

<a id="f28"></a>

### F28 · 分拣请求丢失截止列中的前置条件

[Issue #74](https://github.com/haoyu8962-netizen/couli/issues/74) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [按负责人裁定验收](https://github.com/haoyu8962-netizen/couli/issues/74#issuecomment-7654662321)

**隔离样例**　[`scripts/kanban.py:958–980`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L958-L980) · [`scripts/jev-triage.py:97–108`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L97-L108)、[`183–191`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L183-L191)、[`280–293`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L280-L293)

看板把截止列单独放入 `due`，分拣器组装问题时没有带上它。若专业确认要求只写在这一列，模型无法区分有无该限制的两个事项。

- **验证**　在规划 06 的 A 节给一个负责人待确认项填入“财务确认后”。看板保留了该值，试排与删去该值的请求相同。离线桩返回无风险且有默认方案时可进入 `auto`，真实模型取值未知。
- **修复方向**　保留 `due` 原文，显式专业确认前置条件应在本地参与分流判定。

<a id="f29"></a>

### F29 · 引用另一条规则会让独立问题被误去重

[Issue #75](https://github.com/haoyu8962-netizen/couli/issues/75) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/75#issuecomment-7654664605)

**隔离样例**　[`scripts/kanban.py:978–980`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L978-L980)、[`1350–1358`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1350-L1358)、[`1419–1421`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1419-L1421) · [`scripts/jev-triage.py:169–171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L169-L171) · [`规划/08_业务规则/14_待决策汇总.md:45`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L45)

在任意字段识别到“待决策”的规则引用就标为同一事项。被引用规则由财务负责时，另一个需要负责人决定的问题可能也从试排消失。

- **验证**　在规划 06 第 115 行后加独立展示问题，原因填“返利规则见 BR-CALC-19（待决策，财务另定），这里只定卡片展示”。看板得到 `same_as=BR-CALC-19`，该展示问题没有进入试排。
- **修复方向**　只据显式同题标记去重，依赖或背景引用单独保留。为同一规则下两个不同决策人加对照样例。

<a id="f30"></a>

### F30 · 同秒的父子提交让看板和镜像一起选中旧主干

[Issue #99](https://github.com/haoyu8962-netizen/couli/issues/99) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/99#issuecomment-7655588239)

**隔离样例**　[`scripts/kanban.py:315–331`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L315-L331) · [`scripts/sync-oink-docs.py:1527–1534`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1527-L1534)、[`1565–1573`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1565-L1573) · [`scripts/sync-dev-lanes.py:537–550`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L537-L550)

两份主干引用按提交时间比较，只接受严格更晚的时间。提交同秒或父提交时钟偏快时，已存在的后代版本可能不被采用。多个页面看似一致，实际共同落后。

- **验证**　在临时库创建同秒父子提交 A、B，B 修改规划，令 HEAD 与 `refs/kanban/main` 指向 A，`origin/main` 指向 B。Git 确认落后 1，两个脚本却都取 A，总览和镜像检查称一致。移去旧引用后显示落后 1。
- **修复方向**　统一主干选择，先比较提交的祖先关系并采用后代。分叉时结合本轮成功拉取的记录，否则明确标注无法判断。

<a id="f31"></a>

### F31 · 工程锁定的规划版本领先主干时仍显示“与主干一致”

[Issue #100](https://github.com/haoyu8962-netizen/couli/issues/100) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/100#issuecomment-7655562833)

**隔离样例**　[`scripts/kanban.py:759–762`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L759-L762) · [`scripts/sync-dev-lanes.py:794–797`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L794-L797)

`SPEC_REF..planning` 为零只说明主干没有独有提交。当工程依赖了尚未进入规划主干的版本时，页面隐藏了这一差异。

- **验证**　把 `SPEC_REF` 写为规划主干的一个本地子提交。两侧差额为 1 和 0，指标却是 `behind=0`，总览显示一致。
- **修复方向**　先比较完整提交号，再用双向差额区分落后、领先和分叉。任一端无法解析时保留未知。

<a id="f32"></a>

### F32 · 回退到本地代码分支后，总览仍声称读取远端主干

[Issue #101](https://github.com/haoyu8962-netizen/couli/issues/101) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/101#issuecomment-7655564919)

**隔离样例**　[`scripts/kanban.py:315–331`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L315-L331)、[`1311–1316`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1311-L1316) · [`scripts/sync-dev-lanes.py:791–793`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L791-L793)、[`1040`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1040)

缺两份远端引用时看板允许回退并发出告警。总览仍把本地 SHA 标成远端主干，还把本地台账的完成记录计入合并数。

- **验证**　临时工程库只留 HEAD，在本地台账加入一项 `done`。生成页同时出现回退告警、“代码仓库远端主干”和子任务已合并 1/1，页尾仍声称不读本机分支。
- **修复方向**　携带实际引用类型，清楚区分本地观察与主干合并。远端不可验证时避免给出已合并断言。

<a id="f33"></a>

### F33 · 一次 Git 读取失败会让同一个提交持续显示空规划

[Issue #102](https://github.com/haoyu8962-netizen/couli/issues/102) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/102#issuecomment-7655566052)

**故障注入**　[`scripts/kanban.py:66–70`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L66-L70)、[`281–287`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L281-L287)、[`333–336`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L333-L336)、[`1570–1578`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1570-L1578)

批量读文件失败被折成空字典，`Docs.use` 仍把该提交记为已加载。Git 恢复后，同一进程即使重新生成看板也不会再取这份规划。

- **验证**　只让首次规划 `cat-file` 失败，恢复后改动运行状态触发新版本。两轮都是 0 个任务并有 18 条告警，实际取文件只尝试 1 次。
- **修复方向**　仅在读完且结果有效后更新缓存提交号。失败时显示上次可用快照和异常，允许在同一 SHA 重试。

<a id="f34"></a>

### F34 · Git 二次比较失败会清除已知的未合并提示

[Issue #103](https://github.com/haoyu8962-netizen/couli/issues/103) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/103#issuecomment-7655570057)

**故障注入**　[`scripts/sync-oink-docs.py:1568–1573`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1568-L1573)、[`1586–1593`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1586-L1593)、[`1625–1627`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1625-L1627)、[`1732–1736`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1732-L1736)

第一轮已发现本地与主干不同，按共同祖先进一步分类时却把比较失败替换成空差集。页面保留本地改动但不再标注，读者无法判断版本。

- **验证**　只在本地删除规划 06 的 Q-A13。正常时该页提示未合并。仅令后续工作树差异查询返回 `None`，页面仍缺此行，`known=True`，差异标记消失。
- **修复方向**　区分比较失败和确实没有差异，未能分类的已知差异标为待核实，让检查报告失败并可重试。

<a id="f35"></a>

### F35 · 总览里的文档体检忽略指定的工程仓库

[Issue #104](https://github.com/haoyu8962-netizen/couli/issues/104) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/104#issuecomment-7655571438)

**隔离样例**　[`scripts/sync-dev-lanes.py:502–507`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L502-L507)、[`537–544`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L537-L544)、[`667`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L667)、[`1091–1099`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1091-L1099) · [`scripts/check-devlog.py:1022–1033`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1022-L1033)、[`1534–1549`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1534-L1549)

`--code-repo` 传给看板，体检却重新按环境或同级目录选择工程库。同一张总览会用两套历史核对任务与手写记录。

- **验证**　让命令行选择的临时库与默认路径不同，在手写页引用所选主干 SHA。总览体检提示找不到，显式向体检传同一路径后该提示消失。
- **修复方向**　入口只解析一次代码仓库路径，传递给所有事实采集函数。

<a id="f36"></a>

### F36 · 拉取模式改变后，总览仍显示上次状态

[Issue #105](https://github.com/haoyu8962-netizen/couli/issues/105) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/105#issuecomment-7655572748)

**隔离样例**　[`scripts/sync-dev-lanes.py:709–718`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L709-L718)、[`731`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L731)、[`1059–1069`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1059-L1069) · [`scripts/test-sync-dev-lanes.py:710–724`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-sync-dev-lanes.py#L710-L724)

为了忽略纯时间变化，写页比较删除了整行拉取说明。在线、离线或失败状态改变而提交不变时，页面可能保留相反说法。

- **验证**　用同一 SHA 的本地远端，先不拉取生成，再正常拉取。`--stdout` 已显示本次拉取，落盘页仍写没有拉取。反向执行也可复现。
- **修复方向**　只归一化时间值，保留成功、未尝试、本次失败和上次失败的语义差异。

<a id="f37"></a>

### F37 · 体检用固定 14 天清单核对所有构建模式

[Issue #127](https://github.com/haoyu8962-netizen/couli/issues/127) · [修复 d9ea3ece](https://github.com/haoyu8962-netizen/couli/commit/d9ea3ece3edb154169e337dff110ea9074a66413) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/127#issuecomment-7656131953)

**基线与样例**　[`scripts/sync-oink-docs.py:2106–2113`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2106-L2113)、[`2171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2171)、[`2199–2204`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2199-L2204) · [`scripts/check-devlog.py:1053–1067`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1053-L1067)、[`1641–1662`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1641-L1662)、[`2093`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2093) · [`scripts/sync-dev-lanes.py:502–507`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L502-L507)、[`667`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L667)

同步器按命令行选择页面，体检和总览却重建默认地址清单。缩短窗口会放过实际断链，扩大到归档范围又会阻断已存在的输出。

- **验证**　在独立副本给构建和检查都传 `--changes-days 1`。5 篇手写源页有 12 处相关引用，去掉 1 篇草稿后，4 篇已发布页的 11 处引用仍指向 2 个未生成目标，检查为 0 错误。例如 `site/content/devlog/audits/20261206-app-uiux-gemini-review.md:20,90,180`。反向给手写页加 `/plan/llms-full.txt` 并用 `--include-archive`，目标已生成却报错退出 1。
- **修复方向**　把本轮实际选页、输出格式和窗口作为同一份参数传给总览和体检。按构建模式对照产物跑双向测试。

<a id="f38"></a>

### F38 · 新增手写页后，菜单指向主干不存在的文件

[Issue #128](https://github.com/haoyu8962-netizen/couli/issues/128) · [修复 7b93dcb0](https://github.com/haoyu8962-netizen/couli/commit/7b93dcb020d92ae0dc74d10861fdbb6edfc5a91d) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/128#issuecomment-7656528322)

**隔离样例**　[`scripts/sync-oink-docs.py:1753–1779`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1753-L1779)、[`1863–1869`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1863-L1869)、[`1912–1927`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1912-L1927)、[`1974–1987`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1974-L1987) · [`site/layouts/_partials/actions/page-urls.html:27–29`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L27-L29)、[`42–54`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L42-L54)

监听输入不含手写页清单，检查也未比较预期的 `mirror.json`。菜单把“不在名单内”当作“主干存在”。

- **验证**　首次同步后新增未提交的 `site/content/context/new.md`，保持 Git 引用和镜像源不变。监听快照不变，`--check` 返回 0。单独渲染该页出现无效的编辑和历史链接，重新同步后消失。
- **修复方向**　用同一已核实提交的远端路径集合决定菜单，监听手写页增删，在检查模式比较预期站点数据。

<a id="f39"></a>

### F39 · 未来变更会提前挤出正常记录，并生成没有目标的链接

[Issue #91](https://github.com/haoyu8962-netizen/couli/issues/91) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/91#issuecomment-7655404080)

**隔离样例**　[`scripts/sync-oink-docs.py:711–717`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L711-L717)、[`731–747`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L731-L747)、[`786–796`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L786-L796)、[`1677`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1677)、[`1729–1730`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1729-L1730)、[`1894–1909`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1894-L1909)

同步器将未来日期纳入窗口及站内 URL，Hugo 的正式构建随后排除该页。最新日期还会推移收录窗口，其他正常记录提前退出。

- **验证**　以取样日为时钟，新增 `docs/changes/20261213-future.md`，由一个现行指南相对引用。检查和构建均通过，但正式链接目标不存在，原 11 月 26 日至 28 日的 5 份变更退出窗口。把普通指南命名为 `20990101-x04.md` 也会出现链接存在而页面未发布的情况。
- **修复方向**　以站点时区计算可发布时间，在确定窗口、页面总数和可链接地址前拒绝或暂缓未来记录。

<a id="f40"></a>

### F40 · 代码围栏里的日期示例会被裁剪和倒排

[Issue #92](https://github.com/haoyu8962-netizen/couli/issues/92) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/92#issuecomment-7655408723)

**隔离样例**　[`scripts/sync-oink-docs.py:1197–1209`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1197-L1209)、[`1249–1268`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1249-L1268)、[`1318–1334`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1318-L1334)、[`1361–1385`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1361-L1385)、[`1426–1427`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1426-L1427)

先按空行切段后，围栏中后半段丢失代码上下文。以日期开头的输入行被当成文档修订，复制示例会得到与源文件不同的数据。

- **验证**　在指南开头的文本围栏内放表头、空行和 4 行连续 ISO 日期日志。默认镜像丢掉第一行日志，其余 3 行倒排并插入 `[!DETAILS]` 标记。再次检查仍通过。
- **修复方向**　在切段前保护完整的围栏及代码块，修订提取只处理正文段落。断言同步后围栏内容逐字一致。

<a id="f41"></a>

### F41 · 首次同步与启动监听之间的修改可能一直不显示

[Issue #129](https://github.com/haoyu8962-netizen/couli/issues/129) · [修复 7b93dcb0](https://github.com/haoyu8962-netizen/couli/commit/7b93dcb020d92ae0dc74d10861fdbb6edfc5a91d) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/129#issuecomment-7656535860)

**隔离样例**　[`scripts/sync-oink-docs.py:1661–1662`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1661-L1662)、[`1701–1704`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1701-L1704)、[`1732–1736`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1732-L1736)、[`1970–1985`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1970-L1985)、[`2047–2050`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2047-L2050)、[`2138`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2138)、[`2176–2179`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2176-L2179)

首轮监听采样把同步完成后才写入的版本当作已同步基线。若没有另一处文件或引用变化，预览会持续显示旧文本。

- **验证**　首次同步后、监听取第一次快照前改动 `docs/brand-integration.md`，保持引用不变。有限运行 3 轮，每轮检查引用，重同步 0 次，镜像没有新句。改在读取 Git 差异后、读取正文前保存，新句会入站，却缺少未合并提示。
- **修复方向**　把首次生成前的快照交给监听线程，写完后复查源文件和引用是否变化。只在成功同步后推进基线。

<a id="f42"></a>

### F42 · 构建持锁时，另一进程仍能把不同模式的总览写入正式站

[Issue #130](https://github.com/haoyu8962-netizen/couli/issues/130) · [修复 7b93dcb0](https://github.com/haoyu8962-netizen/couli/commit/7b93dcb020d92ae0dc74d10861fdbb6edfc5a91d) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/130#issuecomment-7656537216)

**隔离样例**　[`scripts/sync-oink-docs.py:1956–1958`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1956-L1958)、[`2122–2136`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2122-L2136) · [`scripts/sync-dev-lanes.py:1065–1086`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1065-L1086)、[`1118–1124`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1118-L1124)

镜像和构建受锁保护，总览却在锁外刷新，独立命令与预览线程也能直接写入。选页与总览不一致时会发布无目标的站内链接。

- **验证**　让 1 天窗口构建在同步完成、Hugo 启动前执行另一进程的默认 `sync-dev-lanes.py --no-fetch`。两次命令都成功，正式总览指向未被本轮收录的旧变更。
- **修复方向**　所有总览写入者共用同步锁，按本轮选项在锁内完成最终生成及发布。耗时的外部查询可提前进行。

<a id="f43"></a>

### F43 · 归档切回现行模式时，总览体检会引用即将删除的栏目

[Issue #131](https://github.com/haoyu8962-netizen/couli/issues/131) · [修复 d9ea3ece](https://github.com/haoyu8962-netizen/couli/commit/d9ea3ece3edb154169e337dff110ea9074a66413) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/131#issuecomment-7656133067)

**隔离样例**　[`scripts/sync-oink-docs.py:1849–1861`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1849-L1861)、[`2122–2132`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2122-L2132) · [`scripts/sync-dev-lanes.py:502–507`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L502-L507) · [`scripts/check-devlog.py:1058–1064`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1058-L1064)

总览先运行体检，随后才清理不再收录的栏目。体检把磁盘上遗留的栏目首页纳入有效地址，即使本轮使用默认模式，也能留下失真的健康结论。

- **验证**　在首页引用 `/decisions/proposals/`，先归档同步，再默认构建。总览显示没有问题，实际目标已移除，随即独立复查出现 1 个链接错误。
- **修复方向**　先确定并应用本轮栏目清单，再运行总览体检。不要把上次构建的目录直接当成本次输出。

<a id="f44"></a>

### F44 · 远端手写页清单查询失败时，菜单反而显示编辑与历史操作

[Issue #132](https://github.com/haoyu8962-netizen/couli/issues/132) · [修复 7b93dcb0](https://github.com/haoyu8962-netizen/couli/commit/7b93dcb020d92ae0dc74d10861fdbb6edfc5a91d) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/132#issuecomment-7656539368)

**故障注入**　[`scripts/sync-oink-docs.py:1758–1779`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1758-L1779)、[`1985–1988`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1985-L1988) · [`site/layouts/_partials/actions/page-urls.html:27–29`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L27-L29)、[`42–53`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L42-L53)

当提交号已知、只有手写路径查询失败时，`None` 被写成空的未合并名单，远端提交号却仍然存在。模板据此为本地独有文件生成错误链接，监听器也把本轮当作成功。

- **验证**　先同步一篇仅在本地存在的手写页，确认没有这两个入口。随后只让第一次 `ls-tree` 查询 `site/content` 失败。连续 3 轮只查询 1 次，排除名单为空，Hugo 重新生成两个入口。手动同步才恢复。
- **修复方向**　单独记录清单是否可用。未知时隐藏无法核实的操作，保留重试信号，避免把读取失败写成没有差异。

<a id="f45"></a>

### F45 · 体检遇到不可读的页面时会静默少查文件

[Issue #135](https://github.com/haoyu8962-netizen/couli/issues/135) · [修复 ffab4ed7](https://github.com/haoyu8962-netizen/couli/commit/ffab4ed7b7f8ae0476725a2cbc4825fb743cc78f) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/135#issuecomment-7656543689)

**故障注入**　[`scripts/check-devlog.py:950–953`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L950-L953)、[`2092`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2092)、[`2121–2133`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2121-L2133)、[`2148–2153`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2148-L2153)

读取手写页时将所有 `OSError` 当作文件刚被删除。权限问题或存储错误会让该页跳过全部检查，最终还可能返回成功。

- **验证**　在隔离目录给唯一不合格的手写页制造读取失败。读取页数从 1 变 0，原有 2 个错误变成 0 错误、0 提醒。
- **修复方向**　仅对已确认消失的文件跳过。其余读取错误携带相对路径计作 ERROR，继续检查其他页面。

<a id="f46"></a>

### F46 · 另起一行的发布日期和草稿配置在体检中消失

[Issue #136](https://github.com/haoyu8962-netizen/couli/issues/136) · [修复 ffab4ed7](https://github.com/haoyu8962-netizen/couli/commit/ffab4ed7b7f8ae0476725a2cbc4825fb743cc78f) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/136#issuecomment-7656544963)

**隔离样例**　[`scripts/check-devlog.py:297–301`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L297-L301)、[`766–790`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L766-L790)、[`809`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L809)、[`1104–1126`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1104-L1126)、[`2114`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2114) · [`site/content/devlog/workflow.md:171–179`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L171-L179)

顶层标量另起一行时只做格式检查，丢弃解析值。检查与 Hugo 对哪些页面会发布的结论不同。

- **验证**　让 `publishDate:` 下一行缩进写未来日期、`expiryDate:` 下一行写过去日期，或 `draft:` 下一行写 `true`。体检读成空值，实际三个页面均未输出。
- **修复方向**　保留并校验续行标量。若只支持单行写法，发现这类输入时应明确报告，不应静默按空值处理。

<a id="f47"></a>

### F47 · 自定义页面输出既会被误报缺失，也会放过不存在的 RSS

[Issue #137](https://github.com/haoyu8962-netizen/couli/issues/137) · [修复 2eb8379d](https://github.com/haoyu8962-netizen/couli/commit/2eb8379dc20f298779621bc194c23222d05e67a0) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/137#issuecomment-7656548120)

**隔离样例**　[`scripts/check-devlog.py:1616–1621`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1616-L1621)、[`1641–1651`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1641-L1651)、[`2108–2114`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2108-L2114) · [`site/content/context/_index.md:8`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/context/_index.md?plain=1#L8) · [`site/content/AGENTS.md:19`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/AGENTS.md?plain=1#L19)

体检未完整读取 YAML 列表，也未让页面覆盖配置替代默认格式。链接判定与最终产物脱节。

- **验证**　将 context 首页原有 `outputs` 等价改成短横列表，实际仍生成 `/context/llms-full.txt`，体检报错。另建只输出 HTML 和 Markdown 的子分区，体检却接受不存在的 `index.xml`。
- **修复方向**　解析行内和块状输出列表。逐页覆盖优先于默认值，为每种输出格式建立实际可访问文件清单。

<a id="f48"></a>

### F48 · 代码示例和注释被当作真实链接或有效锚点

[Issue #138](https://github.com/haoyu8962-netizen/couli/issues/138) · [修复 70f9ac34](https://github.com/haoyu8962-netizen/couli/commit/70f9ac34b47089b1edcf2b7801efa2f7a007c3d7) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/138#issuecomment-7657172174)

**隔离样例**　[`scripts/check-devlog.py:1573–1579`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1573-L1579)、[`1627–1629`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1627-L1629) · [`site/content/context/writing-for-oink.md:41–42`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/context/writing-for-oink.md?plain=1#L41-L42)

链接提取仅跳过部分行内代码，锚点推导又对隐藏文字和示例生效。两者会让正确页面报错，也能让无目标链接漏报。

- **验证**　在注释、四空格代码、双反引号片段内各放一个示例链接。Hugo 没有生成对应 href，体检却报 3 个错误。把锚点只写在代码或注释中，实际指向它的链接又无提醒。基线示例中也能提取出并未渲染的 `api-sequence`。
- **修复方向**　按实际可见 Markdown 块和行内代码范围提取链接及目标，使用渲染后的 id 核对样例。

<a id="f49"></a>

### F49 · 快照更新提示块与渲染范围不一致，过时的合并状态漏报

[Issue #139](https://github.com/haoyu8962-netizen/couli/issues/139) · [修复 a8cde884](https://github.com/haoyu8962-netizen/couli/commit/a8cde884ad8d4b0a01f58fdde95a3f5735813c4f) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/139#issuecomment-7657180326)

**隔离样例**　[`scripts/check-devlog.py:1361–1371`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1361-L1371)、[`1510–1528`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1510-L1528) · [`site/content/devlog/workflow.md:135`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L135)、[`150–156`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L150-L156)

检查只依赖每行的引用前缀并跳过提示标题，未核对提示是否在文首或可见。状态写在提示标题或同一引用块的延续行时会漏掉，隐藏提示还能消掉历史提醒。

- **验证**　给已合并的规划 #48 建快照，在“后续进展”提示的首行正文后紧接顶格的“规划 PR #48 待合并”。Hugo 把两行放进同一提示块，检查没有预期错误。另把唯一提示放入页尾注释，正文提醒也消失。
- **修复方向**　只承认可见的文首更新块，按解析后的块范围检查标题、正文和延续行。

<a id="f50"></a>

### F50 · 证据表中唯一的文字未被渲染，体检仍判合格

[Issue #140](https://github.com/haoyu8962-netizen/couli/issues/140) · [修复 70f9ac34](https://github.com/haoyu8962-netizen/couli/commit/70f9ac34b47089b1edcf2b7801efa2f7a007c3d7) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/140#issuecomment-7657173449)

**隔离样例**　[`scripts/check-devlog.py:1233–1235`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1233-L1235)、[`1274–1278`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1274-L1278)、[`1305–1312`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1305-L1312) · [`site/content/devlog/workflow.md:111–112`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L111-L112)、[`171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L171)

必备表校验只用渲染分析定位数据行，随后回到原行找文字。多出来的列被渲染器丢弃，也能满足“有正文”的要求。

- **验证**　修改测试样本 `GOOD_REPORT` 的三列证据表，只在第 4 列写文字，前三列留空。检查无诊断，Hugo 实际给出 3 个空的 `td`。
- **修复方向**　按最终可见列判断数据行是否有效。必备证据仅存在于被丢弃单元格时，应报告缺失并附行号。

<a id="f51"></a>

### F51 · 四空格缩进的代码示例被误认作实际 Mermaid 图

[Issue #141](https://github.com/haoyu8962-netizen/couli/issues/141) · [修复 70f9ac34](https://github.com/haoyu8962-netizen/couli/commit/70f9ac34b47089b1edcf2b7801efa2f7a007c3d7) · [按负责人裁定验收](https://github.com/haoyu8962-netizen/couli/issues/141#issuecomment-7657169301)

**隔离样例**　[`scripts/check-devlog.py:354–386`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L354-L386)、[`1351–1353`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1351-L1353)、[`2063–2073`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2063-L2073) · [`scripts/test-check-devlog.py:1025–1046`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L1025-L1046)、[`1279–1284`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L1279-L1284) · [`site/content/devlog/workflow.md:109`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L109)

解析围栏前去掉了全部起始空白。Hugo 视为普通缩进代码的示例因此也能满足必备图要求。

- **验证**　把合格报告的唯一图整段缩进 4 个空格。体检通过，Hugo 显示带反引号的字面代码。
- **修复方向**　按所在列表或引用计算缩进，先排除缩进代码，再判断实际围栏。

<a id="f52"></a>

### F52 · 本页级联的未来日期未被检查，Hugo 会跳过该页

[Issue #142](https://github.com/haoyu8962-netizen/couli/issues/142) · [修复 ffab4ed7](https://github.com/haoyu8962-netizen/couli/commit/ffab4ed7b7f8ae0476725a2cbc4825fb743cc78f) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/142#issuecomment-7656546640)

**隔离样例**　[`scripts/check-devlog.py:759–769`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L759-L769)、[`1104–1119`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1104-L1119) · [`scripts/test-check-devlog.py:1496–1523`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L1496-L1523) · [`site/content/devlog/notes/oink-local-setup.md:129`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/notes/oink-local-setup.md?plain=1#L129)

无条件、块状的本页 `cascade.date` 只被记录成日期存在。脚本停止使用后备日期，却没检查级联值本身。这一触发条件与项目已声明的上级继承、指定其他目标或花括号写法不同。

- **验证**　在本页的 `cascade:` 下缩进写 `date: 2027-01-01`。固定检查时钟为 2026-12-10，顶层同日期会报错，级联形式无提示。Hugo 在该时点不发布，时钟推进到 2027-12-10 后发布。
- **修复方向**　保留本页无条件级联值，按 Hugo 的日期优先级计算有效日期，对照不同时钟下的输出清单。

<a id="f53"></a>

### F53 · 体检拒绝 Hugo 能正常解析的源页、目录首页和主题资源

[Issue #143](https://github.com/haoyu8962-netizen/couli/issues/143) · [修复 2eb8379d](https://github.com/haoyu8962-netizen/couli/commit/2eb8379dc20f298779621bc194c23222d05e67a0) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/143#issuecomment-7656549628)

**隔离样例**　[`scripts/check-devlog.py:182`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L182)、[`1608–1621`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1608-L1621)、[`1632–1655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1632-L1655)、[`2105–2109`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2105-L2109) · [`site/hugo.yml:76`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/hugo.yml#L76)、[`111–114`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/hugo.yml#L111-L114)

地址表少了 Markdown 源文件到站内地址的映射、显式 HTML 首页和主题发布的资源，检查会把可以访问的目标判为不存在。

- **验证**　从新建的 context 手写页分别链接到 `project-map.md`、`/context/project-map/index.html` 和 `/images/logo-mark.svg`。Hugo 将前两处改写到现有目录，标志也已输出，体检却给出 3 个错误并退出 1。
- **修复方向**　把本次实际生成的页面别名和主题资源加入清单，源文件按当前页所属的源码目录解析，再映射到站点地址。

<a id="f54"></a>

### F54 · 返利颜色别名缺失时，生成检查通过但品牌绑定中断

[Issue #60](https://github.com/haoyu8962-netizen/couli/issues/60) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/60#issuecomment-7654425782)

**隔离样例**　[`brand.config.json:58–59`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L58-L59) · [`scripts/sync-brand.py:36–42`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L36-L42)、[`377–386`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L377-L386) · [`design/brand/apply-brand.js:9–21`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L9-L21)、[`37–45`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L37-L45)、[`60–75`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L60-L75)、[`93`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L93)

必填集合遗漏了绑定器无条件读取的两个角色。配置有缺项也能发布，绑定器随后抛错，后续标志切换、图标和复制等功能未注册。独立的演示脚本仍能渲染首页。

- **验证**　分别移除 `rebateText` 和 `rebateBackground`，重新生成再检查，两次均以 39 个别名通过。真实绑定脚本在读取 `cssVariable` 时抛出 `TypeError`，只完成 8 或 9 个别名。
- **修复方向**　把两项纳入必填集合，用绑定器实际消费的角色清单建立生成检查和最小初始化测试。

<a id="f55"></a>

### F55 · 第二次替换失败使品牌 CSS 和 JS 处于不同版本

[Issue #61](https://github.com/haoyu8962-netizen/couli/issues/61) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/61#issuecomment-7654428179)

**故障注入**　[`scripts/sync-brand.py:415`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L415)、[`419–434`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L419-L434)、[`445–465`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L445-L465) · [`design/brand/apply-brand.js:60–69`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L60-L69)

脚本先写完两份临时文件，再依次替换旧文件。第二次替换失败时只清理临时文件，已发布的 CSS 无法恢复，样式、说明与复制值相互矛盾。

- **验证**　改变画布浅色为 `#FDFDFD`，只对 JS 的替换注入 `OSError`。生成退出 2，新 CSS 已生效，配置仍是 `#F6F5F3`。随后 `--check` 只报 JS 漂移。
- **修复方向**　保留可恢复的旧文件，失败时回滚前面已替换的产物并报告回滚结果，或成组发布后一次切换版本。

<a id="f56"></a>

### F56 · 按品牌配置迁移资源后，看板仍读取旧 CSS 和标志

[Issue #62](https://github.com/haoyu8962-netizen/couli/issues/62) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/62#issuecomment-7654430692)

**隔离样例**　[`brand.config.json:10`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L10)、[`27`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L27) · [`scripts/sync-brand.py:345–349`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L345-L349)、[`407–408`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L407-L408) · [`scripts/kanban.py:1597–1598`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1597-L1598)、[`1625–1635`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1625-L1635)、[`1647–1659`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1647-L1659)

生成器和演示按配置读取资源，看板路由与单文件导出写死旧路径。旧文件存在就继续显示旧资源，移走后路由失败，导出终止。

- **验证**　把 `tokens.css` 与演示入口的 href 一起改到同目录新文件，或把 `assets.logoMark` 指向已登记的单色标志。生成复查通过，快照仍含旧资源。移走相应旧文件，内存请求返回 500，导出因找不到文件失败。
- **修复方向**　从根配置统一解析看板依赖。若路径固定为公共接口，则把这些固定路径纳入写前校验。

## 严重性低（37 项）

<a id="f57"></a>

### F57 · 负责人队列以外的事项全部被归给四类专业方

[Issue #89](https://github.com/haoyu8962-netizen/couli/issues/89) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/89#issuecomment-7654768407)

**基线**　[`规划/06_待补信息清单.md:393`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L393) · [`规划/08_业务规则/14_待决策汇总.md:263–264`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L263-L264)、[`268–269`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/08_%E4%B8%9A%E5%8A%A1%E8%A7%84%E5%88%99/14_%E5%BE%85%E5%86%B3%E7%AD%96%E6%B1%87%E6%80%BB.md?plain=1#L268-L269) · [`scripts/kanban.py:1419–1422`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1419-L1422)、[`1431–1433`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1431-L1433) · [`scripts/kanban/kanban.js:322–325`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L322-L325)

用决策总量减去负责人队列得到 28 项，摘要统一说在等法务、财务、运营或契约线，无法反映实际需要谁推进。

- **验证**　在同一组活动且未标重复的卡片中按 `owner` 重算，只有 23 项标出这四方。其余包括待实测、待确认及代理可自定的 C-37。
- **修复方向**　按责任人和前置条件分组，保留未明确归属的事项，不能从未入选负责人队列推导专业确认需求。

<a id="f58"></a>

### F58 · 验收记录缺少必要证据仍被报为通过

[Issue #90](https://github.com/haoyu8962-netizen/couli/issues/90) · [修复 7d6b8cb5](https://github.com/haoyu8962-netizen/couli/commit/7d6b8cb5cb1dc4a2ecd29575773ec549f57c48c4) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/90#issuecomment-7654780299)

**隔离样例**　[`规划/10_首个完整流程验收用例.md:735–737`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/10_%E9%A6%96%E4%B8%AA%E5%AE%8C%E6%95%B4%E6%B5%81%E7%A8%8B%E9%AA%8C%E6%94%B6%E7%94%A8%E4%BE%8B.md?plain=1#L735-L737) · [`规划/00_总览与决策.md:649–650`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/00_%E6%80%BB%E8%A7%88%E4%B8%8E%E5%86%B3%E7%AD%96.md?plain=1#L649-L650) · [`scripts/kanban.py:750–758`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L750-L758) · [`scripts/sync-dev-lanes.py:804–806`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L804-L806)

统计只检查结果列的 `pass` 或 `waived`，没有检查验收人、日期、证据和豁免要求。作为验收进度读取时会高估已有证明的记录。

- **验证**　构造两行验收 CSV，把验收人、日期、证据均写成“—”，其中一行通过，另一行豁免但无豁免人和缺陷单。总览仍显示“2 / 2 条通过”。没有证据表明该数字直接控制上线。
- **修复方向**　分别展示原始结果、有效验收和待补证据数量，按记录类型核对必填字段。

<a id="f59"></a>

### F59 · 各线的台账覆盖数与实际拆分数双向不符

[Issue #122](https://github.com/haoyu8962-netizen/couli/issues/122) · [修复 fa395462](https://github.com/haoyu8962-netizen/couli/commit/fa395462f15bd09caf9bb999d7b33aec49af8a35) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/122#issuecomment-7656053050)

**隔离样例**　[`scripts/kanban.py:1448–1456`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1448-L1456) · [`scripts/kanban/kanban.js:345–362`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L345-L362)

页面将 `started` 解释为已有台账拆分的父项数，计算却只取进行中和已合并。已入账待开工被漏计，没有拆分的常设做法又被计入。

- **验证**　只给 B1-01a 一条 `todo` 台账，B1 显示已入账待开工 1，右端却是 0/37。CT 仅有一项实际拆分时，常设 CT-12 可使右端变为 2/28。
- **修复方向**　分别定义有效拆分覆盖数和实际动工数，统计与说明使用同一个指标。

<a id="f60"></a>

### F60 · 按编号升序导出时实际使用文档录入顺序

[Issue #124](https://github.com/haoyu8962-netizen/couli/issues/124) · [修复 fb034162](https://github.com/haoyu8962-netizen/couli/commit/fb03416210190a409e9ff07d83b9307569e8f83f) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/124#issuecomment-7656126813)

**交互复现**　[`scripts/kanban.py:520–522`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L520-L522) · [`scripts/kanban/kanban.js:601–603`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L601-L603)、[`630–647`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L630-L647)

编号列取任务的录入下标。切换排序只会反转原表，清单与 CSV 都无法按编号查阅。

- **验证**　在清单将编号列切回升序，查看 DSX 同前缀条目，开头依次为 118、119、117、01。`aria-sort` 为 `ascending`。
- **修复方向**　编号列以任务 ID 做自然数排序，下标仅用于相等项或单独的原表顺序。

<a id="f61"></a>

### F61 · 复制页面可见标题搜索，原任务反而消失

[Issue #125](https://github.com/haoyu8962-netizen/couli/issues/125) · [修复 fb034162](https://github.com/haoyu8962-netizen/couli/commit/fb03416210190a409e9ff07d83b9307569e8f83f) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/125#issuecomment-7656128360)

**交互复现**　[`scripts/kanban.py:180–184`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L180-L184)、[`520–523`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L520-L523) · [`scripts/kanban/kanban.js:409–417`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L409-L417)、[`485–492`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L485-L492)、[`630–651`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L630-L651) · [`规划/05_里程碑与任务拆分.md:159`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/05_%E9%87%8C%E7%A8%8B%E7%A2%91%E4%B8%8E%E4%BB%BB%E5%8A%A1%E6%8B%86%E5%88%86.md?plain=1#L159)

展示时去掉 Markdown 标记，检索仍按源串，任务搜索还没包含纯文字标题。跨过行内代码边界的连续可见文字无法命中，导出也跟着漏项。

- **验证**　复制 CT-01 的 `enums/*.yaml、error-codes.yaml` 搜索，结果 0 条。缩短为 `error-codes.yaml` 可查到 5 条。待办 Q-C9 的可见短语也能复现。
- **修复方向**　把实际渲染的纯文本和标题纳入索引，保留原文及编号匹配。

<a id="f62"></a>

### F62 · 键盘用户无法打开验证计划的完成条件

[Issue #126](https://github.com/haoyu8962-netizen/couli/issues/126) · [修复 fb034162](https://github.com/haoyu8962-netizen/couli/commit/fb03416210190a409e9ff07d83b9307569e8f83f) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/126#issuecomment-7656129924)

**交互复现**　[`scripts/kanban/kanban.js:587–595`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L587-L595)、[`660–665`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L660-L665)、[`738–752`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L738-L752) · [`规划/09_平台能力验证/README.md:359`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/09_%E5%B9%B3%E5%8F%B0%E8%83%BD%E5%8A%9B%E9%AA%8C%E8%AF%81/README.md?plain=1#L359)

验证计划用普通表格行接收鼠标点击，行内没有可聚焦的详情入口，依赖和完成标志仅在抽屉中提供。

- **验证**　50 条记录没有一条含可聚焦控件。在 Chrome 连续按 Tab 110 次未进入验证行，点击 V-01 却能打开并读取完成标志。
- **修复方向**　将行内编号实现为原生按钮，复用打开逻辑，关闭时把焦点还给触发按钮。

<a id="f63"></a>

### F63 · 深色看板更新提示接近不可读

[Issue #63](https://github.com/haoyu8962-netizen/couli/issues/63) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/63#issuecomment-7654435592)

**交互复现**　[`scripts/kanban/kanban.js:177–202`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.js#L177-L202) · [`scripts/kanban/kanban.css:811–820`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.css#L811-L820) · [`design/tokens/variables.css:153–155`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/tokens/variables.css#L153-L155)、[`209–211`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/tokens/variables.css#L209-L211) · [`design/colors/colors.md:54`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/colors/colors.md?plain=1#L54)、[`130`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/colors/colors.md?plain=1#L130)

更新提示以随主题变浅的主文字色作背景，前景固定白色。深色模式下用户难以辨认只出现约 2.6 秒的更新信息。

- **验证**　在系统深色下触发新版本。Chrome 计算出的 12px 字体前景是 `#FFFFFF`、背景是 `#F2EEE6`，对比度约 1.16∶1，低于项目规定的 4.5∶1。浅色对照为 15.28∶1。
- **修复方向**　将提示的前景和背景都绑定到随主题变化、对比度达标的一对语义令牌。

<a id="f64"></a>

### F64 · 同一输入输出路径会让 Jev 试排覆盖看板快照

[Issue #76](https://github.com/haoyu8962-netizen/couli/issues/76) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/76#issuecomment-7654666163)

**隔离样例**　[`scripts/jev-triage.py:347–354`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L347-L354)、[`368–374`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L368-L374)、[`396–402`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L396-L402)、[`415`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L415)

输入先被读入内存，输出随后替换同一路径。即使加 `--dry-run`，也会丢掉原来的任务、待决项与来源，无法拿这份快照重跑。

- **验证**　复制一份有效看板为 `copy.json`，在临时目录对同一文件传两次路径并试排。退出 0，文件变成包含 `requests` 的预览，`open_items` 消失。
- **修复方向**　解析参数时比较规范化路径和已存在文件的身份。同一输入输出在请求或写入前按参数错误退出。

<a id="f65"></a>

### F65 · 未识别状态的提醒没有传到分拣器

[Issue #77](https://github.com/haoyu8962-netizen/couli/issues/77) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/77#issuecomment-7654667617)

**隔离样例**　[`README.md:57`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/README.md?plain=1#L57) · [`scripts/kanban.py:768–803`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L768-L803)、[`860–864`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L860-L864)、[`1346`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1346)、[`1466`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L1466) · [`scripts/jev-triage.py:169–171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L169-L171)、[`374–380`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L374-L380)、[`389`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L389)、[`395–399`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L395-L399)

看板按说明把未归类状态回退为 `open`，解析提醒只写在看板备注中。分拣读取告警而未检查这条备注，可能重提已结案的题目。

- **验证**　在规划 06 的 A 节加一条负责人事项，状态填“已决定”。看板记录未归类，试排仍含该项且 `run.board.warnings` 为空。
- **修复方向**　补上明确终态。对未识别状态传递独立标记，先让人核实，避免默认作为待决项。

<a id="f66"></a>

### F66 · 重复列名让同一请求出现两种默认做法

[Issue #78](https://github.com/haoyu8962-netizen/couli/issues/78) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/78#issuecomment-7654669718)

**隔离样例**　[`scripts/kanban.py:937–938`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L937-L938)、[`978–980`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L978-L980) · [`scripts/jev-triage.py:162–190`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L162-L190)

看板保留同名字段，默认值选择器取第一列，构造字段字典却只保留最后一列。矛盾输入仍能送入分流。

- **验证**　给规划 06 同一张表增加两列“默认 / 建议”，分别填“沿用 A”和“改用 B”。试排中 `state.default` 为 A，`state.fields` 中同名字段为 B。
- **修复方向**　识别同名不同值并报原表行号，将歧义项留给人工复核。

<a id="f67"></a>

### F67 · 看板元数据类型错误导致错误退出码失真

[Issue #79](https://github.com/haoyu8962-netizen/couli/issues/79) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/79#issuecomment-7654672067)

**隔离样例**　[`scripts/jev-triage.py:24–25`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L24-L25)、[`155–171`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L155-L171)、[`376`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L376)、[`386–390`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L386-L390)、[`416–418`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L416-L418)

`open_items` 通过校验后，来源字段仍可能不是对象。脚本会以未捕获异常退出 1，调用方却按约定把 1 理解成部分请求失败且已有结果。

- **验证**　把有效看板的 `sources.planning` 改成非空字符串后试排。`source.get` 抛出 `AttributeError`，无请求、无结果。
- **修复方向**　校验来源对象和告警列表的类型，格式错误统一走 `Problem` 并返回 2。

<a id="f68"></a>

### F68 · HTTP 204 空响应被记成 HTTP 200

[Issue #80](https://github.com/haoyu8962-netizen/couli/issues/80) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/80#issuecomment-7654674012)

**故障注入**　[`scripts/jev-triage.py:252–253`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L252-L253)、[`269–272`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L269-L272)、[`309–312`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L309-L312)、[`428–430`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L428-L430)

响应解析失败时状态码固定写成 200。条目虽判失败，后续诊断无法区分无内容与内容损坏。

- **验证**　离线替身返回 204 和空正文。失败记录的 `kind` 为 `response`，`status` 为 200。
- **修复方向**　随响应保存实际状态码，解析错误和终端摘要均引用同一个值。

<a id="f69"></a>

### F69 · 分拣部分失败时，终端和 JSON 的默认方案缺失数不一致

[Issue #81](https://github.com/haoyu8962-netizen/couli/issues/81) · [修复 c52ef391](https://github.com/haoyu8962-netizen/couli/commit/c52ef391144cb41d36e706e6af667310a01492bb) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/81#issuecomment-7654677113)

**故障注入**　[`scripts/jev-triage.py:306–334`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L306-L334)、[`395`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L395)、[`411–415`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L411-L415)、[`423–424`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/jev-triage.py#L423-L424)

终端按全部入选项计数，`stats.default_empty` 只看成功项。失败记录又没有保留默认字段，使用结果文件无法还原遗漏数。

- **验证**　在 4 条输入中只让第 2 条没有默认做法，并令它的应答缺一个必答项。退出 1，终端报 1 条缺失，JSON 报 0。
- **修复方向**　从派发前的任务统计缺失数，或给两种计算范围分别命名，失败项保留相应字段。

<a id="f70"></a>

### F70 · 独立总览检查在拉取失败后无条件宣称与远端一致

[Issue #106](https://github.com/haoyu8962-netizen/couli/issues/106) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/106#issuecomment-7655574899)

**故障注入**　[`scripts/sync-dev-lanes.py:1101–1116`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1101-L1116)

`--check` 忽略拉取的返回结果，继续使用缓存引用。缓存恰好等于 HEAD 时，输出没有说明这次未核对实际远端。

- **验证**　在临时库保留与 HEAD 相等的旧引用，将 origin 指向不存在的本地目录。运行总览 `--check`，拉取失败却只报 OK 并退出 0。
- **修复方向**　输出拉取失败及实际比较的缓存提交。允许离线比较，但要标明这次未核实远端。

<a id="f71"></a>

### F71 · 总览中主干待决事项的出处可能指向不含该行的本地镜像

[Issue #107](https://github.com/haoyu8962-netizen/couli/issues/107) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/107#issuecomment-7655576148)

**隔离样例**　[`规划/06_待补信息清单.md:113`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/%E8%A7%84%E5%88%92/06_%E5%BE%85%E8%A1%A5%E4%BF%A1%E6%81%AF%E6%B8%85%E5%8D%95.md?plain=1#L113) · [`scripts/sync-dev-lanes.py:621–643`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L621-L643)、[`691–695`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L691-L695)、[`766–772`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L766-L772)

事项来自主干，出处按路径优先使用本地镜像。两者同名却内容不同时，读者顺着链接可能找不到默认方案。目标页另有版本提示。

- **验证**　仅在本地删去 Q-A13，保持主干不变并同步。总览仍列它并指向 `/plan/06-open-questions/`，目标页已无这条记录。
- **修复方向**　复用最新决定一节的版本核对，内容不一致时给出对应主干提交的原文链接或就地注明差异。

<a id="f72"></a>

### F72 · 独立总览把将要收录的页面说成已同步

[Issue #108](https://github.com/haoyu8962-netizen/couli/issues/108) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/108#issuecomment-7655577192)

**隔离样例**　[`scripts/sync-dev-lanes.py:488–499`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L488-L499)、[`624–634`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L624-L634)、[`998–1002`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L998-L1002) · [`scripts/sync-oink-docs.py:730–747`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L730-L747)、[`2122–2138`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2122-L2138)

收录清单只表示源文件符合选页规则。独立总览在本地和主干源码一致时直接写“已同步”，站内目标可能尚未生成。

- **验证**　在从未同步的临时检出上单独运行 `sync-dev-lanes.py --no-fetch`。`site/content/decisions` 尚不存在，总览已经给出站内链接与“已同步”。
- **修复方向**　独立入口核对实际镜像或仅说明源文件一致、计划收录。整站入口应在生成成功后发布最终状态。

<a id="f73"></a>

### F73 · 开放 PR 达到查询上限时被当作精确总数

[Issue #109](https://github.com/haoyu8962-netizen/couli/issues/109) · [修复 16d3b666](https://github.com/haoyu8962-netizen/couli/commit/16d3b6667d6b111d0f69123bcdc7b05029c38229) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/109#issuecomment-7655578048)

**隔离样例**　[`scripts/sync-dev-lanes.py:446–457`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L446-L457)、[`892`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L892)、[`901–902`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L901-L902)

查询最多取 60 个，摘要与明细直接把返回列表长度当作总数。超过上限时用户低估待处理量。

- **验证**　让离线 `gh` 替身持有 61 个样例并遵守请求的上限。页面两处都报告 60 个。未查询真实 PR 数量。
- **修复方向**　分页取全或多取一条探测截断，超出时标为至少 60 个。

<a id="f74"></a>

### F74 · 素材的版本差异被算成“旧文字”页数

[Issue #93](https://github.com/haoyu8962-netizen/couli/issues/93) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/93#issuecomment-7655409899)

**隔离样例**　[`scripts/sync-oink-docs.py:1569–1570`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1569-L1570)、[`1589–1590`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1589-L1590)、[`1642`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1642)、[`1654–1655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1654-L1655)、[`2238–2240`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2238-L2240)

分区按目录下全部变动路径计数，图片和不在本次收录范围的文件也会算作页面。读者无法找到声称有提示的旧页。

- **验证**　让独立仓库中 design 分区仅有一张 SVG，远端只改图片。分区称另有 1 页旧文字、页首有提示，实际没有相应文档。
- **修复方向**　将差异路径与本次选页的来源集合求交，素材另报。

<a id="f75"></a>

### F75 · 首页的收录范围在切换构建模式后没有更新

[Issue #94](https://github.com/haoyu8962-netizen/couli/issues/94) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/94#issuecomment-7655411577)

**基线**　[`site/data/home/zh.yaml:17–18`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/data/home/zh.yaml#L17-L18)、[`28`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/data/home/zh.yaml#L28)、[`37–44`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/data/home/zh.yaml#L37-L44)、[`88–92`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/data/home/zh.yaml#L88-L92) · [`scripts/sync-oink-docs.py:467–502`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L467-L502)、[`717`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L717)、[`730–748`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L730-L748)、[`808–815`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L808-L815)

分区随选项更新，首页仍固定写现行模式、14 天和已排除历史评审稿。读者会误以为归档中的旧材料属于现行范围。

- **验证**　基线默认、`--changes-days 1`、`--include-archive` 各收录 13、6、152 份变更。归档包含历史评审稿，首页仍显示默认说明。
- **修复方向**　让首页和分区读取同一份构建范围，或明确区分默认设置和本次实际范围。

<a id="f76"></a>

### F76 · 文件名中的井号截断编辑和历史链接

[Issue #95](https://github.com/haoyu8962-netizen/couli/issues/95) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/95#issuecomment-7655412898)

**隔离样例**　[`scripts/sync-oink-docs.py:730–747`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L730-L747)、[`1727`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1727) · [`site/layouts/_partials/actions/page-urls.html:38–40`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L38-L40)、[`51–53`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/layouts/_partials/actions/page-urls.html#L51-L53)

模板把原始文件名直接拼进 URL。`#` 及其后的内容成为片段，两个菜单都指向被截断的源路径。

- **验证**　给可收录的临时变更文件取名 `20261201-PR#123.md`，模拟主干已有该文件，用原模板渲染并解析 URL，路径只到 `20261201-PR`。基线没有此文件名。
- **修复方向**　对来源路径逐段做 URL 编码，保留目录分隔符，井号应为 `%23`。

<a id="f77"></a>

### F77 · 现行文档引用的归档目录图片无法随编辑刷新

[Issue #96](https://github.com/haoyu8962-netizen/couli/issues/96) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/96#issuecomment-7655414196)

**隔离样例**　[`scripts/sync-oink-docs.py:1046–1053`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1046-L1053)、[`1789–1806`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1789-L1806)、[`1920–1924`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1920-L1924)

资源复制接受位于 `_archive` 的被引用图片，监听却跳过目录内全部文件。只改图片时预览一直使用旧字节。

- **验证**　让指南引用 `_archive/icon.svg`，同步后仅替换该图片。轮询后静态副本仍旧，只读重算发现 1 项应更新。基线未见这一写法。
- **修复方向**　监听实际使用的资源路径。若该目录不允许作为来源，应在首次引用时明确报告。

<a id="f78"></a>

### F78 · 普通图片链接仍跳到外站，离线镜像缺少对应资源

[Issue #97](https://github.com/haoyu8962-netizen/couli/issues/97) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/97#issuecomment-7655415778)

**基线**　[`scripts/sync-oink-docs.py:1020`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1020)、[`1048–1056`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1048-L1056)、[`1783–1794`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1783-L1794) · [`design/README.md:5`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/README.md?plain=1#L5) · [`design/logo/README.md:5`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/logo/README.md?plain=1#L5)、[`15–19`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/logo/README.md?plain=1#L15-L19)、[`41`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/logo/README.md?plain=1#L41)

同步器的注释约定覆盖普通图片链接和嵌入图，实际复制条件却要求前导感叹号。离线读者打开普通图片链接时仍需外网。

- **验证**　默认构建后对照两份 README 中的品牌概览。普通链接跳到 GitHub，嵌入图从本地加载。同页另有 12 个 SVG 或 PNG 链接去往外站。未对外部地址可用性作推断。
- **修复方向**　按受支持图片类型收集普通链接及嵌入资源，保留原始展示形式。若只承诺嵌入图可离线使用，应明确缩小保证范围。

<a id="f79"></a>

### F79 · 带标题或查询串的链接和图片会保留错误路径

[Issue #98](https://github.com/haoyu8962-netizen/couli/issues/98) · [修复 475a7e13](https://github.com/haoyu8962-netizen/couli/commit/475a7e130982a3cdc9ea4132454f60f3a24ae8a2) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/98#issuecomment-7655417203)

**隔离样例**　[`scripts/sync-oink-docs.py:901`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L901)、[`968`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L968)、[`991`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L991)、[`1016–1058`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1016-L1058)、[`1789–1796`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1789-L1796)

链接改写要求路径后立即闭括号，查询串又被当成文件名。可选标题或查询参数使页面映射和图片收集失效。

- **验证**　在 `docs/sample.md` 用 `![品牌](../design/brand/brand-overview.png "正确示例")` 引用已有图片。构建和检查通过，HTML 指向不存在的 `/design/brand/brand-overview.png`。去掉标题后生成同步资源。给跨目录指向规划 11 的链接加 `?view=1`，也会留下不存在的源文件路径。
- **修复方向**　将路径、查询串、片段和标题分开，仅用路径做映射并保留其他部分。对发布目录执行资源存在性检查。

<a id="f80"></a>

### F80 · 另一种模式的构建会持续改变当前预览的输入

[Issue #133](https://github.com/haoyu8962-netizen/couli/issues/133) · [修复 7b93dcb0](https://github.com/haoyu8962-netizen/couli/commit/7b93dcb020d92ae0dc74d10861fdbb6edfc5a91d) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/133#issuecomment-7656542473)

**隔离样例**　[`scripts/sync-oink-docs.py:68–70`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L68-L70)、[`1831–1867`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1831-L1867)、[`1970–1985`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1970-L1985)

所有模式共享生成目录，监听只看源文件和 Git 引用。其他命令改变了生成物而原文未动时，原来的预览不再恢复自己的选页范围。

- **验证**　在默认监听两轮之间执行归档构建，再轮询两次，归档提案仍留在预览输入中。以默认选项只读重算应删除 7 项。此处核对了 Hugo 输入目录，未测常驻服务响应。
- **修复方向**　为预览和构建使用独立生成目录，或记录当前生成模式并检测冲突，明确提示并阻止静默切换。

<a id="f81"></a>

### F81 · 开发线总览在正式站仍链接到未发布草稿

[Issue #134](https://github.com/haoyu8962-netizen/couli/issues/134) · [修复 d9ea3ece](https://github.com/haoyu8962-netizen/couli/commit/d9ea3ece3edb154169e337dff110ea9074a66413) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/134#issuecomment-7656134849)

**基线**　[`scripts/sync-dev-lanes.py:511–519`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L511-L519)、[`1021–1032`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-dev-lanes.py#L1021-L1032) · [`scripts/sync-oink-docs.py:1894–1907`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L1894-L1907)、[`2114–2136`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-oink-docs.py#L2114-L2136)

总览知道记录的草稿状态，却在体检表和日期表一律输出可点击的站内地址。正式构建排除草稿，生成的总览又不属于手写页检查对象。

- **验证**　默认构建后提取 `/devlog/lanes/` 的站内链接并查实际 HTML。13 个链接指向 7 个不同的缺失目标，包括 `/devlog/architecture/20261212-app-me-review/`。带草稿的预览不能代替这个检查。
- **修复方向**　按发布模式决定可链接页集合，未发布页保留状态和纯文本，正式构建后再核验总览链接。

<a id="f82"></a>

### F82 · 自定义 HTML 地址下的有效相对链接被判为错误

[Issue #144](https://github.com/haoyu8962-netizen/couli/issues/144) · [修复 2eb8379d](https://github.com/haoyu8962-netizen/couli/commit/2eb8379dc20f298779621bc194c23222d05e67a0) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/144#issuecomment-7656551157)

**隔离样例**　[`scripts/check-devlog.py:841–842`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L841-L842)、[`1633–1655`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1633-L1655)

体检把显式 HTML 文件地址当成目录。实际可访问的链接会阻断检查。

- **验证**　页面设 `url: /context/note.html` 和 `outputs: [HTML]`，正文引用 `outputs/`。Hugo 输出 `/context/outputs/` 且目标存在，体检却查 `/context/note.html/outputs/` 并报错。
- **修复方向**　按 URL 解析规则先确定基址，再合并相对路径。用文件形式和目录形式的页面地址分别做相对跳转测试。

<a id="f83"></a>

### F83 · 前版补丁已合并会掩盖当前 PR 仍待合并的声明

[Issue #145](https://github.com/haoyu8962-netizen/couli/issues/145) · [修复 a8cde884](https://github.com/haoyu8962-netizen/couli/commit/a8cde884ad8d4b0a01f58fdde95a3f5735813c4f) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/145#issuecomment-7657181681)

**隔离样例**　[`scripts/check-devlog.py:1407–1413`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1407-L1413)、[`1465–1479`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1465-L1479)、[`1522–1529`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1522-L1529) · [`scripts/test-check-devlog.py:420`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L420)、[`430–431`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L430-L431) · [`site/content/devlog/workflow.md:134`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L134)、[`186–197`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L186-L197)

状态提取在第一个已合并分句后截断。现行页即使随后明确说本张未合并，也不会与实际的合并集合核对。

- **验证**　用 `merged_code={1148}`，给合格报告加“#1148 前版已合并，这张未合并”。没有诊断，删去“前版已合并，”则触发预期错误。现有断言把前一种句型视为已合并。
- **修复方向**　保留明确指回当前编号的后续分句，区分早期版本与本次状态，并用最终检查结果作断言。

<a id="f84"></a>

### F84 · 行内示例里的 PR 状态可能误阻断体检

[Issue #146](https://github.com/haoyu8962-netizen/couli/issues/146) · [修复 a8cde884](https://github.com/haoyu8962-netizen/couli/commit/a8cde884ad8d4b0a01f58fdde95a3f5735813c4f) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/146#issuecomment-7657182659)

**隔离样例**　[`scripts/check-devlog.py:206`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L206)、[`221–226`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L221-L226)、[`1416–1439`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1416-L1439)、[`1450–1468`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1450-L1468)、[`1522–1529`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1522-L1529) · [`scripts/test-check-devlog.py:1395–1398`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L1395-L1398)

检查恢复整段行内代码后匹配状态。示例中的编号与状态都在反引号内，仅改一个状态词就会把示例当成真实声明。

- **验证**　对同一份合格报告、同一已合并编号，在行内代码写 `#48 在途` 无诊断，换为 `#48 待合并` 或 `#48 在途，等评审` 就报错。
- **修复方向**　排除编号和状态都在同一行内代码里的纯示例，保留只用反引号包住编号、真实状态写在外面的场景。

<a id="f85"></a>

### F85 · 指向镜像页或总览的错误锚点不会提示

[Issue #147](https://github.com/haoyu8962-netizen/couli/issues/147) · [修复 2eb8379d](https://github.com/haoyu8962-netizen/couli/commit/2eb8379dc20f298779621bc194c23222d05e67a0) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/147#issuecomment-7656552829)

**隔离样例**　[`scripts/check-devlog.py:61–63`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L61-L63)、[`948–949`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L948-L949)、[`1657–1658`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1657-L1658)、[`2102–2110`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L2102-L2110)

体检登记了镜像和总览的页面地址，但只为手写页登记标题锚点。页面存在而章节不存在时，链接可能把读者留在页首。

- **验证**　从手写页分别链接到 `/plan/11-collaboration/#no-such-anchor` 和 `/devlog/lanes/#no-such-anchor`。检查无提示，两个实际 HTML 均无该 ID。对同类手写目标则有提醒。
- **修复方向**　使用本轮镜像和总览正文或正式 HTML 建立锚点清单，无法核实的目标注明范围。

<a id="f86"></a>

### F86 · 语言名以 Mermaid 起头的普通代码块也计作图

[Issue #148](https://github.com/haoyu8962-netizen/couli/issues/148) · [修复 70f9ac34](https://github.com/haoyu8962-netizen/couli/commit/70f9ac34b47089b1edcf2b7801efa2f7a007c3d7) · [第二轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/148#issuecomment-7657178902)

**隔离样例**　[`scripts/check-devlog.py:1351–1353`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1351-L1353) · [`site/content/devlog/workflow.md:109`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/site/content/devlog/workflow.md?plain=1#L109)

必备图检查只要求 `mermaid` 后出现单词边界，连字符也符合。示例代码就能让一篇没有实际图表的报告通过。

- **验证**　把报告中唯一图的语言名改为 `mermaid-example`。体检没有缺图诊断，正式主题输出的是普通 `language-mermaid-example` 代码块。
- **修复方向**　按完整的首个语言标识判断，只接受主题确实支持的图语言名，保留合法附加属性。

<a id="f87"></a>

### F87 · 配置可选择标准 HTTP 预览目录以外的素材

[Issue #64](https://github.com/haoyu8962-netizen/couli/issues/64) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/64#issuecomment-7654439567)

**隔离样例**　[`README.md:29–32`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/README.md?plain=1#L29-L32) · [`scripts/sync-brand.py:84–96`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L84-L96)、[`273–274`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L273-L274)、[`345`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L345)、[`407`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L407) · [`design/brand/apply-brand.js:28–37`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L28-L37)

配置只确认仓库里存在图片。以文档规定的 `design` 为静态根目录时，引用仓库其他子树的图片无法加载。

- **验证**　把 `assets.logoMark` 指向现有的 `site/assets/images/logo-mark.svg`。生成校验通过，相对文件路径可读。按静态根解析后指向不存在的 `design/site/assets/images/logo-mark.svg`。使用路径解析验证。
- **修复方向**　校验所有浏览器资源均在声明的预览根下可达，或把需要的素材复制到预览树中。

<a id="f88"></a>

### F88 · 深色演示把浅色值标为当前品牌强调文字色

[Issue #65](https://github.com/haoyu8962-netizen/couli/issues/65) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/65#issuecomment-7654452456)

**交互复现**　[`design/brand/index.html:21`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/index.html#L21) · [`design/brand/brand-config.js:59–64`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/brand-config.js#L59-L64) · [`design/brand/apply-brand.js:23–26`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L23-L26)、[`38–40`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L38-L40)、[`76–78`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L76-L78)

说明文字始终读取浅色 `value`，主题变更只更新素材。按页面说明取色会得到与实际 CSS 不同的数值。

- **验证**　切换到深色，Chrome 计算出的令牌及别名均为 `#F0956B`，说明仍为 `#A83B1F`。标志正常切换，问题限于该行说明。
- **修复方向**　同时列出浅深取值，或初始化和主题切换时按当前主题重新写入说明。

<a id="f89"></a>

### F89 · 商品来源文字和看板背景没有跟随品牌角色配置

[Issue #66](https://github.com/haoyu8962-netizen/couli/issues/66) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/66#issuecomment-7654458124)

**隔离样例**　[`README.md:34`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/README.md?plain=1#L34) · [`docs/brand-integration.md:11`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/docs/brand-integration.md?plain=1#L11)、[`35`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/docs/brand-integration.md?plain=1#L35) · [`brand.config.json:51`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L51)、[`62`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/brand.config.json#L62) · [`scripts/sync-brand.py:219–221`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L219-L221)、[`377–392`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/sync-brand.py#L377-L392) · [`design/brand/apply-brand.js:9–21`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/apply-brand.js#L9-L21) · [`design/brand/preview.css:5`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.css#L5) · [`scripts/kanban/kanban.css:14`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban/kanban.css#L14)

两处样式直接读取底层变量，绕过了语义角色的映射。修改根配置后，生成物已更新，实际消费者仍取旧值。

- **验证**　不改令牌名，只把 `sourceText` 改指 `color.text.primary`、`adminCanvas` 改指 `color.background.canvas`。生成检查通过，配置期望值分别为 `#28251F`、`#F6F5F3`，两处 CSS 仍引用 `#655E57`、`#F6F3ED` 对应的旧变量。若再改名，旧变量甚至无定义。
- **修复方向**　为这些角色提供稳定的 CSS 别名供两处消费，或明确把不可改名的公共 CSS 变量加入生成检查。

<a id="f90"></a>

### F90 · 找回订单会沿用上一个号码的校验结果

[Issue #67](https://github.com/haoyu8962-netizen/couli/issues/67) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/67#issuecomment-7654460057)

**交互复现**　[`design/brand/preview.js:40`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L40)、[`89`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L89)、[`91–95`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L91-L95)

只在提交时更新反馈和 `aria-invalid`，程序填入或手动编辑后继续展示上一个值的结论，影响可见提示和辅助技术。

- **验证**　在订单找回页空提交后点填入示例。已有 `DEMO-1001` 却仍提示格式错误。重新预览成功后改成 `123`，仍显示通过且 `aria-invalid=false`。
- **修复方向**　值变化后重置或重新计算校验反馈，程序填入和手动输入走同一逻辑。

<a id="f91"></a>

### F91 · 同页切换设置或筛选会丢失未提交的表单

[Issue #68](https://github.com/haoyu8962-netizen/couli/issues/68) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/68#issuecomment-7654461909)

**交互复现**　[`design/brand/preview.js:5`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L5)、[`23–25`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L23-L25)、[`40`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L40)、[`51–58`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L51-L58)、[`81`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L81)、[`92`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L92)、[`96`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L96)

同页交互重新创建整个页面，找回表单没有保存草稿，搜索框也只读上次提交的关键词。切换与当前表单无关的设置后需要重新输入。

- **验证**　在 DOM 测试中进入找回订单，选京东并填写 `DEMO-0812`，关闭 AI 可用。导航栈未变，平台却重置为淘宝，号码变空。搜索中先输入“保温杯”再点平台也会清空草稿。
- **修复方向**　局部更新结果区或保留同页编辑值，仅在显式重置或离开页面时清理。

<a id="f92"></a>

### F92 · 平台筛选已生效，搜索摘要仍称全部商品

[Issue #69](https://github.com/haoyu8962-netizen/couli/issues/69) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/69#issuecomment-7654464423)

**交互复现**　[`design/brand/preview.js:25`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L25)、[`58`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L58)、[`81`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L81)、[`92`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/design/brand/preview.js#L92)

卡片按平台与关键词筛选，状态区只判断关键词。视觉摘要和读屏状态不能反映实际结果范围。

- **验证**　空词搜索进入全部平台后选择京东，商品从 3 张卡片减至 1 张，`#search-summary` 仍为“全部示例商品”。
- **修复方向**　用生成卡片的同一份过滤结果更新平台、关键词和数量，同时更新状态区。

<a id="f93"></a>

### F93 · Git 默认远端名称会改变体检测试的结果

[Issue #59](https://github.com/haoyu8962-netizen/couli/issues/59) · [修复 2bb27cbf](https://github.com/haoyu8962-netizen/couli/commit/2bb27cbfb714650bf29472ad01933ed43ef5515e) · [第一轮验收通过](https://github.com/haoyu8962-netizen/couli/issues/59#issuecomment-7654421192)

**隔离样例**　[`scripts/test-check-devlog.py:470–475`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/test-check-devlog.py#L470-L475) · [`scripts/check-devlog.py:1003–1005`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/check-devlog.py#L1003-L1005) · [`scripts/kanban.py:321–331`](https://github.com/haoyu8962-netizen/couli/blob/0e13ef07535ec7f329d82fd1f78c83847cfe9178/scripts/kanban.py#L321-L331)

克隆用用户配置的远端名，断言却依赖 `origin/main`。环境配置不同就会把同一份正常代码判成测试失败。

- **验证**　仅对该用例把 Git 配置 `clone.defaultRemoteName` 设为 `upstream`。临时克隆只有 `upstream/main`，合并集合为 `None`，预期为 `{1, 2}`。清除配置后通过。
- **修复方向**　为测试克隆显式指定 `--origin origin`，并隔离全局及系统 Git 配置。

<a id="repair-checks"></a>

## 修复后的验收结果

以 [PR #55](https://github.com/haoyu8962-netizen/couli/pull/55) 分支提交 [a8cde884](https://github.com/haoyu8962-netizen/couli/tree/a8cde884ad8d4b0a01f58fdde95a3f5735813c4f) 为准。2026-12-13 回查时，15 个修复提交和 18 个授权文档提交均可从该分支追溯。当时 PR 仍开放、GitHub 未列出 CI 检查（已于 2026-12-14 合并进主干）。以下为本地复测结果，原始复现步骤保留在下一节。主审复测了采纳的非阻断建议，未另开评审轮次。

**两轮评审后由负责人裁定的三项**

- [F03](#f03) 只拆出明确的范围和来源说明，其他历史决定保留日期和上下文。插入次日推翻的安排后，四种构建均未把旧安排单独提为正文。
- [F28](#f28) 扩充专业确认的常用表达。截止列含“需财务拍板”“待法务核实”时，即使模型替身给出低风险判断，仍需人工处理。复杂否定或词表外表达仍需人工核对。
- [F51](#f51) 以列表内容列判断独立引用或嵌套引用。四格缩进的字面示例不能充当图表、链接、锚点或证据表，仍在列表里的有效内容继续接受检查。

**合并各批修复后的回归结果**

| 范围 | 验收结果 | 验证条件 |
| --- | --- | --- |
| 回归测试 | 10 套共 288 项，每个版本全部通过。逐项撤掉最后两批涉及的 17 处关键判断，对应断言均能检出变化 | Python 3.9.6、3.11.14、3.12.7、3.14.7。变体只在一次性副本运行 |
| Git 隔离 | 另跑 10 套测试，各自独立的调用仓库均保持原状。比较了提交、引用、暂存区、未提交文件与对象内容 | 使用含已暂存、未暂存、未跟踪文件的临时库，给子进程传入该库的位置、索引、对象目录和自定义克隆配置 |
| 看板与分拣 | 346 个任务、370 张事项卡、69 项平台能力、50 个验证任务，解析告警为 0。17 条试排都有默认方案。F28 覆盖 34 条专业前置条件和否定表达 | 规划来自本地文档。工程台账和运行目录使用隔离样例。Jev 只做试排和离线应答测试 |
| 页面交互 | 看板检索、导出、刷新与 50 处验证计划键盘入口通过。品牌主题、找回订单反馈、草稿和筛选测试通过。控制台无报错 | Chrome 本地加载。品牌检查对上 131 个令牌、40 个别名和 14 份素材 |
| 文档构建 | 默认模式遍历 210 份 HTML，归档模式遍历 382 份。导航、站内全文索引链接均能找到目标。已生成页面的引用锚点无缺失。开发线总览未发现断链 | Hugo 0.171.0 和缓存的 OINK 1.8.0。F03 在 0、1、3 条和归档四种模式下都检查了 HTML 与 Markdown。另以本地缓存的主干提交和分支做过对照 |
| F51 的列表与引用 | 197 个图例中实际生成 127 个图，逐条与检查结论相符。另有 16 组对比表、27 组段落锚点、75 份边界页面和 267 份扩展页面，均与 Hugo 一致。独立引用结束列表，嵌套引用保留外层列表 | 通过 `COULI_TEST_HUGO=1 python3 -B scripts/test-check-devlog.py` 可离线重跑 54 份固定对照。需要已安装 Hugo 并缓存站点主题 |
| GitHub 回查 | 每项都核对了 Issue 编号、标题、关闭状态、评论、验收轮次及修复提交。提交均可从 PR 分支追溯 | 按分支修复完成关闭，合入主干和上线状态另计 |

**单独抽查的其他语法**　对照主题渲染结果，48 份链接样例中有 1 份地址含成对括号，体检截短了目标。23 份锚点样例中，5 份自动生成的标题锚点与实际 HTML 不一致，涉及列表、引用、下划线强调及行内代码。这些是原版本已存在的解析限制，和本次按列表边界识别缩进示例的测试分开记录。

**仍需注意**　默认与归档检查均为 0 个错误、17 个提醒。11 处引用的外仓提交在隔离环境中无法核实，5 处手写链接指向 3 篇未发布草稿，另有 1 篇草稿超过 7 天。构建窗口缩至 1 天时，12 处手写引用指向窗口外的两份变更记录，检查能报错并以状态码 1 退出。测试没有替作者发布草稿或改变旧文档的引用。

<a id="verification"></a>

## 基线验证记录与可重复步骤

| 检查 | 实际结果 |
| --- | --- |
| 仓库清单 | 按提交树展开 12 个单元，39 份代码、模板、配置和测试共 15,953 行。其余 474 个文件归入输入清单，没有重复或遗漏 |
| Python 回归 | `test-check-devlog.py` 78 个、`test-sync-dev-lanes.py` 53 个、`test-sync-oink-docs.py` 35 个。共 166 个不同测试，在 Python 3.9.6、3.11.14、3.12.7、3.14.7 上分别运行，均通过 |
| 入口与配置 | Node.js 24.15.0 对 8 份 JS 做语法检查。提交钩子做 shell 语法检查和缺依赖、固定退出码替身测试。TOML、JSON 可解析，35 份 SVG 能按 XML 读取，61 张 PNG 通过尺寸和分块 CRC 检查 |
| 看板与 Jev | 基线读取 345 个任务、363 张事项卡、69 项能力、50 项验证任务，解析告警为空。试排 16 条，编号唯一，默认字段均非空。用离线替身让一条响应缺少必填项，成功 15 条、失败 1 条，结果完整保存，退出 1 |
| 文档发布 | Hugo 0.171.0、Go 1.27.4、OINK 1.8.0。本地模拟 `origin/main=HEAD`，分别遍历默认模式的 209 份 HTML 和归档模式的 381 份 HTML。默认导航树的 182 个目标及 `llms.txt` 中的 46 个站内目标均存在。默认检查 0 错误、16 个提醒，其中 11 条提交引用在隔离环境中无法核实、5 处链接指向草稿 |
| 品牌与交互 | `sync-brand.py --check` 通过，131 个令牌、51 个深色值、14 个素材、40 个别名、两份生成物一致。Chrome 通过本地响应重放真实脚本，核对轮询、CSV、键盘、主题、筛选和表单。独立 DOM 测试另跑 117 次导航断言 |
| 交互历史脚本 | 保持断言、只重定向临时截图位置时，v6、v8 通过，v5、v7 各有一处过时断言。仅在临时副本改为后续版本明确的期望后其余步骤通过，仍按原始脚本记录两次失败 |

各条中的“基线”使用该提交原文。“交互复现”使用原脚本配合浏览器或 DOM 测试。“隔离样例”会改动临时输入、模拟时钟或控制调用顺序。“故障注入”只替换指定的读写或外部调用。出现多个标签时，正文区分当前表现与构造条件。样例中的工程台账、会话、提交与 PR 数量均不代表线上事实。

<details>
<summary>在独立的本地检出重跑三套回归、试排和构建</summary>

从仓库根目录启动一个临时 sh 会话，按顺序运行。只克隆本地仓库，临时库的 `origin/main` 指向本次审查提交，其他数据目录故意留空。命令保留临时目录方便检查。依赖可用的 Python 3.9+、Git 和本地提交对象。

```sh
set -eu
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR GIT_OBJECT_DIRECTORY GIT_ALTERNATE_OBJECT_DIRECTORIES
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file
export GOPROXY=off HUGO_MODULE_PROXY=off GOTOOLCHAIN=local GOSUMDB=off
base=0e13ef07535ec7f329d82fd1f78c83847cfe9178
tmp=$(mktemp -d)
git clone --quiet --no-checkout --no-hardlinks . "$tmp/couli"
cd "$tmp/couli"
git checkout --quiet --detach "$base"
git update-ref refs/remotes/origin/main HEAD
export COULI_CODE_REPO="$tmp/no-code" COULI_RUNS_DIR="$tmp/no-runs" COULI_ORCH_DIR="$tmp/no-orch"
python3 -B scripts/kanban.py --local --fetch 0 --check
python3 -B scripts/kanban.py --local --fetch 0 --json > "$tmp/board.json"
python3 -B scripts/jev-triage.py "$tmp/board.json" "$tmp/dry.json" --dry-run
python3 -B scripts/sync-brand.py --check
for suite in scripts/test-*.py
do
    python3 -B "$suite"
done
```

下列命令与上段在同一个临时检出中接续运行。需要已缓存的 Hugo 主题及相应的 Go 工具链。缺少缓存时请跳过构建，以免 Hugo 尝试获取主题。

```sh
python3 -B scripts/sync-oink-docs.py --no-fetch --build
python3 -B scripts/sync-oink-docs.py --no-fetch --check
python3 -B scripts/sync-oink-docs.py --no-fetch --changes-days 1 --build
python3 -B scripts/sync-oink-docs.py --no-fetch --changes-days 1 --check
```

两种构建均会生成规划 05。可在生成的 `site/public/plan/05-milestones-tasks/index.md` 与 HTML 中检索“任何决策被推翻，先改本文再派任务”。这句话存在于原文和归档版，默认和 1 天窗口版均查不到。1 天窗口构建后，在同一检出中执行下段检查，能得到 4 个已发布页、11 处引用和 2 个不存在的变更地址。这里仅统计手写开发记录的普通 HTML，排除了总览和打印页。

```sh
python3 -B - <<'PY'
from pathlib import Path
from html.parser import HTMLParser

class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        if tag == "a":
            url = dict(attrs).get("href", "").split("#")[0]
            if url.startswith("/decisions/changes/") and not (root / url[1:] / "index.html").exists():
                missing.append((str(page.relative_to(root)), url))

root = Path("site/public")
missing = []
for page in (root / "devlog").rglob("index.html"):
    if page.parent.name != "lanes":
        Links().feed(page.read_text(encoding="utf-8"))
print(len(set(p for p, u in missing)), len(missing), sorted(set(u for p, u in missing)))
PY
```

</details>

<details>
<summary>不启动 Hugo，直接核验派工规则有没有进入镜像</summary>

在上述基线检出中执行。复用同步回归测试的模块加载方式，直接检查交给 Hugo 的正文。原文中这句话出现 1 次，保留 0 条修订、默认 3 条修订、归档三种模式依次为 0、0、1。现有正文保护测试 `scripts/test-sync-oink-docs.py:29-60` 没有断言这句话。

```sh
python3 -B - <<'PY'
import runpy
from pathlib import Path

sync = runpy.run_path("scripts/test-sync-oink-docs.py")["mod"]
needle = "任何决策被推翻，先改本文再派任务"
source = Path("规划/05_里程碑与任务拆分.md").read_text(encoding="utf-8")
print("source", source.count(needle))
for archive, limit in [(False, 0), (False, 3), (True, 3)]:
    opts = sync.SyncOptions(include_archive=archive, max_revisions=limit)
    pages = sync.build_target_files(opts)[0]
    print(archive, limit, pages["plan/05-milestones-tasks.md"].count(needle))
PY
```

</details>

<details>
<summary>在临时目录核验 Git 样例提交写入外层库</summary>

从仓库根执行。示例将所有 Git 写入指向新建的一次性库，退出后销毁。正常情况下外层应保持 1 个初始提交。实测输出 `1 6` 和 `old work (#54)`，分别代表用例退出码、外层提交数和带入暂存文件的提交标题。

```sh
python3 -B - <<'PY'
import os, subprocess, sys, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as d:
    p = Path(d).resolve()
    env = dict(PATH=os.environ["PATH"], HOME=d, TMPDIR=d, GIT_ALLOW_PROTOCOL="file",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    def git(*args):
        return subprocess.check_output(["git", "-C", d, "-c", "core.hooksPath=/dev/null",
            "-c", "user.name=fixture", "-c", "user.email=test@example.invalid",
            *args], env=env, text=True).strip()
    git("init", "-q", "-b", "fixture")
    git("commit", "-q", "--allow-empty", "-m", "initial")
    (p / "staged.txt").write_text("sample")
    git("add", "staged.txt")
    result = subprocess.run([sys.executable, "-B", "scripts/test-check-devlog.py",
        "RunTests.test_only_the_new_numbering_counts_as_merged"],
        env=dict(env, GIT_DIR=str(p / ".git"), GIT_WORK_TREE=d), capture_output=True)
    print(result.returncode, git("rev-list", "--count", "HEAD"))
    print(git("log", "--diff-filter=A", "--format=%s", "--", "staged.txt"))
PY
```

</details>

<details>
<summary>在临时副本核验生成器误覆盖手写脚本</summary>

从仓库根执行。样例把指定提交解到一次性目录，生成和检查都只读写副本。实测两步均成功，末行输出 `27144 10631 False`。

```sh
python3 -B - <<'PY'
import json, subprocess, sys, tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    raw = subprocess.check_output(["git", "archive", "0e13ef07535ec7f329d82fd1f78c83847cfe9178"])
    subprocess.run(["tar", "-xf", "-", "-C", d], input=raw, check=True)
    path = p / "brand.config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["preview"]["browserConfig"] = "design/brand/preview.js"
    path.write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    js = p / "design/brand/preview.js"
    before = js.read_bytes()
    for args in ([], ["--check"]):
        subprocess.run([sys.executable, "-B", "scripts/sync-brand.py", *args], cwd=d, check=True)
    print(len(before), js.stat().st_size, before == js.read_bytes())
PY
```

</details>

<a id="trace"></a>

## 候选编号与去重对照

例如 U01 行的 01 表示原编号 `U01-01`。多个编号落在同一条 F 记录时，按同一根因计一次，复现差异保留在该条验证中。不同失败分支需要分别修复时分列，例如缺少数据源和已有数据源读取失败。

| 来源 | 数量 | 原编号尾号 → 结果 |
| --- | ---: | --- |
| U01 | 18 | 01→[F05](#f05)，02→[F09](#f09)，03→[F07](#f07)，04→[F06](#f06)，05→[F10](#f10)，06→[F11](#f11)，07→[F12](#f12)，08→[F20](#f20)，09→[F58](#f58)，10→[F15](#f15)，11→[F16](#f16)，12→[F30](#f30)，13→[F33](#f33)，14→[F21](#f21)，15→[F31](#f31)，16→[F19](#f19)，17→[F17](#f17)，18→[F22](#f22) |
| U02 | 8 | 01→[F17](#f17)，02→[F18](#f18)，03→[F19](#f19)，04→[F23](#f23)，05→[F60](#f60)，06→[F61](#f61)，07→[F62](#f62)，08→[F59](#f59) |
| U03 | 9 | 01→[F27](#f27)，02→[F25](#f25)，03→[F64](#f64)，04→[F26](#f26)，05→[F28](#f28)，06→[F66](#f66)，07→[F67](#f67)，08→[F68](#f68)，09→[F69](#f69) |
| U04 | 10 | 01→[F04](#f04)，02→[F17](#f17)，03→[F14](#f14)，04→[F12](#f12)，05→[F32](#f32)，06→[F36](#f36)，07→[F70](#f70)，08→[F35](#f35)，09→[F72](#f72)，10→[F73](#f73) |
| U05 | 10 | 01→[F03](#f03)，02→[F37](#f37)，03→[F34](#f34)，04→[F30](#f30)，05→[F38](#f38)，06→[F39](#f39)，07→[F79](#f79)，08→[F40](#f40)，09→[F74](#f74)，10→[F41](#f41) |
| U06 | 2 | 01→[F01](#f01)，02→[F40](#f40) |
| U07 | 10 | 01→[F37](#f37)，02→[F46](#f46)，03→[F45](#f45)，04→[F49](#f49)，05→[F48](#f48)，06→[F47](#f47)，07→[F82](#f82)，08→[F50](#f50)，09→[F86](#f86)，10→[剔除](#rejected) |
| U08 | 6 | 01→[F01](#f01)，02→[F93](#f93)，03→[F83](#f83)，04→[F84](#f84)，05→[F51](#f51)，06→[F52](#f52) |
| U09 | 3 | 01→[F38](#f38)，02→[F75](#f75)，03→[F76](#f76) |
| U10 | 8 | 01→[F02](#f02)，02→[F54](#f54)，03→[F55](#f55)，04→[F56](#f56)，05→[F87](#f87)，06→[剔除](#rejected)，07→[F63](#f63)，08→[F88](#f88) |
| U11 | 4 | 01→[F90](#f90)，02→[F91](#f91)，03→[F92](#f92)，04→[F88](#f88) |
| U12 | 0 | 无候选，未发现可复现的功能问题 |
| X01 | 8 | 01→[F30](#f30)，02→[F31](#f31)，03→[F32](#f32)，04→[F17](#f17)，05→[F38](#f38)，06→[F44](#f44)，07→[F71](#f71)，08→[F34](#f34) |
| X02 | 11 | 01→[F12](#f12)，02→[F14](#f14)，03→[F11](#f11)，04→[F19](#f19)，05→[F20](#f20)，06→[F15](#f15)，07→[F17](#f17)，08→[F16](#f16)，09→[F22](#f22)，10→[F13](#f13)，11→[F59](#f59) |
| X03 | 7 | 01→[F05](#f05)，02→[F24](#f24)，03→[F09](#f09)，04→[F07](#f07)，05→[F29](#f29)，06→[F65](#f65)，07→[F57](#f57) |
| X04 | 7 | 01→[F37](#f37)，02→[F39](#f39)，03→[F79](#f79)，04→[F85](#f85)，05→[F53](#f53)，06→[F48](#f48)，07→[F78](#f78) |
| X05 | 6 | 01→[F02](#f02)，02→[F54](#f54)，03→[F56](#f56)，04→[F55](#f55)，05→[F88](#f88)，06→[F89](#f89) |
| X06 | 9 | 01→[F37](#f37)，02→[F38](#f38)，03→[F41](#f41)，04→[F44](#f44)，05→[F42](#f42)，06→[F77](#f77)，07→[F39](#f39)，08→[F43](#f43)，09→[F80](#f80) |
| 主审补充 R | 8 | 01→[F81](#f81)，02→[剔除](#rejected)，03→[F36](#f36)，04→[F17](#f17)，05→[F08](#f08)，06→[F37](#f37)，07→[F38](#f38)，08→[F01](#f01) |

<a id="rejected"></a>

## 剔除项及理由

- **R-02**　五处手写链接在正式站确实没有目标。项目在 `site/content/devlog/notes/oink-local-setup.md:125,137` 明确说明定稿链接到草稿只在预览中可用，体检已对五处逐一发出提醒。按已知且正确报告的限制剔除，自动生成总览的独立问题保留。
- **U07-10**　在临时样例中，取代链接可以指向自身或由两页互相引用。`site/content/devlog/workflow.md:136` 对体检的要求是字段已填写且目标存在，`scripts/check-devlog.py:1139-1150` 已按这一要求检查。未发现基线存在循环。加入取代链检查属于新增能力，未计作当前缺陷。
- **U10-06**　人为把配置脚本改成延后执行，确实会让绑定从 20 项变成 0 项。原入口 `design/brand/index.html:39-41` 的顺序正确，`docs/brand-integration.md:45` 只承诺检查源与生成物的一致性。未在遵守入口约定的条件下复现，列为回归样例。

初审时还有一些判断在提出正式编号前已经排除。它们不增加候选总数。

| 曾怀疑的问题 | 复核后的取舍 |
| --- | --- |
| 05 中其余 23 条带后缀的 F1 行都应是独立父任务 | `规划/05_里程碑与任务拆分.md:149`、`docs/changes/20261018-后台缺口审计回写.md:26` 有子编号和归并约定。保留存在独立派工、依赖和验收依据的 DS-02 |
| 所有未进入 Jev 的行都是漏分拣 | 08 第 14.7 节已关闭或不属于决策。第 14.9 节要先等实测，C-36 要先核实两端。专业方、已完成和明确重复的记录应继续排除。字段问题从看板消失与能否立即送审是两件事 |
| 已过计划周就足以证明代码未合并 | 已过周是日历事实。缺台账时只能确认计划日期，不能给出工程合并结论。只合并迁移、作废优先和只统计台账内在途均有现行约定 |
| 没有远端引用时总会显示错误菜单 | 远端提交完全未知时，模板会隐藏编辑与历史操作。同路径在主干确实存在、只有本机内容不同，也有有效历史。只保留名单过期和路径查询失败两个已验证分支 |
| 版本接口偶发失败会永久阻断前端 | 单次失败会回退请求看板。启动取数失败后再恢复可见，也能恢复显示。只保留可复现的响应乱序问题 |
| 只要生成时间变化就应重写总览 | 项目回归测试要求忽略只变时钟的刷新。保留的是拉取是否执行和成败信息丢失，单纯时间差未列入 |
| 归档切回默认模式必然残留旧发布文件，监听抛错后总不再重试 | 顺序执行构建能移除旧 HTML、全文包和不再引用的图片。单次抛出读写异常后下一轮能恢复。保留时序重叠、来源漏监视和被错误当作成功的分支 |
| 所有未检查的 Markdown 与 Hugo 差异都是新故障 | `site/content/devlog/notes/oink-local-setup.md:126-135` 已限定引用式链接、栏目继承、部分 YAML、标题写法、单波浪删除线等范围。另未把未闭合围栏后文的诊断和单独缺少已由主题改写的 `index.md` 当成新故障。未把这些明示范围或仅基于未使用输出文件的猜测计作缺陷 |
| 历史演示 v5、v7 失败证明当前演示退化 | `design/brand/evidence/v5-check.js:26` 的旧日期和 `design/brand/evidence/v7-check.js:8` 的两组断言分别被 v6、v8 调整。按 `design/brand/evidence/README.md:5-23` 仅将日期改为 2026-10-01、组数改为 3 后，其余检查均通过 |
| 演示的预设按钮简称与完整提问不同就代表 AI 处理失败 | 页面明确使用预设示例，未发现需要接受所有简称的约定。计时器替换和商品返回有成功对照 |
| 暗色回退、透明度极端值和任意令牌重命名都会造成当前页面错误 | 已有浅色回退约定。基线遮罩值与文档一致，没有证据说明极端量化值影响当前消费。仅修改公共令牌名却未更新依赖，本身不足以证明生成器故障 |
| 体检中的提交提醒能证明提交不存在 | 这 11 条提醒来自隔离测试中无法在所给仓库内查到的提交。没有外部主干证据，不能据此判定提交虚假或未合并 |

<a id="limits"></a>

## 未覆盖的范围

以下范围说明针对最初的仓库审查。后续修复、GitHub 推送及验收覆盖见[修复验收](#repair-checks)。

- 本次只评估 `0e13ef0` 已跟踪的文件。未跟踪的本地图标工程、忽略目录、其他检出、外部依赖源码和独立工程仓库不在范围内。生成文件只在临时副本中核对。规划和历史记录按工具输入检查，没有逐句裁定产品需求、历史评审或图片像素。
- 本库没有真实鉴权服务、下单与结算实现、联盟回调或入库处理器。演示订单、返利、钱包、AI 等使用静态样例。未验证真实账户、金额、订单状态、线上业务或实际合并与发布情况。
- 外部 Git、编排、认领和 PR 采用临时仓库、固定返回值或缺源样例。未请求 Jev、真实联盟接口或私人服务，未验证在线模型准确率、价格和真实故障频率。一轮额外的空缓存 Hugo 验证曾尝试从 GitHub 获取公开 OINK 主题，TLS 失败，未取得主题。完整构建使用已有本地缓存，最小渲染对照不依赖在线主题。
- 看板 HTTP 分支以本地请求替身验证，浏览器加载隔离的真实 HTML、CSS、JS 和模拟响应。预览监听以受控轮询、独立构建和文件比对验证，没有运行长期服务、真实并发负载、原生客户端、真机读屏、系统剪贴板或全浏览器兼容性测试。
- 防护相关检查限于配置接线、依赖缺失和错误传播。未开展漏洞挖掘、攻击性测试、凭证或真实会话测试，未在真实暂存区执行检测或提交。这份报告不能作为安全审计通过的依据。
