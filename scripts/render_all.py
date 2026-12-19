"""Параллельный рендер мастер-видео (без звука): python scripts/render_all.py OUT.mp4 [--subs] [--jobs 4]"""
import os, sys, subprocess, argparse
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from timeline.edit import DURATION, FPS

def work(args):
    f0, f1, out, subs = args
    from render import render_range
    render_range(f0, f1, out, subs)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out"); ap.add_argument("--subs", action="store_true"); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--chunk", type=float, default=4.0)
    a = ap.parse_args()
    tmp = os.path.join(os.path.dirname(os.path.abspath(a.out)), "_seg_" + os.path.basename(a.out))
    os.makedirs(tmp, exist_ok=True)
    N = int(round(DURATION * FPS)); step = int(a.chunk * FPS)
    tasks = [(f, min(N, f + step), os.path.join(tmp, f"{i:03d}.mp4"), a.subs) for i, f in enumerate(range(0, N, step))]
    with Pool(a.jobs) as p:
        for i, r in enumerate(p.imap(work, tasks)):
            print(f"[{i+1}/{len(tasks)}] {r}", flush=True)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("".join(f"file '{t[2]}'\n" for t in tasks))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", a.out], check=True)
    print("done", a.out)
