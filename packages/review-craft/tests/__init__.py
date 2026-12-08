"""Review Craft tests."""

from __future__ import annotations

import sys
from pathlib import Path

_RUNTIME_LIB = str(Path(__file__).resolve().parents[1] / "skills/review-craft/lib")
if _RUNTIME_LIB not in sys.path:
    sys.path.insert(0, _RUNTIME_LIB)
