#!/usr/bin/env python3
"""Regression tests for scripts/sync-oink-docs.py covering Codex adversarial review findings."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from git_test_support import clone_repo, git, isolate_git as setUpModule

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = REPO_ROOT / "scripts" / "sync-oink-docs.py"

spec = importlib.util.spec_from_file_location("sync_oink_docs", SCRIPT_PATH)
assert spec and spec.loader
mod = importlib.util.module_from_spec(spec)
sys.modules["sync_oink_docs"] = mod
spec.loader.exec_module(mod)


class SyncOinkDocsTests(unittest.TestCase):
    def test_p0_01_revision_pruning_never_drops_active_prose(self) -> None:
        """Specimen docs retain active prose/rules/scope across 0 / 1 / 3 / archive settings."""
        cases = [
            mod.SyncOptions(include_archive=False, max_revisions=0),
            mod.SyncOptions(include_archive=False, max_revisions=1),
            mod.SyncOptions(include_archive=False, max_revisions=3),
            mod.SyncOptions(include_archive=True, max_revisions=3),
        ]
        assertions = {
            "plan/00-overview.md": ["D4", "2026-12-02"],
            "plan/01-requirements.md": ["阶段与决策编号见 00", "阶段验收见 10"],
            "plan/04-data-contracts.md": [
                "初稿来源",
                "**分工**",
                "**逐步落地（D27）**",
                "**待决策标注**",
                "**淘礼金范围（D7）**",
            ],
            "plan/08-rules/04-attr.md": ["订单状态一律按 BR-FUND-01", "platform_status"],
            "plan/08-rules/10-id.md": ["R5", "R8", "R9", "BR-FUND-01"],
            "plan/08-rules/11-inv.md": ["订单状态统一按 BR-FUND-01", "CLAWED_BACK"],
            "plan/08-rules/12-text.md": ["订单状态写法", "display_status"],
            "plan/08-rules/13-naming.md": ["共 265 项", "规范名"],
            "plan/05-milestones-tasks.md": ["任何决策被推翻，先改本文再派任务。", "平台能力只引用 09 的 CAP 编号"],
            "plan/09-platform-capabilities/_index.md": ["来源：四路研究代理"],
            "decisions/guides/brand-integration.md": ["三端、H5 与后台已在各自代码仓库接入令牌"],
            "plan/12-diagrams.md": ["**可用范围", "不得作为开发依据的待定节点", "**状态**：生效"],
        }
        for opts in cases:
            rendered, _, _, _ = mod.build_target_files(opts)
            overview = rendered["plan/00-overview.md"]
            for line in overview.splitlines():
                if "首页悬浮按钮（原 P1）" in line:
                    self.assertIn("2026-11-20", line)
                    self.assertIn("2026-11-21", line)
            for target, needles in assertions.items():
                self.assertIn(target, rendered, f"missing {target} under {opts}")
                text = rendered[target]
                for needle in needles:
                    self.assertIn(needle, text, f"lost {needle!r} in {target} under {opts}")

    def test_mixed_dated_intro_keeps_unlabelled_authority(self):
        raw = ("2026-01-01 更新（要保留同一句里的句号。还有括注）"
               "。所有修改先对照原表。2026-02-01 调整 · 生效范围仅限本页。2026-03-01 补充。\n")
        text = mod.improve_readability(raw, mod.SyncOptions(max_revisions=0))
        self.assertIn("所有修改先对照原表。", text)
        self.assertIn("生效范围仅限本页。", text)
        self.assertIn("2026-01-01 更新（要保留同一句里的句号。还有括注）。所有修改先对照原表。", text)

    def test_a_superseded_change_is_never_promoted_to_undated_prose(self):
        old = "2026-11-20 运营位后台可配：负责人要求交付。按 §8 回写：悬浮按钮提前到批 1。"
        new = "2026-11-21 调整：悬浮按钮挪到批 2。"
        raw = old + new + "\n\n2026-11-22 更新。\n2026-11-23 再次更新。\n"
        for count in (0, 1, 3):
            text = mod.improve_readability(raw, mod.SyncOptions(max_revisions=count))
            self.assertIn(old, text)
            self.assertIn(new, text)
            self.assertEqual(text.count("悬浮按钮提前到批 1"), 1)

    def test_middle_dot_in_revision_cannot_detach_an_old_decision(self):
        decision = "悬浮按钮提前到批 1"
        correction = "2026-12-15 调整：悬浮按钮仍在批 2，前一晚的决定作废。"
        for clause, separator in (
            ("晚 · 负责人要求把首页悬浮按钮提前到批 1。", "\n"),
            ("运营位后台可配 · 按 §8 回写：悬浮按钮提前到批 1。", ""),
            ("运营位后台可配 · 按 §8 回写：悬浮按钮提前到批 1。负责人要求交付。", ""),
            ("运营位后台可配 · 悬浮按钮提前到批 1；", ""),
            ("运营位后台可配 · 负责人指示：悬浮按钮提前到批 1。", "\n"),
            (" · 负责人指示：悬浮按钮提前到批 1。", "\n"),
        ):
            source = "2026-12-14 " + clause + separator + correction + "\n\n2026-11-01 旧记录。\n2026-11-02 补充。\n"
            for count, archive in ((0, False), (1, False), (3, False), (3, True)):
                with self.subTest(clause=clause, count=count, archive=archive):
                    text = mod.improve_readability(source, mod.SyncOptions(max_revisions=count, include_archive=archive))
                    lines = [line for line in text.splitlines() if decision in line]
                    if archive or count == 3:
                        self.assertEqual(len(lines), 1)
                        self.assertIn("仍在批 2", text)
                    for line in lines:
                        self.assertIn("2026-12-14", line)

    def test_only_named_scope_can_leave_a_dated_revision(self):
        for phrase in ("阶段与决策编号见 00", "来源：四路研究代理", "先读[总则](guide.md)", "维护：编排会话"):
            dated, notes = mod.split_inline_chained_dates("2026-11-20 更新 · " + phrase)
            self.assertEqual((dated, notes), (["2026-11-20 更新"], [phrase]))
        for separator in (" · ", "。", "；"):
            raw = "2026-11-20 调整 · 来源：原表" + separator + "负责人要求交付。"
            self.assertEqual(mod.split_inline_chained_dates(raw), ([], [raw]))
        for phrase in ("按 §8 回写：提前到批 1。", "设计结论待复核。", "使用前请先核对。"):
            raw = "2026-11-20 晚 · " + phrase
            self.assertEqual(mod.split_inline_chained_dates(raw), ([raw], []))

    def test_standalone_revisions_keep_phrases_and_ui_labels_in_context(self):
        raw = ("2026-01-01 调整「我的 · 更多服务」。没有新增任务编号。\n"
               "2026-01-02 更新（调整「首页 · 消息」） · 使用前请先核对。\n")
        text = mod.improve_readability(raw, mod.SyncOptions(max_revisions=0))
        self.assertNotIn("没有新增任务编号", text)
        self.assertNotIn("更多服务", text)
        self.assertNotIn("使用前请先核对。", text)

    def test_code_dates_and_blank_lines_are_not_history(self):
        for marker in ("````", "~~~"):
            code = (f"{marker}text\n表头\n\n2026-01-01 一\n2026-01-02 二\n"
                    f"2026-01-03 三\n2026-01-04 四\n## 嵌在示例里的标题\n\n2026-01-05 五\n2026-01-06 六\n{marker}\n")
            for prefix in ("", "## 章节\n\n"):
                self.assertEqual(mod.improve_readability(prefix + code, mod.SyncOptions(max_revisions=0)), prefix + code)
        suffix = "2026-01-01 甲\n2026-02-01 乙\n"
        self.assertEqual(mod.improve_readability(code + suffix, mod.SyncOptions()), code + suffix.replace("甲\n", "甲\n\n"))
        indented = "    2026-01-01 一\n    2026-01-02 二\n"
        self.assertEqual(mod.improve_readability(indented, mod.SyncOptions()), indented)

    def test_notes_at_the_end_of_a_planning_file_fold_like_notes_at_its_top(self):
        notes = [f"2026-0{month}-01 第 {month} 次修订（记录 {month}）：改了第 {month} 节。" for month in range(1, 6)]
        pointer = "原先写在这里的 5 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改。"
        intro = "以下 5 段原先写在本文件开头，2026-12-23 原样移到这里。"
        body = "## 1. 正文\n\n正文一句。\n\n```text\n2026-01-01 示例里的日期\n```\n"
        at_top = "# 标题\n\n" + "\n\n".join(notes) + "\n\n" + body
        at_end = "# 标题\n\n" + pointer + "\n\n" + body + "\n" + mod.NOTES_APPENDIX + "\n\n" + intro + "\n\n" + "\n\n".join(notes) + "\n"
        for opts in (mod.SyncOptions(max_revisions=0), mod.SyncOptions(max_revisions=3),
                     mod.SyncOptions(max_revisions=3, include_archive=True)):
            with self.subTest(opts=opts):
                top, end = mod.improve_readability(at_top, opts), mod.improve_readability(at_end, opts)
                folded = [line for line in top.splitlines() if line.startswith(">")]
                self.assertEqual([line for line in end.splitlines() if line.startswith(">")], folded)
                self.assertEqual(bool(folded), opts.max_revisions > 0)
                tail = end[end.index(mod.NOTES_APPENDIX):]
                self.assertIn(intro, tail)
                self.assertEqual(sum(note in tail for note in notes), 0)        # shown through the folded list only
                self.assertIn(body, end)
                self.assertIn(pointer, end[:end.index("## 1. 正文")])
        latest = mod.improve_readability(at_end, mod.SyncOptions(max_revisions=3))
        self.assertIn("仅留最近 3 条，最新 2026-05-01；共 5 条", latest)
        self.assertNotIn("第 1 次修订", latest)
        self.assertIn("第 1 次修订", mod.improve_readability(at_end, mod.SyncOptions(include_archive=True)))

    def test_notes_heading_is_folded_only_as_a_closing_section_of_paragraphs(self):
        notes = "2026-01-01 甲。\n\n2026-02-01 乙。\n\n2026-03-01 丙。\n"
        opts = mod.SyncOptions(max_revisions=1)
        for source in (
            "# 标题\n\n## 1. 正文\n\n```text\n" + mod.NOTES_APPENDIX + "\n\n" + notes + "```\n",     # inside an example
            "# 标题\n\n## 1. 正文\n\n" + mod.NOTES_APPENDIX + "\n\n" + notes + "\n### 后面还有小节\n\n丁。\n",
            "# 标题\n\n## 1. 正文\n\n" + mod.NOTES_APPENDIX + "\n\n" + notes + "\n```text\n示例\n```\n",
            "# 标题\n\n## 1. 正文\n\n" + mod.NOTES_APPENDIX + "（旧）\n\n" + notes,                     # another heading
        ):
            with self.subTest(source=source):
                text = mod.improve_readability(source, opts)
                self.assertNotIn("[!DETAILS]", text)
                for note in ("2026-01-01 甲。", "2026-02-01 乙。", "2026-03-01 丙。"):
                    self.assertIn(note, text)
        single = "# 标题\n\n## 1. 正文\n\n" + mod.NOTES_APPENDIX + "\n\n2026-01-01 只有一段。\n"
        self.assertEqual(mod.improve_readability(single, opts), single)

    def test_pointer_to_the_moved_notes_is_no_page_description(self):
        pointer = "原先写在这里的 3 段历次变更说明，已原样移到本文件末尾的「附：历次变更说明」：文字和先后顺序没有改。"
        body = pointer + "\n\n返回 [README](README.md)\n\n## 5. 跨平台\n\n这一页讲系统分享。\n"
        self.assertEqual(mod.extract_description(body, "兜底"), "这一页讲系统分享。")
        self.assertEqual(mod.extract_description(pointer + "\n", "兜底"), "兜底")
        self.assertEqual(mod.extract_description("原先写在这里的说明另有用处。\n", "兜底"), "原先写在这里的说明另有用处。")

    def test_future_dated_sources_do_not_move_the_window(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(mod, "REPO_ROOT", Path(tmp)):
            for rel in ("docs/changes/20261001-ready.md", "docs/changes/20990101-future.md", "docs/20990102-guide.md"):
                path = Path(tmp) / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# 文档\n", encoding="utf-8")
            for archive in (False, True):
                specs, _, _ = mod.collect_doc_specs(mod.SyncOptions(include_archive=archive))
                self.assertEqual([sp.source_rel for sp in specs], ["docs/changes/20261001-ready.md"])

    def test_images_linked_or_embedded_keep_titles_queries_and_fragments(self):
        assets = set()
        text = ('[图](../design/brand/brand-overview.png?size=1#top "概览") '
                "![图](../design/brand/brand-overview.png '说明') "
                '[指南](guide.md?view=1#links "阅读") `[保留](guide.md)`')
        actual = mod.rewrite_links_in_line(text, "docs/intro.md", {"docs/guide.md": "/guide/"}, assets)
        self.assertEqual(actual, text.replace("../design/", "/synced-assets/design/").replace("guide.md?", "/guide/?"))
        self.assertEqual(assets, {"design/brand/brand-overview.png"})

    def test_folder_links_keep_their_fragment_and_paths_outside_the_repository_stay(self):
        pages = {"docs/adr/README.md": "/adr/"}
        for text, expected in (("[甲](adr?x=1#b)", "[甲](/adr/?x=1#b)"), ("[乙](%2Fetc/hosts)", "[乙](%2Fetc/hosts)"),
                               ("[丙](../../a.md)", "[丙](../../a.md)")):
            with self.subTest(text=text):
                self.assertEqual(expected, mod.rewrite_links_in_line(text, "docs/intro.md", pages))

    def test_an_image_in_an_archived_folder_still_triggers_refresh(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(mod, "REPO_ROOT", Path(tmp)):
            image = Path(tmp) / "docs" / "_archive" / "art.svg"
            image.parent.mkdir(parents=True)
            before = mod.snapshot_source_mtimes()
            image.write_text("<svg/>", encoding="utf-8")
            self.assertNotEqual(before, mod.snapshot_source_mtimes())

    def test_section_counts_only_selected_text_pages(self):
        state = mod.MirrorState(remote="new", head="old", behind=1, stale={
            "design/a.svg", "design/omitted.md", "design/current.md"})
        with mock.patch.object(mod, "mirror_state", return_value=state), \
                mock.patch.object(mod, "collect_doc_specs", return_value=(
                    [mod.DocSpec("design/README.md", "design/current.md", 10)],
                    {"design/_index.md": {"title": "Design"}}, {})):
            rendered = mod.build_target_files(mod.SyncOptions())[0]
        self.assertNotIn("页是旧文字", rendered["design/_index.md"])
        self.assertIn("1 份素材", rendered["design/_index.md"])

    def test_p0_02_clean_markdown_inline_preserves_underscores(self) -> None:
        raw = "规定 `product_key`、raw_item_id 与 `APP_ENV` 和 **粗体** 与 _斜体_ 文本。"
        cleaned = mod.clean_markdown_inline(raw)
        self.assertIn("product_key", cleaned)
        self.assertIn("raw_item_id", cleaned)
        self.assertIn("APP_ENV", cleaned)
        self.assertIn("粗体", cleaned)
        self.assertIn("斜体", cleaned)
        self.assertNotIn("**", cleaned)

    def test_p0_05_target_collision_raises_before_write(self) -> None:
        dup_specs = [
            mod.DocSpec("docs/adr/0001-技术栈基线.md", "decisions/adr/adr-0001.md", 10),
            mod.DocSpec("docs/adr/0002-PostgreSQL托管用Pigsty.md", "decisions/adr/adr-0001.md", 10),
        ]
        with mock.patch.object(mod, "collect_doc_specs", return_value=(dup_specs, {}, {})):
            with self.assertRaises(mod.SyncCollisionError):
                mod.build_target_files(mod.SyncOptions())

    def test_p1_01_active_docs_and_pinned_changes_retained(self) -> None:
        rendered, _, _, _ = mod.build_target_files(mod.SyncOptions(include_archive=False))
        self.assertIn("plan/07-feature-comparison.md", rendered)
        self.assertIn("design/brand/brand-name.md", rendered)
        self.assertTrue(any(k.startswith("decisions/templates/") for k in rendered))
        self.assertTrue(any("20261114-" in k for k in rendered), "pinned 20261114 change missing")
        self.assertTrue(any("20261202-" in k for k in rendered), "pinned 20261202 change missing")
        # the records the standing acceptance pages point at stay when the window has moved past them,
        # whether or not a dated page happens to link to them as well
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(mod, "CONTENT_DIR", Path(tmp)):
            narrow, _, _, _ = mod.build_target_files(mod.SyncOptions(include_archive=False, changes_days=1))
        kept = sorted(Path(name).name[:8] for name in narrow if name.startswith("decisions/changes/") and not name.endswith("_index.md"))
        for day in ("20261114", "20261202", "20261203", "20261205"):
            self.assertIn(day, kept, f"pinned {day} change missing")

    def test_a_record_stays_while_a_dated_page_links_to_it(self) -> None:
        record = "docs/changes/20261204-出站过滤按整句放行.md"
        opts = mod.SyncOptions(changes_days=1)
        with tempfile.TemporaryDirectory() as tmp:
            notes = Path(tmp) / "devlog" / "notes"
            notes.mkdir(parents=True)
            with mock.patch.object(mod, "CONTENT_DIR", Path(tmp)):
                before = {spec.source_rel: spec for spec in mod.collect_doc_specs(opts)[0]}
                self.assertNotIn(record, before)
                url = next(mod.target_to_url(spec.target_rel) for spec in mod.collect_doc_specs(mod.SyncOptions(include_archive=True))[0]
                           if spec.source_rel == record)
                # a page without a date is kept current, so it is told to link to the rule instead
                for name, kept in (("standing.md", False), ("20261205-dated.md", True)):
                    watched = mod.snapshot_source_mtimes()
                    (notes / name).write_text(f"见[记录]({url}#scope)。\n", encoding="utf-8")
                    self.assertEqual(record in {spec.source_rel for spec in mod.collect_doc_specs(opts)[0]}, kept, name)
                    self.assertEqual(url in mod.snapshot_source_mtimes(), kept, name)
                    self.assertNotIn(url, watched)
                # every spelling the page lint takes for a link to that record keeps it
                bare = url.strip("/")
                for link in (f"/{bare}", f"</{bare}/>", f"../../../{bare}/", f"/{bare}/index.md", f"/{bare}.md", f"/{bare.upper()}/",
                             f'/{bare}/ "标题"', f"/{bare}/?from=x#scope"):
                    (notes / "20261205-dated.md").write_text(f"见[记录]({link})。\n", encoding="utf-8")
                    self.assertEqual(mod.cited_by_dated_pages(), {url}, link)
                for link in ("/decisions/changes/", "/decisions/changes/2026-12/", "/decisions/adr/adr-0001/", "https://example.com/decisions/changes/a/b/"):
                    (notes / "20261205-dated.md").write_text(f"见[别处]({link})。\n", encoding="utf-8")
                    self.assertEqual(mod.cited_by_dated_pages(), set(), link)

    def test_p1_04_link_rewriter_safety_and_assets(self) -> None:
        s2u = {
            "规划/04_数据模型与契约.md": "/plan/04-data-contracts/",
            "规划/08_业务规则/10_ID_身份授权与合规.md": "/plan/08-rules/10-id/",
        }
        # Code literal regex must remain untouched
        regex_line = "匹配 `(foo|规划/04_数据模型与契约.md)` 正则。"
        self.assertEqual(mod.rewrite_links_in_line(regex_line, "规划/00_总览与决策.md", s2u), regex_line)

        # Suffix `.md.old` must NOT be partially matched
        old_line = '旧文件 "规划/04_数据模型与契约.md.old" 忽略。'
        self.assertEqual(mod.rewrite_links_in_line(old_line, "规划/00_总览与决策.md", s2u), old_line)

        # Backtick inside Markdown link label must rewrite properly
        lbl_line = "详见 [见 `身份`](10_ID_身份授权与合规.md) 说明。"
        self.assertEqual(
            mod.rewrite_links_in_line(lbl_line, "规划/08_业务规则/02_PROD_商品身份与标识.md", s2u),
            "详见 [见 `身份`](/plan/08-rules/10-id/) 说明。",
        )

        # Standalone backticked exact path converts cleanly
        exact_line = "见 `规划/04_数据模型与契约.md` 定义。"
        self.assertEqual(
            mod.rewrite_links_in_line(exact_line, "规划/00_总览与决策.md", s2u),
            "见 [04 数据模型与契约](/plan/04-data-contracts/) 定义。",
        )

        # Local image in design/logo/README.md maps to offline synced-assets
        assets: set[str] = set()
        img_line = "![品牌概览](../brand/brand-overview.png)"
        rewritten = mod.rewrite_links_in_line(img_line, "design/logo/README.md", s2u, assets)
        self.assertEqual(rewritten, "![品牌概览](/synced-assets/design/brand/brand-overview.png)")
        self.assertIn("design/brand/brand-overview.png", assets)

    def test_p1_07_watcher_retries_after_transient_error(self) -> None:
        stop_event = threading.Event()
        snapshots = [{"a": 1}, {"a": 2}, {"a": 2}, {"a": 2}]
        snap_iter = iter(snapshots)
        calls = 0

        def fake_snap() -> dict[str, int]:
            return next(snap_iter, {"a": 2})

        def fake_apply(*_args: object, **_kwargs: object) -> tuple[int, int, int, list[str], dict[str, int]]:
            nonlocal calls
            calls += 1
            if calls == 1:
                raise OSError("transient read error")
            stop_event.set()
            return (1, 0, 0, [], {})

        with mock.patch.object(mod, "snapshot_source_mtimes", side_effect=fake_snap):
            with mock.patch.object(mod, "apply_sync", side_effect=fake_apply):
                mod.watch_sources_loop(mod.SyncOptions(), stop_event, interval=0.01)

        self.assertEqual(calls, 2, "watcher must retry when first sync fails even without new mtime change")

    def test_p2_01_change_url_stable_across_modes(self) -> None:
        active, _, _, _ = mod.build_target_files(mod.SyncOptions(include_archive=False))
        archive, _, _, _ = mod.build_target_files(mod.SyncOptions(include_archive=True))
        active_key = next(k for k in active if "20261202-" in k)
        archive_key = next(k for k in archive if "20261202-" in k)
        self.assertEqual(active_key, archive_key)

    def test_p2_02_mutually_exclusive_cli_modes(self) -> None:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--check", "--build"],
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(proc.returncode, 0)

    # ---- 2026-12-10: baseline drift, review findings U8-02..U8-12

    def test_description_cleaning_sees_links_and_bold_that_contain_code(self) -> None:
        self.assertEqual(mod.clean_markdown_inline("详见 [见 `身份`](/x/) 说明。"), "详见 见 身份 说明。")
        self.assertEqual(mod.clean_markdown_inline("**含 `code_name` 的粗体** 文本"), "含 code_name 的粗体 文本")
        self.assertEqual(mod.clean_markdown_inline("`a_b` 与 `c_d`"), "a_b 与 c_d")

    def test_longer_fences_and_comments_are_not_rewritten(self) -> None:
        s2u = {"规划/04_数据模型与契约.md": "/plan/04-data-contracts/"}
        body = "````markdown\n```\n见 规划/04_数据模型与契约.md\n```\n````\n<!-- 规划/04_数据模型与契约.md -->\n正文见 规划/04_数据模型与契约.md\n"
        out = mod.transform_body(body, "规划/00_总览与决策.md", s2u, mod.SyncOptions()).split("\n")
        self.assertEqual(out[2], "见 规划/04_数据模型与契约.md")          # inside the four-backtick fence
        self.assertEqual(out[5], "<!-- 规划/04_数据模型与契约.md -->")
        self.assertIn("(/plan/04-data-contracts/)", out[6])                 # prose is still linked
        self.assertTrue(mod.closes_fence("````", "```"))
        self.assertFalse(mod.closes_fence("```", "````"))
        self.assertFalse(mod.closes_fence("```python", "```"))
        self.assertFalse(mod.closes_fence("~~~", "```"))
        self.assertEqual(mod.fence_marker("```python {title=\"x\"}"), "```")
        self.assertEqual(mod.fence_marker("~~~ `x`"), "~~~")
        self.assertIsNone(mod.fence_marker("```a``` 开头的一段话"))       # a code span, not a fence
        self.assertIsNone(mod.fence_marker("```` ```mermaid ```` 围栏"))

    def test_table_check_survives_a_nested_fence(self) -> None:
        raw = "````\n```\n| a | b |\n| --- | --- |\n| 1 | 2 | 3 |\n```\n````\n| a | b |\n| --- | --- |\n| 1 | 2 | 3 |\n"
        lint = mod.load_sibling("check_devlog", "check-devlog.py")
        self.assertEqual(mod.check_table_column_mismatches("x.md", raw, lint), ["x.md:10 表格列数(3)超出表头(2)"])

    def test_table_check_reads_tables_the_way_hugo_does(self) -> None:
        lint = mod.load_sibling("check_devlog", "check-devlog.py")

        def lines(raw: str):
            return [note.split(" ")[0] for note in mod.check_table_column_mismatches("x.md", raw, lint)]

        self.assertEqual(lines("| a | b |\n| --- | --- |\n| one | two | THREE |\n"), ["x.md:3"])           # outer pipes
        self.assertEqual(lines("a | b\n--- | ---\none | two | THREE\n"), ["x.md:3"])                      # none
        self.assertEqual(lines("> | a | b |\n> | --- | --- |\n> | one | two | THREE |\n"), ["x.md:3"])     # a quote
        self.assertEqual(lines("- | a | b |\n  | - | - |\n  | one | two | THREE |\n"), ["x.md:3"])         # a list item
        self.assertEqual(lines("text\n\n    | a | b |\n    | - | - |\n    | one | two | THREE |\n"), [])    # indented code
        self.assertEqual(lines("```\n| a | b |\n| - | - |\n| one | two | THREE |\n```\n"), [])                # a fence
        self.assertEqual(lines("| a | b |\n| - | - |\n| one | two \\| x |\n"), [])                         # an escaped pipe
        self.assertEqual(lines("| a | b |\n| - | - |\n| one | `two | x` |\n"), ["x.md:3"])                  # a code span splits
        self.assertEqual(lines("| a | b |\n| - | - |\n| one | two | |\n"), [])                              # an empty extra cell
        self.assertEqual(lines("| a | b | c |\n| - | - |\n| one | two | THREE |\n"), [])                    # no table at all
        self.assertEqual(mod.check_table_column_mismatches("x.md", "a | b\n--- | ---\none | two | THREE\n", lint),
                         ["x.md:3 表格列数(3)超出表头(2)"])

    def test_nested_record_folders_are_not_published_as_guides(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("docs/changes/20261201-甲.md", "docs/changes/archive/20260901-旧变更.md",
                        "docs/research/old/20261001-旧调研.md", "docs/proposals/2025/20250101-旧提案.md",
                        "docs/guides/topic/指南.md"):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_text("# 标题\n\n正文。\n", encoding="utf-8")
            with mock.patch.object(mod, "REPO_ROOT", root):
                specs, _, skipped = mod.collect_doc_specs(mod.SyncOptions())
                archived, _, _ = mod.collect_doc_specs(mod.SyncOptions(include_archive=True))
        sources = {spec.source_rel: spec.target_rel for spec in specs}
        self.assertEqual(set(sources), {"docs/changes/20261201-甲.md", "docs/guides/topic/指南.md"})
        self.assertTrue(sources["docs/guides/topic/指南.md"].startswith("decisions/guides/"))
        self.assertEqual({key: skipped[key] for key in ("docs/changes_nested", "docs/research_nested", "docs/proposals_nested")},
                         {"docs/changes_nested": 1, "docs/research_nested": 1, "docs/proposals_nested": 1})
        self.assertEqual(len(archived), 5)          # the full archive still carries them

    def test_written_files_are_not_left_private(self) -> None:
        umask = os.umask(0)
        os.umask(umask)
        with tempfile.TemporaryDirectory() as tmp:
            fresh = Path(tmp) / "a" / "new.md"
            mod.atomic_write_text(fresh, "x")
            self.assertEqual(fresh.stat().st_mode & 0o777, 0o666 & ~umask)
            kept = Path(tmp) / "kept.md"
            kept.write_text("old", encoding="utf-8")
            kept.chmod(0o640)
            mod.atomic_write_text(kept, "new")
            self.assertEqual(kept.stat().st_mode & 0o777, 0o640)
            self.assertEqual(kept.read_text(encoding="utf-8"), "new")

    def _repo_pair(self, tmp: str) -> "tuple[Path, Path]":
        def commit(repo: Path, rel: str, text: str, message: str) -> None:
            (repo / rel).parent.mkdir(parents=True, exist_ok=True)
            (repo / rel).write_text(text, encoding="utf-8")
            git(repo, "add", "--", rel)
            git(repo, "commit", "-q", "-m", message)

        self._git, self._commit = git, commit
        origin, clone = Path(tmp) / "origin", Path(tmp) / "clone"
        origin.mkdir()
        git(origin, "init", "-q", "-b", "main")
        commit(origin, "规划/00.md", "# 00\n\n旧。\n", "docs: base")
        commit(origin, "docs/changes/20261201-甲.md", "# 甲\n", "docs: 甲 (#1)")
        clone_repo(origin, clone)
        return origin, clone

    def test_page_dates_and_hugo_ignore_the_repository_a_hook_points_at(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, _ = self._repo_pair(tmp)
            other = Path(tmp) / "other"
            other.mkdir()
            self._git(other, "init", "-q")
            with mock.patch.object(mod, "REPO_ROOT", origin):
                dates = mod.extract_git_lastmod()
                self.assertIn("规划/00.md", dates)
                with mock.patch.dict(os.environ, GIT_DIR=str(other / ".git"), GIT_INDEX_FILE=str(other / ".git/index")):
                    self.assertEqual(mod.extract_git_lastmod(), dates)
                    self.assertFalse({"GIT_DIR", "GIT_INDEX_FILE"} & mod.build_env().keys())

    def test_missing_commit_dates_are_said(self) -> None:
        for dates, said in (({}, True), ({"规划/00_总览与决策.md": "2026-12-10T00:00:00+08:00"}, False)):
            with mock.patch.object(mod, "extract_git_lastmod", return_value=dates):
                notes = mod.build_target_files(mod.SyncOptions())[2]
            self.assertEqual(any("没有读到 Git 提交日期" in note for note in notes), said)

    def test_mirror_state_tells_behind_from_unmerged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = self._repo_pair(tmp)
            with mock.patch.object(mod, "REPO_ROOT", clone):
                level = mod.mirror_state()
                self.assertTrue(level.known)
                self.assertEqual((level.ahead, level.behind, level.stale, level.unmerged, level.missing), (0, 0, set(), set(), []))

                self._commit(origin, "规划/00.md", "# 00\n\n新。\n", "docs: 改 00 (#2)")
                self._commit(origin, "docs/changes/20261204-乙.md", "# 乙\n", "docs: 乙 (#3)")
                self._commit(clone, "docs/guides/本机.md", "# 本机\n", "docs: local only")
                (clone / "docs" / "changes" / "20261201-甲.md").write_text("# 甲\n\n未提交的改动。\n", encoding="utf-8")
                (clone / "design").mkdir()
                (clone / "design" / "草稿.md").write_text("# 草稿\n", encoding="utf-8")
                self._git(clone, "fetch", "-q", "origin")
                state = mod.mirror_state()
        self.assertEqual((state.ahead, state.behind), (1, 2))
        self.assertEqual(state.behind_titles, ["docs: 乙 (#3)", "docs: 改 00 (#2)"])
        self.assertEqual(state.stale, {"规划/00.md"})                                      # remote moved on, we did not touch it
        self.assertEqual(state.unmerged, {"docs/guides/本机.md", "docs/changes/20261201-甲.md", "design/草稿.md"})
        self.assertEqual(state.missing, ["docs/changes/20261204-乙.md"])
        self.assertNotIn("docs/guides/本机.md", state.on_remote)
        self.assertEqual(state.removed, set())

    def test_a_source_git_ignores_is_local_only_not_waiting_to_be_merged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, clone = self._repo_pair(tmp)
            (clone / ".gitignore").write_text("docs/guides/私下/\n", encoding="utf-8")
            for rel in ("docs/guides/私下/研究.md", "docs/guides/私下/图.png", "docs/guides/草稿.md"):
                (clone / rel).parent.mkdir(parents=True, exist_ok=True)
                (clone / rel).write_text("# x\n", encoding="utf-8")
            with mock.patch.object(mod, "REPO_ROOT", clone):
                state = mod.mirror_state()
        self.assertEqual(state.local_only, {"docs/guides/私下/研究.md"})        # pages only; the image is not a page
        self.assertEqual(state.unmerged, {"docs/guides/草稿.md"})                # an untracked draft can still be merged
        note, front = mod.mirror_page_note("docs/guides/私下/研究.md", state)
        self.assertIn("> [!NOTE] 本机专有资料，不进远端主干", note)
        self.assertNotIn("还没有合入", note)
        self.assertEqual(front, {"unmerged_source": True, "mirror_drift": "local_only"})    # still no edit link: not on GitHub
        self.assertIn("源文件还没有合入远端主干", mod.mirror_page_note("docs/guides/草稿.md", state)[0])

    def test_a_squash_merge_leaves_no_page_marked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = self._repo_pair(tmp)
            self._commit(clone, "规划/00.md", "# 00\n\n第一步。\n", "wip: 1")            # the branch behind a pull request
            self._commit(clone, "规划/00.md", "# 00\n\n定稿。\n", "wip: 2")
            self._commit(origin, "规划/00.md", "# 00\n\n定稿。\n", "docs: 改 00 (#2)")     # squashed onto remote main
            self._git(clone, "fetch", "-q", "origin")
            with mock.patch.object(mod, "REPO_ROOT", clone):
                state = mod.mirror_state()
        self.assertEqual((state.ahead, state.behind), (2, 1))          # history still differs ...
        self.assertEqual((state.stale, state.unmerged, state.missing), (set(), set(), []))      # ... the text does not
        self.assertEqual(mod.mirror_page_note("规划/00.md", state), ("", {}))

    def test_deletions_are_told_apart_by_which_side_made_them(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = self._repo_pair(tmp)
            self._commit(origin, "规划/01.md", "# 01\n", "docs: add 01 (#2)")
            self._git(clone, "pull", "-q", "--no-rebase", "origin", "main")
            # remote main renames one page; the checkout deletes another on purpose and does not lag
            self._git(origin, "mv", "规划/01.md", "规划/01-新名.md")
            self._git(origin, "commit", "-q", "-m", "docs: rename 01 (#3)")
            with mock.patch.object(mod, "REPO_ROOT", clone):
                self._git(clone, "rm", "-q", "docs/changes/20261201-甲.md")
                self._git(clone, "commit", "-q", "-m", "docs: drop 甲 locally")
                ahead = mod.mirror_state()                              # origin's rename is not fetched yet
                self.assertEqual((ahead.ahead, ahead.behind, ahead.missing), (1, 0, []))
                self.assertEqual(mod.mirror_section_note("decisions", ahead), "")       # never "0 个提交" with a list
                self._git(clone, "fetch", "-q", "origin")
                state = mod.mirror_state()
        self.assertEqual(state.removed, {"规划/01.md"})
        self.assertEqual(state.missing, ["规划/01-新名.md"])
        note, front = mod.mirror_page_note("规划/01.md", state)
        self.assertIn("远端主干已经删除或改名了这一页", note)
        self.assertEqual(front["mirror_drift"], "removed")
        self.assertIn(mod.PULL_ADVICE, note)
        self.assertIn("`01-新名.md`", mod.mirror_section_note("plan", state))
        self.assertNotIn("甲.md", mod.mirror_section_note("decisions", state))

    def test_mirror_state_without_a_remote_is_unknown(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, _ = self._repo_pair(tmp)
            with mock.patch.object(mod, "REPO_ROOT", origin):         # a repository that has no remote main ref
                state = mod.mirror_state()
        self.assertFalse(state.known)
        # "no callout" must keep meaning "merged baseline", so a page that could not be compared says so itself:
        # whoever opens it directly never sees the banner on the section index
        note, front = mod.mirror_page_note("规划/00.md", state)
        self.assertIn("> [!WARNING] 无法核对这一页是不是已合并的基线", note)
        self.assertEqual(front, {"source_unverified": True, "mirror_drift": "unknown"})
        self.assertIn("无法核对远端主干", mod.mirror_section_note("plan", state))
        with mock.patch.object(mod, "mirror_state", return_value=state):
            rendered, _, _, _ = mod.build_target_files(mod.SyncOptions())
        leaves = [name for name in rendered if name.startswith(("plan/", "decisions/", "design/")) and "source_path:" in rendered[name]]
        self.assertTrue(leaves)
        self.assertEqual([name for name in leaves if "source_unverified: true" not in rendered[name]
                          or "无法核对这一页是不是已合并的基线" not in rendered[name]], [])
        # the page menu leaves out "edit" and "history" for such a page: the path may not exist on GitHub
        menu = (mod.SITE_DIR / "layouts" / "_partials" / "actions" / "page-urls.html").read_text(encoding="utf-8")
        self.assertIn("$p.Params.source_unverified", menu)

    def test_pages_and_section_indexes_say_when_they_are_not_the_merged_baseline(self) -> None:
        specs, _, _ = mod.collect_doc_specs(mod.SyncOptions())
        sources = {spec.source_rel for spec in specs}
        local_only = next(spec for spec in specs if spec.source_rel.startswith("docs/"))
        drifted = mod.MirrorState(
            remote="abc1234", head="def5678", ahead=1, behind=2, behind_titles=["docs: 乙 (#3)", "docs: {{< x >}} <b> (#2)"],
            on_remote=sources - {local_only.source_rel}, stale={"规划/00_总览与决策.md"}, unmerged={"规划/01_需求规划.md"},
            missing=["docs/changes/20261299-缺的.md", "规划/99_缺的.md"])
        with mock.patch.object(mod, "mirror_state", return_value=drifted):
            rendered, _, _, _ = mod.build_target_files(mod.SyncOptions())
        self.assertIn("> [!WARNING] 本页与远端主干不一致\n> 远端主干上有这一页更新的版本", rendered["plan/00-overview.md"])
        self.assertIn('mirror_drift: "stale"', rendered["plan/00-overview.md"])
        self.assertIn("本机的这一页含有还没合入远端主干的改动", rendered["plan/01-requirements.md"])
        self.assertIn("unmerged_source: true", rendered[local_only.target_rel])
        self.assertIn("> [!WARNING] 源文件还没有合入远端主干", rendered[local_only.target_rel])
        self.assertNotIn("[!WARNING] 本页与远端主干不一致", rendered["plan/02-system-architecture.md"])
        decisions = rendered["decisions/_index.md"]
        self.assertIn("> [!WARNING] 本站镜像落后远端主干 2 个提交", decisions)
        self.assertIn("`20261299-缺的.md`", decisions)
        self.assertNotIn("99_缺的.md", decisions)                       # that file belongs to the plan section
        self.assertIn("`99_缺的.md`", rendered["plan/_index.md"])
        self.assertNotIn("{{< x >}}", decisions)                         # a commit subject cannot open a shortcode
        self.assertNotIn("<b>", decisions)
        design = rendered["design/_index.md"]                            # a real page, not a synthetic index
        self.assertLess(design.index("{{< source-bar >}}"), design.index("本站镜像落后远端主干"))

        level = mod.MirrorState(remote="abc1234", head="abc1234", on_remote=sources)
        with mock.patch.object(mod, "mirror_state", return_value=level):
            clean, _, _, _ = mod.build_target_files(mod.SyncOptions())
        self.assertFalse([name for name, text in clean.items()
                          if "[!WARNING] 本页与远端主干不一致" in text or "[!WARNING] 本站镜像落后" in text
                          or "[!WARNING] 源文件还没有合入" in text or "mirror_drift:" in text])

    def test_each_top_level_section_is_its_own_sidebar_root(self) -> None:
        # Without this the theme falls back to docs_section and shows the plan tree beside every page.
        level = mod.MirrorState(remote="abc1234", head="abc1234")
        with mock.patch.object(mod, "mirror_state", return_value=level):
            rendered, _, _, _ = mod.build_target_files(mod.SyncOptions())
        roots = sorted(name for name, text in rendered.items() if 'sidebar_root_for: "self"' in text.split("\n---\n")[0])
        self.assertEqual(roots, ["decisions/_index.md", "design/_index.md", "plan/_index.md"])     # and no nested section
        for native in ("devlog/_index.md", "context/_index.md"):
            head = (mod.SITE_DIR / "content" / native).read_text(encoding="utf-8").split("\n---\n")[0]
            self.assertIn("sidebar_root_for: self", head, native)

    def test_the_adr_index_is_the_section_page_and_tags_are_search_keywords(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "0042-甲.md"
            source.write_text("# ADR-0042 甲\n\n- 状态：已采纳\n- 标签：pg-boss、D17: 契约, [乙]\n\n## 1. 背景\n\n- 标签：不算\n",
                              encoding="utf-8")
            self.assertEqual(mod.adr_search_keywords(source), {"search_keywords": ['"pg-boss"', '"D17: 契约"', '"[乙]"']})
            source.write_text("# ADR-0042 甲\n\n## 1. 背景\n\n- 标签：不算\n", encoding="utf-8")
            self.assertEqual(mod.adr_search_keywords(source), {})
        level = mod.MirrorState(remote="abc1234", head="abc1234")
        with mock.patch.object(mod, "mirror_state", return_value=level):
            rendered, _, _, _ = mod.build_target_files(mod.SyncOptions())
        index = rendered["decisions/adr/_index.md"]
        head = index.split("\n---\n")[0]
        self.assertIn('source_path: "docs/adr/README.md"', head)
        self.assertIn('section_index: "list"', head)
        self.assertIn("## 按时间线", index)
        self.assertIn("](/decisions/adr/adr-0001/)", index)         # the index links to the mirrored pages
        self.assertNotIn("decisions/adr/readme.md", rendered)
        self.assertIn('search_keywords: ["技术栈", ', rendered["decisions/adr/adr-0001.md"].split("\n---\n")[0])

    def test_the_preview_does_not_refresh_open_pages_unless_asked(self) -> None:
        # Hugo refreshes every open page on each rebuild, and the dev-lane overview rebuilds about once a minute.
        quiet = mod.hugo_serve_command("hugo", "127.0.0.1", 1313)
        self.assertIn("--disableLiveReload", quiet)
        self.assertEqual(quiet[quiet.index("--baseURL") + 1], "http://127.0.0.1:1313/")
        self.assertNotIn("--disableLiveReload", mod.hugo_serve_command("hugo", "127.0.0.1", 1313, live_reload=True))
        self.assertFalse(mod.SyncOptions().live_reload)

    def test_summary_counts_dropped_cells_and_keeps_warnings_apart(self) -> None:
        buffer = io.StringIO()
        mod.LAST_MIRROR_STATE[0] = mod.MirrorState(remote="abc1234", head="def5678", ahead=1, behind=2)
        try:
            with contextlib.redirect_stdout(buffer):
                dropped = mod._print_sync_summary("CHECK", mod.SyncOptions(), 0, 5, 0, {}, [
                    f"{mod.WARN_PREFIX}置顶名单里的变更记录不存在：docs/changes/x.md", "规划/00.md:475 表格列数(4)超出表头(3)",
                    f"{mod.LOST_PREFIX}规划/10.md:291 「<platform>」写在反引号外面"], show_notes=True)
        finally:
            mod.LAST_MIRROR_STATE[0] = None
        text = buffer.getvalue()
        self.assertEqual(dropped, 2)        # both lose source text when rendered, so both fail --check
        self.assertIn("[oink] BASE: HEAD=def5678 remote-main=abc1234 ahead=1 behind=2", text)
        self.assertIn("[oink] WARN: 置顶名单里的变更记录不存在", text)
        self.assertIn("1 source table row(s) have more cells", text)
        self.assertIn("1 piece(s) of source text in angle brackets sit outside backticks", text)
        self.assertIn("  - 规划/10.md:291 「<platform>」写在反引号外面", text)

    def test_angle_bracket_text_is_kept_as_text(self) -> None:
        # a description is rendered as Markdown by the theme and handed out as it is in llms.txt, index.md and
        # navigation.json: code that holds an angle bracket keeps its backticks, other code loses them as before
        self.assertEqual(mod.extract_description("按平台开关 `convert.enabled.<platform>` 放量，见 `a_b`，a < b。\n", "t"),
                         "按平台开关 `convert.enabled.<platform>` 放量，见 a_b，a < b。")
        self.assertEqual(mod.extract_description("写法 ``x`<n>`` 与 `` `<m>` ``。\n", "t"), "写法 ``x`<n>`` 与 `` `<m>` ``。")
        # a description is cut at 117 characters, but never through such a span
        long = mod.extract_description("字" * 100 + " `handoff/<YYYYMMDD-HHMM>.md` 之后的字。\n", "t")
        self.assertEqual(long, "字" * 100 + "…")
        fits = mod.extract_description("字" * 80 + " `handoff/<YYYYMMDD-HHMM>.md` " + "后" * 40 + "\n", "t")
        self.assertEqual(fits, "字" * 80 + " `handoff/<YYYYMMDD-HHMM>.md` " + "后" * 7 + "…")
        for made in (long, fits):
            self.assertNotIn("&lt;", made)
        # in the body of a source file the same text outside backticks is reported, with its line
        lint = mod.load_sibling("check_devlog", "check-devlog.py")
        raw = "# 标题\n\n开关 watch.enabled.<platform>=on，见 `x.<platform>`。\n\n```\npath/<platform>/\n```\n\n换行<br>可以。\n"
        notes = mod.check_swallowed_tags("规划/10.md", raw, lint)
        self.assertEqual(len(notes), 1, notes)
        self.assertTrue(notes[0].startswith(f"{mod.LOST_PREFIX}规划/10.md:3 「<platform>」"), notes)
        # (whether the sources of this repository carry any is for `--check` to say, not for this test)

    def test_watcher_resyncs_when_a_ref_moves_and_keeps_trying_until_it_succeeds(self) -> None:
        stop_event = threading.Event()
        refs = iter([("a", "r1"), ("a", "r2")])
        calls = []

        def fake_apply(*_args: object, **_kwargs: object) -> tuple[int, int, int, list[str], dict[str, int]]:
            calls.append(1)
            if len(calls) == 1:
                raise OSError("transient")
            stop_event.set()
            return (0, 0, 0, [], {})

        with mock.patch.object(mod, "snapshot_source_mtimes", return_value={"a": 1}), \
                mock.patch.object(mod, "mirror_refs", side_effect=lambda: next(refs, ("a", "r2"))), \
                mock.patch.object(mod, "refresh_lanes", side_effect=AssertionError("the watcher must not refresh lanes")), \
                mock.patch.object(mod, "REFS_POLL_SECONDS", 0.0), \
                mock.patch.object(mod, "apply_sync", side_effect=fake_apply), \
                contextlib.redirect_stderr(io.StringIO()):
            mod.watch_sources_loop(mod.SyncOptions(lanes=True, fetch=False), stop_event, interval=0.01)
        self.assertEqual(len(calls), 2, "remote main moved: the drift notes must be re-rendered, also after a failed try")

    def test_lanes_refresh_runs_on_its_own_loop_with_the_sync_options(self) -> None:
        stop_event = threading.Event()
        opts = mod.SyncOptions(lanes=True, fetch=True, changes_days=30)
        seen = []

        def fake_refresh(**kwargs: object) -> bool:
            seen.append(kwargs)
            if len(seen) == 2:
                stop_event.set()
            return True

        with mock.patch.object(mod, "refresh_lanes", side_effect=fake_refresh), \
                mock.patch.object(mod, "LANES_REFRESH_SECONDS", 0.01), \
                mock.patch.object(mod, "LANES_FETCH_SECONDS", 0.0):
            mod.lanes_loop(opts, stop_event)
        self.assertEqual(seen, [{"fetch": True, "quiet": True, "opts": opts}] * 2)
        quiet = mod.SyncOptions(lanes=True, fetch=False)
        stop_event.clear()
        seen.clear()
        with mock.patch.object(mod, "refresh_lanes", side_effect=lambda **kwargs: (seen.append(kwargs), stop_event.set())), \
                mock.patch.object(mod, "LANES_REFRESH_SECONDS", 0.01), \
                mock.patch.object(mod, "LANES_FETCH_SECONDS", 0.0):
            mod.lanes_loop(quiet, stop_event)
        self.assertEqual(seen, [{"fetch": False, "quiet": True, "opts": quiet}])          # --no-fetch is honoured

    def _run_check(self, argv: "list[str]", state: object, written: int = 0, dropped: int = 0, lint: int = 0,
                   fetched: bool = True, overview: bool = True, lanes_ok: bool = True,
                   extra: "tuple[object, ...]" = ()) -> "tuple[int, mock.Mock, mock.Mock]":
        def fake_apply(*_args: object, **_kwargs: object) -> tuple[int, int, int, list[str], dict[str, int]]:
            mod.LAST_MIRROR_STATE[0] = state
            return (written, 5, 0, [], {})

        self.addCleanup(lambda: mod.LAST_MIRROR_STATE.__setitem__(0, None))
        with mock.patch.object(sys, "argv", ["sync-oink-docs.py", *argv]), \
                mock.patch.object(mod, "apply_sync", side_effect=fake_apply), \
                mock.patch.object(mod, "_print_sync_summary", return_value=dropped), \
                mock.patch.object(mod, "lint_pages", return_value=lint), \
                mock.patch.object(mod, "fetch_remote_main", return_value=fetched) as fetch, \
                mock.patch.object(mod, "refresh_lanes", return_value=lanes_ok) as lanes, \
                mock.patch.object(mod, "LANES_PAGE", Path(__file__) if overview else Path(__file__).with_name("no-such-page.md")), \
                contextlib.ExitStack() as stack, \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            for patch in extra:
                stack.enter_context(patch)
            return mod.main(), fetch, lanes

    def test_check_fails_on_each_of_its_conditions(self) -> None:
        level = mod.MirrorState(remote="abc1234", head="abc1234")
        self.assertEqual(self._run_check(["--check"], level)[0], 0)
        self.assertEqual(self._run_check(["--check"], level, fetched=False)[0], 0)          # compared with what is here
        self.assertEqual(self._run_check(["--check"], level, written=1)[0], 1)
        self.assertEqual(self._run_check(["--check"], level, dropped=2)[0], 1)
        self.assertEqual(self._run_check(["--check"], level, lint=1)[0], 1)
        self.assertEqual(self._run_check(["--check"], mod.MirrorState(remote="abc1234", head="def5678", behind=3))[0], 1)
        self.assertEqual(self._run_check(["--check"], mod.MirrorState(remote="abc1234", head="def5678", ahead=3))[0], 0)
        self.assertEqual(self._run_check(["--check"], mod.MirrorState())[0], 1)             # unknown is not a pass
        self.assertEqual(self._run_check(["--check"], None)[0], 1)
        # the overview is part of the site: without it every link to /devlog/lanes/ is broken
        self.assertEqual(self._run_check(["--check"], level, overview=False)[0], 1)
        self.assertEqual(self._run_check(["--check", "--no-fetch"], level, overview=False)[0], 1)

    def test_a_failed_overview_stops_the_build_and_fails_the_sync(self) -> None:
        level = mod.MirrorState(remote="abc1234", head="abc1234")
        build = mock.patch.object(mod, "run_build", return_value=0)
        lock = mock.patch.object(mod, "sync_process_lock", return_value=contextlib.nullcontext())
        with build as ran:
            self.assertEqual(self._run_check(["--build", "--no-fetch"], level, lanes_ok=False, extra=(lock,))[0], 1)
            self.assertEqual(ran.call_count, 0)                         # no production build without the overview
            self.assertEqual(self._run_check(["--build", "--no-fetch"], level, extra=(lock,))[0], 0)
            self.assertEqual(ran.call_count, 1)
        self.assertEqual(self._run_check(["--no-fetch"], level, lanes_ok=False)[0], 1)      # a plain sync says so too
        # the preview goes on: its loop retries the overview about once a minute
        serve = mock.patch.object(mod, "run_serve", return_value=0)
        with serve as served, tempfile.TemporaryDirectory() as tmp, mock.patch.object(mod, "LOCK_FILE", Path(tmp) / "sync.lock"):
            self.assertEqual(self._run_check(["--serve", "--no-fetch"], level, lanes_ok=False, overview=False, extra=())[0], 0)
            self.assertEqual(served.call_count, 1)

    def test_a_check_runs_where_it_cannot_write(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            blocker = Path(tmp) / "a-file"
            blocker.write_text("x", encoding="utf-8")
            with mock.patch.object(mod, "LOCK_FILE", blocker / "site" / ".lock"):       # its folder cannot be created
                with mod.sync_process_lock(read_only=True):
                    pass                                                # a check goes on without the lock
                with self.assertRaises(OSError):
                    with mod.sync_process_lock():                       # a sync that writes must not
                        pass
            lock = Path(tmp) / "site" / ".lock"
            with mock.patch.object(mod, "LOCK_FILE", lock):
                with mod.sync_process_lock(read_only=True):             # a check creates nothing, the lock file included
                    pass
                self.assertFalse(lock.exists())
                self.assertFalse(lock.parent.exists())

    def test_a_check_still_waits_for_a_sync_that_is_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lock = Path(tmp) / "site" / ".lock"
            entered = threading.Event()

            def check() -> None:
                with mod.sync_process_lock(read_only=True):
                    entered.set()

            with mock.patch.object(mod, "LOCK_FILE", lock):
                with mod.sync_process_lock():                           # a sync holds the lock (and created the file)
                    waiter = threading.Thread(target=check)
                    waiter.start()
                    self.assertFalse(entered.wait(0.3))                 # the check is kept out while it writes
                self.assertTrue(entered.wait(5))                        # and gets in once the sync is done
                waiter.join(5)
            self.assertFalse(waiter.is_alive())

    def test_the_preview_leaves_no_watcher_behind_when_hugo_cannot_start(self) -> None:
        started = []

        def fake_watch(_opts: object, stop_event: threading.Event) -> None:
            started.append(stop_event)
            stop_event.wait(5)

        class FakeHugo:
            def poll(self) -> int:
                return 0

            def wait(self, timeout: "float | None" = None) -> int:
                return 0

            def terminate(self) -> None:
                pass

        common = (mock.patch.object(mod, "find_hugo", return_value="hugo"), mock.patch.object(mod.signal, "signal"),
                  mock.patch.object(mod, "watch_sources_loop", side_effect=fake_watch),
                  mock.patch.object(mod, "lanes_loop"), contextlib.redirect_stdout(io.StringIO()))
        before = threading.active_count()
        with contextlib.ExitStack() as stack:
            for patch in common:
                stack.enter_context(patch)
            with mock.patch.object(mod.subprocess, "Popen", side_effect=OSError("exec format error")):
                with self.assertRaises(OSError):
                    mod.run_serve(mod.SyncOptions(lanes=True, fetch=False), "127.0.0.1", 1313)
            self.assertEqual(started, [])                               # nothing was started that could outlive the failure
            self.assertEqual(threading.active_count(), before)
            with mock.patch.object(mod.subprocess, "Popen", return_value=FakeHugo()):
                self.assertEqual(mod.run_serve(mod.SyncOptions(lanes=False, fetch=False), "127.0.0.1", 1313), 0)
            self.assertEqual(len(started), 1)
            self.assertTrue(started[0].is_set())                        # Hugo exited: the watcher was told to stop

    def test_check_fetches_unless_told_not_to_and_never_writes_the_overview(self) -> None:
        level = mod.MirrorState(remote="abc1234", head="abc1234")
        _, fetch, lanes = self._run_check(["--check"], level)
        self.assertEqual((fetch.call_count, lanes.call_count), (1, 0))
        _, fetch, lanes = self._run_check(["--check", "--no-fetch"], level)
        self.assertEqual((fetch.call_count, lanes.call_count), (0, 0))
        code, fetch, lanes = self._run_check(["--no-fetch"], level)                           # a plain sync
        self.assertEqual((code, fetch.call_count), (0, 0))
        self.assertEqual(lanes.call_args.kwargs["fetch"], False)
        self.assertFalse(lanes.call_args.kwargs["opts"].fetch)

    def test_native_pages_missing_from_remote_main_are_listed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            origin, clone = self._repo_pair(tmp)
            self._commit(origin, "site/content/devlog/已入库.md", "x\n", "docs: site page (#2)")
            self._git(clone, "pull", "-q", "--no-rebase", "origin", "main")
            for rel in ("site/content/devlog/本机.md", "site/content/AGENTS.md", "site/content/plan/镜像.md"):
                (clone / rel).parent.mkdir(parents=True, exist_ok=True)
                (clone / rel).write_text("x\n", encoding="utf-8")
            with mock.patch.object(mod, "REPO_ROOT", clone), mock.patch.object(mod, "CONTENT_DIR", clone / "site" / "content"), \
                    mock.patch.object(mod, "MIRROR_DATA", clone / "site" / "data" / "mirror.json"):
                state = mod.mirror_state()
                self.assertEqual(mod.native_unmerged(state), ["AGENTS.md", "devlog/本机.md"])
                self.assertIsNone(mod.native_unmerged(mod.MirrorState()))
                self.assertTrue(mod.write_mirror_data(state))
                self.assertFalse(mod.write_mirror_data(state))                               # unchanged: not rewritten
                data = (clone / "site" / "data" / "mirror.json").read_text(encoding="utf-8")
        self.assertIn('"devlog/本机.md"', data)
        self.assertNotIn("镜像", data)

    def test_watched_sources_include_embedded_images(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "design" / "brand").mkdir(parents=True)
            (root / "design" / "brand" / "a.png").write_bytes(b"x")
            (root / "design" / "brand" / "a.md").write_text("x", encoding="utf-8")
            (root / "design" / "brand" / "a.psd").write_bytes(b"x")
            with mock.patch.object(mod, "REPO_ROOT", root), mock.patch.object(mod, "CONTENT_DIR", root / "site/content"):
                watched = {Path(name).name for name in mod.snapshot_source_mtimes()}
        self.assertEqual(watched, {"a.png", "a.md"})

    def test_p2_05_mtime_fallback_respects_timezone(self) -> None:
        # Run in a UTC subprocess to verify zero hardcoded +08:00 drift
        env = os.environ.copy()
        env["TZ"] = "UTC"
        code = (
            f"import importlib.util, sys; s=importlib.util.spec_from_file_location('m', {str(SCRIPT_PATH)!r}); "
            "m=importlib.util.module_from_spec(s); sys.modules['m']=m; s.loader.exec_module(m); print(m.format_mtime_iso(0))"
        )
        out = subprocess.check_output([sys.executable, "-c", code], env=env, text=True).strip()
        self.assertEqual(out, "1970-01-01T00:00:00+00:00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
