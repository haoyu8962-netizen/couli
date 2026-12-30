#!/usr/bin/env python3
"""Tests for scripts/check-devlog.py. Run: python3 scripts/test-check-devlog.py

Set COULI_TEST_HUGO=1 to also render the list/quote fixtures using the cached site theme.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import re
import sys
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest import mock

from git_test_support import clone_repo, git, isolate_git

SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_devlog", SCRIPTS / "check-devlog.py")
lint = importlib.util.module_from_spec(spec)
sys.modules["check_devlog"] = lint
spec.loader.exec_module(lint)


def setUpModule() -> None:
    isolate_git()
    # The real repositories next to this one are never read: no test may depend on what a machine has there.
    patch = mock.patch.object(lint.load_script("kanban", "kanban.py"), "sibling", lambda name: Path("/nonexistent") / name)
    patch.start()
    unittest.addModuleCleanup(patch.stop)


GOOD_REPORT = """---
title: 一份合格的报告
description: 用来测试的报告。
date: 2026-12-02
doc_status: 现行
---

> [!IMPORTANT] 结论先行（风险分级：L1）
> 没有新增待拍板项。

| 维度 | 推荐 | 备选 |
| --- | --- | --- |
| 路径 | 甲 | 乙 |
{.wide}

```mermaid
flowchart TD
  A["输入"] --> B["输出"]
```

## 反向质疑：如果思路错了，最可能在哪翻车？ {#devil-advocate}

未验证的假设写在这里。

## 证据边界：已实测 vs 仅静态推断 {#evidence-split}

| 验证项 | 已实测 | 仅推断 |
| --- | --- | --- |
| 构建 | 跑过 | 无 |
"""


def page(rel: str, text: str):
    return lint.parse_page(rel, text)


def facts(**over):
    base = lint.Facts(merged_plan={48, 49, 50}, merged_code={1142, 1143}, known_urls={"/plan/08-rules/", "/decisions/"},
                      commit_on_main=None, today=date(2026, 12, 10), mtimes={})
    for key, value in over.items():
        setattr(base, key, value)
    return base


def checks(found, name):
    return [item for item in found if item.check == name]


class ParseTests(unittest.TestCase):
    def test_front_matter_and_body_start(self) -> None:
        parsed = page("devlog/reports/20261202-x.md", GOOD_REPORT)
        self.assertEqual(parsed.front["doc_status"], "现行")
        self.assertEqual(parsed.dated, "2026-12-02")
        self.assertEqual(parsed.lines[parsed.body_start - 1], "")
        self.assertEqual(page("context/a.md", "no front matter").body_start, 1)

    def test_nested_keys_are_not_read_as_top_level(self) -> None:
        parsed = page("devlog/_index.md", "---\ntitle: 开发文档\ncascade:\n  type: docs\n  draft: true\n---\n正文\n")
        self.assertNotIn("draft", parsed.front)
        self.assertNotIn("type", parsed.front)

    def test_fenced_code_is_not_body(self) -> None:
        parsed = page("context/a.md", "---\ntitle: a\n---\n正文 #1143 待合并\n```bash\n#1143 待合并\n```\n~~~\n```\n#1142 待合并\n~~~\n尾\n")
        body = [line for _, line in parsed.body()]
        self.assertEqual(body, ["正文 #1143 待合并", "尾", ""])

    def test_page_url(self) -> None:
        self.assertEqual(lint.page_url("devlog/_index.md"), "/devlog/")
        self.assertEqual(lint.page_url("devlog/reports/20261202-X.md"), "/devlog/reports/20261202-x/")
        self.assertEqual(lint.page_url("_index.md"), "/")


class BodyReadingTests(unittest.TestCase):
    """How page bodies and addresses are read, compared with what hugo v0.171 builds (site/hugo.yml markup)."""

    def required(self, text: str):
        return [item.message for item in lint.check_required(page("devlog/reports/20261210-x.md", text))]

    def test_empty_body_gets_the_missing_blocks(self) -> None:
        front = "---\ntitle: t\ndescription: d\ndate: 2026-12-10\ndoc_status: 现行\n---"
        for text in (front, front + "\n", front + "\n```mermaid\nflowchart TD\n", ""):
            messages = self.required(text)
            self.assertTrue(any("没有结论提示块" in message for message in messages), text)
            self.assertTrue(any("缺「反向质疑」一节" in message for message in messages), text)

    def test_text_that_looks_like_a_placeholder_stays_text(self) -> None:
        self.assertEqual(lint.without_emphasis("#48 在途 \x000\x01"), "#48 在途 \x000\x01")
        self.assertEqual(lint.without_emphasis("`a` \x000\x01 **x** \ue0000\ue001"), "`a` \x000\x01 x \ue0000\ue001")
        found = lint.run([page("devlog/notes/x.md", "---\ntitle: t\ndescription: d\n---\n#48 在途。\x000\x01\n")], facts())
        self.assertTrue(any("#48" in item.message for item in found))

    # The pieces of GOOD_REPORT that the next tests swap for other forms.
    CALLOUT = "> [!IMPORTANT] 结论先行（风险分级：L1）\n> 没有新增待拍板项。\n"
    COMPARE = "| 维度 | 推荐 | 备选 |\n| --- | --- | --- |\n| 路径 | 甲 | 乙 |\n{.wide}\n"
    EVIDENCE = "| 验证项 | 已实测 | 仅推断 |\n| --- | --- | --- |\n| 构建 | 跑过 | 无 |\n"
    DOUBT = "## 反向质疑：如果思路错了，最可能在哪翻车？ {#devil-advocate}\n"

    def test_tables_count_only_where_hugo_renders_one(self) -> None:
        broken = {"blank line before the delimiter row": "| 项 | 已实测 |\n\n| --- | --- |\n| a | b |\n",
                  "more header cells than the delimiter row": "| 项 | 已实测 | 推断 |\n| --- | --- |\n| a | b |\n",
                  "no header row": "| --- | --- |\n| a | b |\n",
                  "indented code": "    | 项 | 已实测 |\n    | --- | --- |\n    | a | b |\n",
                  "inside an HTML block": "<details><summary>展开</summary>\n| 项 | 已实测 |\n| --- | --- |\n| a | b |\n</details>\n",
                  "inside a comment": "<!--\n| 项 | 已实测 |\n| --- | --- |\n| a | b |\n-->\n"}
        for name, table in broken.items():
            self.assertIn("「证据边界」一节没有表格：要一张分开「已真实运行」与「仅静态推断」的表，至少一行",
                          self.required(GOOD_REPORT.replace(self.EVIDENCE, table)), name)
            self.assertIn("没有对比表（「证据边界」一节里的那张不算）", self.required(GOOD_REPORT.replace(self.COMPARE, table)), name)
        shown = {"in a quote": "> | 项 | 已实测 |\n> | --- | --- |\n> | 构建 | 跑过 |\n",
                 "without outer pipes": "项 | 已实测\n--- | ---\n构建 | 跑过\n",
                 "in a list item": "- | 项 | 已实测 |\n  | --- | --- |\n  | 构建 | 跑过 |\n",
                 "a row without pipes": "| 项 | 已实测 |\n| --- | --- |\n构建跑过\n",
                 "under an HTML block that a blank line ends": "<details><summary>展开</summary>\n\n| 项 | 已实测 |\n| --- | --- |\n"
                                                                "| 构建 | 跑过 |\n\n</details>\n"}
        for name, table in shown.items():
            self.assertEqual(self.required(GOOD_REPORT.replace(self.EVIDENCE, table)), [], name)

    def test_only_rendered_cells_can_satisfy_a_required_table(self) -> None:
        for original, word in (("| 构建 | 跑过 | 无 |", "证据边界"), ("| 路径 | 甲 | 乙 |", "对比表")):
            for row in ("| | | | 隐藏 |", " | | | | `代码` |", "| <!--仅注释--> | | | 隐藏 |"):
                text = GOOD_REPORT.replace(original, row)
                found = lint.check_required(page("devlog/reports/20261202-x.md", text))
                self.assertEqual(len(found), 1, row)
                self.assertIn(word, found[0].message)
                self.assertEqual(found[0].line, text.splitlines().index(row) + 1)
            for visible in ("| `构建` | | | 隐藏 |", "| | | 已运行 | 另有一列 |", r"| \|构建 | | |"):
                self.assertEqual(self.required(GOOD_REPORT.replace(original, visible)), [])
        quoted = "> | A | B |\n> | - | - |\n> | | | 被丢弃 |\n"
        self.assertTrue(self.required(GOOD_REPORT.replace(self.EVIDENCE, quoted)))
        self.assertEqual(self.required(GOOD_REPORT.replace(self.EVIDENCE, quoted + "> | `通过` | |\n")), [])

    def test_diagram_fence_indentation_is_relative_to_its_container(self) -> None:
        code = '```mermaid\nflowchart TD\n  A["输入"] --> B["输出"]\n```'
        for before, indent, diagram in (("", "    ", False), ("", "\t", False), ("", "   ", True),
                                        ("", ">     ", False), ("", ">    ", True),
                                        ("- list\n\n", "    ", True), ("- list\n\n", "      ", False),
                                        ("10. list\n\n", "      ", True), ("- one\n  - two\n\n", "      ", True),
                                        ("> - list\n>\n", ">     ", True), ("> - list\n>\n", ">       ", False),
                                        ("- list\ntext\n", "    ", True), ("1. 步骤\n说明\n", "    ", True),
                                        ("> - list\n> text\n", ">     ", True), ("- list\n## Next\n", "    ", False),
                                        ("- one\n  - two\ntext\n", "    ", True), ("-     code\n", "    ", True),
                                        ("- list\n\noutside\n\n", "    ", False)):
            with self.subTest(before=before, indent=indent):
                sample = before + "\n".join(indent + line for line in code.splitlines())
                self.assertEqual(self.required(GOOD_REPORT.replace(code, sample)), [] if diagram else ["没有 Mermaid 图"])
        for indent in ("\t", "    "):
            sample = "-\t" + code.replace("\n", "\n" + indent)
            self.assertEqual(self.required(GOOD_REPORT.replace(code, sample)), [])

    def test_quotes_end_only_the_list_items_to_their_right(self) -> None:
        # Hugo 0.171, OINK: diagram container, rendered link, paragraph id, non-empty table.
        # Each sample is followed by ordinary prose so a misclosed fence cannot hide it.
        code = '```mermaid\nflowchart TD\n  A["输入"] --> B["输出"]\n```'
        table = self.COMPARE.partition("\n{.wide}")[0]
        after = "\n\n[正文](/after/)\n{#after}\n"
        fixtures = []
        for before, indent, shown in (
                ("- 项\n\n> 引用\n\n", "    ", False),
                ("- 项\n\n > 引用\n\n", "\t", False),
                ("1. 项\n\n> [!NOTE]\n> 提示\n\n", "    ", False),
                ("10. 项\n\n   > 引用\n\n", "     ", False),
                ("- 外\n  - 内\n\n> 引用\n\n", "    ", False),
                ("- 项\n\n> ```\n> 内容\n> ```\n\n", "    ", False),
                ("> - 项\n>\n> > 引用\n>\n", ">     ", False),
                ("> - 项\n>\n> > ```\n> > 示例\n> > ```\n>\n", ">     ", False),
                ("- 外\n  > - 内\n> 引用\n>\n", ">     ", False),
                ("- 外\n  - 内\n    > - 三\n  > 引用\n  >\n", "  >     ", False),
                ("- 外\n  > - 内\n  > 引用\n  >\n", "  >     ", True),
                ("- 外\n  - 内\n\n  > 引用\n\n", "      ", False),
                ("- 外\n  - 内\n\n  > 引用\n\n", "    ", True),
                ("- 项\n\n  > 引用\n\n", "    ", True),
                ("1. 项\n\n   > [!NOTE]\n   > 提示\n\n", "     ", True),
                ("- 项\n\n", "    > ", True), ("", "    > ", False),
                ("- 项\n\n> 引用\n\n", "   ", True)):
            def sample(block):
                return before + "\n".join(indent + line for line in block.splitlines()) + after

            with self.subTest(before=before, indent=indent, block="diagram"):
                self.assertEqual(self.required(GOOD_REPORT.replace(code, sample(code))), [] if shown else ["没有 Mermaid 图"])
            with self.subTest(before=before, indent=indent, block="table"):
                errors = self.required(GOOD_REPORT.replace(self.COMPARE, sample(table)))
                self.assertEqual(errors, [] if shown else ["没有对比表（「证据边界」一节里的那张不算）"])
            text = sample("[样例](/example/)\n{#example}")
            with self.subTest(before=before, indent=indent, block="link"):
                self.assertEqual([m.split("：")[-1] for m in self.lint_links(text)],
                                 ["/example/", "/after/"] if shown else ["/after/"])
            with self.subTest(before=before, indent=indent, block="id"):
                target = page("context/a.md", "---\ntitle: t\n---\n" + text)
                self.assertEqual(lint.heading_ids(target), {"example", "after"} if shown else {"after"})
            fixtures.append((sample(code), sample(table), text, shown))
        if os.environ.get("COULI_TEST_HUGO") == "1":
            self.compare_with_hugo(fixtures)

    def compare_with_hugo(self, fixtures) -> None:
        # Use the real theme in an empty site. Never write to the preview or fetch modules.
        import shutil
        import subprocess
        import tempfile

        site = SCRIPTS.parent / "site"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("hugo.yml", "go.mod", "go.sum"):
                shutil.copyfile(site / name, root / name)
            for name in ("layouts", "assets"):
                shutil.copytree(site / name, root / name)
            content = root / "content" / "context"
            content.mkdir(parents=True)
            for i, (diagram, table, text, _) in enumerate(fixtures):
                for k, body in enumerate((diagram, table, text)):
                    (content / f"probe-{i}-{k}.md").write_text("---\ntitle: Probe\n---\n\n" + body, encoding="utf-8")
            subprocess.run(["hugo", "--environment", "production", "--destination", str(root / "public")],
                           cwd=root, check=True, timeout=60, env=dict(os.environ, GOPROXY="off", HUGO_MODULE_PROXY="off",
                                                                      GOTOOLCHAIN="local", HUGO_ENABLEGITINFO="false"))
            for i, (_, _, _, shown) in enumerate(fixtures):
                for k, markers in enumerate((("data-td-diagram-source",), ("<table",), ('href="/example/"', 'id="example"'))):
                    with self.subTest(fixture=i, block=k):
                        html = (root / "public" / "context" / f"probe-{i}-{k}" / "index.html").read_text(encoding="utf-8")
                        self.assertIn('href="/after/"', html)
                        self.assertIn('id="after"', html)
                        for marker in markers:
                            self.assertEqual(marker in html, shown, marker)

    def test_lazy_continuations_preserve_the_enclosing_quote_and_list(self) -> None:
        for before, indent in (("> - 项\n说明\n", ">     "), ("> > - 项\n> 说明\n", "> >     "),
                               ("- 项\n      说明\n顶格续行\n", "    ")):
            with self.subTest(before=before):
                body = before + indent + "```mermaid\n" + indent + "flowchart TD\n" + indent + "{#hidden}\n" + indent + "```\n"
                target = page("context/a.md", "---\ntitle: t\n---\n" + body + "\n[正文](/after/)\n{#after}\n")
                self.assertEqual([info for _, info, _ in target.fences()], ["mermaid"])
                self.assertEqual(lint.heading_ids(target), {"after"})
        self.assertEqual(self.lint_links("-     [代码](/hidden/)\n\n[正文](/after/)\n"), self.lint_links("[正文](/after/)"))

    def test_list_paragraph_ids_need_an_element_to_attach_to(self) -> None:
        # Tight items render directly into <li>. Loose items and nested quotes have a <p>.
        for body, shown in (("- 项\n  {#id}", False), ("- 项\n  {#id}\n- 下项", False),
                            ("> - 项\n说明\n>     [链接](/x/)\n>     {#id}", False),
                            ("> > - 项\n> 说明\n> >     [链接](/x/)\n> >     {#id}", False),
                            ("- 项\n      说明\n顶格续行\n    [链接](/x/)\n    {#id}", False),
                            ("- 项\n\n  子段落\n  {#id}", True), ("- 项\n  {#id}\n\n- 下项", True),
                            ("- 项\n\n- 下项\n  {#id}", True), ("- 项\n  > 引用\n  > {#id}", True),
                            ("- 项\n  {#id}\n\n  > 引用", True),
                            ("- 项\n  | A |\n  | - |\n  | x |\n  {#id}", True)):
            with self.subTest(body=body):
                target = page("context/a.md", "---\ntitle: t\n---\n" + body + "\n\n正文\n")
                self.assertEqual("id" in lint.heading_ids(target), shown)

    def test_diagrams_use_the_themes_exact_language_name(self) -> None:
        for info in ("mermaid-example", "mermaid.js", "mermaid#tag", "mermaid+extra", "MERMAID", "{.mermaid}",
                     "mermaid　示例", "mermaid\tfoo", "mermaid\u00a0x", "mermaid　", "\u00a0mermaid", "mermaid\u00a0"):
            with self.subTest(info=info):
                self.assertEqual(self.required(GOOD_REPORT.replace("```mermaid", "```" + info)), ["没有 Mermaid 图"])
        for info in ("mermaid", "mermaid {.wide}", "mermaid{#id}", 'mermaid title="Test"',
                     "mermaid{#id} 说明", "mermaid{", "mermaid{.a", "mermaid\t"):
            with self.subTest(info=info):
                self.assertEqual(self.required(GOOD_REPORT.replace("```mermaid", "```" + info)), [])

    def test_headings_hugo_does_not_render_are_no_sections(self) -> None:
        for hidden in ("<!--\n## 反向质疑\n-->\n", "<details>\n## 反向质疑\n</details>\n", "    ## 反向质疑\n",
                       "<div>\n反向质疑\n---\n</div>\n"):
            self.assertIn("缺「反向质疑」一节（如果思路错了，最可能在哪翻车）",
                          self.required(GOOD_REPORT.replace(self.DOUBT, hidden)), hidden)

    def test_headings_indented_up_to_three_spaces(self) -> None:
        for shown in (" ## 反向质疑\n", "   ## 反向质疑 {#devil-advocate}\n"):
            self.assertEqual(self.required(GOOD_REPORT.replace(self.DOUBT, shown)), [], shown)
        text = "---\ntitle: t\n---\n ## 反向质疑\n\n文字\n\n   ## 三格\n\n    ## 代码\n"
        self.assertEqual(lint.heading_ids(page("devlog/notes/x.md", text)), {"反向质疑", "三格"})

    def test_conclusion_callout_where_hugo_renders_an_alert(self) -> None:
        text = "本次把首单链路的三个缺口全部补齐，无新增待拍板项。"
        alert = {"a lazy line": f"> [!IMPORTANT] 结论\n{text}\n",
                 "indented one space": f" > [!IMPORTANT] 结论\n > {text}\n",
                 "indented three spaces": f"   > [!IMPORTANT] 结论\n   > {text}\n",
                 "in a list item": f"- > [!IMPORTANT] 结论\n  > {text}\n",
                 "in a quote": f"> 先说一句\n> > [!IMPORTANT] 结论\n> > {text}\n",
                 "after an empty quote line": f">\n> [!IMPORTANT] 结论\n> {text}\n",
                 "after a paragraph": f"一句话\n> [!IMPORTANT] 结论\n> {text}\n"}
        for name, callout in alert.items():
            self.assertEqual(self.required(GOOD_REPORT.replace(self.CALLOUT, callout)), [], name)
        none = {"on a later line of the quote": f"> 先说一句\n> [!IMPORTANT] 结论\n> {text}\n",
                "after another callout": f"> [!NOTE] 说明\n>\n> [!IMPORTANT] 结论\n> {text}\n",
                "after a lazy line": f"> 先说\n一句\n> [!IMPORTANT] 结论\n> {text}\n",
                "a link definition": f"> [!IMPORTANT]: 结论\n> {text}\n",
                "a link": f"> [!IMPORTANT](x) 结论\n> {text}\n",
                "inside an HTML block": f"<details>\n> [!IMPORTANT] 结论\n> {text}\n</details>\n",
                "inside a comment": f"<!--\n> [!IMPORTANT] 结论\n> {text}\n-->\n",
                "indented code": f"    > [!IMPORTANT] 结论\n    > {text}\n",
                "code inside the quote": f">     [!IMPORTANT] 结论\n> {text}\n"}
        for name, callout in none.items():
            self.assertIn("第一个小节标题之前没有结论提示块（> [!IMPORTANT]）",
                          self.required(GOOD_REPORT.replace(self.CALLOUT, callout)), name)
        self.assertIn("结论提示块里没有内容：把本次的结论写进去",
                      self.required(GOOD_REPORT.replace(self.CALLOUT, f"> [!IMPORTANT] 结论\n# {text}\n")))

    def test_strike_through_as_goldmark_reads_it(self) -> None:
        self.assertEqual(lint.pr_claims("#48 ~~已合并~~ 仍在途"), [(48, "pending")])
        for shown in ("#48 ~~~在途~~~", "#48 \\~~在途~~", "#48 ~~在途\\~~", "#48 \\~在途~", "#48 ~~ 在途~~"):
            self.assertIn("在途", lint.without_emphasis(shown), shown)
        # only pairs of two tildes are followed. A lone tilde is a range far more often than a mark: read as one,
        # it took the visible text up to the next pair with it (Hugo 0.171 strikes only 已合并 in each of these)
        for line in ("#48 预计 1~2 天，~~已合并~~ 仍在途", "#48 1~2 天后~~已合并~~，仍在途"):
            self.assertEqual(lint.pr_claims(line), [(48, "pending")], line)
        self.assertEqual(lint.without_emphasis("#48 耗时 3~5 天；~~已合并~~，仍在途"), "#48 耗时 3~5 天；，仍在途")
        for kept in ("预计 1~2 天，约 3~5 人", "#48 ~已合并~ 仍在途", "#48 ~已合并~~ 在途"):
            self.assertEqual(lint.without_emphasis(kept), kept)        # struck on the site, read here: a known limit
        # a span opened by two tildes is closed only by two: a range like 1~2 inside it is struck with it
        self.assertEqual(lint.without_emphasis("~~ab~cd~~"), "")
        self.assertEqual(lint.pr_claims("#48 ~~预计 1~2 天，仍在途。~~ 已合并"), [(48, "merged")])
        self.assertEqual(lint.pr_claims("#48 ~~约 1~2 天内已合并，~~ 仍在途"), [(48, "pending")])

    def lint_links(self, body: str, *rels: str):
        pages = [page(rel, "---\ntitle: t\n---\n正文\n") for rel in ("devlog/_index.md", "devlog/notes/_index.md") + rels]
        pages.append(page("devlog/notes/link.md", "---\ntitle: t\n---\n" + body))
        return [item.message for item in checks(lint.run(pages, facts()), "link")]

    def test_a_leaf_bundle_is_served_at_its_folder(self) -> None:
        self.assertEqual(lint.page_url("devlog/notes/f/index.md"), "/devlog/notes/f/")
        self.assertEqual(self.lint_links("[a](/devlog/notes/f/) [b](/devlog/notes/f/index.md) [c](../f/)\n",
                                         "devlog/notes/f/index.md"), [])
        section = page("devlog/field/_index.md", "---\ntitle: t\nslug: field-notes\n---\n")
        bundle = page("devlog/field/h/index.md", "---\ntitle: t\nslug: hh\naliases: [h-old]\n---\n")
        addresses, others = lint.site_addresses([section, bundle])
        self.assertEqual(addresses[bundle.rel], "/devlog/field-notes/hh/")
        self.assertEqual(others[bundle.rel], {"/devlog/field-notes/h-old/"})

    def test_spaces_in_a_file_name_become_hyphens(self) -> None:
        self.assertEqual(lint.page_url("devlog/notes/中文 页.md"), "/devlog/notes/中文-页/")
        self.assertEqual(lint.page_url("devlog/notes/A  B.md"), "/devlog/notes/a--b/")
        self.assertEqual(lint.page_url("devlog/dir sp/k.md"), "/devlog/dir-sp/k/")
        self.assertEqual(self.lint_links("[a](/devlog/notes/中文-页/) [b](../a-b/)\n", "devlog/notes/中文 页.md",
                                         "devlog/notes/A B.md"), [])
        self.assertEqual(lint.own_url("devlog/notes/esc.md", {"slug": "../escape"}), "/devlog/escape/")

    def test_percent_encoded_links_are_decoded(self) -> None:
        text = "[a](/devlog/notes/%E4%B8%AD%E6%96%87/) [b](/devlog/notes/%61/) [c](../%61/)\n"
        self.assertEqual(self.lint_links(text, "devlog/notes/中文.md", "devlog/notes/a.md"), [])
        anchored = page("devlog/notes/a.md", "---\ntitle: t\n---\n## 反向质疑\n")
        pages = [page("devlog/_index.md", "---\ntitle: t\n---\n"), page("devlog/notes/_index.md", "---\ntitle: t\n---\n"),
                 anchored, page("devlog/notes/link.md", "---\ntitle: t\n---\n[c](../a/#%E5%8F%8D%E5%90%91%E8%B4%A8%E7%96%91)"
                                                        " [d](../a/#%E6%B2%A1%E6%9C%89)\n")]
        self.assertEqual([item.message for item in checks(lint.run(pages, facts()), "link")],
                         ["目标页没有这个锚点：../a/#%E6%B2%A1%E6%9C%89"])


class RunTests(unittest.TestCase):
    def run_pages(self, *pages, **over):
        return lint.run(list(pages), facts(**over))

    def test_good_report_is_clean(self) -> None:
        self.assertEqual(self.run_pages(page("devlog/reports/20261202-x.md", GOOD_REPORT)), [])

    def test_new_pages_are_short_and_only_for_a_decision(self) -> None:
        head = "---\ntitle: t\ndescription: d\ndate: 2026-12-17\ndoc_status: 现行\n---\n"
        good = head + "> [!IMPORTANT] 要你定：选甲还是乙，建议甲\n\n## 选项\n\n甲快，乙稳。\n\n## 还没验证的\n\n没在真机上试过。\n"
        run = lambda rel, text: [item.message for item in checks(self.run_pages(page(rel, text), today=date(2026, 12, 18)), "required")]
        self.assertEqual(run("devlog/architecture/20261217-x.md", good), [])
        self.assertIn("不再写成页面", run("devlog/audits/20261217-x.md", good)[0])
        self.assertIn("超过一屏", run("devlog/architecture/20261217-x.md", good + "字" * 1600)[0])
        self.assertEqual(len(run("devlog/architecture/20261217-x.md", head + "正文\n")), 2)

    def test_front_matter_rules(self) -> None:
        found = self.run_pages(page("devlog/notes/20261203-y.md", "---\ndate: 2026-12-04\ndoc_status: 快照\n---\n正文\n"))
        messages = [item.message for item in checks(found, "front-matter")]
        self.assertTrue(any("缺 title" in text for text in messages))
        self.assertTrue(any("缺 description" in text for text in messages))
        self.assertTrue(any("2026-12-04" in text and "2026-12-03" in text for text in messages))
        missing = self.run_pages(page("devlog/notes/20261203-y.md", "---\ntitle: t\ndescription: d\ndoc_status: 快照\n---\n"))
        self.assertTrue(any("缺 date" in item.message for item in checks(missing, "front-matter")))

    def test_top_level_keys_that_differ_only_in_case_are_one_key(self) -> None:
        def front(text: str):
            found = self.run_pages(page("context/a.md", f"---\ntitle: t\n{text}---\n正文\n"))
            return [(item.level, item.line, item.message.split("：")[0]) for item in checks(found, "front-matter")]

        # hugo v0.171.0 builds the page and shows one of the two values, not always the later one
        self.assertEqual(front("description: 一\nDescription: 二\n"), [("WARN", 4, "键 Description 和第 3 行的 description 只差大小写")])
        self.assertEqual(front("Description: 一\nweight: 1\n\"description\": 二\n"),
                         [("WARN", 5, "键 description 和第 3 行的 Description 只差大小写")])
        # the same spelling twice stays an error, and nested keys are left to Hugo
        self.assertEqual(front("description: 一\ndescription: 二\n"), [("ERROR", 4, "键 description 写了两次（第 3 行已有）")])
        self.assertEqual(front("description: 一\nparams:\n  Owner: a\n  owner: b\n"), [])

    def test_the_file_name_date_is_the_day_the_page_shows(self) -> None:
        def dated(name: str, value: str):
            found = self.run_pages(page(f"devlog/notes/{name}", f"---\ntitle: t\ndescription: d\ndoc_status: 快照\ndate: {value}\n---\n正文\n"),
                                   today=date(2099, 1, 1))
            return [item.message for item in checks(found, "front-matter") if "文件名" in item.message]

        self.assertEqual(dated("20261211-y.md", "2026-12-11"), [])
        self.assertEqual(dated("20261211-y.md", "2026-12-11T09:00:00+08:00"), [])
        # The theme prints the date in the zone it was written in: the calendar day as written is the one shown,
        # whatever day it is on the site's clock (Hugo 0.171: "2026-12-10T23:30:00Z" shows 2026-12-10).
        self.assertEqual(dated("20261210-y.md", "2026-12-10T16:30:00Z"), [])          # 00:30 on the 11th, site time
        self.assertEqual(dated("20261211-y.md", "2026-12-11T01:00:00+09:00"), [])     # the 10th, site time
        self.assertEqual(dated("20261210-y.md", "2026-12-10 23:30:00 +0000"), [])
        self.assertEqual(dated("20261210-y.md", "2026-12-10T23:30:00"), [])
        self.assertEqual(dated("20261211-y.md", "2026-12-10T16:30:00Z"), ["date 写的是 2026-12-10，文件名是 2026-12-11"])
        self.assertEqual(dated("20261209-y.md", "2026-12-09T20:00:00-08:00"), [])
        self.assertEqual(dated("20261210-y.md", "2026-12-11"), ["date 写的是 2026-12-11，文件名是 2026-12-10"])
        self.assertEqual(dated("20261210-y.md", "12/10/2026"), ["date 写的是 12/10/2026，文件名是 2026-12-10"])

    def test_dated_page_must_declare_status(self) -> None:
        text = GOOD_REPORT.replace("doc_status: 现行\n", "")
        self.assertEqual([item.level for item in checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "status")], ["ERROR"])
        wrong = GOOD_REPORT.replace("doc_status: 现行", "doc_status: done")
        self.assertIn("done", checks(self.run_pages(page("devlog/reports/20261202-x.md", wrong)), "status")[0].message)
        # undated pages are living pages by definition
        self.assertEqual(checks(self.run_pages(page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n")), "status"), [])

    def test_superseded_page_must_point_at_an_existing_successor(self) -> None:
        old = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 已被取代")
        self.assertIn("superseded_by", checks(self.run_pages(page("devlog/reports/20261202-x.md", old)), "status")[0].message)
        dangling = old.replace("doc_status: 已被取代", "doc_status: 已被取代\nsuperseded_by: /devlog/reports/none/")
        self.assertIn("不存在", checks(self.run_pages(page("devlog/reports/20261202-x.md", dangling)), "status")[0].message)
        new = page("devlog/reports/20261209-z.md", GOOD_REPORT.replace("2026-12-02", "2026-12-09"))
        silent = old.replace("doc_status: 已被取代", "doc_status: 已被取代\nsuperseded_by: /devlog/reports/20261209-z/")
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", silent), new), "status")
        self.assertEqual([item.level for item in found], ["WARN"])          # front matter says so, the body does not
        linked = silent + "\n> [!NOTE] 已被取代\n> 现行版本见 [新报告](/devlog/reports/20261209-z/)。\n"
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", linked), new), "status"), [])

    def test_required_blocks(self) -> None:
        bare = "---\ntitle: t\ndescription: d\ndate: 2026-12-02\ndoc_status: 现行\n---\n只有一段话。\n"
        found = checks(self.run_pages(page("devlog/audits/20261202-x.md", bare)), "required")
        self.assertEqual([item.level for item in found], ["ERROR"] * 5)     # every mandatory block is missing
        # the same text outside the three directories, in a section index, or in the template is not held to it
        for rel in ("devlog/notes/20261202-x.md", "devlog/audits/_index.md", "devlog/reports/report-template.md"):
            self.assertEqual(checks(self.run_pages(page(rel, bare)), "required"), [], rel)

    def test_merged_pr_written_as_pending_is_an_error_on_a_living_page(self) -> None:
        text = GOOD_REPORT + "\n| A4 | 最近一条新 PR 为 #1143，仍在途 | 待 `funds` 线起 PR |\n规划 PR #48 待合并。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "pending-pr")
        self.assertEqual([(item.level, "#1143" in item.message, "代码仓库" in item.message) for item in found[:1]],
                         [("WARN", True, True)])
        self.assertTrue(any(item.level == "ERROR" and "#48" in item.message and "规划仓库" in item.message for item in found))
        self.assertEqual(len(found), 2)

    def test_pending_pr_needs_the_pending_word_next_to_the_number(self) -> None:
        text = GOOD_REPORT + ("\n#1143 已合并；#1160 待合并。\n已随 #49 合并的 28 条排期，后面还有待合并的提案。\n"
                              "[AC-B3-06i#6] 待合并。\n见 [小节](/devlog/workflow/#1143-x) 待合并\n")
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", text),
                                               page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n")), "pending-pr"), [])

    def test_small_numbers_default_to_the_planning_repository(self) -> None:
        # code PR #54 merged long ago; the planning repository is at #53, so a bare "#54 待合并" means its next,
        # still open, pull request and must not be flagged from the code repository's history
        text = GOOD_REPORT + "\n#54 待合并。\n代码仓库 #54 待合并。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text), merged_plan={53}, merged_code={54}), "pending-pr")
        self.assertEqual([(item.line, "代码仓库" in item.message) for item in found], [(len(text.split("\n")) - 1, True)])
        # far above the planning range, a bare number means the code repository
        far = GOOD_REPORT + "\n#1143 待合并。\n"
        self.assertEqual(len(checks(self.run_pages(page("devlog/reports/20261202-x.md", far), merged_plan={53}, merged_code={1143}),
                                    "pending-pr")), 1)

    def test_snapshot_is_a_warning_until_it_carries_a_follow_up(self) -> None:
        frozen = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 快照") + "\n规划 PR #48 待合并。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", frozen)), "pending-pr")
        self.assertEqual([item.level for item in found], ["WARN"])
        noted = frozen.replace("> [!IMPORTANT] 结论先行", "> [!NOTE] 后续进展（截至 2026-12-10）\n> #48 已于 12-03 合并。\n\n> [!IMPORTANT] 结论先行")
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", noted)), "pending-pr"), [])

    def test_a_follow_up_note_is_itself_kept_current(self) -> None:
        # the body of a snapshot stays as written, but its follow-up note is the maintained part:
        # a note that still calls a merged pull request unmerged is an error, not a pass
        frozen = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 快照") + "\n规划 PR #48 待合并。\n"
        stale = frozen.replace("> [!IMPORTANT] 结论先行",
                               "> [!NOTE] 后续进展（截至 2026-12-10）\n> - 规划仓库 PR #49（CT-06，26 张），截至 12-10 未合并。\n"
                               "> - #1142 已于 12-04 合并。\n\n> [!IMPORTANT] 结论先行")
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", stale)), "pending-pr")
        self.assertEqual([(item.level, "#49" in item.message, "后续进展" in item.message) for item in found],
                         [("ERROR", True, True)])
        self.assertEqual(found[0].line, stale.split("\n").index("> - 规划仓库 PR #49（CT-06，26 张），截至 12-10 未合并。") + 1)

    def test_baseline_commit_must_be_on_a_remote_main(self) -> None:
        states = {"9fdadf1": False, "deadbee1": None, "557dd05": True}
        text = GOOD_REPORT + ("\n| 已合并基线 | `couli` 主干 `9fdadf1`，代码仓库主干 `557dd05`，另见 `deadbee1` |\n"
                              "| PR 新头 | 主干之外的分支 `9fdadf1` |\n正文里随手提到 `9fdadf1`。\n")
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text), commit_on_main=states.get), "commit")
        self.assertEqual(len(found), 2)
        self.assertTrue(any("9fdadf1 不在任何远端主干上" in item.message for item in found))
        self.assertTrue(any("找不到提交 deadbee1" in item.message for item in found))
        self.assertEqual({item.line for item in found}, {len(GOOD_REPORT.split("\n")) + 1})

    def test_draft_age(self) -> None:
        draft = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 现行\ndraft: true")
        self.assertEqual(len(checks(self.run_pages(page("devlog/reports/20261202-x.md", draft)), "draft-age")), 1)
        fresh = draft.replace("2026-12-02", "2026-12-08")
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261208-x.md", fresh)), "draft-age"), [])

    def test_living_dated_page_left_untouched_is_flagged(self) -> None:
        from datetime import datetime
        old = datetime(2026, 11, 20).timestamp()
        found = self.run_pages(page("devlog/reports/20261202-x.md", GOOD_REPORT), mtimes={"devlog/reports/20261202-x.md": old})
        self.assertEqual([item.level for item in checks(found, "idle")], ["WARN"])
        frozen = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 快照")
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", frozen),
                                               mtimes={"devlog/reports/20261202-x.md": old}), "idle"), [])

    def test_links(self) -> None:
        target = page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n## 小节 {#where}\n")
        index = page("devlog/_index.md", "---\ntitle: 开发文档\ndescription: d\noutputs: [HTML, RSS, print, markdown, LLMSFULL]\n---\n")
        text = ("---\ntitle: t\ndescription: d\n---\n"
                "[好](/devlog/workflow/) [锚点好](/devlog/workflow/#where) [镜像](/plan/08-rules/) [端点](/devlog/llms-full.txt)\n"
                "[坏页](/devlog/gone/) [坏锚点](/devlog/workflow/#nowhere) [坏镜像](/decisions/changes/2026-12/x/)\n"
                "`[代码里的](/devlog/code-only/)` [生成页](/devlog/lanes/) [入口](/agents/) [单页](/plan/08-rules/index.md)\n")
        found = checks(self.run_pages(page("context/a.md", text), target, index,
                                      page("AGENTS.md", "---\ntitle: a\ndescription: d\n---\n")), "link")
        self.assertEqual(sorted((item.level, item.message.split("：")[1]) for item in found),
                         [("ERROR", "/decisions/changes/2026-12/x/"), ("ERROR", "/devlog/gone/"), ("WARN", "/devlog/workflow/#nowhere")])

    def test_mirrored_links_are_skipped_when_the_mirror_is_unknown(self) -> None:
        text = "---\ntitle: t\ndescription: d\n---\n[镜像](/decisions/changes/2026-12/x/) [坏页](/devlog/gone/)\n"
        found = checks(self.run_pages(page("context/a.md", text), known_urls=None), "link")
        self.assertEqual([item.message.split("：")[1] for item in found], ["/devlog/gone/"])

    def test_fields_on_a_wide_table(self) -> None:
        text = ("---\ntitle: t\ndescription: d\n---\n| a | b | c | d |\n| --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 |\n{.fields}\n\n"
                "| 项 | 值 |\n| --- | --- |\n| 1 | 2 |\n{.fields}\n\n| a | b | c | d |\n| --- | --- | --- | --- |\n{.wide}\n")
        self.assertEqual([item.line for item in checks(self.run_pages(page("context/a.md", text)), "fields")], [8])

    def test_redline(self) -> None:
        text = ("---\ntitle: t\ndescription: d\n---\n路径 /Users/someone/project/x 和 ~/couli-orch\n"
                "默认连 203.0.113.7，本机 http://127.0.0.1:1313/ 不算\nHugo v0.171.0 与 OINK v1.8.0 不算，版本 1.2.3.4 也不算\n"
                "```bash\ncd /home/someone/x\n```\n")
        found = checks(self.run_pages(page("devlog/notes/a.md", text)), "redline")
        self.assertEqual([(item.line, "路径" in item.message) for item in found], [(5, True), (6, False), (9, True)])

    def test_redline_reads_paths_and_addresses_in_their_other_spellings(self) -> None:
        def flagged(line: str) -> int:
            return len(checks(self.run_pages(page("devlog/notes/a.md", "---\ntitle: t\ndescription: d\n---\n" + line + "\n")), "redline"))

        for line in ("日志在 C:\\Users\\someone\\a.log", "转义写法 C:\\\\Users\\\\someone\\\\a", "放在 D:/Users/someone/a", "在 /Users/someone。",
                     "cd /Users/someone", "host 203.0.113.12.", "Use 203.0.113.12. Next", "连 2001:db8::1 调试", "fe80::1", "fd00:1:2::3。"):
            self.assertEqual(flagged(line), 1, line)
        for line in ("C:\\Users\\<用户名>\\a", "/Users/<用户名>", "/Users/$USER", "/Users/…", "路由 /home/search 与 site/data/home/zh.yaml",
                     "203.0.113.12.example.com", "1.2.3.4.5", "本机 ::1", "std::move 与 a::b", "时间 2026:12:10", "接口 api/Users/list"):
            self.assertEqual(flagged(line), 0, line)

    def test_a_link_to_a_file_git_ignores_reads_the_same_on_every_checkout(self) -> None:
        text = "---\ntitle: t\ndescription: d\n{}---\n[a](/private/x.html#top) [b](/private/Y.html?q=1)\n[c](/gone.html)\n"
        asked = lambda paths: {path for path in paths if path.startswith("site/static/private/")}
        for present in (False, True):
            with tempfile.TemporaryDirectory() as tmp, mock.patch.object(lint, "STATIC", Path(tmp)):
                if present:
                    (Path(tmp) / "private").mkdir()
                    for name in ("x.html", "Y.html"):
                        (Path(tmp) / "private" / name).write_text("x", encoding="utf-8")
                for draft, level in (("", "ERROR"), ("draft: true\n", "WARN")):
                    with self.subTest(present=present, draft=draft):
                        found = self.run_pages(page("devlog/notes/a.md", text.format(draft)), ignored=asked)
                        kept, = checks(found, "local-only")
                        self.assertEqual(kept.level, level)
                        self.assertIn("2 处", kept.message)
                        self.assertEqual([item.message for item in checks(found, "link")], ["站内链接指向不存在的页面：/gone.html"])

    def test_the_repository_says_which_files_it_ignores(self) -> None:
        answer = lint.gather_facts("/nonexistent").ignored(["site/static/synced-assets/a.png", "site/static/favicon.svg"])
        self.assertEqual(answer, {"site/static/synced-assets/a.png"})
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp).resolve()
            git(repo, "init", "-q")
            (repo / ".gitignore").write_text("*.cer\n", encoding="utf-8")
            (repo / "a.cer").write_text("x", encoding="utf-8")
            git(repo, "add", "-f", "a.cer")
            with mock.patch.object(lint.load_script("kanban", "kanban.py"), "ROOT", repo):
                # a file added in spite of the pattern is in the repository
                self.assertEqual(lint.gather_facts("/nonexistent").ignored(["a.cer", "b.cer"]), {"b.cer"})

    def test_ignored_folders_and_pages_read_the_same_on_every_checkout(self) -> None:
        kept = {"site/static/private/", "site/content/devlog/private.md", "site/content/devlog/lanes.md"}
        asked = lambda paths: kept & set(paths)
        linking = page("devlog/notes/a.md", "---\ntitle: t\ndescription: d\n---\n[a](/private) [b](/devlog/private/) [c](/devlog/lanes/)\n")
        private = page("devlog/private.md", "---\ntitle: t\ndescription: d\n---\n正文\n")
        for pages in ((linking,), (linking, private)):
            found = self.run_pages(*pages, ignored=asked)
            self.assertEqual([(item.level, "2 处" in item.message) for item in checks(found, "local-only")], [("ERROR", True)])
            self.assertEqual([item for item in checks(found, "link") if "不存在" in item.message], [])
        # a page that stays on this machine itself may link to what stays with it, not to what is missing here too
        inside = page("devlog/private.md", "---\ntitle: t\ndescription: d\n---\n[a](/private/x.html)\n[b](/private/gone.html)\n")
        asked = lambda paths: {path for path in paths if path.startswith("site/static/private/") or path in kept}
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(lint, "STATIC", Path(tmp)):
            (Path(tmp) / "private").mkdir()
            (Path(tmp) / "private" / "x.html").write_text("x", encoding="utf-8")
            found = self.run_pages(inside, ignored=asked)
        self.assertEqual(checks(found, "local-only"), [])
        self.assertEqual([item.message for item in checks(found, "link")], ["站内链接指向不存在的页面：/private/gone.html"])

    def test_a_source_that_could_not_be_read_is_said(self) -> None:
        stale = page("devlog/notes/a.md", "---\ntitle: t\ndescription: d\n---\n代码仓库 #1142 仍在途。\n")
        gone = lint.gather_facts("/nonexistent")
        self.assertIsNone(gone.merged_code)
        found = checks(lint.run([stale], gone), "unchecked")
        self.assertTrue(any("代码仓库" in item.message for item in found))
        self.assertEqual({item.level for item in found}, {"WARN"})
        with mock.patch.object(lint, "load_script", side_effect=ImportError("x")):
            broken = lint.gather_facts("/nonexistent")
        self.assertEqual(len(broken.gaps), 4)       # both repositories, the reading itself, and the mirrored pages
        self.assertEqual(checks(self.run_pages(stale), "unchecked"), [])

    def test_only_the_opening_visible_follow_up_updates_a_snapshot(self) -> None:
        marker = "> [!NOTE] 后续进展（截至 2026-12-10）"
        old = "规划 PR #48 待合并。"
        current = marker + "\n> 已经合并。"
        head = "---\ntitle: t\ndescription: d\ndoc_status: 快照\ndate: 2026-12-02\n---\n\n"

        def status(body, state="快照"):
            parsed = page("context/20261202-x.md", head.replace("快照", state) + body + "\n")
            return [(f.level, f.line) for f in checks(self.run_pages(parsed), "pending-pr")]

        for body, line in ((marker + " " + old + "\n> 正文。", 8), (marker + "\n" + old, 9),
                           (marker + "\n> 进度。\n" + old, 10), ("   " + marker + "\n> " + old, 9),
                           (marker + "\n> - 进度。\n" + old, 10), (marker + "\n> 记录。\n还在逐项确认。\n" + old, 11)):
            self.assertEqual(status(body), [("ERROR", line)], body)
        for body in (current, current + "\n>", marker + "\n> ## 小节", marker + "\n> ```\n> " + old + "\n> ```"):
            self.assertEqual(status(body + "\n\n" + old), [], body)
        self.assertEqual(status(marker + "\n> | 仓库 | PR | 状态 |\n> | --- | --- | --- |\n> | 规划 | #48 | 待合并 |"),
                         [("ERROR", 11)])
        self.assertEqual(status(current + "\n>\n" + old), [])
        self.assertEqual(status(current + "\n- " + old), [])
        self.assertEqual(status("<!-- caption -->\n\n" + current + "\n\n" + old), [])
        for footer in (current, "<!--\n" + current + "\n-->", "```\n" + current + "\n```"):
            self.assertEqual(status(old + "\n\n" + footer), [("WARN", 8)], footer)
        for hidden in ("<!--\n" + current + "\n-->", "    " + marker, "```\n" + current + "\n```",
                       "引言。\n\n" + current, "    example\n\n" + current, "<details>\n" + current + "\n</details>"):
            self.assertEqual(status(hidden + "\n\n" + old), [("WARN", 10 + hidden.count("\n"))], hidden)
        self.assertEqual(status(marker + "\n> <!-- " + old + " -->\n\n" + old), [])
        self.assertEqual(status(marker + " " + old, "现行"), [("ERROR", 8)])

    def test_visible_html_claims_are_checked_in_current_pages_and_follow_ups(self) -> None:
        head = "---\ntitle: t\ndoc_status: 现行\n---\n\n"
        marker = "> [!NOTE] 后续进展（截至 2026-12-10）\n"
        old = "规划 PR #48 待合并。"

        def diagnostics(body, frozen=False):
            target = page("context/a.md", (head.replace("现行", "快照") if frozen else head) + body)
            return [(f.level, f.line, "后续进展」里" in f.message) for f in lint.check_pending_prs(target, facts())]

        for html, offset in (("<details>\n<summary>" + old + "</summary>\n</details>", 1),
                             ("<div>" + old + "</div>", 0), ("<p>进度\n" + old + "\n</p>", 1),
                             ("<details><summary>`" + old + "`</summary></details>", 0)):
            with self.subTest(html=html):
                self.assertEqual(diagnostics(html), [("ERROR", 6 + offset, False)])
                quoted = "> " + html.replace("\n", "\n> ")
                self.assertEqual(diagnostics(marker + quoted, True), [("ERROR", 7 + offset, True)])
                self.assertEqual(diagnostics(html, True), [("WARN", 6 + offset, False)])
                self.assertEqual(diagnostics(marker + "> 已合并。\n\n" + html, True), [])
        for hidden in ("<!-- " + old + " -->", "<details>\n<!-- " + old + " -->\n</details>",
                       "<div title='" + old + "'>无更新</div>", "<script>\n// " + old + "\n</script>"):
            self.assertEqual(diagnostics(hidden), [], hidden)
            self.assertEqual(diagnostics(marker + "> " + hidden.replace("\n", "\n> "), True), [], hidden)

    def test_other_visible_follow_ups_cannot_hide_behind_the_first(self) -> None:
        head = "---\ntitle: t\ndoc_status: 快照\n---\n\n"
        marker = "> [!NOTE] 后续进展\n"
        old = "规划 PR #48 待合并。"
        current = marker + "> 已合并。\n\n"

        def levels(body):
            return [f.level for f in lint.check_pending_prs(page("context/x.md", head + body), facts())]

        self.assertEqual(levels(current + old + "\n\n" + marker + "> " + old), ["ERROR"])
        self.assertEqual(levels(current + "<!--\n" + marker + "> " + old + "\n-->"), [])
        self.assertEqual(levels(current + "```md\n" + marker + "> " + old + "\n```"), [])
        self.assertEqual(levels(current + "> [!NOTE] 以前\n> " + old), [])
        self.assertEqual(levels("[ref]: /context/\n\n" + current + old), [])
        for kind in ("[!NOTE]+", "[!NOTE]-", "[!CAUTION]"):
            with self.subTest(kind=kind):
                self.assertEqual(levels(marker.replace("[!NOTE]", kind) + "> " + old), ["ERROR"])
        for underline in ("===", "---"):
            with self.subTest(underline=underline):
                self.assertEqual(levels(marker + "> " + underline + "\n> " + old), ["WARN"])

    def test_previous_patch_and_the_current_pr_have_separate_states(self) -> None:
        def diagnostics(line):
            parsed = page("devlog/reports/20261202-x.md", GOOD_REPORT + "\n" + line + "\n")
            return [f.level for f in checks(self.run_pages(parsed, merged_code={1148}), "pending-pr")]

        for line in ("#1148 前版已合并，这张未合并", "#1148（冻结闸）此前的补丁已合并，这一张仍未合并",
                     "#1148 旧版已合并，但本 PR 还没合入", "#1148 前版已合并，当前这张 PR 仍在途",
                     "#1148 第一版已合并，这个 PR 尚未合并", "#1148 前版已合并，**本次 PR** 仍待评审",
                     "#1148 之前的提交已合并，本次仍未合并", "#1148 前版已合并，现在这张仍未合并",
                     "#1148 前版已合并，目前这条 PR 还没合并", "#1148 前版已合并，本轮 PR 评审中"):
            self.assertEqual(diagnostics(line), ["WARN"], line)
        for line in ("#1148 已合并，另一个补丁未合并", "#1148 已合并，#1149 未合并",
                     "#1148 已合并，这张表还未合并", "#1148 合并了，A6 没合入前不能开工",
                     "#1148 前版已合并，这一张也已合并", "#1148 已合并，本 PR 把余额拆成可用与在途",
                     "#1148 已合并，此次待合并的是文档改动", "#1148 已合并，本次未合入的部分另开单",
                     "#1148 已合并，本轮评审中", "#1148 已合并，本次合并后再发布",
                     "#1148 已合并，本 PR 未合并的部分拆到另一个补丁"):
            with self.subTest(line=line):
                self.assertEqual(diagnostics(line), [])

    def test_inline_pr_examples_do_not_supply_claims_but_an_id_alone_can(self) -> None:
        def failures(line):
            parsed = page("context/example.md", "---\ntitle: t\ndescription: d\n---\n" + line + "\n")
            return [item.message for item in checks(self.run_pages(parsed), "pending-pr")]

        for claim in ("#48 在途", "#48 待合并", "#48 在途，等评审", "PR #48 未合入", "待评审的 #48", "**#48 待合并**"):
            for ticks in ("`", "``"):
                self.assertEqual(failures("示例 " + ticks + claim + ticks + "。"), [], claim)
        for line in ("规划 PR `#48` 待合并。", "``#48`` 仍在途。", "尚未合并的 `#48`", "`PR #48` 未合并。",
                     "`#49 在途`，但规划 PR #48 待合并。", "**`#48` 待合并**", "| 规划 | `#48` | 待合并 |"):
            found = failures(line)
            self.assertEqual(len(found), 1, line)
            self.assertIn("#48", found[0], line)
        self.assertEqual(failures("``一段示例\n#48 待合并。``"), [])
        self.assertEqual(failures("~~`#48` 待合并~~ 已更新"), [])
        self.assertEqual(failures("<!-- #48 待合并 -->"), [])

    def test_labels_with_extra_context_still_take_their_status_from_prose(self) -> None:
        for line in ("`PR #48（A18–A19）` 仍在途", "`规划 PR #48` 待合并", "待评审的 `PR #48（A18–A19）`"):
            with self.subTest(line=line):
                self.assertEqual(lint.pr_claims(line), [(48, "pending")])
        self.assertEqual(lint.pr_claims("`#48 #49` 待合并"), [(48, "pending"), (49, "pending")])
        self.assertEqual(lint.pr_claims("`规划 PR **#48 待合并**`"), [])
        self.assertEqual(lint.pr_claims("`#48 #49 待合并`"), [])

    def test_code_spans_keep_their_boundaries_and_repository_hints(self) -> None:
        head = "---\ntitle: t\ndoc_status: 现行\n---\n"
        for line, expected in (("前文 `开头\n结尾` 规划 PR `#48` 待合并", "#48"),
                               ("``示例\n#49 待合并``，规划 PR `#48` 待合并", "#48"),
                               ("`couli` PR #1148 待合并", None),
                               ("`rebate-platform` PR #12 待合并", "#12"),
                               ('<div><a href="/couli/pull/1148">PR #1148</a> 待合并</div>', None)):
            with self.subTest(line=line):
                target = page("context/a.md", head + line)
                known = facts(merged_plan={48, 49}, merged_code={12, 1148})
                found = lint.check_pending_prs(target, known)
                if expected is None:
                    self.assertEqual(found, [])
                    continue
                self.assertEqual(len(found), 1)
                self.assertIn(expected, found[0].message)

    def test_pr_claims_are_read_per_number(self) -> None:
        cases = {
            "#48 待合并": [(48, "pending")],
            "PR #48 已于 12-03 合并，#1150 仍在途": [(48, "merged"), (1150, "pending")],
            "等 #1152 合并后再起实现": [(1152, "pending")],
            "#1148、#1151、#1153 只差标签": [(1148, "pending"), (1151, "pending"), (1153, "pending")],
            "在途 PR 见 #1142（已合并）": [(1142, "merged")],
            "已合并的 #48 和待合并的 #1150": [(48, "merged"), (1150, "pending")],
            "[#48](https://example.invalid/pull/48) 待合并": [(48, "pending")],
            "（#48）待合并": [(48, "pending")],
            "PR#48 待合并，规划#49 未合并，等#1150": [(48, "pending"), (49, "pending"), (1150, "")],
            "PR #48 已开，**没有合并**": [(48, "pending")],
            "已随 #49 合并的 28 条排期，后面还有待合并的提案": [(49, "merged")],
            "尚未出现 A4、A5、A6 的在途 PR（最近一条新 PR 为 #1143 B3-03t）": [(1143, "")],
            "#1150 仍在途，此前的补丁已合并": [(1150, "pending")],
            "#49 的 28 条排期已排完，剩下的提案里还有两条待合并": [(49, "")],
            "| 规划回写 | #53 | 待合并 |": [(53, "pending")],
            "| 京东线 | #1142 | 已合并 | 台账待补，仍在途 |": [(1142, "")],
            "| B2-19c | #1142 | 在途状态文件已清 | done |": [(1142, "")],
            "| 两张 | #1150 | #1152 | 待合并 |": [(1150, ""), (1152, "")],
            "代码仓库 PR #1148（CT-06zzzzzzzx，26 张），截至 12-10 未合并": [(1148, "pending")],
            "#1148（CT-06zzzzzzzx，26 张）已于 12-10 16:00 合并": [(1148, "merged")],
            "#1150（待合并）与 #1142（已合并）": [(1150, "pending"), (1142, "merged")],
            "#1148（冻结闸）此前的补丁已合并，这一张仍未合并": [(1148, "pending")],
            # "not merged" said with the other verbs: 合入、并入、入主干、进主干
            "代码 PR #1170 未合入主干": [(1170, "pending")],
            "代码 PR #1170 尚未入主干": [(1170, "pending")],
            "#1170 还没合入，#1171 待并入": [(1170, "pending"), (1171, "pending")],
            "未并入主干的 #1170": [(1170, "pending")],
            "#1170 已入主干，#1171 没进主干": [(1170, "merged"), (1171, "pending")],
            "没有未合入的 PR（最近一条是 #1170）": [(1170, "")],
            "见 [小节](/devlog/workflow/#1143-x) 待合并，[AC-B3-06i#6] 待合并，&#123; 待合并": [],
        }
        for line, expected in cases.items():
            self.assertEqual(lint.pr_claims(line), expected, line)

    def test_front_matter_is_read_the_way_yaml_reads_it(self) -> None:
        text = ("\ufeff---\r\ntitle: \"带 # 号的标题\"   # 注释\r\ndescription: 说明 # 不是注释的话要有空格\r\ndate: 2026-12-02\r\n"
                "doc_status: 现行   # 现行 / 快照 / 已被取代\r\ndraft: true   # 定稿后删除\r\n---\r\n正文\r\n")
        parsed = page("devlog/notes/20261202-x.md", text)
        self.assertEqual(parsed.front["title"], "带 # 号的标题")
        self.assertEqual(parsed.front["description"], "说明")
        self.assertEqual(parsed.front["doc_status"], "现行")
        self.assertEqual(parsed.front["draft"], "true")
        found = self.run_pages(parsed)
        self.assertEqual(checks(found, "status"), [])
        self.assertEqual(len(checks(found, "draft-age")), 1)

    def test_a_longer_fence_keeps_its_example_out_of_the_body(self) -> None:
        text = ("---\ntitle: t\ndescription: d\n---\n````markdown\n```mermaid\n规划 PR #48 待合并\n```\n路径 /Users/someone/x/\n````\n"
                "```bash title\n#49 待合并\n``` not a close\n#50 待合并\n```\n正文 #49 待合并\n")
        parsed = page("context/a.md", text)
        self.assertEqual([line for _, line in parsed.body()], ["正文 #49 待合并", ""])
        self.assertEqual([item.line for item in checks(self.run_pages(parsed), "pending-pr")], [16])

    def test_only_the_new_numbering_counts_as_merged(self) -> None:
        import tempfile
        kb = lint.load_script("kanban", "kanban.py")
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = Path(tmp) / "origin", Path(tmp) / "clone"
            origin.mkdir()

            git(origin, "init", "-q", "-b", "main")
            for title in ("old work (#54)", "old work (#331)"):
                git(origin, "commit", "-q", "--allow-empty", "-m", title)
            base = git(origin, "rev-parse", "HEAD")
            for title in ("new work (#1)", "Merge pull request #2 from x/y", "chore: no number"):
                git(origin, "commit", "-q", "--allow-empty", "-m", title)
            clone_repo(origin, clone)
            repo = kb.Repo(clone)
            self.assertEqual(lint.merged_numbers(kb, repo, base), {1, 2})
            self.assertEqual(lint.merged_numbers(kb, repo), {1, 2, 54, 331})          # a repository that never moved
            self.assertIsNone(lint.merged_numbers(kb, repo, "0123456789abcdef0123456789abcdef01234567"))
            self.assertIsNone(lint.merged_numbers(kb, kb.Repo(origin), base))          # no remote main here

    def test_redline_reads_front_matter_and_tool_paths(self) -> None:
        text = ("---\ntitle: t\ndescription: 输出在 /Users/someone/out/ 下\n---\n"
                "临时目录 /private/tmp/tool-501/-Users-someone-proj/x 与 /Users/<用户名>/ 和 /Users/$USER/ 的区别\n"
                "生产机 203.0.113.7 上跑 Hugo v0.171.0\n组件 v1.2.3.4 与版本 2.3.4.5 是版本号\n")
        found = checks(self.run_pages(page("devlog/notes/a.md", text)), "redline")
        self.assertEqual([(item.line, "路径" in item.message) for item in found], [(3, True), (5, True), (6, False)])

    def test_superseded_by_is_normalised_like_a_link(self) -> None:
        new = page("devlog/reports/20261209-z.md", GOOD_REPORT.replace("2026-12-02", "2026-12-09"))
        old = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 已被取代\nsuperseded_by: /devlog/reports/20261209-Z")
        old += "\n> [!NOTE] 已被取代\n> 现行版本见 [新报告](/devlog/reports/20261209-z/)。\n"
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", old), new), "status"), [])
        mirrored = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 已被取代\nsuperseded_by: /decisions/changes/2026-12/x/")
        mirrored += "\n见 [变更记录](/decisions/changes/2026-12/x/)。\n"
        unknown = checks(self.run_pages(page("devlog/reports/20261202-x.md", mirrored), known_urls=None), "status")
        self.assertEqual(unknown, [])                                           # the mirror cannot be listed: no verdict
        known = checks(self.run_pages(page("devlog/reports/20261202-x.md", mirrored)), "status")
        self.assertIn("不存在", known[0].message)

    def test_a_merged_pr_called_unmerged_in_other_words_is_still_caught(self) -> None:
        text = GOOD_REPORT + "\n代码 PR #1143 未合入主干。\n规划 PR #48 尚未入主干。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "pending-pr")
        self.assertEqual([(item.level, "#1143" in item.message or "#48" in item.message) for item in found],
                         [("WARN", True), ("ERROR", True)])

    def test_front_matter_hugo_would_refuse_is_an_error(self) -> None:
        def faults(front: str):
            found = self.run_pages(page("context/a.md", front + "正文\n"))
            return [(item.level, item.line, item.message) for item in checks(found, "front-matter") if "缺 " not in item.message]

        # never closed: the whole file would be read as metadata, and body lines must not pass for keys
        open_block = page("context/a.md", "---\ntitle: t\ndescription: d\n\n结论: 一句正文\n")
        self.assertEqual(open_block.front, {})
        found = [item.message for item in checks(self.run_pages(open_block), "front-matter") if item.level == "ERROR"]
        self.assertTrue(any("没有结束的 ---" in text for text in found), found)
        self.assertTrue(any("缺 title" in text for text in found), found)
        self.assertIn("没有 front matter", faults("")[0][2])
        # values YAML reads differently from what was meant
        for front, line, word in (
            ("---\ntitle: 修法: 三轮核查\ndescription: d\n---\n", 2, "冒号"),
            ("---\ntitle: t\ndescription: 以冒号结尾:\n---\n", 3, "冒号"),
            ("---\ntitle: \"没有闭合\ndescription: d\n---\n", 2, "引号没有闭合"),
            ("---\ntitle: \"a\" b\ndescription: d\n---\n", 2, "引号后面还有内容"),
            ("---\ntitle: t\ndescription: d\ntags: [a, b\n---\n", 4, "没有闭合"),
            ("---\ntitle: @someone\ndescription: d\n---\n", 2, "要加引号"),
            ("---\ntitle: t\ndescription: d\njust words\n---\n", 4, "不是「键: 值」"),
            ("---\ntitle:t\ndescription: d\n---\n", 2, "不是「键: 值」"),
            ("---\ntitle: t\ndescription: d\ntitle: again\n---\n", 4, "写了两次"),
            ("---\ntitle: t\ndescription: d\ncascade:\n\ttype: docs\n---\n", 5, "制表符"),
            ("---\ntitle: t\ndescription: d\n- a\n---\n", 4, "列表项"),
            ("---\ntitle: t\ndescription: d\ndate: 12/02/2026\n---\n", 4, "日期写法"),
            ("---\ntitle: t\ndescription: d\nlastmod: 2026-02-30\n---\n", 4, "日期写法"),
        ):
            got = faults(front)
            self.assertEqual([(level, number) for level, number, _ in got], [("ERROR", line)], front)
            self.assertIn(word, got[0][2], front)
        # Hugo builds these (draft: yes is read as false, weight: 一 as 0), so they are reminders, not errors
        for front, line, word in (
            ("---\ntitle: t\ndescription: d\ndraft: yes\n---\n", 4, "true 或 false"),
            ("---\ntitle: t\ndescription: d\nweight: 一\n---\n", 4, "整数"),
        ):
            got = faults(front)
            self.assertEqual([(level, number) for level, number, _ in got], [("WARN", line)], front)
            self.assertIn(word, got[0][2], front)
        # ... and what is fine as written
        fine = ("---\ntitle: \"修法: 三轮核查\"   # 引号里的冒号\ndescription: 'it''s: fine'\ndate: 2026-12-02\n"
                "lastmod: 2026-12-10T08:00:00+08:00\ndraft: False\nweight: -3\ntags: [it's, \"b]\", c]\nmulti: [a,\n  b]\n"
                "keywords:\n- 甲\n- 乙\ncascade:\n  type: docs\n  nested:\n    - x\nsummary: 一段\n  续行\nempty: # 待写\n---\n")
        self.assertEqual(faults(fine), [])
        self.assertEqual(page("context/a.md", fine).front["description"], "it's: fine")

    def test_mandatory_sections_need_content_not_just_headings(self) -> None:
        def required(text: str):
            return [item.message for item in checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "required")]

        head = "---\ntitle: t\ndescription: d\ndate: 2026-12-02\ndoc_status: 现行\n---\n"
        hollow = head + "## 反向质疑 {#devil-advocate}\n\n## 证据边界：已实测 vs 仅静态推断 {#evidence-split}\n"
        found = required(hollow)
        self.assertEqual(len(found), 5, found)
        self.assertTrue(any("只有标题" in text for text in found))
        self.assertTrue(any("「证据边界」一节没有表格" in text for text in found))
        # a callout title, a table without rows and an attribute line are not content either
        thin = GOOD_REPORT.replace("未验证的假设写在这里。", "> [!WARNING] 防认知投降强制自问\n\n### 小标题\n").replace("| 构建 | 跑过 | 无 |\n", "{.wide}\n")
        self.assertEqual(sorted(text[:9] for text in required(thin)), ["「反向质疑」一节只", "「证据边界」一节没"])
        # the evidence table does not double as the comparison table
        self.assertEqual(required(GOOD_REPORT.replace("| 维度 | 推荐 | 备选 |\n| --- | --- | --- |\n| 路径 | 甲 | 乙 |\n{.wide}\n", "")),
                         ["没有对比表（「证据边界」一节里的那张不算）"])
        # the conclusion goes first, and an empty diagram is no diagram
        late = GOOD_REPORT.replace("> [!IMPORTANT] 结论先行（风险分级：L1）\n> 没有新增待拍板项。\n", "") + "\n> [!IMPORTANT] 结论\n> 写在最后。\n"
        self.assertEqual(required(late), ["第一个小节标题之前没有结论提示块（> [!IMPORTANT]）"])
        self.assertEqual(required(GOOD_REPORT.replace('  A["输入"] --> B["输出"]\n', "").replace("flowchart TD\n", "\n")), ["Mermaid 图是空的"])
        self.assertEqual(required(GOOD_REPORT), [])

    def test_links_to_built_outputs_are_checked_against_what_hugo_builds(self) -> None:
        index = page("devlog/_index.md", "---\ntitle: 开发文档\ndescription: d\noutputs: [HTML, RSS, print, markdown, LLMSFULL]\n---\n")
        leaf = page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n正文\n")
        home = page("_index.md", "---\ntitle: 首页\n---\n")
        text = ("---\ntitle: t\ndescription: d\n---\n"
                "[全文包](/devlog/llms-full.txt) [订阅](/devlog/index.xml) [单页](/devlog/workflow/index.md) [镜像单页](/plan/08-rules/index.md)\n"
                "[导航](/navigation.json) [索引](/llms.txt) [首页单页](/index.md) [镜像全文包](/decisions/llms-full.txt)\n"
                "[没有的页](/does-not-exist/index.md) [没开全文包](/plan/llms-full.txt) [单页没有订阅](/devlog/workflow/index.xml)\n"
                "[只有首页有](/devlog/llms.txt) [只有首页有](/devlog/navigation.json) [首页没有订阅](/index.xml)\n")
        found = checks(self.run_pages(page("context/a.md", text), index, leaf, home,
                                      mirrored_sections={"/plan/", "/decisions/"}, full_text={"/decisions/"}), "link")
        self.assertEqual([(item.level, item.line, item.message.split("：")[1]) for item in found], [
            ("ERROR", 7, "/devlog/workflow/index.xml"), ("ERROR", 7, "/does-not-exist/index.md"), ("ERROR", 7, "/plan/llms-full.txt"),
            ("ERROR", 8, "/devlog/llms.txt"), ("ERROR", 8, "/devlog/navigation.json"), ("ERROR", 8, "/index.xml")])
        # when the mirrored sections cannot be listed, their outputs are not judged
        unknown = checks(self.run_pages(page("context/a.md", text), index, leaf, home, known_urls=None), "link")
        self.assertNotIn("/plan/llms-full.txt", [item.message.split("：")[1] for item in unknown])

    def test_outputs_lists_replace_instead_of_extend_page_defaults(self):
        for outputs in ("[HTML, markdown, print, LLMSFULL]", "\n  - HTML\n  - markdown\n  - print\n  - LLMSFULL",
                        " # selected\n- HTML\n- 'markdown'\n- print\n- llmsfull # full text"):
            with self.subTest(outputs=outputs):
                root = page("context/_index.md", f"---\ntitle: Root\noutputs: {outputs}\n---")
                section = page("context/no-feed/_index.md", "---\ntitle: S\noutputs: [HTML, markdown]\n---")
                nested = page("context/sub/_index.md", "---\ntitle: N\noutputs: [HTML, RSS, print, LLMSFULL]\n---")
                html = page("context/normal.md", "---\ntitle: H\noutputs: [HTML]\n---")
                home = page("_index.md", "---\ntitle: Home\noutputs: [HTML]\n---")
                good = ["/context/llms-full.txt", "/context/no-feed/index.md", "/context/sub/index.xml",
                        "/_print/context/", "/context/normal/index.md", "/context/normal/index.html"]
                bad = ["/context/index.xml", "/context/no-feed/index.xml", "/context/sub/llms-full.txt",
                       "/_print/context/no-feed/", "/navigation.json", "/llms.txt"]
                reader = page("context/reader.md", "---\ntitle: Read\n---\n" + "\n".join(f"[x]({u})" for u in good + bad))
                found = checks(self.run_pages(reader, root, section, nested, html, home), "link")
                self.assertEqual([(f.level, f.line) for f in found], [("ERROR", i + 4 + len(good)) for i in range(len(bad))])

    def test_source_paths_and_explicit_indexes_resolve_to_the_same_page(self):
        target = page("context/project-map.md", "---\ntitle: Home\nslug: actual\n---\n## One {#one}\n")
        paths = ["project-map.md", "./project-map.md?layout=1#one", "/context/project-map.md",
                 "/context/actual/index.html", "/images/logo-mark.svg", "/context/actual/index.html#missing",
                 "project-map.md#missing", "missing.md", "/context/absent/index.html", "/images/no-such-logo.svg"]
        reader = page("context/reader.md", "---\ntitle: Reader\n---\n" + "\n".join(f"[x]({u})" for u in paths))
        found = checks(self.run_pages(reader, target), "link")
        self.assertEqual([(f.level, f.line) for f in found],
                         [("WARN", 9), ("WARN", 10), ("ERROR", 11), ("ERROR", 12), ("ERROR", 13)])

    def test_relative_uses_the_published_file_folder_and_the_markdown_source_folder(self):
        target = page("context/other.md", "---\ntitle: Other\nslug: outputs\n---\n## Section\n")
        reader = page("context/custom.md", "---\ntitle: Reader\nurl: /context/note.html\noutputs: [HTML]\n---\n"
                      "[existing](outputs/) [via source](other.md#section) [no directory](note.html/outputs/)\n")
        found = checks(self.run_pages(reader, target), "link")
        self.assertEqual([f.message.split("：")[-1] for f in found], ["note.html/outputs/"])
        directory = page("context/reader.md", "---\ntitle: Reader\n---\n[bad](outputs/) [ok](../outputs/) [ok](other.md)\n")
        self.assertEqual([f.message.split("：")[-1] for f in checks(self.run_pages(directory, target), "link")], ["outputs/"])

    def test_source_fallback_is_case_insensitive_and_empty_outputs_use_defaults(self):
        root = page("context/_index.md", "---\ntitle: Root\noutputs: []\n---")
        target = page("context/short.md", "---\ntitle: Child\nslug: hidden\n---\n## Target\n")
        local = page("devlog/notes/short.md", "---\ntitle: Nearby\n---\n## Local\n")
        good = ["context/short.md#target", "/context/SHORT.md", "./context/short/", "SHORT.md#local",
                "/context/index.xml", "/_print/context/", "css/project.css", "/css/project.css"]
        missing = ["../context/short.md", "/css/no-file.css", "/context/missing.md"]
        reader = page("devlog/notes/reader.md", "---\ntitle: Read\n---\n"
                      + "\n".join(f"[check]({url})" for url in good + missing))
        found = checks(self.run_pages(root, local, reader, target), "link")
        self.assertEqual([f.message.split("：")[-1] for f in found], missing)

    def test_root_content_lookup_includes_new_pages_and_excludes_generated_sections(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in ("guide.md", ".temp.md", "context/current.md", "plan/unselected.md"):
                p = root / name
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text("---\ntitle: Page\ndescription: Intro\n---\n[guide](GUIDE.md)\n", encoding="utf-8")
            pages = lint.load_pages(root)
        self.assertEqual({p.rel for p in pages}, {"guide.md", "context/current.md"})
        self.assertEqual(checks(self.run_pages(*pages), "link"), [])

    def test_hugo_resolves_content_keys_before_the_browser_uses_the_permalink(self):
        section = page("context/block/_index.md", "---\ntitle: Block\nslug: relocated\n---")
        target = page("context/block/child.md", "---\ntitle: Child\nslug: actual\noutputs: [HTML]\n---\n## One")
        links = ["block/", "block/index.html", "block/child", "block/child/", "block/child.md#one",
                 "/context/block/child/index.md#one", "/context/relocated/actual/index.html",
                 "block/index.xml", "block/child.md#gone", "/context/relocated/actual/index.md"]
        reader = page("context/reader.md", "---\ntitle: Reader\nurl: /custom/note.html\n---\n"
                      + "\n".join(f"[test]({url})" for url in links))
        found = checks(self.run_pages(reader, target, section), "link")
        self.assertEqual([(f.level, f.line) for f in found], [("ERROR", 12), ("WARN", 13), ("ERROR", 14)])

    def test_generated_anchors_come_from_verified_targets_or_report_the_unknown(self):
        import tempfile
        from unittest import mock
        sync = lint.load_script("sync_oink_docs", "sync-oink-docs.py")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            content = root / "site/content"
            mirror, overview = content / "plan/11-collaboration.md", content / "devlog/lanes.md"
            source = root / "docs/guide.md"
            for p in (mirror, overview, source):
                p.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("## Present\n", encoding="utf-8")
            mirror.write_text('---\nsource_path: "docs/guide.md"\nsource_sha256: "' + sync.source_digest(source.read_text(encoding="utf-8"))
                              + '"\n---\n## Present\n', encoding="utf-8")
            overview.write_text("## 本轮 {#today}\n", encoding="utf-8")
            target = "/plan/11-collaboration/"
            reader = page("context/a.md", "---\ntitle: R\n---\n[ok](" + target + "#present) [ok](/devlog/lanes/#today)\n"
                          "[lost](" + target + "#gone)\n[lost](/devlog/lanes/#gone)\n")
            context = dict(known_urls={target}, mirrored_files={target: ("plan/11-collaboration.md", "docs/guide.md")})
            with mock.patch.object(lint, "CONTENT", content), mock.patch.object(lint, "REPO_ROOT", root):
                found = checks(self.run_pages(reader, **context), "link")
                self.assertEqual([(f.level, f.line) for f in found], [("WARN", 5), ("WARN", 6)])
                source.write_text("## Different\n", encoding="utf-8")
                overview.unlink()
                found = checks(self.run_pages(reader, **context), "link")
                self.assertEqual(len(found), 4)
                self.assertTrue(all(f.level == "WARN" and "无法核对" in f.message for f in found))

    def test_only_visible_markdown_defines_links_and_anchors(self) -> None:
        text = """---
title: Example
description: Example {#metadata}
---

<!-- [x](/comment/) -->

    [x](/indented/)
    ## Wrong {#indented}

``[example](/double/)`` and `{#code}`

``a
[b](/multi/)`` and [actual](/real/)

<!--
## Ghost {#hidden}

## More
-->

```md
## Example {#fenced}
[x](/fenced/)
```

## Example `hello`

## Code `{#inline}`

## OK {#ok .test}

[`label`](</real2/> "title")

| Name | Age |
| --- | --- |
| a | b | [dropped](/extra/) |

[bad](#indented) [bad](#fenced) [bad](#hidden) [bad](#more) [ok](#ok)
"""
        target = page("context/reader.md", text)
        self.assertEqual(lint.heading_ids(target), {"example-hello", "code-inline", "ok"})
        found = checks(self.run_pages(target), "link")
        self.assertEqual([item.message.split("：")[-1] for item in found if item.level == "ERROR"], ["/real/", "/real2/"])
        self.assertEqual({item.message.split("：")[-1] for item in found if item.level == "WARN"},
                         {"#indented", "#fenced", "#hidden", "#more"})

    def test_markdown_table_mask_preserves_link_positions_inside_containers(self) -> None:
        for before, header, row in (("", " ", " "), ("", "  ", "  "), ("", "   ", "   "),
                                    ("- item\n\n", "  ", "  "), ("", ">  ", ">  "), ("", "- ", "  "),
                                    ("", "> - ", ">   ")):
            with self.subTest(before=before, header=header, row=row):
                data = row + '| a | [x](</missing link/> "title") | [dropped](/extra/) |  '
                text = before + header + "| A | B |\n" + row + "| - | - |\n" + data + "\n"
                target = page("context/a.md", "---\ntitle: t\n---\n" + text)
                found = checks(self.run_pages(target), "link")
                self.assertEqual([f.message.split("：")[-1] for f in found], ["/missing link/"])
                self.assertEqual(len(dict(target.markdown)[found[0].line]), len(data))

    def test_quoted_paragraph_attribute_and_code_delimiter_in_link_label(self) -> None:
        body = "> 段落\n> {#quoted}\n\n[`a](b`](/actual/)\n"
        target = page("context/a.md", "---\ntitle: t\n---\n" + body)
        self.assertEqual(lint.heading_ids(target), {"quoted"})
        self.assertEqual([f.message.split("：")[-1] for f in checks(self.run_pages(target), "link")], ["/actual/"])

    def test_lazy_list_lines_keep_a_fenced_example_out_of_body_checks(self) -> None:
        body = "- 步骤一\n说明\n    ```bash\n    echo #48 待合并\n    curl /x/ <name> [x](/missing/)\n    ```\n"
        target = page("context/a.md", "---\ntitle: t\n---\n" + body)
        self.assertEqual([(line, info) for line, info, _ in target.fences()], [(6, "bash")])
        found = self.run_pages(target)
        self.assertEqual([f for f in found if f.check in ("pending-pr", "link", "raw-html", "fence")], [])

    def test_tab_indented_fence_does_not_hide_the_rest_of_a_page(self) -> None:
        text = "---\ntitle: t\n---\n\t```\n#48 待合并。\n[bad](/missing/)\n"
        found = self.run_pages(page("context/a.md", text))
        self.assertEqual(checks(found, "fence"), [])
        self.assertEqual([f.line for f in checks(found, "link")], [6])
        self.assertEqual([f.line for f in checks(found, "pending-pr")], [5])

    def test_relative_links_and_derived_anchors(self) -> None:
        target = page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n## 写什么、放哪里\n\n## Risk Tiers (L1 / L2)\n\n"
                                            "## 重复\n\n## 重复\n\n## 有编号 {#explicit}\n")
        text = ("---\ntitle: t\ndescription: d\n---\n## 本页小节\n"
                "[相对](../../devlog/workflow/) [相对坏](../workflow/) [源文件写法](workflow.md) [外链](https://example.invalid/x) [邮件](mailto:a@example.invalid)\n"
                "[推导的锚点](/devlog/workflow/#写什么放哪里) [英文](/devlog/workflow/#risk-tiers-l1--l2) [第二个](/devlog/workflow/#重复-1)\n"
                "[显式](/devlog/workflow/#explicit) [没有](/devlog/workflow/#有编号) [本页](#本页小节) [本页没有](#nowhere)\n")
        found = checks(self.run_pages(page("context/a.md", text), target), "link")
        self.assertEqual([(item.level, item.line, item.message.split("：")[1]) for item in found], [
            ("ERROR", 6, "../workflow/"), ("ERROR", 6, "workflow.md"),
            ("WARN", 8, "#nowhere"), ("WARN", 8, "/devlog/workflow/#有编号")])

    def test_a_finished_page_linking_to_a_draft_is_flagged(self) -> None:
        draft = page("devlog/reports/20261209-z.md", GOOD_REPORT.replace("2026-12-02", "2026-12-09").replace("doc_status: 现行", "doc_status: 现行\ndraft: true"))
        link = "\n见 [新报告](/devlog/reports/20261209-z/)。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", GOOD_REPORT + link), draft), "link")
        self.assertEqual([(item.level, "草稿" in item.message) for item in found], [("WARN", True)])
        both = GOOD_REPORT.replace("doc_status: 现行", "doc_status: 现行\ndraft: true") + link
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", both), draft), "link"), [])

    def test_a_standing_page_should_not_lean_on_a_change_record_inside_the_window(self) -> None:
        windowed = {"/decisions/changes/2026-12/20261210-x/": "docs/changes/20261210-x.md"}
        urls = {"/decisions/changes/2026-12/20261210-x/", "/decisions/changes/2026-12/20261202-pinned/"}
        text = "---\ntitle: t\ndescription: d\n---\n依据见 [变更记录](/decisions/changes/2026-12/20261210-x/) 与 [置顶的](/decisions/changes/2026-12/20261202-pinned/)。\n"
        found = checks(self.run_pages(page("devlog/workflow.md", text), known_urls=urls, windowed=windowed), "link")
        self.assertEqual([(item.level, "14 天窗口" in item.message, "20261210-x" in item.message) for item in found], [("WARN", True, True)])
        # a dated page records what was true on its day: citing the record of that day is what it is for
        dated = GOOD_REPORT + "\n依据见 [变更记录](/decisions/changes/2026-12/20261210-x/)。\n"
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", dated), known_urls=urls, windowed=windowed), "link"), [])

    def test_only_disappeared_pages_are_silently_skipped(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "context").mkdir()
            for name in ("gone", "denied", "io", "still-checked"):
                (root / "context" / (name + ".md")).write_text("---\ndescription: d\n---\n", encoding="utf-8")
            read = Path.read_bytes

            def fault(path):
                problem = {"gone": FileNotFoundError, "denied": PermissionError, "io": OSError}.get(path.stem)
                if problem:
                    raise problem("do not copy absolute paths from exceptions")
                return read(path)

            with mock.patch.object(Path, "read_bytes", fault):
                pages = lint.load_pages(root)
            found = self.run_pages(*pages)
            errors = [(f.path, f.check) for f in found if f.level == "ERROR"]
            self.assertEqual(errors, [("context/denied.md", "read"), ("context/io.md", "read"),
                                      ("context/still-checked.md", "front-matter")])
            self.assertNotIn("absolute paths", str(found))

    def test_a_failed_directory_scan_is_also_an_error(self):
        import tempfile
        from unittest import mock
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "context/sub").mkdir(parents=True)
            scan = lint.os.scandir

            def restricted(path):
                if Path(path).name == "sub":
                    raise PermissionError(13, "not readable", str(path))
                return scan(path)

            with mock.patch.object(lint.os, "scandir", restricted):
                found = self.run_pages(*lint.load_pages(root))
            self.assertEqual([(f.path, f.level, f.check) for f in found], [("context/sub", "ERROR", "read")])

    def test_one_bad_file_does_not_switch_the_check_off(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            content = Path(tmp)
            (content / "devlog").mkdir()
            (content / "devlog" / "good.md").write_text("---\ntitle: 好\ndescription: d\n---\n正文\n", encoding="utf-8")
            (content / "devlog" / "bad.md").write_bytes("---\ntitle: 坏\ndescription: d\n---\n".encode("utf-8") + b"\xff\xfe broken")
            (content / "devlog" / "lanes.md").write_text("generated", encoding="utf-8")
            pages = lint.load_pages(content)
        self.assertEqual([(parsed.rel, parsed.unreadable) for parsed in pages], [("devlog/bad.md", True), ("devlog/good.md", False)])
        found = lint.run(pages, facts())
        self.assertEqual([(item.path, item.level) for item in found if "UTF-8" in item.message], [("devlog/bad.md", "ERROR")])

    def front_errors(self, extra: str, head: str = "---\ntitle: t\ndescription: d\n"):
        """(line, message) of the front-matter ERRORs for a block made of `head` + `extra` (read years later, so
        that no date in it is still to come)."""
        found = self.run_pages(page("context/a.md", head + extra + "---\n正文\n"), today=date(2099, 1, 1))
        return [(item.line, item.message) for item in checks(found, "front-matter") if item.level == "ERROR"]

    def test_dates_are_judged_the_way_hugo_reads_them(self) -> None:
        # the site writes dates one way (ISO); every value of the first list was built with hugo v0.171.0
        accepted = ("2026-12-10", "2026-12-10T10:00:00", "2026-12-10T10:00:00Z", "2026-12-10T10:00:00+08:00",
                    "2026-12-10T10:00:00+0800", "2026-12-10T10:00:00-08:00", "2026-12-10T10:00:00.5+08:00",
                    "2026-12-10T1:00:00", "2026-12-10 10:00:00", "2026-12-10  10:00:00", "2026-12-10 10:00:00Z",
                    "2026-12-10 10:00:00+08:00", "2026-12-10 10:00:00 +08:00", "2026-12-10 10:00:00 +0800",
                    "2026-12-10 10:00:00 +0800 CST", "2026-12-10 10:00:00 +0800", "2026-12-10 10:00:00.123",
                    "2028-02-29", '"2026-12-10 1:00:00"', "'2026-12-10'", "2026-12-10 # 注释",
                    "~", "null", "&d 2026-12-10", "!!timestamp 2026-12-10")
        # ISO-looking values that stop the hugo build, and values that are no date at all
        refused = ("2026-12-10 10:00", "2026-12-10T10:00", "2026-12-10T10:00Z", "2026-12-10T10:00+08:00",
                   '"2026-12-10 10:00"', "2026-12-10T10:00 # c", "2026-12-10 10:00 +08:00", "2026-12-10T10:00:00 +08:00",
                   "2026-12-10 10:00:00 Z", "2026-12-10T10:00:00+08", "2026-12-10t10:00:00z", "2026-12-10 10:00:00 +08:00 CST",
                   "2026-12-10 10:00:00 CST", "2026-12-10T25:00:00", "2026-12-10T10:00:60", "2026-02-29", "2026-12-1",
                   "2026-12", "12/02/2026", "2026/12/10", "2026.12.10", "Dec 10, 2026", "下周", "tbd", "[2026-12-10]",
                   "2026-W50-4", "26-12-10", "Thu, 10 Dec 2026", "10:00:00", "2026-W50", "Thu, 10 Dec 2026 10:00:00 Z",
                   "Thu, 10 Dec 2026 10:00 +0800", "1 Dec 2026", "10 December 2026", "December 10, 2026", "1.5", "true", "{}",
                   # layouts Hugo does read (RFC 1123 and its kin, a whole number as a Unix time): not this site's
                   # way of writing a date, so refused as well, whatever case, hour or day they carry
                   "Thu, 10 Dec 2026 10:00:00 +0800", "10 Dec 2026", "20261210",
                   "Thu, 10 Dec 2026 10:00:00 CST", "Thu, 10 Dec 2026 10:00:00.5 CST", "Thu, 10 Dec 2026 10:00:00 +08",
                   "Thursday, 10-Dec-26 10:00:00 UTC", "Thu Dec  1 10:00:00 2026", "Thu Dec 10 10:00:00 CST 2026",
                   "Thu Dec 10 10:00:00 -0700 2026", "10 Dec 26 10:00 +0800", "10 dec 2026", "3:04PM",
                   "Dec 10 10:00:00.123", "1765360800", "-5", "0x10", "1_000",
                   "thu, 10 dec 2026 10:00:00 cst", "Thu, 10 Dec 2026 99:00:00 +0800", "31 Feb 2026", "40 Dec 2026",
                   # a zone name other than the site's own: Hugo fails on the first four, reads "UTC" as UTC whatever
                   # offset stands before it, and the rest are not this site's zone
                   "2026-12-10 10:00:00 +0800 cst", "2026-12-10 10:00:00 +0800 Cst", "2026-12-10 10:00:00 +0800 ABCD",
                   "2026-12-10 10:00:00 +0800 ABCDE", "2026-12-10 10:00:00 +0800 UTC", "2026-12-10 10:00:00 +0200 CEST",
                   "2026-12-10 10:00:00 +0900 CST", "2026-12-10 10:00:00 +0800 +08", "2026-12-10 10:00:00  +0800")
        for value in accepted:
            self.assertEqual(self.front_errors(f"date: {value}\n"), [], value)
        for value in refused:
            got = self.front_errors(f"date: {value}\n")
            self.assertEqual([(line, "日期写法" in message) for line, message in got], [(4, True)], value)
            got = self.front_errors(f"cascade:\n  date: {value}\n")          # cascade is read the same way
            self.assertEqual([(line, "日期写法" in message) for line, message in got], [(5, True)], value)
        # the other date keys, in any case, are read the same way
        for key in ("lastmod", "publishDate", "expiryDate", "LastMod", "pubdate", "modified"):
            self.assertEqual(len(self.front_errors(f"{key}: 2026-12-10 10:00\n")), 1, key)
            written = [message for _, message in self.front_errors(f"{key}: 2026-12-10 10:00:00 +0800\n") if "日期写法" in message]
            self.assertEqual(written, [], key)

    def test_list_items_and_nested_values_are_checked_too(self) -> None:
        # each of these stops a hugo build
        for extra, line in (
            ("tags:\n  - `code`\n", 5), ("tags:\n  - @gemini\n", 5), ("tags:\n  - 结论: a: b\n", 5),
            ('tags:\n  - "a" b\n', 5), ('tags:\n  - "a\n', 5), ("tags:\n- @gemini\n", 5),
            ("cascade:\n  summary: 结论: x\n", 5), ("cascade:\n  date: 2026-12-10 10:00\n", 5),
            ("cascade:\n  outputs: [a, b\n", 5), ("cascade:\n- date: tbd\n", 5),
            ("params:\n  a: 1\n  b: x: y\n", 6), ("x: 1\n  y: 2\n", 5), ("tags:\n  - a\n    b: c\n", 6),
            ("x:\n  y: 1\n    z: 2\n", 6), ("x:\n  just words\n  a: b\n", 6), ("x:\n  @a\n", 5),
            ("x:\n  - - @a\n", 5), ("y:\n  a: 1\n  a: 2\n", 6), ("x:\n  - a: 1\n    a: 2\n", 6),
            ("cascade:\n  params:\n    date: 2026-12-10 10:00\n", 6), ("cascade:\n  - params:\n      date: tbd\n", 6),
        ):
            self.assertEqual([number for number, _ in self.front_errors(extra)], [line], extra)
        # ... and each of these builds: nested shapes, values that are fine as list items, and kinds Hugo
        # does not read below the top level and cascade
        for extra in (
            "tags:\n  - a\n  - b\n", "tags:\n    - a\n    - b\n", "tags:\n- a\n- b\n", "tags:\n  - a\n    b\n",
            "x:\n  - a: 1\n    b: 2\n", "x:\n  - a: 1\n  - a: 2\n", "x:\n  a: 1\ny:\n  a: 2\n", "x: 1\n  - a: b\n",
            "x:\n  - - a\n    - b\n", "x:\n  -\n    a: 1\n", "x:\n  - %a\n", "x:\n  - ? a\n", "x:\n  - - a\n",
            "x:\n  just words\n", "x:\n  url: http://example.com/a\n", "x:\n  a #b: c\n", "x:\n  # c: d\n  a: 1\n",
            "x: |\n  a: b\n  c\n", "x:\n  - |\n    a: b\n  - c\n", "x:\n  - k: |\n      a: b\n    j: 2\n",
            "x:\n  a b: c\n", 'x:\n  "a: b": c\n', "x: &m\n  a: 1\ny: *m\n", "x: !!map\n  a: 1\n",
            "params:\n  date: 2026-12-10 10:00\n", "x:\n  - date: 2026-12-10 10:00\n",
            "cascade:\n  foo:\n    date: 2026-12-10 10:00\n", "cascade:\n  draft: yes\n  weight: abc\n",
            "cascade:\n  type: docs\n  date: 2026-12-10\n", "cascade:\n  params:\n    date: 2026-12-10\n",
            "cascade:\n  params:\n    foo:\n      date: tbd\n",
        ):
            self.assertEqual(self.front_errors(extra), [], extra)

    def test_front_matter_hugo_builds_is_not_an_error(self) -> None:
        for extra in (
            "weight: !!int 3\n", "date: &d 2026-12-10\n", "draft: !!bool true\n", "date: ~\n", "date: null\n",
            "weight: +3\n", "weight: 0x10\n", "weight: 1_000\n", "weight: -3\n", "weight: 3.0\n",
            "中文: 值\n", "a.b: c\n", '"a b": c\n', "'a b': c\n", "x : y\n", "$x: 1\n", "1a: c\n", "a:b: c\n", "?a: b\n",
            'summary: "a\nb"\n', "summary: 'a\nb'\n", "tags: [a,\nb]\n", "x: [a] # b\n",
            "x: |-\n  a\n", "x: >2\n   a\n", "x: |+ # c\n  a\n", 'x: "a\\tb \\" \\/ \\u00e9 \\x41 \\N"\n', "x: 'a\\qb'\n",
            "x: a\\qb\n", "x: a\tb\n",
            # an alias is read as the value its anchor marks
            "date: &d 2026-12-10\nlastmod: *d\n", "x: &d 2026-12-10T10:00:00Z\ncascade:\n  date: *d\n",
            "x: &d\n  a: 1\nweight: *d\n", "x:\n  - &d 2026-12-10\nlastmod: *d\n",
        ):
            self.assertEqual(self.front_errors(extra), [], extra)
        aliased = page("context/a.md", "---\ntitle: t\ndescription: d\ndate: &d 2026-12-10\nlastmod: *d\n---\n")
        self.assertEqual(aliased.front["lastmod"], "2026-12-10")
        self.assertEqual(self.front_errors("x: &d 2026-12-10 10:00\nlastmod: *d\n"),
                         [(5, "lastmod 不是本站认的日期写法：2026-12-10 10:00（写成 2026-12-10；带时间就写到秒，如 2026-12-10T10:00:00+08:00）")])
        # values Hugo builds but reads otherwise than meant are reminders
        found = self.run_pages(page("context/a.md", "---\ntitle: t\ndescription: d\ndraft: on\nweight: 3.5\n---\n"))
        self.assertEqual([(item.level, item.line) for item in checks(found, "front-matter")], [("WARN", 4), ("WARN", 5)])
        for value, draft in (("true", True), ("True", True), ("1", True), ("t", True), ("false", False), ("yes", False)):
            self.assertIs(page("context/a.md", f"---\ntitle: t\ndraft: {value}\n---\n").draft, draft, value)
        # a file with lone CR line ends is read like any other (hugo builds it)
        self.assertEqual(page("context/a.md", "---\rtitle: T\rdescription: D\r---\rbody\r").front["title"], "T")
        self.assertEqual(self.front_errors("", head="---\rtitle: T\rdescription: D\r"), [])
        # a key written in another case is the same key to Hugo, and a block scalar title is still a title
        self.assertEqual(page("context/a.md", "---\nTitle: T\n---\n").front["title"], "T")
        self.assertEqual(page("context/a.md", "---\ntitle: |\n  多行\n---\n").front["title"], "多行")

    def test_other_slips_that_stop_the_build(self) -> None:
        for extra, word in (
            ("x: |text\n", "块标量"), ("x: >text\n", "块标量"), ("x: [a] b\n", "括号闭合以后"), ("x: {a: 1} b\n", "括号闭合以后"),
            ("x: [a],\n", "括号闭合以后"), ('x: "a\\qb"\n', "转义"), ('x: "a\\\'b"\n', "转义"), ("x: *nope\n", "锚点"),
            ('x: "a\nb" c\n', "引号后面"), ("x: [a,\nb] c\n", "括号闭合以后"), ("x: 1\n\"x\": 2\n", "写了两次"),
            ("%x: 1\n", "不是「键: 值」"), ("x: %a\n", "要加引号"), ('x: "a": b\n', "引号后面"),
        ):
            got = self.front_errors(extra)
            self.assertEqual(len(got), 1, (extra, got))
            self.assertIn(word, got[0][1], extra)

    def test_a_page_hugo_would_leave_out_is_an_error(self) -> None:
        def left_out(front: str, today: date = date(2026, 12, 10)):
            found = self.run_pages(page("context/a.md", f"---\ntitle: t\ndescription: d\n{front}---\n正文\n"), today=today)
            return [item.message.split("：")[0] for item in checks(found, "front-matter") if item.level == "ERROR"]

        # the publish date has not come: publishDate first, then date; the day is read on the site's clock (UTC+8)
        self.assertEqual(left_out("date: 2026-12-11\n"), ["date 是 2026-12-11，今天才 2026-12-10"])
        self.assertEqual(left_out("date: 2026-12-01\npublishDate: 2027-01-01\n"), ["publishdate 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(left_out("date: 2026-12-10T20:00:00-08:00\n"), ["date 是 2026-12-11，今天才 2026-12-10"])
        self.assertEqual(left_out("date: 2026-12-11 01:00:00 +0900\n"), ["date 是 2026-12-11，今天才 2026-12-10"])
        for front in ("date: 2026-12-10\n", "date: 2026-12-10T23:59:59\n", "date: 2026-12-11T01:00:00+12:00\n",
                      "date: 2026-12-11T07:00:00Z\npublishDate: 2026-12-01\n", "date: 2027-01-01\npublishDate: 2026-12-01\n",
                      "date: 2026-12-01\nlastmod: 2027-01-01\n", "date: ~\nlastmod: 2027-01-01\n", "date: ~\n", ""):
            self.assertEqual(left_out(front), [], front)
        # the expiry date has passed
        self.assertEqual(left_out("expiryDate: 2026-12-09\n"), ["expirydate 是 2026-12-09，已经过了"])
        # ... or is today: with only a date the page is gone from midnight, with a time from that time on
        self.assertEqual(left_out("expiryDate: 2026-12-10\n"), ["expirydate 是 2026-12-10，今天到期"])
        self.assertEqual(left_out("unpublishdate: 2026-12-10T23:00:00+08:00\n"), ["unpublishdate 是 2026-12-10，今天到期"])
        self.assertEqual(left_out("expiryDate: 2026-12-10T20:00:00Z\n"), [])       # 04:00 on the 11th by the site's clock
        self.assertEqual(left_out("expiryDate: 2026-12-11\n"), [])
        self.assertEqual(left_out("expiryDate: 2027-01-01\n"), [])
        # a date written another way is reported for its writing only
        self.assertEqual(len(left_out("date: 12/31/2027\n")), 1)
        # the clock the days are read on is the one the site is built with
        self.assertIn("timeZone: Asia/Shanghai", (lint.REPO_ROOT / "site" / "hugo.yml").read_text(encoding="utf-8"))
        self.assertEqual(lint.SITE_ZONE.utcoffset(None).total_seconds(), 8 * 3600)

    def test_publish_times_are_judged_to_the_second_and_no_date_stops_the_lint(self) -> None:
        now = datetime(2026, 12, 11, 4, 0, 0, tzinfo=lint.SITE_ZONE)

        def errors(front: str, **clock):
            parsed = page("context/a.md", f"---\ntitle: t\ndescription: d\n{front}---\n正文\n")
            return [item.message for item in lint.check_front_matter(parsed, **clock) if item.level == "ERROR"]

        # values that once raised: an offset beyond what any place uses, and years the conversion runs off
        for value in ("2026-12-11T00:00:00+24:00", "9999-12-31T23:59:59-12:00", "0001-01-01T00:00:00+14:00",
                      "2026-12-11T00:00:00+14:30", "2026-12-11T00:00:00+08:60"):
            for clock in ({"today": now.date(), "now": now}, {"today": now.date()}):
                got = errors(f"publishDate: {value}\n", **clock)
                if value.startswith(("9999", "0001")):
                    self.assertEqual(len(got), 1 if value.startswith("9999") else 0, (value, got))
                else:
                    self.assertEqual(len(got), 1, (value, got))
                    self.assertIn("日期写法", got[0], value)
            self.assertEqual(len(errors(f"expiryDate: {value}\n", today=now.date(), now=now)),
                             0 if value.startswith("9999") else 1, value)
        self.assertIsNotNone(lint.site_moment("9999-12-31T23:59:59-12:00"))     # the wall-clock time as written
        # the offsets places in the world use are taken; one past them is refused
        for value, wrong in (("+14:00", False), ("-12:00", False), ("-14:00", False), ("+0545", False),
                             ("+14:30", True), ("+08:60", True), ("+15:00", True), ("+24:00", True)):
            got = self.front_errors(f"date: 2026-12-10T10:00:00{value}\n")
            self.assertEqual(len(got), 1 if wrong else 0, (value, got))
        # later today: not built until then, so an error when the moment of the run is known
        got = errors("publishDate: 2026-12-11T23:59:59+08:00\n", today=now.date(), now=now)
        self.assertEqual([message.split("：")[0] for message in got],
                         ["publishdate 是本站时间 2026-12-11 23:59:59，现在才 2026-12-11 04:00:00"])
        self.assertEqual(len(errors("publishDate: 2026-12-11T04:01:00+08:00\n", today=now.date(), now=now)), 1)
        self.assertEqual(errors("publishDate: 2026-12-11T03:59:00+08:00\n", today=now.date(), now=now), [])
        # to the fraction of a second, as Hugo does (hugo --clock, 2026-12-11)
        self.assertEqual(len(errors("publishDate: 2026-12-11T04:00:00.5+08:00\n", today=now.date(), now=now)), 1)
        self.assertEqual(errors("publishDate: 2026-12-11T03:59:59.999+08:00\n", today=now.date(), now=now), [])
        self.assertEqual(errors("publishDate: 2026-12-11T04:00:00.000+08:00\n", today=now.date(), now=now), [])
        self.assertEqual(len(errors("date: 2026-12-10T20:01:00Z\n", today=now.date(), now=now)), 1)     # 04:01 site time
        self.assertEqual(errors("date: 2026-12-11\n", today=now.date(), now=now), [])       # midnight has passed
        self.assertEqual([message.split("：")[0] for message in errors("date: 2026-12-12\n", today=now.date(), now=now)],
                         ["date 是 2026-12-12，今天才 2026-12-11"])
        self.assertEqual(len(errors("publishDate: 2026-12-11T04:01:00+08:00\n", now=now)), 1)      # the day follows now
        # with the day alone it is still judged by the day
        self.assertEqual(errors("publishDate: 2026-12-11T04:01:00+08:00\n", today=now.date()), [])
        self.assertEqual(errors("publishDate: 2026-12-11T03:59:00+08:00\n", today=now.date()), [])
        self.assertEqual(errors("date: 2026-12-11\n", today=now.date()), [])
        self.assertEqual(len(errors("date: 2026-12-12\n", today=now.date())), 1)
        # the expiry date stays judged by the day, today counting as expired
        self.assertEqual(len(errors("expiryDate: 2026-12-11T23:00:00+08:00\n", today=now.date(), now=now)), 1)
        # run() passes the moment along, and gather_facts reads one clock for both
        found = lint.run([page("context/a.md", "---\ntitle: t\ndescription: d\npublishDate: 2026-12-11T04:01:00+08:00\n---\n")],
                         facts(today=now.date(), now=now))
        self.assertEqual(len([item for item in checks(found, "front-matter") if item.level == "ERROR"]), 1)

    def test_flow_brackets_close_with_their_own_kind(self) -> None:
        wrong = "方括号和花括号对不上：用哪种括号开头，就要用同一种括号闭合；括号本身是文字时，给那一项加引号"
        for extra, line in (("keywords: [one, two}\n", 4), ("x: {a: 1]\n", 4), ("x: [one, [two}]\n", 4),
                            ("x: {a: [1, 2}}\n", 4), ("x: [one,\n  two}\n", 5),
                            # hugo v0.171.0 stops on these as well (run on 2026-12-11)
                            ('x: ["a"}, b]\n', 4), ("x: [[a]}, b]\n", 4), ("x: {a: ], b: 1}\n", 4),
                            ("x: [a, {b: 1], c}]\n", 4), ("x: {a: [1, 2]]}\n", 4),
                            # it builds these with the bracket as text; the lint asks for quotes all the same
                            ("x: [a, b}, c]\n", 4), ("x: {a: 1], b: 2}\n", 4),
                            # one slip, one message: what is left of the value is not read as lines of its own
                            ("x: [one,\n  two}\n  ]\nweight: 1\n", 5)):
            self.assertEqual(self.front_errors(extra), [(line, wrong)], extra)
        for extra in ("x: [one, two]\n", "x: {a: 1}\n", "x: [a, {b: 1}]\n", 'x: ["]", b]\n', "x: [']', '}']\n",
                      "x: [one,\n  two]\n", "x: {a: '[', b: \"{\"}\n", 'x: [a, "b}", c]\n',
                      # a comment inside a value that runs over lines is no part of it, brackets and all
                      "x: [a,   # one [\n  b]\n", "x: [a,   # one }\n  b]\n", "x: [a,\n  # whole line ]\n  b]\n",
                      "x: [a, b]   # ok }\n", "x: [a#b, c]\n"):
            self.assertEqual(self.front_errors(extra), [], extra)
        self.assertEqual(self.front_errors("x: [a, #b]\n"), [(4, "方括号或花括号没有闭合")])     # the comment took the bracket

    def test_keys_are_written_plainly(self) -> None:
        # a top-level line is `key: value` with a plain or quoted key. The rest of what YAML allows in front of
        # the colon is refused, the forms hugo v0.171.0 builds ("? a" + ": b", "&a k: v") along with the ones
        # that stop it (a list, a map or an alias as the key).
        for extra, expected in (
            ("[a]: b\n", [(4, "[")]), ("{a: 1}: b\n", [(4, "{")]), (": b\n", [(4, ":")]),
            ("? a\n: b\n", [(4, "?")]), ("? a\n  b\n: c\n", [(4, "?")]), ("? [a]\n: b\n", [(4, "?")]),
            ("?\n  - a\n: b\n", [(4, "?")]), ("? a\nx: 1\n: c\n", [(4, "?"), (6, ":")]),
            ("&a k: v\n", [(4, "&")]), ("&x [a]: b\n", [(4, "&")]), ("!!str k: v\n", [(4, "!")]),
            ("x: &a k\n*a: b\n", [(5, "*")]), ("&a k:\n  date: tbd\nweight: 1\n", [(4, "&")]),
        ):
            got = self.front_errors(extra)
            self.assertEqual([(line, message[5]) for line, message in got], expected, extra)
            self.assertTrue(all(message.startswith("这一行以「") and "键用普通文字" in message for _, message in got), extra)
        # a key that only starts with such a letter, a quoted key, and an anchor or a list below the top level
        # (left to Hugo) are not touched
        for extra in ("?a: b\n", '"? a": b\n', "'[a]': b\n", "x:\n  &a k: v\n", "x:\n  - [a, b]\n", "x:\n- [a, b]\n"):
            self.assertEqual(self.front_errors(extra), [], extra)

    def test_merged_and_descriptive_wording(self) -> None:
        cases = {
            # merged, said with the verbs the waiting words use
            "#1170 合入主干了": [(1170, "merged")], "#1170 已经合入主干": [(1170, "merged")], "#1170 已并入主干": [(1170, "merged")],
            "#1170 已进主干": [(1170, "merged")], "#1170 已经进了主干": [(1170, "merged")], "#1170 已落主干": [(1170, "merged")],
            "#1170 并入了主干": [(1170, "merged")], "#1170 已被合并入主干": [(1170, "merged")], "#1170 被合入主干": [(1170, "merged")],
            "#1170 合进了主干": [(1170, "merged")], "#1170 早就合并了": [(1170, "merged")],
            "#1170 合入主干了，未并入的还有 #1172": [(1170, "merged"), (1172, "")],
            "#1170 进了主干，没进主干的是 #1172": [(1170, "merged"), (1172, "pending")],
            # a waiting word that describes something else is not a claim about the number
            "#1170（A5）合入后，A6 还没合入": [(1170, "")], "#1170 修的是未合入主干时的回滚问题": [(1170, "")],
            "#1170 修复「尚未入主干的提交被统计」": [(1170, "")], "#1170 让体检识别未合入的 PR": [(1170, "")],
            "#1170 给体检加了「没进主干」的说法": [(1170, "")], "PR #1170 把「未合入」「待并入」也算作待合并": [(1170, "")],
            "#1170 处理没合入的分支": [(1170, "")], "#1170 清理了未并入主干的旧分支": [(1170, "")],
            "#1170 删掉未落主干的草稿": [(1170, "")], "#1170 合并了，A6 没合入前不能开工": [(1170, "")],
            "#1170 收录未合入说法": [(1170, "")], "#1201 收录了“未合入”的写法": [(1201, "")],
            "#1201 改了「没进主干」的判定，已合入": [(1201, "merged")],
            # ... while the claims themselves still count
            "#1201 没合入，等 A5": [(1201, "pending")], "#1201 还没进主干": [(1201, "pending")],
            "#1201（A5 合入后补，26 张）未合入": [(1201, "pending")], "未合入的 #1172 和已合入的 #1170": [(1172, "pending"), (1170, "merged")],
            "| A6 | #1201 | 未合入 | 等 A5 |": [(1201, "pending")], "#1201 待合并，合并后再起 A6": [(1201, "pending")],
            # a merge verb used as a noun or a plan does not end the claim, and a waiting word said of the number
            # (only a copula or an adverb in front of it) is a claim even when a noun follows it
            "#1150 改了合并脚本，尚未合并": [(1150, "pending")], "#1150 修了合并冲突，还没合入": [(1150, "pending")],
            "#1150 评审通过后再合并，目前在途": [(1150, "pending")], "#1150 计划周五合并，现仍待评审": [(1150, "pending")],
            "#1150 是还没合并的 PR": [(1150, "pending")], "#1150 目前是待合并的状态": [(1150, "pending")],
            "#1150 未合并的原因是缺标签": [(1150, "pending")], "#1150 尚未合并时不要发布": [(1150, "pending")],
            "#1150：未合入主干的修复": [(1150, "pending")], "#1150 没合进主干": [(1150, "pending")],
            # ... while one that names a kind of thing after another verb describes it
            "#1146 让体检识别未合入 PR 与未并入主干分支": [(1146, "")], "#1147 统计未合入 PR 的数量": [(1147, "")],
            "#1150 给在途的 PR 加标签": [(1150, "")],
            # ... but with no verb that acts on it, a waiting word in front of a noun is still said of the number
            "#1150 这个在途的 PR 要先看": [(1150, "pending")], "#1150 作为待合并的 PR 保留": [(1150, "pending")],
            "#1150 仍有待合并的改动": [(1150, "pending")],
            # a merge still to come, or one with an object, does not end the claim
            "#1150 合入后需要回归，现在待评审": [(1150, "pending")], "#1150 合入了两个修复，尚未合并": [(1150, "pending")],
            "#1150 合并之后再发版，目前未合入": [(1150, "pending")],
            # "在途" is also said of orders and money: a waiting word only where it ends its clause or names a pull request
            "规划 #45 去掉了在途科目，冻结金额直接转出金。": [(45, "")], "#1150 让在途订单不再重复结算": [(1150, "")],
            "#1150 新增在途订单统计": [(1150, "")], "#1150 在途订单页改版": [(1150, "")],
            "| A4 | 在途订单补偿 | #1150 | 完成 |": [(1150, "")], "#1150 修复了待合并队列的排序": [(1150, "")],
            "#1150 在途": [(1150, "pending")], "#1150 在途中": [(1150, "pending")], "#1150（在途）": [(1150, "pending")],
            "#1148、#1151 在途，等评审": [(1148, "pending"), (1151, "pending")], "#1150 是在途 PR": [(1150, "pending")],
            "| A6 | #1150 | 在途 | 等 A5 |": [(1150, "pending")],
            # "合并后" that closes its clause tells of a merge that has happened; with more words after it, of one to come
            "#1170 合并后，A6 可以开工": [(1170, "")], "规划 #46 合并后，主干 CI 全绿。": [(46, "")],
            "#1150 合并后，在途 PR 只剩 #1151": [(1150, ""), (1151, "")], "| 发布 | #1150 合并后 |": [(1150, "")],
            "#1150 合并后需要回归": [(1150, "pending")], "#1150 合并后再发布": [(1150, "pending")],
            "#1150 合并前不要发布": [(1150, "pending")], "A6 在 #1150 合并之后开工": [(1150, "pending")],
            # ... and so does a merge told as a point in time: "合并后" / "合并前" wait only for what is still to be done
            "回写随规划 PR #53 于 12-07 合并，合并后主干 `ed441dc`。": [(53, "merged")], "#54 于 2026-12-10 17:14 合并": [(54, "merged")],
            "#46 合并后主干全绿。": [(46, "")], "#48 合并后的主干是 `7acc992`。": [(48, "")], "#1170 合并后在主干上验过。": [(1170, "")],
            "| PR #49 回写看板校验无告警 | 已实际运行 | 合并前跑的看板校验与扫描 |": [(49, "")], "#49 合并之前已跑过体检。": [(49, "")],
            "#48 合并前的主干是 `abc1234`。": [(48, "")], "#48 合并前后的主干对比见下表。": [(48, "")],
            "已写，在 PR #48 → 合并前撤回，改由 §1.8 后台入口": [(48, "")],
            "#1150 合并前先跑一遍回归": [(1150, "pending")], "#1150 合并之后开工": [(1150, "pending")],
            "在 PR #48 合并进主干之前，**不视为已生效放行项**": [(48, "pending")], "#49 合并前，测试都跑过": [(49, "")],
            "属于尚未合并的 [PR #48](https://example.invalid/pull/48)": [(48, "pending")], "契约 CT-24zzu（#324）已先合并": [(324, "merged")],
            "#1150 计划于 12-15 合并": [(1150, "")], "#1150 于 12-12 合并前不要动，仍未合并": [(1150, "pending")],
            # "等 … 合并" waits; "等 … 后已合并" tells of a merge that came
            "#48 等 CI 全绿后已合并。": [(48, "merged")], "#48 等两轮评审收口后合并了。": [(48, "")],
            # "评审中" is a state where it ends its clause, not where it tells what a review found
            "#48 评审中提出的三条意见都已处理，12-03 已合并。": [(48, "merged")], "#48 评审中发现的问题已在合并前修掉。": [(48, "")],
            "PR #48 评审中 Codex 提了两条 P1，均已修复后合并。": [(48, "")], "在 #48 的评审中，Codex 提出三条意见": [(48, "")],
            "#1150 评审中": [(1150, "pending")], "#1150 仍在评审中，等 Codex": [(1150, "pending")], "评审中的 #1150": [(1150, "pending")],
            "| A6 | #1150 | 评审中 | 等 A5 |": [(1150, "pending")],
            # "在途" written onto the words that act on it is a state of money
            "#48 把余额拆成可用与在途。": [(48, "")], "#48 新增余额状态：在途。": [(48, "")], "#3341 修了订单在途，": [(3341, "")],
            "#1150 让提现金额先记为在途，打款成功再扣。": [(1150, "")], "#48 改的是提现在途，已合并。": [(48, "merged")],
            "#1150 修复提现回调 在途": [(1150, "pending")], "#1150 修复完成，状态：在途": [(1150, "pending")],
            "#1150 修了两处 仍在途": [(1150, "pending")], "#1150 对应的 PR 在途": [(1150, "pending")],
            # short and English ways of saying it
            "#1150 还没合": [(1150, "pending")], "#1150 还没合，等评审": [(1150, "pending")], "#1150 还没合适的评审人": [(1150, "")],
            "#1150 not merged yet": [(1150, "pending")], "#1150 not yet merged": [(1150, "pending")],
            "#1150 is unmerged": [(1150, "pending")], "#1150 merged": [(1150, "merged")],
        }
        for line, expected in cases.items():
            self.assertEqual(lint.pr_claims(line), expected, line)
        text = GOOD_REPORT + "\n- 规划 PR #49 让体检识别未合入的 PR。\n- 代码 PR #1142 清理了未并入主干的旧分支。\n- 代码 PR #1143 合入主干了。\n"
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "pending-pr"), [])
        # sentences of this shape stand in the site's own pages: none of them says the pull request is still open
        told = ("| 代码基线与 PR | 回写随规划 PR #49 于 12-07 合并，合并后主干 `ed441dc` |", "| PR #49 回写看板校验无告警 | 已实际运行 | 合并前跑的看板校验与扫描 |",
                "- 规划 PR #49 评审中提出的三条意见都已处理。", "- 规划 PR #49 等 CI 全绿后已合并。", "- 规划 PR #49 把余额拆成可用与在途。")
        text = GOOD_REPORT + "\n" + "\n".join(told) + "\n"
        self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", text), merged_plan={49}), "pending-pr"), [])
        lines = ("- 代码 PR #1142 是还没合并的 PR。", "- 代码 PR #1143 改了合并脚本，尚未合并。", "- 代码 PR #1144 目前是待合并的状态。",
                 "- 代码 PR #1145 计划周五合并，现仍待评审。", "- 代码 PR #1146 让体检识别未合入 PR 与未并入主干分支。",
                 "- 代码 PR #1147 统计未合入 PR 的数量。")
        text = GOOD_REPORT + "\n" + "\n".join(lines) + "\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text), merged_code=set(range(1140, 1150))), "pending-pr")
        self.assertEqual([(item.level, item.message[:11]) for item in found],
                         [("WARN", f"写着 #{number} 还没") for number in (1142, 1143, 1144, 1145)])

    def test_a_report_copied_from_the_template_is_caught(self) -> None:
        import tempfile
        stub = ("---\ntitle: 模板\n---\n\n> [!IMPORTANT] 结论先行\n> 写结论。\n\n| 维度 | 推荐 |\n| --- | --- |\n| 路径 | 甲 |\n\n"
                "```mermaid\nflowchart TD\n  A --> B\n```\n\n## 反向质疑 {#devil-advocate}\n\n"
                "> [!WARNING] 防认知投降强制自问（严禁留空或只写「暂无风险」）\n> 1. **未验证假设**：依赖了哪些前提？\n\n"
                "## 证据边界：已实测 vs 仅静态推断 {#evidence-split}\n\n| 验证项 | 已实测 | 仅推断 |\n| --- | --- | --- |\n"
                "| 示例：核心接口与构建 | 记录命令 | 标出分支 |\n")
        # The conclusion is written; the two sections below are the template's (its conclusion is checked further on).
        copied = stub.replace("---\ntitle: 模板\n---\n", "---\ntitle: t\ndescription: d\ndate: 2026-12-02\ndoc_status: 现行\n---\n") \
            .replace("> 写结论。", "> 回调格式未经真机验证，暂不放行。")
        saved = lint.TEMPLATE
        try:
            with tempfile.TemporaryDirectory() as tmp:
                lint.TEMPLATE = Path(tmp) / "report-template.md"
                lint.TEMPLATE.write_text(stub, encoding="utf-8")
                found = checks(self.run_pages(page("devlog/reports/20261202-x.md", copied)), "required")
                self.assertEqual([item.message[:12] for item in found], ["「反向质疑」一节还是模板", "「证据边界」的表格只有模"])
                # one line of its own in each section is enough
                own = copied.replace("> 1. **未验证假设**", "> 支付回调在 staging 没跑过。\n> 1. **未验证假设**") \
                    .replace("| 示例：核心接口与构建 | 记录命令 | 标出分支 |", "| 示例：核心接口与构建 | 记录命令 | 标出分支 |\n| 构建 | 跑过 | 无 |")
                self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", own)), "required"), [])
                # the prompts with bold removed, another callout type, or only a shortened callout title are still the template
                for changed in (copied.replace("**", ""), copied.replace("[!WARNING]", "[!CAUTION]"),
                                copied.replace("> 1. **未验证假设**：依赖了哪些前提？\n", "")
                                .replace("（严禁留空或只写「暂无风险」）", "（严禁留空）"),
                                copied.replace("依赖了哪些前提", "依赖哪些前提")):
                    found = checks(self.run_pages(page("devlog/reports/20261202-x.md", changed)), "required")
                    self.assertEqual([item.message[:12] for item in found][:1], ["「反向质疑」一节还是模板"], changed)
                # a prompt kept with the answer written after it is an answer, however short
                answered = copied.replace("> 1. **未验证假设**：依赖了哪些前提？", "> 1. **未验证假设**：依赖了哪些前提？缺真机回归。") \
                    .replace("| 示例：核心接口与构建 | 记录命令 | 标出分支 |", "| 构建 | 跑过 | 无 |")
                self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", answered)), "required"), [])
                # ... and so is an answer written into the prompt's own sentence
                worded = answered.replace("> 1. **未验证假设**：依赖了哪些前提？缺真机回归。", "> 1. **未验证假设**：依赖了尚未在真实环境验证的回调格式。")
                self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", worded)), "required"), [])
                # a conclusion left as the template's prompt is caught too
                prompt = copied.replace("> 回调格式未经真机验证，暂不放行。", "> 写结论。")
                found = checks(self.run_pages(page("devlog/reports/20261202-x.md", prompt)), "required")
                self.assertEqual([item.message[:12] for item in found][:1], ["结论提示块还是模板里的提"])
                self.assertEqual(found[0].line, 8)                  # the line of the callout
                # the template page itself is not held to it
                self.assertEqual(checks(self.run_pages(page("devlog/reports/report-template.md", copied)), "required"), [])
                # a template that cannot be read switches only this comparison off
                lint.TEMPLATE = Path(tmp) / "missing.md"
                self.assertEqual(checks(self.run_pages(page("devlog/reports/20261202-x.md", copied)), "required"), [])
        finally:
            lint.TEMPLATE = saved
        # a line is the template's while fewer than four of its letters are its own: a word changed in a prompt is
        # still the prompt, an answer that borrows the prompt's sentence is an answer
        prompt = {lint.bare_text("2. **最坏失效场景**：如果该假设在线上不成立，会造成什么资金、数据或用户体验损失？")}
        for line, same in (("2. **最坏失效场景**：如果该假设在线上不成立，会造成什么资金、数据或体验损失？", True),
                           ("2. 最坏失效场景：如果这假设在线上不成立，会造成什么资金、数据或用户体验损失", True),
                           ("如果该假设在线上不成立", True),
                           ("2. **最坏失效场景**：如果该假设在线上不成立，会造成用户重复入账。", False),
                           ("2. **最坏失效场景**：如果该假设在线上不成立，提现会打给错的人。", False)):
            self.assertIs(lint.from_template(line, prompt, True), same, line)
        # the repository's own template, copied as it is, fails on its conclusion and on both sections
        if saved.is_file():
            body = saved.read_text(encoding="utf-8").split("\n---\n", 1)[1]
            real = "---\ntitle: t\ndescription: d\ndate: 2026-12-02\ndoc_status: 现行\n---\n" + body
            found = checks(self.run_pages(page("devlog/reports/20261202-x.md", real)), "required")
            self.assertEqual(len(found), 3, [item.message for item in found])
            self.assertTrue(found[0].message.startswith("结论提示块还是模板里的提示语"), found[0].message)

    def test_mandatory_blocks_are_read_the_way_they_render(self) -> None:
        def required(text: str):
            return [item.message for item in checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "required")]

        evidence = "| 验证项 | 已实测 | 仅推断 |\n| --- | --- | --- |\n| 构建 | 跑过 | 无 |\n"
        self.assertEqual(required(GOOD_REPORT.replace(evidence, "> [!NOTE] 区分\n> | 项 | 实测 |\n> | --- | --- |\n> | x | y |\n")), [])
        self.assertEqual(required(GOOD_REPORT.replace("```mermaid", "~~~mermaid").replace('"]\n```', '"]\n~~~')), [])
        self.assertEqual(required(GOOD_REPORT.replace("> [!IMPORTANT]", "> [!important]")), [])
        self.assertEqual(required(GOOD_REPORT.replace("| --- | --- | --- |\n| 路径", "|:--|--:|:-:|\n| 路径")), [])
        self.assertEqual(required(GOOD_REPORT.replace("| 维度 | 推荐 | 备选 |\n| --- | --- | --- |\n| 路径 | 甲 | 乙 |",
                                                      "维度 | 推荐\n-- | --\n路径 | 甲")), [])
        setext = GOOD_REPORT.replace("## 反向质疑：如果思路错了，最可能在哪翻车？ {#devil-advocate}", "反向质疑\n--------")
        self.assertEqual(required(setext), [])
        # a callout title that is a whole sentence says something; a short title or a question does not
        doubt = "未验证的假设写在这里。"
        self.assertEqual(required(GOOD_REPORT.replace(doubt, "> [!WARNING] 假设 A 未验证，最坏情况是资金错账")), [])
        for title in ("防认知投降强制自问", "如果思路错了，最可能在哪个环节翻车？"):
            self.assertEqual(required(GOOD_REPORT.replace(doubt, f"> [!WARNING] {title}")), ["「反向质疑」一节只有标题，没有内容"], title)
        self.assertEqual(required(GOOD_REPORT.replace(doubt, "<!-- 待补 -->")), ["「反向质疑」一节只有标题，没有内容"])
        # a diagram shown as an example inside a longer fence is not a diagram
        example = GOOD_REPORT.replace("```mermaid\nflowchart TD\n", "````md\n```mermaid\nflowchart TD\n").replace('"]\n```', '"]\n```\n````')
        self.assertEqual(required(example), ["没有 Mermaid 图"])

    def test_links_in_angle_brackets_and_written_ids(self) -> None:
        target = page("devlog/workflow.md", "---\ntitle: t\ndescription: d\n---\n## 标题 {#规则}\n\n## 二 {#zz .cls}\n\n## 三 {.cls #yy}\n")
        text = ("---\ntitle: t\ndescription: d\n---\n[a](</devlog/workflow/>) [b](</devlog/workflow/#规则>) [c](/devlog/workflow/#zz)\n"
                "[d](/devlog/workflow/#yy \"标题\") [e](/devlog/workflow/#标题) [f](</devlog/gone/>) [g](/devlog/workflow/ (title))\n"
                "[h](/devlog/gone2/ (title)) [i](/devlog/gone3/ 'title')\n")
        found = checks(self.run_pages(page("context/a.md", text), target), "link")
        self.assertEqual([(item.level, item.message.split("：")[1]) for item in found],
                         [("WARN", "/devlog/workflow/#标题"), ("ERROR", "/devlog/gone/"), ("ERROR", "/devlog/gone2/"),
                          ("ERROR", "/devlog/gone3/")])
        # the Markdown twin of a change record inside the window leaves the site with it
        windowed = {"/decisions/changes/2026-12/20261210-x/": "docs/changes/20261210-x.md"}
        urls = {"/decisions/changes/2026-12/20261210-x/"}
        twin = "---\ntitle: t\ndescription: d\n---\n见 [单页](/decisions/changes/2026-12/20261210-x/index.md)。\n"
        found = checks(self.run_pages(page("devlog/workflow.md", twin), known_urls=urls, windowed=windowed), "link")
        self.assertEqual([(item.level, "14 天窗口" in item.message) for item in found], [("WARN", True)])

    def test_angle_bracket_text_the_browser_reads_as_a_tag(self) -> None:
        def raw(body: str):
            found = checks(self.run_pages(page("context/a.md", "---\ntitle: t\ndescription: d\n---\n" + body)), "raw-html")
            return [(item.level, item.line, item.message.split("」")[0][1:]) for item in found]

        # a placeholder outside backticks is an element the browser does not know: its text never shows
        self.assertEqual(raw("开关 watch.enabled.<platform>=on\n"), [("ERROR", 5, "<platform>")])
        self.assertEqual(raw("# 交接 <YYYY-MM-DD HH:MM>\n"), [("ERROR", 5, "<YYYY-MM-DD HH:MM>")])
        self.assertEqual(raw("第 <n> 次，见 </done>\n"), [("ERROR", 5, "</done>"), ("ERROR", 5, "<n>")])      # in the order findings are listed
        # a real element name used as a placeholder: opened, never closed, or a void element with nothing in it
        self.assertEqual(raw("键 error.<code>\n\n后面的字\n"), [("ERROR", 5, "<code>")])
        self.assertEqual(raw("填 <input> 和 <link>\n"), [("ERROR", 5, "<input>"), ("ERROR", 5, "<link>")])
        self.assertIn("没有对应的 </code>", checks(self.run_pages(page("context/a.md", "---\ntitle: t\n---\n键 error.<code>\n")), "raw-html")[0].message)
        # HTML that is meant, text that is no tag, and code are left alone
        for body in ("一行<br>两行<br/>三行 <hr>\n", "<details>\n<summary>展开</summary>\n\n正文\n\n</details>\n",
                     '<img src="a.png" alt="图"> <a id="x"></a> <span class="k">字</span> <kbd>Ctrl</kbd>\n',
                     "<ul>\n<li>一\n<li>二\n</ul>\n<table><tr><td>格<td>格</table>\n",
                     "键 `error.<code>` 和 ``a`<n>`` 在反引号里\n", "```\npath/<platform>/\n```\n", "~~~text\n<n>\n~~~\n",
                     "分支 task/<编号>，仓库 <a / b / c>，a < b > c，x<=y，1<2\n", "见 <https://example.com/a> 和 <me@example.com>\n",
                     "转义 \\<n> 与 &lt;n&gt;\n", "{{<source-bar>}} {{< card >}}\n", "<!-- <n> 注释 -->\n",
                     "<!--\n多行 <n>\n-->\n正文\n", "[a](</devlog/workflow/>)\n", "<code>a</code> 与 <code>b</code>\n"):
            self.assertEqual(raw(body), [], body)
        # a comment closed on a later line hides only what is inside it
        self.assertEqual(raw("<!-- 开头\n结束 --> 第 <n> 次\n"), [("ERROR", 6, "<n>")])
        # two opened, one closed: the one left open is reported
        self.assertEqual(raw("<code>a</code>\n\n键 x.<code>\n"), [("ERROR", 7, "<code>")])
        # what Hugo renders as code or as a link is left alone: a fence inside a quote or a callout, an indented
        # code block, a code span that runs over a line break, a link target in angle brackets, an inline drawing
        for body in ("> [!NOTE] 写法\n> ```text\n> convert.enabled.<platform>\n> ```\n> 正文\n",
                     "> > ~~~\n> > <n>\n> > ~~~\n", "正文\n\n    List<String> items = load();\n\n    <n>\n正文\n",
                     "\tpath/<platform>/\n", "```\na\n```\n    <n>\n", "跨行代码 `convert.enabled.\n<platform>` 结束\n",
                     "> 引用里 `a\n> <b>` 跨行\n", "[说明](<my file.md>) 结束，[另一个](<a b.md> \"标题\")\n",
                     '图标 <svg width="10" height="10"><circle cx="5" cy="5" r="4"/></svg> 结束\n',
                     "<svg>\n<path d=\"M0 0\"/>\n</svg>\n", "<script>\nif (a<b>c) {}\n</script>\n"):
            self.assertEqual(raw(body), [], body)
        # ... but not what only looks like it: the quote that held a fence is over, the indented line carries a
        # paragraph on or belongs to a list item, the backticks pair another way, the drawing is never closed
        self.assertEqual(raw("> ```text\n> a\n后面第 <n> 次\n"), [("ERROR", 7, "<n>")])
        self.assertEqual(raw("正文\n    <platform> 续行\n"), [("ERROR", 6, "<platform>")])
        self.assertEqual(raw("- 列表\n\n    第 <n> 次\n"), [("ERROR", 7, "<n>")])
        self.assertEqual(raw("1. 列表\n\n    第 <n> 次\n\n# 标题\n\n    <m>\n"), [("ERROR", 7, "<n>")])
        self.assertEqual(raw("用 ` 表示\n见 `x.<n>` 的说明\n"), [("ERROR", 6, "<n>")])     # the first two backticks pair
        self.assertEqual(raw("用 ` 表示\n\n见 `x.<n>` 的说明\n"), [])                      # another paragraph: they do not
        self.assertEqual(raw("- 用 ` 表示\n- 见 <n> 和 ` 号\n"), [("ERROR", 6, "<n>")])      # nor from one list item to the next
        self.assertEqual(raw("| 用 ` 表示 |\n| --- |\n| 见 <n> 和 ` 号 |\n"), [("ERROR", 7, "<n>")])     # nor from one table row to the next
        self.assertEqual(raw("| 用 ` 表示 |\n| 见 <n> 和 ` 号 |\n"), [])            # no delimiter row: a paragraph, and they pair
        self.assertEqual(raw("图标用 <svg> 写，第 <n> 次\n"), [("ERROR", 5, "<n>"), ("ERROR", 5, "<svg>")])
        # <head>, <body> and <html> are dropped by the browser wherever they stand in a page
        self.assertEqual(raw("在 <head> 里加一行，不要动 <body> 和 </html>\n"),
                         [("ERROR", 5, "</html>"), ("ERROR", 5, "<body>"), ("ERROR", 5, "<head>")])
        # an element HTML lets you leave unclosed, bare in the middle of a sentence, is a word that will not show
        self.assertEqual(raw("段落要用 <p> 包起来，列表项用 <li> 写\n"), [("ERROR", 5, "<li>"), ("ERROR", 5, "<p>")])
        self.assertEqual(raw("- 传 <option> 参数\n> 每行是一个 <tr>\n"), [("ERROR", 5, "<option>"), ("ERROR", 6, "<tr>")])
        self.assertIn("一句话中间", checks(self.run_pages(page("context/a.md", "---\ntitle: t\n---\n写 <li> 标签\n")), "raw-html")[0].message)
        for body in ("<p>段落\n", '文字 <p align="center">居中\n', "文字 <p>段落</p>\n", "- <li> 开头的一行\n",
                     "<dl><dt>词<dd>义</dl>\n", "<div>第一段<p>第二段</div>\n", "| <ul><li>a<li>b</ul> | 格 |\n"):
            self.assertEqual(raw(body), [], body)
        # a comment that opens a line and is never closed hides everything after it; inside a sentence it is text
        self.assertEqual(raw("正文\n\n<!-- 忘了结束\n后面第 <n> 次\n"), [("ERROR", 7, "<!--")])
        self.assertEqual(raw("以 <!-- 开头的写法\n第 <n> 次\n"), [("ERROR", 6, "<n>")])
        self.assertEqual(raw("以 <!-- 开头\n\n第 <n> 次，以 --> 结束\n"), [("ERROR", 7, "<n>")])      # two paragraphs: no comment
        # a comment is over at its first "-->", fence or not: the fence after it opens a code block
        self.assertEqual(raw("<!-- 开头\n\n第 <n> 次\n\n```\n-->\n```\n--> 之后第 <m> 次\n"), [])
        self.assertEqual(raw("<!-->\n\n正文 <n>\n"), [("ERROR", 7, "<n>")])            # "<!-->" is a whole comment
        # the description is rendered as Markdown too (page lead, section cards)
        described = self.run_pages(page("context/a.md", "---\ntitle: t\ndescription: 按平台开关 x.<platform> 放量\n---\n正文\n"))
        self.assertEqual([(item.line, item.message.split("，")[0]) for item in checks(described, "raw-html")],
                         [(3, "description 里的「<platform>」写在反引号外面")])
        folded = "---\ntitle: t\ndescription: >-\n  第一行\n  第 <n> 次\nweight: 3\n---\n第 `<n>` 次\n"
        self.assertEqual([item.line for item in checks(self.run_pages(page("context/a.md", folded)), "raw-html")], [5])
        fine = page("context/a.md", "---\ntitle: 第 <n> 次\ndescription: \"开关 `x.<platform>` 放量，a < b\"\n---\n正文\n")
        self.assertEqual(checks(self.run_pages(fine), "raw-html"), [])

        # each of these was rendered with Hugo 0.171 through `.Description | markdownify` on 2026-12-11
        def described_lines(front: str):
            got = self.run_pages(page("context/a.md", f"---\ntitle: t\n{front}---\n\n正文\n"))
            return [(item.line, item.message.split("」")[0].split("「")[1]) for item in checks(got, "raw-html")]

        # a block scalar may hold blank lines, and YAML takes its indentation off before Markdown reads it
        self.assertEqual(described_lines("description: >-\n  第一行\n\n  第三行 <n>\n"), [(6, "<n>")])
        self.assertEqual(described_lines("description: |\n    第一段\n\n    第二段 <n>\n"), [(6, "<n>")])
        self.assertEqual(described_lines("description: |\n\n  开头空行 <n>\n"), [(5, "<n>")])
        self.assertEqual(described_lines("description: |\n  正文\n\n      缩进代码 <n>\n"), [])
        self.assertEqual(described_lines("description:\n  下一行才开始 <n>\nweight: 3\n"), [(4, "<n>")])
        self.assertEqual(described_lines("description: '第一行\n\n  空行后 <n>'\n"), [(5, "<n>")])
        # a comment is no part of the value, and "#" inside a word is no comment
        self.assertEqual(described_lines("description: 说明文字 # 以后补 <n>\n"), [])
        self.assertEqual(described_lines("description: \"说明文字\" # 以后补 <n>\n"), [])
        self.assertEqual(described_lines("description: '说明 <n> 文字' # 备注 <m>\n"), [(3, "<n>")])
        self.assertEqual(described_lines("description: >- # 注释 <n>\n  正文 <m>\n"), [(4, "<m>")])
        self.assertEqual(described_lines("description: 说明#不是注释 <n>\n"), [(3, "<n>")])
        # the key is read the way Hugo reads it: quoted or in another case it is the same key, and anchors and
        # tags in front of the value are no part of the text
        for key in ("'description'", '"description"', "Description", "DESCRIPTION", "description "):
            self.assertEqual(described_lines(f"weight: 3\n{key}: 占位 <platform> 在这里\n"), [(4, "<platform>")], key)
        self.assertEqual(described_lines("'description': >-\n  第一行\n  第 <n> 次\n"), [(5, "<n>")])
        self.assertEqual(described_lines("Description: &d !!str '说明 <n>' # 备注 <m>\n"), [(3, "<n>")])
        # a description nested under another key is not the page's
        self.assertEqual(described_lines("description: d\nparams:\n  description: 占位 <n>\n"), [])
        self.assertEqual(described_lines("params:\n  description: 占位 <n>\n"), [])
        self.assertEqual(described_lines("'a: description': 占位 <n>\n"), [])
        # nor is a line that only looks like the key, inside another key's value
        self.assertEqual(described_lines("title2: |\n  x\n  description: <n>\n"), [])
        self.assertEqual(described_lines("title2: \"x\ndescription: <n>\"\n"), [])
        # a list or a map is no text, and an alias is read as the value its anchor marks
        self.assertEqual(described_lines("description: [a, <n>]\n"), [])
        self.assertEqual(described_lines("description: {a: <n>}\n"), [])
        self.assertEqual(described_lines("x: &d 说明 <n>\ndescription: *d\n"), [(4, "<n>")])
        self.assertEqual(described_lines("x: &d |\n  说明 <n>\ndescription: *d\n"), [(5, "<n>")])

    def test_raw_html_is_read_the_way_hugo_renders_it(self) -> None:
        """Every case here was rendered with Hugo 0.171 and the site's Markdown settings on 2026-12-11: the tags
        listed are the ones that reached the page as HTML, the others came out as code, as a link or as text."""
        def raw(body: str):
            found = checks(self.run_pages(page("context/a.md", "---\ntitle: t\ndescription: d\n---\n" + body)), "raw-html")
            return [(item.line, item.message.split("」")[0][1:]) for item in found]

        # Markdown is not read inside an HTML block: a block-level element, or one tag alone on its line, opens a
        # block that runs to the next blank line, and backticks in it are backticks
        self.assertEqual(raw("<details>\n<summary>键 `x.<n>`</summary>\n\n正文 `<m>`\n\n</details>\n"), [(6, "<n>")])
        self.assertEqual(raw("- 项\n\n  <details>\n  <summary>`<n>`</summary>\n\n  `<m>`\n\n  </details>\n"), [(8, "<n>")])
        self.assertEqual(raw("<div>`x.<n>`</div>\n"), [(5, "<n>")])
        advice = checks(self.run_pages(page("context/a.md", "---\ntitle: t\n---\n<div>`x.<n>`</div>\n")), "raw-html")[0].message
        self.assertIn("反引号不起作用", advice)                # backticks are already there: say what does help
        self.assertIn("&lt;", advice)
        self.assertEqual(raw("<table>\n<tr><td>`<n>`</td></tr>\n</table>\n"), [(6, "<n>")])
        self.assertEqual(raw("<n>\n`<m>`\n\n`<k>`\n"), [(5, "<n>"), (6, "<m>")])
        self.assertEqual(raw("<br>\n`<n>`\n"), [(6, "<n>")])
        self.assertEqual(raw("<pre>\n`<n>`\n\n`<m>`\n</pre>\n`<k>`\n"), [(6, "<n>"), (8, "<m>")])       # <pre> runs to </pre>
        self.assertEqual(raw("<!-- 注释 --> `<n>`\n"), [(5, "<n>")])                 # the rest of a comment's last line too
        self.assertEqual(raw("> <div>\n> `<n>`\n`<m>`\n"), [(5, "<div>"), (6, "<n>")])      # the block ends with its quote
        # ... but a tag that follows text opens no block, and inside a table cell Markdown is read
        self.assertEqual(raw("正文\n<n>\n`<m>`\n"), [(6, "<n>")])
        for body in ("正文 <div>`<n>`</div>\n", '<a href="x">`<n>`</a>\n', "<!-- 注释 -->\n`<n>`\n",
                     "| a |\n| --- |\n| <details><summary>`<n>`</summary>x</details> |\n"):
            self.assertEqual(raw(body), [], body)
        # backticks: an escaped one is text, a line that opens with a span is no fence, a span ends at its cell
        self.assertEqual(raw("\\`<n>\\`\n"), [(5, "<n>")])
        self.assertEqual(raw("```` ```<n>``` ```` 之后 <m>\n\n下一段 <k>\n"), [(5, "<m>"), (7, "<k>")])
        self.assertEqual(raw("```<n>``` 之后 <m>\n\n下一段 <k>\n"), [(5, "<m>"), (7, "<k>")])
        self.assertEqual(raw("| a | b | c |\n| --- | --- | --- |\n| `x | <n>` | 格 |\n"), [(7, "<n>")])
        for body in ("`a <n>\\` 之后\n", "~~~ `x`\n<n>\n~~~\n", "> `a\n<n>` 懒续行\n",
                     "| `<n>` | `a \\| <m>` |\n| --- | --- |\n| 1 | 2 |\n"):
            self.assertEqual(raw(body), [], body)
        # indented code: after a heading or a rule with no blank line, inside a quote, inside a list item (four
        # columns in from the item's own text)
        for body in ("# 标题\n    <n>\n", "正文\n\n---\n    <n>\n", "> 正文\n>\n>     <n>\n", "- 项\n\n      <n>\n",
                     "10. 项\n\n        <n>\n", "- 甲\n\n  - 乙\n\n        <n>\n", "> - 项\n>\n>       <n>\n"):
            self.assertEqual(raw(body), [], body)
        self.assertEqual(raw("- 项\n\n  <n> 文字\n\n      <m>\n"), [(7, "<n>")])
        # a link target in angle brackets is one only in a link or in a definition that opens a paragraph
        for body in ('[名]: <my file.md> "标题"\n\n见 [名]\n', "[甲]: <n>\n[乙]: <m> '题'\n\n[甲] [乙]\n",
                     "![图](<a b.png>)\n", "[a [b] c](<x y.md>)\n"):
            self.assertEqual(raw(body), [], body)
        self.assertEqual(raw("x](<n>)\n"), [(5, "<n>")])
        self.assertEqual(raw("[t] (<n>)\n"), [(5, "<n>")])
        self.assertEqual(raw("[u](<n> 不是链接\n"), [(5, "<n>")])
        self.assertEqual(raw("正文\n[名]: <n>\n"), [(6, "<n>")])
        # ... and a link's title is shown as a tooltip, escaped
        for body in ('[说明](/x/ "<n>")\n', "[说明](/x/ '<n>')\n", "[说明](/x/ (<n>))\n"):
            self.assertEqual(raw(body), [], body)
        self.assertEqual(raw('[说明](</x y/> "<n>") 之后 <m>\n'), [(5, "<m>")])
        self.assertEqual(raw('[说明](/x/ "<n>" 不是链接\n'), [(5, "<n>")])
        # a fence may open a list item ("- ```"): the block is code, and it ends with the item if nothing closes it
        self.assertEqual(raw("1. 安装依赖：\n\n2. ```bash\n   pnpm add <n>\n   ```\n3. 运行 ```pnpm dev``` 后访问\n\n页面末尾 <m> 丢字\n"),
                         [(12, "<m>")])
        self.assertEqual(raw("- ```\n  <n>\n  ```\n- 正文 <m>\n"), [(8, "<m>")])
        self.assertEqual(raw("> - ```\n>   <n>\n>   ```\n> 后面 <m>\n"), [(8, "<m>")])
        self.assertEqual(raw("- ```\n  代码 <n>\n- 下一项 <m>\n"), [(7, "<m>")])
        self.assertEqual(raw("- 甲\n  - ```\n    <n>\n    ```\n- 乙 <m>\n"), [(9, "<m>")])
        self.assertEqual(raw("- ```pnpm dev``` 之后 <n>\n"), [(5, "<n>")])                # a code span, not a fence
        self.assertEqual(raw("```\n<n>\n    ```\n<m>\n```\n"), [])                      # four columns in: not the closing fence
        # inside an HTML block a fence is text like the rest: "<details>" with the code right under it
        self.assertEqual(raw("<details>\n<summary>代码</summary>\n```bash\necho <n>\n```\n</details>\n"), [(8, "<n>")])
        self.assertEqual(raw("<div>\n```\n<n>\n```\n</div>\n"), [(7, "<n>")])
        self.assertEqual(raw("1. 步骤\n\n   <details>\n   <summary>日志</summary>\n   ```text\n   输出 <n>\n   ```\n   </details>\n"), [(10, "<n>")])
        self.assertEqual(raw("<pre>\n```\n<n>\n```\n</pre>\n\n`<m>`\n"), [(7, "<n>")])
        for body in ("<details>\n<summary>代码</summary>\n\n```bash\necho <n>\n```\n\n</details>\n",      # a blank line first: a code block
                     "正文\n<b>\n```\n<n>\n```\n</b>\n",                     # a tag that follows text opens no block
                     "    <div>\n```\n<n>\n```\n", "正文\n\n    <div>\n    ```\n    <n>\n    ```\n"):       # indented code
            self.assertEqual(raw(body), [], body)
        # a table is a paragraph with a delimiter row in it: outer pipes or none, rows to the end of the paragraph,
        # no more header cells than columns, and a cell beyond the last column is not shown at all
        self.assertEqual(raw("a | b\n--- | ---\n`x | <n>`\n"), [(7, "<n>")])
        self.assertEqual(raw("a\n--- | ---\n`x | <n>`\n"), [(7, "<n>")])
        self.assertEqual(raw("正文 `a\nb | c\n--- | ---\n<n>` | d\n"), [(8, "<n>")])
        self.assertEqual(raw("| 用 ` 表示 |\n| b |\n| --- |\n| 见 <n> 和 ` 号 |\n"), [(8, "<n>")])
        self.assertEqual(raw("| a | b |\n| --- | --- |\n| 1 | 2 |\n正文 `x | <n>` 之后\n"), [(8, "<n>")])
        self.assertEqual(raw("| a | b |\n| :-- | --: |\n| `x | <n>` | 3 |\n"), [(7, "<n>")])
        for body in ("| a | b |\n| --- |\n| `x | <n>` |\n", "a | b\n---\n`x | <n>`\n", "段落 `a\n| b <n>` 继续\n",
                     "| a | b |\n| --- | --- |\n| `<n>` | `a | <m>` |\n", "| a |\n|---|\n| `x | <n>` |\n",
                     "| a | b |\n| --- | --- |\n| 1 | 2 |\n<span>\n`<n>` text\n</span>\n",
                     "| a | b |\n| --- | --- |\n| 1 | 2 |\n{.wide}\n`x | <n>`\n", "| a |\n| --- |\n| 1 |\n- 项 `x | <n>`\n"):
            self.assertEqual(raw(body), [], body)
        # a backslash makes a tag text unless it is escaped itself or stands in an HTML block; "{{<" opens a
        # shortcode, one brace does not; a comment may stand in a nested list item
        self.assertEqual(raw("a \\\\<n> b\n"), [(5, "<n>")])
        self.assertEqual(raw("<div>\\<n></div>\n"), [(5, "<n>")])
        self.assertEqual(raw("对象 {<n>} 文\n"), [(5, "<n>")])
        self.assertEqual(raw("- a\n  - b\n\n    <!-- 待补 <n>\n\n    再说 -->\n\n    正文 <m>\n"), [(12, "<m>")])

    def test_a_fence_inside_a_quote_is_a_code_block(self) -> None:
        text = ("---\ntitle: t\n---\n> [!TIP] 图\n> ```mermaid\n> flowchart LR\n>   A --> B\n> ```\n> # 不是代码\n"
                "````\n> ```\n````\n> ~~~text\n> 没有结束\n正文\n")
        got = page("context/a.md", text)
        self.assertEqual(got.fences(), [(5, "mermaid", ["flowchart LR", "  A --> B"]), (10, "", ["> ```"]), (13, "text", ["没有结束"])])
        self.assertEqual([number for number, line in got.body() if line], [4, 9, 15])

    def test_a_fence_that_opens_a_list_item_and_one_that_nothing_closes(self) -> None:
        text = ("---\ntitle: t\n---\n- ```mermaid\n  flowchart LR\n  ```\n- 正文\n\n2. ~~~bash\n   pnpm i\n   ~~~\n\n"
                "<details>\n```\n不是代码\n```\n\n后面\n")
        got = page("context/a.md", text)
        self.assertEqual(got.fences(), [(4, "mermaid", ["  flowchart LR"]), (9, "bash", ["   pnpm i"])])
        self.assertEqual([number for number, line in got.body() if line], [7, 13, 14, 15, 16, 18])
        self.assertEqual(checks(self.run_pages(got), "fence"), [])
        # every check reads what follows an unclosed fence as code: say so instead of passing in silence
        for body, line in (("正文\n\n```bash\necho 1\n\n后面 <n> 没人看\n", 6), ("- 项\n  ```\n  代码\n", 5)):
            found = checks(self.run_pages(page("context/a.md", "---\ntitle: t\n---\n" + body)), "fence")
            self.assertEqual([(item.level, item.line) for item in found], [("WARN", line)], body)
            self.assertIn("没有结束", found[0].message)
        closed = page("context/a.md", "---\ntitle: t\n---\n```\na\n```\n\n> ```\n> 引用里没结束\n\n正文\n")
        self.assertEqual(checks(self.run_pages(closed), "fence"), [])           # that one ends with its quote

    def test_the_conclusion_and_the_doubts_need_text_a_reader_sees(self) -> None:
        def required(text: str):
            return [(item.line, item.message) for item in checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "required")]

        conclusion = "> [!IMPORTANT] 结论先行（风险分级：L1）\n> 没有新增待拍板项。\n"
        empty = [(8, "结论提示块里没有内容：把本次的结论写进去")]
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT]\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> <!-- 写结论 -->\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> <!--\n> 写结论\n> -->\n")), empty)
        # a title that is a whole sentence, or one line of text under the title, is a conclusion
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 支付回调已在真机走通，无新增待拍板项\n")), [])
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT]\n> 没有新增待拍板项。\n")), [])
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT]\n> <!-- 先写结论 -->\n> 没有新增待拍板项。\n")), [])
        # the template's label is no sentence, however the risk level in it is filled in
        for label in ("结论先行（风险分级：L2 中风险）", "结论先行（风险分级：L3 高风险，须真实环境闭环取证）", "结论先行 (风险分级: L1 低风险)"):
            self.assertEqual(required(GOOD_REPORT.replace(conclusion, f"> [!IMPORTANT] {label}\n")), empty, label)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行（风险分级：L2）：支付回调已在真机走通，无新增待拍板项\n")), [])
        # a code block inside the callout is shown, so it is content; one after the callout is not part of it
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> ```text\n> 本次改动修好了\n> ```\n")), [])
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> ```text\n>\n> ```\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n\n```text\n本次改动修好了\n```\n")), empty)
        # what shows no text is no conclusion: a tag alone, or a nested callout with a short title
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> <br>\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> > [!NOTE] 短\n")), empty)
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> > [!NOTE] 短\n> > 支付回调已在真机走通。\n")), [])
        self.assertEqual(required(GOOD_REPORT.replace(conclusion, "> [!IMPORTANT] 结论先行\n> 支付回调<br>已在真机走通。\n")), [])
        # a comment over several lines is no content, wherever it stands; next to a real sentence it does no harm
        doubt = "未验证的假设写在这里。"
        hollow = [(21, "「反向质疑」一节只有标题，没有内容")]
        self.assertEqual(required(GOOD_REPORT.replace(doubt, "<!--\n写未验证的假设、\n最坏情况和打回信号。\n-->")), hollow)
        self.assertEqual(required(GOOD_REPORT.replace(doubt, "<!-- 说明：\n写未验证的假设 -->")), hollow)
        self.assertEqual(required(GOOD_REPORT.replace(doubt, "<!--\n写未验证的假设\n-->\n支付回调在 staging 没跑过。")), [])
        evidence = "| 构建 | 跑过 | 无 |\n"
        self.assertEqual(required(GOOD_REPORT.replace(evidence, "<!--\n| 构建 | 跑过 | 无 |\n-->\n"))[0][1][:12], "「证据边界」一节没有表格")
        # the template's own conclusion, left in place, is still the template
        template = lint.TEMPLATE.read_text(encoding="utf-8") if lint.TEMPLATE.is_file() else ""
        prompt = "\n".join(line for line in template.splitlines() if line.startswith("> ") and "[!WARNING]" not in line
                           and template.index(line) < template.index("## "))
        if prompt:
            found = required(GOOD_REPORT.replace(conclusion, prompt + "\n"))
            self.assertEqual([message for _, message in found], ["结论提示块还是模板里的提示语：换成本次的结论"])

    def test_link_targets_follow_url_slug_and_aliases(self) -> None:
        moved = page("devlog/notes/a.md", "---\ntitle: a\ndescription: d\nurl: /custom/\n---\n正文\n")
        slugged = page("devlog/notes/b.md", "---\ntitle: b\ndescription: d\nslug: Fancy Name\n---\n正文\n")
        aliased = page("devlog/notes/c.md", "---\ntitle: c\ndescription: d\naliases: [/old/one/, \"rel\"]\n---\n正文\n")
        listed = page("devlog/notes/d.md", "---\ntitle: d\ndescription: d\naliases:\n  - /old/two\n---\n正文\n")
        section = page("devlog/notes/_index.md", "---\ntitle: n\ndescription: d\nslug: zz\n---\n")
        setext = page("devlog/notes/e.md", "---\ntitle: e\ndescription: d\n---\nFirst steps\n-----------\n\n"
                                          "Second Head {#given}\n===========\n")
        # the section's slug renames its folder for every page in it, as hugo v0.171 builds it
        text = ("---\ntitle: t\ndescription: d\n---\n[a](/custom/) [b](/devlog/zz/fancy-name/) [c](/old/one/) [c2](/devlog/zz/rel/)\n"
                "[d](/old/two/) [e](/devlog/zz/e/#first-steps) [e2](/devlog/zz/e/#given) [e3](/devlog/zz/e/#second-head)\n"
                "[old path](/devlog/notes/a/) [old slug](/devlog/zz/b/) [old section](/devlog/notes/)\n")
        found = checks(self.run_pages(page("context/x.md", text), moved, slugged, aliased, listed, section, setext), "link")
        # Hugo's Markdown link hook still recognizes both original source paths. The hybrid path has no target.
        self.assertEqual([(item.level, item.line, item.message.split("：")[1]) for item in found], [
            ("WARN", 6, "/devlog/zz/e/#second-head"), ("ERROR", 7, "/devlog/zz/b/")])
        self.assertEqual(lint.own_url("AGENTS.md"), "/agents/")
        self.assertEqual(lint.own_url("devlog/notes/b.md", slugged.front), "/devlog/notes/fancy-name/")
        self.assertEqual(lint.own_url("devlog/notes/_index.md", section.front), "/devlog/notes/")     # its folder's slug is the section's
        self.assertEqual(lint.own_url("devlog/notes/_index.md", section.front, {"devlog/notes": "zz"}), "/devlog/zz/")
        self.assertEqual(lint.own_url("devlog/notes/a.md", {"url": "Custom2"}), "/custom2/")

    def test_a_slug_is_written_into_the_address_the_way_hugo_writes_it(self) -> None:
        # each pair is what hugo v0.171.0 built on 2026-12-11
        for slug, built in (("Fancy Name", "fancy-name"), ("Ünï Côde!?", "ünï-côde"), ("a  b", "a-b"), ("a - b", "a-b"),
                            ("a -- b", "a--b"), ("a.b_c+d~e#f@g", "a.b_c+d~ef@g"), ("中文 标题", "中文-标题"), ("a&b", "ab"),
                            ("a(b)c", "abc"), ("A:B", "ab"), ("a%20b", "a%20b"), ("100%", "100"), ("x%zz", "xzz"),
                            ("-lead", "lead"), ("trail-", "trail"), (" - lead", "-lead"), (" lead", "lead"), ("trail ", "trail"),
                            ("a\u3000b", "a-b"), ("a\u200bb", "ab"), ("a—b", "ab"), ("a。b", "ab"), ("a/b", "a/b")):
            self.assertEqual(lint.slugged(slug), built, slug)
        punctuated = page("devlog/notes/b.md", "---\ntitle: b\ndescription: d\nslug: \"Fancy Name!?\"\n---\n正文\n")
        text = "---\ntitle: t\ndescription: d\n---\n[b](/devlog/notes/fancy-name/) [as written](/devlog/notes/fancy-name!?/)\n"
        found = checks(self.run_pages(page("context/x.md", text), punctuated), "link")
        self.assertEqual([(item.level, item.message.split("：")[1]) for item in found], [("ERROR", "/devlog/notes/fancy-name!?/")])

    def test_an_alias_list_keeps_commas_inside_quotes_and_an_alias_has_no_markdown_twin(self) -> None:
        self.assertEqual(lint.flow_items('["a,b", rel, \'c, d\']'), ["a,b", "rel", "c, d"])
        self.assertEqual(lint.flow_items("[ /old/one/ , rel ]"), ["/old/one/", "rel"])
        self.assertEqual(lint.flow_items("[]"), [])
        aliased = page("context/e.md", "---\ntitle: e\ndescription: d\naliases: [\"a,b\", rel, /old/x/]\n---\n正文\n")
        draft = page("context/da.md", "---\ntitle: d\ndescription: d\ndraft: true\naliases: [/old/da/]\n---\n正文\n")
        text = ("---\ntitle: t\ndescription: d\n---\n[a](/context/a,b/) [b](/context/rel/) [c](/old/x/) [twin](/context/e/index.md)\n"
                "[no twin](/old/x/index.md) [nor here](/old/da/index.md)\n[bogus](/context/b\"/)\n")
        found = checks(self.run_pages(page("context/x.md", text), aliased, draft), "link")
        self.assertEqual([(item.level, item.line, item.message.split("：")[0], item.message.split("：")[1]) for item in found], [
            ("ERROR", 6, "链接指向站点不会生成的文件", "/old/da/index.md"), ("ERROR", 6, "链接指向站点不会生成的文件", "/old/x/index.md"),
            ("ERROR", 7, "站内链接指向不存在的页面", '/context/b"/')])

    def test_a_built_file_of_a_draft_is_flagged_like_the_draft(self) -> None:
        draft = page("context/draft.md", "---\ntitle: d\ndescription: d\ndraft: true\n---\n正文\n")
        text = "---\ntitle: t\ndescription: d\n---\n[单页](/context/draft/index.md) [页](/context/draft/)\n"
        found = checks(self.run_pages(page("context/a.md", text), draft), "link")
        self.assertEqual([(item.level, "草稿" in item.message) for item in found], [("WARN", True), ("WARN", True)])
        both = text.replace("description: d\n", "description: d\ndraft: true\n")
        self.assertEqual(checks(self.run_pages(page("context/a.md", both), draft), "link"), [])

    def test_emphasis_around_a_status_is_read_through(self) -> None:
        for line in ("#48 在途", "**#48 在途**", "**#48 评审中**", "#48 **在途**", "*#48 在途*", "#48 _评审中_",
                     "__#48 在途__", "***#48 在途***", "**_#48 在途_**",
                     # a code span inside the emphasis does not keep the marks on
                     "**#48（`B3_03k`）在途**", "**`A19` 的 #48 在途**", "*#48（`a*b`）在途*"):
            self.assertEqual(lint.pr_claims(line), [(48, "pending")], line)
            merged = line.replace("在途", "已合并").replace("评审中", "已合并")
            self.assertEqual(lint.pr_claims(merged), [(48, "merged")], merged)
        # an example in backticks is not a claim, and marks that are not emphasis stay
        self.assertEqual(lint.pr_claims("`#48 在途`"), [])
        self.assertEqual(lint.pr_claims("`**#48 在途**` 是写法示例"), [])
        for kept in ("snake_case_name 与 B3_03k", "2 * 3 * 4", "*.md 文件", "`**a**` 与 `~~b~~`", "3~5 天", "**a `b**` c"):
            self.assertEqual(lint.without_emphasis(kept), kept)
        self.assertEqual(lint.without_emphasis("**#48（`B3_03k`）在途**"), "#48（`B3_03k`）在途")
        # a backslash makes a backtick text: no code span there, so the marks between two of them are emphasis
        self.assertEqual(lint.without_emphasis("\\`**#48 在途**\\`"), "\\`#48 在途\\`")
        # struck-out text has been taken back: it is not read, and what stands next to it is
        self.assertEqual(lint.pr_claims("~~#48 在途~~"), [])
        self.assertEqual(lint.pr_claims("#48 ~~在途~~ 已合并"), [(48, "merged")])
        self.assertEqual(lint.pr_claims("#48 ~~已合并~~ 在途"), [(48, "pending")])
        self.assertEqual(lint.pr_claims("**#48 ~~在途~~ 已合并**"), [(48, "merged")])
        self.assertEqual(lint.pr_claims("#48 ~~`x` 在途~~ 已合并"), [(48, "merged")])
        text = GOOD_REPORT + "\n规划 PR **#49 在途**。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text), merged_plan={49}), "pending-pr")
        self.assertEqual([(item.level, "#49" in item.message) for item in found], [("ERROR", True)])

    def test_cells_beyond_the_last_column_are_found_where_tables_are(self) -> None:
        def rows(text: str):
            return lint.dropped_cells(page("x.md", text).body())

        self.assertEqual(rows("| a | b |\n| --- | --- |\n| one | two | THREE |\n"), [(3, 3, 2)])
        self.assertEqual(rows("a | b\n--- | ---\none | two | THREE\n"), [(3, 3, 2)])
        self.assertEqual(rows("> | a | b |\n> | --- | --- |\n> | one | two | THREE |\n"), [(3, 3, 2)])
        self.assertEqual(rows("- | a | b |\n  | - | - |\n  | one | two | THREE |\n"), [(3, 3, 2)])
        self.assertEqual(rows("text\n\n    | a | b |\n    | - | - |\n    | one | two | THREE |\n"), [])
        self.assertEqual(rows("```\n| a | b |\n| - | - |\n| one | two | THREE |\n```\n"), [])
        self.assertEqual(rows("| a | b |\n| - | - |\n| one | two \\| x |\n"), [])
        self.assertEqual(rows("| a | b |\n| - | - |\n| one | `two | x` |\n"), [(3, 3, 2)])
        self.assertEqual(rows("| a | b |\n| - | - |\n| one | two | |\n"), [])
        self.assertEqual(rows("| a | b | c |\n| - | - |\n| one | two | THREE |\n"), [])
        # a row of dashes four or more columns further in than the paragraph starts is text: no table there
        self.assertEqual(rows("| a | b |\n   | - | - |\n| one | two | THREE |\n"), [(3, 3, 2)])
        self.assertEqual(rows("| a | b |\n    | - | - |\n| one | two | THREE |\n"), [])
        self.assertEqual(rows("- | a | b |\n     | - | - |\n  | one | two | THREE |\n"), [(3, 3, 2)])
        self.assertEqual(rows("- | a | b |\n      | - | - |\n  | one | two | THREE |\n"), [])
        self.assertEqual(rows("> | a | b |\n>     | - | - |\n> | one | two | THREE |\n"), [])
        # measured from what holds the paragraph, not from where its first line happens to start
        self.assertEqual(rows("  | a | b |\n    | - | - |\n| one | two | THREE |\n"), [])
        self.assertEqual(rows("- item\n\n   | a | b |\n      | - | - |\n   | one | two | THREE |\n"), [])
        self.assertEqual(rows("- item\n\n    | a | b |\n    | - | - |\n    | one | two | THREE |\n"), [(5, 3, 2)])
        self.assertEqual(rows("- | a | b |\n| - | - |\n| one | two | THREE |\n"), [(3, 3, 2)])        # a lazy line, from the margin

    def test_report_summary(self) -> None:
        lines = lint.report([lint.Finding("ERROR", "link", "a.md", 3, "x"), lint.Finding("WARN", "fields", "a.md", 9, "y")])
        self.assertEqual(lines[-1], "[devlog] FAIL: 1 个错误，1 个提醒")
        self.assertEqual(lint.report([])[-1], "[devlog] OK: 0 个错误，0 个提醒")


class NeighbourTests(unittest.TestCase):
    """The exit code comes from this repository alone; the code and native repositories next to it only add hints."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.kb = lint.load_script("kanban", "kanban.py")
        self.repo("couli", "docs: planned (#48)")
        for patch in (mock.patch.object(self.kb, "ROOT", self.root / "couli"),
                      mock.patch.object(self.kb, "sibling", lambda name: self.root / name),
                      mock.patch.object(lint, "MIGRATION_BASE", {"plan": None, "code": None}),
                      mock.patch.dict(os.environ)):
            patch.start()
            self.addCleanup(patch.stop)
        os.environ.pop("COULI_CODE_REPO", None)

    def repo(self, name, title):
        path = self.root / name
        path.mkdir()
        git(path, "init", "-q", "-b", "main")
        sha = ""
        while not (re.search("[a-f]", sha) and re.search("[0-9]", sha)):        # what the lint takes for a hash
            git(path, "commit", "-q", "--allow-empty", "-m", title)
            sha = git(path, "rev-parse", "HEAD")[:9]
        git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
        return sha

    def lint(self, line, check):
        """Exit code and the findings of one check, for a current page with this line in it."""
        out = io.StringIO()
        with mock.patch.object(lint, "load_pages", return_value=[page("devlog/reports/20261202-x.md", GOOD_REPORT + "\n" + line + "\n")]), \
                mock.patch("sys.argv", ["check-devlog.py"]), contextlib.redirect_stdout(out):
            code = lint.main()
        return code, [text for text in out.getvalue().split("\n") if f"[{check}]" in text]

    def test_a_merged_code_pr_written_as_pending_is_a_hint(self):
        line = "代码仓库 PR #1148 待合并。"
        self.assertEqual(self.lint(line, "pending-pr"), (0, []))         # nothing next to this repository
        self.repo("rebate-platform", "feat: done (#1148)")
        code, found = self.lint(line, "pending-pr")
        self.assertEqual(code, 0, found)
        self.assertEqual(len(found), 1)
        self.assertIn("WARN", found[0])
        self.assertIn("对照旁边的代码仓库", found[0])
        os.environ["COULI_CODE_REPO"] = str(self.root / "elsewhere")
        self.assertEqual(self.lint(line, "pending-pr"), (0, []))

    def test_a_merged_planning_pr_written_as_pending_is_an_error_either_way(self):
        line = "规划 PR #48 待合并。"
        alone = self.lint(line, "pending-pr")
        self.assertEqual((alone[0], len(alone[1])), (1, 1))
        self.assertIn("ERROR", alone[1][0])
        self.repo("rebate-platform", "feat: other (#1148)")
        self.assertEqual(self.lint(line, "pending-pr"), alone)

    def test_a_baseline_commit_known_only_next_door_does_not_change_the_exit_code(self):
        seen = {}
        for name in ("rebate-platform", "rebate-ios"):
            sha = self.repo(name, f"feat: {name}")
            (self.root / name).rename(self.root / "away")
            line = f"代码基线：主干 `{sha}`。"
            seen[name] = self.lint(line, "commit")
            self.assertEqual(seen[name][0], 0)
            self.assertIn("WARN", seen[name][1][0])
            self.assertIn("旁边", seen[name][1][0])
            (self.root / "away").rename(self.root / name)
            self.assertEqual(self.lint(line, "commit"), (0, []))

    def test_a_neighbour_that_cannot_be_read_costs_none_of_our_own_checks(self):
        stale, kept = "规划 PR #48 待合并。", "[甲](/private/x.html)"
        (self.root / "couli/.gitignore").write_text("site/static/private/\n", encoding="utf-8")
        baseline = self.repo("rebate-platform", "feat: done (#1148)")
        ref, run = self.kb.Repo.ref, self.kb.git

        def broken_ref(repo):
            if repo.path.name != "couli":
                raise RuntimeError("ref")
            return ref(repo)

        def broken_git(path, *args, **kwargs):
            if Path(path).name != "couli" and args[0] in ("cat-file", "merge-base"):
                raise RuntimeError("git")
            return run(path, *args, **kwargs)

        for patch in (mock.patch.object(self.kb.Repo, "ref", broken_ref), mock.patch.object(self.kb, "git", broken_git)):
            with patch, mock.patch.object(lint, "COMMIT_CACHE", {}):
                self.assertEqual(self.lint(stale, "pending-pr")[0], 1)
                code, found = self.lint(kept, "local-only")
                self.assertEqual((code, len(found)), (1, 1), found)
                code, found = self.lint(f"代码基线：主干 `{baseline}`。", "lint")
                self.assertEqual((code, found), (0, []))


class FrontMatterReadingTests(unittest.TestCase):
    """How the front matter is read, compared with what hugo v0.171 builds (site/hugo.yml markup, Asia/Shanghai)."""

    def run_pages(self, *pages, **over):
        return lint.run(list(pages), facts(**over))

    def errors(self, front: str, rel: str = "context/a.md", **over):
        found = self.run_pages(page(rel, f"---\ntitle: t\ndescription: d\n{front}---\n\n正文\n"), **over)
        return [item.message.split("：")[0] for item in checks(found, "front-matter") if item.level == "ERROR"]

    def test_a_check_that_breaks_on_a_page_is_one_error_and_the_rest_still_run(self) -> None:
        original = lint.check_fields

        def check_fields(checked):      # stands in for the real one, and breaks on one page
            if checked.rel == "context/a.md":
                raise KeyError("x")
            return original(checked)

        lint.check_fields = check_fields
        try:
            found = self.run_pages(page("context/a.md", "---\ndescription: d\n---\n\n正文 <m>\n"),
                                   page("context/b.md", "---\ndescription: d\n---\n\n正文\n"))
        finally:
            lint.check_fields = original
        broken = checks(found, "lint")
        self.assertEqual([(item.level, item.path, item.line) for item in broken], [("ERROR", "context/a.md", 1)])
        self.assertIn("check_fields", broken[0].message)
        self.assertIn("KeyError", broken[0].message)
        # the other checks of that page, and the other pages, still ran
        self.assertEqual([item.path for item in checks(found, "raw-html")], ["context/a.md"])
        self.assertEqual(sorted(item.path for item in checks(found, "front-matter") if "title" in item.message),
                         ["context/a.md", "context/b.md"])
        self.assertIn("[devlog] FAIL", lint.report(found)[-1])

    def test_a_comment_in_a_description_that_runs_on_is_no_text(self) -> None:
        def described(front: str):
            parsed = page("context/a.md", f"---\ntitle: t\n{front}---\n\n正文\n")
            return lint.description_lines(parsed), [item.message for item in lint.check_raw_html(parsed)]

        # Hugo drops each of these comments: .Description is "第一行 第二行", "a b" or "a"
        for front in ("description: 第一行\n  第二行 # 备注 <m>\nweight: 1\n", "description: 'a\n  b' # <m>\n",
                      'description: "a\n  b" # <m>\n', "description: a\n  b\t# <m>\n", "description: a\n  # <m>\nweight: 1\n",
                      "description: a\n\n  # <m>\n", "description: a\r\n  b # <m>\r\n"):
            self.assertEqual(described(front)[1], [], front)
        self.assertEqual(described("description: 第一行\n  第二行 # 备注 <m>\n")[0], [(3, " 第一行"), (4, "第二行")])
        self.assertEqual(described("description: 'a\n  b' # <m>\n")[0], [(3, "'a"), (4, "b'")])
        # a "#" inside quotes or a block scalar is text, and so is a value under a comment on the key's line
        for front in ("description: |\n  a # <m>\n", 'description: "a #\n  <m>"\n', "description: # c\n  a <m>\n",
                      "description: a\n  b <m>\n"):
            self.assertEqual(len(described(front)[1]), 1, front)

    def test_a_future_lastmod_hides_a_page_without_a_date(self) -> None:
        # Hugo 0.171 dates such a page from lastmod, then modified, and does not build it before that day
        self.assertEqual(self.errors("lastmod: 2027-01-01\n"), ["lastmod 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(self.errors("modified: 2027-01-01\n"), ["modified 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(self.errors("Lastmod: 2027-01-01\n"), ["lastmod 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(self.errors("lastmod: 2027-01-01\nmodified: 2026-12-01\n"), ["lastmod 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(self.errors("lastmod: ~\nmodified: 2027-01-01\n"), ["modified 是 2027-01-01，今天才 2026-12-10"])
        self.assertEqual(self.errors("pubdate: ~\nlastmod: 2027-01-01\n"), ["lastmod 是 2027-01-01，今天才 2026-12-10"])
        # ... to the second when the moment of the run is known
        now = datetime(2026, 12, 10, 12, 0, 0, tzinfo=lint.SITE_ZONE)
        self.assertEqual(self.errors("lastmod: 2026-12-10T23:00:00+08:00\n", now=now),
                         ["lastmod 是本站时间 2026-12-10 23:00:00，现在才 2026-12-10 12:00:00"])
        # built: a date of any of the four keys decides, lastmod first over modified, and an empty "date:" key stops
        # the fall back (Hugo then publishes the page at once)
        for front in ("lastmod: 2026-12-01\n", "lastmod: 2026-12-01\nmodified: 2027-01-01\n",
                      "date: 2026-12-01\nlastmod: 2027-01-01\n", "publishDate: 2026-12-01\nlastmod: 2027-01-01\n",
                      "date: ~\nlastmod: 2027-01-01\n", "date: ''\nmodified: 2027-01-01\n",
                      # a date in the page's own cascade dates the page itself (Hugo 0.171 builds it on that day)
                      "cascade:\n  date: 2026-12-01\nlastmod: 2027-01-01\n", "cascade:\n  - date: 2026-12-01\nlastmod: 2027-01-01\n",
                      "Cascade:\n  params:\n    Date: 2026-12-01\nlastmod: 2027-01-01\n",
                      # so does a publish date there, and an empty "date:" key there
                      "cascade:\n  publishDate: 2026-12-01\nlastmod: 2027-01-01\n", "cascade:\n  pubdate: 2026-12-01\nlastmod: 2027-01-01\n",
                      "cascade:\n  - published: 2026-12-01\nlastmod: 2027-01-01\n", "cascade:\n  date: ~\nlastmod: 2027-01-01\n",
                      "cascade:\n  params:\n    publishDate: 2026-12-01\nlastmod: 2027-01-01\n",
                      # a cascade in braces is not read: one that names a date key is taken to set it
                      "cascade: {date: 2026-12-01}\nlastmod: 2027-01-01\n", "cascade: [{date: 2026-12-01}]\nlastmod: 2027-01-01\n",
                      "Cascade: {publishDate: 2026-12-01}\nmodified: 2027-01-01\n"):
            self.assertEqual(self.errors(front), [], front)
        # a date under params, a cascade without one, or one with an empty publish date does not date the page
        for front in ("params:\n  date: 2026-12-01\nlastmod: 2027-01-01\n", "cascade:\n  title: x\nlastmod: 2027-01-01\n",
                      "cascade:\n  publishDate: ''\nlastmod: 2027-01-01\n", "cascade:\n  lastmod: 2026-12-01\nlastmod: 2027-01-01\n",
                      "cascade:\n  expirydate: 2030-12-01\nlastmod: 2027-01-01\n", "cascade: {type: docs}\nlastmod: 2027-01-01\n",
                      "cascade: [{type: docs}]\nlastmod: 2027-01-01\n"):
            self.assertEqual(self.errors(front), ["lastmod 是 2027-01-01，今天才 2026-12-10"], front)

    def test_only_a_dash_line_at_column_0_closes_the_front_matter(self) -> None:
        # Hugo keeps an indented --- inside the value; "--- " with white space after it closes the block
        inside = page("context/a.md", "---\ndescription: |\n  上一段\n  ---\n  下一段\ntitle: c\n---\n\nx\n")
        self.assertEqual((inside.front.get("title"), inside.body_start, inside.faults), ("c", 8, []))
        self.assertEqual(page("context/a.md", "---\ntitle: c\n--- \t\n\nx\n").body_start, 4)
        # without a --- at column 0 the block never closes, and Hugo cannot build the page
        unclosed = page("context/a.md", "---\ntitle: c\ndescription: d\n ---\n\nx\n")
        self.assertEqual([message.split("：")[0] for _, message in unclosed.faults], ["front matter 没有结束的 ---"])

    def test_blank_lines_before_the_front_matter_are_skipped_as_hugo_does(self) -> None:
        # Hugo 0.171 reads title c from each of these
        for text in ("\n---\ntitle: c\n---\n\nx\n", "\n\n---\ntitle: c\n---\n\nx\n", " \t\n---\ntitle: c\n---\n\nx\n",
                     "\r\n---\r\ntitle: c\r\n---\r\n\r\nx\r\n", "﻿\n---\ntitle: c\n---\n\nx\n"):
            parsed = page("context/a.md", text)
            self.assertEqual((parsed.front.get("title"), parsed.faults), ("c", []), repr(text))
            self.assertEqual(parsed.lines[parsed.body_start - 2], "---", repr(text))
        self.assertEqual(page("context/a.md", "\n---\ntitle: c\ndescription: d\nfoo\n---\n\nx\n").faults[0][0], 5)
        self.assertEqual(page("context/a.md", "\nx\n---\ntitle: c\n---\n").faults[0][1], "文件开头没有 front matter（第一行应为 ---）")

    def test_draft_is_true_only_for_what_hugo_reads_as_true(self) -> None:
        def read(value: str):
            parsed = page("context/a.md", f"---\ntitle: t\ndescription: d\ndraft: {value}\n---\n\nx\n")
            return parsed.draft, bool(parsed.cautions)

        # (draft to Hugo 0.171, whether the lint gives a caution)
        for value, expected in (("true", (True, False)), ("True", (True, False)), ("TRUE", (True, False)),
                                ("t", (True, False)), ("1", (True, False)), ("'true'", (True, False)),
                                ("false", (False, False)), ("FALSE", (False, False)), ("f", (False, False)), ("0", (False, False)),
                                ("tRUE", (False, True)), ("truE", (False, True)), ("fALSE", (False, True)), ("yes", (False, True)),
                                ("2", (True, True)), ("0x1", (True, True)), ("1.5", (True, True)), (".5", (True, True)),
                                ("1_0", (True, True)), ("0b1", (True, True)), ("1e3", (False, True)), ("0.0", (False, True)),
                                ("0x0", (False, True)), ("-.0", (False, True))):
            self.assertEqual(read(value), expected, value)

    def test_continuation_values_have_the_same_meaning_as_inline_scalars(self):
        for name, value in (("publishDate", "2027-01-01"), ("expiryDate", "2026-01-01"),
                            ("lastmod", "2027-01-01"), ("date", "not-a-date"),
                            ("published", "'2027-01-01'"), ("draft", "true"), ("draft", "false"),
                            ("draft", "yes"), ("weight", "wrong"), ("description", "'literal: text'")):
            with self.subTest(name=name, value=value):
                base = "---\ntitle: t\n"
                a = page("context/x.md", base + f"{name}: {value}\n---\n")
                b = page("context/x.md", base + f"{name}:  # field\n\n  # comment\n  {value}\n---\n")
                self.assertEqual(a.front, b.front)
                self.assertEqual(a.draft, b.draft)
                diagnostics = lambda p: [(f.level, f.message) for f in self.run_pages(p)]
                self.assertEqual(diagnostics(a), diagnostics(b))
        parsed = page("context/x.md", "---\ntitle: t\ndraft:\n  true\nparams:\n  date: 2027-01-01\n---\n")
        self.assertTrue(parsed.draft)
        self.assertNotIn("date", parsed.front)

    def test_aliases_of_anchored_continuation_values(self):
        for placement in (" &d 2027-01-01", "\n  &d 2027-01-01", " # fallback\n\n  &d '2027-01-01'",
                          " &d\n  2027-01-01"):
            with self.subTest(placement=placement):
                front = "date: 2026-11-05\nlastmod:" + placement + "\npublishDate: *d\n"
                self.assertEqual(self.errors(front), self.errors("publishDate: 2027-01-01\n"))
                parsed = page("context/a.md", "---\ntitle: a\n" + front + "---\n")
                self.assertFalse(lint.published(parsed, facts(), preview=False))

    def test_cascade_params_override_siblings_in_either_order(self):
        for key, specific, direct in (("draft", "true", "false"), ("date", "2026-01-01", "2027-01-01"),
                                      ("publishDate", "2027-01-01", "2026-11-05"),
                                      ("expiryDate", "2026-12-01", "2027-12-31")):
            params = f"params:\n    {key}: {specific}"
            sibling = f"{key}: {direct}"
            for first, last in ((params, sibling), (sibling, params)):
                for marker in ("  ", "- "):
                    raw = f"cascade:\n{marker}{first}\n  {last}\n"
                    with self.subTest(raw=raw):
                        parsed = page("context/a.md", "---\ntitle: a\n" + raw + "---\n")
                        self.assertEqual(parsed.faults, [])
                        self.assertEqual(parsed.cascade, {key.lower(): specific})
                        self.assertEqual(lint.published(parsed, facts(), False), key == "date")
                        self.assertEqual(lint.published(parsed, facts(), True), key in ("date", "draft"))
        # First matching cascade still wins over later ones. Page-local values override both.
        many = "cascade:\n- draft: true\n- params:\n    draft: false\n"
        self.assertTrue(page("x.md", "---\n" + many + "---").draft)
        self.assertFalse(page("x.md", "---\n" + many + "draft: false\n---").draft)

    def test_unconditional_local_cascade_contributes_actual_dates(self):
        for body in ("  date: 2027-01-01", "  date:\n    2027-01-01", "  - date: 2027-01-01",
                     "  params:\n    Date: 2027-01-01", "  - params:\n      date: 2027-01-01"):
            with self.subTest(body=body):
                options = "cascade:\n" + body + "\n"
                self.assertEqual(self.errors(options), ["date 是 2027-01-01，今天才 2026-12-10"])
                self.assertEqual(self.errors(options, today=date(2027, 1, 1)), [])
                self.assertEqual(self.errors(options + "date: 2026-10-01\n"), [])
                self.assertEqual(self.errors("publishDate: 2026-11-01\n" + options), [])
        self.assertTrue(self.errors("date: 2026-01-01\ncascade:\n  publishDate: 2027-01-01\n"))
        self.assertTrue(self.errors("cascade:\n  expiryDate: 2026-02-01\n"))
        self.assertEqual(self.errors("cascade:\n  date: 2027-01-01\n  target:\n    path: /other/**\n"), [])
        self.assertEqual(self.errors("cascade:\n  - date: 2026-01-01\n  - date: 2027-01-01\n"), [])

    def test_dates_under_cascade_are_checked_in_any_case(self) -> None:
        # Hugo 0.171 stops on each, and reads "Cascade:" and "Params:" as cascade and params
        for front in ("Cascade:\n  date: 2026/12/10\n", "CASCADE:\n  - date: 2026/12/10\n",
                      "Cascade:\n  params:\n    date: 2026/12/10\n", "cascade:\n  Params:\n    date: 2026/12/10\n"):
            self.assertEqual(self.errors(front, today=date(2099, 1, 1)), ["date 不是本站认的日期写法"], front)
        self.assertEqual(self.errors("Cascade:\n  date: 2026-12-10\n", today=date(2099, 1, 1)), [])
        # a cascade in braces is not read (Hugo stops on this one by itself)
        self.assertEqual(self.errors("cascade: {date: 2026/12/10}\n", today=date(2099, 1, 1)), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
