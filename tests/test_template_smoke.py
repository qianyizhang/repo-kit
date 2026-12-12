from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
COPIER_VERSION = "9.17.1"
FIXTURE_V1 = "fixture-v1"
FIXTURE_V2 = "fixture-v2"
# Former v0.10.3 release, reachable from main without local tags.
HISTORICAL_BASELINE = "196cbfbc2e749029213fdfd681e2057808db996b"
FIXTURE_HISTORICAL = "fixture-historical"
V2_MARKER = "<!-- repo-kit-smoke-v2 -->"
SEED_V2_MARKER = "# repo-kit-smoke-seed-v2"

SEEDED_PATHS = (
    "AGENTS.md",
    "docs/index.md",
    "docs/glossary/ddd.md",
    "records/work-items/backlog.md",
    "pyproject-doc-governance.toml",
)


class TemplateOwnershipContractTest(unittest.TestCase):
    def test_governance_delivery_does_not_duplicate_shared_skills(self) -> None:
        self.assertEqual([], list((ROOT / "template/.codex/skills").glob("*/SKILL.md")))
        selected = json.loads((ROOT / "skills-lock.json").read_text())["skills"]
        self.assertEqual(set(selected), {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")})

    def test_seeded_path_inventory_matches_copier(self) -> None:
        config = (ROOT / "copier.yml").read_text(encoding="utf-8")
        block = re.search(r"(?m)^_skip_if_exists:\n((?:  - .+\n)+)", config)
        self.assertIsNotNone(block)
        declared = {line.removeprefix("  - ").strip().strip('"') for line in block.group(1).splitlines()}
        self.assertEqual(declared, set(SEEDED_PATHS))


def run(
    *args: str,
    cwd: Path,
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["UV_CACHE_DIR"] = str(ROOT / ".cache" / "uv")
    env["UV_TOOL_DIR"] = str(ROOT / ".cache" / "uv-tools")
    result = subprocess.run(
        args,
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        command = " ".join(args)
        raise AssertionError(
            f"command failed ({result.returncode}): {command}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        )
    return result


def copier(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return run("uvx", "--from", f"copier=={COPIER_VERSION}", "copier", *args, cwd=cwd)


@unittest.skipUnless(
    os.environ.get("REPO_KIT_COPIER_SMOKE") == "1",
    "set REPO_KIT_COPIER_SMOKE=1 to run the networked Copier contract",
)
class CopierTemplateSmokeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temp = tempfile.TemporaryDirectory()
        cls.temp_root = Path(cls.temp.name)
        cls.source = cls.temp_root / "source"
        cls.source.mkdir()

        # Exercise a real seeded-to-managed transition, not only marker changes
        # between two versions of the current ownership map.
        archive = subprocess.run(
            ["git", "archive", HISTORICAL_BASELINE, "copier.yml", "template"],
            cwd=ROOT,
            capture_output=True,
            check=False,
        )
        if archive.returncode:
            raise AssertionError(
                f"Cannot export historical Copier fixture {HISTORICAL_BASELINE}. "
                f"Fetch repository history. Git reported: {archive.stderr.decode().strip()}"
            )
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as historical:
            historical.extractall(cls.source, filter="data")
        run("git", "init", cwd=cls.source)
        run("git", "config", "user.name", "repo-kit smoke", cwd=cls.source)
        run("git", "config", "user.email", "smoke@repo-kit.invalid", cwd=cls.source)
        run("git", "add", ".", cwd=cls.source)
        run("git", "commit", "-m", f"historical product at {HISTORICAL_BASELINE}", cwd=cls.source)
        run("git", "tag", FIXTURE_HISTORICAL, cwd=cls.source)
        run("git", "rm", "-r", "--quiet", ".", cwd=cls.source)

        # Snapshot the Git index: staged release content, never arbitrary
        # unstaged or untracked files from the live worktree.
        prefix = f"--prefix={cls.source}{os.sep}"
        run("git", "checkout-index", "--all", prefix, cwd=ROOT)
        run("git", "add", ".", cwd=cls.source)
        run("git", "commit", "-m", "fixture v1", cwd=cls.source)
        run("git", "tag", FIXTURE_V1, cwd=cls.source)

        # Install from the exact candidate index. No source checkout on the consumer's import path.
        dist = cls.temp_root / "dist"
        env = cls.temp_root / "tools"
        run("uv", "build", "--offline", "--wheel", "--no-sources", "--out-dir", str(dist), cwd=cls.source)
        (wheel,) = dist.glob("*.whl")
        run("uv", "venv", "--offline", "--python", sys.executable, str(env), cwd=cls.temp_root)
        cls.python = str(env / "bin/python")
        cls.cli = str(env / "bin/repo-kit")
        run("uv", "pip", "install", "--offline", "--no-index", "--python", cls.python, str(wheel), cwd=cls.temp_root)

        cls.managed_paths = (
            cls.source / "template/docs/rules/skill.md",
            cls.source / "template/docs/rules/governance.md",
            cls.source / "template/CLAUDE.md",
        )
        for path in cls.managed_paths:
            path.write_text(f"{path.read_text(encoding='utf-8').rstrip()}\n\n{V2_MARKER}\n")
        for relative in SEEDED_PATHS:
            path = cls.source / "template" / f"{relative}.jinja"
            path.write_text(f"{path.read_text(encoding='utf-8').rstrip()}\n\n{SEED_V2_MARKER}\n")
        run("git", "add", "template", cwd=cls.source)
        run("git", "commit", "-m", "fixture v2", cwd=cls.source)
        run("git", "tag", FIXTURE_V2, cwd=cls.source)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temp.cleanup()

    def copy(self, destination: Path, ref: str = FIXTURE_V1) -> None:
        copier(
            "copy",
            "--trust",
            "--defaults",
            "--vcs-ref",
            ref,
            "--data",
            "project_name=smoke-project",
            "--data",
            "project_tagline=Rendered smoke project.",
            str(self.source),
            str(destination),
            cwd=ROOT,
        )

    def assert_no_copied_checks(self, destination: Path) -> None:
        for script in ("bootstrap_agents", "check_docs", "check_file_sizes", "check_authoring"):
            self.assertFalse((destination / "scripts" / f"{script}.py").exists())

    def test_wheel_is_standalone(self) -> None:
        cwd = self.temp_root
        version = tomllib.loads((self.source / "pyproject.toml").read_text())["project"]["version"]
        self.assertEqual(run(self.cli, "--version", cwd=cwd).stdout.strip(), f"repo-kit {version}")
        help_text = run(self.python, "-I", "-m", "repo_kit", "check", "docs", "--help", cwd=cwd)
        self.assertIn("usage: repo-kit check docs ", help_text.stdout)
        self.assertIn("usage: repo-kit check sizes ", run(self.cli, "check", "sizes", "--help", cwd=cwd).stdout)
        from tests.test_plugin_rollout import digest, pack, package

        archive = cwd / "workbench.tgz"
        pack(archive, package("123456789abc"))
        verify = ("plugin", "verify", "repo-workbench", str(archive), "--sha256")
        result = run(self.cli, *verify, digest(archive.read_bytes()), cwd=cwd)
        self.assertIn("build 123456789abc", result.stdout)
        with self.assertRaisesRegex(AssertionError, "Archive SHA-256 mismatch"):
            run(self.python, "-I", "-m", "repo_kit", *verify, "0" * 64, cwd=cwd)
        fixture = self.source / "tests/fixtures/issue_queue.json"
        result = run(
            self.cli, "issues", "next", "--fixture", str(fixture), "--now", "2026-10-30T12:00:00Z", "--json", cwd=cwd
        )
        self.assertIn("#7/build", json.loads(result.stdout)["selected"])
        with self.assertRaisesRegex(AssertionError, "repo-kit checkout"):
            run(self.cli, "sync", "--codex-home", str(cwd / "unused"), "--installed-root", str(cwd / "skills"), cwd=cwd)
        self.assertFalse((cwd / "unused").exists())
        args = ("--kit", str(self.source), "--codex-home", str(cwd / "codex"), "--installed-root", str(cwd / "skills"))
        run(self.cli, "diff", *args, cwd=cwd)
        self.assertFalse((cwd / "skills").exists())
        run(self.cli, "sync", *args, cwd=cwd)
        self.assertEqual(run(self.cli, "status", *args, cwd=cwd).stdout.count(": CURRENT"), 2)

    def test_first_copy_passes_document_gate_and_accepts_advisory_records(self) -> None:
        destination = self.temp_root / "first-copy"
        self.copy(destination)
        (destination / "pyproject-doc-governance.toml").replace(destination / "pyproject.toml")
        self.assert_no_copied_checks(destination)
        self.assertIn("Rendered smoke project.", (destination / "AGENTS.md").read_text())
        self.assertNotIn("project_slug:", (destination / ".copier-answers.yml").read_text())
        self.assertEqual((ROOT / "template/CLAUDE.md").read_text(), (destination / "CLAUDE.md").read_text())
        authority = tomllib.loads((destination / "pyproject.toml").read_text())["tool"]["doc_governance"][
            "authority_files"
        ]
        self.assertIn("AGENTS.md", authority)
        self.assertNotIn("CLAUDE.md", authority)
        self.assertFalse((destination / "docs/rules/python.md").exists())

        with self.assertRaisesRegex(AssertionError, "repair|missing|Missing"):
            run(self.cli, "bootstrap", "--check", cwd=destination)
        run(self.cli, "bootstrap", cwd=destination)
        run(self.cli, "check", "docs", cwd=destination)
        run(self.cli, "check", "authoring", "--json", cwd=destination)

        # Exercise the managed contract itself as a runnable example. Local
        # binding selects the folder while the shipped checker owns the schema.
        config_path = destination / "pyproject.toml"
        config = config_path.read_text()
        config_path.write_text(
            config.replace('work_items_dir = "records/work-items/items"', 'work_items_dir = "planning/work"')
        )
        contract = (destination / "docs/rules/doc.md").read_text()
        work_item = destination / "planning/work/AB-AREA-001-confirm-fixture.md"
        work_item.parent.mkdir(parents=True)
        example = re.search(r"(?ms)^### Record shape\s+```markdown\n(.*?)^```$", contract)
        self.assertIsNotNone(example)
        work_item.write_text(example.group(1))
        run(self.cli, "check", "docs", cwd=destination)
        work_item.write_text(example.group(1).replace("work_kind: build", "work_kind: local-kind"))
        with self.assertRaisesRegex(AssertionError, "invalid work_kind 'local-kind'"):
            run(self.cli, "check", "docs", cwd=destination)
        work_item.write_text(example.group(1).replace("tags: tag-a, tag-b", "tags: local-priority"))

        campaign_dir = destination / "records" / "campaigns"
        campaign_dir.mkdir(parents=True)
        (campaign_dir / "pilot.md").write_text(
            """---
description: Smoke-test Campaign.
scope: template smoke test
status: experimental
last_update: 2026-08-17
document_class: coordination
---

# Campaign — smoke test

## Destination

Prove that an advisory Campaign needs no dedicated document class or status.

```md
[Illustrative link](hypothetical.md)
```

[Valid anchor](#destination)
""",
            encoding="utf-8",
        )

        reports_dir = destination / "records" / "reports"
        reports_dir.mkdir(parents=True)
        (reports_dir / "handoff.md").write_text(
            """---
description: Smoke-test coordination handoff.
scope: template smoke test
status: experimental
last_update: 2026-08-17
document_class: coordination
---

# Session handoff — smoke test
""",
            encoding="utf-8",
        )
        run(self.cli, "check", "docs", cwd=destination)
        pilot = campaign_dir / "pilot.md"
        pilot.write_text(pilot.read_text() + "\n[Broken anchor](#missing-heading)\n", encoding="utf-8")
        with self.assertRaisesRegex(AssertionError, "Missing heading or anchor"):
            run(self.cli, "check", "docs", cwd=destination)

    def test_first_copy_delivers_advisory_size_check(self) -> None:
        destination = self.temp_root / "file-size-check"
        self.copy(destination)
        (destination / "pyproject-doc-governance.toml").replace(destination / "pyproject.toml")
        run("git", "init", cwd=destination)
        run("git", "add", ".", cwd=destination)
        run(
            "git",
            "-c",
            "user.name=repo-kit smoke",
            "-c",
            "user.email=smoke@repo-kit.invalid",
            "commit",
            "-m",
            "Scaffold baseline",
            cwd=destination,
        )
        (destination / "example.py").write_text("x = 1\n" * 1001, encoding="utf-8")
        run("git", "add", "example.py", cwd=destination)

        result = run(self.cli, "check", "sizes", cwd=destination)
        self.assertIn("[WARN] example.py: 0 -> 1001 lines (cap 1000)", result.stdout)

    def test_update_manages_governance_and_preserves_bindings(self) -> None:
        destination = self.temp_root / "update"
        self.copy(destination)

        seed_marker = "<!-- consumer-owned -->"
        for relative in SEEDED_PATHS:
            path = destination / relative
            path.write_text(f"{path.read_text(encoding='utf-8').rstrip()}\n\n{seed_marker}\n")

        run("git", "init", cwd=destination)
        run("git", "config", "user.name", "repo-kit smoke", cwd=destination)
        run("git", "config", "user.email", "smoke@repo-kit.invalid", cwd=destination)
        run("git", "add", ".", cwd=destination)
        run("git", "commit", "-m", "consumer baseline", cwd=destination)

        copier("update", "--trust", "--defaults", "--vcs-ref", FIXTURE_V2, cwd=destination)

        for relative in SEEDED_PATHS:
            content = (destination / relative).read_text(encoding="utf-8")
            self.assertIn(seed_marker, content)
            self.assertNotIn(SEED_V2_MARKER, content)
        for source_path in self.managed_paths:
            relative = source_path.relative_to(self.source / "template")
            self.assertIn(V2_MARKER, (destination / relative).read_text(encoding="utf-8"))

    def test_historical_update_requires_binding_reconciliation_and_then_passes_gate(self) -> None:
        destination = self.temp_root / "historical-update"
        self.copy(destination, FIXTURE_HISTORICAL)
        answers = destination / ".copier-answers.yml"
        self.assertIn("project_slug: smoke_project", answers.read_text())
        config_path = destination / "pyproject.toml"
        (destination / "pyproject-doc-governance.toml").replace(config_path)
        local_setting = '\n[tool.consumer_fixture]\nretained = "consumer owned"\n'
        config_path.write_text(config_path.read_text(encoding="utf-8") + local_setting, encoding="utf-8")
        local_marker = "<!-- retained consumer policy -->"
        legacy = destination / "CLAUDE.md"
        legacy.write_text(legacy.read_text(encoding="utf-8") + local_marker, encoding="utf-8")
        constitution = destination / "AGENTS.md"
        independent_rule = "<!-- independent AGENTS policy -->"
        constitution.write_text(constitution.read_text() + independent_rule)
        glossary = destination / "docs/glossary/ddd.md"
        glossary.write_text(glossary.read_text(encoding="utf-8") + local_marker, encoding="utf-8")
        backlog_path = destination / "records/work-items/backlog.md"
        local_triage = "\n## Local triage\n\n- `field-test` means on-site validation.\n"
        backlog_path.write_text(backlog_path.read_text() + local_triage)
        local_backlog = backlog_path.read_bytes()
        run("git", "init", cwd=destination)
        run("git", "config", "user.name", "repo-kit smoke", cwd=destination)
        run("git", "config", "user.email", "smoke@repo-kit.invalid", cwd=destination)
        run("git", "add", ".", cwd=destination)
        run("git", "commit", "-m", "consumer historical baseline", cwd=destination)

        # Follow the migration handoff: reconcile local instruction owners before
        # Copier changes the managed/seeded paths, then commit the reviewed result.
        reference = self.temp_root / "historical-reconciliation-seeds"
        self.copy(reference)
        constitution.write_text(legacy.read_text() + "\n" + independent_rule + "\n")
        legacy.write_bytes((reference / "CLAUDE.md").read_bytes())
        run("git", "add", "AGENTS.md", "CLAUDE.md", cwd=destination)
        run("git", "commit", "-m", "reconcile local policy into AGENTS", cwd=destination)

        copier("update", "--trust", "--defaults", "--vcs-ref", FIXTURE_V1, cwd=destination)
        self.assert_no_copied_checks(destination)
        self.assertEqual(backlog_path.read_bytes(), local_backlog)
        self.assertIn("### Work status and kind", (destination / "docs/rules/doc.md").read_text())
        self.assertNotIn("project_slug:", answers.read_text())
        self.assertIn(local_marker, constitution.read_text(encoding="utf-8"))
        self.assertIn(independent_rule, constitution.read_text())
        self.assertEqual((reference / "CLAUDE.md").read_bytes(), legacy.read_bytes())
        self.assertIn(local_marker, glossary.read_text(encoding="utf-8"))
        self.assertIn(local_setting, config_path.read_text(encoding="utf-8"))
        self.assertFalse((destination / ".codex/skills/handoff/SKILL.md").exists())
        self.assertFalse((destination / "docs/rules/python.md").exists())
        run(self.cli, "bootstrap", cwd=destination)
        before = subprocess.run(
            [self.cli, "check", "docs"], cwd=destination, text=True, capture_output=True, check=False
        )
        self.assertNotEqual(before.returncode, 0, "preserved historical bindings need semantic reconciliation")
        self.assertIn("[FAIL]", before.stdout)

        # Model an explicit consumer reconciliation using the candidate's
        # rendered seeds, preserving known local policy and configuration.
        for relative in ("AGENTS.md", "docs/index.md"):
            content = (reference / relative).read_text(encoding="utf-8")
            if relative == "AGENTS.md":
                content += local_marker + "\n" + independent_rule + "\n"
            (destination / relative).write_text(content, encoding="utf-8")
        backlog_path.write_text((reference / "records/work-items/backlog.md").read_text() + local_triage)
        config_path.write_text(
            (reference / "pyproject-doc-governance.toml").read_text(encoding="utf-8") + local_setting,
            encoding="utf-8",
        )
        run(self.cli, "check", "docs", cwd=destination)
        run(self.cli, "bootstrap", "--check", cwd=destination)
        self.assertIn(local_marker, constitution.read_text(encoding="utf-8"))
        self.assertIn(independent_rule, constitution.read_text())
        self.assertIn(local_marker, glossary.read_text(encoding="utf-8"))
        self.assertIn(local_setting, config_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
