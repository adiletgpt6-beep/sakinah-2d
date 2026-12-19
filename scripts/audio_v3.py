"""Звук V3: те же дубли V2 (без перезаписи, только новые старты; L19b разложен на 4 смысловые части),
своя музыка и шумы (синтез в коде), сведение. Без фанфар и «кассы» на 120.

python3 scripts/audio_v3.py → build/audio_v3/{speech,music,sfx}_stem.wav, mix.wav (−14 LUFS-I, ≤ −1 dBTP)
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
from v3.edit import CUES, DURATION, T0, T1, SAY_120, S06_TAP, S1_PASS, S1_RSVP, S1_RSVP2, RSVP_A, seg_time_of  # noqa: E402

SR = A.SR
N = int((DURATION + 0.6) * SR)
OUT = os.path.join(ROOT, "build", "audio_v3")
os.makedirs(OUT, exist_ok=True)
add, T, note = A.add, A.T, A.note
rng = np.random.default_rng(11)


def speech_stem():
    buf = np.zeros((N, 2))
    pans = {"aidana": -0.18, "azamat": 0.18, "aigul": -0.05, "husband": 0.2, "daughter": -0.3, "guest": -0.2, "phone": 0.12, "narrator": 0.0}
    for lid, (t0, spk, take, seg) in CUES.items():
        x, sr = sf.read(os.path.join(ROOT, "assets", "voice_v2", f"{take}.wav"), dtype="float64")
        if x.ndim > 1:
            x = x.mean(axis=1)
        assert sr == SR, (take, sr)
        if seg is not None:
            x = x[int(seg[0] * SR): int(seg[1] * SR)].copy()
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


S = T0
SECTIONS = [  # (начало, конец, интенсивность)
    (0.0, T0("tokto") + 2.2, 0.25),               # кухня: лёгкий щипок под вопрос ресторана
    (T0("tokto") + 2.2, T0("tokto") + 3.1, 0.0),  # «Токто!» — стоп
    (T0("tokto") + 3.1, T0("send"), 0.45),
    (T0("send"), T0("aigul"), 0.7),               # идея → печать → отправка
    (T0("aigul"), T0("aigul") + S06_TAP, 0.0),    # пауза: эже видит своё имя
    (T0("s1_pass"), T0("table3"), 0.65),          # мелодия на раскрытии печати и всём S1
    (T0("table3"), T0("panel120"), 0.7),
    (T0("panel120"), T0("bakyt"), 0.6),           # панель (без фанфар на 120)
    (T0("bakyt"), T0("tea"), 0.45),
    (T0("tea"), T0("wedding"), 0.55),             # тепло, чай, короткая тишина в конце
    (T0("wedding"), T0("guest"), 1.0),            # той — полнее всего
    (T0("guest"), T0("final"), 0.5),
    (T0("final"), DURATION, 0.3),                 # тихо под номером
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
            if T0("s1_pass") <= tt < T0("panel120") or T0("tea") <= tt < T0("guest"):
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
        add(buf, pl(n, 1.2, 0.8), T0("send") + 0.05 + k * 0.08, 0.22, 0.3 - 0.1 * k)
    # раскрытие печати — колокольчатый аккорд
    for k, n in enumerate(["A4", "D5", "F#5", "A5"]):
        add(buf, pl(n, 2.0, 0.85), T0("s1_pass") + 0.08 + k * 0.06, 0.2)
    # 120 — без фанфар: один мягкий тон баса под слово
    add(buf, A.ks_pluck(note("D3"), 1.6, 0.4, 0.998), SAY_120, 0.12)
    # финальная «кнопка» — тихо, под номером
    for n in ["D3", "A3", "D4", "F#4", "A4"]:
        add(buf, A.ks_pluck(note(n), 3.0, 0.5, 0.998), T0("final") + 0.7, 0.16)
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
    sp, ag, fam = T0("s1_pass"), T0("aigul"), T0("family")
    add(buf, A.room_tone(ag, "kitchen"), 0.0, 0.7)
    add(buf, A.room_tone(T0("panel120") - ag, "room"), ag, 0.6)
    add(buf, A.room_tone(T0("wedding") - T0("panel120"), "kitchen"), T0("panel120"), 0.5)
    add(buf, murmur(T0("order") - T0("wedding")), T0("wedding"), 0.8)
    # S02: тянется, стоп
    tk = T0("tokto")
    add(buf, A.thump(0.2, 160), tk + 0.85, 0.3, 0.3)
    add(buf, A.whoosh(0.3, 300, 1500), tk + 1.9, 0.22, -0.1)
    add(buf, A.thump(0.22, 140), tk + 2.25, 0.3, 0.3)
    # S03 сообщение
    add(buf, A.buzz(0.3), T0("message") + 0.1, 0.2)
    add(buf, A.pop(1200, 0.15), T0("message") + 0.55, 0.3)
    # S04
    nb = T0("notebook")
    add(buf, A.scribble(0.75, 8), nb + 0.45, 0.4, 0.3)
    for k in range(4):
        add(buf, A.thump(0.12, 220), nb + 1.95 + k * 0.23, 0.2, -0.3)
    # S05: круг → печать → касание → полёт → уведомление
    sd = T0("send")
    K = 4.1 / 4.6
    add(buf, A.scribble(0.9, 4), sd, 0.5, -0.1)
    add(buf, A.thump(0.45, 90), sd + 1.0 * K, 0.5)
    add(buf, A.chime(1760, 1.2), sd + 1.02 * K, 0.15)
    add(buf, A.click(), sd + 2.45 * K, 0.45, -0.3)
    add(buf, A.whoosh(0.7, 600, 5000), sd + 2.55 * K, 0.3, 0.0)
    add(buf, A.chime(1320, 1.2), sd + 3.15 * K, 0.18, 0.3)
    add(buf, A.paper(0.5), sd + 3.72, 0.25)
    # S06 касание печати → открытие
    add(buf, A.click(), ag + S06_TAP, 0.45)
    add(buf, A.paper(1.0), sp + 0.1, 0.3)
    add(buf, A.whoosh(1.2, 300, 5000), sp + 1.6, 0.2)
    # S07 свайпы (по сегментам) и карта
    for f in (325, 390, 462, 531, 585, 701, 757, 809):
        add(buf, A.whoosh(0.45, 600, 2500), sp + seg_time_of(S1_PASS, f), 0.12)
    add(buf, A.click(), sp + seg_time_of(S1_PASS, 664), 0.45)
    t08 = sp + seg_time_of(S1_PASS, 425)
    add(buf, A.paper(0.4), t08, 0.22, -0.4)
    add(buf, A.thump(0.15, 300), sp + seg_time_of(S1_PASS, 624) + 0.6, 0.2, -0.4)
    # S08 шаги дочери, пиала на блюдце
    for k in range(4):
        add(buf, A.thump(0.15, 120), fam + 0.05 + k * 0.22, 0.18, -0.5)
    add(buf, A.clink(0.6), fam + 1.0, 0.15, 0.4)
    # S09 касания анкеты
    rs = T0("rsvp")
    for f in (878, 925, 952):
        add(buf, A.click(), rs + seg_time_of(S1_RSVP, f), 0.45)
    b2 = rs + RSVP_A + 1.3
    add(buf, A.click(), b2 + seg_time_of(S1_RSVP2, 1081), 0.45)
    add(buf, A.chime(1568, 1.4), b2 + seg_time_of(S1_RSVP2, 1110), 0.22)
    # S10
    for k in range(3):
        add(buf, A.clink(0.8), T0("table3") + 0.6 + k * 0.12, 0.25, -0.3 + 0.3 * k)
    # S11 панель
    p1 = T0("panel120")
    c11 = CUES["L11"][0]
    add(buf, A.click(), c11 - 0.05, 0.5)
    add(buf, A.whoosh(0.35, 1500, 5000), c11, 0.2)
    add(buf, A.pop(988, 0.15), c11 + 0.32, 0.3)
    add(buf, A.pop(1175, 0.15), c11 + 1.23, 0.3)
    # S12 поиск
    bk = T0("bakyt")
    add(buf, A.click(), bk + 0.15, 0.4)
    for k in range(5):
        add(buf, A.click(0.015, 3400), bk + 0.45 + k * 0.25, 0.16)
    add(buf, A.pop(880, 0.15), CUES["L13"][0] + 0.8, 0.26)
    add(buf, A.pop(1320, 0.12), T0("nurgul") + 0.9, 0.26)
    # S14 чай
    te = T0("tea")
    add(buf, A.thump(0.35, 110), te + 3.5, 0.4, -0.2)
    add(buf, A.pour(1.7), te + 4.8 + 0.6, 0.5, -0.1)
    add(buf, A.pop(2400, 0.06), te + 4.8 + 2.15, 0.25)
    # S15–S16
    add(buf, A.clink(1.4), T0("wedding") + 0.4, 0.25, 0.4)
    add(buf, A.whoosh(0.5, 400, 3000), T0("guest") + 3.65, 0.2)
    add(buf, A.pop(880, 0.15), T0("guest") + 3.95, 0.25)
    # S17 один телефон: касания и смены экранов
    o = T0("order")
    l19a, l19c, l19d = CUES["L19a"][0], CUES["L19c"][0], CUES["L19d"][0]
    t_link = l19a + 2.55
    add(buf, A.whoosh(0.4, 500, 4000), o, 0.18)
    add(buf, A.click(), t_link, 0.45)
    add(buf, A.whoosh(0.4, 500, 4000), t_link + 0.2, 0.2)
    add(buf, A.whoosh(0.4, 800, 3000), o + 0.3 + 2.55 + 0.55 + 1.7, 0.12)
    tap_order = l19c + 1.45
    add(buf, A.click(), tap_order, 0.5)
    add(buf, A.whoosh(0.4, 500, 4000), tap_order + 0.35, 0.2)
    add(buf, A.click(), l19d + 1.15, 0.5)
    add(buf, A.whoosh(0.3, 1500, 6000), l19d + 1.18, 0.22)
    # S18
    add(buf, A.chime(1175, 1.6), T0("final") + 0.6, 0.12)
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
