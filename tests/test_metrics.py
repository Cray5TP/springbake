"""Metric helpers on hand-made data (no Blender)."""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from springbake import metrics  # noqa: E402

BONE = ((0, 0, 0), (0, 0, -1))  # one bone, 1 m long, hanging down


def test_penetration_zero_when_far_and_depth_when_inside():
    far = [[(0, 0, 0, 0.2)]]
    near = [[(0.1, 0, -1, 0.3)]]  # centre 0.1 m from the tip, radius 0.3 -> 0.2 m deep at the tip
    assert metrics.penetration([[BONE]], [[(2, 0, 0, 0.2)]]) == 0.0
    assert abs(metrics.penetration([[BONE]], near) - 0.2) < 1e-9
    assert metrics.penetration([[BONE]], [[]]) == 0.0
    assert far


def test_bend_and_length_checks():
    assert metrics.count_over([[0.1, 0.31], [0.2, 0.3]], 0.3) == 1
    assert metrics.max_bend([[0.1, 0.4], [0.2]]) == 0.4
    assert metrics.length_error([[BONE]], [1.0]) < 1e-12
    assert abs(metrics.length_error([[BONE]], [1.1]) - 0.1) < 1e-12


def test_lag_speed_and_finite():
    a = [[BONE], [((0, 0, 0), (1, 0, 0))]]
    b = [[BONE], [BONE]]
    mean, worst = metrics.lag(a, b)
    assert abs(worst - math.sqrt(2)) < 1e-9 and abs(mean - worst / 2) < 1e-9
    assert abs(metrics.max_tip_speed(a, 10) - math.sqrt(2) * 10) < 1e-9
    assert metrics.finite([[BONE]], [[0.1]])
    assert not metrics.finite([[((0, 0, 0), (math.nan, 0, 0))]], [[0.1]])
