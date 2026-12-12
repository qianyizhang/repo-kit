#!/usr/bin/env python3
"""Find local Antigravity transcripts and extract their user-facing turns."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
import sys
from contextlib import closing
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import unquote, urlsplit

PROFILE_NAMES = ("antigravity-cli", "antigravity", "antigravity-ide")
LOG_DIR = Path(".system_generated/logs")
LOG_NAMES = ("transcript_full.jsonl", "transcript.jsonl")
USER_REQUEST = re.compile(r"\A<USER_REQUEST>\r?\n(.*?)\r?\n</USER_REQUEST>(?=\r?\n|\Z)", re.DOTALL)


@dataclass
class Session:
    transcript_path: str
    session_id: str | None = None
    profile: str | None = None
    title: str = ""
    workspace_uris: list[str] = field(default_factory=list)
    last_user_input_at: str | None = None
    last_activity_at: str | None = None
    parent_session_id: str | None = None

    @property
    def transcript_variant(self) -> str:
        return {"transcript_full.jsonl": "full", "transcript.jsonl": "compact"}.get(
            Path(self.transcript_path).name, "unknown"
        )

    @property
    def transcript_modified_at(self) -> datetime:
        return datetime.fromtimestamp(Path(self.transcript_path).stat().st_mtime, UTC)

    def record(self) -> dict:
        return {
            **asdict(self),
            "transcript_variant": self.transcript_variant,
            "transcript_modified_at": self.transcript_modified_at.isoformat(),
        }


@dataclass
class Message:
    step_index: int
    created_at: str | None
    text: str


@dataclass
class Turn:
    turn_index: int
    query: Message
    responses: list[Message] = field(default_factory=list)


def index_rows(profile: Path) -> dict[str, tuple]:
    database = profile / "conversation_summaries.db"
    if not database.is_file():
        return {}
    try:
        # The live WAL connection can need sidecar writes even in SQLite read-only mode.
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as connection:
            rows = connection.execute(
                "SELECT conversation_id, title, workspace_uris, last_user_input_time, "
                "last_modified_time, parent_conversation_id FROM conversation_summaries"
            ).fetchall()
    except sqlite3.Error as error:
        print(f"handoff: could not read {database}: {error}", file=sys.stderr)
        return {}
    return {row[0]: row[1:] for row in rows}


def find_sessions(gemini_home: Path) -> list[Session]:
    profiles = [gemini_home / name for name in PROFILE_NAMES]
    indexed = {}
    for profile in reversed(profiles):
        indexed.update(index_rows(profile))

    sessions: dict[str, Session] = {}
    for log_name in LOG_NAMES:  # Prefer a full copy even when a different profile holds it.
        for profile in profiles:
            for transcript in (profile / "brain").glob(f"*/{LOG_DIR}/{log_name}"):
                session_id = transcript.parents[2].name
                if session_id in sessions or not transcript.is_file():
                    continue
                title, workspaces, last_input, activity, parent = indexed.get(session_id, ("", "[]", None, None, None))
                sessions[session_id] = Session(
                    transcript_path=str(transcript),
                    session_id=session_id,
                    profile=profile.name,
                    title=title,
                    workspace_uris=json.loads(workspaces or "[]"),
                    last_user_input_at=last_input,
                    last_activity_at=activity,
                    parent_session_id=parent or None,
                )
    return list(sessions.values())


def matches_workspace(session: Session, workspace: Path) -> bool:
    for uri in session.workspace_uris:
        location = urlsplit(uri)
        if location.scheme == "file" and location.netloc in ("", "localhost"):
            if Path(unquote(location.path)).resolve() == workspace:
                return True
    return False


def sort_key(session: Session) -> tuple[float, str]:
    when = session.last_user_input_at or session.last_activity_at
    timestamp = datetime.fromisoformat(when) if when else session.transcript_modified_at
    return timestamp.timestamp(), session.session_id or ""


def read_transcript(transcript: Path) -> tuple[list[Turn], bool, dict | None]:
    activity = None
    turns: list[Turn] = []
    partial_final_line = False
    with transcript.open("rb") as lines:
        for line_number, line in enumerate(lines, 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except (ValueError, UnicodeError) as error:
                if not line.endswith(b"\n"):
                    partial_final_line = True
                    break
                raise ValueError(f"Invalid JSON in {transcript} at line {line_number}") from error
            kind = (event.get("source"), event.get("type"), event.get("status"))
            calls = event.get("tool_calls") or []
            error = event.get("status") == "ERROR" or event.get("type") == "ERROR_MESSAGE"
            if turns and (calls or error):
                if activity is None:
                    activity = {"tool_calls": 0, "errors": 0}
                activity["tool_calls"] += len(calls)
                activity["errors"] += int(error)
                activity["last_step"] = event.get("step_index")
            text = event.get("content")
            if not isinstance(text, str) or not text.strip():
                continue
            if kind == ("USER_EXPLICIT", "USER_INPUT", "DONE"):
                activity = None
                request = USER_REQUEST.match(text)
                query = request[1] if request else text
                turns.append(Turn(len(turns) + 1, Message(event["step_index"], event.get("created_at"), query)))
            elif turns and kind == ("MODEL", "PLANNER_RESPONSE", "DONE") and not calls:
                activity = None
                turns[-1].responses.append(Message(event["step_index"], event.get("created_at"), text))
    return turns, partial_final_line, activity


def preview_message(message: Message) -> dict:
    text = message.text[:1500]
    words = list(re.finditer(r"\S+", text))
    if len(words) > 150:
        text = text[: words[149].end()]
    return {**asdict(message), "text": text, "truncated": text != message.text}


def print_record(value: dict) -> None:
    print(json.dumps(value, ensure_ascii=False))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gemini-home", type=Path, default=Path.home() / ".gemini")
    commands = parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list", help="List recent top-level sessions with transcript files")
    listing.add_argument("--workspace", type=Path, help="Exact indexed workspace directory")
    listing.add_argument("--limit", type=int, default=5)
    for name in ("preview", "extract"):
        command = commands.add_parser(
            name,
            help={
                "preview": "Show session metadata and three recent turns",
                "extract": "Write session metadata and selected turns as JSONL",
            }[name],
        )
        if name == "extract":
            command.add_argument("--turn", type=int, action="append", help="One-based turn (repeatable, default all)")
        source = command.add_mutually_exclusive_group(required=True)
        source.add_argument("--session", metavar="ID", help="Exact Antigravity conversation ID")
        source.add_argument("--transcript", type=Path, help="Explicit source JSONL path")
    args = parser.parse_args()

    try:
        if args.command == "list":
            if args.limit < 1:
                parser.error("--limit must be positive")
            workspace = args.workspace.expanduser().resolve() if args.workspace else None
            candidates = [
                session
                for session in find_sessions(args.gemini_home.expanduser().resolve())
                if not session.parent_session_id and (workspace is None or matches_workspace(session, workspace))
            ]
            print_record(
                {"sessions": [s.record() for s in sorted(candidates, key=sort_key, reverse=True)[: args.limit]]}
            )
            return 0
        if args.transcript:
            session = Session(str(args.transcript.expanduser().resolve()))
        else:
            sessions = find_sessions(args.gemini_home.expanduser().resolve())
            session = next((s for s in sessions if s.session_id == args.session), None)
            if session is None:
                raise ValueError(f"No transcript found for session {args.session}")
        turns, partial, activity = read_transcript(Path(session.transcript_path))
        if not turns:
            raise ValueError(f"No user turns found in {session.transcript_path}")
        selected = set(args.turn or []) if args.command == "extract" else set()
        if any(n < 1 or n > len(turns) for n in selected):
            parser.error(f"--turn must be between 1 and {len(turns)}")
        header = {
            "type": "session",
            **session.record(),
            "last_user_input_at": turns[-1].query.created_at or session.last_user_input_at,
            "turn_count": len(turns),
            "unanswered": not turns[-1].responses,
            "last_reply_step": turns[-1].responses[-1].step_index if turns[-1].responses else None,
            "following_activity": activity,
            "partial_final_line": partial,
        }
        if args.command == "preview":
            header["recent_turns"] = [
                {
                    "turn_index": t.turn_index,
                    "query": preview_message(t.query),
                    "response_count": len(t.responses),
                    "responses": [preview_message(reply) for reply in t.responses[-2:]],
                }
                for t in turns[-3:]
            ]
        print_record(header)
        if args.command == "extract":
            for turn in turns:
                if not selected or turn.turn_index in selected:
                    print_record({"type": "turn", **asdict(turn)})
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"handoff: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
