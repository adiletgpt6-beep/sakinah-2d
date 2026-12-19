"""Синтез звуков для 20-секундного ролика (без внешних библиотек звука и без API).

Пишет отдельные файлы в assets/sfx/ и общую SFX-дорожку sfx-track.wav (48 кГц, стерео):
  vibrate.wav — вибрация телефона (сцена 01)
  whoosh.wav  — свист на переходах
  ding.wav    — тихий «динь» при появлении приглашения
Музыки в проекте нет: её подкладывают отдельной дорожкой (см. README).

python3 src/audio/make_sfx.py
"""
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import butter, sosfilt

SR = 48000
OUT = Path(__file__).resolve().parents[2] / "assets" / "sfx"
rng = np.random.default_rng(7)


def env_adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def vibrate(dur=1.9):
    """Жужжание вибромотора: ~165 Гц с гармониками, импульсы 0.38 с / пауза 0.18 с + дребезг о стол."""
    t = np.arange(int(dur * SR)) / SR
    f = 165 + 6 * np.sin(2 * np.pi * 9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    tone = np.tanh(2.2 * np.sin(ph)) + 0.35 * np.sin(2 * ph + 0.4) + 0.15 * np.sin(3 * ph)
    gate = ((t % 0.56) < 0.38).astype(float)
    gate = np.convolve(gate, np.ones(240) / 240, "same")
    rattle = sosfilt(butter(2, [900, 3500], "bandpass", fs=SR, output="sos"), rng.standard_normal(t.size)) * (np.sin(ph) > 0.6)
    x = (tone * 0.55 + rattle * 0.25) * gate
    return x * 0.5


def whoosh(dur=0.42, up=True):
    n = int(dur * SR)
    noise = rng.standard_normal(n)
    t = np.linspace(0, 1, n)
    out = np.zeros(n)
    # полосовой фильтр, центр скользит вверх (или вниз)
    blocks = 24
    for i in range(blocks):
        s, e = i * n // blocks, (i + 1) * n // blocks
        u = i / (blocks - 1)
        fc = 300 * (12 ** (u if up else 1 - u))
        sos = butter(2, [fc * 0.6, min(fc * 1.7, 20000)], "bandpass", fs=SR, output="sos")
        out[s:e] = sosfilt(sos, noise[max(0, s - 2000):e])[-(e - s):]
    env = np.sin(np.pi * t) ** 1.6 * (0.4 + 0.6 * t)
    return out * env * 0.55


def ding(dur=1.6):
    t = np.arange(int(dur * SR)) / SR
    parts = [(1568, 1.0, 2.2), (2352, 0.45, 3.0), (3136, 0.25, 4.5), (4704, 0.12, 6.0)]
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-d * t) for f, a, d in parts)
    x *= env_adsr(t.size, 0.004, 0.05)
    return x * 0.22


def stereo(x, pan=0.0):
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    return np.stack([x * l, x * r], 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v, w, d = vibrate(), whoosh(), ding()
    sf.write(OUT / "vibrate.wav", stereo(v), SR)
    sf.write(OUT / "whoosh.wav", stereo(w), SR)
    sf.write(OUT / "ding.wav", stereo(d), SR)

    total = np.zeros((20 * SR, 2))

    def put(sig, at, gain=1.0, pan=0.0):
        s = int(at * SR)
        st = stereo(sig, pan) * gain
        total[s:s + len(st)] += st[: len(total) - s]

    put(v, 0.05, 0.7, -0.15)                       # вибрация в сцене 01
    for at, pan, up in [(2.0, 0.5, True), (5.0, -0.3, False), (8.0, 0.3, True), (10.0, -0.4, True), (12.0, 0.0, False), (17.5, 0.2, True)]:
        put(whoosh(0.42, up), at - 0.24, 0.9, pan)  # пик свиста приходится на склейку
    put(d, 12.35, 1.0, 0.1)                         # «динь» — приглашение появляется на экране
    put(ding(1.2) * 0.6, 17.7, 0.7, -0.1)           # мягкий акцент на финальной карточке
    peak = np.abs(total).max()
    total *= 0.71 / peak  # пик -3 dBFS: запас под музыку
    sf.write(OUT / "sfx-track.wav", total, SR)
    print("peak normalised from", round(float(peak), 3))


if __name__ == "__main__":
    main()
