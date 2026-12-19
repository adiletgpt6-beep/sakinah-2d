"""V2: кухонные планы S01–S05, S11 (вступление), S12 (вступление), S14."""
from __future__ import annotations

import math

import skia

from engine.anim import clamp, lerp, ease_in_out, ease_out, back_out
from engine.ink import C, mix, paint, font, draw_text
from v2.draw import INK, P, fillp, op, crescent, stroke, clip_draw, lerp2, qbez, glow, outline
from v2 import world as Wd
from v2.world import rr, ell, W, H
from v2.act import figure, T, ev, expr, speaking
from v2.cast import ALL
from v2 import lipsync
from v2.edit import CUES
from v2 import ui
from v2 import hands2d as H2

TABLE_Y = 1185
AID = dict(x=318, y=818, s=232)
AZA = dict(x=772, y=800, s=246)
BASE_Z, BASE_Y = 1.30, -50   # средний план: камера ближе (раньше было слишком много пустого стола)


def S(t0):
    """перевод глобального времени реплики в локальное время плана"""
    return t0


def _seat(cv, t, g, aid, aza, aid_arms, aza_arms, table_fn=None, warmth=0.0, cam=(0, 0, 1.0), light=(-0.6, -0.7)):
    """Средний двухшот за кухонным столом. aid/aza — dict(head_pose, expr, ty, slump, dx, dy)."""
    cx, cy, z = cam
    z *= BASE_Z
    cy += BASE_Y
    cv.save()
    cv.translate(540, 960)
    cv.scale(z, z)
    cv.translate(-540 - cx, -960 - cy)
    Wd.kitchen_bg(cv, t, cam_x=cx, warmth=warmth)
    fa = figure("aidana")
    fz = figure("azamat")
    pa = dict(x=AID["x"] + aid.get("dx", 0), y=AID["y"] + aid.get("dy", 0), s=AID["s"])
    pz = dict(x=AZA["x"] + aza.get("dx", 0), y=AZA["y"] + aza.get("dy", 0), s=AZA["s"])
    # тела (без передних рук)
    fz.draw(cv, pz["x"], pz["y"], pz["s"], ty=aza.get("ty", -0.25), head_pose=aza["head_pose"], expr=aza["expr"], arms=aza_arms, t=g,
            light=light, slump=aza.get("slump", 0), parts="body", rim="#FFB574", rim_a=0.25)
    fa.draw(cv, pa["x"], pa["y"], pa["s"], ty=aid.get("ty", 0.22), head_pose=aid["head_pose"], expr=aid["expr"], arms=aid_arms, t=g,
            light=light, slump=aid.get("slump", 0), parts="body", rim="#FFB574", rim_a=0.25)
    Wd.table_top(cv, TABLE_Y, warm=warmth)
    if table_fn:
        table_fn(cv, "under")
    fz.draw(cv, pz["x"], pz["y"], pz["s"], ty=aza.get("ty", -0.25), arms=aza_arms, t=g, parts="arms")
    fa.draw(cv, pa["x"], pa["y"], pa["s"], ty=aid.get("ty", 0.22), arms=aid_arms, t=g, parts="arms")
    if table_fn:
        table_fn(cv, "over")
    cv.restore()


def _call_screen(name, g, lid_take, t0, sub="Чалуу…"):
    """Экран звонка (рисованный): имя, таймер, волна громкости по реальной дорожке."""
    def draw(cv, w, h):
        p = rr(0, 0, w, h, 0)
        Wd.lin(cv, p, (0, 0), (0, h), "#1F3B36", "#0F1F1C")
        f = font("Bold", 30)
        draw_text(cv, name, w / 2, 230, f, color="#FFFFFF", stroke_w=0, shadow=False)
        draw_text(cv, sub, w / 2, 275, font("SemiBold", 20), color="#A9C9BF", stroke_w=0, shadow=False)
        cv.drawCircle(w / 2, 130, 52, paint("#2F5C53"))
        draw_text(cv, "АС", w / 2, 142, font("Black", 34), color="#FFFFFF", stroke_w=0, shadow=False)
        lv = lipsync.level(lid_take, g - t0) if lid_take else 0
        for i in range(17):
            hh = 8 + 70 * lv * (0.5 + 0.5 * math.sin(i * 1.7 + g * 19)) * (1 - abs(i - 8) / 10)
            fillp(cv, rr(w / 2 - 8 * 22 / 2 * 2 + i * 22 - 8, 420 - hh / 2, 10, hh, 5), "#7FE0C4", 0.9)
        for k, (ic, col) in enumerate([("🔈", "#3A6E64"), ("", "#D9534F")]):
            cv.drawCircle(w / 2 + (k - 0.5) * 160, 700, 44, paint(col))
        # громкая связь — иконка динамика
        sp = P([(w / 2 - 95, 690), (w / 2 - 85, 690), (w / 2 - 70, 678), (w / 2 - 70, 722), (w / 2 - 85, 710), (w / 2 - 95, 710)], True, False)
        fillp(cv, sp, "#FFFFFF")
        stroke(cv, [(w / 2 + 62, 690), (w / 2 + 98, 712)], 8, "#FFFFFF")
    return draw


# ============================================================================================ S01
def _table_top_view(cv, warm=0.35):
    p = rr(-50, -50, W + 100, H + 100, 0)
    Wd.lin(cv, p, (0, 0), (0, H), "#C89B6B", "#A87A4C")
    for i in range(14):
        stroke(cv, [(-50, 120 + i * 140 + 20 * math.sin(i)), (W + 50, 140 + i * 140)], 3, "#9A6B40", a=0.35, caps=False)
    glow(cv, 380, 620, 1000, "#FFD49A", warm)


def cold_open(cv, t, g):
    """Сверху: список гостей с «?», карандаш замер; телефон на громкой связи — ресторан спрашивает. Титр-вопрос."""
    z = 1.0 + 0.035 * ease_in_out(t / 3.3)
    cv.save()
    cv.translate(495, 900)
    cv.scale(z, z)
    cv.translate(-495, -900)
    _table_top_view(cv)
    nx, ny, nw, nh = 440, 1000, 820, 600
    ang = -0.05
    Wd.notebook(cv, nx, ny, nw, nh, ang=ang)
    cv.save()
    cv.translate(nx, ny)
    cv.rotate(math.degrees(ang))
    names = ["Айгүл эже", "Бакыт байке", "Нургүл эже", "Асановдор", "Токтогул байке", "Жылдыз эже"]
    for i, nm in enumerate(names):
        yy = -nh / 2 + 110 + i * 78
        Wd.hand_text(cv, nm, -nw / 2 + 36, yy, 42, color="#2B3A67")
        Wd.hand_text(cv, "?", -52, yy, 46, color="#B03A48", weight="Bold")
    Wd.hand_text(cv, "Конок:", 36, -nh / 2 + 110, 46, color="#2B3A67", weight="Bold")
    Wd.hand_text(cv, "???", 70, -nh / 2 + 220, 88, color="#B03A48", weight="Black")
    cv.restore()
    # телефон на громкой связи
    Wd.phone(cv, 850, 640, 200, ang=0.14, screen=_call_screen("Ресторан «Ак Сарай»", g, "L01", CUES["L01"][0], "Громкая байланыш"))
    # карандаш замер над «?» у «Айгүл эже», потом постукивает
    tap = max(0.0, math.sin((t - 2.1) * 9)) if t > 2.1 else 0.0
    aid = ALL["aidana"]
    px, py = 600, 1170 - 10 * tap
    # рукав из-за нижнего правого края
    sl = P([(px + 250, py + 150), (W + 80, py + 520), (W + 80, py + 820), (px + 160, py + 330)], True, False)
    fillp(cv, sl, "#8DAF97"); outline(cv, sl, 3, INK)
    H2.pencil_grip(cv, px, py, 0.72, 190, aid.skin, aid.skin_sh, pencil_fn=lambda c: Wd.pencil(c, 0, 0, 0, L=330))
    cv.restore()
    ui.title(cv, "Тоюңузга канча конок келет?", 495, 270, t, 0.35, size=68)


# ============================================================================================ S02
def kitchen_stop(cv, t, g):
    # Азамат: тянется к своему телефону на столе, поднимает — Айдана кладёт ладонь на его запястье.
    reach = T((0.0, 0.0), (0.35, 0.0), (1.0, 1.0, "io"), (1.55, 1.0), (2.0, 1.25, "io"), (2.25, 1.15, "out"), (3.2, 0.25, "io"), (5.3, 0.2))
    # Айдана
    grab = T((0.0, 0.0), (1.85, 0.0), (2.25, 1.0, "out"), (3.0, 1.0), (3.4, 0.0, "io"), (5.3, 0.0))
    show = T((0.0, 0.0), (3.1, 0.0), (3.8, 1.0, "back"), (5.3, 1.0))
    r = reach(t); gb = grab(t); sh = show(t)
    # телефон Азамата: на столе → в руке у груди
    ph_table = (640, 1262)
    ph_hand = (715, 1075)
    k = clamp(r)
    php = lerp2(ph_table, ph_hand, ease_in_out(clamp((r - 0.55) / 0.45))) if r > 0.55 else ph_table
    aza_wrist = lerp2((850, 1260), (php[0] + 40, php[1] + 40), ease_in_out(min(1, r)))
    if r > 1.0:
        aza_wrist = (aza_wrist[0] + 30 * (r - 1), aza_wrist[1] - 160 * (r - 1))
    # ладонь Айданы на запястье Азамата
    aid_r = lerp2((470, 1250), (aza_wrist[0] - 10, aza_wrist[1] + 10), ease_in_out(gb))
    aid_l = lerp2((240, 1255), (430, 1000), ease_in_out(sh))
    aza_e = expr("azamat", g, ev(dict(
        target=T((0, (640, 1260)), (1.5, (640, 1200)), (2.2, (330, 640)), (3.6, (420, 980)), (5.3, (420, 980))),
        brow_in=T((0, 0.0), (2.2, 0.0), (2.5, 0.55, "out"), (3.6, 0.2), (4.2, 0.4), (5.3, 0.3)),
        brow_out=T((0, 0.0), (2.2, 0.0), (2.5, 0.4, "out"), (3.8, 0.6), (5.3, 0.5)),
        lid=T((0, 1.0), (2.25, 1.0), (2.4, 1.15), (3.0, 1.0)),
        smile=T((0, 0.1), (2.2, 0.1), (2.5, -0.1), (4.2, 0.0), (5.0, 0.35)),
        asym=T((0, 0.0), (4.6, 0.0), (5.0, 0.4)),
    ), t), blink_times=(2.15, 3.65))
    aid_e = expr("aidana", g, ev(dict(
        target=T((0, (500, 1240)), (1.4, (500, 1240)), (1.75, (720, 610)), (3.2, (720, 600)), (3.7, (430, 980)), (4.4, (740, 600)), (5.3, (740, 600))),
        brow_in=T((0, 0.0), (1.6, 0.0), (1.9, 0.6, "out"), (2.6, 0.5), (3.3, 0.1), (5.3, 0.15)),
        brow_out=T((0, 0.1), (1.9, 0.3), (2.8, 0.15)),
        knit=T((0, 0.0), (1.8, 0.0), (2.0, 0.35), (2.8, 0.0)),
        smile=T((0, 0.15), (1.7, 0.0), (3.2, 0.2), (3.8, 0.45), (5.3, 0.5)),
        lower=T((0, 0.15), (3.4, 0.15), (3.9, 0.4)),
    ), t), blink_times=(1.62, 3.5, 4.35))
    aza = dict(head_pose=dict(yaw=ev(dict(y=T((0, -0.15), (1.4, -0.12), (2.2, -0.45, "out"), (3.7, -0.3), (5.3, -0.38))), t)["y"],
                              pitch=T((0, 0.35), (1.6, 0.25), (2.2, 0.0), (3.6, 0.12), (5.3, 0.1))(t), roll=T((0, 0.0), (2.3, -0.04), (5.3, 0.03))(t)),
               expr=aza_e, ty=-0.3, slump=0.0, dx=-12 * k, dy=8 * clamp(r))
    aid = dict(head_pose=dict(yaw=T((0, 0.1), (1.5, 0.12), (1.85, 0.48, "out"), (3.3, 0.42), (3.8, 0.2), (4.4, 0.45), (5.3, 0.45))(t),
                              pitch=T((0, 0.3), (1.5, 0.28), (1.9, 0.0), (5.3, 0.05))(t), roll=T((0, 0.0), (1.9, 0.05), (3.0, 0.0), (4.4, 0.06))(t)),
               expr=aid_e, ty=0.3, dx=22 * gb, dy=-6 * gb)

    def obj_phone(cv2, hp):
        pass

    aza_arms = {
        "l": dict(target=aza_wrist, pose="hold" if r > 0.5 else "flat", angle=-2.6 if r < 0.5 else -2.2, hside=-1),
        "r": dict(target=(905, 1300), pose="relaxed", angle=-1.9),
    }
    aid_arms = {
        "r": dict(target=aid_r, pose="wrist" if gb > 0.5 else "flat", angle=lerp(-0.25, -0.15, gb)),
        "l": dict(target=aid_l, pose="hold" if sh > 0.2 else "flat", angle=lerp(-0.4, -1.4, sh)),
    }

    def table_fn(cv2, layer):
        if layer == "under":
            # телефон Азамата
            if r <= 0.55:
                Wd.phone(cv2, ph_table[0], ph_table[1], 92, ang=0.4, persp=0.8, screen=None, lit=0.4)
            # пиалы и чайник позади
            Wd.piala(cv2, 300, 1300, 46)
            Wd.teapot(cv2, 150, 1260, 52)
        else:
            if r > 0.55:
                Wd.phone(cv2, php[0], php[1], 92, ang=lerp(0.4, -0.25, clamp((r - 0.55) / 0.45)), persp=lerp(0.8, 0.0, clamp((r - 0.55) / 0.45)),
                         screen=ui.dialer("Айгүл эже"), lit=0.9)
            if sh > 0.02:
                # телефон Айданы: поворачивает экраном к нему
                Wd.phone(cv2, aid_l[0] + 50, aid_l[1] - 70, 118, ang=lerp(0.3, 0.12, sh), screen=ui.chat_mini(g), lit=lerp(0.3, 1.0, sh))

    _seat(cv, t, g, aid, aza, aid_arms, aza_arms, table_fn, cam=(10 * math.sin(t * 0.4), -10 + 6 * t, 1.04 + 0.012 * t))


# ============================================================================================ S03
def chat(cv, t, g):
    """Через плечо Айданы: в фокусе одно сообщение-источник; вопросы других гостей — фоном. Азамат наклоняется справа."""
    Wd.kitchen_bg(cv, g, cam_x=-80, focus_blur=10)
    fz = figure("azamat")
    lean = ease_out(clamp(t / 0.7))
    ez = expr("azamat", g, ev(dict(target=(430, 760), brow_in=T((0, 0.2), (0.5, 0.45), (2.0, 0.4)), brow_out=T((0, 0.3), (2, 0.4)), smile=0.0), t), blink_times=(0.3,))
    fz.draw(cv, 900 - 40 * lean, 640 + 10 * lean, 300, ty=-0.55, head_pose=dict(yaw=-0.42, pitch=0.3, roll=-0.08), expr=ez, t=g, parts="body",
            rim="#FFB574", rim_a=0.3)
    aid = ALL["aidana"]
    pw, cx, cy = 470, 430, 820
    ph = pw * 844 / 390
    rect = (cx - pw / 2, cy - ph / 2, cx + pw / 2, cy + ph / 2)
    H2.phone_fingers_back(cv, rect, aid.skin, aid.skin_sh, s=120, side=1, fingers_y=(0.62, 0.72, 0.81, 0.89))
    Wd.phone(cv, cx, cy, pw, ang=0.0, screen=ui.chat_full(g, t))
    H2.phone_grip(cv, rect, aid.skin, aid.skin_sh, s=120, side=1, thumb_y=0.86)
    # плечо и затылок Айданы (передний план, вне фокуса)
    def fg():
        sh_ = P([(-60, 1420), (130, 1300), (300, 1380), (330, 1990), (-60, 1990)], True)
        fillp(cv, sh_, "#7E9E88")
        fillp(cv, Wd.ell(30, 1150, 200, 250), "#221B2A")
        fillp(cv, Wd.ell(70, 930, 80, 72), "#221B2A")
    Wd.blur_draw(cv, 9, fg)


# ============================================================================================ S04
def notebook(cv, t, g):
    """Сверху: Айдана придерживает страницу ладонью, Азамат пишет «2?», она стучит пальцем по своему «3?»."""
    _table_top_view(cv, 0.3)
    nx, ny, nw, nh = 495, 820, 900, 640
    ang = 0.03
    Wd.notebook(cv, nx, ny, nw, nh, ang=ang)
    cv.save()
    cv.translate(nx, ny)
    cv.rotate(math.degrees(ang))
    L = -nw / 2
    Wd.hand_text(cv, "Айгүл эже", L + 40, -nh / 2 + 120, 54, color="#2B3A67", weight="Bold")
    Wd.hand_text(cv, "Азамат:", L + 50, -nh / 2 + 240, 42, color="#2B3A67")
    Wd.hand_text(cv, "Айдана:", L + 50, -nh / 2 + 350, 42, color="#2B3A67")
    w2 = clamp((t - 0.45) / 0.7)
    Wd.hand_text(cv, "2?", L + 250, -nh / 2 + 244, 70, color="#2B3A67", reveal=w2, weight="Bold")
    Wd.hand_text(cv, "3?", L + 250, -nh / 2 + 354, 70, color="#B03A48", weight="Bold")
    if t > 3.0:
        Wd.hand_text(cv, "?!", 70, -nh / 2 + 300, 130, color="#B03A48", reveal=clamp((t - 3.0) / 0.45), weight="Black")
    cv.restore()
    aid = ALL["aidana"]; aza = ALL["azamat"]
    # Айдана: левая ладонь прижимает угол страницы (снизу слева)
    sl = P([(-80, 1460), (90, 1150), (250, 1230), (40, 1640)], True, False)
    fillp(cv, sl, "#8DAF97"); outline(cv, sl, 3, INK)
    H2.flat(cv, 150, 1185, -1.05, 210, aid.skin, aid.skin_sh, side=1, spread=0.6)
    # правая рука Айданы входит снизу и стучит по «3?»
    if t > 1.5:
        k = ease_out(clamp((t - 1.5) / 0.35))
        tp = max(0.0, math.sin((t - 1.95) * 2 * math.pi * 2.2)) if 1.95 < t < 3.0 else 0.0
        tx, ty = nx + L + 300, ny - nh / 2 + 360   # кончик у «3?»
        bx, by = tx + 70, ty + 500 * (1 - k) + 420
        cv.save()
        sl2 = P([(bx - 60, by + 40), (bx + 120, by + 20), (bx + 330, 1990), (bx - 10, 1990)], True, False)
        fillp(cv, sl2, "#8DAF97"); outline(cv, sl2, 3, INK)
        H2.point(cv, bx, by, math.atan2(ty - by, tx - bx), 200, aid.skin, aid.skin_sh, side=-1, press=tp)
        cv.restore()
    # Азамат пишет справа
    hes = T((0, 0.0), (2.0, 0.0), (2.4, 1.0), (4.4, 1.0))(t)
    wx = nx + L + 250 + 80 * w2 + (0 if t < 1.2 else 70) + 110 * hes
    wy = ny - nh / 2 + 236 + 5 * math.sin(t * 25) * (0.45 < t < 1.15) - 50 * hes
    sl3 = P([(wx + 280, wy + 120), (W + 80, wy + 300), (W + 80, wy + 620), (wx + 230, wy + 330)], True, False)
    fillp(cv, sl3, "#C98F3C"); outline(cv, sl3, 3, INK)
    H2.pencil_grip(cv, wx, wy, 0.55 - 0.2 * hes, 200, aza.skin, aza.skin_sh, pencil_fn=lambda c: Wd.pencil(c, 0, 0, 0, L=330))


# ============================================================================================ S05
def seal_send(cv, t, g):
    """Карандаш обводит «Айгүл эже» → круг становится печатью → личная ссылка уходит с телефона Айданы к телефону эже."""
    split = ease_in_out(clamp((t - 1.7) / 0.5))
    # фон: кухня тёплая слева/снизу — комната эже справа/сверху
    p = rr(-50, -50, W + 100, H + 100, 0)
    Wd.lin(cv, p, (0, 0), (0, H), "#C89B6B", "#A87A4C")
    if split > 0:
        diag = P([(W + 10, -10), (W + 10, lerp(-10, 1100, split)), (-10, lerp(-10, 620, split)), (-10, -10)], True, False)
        Wd.lin(cv, diag, (0, 0), (0, 900), "#5D7A8C", "#46606F")
        stroke(cv, [(-10, lerp(-10, 620, split)), (W + 10, lerp(-10, 1100, split))], 6, "#FFF1DA", a=0.9)
    # блокнот (уходит вниз-влево)
    nb_y = 980 + 520 * split
    nb_a = 1 - clamp((t - 1.9) / 0.4)
    cv.save()
    if nb_a < 1:
        cv.saveLayerAlpha(None, int(255 * nb_a))
    cv.translate(520, nb_y)
    cv.scale(1 - 0.35 * split, 1 - 0.35 * split)
    cv.translate(-520, -nb_y)
    Wd.notebook(cv, 520, nb_y, 860, 560, ang=0.03)
    Wd.hand_text(cv, "Айгүл эже", 520 - 330, nb_y - 120, 64, color="#2B3A67", weight="Bold")
    # обводка карандашом
    u = ease_out(clamp(t / 0.9))
    cx, cy, rx, ry = 520 - 190, nb_y - 140, 210, 70
    n = 60
    pts = []
    for i in range(int(n * 1.1 * u) + 1):
        a = -2.6 + 2 * math.pi * 1.1 * i / n
        rr_ = 1 + 0.04 * math.sin(i * 0.5)
        pts.append((cx + rx * rr_ * math.cos(a), cy + ry * rr_ * math.sin(a)))
    morph = clamp((t - 0.95) / 0.45)
    if len(pts) > 2 and morph < 1:
        stroke(cv, pts, 7, "#2B3A67", a=1 - morph)
    if t < 1.0:
        tip = pts[-1] if pts else (cx + rx, cy)
        Wd.pencil(cv, tip[0], tip[1], -0.8, L=320)
    if nb_a < 1:
        cv.restore()
    cv.restore()
    # печать: проявляется из круга, затем «прыгает» на телефон отправителя
    if morph > 0:
        sx, sy = lerp2((cx, cy + 520 * split * 0), (300, 1250), split) if split > 0 else (cx, cy)
        r = lerp(60, 70, back_out(morph))
        Wd.wax_seal(cv, sx, sy, r, letter="А&А", a=min(1, morph * 2))
    if split > 0.05:
        # телефон отправителя (кухня, слева снизу) и получателя (комната эже, справа сверху)
        Wd.phone(cv, 270, 1180 + 40 * (1 - split), 300, ang=0.08, screen=ui.send_screen(t - 1.9), lit=split)
        Wd.phone(cv, 800, 520 - 40 * (1 - split), 270, ang=-0.1, screen=ui.receive_screen(t - 3.1), lit=split)
        Wd.hand_text(cv, "Айдана", 450, 1250, 44, color="#FFF6E6", weight="Bold", a=split)
        Wd.hand_text(cv, "Айгүл эже", 470, 420, 44, color="#FFF6E6", weight="Bold", a=split)
        # конверт с печатью летит по дуге
        fu = clamp((t - 2.55) / 0.75)
        if 0 < fu < 1:
            p0, p2 = (300, 1120), (790, 560)
            c = (300, 560)
            e = ease_in_out(fu)
            x = (1 - e) ** 2 * p0[0] + 2 * (1 - e) * e * c[0] + e * e * p2[0]
            y = (1 - e) ** 2 * p0[1] + 2 * (1 - e) * e * c[1] + e * e * p2[1]
            for k in range(6):
                ee = max(0, e - k * 0.03)
                xx = (1 - ee) ** 2 * p0[0] + 2 * (1 - ee) * ee * c[0] + ee * ee * p2[0]
                yy = (1 - ee) ** 2 * p0[1] + 2 * (1 - ee) * ee * c[1] + ee * ee * p2[1]
                cv.drawCircle(xx, yy, 10 - k * 1.4, paint("#FFF1DA", 0.5))
            ui.envelope(cv, x, y, 110, ang=-0.3 + 0.5 * e)


# ============================================================================================ S11-a / S12-a / S14
def kitchen_listen(cv, t, g, mode, look_phone=True):
    """Двухшот: оба смотрят в телефон Азамата (S11-a) / Азамат спрашивает (S12-a)."""
    aza_e = expr("azamat", g, ev(dict(target=(640, 1080) if mode == "panel" else (330, 640), brow_out=0.25, brow_in=0.2,
                                     smile=0.1), t), blink_times=(0.4,))
    aid_e = expr("aidana", g, ev(dict(target=(640, 1080), lower=0.2, smile=0.15, brow_in=0.1), t), blink_times=(0.8,))
    aza = dict(head_pose=dict(yaw=-0.3 if mode == "panel" else -0.45, pitch=0.35 if mode == "panel" else 0.05, roll=0.0), expr=aza_e, ty=-0.35, dx=-30)
    aid = dict(head_pose=dict(yaw=0.35, pitch=0.35, roll=0.05), expr=aid_e, ty=0.3, dx=30)
    aza_arms = {"l": dict(target=(640, 1160), pose="phone", angle=-1.75, hside=-1), "r": dict(target=(740, 1200), pose="hold", angle=-2.0)}
    aid_arms = {"r": dict(target=(500, 1250), pose="relaxed", angle=-0.5), "l": dict(target=(260, 1255), pose="relaxed", angle=-0.6)}

    def table_fn(cv2, layer):
        if layer == "over":
            Wd.phone(cv2, 660, 1080, 120, ang=-0.12, screen=ui.panel_mini(), lit=1.0)
    _seat(cv, t, g, aid, aza, aid_arms, aza_arms, table_fn, cam=(0, 0, 1.06))


def restaurant_tea(cv, t, g):
    """S14: ресторан звонит (громкая связь) → уверенный ответ, Айдана закрывает блокнот → Азамат наливает чай → она принимает пиалу."""
    if 4.7 <= t < 7.1:
        return _tea_close(cv, t - 4.7, g)
    t15 = CUES["L15"][0] - 61.30
    close_nb = ease_in_out(clamp((t - 3.4) / 0.7))
    take = ease_in_out(clamp((t - 7.2) / 0.6))
    aid_e = expr("aidana", g, ev(dict(
        target=T((0, (520, 1270)), (1.6, (520, 1270)), (2.0, (700, 620)), (3.4, (480, 1260)), (4.2, (700, 620)), (8.2, (520, 1180))),
        smile=T((0, 0.1), (1.8, 0.25), (3.0, 0.45), (7.3, 0.55), (7.8, 0.75)),
        lower=T((0, 0.1), (3.0, 0.35), (7.6, 0.45)),
        brow_out=T((0, 0.3), (1.0, 0.1), (7.4, 0.2)),
    ), t), blink_times=(1.9, 3.45, 7.25))
    aza_e = expr("azamat", g, ev(dict(
        target=T((0, (520, 1270)), (1.8, (330, 640)), (8.2, (330, 650))),
        smile=T((0, 0.05), (2.6, 0.1), (3.4, 0.5), (8.2, 0.6)),
        lower=T((0, 0.0), (3.2, 0.35)),
        brow_out=T((0, 0.15), (2.8, 0.45), (3.6, 0.25)),
    ), t), blink_times=(2.1, 3.3))
    aid = dict(head_pose=dict(yaw=T((0, 0.15), (1.8, 0.45), (3.4, 0.2), (4.2, 0.45), (8.2, 0.35))(t), pitch=T((0, 0.3), (1.8, 0.0), (3.4, 0.3), (4.2, 0.0), (7.3, 0.18))(t),
                              roll=0.04), expr=aid_e, ty=0.3, dx=10)
    aza = dict(head_pose=dict(yaw=-0.45, pitch=T((0, 0.25), (1.8, 0.0))(t), roll=-0.03), expr=aza_e, ty=-0.35)
    aid_arms = {
        "r": dict(target=lerp2((470, 1270), (560, 1250), close_nb) if t < 7.2 else lerp2((560, 1250), (470, 1180), take), pose="flat" if t < 7.2 else "cup", angle=-0.2),
        "l": dict(target=(250, 1270) if t < 7.2 else lerp2((250, 1270), (390, 1185), take), pose="flat" if t < 7.2 else "cup", angle=-0.4 if t < 7.2 else -0.8, hside=1),
    }
    aza_arms = {"l": dict(target=(640, 1255), pose="relaxed", angle=-2.6, hside=-1), "r": dict(target=(860, 1270), pose="relaxed", angle=-1.9)}

    def table_fn(cv2, layer):
        if layer == "under":
            Wd.phone(cv2, 610, 1300, 110, ang=0.3, persp=0.75, screen=_call_screen("Ресторан «Ак Сарай»", g, "L15", CUES["L15"][0], "Громкая байланыш"))
            nb_x = 420
            cv2.save()
            cv2.translate(nb_x, 1340)
            cv2.scale(1, 0.38)
            Wd.notebook(cv2, 0, 0, 420, 300, closed=close_nb)
            cv2.restore()
            if t < 7.2:
                Wd.piala(cv2, 440, 1220, 40, fill_lvl=1.0 if t > 7.0 else 0.0)
            Wd.teapot(cv2, 760, 1225, 50)
        else:
            if t >= 7.2:
                Wd.piala(cv2, lerp(440, 430, take), lerp(1220, 1150, take), 40, fill_lvl=1.0)
                Wd.steam(cv2, lerp(440, 430, take), lerp(1200, 1130, take), g, a=0.4)
    _seat(cv, t, g, aid, aza, aid_arms, aza_arms, table_fn, warmth=clamp(t / 4), cam=(0, -20, 1.05 + 0.01 * t))


def _tea_close(cv, t, g):
    """Крупно, профиль: чайник справа носиком к пиале, струя по дуге, уровень растёт, последняя капля."""
    Wd.kitchen_bg(cv, g, cam_x=40, focus_blur=14, warmth=1.0)
    Wd.table_top(cv, 1180, warm=1.0)
    pour = T((0, 0.0), (0.35, 0.0), (0.7, 1.0, "out"), (1.85, 1.0), (2.1, 0.0, "io"), (2.4, 0.0))(t)
    tilt = lerp(0.0, 0.55, ease_in_out(clamp((t - 0.1) / 0.55))) if t < 1.9 else lerp(0.55, 0.0, ease_in_out(clamp((t - 1.9) / 0.4)))
    ang = -tilt
    s = 195
    tx, ty = 690 - 50 * tilt, 800 + 40 * tilt
    aza = ALL["azamat"]
    from v2.body import Hand
    hz = Hand(aza.skin, aza.skin_sh)
    lvl = clamp((t - 0.62) / 1.3)
    px, py = 300, 1330
    # блюдце + пиала на столе
    fillp(cv, ell(px + 12, py + 160, 255, 56), "#3A2618", 0.18)
    sau = ell(px, py + 142, 240, 54)
    fillp(cv, sau, "#F3EEE5"); outline(cv, sau, 3, INK)
    Wd.piala(cv, px, py, 190, fill_lvl=lvl * 0.92, t=g, ripple=1.0 if 0.6 < t < 2.1 else 0.0)
    # матрица чайника: ручка (зеркально — справа)
    m = skia.Matrix(); m.setTranslate(tx, ty); m.preRotate(math.degrees(ang)); m.preScale(-s, s)
    hp = m.mapXY(-1.2, -0.05); hx, hy = hp.x(), hp.y()
    # рукав Азамата: сужается к запястью, из-за правого края
    wx, wy = hx + 95, hy + 30
    fa = P([(wx + 60, wy - 52), (hx + 20, hy - 34), (hx + 10, hy + 40), (wx + 60, wy + 52)], True)
    sl = P([(W + 60, wy - 150), (wx + 40, wy - 62), (wx + 10, wy - 10), (wx + 40, wy + 62), (W + 60, wy + 210)], True)
    fillp(cv, sl, "#C98F3C"); fillp(cv, crescent(sl, 0, 18), "#A8722A", 0.55); outline(cv, sl, 3, INK)
    cuff = P([(wx + 52, wy - 66), (wx + 22, wy - 4), (wx + 52, wy + 66), (wx + 78, wy + 60), (wx + 60, wy - 2), (wx + 80, wy - 62)], True)
    fillp(cv, cuff, "#F5F1EA"); outline(cv, cuff, 2.5, INK)
    fillp(cv, fa, aza.skin); outline(cv, fa, 3, INK)
    tip, vdir = Wd.teapot(cv, tx, ty, s, ang=ang, flip=True)
    hz.draw(cv, hx + 24, hy + 10, math.pi + ang * 0.6, 330, "handle", -1, lw=3)
    land = (px + 10, py + 25 - 38 * lvl)
    Wd.tea_stream(cv, tip, vdir, land, pour, g, w=24)
    if 2.0 < t < 2.4:
        u = (t - 2.0) / 0.4
        d = lerp2(tip, land, ease_in_out(u) ** 1.6)
        fillp(cv, P([(d[0], d[1] - 16), (d[0] + 9, d[1] + 2), (d[0], d[1] + 12), (d[0] - 9, d[1] + 2)], True), "#C7742F")
    Wd.steam(cv, px, py - 30, g, a=0.5 * lvl)
