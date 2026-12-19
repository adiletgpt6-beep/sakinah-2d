"""QA V3: python3 scripts/qa_v3.py → out/v3/qa/ (отчёт qa.json + листы).
ffprobe-спецификация, полное декодирование, громкость/пик, моно-совместимость, чёрные кадры, геометрия телефона
(отношение 390:844 ±1 %, рамка 12–16 px в базовом плане), касания внутри кнопок, номер, контрольные листы."""
import glob
import json
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
O = os.path.join(ROOT, "out", "v3")
Q = os.path.join(O, "qa")
os.makedirs(Q, exist_ok=True)
R = {}


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, shell=isinstance(cmd, str))


for name in ("Sakinah-Day-KG-V3.mp4", "Sakinah-Day-KG-V3-clean.mp4", "Sakinah-Day-KG-V3-short.mp4", "Sakinah-Day-KG-V3-light.mp4"):
    p = os.path.join(O, name)
    pr = json.loads(sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", p]).stdout)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
    dec = sh(["ffmpeg", "-v", "error", "-i", p, "-f", "null", "-"])
    head = open(p, "rb").read(200000)
    R[name] = dict(size=int(pr["format"]["size"]), duration=float(pr["format"]["duration"]), w=v["width"], h=v["height"], fps=v["r_frame_rate"],
                   codec=v["codec_name"], profile=v.get("profile"), pix=v["pix_fmt"], prim=v.get("color_primaries"), trc=v.get("color_transfer"),
                   space=v.get("color_space"), acodec=a["codec_name"], ar=a["sample_rate"], ch=a["channels"],
                   faststart=head.find(b"moov") < head.find(b"mdat") if b"mdat" in head else True, decode_errors=dec.stderr.strip()[:300])
    # громкость
    ln = sh(f"ffmpeg -v info -i '{p}' -af loudnorm=print_format=json -f null - 2>&1 | tail -13").stdout
    try:
        j = json.loads(ln[ln.index("{"):])
        R[name].update(lufs=float(j["input_i"]), tp=float(j["input_tp"]))
    except Exception as e:
        R[name]["loudness_err"] = str(e)
    bd = sh(f"ffmpeg -v info -i '{p}' -vf blackdetect=d=0.25:pix_th=0.06 -an -f null - 2>&1 | grep -c black_start").stdout.strip()
    R[name]["black_segments"] = int(bd or 0)

# моно-совместимость микса
import soundfile as sf  # noqa: E402
import pyloudnorm as pyln  # noqa: E402
x, sr = sf.read(os.path.join(ROOT, "build", "audio_v3", "mix.wav"))
m = pyln.Meter(sr)
R["mono"] = dict(stereo_lufs=round(m.integrated_loudness(x), 2), mono_lufs=round(m.integrated_loudness(x.mean(axis=1)), 2))

# геометрия и касания
from v3.device import CSS_W, CSS_H, BEZEL  # noqa: E402
dev, taps = [], []
for f in sorted(glob.glob(os.path.join(ROOT, "build", "out_v3", "geometry", "*.json"))):
    d = json.load(open(f))
    dev += d["device"]; taps += d["taps"]
_u = {}
for r in dev:
    _u[(r["shot"], r["t"], r["label"])] = r
dev = list(_u.values())
bad = []
for r in dev:
    c = r["corners"]
    wtop = np.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]); wbot = np.hypot(c[2][0] - c[3][0], c[2][1] - c[3][1])
    hl = np.hypot(c[3][0] - c[0][0], c[3][1] - c[0][1]); hr = np.hypot(c[2][0] - c[1][0], c[2][1] - c[1][1])
    ratio = ((wtop + wbot) / 2) / ((hl + hr) / 2)
    if abs(r["yaw"]) < 0.05 and abs(r["pitch"]) < 0.05 and abs(ratio / (CSS_W / CSS_H) - 1) > 0.01:
        bad.append((r["shot"], r["t"], round(ratio, 4)))
prod = [r for r in dev if r["label"] and r["label"] != "v2-compat"]
bez = sorted({round(BEZEL * r["s"], 1) for r in prod if r["label"] in ("S07 S1", "S09 A", "S09 B", "S11 panel", "S12 panel", "S13 panel", "S17 один телефон", "S06-ots")})
R["geometry"] = dict(frames_logged=len(dev), product_frames=len(prod), aspect_violations=bad[:20], n_violations=len(bad),
                     bezel_px_main=[min(bez), max(bez)] if bez else None)
seen, tl = set(), []
for tp in taps:
    k = (tp["label"], round(tp["t"], 1))
    if k in seen:
        continue
    seen.add(k); tl.append(tp)
R["taps"] = [dict(label=t["label"], t=t["t"], inside=t["inside"], css=t["css"], rect=t["rect"]) for t in tl if t["label"]]
R["taps_outside"] = [t for t in R["taps"] if t["inside"] is False]
# номер
from v3 import edit as E  # noqa: E402
R["number"] = dict(text=E.PHONE_NUMBER, digits_ok="".join(ch for ch in E.PHONE_NUMBER if ch.isdigit()) == E.PHONE_DIGITS == "996998083828",
                   wa_link=E.WA_LINK)
json.dump(R, open(os.path.join(Q, "qa.json"), "w"), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in R.items() if k not in ("taps",)}, ensure_ascii=False, indent=1)[:4000])
print("taps:", len(R["taps"]), "outside:", len(R["taps_outside"]))
