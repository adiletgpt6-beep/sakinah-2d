"""Визем-трек из посимвольного выравнивания ElevenLabs + огибающая громкости.

Для каждой реплики строится кривая (open, wide) с шагом 1/240 с, сглаженная и умноженная
на огибающую RMS, чтобы рот закрывался в паузах и на губных согласных.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache

import numpy as np
import soundfile as sf

from engine.ink import ROOT

VOICE = os.path.join(ROOT, "assets", "voice")
RATE = 240

V = {  # (open, wide)
    "а": (0.95, 0.25), "я": (0.85, 0.3), "о": (0.75, -0.7), "ё": (0.7, -0.6), "у": (0.38, -0.95), "ү": (0.42, -0.85),
    "ө": (0.55, -0.75), "ю": (0.4, -0.8), "э": (0.65, 0.55), "е": (0.6, 0.55), "и": (0.38, 0.85), "ы": (0.42, 0.6),
}
LABIAL = set("мбп")
LABIODENT = set("фв")
QUIET = set(" ,.?!…—-«»\"'")


@lru_cache(maxsize=64)
def track(line_id: str):
    meta = json.load(open(os.path.join(VOICE, f"{line_id}.json")))
    al = meta["alignment"]
    chars, t0s, t1s = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    wav, sr = sf.read(os.path.join(VOICE, f"{line_id}.wav"), dtype="float32")
    if wav.ndim > 1:
        wav = wav.mean(axis=1)
    dur = len(wav) / sr
    n = int(dur * RATE) + 2
    op = np.zeros(n)
    wd = np.zeros(n)
    for ch, a, b in zip(chars, t0s, t1s):
        c = ch.lower()
        i0, i1 = int(a * RATE), max(int(a * RATE) + 1, int(b * RATE))
        if c in V:
            o, w = V[c]
        elif c in LABIAL:
            o, w = 0.0, 0.0
        elif c in LABIODENT:
            o, w = 0.12, 0.2
        elif c in QUIET:
            continue
        else:
            o, w = 0.28, 0.25
        op[i0:i1] = o
        wd[i0:i1] = w
        if c in LABIAL:  # смыкание губ коротко, но заметно
            op[i0:min(i1, i0 + int(0.06 * RATE))] = 0.0
    # огибающая громкости
    hop = sr // RATE
    m = len(wav) // hop
    rms = np.sqrt(np.mean(wav[: m * hop].reshape(m, hop) ** 2, axis=1)) if m else np.zeros(1)
    env = np.zeros(n)
    env[: len(rms)] = rms[:n]
    env = env / (np.percentile(env[env > 0], 90) + 1e-9) if np.any(env > 0) else env
    env = np.clip(env * 1.3, 0, 1) ** 0.6
    # сглаживание (атака быстрее, чем отпускание — асимметричный фильтр)
    def smooth(x, up=0.55, down=0.32):
        y = np.zeros_like(x)
        for i in range(1, len(x)):
            k = up if x[i] > y[i - 1] else down
            y[i] = y[i - 1] + (x[i] - y[i - 1]) * k
        return y
    env_s = smooth(env, 0.5, 0.2)
    op = smooth(op) * np.clip(env_s * 1.4, 0, 1)
    wd = smooth(wd, 0.4, 0.3)
    return op, wd, dur


def mouth(line_id: str, t: float, gain=1.0):
    """t — время от начала реплики (с). Возвращает (open, wide) или (0, 0) вне реплики."""
    if line_id is None or t < 0:
        return 0.0, 0.0
    op, wd, dur = track(line_id)
    i = int(t * RATE)
    if i >= len(op):
        return 0.0, 0.0
    return float(op[i]) * gain, float(wd[i])


def duration(line_id: str) -> float:
    return track(line_id)[2]


def level(line_id: str, t: float) -> float:
    """Огибающая для анимации волн на экране телефона."""
    op, wd, dur = track(line_id)
    i = int(t * RATE)
    if t < 0 or i >= len(op):
        return 0.0
    return float(op[i])
