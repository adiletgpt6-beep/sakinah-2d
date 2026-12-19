"""Субтитры .srt из монтажного листа (CUES + длительности озвучки)."""
import sys, pathlib, soundfile as sf
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from timeline.edit import CUES, SUBS

def ts(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"

def split(text, n=2):
    words = text.split(); best = None
    for i in range(1, len(words)):
        a, b = " ".join(words[:i]), " ".join(words[i:])
        sc = max(len(a), len(b))
        if best is None or sc < best[0]: best = (sc, a, b)
    return best[1:] if best else (text,)

ids = sorted(CUES, key=CUES.get)
out = []
for k, lid in enumerate(ids):
    st = CUES[lid]; dur = sf.info(ROOT / f"assets/voice/{lid}.wav").duration
    nxt = CUES[ids[k + 1]] if k + 1 < len(ids) else 1e9
    en = min(st + dur + 0.25, nxt - 0.05)
    text = SUBS[lid]
    if len(text) > 42:
        parts = [p.strip() for p in text.replace("? ", "?|").replace(". ", ".|").split("|")]
        if len(parts) == 1: parts = list(split(text))
        L = sum(len(p) for p in parts); t0 = st
        for p in parts:
            t1 = t0 + (en - st) * len(p) / L
            out.append((t0, t1, p if len(p) <= 42 else "\n".join(split(p)))); t0 = t1
    else:
        out.append((st, en, text))
path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "out/Sakinah-Day-Toy-KG.srt")
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text("".join(f"{i}\n{ts(a)} --> {ts(b)}\n{t}\n\n" for i, (a, b, t) in enumerate(out, 1)), encoding="utf-8")
print(path, len(out), "cues")
