"""Риг головы 2.5D.

Черты (глаза, брови, нос, губы, уши, линия волос) заданы точками на 3D-поверхности головы
и проецируются для каждого ракурса. Силуэт = выпуклая оболочка черепа и челюсти ∪ профиль
носа/губ/подбородка. Отсюда — правильный перелом формы при повороте через ¾ к профилю,
открывание челюсти, сокращение век, подъём щёк при улыбке.

Единица — высота головы (макушка → подбородок ≈ 1). Ось y вниз, z — к зрителю.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import skia

from engine.ink import C, INK, catmull, fill, hatch, ink_line, mix, outline_path, paint, path_from


# ------------------------------------------------------------------ 3D
def rot(points, yaw, pitch, roll=0.0):
    """yaw: + поворот головы к правому краю кадра (зритель видит её левую щёку)."""
    P = np.asarray(points, float).reshape(-1, 3)
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x = P[:, 0] * cy + P[:, 2] * sy
    z = -P[:, 0] * sy + P[:, 2] * cy
    y = P[:, 1] * cp - z * sp
    z2 = P[:, 1] * sp + z * cp
    return np.stack([x, y, z2], axis=1)


def hull2d(pts):
    pts = sorted(set(map(tuple, np.round(pts, 5))))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def resample_closed(poly, n=48):
    arr = np.array(poly + [poly[0]], float)
    seg = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    L = s[-1]
    out = []
    for i in range(n):
        d = L * i / n
        k = np.searchsorted(s, d, side="right") - 1
        k = min(k, len(seg) - 1)
        u = (d - s[k]) / (seg[k] + 1e-9)
        out.append(tuple(arr[k] + (arr[k + 1] - arr[k]) * u))
    return out


def _ellipsoid(c, r, nu=22, nv=14, vmin=0.0, vmax=1.0):
    pts = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv + 1):
            b = math.pi * (vmin + (vmax - vmin) * j / nv)
            pts.append((c[0] + r[0] * math.sin(b) * math.cos(a), c[1] - r[1] * math.cos(b), c[2] + r[2] * math.sin(b) * math.sin(a)))
    return pts


# ------------------------------------------------------------------ параметры
@dataclass
class Face:
    yaw: float = 0.0          # рад
    pitch: float = 0.0        # рад, + вниз (кивок)
    roll: float = 0.0         # град, наклон головы
    gaze: tuple = (0.0, 0.0)  # взгляд: x [-1..1] к краям глаза, y [-1..1] вверх/вниз
    blink: float = 0.0        # 0..1
    lid: float = 0.12         # базовое прикрытие век (сонливость/спокойствие)
    lid_low: float = 0.0      # подъём нижнего века (прищур, улыбка)
    brow_l: float = 0.0       # подъём брови (лево кадра), -1..1
    brow_r: float = 0.0
    furrow: float = 0.0       # сведение бровей
    mouth_open: float = 0.0   # 0..1
    mouth_wide: float = 0.0   # -1 (о/у) .. 1 (и)
    smile: float = 0.0        # -0.6..1
    mouth_shift: float = 0.0  # асимметрия (полуулыбка)
    cheek: float = 0.0        # подъём щёк
    squash: float = 0.0       # растяжение/сжатие головы (кадр реакции)


@dataclass
class Design:
    name: str
    skin: str = "#E8B596"
    skin_sh: str = "#C98A72"
    blush: str = "#E39A8A"
    lip: str = "#B8616A"
    lip_dk: str = "#6E2F3E"
    iris: str = "#3B2418"
    sclera: str = "#FBF5EC"
    hair: str = "#1F1A26"
    hair_hl: str = "#3C3550"
    brow: str = "#221B26"
    face_w: float = 1.0       # ширина лица
    jaw_w: float = 1.0        # ширина челюсти
    chin: float = 1.0         # длина подбородка
    nose_len: float = 1.0
    nose_w: float = 1.0
    nose_tip: float = 1.0     # «картошка»
    nose_bridge: float = 1.0  # горбинка / прямота
    eye_w: float = 1.0
    eye_h: float = 1.0
    eye_tilt: float = 0.0     # приподнятые внешние уголки
    eye_gap: float = 1.0
    lash: float = 1.0
    brow_thick: float = 1.0
    brow_arch: float = 1.0
    lips_full: float = 1.0
    mouth_w: float = 1.0
    ear: float = 1.0
    hair_style: str = "bun"   # bun | short | low_bun | grey_bun
    strand: bool = False
    earring: str | None = None
    glasses: dict | None = None
    stubble: float = 0.0
    age_lines: float = 0.0
    line_w: float = 1.0
    seed: int = 11


# ------------------------------------------------------------------ голова
class Head:
    def __init__(self, d: Design):
        self.d = d
        fw, jw, ch = d.face_w, d.jaw_w, d.chin
        cran = _ellipsoid((0, -0.10, -0.03), (0.335 * fw, 0.375, 0.37), vmin=0.0, vmax=0.62)
        back = _ellipsoid((0, -0.06, -0.05), (0.33 * fw, 0.33, 0.36), vmin=0.35, vmax=0.8)
        jaw = []
        for s in (-1, 1):
            jaw += [(s * 0.305 * fw, 0.02, 0.10), (s * 0.29 * fw, 0.12, 0.10), (s * 0.255 * jw, 0.26, 0.04),
                    (s * 0.23 * jw, 0.33, 0.02), (s * 0.19 * jw, 0.41, 0.09), (s * 0.12 * jw, 0.48 * ch, 0.16),
                    (s * 0.055, 0.525 * ch, 0.20), (s * 0.25 * fw, 0.20, 0.17), (s * 0.20 * jw, 0.32, 0.20),
                    (s * 0.30 * fw, 0.10, -0.08), (s * 0.27 * jw, 0.28, -0.10), (s * 0.22 * jw, 0.38, -0.04)]
        jaw += [(0, 0.535 * ch, 0.205), (0, 0.50 * ch, 0.235)]
        self.skull = np.array(cran + back, float)
        self.jaw = np.array(jaw, float)
        self.jaw_low = np.array([p[1] > 0.30 for p in jaw])

    # --- проекция ---------------------------------------------------------
    def P(self, pts, f: Face):
        return rot(pts, f.yaw, f.pitch)

    def surf_pt(self, u, v, f: Face, theta, y0, z0, r=0.34):
        """Точка на «лицевой» поверхности: theta — азимут на голове (рад), (u, v) — смещения."""
        a = theta + u / r
        return (r * math.sin(a), y0 + v, z0 - r + r * math.cos(a))

    # --- основной рисунок ------------------------------------------------
    def draw(self, cv: skia.Canvas, x, y, s, f: Face, light=(-0.6, -0.8), rim=None, t=0.0,
             strand_off=0.0, sat=1.0):
        """Нарисовать голову: (x, y) — центр между глаз на экране, s — пикселей на единицу."""
        d = self.d
        cv.save()
        cv.translate(x, y)
        cv.rotate(f.roll)
        sq = 1 + f.squash
        cv.scale(s / sq ** 0.5, s * sq)
        lw = 0.0062 * d.line_w  # толщина линии в единицах головы
        self._lw = lw

        jaw = self.jaw.copy()
        jaw[self.jaw_low, 1] += f.mouth_open * 0.055
        Ps = self.P(self.skull, f)
        Pj = self.P(jaw, f)
        face_pts = np.vstack([Ps[:, :2], Pj[:, :2]])
        hull = hull2d(face_pts)
        hull = resample_closed(hull, 64)
        face_path = path_from(hull, closed=True, smooth=True, steps=3)

        prof_path = self._profile(f)
        if prof_path is not None:
            u = skia.Op(face_path, prof_path, skia.PathOp.kUnion_PathOp)
            if u is not None:
                face_path = u

        facing = math.cos(f.yaw)
        side = 1 if f.yaw >= 0 else -1  # видимая щека

        # --- волосы сзади
        self._hair_back(cv, f)

        # --- кожа
        fill(cv, face_path, d.skin)
        # ступень тени со стороны от света
        lx, ly = light
        off = (lx * 0.10, ly * 0.10)
        cv.save()
        cv.clipPath(face_path, skia.ClipOp.kIntersect, True)
        lit = skia.Path(face_path)
        lit.offset(-off[0] * -1, -off[1] * -1)
        sh = skia.Op(face_path, lit, skia.PathOp.kDifference_PathOp)
        if sh is not None:
            cv.drawPath(sh, paint(d.skin_sh, 0.9))
        # тень под подбородком/челюстью на шее и в основании
        self._cheeks(cv, f)
        cv.restore()

        # глаза и брови
        eyes = []
        for es in (-1, 1):
            eyes.append(self._eye(cv, f, es, t))
        for es in (-1, 1):
            self._brow(cv, f, es)

        # нос, рот
        self._nose(cv, f)
        self._mouth(cv, f)

        if d.stubble > 0:
            self._stubble(cv, f, face_path)
        if d.age_lines > 0:
            self._age(cv, f)

        # контур лица
        outline_path(cv, face_path, lw * 1.25, INK, d.seed, wobble=0.18)
        if rim:
            cv.save()
            cv.clipPath(face_path, skia.ClipOp.kIntersect, True)
            p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=lw * 2.4, Color=C(rim[0], rim[1]))
            r = skia.Path(face_path)
            r.offset(rim[2] * 0.01, rim[3] * 0.01)
            cv.drawPath(skia.Op(face_path, r, skia.PathOp.kDifference_PathOp) or face_path, paint(rim[0], rim[1]))
            cv.restore()

        # волосы спереди, затем уши (у прически с пучком уши открыты)
        self._hair_front(cv, f, face_path, t, strand_off)
        for es in (-1, 1):
            self._ear(cv, f, es)
        if d.glasses:
            self._glasses(cv, f)
        if d.earring:
            self._earring(cv, f, t)
        cv.restore()
        return face_path

    # --- профиль носа/губ -------------------------------------------------
    def _center_line(self, f: Face):
        d = self.d
        nl, nt = d.nose_len, d.nose_tip
        o = f.mouth_open
        pts = [(0, -0.09, 0.34), (0, -0.02, 0.335 + 0.004 * d.nose_bridge), (0, 0.08 * nl, 0.37 + 0.01 * d.nose_bridge),
               (0, 0.165 * nl, 0.415 + 0.012 * nt), (0, 0.205 * nl, 0.40 + 0.01 * nt), (0, 0.225 * nl, 0.355),
               (0, 0.27, 0.345), (0, 0.300 + 0.004 * d.lips_full, 0.352 + 0.008 * d.lips_full),
               (0, 0.322 + o * 0.02, 0.33), (0, 0.345 + o * 0.05, 0.345 + 0.008 * d.lips_full),
               (0, 0.385 + o * 0.055, 0.315), (0, 0.44 * d.chin + o * 0.055, 0.30), (0, 0.50 * d.chin + o * 0.055, 0.27),
               (0, 0.53 * d.chin + o * 0.055, 0.22)]
        return pts

    def _profile(self, f: Face):
        if abs(math.sin(f.yaw)) < 0.25:
            return None
        cl = self._center_line(f)
        inner = [(x, y, z - 0.16) for (x, y, z) in cl[::-1]]
        P = self.P(cl + inner, f)[:, :2]
        return path_from([tuple(p) for p in P], closed=True, smooth=False)

    # --- глаз ---------------------------------------------------------------
    def _eye(self, cv, f: Face, es, t):
        d = self.d
        theta = es * 0.40 * d.eye_gap
        # нормаль глаза → видимость
        nvec = rot([(math.sin(theta), 0, math.cos(theta))], f.yaw, f.pitch)[0]
        vis = nvec[2]
        if vis < 0.12:
            return None
        ew, eh = 0.058 * d.eye_w, 0.026 * d.eye_h
        tilt = d.eye_tilt * 0.012
        n = 14
        top, bot = [], []
        close = min(1.0, f.lid + f.blink * (1 - f.lid))
        lowlift = f.lid_low + f.cheek * 0.35
        for i in range(n + 1):
            u = -1 + 2 * i / n  # от внутреннего уголка к внешнему (по es)
            ux = u * ew * es
            outer = (u + 1) / 2
            yt = -eh * (1 - u * u) ** 0.62 * (1 + 0.18 * (u * es * 0)) - tilt * outer * 1.0
            yb = eh * 0.75 * (1 - u * u) ** 0.9 - tilt * outer * 0.6
            yb -= lowlift * eh * 0.9 * (1 - u * u)
            ylid = yt + (yb - yt) * close
            top.append((ux, ylid))
            bot.append((ux, yb))
        to3 = lambda q: self.surf_pt(q[0], q[1], f, theta, 0.0, 0.30)
        T = self.P([to3(q) for q in top], f)[:, :2]
        B = self.P([to3(q) for q in bot], f)[:, :2]
        white = [tuple(p) for p in T] + [tuple(p) for p in B[::-1]]
        wp = path_from(white, closed=True, smooth=False)
        k = self._lw
        if close < 0.93:
            fill(cv, wp, d.sclera)
            cv.save()
            cv.clipPath(wp, skia.ClipOp.kIntersect, True)
            gx, gy = f.gaze
            ir = 0.0215 * d.eye_h ** 0.3
            ic = self.P([self.surf_pt(gx * ew * 0.55, -gy * eh * 0.5 + 0.002, f, theta, 0.0, 0.302)], f)[0]
            sx = max(0.35, abs(vis))
            # радужка (сплюснута при повороте)
            cv.save()
            cv.translate(ic[0], ic[1])
            cv.scale(sx, 1.0)
            cv.drawCircle(0, 0, ir, paint(d.iris))
            cv.drawCircle(0, 0, ir * 0.55, paint("#120c10"))
            cv.drawCircle(-ir * 0.35, -ir * 0.4, ir * 0.24, paint("#fffdf8", 0.95))
            cv.restore()
            # тень века на белке
            sh = skia.Path()
            sh.moveTo(*T[0])
            for q in T[1:]:
                sh.lineTo(*q)
            for q in T[::-1]:
                sh.lineTo(q[0], q[1] + eh * 0.5)
            sh.close()
            cv.drawPath(sh, paint("#8a5a5c", 0.28))
            cv.restore()
        # верхнее веко — главная линия глаза
        ink_line(cv, [tuple(p) for p in T], k * 2.1 * d.lash, INK, d.seed + es, taper=(0.15, 0.05), wobble=0.12)
        # ресницы-«флик» на внешнем уголке
        if d.lash > 0.9:
            e = T[-1] if es > 0 else T[-1]
            pe = T[-2]
            dx, dy = e[0] - pe[0], e[1] - pe[1]
            L = math.hypot(dx, dy) + 1e-9
            ink_line(cv, [tuple(e), (e[0] + dx / L * 0.016 + 0.004 * es * 0, e[1] - 0.012)], k * 1.5, INK, d.seed + 5, taper=(0, 0.8))
        # тень верхнего века
        if close < 0.8:
            crease0 = [self.surf_pt(q[0] * 0.95, q[1] - eh * 0.85 - 0.004, f, theta, 0.0, 0.30) for q in top]
            C0 = self.P(crease0, f)[:, :2]
            lidp = path_from([tuple(p) for p in T] + [tuple(p) for p in C0[::-1]], closed=True, smooth=False)
            fill(cv, lidp, d.skin_sh, 0.55)
        # складка века
        if close < 0.8:
            crease = [self.surf_pt(q[0] * 0.92, q[1] - eh * 0.75 - 0.004, f, theta, 0.0, 0.30) for q in top[2:-2]]
            Cr = self.P(crease, f)[:, :2]
            ink_line(cv, [tuple(p) for p in Cr], k * 0.7, INK, d.seed + 9 + es, taper=(0.4, 0.4), alpha=0.55)
        # нижнее веко — лёгкий штрих
        ink_line(cv, [tuple(p) for p in B[n // 3:]], k * 0.75, INK, d.seed + 3 + es, taper=(0.5, 0.3), alpha=0.6)
        return T, B

    def _brow(self, cv, f: Face, es):
        d = self.d
        theta = es * 0.40 * d.eye_gap
        nvec = rot([(math.sin(theta), 0, math.cos(theta))], f.yaw, f.pitch)[0]
        if nvec[2] < 0.05:
            return
        raise_ = f.brow_r if es > 0 else f.brow_l
        pts = []
        for i in range(9):
            u = -1 + 2 * i / 8
            arch = -0.012 * d.brow_arch * (1 - (u - 0.15) ** 2)
            yy = -0.075 + arch - raise_ * 0.028 * (0.6 + 0.4 * (u + 1) / 2) + f.furrow * 0.012 * (1 - (u + 1) / 2)
            xx = u * 0.066 - f.furrow * 0.01
            pts.append(self.surf_pt(xx * es, yy, f, theta, 0.0, 0.305))
        Bp = self.P(pts, f)[:, :2]
        base = self._lw * 3.4 * d.brow_thick
        ink_line(cv, [tuple(p) for p in Bp], base, C(d.brow), d.seed + 20 + es, taper=(0.12, 0.6), wobble=0.25)

    # --- нос ---------------------------------------------------------------
    def _nose(self, cv, f: Face):
        d = self.d
        k = self._lw
        cl = self._center_line(f)
        sy = math.sin(f.yaw)
        nw = 0.05 * d.nose_w
        wing = lambda s: (s * nw, 0.205 * d.nose_len, 0.335)
        tip = cl[3]
        sub = cl[5]
        P = self.P([cl[1], cl[2], tip, cl[4], sub, wing(-1), wing(1)], f)[:, :2]
        far = -1 if sy > 0 else 1
        # спинка носа: со стороны тени — короткий штрих
        if abs(sy) > 0.12:
            br = self.P([(far * 0.018, 0.02, 0.33), (far * 0.016, 0.10 * d.nose_len, 0.37), tip], f)[:, :2]
            ink_line(cv, [tuple(p) for p in br], k * 1.0, INK, d.seed + 31, taper=(0.6, 0.2), alpha=0.75)
        # кончик и крылья: «крючок» ноздри
        near = -far
        nost = self.P([(near * nw * 1.05, 0.185 * d.nose_len, 0.335), (near * nw * 0.9, 0.215 * d.nose_len, 0.345),
                       (near * nw * 0.3, 0.225 * d.nose_len, 0.37), (0.0, 0.212 * d.nose_len, 0.405 + 0.01 * d.nose_tip)], f)[:, :2]
        ink_line(cv, [tuple(p) for p in nost], k * 1.45, INK, d.seed + 32, taper=(0.3, 0.5))
        if abs(sy) < 0.55:
            nf = self.P([(far * nw * 0.9, 0.205 * d.nose_len, 0.34), (far * nw * 0.35, 0.222 * d.nose_len, 0.37)], f)[:, :2]
            ink_line(cv, [tuple(p) for p in nf], k * 1.1, INK, d.seed + 33, taper=(0.4, 0.5), alpha=0.85)
        # тень под носом
        shp = self.P([(-nw * 0.8, 0.228 * d.nose_len, 0.345), (nw * 0.8, 0.228 * d.nose_len, 0.345), (nw * 0.5, 0.255, 0.34), (-nw * 0.5, 0.255, 0.34)], f)[:, :2]
        fill(cv, path_from([tuple(p) for p in shp], True, True), d.skin_sh, 0.55)

    # --- рот ---------------------------------------------------------------
    def _mouth(self, cv, f: Face):
        d = self.d
        k = self._lw
        o = f.mouth_open
        mw = 0.085 * d.mouth_w * (1 + 0.32 * f.mouth_wide + 0.12 * f.smile - 0.1 * o)
        sm = f.smile
        sh = f.mouth_shift
        yc = 0.322
        n = 12
        up, lo, inner_t, inner_b = [], [], [], []
        for i in range(n + 1):
            u = -1 + 2 * i / n
            x = u * mw
            corner = -sm * 0.022 * abs(u) ** 2.2 - sh * 0.015 * u
            bow = 0.006 * d.lips_full * math.cos(u * math.pi * 1.5) * (1 - abs(u))
            ot = -(0.006 + o * 0.012) * (1 - u * u) ** 0.8
            ob = (0.004 + o * 0.075 * (1 - 0.25 * f.mouth_wide)) * (1 - u * u) ** 0.7
            if f.mouth_wide < 0:  # округление
                ob *= 1 + 0.25 * -f.mouth_wide
            up.append((x, yc + corner + ot - 0.012 * d.lips_full * (1 - u * u) - bow))
            inner_t.append((x, yc + corner + ot))
            inner_b.append((x, yc + corner + ob))
            lo.append((x, yc + corner + ob + 0.016 * d.lips_full * (1 - u * u) ** 0.8))
        th = lambda q: (q[0], q[1], 0.33 - 1.6 * q[0] * q[0])
        P = lambda L: [tuple(p) for p in self.P([th(q) for q in L], f)[:, :2]]
        UP, LO, IT, IB = P(up), P(lo), P(inner_t), P(inner_b)
        # губы
        lips = path_from(UP + LO[::-1], closed=True, smooth=False)
        fill(cv, lips, d.lip, 0.85)
        if o > 0.04:
            inner = path_from(IT + IB[::-1], closed=True, smooth=True, steps=2)
            fill(cv, inner, d.lip_dk)
            cv.save()
            cv.clipPath(inner, skia.ClipOp.kIntersect, True)
            if o > 0.12:
                tb = path_from(IT + [(q[0], q[1] + 0.016) for q in IT[::-1]], closed=True, smooth=False)
                fill(cv, tb, "#F7F0E6")
            tg = self.P([th((0, yc + o * 0.07))], f)[0]
            cv.drawOval(skia.Rect.MakeXYWH(tg[0] - mw * 0.55, tg[1] - 0.008, mw * 1.1, 0.03), paint("#C06A70", 0.9))
            cv.restore()
            ink_line(cv, IT, k * 1.3, INK, d.seed + 41, taper=(0.1, 0.1))
            ink_line(cv, IB, k * 0.9, INK, d.seed + 42, taper=(0.2, 0.2), alpha=0.8)
        else:
            ink_line(cv, IT, k * 1.55, INK, d.seed + 41, taper=(0.15, 0.15))
        # уголки (ямочки улыбки)
        if sm > 0.25:
            for s_, idx in ((-1, 0), (1, -1)):
                c = IT[idx]
                ink_line(cv, [(c[0] + s_ * 0.004, c[1] - 0.006), (c[0] + s_ * 0.012, c[1] + 0.006)], k * 0.9, INK, d.seed + 45, alpha=0.6 * sm)
        # нижняя губа — мягкая тень
        lp = self.P([th((-mw * 0.4, yc + 0.03 + o * 0.075)), th((mw * 0.4, yc + 0.03 + o * 0.075))], f)[:, :2]
        ink_line(cv, [tuple(p) for p in lp], k * 0.8, INK, d.seed + 46, taper=(0.5, 0.5), alpha=0.35)

    # --- щёки, тени ------------------------------------------------------
    def _cheeks(self, cv, f: Face):
        d = self.d
        for es in (-1, 1):
            theta = es * 0.62
            nvec = rot([(math.sin(theta), 0, math.cos(theta))], f.yaw, f.pitch)[0]
            if nvec[2] < 0.05:
                continue
            c = self.P([self.surf_pt(0, 0.135 - f.cheek * 0.02, f, theta, 0.0, 0.28)], f)[0]
            sx = max(0.3, nvec[2])
            cv.save()
            cv.translate(c[0], c[1])
            cv.scale(sx, 0.62)
            sh = skia.GradientShader.MakeRadial((0, 0), 0.075, [C(d.blush, 0.40 + 0.2 * f.cheek), C(d.blush, 0)])
            cv.drawCircle(0, 0, 0.075, skia.Paint(Shader=sh, AntiAlias=True))
            cv.restore()
        # тень под нижней губой / у подбородка
        p = self.P([(-0.05, 0.40 + f.mouth_open * 0.05, 0.31), (0.05, 0.40 + f.mouth_open * 0.05, 0.31),
                    (0.03, 0.43 + f.mouth_open * 0.05, 0.31), (-0.03, 0.43 + f.mouth_open * 0.05, 0.31)], f)[:, :2]
        fill(cv, path_from([tuple(q) for q in p], True, True), d.skin_sh, 0.35)

    def _ear(self, cv, f: Face, es):
        d = self.d
        nvec = rot([(es, 0, -0.15)], f.yaw, f.pitch)[0]
        if nvec[2] < -0.25:
            return
        e = d.ear
        base = [(es * 0.33, -0.03 * e, -0.04), (es * 0.365, -0.05 * e, -0.07), (es * 0.385, 0.02, -0.09),
                (es * 0.375, 0.10 * e, -0.08), (es * 0.345, 0.165 * e, -0.05), (es * 0.325, 0.16 * e, -0.03), (es * 0.315, 0.06, -0.02)]
        P = [tuple(p) for p in self.P(base, f)[:, :2]]
        path = path_from(P, closed=True, smooth=True)
        fill(cv, path, d.skin)
        inner = [tuple(p) for p in self.P([(es * 0.345, -0.01, -0.06), (es * 0.362, 0.04, -0.075), (es * 0.35, 0.10, -0.06)], f)[:, :2]]
        ink_line(cv, inner, self._lw * 0.9, INK, d.seed + 50 + es, taper=(0.3, 0.4), alpha=0.8)
        fill(cv, path_from(inner + [P[-1]], True, True), d.skin_sh, 0.45)
        outline_path(cv, path, self._lw * 1.05, INK, d.seed + 52 + es)
        self._ear_lobe = self.P([(es * 0.335, 0.17 * e, -0.045)], f)[0] if nvec[2] > -0.1 else None
        self._ear_side = es

    # --- волосы: 3D-оболочка скальпа ---------------------------------------
    def _hairline_y(self, phi):
        """Высота линии волос по азимуту phi (0 — лоб, ±pi — затылок)."""
        d = self.d
        a = abs(phi)
        if d.hair_style == "short":
            a = abs(phi - 0.12)
            keys = [(0, -0.305), (0.3, -0.29), (0.55, -0.275), (0.85, -0.215), (1.12, -0.125), (1.38, -0.03), (1.7, -0.02), (2.2, 0.10), (3.15, 0.17)]
        else:
            keys = [(0, -0.262), (0.25, -0.258), (0.5, -0.228), (0.78, -0.16), (1.05, -0.07), (1.45, -0.085), (1.75, -0.02), (2.2, 0.16), (3.15, 0.27)]
        for (a0, y0), (a1, y1) in zip(keys, keys[1:]):
            if a <= a1:
                u = (a - a0) / (a1 - a0)
                u = u * u * (3 - 2 * u)
                return y0 + (y1 - y0) * u
        return keys[-1][1]

    def _shell(self, f: Face, grow=1.0):
        """Видимые четырёхугольники оболочки волос → (path, сетка проекций)."""
        d = self.d
        cx, cy, cz = 0.0, -0.10, -0.03
        rx, ry, rz = 0.352 * d.face_w * grow, 0.392 * grow, 0.39 * grow
        if d.hair_style == "short":
            rx *= 1.05; ry *= 1.10
        NP, NV = 40, 9
        grid = []
        for i in range(NP + 1):
            phi = -math.pi + 2 * math.pi * i / NP
            yb = self._hairline_y(phi)
            col = []
            for j in range(NV + 1):
                u = j / NV
                ybj = yb
                if d.hair_style == "short" and abs(phi) < 1.1:
                    ybj = yb + 0.010 * max(0.0, math.sin(phi * 11 + 1.3)) * (1 - abs(phi) / 1.1)
                ytop = min(-0.49 * grow, cy - ry + 0.002)
                yy = ytop + (ybj - ytop) * (u ** 0.9)
                ny = max(-1.0, min(1.0, (yy - cy) / ry))
                rr = math.sqrt(max(0.0, 1 - ny * ny))
                x = cx + rx * rr * math.sin(phi)
                z = cz + rz * rr * math.cos(phi)
                # чуть «объёма» у макушки и прижатие у линии волос
                k = 1.0 + 0.02 * (1 - u)
                if d.hair_style == "short":  # объём-«кок» надо лбом, прижатые виски
                    k += 0.085 * math.sin(math.pi * min(1.0, u * 1.1)) * max(0.0, math.cos(phi)) ** 1.6 - 0.025 * u * abs(math.sin(phi))
                    col.append((x * k, cy + (yy - cy) * k, (z - cz) * k + cz))
                    continue
                col.append((x * k, yy, (z - cz) * k + cz))
            grid.append(col)
        G = np.array(grid)  # (NP+1, NV+1, 3)
        if not hasattr(self, "_shell_sign"):
            # знак ориентации лицевых граней определяем один раз по фронтальному ракурсу
            i0 = NP // 2
            q = [G[i0, 2], G[i0 + 1, 2], G[i0 + 1, 3], G[i0, 3]]
            ax = sum((q[k][0] * q[(k + 1) % 4][1] - q[(k + 1) % 4][0] * q[k][1]) for k in range(4))
            self._shell_sign = -1 if ax > 0 else 1
        Pg = self.P(G.reshape(-1, 3), f).reshape(G.shape)
        path = skia.Path()
        path.setFillType(skia.PathFillType.kWinding)
        for i in range(NP):
            for j in range(NV):
                q = [Pg[i, j], Pg[i + 1, j], Pg[i + 1, j + 1], Pg[i, j + 1]]
                ax = sum((q[k][0] * q[(k + 1) % 4][1] - q[(k + 1) % 4][0] * q[k][1]) for k in range(4))
                # видимы только лицевые к зрителю четырёхугольники (знак площади проекции)
                if ax * self._shell_sign >= -1e-7:
                    continue
                pts = q
                path.moveTo(pts[0][0], pts[0][1])
                for r in pts[1:]:
                    path.lineTo(r[0], r[1])
                path.close()
        simple = skia.Simplify(path) if hasattr(skia, "Simplify") else path
        return simple, Pg

    def _hair_back(self, cv, f: Face):
        d = self.d
        self._shell_cache = self._shell(f)
        if d.hair_style in ("bun", "low_bun", "grey_bun"):
            by, bz = (-0.34, -0.26) if d.hair_style == "bun" else (0.06, -0.40)
            r = 0.15 if d.hair_style == "bun" else 0.125
            c = self.P([(0, by, bz)], f)[0]
            self._bun = (c, r)
            if c[2] < -0.05:
                self._draw_bun(cv, c, r)

    def _draw_bun(self, cv, c, r):
        d = self.d
        bun = skia.Path()
        bun.addOval(skia.Rect.MakeXYWH(c[0] - r, c[1] - r * 0.88, 2 * r, 1.76 * r))
        fill(cv, bun, d.hair)
        cv.save()
        cv.clipPath(bun, skia.ClipOp.kIntersect, True)
        for i in range(5):
            a0 = i * 1.25
            ink_line(cv, [(c[0] + r * 0.9 * math.cos(a0), c[1] + r * 0.75 * math.sin(a0)),
                          (c[0] + r * 0.3 * math.cos(a0 + 1.4), c[1] + r * 0.25 * math.sin(a0 + 1.4)),
                          (c[0] + r * 0.6 * math.cos(a0 + 2.6), c[1] + r * 0.5 * math.sin(a0 + 2.6))], self._lw * 0.9, C(d.hair_hl), d.seed + 61 + i, alpha=0.9)
        cv.restore()
        outline_path(cv, bun, self._lw * 1.25, INK, d.seed + 62)

    def _hair_front(self, cv, f: Face, face_path, t, strand_off):
        d = self.d
        hair, Pg = self._shell_cache
        if hair is None or hair.isEmpty():
            return
        fill(cv, hair, d.hair)
        cv.save()
        cv.clipPath(hair, skia.ClipOp.kIntersect, True)
        # пряди по меридианам: от линии волос к макушке/пучку
        NP = Pg.shape[0] - 1
        for i in range(0, NP, 2):
            col = Pg[i]
            if col[:, 2].mean() < -0.15:
                continue
            pts = [tuple(p[:2]) for p in col[::-1]]
            ink_line(cv, pts[1:-2], self._lw * 0.75, C(d.hair_hl), d.seed + 70 + i, taper=(0.3, 0.5), alpha=0.75)
        part_phi = {"bun": 0.28, "short": 0.6, "grey_bun": 0.0, "low_bun": 0.0}.get(d.hair_style)
        if part_phi is not None:
            ip = int(round(NP * 0.5 + NP * part_phi / (2 * math.pi)))
            part = [tuple(p[:2]) for p in Pg[ip][::-1] if p[2] > -0.1]
            if len(part) > 3:
                ink_line(cv, part[:-1], self._lw * 1.3, C(mix(d.hair, d.skin, 0.45)), d.seed + 77, taper=(0.6, 0.1), alpha=0.9)
        # блик
        hl_i = [int(NP * 0.5) + k for k in range(-4, 5)]
        hl = [tuple(Pg[i, 3][:2]) for i in hl_i if Pg[i, 3][2] > 0]
        if len(hl) > 2:
            ink_line(cv, hl, self._lw * 6, C(d.hair_hl), d.seed + 79, taper=(0.5, 0.5), alpha=0.5)
        if d.hair_style == "grey_bun":
            for i in range(NP // 2 - 6, NP // 2 + 7, 3):
                col = Pg[i]
                if col[:, 2].mean() < 0:
                    continue
                ink_line(cv, [tuple(p[:2]) for p in col[::-1]][1:-2], self._lw * 1.6, C("#BDB6C4"), d.seed + 80 + i, alpha=0.85)
        cv.restore()
        outline_path(cv, hair, self._lw * 1.3, INK, d.seed + 66, wobble=0.2)
        # линия волос мягче: тонкий тёмный штрих по краю лба
        bun = getattr(self, "_bun", None)
        if bun and bun[0][2] >= -0.05:
            self._draw_bun(cv, *bun)
        if d.strand:
            sway = strand_off
            pts = [(-0.24, -0.20, 0.24), (-0.29 + sway * 0.01, -0.07, 0.22), (-0.31 + sway * 0.03, 0.07, 0.18), (-0.29 + sway * 0.06, 0.21, 0.16)]
            Pp = [tuple(p) for p in self.P(pts, f)[:, :2]]
            vis = rot([(-1, 0, 0.6)], f.yaw, f.pitch)[0][2]
            if vis > -0.4:
                ink_line(cv, Pp, self._lw * 3.0, C(d.hair), d.seed + 90, taper=(0.1, 0.9), wobble=0.1)
                ink_line(cv, [(p[0] + 0.003, p[1]) for p in Pp], self._lw * 0.7, INK, d.seed + 91, taper=(0.2, 0.9), alpha=0.9)

    def _glasses(self, cv, f: Face):
        g = self.d.glasses
        k = self._lw
        frames = []
        for es in (-1, 1):
            theta = es * 0.40
            nvec = rot([(math.sin(theta), 0, math.cos(theta))], f.yaw, f.pitch)[0]
            if nvec[2] < 0.32:
                frames.append(None)
                continue
            ring = [self.surf_pt(0.072 * math.cos(a), 0.004 + 0.052 * math.sin(a), f, theta, 0.0, 0.335) for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
            R = [tuple(p) for p in self.P(ring, f)[:, :2]]
            path = path_from(R, closed=True, smooth=True, steps=2)
            fill(cv, path, "#FFFFFF", 0.10)
            p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=k * 2.6, Color=C(g.get("color", "#6B2C4A")))
            cv.drawPath(path, p)
            # блик на стекле (вне глаз)
            hl = self.P([self.surf_pt(0.045, -0.03, f, theta, 0, 0.336), self.surf_pt(0.02, -0.042, f, theta, 0, 0.336)], f)[:, :2]
            ink_line(cv, [tuple(q) for q in hl], k * 1.4, C("#FFFFFF", 0.7), 7, taper=(0.4, 0.4))
            frames.append(R)
        # перемычка и дужка
        if frames[0] and frames[1]:
            br = self.P([self.surf_pt(-0.02, -0.005, f, 0, 0, 0.345), self.surf_pt(0.0, -0.012, f, 0, 0, 0.35), self.surf_pt(0.02, -0.005, f, 0, 0, 0.345)], f)[:, :2]
            ink_line(cv, [tuple(q) for q in br], k * 2.2, C(g.get("color", "#6B2C4A")), 3, taper=(0, 0))
        side = 1 if f.yaw > 0 else -1
        if abs(math.sin(f.yaw)) > 0.2:
            es = -side
            arm = self.P([self.surf_pt(es * 0.074, -0.004, f, es * 0.40, 0, 0.335), (es * 0.33, -0.01, 0.06), (es * 0.345, -0.02, -0.06)], f)[:, :2]
            ink_line(cv, [tuple(q) for q in arm], k * 2.2, C(g.get("color", "#6B2C4A")), 4, taper=(0, 0.3))

    def _earring(self, cv, f: Face, t):
        lobe = getattr(self, "_ear_lobe", None)
        if lobe is None:
            return
        nvec = rot([(1 if f.yaw < 0 else -1, 0, -0.1)], f.yaw, f.pitch)[0]
        sw = 0.006 * math.sin(t * 2.0)
        cv.drawCircle(lobe[0], lobe[1] + 0.012, 0.011, paint("#D8B45A"))
        p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=self._lw * 1.6, Color=C("#C79A3A"))
        cv.drawCircle(lobe[0] + sw, lobe[1] + 0.035, 0.016, p)
        cv.drawCircle(lobe[0] - 0.003, lobe[1] + 0.009, 0.004, paint("#FFF3C4"))

    def _stubble(self, cv, f, face_path):
        d = self.d
        jaw = self.P([(-0.24, 0.22, 0.12), (-0.18, 0.40, 0.14), (0, 0.52, 0.21), (0.18, 0.40, 0.14), (0.24, 0.22, 0.12),
                      (0.12, 0.36, 0.29), (0, 0.40, 0.31), (-0.12, 0.36, 0.29)], f)[:, :2]
        reg = path_from([tuple(p) for p in jaw], True, True)
        cv.save()
        cv.clipPath(face_path, skia.ClipOp.kIntersect, True)
        sp = paint("#4E3E4A", 0.13 * d.stubble)
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 0.018))
        cv.drawPath(reg, sp)
        cv.restore()

    def _age(self, cv, f):
        d = self.d
        for es in (-1, 1):
            theta = es * 0.5
            nvec = rot([(math.sin(theta), 0, math.cos(theta))], f.yaw, f.pitch)[0]
            if nvec[2] < 0.2:
                continue
            # носогубная складка
            fold = self.P([self.surf_pt(es * 0.0, 0.22, f, es * 0.33, 0, 0.32), self.surf_pt(es * 0.012, 0.29, f, es * 0.36, 0, 0.31),
                           self.surf_pt(es * 0.012, 0.34, f, es * 0.37, 0, 0.30)], f)[:, :2]
            ink_line(cv, [tuple(p) for p in fold], self._lw * 0.9, INK, d.seed + 100 + es, taper=(0.4, 0.6), alpha=0.5 * d.age_lines)
            # «гусиные лапки»
            c = self.P([self.surf_pt(0.075 * es, 0.0, f, es * 0.4, 0, 0.30)], f)[0]
            for j in range(2):
                ink_line(cv, [(c[0] + es * 0.004, c[1] + 0.006 * j), (c[0] + es * 0.02, c[1] - 0.004 + 0.012 * j)], self._lw * 0.6, INK, d.seed + 110 + j, alpha=0.4 * d.age_lines)
