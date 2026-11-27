# Software design

“Simple is better than complex.” Prefer plain functions, data and explicit control flow. [The Zen of Python (PEP 20)](https://peps.python.org/pep-0020/)

- **Domain-driven design** · Shared domain language, distinct identities and explicit invariants.
- **Single source of truth** · One owner per rule, schema, configuration and state. Derive shared contracts from that source.
- **Deep modules** · Small, stable interfaces. High cohesion, low coupling, acyclic dependencies and thin adapters. Use the deletion test and favor locality of change.
- **Boundaries and lifecycles** · Validate at entry. Model coexisting lifetimes and separate timeout budgets explicitly. Assign ownership for state, cancellation, retry and recovery.
- **Enforceable architecture** · Supported runtimes, strict typing, linting and formatting. Enforce settled rules with dependency checks, contract tests and CI.

## Refactoring

Start from the design you’d choose on day one with today’s real requirements and constraints.

- **Canonical implementation** · Migrate callers and docs in the same slice. Delete superseded implementations and aliases. Keep compatibility required by supported callers or contracts.
- **Incremental migration** · Baseline behavior and verify each slice through normal entry points. Preserve supported behavior, existing data and external contracts.

Skills · `domain-modeling`, `codebase-design`, `simplify-repository`.
