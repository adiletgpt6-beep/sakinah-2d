"""Рисовальное ядро: живое перо переменной толщины, заливки со ступенями тени, штриховка, бумага.

Все случайности детерминированы (seed) и привязаны к материалу, а не к кадру,
поэтому контур не «кипит» от кадра к кадру.
"""
from __future__ import annotations

import math
import os
from functools import lru_cache

import numpy as np
import skia

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W, H = 1080, 1920
INK = 0xFF1E1A2E  # тёплая почти-чёрная тушь с фиолетовым оттенком


# ------------------------------------------------------------------ цвет
def C(hexstr: str, a: float = 1.0) -> int:
    h = hexstr.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return skia.Color(r, g, b, int(max(0, min(1, a)) * 255))


def mix(c1: str, c2: str, t: float) -> str:
    a = [int(c1.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    b = [int(c2.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{int(round(x + (y - x) * t)):02x}" for x, y in zip(a, b))


def paint(color, a=1.0, aa=True, blend=None):
    p = skia.Paint(AntiAlias=aa)
    p.setColor(C(color, a) if isinstance(color, str) else color)
    if blend is not None:
        p.setBlendMode(blend)
    return p


# ------------------------------------------------------------------ шум
def hash01(*xs) -> float:
    v = 0
    for x in xs:
        v = (v * 1000003 + int(x * 9973 + 7919)) & 0xFFFFFFFF
    v ^= v >> 13
    v = (v * 0x5BD1E995) & 0xFFFFFFFF
    v ^= v >> 15
    return (v & 0xFFFFFF) / float(0xFFFFFF)


def vnoise(x: float, seed: int = 0) -> float:
    """Гладкий 1D value-noise в [-1, 1]."""
    i = math.floor(x)
    f = x - i
    a, b = hash01(i, seed), hash01(i + 1, seed)
    u = f * f * (3 - 2 * f)
    return (a + (b - a) * u) * 2 - 1


# ------------------------------------------------------------------ сплайны
def catmull(points, closed=False, steps=10):
    """Catmull-Rom через точки → плотная полилиния."""
    pts = [tuple(p) for p in points]
    n = len(pts)
    if n < 3:
        return pts
    out = []
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if closed else pts[max(i - 1, 0)]
        p1 = pts[i]
        p2 = pts[(i + 1) % n] if closed else pts[i + 1]
        p3 = pts[(i + 2) % n] if closed else pts[min(i + 2, n - 1)]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2 + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2 + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    if not closed:
        out.append(pts[-1])
    return out


def path_from(points, closed=True, smooth=True, steps=8):
    pts = catmull(points, closed, steps) if smooth and len(points) > 2 else points
    p = skia.Path()
    if not pts:
        return p
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if closed:
        p.close()
    return p


def ellipse(cx, cy, rx, ry, rot=0.0):
    p = skia.Path()
    p.addOval(skia.Rect.MakeXYWH(cx - rx, cy - ry, 2 * rx, 2 * ry))
    if rot:
        p.transform(skia.Matrix.RotateDeg(rot, (cx, cy)))
    return p


def rrect(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


# ------------------------------------------------------------------ перо
def ink_line(canvas, points, width=3.0, color=INK, seed=1, taper=(0.25, 0.35), wobble=0.22,
             smooth=True, closed=False, alpha=1.0, steps=6):
    """Линия пера: толщина дышит по длине (шум, привязанный к seed), концы сужаются."""
    pts = catmull(points, closed, steps) if smooth and len(points) > 2 else [tuple(p) for p in points]
    if len(pts) < 2:
        return
    if closed:
        pts = pts + [pts[0]]
    arr = np.array(pts, dtype=float)
    seg = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    L = float(seg.sum())
    if L < 1e-3:
        return
    s = np.concatenate([[0], np.cumsum(seg)]) / L
    # нормали
    d = np.gradient(arr, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], axis=1)
    nl = np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    nrm /= nl
    wv = np.empty(len(arr))
    for i, si in enumerate(s):
        w = width * (1 + wobble * vnoise(si * L / (width * 14.0), seed))
        if not closed:
            t0, t1 = taper
            if t0 > 0 and si < t0:
                w *= 0.18 + 0.82 * math.sin(si / t0 * math.pi / 2)
            if t1 > 0 and si > 1 - t1:
                w *= 0.18 + 0.82 * math.sin((1 - si) / t1 * math.pi / 2)
        wv[i] = max(width * 0.06, w) / 2
    left = arr + nrm * wv[:, None]
    right = arr - nrm * wv[:, None]
    p = skia.Path()
    p.moveTo(*left[0])
    for q in left[1:]:
        p.lineTo(*q)
    for q in right[::-1]:
        p.lineTo(*q)
    p.close()
    pt = skia.Paint(AntiAlias=True)
    pt.setColor(color if isinstance(color, int) else C(color))
    if alpha < 1:
        pt.setAlphaf(alpha)
    canvas.drawPath(p, pt)


def outline_path(canvas, path, width=3.0, color=INK, seed=1, wobble=0.25, alpha=1.0):
    """Живой контур вокруг готового skia.Path (каждый контур — отдельная линия пера)."""
    pm = skia.PathMeasure(path, False, 1.0)
    k = 0
    while True:
        L = pm.getLength()
        if L > 1e-6:
            # шаг выборки в экранных пикселях: оценка по матрице холста
            sc = abs(canvas.getTotalMatrix().getScaleX()) + abs(canvas.getTotalMatrix().getSkewX()) or 1.0
            n = max(8, min(400, int(L * sc / 5)))
            pts = []
            for i in range(n + 1):
                pos, _ = pm.getPosTan(L * i / n)
                pts.append((pos.x(), pos.y()))
            closed = pm.isClosed()
            ink_line(canvas, pts, width, color, seed + 17 * k, taper=(0, 0) if closed else (0.12, 0.12),
                     wobble=wobble, smooth=False, closed=False, alpha=alpha)
        k += 1
        if not pm.nextContour():
            break


def fill(canvas, path, color, a=1.0):
    canvas.drawPath(path, paint(color, a))


def shape(canvas, path, color, line=2.6, seed=3, a=1.0, ink=INK, wobble=0.25):
    fill(canvas, path, color, a)
    if line > 0:
        outline_path(canvas, path, line, ink, seed, wobble)


def shade(canvas, path, color, offset=(10, -8), a=1.0):
    """Ступень тени: залить фигуру тенью, кроме части, смещённой к свету."""
    canvas.save()
    canvas.clipPath(path, skia.ClipOp.kIntersect, True)
    lit = skia.Path(path)
    lit.offset(*offset)
    res = skia.Op(path, lit, skia.PathOp.kDifference_PathOp)
    if res is not None:
        canvas.drawPath(res, paint(color, a))
    canvas.restore()


def hatch(canvas, clip, angle=40, gap=7.0, width=1.1, color=INK, a=0.55, seed=5, bbox=None, jitter=0.35):
    """Выборочная штриховка внутри clip (пути). Линии детерминированы."""
    canvas.save()
    canvas.clipPath(clip, skia.ClipOp.kIntersect, True)
    b = bbox or clip.getBounds()
    cx, cy = b.centerX(), b.centerY()
    R = math.hypot(b.width(), b.height()) / 2 + 4
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    i = 0
    off = -R
    while off < R:
        j = (hash01(i, seed) - 0.5) * gap * jitter
        o = off + j
        x0, y0 = cx + (-R) * ca - o * sa, cy + (-R) * sa + o * ca
        x1, y1 = cx + R * ca - o * sa, cy + R * sa + o * ca
        ink_line(canvas, [(x0, y0), (x1, y1)], width * (0.7 + 0.6 * hash01(i, seed + 1)), color, seed + i,
                 taper=(0.3, 0.3), wobble=0.3, smooth=False, alpha=a)
        off += gap
        i += 1
    canvas.restore()


# ------------------------------------------------------------------ бумага
@lru_cache(maxsize=4)
def paper_image(size=1024, seed=7, strength=1.0):
    rng = np.random.default_rng(seed)
    base = np.zeros((size, size), np.float32)
    for octave, amp in ((8, 0.5), (32, 0.28), (128, 0.14), (512, 0.08)):
        g = rng.standard_normal((octave, octave)).astype(np.float32)
        img = np.kron(g, np.ones((size // octave, size // octave), np.float32))
        # сглаживание
        for _ in range(2):
            img = (img + np.roll(img, 1, 0) + np.roll(img, -1, 0) + np.roll(img, 1, 1) + np.roll(img, -1, 1)) / 5
        base += amp * img
    fib = rng.standard_normal((size, size)).astype(np.float32) * 0.06
    base = base + fib
    base = (base - base.mean()) / (base.std() + 1e-6)
    v = np.clip(128 + base * 18 * strength, 0, 255).astype(np.uint8)
    rgba = np.dstack([v, v, v, np.full_like(v, 255)])
    return skia.Image.fromarray(rgba, colorType=skia.kRGBA_8888_ColorType)


def paper_overlay(canvas, rect=None, matrix=None, amount=0.10):
    """Едва заметная бумажная фактура; matrix привязывает её к слою (материалу)."""
    img = paper_image()
    m = matrix or skia.Matrix()
    sh = img.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(skia.FilterMode.kLinear), m)
    p = skia.Paint(Shader=sh)
    p.setBlendMode(skia.BlendMode.kOverlay)
    p.setAlphaf(amount)
    canvas.drawRect(rect or skia.Rect.MakeWH(W, H), p)


# ------------------------------------------------------------------ свет
def radial(canvas, cx, cy, r, color, a=0.5, blend=skia.BlendMode.kSrcOver):
    sh = skia.GradientShader.MakeRadial((cx, cy), r, [C(color, a), C(color, 0)])
    p = skia.Paint(Shader=sh, AntiAlias=True)
    p.setBlendMode(blend)
    canvas.drawCircle(cx, cy, r, p)


def linear_fill(canvas, path, p0, p1, c0, c1, a0=1.0, a1=1.0):
    sh = skia.GradientShader.MakeLinear([p0, p1], [C(c0, a0), C(c1, a1)])
    p = skia.Paint(Shader=sh, AntiAlias=True)
    canvas.drawPath(path, p)


# ------------------------------------------------------------------ текст
_FONTS = {}


def font(weight="ExtraBold", size=60):
    key = (weight, size)
    if key not in _FONTS:
        tf = skia.Typeface.MakeFromFile(f"{ROOT}/assets/fonts/InterDisplay-{weight}.otf")
        f = skia.Font(tf, size)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kSubpixelAntiAlias)
        _FONTS[key] = f
    return _FONTS[key]


def text_width(s, f):
    return f.measureText(s)


def draw_text(canvas, s, x, y, f, color="#FFD54A", stroke="#1E1A2E", stroke_w=10, align="center", a=1.0, shadow=True):
    w = f.measureText(s)
    if align == "center":
        x -= w / 2
    elif align == "right":
        x -= w
    blob = skia.TextBlob.MakeFromString(s, f)
    if shadow:
        sp = skia.Paint(AntiAlias=True, Color=C("#14102a", 0.35 * a))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
        canvas.drawTextBlob(blob, x + 2, y + 6, sp)
    if stroke_w > 0:
        sp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=stroke_w, Color=C(stroke, a))
        sp.setStrokeJoin(skia.Paint.kRound_Join)
        canvas.drawTextBlob(blob, x, y, sp)
    canvas.drawTextBlob(blob, x, y, skia.Paint(AntiAlias=True, Color=C(color, a)))
    return w


# ------------------------------------------------------------------ слои/размытие
def blurred_layer(canvas, sigma, fn, alpha=1.0):
    """Нарисовать fn() в отдельный слой и размыть (глубина резкости переднего плана)."""
    p = skia.Paint()
    if sigma > 0.2:
        p.setImageFilter(skia.ImageFilters.Blur(sigma, sigma))
    p.setAlphaf(alpha)
    canvas.saveLayer(None, p)
    fn()
    canvas.restore()


def image_rect(canvas, img, dst: skia.Rect, alpha=1.0, src: skia.Rect | None = None, quality="high"):
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(alpha)
    samp = skia.SamplingOptions(skia.CubicResampler.Mitchell()) if quality == "high" else skia.SamplingOptions(skia.FilterMode.kLinear)
    if src is None:
        canvas.drawImageRect(img, dst, samp, p)
    else:
        canvas.drawImageRect(img, src, dst, samp, p, skia.Canvas.kStrict_SrcRectConstraint)
