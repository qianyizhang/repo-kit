"""Repository governance checks, issue inspection and personal bundle delivery."""

import argparse
import sys
import tomllib
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from . import issues
from .governance import authoring, bootstrap, documents, file_sizes
from .installation import bundles


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    parser = argparse.ArgumentParser(prog="repo-kit", description=__doc__, allow_abbrev=False)
    try:
        release = version("repo-kit")
    except PackageNotFoundError:
        project = Path(__file__).resolve().parents[1] / "pyproject.toml"
        release = tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
    parser.add_argument("--version", action="version", version=f"repo-kit {release}")
    parser.add_argument(
        "command",
        choices=("check", "bootstrap", "issues", *bundles.COMMANDS),
        help="Run checks, configure agent links, inspect issues or manage personal bundles",
    )
    command = parser.parse_args(args[:1]).command
    if command == "check":
        checks = {"docs": documents.main, "authoring": authoring.main, "sizes": file_sizes.main}
        check = argparse.ArgumentParser(prog="repo-kit check", description="Check the current repository.")
        check.add_argument("subject", choices=checks)
        subject = check.parse_args(args[1:2]).subject
        return checks[subject](args[2:], prog=f"{check.prog} {subject}")
    if command == "bootstrap":
        return bootstrap.main(args[1:], prog="repo-kit bootstrap")
    if command == "issues":
        return issues.main(args[1:], prog="repo-kit issues")
    return bundles.main(args[1:], command=command)
