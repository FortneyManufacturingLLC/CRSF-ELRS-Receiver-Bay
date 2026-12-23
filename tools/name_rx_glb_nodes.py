# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Name the receiver-bay models inside a KiCad-exported board GLB.

KiCad exports every 3D model of the multi-model receiver-bay footprint as a sibling node
named after the footprint reference (by default ``J8``).  For web inspection we want one
clearly named node per body so each can be hidden/shown independently.  This script walks
the GLB scene graph and renames the six generated dock nodes in model order::

    J8__pin_header_1x04_2.54mm_male_vertical
    J8__rx_tbs_crossfire_nano_rx
    J8__rx_tbs_crossfire_diversity_nano_rx
    J8__rx_radiomaster_rp1_v2
    J8__rx_radiomaster_rp3_v2
    J8__rx_radiomaster_rp4td

Run after re-exporting a board GLB::

    python tools/name_rx_glb_nodes.py exports/demo-board.glb [--ref J8]
"""
from __future__ import annotations

import argparse
import os
import re

from pygltflib import GLTF2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME_RE = re.compile(r"^[A-Za-z_]+_(\d+)_\d+$")
NODE_SUFFIXES = [
    "pin_header_1x04_2.54mm_male_vertical",
    "rx_tbs_crossfire_nano_rx",
    "rx_tbs_crossfire_diversity_nano_rx",
    "rx_radiomaster_rp1_v2",
    "rx_radiomaster_rp3_v2",
    "rx_radiomaster_rp4td",
]


def is_generated_model(g, node) -> bool:
    for ci in node.children or []:
        ch = g.nodes[ci]
        if ch.mesh is not None and NAME_RE.match(g.meshes[ch.mesh].name or ""):
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("glb", nargs="?", default=os.path.join(ROOT, "exports", "demo-board.glb"))
    ap.add_argument("--ref", default="J8", help="footprint reference used on the board (default: J8)")
    ap.add_argument("--prefix", default="", help="optional node-name prefix, e.g. MYCARRIER_")
    args = ap.parse_args()

    g = GLTF2().load(args.glb)
    model_i = 0
    renamed = []

    def visit(idx: int):
        nonlocal model_i
        node = g.nodes[idx]
        name = node.name or ""
        if name == args.ref and is_generated_model(g, node):
            if model_i < len(NODE_SUFFIXES):
                node.name = f"{args.prefix}{args.ref}__{NODE_SUFFIXES[model_i]}"
                renamed.append(node.name)
            model_i += 1
        for ch in node.children or []:
            visit(ch)

    for r in g.scenes[g.scene].nodes:
        visit(r)
    g.save_binary(args.glb)
    print(f"renamed receiver-bay nodes in {os.path.basename(args.glb)} ({model_i} generated models):")
    for n in renamed:
        print("  ", n)
    if model_i != len(NODE_SUFFIXES):
        print(f"WARNING: expected {len(NODE_SUFFIXES)} generated dock models, found {model_i}")


if __name__ == "__main__":
    main()
