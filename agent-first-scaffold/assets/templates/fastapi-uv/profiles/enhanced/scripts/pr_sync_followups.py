#!/usr/bin/env python3
"""Compatibility stub for fastapi enhanced script entrypoints."""

from __future__ import annotations

from pathlib import Path

from _compat_stub import main as compat_main


if __name__ == "__main__":
    raise SystemExit(compat_main(Path(__file__).stem))
