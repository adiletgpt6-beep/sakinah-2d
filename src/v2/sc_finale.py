"""V2: S15 той, S16 гостья спрашивает, S17 Instagram → каталог → «Буйрутма берүү» → WhatsApp (демо), S18 финальная карточка."""
from __future__ import annotations

import json
import math
import os
from functools import lru_cache

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, paint, font
from v2.draw import INK, P, fillp, op, crescent, stroke, clip_draw, lerp2, qbez, glow, outline
from v2 import world as Wd
from v2.world import rr, ell, W, H
from v2.act import figure, T, ev, expr
from v2.cast import ALL
from v2 import cap, ui
from v2.edit import CUES, PHONE_NUMBER, IG

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GOLD = "#E9B96E"


@lru_cache(maxsize=1)
def logo():
    p = os.path.join(ROOT, "build", "catalog_live", "img", "sakinah-day-logo.webp")
    return skia.Image.open(p) if os.path.exists(p) else None


@lru_cache(maxsize=1)
def wa_message():
    """Текст черновика — ровно тот, что в реальной ссылке «Буйрутма берүү» для S1 (build/capture/catalog/catalog.json)."""
    p = os.path.join(ROOT, "build", "capture", "catalog", "catalog.json")
    try:
        d = json.load(open(p))
        for it in d.get("cards", []):
            if it.get("title") == "Роза багы" and it.get("path") == "/996998083828":
                return it["text"]
    except Exception:
        pass
    return "Саламатсызбы! S1 «Роза багы» чакыруу шаблонуна буйрутма бергим келет.\nhttps://sakinah-s1.vercel.app/?lang=ky"


def hall_bg(cv, t, blur=0.0):
    def body():
        Wd.rect_grad(cv, -100, -100, W + 200, H + 200, "#4A2E3E", "#2A1C2A")
        # гирлянды и тёплые огни
        for row in range(3):
            y0 = 160 + row * 210
            pts = [(x, y0 + 50 * math.sin(x / 1080 * math.pi)) for x in range(-40, W + 60, 60)]
            stroke(cv, pts, 2, "#C9A06A", a=0.5)
            for i, (x, y) in enumerate(pts):
                glow(cv, x, y + 8, 40, "#FFD58A", 0.35 + 0.15 * math.sin(t * 2 + i + row))
                cv.drawCircle(x, y + 8, 5, paint("#FFF1C9"))
        # арка с цветами
        arch = op(P([(140, 1500), (140, 700), (540, 380), (940, 700), (940, 1500)], True), P([(210, 1500), (210, 730), (540, 470), (870, 730), (870, 1500)], True), "diff")
        fillp(cv, arch, "#F4E3D0", 0.18)
        for i in range(22):
            a = math.pi * i / 21
            x, y = 540 - 360 * math.cos(a), 760 - 330 * math.sin(a)
            cv.drawCircle(x, y, 24, paint("#D8A5AE", 0.55))
            cv.drawCircle(x + 14, y + 8, 14, paint("#F2E6D0", 0.55))
    if blur > 0:
        Wd.blur_draw(cv, blur, body)
    else:
        body()


def petals(cv, t, n=22, seed=3):
    for i in range(n):
        ph = (t * (0.08 + 0.03 * (i % 5)) + i * 0.137 + seed * 0.1) % 1
        x = (i * 173 + 90 * math.sin(t * 0.7 + i)) % (W + 100) - 50
        y = -60 + ph * (H + 120)
        cv.save()
        cv.translate(x, y)
        cv.rotate(t * 60 + i * 40)
        fillp(cv, ell(0, 0, 14, 8), "#E8B4BC", 0.75)
        cv.restore()


def lower(cv, x, y, s, kind, col, col_sh, bottom=H + 40):
    """Нижняя часть стоящей фигуры до края кадра: брюки/юбка/свадебное платье."""
    hip = y + 1.45 * s
    if kind == "gown":
        p = P([(x - 0.55 * s, hip - 0.1 * s), (x + 0.55 * s, hip - 0.1 * s), (x + 1.5 * s, bottom), (x - 1.5 * s, bottom)], True, False)
        fillp(cv, p, col)
        for k in range(-3, 4):
            stroke(cv, [(x + k * 0.12 * s, hip + 0.2 * s), (x + k * 0.38 * s, bottom)], 0.02 * s, col_sh, a=0.6)
        outline(cv, p, 3, INK)
    elif kind == "skirt":
        p = P([(x - 0.62 * s, hip - 0.1 * s), (x + 0.62 * s, hip - 0.1 * s), (x + 0.8 * s, bottom), (x - 0.8 * s, bottom)], True, False)
        fillp(cv, p, col)
        outline(cv, p, 3, INK)
    else:
        for side in (-1, 1):
            p = P([(x + side * 0.02 * s, hip - 0.1 * s), (x + side * 0.62 * s, hip - 0.1 * s), (x + side * 0.55 * s, bottom), (x + side * 0.08 * s, bottom)], True, False)
            fillp(cv, p, col)
            outline(cv, p, 3, INK)


def veil(cv, x, y, s, t):
    """Фата: за головой (рисуется до фигуры), чуть колышется."""
    sw = 0.05 * math.sin(t * 1.3)
    p = P([(x - 0.35 * s, y - 1.25 * s), (x + 0.35 * s, y - 1.25 * s), (x + (0.95 + sw) * s, y + 0.9 * s), (x + 0.2 * s, y + 1.3 * s), (x - (0.95 - sw) * s, y + 0.9 * s)], True)
    fillp(cv, p, "#FFFFFF", 0.55)
    outline(cv, p, 2, "#D8CFC4", 0.8)


# =========================================================================================== S15
def wedding(cv, t, g):
    if t < 1.7:
        # те же три места — уже на тое (рифма к S10)
        hall_bg(cv, g, blur=12)
        tb = ell(495, 900, 470, 300)
        fillp(cv, ell(510, 930, 470, 300), "#000000", 0.3)
        fillp(cv, tb, "#FFFDF7")
        outline(cv, tb, 4, INK)
        names = ["Айгүл эже", "♥", "♥"]
        for k in range(3):
            a = math.pi * (0.25 + 0.25 * k)
            x, y = 495 + 300 * math.cos(a + math.pi), 900 + 170 * math.sin(a)
            cv.save()
            cv.translate(x, y)
            cv.scale(1, 0.7)
            Wd.place_setting(cv, 0, 0, 70, t=g)
            cv.restore()
            Wd.place_card(cv, x, y + 95, 150, names[k])
        for i in range(5):
            cv.drawCircle(495 + (i - 2) * 30, 860, 22, paint("#D8A5AE"))
        petals(cv, g, 14)
        return
    tt = t - 1.7
    hall_bg(cv, g, blur=6)
    arrive = ease_out(clamp(tt / 1.1))
    hold = ease_in_out(clamp((tt - 1.0) / 0.6))
    # семья эже (сзади-справа)
    fhb = figure("husband", "husband_w")
    fdg = figure("daughter", "daughter_w")
    fai = figure("aigul", "aigul_w")
    fad = figure("aidana", "aidana_w")
    faz = figure("azamat", "azamat_w")
    dx = 220 * (1 - arrive)
    eh = expr("husband", g, ev(dict(target=(300, 700), smile=0.6, lower=0.4), tt), blink_times=(0.9,))
    ed = expr("daughter", g, ev(dict(target=(300, 700), smile=0.7, lower=0.4), tt), blink_times=(1.3,))
    lower(cv, 905 + dx, 790, 140, "trousers", "#2F3440", "#22262F")
    fhb.draw(cv, 905 + dx, 790, 140, ty=-0.35, head_pose=dict(yaw=-0.4, pitch=0.05, roll=0.03), expr=eh, t=g,
             arms={"l": dict(target=(820 + dx, 1180), pose="relaxed", angle=1.6, hside=-1), "r": dict(target=(990 + dx, 1180), pose="relaxed", angle=1.6)})
    lower(cv, 790 + dx * 0.8, 830, 140, "skirt", "#D8A5AE", "#B98691")
    fdg.draw(cv, 790 + dx * 0.8, 830, 140, ty=-0.3, head_pose=dict(yaw=-0.35, pitch=0.08, roll=-0.04), expr=ed, t=g,
             arms={"r": dict(target=(840 + dx, 1230), pose="relaxed", angle=1.5)})
    # Азамат слева сзади
    ez = expr("azamat", g, ev(dict(target=(640, 820), smile=0.6, lower=0.35), tt), blink_times=(0.5, 2.2))
    lower(cv, 130, 820, 185, "trousers", "#26314F", "#1A2238")
    faz.draw(cv, 130, 820, 185, ty=0.3, head_pose=dict(yaw=0.35, pitch=0.05), expr=ez, t=g,
             arms={"l": dict(target=(60, 1240), pose="relaxed", angle=1.6, hside=-1)})
    # Айдана (невеста) и эже держатся за руки
    ea = expr("aidana", g, ev(dict(target=(650, 720), smile=T((0, 0.5), (1.2, 0.85)), lower=T((0, 0.3), (1.2, 0.55)), blush=0.5,
                                   brow_out=T((0, 0.2), (0.8, 0.45), (2.0, 0.3))), tt), blink_times=(1.05, 2.9))
    eg = expr("aigul", g, ev(dict(target=(340, 720), smile=T((0, 0.6), (1.2, 0.9)), lower=0.55, blush=0.6, brow_out=0.35), tt), blink_times=(1.2, 3.1))
    hands = (500 + dx * 0.3, 1230)
    veil(cv, 330, 860, 215, g)
    lower(cv, 330, 860, 215, "gown", "#FBF6EE", "#E2D8CB")
    fad.draw(cv, 330, 860, 215, ty=0.35, head_pose=dict(yaw=0.42, pitch=0.06, roll=0.06), expr=ea, t=g,
             arms={"r": dict(target=lerp2((450, 1350), hands, hold), pose="hold", angle=-0.1)})
    lower(cv, 650 + dx, 880, 200, "skirt", "#3A3046", "#2A2234")
    fai.draw(cv, 650 + dx, 880, 200, ty=-0.35, head_pose=dict(yaw=-0.42, pitch=0.06, roll=-0.05), expr=eg, t=g,
             arms={"l": dict(target=lerp2((560 + dx, 1350), (hands[0] + 40, hands[1] + 10), hold), pose="hold", angle=math.pi + 0.1, hside=-1)})
    petals(cv, g, 18)


# =========================================================================================== S16
def guest_ask(cv, t, g):
    if t >= 3.65:
        return _number(cv, t - 3.65, g)
    hall_bg(cv, g, blur=10)
    fg = figure("guest")
    fad = figure("aidana", "aidana_w")
    gest = T((0, 0.0), (0.6, 0.0), (1.1, 1.0, "out"), (2.6, 0.8), (3.2, 0.2))(t)
    eg = expr("guest", g, ev(dict(target=(720, 640), smile=T((0, 0.3), (2.6, 0.45)), brow_out=T((0, 0.3), (0.7, 0.6), (2.0, 0.4)),
                                  lower=0.2), t), blink_times=(0.4, 2.0))
    ea = expr("aidana", g, ev(dict(target=(340, 660), smile=T((0, 0.45), (2.9, 0.55), (3.3, 0.85)), lower=T((0, 0.25), (3.2, 0.5)),
                                   brow_out=T((0, 0.2), (3.1, 0.2), (3.35, 0.5))), t), blink_times=(1.4, 3.15))
    nod = 0.1 * math.sin(clamp((t - 3.0) / 0.5) * math.pi * 2) if 3.0 < t < 3.5 else 0
    lower(cv, 330, 880, 250, "skirt", "#6E5A72", "#584660")
    fg.draw(cv, 330, 880, 250, ty=0.35, head_pose=dict(yaw=0.42, pitch=0.04, roll=0.05 * gest), expr=eg, t=g,
            arms={"r": dict(target=lerp2((470, 1500), (560, 1180), gest), pose="open", angle=lerp(1.3, -0.6, gest)),
                  "l": dict(target=(200, 1520), pose="relaxed", angle=1.6, hside=-1)})
    veil(cv, 760, 860, 250, g)
    lower(cv, 760, 860, 250, "gown", "#FBF6EE", "#E2D8CB")
    fad.draw(cv, 760, 860, 250, ty=-0.38, head_pose=dict(yaw=-0.42, pitch=0.05 + nod, roll=-0.05), expr=ea, t=g,
             arms={"l": dict(target=(680, 1480), pose="relaxed", angle=1.7, hside=-1)})
    petals(cv, g, 10)


def _number(cv, t, g):
    """«Албетте! Бизге WhatsApp аркылуу жазыңыз.» — номер крупно, одной строкой, читается без паузы."""
    hall_bg(cv, g, blur=16)
    a = ease_out(clamp(t / 0.35))
    ui.number_card(cv, 495, 640 + 30 * (1 - a), 830, a=a, big=86)
    # телефон с открытым чатом (рисованный) ниже карточки
    Wd.phone(cv, 495, 1150, 300, ang=0.0, screen=ui.wa_demo(-1, "", send_t=99), lit=a)


# =========================================================================================== S17
def ig_to_wa(cv, t, g):
    sk = ALL["aidana"]
    if t < 3.3:
        Wd.rect_grad(cv, -50, -50, W + 100, H + 100, "#F1E7D8", "#E2D1B8")
        draw = ui.ig_plan(t, logo=logo(), tap_t=2.4)
        k = ease_out(clamp(t / 0.4))
        m = Wd.phone(cv, 495, 760 + 40 * (1 - k), 540, screen=draw)
        if 1.9 < t < 2.8:
            lx, ly = Wd.map_pt(m, (250, 538))
            Wd.thumb_tap(cv, lx, ly, sk.skin, sk.skin_sh, press=1.0 if 2.35 < t < 2.5 else 0.0, scale=1.0)
        return
    Wd.rect_grad(cv, -50, -50, W + 100, H + 100, "#F1E7D8", "#E2D1B8")
    if t < 8.2:
        u = t - 3.3
        idx = cap.seq(u, [(0, 1.0, 43, 99), (1.0, 2.5, 99, 99), (2.5, 3.3, 184, 221), (3.3, 4.9, 221, 250)])
        if u < 2.5:
            k = ease_in_out(clamp((u - 0.7) / 0.7))
            to = cap.big(cv, "catalog", idx, scale=lerp(2.2, 2.8, k), focus=(lerp(195, 101, k), lerp(300, 420, k)), center=(495, 740))
            if u > 1.5:
                al = ease_out(clamp((u - 1.5) / 0.3))
                x0, y0 = to((14, 182)); x1, y1 = to((188, 664))
                pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=7, Color=C("#7A3B62", 0.85 * al))
                cv.drawRoundRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), 30, 30, pp)
        else:
            k = ease_in_out(clamp((u - 2.5) / 0.5))
            to = cap.big(cv, "catalog", idx, scale=lerp(2.8, 3.4, k), focus=(101, lerp(420, 560, k)), center=(495, 740))
            bx, by = to((101.8, 631.5))
            tap = 3.3
            if 2.8 < u < 3.7:
                cap.thumb(cv, bx + 10, by + 14, sk.skin, sk.skin_sh, press=1.0 if tap - 0.08 < u < tap + 0.1 else 0.0, scale=1.05)
            if tap <= u < tap + 0.45:
                kk = (u - tap) / 0.45
                pp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - kk) + 1, Color=C("#FFFFFF", 0.9 * (1 - kk)))
                cv.drawCircle(bx, by, 26 + 80 * kk, pp)
        return
    u = t - 8.2
    k = ease_out(clamp(u / 0.3))
    send_t = 0.95
    m = Wd.phone(cv, 495, 760 + 30 * (1 - k), 540, screen=ui.wa_demo(u, wa_message(), send_t=send_t))
    bx, by = Wd.map_pt(m, (390 - 52, 844 - 62))
    if 0.5 < u < 1.3:
        Wd.thumb_tap(cv, bx + 4, by + 6, sk.skin, sk.skin_sh, press=1.0 if send_t - 0.1 < u < send_t + 0.08 else 0.0, scale=1.0)


# =========================================================================================== S18
def final_card(cv, t, g):
    """Ровно три строки. Номер — крупнее ника, в одну строку, на экране до конца (≥ 6 с)."""
    Wd.rect_grad(cv, -50, -50, W + 100, H + 100, "#F6EFE3", "#E9DCC6")
    glow(cv, 495, 760, 800, "#FFFFFF", 0.6)
    a1 = ease_out(clamp(t / 0.35))
    lg = logo()
    if lg is not None:
        r = 120
        cv.save()
        cv.clipPath(ell(495, 420, r, r), skia.ClipOp.kIntersect, True)
        p = skia.Paint(AntiAlias=True)
        p.setAlphaf(a1)
        cv.drawImageRect(lg, skia.Rect.MakeXYWH(495 - r, 420 - r, 2 * r, 2 * r), cap.SAMP, p)
        cv.restore()
    f1 = font("Bold", 56)
    f2 = font("Black", 88)
    f3 = font("Bold", 52)
    def line(s, f, y, col, a):
        w = f.measureText(s)
        cv.drawString(s, 495 - w / 2, y, f, paint(col, a))
        return w
    line("WhatsApp аркылуу жазыңыз", f1, 700, "#1F6E5A", a1)
    w2 = line(PHONE_NUMBER, f2, 860, "#1E1A2E", a1)
    stroke(cv, [(495 - w2 / 2, 895), (495 + w2 / 2, 895)], 5, GOLD, a=a1)
    a3 = ease_out(clamp((t - 0.25) / 0.35))
    line("Instagram  " + IG, f3, 1010, "#7A3B62", a3)
    petals(cv, g, 8, seed=7)
