"""Отрисовать кадр(ы) мастер-таймлайна: python scripts/still.py out.png 12.3 [--subs]"""
import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from render import render_frame
import skia
out = sys.argv[1]; ts = [float(x) for x in sys.argv[2].split(",")]
subs = "--subs" in sys.argv
imgs = [render_frame(t, subs) for t in ts]
if len(imgs) == 1:
    imgs[0].save(out, skia.kPNG)
else:
    n = len(imgs); cols = min(n, 4); rows = (n + cols - 1) // cols
    s = skia.Surface(cols * 360, rows * 640); cv = s.getCanvas()
    for i, im in enumerate(imgs):
        cv.drawImageRect(im, skia.Rect.MakeXYWH((i % cols) * 360, (i // cols) * 640, 360, 640), skia.SamplingOptions(skia.FilterMode.kLinear))
    s.makeImageSnapshot().save(out, skia.kPNG)
