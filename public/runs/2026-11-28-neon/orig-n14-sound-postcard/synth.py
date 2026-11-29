#!/usr/bin/env python3
"""Deterministic 8-second 22050Hz 16-bit mono WAV synthesizer (stdlib only)."""
import math
import os
import random
import struct
import wave

SR = 22050
DURATION = 8
N_FRAMES = SR * DURATION
SEED = 42
MAX_AMP = 22000  # <= 0.8 * 32767 (26213.6)


def env_fade(t_local, seg_dur, fade=0.015):
    if t_local < 0 or t_local > seg_dur:
        return 0.0
    g = 1.0
    if t_local < fade:
        g = min(g, t_local / fade)
    if seg_dur - t_local < fade:
        g = min(g, (seg_dur - t_local) / fade)
    return max(0.0, g)


def synthesize():
    rng = random.Random(SEED)
    samples = [0] * N_FRAMES

    # 1. Bell: 0.5 - 1.3s (two gentle chimes: 0.5-0.9s and 0.9-1.3s)
    for start, freq in [(0.5, 880.0), (0.9, 659.25)]:
        i0 = int(round(start * SR))
        i1 = int(round((start + 0.4) * SR))
        for i in range(i0, i1):
            tl = (i - i0) / SR
            e = env_fade(tl, 0.4, 0.015) * math.exp(-tl * 6.5)
            v = math.sin(2 * math.pi * freq * tl) * 0.75 + math.sin(2 * math.pi * freq * 2.0 * tl) * 0.25
            samples[i] = int(round(MAX_AMP * 0.85 * e * v))

    # 2. Steps: 2.0, 2.5, 3.0, 3.5s, each 0.2s
    for idx, start in enumerate([2.0, 2.5, 3.0, 3.5]):
        i0 = int(round(start * SR))
        i1 = int(round((start + 0.2) * SR))
        base_f = 125.0 + (idx % 2) * 14.0
        for i in range(i0, i1):
            tl = (i - i0) / SR
            e = env_fade(tl, 0.2, 0.012) * math.exp(-tl * 16.0)
            thud = math.sin(2 * math.pi * base_f * tl) * 0.65
            grit = (rng.random() * 2.0 - 1.0) * 0.35
            samples[i] = int(round(MAX_AMP * 0.78 * e * (thud + grit)))

    # 3. Paper rustle: 5.0 - 7.0s
    i0 = int(round(5.0 * SR))
    i1 = int(round(7.0 * SR))
    prev = 0.0
    for i in range(i0, i1):
        tl = (i - i0) / SR
        e = env_fade(tl, 2.0, 0.04) * (0.55 + 0.45 * math.sin(2 * math.pi * 2.5 * tl) ** 2)
        white = rng.random() * 2.0 - 1.0
        hp = (white - prev) * 0.5
        prev = white
        samples[i] = int(round(MAX_AMP * 0.55 * e * hp))

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "postcard.wav")
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(struct.pack(f"<{N_FRAMES}h", *samples))
    return out_path


if __name__ == "__main__":
    p = synthesize()
    print("Synthesized:", p)
