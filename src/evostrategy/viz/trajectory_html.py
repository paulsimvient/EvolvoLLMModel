"""Minimal HTML visualization from actual recorded episode trajectories."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def render_episode_html(record: dict[str, Any], out_path: Path | str) -> Path:
    """Render a simple Canvas 2D replay from recorded obs/actions (actual data only)."""
    out_path = Path(out_path)
    obs = record.get("observations") or []
    actions = record.get("actions") or []
    meta = {
        "seed": record.get("seed"),
        "steps": record.get("steps"),
        "sum_reward": record.get("sum_reward"),
        "strategy_sha256": record.get("strategy_sha256"),
        "observations_sha256": record.get("observations_sha256"),
        "actions_sha256": record.get("actions_sha256"),
        "env_name": record.get("env_name"),
    }
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>EvoStrategy trajectory</title>
<style>
  :root {{ --bg:#1a1f1c; --fg:#e6efe8; --accent:#6fbf8a; --muted:#8a9a8e; }}
  body {{ margin:0; font-family: "IBM Plex Sans", "Segoe UI", sans-serif; background:var(--bg); color:var(--fg); }}
  header {{ padding:1rem 1.25rem; border-bottom:1px solid #2c3530; }}
  h1 {{ margin:0; font-size:1.1rem; font-weight:600; letter-spacing:.02em; }}
  .meta {{ color:var(--muted); font-size:.8rem; margin-top:.35rem; word-break:break-all; }}
  main {{ display:grid; grid-template-columns: 1fr 300px; gap:1rem; padding:1rem; }}
  canvas {{ width:100%; max-width:720px; background: linear-gradient(160deg,#243028,#1a221c); border:1px solid #314038; }}
  aside {{ font-size:.85rem; color:var(--muted); }}
  button {{ background:var(--accent); color:#102016; border:0; padding:.45rem .8rem; font-weight:600; cursor:pointer; }}
  code {{ color:#b7d7c0; }}
  input[type=range] {{ width: 280px; vertical-align: middle; }}
  .controls {{ margin-top:.75rem; display:flex; gap:.5rem; align-items:center; flex-wrap:wrap; }}
  .legend {{ margin-top: .75rem; display:grid; gap:.3rem; }}
  .legend-item {{ display:flex; gap:.45rem; align-items:center; color:#c9d7ce; }}
  .swatch {{ width:.75rem; height:.75rem; border-radius:50%; display:inline-block; }}
</style>
</head>
<body>
<header>
  <h1>EvoStrategy — recorded trajectory</h1>
  <div class="meta">env={meta['env_name']} seed={meta['seed']} steps={meta['steps']} sum_reward={meta['sum_reward']}</div>
  <div class="meta">strategy={meta['strategy_sha256']}</div>
</header>
<main>
  <section>
    <canvas id="c" width="640" height="480"></canvas>
    <div class="controls">
      <button id="play">Play</button>
      <button id="pause">Pause</button>
      <label for="frameSlider">Frame</label>
      <input id="frameSlider" type="range" min="0" max="0" step="1" value="0"/>
      <span id="frame">0</span>
    </div>
  </section>
  <aside>
    <p>Visualization of <strong>actual</strong> recorded observations/actions. Positions use the first two obs features per agent as a 2D proxy (abstract benchmark only).</p>
    <p>obs sha: <code>{meta['observations_sha256']}</code></p>
    <p>act sha: <code>{meta['actions_sha256']}</code></p>
    <div id="legend" class="legend"></div>
  </aside>
</main>
<script>
const OBS = {json.dumps(obs)};
const ACT = {json.dumps(actions)};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
const slider = document.getElementById('frameSlider');
const frameLabel = document.getElementById('frame');
const legend = document.getElementById('legend');
const maxFrame = Math.max(OBS.length - 1, 0);
slider.max = String(maxFrame);
let i = 0;
let timer = null;
const colors = ['#6fbf8a','#c4a35a','#7aa2c4','#c47a8a','#a07ac4','#6fd0bf','#d19be0'];

const names = Array.from(new Set(OBS.flatMap(f => Object.keys(f || {{}}))));
const colorByName = Object.fromEntries(names.map((n, idx) => [n, colors[idx % colors.length]]));
legend.innerHTML = names.map(n =>
  `<div class="legend-item"><span class="swatch" style="background:${{colorByName[n]}}"></span>${{n}}</div>`
).join('');

function dataRange() {{
  let minX = Infinity, maxX = -Infinity, minY = Infinity, maxY = -Infinity;
  for (const frame of OBS) {{
    for (const vec of Object.values(frame || {{}})) {{
      const x = Number(vec?.[0]) || 0;
      const y = Number(vec?.[1]) || 0;
      minX = Math.min(minX, x); maxX = Math.max(maxX, x);
      minY = Math.min(minY, y); maxY = Math.max(maxY, y);
    }}
  }}
  if (!isFinite(minX)) return {{minX:-1,maxX:1,minY:-1,maxY:1}};
  if (minX === maxX) {{ minX -= 1; maxX += 1; }}
  if (minY === maxY) {{ minY -= 1; maxY += 1; }}
  return {{minX,maxX,minY,maxY}};
}}
const RANGE = dataRange();

function toCanvas(x, y) {{
  const pad = 50;
  const w = canvas.width - pad * 2;
  const h = canvas.height - pad * 2;
  const nx = (x - RANGE.minX) / (RANGE.maxX - RANGE.minX);
  const ny = (y - RANGE.minY) / (RANGE.maxY - RANGE.minY);
  return {{
    x: pad + nx * w,
    y: canvas.height - (pad + ny * h),
  }};
}}

function draw(frame) {{
  ctx.clearRect(0,0,canvas.width,canvas.height);
  // axes
  ctx.strokeStyle = '#304036';
  ctx.lineWidth = 1;
  ctx.strokeRect(40, 40, canvas.width - 80, canvas.height - 80);

  const agents = OBS[frame] || {{}};
  // trails
  for (const name of names) {{
    ctx.strokeStyle = colorByName[name] + '88';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    let started = false;
    for (let f = 0; f <= frame; f++) {{
      const vec = OBS[f]?.[name];
      if (!vec) continue;
      const p = toCanvas(Number(vec[0]) || 0, Number(vec[1]) || 0);
      if (!started) {{ ctx.moveTo(p.x, p.y); started = true; }}
      else ctx.lineTo(p.x, p.y);
    }}
    if (started) ctx.stroke();
  }}

  // current points + de-overlapped labels
  let idx = 0;
  for (const [name, vec] of Object.entries(agents)) {{
    const p = toCanvas(Number(vec[0]) || 0, Number(vec[1]) || 0);
    ctx.fillStyle = colorByName[name] || colors[idx % colors.length];
    ctx.beginPath(); ctx.arc(p.x,p.y,7,0,Math.PI*2); ctx.fill();
    const angle = (idx / Math.max(Object.keys(agents).length, 1)) * Math.PI * 2;
    const lx = p.x + Math.cos(angle) * 24;
    const ly = p.y + Math.sin(angle) * 24;
    ctx.strokeStyle = '#90a89a';
    ctx.beginPath(); ctx.moveTo(p.x, p.y); ctx.lineTo(lx, ly); ctx.stroke();
    ctx.fillStyle = '#e6efe8';
    ctx.font = '12px sans-serif';
    ctx.fillText(name, lx + 4, ly + 4);
    idx++;
  }}
  frameLabel.textContent = frame + ' / ' + maxFrame;
  slider.value = String(frame);
}}
draw(0);
document.getElementById('play').onclick = () => {{
  if (timer) clearInterval(timer);
  timer = setInterval(() => {{
    draw(i);
    i++;
    if (i > maxFrame) {{
      clearInterval(timer);
      timer = null;
      i = maxFrame;
    }}
  }}, 120);
}};
document.getElementById('pause').onclick = () => {{
  if (timer) clearInterval(timer);
  timer = null;
}};
slider.oninput = (e) => {{
  i = Number(e.target.value || 0);
  draw(i);
}};
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html)
    return out_path
