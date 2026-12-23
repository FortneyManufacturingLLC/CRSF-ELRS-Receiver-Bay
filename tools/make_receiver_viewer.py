#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Thin local shim for the shared FortneyMFG hardware-viewer builder.

The viewer engine and HTML/CSS/JS shell live in
https://github.com/FortneyManufacturingLLC/hardware-viewer.  This repository keeps only
``viewer.json`` and the GLB models.  Clone hardware-viewer next to this repository (or set
FORTNEY_HARDWARE_VIEWER to its path), then run::

    python tools/make_receiver_viewer.py
    # equivalent:
    python ../hardware-viewer/tools/build_viewer.py viewer.json
"""
from __future__ import annotations

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def find_builder() -> str:
    candidates = []
    env_dir = os.environ.get("FORTNEY_HARDWARE_VIEWER")
    if env_dir:
        candidates.append(env_dir)
    candidates += [
        os.path.join(os.path.dirname(ROOT), "hardware-viewer"),
        os.path.join(os.path.dirname(os.path.dirname(ROOT)), "hardware-viewer"),
        os.path.join(ROOT, ".hardware-viewer"),
    ]
    for base in candidates:
        builder = os.path.join(base, "tools", "build_viewer.py")
        if os.path.isfile(builder):
            return builder
    raise SystemExit(
        "Shared viewer builder not found. Clone "
        "https://github.com/FortneyManufacturingLLC/hardware-viewer as a sibling "
        "../hardware-viewer (or set FORTNEY_HARDWARE_VIEWER), then re-run."
    )


def main() -> None:
    builder = find_builder()
    manifest = os.path.join(ROOT, "viewer.json")
    raise SystemExit(subprocess.call([sys.executable, builder, manifest, *sys.argv[1:]]))


if __name__ == "__main__":
    main()
