"""Крупные планы кухни: S03 (сообщение эже), S04 (списки сверху), S05 (круг → печать → ссылка),
S09 (три спинки стульев → кухня, «Жаңыртуу»)."""
from __future__ import annotations

import math

import skia

from characters.body import hand
from characters.head import Face
from engine.anim import Cam, K, back_out, clamp, ease_in_out, ease_out, spring_follow, win
from engine.ink import C, INK, blurred_layer, draw_text, ellipse, fill, font, hash01, ink_line, linear_fill, mix, outline_path, paint, path_from, radial, rrect
from engine.lipsync import level
from props.props import chair_back, chat_screen, chiavari, notebook, pencil, phone, rect_quad
from scenes.acting import breathe, face, keyed_face
from scenes.common import CSS_H, CSS_W, caption, chat_bubble, frame, ink_circle, screen_img, tap_ring
from scenes.kitchen import GOLD, back_picture, kurak_runner, lamp_glow, table
from scenes.kitchen_shots import A, TY, Z

MSG = "Үй-бүлөбүз менен барабыз ❤️"


def blur_kitchen(cv, cam, warm=0.0, sigma=9, with_table=True):
    def bg():
        cv.save()
        cam.apply(cv)
        cv.drawPicture(back_picture(int(round(warm * 10))))
        lamp_glow(cv, warm)
        if with_table:
            table(cv, warm, y=TY)
        cv.restore()
    blurred_layer(cv, sigma, bg)


# ------------------------------------------------------------------ S03
def s03(cv, t, g):
    """Через плечо: на телефоне Айданы сообщение эже. Азамат наклоняется: «Алар канча киши болот экен?»"""
    cam = Cam(560, 900, 1.7)
    blur_kitchen(cv, cam)
    z = 1.0 + 0.04 * ease_in_out(t / 3.75)
    cv.save()
    cv.translate(540, 1100)
    cv.scale(z, z)
    cv.translate(-540, -1100)
    lean = ease_in_out(win(t, 0.15, 0.7))
    # Азамат справа, наклоняется к экрану
    fz = keyed_face(t, [
        (0.0, dict(yaw=-0.5, pitch=0.2, gaze=(-0.7, -0.6), brow_l=0.2, brow_r=0.3)),
        (0.7, dict(yaw=-0.6, pitch=0.28, gaze=(-0.8, -0.8), brow_l=0.4, brow_r=0.5, furrow=0.2)),
        (2.4, dict(yaw=-0.5, pitch=0.18, gaze=(-0.9, -0.3), brow_l=0.7, brow_r=0.9, furrow=0.35)),
        (3.75, dict(yaw=-0.55, pitch=0.12, gaze=(-1.0, -0.1), brow_l=0.8, brow_r=1.0, furrow=0.3)),
    ])
    Z.draw(cv, 830 - 60 * lean, 560 + 30 * lean + breathe(g, "azamat", 3), 520, face("azamat", g, fz), t=g, yaw=-0.3,
           lw_scale=0.7, head_dx=-10 * lean, torso_h=1.6)
    # Айдана слева, смотрит в телефон, потом на Азамата
    fa = keyed_face(t, [
        (0.0, dict(yaw=0.4, pitch=0.22, gaze=(0.5, -0.8), brow_l=0.3, brow_r=0.4, smile=0.15)),
        (1.0, dict(yaw=0.4, pitch=0.25, gaze=(0.5, -0.85), brow_l=0.35, brow_r=0.45, smile=0.25)),
        (2.6, dict(yaw=0.5, pitch=0.12, gaze=(0.9, -0.2), brow_l=0.5, brow_r=0.6, smile=0.05, furrow=0.25)),
        (3.75, dict(yaw=0.52, pitch=0.1, gaze=(0.95, -0.1), brow_l=0.4, brow_r=0.7, furrow=0.4, mouth_shift=0.3)),
    ])
    buzz = 5 * math.sin(t * 70) * max(0, 1 - abs(t - 0.3) / 0.15) if t < 0.5 else 0.0
    q = rect_quad(560 + buzz, 1360, 400, 830, -4, persp=0.03)
    scr = chat_screen("Айгүл эже", [("Айгүл эже", "Саламатсыңарбы, балдар!", -1.0), ("Айгүл эже", MSG, 0.25)], t=t, header="#2E5F5C",
                      highlight=1 if t > 1.6 else None)

    A.draw(cv, 250, 600 + breathe(g, "aidana", 3), 500, face("aidana", g, fa), t=g, yaw=0.3, lw_scale=0.7, torso_h=1.6,
           arms={"r": dict(target=(470, 1760), angle=-80, pose="grip", side=1, scale=0.46)},
           phone_cfg=dict(hand="r", quad=q, screen=scr, back=False, glare=0.5))
    radial(cv, 560, 1200, 700, "#CFE0FF", 0.10, skia.BlendMode.kScreen)
    cv.restore()
    chat_bubble(cv, MSG, 560, 1050, t, 0.45, None, size=52)


# ------------------------------------------------------------------ сверху: стол
def piala_top(cv, x, y, r, warm=0.0, steam=None):
    p = ellipse(x, y, r, r)
    fill(cv, p, "#F7F1E8")
    outline_path(cv, p, 3, INK, int(x))
    fill(cv, ellipse(x, y, r * 0.8, r * 0.8), "#E8DED0")
    fill(cv, ellipse(x, y, r * 0.7, r * 0.7), mix("#9A5A2A", "#C98A4A", warm))
    cv.drawOval(skia.Rect.MakeXYWH(x - r * 0.4, y - r * 0.45, r * 0.35, r * 0.2), paint("#FFE3B0", 0.5))
    for i in range(8):
        a = i / 8 * 6.283
        cv.drawCircle(x + r * 0.9 * math.cos(a), y + r * 0.9 * math.sin(a), r * 0.06, paint("#2F6E8E", 0.85))


def teapot_top(cv, x, y, r):
    sp = path_from([(x + r * 0.8, y - r * 0.2), (x + r * 1.7, y - r * 0.35), (x + r * 1.75, y - r * 0.1), (x + r * 0.8, y + r * 0.25)], True, True)
    fill(cv, sp, "#F4EEE4")
    outline_path(cv, sp, 3, INK, 71)
    hd = ellipse(x - r * 1.15, y, r * 0.35, r * 0.18)
    outline_path(cv, hd, 9, C("#F4EEE4"), 72)
    p = ellipse(x, y, r, r)
    fill(cv, p, "#F4EEE4")
    outline_path(cv, p, 3, INK, 73)
    lid = ellipse(x, y, r * 0.55, r * 0.55)
    fill(cv, lid, "#EDE4D6")
    outline_path(cv, lid, 2.5, INK, 74)
    fill(cv, ellipse(x, y, r * 0.15, r * 0.15), "#2F6E8E")
    for i in range(10):
        a = i / 10 * 6.283
        cv.drawCircle(x + r * 0.78 * math.cos(a), y + r * 0.78 * math.sin(a), r * 0.07, paint("#2F6E8E", 0.8))


def boorsok_top(cv, x, y, r):
    p = ellipse(x, y, r, r)
    fill(cv, p, "#F2EBDF")
    outline_path(cv, p, 3, INK, 81)
    for i in range(12):
        a = hash01(i, 4) * 6.28
        rr = r * 0.62 * math.sqrt(hash01(i, 5))
        bx, by = x + rr * math.cos(a), y + rr * math.sin(a)
        w = r * 0.26
        q = rrect(bx - w / 2, by - w * 0.35, w, w * 0.7, w * 0.28)
        q.transform(skia.Matrix.RotateDeg(hash01(i, 6) * 180, (bx, by)))
        fill(cv, q, mix("#D89A4E", "#B8752F", hash01(i, 7)))
        outline_path(cv, q, 2.2, INK, 82 + i)


def table_top(cv):
    """Вид сверху: столешница, курак, посуда (мировые координаты 1080×1920)."""
    top = skia.Path().addRect(skia.Rect.MakeXYWH(-200, -200, 1480, 2320))
    linear_fill(cv, top, (0, 0), (1080, 1920), "#A86A38", "#7A4726")
    for i in range(26):
        x = -100 + i * 52
        ink_line(cv, [(x, -100), (x + 8, 700), (x - 6, 1400), (x + 4, 2100)], 1.4, C("#4a2a16"), 400 + i, alpha=0.25, taper=(0.1, 0.1))
    radial(cv, 540, 900, 1000, GOLD, 0.35, skia.BlendMode.kScreen)
    kurak_runner(cv, [(750, 120), (750, 1800), (330, 1800), (330, 120)])
    piala_top(cv, 170, 360, 78)
    piala_top(cv, 930, 1560, 82)
    teapot_top(cv, 860, 300, 110)
    boorsok_top(cv, 190, 1600, 150)


SPREAD = [(200, 620), (880, 620), (900, 1330), (180, 1330)]  # разворот блокнота


def spread(cv, t, wa=1.0, wz=1.0, rows=True):
    """Разворот блокнота: левая страница — Айданы, правая — Азамата."""
    L = [(200, 620), (540, 628), (548, 1336), (182, 1330)]
    R = [(540, 628), (880, 620), (900, 1330), (548, 1336)]
    linesL = [("Нурлан байке — 2", 0.18, 0.18, "#3a4a6a", 40, 1.0), ("Жылдыз — 1", 0.29, 0.18, "#3a4a6a", 40, 1.0)]
    linesR = [("Канат — 2", 0.18, 0.14, "#2a2a3a", 40, 1.0), ("Гүлнара эже — 4", 0.29, 0.14, "#2a2a3a", 40, 1.0)]
    notebook(cv, L, lines=linesL if rows else None, corner=False, seed=21)
    notebook(cv, R, lines=linesR if rows else None, corner=True, seed=22, page="#F4ECD8")
    # корешок
    ink_line(cv, [(540, 628), (548, 1336)], 4, INK, 23, taper=(0, 0))
    return L, R


def write_line(cv, quad, text, xf, yf, u, color, size=46, seed=1):
    """Почерк: текст «проявляется» слева направо (доля u), возвращает мировую точку кончика."""
    W0, H0 = 600.0, 820.0
    m = skia.Matrix()
    m.setPolyToPoly([skia.Point(0, 0), skia.Point(W0, 0), skia.Point(W0, H0), skia.Point(0, H0)], [skia.Point(*p) for p in quad])
    f = font("SemiBold", size)
    w = f.measureText(text)
    cv.save()
    cv.concat(m)
    x0, y0 = xf * W0, yf * H0
    cv.clipRect(skia.Rect.MakeXYWH(x0 - 10, y0 - size * 1.2, 20 + w * u, size * 1.6))
    cv.translate(x0, y0)
    cv.skew(-0.12, 0)
    draw_text(cv, text, 0, 0, f, color=color, stroke_w=0, align="left", shadow=False)
    cv.restore()
    tip = m.mapXY(x0 + w * u, y0 - size * 0.2 + 6 * math.sin(u * 40))
    return (tip.x(), tip.y()), m


def s04(cv, t, g):
    """Сверху: оба пишут свою версию. 2? и 3?. t: 0–4.35"""
    cam = Cam(540, 960 + 10 * t, 1.12 - 0.02 * t)
    cv.save()
    cam.apply(cv)
    table_top(cv)
    L, R = spread(cv, t)
    ua = ease_in_out(win(t, 0.15, 1.35))
    uz = ease_in_out(win(t, 0.45, 1.6))
    tipA, mL = write_line(cv, L, "Айгүл эже — 2?", 0.18, 0.42, ua, "#213D78", 48)
    tipZ, mR = write_line(cv, R, "Айгүл эже — 3?", 0.14, 0.42, uz, "#9A2F3A", 48)
    # выделения на «эки»/«үч»
    pA = mL.mapXY(0.18 * 600 + font("SemiBold", 48).measureText("Айгүл эже — 2?") - 30, 0.42 * 820 - 16)
    pZ = mR.mapXY(0.14 * 600 + font("SemiBold", 48).measureText("Айгүл эже — 3?") - 30, 0.42 * 820 - 16)
    ink_circle(cv, pA.x(), pA.y(), 52, 44, t, 0.75, 0.35, color="#FFD54A", seed=11)
    ink_circle(cv, pZ.x(), pZ.y(), 52, 44, t, 1.55, 0.35, color="#FFD54A", seed=12)
    # руки с карандашом/ручкой; после записи поднимаются чуть вверх
    liftA = ease_in_out(win(t, 1.4, 1.9)) * 40
    liftZ = ease_in_out(win(t, 1.7, 2.2)) * 40
    pa = (tipA[0], tipA[1] - liftA)
    pz = (tipZ[0], tipZ[1] - liftZ)
    pencil(cv, pa, 200 - 8 * math.sin(ua * 30), length=300, w=22, color="#E9B64A")
    hand(cv, (pa[0] - 210, pa[1] + 120), -25, 200, "pinch", side=-1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.0)
    _sleeve(cv, (pa[0] - 210, pa[1] + 120), (pa[0] - 520, pa[1] + 330), "#A3C4AC", A.d.skin, rolled=True)
    pencil(cv, pz, -20 + 8 * math.sin(uz * 30), length=280, w=20, color="#2E5F5C")
    hand(cv, (pz[0] + 210, pz[1] + 120), 205, 210, "pinch", side=1, skin=Z.d.skin, skin_sh=Z.d.skin_sh, lw=3.0)
    _sleeve(cv, (pz[0] + 210, pz[1] + 120), (pz[0] + 540, pz[1] + 340), "#C8902F", Z.d.skin, rolled=False)
    cv.restore()
    # тень лампы/виньетка
    sh = skia.GradientShader.MakeRadial((540, 900), 1150, [C("#000000", 0), C("#120a10", 0.45)], [0.55, 1.0])
    cv.drawRect(skia.Rect.MakeWH(1080, 1920), skia.Paint(Shader=sh))


def _sleeve(cv, wrist, far, sleeve, skin, rolled=False):
    from characters.body import tube
    if rolled:
        mid = (wrist[0] + (far[0] - wrist[0]) * 0.45, wrist[1] + (far[1] - wrist[1]) * 0.45)
        tube(cv, [wrist, mid], 92, skin, 3.0)
        tube(cv, [mid, far], 118, sleeve, 3.0)
        tube(cv, [(mid[0] - 4, mid[1] - 2), (mid[0] + 18 * (1 if far[0] < wrist[0] else -1) * -1, mid[1] + 10)], 40, mix(sleeve, "#ffffff", 0.15), 3.0)
    else:
        c = (wrist[0] + (far[0] - wrist[0]) * 0.12, wrist[1] + (far[1] - wrist[1]) * 0.12)
        tube(cv, [c, far], 120, sleeve, 3.0)
        tube(cv, [wrist, c], 96, mix(sleeve, "#000000", 0.12), 3.0)


# ------------------------------------------------------------------ S05
def s05(cv, t, g):
    """Карандаш обводит «?» → склейка по форме в настоящую печать S1 → карточка ссылки → отправка.
    t: 0–4.8"""
    LQ = [(200, 620), (540, 628), (548, 1336), (182, 1330)]
    f48 = font("SemiBold", 48)
    mq = skia.Matrix()
    mq.setPolyToPoly([skia.Point(0, 0), skia.Point(600, 0), skia.Point(600, 820), skia.Point(0, 820)], [skia.Point(*p) for p in LQ])
    pq = mq.mapXY(0.18 * 600 + f48.measureText("Айгүл эже — 2?") - 16, 0.42 * 820 - 16)
    cx, cy = pq.x(), pq.y()
    ZC = 2.4 + 0.15 * 1.3
    if t < 1.3:
        # крупно: карандаш обводит «2?»
        cam = Cam(cx, cy, 2.4 + 0.15 * t)
        cv.save()
        cam.apply(cv)
        table_top(cv)
        L, R = spread(cv, t)
        write_line(cv, L, "Айгүл эже — 2?", 0.18, 0.42, 1.0, "#213D78", 48)
        write_line(cv, R, "Айгүл эже — 3?", 0.14, 0.42, 1.0, "#9A2F3A", 48)
        u = ease_in_out(win(t, 0.1, 1.15))
        n = 50
        pts = []
        for i in range(int(n * 1.15 * u) + 1):
            a = -2.4 + 2 * math.pi * 1.15 * i / n
            r = 1 + 0.05 * math.sin(i * 0.5)
            pts.append((cx + 66 * r * math.cos(a), cy + 66 * r * math.sin(a)))
        if len(pts) > 2:
            ink_line(cv, pts, 9, C("#C65D54"), 5, taper=(0.15, 0.1), wobble=0.25)
        tip = pts[-1] if pts else (cx + 66, cy)
        pencil(cv, tip, 210, length=300, w=22, color="#E9B64A")
        hand(cv, (tip[0] - 205, tip[1] + 112), -25, 200, "pinch", side=-1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.0)
        _sleeve(cv, (tip[0] - 205, tip[1] + 112), (tip[0] - 520, tip[1] + 320), "#A3C4AC", A.d.skin, rolled=True)
        cv.restore()
        return
    # 1.3+: склейка — та же окружность на экране становится печатью приглашения
    tt = t - 1.3
    img = frame("s1", 62)  # закрытый конверт с печатью «Урматтуу Айгүл эже!»
    seal = (195 * 2, 463 * 2)  # центр печати в пикселях кадра захвата
    # в момент склейки печать стоит там же, где был круг (центр экрана, R≈66*2.55)
    out = ease_in_out(win(tt, 0.3, 1.45))
    # от «печать во весь кадр» к «карточке ссылки в чате»
    cam_k = 1.0 - out
    phone_q = rect_quad(540, 1000, 560, 1160, -3)
    from props.props import screen_point
    blur_kitchen(cv, Cam(560, 1150, 1.8), sigma=10)

    def card_img_draw(c, w, h):
        pass
    sent = 2.0
    scr = chat_screen("Айгүл эже", [("Айгүл эже", MSG, -5.0)], t=tt, header="#2E5F5C",
                      link_card=(0.0, img.makeSubset(skia.IRect.MakeXYWH(0, 0, 780, 1100)) if hasattr(img, "makeSubset") else img,
                                 ("Урматтуу Айгүл эже!", "Азамат & Айдана")), sent_t=sent)
    # рисуем телефон в кадре; поверх — увеличенная печать, которая «садится» в карточку
    cv.save()
    k = 1 + 2.6 * cam_k
    # точка карточки на экране телефона (CSS 390×844): центр картинки карточки
    card_c = screen_point(phone_q, 390 - 18 - 150, 160 + 66 + 16 + 100 + 10)
    k = 1 + 3.2 * cam_k
    cv.translate(540 + (card_c[0] - 540) * (1 - cam_k), 960 + (card_c[1] - 960) * (1 - cam_k))
    cv.scale(k, k)
    cv.translate(-card_c[0], -card_c[1])
    from characters.body import hand as hnd
    wr = screen_point(phone_q, 300, 900)
    hnd(cv, (wr[0] + 40, wr[1] + 40), -100, 250, "grip", side=1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.2, only="back")
    phone(cv, phone_q, "aidana", scr, lw=3.4, glare=0.3)
    # большой палец к кнопке отправки
    send = screen_point(phone_q, 390 - 48, 844 - 54)
    reach = ease_in_out(win(tt, 1.6, 1.95)) * (1 - ease_in_out(win(tt, 2.15, 2.5)))
    thumb_tip = (send[0] + 60 * (1 - reach), send[1] + 120 * (1 - reach))
    from characters.body import tube
    tube(cv, [(wr[0] + 120, wr[1] + 60), ((wr[0] + 120 + thumb_tip[0]) / 2 + 20, (wr[1] + 60 + thumb_tip[1]) / 2), thumb_tip], 54, A.d.skin, 3.2, w_end=46)
    tap_ring(cv, send[0], send[1], tt, 1.95)
    cv.restore()
    # пока печать крупно — поверх рисуем сам кадр захвата (склейка по форме)
    if tt < 0.35 or out < 1:
        a = 1.0 - ease_in_out(win(tt, 0.22, 0.42))
        if a > 0:
            sc = ZC * 66 / 62 * (1 + 0.04 * tt)  # печать (r≈80 px кадра) совпадает с кругом карандаша
            p = skia.Paint(AntiAlias=True)
            p.setAlphaf(a)
            cv.save()
            cv.translate(540, 960)
            cv.scale(sc, sc)
            cv.translate(-seal[0], -seal[1])
            cv.drawImage(img, 0, 0, skia.SamplingOptions(skia.CubicResampler.Mitchell()), p)
            cv.restore()


# ------------------------------------------------------------------ S09
def s09(cv, t, g):
    """«3» → три спинки стульев → кухня: Азамат спрашивает, Айдана жмёт «Жаңыртуу». t: 0–3.3"""
    if t < 1.25:
        u = t / 1.25
        cv.clear(C("#4A2B4E"))
        radial(cv, 540, 760, 1200, GOLD, 0.5, skia.BlendMode.kScreen)
        for i in range(16):  # огни зала (боке)
            bx = (hash01(i, 3) * 1300 - 110) - 160 * u * (0.5 + hash01(i, 4))
            by = 200 + hash01(i, 5) * 700
            radial(cv, bx, by, 40 + hash01(i, 6) * 60, "#FFE2A8", 0.35, skia.BlendMode.kScreen)
        dx = 120 - 260 * ease_in_out(u)
        for i in range(3):
            cx = 230 + i * 310 + dx
            chiavari(cv, cx, 1290, 560, lit=0.6, lw=3.4, seed=20 + i)
        # стол с белой скатертью на переднем плане и карточки мест
        cloth = path_from([(-60, 1300), (1140, 1300), (1140, 1990), (-60, 1990)], True, False)
        linear_fill(cv, cloth, (0, 1300), (0, 1920), "#FBF5EA", "#E6D6B8")
        ink_line(cv, [(-40, 1300), (1120, 1300)], 3.4, INK, 3, taper=(0, 0))
        for i in range(3):
            cx = 230 + i * 310 + dx * 1.25
            card = path_from([(cx - 95, 1420), (cx + 95, 1420), (cx + 110, 1520), (cx - 110, 1520)], True, False)
            fill(cv, card, "#FFFDF8")
            outline_path(cv, card, 3, INK, 40 + i)
            if i == 0:
                draw_text(cv, "Айгүл эже", cx, 1484, font("SemiBold", 30), color="#AC7482", stroke_w=0, shadow=False)
            else:
                hp = skia.Path()
                hx, hy = cx, 1470
                hp.moveTo(hx, hy + 14)
                hp.cubicTo(hx - 24, hy - 2, hx - 13, hy - 24, hx, hy - 10)
                hp.cubicTo(hx + 13, hy - 24, hx + 24, hy - 2, hx, hy + 14)
                fill(cv, hp, "#D8A5AE")
        a = 1 - ease_in_out(win(t, 0.0, 0.4))
        if a > 0:
            cv.drawRect(skia.Rect.MakeWH(1080, 1920), paint("#FAF6EF", a * 0.9))
            draw_text(cv, "3", 540, 1100, font("Black", 460), color="#FFD54A", stroke_w=26, a=a)
        return
    tt = t - 1.25
    # кухня ближе: Айдана с телефоном, Азамат рядом
    cam = Cam(560, 900, 1.6)
    blur_kitchen(cv, cam, sigma=8)
    fz = keyed_face(tt, [
        (0.0, dict(yaw=-0.45, pitch=0.05, gaze=(-0.8, -0.1), brow_l=0.6, brow_r=0.8)),
        (1.2, dict(yaw=-0.5, pitch=0.2, gaze=(-0.8, -0.7), brow_l=0.7, brow_r=0.9)),
        (2.05, dict(yaw=-0.5, pitch=0.22, gaze=(-0.8, -0.8), brow_l=0.8, brow_r=1.0, mouth_open=0.2, mouth_wide=-0.3)),
    ])
    fa = keyed_face(tt, [
        (0.0, dict(yaw=0.3, pitch=0.25, gaze=(0.3, -0.85), brow_l=0.3, brow_r=0.4)),
        (1.4, dict(yaw=0.3, pitch=0.28, gaze=(0.3, -0.9), brow_l=0.45, brow_r=0.5, furrow=0.2)),
        (2.05, dict(yaw=0.32, pitch=0.25, gaze=(0.3, -0.9), brow_l=0.7, brow_r=0.8, lid=0.0, mouth_open=0.15)),
    ])
    Z.draw(cv, 810, 600 + breathe(g, "azamat", 3), 500, face("azamat", g, fz), t=g, yaw=-0.3, lw_scale=0.7, torso_h=1.6)
    q = rect_quad(520, 1380, 400, 830, -3, persp=0.03)
    from scenes.common import frame as fr
    idx = 40
    scr = screen_img("panel", idx)
    tap = 1.4
    A.draw(cv, 260, 610 + breathe(g, "aidana", 3), 500, face("aidana", g, fa, extra_blinks=(g - tt + 1.45,)), t=g, yaw=0.3, lw_scale=0.7, torso_h=1.6,
           arms={"r": dict(target=(470, 1780), angle=-80, pose="grip", side=1, scale=0.46)},
           phone_cfg=dict(hand="r", quad=q, screen=scr, back=False, glare=0.4))
    # палец к «Жаңыртуу» (CSS 77, 248)
    from props.props import screen_point
    btn = screen_point(q, 77, 248)
    reach = ease_in_out(win(tt, 0.9, 1.4)) * (1 - ease_in_out(win(tt, 1.6, 2.0)))
    tip = (btn[0] - 30 * (1 - reach), btn[1] + 260 * (1 - reach))
    from characters.body import tube
    if reach > 0.02:
        hand(cv, (tip[0] - 60, tip[1] + 210), -75, 230, "point", side=-1, skin=A.d.skin, skin_sh=A.d.skin_sh, lw=3.0)
    tap_ring(cv, btn[0], btn[1], tt, tap)
    radial(cv, 520, 1200, 700, "#CFE0FF", 0.10, skia.BlendMode.kScreen)


# ------------------------------------------------------------------ опорный кадр 3: взгляд пары на 120
def couple_120(cv, t, g):
    """Крупно: оба смотрят на 120 в панели, радость; Азамат вспоминает Бакыт байке. t: 0–1.8"""
    cam = Cam(560, 880, 1.8)
    blur_kitchen(cv, cam, warm=0.4, sigma=9)
    z = 1.04 - 0.02 * t
    cv.save()
    cv.translate(540, 1000)
    cv.scale(z, z)
    cv.translate(-540, -1000)
    fz = keyed_face(t, [
        (0.0, dict(yaw=-0.45, pitch=0.25, gaze=(-0.6, -0.8), brow_l=0.9, brow_r=1.0, smile=0.7, cheek=0.6, lid_low=0.2)),
        (0.5, dict(yaw=-0.5, pitch=0.2, gaze=(-0.7, -0.7), brow_l=0.8, brow_r=0.9, smile=0.6, cheek=0.5)),
        (1.0, dict(yaw=-0.55, pitch=0.05, gaze=(-0.95, -0.1), brow_l=0.6, brow_r=1.0, furrow=0.3, smile=0.1)),
        (1.8, dict(yaw=-0.55, pitch=0.05, gaze=(-0.95, -0.1), brow_l=0.6, brow_r=1.0, furrow=0.35, smile=0.0)),
    ])
    fa = keyed_face(t, [
        (0.0, dict(yaw=0.35, pitch=0.25, gaze=(0.4, -0.85), brow_l=0.8, brow_r=0.9, smile=0.85, cheek=0.8, lid_low=0.3, mouth_open=0.25, mouth_wide=0.5)),
        (0.8, dict(yaw=0.35, pitch=0.22, gaze=(0.4, -0.85), brow_l=0.7, brow_r=0.8, smile=0.9, cheek=0.8, lid_low=0.35, mouth_open=0.15, mouth_wide=0.5)),
        (1.5, dict(yaw=0.45, pitch=0.1, gaze=(0.85, -0.2), brow_l=0.4, brow_r=0.6, smile=0.4, cheek=0.3)),
        (1.8, dict(yaw=0.48, pitch=0.08, gaze=(0.9, -0.1), brow_l=0.4, brow_r=0.6, smile=0.3, cheek=0.2)),
    ])
    Z.draw(cv, 790, 620 + breathe(g, "azamat", 3), 520, face("azamat", g, fz), t=g, yaw=-0.3, lw_scale=0.7, torso_h=1.6, head_dx=-20)
    q = rect_quad(540, 1400, 420, 860, -2, persp=0.03)
    scr = screen_img("panel", 120)
    A.draw(cv, 300, 640 + breathe(g, "aidana", 3), 520, face("aidana", g, fa), t=g, yaw=0.3, lw_scale=0.7, torso_h=1.6,
           arms={"r": dict(target=(480, 1800), angle=-80, pose="grip", side=1, scale=0.46)},
           phone_cfg=dict(hand="r", quad=q, screen=scr, back=False, glare=0.3))
    radial(cv, 540, 1150, 750, "#E8F0FF", 0.16, skia.BlendMode.kScreen)
    cv.restore()
    from scenes.common import pill as _pill
    _pill(cv, "120", 560, 1060, t, 0.15, 1.2, size=90)
