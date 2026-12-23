#!/usr/bin/env python3
"""Tests for scripts/check-doc-size.py and for the pre-commit hook that runs it."""

import contextlib
import importlib.util
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest

from git_test_support import fixture_env, git, isolate_git as setUpModule

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = REPO_ROOT / "scripts"


def load(name: str, file_name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / file_name)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module      # dataclasses in the loaded script look their module up by name
    spec.loader.exec_module(module)
    return module


mod = load("check_doc_size", "check-doc-size.py")

# Head: "# 标题" 4 + "2026-01-01 · 来源。" 16 + "状态：生效。" 6 + "---" 3 = 29 characters on 8 lines.
DOC = "# 标题\n\n2026-01-01 · 来源。\n\n状态：生效。\n\n---\n\n## 1. 一\n\n正文。\n"
NOTE = "2026-12-24 某次修订：改了第 1 节。"
# Appendix: 13 + 13 + 13 characters, two of the three paragraphs open with a date.
APPENDIX = "\n" + mod.NOTES_HEADING + "\n\n以下 2 段原先写在开头。\n\n2026-02-01 甲。\n\n2026-03-01 乙。\n"
RULES = (
    "# 08 业务规则 · 7. 提现与打款（BR-WDR）\n\n返回 [README](README.md)\n\n## 7. 提现与打款（BR-WDR）\n\n本节规定：提现。共 2 条。\n\n"
    "### 7.1 规则一览\n\n| 编号 | 规则 |\n| --- | --- |\n| BR-WDR-01 | 甲 |\n| BR-WDR-02 | 乙丙 |\n\n"
    "### 7.2 细则\n\n#### BR-WDR-01 细则\n\n一二三。\n\n#### BR-WDR-02 细则（补充）\n\n四五。\n\n"
    "### 7.3 其他\n\n| BR-WDR-01 | 别处提到，不算 |\n"
)
BIG = {key: 10 ** 9 for key in mod.DEFAULT_LIMIT}


def with_note_on_top(text: str) -> str:
    return text.replace("状态：生效。", "状态：生效。\n\n" + NOTE, 1)


def run_main(*argv: str):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = mod.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class HeadTests(unittest.TestCase):
    def test_the_head_runs_to_the_first_section(self):
        self.assertEqual(mod.head_of(DOC), mod.Head(chars=29, dated=[3], end=8))
        self.assertEqual(mod.head_of("# 标题\n\n没有小节。\n"), mod.Head(chars=9, dated=[], end=4))

    def test_a_heading_that_repeats_the_title_opens_no_section(self):
        lines = RULES.split("\n")
        self.assertEqual(lines[mod.head_end(lines)], "### 7.1 规则一览")
        other = "# 08 业务规则 · 7. 提现与打款（BR-WDR）\n\n## 1. 别的小节\n\n### 1.1 一览\n".split("\n")
        self.assertEqual(other[mod.head_end(other)], "## 1. 别的小节")

    def test_a_heading_inside_an_example_opens_no_section(self):
        for fence in ("```", "~~~"):
            lines = f"# 标题\n\n{fence}text\n## 示例里的标题\n{fence}\n\n## 1. 一\n".split("\n")
            self.assertEqual(lines[mod.head_end(lines)], "## 1. 一")

    def test_which_paragraphs_open_with_a_date(self):
        opens = ["2026-01-01 甲", "2026-01-01（晚）· 乙", "- 2026-01-01 丙", "> 2026-01-01 丁", "**2026-01-01** 戊", "  2026-01-01 己",
                 "1. 2026-01-01 庚", "2026年1月1日 辛", "2026 年 1 月 1 日 壬", "2026/1/1 癸", "2026.01.01 子", "2026-1-1 丑",
                 "| 2026-01-01 | 表格 |", "- **2026-01-01**：寅", "（2026-01-01）卯", "【2026-01-01】辰", "1、2026-01-01 巳", ">2026-01-01 午", "2）2026-01-01 未"]
        plain = ["见 2026-01-01 的记录", "状态：2026-01-01 生效", "`2026-01-01`", "2026 年 1 月", "2026 年目标", "2026-01-015", "2026-01/02",
                 "| 编号 | 2026-01-01 |", "20260101 批次"]
        text = "# 标题\n\n" + "\n\n".join(opens + plain) + "\n\n## 1. 一\n\n2026-01-01 正文里的不算。\n"
        self.assertEqual(mod.head_of(text).dated, [3 + 2 * number for number in range(len(opens))])

    def test_a_heading_for_change_notes_opens_no_section(self):
        for heading in ("## 修订记录", "## 0. 更新日志", "### 变更说明", "# 版本历史", "## **修改记录**", "## 最近更新记录（2026 年）",
                        "## Changelog", "## 2026-12-24 修订", "## 2026年12月24日", "## 修订记录：", "## 最近更新", "## 0）修订记录", "## （1）本次变更",
                        "## 更新", "## 0. 2026-12-24 说明", "## 一、变更内容（负责人确认）："):
            text = DOC.replace("## 1. 一", f"{heading}\n\n{NOTE}\n\n## 1. 一")
            lines = text.split("\n")
            self.assertEqual(lines[mod.head_end(lines)], "## 1. 一", heading)
            self.assertIn(11, mod.head_of(text).dated, heading)
        nested = DOC.replace("## 1. 一", f"## 修订记录\n\n### 十二月\n\n{NOTE}\n\n## 1. 一")
        self.assertEqual(mod.head_of(nested).dated, [3, 13])
        in_rules = RULES.replace("### 7.1 规则一览", f"### 修订记录\n\n{NOTE}\n\n### 7.1 规则一览").split("\n")
        self.assertEqual(in_rules[mod.head_end(in_rules)], "### 7.1 规则一览")

    def test_headings_that_only_sound_like_change_notes_open_a_section(self):
        for heading in ("## 8. 变更流程", "## 20. 变更管理", "## 3. 决策记录", "## 9. 本轮规划更新记录", "## 版本与强更", "## 5.2 验收记录表模板",
                        "## BR-WDR-02 细则 · 收款账号绑定与变更", "## 2. 历史价格", "## 2026 年计划", "## 更新说明的字数上限", "## 附加说明", "## 版本", "## 10. 迭代日志增量"):
            lines = DOC.replace("## 1. 一", f"{heading}\n\n正文\n\n## 1. 一").split("\n")
            self.assertEqual(lines[mod.head_end(lines)], heading)


class NotesTests(unittest.TestCase):
    def test_counts_the_appendix_only(self):
        self.assertEqual(mod.notes_of(DOC), mod.Notes(chars=0, dated=0))
        self.assertEqual(mod.notes_of(DOC + APPENDIX), mod.Notes(chars=39, dated=2))
        self.assertEqual(mod.notes_of(DOC + APPENDIX + "\n## 附录 B. 别的\n\n2026-04-01 不算在内。\n"), mod.Notes(39, 2))
        self.assertEqual(mod.notes_of(DOC + APPENDIX + "\n### 小标题\n\n算在内。\n"), mod.Notes(39 + 7 + 4, 2))

    def test_a_second_heading_with_the_same_title_is_more_of_the_appendix(self):
        for heading in ("## 附：历次变更说明（续）", "## 附：历次变更说明", "### 附：历次变更说明 2"):
            more = DOC + APPENDIX + "\n" + heading + "\n\n2026-04-01 丙。\n"
            self.assertEqual(mod.notes_of(more), mod.Notes(39 + 13, 3), heading)
        self.assertEqual(mod.notes_of(DOC + "\n## 1.1 其他\n\n### 附：历次变更说明\n\n2026-04-01 丙。\n\n### 1.2 之后\n\n2026-05-01 丁。\n"),
                         mod.Notes(13, 1))

    def test_dated_paragraphs_under_other_change_note_headings_count_too(self):
        for heading in ("## 附录：历次变更说明", "## 历次变更说明", "## 附录 A. 附：历次变更说明", "### 修订记录", "## 9. 更新日志", "## 修订记录："):
            for text in (DOC + "\n" + heading + "\n\n2026-02-01 甲。\n",
                         DOC + "\n" + heading + "\n\n#### 一月\n\n2026-02-01 甲。\n\n## 2. 二\n\n2026-05-01 不算在内。\n"):
                self.assertEqual(mod.notes_of(text), mod.Notes(0, 1, (f"第 13 行「{heading.lstrip('# ')}」",)), heading)
            self.assertEqual(mod.notes_of(DOC + APPENDIX + "\n" + heading.replace("###", "##") + "\n\n2026-04-01 丙。\n")[:2], (39, 3))
            self.assertEqual(mod.notes_of(DOC + "\n" + heading + "\n\n2026-04-01 丙。\n" + APPENDIX)[:2], (39, 3))
        self.assertEqual(mod.notes_of(DOC + "\n## 2. 更新说明\n\n弹窗里的更新说明最多 200 字。\n"), mod.Notes(0, 0))
        self.assertEqual(mod.notes_of(DOC + APPENDIX + "\n### 2026-04-01 丙\n\n说明。\n"), mod.Notes(39 + 16 + 3, 3))

    def test_a_dated_heading_in_the_body_counts_when_it_is_about_a_change(self):
        for heading in ("## 2026-12-24 更新", "## 9. 2026-12-24 修订：", "### 2026年12月24日（晚）· 变更说明"):
            self.assertEqual(mod.notes_of(DOC + f"\n{heading}\n\n改了第 1 节。\n\n2026-12-24 又改。\n")[:2], (0, 2), heading)
        in_a_row = DOC + "\n## 修订记录\n\n2026-12-23 甲。\n\n## 2026-12-24 更新\n\n乙。\n\n## 2. 二\n\n2026-12-25 不算。\n"
        self.assertEqual(mod.notes_of(in_a_row), mod.Notes(0, 2, ("第 13 行「修订记录」", "第 17 行「2026-12-24 更新」")))
        for heading in ("## 2026-10-05 新增资料", "### 2.7 2026-10-04 接口实测（测试用）", "## 6. 2026-10-04 迭代日志增量"):
            self.assertEqual(mod.notes_of(DOC + f"\n{heading}\n\n2026-10-04 实测结果。\n"), mod.Notes(0, 0), heading)

    def test_examples_are_not_the_appendix(self):
        self.assertEqual(mod.notes_of(DOC + "\n```text\n" + mod.NOTES_HEADING + "\n\n2026-02-01 甲。\n```\n"), mod.Notes(0, 0))
        self.assertEqual(mod.notes_of(DOC + APPENDIX + "\n```text\n2026-04-01 示例。\n```\n"), mod.Notes(39 + 7 + 14 + 3, 2))

    def test_both_scripts_name_the_same_heading(self):
        sync = load("sync_oink_docs_for_doc_size", "sync-oink-docs.py")
        self.assertEqual(sync.NOTES_APPENDIX, mod.NOTES_HEADING)


class LimitTests(unittest.TestCase):
    def setUp(self):
        self.sources = {"规划/a.md": DOC + APPENDIX, "规划/b.md": DOC}
        self.exact = {"规划/a.md": {"head_chars": 29, "head_dated": 1, "notes_chars": 39, "notes_dated": 2},
                      "规划/b.md": {"head_chars": 29, "head_dated": 1, "notes_chars": 0, "notes_dated": 0}}

    def test_at_the_limit_passes_and_one_over_fails(self):
        self.assertEqual(mod.check(self.sources, mod.DEFAULT_LIMIT, self.exact), [])
        for key, needle in (("head_chars", "开头（前 8 行）有 29 字"), ("head_dated", "开头有 1 段以日期开头的说明（第 3 行）"),
                            ("notes_chars", "末尾的「附：历次变更说明」有 39 字"),
                            ("notes_dated", "末尾的「附：历次变更说明」有 2 段以日期开头的说明")):
            tight = {**self.exact, "规划/a.md": {**self.exact["规划/a.md"], key: self.exact["规划/a.md"][key] - 1}}
            found = mod.check(self.sources, mod.DEFAULT_LIMIT, tight)
            self.assertEqual([finding.path for finding in found], ["规划/a.md"], key)
            self.assertIn(needle, found[0].message)
            self.assertIn("登记的上限", found[0].message)
            self.assertNotIn("没有在 scripts/doc-limits.json 登记", found[0].message)

    def test_a_note_on_top_or_in_the_appendix_is_found(self):
        on_top = mod.check({**self.sources, "规划/b.md": with_note_on_top(DOC)}, mod.DEFAULT_LIMIT, self.exact)
        self.assertEqual([finding.path for finding in on_top], ["规划/b.md", "规划/b.md"])
        self.assertIn("第 3、7 行", on_top[0].message)
        registered = mod.tightened(self.sources, BIG, {})
        appended = mod.check({**self.sources, "规划/a.md": DOC + APPENDIX + "\n2026-12-24 短。\n"}, mod.DEFAULT_LIMIT, registered)
        self.assertEqual(len(appended), 1)                  # a short note fits the slack in characters, not in count
        self.assertIn("有 3 段以日期开头的说明，登记的上限是 2 段：附录不再追加", appended[0].message)

    def test_a_note_under_a_heading_of_its_own_is_found_and_explained(self):
        on_top = {**self.sources, "规划/b.md": DOC.replace("## 1. 一", f"## 修订记录\n\n{NOTE}\n\n## 1. 一")}
        found = mod.check(on_top, mod.DEFAULT_LIMIT, mod.tightened(self.sources, BIG, {}))
        self.assertEqual([finding.path for finding in found], ["规划/b.md"])
        self.assertIn("第 3、11 行", found[0].message)
        self.assertIn("「修订记录」这类标题不算正文小节", found[0].message)
        further_down = {**self.sources, "规划/b.md": DOC + f"\n## 修订记录\n\n{NOTE}\n"}
        found = mod.check(further_down, mod.DEFAULT_LIMIT, mod.tightened(self.sources, BIG, {}))
        self.assertEqual(len(found), 1)
        self.assertEqual("第 13 行「修订记录」有 1 段以日期开头的说明，登记的上限是 0 段：附录不再追加；正文里这一节如果不是变更说明，换个标题",
                         found[0].message)
        both = mod.check({**self.sources, "规划/a.md": DOC + f"\n## 修订记录\n\n{NOTE}\n" + APPENDIX}, mod.DEFAULT_LIMIT,
                         mod.tightened(self.sources, BIG, {}))
        self.assertIn("末尾的「附：历次变更说明」、第 13 行「修订记录」有 3 段", both[0].message)

    def test_a_registered_appendix_cannot_drop_out_of_sight(self):
        registered = mod.tightened(self.sources, BIG, {})
        for heading in ("## 附录：历次变更说明", "## 旧说明"):
            renamed = {**self.sources, "规划/a.md": (DOC + APPENDIX).replace(mod.NOTES_HEADING, heading)}
            found = mod.check(renamed, mod.DEFAULT_LIMIT, registered)
            self.assertEqual([finding.path for finding in found], ["规划/a.md"], heading)
            self.assertIn("现在找不到这个标题", found[0].message)
        archived = {**self.sources, "规划/a.md": DOC}
        self.assertEqual(len(mod.check(archived, mod.DEFAULT_LIMIT, registered)), 1)
        self.assertEqual(mod.check(archived, mod.DEFAULT_LIMIT, mod.tightened(archived, mod.DEFAULT_LIMIT, registered)), [])

    def test_a_typo_fixed_in_the_appendix_still_fits(self):
        registered = mod.tightened(self.sources, BIG, {})
        fixed = {**self.sources, "规划/a.md": (DOC + APPENDIX).replace("2026-02-01 甲。", "2026-02-01 甲（见 [记录](../docs/changes/x.md)）。")}
        self.assertEqual(mod.check(fixed, mod.DEFAULT_LIMIT, registered), [])
        grown = {**self.sources, "规划/a.md": (DOC + APPENDIX).replace("2026-02-01 甲。", "2026-02-01 甲。" + "又补一句。" * 20)}
        found = mod.check(grown, mod.DEFAULT_LIMIT, registered)
        self.assertEqual(len(found), 1)
        self.assertIn("不要往旧说明里加内容", found[0].message)

    def test_an_unregistered_file_gets_the_default_and_a_hint(self):
        self.assertEqual(mod.check({"规划/new.md": DOC}, mod.DEFAULT_LIMIT, {}), [])
        found = mod.check({"规划/renamed.md": DOC + APPENDIX}, mod.DEFAULT_LIMIT, self.exact)
        self.assertEqual(len(found), 2)
        self.assertIn("默认的上限是 0 段", found[0].message)
        self.assertIn("默认的上限是 0 字", found[1].message)
        for finding in found:
            self.assertIn("改过名的，把原来那一项的键改成新路径", finding.message)
        self.assertEqual(len(mod.check({"规划/new.md": DOC.replace("状态：生效。", "字" * 1500)}, mod.DEFAULT_LIMIT, {})), 1)

    def test_tighten_registers_and_lowers_but_never_raises(self):
        first = mod.tightened(self.sources, BIG, {})
        self.assertEqual(first, {"规划/a.md": {"head_chars": 100, "head_dated": 1, "notes_chars": 100, "notes_dated": 2},
                                 "规划/b.md": {"head_chars": 100, "head_dated": 1, "notes_chars": 0, "notes_dated": 0}})
        grown = {"规划/a.md": with_note_on_top(DOC).replace(NOTE, "字" * 400) + APPENDIX + "\n" + NOTE * 9 + "\n", "规划/b.md": DOC}
        self.assertEqual(mod.tightened(grown, mod.DEFAULT_LIMIT, first), first)
        shrunk = {"规划/a.md": "# 标题\n\n## 1. 一\n\n正文。\n", "规划/c.md": DOC + APPENDIX}
        self.assertEqual(mod.tightened(shrunk, mod.DEFAULT_LIMIT, first),
                         {"规划/a.md": {"head_chars": 100, "head_dated": 0, "notes_chars": 0, "notes_dated": 0},
                          "规划/c.md": {"head_chars": 100, "head_dated": 1, "notes_chars": 0, "notes_dated": 0}})
        self.assertEqual([mod.roomy(n) for n in (0, 49, 50, 99)], [100, 100, 150, 150])

    def test_which_limits_a_registry_change_moves(self):
        before = (dict(mod.DEFAULT_LIMIT), self.exact)
        after = (dict(mod.DEFAULT_LIMIT), {"规划/a.md": {**self.exact["规划/a.md"], "head_chars": 900, "notes_dated": 1}})
        differs, went_up = mod.raised(self.sources, before, after)
        self.assertEqual(differs, {"规划/a.md", "规划/b.md"})         # b lost its entry and fell back to the default
        self.assertEqual(went_up, ["  规划/a.md：head_chars 29 → 900", "  规划/b.md：head_chars 29 → 1,500"])
        self.assertEqual(mod.raised(self.sources, before, before), (set(), []))

    def test_the_registry_round_trips_and_bad_values_are_refused(self):
        default, files = mod.parse_limits(mod.limits_text(dict(mod.DEFAULT_LIMIT), self.exact))
        self.assertEqual((default, files), (mod.DEFAULT_LIMIT, self.exact))
        decomposed = unicodedata.normalize("NFD", "规划/é.md")
        self.assertNotEqual(decomposed, "规划/é.md")
        self.assertEqual(list(mod.parse_limits('{"files": {"%s": {"head_chars": 3}}}' % decomposed)[1]), ["规划/é.md"])
        for text in (None, "", "[]", '"上限"', "{不是 JSON", '{"files": []}', '{"files": {"规划/a.md": 3}}',
                     '{"default": {"head_chars": -1}}', '{"default": {"head_chars": true}}',
                     '{"files": {"规划/a.md": {"notes_chars": "多"}}}', '{"files": {"规划/a.md": {"notes_dated": 1.5}}}'):
            with self.subTest(text=text), self.assertRaises(mod.RegistryError):
                mod.parse_limits(text)


class RuleSizeTests(unittest.TestCase):
    def test_a_rule_is_its_row_plus_its_detail_section(self):
        row_1, row_2 = len("| BR-WDR-01 | 甲 |"), len("| BR-WDR-02 | 乙丙 |")
        self.assertEqual(mod.rule_sizes(RULES), {"BR-WDR-01": row_1 + len("#### BR-WDR-01 细则") + 4,
                                                 "BR-WDR-02": row_2 + len("#### BR-WDR-02 细则（补充）") + 3})


class Fixture(unittest.TestCase):
    """A small repository with two planning files, the registry, the script and the hook, all committed."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve() / "repo"
        (self.root / "规划" / "08_业务规则").mkdir(parents=True)
        (self.root / "scripts").mkdir()
        (self.root / ".githooks").mkdir()
        self.doc = self.root / "规划" / "05_任务.md"
        self.rules = self.root / "规划" / "08_业务规则" / "07_WDR.md"
        self.registry = self.root / mod.LIMITS_REL
        self.doc.write_text(DOC + APPENDIX, encoding="utf-8")
        self.rules.write_text(RULES, encoding="utf-8")
        (self.root / "README.md").write_text("说明\n", encoding="utf-8")
        shutil.copy(SCRIPTS / "check-doc-size.py", self.root / "scripts")
        for hook in ("pre-commit", "pre-merge-commit"):
            shutil.copy(REPO_ROOT / ".githooks" / hook, self.root / ".githooks")
        self.registry.write_text(mod.limits_text(dict(mod.DEFAULT_LIMIT), mod.tightened(mod.worktree_sources(self.root), BIG, {})),
                                 encoding="utf-8")
        git(self.root.parent, "init", "-q", "-b", "main", str(self.root))
        self.commit_all("base")

    def commit_all(self, message: str) -> None:
        """Commit the working tree with no hook, the way a merge or a web merge lands on the branch."""
        git(self.root, "add", "-A")
        git(self.root, "commit", "-q", "-m", message)

    def set_limit(self, path: str, **limits: int) -> None:
        default, files = mod.parse_limits(self.registry.read_text(encoding="utf-8"))
        files[path].update(limits)
        self.registry.write_text(mod.limits_text(default, files), encoding="utf-8")

    def main(self, *argv: str):
        return run_main("--root", str(self.root), *argv)


class CommandTests(Fixture):
    def test_working_tree_check(self):
        code, out, err = self.main()
        self.assertEqual((code, err), (0, ""))
        self.assertIn("2 个规划文件", out)
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        code, _, err = self.main()
        self.assertEqual(code, mod.OVER)
        self.assertIn("规划/05_任务.md：开头有 2 段以日期开头的说明", err)
        self.assertIn("docs/changes/", err)
        self.assertIn("不要为了放进一段变更说明去调高上限", err)
        self.doc.write_text(DOC + APPENDIX + "\n" + NOTE + "\n", encoding="utf-8")
        code, _, err = self.main()
        self.assertEqual(code, mod.OVER)
        self.assertIn("附录不再追加", err)

    def test_a_changed_rule_count_at_the_top_of_a_rule_file_fits(self):
        self.rules.write_text(RULES.replace("共 2 条。", "共 13 条（已确认 10、默认假设 3）。"), encoding="utf-8")
        self.assertEqual(self.main()[0], 0)

    def test_report_never_fails(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        code, out, _ = self.main("--report")
        self.assertEqual(code, 0)
        self.assertIn("共 2 条，中位数 40 字", out)
        self.assertIn("合计 2 段、39 字", out)
        self.registry.unlink()
        code, out, err = self.main("--report")
        self.assertEqual(code, 0)
        self.assertIn("共 2 条，中位数 40 字", out)
        self.assertIn("找不到这个文件", err)

    def test_tighten_lowers_what_shrank_and_still_fails_what_grew(self):
        self.doc.write_text("# 标题\n\n## 1. 一\n\n正文。\n", encoding="utf-8")
        self.assertEqual(self.main("--tighten")[0], 0)
        self.assertEqual(mod.parse_limits(self.registry.read_text(encoding="utf-8"))[1]["规划/05_任务.md"],
                         {"head_chars": 100, "head_dated": 0, "notes_chars": 0, "notes_dated": 0})
        before = self.registry.read_text(encoding="utf-8")
        self.doc.write_text(DOC + APPENDIX, encoding="utf-8")
        self.assertEqual(self.main("--tighten")[0], mod.OVER)
        self.assertEqual(self.registry.read_text(encoding="utf-8"), before)

    def test_staged_check_reads_the_index_not_the_working_tree(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        self.assertEqual(self.main("--staged"), (0, "", ""))                # nothing staged
        git(self.root, "add", "规划")
        self.doc.write_text(DOC + APPENDIX, encoding="utf-8")               # the working tree is clean again
        code, _, err = self.main("--staged")
        self.assertEqual(code, mod.OVER)
        self.assertIn("规划/05_任务.md：开头有 2 段", err)

    def test_staged_check_leaves_other_commits_alone(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")     # over the limit, not staged
        (self.root / "README.md").write_text("改了说明\n", encoding="utf-8")
        git(self.root, "add", "README.md")
        self.assertEqual(self.main("--staged"), (0, "", ""))

    def test_an_overshoot_that_is_already_on_the_branch_blocks_only_commits_that_touch_the_file(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        self.commit_all("a merge brought a note in")
        self.rules.write_text(RULES.replace("共 2 条。", "共 3 条。"), encoding="utf-8")
        git(self.root, "add", "规划")
        code, _, err = self.main("--staged")
        self.assertEqual(code, 0)
        self.assertIn("不是这次提交带来的，本次不拦", err)
        self.assertIn("  规划/05_任务.md：开头有 2 段", err)
        self.assertNotIn("docs/changes/", err)
        self.assertEqual(self.main()[0], mod.OVER)                          # the full check still says so
        self.doc.write_text((with_note_on_top(DOC) + APPENDIX).replace("正文。", "正文改了。"), encoding="utf-8")
        git(self.root, "add", "规划")
        code, _, err = self.main("--staged")
        self.assertEqual(code, mod.OVER)
        self.assertIn("规划/05_任务.md：开头有 2 段", err)
        self.assertNotIn("不是这次提交带来的", err)

    def test_a_registry_change_answers_for_the_files_whose_limit_it_moves(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        self.commit_all("a merge brought a note in")
        self.set_limit("规划/08_业务规则/07_WDR.md", head_chars=90)          # lowered, still enough
        git(self.root, "add", "scripts")
        code, _, err = self.main("--staged")
        self.assertEqual(code, 0)
        self.assertIn("不是这次提交带来的", err)
        self.assertNotIn("调高了下面的上限", err)
        self.set_limit("规划/05_任务.md", notes_dated=1)                     # lowered below what the file holds
        git(self.root, "add", "scripts")
        code, _, err = self.main("--staged")
        self.assertEqual(code, mod.OVER)
        self.assertIn("规划/05_任务.md：末尾的「附：历次变更说明」有 2 段", err)

    def test_raising_a_limit_in_the_same_commit_passes_but_is_called_out(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        self.set_limit("规划/05_任务.md", head_dated=2)
        git(self.root, "add", "规划")
        self.assertEqual(self.main("--staged")[0], mod.OVER)
        git(self.root, "add", "scripts")
        code, _, err = self.main("--staged")
        self.assertEqual(code, 0)
        self.assertIn("这次提交调高了下面的上限", err)
        self.assertIn("  规划/05_任务.md：head_dated 1 → 2", err)

    def test_the_first_commit_of_a_registry_answers_for_every_file(self):
        git(self.root, "rm", "-q", "--cached", mod.LIMITS_REL)
        git(self.root, "commit", "-q", "-m", "no registry yet")
        self.set_limit("规划/05_任务.md", notes_dated=1)
        git(self.root, "add", "scripts")
        code, _, err = self.main("--staged")
        self.assertEqual(code, mod.OVER)
        self.assertNotIn("调高了下面的上限", err)

    def test_a_missing_or_broken_registry_fails_like_an_exceeded_limit(self):
        for broken in ("{不是 JSON".encode("utf-8"), b"\xff\xfe{}"):
            self.registry.write_bytes(broken)
            code, _, err = self.main()
            self.assertEqual(code, mod.OVER)
            self.assertIn("scripts/doc-limits.json：不是能用的 JSON", err)
            git(self.root, "add", "scripts")
            self.assertEqual(self.main("--staged")[0], mod.OVER)
        git(self.root, "rm", "-q", "--cached", mod.LIMITS_REL)
        self.registry.unlink()
        for argv in ((), ("--staged",), ("--tighten",)):
            code, _, err = self.main(*argv)
            self.assertEqual(code, mod.OVER, argv)
            self.assertIn("找不到这个文件", err)
        self.assertFalse(self.registry.exists())

    def test_a_stray_byte_in_one_file_does_not_switch_the_check_off(self):
        self.rules.write_bytes(b"\xff\xfe not utf-8")
        self.assertEqual(self.main()[0], 0)
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        self.assertEqual(self.main()[0], mod.OVER)
        git(self.root, "add", "规划")
        self.assertEqual(self.main("--staged")[0], mod.OVER)

    def test_a_decomposed_file_name_matches_its_registered_entry(self):
        composed = "规划/é说明.md"
        (self.root / unicodedata.normalize("NFD", composed)).write_text(with_note_on_top(DOC), encoding="utf-8")
        default, files = mod.parse_limits(self.registry.read_text(encoding="utf-8"))
        files[composed] = {"head_chars": 100, "head_dated": 2, "notes_chars": 0, "notes_dated": 0}
        self.registry.write_text(mod.limits_text(default, files), encoding="utf-8")
        self.assertEqual(self.main()[0], 0)
        git(self.root, "add", "-A")
        self.assertEqual(self.main("--staged")[0], 0)
        files[composed]["head_dated"] = 1
        self.registry.write_text(mod.limits_text(default, files), encoding="utf-8")
        git(self.root, "add", "-A")
        code, _, err = self.main("--staged")
        self.assertEqual(code, mod.OVER)
        self.assertIn(composed + "：开头有 2 段", err)

    def test_a_fault_in_the_check_is_not_reported_as_an_exceeded_limit(self):
        code, _, err = run_main("--root", str(self.root.parent / "不是仓库"), "--staged")
        self.assertEqual(code, mod.FAULT)
        self.assertIn("检查没能运行", err)
        self.assertNotIn(mod.OVER, (mod.FAULT, 0, 1, 2))        # 1 and 2 are what Python and argparse exit with


class HookTests(Fixture):
    """The real hook, run by a real commit. gitleaks is a stand-in that records how it was called, and PATH
    holds nothing but the three tools the test puts there."""

    def setUp(self):
        super().setUp()
        self.bin = self.root.parent / "bin"
        self.bin.mkdir()
        self.calls = self.root.parent / "gitleaks-calls"
        self.tool("gitleaks", f'echo "$@" >> "{self.calls}"\nexit "${{GITLEAKS_EXIT:-0}}"\n')
        self.tool("python3", f'exec "{sys.executable}" "$@"\n')
        self.tool("git", f'exec "{shutil.which("git")}" "$@"\n')

    def tool(self, name: str, body: str) -> None:
        path = self.bin / name
        path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
        path.chmod(0o755)

    def hooked(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [str(self.bin / "git"), "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=" + str(self.root / ".githooks"), *args],
            env={**fixture_env(), "PATH": str(self.bin), **env}, capture_output=True, text=True, encoding="utf-8")

    def commit(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return self.hooked("commit", "-q", "-m", "change", *args, **env)

    def merge(self, branch: str) -> subprocess.CompletedProcess:
        return self.hooked("merge", "-q", "--no-edit", "--no-ff", branch)

    def on_branch(self, name: str, path: Path, text: str) -> None:
        """Commit one file on a new branch, without the hook, and go back to main."""
        git(self.root, "checkout", "-q", "-b", name)
        path.write_text(text, encoding="utf-8")
        self.commit_all(name)
        git(self.root, "checkout", "-q", "main")

    def gitleaks_calls(self):
        return self.calls.read_text(encoding="utf-8").splitlines() if self.calls.exists() else []

    def commits(self) -> int:
        return int(git(self.root, "rev-list", "--count", "HEAD"))

    def test_a_change_within_the_limits_is_committed_after_the_secret_scan(self):
        self.doc.write_text((DOC + APPENDIX).replace("正文。", "正文改了。"), encoding="utf-8")
        result = self.commit("-a")
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(self.gitleaks_calls(), ["git --pre-commit --staged --redact --no-banner"])
        self.assertEqual(self.commits(), 2)

    def test_a_note_on_top_blocks_the_commit(self):
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        for args in (("-a",), ("规划/05_任务.md",)):          # both commit through a temporary index
            result = self.commit(*args)
            self.assertEqual(result.returncode, 1, args)
            self.assertIn("开头有 2 段以日期开头的说明", result.stderr)
            self.assertIn("规划/00 §8", result.stderr)
        git(self.root, "add", "规划")
        self.assertEqual(self.commit().returncode, 1)
        self.assertEqual((self.gitleaks_calls(), self.commits()), ([], 1))

    def test_a_note_added_to_the_appendix_blocks_the_commit(self):
        self.doc.write_text(DOC + APPENDIX + "\n2026-12-24 短。\n", encoding="utf-8")
        result = self.commit("-a")
        self.assertEqual(result.returncode, 1)
        self.assertIn("附录不再追加", result.stderr)
        self.assertEqual(self.commits(), 1)

    def test_a_deleted_registry_blocks_the_commit(self):
        git(self.root, "rm", "-q", mod.LIMITS_REL)
        result = self.commit()
        self.assertEqual(result.returncode, 1)
        self.assertIn("找不到这个文件", result.stderr)
        self.assertEqual(self.commits(), 1)

    def test_a_check_that_cannot_run_does_not_block_but_the_secret_scan_still_runs(self):
        script = self.root / "scripts" / "check-doc-size.py"
        script.write_text(script.read_text(encoding="utf-8") + "\n<<<<<<< HEAD\n", encoding="utf-8")   # Python exits 1
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        result = self.commit("规划/05_任务.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("SyntaxError", result.stderr)
        self.assertIn("没能运行（退出码 1），本次不拦", result.stderr)
        self.assertEqual((len(self.gitleaks_calls()), self.commits()), (1, 2))

        self.tool("python3", "exit 3\n")
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX + "\n" + NOTE + "\n", encoding="utf-8")
        result = self.commit("规划/05_任务.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("没能运行（退出码 3），本次不拦", result.stderr)
        self.assertEqual((len(self.gitleaks_calls()), self.commits()), (2, 3))

    def test_without_python_the_commit_goes_through_with_a_notice(self):
        (self.bin / "python3").unlink()
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        result = self.commit("-a")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("没有 python3，规划文件的字数检查没有运行，本次不拦", result.stderr)
        self.assertEqual((len(self.gitleaks_calls()), self.commits()), (1, 2))

    def test_a_note_under_its_own_heading_blocks_the_commit(self):
        for text in (DOC.replace("## 1. 一", f"## 修订记录\n\n{NOTE}\n\n## 1. 一") + APPENDIX,
                     DOC + f"\n## 修订记录\n\n{NOTE}\n" + APPENDIX,
                     DOC + "\n## 2026-12-24 更新\n\n改了第 1 节。\n" + APPENDIX,
                     (DOC + APPENDIX).replace(mod.NOTES_HEADING, "## 附录：历次变更说明") + f"\n{NOTE}\n"):
            self.doc.write_text(text, encoding="utf-8")
            self.assertEqual(self.commit("-a").returncode, 1)
        self.assertEqual((self.gitleaks_calls(), self.commits()), ([], 1))

    def test_a_check_missing_from_the_working_tree_is_called_out(self):
        (self.root / "scripts" / "check-doc-size.py").unlink()
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")
        result = self.commit("规划/05_任务.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("工作区里缺了 scripts/check-doc-size.py，规划文件的字数检查没有运行，本次不拦。用 git checkout -- scripts/check-doc-size.py 恢复",
                      result.stderr)
        result = self.commit("-a")                          # the deletion itself
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("这次提交删掉了 scripts/check-doc-size.py", result.stderr)
        (self.root / "README.md").write_text("改了说明\n", encoding="utf-8")
        result = self.commit("-a")                          # a branch that has no such script: nothing to say
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual((len(self.gitleaks_calls()), self.commits()), (3, 4))

    def test_a_merge_that_puts_a_note_back_on_top_is_stopped(self):
        self.on_branch("legacy", self.doc, with_note_on_top(DOC) + APPENDIX)
        self.doc.write_text(DOC + APPENDIX.replace("甲。", "甲（改）。"), encoding="utf-8")
        self.commit_all("main moves on")
        result = self.merge("legacy")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("规划/05_任务.md：开头有 2 段", result.stderr)
        self.assertEqual((self.gitleaks_calls(), self.commits()), ([], 2))
        self.assertEqual(self.commit("-a").returncode, 1)   # the merge is still open; committing it as it is fails too
        self.doc.write_text(DOC + APPENDIX.replace("甲。", "甲（改）。"), encoding="utf-8")
        self.assertEqual(self.commit("-a").returncode, 0)
        self.assertEqual(git(self.root, "rev-list", "--count", "--merges", "HEAD").strip(), "1")

    def test_a_merge_answers_for_the_limits_it_changes_itself(self):
        self.on_branch("other", self.root / "README.md", "那边\n")
        (self.root / "别的.md").write_text("这边\n", encoding="utf-8")
        self.commit_all("main moves on")
        self.assertEqual(self.hooked("merge", "-q", "--no-commit", "--no-ff", "other").returncode, 0)
        self.set_limit("规划/05_任务.md", notes_dated=1)         # the file itself is the same on both sides
        result = self.commit("-a")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("规划/05_任务.md：末尾的「附：历次变更说明」有 2 段", result.stderr)

    def test_an_old_branch_that_merges_the_check_in_answers_for_its_own_notes_only(self):
        kept = self.root.parent / "scripts"
        shutil.move(self.root / "scripts", kept)
        self.commit_all("before the check")
        self.on_branch("old", self.root / "README.md", "旧分支\n")
        git(self.root, "checkout", "-q", "-b", "old-with-note", "old")
        self.rules.write_text(RULES.replace("本节规定：", NOTE + "\n\n本节规定："), encoding="utf-8")
        self.commit_all("a note, before the check")
        git(self.root, "checkout", "-q", "main")
        shutil.move(kept, self.root / "scripts")
        self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")         # main is over: a web merge
        self.commit_all("the check")
        git(self.root, "checkout", "-q", "old")
        result = self.merge("main")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("不是这次提交带来的", result.stderr)
        git(self.root, "checkout", "-q", "old-with-note")
        result = self.merge("main")
        self.assertNotEqual(result.returncode, 0)
        blocked = result.stderr.split("本次不拦", 1)[1]
        self.assertIn("\n规划/08_业务规则/07_WDR.md：开头有 1 段", blocked)
        self.assertNotIn("\n规划/05_任务.md", blocked)

    def test_a_merge_within_the_limits_goes_through_without_a_second_secret_scan(self):
        self.on_branch("other", self.rules, RULES.replace("共 2 条。", "共 3 条。"))
        self.doc.write_text((DOC + APPENDIX).replace("正文。", "正文改了。"), encoding="utf-8")
        self.commit_all("main moves on")
        (self.bin / "gitleaks").unlink()
        result = self.merge("other")
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        self.assertEqual(git(self.root, "rev-list", "--count", "--merges", "HEAD").strip(), "1")

    def test_a_merge_does_not_answer_for_a_file_it_takes_over_unchanged(self):
        for conflict in (False, True):
            with self.subTest(conflict=conflict):
                branch = f"other-{conflict}"
                git(self.root, "checkout", "-q", "-b", branch)
                self.doc.write_text(with_note_on_top(DOC) + APPENDIX, encoding="utf-8")     # already over the limit there
                (self.root / "README.md").write_text(f"那边 {branch}\n", encoding="utf-8")
                self.commit_all(branch)
                git(self.root, "checkout", "-q", "main")
                (self.root / ("README.md" if conflict else "别的.md")).write_text("这边\n", encoding="utf-8")
                self.commit_all("main moves on")
                result = self.merge(branch)
                if conflict:
                    self.assertNotEqual(result.returncode, 0)
                    (self.root / "README.md").write_text("两边\n", encoding="utf-8")
                    result = self.commit("-a")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("不是这次提交带来的，本次不拦", result.stderr)
                self.assertIn("  规划/05_任务.md：开头有 2 段", result.stderr)
                git(self.root, "reset", "-q", "--hard", "HEAD~1")

    def test_the_secret_scan_still_decides(self):
        (self.root / "README.md").write_text("改了说明\n", encoding="utf-8")
        self.assertEqual(self.commit("-a", GITLEAKS_EXIT="1").returncode, 1)
        self.assertEqual((len(self.gitleaks_calls()), self.commits()), (1, 1))
        (self.bin / "gitleaks").unlink()
        result = self.commit("-a")
        self.assertEqual(result.returncode, 1)
        self.assertIn("未安装 gitleaks", result.stderr)
        self.assertEqual(self.commits(), 1)


class RepositoryTests(unittest.TestCase):
    def test_this_repository_is_within_its_registered_limits(self):
        code, out, err = run_main()
        self.assertEqual((code, err), (0, ""), err)
        self.assertIn("都在上限以内", out)

    def test_every_registered_file_exists(self):
        _, files = mod.parse_limits((REPO_ROOT / mod.LIMITS_REL).read_text(encoding="utf-8"))
        self.assertEqual([path for path in files if not (REPO_ROOT / path).is_file()], [])

    def test_the_opening_of_no_planning_file_carries_more_than_its_origin_note(self):
        for path, text in mod.worktree_sources(REPO_ROOT).items():
            with self.subTest(path=path):
                self.assertLessEqual(len(mod.head_of(text).dated), 1)


if __name__ == "__main__":
    unittest.main()
