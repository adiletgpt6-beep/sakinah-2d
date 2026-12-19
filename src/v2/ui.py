"""V2: рисованные экраны (чат, звонок, отправка ссылки, Instagram-план, WhatsApp-демо) и титры.

Всё, что здесь, — нарисованная постановка. Настоящие записи (S1, панель, каталог) выводятся из build/capture.
"""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, paint, font, draw_text
from v2.draw import INK, P, fillp, op, crescent, stroke, clip_draw, lerp2, qbez, glow, outline
from v2.world import rr, ell, lin, blur_draw
from v2.edit import PHONE_NUMBER, IG

DARK = "#1E1A2E"


def _t(cv, s, x, y, size, color=DARK, weight="SemiBold", align="left", a=1.0):
    f = font(weight, size)
    w = f.measureText(s)
    xx = x - w / 2 if align == "center" else (x - w if align == "right" else x)
    cv.drawString(s, xx, y, f, paint(color, a))
    return w


def wrap(s, f, maxw):
    out, cur = [], ""
    words = []
    for w in s.split(" "):
        # длинный токен (ссылка) — режем по символам
        while f.measureText(w) > maxw:
            k = len(w)
            while k > 1 and f.measureText(w[:k]) > maxw:
                k -= 1
            words.append(w[:k])
            w = w[k:]
        words.append(w)
    for w in words:
        tst = (cur + " " + w).strip()
        if f.measureText(tst) > maxw and cur:
            out.append(cur)
            cur = w
        else:
            cur = tst
    if cur:
        out.append(cur)
    return out


# ------------------------------------------------------------------------------------------- титры
def title(cv, text, x, y, t, t_in, t_out=None, size=70, color="#FFFFFF", maxw=800, bg=DARK):
    """Сдержанный титр: белый текст на тёмной полупрозрачной подложке, мягкое появление (без жёлтых плашек)."""
    if t < t_in:
        return
    a = ease_out(clamp((t - t_in) / 0.35))
    if t_out is not None and t > t_out:
        a *= 1 - clamp((t - t_out) / 0.25)
    if a <= 0:
        return
    f = font("Black", size)
    lines = wrap(text, f, maxw)
    lh = size * 1.18
    wmax = max(f.measureText(l) for l in lines)
    hh = lh * len(lines) + size * 0.55
    dy = 18 * (1 - a)
    box = rr(x - wmax / 2 - 34, y - hh / 2 + dy, wmax + 68, hh, 30)
    fillp(cv, box, bg, 0.78 * a)
    for i, l in enumerate(lines):
        _t(cv, l, x, y - hh / 2 + size * 0.28 + lh * (i + 0.78) + dy, size, color, "Black", "center", a)


def subtitle(cv, text, x, y, a=1.0, size=46, maxw=800):
    f = font("Bold", size)
    lines = wrap(text, f, maxw)
    lh = size * 1.24
    total = lh * len(lines)
    for i, ln in enumerate(lines):
        w = f.measureText(ln)
        yy = y - total / 2 + i * lh + size * 0.85
        bg = rr(x - w / 2 - 20, yy - size * 0.95, w + 40, size * 1.26, 14)
        fillp(cv, bg, "#120F22", 0.66 * a)
        cv.drawString(ln, x - w / 2, yy, f, paint("#FFFFFF", a))
    return y + total / 2


# ------------------------------------------------------------------------------------ экраны-мини
def dialer(name):
    def draw(cv, w, h):
        lin(cv, rr(0, 0, w, h, 0), (0, 0), (0, h), "#2A3550", "#151B2C")
        cv.drawCircle(w / 2, 220, 70, paint("#7A3B4E"))
        _t(cv, "АЭ", w / 2, 240, 52, "#FFFFFF", "Black", "center")
        _t(cv, name, w / 2, 360, 40, "#FFFFFF", "Bold", "center")
        _t(cv, "Чалуу…", w / 2, 410, 28, "#AAB4CC", "SemiBold", "center")
        cv.drawCircle(w / 2, 720, 50, paint("#3FBF6F"))
    return draw


def _bubble(cv, x, y, w, text, size, incoming=True, who=None, a=1.0, heart=False, maxw=None):
    f = font("SemiBold", size)
    lines = wrap(text, f, maxw or (w - 2 * size * 0.7))
    lh = size * 1.28
    bw = max(f.measureText(l) for l in lines) + size * 1.4 + (size * 1.1 if heart else 0)
    top = size * 0.75 if who else 0
    bh = lh * len(lines) + size * 0.8 + top
    bx = x if incoming else x + w - bw
    b = rr(bx, y, bw, bh, size * 0.7)
    fillp(cv, b, "#FFFFFF" if incoming else "#DDF5D2", a)
    outline(cv, b, 1.5, "#000000", 0.12 * a)
    if who:
        _t(cv, who, bx + size * 0.7, y + size * 0.95, size * 0.62, "#7A3B62", "Bold", a=a)
    for i, l in enumerate(lines):
        tw = _t(cv, l, bx + size * 0.7, y + top + size * 0.4 + lh * (i + 0.8), size, DARK, "SemiBold", a=a)
    if heart:
        hx, hy, k = bx + size * 0.7 + tw + size * 0.62, y + top + size * 0.4 + lh * (len(lines) - 1 + 0.8) - size * 0.36, size / 40
        hp = skia.Path()
        hp.moveTo(hx, hy + 12 * k)
        hp.cubicTo(hx - 22 * k, hy - 3 * k, hx - 12 * k, hy - 22 * k, hx, hy - 9 * k)
        hp.cubicTo(hx + 12 * k, hy - 22 * k, hx + 22 * k, hy - 3 * k, hx, hy + 12 * k)
        fillp(cv, hp, "#E0384A", a)
    return bh, (bx, y, bw, bh)


def chat_mini(g):
    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#EFE6DA")
        fillp(cv, rr(0, 0, w, 110, 0), "#2F5C53")
        _t(cv, "Айгүл эже", 70, 75, 30, "#FFFFFF", "Bold")
        _bubble(cv, 20, 360, w - 60, "Үй-бүлөбүз менен барабыз", 34, True, heart=True)
    return draw


def chat_full(g, t):
    """Чат с эже: в фокусе одно сообщение; вопросы других гостей — фоном (размыты, приглушены)."""
    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#EFE6DA")
        # фоновые уведомления других гостей
        def bgmsgs():
            for i, (who, s) in enumerate([("Бакыт байке", "Кайсы ресторан?"), ("Нургүл эже", "Саат канчада?"), ("Жылдыз", "Кайсы ресторан?")]):
                _bubble(cv, 16 + (i % 2) * 40, 150 + i * 120, w - 90, s, 24, True, who=who, a=0.85)
        blur_draw(cv, 3.5, bgmsgs)
        fillp(cv, rr(0, 0, w, h, 0), "#EFE6DA", 0.45)
        fillp(cv, rr(0, 0, w, 96, 0), "#2F5C53")
        cv.drawCircle(46, 50, 26, paint("#7A3B4E"))
        _t(cv, "АЭ", 46, 59, 22, "#FFFFFF", "Black", "center")
        _t(cv, "Айгүл эже", 86, 60, 28, "#FFFFFF", "Bold")
        u = back_out(clamp((t - 0.15) / 0.4), 1.6)
        cv.save()
        cv.translate(20, 520)
        cv.scale(0.7 + 0.3 * u, 0.7 + 0.3 * u)
        _bubble(cv, 0, 0, w - 40, "Үй-бүлөбүз менен барабыз", 36, True, who="Айгүл эже", heart=True)
        cv.restore()
        _t(cv, "19:42", w - 30, 640, 20, "#8A8A8A", align="right")
    return draw


def envelope(cv, x, y, w, ang=0.0, seal=True):
    cv.save()
    cv.translate(x, y)
    cv.rotate(math.degrees(ang))
    h = w * 0.66
    b = rr(-w / 2, -h / 2, w, h, w * 0.06)
    fillp(cv, b, "#FFF8EE")
    stroke(cv, [(-w / 2, -h / 2), (0, h * 0.08), (w / 2, -h / 2)], w * 0.02, "#C9B48A")
    outline(cv, b, max(2, w * 0.02), INK)
    if seal:
        cv.drawCircle(0, h * 0.05, w * 0.13, paint("#C98088"))
        outline(cv, ell(0, h * 0.05, w * 0.13, w * 0.13), max(1.5, w * 0.015), INK)
    cv.restore()


def send_screen(t):
    """Телефон отправителя: личная ссылка для «Айгүл эже» → нажатие «Жөнөтүү» → «Жөнөтүлдү»."""
    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#EFE6DA")
        fillp(cv, rr(0, 0, w, 96, 0), "#2F5C53")
        _t(cv, "Айгүл эже", 40, 62, 28, "#FFFFFF", "Bold")
        card = rr(24, 330, w - 48, 260, 22)
        fillp(cv, card, "#FFFFFF")
        outline(cv, card, 2, "#000000", 0.1)
        envelope(cv, 110, 430, 120)
        _t(cv, "Айгүл эже", 190, 410, 30, DARK, "Black")
        _t(cv, "жеке чакыруу", 190, 450, 24, "#7A3B62", "Bold")
        _t(cv, "Sakinah.day · S1", 190, 485, 20, "#777777")
        sent = t > 0.55
        btn = rr(24, 620, w - 48, 76, 38)
        fillp(cv, btn, "#2F5C53" if not sent else "#8FB8A8")
        _t(cv, "Жөнөтүү" if not sent else "Жөнөтүлдү", w / 2, 670, 30, "#FFFFFF", "Bold", "center")
        if 0.4 < t < 0.85:
            u = (t - 0.4) / 0.45
            p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6 * (1 - u) + 1, Color=C("#FFFFFF", 0.9 * (1 - u)))
            cv.drawCircle(w / 2, 658, 20 + 60 * u, p)
    return draw


def receive_screen(t):
    """Телефон получателя: экран блокировки → уведомление с конвертом и её именем."""
    def draw(cv, w, h):
        lin(cv, rr(0, 0, w, h, 0), (0, 0), (0, h), "#3E5A7A", "#1E2B44")
        _t(cv, "19:43", w / 2, 210, 84, "#FFFFFF", "Bold", "center")
        if t > 0:
            u = back_out(clamp(t / 0.35), 1.5)
            cv.save()
            cv.translate(0, -60 * (1 - u))
            card = rr(18, 300, w - 36, 190, 26)
            fillp(cv, card, "#FFFFFF", 0.95 * clamp(t / 0.15))
            envelope(cv, 80, 395, 90)
            _t(cv, "Азамат & Айдана", 140, 360, 24, DARK, "Black")
            _t(cv, "Урматтуу Айгүл эже!", 140, 400, 26, "#7A3B62", "Bold")
            _t(cv, "Сизди тойго чакырабыз", 140, 438, 22, "#555555")
            cv.restore()
    return draw


def panel_mini():
    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#F6F4EF")
        _t(cv, "Жооптор", 30, 120, 44, DARK, "Black")
        for i, (lab, v) in enumerate([("Ырасташты", "45"), ("Жалпы келет", "117"), ("Баш тартышты", "7")]):
            c = rr(20 + i * 120, 170, 110, 110, 16)
            fillp(cv, c, "#FFFFFF")
            _t(cv, v, 75 + i * 120, 250, 40, "#2E7D4F" if i < 2 else "#B03A48", "Black", "center")
    return draw


# ----------------------------------------------------------------------------------- Instagram-план
def ig_plan(t, logo=None, tap_t=2.4, bio=None):
    """НАРИСОВАННАЯ схема профиля (не скриншот): точный ник, реальный bio из Graph API, строка-ссылка с подписью
    «Профилдеги шилтеме». Нет фото, постов, подписчиков, галочки."""
    # реальный текст bio из Graph API (эмодзи опущены — шрифт ролика их не рисует)
    bio = bio or ["Премиум онлайн чакыруулар", "3D · 6 тил", "Ар бир конокко өз аты менен", "Шаблонду тандап, WhatsApp'ка жазыңыз"]

    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#FFFFFF")
        # «эскиз»: тонкая миллиметровка
        for i in range(0, int(h), 26):
            stroke(cv, [(0, i), (w, i)], 1, "#E9EEF5", caps=False)
        _t(cv, IG, 30, 84, 34, DARK, "Black")
        stroke(cv, [(24, 108), (w - 24, 108)], 2, "#DDDDDD", caps=False)
        # аватар: логотип бренда
        cx, cy, r = 86, 190, 58
        cv.drawCircle(cx, cy, r + 5, paint("#E8D9C0"))
        if logo is not None:
            cv.save()
            pth = ell(cx, cy, r, r)
            cv.clipPath(pth, skia.ClipOp.kIntersect, True)
            cv.drawImageRect(logo, skia.Rect.MakeXYWH(cx - r, cy - r, 2 * r, 2 * r), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
            cv.restore()
        else:
            cv.drawCircle(cx, cy, r, paint("#1F4D3E"))
        _t(cv, "sakinah.day", 170, 200, 32, DARK, "Black")
        yy = 300
        for b in bio:
            _t(cv, b, 30, yy, 22, DARK, "SemiBold")
            yy += 34
        # ссылка профиля
        hi0 = clamp((t - (tap_t - 0.9)) / 0.4)
        _t(cv, "Профилдеги шилтеме", 30, yy + 34, 30, "#B03A48", "Black", a=hi0)
        link_y = yy + 104
        lk = rr(22, link_y - 30, w - 44, 50, 14)
        hi = clamp((t - (tap_t - 0.9)) / 0.4)
        fillp(cv, lk, "#EAF3FF", 0.4 + 0.6 * hi)
        _t(cv, "sakinah-day.vercel.app", 34, link_y + 6, 25, "#1F5FBF", "Bold")
        # плашки-заглушки вместо кнопок (без выдуманных постов)
        for i in range(2):
            b = rr(24 + i * ((w - 60) / 2 + 12), link_y + 50, (w - 60) / 2, 54, 12)
            fillp(cv, b, "#F0F0F0")
        # подпись над ссылкой (палец приходит снизу справа и её не закрывает)
        if hi > 0:
            stroke(cv, [(60, link_y - 58), (60, link_y - 34)], 5, "#B03A48", a=hi)
            stroke(cv, [(60, link_y - 34), (50, link_y - 46)], 5, "#B03A48", a=hi)
            stroke(cv, [(60, link_y - 34), (70, link_y - 46)], 5, "#B03A48", a=hi)
        _t(cv, "схема", w - 30, h - 30, 18, "#9AA3B5", "Bold", "right")
        return link_y
    return draw


# ------------------------------------------------------------------------------------- WhatsApp-демо
def wa_demo(t, message, send_t=0.9):
    """Нарисованная демонстрация (изолированно): получатель +996 998 08 38 28, черновик = текст реальной ссылки каталога,
    нажатие «отправить» → исходящий пузырь. Без галочек прочтения и без ответа."""
    def draw(cv, w, h):
        fillp(cv, rr(0, 0, w, h, 0), "#ECE5DD")
        fillp(cv, rr(0, 0, w, 104, 0), "#1F6E5A")
        cv.drawCircle(48, 58, 26, paint("#CFE3DB"))
        _t(cv, PHONE_NUMBER, 88, 68, 26, "#FFFFFF", "Bold")
        _t(cv, "демонстрация", w / 2, 140, 17, "#8A9A90", "Bold", "center")
        f = font("SemiBold", 21)
        lines = []
        for para in message.split("\n"):
            lines += wrap(para, f, w - 140)
        sent = t >= send_t
        if sent:
            u = ease_out(clamp((t - send_t) / 0.35))
            lh = 28
            bh = lh * len(lines) + 40
            bx, by = 70, lerp(h - 120 - bh, 260, u)
            b = rr(bx, by, w - 90, bh, 18)
            fillp(cv, b, "#DCF8C6")
            for i, l in enumerate(lines):
                _t(cv, l, bx + 18, by + 34 + i * lh, 21, DARK, "SemiBold")
            _t(cv, "19:45", bx + w - 110, by + bh - 10, 16, "#6F8A6F", align="right")
            # пустое поле ввода
            inp = rr(16, h - 96, w - 110, 70, 35)
            fillp(cv, inp, "#FFFFFF")
            _t(cv, "Билдирүү", 44, h - 52, 22, "#9A9A9A")
        else:
            lh = 27
            ih = max(70, lh * len(lines) + 30)
            inp = rr(16, h - 26 - ih, w - 110, ih, 24)
            fillp(cv, inp, "#FFFFFF")
            for i, l in enumerate(lines):
                _t(cv, l, 34, h - 26 - ih + 34 + i * lh, 20, DARK, "SemiBold")
        # кнопка отправки
        bx, by = w - 52, h - 62
        press = 1 - 0.1 * (send_t - 0.12 < t < send_t + 0.1)
        cv.drawCircle(bx, by, 36 * press, paint("#1F8F6E"))
        tri = P([(bx - 13, by - 15), (bx + 17, by), (bx - 13, by + 15), (bx - 6, by)], True, False)
        fillp(cv, tri, "#FFFFFF")
        return (bx, by)
    return draw


def number_card(cv, x, y, w, a=1.0, big=86):
    """Карточка с номером (на одну строку)."""
    f = font("Black", big)
    tw = f.measureText(PHONE_NUMBER)
    k = min(1.0, (w - 80) / tw)
    hh = big * 2.6
    b = rr(x - w / 2, y - hh / 2, w, hh, 36)
    fillp(cv, b, "#FFFFFF", 0.96 * a)
    outline(cv, b, 3, INK, a)
    _t(cv, "WhatsApp", x, y - big * 0.55, big * 0.42, "#1F8F6E", "Black", "center", a)
    cv.save()
    cv.translate(x, y + big * 0.62)
    cv.scale(k, k)
    _t(cv, PHONE_NUMBER, 0, 0, big, DARK, "Black", "center", a)
    cv.restore()
