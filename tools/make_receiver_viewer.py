# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Build the self-contained WebGL viewer for the receiver-bay GLB.

The generated HTML embeds ``models/receiver-bodies.glb`` and ``models/reference-board.glb``
as base64 and needs no network access or external library.  The header and each receiver
body are named top-level nodes; checkboxes hide/show them so the docked bodies can be
inspected one at a time (or all together for the union envelope check).  Each receiver also
has a Solo button, and camera preset buttons jump between a three-quarter, top, pin-edge and
side view.  A separate "KiCad reference board" toggle overlays the 42 x 50 mm demo PCB, J8
PTH pads, header silkscreen and courtyard outline so the dock location can be verified
visually.

Usage::

    python tools/make_receiver_viewer.py
"""
from __future__ import annotations

import base64
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLB = os.path.join(ROOT, "models", "receiver-bodies.glb")
REF_GLB = os.path.join(ROOT, "models", "reference-board.glb")
CATALOG = os.path.join(ROOT, "models", "receiver_catalog.json")
WORDMARK = os.path.join(ROOT, "docs", "assets", "fortneymfg-wordmark-white.svg")
FAVICON = os.path.join(ROOT, "docs", "assets", "fortneymfg-favicon.svg")
OUT = os.path.join(ROOT, "exports", "receiver-bay-viewer.html")
DOCS_INDEX = os.path.join(ROOT, "docs", "index.html")

HTML = r"""<!doctype html>
<!-- SPDX-License-Identifier: GPL-3.0-only (viewer code) / CERN-OHL-S-2.0 (embedded receiver models) -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#19457D">
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,__FAVICON__">
<title>CRSF / ELRS Receiver Bay | FortneyMFG</title>
<style>
  :root {
    color-scheme: light;
    --navy: #19457D;
    --navy-dark: #123461;
    --silver: #BCC4CC;
    --silver-2: #DDE3E9;
    --paper: #FFFFFF;
    --off: #F4F6F8;
    --ink: #1B2735;
    --muted: #5B6A7A;
    --line: #D3DAE2;
    --line-strong: #BCC4CC;
    --display: "Bahnschrift", "DIN Alternate", "Segoe UI", system-ui, sans-serif;
    --body: "Segoe UI", system-ui, -apple-system, sans-serif;
    --mono: "Cascadia Mono", "Consolas", ui-monospace, monospace;
  }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; font-family: var(--body); background: var(--off); color: var(--ink); }
  #app { display: flex; height: 100%; min-height: 0; }
  #side { width: 372px; flex: 0 0 372px; display: flex; flex-direction: column; min-height: 0; background: var(--paper); border-right: 1px solid var(--line); }
  .masthead { flex: 0 0 auto; padding: 17px 20px 13px; background: var(--navy); color: #fff; border-bottom: 4px solid var(--silver); }
  .wordmark { display: block; width: 188px; height: auto; }
  .masthead-sub { display: flex; justify-content: space-between; gap: 8px; margin-top: 11px; padding-top: 8px; border-top: 1px solid rgba(188, 196, 204, .38); font-family: var(--display); font-size: 8.5px; font-weight: 600; letter-spacing: .13em; color: var(--silver); text-transform: uppercase; }
  .side-body { flex: 1 1 auto; min-height: 0; overflow: auto; padding: 20px 20px 24px; }
  .side-body::-webkit-scrollbar { width: 8px; }
  .side-body::-webkit-scrollbar-thumb { background: var(--silver); border-radius: 0; }
  .kicker { margin: 0 0 3px; font-family: var(--display); font-size: 11px; font-weight: 700; letter-spacing: .15em; text-transform: uppercase; color: var(--navy); }
  h1 { margin: 0 0 8px; font-family: var(--display); font-size: 30px; line-height: 1.02; letter-spacing: -.01em; font-weight: 700; color: var(--ink); }
  h1 span { color: var(--navy); }
  p.lead { margin: 0 0 14px; font-size: 12.5px; line-height: 1.55; color: var(--muted); }
  p.lead strong { color: var(--ink); font-weight: 650; }
  .spec-grid { display: grid; grid-template-columns: 1fr 1fr 1fr; margin: 0 0 16px; border: 1px solid var(--line); border-radius: 2px; background: var(--off); }
  .spec-grid > div { padding: 8px 9px 7px; border-right: 1px solid var(--line); min-width: 0; }
  .spec-grid > div:last-child { border-right: 0; }
  .spec-k { display: block; font-family: var(--display); font-size: 8px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
  .spec-v { display: block; margin-top: 3px; font-family: var(--mono); font-size: 9px; font-weight: 600; line-height: 1.3; color: var(--navy); white-space: nowrap; }
  .toolbar { display: flex; gap: 6px; margin: 0 0 18px; }
  .btn { flex: 1; border: 1px solid var(--silver); border-radius: 2px; background: #fff; color: var(--navy); padding: 8px 6px; font-family: var(--display); font-size: 10px; font-weight: 700; letter-spacing: .07em; text-transform: uppercase; cursor: pointer; transition: background .12s, border-color .12s; }
  .btn:hover { background: #EEF2F6; border-color: var(--navy); }
  .btn.primary { background: var(--navy); border-color: var(--navy); color: #fff; }
  .btn.primary:hover { background: var(--navy-dark); }
  .btn:active { transform: translateY(1px); }
  .section { display: flex; align-items: center; justify-content: space-between; margin: 0 0 8px; padding-bottom: 5px; border-bottom: 1px solid var(--line); font-family: var(--display); font-size: 10px; font-weight: 700; letter-spacing: .13em; text-transform: uppercase; color: var(--navy); }
  .section .count { font-family: var(--mono); font-size: 9.5px; font-weight: 400; letter-spacing: 0; text-transform: none; color: var(--muted); }
  .rx { position: relative; display: flex; gap: 9px; align-items: flex-start; padding: 9px 9px 9px 10px; margin-bottom: 6px; border: 1px solid var(--line); border-left: 3px solid var(--line); border-radius: 2px; background: #fff; transition: background .12s, border-color .12s; }
  .rx:hover { border-color: var(--silver); }
  .rx.off { opacity: .6; background: #F8FAFB; }
  .rx.on { border-left-color: var(--navy); }
  .rx.ref { background: var(--off); border-color: var(--line); margin-bottom: 14px; }
  .rx.ref.on { background: #EDF2F7; border-left-color: var(--navy); }
  .rx input[type=checkbox] { flex: 0 0 auto; width: 15px; height: 15px; margin: 2px 0 0; accent-color: var(--navy); cursor: pointer; }
  .rx input[type=checkbox]:focus-visible { outline: 2px solid var(--navy); outline-offset: 2px; }
  .rx label { flex: 1; min-width: 0; padding-right: 42px; cursor: pointer; }
  .rx.ref label { padding-right: 0; }
  .name { display: flex; align-items: center; flex-wrap: wrap; gap: 6px; font-size: 12.5px; font-weight: 650; line-height: 1.3; color: var(--ink); }
  .tag { font-family: var(--display); font-size: 8px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; padding: 1px 5px; border: 1px solid var(--silver); border-radius: 2px; color: var(--navy); background: var(--silver-2); }
  .tag.navy { background: var(--navy); border-color: var(--navy); color: #fff; }
  .tag.silver { background: var(--silver-2); border-color: var(--silver); color: var(--navy); }
  .meta { margin-top: 2px; font-size: 11px; line-height: 1.45; color: var(--muted); }
  .dockline { margin-top: 3px; font-size: 10.5px; line-height: 1.45; color: var(--navy); }
  .rx .slug { margin-top: 3px; font-family: var(--mono); font-size: 9.5px; color: #7B8897; word-break: break-all; }
  .solo { position: absolute; top: 8px; right: 8px; border: 1px solid var(--silver); border-radius: 2px; background: #fff; color: var(--navy); padding: 3px 6px; font-family: var(--display); font-size: 8px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; cursor: pointer; transition: background .12s, border-color .12s; }
  .solo:hover { background: var(--navy); border-color: var(--navy); color: #fff; }
  .solo:focus-visible { outline: 2px solid var(--navy); outline-offset: 2px; }
  .note { margin-top: 14px; padding-top: 10px; border-top: 1px solid var(--line); font-size: 10.5px; line-height: 1.5; color: #7B8897; }
  .note code { font-family: var(--mono); font-size: 9.5px; color: var(--muted); }
  #stage {
    position: relative; flex: 1 1 auto; min-width: 0; overflow: hidden; background-color: #EEF2F6;
    background-image:
      linear-gradient(rgba(25, 69, 125, .055) 1px, transparent 1px),
      linear-gradient(90deg, rgba(25, 69, 125, .055) 1px, transparent 1px),
      linear-gradient(180deg, #FAFBFC 0%, #E5EAF0 100%);
    background-size: 32px 32px, 32px 32px, 100% 100%;
  }
  canvas { position: absolute; inset: 0; z-index: 1; display: block; width: 100%; height: 100%; touch-action: none; cursor: grab; }
  canvas.dragging { cursor: grabbing; }
  .stage-ui { position: absolute; z-index: 3; pointer-events: none; }
  .stage-ui > * { pointer-events: auto; }
  .top-left { top: 16px; left: 16px; display: flex; align-items: center; }
  .glass { display: inline-flex; align-items: center; gap: 6px; padding: 5px 9px; border: 1px solid var(--line-strong); border-radius: 2px; background: rgba(255, 255, 255, .92); color: var(--navy); font-family: var(--display); font-size: 9px; font-weight: 700; letter-spacing: .09em; text-transform: uppercase; }
  .glass .dot { display: inline-block; width: 6px; height: 6px; background: var(--navy); }
  .viewbar { top: 16px; right: 16px; display: flex; align-items: center; gap: 2px; padding: 2px; background: rgba(255, 255, 255, .93); border: 1px solid var(--line-strong); border-radius: 2px; }
  .viewbar .label { padding: 0 6px 0 7px; font-family: var(--display); font-size: 8.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--muted); }
  .vbtn { border: 1px solid transparent; border-radius: 1px; background: transparent; color: #46576B; padding: 5px 8px; font-family: var(--display); font-size: 9.5px; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; cursor: pointer; }
  .vbtn:hover { color: var(--navy); background: #EDF1F5; }
  .vbtn.active { background: var(--navy); color: #fff; }
  .vbtn:focus-visible { outline: 2px solid var(--navy); outline-offset: 2px; }
  #hud { left: 16px; bottom: 14px; display: flex; gap: 5px; align-items: center; }
  .hint { display: inline-flex; align-items: center; padding: 5px 8px; border: 1px solid var(--line); border-radius: 2px; background: rgba(255, 255, 255, .88); color: #566679; font-family: var(--display); font-size: 8.5px; font-weight: 600; letter-spacing: .07em; text-transform: uppercase; }
  .stage-mark { right: 16px; bottom: 14px; display: inline-flex; align-items: center; gap: 7px; padding: 5px 8px; border: 1px solid rgba(188, 196, 204, .8); border-radius: 2px; background: rgba(255, 255, 255, .6); color: var(--navy); font-family: var(--display); font-size: 8.5px; font-weight: 700; letter-spacing: .13em; text-transform: uppercase; opacity: .8; }
  .stage-mark .sep { color: var(--silver); }
  #err { position: absolute; inset: 0; z-index: 5; display: none; align-items: center; justify-content: center; padding: 30px; text-align: center; color: #8E1F1F; font-size: 14px; background: rgba(255, 255, 255, .9); }
  @media (max-width: 840px) {
    #app { flex-direction: column-reverse; }
    #side { width: auto; flex: 0 0 auto; max-height: 52%; border-right: 0; border-top: 1px solid var(--line); }
    .masthead { padding: 12px 16px 10px; }
    .wordmark { width: 150px; }
    .side-body { padding: 14px 14px 18px; }
    h1 { font-size: 25px; }
    #stage { min-height: 46vh; }
    .stage-mark { display: none; }
    .viewbar .label { display: none; }
  }
</style>
</head>
<body>
<div id="app">
  <aside id="side">
    <header class="masthead">
      __WORDMARK_SVG__
      <div class="masthead-sub"><span>Open hardware</span><span>KiCad 8</span><span>CERN-OHL-S-2.0</span></div>
    </header>
    <div class="side-body">
      <div class="kicker">CRSF / ELRS</div>
      <h1>Receiver <span>Bay</span></h1>
      <p class="lead">One straight <strong>1&times;4 &middot; 2.54 mm</strong> through-hole male header with pad-aligned overlays for five CRSF/ELRS receivers. Solo a body, check the KiCad reference board, or inspect the header-only hard keepout. Receiver boards clear the carrier by 1.5&ndash;1.65 mm, so parts up to 1.4 mm high fit underneath.</p>
      <div class="spec-grid">
        <div><span class="spec-k">Header</span><span class="spec-v">1&times;4 &middot; 2.54 mm</span></div>
        <div><span class="spec-k">Hard keepout</span><span class="spec-v">11.40 &times; 3.80 mm</span></div>
        <div><span class="spec-k">Soft overhang</span><span class="spec-v">19.69 &times; 24.97 mm</span></div>
      </div>
      <div class="toolbar"><button class="btn primary" id="all">Show all</button><button class="btn" id="none">Hide all</button><button class="btn" id="reset">Reset view</button></div>
      <div class="section">Reference board <span class="count">optional</span></div>
      <div class="rx ref" id="ref_card">
        <input type="checkbox" id="cb_reference_board">
        <label for="cb_reference_board">
          <div class="name">KiCad reference board <span class="tag silver">footprint</span></div>
          <div class="meta">42 &times; 50 mm demo PCB &middot; 4 M3 holes &middot; J8 PTH lands &middot; white composite overhang + header silk &middot; cyan header-only hard courtyard</div>
          <div class="meta">Switch on to check the dock against the reference placement.</div>
        </label>
      </div>
      <div class="section">Dock models <span class="count" id="count">6 / 6 visible</span></div>
      <div id="list"></div>
      <div class="note">The cyan F.CrtYd is the header-only hard keepout. The white receiver overhang is the exact union of the five docked PCB outlines (soft): passives up to 1.4 mm high may sit under a receiver. Header, reference board and receiver bodies are separate named nodes in the GLBs. Dimensions are manufacturer outlines; TBS Nano thickness is nominal (not published).</div>
    </div>
  </aside>
  <main id="stage">
    <canvas id="canvas"></canvas>
    <div class="stage-ui top-left"><div class="glass"><span class="dot"></span><span id="countGlass">6 / 6 nodes visible</span></div></div>
    <div class="stage-ui viewbar" role="group" aria-label="Camera view">
      <span class="label">View</span>
      <button class="vbtn active" data-view="iso">3/4</button>
      <button class="vbtn" data-view="top">Top</button>
      <button class="vbtn" data-view="pin">Pin edge</button>
      <button class="vbtn" data-view="side">Side</button>
    </div>
    <div class="stage-ui" id="hud"><span class="hint">Drag to orbit</span><span class="hint">Scroll to zoom</span></div>
    <div class="stage-ui stage-mark">FortneyMFG <span class="sep">/</span> Open hardware</div>
    <div id="err"></div>
  </main>
</div>
<script>
const GLB_B64 = "__GLB_B64__";
const CATALOG = __CATALOG__;
const SLUGS = __SLUGS__;
const HEADER_SLUG = __HEADER_SLUG__;
const REFERENCE_BOARD_B64 = "__REF_BOARD_B64__";

function b64ToArrayBuffer(b64) {
  const bin = atob(b64); const len = bin.length; const bytes = new Uint8Array(len);
  for (let i = 0; i < len; i++) bytes[i] = bin.charCodeAt(i);
  return bytes.buffer;
}
function parseGLB(buf) {
  const dv = new DataView(buf); const magic = dv.getUint32(0, true);
  if (magic !== 0x46546c67) throw new Error("not a GLB");
  let off = 12; let json = null, bin = null;
  while (off < dv.byteLength) {
    const len = dv.getUint32(off, true); const type = dv.getUint32(off + 4, true); off += 8;
    if (type === 0x4e4f534a) json = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, off, len)));
    else if (type === 0x004e4942) bin = buf.slice(off, off + len);
    off += len;
  }
  return { json, bin };
}
const _parsed = parseGLB(b64ToArrayBuffer(GLB_B64));
const gltf = _parsed.json; gltf.bin = _parsed.bin;
const partMap = new Map();  // slug -> [{pos, norm, mat, offset:[x,y,z]}]

function collectPartsInto(g, nodeIdx, acc, out) {
  const node = g.nodes[nodeIdx];
  const t = node.translation || [0, 0, 0];
  const off = [acc[0] + t[0], acc[1] + t[1], acc[2] + t[2]];
  if (node.mesh !== undefined) {
    for (const prim of g.meshes[node.mesh].primitives) {
      const pa = g.accessors[prim.attributes.POSITION]; const na = g.accessors[prim.attributes.NORMAL];
      const pbv = g.bufferViews[pa.bufferView]; const nbv = g.bufferViews[na.bufferView];
      const po = (pbv.byteOffset || 0) + (pa.byteOffset || 0); const no = (nbv.byteOffset || 0) + (na.byteOffset || 0);
      const pos = new Float32Array(g.bin.slice(po, po + pa.count * 12));
      const norm = new Float32Array(g.bin.slice(no, no + na.count * 12));
      const mat = g.materials[prim.material] || { pbrMetallicRoughness: { baseColorFactor: [0.8, 0.8, 0.8, 1] } };
      out.push({ pos, norm, color: mat.pbrMetallicRoughness.baseColorFactor, metal: mat.pbrMetallicRoughness.metallicFactor ?? 0.2, rough: mat.pbrMetallicRoughness.roughnessFactor ?? 0.6, offset: off, count: pa.count });
    }
  }
  for (const ch of node.children || []) collectPartsInto(g, ch, off, out);
}

const rootNodes = (gltf.scenes[gltf.scene] || gltf.scenes[0]).nodes;
for (const r of rootNodes) for (const c of gltf.nodes[r].children || []) {
  const node = gltf.nodes[c]; const parts = [];
  collectPartsInto(gltf, c, [0, 0, 0], parts);
  partMap.set(node.name, parts);
}

// Optional KiCad reference board (demo PCB + footprint pads + courtyard), embedded as a
// second GLB in the same docked coordinate frame.
const _refParsed = parseGLB(b64ToArrayBuffer(REFERENCE_BOARD_B64));
const refGltf = _refParsed.json; refGltf.bin = _refParsed.bin;
const refParts = [];
for (const r of (refGltf.scenes[refGltf.scene] || refGltf.scenes[0]).nodes) {
  for (const c of refGltf.nodes[r].children || []) collectPartsInto(refGltf, c, [0, 0, 0], refParts);
}

// ---------------------------------------------------------------- UI
const list = document.getElementById("list");
const visible = {};
const countEl = document.getElementById("count");
const countGlass = document.getElementById("countGlass");
const refCard = document.getElementById("ref_card");

function updateCount() {
  const on = SLUGS.filter((s) => visible[s]).length;
  countEl.textContent = `${on} / ${SLUGS.length} visible`;
  countGlass.textContent = `${on} / ${SLUGS.length} nodes visible`;
}
function syncRows() {
  for (const slug of SLUGS) {
    const cb = document.getElementById("cb_" + slug);
    const row = cb ? cb.closest(".rx") : null;
    if (cb) cb.checked = !!visible[slug];
    if (row) { row.classList.toggle("on", !!visible[slug]); row.classList.toggle("off", !visible[slug]); }
  }
}
function applyVisibility() { syncRows(); updateCount(); draw(); }
function setOne(slug, on) {
  visible[slug] = !!on;
  const cb = document.getElementById("cb_" + slug);
  const row = cb ? cb.closest(".rx") : null;
  if (cb) cb.checked = !!visible[slug];
  if (row) { row.classList.toggle("on", !!on); row.classList.toggle("off", !on); }
  updateCount(); draw();
}
function solo(slug) {
  for (const s of SLUGS) visible[s] = (s === slug) || (slug !== HEADER_SLUG && s === HEADER_SLUG);
  applyVisibility();
}

function makeRow(slug) {
  const isHeader = slug === HEADER_SLUG;
  const cat = isHeader ? CATALOG.header : CATALOG.receivers[slug];
  const d = isHeader ? null : cat.dock;
  const meta = isHeader
    ? `${cat.pins} pins &middot; ${cat.pitch_mm} mm pitch &middot; ${cat.width} &times; ${cat.length} mm insulator &middot; ${cat.thickness} mm above PCB`
    : `${cat.manufacturer} &middot; ${cat.width} &times; ${cat.length} &times; ${cat.thickness} mm &middot; ${cat.antennas} antenna${cat.antennas > 1 ? "s" : ""}`;
  let tag = '<span class="tag navy">header</span>';
  let dockLine = "pin row y = 0 &middot; pin 1 at &minus;X &middot; 0.64 mm square posts";
  if (!isHeader) {
    if (cat.pad_holes) {
      tag = '<span class="tag cyan">through-hole</span>';
      dockLine = `lift ${d.lift.toFixed(2)} mm on black spacer &middot; pad centres aligned to pins 1&ndash;4 &middot; ${cat.pad_hole_mm.toFixed(1)} mm holes`;
    } else {
      tag = '<span class="tag gold">edge pads</span>';
      dockLine = `pads in front of pins &middot; away ${d.away_from_header_mm.toFixed(3)} mm &middot; lift ${d.lift.toFixed(2)} mm on black spacer`;
    }
  }
  const row = document.createElement("div"); row.className = "rx on";
  const cb = document.createElement("input"); cb.type = "checkbox"; cb.id = "cb_" + slug; cb.checked = true; cb.dataset.slug = slug;
  const lab = document.createElement("label"); lab.htmlFor = cb.id;
  lab.innerHTML = `<div class="name">${cat.name} ${tag}</div><div class="meta">${meta}</div><div class="meta">${cat.pads}</div><div class="dockline">${dockLine}</div><div class="slug">${slug}</div>`;
  cb.addEventListener("change", () => setOne(slug, cb.checked));
  const soloBtn = document.createElement("button"); soloBtn.type = "button"; soloBtn.className = "solo"; soloBtn.textContent = "Solo";
  soloBtn.title = isHeader ? "Show only the header" : "Show only this receiver + the header";
  soloBtn.addEventListener("click", (ev) => { ev.preventDefault(); ev.stopPropagation(); solo(slug); });
  row.appendChild(cb); row.appendChild(lab); row.appendChild(soloBtn); list.appendChild(row);
  visible[slug] = true;
}
SLUGS.forEach(makeRow);
updateCount();

document.getElementById("all").onclick = () => { for (const s of SLUGS) visible[s] = true; applyVisibility(); };
document.getElementById("none").onclick = () => { for (const s of SLUGS) visible[s] = false; applyVisibility(); };

// ---------------------------------------------------------------- WebGL
const canvas = document.getElementById("canvas");
const gl = canvas.getContext("webgl", { antialias: true, alpha: true, premultipliedAlpha: true });
function fail(msg) { const e = document.getElementById("err"); e.style.display = "flex"; e.textContent = msg; }
if (!gl) fail("WebGL is not available in this browser.");
const VS = `attribute vec3 aPos; attribute vec3 aNorm; uniform mat4 uViewProj; uniform vec3 uOffset; varying vec3 vNorm; varying vec3 vWorld;
void main() { vec3 wp = aPos + uOffset; vWorld = wp; vNorm = aNorm; gl_Position = uViewProj * vec4(wp, 1.0); }`;
const FS = `precision highp float; varying vec3 vNorm; varying vec3 vWorld; uniform vec3 uColor; uniform float uMetal; uniform float uRough;
void main() {
  vec3 n = normalize(vNorm); if (!gl_FrontFacing) n = -n;
  vec3 l1 = normalize(vec3(-0.45, 0.85, 0.55)); vec3 l2 = normalize(vec3(0.7, 0.25, 0.35));
  float d1 = max(dot(n, l1), 0.0); float d2 = max(dot(n, l2), 0.0);
  vec3 v = normalize(vec3(0.25, 0.55, 0.8));
  vec3 h = normalize(l1 + v); float spec = pow(max(dot(n, h), 0.0), mix(90.0, 14.0, uRough)) * mix(0.18, 0.65, uMetal);
  vec3 c = uColor * (0.34 + 0.62 * d1 + 0.24 * d2) + vec3(spec) * mix(0.5, 1.0, uMetal);
  c = pow(max(c, 0.0), vec3(0.4545));
  gl_FragColor = vec4(c, 1.0);
}`;
function shader(type, src) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s)); return s; }
let prog, loc = {};
if (gl) {
  prog = gl.createProgram(); gl.attachShader(prog, shader(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, shader(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) fail(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);
  loc = { aPos: gl.getAttribLocation(prog, "aPos"), aNorm: gl.getAttribLocation(prog, "aNorm"), uVP: gl.getUniformLocation(prog, "uViewProj"), uOff: gl.getUniformLocation(prog, "uOffset"), uColor: gl.getUniformLocation(prog, "uColor"), uMetal: gl.getUniformLocation(prog, "uMetal"), uRough: gl.getUniformLocation(prog, "uRough") };
}
for (const parts of [...partMap.values(), refParts]) for (const p of parts) {
  p.vboPos = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, p.vboPos); gl.bufferData(gl.ARRAY_BUFFER, p.pos, gl.STATIC_DRAW);
  p.vboNorm = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, p.vboNorm); gl.bufferData(gl.ARRAY_BUFFER, p.norm, gl.STATIC_DRAW);
}

// ---------------------------------------------------------------- matrices / camera
function mat4Perspective(fovy, aspect, near, far) { const f = 1 / Math.tan(fovy / 2), nf = 1 / (near - far); return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (far + near) * nf, -1, 0, 0, 2 * far * near * nf, 0]); }
function mat4LookAt(eye, target, up) {
  let zx = eye[0] - target[0], zy = eye[1] - target[1], zz = eye[2] - target[2]; let l = Math.hypot(zx, zy, zz); zx /= l; zy /= l; zz /= l;
  let xx = up[1] * zz - up[2] * zy, xy = up[2] * zx - up[0] * zz, xz = up[0] * zy - up[1] * zx; l = Math.hypot(xx, xy, xz); xx /= l; xy /= l; xz /= l;
  const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
  return new Float32Array([xx, yx, zx, 0, xy, yy, zy, 0, xz, yz, zz, 0, -(xx * eye[0] + xy * eye[1] + xz * eye[2]), -(yx * eye[0] + yy * eye[1] + yz * eye[2]), -(zx * eye[0] + zy * eye[1] + zz * eye[2]), 1]);
}
function mat4Mul(a, b) { const o = new Float32Array(16); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) o[c * 4 + r] = a[r] * b[c * 4] + a[4 + r] * b[c * 4 + 1] + a[8 + r] * b[c * 4 + 2] + a[12 + r] * b[c * 4 + 3]; return o; }

const CAM_DOCK = { target: [0, 0.0014, -0.0125], dist: 0.078 };
const CAM_BOARD = { target: [0, 0.0008, -0.0026], dist: 0.118 };
const VIEWS = {
  iso:  { theta: 0.42, phi: 0.58, zoom: 1.00 },
  top:  { theta: 0.00, phi: 1.34, zoom: 1.04 },
  pin:  { theta: 0.00, phi: 0.15, zoom: 1.00 },
  side: { theta: 1.57, phi: 0.26, zoom: 1.02 }
};
let activeView = "iso";
let theta = VIEWS.iso.theta, phi = VIEWS.iso.phi, dist = CAM_DOCK.dist;
const target = CAM_DOCK.target.slice();
let showReferenceBoard = false;

function fitFraming(keepAngles) {
  const v = VIEWS[activeView] || VIEWS.iso;
  const frame = showReferenceBoard ? CAM_BOARD : CAM_DOCK;
  if (!keepAngles) { theta = v.theta; phi = v.phi; }
  target[0] = frame.target[0]; target[1] = frame.target[1]; target[2] = frame.target[2];
  dist = frame.dist * v.zoom;
}
function markActiveView() {
  document.querySelectorAll(".vbtn").forEach((b) => b.classList.toggle("active", b.dataset.view === activeView));
}
function applyView(name) {
  activeView = Object.prototype.hasOwnProperty.call(VIEWS, name) ? name : "iso";
  fitFraming(false); markActiveView(); draw();
}
function cameraEye() { return [target[0] + dist * Math.sin(theta) * Math.cos(phi), target[1] + dist * Math.sin(phi), target[2] + dist * Math.cos(theta) * Math.cos(phi)]; }

let dragging = false, lastX = 0, lastY = 0;
canvas.addEventListener("pointerdown", (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.classList.add("dragging"); canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", (e) => { if (!dragging) return; theta -= (e.clientX - lastX) * 0.008; phi = Math.max(0.06, Math.min(1.42, phi + (e.clientY - lastY) * 0.008)); lastX = e.clientX; lastY = e.clientY; draw(); });
canvas.addEventListener("pointerup", () => { dragging = false; canvas.classList.remove("dragging"); });
canvas.addEventListener("pointercancel", () => { dragging = false; canvas.classList.remove("dragging"); });
canvas.addEventListener("wheel", (e) => { e.preventDefault(); dist = Math.max(0.032, Math.min(0.24, dist * Math.exp(e.deltaY * 0.001))); draw(); }, { passive: false });

document.getElementById("cb_reference_board").addEventListener("change", (e) => {
  showReferenceBoard = e.target.checked;
  refCard.classList.toggle("on", showReferenceBoard);
  fitFraming(true); draw();
});
document.getElementById("reset").onclick = () => applyView("iso");
document.querySelectorAll(".vbtn").forEach((b) => b.addEventListener("click", () => applyView(b.dataset.view)));

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2); const w = Math.max(1, Math.floor(canvas.clientWidth * dpr)), h = Math.max(1, Math.floor(canvas.clientHeight * dpr));
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  return [w, h];
}
function draw() {
  if (!gl) return;
  const [w, h] = resize(); gl.viewport(0, 0, w, h);
  gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
  const proj = mat4Perspective(32 * Math.PI / 180, w / h, 0.002, 1.0);
  const view = mat4LookAt(cameraEye(), target, [0, 1, 0]);
  const vp = mat4Mul(proj, view);
  gl.uniformMatrix4fv(loc.uVP, false, vp);
  const drawParts = (parts) => {
    for (const p of parts) {
      gl.uniform3f(loc.uOff, p.offset[0], p.offset[1], p.offset[2]);
      gl.uniform3f(loc.uColor, p.color[0], p.color[1], p.color[2]);
      gl.uniform1f(loc.uMetal, p.metal); gl.uniform1f(loc.uRough, p.rough);
      gl.bindBuffer(gl.ARRAY_BUFFER, p.vboPos); gl.enableVertexAttribArray(loc.aPos); gl.vertexAttribPointer(loc.aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, p.vboNorm); gl.enableVertexAttribArray(loc.aNorm); gl.vertexAttribPointer(loc.aNorm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, p.count);
    }
  };
  if (showReferenceBoard) drawParts(refParts);
  for (const slug of SLUGS) {
    if (!visible[slug]) continue;
    const parts = partMap.get(slug); if (!parts) continue;
    drawParts(parts);
  }
}
window.addEventListener("resize", draw);
draw();
</script>
</body>
</html>
"""


def main():
    with open(GLB, "rb") as f:
        glb_b64 = base64.b64encode(f.read()).decode("ascii")
    with open(REF_GLB, "rb") as f:
        ref_b64 = base64.b64encode(f.read()).decode("ascii")
    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)
    with open(WORDMARK, encoding="utf-8") as f:
        wordmark = f.read().strip()
    wordmark = wordmark.replace("<svg ", '<svg class="wordmark" ', 1)
    with open(FAVICON, "rb") as f:
        favicon_b64 = base64.b64encode(f.read()).decode("ascii")
    header_slug = catalog["header"]["slug"]
    slugs = [header_slug] + list(catalog["receivers"].keys())
    html = (
        HTML.replace("__GLB_B64__", glb_b64)
        .replace("__REF_BOARD_B64__", ref_b64)
        .replace("__CATALOG__", json.dumps(catalog))
        .replace("__SLUGS__", json.dumps(slugs))
        .replace("__HEADER_SLUG__", json.dumps(header_slug))
        .replace("__WORDMARK_SVG__", wordmark)
        .replace("__FAVICON__", favicon_b64)
    )
    for out in (OUT, DOCS_INDEX):
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
        print("wrote", os.path.relpath(out, ROOT), f"({len(html) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
