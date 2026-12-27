#!/usr/bin/env python3
"""The repository's documents agree with themselves, and check-refs.py would notice if they did not.

test_every_rule_still_reads_the_real_documents plants one mistake per rule in a copy of the real documents. A rule
whose table was renamed or reshaped finds nothing and would pass for ever; here it fails instead.
"""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_refs", SCRIPTS / "check-refs.py")
refs = importlib.util.module_from_spec(spec)
sys.modules["check_refs"] = refs
spec.loader.exec_module(refs)

OVERVIEW, MODEL, RULE = "规划/00_总览与决策.md", "规划/04_数据模型与契约.md", "规划/08_业务规则/02_PROD_商品身份与标识.md"


class RealDocuments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tracked = refs.tracked_paths(refs.ROOT)
        cls.files = refs.read(refs.ROOT, cls.tracked)

    def test_documents_agree(self):
        found = refs.check(self.files, self.tracked)
        self.assertEqual([], [f"{item.path}:{item.line} [{item.rule}] {item.message}" for item in found])

    def test_every_rule_still_reads_the_real_documents(self):
        files, planted = dict(self.files), {}

        def add(rule, path, text, expect):
            files[path] = files[path].replace("\n## ", f"\n{text}\n\n## ", 1)
            self.assertIn(text, files[path])
            planted[rule] = expect

        def swap(rule, path, pattern, new, expect):
            files[path], times = re.subn(pattern, new, files[path], count=1, flags=re.M)
            self.assertEqual(1, times, f"{path} 里没有 {pattern}：写法变了，这条规则和本测试要一起改")
            planted[rule] = expect

        add("section", OVERVIEW, "见 04 §99.9。", "99.9")
        add("id", OVERVIEW, "按 BR-FUND-998 处理。", "BR-FUND-998")
        add("table", OVERVIEW, "| 甲 | 乙 |\n| --- | --- |\n| 1 | 2 | 3 |", "3")
        add("markup", OVERVIEW, "写成 <占位> 的样子，<owner> 也一样。", "owner")
        add("redline", OVERVIEW, "放在 /Users/" + "somebody/work 下。", "")
        add("file", OVERVIEW, "见 `docs/adr/9999-没有这份.md`。", "9999")
        add("board", OVERVIEW, "画板 `x-check.dc.html`（`0123456789abcdef`）与 `x-check.dc.html`（`fedcba9876543210`）。", "x-check")
        add("anchor", OVERVIEW, "见 [这里](#没有这一节)。", "没有这一节")
        swap("pending", "规划/08_业务规则/14_待决策汇总.md", r"^\| BR-PAY-02 .*\n", "", "BR-PAY-02")
        swap("register", OVERVIEW, r"^\| `docs/changes/20261225-小任务减负\.md` .*\n", "", "小任务减负")
        first = next(re.finditer(r"^\| (BR-PROD-\d+) .*$", files[RULE], re.M))
        files[RULE] = files[RULE].replace(first.group(0), first.group(0) + "\n" + first.group(0), 1)
        planted["duplicate"] = first.group(1)
        index = "规划/08_业务规则/README.md"
        row = next(m for m in re.finditer(r"^\| (BR-WDR-\d+) \| [^|]*\| 已确认.*$", files[index], re.M))
        files[index] = files[index].replace(row.group(0), row.group(0).replace("| 已确认", "| 废弃"), 1)
        planted["status"] = row.group(1)
        swap("count", "规划/05_里程碑与任务拆分.md", r"^(#### 3\.11\.1 .*)（\d+ 项）$", r"\1（9999 项）", "9999")
        swap("code", MODEL, r"^\| (30147)\b", "| 39999", "39999")

        found = refs.check(files, self.tracked)
        for rule, expect in planted.items():
            with self.subTest(rule=rule):
                self.assertTrue([item for item in found if item.rule == rule and expect in item.message],
                                [item for item in found if item.rule == rule][:5])
        listed = set(re.findall(r"^  ([a-z]+)  +\S", refs.__doc__, re.M))
        self.assertEqual(listed, set(planted), "每条规则都要在这里埋一处错")


class SmallSamples(unittest.TestCase):
    def found(self, text, rule, path="docs/guides/a.md", more=None, tracked=()):
        files = {path: text, **(more or {})}
        return [item.message for item in refs.check(files, set(files) | set(tracked)) if item.rule == rule]

    def test_what_is_only_an_example_is_left_alone(self):
        text = "# 甲\n\n```text\n见 04 §99，<占位>\n```\n\n用 `<owner>` 代替，路径 ~/a 或 ~/b，约 18～24。\n"
        for rule in ("section", "markup", "table"):
            self.assertEqual([], self.found(text, rule))

    def test_a_pair_of_tildes_is_a_strike_through(self):
        self.assertEqual(1, len(self.found("# 甲\n\n从 18~24 到 30~40。\n", "markup")))

    def test_a_mermaid_label_with_brackets_needs_quotes(self):
        for label, times in (("甲[乙(丙)]", 1), ('甲["乙(丙)"]', 0), ("甲[(库)]", 0), ("甲[乙]", 0)):
            with self.subTest(label=label):
                self.assertEqual(times, len(self.found(f"# 甲\n\n```mermaid\nflowchart LR\n  {label.replace('甲', 'A')} --> B\n```\n", "markup")))

    def test_links_to_headings_follow_the_way_github_names_them(self):
        text = "# 4.7 推广位（现状）\n\n[a](#47-推广位现状) [b](#4-7) [c](b.md#乙-1)\n"
        self.assertEqual(1, len(self.found(text, "anchor", more={"docs/guides/b.md": "# 乙\n\n## 乙\n"})))

    def test_records_of_the_past_may_name_what_has_moved(self):
        text = "# 甲\n\n见 `docs/guides/gone.md`。\n"
        self.assertEqual(1, len(self.found(text, "file")))
        self.assertEqual([], self.found(text, "file", path="docs/changes/20260101-甲.md"))
        self.assertEqual([], self.found(text, "file", tracked=("docs/guides/gone.md",)))

    def test_an_sdk_version_is_no_address(self):
        self.assertEqual([], self.found("# 甲\n\n微信 SDK 8.0.45.51。\n", "redline"))
        self.assertEqual(1, len(self.found("# 甲\n\n服务器在 203.0.113" + ".9。\n", "redline")))

    def test_an_exception_that_is_no_longer_needed_is_reported(self):
        self.assertTrue(any("BR-TEXT-27" in said for said in self.found("# 甲\n\n见 BR-TEXT-01。\n", "id", path=RULE, more={"规划/08_业务规则/README.md": "# 索引\n"})))


if __name__ == "__main__":
    unittest.main()
