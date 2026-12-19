import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import skia
from engine.ink import C, paper_overlay
from characters.head import Head, Face
from characters.cast import AIDANA, AZAMAT, AIGUL
s = skia.Surface(1080, 1920); cv = s.getCanvas(); cv.clear(C("#213D78"))
rows = [(AIDANA, [Face(yaw=0), Face(yaw=0.45, gaze=(0.6, 0), brow_l=0.6, smile=0.3), Face(yaw=0.9, mouth_open=0.6), Face(yaw=-1.35, blink=0.0)]),
        (AZAMAT, [Face(yaw=0), Face(yaw=-0.5, mouth_open=0.4, mouth_wide=0.5), Face(yaw=-0.9, brow_r=0.6, brow_l=0.6), Face(yaw=1.35)]),
        (AIGUL, [Face(yaw=0, smile=0.8, cheek=0.8), Face(yaw=0.5, mouth_open=0.5, mouth_wide=-0.6), Face(yaw=-0.8, smile=0.5), Face(yaw=1.3)])]
for r, (d, faces) in enumerate(rows):
    h = Head(d)
    for i, f in enumerate(faces):
        h.draw(cv, 140 + i * 265, 330 + r * 620, 330, f, t=0.3)
paper_overlay(cv, amount=0.12)
s.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
