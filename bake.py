"""Command-line entry for Blender:
    blender -b scene.blend --factory-startup -P bake.py -- --armature Rig --root r1 --preset rope --save out.blend
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from springbake import blender  # noqa: E402

blender.main()
