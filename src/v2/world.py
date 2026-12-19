"""V2: окружение и реквизит (кухня, комната Айгүл эже, ресторан/зал), телефон, блокнот, чайник, пиала, печать."""
from __future__ import annotations

import math
import os
import sys
from functools import lru_cache

import numpy as np
import skia

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.ink import C, mix, paint, font, draw_text, catmull  # noqa: E402
from v2.draw import INK, P, fillp, op, shifted, crescent, stroke, clip_draw, lerp, lerp2, qbez, glow, soft_shadow, hatch_in, outline  # noqa: E402

W, H = 1080, 1920


def rr(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def lin(cv, path, p0, p1, c0, c1, a=1.0):
    sh = skia.GradientShader.MakeLinear([p0, p1], [C(c0, a), C(c1, a)])
    cv.drawPath(path, skia.Paint(AntiAlias=True, Shader=sh))


def rect_grad(cv, x, y, w, h, c0, c1, vertical=True):
    p = skia.Path()
    p.addRect(skia.Rect.MakeXYWH(x, y, w, h))
    lin(cv, p, (x, y), (x, y + h) if vertical else (x + w, y), c0, c1)


def ell(cx, cy, rx, ry):
    p = skia.Path()
    p.addOval(skia.Rect.MakeXYWH(cx - rx, cy - ry, 2 * rx, 2 * ry))
    return p


def blur_draw(cv, sigma, fn):
    pt = skia.Paint(ImageFilter=skia.ImageFilters.Blur(sigma, sigma))
    cv.saveLayer(None, pt)
    fn()
    cv.restore()


# ------------------------------------------------------------------------------------------ кухня
KITCHEN = dict(wall="#EAD9BF", wall2="#D9C2A0", window="#2D4675", window2="#5D79A8", lamp="#FFC27A", wood="#B7804F", wood2="#8F5F38",
               cloth="#F4EBDC", cloth_sh="#DCCDB6")


def kitchen_bg(cv, t, cam_x=0.0, warmth=0.0, focus_blur=0.0, lamp_on=1.0):
    """Задник кухни: стена, окно с сумерками, открытая полка, тёплая лампа. cam_x — параллакс."""
    K = KITCHEN
    def body():
        rect_grad(cv, -100, -100, W + 200, H + 200, mix(K["wall"], "#FFF3DF", 0.25 * warmth), K["wall2"])
        cv.save()
        cv.translate(-cam_x * 0.4, 0)
        # окно
        wx, wy, ww, wh = 610, 150, 360, 470
        win = rr(wx, wy, ww, wh, 10)
        lin(cv, win, (wx, wy), (wx, wy + wh), K["window"], mix(K["window2"], "#F0A770", 0.35))
        # огни города
        rng = np.random.default_rng(4)
        for i in range(26):
            x = wx + 20 + rng.random() * (ww - 40)
            y = wy + wh * (0.55 + rng.random() * 0.4)
            cv.drawCircle(x, y, 2.2 + rng.random() * 2.5, paint("#FFD9A0", 0.5 + 0.4 * math.sin(t * 1.3 + i)))
        # горы-силуэт
        mt = P([(wx, wy + wh * 0.62), (wx + 70, wy + wh * 0.5), (wx + 140, wy + wh * 0.58), (wx + 230, wy + wh * 0.44), (wx + ww, wy + wh * 0.6), (wx + ww, wy + wh), (wx, wy + wh)], True, False)
        clip_draw(cv, win, lambda: fillp(cv, mt, "#3A4E7A", 0.8))
        # рама и переплёт
        outline(cv, win, 16, "#F3E7D4")
        outline(cv, win, 3, INK, 0.8)
        stroke(cv, [(wx + ww / 2, wy), (wx + ww / 2, wy + wh)], 12, "#F3E7D4", caps=False)
        stroke(cv, [(wx, wy + wh * 0.42), (wx + ww, wy + wh * 0.42)], 12, "#F3E7D4", caps=False)
        # подоконник + растение
        fillp(cv, rr(wx - 26, wy + wh + 4, ww + 52, 22, 6), "#F6ECDD")
        outline(cv, rr(wx - 26, wy + wh + 4, ww + 52, 22, 6), 3, INK, 0.7)
        pot = P([(wx + 40, wy + wh - 50), (wx + 100, wy + wh - 50), (wx + 92, wy + wh + 4), (wx + 48, wy + wh + 4)], True, False)
        for k in range(7):
            a = -1.4 + k * 0.45
            stroke(cv, qbez((wx + 70, wy + wh - 50), (wx + 70 + 40 * math.cos(a), wy + wh - 100), (wx + 70 + 70 * math.cos(a), wy + wh - 120 - 30 * math.sin(k))), 10, "#5E8A5C")
        fillp(cv, pot, "#C76B4A")
        outline(cv, pot, 3, INK)
        # полка с банками слева
        sx, sy = 60, 330
        fillp(cv, rr(sx, sy, 430, 20, 4), K["wood"])
        outline(cv, rr(sx, sy, 430, 20, 4), 3, INK, 0.8)
        cols = ["#E8B44A", "#C65D4A", "#7E9C8C", "#F2E6D0", "#9C6B9E"]
        for i in range(5):
            jx = sx + 30 + i * 80
            jh = 70 + (i % 2) * 25
            jar = rr(jx, sy - jh, 56, jh, 12)
            fillp(cv, jar, cols[i])
            fillp(cv, crescent(jar, -8, 0), "#000000", 0.12)
            outline(cv, jar, 3, INK, 0.85)
            fillp(cv, rr(jx + 4, sy - jh - 12, 48, 14, 4), "#8F5F38")
        # кесе на крючках
        for i in range(3):
            cx = sx + 70 + i * 120
            cup = P([(cx - 28, sy + 70), (cx + 28, sy + 70), (cx + 22, sy + 110), (cx - 22, sy + 110)], True)
            fillp(cv, cup, "#F5F1EA")
            stroke(cv, [(cx - 26, sy + 80), (cx + 26, sy + 80)], 5, "#3F6EA8", caps=False)
            outline(cv, cup, 3, INK, 0.8)
        cv.restore()
        # лампа
        lx = 470 - cam_x * 0.6
        stroke(cv, [(lx, -10), (lx, 120)], 4, INK)
        shade = P([(lx - 90, 210), (lx - 40, 120), (lx + 40, 120), (lx + 90, 210)], True, False)
        fillp(cv, shade, "#2F4F4A")
        outline(cv, shade, 3, INK)
        if lamp_on > 0:
            glow(cv, lx, 240, 520, K["lamp"], 0.55 * lamp_on)
            cv.drawOval(skia.Rect.MakeXYWH(lx - 70, 196, 140, 30), paint("#FFF1C9", lamp_on))
    if focus_blur > 0:
        blur_draw(cv, focus_blur, body)
    else:
        body()


def table_top(cv, y, warm=0.0, cloth=True, x0=-40, x1=W + 40, depth=None):
    """Стол фронтально: край столешницы на высоте y."""
    K = KITCHEN
    top = rr(x0, y, x1 - x0, (depth or (H - y + 50)), 6)
    fillp(cv, top, mix(K["cloth"], "#FFF3DF", warm * 0.4) if cloth else K["wood"])
    if cloth:
        # узор скатерти — мелкая клетка-ромб
        def pat():
            for i in range(-2, 30):
                stroke(cv, [(i * 60, y), (i * 60 - 400, y + 900)], 2, K["cloth_sh"], a=0.6, caps=False)
                stroke(cv, [(i * 60 - 600, y), (i * 60 - 200, y + 900)], 2, K["cloth_sh"], a=0.6, caps=False)
        clip_draw(cv, top, pat)
        lin(cv, top, (0, y), (0, y + 120), "#000000", "#000000", 0.0)
    stroke(cv, [(x0, y), (x1, y)], 4, INK, caps=False)
    # тень от людей на столе
    sh = rr(x0, y, x1 - x0, 50, 0)
    lin(cv, sh, (0, y), (0, y + 50), "#5A3F2A", "#5A3F2A", 0.0)
    g = skia.GradientShader.MakeLinear([(0, y), (0, y + 60)], [C("#6B4A2F", 0.22), C("#6B4A2F", 0)])
    cv.drawRect(skia.Rect.MakeXYWH(x0, y, x1 - x0, 60), skia.Paint(Shader=g))


# ------------------------------------------------------------------------------------- комната эже
ROOM = dict(wall="#D8C7A8", wall2="#C2AE8C", rug="#9C4A4A", sofa="#5D7A8C", sofa_sh="#46606F", lamp="#FFCB85")


def room_bg(cv, t, cam_x=0.0, blur=0.0):
    R = ROOM
    def body():
        rect_grad(cv, -100, -100, W + 200, H + 200, R["wall"], R["wall2"])
        cv.save()
        cv.translate(-cam_x * 0.35, 0)
        # орнамент-бордюр (шырдак-мотив) по стене
        for i in range(12):
            x = 40 + i * 95
            q = P([(x, 980), (x + 30, 950), (x + 60, 980), (x + 30, 1010)], True, False)
            fillp(cv, q, "#B0584E", 0.35)
        stroke(cv, [(-50, 940), (W + 50, 940)], 3, "#8F4A40", a=0.4, caps=False)
        stroke(cv, [(-50, 1020), (W + 50, 1020)], 3, "#8F4A40", a=0.4, caps=False)
        # рамки с фото семьи
        for (fx, fy, fw, fh) in [(120, 300, 170, 220), (330, 360, 140, 170), (800, 280, 190, 240)]:
            fr = rr(fx, fy, fw, fh, 6)
            fillp(cv, fr, "#8F5F38")
            fillp(cv, rr(fx + 14, fy + 14, fw - 28, fh - 28, 3), "#E8D7B8")
            for k in range(2 + (fx % 2)):
                hx = fx + fw * (0.3 + 0.25 * k)
                cv.drawCircle(hx, fy + fh * 0.45, fw * 0.08, paint("#A27458", 0.8))
                fillp(cv, ell(hx, fy + fh * 0.75, fw * 0.12, fh * 0.16), "#7E9C8C", 0.7)
            outline(cv, fr, 3, INK, 0.85)
        # торшер
        lx = 930
        stroke(cv, [(lx, 640), (lx, 1300)], 6, INK)
        shade = P([(lx - 80, 640), (lx - 50, 540), (lx + 50, 540), (lx + 80, 640)], True, False)
        fillp(cv, shade, "#F3E2C0")
        outline(cv, shade, 3, INK)
        glow(cv, lx, 600, 480, R["lamp"], 0.5)
        cv.restore()
    if blur > 0:
        blur_draw(cv, blur, body)
    else:
        body()


def sofa(cv, x, y, w, back_h=330, seat_h=120, front=True):
    """Диван: x,y — левый край линии сиденья (кромка, на которую давят бёдра)."""
    R = ROOM
    back = rr(x - 30, y - back_h, w + 60, back_h + 20, 40)
    fillp(cv, back, R["sofa"])
    fillp(cv, crescent(back, 0, 18), R["sofa_sh"], 0.6)
    outline(cv, back, 3.5, INK)
    # подушка-шырдак
    cush = rr(x + w - 200, y - back_h + 70, 170, 170, 30)
    fillp(cv, cush, "#C9874A")
    q = P([(x + w - 115, y - back_h + 95), (x + w - 55, y - back_h + 155), (x + w - 115, y - back_h + 215), (x + w - 175, y - back_h + 155)], True, False)
    fillp(cv, q, "#9C3F3F")
    outline(cv, cush, 3, INK)
    if front:
        seat = rr(x - 30, y - 10, w + 60, seat_h, 26)
        fillp(cv, seat, mix(R["sofa"], "#FFFFFF", 0.08))
        fillp(cv, crescent(seat, 0, -14), R["sofa_sh"], 0.5)
        outline(cv, seat, 3.5, INK)
        for ax in (x - 60, x + w + 10):
            arm = rr(ax, y - 150, 80, 260, 34)
            fillp(cv, arm, R["sofa"])
            fillp(cv, crescent(arm, 10, 0), R["sofa_sh"], 0.6)
            outline(cv, arm, 3.5, INK)


# ------------------------------------------------------------------------------------------ телефон
def phone(cv, x, y, w, ang=0.0, screen=None, h_ratio=844 / 390, lit=1.0, persp=0.0, back=False, case="#1C1A24"):
    """Телефон с центром (x, y), шириной w (по экрану). screen(cv, 390, 844) рисует в CSS-координатах.
    persp — наклон к зрителю (сжатие по вертикали). Возвращает матрицу CSS→кадр."""
    h = w * h_ratio
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(1.0, 1.0 - 0.35 * persp)
    bw = w * 0.045
    body = rr(-w / 2 - bw, -h / 2 - bw, w + 2 * bw, h + 2 * bw, w * 0.13)
    soft = skia.Path(body)
    soft.offset(w * 0.03, w * 0.05)
    fillp(cv, soft, "#000000", 0.22)
    fillp(cv, body, case)
    outline(cv, body, max(2.0, w * 0.012), INK)
    m = skia.Matrix()
    if back:
        cam = rr(-w / 2 + w * 0.08, -h / 2 + w * 0.08, w * 0.3, w * 0.3, w * 0.07)
        fillp(cv, cam, mix(case, "#FFFFFF", 0.12))
        for (cx, cy) in ((0.17, 0.17), (0.3, 0.17), (0.17, 0.3)):
            cv.drawCircle(-w / 2 + w * cx + w * 0.0, -h / 2 + w * cy, w * 0.045, paint("#0A0A10"))
    else:
        scr = rr(-w / 2, -h / 2, w, h, w * 0.1)
        cv.save()
        cv.clipPath(scr, skia.ClipOp.kIntersect, True)
        fillp(cv, scr, "#0E0D14")
        if screen is not None:
            cv.save()
            cv.translate(-w / 2, -h / 2)
            cv.scale(w / 390, h / 844)
            screen(cv, 390, 844)
            cv.restore()
        if lit < 1:
            fillp(cv, scr, "#000000", 1 - lit)
        # блик стекла
        gl = P([(-w / 2, -h / 2), (w * 0.1, -h / 2), (-w / 2, h * 0.15)], True, False)
        fillp(cv, gl, "#FFFFFF", 0.06)
        cv.restore()
        # динамик
        fillp(cv, rr(-w * 0.12, -h / 2 + w * 0.035, w * 0.24, w * 0.05, w * 0.025), "#000000", 0.9)
    cv.restore()
    m.setTranslate(x, y)
    m.preRotate(math.degrees(ang))
    m.preScale(1.0, 1.0 - 0.35 * persp)
    m.preTranslate(-w / 2, -h / 2)
    m.preScale(w / 390, h / 844)
    return m


def map_pt(m, pt):
    return tuple(m.mapXY(pt[0], pt[1]))


def thumb_tap(cv, x, y, skin, skin_sh, press=0.0, ang=-2.2, scale=1.0):
    """Большой палец, касающийся экрана в точке (x, y): кончик — в точке, сам палец уходит вниз-вправо."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang) + 180)
    k = scale * (1 - 0.04 * press)
    cv.scale(k, k)
    pts = [(-6, 0), (40, -6), (120, -2), (230, 14), (330, 40)]
    stroke(cv, pts, 92 + 6, INK, profile=[(0, 0.62), (0.25, 0.9), (1, 1.15)], caps=True)
    stroke(cv, pts, 92, skin, profile=[(0, 0.62), (0.25, 0.9), (1, 1.15)], caps=True)
    stroke(cv, [(60, 22), (200, 38), (330, 60)], 40, skin_sh, a=0.4, caps=False)
    # ноготь
    nl = rr(4, -20, 54, 38, 18)
    fillp(cv, nl, mix(skin, "#FFFFFF", 0.35), 0.9)
    outline(cv, nl, 2, mix(skin_sh, INK, 0.4), 0.7)
    stroke(cv, [(118, -34), (124, 26)], 2.2, mix(skin_sh, INK, 0.4), a=0.6)
    cv.restore()


# -------------------------------------------------------------------------------------------- блокнот
def notebook(cv, x, y, w, h, ang=0.0, lines=None, t=0.0, page="#FBF6EA", closed=0.0):
    """Блокнот сверху: левая страница-список, правая — заметки. lines: [(text, y, opts)] — рисуется ручным шрифтом."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cover = rr(-w / 2 - 14, -h / 2 - 14, w + 28, h + 28, 16)
    sh = skia.Path(cover)
    sh.offset(10, 18)
    fillp(cv, sh, "#3A2618", 0.25)
    fillp(cv, cover, "#7A3B4E")
    outline(cv, cover, 3.5, INK)
    if closed < 1:
        pw = w / 2 * (1 - closed)
        for side in (-1, 1):
            if side > 0 and closed > 0:
                continue
            pg = rr(-w / 2 if side < 0 else 0, -h / 2, w / 2, h, 6)
            fillp(cv, pg, page)
            for i in range(14):
                yy = -h / 2 + 70 + i * (h - 90) / 14
                stroke(cv, [(-w / 2 + 20 if side < 0 else 20, yy), (-20 if side < 0 else w / 2 - 20, yy)], 1.6, "#A9C1DA", a=0.7, caps=False)
            outline(cv, pg, 2.5, INK, 0.8)
        # переплёт
        stroke(cv, [(0, -h / 2), (0, h / 2)], 8, "#000000", a=0.12, caps=False)
        stroke(cv, [(0, -h / 2), (0, h / 2)], 2, INK, a=0.6, caps=False)
        if closed > 0:
            # правая половина закрывается — обложка поворачивается вокруг корешка
            k = math.cos(closed * math.pi)
            cw = w / 2 * k
            cov = rr(min(0, cw), -h / 2 - 14, abs(cw) + 14, h + 28, 14)
            fillp(cv, cov, page if k > 0 else "#7A3B4E")
            outline(cv, cov, 3, INK)
    cv.restore()


def hand_text(cv, s, x, y, size, color="#2B3A67", ang=0.0, reveal=1.0, weight="SemiBold", a=1.0):
    """«Рукописная» строка: проявление слева направо (reveal 0..1)."""
    f = font(weight, size)
    tw = f.measureText(s)
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.skew(-0.18, 0)
    if reveal < 1:
        cv.clipRect(skia.Rect.MakeXYWH(-10, -size * 1.2, (tw + 20) * max(0, reveal), size * 2))
    cv.drawString(s, 0, 0, f, paint(color, a))
    cv.restore()
    return tw


def pencil(cv, x, y, ang, L=300, w=22):
    """Карандаш: (x, y) — грифель; ang — направление от грифеля к торцу."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    tip = P([(0, 0), (40, -w / 2), (40, w / 2)], True, False)
    fillp(cv, tip, "#E8C49A")
    fillp(cv, P([(0, 0), (12, -w * 0.15), (12, w * 0.15)], True, False), "#3A3A44")
    body = rr(40, -w / 2, L - 70, w, 3)
    fillp(cv, body, "#F2B33D")
    fillp(cv, rr(40, -w / 2, L - 70, w * 0.3, 2), "#FFD27A")
    fillp(cv, rr(L - 30, -w / 2, 18, w, 2), "#C9C9CF")
    fillp(cv, rr(L - 12, -w / 2, 22, w, 8), "#E58A8A")
    outline(cv, P([(0, 0), (40, -w / 2), (L + 10, -w / 2), (L + 10, w / 2), (40, w / 2)], True, False), 2.6, INK)
    cv.restore()


# -------------------------------------------------------------------------------------- печать / тамга
def wax_seal(cv, x, y, r, t=0.0, col="#C98088", letter="A&A", a=1.0, press=0.0):
    cv.save()
    cv.translate(x, y)
    cv.scale(1 + 0.08 * press, 1 + 0.08 * press)
    n = 18
    pts = [(r * (1 + 0.07 * math.sin(i * 2.3 + 1.1)) * math.cos(2 * math.pi * i / n), r * (1 + 0.07 * math.sin(i * 2.3 + 1.1)) * math.sin(2 * math.pi * i / n)) for i in range(n)]
    blob = P(pts, True)
    sh = skia.Path(blob)
    sh.offset(r * 0.06, r * 0.1)
    fillp(cv, sh, "#3A1A20", 0.3 * a)
    fillp(cv, blob, col, a)
    inner = ell(0, 0, r * 0.68, r * 0.68)
    fillp(cv, inner, mix(col, "#000000", 0.12), a)
    fillp(cv, crescent(inner, -r * 0.05, -r * 0.06), "#FFFFFF", 0.25 * a)
    fillp(cv, crescent(blob, r * 0.08, r * 0.08), "#FFFFFF", 0.2 * a)
    f = font("Bold", r * 0.42)
    tw = f.measureText(letter)
    cv.drawString(letter, -tw / 2, r * 0.15, f, paint(mix(col, "#4A1F28", 0.55), a))
    outline(cv, blob, max(2, r * 0.04), INK, a)
    cv.restore()


# --------------------------------------------------------------------------------------- чай
def teapot(cv, x, y, s, ang=0.0, col="#2F6AA8", flip=False):
    """Чайник (кесе-узор). (x, y) — центр корпуса. Возвращает точку носика (кадр) и вектор направления носика."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    cv.scale(-s if flip else s, s)
    body = P([(-0.9, -0.2), (-0.7, -0.7), (0, -0.85), (0.7, -0.7), (0.9, -0.2), (0.75, 0.5), (0, 0.62), (-0.75, 0.5)], True)
    spout = P([(0.75, 0.05), (1.25, -0.35), (1.55, -0.78), (1.65, -0.72), (1.4, -0.2), (0.85, 0.35)], True)
    handle = op(P([(-0.85, -0.45), (-1.45, -0.4), (-1.5, 0.2), (-0.8, 0.35)], True), P([(-0.88, -0.28), (-1.25, -0.25), (-1.28, 0.1), (-0.86, 0.18)], True), "diff")
    for pth in (spout, handle):
        fillp(cv, pth, "#F5F1EA")
        outline(cv, pth, 0.03, INK)
    fillp(cv, body, "#F5F1EA")
    stroke(cv, [(-0.85, -0.05), (0, 0.06), (0.85, -0.05)], 0.12, col, caps=False)
    for i in range(5):
        a = -0.6 + i * 0.3
        cv.drawCircle(a * 1.0, -0.35, 0.07, paint(col))
    fillp(cv, crescent(body, -0.1, -0.06), "#B8C4D4", 0.6)
    outline(cv, body, 0.035, INK)
    lid = P([(-0.45, -0.78), (0, -1.02), (0.45, -0.78)], True)
    fillp(cv, lid, "#F5F1EA")
    outline(cv, lid, 0.03, INK)
    cv.drawCircle(0, -1.07, 0.09, paint(col))
    cv.restore()
    m = skia.Matrix()
    m.setTranslate(x, y)
    m.preRotate(math.degrees(ang))
    m.preScale(-s if flip else s, s)
    tip = m.mapXY(1.6, -0.76)
    base = m.mapXY(1.3, -0.4)
    return (tip.x(), tip.y()), (tip.x() - base.x(), tip.y() - base.y())


def piala(cv, x, y, s, fill_lvl=0.0, col="#2F6AA8", tea="#B5652B", t=0.0, ripple=0.0):
    """Пиала: (x, y) — центр верхнего края, s — радиус. fill_lvl 0..1."""
    rim = ell(x, y, s, s * 0.32)
    bowl = P([(x - s, y), (x - s * 0.8, y + s * 0.55), (x - s * 0.35, y + s * 0.78), (x + s * 0.35, y + s * 0.78), (x + s * 0.8, y + s * 0.55), (x + s, y)], True)
    sh = ell(x + s * 0.1, y + s * 0.85, s * 0.8, s * 0.18)
    fillp(cv, sh, "#3A2618", 0.25)
    fillp(cv, bowl, "#F7F3EC")
    stroke(cv, [(x - s * 0.92, y + s * 0.2), (x, y + s * 0.3), (x + s * 0.92, y + s * 0.2)], s * 0.09, col, caps=False)
    fillp(cv, crescent(bowl, s * 0.12, 0), "#B8C4D4", 0.5)
    outline(cv, bowl, max(2, s * 0.035), INK)
    fillp(cv, rim, "#EFE8DC")
    if fill_lvl > 0:
        k = 0.4 + 0.6 * fill_lvl
        tl = ell(x, y + s * 0.3 * (1 - fill_lvl), s * 0.93 * k, s * 0.29 * k)
        fillp(cv, tl, tea)
        cv.drawOval(skia.Rect.MakeXYWH(x - s * 0.5 * k, y + s * 0.3 * (1 - fill_lvl) - s * 0.12 * k, s * 0.4 * k, s * 0.08 * k), paint("#FFFFFF", 0.35))
        if ripple > 0:
            for i in range(2):
                rr_ = (0.3 + 0.35 * ((t * 2 + i * 0.5) % 1)) * k
                p = ell(x + s * 0.1, y + s * 0.3 * (1 - fill_lvl), s * rr_, s * rr_ * 0.31)
                outline(cv, p, 2, "#E0A06A", ripple * 0.7 * (1 - ((t * 2 + i * 0.5) % 1)))
    outline(cv, rim, max(2, s * 0.03), INK)


def tea_stream(cv, p0, v0, p1, flow, t, w=10.0):
    """Струя чая: баллистика от носика p0 (направление v0) до точки p1. flow 0..1 — толщина (0 — последняя капля)."""
    if flow <= 0.001:
        return
    n = 24
    vx, vy = v0
    L = math.hypot(vx, vy) or 1
    vx, vy = vx / L, vy / L
    pts = []
    for i in range(n + 1):
        u = i / n
        # квадратичная кривая: старт по направлению носика, конец в пиале
        c = (p0[0] + vx * 60, p0[1] + vy * 60)
        x = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0]
        y = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]
        x += math.sin(t * 40 + i) * 0.8 * u
        pts.append((x, y))
    ww = w * (0.35 + 0.65 * flow)
    stroke(cv, pts, ww + 3, "#6B3A16", profile=[(0, 1), (0.6, 0.75), (1, 0.6)], a=0.9)
    stroke(cv, pts, ww, "#C7742F", profile=[(0, 1), (0.6, 0.75), (1, 0.6)])
    stroke(cv, pts[:n // 2], ww * 0.3, "#FFD9A6", a=0.7)


def steam(cv, x, y, t, a=0.5, n=3, h=120):
    for i in range(n):
        ph = (t * 0.6 + i / n) % 1
        pts = [(x + (i - 1) * 18 + 10 * math.sin(t * 2 + i + k * 0.8), y - k * h / 5 - ph * 40) for k in range(6)]
        stroke(cv, pts, 8, "#FFFFFF", a=a * (1 - ph) * 0.6)


def place_card(cv, x, y, w, text, ang=0.0, a=1.0):
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    c = rr(-w / 2, -w * 0.28, w, w * 0.56, 8)
    fillp(cv, c, "#FFFDF7", a)
    outline(cv, c, 2.5, INK, a)
    f = font("SemiBold", w * 0.13)
    tw = f.measureText(text)
    cv.drawString(text, -tw / 2, w * 0.05, f, paint("#7A3B4E", a))
    cv.restore()


def place_setting(cv, x, y, s, t=0.0, a=1.0, flower=True, card=None):
    """Сервировка сверху: тарелка, салфетка, бокал, тень цветка."""
    cv.save()
    if flower:
        # тень от цветка (мягкая)
        def fl():
            for i in range(6):
                ang = i * math.pi / 3 + 0.3
                fillp(cv, ell(x + s * 0.9 + math.cos(ang) * s * 0.22, y - s * 0.75 + math.sin(ang) * s * 0.22, s * 0.16, s * 0.1), "#4A3A2A", 0.22 * a)
            stroke(cv, [(x + s * 0.9, y - s * 0.75), (x + s * 1.4, y - s * 0.1)], s * 0.05, "#4A3A2A", a=0.2 * a)
        blur_draw(cv, 6, fl)
    plate = ell(x, y, s, s)
    sh = ell(x + s * 0.06, y + s * 0.1, s, s)
    fillp(cv, sh, "#3A2618", 0.18 * a)
    fillp(cv, plate, "#FFFFFF", a)
    outline(cv, plate, 3, INK, a)
    outline(cv, ell(x, y, s * 0.72, s * 0.72), 2, "#C9B48A", a)
    # салфетка (сложенная) на тарелке
    nap = P([(x - s * 0.35, y - s * 0.45), (x + s * 0.3, y - s * 0.5), (x + s * 0.38, y + s * 0.42), (x - s * 0.3, y + s * 0.48)], True)
    fillp(cv, nap, "#D8A5AE", a)
    stroke(cv, [(x - s * 0.02, y - s * 0.48), (x + s * 0.04, y + s * 0.45)], 2, "#B98691", a=a)
    outline(cv, nap, 2.5, INK, a)
    # бокал
    g = ell(x + s * 1.25, y - s * 0.55, s * 0.28, s * 0.28)
    fillp(cv, g, "#EAF2F5", 0.8 * a)
    outline(cv, g, 2.5, INK, a)
    cv.drawOval(skia.Rect.MakeXYWH(x + s * 1.08, y - s * 0.72, s * 0.14, s * 0.08), paint("#FFFFFF", 0.8 * a))
    # приборы
    for dx in (-1.25, 1.25):
        stroke(cv, [(x + s * dx, y - s * 0.6), (x + s * dx, y + s * 0.6)], s * 0.07, "#B9B4AA", a=a)
    if card:
        place_card(cv, x, y + s * 1.35, s * 1.1, card, a=a)
    cv.restore()
