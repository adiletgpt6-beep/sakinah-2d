"""ElevenLabs-озвучка с кэшем.
  python3 scripts/voice.py --plan              — смета (символы), без вызовов API
  python3 scripts/voice.py --generate [ID...]  — платная генерация ТОЛЬКО отсутствующих в кэше (или явно указанных) реплик
  python3 scripts/voice.py --check             — обратное распознавание (Scribe) для проверки текста
Кэш: assets/voice/<id>.wav + .json (выравнивание символов, ключ кэша). Ключ = sha1(текст, модель, голос, параметры)."""
import json, os, sys, hashlib, base64, urllib.request, wave, uuid
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V2 = os.environ.get("VSET", "v2") == "v2"   # VSET=v1 — реплики первой версии
cast = json.load(open(f"{ROOT}/src/timeline/cast.json"))
lines = json.load(open(f"{ROOT}/src/timeline/{'lines_v2.json' if V2 else 'lines.json'}"))
VD = f"{ROOT}/assets/{'voice_v2' if V2 else 'voice'}"; os.makedirs(VD, exist_ok=True)
def key(l):
    v = cast["voices"][l["spk"]]
    return hashlib.sha1(json.dumps([l.get("tts", l["text"]), cast["model_id"], v["voice_id"], v["settings"]], ensure_ascii=False).encode()).hexdigest()[:16]
def cached(l):
    p = f"{VD}/{l['id']}.json"
    return os.path.exists(p) and json.load(open(p)).get("key") == key(l) and os.path.exists(f"{VD}/{l['id']}.wav")
def gen(l):
    v = cast["voices"][l["spk"]]
    body = json.dumps({"text": l.get("tts", l["text"]), "model_id": cast["model_id"], "language_code": "ky", "voice_settings": v["settings"]}).encode()
    req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{v['voice_id']}/with-timestamps?output_format=pcm_48000",
        data=body, headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"})
    r = urllib.request.urlopen(req, timeout=180); d = json.load(r)
    pcm = base64.b64decode(d["audio_base64"])
    with wave.open(f"{VD}/{l['id']}.wav", "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes(pcm)
    meta = {"id": l["id"], "spk": l["spk"], "text": l["text"], "tts": l.get("tts", l["text"]), "key": key(l), "model_id": cast["model_id"],
            "voice_id": v["voice_id"], "settings": v["settings"], "cost": r.headers.get("character-cost"), "request_id": r.headers.get("request-id"),
            "duration": len(pcm) / 2 / 48000, "alignment": d.get("normalized_alignment") or d.get("alignment")}
    json.dump(meta, open(f"{VD}/{l['id']}.json", "w"), ensure_ascii=False, indent=1)
    return meta
def stt(path):
    b = uuid.uuid4().hex; data = open(path, "rb").read(); parts = []
    for k, v in (("model_id", "scribe_v1"), ("language_code", "ky")):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="a.wav"\r\nContent-Type: audio/wav\r\n\r\n'.encode() + data + b"\r\n" + f"--{b}--\r\n".encode())
    req = urllib.request.Request("https://api.elevenlabs.io/v1/speech-to-text", data=b"".join(parts),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": f"multipart/form-data; boundary={b}"})
    return json.load(urllib.request.urlopen(req, timeout=180)).get("text")
if __name__ == "__main__":
    a = sys.argv[1:]
    if "--plan" in a:
        todo = [l for l in lines if not cached(l)]
        print("всего символов:", sum(len(l.get("tts", l["text"])) for l in lines), "| к генерации:", len(todo), "реплик,", sum(len(l.get("tts", l["text"])) for l in todo), "символов")
    elif "--generate" in a:
        ids = [x for x in a if x.startswith("L")]
        for l in lines:
            if (ids and l["id"] in ids) or (not ids and not cached(l)):
                m = gen(l); print(l["id"], l["spk"], f"{m['duration']:.2f}s", "cost", m["cost"])
    elif "--check" in a:
        ids = [x for x in a if x.startswith("L")]
        for l in lines:
            if ids and l["id"] not in ids: continue
            t = stt(f"{VD}/{l['id']}.wav"); print(l["id"], "OK " if t.strip().strip('.!?…"«»').lower() == l["text"].strip('.!?…"«»').lower() else "?? ", l["text"], "=>", t)
