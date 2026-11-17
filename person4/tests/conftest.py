"""Shared setup for Person 4's tests. Reuses Person 2's tiny hand-checkable map
(person2/tests/conftest.py, see its docstring for every number)."""
import sys
from pathlib import Path

PERSON4 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PERSON4))
import _paths  # noqa: E402,F401

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "person2_conftest", PERSON4.parent / "person2" / "tests" / "conftest.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
tiny = _mod.tiny
