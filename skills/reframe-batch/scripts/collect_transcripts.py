#!/usr/bin/env python3
"""Read local Codex and Antigravity exchanges for Reframe Batch."""

from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
from collections.abc import Iterable, Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse
from uuid import UUID


@dataclass
class Exchange:
    prompts: list[str]
    reply: str


@dataclass
class Session:
    source: str
    id: str
    workspaces: tuple[Path, ...]
    activity: datetime
    parent: str = ""
    exchanges: list[Exchange] = field(default_factory=list)
    note: str = ""


def timestamp(value: str) -> datetime:
    result = datetime.fromisoformat(value)
    return result if result.tzinfo else result.astimezone()


def date_bound(value: str, now: datetime) -> datetime:
    relative = re.fullmatch(r"(\d+)([mhdw])", value)
    if relative:
        unit = {"m": "minutes", "h": "hours", "d": "days", "w": "weeks"}[relative[2]]
        return now - timedelta(**{unit: int(relative[1])})
    return timestamp(value)


def session_id(value: str) -> tuple[str, str]:
    value = value.removeprefix("codex://threads/")
    source, colon, identifier = value.partition(":")
    if not colon:
        source, identifier = "", source
    if source not in {"", "codex", "agy"}:
        raise ValueError(f"Unknown session source: {source}")
    return source, str(UUID(identifier))


def worktrees(repo: Path) -> set[Path]:
    result = subprocess.run(
        ["git", "-C", repo, "worktree", "list", "--porcelain", "-z"],
        capture_output=True,
        check=True,
    )
    return {
        Path(os.fsdecode(record.removeprefix(b"worktree "))).resolve()
        for record in result.stdout.split(b"\0")
        if record.startswith(b"worktree ")
    }


def in_repo(session: Session, roots: set[Path]) -> bool:
    return any(path.is_relative_to(root) for path in session.workspaces for root in roots)


def codex_rows(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                if line.endswith("\n"):
                    raise
                # An active rollout can end with a partially appended line.


def codex_meta(path: Path) -> Session | None:
    with closing(codex_rows(path)) as rows:
        row = next(rows, {})
    if row.get("type") != "session_meta":
        return None
    meta = row["payload"]
    source = meta.get("source")
    if isinstance(source, dict) and "subagent" in source:
        return None
    cwd = meta.get("cwd")
    parent = meta.get("forked_from_id") or meta.get("parent_thread_id") or ""
    return Session(
        "codex",
        meta["id"],
        (Path(cwd).resolve(),) if cwd else (),
        timestamp(row["timestamp"]),
        parent,
    )


def codex_exchange(path: Path, session: Session) -> Session:
    prompts: list[str] = []
    legacy_reply = ""
    turn_events = False

    def finish(reply: str, row: dict) -> None:
        if prompts and reply.strip():
            session.exchanges.append(Exchange(prompts.copy(), reply.strip()))
            session.activity = max(session.activity, timestamp(row["timestamp"]))
            prompts.clear()

    for row in codex_rows(path):
        payload = row.get("payload", {})
        kind = payload.get("type")
        if row["type"] == "event_msg":
            if kind == "task_complete":
                finish(payload.get("last_agent_message") or legacy_reply, row)
                prompts.clear()
            if kind in {"task_started", "turn_aborted", "task_complete"}:
                turn_events = True
                legacy_reply = ""
                if kind != "task_complete":
                    prompts.clear()
            continue
        if row["type"] != "response_item" or kind != "message":
            continue
        message = "\n".join(
            item["text"]
            for item in payload.get("content", [])
            if item.get("type") in {"input_text", "output_text", "text"} and item.get("text")
        ).strip()
        role, phase = payload.get("role"), payload.get("phase")
        if (
            role == "user"
            and message
            and not message.startswith(
                (
                    "# AGENTS.md instructions for ",
                    "<environment_context>",
                    "<turn_aborted>",
                )
            )
        ):
            if legacy_reply and not turn_events:
                finish(legacy_reply, row)
            legacy_reply = ""
            prompts.append(message)
            session.activity = max(session.activity, timestamp(row["timestamp"]))
        if role == "assistant" and phase == "final_answer":
            finish(message, row)
            legacy_reply = ""
        if role == "assistant" and phase is None and message:
            legacy_reply = message
            if not turn_events:
                last_reply_row = row
    if legacy_reply and not turn_events:
        finish(legacy_reply, last_reply_row)
    return session


@contextmanager
def read_database(path: Path) -> Iterator[sqlite3.Connection]:
    # An idle WAL-mode DB can require creating a sidecar even in mode=ro.
    wal = path.with_name(path.name + "-wal")
    if wal.exists() and wal.stat().st_size:
        if not path.with_name(path.name + "-shm").exists():
            raise OSError("SQLite WAL without a shared-memory sidecar")
        flags = "?mode=ro"
    else:
        flags = "?mode=ro&immutable=1"
    with closing(sqlite3.connect(path.as_uri() + flags, uri=True)) as connection:
        yield connection


def wire_fields(data: bytes) -> Iterator[tuple[int, int | bytes]]:
    """Decode only the protobuf wire types used by AGY's saved steps."""
    offset = 0

    def varint() -> int:
        nonlocal offset
        value = 0
        for shift in range(0, 70, 7):
            if offset >= len(data):
                break
            byte = data[offset]
            offset += 1
            value |= (byte & 127) << shift
            if byte < 128:
                return value
        raise ValueError("Invalid protobuf varint")

    while offset < len(data):
        tag = varint()
        wire = tag & 7
        if wire == 0:
            yield tag >> 3, varint()
            continue
        if wire not in {1, 2, 5}:
            raise ValueError("Unsupported protobuf wire type")
        length = varint() if wire == 2 else (8 if wire == 1 else 4)
        end = offset + length
        if end > len(data):
            raise ValueError("Truncated protobuf field")
        if wire == 2:
            yield tag >> 3, data[offset:end]
        offset = end


def agy_text(kind: int, payload: bytes) -> str:
    # UserInput.query and PlannerResponse.response. Other fields can contain
    # reasoning, attachment metadata and private tool input.
    outer, inner = (19, 2) if kind == 14 else (20, 1)
    for tag, message in wire_fields(payload):
        if tag == outer and isinstance(message, bytes):
            return "\n".join(
                value.decode("utf-8")
                for field_number, value in wire_fields(message)
                if field_number == inner and isinstance(value, bytes)
            ).strip()
    raise ValueError("Missing Antigravity message payload")


def pair_agy_steps(steps: Iterable[tuple[bool, str]]) -> list[Exchange]:
    exchanges: list[Exchange] = []
    prompts: list[str] = []
    reply = ""
    for user, text in steps:
        if user:
            if prompts and reply:
                exchanges.append(Exchange(prompts, reply))
                prompts = []
            reply = ""
            if text:
                prompts.append(text)
        else:
            reply = text
    if prompts and reply:
        exchanges.append(Exchange(prompts, reply))
    return exchanges


def agy_steps(db: sqlite3.Connection) -> Iterator[tuple[bool, str]]:
    steps = db.execute(
        "SELECT step_type, status, step_format, CASE WHEN step_type IN (14, 15) "
        "THEN step_payload END FROM steps ORDER BY idx"
    )
    for kind, status, encoding, payload in steps:
        if kind not in {14, 15} or (kind == 15 and status != 3):
            # A progress message followed by tool work is not a completed reply.
            yield False, ""
            continue
        if encoding != 0:
            raise ValueError("Unsupported Antigravity step format")
        yield kind == 14, agy_text(kind, payload)


def agy_index_steps(db: sqlite3.Connection, identifier: str) -> Iterator[tuple[bool, str]]:
    chunks = db.execute(
        "SELECT user_step_byte_offsets, user_body, agent_step_byte_offsets, agent_body "
        "FROM conversations_fts WHERE conversation_id = ? AND chunk_index >= 0 ORDER BY chunk_index",
        (identifier,),
    )
    for user_offsets, user_body, agent_offsets, agent_body in chunks:
        messages = []
        for user, offsets, body in ((True, user_offsets, user_body), (False, agent_offsets, agent_body)):
            marks = json.loads(offsets or "[]")
            if not marks:
                continue
            raw = body.encode("utf-8")
            ends = [offset for _, offset in marks[1:]] + [len(raw)]
            for (step, start), end in zip(marks, ends, strict=True):
                messages.append((step, user, raw[start:end].decode("utf-8").strip()))
        for _, user, text in sorted(messages):
            yield user, text


def workspace_paths(value: str) -> tuple[Path, ...]:
    paths = []
    for uri in json.loads(value or "[]"):
        parsed = urlparse(uri)
        if parsed.scheme == "file" and parsed.netloc in {"", "localhost", "~"}:
            prefix = "~" if parsed.netloc == "~" else ""
            paths.append(Path(prefix + unquote(parsed.path)).expanduser().resolve())
    return tuple(paths)


def agy_sessions(
    root: Path,
    identifiers: set[str],
    roots: set[Path],
    since: datetime | None,
    until: datetime | None,
    failures: dict[str, str],
) -> Iterator[Session]:
    with read_database(root / "conversation_summaries.db") as db:
        rows = db.execute(
            "SELECT conversation_id, workspace_uris, last_modified_time, parent_conversation_id "
            "FROM conversation_summaries"
        )
        for identifier, workspaces, modified, parent in rows:
            if identifiers and identifier not in identifiers:
                continue
            try:
                activity = timestamp(modified)
                if outside_window(activity, since, until):
                    continue
                session = Session("agy", identifier, workspace_paths(workspaces), activity, parent)
                if not identifiers and (parent or not in_repo(session, roots)):
                    continue
                path = root / "conversations" / (str(UUID(identifier)) + ".db")
                if path.is_file():
                    with read_database(path) as trajectory:
                        session.exchanges = pair_agy_steps(agy_steps(trajectory))
                elif path.with_suffix(".pb").is_file():
                    session.exchanges = pair_agy_steps(agy_index_steps(db, identifier))
                    if not session.exchanges:
                        raise ValueError("Legacy trajectory has no indexed prompt/reply pairs")
                    session.note = "Legacy search index only. Final-reply status could not be verified."
                else:
                    raise OSError("Local transcript file unavailable")
            except (OSError, ValueError, sqlite3.Error) as error:
                failures[identifier] = str(error)
                continue
            yield session


def outside_window(activity: datetime, since: datetime | None, until: datetime | None) -> bool:
    return (since is not None and activity < since) or (until is not None and activity > until)


def codex_paths(home: Path) -> Iterator[Path]:
    yield from (home / "sessions").rglob("rollout-*.jsonl")
    yield from (home / "archived_sessions").rglob("rollout-*.jsonl")


def find_current(home: Path, identifier: str) -> tuple[Session | None, str | None]:
    visited: set[str] = set()
    while identifier and identifier not in visited:
        visited.add(identifier)
        for path in codex_paths(home):
            if path.stem.endswith(identifier) and (session := codex_meta(path)) and session.id == identifier:
                if session.parent:
                    identifier = session.parent
                    break
                return codex_exchange(path, session), None
        else:
            if len(visited) > 1:
                return None, f"Originating Codex trace unavailable: {identifier}"
            return None, None
    return None, "Could not resolve the originating Codex chat"


def collect(args: argparse.Namespace) -> dict:
    now = datetime.now(timezone.utc)
    since = date_bound(args.since, now) if args.since else None
    until = date_bound(args.until, now) if args.until else None
    if since and until and since > until:
        raise ValueError("Start of the timespan is after its end")
    gaps: list[str] = []
    if not (args.session or since or until) and args.current:
        _, current_id = session_id(args.current)
        current, gap = find_current(args.codex_home, current_id)
        if gap:
            return report("originating-session", [], [gap], args.list)
        if current and current.exchanges:
            return report("originating-session", [current], gaps, args.list)

    wanted = {session_id(value) for value in args.session}
    if not wanted and since is None and until is None:
        since = now - timedelta(hours=24)
    roots = worktrees(args.repo) if not wanted else set()
    sessions: dict[tuple[str, str], Session] = {}
    for source in ("codex", "agy"):
        identifiers = {identifier for host, identifier in wanted if not host or host == source}
        if wanted and not identifiers:
            continue
        if source == "codex":
            if not any((args.codex_home / directory).is_dir() for directory in ("sessions", "archived_sessions")):
                gaps.append("Codex session directories unavailable")
            for path in codex_paths(args.codex_home):
                if identifiers and not any(path.stem.endswith(identifier) for identifier in identifiers):
                    continue
                try:
                    if not identifiers and since and path.stat().st_mtime < since.timestamp():
                        continue
                    session = codex_meta(path)
                    if not session or (not identifiers and not in_repo(session, roots)):
                        continue
                    if (source, session.id) in sessions:
                        continue
                    session = codex_exchange(path, session)
                    if not outside_window(session.activity, since, until):
                        sessions[source, session.id] = session
                except (OSError, KeyError, ValueError) as error:
                    gaps.append(f"Codex trace {path.name}: {error}")
        else:
            found_root = False
            failures: dict[str, str] = {}
            for root in args.agy_root:
                if not (root / "conversation_summaries.db").is_file():
                    continue
                found_root = True
                try:
                    for session in agy_sessions(root, identifiers, roots, since, until, failures):
                        key = source, session.id
                        previous = sessions.get(key)
                        if previous is None or (not session.note, session.activity) > (
                            not previous.note,
                            previous.activity,
                        ):
                            sessions[key] = session
                except (OSError, ValueError, sqlite3.Error) as error:
                    gaps.append(f"Antigravity index {root.name}: {error}")
            if not found_root:
                gaps.append("Antigravity conversation indexes unavailable")
            gaps.extend(
                f"agy:{identifier}: {error}"
                for identifier, error in failures.items()
                if (source, identifier) not in sessions
            )

    for source, identifier in sorted(wanted):
        if not any(key_id == identifier and (not source or key_source == source) for key_source, key_id in sessions):
            gaps.append(f"Session {source + ':' if source else ''}{identifier} unavailable in the selected scope")
    return report("explicit-sessions" if wanted else "repo-timespan", sessions.values(), gaps, args.list, since, until)


def report(scope, sessions, gaps, inventory, since=None, until=None) -> dict:
    result = []
    for session in sorted(sessions, key=lambda item: (item.activity, item.source, item.id)):
        row = {
            "source": session.source,
            "id": session.id,
            "workspaces": [str(path) for path in session.workspaces],
            "activity": session.activity.isoformat(),
            "exchange_count": len(session.exchanges),
        }
        if session.note:
            row["note"] = session.note
        if not inventory:
            row["exchanges"] = [
                {"number": number, "prompts": exchange.prompts, "reply": exchange.reply}
                for number, exchange in enumerate(session.exchanges, 1)
            ]
        result.append(row)
    return {
        "scope": scope,
        "since": since.isoformat() if since else None,
        "until": until.isoformat() if until else None,
        "sessions": result,
        "gaps": gaps,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--session", action="append", default=[])
    parser.add_argument("--current", default=os.environ.get("CODEX_THREAD_ID"))
    parser.add_argument("--since", help="ISO date/time or a duration such as 24h")
    parser.add_argument("--until", help="Inclusive ISO date/time or relative duration")
    parser.add_argument("--list", action="store_true", help="Omit message text")
    parser.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")))
    parser.add_argument("--agy-root", type=Path, action="append", help="Override Antigravity roots")
    args = parser.parse_args()
    args.codex_home = args.codex_home.expanduser().resolve()
    args.agy_root = [
        path.expanduser().resolve()
        for path in (args.agy_root or [Path.home() / ".gemini" / name for name in ("antigravity-cli", "antigravity")])
    ]
    try:
        result = collect(args)
    except (OSError, KeyError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"collect_transcripts: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(not result["sessions"] and bool(result["gaps"]))


if __name__ == "__main__":
    raise SystemExit(main())
