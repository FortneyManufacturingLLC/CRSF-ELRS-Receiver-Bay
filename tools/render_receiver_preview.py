# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Render the receiver-body lineup figure used in the README and docs.

Uses the small Z-up GLB rasterizer in ``tools/glb_render.py`` on the standalone
Y-up GLBs in ``models/``.  Run with a Python that has numpy, pygltflib and Pillow::

    python tools/render_receiver_preview.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from pygltflib import GLTF2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from glb_render import node_matrix, read_accessor, render  # noqa: E402

RX_DIR = os.path.join(ROOT, "models")
OUT = os.path.join(ROOT, "docs", "images", "receiver-bodies.png")
CATALOG = os.path.join(RX_DIR, "receiver_catalog.json")


def load_world_glb(path):
    """Load our Y-up GLB into the renderer's Z-up world (mm)."""
    g = GLTF2().load(path)
    blob = g.binary_blob()
    mats = []
    for m in g.materials:
        pbr = m.pbrMetallicRoughness
        mats.append(pbr.baseColorFactor if pbr is not None and pbr.baseColorFactor else [0.8, 0.8, 0.8, 1.0])
    tris, cols = [], []

    def visit(idx, parent):
        n = g.nodes[idx]
        w = parent @ node_matrix(n)
        if n.mesh is not None:
            for pr in g.meshes[n.mesh].primitives:
                if pr.mode not in (None, 4):
                    continue
                pos = read_accessor(g, blob, pr.attributes.POSITION)
                if pr.indices is not None:
                    ind = read_accessor(g, blob, pr.indices).reshape(-1)
                else:
                    ind = np.arange(len(pos))
                ind = ind[:(len(ind) // 3) * 3].reshape(-1, 3)
                p = pos @ w[:3, :3].T + w[:3, 3]
                # glTF (x right, y height, z towards viewer) -> world X=x, Y=-z, Z=height
                q = np.column_stack((p[:, 0], -p[:, 2], p[:, 1])) * 1000.0
                c = mats[pr.material] if pr.material is not None else [0.8, 0.8, 0.8, 1.0]
                tris.append(q[ind])
                cols.append(np.tile(np.array(c[:3], dtype=np.float64), (len(ind), 1)))
        for ch in n.children or []:
            visit(ch, w)

    for r in g.scenes[g.scene].nodes:
        visit(r, np.eye(4))
    return np.concatenate(tris), np.concatenate(cols)


def font(size, bold=False):
    for name in (["C:/Windows/Fonts/segoeuib.ttf"] if bold else ["C:/Windows/Fonts/segoeui.ttf"]):
        try:
            return ImageFont.truetype(name, size)
        except Exception:
            pass
    return ImageFont.load_default()


def main():
    with open(CATALOG, encoding="utf-8") as f:
        cat = json.load(f)
    slugs = list(cat["receivers"].keys())
    W, H = 640, 680
    header = 88
    cols, rows = 3, 2
    canvas = Image.new("RGB", (cols * W, header + rows * H), (244, 245, 247))
    dr = ImageDraw.Draw(canvas)
    dr.text((26, 16), "CRSF / ELRS receiver bodies - shared dock overlay", font=font(27, True), fill=(32, 38, 48))
    dr.text((26, 52), "TBS Crossfire Nano RX & Diversity Nano RX | RadioMaster RP1 V2, RP3 V2, RP4TD  -  docked to a 1x4 2.54 mm male header  -  Fortney Manufacturing LLC  -  CERN-OHL-S-2.0",
            font=font(15), fill=(88, 96, 108))

    cells = []
    for slug in slugs:
        tris, cols_ = load_world_glb(os.path.join(RX_DIR, slug + ".glb"))
        img, _ = render(tris, cols_, "58,44", W, H, top_margin=6, bg=(244, 245, 247))
        cells.append((slug, img, cat["receivers"][slug]["name"], f"{cat['receivers'][slug]['width']} x {cat['receivers'][slug]['length']} x {cat['receivers'][slug]['thickness']} mm  |  {cat['receivers'][slug]['antennas']} antenna" + ("s" if cat["receivers"][slug]["antennas"] > 1 else "")))
    tris, cols_ = load_world_glb(os.path.join(RX_DIR, "receiver-bodies.glb"))
    img, _ = render(tris, cols_, "90,88", W, H, top_margin=6, bg=(244, 245, 247))
    cells.append(("Overlay", img, "All five bodies + 1x4 header (pad-aligned)", "all PCBs rest on the black header spacer; hole pads take pins 1..4; solid-pad bodies shift 1.27 mm so pins sit beside pads"))

    for i, (_slug, img, title, sub) in enumerate(cells):
        x = (i % cols) * W
        y = header + (i // cols) * H
        # thin card border
        dr.rectangle([x + 8, y + 6, x + W - 8, y + H - 8], outline=(219, 224, 232), width=1, fill=(247, 248, 250))
        # paste cropped image area (leave 70 px label bar at top)
        inner = img.crop((0, 6, W, H))
        canvas.paste(inner, (x, y + 62))
        dr.text((x + 22, y + 14), title, font=font(19, True), fill=(30, 38, 50))
        dr.text((x + 22, y + 39), sub, font=font(13), fill=(96, 106, 120))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas.save(OUT)
    print("wrote", os.path.relpath(OUT, ROOT), canvas.size)


if __name__ == "__main__":
    main()
