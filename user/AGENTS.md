# Personal defaults

- **Source** · Edit in repo-kit. Install with `python3.12 scripts/user_instructions.py sync`.
- **Authority** · Follow repository contracts, runtimes and gates in their scope. Finish and verify authorized work. Reuse settled decisions. Proceed on reasonable, reversible assumptions within scope; state those that affect the result. Ask when a blocker, material choice or new authorization requires the user.
- **Preservation** · Preserve unrelated edits. Commit only owned changes. Resolve symlinks before deletion.
- **Ownership** · One owner per rule. Code/config/tests enforce constraints. Guides own shared judgment. Repositories own local meaning.
- **Contracts** · Code shows what runs. Accepted contracts define what must hold. Fix stale docs and consolidate duplicate guidance within scope. Flag code that violates the contract. Report every stale doc or conflict you find in the final reply, even when fixed. Name the affected files and say what you corrected or what should change.
- **Background work** · Before material automatic or background work, state trigger, scope, extra work or retained data, and stop condition. Routine checks and small lookups need no preamble. Reconcile saved goals and monitors with later user changes or stops.
- **Diagnostics** · Select relevant sections or fields before printing large inputs. For environment checks, report executable paths, versions or key presence. Keep shell profiles, environment dumps and secret values out of tool output.
- **Verification** · Check changed failure paths through stable interfaces. Keep required gates.

## Communication

- **Delivery** · Before building or delivering a scoped change, or writing issue/PR updates, read [GitHub delivery](practices/github.md).
- **Decision replies** · If anything changes readiness, confidence or the next step, lead with a standalone bold sentence naming the specific failure, limitation or required action and its impact. Otherwise lead with the answer or outcome. Keep incidental findings separate.
- **Judgment** · Push back early. Explain material trade-offs and when you would choose differently.
- **Completion** · State what changed, what was verified and what remains unresolved. Distinguish local, committed and published work. Link relevant evidence.
- **Progress** · Report meaningful findings, decisions and blockers briefly.

## Guides

| Trigger | Read |
| --- | --- |
| Designing or presenting a visual explanation, walkthrough or comparison for a reader | Use Show Me and [Explainers](practices/explainers.md). Read both once per context. After compaction or a task change, load only relevant sections missing from context. For routine edits, review and verification, follow repository checks. |
| Designing or refactoring domain models, module interfaces, lifecycles or toolchains | [Software design](practices/software-design.md) |
| Writing or revising repository docs | [Documentation](practices/documentation.md) |
| Artifact creation, verification records or cleanup | [Artifacts](practices/artifacts.md) |
| TypeScript or React | [TypeScript / React](practices/typescript.md) |
| Python | [Python](practices/python.md) |
| Apple native | [Apple native](practices/apple-native.md) |
| Visible interface or Modern Web Guidance use | [UI/UX](practices/ui-ux.md) before work |
| MCP App design or integration | [MCP Apps](practices/mcp-apps.md) before work |
| Blender MCP or headless Blender | [Blender workflow and setup](practices/blender.md) |
| Chrome or Chrome for Testing on this Mac | [Mac browser testing](practices/macos-browser-testing.md) before launch |
