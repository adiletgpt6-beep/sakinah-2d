"""Обложка 1080×1920: вопрос + реакция пары (кадр из S02, «Мен чалгам го!»)."""
import sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import skia
from render import W, H, draw_frame
from engine.ink import C
from scenes.common import caption, pill

G = float(sys.argv[2]) if len(sys.argv) > 2 else 4.8
out = sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "out/Sakinah-Day-Toy-KG_cover.png")
s = skia.Surface(W, H); cv = s.getCanvas()
draw_frame(cv, G)
p = skia.Paint(Shader=skia.GradientShader.MakeLinear([(0, 0), (0, 760)], [skia.ColorSetARGB(215, 14, 26, 58), skia.ColorSetARGB(0, 14, 26, 58)]))
cv.drawRect(skia.Rect(0, 0, W, 720), p)
caption(cv, "Тоюңузга канча конок келет?", 540, 250, 9, 0, size=112, maxw=980)
pill(cv, "Sakinah.day", 540, 1800, 9, 0, size=56)
s.makeImageSnapshot().save(out, skia.kPNG)
print(out)
