from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills/antigravity-handoff/scripts/handoff.py"


def event(step, source, kind, content, *, status="DONE", **extra):
    return {"step_index": step, "source": source, "type": kind, "status": status, "content": content, **extra}


class AntigravityHandoffTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name).resolve()

    def run_cli(self, *args, check=True):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--gemini-home", str(self.home), *map(str, args)],
            check=check,
            capture_output=True,
            text=True,
        )

    def transcript(self, profile, session, name, data):
        path = self.home / profile / "brain" / session / ".system_generated/logs" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        return path

    def test_discovery_filters_by_workspace_and_prefers_full_transcript(self):
        self.transcript("antigravity-cli", "first", "transcript.jsonl", "{}")
        full = self.transcript("antigravity", "first", "transcript_full.jsonl", "{}")
        self.transcript("antigravity-cli", "second", "transcript_full.jsonl", "{}")
        self.transcript("antigravity-cli", "child", "transcript_full.jsonl", "{}")
        db = sqlite3.connect(self.home / "antigravity-cli/conversation_summaries.db")
        self.addCleanup(db.close)
        db.execute(
            "CREATE TABLE conversation_summaries (conversation_id, title, workspace_uris, "
            "last_user_input_time, last_modified_time, parent_conversation_id)"
        )
        first_workspace = self.home / "one space"
        db.executemany(
            "INSERT INTO conversation_summaries VALUES (?, ?, ?, ?, ?, ?)",
            [
                ("first", "First", json.dumps([first_workspace.as_uri()]), "2026-12-01T01:00:00Z", None, ""),
                ("second", "Second", "", "2026-12-01T02:00:00Z", None, ""),
                ("child", "Child", "[]", "2026-12-01T03:00:00Z", None, "second"),
            ],
        )
        db.commit()
        sessions = json.loads(self.run_cli("list").stdout)["sessions"]
        self.assertEqual([s["session_id"] for s in sessions], ["second", "first"])
        matches = json.loads(self.run_cli("list", "--workspace", first_workspace).stdout)["sessions"]
        self.assertEqual([(s["title"], s["transcript_path"]) for s in matches], [("First", str(full))])
        self.assertEqual(matches[0]["transcript_variant"], "full")

    def test_extract_and_preview_keep_only_visible_messages_and_an_unanswered_turn(self):
        user = "USER_EXPLICIT"
        model = "MODEL"
        long = " ".join(f"word{i}" for i in range(151))
        events = [
            event(0, user, "USER_INPUT", "Earlier request"),
            event(2, user, "USER_INPUT", "Earlier follow-up"),
            event(3, user, "USER_INPUT", f"<USER_REQUEST>\n{long}\n</USER_REQUEST>\n<ADDITIONAL_METADATA>hidden"),
            event(4, model, "PLANNER_RESPONSE", "Progress", tool_calls=[{"name": "read_file"}]),
            event(5, model, "GENERIC", "Tool output"),
            event(6, model, "PLANNER_RESPONSE", "Partial draft", status="ERROR"),
            event(8, "SYSTEM", "ERROR_MESSAGE", "System error"),
            event(9, model, "PLANNER_RESPONSE", long, thinking="Internal notes"),
            event(11, model, "PLANNER_RESPONSE", "Second visible reply"),
            event(12, user, "USER_INPUT", "all yes"),
        ]
        data = "".join(json.dumps(entry) + "\n" for entry in events) + '{"step_index":'
        path = self.transcript("antigravity-cli", "example", "transcript_full.jsonl", data)
        result = self.run_cli("extract", "--session", "example")
        header, first, second, answered, unanswered = map(json.loads, result.stdout.splitlines())
        self.assertEqual((header["transcript_path"], header["turn_count"]), (str(path), 4))
        self.assertTrue(header["unanswered"])
        self.assertTrue(header["partial_final_line"])
        self.assertEqual([first["turn_index"], second["turn_index"]], [1, 2])
        self.assertEqual(answered["query"]["text"], long)
        self.assertEqual(answered["query"]["step_index"], 3)
        self.assertEqual(
            [(m["step_index"], m["text"]) for m in answered["responses"]], [(9, long), (11, "Second visible reply")]
        )
        self.assertEqual(unanswered["query"]["text"], "all yes")
        self.assertEqual(unanswered["responses"], [])
        preview = json.loads(self.run_cli("preview", "--transcript", path).stdout)
        self.assertEqual([t["turn_index"] for t in preview["recent_turns"]], [2, 3, 4])
        visible = preview["recent_turns"][1]
        for message in (visible["query"], visible["responses"][0]):
            self.assertEqual(message["text"].split(), long.split()[:150])
            self.assertTrue(message["truncated"])

    def test_invalid_interior_line_fails_without_partial_output(self):
        path = self.transcript("antigravity-cli", "bad", "transcript_full.jsonl", "{}\n{\n{}\n")
        result = self.run_cli("extract", "--transcript", path, check=False)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("at line 2", result.stderr)

    def test_selected_turns_keep_order_and_report_activity_after_progress(self):
        rows = [
            event(1, "USER_EXPLICIT", "USER_INPUT", "first"),
            event(2, "USER_EXPLICIT", "USER_INPUT", "OMITTED"),
            event(3, "USER_EXPLICIT", "USER_INPUT", "last"),
            event(4, "MODEL", "PLANNER_RESPONSE", "capturing now"),
            event(5, "MODEL", "PLANNER_RESPONSE", "", tool_calls=[{"name": "PRIVATE"}]),
            event(6, "SYSTEM", "ERROR_MESSAGE", "PRIVATE"),
        ]
        path = self.transcript(
            "antigravity", "fixture", "transcript.jsonl", "".join(json.dumps(r) + "\n" for r in rows)
        )
        result = self.run_cli("extract", "--transcript", path, "--turn", "3", "--turn", "1", "--turn", "1")
        header, first, last = map(json.loads, result.stdout.splitlines())
        self.assertEqual([first["turn_index"], last["turn_index"]], [1, 3])
        self.assertNotIn("OMITTED", result.stdout)
        self.assertNotIn("PRIVATE", result.stdout)
        self.assertFalse(header["unanswered"])
        self.assertEqual(header["last_reply_step"], 4)
        self.assertEqual(header["following_activity"], {"tool_calls": 1, "errors": 1, "last_step": 6})
        preview = json.loads(self.run_cli("preview", "--transcript", path).stdout)
        self.assertEqual(preview["following_activity"], header["following_activity"])
        for number in ("0", "4"):
            bad = self.run_cli("extract", "--transcript", path, "--turn", "1", "--turn", number, check=False)
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual(bad.stdout, "")
            self.assertIn("turn", bad.stderr)

    def test_following_activity_resets_on_reply_and_new_request(self):
        rows = [
            event(1, "USER_EXPLICIT", "USER_INPUT", "first"),
            event(2, "SYSTEM", "ERROR_MESSAGE", "error"),
            event(3, "MODEL", "PLANNER_RESPONSE", "recovered"),
        ]
        path = self.transcript(
            "antigravity", "fixture", "transcript.jsonl", "".join(json.dumps(r) + "\n" for r in rows)
        )
        preview = json.loads(self.run_cli("preview", "--transcript", path).stdout)
        self.assertIsNone(preview["following_activity"])
        with path.open("a") as source:
            for row in [event(4, "SYSTEM", "ERROR_MESSAGE", "error"), event(5, "USER_EXPLICIT", "USER_INPUT", "next")]:
                print(json.dumps(row), file=source)
        preview = json.loads(self.run_cli("preview", "--transcript", path).stdout)
        self.assertIsNone(preview["last_reply_step"])
        self.assertIsNone(preview["following_activity"])

    def test_preview_bounds_long_lines_and_repeated_progress(self):
        rows = [event(1, "USER_EXPLICIT", "USER_INPUT", "x" * 4000)]
        rows.extend(event(i, "MODEL", "PLANNER_RESPONSE", str(i)) for i in range(2, 12))
        path = self.transcript(
            "antigravity", "fixture", "transcript.jsonl", "".join(json.dumps(r) + "\n" for r in rows)
        )
        turn = json.loads(self.run_cli("preview", "--transcript", path).stdout)["recent_turns"][0]
        self.assertEqual(turn["response_count"], 10)
        self.assertEqual([m["text"] for m in turn["responses"]], ["10", "11"])
        self.assertEqual(len(turn["query"]["text"]), 1500)
        self.assertTrue(turn["query"]["truncated"])
