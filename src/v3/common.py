"""V3: общие помощники сцен — единый смартфон вместо старого Wd.phone, касания по фазам, фоны S1."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, ease_in
from engine.ink import C, mix
from v2 import world as Wd
from v3 import device as D
from v3.device import Device, paint

W, H = 1080, 1920
TAPS: list = []          # QA: [(shot, t, css_pt, frame_pt, button_rect_css)] — касание внутри кнопки
HERO = dict(cx=495, cy=800, h=1210)   # основной план продукта: поле 600×1300 вокруг (495, 820), стекло 559×1210


# ----------------------------------------------------------------------------------- единый телефон в старых планах
def _phone_v3(cv, x, y, w, ang=0.0, screen=None, h_ratio=844 / 390, lit=1.0, persp=0.0, back=False, case="#1C1A24"):
    """Совместимость с вызовами V2: тот же корпус/стекло/матрица, что и в продуктовых планах V3 (без нарисованных вырезов)."""
    h = w * 844 / 390
    pitch = math.acos(max(0.2, 1.0 - 0.35 * persp)) if persp else 0.0
    dev = Device(x, y, h, yaw=0.0, pitch=pitch, roll=ang, case=case)
    content = (lambda c: screen(c, 390, 844)) if screen is not None else None
    dev.draw(cv, content=content, lit=lit, back=back, shadow=0.3, label="v2-compat")
    return dev.m


def install():
    Wd.phone = _phone_v3
    # реплики V2-модулей (волна звонка, подписи) читают старый словарь — подставляем времена V3 в тот же объект
    import v2.edit as V2E
    from v3 import edit as E3
    V2E.CUES.clear()
    V2E.CUES.update({k: (v[0], v[1], v[2]) for k, v in E3.CUES.items() if v[3] is None})


install()


# ----------------------------------------------------------------------------------- фоны
def rose_stage(cv, g, warm=1.0):
    """Кремово-пыльно-розовая сцена S1 (цвета самого шаблона), мягкий свет, без зерна и дымки."""
    p = skia.Paint()
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, H)], [C("#F7E9E4"), C("#E9CFCB")]))
    cv.drawRect(skia.Rect.MakeWH(W, H), p)
    rg = skia.Paint()
    rg.setShader(skia.GradientShader.MakeRadial(skia.Point(520 + 40 * math.sin(g * 0.3), 420), 900,
                                                [C("#FFF8EF", 0.85 * warm), C("#FFF8EF", 0.0)]))
    cv.drawRect(skia.Rect.MakeWH(W, H), rg)
    vg = skia.Paint()
    vg.setShader(skia.GradientShader.MakeRadial(skia.Point(W / 2, H * 0.47), 1250, [C("#7A4A52", 0.0), C("#7A4A52", 0.0), C("#7A4A52", 0.28)], [0, 0.6, 1]))
    cv.drawRect(skia.Rect.MakeWH(W, H), vg)
    # тонкие лепестки-полутона по краям (не над стеклом)
    for i in range(9):
        ph = (g * 0.035 + i * 0.113) % 1
        x = (90 + i * 131) % W
        if 200 < x < 790:
            x = 60 if i % 2 else 1010
        y = 1980 - ph * 2100
        cv.save(); cv.translate(x + 20 * math.sin(g + i), y); cv.rotate(g * 25 + i * 40)
        o = skia.Path(); o.addOval(skia.Rect.MakeXYWH(-13, -7, 26, 14))
        cv.drawPath(o, paint("#E6B3BB", 0.55))
        cv.restore()


def plum_stage(cv, g, glow=(540, 160)):
    from v3.motion import backdrop
    backdrop(cv, g, "plum", glow=glow)


# ----------------------------------------------------------------------------------- касание по фазам
def tap_phase(t, t_contact, approach=0.42, hold=0.12, release=0.28):
    """→ (видимость 0..1, подлёт 0..1 (1 — над точкой), нажатие 0..1). Подлёт с замедлением, контакт, отпускание."""
    a0 = t_contact - approach
    if t < a0 - 0.05 or t > t_contact + hold + release + 0.1:
        return 0.0, 0.0, 0.0
    if t < t_contact:
        u = clamp((t - a0) / approach)
        app = 1 - (1 - u) ** 3                    # быстрый вход → замедление у стекла
        vis = clamp((t - a0 + 0.05) / 0.12)
        press = clamp((t - (t_contact - 0.05)) / 0.05)
        return vis, app, press
    if t < t_contact + hold:
        return 1.0, 1.0, 1.0
    u = clamp((t - t_contact - hold) / release)
    return 1 - clamp((u - 0.6) / 0.4), 1 - ease_in(u) * 0.9, 1 - clamp(u / 0.25)


def finger_tap(cv, dev, css_pt, t, t_contact, skin="#E9B48F", skin_sh="#C98D6A", from_dir=(0.55, 1.0), scale=None,
               rect=None, label=None, ripple=True, sleeve="#5C4A63"):
    """Палец из руки снизу-справа: кончик приходит в точку css_pt (матрица того же телефона).
    rect — прямоугольник кнопки (CSS x, y, w, h) для QA «палец внутри кнопки»."""
    vis, app, press = tap_phase(t, t_contact)
    tip = dev.map(css_pt)
    if ripple and t_contact <= t < t_contact + 0.5:
        k = (t - t_contact) / 0.5
        rp = paint("#FFFFFF", 0.85 * (1 - k), style="stroke", width=5 * (1 - k) + 1.2)
        cv.drawCircle(tip[0], tip[1], (16 + 60 * k) * dev.s / 1.4, rp)
        cv.drawCircle(tip[0], tip[1], 14 * dev.s / 1.4 * (1 - k), paint("#FFFFFF", 0.35 * (1 - k)))
    if vis <= 0:
        return
    dx, dy = from_dir
    n = math.hypot(dx, dy); dx, dy = dx / n, dy / n
    off = (1 - app) * 520
    x, y = tip[0] + dx * off, tip[1] + dy * off
    sc = scale if scale is not None else 0.95 * dev.s / 1.4
    ang = math.atan2(dy, dx)
    cv.save()
    if vis < 1:
        cv.saveLayerAlpha(None, int(255 * vis))
    # тень пальца на стекле — сжимается при касании
    sh = paint("#000000", 0.22 * (1 - 0.6 * press))
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 + 14 * (1 - app)))
    cv.drawCircle(x + 14 + 30 * (1 - app), y + 22 + 40 * (1 - app), 30 * sc, sh)
    _point_hand(cv, (x, y), ang + math.pi, sc, press, skin, skin_sh, sleeve)
    if vis < 1:
        cv.restore()
    cv.restore()
    if press >= 1.0 and D.LOG_ON[0]:
        ok = None
        if rect is not None:
            rx, ry, rw, rh = rect
            ok = rx <= css_pt[0] <= rx + rw and ry <= css_pt[1] <= ry + rh
        TAPS.append(dict(shot=D.CTX["shot"], t=round(D.CTX["t"], 3), label=label, css=list(css_pt), px=[round(v, 1) for v in tip],
                         rect=rect, inside=ok))


def _point_hand(cv, tip, ang, sc, press, skin, skin_sh, sleeve):
    """Кисть с вытянутым указательным: кончик в tip, палец смотрит по ang; кисть и рукав уходят назад (за край кадра)."""
    from v2 import hands2d as H2
    from v2.draw import P, fillp, outline, INK
    s = 230 * sc
    L = 0.78 - 0.05 * press
    ca, sa = math.cos(ang), math.sin(ang)
    side = 1 if ca < 0 else -1          # ладонь вниз при любом направлении
    lx, ly = 0.82 + L + 0.07, -0.22 * side
    bx = tip[0] - (lx * ca - ly * sa) * s
    by = tip[1] - (lx * sa + ly * ca) * s
    # предплечье + рукав назад от запястья
    back = (-ca, -sa)
    nx, ny = -sa, ca
    w0, w1 = 0.30 * s, 0.42 * s
    wx, wy = bx + back[0] * 0.05 * s, by + back[1] * 0.05 * s
    ex, ey = bx + back[0] * 2.6 * s, by + back[1] * 2.6 * s
    arm = P([(wx + nx * w0, wy + ny * w0), (ex + nx * w1, ey + ny * w1), (ex - nx * w1, ey - ny * w1), (wx - nx * w0, wy - ny * w0)], True, False)
    fillp(cv, arm, skin); outline(cv, arm, 3, INK)
    cx0, cy0 = bx + back[0] * 0.75 * s, by + back[1] * 0.75 * s
    sl = P([(cx0 + nx * w1 * 1.15, cy0 + ny * w1 * 1.15), (ex + nx * w1 * 1.3, ey + ny * w1 * 1.3), (ex - nx * w1 * 1.3, ey - ny * w1 * 1.3),
            (cx0 - nx * w1 * 1.15, cy0 - ny * w1 * 1.15)], True, False)
    fillp(cv, sl, sleeve); outline(cv, sl, 3, INK)
    H2.point(cv, bx, by, ang, s, skin, skin_sh, side=side, press=press)


def ring(cv, x, y, t, t0, col="#FFFFFF", r0=22, r1=90, dur=0.45):
    if t0 <= t < t0 + dur:
        k = (t - t0) / dur
        cv.drawCircle(x, y, r0 + (r1 - r0) * k, paint(col, 0.9 * (1 - k), style="stroke", width=6 * (1 - k) + 1))


def ease_seg(t, a, b, fn=ease_in_out):
    return fn(clamp((t - a) / (b - a))) if b > a else (1.0 if t >= b else 0.0)


def lerpd(a, b, k):
    return {kk: lerp(a[kk], b[kk], k) for kk in a}


def hero(t=None, **over):
    d = dict(HERO)
    d.update(over)
    return d


def bust(cv, name, x, y, s, g, hp, ex, a=1.0, outfit=None, width=6, ty=None, arms=True):
    """Нарисованный герой по грудь с тонким тёплым контуром (моушн-планы)."""
    from v2.act import figure
    from v3 import motion as M
    f = figure(name, outfit)
    ar = {"l": dict(target=(x - 0.75 * s, y + 2.6 * s), pose="relaxed", angle=1.6, hside=-1),
          "r": dict(target=(x + 0.8 * s, y + 2.6 * s), pose="relaxed", angle=1.6)} if arms else None
    M.outlined(cv, lambda c: f.draw(c, x, y, s, ty=(0.35 * hp.get("yaw", 0)) if ty is None else ty, head_pose=hp, expr=ex, arms=ar, t=g,
                                    light=(-0.4, -0.75), rim="#FFD7C2", rim_a=0.3), width=width, a=a)


def person_icon(cv, x, y, s, a=1.0, col="#FFF6E8"):
    """Силуэт гостя (графический знак «конок»)."""
    cv.drawCircle(x, y - 0.62 * s, 0.26 * s, paint(col, a))
    b = skia.Path()
    b.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x - 0.42 * s, y - 0.28 * s, 0.84 * s, 0.62 * s), 0.3 * s, 0.3 * s))
    cv.drawPath(b, paint(col, a))
