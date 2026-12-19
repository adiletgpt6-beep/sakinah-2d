"""V2: голова персонажа — авторские контуры по ракурсам (фас / ¾ / профиль) с морфингом.

Единица — высота головы (макушка→подбородок). Начало координат — середина линии глаз в фас.
yaw > 0 — нос смотрит вправо по кадру; pitch > 0 — взгляд вниз. Все контуры — гладкие сплайны
через опорные точки, без выпуклых оболочек; каждая черта нарисована отдельной формой.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np
import skia

from engine.ink import C, catmull, paint, mix
from v2.draw import (INK, P, fillp, op, shifted, crescent, stroke, clip_draw, lerp, lerp2, bez, qbez,
                     soft_shadow, hatch_in, glow)

NAMES = ["C", "SR", "TR", "BR", "KR", "JR", "LR", "NR", "B", "NL", "LL", "JL", "KL", "BL", "TL", "SL"]
SWAP = {n: (n[:-1] + ("L" if n[-1] == "R" else "R")) if len(n) == 2 else n for n in NAMES}

# --- контурные ключи (нос вправо) ------------------------------------------------------------
_FRONT_R = {"C": (0, -0.52), "SR": (0.262, -0.485), "TR": (0.348, -0.29), "BR": (0.362, 0.02), "KR": (0.332, 0.18),
            "JR": (0.262, 0.315), "LR": (0.172, 0.405), "NR": (0.072, 0.468), "B": (0, 0.48)}
FRONT = dict(_FRONT_R)
for n in list(_FRONT_R):
    if n[-1] == "R":
        FRONT[SWAP[n]] = (-_FRONT_R[n][0], _FRONT_R[n][1])
Q34 = {"C": (0.03, -0.525), "SR": (0.28, -0.48), "TR": (0.33, -0.27), "BR": (0.342, -0.0), "KR": (0.30, 0.175),
       "JR": (0.25, 0.315), "LR": (0.198, 0.405), "NR": (0.135, 0.468), "B": (0.068, 0.484), "NL": (-0.03, 0.466),
       "LL": (-0.15, 0.415), "JL": (-0.27, 0.32), "KL": (-0.425, 0.15), "BL": (-0.47, -0.02), "TL": (-0.455, -0.26),
       "SL": (-0.34, -0.46)}
PROF = {"C": (0.02, -0.52), "SR": (0.25, -0.462), "TR": (0.33, -0.28), "BR": (0.352, -0.06), "KR": (0.335, 0.20),
        "JR": (0.33, 0.32), "LR": (0.31, 0.405), "NR": (0.265, 0.462), "B": (0.165, 0.486), "NL": (0.04, 0.47),
        "LL": (-0.07, 0.425), "JL": (-0.13, 0.33), "KL": (-0.30, 0.19), "BL": (-0.445, 0.0), "TL": (-0.47, -0.22),
        "SL": (-0.36, -0.445)}
MID = (0.0, 0.07, 0.0)

# --- черты по ключам: глаза (x, y, сжатие), нос, рот, уши -----------------------------------------
FEAT = {
    0.0: dict(eR=(0.168, 0, 1.0), eL=(-0.168, 0, 1.0), nB=(0.0, -0.03), nT=(0.0, 0.168), nWn=(-0.058, 0.172),
              nWf=(0.058, 0.172), nN=(0.0, 0.19), m=(0.0, 0.292), mhn=0.112, mhf=0.112, earL=(-0.352, 0.045, 0.35),
              earR=(0.352, 0.045, 0.35)),
    0.5: dict(eR=(0.212, 0, 0.60), eL=(-0.08, 0, 1.0), nB=(0.118, -0.03), nT=(0.252, 0.168), nWn=(0.10, 0.176),
              nWf=(0.205, 0.18), nN=(0.215, 0.192), m=(0.14, 0.292), mhn=0.11, mhf=0.06, earL=(-0.30, 0.045, 1.0),
              earR=(0.36, 0.045, 0.0)),
    1.0: dict(eR=(0.272, 0, 0.40), eL=(0.0, 0, 0.0), nB=(0.335, -0.04), nT=(0.432, 0.17), nWn=(0.32, 0.17),
              nWf=(0.36, 0.18), nN=(0.37, 0.198), m=(0.325, 0.292), mhn=0.046, mhf=0.0, earL=(-0.06, 0.045, 1.0),
              earR=(0.0, 0.045, 0.0)),
}


@dataclass
class Look:
    name: str
    skin: str = "#E8B593"
    skin_sh: str = "#C98A6E"
    skin_hi: str = "#F6D2B6"
    blush: str = "#E58C7E"
    lip: str = "#C46A66"
    hair: str = "#211B2B"
    hair_sh: str = "#120E19"
    hair_hi: str = "#4C4361"
    iris: str = "#3A2418"
    brow: str = "#2A2028"
    # пропорции
    skull: float = 1.0
    cheek: float = 1.0
    jaw: float = 1.0
    chin: float = 1.0
    lower: float = 1.0          # длина нижней трети
    cheekfull: float = 0.0
    eye_w: float = 1.0
    eye_h: float = 1.0
    eye_tilt: float = 0.06
    eye_y: float = 0.0
    eye_gap: float = 1.0
    fold: str = "low"           # low / mono / hood / double
    lash: float = 0.0           # женские ресницы-«хвостик»
    nose_len: float = 1.0
    nose_w: float = 1.0
    bridge: float = 0.5
    mouth_w: float = 1.0
    lip_up: float = 1.0
    lip_lo: float = 1.0
    lip_tone: float = 0.55      # насколько губы отличаются от кожи
    brow_w: float = 1.0
    brow_arch: float = 0.5
    brow_y: float = 0.0
    ear: float = 1.0
    hair_style: str = "bun"
    earring: bool = False
    glasses: bool = False
    stubble: float = 0.0
    age: float = 0.0
    moustache: bool = False
    line: float = 1.0           # толщина пера
    blush_a: float = 1.0


@dataclass
class Expr:
    gx: float = 0.0     # взгляд -1..1 (в координатах головы)
    gy: float = 0.0
    target: tuple | None = None   # точка взгляда в кадре (перекрывает gx/gy)
    lid: float = 1.0
    lower: float = 0.0  # поднятие нижнего века (улыбка глазами, прищур)
    blink: float = 0.0
    brow_in: float = 0.0
    brow_out: float = 0.0
    knit: float = 0.0
    smile: float = 0.0
    asym: float = 0.0   # >0 — правый (по кадру) уголок выше
    open: float = 0.0
    wide: float = 0.0
    round: float = 0.0
    teeth: float = 0.0
    press: float = 0.0
    closed: float = 0.0  # м/б/п
    tuck: float = 0.0    # в/ф
    glasses_dy: float = 0.0
    blush: float = 0.0
    laugh: float = 0.0

    def but(self, **kw):
        return replace(self, **kw)


def _key_lerp(u):
    """u ∈ [0, 1] → (ключ0, ключ1, t)."""
    if u <= 0.5:
        return 0.0, 0.5, u / 0.5
    return 0.5, 1.0, (u - 0.5) / 0.5


def _contour_key(k):
    return {0.0: FRONT, 0.5: Q34, 1.0: PROF}[k]


GROUP = {"C": "skull", "SR": "skull", "SL": "skull", "TR": "skull", "TL": "skull", "BR": "cheek", "BL": "cheek",
         "KR": "cheek", "KL": "cheek", "JR": "jaw", "JL": "jaw", "LR": "jaw", "LL": "jaw", "NR": "chin", "NL": "chin", "B": "chin"}


class Head:
    def __init__(self, look: Look):
        self.L = look

    # ---------------------------------------------------------------- геометрия
    def contour(self, yaw, pitch=0.0, jaw_open=0.0):
        u = min(abs(yaw), 1.0)
        k0, k1, t = _key_lerp(u)
        A, B = _contour_key(k0), _contour_key(k1)
        mid = lerp(MID[int(k0 * 2)], MID[int(k1 * 2)], t)
        L = self.L
        out = {}
        for n in NAMES:
            x, y = lerp2(A[n], B[n], t)
            g = GROUP[n]
            m = {"skull": L.skull, "cheek": L.cheek, "jaw": L.jaw, "chin": L.chin}[g]
            x = mid + (x - mid) * m
            if n in ("KR", "KL"):
                x = mid + (x - mid) * (1 + 0.06 * L.cheekfull)
                y += 0.01 * L.cheekfull
            if y > 0.02:
                y = 0.02 + (y - 0.02) * L.lower
            # челюсть открывается
            if g in ("chin",):
                y += 0.048 * jaw_open
            elif n in ("LR", "LL"):
                y += 0.034 * jaw_open
            elif n in ("JR", "JL"):
                y += 0.012 * jaw_open
            # наклон: взгляд вниз — макушка больше, подбородок короче
            if pitch:
                if y < -0.2:
                    y -= 0.03 * pitch * (-y - 0.2) / 0.3
                elif y > 0.2:
                    y -= 0.05 * pitch * (y - 0.2) / 0.28
            out[n] = (x, y)
        if yaw < 0:
            out = {n: (-out[SWAP[n]][0], out[SWAP[n]][1]) for n in NAMES}
        return out

    def feats(self, yaw, pitch=0.0):
        u = min(abs(yaw), 1.0)
        k0, k1, t = _key_lerp(u)
        A, B = FEAT[k0], FEAT[k1]
        f = {}
        for key in A:
            a, b = A[key], B[key]
            if isinstance(a, tuple):
                f[key] = tuple(lerp(a[i], b[i], t) for i in range(len(a)))
            else:
                f[key] = lerp(a, b, t)
        L = self.L
        # индивидуальные смещения
        for e in ("eR", "eL"):
            x, y, s = f[e]
            mx = f["nB"][0]
            f[e] = (mx + (x - mx) * L.eye_gap, y + L.eye_y, s)
        nb, nt = f["nB"], f["nT"]
        f["nT"] = (nb[0] + (nt[0] - nb[0]) * L.nose_len, nb[1] + (nt[1] - nb[1]) * L.nose_len)
        for k in ("nWn", "nWf", "nN"):
            x, y = f[k]
            f[k] = (f["nT"][0] + (x - nt[0]) * L.nose_w, y + (f["nT"][1] - nt[1]))
        mx, my = f["m"]
        my = 0.02 + (my - 0.02) * L.lower
        f["m"] = (mx, my)
        f["mhn"] *= L.mouth_w
        f["mhf"] *= L.mouth_w
        if pitch:
            for k in ("eR", "eL"):
                x, y, s = f[k]
                f[k] = (x, y + 0.035 * pitch, s)
            for k in ("nB",):
                f[k] = (f[k][0], f[k][1] + 0.04 * pitch)
            for k in ("nT", "nWn", "nWf", "nN"):
                f[k] = (f[k][0], f[k][1] + 0.05 * pitch)
            f["m"] = (f["m"][0], f["m"][1] + 0.03 * pitch)
            for k in ("earL", "earR"):
                f[k] = (f[k][0], f[k][1] - 0.06 * pitch, f[k][2])
        if yaw < 0:
            g = dict(f)
            g["eR"], g["eL"] = (-f["eL"][0], f["eL"][1], f["eL"][2]), (-f["eR"][0], f["eR"][1], f["eR"][2])
            g["earR"], g["earL"] = (-f["earL"][0], f["earL"][1], f["earL"][2]), (-f["earR"][0], f["earR"][1], f["earR"][2])
            for k in ("nB", "nT", "nWn", "nWf", "nN", "m"):
                g[k] = (-f[k][0], f[k][1])
            g["mhn"], g["mhf"] = f["mhn"], f["mhf"]
            g["flip"] = True
            return g
        f["flip"] = False
        return f

    # ---------------------------------------------------------------- рисование
    def draw(self, cv, x, y, s, yaw=0.0, pitch=0.0, roll=0.0, e: Expr | None = None, light=(-0.7, -0.7),
             rim="#FF9E6B", rim_a=0.0, t=0.0, layer="all", lw=1.0, shade_a=1.0):
        """Рисует голову; возвращает словарь опорных точек в кадре (подбородок, уши, глаза…)."""
        e = e or Expr()
        L = self.L
        jaw = max(e.open * (1 - e.closed), e.laugh * 0.6)
        ct = self.contour(yaw, pitch, jaw)
        ft = self.feats(yaw, pitch)
        cv.save()
        cv.translate(x, y)
        cv.rotate(math.degrees(roll))
        cv.scale(s, s)
        self._s = s
        self._lw = lw * L.line / s   # 1 px пера в единицах головы
        pts = [ct[n] for n in NAMES]
        face = P(pts, True, True, 12)
        self._face = face
        self._ct, self._ft, self._yaw, self._pitch = ct, ft, yaw, pitch
        ctx = dict(ct=ct, ft=ft, yaw=yaw, pitch=pitch, t=t, e=e, face=face, light=light)
        if layer in ("all", "back"):
            self._hair_back(cv, ctx)
        if layer in ("all", "head"):
            self._ears(cv, ft, yaw, front=False)
            fillp(cv, face, L.skin)
            self._shade_face(cv, face, ct, ft, yaw, light, shade_a)
            self._stubble(cv, ctx)
            self._nose(cv, ft, yaw, e, light)
            self._mouth(cv, ft, yaw, e)
            self._cheeks(cv, ft, yaw, e)
            for side in ("R", "L"):
                self._eye(cv, ft, yaw, e, side, x, y, s, roll)
            for side in ("R", "L"):
                self._brow(cv, ft, yaw, e, side)
            self._age(cv, ft, yaw, e)
            self._hair_front(cv, ctx)
            self._ears(cv, ft, yaw, front=True)
            if L.glasses:
                self._glasses(cv, ft, yaw, e)
            stroke(cv, catmull(pts, True, 12), 3.2 * self._lw, INK, closed=True)
            # подбородок/челюсть — чуть плотнее
            low = [ct[n] for n in ("JR", "LR", "NR", "B", "NL", "LL", "JL")]
            stroke(cv, catmull(low, False, 10), 4.0 * self._lw, INK, profile=[(0, 0.2), (0.5, 1), (1, 0.2)])
            if rim_a > 0:
                rimp = crescent(face, -light[0] * -0.03, -light[1] * -0.03)
                rimp = crescent(face, light[0] * 0.035, light[1] * 0.035)
                fillp(cv, op(rimp, face, "and"), rim, rim_a)
        cv.restore()
        # опорные точки в кадре
        def tos(p):
            ca, sa = math.cos(roll), math.sin(roll)
            return (x + (p[0] * ca - p[1] * sa) * s, y + (p[0] * sa + p[1] * ca) * s)
        return dict(chin=tos(ct["B"]), jawL=tos(ct["JL"]), jawR=tos(ct["JR"]), earL=tos(ft["earL"][:2]),
                    earR=tos(ft["earR"][:2]), eyeL=tos(ft["eL"][:2]), eyeR=tos(ft["eR"][:2]), top=tos(ct["C"]),
                    mouth=tos(ft["m"]), nose=tos(ft["nT"]), neck=tos(((ct["JL"][0] + ct["JR"][0]) / 2 - 0.02 * yaw, 0.40)))

    # ---- светотень
    def _shade_face(self, cv, face, ct, ft, yaw, light, a=1.0):
        L = self.L
        lx, ly = light
        # основной объём: серп на теневой стороне
        sh = crescent(face, lx * 0.075 - yaw * 0.03, ly * 0.05)
        fillp(cv, sh, L.skin_sh, 0.55 * a)
        # под скулой / у виска (лёгкая плоскость)
        side = 1 if lx < 0 else -1
        k = ct["KR"] if side > 0 else ct["KL"]
        b = ct["BR"] if side > 0 else ct["BL"]
        plane = P([b, (b[0] - side * 0.07, b[1] + 0.06), (k[0] - side * 0.09, k[1] + 0.03), (k[0] - side * 0.02, k[1] + 0.09), k], True)
        clip_draw(cv, face, lambda: fillp(cv, plane, L.skin_sh, 0.18 * a))
        # блик на лбу и скуле со стороны света
        cx = ft["nB"][0]
        glow(cv, cx - side * 0.12, -0.30, 0.16, L.skin_hi, 0.35 * a)
        eyen = ft["eL"] if side > 0 else ft["eR"]
        glow(cv, eyen[0] - side * 0.02, 0.10, 0.09, L.skin_hi, 0.30 * a)

    # ---- уши
    def _ears(self, cv, ft, yaw, front):
        L = self.L
        for side in ("L", "R"):
            ex, ey, vis = ft["ear" + side]
            if vis < 0.2:
                continue
            is_front = vis > 0.6
            if is_front != front:
                continue
            sgn = -1 if side == "L" else 1            # ухо смотрит наружу
            sc = 0.21 * L.ear
            w = sc * (0.30 + 0.25 * vis)
            pts = [(0, -0.50), (0.55, -0.46), (0.85, -0.15), (0.78, 0.18), (0.45, 0.42), (0.12, 0.52), (-0.08, 0.36),
                   (-0.15, 0.1), (-0.12, -0.2)]
            pp = [(ex + sgn * px * w * 1.6, ey + py * sc) for px, py in pts]
            ear = P(pp, True)
            fillp(cv, ear, L.skin)
            inner = [(ex + sgn * px * w * 1.6, ey + py * sc) for px, py in [(0.12, -0.3), (0.5, -0.26), (0.6, 0.0), (0.42, 0.22), (0.2, 0.28)]]
            if vis > 0.5:
                fillp(cv, P(inner + [(ex + sgn * 0.08 * w, ey + 0.05 * sc)], True), L.skin_sh, 0.55)
                stroke(cv, inner, 1.8 * self._lw, INK)
            stroke(cv, catmull(pp, True, 8), 2.6 * self._lw, INK, closed=True)
            if L.earring and vis > 0.3:
                lx, ly = ex + sgn * 0.10 * w * 1.6, ey + 0.53 * sc
                cv.drawCircle(lx, ly + 0.018, 0.016, paint("#E2B24C"))
                pr = paint(INK)
                pr.setStyle(skia.Paint.kStroke_Style)
                pr.setStrokeWidth(1.4 * self._lw)
                cv.drawCircle(lx, ly + 0.018, 0.016, pr)
                cv.drawCircle(lx - 0.005, ly + 0.012, 0.005, paint("#FFF3C8"))

    # ---- глаза
    def _eye_geom(self, ft, side, e, yaw):
        L = self.L
        ex, ey, sx = ft["e" + side]
        if sx < 0.05:
            return None
        flip = ft["flip"]
        # внутренний угол — к носу
        inner = -1 if side == "R" else 1
        ew = 0.074 * L.eye_w
        eh = ew * 0.50 * L.eye_h
        open_ = max(0.0, e.lid) * (1 - e.blink)
        low = 1 - 0.55 * e.lower - 0.25 * e.laugh
        tilt = L.eye_tilt
        def X(u):
            return ex + (-inner) * u * ew * sx

        up = [(-1.0, 0.06), (-0.62, -0.70), (0.0, -1.0), (0.62, -0.72), (1.0, -0.10 - tilt)]
        lo = [(-1.0, 0.06), (-0.45, 0.55), (0.25, 0.62), (0.78, 0.30), (1.0, -0.10 - tilt)]
        closed_line = [(-1.0, 0.06), (-0.45, 0.42), (0.25, 0.48), (0.78, 0.22), (1.0, -0.10 - tilt)]
        upp, lop = [], []
        for (uu, vv), (_, vc), (_, vl) in zip(up, closed_line, lo):
            v_open = vv * open_ * (1.0 if vv < 0 else 1)
            v = lerp(vc, v_open, min(1, open_)) if open_ < 1 else vv * open_
            upp.append((X(uu), ey + v * eh))
        for uu, vv in lo:
            lop.append((X(uu), ey + vv * eh * low))
        return dict(ex=ex, ey=ey, ew=ew, eh=eh, sx=sx, inner=inner, up=upp, lo=lop, open=open_, X=X)

    def _eye(self, cv, ft, yaw, e, side, hx, hy, hs, roll):
        L = self.L
        g = self._eye_geom(ft, side, e, yaw)
        if g is None:
            return
        ex, ey, ew, eh, sx = g["ex"], g["ey"], g["ew"], g["eh"], g["sx"]
        upc = catmull(g["up"], False, 8)
        loc = catmull(g["lo"], False, 8)
        lw = self._lw
        # глазница: мягкая тень
        sock = P([(g["X"](-1.15), ey - eh * 0.2), (g["X"](-0.2), ey - eh * 2.1), (g["X"](1.2), ey - eh * 1.4), (g["X"](1.3), ey + eh * 0.3)], True)
        fillp(cv, sock, L.skin_sh, 0.16)
        if g["open"] > 0.08:
            scl = skia.Path()
            scl.moveTo(*upc[0])
            for q in upc[1:]:
                scl.lineTo(*q)
            for q in loc[::-1]:
                scl.lineTo(*q)
            scl.close()
            fillp(cv, scl, "#F7F1EA")
            # взгляд
            if e.target is not None:
                ca, sa = math.cos(-roll), math.sin(-roll)
                dx, dy = e.target[0] - (hx + ex * hs), e.target[1] - (hy + ey * hs)
                dx, dy = dx * ca - dy * sa, dx * sa + dy * ca
                gx = max(-1, min(1, dx / (0.75 * hs) - yaw * 0.9))
                gy = max(-1, min(1, dy / (0.9 * hs) - self._pitch * 0.5))
            else:
                gx, gy = e.gx, e.gy
            ir = ew * 0.50
            icx = ex + gx * ew * 0.48 * sx
            icy = ey + gy * eh * 0.55 + eh * 0.08
            def iris():
                irp = skia.Path()
                irp.addOval(skia.Rect.MakeXYWH(icx - ir * (0.55 + 0.45 * sx), icy - ir, 2 * ir * (0.55 + 0.45 * sx), 2 * ir))
                fillp(cv, irp, L.iris)
                fillp(cv, crescent(irp, -0.25 * ir, -0.3 * ir), mix(L.iris, "#000000", 0.35), 0.9)
                cv.drawOval(skia.Rect.MakeXYWH(icx - ir * 0.45 * (0.55 + 0.45 * sx), icy - ir * 0.45, ir * 0.9 * (0.55 + 0.45 * sx), ir * 0.9), paint("#0E0A0C"))
                # тень верхнего века на склере/радужке
                lidsh = skia.Path()
                lidsh.moveTo(*upc[0])
                for q in upc[1:]:
                    lidsh.lineTo(*q)
                for q in [(p[0], p[1] + eh * 0.45) for p in upc[::-1]]:
                    lidsh.lineTo(*q)
                lidsh.close()
                fillp(cv, lidsh, "#6B4A4A", 0.28)
                cv.drawCircle(icx - ir * 0.32, icy - ir * 0.38, ir * 0.24, paint("#FFFFFF", 0.95))
                cv.drawCircle(icx + ir * 0.30, icy + ir * 0.30, ir * 0.09, paint("#FFFFFF", 0.7))
            clip_draw(cv, scl, iris)
            # нижнее веко — тонкая линия (наружные 2/3)
            stroke(cv, loc[len(loc) // 3:], 1.5 * lw, mix(L.skin_sh, INK, 0.5), a=0.8)
        # ресничный край
        w0 = 4.6 * lw * (0.7 + 0.3 * sx)
        stroke(cv, upc, w0, INK, profile=[(0, 0.35), (0.25, 0.8), (0.75, 1.0), (1, 0.55)])
        if L.lash > 0 and g["open"] > 0.2:
            o = upc[-1]
            dirx = -g["inner"] * sx
            stroke(cv, [o, (o[0] + dirx * ew * 0.28 * L.lash, o[1] - eh * 0.45 * L.lash)], w0 * 0.8, INK, profile=[(0, 1), (1, 0.1)])
        # складка века
        if L.fold != "mono" or True:
            off = {"low": 0.30, "double": 0.55, "hood": 0.22, "mono": 0.18}[L.fold]
            a0 = {"low": 0.30, "double": 0.15, "hood": 0.25, "mono": 0.62}[L.fold]
            seg = [(p[0], p[1] - eh * (off + 0.35 * (1 - g["open"]) * 0)) for p in upc]
            n = len(seg)
            seg = seg[int(n * a0):]
            if L.fold == "hood":
                seg = [(p[0], p[1] + eh * 0.12 * (i / max(1, len(seg) - 1)) ** 2) for i, p in enumerate(seg)]
            stroke(cv, seg, 1.7 * lw, mix(L.skin_sh, INK, 0.45), a=0.85)
        # улыбка глазами — мешочек под нижним веком
        if e.lower + e.laugh > 0.25:
            k = min(1, (e.lower + e.laugh - 0.25) / 0.6)
            sm = [(p[0], p[1] + eh * 0.55) for p in loc[2:-3]]
            stroke(cv, sm, 1.4 * lw, mix(L.skin_sh, INK, 0.4), a=0.7 * k)

    # ---- брови
    def _brow(self, cv, ft, yaw, e, side):
        L = self.L
        ex, ey, sx = ft["e" + side]
        if sx < 0.05:
            return
        inner = -1 if side == "R" else 1
        ew = 0.074 * L.eye_w
        def X(u):
            return ex + (-inner) * u * ew * sx * 1.05
        by = ey - ew * 0.02 + L.brow_y
        ar = L.brow_arch
        kn = e.knit
        pts = [(X(-1.05 + 0.18 * kn), by - ew * (0.95 + 0.42 * e.brow_in - 0.18 * kn)),
               (X(-0.35), by - ew * (1.20 + 0.30 * e.brow_in + 0.10 * e.brow_out)),
               (X(0.35), by - ew * (1.22 + 0.25 * ar + 0.18 * e.brow_out + 0.08 * e.brow_in)),
               (X(1.25), by - ew * (0.92 + 0.28 * e.brow_out))]
        c = catmull(pts, False, 8)
        stroke(cv, c, ew * 0.34 * L.brow_w * (0.8 + 0.2 * sx), L.brow, profile=[(0, 0.75), (0.25, 1.0), (0.7, 0.75), (1, 0.12)])
        # волоски
        for i in range(5):
            q = c[2 + i * 3] if 2 + i * 3 < len(c) else c[-1]
            stroke(cv, [(q[0] - 0.004 * inner, q[1] + 0.008), (q[0] + 0.006 * -inner, q[1] - 0.006)], 0.9 * self._lw, L.brow, a=0.5)
        if kn > 0.2:
            mx = ft["nB"][0]
            stroke(cv, [(mx - 0.012, by - ew * 1.05), (mx - 0.008, by - ew * 0.75)], 1.2 * self._lw, mix(L.skin_sh, INK, 0.4), a=0.6 * kn)

    # ---- нос
    def _nose(self, cv, ft, yaw, e, light):
        L = self.L
        lw = self._lw
        u = min(1, abs(yaw))
        sg = -1 if ft["flip"] else 1
        nb, nt, wn, wf, nn = ft["nB"], ft["nT"], ft["nWn"], ft["nWf"], ft["nN"]
        skin_line = mix(L.skin_sh, INK, 0.55)
        # тень под носом
        sh = skia.Path()
        cx = nn[0] + sg * 0.01
        sh.addOval(skia.Rect.MakeXYWH(cx - 0.05 * L.nose_w, nn[1] + 0.006, 0.10 * L.nose_w, 0.034))
        fillp(cv, sh, L.skin_sh, 0.45)
        # теневая сторона носа (от света)
        lside = 1 if light[0] < 0 else -1
        if u < 0.35:
            side_x = nb[0] + lside * 0.028
            plane = P([(side_x - lside * 0.006, nb[1] + 0.02), (side_x + lside * 0.012, nb[1] + 0.09),
                       (nt[0] + lside * 0.048, nt[1] - 0.012), (nt[0] + lside * 0.02, nt[1] - 0.04), (nb[0] + lside * 0.01, nb[1] + 0.05)], True)
            fillp(cv, plane, L.skin_sh, 0.30)
            # линия спинки — только у кого выражена
            if L.bridge > 0.4:
                stroke(cv, [(side_x, nb[1] + 0.04), (side_x + lside * 0.008, nb[1] + 0.10), (nt[0] + lside * 0.04, nt[1] - 0.03)], 1.4 * lw, skin_line, a=0.55 * L.bridge)
        else:
            # силуэт спинки в ¾
            nb = lerp2(nb, nt, 0.32)
            ctrl = ((nb[0] + nt[0]) / 2 + sg * 0.012 * L.bridge, (nb[1] + nt[1]) / 2)
            line = qbez(nb, ctrl, (nt[0] - sg * 0.005, nt[1] - 0.012), 10)
            body = line + [(nt[0] - sg * 0.02, nt[1] + 0.02), (wn[0] + sg * 0.03, wn[1] + 0.005), (nb[0] - sg * 0.02, nb[1] + 0.06)]
            fillp(cv, P(body, True, False), L.skin)
            fillp(cv, P([nb, (nb[0] - sg * 0.025, nb[1] + 0.05), (wn[0] + sg * 0.02, wn[1] - 0.01), (nt[0] - sg * 0.025, nt[1] - 0.01)], True), L.skin_sh, 0.25 if sg * lside > 0 else 0.12)
            n_ = len(line)
            stroke(cv, line[: n_ // 2 + 1], 1.3 * lw, skin_line, a=0.45 * L.bridge + 0.15, profile=[(0, 0.2), (1, 1)])
            stroke(cv, line[n_ // 2:], 2.0 * lw, INK, profile=[(0, 0.2), (0.6, 0.8), (1, 1)])
        # кончик и крылья
        tip = [(nt[0] - 0.026 * L.nose_w, nt[1] + 0.006), (nt[0] - 0.012, nt[1] + 0.02), (nt[0] + 0.012, nt[1] + 0.02), (nt[0] + 0.026 * L.nose_w, nt[1] + 0.006)]
        if u < 0.35:
            stroke(cv, catmull(tip, False, 6), 1.8 * lw, skin_line, a=0.65)
            for w_, s_ in ((wn, -1), (wf, 1)):
                wing = [(w_[0] + s_ * 0.004, w_[1] - 0.03), (w_[0] + s_ * 0.016, w_[1] - 0.006), (w_[0] + s_ * 0.008, w_[1] + 0.016), (w_[0] - s_ * 0.012, w_[1] + 0.02)]
                stroke(cv, catmull(wing, False, 6), 2.0 * lw, INK, a=0.85)
            for s_ in (-1, 1):
                no = skia.Path()
                no.addOval(skia.Rect.MakeXYWH(nn[0] + s_ * 0.022 - 0.011, nn[1] - 0.008, 0.022, 0.011))
                fillp(cv, no, "#4A2A2A", 0.75)
        else:
            stroke(cv, [(nt[0] - sg * 0.004, nt[1] - 0.012), (nt[0] - sg * 0.004, nt[1] + 0.014), (nn[0], nn[1] + 0.004), (wn[0] + sg * 0.012, wn[1] + 0.012)], 2.0 * lw, INK)
            wing = [(wn[0] + sg * 0.004, wn[1] - 0.032), (wn[0] - sg * 0.014, wn[1] - 0.008), (wn[0] - sg * 0.006, wn[1] + 0.016), (wn[0] + sg * 0.014, wn[1] + 0.018)]
            stroke(cv, catmull(wing, False, 6), 2.0 * lw, INK)
            no = skia.Path()
            no.addOval(skia.Rect.MakeXYWH(wn[0] + sg * 0.018 - 0.01, wn[1] + 0.006, 0.02, 0.01))
            fillp(cv, no, "#4A2A2A", 0.75)

    # ---- рот
    def _mouth(self, cv, ft, yaw, e):
        L = self.L
        lw = self._lw
        mx, my = ft["m"]
        sg = -1 if ft["flip"] else 1
        hn, hf = ft["mhn"], ft["mhf"]
        hl, hr = (hn, hf) if sg > 0 else (hf, hn)
        o = e.open * (1 - e.closed) + 0.45 * e.laugh
        o = max(0.0, min(1.2, o))
        wide = e.wide - 0.55 * e.round + 0.25 * e.smile + 0.25 * e.laugh
        sm = e.smile + 0.5 * e.laugh
        kx = 1 + 0.22 * wide
        lcx, rcx = mx - hl * kx, mx + hr * kx
        lift = 0.034 * sm * (1 - 0.45 * min(1.0, o))
        lcy = my - lift - 0.016 * max(0, -e.asym)
        rcy = my - lift - 0.016 * max(0, e.asym)
        lcy += 0.01 * max(0, -sm)
        rcy += 0.01 * max(0, -sm)
        up_in = my - 0.004 - 0.010 * o - 0.006 * e.teeth
        lo_in = my + 0.004 + 0.075 * o * (1 - 0.3 * e.round)
        rnd = e.round
        midx = mx + (hr - hl) * 0.1
        if rnd > 0.1:
            lcx = lerp(lcx, midx - 0.03, rnd * 0.55)
            rcx = lerp(rcx, midx + 0.03, rnd * 0.55)
        if o > 0.04:
            up_in = min(up_in, (lcy + rcy) / 2 - 0.006)
        up_line = [(lcx, lcy), (lerp(lcx, midx, 0.5), up_in + 0.004 * sm), (midx, up_in), (lerp(rcx, midx, 0.5), up_in + 0.004 * sm), (rcx, rcy)]
        lo_line = [(lcx, lcy), (lerp(lcx, midx, 0.45), lo_in - 0.012 * sm), (midx, lo_in), (lerp(rcx, midx, 0.45), lo_in - 0.012 * sm), (rcx, rcy)]
        # тень под нижней губой
        lip_lo_h = 0.032 * L.lip_lo * (1 - 0.4 * e.press)
        shp = skia.Path()
        shp.addOval(skia.Rect.MakeXYWH(midx - 0.05, lo_in + lip_lo_h * 0.8, 0.10, 0.026))
        fillp(cv, shp, L.skin_sh, 0.45)
        lipc = mix(L.skin, L.lip, L.lip_tone)
        # верхняя губа (лук Купидона)
        top = min(my, up_in + 0.012) - 0.030 * L.lip_up * (1 - 0.35 * e.press) * (1 - 0.35 * min(1.0, o)) - 0.004 * e.teeth
        upper = [(lcx, lcy), (lerp(lcx, midx, 0.55), top + 0.004), (midx - 0.012, top), (midx, top + 0.007), (midx + 0.012, top),
                 (lerp(rcx, midx, 0.55), top + 0.004), (rcx, rcy)]
        up_shape = catmull(upper, False, 6) + catmull(up_line, False, 6)[::-1]
        fillp(cv, P(up_shape, True, False), mix(lipc, L.skin_sh, 0.25))
        lower = [(lcx, lcy), (lerp(lcx, midx, 0.45), lo_in + lip_lo_h * 0.85), (midx, lo_in + lip_lo_h), (lerp(rcx, midx, 0.45), lo_in + lip_lo_h * 0.85), (rcx, rcy)]
        lo_shape = catmull(lo_line, False, 6) + catmull(lower, False, 6)[::-1]
        fillp(cv, P(lo_shape, True, False), lipc)
        cv.drawOval(skia.Rect.MakeXYWH(midx - 0.022, lo_in + lip_lo_h * 0.25, 0.034, 0.010), paint("#FFFFFF", 0.22))
        if o > 0.04:
            inside = catmull(up_line, False, 6) + catmull(lo_line, False, 6)[::-1]
            ip = P(inside, True, False)
            fillp(cv, ip, "#3B1A24")
            def teeth():
                th = 0.022 + 0.01 * e.teeth
                fillp(cv, P([(lcx, up_in - 0.01), (rcx, up_in - 0.01), (rcx, up_in + th), (lcx, up_in + th)], True, False), "#F4EEE6")
                if o > 0.35:
                    tg = skia.Path()
                    tg.addOval(skia.Rect.MakeXYWH(midx - 0.05, lo_in - 0.03, 0.10, 0.06))
                    fillp(cv, tg, "#B5525A", 0.9)
            clip_draw(cv, ip, teeth)
            stroke(cv, catmull(up_line, False, 6), 2.4 * lw, INK, profile=[(0, 0.3), (0.5, 1), (1, 0.3)])
            stroke(cv, catmull(lo_line, False, 6), 1.6 * lw, INK, a=0.8, profile=[(0, 0.3), (0.5, 1), (1, 0.3)])
        else:
            if e.teeth > 0.3 or e.tuck > 0.3:
                fillp(cv, P([(lcx + 0.02, up_in), (rcx - 0.02, up_in), (rcx - 0.025, up_in + 0.012), (lcx + 0.025, up_in + 0.012)], True), "#F4EEE6")
            stroke(cv, catmull(up_line, False, 6), 2.6 * lw * (1 + 0.3 * e.press), INK, profile=[(0, 0.25), (0.3, 0.85), (0.5, 1), (0.7, 0.85), (1, 0.25)])
        # уголки
        for cx_, cy_, s_ in ((lcx, lcy, -1), (rcx, rcy, 1)):
            if o > 0.15:
                break
            k = max(0.0, sm) * 0.9 + 0.25
            stroke(cv, [(cx_ + s_ * 0.004, cy_ - 0.012 * k), (cx_ + s_ * 0.010, cy_ + 0.004)], 1.6 * lw, mix(L.skin_sh, INK, 0.5), a=0.7)
        if L.lip_tone > 0.5:
            stroke(cv, catmull(upper, False, 6)[2:-2], 1.0 * lw, mix(lipc, INK, 0.3), a=0.5)

    def _cheeks(self, cv, ft, yaw, e):
        L = self.L
        a = 0.20 + 0.25 * max(0, e.smile) + 0.4 * e.blush + 0.2 * e.laugh
        for side in ("R", "L"):
            ex, ey, sx = ft["e" + side]
            if sx < 0.2:
                continue
            inner = -1 if side == "R" else 1
            cx = ex - inner * 0.03 * sx
            cy = ey + 0.12 - 0.02 * max(0, e.smile)
            glow(cv, cx, cy, 0.085 * (0.6 + 0.4 * sx), L.blush, a * 0.7 * L.blush_a)
        # носогубная складка при улыбке
        k = max(0, e.smile + e.laugh * 0.8 - 0.25) + L.age * 0.6
        if k > 0.05:
            mx, my = ft["m"]
            for wkey, s_ in (("nWn", -1), ("nWf", 1)):
                w_ = ft[wkey]
                side_vis = (ft["eL"][2] if s_ < 0 else ft["eR"][2]) if not ft["flip"] else (ft["eR"][2] if s_ < 0 else ft["eL"][2])
                if side_vis < 0.5:
                    continue
                hw = ft["mhn"] if s_ < 0 else ft["mhf"]
                p0 = (w_[0] + s_ * 0.03, w_[1] + 0.01)
                p2 = (mx + s_ * (hw + 0.055 + 0.03 * e.laugh), my + 0.005)
                stroke(cv, qbez(p0, (p0[0] + s_ * 0.05, (p0[1] + p2[1]) / 2), p2, 8), 1.6 * self._lw, mix(L.skin_sh, INK, 0.4), a=min(0.5, k))

    def _age(self, cv, ft, yaw, e):
        L = self.L
        if L.age <= 0:
            return
        for side in ("R", "L"):
            ex, ey, sx = ft["e" + side]
            if sx < 0.4:
                continue
            inner = -1 if side == "R" else 1
            ox = ex - inner * 0.095 * sx
            for k in range(3):
                a0 = -0.5 + k * 0.45
                stroke(cv, [(ox, ey + a0 * 0.02), (ox - inner * 0.035 * sx, ey + a0 * 0.035 + 0.004)], 1.1 * self._lw, mix(L.skin_sh, INK, 0.35), a=0.5 * L.age * (0.6 + 0.5 * max(0, e.smile)))
            stroke(cv, [(ex - 0.03 * sx * -inner, ey + 0.052), (ex + 0.04 * sx * -inner, ey + 0.058)], 1.0 * self._lw, mix(L.skin_sh, INK, 0.3), a=0.4 * L.age)
        mx = ft["nB"][0]
        stroke(cv, [(mx - 0.12, -0.255), (mx, -0.262), (mx + 0.12, -0.255)], 1.0 * self._lw, mix(L.skin_sh, INK, 0.3), a=0.28 * L.age)

    def _glasses(self, cv, ft, yaw, e):
        L = self.L
        lw = self._lw
        frame = "#7A5A3A"
        centers = []
        for side in ("R", "L"):
            ex, ey, sx = ft["e" + side]
            if sx < 0.12:
                continue
            w, h = 0.112 * sx, 0.080
            cy = ey + 0.012 + e.glasses_dy
            cx = ex + (0.006 if side == "R" else -0.006) * sx
            lens = skia.Path()
            lens.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - w, cy - h * 0.55, 2 * w, h * 1.1), 0.06 * sx + 0.012, 0.045))
            fillp(cv, lens, "#DDEBF2", 0.06)
            pr = paint(frame)
            pr.setStyle(skia.Paint.kStroke_Style)
            pr.setStrokeWidth(1.5 * lw)
            cv.drawPath(lens, pr)
            centers.append((side, cx, cy, w, h))
        if len(centers) == 2:
            (_, x1, y1, w1, _), (_, x2, y2, w2, _) = centers
            a, b = (x1 - w1, y1 - 0.012), (x2 + w2, y2 - 0.012)
            stroke(cv, qbez(b, ((a[0] + b[0]) / 2, min(a[1], b[1]) - 0.02), a, 6), 2.0 * lw, frame)
        # дужка к видимому уху
        for side in ("L", "R"):
            ex_, ey_, vis = ft["ear" + side]
            if vis < 0.6:
                continue
            near = [c for c in centers if (c[1] < ft["nB"][0]) == (ex_ < ft["nB"][0])]
            if near:
                _, cx, cy, w, h = near[0]
                edge = cx - w if ex_ < cx else cx + w
                stroke(cv, [(edge, cy - h * 0.25), ((edge + ex_) / 2, cy - h * 0.32), (ex_, ey_ - 0.04)], 2.0 * lw, frame)

    def _stubble(self, cv, ctx):
        L = self.L
        if L.stubble <= 0:
            return
        ct, ft = ctx["ct"], ctx["ft"]
        mx, my = ft["m"]
        reg = P([(ct["KL"][0] * 0.95 + mx * 0.05, 0.27), (ct["KL"][0] * 0.8 + mx * 0.2, 0.25), (mx - 0.06, my - 0.045), (mx, my - 0.05), (mx + 0.06, my - 0.045),
                 (ct["KR"][0] * 0.8 + mx * 0.2, 0.25), (ct["KR"][0] * 0.95 + mx * 0.05, 0.27), ct["JR"], ct["LR"], ct["NR"], ct["B"], ct["NL"], ct["LL"], ct["JL"]], True)
        reg = op(reg, ctx["face"], "and")
        # не на губах
        pz = paint(mix(L.skin, L.hair, 0.4), 0.30 * L.stubble)
        pz.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.02 * self._s))
        cv.save(); cv.clipPath(ctx["face"], skia.ClipOp.kIntersect, True); cv.drawPath(reg, pz); cv.restore()
        rng = np.random.default_rng(7)
        b = reg.getBounds()
        pts = rng.random((150, 2))
        pp = paint(L.hair, 0.35 * L.stubble)
        for px, py in pts:
            X, Y = b.left() + px * b.width(), b.top() + py * b.height()
            if reg.contains(X, Y) and not (abs(X - mx) < ft["mhn"] * 0.9 and abs(Y - my) < 0.028):
                cv.drawCircle(X, Y, 0.0022, pp)

    # ---------------------------------------------------------------- волосы
    def _shell(self, ct, names, vol, top_extra=0.0, c0=(0.0, 0.02)):
        out = []
        for n in names:
            x, y = ct[n]
            dx, dy = x - c0[0], y - c0[1]
            d = math.hypot(dx, dy) or 1
            k = vol + top_extra * max(0, -dy / d) ** 2
            out.append((x + dx / d * k, y + dy / d * k))
        return out

    def side_names(self, yaw, low_near=True):
        """Имена контура для шапки волос: ближняя сторона — до затылка, дальняя — до виска."""
        if yaw > 0.15:
            left = (["KL"] if (low_near and yaw > 0.32) else []) + ["BL", "TL", "SL"]
            right = ["SR", "TR"] + (["BR"] if yaw < 0.3 else [])
        elif yaw < -0.15:
            left = (["BL"] if yaw > -0.3 else []) + ["TL", "SL"]
            right = ["SR", "TR", "BR"] + (["KR"] if (low_near and yaw < -0.32) else [])
        else:
            left, right = ["BL", "TL", "SL"], ["SR", "TR", "BR"]
        return left + ["C"] + right

    def ear_pass(self, hl, ctx):
        """Кромка волос проходит за ближним ухом к затылку."""
        yaw = ctx["yaw"]
        ft = ctx["ft"]
        if yaw > 0.32:
            ex, ey, _ = ft["earL"]
            return hl + [(ex + 0.03, ey - 0.06), (ex - 0.02, ey + 0.08)]
        if yaw < -0.32:
            ex, ey, _ = ft["earR"]
            return [(ex - 0.02, ey + 0.08), (ex - 0.03, ey - 0.06)] + hl
        return hl

    def surf(self, p, ct=None):
        """Точка поверхности головы, заданная в фас → текущий ракурс (цилиндрическое приближение)."""
        yaw = self._yaw
        x, y = p
        th = yaw * math.pi / 2 * 0.82
        wf = 0.355
        phi = math.asin(max(-1, min(1, x / wf)))
        psi = phi + th
        mid = ((self._ct["TR"][0] + self._ct["TL"][0]) / 2) if y < -0.1 else ((self._ct["BR"][0] + self._ct["BL"][0]) / 2)
        half = ((self._ct["TR"][0] - self._ct["TL"][0]) / 2) if y < -0.1 else ((self._ct["BR"][0] - self._ct["BL"][0]) / 2)
        return (mid + half * math.sin(psi), y), math.cos(psi)

    def _hair_back(self, cv, ctx):
        st = self.L.hair_style
        fn = getattr(self, "_hb_" + st, None)
        if fn:
            fn(cv, ctx)

    def _hair_front(self, cv, ctx):
        st = self.L.hair_style
        fn = getattr(self, "_hf_" + st, None)
        if fn:
            fn(cv, ctx)

    def _hair_mass(self, cv, ctx, shell, hairline, light_cut=0.04, strands=None, seed=1):
        L = self.L
        poly = shell + hairline
        path = P(poly, True, True, 10)
        fillp(cv, path, L.hair)
        lx, ly = ctx["light"]
        hi = op(path, shifted(path, -lx * light_cut, -ly * light_cut), "diff")
        hi = op(path, hi, "diff")
        band = op(path, shifted(path, lx * 0.05, ly * 0.05), "diff")
        fillp(cv, band, L.hair_hi, 0.55)
        dark = crescent(path, lx * 0.05, ly * 0.04)
        fillp(cv, dark, L.hair_sh, 0.5)
        if strands:
            def dr():
                for s_ in strands:
                    stroke(cv, s_, 1.3 * self._lw, L.hair_sh, a=0.7)
                    stroke(cv, [(q[0] - lx * 0.006, q[1] - ly * 0.006) for q in s_], 1.0 * self._lw, L.hair_hi, a=0.35)
            clip_draw(cv, path, dr)
        stroke(cv, catmull(poly, True, 10), 3.0 * self._lw, INK, closed=True)
        return path

    def _tufts(self, pts, depth, every=3):
        """Неровная кромка: короткие пряди, чередующиеся выступы между опорными точками."""
        dense = catmull(pts, False, 4)
        out = []
        for i, q in enumerate(dense):
            if 0 < i < len(dense) - 1 and i % every == 0:
                a, b = dense[i - 1], dense[i + 1]
                nx, ny = -(b[1] - a[1]), (b[0] - a[0])
                d = math.hypot(nx, ny) or 1
                k = depth * (0.6 + 0.4 * math.sin(i * 2.3))
                out.append((q[0] + nx / d * k, q[1] + ny / d * k))
            else:
                out.append(q)
        return out

    def _trim_far(self, pts, yaw):
        """На дальней стороне в ¾ кромка начинается от виска, не со скулы."""
        if yaw > 0.25:
            return [p for p in pts if not (p[0] > 0.2 and p[1] > -0.16)]
        if yaw < -0.25:
            return [p for p in pts if not (p[0] < -0.2 and p[1] > -0.16)]
        return pts

    def _hairline(self, pts):
        out = []
        for p in pts:
            q, vis = self.surf(p)
            out.append(q)
        return out

    # --- Айдана: боковой пробор, пучок, пряди у виска и за ухом
    def _hb_bun(self, cv, ctx):
        L = self.L
        yaw = ctx["yaw"]
        th = yaw * math.pi / 2
        bx = -0.33 * math.sin(th)
        by = -0.43 - 0.02 * ctx["pitch"]
        r = 0.165
        bun = skia.Path()
        bun.addOval(skia.Rect.MakeXYWH(bx - r * (0.95 - 0.1 * abs(math.sin(th))), by - r * 0.82, 2 * r * (0.95 - 0.1 * abs(math.sin(th))), r * 1.64))
        fillp(cv, bun, L.hair)
        fillp(cv, crescent(bun, ctx["light"][0] * 0.04, ctx["light"][1] * 0.04), L.hair_sh, 0.6)
        def sp():
            for k in range(5):
                a0 = k * 1.25
                pts = [(bx + math.cos(a0 + j * 0.35) * r * (0.85 - j * 0.09), by + math.sin(a0 + j * 0.35) * r * 0.7 * (0.85 - j * 0.09)) for j in range(8)]
                stroke(cv, pts, 1.2 * self._lw, L.hair_hi, a=0.45)
        clip_draw(cv, bun, sp)
        stroke(cv, catmull([(bx + math.cos(a) * r * 0.95, by + math.sin(a) * r * 0.82) for a in np.linspace(0, 2 * math.pi, 18)[:-1]], True, 6), 2.8 * self._lw, INK, closed=True)
        # мягкая резинка
        stroke(cv, [(bx - r * 0.6, by + r * 0.62), (bx, by + r * 0.78), (bx + r * 0.6, by + r * 0.62)], 3 * self._lw, mix(L.hair, "#C65D54", 0.35))

    def _hf_bun(self, cv, ctx):
        ct = ctx["ct"]
        yaw = ctx["yaw"]
        shell = self._shell(ct, self.side_names(yaw), 0.022, 0.03)
        hl_front = [(0.345, -0.03), (0.33, -0.17), (0.25, -0.29), (0.12, -0.33), (-0.07, -0.372), (-0.20, -0.33), (-0.30, -0.22), (-0.338, -0.04)]
        hl = self.ear_pass(self._tufts(self._hairline(self._trim_far(hl_front, yaw)), 0.008, 4), ctx)
        # пробор
        part, _ = self.surf((-0.07, -0.372))
        strands = []
        for k in range(9):
            tt = k / 8
            a, _ = self.surf((lerp(-0.30, 0.33, tt), lerp(-0.2, -0.2, tt) - 0.12 * math.sin(tt * math.pi)))
            strands.append(qbez(part, ((part[0] + a[0]) / 2, part[1] - 0.06), (a[0] + (a[0] - part[0]) * 0.4, a[1] + 0.05), 10))
        for k in range(5):
            strands.append(qbez(part, (part[0] - 0.05 * k, part[1] - 0.12), (-0.20 - 0.06 * k, -0.48), 8))
        self._hair_mass(cv, ctx, shell, hl, strands=strands)
        L = self.L
        stroke(cv, [part, (part[0] - 0.02, part[1] - 0.10)], 1.6 * self._lw, mix(L.hair, L.skin, 0.45))
        # пряди: у виска (слева по кадру) и за ухом (справа)
        t = ctx["t"]
        sway = 0.006 * math.sin(t * 2.1)
        for p0, p1, p2, vis_side in (((-0.30, -0.20), (-0.36, -0.02), (-0.335 + sway, 0.16), -1), ((0.31, -0.19), (0.35, -0.08), (0.37, 0.0), 1)):
            a, va = self.surf(p0)
            b, vb = self.surf(p1)
            c, vc = self.surf(p2)
            if min(va, vc) < -0.05:
                continue
            stroke(cv, qbez(a, b, c, 10), 2.6 * self._lw, L.hair, profile=[(0, 1), (1, 0.15)])
            stroke(cv, qbez((a[0] + 0.012, a[1]), (b[0] + 0.012, b[1]), (c[0] + 0.008, c[1] - 0.02), 10), 1.4 * self._lw, L.hair, profile=[(0, 1), (1, 0.1)])

    # --- Азамат: короткая стрижка с направлением, виски
    def _hf_short(self, cv, ctx):
        ct = ctx["ct"]
        L = self.L
        yaw = ctx["yaw"]
        shell = self._shell(ct, self.side_names(yaw), 0.018, 0.07)
        # хохолок: верхний контур с прядями
        tufts = []
        for i, q in enumerate(shell):
            tufts.append(q)
        hl_front = [(0.34, -0.02), (0.335, -0.20), (0.28, -0.29), (0.15, -0.335), (0.0, -0.35), (-0.16, -0.338), (-0.29, -0.28), (-0.335, -0.19), (-0.34, -0.02)]
        hl = self._hairline(self._trim_far(hl_front, yaw))
        hl = self.ear_pass(self._tufts(hl, 0.007, 2), ctx)
        tufts = self._tufts(tufts, 0.018, 3)
        strands = []
        for k in range(14):
            tt = k / 9
            tt = k / 13
            a, _ = self.surf((lerp(-0.32, 0.32, tt), -0.30 + 0.04 * abs(tt - 0.5)))
            j = math.sin(k * 7.1) * 0.02
            strands.append(qbez(a, (a[0] + 0.03 + j, a[1] - 0.09), (a[0] + 0.12 - 0.07 * tt + j, a[1] - 0.20), 8))
        path = self._hair_mass(cv, ctx, tufts, hl, strands=strands, light_cut=0.05)
        # пряди-«перья» поверх силуэта
        for k in range(4):
            q = shell[2 + k]
            stroke(cv, [(q[0] - 0.02, q[1] + 0.03), (q[0] + 0.02, q[1] - 0.012), (q[0] + 0.05, q[1] - 0.005)], 2.2 * self._lw, INK, profile=[(0, 0.2), (0.5, 1), (1, 0.1)])

    # --- Айгүл эже: седые пряди, низкий пучок, мягкая волна
    def _hb_aigul(self, cv, ctx):
        L = self.L
        yaw = ctx["yaw"]
        th = yaw * math.pi / 2
        bx = -0.30 * math.sin(th)
        by = 0.12
        r = 0.14
        if abs(math.sin(th)) < 0.25:
            return
        bun = skia.Path()
        bun.addOval(skia.Rect.MakeXYWH(bx - r, by - r * 0.8, 2 * r, r * 1.6))
        fillp(cv, bun, L.hair)
        def sp():
            for k in range(6):
                stroke(cv, [(bx - r + k * 0.045, by - r * 0.6), (bx - r * 0.5 + k * 0.04, by + r * 0.6)], 1.2 * self._lw, L.hair_hi, a=0.6)
        clip_draw(cv, bun, sp)
        stroke(cv, catmull([(bx + math.cos(a) * r, by + math.sin(a) * r * 0.8) for a in np.linspace(0, 2 * math.pi, 16)[:-1]], True, 6), 2.6 * self._lw, INK, closed=True)

    def _hf_aigul(self, cv, ctx):
        ct = ctx["ct"]
        L = self.L
        yaw = ctx["yaw"]
        shell = self._shell(ct, self.side_names(yaw), 0.03, 0.025)
        hl_front = [(0.35, 0.03), (0.345, -0.12), (0.29, -0.25), (0.16, -0.31), (0.03, -0.345), (-0.08, -0.33), (-0.22, -0.30), (-0.32, -0.20), (-0.35, -0.04), (-0.352, 0.04)]
        hl = self.ear_pass(self._hairline(self._trim_far(hl_front, yaw)), ctx)
        part, _ = self.surf((0.03, -0.345))
        strands = []
        for k in range(10):
            tt = k / 9
            a, _ = self.surf((lerp(-0.35, 0.35, tt), -0.05 - 0.2 * math.sin(tt * math.pi)))
            strands.append(qbez(part, ((part[0] + a[0]) / 2 + 0.03 * (tt - 0.5), part[1] - 0.05), a, 10))
        self._hair_mass(cv, ctx, shell, hl, strands=strands)
        # серебристые пряди
        for k, tt in enumerate((0.12, 0.3, 0.62, 0.85)):
            a, _ = self.surf((lerp(-0.35, 0.35, tt), -0.08 - 0.18 * math.sin(tt * math.pi)))
            stroke(cv, qbez((part[0], part[1] + 0.005), ((part[0] + a[0]) / 2, part[1] - 0.045), a, 10), 2.2 * self._lw, "#D9D6DE", a=0.85)

    # --- муж: седая короткая стрижка, залысины
    def _hf_grey(self, cv, ctx):
        ct = ctx["ct"]
        yaw = ctx["yaw"]
        shell = self._shell(ct, self.side_names(yaw), 0.014, 0.025)
        hl_front = [(0.34, -0.06), (0.33, -0.26), (0.22, -0.36), (0.10, -0.40), (0.0, -0.405), (-0.10, -0.40), (-0.22, -0.36), (-0.33, -0.26), (-0.34, -0.06)]
        hl = self.ear_pass(self._hairline(self._trim_far(hl_front, yaw)), ctx)
        strands = []
        for k in range(8):
            a, _ = self.surf((lerp(-0.3, 0.3, k / 7), -0.39))
            strands.append(qbez(a, (a[0] + 0.02, a[1] - 0.05), (a[0] + 0.03, a[1] - 0.10), 6))
        self._hair_mass(cv, ctx, shell, hl, strands=strands)
        L = self.L
        if L.moustache:
            ft = ctx["ft"]
            mx, my = ft["m"]
            hw = (ft["mhn"] + ft["mhf"]) / 2
            mp = P([(mx - hw * 1.05, my - 0.004), (mx - hw * 0.6, my - 0.05), (mx, my - 0.058), (mx + hw * 0.6, my - 0.05), (mx + hw * 1.05, my - 0.004),
                    (mx + hw * 0.5, my - 0.022), (mx, my - 0.028), (mx - hw * 0.5, my - 0.022)], True)
            fillp(cv, mp, "#B9B4BC")
            stroke(cv, catmull([(mx - hw * 1.05, my - 0.004), (mx - hw * 0.6, my - 0.05), (mx, my - 0.058), (mx + hw * 0.6, my - 0.05), (mx + hw * 1.05, my - 0.004)], False, 6), 2.0 * self._lw, INK)

    # --- дочь: длинные прямые волосы, прямой пробор
    def _hb_long(self, cv, ctx):
        L = self.L
        ct = ctx["ct"]
        back = self._shell(ct, ["KL", "BL", "TL", "SL", "C", "SR", "TR", "BR", "KR"], 0.03, 0.02)
        poly = [(back[0][0] + 0.03, 0.78)] + back + [(back[-1][0] - 0.03, 0.78)]
        path = P(poly, True)
        fillp(cv, path, mix(L.hair, "#000000", 0.15))
        stroke(cv, catmull(poly, True, 8), 3 * self._lw, INK, closed=True)

    def _hf_long(self, cv, ctx):
        ct = ctx["ct"]
        L = self.L
        shell = self._shell(ct, ["KL", "BL", "TL", "SL", "C", "SR", "TR", "BR", "KR"], 0.035, 0.02)
        shell = [(shell[0][0], 0.42)] + shell + [(shell[-1][0], 0.42)]
        hl_front = [(0.335, 0.42), (0.338, 0.1), (0.30, -0.18), (0.12, -0.32), (0.0, -0.355), (-0.12, -0.32), (-0.30, -0.18), (-0.338, 0.1), (-0.335, 0.42)]
        hl = self._hairline(hl_front)
        # пряди закрывают уши
        part, _ = self.surf((0.0, -0.355))
        strands = [qbez(part, (lerp(part[0], s_ * 0.3, 0.5), -0.36), (s_ * 0.36, 0.40), 12) for s_ in (-0.95, -0.8, -0.6, 0.6, 0.8, 0.95)]
        self._hair_mass(cv, ctx, shell, hl, strands=strands)

    # --- гостья: платок
    def _hb_scarf(self, cv, ctx):
        ct = ctx["ct"]
        L = self.L
        back = self._shell(ct, ["KL", "BL", "TL", "SL", "C", "SR", "TR", "BR", "KR"], 0.06, 0.03)
        poly = [(back[0][0] + 0.05, 0.72)] + back + [(back[-1][0] - 0.05, 0.72)]
        path = P(poly, True)
        fillp(cv, path, L.hair)
        fillp(cv, crescent(path, ctx["light"][0] * 0.05, ctx["light"][1] * 0.04), L.hair_sh, 0.55)
        stroke(cv, catmull(poly, True, 8), 3 * self._lw, INK, closed=True)

    def _hf_scarf(self, cv, ctx):
        ct = ctx["ct"]
        L = self.L
        shell = self._shell(ct, ["KL", "BL", "TL", "SL", "C", "SR", "TR", "BR", "KR"], 0.06, 0.03)
        hl_front = [(0.30, 0.30), (0.33, 0.05), (0.33, -0.16), (0.22, -0.31), (0.0, -0.37), (-0.22, -0.31), (-0.33, -0.16), (-0.33, 0.05), (-0.30, 0.30)]
        hl = self._hairline(hl_front)
        shell = [(shell[0][0] + 0.02, 0.36)] + shell + [(shell[-1][0] - 0.02, 0.36)]
        hl = [(hl[0][0], 0.36)] + hl + [(hl[-1][0], 0.36)]
        folds = [qbez((lerp(-0.3, 0.3, k / 4), -0.45), (lerp(-0.35, 0.35, k / 4), -0.2), (lerp(-0.42, 0.42, k / 4), 0.3), 8) for k in range(5)]
        self._hair_mass(cv, ctx, shell, hl, strands=folds)
        # кромка платка с тонкой полосой
        stroke(cv, catmull(hl, False, 8), 3.4 * self._lw, mix(L.hair, "#FFFFFF", 0.45), a=0.9)
