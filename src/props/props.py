"""Реквизит: телефоны, бумага, карандаш, чайная посуда, боорсоки, лампа, стулья."""
from __future__ import annotations

import math

import numpy as np
import skia

from engine.ink import C, INK, draw_text, ellipse, fill, font, hash01, hatch, ink_line, mix, outline_path, paint, path_from, rrect


# ------------------------------------------------------------------ телефон
CASES = {"aidana": ("#C65D54", "#9A3F3B"), "azamat": ("#2E5F5C", "#1D403E"), "aigul": ("#7A3B62", "#552845")}


def quad_matrix(w, h, quad):
    """Матрица, переводящая прямоугольник (0,0,w,h) в четырёхугольник quad (TL, TR, BR, BL)."""
    m = skia.Matrix()
    src = [skia.Point(0, 0), skia.Point(w, 0), skia.Point(w, h), skia.Point(0, h)]
    dst = [skia.Point(*q) for q in quad]
    m.setPolyToPoly(src, dst)
    return m


def phone(cv, quad, owner="aidana", screen=None, lw=2.6, glare=0.0, bezel=0.045, thickness=8, screen_glow=0.0, seed=5):
    """Телефон по 4 углам корпуса (TL, TR, BR, BL). screen(cv, w, h) рисует экран в собственных
    координатах 390×844 (CSS px), либо screen — skia.Image."""
    case, case_dk = CASES.get(owner, CASES["aidana"])
    q = [tuple(p) for p in quad]
    # толщина корпуса — смещение вниз-вправо
    body = path_from(q, True, False)
    sh = skia.Path(body)
    sh.offset(thickness * 0.35, thickness)
    fill(cv, sh, case_dk)
    outline_path(cv, sh, lw, INK, seed + 1)
    # корпус со скруглением: рисуем в локальной системе
    W0, H0 = 430.0, 884.0
    m = quad_matrix(W0, H0, q)
    cv.save()
    cv.concat(m)
    r = 62
    outer = rrect(0, 0, W0, H0, r)
    fill(cv, outer, case)
    fill(cv, rrect(8, 8, W0 - 16, H0 - 16, r - 8), "#15121c")
    scr = rrect(20, 20, W0 - 40, H0 - 40, r - 18)
    cv.save()
    cv.clipPath(scr, skia.ClipOp.kIntersect, True)
    cv.translate(20, 20)
    sw, shh = W0 - 40, H0 - 40
    if screen is not None:
        cv.save()
        cv.scale(sw / 390.0, shh / 844.0)
        if isinstance(screen, skia.Image):
            cv.drawImageRect(screen, skia.Rect.MakeWH(390, 844), skia.SamplingOptions(skia.CubicResampler.Mitchell()), skia.Paint(AntiAlias=True))
        else:
            screen(cv, 390, 844)
        cv.restore()
    else:
        fill(cv, skia.Path().addRect(skia.Rect.MakeWH(sw, shh)), "#101018")
    if glare > 0:
        g = skia.GradientShader.MakeLinear([(0, 0), (sw, shh * 0.6)], [C("#ffffff", 0.0), C("#ffffff", 0.16 * glare), C("#ffffff", 0.0)], [0.25, 0.4, 0.55])
        cv.drawRect(skia.Rect.MakeWH(sw, shh), skia.Paint(Shader=g))
    cv.restore()
    # камера-«остров»
    fill(cv, rrect(W0 / 2 - 44, 32, 88, 26, 13), "#08070c")
    cv.restore()
    outline_path(cv, body, lw, INK, seed)
    # свечение экрана на окружение (для пальцев)
    return m


def screen_rect_quad(quad, inset=(20 / 430, 20 / 884)):
    """Четырёхугольник видимого экрана внутри корпуса."""
    q = np.array(quad, float)
    tl, tr, br, bl = q
    ix, iy = inset
    def at(u, v):
        top = tl + (tr - tl) * u
        bot = bl + (br - bl) * u
        return top + (bot - top) * v
    return [tuple(at(ix, iy)), tuple(at(1 - ix, iy)), tuple(at(1 - ix, 1 - iy)), tuple(at(ix, 1 - iy))]


def screen_point(quad, sx, sy):
    """Точка экрана (CSS px 390×844) → координаты мира через корпус quad."""
    W0, H0 = 430.0, 884.0
    m = quad_matrix(W0, H0, quad)
    p = m.mapXY(20 + sx * (W0 - 40) / 390.0, 20 + sy * (H0 - 40) / 844.0)
    return (p.x(), p.y())


def rect_quad(cx, cy, w, h, angle=0.0, persp=0.0):
    """Прямоугольник с поворотом и лёгкой перспективой (persp>0 — верх дальше/уже)."""
    pts = [(-w / 2 * (1 - persp), -h / 2), (w / 2 * (1 - persp), -h / 2), (w / 2, h / 2), (-w / 2, h / 2)]
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


# ------------------------------------------------------------------ экраны телефона (рисованные, не продукт)
def call_screen(name, status="Чалууда…", color="#3a3550", end_pressed=0.0, avatar="#C65D54", letter=None, t=0.0):
    def draw(cv, w, h):
        g = skia.GradientShader.MakeLinear([(0, 0), (0, h)], [C(color), C(mix(color, "#0d0b14", 0.6))])
        cv.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=g))
        cv.drawCircle(w / 2, 250, 70, paint(avatar))
        draw_text(cv, letter or name[:1], w / 2, 276, font("Bold", 72), color="#FFF6EA", stroke_w=0, shadow=False)
        draw_text(cv, name, w / 2, 380, font("SemiBold", 34), color="#FFFFFF", stroke_w=0, shadow=False)
        draw_text(cv, status, w / 2, 425, font("Medium", 24), color="#D8D2E6", stroke_w=0, shadow=False)
        # кнопки
        for i, (x, y) in enumerate(((95, 590), (195, 590), (295, 590))):
            cv.drawCircle(x, y, 36, paint("#FFFFFF", 0.16))
        r = 40 * (1 - 0.12 * end_pressed)
        cv.drawCircle(w / 2, 730, r, paint("#E0483E"))
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=9, Color=C("#FFFFFF"), StrokeCap=skia.Paint.kRound_Cap)
        arc = skia.Path()
        arc.addArc(skia.Rect.MakeXYWH(w / 2 - 20, 718, 40, 30), 200, 140)
        cv.drawPath(arc, p)
    return draw


def speaker_screen(name, t=0.0):
    """Звонок на громкой связи: волны голоса."""
    base = call_screen(name, "Динамик · 02:14", color="#2b3a5a", avatar="#B99A61", letter="А")

    def draw(cv, w, h):
        base(cv, w, h)
        for i in range(9):
            a = 0.5 + 0.5 * math.sin(t * 9 + i * 0.9)
            hh = 10 + 38 * a * (0.5 + 0.5 * math.sin(i * 1.7))
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(w / 2 - 100 + i * 25, 490 - hh / 2, 12, hh), 6, 6), paint("#FFD27A", 0.85))
    return draw


def chat_screen(title, msgs, t=0.0, highlight=None, typing=False, header="#2E5F5C", link_card=None, sent_t=None):
    """Мессенджер (условный, без бренда). msgs: [(автор|None для своих, текст, t_появления)]."""
    def draw(cv, w, h):
        fill(cv, skia.Path().addRect(skia.Rect.MakeWH(w, h)), "#EFE7DA")
        # узор фона
        for i in range(0, 30):
            x = (i * 97) % w
            y = (i * 173) % h
            cv.drawCircle(x, y, 3, paint("#D9CDB8"))
        fill(cv, skia.Path().addRect(skia.Rect.MakeWH(w, 110)), header)
        cv.drawCircle(52, 68, 24, paint("#7A3B62"))
        draw_text(cv, title[:1], 52, 78, font("Bold", 26), color="#FFFFFF", stroke_w=0, shadow=False)
        draw_text(cv, title, 90, 78, font("SemiBold", 26), color="#FFFFFF", stroke_w=0, align="left", shadow=False)
        y = 160
        fnt = font("Medium", 25)
        small = font("SemiBold", 19)
        for k, (who, text, ta) in enumerate(msgs):
            if t < ta:
                continue
            u = min(1.0, (t - ta) / 0.18)
            mine = who is None
            tw = min(340, fnt.measureText(text.replace('❤️', '')) + 36 + (34 if text.endswith('❤️') else 0))
            hh = 66 if not who or mine else 86
            x = w - tw - 18 if mine else 18
            cv.save()
            cv.translate(x + tw / 2, y + hh / 2)
            sc = 0.85 + 0.15 * u
            cv.scale(sc, sc)
            cv.translate(-(x + tw / 2), -(y + hh / 2))
            col = "#D7F2C6" if mine else "#FFFFFF"
            if highlight == k:
                col = "#FFF1B8"
            fill(cv, rrect(x, y, tw, hh, 18), col, u)
            if not mine and who:
                draw_text(cv, who, x + 18, y + 28, small, color="#7A3B62", stroke_w=0, align="left", shadow=False, a=u)
            heart = text.endswith("❤️")
            body = text.replace("❤️", "").rstrip()
            tw_ = draw_text(cv, body, x + 18, y + hh - 22, fnt, color="#1E1A2E", stroke_w=0, align="left", shadow=False, a=u)
            if heart:
                hx, hy = x + 18 + tw_ + 22, y + hh - 32
                hp = skia.Path()
                hp.moveTo(hx, hy + 9)
                hp.cubicTo(hx - 16, hy - 2, hx - 9, hy - 16, hx, hy - 7)
                hp.cubicTo(hx + 9, hy - 16, hx + 16, hy - 2, hx, hy + 9)
                hp.close()
                fill(cv, hp, "#E0384A", u)
            cv.restore()
            y += hh + 16
        if link_card is not None:
            lt, img, cap = link_card
            if t >= lt:
                u = min(1.0, (t - lt) / 0.25)
                x, tw, hh = w - 300 - 18, 300, 330
                yy = y + (1 - u) * 40
                fill(cv, rrect(x, yy, tw, hh, 18), "#D7F2C6", u)
                if img is not None:
                    cv.save()
                    cv.clipPath(rrect(x + 10, yy + 10, tw - 20, 200, 12), skia.ClipOp.kIntersect, True)
                    cv.drawImageRect(img, skia.Rect.MakeXYWH(x + 10, yy - 40, tw - 20, (tw - 20) * img.height() / img.width()), skia.SamplingOptions(skia.FilterMode.kLinear), skia.Paint(AntiAlias=True))
                    cv.restore()
                draw_text(cv, cap[0], x + 18, yy + 240, font("SemiBold", 22), color="#1E1A2E", stroke_w=0, align="left", shadow=False, a=u)
                draw_text(cv, cap[1], x + 18, yy + 272, font("Medium", 19), color="#2E5F5C", stroke_w=0, align="left", shadow=False, a=u)
                if sent_t is not None and t > sent_t:
                    draw_text(cv, "✓✓", x + tw - 22, yy + hh - 16, font("Bold", 18), color="#3B8FD0", stroke_w=0, align="right", shadow=False)
        # строка ввода
        fill(cv, rrect(14, h - 86, w - 100, 64, 32), "#FFFFFF")
        cv.drawCircle(w - 48, h - 54, 32, paint(header))
        p = path_from([(w - 60, h - 70), (w - 32, h - 54), (w - 60, h - 38), (w - 54, h - 54)], True, False)
        fill(cv, p, "#FFFFFF")
    return draw


def home_screen(t=0.0):
    def draw(cv, w, h):
        g = skia.GradientShader.MakeLinear([(0, 0), (w, h)], [C("#2b3a6a"), C("#6b4a7a")])
        cv.drawRect(skia.Rect.MakeWH(w, h), skia.Paint(Shader=g))
        draw_text(cv, "19:40", w / 2, 190, font("SemiBold", 86), color="#FFFFFF", stroke_w=0, shadow=False)
    return draw


# ------------------------------------------------------------------ бумага, карандаш
def notebook(cv, quad, lines=None, t=0.0, page="#F6EEDC", lw=2.4, corner=True, seed=9, scribbles=None, ruled="#A8B8C8"):
    """Блокнот по 4 углам листа. lines: [(текст, y_frac, x_frac, цвет, размер, alpha)] в долях листа."""
    q = [tuple(p) for p in quad]
    W0, H0 = 600.0, 820.0
    m = skia.Matrix()
    m.setPolyToPoly([skia.Point(0, 0), skia.Point(W0, 0), skia.Point(W0, H0), skia.Point(0, H0)], [skia.Point(*p) for p in q])
    # тень под блокнотом
    sh = path_from(q, True, False)
    sh.offset(6, 9)
    fill(cv, sh, "#2a1c20", 0.25)
    cv.save()
    cv.concat(m)
    sheet = skia.Path()
    sheet.moveTo(0, 0)
    sheet.lineTo(W0, 0)
    if corner:
        sheet.lineTo(W0, H0 - 70)
        sheet.lineTo(W0 - 70, H0)
    else:
        sheet.lineTo(W0, H0)
    sheet.lineTo(0, H0)
    sheet.close()
    fill(cv, sheet, page)
    cv.save()
    cv.clipPath(sheet, skia.ClipOp.kIntersect, True)
    for i in range(1, 14):
        y = i * 58
        ink_line(cv, [(0, y), (W0, y)], 1.6, C(ruled, 0.55), seed + i, taper=(0, 0), wobble=0.1, smooth=False)
    ink_line(cv, [(70, 0), (70, H0)], 1.8, C("#D98A8A", 0.7), seed + 40, taper=(0, 0), wobble=0.1, smooth=False)
    cv.restore()
    if corner:
        fl = path_from([(W0, H0 - 70), (W0 - 70, H0), (W0 - 58, H0 - 58)], True, False)
        fill(cv, fl, mix(page, "#9c8a70", 0.35))
        outline_path(cv, fl, lw * 1.1, INK, seed + 2)
    outline_path(cv, sheet, lw * 1.1, INK, seed)
    # спираль
    for i in range(9):
        x = 50 + i * 64
        cv.drawOval(skia.Rect.MakeXYWH(x, -16, 18, 34), skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=4, Color=C("#5b5566")))
    if lines:
        for (txt, yf, xf, col, size, a) in lines:
            if a <= 0:
                continue
            f = font("SemiBold", size)
            # «рукописный» вид: лёгкий наклон
            cv.save()
            cv.translate(xf * W0, yf * H0)
            cv.skew(-0.12, 0)
            draw_text(cv, txt, 0, 0, f, color=col, stroke_w=0, align="left", shadow=False, a=a)
            cv.restore()
    if scribbles:
        for sc in scribbles:
            sc(cv, W0, H0)
    cv.restore()
    return m


def strike(cv, x0, y0, x1, y1, col="#C65D54", w=5, seed=3, u=1.0):
    if u <= 0:
        return
    xe = x0 + (x1 - x0) * u
    ye = y0 + (y1 - y0) * u
    ink_line(cv, [(x0, y0), ((x0 + xe) / 2, (y0 + ye) / 2 - 3), (xe, ye)], w, C(col), seed, taper=(0.1, 0.3), wobble=0.3)


def circle_scribble(cv, cx, cy, rx, ry, u, col="#C65D54", w=5.5, seed=4, turns=1.15):
    """Обводка карандашом: незамкнутый «живой» круг, растущий от 0 до u."""
    if u <= 0:
        return
    n = 60
    pts = []
    for i in range(int(n * u) + 1):
        a = -2.2 + turns * 2 * math.pi * i / n
        r = 1 + 0.06 * math.sin(i * 0.4 + seed)
        pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
    if len(pts) > 2:
        ink_line(cv, pts, w, C(col), seed, taper=(0.15, 0.2), wobble=0.25)


def pencil(cv, tip, angle, length=260, w=20, color="#E9B64A", lw=2.2, seed=6):
    """Карандаш: tip — грифель, angle — направление от кончика к торцу."""
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    nx, ny = -sa, ca
    def P(a, b):
        return (tip[0] + ca * a + nx * b, tip[1] + sa * a + ny * b)
    cone = path_from([P(0, 0), P(w * 1.6, w / 2), P(w * 1.6, -w / 2)], True, False)
    fill(cv, cone, "#F2D9B0")
    fill(cv, path_from([P(0, 0), P(w * 0.5, w * 0.16), P(w * 0.5, -w * 0.16)], True, False), "#3a3440")
    body = path_from([P(w * 1.6, w / 2), P(length - w * 0.9, w / 2), P(length - w * 0.9, -w / 2), P(w * 1.6, -w / 2)], True, False)
    fill(cv, body, color)
    fill(cv, path_from([P(w * 1.6, w / 6), P(length - w * 0.9, w / 6), P(length - w * 0.9, -w / 6), P(w * 1.6, -w / 6)], True, False), mix(color, "#ffffff", 0.25))
    ferr = path_from([P(length - w * 0.9, w / 2), P(length - w * 0.3, w / 2), P(length - w * 0.3, -w / 2), P(length - w * 0.9, -w / 2)], True, False)
    fill(cv, ferr, "#B8B2A8")
    er = path_from([P(length - w * 0.3, w / 2), P(length, w * 0.45), P(length, -w * 0.45), P(length - w * 0.3, -w / 2)], True, False)
    fill(cv, er, "#E58C8C")
    for p in (cone, body, ferr, er):
        outline_path(cv, p, lw, INK, seed)


# ------------------------------------------------------------------ чай
def piala(cv, cx, cy, r, color="#F7F1E8", pattern="#2F6E8E", tea=0.75, steam_t=None, lw=2.6, seed=8, tilt=0.32, warm=0.0):
    """Пиала (вид чуть сверху). cy — уровень ободка."""
    ry = r * tilt
    bowl = skia.Path()
    bowl.moveTo(cx - r, cy)
    bowl.cubicTo(cx - r * 0.95, cy + r * 0.75, cx - r * 0.45, cy + r * 0.95, cx - r * 0.32, cy + r * 0.98)
    bowl.lineTo(cx + r * 0.32, cy + r * 0.98)
    bowl.cubicTo(cx + r * 0.45, cy + r * 0.95, cx + r * 0.95, cy + r * 0.75, cx + r, cy)
    bowl.arcTo(skia.Rect.MakeXYWH(cx - r, cy - ry, 2 * r, 2 * ry), 0, 180, False)
    bowl.close()
    fill(cv, bowl, color)
    cv.save()
    cv.clipPath(bowl, skia.ClipOp.kIntersect, True)
    s2 = skia.Path(bowl)
    s2.offset(r * 0.25, -r * 0.08)
    d = skia.Op(bowl, s2, skia.PathOp.kDifference_PathOp)
    if d is not None:
        cv.drawPath(d, paint("#C9BFB2", 0.8))
    # орнамент «кобальт» полосой
    band_y = cy + r * 0.38
    for i in range(7):
        a = -0.8 + i * 0.27
        x = cx + r * 0.9 * math.sin(a)
        cv.drawOval(skia.Rect.MakeXYWH(x - r * 0.07, band_y - r * 0.05 + abs(a) * r * 0.08, r * 0.14, r * 0.10), paint(pattern, 0.85))
    ink_line(cv, [(cx - r * 0.92, cy + r * 0.2), (cx, cy + r * 0.27), (cx + r * 0.92, cy + r * 0.2)], lw * 0.9, C(pattern), seed + 1, alpha=0.9)
    cv.restore()
    outline_path(cv, bowl, lw, INK, seed)
    rim = ellipse(cx, cy, r, ry)
    fill(cv, rim, mix(color, "#ffffff", 0.3))
    inner = ellipse(cx, cy + ry * 0.06, r * 0.9, ry * 0.82)
    fill(cv, inner, "#E8DED0")
    if tea > 0:
        tl = ellipse(cx, cy + ry * 0.18, r * 0.84 * (0.6 + 0.4 * tea), ry * 0.64 * (0.6 + 0.4 * tea))
        fill(cv, tl, mix("#9A5A2A", "#C98A4A", warm))
        cv.drawOval(skia.Rect.MakeXYWH(cx - r * 0.3, cy + ry * 0.0, r * 0.25, ry * 0.25), paint("#FFE3B0", 0.45))
    outline_path(cv, rim, lw, INK, seed + 2)
    if steam_t is not None:
        for i in range(2):
            ph = steam_t * 0.9 + i * 0.5
            pts = [(cx - r * 0.2 + i * r * 0.35 + 10 * math.sin(ph * 3 + k * 0.8), cy - k * r * 0.35 - r * 0.2) for k in range(5)]
            ink_line(cv, pts, lw * 2.2, C("#FFFFFF"), seed + 10 + i, taper=(0.4, 0.6), alpha=0.35)


def teapot(cv, cx, cy, s, color="#F4EEE4", pattern="#2F6E8E", lw=2.6, seed=12, spout_tilt=0.0):
    """Чайник. (cx, cy) — центр тела, s — радиус тела. spout_tilt — наклон при разливе (град)."""
    cv.save()
    cv.translate(cx, cy)
    cv.rotate(spout_tilt)
    body = skia.Path()
    body.addOval(skia.Rect.MakeXYWH(-s, -s * 0.8, 2 * s, 1.7 * s))
    spout = path_from([(s * 0.75, -s * 0.05), (s * 1.35, -s * 0.55), (s * 1.6, -s * 0.85), (s * 1.66, -s * 0.72), (s * 1.3, -s * 0.3), (s * 0.85, s * 0.35)], True, True)
    handle = skia.Path()
    handle.addOval(skia.Rect.MakeXYWH(-s * 1.55, -s * 0.55, s * 0.9, s * 0.95))
    hole = skia.Path()
    hole.addOval(skia.Rect.MakeXYWH(-s * 1.38, -s * 0.38, s * 0.56, s * 0.6))
    handle = skia.Op(handle, hole, skia.PathOp.kDifference_PathOp)
    for p in (handle, spout):
        fill(cv, p, color)
        outline_path(cv, p, lw, INK, seed)
    fill(cv, body, color)
    cv.save()
    cv.clipPath(body, skia.ClipOp.kIntersect, True)
    s2 = skia.Path(body)
    s2.offset(s * 0.3, -s * 0.15)
    d = skia.Op(body, s2, skia.PathOp.kDifference_PathOp)
    if d is not None:
        cv.drawPath(d, paint("#C9BFB2", 0.85))
    for i in range(5):
        a = -1.0 + i * 0.5
        cv.drawCircle(s * 0.85 * math.sin(a), s * 0.15 + abs(a) * s * 0.05, s * 0.13, paint(pattern, 0.85))
        cv.drawCircle(s * 0.85 * math.sin(a), s * 0.15 + abs(a) * s * 0.05, s * 0.06, paint(color))
    cv.restore()
    outline_path(cv, body, lw, INK, seed + 1)
    lid = ellipse(0, -s * 0.78, s * 0.5, s * 0.16)
    fill(cv, lid, color)
    outline_path(cv, lid, lw, INK, seed + 2)
    knob = ellipse(0, -s * 0.94, s * 0.13, s * 0.1)
    fill(cv, knob, pattern)
    outline_path(cv, knob, lw, INK, seed + 3)
    cv.restore()


def boorsok_plate(cv, cx, cy, r, lw=2.4, seed=15, n=11):
    plate = ellipse(cx, cy, r, r * 0.34)
    fill(cv, plate, "#F2EBDF")
    outline_path(cv, plate, lw, INK, seed)
    fill(cv, ellipse(cx, cy, r * 0.8, r * 0.26), "#E4D9C8")
    for i in range(n):
        a = hash01(i, seed) * 6.28
        rr = r * 0.55 * math.sqrt(hash01(i, seed + 1))
        x = cx + rr * math.cos(a)
        y = cy - r * 0.08 + rr * 0.32 * math.sin(a) - (i % 3) * r * 0.05
        w = r * (0.24 + 0.05 * hash01(i, 3))
        p = rrect(x - w / 2, y - w * 0.33, w, w * 0.66, w * 0.25)
        p.transform(skia.Matrix.RotateDeg(hash01(i, 9) * 50 - 25, (x, y)))
        fill(cv, p, mix("#D89A4E", "#B8752F", hash01(i, 5)))
        cv.drawOval(skia.Rect.MakeXYWH(x - w * 0.2, y - w * 0.22, w * 0.3, w * 0.14), paint("#F2C27A", 0.7))
        outline_path(cv, p, lw * 0.85, INK, seed + i)


def pendant_lamp(cv, cx, y_top, cord_len, r, color="#F3B565", lw=2.6, glow=1.0, seed=18, swing=0.0):
    x = cx + swing
    ink_line(cv, [(cx, y_top), (x, y_top + cord_len)], lw, INK, seed, taper=(0, 0))
    shade = path_from([(x - r * 0.28, y_top + cord_len), (x + r * 0.28, y_top + cord_len), (x + r, y_top + cord_len + r * 0.78), (x - r, y_top + cord_len + r * 0.78)], True, False)
    fill(cv, shade, "#2F6E6A")
    hatch(cv, shade, angle=70, gap=9, width=1.2, a=0.35, seed=seed + 2)
    outline_path(cv, shade, lw, INK, seed + 1)
    rim = ellipse(x, y_top + cord_len + r * 0.78, r, r * 0.16)
    fill(cv, rim, "#FFE7B5")
    outline_path(cv, rim, lw, INK, seed + 3)
    return (x, y_top + cord_len + r * 0.85)


def chair_back(cv, cx, cy, w, h, color="#B87A4B", lit=0.0, lw=2.6, seed=20, cover="#F6EEDC", bow=None):
    """Спинка стула для праздничного зала (с чехлом и бантом)."""
    p = path_from([(cx - w / 2, cy + h / 2), (cx - w / 2, cy - h * 0.3), (cx - w * 0.35, cy - h / 2), (cx + w * 0.35, cy - h / 2),
                   (cx + w / 2, cy - h * 0.3), (cx + w / 2, cy + h / 2)], True, True)
    fill(cv, p, mix(cover, "#FFE2A8", lit * 0.6))
    cv.save()
    cv.clipPath(p, skia.ClipOp.kIntersect, True)
    s2 = skia.Path(p)
    s2.offset(-w * 0.16, -h * 0.06)
    d = skia.Op(p, s2, skia.PathOp.kDifference_PathOp)
    if d is not None:
        cv.drawPath(d, paint("#D8C6A8", 0.8))
    cv.restore()
    outline_path(cv, p, lw, INK, seed)
    if bow:
        bx, by = cx, cy + h * 0.05
        for s in (-1, 1):
            loop = ellipse(bx + s * w * 0.12, by, w * 0.12, h * 0.07, s * 20)
            fill(cv, loop, bow)
            outline_path(cv, loop, lw * 0.8, INK, seed + 2 + s)
        knot = ellipse(bx, by, w * 0.04, h * 0.05)
        fill(cv, knot, bow)
        outline_path(cv, knot, lw * 0.8, INK, seed + 5)


def chiavari(cv, cx, base_y, h, lit=0.0, lw=3.2, seed=30, sash="#D8A5AE", gold="#D9A94E"):
    """Свадебный стул «кьявари» со спины: золотая рама, перекладины, сиденье, лента с бантом.
    base_y — уровень пола у задних ножек, h — высота спинки над сиденьем."""
    from engine.ink import C as _C
    w = h * 0.42
    seat_y = base_y - h * 0.62
    top_y = seat_y - h
    g = mix(gold, "#FFF0C0", lit * 0.4)
    gd = mix(gold, "#7a5320", 0.45)

    def bar(p0, p1, wd):
        pth = path_from([p0, p1], False, False)
        cv.drawPath(pth, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=wd + 2 * lw, Color=INK, StrokeCap=skia.Paint.kRound_Cap))
        cv.drawPath(pth, skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=wd, Color=_C(g), StrokeCap=skia.Paint.kRound_Cap))
    # ножки
    for s in (-1, 1):
        bar((cx + s * w * 0.5, seat_y), (cx + s * w * 0.56, base_y), h * 0.05)
        bar((cx + s * w * 0.35, seat_y + h * 0.05), (cx + s * w * 0.4, base_y - h * 0.08), h * 0.04)
    # сиденье (подушка)
    cush = rrect(cx - w * 0.62, seat_y - h * 0.07, w * 1.24, h * 0.14, h * 0.05)
    fill(cv, cush, "#F6EEDC")
    outline_path(cv, cush, lw, INK, seed + 1)
    # стойки спинки
    for s in (-1, 1):
        bar((cx + s * w * 0.5, seat_y - h * 0.05), (cx + s * w * 0.46, top_y), h * 0.055)
    for k, yy in enumerate((0.0, 0.18, 0.36)):
        bar((cx - w * 0.47, top_y + h * yy + h * 0.04), (cx + w * 0.47, top_y + h * yy + h * 0.04), h * 0.045)
    for k in range(4):
        x = cx - w * 0.3 + k * w * 0.2
        bar((x, top_y + h * 0.42), (x, seat_y - h * 0.08), h * 0.022)
    # лента-шарф и бант
    band = path_from([(cx - w * 0.52, top_y + h * 0.55), (cx + w * 0.52, top_y + h * 0.55), (cx + w * 0.52, top_y + h * 0.72), (cx - w * 0.52, top_y + h * 0.72)], True, False)
    fill(cv, band, sash)
    outline_path(cv, band, lw, INK, seed + 2)
    bx, by = cx, top_y + h * 0.635
    for s in (-1, 1):
        loop = ellipse(bx + s * w * 0.2, by, w * 0.2, h * 0.1, s * 18)
        fill(cv, loop, mix(sash, "#ffffff", 0.15))
        outline_path(cv, loop, lw * 0.9, INK, seed + 3 + s)
        tail = path_from([(bx, by), (bx + s * w * 0.16, by + h * 0.34), (bx + s * w * 0.04, by + h * 0.3)], True, False)
        fill(cv, tail, sash)
        outline_path(cv, tail, lw * 0.9, INK, seed + 6 + s)
    knot = ellipse(bx, by, w * 0.07, h * 0.06)
    fill(cv, knot, mix(sash, "#7a3040", 0.2))
    outline_path(cv, knot, lw * 0.9, INK, seed + 9)
