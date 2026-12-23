# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Small pure-Python orthographic GLB rasterizer shared by the receiver preview tool.

Adapted from the CM5 AIO V1 preview renderer (Fortney Manufacturing LLC).
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

COMP_DTYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NUM_COMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read_accessor(g, blob, idx):
    a = g.accessors[idx]
    bv = g.bufferViews[a.bufferView]
    dtype = np.dtype(COMP_DTYPE[a.componentType])
    n = NUM_COMP[a.type]
    start = (bv.byteOffset or 0) + (a.byteOffset or 0)
    stride = bv.byteStride or dtype.itemsize * n
    if stride == dtype.itemsize * n:
        arr = np.frombuffer(blob, dtype=dtype, count=a.count * n, offset=start).reshape(a.count, n)
    else:
        arr = np.stack([np.frombuffer(blob, dtype=dtype, count=n, offset=start + i * stride) for i in range(a.count)])
    return arr.astype(np.float64) if a.componentType == 5126 else arr.astype(np.int64)


def quat_to_mat(q):
    x, y, z, w = q
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 0],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 0],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y), 0],
        [0, 0, 0, 1],
    ])


def node_matrix(node):
    if node.matrix:
        return np.array(node.matrix, dtype=np.float64).reshape(4, 4).T
    m = np.eye(4)
    if node.scale:
        m = np.diag(list(node.scale) + [1.0]) @ m
    if node.rotation:
        m = quat_to_mat(node.rotation) @ m
    if node.translation:
        t = np.eye(4)
        t[:3, 3] = node.translation
        m = t @ m
    return m




def make_view(name):
    """Return (eye, right, up) in world coordinates (X right, Y north/up, Z up)."""
    # Azimuth measured from +X toward -Y (north); elevation above the horizon.
    presets = {
        "top": (58.0, 34.0),        # dry/right corner, looking down at the top face
        "top_left": (122.0, 34.0),  # wet/left corner, looking down at the top face
        "bottom": (-122.0, -34.0),  # wet/left corner, looking up at the bottom face
        "bottom_right": (-58.0, -34.0),
        "front": (-90.0, 10.0),
    }
    if "," in name:
        az, el = (float(x) for x in name.split(","))
    else:
        az, el = presets[name]
    az_r, el_r = math.radians(az), math.radians(el)
    e = np.array([math.cos(el_r) * math.cos(az_r), math.cos(el_r) * math.sin(az_r), math.sin(el_r)])
    zup = np.array([0.0, 0.0, 1.0])
    f = -e
    r = np.cross(f, zup)
    if np.linalg.norm(r) < 1e-6:
        r = np.array([1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    return e, r, u


def _rasterize(pick, px, py, near, tri_col, W, H, img, zbuf):
    x0s = np.floor(px.min(axis=1)).astype(np.int32)
    x1s = np.ceil(px.max(axis=1)).astype(np.int32)
    y0s = np.floor(py.min(axis=1)).astype(np.int32)
    y1s = np.ceil(py.max(axis=1)).astype(np.int32)
    for i in pick:
        xa = max(0, int(x0s[i])); xb = min(W - 1, int(x1s[i]))
        ya = max(0, int(y0s[i])); yb = min(H - 1, int(y1s[i]))
        if xa > xb or ya > yb:
            continue
        x0, x1, x2 = px[i]
        y0, y1, y2 = py[i]
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9:
            continue
        inv = 1.0 / den
        xs = np.arange(xa, xb + 1, dtype=np.float32)
        ys = np.arange(ya, yb + 1, dtype=np.float32)
        w0 = ((y1 - y2) * (xs[None, :] - x2) + (x2 - x1) * (ys[:, None] - y2)) * inv
        w1 = ((y2 - y0) * (xs[None, :] - x2) + (x0 - x2) * (ys[:, None] - y2)) * inv
        w2 = 1.0 - w0 - w1
        # small tolerance so shared edges do not leave holes
        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not inside.any():
            continue
        nz = w0 * near[i, 0] + w1 * near[i, 1] + w2 * near[i, 2]
        sub_z = zbuf[ya:yb + 1, xa:xb + 1]
        upd = inside & (nz > sub_z)
        if not upd.any():
            continue
        sub_z[upd] = nz[upd]
        sub_img = img[ya:yb + 1, xa:xb + 1]
        sub_img[upd] = tri_col[i]


def render(tris, cols, view, width, height, top_margin=86, bg=(244, 245, 247), ghost=None):
    e, r, u = make_view(view)
    allp = tris.reshape(-1, 3)
    center = (allp.min(axis=0) + allp.max(axis=0)) / 2.0
    P = tris - center
    sx = P @ r
    sy = P @ u
    near = P @ e
    minx, maxx = sx.min(), sx.max()
    miny, maxy = sy.min(), sy.max()
    avail_w = width * 0.92
    avail_h = (height - top_margin) * 0.92
    scale = min(avail_w / (maxx - minx), avail_h / (maxy - miny))
    offx = width / 2.0 - scale * (minx + maxx) / 2.0
    offy = top_margin + (height - top_margin) / 2.0 + scale * (miny + maxy) / 2.0
    px = sx * scale + offx
    py = offy - sy * scale

    # lighting
    light = e * 0.75 + r * -0.35 + u * 0.6
    light /= np.linalg.norm(light)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(v1 - v0, v2 - v0)
    nn = np.linalg.norm(n, axis=1)
    nn[nn == 0] = 1.0
    n = n / nn[:, None]
    flip = (n @ e) < 0
    n[flip] *= -1.0
    diff = np.clip(n @ light, 0.0, 1.0)
    # two-sided shading + a little ambient and a rim/fill
    shade = 0.42 + 0.58 * diff + 0.12 * np.clip(n @ e, 0.0, 1.0)
    lin = np.clip(cols * shade[:, None], 0.0, 1.0)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1 / 2.4) - 0.055)
    tri_col = np.clip(srgb * 255.0, 0, 255).astype(np.float32)

    img = np.empty((height, width, 3), dtype=np.float32)
    img[:] = np.array(bg, dtype=np.float32)
    zbuf = np.full((height, width), -1e30, dtype=np.float32)
    W, H = width, height
    if ghost is None:
        ghost = np.zeros(len(tris), dtype=bool)
    _rasterize(range(len(tris)) if not ghost.any() else np.flatnonzero(~ghost),
               px, py, near, tri_col, W, H, img, zbuf)
    if ghost.any():
        # translucent pass for the cold plate (drawn over the opaque image so the CM5 shows through)
        g_img = np.zeros((H, W, 3), dtype=np.float32)
        g_z = np.full((H, W), -1e30, dtype=np.float32)
        _rasterize(np.flatnonzero(ghost), px, py, near, tri_col, W, H, g_img, g_z)
        # only blend where the plate is in front of the opaque geometry (i.e. viewed from below)
        hit = (g_z > -1e29) & (g_z > zbuf)
        a = 0.32
        # cool blue tint so the ghosted plate reads as a transparent cover over the CM5
        tint = np.array([0.62, 0.86, 1.12], dtype=np.float32)
        img[hit] = (1.0 - a) * img[hit] + a * np.clip(g_img[hit] * tint + 18.0, 0.0, 255.0)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), "RGB"), (e, r, u, center)


