"""V3: движущаяся типографика. Три режима из одного файла времени (v3.edit):
dialog — тёплый белый жирный гротеск без коробки, мягкая тень/локальное затемнение, ≤1 акцент;
strong — крупное слово/число (золото, кремовая капсула, винный акцент), вход 96→103→100 %;
hint — короткая подсказка рядом с телефоном с тонкой линией к цели (не похожа на кнопку приложения).
Глифы измеряются шрифтом (Inter Display, OFL), позиции кэшируются; соседние слова не «едут»."""
from __future__ import annotations

import math
from functools import lru_cache

import skia

from engine.anim import clamp, ease_out, ease_in_out
from engine.ink import font as _font, C
from v2 import lipsync
from v3 import edit as E

FPS = 24
CREAM = "#FFF6E8"
GOLD = "#F2B544"
GOLD2 = "#FFD98A"
WINE = "#8E2F4A"
PLUM = "#24161F"
DARK_TEXT = "#3A1F2C"
MAXW = 880


def font(w, size):
    return _font(w, size)


def P(color, a=1.0):
    p = skia.Paint(AntiAlias=True)
    p.setColor(C(color, a))
    return p


# ------------------------------------------------------------------ время реплик и слов
def cue_start(k):
    return E.CUES[k][0]


def cue_take(k):
    return E.CUES[k][2]


def cue_seg(k):
    return E.CUES[k][3]


def cue_dur(k):
    seg = cue_seg(k)
    if seg:
        return seg[1] - seg[0]
    return lipsync.duration(cue_take(k))


@lru_cache(maxsize=64)
def cue_words(k):
    """[(слово, t0, t1)] в секундах мастера (по выравниванию конкретного дубля)."""
    st = cue_start(k)
    seg = cue_seg(k)
    out = []
    for w, a, b in lipsync.words(cue_take(k)):
        if seg:
            if a < seg[0] - 0.02 or a > seg[1]:
                continue
            a -= seg[0]; b -= seg[0]
        out.append((w, st + a, st + b))
    return out


def word_time(k, i):
    return cue_words(k)[i][1]


# ------------------------------------------------------------------ вёрстка
@lru_cache(maxsize=512)
def layout(text, weight, size, maxw=MAXW):
    """Перенос по словам (не по символам), измерение ширины. → [(строка, ширина)]."""
    f = font(weight, size)
    words = text.split(" ")
    lines, cur = [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if f.measureText(test.replace("\u00a0", " ")) > maxw and cur:
            lines.append(cur)
            cur = w
        else:
            cur = test
    if cur:
        lines.append(cur)
    # баланс двух строк: не оставлять одно короткое слово внизу
    if len(lines) == 2 and f.measureText(lines[1]) < 0.35 * f.measureText(lines[0]):
        ws = text.split(" ")
        best = None
        for i in range(1, len(ws)):
            a, b = " ".join(ws[:i]), " ".join(ws[i:])
            wa, wb = f.measureText(a), f.measureText(b)
            if max(wa, wb) <= maxw:
                sc = abs(wa - wb)
                if best is None or sc < best[0]:
                    best = (sc, [a, b])
        if best:
            lines = best[1]
    return tuple((ln, f.measureText(ln.replace("\u00a0", " "))) for ln in lines)


def _draw_line(cv, line, x_center, y, f, color, accent=None, accent_color=GOLD, a=1.0):
    """Строка с одним выделенным словом/фразой; позиции слов — из ширины, цвет не меняет кернинг."""
    text = line.replace("\u00a0", " ")
    w = f.measureText(text)
    x = x_center - w / 2
    if accent and accent in text:
        i = text.index(accent)
        pre, mid, post = text[:i], accent, text[i + len(accent):]
        for chunk, col in ((pre, color), (mid, accent_color), (post, color)):
            if chunk:
                cv.drawString(chunk, x, y, f, P(col, a))
                x += f.measureText(chunk)
    else:
        cv.drawString(text, x, y, f, P(color, a))
    return w


def _shadow_text(cv, lines, cx, y0, lh, f, a, dark=False):
    """Мягкая тень под буквами + лёгкое локальное затемнение (или светлый ореол для тёмного текста)."""
    wmax = max(w for _, w in lines)
    hh = lh * len(lines)
    glow = skia.Paint(AntiAlias=True)
    glow.setColor(C("#FFF8EE" if dark else "#0B0710", (0.55 if dark else 0.30) * a))
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 38))
    cv.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(cx - wmax / 2 - 30, y0 - lh * 0.95, wmax + 60, hh + lh * 0.35), 60, 60), glow)
    sh = skia.Paint(AntiAlias=True)
    sh.setColor(C("#FFFFFF" if dark else "#000000", (0.7 if dark else 0.55) * a))
    sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    for i, (ln, w) in enumerate(lines):
        cv.drawString(ln.replace("\u00a0", " "), cx - w / 2, y0 + i * lh + 3, f, sh)


# ------------------------------------------------------------------ события
def _dialog_parts(ev):
    res = _dialog_parts_raw(ev)
    # следующая реплика (любая) обрезает хвост текущей: две фразы на экране одновременно не стоят
    starts = _starts()
    out = []
    for txt, t0, t1 in res:
        nxt = [x for x in starts if x > t0 + 0.01]
        if nxt:
            t1 = min(t1, nxt[0] - 4 / FPS - 0.02)
        out.append((txt, t0, t1))
    return out


_ST = []


def _starts():
    if not _ST:
        _ST.extend(sorted(p[1] for e in E.TYPO if e["kind"] == "dialog" and not e.get("srt_only") for p in _dialog_parts_raw(e)))
    return _ST


def _dialog_parts_raw(ev):
    k = ev["cue"]
    words = cue_words(k)
    st, dur = cue_start(k), cue_dur(k)
    end = st + dur
    if ev.get("parts"):
        res = []
        for i, (txt, (w0, w1)) in enumerate(ev["parts"]):
            t0 = words[min(w0, len(words) - 1)][1] - 0.08
            if i + 1 < len(ev["parts"]):
                t1 = words[min(ev["parts"][i + 1][1][0], len(words) - 1)][1] - 0.10
            else:
                t1 = end + 0.40
            res.append((txt, t0, t1))
        return res
    return [(E.TEXT[k], st - 0.06, (ev.get("t_end") or end + 0.45))]


def events_at(g):
    out = []
    for ev in E.TYPO:
        if ev["kind"] == "dialog":
            for (txt, t0, t1) in _dialog_parts(ev):
                if t0 - 0.01 <= g <= t1 + 0.2:
                    out.append(("dialog", ev, txt, t0, t1))
        else:
            if ev["t0"] - 0.01 <= g <= ev["t1"] + 0.25:
                out.append((ev["kind"], ev, ev["text"], ev["t0"], ev["t1"]))
    return out


def env(g, t0, t1, fin=5, fout=4):
    """вход 4–7 кадров, выход 3–5: → (alpha, вход 0..1)."""
    if g < t0 or g > t1 + fout / FPS:
        return 0.0, 0.0
    u = clamp((g - t0) / (fin / FPS))
    v = 1 - clamp((g - t1) / (fout / FPS)) if g > t1 else 1.0
    return min(ease_out(u), ease_in_out(v)), ease_out(u)


def draw_dialog(cv, ev, txt, t0, t1, g, zone_override=None):
    a, u = env(g, t0, t1)
    if a <= 0:
        return
    dark = ev.get("tone") == "dark"
    f = font("Bold", 62)
    lines = layout(txt, "Bold", 62)
    lh = 76
    cy = zone_override if zone_override is not None else ev["zone"]
    y0 = cy - (len(lines) - 1) * lh / 2 + 22 + 14 * (1 - u)
    _shadow_text(cv, lines, E.W * 0.4583, y0, lh, f, a, dark)
    col = DARK_TEXT if dark else CREAM
    acc = ev.get("accent")
    for i, (ln, w) in enumerate(lines):
        _draw_line(cv, ln, E.W * 0.4583, y0 + i * lh, f, col, accent=acc if acc and acc in ln else None,
                   accent_color=WINE if dark else GOLD, a=a)


def draw_strong(cv, text, x, y, g, t0, t1, style="gold", size=104, a_mul=1.0):
    """Сильная мысль: золото / кремовая капсула / винный акцент. Масштаб 96→103→100 %, лёгкая подача вверх."""
    a, u = env(g, t0, t1, fin=7, fout=4)
    a *= a_mul
    if a <= 0:
        return None
    k = 0.96 + 0.07 * math.sin(min(1.0, u) * math.pi * 0.75) if u < 1 else 1.0
    if u >= 1:
        k = 1.0
    f = font("Black", size)
    w = f.measureText(text)
    cv.save()
    cv.translate(x, y + 12 * (1 - u))
    cv.scale(k, k)
    asc = size * 0.72
    if style == "gold":
        sh = P("#000000", 0.5 * a)
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
        cv.drawString(text, -w / 2 + 4, asc / 2 + 8, f, sh)
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, -asc / 2), skia.Point(0, asc / 2)],
                                                   [C(GOLD2, a), C("#E39A2E", a)]))
        cv.drawString(text, -w / 2, asc / 2, f, p)
    else:
        padx, pady = size * 0.34, size * 0.20
        bg = CREAM if style == "capsule" else WINE
        fg = PLUM if style == "capsule" else CREAM
        rect = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-w / 2 - padx, -asc / 2 - pady, w + 2 * padx, asc + 2 * pady), size * 0.3, size * 0.3)
        sh = P("#000000", 0.35 * a)
        sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
        cv.save(); cv.translate(0, 8); cv.drawRRect(rect, sh); cv.restore()
        cv.drawRRect(rect, P(bg, a))
        cv.drawString(text, -w / 2, asc / 2, f, P(fg, a))
    cv.restore()
    return (x - w / 2, y - asc / 2, w, asc)


def draw_hint(cv, text, pos, target, g, t0, t1):
    """Подсказка действия: тёмно-сливовая плашка с золотой кромкой, тонкая пунктирная линия к цели и кольцо."""
    a, u = env(g, t0, t1, fin=6, fout=4)
    if a <= 0:
        return
    f = font("SemiBold", 36)
    w = f.measureText(text)
    x, y = pos
    bw, bh = w + 52, 66
    if target is not None:
        lp = skia.Paint(AntiAlias=True)
        lp.setColor(C(GOLD, 0.9 * a)); lp.setStyle(skia.Paint.kStroke_Style); lp.setStrokeWidth(3)
        lp.setPathEffect(skia.DashPathEffect.Make([10, 8], 0))
        ex, ey = target
        sx = x if abs(ex - x) < bw / 2 else (x - bw / 2 if ex < x else x + bw / 2)
        sy = y + bh / 2 if ey > y else y - bh / 2
        if abs(ex - x) >= bw / 2:
            sy = y
        k = ease_out(clamp((g - t0 - 0.1) / 0.3))
        path = skia.Path(); path.moveTo(sx, sy); path.lineTo(sx + (ex - sx) * k, sy + (ey - sy) * k)
        cv.drawPath(path, lp)
        if k > 0.95:
            rp = skia.Paint(AntiAlias=True); rp.setColor(C(GOLD, a)); rp.setStyle(skia.Paint.kStroke_Style); rp.setStrokeWidth(3.5)
            cv.drawCircle(ex, ey, 13, rp)
    cv.save()
    cv.translate(x, y + 10 * (1 - u))
    rect = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(-bw / 2, -bh / 2, bw, bh), bh / 2, bh / 2)
    sh = P("#000000", 0.35 * a); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 12))
    cv.save(); cv.translate(0, 6); cv.drawRRect(rect, sh); cv.restore()
    cv.drawRRect(rect, P(PLUM, 0.94 * a))
    bp = skia.Paint(AntiAlias=True); bp.setColor(C(GOLD, a)); bp.setStyle(skia.Paint.kStroke_Style); bp.setStrokeWidth(2.5)
    cv.drawRRect(rect, bp)
    cv.drawString(text, -w / 2, 13, f, P(GOLD2, a))
    cv.restore()


def draw_all(cv, g, kinds=("dialog", "strong", "hint"), zones=None):
    """Все события текущего кадра. zones: {cue: y} — переопределение зоны сценой (на всю фразу)."""
    for kind, ev, txt, t0, t1 in events_at(g):
        if kind not in kinds:
            continue
        if kind == "dialog":
            if ev.get("srt_only"):
                continue
            z = (zones or {}).get(ev["cue"])
            draw_dialog(cv, ev, txt, t0, t1, g, z)
        elif kind == "strong":
            x, y = ev["anchor"] or (E.W * 0.4583, ev["zone"])
            draw_strong(cv, txt, x, y, g, t0, t1, ev.get("style", "gold"), ev.get("size", 104))
        elif kind == "hint":
            draw_hint(cv, txt, ev["pos"], ev.get("target"), g, t0, t1)


def srt_entries():
    """Полная речь для SRT: одна запись на реплику (длинные — по смысловым частям), без «прыгающих» слов."""
    out = []
    for ev in E.TYPO:
        if ev["kind"] != "dialog":
            continue
        k = ev["cue"]
        if k == "L01":
            out.append((cue_start(k), cue_start(k) + cue_dur(k) + 0.4, E.TEXT[k]))
            continue
        for txt, t0, t1 in _dialog_parts(ev):
            out.append((max(0, t0), t1, txt))
    out.sort()
    # без наложений
    for i in range(len(out) - 1):
        if out[i][1] > out[i + 1][0] - 0.04:
            out[i] = (out[i][0], out[i + 1][0] - 0.04, out[i][2])
    return out
