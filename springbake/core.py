"""Secondary-motion solver for bone chains. Pure Python, no Blender needed.

One Verlet particle per bone tail. A spring pulls each particle toward the target tail (where the bone would be
if it rigidly followed its animated parent). Gravity, damping and air drag act on it; every sub-step the
direction is clamped to a joint angle limit and pushed out of sphere colliders. Bone length is stored as a
direction only, so it is exact by construction. Output: one local rotation quaternion per bone per frame.
"""
import math

from .vmath import Quat, Vec

G = 9.8
Y_AXIS = Vec(0.0, 1.0, 0.0)  # a Blender bone points along its local +Y

# Hand-picked starting points, not fitted to any data: tune them by eye.
PRESETS = {
    "tail": dict(mass=0.1, damping=8.0, gravity=G * 0.9, stiffness=1.0, drag=0.3, bend=0.25, hit=0.015),
    "rope": dict(mass=0.05, damping=10.0, gravity=G, stiffness=0.4, drag=0.3, bend=0.4, hit=0.01),
    "antenna": dict(mass=0.05, damping=12.0, gravity=G * 0.3, stiffness=6.0, drag=0.3, bend=0.2, hit=0.01),
    "ribbon": dict(mass=0.05, damping=5.0, gravity=G * 0.5, stiffness=0.05, drag=0.8, bend=0.5, hit=0.01),
}
DEFAULTS = dict(substeps=4, preroll=0.5, max_speed=15.0, teleport=1.0, iterations=3,
                settle_time=0.5, settle_damping=12.0, inertia=0.5)


def resolve_params(preset="tail", **over):
    """Preset + defaults + overrides (None values are ignored). Raises ValueError on nonsense values."""
    if preset not in PRESETS:
        raise ValueError(f"unknown preset {preset!r}, choose from {sorted(PRESETS)}")
    p = dict(DEFAULTS)
    p.update(PRESETS[preset])
    p.update({k: v for k, v in over.items() if v is not None})
    if p["damping"] < 0.0 or p["settle_damping"] < 0.0:
        raise ValueError("damping must be >= 0 (decay rate in 1/s)")
    if not 0.0 <= p["inertia"] <= 1.0:
        raise ValueError("inertia must be in [0, 1]")
    if p["mass"] <= 0 or p["substeps"] < 1 or p["iterations"] < 1 or p["bend"] < 0:
        raise ValueError("mass > 0, substeps >= 1, iterations >= 1, bend >= 0 are required")
    return p


class Rest:
    """Rest data of one chain: per bone the offset/rotation relative to its parent bone, and the bone length."""

    def __init__(self, offsets, rotations, lengths):
        self.t, self.q, self.length = offsets, rotations, lengths


def parse_collider(spec):
    """'Bone:x,y,z:radius' -> (bone, (x, y, z) in bone space, radius in metres)."""
    bone, off, rad = spec.split(":")
    xyz = tuple(float(v) for v in off.split(","))
    if len(xyz) != 3 or float(rad) <= 0:
        raise ValueError(f"bad collider {spec!r}, expected Bone:x,y,z:radius")
    return bone, xyz, float(rad)


class Chain:
    """Simulation state of one chain, in world space."""

    def __init__(self, rest, p, scale=1.0):
        self.rest, self.p, self.s = rest, p, scale
        self.stats = dict(max_speed=0.0, contacts=0)
        self.damping = p["damping"]
        self.reset()

    def reset(self):
        n = len(self.rest.length)
        self.x, self.prev, self.hlast = [None] * n, [None] * n, [None] * n

    def step(self, parent, spheres, dt, init=False):
        """One sub-step, root to tip. parent = (loc, quat). Returns [(A, R)] per bone: world rotation with zero
        pose rotation, and the simulated world rotation."""
        p, s, rest = self.p, self.s, self.rest
        loc, rot = parent
        out, k = [], p["stiffness"] / p["mass"]
        keep = math.exp(-self.damping * dt)  # damping = decay rate of the swing speed, in 1/s
        air = max(0.0, 1.0 - p["drag"] * dt)
        grav = Vec(0.0, 0.0, -p["gravity"])
        cap = p["max_speed"] * dt
        for i, L in enumerate(rest.length):
            head = loc + rot @ (rest.t[i] * s)
            A = rot @ rest.q[i]
            ydir = A @ Y_AXIS
            Ls = L * s
            target = head + ydir * Ls
            if init or self.x[i] is None:
                self.x[i], self.prev[i] = target.copy(), target.copy()
            if init or self.hlast[i] is None:
                self.hlast[i] = head.copy()
            # The pivot moved since the last sub-step. The particle follows it by (1 - inertia): inertia 1 leaves the
            # particle behind in world space (whippy), 0 carries it along with the pivot (stiff). Shifting `prev` as well
            # keeps the velocity relative to the pivot, so damping acts on the swing and not on the carried motion.
            shift = (head - self.hlast[i]) * (1.0 - p["inertia"])
            self.hlast[i] = head.copy()
            cur, prev = self.x[i] + shift, self.prev[i] + shift
            v = (cur - prev) * air * keep
            nxt = cur + v + (grav + (target - cur) * k) * dt * dt
            step = nxt - cur
            if step.length > cap:  # speed limit, so a bad setting cannot explode
                nxt = cur + step * (cap / step.length)
            d = (nxt - head).normalized() if (nxt - head).length > 1e-9 else ydir.copy()
            d = self._limit(ydir, d)
            free = head + d * Ls  # where the tip lands without colliders
            for _ in range(p["iterations"] if spheres else 0):
                d = self._limit(ydir, d)
                d = self._collide(head, d, Ls, spheres)
            newx = head + d * Ls
            self.stats["max_speed"] = max(self.stats["max_speed"], (newx - cur).length / dt)
            # A collision moves the tip but must not add speed (otherwise every hit would bounce back elastically
            # and whip the rope): keep the velocity the tip had without the collider.
            self.prev[i], self.x[i] = cur + (newx - free), newx
            R = Quat.between(ydir, d) @ A
            out.append((A, R))
            loc, rot = head, R
        return out

    def _limit(self, ydir, d):
        if ydir.angle(d) <= self.p["bend"]:
            return d
        axis = ydir.cross(d)
        if axis.length < 1e-9:
            return d
        return (Quat.from_axis_angle(axis, self.p["bend"]) @ ydir).normalized()

    def _collide(self, head, d, Ls, spheres):
        for c, r in spheres:
            R = r + self.p["hit"] * self.s
            m = c - head
            dm = m.length
            if dm < 1e-9:
                continue  # pivot exactly at the sphere centre: no meaningful way out
            mh = m * (1.0 / dm)
            for t in (0.5, 1.0):  # middle and end of the bone
                arm = Ls * t
                if (head + d * arm - c).length >= R:
                    continue
                # rotate d away from the sphere until the point sits exactly on its surface (law of cosines)
                cos_t = (arm * arm + dm * dm - R * R) / (2.0 * arm * dm)
                if cos_t > 1.0:
                    continue  # the pivot itself is inside the sphere: the bone cannot get out by rotating
                cos_t = max(-1.0, cos_t)
                perp = d - mh * d.dot(mh)
                if perp.length < 1e-9:  # pointing straight at the centre: pick any side
                    perp = mh.cross(Vec(1.0, 0.0, 0.0))
                    if perp.length < 1e-6:
                        perp = mh.cross(Vec(0.0, 1.0, 0.0))
                d = mh * cos_t + perp.normalized() * math.sqrt(1.0 - cos_t * cos_t)
                self.stats["contacts"] += 1
        return d


def _lerp_input(a, b, f):
    (la, qa), (lb, qb) = a[0], b[0]
    return (la.lerp(lb, f), qa.slerp(qb, f)), [(ca.lerp(cb, f), r) for (ca, r), (cb, _) in zip(a[1], b[1])]


def simulate(rest, params, frames, fps, scale=1.0):
    """frames: [(parent=(loc, quat), spheres=[(centre, radius)])] per frame, world space.
    Returns (quats, stats): quats[frame][bone] is the local pose rotation (a Quat relative to the rest pose)."""
    sub = params["substeps"]
    dt = 1.0 / fps / sub
    ch = Chain(rest, params, scale)
    stats = dict(max_speed=0.0, contacts=0, resets=0)
    parent0, sph0 = frames[0]
    ch.step(parent0, sph0, dt, init=True)
    for _ in range(int(params["preroll"] * fps * sub)):  # settle under gravity in the first pose
        ch.step(parent0, sph0, dt)
    result, last_q, still = [], [None] * len(rest.length), 0.0
    for n, cur in enumerate(frames):
        prv = frames[max(n - 1, 0)]
        if n and (cur[0][0] - prv[0][0]).length > params["teleport"]:  # a cut or teleport: restart the chain
            ch.reset()
            prv = cur
            stats["resets"] += 1
        # Sleep, roughly like a physics engine: once the parent has been still for settle_time seconds,
        # ramp damping up to settle_damping over one second.
        moved = ((cur[0][0] - prv[0][0]).length > 1e-5
                 or 2.0 * math.acos(min(1.0, abs(cur[0][1].dot(prv[0][1])))) > 1e-4)
        still = 0.0 if moved else still + 1.0 / fps
        ramp = min(1.0, max(0.0, still - params["settle_time"]))
        ch.damping = params["damping"] + (params["settle_damping"] - params["damping"]) * ramp
        for k in range(1, sub + 1):
            parent, sph = _lerp_input(prv, cur, k / sub)
            out = ch.step(parent, sph, dt, init=ch.x[0] is None)
        fq = []
        for i, (A, R) in enumerate(out):
            q = A.inverted() @ R
            if last_q[i] is not None and q.dot(last_q[i]) < 0:  # keep the quaternion on one side, no flips
                q = q.negated()
            last_q[i] = q
            fq.append(q)
        result.append(fq)
    stats["max_speed"], stats["contacts"] = ch.stats["max_speed"], ch.stats["contacts"]
    return result, stats


def forward(rest, parent, quats, scale=1.0):
    """Forward kinematics of a baked frame: [(head, tail)] per bone in world space (used by tests and checks)."""
    loc, rot = parent
    out = []
    for i, L in enumerate(rest.length):
        head = loc + rot @ (rest.t[i] * scale)
        R = (rot @ rest.q[i]) @ quats[i]
        out.append((head, head + (R @ Y_AXIS) * (L * scale)))
        loc, rot = head, R
    return out
