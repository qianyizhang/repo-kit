"""Check, preview or sync repo-kit bundles from one committed revision."""

import argparse
import json
import os
from pathlib import Path
from types import ModuleType
from typing import NamedTuple

from . import instructions, skills
from .revision import INSTRUCTION_PATHS, SKILL_PATHS, source

COMMANDS = ("status", "diff", "sync")


class Bundle(NamedTuple):
    label: str
    module: ModuleType
    target: Path
    paths: tuple[str, ...]


def run_bundles(command: str, bundles: list[Bundle], snapshot: Path, revision: str | None) -> bool:
    success = True
    for index, (label, module, target, _) in enumerate(bundles):
        try:
            if command != "preflight":
                print(f"{label} destination: {target}")
            matches = module.sync(
                snapshot,
                target,
                revision=revision,
                preflight_against=bundles[1 - index].target if command == "preflight" else None,
                apply=command == "sync",
                show_diff=command == "diff",
            )
            if command == "status":
                receipt_path = target / module.RECEIPT
                receipt = json.loads(receipt_path.read_text()) if receipt_path.is_file() else {}
                print(f"{label}: {'CURRENT' if matches else 'OUTDATED'}")
                installed = receipt.get("sourceRevision") or "unknown (legacy or uncommitted source)"
                print(f"Installed source: {installed}")
                success = success and matches
        except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
            print(f"{label}: ERROR: {exc}")
            if command == "sync":
                print("Sync stopped. Check status before retrying.")
                return False
            success = False
    return success


def main(argv: list[str] | None = None, *, kit: Path | None = None, command: str | None = None) -> int:
    parser = argparse.ArgumentParser(prog=f"repo-kit {command}" if command else None, description=__doc__)
    if command is None:
        parser.add_argument("command", choices=COMMANDS)
    else:
        parser.set_defaults(command=command)
    parser.add_argument("--bundle", choices=("instructions", "skills"), help="Select one bundle (default: both)")
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--codex-home", type=Path, default=Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex"))
    parser.add_argument("--installed-root", type=Path, default=Path.home() / ".agents/skills")
    if kit is None:
        parser.add_argument(
            "--kit", type=Path, default=Path.cwd(), help="Repo-kit checkout (default: current directory)"
        )
    args = parser.parse_args(argv)
    if kit is None:
        kit = args.kit.resolve()
        if not (kit / "skills-lock.json").is_file() or not (kit / ".git").exists():
            parser.error("Run from a repo-kit checkout or pass --kit PATH")
    bundles = [
        Bundle("Instructions", instructions, args.codex_home, INSTRUCTION_PATHS),
        Bundle("Skills", skills, args.installed_root, SKILL_PATHS),
    ]
    if args.bundle:
        bundles = [bundle for bundle in bundles if bundle.label.lower() == args.bundle]
    paths = [path for bundle in bundles for path in bundle.paths]
    try:
        bundles = [b._replace(target=b.target.expanduser().resolve()) for b in bundles]
        with source(kit, args.revision, paths) as (snapshot, revision):
            print(f"Expected source: {revision}")

            # Single-bundle sync can explicitly recover an interrupted skills installation.
            if args.command == "sync" and len(bundles) > 1:
                if not run_bundles("preflight", bundles, snapshot, revision):
                    print("Sync blocked. Neither bundle was written.")
                    return 1
            return int(not run_bundles(args.command, bundles, snapshot, revision))
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"installation: {exc}\n")
