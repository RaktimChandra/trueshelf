"""Turn recordings + narration into one captioned 1920x1080 MP4."""
import glob, json, os, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

META = json.load(open("meta.json"))
ORDER = ["title", "problem", "pipeline", "shelf", "same", "rooms", "content", "sightseeing", "review", "ledger", "assume", "evidence", "proof", "close"]
RAWKEY = {"sightseeing": "ss"}
FONT = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 34)
os.makedirs("out", exist_ok=True)
os.makedirs("caps", exist_ok=True)


def caption_png(text, path):
    img = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=FONT) > 1500:
            lines.append(cur); cur = w
        else:
            cur = t
    lines.append(cur)
    lh = 46
    hgt = lh * len(lines) + 26
    wid = max(d.textlength(l, font=FONT) for l in lines) + 56
    x0, y0 = (1920 - wid) / 2, 1080 - 56 - hgt
    d.rounded_rectangle([x0, y0, x0 + wid, y0 + hgt], 14, fill=(19, 32, 42, 215))
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=FONT)
        d.text(((1920 - tw) / 2, y0 + 12 + i * lh), l, font=FONT, fill=(255, 255, 255, 255))
    img.save(path)


def marker_end(webm):
    cap = cv2.VideoCapture(webm)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    i, last = 0, None
    while True:
        ok, f = cap.read()
        if not ok:
            break
        b, g, r = f[f.shape[0] // 2, f.shape[1] // 2]
        if r > 220 and b > 220 and g < 60:
            last = i
        elif last is not None:
            break
        i += 1
    cap.release()
    assert last is not None, webm
    return (last + 1) / fps


def build(name):
    m = META[name]
    D = m["dur"]
    caps = []
    for k, c in enumerate(m["caps"]):
        p = f"caps/{name}_{k}.png"
        caption_png(c["text"], p)
        caps.append((p, c["start"], c["end"] + 0.25))
    src = m["src"]
    if src.startswith("slide:"):
        vin = ["-loop", "1", "-framerate", "30", "-t", f"{D}", "-i", src.split(":")[1]]
        base = "[0:v]scale=1920:1080,format=yuv420p[b0]"
    else:
        webm = glob.glob(f"raw_{RAWKEY.get(name, name)}/*.webm")[0]
        st = marker_end(webm) + 0.04
        vin = ["-ss", f"{st:.3f}", "-t", f"{D}", "-i", webm]
        base = "[0:v]fps=30,scale=1920:1080:flags=lanczos,format=yuv420p[b0]"
    inputs = vin + ["-i", f"aud_{name}.wav"]
    for p, _, _ in caps:
        inputs += ["-loop", "1", "-t", f"{D}", "-i", p]
    chain = [base]
    for k, (p, a, b) in enumerate(caps):
        chain.append(f"[b{k}][{k + 2}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[b{k + 1}]")
    fc = ";".join(chain)
    out = f"out/{name}.mp4"
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + inputs + ["-filter_complex", fc, "-map", f"[b{len(caps)}]", "-map", "1:a",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-r", "30", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-t", f"{D}", out]
    subprocess.run(cmd, check=True)
    print("built", out)


if __name__ == "__main__":
    names = sys.argv[1:] or ORDER
    for n in names:
        build(n)
    if not sys.argv[1:]:
        with open("out/list.txt", "w") as f:
            for n in ORDER:
                f.write(f"file '{n}.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "out/list.txt", "-c", "copy",
                        "-movflags", "+faststart", "TrueShelf_Round2_explainer.mp4"], check=True)
        print("final ready")
