"""Synthetic test rig, built from code: a swinging "hand" bone, a rope of bones hanging from it, and a static
"ball" bone to use as a sphere collider. No assets, no characters. Run inside Blender.

    import rope_rig; arm = rope_rig.build()          # one rope, 8 bones of 0.2 m
    rope_rig.chains(arm)                             # [["r0_0", ..., "r0_7"]]
"""
import math

import bpy
from mathutils import Vector

FPS, FS, FE, MOVE_END = 24, 1, 144, 72  # the hand sweeps for 3 s, then stops and the rope settles
BALL = ("Ball", (0.0, 0.0, 0.0), 0.18)  # collider spec: bone, offset in bone space, radius (m)


def build(n_chains=1, n_bones=8, seg=0.2, x0=0.0, name="Rig", amp=0.5, speed=1.0):
    """Create the armature in the current scene and key the hand. `speed` scales the sweep frequency."""
    sc = bpy.context.scene
    sc.render.fps, sc.frame_start, sc.frame_end = FPS, FS, FE
    data = bpy.data.armatures.new(name + "Data")
    arm = bpy.data.objects.new(name, data)
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = data.edit_bones

    def bone(n, head, tail, parent=None, connect=False):
        b = eb.new(n)
        b.head, b.tail = Vector(head), Vector(tail)
        if parent:
            b.parent, b.use_connect = eb[parent], connect
        return b

    top = 2.0
    bone("Hand", (x0, 0, top), (x0, 0, top + 0.25))
    bone("Ball", (x0 + 0.45, 0, 1.1), (x0 + 0.45, 0, 1.2))
    for j in range(n_chains):
        y, prev = 0.06 * j, None
        for i in range(n_bones):
            z = top - seg * i
            bone(f"r{j}_{i}", (x0, y, z), (x0, y, z - seg), prev or "Hand", connect=prev is not None)
            prev = f"r{j}_{i}"
    bpy.ops.object.mode_set(mode="POSE")
    hand = arm.pose.bones["Hand"]
    hand.rotation_mode = "XYZ"
    for f in range(FS, FE + 1):
        t = (f - FS) / FPS
        k = MOVE_END - 12  # full motion until k, then a half-cosine fade to a stop at MOVE_END
        env = 1.0 if f <= k else (0.5 + 0.5 * math.cos(math.pi * (f - k) / 12) if f <= MOVE_END else 0.0)
        hand.location = (amp * env * math.sin(2 * math.pi * speed * t / 1.2), 0, 0.05 * env * math.sin(2 * math.pi * speed * t / 0.8))
        hand.rotation_euler = (0, 0.25 * env * math.sin(2 * math.pi * speed * t / 1.6), 0)
        hand.keyframe_insert("location", frame=f)
        hand.keyframe_insert("rotation_euler", frame=f)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm


def chains(arm):
    names = sorted(b.name for b in arm.data.bones if b.name.startswith("r"))
    out = {}
    for n in names:
        j, i = n[1:].split("_")
        out.setdefault(int(j), []).append((int(i), n))
    return [[n for _, n in sorted(v)] for _, v in sorted(out.items())]

