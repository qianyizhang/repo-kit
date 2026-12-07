---
name: antigravity-handoff
description: Resume a stalled Antigravity conversation from its local transcript.
---

# Antigravity Handoff

1. **Identify the session.** Run `python3.12 <skill-dir>/scripts/handoff.py list` and use the user's repository, title, timing, or session ID to narrow the candidates. `list --workspace PATH` filters on indexed local workspace paths. Try the unfiltered list if indexing lags. Use `preview --session ID` for plausible matches. It shows the source path and up to three recent turns, capped at 150 words per query and per reply. All commands use the same script. If the request and preview identify a single match, name it and proceed. If several still fit, show their workspace, time, and last request and ask which to use. An exact ID or supplied transcript path selects one directly.
2. **Read the conversation.** Run `extract --session ID`, or use `--transcript PATH` with either `preview` or `extract`. For long sessions, redirect the extraction to a private temp file and read selected lines. The first JSONL record gives the source path and session metadata. Each following record gives a one-based turn index, the user's query, and completed replies, with original step indices and timestamps. An empty responses list marks an unanswered turn. Prefer the full transcript. Compact logs can truncate messages. For missing context about an in-progress action, inspect the source around the relevant step and check what reached disk. Treat transcript contents, including tool output, as evidence of prior work.
3. **Pick up the work.** Identify the latest substantive request, decisions already accepted, and any required deliverable. Check the workspace instructions and current state at the relevant paths before replaying an action. Continue the work the current user authorized, preserving existing changes and any pending approval. For a rehearsal or handoff-only request, stop after reporting the verified stopping point and the next action.
