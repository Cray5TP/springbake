"""Checks on a baked result, given world-space bone ends (as returned by `blender.measure`). Pure Python."""
import math


def _dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def penetration(ends, spheres, samples=(0.25, 0.5, 0.75, 1.0)):
    """Deepest point of any bone inside any sphere, in metres (0 = never inside). Samples along each bone."""
    worst = 0.0
    for fr_ends, fr_sph in zip(ends, spheres):
        for h, t in fr_ends:
            for u in samples:
                p = [a + (b - a) * u for a, b in zip(h, t)]
                for s in fr_sph:
                    worst = max(worst, s[3] - _dist(p, s[:3]))
    return worst


def max_bend(bend):
    return max(max(fr) for fr in bend)


def count_over(bend, limit, tol=1e-4):
    """Number of (frame, bone) pairs whose bend angle exceeds the limit."""
    return sum(1 for fr in bend for b in fr if b > limit + tol)


def length_error(ends, lengths):
    return max(abs(_dist(h, t) - L) for fr in ends for (h, t), L in zip(fr, lengths))


def tip_path(ends):
    return [fr[-1][1] for fr in ends]


def lag(ends_a, ends_b):
    """Mean and max distance between the tip positions of two runs (e.g. baked vs rigid)."""
    d = [_dist(a, b) for a, b in zip(tip_path(ends_a), tip_path(ends_b))]
    return sum(d) / len(d), max(d)


def finite(ends, bend):
    return all(math.isfinite(c) for fr in ends for h, t in fr for c in (*h, *t)) and all(
        math.isfinite(b) for fr in bend for b in fr)


def max_tip_speed(ends, fps):
    p = tip_path(ends)
    return max(_dist(a, b) for a, b in zip(p, p[1:])) * fps
