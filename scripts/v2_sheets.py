"""Листы персонажей V2: тела в рост, сидящая эже, кисти. python3 scripts/v2_sheets.py docs/sheets"""
import math, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import skia
from engine.ink import font, draw_text
from v2.act import figure
from v2.face import Expr
from v2.cast import ALL
from v2.body import Hand, POSES
from v2 import hands2d as H2, world as Wd
from v2.sc_finale import lower
from v2.sc_aigul import seated_lower

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
F = font("SemiBold", 26)


def lab(cv, t, x, y, size=26):
    draw_text(cv, t, x, y, font("SemiBold", size), color="#3A3346", stroke_w=0, shadow=False)


# 1) тела в рост (уличная одежда), одна линия роста
W1, H1 = 2400, 1500
s = skia.Surface(W1, H1); cv = s.getCanvas(); cv.clear(0xFFE9E2D6)
cast = [("aidana", "aidana", "skirt", "#3D4A5C", "#2C3646", 200, "Айдана — невеста"),
        ("azamat", "azamat", "trousers", "#26314F", "#1A2238", 215, "Азамат — жених"),
        ("aigul", "aigul", "skirt", "#3A3046", "#2A2234", 200, "Айгүл эже"),
        ("husband", "husband", "trousers", "#2F3440", "#22262F", 205, "жолдошу"),
        ("daughter", "daughter", "skirt", "#D8A5AE", "#B98691", 185, "кызы"),
        ("guest", "guest", "trousers", "#3B3F48", "#2A2D34", 205, "жаңы конок")]
for i, (n, o, kind, c1, c2, sz, title) in enumerate(cast):
    x = 200 + i * 400; y = 400
    lower(cv, x, y, sz, kind, c1, c2, bottom=1420)
    figure(n, o).draw(cv, x, y, sz, ty=0.15, head_pose=dict(yaw=0.2, pitch=0.03), expr=Expr(smile=0.5, lower=0.3), t=0,
                      arms={"l": dict(target=(x - 110, y + 2.0 * sz), pose="relaxed", angle=1.6, hside=-1),
                            "r": dict(target=(x + 110, y + 2.0 * sz), pose="relaxed", angle=1.6)})
    lab(cv, title, x, 50)
s.makeImageSnapshot().save(os.path.join(out, "v2_bodies.png"), skia.kPNG)

# 2) сидящая эже: таз на кромке, колени, голени
s = skia.Surface(1200, 1500); cv = s.getCanvas(); cv.clear(0xFFE9E2D6)
Wd.sofa(cv, 250, 1100, 640)
x, sz = 560, 220; y = 1100 - 1.58 * sz
seated_lower(cv, x, y, sz, sofa_y=1100)
figure("aigul", "aigul").draw(cv, x, y, sz, ty=0.2, head_pose=dict(yaw=0.25, pitch=0.08), expr=Expr(smile=0.7, lower=0.4), t=0,
                              arms={"r": dict(target=(x + 130, y + 1.72 * sz), pose="phone", angle=-1.2),
                                    "l": dict(target=(x - 120, y + 1.75 * sz), pose="relaxed", angle=-0.6)}, bottom=1.65)
Wd.phone(cv, x + 150, y + 1.68 * sz, 72, ang=-0.9, persp=0.5, back=True)
lab(cv, "Айгүл эже отурат: жамбаш — диван кырында, тизелер алдыга, балтыр — полго", 600, 60)
s.makeImageSnapshot().save(os.path.join(out, "v2_aigul_seated.png"), skia.kPNG)

# 3) кисти: позы 3D-кисти + авторские кисти вида сверху
names = list(POSES)
cols = 7
W3, H3 = 2100, 1300
s = skia.Surface(W3, H3); cv = s.getCanvas(); cv.clear(0xFFE9E2D6)
fh = Hand(ALL["aidana"].skin, ALL["aidana"].skin_sh, female=True)
mh = Hand(ALL["azamat"].skin, ALL["azamat"].skin_sh)
for i, p in enumerate(names):
    cx, cy = 150 + (i % cols) * 300, 230 + (i // cols) * 330
    fh.draw(cv, cx - 70, cy, -0.4, 230, p, 1, lw=3)
    lab(cv, p, cx, cy - 150, 22)
sk, sh = ALL["aidana"].skin, ALL["aidana"].skin_sh
row = 1000
H2.flat(cv, 200, row, -1.57, 120, sk, sh)
lab(cv, "кол барак басат", 200, row - 240, 22)
H2.point(cv, 560, row + 60, -1.57, 120, sk, sh)
lab(cv, "көрсөтөт", 560, row - 240, 22)
H2.pencil_grip(cv, 950, row, -1.2, 120, sk, sh, pencil_fn=lambda c: Wd.pencil(c, 0, 0, 0, 260))
lab(cv, "карандаш", 950, row - 240, 22)
rect = (1350, 860, 1520, 1180)
H2.phone_fingers_back(cv, rect, sk, sh)
from v2.world import rr
from v2.draw import fillp, outline, INK
ph = rr(1350, 860, 170, 320, 22)
fillp(cv, ph, "#1E2230"); outline(cv, ph, 3, INK)
H2.phone_grip(cv, rect, sk, sh)
lab(cv, "телефон кармоо", 1435, row - 240, 22)
mh.draw(cv, 1800, row, math.pi, 260, "handle", -1, lw=3)
lab(cv, "чайнектин туткасы", 1800, row - 240, 22)
s.makeImageSnapshot().save(os.path.join(out, "v2_hands.png"), skia.kPNG)
print("ok")
