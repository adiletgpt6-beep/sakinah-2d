"""V3: кухня — S01 вопрос ресторана, S02 «Токто», S03 сообщение эже, S04 «2? 3?», S05 печать и отправка, S14 чай.
Актёрские ядра планов взяты из V2 (уже выверенные кривые), сверху — постановка V3: движение камеры, единый телефон,
графические акценты (один «Токто», «КАНЧА?», «2?»/«3?» разъезжаются), мотивированные переходы."""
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
from v2 import sc_kitchen as V2K, ui
from v3 import edit as E, typo, motion as M
from v3 import common as K
from v3.device import Device, paint

SPEAKER = "Катуу сүйлөткүч"
_orig_call = V2K._call_screen


def _call_screen(name, g, take, t0, sub=None):
    return _orig_call(name, g, take, t0, SPEAKER)


V2K._call_screen = _call_screen     # в планах V2 подпись звонка была по-русски — в V3 только кыргызский


def _title(cv, t, t0, t_acc, t1):
    """Один титр-вопрос открытия; «канча» — золотая капсула, вспыхивает на слове ресторана."""
    a, u = typo.env(t, t0, t1, fin=6, fout=5)
    if a <= 0:
        return
    f = font("Black", 76)
    line1, acc, line2 = "Тоюңузга ", "канча", " конок келет?"
    # раскладка в две строки: «Тоюңузга канча» / «конок келет?»
    rows = [("Тоюңузга ", "канча", ""), ("", "", "конок келет?")]
    y0 = 300 + 16 * (1 - u)
    k_acc = clamp((t - t_acc) / (5 / 24))
    pop = 0.96 + 0.07 * math.sin(min(1, k_acc) * math.pi * 0.75) if k_acc < 1 else 1.0
    for r, (pre, word, post) in enumerate(rows):
        y = y0 + r * 96
        wpre, wacc, wpost = f.measureText(pre), f.measureText(word), f.measureText(post)
        pad = 22 if word else 0
        total = wpre + wacc + 2 * pad + wpost
        x = 495 - total / 2
        sh = typo.P("#000000", 0.45 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9))
        for txt, xx in ((pre, x), (post, x + wpre + wacc + 2 * pad)):
            if txt:
                cv.drawString(txt, xx + 3, y + 6, f, sh)
                cv.drawString(txt, xx, y, f, typo.P(typo.CREAM, a))
        if word:
            cx = x + wpre + pad + wacc / 2
            cv.save()
            cv.translate(cx, y - 26)
            cv.scale(pop, pop)
            ka = a * (0.35 + 0.65 * clamp(k_acc))
            rect = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-wacc / 2 - pad, -50, wacc + 2 * pad, 92), 26, 26)
            cv.drawRRect(rect, typo.P(typo.GOLD, ka))
            cv.drawString(word, -wacc / 2, 26, f, typo.P(typo.PLUM if k_acc > 0.3 else typo.CREAM, a))
            cv.restore()


# ============================================================================================ S01
def cold_open(cv, t, g):
    """Открытие движением и лицом: камера наезжает на Айдану; ресторан на громкой связи спрашивает «канча?» —
    карандаш замирает, глаза поднимаются к телефону, затем голова; Азамат переводит взгляд на неё."""
    c0 = E.CUES["L01"][0]
    t_k = c0 + 0.04          # «канча»
    aid_e = expr("aidana", g, ev(dict(
        target=T((0, (470, 1290)), (t_k + 0.12, (470, 1290)), (t_k + 0.32, (640, 1270)), (2.4, (640, 1270)), (2.8, (760, 640)), (3.5, (760, 640))),
        brow_in=T((0, 0.0), (t_k + 0.2, 0.0), (t_k + 0.5, 0.45, "out"), (3.5, 0.5)),
        knit=T((0, 0.0), (t_k + 0.3, 0.0), (t_k + 0.6, 0.35), (3.5, 0.3)),
        lid=T((0, 0.88), (t_k + 0.2, 0.88), (t_k + 0.35, 1.08), (1.4, 1.0)),
        smile=T((0, 0.15), (t_k + 0.3, 0.0), (3.5, -0.05)),
        press=T((0, 0.0), (1.3, 0.0), (1.8, 0.35), (3.5, 0.3)),
    ), t), blink_times=(t_k + 0.36, 2.45))
    aza_e = expr("azamat", g, ev(dict(
        target=T((0, (640, 1270)), (1.6, (640, 1270)), (2.0, (330, 680)), (3.5, (330, 680))),
        brow_out=T((0, 0.2), (1.8, 0.2), (2.2, 0.45)), brow_in=T((0, 0.1), (2.2, 0.25)), smile=0.05,
    ), t), blink_times=(1.95,))
    aid = dict(head_pose=dict(yaw=T((0, 0.18), (t_k + 0.4, 0.18), (t_k + 0.75, 0.32), (2.45, 0.32), (2.9, 0.5))(t),
                              pitch=T((0, 0.42), (t_k + 0.35, 0.42), (t_k + 0.8, 0.22), (2.5, 0.22), (2.95, 0.04))(t),
                              roll=T((0, 0.03), (1.2, 0.0), (3.0, 0.05))(t)), expr=aid_e, ty=0.3, dx=10)
    aza = dict(head_pose=dict(yaw=T((0, -0.3), (1.7, -0.3), (2.1, -0.48))(t), pitch=T((0, 0.32), (1.7, 0.32), (2.1, 0.06))(t), roll=0.0),
               expr=aza_e, ty=-0.32)
    freeze = clamp((t - t_k) / 0.1)
    write = 0 if freeze >= 1 else math.sin(t * 22) * 6
    aid_arms = {"r": dict(target=(500 + write, 1268), pose="flat", angle=-0.25), "l": dict(target=(260, 1262), pose="flat", angle=-0.45, hside=1)}
    aza_arms = {"l": dict(target=(650, 1262), pose="relaxed", angle=-2.6, hside=-1), "r": dict(target=(870, 1272), pose="relaxed", angle=-1.9)}

    def table_fn(cv2, layer):
        if layer == "under":
            Wd.phone(cv2, 640, 1300, 112, ang=0.3, persp=0.75, screen=_call_screen("Ресторан «Ак Сарай»", g, "L01", c0))
            cv2.save(); cv2.translate(430, 1335); cv2.scale(1, 0.38)
            Wd.notebook(cv2, 0, 0, 430, 300)
            cv2.restore()
            Wd.piala(cv2, 250, 1225, 40)
            Wd.teapot(cv2, 840, 1225, 50)
    z = 1.0 + 0.16 * ease_in_out(clamp(t / 3.5))
    V2K._seat(cv, t, g, aid, aza, aid_arms, aza_arms, table_fn, cam=(-70 * ease_in_out(clamp(t / 3.5)), -20, z))
    _title(cv, t, c0, t_k, 3.25)
    return {}


# ============================================================================================ S02
def tokto(cv, t, g):
    """Азамат тянется к телефону (плечо → предплечье → ладонь), Айдана останавливает запястье; «Токто» — один графический акцент;
    пауза; он кивает. Ядро движения — кривые V2, сдвинуто под новый старт реплик."""
    V2K.kitchen_stop(cv, t - 0.1, g)
    t_tok = E.CUES["L03"][0] + 0.25 - E.T0("tokto")
    typo.draw_strong(cv, "ТОКТО!", 610, 880, t, t_tok - 0.02, t_tok + 0.75, style="wine", size=96)
    return {"L02": 1440, "L03": 1440}


# ============================================================================================ S03
def message(cv, t, g):
    """Через плечо: сообщение «Үй-бүлөбүз менен барабыз ❤️» поднимается со стекла и увеличивается; «КАНЧА?» — на вопрос Азамата."""
    V2K.chat(cv, t, g)
    k = ease_out(clamp((t - 0.55) / 0.45))
    if k > 0:
        dev_m = Device(430, 820, 470 * 844 / 390)
        src = dev_m.map((20 + 150, 520 + 50))
        x, y = lerp(src[0], 495, k), lerp(src[1], 250, k)
        sc = lerp(1.0, 1.55, k)
        cv.save()
        cv.translate(x, y)
        cv.scale(sc, sc)
        shp = paint("#000000", 0.3 * k); shp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
        cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-232, -40 + 10, 464, 92), 30, 30), shp)
        ui._bubble(cv, -232, -40, 464, "Үй-бүлөбүз менен барабыз", 36, True, who="Айгүл эже", heart=True, a=k)
        cv.restore()
        if k < 1:
            lp = paint("#FFFFFF", 0.5 * (1 - k), style="stroke", width=3)
            cv.drawLine(src[0], src[1], x, y, lp)
    t_k = E.CUES["L04"][0] - E.T0("message")
    typo.draw_strong(cv, "КАНЧА?", 760, 1250, t, t_k, 2.6, style="gold", size=104)
    return {"L04": 1440}


# ============================================================================================ S04
def notebook(cv, t, g):
    """Сверху: «2?» и «3?» вспыхивают на словах «экөө» / «үчөө» и разъезжаются; конец — карандаш берёт «Айгүл эже» в круг."""
    V2K.notebook(cv, t, g)
    c = E.CUES["L05"][0] - E.T0("notebook")
    t2, t3 = c + 0.96, c + 2.44
    apart = ease_in_out(clamp((t - t3 - 0.1) / 0.6))
    typo.draw_strong(cv, "2?", 380 - 90 * apart, 330, t, t2, 4.0, style="capsule", size=108)
    typo.draw_strong(cv, "3?", 610 + 90 * apart, 330, t, t3, 4.0, style="wine", size=108)
    return {"L05": 1500}


# ============================================================================================ S05
_SEND_K = 4.6 / 4.1


def send(cv, t, g):
    """Круг карандашом → печать → настоящее касание «Жөнөтүү» → карточка-приглашение летит → у эже загорается экран;
    край карточки открывает её комнату (переход в S06)."""
    tv = t * _SEND_K
    V2K.seal_send(cv, tv, g)
    split = ease_in_out(clamp((tv - 1.7) / 0.5))
    if split > 0.05:
        dev = Device(270, 1180 + 40 * (1 - split), 300 * 844 / 390, roll=0.08)
        tc = (1.9 + 0.55) / _SEND_K
        K.finger_tap(cv, dev, (195, 658), t, tc, ALL["aidana"].skin, ALL["aidana"].skin_sh, from_dir=(0.6, 1.0), scale=0.62,
                     rect=(24, 620, 342, 76), label="S05 Жөнөтүү", sleeve="#8DAF97")
    # шторка: край кремовой карточки едет справа налево, за ним — комната эже (первый кадр S06)
    w = ease_in_out(clamp((t - 3.72) / 0.38))
    if w > 0:
        from v3 import sc_aigul as A
        ex = lerp(W + 80, -80, w)
        cv.save()
        clip = skia.Path(); clip.addRect(skia.Rect.MakeLTRB(ex, -10, W + 10, H + 10))
        cv.clipPath(clip, skia.ClipOp.kIntersect, True)
        A._aigul_reads(cv, 0.0, g)
        cv.restore()
        edge = rr(ex - 26, -20, 26, H + 40, 0)
        sh = paint("#000000", 0.35); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        cv.drawRect(skia.Rect.MakeXYWH(ex - 40, -20, 30, H + 40), sh)
        fillp(cv, edge, "#FFF6EA")
        cv.drawLine(ex - 26, -20, ex - 26, H + 20, paint("#D9A7AE", 0.9, style="stroke", width=4))
    return {"L06": 1440}


# ============================================================================================ S14
def tea(cv, t, g):
    """Та же точка камеры, что в начале: ресторан снова звонит — теперь спокойный ответ; блокнот закрыт; чай; короткая тишина."""
    if t < 4.8:
        V2K.restaurant_tea(cv, t - 0.1, g)
    else:
        V2K._tea_close(cv, t - 4.8 + 0.0, g)
    return {"L15": 1440, "L16": 1440}
