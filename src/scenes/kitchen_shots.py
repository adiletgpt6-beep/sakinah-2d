"""Кухонные планы: S01 (крупный Айданы), S02 (два звонка), S13 (финал, тот же ракурс теплее)."""
from __future__ import annotations

import math

import skia

from characters.rig import Person, phone_back
from engine.anim import Cam, K, back_out, clamp, ease_in_out, ease_out, spring_follow, win
from engine.ink import C, INK, blurred_layer, fill, ink_line, mix, paint, paper_overlay, radial
from engine.lipsync import level
from props.props import boorsok_plate, call_screen, notebook, pendant_lamp, phone, piala, rect_quad, speaker_screen, teapot
from scenes.acting import breathe, face, keyed_face, speaking
from scenes.common import caption
from scenes.kitchen import GOLD, back_picture, lamp_glow, table

A = Person("aidana")
Z = Person("azamat")
TY = 1310  # край стола в общем плане

# посадка в общем плане
XA, YA, SA = 300, 770, 300
XZ, YZ, SZ = 790, 750, 320

LIST_A = [("Айгүл эже — 2?", 0.22, 0.16, "#213D78", 46, 1.0)]


def warm_at(g):
    return 1.0 if g >= 70.6 else 0.0


def ear_pose(x, y, s, side):
    """Рука у уха: цель для кисти и четырёхугольник телефона. side=-1 — левый край кадра."""
    wx, wy = x + side * 0.30 * s, y + 0.30 * s
    q = rect_quad(x + side * 0.36 * s, y + 0.02 * s, 0.17 * s, 0.38 * s, side * 8)
    return (wx, wy), q


def background(cv, warm, g, cam=None, blur=0.0):
    def bg():
        cv.save()
        if cam:
            cam.apply(cv)
        cv.drawPicture(back_picture(int(round(warm * 10))))
        lamp_glow(cv, warm, flicker=0.01 * math.sin(g * 13))
        cv.restore()
    if blur > 0:
        blurred_layer(cv, blur, bg)
    else:
        bg()


def table_props(cv, g, warm, notebook_lines=LIST_A, tea_t=None, pialas=True, phone_on_table=None, teapot_on=True):
    table(cv, warm, y=TY)
    notebook(cv, [(110, 1450), (450, 1430), (480, 1720), (100, 1740)], lines=notebook_lines)
    if teapot_on:
        teapot(cv, 610, 1430, 85)
    if pialas:
        piala(cv, 410, 1395, 58, steam_t=g, warm=warm)
        piala(cv, 790, 1500, 66, steam_t=g + 0.7, warm=warm)
    boorsok_plate(cv, 880, 1700, 140)
    if phone_on_table:
        phone_on_table(cv)


# ------------------------------------------------------------------ S01
def s01(cv, t, g):
    """ECU Айданы: голос ресторана из телефона, вопрос-титр с первых кадров."""
    z = 1.0 + 0.05 * ease_in_out(t / 3.4)
    cam = Cam(XA + 40, YA + 120, 2.35)
    background(cv, 0.0, g, cam, blur=7)
    cv.save()
    cv.translate(540, 980)
    cv.scale(z, z)
    cv.translate(-540, -980)
    keys = [
        (0.0, dict(yaw=0.18, pitch=0.10, gaze=(0.55, -0.55), brow_l=0.25, brow_r=0.35, lid=0.16)),
        (1.3, dict(yaw=0.18, pitch=0.10, gaze=(0.55, -0.55), brow_l=0.4, brow_r=0.5, lid=0.16)),
        (1.75, dict(yaw=0.12, pitch=0.06, gaze=(0.3, -0.35), brow_l=0.1, brow_r=0.25, furrow=0.55, lid=0.2, mouth_shift=0.3)),
        (2.4, dict(yaw=0.12, pitch=0.06, gaze=(0.3, -0.35), brow_l=0.1, brow_r=0.3, furrow=0.6, lid=0.2, mouth_shift=0.35)),
        (2.85, dict(yaw=0.30, pitch=0.0, gaze=(0.95, 0.05), brow_l=0.35, brow_r=0.55, furrow=0.2, lid=0.1, mouth_open=0.12, mouth_wide=-0.4)),
        (3.4, dict(yaw=0.33, pitch=0.0, gaze=(0.95, 0.05), brow_l=0.4, brow_r=0.6, furrow=0.2, lid=0.1, mouth_open=0.14, mouth_wide=-0.4)),
    ]
    fb = keyed_face(t, keys)
    f = face("aidana", g, fb, extra_blinks=(1.55, 2.6))
    s = 720
    x, y = 470, 760 + breathe(g, "aidana", 3)
    # телефон на громкой связи в руке, экран к зрителю
    lvl = level("L01", g - 0.25)

    def scr(c, w, h):
        call = speaker_screen("«Ак Сарай» ресторан", t=g)
        call(c, w, h)
    q = rect_quad(820, 1520, 300, 620, -14, persp=0.04)
    strand = spring_follow(K((0, 0.0), (1.6, 0.0), (2.85, 1.0), (3.4, 0.8)), t, 40, 7)
    A.draw(cv, x, y, s, f, t=g, yaw=0.12, lw_scale=0.62, strand_off=strand * 1.5,
           arms={"r": dict(target=(760, 1745), angle=-80, pose="grip", side=1, scale=0.5)},
           phone_cfg=dict(hand="r", quad=q, screen=scr, back=False, glare=0.6), torso_h=1.4)
    # свечение экрана на лице снизу
    radial(cv, 780, 1300, 600, "#9FB8FF", 0.10 + 0.05 * lvl, skia.BlendMode.kScreen)
    cv.restore()
    caption(cv, "Тоюңузга канча конок келет?", 540, 250, t, 0.12, None, size=86, maxw=900)


# ------------------------------------------------------------------ общий план кухни
def master(cv, g, warm, fa, fz, armsA, armsZ, phoneA=None, phoneZ=None, cam=None, props_kw=None, overA=None, overZ=None,
           headA=(0, 0), headZ=(0, 0), yawA=0.12, yawZ=-0.1, front_props=None):
    cam = cam or Cam(540, 960, 1.0)
    background(cv, warm, g, cam)
    cv.save()
    cam.apply(cv)
    pendant_lamp(cv, 540, -10, 150, 120, swing=2.0 * math.sin(g * 0.8))
    bA = breathe(g, "aidana", 3)
    bZ = breathe(g, "azamat", 3)
    # тела, головы → стол → руки поверх стола
    armsA_fn = A.draw(cv, XA, YA + bA, SA, fa, t=g, yaw=yawA, arms=armsA, phone_cfg=phoneA, head_dx=headA[0], head_dy=headA[1],
                      over=overA, torso_h=1.7, defer=True)
    armsZ_fn = Z.draw(cv, XZ, YZ + bZ, SZ, fz, t=g, yaw=yawZ, arms=armsZ, phone_cfg=phoneZ, head_dx=headZ[0], head_dy=headZ[1],
                      over=overZ, torso_h=1.7, defer=True)
    table_props(cv, g, warm, **(props_kw or {}))
    armsA_fn(cv)
    armsZ_fn(cv)
    if front_props:
        front_props(cv)
    cv.restore()


# Руки на столе (предплечья лежат на столешнице: цель — у края стола)
def rest_arm(side, who="a", dx=0.0, dy=0.0):
    """Предплечье лежит на столе, кисть перед корпусом."""
    x = XA if who == "a" else XZ
    s = SA if who == "a" else SZ
    tx = x + (-0.30 if side < 0 else 0.36) * s + dx
    ty = TY + 185 + (12 if side > 0 else 0) + dy
    inner = (who == "a" and side > 0) or (who == "z" and side < 0)
    bend = (1 if side > 0 else -1) if inner else (-1 if side > 0 else 1)
    return dict(target=(tx, ty), angle=(35 if side < 0 else 145), pose="relaxed", front=True, scale=0.42,
                side=(-1 if side < 0 else 1), bend=bend, fs2=0.8)


def s02(cv, t, g):
    """Два звонка одной эже. t от 0 до 5.6."""
    # Айдана: подносит телефон к уху (0–0.5), смотрит на Азамата; на L04 показывает экран
    up = ease_in_out(win(t, 0.0, 0.45))
    show = 0.0
    if t >= 3.45:
        return s02_insert(cv, t - 3.45, g)
    (ewA, eqA) = ear_pose(XA, YA, SA, -1)
    hold_a = (XA - 120, YA + 520)
    show_a = (XA + 210, YA + 330)
    if show > 0:
        tgt = (hold_a[0] + (show_a[0] - hold_a[0]) * show, ewA[1] + (show_a[1] - ewA[1]) * show) if show < 1 else show_a
        tgt = (ewA[0] + (show_a[0] - ewA[0]) * show, ewA[1] + (show_a[1] - ewA[1]) * show)
        qa = rect_quad(tgt[0] + 40, tgt[1] - 120 * show - 20 * (1 - show), 0.17 * SA + 0.18 * SA * show, 0.38 * SA + 0.36 * SA * show, -8 * (1 - show) + 10 * show)
        phA = dict(hand="l", quad=qa, back=show < 0.5, screen=call_screen("Айгүл эже", "Чалууда…", avatar="#7A3B62"), glare=0.5)
        armA_l = dict(target=tgt, angle=-90 + 30 * show, pose="cup", side=-1, front=True, bend=-1)
    else:
        tgt = (hold_a[0] + (ewA[0] - hold_a[0]) * up, hold_a[1] + (ewA[1] - hold_a[1]) * up)
        qa = rect_quad(tgt[0] - 0.06 * SA * (1 - up), tgt[1] - 0.28 * SA, 0.17 * SA, 0.38 * SA, -8)
        phA = dict(hand="l", quad=qa, back=True)
        armA_l = dict(target=tgt, angle=-95, pose="cup", side=-1, front=True, bend=-1)
    # Азамат: телефон у уха с начала; опускает после L04 (4.8–5.3)
    down = ease_in_out(win(t, 4.75, 5.3))
    (ewZ, eqZ) = ear_pose(XZ, YZ, SZ, 1)
    low_z = (XZ + 160, TY - 10)
    tz = (ewZ[0] + (low_z[0] - ewZ[0]) * down, ewZ[1] + (low_z[1] - ewZ[1]) * down)
    qz = rect_quad(tz[0] + 0.04 * SZ, tz[1] - 0.28 * SZ + 0.15 * SZ * down, 0.17 * SZ, 0.38 * SZ, 8 + 60 * down)
    phZ = dict(hand="r", quad=qz, back=True)
    armZ_r = dict(target=tz, angle=-85 + 70 * down, pose="cup", side=1, front=True, bend=1)

    fa = keyed_face(t, [
        (0.0, dict(yaw=0.35, gaze=(0.8, 0.0), brow_l=0.5, brow_r=0.7, lid=0.1)),
        (0.9, dict(yaw=0.45, gaze=(0.9, 0.0), brow_l=0.6, brow_r=0.8, furrow=0.1)),
        (2.0, dict(yaw=0.45, gaze=(0.9, 0.05), brow_l=0.7, brow_r=0.85, lid=0.05)),
        (3.6, dict(yaw=0.5, gaze=(0.9, -0.1), brow_l=0.2, brow_r=0.4, furrow=0.6, mouth_shift=0.2)),
        (4.9, dict(yaw=0.45, gaze=(0.8, 0.0), brow_l=0.5, brow_r=0.3, furrow=0.3, smile=0.35, mouth_shift=0.4)),
        (5.6, dict(yaw=0.42, gaze=(0.8, 0.0), brow_l=0.5, brow_r=0.3, smile=0.5, cheek=0.3)),
    ])
    fz = keyed_face(t, [
        (0.0, dict(yaw=-0.1, gaze=(-0.2, 0.2), brow_l=0.1, brow_r=0.1, lid=0.18)),
        (1.5, dict(yaw=-0.2, gaze=(-0.6, 0.1), brow_l=0.2, brow_r=0.3, lid=0.1)),
        (2.4, dict(yaw=-0.4, gaze=(-0.9, 0.0), brow_l=0.3, brow_r=0.2)),
        (3.9, dict(yaw=-0.45, gaze=(-0.9, -0.2), brow_l=0.9, brow_r=0.9, lid=0.0, mouth_open=0.25, mouth_wide=-0.6)),
        (4.9, dict(yaw=-0.4, gaze=(-0.8, 0.0), brow_l=0.6, brow_r=0.9, smile=0.45, cheek=0.4, mouth_shift=-0.3)),
        (5.6, dict(yaw=-0.35, gaze=(-0.8, 0.0), brow_l=0.4, brow_r=0.7, smile=0.6, cheek=0.5)),
    ])
    FA = face("aidana", g, fa, extra_blinks=(g - t + 3.5,))
    FZ = face("azamat", g, fz, extra_blinks=(g - t + 3.95,))
    cam = Cam(540, 930 - 15 * t, 1.12 + 0.02 * t)
    hideA = dict(target=(XA + 0.42 * SA, TY + 40), angle=95, pose="relaxed", behind=True, side=1, bend=-1, scale=0.42)
    hideZ = dict(target=(XZ - 0.42 * SZ, TY + 40), angle=85, pose="relaxed", behind=True, side=-1, bend=1, scale=0.42)
    master(cv, g, 0.0, FA, FZ,
           {"l": armA_l, "r": hideA},
           {"r": armZ_r, "l": hideZ},
           phoneA=phA, phoneZ=phZ, cam=cam, yawA=0.18, yawZ=-0.14)


# ------------------------------------------------------------------ S13 финал
def s13(cv, t, g):
    """Тот же ракурс теплее: ресторан снова звонит, «120», чай, звон пиал. t: 0–7.6."""
    warm = 1.0
    # телефон лежит на столе экраном вверх (громкая связь)
    def phone_table(c):
        q = [(470, 1555), (640, 1545), (668, 1690), (452, 1702)]
        phone(c, q, "aidana", speaker_screen("«Ак Сарай» ресторан", t=g), lw=2.6, glare=0.4)
        lv = level("L18", g - 70.75) + level("L19", g - 72.95) * 0.3
        radial(c, 560, 1620, 170, "#BFD0FF", 0.12 + 0.2 * lv, skia.BlendMode.kScreen)
    pour = ease_in_out(win(t, 4.6, 5.0)) * (1 - ease_in_out(win(t, 5.9, 6.2)))
    lift = ease_in_out(win(t, 4.2, 4.6)) * (1 - ease_in_out(win(t, 6.0, 6.35)))
    held = 4.2 <= t < 6.35
    clink = ease_in_out(win(t, 6.5, 6.95))
    # Азамат наливает: чайник в руке над пиалой Айданы
    tx, ty = 610 - 60 * lift, 1430 - 230 * lift
    fa = keyed_face(t, [
        (0.0, dict(yaw=0.1, pitch=0.15, gaze=(0.2, -0.7), brow_l=0.3, brow_r=0.3, smile=0.2)),
        (2.2, dict(yaw=0.05, pitch=0.2, gaze=(0.1, -0.8), brow_l=0.4, brow_r=0.4, smile=0.35)),
        (2.5, dict(yaw=0.0, pitch=0.18, gaze=(0.0, -0.8), brow_l=0.5, brow_r=0.5, smile=0.55, cheek=0.3)),
        (5.4, dict(yaw=0.35, pitch=0.0, gaze=(0.8, 0.0), brow_l=0.4, brow_r=0.5, smile=0.8, cheek=0.7, lid_low=0.3)),
        (7.6, dict(yaw=0.4, pitch=0.0, gaze=(0.85, 0.0), brow_l=0.35, brow_r=0.45, smile=0.9, cheek=0.8, lid_low=0.35)),
    ])
    fz = keyed_face(t, [
        (0.0, dict(yaw=-0.25, pitch=0.12, gaze=(-0.5, -0.6), brow_l=0.4, brow_r=0.4, smile=0.3)),
        (3.0, dict(yaw=-0.35, pitch=0.05, gaze=(-0.8, -0.2), brow_l=0.6, brow_r=0.6, smile=0.6, cheek=0.5)),
        (4.6, dict(yaw=-0.2, pitch=0.25, gaze=(-0.4, -0.8), brow_l=0.3, brow_r=0.3, smile=0.5, cheek=0.4)),
        (6.4, dict(yaw=-0.4, pitch=0.0, gaze=(-0.85, 0.0), brow_l=0.4, brow_r=0.5, smile=0.85, cheek=0.7, lid_low=0.3)),
        (7.6, dict(yaw=-0.42, pitch=0.0, gaze=(-0.85, 0.0), brow_l=0.4, brow_r=0.5, smile=0.9, cheek=0.8, lid_low=0.35)),
    ])
    FA = face("aidana", g, fa)
    FZ = face("azamat", g, fz)
    # руки: Айдана — у телефона, потом берёт пиалу; Азамат — чайник, потом пиала
    lean = ease_in_out(win(t, 2.0, 2.5)) * (1 - ease_in_out(win(t, 4.4, 4.8)))
    cup_a = (420 + 120 * clink, 1340 - 90 * clink)
    cup_z = (760 - 110 * clink, 1340 - 90 * clink)
    armsA = {"l": rest_arm(-1, "a"),
             "r": dict(target=(cup_a[0] + 10, cup_a[1] + 30) if t > 5.6 else (500 + 30 * lean, 1450 - 40 * lean), angle=-30 if t > 5.6 else 60,
                       pose="cup" if t > 5.6 else "relaxed", side=1, front=True)}
    armsZ = {"r": rest_arm(1, "z"),
             "l": (dict(target=(tx - 95, ty + 10), angle=-20, pose="grip", side=-1, front=True, bend=-1) if held else
                   dict(target=(cup_z[0] + 40, cup_z[1] + 30), angle=200, pose="cup", side=-1, front=True, bend=-1) if t > 5.6 else rest_arm(-1, "z"))}

    def front(c):
        # пиалы в руках (поверх стола)
        if t > 5.6:
            piala(c, cup_a[0], cup_a[1], 58, steam_t=g, warm=1.0)
            piala(c, cup_z[0], cup_z[1], 62, steam_t=g + 0.6, warm=1.0)
            if 6.9 <= t < 7.3:
                u = (t - 6.9) / 0.4
                for k in range(6):
                    a = k / 6 * 6.283
                    r0, r1 = 30 + 30 * u, 50 + 50 * u
                    cx, cy = (cup_a[0] + cup_z[0]) / 2, cup_a[1] - 40
                    ink_line(c, [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))], 5 * (1 - u) + 1, C(GOLD), 900 + k, alpha=1 - u)
        if held:
            ang = -38 * pour
            teapot(c, tx, ty, 82, spout_tilt=ang)
            if pour > 0.6:
                sx, sy = tx + 82 * 1.55, ty - 82 * 0.25
                ink_line(c, [(sx, sy), (sx + 6, sy + 50), (sx + 4, 1385)], 7, C("#B8742C"), 950, taper=(0, 0), alpha=0.9)
    props = dict(pialas=t < 5.6, notebook_lines=LIST_A, phone_on_table=phone_table, teapot_on=not held)
    cam = Cam(540, 1000 - 12 * t, 1.16 + 0.012 * t)
    master(cv, g, warm, FA, FZ, armsA, armsZ, cam=cam, props_kw=props, front_props=front, yawA=0.15, yawZ=-0.12)


def s02_insert(cv, t, g):
    """Вставка: два телефона с одним и тем же вызовом «Айгүл эже» лицом к лицу. t: 0–2.15."""
    from scenes.kitchen import table as tbl
    cv.clear(C("#2a2f5e"))
    cam = Cam(540, 1250, 1.9)

    def bg():
        cv.save()
        cam.apply(cv)
        cv.drawPicture(back_picture(0))
        lamp_glow(cv, 0.0)
        tbl(cv, 0.0, y=TY)
        cv.restore()
    blurred_layer(cv, 10, bg)
    pushA = ease_out(min(1, t / 0.35), 3)
    pushZ = ease_out(max(0, min(1, (t - 0.55) / 0.35)), 3)
    shake = 6 * math.sin(t * 40) * max(0, 1 - abs(t - 0.38) / 0.15) if t < 0.6 else 0
    qa = rect_quad(330 - 300 * (1 - pushA) + shake, 980, 380, 800, -6)
    qz = rect_quad(770 + 380 * (1 - pushZ), 1010, 380, 800, 7)
    from characters.body import hand
    wz = (800 + 380 * (1 - pushZ), 1470)
    hand(cv, wz, -95, 230, "grip", side=1, skin=Z.d.skin, skin_sh=Z.d.skin_sh, lw=3.2, only="back")
    phone(cv, qz, "azamat", call_screen("Айгүл эже", "Чалууда…", avatar="#7A3B62", color="#30425e"), lw=3.4, glare=0.5)
    hand(cv, wz, -95, 230, "grip", side=1, skin=Z.d.skin, skin_sh=Z.d.skin_sh, lw=3.2, only="front")
    wa = (300 - 300 * (1 - pushA) + shake, 1440)
    hand(cv, wa, -85, 230, "grip", side=-1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.2, only="back")
    phone(cv, qa, "aidana", call_screen("Айгүл эже", "Чалууда…", avatar="#7A3B62", color="#3a3550"), lw=3.4, glare=0.5)
    hand(cv, wa, -85, 230, "grip", side=-1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.2, only="front")
