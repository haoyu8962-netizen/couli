#!/usr/bin/env python3
"""BR, D and CAP numbers are never removed, reused or renumbered (规划/08 README §0.2).

A number that was defined on main where this branch started must still be defined: a retired rule keeps its
row and says what replaces it. New numbers are fine."""
import unittest

import planning_baseline as pb


class IdStability(unittest.TestCase):
    def test_no_defined_number_disappears(self):
        commit = pb.base()
        if commit is None:
            self.skipTest("没有 origin/main 可比（check.sh 的密钥扫描一步会为此报错）")
        before, after = pb.defined_ids(pb.base_files(commit)), pb.defined_ids(pb.now_files())
        self.assertGreater(len(before), 300, "基线里读到的编号太少，多半是表格写法变了，这个测试已经失效")
        lost = sorted(before - after)
        self.assertFalse(lost, f"这些编号在主干上有定义行，现在没有了（作废也要保留编号，写替代条目）：{lost}")


if __name__ == "__main__":
    unittest.main()
