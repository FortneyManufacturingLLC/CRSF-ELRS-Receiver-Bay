# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Generate the CRSF/ELRS receiver bay footprint, receiver STEP bodies and GLBs.

Outputs
-------
* ``models/pin_header_1x04_2.54mm_male_vertical.step``
    Coloured 3D body of the dock's straight 1x4 2.54 mm male pin header (0.64 mm
    square pins, 10.16 x 2.5 mm insulator, 8.5 mm above the board).  First-party
    geometry; no vendor CAD.
* ``models/<slug>.step``
    Coloured 3D bodies of five popular CRSF/ELRS receivers.  Canonical model
    frame (mm): +X right, +Y antenna end, +Z up; the CRSF pad edge is at
    y = -length/2 and the lowest component touches z = 0.  These are the exact
    models referenced by the KiCad footprint and by the standalone GLBs.
* ``models/receiver_catalog.json``
    Machine-readable envelope/pinout data used by the clearance check.
* ``models/receiver-bodies.glb``
    Standalone GLB with named top-level nodes for the 1x4 2.54 mm male header
    and each receiver body, all docked (pad edges aligned, centred in X).
    Hide/show the named nodes in a web viewer to inspect one body at a time.
    The per-receiver GLBs also include the header so every snapshot shows it.
* ``CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod``
    Composite footprint: a straight through-hole 1x4 2.54 mm male pin header
    (1 = RX, 2 = TX, 3 = 5 V, 4 = GND) plus the five receiver bodies as
    separate 3D model entries on a shared dock.  The courtyard is the union
    envelope plus a header service margin on the pin-row side.

Dimensional sources
-------------------
* TBS Crossfire Nano RX: 11 x 18 mm, 2.54 mm front / 2.0 mm side solder pads,
  U.FL, no fitted connector (TBS quick start guide, rev. 2021-10-14).
* TBS Crossfire Diversity Nano RX: 24 x 18 x 5 mm, two U.FL, 2.54 / 2.0 mm
  solder rows (TBS quick start rev. 2021-10-14 and manufacturer manual).
* RadioMaster RP1 V2: 13 x 11 x 3 mm, single U.FL, pads RX TX 5V G
  (RadioMaster RP1 V2 manual).
* RadioMaster RP3 V2: 22 x 13 x 4 mm, two U.FL, pads R T 5V GND
  (RadioMaster RP3 / RP3 V2 manual).
* RadioMaster RP4TD: 23.7 x 16.3 x 4 mm, two U.FL, pads RX TX 5V GND
  (RadioMaster RP4TD manual).

Run with the isolated build123d environment (the global Python on the build
host can have conflicting OCP packages)::

    <venv>/Scripts/python.exe tools/generate_receivers.py
"""
from __future__ import annotations

import json
import math
import os
import sys
import uuid
from collections import defaultdict

import numpy as np
from build123d import Location, Polyline, extrude, make_face
from pygltflib import (
    GLTF2,
    Accessor,
    Asset,
    Attributes,
    Buffer,
    BufferView,
    Material,
    Mesh,
    Node,
    PbrMetallicRoughness,
    Primitive,
    Scene,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.join(ROOT, "tools") not in sys.path:
    sys.path.insert(0, os.path.join(ROOT, "tools"))

from step_builder import StepBuilder  # noqa: E402  (local coloured-XCAF writer)

RX_DIR = os.path.join(ROOT, "models")
PRETTY = os.path.join(ROOT, "CRSF-ELRS-Receiver-Bay.pretty")
FOOTPRINT_NAME = "CRSF_ELRS_Receiver_Bay"
HEADER_SLUG = "pin_header_1x04_2.54mm_male_vertical"
HEADER_MODEL = f"${{KIPRJMOD}}/models/{HEADER_SLUG}.step"
# 1x4 straight 2.54 mm pitch PTH male header land pattern (orientation: pin row along X,
# pin 1 at -X, pins facing +Z).
HEADER_PITCH = 2.54
HEADER_XS = [-3.81, -1.27, 1.27, 3.81]
HEADER_PAD = 1.7
HEADER_DRILL = 1.0
HEADER_BODY_X = 10.16       # insulator length across all four pins
HEADER_BODY_Y = 2.5         # insulator depth
HEADER_PLASTIC_H = 2.5      # insulator height above the PCB
HEADER_PIN_H = 8.5          # pin tip above the PCB
HEADER_PIN_TAIL = 3.0       # pin tail below the PCB
HEADER_PIN = 0.64           # square pin cross-section
# Gap between the header pin row (local y = 0) and the receiver CRSF pad edge (mm).
DOCK_GAP = 2.4
# Header silkscreen outline half-extents (around the 10.16 x 2.5 mm insulator).
HEADER_SILK_X = 5.45
HEADER_SILK_Y = 1.65
# Hard F.CrtYd = header silk + margin.  It deliberately does NOT reserve the receiver overhang:
# the receiver boards sit 1.5-1.65 mm above the carrier, so short parts fit underneath.
COURTYARD_MARGIN = 0.25
UNDER_BOARD_MARGIN = 0.10
HEADER_PLASTIC = (0.014, 0.014, 0.017)
HEADER_PIN_GOLD = (0.80, 0.58, 0.19)

# --------------------------------------------------------------------------- palette (linear RGB)
BOARD_BLACK = (0.010, 0.012, 0.015)
BOARD_EDGE = (0.26, 0.19, 0.08)
GOLD = (0.74, 0.45, 0.10)
PAD_GOLD = (0.80, 0.58, 0.19)
DARK_HOLE = (0.010, 0.010, 0.012)
SILVER = (0.55, 0.57, 0.60)
METAL_LIGHT = (0.64, 0.66, 0.69)
METAL_DARK = (0.23, 0.24, 0.26)
IC_BLACK = (0.020, 0.020, 0.024)
IC_GRAY = (0.065, 0.065, 0.075)
PIN_GRAY = (0.48, 0.49, 0.52)
BROWN = (0.32, 0.17, 0.07)
TAN = (0.48, 0.31, 0.15)
WHITE = (0.80, 0.80, 0.76)
LED_RED = (0.65, 0.035, 0.025)
LED_GREEN = (0.045, 0.50, 0.075)
LED_BLUE = (0.055, 0.17, 0.62)
RUBBER = (0.015, 0.015, 0.018)
UFL_BODY = (0.58, 0.48, 0.25)

# --------------------------------------------------------------------------- catalog
# name: public product name; slug: file/node id; length = CRSF-pad edge to
# antenna end; width = across; thickness = published/max envelope height.
CATALOG = {
    "tbs_crossfire_nano_rx": {
        "name": "TBS Crossfire Nano RX",
        "short": "TBS CF Nano",
        "manufacturer": "Team BlackSheep",
        "length": 18.0,
        "width": 11.0,
        "thickness": 3.6,
        "published": "11 x 18 mm (thickness not published)",
        "antennas": 1,
        "connector": "solder pads only (2.54 mm front + 2.0 mm side); U.FL antenna",
        "pads": "front row holes (2.54 mm): CH2=RX, CH1=TX, 5V IN, GND (pins 1..4); side row: CH3, CH4, SCL, SDA",
        "pad_xs_mm": [-3.81, -1.27, 1.27, 3.81],
        "crsf_pad_indices": [0, 1, 2, 3],
        "pad_inset_mm": 0.90,
        "pad_holes": True,
        "pad_hole_mm": 1.00,
        "dock_lift_mm": 1.60,
        "pcb_underside_mm": 0.90,
    },
    "tbs_crossfire_diversity_nano_rx": {
        "name": "TBS Crossfire Diversity Nano RX",
        "short": "TBS CF Div Nano",
        "manufacturer": "Team BlackSheep",
        "length": 24.0,
        "width": 18.0,
        "thickness": 5.0,
        "published": "24 x 18 x 5 mm",
        "antennas": 2,
        "connector": "solder pads only (2.54 mm front + 2.0 mm side); 2x U.FL antenna",
        "pads": "front row holes (2.54 mm): CH4, CH3, CH2=RX, CH1=TX, 5V IN, GND (pins 1..4 use the CH2..GND end); side row: BAT, GND, SDA, SCL, CH8..CH5",
        "pad_xs_mm": [-6.35, -3.81, -1.27, 1.27, 3.81, 6.35],
        "crsf_pad_indices": [2, 3, 4, 5],
        "pad_inset_mm": 0.95,
        "pad_holes": True,
        "pad_hole_mm": 1.00,
        "dock_lift_mm": 1.50,
        "pcb_underside_mm": 1.00,
    },
    "radiomaster_rp1_v2": {
        "name": "RadioMaster RP1 V2",
        "short": "RM RP1 V2",
        "manufacturer": "RadioMaster",
        "length": 13.0,
        "width": 11.0,
        "thickness": 3.0,
        "published": "13 x 11 x 3 mm",
        "antennas": 1,
        "connector": "4 solid/castellated edge pads RX TX 5V G (2.54 mm pitch, no through-holes); U.FL antenna",
        "pads": "solid edge pads RX, TX, 5V, GND at 2.54 mm pitch (no through-holes); body shifted 0.97 mm away from the header so each pad front edge touches its pin face and pins 1..4 sit directly in front of the pad centres",
        "pad_xs_mm": [-3.81, -1.27, 1.27, 3.81],
        "crsf_pad_indices": [0, 1, 2, 3],
        "pad_inset_mm": 0.65,
        "pad_holes": False,
        "pad_hole_mm": 0.0,
        "dock_lift_mm": 1.65,
        "pcb_underside_mm": 0.85,
    },
    "radiomaster_rp3_v2": {
        "name": "RadioMaster RP3 V2",
        "short": "RM RP3 V2",
        "manufacturer": "RadioMaster",
        "length": 22.0,
        "width": 13.0,
        "thickness": 4.0,
        "published": "22 x 13 x 4 mm",
        "antennas": 2,
        "connector": "4 solder pads R T 5V G with plated through-holes (2.54 mm pitch); 2x U.FL antenna",
        "pads": "holes RX, TX, 5V, GND at 2.54 mm pitch (pins 1..4 pass through the holes)",
        "pad_xs_mm": [-3.81, -1.27, 1.27, 3.81],
        "crsf_pad_indices": [0, 1, 2, 3],
        "pad_inset_mm": 0.725,
        "pad_holes": True,
        "pad_hole_mm": 1.0,
        "dock_lift_mm": 1.50,
        "pcb_underside_mm": 1.00,
    },
    "radiomaster_rp4td": {
        "name": "RadioMaster RP4TD",
        "short": "RM RP4TD",
        "manufacturer": "RadioMaster",
        "length": 23.7,
        "width": 16.3,
        "thickness": 4.0,
        "published": "23.7 x 16.3 x 4.0 mm",
        "antennas": 2,
        "connector": "4 solid/castellated edge pads RX TX 5V GND (2.54 mm pitch, no through-holes); 2x U.FL antenna",
        "pads": "solid edge pads RX, TX, 5V, GND at 2.54 mm pitch (no through-holes); body shifted 1.045 mm away from the header so each pad front edge touches its pin face and pins 1..4 sit directly in front of the pad centres",
        "pad_xs_mm": [-3.81, -1.27, 1.27, 3.81],
        "crsf_pad_indices": [0, 1, 2, 3],
        "pad_inset_mm": 0.725,
        "pad_holes": False,
        "pad_hole_mm": 0.0,
        "dock_lift_mm": 1.50,
        "pcb_underside_mm": 1.00,
    },
}
MODEL_ORDER = list(CATALOG.keys())


def dock_metrics(slug: str) -> dict:
    """Pad docking transform for a receiver relative to the 1x4 header.

    Header pins (receiver-side RX, TX, 5V, GND) sit at footprint local
    (x, y) = (-3.81, 0), (-1.27, 0), (+1.27, 0), (+3.81, 0).  In X, every receiver's
    selected CRSF pads line up one-for-one with header pins 1..4.  Every receiver PCB
    underside rests directly on the black header insulator (2.5 mm above the carrier):
        lift = HEADER_PLASTIC_H - pcb_underside_mm.
    * Through-hole pad rows (TBS Nano, TBS Diversity, RadioMaster RP3 V2): selected pad
      centres coincide with the header pins in X and Y; the pins pass through the holes.
    * No-through-hole edge pads (RadioMaster RP1 V2, RP4TD): the pins cannot pass through
      the PCB, so the body is shifted **away from the header** along local -Y by
      inset + pin/2 (0.97 / 1.045 mm).  Pad centres stay directly in front of pins 1..4
      in X; the pad/board front edge sits at local y = -0.32 mm and touches the
      antenna-side face of the 0.64 mm pins, so the pad is immediately next to its pin.
      The board still overlaps the 1.25 mm half-depth insulator by 0.93 mm and rests on it.
    Returns offsets in model/overlay terms:
      x_shift   - added to receiver canonical X (and footprint model offset x)
      pad_y     - canonical model Y of the selected pad-row centre
      away      - shift away from the header along local -Y (0 for through-hole rows)
      offset_y  - footprint model offset y (= -pad_y + away)
      lift      - receiver model base height above carrier PCB (footprint offset z / overlay Y)
      overlay_z - overlay GLB Z translation (= DOCK_GAP - offset_y)
    """
    cat = CATALOG[slug]
    sel_xs = [cat["pad_xs_mm"][i] for i in cat["crsf_pad_indices"]]
    x_shift = -sum(sel_xs) / 4.0      # selected pads line up with pins 1..4 in X
    away = 0.0
    if not cat["pad_holes"]:
        away = cat["pad_inset_mm"] + HEADER_PIN / 2.0  # pad/board front edge touches pin faces
    pad_y = -cat["length"] / 2.0 + cat["pad_inset_mm"]
    offset_y = -pad_y + away
    lift = HEADER_PLASTIC_H - cat["pcb_underside_mm"]
    return {
        "x_shift": round(x_shift, 4),
        "pad_y": round(pad_y, 4),
        "away_from_header_mm": round(away, 4),
        "offset_x": round(x_shift, 4),
        "offset_y": round(offset_y, 4),
        "lift": round(lift, 4),
        "overlay_z": round(DOCK_GAP - offset_y, 4),
        "selected_pad_xs_mm": sel_xs,
        "pad_alignment": "holes_on_pins" if cat["pad_holes"] else "pad_front_edge_touching_pin_faces",
        "pin_offset_from_pad_mm": 0.0,
        "aligned_pad_xs_mm": [round(x + x_shift, 3) for x in sel_xs],
        "header_pin_xs_mm": list(HEADER_XS),
        "pad_center_local_y_mm": round(-(pad_y + offset_y), 4),
        "board_edge_local_y_mm": round(-(pad_y + offset_y) + cat["pad_inset_mm"], 4),
        "board_edge_to_pin_face_mm": 0.0 if not cat["pad_holes"] else None,
        "overlay_pad_center_z_mm": round(-pad_y + (DOCK_GAP - offset_y), 4),
    }


DOCK = {slug: dock_metrics(slug) for slug in MODEL_ORDER}


# --------------------------------------------------------------------------- geometry builder
class RxBuilder(StepBuilder):
    """StepBuilder with a few extra primitives used by the receiver models."""

    def poly(self, pts, z0, z1, color):
        face = make_face(Polyline(*[(float(x), float(y)) for x, y in pts], close=True))
        shape = extrude(face, amount=abs(z1 - z0))
        self.add(Location((0.0, 0.0, min(z0, z1))) * shape, color, "poly")

    def board(self, pts, z0, z1):
        # board substrate with a thin darker/golden edge ring to read as FR4
        self.poly(pts, z0, z1, BOARD_BLACK)

    # ---- packages ---------------------------------------------------------
    def qfn_top(self, x, y, size, zt, thick=0.85, pins=True):
        if pins:
            for dx, dy, w, h in [
                (-size / 2, 0.0, 0.12, size * 0.96),
                (size / 2, 0.0, 0.12, size * 0.96),
                (0.0, -size / 2, size * 0.96, 0.12),
                (0.0, size / 2, size * 0.96, 0.12),
            ]:
                self.box(x + dx - w / 2, x + dx + w / 2, y + dy - h / 2, y + dy + h / 2,
                         zt, zt + 0.15, PIN_GRAY)
        self.box(x - size / 2, x + size / 2, y - size / 2, y + size / 2,
                 zt + 0.09, zt + thick, IC_BLACK)
        self.cyl(x - size * 0.31, y + size * 0.31, zt + thick, zt + thick + 0.012, 0.15, WHITE, sides=12)

    def qfn_bottom(self, x, y, size, zb, thick=None):
        if thick is None:
            thick = zb - 0.14
        for dx, dy, w, h in [
            (-size / 2, 0.0, 0.12, size * 0.96),
            (size / 2, 0.0, 0.12, size * 0.96),
            (0.0, -size / 2, size * 0.96, 0.12),
            (0.0, size / 2, size * 0.96, 0.12),
        ]:
            self.box(x + dx - w / 2, x + dx + w / 2, y + dy - h / 2, y + dy + h / 2,
                     0.0, 0.16, PIN_GRAY)
        self.box(x - size / 2, x + size / 2, y - size / 2, y + size / 2,
                 0.11, 0.11 + thick, IC_BLACK)

    def sot_top(self, x, y, length, width, zt, rot=0, thick=0.95, body=IC_BLACK):
        if rot == 90:
            length, width = width, length
            # leads at +/-Y
            for sx in (-0.35, 0.0, 0.35):
                for sy in (-1, 1):
                    self.box(x + sx * width - 0.12, x + sx * width + 0.12,
                             y + sy * (length / 2 - 0.25), y + sy * (length / 2 + 0.30),
                             zt, zt + 0.18, PIN_GRAY)
        else:
            for sy in (-0.35, 0.0, 0.35):
                for sx in (-1, 1):
                    self.box(x + sx * (length / 2 - 0.25), x + sx * (length / 2 + 0.30),
                             y + sy * width - 0.12, y + sy * width + 0.12,
                             zt, zt + 0.18, PIN_GRAY)
        self.box(x - length / 2 + 0.12, x + length / 2 - 0.12,
                 y - width / 2, y + width / 2, zt + 0.10, zt + 0.10 + thick, body)

    def crystal_top(self, x, y, w, h, zt, hgt=0.62, color=METAL_LIGHT):
        self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, zt, zt + 0.10, METAL_DARK)
        self.box(x - w / 2 + 0.18, x + w / 2 - 0.18, y - h / 2 + 0.18, y + h / 2 - 0.18,
                 zt + 0.10, zt + hgt, color)
        # orientation mark
        self.box(x - w / 2 + 0.32, x - w / 2 + 0.62, y + h / 2 - 0.58, y + h / 2 - 0.30,
                 zt + hgt, zt + hgt + 0.015, METAL_DARK)

    def passive_top(self, x, y, rot=0, color=BROWN, zt=1.0, size=(1.0, 0.5, 0.42)):
        w, h, th = size
        if rot == 90:
            w, h = h, w
        self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, zt, zt + th, color)
        # solder end caps
        if rot == 90:
            for sy in (-1, 1):
                self.box(x - w / 2, x + w / 2, y + sy * h / 2 - 0.07, y + sy * h / 2 + 0.07,
                         zt, zt + th + 0.02, PAD_GOLD)
        else:
            for sx in (-1, 1):
                self.box(x + sx * w / 2 - 0.07, x + sx * w / 2 + 0.07, y - h / 2, y + h / 2,
                         zt, zt + th + 0.02, PAD_GOLD)

    def passive_bot(self, x, y, rot=0, color=BROWN, zb=1.0, size=(1.0, 0.5, 0.42)):
        w, h, th = size
        if rot == 90:
            w, h = h, w
        self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, zb - th, zb, color)
        if rot == 90:
            for sy in (-1, 1):
                self.box(x - w / 2, x + w / 2, y + sy * h / 2 - 0.07, y + sy * h / 2 + 0.07,
                         zb - th - 0.02, zb, PAD_GOLD)
        else:
            for sx in (-1, 1):
                self.box(x + sx * w / 2 - 0.07, x + sx * w / 2 + 0.07, y - h / 2, y + h / 2,
                         zb - th - 0.02, zb, PAD_GOLD)

    def ufl(self, x, y, z0, total_h, base=2.6):
        """U.FL/RF connector: square base, gold barrel, dark bore, centre pin."""
        s = base / 2
        self.box(x - s, x + s, y - s, y + s, z0, z0 + 0.38, UFL_BODY)
        # side ground tabs
        for sx in (-1, 1):
            self.box(x + sx * (s - 0.02), x + sx * (s + 0.25), y - 0.55, y + 0.55, z0, z0 + 0.18, PAD_GOLD)
        self.cyl(x, y, z0 + 0.38, z0 + 0.56, 1.12, PAD_GOLD, sides=24)
        self.cyl(x, y, z0 + 0.56, z0 + total_h - 0.02, 0.86, PAD_GOLD, sides=24)
        self.cyl(x, y, z0 + total_h - 0.02, z0 + total_h, 0.56, DARK_HOLE, sides=20)
        self.cyl(x, y, z0 + total_h - 0.02, z0 + total_h + 0.02, 0.20, PAD_GOLD, sides=14)

    def button_top(self, x, y, z0, total_h, base=2.8):
        s = base / 2
        self.box(x - s, x + s, y - s, y + s, z0, z0 + 0.42, METAL_LIGHT)
        self.cyl(x, y, z0 + 0.42, z0 + total_h - 0.02, 0.84, RUBBER, sides=24)
        self.cyl(x, y, z0 + total_h - 0.02, z0 + total_h, 0.56, DARK_HOLE, sides=20)

    def led_top(self, x, y, zt, w=1.6, h=0.9, color=WHITE, hgt=0.55):
        self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, zt, zt + 0.16, WHITE)
        self.box(x - w / 2 + 0.18, x + w / 2 - 0.18, y - h / 2 + 0.12, y + h / 2 - 0.12,
                 zt + 0.16, zt + hgt, color)

    # ---- board pads -------------------------------------------------------
    def round_pad_pair(self, x, y, zt, zb, r=0.88, hole=0.38):
        # top + bottom land, plated through hole rendered as a dark bore
        self.cyl(x, y, zt, zt + 0.045, r, PAD_GOLD, sides=20)
        self.cyl(x, y, zt + 0.045, zt + 0.060, hole, DARK_HOLE, sides=16)
        self.cyl(x, y, zb - 0.045, zb, r, PAD_GOLD, sides=20)
        self.cyl(x, y, zb - 0.060, zb - 0.045, hole, DARK_HOLE, sides=16)

    def edge_pad_pair(self, x, y0, y1, zt, zb, w=2.1, hole=0.0):
        """Edge solder pad: top + bottom gold land.  ``hole`` is the plated drill
        diameter (0 = solid pad, no hole/vias)."""
        self.box(x - w / 2, x + w / 2, y0, y1, zt, zt + 0.045, PAD_GOLD)
        self.box(x - w / 2, x + w / 2, y0, y1, zb - 0.045, zb, PAD_GOLD)
        if hole > 0:
            yc = (y0 + y1) / 2.0
            self.cyl(x, yc, zt + 0.045, zt + 0.062, hole / 2.0, DARK_HOLE, sides=20)
            self.cyl(x, yc, zb - 0.062, zb - 0.045, hole / 2.0, DARK_HOLE, sides=20)

    def silk_box(self, x, y, w, h, z, color=WHITE):
        self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, z, z + 0.035, color)


# --------------------------------------------------------------------------- helpers
def chamfered_rect(w, l, cuts):
    """Rectangle centred on the origin with optional corner cuts.

    cuts = dict(top_left=(dx,dy), top_right=..., bottom_right=..., bottom_left=...)
    Each tuple replaces the corner by a chamfer from (dx along x) to (dy along y).
    A tuple (dx, dy) means the cut spans dx along the adjacent horizontal edge
    and dy along the adjacent vertical edge.
    """
    xl, xr, yb, yt = -w / 2.0, w / 2.0, -l / 2.0, l / 2.0
    c = cuts or {}
    pts = []
    # walk counter-clockwise starting at bottom-left
    bl = c.get("bottom_left", (0, 0))
    pts += [(xl, yb + bl[1]), (xl + bl[0], yb)]
    br = c.get("bottom_right", (0, 0))
    pts += [(xr - br[0], yb), (xr, yb + br[1])]
    tr = c.get("top_right", (0, 0))
    pts += [(xr, yt - tr[1]), (xr - tr[0], yt)]
    tl = c.get("top_left", (0, 0))
    pts += [(xl + tl[0], yt), (xl, yt - tl[1])]
    # drop duplicates caused by zero cuts
    out = []
    for p in pts:
        if not out or (abs(p[0] - out[-1][0]) > 1e-6 or abs(p[1] - out[-1][1]) > 1e-6):
            out.append(p)
    if abs(out[0][0] - out[-1][0]) < 1e-6 and abs(out[0][1] - out[-1][1]) < 1e-6:
        out.pop()
    return out


def standard_top_pads(b: RxBuilder, xs, zt, zb, y_edge, w=2.15, depth=1.25, hole=0.0):
    for x in xs:
        b.edge_pad_pair(x, y_edge, y_edge + depth, zt, zb, w=w, hole=hole)


# --------------------------------------------------------------------------- individual receivers
def build_radiomaster_rp1() -> RxBuilder:
    W, L, H = 11.0, 13.0, 3.0
    zb, zt = 0.85, 1.70
    b = RxBuilder()
    outline = chamfered_rect(W, L, {
        "top_right": (2.2, 2.2),
        "top_left": (0.45, 0.45),
        "bottom_left": (0.35, 0.35),
        "bottom_right": (0.35, 0.35),
    })
    b.board(outline, zb, zt)

    # bottom side: ESP8285, crystal, passives, pad labels area
    b.qfn_bottom(0.4, -0.5, 5.0, zb)
    b.crystal_bottom(-2.6, 3.4, 3.0, 2.4, zb, hgt=0.70)
    for x, y, rot, col in [
        (3.8, 1.0, 90, BROWN), (4.0, -1.6, 90, TAN), (-4.1, -1.0, 90, BROWN),
        (-4.1, 1.2, 90, TAN), (2.0, -4.0, 0, BROWN), (-1.0, -4.2, 0, TAN),
        (4.0, 4.0, 0, BROWN), (3.4, -3.0, 90, BROWN),
    ]:
        b.passive_bot(x, y, rot=rot, color=col, zb=zb, size=(0.9, 0.45, 0.38))

    # top side
    b.ufl(-3.75, 5.0, zt, total_h=1.28, base=2.5)
    b.led_top(4.15, 4.7, zt, w=1.2, h=0.7, color=WHITE, hgt=0.50)
    b.qfn_top(0.9, 1.9, 4.8, zt, thick=0.85)
    b.crystal_top(-2.9, -0.7, 2.5, 2.0, zt, hgt=0.68, color=METAL_LIGHT)
    b.sot_top(3.9, -0.2, 2.9, 1.6, zt, rot=90, thick=0.55)
    b.qfn_top(-3.5, 2.1, 2.0, zt, thick=0.45, pins=False)
    for x, y, rot, col in [
        (-1.2, 4.7, 0, TAN), (1.5, 4.9, 0, BROWN), (3.4, 3.4, 90, TAN),
        (-1.3, -1.5, 0, BROWN), (0.8, -3.3, 0, TAN), (-3.4, -3.1, 90, BROWN),
        (-3.9, -3.9, 0, TAN), (3.1, -3.2, 90, BROWN), (0.1, -4.5, 0, TAN),
        (-4.2, -0.4, 90, BROWN), (4.4, 1.3, 0, BROWN), (2.6, 4.7, 90, BROWN),
    ]:
        b.passive_top(x, y, rot=rot, color=col, zt=zt, size=(0.95, 0.45, 0.40))
    standard_top_pads(b, [-3.81, -1.27, 1.27, 3.81], zt, zb, -6.5, w=1.80, depth=1.30, hole=0.0)  # solid pads, RX TX 5V G
    # small BOOT pad on the right edge
    b.box(4.55, 5.5, -4.35, -3.45, zt, zt + 0.045, PAD_GOLD)
    b.silk_box(4.0, 5.55, 0.9, 0.12, zt)
    return b


def build_radiomaster_rp3() -> RxBuilder:
    W, L, H = 13.0, 22.0, 4.0
    zb, zt = 1.0, 2.0
    b = RxBuilder()
    outline = chamfered_rect(W, L, {
        "top_left": (3.2, 3.7),
        "top_right": (3.2, 3.7),
        "bottom_left": (0.45, 0.45),
        "bottom_right": (0.45, 0.45),
    })
    b.board(outline, zb, zt)

    # bottom side
    b.qfn_bottom(0.9, 2.0, 5.0, zb)
    b.crystal_bottom(-2.6, -3.9, 3.0, 2.4, zb, hgt=0.70)
    for x, y, rot, col in [
        (4.1, 3.8, 90, BROWN), (4.2, 0.4, 90, TAN), (-4.2, 1.2, 90, BROWN),
        (-4.2, -1.0, 90, TAN), (-4.3, -5.8, 0, BROWN), (-1.5, -6.8, 0, TAN),
        (1.2, -6.9, 0, BROWN), (4.2, -5.5, 90, TAN), (2.8, -0.7, 0, TAN),
        (-3.8, 5.8, 90, BROWN),
    ]:
        b.passive_bot(x, y, rot=rot, color=col, zb=zb, size=(0.95, 0.45, 0.38))

    # top side
    b.ufl(-3.55, 8.35, zt, total_h=1.38, base=2.6)
    b.ufl(3.55, 8.35, zt, total_h=1.38, base=2.6)
    b.qfn_top(-1.9, 2.4, 5.0, zt, thick=0.85)
    b.qfn_top(0.8, 5.0, 3.8, zt, thick=0.70)
    b.crystal_top(-3.9, -0.8, 2.5, 2.0, zt, hgt=0.65, color=METAL_LIGHT)
    b.sot_top(-4.0, 4.0, 2.9, 1.6, zt, rot=90, thick=0.55)
    b.button_top(4.55, 1.0, zt, total_h=2.0, base=2.7)
    b.led_top(4.35, 4.1, zt, w=0.9, h=1.7, color=WHITE, hgt=0.55)
    for x, y, rot, col in [
        (-0.6, 6.9, 0, TAN), (2.9, 6.6, 90, BROWN), (-3.5, 6.3, 0, TAN),
        (2.7, 3.3, 90, BROWN), (-4.5, 1.7, 0, TAN), (0.1, 0.5, 0, BROWN),
        (-1.8, -1.1, 90, TAN), (1.8, -1.0, 90, BROWN), (3.8, -1.8, 0, TAN),
        (-3.4, -4.6, 0, BROWN), (-1.3, -4.8, 0, TAN), (1.2, -4.6, 90, BROWN),
        (3.9, -4.5, 90, TAN), (0.2, -8.0, 0, BROWN), (-2.4, -8.2, 0, TAN),
        (2.7, -8.2, 0, BROWN),
    ]:
        b.passive_top(x, y, rot=rot, color=col, zt=zt, size=(0.95, 0.45, 0.40))
    standard_top_pads(b, [-3.81, -1.27, 1.27, 3.81], zt, zb, -11.0, w=2.05, depth=1.45, hole=1.0)  # hole pads, R T 5V G
    # silk corner marks
    b.silk_box(0.0, 10.55, 6.5, 0.12, zt)
    return b


def build_radiomaster_rp4td() -> RxBuilder:
    W, L, H = 16.3, 23.7, 4.0
    zb, zt = 1.0, 2.0
    b = RxBuilder()
    outline = chamfered_rect(W, L, {
        "top_left": (3.3, 4.1),
        "top_right": (3.3, 4.1),
        "bottom_left": (1.0, 1.0),
        "bottom_right": (1.0, 1.0),
    })
    b.board(outline, zb, zt)

    # bottom side
    b.qfn_bottom(0.6, 0.3, 7.0, zb)
    b.crystal_bottom(4.1, -5.6, 3.0, 2.4, zb, hgt=0.70)
    b.qfn_bottom(-4.3, -5.0, 3.0, zb, thick=0.80)
    for x, y, rot, col in [
        (5.3, 3.0, 90, BROWN), (5.3, 0.0, 90, TAN), (-5.5, 2.0, 90, BROWN),
        (-5.5, -0.4, 90, TAN), (-5.3, -7.7, 0, BROWN), (4.8, 3.9, 0, TAN),
        (-2.0, -7.7, 0, BROWN), (1.8, -7.7, 0, TAN), (-1.0, 4.6, 0, TAN),
        (2.4, 4.8, 0, BROWN),
    ]:
        b.passive_bot(x, y, rot=rot, color=col, zb=zb, size=(0.95, 0.45, 0.38))
    # Tag-Connect style debug pads (bottom left)
    for i, yy in enumerate([-7.4, -6.1, -4.8]):
        b.cyl(-5.6, yy, zb - 0.045, zb, 0.42, PAD_GOLD, sides=16)
        b.cyl(-5.6, yy, zb - 0.06, zb - 0.045, 0.18, DARK_HOLE, sides=12)

    # top side
    b.ufl(-4.55, 9.0, zt, total_h=1.48, base=2.6)
    b.ufl(4.55, 9.0, zt, total_h=1.48, base=2.6)
    b.box(-0.9, 0.9, 8.8, 10.6, zt, zt + 0.55, WHITE)
    b.box(-0.55, 0.55, 9.2, 10.2, zt + 0.55, zt + 0.85, LED_RED)
    b.qfn_top(-3.0, 3.0, 4.8, zt, thick=0.85)
    b.qfn_top(3.0, 3.0, 4.8, zt, thick=0.85)
    b.crystal_top(0.0, -0.6, 2.6, 2.1, zt, hgt=0.66, color=METAL_LIGHT)
    b.qfn_top(0.0, -5.0, 4.0, zt, thick=0.75)
    b.sot_top(-5.1, 0.6, 2.9, 1.6, zt, rot=90, thick=0.55)
    b.sot_top(5.1, 0.6, 2.9, 1.6, zt, rot=90, thick=0.55)
    b.button_top(-6.15, 5.2, zt, total_h=2.0, base=2.8)
    for x, y, rot, col in [
        (-0.4, 6.3, 0, TAN), (1.3, 6.4, 90, BROWN), (-5.3, 8.2, 0, TAN),
        (5.3, 8.1, 0, BROWN), (-0.4, 1.7, 90, TAN), (0.2, -3.0, 0, BROWN),
        (-1.0, -3.6, 90, TAN), (-5.0, -1.4, 0, TAN), (-5.1, -2.6, 0, BROWN),
        (5.0, -1.5, 0, BROWN), (5.1, -2.7, 0, TAN), (-1.9, -7.7, 0, BROWN),
        (1.0, -7.8, 0, TAN), (3.3, -7.8, 90, BROWN), (-4.0, -7.5, 0, TAN),
        (1.8, 5.7, 90, BROWN), (-2.2, 5.8, 0, TAN),
    ]:
        b.passive_top(x, y, rot=rot, color=col, zt=zt, size=(0.95, 0.45, 0.40))
    standard_top_pads(b, [-3.81, -1.27, 1.27, 3.81], zt, zb, -11.85, w=1.80, depth=1.45, hole=0.0)  # solid pads, RX TX 5V GND
    return b


def build_tbs_crossfire_nano() -> RxBuilder:
    W, L, H = 11.0, 18.0, 3.6
    zb, zt = 0.9, 1.9
    b = RxBuilder()
    outline = chamfered_rect(W, L, {
        "top_left": (0.45, 0.45), "top_right": (0.45, 0.45),
        "bottom_left": (0.45, 0.45), "bottom_right": (0.45, 0.45),
    })
    b.board(outline, zb, zt)

    # bottom side
    b.qfn_bottom(0.3, 0.4, 5.4, zb)
    b.crystal_bottom(-3.1, -2.3, 2.5, 2.0, zb, hgt=0.62)
    for x, y, rot, col in [
        (3.8, 3.1, 90, BROWN), (3.9, -0.4, 90, TAN), (-4.0, 3.5, 0, TAN),
        (2.8, -3.3, 90, BROWN), (-2.5, -4.2, 0, TAN), (0.9, 4.3, 0, BROWN),
        (-3.9, -5.3, 0, BROWN),
    ]:
        b.passive_bot(x, y, rot=rot, color=col, zb=zb, size=(0.95, 0.45, 0.38))

    # top side
    b.ufl(-3.15, 6.6, zt, total_h=1.68, base=2.5)
    b.button_top(0.25, 6.65, zt, total_h=1.55, base=2.5)
    b.led_top(3.25, 6.7, zt, w=0.9, h=1.3, color=WHITE, hgt=0.45)
    b.qfn_top(0.65, 1.6, 6.2, zt, thick=0.95)
    b.crystal_top(-3.15, -2.5, 3.0, 2.4, zt, hgt=0.65, color=METAL_LIGHT)
    b.sot_top(3.7, -2.4, 2.9, 1.6, zt, rot=90, thick=0.55)
    b.qfn_top(-3.2, 1.2, 2.1, zt, thick=0.45, pins=False)
    for x, y, rot, col in [
        (4.1, 4.7, 0, TAN), (2.5, 4.9, 90, BROWN), (-0.9, 4.8, 0, TAN),
        (4.2, 1.9, 90, BROWN), (4.1, 0.1, 90, TAN), (-4.3, 4.6, 0, BROWN),
        (-2.2, 0.5, 90, TAN), (-1.9, -1.3, 0, BROWN), (0.2, -2.0, 0, TAN),
        (1.9, -0.9, 90, BROWN), (3.2, -4.7, 0, TAN), (-3.6, -5.3, 0, BROWN),
        (0.1, -4.7, 0, TAN),
    ]:
        b.passive_top(x, y, rot=rot, color=col, zt=zt, size=(0.95, 0.45, 0.40))

    # 2.54 mm front row (GND, 5V, CH1, CH2) along the pad edge
    for x in [-3.81, -1.27, 1.27, 3.81]:
        b.round_pad_pair(x, -L / 2 + 0.9, zt, zb, r=0.92, hole=0.50)  # 1.0 mm holes on 2.54 mm pitch
    # 2.0 mm side row (CH3, CH4, SCL, SDA) on the left edge
    for y in [-2.8, -0.8, 1.2, 3.2]:
        b.round_pad_pair(-W / 2 + 1.0, y, zt, zb, r=0.78, hole=0.34)
    # keep-out corner ticks / pin-1 square pad accent
    b.box(-W / 2 + 0.08, -W / 2 + 0.95, -L / 2 + 0.08, -L / 2 + 1.0, zt + 0.045, zt + 0.06, PAD_GOLD)
    return b


def build_tbs_crossfire_diversity_nano() -> RxBuilder:
    W, L, H = 18.0, 24.0, 5.0
    zb, zt = 1.0, 3.0  # thicker substrate so the modelled envelope hits the 5 mm rating
    b = RxBuilder()
    outline = chamfered_rect(W, L, {
        "top_left": (0.35, 0.35),
        "top_right": (1.55, 1.55),
        "bottom_left": (0.35, 0.35),
        "bottom_right": (0.35, 0.35),
    })
    b.board(outline, zb, zt)

    # bottom side
    b.qfn_bottom(-3.3, -4.8, 5.0, zb)
    b.crystal_bottom(3.2, -7.2, 3.0, 2.4, zb, hgt=0.70)
    b.qfn_bottom(3.3, -1.2, 4.4, zb, thick=0.80)
    for x, y, rot, col in [
        (5.3, 3.6, 90, BROWN), (5.3, 0.7, 90, TAN), (-5.4, 1.9, 90, BROWN),
        (-5.4, -0.4, 90, TAN), (-4.2, 5.6, 0, TAN), (-0.9, 5.8, 0, BROWN),
        (1.0, 5.8, 0, TAN), (4.9, 6.9, 90, BROWN), (-1.6, 2.6, 0, BROWN),
        (1.7, 2.6, 0, TAN), (-5.2, -8.7, 0, BROWN), (-1.8, -8.8, 0, TAN),
        (1.3, -9.2, 90, BROWN), (5.4, -5.0, 90, TAN), (3.0, 2.7, 0, TAN),
        (-2.6, -0.5, 90, BROWN),
    ]:
        b.passive_bot(x, y, rot=rot, color=col, zb=zb, size=(0.95, 0.45, 0.38))

    # top side
    b.ufl(2.2, 10.35, zt, total_h=1.48, base=2.6)
    b.ufl(6.1, 7.55, zt, total_h=1.48, base=2.6)
    b.button_top(7.3, 4.3, zt, total_h=2.0, base=2.7)
    # 5.0 mm published envelope: button top = 3.0 + 2.0 = 5.0 mm
    b.led_top(-1.7, 10.7, zt, w=1.2, h=0.7, color=LED_GREEN, hgt=0.50)
    b.led_top(-0.3, 10.7, zt, w=1.2, h=0.7, color=LED_RED, hgt=0.50)
    b.qfn_top(-4.4, -2.2, 5.0, zt, thick=0.85)
    b.qfn_top(1.8, -4.8, 5.0, zt, thick=0.85)
    b.qfn_top(-0.6, 3.6, 4.6, zt, thick=0.80)
    b.crystal_top(-3.5, 1.1, 3.0, 2.4, zt, hgt=0.65, color=METAL_LIGHT)
    b.sot_top(3.2, 7.1, 2.9, 1.6, zt, rot=0, thick=0.55)
    for x, y, rot, col in [
        (4.4, 6.2, 90, TAN), (1.3, 6.8, 0, BROWN), (-0.9, 6.4, 0, TAN),
        (5.6, 2.8, 90, BROWN), (5.7, 0.9, 90, TAN), (-6.1, 4.9, 0, BROWN),
        (-6.1, 3.4, 0, TAN), (-3.0, 6.6, 0, BROWN), (2.7, 2.9, 90, BROWN),
        (4.2, -0.5, 90, TAN), (4.1, -5.9, 0, BROWN), (-4.9, -5.6, 0, TAN),
        (-1.9, -5.7, 0, BROWN), (0.6, 0.6, 90, TAN), (-1.1, -0.8, 0, BROWN),
        (0.3, 2.1, 0, BROWN), (-2.6, 3.9, 90, TAN), (1.9, 0.6, 90, BROWN),
        (6.4, -2.5, 0, TAN), (-6.3, -2.8, 0, BROWN), (-6.3, -4.2, 0, TAN),
        (0.6, -8.0, 0, BROWN), (-0.9, -7.7, 0, TAN), (4.1, -8.6, 0, BROWN),
    ]:
        b.passive_top(x, y, rot=rot, color=col, zt=zt, size=(0.95, 0.45, 0.40))

    # 2.54 mm front row, six pads (CH4..CH1, 5V IN, GND) along the pad edge
    for x in [-6.35, -3.81, -1.27, 1.27, 3.81, 6.35]:
        b.round_pad_pair(x, -L / 2 + 0.95, zt, zb, r=0.92, hole=0.50)  # 1.0 mm holes on 2.54 mm pitch
    # 2.0 mm side row, eight pads along the left edge
    for y in [-10.2, -8.2, -6.2, -4.2, -2.2, -0.2, 1.8, 3.8]:
        b.round_pad_pair(-W / 2 + 1.0, y, zt, zb, r=0.78, hole=0.34)
    return b


BUILDERS = {
    "tbs_crossfire_nano_rx": build_tbs_crossfire_nano,
    "tbs_crossfire_diversity_nano_rx": build_tbs_crossfire_diversity_nano,
    "radiomaster_rp1_v2": build_radiomaster_rp1,
    "radiomaster_rp3_v2": build_radiomaster_rp3,
    "radiomaster_rp4td": build_radiomaster_rp4td,
}


def build_pin_header() -> RxBuilder:
    """Straight 1x4 2.54 mm pitch male pin header (through-hole).

    Model frame: pin row along X centred at x = 0, y = 0; z = 0 at the PCB top face;
    pins at x = -3.81, -1.27, +1.27, +3.81 mm (pin 1 at -X).  The black insulator is
    10.16 x 2.5 mm, 2.5 mm high; 0.64 mm square posts reach 8.5 mm above the board and
    extend 3.0 mm below it as solder tails.
    """
    b = RxBuilder()
    hx, hy = HEADER_BODY_X / 2.0, HEADER_BODY_Y / 2.0
    # Insulator with a slight two-step bevel so highlights catch the top edges.
    b.box(-hx, hx, -hy, hy, 0.0, HEADER_PLASTIC_H - 0.20, HEADER_PLASTIC)
    b.box(-hx + 0.12, hx - 0.12, -hy + 0.12, hy - 0.12, HEADER_PLASTIC_H - 0.20, HEADER_PLASTIC_H, HEADER_PLASTIC)
    # Pin-1 paint mark on the insulator top at the -X end.
    b.box(-hx + 0.28, -hx + 0.78, -hy + 0.45, hy - 0.45, HEADER_PLASTIC_H, HEADER_PLASTIC_H + 0.015, WHITE)
    # Four 0.64 mm square posts, through-hole tails and exposed tops.
    hp = HEADER_PIN / 2.0
    for x in HEADER_XS:
        b.box(x - hp, x + hp, -hp, hp, -HEADER_PIN_TAIL, 0.45, HEADER_PIN_GOLD)
        b.box(x - hp, x + hp, -hp, hp, HEADER_PLASTIC_H - 0.1, HEADER_PIN_H - 0.22, HEADER_PIN_GOLD)
        # small tapered tip
        b.box(x - hp * 0.65, x + hp * 0.65, -hp * 0.65, hp * 0.65, HEADER_PIN_H - 0.22, HEADER_PIN_H, HEADER_PIN_GOLD)
    # Subtle moulded end ribs on the insulator (cosmetic, still inside the envelope).
    for sx in (-1, 1):
        b.box(sx * (hx - 0.14) - 0.10, sx * (hx - 0.14) + 0.10, -hy + 0.8, hy - 0.8, 0.0, 0.25, HEADER_PLASTIC)
    return b


HEADER_CATALOG = {
    "slug": HEADER_SLUG,
    "name": "1x4 2.54 mm male pin header",
    "short": "1x4 2.54 mm header",
    "manufacturer": "generic straight through-hole header",
    "kind": "pin_header",
    "pins": 4,
    "pitch_mm": HEADER_PITCH,
    "pin_section_mm": HEADER_PIN,
    "width": 10.16,
    "length": 2.5,
    "thickness": 8.5,
    "tail_below_pcb_mm": HEADER_PIN_TAIL,
    "insulator_height_mm": HEADER_PLASTIC_H,
    "footprint_pad_mm": HEADER_PAD,
    "drill_mm": HEADER_DRILL,
    "pins_x_mm": [-3.81, -1.27, 1.27, 3.81],
    "pads": "1 RX, 2 TX, 3 5V, 4 GND (pin 1 at -X; receiver-side names)",
    "note": "Straight vertical 1x4 male header; a 4-pin female jumper cable plugs down from above. Pin row along X at footprint y = 0.",
}


# RxBuilder.crystal_bottom is defined below as a mixin-style helper.
def _crystal_bottom(self, x, y, w, h, zb, hgt=0.62, color=METAL_LIGHT):
    self.box(x - w / 2, x + w / 2, y - h / 2, y + h / 2, zb - 0.10, zb, METAL_DARK)
    self.box(x - w / 2 + 0.18, x + w / 2 - 0.18, y - h / 2 + 0.18, y + h / 2 - 0.18,
             zb - hgt, zb - 0.10, color)
    self.box(x - w / 2 + 0.32, x - w / 2 + 0.62, y + h / 2 - 0.58, y + h / 2 - 0.30,
             zb - hgt - 0.015, zb - hgt, METAL_DARK)


RxBuilder.crystal_bottom = _crystal_bottom


# --------------------------------------------------------------------------- GLB export
def _material_for(rgb):
    r, g, b = (float(c) for c in rgb[:3])
    if r > 0.45 and g > 0.28 and b < 0.25:
        metal, rough = 0.85, 0.32  # gold / brass
    elif abs(r - g) < 0.08 and abs(g - b) < 0.08 and r > 0.30:
        metal, rough = 0.75, 0.36  # silver / steel / tin
    elif max(r, g, b) < 0.08:
        metal, rough = 0.05, 0.58  # solder mask / epoxy
    else:
        metal, rough = 0.10, 0.55
    return metal, rough


def _tessellate_builder(b: RxBuilder):
    """Return [(rgb, positions Nx3, normals Nx3)] in glTF's Y-up metre frame.

    X = model X, Y = model Z (height), Z = -model Y (towards the pad side).
    """
    by_color = defaultdict(list)
    for shape, rgb, _name in b.items:
        for solid in shape.solids():
            verts, tris = solid.tessellate(0.08, 0.35)
            arr = np.array([[v.X, v.Y, v.Z] for v in verts], dtype=np.float64)
            for tri in tris:
                a, b_, c = arr[list(tri)]
                n = np.cross(b_ - a, c - a)
                ln = np.linalg.norm(n)
                if ln < 1e-12:
                    continue
                n = n / ln
                pts = np.vstack([a, b_, c])
                gpts = np.column_stack([pts[:, 0], pts[:, 2], -pts[:, 1]])
                gn = np.tile(np.array([n[0], n[2], -n[1]]), (3, 1))
                by_color[tuple(round(float(x), 4) for x in rgb)].append((gpts, gn))
    groups = []
    for rgb, tri_list in sorted(by_color.items(), key=lambda kv: kv[0]):
        pos = np.vstack([t[0] for t in tri_list]) / 1000.0
        nrm = np.vstack([t[1] for t in tri_list])
        nrm = nrm / np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        groups.append((rgb, pos.astype(np.float32), nrm.astype(np.float32)))
    return groups


def _receiver_glb_entry(slug: str, b: RxBuilder, align_pad_edge: bool):
    cat, dk = CATALOG[slug], DOCK[slug]
    groups = _tessellate_builder(b)
    if align_pad_edge:
        # Align selected CRSF pad centres with the header pins at Z = +DOCK_GAP.
        translation = (dk["offset_x"] / 1000.0, dk["lift"] / 1000.0, dk["overlay_z"] / 1000.0)
    else:
        translation = (0.0, 0.0, 0.0)
    extras = {
        "product": cat["name"],
        "kind": "receiver",
        "length_mm": cat["length"],
        "width_mm": cat["width"],
        "thickness_mm": cat["thickness"],
        "antennas": cat["antennas"],
        "pad_holes": cat["pad_holes"],
        "pad_alignment": "through-hole pads: receiver PCB rests on the black header spacer; header pins pass through the pad holes" if cat["pad_holes"] else "solid edge pads: receiver PCB rests on the black header spacer; body shifted away from the header so each pad front edge touches its pin face with the pin directly in front of the pad centre (no pin through the PCB)",
        "dock": dk,
    }
    return slug, groups, translation, extras


def _header_glb_entry(header_builder: RxBuilder, align_pad_edge: bool):
    groups = _tessellate_builder(header_builder)
    # Header pin row sits at overlay Z = +DOCK_GAP; every receiver's CRSF pads align to it.
    translation = (0.0, 0.0, (DOCK_GAP / 1000.0) if align_pad_edge else 0.0)
    extras = {
        "product": HEADER_CATALOG["name"],
        "kind": "pin_header",
        "pins": HEADER_CATALOG["pins"],
        "pitch_mm": HEADER_CATALOG["pitch_mm"],
        "width_mm": HEADER_CATALOG["width"],
        "length_mm": HEADER_CATALOG["length"],
        "thickness_mm": HEADER_CATALOG["thickness"],
    }
    return HEADER_SLUG, groups, translation, extras


def write_receiver_glb(path, builders, header_builder, align_pad_edge=True):
    """Write a standalone GLB containing the 1x4 header and the given receiver bodies.

    Node order is always: header first, then receivers in MODEL_ORDER.  With
    align_pad_edge=True the header pin row is at Z = +DOCK_GAP and each receiver pad
    edge is at Z = 0, with antennas pointing towards -Z (up in a top view).
    """
    g = GLTF2()
    blob = bytearray()
    mat_index = {}

    def add_view(data: bytes, target: int):
        while len(blob) % 4:
            blob.append(0)
        off = len(blob)
        blob.extend(data)
        g.bufferViews.append(BufferView(buffer=0, byteOffset=off, byteLength=len(data), target=target))
        return len(g.bufferViews) - 1

    def add_material(rgb):
        key = tuple(round(float(c), 4) for c in rgb)
        if key not in mat_index:
            metal, rough = _material_for(key)
            g.materials.append(Material(
                name="rgb_%02x%02x%02x" % tuple(int(round(min(1.0, max(0.0, c)) * 255)) for c in key),
                pbrMetallicRoughness=PbrMetallicRoughness(
                    baseColorFactor=[key[0], key[1], key[2], 1.0],
                    metallicFactor=metal,
                    roughnessFactor=rough,
                ),
                doubleSided=True,
            ))
            mat_index[key] = len(g.materials) - 1
        return mat_index[key]

    entries = [_header_glb_entry(header_builder, align_pad_edge)]
    for slug in [s for s in MODEL_ORDER if s in builders]:
        entries.append(_receiver_glb_entry(slug, builders[slug], align_pad_edge))

    root_children = []
    for slug, groups, translation, extras in entries:
        child_indices = []
        for gi, (rgb, pos, nrm) in enumerate(groups):
            pv = add_view(pos.tobytes(), 34962)
            nv = add_view(nrm.tobytes(), 34962)
            pa = Accessor(
                bufferView=pv, componentType=5126, count=len(pos), type="VEC3",
                min=[float(v) for v in pos.min(axis=0)], max=[float(v) for v in pos.max(axis=0)],
            )
            na = Accessor(bufferView=nv, componentType=5126, count=len(nrm), type="VEC3")
            g.accessors.extend([pa, na])
            g.meshes.append(Mesh(
                name=f"{slug}__mat{gi}",
                primitives=[Primitive(
                    attributes=Attributes(POSITION=len(g.accessors) - 2, NORMAL=len(g.accessors) - 1),
                    material=add_material(rgb), mode=4,
                )],
            ))
            cnode = Node(name=f"{slug}__part_{gi}", mesh=len(g.meshes) - 1)
            g.nodes.append(cnode)
            child_indices.append(len(g.nodes) - 1)
        g.nodes.append(Node(
            name=slug,
            children=child_indices,
            translation=[float(v) for v in translation],
            extras=extras,
        ))
        root_children.append(len(g.nodes) - 1)

    g.scenes.append(Scene(name="receiver_bay_overlay", nodes=root_children))
    g.scene = 0
    g.nodes.append(Node(name="ReceiverBayOverlay", children=root_children))
    # Use an explicit wrapper root so the header and receiver nodes are siblings.
    g.scenes[0].nodes = [len(g.nodes) - 1]
    g.assets = [Asset(version="2.0", generator="CRSF-ELRS-Receiver-Bay tools/generate_receivers.py")]
    g.buffers = [Buffer(byteLength=len(blob))]
    g.set_binary_blob(bytes(blob))
    g.save_binary(path)
    print("wrote", os.path.relpath(path, ROOT), f"({len(blob) / 1e6:.2f} MB, {len(root_children)} top-level nodes)")


# --------------------------------------------------------------------------- KiCad footprint
_NS = uuid.UUID("6f0e4a9e-1a63-4c74-a0d8-4f7e8b6f4a10")


def _u(key: str) -> str:
    return str(uuid.uuid5(_NS, key))


def _fl(x1, y1, x2, y2, layer, width=0.12, key="l"):
    return (
        f'\t(fp_line (start {x1:.3f} {y1:.3f}) (end {x2:.3f} {y2:.3f})\n'
        f'\t\t(stroke (width {width}) (type solid)) (layer "{layer}") (uuid "{_u(key)}")\n\t)'
    )


def _fp_rect(x0, y0, x1, y1, layer, width=0.12, key="r"):
    return "\n".join([
        _fl(x0, y0, x1, y0, layer, width, key + "a"),
        _fl(x1, y0, x1, y1, layer, width, key + "b"),
        _fl(x1, y1, x0, y1, layer, width, key + "c"),
        _fl(x0, y1, x0, y0, layer, width, key + "d"),
    ])


def _fp_circle(cx, cy, r, layer, width=0.12, key="c"):
    return (
        f'\t(fp_circle (center {cx:.3f} {cy:.3f}) (end {cx + r:.3f} {cy:.3f})\n'
        f'\t\t(stroke (width {width}) (type solid)) (fill none) (layer "{layer}") (uuid "{_u(key)}")\n\t)'
    )


def _fp_text(text, x, y, layer, size=0.6, thick=0.09, key="t"):
    return (
        f'\t(fp_text user "{text}" (at {x:.3f} {y:.3f} 0)\n'
        f'\t\t(layer "{layer}")\n\t\t(uuid "{_u(key)}")\n'
        f'\t\t(effects (font (size {size} {size}) (thickness {thick})))\n\t)'
    )


def _prop(name, value, x, y, layer, hide=False, size=1.0):
    h = "\n\t\t(hide yes)" if hide else ""
    return (
        f'\t(property "{name}" "{value}" (at {x:.3f} {y:.3f} 0)\n'
        f'\t\t(layer "{layer}"){h}\n\t\t(uuid "{_u("prop" + name)}")\n'
        f'\t\t(effects (font (size {size} {size}) (thickness 0.15)))\n\t)'
    )


def _pad_pth(num, x, y, size, drill, shape, key):
    return (
        f'\t(pad "{num}" thru_hole {shape} (at {x:.3f} {y:.3f}) (size {size:.3f} {size:.3f}) (drill {drill:.3f})\n'
        f'\t\t(layers "*.Cu" "*.Mask") (remove_unused_layers no) (uuid "{_u("pad" + key)}")\n\t)'
    )


def footprint_extents() -> dict:
    """Header hard keepout and composite receiver overhang extents (footprint local mm)."""
    rxs0, rxs1, rys0, rys1 = [], [], [], []
    for slug in MODEL_ORDER:
        cat, dk = CATALOG[slug], DOCK[slug]
        rxs0.append(dk["x_shift"] - cat["width"] / 2.0)
        rxs1.append(dk["x_shift"] + cat["width"] / 2.0)
        rys0.append(-(cat["length"] - cat["pad_inset_mm"]) - dk["away_from_header_mm"])
        rys1.append(dk["board_edge_local_y_mm"])
    rx0, rx1, ry0, ry1 = min(rxs0), max(rxs1), min(rys0), max(rys1)
    hx, hy = HEADER_BODY_X / 2.0, HEADER_BODY_Y / 2.0
    bx0, bx1 = min(rx0, -hx), max(rx1, hx)
    by0, by1 = min(ry0, -hy), max(ry1, hy)
    cx = HEADER_SILK_X + COURTYARD_MARGIN
    cy = HEADER_SILK_Y + COURTYARD_MARGIN
    return {
        "receiver_x0": rx0, "receiver_y0": ry0, "receiver_x1": rx1, "receiver_y1": ry1,
        "body_x0": bx0, "body_y0": by0, "body_x1": bx1, "body_y1": by1,
        "x0": -cx, "y0": -cy, "x1": cx, "y1": cy,
        "height": by1 - by0,
        "width": bx1 - bx0,
    }


def make_footprint_text() -> str:
    ext = footprint_extents()
    x0, x1, y0, y1 = ext["x0"], ext["x1"], ext["y0"], ext["y1"]
    bx0, bx1, by0, by1 = ext["body_x0"], ext["body_x1"], ext["body_y0"], ext["body_y1"]
    rx0, rx1, ry0, ry1 = ext["receiver_x0"], ext["receiver_x1"], ext["receiver_y0"], ext["receiver_y1"]
    hx, hy = HEADER_BODY_X / 2.0, HEADER_BODY_Y / 2.0
    sx, sy = HEADER_SILK_X, HEADER_SILK_Y
    lines = [
        f'(footprint "{FOOTPRINT_NAME}"',
        '\t(version 20240108)',
        '\t(generator "pcbnew")',
        '\t(generator_version "8.0")',
        '\t(layer "F.Cu")',
        '\t(descr "CRSF/ELRS receiver bay: straight through-hole 1x4 2.54 mm pitch male pin header (pin1 RX, pin2 TX, pin3 5V, pin4 GND) + pad-aligned 3D overlay of TBS Crossfire Nano RX, TBS Crossfire Diversity Nano RX, RadioMaster RP1 V2, RP3 V2 and RP4TD. Every receiver PCB rests on the black header insulator. Selected CRSF pads line up with pins 1..4 in X; hole pads (TBS Nano/Diversity, RP3) take the pins; no-through-hole edge pads (RP1/RP4TD) shift away 0.97/1.045 mm so their pad front edges touch the pin faces with the pins directly in front of the pad centres; TBS Diversity body shifts left 2.54 mm so pins 1..4 meet CH2/CH1/5V/GND.")',
        '\t(tags "CRSF ELRS Crossfire receiver pin header 2.54mm 1x4 RP1 RP3 RP4TD dock pad-aligned")',
        _prop("Reference", "REF**", 0, 5.8, "F.SilkS"),
        _prop("Value", FOOTPRINT_NAME, 0, 7.0, "F.Fab"),
        _prop("Footprint", "", 0, 0, "F.Fab", hide=True, size=1.27),
        _prop("Datasheet", "", 0, 0, "F.Fab", hide=True, size=1.27),
        _prop("Description", "CRSF/ELRS receiver dock: 1x4 2.54 mm male header + pad-aligned receiver overlay (pins 1 RX, 2 TX, 3 5V, 4 GND)", 0, 0, "F.Fab", hide=True, size=1.27),
        '\t(attr through_hole)',
        # ---- silkscreen: header outline + pin-1 mark + labels, and the composite receiver overhang ----
        _fp_rect(-sx, -sy, sx, sy, "F.SilkS", 0.12, "skhdr"),
        _fl(-5.25, -1.95, -4.60, -1.95, "F.SilkS", 0.18, "sk_p1a"),
        _fl(-5.25, -1.95, -5.25, -1.55, "F.SilkS", 0.18, "sk_p1b"),
        # Receiver overhang silk: exact union of the five docked PCB outlines.  The top edge
        # stops at the header outline so the two silhouettes meet without crossing the pads.
        _fl(rx0, ry0, rx1, ry0, "F.SilkS", 0.12, "skrxb"),
        _fl(rx0, ry0, rx0, ry1, "F.SilkS", 0.12, "skrxl"),
        _fl(rx1, ry0, rx1, ry1, "F.SilkS", 0.12, "skrxr"),
        _fl(rx0, ry1, -sx, ry1, "F.SilkS", 0.12, "skrxtl"),
        _fl(sx, ry1, rx1, ry1, "F.SilkS", 0.12, "skrxtr"),
        _fp_text("RX", HEADER_XS[0], 2.25, "F.SilkS", 0.80, 0.12, "lbl_rx"),
        _fp_text("TX", HEADER_XS[1], 2.25, "F.SilkS", 0.80, 0.12, "lbl_tx"),
        _fp_text("5V", HEADER_XS[2], 2.25, "F.SilkS", 0.80, 0.12, "lbl_5v"),
        _fp_text("GND", HEADER_XS[3], 2.25, "F.SilkS", 0.80, 0.12, "lbl_gnd"),
        _fp_text("CRSF/ELRS RX  PIN1", 0, 3.35, "F.SilkS", 0.80, 0.12, "txt1"),
        _fp_text("18 x 24 mm MAX", bx0 + 3.6, by0 + 1.1, "F.Fab", 0.6, 0.09, "txt3"),
        # ---- fabrication layer: header + per-receiver docked footprint outlines ----
        _fp_rect(-hx, -hy, hx, hy, "F.Fab", 0.10, "fabconn"),
        _fp_rect(bx0, by0, bx1, by1, "F.Fab", 0.10, "fabouter"),
        _fl(-HEADER_XS[0] - 0.85, 0.85, -HEADER_XS[0] - 0.85, -0.85, "F.Fab", 0.1, "fabp1"),
        # ---- courtyard ----
        _fp_rect(x0, y0, x1, y1, "F.CrtYd", 0.05, "crt"),
    ]
    for slug in MODEL_ORDER:
        cat, dk = CATALOG[slug], DOCK[slug]
        rx0, rx1 = dk["x_shift"] - cat["width"] / 2.0, dk["x_shift"] + cat["width"] / 2.0
        ry0 = -(cat["length"] - cat["pad_inset_mm"]) - dk["away_from_header_mm"]
        ry1 = dk["board_edge_local_y_mm"]
        lines.append(_fp_rect(rx0, ry0, rx1, ry1, "F.Fab", 0.05, f"fabrx_{slug}"))
        # pad-centre reference line on F.Fab (header pin row, +y = 0)
        lines.append(_fl(rx0, 0.0, rx1, 0.0, "F.Fab", 0.05, f"fabline_{slug}"))
    # 1x4 2.54 mm straight male header, through-hole: pin 1 square pad, 2-4 oval.
    for i, x in enumerate(HEADER_XS):
        lines.append(_pad_pth(str(i + 1), x, 0.0, HEADER_PAD, HEADER_DRILL,
                              "rect" if i == 0 else "oval", f"p{i + 1}"))
    # 3D models: header first, then pad-aligned receivers.
    lines.append(
        f'\t(model "{HEADER_MODEL}"\n\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0))\n\t)'
    )
    for slug in MODEL_ORDER:
        dk = DOCK[slug]
        ox = 0.0 if abs(dk["offset_x"]) < 0.0005 else dk["offset_x"]
        lines.append(
            f'\t(model "${{KIPRJMOD}}/models/{slug}.step"\n'
            f'\t\t(offset (xyz {ox:.3f} {dk["offset_y"]:.3f} {dk["lift"]:.3f})) '
            f'(scale (xyz 1 1 1)) (rotate (xyz 0 0 0))\n\t)'
        )
    lines.append(")\n")
    return "\n".join(lines)


# --------------------------------------------------------------------------- main
def main():
    os.makedirs(RX_DIR, exist_ok=True)

    if "--footprint-only" in sys.argv:
        fp_path = os.path.join(PRETTY, FOOTPRINT_NAME + ".kicad_mod")
        with open(fp_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(make_footprint_text())
        print("wrote", os.path.relpath(fp_path, ROOT))
        return

    def bbox_of(b):
        mins = np.array([np.inf, np.inf, np.inf])
        maxs = -mins
        for shape, _rgb, _name in b.items:
            bb = shape.bounding_box()
            mins = np.minimum(mins, [bb.min.X, bb.min.Y, bb.min.Z])
            maxs = np.maximum(maxs, [bb.max.X, bb.max.Y, bb.max.Z])
        return mins, maxs

    def bbox_json(mins, maxs):
        return {
            "x": [round(float(mins[0]), 3), round(float(maxs[0]), 3)],
            "y": [round(float(mins[1]), 3), round(float(maxs[1]), 3)],
            "z": [round(float(mins[2]), 3), round(float(maxs[2]), 3)],
        }

    builders = {}
    ext = footprint_extents()
    max_height = max(max(DOCK[s]["lift"] + CATALOG[s]["thickness"] for s in MODEL_ORDER), HEADER_PIN_H)
    catalog_out = {
        "generated_by": "tools/generate_receivers.py",
        "copyright": "Copyright (c) 2026 Fortney Manufacturing LLC",
        "license": "CERN-OHL-S-2.0",
        "dock": {
            "header": "1x4 2.54 mm pitch straight male pin header, through-hole (0.64 mm square pins, 10.16 x 2.5 mm insulator, 8.5 mm above PCB)",
            "dock_pinout": {"1": "RX (receiver input -> carrier UART TX / CRSF_TX)",
                            "2": "TX (receiver output -> carrier UART RX / CRSF_RX)",
                            "3": "5V", "4": "GND"},
            "pad_alignment_rule": "Every receiver PCB underside rests on the black header insulator (lift = 2.5 mm - PCB underside). Selected CRSF pads line up one-for-one with header pins 1..4 in X. Through-hole rows (TBS Nano, TBS Diversity, RP3 V2) sit on the pins so the pins pass through the holes. No-through-hole edge-pad rows (RP1 V2, RP4TD) have no holes: they are shifted away from the header by inset + pin/2 (0.97 / 1.045 mm) so each pad front edge touches the pin face at local y = -0.32 mm and the pin sits directly in front of the pad centre; no pin passes through the PCB.",
            "pin1_x_mm": HEADER_XS[0],
            "header_pin_xs_mm": HEADER_XS,
            "header_pin_y_mm": 0.0,
            "overlay_header_row_z_mm": DOCK_GAP,
            "header_plastic_h_mm": HEADER_PLASTIC_H,
            "header_pin_h_mm": HEADER_PIN_H,
            "header_pin_tail_mm": HEADER_PIN_TAIL,
            "courtyard_margin_mm": COURTYARD_MARGIN,
            "under_board_margin_mm": UNDER_BOARD_MARGIN,
            "under_board_clearance_mm": round(min(DOCK[s]["lift"] for s in MODEL_ORDER), 3),
            "under_board_max_component_mm": round(
                min(DOCK[s]["lift"] for s in MODEL_ORDER) - UNDER_BOARD_MARGIN, 3),
            "receiver_union_xy_mm": [
                max(CATALOG[s]["width"] for s in MODEL_ORDER),
                max(CATALOG[s]["length"] for s in MODEL_ORDER),
            ],
            "receiver_union_local_mm": [round(ext["receiver_x0"], 3), round(ext["receiver_y0"], 3),
                                        round(ext["receiver_x1"], 3), round(ext["receiver_y1"], 3)],
            "body_union_local_mm": [round(ext["body_x0"], 3), round(ext["body_y0"], 3),
                                    round(ext["body_x1"], 3), round(ext["body_y1"], 3)],
            "courtyard_local_mm": [round(ext["x0"], 3), round(ext["y0"], 3),
                                   round(ext["x1"], 3), round(ext["y1"], 3)],
            "courtyard_xy_mm": [round(ext["x1"] - ext["x0"], 3), round(ext["y1"] - ext["y0"], 3)],
            "keepout_rule": "F.CrtYd is a header-only hard placement keepout (header silk + 0.25 mm margin). The composite receiver overhang is drawn on F.SilkS at the exact union of the five docked receiver PCB outlines; it is a soft envelope, not a hard keepout. Receiver boards sit 1.50-1.65 mm above the carrier (lowest bottom-side receiver component), so short passives up to 1.4 mm high may be placed underneath.",
            "max_height_above_carrier_mm": round(max_height, 3),
        },
        "header": {},
        "receivers": {},
    }

    # ---- 1x4 2.54 mm male pin header (first-party generated body) ----
    print("building", HEADER_SLUG, "...", flush=True)
    header_builder = build_pin_header()
    hmins, hmaxs = bbox_of(header_builder)
    print(f"  {len(header_builder.items)} solids, bbox x {hmins[0]:.2f}..{hmaxs[0]:.2f} "
          f"y {hmins[1]:.2f}..{hmaxs[1]:.2f} z {hmins[2]:.2f}..{hmaxs[2]:.2f}", flush=True)
    header_builder.save(os.path.join(RX_DIR, HEADER_SLUG + ".step"))
    catalog_out["header"] = dict(HEADER_CATALOG)
    catalog_out["header"].update({
        "step": f"models/{HEADER_SLUG}.step",
        "glb": f"models/{HEADER_SLUG}.glb",
        "bbox_mm": bbox_json(hmins, hmaxs),
        "solids": len(header_builder.items),
    })

    # ---- receiver bodies ----
    for slug in MODEL_ORDER:
        print("building", slug, "...", flush=True)
        b = BUILDERS[slug]()
        mins, maxs = bbox_of(b)
        cat = CATALOG[slug]
        print(f"  {len(b.items)} solids, bbox x {mins[0]:.2f}..{maxs[0]:.2f} "
              f"y {mins[1]:.2f}..{maxs[1]:.2f} z {mins[2]:.2f}..{maxs[2]:.2f}", flush=True)
        b.save(os.path.join(RX_DIR, slug + ".step"))
        builders[slug] = b
        dk = DOCK[slug]
        rec = dict(cat)
        rec.update({
            "step": f"models/{slug}.step",
            "glb": f"models/{slug}.glb",
            "bbox_mm": bbox_json(mins, maxs),
            "dock_model_offset_mm": {"x": dk["offset_x"], "y": dk["offset_y"], "z": dk["lift"]},
            "dock": dk,
            "overlay_translation_mm": {"x": dk["offset_x"], "y": dk["lift"], "z": dk["overlay_z"]},
            "solids": len(b.items),
        })
        catalog_out["receivers"][slug] = rec

    # standalone overlay GLB: 1x4 header + all five receiver bodies, individually named
    write_receiver_glb(os.path.join(RX_DIR, "receiver-bodies.glb"), builders,
                       header_builder, align_pad_edge=True)
    # per-model GLBs (each includes the dock header so every snapshot shows it)
    write_receiver_glb(os.path.join(RX_DIR, HEADER_SLUG + ".glb"),
                       {}, header_builder, align_pad_edge=True)
    for slug in MODEL_ORDER:
        write_receiver_glb(os.path.join(RX_DIR, slug + ".glb"),
                           {slug: builders[slug]}, header_builder, align_pad_edge=True)

    # footprint
    fp_path = os.path.join(PRETTY, FOOTPRINT_NAME + ".kicad_mod")
    with open(fp_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(make_footprint_text())
    print("wrote", os.path.relpath(fp_path, ROOT))

    cat_path = os.path.join(RX_DIR, "receiver_catalog.json")
    with open(cat_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(catalog_out, f, indent=2)
        f.write("\n")
    print("wrote", os.path.relpath(cat_path, ROOT))

    # Per-solid colours for tools/recolor_glb.py (KiCad's GLB exporter drops STEP colours).
    # Model order: header first, then receivers in MODEL_ORDER (same as footprint entries).
    color_models = {HEADER_SLUG: [list(c) for (_, c, _) in header_builder.items]}
    color_models.update({slug: [list(c) for (_, c, _) in builders[slug].items] for slug in MODEL_ORDER})
    color_manifest = {
        "generated_by": "tools/generate_receivers.py",
        "models": color_models,
    }
    color_path = os.path.join(RX_DIR, "color_manifest.json")
    with open(color_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(color_manifest, f, indent=1)
        f.write("\n")
    print("wrote", os.path.relpath(color_path, ROOT))


if __name__ == "__main__":
    main()
