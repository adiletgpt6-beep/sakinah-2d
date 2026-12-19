"""Ключевые кадры, кривые, вторичное движение, камера. Время — в секундах (мастер 24 fps)."""
from __future__ import annotations

import math

FPS = 24


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_in_out(t):
    t = clamp(t)
    return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2


def ease_out(t, p=3):
    t = clamp(t)
    return 1 - pow(1 - t, p)


def ease_in(t, p=2):
    t = clamp(t)
    return pow(t, p)


def back_out(t, s=1.2):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


EASE = {"lin": lambda t: clamp(t), "io": ease_in_out, "out": ease_out, "in": ease_in, "s": smooth, "back": back_out,
        "hold": lambda t: 0.0 if t < 1 else 1.0}


def win(t, a, b):
    """Нормированная позиция t в окне [a, b]."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return clamp((t - a) / (b - a))


class Track:
    """Дорожка ключей: [(t, value, ease_to_this_key)]. Значения — числа или кортежи."""

    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])

    def __call__(self, t):
        ks = self.keys
        if t <= ks[0][0]:
            return ks[0][1]
        for i in range(1, len(ks)):
            if t <= ks[i][0]:
                t0, v0 = ks[i - 1][0], ks[i - 1][1]
                t1, v1 = ks[i][0], ks[i][1]
                e = ks[i][2] if len(ks[i]) > 2 else "io"
                u = EASE[e]((t - t0) / (t1 - t0) if t1 > t0 else 1)
                if isinstance(v0, (tuple, list)):
                    return tuple(lerp(a, b, u) for a, b in zip(v0, v1))
                return lerp(v0, v1, u)
        return ks[-1][1]


def K(*keys):
    return Track(list(keys))


def spring_follow(track, t, k=60.0, damp=9.0, dt=1 / 96, history=1.2):
    """Вторичное движение (прядь, ткань): интегрируем пружину, тянущуюся за track(t).
    Считается от t-history, поэтому результат детерминирован для любого кадра."""
    t0 = max(0.0, t - history)
    x = track(t0)
    v = 0.0
    s = t0
    while s < t:
        target = track(s)
        a = k * (target - x) - damp * v
        v += a * dt
        x += v * dt
        s += dt
    return x


def overshoot(t, t0, dur=0.35, amp=1.0, freq=2.2):
    """Затухающий «догоняющий» отклик после резкой остановки в t0."""
    if t < t0:
        return 0.0
    u = (t - t0) / dur
    if u > 3:
        return 0.0
    return amp * math.exp(-2.6 * u) * math.sin(u * math.pi * freq)


class Cam:
    """Камера 2D: центр кадра смотрит на (x, y) мира с масштабом z и креном r (град)."""

    def __init__(self, x, y, z=1.0, r=0.0):
        self.x, self.y, self.z, self.r = x, y, z, r

    def apply(self, canvas, W=1080, H=1920, parallax=1.0, ref=(540, 960)):
        z = 1 + (self.z - 1) * parallax
        cx = ref[0] + (self.x - ref[0]) * parallax
        cy = ref[1] + (self.y - ref[1]) * parallax
        canvas.translate(W / 2, H / 2)
        if self.r:
            canvas.rotate(self.r * parallax)
        canvas.scale(z, z)
        canvas.translate(-cx, -cy)


def blink_curve(t, times, dur=0.16):
    """Мигание: 0 — открыто, 1 — закрыто. Быстро закрыть, чуть медленнее открыть."""
    v = 0.0
    for b in times:
        if b - 0.02 <= t <= b + dur:
            u = (t - b) / dur
            v = max(v, ease_out(u / 0.35) if u < 0.35 else 1 - ease_in_out((u - 0.35) / 0.65))
    return clamp(v)
