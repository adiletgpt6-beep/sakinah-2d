"""V3: панель жениха и невесты на том же смартфоне — S11 117→120, S12 отказ Бакыта с причиной, S13 личная ссылка Нургүл."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, font
from v2.act import T, ev, expr
from v2.cast import ALL
from v3 import edit as E, rec, typo, motion as M
from v3 import common as K
from v3.device import Device, paint, callout

PN = rec.PANEL
AZA, AID = ALL["azamat"], ALL["aidana"]
ROW_AIGUL = (8, 622, 374, 84)          # строка «Айгүл эже · Келет 3 киши» (CSS, кадр 69+)
STAT_TOTAL = (137, 295, 118, 75)       # карточка «Жалпы келет»
BTN_REFRESH = (15.6, 228.5, 124, 40)
ROW_BAKYT = (8, 622, 374, 104)
REASON = (30, 725, 330, 56)            # «Баш тартуунун себеби · Иш сапарда болом»
BADGE_NO = (256, 160, 108, 31)         # «Жооп жок» у Нургүл (кадр 470)
BADGE_REF = (246, 637, 96, 31)         # «Келбейт» у Бакыта (кадр 260)


def _big_number(cv, val, x, y, a, size=170, k=1.0):
    f = font("Black", size)
    s = str(val)
    w = f.measureText(s)
    cv.save(); cv.translate(x, y); cv.scale(k, k)
    sh = paint("#000000", 0.45 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    cv.drawString(s, -w / 2 + 5, size * 0.36 + 10, f, sh)
    p = skia.Paint(AntiAlias=True)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, -size * 0.36), skia.Point(0, size * 0.36)], [C(typo.GOLD2, a), C("#E39A2E", a)]))
    cv.drawString(s, -w / 2, size * 0.36, f, p)
    cv.restore()


def _couple(cv, g, t, look_num, exhale, rise, a=1.0):
    """Пара возвращается снизу: Азамат смотрит на число, потом на Айдану, выдыхает."""
    if rise <= 0:
        return
    dy = 300 * (1 - rise)
    eaz = expr("azamat", g, ev(dict(target=(560, 260) if look_num > 0.5 else (330, 1500), smile=0.25 + 0.4 * exhale, lower=0.2 + 0.25 * exhale,
                                    brow_out=0.45 - 0.2 * exhale, lid=1.0 - 0.25 * exhale), t), blink_times=(0.0,))
    ead = expr("aidana", g, ev(dict(target=(560, 260) if look_num > 0.2 else (700, 1500), smile=0.55, lower=0.4, brow_out=0.35), t))
    K.bust(cv, "aidana", 330, 1800 + dy, 200, g, dict(yaw=0.3, pitch=-0.12 if look_num > 0.2 else 0.05, roll=0.05), ead, a=a)
    K.bust(cv, "azamat", 690, 1790 + dy + 10 * exhale, 215, g,
           dict(yaw=lerp(-0.12, -0.5, 1 - look_num), pitch=lerp(-0.18, 0.05, 1 - look_num) + 0.06 * exhale, roll=-0.03), eaz, a=a)


# ============================================================================================ S11
def panel120(cv, t, g):
    K.plum_stage(cv, g)
    c = E.CUES["L11"][0] - E.T0("panel120")
    t_tap = c - 0.05                    # «Бир жооп» — касание «Жаңыртуу»
    t_one, t_three = c + 0.32, c + 1.23
    t_flip = E.FLIP_120 - E.T0("panel120")
    up = ease_in_out(clamp((t - (t_flip + 0.9)) / 0.6))
    dev = Device(495, lerp(930, 830, up), lerp(1000, 960, up), yaw=0.01 * math.sin(t * 0.6))
    idx = 60 if t < t_tap + 0.04 else min(130, 61 + int((t - t_tap) * 24))
    dev.draw(cv, rec.content(PN, idx), label="S11 panel")
    K.finger_tap(cv, dev, (77.5, 248.5), t, t_tap, AZA.skin, AZA.skin_sh, from_dir=(0.55, 1.0), scale=0.75, rect=BTN_REFRESH,
                 label="S11 Жаңыртуу", sleeve="#C98F3C")
    # большое число над телефоном: 117 → (прячется в карточку) → снова 117 → 120 ровно на «жүз жыйырма»
    st = dev.map((STAT_TOTAL[0] + STAT_TOTAL[2] / 2, STAT_TOTAL[1] + 40))
    if t < t_tap + 0.5:
        a = ease_out(clamp((t - 0.1) / 0.3))
        hide = ease_in_out(clamp((t - t_tap - 0.05) / 0.45))
        _big_number(cv, 117, lerp(495, st[0], hide), lerp(255, st[1], hide), a * (1 - hide), k=lerp(1, 0.25, hide))
    elif t > t_flip - 0.35:
        k = ease_out(clamp((t - (t_flip - 0.35)) / 0.3))
        val = 117 if t < t_flip else 120
        pop = 1.0 + 0.06 * math.sin(clamp((t - t_flip) / 0.25) * math.pi) if t >= t_flip else 1.0
        _big_number(cv, val, lerp(st[0], 495, k), lerp(st[1], 255, k), k, k=lerp(0.25, 1.0, k) * pop)
        if t >= t_flip:
            K.ring(cv, st[0], st[1], t, t_flip, typo.GOLD, 30, 120, 0.5)
    # выноска строки эже + «1 жооп» → три силуэта «3 конок»
    if t_one - 0.25 < t < t_flip - 0.3:
        a = ease_out(clamp((t - (t_one - 0.25)) / 0.3)) * (1 - ease_in_out(clamp((t - (t_flip - 0.6)) / 0.3)))
        callout(cv, dev, ROW_AIGUL, rec.frame(PN, max(idx, 70)), (495, 262), 1.72, a=a)
        typo.draw_strong(cv, "1 жооп", 280, 395, t, t_one, t_flip - 0.6, style="wine", size=58)
        if t > t_three - 0.05:
            u = back_out(clamp((t - t_three) / 0.35), 1.6)
            for i in range(3):
                x = lerp(280, 455 + i * 58, u)
                K.person_icon(cv, x, 405, 50 * min(1, u + 0.2), a=a * clamp((t - t_three) / 0.15))
            typo.draw_strong(cv, "3 конок", 715, 395, t, t_three + 0.25, t_flip - 0.6, style="capsule", size=54)
    # пара снизу
    rise = ease_out(clamp((t - (t_flip + 0.9)) / 0.6))
    look = 1.0 if t < t_flip + 1.9 else 0.0
    exh = ease_in_out(clamp((t - (t_flip + 2.15)) / 0.5))
    _couple(cv, g, t, look, exh, rise)
    return {"L11": 1478}


# ============================================================================================ S12
def bakyt(cv, t, g):
    K.plum_stage(cv, g)
    dev = Device(600, 860, 1000, yaw=-0.01)
    c13 = E.CUES["L13"][0] - E.T0("bakyt")
    # поиск «Бакыт» (реальная запись: касание поиска 170, набор 180–203) → строка с причиной
    idx = 166 + int(clamp(t / 1.9) * 37) if t < 1.9 else min(296, 203 + int((t - 1.9) * 24))
    dev.draw(cv, rec.content(PN, idx), label="S12 panel")
    K.finger_tap(cv, dev, (195, 462), t, 0.15, AZA.skin, AZA.skin_sh, from_dir=(0.6, 1.0), scale=0.72, rect=(16, 438, 358, 48),
                 label="S12 издөө", sleeve="#C98F3C")
    t_reason = c13 + 0.96
    if t > t_reason - 0.2:
        a = ease_out(clamp((t - (t_reason - 0.2)) / 0.3))
        callout(cv, dev, REASON, rec.frame(PN, 260), (520, 262), 1.85, a=a)
    # пара слева внизу: он спрашивает, она отвечает
    spk_aza = t < c13
    eaz = expr("azamat", g, ev(dict(target=(600, 700) if spk_aza else (300, 1500), brow_out=0.4, smile=0.1), t))
    ead = expr("aidana", g, ev(dict(target=(600, 900), smile=T((0, 0.2), (c13 + 1.5, 0.15), (5, 0.3))(t), brow_in=0.25, lower=0.2), t))
    rise = ease_out(clamp(t / 0.5))
    K.bust(cv, "azamat", 150, 1790 + 260 * (1 - rise), 195, g, dict(yaw=0.35, pitch=-0.05, roll=0.02), eaz)
    K.bust(cv, "aidana", 330, 1805 + 260 * (1 - rise), 185, g, dict(yaw=0.3 if not spk_aza else -0.2, pitch=0.02, roll=0.04), ead)
    return {"L12": 1475, "L13": 1475}


# ============================================================================================ S13
def nurgul(cv, t, g):
    K.plum_stage(cv, g)
    dev = Device(495, 880, 1040, yaw=0.01)
    idx = min(530, 453 + int(t * 24))
    dev.draw(cv, rec.content(PN, idx), label="S13 panel")
    # «Жооп жок» ≠ «Келбейт»: два реальных значка рядом
    a = ease_out(clamp((t - 0.9) / 0.35))
    if a > 0:
        callout(cv, dev, BADGE_NO, rec.frame(PN, 470), (690, 262), 2.3, a=a)
        # значок Бакыта — из его кадра; источник на этом экране не виден → без линии, с подписью-ремаркой
        x0, y0, w, h = BADGE_REF
        s = 2.3
        img = rec.frame(PN, 260)
        sc = img.width() / 390
        dx, dy = 300 - w * s / 2, 262 - h * s / 2
        card = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(dx - 10, dy - 10, w * s + 20, h * s + 20), 18, 18)
        cv.drawRRect(card, paint("#FFFFFF", a))
        pp = skia.Paint(AntiAlias=True); pp.setAlphaf(a)
        cv.drawImageRect(img, skia.Rect.MakeXYWH(x0 * sc, y0 * sc, w * sc, h * sc), skia.Rect.MakeXYWH(dx, dy, w * s, h * s),
                         skia.SamplingOptions(skia.CubicResampler.Mitchell()), pp)
        cv.drawRRect(card, paint("#C0475A", a, style="stroke", width=3))
        f = font("Black", 92)
        cv.drawString("≠", 495 - f.measureText("≠") / 2, 262 + 32, f, paint(typo.CREAM, a))
    return {"L14": 1478}
