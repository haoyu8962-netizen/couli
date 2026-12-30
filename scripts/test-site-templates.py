#!/usr/bin/env python3
"""What the documentation site's own templates and home page must keep to; read as text, Hugo is not needed.

F76  A file name with # in it cut the Edit and History links short: a path goes into a URL only when encoded.
F75  The home page described one build mode as if it were the only one.
"""
import re
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parent.parent / "site"
GITHUB_URL = re.compile(r'printf\s+"%s/(?:edit|blob|commits|raw|tree)/%s"\s+\$\w+\s+(\$\w+|\([^)]*\))')


class SiteTemplates(unittest.TestCase):
    def test_paths_are_encoded_before_they_become_github_links(self):
        used = 0
        for path in sorted((SITE / "layouts").rglob("*.html")):
            text = path.read_text(encoding="utf-8")
            for name in GITHUB_URL.findall(text):
                used += 1
                values = re.findall(re.escape(name) + r"\s*:?=\s*(.+?)-?}}", text) if name.startswith("$") else [name]
                values = [value for value in values if value.strip() != '""']
                self.assertTrue(values and all("urlquery" in value for value in values), f"{path.name}：{name} 没有编码就拼进了链接")
        self.assertGreaterEqual(used, 4, "没有找到编辑、历史链接：模板改了写法，这里要一起改")

    def test_home_page_names_no_mode_as_the_only_one(self):
        text = (SITE / "data/home/zh.yaml").read_text(encoding="utf-8")
        for line in text.splitlines():
            with self.subTest(line=line.strip()[:60]):
                self.assertNotRegex(line, r"已排除历史|已精简|过滤历史", "归档模式也用这一页")
                if re.search(r"\d+ 天", line):
                    self.assertIn("默认", line, "变更窗口可调，天数要说明是默认值")


if __name__ == "__main__":
    unittest.main()
