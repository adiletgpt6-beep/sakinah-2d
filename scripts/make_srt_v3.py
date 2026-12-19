"""SRT V3 из единого файла времени (те же данные, что вшитые титры): python3 scripts/make_srt_v3.py out.srt"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from v3.typo import srt_entries  # noqa: E402


def ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


ev = srt_entries()
with open(sys.argv[1], "w", encoding="utf-8") as f:
    for i, (a, b, text) in enumerate(ev, 1):
        f.write(f"{i}\n{ts(a)} --> {ts(b)}\n{text}\n\n")
print(len(ev), "cues")
