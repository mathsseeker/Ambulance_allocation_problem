"""Make Person 1's package (src/) and Person 2's modules (person2/) importable.

Person 4 only IMPORTS teammates' code; it never modifies it.
"""
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
for p in (REPO / "src", REPO / "person2", REPO / "person4"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
