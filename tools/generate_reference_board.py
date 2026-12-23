# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Generate the optional reference-board GLB shown in the browser viewer.

The model represents the 42 x 50 mm demo carrier coupon and the CRSF/ELRS receiver-bay
footprint in the same docked coordinate frame as ``models/receiver-bodies.glb``:

* X right, Y up (0 = carrier PCB top surface), Z towards the pad/header side of the dock;
* header pin row at (X 0, Z +2.4 mm); receiver CRSF pad edges at Z = 0;
* demo PCB spans X -21..+21 mm, Z -27.6..+22.4 mm, 1.6 mm thick below Y = 0;
* footprint pads: 1.7 mm PTH lands, 1.0 mm holes, pin 1 rectangular at X -3.81 mm;
 * hard F.CrtYd courtyard: header only, X -5.70..+5.70 mm, Z +0.50..+4.30 mm (cyan outline);
 * composite receiver overhang silkscreen: exact union of the five docked receiver PCB outlines,
   X -11.54..+8.15 mm, Z -21.62..+3.35 mm (white outline; top edge stops at the header silk);
* header silkscreen outline and pin-1 tick (white).

Output: ``models/reference-board.glb`` (CERN-OHL-S-2.0 hardware data; generator is
GPL-3.0-only).  Pure Python + numpy + pygltflib; no CAD kernel required.
"""
from __future__ import annotations

import math
import os
import sys
from collections import defaultdict

import numpy as np
from pygltflib import (
    GLTF2, Accessor, Asset, Attributes, Buffer, BufferView, Material, Mesh, Node,
    PbrMetallicRoughness, Primitive, Scene,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "models", "reference-board.glb")

# overlay-frame constants (mm)
HEADER_GAP = 2.4
BOARD_X0, BOARD_X1 = -21.0, 21.0
BOARD_Z0, BOARD_Z1 = -27.6, 22.4  # includes +2.4 mm overlay shift
BOARD_T = 1.6
PAD_XS = [-3.81, -1.27, 1.27, 3.81]
MOUNT_HOLES = [(-16.5, -23.1), (16.5, -23.1), (-16.5, 17.9), (16.5, 17.9)]

# linear RGB
PCB_GREEN = (0.055, 0.155, 0.105)
PCB_EDGE = (0.10, 0.10, 0.09)
HOLE_DARK = (0.006, 0.007, 0.008)
PAD_GOLD = (0.80, 0.58, 0.19)
SILK_WHITE = (0.84, 0.84, 0.80)
COURTYARD_CYAN = (0.06, 0.72, 0.88)


class BoardBuilder:
    """Accumulates colored triangle soup grouped into top-level nodes."""

    def __init__(self):
        self.nodes = defaultdict(lambda: defaultdict(list))  # node -> rgb -> [(pts, norms)]

    def _add(self, node, rgb, pts, normals):
        self.nodes[node][tuple(round(float(c), 4) for c in rgb)].append(
            (np.asarray(pts, dtype=np.float64), np.asarray(normals, dtype=np.float64))
        )

    def box(self, node, x0, x1, y0, y1, z0, z1, rgb):
        if x0 > x1: x0, x1 = x1, x0
        if y0 > y1: y0, y1 = y1, y0
        if z0 > z1: z0, z1 = z1, z0
        v = np.array([
            [x0, y0, z0], [x1, y0, z0], [x1, y1, z0], [x0, y1, z0],
            [x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1],
        ], dtype=np.float64)
        quads = [
            ((0, 3, 2, 1), (0, 0, -1)), ((4, 5, 6, 7), (0, 0, 1)),
            ((0, 4, 7, 3), (-1, 0, 0)), ((1, 2, 6, 5), (1, 0, 0)),
            ((0, 1, 5, 4), (0, -1, 0)), ((3, 7, 6, 2), (0, 1, 0)),
        ]
        for (a, b, c, d), n in quads:
            pts = np.array([v[a], v[b], v[c], v[a], v[c], v[d]])
            nr = np.tile(np.array(n, dtype=np.float64), (6, 1))
            self._add(node, rgb, pts, nr)

    def cylinder(self, node, cx, cz, y0, y1, r, rgb, sides=24):
        """Vertical cylinder/disc along Y at (X=cx, Z=cz)."""
        if y0 > y1: y0, y1 = y1, y0
        ang = [2 * math.pi * i / sides for i in range(sides + 1)]
        ring = [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in ang]
        # side
        for i in range(sides):
            (x0, z0), (x1, z1) = ring[i], ring[i + 1]
            a0 = math.atan2(z0 - cz, x0 - cx); a1 = math.atan2(z1 - cz, x1 - cx)
            n0 = (math.cos(a0), 0.0, math.sin(a0)); n1 = (math.cos(a1), 0.0, math.sin(a1))
            pts = np.array([[x0, y0, z0], [x1, y0, z1], [x1, y1, z1], [x0, y0, z0], [x1, y1, z1], [x0, y1, z0]])
            nrm = np.array([n0, n1, n1, n0, n1, n0])
            self._add(node, rgb, pts, nrm)
        # top & bottom fans
        for yy, ny in ((y1, 1.0), (y0, -1.0)):
            for i in range(sides):
                pts = np.array([[cx, yy, cz], [ring[i][0], yy, ring[i][1]], [ring[i + 1][0], yy, ring[i + 1][1]]])
                nrm = np.tile(np.array([0.0, ny, 0.0]), (3, 1))
                self._add(node, rgb, pts, nrm)

    def bar_x(self, node, x0, x1, z, width, y0, y1, rgb):
        self.box(node, x0, x1, y0, y1, z - width / 2, z + width / 2, rgb)

    def bar_z(self, node, z0, z1, x, width, y0, y1, rgb):
        self.box(node, x - width / 2, x + width / 2, y0, y1, z0, z1, rgb)


def build() -> BoardBuilder:
    b = BoardBuilder()

    # ---- PCB substrate (42 x 50 x 1.6 mm, top at Y = 0) ----
    b.box("reference_board_pcb", BOARD_X0, BOARD_X1, -BOARD_T, 0.0, BOARD_Z0, BOARD_Z1, PCB_GREEN)
    # subtle darker edge strip at the bottom to read board thickness
    b.box("reference_board_pcb", BOARD_X0, BOARD_X1, -BOARD_T - 0.12, -BOARD_T, BOARD_Z0, BOARD_Z1, PCB_EDGE)

    # ---- M3 NPTH mounting holes: dark bores with thin solder-mask rim ----
    for hx, hz in MOUNT_HOLES:
        b.cylinder("reference_board_holes", hx, hz, 0.0, 0.035, 1.60, HOLE_DARK, sides=32)
        b.cylinder("reference_board_holes", hx, hz, 0.0, 0.020, 1.95, (0.04, 0.10, 0.07), sides=32)
        b.cylinder("reference_board_holes", hx, hz, 0.0, 0.045, 1.60, HOLE_DARK, sides=32)

    # ---- J8 header footprint pads: 1.7 mm lands, 1.0 mm drills, pin 1 rectangular ----
    pz = HEADER_GAP
    ptop = 0.09
    # pin 1: square land
    b.box("reference_footprint_pads", PAD_XS[0] - 0.85, PAD_XS[0] + 0.85, 0.0, ptop, pz - 0.85, pz + 0.85, PAD_GOLD)
    b.cylinder("reference_footprint_pads", PAD_XS[0], pz, ptop, ptop + 0.02, 0.50, HOLE_DARK, sides=24)
    # pins 2-4: circular lands
    for x in PAD_XS[1:]:
        b.cylinder("reference_footprint_pads", x, pz, 0.0, ptop, 0.85, PAD_GOLD, sides=28)
        b.cylinder("reference_footprint_pads", x, pz, ptop, ptop + 0.02, 0.50, HOLE_DARK, sides=24)
    # small annular ring / pad highlights at top for readability
    for x in PAD_XS[1:]:
        b.cylinder("reference_footprint_pads", x, pz, ptop - 0.005, ptop + 0.015, 0.66, (0.86, 0.66, 0.26), sides=28)
        b.cylinder("reference_footprint_pads", x, pz, ptop + 0.015, ptop + 0.03, 0.50, HOLE_DARK, sides=24)
    b.box("reference_footprint_pads", PAD_XS[0] - 0.66, PAD_XS[0] + 0.66, ptop - 0.005, ptop + 0.015,
          pz - 0.66, pz + 0.66, (0.86, 0.66, 0.26))
    b.box("reference_footprint_pads", PAD_XS[0] - 0.50, PAD_XS[0] + 0.50, ptop + 0.015, ptop + 0.03,
          pz - 0.50, pz + 0.50, HOLE_DARK)

    # ---- J8 silkscreen: header outline + pin-1 tick + composite receiver overhang ----
    sy0, sy1 = 0.045, 0.065
    sx, sy = 5.45, 1.65
    hx0, hx1 = -sx, sx
    hz0, hz1 = pz - sy, pz + sy
    w = 0.12
    b.bar_x("reference_footprint_silkscreen", hx0, hx1, hz0, w, sy0, sy1, SILK_WHITE)
    b.bar_x("reference_footprint_silkscreen", hx0, hx1, hz1, w, sy0, sy1, SILK_WHITE)
    b.bar_z("reference_footprint_silkscreen", hz0, hz1, hx0, w, sy0, sy1, SILK_WHITE)
    b.bar_z("reference_footprint_silkscreen", hz0, hz1, hx1, w, sy0, sy1, SILK_WHITE)
    # pin-1 tick outside the pin-1 corner (local -5.25..-4.60, y -1.95 -> overlay Z +0.45)
    b.bar_x("reference_footprint_silkscreen", -5.25, -4.60, pz - 1.95, 0.18, sy0, sy1, SILK_WHITE)
    b.bar_z("reference_footprint_silkscreen", pz - 1.95, pz - 1.55, -5.25, 0.18, sy0, sy1, SILK_WHITE)
    # composite receiver overhang (soft): exact union of the five docked PCB outlines
    rx0, rx1 = -11.54, 8.15
    rz0, rz1 = pz - 24.02, pz + 0.95
    b.bar_x("reference_footprint_silkscreen", rx0, rx1, rz0, w, sy0, sy1, SILK_WHITE)
    b.bar_z("reference_footprint_silkscreen", rz0, rz1, rx0, w, sy0, sy1, SILK_WHITE)
    b.bar_z("reference_footprint_silkscreen", rz0, rz1, rx1, w, sy0, sy1, SILK_WHITE)
    b.bar_x("reference_footprint_silkscreen", rx0, -sx, rz1, w, sy0, sy1, SILK_WHITE)
    b.bar_x("reference_footprint_silkscreen", sx, rx1, rz1, w, sy0, sy1, SILK_WHITE)

    # ---- J8 hard courtyard: header only, local X -5.70..+5.70, y -1.90..+1.90 -> overlay Z +0.50..+4.30 ----
    cy0, cy1 = 0.070, 0.095
    cx0, cx1 = -5.70, 5.70
    cz0, cz1 = pz - 1.90, pz + 1.90
    cw = 0.16
    b.bar_x("reference_footprint_courtyard", cx0, cx1, cz0, cw, cy0, cy1, COURTYARD_CYAN)
    b.bar_x("reference_footprint_courtyard", cx0, cx1, cz1, cw, cy0, cy1, COURTYARD_CYAN)
    b.bar_z("reference_footprint_courtyard", cz0, cz1, cx0, cw, cy0, cy1, COURTYARD_CYAN)
    b.bar_z("reference_footprint_courtyard", cz0, cz1, cx1, cw, cy0, cy1, COURTYARD_CYAN)
    return b


def material_props(rgb):
    r, g, b = rgb
    if rgb == PAD_GOLD or (r > 0.5 and g > 0.35 and b < 0.35):
        metal, rough = 0.78, 0.32
    elif rgb == COURTYARD_CYAN or rgb == SILK_WHITE:
        metal, rough = 0.0, 0.75
    elif max(rgb) < 0.08:
        metal, rough = 0.02, 0.65
    else:
        metal, rough = 0.05, 0.60
    return metal, rough


def write_glb(builder: BoardBuilder, path: str):
    g = GLTF2()
    blob = bytearray()
    mat_index = {}

    def add_view(data, target=34962):
        while len(blob) % 4:
            blob.append(0)
        off = len(blob)
        blob.extend(data)
        g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
        return len(g.bufferViews) - 1

    def add_material(rgb):
        if rgb not in mat_index:
            metal, rough = material_props(rgb)
            g.materials.append(Material(
                name="ref_%02x%02x%02x" % tuple(int(round(min(1.0, max(0.0, c)) * 255)) for c in rgb),
                pbrMetallicRoughness=PbrMetallicRoughness(
                    baseColorFactor=[rgb[0], rgb[1], rgb[2], 1.0],
                    metallicFactor=metal, roughnessFactor=rough,
                ),
                doubleSided=True,
            ))
            mat_index[rgb] = len(g.materials) - 1
        return mat_index[rgb]

    children = []
    for node_name in sorted(builder.nodes):
        parts = []
        for rgb, chunks in sorted(builder.nodes[node_name].items()):
            pos = np.vstack([c[0] for c in chunks]) / 1000.0  # metres
            nrm = np.vstack([c[1] for c in chunks])
            nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
            pv = add_view(pos.astype(np.float32).tobytes())
            nv = add_view(nrm.astype(np.float32).tobytes())
            g.accessors.append(Accessor(
                bufferView=pv, componentType=5126, count=len(pos), type="VEC3",
                min=[float(v) for v in pos.min(axis=0)], max=[float(v) for v in pos.max(axis=0)],
            ))
            g.accessors.append(Accessor(bufferView=nv, componentType=5126, count=len(nrm), type="VEC3"))
            g.meshes.append(Mesh(name=f"{node_name}__mat", primitives=[Primitive(
                attributes=Attributes(POSITION=len(g.accessors) - 2, NORMAL=len(g.accessors) - 1),
                material=add_material(rgb), mode=4,
            )]))
            g.nodes.append(Node(name=f"{node_name}__part", mesh=len(g.meshes) - 1))
            parts.append(len(g.nodes) - 1)
        g.nodes.append(Node(name=node_name, children=parts))
        children.append(len(g.nodes) - 1)

    g.nodes.append(Node(name="ReferenceBoard", children=children))
    g.scenes.append(Scene(name="reference_board", nodes=[len(g.nodes) - 1]))
    g.scene = 0
    g.assets = [Asset(version="2.0", generator="CRSF-ELRS-Receiver-Bay tools/generate_reference_board.py")]
    g.buffers = [Buffer(byteLength=len(blob))]
    g.set_binary_blob(bytes(blob))
    g.save_binary(path)
    print("wrote", os.path.relpath(path, ROOT), f"({len(blob) / 1e6:.2f} MB, {len(children)} top-level nodes)")


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    write_glb(build(), OUT)


if __name__ == "__main__":
    main()
