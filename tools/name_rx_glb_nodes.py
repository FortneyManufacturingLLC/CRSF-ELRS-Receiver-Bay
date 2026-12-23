# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Name the receiver-bay models inside a KiCad-exported board GLB.

KiCad exports every 3D model of a multi-model footprint as a sibling node named after
the footprint reference (by default ``J8``).  For web inspection we want one clearly
named node per body so it can be hidden/shown independently.  This script walks the
GLB scene graph and renames the receiver-dock nodes in model order::

    J8__connector_JST_GH_4P
    J8__rx_tbs_crossfire_nano_rx
    J8__rx_tbs_crossfire_diversity_nano_rx
    J8__rx_radiomaster_rp1_v2
    J8__rx_radiomaster_rp3_v2
    J8__rx_radiomaster_rp4td

The JST-GH connector is recognised by its official model mesh name; the five generated
bodies are recognised by their StepBuilder mesh names and matched in footprint order.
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
RX_SLUGS = [
    "tbs_crossfire_nano_rx",
    "tbs_crossfire_diversity_nano_rx",
    "radiomaster_rp1_v2",
    "radiomaster_rp3_v2",
    "radiomaster_rp4td",
]


def is_generated_model(g, node) -> bool:
    for ci in node.children or []:
        ch = g.nodes[ci]
        if ch.mesh is not None and NAME_RE.match(g.meshes[ch.mesh].name or ""):
            return True
    return False


def is_connector_model(g, node) -> bool:
    for ci in node.children or []:
        ch = g.nodes[ci]
        if ch.mesh is not None and "JST_SM04B" in (g.meshes[ch.mesh].name or ""):
            return True
    return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("glb", nargs="?", default=os.path.join(ROOT, "exports", "demo-board.glb"))
    ap.add_argument("--ref", default="J8", help="footprint reference used on the board (default: J8)")
    ap.add_argument("--prefix", default="", help="optional node-name prefix, e.g. MYCARRIER_")
    args = ap.parse_args()

    g = GLTF2().load(args.glb)
    rx_i = 0
    renamed = []

    def visit(idx: int):
        nonlocal rx_i
        node = g.nodes[idx]
        name = node.name or ""
        if name == args.ref:
            prefix = args.prefix + args.ref
            if is_connector_model(g, node):
                node.name = f"{prefix}__connector_JST_GH_4P"
                renamed.append(node.name)
            elif is_generated_model(g, node):
                if rx_i < len(RX_SLUGS):
                    node.name = f"{prefix}__rx_{RX_SLUGS[rx_i]}"
                    renamed.append(node.name)
                rx_i += 1
        for ch in node.children or []:
            visit(ch)

    for r in g.scenes[g.scene].nodes:
        visit(r)
    g.save_binary(args.glb)
    print(f"renamed receiver-bay nodes in {os.path.basename(args.glb)} ({rx_i} receiver bodies):")
    for n in renamed:
        print("  ", n)
    if rx_i != len(RX_SLUGS):
        print(f"WARNING: expected {len(RX_SLUGS)} generated receiver models, found {rx_i}")


if __name__ == "__main__":
    main()
