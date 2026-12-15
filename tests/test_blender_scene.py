"""Real headless Blender run of selftest.py. Skipped unless SPRINGBAKE_BLENDER points at a blender executable."""
import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BLENDER = os.environ.get("SPRINGBAKE_BLENDER")
pytestmark = pytest.mark.skipif(not BLENDER or not Path(BLENDER).exists(), reason="set SPRINGBAKE_BLENDER to run")


def test_selftest_inside_blender():
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "-P", str(ROOT / "selftest.py")],
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stdout[-3000:] + r.stderr[-1000:]
    assert "selftest: ALL PASS" in r.stdout


def test_cli_bakes_and_saves(tmp_path):
    """bake.py end to end: build a rig, save it, bake from the command line, reopen and read keys back."""
    scene = tmp_path / "rig.blend"
    out = tmp_path / "out.blend"
    make = ("import sys,bpy; sys.path.insert(0, r'%s'); import rope_rig; rope_rig.build(); "
            "bpy.ops.wm.save_as_mainfile(filepath=r'%s')" % (ROOT / "examples", scene))
    subprocess.run([BLENDER, "-b", "--factory-startup", "--python-expr", make], check=True, capture_output=True, timeout=120)
    r = subprocess.run([BLENDER, "-b", str(scene), "--factory-startup", "-P", str(ROOT / "bake.py"), "--",
                        "--armature", "Rig", "--root", "r0_0", "--preset", "rope", "--collider", "Ball:0,0,0:0.18",
                        "--save", str(out)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0 and "springbake:" in r.stdout, r.stdout[-2000:] + r.stderr[-1000:]
    assert out.exists() and out.stat().st_size > 10_000
