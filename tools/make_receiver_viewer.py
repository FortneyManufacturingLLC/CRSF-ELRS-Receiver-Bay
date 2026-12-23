# SPDX-License-Identifier: GPL-3.0-only
# Copyright (c) 2026 Fortney Manufacturing LLC
"""Build a self-contained WebGL viewer for the receiver-bay GLB.

The generated HTML embeds ``models/receiver-bodies.glb`` as base64 and needs no
network access or external library.  Each receiver body is a named top-level node;
the checkboxes hide/show those nodes so the docked bodies can be inspected one at a
time (or all together for the union envelope check).

Usage::

    python tools/make_receiver_viewer.py
"""
from __future__ import annotations

import base64
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GLB = os.path.join(ROOT, "models", "receiver-bodies.glb")
CATALOG = os.path.join(ROOT, "models", "receiver_catalog.json")
OUT = os.path.join(ROOT, "exports", "receiver-bay-viewer.html")

HTML = r"""<!doctype html>
<!-- SPDX-License-Identifier: GPL-3.0-only (viewer code) / CERN-OHL-S-2.0 (embedded receiver models) -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>CRSF / ELRS receiver bay - body overlay</title>
<style>
  :root { color-scheme: light; }
  * { box-sizing: border-box; }
  html, body { margin: 0; height: 100%; font-family: "Segoe UI", system-ui, sans-serif; background: #eef0f3; color: #1c2230; }
  #app { display: flex; height: 100%; }
  #side { width: 320px; flex: 0 0 320px; padding: 20px 18px; overflow: auto; background: #fbfcfd; border-right: 1px solid #d8dde5; }
  #stage { position: relative; flex: 1 1 auto; min-width: 0; }
  canvas { display: block; width: 100%; height: 100%; touch-action: none; cursor: grab; }
  canvas.dragging { cursor: grabbing; }
  h1 { font-size: 18px; line-height: 1.25; margin: 0 0 6px; }
  p.lead { margin: 0 0 16px; font-size: 12.5px; line-height: 1.45; color: #5b6575; }
  .toolbar { display: flex; gap: 8px; margin: 0 0 14px; }
  button { border: 1px solid #c8d0db; background: #fff; color: #243047; border-radius: 7px; padding: 6px 10px; font-size: 12px; cursor: pointer; }
  button:hover { background: #f0f4f9; }
  .rx { display: flex; gap: 10px; align-items: flex-start; padding: 9px 10px; margin-bottom: 8px; border: 1px solid #dce2ea; border-radius: 9px; background: #fff; }
  .rx input { margin-top: 3px; accent-color: #1b6fd6; width: 16px; height: 16px; }
  .rx label { flex: 1; cursor: pointer; }
  .rx .name { font-size: 13px; font-weight: 600; line-height: 1.25; }
  .rx .meta { font-size: 11.5px; line-height: 1.45; color: #667085; margin-top: 2px; }
  .rx .slug { font-family: Consolas, ui-monospace, monospace; font-size: 10.5px; color: #8a94a3; margin-top: 2px; word-break: break-all; }
  .note { font-size: 11.5px; color: #667085; line-height: 1.5; margin-top: 16px; padding-top: 12px; border-top: 1px solid #dce2ea; }
  #hud { position: absolute; left: 16px; bottom: 14px; font-size: 12px; color: #4d5868; background: rgba(255,255,255,.82); padding: 6px 10px; border-radius: 7px; pointer-events: none; }
  #err { position: absolute; inset: 0; display: none; align-items: center; justify-content: center; padding: 30px; text-align: center; color: #a32929; font-size: 14px; }
  @media (max-width: 760px) { #app { flex-direction: column-reverse; } #side { width: auto; flex: 0 0 auto; max-height: 48%; border-right: 0; border-top: 1px solid #d8dde5; } }
</style>
</head>
<body>
<div id="app">
  <aside id="side">
    <h1>CRSF / ELRS receiver bay</h1>
    <p class="lead">All five receiver bodies are docked with their CRSF pad edges on the same line. Toggle them to inspect one body or the union envelope.</p>
    <div class="toolbar"><button id="all">Show all</button><button id="none">Hide all</button><button id="reset">Reset view</button></div>
    <div id="list"></div>
    <div class="note">Receiver bodies are separate named nodes in the GLB (<code>tbs_crossfire_nano_rx</code>, ...), so the same checkboxes work in any glTF viewer that exposes the node tree. Dimensions are manufacturer outlines; TBS Nano thickness is nominal (not published).</div>
  </aside>
  <main id="stage"><canvas id="canvas"></canvas><div id="hud">Drag: orbit &middot; Wheel: zoom</div><div id="err"></div></main>
</div>
<script>
const GLB_B64 = "__GLB_B64__";
const CATALOG = __CATALOG__;
const SLUGS = __SLUGS__;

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
const nodeChildren = (n) => gltf.nodes[n].children || [];
const rootNodes = (gltf.scenes[gltf.scene] || gltf.scenes[0]).nodes;
const topNodes = [];
for (const r of rootNodes) for (const c of nodeChildren(r)) topNodes.push(c);

function collectPartsInto(nodeIdx, acc, out) {
  const node = gltf.nodes[nodeIdx];
  const t = node.translation || [0, 0, 0];
  const off = [acc[0] + t[0], acc[1] + t[1], acc[2] + t[2]];
  if (node.mesh !== undefined) {
    for (const prim of gltf.meshes[node.mesh].primitives) {
      const pa = gltf.accessors[prim.attributes.POSITION]; const na = gltf.accessors[prim.attributes.NORMAL];
      const pbv = gltf.bufferViews[pa.bufferView]; const nbv = gltf.bufferViews[na.bufferView];
      const po = (pbv.byteOffset || 0) + (pa.byteOffset || 0); const no = (nbv.byteOffset || 0) + (na.byteOffset || 0);
      const pos = new Float32Array(gltf.bin.slice(po, po + pa.count * 12));
      const norm = new Float32Array(gltf.bin.slice(no, no + na.count * 12));
      const mat = gltf.materials[prim.material] || { pbrMetallicRoughness: { baseColorFactor: [0.8, 0.8, 0.8, 1] } };
      out.push({ pos, norm, color: mat.pbrMetallicRoughness.baseColorFactor, metal: mat.pbrMetallicRoughness.metallicFactor ?? 0.2, rough: mat.pbrMetallicRoughness.roughnessFactor ?? 0.6, offset: off, count: pa.count });
    }
  }
  for (const ch of nodeChildren(nodeIdx)) collectPartsInto(ch, off, out);
}

for (const ni of topNodes) {
  const node = gltf.nodes[ni]; const parts = [];
  collectPartsInto(ni, [0, 0, 0], parts);
  partMap.set(node.name, parts);
}

// ---------------------------------------------------------------- UI
const list = document.getElementById("list");
const visible = {};
function makeRow(slug, idx) {
  const cat = CATALOG.receivers[slug];
  const row = document.createElement("div"); row.className = "rx";
  const cb = document.createElement("input"); cb.type = "checkbox"; cb.id = "cb_" + slug; cb.checked = true; cb.dataset.slug = slug;
  const lab = document.createElement("label"); lab.htmlFor = cb.id;
  lab.innerHTML = `<div class="name">${cat.name}</div><div class="meta">${cat.width} &times; ${cat.length} &times; ${cat.thickness} mm &middot; ${cat.antennas} antenna${cat.antennas > 1 ? "s" : ""}</div><div class="meta">${cat.pads}</div><div class="slug">${slug}</div>`;
  cb.addEventListener("change", () => { visible[slug] = cb.checked; draw(); });
  row.appendChild(cb); row.appendChild(lab); list.appendChild(row);
  visible[slug] = true;
}
SLUGS.forEach(makeRow);
document.getElementById("all").onclick = () => { for (const s of SLUGS) { visible[s] = true; document.getElementById("cb_" + s).checked = true; } draw(); };
document.getElementById("none").onclick = () => { for (const s of SLUGS) { visible[s] = false; document.getElementById("cb_" + s).checked = false; } draw(); };

// ---------------------------------------------------------------- WebGL
const canvas = document.getElementById("canvas");
const gl = canvas.getContext("webgl", { antialias: true, alpha: false });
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
for (const parts of partMap.values()) for (const p of parts) {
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
const target = [0, 0.0014, -0.0125];
let theta = 0.42, phi = 0.58, dist = 0.078;
function cameraEye() { return [target[0] + dist * Math.sin(theta) * Math.cos(phi), target[1] + dist * Math.sin(phi), target[2] + dist * Math.cos(theta) * Math.cos(phi)]; }
let dragging = false, lastX = 0, lastY = 0;
canvas.addEventListener("pointerdown", (e) => { dragging = true; lastX = e.clientX; lastY = e.clientY; canvas.classList.add("dragging"); canvas.setPointerCapture(e.pointerId); });
canvas.addEventListener("pointermove", (e) => { if (!dragging) return; theta -= (e.clientX - lastX) * 0.008; phi = Math.max(0.06, Math.min(1.52, phi + (e.clientY - lastY) * 0.008)); lastX = e.clientX; lastY = e.clientY; draw(); });
canvas.addEventListener("pointerup", (e) => { dragging = false; canvas.classList.remove("dragging"); });
canvas.addEventListener("wheel", (e) => { e.preventDefault(); dist = Math.max(0.032, Math.min(0.24, dist * Math.exp(e.deltaY * 0.001))); draw(); }, { passive: false });
document.getElementById("reset").onclick = () => { theta = 0.42; phi = 0.58; dist = 0.078; draw(); };

function resize() {
  const dpr = Math.min(window.devicePixelRatio || 1, 2); const w = Math.max(1, Math.floor(canvas.clientWidth * dpr)), h = Math.max(1, Math.floor(canvas.clientHeight * dpr));
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  return [w, h];
}
function draw() {
  if (!gl) return;
  const [w, h] = resize(); gl.viewport(0, 0, w, h);
  gl.clearColor(0.935, 0.945, 0.958, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.enable(gl.DEPTH_TEST); gl.enable(gl.CULL_FACE); gl.cullFace(gl.BACK);
  const proj = mat4Perspective(32 * Math.PI / 180, w / h, 0.002, 1.0);
  const view = mat4LookAt(cameraEye(), target, [0, 1, 0]);
  const vp = mat4Mul(proj, view);
  gl.uniformMatrix4fv(loc.uVP, false, vp);
  for (const slug of SLUGS) {
    if (!visible[slug]) continue;
    const parts = partMap.get(slug); if (!parts) continue;
    for (const p of parts) {
      gl.uniform3f(loc.uOff, p.offset[0], p.offset[1], p.offset[2]);
      gl.uniform3f(loc.uColor, p.color[0], p.color[1], p.color[2]);
      gl.uniform1f(loc.uMetal, p.metal); gl.uniform1f(loc.uRough, p.rough);
      gl.bindBuffer(gl.ARRAY_BUFFER, p.vboPos); gl.enableVertexAttribArray(loc.aPos); gl.vertexAttribPointer(loc.aPos, 3, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, p.vboNorm); gl.enableVertexAttribArray(loc.aNorm); gl.vertexAttribPointer(loc.aNorm, 3, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLES, 0, p.count);
    }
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
    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)
    slugs = list(catalog["receivers"].keys())
    html = (
        HTML.replace("__GLB_B64__", glb_b64)
        .replace("__CATALOG__", json.dumps(catalog))
        .replace("__SLUGS__", json.dumps(slugs))
    )
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print("wrote", os.path.relpath(OUT, ROOT), f"({len(html) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
