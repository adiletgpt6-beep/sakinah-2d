import sys, os, math; sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import skia
from engine.ink import C, paper_overlay
from characters.head import Face
from characters.rig import Person
from scenes.kitchen import back_picture, lamp_glow, table, TABLE_Y
from props.props import pendant_lamp, piala, teapot, boorsok_plate, notebook, rect_quad, call_screen
warm = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
s = skia.Surface(1080, 1920); cv = s.getCanvas()
cv.drawPicture(back_picture(int(warm*10)))
lamp_glow(cv, warm)
A, Z = Person("aidana"), Person("azamat")
sA, sZ = 300, 320
xA, yA = 300, 760
xZ, yZ = 790, 740
la, ra = A.anchors(xA, yA, sA); lz, rz = Z.anchors(xZ, yZ, sZ)
A.draw(cv, xA, yA, sA, Face(yaw=0.35, gaze=(0.5, 0), smile=0.2), t=0.3, yaw=0.15,
       arms={"l": dict(target=(250, 1330), angle=-20, pose="relaxed"),
             "r": dict(target=(480, 1060), angle=175, pose="cup", side=1)},
       phone_cfg=dict(hand="r", quad=rect_quad(445, 990, 95, 195, 12), back=True))
Z.draw(cv, xZ, yZ, sZ, Face(yaw=-0.3, gaze=(-0.4, 0), mouth_open=0.3), t=0.3, yaw=-0.12,
       arms={"l": dict(target=(590, 1070), angle=5, pose="cup", side=-1),
             "r": dict(target=(880, 1330), angle=200, pose="relaxed")},
       phone_cfg=dict(hand="l", quad=rect_quad(620, 1000, 100, 205, -10), back=True))
pendant_lamp(cv, 540, -10, 150, 120)
table(cv, warm)
notebook(cv, [(120,1420),(470,1400),(500,1700),(110,1720)], lines=[("Айгүл эже — 2?",0.25,0.18,"#213D78",44,1)])
teapot(cv, 600, 1380, 85); piala(cv, 790, 1450, 70, steam_t=0.3); piala(cv, 380, 1330, 60)
boorsok_plate(cv, 880, 1640, 140)
paper_overlay(cv, amount=0.12)
s.makeImageSnapshot().save(sys.argv[1], skia.kPNG)
