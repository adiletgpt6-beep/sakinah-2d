"""V2: вывод настоящих экранных записей (S1, панель, каталог) — без перерисовки содержимого."""
from __future__ import annotations

import json
import os
from functools import lru_cache

import skia

from engine.ink import paint
from v2.draw import INK, outline, fillp
from v2.world import rr

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAP = os.path.join(ROOT, "build", "capture")
CSS_W, CSS_H = 390, 844
SAMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())


@lru_cache(maxsize=4)
def marks(name):
    return json.load(open(os.path.join(CAP, name, "marks24.json")))["marks"]


@lru_cache(maxsize=4)
def count(name):
    return len([f for f in os.listdir(os.path.join(CAP, name, "f24")) if f.endswith(".jpg")])


@lru_cache(maxsize=24)
def frame(name, idx):
    idx = int(max(0, min(idx, count(name) - 1)))
    return skia.Image.open(os.path.join(CAP, name, "f24", f"{idx:05d}.jpg"))


def seq(t, segs):
    """segs = [(t0, t1, f0, f1|None)] → номер кадра записи (линейно; None — стоп-кадр)."""
    for (t0, t1, f0, f1) in segs:
        if t0 <= t < t1:
            if f1 is None:
                return f0
            return round(f0 + (f1 - f0) * (t - t0) / (t1 - t0))
    last = segs[-1]
    return last[3] if last[3] is not None else last[2]


def screen(name, idx):
    img = frame(name, idx)

    def draw(cv, w, h):
        cv.drawImageRect(img, skia.Rect.MakeWH(w, h), SAMP, skia.Paint(AntiAlias=True))
    return draw


WIN = (60, 150, 930, 1330)   # окно для крупного экрана: ниже — полоса под субтитры (не на цифрах и кнопках)


def big(cv, name, idx, scale=2.4, focus=(195, 422), center=(495, 900), bezel=True, a=1.0, idx2=None, mix_t=0.0, win=WIN):
    """Экран записи крупно: точка focus (CSS) — в center кадра; 1 CSS px = scale пикселей кадра.
    Возвращает функцию CSS→кадр."""
    x0 = center[0] - focus[0] * scale
    y0 = center[1] - focus[1] * scale
    w, h = CSS_W * scale, CSS_H * scale
    r = 44 * scale / 2.6
    scr = rr(x0, y0, w, h, r)
    if bezel:
        b = rr(x0 - 16 * scale / 2.6, y0 - 16 * scale / 2.6, w + 32 * scale / 2.6, h + 32 * scale / 2.6, r + 14 * scale / 2.6)
    if win is not None:
        wp = rr(win[0], win[1], win[2] - win[0], win[3] - win[1], 40)
        scr = skia.Op(scr, wp, skia.PathOp.kIntersect_PathOp) or scr
        if bezel:
            b = skia.Op(b, rr(win[0] - 12, win[1] - 12, win[2] - win[0] + 24, win[3] - win[1] + 24, 50), skia.PathOp.kIntersect_PathOp) or b
    if bezel:
        sh = skia.Path(b)
        sh.offset(8, 16)
        fillp(cv, sh, "#000000", 0.3 * a)
        fillp(cv, b, "#15121C", a)
    cv.save()
    cv.clipPath(scr, skia.ClipOp.kIntersect, True)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(a)
    cv.drawImageRect(frame(name, idx), skia.Rect.MakeXYWH(x0, y0, w, h), SAMP, p)
    if idx2 is not None and mix_t > 0:
        p2 = skia.Paint(AntiAlias=True)
        p2.setAlphaf(a * mix_t)
        cv.drawImageRect(frame(name, idx2), skia.Rect.MakeXYWH(x0, y0, w, h), SAMP, p2)
    cv.restore()
    if bezel:
        outline(cv, b, 3, INK, a)
        if win is not None:
            outline(cv, scr, 2, INK, 0.6 * a)

    def to(pt):
        return (x0 + pt[0] * scale, y0 + pt[1] * scale)
    return to


class clip_win:
    """with cap.clip_win(cv): — пальцы и выноски не выходят за окно экрана (не ложатся на субтитры)."""
    def __init__(self, cv, win=WIN, pad=0):
        self.cv, self.win, self.pad = cv, win, pad

    def __enter__(self):
        self.cv.save()
        w = self.win
        self.cv.clipPath(rr(w[0] - self.pad, -100, w[2] - w[0] + 2 * self.pad, w[3] + self.pad + 100, 40), skia.ClipOp.kIntersect, True)

    def __exit__(self, *a):
        self.cv.restore()


def thumb(cv, *a, **k):
    from v2.world import thumb_tap
    with clip_win(cv):
        thumb_tap(cv, *a, **k)
