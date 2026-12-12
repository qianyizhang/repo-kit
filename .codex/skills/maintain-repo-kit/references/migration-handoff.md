# Consumer migration handoff

Maintainers only. Consumer propagation is a separately authorized operation;
this runbook prepares an attributable update and preserves consumer authority.

## Before the next release or update

1. Re-run `survey.py` and compare every consumer with its recorded `_commit`.
2. Follow the [wheel rollout](../../../../docs/wheel-rollout.md) for the selected
   consumer. Reconcile local script changes and migrate all callers, including
   imports, in the same change as the Copier update that retires the scripts.
   Wheel-only adoption leaves Copier bindings and agent layout alone.
3. Reconcile instruction ownership before the update: merge the local policy from
   `CLAUDE.md` and any independent `AGENTS.md` rules into `AGENTS.md`. Replace
   `CLAUDE.md` with the template's discovery pointer and commit this reviewed local
   migration. The new template seeds `AGENTS.md` and manages the Claude pointer;
   it does not infer which old instructions to keep. After updating, reconcile
   authority/authoring targets in the consumer's configuration and navigation.
4. Reconcile the 2026-10-14 skill delivery change: shared skills come from the
   separate user installation. Preserve consumer-specific skills and edits before
   Copier retires old generic copies. Governance seeds remain consumer-owned.
5. Classify existing consumer edits as portable evidence, local binding, or
   obsolete before Copier can replace a formerly seeded core. Before Python
   guidance leaves the template, preserve local additions to `docs/rules/python.md`
   in their repo-owned rules and remove stale navigation links.
6. Reconcile the new coordination paths into consumer-owned configuration and
   navigation: allow advisory Campaigns under `records/campaigns/` and handoffs
   or claim ledgers under `records/reports/`; add local routes only when useful.
   Do not add a dedicated class, status machine, or required Campaign record.
7. Exercise copy and update from representative recorded baselines in temporary
   repositories, then run repo-kit and consumer checks.
8. Propose the checkpoint/tag and each consumer update separately. Propagation,
   tagging, and pushing remain approval-gated.
