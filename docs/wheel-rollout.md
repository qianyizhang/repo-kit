# Roll out the repo-kit wheel

A repository can adopt one command without adopting the governance template. The `med-assets` pilot adopted the advisory size check only. Its asset verification, documentation rules and agent layout stay local. **Awaiting review before the next consumer.**

## First pilot · 12 December 2026

- **Source** · Repo-kit `54cb94f54f6c5ccd586c6b5c5fae90d76eac9508`, version `0.1.0`. Wheel SHA-256 `dcadc3b488ada3bc5c056e4b5d5d56398e9d3cca6a4151be08e89559a144fbbe`.
- **Consumer** · Local med-assets commit `4a40d816cc13ddf1c37d8985b04118db9f46c740` on `codex/ultrasound-bmode-campaign`. The five-file change passed fresh locked installation and CI in a disposable LFS-pointer clone. The same patch passed `make size-check BASE=HEAD^` and `make ci` on the final commit. An unavailable ref produced a nonblocking diagnostic.
- **Limits** · Local verification only. No publication, hosted CI or exhaustive asset-byte check. The pilot has no Copier baseline.

## Release and adoption

1. In repo-kit, bump the version in [pyproject.toml](../pyproject.toml) for changed package bytes. Run [the package and Copier gates](../README.md#verify-repo-kit) against the candidate index. Build once from the reviewed clean commit with Python 3.12 and uv 0.11.8 using `make wheel`. Record the commit and SHA-256. Never replace an adopted version with different bytes.
2. For one authorized consumer, read its local rules, inspect current changes and establish its baseline. Copy the exact wheel from `.artifacts/repo-kit-wheels/` to `tools/vendor/` as a regular tracked file. Keep the source commit in its adoption record. Use a relative path so a clean checkout needs no adjacent repo, registry credentials or editable install.
3. Merge the following entries into the existing development dependency group and sources. Preserve the project's environment conventions, including CI extras. Regenerate `uv.lock` with `uv lock`. Verify the wheel path and SHA-256 in the lock and review other changes.

```toml
[dependency-groups]
dev = ["repo-kit==0.1.0"]

[tool.uv.sources]
repo-kit = { path = "tools/vendor/repo_kit-0.1.0-py3-none-any.whl" }
```

4. Use `uv sync --locked` with the consumer's options. Check `uv run --offline --no-sync repo-kit --version` and run the adopted commands from the project root. Verify a negative case and the consumer's normal gates. Compare any failure with the untouched revision.
5. Commit the wheel, settings, lock, callers and local guidance together. Record the tested commit and remaining limits. Stop on unresolved changes or failed gates. Advance only to an authorized repository. For rollback, restore the previous dependency, lock, callers and governance files together from the parent, resync and repeat the gates.

## Existing Copier consumers

Compare against the recorded Copier baseline with [the survey](../.codex/skills/maintain-repo-kit/SKILL.md). It covers local source paths and exact origin URLs. Wheel-only consumers have no Copier baseline. Preserve local deltas and follow the [migration handoff](../.codex/skills/maintain-repo-kit/references/migration-handoff.md) before changing template revisions.

Copier updates retire the four old scripts. In the same change migrate every use in Makefiles, CI, hooks, docs and tests. Check scripts loaded by file path as well as imports. Confirm the wheel is installed in the environment used by each hook. Keep local configuration and fixtures. Do not copy a second implementation back into the repository.

| Old entry point | Wheel command | Python module under `repo_kit.governance` |
| --- | --- | --- |
| `scripts/check_docs.py` | `repo-kit check docs [files...]` | `documents` for checks and `config` for bindings |
| `scripts/bootstrap_agents.py` | `repo-kit bootstrap [--check]` | `bootstrap` |
| `scripts/check_authoring.py` | `repo-kit check authoring [--json]` | `authoring` |
| `scripts/check_file_sizes.py` | `repo-kit check sizes [--base REF]` | `file_sizes` |

Keep the document gate and link-layout checks required where already enforced. Keep size warnings advisory. Pin the package independently of the Copier revision. Further wheel upgrades need a new version and lock digest. Only update Copier when rules or seeds change.

## Proposed order after pilot review

This inventory is a planning snapshot from 12 December 2026. Recheck each repository before acting.

| Repo | Migration focus and acceptance |
| --- | --- |
| biomed-concepts | Simplest existing Makefile caller. Preserve local policy and skills. Exercise docs, bootstrap, authoring and the full check target. |
| chronical-management | Update the pre-commit command and replace file-based imports in `tests/test_check_docs.py`. Exercise the hook and fixtures. |
| drug-safety | Preserve the dev extra and frozen CI setup. Migrate `tests/test_doc_governance.py` and exercise policy and class cases. |
| drug-discovery | Reconcile active changes and the older baseline first. Preserve local transcript checks and Python runner. |
| qi | Preserve local skill changes. Keep clean-checkout validation through `scripts/check_checkout_docs.py` and its tests using the packaged document API. |
| med-track | Reconcile the remote-source baseline, local Claude and Ruff changes and active edits. Preserve private boundaries. Test with synthetic fixtures. |
