#!/usr/bin/env python3
"""Compatibility CLI for generative UI implementation benchmark verification."""

from __future__ import annotations

from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.design_craft.evaluation.generative import main


if __name__ == "__main__":
    raise SystemExit(main())
