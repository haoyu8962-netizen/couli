#!/usr/bin/env python3
"""The scripts follow check-code.py, and each of its rules still catches the mistake it was written for."""
import importlib.util
import re
import sys
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("check_code", SCRIPTS / "check-code.py")
code = importlib.util.module_from_spec(spec)
sys.modules["check_code"] = code
spec.loader.exec_module(code)

MAIN = "\nunittest.main()\n"
BAD = {
    "git-env": ['subprocess.run(["git", "status"], check=True)', 'subprocess.check_output(["git", *args])',
                'subprocess.Popen(["git"] + args)', 'subprocess.run("git status", shell=True, check=True)'],
    "test-git": ['subprocess.run(["git", "init"], check=True)' + MAIN],
    "no-main": ["class A(unittest.TestCase):\n    pass"],
    "number": ['parser.add_argument("--limit", type=int)', 'group.add_argument("--rate", type=float, default=1.0)',
               'p.add_argument("--limit", type=int)\nif args.limit == 3:\n    pass'],
    "encoding": ["Path(p).read_text()", "path.write_text(text)", 'open(p)', 'open(p, "w")', '(a / "b").read_text()'],
    "swallow": ["try:\n    f()\nexcept Exception:\n    x = {}", "try:\n    f()\nexcept:\n    pass",
                "try:\n    f()\nexcept (OSError, Exception) as error:\n    x = None"],
    "same-name": ["class A:\n    def test_a(self): pass\n    def test_a(self): pass"],
    "no-result": ['subprocess.run(["make"])'],
    "excuse": ["x = 1  # lint: encoding this line has nothing to excuse", "open(p)  # lint: encoding"],
}
GOOD = ['subprocess.run(["git", "status"], env=clean, check=True)', "subprocess.run(command, **options)",
        'done = subprocess.run(["make"])', 'open(p, "rb")', 'path.read_text(encoding="utf-8")', 'path.read_text("utf-8")',
        "try:\n    f()\nexcept OSError:\n    pass", "try:\n    f()\nexcept Exception as error:\n    say(error)",
        "try:\n    f()\nexcept Exception:\n    raise", "open(p)  # lint: encoding a FIFO that carries plain ASCII",
        'p.add_argument("--dry-days", type=int)\nrun(max(1, args.dry_days))',
        'p.add_argument("--limit", type=int)\nif args.limit < 0:\n    p.error("x")',
        "class A:\n    @property\n    def x(self): pass\n    @x.setter\n    def x(self, v): pass"]


class CodeRules(unittest.TestCase):
    def rules(self, text, path="scripts/a.py"):
        return {item.rule for item in code.lint(path, text)}

    def test_scripts_follow_the_rules(self):
        files = code.sources(code.ROOT)
        self.assertGreater(len(files), 20)
        found = [item for path in files for item in code.lint(path.relative_to(code.ROOT).as_posix(), path.read_text(encoding="utf-8"))]
        self.assertEqual([], [f"{item.path}:{item.line} [{item.rule}] {item.message}" for item in found])

    def test_each_rule_catches_its_mistake(self):
        self.assertEqual(set(re.findall(r"^([a-z]+-?[a-z]+) {2,}\S", code.__doc__, re.M)) | {"excuse"}, set(BAD))
        for rule, samples in BAD.items():
            for text in samples:
                with self.subTest(rule=rule, text=text):
                    self.assertIn(rule, self.rules(text, "scripts/test-a.py" if rule in ("test-git", "no-main") else "scripts/a.py"))

    def test_sound_code_passes(self):
        for text in GOOD:
            with self.subTest(text=text):
                self.assertEqual(set(), self.rules(text))


if __name__ == "__main__":
    unittest.main()
