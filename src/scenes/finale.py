"""S14 — три места в зале; S15 — призыв к действию."""
from __future__ import annotations

import math

import skia

from characters.head import Face
from engine.anim import back_out, clamp, ease_in_out, ease_out, win
from engine.ink import C, INK, draw_text, ellipse, fill, font, hash01, ink_line, linear_fill, mix, outline_path, paint, path_from, radial, rrect
from props.props import chiavari
from scenes.acting import face, keyed_face
from scenes.common import caption, pill
from scenes.kitchen_shots import A, Z

GOLD = "#F3B565"


def petals(cv, t, n=26, seed=3, col="#D8A5AE"):
    for i in range(n):
        x = (hash01(i, seed) * 1180 - 50) + 40 * math.sin(t * 1.3 + i)
        y = ((hash01(i, seed + 1) * 2100 + t * (90 + 60 * hash01(i, 9))) % 2100) - 100
        r = 10 + 8 * hash01(i, 4)
        p = ellipse(x, y, r, r * 0.55, (t * 80 + i * 40) % 360)
        fill(cv, p, mix(col, "#FAF6EF", hash01(i, 5) * 0.5), 0.9)


def s14(cv, t, g):
    """Праздничный зал: три места семьи эже. t: 0–2.2"""
    cv.clear(C("#4A2B4E"))
    radial(cv, 540, 700, 1300, GOLD, 0.6, skia.BlendMode.kScreen)
    for i in range(18):
        bx = hash01(i, 13) * 1200 - 60 - 40 * t
        by = 150 + hash01(i, 15) * 650
        radial(cv, bx, by, 40 + hash01(i, 16) * 70, "#FFE2A8", 0.4, skia.BlendMode.kScreen)
    z = 1.0 + 0.06 * ease_in_out(t / 2.2)
    cv.save()
    cv.translate(540, 1100)
    cv.scale(z, z)
    cv.translate(-540, -1100)
    for i in range(3):
        cx = 230 + i * 310
        chiavari(cv, cx, 1300, 560, lit=0.8, lw=3.4, seed=120 + i)
    cloth = path_from([(-60, 1310), (1140, 1310), (1140, 1990), (-60, 1990)], True, False)
    linear_fill(cv, cloth, (0, 1310), (0, 1920), "#FBF5EA", "#E6D6B8")
    ink_line(cv, [(-40, 1310), (1120, 1310)], 3.4, INK, 3, taper=(0, 0))
    # сервировка и карточки
    for i in range(3):
        cx = 230 + i * 310
        plate = ellipse(cx, 1560, 120, 40)
        fill(cv, plate, "#FFFFFF")
        outline_path(cv, plate, 3, INK, 140 + i)
        fill(cv, ellipse(cx, 1560, 80, 25), "#F4EEE4")
        card = path_from([(cx - 100, 1400), (cx + 100, 1400), (cx + 112, 1490), (cx - 112, 1490)], True, False)
        fill(cv, card, "#FFFDF8")
        outline_path(cv, card, 3, INK, 150 + i)
    draw_text(cv, "Айгүл эже", 230, 1458, font("SemiBold", 32), color="#AC7482", stroke_w=0, shadow=False)
    for i in (1, 2):
        cx = 230 + i * 310
        hp = skia.Path()
        hx, hy = cx, 1444
        hp.moveTo(hx, hy + 14)
        hp.cubicTo(hx - 24, hy - 2, hx - 13, hy - 24, hx, hy - 10)
        hp.cubicTo(hx + 13, hy - 24, hx + 24, hy - 2, hx, hy + 14)
        fill(cv, hp, "#D8A5AE")
    cv.restore()
    petals(cv, g)


def seal(cv, x, y, r, t_in, t, col="#D8A5AE"):
    """Рисованная восковая печать с розой (мотив S1)."""
    if t < t_in:
        return
    u = clamp((t - t_in) / 0.35)
    sc = 1.6 - 0.6 * ease_out(u, 3)
    a = clamp(u * 3)
    cv.save()
    cv.translate(x, y)
    cv.scale(sc, sc)
    pts = []
    for i in range(36):
        ang = i / 36 * 6.283
        rr = r * (1 + 0.06 * math.sin(i * 2.7) + 0.04 * hash01(i, 3))
        pts.append((rr * math.cos(ang), rr * math.sin(ang)))
    blob = path_from(pts, True, True)
    sh = skia.Path(blob)
    sh.offset(6, 10)
    fill(cv, sh, "#14102a", 0.3 * a)
    fill(cv, blob, col, a)
    fill(cv, ellipse(0, 0, r * 0.72, r * 0.72), mix(col, "#AC7482", 0.35), a)
    fill(cv, ellipse(0, 0, r * 0.62, r * 0.62), col, a)
    # роза: спираль лепестков и два листа
    sp = []
    for k in range(60):
        ang = k / 59 * 2.6 * 6.283
        rr = r * 0.04 + r * 0.30 * k / 59
        sp.append((rr * math.cos(ang), -r * 0.08 + rr * 0.85 * math.sin(ang)))
    ink_line(cv, sp, r * 0.055, C("#AC7482"), 300, taper=(0.3, 0.2), alpha=a)
    for s in (-1, 1):
        leaf = ellipse(s * r * 0.34, r * 0.34, r * 0.16, r * 0.07, s * 35)
        fill(cv, leaf, "#AC7482", a)
    outline_path(cv, blob, 4, INK, 320, alpha=a)
    cv.restore()


def s15(cv, t, g):
    """CTA: «Директке «ТОЙ» деп жазыңыз. Үлгүсүн көрсөтөбүз.» + @sakinah.day. t: 0–7.1"""
    cv.clear(C("#213D78"))
    radial(cv, 540, 820, 1200, GOLD, 0.35, skia.BlendMode.kScreen)
    radial(cv, 540, 1900, 900, "#C65D54", 0.3, skia.BlendMode.kScreen)
    # мелкий узор
    for i in range(0, 1080, 90):
        for j in range(0, 1920, 90):
            fill(cv, path_from([(i + 45, j + 35), (i + 53, j + 45), (i + 45, j + 55), (i + 37, j + 45)], True, False), "#2E4C8E", 0.6)
    petals(cv, g, n=14, seed=8)
    seal(cv, 540, 330, 120, 0.05, t)
    a = clamp((t - 0.25) / 0.3)
    draw_text(cv, "Sakinah.day", 540, 590, font("Black", 104), color="#FAF6EF", stroke_w=0, shadow=True, a=a)
    caption(cv, "Директке «ТОЙ» деп жазыңыз.", 540, 860, t, 0.45, None, size=88, maxw=960)
    caption(cv, "Үлгүсүн көрсөтөбүз.", 540, 1110, t, 1.9, None, size=80, maxw=960, color="#FAF6EF")
    pill(cv, "@sakinah.day", 540, 1300, t, 2.6, None, size=60, bg="#FAF6EF", fg="#213D78")
    # пара внизу машет
    wave = math.sin(t * 7) * 0.08
    fa = dict(yaw=0.25, pitch=0.0, gaze=(0.3, 0.0), brow_l=0.5, brow_r=0.6, smile=0.9, cheek=0.8, lid_low=0.3, roll=4 + 3 * wave)
    fz = dict(yaw=-0.25, pitch=0.0, gaze=(-0.3, 0.0), brow_l=0.5, brow_r=0.6, smile=0.85, cheek=0.7, lid_low=0.3, roll=-4 - 3 * wave)
    rise = ease_out(win(t, 0.6, 1.2), 3)
    yb = 1720 + 300 * (1 - rise)
    Z.draw(cv, 700, yb, 260, face("azamat", g, fz), t=g, yaw=-0.15, torso_h=1.3)
    A.draw(cv, 390, yb + 10, 250, face("aidana", g, fa), t=g, yaw=0.15, torso_h=1.3,
           arms={"l": dict(target=(240, yb - 30 + 20 * math.sin(t * 7)), angle=-95 + 15 * math.sin(t * 7), pose="flat", side=-1, scale=0.42, bend=-1)})
