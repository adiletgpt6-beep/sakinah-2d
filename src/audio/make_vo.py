"""Дорожка озвучки (ElevenLabs, eleven_v4) -> assets/sfx/vo-track.wav, 48 кГц, стерео, 20 с.

Реплики лежат в assets/vo/<сцена>.mp3. Тишина по краям обрезается, громкость выравнивается по RMS,
длинные реплики слегка ускоряются (atempo без смены высоты), чтобы уложиться в сцену.

python3 src/audio/make_vo.py
"""
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
SR = 48000
# сцена: (старт, ускорение, голос, текст)
LINES = {
    "01": (0.25, 1.00, "Kari — Айдана", "Тойго үч күн калды!"),
    "02": (2.08, 1.12, "Жусуп Кыргыз — Азамат", "Ресторан сурап жатат... канча стол коёбуз?"),
    "03": (5.25, 1.00, "Kari — Айдана", "Ким келет? Ким келбейт?"),
    "05": (8.15, 1.00, "Svetlana — апа", "Баарына чалдыңарбы?!"),
    "07": (10.05, 1.08, "Kari — Айдана", "Токто... бир идея бар!"),
    "08": (12.45, 1.00, "Kari — Айдана", "Онлайн чакыруу жөнөтөбүз — коноктор өздөрү белгилейт!"),
    "final": (17.65, 1.00, "Жусуп Кыргыз — диктор", "Сакина. WhatsApp аркылуу жазыңыз!"),
}
TARGET_RMS = 10 ** (-14.5 / 20)


def load(name, tempo):
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "x.wav"
        af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse")
        if tempo != 1.0:
            af += f",atempo={tempo}"
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(ROOT / "assets/vo" / f"{name}.mp3"),
                        "-af", af, "-ar", str(SR), "-ac", "1", str(out)], check=True)
        x, _ = sf.read(out)
    # короткие фейды от щелчков
    n = int(0.008 * SR)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x * TARGET_RMS / np.sqrt(np.mean(x ** 2))


def main():
    total = np.zeros(20 * SR)
    for name, (at, tempo, voice, text) in LINES.items():
        x = load(name, tempo)
        s = int(at * SR)
        total[s:s + len(x)] += x[: len(total) - s]
        print(f"{name}: {at:5.2f}–{at + len(x) / SR:5.2f} с  {voice}: {text}")
    raw = ROOT / "build/vo-raw.wav"
    raw.parent.mkdir(exist_ok=True)
    sf.write(raw, np.stack([total, total], 1) * 0.5, SR)
    # компрессия + громкость под Reels (~-15 LUFS по голосу), true peak -1.5 dBFS
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af",
                    "acompressor=threshold=-20dB:ratio=3:attack=5:release=120:makeup=2,"
                    "loudnorm=I=-15:TP=-1.5:LRA=7,aresample=48000",
                    "-t", "20", str(ROOT / "assets/sfx/vo-track.wav")], check=True)


if __name__ == "__main__":
    main()
