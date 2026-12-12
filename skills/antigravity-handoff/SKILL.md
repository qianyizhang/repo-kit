---
name: antigravity-handoff
description: Resume a stalled Antigravity conversation from its local transcript.
---

# Antigravity Handoff

1. **Identify the session.** Run `python3.12 <skill-dir>/scripts/handoff.py list` and use the user's repository, title, timing, or session ID to narrow the candidates. `list --workspace PATH` filters on indexed local workspace paths. Try the unfiltered list if indexing lags. Use `preview --session ID` for plausible matches. It shows the source path and up to three recent turns, with the last two replies per turn. Each preview message is capped at 150 words and 1,500 characters. All commands use the same script. If the request and preview identify a single match, name it and proceed. If several still fit, show their workspace, time, and last request and ask which to use. An exact ID or supplied transcript path selects one directly.
2. **Read selected turns.** Start with the preview. For missing decisions, run `extract --session ID --turn 4 --turn 5` with the one-based indices you need. Either command accepts `--transcript PATH` instead of a session ID. Omit `--turn` only when the entire conversation is needed. JSONL starts with session metadata, then the selected turns in source order. Prefer the full source log because compact logs can truncate messages.
3. **Locate the stopping point.** `unanswered` means no visible reply to the last query. A progress reply can precede a stall. Check `last_reply_step` and `following_activity` for later tools or errors. Inspect only relevant source steps and confirm what reached disk. Treat transcript content as evidence of prior work.
4. **Pick up the work.** Identify the latest substantive request, decisions already accepted, and any required deliverable. Check the workspace instructions and current state at the relevant paths before replaying an action. Continue the work the current user authorized, preserving existing changes and any pending approval. For a rehearsal or handoff-only request, stop after reporting the verified stopping point and the next action.
