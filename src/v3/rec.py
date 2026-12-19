"""V3: кадры настоящих мобильных записей (390×844 CSS, DPR 2 → 780×1688), 24 fps после пересэмплирования."""
from __future__ import annotations

import json
import os
from functools import lru_cache

import skia

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAP = os.path.join(ROOT, "build", "capture")
S1, PANEL, CATALOG = "s1v3", "panel", "catalog3"


@lru_cache(maxsize=4)
def marks(name):
    return {k: v for k, v in json.load(open(os.path.join(CAP, name, "marks24.json")))["marks"].items()}


@lru_cache(maxsize=4)
def count(name):
    return len([f for f in os.listdir(os.path.join(CAP, name, "f24")) if f.endswith(".jpg")])


@lru_cache(maxsize=48)
def frame(name, idx):
    idx = int(max(0, min(idx, count(name) - 1)))
    p = os.path.join(CAP, name, "f24", f"{idx:05d}.jpg")
    if not os.path.exists(p):
        raise FileNotFoundError(p)
    return skia.Image.open(p)


def content(name, idx):
    from v3.device import image_content
    return image_content(frame(name, idx))
