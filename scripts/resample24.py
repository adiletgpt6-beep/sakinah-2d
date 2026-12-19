"""Пересэмплирование скринкаста в 24 к/с по реальным таймштампам (держим последний готовый кадр, без интерполяции букв)."""
import json, sys, os, bisect, shutil
src = sys.argv[1]; d = json.load(open(f"{src}/frames.json")); fr = d["frames"]; t0 = fr[0]["t"]
# Временная карта: интервалы glide (метки :start/:end со slow>1) сжимаются в slow раз.
segs = []; ms = {m["label"]: m for m in d["marks"]}
for m in d["marks"]:
    if m["label"].endswith(":start") and m.get("slow", 1) > 1:
        e = ms[m["label"][:-6] + ":end"]; segs.append((m["t"] - t0, e["t"] - t0, m["slow"]))
def warp(t):
    out = t
    for a, b, k in segs:
        if t > a: out -= (min(t, b) - a) * (1 - 1 / k)
    return out
ts = [warp(f["t"] - t0) for f in fr]; out = f"{src}/f24"; os.makedirs(out, exist_ok=True)
n = int(warp(ms["stop"]["t"] - t0) * 24) if "stop" in ms else int(ts[-1] * 24); gaps = []; prev = None
for i in range(n):
    k = max(0, bisect.bisect_right(ts, i / 24) - 1)
    shutil.copyfile(f"{src}/{fr[k]['name']}", f"{out}/{i:05d}.jpg")
    if k == prev: gaps.append(i)
    prev = k
marks = {m["label"]: {**m, "f": round(warp(m["t"] - t0) * 24)} for m in d["marks"]}
json.dump({"frames24": n, "marks": marks}, open(f"{src}/marks24.json", "w"), ensure_ascii=False, indent=1)
print(n, "frames @24; repeated frames:", len(gaps))
