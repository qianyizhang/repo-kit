PYTHON ?= $(if $(wildcard .venv/bin/python),.venv/bin/python,python3.12)
RUFF_PATHS := scripts repo_kit tests .codex/skills/maintain-repo-kit/scripts \
	$(wildcard skills/*/scripts) skills/r2-object-backup/assets/starter

.PHONY: wheel ci-check check-source test lint setup-check check-npm-install

ci-check: check-source test lint

check-source:
	$(PYTHON) scripts/skills.py check --source-only

test:
	$(PYTHON) -m unittest discover -s tests -v

lint:
	$(PYTHON) -m ruff format --check --config template/ruff_base.toml $(RUFF_PATHS)
	$(PYTHON) -m ruff check --config template/ruff_base.toml $(RUFF_PATHS)

setup-check:
	$(PYTHON) -m pip install ruff==0.16.3

check-npm-install:
	$(PYTHON) scripts/check_npm_install.py --revision HEAD

wheel:
	UV_CACHE_DIR=.cache/uv uv build --offline --wheel --no-sources --out-dir .artifacts/repo-kit-wheels
