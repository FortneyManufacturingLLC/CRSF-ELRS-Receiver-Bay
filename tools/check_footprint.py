# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Validate the standalone CRSF/ELRS receiver-bay footprint, models and demo board.

Run with KiCad 8's bundled Python (needs ``pcbnew``)::

    & 'C:\\Program Files\\KiCad\\8.0\\python.exe' tools\\check_footprint.py

Checks
------
* footprint loads; four plated through-hole pads for the 1x4 2.54 mm male header at
  x = -3.81, -1.27, +1.27, +3.81 mm, y = 0, with 1.0 mm drills; pin 1 rectangular;
* six 3D model entries (1x4 header + five receiver STEP files), with model files present
  and receiver offsets equal to dock_gap + length/2;
* courtyard extents cover the 18 x 24 mm union envelope + 0.25 mm margin + 4 mm header
  handling zone;
* each STEP/GLB body exists, the generated header model matches its catalog envelope, and
  the standalone overlay GLB exposes the header node plus five named receiver nodes;
* the demo board places J8 on the top side, linked to the project footprint library, clear
  of the four M3 mounting holes and the 42 x 50 mm board edge.

A JSON copy of the result is written to ``reports/validation.json``.
"""
from __future__ import annotations

import json
import os
import re
import struct
import sys

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRETTY = os.path.join(ROOT, "CRSF-ELRS-Receiver-Bay.pretty")
FP_PATH = os.path.join(PRETTY, "CRSF_ELRS_Receiver_Bay.kicad_mod")
CATALOG = os.path.join(ROOT, "models", "receiver_catalog.json")
DEMO_PCB = os.path.join(ROOT, "CRSF-ELRS-Receiver-Bay.kicad_pcb")
REPORTS = os.path.join(ROOT, "reports")
HEADER_SLUG = "pin_header_1x04_2.54mm_male_vertical"
SLUGS = [
    "tbs_crossfire_nano_rx",
    "tbs_crossfire_diversity_nano_rx",
    "radiomaster_rp1_v2",
    "radiomaster_rp3_v2",
    "radiomaster_rp4td",
]
EXPECTED_SIGNAL = {"1": (-3.81, 0.0), "2": (-1.27, 0.0), "3": (1.27, 0.0), "4": (3.81, 0.0)}
DEMO_W, DEMO_H = 42.0, 50.0
DEMO_J8 = (21.0, 30.0)
DEMO_HOLES = [(4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5)]
HOLE_COURTYARD_R = 2.6  # MountingHole_3.2mm_M3 courtyard diameter 5.2 mm


def glb_scene_nodes(path):
    """Return the top-level sibling node names from our standalone overlay GLB."""
    data = open(path, "rb").read()
    magic, version, _length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("not a glTF 2 binary")
    jlen, jtype = struct.unpack_from("<II", data, 12)
    if jtype != 0x4E4F534A:
        raise ValueError("first GLB chunk is not JSON")
    j = json.loads(data[20:20 + jlen].decode("utf-8"))
    nodes = j["nodes"]
    wrapper = nodes[j["scenes"][j.get("scene", 0)]["nodes"][0]]
    return [nodes[c].get("name") for c in wrapper.get("children", [])]


def main():
    failures = []

    def check(ok: bool, msg: str):
        print(("PASS " if ok else "FAIL ") + msg)
        if not ok:
            failures.append(msg)

    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)
    dock = catalog["dock"]
    gap = dock["dock_gap_mm"]
    header_zone = dock["header_zone_mm"]
    half_w = dock["receiver_union_xy_mm"][0] / 2.0
    max_len = dock["receiver_union_xy_mm"][1]
    margin = dock["courtyard_margin_mm"]
    header = catalog["header"]

    # ---- footprint ----
    fp = pcbnew.FootprintLoad(PRETTY, "CRSF_ELRS_Receiver_Bay")
    check(fp is not None, "footprint loads via pcbnew.FootprintLoad")
    if fp is None:
        raise SystemExit(1)
    pads = {}
    for p in fp.Pads():
        x, y = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6
        pads.setdefault(p.GetNumber(), []).append(p)
    check(len(pads) == 4 and sorted(pads) == ["1", "2", "3", "4"], "footprint has exactly 4 pads (1x4 header)")
    for num, (ex, ey) in EXPECTED_SIGNAL.items():
        got = pads.get(num, [])
        ok = len(got) == 1
        if ok:
            p = got[0]
            px, py = p.GetPosition().x / 1e6, p.GetPosition().y / 1e6
            drill = p.GetDrillSize().x / 1e6
            ok = (abs(px - ex) <= 0.01 and abs(py - ey) <= 0.01
                  and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
                  and abs(drill - header["drill_mm"]) <= 0.01
                  and abs(p.GetSize().x / 1e6 - header["footprint_pad_mm"]) <= 0.01)
        check(ok, f"pin {num}: PTH pad at ({ex}, {ey}) mm, 1.7 mm pad, 1.0 mm drill")
    check(len(pads.get("1", [])) == 1 and pads["1"][0].GetShape() == pcbnew.PAD_SHAPE_RECT,
          "pin 1 pad is rectangular (pin-1 marker)")

    # courtyard extents parsed from F.CrtYd line endpoints
    text = open(FP_PATH, encoding="utf-8").read()
    xs, ys = [], []
    for m in re.finditer(r'\(fp_line \(start ([-\d.]+) ([-\d.]+)\) \(end ([-\d.]+) ([-\d.]+)\).*?\(layer "F\.CrtYd"\)', text, re.S):
        xs += [float(m.group(1)), float(m.group(3))]
        ys += [float(m.group(2)), float(m.group(4))]
    want_crt = (-half_w - margin, -(gap + max_len) - margin, half_w + margin, header_zone)
    got_crt = (min(xs), min(ys), max(xs), max(ys)) if xs else None
    check(got_crt is not None and all(abs(a - b) <= 0.01 for a, b in zip(got_crt, want_crt)),
          f"courtyard extents {tuple(round(v, 3) for v in want_crt)} mm (18.5 x 30.65 mm)")
    check("JST" not in text.upper() and "LCSC" not in text.upper(), "footprint text has no JST/LCSC connector references")

    # ---- 3D model entries ----
    models = fp.Models()
    check(len(models) == 6, f"footprint has 6 3D model entries (found {len(models)})")
    m0 = models[0]
    want_hdr = f"${{KIPRJMOD}}/models/{HEADER_SLUG}.step"
    check(m0.m_Filename.replace("\\", "/") == want_hdr, f"model 1 path = {want_hdr}")
    check(abs(m0.m_Offset.x) < 0.01 and abs(m0.m_Offset.y) < 0.01 and abs(m0.m_Offset.z) < 0.01,
          "1x4 header model offset is (0, 0, 0)")
    for i, slug in enumerate(SLUGS, start=1):
        cat = catalog["receivers"][slug]
        m = models[i]
        want_name = f"${{KIPRJMOD}}/models/{slug}.step"
        check(m.m_Filename.replace("\\", "/") == want_name, f"model {i + 1} path = {want_name}")
        want_off = gap + cat["length"] / 2.0
        check(abs(m.m_Offset.x) < 0.01 and abs(m.m_Offset.y - want_off) < 0.011 and abs(m.m_Offset.z) < 0.01,
              f"{slug} offset y = dock_gap + length/2 = {want_off:.3f} mm")
        check(os.path.getsize(os.path.join(ROOT, "models", slug + ".step")) > 0, f"{slug}.step exists")
        check(os.path.getsize(os.path.join(ROOT, "models", slug + ".glb")) > 0, f"models/{slug}.glb exists")
    check(os.path.getsize(os.path.join(ROOT, "models", HEADER_SLUG + ".step")) > 0, f"{HEADER_SLUG}.step exists")
    check(os.path.getsize(os.path.join(ROOT, "models", HEADER_SLUG + ".glb")) > 0, f"models/{HEADER_SLUG}.glb exists")

    # ---- catalog / GLB ----
    hb = header["bbox_mm"]
    ok = (abs((hb["x"][1] - hb["x"][0]) - header["width"]) <= 0.02
          and abs((hb["y"][1] - hb["y"][0]) - header["length"]) <= 0.02
          and abs(hb["z"][1] - header["thickness"]) <= 0.02
          and abs(hb["z"][0] + header["tail_below_pcb_mm"]) <= 0.02
          and abs((hb["z"][1] - hb["z"][0]) - (header["thickness"] + header["tail_below_pcb_mm"])) <= 0.03)
    check(ok, "1x4 header model bbox x 10.16, y 2.5, z -3.0..8.5 mm (8.5 mm above PCB, 3 mm tails)")
    check(header["pins"] == 4 and abs(header["pitch_mm"] - 2.54) < 1e-9 and header["pins_x_mm"] == [-3.81, -1.27, 1.27, 3.81],
          "header catalog: 4 pins, 2.54 mm pitch, x = -3.81 / -1.27 / +1.27 / +3.81 mm")
    nodes = glb_scene_nodes(os.path.join(ROOT, "models", "receiver-bodies.glb"))
    check(nodes == [HEADER_SLUG] + SLUGS, "standalone receiver-bodies.glb exposes header + five named receiver nodes")
    for slug in SLUGS:
        cat = catalog["receivers"][slug]
        bb = cat["bbox_mm"]
        ok = (abs((bb["x"][1] - bb["x"][0]) - cat["width"]) <= 0.02
              and abs((bb["y"][1] - bb["y"][0]) - cat["length"]) <= 0.02
              and abs(bb["z"][1] - cat["thickness"]) <= 0.02 and abs(bb["z"][0]) <= 0.02)
        check(ok, f"{slug} model bbox matches catalog envelope {cat['width']} x {cat['length']} x {cat['thickness']} mm")
        per_nodes = glb_scene_nodes(os.path.join(ROOT, "models", slug + ".glb"))
        check(per_nodes == [HEADER_SLUG, slug], f"models/{slug}.glb includes the 1x4 header node + receiver node")

    # ---- optional viewer reference board ----
    ref_glb = os.path.join(ROOT, "models", "reference-board.glb")
    ref_nodes = glb_scene_nodes(ref_glb) if os.path.exists(ref_glb) else []
    want_ref = ["reference_board_holes", "reference_board_pcb", "reference_footprint_courtyard",
                "reference_footprint_pads", "reference_footprint_silkscreen"]
    check(ref_nodes == want_ref, "models/reference-board.glb exposes PCB, holes, pads, courtyard and silkscreen nodes")
    viewer = os.path.join(ROOT, "exports", "receiver-bay-viewer.html")
    pages = os.path.join(ROOT, "docs", "index.html")
    if os.path.exists(viewer):
        text = open(viewer, encoding="utf-8").read()
        ok = ("cb_reference_board" in text and "REFERENCE_BOARD_B64" in text
              and os.path.exists(pages) and open(pages, encoding="utf-8").read() == text)
        check(ok, "viewer embeds the reference-board toggle; docs/index.html (GitHub Pages) is identical")

    # ---- demo board ----
    demo = {}
    if os.path.exists(DEMO_PCB):
        board = pcbnew.LoadBoard(DEMO_PCB)
        fps = {f.GetReference(): f for f in board.GetFootprints()}
        j8 = fps.get("J8")
        check(j8 is not None and str(j8.GetFPID().GetLibItemName()) == "CRSF_ELRS_Receiver_Bay",
              "demo board J8 uses footprint CRSF_ELRS_Receiver_Bay")
        if j8 is not None:
            check(str(j8.GetFPID().GetLibNickname()) == "CRSF-ELRS-Receiver-Bay", "demo J8 links to project library CRSF-ELRS-Receiver-Bay")
            check(not j8.IsFlipped(), "demo J8 is on the top side")
            ub, vb = j8.GetPosition().x / 1e6 - 127.5, j8.GetPosition().y / 1e6 - 80.0
            check(abs(ub - DEMO_J8[0]) < 0.01 and abs(vb - DEMO_J8[1]) < 0.01, "demo J8 is at board-local (21.0, 30.0) mm")
            # top-side placement: local (x,y) -> (u0 + x, v0 + y)
            bay = (DEMO_J8[0] + want_crt[0], DEMO_J8[1] + want_crt[1], DEMO_J8[0] + want_crt[2], DEMO_J8[1] + want_crt[3])
            edge_gap = min(bay[0], DEMO_W - bay[2], bay[1], DEMO_H - bay[3])
            check(edge_gap > 0, f"demo bay courtyard (u {bay[0]:.2f}..{bay[2]:.2f}, v {bay[1]:.2f}..{bay[3]:.2f}) clears 42 x 50 mm board edge")
            hole_gaps = []
            for hx, hy in DEMO_HOLES:
                hr = (hx - HOLE_COURTYARD_R, hy - HOLE_COURTYARD_R, hx + HOLE_COURTYARD_R, hy + HOLE_COURTYARD_R)
                dx = max(bay[0] - hr[2], hr[0] - bay[2], 0.0)
                dy = max(bay[1] - hr[3], hr[1] - bay[3], 0.0)
                hole_gaps.append((dx * dx + dy * dy) ** 0.5)
            min_hole_gap = min(hole_gaps)
            check(min_hole_gap > 0, f"demo bay clears all four M3 mounting-hole courtyards (nearest gap {min_hole_gap:.2f} mm)")
            check(len(fps) == 5, f"demo board has J8 + four mounting holes (found {len(fps)} footprints)")
            demo = {
                "footprints": sorted(fps.keys()),
                "j8_origin_uv_mm": list(DEMO_J8),
                "bay_courtyard_uv_mm": [round(v, 3) for v in bay],
                "board_edge_gap_mm": round(edge_gap, 3),
                "nearest_mounting_hole_gap_mm": round(min_hole_gap, 3),
            }
    else:
        print("SKIP demo board not generated")

    result = {
        "tool": "tools/check_footprint.py",
        "footprint": "CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay",
        "connector": "1x4 2.54 mm pitch straight male pin header, through-hole",
        "courtyard_local_mm": [round(v, 3) for v in want_crt],
        "signal_pads_local_mm": {k: list(v) for k, v in EXPECTED_SIGNAL.items()},
        "model_entries": len(models),
        "standalone_glb_nodes": nodes,
        "demo_board": demo,
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }
    os.makedirs(REPORTS, exist_ok=True)
    with open(os.path.join(REPORTS, "validation.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(f"\n{'ALL CHECKS PASSED' if not failures else 'FAILURES: ' + str(len(failures))} -> reports/validation.json")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
