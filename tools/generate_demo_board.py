# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Generate the small reference/demo board for the CRSF/ELRS receiver bay.

Run with KiCad 8's bundled Python (needs ``pcbnew``)::

    & 'C:\\Program Files\\KiCad\\8.0\\bin\\python.exe' tools/generate_demo_board.py

The demo is a 42 x 50 mm, 2-layer, unrouted carrier coupon:
* J8 = ``CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay`` at board-local (21.0, 30.0) mm
  (top side: straight 1x4 2.54 mm male pin header at the pin row, receiver bodies and
  antennas extending toward the top of the board);
* four M3 NPTH mounting holes at (4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5);
* silkscreen/Cmts.User notes for the pinout and reference geometry.

The board is a footprint/CAD demonstration only; it has no copper routing.
"""
from __future__ import annotations

import os

import pcbnew

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PCB_PATH = os.path.join(ROOT, "CRSF-ELRS-Receiver-Bay.kicad_pcb")
PRETTY = os.path.join(ROOT, "CRSF-ELRS-Receiver-Bay.pretty")
KICAD_FP = r"C:\Program Files\KiCad\8.0\share\kicad\footprints"
LIB_NICK = "CRSF-ELRS-Receiver-Bay"

W, H = 42.0, 50.0
X0, Y0 = 127.5, 80.0  # centre the 42 x 50 mm board on an A4 sheet (297 x 210)
J8_U, J8_V = 21.0, 30.0
MOUNT_HOLES = [(4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5)]


def mm(v: float) -> int:
    return pcbnew.FromMM(v)


def pos(u: float, v: float):
    return pcbnew.VECTOR2I(mm(X0 + u), mm(Y0 + v))


def add_text(board, text: str, u: float, v: float, size: float, layer, angle: float = 0.0):
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText(text)
    txt.SetPosition(pos(u, v))
    txt.SetTextAngleDegrees(angle)
    txt.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    txt.SetTextThickness(mm(0.15))
    txt.SetLayer(layer)
    board.Add(txt)
    return txt


def add_fp(board, lib_dir: str, name: str, ref: str, value: str, u: float, v: float):
    fp = pcbnew.FootprintLoad(lib_dir, name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {lib_dir} :: {name}")
    fp.SetReference(ref)
    fp.SetValue(value)
    board.Add(fp)
    fp.SetPosition(pos(u, v))
    return fp


def main():
    board = pcbnew.NewBoard(PCB_PATH)
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_MinThroughDrill = mm(0.2)
    ds.m_CopperEdgeClearance = mm(0.0)

    edge = pcbnew.PCB_SHAPE(board)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pos(0, 0))
    edge.SetEnd(pos(W, H))
    edge.SetLayer(pcbnew.Edge_Cuts)
    edge.SetWidth(mm(0.15))
    board.Add(edge)

    # Mounting holes: KiCad standard M3 NPTH footprint.
    mh_lib = os.path.join(KICAD_FP, "MountingHole.pretty")
    for i, (u, v) in enumerate(MOUNT_HOLES, start=1):
        mh = add_fp(board, mh_lib, "MountingHole_3.2mm_M3", f"MH{i}", "M3 NPTH mounting hole", u, v)
        mh.Reference().SetVisible(False)

    # The receiver bay under test.
    j8 = add_fp(board, PRETTY, "CRSF_ELRS_Receiver_Bay", "J8",
                "CRSF/ELRS receiver bay - 1x4 2.54 mm male pin header (1 RX, 2 TX, 3 5V, 4 GND) + overlay of TBS CF Nano/Div Nano, RM RP1 V2/RP3 V2/RP4TD",
                J8_U, J8_V)
    j8.SetFPID(pcbnew.LIB_ID(LIB_NICK, "CRSF_ELRS_Receiver_Bay"))

    # Board documentation.
    add_text(board, "CRSF / ELRS RECEIVER BAY - 42 x 50 mm REFERENCE DEMO (unrouted)", 2.0, 49.0, 0.8, pcbnew.Cmts_User)
    add_text(board, "J8 origin (21.0, 30.0) top side: 1x4 2.54 mm male header pin row at v=30; CRSF pads aligned to pins 1..4 (RX TX 5V GND); receiver overhang (soft, silk) u 9.46..29.15, v 5.98..30.95 (<=1.4 mm parts OK underneath); hard courtyard (header only) u 15.30..26.70, v 28.10..31.90", 2.0, 47.6, 0.7, pcbnew.Cmts_User)
    add_text(board, "Dock pinout: 1 RX, 2 TX, 3 5V, 4 GND (receiver-side names). 4-pin 2.54 mm female jumper cable plugs down onto the male header; antenna pigtails are user-supplied.", 2.0, 46.2, 0.7, pcbnew.Cmts_User)
    add_text(board, "CRSF/ELRS RECEIVER BAY DEMO", 21.0, 45.0, 0.9, pcbnew.F_SilkS)
    add_text(board, "J8: 1 RX  2 TX  3 5V  4 GND", 21.0, 43.4, 0.8, pcbnew.F_SilkS)
    add_text(board, "CERN-OHL-S-2.0", 21.0, 2.0, 0.8, pcbnew.F_SilkS)

    pcbnew.SaveBoard(PCB_PATH, board)
    print("saved", os.path.relpath(PCB_PATH, ROOT))


if __name__ == "__main__":
    main()
