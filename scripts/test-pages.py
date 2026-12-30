#!/usr/bin/env python3
"""Open the board and the brand page in a headless Chrome and use them.

The two older interaction tests (test-kanban-ui.js, test-brand-ui.js) need playwright-cli and are run by hand, so
the bugs they were written for could come back unnoticed. These checks need only Chrome, which the CI runner has:
each page is loaded with scripts/page-checks/*.js behind its own scripts, and the result is read from the DOM.

No Chrome: skipped on a personal machine, a failure in CI (a check that silently stops running protects nothing).
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
CHECKS = SCRIPTS / "page-checks"
CHROMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome",
           "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium")


def chrome():
    named = os.environ.get("CHROME_BIN")
    return next((found for found in map(shutil.which, ([named] if named else []) + list(CHROMES)) if found), None)


def inline(source):
    return "<script>\n" + source.replace("</script", "<\\/script") + "\n</script>"


def with_checks(page, name, before=""):
    """The page with the shared helpers in front of its own scripts and its checks after them, in a scope of
    their own: the page has names such as `view` too."""
    common = (CHECKS / "common.js").read_text(encoding="utf-8")
    page = page.replace("<head>", "<head>" + before + inline(common), 1)
    head, tail = page.rsplit("</body>", 1)
    return head + inline("{\n" + (CHECKS / f"{name}.js").read_text(encoding="utf-8") + "\n}") + "</body>" + tail


def results(page, folder):
    file = folder / "page.html"
    file.write_text(page, encoding="utf-8")
    said = ""
    for attempt in range(3):        # Chrome itself sometimes dies on a loaded machine; a check that failed is never retried
        try:
            ran = subprocess.run(
                [chrome(), "--headless=new", "--disable-gpu", "--no-sandbox", "--no-first-run", "--disable-extensions",
                 "--allow-file-access-from-files", f"--user-data-dir={folder / f'profile-{attempt}'}", "--window-size=1440,1000",
                 "--virtual-time-budget=60000", "--dump-dom", file.as_uri()],
                capture_output=True, text=True, encoding="utf-8", timeout=60)
        except subprocess.TimeoutExpired:
            said = "60 秒没有结束"
            continue
        found = re.search(r'<script type="application/json" id="check-result">(.*?)</script>', ran.stdout, re.S)
        if found:
            return json.loads(html.unescape(found.group(1)))
        said = ran.stderr[-2000:]
    raise AssertionError("页面上的检查没有跑完：\n" + said)


class PageTests(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        if chrome() is None:
            if os.environ.get("CI"):
                raise AssertionError("CI 上没有 Chrome，页面检查没有运行")
            raise unittest.SkipTest("没有安装 Chrome")

    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True) if sys.version_info >= (3, 10) else tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def expect(self, page, least):
        found = results(page, self.folder)
        self.assertGreaterEqual(len(found), least, "有检查没有运行")
        self.assertEqual({}, {name: said for name, said in found.items() if said != "ok"})

    def test_board(self):
        absent = self.folder / "none"
        ran = subprocess.run([sys.executable, "-B", str(SCRIPTS / "kanban.py"), "--local", "--fetch", "0", "--code-repo", str(absent),
                              "--runs-dir", str(absent), "--export", str(self.folder / "board.html")], capture_output=True, text=True, timeout=60)
        self.assertEqual(0, ran.returncode, ran.stderr)
        page = (self.folder / "board.html").read_text(encoding="utf-8")
        data = re.search(r'(<script id="board-data" type="application/json">)(.*?)(</script>)', page, re.S)
        page = page.replace(data.group(0), data.group(1) + data.group(3))       # as served: the page asks for its data
        self.expect(with_checks(page, "kanban", f"<script>const boardData = {data.group(2)};</script>"), 9)

    def test_brand_page(self):
        folder = ROOT / "design" / "brand"
        page = (folder / "index.html").read_text(encoding="utf-8")
        self.expect(with_checks(page, "brand", f'<base href="{folder.as_uri()}/">'), 6)


if __name__ == "__main__":
    unittest.main()
