#!/usr/bin/env python3
"""Deterministic 8-second 22050Hz 16-bit mono WAV synthesizer — Hydrogen."""
import math, os, random, struct, wave

SR, N_FRAMES, SEED, MAX_AMP = 22050, 22050 * 8, 42, 21000

def fade(tl, dur, f=0.015):
    if tl < 0 or tl > dur: return 0.0
    return max(0.0, min(1.0, tl / f if tl < f else 1.0, (dur - tl) / f if dur - tl < f else 1.0))

def run():
    rng = random.Random(SEED)
    s = [0] * N_FRAMES
    for st, fq in [(0.5, 784.0), (0.9, 587.33)]:
        i0, i1 = int(st * SR), int((st + 0.4) * SR)
        for i in range(i0, i1):
            tl = (i - i0) / SR
            s[i] = int(MAX_AMP * 0.85 * fade(tl, 0.4) * math.exp(-tl * 6.0) * math.sin(2 * math.pi * fq * tl))
    for st in [2.0, 2.5, 3.0, 3.5]:
        i0, i1 = int(st * SR), int((st + 0.2) * SR)
        for i in range(i0, i1):
            tl = (i - i0) / SR
            s[i] = int(MAX_AMP * 0.75 * fade(tl, 0.2, 0.012) * math.exp(-tl * 15.0) * (0.65 * math.sin(2 * math.pi * 115 * tl) + 0.35 * (rng.random() * 2 - 1)))
    i0, i1 = int(5.0 * SR), int(7.0 * SR)
    prev = 0.0
    for i in range(i0, i1):
        tl = (i - i0) / SR
        w = rng.random() * 2 - 1
        hp = (w - prev) * 0.5; prev = w
        s[i] = int(MAX_AMP * 0.5 * fade(tl, 2.0, 0.04) * hp)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "postcard.wav")
    with wave.open(out, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(struct.pack(f"<{N_FRAMES}h", *s))

if __name__ == "__main__":
    run()
