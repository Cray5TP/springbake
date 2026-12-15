"""Pure-math tests: no Blender needed."""
import itertools
import math
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from springbake import Quat, Rest, Vec, forward, parse_collider, resolve_params, simulate  # noqa: E402
from springbake.vmath import Vec as V  # noqa: E402

FPS, L, N = 24, 0.2, 6
Y, MZ = Vec(0, 1, 0), Vec(0, 0, -1)


def hanging_rest(n=N):
    """A chain hanging straight down from the parent origin, bones along local +Y chained head to tail."""
    q0 = Quat.between(Y, MZ)
    return Rest([Vec()] + [Vec(0, L, 0)] * (n - 1), [q0] + [Quat()] * (n - 1), [L] * n)


def frames_for(motion, n_frames, spheres=()):
    return [((Vec(*motion(f / FPS)), Quat()), list(spheres)) for f in range(n_frames)]


def sway(t):
    return (0.5 * math.sin(2 * math.pi * t / 1.2), 0.0, 2.0)


def still(t):
    return (0.0, 0.0, 2.0)


def shake(t):  # violent: 4 Hz, 0.4 m
    return (0.4 * math.sin(2 * math.pi * 4 * t), 0.2 * math.sin(2 * math.pi * 3 * t), 2.0 + 0.2 * math.sin(2 * math.pi * 5 * t))


def positions(quats, frames, rest=None):
    rest = rest or hanging_rest()
    return [forward(rest, fr[0], q) for fr, q in zip(frames, quats)]


def test_quat_rotates_and_composes():
    q = Quat.from_axis_angle(Vec(0, 0, 1), math.pi / 2)
    v = q @ Vec(1, 0, 0)
    assert (v - Vec(0, 1, 0)).length < 1e-12
    assert ((q @ q) @ Vec(1, 0, 0) - Vec(-1, 0, 0)).length < 1e-12
    assert ((q.inverted() @ q) @ Vec(1, 2, 3) - Vec(1, 2, 3)).length < 1e-12


@pytest.mark.parametrize("a,b", [(Vec(0, 1, 0), Vec(0, 0, -1)), (Vec(0, 1, 0), Vec(0, -1, 0)),
                                 (Vec(1, 0, 0), Vec(1, 0, 0)), (Vec(0, 0, 1), Vec(0, 0, -1))])
def test_between_maps_a_to_b(a, b):
    assert (Quat.between(a, b) @ a - b).length < 1e-9


def test_slerp_endpoints_and_midpoint():
    a, b = Quat(), Quat.from_axis_angle(Vec(1, 0, 0), 1.0)
    assert abs(a.slerp(b, 0).dot(a) - 1) < 1e-12 and abs(a.slerp(b, 1).dot(b) - 1) < 1e-12
    assert abs(a.slerp(b, 0.5).angle - 0.5) < 1e-9
    assert abs(a.slerp(b.negated(), 1).dot(b)) > 0.999999  # takes the short way round


def test_resolve_params_validates():
    assert resolve_params("rope", damping=None)["damping"] == 10.0  # None means "keep the preset"
    assert resolve_params("rope", damping=0.1)["damping"] == 0.1
    for bad in (dict(damping=-1.0), dict(inertia=1.5), dict(mass=0), dict(substeps=0), dict(bend=-1)):
        with pytest.raises(ValueError):
            resolve_params("rope", **bad)
    with pytest.raises(ValueError):
        resolve_params("nope")


def test_parse_collider():
    assert parse_collider("Head:0,0.1,0:0.12") == ("Head", (0.0, 0.1, 0.0), 0.12)
    for bad in ("Head:0,0:0.1", "Head:0,0,0:0", "Head"):
        with pytest.raises(ValueError):
            parse_collider(bad)


def test_still_parent_stays_at_rest():
    rest, p = hanging_rest(), resolve_params("rope", gravity=0.0)
    fr = frames_for(still, 48)
    quats, st = simulate(rest, p, fr, FPS)
    assert max(q.angle for f in quats for q in f) < 1e-6
    assert st["contacts"] == 0 and st["resets"] == 0


def test_hanging_chain_with_gravity_along_bones_does_not_move():
    # gravity points along the rest direction, so the rest pose is the equilibrium
    quats, _ = simulate(hanging_rest(), resolve_params("rope"), frames_for(still, 48), FPS)
    assert max(q.angle for f in quats for q in f) < 1e-6


def test_motion_makes_the_tip_lag_and_swing():
    rest, fr = hanging_rest(), frames_for(sway, 120)
    quats, _ = simulate(rest, resolve_params("rope"), fr, FPS)
    pos = positions(quats, fr)
    lag = max((pos[i][-1][1] - (fr[i][0][0] + Vec(0, 0, -N * L))).length for i in range(len(fr)))
    assert lag > 0.05  # the tip is clearly away from where a rigid chain would be
    assert max(abs(f[-1][1].y) for f in pos) < 1e-6  # motion is in the x-z plane, no sideways drift


def test_bone_length_is_exact():
    rest, fr = hanging_rest(), frames_for(shake, 96)
    quats, _ = simulate(rest, resolve_params("rope"), fr, FPS)
    err = max(abs((t - h).length - L) for f in positions(quats, fr) for h, t in f)
    assert err < 1e-9


def test_bones_stay_connected():
    rest, fr = hanging_rest(), frames_for(shake, 96)
    quats, _ = simulate(rest, resolve_params("rope"), fr, FPS)
    gap = max((f[i][0] - f[i - 1][1]).length for f in positions(quats, fr) for i in range(1, N))
    assert gap < 1e-9


@pytest.mark.parametrize("bend", [0.05, 0.3, 1.0])
def test_joint_limit_never_exceeded(bend):
    quats, _ = simulate(hanging_rest(), resolve_params("rope", bend=bend), frames_for(shake, 120), FPS)
    assert max(q.angle for f in quats for q in f) <= bend + 1e-6


def test_zero_bend_is_rigid():
    quats, _ = simulate(hanging_rest(), resolve_params("rope", bend=0.0), frames_for(shake, 60), FPS)
    assert max(q.angle for f in quats for q in f) < 1e-6


def test_collider_keeps_the_chain_out():
    rest, p = hanging_rest(), resolve_params("rope", bend=1.2)
    ball = (Vec(0.35, 0, 1.4), 0.15)
    fr = frames_for(sway, 144, [ball])
    quats, st = simulate(rest, p, fr, FPS)
    assert st["contacts"] > 0  # the test is only meaningful if the chain really hit the ball
    # at the two sampled points per bone (middle and tip) the chain is outside radius + margin
    worst = min((((h + (t - h) * u) - ball[0]).length - ball[1]) for f in positions(quats, fr) for h, t in f for u in (0.5, 1.0))
    assert worst > -1e-9
    # and it would have penetrated without the collider
    free, _ = simulate(rest, p, frames_for(sway, 144), FPS)
    deepest = max(ball[1] - ((h + (t - h) * u) - ball[0]).length for f in positions(free, fr) for h, t in f for u in (0.5, 1.0))
    assert deepest > 0.02


def test_scale_scales_the_bone_length():
    rest, fr = hanging_rest(), frames_for(sway, 72)
    quats, _ = simulate(rest, resolve_params("rope"), fr, FPS, scale=2.0)
    pos = [forward(rest, f[0], q, 2.0) for f, q in zip(fr, quats)]
    assert max(abs((t - h).length - 2 * L) for f in pos for h, t in f) < 1e-9


@pytest.mark.parametrize("stiff,damp", list(itertools.product([0.01, 1, 20, 500], [0.0, 3.0, 40.0])))
def test_no_nan_or_explosion_across_parameter_sweep(stiff, damp):
    rest, fr = hanging_rest(), frames_for(shake, 96)
    p = resolve_params("rope", stiffness=stiff, damping=damp)
    quats, st = simulate(rest, p, fr, FPS)
    assert all(q.isfinite() for f in quats for q in f)
    assert st["max_speed"] < 100.0  # the per-step speed cap holds the particle; pivot motion adds on top
    reach = N * L
    for f, (par, _) in zip(positions(quats, fr), fr):
        assert all((t - par[0]).length <= reach + 1e-6 for _, t in f)


def test_quaternions_do_not_flip_sign():
    quats, _ = simulate(hanging_rest(), resolve_params("ribbon", bend=3.0), frames_for(shake, 120), FPS)
    for a, b in zip(quats, quats[1:]):
        assert all(x.dot(y) >= 0 for x, y in zip(a, b))


def test_teleport_resets_the_chain():
    def jump(t):
        return (0.0, 0.0, 2.0) if t < 1.0 else (5.0, 0.0, 2.0)
    quats, st = simulate(hanging_rest(), resolve_params("rope"), frames_for(jump, 60), FPS)
    assert st["resets"] == 1
    assert max(q.angle for q in quats[-1]) < 1e-6  # after the reset the chain simply hangs


def test_settles_after_the_parent_stops():
    def stop(t):
        return (0.5 * math.sin(2 * math.pi * t / 1.2) * max(0.0, 1 - t / 1.0), 0.0, 2.0)
    fr = frames_for(stop, 240)
    quats, _ = simulate(hanging_rest(), resolve_params("rope"), fr, FPS)
    pos = positions(quats, fr)
    last = max((pos[-1][i][1] - pos[-2][i][1]).length for i in range(N))
    assert last < 1e-3


def test_deterministic():
    fr = frames_for(sway, 60)
    a, _ = simulate(hanging_rest(), resolve_params("rope"), fr, FPS)
    b, _ = simulate(hanging_rest(), resolve_params("rope"), fr, FPS)
    assert [tuple(q) for f in a for q in f] == [tuple(q) for f in b for q in f]


def test_vec_helpers():
    assert abs(V(3, 4, 0).length - 5) < 1e-12
    assert V(0, 0, 0).normalized().length == 0
    assert abs(V(1, 0, 0).angle(V(0, 1, 0)) - math.pi / 2) < 1e-12
    assert V(0, 0, 0).angle(V(1, 0, 0)) == 0.0
