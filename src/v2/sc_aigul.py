"""V2: S06 эже открывает приглашение, S07 детали S1, S08 семья, S09 RSVP, S10 стол на троих."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, paint, font
from v2.draw import INK, P, fillp, op, crescent, stroke, clip_draw, lerp2, qbez, glow, outline
from v2 import world as Wd
from v2.world import rr, ell, W, H
from v2.act import figure, T, ev, expr
from v2.cast import ALL
from v2 import cap, ui
from v2.edit import CUES

S1 = "s1"


def seated_lower(cv, x, y, s, skirt="#3A3046", skirt_sh="#2A2234", shoe="#2B2B30", knees_dx=0.0, sofa_y=None):
    """Сидящая фигура анфас: таз на подушке дивана (кромка сиденья — sofa_y), бёдра к зрителю (укорочены),
    колени, голени вниз до пола. x, y — яремная ямка, s — высота головы."""
    hip_y = y + 1.62 * s
    knee_y = hip_y + 0.40 * s
    foot_y = knee_y + 1.40 * s
    hw = 0.66 * s
    sk = P([(x - hw, hip_y - 0.15 * s), (x + hw, hip_y - 0.15 * s), (x + hw * 1.08 + knees_dx * s, knee_y), (x + 0.62 * s + knees_dx * s, knee_y + 0.25 * s),
            (x + 0.05 * s, knee_y + 0.32 * s), (x - 0.62 * s + knees_dx * s, knee_y + 0.25 * s), (x - hw * 1.08 + knees_dx * s, knee_y)], True)
    # голени
    for side in (-1, 1):
        kx = x + side * 0.32 * s + knees_dx * s
        leg = P([(kx - 0.17 * s, knee_y + 0.1 * s), (kx + 0.17 * s, knee_y + 0.1 * s), (kx + 0.12 * s + side * 0.03 * s, foot_y - 0.1 * s), (kx - 0.12 * s + side * 0.03 * s, foot_y - 0.1 * s)], True)
        fillp(cv, leg, skirt_sh)
        outline(cv, leg, 3, INK)
        shoe_p = P([(kx - 0.16 * s + side * 0.03 * s, foot_y - 0.14 * s), (kx + 0.16 * s + side * 0.03 * s, foot_y - 0.14 * s), (kx + 0.2 * s + side * 0.05 * s, foot_y + 0.02 * s), (kx - 0.2 * s + side * 0.05 * s, foot_y + 0.02 * s)], True)
        fillp(cv, shoe_p, shoe)
        outline(cv, shoe_p, 3, INK)
    fillp(cv, sk, skirt)
    # верхняя плоскость колен (бёдра горизонтально, к зрителю) — светлее
    lap = P([(x - hw * 0.95, hip_y - 0.05 * s), (x + hw * 0.95, hip_y - 0.05 * s), (x + hw * 1.02 + knees_dx * s, knee_y - 0.02 * s), (x - hw * 1.02 + knees_dx * s, knee_y - 0.02 * s)], True)
    fillp(cv, lap, mix(skirt, "#FFFFFF", 0.12))
    for side in (-1, 1):
        kx = x + side * 0.32 * s + knees_dx * s
        fillp(cv, ell(kx, knee_y + 0.02 * s, 0.24 * s, 0.09 * s), mix(skirt, "#FFFFFF", 0.18), 0.8)
    # складки к коленям и сжатие подушки
    for side in (-1, 1):
        stroke(cv, qbez((x + side * 0.1 * s, hip_y), (x + side * 0.25 * s, knee_y - 0.1 * s), (x + side * 0.32 * s + knees_dx * s, knee_y + 0.22 * s)), 0.02 * s, skirt_sh, a=0.8)
    fillp(cv, crescent(sk, 0.04 * s, -0.05 * s), skirt_sh, 0.6)
    outline(cv, sk, 3, INK)
    return dict(hip_y=hip_y, knee_y=knee_y, foot_y=foot_y)


# =========================================================================================== S06
def aigul_open(cv, t, g):
    # 0–1.1: экран (настоящий S1, закрытый конверт с её именем) — читаем имя
    if t < 1.1:
        Wd.room_bg(cv, g, blur=14)
        to = cap.big(cv, S1, 62, scale=3.0, focus=(195, 175 + 12 * t), center=(495, 760))
        Wd.glow(cv, 495, 820, 500, "#FFFFFF", 0.0)
        return
    if t >= 4.55:
        return _s1_open(cv, t - 4.55, g)
    tt = t - 1.1
    Wd.room_bg(cv, g, blur=9)
    f = figure("aigul")
    # кривые: прищур → опускает очки пальцем → брови вверх («Ой») → тёплая улыбка → смех
    gl = T((0, 0.0), (0.25, 0.0), (0.65, 0.055, "io"), (3.45, 0.055))(tt)
    ex = expr("aigul", g, ev(dict(
        target=T((0, (520, 1250)), (3.45, (520, 1250))),
        lower=T((0, 0.45), (0.5, 0.45), (0.75, 0.1), (1.6, 0.3), (2.6, 0.55)),
        lid=T((0, 0.85), (0.6, 0.85), (0.8, 1.12, "out"), (1.5, 1.0)),
        brow_in=T((0, 0.25), (0.55, 0.3), (0.85, 0.7, "out"), (1.7, 0.35)),
        brow_out=T((0, 0.0), (0.7, 0.0), (0.95, 0.6, "out"), (2.0, 0.3)),
        knit=T((0, 0.35), (0.6, 0.35), (0.8, 0.0)),
        smile=T((0, 0.0), (0.9, 0.05), (1.5, 0.55), (2.4, 0.8), (3.45, 0.85)),
        glasses_dy=gl, blush=T((0, 0.0), (1.4, 0.0), (2.4, 0.6)),
    ), tt), blink_times=(0.72, 2.2))
    lean = T((0, 0.0), (0.3, 0.0), (0.7, 1.0), (2.6, 0.6), (3.45, 0.3))(tt)
    hp = dict(yaw=T((0, 0.08), (1.0, 0.12), (2.6, 0.02))(tt), pitch=T((0, 0.38), (0.7, 0.45), (1.0, 0.3), (2.5, 0.12), (3.45, 0.05))(tt),
              roll=T((0, 0.0), (1.0, -0.05), (2.4, 0.07), (3.45, 0.04))(tt))
    hand_up = T((0, 0.0), (0.15, 0.0), (0.45, 1.0, "out"), (0.8, 1.0), (1.3, 0.0, "io"))(tt)
    x, y, s = 500, 1000 + 18 * lean, 540
    arms = {
        "r": dict(target=(650, 1590), pose="phone", angle=-1.75),
        "l": dict(target=lerp2((330, 2200), (x - 0.36 * s, y - 0.52 * s + 0.055 * s * clamp((tt - 0.4) / 0.3)), ease_in_out(hand_up)),
                  pose="hold" if hand_up > 0.3 else "relaxed", angle=lerp(-1.4, -1.45, hand_up), hside=1, pole=(-0.2, 0.25)),
    }
    f.draw(cv, x, y, s, ty=0.05, head_pose=hp, expr=ex, arms=arms, t=g, light=(-0.5, -0.7), rim="#9CC8FF", rim_a=0.3)
    # свет экрана на лице
    Wd.glow(cv, 560, 1180, 520, "#DDEBFF", 0.12)
    Wd.phone(cv, 655, 1450, 200, ang=-0.15, back=True)


def _s1_open(cv, t, g):
    """Касание печати и раскрытие S1 (реальная запись), ускорено ×2.6 в «дымке»."""
    idx = cap.seq(t, [(0.0, 0.35, 60, 64), (0.35, 2.85, 64, 262)])
    Wd.room_bg(cv, g, blur=14)
    to = cap.big(cv, S1, idx, scale=2.25, focus=(195, 470), center=(495, 900))
    if t < 0.55:
        sk = ALL["aigul"]
        px, py = to((195, 463))
        cap.thumb(cv, px + 6, py + 10, sk.skin, sk.skin_sh, press=1.0 if 0.25 < t < 0.45 else 0.0, scale=1.15)


# =========================================================================================== S07
def s1_details(cv, t, g):
    """Имена → строка даты (не крупное «Декабрь») → место и кнопка карты. Реальная запись S1."""
    Wd.room_bg(cv, g, blur=14)
    if t < 1.15:
        to = cap.big(cv, S1, cap.seq(t, [(0, 1.15, 262, 285)]), scale=2.3, focus=(195, 250), center=(495, 860))
    elif t < 3.1:
        u = t - 1.15
        idx = cap.seq(u, [(0, 0.75, 321, 357), (0.75, 2.0, 357, 400)])
        z = lerp(2.3, 3.4, ease_in_out(clamp((u - 0.6) / 0.6)))
        fy = lerp(400, 445, ease_in_out(clamp((u - 0.6) / 0.6)))
        to = cap.big(cv, S1, idx, scale=z, focus=(195, fy), center=(495, 860))
        if u > 1.0:
            a = ease_out(clamp((u - 1.0) / 0.3))
            x0, y0 = to((62, 430)); x1, y1 = to((328, 462))
            p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=7, Color=C("#7A3B62", 0.85 * a))
            cv.drawRoundRect(skia.Rect.MakeLTRB(x0 - 16, y0 - 12, x1 + 16, y1 + 12), 40, 40, p)
    else:
        u = t - 3.1
        idx = cap.seq(u, [(0, 0.9, 420, 461), (0.9, 1.9, 461, 495), (1.9, 2.9, 495, 520)])
        to = cap.big(cv, S1, idx, scale=2.5, focus=(195, 330), center=(495, 860))
        mx, my = to((195, 431))
        sk = ALL["aigul"]
        if 1.4 < u < 2.3:
            press = 1.0 if 1.85 < u < 2.05 else 0.0
            cap.thumb(cv, mx + 30, my + 14, sk.skin, sk.skin_sh, press=press, scale=1.1)
        if u > 1.95:
            k = clamp((u - 1.95) / 0.45)
            pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - k) + 1, Color=C("#FFFFFF", 0.9 * (1 - k)))
            cv.drawCircle(mx, my, 30 + 90 * k, pp)


# =========================================================================================== S08
def aigul_family(cv, t, g):
    """Эже поворачивается к семье: муж за столом справа, дочь входит слева из-за дивана."""
    cv.translate(495, 1000)
    z = 1.18 + 0.02 * t
    cv.scale(z, z)
    cv.translate(-520, -1010)
    Wd.room_bg(cv, g)
    # стол мужа (справа, дальний план)
    fh = figure("husband")
    hz = ev(dict(target=T((0, (840, 1120)), (0.6, (420, 640)), (4.0, (420, 640)))), t)
    eh = expr("husband", g, ev(dict(target=hz["target"], smile=T((0, 0.0), (0.9, 0.35), (2.2, 0.6)), lower=T((0, 0.0), (1.0, 0.4)),
                                   brow_out=T((0, 0.0), (0.8, 0.35), (1.6, 0.15))), t), blink_times=(0.55, 2.4))
    fh.draw(cv, 905, 860, 158, ty=-0.45, head_pose=dict(yaw=T((0, -0.1), (0.6, -0.5))(t), pitch=T((0, 0.35), (0.6, 0.05))(t),
                                                         roll=T((0, 0.0), (2.0, 0.06), (2.6, 0.0))(t)),
            expr=eh, arms={"l": dict(target=(840, 1110), pose="cup", angle=-0.9, hside=-1), "r": dict(target=(985, 1120), pose="relaxed", angle=-1.8)},
            t=g, parts="body")
    tb = rr(740, 1100, 420, 40, 10)
    fillp(cv, tb, "#8F5F38"); outline(cv, tb, 3, INK)
    fillp(cv, rr(780, 1140, 340, 300, 0), "#7A5232"); outline(cv, rr(780, 1140, 340, 300, 0), 3, INK)
    Wd.piala(cv, 850, 1090, 30, fill_lvl=1.0)
    fh.draw(cv, 905, 860, 158, ty=-0.45, arms={"l": dict(target=(840, 1110), pose="cup", angle=-0.9, hside=-1), "r": dict(target=(985, 1120), pose="relaxed", angle=-1.8)},
            t=g, parts="arms")
    # дочь входит слева (за спинкой дивана)
    ent = ease_out(clamp(t / 0.9))
    fd = figure("daughter")
    ed = expr("daughter", g, ev(dict(target=(480, 760), smile=T((0, 0.4), (2.4, 0.5), (2.6, 0.9)), lower=T((0, 0.2), (2.5, 0.55)),
                                    brow_out=T((0, 0.2), (2.4, 0.2), (2.6, 0.6), (3.4, 0.3))), t), blink_times=(1.1, 3.4))
    nod = 0.12 * math.sin(clamp((t - 2.6) / 0.6) * math.pi * 2) if 2.6 < t < 3.2 else 0
    dx = lerp(-260, 170, ent)
    fd.draw(cv, dx, 820 - 20 * math.sin(ent * math.pi * 3) * (1 - ent), 168, ty=0.35, head_pose=dict(yaw=0.4, pitch=0.12 + nod, roll=0.05), expr=ed,
            arms={"r": dict(target=(dx + 190, 1130), pose="relaxed", angle=-0.6)}, t=g)
    # диван и эже
    Wd.sofa(cv, 150, 1240, 520)
    fa = figure("aigul")
    look = T((0, 0.0), (0.45, 0.0), (0.8, 1.0, "out"), (1.7, 1.0), (2.05, -1.0, "io"), (4.0, -1.0))(t)
    ea = expr("aigul", g, ev(dict(target=(850, 760) if look > 0 else (170, 720), smile=T((0, 0.7), (4.0, 0.85)), lower=0.45,
                                 brow_out=T((0, 0.3), (0.7, 0.5), (2.0, 0.55)), glasses_dy=0.0, blush=0.4), t), blink_times=(0.62, 1.95))
    x, y, s = 410, 1240 - 1.58 * 200, 200
    lo = seated_lower(cv, x, y, s, sofa_y=1240)
    fa.draw(cv, x, y, s, ty=0.25 * look, head_pose=dict(yaw=0.5 * look, pitch=0.08, roll=-0.05 * look), expr=ea,
            arms={"r": dict(target=(x + 120, y + 1.72 * s), pose="phone", angle=-1.2), "l": dict(target=(x - 110, y + 1.75 * s), pose="relaxed", angle=-0.6)},
            t=g, bottom=1.65)
    Wd.phone(cv, x + 140, y + 1.68 * s, 66, ang=-0.9, persp=0.5, back=True)


# =========================================================================================== S09
def rsvp(cv, t, g):
    """Реальная анкета S1: «Ооба, келем» → + + = 3 → (заметка уже введена) жөнөтүү → подтверждение."""
    Wd.room_bg(cv, g, blur=14)
    segs = [(0.0, 0.7, 560, 577), (0.7, 1.5, 590, 618), (1.5, 2.6, 628, 668), (2.6, 2.75, 768, 768), (2.75, 3.3, 768, 790), (3.3, 5.5, 800, 840)]
    idx = cap.seq(t, segs)
    focus_y = 400 if t < 2.6 else 520
    if t >= 3.3:
        focus_y = 330
    to = cap.big(cv, S1, idx, scale=2.45, focus=(195, focus_y), center=(495, 860))
    sk = ALL["aigul"]
    taps = [(1.0, (195, 357.8)), (1.75, (212, 537)), (2.25, (212, 537)), (2.95, (195, 615.8))]
    for tt, pt in taps:
        if tt - 0.35 < t < tt + 0.3:
            px, py = to(pt)
            cap.thumb(cv, px + 8, py + 12, sk.skin, sk.skin_sh, press=1.0 if abs(t - tt) < 0.09 else 0.0, scale=1.05)
        if tt <= t < tt + 0.45:
            px, py = to(pt)
            k = (t - tt) / 0.45
            pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - k) + 1, Color=C("#FFFFFF", 0.9 * (1 - k)))
            cv.drawCircle(px, py, 24 + 70 * k, pp)
    if 2.3 < t < 2.6:
        # число гостей — 3: обводка поля счётчика
        x0, y0 = to((150, 520)); x1, y1 = to((245, 555))
    if t > 3.6:
        a = ease_out(clamp((t - 3.6) / 0.3))
        x0, y0 = to((55, 382)); x1, y1 = to((335, 432))
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=7, Color=C("#7A3B62", 0.85 * a))
        cv.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), 36, 36, p)


# =========================================================================================== S10
def table3(cv, t, g):
    """«3» из подтверждения → праздничный стол сверху: три места (салфетка, бокал, тень цветка)."""
    p = rr(-50, -50, W + 100, H + 100, 0)
    Wd.lin(cv, p, (0, 0), (0, H), "#F3E6D2", "#E6D2B4")
    glow(cv, 540, 820, 900, "#FFF5E0", 0.6)
    tb = ell(495, 860, 430, 430)
    sh = ell(515, 890, 430, 430)
    fillp(cv, sh, "#8A6A4A", 0.25)
    fillp(cv, tb, "#FFFDF7")
    outline(cv, tb, 4, INK)
    outline(cv, ell(495, 860, 395, 395), 2, "#E3D3B5")
    # центр: композиция из цветов
    for i in range(7):
        a = i * 2 * math.pi / 7
        cv.drawCircle(495 + 40 * math.cos(a), 860 + 40 * math.sin(a), 30, paint("#D8A5AE"))
    cv.drawCircle(495, 860, 28, paint("#F3D27A"))
    for k in range(3):
        a = -math.pi / 2 + k * 2 * math.pi / 3
        appear = back_out(clamp((t - 0.6 - k * 0.28) / 0.45), 1.5)
        if appear <= 0:
            continue
        x = 495 + 260 * math.cos(a)
        y = 860 + 260 * math.sin(a)
        cv.save()
        cv.translate(x, y)
        cv.rotate(math.degrees(a + math.pi / 2))
        cv.scale(appear, appear)
        Wd.place_setting(cv, 0, 0, 82, t=g, card=None)
        cv.restore()
    # большая «3» уходит в стол
    u = clamp(t / 0.9)
    if u < 1:
        f = font("Black", 520)
        a = 1 - ease_in_out(u)
        cv.save()
        cv.translate(495, 860)
        cv.scale(1 + 0.4 * u, 1 + 0.4 * u)
        tw = f.measureText("3")
        cv.drawString("3", -tw / 2, 180, f, paint("#7A3B62", a))
        cv.restore()
    ui.title(cv, "3 орун", 495, 1380, t, 1.6, size=64)
