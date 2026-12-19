"""Тело: торс с одеждой, руки по IK, кисти с суставами пальцев.

Контур рук и пальцев — «подложка»: сначала тушь шире, затем цвет уже. Так перекрытия
пальцев, манжет и предметов получают чистую линию без ручной обрисовки.
"""
from __future__ import annotations

import math

import skia

from engine.ink import C, INK, fill, hatch, ink_line, outline_path, paint, path_from


def _stroke(color, w, cap=skia.Paint.kRound_Cap):
    p = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=w, Color=C(color) if isinstance(color, str) else color)
    p.setStrokeCap(cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def tube(cv, pts, w, color, lw=2.4, ink=INK, w_end=None):
    """Тюбик с контуром (палец, рука, шея). w_end — сужение к концу."""
    if w_end is None:
        path = path_from(pts, closed=False, smooth=len(pts) > 2, steps=6)
        cv.drawPath(path, _stroke(ink, w + 2 * lw))
        cv.drawPath(path, _stroke(color, w))
        return
    # сужающийся: набор кругов-сегментов
    n = 14
    from engine.ink import catmull
    P = catmull(pts, False, 6) if len(pts) > 2 else pts
    import numpy as np
    arr = np.array(P)
    seg = np.linalg.norm(np.diff(arr, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)]) / max(1e-6, seg.sum())
    path = skia.Path()
    left, right = [], []
    for i in range(len(arr)):
        a = arr[max(0, i - 1)]
        b = arr[min(len(arr) - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) + 1e-9
        nx, ny = -dy / L, dx / L
        ww = (w + (w_end - w) * s[i]) / 2
        left.append((arr[i][0] + nx * ww, arr[i][1] + ny * ww))
        right.append((arr[i][0] - nx * ww, arr[i][1] - ny * ww))
    path.moveTo(*left[0])
    for q in left[1:]:
        path.lineTo(*q)
    # круглый конец
    e = arr[-1]
    path.arcTo(skia.Rect.MakeXYWH(e[0] - w_end / 2, e[1] - w_end / 2, w_end, w_end), math.degrees(math.atan2(left[-1][1] - e[1], left[-1][0] - e[0])), -180, False)
    for q in right[::-1]:
        path.lineTo(*q)
    path.close()
    cv.drawPath(path, _stroke(ink, 2 * lw))
    cv.drawPath(path, paint(color))
    return path


def ik2(shoulder, target, l1, l2, bend=1):
    """Двухзвенная IK. bend=+1/-1 — сторона локтя."""
    sx, sy = shoulder
    tx, ty = target
    dx, dy = tx - sx, ty - sy
    d = min(math.hypot(dx, dy), l1 + l2 - 1e-3)
    d = max(d, abs(l1 - l2) + 1e-3)
    a = math.atan2(dy, dx)
    cosb = (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)
    b = math.acos(max(-1, min(1, cosb)))
    ea = a + bend * b
    elbow = (sx + l1 * math.cos(ea), sy + l1 * math.sin(ea))
    wa = math.atan2(ty - elbow[1], tx - elbow[0])
    wrist = (elbow[0] + l2 * math.cos(wa), elbow[1] + l2 * math.sin(wa))
    return elbow, wrist


# ------------------------------------------------------------------ кисти
# Палец: (основание в долях ладони (x, y), направление (град), длины 3 фаланг, толщина)
FINGERS = {
    "index": ((0.50, -0.17), -6, (0.25, 0.16, 0.12), 0.135),
    "middle": ((0.53, -0.055), 0, (0.28, 0.18, 0.13), 0.14),
    "ring": ((0.51, 0.06), 6, (0.26, 0.16, 0.12), 0.13),
    "pinky": ((0.45, 0.165), 13, (0.20, 0.12, 0.10), 0.115),
}
THUMB = ((0.12, -0.17), -55, (0.21, 0.16, 0.13), 0.15)

POSES = {
    #          index            middle         ring          pinky         thumb
    "relaxed": ((12, 14, 10), (16, 18, 12), (20, 22, 14), (24, 24, 16), (10, 12, 8), 0),
    "point":   ((0, 2, 2), (70, 85, 60), (75, 85, 60), (80, 85, 60), (35, 30, 10), 0),
    "flat":    ((2, 4, 2), (2, 3, 2), (3, 4, 3), (5, 5, 3), (-5, 5, 3), 0),
    "grip":    ((55, 60, 40), (60, 65, 45), (62, 66, 45), (64, 66, 45), (20, 20, 10), 0),
    "pinch":   ((30, 40, 25), (55, 70, 40), (65, 75, 45), (70, 75, 45), (40, 15, 5), 0),
    "thumb":   ((50, 55, 35), (55, 60, 40), (58, 62, 40), (60, 62, 40), (-10, -6, -4), 0),
    "cup":     ((40, 45, 30), (42, 48, 30), (45, 50, 32), (48, 50, 34), (25, 15, 5), 0),
    "cover":   ((6, 8, 6), (6, 8, 6), (8, 10, 6), (10, 10, 8), (5, 8, 4), 0),
}


def finger_chain(base, ang, lens, curls, scale, flip):
    pts = [base]
    a = ang
    x, y = base
    for L, c in zip(lens, curls):
        a += c * flip
        x += math.cos(math.radians(a)) * L * scale
        y += math.sin(math.radians(a)) * L * scale
        pts.append((x, y))
    return pts


def hand(cv, wrist, angle, scale, pose="relaxed", side=1, skin="#EDBE9C", skin_sh="#CF937A", lw=2.2,
         back=True, blend=None, only=None):
    """Кисть. wrist — точка запястья, angle — направление пальцев (град), side=+1 правая / -1 левая.
    blend: (pose2, t) — плавный переход между позами. only: 'back'|'front' — рисовать часть
    (для обхвата предметов: пальцы за предметом / большой палец перед ним)."""
    cv.save()
    cv.translate(*wrist)
    cv.rotate(angle)
    flip = side
    cur = POSES[pose]
    if blend:
        p2, t = blend
        b = POSES[p2]
        cur = tuple(tuple(x + (y - x) * t for x, y in zip(c1, c2)) if isinstance(c1, tuple) else c1 for c1, c2 in zip(cur, b))
    s = scale

    def fpts(name, curls):
        (bx, by), a, lens, wd = FINGERS[name] if name != "thumb" else THUMB
        return finger_chain((bx * s, by * s * flip), a * flip, lens, curls, s, flip), wd * s

    fingers = [("pinky", cur[3]), ("ring", cur[2]), ("middle", cur[1]), ("index", cur[0])]
    if only in (None, "back"):
        for name, curls in fingers:
            pts, wd = fpts(name, curls)
            tube(cv, pts, wd, skin, lw, w_end=wd * 0.86)
            # складки суставов
            for j in (1, 2):
                if j < len(pts) - 1:
                    ax, ay = pts[j]
                    dx, dy = pts[j + 1][0] - pts[j - 1][0], pts[j + 1][1] - pts[j - 1][1]
                    L = math.hypot(dx, dy) + 1e-9
                    nx, ny = -dy / L, dx / L
                    ink_line(cv, [(ax - nx * wd * 0.22, ay - ny * wd * 0.22), (ax + nx * wd * 0.22, ay + ny * wd * 0.22)], lw * 0.55, INK, 3 + j, alpha=0.45)
            if back:
                tip = pts[-1]
                d = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
                L = math.hypot(*d) + 1e-9
                nail = (tip[0] - d[0] / L * wd * 0.35, tip[1] - d[1] / L * wd * 0.35)
                cv.drawOval(skia.Rect.MakeXYWH(nail[0] - wd * 0.22, nail[1] - wd * 0.2, wd * 0.44, wd * 0.4), paint("#F4D2BE", 0.9))
        # ладонь
        palm = [(0.0, -0.15 * flip * s), (0.30 * s, -0.23 * flip * s), (0.53 * s, -0.22 * flip * s), (0.56 * s, 0.0),
                (0.50 * s, 0.22 * flip * s), (0.28 * s, 0.24 * flip * s), (0.0, 0.15 * flip * s)]
        pp = path_from(palm, closed=True, smooth=True)
        fill(cv, pp, skin)
        cv.save()
        cv.clipPath(pp, skia.ClipOp.kIntersect, True)
        sh = skia.Path(pp)
        sh.offset(0, -0.06 * s * flip)
        d = skia.Op(pp, sh, skia.PathOp.kDifference_PathOp)
        if d is not None:
            cv.drawPath(d, paint(skin_sh, 0.6))
        cv.restore()
        outline_path(cv, pp, lw, INK, 7)
        # костяшки
        for name, _ in fingers:
            (bx, by), *_r = FINGERS[name]
            ink_line(cv, [(bx * s - 0.03 * s, by * s * flip - 0.02 * s), (bx * s - 0.01 * s, by * s * flip + 0.02 * s)], lw * 0.6, INK, 9, alpha=0.4)
    if only in (None, "front"):
        pts, wd = fpts("thumb", cur[4])
        tube(cv, pts, wd, skin, lw, w_end=wd * 0.85)
        tip = pts[-1]
        d = (pts[-1][0] - pts[-2][0], pts[-1][1] - pts[-2][1])
        L = math.hypot(*d) + 1e-9
        nail = (tip[0] - d[0] / L * wd * 0.33, tip[1] - d[1] / L * wd * 0.33)
        cv.drawOval(skia.Rect.MakeXYWH(nail[0] - wd * 0.2, nail[1] - wd * 0.18, wd * 0.4, wd * 0.36), paint("#F4D2BE", 0.9))
    cv.restore()


def hand_tip(wrist, angle, scale, pose, side, finger="index"):
    """Мировая позиция кончика пальца (для касаний экрана/бумаги)."""
    cur = POSES[pose]
    idx = {"index": 0, "middle": 1, "ring": 2, "pinky": 3, "thumb": 4}[finger]
    (bx, by), a, lens, wd = FINGERS[finger] if finger != "thumb" else THUMB
    pts = finger_chain((bx * scale, by * scale * side), a * side, lens, cur[idx], scale, side)
    x, y = pts[-1]
    ca, sa = math.cos(math.radians(angle)), math.sin(math.radians(angle))
    return (wrist[0] + x * ca - y * sa, wrist[1] + x * sa + y * ca)


# ------------------------------------------------------------------ рука целиком
def arm(cv, shoulder, target, l1, l2, w1, w2, sleeve, skin, bend=1, rolled=0.0, cuff=None, lw=2.6, sleeve_sh=None):
    """Рука от плеча к запястью. rolled — доля предплечья, открытая закатанным рукавом."""
    elbow, wrist = ik2(shoulder, target, l1, l2, bend)
    # плечевая часть
    tube(cv, [shoulder, elbow], w1, sleeve, lw)
    if rolled > 0:
        mid = (elbow[0] + (wrist[0] - elbow[0]) * (1 - rolled), elbow[1] + (wrist[1] - elbow[1]) * (1 - rolled))
        tube(cv, [mid, wrist], w2 * 0.86, skin, lw)
        tube(cv, [elbow, mid], w2 * 1.08, sleeve, lw)
        # валик закатанного рукава
        dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
        L = math.hypot(dx, dy) + 1e-9
        nx, ny = -dy / L, dx / L
        r = w2 * 0.62
        cv.drawPath(path_from([(mid[0] + nx * r, mid[1] + ny * r), (mid[0] - nx * r, mid[1] - ny * r)], False, False), _stroke(INK, w2 * 0.32 + 2 * lw))
        cv.drawPath(path_from([(mid[0] + nx * r, mid[1] + ny * r), (mid[0] - nx * r, mid[1] - ny * r)], False, False), _stroke(cuff or sleeve, w2 * 0.32))
    else:
        tube(cv, [elbow, wrist], w2, sleeve, lw)
        if cuff:
            dx, dy = wrist[0] - elbow[0], wrist[1] - elbow[1]
            L = math.hypot(dx, dy) + 1e-9
            c0 = (wrist[0] - dx / L * w2 * 0.35, wrist[1] - dy / L * w2 * 0.35)
            tube(cv, [c0, wrist], w2 * 1.04, cuff, lw)
    # складка у локтя
    ink_line(cv, [(elbow[0] - 4, elbow[1] - 3), (elbow[0] + 5, elbow[1] + 2)], lw * 0.8, INK, 12, alpha=0.6)
    return elbow, wrist


def torso(cv, cx, top, width, height, color, yaw=0.0, collar=None, inner=None, lw=2.8, shade_c=None,
          neck=None, skin="#EDBE9C", neck_w=None, open_front=False, seed=31):
    """Верх корпуса: плечи, грудь. yaw — поворот плеч (-1..1)."""
    w = width
    sh = abs(yaw)
    lx = cx - w / 2 * (1 - 0.18 * sh) + yaw * w * 0.06
    rx = cx + w / 2 * (1 - 0.18 * sh) + yaw * w * 0.06
    # шея
    if neck:
        nx, ny = neck
        nw = neck_w or width * 0.27
        tube(cv, [(nx, ny), (cx + yaw * w * 0.05, top + height * 0.08)], nw, skin, lw)
        # тень под подбородком
        cv.drawOval(skia.Rect.MakeXYWH(nx - nw * 0.5, ny - nw * 0.1, nw, nw * 0.55), paint("#9c6a5a", 0.35))
    pts = [(lx - w * 0.02, top + height), (lx, top + height * 0.42), (lx + w * 0.05, top + height * 0.16),
           (lx + w * 0.2, top + height * 0.04), (cx - w * 0.12 + yaw * w * 0.05, top), (cx + w * 0.12 + yaw * w * 0.05, top),
           (rx - w * 0.2, top + height * 0.04), (rx - w * 0.05, top + height * 0.16), (rx, top + height * 0.42), (rx + w * 0.02, top + height)]
    body = path_from(pts, closed=True, smooth=True, steps=6)
    fill(cv, body, color)
    if shade_c:
        cv.save()
        cv.clipPath(body, skia.ClipOp.kIntersect, True)
        s2 = skia.Path(body)
        s2.offset(-w * 0.10 * (1 if yaw >= 0 else -1), -height * 0.05)
        d = skia.Op(body, s2, skia.PathOp.kDifference_PathOp)
        if d is not None:
            cv.drawPath(d, paint(shade_c, 0.85))
        cv.restore()
    if inner:
        # внутренняя футболка в распахнутой рубашке
        ip = path_from([(cx - w * 0.11 + yaw * w * 0.08, top + 2), (cx + w * 0.11 + yaw * w * 0.08, top + 2),
                        (cx + w * 0.13 + yaw * w * 0.1, top + height), (cx - w * 0.13 + yaw * w * 0.1, top + height)], True, False)
        fill(cv, ip, inner)
        outline_path(cv, ip, lw * 0.8, INK, seed + 3)
    if collar:
        cl = path_from([(cx - w * 0.15 + yaw * w * 0.05, top - 4), (cx + yaw * w * 0.07, top + height * 0.16),
                        (cx + w * 0.15 + yaw * w * 0.05, top - 4)], False, True)
        cv.drawPath(cl, _stroke(INK, lw * 1.0))
        # лацканы
        for s in (-1, 1):
            lap = path_from([(cx + s * w * 0.15 + yaw * w * 0.05, top - 6), (cx + s * w * 0.21 + yaw * w * 0.05, top + height * 0.02),
                             (cx + s * w * 0.06 + yaw * w * 0.07, top + height * 0.28), (cx + s * w * 0.03 + yaw * w * 0.07, top + height * 0.14)], True, False)
            fill(cv, lap, collar)
            outline_path(cv, lap, lw * 0.9, INK, seed + 5 + s)
    outline_path(cv, body, lw, INK, seed)
    # складки ткани
    for i, (a, b) in enumerate((((lx + w * 0.18, top + height * 0.55), (lx + w * 0.28, top + height * 0.78)),
                                ((rx - w * 0.22, top + height * 0.5), (rx - w * 0.3, top + height * 0.8)))):
        ink_line(cv, [a, b], lw * 0.8, INK, seed + 9 + i, alpha=0.55)
    return body, (lx + w * 0.08, top + height * 0.13), (rx - w * 0.08, top + height * 0.13)
