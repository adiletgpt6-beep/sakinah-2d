"""Параллельный рендер V3 (без звука), чистая и вшитая версии за один проход:
python3 scripts/render_v3.py OUTDIR [--jobs 4] [--from S --to E]  → OUTDIR/master_clean.mp4, master_subs.mp4, geometry/*.json"""
import argparse
import os
import subprocess
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from v3.edit import DURATION, FPS  # noqa: E402


def work(args):
    f0, f1, oc, os_, lg = args
    from v3.render import render_range
    render_range(f0, f1, oc, os_, lg)
    return oc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--chunk", type=float, default=2.5)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=DURATION)
    a = ap.parse_args()
    seg = os.path.join(a.outdir, "_seg"); geo = os.path.join(a.outdir, "geometry")
    os.makedirs(seg, exist_ok=True); os.makedirs(geo, exist_ok=True)
    F0, F1 = int(round(a.t0 * FPS)), int(round(a.t1 * FPS))
    step = int(a.chunk * FPS)
    tasks = [(f, min(F1, f + step), os.path.join(seg, f"c{f:05d}.mp4"), os.path.join(seg, f"s{f:05d}.mp4"),
              os.path.join(geo, f"{f:05d}.json")) for f in range(F0, F1, step)]
    with Pool(a.jobs) as p:
        for i, r in enumerate(p.imap_unordered(work, tasks)):
            print(f"[{i + 1}/{len(tasks)}]", flush=True)
    for k, name in ((2, "master_clean.mp4"), (3, "master_subs.mp4")):
        lst = os.path.join(seg, f"list{k}.txt")
        open(lst, "w").write("".join(f"file '{os.path.abspath(t[k])}'\n" for t in tasks))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        os.path.join(a.outdir, name)], check=True)
    print("done", a.outdir)
