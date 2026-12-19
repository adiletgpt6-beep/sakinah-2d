"""V2: базовые инструменты рисунка — сплайны, перо с профилем толщины, светотень вырезанием, rim-свет."""
from __future__ import annotations

import math

import numpy as np
import skia

from engine.ink import C, catmull, paint, mix  # noqa: F401

INK = "#1F1A2B"


def P(points, closed=True, smooth=True, steps=10):
    pts = catmull(points, closed, steps) if smooth and len(points) > 2 else [tuple(p) for p in points]
    p = skia.Path()
    if not pts:
        return p
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def fillp(cv, path, color, a=1.0):
    cv.drawPath(path, paint(color, a))


def op(a, b, kind="diff"):
    k = {"diff": skia.PathOp.kDifference_PathOp, "and": skia.PathOp.kIntersect_PathOp,
         "or": skia.PathOp.kUnion_PathOp, "xor": skia.PathOp.kXOR_PathOp}[kind]
    r = skia.Op(a, b, k)
    return r if r is not None else skia.Path()


def shifted(path, dx, dy):
    q = skia.Path(path)
    q.offset(dx, dy)
    return q


def crescent(path, dx, dy):
    """Часть фигуры, не покрытая её копией, сдвинутой на (dx, dy) — тень/блик вдоль края."""
    return op(path, shifted(path, dx, dy), "diff")


def stroke(cv, points, w=3.0, color=INK, closed=False, profile=None, a=1.0, smooth=True, steps=8, cap=0.18, caps=None):
    """Перо: ширина по длине задаётся профилем [(s, k), ...] (s 0..1); по умолчанию сужение на концах."""
    pts = catmull(points, closed, steps) if smooth and len(points) > 2 else [tuple(p) for p in points]
    if closed:
        pts = pts + [pts[0]]
    if len(pts) < 2:
        return
    arr = np.array(pts, float)
    seg = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    L = seg.sum()
    if L < 1e-4:
        return
    s = np.concatenate([[0], np.cumsum(seg)]) / L
    if profile is None:
        if closed:
            k = np.ones_like(s)
        else:
            k = np.clip(np.minimum(s / cap, (1 - s) / cap), 0, 1) ** 0.6 * 0.9 + 0.1
    else:
        ps = np.array([q[0] for q in profile]); pk = np.array([q[1] for q in profile])
        k = np.interp(s, ps, pk)
    d = np.gradient(arr, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    hw = (w * k / 2)[:, None]
    left = arr + n * hw
    right = arr - n * hw
    path = skia.Path()
    path.moveTo(*left[0])
    for q in left[1:]:
        path.lineTo(*q)
    for q in right[::-1]:
        path.lineTo(*q)
    path.close()
    cv.drawPath(path, paint(color, a))
    # круглые концы для толстых линий
    if caps is False:
        return
    if not closed and (caps or w * k[0] > 1.5):
        cv.drawCircle(*arr[0], w * k[0] / 2, paint(color, a))
    if not closed and (caps or w * k[-1] > 1.5):
        cv.drawCircle(*arr[-1], w * k[-1] / 2, paint(color, a))


def outline(cv, path, w, color=INK, a=1.0):
    p = paint(color, a)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    cv.drawPath(path, p)


def clip_draw(cv, clip, fn):
    cv.save()
    cv.clipPath(clip, skia.ClipOp.kIntersect, True)
    fn()
    cv.restore()


def lerp(a, b, t):
    return a + (b - a) * t


def lerp2(p, q, t):
    return (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)


def rot(p, ang, c=(0, 0)):
    ca, sa = math.cos(ang), math.sin(ang)
    x, y = p[0] - c[0], p[1] - c[1]
    return (c[0] + x * ca - y * sa, c[1] + x * sa + y * ca)


def bez(p0, p1, p2, p3, n=12):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return out


def qbez(p0, p1, p2, n=10):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0], u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def soft_shadow(cv, path, color="#000000", a=0.25, sigma=8, dx=0, dy=0):
    p = paint(color, a)
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma))
    cv.drawPath(shifted(path, dx, dy), p)


def glow(cv, x, y, r, color, a=0.5):
    sh = skia.GradientShader.MakeRadial((x, y), r, [C(color, a), C(color, 0)])
    cv.drawCircle(x, y, r, skia.Paint(AntiAlias=True, Shader=sh))


def hatch_in(cv, clip, angle=35, gap=6.0, w=1.0, color=INK, a=0.35, seed=1):
    """Тонкая штриховка внутри clip (как ручная тень в референсе)."""
    b = clip.getBounds()
    if b.isEmpty():
        return
    cv.save()
    cv.clipPath(clip, skia.ClipOp.kIntersect, True)
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    cx, cy = b.centerX(), b.centerY()
    R = math.hypot(b.width(), b.height()) / 2 + gap
    pnt = paint(color, a)
    pnt.setStyle(skia.Paint.kStroke_Style)
    pnt.setStrokeWidth(w)
    pnt.setStrokeCap(skia.Paint.kRound_Cap)
    k = -R
    i = 0
    while k < R:
        j = ((math.sin(i * 12.9898 + seed * 78.233) * 43758.5453) % 1) * 0.6 + 0.2
        x0, y0 = cx + k * -sa - R * ca * j, cy + k * ca - R * sa * j
        x1, y1 = cx + k * -sa + R * ca * (1 - j * 0.5), cy + k * ca + R * sa * (1 - j * 0.5)
        cv.drawLine(x0, y0, x1, y1, pnt)
        k += gap
        i += 1
    cv.restore()
