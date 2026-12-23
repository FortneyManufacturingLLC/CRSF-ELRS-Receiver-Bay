# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Coloured-XCAF STEP writer shared by the receiver-bay model generator.

Adapted from the CM5 AIO V1 mechanical generator (Fortney Manufacturing LLC).
Requires build123d / OCP.  Solids are accumulated in model millimetres and written
as a STEP file with per-face colours that KiCad's 3D importer and GLB exporter read.
"""
from __future__ import annotations

import os
import re

from build123d import (
    Align,
    Box,
    Cylinder,
    Location,
    RegularPolygon,
    Rotation,
    extrude,
)
from OCP.Quantity import Quantity_Color, Quantity_TOC_RGB
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.XCAFDoc import XCAFDoc_ColorSurf, XCAFDoc_DocumentTool


# --------------------------------------------------------------------------- coloured STEP writer
class StepBuilder:
    """Accumulates coloured solids (mm, top-side model frame x = footprint fx,
    y = -footprint fy, z = height above the board) and writes a coloured STEP."""

    def __init__(self):
        self.items: list[tuple[object, tuple, str]] = []

    def add(self, shape, color, name="part"):
        self.items.append((shape, color, name))

    def box(self, x0, x1, y0, y1, z0, z1, color):
        size = (abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))
        loc = Location(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0))
        self.add(loc * Box(*size), color, "box")

    def cyl(self, cx, cy, z0, z1, r, color, sides: int | None = None):
        """Cylinder/prism along +Z."""
        h = abs(z1 - z0)
        base = self._prism(r, h, sides)
        self.add(Location((cx, cy, min(z0, z1))) * base, color, "cyl")

    def cyl_y(self, cx, zc, y0, y1, r, color, sides: int | None = None):
        """Cylinder/prism along +Y (model frame) at (x = cx, z = zc)."""
        h = abs(y1 - y0)
        base = self._prism(r, h, sides)
        shape = Location((cx, min(y0, y1), zc)) * Rotation(-90, 0, 0) * base
        self.add(shape, color, "cyl_y")

    @staticmethod
    def _prism(r, h, sides):
        if sides:
            return extrude(RegularPolygon(r, sides), h)
        return Cylinder(r, h, align=(Align.CENTER, Align.CENTER, Align.MIN))

    def save(self, path):
        doc = TDocStd_Document(TCollection_ExtendedString("MDTV-XCAF"))
        st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
        ct = XCAFDoc_DocumentTool.ColorTool_s(doc.Main())
        for i, (shape, rgb, name) in enumerate(self.items):
            col = Quantity_Color(float(rgb[0]), float(rgb[1]), float(rgb[2]), Quantity_TOC_RGB)
            solids = list(shape.solids()) or [shape]
            for j, solid in enumerate(solids):
                lbl = st.AddShape(solid.wrapped, False)
                TDataStd_Name.Set_s(lbl, TCollection_ExtendedString(f"{name}_{i}_{j}"))
                ct.SetColor(lbl, col, XCAFDoc_ColorSurf)
                # Per-face sub-shape colours: KiCad's STEP importer reads OVER_RIDING_STYLED_ITEM
                # colours on faces (solid-level colours alone are ignored and render white).
                for face in solid.faces():
                    sub = st.AddSubShape(lbl, face.wrapped)
                    if sub is None or sub.IsNull():
                        continue
                    ct.SetColor(sub, col, XCAFDoc_ColorSurf)
                    ct.SetColor(face.wrapped, col, XCAFDoc_ColorSurf)
        st.UpdateAssemblies()
        writer = STEPCAFControl_Writer()
        writer.SetColorMode(True)
        writer.SetNameMode(True)
        if not writer.Transfer(doc, STEPControl_AsIs):
            raise RuntimeError("STEP transfer failed for " + path)
        status = writer.Write(path)
        expand_step_face_colors(path)
        print("wrote", os.path.basename(path), f"({len(self.items)} solids, status={status})")


def expand_step_face_colors(path):
    """KiCad's STEP colour reader only honours STYLED_ITEM colours attached to faces.
    The XCAF writer emits one STYLED_ITEM per solid (MANIFOLD_SOLID_BREP); expand each
    such style onto all faces of that solid's CLOSED_SHELL and list the face styles in
    the MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION instead."""
    import re
    with open(path, encoding="utf-8") as f:
        s = f.read()
    styled = {int(m.group(1)): (int(m.group(2)), int(m.group(3)))
              for m in re.finditer(r"#(\d+)\s*=\s*STYLED_ITEM\('color',\(#(\d+)\),#(\d+)\);", s)}
    solid_shell = {int(m.group(1)): int(m.group(2))
                   for m in re.finditer(r"#(\d+)\s*=\s*MANIFOLD_SOLID_BREP\('[^']*',#(\d+)\);", s)}
    shell_faces = {int(m.group(1)): [int(x) for x in re.findall(r"#(\d+)", m.group(2))]
                   for m in re.finditer(r"#(\d+)\s*=\s*CLOSED_SHELL\('[^']*',\(([^)]*)\)\);", s)}
    next_id = max(int(x) for x in re.findall(r"^#(\d+)\s*=", s, re.M)) + 1
    new_entities = []
    face_style = {}

    def face_items(solid, style):
        faces = shell_faces.get(solid_shell.get(solid), [])
        if not faces:
            return []
        key = (solid, style)
        if key not in face_style:
            ids = []
            nonlocal next_id
            for face in faces:
                ids.append(next_id)
                new_entities.append(f"#{next_id} = STYLED_ITEM('color',(#{style}),#{face});")
                next_id += 1
            face_style[key] = ids
        return face_style[key]

    def repl(m):
        items = [int(x) for x in re.findall(r"#(\d+)", m.group(2))]
        out = []
        seen_faces = set()
        for it in items:
            if it in styled and styled[it][1] in solid_shell:
                solid, style = styled[it][1], styled[it][0]
                for nid in face_items(solid, style):
                    if nid not in seen_faces:
                        seen_faces.add(nid)
                        out.append(nid)
            else:
                out.append(it)
        return m.group(1) + ",".join(f"#{x}" for x in out) + ");"

    s = re.sub(
        r"(#\d+\s*=\s*MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION\('',\()([^)]*)(\),#\d+\);)",
        repl, s, flags=re.S)
    if new_entities:
        idx = s.rfind("ENDSEC;")
        s = s[:idx] + "\n".join(new_entities) + "\n" + s[idx:]
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(s)
