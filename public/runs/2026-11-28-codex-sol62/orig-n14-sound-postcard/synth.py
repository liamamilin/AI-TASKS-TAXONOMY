from math import sin, tau, exp
from pathlib import Path
import random
import struct
import wave

RATE = 22050
N = RATE * 8
samples = [0.0] * N
rng = random.Random(42)


def sound(start, duration, voice, fade=0.018):
    offset = round(start * RATE)
    length = round(duration * RATE)
    for i in range(length):
        t = i / RATE
        envelope = min(1, t / fade, (length - 1 - i) / RATE / fade)
        samples[offset + i] += voice(t) * envelope


for start, pitch in [(0.5, 720), (0.82, 910)]:
    sound(start, 0.48, lambda t, f=pitch: exp(-6*t) * (
        .33*sin(tau*f*t) + .12*sin(tau*f*2.07*t) + .075*sin(tau*f*3.72*t)))

for index, start in enumerate((2, 2.5, 3, 3.5)):
    sound(start, .2, lambda t, i=index: exp(-17*t)*(
        .36*sin(tau*((73-i*4)*t-45*t*t)) + .16*rng.uniform(-1, 1)))

previous = 0.0


def paper(t):
    global previous
    noise = rng.uniform(-1, 1)
    difference = noise - previous
    previous = noise
    ripple = abs(sin(t*33 + sin(t*6)))**2
    tears = exp(-((t-.73)/.11)**2) + .55*exp(-((t-1.42)/.21)**2)
    return difference * (.023 + .055*ripple + .12*tears)


sound(5, 2, paper)
frames = [round(max(-.8, min(.8, sample))*32767) for sample in samples]
with wave.open(str(Path(__file__).with_name('postcard.wav')), 'wb') as output:
    output.setparams((1, 2, RATE, N, 'NONE', 'not compressed'))
    output.writeframes(struct.pack(f'<{N}h', *frames))
