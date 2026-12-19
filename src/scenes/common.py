"""Общие элементы сцен: захваты продукта, титры, выноски, палец, переходы."""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache

import skia

from engine.anim import back_out, clamp, ease_in_out, ease_out, lerp
from engine.ink import C, INK, ROOT, draw_text, ellipse, fill, font, ink_line, mix, outline_path, paint, path_from, rrect

CAP = os.path.join(ROOT, "build", "capture")
CSS_W, CSS_H = 390, 844


@lru_cache(maxsize=1)
def marks(name):
    return json.load(open(os.path.join(CAP, name, "marks24.json")))["marks"]


@lru_cache(maxsize=48)
def frame(name, idx):
    """Кадр захвата (780×1688 JPEG) → skia.Image."""
    idx = max(0, idx)
    d = os.path.join(CAP, name, "f24")
    n = len([f for f in os.listdir(d) if f.endswith(".jpg")]) if not hasattr(frame, "_n") else frame._n.get(name)
    if not hasattr(frame, "_n"):
        frame._n = {}
    if name not in frame._n:
        frame._n[name] = len([f for f in os.listdir(d) if f.endswith(".jpg")])
    idx = min(idx, frame._n[name] - 1)
    return skia.Image.open(os.path.join(d, f"{idx:05d}.jpg"))


def seq(t, segs):
    """Монтаж внутри захвата: segs = [(t0, t1, f0, f1)], линейно (f1=None — стоп-кадр f0)."""
    for (t0, t1, f0, f1) in segs:
        if t0 <= t < t1:
            if f1 is None:
                return f0
            u = (t - t0) / (t1 - t0)
            return int(round(f0 + (f1 - f0) * u))
    last = segs[-1]
    return last[3] if last[3] is not None else last[2]


def screen_img(name, idx):
    """Функция-экран для props.phone (рисует кадр захвата в координатах 390×844)."""
    img = frame(name, idx)

    def draw(cv, w, h):
        cv.drawImageRect(img, skia.Rect.MakeWH(w, h), skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True))
    return draw


def fullscreen(cv, name, idx, zoom=1.0, focus=(195, 422), y_off=0.0, bezel=True, radius=54, inset=34, top=150, bottom=150, bg="#14213F"):
    """Кадр захвата во весь кадр 1080×1920: экран телефона крупно с рисованной рамкой."""
    img = frame(name, idx)
    W, H = 1080, 1920
    sw = W - 2 * inset
    sh = sw * CSS_H / CSS_W
    x0 = inset
    y0 = (H - sh) / 2 + y_off
    cv.save()
    # зум вокруг focus (CSS px)
    fx = x0 + focus[0] / CSS_W * sw
    fy = y0 + focus[1] / CSS_H * sh
    cv.translate(fx, fy)
    cv.scale(zoom, zoom)
    cv.translate(-fx, -fy)
    body = rrect(x0 - 18, y0 - 18, sw + 36, sh + 36, radius + 16)
    if bezel:
        fill(cv, body, "#15121c")
    scr = rrect(x0, y0, sw, sh, radius)
    cv.save()
    cv.clipPath(scr, skia.ClipOp.kIntersect, True)
    cv.drawImageRect(img, skia.Rect.MakeXYWH(x0, y0, sw, sh), skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True))
    cv.restore()
    if bezel:
        outline_path(cv, body, 3.2, INK, 501)
    cv.restore()
    return (x0, y0, sw, sh)


def css_to_full(pt, rect, zoom=1.0, focus=(195, 422)):
    x0, y0, sw, sh = rect
    x = x0 + pt[0] / CSS_W * sw
    y = y0 + pt[1] / CSS_H * sh
    fx = x0 + focus[0] / CSS_W * sw
    fy = y0 + focus[1] / CSS_H * sh
    return (fx + (x - fx) * zoom, fy + (y - fy) * zoom)


# ------------------------------------------------------------------ титры на экране (часть мастера)
def caption(cv, text, x, y, t, t_in, t_out=None, size=78, color="#FFD54A", weight="Black", maxw=960, stroke=14, lead=1.12, align="center"):
    """Крупный жёлтый титр с тёмной обводкой; появление «подскоком», уход — вниз/растворение."""
    if t < t_in:
        return
    u = clamp((t - t_in) / 0.28)
    a = clamp((t - t_in) / 0.12)
    sc = 0.6 + 0.4 * back_out(u, 2.2)
    if t_out is not None and t > t_out:
        v = clamp((t - t_out) / 0.22)
        a *= 1 - v
        sc *= 1 - 0.1 * v
    if a <= 0:
        return
    f = font(weight, size)
    lines = wrap(text, f, maxw)
    cv.save()
    cv.translate(x, y)
    cv.scale(sc, sc)
    for i, ln in enumerate(lines):
        draw_text(cv, ln, 0, (i - (len(lines) - 1) / 2) * size * lead + size * 0.35, f, color=color, stroke_w=stroke, a=a, align=align)
    cv.restore()


def wrap(text, f, maxw):
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.measureText(test) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    return lines


def pill(cv, text, x, y, t, t_in, t_out=None, bg="#FFD54A", fg="#1E1A2E", size=46, weight="Black"):
    """Выноска-плашка («+1 жооп»)."""
    if t < t_in:
        return
    u = clamp((t - t_in) / 0.3)
    a = clamp((t - t_in) / 0.1)
    if t_out is not None and t > t_out:
        a *= 1 - clamp((t - t_out) / 0.2)
    if a <= 0:
        return
    f = font(weight, size)
    w = f.measureText(text) + size * 1.0
    h = size * 1.55
    sc = 0.5 + 0.5 * back_out(u, 2.6)
    cv.save()
    cv.translate(x, y)
    cv.rotate(-3 + 3 * u)
    cv.scale(sc, sc)
    r = rrect(-w / 2, -h / 2, w, h, h / 2)
    sh = skia.Path(r)
    sh.offset(5, 8)
    fill(cv, sh, "#14102a", 0.35 * a)
    fill(cv, r, bg, a)
    outline_path(cv, r, 4, INK, 611, alpha=a)
    draw_text(cv, text, 0, size * 0.36, f, color=fg, stroke_w=0, shadow=False, a=a)
    cv.restore()


def ink_circle(cv, cx, cy, rx, ry, t, t_in, dur=0.5, color="#FFD54A", w=9, seed=7, t_out=None):
    """Рисованный овал-выделение (мотив карандашной обводки)."""
    if t < t_in:
        return
    u = ease_out(clamp((t - t_in) / dur), 2)
    a = 1.0
    if t_out is not None and t > t_out:
        a = 1 - clamp((t - t_out) / 0.25)
    if a <= 0:
        return
    n = 64
    pts = []
    for i in range(int(n * 1.12 * u) + 1):
        ang = -2.3 + 2 * math.pi * 1.12 * i / n
        r = 1 + 0.05 * math.sin(i * 0.37 + seed)
        pts.append((cx + rx * r * math.cos(ang), cy + ry * r * math.sin(ang)))
    if len(pts) > 2:
        ink_line(cv, pts, w + 6, INK, seed, taper=(0.1, 0.2), wobble=0.2, alpha=a)
        ink_line(cv, pts, w, C(color), seed, taper=(0.1, 0.2), wobble=0.2, alpha=a)


def tap_ring(cv, x, y, t, t_tap, color="#FFFFFF"):
    """Кольцо касания (после тапа)."""
    if not (t_tap <= t < t_tap + 0.45):
        return
    u = (t - t_tap) / 0.45
    r = 20 + 50 * ease_out(u)
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - u) + 1, Color=C(color, 0.8 * (1 - u)))
    cv.drawCircle(x, y, r, p)


# ------------------------------------------------------------------ субтитры (только версия с субтитрами)
def subtitle(cv, text, t, t0, t1, y=1640, size=50):
    if not (t0 <= t < t1):
        return
    a = clamp((t - t0) / 0.08) * clamp((t1 - t) / 0.08)
    f = font("Bold", size)
    lines = wrap(text, f, 900)
    lh = size * 1.25
    total = lh * len(lines)
    for i, ln in enumerate(lines):
        w = f.measureText(ln)
        yy = y - total / 2 + i * lh + size * 0.85
        bg = rrect(540 - w / 2 - 22, yy - size * 0.95, w + 44, size * 1.28, 14)
        fill(cv, bg, "#120F22", 0.62 * a)
        draw_text(cv, ln, 540, yy, f, color="#FFFFFF", stroke_w=0, shadow=False, a=a)


def vignette(cv, a=0.35):
    sh = skia.GradientShader.MakeRadial((540, 900), 1250, [C("#000000", 0), C("#0b0f2a", a)], [0.5, 1.0])
    cv.drawRect(skia.Rect.MakeWH(1080, 1920), skia.Paint(Shader=sh))


def flash(cv, t, t0, dur=0.18, color="#FFFFFF", amp=0.7):
    if t0 <= t < t0 + dur:
        u = (t - t0) / dur
        cv.drawRect(skia.Rect.MakeWH(1080, 1920), paint(color, amp * (1 - u)))


def chat_bubble(cv, text, x, y, t, t_in, t_out=None, size=50, who="Айгүл эже", tail=(-1, 1)):
    """Крупная «вынутая» реплика из чата (чтобы сообщение читалось с телефона)."""
    if t < t_in:
        return
    u = clamp((t - t_in) / 0.32)
    a = clamp((t - t_in) / 0.1)
    if t_out is not None and t > t_out:
        a *= 1 - clamp((t - t_out) / 0.2)
    if a <= 0:
        return
    heart = text.endswith("❤️")
    body = text.replace("❤️", "").rstrip()
    f = font("Bold", size)
    fs = font("SemiBold", int(size * 0.55))
    w = f.measureText(body) + size * 1.2 + (size * 0.9 if heart else 0)
    h = size * 2.5
    sc = 0.4 + 0.6 * back_out(u, 2.0)
    cv.save()
    cv.translate(x, y)
    cv.scale(sc, sc)
    cv.rotate(-2.5)
    r = rrect(-w / 2, -h / 2, w, h, 34)
    tl = path_from([(-w / 2 + 50, h / 2 - 4), (-w / 2 + 30, h / 2 + 46), (-w / 2 + 110, h / 2 - 4)], True, False)
    r = skia.Op(r, tl, skia.PathOp.kUnion_PathOp) or r
    shd = skia.Path(r)
    shd.offset(6, 10)
    fill(cv, shd, "#14102a", 0.35 * a)
    fill(cv, r, "#FFFFFF", a)
    outline_path(cv, r, 4.5, INK, 621, alpha=a)
    draw_text(cv, who, -w / 2 + size * 0.6, -h / 2 + size * 0.85, fs, color="#7A3B62", stroke_w=0, shadow=False, align="left", a=a)
    tw = draw_text(cv, body, -w / 2 + size * 0.6, h / 2 - size * 0.55, f, color="#1E1A2E", stroke_w=0, shadow=False, align="left", a=a)
    if heart:
        hx, hy, k = -w / 2 + size * 0.6 + tw + size * 0.55, h / 2 - size * 0.85, size / 40
        hp = skia.Path()
        hp.moveTo(hx, hy + 12 * k)
        hp.cubicTo(hx - 22 * k, hy - 3 * k, hx - 12 * k, hy - 22 * k, hx, hy - 9 * k)
        hp.cubicTo(hx + 12 * k, hy - 22 * k, hx + 22 * k, hy - 3 * k, hx, hy + 12 * k)
        hp.close()
        fill(cv, hp, "#E0384A", a)
        outline_path(cv, hp, 3, INK, 622, alpha=a)
    cv.restore()
