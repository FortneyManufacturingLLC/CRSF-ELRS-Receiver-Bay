# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Validate the standalone CRSF/ELRS receiver-bay footprint, models and demo board.

Run with KiCad 8's bundled Python (needs ``pcbnew``)::

    & 'C:\\Program Files\\KiCad\\8.0\\bin\\python.exe' tools\\check_footprint.py

Checks
------
* footprint loads; four plated through-hole pads for the 1x4 2.54 mm male header at
  x = -3.81, -1.27, +1.27, +3.81 mm, y = 0, with 1.0 mm drills; pin 1 rectangular;
* six 3D model entries (1x4 header + five receivers); every receiver's selected CRSF
  pads align with header pins 1..4 (pin 1 RX / 2 TX / 3 5V / 4 GND), and every receiver
  PCB underside rests on the black header insulator (lift = 2.5 mm - PCB underside):
  - through-hole pad bodies (TBS Nano, TBS Diversity, RP3): pad centres coincide with the
    pins, which pass through the pad holes;
  - solid-pad bodies (RP1, RP4TD): no through-holes, so the body is shifted away from the
    header by inset + pin/2 (0.97 / 1.045 mm). Pad centres line up in X with pins 1..4 and
    each pad front edge at local y = -0.32 mm touches the pin face, so the pad sits
    immediately next to its pin and no pin passes through the PCB;
  - TBS Diversity is shifted -2.54 mm so pins 1..4 meet pads CH2/CH1/5V/GND;
* hard F.CrtYd courtyard is header-only (header silk + 0.25 mm: 11.40 x 3.80 mm) and the
  composite receiver overhang is a soft F.SilkS outline at the exact union of the five
  docked receiver PCB outlines (19.69 x 24.97 mm); short parts up to 1.4 mm high may sit
  under the receivers, whose lowest underside components clear the carrier by 1.5-1.65 mm;
* each STEP/GLB exists, catalog envelopes match, the standalone overlay GLB exposes the
  header + five named receivers with the alignment translations, and each per-receiver
  GLB includes the header + receiver;
* the reference-board GLB has PCB, holes, pads, courtyard and silkscreen nodes, with the
  hard courtyard extents matching the footprint and the silkscreen node carrying the
  composite receiver overhang outline;
* the demo board places J8 on the top side at (21, 30) mm, linked to the project library,
  clear of the four M3 mounting holes and the 42 x 50 mm board edge for both the hard
  courtyard and the soft receiver overhang envelope.

Writes ``reports/validation.json``.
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


def glb_json(path):
    data = open(path, "rb").read()
    magic, version, _length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("not a glTF 2 binary")
    jlen, jtype = struct.unpack_from("<II", data, 12)
    if jtype != 0x4E4F534A:
        raise ValueError("first GLB chunk is not JSON")
    return json.loads(data[20:20 + jlen].decode("utf-8"))


def glb_scene_nodes(path):
    """Return the top-level sibling node names from our generated wrapper GLB."""
    j = glb_json(path)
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
    header = catalog["header"]
    header_xs = dock["header_pin_xs_mm"]
    want_crt = tuple(dock["courtyard_local_mm"])          # hard header-only F.CrtYd
    rec_union = tuple(dock["receiver_union_local_mm"])    # soft composite overhang (F.SilkS)
    body_union = tuple(dock["body_union_local_mm"])
    check(want_crt == (-5.70, -1.90, 5.70, 1.90),
          "hard F.CrtYd is header-only: -5.70..+5.70 x -1.90..+1.90 mm (11.40 x 3.80 mm)")
    check(rec_union == (-11.54, -24.02, 8.15, 0.95),
          "soft composite receiver overhang is 19.69 x 24.97 mm (x -11.54..+8.15, y -24.02..+0.95)")
    check(abs(dock["under_board_clearance_mm"] - 1.50) <= 0.001
          and abs(dock["under_board_max_component_mm"] - 1.40) <= 0.001,
          "under-board clearance is 1.50 mm minimum; 1.40 mm max component height with 0.10 mm margin")

    # ---- footprint ----
    fp = pcbnew.FootprintLoad(PRETTY, "CRSF_ELRS_Receiver_Bay")
    check(fp is not None, "footprint loads via pcbnew.FootprintLoad")
    if fp is None:
        raise SystemExit(1)
    pads = {}
    for p in fp.Pads():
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
        check(ok, f"pin {num}: PTH pad at ({ex}, {ey}) mm, 1.7 mm land, 1.0 mm drill")
    check(len(pads.get("1", [])) == 1 and pads["1"][0].GetShape() == pcbnew.PAD_SHAPE_RECT,
          "pin 1 pad is rectangular (pin-1 marker)")

    text = open(FP_PATH, encoding="utf-8").read()
    # Parse fp_line blocks by layer (each block is \t(fp_line ...\n\t)).
    def layer_lines(layer):
        out = []
        for blk in re.findall(r"\(fp_line .*?\n\t\)", text, re.S):
            if f'(layer "{layer}")' not in blk:
                continue
            m = re.search(r"\(start ([\-\d.]+) ([\-\d.]+)\) \(end ([\-\d.]+) ([\-\d.]+)\)", blk)
            if m:
                out.append(tuple(float(v) for v in m.groups()))
        return out

    def bounds_of(segs):
        xs = [v for s in segs for v in (s[0], s[2])]
        ys = [v for s in segs for v in (s[1], s[3])]
        return (min(xs), min(ys), max(xs), max(ys)) if segs else None

    def has_seg(segs, a, b, tol=0.002):
        for x1, y1, x2, y2 in segs:
            if ((abs(x1 - a[0]) <= tol and abs(y1 - a[1]) <= tol
                 and abs(x2 - b[0]) <= tol and abs(y2 - b[1]) <= tol)
                    or (abs(x1 - b[0]) <= tol and abs(y1 - b[1]) <= tol
                        and abs(x2 - a[0]) <= tol and abs(y2 - a[1]) <= tol)):
                return True
        return False

    crt_segs = layer_lines("F.CrtYd")
    got_crt = bounds_of(crt_segs)
    check(got_crt is not None and all(abs(a - b) <= 0.01 for a, b in zip(got_crt, want_crt)),
          f"hard F.CrtYd extents {want_crt} mm ({want_crt[2]-want_crt[0]:.2f} x {want_crt[3]-want_crt[1]:.2f} mm; header only)")
    silk_segs = layer_lines("F.SilkS")
    rx0, ry0, rx1, ry1 = rec_union
    sx, sy = 5.45, 1.65
    want_rx_segs = [
        ((rx0, ry0), (rx1, ry0)), ((rx0, ry0), (rx0, ry1)), ((rx1, ry0), (rx1, ry1)),
        ((rx0, ry1), (-sx, ry1)), ((sx, ry1), (rx1, ry1)),
    ]
    check(all(has_seg(silk_segs, a, b) for a, b in want_rx_segs),
          f"F.SilkS composite receiver overhang is locked to {rec_union} mm (top edge breaks at header outline x +/-{sx})")
    check(has_seg(silk_segs, (-sx, -sy), (sx, -sy))
          and has_seg(silk_segs, (-sx, sy), (sx, sy))
          and has_seg(silk_segs, (-sx, -sy), (-sx, sy))
          and has_seg(silk_segs, (sx, -sy), (sx, sy)),
          f"F.SilkS header outline is x +/-{sx}, y +/-{sy} mm")
    check("JST" not in text.upper() and "LCSC" not in text.upper(), "footprint text has no JST/LCSC connector references")

    # ---- 3D model entries / alignment ----
    models = fp.Models()
    check(len(models) == 6, f"footprint has 6 3D model entries (found {len(models)})")
    m0 = models[0]
    check(m0.m_Filename.replace("\\", "/") == f"${{KIPRJMOD}}/models/{HEADER_SLUG}.step",
          "model 1 is the first-party 1x4 header STEP")
    check(abs(m0.m_Offset.x) < 0.01 and abs(m0.m_Offset.y) < 0.01 and abs(m0.m_Offset.z) < 0.01,
          "1x4 header model offset is (0, 0, 0)")
    align_summary = {}
    for i, slug in enumerate(SLUGS, start=1):
        cat = catalog["receivers"][slug]
        dk = cat["dock"]
        m = models[i]
        want_name = f"${{KIPRJMOD}}/models/{slug}.step"
        check(m.m_Filename.replace("\\", "/") == want_name, f"model {i + 1} path = {want_name}")
        check(abs(m.m_Offset.x - dk["offset_x"]) <= 0.002 and abs(m.m_Offset.y - dk["offset_y"]) <= 0.011
              and abs(m.m_Offset.z - dk["lift"]) <= 0.002,
              f"{slug}: model offset = ({dk['offset_x']:.3f}, {dk['offset_y']:.3f}, {dk['lift']:.3f}) mm")
        # pad positions in footprint local coordinates
        sel_xs = [cat["pad_xs_mm"][j] for j in cat["crsf_pad_indices"]]
        mapped_xs = [round(x + dk["offset_x"], 3) for x in sel_xs]
        if cat["pad_holes"]:
            # through-hole pads: pad centres coincide with header pins (pins pass through holes)
            check(mapped_xs == [round(x, 3) for x in header_xs],
                  f"{slug}: hole pads {sel_xs} align on header pins {header_xs} (pins 1 RX..4 GND pass through holes)")
        else:
            # solid edge pads: pad centres line up in X with pins 1..4; body shifts away in Y
            check(mapped_xs == [round(x, 3) for x in header_xs]
                  and all(abs(p - q) <= 0.002 for p, q in zip(header_xs, mapped_xs)),
                  f"{slug}: solid pad centres {mapped_xs} line up in X with header pins {header_xs} (pin directly in front of pad centre, pin - pad = 0)")
            pad_front_local_y = -(dk["pad_y"] + dk["offset_y"]) + cat["pad_inset_mm"]
            pin_face_local_y = -header["pin_section_mm"] / 2.0
            check(abs(pad_front_local_y - pin_face_local_y) <= 0.001,
                  f"{slug}: pad front edge at local y = {pad_front_local_y:.2f} mm touches header pin face at y = {pin_face_local_y:.2f} mm (pad immediately next to its pin)")
        pad_center_local_y = -(dk["pad_y"] + dk["offset_y"])
        board_edge_local_y = pad_center_local_y + cat["pad_inset_mm"]
        half_pin = header["pin_section_mm"] / 2.0
        if cat["pad_holes"]:
            check(abs(pad_center_local_y) <= 0.001, f"{slug}: pad holes sit on header pin row y = 0")
        else:
            want_away = cat["pad_inset_mm"] + half_pin
            check(abs(dk["away_from_header_mm"] - want_away) <= 0.001
                  and abs(board_edge_local_y + half_pin) <= 0.001
                  and abs(pad_center_local_y + want_away) <= 0.001,
                  f"{slug}: no holes -> body shifted {want_away:.3f} mm away from header; front board/pad edge at y = {board_edge_local_y:.2f} mm touches pin faces (pins at -0.32..+0.32 mm) with each pin directly in front of its pad centre")
        want_lift = dock["header_plastic_h_mm"] - cat["pcb_underside_mm"]
        check(abs(dk["lift"] - want_lift) <= 0.001,
              f"{slug}: receiver PCB underside rests on the black header spacer (lift = 2.5 - {cat['pcb_underside_mm']:.2f} = {want_lift:.2f} mm)")
        align_summary[slug] = {
            "pads": sel_xs, "pad_holes": cat["pad_holes"], "mapped_pin_xs": mapped_xs,
            "lift_mm": dk["lift"], "offset_x_mm": dk["offset_x"], "offset_y_mm": dk["offset_y"],
            "away_from_header_mm": dk["away_from_header_mm"], "overlay_z_mm": dk["overlay_z"],
        }
        check(os.path.getsize(os.path.join(ROOT, "models", slug + ".step")) > 0, f"{slug}.step exists")
        check(os.path.getsize(os.path.join(ROOT, "models", slug + ".glb")) > 0, f"models/{slug}.glb exists")
    check(os.path.getsize(os.path.join(ROOT, "models", HEADER_SLUG + ".step")) > 0, f"{HEADER_SLUG}.step exists")
    check(os.path.getsize(os.path.join(ROOT, "models", HEADER_SLUG + ".glb")) > 0, f"models/{HEADER_SLUG}.glb exists")
    div = catalog["receivers"]["tbs_crossfire_diversity_nano_rx"]
    check(div["dock"]["offset_x"] == -2.54 and div["crsf_pad_indices"] == [2, 3, 4, 5] and div["pad_holes"],
          "TBS Diversity V2: body shifted -2.54 mm; pins 1..4 meet CH2/CH1/5V IN/GND pads (indices 2..5)")

    # ---- catalog / GLB ----
    hb = header["bbox_mm"]
    ok = (abs((hb["x"][1] - hb["x"][0]) - header["width"]) <= 0.02
          and abs((hb["y"][1] - hb["y"][0]) - header["length"]) <= 0.02
          and abs(hb["z"][1] - header["thickness"]) <= 0.02
          and abs(hb["z"][0] + header["tail_below_pcb_mm"]) <= 0.02)
    check(ok, "1x4 header model bbox x 10.16, y 2.5, z -3.0..8.5 mm (8.5 mm above PCB, 3 mm tails)")
    check(header["pins"] == 4 and abs(header["pitch_mm"] - 2.54) < 1e-9 and header["pins_x_mm"] == [-3.81, -1.27, 1.27, 3.81],
          "header catalog: 4 pins, 2.54 mm pitch, x = -3.81 / -1.27 / +1.27 / +3.81 mm")
    nodes = glb_scene_nodes(os.path.join(ROOT, "models", "receiver-bodies.glb"))
    check(nodes == [HEADER_SLUG] + SLUGS, "standalone receiver-bodies.glb exposes header + five named receiver nodes")
    overlay = glb_json(os.path.join(ROOT, "models", "receiver-bodies.glb"))
    ov_nodes = {n.get("name"): n for n in overlay["nodes"] if n.get("children")}
    hdr_tr = ov_nodes[HEADER_SLUG].get("translation", [0, 0, 0])
    check(abs(hdr_tr[0]) < 1e-6 and abs(hdr_tr[1]) < 1e-6 and abs(hdr_tr[2] - dock["overlay_header_row_z_mm"] / 1000.0) < 1e-6,
          f"overlay header pin row at Z = +{dock['overlay_header_row_z_mm']} mm")
    for slug in SLUGS:
        cat = catalog["receivers"][slug]
        dk = cat["dock"]
        bb = cat["bbox_mm"]
        ok = (abs((bb["x"][1] - bb["x"][0]) - cat["width"]) <= 0.02
              and abs((bb["y"][1] - bb["y"][0]) - cat["length"]) <= 0.02
              and abs(bb["z"][1] - cat["thickness"]) <= 0.02 and abs(bb["z"][0]) <= 0.02)
        check(ok, f"{slug} model bbox matches catalog envelope {cat['width']} x {cat['length']} x {cat['thickness']} mm")
        tr = ov_nodes[slug].get("translation", [0, 0, 0])
        check(abs(tr[0] - dk["offset_x"] / 1000.0) < 1e-6 and abs(tr[1] - dk["lift"] / 1000.0) < 1e-6
              and abs(tr[2] - dk["overlay_z"] / 1000.0) < 1e-6,
              f"overlay {slug}: translation ({dk['offset_x']:.2f}, {dk['lift']:.2f}, {dk['overlay_z']:.2f}) mm")
        # overlay Z: hole pads centred on pin row; solid-pad board edge touches pin faces
        pad_z = -dk["pad_y"] + dk["overlay_z"]
        edge_z = pad_z + cat["pad_inset_mm"]
        row_z = dock["overlay_header_row_z_mm"]
        if cat["pad_holes"]:
            check(abs(pad_z - row_z) <= 0.001,
                  f"overlay {slug}: pad hole centres align with header pin row Z = +{row_z} mm")
        else:
            check(abs(edge_z - (row_z - header["pin_section_mm"] / 2.0)) <= 0.001
                  and abs(pad_z - (row_z - dk["away_from_header_mm"])) <= 0.001
                  and abs(tr[0]) < 1e-6,
                  f"overlay {slug}: pad front edge at Z = {edge_z:.2f} mm touches pin faces at Z = {row_z - header['pin_section_mm']/2:.2f} mm (pad centres at Z = {pad_z:.2f} mm, directly in front of the pins in X)")
        per_nodes = glb_scene_nodes(os.path.join(ROOT, "models", slug + ".glb"))
        check(per_nodes == [HEADER_SLUG, slug], f"models/{slug}.glb includes the 1x4 header node + receiver node")

    # ---- optional viewer reference board ----
    ref_glb = os.path.join(ROOT, "models", "reference-board.glb")
    ref_nodes = glb_scene_nodes(ref_glb) if os.path.exists(ref_glb) else []
    want_ref = ["reference_board_holes", "reference_board_pcb", "reference_footprint_courtyard",
                "reference_footprint_pads", "reference_footprint_silkscreen"]
    check(ref_nodes == want_ref, "models/reference-board.glb exposes PCB, holes, pads, courtyard and silkscreen nodes")
    if os.path.exists(ref_glb):
        rj = glb_json(ref_glb)
        rnodes = {n.get("name"): n for n in rj["nodes"] if n.get("children")}
        # mesh-level accessor bounds for courtyard and pads (mm)
        def node_bounds_mm(name, child_prefix):
            mn = [1e9, 1e9, 1e9]; mx = [-1e9, -1e9, -1e9]
            for c in rnodes[name]["children"]:
                cn = rj["nodes"][c]
                if cn.get("mesh") is None:
                    continue
                if not (rj["meshes"][cn["mesh"]].get("name") or "").startswith(child_prefix):
                    continue
                for pr in rj["meshes"][cn["mesh"]]["primitives"]:
                    a = rj["accessors"][pr["attributes"]["POSITION"]]
                    for k in range(3):
                        mn[k] = min(mn[k], a["min"][k] * 1000.0); mx[k] = max(mx[k], a["max"][k] * 1000.0)
            return mn, mx
        cmn, cmx = node_bounds_mm("reference_footprint_courtyard", "reference_footprint_courtyard")
        want_z = (want_crt[1] + dock["overlay_header_row_z_mm"], want_crt[3] + dock["overlay_header_row_z_mm"])
        ok = (abs(cmn[0] - want_crt[0]) <= 0.2 and abs(cmx[0] - want_crt[2]) <= 0.2
              and abs(cmn[2] - want_z[0]) <= 0.2 and abs(cmx[2] - want_z[1]) <= 0.2)
        check(ok, f"reference-board hard courtyard matches footprint: X {want_crt[0]}..{want_crt[2]}, Z {want_z[0]:.2f}..{want_z[1]:.2f} mm")
        smn, smx = node_bounds_mm("reference_footprint_silkscreen", "reference_footprint_silkscreen")
        want_sz = (rec_union[1] + dock["overlay_header_row_z_mm"], 1.65 + dock["overlay_header_row_z_mm"])
        ok = (abs(smn[0] - rec_union[0]) <= 0.2 and abs(smx[0] - rec_union[2]) <= 0.2
              and abs(smn[2] - want_sz[0]) <= 0.2 and abs(smx[2] - want_sz[1]) <= 0.2)
        check(ok, f"reference-board silkscreen carries the composite receiver overhang: X {rec_union[0]}..{rec_union[2]}, Z {want_sz[0]:.2f}..{want_sz[1]:.2f} mm")
        pmn, pmx = node_bounds_mm("reference_footprint_pads", "reference_footprint_pads")
        check(abs(pmn[0] + 4.66) <= 0.05 and abs(pmx[0] - 4.66) <= 0.05
              and abs((pmx[2] + pmn[2]) / 2 - dock["overlay_header_row_z_mm"]) <= 0.05,
              f"reference-board J8 lands span X {pmn[0]:.2f}..{pmx[0]:.2f}, centred on header row Z = +{dock['overlay_header_row_z_mm']} mm")
    viewer = os.path.join(ROOT, "exports", "receiver-bay-viewer.html")
    pages = os.path.join(ROOT, "docs", "index.html")
    manifest = os.path.join(ROOT, "viewer.json")
    if os.path.exists(viewer) and os.path.exists(manifest):
        vtxt = open(viewer, encoding="utf-8").read()
        mtxt = open(manifest, encoding="utf-8").read()
        ok = ("FORTNEY_VIEWER_DATA" in vtxt and '"id":"reference_board"' in vtxt
              and "models/reference-board.glb" in vtxt
              and '"id": "reference_board"' in mtxt and '"glb": "models/reference-board.glb"' in mtxt
              and os.path.exists(pages) and open(pages, encoding="utf-8").read() == vtxt)
        check(ok, "viewer manifest/generic viewer expose the reference-board item; docs/index.html is identical")

    # ---- demo board ----
    def rect_gap(a, b):
        dx = max(a[0] - b[2], b[0] - a[2], 0.0)
        dy = max(a[1] - b[3], b[1] - a[3], 0.0)
        return (dx * dx + dy * dy) ** 0.5

    def edge_gap(rect):
        return min(rect[0], DEMO_W - rect[2], rect[1], DEMO_H - rect[3], DEMO_W, DEMO_H)

    def nearest_hole_gap(rect):
        return min(rect_gap(rect, (hx - HOLE_COURTYARD_R, hy - HOLE_COURTYARD_R,
                                   hx + HOLE_COURTYARD_R, hy + HOLE_COURTYARD_R))
                   for hx, hy in DEMO_HOLES)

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
            bay = (DEMO_J8[0] + want_crt[0], DEMO_J8[1] + want_crt[1], DEMO_J8[0] + want_crt[2], DEMO_J8[1] + want_crt[3])
            edge_gap_hard = edge_gap(bay)
            check(edge_gap_hard > 0, f"demo hard courtyard (header only; u {bay[0]:.2f}..{bay[2]:.2f}, v {bay[1]:.2f}..{bay[3]:.2f}) clears 42 x 50 mm board edge (gap {edge_gap_hard:.2f} mm)")
            hole_gap_hard = nearest_hole_gap(bay)
            check(hole_gap_hard > 0, f"demo hard courtyard clears all four M3 mounting-hole courtyards (nearest gap {hole_gap_hard:.2f} mm)")
            over = (DEMO_J8[0] + rec_union[0], DEMO_J8[1] + rec_union[1], DEMO_J8[0] + rec_union[2], DEMO_J8[1] + rec_union[3])
            edge_gap_over = edge_gap(over)
            check(edge_gap_over > 0, f"demo composite receiver overhang (soft; u {over[0]:.2f}..{over[2]:.2f}, v {over[1]:.2f}..{over[3]:.2f}) clears 42 x 50 mm board edge (gap {edge_gap_over:.2f} mm)")
            hole_gap_over = nearest_hole_gap(over)
            check(hole_gap_over > 0, f"demo composite receiver overhang clears all four M3 mounting-hole courtyards (nearest gap {hole_gap_over:.2f} mm)")
            check(len(fps) == 5, f"demo board has J8 + four mounting holes (found {len(fps)} footprints)")
            demo = {
                "footprints": sorted(fps.keys()),
                "j8_origin_uv_mm": list(DEMO_J8),
                "bay_courtyard_uv_mm": [round(v, 3) for v in bay],
                "board_edge_gap_mm": round(edge_gap_hard, 3),
                "nearest_mounting_hole_gap_mm": round(hole_gap_hard, 3),
                "receiver_overhang_uv_mm": [round(v, 3) for v in over],
                "receiver_overhang_board_edge_gap_mm": round(edge_gap_over, 3),
                "receiver_overhang_nearest_mounting_hole_gap_mm": round(hole_gap_over, 3),
            }
    else:
        print("SKIP demo board not generated")

    result = {
        "tool": "tools/check_footprint.py",
        "footprint": "CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay",
        "connector": "1x4 2.54 mm pitch straight male pin header, through-hole",
        "courtyard_local_mm": list(want_crt),
        "hard_keepout_local_mm": list(want_crt),
        "receiver_union_local_mm": list(rec_union),
        "body_union_local_mm": list(body_union),
        "under_board_clearance_mm": dock["under_board_clearance_mm"],
        "under_board_max_component_mm": dock["under_board_max_component_mm"],
        "signal_pads_local_mm": {k: list(v) for k, v in EXPECTED_SIGNAL.items()},
        "alignment": align_summary,
        "model_entries": len(models),
        "standalone_glb_nodes": nodes,
        "demo_board": demo,
        "failures": failures,
        "status": "PASS" if not failures else "FAIL",
    }
    os.makedirs(REPORTS, exist_ok=True)
    with open(os.path.join(REPORTS, "validation.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        f.write("\n")
    print(f"\n{'ALL CHECKS PASSED' if not failures else 'FAILURES: ' + str(len(failures))} -> reports/validation.json")
    if failures:
        sys.exit(1)


if __name__ == "__main__":
    main()
