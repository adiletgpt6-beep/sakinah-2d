"""Кухня Айданы и Азамата: фон, стол, реквизит, посадка героев.

Мировые координаты общего плана — 1080×1920. Тёплость `warm` (0..1) меняет свет лампы,
окна и тени: начало — синий вечер, финал — тот же ракурс теплее.
"""
from __future__ import annotations

import math
from functools import lru_cache

import skia

from engine.ink import C, INK, ellipse, fill, hash01, hatch, ink_line, linear_fill, mix, outline_path, paint, path_from, radial, rrect
from props.props import boorsok_plate, chair_back, notebook, pendant_lamp, piala, teapot

BLUE = "#213D78"
GOLD = "#F3B565"
TEAL = "#347875"
CORAL = "#C65D54"
TABLE_Y = 1235  # дальний край стола в общем плане


def _rec(fn, w=1080, h=1920):
    rec = skia.PictureRecorder()
    cv = rec.beginRecording(skia.Rect.MakeWH(w, h))
    fn(cv)
    return rec.finishRecordingAsPicture()


# ------------------------------------------------------------------ окно
def window(cv, x, y, w, h, warm=0.0, t=0.0, lights=True, seed=3):
    """Окно: синий вечер, горы Ала-Тоо, огни города."""
    frame = rrect(x - 18, y - 18, w + 36, h + 36, 10)
    fill(cv, frame, mix(TEAL, "#2a5e5c", 0.3))
    outline_path(cv, frame, 3.0, INK, seed)
    glass = skia.Path().addRect(skia.Rect.MakeXYWH(x, y, w, h))
    top = mix("#1B2F66", "#2A2F6A", warm)
    mid = mix("#3C5DA8", "#5B4E95", warm)
    low = mix("#8C9BD6", "#E3967E", warm * 0.8)
    sh = skia.GradientShader.MakeLinear([(0, y), (0, y + h)], [C(top), C(mid), C(low)], [0.0, 0.55, 1.0])
    cv.drawPath(glass, skia.Paint(Shader=sh))
    cv.save()
    cv.clipPath(glass, skia.ClipOp.kIntersect, True)
    # звёзды
    for i in range(18):
        sx = x + hash01(i, seed) * w
        sy = y + hash01(i, seed + 1) * h * 0.4
        cv.drawCircle(sx, sy, 1.6 + hash01(i, 7) * 1.4, paint("#FFF2D0", 0.5 + 0.4 * math.sin(t * 2 + i)))
    # горы
    mts = [(x - 10, y + h * 0.62)]
    for i in range(9):
        mts.append((x + w * (i + 0.5) / 9, y + h * (0.42 + 0.14 * hash01(i, seed + 5))))
    mts += [(x + w + 10, y + h * 0.6), (x + w + 10, y + h), (x - 10, y + h)]
    mp = path_from(mts, True, False)
    fill(cv, mp, mix("#5068AE", "#7A5F9E", warm))
    # снежные шапки
    for i in range(1, 9, 2):
        px, py = mts[i + 1]
        fill(cv, path_from([(px - 22, py + 16), (px, py), (px + 24, py + 18), (px + 6, py + 12)], True, False), "#E8ECF8", 0.85)
    # город: силуэты домов + огни
    bx = x - 10
    k = 0
    while bx < x + w:
        bw = 40 + hash01(k, seed + 9) * 70
        bh = h * (0.12 + hash01(k, seed + 10) * 0.2)
        b = skia.Path().addRect(skia.Rect.MakeXYWH(bx, y + h - bh, bw, bh + 4))
        fill(cv, b, mix("#283D7E", "#3A2E66", warm))
        if lights:
            for r in range(int(bh // 22)):
                for c in range(int(bw // 18)):
                    if hash01(k, r, c) > 0.55:
                        on = 0.7 + 0.3 * math.sin(t * 0.7 + k + r * c)
                        cv.drawRect(skia.Rect.MakeXYWH(bx + 6 + c * 18, y + h - bh + 10 + r * 22, 8, 10), paint(mix(GOLD, "#FFE0A0", hash01(k, r)), on))
        bx += bw + 6
        k += 1
    cv.restore()
    # переплёт
    for (a, b) in (((x + w / 2, y), (x + w / 2, y + h)), ((x, y + h * 0.36), (x + w, y + h * 0.36))):
        cv.drawLine(*a, *b, skia.Paint(AntiAlias=True, StrokeWidth=16, Color=C(mix(TEAL, "#2a5e5c", 0.3))))
        ink_line(cv, [(a[0] - 8 if a[0] == b[0] else a[0], a[1] - 8 if a[1] == b[1] else a[1]), (b[0] - 8 if a[0] == b[0] else b[0], b[1] - 8 if a[1] == b[1] else b[1])], 2.2, INK, seed + 3, taper=(0, 0))
        ink_line(cv, [(a[0] + 8 if a[0] == b[0] else a[0], a[1] + 8 if a[1] == b[1] else a[1]), (b[0] + 8 if a[0] == b[0] else b[0], b[1] + 8 if a[1] == b[1] else b[1])], 2.2, INK, seed + 4, taper=(0, 0))
    outline_path(cv, glass, 2.6, INK, seed + 2)
    # блик стекла
    for i in range(2):
        gx = x + w * (0.18 + 0.5 * i)
        p = path_from([(gx, y + 20), (gx + 40, y + 20), (gx - 60, y + h * 0.33), (gx - 100, y + h * 0.33)], True, False)
        fill(cv, p, "#FFFFFF", 0.07)


def curtain(cv, x, y, w, h, color=CORAL, side=-1, seed=40):
    pts = [(x, y), (x + w, y), (x + w * (0.82 if side < 0 else 1.0), y + h * 0.5), (x + w * (0.95 if side < 0 else 0.7), y + h),
           (x + w * (0.0 if side < 0 else 0.05), y + h)]
    p = path_from(pts, True, True)
    fill(cv, p, color)
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    for i in range(4):
        fx = x + w * (0.15 + 0.22 * i)
        ink_line(cv, [(fx, y + 10), (fx + side * 8, y + h * 0.5), (fx - side * 4, y + h)], 2.0, INK, seed + i, alpha=0.5)
        fp = path_from([(fx + 6, y), (fx + 26, y), (fx + 20 + side * 8, y + h), (fx + 4 + side * 8, y + h)], True, False)
        fill(cv, fp, mix(color, "#5a2030", 0.35), 0.6)
    # орнамент-кайма (простая ромбовая)
    for j in range(int(h // 46)):
        cy = y + 30 + j * 46
        cx = x + (w - 22 if side < 0 else 22)
        fill(cv, path_from([(cx, cy - 12), (cx + 9, cy), (cx, cy + 12), (cx - 9, cy)], True, False), GOLD, 0.85)
    cv.restore()
    outline_path(cv, p, 2.8, INK, seed)
    # подхват
    tb = rrect(x + w * 0.05, y + h * 0.55, w * 0.9, 18, 8)
    fill(cv, tb, GOLD)
    outline_path(cv, tb, 2.2, INK, seed + 9)


def shelf(cv, x, y, w, seed=60, warm=0.0):
    board = skia.Path().addRect(skia.Rect.MakeXYWH(x, y, w, 18))
    fill(cv, board, "#B8834F")
    outline_path(cv, board, 2.6, INK, seed)
    # банки и чайник-кумган
    xs = x + 20
    cols = ["#E7D2A6", TEAL, "#D98A62", "#F2E6CC"]
    for i in range(4):
        bw = 46 + hash01(i, seed) * 30
        bh = 60 + hash01(i, seed + 1) * 50
        jar = rrect(xs, y - bh, bw, bh, 12)
        fill(cv, jar, cols[i % 4])
        cv.save()
        cv.clipPath(jar, skia.ClipOp.kIntersect, True)
        cv.drawRect(skia.Rect.MakeXYWH(xs + bw * 0.62, y - bh, bw, bh), paint("#000000", 0.12))
        cv.restore()
        outline_path(cv, jar, 2.4, INK, seed + i)
        lid = rrect(xs - 3, y - bh - 12, bw + 6, 14, 5)
        fill(cv, lid, "#7A4B2A")
        outline_path(cv, lid, 2.2, INK, seed + 10 + i)
        xs += bw + 14
    # растение
    pot = path_from([(xs + 10, y - 60), (xs + 70, y - 60), (xs + 62, y), (xs + 18, y)], True, False)
    for k in range(7):
        a = -2.6 + k * 0.33
        L = 70 + hash01(k, seed) * 40
        tip = (xs + 40 + math.cos(a) * L, y - 60 + math.sin(a) * L)
        leaf = path_from([(xs + 40, y - 60), ((xs + 40 + tip[0]) / 2 + 12, (y - 60 + tip[1]) / 2), tip, ((xs + 40 + tip[0]) / 2 - 12, (y - 60 + tip[1]) / 2)], True, True)
        fill(cv, leaf, mix("#4E8A62", "#6FA06A", hash01(k, 3)))
        outline_path(cv, leaf, 2.0, INK, seed + 20 + k)
    fill(cv, pot, CORAL)
    outline_path(cv, pot, 2.4, INK, seed + 30)


def kurak_runner(cv, quad, seed=70, light=0.0):
    """Курак (лоскутная дорожка) на столе — текстильная деталь. quad: TL, TR, BR, BL."""
    m = skia.Matrix()
    W0, H0 = 640.0, 160.0
    m.setPolyToPoly([skia.Point(0, 0), skia.Point(W0, 0), skia.Point(W0, H0), skia.Point(0, H0)], [skia.Point(*p) for p in quad])
    cv.save()
    cv.concat(m)
    base = skia.Path().addRect(skia.Rect.MakeWH(W0, H0))
    fill(cv, base, "#F2E2C4")
    cols = [CORAL, GOLD, TEAL, "#2F4E8E", "#E9D3A8", "#9C3E4A"]
    n = 8
    cw = W0 / n
    for i in range(n):
        for j in range(2):
            x0, y0 = i * cw, j * H0 / 2
            c1 = cols[int(hash01(i, j, seed) * 6)]
            c2 = cols[int(hash01(i, j, seed + 1) * 6)]
            t1 = path_from([(x0, y0), (x0 + cw, y0), (x0, y0 + H0 / 2)], True, False)
            t2 = path_from([(x0 + cw, y0), (x0 + cw, y0 + H0 / 2), (x0, y0 + H0 / 2)], True, False)
            fill(cv, t1, c1)
            fill(cv, t2, c2)
            ink_line(cv, [(x0 + cw, y0), (x0, y0 + H0 / 2)], 1.6, INK, seed + i * 3 + j, alpha=0.6, taper=(0, 0))
    for i in range(n + 1):
        ink_line(cv, [(i * cw, 0), (i * cw, H0)], 1.6, INK, seed + 50 + i, alpha=0.6, taper=(0, 0))
    ink_line(cv, [(0, H0 / 2), (W0, H0 / 2)], 1.6, INK, seed + 70, alpha=0.6, taper=(0, 0))
    # бахрома
    for i in range(40):
        fx = 8 + i * (W0 - 16) / 39
        ink_line(cv, [(fx, H0), (fx + 2, H0 + 14)], 2.0, mix(GOLD, "#a86b2a", 0.3), seed + 90 + i, taper=(0, 0.5))
    outline_path(cv, base, 2.4, INK, seed)
    if light > 0:
        cv.drawRect(skia.Rect.MakeWH(W0, H0), paint(GOLD, 0.12 * light))
    cv.restore()


# ------------------------------------------------------------------ фон целиком
@lru_cache(maxsize=8)
def back_picture(warm_q: int):
    warm = warm_q / 10.0

    def draw(cv):
        wall = mix(BLUE, "#2B3A78", warm * 0.5)
        cv.clear(C(wall))
        # обои: вертикальный ритм и мелкий узор
        for i in range(0, 1080, 60):
            ink_line(cv, [(i, 0), (i + 3, 1300)], 1.4, C("#16295a"), 100 + i, alpha=0.35, taper=(0, 0))
            for j in range(0, 1300, 90):
                yy = j + (45 if (i // 60) % 2 else 0)
                fill(cv, path_from([(i + 30, yy - 7), (i + 36, yy), (i + 30, yy + 7), (i + 24, yy)], True, False), "#2E4C8E", 0.55)
        window(cv, 300, 330, 480, 560, warm, lights=True)
        curtain(cv, 200, 290, 150, 690, CORAL, -1, 41)
        curtain(cv, 730, 290, 150, 690, CORAL, 1, 42)
        # карниз
        rod = rrect(170, 276, 740, 14, 7)
        fill(cv, rod, "#7A4B2A")
        outline_path(cv, rod, 2.2, INK, 45)
        shelf(cv, 18, 600, 190, warm=warm)
        # часы справа
        cx, cy = 980, 520
        cl = ellipse(cx, cy, 62, 62)
        fill(cv, cl, "#F4EAD6")
        outline_path(cv, cl, 3.0, INK, 80)
        for k in range(12):
            a = k / 12 * 6.283
            ink_line(cv, [(cx + 48 * math.cos(a), cy + 48 * math.sin(a)), (cx + 54 * math.cos(a), cy + 54 * math.sin(a))], 2.4, INK, 81 + k, taper=(0, 0))
        ink_line(cv, [(cx, cy), (cx + 24, cy - 26)], 4, INK, 95, taper=(0, 0.3))   # 19:40
        ink_line(cv, [(cx, cy), (cx - 38, cy + 20)], 3, INK, 96, taper=(0, 0.3))
        # нижняя стена / плинтус за столом
        fill(cv, skia.Path().addRect(skia.Rect.MakeXYWH(0, 1100, 1080, 200)), mix("#1A3168", "#2a2f62", warm))
        # тёмные углы
        sh = skia.GradientShader.MakeRadial((540, 760), 1100, [C("#000000", 0), C("#0b0f2a", 0.55)], [0.45, 1.0])
        cv.drawRect(skia.Rect.MakeWH(1080, 1920), skia.Paint(Shader=sh))
    return _rec(draw)


def lamp_glow(cv, warm, x=540, y=250, flicker=0.0):
    a = 0.30 + 0.22 * warm + flicker
    radial(cv, x, y + 120, 820, GOLD, a * 0.55, skia.BlendMode.kScreen)
    radial(cv, x, y + 60, 330, "#FFE7B0", a * 0.6, skia.BlendMode.kScreen)


def table(cv, warm, y=TABLE_Y, light_x=540):
    top = path_from([(-40, y), (1120, y), (1120, 1960), (-40, 1960)], True, False)
    linear_fill(cv, top, (0, y), (0, 1920), mix("#9A6234", "#B0743C", warm), mix("#6E4022", "#7d4826", warm))
    # волокна дерева
    for i in range(14):
        yy = y + 30 + i * 52 + (i * i) * 0.9
        ink_line(cv, [(-20, yy), (300, yy + 4 * math.sin(i)), (700, yy - 3), (1100, yy + 5)], 1.3, C("#4a2a16"), 300 + i, alpha=0.28, taper=(0.2, 0.2))
    # свет лампы на столе
    radial(cv, light_x, y + 230, 620, GOLD, 0.32 + 0.2 * warm, skia.BlendMode.kScreen)
    ink_line(cv, [(-20, y), (1100, y)], 3.2, INK, 310, taper=(0, 0))
    # дорожка-курак
    kurak_runner(cv, [(150, y + 70), (930, y + 70), (1010, y + 270), (70, y + 270)], light=warm)
