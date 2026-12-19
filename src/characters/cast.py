"""Дизайн героев (лист персонажей хранится в docs/character-sheet.png, генерируется scripts/sheet.py)."""
from characters.head import Design

AIDANA = Design(
    name="Айдана", skin="#EDBE9C", skin_sh="#CF937A", blush="#E8968A", lip="#B9606C", lip_dk="#5E2436",
    iris="#3A2214", hair="#2A2134", hair_hl="#544A6E", brow="#231A24",
    face_w=0.94, jaw_w=0.88, chin=0.98, nose_len=0.92, nose_w=0.9, nose_tip=0.7, nose_bridge=0.6,
    eye_w=1.12, eye_h=1.05, eye_tilt=0.9, eye_gap=1.0, lash=1.25, brow_thick=0.95, brow_arch=1.2,
    lips_full=1.1, mouth_w=0.95, hair_style="bun", strand=True, earring="gold", seed=21,
)
AZAMAT = Design(
    name="Азамат", skin="#DDA684", skin_sh="#B87C63", blush="#D98A76", lip="#A35A5E", lip_dk="#4E2230",
    iris="#2A1A12", hair="#241E2E", hair_hl="#4A4260", brow="#1A1419",
    face_w=1.03, jaw_w=1.12, chin=1.04, nose_len=1.08, nose_w=1.12, nose_tip=1.0, nose_bridge=1.4,
    eye_w=0.98, eye_h=0.82, eye_tilt=0.3, eye_gap=1.02, lash=0.85, brow_thick=1.45, brow_arch=0.6,
    lips_full=0.85, mouth_w=1.05, hair_style="short", stubble=0.7, seed=33,
)
AIGUL = Design(
    name="Айгүл эже", skin="#E3AE8C", skin_sh="#C08068", blush="#E28E86", lip="#A9545F", lip_dk="#561F33",
    iris="#3A2416", hair="#5E5868", hair_hl="#A9A3B3", brow="#2A2028",
    face_w=1.06, jaw_w=1.04, chin=0.94, nose_len=0.98, nose_w=1.15, nose_tip=1.35, nose_bridge=0.6,
    eye_w=0.98, eye_h=0.92, eye_tilt=0.2, eye_gap=1.0, lash=0.9, brow_thick=1.05, brow_arch=1.0,
    lips_full=1.0, mouth_w=1.02, hair_style="grey_bun", earring="gold", age_lines=1.0,
    glasses={"color": "#6E2A4C"}, seed=47,
)
HUSBAND = Design(
    name="Жолдошу", skin="#D9A07E", skin_sh="#B47A60", blush="#D08A76", lip="#9C5A5A", lip_dk="#4A2028",
    iris="#2A1A12", hair="#8C8790", hair_hl="#B9B4BC", brow="#5A5560",
    face_w=1.08, jaw_w=1.1, chin=1.0, nose_len=1.05, nose_w=1.2, nose_tip=1.2, nose_bridge=1.1,
    eye_w=0.92, eye_h=0.8, eye_tilt=0.1, eye_gap=1.02, lash=0.7, brow_thick=1.3, brow_arch=0.7,
    lips_full=0.85, mouth_w=1.05, hair_style="short", stubble=0.5, age_lines=1.0, seed=59,
)
DAUGHTER = Design(
    name="Кызы", skin="#EBB898", skin_sh="#CC8E74", blush="#E8968A", lip="#C0646E", lip_dk="#5E2436",
    iris="#3A2214", hair="#231C26", hair_hl="#4A4060", brow="#231A24",
    face_w=0.92, jaw_w=0.86, chin=0.95, nose_len=0.88, nose_w=0.88, nose_tip=0.8, nose_bridge=0.6,
    eye_w=1.15, eye_h=1.1, eye_tilt=0.6, eye_gap=1.0, lash=1.2, brow_thick=0.9, brow_arch=1.1,
    lips_full=1.05, mouth_w=0.92, hair_style="low_bun", seed=71,
)
