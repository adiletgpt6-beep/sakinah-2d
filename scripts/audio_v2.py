"""Звук V2: речь (готовые дубли ElevenLabs, без повторной генерации), оригинальная музыка и шумы (синтез в коде), сведение.

python3 scripts/audio_v2.py → build/audio_v2/{speech,music,sfx}_stem.wav, mix.wav (−14 LUFS-I, ≤ −1 dBTP)
Драматургия: кухонный ритм из предметов → пауза на открытии имени → мелодия на печати → полнее на тое → тихо под номером.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import audio as A  # noqa: E402  синтез-инструменты V1 (струна, пэд, барабан, шумы, лимитер)
from v2.edit import CUES, DURATION  # noqa: E402

SR = A.SR
N = int((DURATION + 0.6) * SR)
OUT = os.path.join(ROOT, "build", "audio_v2")
os.makedirs(OUT, exist_ok=True)
add, T, note = A.add, A.T, A.note
rng = np.random.default_rng(11)


def speech_stem():
    buf = np.zeros((N, 2))
    pans = {"aidana": -0.18, "azamat": 0.18, "aigul": -0.05, "husband": 0.2, "daughter": -0.3, "guest": -0.2, "phone": 0.12, "narrator": 0.0}
    for lid, (t0, spk, take) in CUES.items():
        x, sr = sf.read(os.path.join(ROOT, "assets", "voice_v2", f"{take}.wav"), dtype="float64")
        if x.ndim > 1:
            x = x.mean(axis=1)
        assert sr == SR, (take, sr)
        g = 1.0
        if spk == "phone":
            x = A.bp(x, 380, 3600, 3)
            x = np.tanh(x * 2.2) / 2.2
            g = 1.25
        elif spk == "narrator":
            g = 0.95
        # мягкие края против щелчков
        f = min(len(x) // 4, T(0.012))
        x[:f] *= np.linspace(0, 1, f)
        x[-f:] *= np.linspace(1, 0, f)
        add(buf, x, t0, g, pans.get(spk, 0.0))
    return buf


SECTIONS = [  # (начало, конец, интенсивность)
    (0.0, 5.3, 0.25),    # кухня: ритм предметов, лёгкий щипок
    (5.3, 6.2, 0.0),     # «Токто!» — стоп
    (6.2, 15.0, 0.45),
    (15.0, 19.6, 0.7),   # идея → печать → ссылка
    (19.6, 24.3, 0.0),   # пауза: эже видит своё имя
    (24.3, 45.5, 0.65),  # мелодия на раскрытии печати
    (45.5, 52.3, 0.8),   # панель, 120
    (52.3, 61.3, 0.5),
    (61.3, 69.5, 0.6),   # тепло, чай
    (69.5, 75.0, 1.0),   # той — полнее всего
    (75.0, 92.7, 0.55),
    (92.7, DURATION, 0.25),  # тихо под номером
]


def inten_at(t):
    return next((s[2] for s in SECTIONS if s[0] <= t < s[1]), 0.4)


def music_stem():
    buf = np.zeros((N, 2))
    beat = 60 / 100
    cache = {}

    def pl(n, d=1.0, br=0.55):
        k = (n, d, br)
        if k not in cache:
            cache[k] = A.ks_pluck(note(n), d, br)
        return cache[k]
    riff_a = ["D4", "A4", "D5", "A4", "C5", "A4", "G4", "A4"]
    riff_b = ["F#4", "A4", "D5", "E5", "D5", "A4", "B4", "A4"]
    theme = ["A4", "D5", "E5", "F#5", "E5", "D5", "B4", "A4"]  # мелодия «печати»
    bars = [["D3", "A3", "D4"], ["C3", "G3", "E4"], ["G2", "D3", "B3"], ["A2", "E3", "C#4"]]
    t, bar = 0.0, 0
    while t < DURATION - 0.6:
        for k8 in range(8):
            tt = t + k8 * beat / 2
            I = inten_at(tt)
            if I <= 0.01:
                continue
            ch = bars[bar % 4]
            if k8 == 0:
                add(buf, A.pad([note(n) for n in ch], beat * 4 + 0.8, 1000 + 1000 * I), tt, 0.06 + 0.07 * I)
                b = A.ks_pluck(note(ch[0]), beat * 2, 0.25, 0.997)
                add(buf, b, tt, 0.35 * I)
            if k8 == 5 and I >= 0.4:
                add(buf, A.ks_pluck(note(ch[0]), beat * 2, 0.25, 0.997), tt, 0.22 * I)
            riff = riff_a if (bar // 2) % 2 == 0 else riff_b
            n = riff[k8]
            g = (0.26 if k8 % 2 == 0 else 0.18) * (0.5 + 0.6 * I)
            if I < 0.3 and k8 % 2:
                g = 0.0
            add(buf, pl(n, 0.9, 0.45 + 0.25 * I), tt + (0.03 if k8 % 2 else 0), g, -0.25)
            if 24.3 <= tt < 45.5 or 69.5 <= tt < 75.0 or 61.3 <= tt < 69.5:
                if k8 % 2 == 0:
                    add(buf, pl(theme[(bar * 4 + k8 // 2) % 8], 1.3, 0.75), tt, 0.20 * I, 0.25)
            if I >= 0.6:
                if k8 in (0, 4):
                    add(buf, A.drum(0.4, 85 if k8 == 0 else 110), tt, 0.3 * I)
                add(buf, A.shaker(), tt + 0.01, 0.35 * I * (1 if k8 % 2 else 0.6), 0.35)
            if I >= 0.95 and k8 in (0, 4):
                add(buf, pl(n, 0.4, 0.75), tt + beat / 8, g * 0.6, 0.2)
        t += beat * 4
        bar += 1
    # подъём на идее
    for k, n in enumerate(["D4", "F#4", "A4", "D5", "F#5", "A5"]):
        add(buf, pl(n, 1.2, 0.8), 15.05 + k * 0.08, 0.22, 0.3 - 0.1 * k)
    # раскрытие печати — колокольчатый аккорд
    for k, n in enumerate(["A4", "D5", "F#5", "A5"]):
        add(buf, pl(n, 2.0, 0.85), 24.4 + k * 0.06, 0.2)
    # 120 — акцент
    for n in ["D4", "A4", "D5", "F#5"]:
        add(buf, pl(n, 1.6, 0.8), 49.6, 0.18)
    # финальная «кнопка» — тихо, под номером
    for n in ["D3", "A3", "D4", "F#4", "A4"]:
        add(buf, A.ks_pluck(note(n), 3.0, 0.5, 0.998), 97.3, 0.16)
    fade = np.ones(N)
    e = T(DURATION)
    fade[e - T(0.8):e] = np.linspace(1, 0, T(0.8))
    fade[e:] = 0
    buf *= fade[:, None]
    d = T(0.012)
    buf[d:, 1] = 0.85 * buf[d:, 1] + 0.15 * buf[:-d, 0]
    return buf


def murmur(dur):
    x = A.lp(A.noise(dur), 900) * 0.05 + A.bp(A.noise(dur), 300, 1200) * 0.03
    t = np.arange(len(x)) / SR
    return x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.3 * t))


def sfx_stem():
    buf = np.zeros((N, 2))
    add(buf, A.room_tone(19.6, "kitchen"), 0.0, 0.7)
    add(buf, A.room_tone(45.5 - 19.6, "room"), 19.6, 0.6)
    add(buf, A.room_tone(69.5 - 45.5, "kitchen"), 45.5, 0.6)
    add(buf, murmur(82.3 - 69.5), 69.5, 0.8)
    for k in range(int((45.5 - 19.6))):  # часы у эже (кроме экранных планов)
        tt = 19.6 + k
        if not (24.3 <= tt < 33.0 or 37.0 <= tt < 45.5):
            add(buf, A.click(0.02, 3200), tt, 0.05, 0.5)
    # S01: карандаш постукивает
    for tt in (2.25, 2.95):
        add(buf, A.click(0.02, 1800), tt, 0.25, -0.2)
    # S02
    add(buf, A.thump(0.2, 160), 4.25, 0.3, 0.3)
    add(buf, A.ringback(0.6), 4.85, 0.08, 0.4)
    add(buf, A.whoosh(0.3, 300, 1500), 5.25, 0.22, -0.1)
    add(buf, A.thump(0.22, 140), 6.3, 0.3, 0.3)
    add(buf, A.whoosh(0.3, 600, 3000), 6.45, 0.18, -0.3)
    # S03
    add(buf, A.buzz(0.3), 8.7, 0.2)
    add(buf, A.pop(1200, 0.15), 8.78, 0.3)
    # S04
    add(buf, A.scribble(0.75, 8), 11.1, 0.4, 0.3)
    for tt in (12.55, 12.78, 13.01, 13.24):
        add(buf, A.thump(0.12, 220), tt, 0.2, -0.3)
    add(buf, A.scribble(0.5, 9), 13.5, 0.35, 0.1)
    # S05
    add(buf, A.scribble(0.9, 4), 15.0, 0.5, -0.1)
    add(buf, A.thump(0.45, 90), 16.0, 0.5)
    add(buf, A.chime(1760, 1.2), 16.02, 0.15)
    add(buf, A.click(), 17.45, 0.45, -0.3)
    add(buf, A.whoosh(0.7, 600, 5000), 17.55, 0.3, 0.0)
    add(buf, A.chime(1320, 1.2), 18.15, 0.18, 0.3)
    # S06
    add(buf, A.click(), 24.4, 0.45)
    add(buf, A.paper(1.0), 24.5, 0.3)
    add(buf, A.whoosh(0.9, 300, 5000), 24.9, 0.2)
    # S07
    add(buf, A.whoosh(0.5, 600, 2500), 28.2, 0.14)
    add(buf, A.whoosh(0.5, 600, 2500), 30.1, 0.14)
    add(buf, A.click(), 31.95, 0.45)
    # S08: шаги дочери
    for k in range(4):
        add(buf, A.thump(0.15, 120), 33.05 + k * 0.22, 0.18, -0.5)
    # S09
    for tt in (38.0, 38.75, 39.25, 39.95):
        add(buf, A.click(), tt, 0.45)
    add(buf, A.chime(1568, 1.4), 40.4, 0.25)
    add(buf, A.chime(2093, 1.2), 40.55, 0.15)
    # S10
    for k in range(3):
        add(buf, A.clink(0.8), 43.1 + k * 0.28, 0.25, -0.3 + 0.3 * k)
    # S11
    add(buf, A.click(), 46.95, 0.5)
    add(buf, A.whoosh(0.35, 1500, 5000), 47.0, 0.22)
    add(buf, A.pop(988, 0.15), 47.85, 0.35)
    add(buf, A.pop(1175, 0.15), 48.5, 0.35)
    add(buf, A.chime(1568, 1.5), 49.6, 0.22)
    # S12
    for k in range(5):
        add(buf, A.click(0.015, 3400), 54.6 + k * 0.13, 0.18)
    add(buf, A.pop(880, 0.15), 55.6, 0.28)
    # S13
    add(buf, A.pop(1320, 0.12), 57.7, 0.28)
    add(buf, A.whoosh(0.4, 600, 2500), 58.3, 0.15)
    add(buf, A.pop(1175, 0.12), 59.3, 0.25)
    # S14
    add(buf, A.thump(0.35, 110), 65.35, 0.4, -0.2)
    add(buf, A.click(0.03, 1800), 66.05, 0.2)
    add(buf, A.pour(1.7), 66.4, 0.5, -0.1)
    add(buf, A.pop(2400, 0.06), 68.45, 0.25)
    add(buf, A.clink(1.2), 68.6, 0.35)
    # S15–S16
    add(buf, A.clink(1.4), 69.9, 0.25, 0.4)
    add(buf, A.chime(1320, 1.4), 78.75, 0.12)
    # S17
    add(buf, A.click(), 84.72, 0.45)
    add(buf, A.whoosh(0.5, 500, 4000), 85.55, 0.25)
    add(buf, A.click(), 88.9, 0.5)
    add(buf, A.whoosh(0.5, 500, 4000), 90.45, 0.25)
    add(buf, A.click(), 91.45, 0.5)
    add(buf, A.whoosh(0.3, 1500, 6000), 91.5, 0.25)
    # S18
    add(buf, A.chime(1175, 1.6), 92.8, 0.12)
    return buf


def main():
    sp = speech_stem()
    mu = music_stem()
    fx = sfx_stem()
    d = A.duck_curve(sp)
    mu_d = mu * (1 - 0.62 * d)[:, None]
    fx_d = fx * (1 - 0.25 * d)[:, None]
    for name, x in (("speech_stem", sp), ("music_stem", mu_d), ("sfx_stem", fx_d)):
        sf.write(os.path.join(OUT, f"{name}.wav"), x.astype(np.float32), SR, subtype="FLOAT")
    mix = sp + mu_d + fx_d * 0.8
    meter = pyln.Meter(SR)
    base, goal = mix.copy(), -14.0
    aim = goal
    for _ in range(6):
        m = base * 10 ** ((aim - meter.integrated_loudness(base)) / 20)
        m = A.true_peak_limit(m, -1.3)
        aim += goal - meter.integrated_loudness(m)
    mix = m[: T(DURATION)]
    sf.write(os.path.join(OUT, "mix.wav"), mix.astype(np.float32), SR, subtype="FLOAT")
    tp = 20 * np.log10(np.abs(signal.resample_poly(mix, 4, 1, axis=0)).max())
    print("LUFS", round(meter.integrated_loudness(mix), 2), "TP", round(tp, 2))


if __name__ == "__main__":
    main()
