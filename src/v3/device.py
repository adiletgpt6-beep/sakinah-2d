"""V3: единый смартфон для записей и рисованных экранов.

Один источник геометрии: центр, высота дисплея, три угла поворота → перспективная матрица CSS(390×844) → кадр.
Этой матрицей рисуются корпус, грань, стекло (маска со штатным скруглением), содержимое, блик,
касание, обводки и выноски. Отношение сторон дисплея всегда 390:844, содержимое вписано целиком
(никаких окон/кропов). Каждый вызов draw() пишет строку в геометрический лог (см. LOG).
"""
from __future__ import annotations

import math

import skia

from engine.ink import paint as _paint, mix


def paint(color, a=1.0, style=None, width=1.0):
    p = _paint(color, a)
    if style == "stroke":
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    return p

CSS_W, CSS_H = 390.0, 844.0
DISPLAY_R = 47.0          # скругление дисплея (CSS), как у 6,1" телефона
BEZEL = 10.6              # рамка вокруг стекла (CSS) → 12–16 px кадра при высоте стекла 960–1270 px
BODY_R = DISPLAY_R + BEZEL
DEPTH = 0.052             # толщина корпуса относительно высоты дисплея
FOCAL = 2600.0
SAMP = skia.SamplingOptions(skia.CubicResampler.Mitchell())
INK = "#1A1622"

LOG: list = []            # [{shot, t, corners, body, s, yaw, ...}] — заполняется в режиме проверки
LOG_ON = [False]
CTX = {"shot": None, "t": 0.0}


def rrect(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def fit(box_w, box_h):
    """Наибольший дисплей 390:844 внутри поля box_w×box_h → (w, h)."""
    s = min(box_w / CSS_W, box_h / CSS_H)
    return CSS_W * s, CSS_H * s


class Device:
    """cx, cy — центр дисплея в кадре; h — высота дисплея (px). yaw (вокруг вертикали), pitch, roll — радианы."""

    def __init__(self, cx, cy, h, yaw=0.0, pitch=0.0, roll=0.0, case="#22202A", frame="#C9C3CF", z=0.0):
        self.cx, self.cy, self.h = cx, cy, h
        self.s = h / CSS_H
        self.w = CSS_W * self.s
        self.yaw, self.pitch, self.roll, self.z = yaw, pitch, roll, z
        self.case, self.frame = case, frame
        self.m = self._matrix(0.0)
        self.mb = self._matrix(-DEPTH * h)       # задняя плоскость (для грани)

    # --- 3D → 2D
    def _proj(self, X, Y, Z):
        cy_, sy_ = math.cos(self.yaw), math.sin(self.yaw)
        cp, sp = math.cos(self.pitch), math.sin(self.pitch)
        cr, sr = math.cos(self.roll), math.sin(self.roll)
        # roll (в плоскости), затем pitch (вокруг X), затем yaw (вокруг Y)
        x, y = X * cr - Y * sr, X * sr + Y * cr
        z = Z
        y, z = y * cp - z * sp, y * sp + z * cp
        x, z = x * cy_ + z * sy_, -x * sy_ + z * cy_
        z = z + self.z
        k = FOCAL / (FOCAL - z)
        return self.cx + x * k, self.cy + y * k

    def _matrix(self, Z):
        s = self.s
        src, dst = [], []
        for (u, v) in ((0, 0), (CSS_W, 0), (CSS_W, CSS_H), (0, CSS_H)):
            src.append(skia.Point(u, v))
            X, Y = (u - CSS_W / 2) * s, (v - CSS_H / 2) * s
            dst.append(skia.Point(*self._proj(X, Y, Z)))
        m = skia.Matrix()
        m.setPolyToPoly(src, dst)
        return m

    # --- API
    def map(self, pt):
        p = self.m.mapXY(float(pt[0]), float(pt[1]))
        return (p.x(), p.y())

    def corners(self):
        return [self.map(p) for p in ((0, 0), (CSS_W, 0), (CSS_W, CSS_H), (0, CSS_H))]

    def display_path(self):
        p = rrect(0, 0, CSS_W, CSS_H, DISPLAY_R)
        p.transform(self.m)
        return p

    def body_path(self, back=False):
        p = rrect(-BEZEL, -BEZEL, CSS_W + 2 * BEZEL, CSS_H + 2 * BEZEL, BODY_R)
        p.transform(self.mb if back else self.m)
        return p

    def bbox(self):
        return self.body_path().computeTightBounds()

    def draw(self, cv, content=None, a=1.0, lit=1.0, glare=0.0, shadow=0.35, ground=None, back=False, log=True, label=None):
        """content(cv) рисует в CSS-координатах 390×844 (запись или рисованный экран).
        glare 0..1 — короткий блик по грани при повороте. back=True — вид со спинки."""
        body_f, body_b = self.body_path(), self.body_path(back=True)
        # контактная/падающая тень
        if shadow > 0:
            sh = skia.Path(body_f)
            sh.offset(self.h * 0.012, self.h * 0.03)
            pt = paint("#000000", shadow * a)
            pt.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, self.h * 0.025))
            cv.drawPath(sh, pt)
        if ground is not None:  # тень на поверхности под телефоном (y стола)
            g = paint("#000000", 0.25 * a)
            g.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, self.h * 0.02))
            cv.drawOval(skia.Rect.MakeXYWH(self.cx - self.w * 0.55, ground - self.h * 0.02, self.w * 1.1, self.h * 0.04), g)
        # грань (толщина): задняя плоскость + объединение
        side = skia.Op(body_b, body_f, skia.PathOp.kUnion_PathOp) or body_b
        cv.drawPath(side, paint(mix(self.frame, "#000000", 0.45), a))
        # боковые кнопки (на грани, видны при повороте)
        self._buttons(cv, a)
        cv.drawPath(body_f, paint(self.frame, a))
        inner = rrect(-BEZEL * 0.55, -BEZEL * 0.55, CSS_W + BEZEL * 1.1, CSS_H + BEZEL * 1.1, DISPLAY_R + BEZEL * 0.55)
        inner.transform(self.m)
        cv.drawPath(inner, paint("#0B0A10", a))
        if back:
            self._back(cv, a)
        else:
            disp = self.display_path()
            cv.save()
            cv.clipPath(disp, skia.ClipOp.kIntersect, True)
            cv.drawPath(disp, paint("#0E0D14", a))
            if content is not None:
                cv.save()
                cv.concat(self.m)
                if a < 1:
                    cv.saveLayerAlpha(skia.Rect.MakeWH(CSS_W, CSS_H), int(255 * a))
                content(cv)
                if a < 1:
                    cv.restore()
                cv.restore()
            if lit < 1:
                cv.drawPath(disp, paint("#000000", (1 - lit) * a))
            cv.restore()
            # фронтальная камера в рамке над стеклом — одна и та же во всех планах
            c = self.map((CSS_W / 2, -BEZEL * 0.5))
            cv.drawCircle(c[0], c[1], max(1.5, 2.6 * self.s), paint("#2A2C3A", a))
        # тонкая кромка стекла и контур корпуса
        st = paint(INK, a, style="stroke", width=max(1.6, 1.3 * self.s))
        cv.drawPath(body_f, st)
        if glare > 0.01:
            self._glare(cv, glare * a)
        if log and LOG_ON[0]:
            LOG.append(dict(shot=CTX["shot"], t=round(CTX["t"], 4), label=label, s=round(self.s, 4),
                            corners=[[round(v, 1) for v in p] for p in self.corners()],
                            body=[round(v, 1) for v in (lambda r: (r.left(), r.top(), r.right(), r.bottom()))(self.bbox())],
                            yaw=round(self.yaw, 3), pitch=round(self.pitch, 3), roll=round(self.roll, 3)))
        return self

    def _buttons(self, cv, a):
        side = 1 if self.yaw < 0 else -1          # видимая боковая грань
        if abs(self.yaw) < 0.04:
            return
        x = CSS_W + BEZEL if side > 0 else -BEZEL
        for (y0, y1) in ((150, 215), (240, 305)) if side < 0 else ((200, 300),):
            pa = self.map((x, y0)); pb = self.map((x, y1))
            pa2 = self.mb.mapXY(x, y0); pb2 = self.mb.mapXY(x, y1)
            path = skia.Path()
            path.moveTo(*pa); path.lineTo(*pb); path.lineTo(pb2.x(), pb2.y()); path.lineTo(pa2.x(), pa2.y()); path.close()
            cv.drawPath(path, paint(mix(self.frame, "#000000", 0.25), a))

    def _back(self, cv, a):
        cv.save()
        cv.concat(self.m)
        cv.drawPath(rrect(-BEZEL * 0.55, -BEZEL * 0.55, CSS_W + BEZEL * 1.1, CSS_H + BEZEL * 1.1, DISPLAY_R + BEZEL * 0.55), paint(self.case, a))
        cam = rrect(CSS_W - 30 - 150, 26, 150, 150, 40)
        cv.drawPath(cam, paint(mix(self.case, "#FFFFFF", 0.12), a))
        for (x, y) in ((CSS_W - 140, 66), (CSS_W - 70, 66), (CSS_W - 105, 136)):
            cv.drawCircle(x, y, 26, paint("#0A0A10", a))
            cv.drawCircle(x - 7, y - 7, 6, paint("#5A6070", 0.6 * a))
        cv.restore()

    def _glare(self, cv, k):
        """Один короткий мягкий блик вдоль грани корпуса (не по рабочей области)."""
        side = 1 if self.yaw >= 0 else -1
        x = -BEZEL * 0.7 if side > 0 else CSS_W + BEZEL * 0.7
        pts = [self.map((x, y)) for y in (60, CSS_H * 0.5, CSS_H - 60)]
        p = skia.Path()
        p.moveTo(*pts[0]); p.quadTo(*pts[1], *pts[2])
        pt = paint("#FFFFFF", 0.55 * k, style="stroke", width=max(2, 3 * self.s))
        pt.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 2.5 * self.s))
        cv.drawPath(p, pt)


def image_content(img, src_wh=None):
    """Запись (физ. пиксели = CSS×DPR) → вписать целиком в 390×844. Отношение сторон сверяется."""
    def draw(cv):
        iw, ih = img.width(), img.height()
        r_img, r_css = iw / ih, CSS_W / CSS_H
        if abs(r_img / r_css - 1) > 0.01:
            raise ValueError(f"кадр записи {iw}×{ih} не 390:844 — пересними, не обрезай")
        cv.drawImageRect(img, skia.Rect.MakeWH(CSS_W, CSS_H), SAMP, skia.Paint(AntiAlias=True))
    return draw


def callout(cv, dev, src_rect, img, dst_center, scale, a=1.0, line_a=0.8, color="#E8C27A", radius=18):
    """Выноска: реальный фрагмент записи src_rect (CSS x,y,w,h) увеличен в свободном поле рядом с телефоном
    и соединён тонкой линией с источником (та же матрица). Источник не закрывается."""
    x, y, w, h = src_rect
    W_, H_ = w * scale, h * scale
    dx, dy = dst_center[0] - W_ / 2, dst_center[1] - H_ / 2
    # рамка источника на стекле
    sp = rrect(x - 3, y - 3, w + 6, h + 6, 10)
    sp.transform(dev.m)
    cv.drawPath(sp, paint(color, a * 0.95, style="stroke", width=3))
    # линия от края источника к выноске
    s_pt = dev.map((x + w / 2, y + h / 2))
    e_pt = (dst_center[0], dst_center[1])
    ln = paint(color, a * line_a, style="stroke", width=2.5)
    path = skia.Path(); path.moveTo(*s_pt); path.lineTo(*e_pt)
    cv.save()
    cv.clipPath(sp, skia.ClipOp.kDifference, True)
    card = rrect(dx - 10, dy - 10, W_ + 20, H_ + 20, radius)
    cv.clipPath(card, skia.ClipOp.kDifference, True)
    cv.drawPath(path, ln)
    cv.restore()
    sh = skia.Path(card); sh.offset(0, 10)
    shp = paint("#000000", 0.35 * a); shp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
    cv.drawPath(sh, shp)
    cv.drawPath(card, paint("#FFFFFF", a))
    cv.save()
    cv.clipPath(rrect(dx, dy, W_, H_, radius - 6), skia.ClipOp.kIntersect, True)
    sc = img.width() / CSS_W
    p = skia.Paint(AntiAlias=True); p.setAlphaf(a)
    cv.drawImageRect(img, skia.Rect.MakeXYWH(x * sc, y * sc, w * sc, h * sc), skia.Rect.MakeXYWH(dx, dy, W_, H_), SAMP, p)
    cv.restore()
    cv.drawPath(card, paint(color, a, style="stroke", width=3))
