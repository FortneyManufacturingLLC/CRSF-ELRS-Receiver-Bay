<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/fortneymfg-wordmark-white.svg">
    <source media="(prefers-color-scheme: light)" srcset="docs/assets/fortneymfg-wordmark-color.svg">
    <img src="docs/assets/fortneymfg-wordmark-color.svg" alt="FortneyMFG" width="420">
  </picture>
</p>

<h1 align="center">CRSF / ELRS Receiver Bay</h1>

<p align="center">
  <strong>Open-hardware KiCad 8 footprint, reference carrier board and generated 3D receiver overlays for a universal 1&times;4, 2.54 mm CRSF/ELRS receiver dock.</strong>
</p>

<p align="center">
  <a href="https://fortneymanufacturingllc.github.io/CRSF-ELRS-Receiver-Bay/"><img alt="Live 3D viewer" src="https://img.shields.io/badge/LIVE%203D%20VIEWER-Open%20in%20browser-19457D?style=flat-square&labelColor=BCC4CC"></a>
  <a href="CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod"><img alt="KiCad 8 footprint" src="https://img.shields.io/badge/KICAD%208-Footprint-19457D?style=flat-square&labelColor=BCC4CC"></a>
  <a href="LICENSE"><img alt="Hardware: CERN-OHL-S-2.0" src="https://img.shields.io/badge/HARDWARE-CERN--OHL--S--2.0-19457D?style=flat-square&labelColor=BCC4CC"></a>
  <a href="NOTICE"><img alt="Tools GPL-3.0-only, docs CC-BY-SA-4.0" src="https://img.shields.io/badge/TOOLS%20%2F%20DOCS-GPL--3.0--only%20%2F%20CC--BY--SA--4.0-19457D?style=flat-square&labelColor=BCC4CC"></a>
</p>

<p align="center">
  <a href="https://fortneymanufacturingllc.github.io/CRSF-ELRS-Receiver-Bay/">
    <img src="docs/images/viewer-hero.png" alt="FortneyMFG CRSF/ELRS Receiver Bay interactive 3D viewer" width="920">
  </a>
</p>

<p align="center">
  <sub><strong><a href="https://fortneymanufacturingllc.github.io/CRSF-ELRS-Receiver-Bay/">Open the live viewer &rarr;</a></strong> &nbsp;&middot;&nbsp; self-contained offline copy: <code>exports/receiver-bay-viewer.html</code> &nbsp;&middot;&nbsp; 1:1 mm WebGL</sub>
</p>

## What this is

One composite KiCad footprint carries a plain **1&times;4, 2.54 mm pitch, straight through-hole male pin header** and overlays five popular CRSF/ELRS receivers as separate, named 3D bodies. Every receiver's PCB underside rests on the black header insulator, with its CRSF pad row aligned to header pins 1&ndash;4 so mechanical clearance and pad-to-pin contact can be inspected in KiCad or in the browser viewer.

| | |
|---|---|
| **Connector** | 1&times;4 &middot; 2.54 mm pitch &middot; straight through-hole male pin header (0.64 mm square posts; **not JST-GH/JST-SH**) |
| **Dock pinout** | 1 = **RX** &middot; 2 = **TX** &middot; 3 = **5V** &middot; 4 = **GND** (receiver-side names) |
| **Carrier nets** | pin 1 RX &rarr; carrier UART TX (`CRSF_TX`) &middot; pin 2 TX &rarr; carrier UART RX (`CRSF_RX`) &middot; 5 V &middot; GND |
| **Receivers** | TBS Crossfire Nano RX &middot; TBS Crossfire Diversity Nano RX &middot; RadioMaster RP1 V2 &middot; RP3 V2 &middot; RP4TD |
| **Hard keepout** | `F.CrtYd` header-only **11.40 &times; 3.80 mm** (local x &minus;5.70..+5.70, y &minus;1.90..+1.90 mm) |
| **Receiver overhang** | soft `F.SilkS` composite outline **19.69 &times; 24.97 mm** (x &minus;11.54..+8.15, y &minus;24.02..+0.95 mm); parts up to **1.4 mm** high can fit underneath |
| **Reference board** | `CRSF-ELRS-Receiver-Bay.kicad_pcb` &mdash; 42 &times; 50 mm, 2-layer, unrouted demo carrier with J8 and four M3 holes |
| **Demo validation** | **0 DRC violations &middot; 0 unconnected pads &middot; 0 footprint errors** (`reports/demo-drc.rpt`) |
| **License** | mixed: hardware **CERN-OHL-S-2.0**, tools/viewer code **GPL-3.0-only**, docs **CC-BY-SA-4.0**, brands **all rights reserved** |

![FortneyMFG CRSF/ELRS receiver bodies and shared dock overlay](docs/images/receiver-bodies.png)

## Viewer

The viewer is a single self-contained HTML file &mdash; both GLBs are embedded, so it needs no server, network or external library. GitHub Pages serves `docs/index.html`; `exports/receiver-bay-viewer.html` is the same file for offline use.

The shared viewer engine, FortneyMFG masthead, WebGL shader and builder live centrally in [`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer). This repository carries only the small [`viewer.json`](viewer.json) manifest plus its GLB models; `tools/make_receiver_viewer.py` is a thin local shim, and the Pages workflow calls the central reusable workflow.

- Toggle the 1&times;4 header and each receiver body independently, or use **Solo** to isolate one receiver plus the header.
- Camera presets **3/4**, **Top**, **Pin edge** and **Side**; drag to orbit, scroll to zoom, **Reset view**.
- **KiCad reference board** (optional) overlays `models/reference-board.glb` in the same frame: 42 &times; 50 mm demo PCB, the four M3 holes, J8's four PTH lands under the pins, the white header silk + composite receiver-overhang silk, and the cyan header-only hard **F.CrtYd** courtyard.
- Named top-level GLB nodes mean the same toggles work in any glTF viewer that exposes the node tree.

<p align="center">
  <img src="docs/images/viewer-reference-board.png" alt="Viewer with the KiCad reference board turned on" width="920">
</p>

## Pin-to-pad docking

Every receiver PCB underside is seated directly on the black header insulator: **lift = 2.5 mm &minus; PCB underside thickness**. Selected CRSF pads line up one-for-one with header pins 1&ndash;4 in X. Hole-pad receivers sit on the pins, which pass through their 1.0 mm pad holes. Solid edge-pad receivers have no through-holes, so the body is shifted **away from the header** by `pad_inset + pin/2`: each pad front edge at local y = &minus;0.32 mm touches the antenna-side face of its 0.64 mm pin, with the pad centre directly in front of the pin. No pin passes through the PCB, and the board still overlaps the 2.5 mm spacer by 0.93 mm.

| Receiver | Pads at pins 1&ndash;4 (RX / TX / 5V / GND) | Pad style | X shift | Away from header | Lift |
|---|---|---|---|---:|---:|
| TBS Crossfire Nano RX | CH2, CH1, 5V IN, GND (indices 0&ndash;3) | 1.0 mm holes | 0 | 0 | **1.60 mm** |
| TBS Crossfire Diversity Nano RX | CH2, CH1, 5V IN, GND (indices 2&ndash;5 of 6) | 1.0 mm holes | **&minus;2.54 mm** | 0 | **1.50 mm** |
| RadioMaster RP1 V2 | RX, TX, 5V, G (indices 0&ndash;3) | solid edge pads, 1.80 mm wide | 0 | **0.970 mm** | **1.65 mm** |
| RadioMaster RP3 V2 | R, T, 5V, G (indices 0&ndash;3) | 1.0 mm holes | 0 | 0 | **1.50 mm** |
| RadioMaster RP4TD | RX, TX, 5V, GND (indices 0&ndash;3) | solid edge pads, 1.80 mm wide | 0 | **1.045 mm** | **1.50 mm** |

TBS Diversity is shifted &minus;2.54 mm in X so pins 1&ndash;4 meet the CH2/CH1/5V IN/GND end of its 6-hole front row, not CH4&ndash;CH1. For RP1 V2 and RP4TD, `away = pad_inset + 0.32 mm` (0.650 + 0.32 = 0.970 mm; 0.725 + 0.32 = 1.045 mm). Header pins are at footprint local x = &minus;3.81, &minus;1.27, +1.27, +3.81 mm, y = 0.

**Under-board space:** every receiver's lowest bottom-side component clears the carrier by **1.50&ndash;1.65 mm** (minimum 1.50 mm for the TBS Diversity, RP3 V2 and RP4TD). Short passives and low-profile packages up to **1.4 mm** high (0.1 mm margin) may therefore sit under the receiver overhang. The white composite overhang outline is a **soft envelope**, not a hard placement keepout.

<p align="center">
  <img src="docs/images/viewer-solid-pads.png" alt="RadioMaster RP4TD solo view: solid edge pads meet header pins" width="720">
</p>

## Footprint and geometry

| Item | Value |
|---|---|
| Footprint | `CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay` in `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` |
| Origin | Header pin-row centre; pin row along local **X** at y = 0; receivers extend toward local **&minus;Y** |
| Header body | 10.16 &times; 2.5 mm black insulator, 2.5 mm high; pins reach z = +8.5 mm; 3.0 mm solder tails below PCB |
| Land pattern | 4 PTH pads on 2.54 mm pitch at x = &minus;3.81, &minus;1.27, +1.27, +3.81 mm, y = 0; 1.7 mm pads, 1.0 mm drills; pin 1 rectangular at &minus;X, pins 2&ndash;4 oval |
| Receiver body union | combined footprint envelope including header: local **x &minus;11.54..+8.15 mm**, y **&minus;24.02..+1.25 mm** (20.19 &times; 25.27 mm) |
| Composite receiver overhang (soft) | exact union of the five docked receiver PCB outlines: local **x &minus;11.54..+8.15 mm**, y **&minus;24.02..+0.95 mm** (**19.69 &times; 24.97 mm**); drawn on `F.SilkS`, top edge breaks at the header silk |
| Hard placement keepout (`F.CrtYd`) | header only: header silk (&plusmn;5.45 &times; &plusmn;1.65 mm) + 0.25 mm margin = local **x &minus;5.70..+5.70 mm**, y **&minus;1.90..+1.90 mm** (**11.40 &times; 3.80 mm**) |
| Under-board clearance | **1.50 mm** minimum below the lowest receiver underside component; **1.40 mm max component height** with 0.10 mm margin |
| Tallest docked feature | header pins at **8.5 mm** above the carrier PCB |

All six 3D model entries (header + five receiver bodies) are first-party geometry generated by `tools/generate_receivers.py` and referenced as `${KIPRJMOD}/models/<slug>.step`; no vendor CAD files or `KICAD8_3DMODEL_DIR` dependency are used.

| Model | Footprint 3D offset (x, y, z) mm | Overlay translation (x, y, z) mm |
|---|---|---|
| `pin_header_1x04_2.54mm_male_vertical` | (0.000, 0.000, 0.000) | (0.00, 0.00, 2.40) |
| `tbs_crossfire_nano_rx` | (0.000, 8.100, 1.600) | (0.00, 1.60, &minus;5.700) |
| `tbs_crossfire_diversity_nano_rx` | (&minus;2.540, 11.050, 1.500) | (&minus;2.54, 1.50, &minus;8.650) |
| `radiomaster_rp1_v2` | (0.000, 6.820, 1.650) | (0.00, 1.65, &minus;4.420) |
| `radiomaster_rp3_v2` | (0.000, 10.275, 1.500) | (0.00, 1.50, &minus;7.875) |
| `radiomaster_rp4td` | (0.000, 12.170, 1.500) | (0.00, 1.50, &minus;9.770) |

### Pinout

| Pin | Header x | Receiver-side name | RadioMaster RP1 / RP3 / RP4TD pad | TBS Crossfire Nano / Diversity pad | Carrier connection |
|---:|---:|---|---|---|---|
| 1 | &minus;3.81 mm (square pad) | RX | RX | CH2 (CRSF RX) | carrier UART TX (`CRSF_TX`) |
| 2 | &minus;1.27 mm | TX | TX | CH1 (CRSF TX) | carrier UART RX (`CRSF_RX`) |
| 3 | +1.27 mm | 5V | 5V | 5V IN | protected 5 V rail |
| 4 | +3.81 mm | GND | G | GND | ground |

RX and TX are named from the **receiver's** point of view. A 4-pin female jumper cable plugs down onto the male header and its free ends solder to the receiver pads (none of the five receivers has a fitted 0.1-inch header). Cross the UART on the carrier: receiver TX &rarr; carrier RX, receiver RX &rarr; carrier TX.

## KiCad reference board

`CRSF-ELRS-Receiver-Bay.kicad_pcb` / `.kicad_pro` is a 42 &times;50 mm, 2-layer, unrouted reference coupon built by `tools/generate_demo_board.py`. It contains J8 (`CRSF_ELRS_Receiver_Bay`) on the top side at board-local (21.0, 30.0) mm and four M3 NPTH mounting holes at (4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5).

- Hard header courtyard on the demo board: **u 15.30..26.70 mm, v 28.10..31.90 mm**; clearances **15.30 mm** to the board edge and **13.72 mm** to the nearest M3 mounting-hole courtyard.
- Composite receiver overhang (soft) on the demo board: **u 9.46..29.15 mm, v 5.98..30.95 mm**; clearances **5.98 mm** to the top board edge, **2.36 mm** to the nearest M3 mounting-hole courtyard, **9.46 mm** from the left edge and **12.85 mm** from the right edge.
- Demo DRC: **0 violations, 0 unconnected items**; `tools/check_footprint.py` validates pads, model entries/offsets, envelopes, GLB nodes, viewer embedding, reference-board extents and demo clearances.

```powershell
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb drc --output reports\demo-drc.rpt CRSF-ELRS-Receiver-Bay.kicad_pcb
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_footprint.py
```

### Using the footprint on another carrier

1. Copy `CRSF_ELRS_Receiver_Bay.kicad_mod` into your project footprint library, or add `CRSF-ELRS-Receiver-Bay.pretty` via your `fp-lib-table`.
2. Copy `models/pin_header_1x04_2.54mm_male_vertical.step` and the receiver STEP files you want into a `models/` folder under your project root (`${KIPRJMOD}`), or edit the model path prefix. The footprint expects all six files; delete model entries for receivers you do not copy.
3. Place the footprint on top or bottom (flip/rotate as needed) and route pins 1&ndash;4 to UART, 5 V and ground. Keep the **11.40 &times; 3.80 mm header-only hard courtyard** clear. The **19.69 &times; 24.97 mm** white receiver-overhang outline is soft: short passives up to 1.4 mm high may sit underneath, but keep taller parts out of that envelope.
4. Keep vertical clearance: the pins reach 8.5 mm above the carrier (tallest docked feature), and a female jumper housing adds roughly 12 mm on top. The header is vertical, so the plug approaches from above; no horizontal cable zone is required beyond the header body.

When all five receiver bodies are visible they are **alternatives overlaid on the same header**, not five receivers to populate at once.

## GLB nodes, colors and regeneration

- `models/receiver-bodies.glb` &mdash; standalone overlay: header + five receiver nodes.
- `models/<receiver>.glb` &mdash; per-receiver snapshot: header + that receiver.
- `models/reference-board.glb` &mdash; optional viewer reference board: PCB, holes, J8 pads, courtyard and silkscreen.
- `exports/demo-board.glb` &mdash; full demo-board export with `J8__`-prefixed dock/receiver nodes.
- `exports/receiver-bay-viewer.html`, `docs/index.html` &mdash; generated self-contained viewer from the central `hardware-viewer` builder + this repo's `viewer.json`.

Node names: `pin_header_1x04_2.54mm_male_vertical`, `tbs_crossfire_nano_rx`, `tbs_crossfire_diversity_nano_rx`, `radiomaster_rp1_v2`, `radiomaster_rp3_v2`, `radiomaster_rp4td`. Reference-board nodes: `reference_board_pcb`, `reference_board_holes`, `reference_footprint_pads`, `reference_footprint_courtyard`, `reference_footprint_silkscreen`.

```powershell
# 0. Clone the central viewer as a sibling for local builds / the shim:
#    git clone https://github.com/FortneyManufacturingLLC/hardware-viewer ../hardware-viewer
# 1. Header + receiver models, footprint, catalog, color manifest (isolated env recommended; see docs/receiver-bay.md)
& "$env:TEMP\b123d-venv\Scripts\python.exe" tools\generate_receivers.py
python tools\generate_reference_board.py
python tools\make_receiver_viewer.py       # thin shim -> ../hardware-viewer/tools/build_viewer.py viewer.json
python tools\render_receiver_preview.py
# 2. Demo board + checks
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\generate_demo_board.py
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb drc --output reports\demo-drc.rpt CRSF-ELRS-Receiver-Bay.kicad_pcb
& 'C:\Program Files\KiCad\8.0\bin\python.exe' tools\check_footprint.py
# 3. Demo-board GLB + colour/node post-processing
& 'C:\Program Files\KiCad\8.0\bin\kicad-cli.exe' pcb export glb --subst-models --force -o exports\demo-board.glb CRSF-ELRS-Receiver-Bay.kicad_pcb
python tools\recolor_glb.py exports\demo-board.glb
python tools\name_rx_glb_nodes.py exports\demo-board.glb
```

| Tool | Purpose |
|---|---|
| `tools/generate_receivers.py` | Build the header + five receiver STEP/GLB bodies, overlay GLBs, catalog, colour manifest and `.kicad_mod` (`fortney-cad`, `build123d`, `pygltflib`) |
| `tools/generate_reference_board.py` | Build `models/reference-board.glb` (`numpy`, `pygltflib`) |
| `tools/generate_demo_board.py` | Build the 42 &times; 50 mm demo `.kicad_pcb` (KiCad Python `pcbnew`) |
| `tools/recolor_glb.py`, `tools/name_rx_glb_nodes.py` | Restore generated-body colours and assign readable node names in a KiCad-exported board GLB |
| `tools/check_footprint.py` | Validate pads, model entries/offsets, envelopes, GLB nodes, viewer/reference board and demo clearances (KiCad Python) |
| `tools/make_receiver_viewer.py` | Thin shim that calls the central `hardware-viewer` builder with [`viewer.json`](viewer.json) |
| `tools/render_receiver_preview.py` | Rebuild the receiver lineup figure |
| `tools/glb_render.py` | Local small GLB rasterizer; the coloured-XCAF `StepBuilder` comes from the shared [`fortney-cad`](https://github.com/FortneyManufacturingLLC/fortney-cad) toolkit |

See [`docs/receiver-bay.md`](docs/receiver-bay.md) for full geometry, docking transforms, model notes and regeneration details. Model bodies are independent Fortney-authored approximations from published dimensions, pad layouts and public product photographs; they are not copper-accurate PCBAs or manufacturer-certified drawings. Physical samples should be checked before tooling.

## Reference integration

The design was originally placed on [`FortneyManufacturingLLC/CM5-AIO-V1`](https://github.com/FortneyManufacturingLLC/CM5-AIO-V1) as bottom-side J8. This revision seats every receiver on the black spacer, shifts TBS Diversity &minus;2.54 mm and shifts RP1/RP4TD away from the header by 0.97/1.045 mm. The hard courtyard is now header-only (**11.40 &times; 3.80 mm**), but the soft composite receiver overhang is **19.69 &times; 24.97 mm**. At the old CM5 J8 origin (u = 90.0 mm, bottom, rotated 180&deg;) the TBS Diversity body would still reach u = 101.54 mm &mdash; 1.54 mm past the 100 mm board edge &mdash; so **the old CM5 J8 position and clearance numbers are not valid for this revision**. CM5 AIO V1 needs a new bay placement/floorplan check before syncing this footprint. The demo board is the validated placement for this revision. The optional Adafruit BNO085 breakout THT pin field in the old CM5 corner remains a bay conflict whenever the bay is populated.

## Repository layout

```text
CRSF-ELRS-Receiver-Bay/
├─ CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod  composite KiCad footprint
├─ CRSF-ELRS-Receiver-Bay.kicad_pcb / .kicad_pro / fp-lib-table    42 x 50 mm demo project
├─ models/                                                         header + receiver STEP/GLB, overlay, catalog, color manifest
├─ viewer.json                                                     thin manifest for the shared hardware-viewer engine
├─ exports/receiver-bay-viewer.html                                self-contained WebGL viewer (built artifact)
├─ exports/demo-board.glb                                          demo-board GLB with named J8__ nodes
├─ docs/receiver-bay.md, docs/licensing-assessment.md              integration guide + licensing assessment
├─ docs/assets/                                                    FortneyMFG wordmark, icon and favicon (all rights reserved)
├─ .github/workflows/pages.yml                                     reuses FortneyManufacturingLLC/hardware-viewer Pages workflow
├─ docs/images/                                                    viewer screenshots and receiver lineup figure
├─ tools/                                                          generators, viewers, GLB post-processors, validator
├─ reports/                                                        demo DRC report + validation JSON
├─ LICENSE, LICENSES/, NOTICE, THIRD_PARTY_NOTICES.md              license texts and notices
└─ CONTRIBUTING.md, COMMERCIAL_LICENSING.md, TRADEMARKS.md         policy documents
```

## Licensing

`Copyright (c) 2026 Fortney Manufacturing LLC`

This is a mixed-license, first-party open-source project. The component map:

| Area | License | Notes |
|---|---|---|
| Footprint, demo KiCad project, STEP/GLB models (including the 1&times;4 header and reference board), catalog/clearance/validation data (`CRSF-ELRS-Receiver-Bay.pretty/`, `*.kicad_*`, `fp-lib-table`, `models/`, `exports/demo-board.glb`, `reports/`) | **CERN-OHL-S-2.0** | Primary license in `LICENSE` / `LICENSES/CERN-OHL-S-2.0.txt`; strongly reciprocal hardware license; commercial manufacture and sale permitted |
| Tools (`tools/`) and viewer code (`exports/receiver-bay-viewer.html`, `docs/index.html`) | **GPL-3.0-only** | `LICENSES/GPL-3.0-only.txt`; embedded GLBs in the viewer remain CERN-OHL-S-2.0 |
| Documentation, README, policy docs and renders (`docs/`, `docs/images/`, root policy markdown; except `docs/index.html` and `docs/assets/`) | **CC-BY-SA-4.0** | `LICENSES/CC-BY-SA-4.0.txt`; underlying hardware in renders remains CERN-OHL-S-2.0 |
| FortneyMFG wordmark, icon/favicon assets (`docs/assets/`) and Fortney Manufacturing LLC / CRSF-ELRS Receiver Bay names and logos | **All rights reserved** | See `TRADEMARKS.md`; not covered by the open-source licenses |
| Third-party material (KiCad mounting-hole footprints loaded at runtime for the demo, TBS/RadioMaster names and product designs) | **Their own terms** | `THIRD_PARTY_NOTICES.md`; not relicensed |

- **Commercial use:** CERN-OHL-S-2.0 already permits commercial manufacture and sale of covered hardware; modifications to covered designs must stay available under CERN-OHL-S-2.0. An alternative commercial license for eligible first-party technology may be available from Fortney Manufacturing LLC &mdash; see `COMMERCIAL_LICENSING.md`. It cannot cover third-party rights.
- **Contributions:** external contributions require a company-approved CLA that preserves commercial relicensing rights; the CLA is not finalized yet. See `CONTRIBUTING.md`.
- **Governance assessment:** the policy-by-policy review is in [`docs/licensing-assessment.md`](docs/licensing-assessment.md).
- **Notices:** full attribution is in [`NOTICE`](NOTICE) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

TBS, Team BlackSheep, Crossfire, RadioMaster, ExpressLRS, ELRS, KiCad and any other names are trademarks of their respective owners and are used here for identification only; no affiliation or endorsement is implied.
