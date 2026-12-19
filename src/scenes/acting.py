"""Игра персонажей: речь (виземы), мигание, дыхание, микродвижения головы."""
from __future__ import annotations

import math

from characters.head import Face
from engine.anim import blink_curve, clamp, ease_in_out
from engine.ink import hash01, vnoise
from engine.lipsync import duration, mouth
from timeline.edit import CUES, SPEAKER


def speaking(spk, g):
    """(open, wide, line_id, local_t) для говорящего spk в глобальное время g."""
    for lid, t0 in CUES.items():
        if SPEAKER.get(lid) != spk:
            continue
        t = g - t0
        if 0 <= t < duration(lid) + 0.05:
            o, w = mouth(lid, t)
            return o, w, lid, t
    return 0.0, 0.0, None, 0.0


def blink_times(seed, t0=0.0, t1=100.0, extra=()):
    out = list(extra)
    t = t0 + 0.6 + hash01(seed, 1) * 1.5
    k = 0
    while t < t1:
        out.append(t)
        # иногда двойное мигание
        if hash01(seed, k, 7) > 0.82:
            out.append(t + 0.28)
        t += 2.3 + hash01(seed, k) * 2.4
        k += 1
    return sorted(out)


_BT = {}


def blink(who, g, extra=()):
    key = (who, tuple(extra))
    if key not in _BT:
        _BT[key] = blink_times(hash(who) % 1000, 0, 95, extra)
    return blink_curve(g, _BT[key])


def face(who, g, base: dict | None = None, talk_gain=1.0, extra_blinks=()):
    """Собрать Face: базовые параметры + речь + мигание + дыхание/микродвижения."""
    b = dict(base or {})
    o, w, lid, lt = speaking(who, g)
    seed = hash(who) % 97
    # микродвижения головы (живость), сильнее во время речи
    amp = 1.0 + 1.6 * o
    b.setdefault("yaw", 0.0)
    b.setdefault("pitch", 0.0)
    b.setdefault("roll", 0.0)
    b["yaw"] += 0.018 * vnoise(g * 0.7, seed) * amp
    b["pitch"] += 0.015 * vnoise(g * 0.9, seed + 3) * amp + 0.03 * o * math.sin(g * 9.0)
    b["roll"] += 0.9 * vnoise(g * 0.5, seed + 5) * amp
    mo = b.pop("mouth_open", 0.0)
    mw = b.pop("mouth_wide", 0.0)
    b["mouth_open"] = max(mo, o * talk_gain)
    b["mouth_wide"] = mw * (1 - min(1, o * 2)) + w * min(1, o * 2) if o > 0.01 else mw
    if o > 0.05:  # брови «подпрыгивают» на ударениях
        lift = 0.18 * o
        b["brow_l"] = b.get("brow_l", 0.0) + lift
        b["brow_r"] = b.get("brow_r", 0.0) + lift
    bl = blink(who, g, extra_blinks)
    b["blink"] = max(b.get("blink", 0.0), bl)
    return Face(**b)


def breathe(g, who, amp=4.0):
    seed = hash(who) % 31
    return amp * math.sin(g * 2 * math.pi / (3.6 + seed * 0.03) + seed)


def mix_face(a: dict, b: dict, u: float) -> dict:
    u = clamp(u)
    out = dict(a)
    for k, v in b.items():
        if k == "gaze":
            ga = a.get("gaze", (0.0, 0.0))
            out[k] = (ga[0] + (v[0] - ga[0]) * u, ga[1] + (v[1] - ga[1]) * u)
        else:
            out[k] = a.get(k, 0.0) + (v - a.get(k, 0.0)) * u
    return out


def keyed_face(g, keys):
    """keys: [(t, dict)] — переход между выражениями со сглаживанием."""
    if g <= keys[0][0]:
        return dict(keys[0][1])
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if g < t1:
            u = ease_in_out((g - t0) / max(1e-6, t1 - t0))
            # переход занимает максимум 0.35 с в конце интервала (удержание позы)
            span = t1 - t0
            if span > 0.35:
                u = ease_in_out(clamp((g - (t1 - 0.35)) / 0.35))
            return mix_face(a, b, u)
    return dict(keys[-1][1])
