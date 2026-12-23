# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Re-apply per-solid colours of the generated receiver STEP bodies in a KiCad GLB.

KiCad 8's GLB writer does not carry the STEP colours of multi-solid generated models
(the receiver bodies export white).  ``tools/generate_receivers.py`` records the
intended linear-RGB colour of every solid in ``models/color_manifest.json``.  This
script walks the GLB node tree, finds the footprint-reference nodes in model order and
assigns materials/primitives accordingly.  The official JST-GH connector model is not
touched (KiCad exports its colours itself).

A KiCad board that uses the receiver-bay footprint (for example the demo board or
CM5 AIO V1) emits every 3D model of that footprint as a sibling node named after the
reference.  The generated receiver nodes are recognised by their StepBuilder mesh names
(``box_<i>_0``, ``poly_<i>_0``, ``cyl_<i>_0``); the connector node is skipped.

Usage::

    python tools/recolor_glb.py exports/demo-board.glb [--ref J8]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from pygltflib import GLTF2, Material, PbrMetallicRoughness

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST = os.path.join(ROOT, "models", "color_manifest.json")
NAME_RE = re.compile(r"^[A-Za-z_]+_(\d+)_\d+$")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("glb", nargs="?", default=os.path.join(ROOT, "exports", "demo-board.glb"))
    ap.add_argument("--ref", default="J8", help="footprint reference used on the board (default: J8)")
    ap.add_argument("--manifest", default=MANIFEST, help="colour manifest JSON")
    args = ap.parse_args()

    with open(args.manifest, encoding="utf-8") as f:
        manifest = json.load(f)
    model_colors = manifest.get("models", manifest)
    # Keep footprint model order: generate_receivers.py writes one entry per model.
    colorsets: list[list[list[float]]] = list(model_colors.values())

    g = GLTF2().load(args.glb)
    mat_cache: dict[tuple, int] = {}

    def material_for(rgb):
        key = tuple(round(float(c), 4) for c in rgb[:3])
        if key not in mat_cache:
            g.materials.append(Material(
                name="rx_%02x%02x%02x" % tuple(int(min(1.0, max(0.0, c)) * 255) for c in key),
                pbrMetallicRoughness=PbrMetallicRoughness(
                    baseColorFactor=[key[0], key[1], key[2], 1.0],
                    metallicFactor=0.2,
                    roughnessFactor=0.6,
                ),
            ))
            mat_cache[key] = len(g.materials) - 1
        return mat_cache[key]

    changed = 0
    model_idx = 0

    def apply_colors(node_idx: int, colors: list) -> int:
        n_changed = 0
        stack = list(g.nodes[node_idx].children or [])
        while stack:
            ci = stack.pop()
            ch = g.nodes[ci]
            if ch.mesh is not None:
                mesh = g.meshes[ch.mesh]
                m = NAME_RE.match(mesh.name or "")
                if m:
                    item = int(m.group(1))
                    if item < len(colors):
                        mi = material_for(colors[item])
                        for prim in mesh.primitives:
                            prim.material = mi
                        n_changed += 1
            stack.extend(ch.children or [])
        return n_changed

    def visit(idx: int):
        nonlocal changed, model_idx
        node = g.nodes[idx]
        name = node.name or ""
        if name == args.ref and model_idx < len(colorsets):
            direct = [g.nodes[c] for c in (node.children or [])]
            has_generated_mesh = any(
                ch.mesh is not None and NAME_RE.match(g.meshes[ch.mesh].name or "")
                for ch in direct
            )
            if has_generated_mesh:
                changed += apply_colors(idx, colorsets[model_idx])
                model_idx += 1
        for ch in node.children or []:
            visit(ch)

    for r in g.scenes[g.scene].nodes:
        visit(r)

    g.save_binary(args.glb)
    print(
        f"recolored {changed} meshes in {os.path.basename(args.glb)} "
        f"(receiver models: {model_idx}/{len(colorsets)}, reference: {args.ref})"
    )
    if model_idx != len(colorsets):
        print(f"WARNING: expected {len(colorsets)} generated receiver models under reference {args.ref}", file=sys.stderr)


if __name__ == "__main__":
    main()
