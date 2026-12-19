"""Параллельный рендер V2 (без звука): python3 scripts/render_v2.py OUT.mp4 [--subs] [--jobs 4] [--from S --to E]"""
import argparse
import os
import subprocess
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from v2.edit import DURATION, FPS  # noqa: E402


def work(args):
    f0, f1, out, subs = args
    from v2.render import render_range
    render_range(f0, f1, out, subs)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--subs", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--chunk", type=float, default=3.0)
    ap.add_argument("--from", dest="t0", type=float, default=0.0)
    ap.add_argument("--to", dest="t1", type=float, default=DURATION)
    a = ap.parse_args()
    tmp = os.path.join(os.path.dirname(os.path.abspath(a.out)), "_seg_" + os.path.basename(a.out))
    os.makedirs(tmp, exist_ok=True)
    F0, F1 = int(round(a.t0 * FPS)), int(round(a.t1 * FPS))
    step = int(a.chunk * FPS)
    tasks = [(f, min(F1, f + step), os.path.join(tmp, f"{i:03d}.mp4"), a.subs) for i, f in enumerate(range(F0, F1, step))]
    with Pool(a.jobs) as p:
        for i, r in enumerate(p.imap(work, tasks)):
            print(f"[{i + 1}/{len(tasks)}]", flush=True)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{t[2]}'\n" for t in tasks))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", a.out], check=True)
    print("done", a.out)
