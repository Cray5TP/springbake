"""Tiny 3D vector and quaternion types, so the simulation runs with or without Blender (no numpy needed)."""
import math


class Vec:
    __slots__ = ("x", "y", "z")

    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = x, y, z

    def __repr__(self):
        return f"Vec({self.x:.6g}, {self.y:.6g}, {self.z:.6g})"

    def __iter__(self):
        return iter((self.x, self.y, self.z))

    def __add__(self, o):
        return Vec(self.x + o.x, self.y + o.y, self.z + o.z)

    def __sub__(self, o):
        return Vec(self.x - o.x, self.y - o.y, self.z - o.z)

    def __mul__(self, k):
        return Vec(self.x * k, self.y * k, self.z * k)

    __rmul__ = __mul__

    def __neg__(self):
        return Vec(-self.x, -self.y, -self.z)

    def copy(self):
        return Vec(self.x, self.y, self.z)

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, o):
        return Vec(self.y * o.z - self.z * o.y, self.z * o.x - self.x * o.z, self.x * o.y - self.y * o.x)

    @property
    def length(self):
        return math.sqrt(self.x * self.x + self.y * self.y + self.z * self.z)

    def normalized(self):
        n = self.length
        return Vec(self.x / n, self.y / n, self.z / n) if n > 1e-12 else Vec(0.0, 0.0, 0.0)

    def lerp(self, o, f):
        return Vec(self.x + (o.x - self.x) * f, self.y + (o.y - self.y) * f, self.z + (o.z - self.z) * f)

    def angle(self, o):
        """Angle in radians between two vectors (0 if either has zero length)."""
        d = self.length * o.length
        return math.acos(max(-1.0, min(1.0, self.dot(o) / d))) if d > 1e-12 else 0.0

    def isfinite(self):
        return all(math.isfinite(c) for c in self)


class Quat:
    """Unit quaternion (w, x, y, z), Hamilton convention. `q @ v` rotates a Vec, `q @ r` composes rotations."""
    __slots__ = ("w", "x", "y", "z")

    def __init__(self, w=1.0, x=0.0, y=0.0, z=0.0):
        self.w, self.x, self.y, self.z = w, x, y, z

    def __repr__(self):
        return f"Quat({self.w:.6g}, {self.x:.6g}, {self.y:.6g}, {self.z:.6g})"

    def __iter__(self):
        return iter((self.w, self.x, self.y, self.z))

    @staticmethod
    def from_axis_angle(axis, angle):
        a = axis.normalized()
        s = math.sin(angle / 2)
        return Quat(math.cos(angle / 2), a.x * s, a.y * s, a.z * s)

    @staticmethod
    def between(a, b):
        """Shortest rotation taking unit vector a to unit vector b (no twist)."""
        d = a.dot(b)
        if d < -0.999999:  # opposite: any perpendicular axis works
            ax = a.cross(Vec(1, 0, 0))
            if ax.length < 1e-6:
                ax = a.cross(Vec(0, 1, 0))
            return Quat.from_axis_angle(ax, math.pi)
        c = a.cross(b)
        return Quat(1.0 + d, c.x, c.y, c.z).normalized()

    def copy(self):
        return Quat(self.w, self.x, self.y, self.z)

    def normalized(self):
        n = math.sqrt(self.w * self.w + self.x * self.x + self.y * self.y + self.z * self.z)
        return Quat(self.w / n, self.x / n, self.y / n, self.z / n)

    def inverted(self):
        return Quat(self.w, -self.x, -self.y, -self.z)

    def negated(self):
        return Quat(-self.w, -self.x, -self.y, -self.z)

    def dot(self, o):
        return self.w * o.w + self.x * o.x + self.y * o.y + self.z * o.z

    @property
    def angle(self):
        """Rotation angle in radians, 0..pi."""
        return 2.0 * math.acos(min(1.0, abs(self.w)))

    def __matmul__(self, o):
        if isinstance(o, Vec):
            u = Vec(self.x, self.y, self.z)
            t = u.cross(o) * 2.0
            return o + t * self.w + u.cross(t)
        return Quat(
            self.w * o.w - self.x * o.x - self.y * o.y - self.z * o.z,
            self.w * o.x + self.x * o.w + self.y * o.z - self.z * o.y,
            self.w * o.y - self.x * o.z + self.y * o.w + self.z * o.x,
            self.w * o.z + self.x * o.y - self.y * o.x + self.z * o.w,
        )

    def slerp(self, o, f):
        d = self.dot(o)
        if d < 0.0:
            o, d = o.negated(), -d
        if d > 0.9995:  # nearly equal: plain lerp is exact enough
            return Quat(*(a + (b - a) * f for a, b in zip(self, o))).normalized()
        th = math.acos(d)
        s = math.sin(th)
        a, b = math.sin((1 - f) * th) / s, math.sin(f * th) / s
        return Quat(*(p * a + q * b for p, q in zip(self, o)))

    def isfinite(self):
        return all(math.isfinite(c) for c in self)
