#!/usr/bin/env python3
"""Offline end-to-end tests for the board -> Jev request -> triage report boundary."""

import contextlib
import http.server
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest import mock

import kanban as kb

spec = importlib.util.spec_from_file_location("jev", Path(__file__).with_name("jev-triage.py"))
jev = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jev)


def parse(text):
    cards = kb.Items([], kb.date(2026, 12, 12))
    with mock.patch.object(kb, "tables", return_value=kb.scan_tables(kb.DOC_PENDING, text)):
        kb.parse_pending(cards, lambda note: None)
    return cards.items


def sample(status="待负责人确认", due="本周", reason="颜色"):
    return parse(f"""# 06
## A. 待确认

| # | 事项 | 原因 | 默认 | 截止 | 状态 |
| --- | --- | --- | --- | --- | --- |
| Q-1 | 按钮 | {reason} | 沿用 | {due} | {status} |
""")[0]


class TriageTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.board = Path(tmp.name) / "board.json"
        self.out = self.board.with_name("result.json")
        self.data = {"open_items": [dict(sample(), id=str(i)) for i in range(4)]}
        self.seen = []
        self.bad = None

    def respond(self, request, timeout):
        # All answers are low risk with a usable default unless one row is deliberately broken.
        body = json.loads(request.data)
        self.seen.append(body["state"])
        answers = {k: {"type": "noul", "noul": int(k == jev.HAS_DEFAULT)} for k in jev.QUESTIONS}
        payload = {"model": body["model"], "answers": answers, "usage": {"input_tokens": 1, "output_tokens": 1}}
        empty = self.bad == "empty" and len(self.seen) == 2
        if self.bad == "unicode" and len(self.seen) == 2:
            answers[jev.HAS_DEFAULT]["noul"] = "\ud83d"
        response = io.BytesIO(b"" if empty else json.dumps(payload).encode())
        response.headers = {}
        response.status = 204 if empty else 200
        return response

    def invoke(self, *args, target=None):
        self.seen.clear()
        self.board.write_text(json.dumps(self.data), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(jev.OPENER, "open", self.respond), mock.patch.dict(jev.os.environ, {"TYPESAFE_API_KEY": "offline"}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = jev.main([str(self.board), str(target or self.out), "--workers", "1", *args])
        self.messages = out.getvalue() + err.getvalue()
        return code

    def result(self):
        return json.loads(self.out.read_text(encoding="utf-8"))

    def test_negative_limit_and_valid_limits(self):
        self.assertEqual(self.invoke("--limit", "-1"), 2)
        self.assertEqual(self.invoke("--workers", "0"), 2)
        self.assertFalse(self.seen)
        for n in (0, 1, 20):
            self.assertEqual(self.invoke("--limit", str(n)), 0)
            self.assertEqual(len(self.seen), min(n, 4))

    def test_reject_directory_before_dispatch(self):
        self.assertEqual(self.invoke(target=self.board.parent), 2)
        self.assertFalse(self.seen)

    def test_refuse_snapshot_alias_in_both_modes(self):
        self.board.touch()
        alias = self.board.with_name("alias")
        alias.symlink_to(self.board)
        for path in (self.board, alias):
            for args in ([], ["--dry-run"]):
                with self.subTest(path=path.name, args=args):
                    self.assertEqual(self.invoke(*args, target=path), 2)
                    self.assertFalse(self.seen)
                    self.assertEqual(json.loads(self.board.read_text(encoding="utf-8")), self.data)

    def test_metadata_errors_do_not_look_like_partial_success(self):
        for meta in ({"sources": []}, {"sources": {"planning": "local"}}, {"warnings": "oops"}):
            with self.subTest(meta=meta), mock.patch.dict(self.data, meta):
                self.assertEqual(self.invoke(), 2)
                self.assertFalse(self.seen)

    def test_conflicting_defaults_are_reported_with_source_line(self):
        self.data["open_items"][0]["fields"].append(["默认", "另外的做法"])
        self.assertEqual(self.invoke(), 2)
        self.assertIn("06_待补信息清单.md:6", self.messages)
        self.assertFalse(self.seen)

    def test_bad_unicode_in_one_reply_does_not_lose_the_others(self):
        self.bad = "unicode"
        self.assertEqual(self.invoke(), 1)
        report = self.result()
        self.assertEqual(len(report["items"]), 3)
        self.assertEqual(report["failures"][0]["error"]["kind"], "response")
        self.assertFalse(list(self.board.parent.glob("*.part")))

    def test_real_status_and_whole_batch_default_count(self):
        self.bad = "empty"
        self.data["open_items"][1]["fields"] = []
        self.assertEqual(self.invoke(), 1)
        report = self.result()
        self.assertEqual(report["failures"][0]["error"]["status"], 204)
        self.assertEqual(report["stats"]["default_empty"], 1)
        self.assertIsNone(report["failures"][0]["default_field"])
        self.assertIn("没取到默认做法的 1 条", self.messages)

    def test_deadline_and_owner_constraints_override_low_risk_reply(self):
        self.data["open_items"] = [sample(due="财务确认后"), sample(due="W1"), sample(due="无需财务确认")]
        self.assertEqual(self.invoke("--dry-run"), 0)
        states = [row["state"] for row in self.result()["requests"]]
        self.assertEqual(states[0]["due"], "财务确认后")
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(states, self.seen)
        self.assertEqual([r["route"] for r in self.result()["items"]], ["risk_or_manual", "auto", "auto"])

    def test_professional_prerequisites_and_negated_phrases(self):
        manual = ("需财务确认", "W3（需法务确认）", "拿到法务意见后", "法务和财务确认后",
                  "经过财务确认", "收到税务答复后", "须财务批准", "待契约线书面确认",
                  "无需运营确认，仍需财务确认", "需财务拍板", "待法务核实", "法务定稿后",
                  "法务同意后", "财务部确认后", "财务审批后", "税务回复后", "法务与财务共同签批",
                  "待法务", "财务核对", "运营方过目", "契约线复核", "财务部和法务部联合审阅")
        ordinary = ("无需财务确认", "不必等财务确认", "无需经财务确认", "不用等待法务和财务确认",
                    "不需要税务答复", "无须契约线书面确认", "财务页面上线前", "无需法务定稿",
                    "不必等财务拍板", "不用等法务", "等待财务页面上线", "无需财务部和法务部联合核对")
        self.data["open_items"] = [sample(due=due) for due in manual + ordinary]
        self.assertEqual(self.invoke(), 0)
        self.assertEqual([s["due"] for s in self.seen], list(manual + ordinary))
        for row, due in zip(self.result()["items"], manual + ordinary):
            with self.subTest(due=due):
                self.assertEqual(row["route"], "risk_or_manual" if due in manual else "auto")

    def test_invitation_policy_is_preserved_without_reserving_unrelated_ui_copy(self):
        cards = parse(kb.DOC_PENDING.read_text(encoding="utf-8"))
        self.data["open_items"] = [i for i in cards if "邀请奖励活动" in i["group"]]
        self.assertEqual(self.invoke(), 0)
        routes = {i["id"]: i["route"] for i in self.result()["items"]}
        for n in (1, 2, 3, 5):
            self.assertEqual(routes[f"邀请奖励活动 #{n}"], "risk_or_manual")
        self.assertEqual(routes["邀请奖励活动 #9"], "auto")

    def test_unknown_or_resolved_status_is_not_submitted(self):
        self.data["open_items"] = [sample(status="已决定"), sample(status="另作记录"), sample()]
        self.assertEqual(self.invoke(), 0)
        self.assertEqual(len(self.seen), 1)
        self.assertIn("另作记录", str(self.result()["run"]["board"]["warnings"]))

    def test_only_explicit_duplicates_suppress_an_independent_decision(self):
        independent = sample(reason="返利规则见 BR-CALC-19（待决策，财务另定），这里只定卡片展示")
        duplicate = sample(reason="同题：BR-CALC-19")
        for row in (independent, duplicate):
            kb.mark_duplicate(row, {"BR-CALC-19"})
        self.assertNotIn("same_as", independent)
        self.assertEqual(duplicate["same_as"], "BR-CALC-19")
        self.assertEqual(jev.select({"open_items": [independent, duplicate]}), [independent])


class RequestTests(unittest.TestCase):
    """ask() against a server on this machine: what it repeats, whom it trusts and where the key may go."""
    KEY = "not-a-real-one"

    def serve(self, *replies):
        """Answers with (status, headers, body) in turn, the last one for ever; returns the address and what arrived."""
        arrived, left = [], list(replies)

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                arrived.append(self.headers.get("Authorization"))
                status, headers, body = left.pop(0) if len(left) > 1 else left[0]
                data = body.encode("utf-8")
                self.send_response(status)
                for name, value in {**headers, "Content-Length": str(len(data))}.items():
                    self.send_header(name, value)
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST

            def log_message(self, *args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}/", arrived

    def ask(self, address):
        with mock.patch.object(jev, "ENDPOINT", address):
            return jev.ask(self.KEY, "jev-1.0.0", {}, sleep=lambda seconds: None)

    def reply(self, model="jev-1.0.0"):
        answers = {key: {"type": "noul", "noul": 0} for key in jev.QUESTIONS}
        return 200, {}, json.dumps({"model": model, "answers": answers, "usage": {"input_tokens": 1, "output_tokens": 1}})

    def test_overload_is_repeated_and_a_refusal_is_not(self):
        address, arrived = self.serve((429, {"Retry-After": "0"}, ""), (503, {}, ""), self.reply())
        self.assertEqual(3, self.ask(address)["attempts"])
        for status in (400, 401, 422):
            with self.subTest(status=status):
                address, arrived = self.serve((status, {}, "no"))
                with self.assertRaises(jev.CallError):
                    self.ask(address)
                self.assertEqual(1, len(arrived))

    def test_an_answer_from_another_version_is_a_failure(self):
        address, _ = self.serve(self.reply("jev-9.9.9"))
        with self.assertRaises(jev.CallError) as caught:
            self.ask(address)
        self.assertIn("jev-9.9.9", str(caught.exception.record()))

    def test_the_key_goes_to_no_other_host_and_into_no_error_text(self):
        elsewhere, received = self.serve(self.reply())
        for status in (301, 302, 307, 308):
            with self.subTest(status=status):
                address, _ = self.serve((status, {"Location": elsewhere}, ""))
                with self.assertRaises(jev.CallError):
                    self.ask(address)
        self.assertEqual([], received)
        address, _ = self.serve((400, {}, f"bad key {self.KEY}"))
        with self.assertRaises(jev.CallError) as caught:
            self.ask(address)
        self.assertNotIn(self.KEY, str(caught.exception.record()))


if __name__ == "__main__":
    unittest.main()
