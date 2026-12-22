import json, numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
from scenes import SCENES
k = Kokoro("tts/kokoro-v1.0.onnx", "tts/voices-v1.0.bin")
SR = 24000
GAP = 0.32
meta = {}
for name, src, sents in SCENES:
    parts, caps, t = [], [], 0.45
    parts.append(np.zeros(int(0.45 * SR), dtype=np.float32))
    for sent in sents:
        a, sr = k.create(sent, voice="am_michael", speed=1.02, lang="en-us")
        assert sr == SR
        a = a.astype(np.float32)
        caps.append({"text": sent, "start": round(t, 3), "end": round(t + len(a) / SR, 3)})
        parts += [a, np.zeros(int(GAP * SR), dtype=np.float32)]
        t += len(a) / SR + GAP
    parts.append(np.zeros(int(0.5 * SR), dtype=np.float32))
    audio = np.concatenate(parts)
    sf.write(f"aud_{name}.wav", audio, SR)
    meta[name] = {"src": src, "dur": round(len(audio) / SR, 3), "caps": caps}
    print(name, round(len(audio) / SR, 1))
json.dump(meta, open("meta.json", "w"), indent=1)
print("total", round(sum(m["dur"] for m in meta.values()), 1))
