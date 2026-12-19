"""Актёрская игра V2: отдельные кривые на каждый параметр, мотивированные моргания, липсинк только у говорящего."""
from __future__ import annotations

import math

from engine.anim import Track, EASE, clamp, lerp
from v2.face import Head, Expr
from v2.body import Figure
from v2.cast import ALL
from v2 import lipsync
from v2.edit import CUES

_FIG = {}


def figure(name, outfit=None):
    key = (name, outfit or name)
    if key not in _FIG:
        _FIG[key] = Figure(ALL[name], outfit or name, Head(ALL[name]))
    return _FIG[key]


def head(name):
    return figure(name).head


def T(*keys):
    """Дорожка: T((t, v), (t, v, 'out'), ...)."""
    return Track(list(keys))


def ev(tracks, t):
    return {k: (v(t) if callable(v) else v) for k, v in tracks.items()}


def blinks(t, times=(), period=3.4, seed=0, dur=0.15):
    """Моргание: явные (мотивированные — на смене мысли/взгляда) + редкие фоновые."""
    v = 0.0
    allt = list(times)
    k = 0
    tt = 0.7 + (seed * 0.37) % 1.3
    while tt < t + 1:
        allt.append(tt)
        k += 1
        tt += period * (0.75 + 0.5 * ((math.sin(seed * 12.9 + k * 78.2) * 43758.5) % 1))
    for b in allt:
        if b - 0.02 <= t <= b + dur:
            u = (t - b) / dur
            v = max(v, (u / 0.35) if u < 0.35 else 1 - (u - 0.35) / 0.65)
    return clamp(v)


def speaking(name, g):
    """Активная реплика персонажа в момент g мастер-таймлайна → (dubl_id, t_local) | None."""
    for lid, (t0, spk, take) in CUES.items():
        if spk != name:
            continue
        d = lipsync.duration(take)
        if t0 - 0.05 <= g <= t0 + d + 0.05:
            return take, g - t0
    return None


def expr(name, g, vals, blink_times=(), seed=None):
    """vals — оценённые кривые (gx, gy, target, lid, lower, brow_in, brow_out, knit, smile, asym, press, glasses_dy, blush ...).
    Рот: если персонаж говорит — визем-формы; иначе — заданные кривыми (smile/press), губы сомкнуты."""
    e = Expr()
    for k, v in vals.items():
        if hasattr(e, k):
            setattr(e, k, v)
    sp = speaking(name, g)
    if sp:
        m = lipsync.mouth(sp[0], sp[1], gain=vals.get("talk_gain", 1.0))
        e.open = max(e.open, m["open"])
        e.round = m["round"] * (1 - 0.5 * e.smile)
        e.wide = max(e.wide, m["wide"] * 0.8)
        e.closed = m["closed"]
        e.teeth = max(e.teeth, m["teeth"] * 0.6)
        e.laugh = max(e.laugh, m["laugh"])
        # речь оживляет брови чуть-чуть по громкости (не синхронно с губами)
        e.brow_in += 0.12 * lipsync.level(sp[0], max(0.0, sp[1] - 0.08))
    if seed is None:
        seed = sum(map(ord, name))
    e.blink = max(e.blink, blinks(g, blink_times, seed=seed))
    return e
