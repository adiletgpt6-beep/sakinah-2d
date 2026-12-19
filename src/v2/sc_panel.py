"""V2: панель жениха и невесты (реальная запись): S11 117→120, S12 отказ Бакыта, S13 личная ссылка для Нургүл."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, paint, font
from v2.draw import INK, P, fillp, stroke, outline, glow
from v2 import world as Wd
from v2.world import rr, W, H
from v2 import cap, ui
from v2.cast import ALL
from v2.sc_kitchen import kitchen_listen

PN = "panel"


def _bg(cv, g):
    Wd.kitchen_bg(cv, g, focus_blur=16, warmth=0.5)


def _ring(cv, x, y, t, t0, col="#FFFFFF"):
    if t0 <= t < t0 + 0.45:
        k = (t - t0) / 0.45
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - k) + 1, Color=C(col, 0.9 * (1 - k)))
        cv.drawCircle(x, y, 24 + 70 * k, p)


def _box(cv, to, a, b, alpha, col="#2E7D4F", w=7, r=26):
    x0, y0 = to(a); x1, y1 = to(b)
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, Color=C(col, alpha))
    cv.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), r, r, p)


def _tag(cv, text, x, y, t, t0, col="#2E7D4F", size=50):
    if t < t0:
        return
    u = back_out(clamp((t - t0) / 0.3), 1.8)
    a = clamp((t - t0) / 0.12)
    f = font("Black", size)
    w = f.measureText(text) + size * 0.9
    h = size * 1.5
    cv.save()
    cv.translate(x, y)
    cv.scale(0.6 + 0.4 * u, 0.6 + 0.4 * u)
    b = rr(-w / 2, -h / 2, w, h, h / 2)
    fillp(cv, b, "#FFFFFF", a)
    outline(cv, b, 4, col, a)
    cv.drawString(text, -f.measureText(text) / 2, size * 0.36, f, paint(col, a))
    cv.restore()


# ====================================================================================== S11
def panel120(cv, t, g):
    """117 → «Жаңыртуу» → строка эже «Келет · 3 киши» → 1 жооп / 3 конок → 120 (держим ~2.7 с; «жыйырма» на 49.63)."""
    if t < 0.9:
        return kitchen_listen(cv, t, g, "panel")
    u = t - 0.9
    _bg(cv, g)
    idx = cap.seq(u, [(0, 0.55, 58, 60), (0.55, 0.62, 61, 61), (0.62, 1.6, 62, 110), (1.6, 5.4, 110, 130)])
    # фокус: шапка со статистикой → строка эже → итог
    if u < 1.0:
        fy, sc = 260, 2.5
    elif u < 2.85:
        k = ease_in_out(clamp((u - 1.0) / 0.4))
        fy, sc = lerp(260, 600, k), 2.4
    else:
        k = ease_in_out(clamp((u - 2.85) / 0.45))
        fy, sc = lerp(600, 330, k), lerp(2.4, 3.2, k)
    to = cap.big(cv, PN, idx, scale=sc, focus=(195, fy), center=(495, 760))
    sk = ALL["azamat"]
    if 0.2 < u < 0.9:
        px, py = to((77, 248))
        cap.thumb(cv, px + 10, py + 12, sk.skin, sk.skin_sh, press=1.0 if 0.5 < u < 0.65 else 0.0, scale=1.05)
    rx, ry = to((77, 248))
    _ring(cv, rx, ry, u, 0.55)
    if 1.2 < u < 3.0:
        a = clamp((u - 1.2) / 0.2) * (1 - clamp((u - 2.8) / 0.2))
        _box(cv, to, (10, 612), (380, 702), a)
        x1, y1 = to((300, 612))
        _tag(cv, "1 жооп", 300, y1 - 70, u, 1.45, "#7A3B62")
        _tag(cv, "3 конок", 690, y1 - 70, u, 2.1, "#2E7D4F")
    if u > 3.2:
        a = ease_out(clamp((u - 3.2) / 0.3))
        _box(cv, to, (134, 284), (257, 370), a, w=8, r=20)


# ====================================================================================== S12
def bakyt(cv, t, g):
    """Азамат спрашивает → Айдана находит Бакыта: «Келбейт», причина «Иш сапарда болом»."""
    if t < 2.3:
        return kitchen_listen(cv, t, g, "ask")
    u = t - 2.3
    _bg(cv, g)
    idx = cap.seq(u, [(0, 0.6, 186, 203), (0.6, 3.0, 205, 250)])
    k = ease_in_out(clamp((u - 0.5) / 0.5))
    to = cap.big(cv, PN, idx, scale=lerp(2.4, 2.8, k), focus=(195, lerp(500, 690, k)), center=(495, 760))
    if u > 1.0:
        a = ease_out(clamp((u - 1.0) / 0.3))
        _box(cv, to, (28, 718), (362, 790), a, col="#B03A48")


# ====================================================================================== S13
def nurgul(cv, t, g):
    """Готовая карточка «Нургүл эже · Жеке шилтеме · Жооп жок» с кнопкой «Шилтемени көчүрүү» — без ввода в форму."""
    _bg(cv, g)
    idx = cap.seq(t, [(0, 0.7, 384, 400), (0.7, 1.5, 427, 453), (1.5, 3.7, 470, 500)])
    if t < 0.7:
        to = cap.big(cv, PN, idx, scale=2.4, focus=(195, 700), center=(495, 760))
        return
    k = ease_in_out(clamp((t - 1.2) / 0.5))
    to = cap.big(cv, PN, idx, scale=lerp(2.4, 2.8, k), focus=(195, lerp(400, 240, k)), center=(495, 760))
    if t > 1.6:
        a = ease_out(clamp((t - 1.6) / 0.3))
        _box(cv, to, (16, 148), (374, 296), a, col="#7A3B62")
