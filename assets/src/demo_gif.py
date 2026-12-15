"""Joins the Blender frames from analysis/render_demo.py (out/g*.png) into assets/demo.gif."""
import pathlib, shutil, subprocess, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
FFMPEG = shutil.which("ffmpeg") or r"C:\ffmpeg\ffmpeg.exe"
out = ROOT / "assets" / "demo.gif"
frames = sorted((ROOT / "out").glob("g*.png"))
with tempfile.TemporaryDirectory() as tmp:
    lst = pathlib.Path(tmp) / "frames.txt"
    lst.write_text("".join(f"file '{f.as_posix()}'\nduration {1 / 12:.5f}\n" for f in frames), encoding="utf8")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", "split[a][b];[a]palettegen=max_colors=128:stats_mode=diff[p];[b][p]paletteuse=dither=sierra2_4a:diff_mode=rectangle",
                    "-loop", "0", str(out)], check=True)
print("wrote", out, out.stat().st_size // 1024, "KB,", len(frames), "frames")
