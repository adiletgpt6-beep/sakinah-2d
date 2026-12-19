"""V2: кадр мастер-таймлайна. python3 src/v2/render.py frame <t> out.png [--subs]"""
from __future__ import annotations

import importlib
import os
import sys

import skia

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.anim import clamp  # noqa: E402
from engine.ink import paper_overlay  # noqa: E402
from v2.edit import SHOTS, SUBS, CUES, SUB_X, SUB_Y, DURATION, FPS  # noqa: E402
from v2 import lipsync, ui  # noqa: E402

W, H = 1080, 1920

SCENES = {
    "cold_open": "v2.sc_kitchen", "kitchen_stop": "v2.sc_kitchen", "chat": "v2.sc_kitchen", "notebook": "v2.sc_kitchen",
    "seal_send": "v2.sc_kitchen", "restaurant_tea": "v2.sc_kitchen",
    "aigul_open": "v2.sc_aigul", "s1_details": "v2.sc_aigul", "aigul_family": "v2.sc_aigul", "rsvp": "v2.sc_aigul", "table3": "v2.sc_aigul",
    "panel120": "v2.sc_panel", "bakyt": "v2.sc_panel", "nurgul": "v2.sc_panel",
    "wedding": "v2.sc_finale", "guest_ask": "v2.sc_finale", "ig_to_wa": "v2.sc_finale", "final_card": "v2.sc_finale",
}
_fn = {}


def scene(name):
    if name not in _fn:
        try:
            _fn[name] = getattr(importlib.import_module(SCENES[name]), name)
        except (ImportError, AttributeError) as e:
            print("placeholder", name, e, file=sys.stderr)
            _fn[name] = None
    return _fn[name]


def shot_at(g):
    for sh in SHOTS:
        if sh[1] <= g < sh[2]:
            return sh
    return SHOTS[-1]


def sub_events():
    out = []
    for lid, text, a, b in SUBS:
        t0, spk, take = CUES[lid]
        d = lipsync.duration(take)
        out.append((t0 + a, t0 + (b if b is not None else d) + 0.12, text))
    return out


def draw_frame(cv, g, subs=False):
    sid, a, b, name = shot_at(g)
    cv.clear(0xFF1E1A2E)
    fn = scene(name)
    cv.save()
    if fn is None:
        ui.title(cv, f"{sid} {name}", 540, 960, 1, 0)
    else:
        fn(cv, g - a, g)
    cv.restore()
    paper_overlay(cv, amount=0.07)
    # короткое затемнение-склейка только там, где оно смысловое
    if subs:
        for t0, t1, text in sub_events():
            if t0 <= g < t1:
                al = clamp((g - t0) / 0.08) * clamp((t1 - g) / 0.08)
                ui.subtitle(cv, text, SUB_X, SUB_Y.get(sid, 1440), al)


def render_png(g, out, subs=False, scale=1.0):
    s = skia.Surface(int(W * scale), int(H * scale))
    cv = s.getCanvas()
    cv.scale(scale, scale)
    draw_frame(cv, g, subs)
    s.makeImageSnapshot().save(out, skia.kPNG)


if __name__ == "__main__":
    if sys.argv[1] == "frame":
        render_png(float(sys.argv[2]), sys.argv[3], "--subs" in sys.argv, 0.5 if "--half" in sys.argv else 1.0)
    elif sys.argv[1] == "sheet":
        # sheet out.png t1 t2 ...
        out = sys.argv[2]
        ts = [float(x) for x in sys.argv[3:] if not x.startswith("--")]
        sc = 0.3
        cols = min(6, len(ts))
        rows = (len(ts) + cols - 1) // cols
        S = skia.Surface(int(W * sc * cols), int(H * sc * rows))
        c = S.getCanvas()
        for i, g in enumerate(ts):
            c.save()
            c.translate((i % cols) * W * sc, (i // cols) * H * sc)
            c.scale(sc, sc)
            c.clipRect(skia.Rect.MakeWH(W, H))
            draw_frame(c, g, "--subs" in sys.argv)
            c.restore()
        S.makeImageSnapshot().save(out, skia.kPNG)


def render_range(f0, f1, out, subs=False, crf=10):
    import subprocess
    import numpy as np
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    s = skia.Surface(W, H)
    cv = s.getCanvas()
    buf = np.empty((H, W, 4), np.uint8)
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    for f in range(f0, f1):
        cv.save()
        draw_frame(cv, f / FPS, subs)
        cv.restore()
        s.makeImageSnapshot().readPixels(info, buf, W * 4)
        p.stdin.write(buf.tobytes())
    p.stdin.close()
    p.wait()
    return out
