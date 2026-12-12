---
description: Portable doctrine for scoped authority, core models, toolchain layout, and governance propagation.
scope: repo governance rules
status: stable
last_update: 2026-12-12
document_class: coordination
---

# Governance rules

This file contains portable governance doctrine. Project identity, invariants,
commands, architecture, vocabulary, and core-model instances remain repository
bindings.

## Doctrine and bindings

- **Doctrine** is a practice that transfers across repositories of this shape.
  It lives once under `docs/rules/`.
- **Binding** is what is true of one repository. Its entry point is `AGENTS.md`,
  which links to lower owning contracts, schemas, ADRs, glossaries, and code.
- Project-agnostic refinements are promoted to the kit. Repository facts stay in
  their owning binding. Copying either into the other creates drift.

## Scoped authority and core models

One meaning lives once, at the lowest level that fully owns it:

- executable behavior belongs in code, tests, schemas, or configuration;
- a cross-shard contract belongs in its owning contract, schema, or API;
- an ADR owns the durable reason for a significant trade-off. Link a standalone
  ADR from the current contract or guide it informs. Keep that rationale current
  using `domain-modeling` and the repository's decision and retention rules;
- the glossary owns canonical domain terms;
- a core model owns the few relationships that govern several contracts or
  decisions.

Authority is scoped by concern, not by one global file ranking. When sources
appear to conflict, identify the concern and abstraction level, then repair the
stale source.

Code establishes implemented behavior; an accepted contract or invariant
establishes required behavior. A disagreement can be an implementation defect:
do not silently amend the requirement to match the code. Identified source
artifacts and frozen manifests own recorded observations within their provenance
and conditions; summaries and generated reports do not replace that evidence.

A repository states its core model in `AGENTS.md` or `docs/models.md`. Use
[core-model guidance](core-models.md)
for durable model shapes and update mechanics. A core-model change requires an
explicit before/after model, evidence, affected authorities, and a decision lock;
it must not arrive as an unnoticed feature side effect.

`docs/index.md` is a thin navigator and the human-facing flow map. It routes
authority areas without copying their contents or enumerating operating records.
Documentation classes and lifecycle belong to `docs/rules/doc.md`.

Diagrams, generated views, explainers, and interactive artifacts are
projections. Convenience does not make them authoritative. The glossary owns
domain language; `docs/rules/authoring.md` owns portable prose guidance.

## Campaigns

A Campaign is an optional, bounded coordination record for a durable,
multi-session destination whose uncertainty or learning cannot be represented
honestly as one precise work item. During the pilot it is advisory: use one
page under `records/campaigns/`, not a new tracker or authority layer.

- The Campaign holds the destination, known uncertainty, current frontier, and
  links to work, evidence, learning, and decisions.
- Work items own precise decision, research, and build work plus implementation
  state.
- Core models, ADRs, SSOTs, and executable contracts own durable outcomes.

Do not create a Campaign for a self-contained task, use it as a duplicate store
or immortal backlog, or leave settled meaning inside it. Close it by promoting
durable outcomes to their owners. `docs/rules/doc.md` defines the minimal record
shape.

## Agent toolchains and symlinks

Toolchains share agent assets by symlink, not copy:

```text
AGENTS.md                 # repository binding and agent entry point
CLAUDE.md                 # discovery pointer to AGENTS.md
.codex/                   # canonical shared agent assets
  ├── agents/
  └── skills/
.agents   ->  .codex
.claude/
  ├── settings.json
  └── skills  ->  ../.codex/skills
```

- `.codex/` holds the real assets. `.agents` and `.claude/skills` are relative
  symlinks into it; never maintain per-toolchain copies.
- Resolve a symlink before deletion or bulk file operations near it.
- `[tool.doc_governance.symlinks]` declares the expected map.
  `repo-kit bootstrap` creates or repairs links and fails closed when a
  real directory occupies a link path.

## Mechanical enforcement

The pinned repo-kit wheel reads repository-owned bindings from `pyproject.toml`. Run commands from the repository root.

- `repo-kit check docs` checks frontmatter classes and locations, deprecated
  status, links and repository paths, index routes, skill invocation metadata,
  work-item identity and lifecycle, and the symlink map.
  Inline Markdown links use document-relative or repository-root paths. Local
  destinations must resolve inside the repository, including through symlinks.
  The checker verifies ATX heading fragments and explicit HTML anchors in
  Markdown and skips top-level fenced examples. External URLs are outside this check.
- `repo-kit check authoring` reports profile-scoped terminology and prose
  findings. It never edits text or becomes another vocabulary authority.
- `repo-kit check sizes` reports advisory size findings for changed files.
- Import contracts enforce architecture; Ruff enforces the shared style
  baseline plus repository exceptions.

Stable structural invariants belong in deterministic checks. Repository-specific
language and enforcement policy stay in configuration. Semantic contradictions
and stale meaning require evidence-based review rather than another heuristic
gate.

### File size warnings

Run `repo-kit check sizes` with the repository's Python (3.12 or
later). It compares tracked working files, including staged additions, with
`HEAD`. In PR checks, pass `--base <target-ref>` and fetch enough Git history
to find the common ancestor. Keep this command separate from required checks;
warnings do not change its exit status. A missing baseline reports a skip.

Defaults are 200 lines or 1,500 whitespace-separated words for docs, and 1,000
lines for source code. Lines include blanks and comments. A count warns only
when it increases and the new count exceeds the cap. An oversized file that
stays the same size or shrinks does not warn. Use the finding to decide whether
to cut duplication or split at a clear boundary.

The check skips common generated and vendor directories, files marked
`linguist-generated` or `linguist-vendored` in `.gitattributes`, and Markdown
with the `generated` or `source` document class. Use `[tool.file_size_check]`
in `pyproject.toml` for local exclusions (`exclude_globs`) or cap overrides
(`doc_lines`, `doc_words`, `code_lines`). Existing repositories can run the
command with built-in defaults without changing their configuration.

## Context hygiene

- Continue in the current context while it remains useful. A work-item boundary
  or ordinary tool call does not require a fresh session.
- Write a durable handoff when work transfers to another session or agent, or
  when a cutoff or degraded context threatens continuity. Read owning records
  when resuming and recheck facts that may have changed.
- Parallel writers use one claim ledger and one owner per surface. A single
  writer needs a handoff only when continuity requires it.
- Size reads for the question: select fields, file ranges, or aggregate results
  before returning large records. Budget the combined response when batching
  tools. If output is truncated, retrieve the missing relevant section rather
  than repeating the same broad dump; retain its source location for follow-up.

## Kit propagation

Copier delivers rules and seeds from `template/`. A separate versioned wheel delivers checks and bootstrap. External ideas and downstream corrections
enter as candidates; only explicit promotion changes that product. A consumer's
recorded Copier `_commit` is its reconciliation baseline. Tags are preferred
stable checkpoints and release events, not the sole transfer authority.

Copier ownership is path-based, within the paths delivered by `template/`:

- delivered paths absent from `_skip_if_exists` are kit-managed, including portable
  rules; Copier merges template changes against the recorded baseline, so
  local edits and conflicts need review;
- paths listed in `_skip_if_exists` are seeded once and then repository-owned,
  including local bindings;
- the exact `_skip_if_exists` list declares the consumer-owned exceptions;
  unrelated consumer paths remain outside kit ownership.

Recreate portable corrections in the owner of the rule or executable check. Never copy
one consumer's vocabulary, paths, source identity, verification commands, or
dirty working tree into another consumer. After selecting a new kit revision,
reconcile seeded bindings deliberately and validate the managed result in each
consumer.
