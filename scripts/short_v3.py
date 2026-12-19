"""Короткая версия V3 (≈31 с) из того же мастера, без новой генерации: python3 scripts/short_v3.py IN.mp4 OUT.mp4
Монтаж — только по границам реплик (см. SEGS); на стыках — короткие звуковые фейды."""
import os
import subprocess
import sys
import tempfile

SEGS = [  # (начало, конец) мастера, с
    (0.00, 3.50),     # вопрос ресторана: «Тоюңузга канча конок келет?»
    (21.20, 24.90),   # эже узнаёт своё имя (L07)
    (26.00, 28.50),   # касание печати → открытие S1
    (38.40, 42.30),   # дата и место (L08)
    (68.30, 73.10),   # панель: 1 жооп — 3 конок — 120 (L11)
    (96.60, 103.70),  # гостья спрашивает → номер WhatsApp (L17–L18)
    (118.50, 124.50), # финальная карточка: три строки
]
src, out = sys.argv[1], sys.argv[2]
tmp = tempfile.mkdtemp()
parts = []
for i, (a, b) in enumerate(SEGS):
    p = os.path.join(tmp, f"{i:02d}.mp4")
    d = b - a
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-t", f"{d:.3f}",
                    "-af", f"afade=t=in:st=0:d=0.06,afade=t=out:st={d - 0.10:.3f}:d=0.10",
                    "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-r", "24", "-fps_mode", "cfr",
                    "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709",
                    "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2", p], check=True)
    parts.append(p)
lst = os.path.join(tmp, "l.txt")
open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
cat = os.path.join(tmp, "cat.mp4")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", cat], check=True)
# короткая версия плотнее по речи → громкость выравнивается к −14 LUFS тем же двухпроходным loudnorm
import json  # noqa: E402
r = subprocess.run(f"ffmpeg -i '{cat}' -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | tail -12", shell=True, capture_output=True, text=True).stdout
m = json.loads(r[r.index("{"):])
af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
      f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", cat, "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", out], check=True)
print("short", round(sum(b - a for a, b in SEGS), 2), "s →", out)
