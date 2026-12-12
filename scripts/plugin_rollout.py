#!/usr/bin/env python3
"""Verify and switch one registered user-wide repo-kit plugin at a time."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import subprocess
import tarfile
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

PACKAGES = {"repo-workbench": "@repo-kit/workbench", "example-mcp-app": "@repo-kit/example-mcp-app"}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require(condition: object, message: str) -> None:
    if not condition:
        raise ValueError(message)


def regular_tree(root: Path) -> dict[str, bytes]:
    require(root.is_dir() and root.resolve() == root, f"Missing or linked package: {root}")
    files = {}
    for path in root.rglob("*"):
        require(not path.is_symlink(), f"Linked package member: {path}")
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def unpack(data: bytes) -> dict[str, bytes]:
    files = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for entry in archive:
            path = PurePosixPath(entry.name)
            require(entry.isfile() and path.parts[:1] == ("package",) and ".." not in path.parts, "Unsafe npm member")
            key = str(path.relative_to("package"))
            require(entry.name == f"package/{key}" and key not in files, "Ambiguous npm member")
            files[key] = archive.extractfile(entry).read()
    return files


@dataclass(frozen=True)
class Release:
    version: str
    build: str
    revision: str


def inspect(name: str, files: dict[str, bytes], *, candidate: bool = False) -> Release:
    pkg = json.loads(files["package.json"])
    plugin = json.loads(files["plugin.json"])
    require(pkg["name"] == PACKAGES[name] and plugin["name"] == name, "Wrong plugin identity")
    version = plugin["version"]
    require(pkg["version"] == version and re.fullmatch(r"\d+\.\d+\.\d+", version), "Invalid plugin version")
    servers = json.loads(files["mcp.json"])["mcpServers"]
    require(isinstance(servers, dict) and servers, "Missing MCP servers")
    for server in servers.values():
        entry = server["args"][0]
        require(
            entry.startswith("${PLUGIN_ROOT}/dist/") and entry.removeprefix("${PLUGIN_ROOT}/") in files,
            "Missing MCP entry point",
        )
    require(not pkg.get("dependencies") and not pkg.get("optionalDependencies"), "Expected a self-contained plugin")
    if "dist/release.json" not in files and not candidate:
        return Release(version, json.loads(files["dist/build.json"])["build"], "legacy")
    receipt = json.loads(files["dist/release.json"])
    require(receipt["version"] == 1 and receipt["protocol"] == 1, "Unsupported release receipt")
    require(re.fullmatch(r"[0-9a-f]{12}", receipt["build"]), "Invalid build ID")
    source = receipt["source"]
    clean = source["dirty"] is False and re.fullmatch(r"[0-9a-f]{40}", source["revision"] or "")
    require(not candidate or clean, "Candidate needs a clean source commit")
    expected = {"dist/" + a["path"]: (a["bytes"], a["sha256"]) for a in receipt["assets"]}
    actual = {k: (len(v), sha(v)) for k, v in files.items() if k.startswith("dist/") and k != "dist/release.json"}
    require(actual and actual == expected and len(expected) == len(receipt["assets"]), "Release asset mismatch")
    return Release(version, receipt["build"], source["revision"] if clean else "unverified")


def preserve(directory: Path, data: bytes) -> Path:
    require(directory.resolve() == directory, "Refusing a linked archive directory")
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{sha(data)}.tgz"
    require(not path.is_symlink(), "Refusing a linked archive")
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)
    require(path.read_bytes() == data, "Retained package differs from the requested bytes")
    return path


def backup(prefix: Path, installed: Path, files: dict[str, bytes]) -> str:
    # Older installations may refer to a deleted temporary archive.
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            ["npm", "pack", "--ignore-scripts", "--offline", "--pack-destination", tmp, "--silent"],
            cwd=installed,
            check=True,
        )
        (archive,) = Path(tmp).glob("*.tgz")
        data = archive.read_bytes()
        require(unpack(data) == files, "Rollback package did not preserve all installed files")
        return preserve(prefix / "rollback", data).stem


def cached(catalog: str, name: str, version: str) -> Path:
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").resolve()
    return home / "plugins/cache" / catalog / name / version


def rollout(args: argparse.Namespace) -> None:
    name = args.plugin
    package = PACKAGES[name]
    if args.action in {"verify", "install"}:
        data = args.archive.read_bytes()
        require(sha(data) == args.sha256, "Archive SHA-256 mismatch")
        files = unpack(data)
        release = inspect(name, files, candidate=True)
        print(f"Candidate {name} {release.version} build {release.build} commit {release.revision}")
        if args.action == "verify":
            return

    home = Path.home().resolve()
    prefix = home / ".local/share" / name
    installed = prefix / "node_modules" / package
    require(installed.resolve() == installed, "Refusing a linked installation")
    catalog = json.loads((home / ".agents/plugins/marketplace.json").read_text())
    marketplace = catalog["name"]
    require(re.fullmatch(r"[a-zA-Z0-9_-]+", marketplace), "Invalid marketplace name")
    sources = [entry["source"] for entry in catalog["plugins"] if entry["name"] == name]
    expected = {"source": "local", "path": "./" + installed.relative_to(home).as_posix()}
    require(sources == [expected], f"Expected one local {name} registration at {installed}")
    selector = f"{name}@{marketplace}"
    for filename in ("package.json", "package-lock.json"):
        require(not (prefix / filename).is_symlink(), f"Linked npm metadata: {filename}")
    manifest = json.loads((prefix / "package.json").read_text())
    require(set(manifest["dependencies"]) == {package}, "Expected a dedicated plugin installation")
    require(
        not any(manifest.get(k) for k in ("devDependencies", "optionalDependencies", "workspaces")), "Shared npm prefix"
    )
    if args.action == "rollback":
        require(re.fullmatch(r"[0-9a-f]{64}", args.sha256), "Invalid rollback SHA-256")
        path = prefix / "rollback" / f"{args.sha256}.tgz"
        require(path.resolve() == path, "Refusing a linked rollback package")
        data = path.read_bytes()
        require(sha(data) == args.sha256, "Rollback SHA-256 mismatch")
        files = unpack(data)
        release = inspect(name, files)
        needs_install = True
    else:
        current = regular_tree(installed)
        old = inspect(name, current)
        print(f"Installed {selector} {old.version} build {old.build} source {old.revision}")
        if args.action == "status":
            cache = regular_tree(cached(marketplace, name, old.version))
            require(current == cache, "Codex cache differs from the installed package")
            dependency = manifest["dependencies"][package]
            archive = prefix / dependency.removeprefix("file:")
            if not dependency.startswith("file:packages/") or not archive.is_file():
                print("Warning: no retained package at the npm source path. Back up before switching.")
            else:
                require(archive.resolve().is_relative_to(prefix / "packages"), "Unexpected npm source path")
                retained = archive.read_bytes()
                if re.fullmatch(r"[0-9a-f]{64}", archive.stem):
                    require(sha(retained) == archive.stem, "Retained archive SHA-256 mismatch")
                require(unpack(retained) == current, "Retained archive differs from installed files")
            print("Codex cache matches. Live server and panel not checked.")
            return
        needs_install = current != files
        if needs_install:
            digest = backup(prefix, installed, current)
            print(f"Recovery: python3.12 scripts/plugin_rollout.py rollback {name} {digest}", flush=True)
            require(regular_tree(installed) == current, "Installation changed during backup")

    path = preserve(prefix / "packages", data)
    if needs_install or manifest["dependencies"][package] != f"file:packages/{path.name}":
        subprocess.run(
            [
                "npm",
                "install",
                "--offline",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                "--prefix",
                str(prefix),
                str(path),
            ],
            check=True,
        )
    require(regular_tree(installed) == files, "npm installation differs from the requested archive")
    print(f"Installed build {release.build} from {path}", flush=True)
    subprocess.run(["codex", "plugin", "add", selector, "--json"], check=True, stdout=subprocess.DEVNULL)
    require(regular_tree(cached(marketplace, name, release.version)) == files, "Codex cache differs after refresh")
    print(f"Codex cache matches {release.build}. Verify the server and panel in a fresh chat.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    for action, help_text in (
        ("status", "Compare the installed package with the Codex cache"),
        ("verify", "Check an approved archive without installing"),
        ("install", "Back up and refresh an existing user-wide installation"),
        ("rollback", "Restore a retained package by its recovery SHA-256"),
    ):
        command = actions.add_parser(action, help=help_text)
        command.add_argument("plugin", choices=PACKAGES)
        if action in {"install", "verify"}:
            command.add_argument("archive", type=Path)
            command.add_argument("--sha256", required=True)
        elif action == "rollback":
            command.add_argument("sha256")
    args = parser.parse_args()
    try:
        rollout(args)
    except (
        OSError,
        ValueError,
        LookupError,
        TypeError,
        AttributeError,
        EOFError,
        tarfile.TarError,
        subprocess.SubprocessError,
    ) as exc:
        parser.exit(1, f"Plugin rollout stopped: {exc}\n")


if __name__ == "__main__":
    main()
