"""Рендер кадра мастер-таймлайна и всего фильма (сегменты параллельно → ffmpeg)."""
from __future__ import annotations

import importlib
import os
import subprocess
import sys

import numpy as np
import skia

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine.ink import C, draw_text, font, paper_overlay  # noqa: E402
from timeline.edit import CUES, DURATION, FPS, SHOTS, SUBS  # noqa: E402

W, H = 1080, 1920

SCENE_MAP = {
    "kitchen_open": ("scenes.kitchen_shots", "s01"),
    "kitchen_calls": ("scenes.kitchen_shots", "s02"),
    "kitchen_chat": ("scenes.kitchen_close", "s03"),
    "kitchen_lists": ("scenes.kitchen_close", "s04"),
    "kitchen_circle": ("scenes.kitchen_close", "s05"),
    "aigul_open": ("scenes.aigul", "s06"),
    "s1_details": ("scenes.product", "s07"),
    "aigul_rsvp": ("scenes.aigul", "s08"),
    "chairs_to_panel": ("scenes.kitchen_close", "s09"),
    "panel_numbers": ("scenes.product", "s10"),
    "panel_bakyt": ("scenes.product", "s11"),
    "panel_personal": ("scenes.product", "s12"),
    "kitchen_final": ("scenes.kitchen_shots", "s13"),
    "hall_seats": ("scenes.finale", "s14"),
    "cta": ("scenes.finale", "s15"),
}

_cache = {}


def scene_fn(name):
    if name not in _cache:
        mod, fn = SCENE_MAP[name]
        try:
            _cache[name] = getattr(importlib.import_module(mod), fn)
        except (ImportError, AttributeError) as e:  # ещё не написано
            print("placeholder for", name, e, file=sys.stderr)
            _cache[name] = None
    return _cache[name]


def shot_at(g):
    for sid, a, b, name in SHOTS:
        if a <= g < b:
            return sid, a, b, name
    return SHOTS[-1]


def draw_frame(cv, g, subs=False):
    sid, a, b, name = shot_at(g)
    fn = scene_fn(name)
    cv.clear(C("#213D78"))
    if fn is None:
        draw_text(cv, f"{sid} {name}", 540, 960, font("Black", 60))
    else:
        cv.save()
        fn(cv, g - a, g)
        cv.restore()
    paper_overlay(cv, amount=0.10)
    if subs:
        from scenes.common import subtitle
        from engine.lipsync import duration
        # на экранах панели строка-акцент внизу — субтитры поднимаем в середину; на CTA текст уже на экране
        y = {"S10": 1010, "S12": 1250}.get(sid, 1640)
        if sid == "S11" and g - a >= 1.8:
            y = 830
        for lid, t0 in CUES.items():
            if lid == "L20":
                continue
            subtitle(cv, SUBS[lid], g, t0, t0 + duration(lid) + 0.15, y=y)


def render_frame(g, subs=False):
    s = skia.Surface(W, H)
    draw_frame(s.getCanvas(), g, subs)
    return s.makeImageSnapshot()


def render_range(f0, f1, out, subs=False, crf=10):
    """Отрендерить кадры [f0, f1) в видеофайл без потерь качества (промежуточный)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
           "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    s = skia.Surface(W, H)
    cv = s.getCanvas()
    buf = np.empty((H, W, 4), np.uint8)
    for f in range(f0, f1):
        draw_frame(cv, f / FPS, subs)
        img = s.makeImageSnapshot()
        img.readPixels(skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType), buf, W * 4)
        p.stdin.write(buf.tobytes())
    p.stdin.close()
    p.wait()
    return out


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="f0", type=float, default=0.0)
    ap.add_argument("--to", dest="f1", type=float, default=DURATION)
    ap.add_argument("--out", required=True)
    ap.add_argument("--subs", action="store_true")
    a = ap.parse_args()
    render_range(int(round(a.f0 * FPS)), int(round(a.f1 * FPS)), a.out, a.subs)
