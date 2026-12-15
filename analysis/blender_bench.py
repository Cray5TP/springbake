"""All measurements for the README, run inside Blender (CPU only, no rendering):

    blender -b --factory-startup -P analysis/blender_bench.py -- analysis/results.json

Takes about 3 to 4 minutes. Everything is read back from Blender's evaluated pose, not from the solver.
"""
import datetime
import json
import os
import platform
import statistics
import sys
import time

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "examples")]
import rope_rig  # noqa: E402
from springbake import blender as sb, core, metrics  # noqa: E402

OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(ROOT, "analysis", "results.json")
BALL, FPS, NB, LEN = rope_rig.BALL, rope_rig.FPS, 8, 0.2
R = dict(meta=dict(blender=bpy.app.version_string, python=platform.python_version(), os=platform.platform(),
                   cpu=platform.processor(), date=datetime.date.today().isoformat(), fps=FPS,
                   frames=rope_rig.FE - rope_rig.FS + 1, bones_per_chain=NB, bone_length=LEN))


def fresh(**kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    arm = rope_rig.build(**kw)
    return arm, rope_rig.chains(arm)


# 1) bake time ---------------------------------------------------------------------------------------------
timing = []
for n_chains in (1, 8, 32):
    reps = []
    for _ in range(3):
        arm, ch = fresh(n_chains=n_chains)
        t0 = time.perf_counter()
        st = sb.bake(arm, ch, core.resolve_params("rope"), [BALL])
        total = time.perf_counter() - t0
        bf = st["bones"] * st["frames"]
        reps.append(dict(total_s=total, sim_s=st["t_sim"], gather_s=st["t_gather"], key_s=st["t_key"], bone_frames=bf,
                         ms_per_bone_frame=1000 * total / bf, sim_ms_per_bone_frame=1000 * st["t_sim"] / bf))
    med = lambda k: statistics.median(r[k] for r in reps)  # noqa: E731
    timing.append(dict(chains=n_chains, bone_frames=reps[0]["bone_frames"], reps=reps,
                       median_total_s=med("total_s"), median_ms_per_bone_frame=med("ms_per_bone_frame"),
                       median_sim_ms_per_bone_frame=med("sim_ms_per_bone_frame"),
                       median_key_ms_per_bone_frame=1000 * med("key_s") / reps[0]["bone_frames"],
                       median_gather_s=med("gather_s")))
R["timing"] = timing
print("timing done", [round(t["median_ms_per_bone_frame"], 3) for t in timing], flush=True)

# 2) rigid vs baked, one rope ------------------------------------------------------------------------------
arm, ch = fresh()
names = ch[0]
rigid = sb.measure(arm, names, [BALL])
cmp = {}
for label, bend in (("limit_0.4", 0.4), ("limit_1.0", 1.0)):
    st = sb.bake(arm, ch, core.resolve_params("rope", bend=bend), [BALL])
    b = sb.measure(arm, names, [BALL])
    mean_lag, max_lag = metrics.lag(b["ends"], rigid["ends"])
    cmp[label] = dict(
        bend_limit=bend, contacts=st["contacts"], penetration_mm=1000 * metrics.penetration(b["ends"], b["spheres"]),
        max_bend_rad=metrics.max_bend(b["bend"]), bend_over_limit=metrics.count_over(b["bend"], bend),
        bone_length_error_m=metrics.length_error(b["ends"], [LEN] * NB), tip_lag_mean_m=mean_lag, tip_lag_max_m=max_lag,
        max_tip_speed=metrics.max_tip_speed(b["ends"], FPS), finite=metrics.finite(b["ends"], b["bend"]),
        tip_speed_last_second=metrics.max_tip_speed(b["ends"][-24:], FPS),
        tip=[[round(c, 5) for c in p] for p in metrics.tip_path(b["ends"])],
        mid=[[round(c, 5) for c in fr[3][1]] for fr in b["ends"]],
        pen_series_mm=[1000 * metrics.penetration([e], [s]) for e, s in zip(b["ends"], b["spheres"])])
cmp["rigid"] = dict(penetration_mm=1000 * metrics.penetration(rigid["ends"], rigid["spheres"]),
                    max_tip_speed=metrics.max_tip_speed(rigid["ends"], FPS),
                    tip=[[round(c, 5) for c in p] for p in metrics.tip_path(rigid["ends"])],
                    mid=[[round(c, 5) for c in fr[3][1]] for fr in rigid["ends"]],
                    pen_series_mm=[1000 * metrics.penetration([e], [s]) for e, s in zip(rigid["ends"], rigid["spheres"])])
cmp["ball"] = dict(x=rigid["spheres"][0][0][0], z=rigid["spheres"][0][0][2], r=BALL[2])
# limit-only joint violations (no collider), the clean test of the limit
sb.bake(arm, ch, core.resolve_params("rope", bend=0.3), [])
b = sb.measure(arm, names)
cmp["no_collider_limit_0.3"] = dict(bend_over_limit=metrics.count_over(b["bend"], 0.3), max_bend_rad=metrics.max_bend(b["bend"]),
                                    checked_bone_frames=len(b["bend"]) * NB)
R["compare"] = cmp
print("compare done", flush=True)

# 3) stability sweep ---------------------------------------------------------------------------------------
STIFF, DAMP, SPEEDS = [0.01, 0.1, 1, 5, 20, 100, 500], [0.0, 2.0, 5.0, 10.0, 20.0, 40.0], [1.0, 3.0]
cells = []
for speed in SPEEDS:
    arm, ch = fresh(speed=speed)
    names = ch[0]
    for s in STIFF:
        for d in DAMP:
            row = dict(speed=speed, stiffness=s, damping=d)
            p = core.resolve_params("rope", stiffness=s, damping=d, bend=0.3)
            sb.bake(arm, ch, p, [])
            m = sb.measure(arm, names)
            row.update(finite=metrics.finite(m["ends"], m["bend"]), over_limit=metrics.count_over(m["bend"], 0.3),
                       length_err=metrics.length_error(m["ends"], [LEN] * NB), tip_speed=metrics.max_tip_speed(m["ends"], FPS),
                       bone_frames=len(m["bend"]) * NB)
            st = sb.bake(arm, ch, p, [BALL])
            m = sb.measure(arm, names, [BALL])
            row.update(contacts=st["contacts"], pen_mm=1000 * metrics.penetration(m["ends"], m["spheres"]),
                       over_limit_with_collider=metrics.count_over(m["bend"], 0.3),
                       finite_with_collider=metrics.finite(m["ends"], m["bend"]))
            cells.append(row)
    print("sweep speed", speed, "done", flush=True)
R["sweep"] = dict(cells=cells, stiffness=STIFF, damping=DAMP, speeds=SPEEDS, bend=0.3)

# 4) sub-step sensitivity ----------------------------------------------------------------------------------
arm, ch = fresh()
names, tips = ch[0], {}
for sub in (1, 2, 4, 8, 16):
    t0 = time.perf_counter()
    sb.bake(arm, ch, core.resolve_params("rope", substeps=sub, bend=0.4), [BALL])
    secs = time.perf_counter() - t0
    tips[sub] = (metrics.tip_path(sb.measure(arm, names)["ends"]), secs)
ref = tips[16][0]
R["substeps"] = [dict(substeps=s, secs=tips[s][1], tip_rms_diff_vs_16_m=(sum(metrics._dist(a, b) ** 2 for a, b in zip(tips[s][0], ref)) / len(ref)) ** 0.5)
                 for s in sorted(tips)]

# summary numbers used in the README
bad = [c for c in cells if not (c["finite"] and c["finite_with_collider"])]
R["summary"] = dict(
    sweep_cells=len(cells), sweep_nan_cells=len(bad), sweep_bone_frames_checked=sum(c["bone_frames"] for c in cells),
    sweep_limit_violations=sum(c["over_limit"] for c in cells), sweep_limit_violations_with_collider=sum(c["over_limit_with_collider"] for c in cells),
    sweep_max_length_err=max(c["length_err"] for c in cells), sweep_max_tip_speed=max(c["tip_speed"] for c in cells),
    sweep_max_pen_mm=max(c["pen_mm"] for c in cells))
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(R, open(OUT, "w"), indent=1)
print("wrote", OUT, json.dumps(R["summary"]))
