<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# CRSF / ELRS Receiver Bay — design and integration guide

`Copyright (c) 2026 Fortney Manufacturing LLC`

This repository packages a reusable KiCad receiver dock: one composite footprint carries a
simple straight **1x4 2.54 mm pitch through-hole male pin header** and the overlaid 3D bodies
of five popular receivers, so the union envelope can be checked for mechanical clearance
before deciding which body fits a carrier board. The header and body models are separate
named nodes; every receiver snapshot and per-receiver GLB includes the header so the
mechanical relationship is always visible.

![Receiver bodies: individual bodies with the 1x4 header and shared-dock overlay](images/receiver-bodies.png)

## 1. What is in the footprint

| Item | Value |
|---|---|
| Footprint | `CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay` in `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` |
| Connector | Straight through-hole **1x4 2.54 mm pitch male pin header** (0.64 mm square pins; 10.16 x 2.5 mm insulator; pins 8.5 mm above the PCB, 3.0 mm solder tails below) |
| Land pattern | 4 PTH pads on 2.54 mm pitch at x = −3.81, −1.27, +1.27, +3.81 mm, y = 0; 1.7 mm pads, 1.0 mm drill; pin 1 rectangular (negative-X end), pins 2–4 oval |
| Dock pinout | **1 = RX**, **2 = TX**, **3 = 5V**, **4 = GND** (receiver-side names) |
| Carrier nets | pin 1 RX -> carrier UART TX (`CRSF_TX`); pin 2 TX -> carrier UART RX (`CRSF_RX`); pin 3 `5V`; pin 4 `GND` |
| Receiver bodies | TBS Crossfire Nano RX; TBS Crossfire Diversity Nano RX; RadioMaster RP1 V2, RP3 V2 and RP4TD |
| Origin | header pin-row centre. Pin row along local **X** at y = 0; receiver bodies extend towards local **−Y**; every receiver's CRSF pad edge sits 2.4 mm behind the pin row on a common dock line |
| Header body | x ±5.08 mm, y ±1.25 mm (above the board to z = 8.5 mm; solder tails to z = −3.0 mm) |
| Body union | local x ±9.0 mm, y −26.4 .. −2.4 mm (18.0 x 24.0 mm envelope) |
| Header handling zone | local y reaches +4.0 mm on the pin-row side (2.75 mm beyond the insulator) |
| Courtyard | x −9.25 .. +9.25 mm, y −26.65 .. +4.0 mm (18.5 x 30.65 mm = union envelope + 0.25 mm margin + header handling zone) |

This is **not a JST-GH or JST-SH connector**. It is the common 0.1-inch (2.54 mm) header
soldered directly to the carrier board; a 4-pin female jumper/DuPont cable plugs down onto
it. The 3D header model (`models/pin_header_1x04_2.54mm_male_vertical.step`) is first-party
Fortney geometry — there is no vendor connector model or `KICAD8_3DMODEL_DIR` dependency in
the footprint. All six model entries (header + five receiver bodies) resolve under
`${KIPRJMOD}/models/<slug>.step`.

### Wiring the dock

The receivers themselves have solder pads (none of the five has a fitted 0.1-inch header).
Use a 4-pin female jumper cable on the male header and solder the free ends to the receiver
pads (or wire directly):

| Header pin | RadioMaster RP1 / RP3 / RP4TD pad | TBS Crossfire Nano / Diversity Nano pad | Carrier connection |
|---|---|---|---|
| 1 RX | RX (data into receiver) | CH2 (CRSF RX) | carrier UART TX (`CRSF_TX`) |
| 2 TX | TX (data out of receiver) | CH1 (CRSF TX) | carrier UART RX (`CRSF_RX`) |
| 3 5V | 5V | 5V IN | protected 5 V rail |
| 4 GND | GND | GND | ground |

RX and TX are named from the **receiver's** point of view. RadioMaster prints its
bottom-edge pads in the order `RX TX 5V G`; TBS labels the same CRSF signals CH2 (CRSF RX)
and CH1 (CRSF TX), with 5 V / GND on the adjacent pad row. Cross the UART on the carrier:
receiver TX -> carrier RX, receiver RX -> carrier TX.

## 2. Receiver envelope data

All dimensions in mm. Model bodies use +X across, +Y toward the antenna end, +Z up; the CRSF
pad edge is at `y = −length/2`, the antenna end at `+length/2`, and `z = 0` is the lowest
bottom-side component. The dock keeps every pad edge on the same line with the pin header
2.4 mm beyond it; antennas extend away from the header.

| Model | Envelope W x L x H | Published size | Antennas | CRSF pads / connector | Files |
|---|---|---|---|---|---|
| TBS Crossfire Nano RX | 11.0 x 18.0 x 3.6 (nominal) | 11 x 18 mm; thickness not published | 1x U.FL | Solder pads: 2.54 mm front row (GND, 5V IN, CH1, CH2) + 2.0 mm side row (CH3, CH4, BST SCL/SDA) | `models/tbs_crossfire_nano_rx.{step,glb}` |
| TBS Crossfire Diversity Nano RX | 18.0 x 24.0 x 5.0 | 24 x 18 x 5 mm | 2x U.FL | Solder pads: 2.54 mm front row (6 pads: CH4..CH1, 5V IN, GND) + 2.0 mm side row (8 pads: BAT, GND, SCL, SDA, CH8..CH5) | `models/tbs_crossfire_diversity_nano_rx.{step,glb}` |
| RadioMaster RP1 V2 | 11.0 x 13.0 x 3.0 | 13 x 11 x 3 mm | 1x U.FL | 4 solder pads RX, TX, 5V, G (bottom edge) + BOOT pad | `models/radiomaster_rp1_v2.{step,glb}` |
| RadioMaster RP3 V2 | 13.0 x 22.0 x 4.0 | 22 x 13 x 4 mm | 2x U.FL | 4 solder pads R, T, 5V, G (bottom edge), bind button on right edge | `models/radiomaster_rp3_v2.{step,glb}` |
| RadioMaster RP4TD | 16.3 x 23.7 x 4.0 | 23.7 x 16.3 x 4.0 mm | 2x U.FL | 4 solder pads RX, TX, 5V, GND (bottom edge), bind button on left edge, RGB LED top centre | `models/radiomaster_rp4td.{step,glb}` |

Sources: TBS Crossfire Nano / Diversity Nano quick-start guides (rev. 2021-10-14) and user
manuals; RadioMaster RP1 V2, RP3 / RP3 V2 and RP4TD user manuals. The header and receiver
models are **independent Fortney-authored approximations** built from standard header
dimensions and published receiver envelope dimensions, pad layouts and public product
photographs. They are not vendor STEP exports and are not a substitute for a physical fit
check. See `THIRD_PARTY_NOTICES.md` for third-party product/trademark notes.

## 3. Installing the footprint in your carrier board

The footprint references its six models as `${KIPRJMOD}/models/<slug>.step`:

- `pin_header_1x04_2.54mm_male_vertical.step` (required)
- `tbs_crossfire_nano_rx.step`, `tbs_crossfire_diversity_nano_rx.step`,
  `radiomaster_rp1_v2.step`, `radiomaster_rp3_v2.step`, `radiomaster_rp4td.step`

To use it in another KiCad 8 project:

1. Copy `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` into your project's
   footprint library (or add this repo's `.pretty` via your `fp-lib-table`).
2. Copy the model STEP file(s) from `models/` into a `models/` folder under your project root
   (`${KIPRJMOD}`), or edit the model path prefix to wherever you keep them. Copy the header
   plus every receiver you want to overlay; delete model entries for bodies you do not copy
   (or copy all six files).
3. Place the footprint. **Top side:** pin row runs left-to-right with pin 1 (RX, square pad)
   at the left (−X), and receivers extend up (−v). **Bottom side:** flip the footprint and
   rotate as needed; for CM5 AIO V1 the dock is flipped and rotated 180 deg so the header
   sits toward the wet edge (+v) with receivers extending toward the dry edge (−v).
4. Reserve the full courtyard and route the four signals: pin 1 RX -> UART TX, pin 2 TX ->
   UART RX, pin 3 5V, pin 4 GND.
5. Keep vertical clearance above the header: pins reach 8.5 mm above the PCB and a female
   jumper housing adds roughly 12 mm on top. The header is vertical, so there is no
   horizontal plug/cable zone beyond the 4 mm handling margin.

### Reference demo board

`CRSF-ELRS-Receiver-Bay.kicad_pcb` is a 42 x 50 mm, 2-layer, unrouted reference coupon
(`tools/generate_demo_board.py`) with `J8` on the top side at board-local (21.0, 30.0) mm and
four M3 NPTH mounting holes at (4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5). On that
board the bay occupies u 11.75..30.25 mm, v 3.35..34.0 mm: 3.35 mm from the top board edge,
11.75 mm from the side edges, 16.0 mm from the bottom edge and 4.65 mm from the nearest
mounting-hole courtyard. Open the project in KiCad 8 or open
`exports/receiver-bay-viewer.html` for the body overlay.

Demo validation: **0 DRC violations, 0 unconnected pads, 0 footprint errors**
(`reports/demo-drc.rpt`) and all checks in `tools/check_footprint.py` pass
(`reports/validation.json`).

## 4. Reference integration — CM5 AIO V1

The design is integrated into
[`FortneyManufacturingLLC/CM5-AIO-V1`](https://github.com/FortneyManufacturingLLC/CM5-AIO-V1)
as **J8** on the bottom side at (u, v) = (90.0, 48.4) mm, flipped and rotated 180 deg. The
standalone footprint uses `${KIPRJMOD}/models/`; CM5 AIO V1 keeps a copy with paths under
`${KIPRJMOD}/libraries/receivers/`. Carrier nets are `CRSF_TX` (J8 pin 1), `CRSF_RX` (J8
pin 2), `5V` (pin 3) and `GND` (pin 4); ESP32-S3 GPIO16 is `CRSF_TX` and GPIO15 is
`CRSF_RX`.

| Item on CM5 AIO V1 | Result |
|---|---|
| Body union | u 81.0..99.0, v 22.0..46.0 mm |
| Header pin row / body | u 86.19..93.81 (pin row at v 48.4) / u 84.92..95.08, v 47.15..49.65 mm |
| Courtyard | u 80.75..99.25, v 21.75..51.4 mm |
| HS1 60x60x10 heatsink | **0.68 mm** courtyard gap |
| MH2 NPTH stack hole | 3.10 mm gap |
| MH4 NPTH stack hole | 16.0 mm gap (bay ends at v 51.4; MH4 courtyard starts at v 67.4) |
| U1 CM5 / U2 ESP32-S3 | 10.69 mm / 60.75 mm gap |
| Board right edge | 0.75 mm gap |
| Optional Adafruit BNO085 breakout (DNP THT) | **conflict** — underside pin field at u 79.68 / 97.46, v 30.15..42.85 passes through this corner; do not populate with the bay (the default top-side BNO086 is unaffected) |

All five receiver bodies individually clear the heatsink, stack holes and edge on CM5 AIO
V1; the TBS Diversity (0.93 mm to HS1) and RP4TD (1.77 mm) are the tightest. The earlier
left-strip J8 position in CM5 AIO V1 is freed; U2 remains in the left RF strip.

## 5. Toggling header and receiver bodies in GLB

The overlay and board GLBs keep the header and each receiver body as independent nodes.
Toggle visibility of these top-level nodes in a web glTF viewer:

- `pin_header_1x04_2.54mm_male_vertical` (standalone overlay/per-receiver GLBs)
- `tbs_crossfire_nano_rx`
- `tbs_crossfire_diversity_nano_rx`
- `radiomaster_rp1_v2`
- `radiomaster_rp3_v2`
- `radiomaster_rp4td`

In board exports (`exports/demo-board.glb`, and carrier boards using reference `J8`) the
same nodes are prefixed with the reference:

- `J8__pin_header_1x04_2.54mm_male_vertical`
- `J8__rx_tbs_crossfire_nano_rx`
- `J8__rx_tbs_crossfire_diversity_nano_rx`
- `J8__rx_radiomaster_rp1_v2`
- `J8__rx_radiomaster_rp3_v2`
- `J8__rx_radiomaster_rp4td`

In the standalone overlay (`models/receiver-bodies.glb`) the header pin row sits at Z = +2.4
mm and each receiver's CRSF pad edge at Z = 0. Every per-receiver GLB
(`models/<receiver>.glb`) contains the header node plus that receiver, so every individual
snapshot shows the 1x4 header. `models/pin_header_1x04_2.54mm_male_vertical.glb` is the
header alone.

Self-contained viewer: open `exports/receiver-bay-viewer.html` or `docs/index.html` in any
modern browser (no server or network required; both GLBs are embedded), or use the GitHub
Pages entry at <https://fortneymanufacturingllc.github.io/CRSF-ELRS-Receiver-Bay/>.
Checkboxes toggle the header and each body; "Show all", "Hide all" and "Reset view" are
included.

### Reference board option in the viewer

The **"KiCad reference board & footprint"** checkbox (off by default) overlays
`models/reference-board.glb` in the same docked coordinate frame:

- 42 x 50 mm demo PCB (1.6 mm thick, green solder mask) with the four M3 NPTH holes;
- J8's four PTH lands (1.7 mm, 1.0 mm bores; pin 1 rectangular) directly under the 1x4
  header's four pins (pin row at overlay Z = +2.4 mm, X = ?3.81 / ?1.27 / +1.27 / +3.81 mm);
- silkscreen outline around the 10.16 x 2.5 mm header body and the pin-1 tick at ?X;
- cyan **F.CrtYd** courtyard outline: X ?9.25 mm, Z ?24.25..+6.4 mm
  (footprint local y ?26.65..+4.0 mm, shifted by the 2.4 mm pad-row offset).

When the option is enabled the camera pulls back/centres on the 42 x 50 mm board. All five
receiver bodies still show their CRSF pad edges at Z = 0, 2.4 mm from the header pin row, so
you can visually confirm that every receiver is docked at the same pad-side location and the
header pins sit on the footprint's PTH pads rather than at the antenna ends. The reference
board GLB top-level nodes are `reference_board_pcb`, `reference_board_holes`,
`reference_footprint_pads`, `reference_footprint_courtyard`, `reference_footprint_silkscreen`.

Board GLB export workflow (KiCad drops STEP colours of generated bodies, so recolour and
name nodes after every export):

```powershell
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb export glb --subst-models --force `
  -o exports\demo-board.glb CRSF-ELRS-Receiver-Bay.kicad_pcb
python tools\recolor_glb.py exports\demo-board.glb
python tools\name_rx_glb_nodes.py exports\demo-board.glb
```

For another board using reference `J8`, pass `--ref J8` (default) to both tools; with a
different reference name pass `--ref <REF>`. All six generated dock models (header + five
receivers) are recoloured and renamed in footprint model order.

## 6. Regenerating models, footprint and viewer

`tools/generate_receivers.py` builds the 1x4 header STEP/GLB, every receiver STEP/GLB, the
standalone overlay GLBs, `receiver_catalog.json`, `color_manifest.json` and the `.kicad_mod`.
It needs `build123d` (OCP), `pygltflib`, numpy and Pillow. If your main Python has
conflicting OCP packages, use an isolated environment:

```powershell
uv venv "$env:TEMP\crsf-rx-b123d" --python 3.13
uv pip install --python "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" "build123d==0.13.0" pygltflib pillow
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py --footprint-only
```

`--footprint-only` rewrites just the `.kicad_mod` (fast for silk/courtyard changes); omit it
for a full rebuild. Then:

```powershell
python tools\generate_reference_board.py
python tools\make_receiver_viewer.py
python tools\render_receiver_preview.py
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_demo_board.py
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb drc --output reports\demo-drc.rpt CRSF-ELRS-Receiver-Bay.kicad_pcb
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_footprint.py
```

Then run the GLB export/recolour/name steps above. To inspect the standalone overlay in a
browser without regenerating the embedded viewer, open `models/receiver-bodies.glb` in any
glTF viewer; it has no external buffers or textures.

## 7. Adding or changing a receiver

1. Add an entry to `CATALOG` and a `build_<slug>()` function in
   `tools/generate_receivers.py`, then register it in `BUILDERS` and `MODEL_ORDER`.
2. Add the slug to `NODE_SUFFIXES` in `tools/name_rx_glb_nodes.py` (as `rx_<slug>`, in the
   same order as `MODEL_ORDER`).
3. Rerun the generator, demo board, validation, viewer and preview commands above.
4. The footprint courtyard is computed from the largest `width`/`length` in `CATALOG`, so a
   larger body automatically enlarges the courtyard; re-check the demo board and any carrier
   placement.

The 1x4 header itself is defined by `HEADER_*` constants and `build_pin_header()` in
`tools/generate_receivers.py`; changing its pitch, pin count or height requires updating the
pad helper loop, the catalog header block, the demo board text and this documentation.

## 8. Model construction notes

- Bodies are build123d solids with XCAF face colours (black solder mask/insulator, gold
  header pins and pads, tin QFN leadframes, silver crystals, gold/ivory U.FL connectors,
  buttons, LEDs). Each STEP has one solid per pad/passive/IC, so the per-solid colour
  manifest stays aligned with KiCad's mesh numbering (`box_<i>_0`, `poly_<i>_0`,
  `cyl_<i>_0`).
- The first-party header model has a 10.16 x 2.5 x 2.5 mm black insulator with a bevelled
  top step and white pin-1 paint mark at the −X end; four 0.64 mm square gold posts reach
  8.5 mm above the PCB (0.22 mm tapered tips) and extend 3.0 mm below it as solder tails.
  The header's underside tails are included so the model is usable on both top and bottom
  board placements.
- Outlines follow public product photographs: RP1 rounded/chamfered 11 x 13 mm; RP3 13 x 22
  with clipped top corners; RP4TD 16.3 x 23.7 with clipped top corners; TBS Nano plain
  11 x 18 mm; TBS Diversity 18 x 24 with a small top-right clip. Top-side QFNs, crystals,
  U.FL connectors, buttons, LEDs and pads plus bottom-side MCUs/crystals/passives are
  simplified visual representations, not copper-accurate PCBAs.
- Bottom-side components are included and define `z = 0`, so bodies sit on a carrier without
  changing the envelope thickness. TBS Nano thickness is nominal because the manufacturer
  does not publish one; TBS Diversity is modelled to its published 5.0 mm height.
- Keep the footprint `Reference` text outside the header zone end (local y = +5.8) so it
  does not overlap the bodies or mounting-hole references on a carrier.
- Antenna pigtails and their bend radius are not part of the body envelope; reserve height
  above the U.FL connectors separately. The vertical male header adds its own vertical
  mate height (a female jumper housing sits above the pins).

## 9. Licensing

This is a mixed-license repository: hardware/CAD (footprint, demo board, header and receiver
STEP/GLB bodies, catalog/clearance data) is **CERN-OHL-S-2.0**; tools are **GPL-3.0-only**;
documentation and renders are **CC-BY-SA-4.0**; brand assets are all rights reserved.
Third-party notices are in `THIRD_PARTY_NOTICES.md`; the full component map is in `NOTICE`
and `README.md`; the governance-based review is in `docs/licensing-assessment.md`.
