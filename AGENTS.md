# Repo-kit

Use `$CODEX_HOME/AGENTS.md` (default `~/.codex/AGENTS.md`) and its practice guides
when present; local contracts and checks below still apply.

- Personal defaults: follow [instruction maintenance](docs/user-instructions.md).
- Shared skills: follow [skill maintenance](docs/skill-suite.md).
- Python CLI and checks: `repo_kit/` owns executable behavior. Follow [wheel rollout](docs/wheel-rollout.md).
- Governance delivery: `template/` and `copier.yml` own managed files and seeds.
- Workbench: follow [plugin instructions](plugins/repo-workbench/README.md).

Use `maintain-repo-kit` for topology, promotion, upstream review or consumer updates.
Promote only reviewed clean source; retain provenance and consumer-specific rules.
Promotion, merges, rebases, deletion, worktree removal, tags, pushes and consumer
updates require authorization for that action. Reuse authorization already given.

For ownership changes, read [the model](docs/models.md).
Before closing, use `finish-work` and run the applicable
[checks](README.md#verify-repo-kit).
