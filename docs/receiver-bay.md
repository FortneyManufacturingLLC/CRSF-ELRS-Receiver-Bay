<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# CRSF / ELRS Receiver Bay — design and integration guide

`Copyright (c) 2026 Fortney Manufacturing LLC`

This repository packages a reusable KiCad receiver dock: one composite footprint carries
the standard 4-pin JST-GH CRSF/ELRS connector and the overlaid 3D bodies of five popular
receivers, so the union envelope can be checked for mechanical clearance before deciding
which body fits a carrier board. All five bodies can be shown together in KiCad or toggled
one at a time in a GLB viewer.

![Receiver bodies: individual bodies and shared-dock overlay](images/receiver-bodies.png)

## 1. What is in the footprint

| Item | Value |
|---|---|
| Footprint | `CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay` in `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` |
| Connector | JST GH `SM04B-GHS-TB(LF)(SN)`, 1.25 mm, 4-circuit side-entry SMT (LCSC [C189895](https://www.lcsc.com/product-detail/C189895.html)) |
| Dock pinout | **1 = RX**, **2 = TX**, **3 = 5V**, **4 = GND** (receiver-side names) |
| Carrier nets | pin 1 RX -> carrier UART TX (`CRSF_TX`); pin 2 TX -> carrier UART RX (`CRSF_RX`); pin 3 `5V`; pin 4 `GND` |
| Receiver bodies | TBS Crossfire Nano RX; TBS Crossfire Diversity Nano RX; RadioMaster RP1 V2, RP3 V2 and RP4TD |
| Origin | connector centre. Connector opening faces local **+Y**; receiver bodies extend toward local **-Y**; every receiver's CRSF pad edge sits 2.4 mm behind the connector origin on a common dock line |
| Body union | local x ±9.0 mm, local y −26.4 .. −2.4 mm (18.0 x 24.0 mm envelope) |
| Connector body | x ±4.125 mm, y −1.6 .. +2.45 mm |
| Mating-plug / cable zone | x ±4.125 mm, y +2.45 .. +10.0 mm (10.0 mm from connector origin; 7.55 mm beyond the opening) |
| Courtyard | x −9.25 .. +9.25 mm, y −26.65 .. +10.0 mm (18.5 x 36.65 mm = union envelope + 0.25 mm margin + plug zone) |

The four signal pads and two solder tabs follow the JST GH recommended side-entry land
pattern: signal pads 0.6 x 1.7 mm on 1.25 mm pitch at y = −1.85 mm; tabs 1.0 x 2.7 mm at
y = +1.35 mm. Pin 1 is at the −X end when the opening faces +Y. The connector 3D model is
KiCad's official
`Connector_JST.3dshapes/JST_GH_SM04B-GHS-TB_1x04-1MP_P1.25mm_Horizontal.step`, resolved
through `${KICAD8_3DMODEL_DIR}`.

### Wiring the dock

The receivers themselves have solder pads (none of the five has a fitted JST-GH socket).
Use a 4-wire JST-GH pigtail or solder wires to the receiver pads:

| Dock pin | RadioMaster RP1 / RP3 / RP4TD pad | TBS Crossfire Nano / Diversity Nano pad | Carrier connection |
|---|---|---|---|
| 1 RX | RX (data into receiver) | CH2 (CRSF RX) | carrier UART TX (`CRSF_TX`) |
| 2 TX | TX (data out of receiver) | CH1 (CRSF TX) | carrier UART RX (`CRSF_RX`) |
| 3 5V | 5V | 5V IN | protected 5 V rail |
| 4 GND | GND | GND | ground |

RX and TX are named from the **receiver's** point of view. RadioMaster prints its
bottom-edge pads in the order `RX TX 5V G`; TBS labels the same CRSF signals CH2 (CRSF RX)
and CH1 (CRSF TX), and its 5 V / GND pads sit on the adjacent pad row. Cross the UART on
the carrier: receiver TX -> carrier RX, receiver RX -> carrier TX.

## 2. Receiver envelope data

All dimensions in mm. Model bodies use +X across, +Y toward the antenna end, +Z up; the CRSF
pad edge is at `y = −length/2`, the antenna end at `+length/2`, and `z = 0` is the lowest
bottom-side component. The dock keeps every pad edge on the same line while the antennas
extend away from the connector.

| Model | Envelope W x L x H | Published size | Antennas | CRSF pads / connector | Files |
|---|---|---|---|---|---|
| TBS Crossfire Nano RX | 11.0 x 18.0 x 3.6 (nominal) | 11 x 18 mm; thickness not published | 1x U.FL | Solder pads: 2.54 mm front row (GND, 5V IN, CH1, CH2) + 2.0 mm side row (CH3, CH4, BST SCL/SDA) | `models/tbs_crossfire_nano_rx.{step,glb}` |
| TBS Crossfire Diversity Nano RX | 18.0 x 24.0 x 5.0 | 24 x 18 x 5 mm | 2x U.FL | Solder pads: 2.54 mm front row (6 pads: CH4..CH1, 5V IN, GND) + 2.0 mm side row (8 pads: BAT, GND, SCL, SDA, CH8..CH5) | `models/tbs_crossfire_diversity_nano_rx.{step,glb}` |
| RadioMaster RP1 V2 | 11.0 x 13.0 x 3.0 | 13 x 11 x 3 mm | 1x U.FL | 4 solder pads RX, TX, 5V, G (bottom edge) + BOOT pad | `models/radiomaster_rp1_v2.{step,glb}` |
| RadioMaster RP3 V2 | 13.0 x 22.0 x 4.0 | 22 x 13 x 4 mm | 2x U.FL | 4 solder pads R, T, 5V, G (bottom edge), bind button on right edge | `models/radiomaster_rp3_v2.{step,glb}` |
| RadioMaster RP4TD | 16.3 x 23.7 x 4.0 | 23.7 x 16.3 x 4.0 mm | 2x U.FL | 4 solder pads RX, TX, 5V, GND (bottom edge), bind button on left edge, RGB LED top centre | `models/radiomaster_rp4td.{step,glb}` |

Sources: TBS Crossfire Nano / Diversity Nano quick-start guides (rev. 2021-10-14) and user
manuals; RadioMaster RP1 V2, RP3 / RP3 V2 and RP4TD user manuals. The models are
**independent Fortney-authored approximations** built from those published envelope
dimensions, pad layouts and public product photographs. They are not vendor STEP exports
and are not a substitute for a physical fit check. See `THIRD_PARTY_NOTICES.md` for
third-party product/trademark notes.

## 3. Installing the footprint in your carrier board

The footprint references receiver STEP files as `${KIPRJMOD}/models/<slug>.step` and the
connector via `${KICAD8_3DMODEL_DIR}`. To use it in another KiCad 8 project:

1. Copy `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` into your project's
   footprint library (or add this repo's `.pretty` via your `fp-lib-table`).
2. Copy the five `models/*.step` files into a `models/` folder under your project root
   (`${KIPRJMOD}`), or edit the model path prefix to wherever you keep them.
3. Place the footprint. **Top side:** connector opening faces local +Y = down (+v);
   receivers extend up (−v). **Bottom side:** flip the footprint and rotate as needed; for
   CM5 AIO V1 the dock is flipped and rotated 180 deg so the opening faces the wet edge
   (+v) and the antennas face the dry edge (−v).
4. Reserve the full courtyard (including the 10 mm plug/cable zone) and route the four
   signals to a 5 V rail and a UART: pin 1 RX -> UART TX, pin 2 TX -> UART RX, pin 3 5V,
   pin 4 GND.
5. Keep the connector's mating direction accessible: the JST-GH plug inserts along local
   +Y into the opening; do not park tall parts or a shield within the plug zone.

### Reference demo board

`CRSF-ELRS-Receiver-Bay.kicad_pcb` is a 42 x 50 mm, 2-layer, unrouted reference coupon
(`tools/generate_demo_board.py`) with `J8` on the top side at board-local (21.0, 30.0) mm
and four M3 NPTH mounting holes at (4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5). On
that board the bay occupies u 11.75..30.25 mm, v 3.35..40.0 mm: 3.35 mm from the top board
edge, 11.75 mm from the side edges, 10.0 mm from the bottom edge and 4.65 mm from the
nearest mounting-hole courtyard. Open the project in KiCad 8 or open
`exports/receiver-bay-viewer.html` for the body overlay.

Demo validation: **0 DRC violations, 0 unconnected pads, 0 footprint errors**
(`reports/demo-drc.rpt`) and all checks in `tools/check_footprint.py` pass
(`reports/validation.json`).

## 4. Reference integration — CM5 AIO V1

The design was originally integrated into
[`FortneyManufacturingLLC/CM5-AIO-V1`](https://github.com/FortneyManufacturingLLC/CM5-AIO-V1)
as **J8** on the bottom side at (u, v) = (90.0, 48.4) mm, flipped and rotated 180 deg (the
CM5 repo keeps its own copy of the footprint with `${KIPRJMOD}/libraries/receivers/` model
paths). There the carrier nets are `CRSF_TX` (J8 pin 1), `CRSF_RX` (J8 pin 2), `5V` (pin 3)
and `GND` (pin 4); ESP32-S3 GPIO16 is `CRSF_TX` and GPIO15 is `CRSF_RX`.

| Item on CM5 AIO V1 | Result |
|---|---|
| Body union | u 81.0..99.0, v 22.0..46.0 mm |
| Connector body / plug zone | u 85.875..94.125, v 46.8..50.85 / 50.85..58.4 mm |
| Courtyard | u 80.75..99.25, v 21.75..58.4 mm |
| HS1 60x60x10 heatsink | **0.68 mm** courtyard gap |
| MH2 NPTH stack hole | 3.10 mm gap |
| MH4 NPTH stack hole | 11.45 mm gap |
| U1 CM5 / U2 ESP32-S3 | 10.69 mm / 60.75 mm gap |
| Board right edge | 0.75 mm gap |
| Optional Adafruit BNO085 breakout (DNP THT) | **conflict** — underside pin field at u 79.68 / 97.46, v 30.15..42.85 passes through this corner; do not populate with the bay (the default top-side BNO086 is unaffected) |

All five receiver bodies individually clear the heatsink, stack holes and edge on CM5 AIO
V1; the TBS Diversity (0.93 mm to HS1) and RP4TD (1.77 mm) are the tightest. The earlier
left-strip J8 position in CM5 AIO V1 is freed; U2 remains in the left RF strip. See the
CM5 AIO V1 `docs/receiver-bay.md` for its carrier-specific clearance details.

## 5. Toggling receiver bodies in GLB

The overlay and board GLBs keep the five receiver bodies as independent nodes. Toggle
visibility of these top-level nodes in a web glTF viewer:

- `J8__connector_JST_GH_4P` (connector, included in `exports/demo-board.glb`; named
  `J8__connector_JST_GH_4P` after `tools/name_rx_glb_nodes.py`)
- `J8__rx_tbs_crossfire_nano_rx`
- `J8__rx_tbs_crossfire_diversity_nano_rx`
- `J8__rx_radiomaster_rp1_v2`
- `J8__rx_radiomaster_rp3_v2`
- `J8__rx_radiomaster_rp4td`

Standalone overlay (`models/receiver-bodies.glb`): the five top-level nodes are named with
the slug alone (`tbs_crossfire_nano_rx`, ...), all docked with pad edges on Z = 0 and
centred in X.

Self-contained viewer: open `exports/receiver-bay-viewer.html` in any modern browser (no
server or network required; the overlay GLB is embedded). Checkboxes toggle each body;
"Show all", "Hide all" and "Reset view" are included.

Board GLB export workflow (KiCad drops STEP colours of generated bodies, so recolour and
name nodes after every export):

```powershell
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb export glb --subst-models --force `
  -o exports\demo-board.glb CRSF-ELRS-Receiver-Bay.kicad_pcb
python tools\recolor_glb.py exports\demo-board.glb
python tools\name_rx_glb_nodes.py exports\demo-board.glb
```

For another board using reference `J8`, pass `--ref J8` to both tools; with a different
reference use that reference name. The official JST connector model is exported with its
own colours and is not recoloured.

## 6. Regenerating models, footprint and viewer

`tools/generate_receivers.py` builds every STEP body, standalone GLB, `receiver_catalog.json`,
`color_manifest.json` and the `.kicad_mod`. It needs `build123d` (OCP), `pygltflib`, numpy
and Pillow. If your main Python has conflicting OCP packages, use an isolated environment:

```powershell
uv venv "$env:TEMP\crsf-rx-b123d" --python 3.13
uv pip install --python "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" "build123d==0.13.0" pygltflib pillow
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py --footprint-only
```

`--footprint-only` rewrites just the `.kicad_mod` (fast for silk/courtyard changes); omit it
for a full rebuild. Then:

```powershell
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
2. Add the slug to `RX_SLUGS` in `tools/name_rx_glb_nodes.py` in the same order.
3. Rerun the generator, demo board, validation, viewer and preview commands above.
4. The footprint courtyard is computed from the largest `width`/`length` in `CATALOG`, so a
   larger body automatically enlarges the courtyard; re-check the demo board and any carrier
   placement.

## 8. Model construction notes

- Bodies are build123d solids with XCAF face colours (black solder mask, gold pads, tin QFN
  leadframes, silver crystals, brass/gold U.FL connectors, buttons, LEDs). Each STEP has one
  solid per pad/passive/IC, so the per-solid colour manifest stays aligned with KiCad's mesh
  numbering (`box_<i>_0`, `poly_<i>_0`, `cyl_<i>_0`).
- Outlines follow public product photographs: RP1 rounded/chamfered 11 x 13 mm; RP3 13 x 22
  with clipped top corners; RP4TD 16.3 x 23.7 with clipped top corners; TBS Nano plain
  11 x 18 mm; TBS Diversity 18 x 24 with a small top-right clip. Top-side QFNs, crystals,
  U.FL connectors, buttons, LEDs and pads plus bottom-side MCUs/crystals/passives are
  simplified visual representations, not copper-accurate PCBAs.
- Bottom-side components are included and define `z = 0`, so bodies sit on a carrier without
  changing the envelope thickness. TBS Nano thickness is nominal because the manufacturer
  does not publish one; TBS Diversity is modelled to its published 5.0 mm height.
- Keep the footprint `Reference` text outside the plug-zone end (local y = +11.2) so it does
  not overlap the bodies or mounting-hole references on a carrier.
- Antenna pigtails and their bend radius are not part of the body envelope; reserve height
  above the U.FL connectors separately.

## 9. Licensing

This is a mixed-license repository: hardware/CAD (footprint, demo board, STEP/GLB bodies,
catalog/clearance data) is **CERN-OHL-S-2.0**; tools are **GPL-3.0-only**; documentation and
renders are **CC-BY-SA-4.0**; brand assets are all rights reserved. Third-party notices are
in `THIRD_PARTY_NOTICES.md`; the full component map is in `NOTICE` and `README.md`; the
governance-based review is in `docs/licensing-assessment.md`.
