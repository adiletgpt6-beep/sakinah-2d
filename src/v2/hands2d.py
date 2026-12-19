"""V2: авторские 2D-кисти для крупных вставок (вид сверху): ладонь на странице, указательный палец, хват карандаша,
хват телефона за края. Части пальцев уходят за предмет. Локальные координаты: запястье в (0, 0), кисть вдоль +x."""
from __future__ import annotations

import math

import skia

from engine.ink import mix, paint
from v2.draw import INK, P, fillp, crescent, stroke, outline, lerp2
from v2.world import rr, ell


def _cap(cv, p0, p1, w0, w1, skin, sh, nail=None, line=3.0, knuckles=(), shade=True):
    """Палец-капсула p0→p1 с сужением; ноготь у кончика (вид сверху)."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    L = math.hypot(dx, dy) or 1
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    pts = [(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2), (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2)]
    tip = [(p1[0] + nx * w1 / 2 * math.cos(a) + ux * w1 / 2 * math.sin(a), p1[1] + ny * w1 / 2 * math.cos(a) + uy * w1 / 2 * math.sin(a))
           for a in [i * math.pi / 8 for i in range(1, 8)]]
    pts += tip + [(p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2), (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)]
    path = P(pts, True, False)
    fillp(cv, path, skin)
    if shade:
        sp = P([(p0[0] - nx * w0 * 0.5, p0[1] - ny * w0 * 0.5), (p1[0] - nx * w1 * 0.5, p1[1] - ny * w1 * 0.5),
                (p1[0] - nx * w1 * 0.15, p1[1] - ny * w1 * 0.15), (p0[0] - nx * w0 * 0.2, p0[1] - ny * w0 * 0.2)], True, False)
        fillp(cv, sp, sh, 0.45)
    if nail:
        c = (p1[0] - ux * w1 * 0.28, p1[1] - uy * w1 * 0.28)
        nl = skia.Path()
        nl.addOval(skia.Rect.MakeXYWH(-w1 * 0.36, -w1 * 0.3, w1 * 0.72, w1 * 0.6))
        nl.transform(skia.Matrix.Translate(c[0], c[1]).preConcat(skia.Matrix.RotateRad(math.atan2(uy, ux))))
        fillp(cv, nl, nail, 0.9)
        outline(cv, nl, line * 0.4, mix(sh, INK, 0.4), 0.6)
    for k in knuckles:
        q = lerp2(p0, p1, k)
        ww = lerp_(w0, w1, k) * 0.32
        stroke(cv, [(q[0] - nx * ww, q[1] - ny * ww), (q[0] + nx * ww, q[1] + ny * ww)], line * 0.45, mix(sh, INK, 0.45), a=0.7, caps=True)
    outline(cv, path, line, INK)
    return path


def lerp_(a, b, t):
    return a + (b - a) * t


def flat(cv, x, y, ang, s, skin, sh, nail="#F2D3C4", side=1, line=3.0, spread=1.0):
    """Ладонь вниз, вид сверху (придерживает страницу). side=1 — правая (большой палец слева при ang=0 вверх?)."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(s, s * side)
    lw = line / s
    thumb = _cap(cv, (0.18, -0.26), (0.62, -0.62), 0.26, 0.19, skin, sh, nail, lw, knuckles=(0.55,))
    palm = P([(0.0, -0.28), (0.25, -0.34), (0.78, -0.36), (0.86, -0.1), (0.84, 0.2), (0.72, 0.34), (0.2, 0.32), (0.0, 0.24)], True)
    fillp(cv, palm, skin)
    fillp(cv, crescent(palm, 0.0, -0.05), sh, 0.35)
    outline(cv, palm, lw, INK)
    lens = [0.66, 0.74, 0.68, 0.52]
    for i, L in enumerate(lens):
        by = -0.27 + i * 0.19
        a = (i - 1.2) * 0.08 * spread
        p0 = (0.78, by)
        p1 = (0.78 + L * math.cos(a), by + L * math.sin(a))
        _cap(cv, p0, p1, 0.19 - 0.01 * i, 0.16 - 0.012 * i, skin, sh, nail, lw, knuckles=(0.35, 0.68))
    # костяшки
    for i in range(4):
        cv.drawCircle(0.76, -0.27 + i * 0.19, 0.035, paint(mix(skin, "#FFFFFF", 0.25), 0.7))
    cv.restore()


def point(cv, x, y, ang, s, skin, sh, nail="#F2D3C4", side=1, line=3.0, press=0.0):
    """Указательный палец вытянут (кончик — далеко по +x), остальные подогнуты."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(s, s * side)
    lw = line / s
    fist = P([(0.0, -0.26), (0.5, -0.32), (0.86, -0.24), (0.92, 0.05), (0.86, 0.3), (0.5, 0.36), (0.05, 0.28)], True)
    fillp(cv, fist, skin)
    fillp(cv, crescent(fist, 0, -0.05), sh, 0.35)
    outline(cv, fist, lw, INK)
    # подогнутые пальцы — костяшки-валики
    for i in range(3):
        cy = -0.04 + i * 0.13
        k = P([(0.82, cy - 0.06), (0.98, cy - 0.05), (1.0, cy + 0.05), (0.82, cy + 0.06)], True)
        fillp(cv, k, skin)
        outline(cv, k, lw * 0.8, INK)
    L = 0.78 - 0.05 * press
    _cap(cv, (0.82, -0.2), (0.82 + L, -0.22), 0.19, 0.155, skin, sh, nail, lw, knuckles=(0.35, 0.68))
    _cap(cv, (0.25, -0.3), (0.62, -0.42), 0.24, 0.18, skin, sh, nail, lw)
    cv.restore()
    m = skia.Matrix.Translate(x, y)
    m.preRotate(math.degrees(ang))
    m.preScale(s, s * side)
    tp = m.mapXY(0.82 + L + 0.07, -0.22)
    return (tp.x(), tp.y())


def pencil_grip(cv, x, y, ang, s, skin, sh, nail="#F2D3C4", line=3.0, pencil_fn=None):
    """Хват карандаша сверху: (x, y) — грифель. Карандаш идёт от грифеля по направлению ang (к торцу).
    Указательный палец лежит сверху на карандаше, большой — сбоку, средний — снизу (за карандашом)."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(s, s)
    lw = line / s
    # средний палец (под карандашом)
    _cap(cv, (0.55, 0.26), (0.17, 0.06), 0.18, 0.15, skin, sh, None, lw)
    if pencil_fn:
        cv.save()
        cv.rotate(math.degrees(-0.35))
        cv.scale(1 / s, 1 / s)
        pencil_fn(cv)
        cv.restore()
    # тыльная сторона кисти
    back = P([(0.45, -0.18), (0.85, -0.38), (1.35, -0.30), (1.55, 0.05), (1.35, 0.42), (0.85, 0.48), (0.5, 0.30)], True)
    fillp(cv, back, skin)
    fillp(cv, crescent(back, 0.05, -0.06), sh, 0.4)
    outline(cv, back, lw, INK)
    # подогнутые безымянный и мизинец — валики у края
    for i in range(2):
        k = P([(0.62 + i * 0.12, 0.36 + i * 0.06), (0.86 + i * 0.12, 0.42 + i * 0.07), (0.84 + i * 0.12, 0.55 + i * 0.07), (0.6 + i * 0.12, 0.5 + i * 0.06)], True)
        fillp(cv, k, skin)
        outline(cv, k, lw * 0.8, INK)
    # указательный — двумя фалангами по карандашу к грифелю
    _cap(cv, (0.95, -0.36), (0.52, -0.22), 0.2, 0.18, skin, sh, None, lw, knuckles=(0.5,))
    _cap(cv, (0.54, -0.22), (0.20, -0.10), 0.18, 0.16, skin, sh, nail, lw)
    # большой — сбоку, кончик у карандаша
    _cap(cv, (0.74, 0.20), (0.30, 0.02), 0.24, 0.19, skin, sh, nail, lw, knuckles=(0.5,))
    cv.restore()


def phone_grip(cv, rect_pts, skin, sh, nail="#F2D3C4", s=90.0, side=1, line=3.0, thumb_y=0.72, fingers_y=(0.45, 0.58, 0.70, 0.80)):
    """Кончики пальцев выглядывают из-за правого края телефона, большой палец — на левом крае.
    rect_pts: (left_x, top_y, right_x, bottom_y) экрана/корпуса в кадре."""
    lx, ty, rx, by = rect_pts
    h = by - ty
    if side < 0:
        lx, rx = rx, lx
    # пальцы обхватывают корпус сзади: рисуются ДО телефона (см. phone_fingers_back), здесь — только большой спереди
    yy = ty + h * thumb_y
    _cap(cv, (lx - side * s * 0.55, yy + s * 0.35), (lx + side * s * 0.10, yy - s * 0.05), s * 0.27, s * 0.21, skin, sh, nail, line, knuckles=(0.5,))


def phone_fingers_back(cv, rect_pts, skin, sh, s=90.0, side=1, line=3.0, fingers_y=(0.45, 0.58, 0.70, 0.80)):
    """Пальцы за телефоном: видны только сегменты, вышедшие за правый край (рисовать ДО корпуса)."""
    lx, ty, rx, by = rect_pts
    h = by - ty
    if side < 0:
        lx, rx = rx, lx
    for k, fy in enumerate(fingers_y):
        yy = ty + h * fy
        w = s * (0.21 - 0.014 * k)
        _cap(cv, (rx - side * s * 0.5, yy + s * 0.04), (rx + side * s * (0.13 - 0.015 * k), yy - s * 0.03), w * 1.05, w, skin, sh, None, line)
