import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
NAME = "repo-workbench"


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def package(build: str, *, dirty: bool = False) -> dict[str, bytes]:
    data = build.encode()
    receipt = {
        "version": 1,
        "protocol": 1,
        "build": build,
        "source": {"revision": "a" * 40, "dirty": dirty},
        "assets": [{"path": "cli.mjs", "bytes": len(data), "sha256": digest(data)}],
    }
    return {
        "package.json": b'{"name":"@repo-kit/workbench","version":"0.5.1"}',
        "plugin.json": b'{"name":"repo-workbench","version":"0.5.1"}',
        "mcp.json": b'{"mcpServers":{"repo_canvas":{"args":["${PLUGIN_ROOT}/dist/cli.mjs"]}}}',
        "dist/cli.mjs": data,
        "dist/release.json": json.dumps(receipt).encode(),
    }


def pack(path: Path, files: dict[str, bytes]) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for key, data in files.items():
            item = tarfile.TarInfo("package/" + key)
            item.size = len(data)
            archive.addfile(item, io.BytesIO(data))


class RolloutTest(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.prefix = self.home / ".local/share" / NAME
        self.installed = self.prefix / "node_modules/@repo-kit/workbench"
        self.cache = self.home / ".codex/plugins/cache/personal" / NAME / "0.5.1"
        for path, data in package("111111111111", dirty=True).items():
            target = self.installed / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        (self.prefix / "package.json").write_text('{"dependencies":{"@repo-kit/workbench":"file:old.tgz"}}')
        shutil.copytree(self.installed, self.cache)
        self.market = self.home / ".agents/plugins/marketplace.json"
        self.market.parent.mkdir(parents=True)
        source = {"source": "local", "path": "./" + self.installed.relative_to(self.home).as_posix()}
        self.market.write_text(json.dumps({"name": "personal", "plugins": [{"name": NAME, "source": source}]}))
        self.archive = self.home / "candidate.tgz"
        pack(self.archive, package("222222222222"))
        self.env = dict(
            os.environ,
            HOME=str(self.home),
            PYTHONPATH=str(ROOT),
            CODEX_HOME=str(self.home / ".codex"),
            PATH=str(self.home),
            npm_config_cache=str(self.home / "cache"),
        )

    def cli(self, *args: str, code: int = 0) -> str:
        result = subprocess.run(
            [sys.executable, "-m", "repo_kit", "plugin", *args],
            cwd=self.home,
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, code, result.stdout + result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        return result.stdout + result.stderr

    def candidate(self, action: str, name: str = NAME, code: int = 0) -> str:
        return self.cli(action, name, str(self.archive), "--sha256", digest(self.archive.read_bytes()), code=code)

    def test_verify_is_read_only_and_rejects_wrong_or_unreviewable_bytes(self) -> None:
        self.assertIn("222222222222", self.candidate("verify"))
        self.assertIn("Wrong plugin", self.candidate("install", "example-mcp-app", code=1))
        self.assertIn("SHA-256 mismatch", self.cli("install", NAME, str(self.archive), "--sha256", "0" * 64, code=1))
        for files, error in (
            (package("222222222222", dirty=True), "clean source"),
            ({**package("222222222222"), "dist/cli.mjs": b"changed"}, "asset mismatch"),
            ({**package("222222222222"), "../outside": b"bad"}, "Unsafe npm member"),
        ):
            pack(self.archive, files)
            self.assertIn(error, self.candidate("install", code=1))
        self.assertFalse((self.prefix / "rollback").exists())
        self.assertIn("111111111111", self.cli("status", NAME))

    def test_status_detects_same_version_cache_drift_and_setup_conflicts(self) -> None:
        (self.cache / "dist/cli.mjs").write_text("stale")
        self.assertIn("cache differs", self.cli("status", NAME, code=1))
        self.market.write_text(self.market.read_text().replace("node_modules", "unmanaged"))
        self.assertIn("registration", self.candidate("install", code=1))
        self.assertFalse((self.prefix / "rollback").exists())

    @unittest.skipUnless(shutil.which("npm") and shutil.which("node"), "needs npm for offline consumer test")
    def test_interrupted_activation_can_retry_or_roll_back_without_losing_backup(self) -> None:
        # Use npm for the real offline install. Only the host refresh is simulated.
        self.env["PATH"] += os.pathsep + os.environ["PATH"]
        codex = self.home / "codex"
        codex.write_text("#!/bin/sh\nexit 1\n")
        codex.chmod(0o755)
        interrupted = self.candidate("install", code=1)
        self.assertIn("cache differs", self.cli("status", NAME, code=1))
        (recovery,) = (self.prefix / "rollback").glob("*.tgz")
        self.assertIn(f"Recovery: repo-kit plugin rollback {NAME} {recovery.stem}", interrupted)
        codex.write_text(
            f"#!{sys.executable}\nimport shutil\n"
            f"shutil.copytree({str(self.installed)!r}, {str(self.cache)!r}, dirs_exist_ok=True)\n"
        )
        self.assertIn("cache matches 222222222222", self.candidate("install"))
        self.assertEqual(list((self.prefix / "rollback").iterdir()), [recovery])
        self.assertIn("cache matches 111111111111", self.cli("rollback", NAME, recovery.stem))
        self.assertIn("cache matches", self.cli("status", NAME))
        (self.prefix / "packages" / recovery.name).write_bytes(b"corrupted")
        self.assertIn("Retained archive SHA-256 mismatch", self.cli("status", NAME, code=1))
        recovery.write_bytes(b"corrupted")
        self.assertIn("Rollback SHA-256 mismatch", self.cli("rollback", NAME, recovery.stem, code=1))
