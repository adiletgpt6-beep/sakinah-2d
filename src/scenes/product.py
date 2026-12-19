"""Реальный интерфейс: приглашение S1 (S07) и панель клиента (S10–S12). Кадры — запись локальной
сборки с фикстурами (см. docs/product-check.md). Поверх — только рисованные выделения/палец."""
from __future__ import annotations

import math

import skia

from characters.body import hand
from characters.cast import AIGUL, AIDANA
from engine.anim import back_out, clamp, ease_in_out, ease_out, win
from engine.ink import C, INK, fill, paint, radial, rrect
from scenes.common import caption, css_to_full, frame, fullscreen, ink_circle, pill, seq, tap_ring

BG = "#213D78"


def backdrop(cv, t, col=BG, glow="#F3B565"):
    cv.clear(C(col))
    radial(cv, 540, 300, 1100, glow, 0.25, skia.BlendMode.kScreen)
    radial(cv, 540, 1700, 900, "#C65D54", 0.18, skia.BlendMode.kScreen)


def thumb(cv, x, y, skin, skin_sh, a=1.0, angle=-115, scale=300):
    """Большой палец/кисть снизу справа, касающаяся экрана (кончик указательного в (x, y))."""
    from characters.body import hand_tip
    wr = (x + 150, y + 330)
    tip = hand_tip(wr, angle, scale, "point", 1)
    dx, dy = x - tip[0], y - tip[1]
    hand(cv, (wr[0] + dx, wr[1] + dy), angle, scale, "point", side=1, skin=skin, skin_sh=skin_sh, lw=3.4)


# ------------------------------------------------------------------ S07
def s07(cv, t, g):
    """Имена → дата → место. t: 0–8.7"""
    from scenes.aigul import aigul_insert
    if 5.5 <= t < 6.6:
        return aigul_insert(cv, t - 5.5, g, mood="moved")
    segs = [(0.0, 0.8, 262, 281), (0.8, 2.2, 321, 357), (2.2, 3.6, 357, 391), (3.6, 4.9, 420, 461), (4.9, 6.0, 461, 494), (6.0, 99, 494, None)]
    idx = seq(t, segs)
    backdrop(cv, t)
    z = 1.0 + 0.03 * math.sin(t * 0.5)
    rect = fullscreen(cv, "s1", idx, zoom=z)
    # палец скроллит на переходах
    for (a, b) in ((0.8, 2.2), (3.6, 4.9)):
        if a - 0.25 <= t < b + 0.2:
            u = ease_in_out(win(t, a, b))
            x, y = 820, 1500 - 520 * u
            thumb(cv, x, y, AIGUL.skin, AIGUL.skin_sh)
    # выделения: дата, место
    dp = css_to_full((196, 446), rect, z)
    ink_circle(cv, dp[0], dp[1], 430, 70, t, 2.45, 0.45, seed=31, t_out=3.6)
    vp = css_to_full((194, 290), rect, z)
    ink_circle(cv, vp[0], vp[1], 400, 150, t, 5.0, 0.5, seed=32)


# ------------------------------------------------------------------ S10
def s10(cv, t, g):
    """117 → 120: обновление панели, выноски. t: 0–8.2"""
    segs = [(0.0, 0.9, 30, 52), (0.9, 1.25, 61, 69), (1.25, 99, 69, 165)]
    idx = seq(t, segs)
    backdrop(cv, t)
    zin = ease_in_out(win(t, 1.6, 2.4))
    z = 1.0 + 0.22 * zin
    focus = (195, 360)
    rect = fullscreen(cv, "panel", idx, zoom=z, focus=focus)
    # тап по «Жаңыртуу»
    bp = css_to_full((77, 248), rect, z, focus)
    if t < 1.3:
        thumb(cv, bp[0], bp[1] + 40 * (1 - ease_out(win(t, 0.3, 0.9))), AIDANA.skin, AIDANA.skin_sh)
    tap_ring(cv, bp[0], bp[1], t, 0.9, "#213D78")
    # строка Айгүл эже (CSS ~ (195, 675))
    rp = css_to_full((195, 675), rect, z, focus)
    ink_circle(cv, rp[0], rp[1], 470 * z, 95 * z, t, 1.45, 0.5, seed=41)
    c46 = css_to_full((80, 335), rect, z, focus)
    c120 = css_to_full((195, 335), rect, z, focus)
    pill(cv, "+1 жооп", c46[0] + 20, c46[1] - 150, t, 3.8)
    pill(cv, "+3 конок", c120[0] + 160, c120[1] - 150, t, 5.6)
    caption(cv, "120 конок келерин ырастады", 540, 200, t, 6.4, None, size=76, maxw=980)


# ------------------------------------------------------------------ S11
def s11(cv, t, g):
    """Пара смотрит на 120 → поиск «Бакыт»: «Иш сапарда болом». t: 0–5.8"""
    if t < 1.8:
        from scenes.kitchen_close import couple_120
        return couple_120(cv, t, g)
    tt = t - 1.8
    segs = [(0.0, 1.0, 172, 203), (1.0, 99, 203, 296)]
    idx = seq(tt, segs)
    backdrop(cv, t)
    z = 1.0 + 0.12 * ease_in_out(win(tt, 1.0, 1.8))
    focus = (195, 700)
    rect = fullscreen(cv, "panel", idx, zoom=z, focus=focus)
    rp = css_to_full((195, 763), rect, z, focus)
    ink_circle(cv, rp[0], rp[1], 400 * z, 80 * z, tt, 1.6, 0.5, seed=51)


# ------------------------------------------------------------------ S12
def s12(cv, t, g):
    """Персональная ссылка для нового гостя: «Нургүл эже · Жооп жок». t: 0–5.0"""
    segs = [(0.0, 0.4, 320, 336), (0.4, 2.1, 337, 378), (2.1, 2.5, 378, 388), (2.5, 3.3, 388, 427), (3.3, 4.0, 427, 453), (4.0, 99, 453, 520)]
    idx = seq(t, segs)
    backdrop(cv, t)
    rect = fullscreen(cv, "panel", idx)
    if 1.6 <= t < 2.5:
        bp = css_to_full((195, 625), rect)
        thumb(cv, bp[0], bp[1] + 30 * (1 - ease_out(win(t, 1.6, 2.1))), AIDANA.skin, AIDANA.skin_sh)
    tap_ring(cv, *css_to_full((195, 625), rect), t, 2.1, "#213D78")
    np_ = css_to_full((195, 198), rect)
    ink_circle(cv, np_[0], np_[1], 480, 115, t, 4.15, 0.5, seed=61)
