<!-- SPDX-License-Identifier: CC-BY-SA-4.0 -->

# Contributing to CRSF/ELRS Receiver Bay

`Copyright (c) 2026 Fortney Manufacturing LLC` — contributions are accepted only under the
terms below. This file is a project policy summary, not a legal agreement.

## Licensing of contributions

- **External contributions require a company-approved Contributor License Agreement (CLA).**
  The CLA must preserve Fortney Manufacturing LLC's rights to continue offering the project
  under its open-source licenses **and** under alternative commercial licenses. A Developer
  Certificate of Origin (DCO) sign-off alone is not sufficient for that purpose.
- The CLA text has **not yet been finalized or published** (owner/legal approval required). Do
  not treat this file as a CLA. Before submitting anything beyond a trivial typo, contact the
  repository owner through the Fortney Manufacturing LLC organization page and wait for the
  approved CLA process.
- Until an approved CLA is in place, the owner may decline or defer non-trivial external
  contributions. Preserve contributor attribution in commit history and file headers where
  applicable.
- By submitting a contribution you confirm you have the right to license it and that it does
  not knowingly include third-party material under incompatible terms.

## Component licenses in this repository

This is a mixed-license repository; see `README.md` ("Licensing"), `NOTICE`,
`THIRD_PARTY_NOTICES.md` and `LICENSES/`.

| Area | License | Notes |
|---|---|---|
| `CRSF-ELRS-Receiver-Bay.pretty/` footprint, demo KiCad project (`*.kicad_*`, `fp-lib-table`), `models/*.step`, `models/*.glb` (including `reference-board.glb`), `exports/demo-board.glb`, `reports/` | CERN-OHL-S-2.0 | Reciprocal hardware license |
| `tools/` | GPL-3.0-only | Python generators, renderers, GLB post-processors, validators |
| `exports/receiver-bay-viewer.html`, `docs/index.html` | GPL-3.0-only (code); embedded GLBs are CERN-OHL-S-2.0 | Self-contained viewer and GitHub Pages copy; embedded hardware models keep their hardware license |
| `docs/`, `README.md`, policy documents, `docs/images/` | CC-BY-SA-4.0 | Documentation; renders' underlying hardware remains CERN-OHL-S-2.0 |
| Branding, logos, project names | All rights reserved | See `TRADEMARKS.md` |
| Third-party names, KiCad mounting-hole footprints | Their own terms | See `THIRD_PARTY_NOTICES.md`; do not relicense |

Add `SPDX-License-Identifier` headers to new source files (`GPL-3.0-only` for tools,
`CERN-OHL-S-2.0` for hardware/CAD where the format permits, `CC-BY-SA-4.0` for documentation)
and register new files in the license map.

## Design and tooling rules

- Standalone **KiCad 8** footprint library and demo project; no Fusion 360 dependency.
  Mechanical receiver bodies are generated with `tools/generate_receivers.py`; do not add
  opaque vendor CAD binaries without documented source and redistribution permission.
- Preserve third-party notices. Do not remove the KiCad mounting-hole attribution or
  third-party trademark acknowledgements. Record any new third-party CAD, code or images in
  `THIRD_PARTY_NOTICES.md` with source and license before submitting.
- Keep the generator reproducible: after editing models/footprint, rerun
  `tools/generate_receivers.py`, regenerate the demo board, and keep
  `reports/demo-drc.rpt` at **0 violations** and `tools/check_footprint.py` passing.
- The dock is a straight through-hole **1x4 2.54 mm pitch male pin header** (not JST-GH),
  with pinout **1 RX, 2 TX, 3 5V, 4 GND** (receiver-side names). Pinout or header changes
  require updating the footprint, catalog, README, `docs/receiver-bay.md` and the demo
  silkscreen together.
- Receiver bodies are compatibility/clearance approximations. If adding a model, use
  published dimensions and your own geometry; do not copy manufacturer CAD or photographs
  into the repository.

## Reporting

Use the GitHub issue tracker or contact the owner through the organization page.
Licensing/CLA questions: see `COMMERCIAL_LICENSING.md` and the repository owner.
