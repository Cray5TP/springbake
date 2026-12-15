"""Blender side: read a rig, run the solver from `core`, write rotation_quaternion keyframes. Needs `bpy`.

Headless use (see bake.py for the command line):
    blender -b scene.blend -P bake.py -- --armature Rig --root r1 --preset rope --collider Ball:0,0,0:0.2
From Python inside Blender:
    import springbake.blender as sb
    sb.bake(arm, [["r1", "r2", "r3"]], sb.core.resolve_params("rope"), colliders=[("Ball", (0, 0, 0), 0.2)])
"""
import argparse
import sys
import time

import bpy
from mathutils import Vector

from . import core
from .vmath import Quat, Vec


def chain_from_root(arm, root_name):
    """Bone names from `root_name` down, always following the first child."""
    names, b = [], arm.data.bones[root_name]
    while b:
        names.append(b.name)
        b = b.children[0] if b.children else None
    return names


def rest_of(arm, names):
    bones = [arm.data.bones[n] for n in names]
    if bones[0].parent is None:
        raise ValueError(f"chain root {names[0]!r} has no parent bone to follow")
    prev, t, q, length = bones[0].parent, [], [], []
    for b in bones:
        rel = prev.matrix_local.inverted() @ b.matrix_local  # rest pose relative to the parent bone
        t.append(Vec(*rel.to_translation()))
        q.append(Quat(*rel.to_quaternion()))
        length.append(b.length)
        prev = b
    return core.Rest(t, q, length)


def _gather(arm, parent_name, colliders, frames):
    """Evaluated parent transform and collider spheres per frame, in world space."""
    scene = bpy.context.scene
    mw, out = arm.matrix_world, []
    for f in frames:
        scene.frame_set(f)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        pm = mw @ ev.pose.bones[parent_name].matrix
        spheres = [(Vec(*((mw @ ev.pose.bones[b].matrix) @ Vector(off))), rad * mw.median_scale)
                   for b, off, rad in colliders]
        out.append(((Vec(*pm.to_translation()), Quat(*pm.to_quaternion())), spheres))
    return out


def bake(arm, chains, params, colliders=(), frame_start=None, frame_end=None, key=True):
    """chains: [[bone names root->tip], ...]. colliders: [(bone, (x, y, z) in bone space, radius in metres)].
    Writes rotation_quaternion keys on every frame and returns timing and contact stats."""
    scene = bpy.context.scene
    fs = scene.frame_start if frame_start is None else frame_start
    fe = scene.frame_end if frame_end is None else frame_end
    fps = scene.render.fps / scene.render.fps_base
    frames, scale = list(range(fs, fe + 1)), arm.matrix_world.median_scale
    stats = dict(max_speed=0.0, contacts=0, resets=0, bones=0, frames=len(frames), t_gather=0.0, t_sim=0.0, t_key=0.0)
    cache = {}  # chains that share a parent bone share the gathered input
    for names in chains:
        parent = arm.data.bones[names[0]].parent.name if arm.data.bones[names[0]].parent else None
        rest = rest_of(arm, names)
        if parent not in cache:
            t0 = time.perf_counter()
            cache[parent] = _gather(arm, parent, colliders, frames)
            stats["t_gather"] += time.perf_counter() - t0
        t0 = time.perf_counter()
        quats, st = core.simulate(rest, params, cache[parent], fps, scale)
        stats["t_sim"] += time.perf_counter() - t0
        for k in ("contacts", "resets"):
            stats[k] += st[k]
        stats["max_speed"] = max(stats["max_speed"], st["max_speed"])
        stats["bones"] += len(names)
        if key:
            t0 = time.perf_counter()
            for i, name in enumerate(names):
                pb = arm.pose.bones[name]
                pb.rotation_mode = "QUATERNION"
                for n, f in enumerate(frames):
                    pb.rotation_quaternion = tuple(quats[n][i])
                    pb.keyframe_insert("rotation_quaternion", frame=f)
            stats["t_key"] += time.perf_counter() - t0
    scene.frame_set(fs)
    return stats


def measure(arm, names, colliders=(), frame_start=None, frame_end=None):
    """Evaluate the current pose (whatever the keys say) and return, per frame, world-space bone ends and the
    bend angle of each bone. Independent of the solver: it reads what Blender itself shows.
    Returns dict(ends=[frame][bone] -> ((hx,hy,hz),(tx,ty,tz)), bend=[frame][bone] radians, spheres=[frame] -> [(x,y,z,r)])."""
    scene = bpy.context.scene
    fs = scene.frame_start if frame_start is None else frame_start
    fe = scene.frame_end if frame_end is None else frame_end
    mw, out = arm.matrix_world, dict(ends=[], bend=[], spheres=[])
    for f in range(fs, fe + 1):
        scene.frame_set(f)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        out["ends"].append([(tuple(mw @ ev.pose.bones[n].head), tuple(mw @ ev.pose.bones[n].tail)) for n in names])
        out["bend"].append([ev.pose.bones[n].rotation_quaternion.angle for n in names])
        out["spheres"].append([(*(mw @ ev.pose.bones[b].matrix @ Vector(off)), rad * mw.median_scale)
                               for b, off, rad in colliders])
    scene.frame_set(fs)
    return out


def _parse(argv):
    ap = argparse.ArgumentParser(prog="springbake")
    ap.add_argument("--armature", help="armature object name (default: the first armature)")
    ap.add_argument("--chain", action="append", default=[], help="a,b,c root to tip (repeatable)")
    ap.add_argument("--root", action="append", default=[], help="root bone name, follows the first child (repeatable)")
    ap.add_argument("--preset", default="tail", choices=sorted(core.PRESETS))
    for k in ("stiffness", "damping", "gravity", "drag", "mass", "bend", "hit", "preroll", "max_speed", "teleport"):
        ap.add_argument("--" + k.replace("_", "-"), dest=k, type=float)
    ap.add_argument("--substeps", type=int)
    ap.add_argument("--collider", action="append", default=[], help="Bone:x,y,z:radius (bone-space offset, metres)")
    ap.add_argument("--start", type=int)
    ap.add_argument("--end", type=int)
    ap.add_argument("--save", help="save the .blend here when done")
    return ap.parse_args(argv)


def main(argv=None):
    a = _parse(argv if argv is not None else (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []))
    arm = bpy.data.objects[a.armature] if a.armature else next(o for o in bpy.data.objects if o.type == "ARMATURE")
    over = {k: getattr(a, k) for k in ("stiffness", "damping", "gravity", "drag", "mass", "bend", "hit",
                                        "preroll", "max_speed", "teleport", "substeps")}
    chains = [c.split(",") for c in a.chain] + [chain_from_root(arm, r) for r in a.root]
    if not chains:
        raise SystemExit("give --chain or --root")
    st = bake(arm, chains, core.resolve_params(a.preset, **over), [core.parse_collider(c) for c in a.collider],
              a.start, a.end)
    print("springbake:", st)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=a.save)
