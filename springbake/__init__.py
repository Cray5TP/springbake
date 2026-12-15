"""springbake: bake secondary motion (springs, gravity, damping, joint limits, sphere colliders) into bone keyframes.

`springbake.core` and `springbake.vmath` are pure Python. `springbake.blender` needs Blender's `bpy`.
"""
from .core import PRESETS, Rest, forward, parse_collider, resolve_params, simulate
from .vmath import Quat, Vec

__all__ = ["PRESETS", "Rest", "Quat", "Vec", "forward", "parse_collider", "resolve_params", "simulate"]
__version__ = "0.1.0"
