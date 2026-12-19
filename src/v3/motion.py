"""V3: графический язык коротких демонстраций — тёмная слива/графит, тёплый свет сверху,
нарисованные герои с тонким тёплым контуром по внешнему силуэту, знаки WhatsApp и Instagram."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, ease_out, ease_in_out
from engine.ink import C

W, H = 1080, 1920
PLUM0, PLUM1 = "#2A1823", "#120B11"
GRAPH0, GRAPH1 = "#24201F", "#0F0D0D"
WA_GREEN = "#25D366"
OUTLINE = "#FFF1DE"


def P(color, a=1.0):
    p = skia.Paint(AntiAlias=True)
    p.setColor(C(color, a))
    return p


def backdrop(cv, g, mood="plum", glow=(540, 180), glow_col="#B0643F", glow_a=0.32, vignette=0.55):
    """Тёмный фон демонстраций: вертикальный градиент, тёплое пятно света, мягкая виньетка. Без зерна."""
    c0, c1 = (PLUM0, PLUM1) if mood == "plum" else (GRAPH0, GRAPH1)
    p = skia.Paint()
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [C(c0), C(c1)]))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    gx, gy = glow
    gx += 30 * math.sin(g * 0.35)
    rg = skia.Paint()
    rg.setShader(skia.GradientShader.MakeRadial(skia.Point(gx, gy), 900, [C(glow_col, glow_a), C(glow_col, 0.0)]))
    cv.drawRect(skia.Rect.MakeWH(W, H), rg)
    if vignette:
        vg = skia.Paint()
        vg.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H * 0.48), 1250, [C("#000000", 0.0), C("#000000", 0.0), C("#000000", vignette)], [0, 0.55, 1]))
        cv.drawRect(skia.Rect.MakeWH(W, H), vg)


def outlined(cv, draw_fn, width=7, color=OUTLINE, shadow=0.45, a=1.0):
    """Рисует героя в слой и добавляет тонкий тёплый контур только по внешнему силуэту + мягкую тень."""
    dil = skia.ImageFilters.Dilate(width, width)
    solid = skia.ImageFilters.ColorFilter(skia.ColorFilters.Blend(C(color, 1.0), skia.BlendMode.kSrcIn), dil)
    parts = []
    if shadow:
        sh = skia.ImageFilters.DropShadowOnly(0, 18, 18, 18, C("#000000", shadow), dil)
        parts.append(sh)
    parts += [solid, None]
    flt = skia.ImageFilters.Merge(parts)
    p = skia.Paint()
    p.setImageFilter(flt)
    if a < 1:
        p.setAlphaf(a)
    cv.saveLayer(None, p)
    draw_fn(cv)
    cv.restore()


# ------------------------------------------------------------------ знаки
_WA_GLYPH = ("M12.04 2a9.9 9.9 0 0 0-8.5 15l-1.4 5.1 5.3-1.4A9.9 9.9 0 1 0 12.04 2Zm0 18.1a8.2 8.2 0 0 1-4.2-1.2l-.3-.2-3.1.8.8-3-.2-.3a8.2 8.2 0 1 1 7 3.9Zm4.5-6.1"
             "c-.2-.1-1.5-.7-1.7-.8-.2-.1-.4-.1-.6.1l-.8 1c-.1.2-.3.2-.5.1a6.7 6.7 0 0 1-3.3-2.9c-.2-.4.2-.4.7-1.3.1-.2 0-.3 0-.4l-.8-1.8c-.2-.5-.4-.4-.6-.4h-.5a1 1 0 0 0-.7.3 "
             "3 3 0 0 0-.9 2.2 5.2 5.2 0 0 0 1.1 2.7 11.8 11.8 0 0 0 4.5 4c1.7.7 2.3.8 3.2.6.5-.1 1.5-.6 1.7-1.2.2-.6.2-1.1.2-1.2-.1-.1-.3-.2-.5-.3Z")
_wa_path = None


def wa_path():
    global _wa_path
    if _wa_path is None:
        _wa_path = skia.Path.FromSVGString(_WA_GLYPH) if hasattr(skia.Path, "FromSVGString") else skia.ParsePath.FromSVGString(_WA_GLYPH)
    return _wa_path


def wa_icon(cv, x, y, size, a=1.0, rot=0.0, scale=1.0):
    """Знак WhatsApp: зелёный круг-пузырь с белой трубкой и хвостом (глиф из каталога Sakinah.day).
    Анимируется только целиком (поворот/масштаб/свет), внутренний контур не растягивается."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(rot))
    cv.scale(scale, scale)
    s = size / 24.0
    sh = P("#000000", 0.35 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, size * 0.08))
    cv.drawCircle(0, size * 0.05, size * 0.5, sh)
    cv.drawCircle(0, 0, size * 0.5, P(WA_GREEN, a))
    cv.save()
    cv.scale(s * 0.78, s * 0.78)
    cv.translate(-12.04, -12.1)
    cv.drawPath(wa_path(), P("#FFFFFF", a))
    cv.restore()
    cv.restore()


def ig_icon(cv, x, y, size, a=1.0, rot=0.0, scale=1.0, gradient=True):
    """Знак Instagram: скруглённый квадрат (фирменный градиент только там, где узнаётся приложение),
    белая рамка камеры, объектив и точка вспышки."""
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(rot))
    cv.scale(scale, scale)
    r = size / 2
    rect = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-r, -r, size, size), size * 0.28, size * 0.28)
    sh = P("#000000", 0.35 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, size * 0.08))
    cv.save(); cv.translate(0, size * 0.05); cv.drawRRect(rect, sh); cv.restore()
    if gradient:
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeRadial(skia.Point(-r * 0.55, r * 1.05), size * 1.35,
                                                   [C("#FEDA75", a), C("#FA7E1E", a), C("#D62976", a), C("#962FBF", a), C("#4F5BD5", a)],
                                                   [0.0, 0.25, 0.5, 0.75, 1.0]))
    else:
        p = P("#1D1A20", a)
    cv.drawRRect(rect, p)
    st = skia.Paint(AntiAlias=True); st.setColor(C("#FFFFFF", a)); st.setStyle(skia.Paint.kStroke_Style); st.setStrokeWidth(size * 0.085)
    inner = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-r * 0.6, -r * 0.6, size * 0.6, size * 0.6), size * 0.17, size * 0.17)
    cv.drawRRect(inner, st)
    cv.drawCircle(0, 0, size * 0.14, st)
    cv.drawCircle(r * 0.33, -r * 0.33, size * 0.045, P("#FFFFFF", a))
    cv.restore()


def number_line(cv, text, cx, y, maxw=860, color="#FFF6E8", weight="Black", a=1.0, size=None):
    """Номер одной строкой: размер подбирается по фактической ширине глифов (не по числу символов)."""
    from engine.ink import font
    if size is None:
        size = 120
        while font(weight, size).measureText(text) > maxw and size > 40:
            size -= 2
    f = font(weight, size)
    w = f.measureText(text)
    cv.drawString(text, cx - w / 2, y, f, P(color, a))
    return size, w


def svg_path(d):
    """Минимальный разбор SVG path (M L H V C S Q A Z, абсолютные и относительные)."""
    import re
    toks = re.findall(r"[MmLlHhVvCcSsQqAaZz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?", d)
    p = skia.Path()
    i, cmd = 0, None
    cx = cy = sx = sy = 0.0
    lcx = lcy = None

    def num():
        nonlocal i
        v = float(toks[i]); i += 1
        return v

    def flag():
        nonlocal i
        t = toks[i]
        # флаги дуги могут быть слиты: "0 0 0" или "001.4"
        if len(t) > 1 and t[0] in "01" and not t.startswith(("0.", "1.")) or (len(t) > 1 and t[0] in "01" and t[1] in "01"):
            toks[i] = t[1:]
            return int(t[0])
        i += 1
        return int(float(t))

    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]; i += 1
            if cmd in "Zz":
                p.close(); cx, cy = sx, sy; lcx = None
                continue
        rel = cmd.islower()
        C_ = cmd.upper()
        ox, oy = (cx, cy) if rel else (0.0, 0.0)
        if C_ == "M":
            x, y = num() + ox, num() + oy
            p.moveTo(x, y); cx, cy = sx, sy = x, y
            cmd = "l" if rel else "L"; lcx = None
        elif C_ == "L":
            x, y = num() + ox, num() + oy; p.lineTo(x, y); cx, cy = x, y; lcx = None
        elif C_ == "H":
            x = num() + (cx if rel else 0); p.lineTo(x, cy); cx = x; lcx = None
        elif C_ == "V":
            y = num() + (cy if rel else 0); p.lineTo(cx, y); cy = y; lcx = None
        elif C_ == "C":
            x1, y1, x2, y2, x, y = num() + ox, num() + oy, num() + ox, num() + oy, num() + ox, num() + oy
            p.cubicTo(x1, y1, x2, y2, x, y); lcx, lcy = x2, y2; cx, cy = x, y
        elif C_ == "S":
            x1, y1 = (2 * cx - lcx, 2 * cy - lcy) if lcx is not None else (cx, cy)
            x2, y2, x, y = num() + ox, num() + oy, num() + ox, num() + oy
            p.cubicTo(x1, y1, x2, y2, x, y); lcx, lcy = x2, y2; cx, cy = x, y
        elif C_ == "Q":
            x1, y1, x, y = num() + ox, num() + oy, num() + ox, num() + oy
            p.quadTo(x1, y1, x, y); cx, cy = x, y; lcx = None
        elif C_ == "A":
            rx, ry, rot = num(), num(), num()
            la, sw = flag(), flag()
            x, y = num() + ox, num() + oy
            p.arcTo(rx, ry, rot, skia.Path.ArcSize.kLarge_ArcSize if la else skia.Path.ArcSize.kSmall_ArcSize,
                    skia.PathDirection.kCW if sw else skia.PathDirection.kCCW, x, y)
            cx, cy = x, y; lcx = None
    return p


def wa_path():  # noqa: F811
    global _wa_path
    if _wa_path is None:
        _wa_path = svg_path(_WA_GLYPH)
    return _wa_path
