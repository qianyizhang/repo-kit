import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

SCRIPT = Path(__file__).resolve().parents[1] / "skills/reframe-batch/scripts/collect_transcripts.py"


class TranscriptCollectorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.repo = root / "repo"
        self.repo.mkdir()
        subprocess.run(["git", "-C", self.repo, "init", "--quiet"], check=True)
        self.codex = root / "codex"
        self.agy = root / "agy"
        (self.codex / "sessions").mkdir(parents=True)
        (self.codex / "archived_sessions").mkdir()
        (self.agy / "conversations").mkdir(parents=True)
        self.when = datetime.now(timezone.utc)

    def collect(self, *options):
        result = subprocess.run(
            [
                sys.executable,
                SCRIPT,
                "--repo",
                self.repo,
                "--codex-home",
                self.codex,
                "--agy-root",
                self.agy,
                *options,
            ],
            env={key: value for key, value in os.environ.items() if key != "CODEX_THREAD_ID"},
            capture_output=True,
            text=True,
        )
        self.assertTrue(result.stdout, result.stderr)
        return result.returncode, json.loads(result.stdout)

    def codex_trace(self, messages=(), *, parent="", workspace=None, archived=False):
        identifier = str(uuid4())
        directory = "archived_sessions" if archived else "sessions"
        path = self.codex / directory / f"rollout-{identifier}.jsonl"
        items = [("session_meta", {"id": identifier, "cwd": str(workspace or self.repo), "forked_from_id": parent})]
        items.extend(
            (
                "response_item",
                {
                    "type": "message",
                    "role": role,
                    "phase": phase,
                    "content": [
                        {"type": "input_text" if role == "user" else "output_text", "text": message},
                    ],
                },
            )
            for role, phase, message in messages
        )
        path.write_text(
            "".join(
                json.dumps({"timestamp": self.when.isoformat(), "type": kind, "payload": payload}) + "\n"
                for kind, payload in items
            ),
            encoding="utf-8",
        )
        return identifier

    def agy_trace(self):
        def encode_varint(number):
            if number < 128:
                return bytes([number])
            return bytes([(number & 127) | 128]) + encode_varint(number >> 7)

        def length_delimited(number, value):
            return encode_varint(number << 3 | 2) + encode_varint(len(value)) + value

        identifier = str(uuid4())
        db_path = self.agy / "conversation_summaries.db"
        with sqlite3.connect(db_path) as db:
            db.execute(
                "CREATE TABLE conversation_summaries (conversation_id, workspace_uris, "
                "last_modified_time, parent_conversation_id)"
            )
            db.execute(
                "INSERT INTO conversation_summaries VALUES (?, ?, ?, '')",
                (
                    identifier,
                    json.dumps([self.repo.as_uri()]),
                    self.when.isoformat(),
                ),
            )
        with sqlite3.connect(self.agy / "conversations" / (identifier + ".db")) as db:
            db.execute("CREATE TABLE steps (idx INTEGER PRIMARY KEY, step_type, status, step_format, step_payload)")
            for kind, text in (
                (14, "First question"),
                (15, "Final reply"),
                (14, "Second question"),
                (15, "Running the checks"),
                (132, "Tool record"),
            ):
                outer, inner = (19, 2) if kind == 14 else (20, 1)
                db.execute(
                    "INSERT INTO steps (step_type, status, step_format, step_payload) VALUES (?, 3, 0, ?)",
                    (kind, length_delimited(outer, length_delimited(inner, text.encode()))),
                )
        return identifier

    def test_new_chat_scans_both_hosts_and_keeps_completed_exchanges(self):
        codex = self.codex_trace(
            [
                ("user", None, "First Codex question"),
                ("assistant", "commentary", "Intermediate update"),
                ("assistant", "final_answer", "Codex outcome"),
            ]
        )
        self.codex_trace([("user", None, "Unrelated")], workspace=self.repo.with_name("other"))
        agy = self.agy_trace()
        fresh = self.codex_trace([("user", None, "$reframe-batch")])
        status, result = self.collect("--current", fresh)
        self.assertEqual(status, 0)
        self.assertEqual(result["scope"], "repo-timespan")
        self.assertEqual(result["gaps"], [])
        sessions = {s["id"]: s["exchanges"] for s in result["sessions"] if s["exchange_count"]}
        self.assertEqual(
            sessions,
            {
                codex: [{"number": 1, "prompts": ["First Codex question"], "reply": "Codex outcome"}],
                agy: [{"number": 1, "prompts": ["First question"], "reply": "Final reply"}],
            },
        )

    def test_side_chat_uses_archived_origin_and_explicit_session_overrides_it(self):
        original = self.codex_trace(
            [
                ("user", None, "Origin question"),
                ("assistant", "final_answer", "Origin outcome"),
            ],
            archived=True,
        )
        child = self.codex_trace(
            [
                ("user", None, "Side question"),
                ("assistant", "final_answer", "Side outcome"),
            ],
            parent=original,
        )
        _, result = self.collect("--current", child, "--list")
        self.assertEqual(result["scope"], "originating-session")
        self.assertEqual([row["id"] for row in result["sessions"]], [original])
        self.assertNotIn("exchanges", result["sessions"][0])
        _, result = self.collect("--current", child, "--session", f"codex:{child}")
        self.assertEqual(result["sessions"][0]["exchanges"][0]["reply"], "Side outcome")

    def test_time_bound_and_unknown_origin_do_not_widen_scope(self):
        session = self.codex_trace([])
        future = (self.when + timedelta(hours=1)).isoformat()
        status, result = self.collect("--session", f"codex:{session}", "--since", future)
        self.assertEqual(status, 1)
        self.assertEqual(result["sessions"], [])
        child = self.codex_trace([], parent=str(uuid4()))
        status, result = self.collect("--current", child)
        self.assertEqual(status, 1)
        self.assertEqual(result["scope"], "originating-session")
        self.assertIn("Originating Codex trace unavailable", result["gaps"][0])
