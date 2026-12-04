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
  main {{ display:grid; grid-template-columns: 1fr 280px; gap:1rem; padding:1rem; }}
  canvas {{ width:100%; max-width:720px; background: linear-gradient(160deg,#243028,#1a221c); border:1px solid #314038; }}
  aside {{ font-size:.85rem; color:var(--muted); }}
  button {{ background:var(--accent); color:#102016; border:0; padding:.45rem .8rem; font-weight:600; cursor:pointer; }}
  code {{ color:#b7d7c0; }}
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
    <div style="margin-top:.75rem"><button id="play">Play</button> <span id="frame">0</span></div>
  </section>
  <aside>
    <p>Visualization of <strong>actual</strong> recorded observations/actions. Positions use the first two obs features per agent as a 2D proxy (abstract benchmark only).</p>
    <p>obs sha: <code>{meta['observations_sha256']}</code></p>
    <p>act sha: <code>{meta['actions_sha256']}</code></p>
  </aside>
</main>
<script>
const OBS = {json.dumps(obs)};
const ACT = {json.dumps(actions)};
const canvas = document.getElementById('c');
const ctx = canvas.getContext('2d');
let i = 0;
function draw(frame) {{
  ctx.clearRect(0,0,canvas.width,canvas.height);
  const agents = OBS[frame] || {{}};
  const colors = ['#6fbf8a','#c4a35a','#7aa2c4','#c47a8a','#a07ac4'];
  let ci = 0;
  for (const [name, vec] of Object.entries(agents)) {{
    const x = 320 + (Number(vec[0])||0) * 80;
    const y = 240 + (Number(vec[1])||0) * 80;
    ctx.fillStyle = colors[ci++ % colors.length];
    ctx.beginPath(); ctx.arc(x,y,10,0,Math.PI*2); ctx.fill();
    ctx.fillStyle = '#e6efe8'; ctx.font = '12px sans-serif'; ctx.fillText(name, x+12, y+4);
  }}
  document.getElementById('frame').textContent = frame + ' / ' + Math.max(OBS.length-1,0);
}}
draw(0);
document.getElementById('play').onclick = () => {{
  i = 0;
  const t = setInterval(() => {{
    draw(i);
    i++;
    if (i >= OBS.length) clearInterval(t);
  }}, 120);
}};
</script>
</body>
</html>
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html)
    return out_path
