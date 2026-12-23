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

BG = (244, 246, 248)
CARD = (255, 255, 255)
INK = (27, 39, 53)
MUTED = (93, 106, 122)
NAVY = (25, 69, 125)
SILVER = (188, 196, 204)
SILVER_LIGHT = (221, 227, 233)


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


def draw_tag(dr, x, y, text, kind):
    palette = {
        "navy": ((25, 69, 125), (255, 255, 255)),
        "silver": ((221, 227, 233), (25, 69, 125)),
    }
    bg, fg = palette.get(kind, palette["navy"])
    f = font(11, True)
    tw = dr.textlength(text, font=f)
    dr.rounded_rectangle([x, y, x + tw + 20, y + 24], radius=12, fill=bg)
    dr.text((x + 10, y + 5), text, font=f, fill=fg)
    return tw + 20


def main():
    with open(CATALOG, encoding="utf-8") as f:
        cat = json.load(f)
    slugs = list(cat["receivers"].keys())

    M, GAP, HEADER = 24, 18, 118
    CARD_W, CARD_H = 632, 670
    W = 3 * CARD_W + 2 * GAP + 2 * M
    H = HEADER + 18 + 2 * CARD_H + GAP + M
    canvas = Image.new("RGB", (W, H), BG)
    dr = ImageDraw.Draw(canvas)

    # ---- header band ----
    dr.rectangle([0, 0, W, HEADER], fill=NAVY)
    # official FortneyMFG wordmark (white), kept at its native aspect ratio
    wm_path = os.path.join(ROOT, "docs", "assets", "fortneymfg-wordmark-white.png")
    if os.path.exists(wm_path):
        wm = Image.open(wm_path).convert("RGBA")
        wm_h = 34
        wm_w = round(wm.width * wm_h / wm.height)
        wm = wm.resize((wm_w, wm_h), Image.LANCZOS)
        canvas.paste(wm, (36, 18), wm)
        tx0 = 36 + wm_w + 30
    else:
        tx0 = 36
    dr.line([tx0 - 16, 16, tx0 - 16, 52], fill=SILVER, width=1)
    dr.text((tx0, 20), "CRSF / ELRS Receiver Bay", font=font(27, True), fill=(255, 255, 255))
    dr.text((tx0, 52), "KiCad 8 footprint + 3D receiver overlays", font=font(13), fill=SILVER)
    dr.text((40, 76), "Five receivers. One 1x4 - 2.54 mm male header. Pad-aligned, spacer-seated, toggleable.",
            font=font(14), fill=SILVER_LIGHT)
    f1 = font(11, True)
    t1 = "OPEN HARDWARE  /  CERN-OHL-S-2.0"
    dr.text((W - 34 - dr.textlength(t1, font=f1), 31), t1, font=f1, fill=SILVER_LIGHT)
    f2 = font(11)
    t2 = "FORTNEY MANUFACTURING LLC"
    dr.text((W - 34 - dr.textlength(t2, font=f2), 51), t2, font=f2, fill=SILVER)
    dr.rectangle([0, HEADER - 4, W, HEADER], fill=SILVER)

    # quiet blueprint grid on the body
    for gx in range(20, W, 40):
        dr.line([gx, HEADER + 1, gx, H], fill=(231, 235, 240), width=1)
    for gy in range(HEADER + 28, H, 40):
        dr.line([0, gy, W, gy], fill=(231, 235, 240), width=1)

    cells = []
    img_w, img_h = CARD_W - 24, CARD_H - 86
    for slug in slugs:
        c = cat["receivers"][slug]
        tris, cols_ = load_world_glb(os.path.join(RX_DIR, slug + ".glb"))
        img, _ = render(tris, cols_, "58,44", img_w, img_h, top_margin=8, bg=CARD)
        sub = f"{c['width']} x {c['length']} x {c['thickness']} mm  |  {c['antennas']} antenna" + ("s" if c["antennas"] > 1 else "") + f"  |  {c['manufacturer']}"
        tag, kind = ("THROUGH-HOLE", "navy") if c["pad_holes"] else ("EDGE PADS", "silver")
        cells.append((img, c["name"], sub, tag, kind))
    tris, cols_ = load_world_glb(os.path.join(RX_DIR, "receiver-bodies.glb"))
    img, _ = render(tris, cols_, "90,88", img_w, img_h, top_margin=8, bg=CARD)
    cells.append((img, "All five bodies + 1x4 header (docked)", "PCB undersides on black spacer; holes take pins; solid pads touch pin faces", "OVERLAY", "silver"))

    for i, (img, title, sub, tag, kind) in enumerate(cells):
        x = M + (i % 3) * (CARD_W + GAP)
        y = HEADER + 18 + (i // 3) * (CARD_H + GAP)
        # flat card with silver border, navy header tick
        dr.rounded_rectangle([x, y, x + CARD_W, y + CARD_H], radius=4, fill=CARD, outline=(205, 214, 224), width=1)
        dr.rectangle([x, y + 16, x + 4, y + 62], fill=NAVY if kind == "navy" else SILVER)
        dr.text((x + 24, y + 17), title, font=font(19, True), fill=INK)
        dr.text((x + 24, y + 45), sub, font=font(13), fill=MUTED)
        # accent underline
        dr.rectangle([x + 24, y + 66, x + 68, y + 68], fill=NAVY if kind == "navy" else SILVER)
        # right-aligned tag
        f = font(11, True)
        tw = dr.textlength(tag, font=f) + 20
        draw_tag(dr, x + CARD_W - 20 - tw, y + 16, tag, kind)
        canvas.paste(img, (x + 12, y + 78))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    canvas.save(OUT, optimize=True)
    print("wrote", os.path.relpath(OUT, ROOT), canvas.size)


if __name__ == "__main__":
    main()
