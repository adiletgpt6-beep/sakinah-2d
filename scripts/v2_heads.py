"""Лист голов V2: ракурсы и эмоции. python scripts/v2_heads.py out.png [имя ...]"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import skia
from engine.ink import paint, font, draw_text
from v2.face import Head, Expr
from v2.cast import ALL

out = sys.argv[1]
names = sys.argv[2:] or ["aidana", "azamat", "aigul"]
views = [("фас", 0, 0, Expr()), ("¾ вправо", 0.5, 0, Expr(gx=0.2)), ("¾ влево", -0.5, 0, Expr(gx=-0.2)), ("профиль", 1.0, 0, Expr()),
         ("вниз на экран", 0.18, 0.75, Expr(gy=0.9, lid=0.7)), ("назад", -0.1, -0.4, Expr(gy=-0.3)),
         ("нейтрально", 0.15, 0, Expr()), ("замешательство", 0.25, 0.05, Expr(brow_in=0.9, knit=0.4, asym=-0.3, smile=-0.25, gx=0.4)),
         ("узнавание", 0.1, -0.05, Expr(lid=1.18, brow_in=0.5, brow_out=0.8, open=0.25, round=0.3)),
         ("тёплая улыбка", 0.2, 0.05, Expr(smile=0.85, lower=0.55, brow_in=0.2)), ("смех", -0.2, -0.1, Expr(laugh=1.0, lower=0.8, smile=1, brow_in=0.4, blink=0.0, open=0.6, teeth=0.6))]
cw, ch = 300, 330
Wd, Hd = cw * len(views), ch * len(names)
s = skia.Surface(Wd, Hd)
cv = s.getCanvas()
cv.clear(0xFFE9E2D6)
for r, n in enumerate(names):
    h = Head(ALL[n])
    for c, (lab, yaw, pitch, e) in enumerate(views):
        cx, cy = c * cw + cw / 2, r * ch + ch / 2 + 10
        h.draw(cv, cx, cy, 230, yaw, pitch, 0, e, t=0)
        draw_text(cv, lab, cx, r * ch + 26, font("SemiBold", 20), color="#3A3346", stroke_w=0, shadow=False)
s.makeImageSnapshot().save(out, skia.kPNG)
print(out)
