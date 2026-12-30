#!/usr/bin/env python3
"""Rules for the Python in scripts/, each one a kind of mistake this repository has already made.

    python3 scripts/check-code.py          exit 0 clean, 1 findings, 2 could not run

git-env    A git command run without env= takes GIT_DIR, GIT_INDEX_FILE … from whoever called it. Inside a hook
           that is another repository: a test once rewrote the history of the one it was started from (F01, F93).
test-git   The same in a test: go through git_test_support, which also shuts out the machine's own git settings.
no-main    check.sh starts each scripts/test-*.py as a program; without unittest.main() it runs nothing and passes.
number     argparse type=int lets 0, -1 and 99999999 through; "--limit -1" once sent nearly the whole batch (F27).
encoding   Text read or written without encoding= depends on the machine's locale; the pages are Chinese.
swallow    A broad except that drops the error makes "could not read" look like "there is nothing"
           (F21, F33, F34, F45). Use the error, raise, or say in a comment why nobody needs to know.
same-name  A second function with a name already taken in its scope silently replaces the first; for a test,
           the first one stops running.
no-result  subprocess.run without check= and without a look at the result hides a command that failed.

A place that is right as it is carries "# lint: <rule> <reason>" on its line or the one above. A comment that no
longer excuses anything is itself a finding, so the exceptions cannot outlive their cause.
"""
from __future__ import annotations

import ast
import re
import sys
import tokenize
from io import StringIO
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional

ROOT = Path(__file__).resolve().parent.parent
EXCUSE = re.compile(r"#\s*lint:\s*([a-z-]+)(.*)")
# Files whose edits are reserved to the owner (.claude/settings.json); their exceptions are kept here instead.
RESERVED = {("scripts/planning_baseline.py", "git-env"): "the hook's own index must not be replaced; it reads commits and names only"}


class Finding(NamedTuple):
    rule: str
    path: str
    line: int
    message: str


def called(node: ast.Call) -> str:
    """"subprocess.run" for subprocess.run(...), "open" for open(...), ".read_text" for any_expression.read_text(...)."""
    target = node.func
    if isinstance(target, ast.Name):
        return target.id
    if isinstance(target, ast.Attribute):
        return f"{target.value.id}.{target.attr}" if isinstance(target.value, ast.Name) else "." + target.attr
    return ""


def keyword(node: ast.Call, name: str) -> Optional[ast.expr]:
    return next((item.value for item in node.keywords if item.arg == name), None)


def spread(node: ast.Call) -> bool:
    return any(item.arg is None for item in node.keywords)       # **kwargs: cannot be judged from here


def runs_git(node: ast.Call) -> bool:
    if not called(node).startswith("subprocess.") or not node.args:
        return False
    command = node.args[0]
    if isinstance(command, ast.BinOp):
        command = command.left
    first = command.elts[0] if isinstance(command, (ast.List, ast.Tuple)) and command.elts else command
    return isinstance(first, ast.Constant) and isinstance(first.value, str) and first.value.split()[:1] == ["git"]


def broad(handler: ast.ExceptHandler) -> bool:
    kinds = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(kind is None or (isinstance(kind, ast.Name) and kind.id in ("Exception", "BaseException")) for kind in kinds)


def drops_error(handler: ast.ExceptHandler) -> bool:
    inside = [node for statement in handler.body for node in ast.walk(statement)]
    if any(isinstance(node, ast.Raise) for node in inside):
        return False
    return not (handler.name and any(isinstance(node, ast.Name) and node.id == handler.name for node in inside))


def lint(path: str, text: str) -> List[Finding]:
    tree = ast.parse(text, filename=path)
    lines = text.split("\n")
    comments: Dict[int, str] = {token.start[0]: token.string for token in tokenize.generate_tokens(StringIO(text).readline)
                                if token.type == tokenize.COMMENT}
    is_test = Path(path).name.startswith("test-")
    out: List[Finding] = []
    if is_test and "unittest.main(" not in text:
        out.append(Finding("no-main", path, 1, "文件末尾没有 unittest.main()，CI 会把它当作通过而一条也不跑"))

    # args.limit counts as bounded where it is compared with something or passed to max() or min().
    bounded = {leaf.attr for node in ast.walk(tree)
               for part in ([node.left, *node.comparators] if isinstance(node, ast.Compare)
                            and all(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops)
                            else node.args if isinstance(node, ast.Call) and called(node) in ("max", "min") else [])
               for leaf in [part] if isinstance(leaf, ast.Attribute)}

    def report(rule: str, node: ast.AST, message: str) -> None:
        out.append(Finding(rule, path, node.lineno, message))

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            name = called(node)
            if runs_git(node):
                if is_test and keyword(node, "env") is None:
                    report("test-git", node, "测试里的 git 走 git_test_support 的 git()，或给 env=fixture_env()")
                elif keyword(node, "env") is None and not spread(node):
                    report("git-env", node, "git 没有给 env=，会继承调用方（例如提交钩子）的 GIT_DIR、GIT_INDEX_FILE")
            if name.endswith(".add_argument") and isinstance(keyword(node, "type"), ast.Name) and keyword(node, "type").id in ("int", "float"):
                flag = next((str(item.value) for item in node.args if isinstance(item, ast.Constant) and str(item.value).startswith("--")), "--?")
                if flag[2:].replace("-", "_") not in bounded:
                    report("number", node, f"{flag} 不查范围，负数和 0 都会放行；用 max() 夹住 args.{flag[2:].replace('-', '_')}，或比较后 parser.error()")
            attribute = name.rsplit(".", 1)[-1]
            if not spread(node) and keyword(node, "encoding") is None:
                mode = keyword(node, "mode") or (node.args[1] if name == "open" and len(node.args) > 1 else None)
                binary = isinstance(mode, ast.Constant) and "b" in str(mode.value)
                positional = {"read_text": 0, "write_text": 1}.get(attribute)
                if (name == "open" and not binary) or (positional is not None and "." in name and len(node.args) <= positional):
                    report("encoding", node, "读写文字要写 encoding=\"utf-8\"")
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) and called(node.value) == "subprocess.run" \
                and keyword(node.value, "check") is None and not spread(node.value):
            report("no-result", node, "命令失败也没人知道：写 check=True，或接住结果看 returncode")
        if isinstance(node, ast.ExceptHandler) and broad(node) and drops_error(node):
            report("swallow", node, "什么错都接住又不说：缩小接的范围、用上错误内容，或注明为什么不必说")
        for body in (getattr(node, field, None) for field in ("body", "orelse", "finalbody")):
            seen: Dict[str, int] = {}
            for item in body if isinstance(body, list) else []:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    if item.name in seen and not item.decorator_list:
                        report("same-name", item, f"{item.name} 在第 {seen[item.name]} 行已经定义过，前一个不会再运行")
                    seen[item.name] = item.lineno

    kept, used = [], set()
    for finding in out:
        place = next((at for at in (finding.line, finding.line - 1) if at in comments
                      and (at == finding.line or lines[at - 1].lstrip().startswith("#"))
                      and (EXCUSE.search(comments[at]) or [None, None])[1] == finding.rule), None)
        if place:
            used.add(place)
        elif (path, finding.rule) not in RESERVED:
            kept.append(finding)
    for number, comment in comments.items():
        excuse = EXCUSE.search(comment)
        if excuse and number not in used:
            kept.append(Finding("excuse", path, number, f"这里已经没有 {excuse[1]} 要放行，删掉这条注释"))
        elif excuse and len(excuse[2].strip()) < 8:
            kept.append(Finding("excuse", path, number, "放行要写明原因"))
    return sorted(kept, key=lambda finding: finding.line)


def sources(root: Path) -> List[Path]:
    return sorted(path for path in (root / "scripts").rglob("*.py") if "__pycache__" not in path.parts)


def main() -> int:
    found: List[Finding] = []
    files = sources(ROOT)
    if not files:
        print("[code] ERROR: scripts/ 下没有读到 Python 文件", file=sys.stderr)
        return 2
    for path in files:
        try:
            found += lint(path.relative_to(ROOT).as_posix(), path.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, UnicodeDecodeError) as error:
            print(f"[code] ERROR: {path.name}: {error}", file=sys.stderr)
            return 2
    for finding in found:
        print(f"[code] {finding.path}:{finding.line} [{finding.rule}] {finding.message}")
    print(f"[code] 有 {len(found)} 处要改" if found else f"[code] OK，{len(files)} 个文件")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
