---
name: simplify-repository
description: Assess code, docs, dependencies and assets for pruning, deduplication or refactoring. Propose dropping costly backward compatibility when recent changes supersede old features or assets.
---

# Simplify repository

Prefer subtraction and direct data flow. Keep an abstraction or duplicate when it
simplifies the calling code. **No justified change** is a valid result.

## Bound the cleanup

Identify the requested scope, owned changes and accepted behavior. Reuse current
session context and applicable check results. Inspect fresh worktree/staging state
and relevant repository instructions; follow entry points, scripts, CI and history
only as the affected paths require. Preserve unrelated work and staging.

Establish the contracts consumers rely on: interfaces, published content/URLs,
persisted data, compatibility, accessibility, security and provenance. A cleanup
request preserves these obligations. Resolve discoverable facts locally; ask only
about consequential choices or authority that remains unresolved.

## Choose an evidenced simplification

For each candidate, establish the concrete burden, affected consumers, smallest
useful change and verification. A small change needs no separate candidate list;
keep broader triage in the conversation or temporary workspace.

Before removal, trace actual use: imports/callers, dynamic discovery, configuration,
build/deployment, documentation links and external consumption. An empty search
or recovery from Git alone does not establish that removal is safe.

- **Code and dependencies:** check scripts, plugins and runtime/build use. Keep
  manifests and lockfiles consistent; preserve genuine test seams and domain rules.
- **Generated assets and evidence** · Separate active evidence, unresolved
  defects and replay inputs from supporting review copies. Preserve unique
  measurements and limits. Follow the active artifact and PR guidance.
- **Documents:** retain unique decisions, rationale, caveats and operating steps.
  Consolidate rules into their owner; leave readily discoverable configuration
  facts with executable configuration. Preserve licenses and attribution.

## Audit tracked assets when they drive the cost

- Start from a named revision and the tracked inventory. Separate ordinary Git
  files, hydrated LFS bytes and ignored local builds. Count repeated paths for
  checkout size and distinct object IDs for unique payloads. Untracking files
  leaves history and remote storage intact.
- Group by current use. Trace the largest groups and anything with dedicated
  readers back to a task. Check package globs, validation lists, release
  manifests, published downloads and indirect lookups. A listing or original
  checksum alone does not justify keeping a file in the checkout.
- Try the cheapest lasting option first. Retire spent outputs. Reuse a canonical
  input or existing recipe before adding a generator. Weigh the new code,
  dependencies and replay cost against the bytes saved. Archive cold inputs
  only when a continuing obligation needs them.
- Report each material group's scope, savings, remaining consumer, proposed
  action and required proof. Separate immediate cuts from compatibility
  decisions. Keep raw inventories temporary unless a reader needs them.

## Name the outcome

Default to **retire and delete from the current tree**. Propose both in audits.
When authorized, migrate remaining readers and remove the obsolete implementation,
assets and supporting files in the same change. Rely on Git history for committed
content once you confirm it contains what recovery needs.

A Git LFS pointer alone cannot restore the payload. If the archive or replay
claim cannot be demonstrated, keep the required original and continue with
independent cuts.

- **Retire** ends support for a feature, revision or interface. Name the replacement
  or the capability that goes away.
- **Archive** moves material out of routine use. Identify the recovery location
  and verify a restore before removing the working copy.
- **Compact** reduces storage or maintenance while preserving supported use.
  State what shrinks and how to check equivalence.
- **Delete** removes a copy. Specify which copy and what, if anything, survives.
  Delete disposable rebuilds directly when authorized and reproducible.

## Look for backward compatibility worth dropping

Even during routine simplification, check what recent changes supersede within
scope. Follow the replacement back to old features, asset revisions, shims,
formats and routes. Distinguish live obligations from tests, listings or build
steps that exist solely to keep the old path alive.

Propose worthwhile breaks separately from safe cleanup. Rank them by the
maintenance or storage saved after migration. Name the replacement, who would
lose what, and the smallest migration and check that would allow a clean cut.
Flag unknown external use.

When the last task retires, remove its assets and the code maintained only for
them together. Check viewers, adapters, aliases, validations, tests, policy
exemptions and documentation. Preserve shared helpers and regression coverage
for behavior that survives. A historical comparison can stay readable at its
original revision without making the current product run its old format.

## Change and prove

Work in coherent, verifiable slices. Migrate callers to the retained owner, verify
that path, then remove obsolete internal code. An audit alone authorizes no
removals. Changing exported compatibility or breaking an accepted contract needs
explicit authorization. Keep unrelated fixes, upgrades and formatting separate.

Judge a refactor by total interface cost and knowledge pushed onto callers, not
its shorter implementation. For substantial boundary changes, compare a direct
solution with a meaningfully different design; straightforward removal needs no
design exercise. Defer a speculative change whose benefit cannot be established.

Use existing behavioral checks, establishing characterization before structural
changes where coverage is missing. Preserve behavior-protecting tests; replace
construction-coupled assertions only with equivalent contract coverage. Verify
affected failure paths and consumers, not just a successful build. For generators,
start without the old output and compare the result at the required fidelity.
For on-demand inputs, check both the checkout without those files and the
restored consumer. Test missing inputs and conflicting local edits. Confirm packaging
cannot silently omit required files and issued downloads still resolve.

## Close and stop

Use `finish-work` for final review, required gates and authorized commits, reusing
this scope and evidence. If unavailable, review the final diff and run focused
checks plus required repository gates; report blockers and unverified boundaries.

Stop when the requested scope is covered or remaining candidates need new evidence
or authority. Report what became simpler, supporting checks and retained concerns.
Measure only the claimed benefit: file counts are not runtime or Git-history size.
Routine cleanup needs no permanent report or ledger.

[Sources and optional rationale](references/principles.md) retain attribution;
they add no mandatory workflow.
