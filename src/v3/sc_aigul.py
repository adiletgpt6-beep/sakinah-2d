"""V3: S06 Айгүл узнаёт своё имя → S07 весь S1 в одном телефоне → S08 семья → S09 анкета → S10 «3» → три места."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, font
from v2.draw import INK, P, fillp, stroke, lerp2, glow, outline
from v2 import world as Wd
from v2.world import rr, ell, W, H
from v2.act import figure, T, ev, expr
from v2.cast import ALL
from v2 import sc_aigul as V2A
from v3 import edit as E, rec, device as D, motion as M, typo
from v3 import common as K
from v3.device import Device, paint

SK = ALL["aigul"]


# ============================================================================================ S06
def _aigul_reads(cv, t, g, push=0.0):
    """Средний план: эже на диване, телефон спинкой к нам в правой руке (ладонь сзади, большой палец на кромке).
    Глаза ведут: чтение строки → узнавание имени (брови, «Ой») → левая рука поправляет очки → улыбка растёт."""
    tt = t - 1.0
    Wd.room_bg(cv, g, blur=9)
    cv.save()
    z = 1.0 + 0.22 * push
    cv.translate(560, 1300); cv.scale(z, z); cv.translate(-560, -1300)
    f = figure("aigul")
    read = 0.5 + 0.5 * math.sin(t * 5.2) if t < 1.9 else 0.5       # глаза бегут по строке
    gl = T((0, 0.0), (0.25, 0.0), (0.65, 0.055, "io"), (5.0, 0.055))(tt)
    ex = expr("aigul", g, ev(dict(
        target=(470 + 120 * read, 1250 - 10 * read) if t < 1.9 else T((0, (520, 1250)), (3.1, (520, 1250)), (3.4, (470, 760)), (5, (470, 760)))(tt),
        lower=T((0, 0.45), (0.5, 0.45), (0.75, 0.1), (1.6, 0.3), (2.6, 0.55)),
        lid=T((0, 0.85), (0.6, 0.85), (0.8, 1.12, "out"), (1.5, 1.0)),
        brow_in=T((0, 0.25), (0.55, 0.3), (0.85, 0.7, "out"), (1.7, 0.35)),
        brow_out=T((0, 0.0), (0.7, 0.0), (0.95, 0.6, "out"), (2.0, 0.3)),
        knit=T((0, 0.35), (0.6, 0.35), (0.8, 0.0)),
        smile=T((-1, 0.0), (0.9, 0.05), (1.5, 0.55), (2.4, 0.8), (3.45, 0.85)),
        glasses_dy=gl, blush=T((0, 0.0), (1.4, 0.0), (2.4, 0.6)),
    ), tt), blink_times=(1.72, 3.2, 4.3))
    lean = T((-1, 0.0), (0.3, 0.0), (0.7, 1.0), (2.6, 0.6), (3.45, 0.3))(tt)
    hp = dict(yaw=T((-1, 0.08), (1.0, 0.12), (2.6, 0.02))(tt), pitch=T((-1, 0.38), (0.7, 0.45), (1.0, 0.3), (2.5, 0.12), (3.45, 0.05))(tt),
              roll=T((-1, 0.0), (1.0, -0.05), (2.4, 0.07), (3.45, 0.04))(tt))
    hand_up = T((-1, 0.0), (0.15, 0.0), (0.45, 1.0, "out"), (0.8, 1.0), (1.3, 0.0, "io"))(tt)
    x, y, s = 500, 1000 + 18 * lean, 540
    arms = {
        "r": dict(target=(650, 1590), pose="phone", angle=-1.75),
        "l": dict(target=lerp2((330, 2200), (x - 0.36 * s, y - 0.52 * s + 0.055 * s * clamp((tt - 0.4) / 0.3)), ease_in_out(hand_up)),
                  pose="hold" if hand_up > 0.3 else "relaxed", angle=lerp(-1.4, -1.45, hand_up), hside=1, pole=(-0.2, 0.25)),
    }
    f.draw(cv, x, y, s, ty=0.05, head_pose=hp, expr=ex, arms=arms, t=g, light=(-0.5, -0.7), rim="#9CC8FF", rim_a=0.3)
    Wd.glow(cv, 560, 1180, 520, "#DDEBFF", 0.12 + 0.05 * math.sin(g * 3))
    Device(655, 1450, 430, roll=-0.15, pitch=0.25).draw(cv, back=True, shadow=0.25, label="aigul-back")
    cv.restore()


def _shoulder_fg(cv, k):
    """Плечо и затылок эже на переднем плане (вне фокуса): шторка-переход и рамка плана через плечо."""
    def fg():
        dx = 0
        hair = ell(150 + dx, 1600, 330, 420)
        fillp(cv, hair, "#2A2030")
        fillp(cv, ell(260 + dx, 1290, 120, 110), "#2A2030")          # пучок
        sh_ = P([(-120, 1700), (210, 1560), (520, 1640), (640, 2000), (-120, 2000)], True)
        fillp(cv, sh_, "#5C4A63")
        fillp(cv, ell(330 + dx, 1500, 60, 80), mix(SK.skin, "#000000", 0.35))   # ухо в тени
    cv.save()
    cv.translate(-700 * (1 - k), 0)
    Wd.blur_draw(cv, 16, fg)
    cv.restore()


def _ots_device(t):
    k = ease_in_out(clamp((t - 4.3) / 2.2))
    return Device(lerp(470, 495, k), lerp(840, 800, k), lerp(1120, 1190, k), yaw=lerp(-0.12, -0.02, k), pitch=lerp(0.07, 0.015, k),
                  roll=lerp(0.05, 0.012, k))


def aigul(cv, t, g):
    """S06 (6,7 с). 0–4,15 лицо; 4,15–4,55 шторка через плечо; дальше — реальная передняя сторона телефона, имя ≥1 с, касание печати."""
    if t < 4.15:
        _aigul_reads(cv, t, g, push=ease_in_out(clamp((t - 3.5) / 0.65)))
        if t > 3.85:
            _shoulder_fg(cv, ease_in_out(clamp((t - 3.85) / 0.3)) * 0.65)
        return {"L07": 1450}
    Wd.room_bg(cv, g, blur=18)
    dev = _ots_device(t)
    # кадр записи: закрытый конверт с её именем; к касанию — живые кадры записи до 74
    u = t - 4.15
    idx = 44 if u < 1.2 else min(74, 44 + int((u - 1.2) * 24))
    c = dev.corners()
    rect = (min(p[0] for p in c), min(p[1] for p in c), max(p[0] for p in c), max(p[1] for p in c))
    from v2 import hands2d as H2
    H2.phone_fingers_back(cv, rect, SK.skin, SK.skin_sh, s=170, side=-1, fingers_y=(0.70, 0.78, 0.86, 0.93))
    dev.draw(cv, rec.content(rec.S1, idx), glare=clamp(1 - u / 0.6), label="S06-ots")
    if t < 6.05:
        H2.phone_grip(cv, rect, SK.skin, SK.skin_sh, s=170, side=-1, thumb_y=0.9)
    K.finger_tap(cv, dev, (195, 463), t, E.S06_TAP, SK.skin, SK.skin_sh, from_dir=(0.45, 1.0), scale=1.25 * dev.s / 1.41,
                 rect=(165, 433, 60, 60), label="S06 печать")
    _shoulder_fg(cv, 1 - ease_in_out(clamp((t - 4.15) / 0.4)) * 0.35)
    return {"L07": 1462}


# ============================================================================================ S07
def _bust(cv, x, y, s, g, hp, ex, a=1.0):
    f = figure("aigul")
    arms = {"l": dict(target=(x - 0.75 * s, y + 2.6 * s), pose="relaxed", angle=1.6, hside=-1),
            "r": dict(target=(x + 0.8 * s, y + 2.6 * s), pose="relaxed", angle=1.6)}
    M.outlined(cv, lambda c: f.draw(c, x, y, s, ty=0.35 * hp["yaw"], head_pose=hp, expr=ex, arms=arms, t=g, light=(-0.4, -0.75),
                                    rim="#FFD7C2", rim_a=0.35), width=6, a=a)


def _calendar_leaf(cv, x, y, k, g):
    """Лист отрывного календаря «20 · декабрь» вне стекла: отделяется, раскачивается, оседает."""
    if k <= 0:
        return
    sw = math.sin(g * 2.2) * 3 * (1 - clamp(k - 1)) if k < 2 else 0
    a = clamp(k * 3)
    cv.save()
    cv.translate(x, y + 30 * (1 - ease_out(clamp(k))))
    cv.rotate(-7 + sw * 2)
    sc = 0.75 + 0.25 * back_out(clamp(k), 1.6)
    cv.scale(sc, sc)
    card = rr(-100, -118, 200, 236, 22)
    sh = skia.Path(card); sh.offset(6, 14)
    psh = paint("#5A2E3A", 0.28 * a); psh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    cv.drawPath(sh, psh)
    cv.drawPath(card, paint("#FFFBF6", a))
    top = rr(-100, -118, 200, 62, 22)
    cv.save(); cv.clipPath(card, skia.ClipOp.kIntersect, True)
    cv.drawRect(skia.Rect.MakeXYWH(-100, -118, 200, 62), paint("#B9687C", a))
    cv.restore()
    for xx in (-52, 52):
        cv.drawCircle(xx, -118, 9, paint("#E7D7CF", a))
        cv.drawCircle(xx, -118, 9, paint("#7B4A55", a, style="stroke", width=2))
    f1 = font("SemiBold", 30)
    t1 = "ДЕКАБРЬ"
    cv.drawString(t1, -f1.measureText(t1) / 2, -76, f1, paint("#FFF6EE", a))
    f2 = font("Black", 112)
    t2 = "20"
    cv.drawString(t2, -f2.measureText(t2) / 2, 52, f2, paint("#8E2F4A", a))
    f3 = font("SemiBold", 26)
    t3 = "17:00"
    cv.drawString(t3, -f3.measureText(t3) / 2, 96, f3, paint("#6B4A55", a))
    cv.drawPath(card, paint("#8E5A66", a * 0.6, style="stroke", width=2))
    cv.restore()


def _pin(cv, x, y, k, g):
    """Метка места падает и оседает (отскок, тень сжимается)."""
    if k <= 0:
        return
    drop = 1 - clamp(k / 0.45)
    bounce = 0.0
    if k > 0.45:
        u = clamp((k - 0.45) / 0.5)
        bounce = abs(math.sin(u * math.pi * 2)) * (1 - u) * 0.25
    yy = y - 420 * drop ** 2 - 80 * bounce
    sq = 1 + 0.18 * (1 - clamp((k - 0.45) / 0.15)) * (k > 0.45)
    a = clamp(k * 4)
    psh = paint("#5A2E3A", 0.3 * a * (1 - 0.6 * drop)); psh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    cv.drawOval(skia.Rect.MakeXYWH(x - 44 * (1 - 0.5 * drop), y + 6, 88 * (1 - 0.5 * drop), 22), psh)
    if k > 0.45:
        K.ring(cv, x, y + 14, k, 0.45, "#B9687C", 20, 90, 0.5)
    cv.save()
    cv.translate(x, yy)
    cv.scale(sq, 1 / sq)
    pin = skia.Path()
    pin.moveTo(0, 0)
    pin.cubicTo(-18, -26, -50, -58, -50, -96)
    pin.cubicTo(-50, -126, -27, -148, 0, -148)
    pin.cubicTo(27, -148, 50, -126, 50, -96)
    pin.cubicTo(50, -58, 18, -26, 0, 0)
    pin.close()
    cv.drawPath(pin, paint("#B9687C", a))
    cv.drawPath(pin, paint("#6E2F42", a, style="stroke", width=3))
    cv.drawCircle(0, -98, 19, paint("#FFF6EE", a))
    cv.restore()


OPEN_END = 8.3    # до имён пары: открытие — визуальное, телефон меньше, эже крупно реагирует


def _pass_dev(t):
    """Основной план S1: стекло 390:844 целиком, никогда не перекрывается фигурой.
    Открытие: телефон выше/меньше, эже крупно внизу. Чтение разделов: телефон крупно, эже — в углу."""
    k_open = ease_in_out(clamp((t - 0.9) / 0.8)) * (1 - ease_in_out(clamp((t - OPEN_END) / 0.8)))
    side = ease_in_out(clamp((t - 0.9) / 0.8)) * (1 - ease_in_out(clamp((t - (E.S1_PASS_LEN - 0.7)) / 0.6)))
    cx = lerp(495, 570, side); cy = lerp(800, 785, side); h = lerp(1210, 1150, side)
    cx = lerp(cx, 610, k_open); cy = lerp(cy, 655, k_open); h = lerp(h, 960, k_open)
    br = 0.012 * math.sin(t * 0.5)
    return Device(cx, cy, h, yaw=br, pitch=0.008 * math.sin(t * 0.37)), side, k_open


def s1_pass(cv, t, g):
    K.rose_stage(cv, g)
    dev, side, k_open = _pass_dev(t)
    idx = E.seg_frame(E.S1_PASS, t)
    T08 = E.seg_time_of(E.S1_PASS, 425)       # дата
    T_VEN = E.seg_time_of(E.S1_PASS, 624)     # место
    T_MAP = E.seg_time_of(E.S1_PASS, 664)     # касание «Картадан көрүү»
    T_END = E.S1_PASS_LEN
    # объекты вне стекла (позади эже, рядом со стеклом)
    leaf_k = (t - (T08 - 0.1)) / 0.55
    leaf_out = ease_in_out(clamp((t - (T08 + 3.0)) / 0.5))
    if leaf_k > 0 and leaf_out < 1:
        cv.save(); cv.translate(-260 * leaf_out, -60 * leaf_out)
        _calendar_leaf(cv, 165, 560, leaf_k, g)
        cv.restore()
    pin_k = (t - (T_VEN + 0.15)) / 1.0
    pin_out = ease_in_out(clamp((t - (T_MAP + 1.3)) / 0.5))
    if pin_k > 0 and pin_out < 1:
        cv.save(); cv.translate(-260 * pin_out, 0)
        _pin(cv, 160, 930, pin_k, g)
        cv.restore()
    dev.draw(cv, rec.content(rec.S1, idx), label="S07 S1")
    # палец: отпускание после касания печати (подлёт был в S06) и касание кнопки карты
    K.finger_tap(cv, dev, (195, 463), t, 0.0, SK.skin, SK.skin_sh, from_dir=(0.45, 1.0), scale=1.2 * dev.s / 1.41, ripple=False)
    K.finger_tap(cv, dev, (195, 424), t, T_MAP, SK.skin, SK.skin_sh, from_dir=(0.5, 1.0), scale=1.1 * dev.s / 1.41,
                 rect=(90, 402, 210, 45), label="S07 карта")
    # эже рядом с телефоном: открытие → календарь → метка → поворот к семье
    if side > 0.02:
        look = T((0, (620, 700)), (OPEN_END, (620, 700)), (OPEN_END + 0.6, (700, 900)), (T08 - 0.2, (700, 900)), (T08 + 0.3, (165, 520)), (T08 + 2.4, (165, 520)), (T08 + 2.9, (700, 800)),
                 (T_VEN + 0.3, (700, 800)), (T_VEN + 0.9, (160, 900)), (T_MAP + 1.0, (160, 900)), (T_MAP + 1.4, (700, 820)),
                 (T_END - 1.6, (700, 820)), (T_END - 1.1, (1400, 700)), (T_END, (1400, 700)))(t)
        turn = ease_in_out(clamp((t - (T_END - 1.3)) / 0.7))
        up = clamp((900 - look[1]) / 400)
        hp = dict(yaw=lerp(0.28 if look[0] > 400 else -0.12, 0.62, turn), pitch=lerp(0.10, 0.02, turn) - 0.16 * up, roll=lerp(-0.03, 0.05, turn))
        ex = expr("aigul", g, ev(dict(target=look, smile=T((0, 0.55), (4.0, 0.8), (T08, 0.7), (T08 + 0.6, 0.85), (T_END, 0.9))(t),
                                      lower=T((0, 0.2), (3.0, 0.45), (T_END, 0.5))(t), brow_out=T((0, 0.25), (1.5, 0.55), (3.5, 0.3), (T08 + 0.2, 0.5), (T08 + 1.2, 0.3),
                                                                                       (T_END - 1.2, 0.3), (T_END - 0.8, 0.55))(t),
                                      blush=0.45, glasses_dy=0.055), t),
                  blink_times=(2.3, T08 + 0.15, T08 + 2.8, T_VEN + 0.7, T_MAP + 1.25, T_END - 1.25))
        rise = ease_out(clamp((t - 0.9) / 0.8))
        bx = lerp(140, 300, k_open); by = lerp(1690, 1610, k_open) + 260 * (1 - rise); bs = lerp(205, 330, k_open)
        if k_open > 0.3:   # открытие: глаза на телефон, восторг растёт
            ex.brow_out = max(ex.brow_out, 0.5 * k_open)
        _bust(cv, bx, by, bs, g, hp, ex, a=clamp(side * 1.5))
    return {"L08": 1478}


# ============================================================================================ S08
def family(cv, t, g):
    """Сидит мягко; дочь входит из глубины и наклоняется; муж ставит пиалу и кивает; два ответа разнесены."""
    V2A.aigul_family(cv, t, g)
    return {"L09": 1470, "L10": 1470}


# ============================================================================================ S09
def _rsvp_frame(t):
    if t < E.RSVP_A:
        return E.seg_frame(E.S1_RSVP, t), "A", t
    if t < E.RSVP_A + 1.3:
        return None, "cut", t - E.RSVP_A
    u = t - E.RSVP_A - 1.3
    return E.seg_frame(E.S1_RSVP2, u), "B", u


def rsvp(cv, t, g):
    idx, part, u = _rsvp_frame(t)
    if part == "cut":
        # короткий взгляд: эже смотрит на дочь и мужа, кивает (вместо набора пожелания)
        V2A.aigul_family(cv, 3.0 + u * 0.8, g)
        return {"L10": 1470}
    K.rose_stage(cv, g)
    dev = Device(495, 800, 1210, yaw=0.01 * math.sin(t * 0.5))
    dev.draw(cv, rec.content(rec.S1, idx), label=f"S09 {part}")
    if part == "A":
        for fr, pt, rect, lab in ((878, (195, 357.8), (45, 335, 300, 45), "Ооба, келем"), (925, (212, 536.8), (192, 518, 40, 40), "+"),
                                  (952, (212, 536.8), (192, 518, 40, 40), "+")):
            K.finger_tap(cv, dev, pt, t, E.seg_time_of(E.S1_RSVP, fr), SK.skin, SK.skin_sh, from_dir=(0.5, 1.0), rect=rect, label="S09 " + lab)
    else:
        tc = E.seg_time_of(E.S1_RSVP2, 1081)
        K.finger_tap(cv, dev, (195, 615.8), u, tc, SK.skin, SK.skin_sh, from_dir=(0.5, 1.0), rect=(90, 595, 210, 42), label="S09 Жөнөтүү")
        # «3» из строки подтверждения выходит из стекла и летит в центр (→ S10: три тарелки)
        t3 = E.seg_time_of(E.S1_RSVP2, 1110) + 0.6
        if u > t3:
            k = clamp((u - t3) / 0.9)
            src = dev.map((190, 422))
            x = lerp(src[0], 495, ease_in_out(k))
            y = lerp(src[1], 860, ease_in_out(k))
            sz = lerp(60, 520, ease_in_out(k) ** 1.4)
            a = clamp(k * 5)
            f = font("Black", sz)
            p = skia.Paint(AntiAlias=True)
            p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y - sz * 0.4), skia.Point(0, y + sz * 0.3)], [C(typo.GOLD2, a), C("#E39A2E", a)]))
            sh = paint("#5A2E3A", 0.35 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12 + sz * 0.03))
            w = f.measureText("3")
            cv.drawString("3", x - w / 2 + 6, y + sz * 0.36 + 12, f, sh)
            cv.drawString("3", x - w / 2, y + sz * 0.36, f, p)
    return {}


# ============================================================================================ S10
def table3(cv, t, g):
    """Большая «3» распадается на три тарелки с салфетками и приборами — стол на троих."""
    p = rr(-50, -50, W + 100, H + 100, 0)
    Wd.lin(cv, p, (0, 0), (0, H), "#F3E6D2", "#E6D2B4")
    glow(cv, 540, 820, 900, "#FFF5E0", 0.6)
    tb = ell(495, 860, 430, 430)
    fillp(cv, ell(515, 890, 430, 430), "#8A6A4A", 0.25)
    fillp(cv, tb, "#FFFDF7")
    outline(cv, tb, 4, INK)
    outline(cv, ell(495, 860, 395, 395), 2, "#E3D3B5")
    for i in range(7):
        a = i * 2 * math.pi / 7
        cv.drawCircle(495 + 40 * math.cos(a), 860 + 40 * math.sin(a), 30, paint("#D8A5AE"))
    cv.drawCircle(495, 860, 28, paint("#F3D27A"))
    split = ease_in_out(clamp((t - 0.15) / 0.6))
    for k in range(3):
        a = -math.pi / 2 + k * 2 * math.pi / 3
        x = 495 + 260 * math.cos(a)
        y = 860 + 260 * math.sin(a)
        appear = back_out(clamp((t - 0.55 - k * 0.12) / 0.45), 1.5)
        # три копии «3» разлетаются к своим местам и становятся тарелками
        if split < 1 or appear < 0.5:
            sx, sy = lerp(495, x, split), lerp(860, y, split)
            sz = lerp(520, 120, split)
            al = 1 - clamp((t - 0.6 - k * 0.12) / 0.25)
            if al > 0:
                f = font("Black", sz)
                pp = skia.Paint(AntiAlias=True)
                pp.setShader(skia.GradientShader.MakeLinear([skia.Point(0, sy - sz * 0.4), skia.Point(0, sy + sz * 0.3)], [C(typo.GOLD2, al), C("#E39A2E", al)]))
                cv.drawString("3", sx - f.measureText("3") / 2, sy + sz * 0.36, f, pp)
        if appear <= 0:
            continue
        cv.save()
        cv.translate(x, y)
        cv.rotate(math.degrees(a + math.pi / 2))
        cv.scale(appear, appear)
        Wd.place_setting(cv, 0, 0, 82, t=g, card=None)
        cv.restore()
    return {}
