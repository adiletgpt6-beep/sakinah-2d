"""V2: дизайн персонажей. Различия — в объёмах, линиях век и щёк, носе, рте, бровях, возрасте, а не в цвете одежды."""
from v2.face import Look

AIDANA = Look(
    "aidana", skin="#E9B898", skin_sh="#C98B72", skin_hi="#F7D7BF", blush="#E58C82", lip="#C2605E", lip_tone=0.6,
    hair="#221B2C", hair_sh="#120E18", hair_hi="#4D4462", iris="#3A2316", brow="#2B2129",
    skull=0.98, cheek=1.02, jaw=0.90, chin=0.86, lower=0.96, cheekfull=0.4,
    eye_w=1.08, eye_h=1.05, eye_tilt=0.10, fold="low", lash=1.0, eye_gap=1.0,
    nose_len=0.92, nose_w=0.92, bridge=0.25, mouth_w=0.98, lip_up=1.0, lip_lo=1.15,
    brow_w=1.05, brow_arch=0.55, ear=0.95, hair_style="bun", earring=True)

AZAMAT = Look(
    "azamat", skin="#D9A37F", skin_sh="#B17A5E", skin_hi="#EBC3A3", blush="#C97A68", lip="#A9645C", lip_tone=0.28,
    hair="#1C1824", hair_sh="#0D0B12", hair_hi="#433B52", iris="#2E1E14", brow="#1E1820",
    skull=1.02, cheek=1.05, jaw=1.10, chin=1.12, lower=1.04, cheekfull=0.1,
    eye_w=0.96, eye_h=0.82, eye_tilt=0.03, fold="mono", lash=0.0, eye_gap=1.02,
    nose_len=1.05, nose_w=1.12, bridge=0.7, mouth_w=1.06, lip_up=0.8, lip_lo=0.95,
    brow_w=1.35, brow_arch=0.25, brow_y=0.004, ear=1.05, hair_style="short", stubble=0.8, line=1.08, blush_a=0.35)

AIGUL = Look(
    "aigul", skin="#E3AE8C", skin_sh="#BF8468", skin_hi="#F2CDB2", blush="#DB8A7A", lip="#B66462", lip_tone=0.45,
    hair="#4A4552", hair_sh="#2A2630", hair_hi="#8A8494", iris="#3B2618", brow="#4A3F44",
    skull=1.0, cheek=1.08, jaw=1.04, chin=0.98, lower=1.0, cheekfull=1.0,
    eye_w=0.94, eye_h=0.85, eye_tilt=-0.02, fold="hood", lash=0.25, eye_gap=1.0,
    nose_len=1.0, nose_w=1.08, bridge=0.35, mouth_w=1.02, lip_up=0.85, lip_lo=1.0,
    brow_w=0.85, brow_arch=0.6, ear=1.05, hair_style="aigul", glasses=True, age=0.85)

HUSBAND = Look(
    "husband", skin="#C99472", skin_sh="#A26E55", skin_hi="#DDB394", blush="#B9735F", lip="#9C5E55", lip_tone=0.2,
    hair="#9C98A2", hair_sh="#6C6872", hair_hi="#D2CED6", iris="#2E1E14", brow="#6E6870",
    skull=1.04, cheek=1.06, jaw=1.14, chin=1.06, lower=1.06, cheekfull=0.3,
    eye_w=0.88, eye_h=0.76, eye_tilt=-0.03, fold="hood", eye_gap=1.0,
    nose_len=1.08, nose_w=1.18, bridge=0.8, mouth_w=1.04, lip_up=0.7, lip_lo=0.85,
    brow_w=1.25, brow_arch=0.2, ear=1.12, hair_style="grey", moustache=True, age=0.9, line=1.08, blush_a=0.35)

DAUGHTER = Look(
    "daughter", skin="#EDBE9F", skin_sh="#CC9277", skin_hi="#F8DCC6", blush="#EC8E86", lip="#CC6A6A", lip_tone=0.62,
    hair="#2B2130", hair_sh="#150F18", hair_hi="#5A4A64", iris="#2F1D12", brow="#2E2229",
    skull=0.96, cheek=1.0, jaw=0.94, chin=0.84, lower=0.92, cheekfull=0.8,
    eye_w=1.12, eye_h=1.15, eye_tilt=0.04, fold="double", lash=0.8, eye_gap=0.98,
    nose_len=0.86, nose_w=0.9, bridge=0.15, mouth_w=0.92, lip_up=1.05, lip_lo=1.2,
    brow_w=0.95, brow_arch=0.4, ear=0.95, hair_style="long")

GUEST = Look(
    "guest", skin="#E1A988", skin_sh="#BC8166", skin_hi="#F1CBB0", blush="#DD8676", lip="#B85C68", lip_tone=0.7,
    hair="#7E9C8C", hair_sh="#5B7668", hair_hi="#B5CCBF", iris="#3A2214", brow="#2B1F25",
    skull=1.0, cheek=0.98, jaw=0.98, chin=0.95, lower=1.02, cheekfull=0.2,
    eye_w=1.02, eye_h=0.95, eye_tilt=0.14, fold="low", lash=1.0,
    nose_len=1.02, nose_w=0.95, bridge=0.55, mouth_w=1.05, lip_up=1.05, lip_lo=1.1,
    brow_w=1.0, brow_arch=0.75, ear=0.95, hair_style="scarf")

ALL = {k.name: k for k in (AIDANA, AZAMAT, AIGUL, HUSBAND, DAUGHTER, GUEST)}
