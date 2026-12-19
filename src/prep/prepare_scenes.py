"""Подготовка иллюстраций для 2.5D-монтажа.

1. Апскейл x2: Real-ESRGAN (realesrgan-ncnn-vulkan, модель realesrgan-x4plus-anime, x4)
   -> Lanczos до x2 + 25% Lanczos-апскейла оригинала (возвращает живописную фактуру) + лёгкий sharpen.
   Без x4-файла скрипт падает обратно на Lanczos + sharpen.
2. Персонаж отделяется rembg (isnet-anime) -> fg.webp с альфой.
3. Фон под персонажем дорисовывается cv2.inpaint и размывается -> bg.jpg.
4. Для 08 ищется белый экран телефона (порог + 4 угла через прямые по сторонам) -> phone.json.

python3 src/prep/prepare_scenes.py --x4dir build/x4 --out src/video/public/scenes
"""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "assets" / "scenes"
# сцена -> делаем ли параллакс-слой
PLAN = {
    "01-aidana-panic": True,
    "02-azamat-nervous-call": True,
    "03-chaotic-guest-list": False,  # rembg тут не находит объект: вместо параллакса — слой листков для «дрожи»
    "05-apa-doorway": True,
    "07-aidana-bright-idea": True,
    "08-showing-phone": False,       # только наезд: экран с записью должен стоять ровно
}


def upscale(name, x4dir):
    src = Image.open(SCENES / f"{name}.png").convert("RGB")
    W, H = src.width * 2, src.height * 2
    lan = src.resize((W, H), Image.LANCZOS)
    x4 = Path(x4dir) / f"{name}_x4.png" if x4dir else None
    if x4 and x4.exists():
        esr = Image.open(x4).convert("RGB").resize((W, H), Image.LANCZOS)
        out = Image.blend(esr, lan, 0.25)
        how = "realesrgan-x4plus-anime"
    else:
        out = lan
        how = "lanczos"
    out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=55, threshold=2))
    return out, how


# модель rembg по сценам: isnet-anime лучше на крупных планах, isnet-general-use берёт маму целиком (с юбкой)
MODEL = {"05-apa-doorway": "isnet-general-use"}
_SESSIONS = {}


def cutout(name, img):
    from rembg import new_session, remove
    model = MODEL.get(name, "isnet-anime")
    if model not in _SESSIONS:
        _SESSIONS[model] = new_session(model)
    small = Image.open(SCENES / f"{name}.png").convert("RGB")
    m = np.array(remove(small, session=_SESSIONS[model], only_mask=True)).astype(np.float32) / 255
    # без полупрозрачных «призраков»: жёсткая альфа с мягким краем
    m = np.clip((m - 0.25) / 0.35, 0, 1)
    m = m * m * (3 - 2 * m)
    # чистим мелкий мусор, оставляем крупные компоненты
    hard = (m > 0.3).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    # один персонаж на сцену: оставляем крупнейший компонент маски
    big = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    keep = (lab == big).astype(np.uint8)
    m = m * cv2.dilate(keep, np.ones((9, 9), np.uint8))
    m = cv2.resize(m, img.size, interpolation=cv2.INTER_CUBIC)
    m = cv2.GaussianBlur(np.clip(m, 0, 1), (0, 0), 1.2)
    return np.clip(m, 0, 1)


def fill_background(img, m):
    """Дорисовка фона под персонажем: inpaint на уменьшенной копии + размытие зоны."""
    a = np.array(img)
    W, H = img.size
    s = 0.25
    small = cv2.resize(a, (int(W * s), int(H * s)), interpolation=cv2.INTER_AREA)
    hole = (cv2.resize(m, small.shape[1::-1]) > 0.02).astype(np.uint8)
    hole = cv2.dilate(hole, np.ones((7, 7), np.uint8), iterations=2)
    filled = cv2.inpaint(small, hole * 255, 9, cv2.INPAINT_TELEA)
    filled = cv2.GaussianBlur(filled, (0, 0), 6)
    filled = cv2.resize(filled, (W, H), interpolation=cv2.INTER_CUBIC)
    zone = cv2.resize(hole.astype(np.float32), (W, H))
    zone = cv2.GaussianBlur(zone, (0, 0), 14)[..., None]
    out = a * (1 - zone) + filled * zone
    return Image.fromarray(out.astype(np.uint8))


def paper_mask(img):
    """Светлые листки (почти белые, малонасыщенные) — для лёгкой «дрожи» поверх фона."""
    hsv = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2HSV)
    m = ((hsv[..., 2] > 222) & (hsv[..., 1] < 118)).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    keep = np.zeros_like(m)
    for i in range(1, n):
        if stats[i, cv2.CC_STAT_AREA] > 4000:
            keep[lab == i] = 1
    keep = cv2.dilate(keep, np.ones((7, 7), np.uint8))
    return np.clip(cv2.GaussianBlur(keep.astype(np.float32), (0, 0), 3), 0, 1)


def find_screen(img):
    """Белый экран телефона: порог по белому -> крупнейший контур -> прямые по 4 сторонам -> углы."""
    a = np.array(img)
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    white = ((hsv[..., 2] > 232) & (hsv[..., 1] < 22)).astype(np.uint8)
    white = cv2.morphologyEx(white, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    cnts, _ = cv2.findContours(white, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cnts, key=cv2.contourArea)
    pts = c[:, 0, :].astype(np.float32)
    # грубые углы: экстремумы x+y и x-y
    sm, df = pts.sum(1), pts[:, 0] - pts[:, 1]
    tl, br = pts[np.argmin(sm)], pts[np.argmax(sm)]
    tr, bl = pts[np.argmax(df)], pts[np.argmin(df)]
    quad = np.array([tl, tr, br, bl])
    # уточнение: по каждой стороне берём точки контура у средней части стороны (без скруглений) и фитим прямую
    lines = []
    for i in range(4):
        p, q = quad[i], quad[(i + 1) % 4]
        d = q - p
        L = np.linalg.norm(d)
        u = d / L
        nrm = np.array([-u[1], u[0]])
        rel = pts - p
        t = rel @ u / L
        dist = np.abs(rel @ nrm)
        sel = pts[(t > 0.15) & (t < 0.85) & (dist < 0.06 * L + 6)]
        vx, vy, x0, y0 = cv2.fitLine(sel, cv2.DIST_HUBER, 0, 0.01, 0.01).ravel()
        lines.append((np.array([x0, y0]), np.array([vx, vy])))

    def inter(l1, l2):
        (p1, d1), (p2, d2) = l1, l2
        A = np.array([d1, -d2]).T
        t = np.linalg.solve(A, p2 - p1)
        return p1 + t[0] * d1

    corners = [inter(lines[3], lines[0]), inter(lines[0], lines[1]), inter(lines[1], lines[2]), inter(lines[2], lines[3])]
    corners = np.array(corners)
    # радиус скругления: насколько контур «срезает» угол
    rad = float(np.mean([np.min(np.linalg.norm(pts - k, axis=1)) for k in corners])) / (np.sqrt(2) - 1)
    return corners, rad, white


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--x4dir", default="build/x4")
    ap.add_argument("--out", default=str(ROOT / "src/video/public/scenes"))
    ap.add_argument("--qa", default="build/prep-qa")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    qa = Path(a.qa); qa.mkdir(parents=True, exist_ok=True)
    meta_path = out / "meta.json"
    meta = json.loads(meta_path.read_text()) if meta_path.exists() else {}
    for name, para in PLAN.items():
        if a.only and name not in a.only:
            continue
        img, how = upscale(name, a.x4dir)
        key = name[:2]
        info = {"upscale": how, "w": img.width, "h": img.height, "parallax": para}
        if para:
            m = cutout(name, img)
            rgba = np.dstack([np.array(img), (m * 255).astype(np.uint8)])
            Image.fromarray(rgba, "RGBA").save(out / f"{key}-fg.webp", quality=94, method=6)
            bg = fill_background(img, m)
            bg.save(out / f"{key}-bg.jpg", quality=94)
            ys, xs = np.nonzero(m > 0.3)
            if xs.size == 0:
                raise SystemExit(f"{name}: пустая маска — переведите сцену в PLAN как False (без параллакса)")
            info["fgBox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
            # QA: фон с дорисовкой, где был персонаж
            bg.resize((img.width // 4, img.height // 4)).save(qa / f"{key}-bg-check.jpg", quality=85)
        else:
            img.save(out / f"{key}-bg.jpg", quality=95)
            if key == "03":
                pm = paper_mask(img)
                rgba = np.dstack([np.array(img), (pm * 255).astype(np.uint8)])
                Image.fromarray(rgba, "RGBA").save(out / f"{key}-fg.webp", quality=94, method=6)
                info["papers"] = True
        if key == "08":
            corners, rad, white = find_screen(img)
            info["screen"] = {"corners": corners.round(2).tolist(), "radius": round(float(rad), 1)}
            dbg = np.array(img).copy()
            cv2.polylines(dbg, [corners.astype(np.int32)], True, (255, 0, 0), 4)
            Image.fromarray(dbg).resize((img.width // 3, img.height // 3)).save(qa / "08-screen-detect.jpg", quality=85)
        meta[key] = info
        print(name, info)
    meta_path.write_text(json.dumps(meta, indent=1))


if __name__ == "__main__":
    main()
