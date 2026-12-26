<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# CRSF / ELRS Receiver Bay — design and integration guide

`Copyright (c) 2026 Fortney Manufacturing LLC`

This repository packages a reusable KiCad receiver dock: one composite footprint carries a
straight **1x4 2.54 mm pitch through-hole male pin header** and pad-aligned 3D overlays of five
popular receivers. Every receiver PCB underside sits directly on the black header insulator.
Pads with a plated hole are aligned on header pins 1-4 (RX, TX, 5V, GND) so the pins pass
through the holes. Solid-pad receivers have no holes: they are shifted away from the header
until each pad front edge only touches its pin face - no pin passes through the PCB - while
the pad centres stay directly in line with pins 1-4 in X, so each pad is immediately next to
its own pin. The header and body
models are separate named nodes; every receiver snapshot and per-receiver GLB includes the
header so the pad-to-pin relationship is visible.

![Receiver bodies: individual bodies with the 1x4 header and the pad-aligned overlay](images/receiver-bodies.png)

## 1. What is in the footprint

| Item | Value |
|---|---|
| Footprint | `CRSF-ELRS-Receiver-Bay:CRSF_ELRS_Receiver_Bay` in `CRSF-ELRS-Receiver-Bay.pretty/CRSF_ELRS_Receiver_Bay.kicad_mod` |
| Connector | Straight through-hole **1x4 2.54 mm pitch male pin header** (0.64 mm square pins; 10.16 x 2.5 mm insulator; pins 8.5 mm above the PCB, 3.0 mm solder tails below) |
| Land pattern | 4 PTH pads on 2.54 mm pitch at x = -3.81, -1.27, +1.27, +3.81 mm, y = 0; 1.7 mm pads, 1.0 mm drill; pin 1 rectangular at the -X end, pins 2-4 oval |
| Dock pinout | **1 = RX**, **2 = TX**, **3 = 5V**, **4 = GND** (receiver-side names) |
| Carrier nets | pin 1 RX -> carrier UART TX (`CRSF_TX`); pin 2 TX -> carrier UART RX (`CRSF_RX`); pin 3 `5V`; pin 4 `GND` |
| Receiver bodies | TBS Crossfire Nano RX; TBS Crossfire Diversity Nano RX; RadioMaster RP1 V2, RP3 V2 and RP4TD |
| Origin | header pin-row centre. Pin row along local **X** at y = 0; receiver bodies extend toward local **-Y**; every receiver's CRSF pad row is centred on local y = 0 |
| Header body | x +/-5.08 mm, y +/-1.25 mm; black insulator 2.5 mm high; pins reach z = 8.5 mm, tails to z = -3.0 mm |
| Combined body union | local **x -11.54..+8.15 mm**, y **-24.02..+1.25 mm** (20.19 x 25.27 mm, including the header; TBS Diversity shifted left 2.54 mm; RP4TD sets the +X edge and antenna-side extent) |
| Composite receiver overhang (soft) | exact union of the five docked receiver PCB outlines: local **x -11.54..+8.15 mm**, y **-24.02..+0.95 mm** (**19.69 x 24.97 mm**); drawn on `F.SilkS`, top edge breaks at the header outline |
| Hard placement keepout (`F.CrtYd`) | header only: header silk (+/-5.45 x +/-1.65 mm) + 0.25 mm = local **x -5.70..+5.70 mm**, y **-1.90..+1.90 mm** (**11.40 x 3.80 mm**) |
| Under-board clearance | **1.50 mm** minimum below the lowest receiver underside component; **1.40 mm** max component height with 0.10 mm margin |

This is **not a JST-GH or JST-SH connector**. It is the common 0.1-inch (2.54 mm) header
soldered directly to the carrier board; a 4-pin female jumper/DuPont cable plugs down onto
it. The 3D header model (`models/pin_header_1x04_2.54mm_male_vertical.step`) is first-party
Fortney geometry - there is no vendor connector model or `KICAD8_3DMODEL_DIR` dependency in
the footprint. All six model entries (header + five receiver bodies) resolve under
`${KIPRJMOD}/models/<slug>.step`.

### Wiring the dock

The receivers themselves have solder pads (none of the five has a fitted 0.1-inch header).
The 3D overlay shows the pad-to-header relationship as if the receiver sat on the header; in
a wired carrier build, use a 4-pin female jumper cable on the male header and solder the
free ends to the receiver pads:

| Header pin | RadioMaster RP1 / RP3 / RP4TD pad | TBS Crossfire Nano / Diversity Nano pad | Carrier connection |
|---|---|---|---|
| 1 RX | RX (data into receiver) | CH2 (CRSF RX) | carrier UART TX (`CRSF_TX`) |
| 2 TX | TX (data out of receiver) | CH1 (CRSF TX) | carrier UART RX (`CRSF_RX`) |
| 3 5V | 5V | 5V IN | protected 5 V rail |
| 4 GND | GND | GND | ground |

RX and TX are named from the **receiver's** point of view. RadioMaster prints its bottom-edge
pads as `RX TX 5V G` / `R T 5V G`; TBS labels the same CRSF signals CH2 (CRSF RX) and CH1
(CRSF TX), with 5 V / GND on the adjacent pad row. Cross the UART on the carrier: receiver
TX -> carrier RX, receiver RX -> carrier TX.

## 2. Receiver envelope and pad-docking data

All dimensions in mm. Model bodies use +X across, +Y toward the antenna end, +Z up; the
receiver's pad edge is at the bottom (-Y). All receivers have a 2.54 mm CRSF pad row.

| Model | Envelope W x L x H | Published size | Antennas | Pads / connector | Files |
|---|---|---|---|---|---|
| TBS Crossfire Nano RX | 11.0 x 18.0 x 3.6 (nominal) | 11 x 18 mm; thickness not published | 1x U.FL | Front row holes (2.54 mm): **CH2=RX, CH1=TX, 5V IN, GND**; side row: CH3, CH4, SCL, SDA | `models/tbs_crossfire_nano_rx.{step,glb}` |
| TBS Crossfire Diversity Nano RX | 18.0 x 24.0 x 5.0 | 24 x 18 x 5 mm | 2x U.FL | Front row holes (2.54 mm, 6 pads): CH4, CH3, **CH2=RX, CH1=TX, 5V IN, GND**; side row: BAT, GND, SDA, SCL, CH8..CH5 | `models/tbs_crossfire_diversity_nano_rx.{step,glb}` |
| RadioMaster RP1 V2 | 11.0 x 13.0 x 3.0 | 13 x 11 x 3 mm | 1x U.FL | **Solid pads, no holes (2.54 mm, 1.80 mm wide): RX, TX, 5V, G** + BOOT pad | `models/radiomaster_rp1_v2.{step,glb}` |
| RadioMaster RP3 V2 | 13.0 x 22.0 x 4.0 | 22 x 13 x 4 mm | 2x U.FL | **Plated-hole pads (2.54 mm, 1.0 mm hole): R, T, 5V, G** | `models/radiomaster_rp3_v2.{step,glb}` |
| RadioMaster RP4TD | 16.3 x 23.7 x 4.0 | 23.7 x 16.3 x 4.0 mm | 2x U.FL | **Solid pads, no holes (2.54 mm, 1.80 mm wide): RX, TX, 5V, GND** | `models/radiomaster_rp4td.{step,glb}` |

### Pad-to-pin docking (pins 1 RX, 2 TX, 3 5V, 4 GND)

Every receiver's PCB underside is seated directly on the black header insulator:
**lift = 2.5 mm - PCB underside thickness**. Header pins occupy local y -0.32..+0.32 mm
(0.64 mm square posts) with their centres on local y = 0; in the overlay GLB the pin row is at
Z = +2.4 mm.

| Receiver | Pads at pins 1..4 | Pad style | Dock X shift | Away shift | Dock lift | Result |
|---|---|---|---|---|---|---|
| TBS Crossfire Nano RX | CH2, CH1, 5V IN, GND (indices 0..3) | 1.0 mm holes | 0.00 mm | 0 | **1.60 mm** (2.5 - 0.90) | PCB on black spacer; pins pass through the 4 pad holes |
| TBS Crossfire Diversity Nano RX | CH2, CH1, 5V IN, GND (indices 2..5 of 6) | 1.0 mm holes | **-2.54 mm** | 0 | **1.50 mm** (2.5 - 1.00) | Body shifted left 2.54 mm so pins 1-4 meet CH2..GND, not CH4..CH1; PCB on spacer, pins pass through holes |
| RadioMaster RP1 V2 | RX, TX, 5V, G (indices 0..3) | Solid edge pads, no holes | 0.00 mm | **0.970 mm** | **1.65 mm** (2.5 - 0.85) | PCB on black spacer; pads at x -3.81/-1.27/+1.27/+3.81 mm directly in front of pins 1-4; each pad front edge at y = -0.32 mm touches its pin face; pad immediately next to pin; no pin through PCB |
| RadioMaster RP3 V2 | R, T, 5V, G (indices 0..3) | 1.0 mm holes | 0.00 mm | 0 | **1.50 mm** (2.5 - 1.00) | PCB on black spacer; pins pass through the 4 pad holes |
| RadioMaster RP4TD | RX, TX, 5V, GND (indices 0..3) | Solid edge pads, no holes | 0.00 mm | **1.045 mm** | **1.50 mm** (2.5 - 1.00) | PCB on black spacer; pads at x -3.81/-1.27/+1.27/+3.81 mm directly in front of pins 1-4; each pad front edge at y = -0.32 mm touches its pin face; pad immediately next to pin; no pin through PCB |

The solid gold pads are 1.80 mm wide, 1.30 mm deep (RP1) or 1.45 mm deep (RP4TD). Each pad is
centred on its header pin in X. Shifted away by `pad_inset + pin/2` (0.65 + 0.32 = 0.97 mm
RP1; 0.725 + 0.32 = 1.045 mm RP4TD), the pad/board front edge is at local y = -0.32 mm and
touches the antenna-side face of the 0.64 mm pin: the pad is immediately next to its pin, and
no pin intersects the PCB. Because the header insulator extends to y = -1.25 mm, the board
still overlaps and rests on the black spacer by 0.93 mm.

**Hard vs soft keepout.** The KiCad courtyard (`F.CrtYd`) is deliberately **header-only**:
the header silk + 0.25 mm margin = 11.40 x 3.80 mm. The composite receiver overhang is drawn
as a white `F.SilkS` outline at the exact union of the five docked PCB outlines. It is a
**soft** envelope, not a hard placement keepout. Every receiver's lowest bottom-side
component clears the carrier by 1.50-1.65 mm (minimum 1.50 mm on TBS Diversity, RP3 V2 and
RP4TD), so short passives and low-profile packages up to **1.4 mm** high (0.10 mm margin) may
sit beneath a receiver board. Taller parts still need to stay outside the overhang outline;
the courtyard does not enforce that for you.

In the footprint 3D model the receiver offsets are `(offset_x, -pad_y + away, lift)`:

| Receiver | Model offset (x, y, z) mm | Overlay translation (x, y, z) mm | Pins vs holes/pads |
|---|---|---|---|
| TBS Crossfire Nano RX | (0.000, 8.100, 1.600) | (0.00, 1.60, -5.700) | pin centres at holes (Z = +2.400) |
| TBS Crossfire Diversity Nano RX | (-2.540, 11.050, 1.500) | (-2.54, 1.50, -8.650) | pin centres at holes (Z = +2.400) |
| RadioMaster RP1 V2 | (0.000, 6.820, 1.650) | (0.00, 1.65, -4.420) | pad front edge at Z = +2.080 touches pin faces (+2.080..+2.720); pad centres Z = +1.430 directly behind pins in X |
| RadioMaster RP3 V2 | (0.000, 10.275, 1.500) | (0.00, 1.50, -7.875) | pin centres at holes (Z = +2.400) |
| RadioMaster RP4TD | (0.000, 12.170, 1.500) | (0.00, 1.50, -9.770) | pad front edge at Z = +2.080 touches pin faces (+2.080..+2.720); pad centres Z = +1.355 directly behind pins in X |

Pins reach 8.5 mm above the carrier, so they show 5-7 mm above the seated PCBs (and through
the holes on TBS Nano/Diversity/RP3). All models stay inside the 40 mm stack gap.

Sources: TBS Crossfire Nano / Diversity Nano quick-start guides (rev. 2021-10-14) and user
manuals; RadioMaster RP1 V2, RP3 / RP3 V2 and RP4TD user manuals and product photographs. The
header and receiver models are **independent Fortney-authored approximations** built from
standard header dimensions and published receiver envelope dimensions, pad layouts and public
product photographs. They are not vendor STEP exports and are not a substitute for a physical
fit check. See `THIRD_PARTY_NOTICES.md` for third-party product/trademark notes.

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
   at the left (-X); header at y = 0, receivers extend to -Y. **Bottom side:** flip and rotate
   as needed; the 3D offsets transform with the footprint.
4. Route the four signals: pin 1 RX -> UART TX, pin 2 TX -> UART RX, pin 3 5V, pin 4 GND.
   Keep the header-only hard courtyard clear (x -5.70..+5.70, y -1.90..+1.90 mm). The white
   composite receiver-overhang silk (x -11.54..+8.15, y -24.02..+0.95 mm) is a soft envelope:
   short parts up to 1.4 mm high may sit underneath; keep taller parts outside it.
5. Keep vertical clearance above the header: pins reach 8.5 mm above the carrier (the tallest
   docked feature), and a female jumper housing adds roughly 12 mm on top. The header is
   vertical, so the plug approaches from above; no horizontal cable zone is required beyond
   the header body.

When all five receiver 3D bodies are visible they are **alternatives overlaid on the same
header**, not five receivers to populate at once. Use the browser viewer or KiCad's model
entries to inspect one body at a time.

### Reference demo board

`CRSF-ELRS-Receiver-Bay.kicad_pcb` is a 42 x 50 mm, 2-layer, unrouted reference coupon
(`tools/generate_demo_board.py`) with `J8` on the top side at board-local (21.0, 30.0) mm and
four M3 NPTH mounting holes at (4.5, 4.5), (37.5, 4.5), (4.5, 45.5), (37.5, 45.5). On that
board the header-only hard courtyard occupies **u 15.30..26.70 mm, v 28.10..31.90 mm**
(15.30 mm to the board edge, 13.72 mm to the nearest M3 mounting-hole courtyard). The soft
composite receiver overhang occupies **u 9.46..29.15 mm, v 5.98..30.95 mm**: 5.98 mm from the
top board edge, 2.36 mm from the nearest mounting-hole courtyard, 9.46 mm from the left edge
and 12.85 mm from the right edge. Open the project in KiCad 8 or open
`exports/receiver-bay-viewer.html` / `docs/index.html` for the pad-aligned overlay with the
reference-board option.

Demo validation: **0 DRC violations, 0 unconnected pads, 0 footprint errors**
(`reports/demo-drc.rpt`) and all checks in `tools/check_footprint.py` pass
(`reports/validation.json`).

## 4. Reference integration status - CM5 AIO V1

The earlier revision of this dock was placed on
[`FortneyManufacturingLLC/CM5-AIO-V1`](https://github.com/NexusCommons/AgOpenNexus-Universal-Field-Controller)
as bottom-side J8 at (90.0, 48.4) mm, flipped and rotated 180 deg. This revision seats all
bodies on the black spacer, shifts TBS Diversity -2.54 mm and shifts RP1/RP4TD 0.97/1.045 mm
away from the header so each pad front edge touches its pin face. The hard courtyard is
header-only (11.40 x 3.80 mm), but the soft composite receiver overhang is 19.69 x 24.97 mm.
At the old CM5
placement (origin u = 90, bottom rotated 180 deg) the TBS Diversity body still reaches
**u = 101.54 mm** - 1.54 mm past the 100 mm board edge - and the old clearance budget no
longer applies. **CM5 AIO V1 needs a new bay placement or surrounding floorplan adjustment
before syncing this revision.** The standalone demo board above is the validated placement
for this revision.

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
mm. Hole-pad receivers have their pad centres at Z = +2.4 mm; solid-pad receivers are shifted
away so their pad front edge is at Z = +2.08 mm, touching the pin faces at Z = +2.08..+2.72 mm,
with each pin directly in front of its pad centre in X. Shifts and Y lifts are listed in
section 2; every PCB underside sits on the 2.5 mm black spacer. Every per-receiver GLB
(`models/<receiver>.glb`) contains the header node plus that receiver.

Self-contained viewer: open `exports/receiver-bay-viewer.html` or `docs/index.html` in any
modern browser (no server or network required; both GLBs are embedded), or use the GitHub
Pages entry at <https://nexuscommons.github.io/CRSF-ELRS-Receiver-Bay/>.
Checkboxes toggle the header and each body; each receiver also has a **Solo** button (shows
only that body plus the header). "Show all", "Hide all", "Reset view" and camera presets
(3/4, Top, Pin edge, Side) are included. The viewer shell, WebGL engine and FortneyMFG
Navy/Cool Silver masthead live centrally in
[`FortneyManufacturingLLC/hardware-viewer`](https://github.com/FortneyManufacturingLLC/hardware-viewer);
this repo supplies only `viewer.json` + its GLBs and calls the shared builder/workflow.

### Reference board option in the viewer

The **"KiCad reference board"** checkbox (off by default) overlays
`models/reference-board.glb` in the same pad-aligned coordinate frame:

- 42 x 50 mm demo PCB (1.6 mm thick, green solder mask) with the four M3 NPTH holes;
- J8's four PTH lands (1.7 mm, 1.0 mm bores; pin 1 rectangular) directly under the 1x4
  header's four pins (pin row at overlay Z = +2.4 mm, X = -3.81 / -1.27 / +1.27 / +3.81 mm);
- white silkscreen: outline around the 10.16 x 2.5 mm header body, pin-1 tick at -X, and
  the composite receiver-overhang outline locked to the union of the five docked PCB
  outlines: X -11.54..+8.15 mm, Z -21.62..+3.35 mm (top edge breaks at the header silk);
- cyan **F.CrtYd** hard courtyard outline: header only, overlay X -5.70..+5.70 mm,
  Z +0.50..+4.30 mm (footprint local x -5.70..+5.70, y -1.90..+1.90, shifted +2.4 mm in
  overlay Z).

When the option is enabled the camera pulls back and centres on the board. All five bodies
now sit directly on the black spacer while the header pins project 8.5 mm up. Through-hole
bodies (TBS Nano/Diversity, RP3) show the pins passing through their pad holes; solid-pad
bodies (RP1/RP4TD) are shifted 0.97/1.045 mm away so each pad front edge touches its pin face
with the pin directly in front of the pad centre, so the pad is immediately next to its pin
and no pin passes through the PCB. The white composite overhang is the soft envelope for
the receiver boards (parts up to 1.4 mm high allowed underneath); the cyan rectangle is the
header-only hard courtyard. The reference-board GLB top-level nodes are `reference_board_pcb`,
`reference_board_holes`, `reference_footprint_pads`, `reference_footprint_courtyard`,
`reference_footprint_silkscreen`.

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
It needs `fortney-cad` (the shared FortneyMFG toolkit, which pins `build123d` 0.13.0 / OCP
and supplies the coloured-XCAF `StepBuilder`), plus `pygltflib` and Pillow. If your main
Python has conflicting OCP packages, use an isolated environment:

```powershell
uv venv "$env:TEMP\crsf-rx-b123d" --python 3.13
uv pip install --python "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" "fortney-cad @ git+https://github.com/FortneyManufacturingLLC/fortney-cad@v0.1.0" pygltflib pillow
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py
& "$env:TEMP\crsf-rx-b123d\Scripts\python.exe" tools\generate_receivers.py --footprint-only
```

`--footprint-only` rewrites just the `.kicad_mod` (fast for silk/courtyard changes); omit it
for a full rebuild. Then:

```powershell
# central viewer checkout as a sibling (or set FORTNEY_HARDWARE_VIEWER)
git clone https://github.com/FortneyManufacturingLLC/hardware-viewer ../hardware-viewer
python tools\generate_reference_board.py
python tools\make_receiver_viewer.py       # thin shim -> ../hardware-viewer/tools/build_viewer.py viewer.json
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
   `tools/generate_receivers.py`, then register it in `BUILDERS` and `MODEL_ORDER`. Populate
   the pad data: `pad_xs_mm` (all pad centres along the CRSF row), `crsf_pad_indices` (which
   four pads are RX, TX, 5V, GND), `pad_inset_mm`, `pad_holes`, `pad_hole_mm` and
   `pcb_underside_mm`. `dock_metrics()` derives the rest: lift = 2.5 mm -
   `pcb_underside_mm`; selected pads line up with pins 1-4 in X; solid-pad rows get a
   `pad_inset_mm + 0.32 mm` shift away from the header so the pad front edge touches its pin
   face and no pin passes through the PCB.
2. Add the slug to `NODE_SUFFIXES` in `tools/name_rx_glb_nodes.py` (as `rx_<slug>`, in the
   same order as `MODEL_ORDER`).
3. Rerun the generator, reference board, demo board, validation, viewer and preview commands
   above.
4. Extents are computed automatically from `DOCK[slug]` (pad-aligned x shift, width, length
   and pad inset): the composite receiver overhang (`F.SilkS`) is the exact receiver PCB
   union, the header-only hard courtyard (`F.CrtYd`) is header silk + 0.25 mm, and the
   under-board allowance is minimum lift - 0.10 mm. Re-check demo and carrier clearances
   after adding a body.

The 1x4 header itself is defined by `HEADER_*` constants and `build_pin_header()` in
`tools/generate_receivers.py`; changing its pitch, pin count or height requires updating the
pad helper loop, the catalog header block, the reference-board generator, demo board text
and this documentation.

## 8. Model construction notes

- Bodies are build123d solids written through the shared `fortney-cad` `StepBuilder` with
  XCAF face colours (black solder mask/insulator, gold
  header pins and pads, tin QFN leadframes, silver crystals, gold/ivory U.FL connectors,
  buttons, LEDs). Each STEP has one solid per pad/passive/IC, so the per-solid colour
  manifest stays aligned with KiCad's mesh numbering (`box_<i>_0`, `poly_<i>_0`,
  `cyl_<i>_0`).
- CRSF pad rows: TBS Nano 4 holes and TBS Diversity 6 holes on 2.54 mm pitch (1.0 mm holes);
  RP3 has 4 pads with 1.0 mm holes; RP1 and RP4TD have 4 solid gold edge pads per row (no
  holes), each 1.80 mm wide, centred directly in front of pins 1-4. They are shifted
  0.97/1.045 mm away from the header so each pad front edge at local y = -0.32 mm touches the
  antenna-side face of its pin (no pin passes through the PCB). Pad widths/depths: TBS
  round lands r = 0.92 mm; RP3 lands 2.05 mm wide, 1.45 mm deep; RP1 1.80 x 1.30 mm; RP4TD
  1.80 x 1.45 mm.
- The first-party header model has a 10.16 x 2.5 x 2.5 mm black insulator with a bevelled
  top step and white pin-1 paint mark at the -X end; four 0.64 mm square gold posts reach
  8.5 mm above the PCB (0.22 mm tapered tips) and extend 3.0 mm below it as solder tails.
- Outlines follow public product photographs: RP1 rounded/chamfered 11 x 13 mm; RP3 13 x 22
  with clipped top corners; RP4TD 16.3 x 23.7 with clipped top corners; TBS Nano plain
  11 x 18 mm; TBS Diversity 18 x 24 with a small top-right clip. Top-side QFNs, crystals,
  U.FL connectors, buttons, LEDs and pads plus bottom-side MCUs/crystals/passives are
  simplified visual representations, not copper-accurate PCBAs.
- Receiver base `z = 0` is the lowest bottom-side component; PCB underside sits at
  `pcb_underside_mm` (TBS Nano 0.90, TBS Diversity 1.00, RP1 0.85, RP3 1.00, RP4TD 1.00 mm).
  Every receiver is lifted by `2.5 - pcb_underside_mm` so the PCB underside rests on the
  black header insulator: 1.60 / 1.50 / 1.65 / 1.50 / 1.50 mm. TBS Nano thickness is nominal
  (manufacturer does not publish it); TBS Diversity is modelled to 5.0 mm. The model base is
  therefore 1.50-1.65 mm above the carrier: 1.50 mm minimum under-board clearance gives the
  1.40 mm max under-board component height (0.10 mm margin).
- The footprint `Reference` text sits at local y = +5.8, outside the header hard courtyard
  and the receiver overhang, so it does not overlap bodies or mounting-hole references.
- Antenna pigtails and their bend radius are not part of the body envelope; reserve height
  above the U.FL connectors separately.

## 9. Licensing

This is a mixed-license repository: hardware/CAD (footprint, demo board, header and receiver
STEP/GLB bodies, catalog/clearance data) is **CERN-OHL-S-2.0**; tools are **GPL-3.0-only**;
documentation and renders are **CC-BY-SA-4.0**; brand assets are all rights reserved.
Third-party notices are in `THIRD_PARTY_NOTICES.md`; the full component map is in `NOTICE`
and `README.md`; the governance-based review is in `docs/licensing-assessment.md`.
