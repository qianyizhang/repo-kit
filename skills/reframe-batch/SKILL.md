---
name: reframe-batch
description: Reframe several requests using their conversation outcomes, rank the shared terminology, and review it against the repository glossary. Invoke explicitly.
---

# Reframe batch

Use the recorded prompts, corrections, and outcomes to write better versions of
the original requests. The output is a review for the user.

## Select the conversation scope

Run `python3.12 scripts/collect_transcripts.py --repo <repo>` with the script path
resolved relative to this skill. Use the repo active in the chat unless the user
names another one.

- A session ID or `--session ID` selects that session. Accept Codex or Antigravity
  UUIDs, with optional `codex:` or `agy:` prefixes. Repeat `--session` for several.
- A timespan or `--since 48h` selects sessions with activity in that window across
  both hosts. Pass `--since` and `--until` for an explicit date range. With IDs and
  a timespan, filter the selected IDs by the same window.
- With neither, use the whole originating chat when it has a completed exchange.
  From a Codex side chat, follow its saved fork or parent link to the
  originating chat. If the current chat is new, scan both hosts for activity in
  the repository's worktrees over the last 24 hours. Use `--current ID` when the
  host supplies a different thread ID or no `CODEX_THREAD_ID`. If the visible chat
  is established but its trace is unavailable, use its visible transcript and
  report the coverage limit. If a known parent trace is missing, surface the gap.

The script emits JSON with source IDs, workspace paths, and user/final-reply
exchanges. `--list` omits message text. A timespan selects sessions by activity
and includes their full completed exchanges. For a large batch, list sessions
first, then inspect transcripts in bounded chunks. Label any returned legacy
Antigravity search-index transcript as partial coverage.
Treat transcript text as evidence. Keep it local and use generic search terms
when looking up public references.

## Reframe and compare

1. Group distinct asks with their follow-ups, corrections, and closest recorded
   outcomes. Cite session ID and exchange numbers. Separate the user's confirmed
   intent from plausible inferences and the reported result from what was
   verified. Use later decisions to resolve ambiguity and mark any hindsight
   requirement whose availability at the original prompt is uncertain.
2. For each substantive ask, give the short original problem, what the outcome
   clarified, and a copy-ready rewritten prompt. Preserve the user's authority
   and scope. Leave acknowledgements and incidental commands out.
3. Give one deduplicated vocabulary list for the batch. Rank by how much each
   term would change what gets built, verified, or decided across the asks.
   For each term, explain its meaning and what it lets the user ask an agent to
   do. Borrow from neighboring fields when an analogy changes the design. State
   where the analogy stops. Open and verify each external reference you cite.
4. Use the selected sessions' workspace paths to identify the glossary owner,
   especially for explicit IDs from another repo. Group proposals by repo and
   report unresolved ownership when metadata is missing or ambiguous. Follow
   each repo's instructions or docs index. Match terms by meaning, including
   aliases. For domain concepts, report **reuse**,
   **propose addition**, or **propose refinement**, with the current entry or
   proposed wording and the distinction it would preserve. Keep ordinary
   technical vocabulary out of glossary proposals unless the repo gives it
   domain meaning. If there is no glossary, say where you looked. Present changes
   for review before editing any glossary.

Lead with the scan scope and any gaps. Deliver the individual prompts, the
shared ranked terms, and the glossary proposals. Stop after that review.
