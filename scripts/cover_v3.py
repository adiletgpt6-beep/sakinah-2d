"""Обложка V3: лицо эже + весь телефон с её именем + вопрос. Проверка обрезки сетки профиля (центр 3:4 и 1:1).
python3 scripts/cover_v3.py out.png"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import skia  # noqa: E402
from v3 import common as K, rec, typo  # noqa: E402
from v3.device import Device  # noqa: E402
from v2.act import ev, expr  # noqa: E402

W, H = 1080, 1920
s = skia.Surface(W, H)
cv = s.getCanvas()
g = 30.0
K.rose_stage(cv, g)
Device(680, 1100, 940).draw(cv, rec.content(rec.S1, 44), label="cover")
ex = expr("aigul", 999.0, ev(dict(target=(630, 800), smile=0.85, lower=0.5, brow_out=0.5, blush=0.5, glasses_dy=0.055), 0))
K.bust(cv, "aigul", 260, 1760, 310, g, dict(yaw=0.3, pitch=0.06, roll=-0.03), ex)
f = typo.font("Black", 92)
for i, ln in enumerate(("Тоюңузга канча", "конок келет?")):
    w = f.measureText(ln)
    y = 440 + i * 108
    sh = typo.P("#5A2E3A", 0.35); sh.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
    cv.drawString(ln, 520 - w / 2 + 4, y + 6, f, sh)
    cv.drawString(ln, 520 - w / 2, y, f, typo.P(typo.WINE))
img = s.makeImageSnapshot()
img.save(sys.argv[1], skia.kPNG)
# проверка обрезки: 3:4 (1080×1440, центр) и 1:1 (1080×1080, центр)
base = os.path.splitext(sys.argv[1])[0]
for name, hh in (("grid34", 1440), ("grid11", 1080)):
    c = skia.Surface(W, hh)
    c.getCanvas().drawImage(img, 0, -(H - hh) / 2)
    c.makeImageSnapshot().save(f"{base}-{name}.png", skia.kPNG)
print("cover ok")
