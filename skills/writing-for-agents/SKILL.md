---
name: writing-for-agents
description: Write or review skills, AGENTS.md, CLAUDE.md and agent instructions in linked guides. Use for routing, completion criteria and pruning conflicting guidance.
---

# Writing for agents

Start with a decision the agent needs to make. Name what should change in a
real task and what must stay the same. For a small edit, use the relevant
section below. Keep the answer or edit proportional to the request.

## Who owns the rule?

Trace the current entry point to its owner and check the affected callers.
Keep executable constraints in code, config or tests. Put local meaning and
exceptions in the repository, shared judgment in a guide and procedures in a
skill. Keep always-loaded instructions short. Link to the owner when several
readers need the same rule.

## When should it apply?

Write the condition beside the action. Use familiar words from real requests.
Give each distinct case a trigger and destination. Check a nearby task that
should take a different path. Narrow an overbroad trigger before adding more
exceptions. Consider what the host actually makes discoverable.

Keep common steps inline. Move branch-specific detail behind a precise link
and keep each exception with the rule it qualifies. For a large guide or
manifest, inspect headings or keys first. Read the relevant sections or fields,
including exceptions. Retrieve missing ranges after clipping and reuse unchanged
context.

## What should the agent do?

State the action and its object in plain language. Prefer an observable
requirement such as “check every changed caller” over a stronger adjective.
Keep explicit prohibitions where they protect a boundary. Say how to proceed
when the boundary applies. Preserve authorization, recovery paths and local
constraints when shortening a procedure.

## How will the agent know it's done?

End each substantive step with an observable result. Name the evidence,
what counts as failure and when to stop or ask. Leave routine implementation
choices open. For example, a handoff is ready when the next agent can identify
the accepted decision, remaining work and first verification step.

For a consequential change, replay a recorded failure when available. Check
the proposed wording against three cases:

- A matching request gets the intended action.
- A nearby request leaves the rule inactive.
- A competing constraint or exception still takes effect.

Compare against the prior behavior. For example, check a failed release gate,
a clean delivery and a successful build with an unresolved product limitation.
Distinguish a wording review from a live trial. Report untested cases and
avoid claiming reliability from a single run.

## What can be removed?

Cut stale guidance, duplicate meanings, synonyms and instructions that add
nothing to observed behavior. Keep rationale that a quick lookup cannot
recover. Before removing a passage, check its readers, preserve unique
conditions and repair links. Verify a disputed simplification on the same
task with and without the text.

## Skill invocation

When choosing discovery, manual invocation or a router, consult
[skill mechanics](SKILL-MECHANICS.md) for the trade-offs. Its frontmatter
instructions describe Claude. Apply the target host and repository rules:

- **Codex** keeps `name` and `description` in `SKILL.md`. For explicit-only
  use, set `policy.allow_implicit_invocation: false` in `agents/openai.yaml`.
- **Claude** uses `disable-model-invocation: true` in `SKILL.md` for explicit-only use.
- **Repo-kit** checks both settings agree for repository skills covered by
  its document validator. Set both for explicit-only use there. Shared skills
  follow their declared host selection and may target Codex alone.

Check the applicable metadata validator and, when changing discovery, test
explicit and implicit requests in a fresh host. File integrity alone cannot
establish runtime behavior.
