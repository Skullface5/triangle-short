"""Build voice.wav + words.json for the Angers short.

Each of the 15 narration lines is time-fitted to its shot window so the tuned
camera / collapse / swing beats stay exactly where the storyboard put them.
"""
import json
import os
import re
import subprocess
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
VOICE = HERE
MODEL = os.environ.get("PIPER_MODEL", os.path.join(HERE, "en_US-lessac-medium.onnx"))
PIPER = os.environ.get("PIPER_BIN", "piper")
FPS, TOTAL = 30, 2025
SR = 48000

SHOTS = [
    (0, 130), (130, 283), (283, 444), (444, 534), (534, 643),
    (643, 823), (823, 987), (987, 1134), (1134, 1212), (1212, 1303),
    (1303, 1411), (1411, 1620), (1620, 1735), (1735, 1863), (1863, TOTAL),
]

LINES = [
    "Five hundred soldiers destroyed a bridge by trying not to fall off it.",
    "It's eighteen fifty in Angers, France. The new suspension bridge over the River Maine is the town's pride.",
    "A battalion is crossing to a parade, ordered to break step and walk like an ordinary crowd.",
    "But a storm is blowing, and the long deck rolls like a ship.",
    "Every time it tilts, the men lean the other way to stay upright.",
    "And because they all lean together, their boots start landing together again, slower and heavier than before.",
    "The sway grows. The cables groan. Nobody wants to be the one who loses balance, so everyone keeps stepping.",
    "Then an anchor cable snaps under the riverbank. The deck tips, and hundreds slide into the water.",
    "Luckily, they had been told to break step.",
    "Unluckily, trying to stay upright put them right back in step.",
    "You see, every bridge has a rhythm it likes to sway at.",
    "Ever pushed a kid on a swing? Each nudge is tiny. But land every nudge at just the right moment, and up she goes.",
    "Five hundred men were pushing that bridge like a swing, one step at a time.",
    "Two hundred and twenty-six people died. Armies everywhere made break step on bridges a rule.",
    "Engineers built stiffer decks, too. Today the safest soldiers on a bridge are the ones who've forgotten how to march.",
]

TOKEN = re.compile(r"[A-Za-z0-9']+")


def read_mono(path):
    with wave.open(path, "rb") as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if sw == 2:
        x = np.frombuffer(raw, "<i2").astype(np.float64) / 32768.0
    else:
        b = np.frombuffer(raw, np.uint8).reshape(-1, 3).astype(np.int32)
        v = b[:, 0] | (b[:, 1] << 8) | (b[:, 2] << 16)
        x = np.where(v >= 1 << 23, v - (1 << 24), v).astype(np.float64) / (1 << 23)
    x = x.reshape(-1, ch).mean(axis=1)
    if sr != SR:
        x = np.interp(np.arange(int(len(x) * SR / sr) * sr / SR), np.arange(len(x)) / sr, x)
    return x


def main():
    os.makedirs(VOICE, exist_ok=True)
    out = np.zeros(int(TOTAL / FPS * SR), dtype=np.float64)
    words = []
    tmp = os.path.join(VOICE, "_line")

    for i, (line, (a, b)) in enumerate(zip(LINES, SHOTS), 1):
        text_file = tmp + ".txt"
        raw_wav = tmp + ".wav"
        fit_wav = tmp + "_fit.wav"
        with open(text_file, "w", encoding="utf-8") as fh:
            fh.write(line)
        subprocess.run([PIPER, "-m", MODEL, "-i", text_file, "-f", raw_wav], check=True,
                       stdout=subprocess.DEVNULL)
        x = read_mono(raw_wav)
        start = a / FPS + 0.06
        slot = (b - a) / FPS - 0.18
        raw = len(x) / SR
        length_scale = min(1.9, max(1.0, slot / raw))
        subprocess.run([PIPER, "-m", MODEL, "-i", text_file, "-f", raw_wav,
                        "--length-scale", f"{length_scale:.4f}"], check=True,
                       stdout=subprocess.DEVNULL)
        x = read_mono(raw_wav)
        tempo = min(1.12, max(0.88, (len(x) / SR) / slot))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw_wav,
                        "-af", f"atempo={tempo:.6f}", "-ar", str(SR), "-ac", "1", fit_wav], check=True)
        x = read_mono(fit_wav)
        if len(x) > int(slot * SR):
            x = x[: int(slot * SR)]
        s0 = int(start * SR)
        out[s0 : s0 + len(x)] += x * 0.92
        end = start + len(x) / SR

        tokens = TOKEN.findall(line)
        weights = np.array([max(1, len(t)) for t in tokens], dtype=float)
        bounds = start + np.concatenate([[0], np.cumsum(weights / weights.sum())]) * (end - start)
        for t, s, e in zip(tokens, bounds[:-1], bounds[1:]):
            words.append({"w": t, "s": round(float(s), 4), "e": round(float(e), 4)})
        print(f"{i:2d}  {a:4d}-{b:4d}  raw {raw:5.2f}s  slot {slot:5.2f}s  len {length_scale:.2f}  tempo {tempo:.3f}  {len(tokens):2d} words")

    peak = np.max(np.abs(out))
    if peak > 0:
        out *= 0.97 / peak
    stereo = np.stack([out, out], axis=1)
    q = np.clip(np.round(stereo * 32767), -32768, 32767).astype("<i2")
    with wave.open(os.path.join(VOICE, "voice.wav"), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(q.tobytes())
    with open(os.path.join(VOICE, "words.json"), "w", encoding="utf-8") as fh:
        json.dump(words, fh, indent=1)
    print("words:", len(words), "duration:", len(out) / SR)


if __name__ == "__main__":
    main()
