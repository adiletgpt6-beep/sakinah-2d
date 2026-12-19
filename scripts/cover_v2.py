"""Обложка V2 (1080×1920): эже узнаёт своё имя + вопрос ролика. python3 scripts/cover_v2.py out.png"""
import os
import sys

import skia

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from v2.render import draw_frame, W, H  # noqa: E402
from v2 import ui  # noqa: E402
from engine.ink import font, paint  # noqa: E402

s = skia.Surface(W, H)
cv = s.getCanvas()
draw_frame(cv, 23.3, subs=False)
ui.title(cv, "Тоюңузга канча конок келет?", 495, 300, 1.0, 0.0, size=74)
f = font("Black", 46)
txt = "Sakinah.day"
cv.drawString(txt, 495 - f.measureText(txt) / 2, 1440, f, paint("#FFFFFF"))
s.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
print("cover", sys.argv[1])
