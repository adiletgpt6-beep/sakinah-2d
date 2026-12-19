"""Перерендер выбранных фрагментов V3 (по началу в кадрах, шаг 60) и склейка: python3 scripts/rerender_v3.py OUTDIR f0 f1 ..."""
import os
import subprocess
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from v3.edit import DURATION, FPS  # noqa: E402

OUT = sys.argv[1]
SEG, GEO = os.path.join(OUT, "_seg"), os.path.join(OUT, "geometry")
F1 = int(round(DURATION * FPS))


def task(f):
    return (f, min(F1, f + 60), os.path.join(SEG, f"c{f:05d}.mp4"), os.path.join(SEG, f"s{f:05d}.mp4"), os.path.join(GEO, f"{f:05d}.json"))


def work(a):
    from v3.render import render_range
    render_range(*a)
    return a[0]


if __name__ == "__main__":
    with Pool(4) as p:
        for r in p.imap_unordered(work, [task(int(x)) for x in sys.argv[2:]]):
            print("re", r, flush=True)
    allf = list(range(0, F1, 60))
    for k, name in ((2, "master_clean.mp4"), (3, "master_subs.mp4")):
        lst = os.path.join(SEG, f"list{k}.txt")
        open(lst, "w").write("".join(f"file '{os.path.abspath(task(f)[k])}'\n" for f in allf))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", os.path.join(OUT, name)], check=True)
    print("done")
