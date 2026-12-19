#!/usr/bin/env python3
"""Compatibility for pre-0.20 CLI paths. Keep stdout and exit status unchanged."""
from pathlib import Path
import runpy


if __name__ == '__main__':
    runpy.run_path(str(Path(__file__).with_name('wc.py')), run_name='__main__')
