#!/usr/bin/env python3
"""Tests for scripts/check-devlog.py. Run: python3 scripts/test-check-devlog.py"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from datetime import date
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_devlog", SCRIPTS / "check-devlog.py")
lint = importlib.util.module_from_spec(spec)
sys.modules["check_devlog"] = lint
spec.loader.exec_module(lint)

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


class RunTests(unittest.TestCase):
    def run_pages(self, *pages, **over):
        return lint.run(list(pages), facts(**over))

    def test_good_report_is_clean(self) -> None:
        self.assertEqual(self.run_pages(page("devlog/reports/20261202-x.md", GOOD_REPORT)), [])

    def test_front_matter_rules(self) -> None:
        found = self.run_pages(page("devlog/notes/20261203-y.md", "---\ndate: 2026-12-04\ndoc_status: 快照\n---\n正文\n"))
        messages = [item.message for item in checks(found, "front-matter")]
        self.assertTrue(any("缺 title" in text for text in messages))
        self.assertTrue(any("缺 description" in text for text in messages))
        self.assertTrue(any("2026-12-04" in text and "2026-12-03" in text for text in messages))
        missing = self.run_pages(page("devlog/notes/20261203-y.md", "---\ntitle: t\ndescription: d\ndoc_status: 快照\n---\n"))
        self.assertTrue(any("缺 date" in item.message for item in checks(missing, "front-matter")))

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
        self.assertEqual(sorted(item.level for item in found), ["ERROR", "ERROR", "WARN", "WARN", "WARN"])
        # the same text outside the three directories, in a section index, or in the template is not held to it
        for rel in ("devlog/notes/20261202-x.md", "devlog/audits/_index.md", "devlog/reports/report-template.md"):
            self.assertEqual(checks(self.run_pages(page(rel, bare)), "required"), [], rel)

    def test_merged_pr_written_as_pending_is_an_error_on_a_living_page(self) -> None:
        text = GOOD_REPORT + "\n| A4 | 最近一条新 PR 为 #1143，仍在途 | 待 `funds` 线起 PR |\n规划 PR #48 待合并。\n"
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", text)), "pending-pr")
        self.assertEqual([(item.level, "#1143" in item.message, "代码仓库" in item.message) for item in found[:1]],
                         [("ERROR", True, True)])
        self.assertTrue(any("#48" in item.message and "规划仓库" in item.message for item in found))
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
                               "> [!NOTE] 后续进展（截至 2026-12-10）\n> - 代码仓库 PR #1143（CT-06，26 张），截至 12-10 未合并。\n"
                               "> - #1142 已于 12-04 合并。\n\n> [!IMPORTANT] 结论先行")
        found = checks(self.run_pages(page("devlog/reports/20261202-x.md", stale)), "pending-pr")
        self.assertEqual([(item.level, "#1143" in item.message, "后续进展" in item.message) for item in found],
                         [("ERROR", True, True)])
        self.assertEqual(found[0].line, stale.split("\n").index("> - 代码仓库 PR #1143（CT-06，26 张），截至 12-10 未合并。") + 1)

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
        text = ("---\ntitle: t\ndescription: d\n---\n"
                "[好](/devlog/workflow/) [锚点好](/devlog/workflow/#where) [镜像](/plan/08-rules/) [端点](/devlog/llms-full.txt)\n"
                "[坏页](/devlog/gone/) [坏锚点](/devlog/workflow/#nowhere) [坏镜像](/decisions/changes/2026-12/x/)\n"
                "`[代码里的](/devlog/code-only/)` [生成页](/devlog/lanes/) [入口](/agents/) [单页](/plan/08-rules/index.md)\n")
        found = checks(self.run_pages(page("context/a.md", text), target, page("AGENTS.md", "---\ntitle: a\ndescription: d\n---\n")), "link")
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
            "#1148（冻结闸）此前的补丁已合并，这一张仍未合并": [(1148, "merged")],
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
        import subprocess, tempfile
        kb = lint.load_script("kanban", "kanban.py")
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = Path(tmp) / "origin", Path(tmp) / "clone"
            origin.mkdir()

            def git(repo: Path, *args: str) -> str:
                return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                                       "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                                      check=True, capture_output=True, text=True).stdout.strip()

            git(origin, "init", "-q", "-b", "main")
            for title in ("old work (#54)", "old work (#331)"):
                git(origin, "commit", "-q", "--allow-empty", "-m", title)
            base = git(origin, "rev-parse", "HEAD")
            for title in ("new work (#1)", "Merge pull request #2 from x/y", "chore: no number"):
                git(origin, "commit", "-q", "--allow-empty", "-m", title)
            subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True, capture_output=True)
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

    def test_report_summary(self) -> None:
        lines = lint.report([lint.Finding("ERROR", "link", "a.md", 3, "x"), lint.Finding("WARN", "fields", "a.md", 9, "y")])
        self.assertEqual(lines[-1], "[devlog] FAIL: 1 个错误，1 个提醒")
        self.assertEqual(lint.report([])[-1], "[devlog] OK: 0 个错误，0 个提醒")


if __name__ == "__main__":
    unittest.main(verbosity=2)
