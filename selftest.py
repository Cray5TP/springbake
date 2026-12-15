"""Headless self-test inside Blender (build a synthetic rope rig, bake, read the result back, check numbers).

    blender -b --factory-startup -P selftest.py
Exits non-zero on any failure. The pytest wrapper in tests/test_blender_scene.py runs this when SPRINGBAKE_BLENDER is set.
"""
import os
import sys

import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [ROOT, os.path.join(ROOT, "examples")]
import rope_rig  # noqa: E402
from springbake import blender as sb, core, metrics  # noqa: E402

fails = []


def check(name, ok, info=""):
    print(("PASS " if ok else "FAIL ") + name + (f"  [{info}]" if info else ""))
    if not ok:
        fails.append(name)


bpy.ops.wm.read_factory_settings(use_empty=True)
arm = rope_rig.build(n_chains=2)
names = rope_rig.chains(arm)
flat, ball = names[0], rope_rig.BALL
check("rig has 2 chains of 8 bones", [len(c) for c in names] == [8, 8])

rigid = sb.measure(arm, flat, [ball])
params = core.resolve_params("rope")
st = sb.bake(arm, names, params, [ball])
baked = sb.measure(arm, flat, [ball])
check("bone count and frames", st["bones"] == 16 and st["frames"] == 144, str(st["bones"]))
check("no NaN", metrics.finite(baked["ends"], baked["bend"]))
check("bone length kept (< 1e-5 m)", metrics.length_error(baked["ends"], [0.2] * 8) < 1e-5, f"{metrics.length_error(baked['ends'], [0.2] * 8):.2e}")
check("baked differs from rigid (tip moves > 5 cm)", metrics.lag(baked["ends"], rigid["ends"])[1] > 0.05)
pr, pb = metrics.penetration(rigid["ends"], rigid["spheres"]), metrics.penetration(baked["ends"], baked["spheres"])
check("rigid chain does hit the ball (test is meaningful)", pr > 0.02, f"{pr * 100:.1f} cm")
check("baked penetration is smaller and < 1 mm", pb < 1e-3 and pb < pr, f"{pb * 1000:.3f} mm")
check("collisions happened", st["contacts"] > 0, str(st["contacts"]))

# joint limit, no collider so the limit is the only constraint
bpy.ops.wm.read_factory_settings(use_empty=True)
arm = rope_rig.build(speed=3.0)
names = rope_rig.chains(arm)
sb.bake(arm, names, core.resolve_params("rope", bend=0.2), [])
m = sb.measure(arm, names[0])
check("joint limit 0.2 rad never exceeded", metrics.count_over(m["bend"], 0.2) == 0, f"max {metrics.max_bend(m['bend']):.4f}")
check("motion decays after the hand stops (last second < half of the peak)", metrics.max_tip_speed(m["ends"][-24:], 24) < 0.5 * metrics.max_tip_speed(m["ends"], 24))

print("selftest:", "ALL PASS" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
