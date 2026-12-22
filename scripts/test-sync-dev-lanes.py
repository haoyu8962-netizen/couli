#!/usr/bin/env python3
"""Tests for scripts/sync-dev-lanes.py. Run: python3 scripts/test-sync-dev-lanes.py"""

from __future__ import annotations

import importlib.util
import sys
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from git_test_support import clone_repo, git, isolate_git as setUpModule

SCRIPTS = Path(__file__).resolve().parent


def load(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / filename)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


lanes = load("sync_dev_lanes", "sync-dev-lanes.py")
kb = lanes.load_script("kanban", "kanban.py")


def commit(repo: Path, path: str, text: str, message: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    git(repo, "add", "--", path)
    git(repo, "commit", "-q", "-m", message)


def page_data(**over):
    """The smallest data set render() accepts."""
    data = {
        "generated_at": datetime(2026, 12, 10, 15, 0, tzinfo=lanes.TZ), "fetched_at": "15:00:00",
        "planning": {}, "ledger": {"available": True, "sha": "abc1234", "committed_at": "12-05 10:30", "note": None},
        "runs_available": True, "spec_ref": {"sha": "0e96413", "behind": 0},
        "baseline": {"head": "1111111", "branch": "main", "remote": {"ref": "refs/remotes/origin/main", "sha": "1111111",
                                                                  "committed_at": 1796437812},
                     "ahead": 0, "behind": 0, "missing_commits": [], "missing_changes": [], "dirty": 0},
        "freeze": {"known": True, "on": False, "reason": "", "lanes": []}, "orch_lanes": [], "notices": [],
        "code_prs": [], "plan_prs": None, "lines": [], "running": [], "todo": [], "recent": [], "recent_chores": 0,
        "decisions": [], "decision_urls": {}, "owner_items": [], "operations": None, "acceptance": None,
        "warnings": [], "code_web": "https://github.com/o/code", "plan_web": "https://github.com/o/plan",
    }
    data.update(over)
    return data


class CellTests(unittest.TestCase):
    def test_cell_cannot_break_the_table_or_the_page(self) -> None:
        cell = lanes.md_cell("a | b\nc <script>x</script> {{< hack >}}")
        self.assertNotIn("\n", cell)
        self.assertIn("a \\| b", cell)
        self.assertNotIn("<script>", cell)
        self.assertNotIn("{{<", cell)

    def test_cell_is_clipped(self) -> None:
        self.assertEqual(lanes.md_cell("一二三四五六", 4), "一二三…")

    def test_mask_hides_addresses_links_and_contacts(self) -> None:
        text = lanes.mask("默认连 203.0.113.7，见 https://console.example.com/a?b=1 ，联系 ops@example.com 或 13800138000")
        for leaked in ("203.0.113.7", "console.example.com", "ops@", "13800138000"):
            self.assertNotIn(leaked, text)
        self.assertIn("［邮箱已隐去］", text)
        # the e-mail rule itself must hide the local part, even where the domain is not a known top-level domain
        self.assertNotIn("alice", lanes.mask("联系 alice@example.de"))
        # version numbers, commit prefixes, file names, times and long branch names are left alone
        for kept in ("OINK v1.8.0，头 f6a5e8706adf", "见 staging-build-ship.sh 与 identity-admin.module.ts、notices.md",
                     "12-05 10:38:00 起跑", "分支 ops/B1-26a-entry-with-a-very-long-descriptive-name-20261207",
                     "见 .claude/settings.local.json 与 .env.local、auth.internal.ts", "调用 kb::Repo 与 std::vector",
                     "类型标注 a :: b，区间 10:30–11:45", "按 1：1：1：1：1 分配", "分成 5：3：1：1：0",
                     "步骤 1：2：3：4：5：6", "评分 a：b：c：d：e", "按 100：200：300：400：500 分配", "预算 100：50：30：20：10",
                     "时间 2026：12：10：08：30", "比例 1000：500：250：125：60", "见 example.cn_backup 与 x_example.com、foo_bar.cc",
                     "见settings.local.json 与 foo.dev.ts"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_mask_leaves_api_names_file_names_code_and_times_alone(self) -> None:
        # a dotted name that goes on after the domain is an API or a file, and a token never starts mid-word
        for kept in ("B2-07 接 taobao.tbk.item.info.get 与 taobao.top.auth.token.refresh", "见 foo.dev.ts 与 app.io.ts",
                     "见 risk-wdr-sublines-four-states.png 与 risk-baseline-30201f0.json",
                     "kb::Repo、std::vector、c0ffee::1、v1::2", "区间 10:30–11:45，12-05 10:38:00 起，耗时 00:07:22",
                     "**粗体** 与 _斜体_，任务 B1-13o 与 CT-06", "（+4 / −3）：:27 改断言"):
            self.assertEqual(lanes.mask(kept), kept)
        # a lone name shaped exactly like a host cannot be told from one, so it is masked on purpose
        self.assertEqual(lanes.mask("item.info 无结果"), "［网址已隐去］ 无结果")

    def test_short_ipv6_is_decided_by_the_standard_library(self) -> None:
        for text in ("fcab::abcd", "dead::beef", "2001:db8::1", "fe80::1", "::1", "2001：db8：：1", "fcab：：abcd"):
            self.assertEqual(lanes.mask(text), "［地址已隐去］", text)
        # two words made only of hex letters around "::" are a valid address and cannot be told from one
        for text in ("a::b", "face::add"):
            self.assertEqual(lanes.mask(text), "［地址已隐去］", text)
        # a bare "::", a name glued to a letter before it, and two colons of different kinds are left alone
        for kept in ("::", "见 :: 号", "std::move", "Foo::class", "kb::Repo", "（见上）：:27"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_more_host_suffixes_are_masked_and_file_names_are_not(self) -> None:
        for text in ("console.example.de", "admin.example.fr", "node.example.jp/admin", "www.example.uk", "cdn.example.club",
                     "shop.example.com.au", "a.b.example.kr:8443/x"):
            self.assertEqual(lanes.mask(text), "［网址已隐去］", text)
        self.assertEqual(lanes.mask("访问admin.example.fr见下"), "访问［网址已隐去］见下")
        # these suffixes need three labels: with two they are everyday names in code and prose
        for kept in ("i18n.de", "zh.tw", "en.au", "README.de", "messages.fr", "index.club", "book.mobi", "notes.wiki"):
            self.assertEqual(lanes.mask(kept), kept)
        # and some are no host suffix here at all, because the project's own text is full of them: its package
        # name, property paths, macOS app bundles, file names (each of these was once masked by mistake)
        for kept in ("改 com.couli.app 的签名", "com.couli.app/clipboard-records.json", "withWorker（worker.app 后插 links）",
                     "/Applications/DevEco-Studio.app/Contents/tools/emulator/Emulator", "this.app 与 req.app、Runner.app",
                     "app/proguard-rules.pro", "pay.biz.<biz_type>.platforms 覆盖登记的可售端", "ModifyExistingDeclaration.br 注释写清",
                     "logo.ai 与 logo-mark.ai", "key.pub", "theme.colors.red", "res.data.tv", "ssl.ca 与 row.tr、table.th",
                     "site.example.app", "api.example.ai", "shop.example.tv", "model.pt 与 pt.br", "navigator.ua"):
            self.assertEqual(lanes.mask(kept), kept)
        for kept in ("taobao.tbk.item.info.get", "jd.union.open.goods.query", "check-devlog.py", "kanban.test.ts",
                     "ops/approvals.yaml", "schema.sql", "v1.8.0", "order.status", "user.id", "res.data.id", "foo.spec.tsx",
                     "settings.local.json", "a.d.ts", "package.json", "B3-03k", "README.md", "build.sh", "lib.rs"):
            self.assertEqual(lanes.mask(kept), kept)
        # a suffix that is also a word or a file extension is not recognised without a scheme, but is with one
        self.assertEqual(lanes.mask("api.example.id"), "api.example.id")
        self.assertEqual(lanes.mask("见 https://api.example.id/x"), "见 ［网址已隐去］")

    def test_a_link_ends_where_its_clause_does(self) -> None:
        # Chinese text has no spaces: the link stops at the punctuation that closes its clause
        self.assertEqual(lanes.mask("api.example.com/v1，然后改配置"), "［网址已隐去］，然后改配置")
        self.assertEqual(lanes.mask("见 https://console.example.com/a?b=1。下一步交给 be"), "见 ［网址已隐去］。下一步交给 be")
        self.assertEqual(lanes.mask("（详见 nas.local/share）再说"), "（详见 ［网址已隐去］）再说")
        self.assertEqual(lanes.mask("见「https://x.example.com/a」和『build.lan:8080/x』"), "见「［网址已隐去］」和『［网址已隐去］』")
        # closing punctuation the link ran into is put back
        self.assertEqual(lanes.mask("(see https://x.example.com/a)."), "(see ［网址已隐去］).")
        self.assertEqual(lanes.mask("[文档](https://x.example.com/a) 与 [二](shop.example.cn/b)"), "[文档](［网址已隐去］) 与 [二](［网址已隐去］)")
        self.assertEqual(lanes.mask('Get "https://x.example.com/v2/": net/http'), 'Get "［网址已隐去］": net/http')
        self.assertEqual(lanes.mask("example.com: 说明"), "［网址已隐去］: 说明")
        # the whole path goes, Chinese letters in it too, and what follows the punctuation is still read
        self.assertEqual(lanes.mask("打开 https://x.example.com/文档/内部?a=1 看"), "打开 ［网址已隐去］ 看")
        self.assertEqual(lanes.mask("见 x.example.com/a，回调 203.0.113.9，联系 ops@example.com"),
                         "见 ［网址已隐去］，回调 ［地址已隐去］，联系 ［邮箱已隐去］")

    def test_phone_numbers_with_a_country_code_and_more_kinds_of_token(self) -> None:
        for text in ("+8613800138000", "8613800138000", "+86 138 0013 8000", "0086-13800138000"):
            self.assertEqual(lanes.mask(text), "［号码已隐去］", text)
        self.assertEqual(lanes.mask("WhatsApp+8613812345679 待复核"), "WhatsApp［号码已隐去］ 待复核")
        for kept in ("订单 202612100000138001380", "金额 8613.80", "86 个任务，13 条线"):
            self.assertEqual(lanes.mask(kept), kept)
        # written in pieces so that no secret scanner takes a test value for a real key
        for token in ("sk_" + "live_" + "abcdefghijklmnopqrstuvwx", "sk_" + "test_" + "abcdefghijklmnopqrstuvwx",
                      "AIza" + "SyA1234567890abcdefghijklmnopqrstu", "glpat" + "-abcdefghijklmnopqrst",
                      "eyJ" + "hbGciOiJIUzI1NiJ9" + ".eyJ" + "zdWIiOiIxIn0" + ".abc"):
            self.assertEqual(lanes.mask(f"令牌 {token} 已作废"), "令牌 ［令牌已隐去］ 已作废", token[:6])
        for kept in ("task_sk_live_mode", "risk_live_check", "见 eyJ 开头的字段", "AIza 前缀"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_mask_is_not_fooled_by_other_spellings(self) -> None:
        samples = {
            "全角 ２０３．０．１１３．７ 地址": "203.0.113.7",
            "大写 HTTPS://Console.Example.COM/a": "Console.Example",
            "不带协议 api-stg.example.cn:8443/v1 与 pay.example.wang": "example",
            "六版 2001:db8:85a3:0:0:8a2e:370:7334": "8a2e",
            "六版缩写 2001:db8::1 与 fe80::a1b2%en0": "db8",
            "紧跟冒号 IPv6:2001:db8::1": "db8",
            "紧跟冒号 addr:fe80::1": "fe80",
            "紧跟冒号 地址:fe80::1": "fe80",
            "全角冒号 2001：db8：：1": "db8",
            "全角冒号 2001：db8：85a3：0：0：8a2e：370：7334": "8a2e",
            "冒号前缀 addr:2001:db8:85a3:0:0:8a2e:370:7334": "8a2e",
            "后跟全角冒号 fe80::1：见下": "fe80",
            "后跟全角冒号 2001:db8:85a3:0:0:8a2e:370:7334：见下": "8a2e",
            "后跟冒号 2001:db8:85a3:0:0:8a2e:370:7334: 见下": "8a2e",
            "紧跟字母 a 2001:db8:1:2:3:4:5:6x": "db8",
            "国家码紧跟中文 shop.example.co.uk见下": "example",
            "国家码紧跟中文 example.com.au的接口": "example",
            "国家码后跟下划线 shop.example.co.uk_": "example",
            "前面紧跟中文 访问shop.example.com 与 连nas.local失败": "example",
            "斜体 _api.example.cn_ 说明": "example",
            "内网主机紧跟中文 nas.local上": "nas",
            "令牌紧贴前一个词 xghp_abcdefghijklmnopqrstuvwx12": "abcdefghijkl",
            "令牌紧贴前一个词 xAKIAABCDEFGHIJKLMNOP 与 xLTAIabcdefghijkl": "ABCDEFGHIJ",
            "国家码 www.example.com.au/x 与 shop.example.co.uk": "example",
            "令牌在括号里 (sk-abcdefghijklmnopqrstuvwx)": "abcdefghijkl",
            "内网主机 fixture.local 与 build-box.lan:8080/x、db.internal": "fixture",
            "手机 138-0013-8000 或 138 0013 8000": "0013",
            "令牌 sk-abcdefghijklmnopqrstuvwx 与 ghp_abcdefghijklmnopqrstuvwxyz0123456789": "abcdefghijkl",
        }
        for text, leaked in samples.items():
            masked = lanes.mask(text)
            self.assertNotIn(leaked, masked, text)
            self.assertIn("已隐去", masked, text)

    def test_a_link_glued_to_the_word_before_it_is_masked(self) -> None:
        # Chinese text has no spaces, so a scheme often follows a character directly
        for text, want in (("后台见https://admin.example.app/login?token=abc", "后台见［网址已隐去］"),
                           ("链接为wss://push.example.app/ws，再看", "链接为［网址已隐去］，再看"),
                           ("见ftp://files.internal-box/x", "见［网址已隐去］"),
                           ("abchttps://x.example.app/a 与 2http://x.example.app/b", "abc［网址已隐去］ 与 2［网址已隐去］")):
            self.assertEqual(lanes.mask(text), want, text)
        self.assertNotIn("example", lanes.mask("见 _https://x.example.app/_"))

    def test_an_address_at_the_end_of_a_sentence_is_masked(self) -> None:
        self.assertEqual(lanes.mask("服务器是 203.0.113.1."), "服务器是 ［地址已隐去］.")
        self.assertEqual(lanes.mask("Server is at 203.0.113.12. Next step"), "Server is at ［地址已隐去］. Next step")
        self.assertEqual(lanes.mask("IP 203.0.113.1．"), "IP ［地址已隐去］.")      # the full-width period is folded first
        for kept in ("v 1.2.3.4.5", "1.2.3.4.5 版", "版本 10.2.0.1.7。"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_a_phone_number_is_masked_in_the_form_the_page_shows(self) -> None:
        # md_cell() folds every run of white space into one space, so the masks must see the folded text
        for text in ("电话 138  0013  8000", "电话 138\t0013\t8000", "电话 138\u30000013\u30008000", "电话 138\xa00013\xa08000",
                     "电话 138－0013－8000", "电话 １３８－００１３－８０００", "电话 +86－138－0013－8000"):
            self.assertEqual(lanes.free_cell(text), "电话 ［号码已隐去］", repr(text))
        self.assertEqual(lanes.free_cell("订单  202612100000138001380 共 2  件"), "订单 202612100000138001380 共 2 件")

    def test_an_email_takes_only_the_address_and_versions_are_no_address(self) -> None:
        self.assertEqual(lanes.mask("请发邮件至ops@example.com确认后再改"), "请发邮件至［邮箱已隐去］确认后再改")
        self.assertEqual(lanes.mask("邮箱是 张三ops@example.com。"), "邮箱是 张三［邮箱已隐去］。")
        self.assertEqual(lanes.mask("见 a.b+c@mail.example.com.cn."), "见 ［邮箱已隐去］.")
        for kept in ("图标 logo@2x.png 和 icon@3x.webp", "react@18.3.1、zod@3.23.8", "exceljs pulled buffers@0.1.1 with",
                     "封面 cover@dark.svg"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_masking_a_long_line_takes_linear_time(self) -> None:
        import time
        for text in ("进度说明" * 5000, "a" * 20000, "1" * 20000, "a." * 10000, "a-" * 10000):
            started = time.perf_counter()
            lanes.free_cell(text, 130)
            self.assertLess(time.perf_counter() - started, 0.5, text[:4])      # it took 1.3 to 1.6 s each before

    def test_the_markdown_around_a_link_stays_closed(self) -> None:
        for text, want in (("见 `https://x.example.com/a` 和 `foo` 两处", "见 `［网址已隐去］` 和 `foo` 两处"),
                           ("见`https://x.example.com/a`和", "见`［网址已隐去］`和"),
                           ("配置 `api.example.cn/v1` 与 `bar`", "配置 `［网址已隐去］` 与 `bar`"),
                           ("见 **https://x.example.com/a**再说", "见 **［网址已隐去］**再说"),
                           ("见 ~~https://x.example.com/a~~已废弃", "见 ~~［网址已隐去］~~已废弃"),
                           ("见 *https://x.example.com/a* 与 _https://x.example.app/_", "见 *［网址已隐去］* 与 _［网址已隐去］_")):
            self.assertEqual(lanes.mask(text), want, text)
        # one tilde is part of a path, and Chinese text glued to a path still goes with it
        self.assertEqual(lanes.mask("见 https://x.example.com/~user/a 吧"), "见 ［网址已隐去］ 吧")
        self.assertEqual(lanes.mask("详见 example.com/a后再定，谢谢"), "详见 ［网址已隐去］，谢谢")

    def test_a_ratio_with_ascii_colons_is_no_ipv6_address(self) -> None:
        for kept in ("按 1:1:1:1:1 分配", "比例 3:2:1:1:1", "步骤 1:2:3:4:5:6:7"):
            self.assertEqual(lanes.mask(kept), kept)
        # eight groups are an address whichever colons they use, and fewer groups before "::" are taken whole
        for text in ("2001:db8:85a3:0:0:8a2e:370:7334", "1：2：3：4：5：6：7：8", "2001:db8:85a3:0:0::1"):
            self.assertEqual(lanes.mask(text), "［地址已隐去］", text)

    def test_a_host_that_begins_with_a_dotted_quad_is_masked_whole(self) -> None:
        for text, want in (("预览地址 203.0.113.12.example.com 已上线", "预览地址 ［网址已隐去］ 已上线"),
                           ("见 203.0.113.12.example.org/admin", "见 ［网址已隐去］"),
                           ("203.0.113.12.internal 机器", "［网址已隐去］ 机器")):
            self.assertEqual(lanes.mask(text), want, text)
        for kept in ("升级到 1.2.3.4.md", "v1.2.3.4.beta"):          # a file name or a version, as before
            self.assertEqual(lanes.mask(kept), kept)

    def test_a_full_ipv6_address_glued_to_a_word_and_a_mac_address_are_masked(self) -> None:
        for text, want in (("地址 vfe80:0:0:0:0:0:0:1", "地址 v［地址已隐去］"), ("地址 1fe80:0:0:0:0:0:0:1", "地址 1［地址已隐去］"),
                           ("网卡 00:1A:2B:3C:4D:5E", "网卡 ［地址已隐去］"), ("MAC aa:bb:cc:dd:ee:ff。", "MAC ［地址已隐去］。"),
                           # after a label and a colon, glued to a letter, and with seven or eight pairs
                           ("MAC:00:1A:2B:3C:4D:5E", "MAC:［地址已隐去］"), ("MAC：00:1A:2B:3C:4D:5E", "MAC：［地址已隐去］"),
                           ("网卡地址：00:1A:2B:3C:4D:5E", "网卡地址：［地址已隐去］"), ("eth0:00:1a:2b:3c:4d:5e", "eth0:［地址已隐去］"),
                           ("x00:1A:2B:3C:4D:5E", "x［地址已隐去］"), ("MAC 00:1A:2B:3C:4D:5E:7F", "MAC ［地址已隐去］"),
                           ("EUI fa:ce:00:1A:2B:3C:4D:5E", "EUI ［地址已隐去］")):
            self.assertEqual(lanes.mask(text), want, text)
        # a time, and a ratio of two-digit numbers written with full-width colons, are no address
        for kept in ("时间 12:30:45", "预算 10：20：30：40：50：60", "按 1:1:1:1:1:1 分配", "时间 2026:12:10:08:30"):
            self.assertEqual(lanes.mask(kept), kept)

    def test_an_email_under_a_punycode_chinese_or_digit_domain_is_masked(self) -> None:
        for text, want in (("ops@xn--fiqs8s.xn--55qx5d", "［邮箱已隐去］"), ("联系 ops@例子.中国确认", "联系 ［邮箱已隐去］确认"),
                           ("联系 ops@3x.example.com", "联系 ［邮箱已隐去］"), ("联系 hr@51x.example.cn 确认", "联系 ［邮箱已隐去］ 确认")):
            self.assertEqual(lanes.mask(text), want, text)
        self.assertEqual(lanes.mask("图标 x@1.5x.png"), "图标 x@1.5x.png")

    def test_stars_or_tildes_inside_a_link_do_not_end_it(self) -> None:
        for text, want in (("见 https://**x.example.com/a**", "见 ［网址已隐去］**"),
                           ("见 https://x.example.com/a**b** 完", "见 ［网址已隐去］** 完"),
                           ("见 ssh://**box9/a 与 http://~~box9/b", "见 ［网址已隐去］ 与 ［网址已隐去］")):
            self.assertEqual(lanes.mask(text), want, text)


class CommitTitleTests(unittest.TestCase):
    def test_task_is_found_behind_a_conventional_prefix(self) -> None:
        self.assertEqual(lanes.commit_task("B2-19c：京东订单页 (#1142)"), "B2-19c")
        self.assertEqual(lanes.commit_task("feat(agent): B3-03t 接真模型的接线 (#1143)"), "B3-03t")
        self.assertEqual(lanes.commit_task("fix: CT-06zzzzze 超时 (#9)"), "CT-06zzzzze")
        self.assertEqual(lanes.commit_task("feat(agent): point the prompt ref at version 2 (#1144)"), "")
        # bookkeeping commits name a task but are not work on it
        self.assertEqual(lanes.commit_task("chore(ops): B3-03t done（#1143） (#1145)"), "")
        self.assertEqual(lanes.commit_task("ops(tasks)：CT-24zzw 台账补丁 1 (#1150)"), "")
        self.assertEqual(lanes.commit_task("说明里提到 B3-03t 的提交"), "")


class NoticeTests(unittest.TestCase):
    def test_three_field_layout(self) -> None:
        notice = lanes.parse_notice("- 2026-12-07 02:43 | **ops → 编排（抄 be）：收 D10-4151** | ops → 编排 | ① 正文 | 更多")
        self.assertEqual(notice["when"], "12-07 02:43")
        self.assertEqual(notice["sender"], "ops")
        self.assertEqual(notice["route"], "ops → 编排")
        self.assertTrue(notice["headline"].startswith("ops → 编排（抄 be）：收 D10-4151"))

    def test_inline_route_layout_and_trailing_pipe(self) -> None:
        notice = lanes.parse_notice("- 2026-12-06 05:22 | be → 编排（自动报）：B1-13o 实现 r1 链结束：rc=3 |")
        self.assertEqual(notice["sender"], "be")
        self.assertEqual(notice["route"], "be → 编排（自动报）")
        self.assertEqual(notice["headline"], "B1-13o 实现 r1 链结束：rc=3")

    def test_headline_without_route(self) -> None:
        notice = lanes.parse_notice("- 2026-12-05 13:37 | **规划会话：负责人回「合并 #52」** | 规划会话 → ops（抄 be、funds） | 正文")
        self.assertEqual(notice["sender"], "规划会话")
        self.assertEqual(notice["headline"], "规划会话：负责人回「合并 #52」")

    def test_other_lines_are_ignored(self) -> None:
        self.assertIsNone(lanes.parse_notice("## 2026-12"))
        self.assertIsNone(lanes.parse_notice("  - 2026-12-05 13:37 | 缩进的续行"))

    def test_only_the_tail_of_a_long_log_is_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp)
            (runs / "B3-lane").mkdir()
            old = "- 2026-10-01 00:00 | old → 编排：很早的一条\n" * 20000
            (runs / "B3-lane" / "notices.md").write_text(old + "- 2026-12-09 06:35 | ops → 编排：最新一条\n", encoding="utf-8")
            notices = lanes.read_notices(runs)
            self.assertEqual(notices[-1]["headline"], "最新一条")
            self.assertLess(len(notices), 20001)
            self.assertTrue(all(notice["sender"] for notice in notices))
        self.assertEqual(lanes.read_notices(Path("/nonexistent-runs")), [])


class BaselineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.origin = root / "origin"
        self.origin.mkdir()
        git(self.origin, "init", "-q", "-b", "main")
        commit(self.origin, "docs/changes/20261201-甲.md", "# 甲\n", "docs: first")
        self.clone = root / "clone"
        clone_repo(self.origin, self.clone)

    def remote(self):
        git(self.clone, "fetch", "-q", "origin")
        return kb.Repo(self.clone).ref()

    def test_level_checkout_reports_no_drift(self) -> None:
        base = lanes.baseline(kb, self.clone, self.remote())
        self.assertEqual((base["ahead"], base["behind"]), (0, 0))
        self.assertEqual(base["missing_changes"], [])
        self.assertEqual(lanes.drift_lines(base), [])

    def test_lagging_checkout_names_the_missing_change_records(self) -> None:
        commit(self.origin, "docs/changes/20261204-乙.md", "# 乙\n", "docs: second (#2)")
        commit(self.origin, "规划/00.md", "x\n", "docs: third (#3)")
        commit(self.clone, "notes.md", "local\n", "docs: local only")
        base = lanes.baseline(kb, self.clone, self.remote())
        self.assertEqual((base["ahead"], base["behind"]), (1, 2))
        self.assertEqual(base["missing_changes"], ["docs/changes/20261204-乙.md"])
        self.assertEqual([title for _, title in base["missing_commits"]], ["docs: third (#3)", "docs: second (#2)"])
        text = "\n".join(lanes.drift_lines(base))
        self.assertIn("落后远端主干 2 个提交", text)
        self.assertIn("20261204-乙.md", text)

    def test_uncommitted_mirror_sources_are_counted(self) -> None:
        (self.clone / "docs" / "changes" / "20261209-草稿.md").write_text("# 草稿\n", encoding="utf-8")
        (self.clone / "unrelated.txt").write_text("x\n", encoding="utf-8")
        self.assertEqual(lanes.baseline(kb, self.clone, self.remote())["dirty"], 1)

    def test_the_advised_command_clears_a_lag_seen_through_the_private_ref(self) -> None:
        commit(self.origin, "docs/changes/20261204-乙.md", "# 乙\n", "docs: second (#2)")
        self.assertTrue(kb.Repo(self.clone).fetch())                   # moves refs/kanban/main only, not origin/main
        behind = lanes.baseline(kb, self.clone, kb.Repo(self.clone).ref())
        self.assertEqual(behind["behind"], 1)
        git(self.clone, "merge", "-q", "origin/main")                  # the advice the page used to give: no effect
        self.assertEqual(lanes.baseline(kb, self.clone, kb.Repo(self.clone).ref())["behind"], 1)
        git(self.clone, *lanes.PULL_ADVICE.split()[1:], "-q")
        level = lanes.baseline(kb, self.clone, kb.Repo(self.clone).ref())
        self.assertEqual((level["behind"], lanes.drift_lines(level)), (0, []))

    def test_ahead_and_uncommitted_work_is_noted_not_called_level(self) -> None:
        commit(self.clone, "docs/guides/本机.md", "local\n", "docs: local only")
        (self.clone / "规划").mkdir()
        (self.clone / "规划" / "草稿.md").write_text("x\n", encoding="utf-8")
        base = lanes.baseline(kb, self.clone, self.remote())
        self.assertEqual(lanes.drift_lines(base), [])
        notes = "\n".join(lanes.drift_notes(base))
        self.assertIn("1 个提交还没有合并到远端主干", notes)
        self.assertIn("1 个文件未提交", notes)
        self.assertEqual(lanes.drift_notes(lanes.baseline(kb, self.origin, None)), [])
        broken = dict(base, behind=None)
        self.assertIn("比较失败", lanes.drift_lines(broken)[0])

    def test_no_remote_main_is_said_plainly(self) -> None:
        base = lanes.baseline(kb, self.origin, kb.Repo(self.origin).ref())     # a repository without a remote
        self.assertIsNone(base["remote"])
        self.assertIn("无法判断", lanes.drift_lines(base)[0])


class RenderTests(unittest.TestCase):
    def test_level_page_has_no_drift_warning(self) -> None:
        page = lanes.render(page_data())
        self.assertTrue(page.startswith("---\ntitle: 开发线总览"))
        self.assertNotIn("[!WARNING]", page)
        self.assertIn("与远端主干一致", page)
        self.assertIn("规划仓库：没有查到最新的列表", page)     # plan_prs None: gh unavailable or its answer too old
        self.assertIn("代码仓库：没有打开的 PR", page)

    def test_lagging_page_lists_commits_and_missing_records(self) -> None:
        base = dict(page_data()["baseline"], behind=2, ahead=1,
                    missing_commits=[("aaaaaaa", "docs: second (#2)"), ("bbbbbbb", "docs: third | pipe (#3)")],
                    missing_changes=["docs/changes/20261204-乙.md"])
        page = lanes.render(page_data(baseline=base))
        self.assertIn("> [!WARNING] 本站镜像落后远端主干 2 个提交", page)
        self.assertIn("`aaaaaaa` docs: second (#2)", page)
        self.assertIn("docs: third \\| pipe", page)
        self.assertIn("`20261204-乙.md`", page)
        self.assertIn("`git pull --no-rebase origin main`", page)

    def test_a_lane_worked_on_by_another_session_is_not_called_idle(self) -> None:
        # the registered session of a lane can be gone while another session keeps the lane moving;
        # a fresh announcement is the sign, and the page must not read as "nobody is on it"
        lane = {"name": "ops", "allowed": True, "alive": False, "seen": 1796163224, "held_until": None,
                "last_notice": "12-10 14:20", "last_notice_at": "2026-12-10 14:20"}
        stale = dict(lane, name="be", last_notice="12-10 09:00", last_notice_at="2026-12-10 09:00")
        page = lanes.render(page_data(orch_lanes=[lane, stale]))      # generated at 15:00
        self.assertIn("| `ops` | 登记的会话没在跑，近 2 小时有公告 |", page)
        self.assertIn("| `be` | 没在跑 |", page)
        self.assertIn("编排登记了 2 条线，其中 0 条登记的会话在跑。另有 1 条线近 2 小时内发过公告", page)
        self.assertFalse(lanes.announced_lately({"last_notice_at": None}, datetime(2026, 12, 10, 15, 0, tzinfo=lanes.TZ)))
        self.assertFalse(lanes.announced_lately({"last_notice_at": "2026-12-10 16:00"}, datetime(2026, 12, 10, 15, 0, tzinfo=lanes.TZ)))
        self.assertEqual(lanes.parse_notice("- 2026-12-10 14:20 | ops → 编排：起实现")["at"], "2026-12-10 14:20")

    def test_every_typed_field_is_masked_whichever_column_it_lands_in(self) -> None:
        # what a writer typed can carry an address in any field: the route of a notice, the reason of the
        # freeze, the title of a task — the promise on the page is about all of them, not about one column
        page = lanes.render(page_data(
            freeze={"known": True, "on": True, "reason": "冻结期生效，详见 ops-box.lan:9000/freeze", "lanes": ["ops"]},
            notices=[{"when": "12-09 06:35", "sender": "ops@198.51.100.7", "route": "ops@198.51.100.7 → 编排（2001:db8::1）",
                      "headline": "连 fixture.local 复现"},
                     {"when": "12-09 06:40", "sender": "be@build.internal", "route": "", "headline": "无路由的一条"}],
            running=[{"id": "B1-13o", "line": "B1", "title": "实名适配器，回调 203.0.113.9", "step": "已认领", "session": "orchestrator",
                      "expired": False, "acquired": "12-05 10:25", "heartbeat": "12-05 10:25"}],
            todo=[{"id": "B2-07h", "line": "B2", "title": "对账，见 nas.local/share", "type": "impl", "ready": True, "stuck": False, "deps": []}],
            recent=[{"sha": "ea8d5fa", "when": 1796399092, "task": "B2-19c", "title": "B2-19c：接 api-stg.example.cn", "pr": 1142}],
            baseline={"head": "1111111", "branch": "main", "ahead": 0, "behind": 1, "missing_changes": [], "dirty": 0,
                      "remote": {"ref": "refs/remotes/origin/main", "sha": "2222222", "committed_at": 1796437812},
                      "missing_commits": [("abc1234", "同步 见 docs-box.lan/x")]},
            code_prs=([{"number": 1153, "title": "接 192.0.2.44 的回调", "created": "2026-12-05T02:38:00Z", "draft": False,
                        "labels": []}], datetime(2026, 12, 10, 14, 55, tzinfo=lanes.TZ)),
            decisions=[{"path": "docs/changes/20261210-x.md", "date": "2026-12-10", "title": "决定：回调 198.51.100.8",
                        "site": None, "github": None, "local": True, "same": True}],
            owner_items=[{"id": "Q-A1", "title": "回调地址用 198.51.100.99 还是域名", "group": "06 A 节", "due": "", "overdue": False,
                          "site": None, "github": None}],
        ))
        # one distinct address per call site of free_cell() in render(), so that turning any one of them
        # back into a plain cell leaks its own address and fails here
        for leaked in ("198.51.100.7", "2001:db8", "fixture.local", "build.internal", "ops-box.lan", "203.0.113.9", "nas.local",
                       "example.cn", "docs-box.lan", "192.0.2.44", "198.51.100.8", "198.51.100.99"):
            self.assertNotIn(leaked, page, leaked)
        self.assertGreaterEqual(page.count("已隐去］"), 12)

    def test_doc_health_rows_and_error_are_masked(self) -> None:
        page = lanes.render(page_data(docs={"error": None, "findings": [
            {"level": "ERROR", "path": "devlog/a.md", "url": "/devlog/a/", "line": 3, "message": "写了地址 203.0.113.50"},
            {"level": "WARN", "path": "devlog/b.md", "url": "/devlog/b/", "line": 4, "message": "写了主机 admin.example.fr 与 fe80::1"}],
            "dated": [{"date": "2026-12-10", "title": "联调 console.example.de", "url": "/devlog/c/", "status": "现行", "draft": False}]}))
        for leaked in ("203.0.113.50", "example.fr", "fe80", "example.de"):
            self.assertNotIn(leaked, page, leaked)
        self.assertIn("[devlog/a.md](/devlog/a/)", page)
        self.assertIn("[联调 ［网址已隐去］](/devlog/c/)", page)
        page = lanes.render(page_data(docs={"error": "读不到 nas.example.de 上的文件", "findings": [], "dated": []}))
        self.assertNotIn("example.de", page)
        self.assertIn("这次没能检查手写页面（读不到 ［网址已隐去］ 上的文件）。", page)

    def test_draft_rows_without_public_urls_are_plain_labels(self):
        page = lanes.render(page_data(docs={"error": None,
            "findings": [{"level": "WARN", "path": "devlog/draft.md", "url": None, "line": 3, "message": "草稿"}],
            "dated": [{"date": "2026-12-10", "title": "联调记录", "url": None, "status": "现行", "draft": True}]}))
        self.assertIn("联调记录", page)
        self.assertIn("devlog/draft.md", page)
        for text in ("[联调记录](", "[devlog/draft.md](", "](None)"):
            self.assertNotIn(text, page)

    def test_the_other_typed_columns_are_masked_too(self) -> None:
        # a status, a due date, a step, a note, a warning: typed by people or carrying the text of an error
        page = lanes.render(page_data(
            warnings=["06 解析出错（OSError: 读不到 warn.example.com/x）"],
            ledger={"available": True, "sha": "abc1234", "committed_at": "12-05 10:30", "note": "台账取自 note.example.com"},
            baseline={"head": "1111111", "branch": "fix/branch.example.com", "ahead": 0, "behind": 0, "missing_changes": [], "dirty": 0,
                      "remote": {"ref": "refs/remotes/origin/main", "sha": "1111111", "committed_at": 1796437812}, "missing_commits": []},
            freeze={"known": True, "on": True, "reason": "", "lanes": ["lane.example.com"]},
            running=[{"id": "B1-13o", "line": "B1", "title": "实名适配器", "step": "等 step.example.com 回调", "session": "sess.example.com",
                      "expired": False, "acquired": "12-05 10:25", "heartbeat": "12-05 10:25"}],
            todo=[{"id": "B2-07h", "line": "B2", "title": "对账", "type": "type.example.com", "ready": True, "stuck": False, "deps": []}],
            code_prs=([{"number": 1153, "title": "回调", "created": "2026-12-05T02:38:00Z", "draft": False,
                        "labels": ["label.example.com"]}], datetime(2026, 12, 10, 14, 55, tzinfo=lanes.TZ)),
            owner_items=[{"id": "Q-A1", "title": "回调地址", "group": "见 group.example.com", "due": "等 due.example.com 上线后", "overdue": False,
                          "site": None, "github": None}],
            docs={"error": None, "findings": [], "dated": [
                {"date": "2026-12-10", "title": "联调", "url": "/devlog/c/", "status": "见 status.example.com", "draft": False}]},
        ))
        for field in ("warn", "note", "branch", "lane", "step", "sess", "type", "label", "group", "due", "status"):
            self.assertNotIn(f"{field}.example.com", page, field)
        self.assertGreaterEqual(page.count("［网址已隐去］"), 11)
        # the page says what the masking recognises and what it does not
        self.assertIn("这只是兜底，认得的写法有限", page)

    def test_sections_render_their_rows(self) -> None:
        page = lanes.render(page_data(
            freeze={"known": True, "on": True, "reason": "冻结期自 2026-12-02 起生效", "lanes": ["ops", "be"]},
            orch_lanes=[{"name": "ops", "allowed": True, "alive": False, "seen": 1796163224,
                         "held_until": 1798675253, "last_notice": "12-09 06:35"},
                        {"name": "content", "allowed": False, "alive": None, "seen": None,
                         "held_until": 4102444800, "last_notice": None}],
            code_prs=([{"number": 1152, "title": "补丁 | 连 10.0.0.8", "created": "2026-12-05T02:38:00Z", "draft": False,
                        "labels": ["owner-approved-abc"]}], datetime(2026, 12, 10, 14, 55, tzinfo=lanes.TZ)),
            notices=[{"when": "12-09 06:35", "sender": "ops", "route": "ops → 编排", "headline": "见 https://x.example/y"}],
            lines=[{"id": "B1", "name": "交易后端", "total": 37, "merged": 24, "in_progress": 5, "todo": 0, "planned": 6,
                    "parked": 2, "subs_done": 691, "subs_total": 696, "subs_running": 1, "subs_todo": 4,
                    "last_merge": 1796123433}],
            running=[{"id": "B1-13o", "line": "B1", "title": "实名适配器", "step": "已认领", "session": "orchestrator",
                      "expired": True, "acquired": "12-05 10:25", "heartbeat": "12-05 10:25"}],
            todo=[{"id": "B2-07h", "line": "B2", "title": "对账", "type": "impl", "ready": False, "stuck": False,
                   "deps": [{"id": "B2-07g", "done": True, "void": False, "known": True},
                            {"id": "B2-07x", "done": False, "void": False, "known": True}]},
                  {"id": "B2-08g", "line": "B2", "title": "月结", "type": "impl", "ready": False, "stuck": True,
                   "deps": [{"id": "B2-08a", "done": False, "void": True, "known": True},
                            {"id": "ZZ-99", "done": False, "void": False, "known": False}]}],
            recent=[{"sha": "ea8d5fa", "when": 1796399092, "task": "B2-19c", "title": "B2-19c：京东订单页", "pr": 1142}],
            recent_chores=3,
            decisions=[{"path": "docs/changes/20261206-丙.md", "date": "2026-12-06", "title": "丙", "local": False,
                        "site": None, "github": "https://github.com/o/plan/blob/main/docs/changes/x.md", "same": False},
                       {"path": "docs/changes/20261202-丁.md", "date": "2026-12-02", "title": "丁", "local": True,
                        "site": "/decisions/changes/2026-12/20261202-d/", "github": None, "same": True},
                       {"path": "docs/changes/20261201-戊.md", "date": "2026-12-01", "title": "戊（更正）", "local": True,
                        "site": "/decisions/changes/2026-12/20261201-e/", "same": False,
                        "github": "https://github.com/o/plan/blob/main/docs/changes/e.md"}],
            owner_items=[
                {"id": "Q-A12", "title": "字号封顶", "group": "06 A 节", "due": "DSX-85 开工前", "overdue": False,
                 "site": "/plan/06-open-questions/", "github": "https://github.com/o/plan/blob/main/06.md"},
                {"id": "活动 #1", "title": "扣回的细节 | 怎么办", "group": "06 [活动] 待确认", "due": "", "overdue": False,
                 "site": None, "github": "https://github.com/o/plan/blob/main/06.md"},
                {"id": "Q-A13", "title": "商店截图里的平台标识", "group": "06 A 节", "due": "W7 提审前", "overdue": True,
                 "site": "/plan/06-open-questions/", "github": None},
                {"id": "C-30", "title": "拼多多自购系数", "group": "08 §14.3", "due": "—", "overdue": False, "site": None, "github": None},
                {"id": "C-33", "title": "钱包预估合计", "group": "08 §14.3", "due": "", "overdue": False, "site": None, "github": None},
            ],
            operations={"total": 318, "planned": 13}, acceptance={"exists": False, "rows": 0, "passed": 0},
        ))
        self.assertIn("冻结开关**开着**，编排只拉起放行名单里的线：`ops`、`be`。", page)
        self.assertIn("| `ops` | 没在跑 | 12-02 06:13 | 暂停到 12-31 08:00 | 12-09 06:35 |", page)
        # the lane the freeze holds back is in a folded block, without the columns that say nothing about it
        self.assertIn("> [!DETAILS] 冻结期内停着的 1 条线\n>\n> | 线 | 会话进程 | 上次在跑 | 最近公告 |", page)
        self.assertIn("> | `content` | 查不到 | — | — |", page)
        self.assertIn("[#1152](https://github.com/o/code/pull/1152)", page)
        self.assertNotIn("10.0.0.8", page)
        self.assertNotIn("x.example", page)
        # one table per source: twelve columns in one table do not fit the page
        self.assertIn("| **B1** 交易后端 | 37 | 24 | 0 | 5 | 0 | 6 | 2 |", page)
        self.assertIn("| **B1** | 691 / 696 | 1 | 4 | 12-01 19:10 |", page)
        self.assertIn("{.wide .compact}", page)
        # in-flight work and the backlog fit the page: five columns at most, the line only where the id does not say it
        self.assertIn("| 任务 | 标题 | 步骤 | 会话 | 认领于 / 最近心跳 |", page)
        self.assertIn("| `B1-13o` | 实名适配器 | 已认领 | orchestrator | 12-05 10:25（已过期） |", page)
        self.assertIn("> [!DETAILS] 还在等依赖的 1 个任务\n>\n> | 任务 | 类型 | 标题 | 依赖 |", page)
        self.assertIn("> | `B2-07h` | impl | 对账 | `B2-07g`、**`B2-07x`** |", page)
        self.assertIn("| 任务 | 类型 | 标题 | 依赖 | 依赖情况 |", page)
        self.assertIn("| `B2-08g` | impl | 月结 | **`B2-08a`**（已作废）、**`ZZ-99`**（台账里没有） | **卡住，要改依赖** |", page)
        self.assertIn("共 2 个，其中 0 个依赖已齐，1 个卡在不会再合并的依赖上", page)
        self.assertIn("代码仓库有 1 个打开的 PR（查询于 14:55）", page)
        self.assertIn("[戊（更正）](https://github.com/o/plan/blob/main/docs/changes/e.md) | **站内是本机版本，与远端主干不同**", page)
        self.assertNotIn("/decisions/changes/2026-12/20261201-e/", page)        # the differing local copy is not offered
        self.assertIn("[#1142](https://github.com/o/code/pull/1142)", page)
        self.assertIn("同期还有 3 个台账维护提交", page)
        self.assertIn("**本机缺这份文件，本站没有**", page)
        self.assertIn("[丁](/decisions/changes/2026-12/20261202-d/) | 已同步", page)
        self.assertIn("规划文档里还有 5 项写着等负责人拍板或确认，其中 1 项已过登记的期限。", page)
        # each item is named and says where it is written; the one past its date comes first, then the one with a date
        owner = [line for line in page.split("\n") if line.startswith(("| Q-", "| C-", "| 活动"))]
        self.assertEqual(owner, [
            "| Q-A13 | 商店截图里的平台标识 | **W7 提审前（已过）** | [06 A 节](/plan/06-open-questions/) |",
            "| Q-A12 | 字号封顶 | DSX-85 开工前 | [06 A 节](/plan/06-open-questions/) |",
            "| 活动 #1 | 扣回的细节 \\| 怎么办 | — | [06 \\[活动\\] 待确认](https://github.com/o/plan/blob/main/06.md) |",
            "| C-30 | 拼多多自购系数 | — | 08 §14.3 |",
            "| C-33 | 钱包预估合计 | — | 08 §14.3 |"])
        self.assertIn("305 / 318 个已实现", page)
        self.assertIn("还没有验收记录文件", page)
        # every table row has as many cells as its header
        header, tables = None, 0
        for line in page.split("\n"):
            line = line[2:] if line.startswith("> |") else line            # a table inside a folded block
            if line.startswith("| "):
                cells = len(line.replace("\\|", "").strip().strip("|").split("|"))
                tables += header is None
                header = header or cells
                self.assertEqual(cells, header, line)
            else:
                header = None
        self.assertEqual(tables, 13)           # owner, 2 lane tables, running, PRs, notices, 2 progress tables, 2 backlog tables, merges, decisions, baseline

    def test_what_needs_attention_comes_first(self) -> None:
        page = lanes.render(page_data())
        titles = [line.split(" {#")[0] for line in page.split("\n") if line.startswith("## ")]
        self.assertEqual(titles, ["## 现在的情况", "## 等负责人拍板或确认", "## 冻结与放行", "## 编排线现状", "## 在途任务", "## 在途 PR",
                                  "## 最近公告", "## 各线进度", "## 台账里待开工的任务", "## 近 7 天合并到代码仓库主干", "## 最新决定",
                                  "## 开发文档体检", "## 基线", "## 口径"])
        # every anchor other pages link to is still there
        for anchor in ("baseline", "freeze", "orch-lanes", "open-prs", "notices", "lines", "inflight", "todo", "merged", "decisions",
                       "owner-open", "doc-health", "notes", "now"):
            self.assertEqual(page.count("{#" + anchor + "}"), 1, anchor)
        # the summary says one thing per section and links to it; an empty state says so in words
        summary = page.split("## 现在的情况 {#now}")[1].split("## ")[0].strip().split("\n")
        self.assertEqual(summary, [
            "- 规划文档里没有等负责人拍板的事项。",
            "- **冻结开关没有打开**，编排按常规拉起各线。",
            "- 现在没有会话认领任务。",
            "- **在途 PR**：代码仓库 0 个，规划仓库没有查到。[在途 PR](#open-prs)",
            "- 台账里没有待开工的任务。",
            "- 近 7 天没有功能提交合并到代码仓库主干。",
            "- **文档体检**：这次没能检查手写页面。[开发文档体检](#doc-health)",
            "- **本站镜像**：本机规划工作树与远端主干一致。[基线](#baseline)"])

    def test_the_summary_counts_what_the_sections_show(self) -> None:
        lane = lambda name, alive, notice=None: {"name": name, "allowed": True, "alive": alive, "seen": None, "held_until": None,
                                                 "last_notice": notice and notice[5:], "last_notice_at": notice}
        page = lanes.render(page_data(
            freeze={"known": True, "on": True, "reason": "", "lanes": ["idle", "busy", "run"]},
            orch_lanes=[lane("idle", False), lane("busy", False, "2026-12-10 14:20"), lane("run", True),
                        dict(lane("off", False), allowed=False)],
            running=[{"id": "B1-13o", "line": "B1", "title": "甲", "step": "已认领", "session": None, "expired": True,
                      "acquired": "12-05 10:25", "heartbeat": "12-05 10:25"}],
            code_prs=([], datetime(2026, 12, 10, 14, 55, tzinfo=lanes.TZ)),
            plan_prs=([{"number": 55, "title": "乙", "created": "2026-12-10T02:38:00Z", "draft": False, "labels": []}],
                      datetime(2026, 12, 10, 14, 55, tzinfo=lanes.TZ)),
            todo=[{"id": "B2-07h", "line": "B2", "title": "丙", "type": "impl", "ready": True, "stuck": False, "deps": []},
                  {"id": "B2-07i", "line": "B2", "title": "丁", "type": "impl", "ready": False, "stuck": True,
                   "deps": [{"id": "ZZ-99", "done": False, "void": False, "known": False}]}],
            lines=[{"id": "B1", "name": "交易后端", "total": 37, "merged": 24, "in_progress": 5, "todo": 0, "planned": 6, "parked": 2,
                    "subs_done": 691, "subs_total": 696, "subs_running": 1, "subs_todo": 4, "last_merge": None},
                   {"id": "B2", "name": "资金后端", "total": 3, "merged": 1, "in_progress": 1, "todo": 1, "planned": 0, "parked": 0,
                    "subs_done": 9, "subs_total": 10, "subs_running": 0, "subs_todo": 1, "last_merge": None}],
            recent=[{"sha": "ea8d5fa", "when": 1796399092, "task": "B2-19c", "title": "戊", "pr": 1142}],
            decisions=[{"path": "docs/changes/20261210-x.md", "date": "2026-12-10", "title": "己", "site": None, "github": None,
                        "local": True, "same": True}],
            docs={"error": None, "dated": [], "findings": [
                {"level": "ERROR", "check": "links", "path": "devlog/a.md", "url": "/devlog/a/", "line": 3, "message": "链接失效"},
                {"level": "WARN", "check": "draft-age", "path": "devlog/b.md", "url": "/devlog/b/", "line": 1, "message": "草稿放了很久"}]},
            baseline=dict(page_data()["baseline"], behind=0, ahead=4, dirty=5),
        ))
        summary = page.split("## 现在的情况 {#now}")[1].split("## ")[0].strip().split("\n")
        self.assertEqual(summary, [
            "- 规划文档里没有等负责人拍板的事项。",
            "- **冻结开关开着**，只放行 3 条线：`idle`、`busy`、`run`。[冻结与放行](#freeze)",
            "- 编排登记了 4 条线：1 条登记的会话在跑，另有 1 条近 2 小时内发过公告（由别的会话在推进）。[编排线现状](#orch-lanes)",
            "- **在途任务 1 个**，其中 1 个认领已过期且近 90 分钟没有运行记录。[在途任务](#inflight)",
            "- **在途 PR**：代码仓库 0 个，规划仓库 1 个。[在途 PR](#open-prs)",
            "- **台账里待开工 2 个**，其中 1 个依赖已齐，1 个卡住要改依赖。[待开工的任务](#todo)",
            "- **进度**：规划任务 40 个，已合并 25 个、进行中 6 个；台账子任务已合并 700 / 706。[各线进度](#lines)",
            "- 近 7 天有 1 个功能提交合并到代码仓库主干。[近期合并](#merged)",
            "- 最新一份已合并的变更记录：2026-12-10「己」。[最新决定](#decisions)",
            "- **文档体检**：手写页面有 1 个错误、1 个提醒。[开发文档体检](#doc-health)",
            "- **本站镜像**：本机规划工作树落后 0 个提交，领先 4 个提交，另有 5 个文件未提交。[基线](#baseline)"])
        # lanes the freeze lets run: the running one first, then the one that announced lately, then the idle one
        shown = [line.split(" | ")[0] for line in page.split("\n") if line.startswith("| `")
                 and line.split(" | ")[0] in ("| `idle`", "| `busy`", "| `run`")]
        self.assertEqual(shown, ["| `run`", "| `busy`", "| `idle`"])
        self.assertIn("冻结期放行的 3 条线，在跑的和刚发过公告的排在前面：", page)
        self.assertIn("> | `off` | 没在跑 | — | — |", page)
        # work somebody can act on now is shown, the stuck one first; nothing waits, so nothing is folded
        todo = [line.split(" | ")[0] for line in page.split("\n") if line.startswith("| `B2-07")]
        self.assertEqual(todo, ["| `B2-07i`", "| `B2-07h`"])
        self.assertNotIn("还在等依赖的", page)

    def test_a_long_list_for_the_owner_is_cut_and_says_so(self) -> None:
        many = [{"id": f"Q-{number}", "title": "题", "group": "06", "due": "", "overdue": False, "site": None, "github": None}
                for number in range(lanes.OWNER_ROWS + 3)]
        page = lanes.render(page_data(owner_items=many))
        self.assertIn(f"规划文档里还有 {lanes.OWNER_ROWS + 3} 项", page)
        self.assertEqual(sum(line.startswith("| Q-") for line in page.split("\n")), lanes.OWNER_ROWS)
        self.assertIn("另有 3 项没有列出。", page)

    def test_without_a_freeze_no_lane_is_folded(self) -> None:
        lane = {"name": "ops", "allowed": True, "alive": True, "seen": None, "held_until": None, "last_notice": None}
        page = lanes.render(page_data(orch_lanes=[lane]))
        self.assertIn("| `ops` | **在跑** | — | 到点可拉起 | — |", page)
        self.assertNotIn("[!DETAILS]", page)
        self.assertNotIn("冻结期放行的", page)
        # and a backlog where everything waits has no table outside the folded block
        waiting = {"id": "B2-07h", "line": "B2", "title": "对账", "type": "impl", "ready": False, "stuck": False,
                   "deps": [{"id": "B2-07g", "done": False, "void": False, "known": True}]}
        page = lanes.render(page_data(todo=[waiting]))
        self.assertIn("> | `B2-07h` | impl | 对账 | **`B2-07g`** |", page)
        self.assertNotIn("\n| `B2-07h`", page)
        self.assertNotIn("下面先列现在能处理的", page)
        # a task filed under a line its id does not start with says so; claim and heartbeat times are both shown when they differ
        page = lanes.render(page_data(
            running=[{"id": "FU-12", "line": "B3", "title": "补测", "step": "实现中", "session": None, "expired": False,
                      "acquired": "12-10 23:45", "heartbeat": "12-10 23:59"},
                     {"id": "B1-26a", "line": "B1", "title": "环境", "step": "实现中", "session": None, "expired": False,
                      "acquired": "—", "heartbeat": "—"}],
            todo=[dict(waiting, id="FU-13", line="B3")]))
        self.assertIn("| `FU-12`（B3 线） | 补测 | 实现中 | — | 12-10 23:45 / 12-10 23:59 |", page)
        self.assertIn("| `B1-26a` | 环境 | 实现中 | — | — |", page)
        self.assertIn("> | `FU-13`（B3 线） | impl | 对账 | **`B2-07g`** |", page)
        # the note at the top is the stamp alone; what the page is, is said once, under the notes at the end
        self.assertEqual(page.split("\n\n")[1].count("\n"), 1, page.split("\n\n")[1])
        self.assertIn("## 口径 {#notes}\n\n- 这是一张视图，不是状态的来源", page)


class WriteTests(unittest.TestCase):
    def test_unchanged_state_does_not_rewrite_the_page(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "devlog" / "lanes.md"
            first = lanes.render(page_data())
            self.assertTrue(lanes.write_page(first, dest))
            later = lanes.render(page_data(generated_at=datetime(2026, 12, 10, 16, 30, tzinfo=lanes.TZ), fetched_at="16:30:00"))
            self.assertNotEqual(first, later)
            self.assertFalse(lanes.write_page(later, dest))
            self.assertEqual(dest.read_text(encoding="utf-8"), first)
            changed = lanes.render(page_data(recent_chores=1))
            self.assertTrue(lanes.write_page(changed, dest))
            self.assertEqual([path.name for path in dest.parent.iterdir()], ["lanes.md"])      # no temp files left


class OpenPrTests(unittest.TestCase):
    def setUp(self) -> None:
        lanes.PR_CACHE.clear()
        self.addCleanup(lanes.PR_CACHE.clear)

    def test_fetch_mode_is_not_a_clock_value(self):
        fresh = lanes.render(page_data(fetch_tried=True))
        offline = lanes.render(page_data(fetch_tried=False, fetched_at=None))
        failed = lanes.render(page_data(fetch_tried=True, fetch_failed=True))
        earlier = lanes.render(page_data(fetch_tried=False, fetch_failed=True))
        self.assertFalse(lanes.same_page(fresh, offline))
        self.assertFalse(lanes.same_page(offline, failed))
        self.assertFalse(lanes.same_page(failed, earlier))

    def test_a_limit_has_a_lookahead_row(self):
        import json
        from unittest import mock
        from types import SimpleNamespace
        web = "https://github.com/org/repo"
        for n in (59, 60, 61, 110):
            def reply(cmd, **kwargs):
                take = int(cmd[cmd.index("--limit") + 1])
                return SimpleNamespace(returncode=0, stdout=json.dumps([{"number": i + 1} for i in range(min(take, n))]).encode())
            with mock.patch.object(lanes.subprocess, "run", side_effect=reply):
                page = lanes.render(page_data(code_web=web, code_prs=lanes.open_prs(web, True)))
            if n > 60:
                self.assertGreaterEqual(page.count("至少 61 个"), 2)
                self.assertIn("只列 60", page)
            else:
                self.assertIn(f"代码仓库 {n} 个", page)
                self.assertNotIn("至少 61 个", page)

    def test_local_ledger_and_divergent_spec_are_not_merges(self):
        page = lanes.render(page_data(ledger={"available": False, "local_only": True, "sha": "badd00d", "local_count": 1},
                                      spec_ref={"sha": "1234567", "ahead": 3, "behind": 0}))
        self.assertIn("代码仓库本地检出", page)
        self.assertNotIn("两个仓库都读远端主干", page)
        self.assertNotIn("台账子任务已合并", page)
        for ahead, behind, label in ((3, 0, "领先"), (3, 2, "分叉"), (None, None, "未知")):
            page = lanes.render(page_data(spec_ref={"sha": "1234567", "ahead": ahead, "behind": behind}))
            row = next(s for s in page.splitlines() if "1234567" in s)
            self.assertIn(label, row)
            self.assertNotIn("一致", row)

    def test_a_stale_answer_is_not_shown_as_the_present(self) -> None:
        from datetime import timedelta
        from unittest import mock
        web = "https://github.com/o/code"
        asked = datetime(2026, 12, 10, 15, 0, tzinfo=lanes.TZ)
        good = mock.Mock(returncode=0, stdout=b'[{"number": 7, "title": "t", "createdAt": "2026-12-05T02:38:00Z", "isDraft": false, "labels": [{"name": "x"}]}]')
        with mock.patch.object(lanes.subprocess, "run", return_value=good):
            rows, when = lanes.open_prs(web, True, asked)
        self.assertEqual((rows[0]["number"], rows[0]["labels"], when), (7, ["x"], asked))
        # a minute later, no query: the cached answer, still stamped with when gh gave it
        self.assertEqual(lanes.open_prs(web, False, asked + timedelta(minutes=1))[1], asked)
        # gh fails from then on: the old list is kept only until it is too old to stand for the present
        with mock.patch.object(lanes.subprocess, "run", return_value=mock.Mock(returncode=1, stdout=b"")):
            self.assertEqual(lanes.open_prs(web, True, asked + timedelta(minutes=5))[1], asked)
            self.assertEqual(lanes.open_prs(web, True, asked + timedelta(seconds=lanes.PR_MAX_AGE + 1)), (None, None))
        with mock.patch.object(lanes.subprocess, "run", side_effect=OSError("no gh")):
            self.assertEqual(lanes.open_prs("https://github.com/o/other", True, asked), (None, None))
        self.assertEqual(lanes.open_prs(None, True, asked), (None, None))


class CollectTests(unittest.TestCase):
    """collect() against real temporary repositories and a board that returns fixed ledger data."""

    def setUp(self) -> None:
        from types import SimpleNamespace
        from unittest import mock
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.plan_origin, self.plan = root / "plan-origin", root / "plan"
        self.code_origin, self.code = root / "code-origin", root / "code"
        for origin in (self.plan_origin, self.code_origin):
            origin.mkdir()
            git(origin, "init", "-q", "-b", "main")
        commit(self.plan_origin, "docs/changes/20261201-甲.md", "# 甲\n", "docs: 甲 (#1)")
        commit(self.plan_origin, "规划/06_待补信息清单.md", "# 问题\nQ-A13\n", "docs: add owner question")
        for title in ("B2-19c：京东订单页 (#1142)", "feat(agent): B3-03t 接真模型的接线 (#1143)",
                      "chore(ops): B3-03t done（#1143） (#1145)", "ops(tasks)：CT-24zzw 台账补丁 1 (#1150)"):
            git(self.code_origin, "commit", "-q", "--allow-empty", "-m", title)
        for origin, clone in ((self.plan_origin, self.plan), (self.code_origin, self.code)):
            clone_repo(origin, clone)
        (root / "runs").mkdir()
        entries = [
            {"id": "B3-03t", "status": "done", "state": "done", "title": "接线", "deps": [], "type": "impl", "pr": 1143},
            {"id": "B3-03u", "status": "todo", "state": "todo", "title": "下一段", "deps": ["B3-03t", "B3-03x", "ZZ-99", "QA-01a"], "type": "impl"},
            {"id": "B3-03v", "status": "todo", "state": "todo", "title": "再下一段", "deps": ["B3-03t", "QA-01a"], "type": "impl"},
            {"id": "B3-03x", "status": "void", "state": "void", "title": "作废的", "deps": [], "type": "impl"},
        ]
        orphan = {"id": "QA-01a", "status": "done", "title": "没有对应 05 任务的条目", "deps": [], "type": "test"}
        board_data = {
            "tasks": [{"id": "B3-03", "line": "B3", "ledger": entries}],
            "lines": [{"id": "B3", "name": "Agent 后端", "total": 1, "states": {"in_progress": 1}}],
            "ledger": {"entries": [*entries, orphan], "metrics": {}}, "warnings": [],
            "open_items": [
                {"id": "Q-A13", "kind": "decision", "status": "open", "owner": "负责人", "group": "06 A 节", "title": "商店截图",
                 "due": "W7 提审前（长说明）", "due_short": "W7 提审前", "overdue": True, "src": {"file": "规划/06_待补信息清单.md", "line": 113}},
                {"id": "C-30", "kind": "decision", "status": "open", "owner": "负责人（资金口径）", "group": "08 §14.3", "title": "系数",
                 "due": "", "due_short": "", "overdue": False, "src": {"file": "规划/08_业务规则/14_待决策汇总.md", "line": 262}},
                {"id": "Q-B1", "kind": "decision", "status": "open", "owner": "编排", "group": "06 B 节", "title": "不归负责人"},
                {"id": "Q-A2", "kind": "decision", "status": "done", "owner": "负责人", "group": "06 A 节", "title": "已定"},
                {"id": "Q-A3", "kind": "decision", "status": "open", "owner": "负责人", "group": "06 A 节", "title": "重复登记", "same_as": "Q-A13"},
                {"id": "M-1", "kind": "material", "status": "open", "owner": "负责人", "group": "06 C 节", "title": "资料不是决定"},
            ],
            "sources": {"planning": {}, "ledger": {"web_url": None, "available": True}, "runs": {"available": True}, "spec_ref": {}},
        }
        board = SimpleNamespace(plan=kb.Repo(self.plan), code=kb.Repo(self.code), runs=root / "runs",
                                fetch=lambda: None, get=lambda: board_data)
        self.board, self.board_data = board, board_data
        key = (str(self.code), str(root / "runs"))
        patches = [mock.patch.object(kb, "ROOT", self.plan), mock.patch.dict(lanes.BOARDS, {key: board}),
                   mock.patch.object(lanes, "doc_health", return_value={"error": None, "findings": [], "dated": []}),
                   mock.patch.object(lanes, "site_urls", return_value={"docs/changes/20261201-甲.md": "/decisions/changes/2026-12/20261201-a/",
                                                                       "规划/06_待补信息清单.md": "/plan/06-open-questions/"})]
        for patch in patches:
            patch.start()
            self.addCleanup(patch.stop)
        self.collect = lambda: lanes.collect(code_repo=str(self.code), runs_dir=str(root / "runs"),
                                             orch_dir=str(root / "no-orch"), fetch=False)

    def test_successful_fetch_of_same_commit_uses_fresh_clock_even_when_board_is_cached(self):
        self.board.plan.fetch_at = datetime(2026, 12, 10, 8, 30, tzinfo=lanes.TZ)
        self.assertIsNone(self.board_data["sources"]["planning"].get("fetched_at"))
        self.assertEqual(self.collect()["fetched_at"], "08:30:00")
        self.assertIn("本次没有拉取远端（本进程上次拉取于 08:30:00）", lanes.render(self.collect()))

    def test_the_header_tells_a_failed_fetch_from_no_fetch(self) -> None:
        # the board as kanban.py builds it: Repo.fetch() sets fetch_at on success and fetch_error on failure
        clock = lambda at: at.strftime("%H:%M:%S") if at else None
        self.board.fetch = lambda: self.board.plan.fetch()
        self.board.get = lambda: {**self.board_data, "sources": {**self.board_data["sources"], "planning": {
            "fetched_at": clock(self.board.plan.fetch_at), "note": self.board.plan.fetch_error}}}
        stamp = lambda data: next(line for line in lanes.render(data).split("\n") if line.startswith(lanes.STAMP_PREFIX))
        fetch = lambda tried: lanes.collect(code_repo=str(self.code), runs_dir=str(Path(self.tmp.name) / "runs"),
                                            orch_dir=str(Path(self.tmp.name) / "no-orch"), fetch=tried)
        self.assertTrue(stamp(fetch(False)).endswith("，本次没有拉取远端。"))
        fetched = stamp(fetch(True))
        self.assertRegex(fetched, r"，远端主干拉取于 \d\d:\d\d:\d\d。$")
        self.board.plan = kb.Repo(self.plan)               # a new process: nothing fetched yet, and the remote is gone
        git(self.plan, "remote", "set-url", "origin", str(Path(self.tmp.name) / "missing"))
        self.assertTrue(stamp(fetch(True)).endswith("，本次拉取远端失败，用的是本机已有的提交。"))
        self.board.plan.fetch_at = datetime(2026, 12, 10, 8, 30, tzinfo=lanes.TZ)        # --serve fetched earlier
        self.assertTrue(stamp(fetch(True)).endswith("，本次拉取远端失败，用的是本机已有的提交（本进程上次拉取于 08:30:00）。"))
        # --serve refreshes without fetching in between: the header keeps saying that the last fetch failed
        self.assertTrue(stamp(fetch(False)).endswith("，最近一次拉取远端失败，用的是本机已有的提交（本进程上次拉取于 08:30:00）。"))
        self.board.plan.fetch_at = None
        self.assertTrue(stamp(fetch(False)).endswith("，最近一次拉取远端失败，用的是本机已有的提交。"))

    def test_lines_recent_merges_and_dependencies(self) -> None:
        data = self.collect()
        line = data["lines"][0]
        self.assertEqual((line["subs_done"], line["subs_todo"], line["subs_total"]), (1, 2, 3))     # the void entry is not counted
        self.assertIsNotNone(line["last_merge"])                    # found behind "feat(agent): "
        self.assertEqual([(row["task"], row["pr"]) for row in data["recent"]], [("B3-03t", 1143), ("B2-19c", 1142)])
        self.assertEqual(data["recent_chores"], 2)
        todo = {item["id"]: item for item in data["todo"]}
        self.assertEqual((todo["B3-03v"]["ready"], todo["B3-03v"]["stuck"]), (True, False))          # an orphan entry that is done counts
        stuck = todo["B3-03u"]
        self.assertEqual((stuck["ready"], stuck["stuck"]), (False, True))
        self.assertEqual([(dep["id"], dep["done"], dep["void"], dep["known"]) for dep in stuck["deps"]],
                         [("B3-03t", True, False, True), ("B3-03x", False, True, True), ("ZZ-99", False, False, False),
                          ("QA-01a", True, False, True)])
        self.assertEqual((data["code_prs"], data["plan_prs"]), ((None, None), (None, None)))
        self.assertIn("## 各线进度", lanes.render(data))             # the collected data is what render() takes

    def test_decisions_that_wait_on_the_owner_are_listed_with_their_source(self) -> None:
        # only open decisions whose owner is the owner; a duplicate entry, a settled one and a material request are not counted
        items = self.collect()["owner_items"]
        self.assertEqual([(item["id"], item["due"], item["overdue"], item["site"]) for item in items],
                         [("Q-A13", "W7 提审前", True, "/plan/06-open-questions/"), ("C-30", "", False, None)])
        self.assertIsNone(items[1]["github"])                       # this repository has no web address in the test
        page = lanes.render(self.collect())
        self.assertIn("| Q-A13 | 商店截图 | **W7 提审前（已过）** | [06 A 节](/plan/06-open-questions/) |", page)
        self.assertIn("| C-30 | 系数 | — | 08 §14.3 |", page)

    def test_owner_link_does_not_offer_a_different_local_text(self):
        from unittest import mock
        (self.plan / "规划/06_待补信息清单.md").write_text("# edited\n", encoding="utf-8")
        with mock.patch.object(self.board.plan, "web_url", return_value="https://github.com/org/proj"):
            item = self.collect()["owner_items"][0]
        self.assertIsNone(item["site"])
        self.assertIn(git(self.plan, "rev-parse", "origin/main"), item["github"])
        self.assertTrue(item["github"].endswith("#L113"))

    def test_owner_rows_carry_dependency_limits_and_evidence_counts(self):
        self.board_data["open_items"][1]["fields"] = [["建议（默认处理）", "暂不处理，依赖它的部分不做"]]
        self.board_data["ledger"]["metrics"]["acceptance"] = {
            "exists": True, "rows": 3, "passed": 1, "incomplete": 2,
        }
        page = lanes.render(self.collect())
        self.assertIn("暂不处理，依赖它的部分不做", page)
        self.assertNotIn("不阻塞开发", page)
        self.assertIn("记录齐全 1 条，同类结果待补证据 2 条", page)

    def test_a_decision_is_synced_only_when_the_local_copy_is_the_merged_one(self) -> None:
        only = lambda data: {item["path"].split("-")[-1]: (item["local"], item["same"]) for item in data["decisions"]}
        self.assertEqual(only(self.collect()), {"甲.md": (True, True)})
        commit(self.plan_origin, "docs/changes/20261201-甲.md", "# 甲（更正：上限改为 200）\n", "docs: 更正 (#2)")
        commit(self.plan_origin, "docs/changes/20261204-乙.md", "# 乙\n", "docs: 乙 (#3)")
        git(self.plan, "fetch", "-q", "origin")
        behind = self.collect()
        self.assertEqual(only(behind), {"乙.md": (False, False), "甲.md": (True, False)})
        self.assertEqual(behind["decisions"][1]["title"], "甲（更正：上限改为 200）")       # the title is remote main's
        page = lanes.render(behind)
        self.assertIn("| 甲（更正：上限改为 200） | **站内是本机版本，与远端主干不同** |", page)
        self.assertIn("**本机缺这份文件，本站没有**", page)
        git(self.plan, "merge", "-q", "origin/main")
        self.assertEqual(only(self.collect()), {"乙.md": (True, True), "甲.md": (True, True)})
        (self.plan / "docs" / "changes" / "20261201-甲.md").write_text("# 甲（本机草稿）\n", encoding="utf-8")
        self.assertEqual(only(self.collect())["甲.md"], (True, False))                      # an uncommitted edit differs too


class OwnerPageTests(unittest.TestCase):
    """The one page the owner reads."""

    NOW = datetime(2026, 12, 16, 12, 0, tzinfo=lanes.TZ)

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def rows(self, steps, todo=(), states=None, known=True):
        owner = {"error": None, "todo": list(todo), "steps": steps}
        entries = {name: {"id": name, "state": state} for name, state in (states or {}).items()}
        return [row["text"] for row in lanes.step_progress(kb, owner, entries, self.root, known, self.NOW)]

    def test_the_committed_list_is_valid_and_short(self) -> None:
        owner = lanes.read_owner()
        self.assertIsNone(owner["error"])
        self.assertLessEqual(len(owner["todo"]), lanes.OWNER_MAX)

    def test_merged_code_is_not_called_done(self) -> None:
        steps = [{"id": "A", "name": "甲", "tasks": ["B1-01a"]}, {"id": "B", "name": "乙", "tasks": ["B1-01a"]},
                 {"id": "C", "name": "丙"}, {"id": "D", "name": "丁"},
                 {"id": "E", "name": "戊", "done": "2026-12-20", "evidence": "订单截图"}]
        waits = [{"title": "t", "how": "h", "steps": ["B", "C"]}]
        self.assertEqual(self.rows(steps, waits, {"B1-01a": "done"}),
                         ["代码已完成，还没实测", "代码已完成，等你", "等你", "没开始", "✅ 完成（2026-12-20，订单截图）"])

    def test_work_that_stopped_says_for_how_long(self) -> None:
        # B1-01e is written to after the page's own time was taken
        for name, ago in (("B1-01a", timedelta(days=4, minutes=5)), ("B1-01b", timedelta(minutes=5)),
                          ("B1-01e", timedelta(seconds=-3))):
            (self.root / name).mkdir()
            (self.root / name / "x.log").write_text("x", encoding="utf-8")
            stamp = (self.NOW - ago).timestamp()
            os.utime(self.root / name / "x.log", (stamp, stamp))
        names = ("B1-01a", "B1-01b", "B1-01e", "B1-01c", "B1-01d")
        steps = [{"id": name, "name": name, "tasks": [name]} for name in names]
        states = {name: "in_progress" for name in names[:4]}
        self.assertEqual(self.rows(steps, states=states),
                         ["⚠️ 停了 4 天", "在做", "在做", "在做，近况未知", "状态没读到"])
        waits = [{"title": "t", "how": "h", "steps": list(names[:3])}]
        self.assertEqual(self.rows(steps, waits, states)[:3], ["⚠️ 停了 4 天，等你", "在做", "在做"])
        self.assertEqual(set(self.rows(steps, states=states, known=False)), {"状态没读到"})

    def test_a_broken_list_says_so_and_done_needs_evidence(self) -> None:
        path = self.root / "owner.json"
        path.write_text('{"todo": [], "steps": [{"id": "A", "name": "甲", "done": "2026-12-20"}]}', encoding="utf-8")
        self.assertIn("没有写证据", lanes.read_owner(path)["error"])
        path.write_text('{"todo": [{"title": "t", "how": "h", "steps": ["Z"]}], "steps": []}', encoding="utf-8")
        broken = lanes.read_owner(path)
        self.assertIn("不存在的步骤", broken["error"])
        page = lanes.render_now({"owner": broken, "owner_steps": [], "generated_at": self.NOW})
        self.assertIn("清单读取失败", page)

    def test_a_long_list_is_cut(self) -> None:
        owner = {"error": None, "steps": [{"id": "A", "name": "甲"}],
                 "todo": [{"title": f"事{n}", "how": "做", "steps": ["A"]} for n in range(7)]}
        page = lanes.render_now({"owner": owner, "owner_steps": [{"name": "甲", "text": "等你", "done": False}],
                                 "generated_at": self.NOW, "owner_items": []})
        self.assertIn("事4", page)
        self.assertNotIn("事5", page)
        self.assertIn("还有 2 件没列出", page)


class SessionTests(unittest.TestCase):
    def test_the_probe_runs_in_the_c_locale_and_tells_unknown_from_absent(self) -> None:
        from unittest import mock
        seen = {}

        def fake_run(cmd, **kwargs):
            seen.update(cmd=cmd, env=kwargs.get("env") or {})
            return mock.Mock(returncode=seen.get("rc", 1))

        with mock.patch.object(lanes.subprocess, "run", side_effect=fake_run):
            self.assertIs(lanes.session_alive("aaaaaaaa"), False)
            self.assertEqual(seen["env"].get("LC_ALL"), "C")
            self.assertEqual(seen["cmd"][-1], "(--resume|--session-id) aaaaaaaa")
            seen["rc"] = 0
            self.assertIs(lanes.session_alive("aaaaaaaa"), True)
            seen["rc"] = 3                                      # pgrep's own failure is not "not running"
            self.assertIsNone(lanes.session_alive("aaaaaaaa"))
        with mock.patch.object(lanes.subprocess, "run", side_effect=OSError("no pgrep")):
            self.assertIsNone(lanes.session_alive("aaaaaaaa"))

    def test_the_real_probe_answers_on_this_machine(self) -> None:
        self.assertIs(lanes.session_alive("0f0f0f0f0f0f"), False)          # no such session; must not be "unknown"

    def test_host_name_is_kept_out_of_session_names(self) -> None:
        from unittest import mock
        with mock.patch.object(lanes.socket, "gethostname", return_value="Someones-MacBook-Pro.local"):
            self.assertEqual(lanes.tidy_session("orchestrator-someones-MacBook-Pro-97894"), "orchestrator-97894")
            self.assertEqual(lanes.tidy_session("funds-lane"), "funds-lane")
            self.assertEqual(lanes.tidy_session(None), "")


class OrchTests(unittest.TestCase):
    def test_lanes_freeze_list_and_hold_are_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            orch = Path(tmp)
            (orch / ".supervisor").mkdir()
            (orch / "supervisor.sh").write_text("#!/bin/zsh\nlanes=(ops:aaaaaaaa be:bbbbbbbb bad:zz)  # 注释\n", encoding="utf-8")
            (orch / "FREEZE_POST_BETA").write_text("冻结期自 2026-12-02 起生效\n第二行\n", encoding="utf-8")
            (orch / "FREEZE_LANES_ALLOW").write_text("# 注释\nops\n\n", encoding="utf-8")
            now = datetime(2026, 12, 10, 15, 0, tzinfo=lanes.TZ)
            (orch / ".supervisor" / "ops.kick").write_text(str(int(now.timestamp()) + 3600), encoding="utf-8")
            (orch / ".supervisor" / "be.kick").write_text(str(int(now.timestamp()) - 3600), encoding="utf-8")
            (orch / ".supervisor" / "ops.seen").write_text("1796163224\n", encoding="utf-8")
            freeze = lanes.freeze_state(orch)
            self.assertEqual((freeze["on"], freeze["lanes"], freeze["reason"]), (True, ["ops"], "冻结期自 2026-12-02 起生效"))
            rows = lanes.orch_lanes(orch, freeze["lanes"], True, now)
            self.assertEqual([row["name"] for row in rows], ["ops", "be"])
            self.assertEqual([row["allowed"] for row in rows], [True, False])
            self.assertEqual(rows[0]["seen"], 1796163224)
            self.assertIsNotNone(rows[0]["held_until"])
            self.assertIsNone(rows[1]["held_until"])
        missing = lanes.freeze_state(Path("/nonexistent-orch"))
        self.assertFalse(missing["known"])
        self.assertEqual(lanes.orch_lanes(Path("/nonexistent-orch"), [], False, now), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
