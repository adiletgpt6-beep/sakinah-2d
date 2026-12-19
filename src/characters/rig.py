"""Сборка персонажа: голова + торс + руки + телефон. Масштаб всего тела задаётся s — размером
головы (пикселей на единицу головы), как в Head.draw."""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import skia

from characters.body import arm, hand, hand_tip, ik2, torso, tube
from characters.cast import AIDANA, AIGUL, AZAMAT
from characters.head import Face, Head
from engine.ink import C, INK, ellipse, fill, hatch, ink_line, mix, outline_path, paint, path_from, rrect
from props.props import CASES, phone, quad_matrix


@dataclass
class Outfit:
    shirt: str
    shirt_sh: str
    collar: str | None = None
    inner: str | None = None
    sleeve: str | None = None
    sleeve_sh: str | None = None
    rolled: float = 0.0
    cuff: str | None = None
    shoulders: float = 1.45


OUTFITS = {
    "aidana": Outfit(shirt="#8FB39A", shirt_sh="#6E9480", collar="#A3C4AC", rolled=0.5, cuff="#A3C4AC", shoulders=1.42),
    "azamat": Outfit(shirt="#C8902F", shirt_sh="#9F6E22", collar="#D49E3E", inner="#233457", rolled=0.0, cuff="#B07E28", shoulders=1.66),
    "aigul": Outfit(shirt="#7A3B62", shirt_sh="#5B2A49", collar=None, inner="#F1E4CF", rolled=0.0, cuff="#6A3254", shoulders=1.34),
    "husband": Outfit(shirt="#5E6E8C", shirt_sh="#46546E", collar="#6E7E9C", rolled=0.0, cuff="#56647F", shoulders=1.62),
    "daughter": Outfit(shirt="#E2A85A", shirt_sh="#C08540", collar=None, inner=None, rolled=0.0, cuff="#D59A4C", shoulders=1.36),
}


def phone_back(cv, quad, owner="aidana", lw=2.6, seed=6, light=0.0):
    """Телефон тыльной стороной к зрителю: цветной чехол, блок камер."""
    case, case_dk = CASES.get(owner, CASES["aidana"])
    W0, H0 = 430.0, 884.0
    m = quad_matrix(W0, H0, quad)
    cv.save()
    cv.concat(m)
    body = rrect(0, 0, W0, H0, 62)
    fill(cv, body, case)
    cv.save()
    cv.clipPath(body, skia.ClipOp.kIntersect, True)
    cv.drawRect(skia.Rect.MakeXYWH(W0 * 0.7, 0, W0, H0), paint(case_dk, 0.55))
    if light:
        cv.drawRect(skia.Rect.MakeXYWH(0, 0, W0 * 0.25, H0), paint("#FFFFFF", 0.12 * light))
    cv.restore()
    cam = rrect(30, 30, 170, 170, 40)
    fill(cv, cam, case_dk)
    for (cx, cy) in ((78, 78), (150, 78), (78, 150)):
        cv.drawCircle(cx, cy, 30, paint("#15121c"))
        cv.drawCircle(cx - 8, cy - 8, 8, paint("#6a6a8a", 0.7))
    cv.restore()
    p = skia.Path(body)
    p.transform(m)
    outline_path(cv, p, lw, INK, seed)
    return m


class Person:
    def __init__(self, key):
        self.key = key
        design = {"aidana": AIDANA, "azamat": AZAMAT, "aigul": AIGUL}.get(key)
        if design is None:
            from characters.cast import DAUGHTER, HUSBAND
            design = {"husband": HUSBAND, "daughter": DAUGHTER}[key]
        self.d = design
        self.head = Head(design)
        self.o = OUTFITS[key]

    # ----- геометрия
    def anchors(self, x, y, s, yaw=0.0):
        o = self.o
        top = y + 0.72 * s
        w = o.shoulders * s
        sh = abs(yaw)
        lx = x - w / 2 * (1 - 0.18 * sh) + yaw * w * 0.06 + w * 0.09
        rx = x + w / 2 * (1 - 0.18 * sh) + yaw * w * 0.06 - w * 0.09
        return (lx, top + 0.15 * s), (rx, top + 0.15 * s)

    def draw(self, cv, x, y, s, face: Face, t=0.0, yaw=0.0, arms=None, phone_cfg=None, lw_scale=1.0,
             light=(-0.6, -0.8), rim=None, strand_off=0.0, torso_h=1.5, head_dx=0.0, head_dy=0.0, under=None, over=None, mid=None, head_pitch_body=0.0, defer=False):
        """x, y — точка между глаз (без смещения головы), s — масштаб головы.
        arms: {'l': dict(target, angle, pose, bend, blend, front), 'r': ...}
        phone_cfg: dict(hand='r'|'l', quad, screen=None|callable|Image, back=True|False, owner)."""
        o = self.o
        lw = 2.7 * lw_scale * s / 330
        top = y + 0.72 * s
        w = o.shoulders * s
        arms = arms or {}
        if under:
            under(cv)
        rec = skia.PictureRecorder()
        tcv = rec.beginRecording(skia.Rect(-4000, -4000, 8000, 8000))
        body, ls, rs = torso(tcv, x + yaw * s * 0.05, top, w, torso_h * s, o.shirt, yaw=yaw, collar=o.collar, inner=o.inner,
                             lw=lw, shade_c=o.shirt_sh, neck=(x + head_dx * 0.5, y + 0.38 * s + head_dy * 0.5), skin=self.d.skin,
                             neck_w=0.30 * s, seed=hash(self.key) % 97)
        for side in ("l", "r"):  # руки позади корпуса (behind=True)
            a = arms.get(side)
            if a and a.get("behind"):
                self._arm(cv, side, a, ls, rs, s, lw, phone_cfg)
        cv.drawPicture(rec.finishRecordingAsPicture())
        if self.key == "aidana":  # пуговицы
            for k in range(3):
                cv.drawCircle(x + yaw * s * 0.1, top + 0.32 * s + k * 0.3 * s, 0.02 * s, paint("#F2EEDD"))
        # руки за телом (front=False) — до головы
        drawn = {}
        for side in ("l", "r"):
            a = arms.get(side)
            if a and not a.get("front", True) and not a.get("behind"):
                drawn[side] = self._arm(cv, side, a, ls, rs, s, lw, phone_cfg)
        self.head.d.line_w = lw_scale
        fp = self.head.draw(cv, x + head_dx, y + head_dy, s, face, light=light, rim=rim, t=t, strand_off=strand_off)
        self.head.d.line_w = 1.0
        if mid:
            mid(cv)

        def front_arms(c=cv):
            for side in ("l", "r"):
                a = arms.get(side)
                if a and a.get("front", True) and not a.get("behind"):
                    drawn[side] = self._arm(c, side, a, ls, rs, s, lw, phone_cfg)
            if over:
                over(c)
            return drawn
        if defer:
            return front_arms
        return front_arms()

    def _arm(self, cv, side, a, ls, rs, s, lw, phone_cfg):
        o = self.o
        sh = ls if side == "l" else rs
        hs = side == "r" and 1 or -1
        bend = a.get("bend", -hs)
        target = a["target"]
        elbow, wrist = arm(cv, sh, target, 0.95 * s * a.get("fs1", 1.0), 0.86 * s * a.get("fs2", 1.0), 0.27 * s, 0.215 * s, o.sleeve or o.shirt, self.d.skin,
                           bend=bend, rolled=o.rolled, cuff=o.cuff, lw=lw)
        pose = a.get("pose", "relaxed")
        ang = a.get("angle", math.degrees(math.atan2(wrist[1] - elbow[1], wrist[0] - elbow[0])))
        hsc = a.get("scale", 0.44) * s
        hside = a.get("side", hs)
        holds = phone_cfg and phone_cfg.get("hand") == side
        if holds and not phone_cfg.get("back", False):
            hand(cv, wrist, ang, hsc, pose, side=hside, skin=self.d.skin, skin_sh=self.d.skin_sh, lw=lw * 0.85, blend=a.get("blend"), only="back")
            phone(cv, phone_cfg["quad"], phone_cfg.get("owner", self.key), phone_cfg.get("screen"), lw=lw, glare=phone_cfg.get("glare", 0.5))
            hand(cv, wrist, ang, hsc, pose, side=hside, skin=self.d.skin, skin_sh=self.d.skin_sh, lw=lw * 0.85, blend=a.get("blend"), only="front")
        elif holds:
            phone_back(cv, phone_cfg["quad"], phone_cfg.get("owner", self.key), lw=lw, light=phone_cfg.get("light", 0.0))
            hand(cv, wrist, ang, hsc, pose, side=hside, skin=self.d.skin, skin_sh=self.d.skin_sh, lw=lw * 0.85, blend=a.get("blend"))
        else:
            hand(cv, wrist, ang, hsc, pose, side=hside, skin=self.d.skin, skin_sh=self.d.skin_sh, lw=lw * 0.85, blend=a.get("blend"))
        return elbow, wrist, ang, hsc
