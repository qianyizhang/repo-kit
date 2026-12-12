"""Consumer-owned document governance bindings."""

import re
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

DEFAULT_WORK_ITEMS_DIR = "records/work-items/items"


def bindings(repo_root: Path, command: str) -> dict:
    pyproject = repo_root / "pyproject.toml"
    try:
        raw = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {}).get("doc_governance")
    except (OSError, tomllib.TOMLDecodeError) as e:
        sys.exit(f"{command}: cannot read {pyproject}: {e}")
    if raw is None:
        sys.exit(f"{command}: missing [tool.doc_governance] in pyproject.toml (see docs/rules/governance.md)")
    return raw


@dataclass(frozen=True)
class DocumentClassProfile:
    required_fields: tuple[str, ...]
    allowed_prefixes: tuple[str, ...]
    allowed_paths: frozenset[str]


@dataclass(frozen=True)
class GovernanceConfig:
    exclude_dirs: frozenset[str]
    exclude_path_contains: tuple[str, ...]
    repo_path_dirs: tuple[str, ...]
    authority_files: frozenset[str]
    authority_globs: tuple[str, ...]
    skills_dirs: tuple[str, ...]
    deprecated_dir: str
    index_file: str
    index_route_areas: tuple[str, ...]
    document_classes: dict[str, DocumentClassProfile]
    symlinks: dict[str, str]
    work_items_dir: str = DEFAULT_WORK_ITEMS_DIR

    @property
    def backtick_path_pattern(self) -> re.Pattern[str]:
        # SAMPLE: repo_path_dirs ["docs", ".codex"] → `((?:docs|\.codex)/[^`]+)`
        alternatives = "|".join(re.escape(d) for d in self.repo_path_dirs)
        return re.compile(rf"`((?:{alternatives})/[^`]+)`")


def load_config(repo_root: Path) -> GovernanceConfig:
    raw = bindings(repo_root, "check_docs")
    work_items_dir = raw.get("work_items_dir", DEFAULT_WORK_ITEMS_DIR)
    if not isinstance(work_items_dir, str):
        sys.exit("check_docs: work_items_dir must be a repository-relative directory")
    work_items_path = Path(work_items_dir)
    if not work_items_path.parts or work_items_path.is_absolute() or ".." in work_items_path.parts:
        sys.exit("check_docs: work_items_dir must be a repository-relative directory")
    try:
        return GovernanceConfig(
            exclude_dirs=frozenset(raw["exclude_dirs"]),
            exclude_path_contains=tuple(raw.get("exclude_path_contains", [])),
            repo_path_dirs=tuple(raw["repo_path_dirs"]),
            authority_files=frozenset(raw["authority_files"]),
            authority_globs=tuple(raw["authority_globs"]),
            skills_dirs=tuple(raw["skills_dirs"]),
            deprecated_dir=raw["deprecated_dir"],
            index_file=raw["index_file"],
            index_route_areas=tuple(raw["index_route_areas"]),
            document_classes={
                name: DocumentClassProfile(
                    required_fields=tuple(profile.get("required_fields", [])),
                    allowed_prefixes=tuple(profile.get("allowed_prefixes", [])),
                    allowed_paths=frozenset(profile.get("allowed_paths", [])),
                )
                for name, profile in raw["document_classes"].items()
            },
            symlinks=dict(raw.get("symlinks", {})),
            work_items_dir=work_items_path.as_posix(),
        )
    except KeyError as e:
        sys.exit(f"check_docs: [tool.doc_governance] missing required key {e}")
