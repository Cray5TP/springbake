"""Renders the demo: the same rope on the same moving hand, left without baking (rigid), right baked.
Blender, Cycles on CPU, tiny and short. Output goes to out/ (gitignored); build_assets.py makes the GIF from it.

    blender -b --factory-startup -P analysis/render_demo.py -- out
"""
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "examples")]
import rope_rig  # noqa: E402
from springbake import blender as sb, core  # noqa: E402

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(ROOT, "out"))
GIF_FRAMES = range(1, 97, 2)  # every second frame -> a 4 s GIF at 12 fps (the hand moves until frame 72)
STILLS = (10, 38, 49, 62)  # larger renders for the figure: the rigid rope is inside the ball at 10 and 38
SEG, NB, TOP, X0 = 0.2, 8, 2.0, 1.3

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(name, rgb, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1)
    bsdf.inputs["Roughness"].default_value = 0.55
    if emit:
        bsdf.inputs["Emission Color"].default_value = (*rgb, 1)
        bsdf.inputs["Emission Strength"].default_value = emit
    return m


def skinned(name, verts, faces, arm, weights, mat):
    """weights: {vertex index: [(bone name, weight)]}"""
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    groups = {}
    for vi, ws in weights.items():
        for bone, w in ws:
            g = groups.get(bone) or groups.setdefault(bone, ob.vertex_groups.new(name=bone))
            g.add([vi], w, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    return ob


def rope_mesh(arm, x0, chain, mat, r=0.035, sides=8):
    verts, faces, weights, rings = [], [], {}, NB * 2 + 1
    for k in range(rings):
        s = k / 2.0  # position along the rope in bone units
        z = TOP - s * SEG
        for a in range(sides):
            t = 2 * math.pi * a / sides
            verts.append((x0 + r * math.cos(t), r * math.sin(t), z))
            vi = len(verts) - 1
            i = int(s)
            if s == int(s) and 0 < s < NB:
                weights[vi] = [(chain[i - 1], 0.5), (chain[i], 0.5)]
            else:
                weights[vi] = [(chain[min(i, NB - 1)], 1.0)]
    for k in range(rings - 1):
        for a in range(sides):
            b = (a + 1) % sides
            faces.append((k * sides + a, k * sides + b, (k + 1) * sides + b, (k + 1) * sides + a))
    return skinned("rope", verts, faces, arm, weights, mat)


def block(name, arm, bone, c, size, mat):
    cx, cy, cz = c
    sx, sy, sz = size
    v = [(cx + dx * sx, cy + dy * sy, cz + dz * sz) for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return skinned(name, v, f, arm, {i: [(bone, 1.0)] for i in range(8)}, mat)


def ball_mesh(arm, c, r, mat):
    bm = bpy.data.meshes.new("ball")
    import bmesh
    b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=16, radius=r)
    for v in b.verts:
        v.co += Vector(c)
    b.to_mesh(bm)
    b.free()
    for p in bm.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("ball", bm)
    sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


def label(text, x, z, mat, size=0.2):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.align_x, cu.size = text, "CENTER", size
    ob = bpy.data.objects.new("label", cu)
    sc.collection.objects.link(ob)
    ob.location, ob.rotation_euler = (x, -0.5, z), (math.pi / 2, 0, 0)
    ob.data.materials.append(mat)


grey, orange = material("rigid", (0.35, 0.40, 0.48)), material("baked", (0.91, 0.40, 0.14))
gold, dark = material("ball", (0.82, 0.56, 0.02)), material("hand", (0.12, 0.13, 0.15))
white = material("white", (0.93, 0.93, 0.93), emit=3.0)

rigs = []
for x0, mat, text in ((-X0, grey, "no bake (rigid)"), (X0, orange, "baked with springbake")):
    arm = rope_rig.build(name=f"Rig{x0}", x0=x0)
    chain = rope_rig.chains(arm)[0]
    rope_mesh(arm, x0, chain, mat)
    block("hand", arm, "Hand", (x0, 0, TOP + 0.1), (0.12, 0.08, 0.1), dark)
    ball_mesh(arm, (x0 + 0.45, 0, 1.1), 0.18, gold)
    label(text, x0, 2.85, white)
    rigs.append((arm, chain))
sb.bake(rigs[1][0], [rigs[1][1]], core.resolve_params("rope"), [("Ball", (0, 0, 0), 0.18)])
# camera, light, world, render settings
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
sc.collection.objects.link(cam)
cam.data.type, cam.data.ortho_scale = "ORTHO", 6.2
cam.location, cam.rotation_euler = (0, -8, 1.4), (math.pi / 2, 0, 0)
sc.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = (math.radians(55), math.radians(15), math.radians(-25))
sc.collection.objects.link(sun)
sc.world = bpy.data.worlds.new("w")
sc.world.use_nodes = True
bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.012, 0.013, 0.016, 1)
bg.inputs["Strength"].default_value = 1.0
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"  # explicit: the GPU stays free
sc.cycles.use_denoising = False
sc.render.image_settings.file_format = "PNG"
sc.render.film_transparent = False
sc.view_settings.view_transform = "Standard"
sc.render.fps = 24

os.makedirs(OUT, exist_ok=True)


def shoot(frames, w, h, samples, prefix):
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.cycles.samples = samples
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, f"{prefix}{f:04d}.png")
        bpy.ops.render.render(write_still=True)


shoot(GIF_FRAMES, 480, 270, 20, "g")
shoot(STILLS, 960, 540, 48, "s")
print("rendered", len(list(GIF_FRAMES)), "gif frames and", len(STILLS), "stills to", OUT)
