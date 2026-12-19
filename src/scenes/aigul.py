"""Комната Айгүл эже: S06 (сообщение → касание печати S1), S08 (семья, ответ на 3 человека),
вставка-реакция. Другая комната: тёплая лампа, шырдак на стене, светлый диван."""
from __future__ import annotations

import math
from functools import lru_cache

import skia

from characters.body import hand
from characters.head import Face
from characters.rig import Person, phone_back
from engine.anim import Cam, K, back_out, clamp, ease_in_out, ease_out, spring_follow, win
from engine.ink import C, INK, blurred_layer, draw_text, ellipse, fill, font, hash01, hatch, ink_line, linear_fill, mix, outline_path, paint, path_from, radial, rrect
from props.props import phone, piala, rect_quad, screen_point
from scenes.acting import breathe, face, keyed_face
from scenes.common import CSS_H, CSS_W, caption, css_to_full, frame, fullscreen, ink_circle, screen_img, seq, tap_ring

G = Person("aigul")
HUS = Person("husband")
DAU = Person("daughter")

WALL = "#2E5D63"
FELT_R = "#B23A3A"
FELT_C = "#F1E4CF"


def _rec(fn, w=1080, h=1920):
    rec = skia.PictureRecorder()
    cv = rec.beginRecording(skia.Rect.MakeWH(w, h))
    fn(cv)
    return rec.finishRecordingAsPicture()


def shyrdak(cv, x, y, w, h, seed=5):
    """Шырдак: войлочный ковёр с мотивом «кочкор мүйүз» (рога барана)."""
    base = rrect(x, y, w, h, 16)
    fill(cv, base, FELT_R)
    inner = rrect(x + 30, y + 30, w - 60, h - 60, 10)
    fill(cv, inner, FELT_C)
    cv.save()
    cv.clipPath(inner, skia.ClipOp.kIntersect, True)
    cells_x, cells_y = 3, 4
    cw, ch = (w - 60) / cells_x, (h - 60) / cells_y
    for i in range(cells_x):
        for j in range(cells_y):
            cx, cy = x + 30 + cw * (i + 0.5), y + 30 + ch * (j + 0.5)
            col = FELT_R if (i + j) % 2 == 0 else "#2F4E8E"
            # рога: две спирали из центра
            for s in (-1, 1):
                pts = []
                for k in range(26):
                    a = k / 25 * 4.2
                    r = (1 - k / 30) * cw * 0.32
                    pts.append((cx + s * (cw * 0.06 + r * math.sin(a)), cy - ch * 0.1 + r * -math.cos(a) * 0.9))
                ink_line(cv, pts, cw * 0.09, C(col), seed + i * 7 + j * 3 + s, taper=(0.1, 0.4), wobble=0.12)
            ink_line(cv, [(cx, cy - ch * 0.05), (cx, cy + ch * 0.35)], cw * 0.09, C(col), seed + 90 + i + j, taper=(0, 0.3), wobble=0.1)
    cv.restore()
    # кайма-зигзаг
    for k in range(int((w - 40) // 40)):
        zx = x + 20 + k * 40
        for yy in (y + 15, y + h - 15):
            ink_line(cv, [(zx, yy - 6), (zx + 20, yy + 6), (zx + 40, yy - 6)], 4, C(FELT_C), seed + 200 + k, taper=(0, 0), wobble=0.1)
    outline_path(cv, inner, 2.4, INK, seed + 1)
    outline_path(cv, base, 3, INK, seed + 2)


@lru_cache(maxsize=2)
def room_picture(variant=0):
    def draw(cv):
        cv.clear(C(WALL))
        for i in range(0, 1080, 48):  # фактура стены
            ink_line(cv, [(i, 0), (i - 4, 1350)], 1.2, C("#1d3f44"), 700 + i, alpha=0.4, taper=(0, 0))
        shyrdak(cv, 170, 230, 740, 640)
        # торшер справа
        ink_line(cv, [(960, 520), (965, 1500)], 6, INK, 31, taper=(0, 0))
        shade = path_from([(890, 520), (1030, 520), (1070, 650), (850, 650)], True, False)
        fill(cv, shade, "#E8B65A")
        outline_path(cv, shade, 3, INK, 32)
        # полка с фото семьи слева
        board = skia.Path().addRect(skia.Rect.MakeXYWH(10, 760, 150, 16))
        fill(cv, board, "#8B5A33")
        outline_path(cv, board, 2.4, INK, 33)
        for k, (fx, fw) in enumerate(((22, 60), (90, 56))):
            fr = rrect(fx, 760 - 80, fw, 78, 4)
            fill(cv, fr, "#D9A94E")
            fill(cv, rrect(fx + 8, 760 - 72, fw - 16, 62, 2), "#9FB8C8")
            cv.drawCircle(fx + fw / 2, 760 - 46, 12, paint("#5B3A2E"))
            outline_path(cv, fr, 2.2, INK, 34 + k)
        # пол
        floor = skia.Path().addRect(skia.Rect.MakeXYWH(0, 1350, 1080, 600))
        linear_fill(cv, floor, (0, 1350), (0, 1920), "#7A4A2E", "#5A3420")
        ink_line(cv, [(0, 1350), (1080, 1350)], 3, INK, 36, taper=(0, 0))
        # диван
        back = rrect(40, 900, 1000, 360, 60)
        fill(cv, back, "#E9DCC4")
        hatch(cv, back, angle=80, gap=14, width=1.1, a=0.18, seed=37)
        outline_path(cv, back, 3.2, INK, 38)
        seat = rrect(20, 1180, 1040, 200, 40)
        fill(cv, seat, "#DDCDB0")
        outline_path(cv, seat, 3.2, INK, 39)
        for s, cx in ((-1, 40), (1, 1040)):
            arm = rrect(cx - 70, 1060, 140, 330, 50)
            fill(cv, arm, "#E3D4B8")
            outline_path(cv, arm, 3.2, INK, 40 + s)
        # подушки
        for k, (cx, col) in enumerate(((180, "#C65D54"), (900, "#D9A94E"))):
            cu = path_from([(cx - 100, 1000), (cx + 100, 990), (cx + 110, 1190), (cx - 105, 1195)], True, True)
            fill(cv, cu, col)
            outline_path(cv, cu, 3, INK, 44 + k)
            for m in range(3):
                ink_line(cv, [(cx - 60 + m * 60, 1040), (cx - 50 + m * 60, 1150)], 2, INK, 47 + m + k * 3, alpha=0.35)
        sh = skia.GradientShader.MakeRadial((640, 780), 1150, [C("#000000", 0), C("#0a1418", 0.55)], [0.45, 1.0])
        cv.drawRect(skia.Rect.MakeWH(1080, 1920), skia.Paint(Shader=sh))
    return _rec(draw)


def room(cv, g, cam=None, blur=0.0, lamp=1.0):
    def bg():
        cv.save()
        if cam:
            cam.apply(cv)
        cv.drawPicture(room_picture(0))
        radial(cv, 960, 600, 900, "#F3B565", 0.40 * lamp, skia.BlendMode.kScreen)
        radial(cv, 960, 590, 260, "#FFE8B8", 0.5 * lamp, skia.BlendMode.kScreen)
        cv.restore()
    if blur > 0:
        blurred_layer(cv, blur, bg)
    else:
        bg()


def lap(cv, x, y_hip, w, color="#3B3150", skin="#E3AE8C", knees_y=None):
    """Колени и голени сидящего человека (вид спереди)."""
    ky = knees_y or y_hip + 120
    th = path_from([(x - w * 0.5, y_hip), (x + w * 0.5, y_hip), (x + w * 0.56, ky + 30), (x - w * 0.56, ky + 30)], True, True)
    fill(cv, th, color)
    outline_path(cv, th, 3, INK, 81)
    for s_ in (-1, 1):
        lx = x + s_ * w * 0.25
        shin = path_from([(lx - w * 0.17, ky + 20), (lx + w * 0.17, ky + 20), (lx + w * 0.12, ky + 260), (lx - w * 0.12, ky + 260)], True, False)
        fill(cv, shin, color)
        outline_path(cv, shin, 3, INK, 82 + s_)
        sl = ellipse(lx + s_ * 8, ky + 278, w * 0.17, 26)
        fill(cv, sl, "#C65D54")
        outline_path(cv, sl, 3, INK, 85 + s_)
    knee = ellipse(x, ky + 26, w * 0.56, 34)
    fill(cv, knee, mix(color, "#ffffff", 0.08))
    outline_path(cv, knee, 3, INK, 88)


def side_table(cv, x=880, y=1330, buzz=0.0, glow=0.0, phone_on=True, g=0.0):
    top = ellipse(x, y, 170, 40)
    ink_line(cv, [(x, y + 20), (x, y + 330)], 14, INK, 60, taper=(0, 0))
    fill(cv, top, "#8B5A33")
    outline_path(cv, top, 3, INK, 61)
    piala(cv, x + 70, y - 20, 46, steam_t=g)
    if phone_on:
        q = [(x - 140 + buzz, y - 22), (x - 20 + buzz, y - 30), (x - 5 + buzz, y + 6), (x - 135 + buzz, y + 14)]
        phone(cv, q, "aigul", None, lw=2.4)
        if glow > 0:
            radial(cv, x - 75, y - 10, 200, "#CFE0FF", 0.35 * glow, skia.BlendMode.kScreen)


# ------------------------------------------------------------------ вставка: реакция
def aigul_insert(cv, t, g, mood="moved"):
    """Крупно лицо эже в свете экрана: тёплая улыбка, рука к груди."""
    room(cv, g, Cam(560, 900, 1.9), blur=10)
    fb = keyed_face(t, [
        (0.0, dict(yaw=0.15, pitch=0.18, gaze=(0.2, -0.8), brow_l=0.5, brow_r=0.6, smile=0.4, cheek=0.4)),
        (0.6, dict(yaw=0.1, pitch=0.14, gaze=(0.1, -0.7), brow_l=0.7, brow_r=0.8, smile=0.85, cheek=0.8, lid_low=0.35)),
        (1.2, dict(yaw=0.08, pitch=0.12, gaze=(0.1, -0.7), brow_l=0.7, brow_r=0.8, smile=0.95, cheek=0.9, lid_low=0.4)),
    ])
    s = 760
    G.draw(cv, 540, 820 + breathe(g, "aigul", 3), s, face("aigul", g, fb, extra_blinks=(g - t + 0.45,)), t=g, yaw=0.05, lw_scale=0.6, torso_h=1.4)
    radial(cv, 540, 1500, 900, "#DDE7FF", 0.15, skia.BlendMode.kScreen)


# ------------------------------------------------------------------ S06
def s06(cv, t, g):
    """Сообщение приходит, эже открывает личное приглашение и касается печати. t: 0–6.8"""
    if t < 1.6:
        cam = Cam(560, 1050 - 20 * t, 1.08 + 0.03 * t)
        room(cv, g, cam)
        cv.save()
        cam.apply(cv)
        pick = ease_in_out(win(t, 0.55, 1.2))
        buzz = 5 * math.sin(t * 80) if 0.15 < t < 0.55 else 0
        fb = keyed_face(t, [
            (0.0, dict(yaw=-0.1, pitch=0.18, gaze=(-0.2, -0.6), brow_l=0.2, brow_r=0.2, smile=0.25, lid=0.2)),
            (0.45, dict(yaw=0.35, pitch=0.12, gaze=(0.9, -0.3), brow_l=0.6, brow_r=0.7, smile=0.2)),
            (1.3, dict(yaw=0.15, pitch=0.25, gaze=(0.3, -0.8), brow_l=0.5, brow_r=0.6, smile=0.35)),
            (1.6, dict(yaw=0.12, pitch=0.25, gaze=(0.25, -0.85), brow_l=0.55, brow_r=0.65, smile=0.4)),
        ])
        # телефон: со столика в руку
        p0 = (880 - 75, 1320)
        p1 = (650, 1210)
        px, py = p0[0] + (p1[0] - p0[0]) * pick, p0[1] + (p1[1] - p0[1]) * pick - 60 * math.sin(pick * math.pi)
        q = rect_quad(px, py - 90 * pick, 120 + 40 * pick, 70 + 180 * pick, -80 * (1 - pick) + 6 * pick)
        side_table(cv, buzz=buzz, glow=1.0 if t > 0.15 else 0.0, phone_on=pick <= 0.02, g=g)
        tgt = (px + 0, py + 70) if pick > 0.02 else (720, 1260)
        tgt = (px + 0, py + 70) if pick > 0.02 else (580, 1310)
        G.draw(cv, 470, 840 + breathe(g, "aigul", 3), 330, face("aigul", g, fb), t=g, yaw=0.15, torso_h=1.25,
               under=lambda c: lap(c, 480, 1235, 400, skin=G.d.skin),
               arms={"l": dict(target=(400, 1310), angle=10, pose="relaxed", side=-1, scale=0.42, bend=1, fs1=0.85, fs2=0.55),
                     "r": dict(target=tgt, angle=-90 if pick > 0.02 else 170, pose="grip" if pick > 0.02 else "relaxed", side=1, scale=0.42, bend=-1, fs1=0.85, fs2=0.55 + 0.45 * pick)},
               phone_cfg=dict(hand="r", quad=q, back=True) if pick > 0.02 else None)
        cv.restore()
        return
    tt = t - 1.6
    # крупно: телефон в руке, настоящее приглашение S1 с её именем
    segs = [(0.0, 1.0, 30, 62), (1.0, 4.1, 64, 138), (4.1, 99, 138, None)]
    idx = seq(tt, segs)
    push = ease_in_out(win(tt, 1.25, 2.0))
    if tt >= 4.1:
        return aigul_insert(cv, tt - 4.1, g, mood="moved")
    room(cv, g, Cam(600, 1100, 2.0), blur=11)
    if push < 1:
        cv.save()
        k = 1 + 1.25 * push
        cv.translate(540, 960)
        cv.scale(k, k)
        cv.translate(-540, -960)
        q = rect_quad(540, 960, 600, 1300, -3 * (1 - push))
        wr = screen_point(q, 330, 900)
        hand(cv, (wr[0] + 70, wr[1] + 90), -95, 300, "grip", side=1, skin=G.d.skin, skin_sh=G.d.skin_sh, lw=3.4, only="back")
        phone(cv, q, "aigul", screen_img("s1", idx), lw=3.6, glare=0.25)
        hand(cv, (wr[0] + 70, wr[1] + 90), -95, 300, "grip", side=1, skin=G.d.skin, skin_sh=G.d.skin_sh, lw=3.4, only="front")
        # указательный другой руки к печати
        seal = screen_point(q, 195, 463)
        reach = ease_in_out(win(tt, 0.45, 0.95)) * (1 - ease_in_out(win(tt, 1.1, 1.5)))
        from characters.body import hand_tip
        wr2 = (seal[0] + 120 + 160 * (1 - reach), seal[1] + 330 + 250 * (1 - reach))
        if reach > 0.01:
            tip = hand_tip(wr2, -112, 300, "point", 1)
            d = (seal[0] - tip[0], seal[1] - tip[1])
            hand(cv, (wr2[0] + d[0] * reach, wr2[1] + d[1] * reach), -112, 300, "point", side=1, skin=G.d.skin, skin_sh=G.d.skin_sh, lw=3.4)
        tap_ring(cv, seal[0], seal[1], tt, 1.0, "#FFFFFF")
        cv.restore()
        caption(cv, "Sakinah.day", 540, 150, tt, -0.4, 1.1, size=92)
    else:
        rect = fullscreen(cv, "s1", idx, zoom=1.0)


# ------------------------------------------------------------------ S08
def family_wide(cv, t, g):
    """Эже на диване; муж и дочь подходят: «Үчөөбүз тең барабыз, ээ?» t: 0–2.2"""
    cam = Cam(540, 1000, 1.0 + 0.02 * t)
    room(cv, g, cam)
    cv.save()
    cam.apply(cv)
    enter = ease_out(win(t, 0.0, 0.7), 3)
    nod = math.sin(win(t, 1.55, 2.1) * math.pi * 2) * 0.12
    fh = keyed_face(t, [(0.0, dict(yaw=0.3, pitch=0.2, gaze=(0.4, -0.7), brow_l=0.3, brow_r=0.3, smile=0.3)),
                        (1.4, dict(yaw=0.25, pitch=0.25, gaze=(0.3, -0.8), brow_l=0.5, brow_r=0.5, smile=0.6, cheek=0.5)),
                        (2.2, dict(yaw=0.25, pitch=0.25, gaze=(0.3, -0.8), brow_l=0.5, brow_r=0.5, smile=0.8, cheek=0.7))])
    fh["pitch"] = fh.get("pitch", 0) + nod
    fd = keyed_face(t, [(0.0, dict(yaw=-0.3, pitch=0.2, gaze=(-0.5, -0.7), brow_l=0.4, brow_r=0.5, smile=0.4)),
                        (1.5, dict(yaw=-0.35, pitch=0.22, gaze=(-0.5, -0.7), brow_l=0.7, brow_r=0.8, smile=0.8, cheek=0.6)),
                        (2.2, dict(yaw=-0.35, pitch=0.22, gaze=(-0.5, -0.7), brow_l=0.7, brow_r=0.8, smile=0.9, cheek=0.7))])
    fd["pitch"] = fd.get("pitch", 0) - nod
    fg = keyed_face(t, [(0.0, dict(yaw=0.0, pitch=0.25, gaze=(0.0, -0.8), brow_l=0.4, brow_r=0.4, smile=0.4)),
                        (0.6, dict(yaw=-0.25, pitch=-0.15, gaze=(-0.6, 0.6), brow_l=0.7, brow_r=0.8, smile=0.6, cheek=0.5)),
                        (1.5, dict(yaw=0.25, pitch=-0.15, gaze=(0.6, 0.6), brow_l=0.7, brow_r=0.8, smile=0.7, cheek=0.6)),
                        (2.2, dict(yaw=0.1, pitch=0.0, gaze=(0.2, 0.3), brow_l=0.6, brow_r=0.6, smile=0.85, cheek=0.8, lid_low=0.3))])
    # муж — слева за диваном, дочь — справа, опирается на спинку
    HUS.draw(cv, 250 - 200 * (1 - enter), 620 + breathe(g, "husband", 3), 300, face("husband", g, fh), t=g, yaw=0.15, torso_h=1.6)
    DAU.draw(cv, 820 + 200 * (1 - enter), 690 + breathe(g, "daughter", 3), 290, face("daughter", g, fd), t=g, yaw=-0.15, torso_h=1.5,
             arms={"l": dict(target=(700 + 200 * (1 - enter), 950), angle=170, pose="relaxed", side=-1, scale=0.42, bend=1),
                   "r": dict(target=(860 + 200 * (1 - enter), 960), angle=190, pose="relaxed", side=1, scale=0.42, bend=-1)})
    # спинка дивана перекрывает их тела
    back = rrect(40, 900, 1000, 360, 60)
    fill(cv, back, "#E9DCC4")
    hatch(cv, back, angle=80, gap=14, width=1.1, a=0.18, seed=37)
    outline_path(cv, back, 3.2, INK, 38)
    for k, (cx, col) in enumerate(((180, "#C65D54"), (900, "#D9A94E"))):
        cu = path_from([(cx - 100, 1000), (cx + 100, 990), (cx + 110, 1190), (cx - 105, 1195)], True, True)
        fill(cv, cu, col)
        outline_path(cv, cu, 3, INK, 44 + k)
    q = rect_quad(600, 1235, 150, 300, 8)
    G.draw(cv, 520, 870 + breathe(g, "aigul", 3), 330, face("aigul", g, fg), t=g, yaw=0.0, torso_h=1.25,
           under=lambda c: lap(c, 525, 1265, 400, skin=G.d.skin),
           arms={"l": dict(target=(440, 1335), angle=10, pose="relaxed", side=-1, scale=0.42, bend=1, fs1=0.85, fs2=0.55),
                 "r": dict(target=(610, 1330), angle=-90, pose="grip", side=1, scale=0.42, bend=-1, fs1=0.85, fs2=0.6)},
           phone_cfg=dict(hand="r", quad=q, back=True))
    side_table(cv, phone_on=False, g=g)
    cv.restore()


def s08(cv, t, g):
    """Семья → ответ: «Ооба, келем», 3 человека, пожелание, «Жөнөтүү», подтверждение. t: 0–10.9"""
    if t < 2.2:
        return family_wide(cv, t, g)
    tt = t - 2.2
    segs = [(0.0, 1.8, 577, 640), (1.8, 4.3, 640, 700), (4.3, 5.9, 727, 765), (5.9, 7.8, 765, 812), (7.8, 99, 812, 870)]
    idx = seq(tt, segs)
    mk = {k: v for k, v in __import__("scenes.common", fromlist=["marks"]).marks("s1").items()}

    def t_of(f):  # момент кадра f в локальном времени tt
        for (a, b, f0, f1) in segs:
            if f1 is not None and f0 <= f <= f1:
                return a + (b - a) * (f - f0) / max(1, f1 - f0)
        return None
    if tt < 1.8:
        # через плечо: телефон в руке эже, головы мужа и дочери заглядывают сверху
        room(cv, g, Cam(560, 900, 1.8), blur=10)
        q = rect_quad(560, 1130, 560, 1210, -2)
        fh = dict(yaw=0.3, pitch=0.35, gaze=(0.3, -0.9), brow_l=0.5, brow_r=0.5, smile=0.6, cheek=0.5)
        fd = dict(yaw=-0.35, pitch=0.35, gaze=(-0.3, -0.9), brow_l=0.6, brow_r=0.7, smile=0.75, cheek=0.6)
        HUS.draw(cv, 170, 300, 420, face("husband", g, fh), t=g, yaw=0.3, lw_scale=0.75, torso_h=1.6)
        DAU.draw(cv, 910, 330, 400, face("daughter", g, fd), t=g, yaw=-0.3, lw_scale=0.75, torso_h=1.6)
        wr = screen_point(q, 330, 900)
        hand(cv, (wr[0] + 60, wr[1] + 90), -95, 280, "grip", side=1, skin=G.d.skin, skin_sh=G.d.skin_sh, lw=3.4, only="back")
        phone(cv, q, "aigul", screen_img("s1", idx), lw=3.6, glare=0.2)
        hand(cv, (wr[0] + 60, wr[1] + 90), -95, 280, "grip", side=1, skin=G.d.skin, skin_sh=G.d.skin_sh, lw=3.4, only="front")
        yes = mk["tap_yes"]
        p = screen_point(q, yes["x"], yes["y"])
        ty = t_of(yes["f"])
        _finger(cv, p, tt, ty)
        tap_ring(cv, p[0], p[1], tt, ty, "#AC7482")
        return
    # во весь кадр
    from scenes.product import backdrop, thumb
    backdrop(cv, tt, col="#2A2A4E", glow="#D8A5AE")
    zf = 1.0
    focus = (195, 422)
    if tt > 7.8:  # наезд на «3» в подтверждении (переход к трём стульям)
        zf = 1.0 + 1.6 * ease_in_out(win(tt, 8.0, 8.7))
        focus = (178, 405)
    rect = fullscreen(cv, "s1", idx, zoom=zf, focus=focus)
    for key in ("plus_1", "plus_2", "tap_note", "tap_submit"):
        m = mk[key]
        tk = t_of(m["f"])
        if tk is None:
            continue
        p = css_to_full((m["x"] + (m["w"] * 0.0), m["y"]), rect, zf, focus)
        if tk - 0.45 <= tt <= tk + 0.3:
            u = ease_out(clamp((tt - (tk - 0.45)) / 0.45))
            thumb(cv, p[0], p[1] + 160 * (1 - u), G.d.skin, G.d.skin_sh)
        tap_ring(cv, p[0], p[1], tt, tk, "#AC7482")


def _finger(cv, p, t, t_tap):
    if t_tap is None or not (t_tap - 0.5 <= t <= t_tap + 0.35):
        return
    from scenes.product import thumb
    u = ease_out(clamp((t - (t_tap - 0.5)) / 0.5))
    thumb(cv, p[0], p[1] + 200 * (1 - u), G.d.skin, G.d.skin_sh)
