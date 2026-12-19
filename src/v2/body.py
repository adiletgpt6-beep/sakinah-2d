"""V2: тела и руки. Единица — высота головы персонажа (как в face.py).

Кисть — 3D-цепочки фаланг с проекцией (сгиб пальца к ладони сокращает его в фас и сгибает в профиль),
поэтому хват читается без «шарниров». Рука — один непрерывный силуэт плечо→локоть→запястье.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import skia

from engine.ink import C, catmull, paint, mix
from v2.draw import INK, P, fillp, op, shifted, crescent, stroke, clip_draw, lerp, lerp2, qbez, glow

# ------------------------------------------------------------------------------------------- кисть
FINGERS = {  # основание (x, y), длины фаланг, ширина
    "index": ((0.355, -0.098), (0.128, 0.082, 0.072), 0.074),
    "middle": ((0.372, -0.032), (0.140, 0.090, 0.076), 0.077),
    "ring": ((0.360, 0.032), (0.130, 0.084, 0.072), 0.072),
    "pinky": ((0.325, 0.090), (0.100, 0.064, 0.060), 0.062),
}
THUMB = ((0.085, -0.105), (0.13, 0.105), 0.088)

# поза: пальцы → (MCP, PIP, DIP, разворот°), thumb → (отведение°, оппозиция°, сгиб1, сгиб2), tilt — поворот кисти вокруг оси
POSES = {
    "relaxed": dict(index=(14, 22, 12, -4), middle=(18, 26, 14, 0), ring=(22, 30, 16, 4), pinky=(26, 32, 18, 9), thumb=(32, 25, 10, 12), tilt=25),
    "flat": dict(index=(4, 4, 2, -5), middle=(4, 4, 2, 0), ring=(5, 5, 2, 5), pinky=(6, 6, 3, 10), thumb=(38, 10, 4, 4), tilt=8),
    "open": dict(index=(0, 2, 0, -9), middle=(0, 2, 0, -1), ring=(0, 3, 0, 8), pinky=(2, 4, 2, 17), thumb=(55, 10, 0, 0), tilt=5),
    "point": dict(index=(2, 6, 2, -2), middle=(75, 95, 40, 2), ring=(80, 95, 40, 5), pinky=(80, 95, 40, 8), thumb=(20, 45, 25, 20), tilt=30),
    "phone": dict(index=(58, 52, 22, -2), middle=(62, 55, 24, 0), ring=(66, 58, 26, 3), pinky=(70, 60, 28, 7), thumb=(24, 18, 8, 6), tilt=118),
    "tap": dict(index=(58, 52, 22, -2), middle=(62, 55, 24, 0), ring=(66, 58, 26, 3), pinky=(70, 60, 28, 7), thumb=(48, 32, 6, 2), tilt=118),
    "ear": dict(index=(22, 30, 14, -6), middle=(24, 32, 16, -1), ring=(28, 36, 18, 4), pinky=(32, 40, 20, 9), thumb=(40, 30, 10, 8), tilt=60),
    "pencil": dict(index=(32, 38, 8, -6), middle=(48, 58, 30, 0), ring=(72, 82, 40, 4), pinky=(78, 85, 42, 8), thumb=(26, 48, 22, 18), tilt=70),
    "handle": dict(index=(66, 74, 34, -2), middle=(70, 78, 36, 0), ring=(74, 80, 38, 3), pinky=(78, 82, 40, 6), thumb=(18, 30, 8, 12), tilt=75),
    "cup": dict(index=(10, 12, 6, -10), middle=(10, 12, 6, -2), ring=(12, 14, 6, 6), pinky=(14, 16, 8, 14), thumb=(50, 40, 12, 10), tilt=160),
    "wrist": dict(index=(10, 18, 8, -6), middle=(12, 20, 8, 0), ring=(14, 22, 10, 5), pinky=(16, 24, 10, 10), thumb=(40, 30, 10, 6), tilt=15),
    "hold": dict(index=(40, 45, 18, -4), middle=(44, 48, 20, 0), ring=(48, 50, 22, 4), pinky=(52, 52, 24, 8), thumb=(36, 40, 14, 10), tilt=40),
    "fist": dict(index=(85, 100, 50, 0), middle=(88, 100, 50, 0), ring=(90, 100, 50, 0), pinky=(92, 100, 50, 0), thumb=(15, 55, 30, 20), tilt=30),
}


def mix_pose(a, b, t):
    A, B = POSES[a] if isinstance(a, str) else a, POSES[b] if isinstance(b, str) else b
    out = {}
    for k in A:
        if isinstance(A[k], tuple):
            out[k] = tuple(lerp(A[k][i], B[k][i], t) for i in range(len(A[k])))
        else:
            out[k] = lerp(A[k], B[k], t)
    return out


def _chain(base, lens, angles, spread, tilt_r):
    """3D-цепочка: x — вдоль кисти, y — поперёк, z — к ладони. Возвращает 2D-точки и глубины."""
    x, y, z = base[0], base[1], 0.0
    pts, dep = [], []
    a = 0.0
    sp = math.radians(spread)
    ct, st = math.cos(tilt_r), math.sin(tilt_r)
    def proj(x, y, z):
        return (x, y * ct - z * st), y * st + z * ct
    p, d = proj(x, y, z)
    pts.append(p)
    dep.append(d)
    for L_, ang in zip(lens, angles):
        a += math.radians(ang)
        dx = math.cos(a) * math.cos(sp)
        dy = math.sin(sp)
        dz = math.sin(a)
        x, y, z = x + L_ * dx, y + L_ * dy * math.cos(a), z + L_ * dz
        p, d = proj(x, y, z)
        pts.append(p)
        dep.append(d)
    return pts, dep


class Hand:
    def __init__(self, skin, skin_sh, nail="#F3D6C8", size=1.0, female=False):
        self.skin, self.skin_sh, self.nail = skin, skin_sh, nail
        self.size = size
        self.female = female

    def geometry(self, pose):
        po = POSES[pose] if isinstance(pose, str) else pose
        tilt = math.radians(po["tilt"])
        fing = {}
        for name, (base, lens, w) in FINGERS.items():
            m, p, d, sp = po[name]
            pts, dep = _chain(base, lens, (m, p, d), sp, tilt)
            fing[name] = (pts, dep, w)
        ab, opp, c1, c2 = po["thumb"]
        tb, tl, tw = THUMB
        a = math.radians(-ab)
        o = math.radians(opp)
        ct, st = math.cos(tilt), math.sin(tilt)
        x, y, z = tb[0], tb[1], 0.0
        pts, dep = [], []
        def proj(x, y, z):
            return (x, y * ct - z * st), y * st + z * ct
        q, dd = proj(x, y, z)
        pts.append(q)
        dep.append(dd)
        ang = 0.0
        for L_, cc in zip((0.11,) + tl, (0, c1, c2)):
            ang += math.radians(cc)
            dx = math.cos(a + ang * 0.6) * math.cos(o)
            dy = math.sin(a + ang * 0.6) * math.cos(o)
            dz = math.sin(o) + math.sin(ang) * 0.6
            n = math.sqrt(dx * dx + dy * dy + dz * dz)
            x, y, z = x + L_ * dx / n, y + L_ * dy / n, z + L_ * dz / n
            q, dd = proj(x, y, z)
            pts.append(q)
            dep.append(dd)
        fing["thumb"] = (pts, dep, tw)
        palm = [(0.0, -0.075), (0.14, -0.115), (0.33, -0.12), (0.395, -0.06), (0.39, 0.03), (0.35, 0.115), (0.18, 0.115), (0.02, 0.07)]
        palm2 = [(px, py * ct) for px, py in palm]
        return fing, palm2, ct

    def tip(self, pose, finger="thumb"):
        f, _, _ = self.geometry(pose)
        return f[finger][0][-1]

    def draw(self, cv, x, y, ang, s, pose="relaxed", side=1, layer="all", lw=1.0, rim=None):
        """side: 1 — правая кисть (большой палец сверху при ang=0), -1 — левая (зеркально).
        layer: 'back' — пальцы позади предмета, 'front' — ладонь и пальцы спереди, 'all'."""
        fing, palm, ct = self.geometry(pose)
        sc = s * self.size
        cv.save()
        cv.translate(x, y)
        cv.rotate(math.degrees(ang))
        cv.scale(sc, sc * side)
        lwu = lw / sc * 1.0
        po = POSES[pose] if isinstance(pose, str) else pose
        # какие пальцы «за» ладонью: по глубине кончика
        order = sorted(fing.items(), key=lambda kv: -kv[1][1][-1])
        behind = [kv for kv in order if kv[1][1][-1] > 0.02]
        front = [kv for kv in order if kv[1][1][-1] <= 0.02]
        def finger(name, pts, dep, w):
            c = catmull(pts, False, 5)
            wf = w * (0.82 if self.female else 1.0)
            prof = [(0, 1.0), (0.5, 0.94), (0.88, 0.88), (1, 0.80)]
            if name == "thumb":
                # тенар: мягкая масса от ладони к основанию большого пальца
                b0, b1 = pts[0], pts[1]
                th = P([(0.02, -0.05), b0, lerp2(b0, b1, 0.9), (0.20, -0.02), (0.12, 0.05)], True)
                fillp(cv, th, self.skin)
                prof = [(0, 1.15), (0.35, 1.0), (0.8, 0.9), (1, 0.78)]
            stroke(cv, c, wf + 3.0 * lwu, INK, profile=prof, caps=True)
            stroke(cv, c, wf, self.skin, profile=prof, caps=True)
            stroke(cv, c[len(c) // 3:], wf * 0.35, self.skin_sh, profile=[(0, 0), (0.5, 1), (1, 0.4)], a=0.35, caps=False)
            # складки суставов
            for k in (1, 2):
                if k < len(pts) - 1:
                    px, py = pts[k]
                    dx, dy = pts[k + 1][0] - pts[k - 1][0], pts[k + 1][1] - pts[k - 1][1]
                    n = math.hypot(dx, dy) or 1
                    nx, ny = -dy / n, dx / n
                    stroke(cv, [(px - nx * wf * 0.25, py - ny * wf * 0.25), (px + nx * wf * 0.25, py + ny * wf * 0.25)], 1.0 * lwu, mix(self.skin_sh, INK, 0.4), a=0.55)
            # ноготь, если тыльная сторона к нам
            if name != "thumb" and ct > 0.2 and dep[-1] < 0.05:
                tx, ty = pts[-1]
                px, py = pts[-2]
                ux, uy = tx - px, ty - py
                n = math.hypot(ux, uy) or 1
                ux, uy = ux / n, uy / n
                cx, cy = tx - ux * wf * 0.45, ty - uy * wf * 0.45
                nl = skia.Path()
                nl.addOval(skia.Rect.MakeXYWH(-wf * 0.32, -wf * 0.24, wf * 0.64, wf * 0.48))
                nl.transform(skia.Matrix.Translate(cx, cy).preConcat(skia.Matrix.RotateRad(math.atan2(uy, ux))))
                fillp(cv, nl, self.nail, 0.9)
        def palm_draw():
            pp = P(palm, True)
            fillp(cv, pp, self.skin)
            fillp(cv, crescent(pp, 0.0, -0.035), self.skin_sh, 0.35)
            stroke(cv, catmull(palm, True, 6), 2.4 * lwu, INK, closed=True)
            if ct > 0.3:
                for k in range(4):
                    bx = 0.30 + 0.02 * math.sin(k)
                    by = -0.09 + k * 0.06
                    stroke(cv, [(bx, by * ct), (bx + 0.03, by * ct)], 0.9 * lwu, mix(self.skin_sh, INK, 0.3), a=0.35)
        if layer in ("all", "back"):
            for name, (pts, dep, w) in behind:
                finger(name, pts, dep, w)
        if layer in ("all", "front"):
            if layer == "front" or True:
                palm_draw()
            for name, (pts, dep, w) in front:
                finger(name, pts, dep, w)
        cv.restore()

    def to_screen(self, x, y, ang, s, side, p):
        sc = s * self.size
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = p[0] * sc, p[1] * sc * side
        return (x + px * ca - py * sa, y + px * sa + py * ca)


# --------------------------------------------------------------------------------------- одежда/тело
@dataclass
class Outfit:
    shirt: str
    shirt_sh: str
    sleeve: str
    sleeve_sh: str
    inner: str | None = None       # футболка/блузка в вырезе
    inner_sh: str | None = None
    collar: str = "shirt"          # shirt / crew / cardigan / dress / suit / vneck / scarf
    shoulders: float = 0.78        # полуширина плеч
    neck_w: float = 0.15           # полуширина шеи
    rolled: float = 0.0            # закатанный рукав: 0 — до запястья, 0.5 — середина предплечья
    female: bool = False
    texture: str = ""              # knit / lace
    accent: str | None = None
    hip: float = 0.62


OUTFITS = {
    "aidana": Outfit("#8DAF97", "#6E9179", "#8DAF97", "#6E9179", collar="shirt", shoulders=0.74, neck_w=0.128, rolled=0.48, female=True),
    "azamat": Outfit("#C98F3C", "#A6732C", "#C98F3C", "#A6732C", inner="#24304F", inner_sh="#182139", collar="overshirt", shoulders=0.90, neck_w=0.162, rolled=0.08),
    "aigul": Outfit("#7C4466", "#5E3150", "#7C4466", "#5E3150", inner="#F1E6D3", inner_sh="#D8C9B1", collar="cardigan", shoulders=0.76, neck_w=0.135, female=True, texture="knit"),
    "husband": Outfit("#5D6E7E", "#46535F", "#8FA3B4", "#73879A", inner="#8FA3B4", inner_sh="#73879A", collar="vest", shoulders=0.92, neck_w=0.17),
    "daughter": Outfit("#D9A44C", "#B98534", "#D9A44C", "#B98534", collar="crew", shoulders=0.70, neck_w=0.125, female=True, texture="knit"),
    "guest": Outfit("#C98A8F", "#A96C72", "#C98A8F", "#A96C72", collar="scarf", shoulders=0.72, neck_w=0.13, female=True),
    # торжество
    "aidana_w": Outfit("#FBF6EE", "#E2D8CB", "#FBF6EE", "#E2D8CB", collar="dress", shoulders=0.72, neck_w=0.128, female=True, texture="lace"),
    "azamat_w": Outfit("#26314F", "#1A2238", "#26314F", "#1A2238", inner="#F7F3EC", inner_sh="#DDD6CA", collar="suit", shoulders=0.92, neck_w=0.162),
    "aigul_w": Outfit("#7C4466", "#5E3150", "#7C4466", "#5E3150", inner="#B99A61", inner_sh="#977C4B", collar="cardigan", shoulders=0.76, neck_w=0.135, female=True, texture="knit"),
    "husband_w": Outfit("#2F3440", "#22262F", "#2F3440", "#22262F", inner="#F3EFE7", inner_sh="#D9D3C8", collar="suit", shoulders=0.92, neck_w=0.17),
    "daughter_w": Outfit("#D8A5AE", "#B98691", "#D8A5AE", "#B98691", collar="vneck", shoulders=0.70, neck_w=0.125, female=True),
}


def ik(sh, target, l1, l2, bend=1.0):
    """Двухзвенная IK без растяжения. bend: +1/-1 — сторона локтя (непрерывно задаётся сценой)."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    d = math.hypot(dx, dy)
    dmax = (l1 + l2) * 0.995
    dmin = abs(l1 - l2) * 1.05
    if d > dmax:
        target = (sh[0] + dx / d * dmax, sh[1] + dy / d * dmax)
        d = dmax
    d = max(d, dmin, 1e-6)
    a = math.atan2(target[1] - sh[1], target[0] - sh[0])
    c = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1, min(1, c)))
    e = (sh[0] + l1 * math.cos(a + bend * b), sh[1] + l1 * math.sin(a + bend * b))
    return e, target


def pole_ik(sh, target, l1, l2, pole):
    """Локоть — в направлении pole (обычно вниз-наружу). Если кисть ближе к плечу, чем позволяет плоская рука,
    плечо уходит в глубину кадра: проекции укорачиваются, реальные длины не меняются (без растяжения)."""
    dx, dy = target[0] - sh[0], target[1] - sh[1]
    d = math.hypot(dx, dy)
    if d > (l1 + l2) * 0.995:
        return ik(sh, target, l1, l2, 1.0 if (pole[0] - sh[0]) * dy - (pole[1] - sh[1]) * dx < 0 else -1.0)
    px, py = pole[0] - sh[0], pole[1] - sh[1]
    pn = math.hypot(px, py) or 1
    ux, uy = px / pn, py / pn
    best = None
    for k in np.linspace(1.0, 0.45, 23):
        e = (sh[0] + ux * l1 * k, sh[1] + uy * l1 * k)
        f = math.hypot(target[0] - e[0], target[1] - e[1])
        if f <= l2 * 1.0:
            # глубина плеча и предплечья должна быть согласована: z1 = l1*sqrt(1-k²), предплечье может вернуть ≤ l2
            z1 = l1 * math.sqrt(max(0, 1 - k * k))
            z2 = math.sqrt(max(0, l2 * l2 - f * f))
            if z2 >= z1 * 0.0:
                best = e
                break
    if best is None:
        # pole недостижим: двухзвенная IK с локтем на стороне pole
        cross = px * dy - py * dx
        return ik(sh, target, l1, l2, -1.0 if cross > 0 else 1.0)
    return best, target


class Figure:
    def __init__(self, look, outfit_key, head):
        self.L = look
        self.O = OUTFITS[outfit_key]
        self.head = head
        self.hand = Hand(look.skin, look.skin_sh, female=self.O.female, size=0.66 if self.O.female else 0.74)

    # точки корпуса в единицах (начало — яремная ямка)
    def torso_pts(self, ty=0.0, slump=0.0, lean=0.0):
        O = self.O
        sw = O.shoulders
        k_near, k_far = 1 + 0.10 * abs(ty), 1 - 0.28 * abs(ty)
        def X(x):
            if ty == 0:
                return x
            near = (x < 0) == (ty > 0)
            return x * (k_near if near else k_far) - ty * 0.08
        nw = O.neck_w
        drop = 0.02 * slump
        R = [(X(nw), -0.10), (X(nw + 0.07), -0.02 + drop), (X(sw * 0.72), 0.06 + drop), (X(sw * 0.94), 0.14 + drop),
             (X(sw * 1.0), 0.30), (X(sw * 0.93), 0.62), (X(sw * 0.86), 1.10), (X(O.hip), 1.70)]
        Lp = [(X(-x), y) for x, y in [(nw, -0.10), (nw + 0.07, -0.02 + drop), (sw * 0.72, 0.06 + drop), (sw * 0.94, 0.14 + drop),
                                       (sw * 1.0, 0.30), (sw * 0.93, 0.62), (sw * 0.86, 1.10), (O.hip, 1.70)]]
        # для симметрии X уже учитывает знак
        Lp = [(X(-x), y) for x, y in [(nw, -0.10), (nw + 0.07, -0.02 + drop), (sw * 0.72, 0.06 + drop), (sw * 0.94, 0.14 + drop),
                                       (sw * 1.0, 0.30), (sw * 0.93, 0.62), (sw * 0.86, 1.10), (O.hip, 1.70)]]
        return R, Lp

    def shoulder(self, side, ty=0.0, slump=0.0):
        R, Lp = self.torso_pts(ty, slump)
        p = R[3] if side > 0 else Lp[3]
        q = R[4] if side > 0 else Lp[4]
        return ((p[0] + q[0]) / 2 - side * 0.10, (p[1] + q[1]) / 2 + 0.02)

    def draw(self, cv, x, y, s, ty=0.0, head_pose=None, expr=None, arms=None, t=0.0, light=(-0.7, -0.7), slump=0.0,
             breath=True, rim=None, rim_a=0.0, between=None, lw=1.0, layer="all", head_dx=0.0, head_dy=0.0, bottom=1.7, parts="all"):
        """x, y — яремная ямка в кадре; s — высота головы в пикселях.
        head_pose: dict(yaw, pitch, roll). arms: {'l': {...}, 'r': {...}} — см. arm().
        between(cv) — рисуется между корпусом и передними руками (стол, предметы)."""
        O = self.O
        hp = dict(yaw=0.0, pitch=0.0, roll=0.0)
        hp.update(head_pose or {})
        if breath:
            y += math.sin(t * 2 * math.pi / 3.6) * 0.006 * s
        u = 1.0 / s
        pitch = hp["pitch"]
        hx = 0.02 * hp["yaw"] + head_dx + ty * 0.06
        hy = -0.80 + 0.10 * max(0, pitch) + head_dy
        if parts == "arms":
            cv.save()
            cv.translate(x, y)
            cv.scale(s, s)
            self._lw = lw / s
            res = {}
            for side_key, a in (arms or {}).items():
                if a and not a.get("behind"):
                    res[side_key] = self.arm(cv, side_key, a, ty, slump, t, origin=(x, y, s))
            cv.restore()
            return res
        if layer in ("all",):
            self.head.draw(cv, x + hx * s, y + hy * s, s, hp["yaw"], pitch, hp["roll"], expr, light=light, t=t, layer="back", lw=lw)
        cv.save()
        cv.translate(x, y)
        cv.scale(s, s)
        self._lw = lw / s
        R, Lp = self.torso_pts(ty, slump)
        arms = arms or {}
        # задние руки
        for side_key, a in arms.items():
            if a and a.get("behind"):
                self.arm(cv, side_key, a, ty, slump, t, origin=(x, y, s))
        self._neck(cv, hx, hy, hp, R, Lp, light)
        self._torso(cv, R, Lp, ty, light, t, bottom)
        cv.restore()
        hs = self.head.draw(cv, x + hx * s, y + hy * s, s, hp["yaw"], pitch, hp["roll"], expr, light=light, t=t, layer="head",
                            rim=rim or "#FF9E6B", rim_a=rim_a, lw=lw)
        cv.save()
        cv.translate(x, y)
        cv.scale(s, s)
        if between:
            cv.save()
            cv.scale(u, u)
            cv.translate(-x, -y)
            between(cv)
            cv.restore()
        res = {"head": hs}
        for side_key, a in arms.items():
            if parts == "body":
                break
            if a and not a.get("behind"):
                res[side_key] = self.arm(cv, side_key, a, ty, slump, t, origin=(x, y, s))
        cv.restore()
        return res

    def _neck(self, cv, hx, hy, hp, R, Lp, light):
        L = self.L
        O = self.O
        nw = O.neck_w
        top_y = hy + 0.30
        cx = hx * 0.6
        neck = P([(cx - nw * 0.95, top_y), (cx + nw * 0.95, top_y), (R[0][0] + 0.01, -0.02), (R[1][0], 0.04), (Lp[1][0], 0.04), (Lp[0][0] - 0.01, -0.02)], True)
        fillp(cv, neck, L.skin)
        # тень под челюстью
        jaw_sh = P([(cx - nw * 1.1, top_y), (cx + nw * 1.1, top_y), (cx + nw * 0.95, hy + 0.48 + 0.07), (cx, hy + 0.54 + 0.06), (cx - nw * 0.95, hy + 0.48 + 0.07)], True)
        clip_draw(cv, neck, lambda: fillp(cv, jaw_sh, L.skin_sh, 0.75))
        fillp(cv, crescent(neck, light[0] * 0.05, 0), L.skin_sh, 0.4)
        lw = self._lw
        stroke(cv, [(cx - nw * 0.95, top_y + 0.05), (Lp[0][0] - 0.005, -0.03)], 2.4 * lw, INK)
        stroke(cv, [(cx + nw * 0.95, top_y + 0.05), (R[0][0] + 0.005, -0.03)], 2.4 * lw, INK)
        # ключичная ямка
        stroke(cv, [(-0.03, -0.035), (0, -0.02), (0.03, -0.035)], 1.2 * lw, mix(L.skin_sh, INK, 0.3), a=0.5)

    def _torso(self, cv, R, Lp, ty, light, t, bottom):
        O = self.O
        L = self.L
        lw = self._lw
        body_pts = Lp[::-1] + R
        body_pts = [p for p in body_pts if p[1] <= bottom + 0.01]
        body = P(body_pts, True)
        fillp(cv, body, O.shirt)
        # света/тени ткани
        fillp(cv, crescent(body, light[0] * 0.10, light[1] * 0.04), O.shirt_sh, 0.65)
        cx = -ty * 0.08
        col = O.collar
        if col == "shirt":
            # планка, пуговицы, воротник с посадкой
            stroke(cv, [(cx + 0.005, 0.05), (cx + 0.01, 1.7)], 1.6 * lw, O.shirt_sh)
            for k in range(4):
                cv.drawCircle(cx + 0.03, 0.18 + k * 0.30, 0.016, paint("#EDE8DA"))
            for s_ in (-1, 1):
                nw = O.neck_w
                coll = P([(cx + s_ * (nw + 0.01), -0.13), (cx + s_ * (nw + 0.09), -0.03), (cx + s_ * 0.20, 0.12), (cx + s_ * 0.04, 0.10), (cx + s_ * 0.0, 0.03)], True)
                fillp(cv, coll, mix(O.shirt, "#FFFFFF", 0.14))
                fillp(cv, crescent(coll, 0, -0.02), O.shirt_sh, 0.5)
                stroke(cv, catmull([(cx + s_ * (nw + 0.01), -0.13), (cx + s_ * (nw + 0.09), -0.03), (cx + s_ * 0.20, 0.12), (cx + s_ * 0.04, 0.10), (cx + s_ * 0.0, 0.03)], True, 6), 2.2 * lw, INK, closed=True)
            # складка от наклона
            stroke(cv, qbez((cx - 0.45, 0.55), (cx - 0.25, 0.75), (cx - 0.08, 0.80)), 1.4 * lw, O.shirt_sh, a=0.8)
            stroke(cv, qbez((cx + 0.48, 0.5), (cx + 0.3, 0.7), (cx + 0.12, 0.78)), 1.4 * lw, O.shirt_sh, a=0.8)
        elif col in ("overshirt", "suit", "cardigan", "vest"):
            nw = O.neck_w
            inner = op(P([(cx - nw - 0.05, -0.08), (cx + nw + 0.05, -0.08), (cx + 0.25, 1.9), (cx - 0.25, 1.9)], True, False), body, "and")
            fillp(cv, inner, O.inner)
            fillp(cv, crescent(inner, 0.03, 0.0), O.inner_sh, 0.5)
            if col in ("overshirt",):
                # круглый ворот футболки
                stroke(cv, qbez((cx - nw - 0.02, -0.07), (cx, 0.08), (cx + nw + 0.02, -0.07)), 2.6 * lw, mix(O.inner, "#000000", 0.25))
            if col == "suit":
                # белая рубашка + бабочка/галстук не нужен: воротник рубашки
                for s_ in (-1, 1):
                    stroke(cv, [(cx + s_ * nw, -0.10), (cx + s_ * 0.05, 0.10)], 2.0 * lw, INK)
                cv.drawCircle(cx, 0.16, 0.014, paint("#2A2A2A"))
            for s_ in (-1, 1):
                w0 = nw + 0.03
                lapel = [(cx + s_ * w0, -0.12), (cx + s_ * (w0 + 0.13), -0.02), (cx + s_ * 0.22, 0.30), (cx + s_ * 0.16, 0.62 if col != "vest" else 0.5),
                         (cx + s_ * 0.20, 1.7), (cx + s_ * 1.2, 1.7), (cx + s_ * 1.2, -0.2)]
                lp = P(lapel, True, False)
                lp = op(lp, body, "and")
                fillp(cv, lp, O.shirt)
                fillp(cv, crescent(lp, light[0] * 0.08 * s_, 0), O.shirt_sh, 0.4)
                edge = [(cx + s_ * w0, -0.12), (cx + s_ * (w0 + 0.13), -0.02), (cx + s_ * 0.22, 0.30), (cx + s_ * 0.16, 0.62 if col != "vest" else 0.5), (cx + s_ * 0.20, 1.7)]
                stroke(cv, catmull(edge, False, 6), 2.4 * lw, INK)
                if col in ("overshirt", "suit"):
                    coll = P([(cx + s_ * w0, -0.12), (cx + s_ * (w0 + 0.12), -0.07), (cx + s_ * 0.30, 0.10), (cx + s_ * 0.22, 0.30), (cx + s_ * (w0 + 0.13), -0.02)], True)
                    fillp(cv, coll, mix(O.shirt, "#FFFFFF", 0.1))
                    fillp(cv, crescent(coll, 0, 0.03), O.shirt_sh, 0.6)
                    stroke(cv, catmull([(cx + s_ * w0, -0.12), (cx + s_ * (w0 + 0.12), -0.07), (cx + s_ * 0.30, 0.10), (cx + s_ * 0.22, 0.30), (cx + s_ * (w0 + 0.13), -0.02)], True, 6), 2.0 * lw, INK, closed=True, a=0.9)
                if O.texture == "knit":
                    def kn(s_=s_):
                        for k in range(10):
                            yy = 0.1 + k * 0.16
                            stroke(cv, [(cx + s_ * 0.24, yy), (cx + s_ * 0.6, yy + 0.02), (cx + s_ * 1.0, yy)], 1.0 * lw, O.shirt_sh, a=0.5)
                    clip_draw(cv, lp, kn)
            if col == "overshirt":
                # карман
                for s_ in (-1, 1):
                    pk = [(cx + s_ * 0.30, 0.42), (cx + s_ * 0.56, 0.42), (cx + s_ * 0.55, 0.66), (cx + s_ * 0.31, 0.66)]
                    stroke(cv, pk + [pk[0]], 1.5 * lw, O.shirt_sh, smooth=False)
            if col == "cardigan" and O.accent:
                cv.drawCircle(cx - 0.3, 0.25, 0.03, paint(O.accent))
        elif col in ("crew", "dress", "vneck", "scarf"):
            nw = O.neck_w
            if col == "crew":
                stroke(cv, qbez((cx - nw - 0.04, -0.06), (cx, 0.10), (cx + nw + 0.04, -0.06)), 3.0 * lw, O.shirt_sh)
            if col in ("dress", "vneck"):
                # вырез
                v = P([(cx - nw - 0.12, -0.05), (cx + nw + 0.12, -0.05), (cx, 0.30 if col == "vneck" else 0.12)], True)
                fillp(cv, v, L.skin)
                stroke(cv, [(cx - nw - 0.12, -0.05), (cx, 0.30 if col == "vneck" else 0.12), (cx + nw + 0.12, -0.05)], 2.2 * lw, INK, smooth=False)
                if O.texture == "lace":
                    for k in range(14):
                        a_ = k / 13
                        px = lerp(-0.6, 0.6, a_)
                        cv.drawCircle(cx + px, 0.12 + 0.05 * abs(px), 0.022, paint("#EDE3D6"))
            if col == "scarf":
                pass
        if O.texture == "knit" and col == "crew":
            def kn2():
                for k in range(12):
                    stroke(cv, [(-1, 0.1 + k * 0.14), (0, 0.13 + k * 0.14), (1, 0.1 + k * 0.14)], 1.0 * lw, O.shirt_sh, a=0.45)
            clip_draw(cv, body, kn2)
        stroke(cv, catmull(body_pts, True, 8), 3.0 * lw, INK, closed=True)

    def arm(self, cv, side_key, a, ty, slump, t, origin=None):
        """a: target (кадр, пиксели) или wrist_rel (единицы от яремной ямки), angle (рад, направление кисти),
        pose, bend (+1/-1), fs1/fs2 (ракурсное сокращение плеча/предплечья), hand_layer, obj(cv, hand_api) — предмет в кисти."""
        O = self.O
        L = self.L
        side = 1 if side_key == "r" else -1     # 'r' — правая по кадру
        sh = self.shoulder(side, ty, slump)
        l1 = 0.98 * a.get("fs1", 1.0)
        l2 = 0.88 * a.get("fs2", 1.0)
        if "target" in a and origin is not None:
            x0, y0, s0 = origin
            tgt = ((a["target"][0] - x0) / s0, (a["target"][1] - y0) / s0)
        else:
            tgt = a.get("wrist_rel", (side * 0.6, 1.2))
        if "bend" in a:
            el, wr = ik(sh, tgt, l1, l2, a["bend"])
        else:
            pv = a.get("pole")
            pole = (sh[0] + pv[0], sh[1] + pv[1]) if pv else (sh[0] + side * 0.10, sh[1] + 1.0)
            el, wr = pole_ik(sh, tgt, l1, l2, pole)
        lw = self._lw
        # силуэт руки
        def edge_pts(p0, p1, w0, w1):
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            return (p0[0] + nx * w0, p0[1] + ny * w0), (p0[0] - nx * w0, p0[1] - ny * w0), (p1[0] + nx * w1, p1[1] + ny * w1), (p1[0] - nx * w1, p1[1] - ny * w1)
        wu, we, ww = (0.215, 0.16, 0.105) if not O.female else (0.18, 0.135, 0.088)
        a1, b1, c1, d1 = edge_pts(sh, el, wu, we)
        a2, b2, c2, d2 = edge_pts(el, wr, we * 0.98, ww)
        # сторона «внешнего» края — где не сгиб
        cross = (el[0] - sh[0]) * (wr[1] - el[1]) - (el[1] - sh[1]) * (wr[0] - el[0])
        if cross > 0:
            outer = [a1, lerp2(a1, c1, 0.5), c1, a2, lerp2(a2, c2, 0.5), c2]
            inner = [d2, lerp2(b2, d2, 0.5), lerp2(d1, b2, 0.5), lerp2(b1, d1, 0.5), b1]
        else:
            outer = [b1, lerp2(b1, d1, 0.5), d1, b2, lerp2(b2, d2, 0.5), d2]
            inner = [c2, lerp2(a2, c2, 0.5), lerp2(c1, a2, 0.5), lerp2(a1, c1, 0.5), a1]
        sil = outer + inner
        armp = P(sil, True, True, 8)
        # рукав / кожа
        rolled = O.rolled
        cuff_t = 1 - rolled if rolled > 0 else 0.96
        cuff = lerp2(el, wr, cuff_t)
        fillp(cv, armp, O.sleeve)
        if rolled > 0:
            fa = P([lerp2(a2, c2, cuff_t), c2, d2, lerp2(b2, d2, cuff_t)], True, False)
            fa = op(armp, op(armp, fa, "diff"), "diff")
            skin_part = op(armp, P([lerp2(a2, c2, cuff_t - 0.02), (c2[0] + (c2[0] - a2[0]) * 0.2, c2[1] + (c2[1] - a2[1]) * 0.2),
                                     (d2[0] + (d2[0] - b2[0]) * 0.2, d2[1] + (d2[1] - b2[1]) * 0.2), lerp2(b2, d2, cuff_t - 0.02)], True, False), "and")
            fillp(cv, skin_part, L.skin)
            fillp(cv, crescent(skin_part, 0.0, -0.03), L.skin_sh, 0.4)
        fillp(cv, crescent(armp, -0.04 * side, -0.03), O.sleeve_sh, 0.45)
        # сгиб локтя
        stroke(cv, [lerp2(d1, b2, 0.35) if cross > 0 else lerp2(c1, a2, 0.35), el], 1.4 * lw, O.sleeve_sh if rolled < 0.5 else mix(L.skin_sh, INK, 0.3), a=0.8)
        # манжета
        cdx, cdy = wr[0] - el[0], wr[1] - el[1]
        n = math.hypot(cdx, cdy) or 1
        nx, ny = -cdy / n, cdx / n
        cw = ww * 1.25 if rolled == 0 else we * 1.05
        band = 0.05 if rolled > 0 else 0.03
        cb = P([(cuff[0] + nx * cw, cuff[1] + ny * cw), (cuff[0] - nx * cw, cuff[1] - ny * cw),
                (cuff[0] - nx * cw - cdx / n * band, cuff[1] - ny * cw - cdy / n * band), (cuff[0] + nx * cw - cdx / n * band, cuff[1] + ny * cw - cdy / n * band)], True, False)
        fillp(cv, cb, mix(O.sleeve, "#FFFFFF", 0.12))
        stroke(cv, [(cuff[0] + nx * cw, cuff[1] + ny * cw), (cuff[0] - nx * cw, cuff[1] - ny * cw)], 1.8 * lw, INK)
        stroke(cv, [(cuff[0] + nx * cw - cdx / n * band, cuff[1] + ny * cw - cdy / n * band), (cuff[0] - nx * cw - cdx / n * band, cuff[1] - ny * cw - cdy / n * band)], 1.6 * lw, INK, a=0.8)
        # контур (без линии через плечевой сустав)
        stroke(cv, catmull(outer, False, 8), 2.8 * lw, INK)
        stroke(cv, catmull(inner, False, 8)[:-4], 2.4 * lw, INK)
        # кисть
        ang = a.get("angle", math.atan2(wr[1] - el[1], wr[0] - el[0]))
        pose = a.get("pose", "relaxed")
        hside = a.get("hside", side if side > 0 else -1)
        hs = self.hand
        obj = a.get("obj")
        hl = a.get("hand_layer", "all")
        if obj is not None:
            hs.draw(cv, wr[0], wr[1], ang, 1.0, pose, hside, layer="back", lw=lw)
            cv.save()
            obj(cv, dict(wrist=wr, angle=ang, side=hside, hand=hs, pose=pose))
            cv.restore()
            hs.draw(cv, wr[0], wr[1], ang, 1.0, pose, hside, layer="front", lw=lw)
        else:
            hs.draw(cv, wr[0], wr[1], ang, 1.0, pose, hside, layer=hl, lw=lw)
        return dict(wrist=wr, elbow=el, shoulder=sh, angle=ang)
