"""Звук фильма: речь (кеш ElevenLabs), оригинальная музыка (синтез в коде), шумы (синтез), сведение.

python scripts/audio.py  →  build/audio/{speech,music,sfx}_stem.wav, mix.wav (-14 LUFS-I, ≤ -1 dBTP)
Все шумы и музыка синтезированы здесь: сторонних сэмплов нет.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from timeline.edit import CUES, DURATION, SPEAKER  # noqa: E402

SR = 48000
N = int((DURATION + 0.6) * SR)
OUT = os.path.join(ROOT, "build", "audio")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)


def T(t):
    return int(round(t * SR))


def add(buf, x, t, gain=1.0, pan=0.0):
    """Вставить моно/стерео сигнал x в стерео-буфер в момент t (с). pan -1..1."""
    i = T(t)
    if x.ndim == 1:
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        x = np.stack([x * l * 1.414, x * r * 1.414], axis=1)
    j = min(len(buf), i + len(x))
    if j <= i or i < 0:
        return
    buf[i:j] += x[: j - i] * gain


def env_adsr(n, a=0.005, d=0.1, s=0.6, r=0.2, sr=SR):
    a, d, r = int(a * sr), int(d * sr), int(r * sr)
    s_len = max(0, n - a - d - r)
    e = np.concatenate([np.linspace(0, 1, a, False), np.linspace(1, s, d, False), np.full(s_len, s), np.linspace(s, 0, r)])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def bp(x, lo, hi, order=2):
    sos = signal.butter(order, [lo, hi], btype="band", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def lp(x, f, order=2):
    sos = signal.butter(order, f, btype="low", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def hp(x, f, order=2):
    sos = signal.butter(order, f, btype="high", fs=SR, output="sos")
    return signal.sosfilt(sos, x)


def noise(dur):
    return rng.standard_normal(int(dur * SR))


# ------------------------------------------------------------------ речь
def speech_stem():
    buf = np.zeros((N, 2))
    pans = {"aidana": -0.18, "azamat": 0.18, "aigul": 0.0, "phone": 0.1, "narrator": 0.0}
    for lid, t0 in CUES.items():
        x, sr = sf.read(os.path.join(ROOT, "assets", "voice", f"{lid}.wav"), dtype="float64")
        if x.ndim > 1:
            x = x.mean(axis=1)
        assert sr == SR
        spk = SPEAKER[lid]
        g = 1.0
        if spk == "phone":  # голос из динамика телефона
            x = bp(x, 380, 3600, 3)
            x = np.tanh(x * 2.2) / 2.2
            x = x + 0.12 * lp(noise(len(x) / SR), 6000) * 0.02
            g = 1.25
        elif spk == "narrator":
            g = 0.95
        add(buf, x, t0, g, pans.get(spk, 0.0))
    return buf


# ------------------------------------------------------------------ музыка
def ks_pluck(freq, dur, bright=0.55, decay=0.996):
    """Карплус–Стронг: щипок струны (тембр комуза — жильная, сухая)."""
    n = int(dur * SR)
    p = max(2, int(SR / freq))
    buf = rng.uniform(-1, 1, p) * 0.8
    buf = lp(buf, 2000 + 6000 * bright, 1) if p > 8 else buf
    out = np.zeros(n)
    idx = 0
    b = buf.copy()
    for i in range(n):
        out[i] = b[idx]
        nxt = (idx + 1) % p
        b[idx] = decay * 0.5 * (b[idx] + b[nxt])
        idx = nxt
    # корпус: пара резонансов
    body = bp(out, 180, 2600, 1) * 0.7 + out * 0.3
    return body * np.exp(-np.linspace(0, dur, n) * 1.2)


def pad(freqs, dur, cutoff=1800):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n)
    for f in freqs:
        for det in (-0.25, 0.0, 0.25):
            ph = rng.uniform(0, 1)
            x += signal.sawtooth(2 * np.pi * (f * (1 + det / 100)) * t + ph) / 3
    x = lp(x, cutoff, 2)
    e = env_adsr(n, 0.6, 0.4, 0.8, 0.9)
    return x * e / len(freqs)


def drum(dur=0.35, f0=95):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (1 + 0.6 * np.exp(-t * 30))
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12)
    x += 0.25 * bp(noise(dur), 200, 2000) * np.exp(-t * 40)
    return x


def shaker(dur=0.08):
    n = int(dur * SR)
    return hp(noise(dur), 5000) * np.exp(-np.arange(n) / SR * 60) * 0.35


def note(name):
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    k, o = name[:-1], int(name[-1])
    return 440.0 * 2 ** ((names[k] + 12 * (o - 4)) / 12)


def music_stem():
    """Оригинальная тема: D-миксолидийский/пентатоника, 100 BPM, щипки «комуза», пэд, рамочный барабан."""
    buf = np.zeros((N, 2))
    bpm = 100
    beat = 60 / bpm
    cache = {}

    def pl(n, d=1.2, br=0.55):
        key = (n, d, br)
        if key not in cache:
            cache[key] = ks_pluck(note(n), d, br)
        return cache[key]
    # раздел → (начало, конец, интенсивность)
    sections = [(0.0, 17.1, 0.55), (17.1, 21.9, 0.75), (21.9, 37.4, 0.6), (37.4, 48.3, 0.8), (48.3, 70.6, 1.0), (70.6, 80.4, 0.85), (80.4, DURATION, 1.0)]
    # мелодический паттерн (8 долей): комуз — характерные быстрые «трели» из двух нот
    riff_a = ["D4", "A4", "D5", "A4", "C5", "A4", "G4", "A4"]
    riff_b = ["F#4", "A4", "D5", "E5", "D5", "A4", "B4", "A4"]
    chords = [["D3", "A3", "F#4"], ["G3", "B3", "D4"], ["A3", "C#4", "E4"], ["D3", "A3", "F#4"]]
    bars_chords = [["D3", "A3", "D4"], ["C3", "G3", "E4"], ["G2", "D3", "B3"], ["A2", "E3", "C#4"]]
    t = 0.0
    bar = 0
    while t < DURATION - 0.6:
        inten = next((s[2] for s in sections if s[0] <= t < s[1]), 0.8)
        # пэд на такт
        ch = bars_chords[bar % 4]
        p = pad([note(n) for n in ch], beat * 4 + 0.8, 1200 + 900 * inten)
        add(buf, p, t, 0.10 + 0.05 * inten, 0.0)
        # бас
        b = ks_pluck(note(ch[0]) / 2 if note(ch[0]) > 90 else note(ch[0]), beat * 2, 0.25, 0.997)
        add(buf, b, t, 0.45 * inten, 0.0)
        add(buf, b, t + beat * 2.5, 0.3 * inten, 0.0)
        riff = riff_a if (bar // 2) % 2 == 0 else riff_b
        for k, n in enumerate(riff):
            tt = t + k * beat / 2
            swing = 0.03 if k % 2 else 0.0
            g = (0.32 if k % 2 == 0 else 0.22) * (0.6 + 0.5 * inten)
            add(buf, pl(n, 1.0, 0.5 + 0.2 * inten), tt + swing, g, -0.25)
            # «трель» комуза на сильных долях в ярких разделах
            if inten >= 0.8 and k in (0, 4):
                add(buf, pl(n, 0.4, 0.7), tt + beat / 8, g * 0.6, 0.2)
        # ударные: рамочный барабан на 1 и 3, шейкер восьмыми
        if inten >= 0.6:
            for k in range(4):
                if k in (0, 2):
                    add(buf, drum(0.4, 85 if k == 0 else 110), t + k * beat, 0.35 * inten, 0.0)
                for h in range(2):
                    add(buf, shaker(), t + k * beat + h * beat / 2 + 0.01, 0.5 * inten * (1 if h else 0.6), 0.35)
        t += beat * 4
        bar += 1
    # финальный аккорд-кнопка на CTA
    for n in ["D3", "A3", "D4", "F#4", "A4", "D5"]:
        add(buf, ks_pluck(note(n), 3.0, 0.6, 0.998), 86.9 - 2.5, 0.25, 0.0)
    # подъём на идее (17.1) — арпеджио
    for k, n in enumerate(["D4", "F#4", "A4", "D5", "F#5", "A5"]):
        add(buf, pl(n, 1.2, 0.8), 17.15 + k * 0.08, 0.25, 0.3 - 0.1 * k)
    # затухание в конце
    fade = np.ones(N)
    e = T(DURATION)
    fade[e - T(0.5):e] = np.linspace(1, 0, T(0.5))
    fade[e:] = 0
    buf *= fade[:, None]
    # мягкий хорус/ширина
    d = T(0.012)
    buf[d:, 1] = 0.85 * buf[d:, 1] + 0.15 * buf[:-d, 0]
    return buf


# ------------------------------------------------------------------ шумы
def click(dur=0.03, f=2500):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * 0.5 + bp(noise(dur), 1500, 6000) * 0.5) * np.exp(-t * 180)


def pop(f=880, dur=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f * (1 + 0.5 * np.exp(-t * 40))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 28)


def whoosh(dur=0.45, lo=300, hi=4000, up=True):
    n = int(dur * SR)
    x = noise(dur)
    out = np.zeros(n)
    seg = 512
    for i in range(0, n, seg):
        u = i / n
        f = lo + (hi - lo) * (u if up else 1 - u)
        out[i:i + seg] = bp(x[i:i + seg], max(60, f * 0.6), min(20000, f * 1.6), 1)
    e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return out * e


def buzz(dur=0.45):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = signal.square(2 * np.pi * 165 * t) * 0.4 + np.sin(2 * np.pi * 330 * t) * 0.3
    x = lp(x, 900)
    am = (np.sin(2 * np.pi * 10 * t) > -0.2).astype(float)
    return x * am * env_adsr(n, 0.01, 0.05, 0.9, 0.05)


def ringback(dur=1.0, f=425):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env_adsr(n, 0.01, 0.02, 1.0, 0.02) * 0.5


def scribble(dur=1.0, rate=7.0):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = bp(noise(dur), 1800, 7000, 2)
    am = 0.5 + 0.5 * np.abs(np.sin(np.pi * rate * t + rng.uniform(0, 1) * np.sin(2 * np.pi * 3 * t)))
    return x * am * env_adsr(n, 0.03, 0.05, 0.9, 0.08) * 0.6


def chime(f=1320, dur=1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * k * t) * np.exp(-t * (3 + k * 2)) / k for k in (1, 2.76, 5.4))
    return x * 0.5


def clink(dur=1.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    parts = [(2380, 4.0, 1.0), (5120, 6.5, 0.6), (7930, 9.0, 0.35), (3410, 5.0, 0.4)]
    x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, d, a in parts)
    x += bp(noise(dur), 3000, 9000) * np.exp(-t * 120) * 0.5
    return x * 0.5


def thump(dur=0.4, f=70):
    n = int(dur * SR)
    t = np.arange(n) / SR
    fr = f * (1 + np.exp(-t * 25))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 14) + bp(noise(dur), 400, 3000) * np.exp(-t * 60) * 0.3


def pour(dur=1.4):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = bp(noise(dur), 500, 2500, 2)
    gurgle = 0.6 + 0.4 * np.sin(2 * np.pi * (6 + 3 * np.sin(2 * np.pi * 0.7 * t)) * t)
    return x * gurgle * env_adsr(n, 0.08, 0.1, 0.9, 0.25) * 0.5


def paper(dur=0.6):
    n = int(dur * SR)
    x = bp(noise(dur), 900, 8000, 1)
    am = np.abs(lp(noise(dur), 18)) * 6
    return x * np.clip(am, 0, 1) * env_adsr(n, 0.02, 0.1, 0.8, 0.2) * 0.6


def room_tone(dur, kind="kitchen"):
    x = lp(noise(dur), 300 if kind == "kitchen" else 220) * 0.06
    if kind == "kitchen":  # холодильник + далёкий город
        t = np.arange(len(x)) / SR
        x += np.sin(2 * np.pi * 50 * t) * 0.004 + bp(noise(dur), 600, 1500) * 0.006
    return x


def sfx_stem():
    buf = np.zeros((N, 2))
    # фон помещений
    add(buf, room_tone(21.9, "kitchen"), 0.0, 0.7)
    add(buf, room_tone(48.3 - 21.9, "room"), 21.9, 0.6)
    add(buf, room_tone(DURATION - 48.3, "kitchen"), 48.3, 0.6)
    for k in range(int((48.3 - 21.9) / 1.0)):  # часы в комнате эже
        if not (28.7 <= 21.9 + k < 34.2 or 39.6 <= 21.9 + k < 48.3):
            add(buf, click(0.02, 3200), 21.9 + k, 0.05, 0.5)
    # S02: гудки двух телефонов
    for k in range(2):
        add(buf, ringback(0.9), 3.65 + k * 2.2, 0.10, -0.6)
        add(buf, ringback(0.9, 440), 3.95 + k * 2.2, 0.08, 0.6)
    add(buf, whoosh(0.35, 400, 3000), 6.7, 0.35)
    add(buf, thump(0.25, 140), 7.18, 0.35, -0.3)
    add(buf, thump(0.25, 150), 7.74, 0.35, 0.3)
    # S03: сообщение
    add(buf, buzz(0.35), 9.2, 0.25)
    add(buf, pop(1200, 0.15), 9.25, 0.35)
    add(buf, pop(1500, 0.12), 9.47, 0.25)
    # S04: письмо
    add(buf, scribble(1.2, 8), 12.9, 0.45, -0.4)
    add(buf, scribble(1.15, 6), 13.2, 0.40, 0.4)
    add(buf, whoosh(0.25, 2000, 6000), 13.5, 0.15, -0.3)
    add(buf, whoosh(0.25, 2000, 6000), 14.3, 0.15, 0.3)
    # S05: круг → печать → ссылка
    add(buf, scribble(1.05, 4), 17.2, 0.55, -0.1)
    add(buf, thump(0.5, 90), 18.4, 0.55)
    add(buf, chime(1760, 1.2), 18.42, 0.18)
    add(buf, whoosh(0.6, 3000, 400, False), 18.8, 0.3)
    add(buf, click(), 20.35, 0.5)
    add(buf, whoosh(0.4, 800, 6000), 20.4, 0.3)
    # S06: комната эже
    add(buf, buzz(0.4), 22.05, 0.35, 0.4)
    add(buf, paper(0.5), 22.45, 0.25, 0.2)
    add(buf, click(), 24.5, 0.5)
    add(buf, paper(1.2), 24.6, 0.35)
    add(buf, chime(1320, 1.8), 24.65, 0.2)
    add(buf, whoosh(0.8, 300, 5000), 25.2, 0.2)
    # S07
    add(buf, whoosh(0.5, 600, 2500), 29.5, 0.15)
    add(buf, whoosh(0.5, 600, 2500), 32.3, 0.15)
    add(buf, whoosh(0.3, 2000, 6000), 31.15, 0.15)
    add(buf, whoosh(0.3, 2000, 6000), 33.7, 0.15)
    add(buf, chime(990, 1.6), 34.25, 0.15)
    # S08: ответ
    for tk in (40.43, 41.37, 42.19, 46.19):
        add(buf, click(), tk, 0.45)
    for k in range(14):
        add(buf, click(0.015, 3500 + rng.uniform(-400, 400)), 43.95 + k * 0.11 + rng.uniform(0, 0.03), 0.22)
    add(buf, chime(1568, 1.6), 47.4, 0.28)
    add(buf, chime(2093, 1.4), 47.55, 0.18)
    # S09
    add(buf, whoosh(0.5, 500, 4000), 48.25, 0.35)
    add(buf, chime(1175, 1.2), 48.4, 0.15)
    add(buf, whoosh(0.35, 3000, 500, False), 49.5, 0.2)
    add(buf, click(), 50.95, 0.45)
    # S10: панель
    add(buf, click(), 52.5, 0.5)
    add(buf, whoosh(0.35, 1500, 5000), 52.55, 0.25)
    for k in range(3):
        add(buf, pop(1400 + 200 * k, 0.08), 52.85 + k * 0.06, 0.2)
    add(buf, whoosh(0.3, 2000, 6000), 53.05, 0.15)
    add(buf, pop(988, 0.15), 55.4, 0.4)
    add(buf, pop(1175, 0.15), 57.2, 0.4)
    add(buf, chime(1568, 1.5), 58.0, 0.25)
    add(buf, chime(2349, 1.2), 58.1, 0.15)
    # S11
    add(buf, pop(880, 0.15), 59.95, 0.3)
    for k in range(5):
        add(buf, click(0.015, 3400), 61.65 + k * 0.17, 0.2)
    add(buf, whoosh(0.3, 2000, 6000), 63.4, 0.15)
    # S12
    add(buf, click(), 65.9, 0.4)
    for k in range(10):
        add(buf, click(0.015, 3500 + rng.uniform(-300, 300)), 66.05 + k * 0.16, 0.2)
    add(buf, click(), 67.7, 0.45)
    add(buf, pop(1320, 0.12), 68.1, 0.3)
    add(buf, whoosh(0.5, 600, 2500), 68.9, 0.15)
    add(buf, whoosh(0.3, 2000, 6000), 69.75, 0.15)
    # S13: чай
    add(buf, click(0.03, 1800), 74.8, 0.25)
    add(buf, pour(1.3), 75.25, 0.5, -0.1)
    add(buf, clink(1.8), 77.5, 0.55)
    # S14 / S15
    add(buf, whoosh(0.6, 400, 4000), 78.15, 0.3)
    add(buf, chime(1320, 1.6), 78.3, 0.15)
    add(buf, thump(0.5, 80), 80.45, 0.55)
    add(buf, pop(988, 0.15), 80.85, 0.3)
    add(buf, pop(1175, 0.15), 82.3, 0.3)
    add(buf, pop(1480, 0.15), 83.0, 0.3)
    return buf


# ------------------------------------------------------------------ сведение
def duck_curve(speech):
    env = np.abs(speech).max(axis=1)
    win = T(0.05)
    k = np.ones(win) / win
    env = np.convolve(env, k, "same")
    on = (env > 0.01).astype(float)
    # атака 60 мс, отпускание 350 мс
    out = np.zeros_like(on)
    a, r = 1 / T(0.06), 1 / T(0.35)
    v = 0.0
    for i in range(0, len(on), 64):
        tgt = on[i]
        v += (tgt - v) * (a * 64 if tgt > v else r * 64)
        v = min(1, max(0, v))
        out[i:i + 64] = v
    return out


def true_peak_limit(x, ceiling_db=-1.2):
    ceil = 10 ** (ceiling_db / 20)
    up = signal.resample_poly(x, 4, 1, axis=0)
    peak = np.abs(up).max()
    # простой лимитер: мягкое сжатие пиков с огибающей
    env = np.abs(x).max(axis=1)
    look = T(0.003)
    env = np.maximum.accumulate(env[::-1])[::-1] if False else env
    g = np.minimum(1.0, ceil / np.maximum(env, 1e-9))
    # сгладить усиление (атака мгновенная по look-ahead, отпускание 80 мс)
    gs = np.ones_like(g)
    rel = np.exp(-1 / T(0.08))
    cur = 1.0
    gmin = np.minimum.reduceat(g, np.arange(0, len(g), 32)) if len(g) else g
    out_g = np.repeat(gmin, 32)[: len(g)]
    for i in range(len(out_g)):
        tgt = out_g[i]
        cur = tgt if tgt < cur else cur * rel + tgt * (1 - rel)
        gs[i] = cur
    y = x * gs[:, None]
    # страховка по true peak
    tp = np.abs(signal.resample_poly(y, 4, 1, axis=0)).max()
    if tp > ceil:
        y *= ceil / tp
    return y


def main():
    sp = speech_stem()
    mu = music_stem()
    fx = sfx_stem()
    d = duck_curve(sp)
    mu_d = mu * (1 - 0.62 * d)[:, None]
    fx_d = fx * (1 - 0.25 * d)[:, None]
    for name, x in (("speech_stem", sp), ("music_stem", mu_d), ("sfx_stem", fx_d)):
        sf.write(os.path.join(OUT, f"{name}.wav"), x.astype(np.float32), SR, subtype="FLOAT")
    mix = sp * 1.0 + mu_d * 1.0 + fx_d * 0.8
    meter = pyln.Meter(SR)
    base = mix.copy(); goal = -14.0; aim = goal
    for _ in range(6):  # подбираем усиление так, чтобы ПОСЛЕ лимитера было ровно −14 LUFS
        m = base * 10 ** ((aim - meter.integrated_loudness(base)) / 20)
        m = true_peak_limit(m, -1.3)
        aim += goal - meter.integrated_loudness(m)
    mix = m
    mix = mix[: T(DURATION)]
    sf.write(os.path.join(OUT, "mix.wav"), mix.astype(np.float32), SR, subtype="FLOAT")
    print("LUFS", round(meter.integrated_loudness(mix), 2), "TP", round(20 * np.log10(np.abs(signal.resample_poly(mix, 4, 1, axis=0)).max()), 2))


if __name__ == "__main__":
    main()
