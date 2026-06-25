#!/usr/bin/env python3
"""Shim — canonical gate lives in scripts/verify_schematic_render.py."""
from __future__ import annotations

import runpy
import sys
from pathlib import Path

_TARGET = Path(__file__).resolve().parent / "scripts" / "verify_schematic_render.py"
sys.argv[0] = str(_TARGET)
runpy.run_path(str(_TARGET), run_name="__main__")
