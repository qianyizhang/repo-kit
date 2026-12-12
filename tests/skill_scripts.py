"""Load standalone scripts from skill directories that aren't Python packages."""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType
from unittest.mock import patch


def load_script(relative: str) -> ModuleType:
    path = Path(__file__).parents[1] / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    # Dataclasses look up the module during execution. Leave no imports or bytecode in the bundle.
    with patch.dict(sys.modules, {spec.name: module}), patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(module)
    return module
