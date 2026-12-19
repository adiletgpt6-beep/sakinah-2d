"""Липсинк V2: визем-формы из посимвольного выравнивания ElevenLabs.

м/б/п — сомкнутые губы (closed), о/ө/у/ү — округление (round), и/э/е — растяжка (wide), а — открытый рот.
Текст в квадратных скобках ([laughs softly] и т.п.) губами не произносится; если это смех — включается laugh.
Слушатель не шевелит губами: трек берётся только для говорящего.
"""
from __future__ import annotations

import ast
import json
import os
from functools import lru_cache

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
VOICE = os.path.join(ROOT, "assets", "voice_v2")
RATE = 240

# (open, round, wide)
VIS = {
    "а": (0.85, 0.0, 0.15), "я": (0.75, 0.0, 0.25),
    "о": (0.55, 0.85, 0.0), "ө": (0.45, 0.80, 0.0), "у": (0.28, 1.0, 0.0), "ү": (0.30, 0.95, 0.0), "ю": (0.30, 0.9, 0.0), "ё": (0.5, 0.8, 0.0),
    "и": (0.26, 0.0, 0.85), "э": (0.48, 0.0, 0.6), "е": (0.45, 0.0, 0.6), "ы": (0.32, 0.0, 0.45),
}
LABIAL = set("мбп")
LABIODENT = set("фв")
SIBIL = set("сзшжчщцш")
QUIET = set(" ,.?!…—-«»\"'")


def _al(meta):
    al = meta["alignment"]
    if isinstance(al, str):
        al = ast.literal_eval(al)
    return al


@lru_cache(maxsize=64)
def track(lid: str):
    meta = json.load(open(os.path.join(VOICE, f"{lid}.json")))
    al = _al(meta)
    chars, t0s, t1s = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    wav, sr = sf.read(os.path.join(VOICE, f"{lid}.wav"), dtype="float32")
    if wav.ndim > 1:
        wav = wav.mean(axis=1)
    dur = len(wav) / sr
    n = int(dur * RATE) + 2
    o = np.zeros(n); r = np.zeros(n); w = np.zeros(n); cl = np.zeros(n); lg = np.zeros(n); tt = np.zeros(n)
    in_tag = False
    tag = ""
    tag_t0 = 0.0
    for ch, a, b in zip(chars, t0s, t1s):
        if ch == "[":
            in_tag, tag, tag_t0 = True, "", a
            continue
        if in_tag:
            if ch == "]":
                in_tag = False
                if "laugh" in tag or "chuckl" in tag or "giggl" in tag:
                    i0, i1 = int(tag_t0 * RATE), min(n, int(b * RATE) + int(0.5 * RATE))
                    lg[i0:i1] = 1.0
            else:
                tag += ch.lower()
            continue
        c = ch.lower()
        i0, i1 = int(a * RATE), max(int(a * RATE) + 1, int(b * RATE))
        if c in QUIET:
            continue
        if c in VIS:
            o[i0:i1], r[i0:i1], w[i0:i1] = VIS[c]
        elif c in LABIAL:
            cl[i0:i1] = 1.0
        elif c in LABIODENT:
            o[i0:i1] = 0.08; tt[i0:i1] = 0.8
        elif c in SIBIL:
            o[i0:i1] = 0.12; w[i0:i1] = 0.35; tt[i0:i1] = 0.7
        else:
            o[i0:i1] = 0.22; w[i0:i1] = 0.15
    hop = max(1, sr // RATE)
    m = len(wav) // hop
    rms = np.sqrt(np.mean(wav[: m * hop].reshape(m, hop) ** 2, axis=1)) if m else np.zeros(1)
    env = np.zeros(n)
    env[: min(n, len(rms))] = rms[:n]
    pos = env[env > 0]
    env = env / (np.percentile(pos, 90) + 1e-9) if len(pos) else env
    env = np.clip(env * 1.3, 0, 1) ** 0.6

    def sm(x, up=0.45, down=0.28):
        y = np.zeros_like(x)
        for i in range(1, len(x)):
            k = up if x[i] > y[i - 1] else down
            y[i] = y[i - 1] + (x[i] - y[i - 1]) * k
        return y
    es = sm(env, 0.5, 0.2)
    gate = np.clip(es * 1.5, 0, 1)
    o = sm(o) * gate
    r = sm(r, 0.3, 0.25)
    w = sm(w, 0.3, 0.25)
    cl = sm(cl, 0.7, 0.4)
    lg = sm(lg * np.clip(env * 2, 0, 1), 0.3, 0.08)
    tt = sm(tt, 0.5, 0.3)
    return dict(open=o, round=r, wide=w, closed=cl, laugh=lg, teeth=tt), dur


def mouth(lid, t, gain=1.0):
    """Параметры рта для Expr. Вне реплики — нули."""
    z = dict(open=0.0, round=0.0, wide=0.0, closed=0.0, laugh=0.0, teeth=0.0)
    if lid is None or t < 0:
        return z
    tr, dur = track(lid)
    i = int(t * RATE)
    if i >= len(tr["open"]):
        return z
    out = {k: float(v[i]) for k, v in tr.items()}
    out["open"] *= gain
    return out


def duration(lid):
    return track(lid)[1]


def level(lid, t):
    tr, dur = track(lid)
    i = int(t * RATE)
    if t < 0 or i >= len(tr["open"]):
        return 0.0
    return float(tr["open"][i])


def words(lid):
    """[(слово, t0, t1)] без тегов — для субтитров и проверки «жыйырма» = 120."""
    meta = json.load(open(os.path.join(VOICE, f"{lid}.json")))
    al = _al(meta)
    out, cur, t0, in_tag = [], "", None, False
    for ch, a, b in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch == "[":
            in_tag = True
            continue
        if in_tag:
            in_tag = ch != "]"
            continue
        if ch.isspace():
            if cur:
                out.append((cur, t0, last))
            cur, t0 = "", None
            continue
        if t0 is None:
            t0 = a
        cur += ch
        last = b
    if cur:
        out.append((cur, t0, last))
    return out
