"""V3: кадр мастера. python3 src/v3/render.py frame <t> out.png [--subs] [--half] | sheet out.png t1 t2 ... [--subs]
В финальном режиме отсутствие сцены или ресурса — ошибка (никаких заглушек)."""
from __future__ import annotations

import importlib
import os
import sys

import skia

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from v3 import edit as E  # noqa: E402
import v2.act as _act  # noqa: E402
from v3 import typo, device, common  # noqa: E402,F401  (common: единый телефон вместо Wd.phone)

# липсинк V2 читает реплики из своей таблицы — подменяем на таблицу V3 (те же дубли, новые старты)
_act.CUES = {k: (v[0], v[1], v[2]) for k, v in E.CUES.items() if v[3] is None}
for k, v in E.CUES.items():
    if v[3] is not None:  # части L19b: липсинк не нужен (диктор за кадром)
        pass

W, H = E.W, E.H
SCENES = {
    "cold_open": "v3.sc_home", "tokto": "v3.sc_home", "message": "v3.sc_home", "notebook": "v3.sc_home", "send": "v3.sc_home",
    "tea": "v3.sc_home",
    "aigul": "v3.sc_aigul", "s1_pass": "v3.sc_aigul", "family": "v3.sc_aigul", "rsvp": "v3.sc_aigul", "table3": "v3.sc_aigul",
    "panel120": "v3.sc_panel", "bakyt": "v3.sc_panel", "nurgul": "v3.sc_panel",
    "wedding": "v3.sc_finale", "guest": "v3.sc_finale", "order": "v3.sc_finale", "final": "v3.sc_finale",
}
_fn = {}


def scene(name):
    if name not in _fn:
        _fn[name] = getattr(importlib.import_module(SCENES[name]), name)   # ImportError/AttributeError — ошибка сборки
    return _fn[name]


def shot_at(g):
    for name, a, b in E.SHOTS:
        if a <= g < b:
            return name, a, b
    name, a, b = E.SHOTS[-1]
    return name, a, b


def draw_frame(cv, g, subs=False):
    name, a, b = shot_at(g)
    device.CTX["shot"], device.CTX["t"] = name, g
    cv.save()
    zones = scene(name)(cv, g - a, g) or {}
    cv.restore()
    # strong/hint — часть графической драматургии (есть и в чистой версии); dialog — только во вшитой
    typo.draw_all(cv, g, kinds=("strong", "hint") + (("dialog",) if subs else ()), zones=zones if isinstance(zones, dict) else None)


def render_range(f0, f1, out_clean, out_subs, log_path=None, crf=10):
    """Один проход: чистый кадр (сцена + strong/hint) → в out_clean; поверх — диалоговые титры → в out_subs.
    log_path: геометрический лог каждого продуктового кадра и касаний (QA)."""
    import json
    import subprocess
    import numpy as np
    from v3 import common as K

    def enc(out):
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(E.FPS),
               "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
               "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", out]
        return subprocess.Popen(cmd, stdin=subprocess.PIPE)
    pc, ps = enc(out_clean), enc(out_subs)
    s = skia.Surface(W, H)
    cv = s.getCanvas()
    buf = np.empty((H, W, 4), np.uint8)
    info = skia.ImageInfo.Make(W, H, skia.kRGBA_8888_ColorType, skia.kPremul_AlphaType)
    device.LOG_ON[0] = log_path is not None
    device.LOG.clear(); K.TAPS.clear()          # процесс пула переиспользуется — лог только этого фрагмента
    for f in range(f0, f1):
        g = f / E.FPS
        cv.clear(skia.ColorBLACK)
        name, a, b = shot_at(g)
        device.CTX["shot"], device.CTX["t"] = name, g
        cv.save()
        zones = scene(name)(cv, g - a, g) or {}
        cv.restore()
        typo.draw_all(cv, g, kinds=("strong", "hint"))
        s.makeImageSnapshot().readPixels(info, buf, W * 4)
        pc.stdin.write(buf.tobytes())
        typo.draw_all(cv, g, kinds=("dialog",), zones=zones if isinstance(zones, dict) else None)
        s.makeImageSnapshot().readPixels(info, buf, W * 4)
        ps.stdin.write(buf.tobytes())
    for p in (pc, ps):
        p.stdin.close(); p.wait()
    if log_path:
        json.dump(dict(device=device.LOG, taps=K.TAPS), open(log_path, "w"), ensure_ascii=False)
    return out_clean


def render_png(g, out, subs=False, half=False):
    s = skia.Surface(W, H)
    cv = s.getCanvas()
    cv.clear(skia.ColorBLACK)
    draw_frame(cv, g, subs)
    img = s.makeImageSnapshot()
    if half:
        s2 = skia.Surface(W // 2, H // 2)
        s2.getCanvas().drawImageRect(img, skia.Rect.MakeWH(W // 2, H // 2), skia.SamplingOptions(skia.FilterMode.kLinear))
        img = s2.makeImageSnapshot()
    img.save(out, skia.kPNG)


def sheet(out, times, subs=False, scale=0.3, cols=6):
    w, h = int(W * scale), int(H * scale)
    rows = (len(times) + cols - 1) // cols
    S = skia.Surface(w * cols, h * rows)
    c = S.getCanvas()
    c.clear(skia.ColorBLACK)
    from engine.ink import font
    for i, t in enumerate(times):
        s = skia.Surface(W, H)
        cv = s.getCanvas()
        cv.clear(skia.ColorBLACK)
        draw_frame(cv, t, subs)
        x, y = (i % cols) * w, (i // cols) * h
        c.drawImageRect(s.makeImageSnapshot(), skia.Rect.MakeXYWH(x, y, w, h), skia.SamplingOptions(skia.FilterMode.kLinear))
        p = skia.Paint(Color=skia.ColorRED)
        c.drawString(f"{t:.2f}", x + 6, y + 26, font("Bold", 24), p)
    S.makeImageSnapshot().save(out, skia.kPNG)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "frame":
        render_png(float(a[1]), a[2], "--subs" in a, "--half" in a)
    elif a[0] == "sheet":
        ts = [float(x) for x in a[2:] if not x.startswith("--")]
        sheet(a[1], ts, "--subs" in a)
