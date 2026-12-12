# Install and verify user bundles

Run from a repo-kit checkout. With the installed wheel, use `repo-kit status --kit PATH` and the same option for diff and sync. The checkout supplies the bundles. The original `scripts/installation.py` command remains available there.

Use one local commit for personal instructions and shared skills. Review the diff before syncing.

```sh
python3.12 -m repo_kit diff
python3.12 -m repo_kit sync
python3.12 -m repo_kit status
```

- **Selection** · Defaults to both bundles at local `HEAD`. Use `--revision REF` for a reviewed commit, or `--bundle instructions` or `--bundle skills` to select one. Keep the same options across commands.
- **Destinations** · Use `--codex-home PATH` for instructions and `--installed-root PATH` for skills to target another profile.
- **Preview** · `diff` is read-only. Differences alone give exit 0. Sync checks ownership before writing.
- **Sync** · A combined sync checks both bundles first. A detected conflict blocks both. Writes then run in order, instructions first. An interruption, concurrent edit or I/O error can leave a partial update. Check `status` before retrying.
- **Recovery** · Follow [instruction recovery](user-instructions.md#recovery) or [skill recovery](skill-suite.md#recovery). For interrupted skill replacement, use `sync --bundle skills` with the same revision and destination before retrying both.
- **Working tree** · The individual `scripts/user_instructions.py` and `scripts/skills.py` commands still read working files unless given `--revision`. Sync records HEAD only for an exact bundle match.

## Status

| Result | Meaning |
| --- | --- |
| `CURRENT` | Installed content and receipt match. Exit 0 when all selected bundles are current. |
| `OUTDATED` | Content or receipt differs, including a missing receipt or pending instruction update. Exit 1. |
| `ERROR` | Verification is blocked, including when a skill recovery marker is present. Exit 1. |

## Identity and provenance

| Bundle | Default destination | Receipt |
| --- | --- | --- |
| [Instructions](user-instructions.md) | `$CODEX_HOME` or `~/.codex` | `.repo-kit-user-instructions.json` |
| [Skills](skill-suite.md) | `~/.agents/skills` with parent discovery symlinks resolved | `.repo-kit-skills.json` |

- **Integrity** · File hashes and the skill lock digest govern the verdict. Matching content can be current across different commits.
- **Provenance** · `sourceRevision` records the repo-kit commit. Skills also record the external `upstreamRevision`. Legacy and uncommitted sources can report unknown provenance.
- **Host acceptance** · A fresh chat or a restarted host loads the new content when the host caches installations.
