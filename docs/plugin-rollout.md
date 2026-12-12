# Roll out a local Codex plugin

Work on **one plugin per rollout**. Workbench and Example share build inputs but ship separately. The shared runtime needs no separate user installation. Use the user-wide local marketplace for routine use. [Repository-scoped Workbench](../plugins/repo-workbench/README.md#repository-scoped) has separate activation criteria.

A version label alone cannot identify running code. Two Workbench 0.5.1 builds had different server and UI fingerprints. Record the commit, plugin version, build ID, archive SHA-256 and last successful check together. A matching cache can coexist with an older running server.

## Run the command

Use `repo-kit plugin` from the installed wheel (0.1.2 or later) in any directory. From the repo-kit checkout, substitute `python3.12 -m repo_kit plugin` in the examples and printed recovery command. The wheel includes the rollout code. Build the plugin archives separately.

`status` and `verify` need only Python. `install` and `rollback` also use npm and the Codex CLI on PATH.

## Prepare one candidate

1. Use a clean reviewed commit. For a new release, advance the plugin and npm versions together, including the npm-generated lockfile. Keep both previous and new archives. Never replace a published version. An existing same-version local repair must identify both builds.
2. Use the pinned [Node](../.nvmrc) and [npm](../plugins/mcp-app-runtime/package.json) with Python 3.12 and the Codex CLI for the target profile. Confirm [fresh installs and plugin checks](../README.md#verify-repo-kit) and hosted MCP Apps results for the revision. Run both suites for shared inputs.
3. From the plugin directory, after the checks build the assets, run `npm pack --ignore-scripts --pack-destination "$OUT"` with a fresh absolute output directory. This packs the tested files without another prepack build. Run `shasum -a 256 "$ARCHIVE"` on the resulting tarball. Record the digest at review time. Keep the archive until acceptance and rollback review.
4. Follow the plugin's package and native checks. Install the candidate offline with scripts disabled in an isolated profile first. Rehearse rollback before switching a shared installation. A fixture or CLI probe cannot establish desktop acceptance.

## First installation

Use a permanent archive location. Set `PLUGIN` to `repo-workbench` or `example-mcp-app`, `ARCHIVE` to the reviewed tarball's absolute path and `SHA256` to the recorded digest. Use the same values throughout. Run this block only for an empty dedicated prefix.

```sh
(
  set -eu
  repo-kit plugin verify "$PLUGIN" "$ARCHIVE" --sha256 "$SHA256"
  prefix="$HOME/.local/share/$PLUGIN"
  test ! -e "$prefix"
  mkdir -p "$prefix/packages"
  cp "$ARCHIVE" "$prefix/packages/$SHA256.tgz"
  repo-kit plugin verify "$PLUGIN" "$prefix/packages/$SHA256.tgz" --sha256 "$SHA256"
  npm install --offline --ignore-scripts --no-audit --no-fund --prefix "$prefix" "$prefix/packages/$SHA256.tgz"
)
```

Complete the initial marketplace registration for [Workbench](../plugins/repo-workbench/README.md#user-wide) or [Example](../plugins/example-mcp-app/README.md#install-as-a-codex-plugin). Preserve unrelated entries. Check the status and live acceptance below.

## Update an existing installation

The [rollout command](../repo_kit/plugins.py) targets one registered plugin under `~/.local/share`. It requires one matching local entry in `~/.agents/plugins/marketplace.json` and a dedicated npm prefix. Use the same Codex profile throughout. Close or export any important drafts before refreshing. Review status and verify the archive before an authorized switch.

```sh
repo-kit plugin status "$PLUGIN"
repo-kit plugin verify "$PLUGIN" "$ARCHIVE" --sha256 "$SHA256"
repo-kit plugin install "$PLUGIN" "$ARCHIVE" --sha256 "$SHA256"
repo-kit plugin status "$PLUGIN"
```

- **Verify** checks the reviewed digest, package and plugin names, matching versions, clean source receipt, MCP entry points and every emitted asset. Review the source commit and build ID against the candidate. The receipt is a build claim. The independently recorded digest identifies the archive.
- **Install** packs the current installation and compares every file before changing it. Keep the printed recovery command. The old files remain under `rollback/<sha256>.tgz` even if the original npm source is gone. The new archive stays under `packages/<sha256>.tgz`. npm installs offline with scripts disabled. The command checks the resulting files, invokes `codex plugin add` for the registered identity, then compares the cached files.
- **Status** reads the installed files and cache. A missing archive warning, legacy build or unverified source needs review. A cache discrepancy exits nonzero. No command restarts a chat, edits an open draft or proves a panel refreshed.

## Accept or recover

Open a fresh Codex chat. If the server still reports the old build, preserve drafts and restart Codex. Stop on unexpected identities or duplicate registrations. Compare the running server and mounted panel with the reviewed build.

| Plugin | Desktop proof |
| --- | --- |
| [Workbench](../plugins/repo-workbench/README.md#canvas-verification) | Check `canvas_diagnostics` and the panel identity. Send from a disposable Canvas to its owning chat. Apply, save and test draft recovery. |
| [Example](../plugins/example-mcp-app/README.md#verification) | Compare App info with `example_status`. Verify live echo, resource read and message arrival in the owning chat. |

The npm switch and Codex refresh are separate operations. If only the cache refresh failed, rerun the same approved install. Matching installed files skip replacement and preserve the backup. For a failed switch or rejected candidate use the printed recovery command with the **backup** digest, then repeat status and desktop checks.

```sh
repo-kit plugin rollback "$PLUGIN" "$BACKUP_SHA256"
```

Rollback restores the retained package and refreshes the cache. Keep recovery archives until the replacement is accepted and cleanup is authorized. Record pending host checks separately from package verification.
