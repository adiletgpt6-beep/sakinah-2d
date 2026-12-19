"""V3: S15 той, S16 гостья спрашивает, S17 один телефон: номер → Instagram (реконструкция по реальным данным) →
каталог (реальная запись) → WhatsApp (демонстрация с черновиком из реальной ссылки), S18 карточка растёт из пузыря."""
from __future__ import annotations

import json
import math
import os
import urllib.parse
from functools import lru_cache

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, font
from v2.draw import INK, P, fillp, stroke, lerp2, glow, outline
from v2 import world as Wd
from v2.world import rr, ell, W, H
from v2.act import figure, T, ev, expr
from v2.cast import ALL
from v2 import sc_finale as V2F, ui
from v3 import edit as E, rec, typo, motion as M
from v3 import common as K
from v3.device import Device, paint, CSS_W, CSS_H, SAMP

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
IGD = os.path.join(ROOT, "build", "capture", "ig")
SKG = ALL["guest"]
WA_DARK = "#075E54"


@lru_cache(maxsize=1)
def ig_data():
    d = json.load(open(os.path.join(IGD, "graph.json")))
    return d["profile"]


@lru_cache(maxsize=8)
def img(name):
    p = os.path.join(IGD, name)
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    return skia.Image.open(p)


@lru_cache(maxsize=1)
def wa_text():
    """Черновик WhatsApp — ровно текст реальной кнопки «Буйрутма берүү» карточки S1 (одно декодирование)."""
    d = json.load(open(os.path.join(rec.CAP, rec.CATALOG, "catalog.json")))
    for c in d["cards"]:
        if c.get("title") == "Роза багы":
            u = urllib.parse.urlsplit(c["href"])
            assert u.netloc == "wa.me" and u.path == "/" + E.PHONE_DIGITS, c["href"]
            return urllib.parse.parse_qs(u.query)["text"][0]
    raise KeyError("S1 card")


@lru_cache(maxsize=1)
def emoji_tf():
    return skia.Typeface.MakeFromFile("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf")


def _t(cv, s, x, y, size, color="#111111", weight="SemiBold", align="left", a=1.0):
    f = typo.font(weight, size)
    w = f.measureText(s)
    xx = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    cv.drawString(s, xx, y, f, paint(color, a))
    return w


def _emoji(cv, ch, x, y, size, a=1.0):
    tf = emoji_tf()
    if tf is None:
        return 0
    f = skia.Font(tf, size)
    p = skia.Paint(AntiAlias=True); p.setAlphaf(a)
    cv.drawString(ch, x, y, f, p)
    return f.measureText(ch)


# ============================================================================================ S15
def wedding(cv, t, g):
    V2F.wedding(cv, t, g)
    return {}


# ============================================================================================ S16 + S17-A
def _screen_number(t):
    """S17-A (рисованный экран): знак WhatsApp оседает, «WhatsApp аркылуу жазыңыз», номер в одну строку."""
    def draw(cv):
        cv.drawRect(skia.Rect.MakeWH(CSS_W, CSS_H), paint("#F4EFE9"))
        k = back_out(clamp((t - 0.15) / 0.5), 1.7)
        cv.save(); cv.translate(195, 300 - 60 * (1 - clamp(t / 0.35))); cv.scale(max(0.01, k), max(0.01, k))
        M.wa_icon(cv, 0, 0, 120)
        cv.restore()
        a = ease_out(clamp((t - 0.45) / 0.35))
        _t(cv, "WhatsApp аркылуу", 195, 430, 30, WA_DARK, "Bold", "center", a)
        _t(cv, "жазыңыз", 195, 470, 30, WA_DARK, "Bold", "center", a)
        a2 = ease_out(clamp((t - 0.7) / 0.35))
        f = typo.font("Black", 40)
        s = E.PHONE_NUMBER
        k2 = min(1.0, 350 / f.measureText(s))
        cv.save(); cv.translate(195, 560); cv.scale(k2, k2)
        _t(cv, s, 0, 0, 40, "#1E1A2E", "Black", "center", a2)
        cv.restore()
        cv.drawRect(skia.Rect.MakeXYWH(195 - 120, 582, 240 * a2, 4), paint(typo.GOLD, a2))
    return draw


def _order_dev(t_abs):
    return Device(495, 840, 1100, yaw=0.008 * math.sin(t_abs * 0.6))


def guest(cv, t, g):
    if t < 3.65:
        V2F.guest_ask(cv, t, g)
        # «ушундай» ложится на изображение конверта: гостья показывает на экран телефона невесты
        t_u = E.CUES["L17"][0] + 1.2 - E.T0("guest")
        a = ease_out(clamp((t - 0.5) / 0.4))
        dev = Device(575, 1010, 330, roll=-0.12 + 0.03 * math.sin(t), pitch=0.05)
        cv.save()
        if a < 1:
            cv.saveLayerAlpha(None, int(255 * a))
        dev.draw(cv, rec.content(rec.S1, 44), shadow=0.35, label="S16 конверт")
        if a < 1:
            cv.restore()
        cv.restore()
        env_pt = dev.map((195, 460))
        K.ring(cv, env_pt[0], env_pt[1], t, t_u, typo.GOLD, 20, 120, 0.6)
        if t > t_u:
            k = clamp((t - t_u) / 0.35)
            cv.drawCircle(env_pt[0], env_pt[1], 70, paint(typo.GOLD, 0.9 * (1 - k * 0.6), style="stroke", width=5))
        return {"L17": 1478}
    u = t - 3.65
    dark = ease_in_out(clamp(u / 0.45))
    V2F.hall_bg(cv, g, blur=16)
    cv.drawRect(skia.Rect.MakeWH(W, H), paint("#120B11", 0.0))
    cv.save(); cv.saveLayerAlpha(None, int(255 * dark)); K.plum_stage(cv, g); cv.restore(); cv.restore()
    k = ease_out(clamp(u / 0.5))
    dev = _order_dev(g)
    dev2 = Device(dev.cx, dev.cy + 900 * (1 - k), dev.h, yaw=dev.yaw)
    dev2.draw(cv, _screen_number(u - 0.2), label="S17A номер")
    return {"L18": 1478}


# ============================================================================================ S17 B — Instagram (реконструкция)
IG_LINK = (16, 300, 230, 26)


def _ig_screen(t, hi=0.0):
    p = ig_data()

    def draw(cv):
        cv.drawRect(skia.Rect.MakeWH(CSS_W, CSS_H), paint("#FFFFFF"))
        _t(cv, "19:45", 26, 30, 15, "#111111", "Bold")
        # верхняя строка: ник
        _t(cv, p["username"], 18, 78, 22, "#111111", "Bold")
        # аватар (реальный, Graph API)
        cx, cy, r = 58, 150, 44
        cv.save()
        pth = skia.Path(); pth.addCircle(cx, cy, r)
        cv.clipPath(pth, skia.ClipOp.kIntersect, True)
        cv.drawImageRect(img("avatar.jpg"), skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), SAMP)
        cv.restore()
        cv.drawCircle(cx, cy, r, paint("#DDDDDD", style="stroke", width=1))
        _t(cv, p["name"], 122, 146, 17, "#111111", "Bold")
        # bio (реальный текст, эмодзи — цветным шрифтом)
        y = 218
        for line in p["biography"].split("\n"):
            x = 18
            ch = line[0]
            if ord(ch) > 0x2000:
                sp = line.find(" ")
                x += _emoji(cv, line[:sp], x, y, 14) + 5
                line = line[sp + 1:]
            _t(cv, line, x, y, 14.5, "#111111", "Medium")
            y += 20
        # ссылка в профиле
        lx, ly, lw, lh = IG_LINK
        if hi > 0:
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(lx - 6, ly - 2, lw + 12, lh + 4), 8, 8), paint("#E3ECFA", hi))
        _emoji(cv, "🔗", lx, ly + 19, 13)
        _t(cv, p["website"].replace("https://", ""), lx + 22, ly + 19, 14.5, "#1A4E9C", "SemiBold")
        # вкладки сетки
        cv.drawLine(0, 352, CSS_W, 352, paint("#E5E5E5"))
        cv.drawLine(CSS_W / 2 - 60, 388, CSS_W / 2 + 60, 388, paint("#111111", style="stroke", width=1.5))
        for i in range(3):
            gx = 0 + i * 131
            pass
        # сетка: верх ленты — три реальные обложки reels (3:4)
        tw, th = 129, 172
        for i, name in enumerate(("thumb0.jpg", "thumb1.jpg", "thumb2.jpg")):
            im = img(name)
            x0 = i * (tw + 1.5)
            ih_ = im.width() * th / tw
            sy = (im.height() - ih_) / 2
            cv.drawImageRect(im, skia.Rect.MakeXYWH(0, sy, im.width(), ih_), skia.Rect.MakeXYWH(x0, 392, tw, th), SAMP)
        # пустое продолжение ленты: только 3 публикации
        _t(cv, "Instagram профилинин реконструкциясы", 195, 800, 11, "#A0A0A0", "SemiBold", "center")
    return draw


# ============================================================================================ S17 C — каталог (реальная запись)
CAT_SEG = [(0.0, 1.7, 0, 48), (1.7, 3.1, 123, 156), (3.1, 4.4, 178, 212), (4.4, 5.05, 212, 235)]   # от начала части C
TAP_ORDER = (23.6, 610.5, 156, 42)


def _cat_idx(u):
    for a, b, f0, f1 in CAT_SEG:
        if a <= u < b:
            return int(round(f0 + (f1 - f0) * (u - a) / (b - a)))
    return min(rec.count(rec.CATALOG) - 1, 235 + int((u - CAT_SEG[-1][1]) * 24))


# ============================================================================================ S17 D — WhatsApp (демонстрация)
def _wa_screen(u, send_t):
    msg = wa_text()

    def draw(cv):
        cv.drawRect(skia.Rect.MakeWH(CSS_W, CSS_H), paint("#EFE7DE"))
        for i in range(0, 900, 46):                         # спокойный узор обоев
            for j in range(0, 400, 46):
                cv.drawCircle(j + (23 if (i // 46) % 2 else 0), i, 1.6, paint("#D9CFC2"))
        cv.drawRect(skia.Rect.MakeWH(CSS_W, 92), paint(WA_DARK))
        _t(cv, "19:45", 26, 30, 15, "#FFFFFF", "Bold")
        cv.drawCircle(56, 66, 17, paint("#CFE3DB"))
        K.person_icon(cv, 56, 76, 24, col="#FFFFFF")
        _t(cv, E.PHONE_NUMBER, 84, 72, 17, "#FFFFFF", "Bold")
        _t(cv, "демонстрация", 195, 120, 11, "#8A9A90", "Bold", "center")
        f = typo.font("Medium", 15)
        lines = []
        for para in msg.split("\n"):
            words, cur = para.split(" "), ""
            for w_ in words:
                tst = (cur + " " + w_).strip()
                if f.measureText(tst) > 262 and cur:
                    lines.append(cur); cur = w_
                else:
                    cur = tst
            lines.append(cur)
        lh = 20
        sent = u >= send_t
        if not sent:
            ih = lh * len(lines) + 22
            box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(10, CSS_H - 20 - ih, 316, ih), 22, 22)
            cv.drawRRect(box, paint("#FFFFFF"))
            for i, l in enumerate(lines):
                _t(cv, l, 26, CSS_H - 20 - ih + 26 + i * lh, 15, "#111111", "Medium")
        else:
            k = ease_out(clamp((u - send_t) / 0.35))
            bh = lh * len(lines) + 34
            by = lerp(CSS_H - 20 - bh, 150, k)
            box = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(54, by, 322, bh), 14, 14)
            cv.drawRRect(box, paint("#D9FDD3"))
            for i, l in enumerate(lines):
                _t(cv, l, 66, by + 24 + i * lh, 15, "#111111", "Medium")
            _t(cv, "19:45", 366, by + bh - 8, 11, "#667781", "Medium", "right")
            cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(10, CSS_H - 62, 316, 44), 22, 22), paint("#FFFFFF"))
            _t(cv, "Билдирүү", 30, CSS_H - 34, 15, "#9AA0A6", "Medium")
        press = 0.9 if send_t - 0.08 < u < send_t + 0.1 else 1.0
        cv.drawCircle(353, CSS_H - 40, 22 * press, paint("#1DAA61"))
        tri = skia.Path()
        tri.moveTo(345, CSS_H - 50); tri.lineTo(364, CSS_H - 40); tri.lineTo(345, CSS_H - 30); tri.lineTo(349, CSS_H - 40); tri.close()
        cv.drawPath(tri, paint("#FFFFFF"))
    return draw


SEND_BTN = (331, CSS_H - 62, 44, 44)


def _slide(dev, cv, draw_a, draw_b, k):
    """Смена экрана внутри одного телефона: новый экран въезжает справа (как переход приложения)."""
    def content(c):
        c.save(); c.translate(-CSS_W * 0.3 * k, 0); draw_a(c); c.restore()
        c.save(); c.translate(CSS_W * (1 - k), 0)
        sh = paint("#000000", 0.25 * (1 - k)); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
        c.drawRect(skia.Rect.MakeXYWH(-14, 0, 14, CSS_H), sh)
        draw_b(c); c.restore()
    return content


def order(cv, t, g):
    K.plum_stage(cv, g)
    dev = _order_dev(g)
    sk = ALL["aidana"]
    cB = E.CUES["L19a"][0] - E.T0("order")          # 0.30
    cC = E.CUES["L19b"][0] - E.T0("order")          # 4.70
    cT = E.CUES["L19c"][0] - E.T0("order")          # 8.10
    cD = E.CUES["L19d"][0] - E.T0("order")          # 11.50
    t_link = cB + 2.55
    C0 = t_link + 0.55                               # начало каталога (≈3,4)
    t_cat_tap = C0 + CAT_SEG[-1][1] + 0.0 if False else None
    # перенос касания заказа на слово «басыңыз»
    tap_order_t = cT + 1.45
    c_shift = tap_order_t - (C0 + CAT_SEG[-1][1])      # пауза перед касанием (часть C длиннее записи)
    D0 = tap_order_t + 0.75
    send_t = cD + 1.15                               # «жөнөтүңүз»
    zones = {"L19a": 1448, "L19b": 1448, "L19c": 1448, "L19d": 1448}
    # ----- экран
    if t < 0.45:
        content = _slide(dev, cv, _screen_number(9.0), _ig_screen(0), ease_in_out(clamp(t / 0.45)))
    elif t < C0:
        hi = ease_out(clamp((t - (t_link - 1.2)) / 0.4))
        if t < t_link:
            content = _ig_screen(t, hi)
        else:
            k = ease_in_out(clamp((t - t_link - 0.15) / 0.4))
            content = _slide(dev, cv, _ig_screen(t, hi), rec.content(rec.CATALOG, 0), k)
    elif t < D0:
        u = t - C0
        if u > CAT_SEG[-1][0] + 0.2:
            u = min(u, CAT_SEG[-1][1] - 0.01) if t < tap_order_t else CAT_SEG[-1][1] + (t - tap_order_t)
        content = rec.content(rec.CATALOG, _cat_idx(u))
        if t > tap_order_t + 0.3:
            k = ease_in_out(clamp((t - tap_order_t - 0.3) / 0.4))
            content = _slide(dev, cv, rec.content(rec.CATALOG, 240), _wa_screen(0, 99), k)
    else:
        content = _wa_screen(t - D0, send_t - D0)
    dev.draw(cv, content, label="S17 один телефон")
    # ----- подсказки и касания (одна матрица)
    lpt = dev.map((IG_LINK[0] + 120, IG_LINK[1] + 13))
    typo.draw_hint(cv, "Профилдеги шилтеме", (495, 240), lpt, t, t_link - 1.25, t_link + 0.2)
    K.finger_tap(cv, dev, (IG_LINK[0] + 120, IG_LINK[1] + 13), t, t_link, sk.skin, sk.skin_sh, from_dir=(0.5, 1.0), scale=0.85,
                 rect=IG_LINK, label="S17B ссылка профиля", sleeve="#6E5A72")
    # свайп галереи S1 (палец ведёт карточку влево и отпускает) — запись 123→156
    s0 = C0 + CAT_SEG[1][0]
    if s0 - 0.35 < t < s0 + 1.1:
        k = clamp((t - s0) / 0.9)
        x = lerp(150, 40, ease_in_out(k))
        K.finger_tap(cv, dev, (x, 250), t, s0, sk.skin, sk.skin_sh, from_dir=(0.45, 1.0), scale=0.85, ripple=False)
    s1 = C0 + CAT_SEG[2][0]
    typo.draw_hint(cv, "Үлгүнү тандаңыз", (495, 240), dev.map((68, 230)), t, cC + 0.15, cC + 2.6)
    K.finger_tap(cv, dev, (TAP_ORDER[0] + 78, TAP_ORDER[1] + 21), t, tap_order_t, sk.skin, sk.skin_sh, from_dir=(0.55, 1.0), scale=0.85,
                 rect=TAP_ORDER, label="S17C Буйрутма берүү", sleeve="#6E5A72")
    if tap_order_t - 1.0 < t < tap_order_t + 0.3:
        a = ease_out(clamp((t - (tap_order_t - 1.0)) / 0.3))
        r = skia.Path()
        r.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(TAP_ORDER[0] - 4, TAP_ORDER[1] - 4, TAP_ORDER[2] + 8, TAP_ORDER[3] + 8), 12, 12))
        r.transform(dev.m)
        cv.drawPath(r, paint(typo.GOLD, a, style="stroke", width=4))
    if t >= D0 - 0.1:
        typo.draw_hint(cv, "Билдирүү даяр", (495, 240), dev.map((168, CSS_H - 110)), t, D0 + 0.25, send_t - 0.15)
        K.finger_tap(cv, dev, (353, CSS_H - 40), t - D0, send_t - D0, sk.skin, sk.skin_sh, from_dir=(0.5, 1.0), scale=0.85,
                     rect=SEND_BTN, label="S17D жөнөтүү", sleeve="#6E5A72")
    return zones


# ============================================================================================ S18
def _rose_card_bg(cv, g, k, src_rect):
    """Фон-карточка вырастает из отправленного пузыря (src_rect в кадре) до всего кадра — пыльная роза S1."""
    x0, y0, x1, y1 = src_rect
    e = ease_in_out(k)
    L, Tp, R, B = lerp(x0, -20, e), lerp(y0, -20, e), lerp(x1, W + 20, e), lerp(y1, H + 20, e)
    rad = lerp(28, 0, e)
    cv.save()
    pth = skia.Path(); pth.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(L, Tp, R, B), rad, rad))
    cv.clipPath(pth, skia.ClipOp.kIntersect, True)
    K.rose_stage(cv, g, warm=1.0)
    cv.restore()


def final(cv, t, g):
    # 0–0,8: пузырь из S17-D растёт в карточку; дальше — три строки, неподвижны ≥ 4 с
    dev = _order_dev(g)
    if t < 0.8:
        K.plum_stage(cv, g)
        dev.draw(cv, _wa_screen(9.0, 0.0), label="S18 из пузыря")
        lines = 4
        bh = 20 * lines + 34
        a, b = dev.map((54, 150)), dev.map((376, 150 + bh))
        _rose_card_bg(cv, g, clamp(t / 0.8), (a[0], a[1], b[0], b[1]))
    else:
        K.rose_stage(cv, g)
    a1 = ease_out(clamp((t - 0.6) / 0.35))
    a2 = ease_out(clamp((t - 0.8) / 0.35))
    a3 = ease_out(clamp((t - 1.0) / 0.35))
    cx = 495
    f1 = typo.font("Bold", 58)
    s1 = "WhatsApp аркылуу жазыңыз"
    w1 = f1.measureText(s1)
    cv.drawString(s1, cx - w1 / 2, 690 + 14 * (1 - a1), f1, paint("#1F5E4F", a1))
    # номер: знак WA слева, номер одной строкой
    f2 = typo.font("Black", 92)
    s2 = E.PHONE_NUMBER
    w2 = f2.measureText(s2)
    icon = 92
    gap = 26
    total = icon + gap + w2
    k = min(1.0, 860 / total)
    cv.save(); cv.translate(cx, 860); cv.scale(k, k)
    x0 = -total / 2
    M.wa_icon(cv, x0 + icon / 2, -30, icon, a=a2, scale=0.9 + 0.1 * back_out(clamp((t - 0.8) / 0.4), 1.6))
    cv.drawString(s2, x0 + icon + gap, 2, f2, paint("#2A1823", a2))
    cv.restore()
    cv.drawRect(skia.Rect.MakeXYWH(cx - w2 * k / 2 + (icon + gap) * k / 2, 905, w2 * k * a2, 5), paint(typo.GOLD, a2))
    f3 = typo.font("Bold", 56)
    s3 = E.IG
    w3 = f3.measureText(s3)
    ic = 60
    tot3 = ic + 20 + w3
    M.ig_icon(cv, cx - tot3 / 2 + ic / 2, 1012, ic, a=a3)
    cv.drawString(s3, cx - tot3 / 2 + ic + 20, 1032, f3, paint("#7A3B5A", a3))
    return {}
