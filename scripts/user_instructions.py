#!/usr/bin/env python3
"""Compatibility entry point for existing repo-kit checkout commands."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from repo_kit.installation.instructions import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main(kit=ROOT))
