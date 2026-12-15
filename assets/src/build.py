"""Writes the HTML for hero.html, results.html, fig1.html, fig2.html, fig3.html from analysis/results.json.
Then: python render.py (stills) and python gif.py (GIFs). The Blender stills in stills/ come from analysis/render_demo.py."""
import json
import math
import pathlib

HERE = pathlib.Path(__file__).parent
R = json.loads((HERE.parent.parent / "analysis" / "results.json").read_text())
C, S, T = R["compare"], R["summary"], R["timing"]
LIM = C["limit_0.4"]
RIG_PEN, BAKE_PEN = C["rigid"]["penetration_mm"], LIM["penetration_mm"]
META = R["meta"]
HEAD = '<!doctype html><html><head><meta charset="utf-8"><link rel="stylesheet" href="common.css"><style>@@CSS@@</style></head><body>'


def page(name, css, body):
    (HERE / f"{name}.html").write_text(HEAD.replace("@@CSS@@", css) + body + "</body></html>", encoding="utf8")


def lines(vals, x0, x1, y0, y1, lo, hi, color, w=2.5):
    n = len(vals)
    pts = " ".join(f"{x0 + (x1 - x0) * i / (n - 1):.1f},{y1 - (y1 - y0) * (v - lo) / (hi - lo):.1f}" for i, v in enumerate(vals))
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linejoin="round"/>'


# ---- hero ----------------------------------------------------------------------------------------------------
page("hero", """.frame{width:1280px;height:640px;padding:60px 72px;display:grid;grid-template-columns:1.15fr 1fr;gap:48px;align-items:center}
h1{font:800 50px/1.06 Inter;letter-spacing:-.035em;margin:22px 0 20px}
h1 em{font-style:normal;background:linear-gradient(90deg,var(--sonnet),var(--fable));-webkit-background-clip:text;color:transparent}
p.sub{font:400 20px/1.45 Inter;color:var(--text-secondary);max-width:540px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:30px}.chip{font-size:14px;padding:9px 11px;gap:8px}.chip small{font-size:12px}
.stat{padding:18px 18px 22px;position:relative}
.stat img{width:100%;border-radius:10px;display:block;aspect-ratio:16/9;object-fit:cover;object-position:50% 40%}
.badge{position:absolute;bottom:20px;right:22px;font:600 12px 'JetBrains Mono';color:#0b0c0e;background:var(--haiku);padding:5px 9px;border-radius:6px}
.row{display:flex;justify-content:space-between;font:500 13px 'JetBrains Mono';color:var(--text-secondary);margin:14px 4px 5px}.row b{color:var(--text-primary);font-weight:500}
.bar{height:12px;border-radius:4px;margin:0 4px}
.note{font:400 13px/1.5 Inter;color:var(--text-tertiary);margin:12px 100px 0 4px}
""", f"""<div class="frame"><div>
<div class="eyebrow">springbake</div>
<h1>Rigid rope: <em>{RIG_PEN:.0f} mm</em> inside the ball.<br>Baked: {BAKE_PEN:.1f} mm.</h1>
<p class="sub">Bake spring, gravity, damping, joint-limit and sphere-collider motion into Blender bone keyframes, headless, in pure Python.</p>
<div class="chips"><span class="chip"><span class="dot" style="background:var(--sonnet)"></span>{T[0]['median_ms_per_bone_frame']:.2f} ms <small>per bone-frame</small></span>
<span class="chip"><span class="dot" style="background:var(--haiku)"></span>0 NaN <small>84 settings</small></span>
<span class="chip"><span class="dot" style="background:var(--fable)"></span>0 <small>limit violations</small></span></div></div>
<div class="card stat"><span class="badge">MEASURED</span><img src="stills/s0038.png">
<div class="row"><span>no bake: deepest point inside the ball</span><b>{RIG_PEN:.0f} mm</b></div><div class="bar" style="background:var(--text-tertiary);width:100%"></div>
<div class="row"><span>baked</span><b>{BAKE_PEN:.1f} mm</b></div><div class="bar" style="background:var(--sonnet);width:1%"></div>
<div class="note">Blender {META['blender']}, 8-bone rope, 144 frames, hand sweeping 0.5 m. Rendered with Cycles on CPU.</div></div></div>""")

# ---- results strip -------------------------------------------------------------------------------------------
cells = ""
for f in (10, 38, 49, 62):
    rp, bp = C["rigid"]["pen_series_mm"][f - 1], LIM["pen_series_mm"][f - 1]
    cells += (f'<div class="c"><img src="stills/s{f:04d}.png"><div class="cap"><span>frame {f}</span><span>no bake: <b>{rp:.0f} mm</b> in the ball'
              f' · baked: <b class="o">{bp:.1f} mm</b></span></div></div>')
page("results", """.frame{width:1280px;height:760px;padding:40px 56px}
h2{font:700 28px Inter;letter-spacing:-.02em;margin:10px 0 6px}.sub{color:var(--text-secondary);font:400 15px Inter;margin-bottom:20px}
.g{display:grid;grid-template-columns:1fr 1fr;gap:16px}.c{background:var(--surface-1);border:1px solid var(--line);border-radius:14px;overflow:hidden}
.c img{width:100%;display:block;aspect-ratio:2.2;object-fit:cover;object-position:50% 10%}
.cap{display:flex;justify-content:space-between;padding:10px 14px;font:500 13px 'JetBrains Mono';color:var(--text-secondary)}.cap b{color:var(--text-primary)}.cap b.o{color:var(--sonnet)}
""", f"""<div class="frame"><div class="eyebrow">FIG. 0 · SAME HAND, SAME BALL, SAME FRAMES</div><h2>Left rope: not baked. Right rope: baked with springbake.</h2>
<div class="sub">Blender {META['blender']}, Cycles on CPU, 960x540. Depth = deepest point of any bone inside the ball, read from the evaluated pose.</div><div class="g">{cells}</div></div>""")

# ---- fig1: bake time ----------------------------------------------------------------------------------------
rows = ""
mx = max(t["median_ms_per_bone_frame"] for t in T)
for t in T:
    sim, key = t["median_sim_ms_per_bone_frame"], t["median_key_ms_per_bone_frame"]
    other = t["median_ms_per_bone_frame"] - sim - key
    sc = 100 / (mx * 1.05)
    rows += (f'<div class="r"><span class="n">{t["chains"]} chain{"s" if t["chains"] > 1 else ""} · {t["bone_frames"]:,}</span><div class="t">'
             f'<div class="seg" style="width:{sim * sc:.1f}%;background:var(--sonnet)"></div><div class="seg" style="width:{key * sc:.1f}%;background:var(--opus)"></div>'
             f'<div class="seg" style="width:{other * sc:.1f}%;background:var(--haiku)"></div></div><b>{t["median_ms_per_bone_frame"]:.3f} ms</b><span class="n">{t["median_total_s"]:.1f} s</span></div>')
page("fig1", """.frame{width:1280px;height:460px;padding:44px 56px}
h2{font:700 30px Inter;letter-spacing:-.02em;margin:10px 0 6px}.sub{color:var(--text-secondary);font:400 16px Inter;margin-bottom:24px}
.r{display:grid;grid-template-columns:190px 1fr 90px 60px;gap:14px;align-items:center;margin:15px 0;font:500 15px 'JetBrains Mono'}
.t{height:26px;background:var(--surface-2);border-radius:6px;display:flex;overflow:hidden}.seg{height:100%}.n{color:var(--text-secondary)}b{font-weight:600}
.leg{margin-top:22px;font:400 14px 'JetBrains Mono';color:var(--text-tertiary)}.leg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin:0 6px 0 14px}
""", f"""<div class="frame"><div class="eyebrow">FIG. 1 · BAKE TIME PER BONE-FRAME</div><h2>{T[0]['median_ms_per_bone_frame']:.2f} to {T[-1]['median_ms_per_bone_frame']:.2f} ms per bone per frame, flat as the rig grows</h2>
<div class="sub">8-bone ropes, 144 frames, 4 sub-steps, one sphere collider. Median of 3 runs. Left label: chains · bone-frames. Right: total seconds.</div>{rows}
<div class="leg"><i style="background:var(--sonnet)"></i>solver (pure Python)<i style="background:var(--opus)"></i>keyframe insert<i style="background:var(--haiku)"></i>reading the parent + overhead
· Blender {META['blender']}, CPU, {META['date']}</div></div>""")

# ---- fig2: sweep heatmap ------------------------------------------------------------------------------------
def heat(speed):
    cs = {(c["stiffness"], c["damping"]): c for c in R["sweep"]["cells"] if c["speed"] == speed}
    st, dp = R["sweep"]["stiffness"], R["sweep"]["damping"]
    h = '<table class="h"><tr><th></th>' + "".join(f"<th>{d:g}</th>" for d in dp) + "</tr>"
    for s in st:
        h += f"<tr><th>{s:g}</th>"
        for d in dp:
            v = cs[(s, d)]["tip_speed"]
            a = min(1.0, math.log10(max(v, 1.0)) / 1.7)  # 1 m/s dark ... 50 m/s orange
            h += f'<td style="background:rgba(231,102,36,{0.12 + 0.75 * a:.2f})">{v:.0f}</td>'
        h += "</tr>"
    return h + "</table>"


page("fig2", """.frame{width:1280px;height:560px;padding:40px 56px}
h2{font:700 28px Inter;letter-spacing:-.02em;margin:10px 0 6px}.sub{color:var(--text-secondary);font:400 15px Inter;margin-bottom:18px}
.p{display:grid;grid-template-columns:1fr 1fr;gap:28px}.ph{font:500 14px 'JetBrains Mono';color:var(--text-secondary);margin:0 0 8px}
.h{border-collapse:separate;border-spacing:4px;width:100%;font:500 15px 'JetBrains Mono'}.h th{color:var(--text-tertiary);font-weight:500;padding:6px 8px;text-align:center}
.h td{text-align:center;padding:9px 6px;border-radius:6px;color:var(--text-primary)}.ax{font:400 12px 'JetBrains Mono';color:var(--text-tertiary);margin-top:6px}
.leg{margin-top:16px;font:400 14px 'JetBrains Mono';color:var(--text-tertiary)}
""", f"""<div class="frame"><div class="eyebrow">FIG. 2 · STABILITY SWEEP</div><h2>{S['sweep_cells']} settings, {S['sweep_bone_frames_checked']:,} bone-frames: {S['sweep_nan_cells']} NaN, {S['sweep_limit_violations']} joint-limit violations</h2>
<div class="sub">Number in each cell = peak tip speed in m/s (colour = size). Rows: spring stiffness. Columns: damping (1/s). Joint limit 0.3 rad, no collider for this count.</div>
<div class="p"><div><div class="ph">hand sweeps at 1x speed (2.6 m/s)</div>{heat(1.0)}</div><div><div class="ph">hand sweeps at 3x speed (7.9 m/s)</div>{heat(3.0)}</div></div>
<div class="leg">Stiff springs with little damping whip the tip hard (up to {S['sweep_max_tip_speed']:.0f} m/s) but stay finite and bounded. Bone length error never above {S['sweep_max_length_err'] * 1000:.5f} mm.</div></div>""")

# ---- fig3: rigid vs baked curves ----------------------------------------------------------------------------
fr = list(range(len(LIM["tip"])))
tx_b, tx_r = [p[0] for p in LIM["tip"]], [p[0] for p in C["rigid"]["tip"]]
pen_r, pen_b = C["rigid"]["pen_series_mm"], LIM["pen_series_mm"]


def chart(title, series, lo, hi, unit, ticks):
    x0, x1, y0, y1 = 70, 560, 20, 230
    g = "".join(f'<line x1="{x0}" x2="{x1}" y1="{y1 - (y1 - y0) * (t - lo) / (hi - lo):.1f}" y2="{y1 - (y1 - y0) * (t - lo) / (hi - lo):.1f}" stroke="#2c2c2c"/>'
                f'<text x="{x0 - 8}" y="{y1 - (y1 - y0) * (t - lo) / (hi - lo) + 4:.1f}" text-anchor="end" fill="#9c9c9c" font-size="12">{t:g}</text>' for t in ticks)
    xt = "".join(f'<text x="{x0 + (x1 - x0) * f / 144:.1f}" y="{y1 + 20}" text-anchor="middle" fill="#9c9c9c" font-size="12">{f / 24:g}s</text>' for f in (0, 48, 96, 144))
    body = "".join(lines(v, x0, x1, y0, y1, lo, hi, c) for v, c in series)
    return (f'<div><div class="ph">{title}</div><svg width="620" height="270" font-family="JetBrains Mono">{g}{xt}{body}'
            f'<text x="12" y="14" fill="#6f6f6f" font-size="12">{unit}</text></svg></div>')


page("fig3", """.frame{width:1280px;height:520px;padding:40px 56px}
h2{font:700 28px Inter;letter-spacing:-.02em;margin:10px 0 6px}.sub{color:var(--text-secondary);font:400 15px Inter;margin-bottom:12px}
.p{display:grid;grid-template-columns:1fr 1fr;gap:20px}.ph{font:500 14px 'JetBrains Mono';color:var(--text-secondary);margin:0 0 4px}
.leg{margin-top:6px;font:400 14px 'JetBrains Mono';color:var(--text-tertiary)}.leg i{display:inline-block;width:10px;height:10px;border-radius:3px;margin:0 6px 0 14px}
""", f"""<div class="frame"><div class="eyebrow">FIG. 3 · BAKED VS NO BAKE (RIGID)</div><h2>The baked tip lags and swings; the rigid chain is inside the ball</h2>
<div class="sub">Same rope, same hand motion. Mean tip distance between the two: {LIM['tip_lag_mean_m'] * 100:.0f} cm. Tip speed settles to {LIM['tip_speed_last_second']:.3f} m/s in the last second.</div>
<div class="p">{chart('tip x position (m)', [(tx_r, '#6f7a88'), (tx_b, '#e76624')], -1.0, 1.0, 'm', (-1, -0.5, 0, 0.5, 1))}
{chart('depth inside the ball (mm)', [(pen_r, '#6f7a88'), (pen_b, '#e76624')], 0, 180, 'mm', (0, 60, 120, 180))}</div>
<div class="leg"><i style="background:#6f7a88"></i>no bake<i style="background:#e76624"></i>baked · Blender {META['blender']}, 144 frames at 24 fps, collider radius 0.18 m</div></div>""")
print("html written")
