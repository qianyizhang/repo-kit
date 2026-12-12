#!/usr/bin/env python3
"""Read-only survey of repo-kit branches, worktrees, wheel consumers, and Copier consumers."""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import re
import subprocess
import tomllib
from dataclasses import dataclass
from email.parser import BytesHeaderParser
from pathlib import Path


def git(repo: Path, *args: str, text: bool = True) -> str | bytes:
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=text,
    )
    return result.stdout


def git_text(repo: Path, *args: str) -> str:
    value = git(repo, *args)
    assert isinstance(value, str)
    return value.strip()


def git_bytes(repo: Path, *args: str) -> bytes:
    value = git(repo, *args, text=False)
    assert isinstance(value, bytes)
    return value


def answer_value(path: Path, key: str) -> str | None:
    prefix = f"{key}:"
    for line in path.read_text().splitlines():
        if line.startswith(prefix):
            return line.split(":", 1)[1].strip().strip("'\"")
    return None


def skip_patterns(copier_text: str) -> list[str]:
    patterns: list[str] = []
    active = False
    for line in copier_text.splitlines():
        if line.startswith("_skip_if_exists:"):
            active = True
            continue
        if active and line and not line[0].isspace():
            break
        if active and line.lstrip().startswith("- "):
            patterns.append(line.lstrip()[2:].strip().strip("'\""))
    return patterns


def is_skipped(path: str, patterns: list[str]) -> bool:
    for pattern in patterns:
        if pattern.endswith("/**") and (path == pattern[:-3] or path.startswith(pattern[:-2])):
            return True
        if fnmatch.fnmatchcase(path, pattern):
            return True
    return False


def output_path(source_path: str) -> str:
    relative = source_path.removeprefix("template/")
    return relative.removesuffix(".jinja")


def changed_from_blob(repo: Path, ref: str, source: str, target: Path) -> bool:
    if not target.is_file():
        return True
    return git_bytes(repo, "show", f"{ref}:{source}") != target.read_bytes()


@dataclass(frozen=True)
class Worktree:
    path: Path
    branch: str | None
    head: str = ""


def worktrees(repo: Path) -> list[Worktree]:
    items: list[Worktree] = []
    current: dict[str, str] = {}
    raw = git_text(repo, "worktree", "list", "--porcelain")
    for line in [*raw.splitlines(), ""]:
        if not line:
            if current:
                branch = current.get("branch")
                items.append(
                    Worktree(
                        Path(current["worktree"]),
                        branch.removeprefix("refs/heads/") if branch else None,
                        current.get("HEAD", ""),
                    )
                )
                current = {}
            continue
        key, _, value = line.partition(" ")
        current[key] = value
    return items


def relation(repo: Path, base: str, branch: str) -> tuple[int, int]:
    raw = git_text(repo, "rev-list", "--left-right", "--count", f"{base}...{branch}")
    behind, ahead = raw.split()
    return int(behind), int(ahead)


def action_for(branch: str, base: str, behind: int, ahead: int) -> str:
    if branch == base:
        return "keep base"
    if ahead == 0:
        return "retire candidate"
    if behind == 0:
        return "fast-forward candidate"
    return "intent review required"


def worktree_dirty(path: Path) -> str:
    if not path.is_dir():
        return "missing"
    try:
        return "yes" if git_text(path, "status", "--porcelain=v1") else "no"
    except subprocess.CalledProcessError:
        if not path.is_dir():
            return "missing"
        raise


def survey_branches(repo: Path, base: str) -> bool:
    print("## Local branches and worktrees\n")
    print("| Branch | Behind | Ahead | Worktree | Dirty | Candidate action |")
    print("| --- | ---: | ---: | --- | --- | --- |")
    trees = worktrees(repo)
    tree_by_branch = {item.branch: item.path for item in trees if item.branch}
    dirty_by_path = {item.path: worktree_dirty(item.path) for item in trees}
    branches = git_text(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()
    for branch in sorted(branches):
        behind, ahead = relation(repo, base, branch)
        tree = tree_by_branch.get(branch)
        dirty = dirty_by_path[tree] if tree else "—"
        location = f"`{tree}`" if tree else "—"
        action = "review missing worktree" if dirty == "missing" else action_for(branch, base, behind, ahead)
        print(f"| `{branch}` | {behind} | {ahead} | {location} | {dirty} | {action} |")
    for tree in trees:
        if tree.branch is not None:
            continue
        behind, ahead = relation(repo, base, tree.head)
        dirty = dirty_by_path[tree.path]
        action = "review missing worktree" if dirty == "missing" else "inspect retained work"
        print(f"| `detached@{tree.head[:12]}` | {behind} | {ahead} | `{tree.path}` | {dirty} | {action} |")
    print()
    return "missing" not in dirty_by_path.values()


def tracked_template_files(repo: Path, ref: str) -> list[str]:
    raw = git_text(repo, "ls-tree", "-rz", "--name-only", ref, "--", "template")
    return [path for path in raw.split("\0") if path]


def template_outputs(repo: Path, ref: str) -> dict[str, str]:
    """Map delivered paths once; Copier's rendered source wins over its fallback."""
    outputs: dict[str, str] = {}
    for source in tracked_template_files(repo, ref):
        output = output_path(source)
        if output not in outputs or source.endswith(".jinja"):
            outputs[output] = source
    return outputs


def format_paths(paths: list[str]) -> str:
    return ", ".join(f"`{path}`" for path in paths) if paths else "none"


def survey_consumer(repo: Path, consumer: Path) -> bool:
    answers = consumer / ".copier-answers.yml"
    baseline = answer_value(answers, "_commit")
    if not baseline:
        print(f"### {consumer.name}\n\nMissing `_commit`; stop and repair provenance.\n")
        return False
    try:
        copier_at_baseline = git_text(repo, "show", f"{baseline}:copier.yml")
    except subprocess.CalledProcessError:
        print(f"### {consumer.name}\n\nBaseline `{baseline}` is unavailable locally.\n")
        return False

    patterns = skip_patterns(copier_at_baseline)
    managed_delta: list[str] = []
    seeded_absorbed: list[str] = []
    seeded_review: list[str] = []
    baseline_outputs = template_outputs(repo, baseline)
    current_outputs = template_outputs(repo, "HEAD")
    rendered = sorted(
        {
            output
            for inventory in (baseline_outputs, current_outputs)
            for output, source in inventory.items()
            if source.endswith(".jinja")
        }
    )
    for output, source in baseline_outputs.items():
        if source.endswith(".jinja"):
            continue
        if changed_from_blob(repo, baseline, source, consumer / output):
            if not is_skipped(output, patterns):
                managed_delta.append(output)
                continue
            current_source = current_outputs.get(output)
            consumer_target = consumer / output
            if (
                current_source
                and not current_source.endswith(".jinja")
                and consumer_target.is_file()
                and git_bytes(repo, "show", f"HEAD:{current_source}") == consumer_target.read_bytes()
            ):
                seeded_absorbed.append(output)
            else:
                seeded_review.append(output)

    current_drift: list[str] = []
    current_patterns = skip_patterns(git_text(repo, "show", "HEAD:copier.yml"))
    for output, source in current_outputs.items():
        if source.endswith(".jinja"):
            continue
        if is_skipped(output, current_patterns):
            continue
        if changed_from_blob(repo, "HEAD", source, consumer / output):
            current_drift.append(output)

    known_skills = {
        output.split("/")[2]
        for inventory in (baseline_outputs, current_outputs)
        for output in inventory
        if output.startswith(".codex/skills/")
    }
    consumer_skill_root = consumer / ".codex/skills"
    consumer_skills = (
        {path.name for path in consumer_skill_root.iterdir() if path.is_dir()}
        if consumer_skill_root.is_dir()
        else set()
    )
    extra_skills = sorted(consumer_skills - known_skills)
    dirty = bool(git_text(consumer, "status", "--porcelain=v1"))

    print(f"### {consumer.name}\n")
    print(f"- Baseline: `{baseline}`")
    print(f"- Worktree dirty: `{'yes' if dirty else 'no'}`")
    print(f"- Managed deltas from baseline: {format_paths(managed_delta)}")
    print(f"- Seeded deltas already absorbed: {format_paths(seeded_absorbed)}")
    print(f"- Seeded/local deltas needing review: {format_paths(seeded_review)}")
    print(f"- Rendered outputs not compared (manual binding review required): {format_paths(rendered)}")
    retired = sorted(
        path
        for path in baseline_outputs.keys() - current_outputs.keys()
        if path.startswith("scripts/") and not is_skipped(path, patterns)
    )
    print(f"- Retired managed scripts (review consumers before update): {format_paths(retired)}")
    print(f"- Managed drift from committed kit HEAD: {format_paths(current_drift)}")
    print(f"- Consumer-only skills: {format_paths(extra_skills)}")
    print()
    return True


def consumers(repo: Path, parent: Path) -> list[Path]:
    found: list[Path] = []
    # Some consumers record this checkout's remote URL instead of its local path.
    try:
        origin = git_text(repo, "remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        origin = None
    for answers in parent.glob("*/.copier-answers.yml"):
        source = answer_value(answers, "_src_path")
        if source and (source == origin or Path(source).expanduser().resolve() == repo):
            found.append(answers.parent.resolve())
    return sorted(found)


def lifecycle_labels(parent: Path) -> dict[str, str]:
    index = parent / "project-index/README.md"
    if not index.is_file():
        return {}
    rows = re.findall(r"^\|[^|]+\|\s*\[([^]]+)\]\([^)]+\)\s*\|([^|]+)\|", index.read_text(), re.M)
    return {name: label.strip() for name, label in rows}


def wheel_projects(root: Path) -> list[tuple[Path, dict]]:
    projects = []
    for project in (root, root / "tools/repo-kit"):
        path = project / "pyproject.toml"
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if "repo-kit" not in text:
            continue
        try:
            config = tomllib.loads(text)
        except tomllib.TOMLDecodeError as exc:
            raise ValueError("cannot read pyproject.toml") from exc
        sources = config.get("tool", {}).get("uv", {}).get("sources", {})
        if "repo-kit" in sources or wheel_pins(config, project != root):
            projects.append((project, config))
    return projects


def wheel_pins(config: dict, isolated: bool) -> list[str]:
    section, key = ("project", "dependencies") if isolated else ("dependency-groups", "dev")
    dependencies = config.get(section, {}).get(key, [])
    return [entry for entry in dependencies if isinstance(entry, str) and entry.startswith("repo-kit==")]


@dataclass
class WheelCheck:
    version: str = "-"
    digest: str = "-"
    lock: str = "unchecked"
    installed: str = "-"


def lock_status(project: Path, expected: str, check: WheelCheck) -> str:
    try:
        lock = tomllib.loads((project / "uv.lock").read_text(encoding="utf-8"))
    except FileNotFoundError:
        return "missing"
    except (OSError, ValueError):
        return "unreadable"
    entries = [p for p in lock.get("package", []) if p.get("name") == "repo-kit"]
    if len(entries) != 1:
        return "missing or duplicate"
    if entries[0].get("version") != check.version or entries[0].get("source") != {"path": expected}:
        return "version or path mismatch"
    if check.digest == "-":
        return "unverified"
    if entries[0].get("wheels") != [{"filename": Path(expected).name, "hash": f"sha256:{check.digest}"}]:
        return "hash mismatch"
    return "match"


def installed_version(project: Path) -> str:
    # Never invoke consumer executables or import packages from their environments.
    env = project / ".venv"
    metadata = list(env.glob("lib/python*/site-packages/repo_kit-*.dist-info/METADATA"))
    if not metadata:
        return "missing"
    if len(metadata) != 1:
        return "ambiguous"
    headers = BytesHeaderParser().parsebytes(metadata[0].read_bytes())
    if headers.get("Name") != "repo-kit" or not re.fullmatch(r"\d+\.\d+\.\d+", headers.get("Version", "")):
        return "invalid"
    return headers["Version"]


def check_wheel(root: Path, project: Path, config: dict, hashes: dict[str, str], check: WheelCheck) -> list[str]:
    isolated = project != root
    pins = wheel_pins(config, isolated)
    if len(pins) != 1 or not re.fullmatch(r"repo-kit==\d+\.\d+\.\d+", pins[0]):
        raise ValueError("missing or invalid repo-kit pin")
    check.version = pins[0].removeprefix("repo-kit==")
    filename = f"repo_kit-{check.version}-py3-none-any.whl"
    relative = f"tools/vendor/{filename}"
    expected = f"../vendor/{filename}" if isolated else relative
    problems = []
    sources = config.get("tool", {}).get("uv", {}).get("sources", {})
    if sources.get("repo-kit", {}).get("path") != expected:
        problems.append("wheel path mismatch")
    wheel = root / relative
    if not wheel.is_file():
        problems.append("missing wheel")
    elif wheel.resolve() != wheel:
        problems.append("wheel must be a regular file")
    else:
        check.digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
        if not (root / ".git").exists() or not git_text(root, "ls-files", "--", relative):
            problems.append("untracked wheel")
        if check.version not in hashes:
            problems.append("unknown release")
        elif hashes[check.version] != check.digest:
            problems.append("release hash mismatch")
    check.installed = installed_version(project)
    if check.installed != check.version:
        problems.append("installed version mismatch")
    if not (project / ".venv/bin/repo-kit").is_file():
        problems.append("missing CLI")
    check.lock = lock_status(project, expected, check)
    if check.lock != "match":
        problems.append("check uv.lock")
    return problems


def survey_wheels(repo: Path, parent: Path) -> bool:
    print("## Wheel consumers\n")
    try:
        ledger = tomllib.loads(git_text(repo, "show", "HEAD:docs/wheel-releases.toml"))
        current, hashes, known = ledger["current"], ledger["sha256"], ledger["adoptions"]
        if not isinstance(known, dict) or not isinstance(hashes, dict) or current not in hashes:
            raise ValueError("invalid wheel release record")
        if not all(re.fullmatch(r"[0-9a-f]{64}", digest) for digest in hashes.values()):
            raise ValueError("invalid wheel digest")
        labels = lifecycle_labels(parent)
        roots = sorted(parent.iterdir(), key=lambda path: path.name.lower())
    except (KeyError, OSError, TypeError, ValueError, subprocess.CalledProcessError):
        print("Survey incomplete. Check docs/wheel-releases.toml at HEAD and the consumer parent or index.\n")
        return False
    print(f"Latest adopted wheel: `{current}` (`{hashes[current]}`).\n")
    print("Rows show SHA-256 prefixes and local .venv metadata. All comparisons use full hashes.\n")
    print("| Repository | Lifecycle | Layout | Pin | SHA-256 | Lock | Installed | Result |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    complete = True
    for root in roots:
        if root == repo or root.is_symlink() or not root.is_dir():
            continue
        label = labels.get(root.name, "unlisted")
        if label.startswith(("Stalled", "Deprecated", "Archived")):
            continue
        check = WheelCheck()
        layout = "-"
        try:
            projects = wheel_projects(root)
            if not projects and root.name not in known and not any(root.glob("tools/vendor/repo_kit-*.whl")):
                continue
            if not projects:
                raise ValueError("missing repo-kit project")
            if len(projects) != 1:
                raise ValueError("multiple repo-kit projects")
            project, config = projects[0]
            layout = "root" if project == root else "isolated"
            problems = check_wheel(root, project, config, hashes, check)
        except ValueError as exc:
            problems = [str(exc)]
        except (OSError, KeyError, TypeError, AttributeError, subprocess.CalledProcessError):
            problems = ["invalid or inaccessible wheel configuration"]
        if problems:
            complete = False
        result = ", ".join(problems) or ("current" if check.version == current else "outdated")
        print(
            f"| {root.name} | {label} | {layout} | {check.version} | {check.digest[:12]} | "
            f"{check.lock} | {check.installed} | {result} |"
        )
    print()
    return complete


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--base", default="main")
    parser.add_argument("--consumer-parent", type=Path)
    args = parser.parse_args()

    repo = Path(git_text(args.repo.resolve(), "rev-parse", "--show-toplevel"))
    parent = (args.consumer_parent or repo.parent).expanduser().resolve()
    timestamp = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    head = git_text(repo, "rev-parse", "--short=12", "HEAD")

    print("# repo-kit governance survey\n")
    print(f"- Generated: `{timestamp}`")
    print(f"- Repository: `{repo}`")
    print(f"- HEAD: `{head}`")
    print(f"- Base: `{args.base}`")
    print("- Mode: read-only")
    print(f"- Kit worktree dirty: `{'yes' if git_text(repo, 'status', '--porcelain=v1') else 'no'}`")
    print("- Comparison source: committed HEAD; staged and unstaged kit changes are excluded.\n")
    complete = survey_branches(repo, args.base)

    complete = survey_wheels(repo, parent) and complete

    print("## Copier consumers\n")
    discovered = consumers(repo, parent)
    if not discovered:
        print("No consumers found.\n")
    for consumer in discovered:
        try:
            complete = survey_consumer(repo, consumer) and complete
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"### {consumer.name}\n\nSurvey incomplete: {exc}\n")
            complete = False
    return 0 if complete else 1


if __name__ == "__main__":
    raise SystemExit(main())
