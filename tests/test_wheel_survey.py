import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SURVEY = Path(__file__).parents[1] / ".codex/skills/maintain-repo-kit/scripts/survey.py"
DIGEST = hashlib.sha256(b"reviewed").hexdigest()


class WheelSurveyTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name).resolve()
        self.repo = self.parent / "kit"
        self.repo.mkdir()
        self.git(self.repo, "init", "-b", "main")
        self.ledger = self.repo / "docs/wheel-releases.toml"
        self.ledger.parent.mkdir()
        self.ledger.write_text(
            f'current = "0.1.0"\n[sha256]\n"0.1.0" = "{DIGEST}"\n"0.0.9" = "{DIGEST}"\n[adoptions]\nknown = "1234567"\n'
        )
        self.git(self.repo, "add", ".")
        self.git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.org", "commit", "-m", "baseline")

    @staticmethod
    def git(path: Path, *args: str) -> None:
        subprocess.run(["git", "-C", path, *args], check=True, capture_output=True)

    def consumer(self, name: str, *, isolated: bool = False, version: str = "0.1.0") -> Path:
        root = self.parent / name
        project = root / "tools/repo-kit" if isolated else root
        wheel = root / "tools/vendor" / f"repo_kit-{version}-py3-none-any.whl"
        wheel.parent.mkdir(parents=True)
        wheel.write_bytes(b"reviewed")
        self.git(root, "init", "-b", "main")
        self.git(root, "add", "tools/vendor")
        source = f'{{ path = "{".." if isolated else "tools"}/vendor/{wheel.name}" }}'
        group = "[project]\ndependencies" if isolated else "[dependency-groups]\ndev"
        project.mkdir(exist_ok=True)
        (project / "pyproject.toml").write_text(
            f'{group} = ["repo-kit=={version}"]\n[tool.uv.sources]\nrepo-kit = {source}\n'
        )
        (project / "uv.lock").write_text(
            f'[[package]]\nname = "repo-kit"\nversion = "{version}"\nsource = {source}\n'
            f'wheels = [{{ filename = "{wheel.name}", hash = "sha256:{DIGEST}" }}]\n'
        )
        metadata = project / f".venv/lib/python3.12/site-packages/repo_kit-{version}.dist-info/METADATA"
        metadata.parent.mkdir(parents=True)
        metadata.write_text(f"Name: repo-kit\nVersion: {version}\n")
        cli = project / ".venv/bin/repo-kit"
        cli.parent.mkdir()
        cli.write_text(f"#!/bin/sh\ntouch '{self.parent}/executed'\n")
        cli.chmod(0o755)
        return project

    def audit(self, code: int) -> str:
        result = subprocess.run([sys.executable, SURVEY, "--repo", self.repo], capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertFalse((self.parent / "executed").exists())
        return result.stdout

    def test_discovers_both_layouts_uses_committed_release_and_skips_inactive(self) -> None:
        self.consumer("known")
        self.consumer("extra", isolated=True)
        self.consumer("old", version="0.0.9")
        self.consumer("paused").joinpath("uv.lock").write_text("broken")
        index = self.parent / "project-index"
        index.mkdir()
        (index / "README.md").write_text(
            "| Test | [known](projects/known.md) | WIP/active | Example |\n"
            "| Test | [paused](projects/paused.md) | Stalled | Example |\n"
        )
        unrelated = self.parent / "unrelated"
        unrelated.mkdir()
        (unrelated / "pyproject.toml").write_text("# migrate to repo-kit==0.1.0 later\n")
        self.ledger.write_text("broken")
        self.git(self.repo, "add", ".")
        output = self.audit(0)
        self.assertIn("| known | WIP/active | root | 0.1.0 |", output)
        self.assertIn("| extra | unlisted | isolated | 0.1.0 |", output)
        self.assertIn(f"{DIGEST[:12]} | match | 0.1.0 | current", output)
        self.assertIn("outdated", output)
        self.assertNotIn("| paused |", output)

    def test_corrupt_and_missing_inputs_are_reported_without_stopping(self) -> None:
        (self.parent / "known").mkdir()
        (self.consumer("bad-lock") / "uv.lock").write_text("invalid")
        (self.consumer("no-wheel") / "tools/vendor/repo_kit-0.1.0-py3-none-any.whl").unlink()
        (self.consumer("modified") / "tools/vendor/repo_kit-0.1.0-py3-none-any.whl").write_bytes(b"other")
        changed = self.consumer("both-changed")
        (changed / "tools/vendor/repo_kit-0.1.0-py3-none-any.whl").write_bytes(b"other")
        lock = changed / "uv.lock"
        lock.write_text(lock.read_text().replace(DIGEST, hashlib.sha256(b"other").hexdigest()))
        project = self.consumer("wrong-env", isolated=True)
        next(project.glob(".venv/lib/*/site-packages/*/METADATA")).write_text("Name: repo-kit\nVersion: 9.9.9\n")
        self.consumer("z-healthy")
        output = self.audit(1)
        for name, reason in (
            ("known", "missing"),
            ("bad-lock", "uv.lock"),
            ("no-wheel", "missing wheel"),
            ("modified", "hash mismatch"),
            ("both-changed", "release hash mismatch"),
            ("wrong-env", "installed version mismatch"),
            ("z-healthy", "current"),
        ):
            self.assertRegex(output, rf"\| {name} \| .*{reason}")

    def test_distinguishes_lock_drift_and_unsafe_or_uninstalled_wheels(self) -> None:
        for name, before, after in (
            ("wrong-hash", DIGEST, "0" * 64),
            ("wrong-path", "tools/vendor", "../vendor"),
            ("wrong-version", 'version = "0.1.0"', 'version = "0.0.9"'),
        ):
            lock = self.consumer(name) / "uv.lock"
            lock.write_text(lock.read_text().replace(before, after))
        self.consumer("unknown", version="1.0.0")
        untracked = self.consumer("untracked")
        self.git(untracked, "rm", "--cached", "-r", "tools/vendor")
        wheel = next((self.consumer("linked") / "tools/vendor").glob("*.whl"))
        target = wheel.rename(wheel.with_suffix(".original"))
        wheel.symlink_to(target)
        (self.consumer("no-cli") / ".venv/bin/repo-kit").unlink()
        output = self.audit(1)
        for name, reason in (
            ("wrong-hash", "hash mismatch"),
            ("wrong-path", "version or path mismatch"),
            ("wrong-version", "version or path mismatch"),
            ("unknown", "unknown release"),
            ("untracked", "untracked wheel"),
            ("linked", "regular file"),
            ("no-cli", "missing CLI"),
        ):
            self.assertRegex(output, rf"\| {name} \| .*{reason}")
