# Roll out the repo-kit wheel

A repository can adopt one command without adopting the governance template. The `med-assets` pilot adopted the advisory size check only. Its asset verification, documentation rules and agent layout stay local.

## First pilot · 12 December 2026

- **Source** · Repo-kit `54cb94f54f6c5ccd586c6b5c5fae90d76eac9508`, version `0.1.0`. The [release record](wheel-releases.toml) holds the reviewed SHA-256 and consumer adoption commits.
- **Consumer** · Local med-assets commit `4a40d816cc13ddf1c37d8985b04118db9f46c740` on `codex/ultrasound-bmode-campaign`. The five-file change passed fresh locked installation and CI in a disposable LFS-pointer clone. The same patch passed `make size-check BASE=HEAD^` and `make ci` on the final commit. An unavailable ref produced a nonblocking diagnostic.
- **Limits** · Local verification only. No publication, hosted CI or exhaustive asset-byte check. The pilot has no Copier baseline.

## Check local wheel adoption

From the repo-kit root run `python3.12 .codex/skills/maintain-repo-kit/scripts/survey.py`. The wheel table covers sibling checkouts with root or isolated uv projects. Use `--consumer-parent PATH` for a different directory. Copier history is surveyed separately.

- **Current** · The exact pin, tracked wheel, reviewed SHA-256, lock path and hash, and local installed version agree with the latest adopted release. The survey reads Unix `.venv` metadata and checks for the CLI file. It never runs consumer code or installs packages.
- **Outdated** · An older recorded wheel still agrees with its own hash, lock and installation. This is advisory. An unreleased source version does not change the comparison.
- **Incomplete** · Missing or conflicting evidence returns a nonzero exit. Inspect the affected row before updating. Only checkouts present under the selected parent are in scope.
- **Lifecycle** · The wheel table skips stalled, deprecated and archived rows from the sibling project index README. Unlisted projects remain visible, including the med-assets pilot. Inventory alone gives no permission to update a consumer.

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
5. Commit the wheel, settings, lock, callers and local guidance together. Record the tested commit and remaining limits. After adoption update `adoptions` in the [release record](wheel-releases.toml). On the first adoption of a version, add its digest to `sha256` and advance `current`. Keep older hashes for comparisons. Stop on unresolved changes or failed gates. Advance only to an authorized repository. For rollback, restore the previous dependency, lock, callers and governance files together from the parent, resync and repeat the gates.

## Repositories without a Python development environment

Keep the application install independent. For optional checks use `tools/repo-kit/pyproject.toml` and a matching `tools/repo-kit/uv.lock`. Set the wheel source to `../vendor/repo_kit-0.1.0-py3-none-any.whl` relative to that project. With Python 3.12+ and uv available, run from the repository root.

```sh
uv run --offline --locked --project tools/repo-kit repo-kit check sizes
```

Use `uv lock --project tools/repo-kit` when upgrading. Keep the isolated environment untracked. For an existing required gate such as med-track's document check, keep the owning Make target and run the wheel through the same locked environment.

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

## Active repositories · 12 December 2026

Use the project index's user-confirmed lifecycle labels when choosing consumers. A Copier baseline only records delivery history. The user reactivated med-track for this rollout. Repo-kit itself runs the CLI from source with `python3.12 -m repo_kit`.

| Repository | Local integration |
| --- | --- |
| med-assets | `make size-check` alongside existing asset and document checks |
| project-index | Optional isolated size check. Link verification still uses Python directly. |
| med-track | Copier migration. `make ci-check` and `make docs-advisory` use the isolated tool. Preserve local Claude discovery and Ruff configuration. |
| qi | Copier migration. Keep local skills, Python guidance, experiment retention and the portable checkout test. |
| game | `uv run --locked repo-kit check sizes` in the existing development group |
| tb3 | `make size-check` in the development group. Pin the wheel digest in `configs/artifact-policy.json` as well as the lock. |
| thoughts | Optional isolated size check, independent of résumé builds. |
| astro-blog | Optional isolated size check, independent of publishing. |
| Saul | `make size-check` uses the isolated tool. Keep its virtual environment outside app checks. |

All nine local consumers use the same wheel and locked hash. Each installed command reported the expected warning for a staged 1,001-line Python fixture and a nonblocking notice for an unavailable Git ref. The two Copier migrations use `v0.10.3-142-g54cb94f`. Before updating them again, preserve Qi’s local discovery layout, Ruff configuration and evidence rules, and med-track’s Claude and Ruff bindings. The recorded source must be reachable from the checkout performing the update.

Skip stalled drug-discovery and drug-safety and deprecated biomed-concepts and chronical-management. Revisit a repository only after a lifecycle or scope change.
