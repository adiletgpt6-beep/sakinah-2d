"""Собирает 8-секундную запись приглашения (30 fps) из кадров CDP-скринкаста.

Кадры пишутся с реальными таймштампами (~50 к/с). Выходное время отображается в
исходное кусочно-линейной функцией по меткам (tap/names/scroll1/scroll2), для
каждого выходного кадра берётся ближайший по времени исходный кадр, поэтому
скролл остаётся ровным, без рывков.

python3 src/record/assemble.py build/rec assets/recordings/invite-8s.mp4
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
FPS = 30
d = json.loads((src / "frames.json").read_text())
frames = d["frames"]
t0 = frames[0]["t"]
ft = np.array([f["t"] - t0 for f in frames])
m = {k["label"]: k["t"] - t0 for k in d["marks"]}

# (выходное время, исходное время) — опорные точки
knots = [
    (0.0, m["tap"] - 0.7),   # закрытый конверт
    (0.7, m["tap"]),         # касание печати
    (3.5, m["names"]),       # интро-фильм ускорен ~2.9x
    (4.4, m["scroll1"]),     # имена
    (6.3, m["scroll2"]),     # плавный скролл к дате
    (8.0, m["end"] - 0.05),  # скролл к месту проведения
]
ko, ki = zip(*knots)
n = int(round(8.0 * FPS))
dst.parent.mkdir(parents=True, exist_ok=True)
lst = dst.with_suffix(".ffconcat")
lines = ["ffconcat version 1.0"]
for i in range(n):
    ti = float(np.interp(i / FPS, ko, ki))
    j = int(np.argmin(np.abs(ft - ti)))
    lines += [f"file '{(src / frames[j]['name']).resolve()}'", f"duration {1 / FPS:.6f}"]
lines.append(lines[-2])
lst.write_text("\n".join(lines) + "\n")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
                "-vf", f"fps={FPS},scale=1170:2532:flags=lanczos,format=yuv420p", "-frames:v", str(n),
                "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-r", str(FPS), str(dst)], check=True)
lst.unlink()
print("wrote", dst)
