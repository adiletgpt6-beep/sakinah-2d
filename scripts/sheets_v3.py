"""Контрольные листы V3 → out/v3/qa/:
 compare_v2_v3.jpg — V2/V3 в одном масштабе (реакция пары, открытие S1, карта, панель 120, Instagram, карточка, WhatsApp)
 source_vs_v3.jpg  — 14 точек: кадр мобильной записи (как есть) / кадр V3 с тем же содержимым
 feed_360.jpg      — 360×640 с имитацией интерфейса ленты (подпись, кнопки справа)
 gestures_*.jpg    — серии кадров каждые 2 кадра для ключевых жестов
 compare_v2_v3.mp4 — короткое движущееся сравнение (бок о бок)"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from v3 import edit as E, rec  # noqa: E402

Q = os.path.join(ROOT, "out", "v3", "qa")
V3 = os.path.join(ROOT, "out", "v3", "Sakinah-Day-KG-V3-clean.mp4")
V3S = os.path.join(ROOT, "out", "v3", "Sakinah-Day-KG-V3.mp4")
V2 = os.path.join(ROOT, "out", "v2", "Sakinah-Day-Toy-KG-V2_clean.mp4")
TMP = os.path.join(ROOT, "build", "sheets_v3")
os.makedirs(TMP, exist_ok=True)
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def grab(src, t, out, w=360):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-vf", f"scale={w}:-2", out], check=True)
    return out


def label(inp, text, out):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", inp, "-vf",
                    f"drawbox=0:0:iw:34:black@0.7:fill,drawtext=fontfile={FONT}:text='{text}':fontcolor=white:fontsize=18:x=8:y=8", out], check=True)
    return out


def grid(files, cols, out):
    rows = [files[i:i + cols] for i in range(0, len(files), cols)]
    rfiles = []
    for k, r in enumerate(rows):
        while len(r) < cols:
            r = r + [r[-1]]
        rf = os.path.join(TMP, f"row{k}_{os.path.basename(out)}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error"] + sum([["-i", f] for f in r], []) + ["-filter_complex", f"hstack={cols}", rf], check=True)
        rfiles.append(rf)
    if len(rfiles) == 1:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", rfiles[0], "-q:v", "3", out], check=True)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error"] + sum([["-i", f] for f in rfiles], []) + ["-filter_complex", f"vstack={len(rfiles)}", "-q:v", "3", out], check=True)


# 1) V2/V3
PAIRS = [("реакция пары", 6.2, 6.6), ("открытие S1", 25.6, 27.6), ("карта", 31.95, E.T0("s1_pass") + E.seg_time_of(E.S1_PASS, 664)),
         ("панель 120", 50.0, E.FLIP_120 + 0.6), ("Instagram", 84.2, E.T0("order") + 2.2), ("карточка", 96.0, E.T0("final") + 3.0),
         ("WhatsApp", 92.0, E.CUES["L19d"][0] + 1.6)]
fs = []
for i, (n, t2, t3) in enumerate(PAIRS):
    fs.append(label(grab(V2, t2, f"{TMP}/v2_{i}.png"), f"V2 {n}", f"{TMP}/v2l_{i}.png"))
    fs.append(label(grab(V3, t3, f"{TMP}/v3_{i}.png"), f"V3 {n}", f"{TMP}/v3l_{i}.png"))
grid(fs, 4, os.path.join(Q, "compare_v2_v3.jpg"))

# 2) источник / V3 (14 точек)
PTS = [(rec.S1, 44, "aigul", 5.6), (rec.S1, 74, "aigul", E.S06_TAP - 0.02)]
for f in (200, 281, 372, 448, 512, 646, 664, 740, 794, 858):
    PTS.append((rec.S1, f, "s1_pass", E.seg_time_of(E.S1_PASS, f) - 0.02 if f != 858 else E.S1_PASS_LEN - 0.05))
PTS += [(rec.PANEL, 120, "panel120", 4.6), (rec.CATALOG, 48, "order", 0.3 + 2.55 + 0.55 + 1.6)]
fs = []
for i, (cap, f, shot, t) in enumerate(PTS):
    src = os.path.join(rec.CAP, cap, "f24", f"{f:05d}.jpg")
    a = f"{TMP}/src_{i}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vf", "scale=-2:640,pad=360:640:(ow-iw)/2:0:color=gray", a], check=True)
    fs.append(label(a, f"запись {cap} #{f}", f"{TMP}/srcl_{i}.png"))
    fs.append(label(grab(V3, E.T0(shot) + t, f"{TMP}/v3p_{i}.png"), f"V3 {shot} {E.T0(shot) + t:.2f}s", f"{TMP}/v3pl_{i}.png"))
grid(fs, 6, os.path.join(Q, "source_vs_v3.jpg"))

# 3) 360×640 с интерфейсом ленты (вшитая версия)
fs = []
for i, t in enumerate((1.5, 6.0, 23.3, 27.0, 40.0, 58.5, E.FLIP_120 + 0.5, 77.8, 101.5, 106.2, 113.0, 122.0)):
    a = grab(V3S, t, f"{TMP}/feed_{i}.png", w=360)
    o = f"{TMP}/feedui_{i}.png"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", a, "-vf",
                    "drawbox=0:540:360:100:black@0.45:fill,drawbox=318:330:30:30:white@0.8:t=3,drawbox=318:380:30:30:white@0.8:t=3,"
                    "drawbox=318:430:30:30:white@0.8:t=3,drawbox=318:480:30:30:white@0.8:t=3,"
                    f"drawtext=fontfile={FONT}:text='sakinah.day · Реклама':fontcolor=white:fontsize=14:x=12:y=560,"
                    f"drawtext=fontfile={FONT}:text='{t:.1f}s':fontcolor=yellow:fontsize=14:x=8:y=8", o], check=True)
    fs.append(o)
grid(fs, 6, os.path.join(Q, "feed_360.jpg"))

# 4) серии ключевых жестов (каждые 2 кадра) + стыки
GEST = {"tokto": (E.T0("tokto") + 1.5, 1.6), "aigul_recognition": (E.T0("aigul") + 1.2, 2.0), "aigul_turn": (E.T1("s1_pass") - 1.6, 1.4),
        "guest_asks": (E.T0("guest") + 0.3, 2.0), "seal_tap": (E.T0("aigul") + E.S06_TAP - 0.5, 0.9),
        "order_tap": (E.CUES["L19c"][0] + 1.45 - 0.5, 0.9), "wa_send": (E.CUES["L19d"][0] + 1.15 - 0.5, 0.9)}
for name, (t0, d) in GEST.items():
    fs = [grab(V3, t0 + k * 2 / 24, f"{TMP}/g_{name}_{k}.png", w=240) for k in range(int(d * 12))]
    grid(fs, 8, os.path.join(Q, f"gestures_{name}.jpg"))
fs = []
for name, a, b in E.SHOTS[1:]:
    fs.append(label(grab(V3, a - 1 / 24, f"{TMP}/j_{name}_a.png", w=240), f"до {name}", f"{TMP}/jl_{name}_a.png"))
    fs.append(label(grab(V3, a + 0.001, f"{TMP}/j_{name}_b.png", w=240), f"{name}", f"{TMP}/jl_{name}_b.png"))
grid(fs, 8, os.path.join(Q, "joins.jpg"))

# 5) движущееся сравнение (бок о бок, одинаковый масштаб): открытие S1 и финал покупки
clips = [(25.0, E.T0("aigul") + 5.0, 4.0), (84.0, E.T0("order") + 1.0, 5.0), (92.0, E.CUES["L19d"][0] + 0.5, 3.0)]
parts = []
for i, (a2, a3, d) in enumerate(clips):
    o = f"{TMP}/cmp_{i}.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(a2), "-t", str(d), "-i", V2, "-ss", str(a3), "-t", str(d), "-i", V3, "-filter_complex",
                    f"[0:v]scale=540:960,drawtext=fontfile={FONT}:text='V2':fontcolor=white:fontsize=36:x=20:y=20[a];"
                    f"[1:v]scale=540:960,drawtext=fontfile={FONT}:text='V3':fontcolor=white:fontsize=36:x=20:y=20[b];[a][b]hstack,fps=24[v]",
                    "-map", "[v]", "-an", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", o], check=True)
    parts.append(o)
lst = f"{TMP}/cmp.txt"
open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart",
                os.path.join(Q, "compare_v2_v3.mp4")], check=True)
print("sheets ok")

# 6) три сцены актёрской проверки на 0,5× (1× — в самом ролике; покадрово — gestures_*.jpg)
for name, (t0, d) in (("tokto", (E.T0("tokto") + 1.0, 3.0)), ("aigul_recognition", (E.T0("aigul") + 0.8, 3.4)),
                      ("aigul_turn", (E.T1("s1_pass") - 2.0, 2.0)), ("guest_asks", (E.T0("guest"), 3.6))):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(t0), "-t", str(d), "-i", V3, "-vf", "setpts=2.0*PTS,scale=540:960", "-an",
                    "-r", "24", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", os.path.join(Q, f"half_speed_{name}.mp4")], check=True)
print("half-speed ok")
