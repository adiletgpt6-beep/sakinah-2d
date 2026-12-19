import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import skia
from engine.ink import C, paper_overlay
from characters.head import Head, Face
from characters.cast import AIDANA
from characters.body import torso, arm, hand, POSES
from props.props import phone, rect_quad, call_screen, notebook, piala, teapot, boorsok_plate, pendant_lamp, pencil, chair_back
s = skia.Surface(1080, 1920); cv = s.getCanvas(); cv.clear(C("#213D78"))
h = Head(AIDANA)
body, ls, rs = torso(cv, 540, 820, 520, 520, "#8FB39A", yaw=0.1, collar="#9FC3AA", shade_c="#6F937A", neck=(540, 700))
h.draw(cv, 540, 520, 420, Face(yaw=0.2, smile=0.3), t=0.2)
el, wr = arm(cv, rs, (700, 1000), 230, 210, 120, 92, "#8FB39A", "#EDBE9C", bend=1, rolled=0.55, cuff="#9FC3AA")
phone(cv, rect_quad(760, 900, 170, 350, -12), "aidana", call_screen("Айгүл эже"))
hand(cv, wr, -60, 170, "grip", side=1)
for i, p in enumerate(POSES):
    hand(cv, (80 + (i % 4) * 250, 1300 + (i // 4) * 260), -90, 170, p, side=1 if i%2 else -1)
notebook(cv, [(60,1650),(380,1630),(400,1900),(70,1910)], lines=[("2?",0.3,0.2,"#213D78",90,1)])
piala(cv, 520, 1720, 70, steam_t=0.4); teapot(cv, 720, 1760, 80); boorsok_plate(cv, 930, 1780, 110)
pendant_lamp(cv, 900, 0, 120, 110); pencil(cv, (300, 1600), -30)
paper_overlay(cv, amount=0.12)
s.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
