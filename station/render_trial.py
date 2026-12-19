"""Render the actual free-body wrist trial. Needs ffmpeg and EGL or a display."""

import subprocess
from engine import Hand, ROOT, mj
from PIL import Image

h = Hand()
out = ROOT.parent / "evidence"
out.mkdir(exist_ok=True)
h.m.vis.global_.offwidth = 800
h.m.vis.global_.offheight = 600
h.m.vis.headlight.ambient[:] = 0.49
cam = mj.MjvCamera()
cam.lookat[:] = [0, 0, 0.139]
cam.distance = 0.49
cam.azimuth = 123
cam.elevation = -15
with mj.Renderer(h.m, 600, 800) as renderer:
    proc = subprocess.Popen(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "800x600",
            "-framerate",
            "20",
            "-i",
            "-",
            "-vcodec",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out / "UniGrip_MuJoCo.mp4"),
        ],
        stdin=subprocess.PIPE,
    )
    for i in range(9000):
        h.step(True, False, True)
        if i % 50 == 0:
            renderer.update_scene(h.d, cam)
            rgb = renderer.render()
            proc.stdin.write(rgb.tobytes())
            if i in (100, 1350, 4500, 8800):
                Image.fromarray(rgb).save(out / f"frame{i}.png")
    proc.stdin.close()
    assert proc.wait() == 0
