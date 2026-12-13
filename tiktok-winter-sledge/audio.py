#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Soundtrack for the vertical "Sledge" piece: a small, cheap, original music bed
(felt-pad + bells + vinyl crackle + wind whooshes on transitions) mixed under
the recorded voice-over.

Output: vo/mix.wav (48 kHz, stereo, 43.2 s)

Usage:  python3 audio.py
"""

import math
import os
import subprocess
import wave

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 43.2
N = int(SR * DUR)
t = np.arange(N) / SR

FFMPEG = "/tmp/ffx/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
if not os.path.exists(FFMPEG):
    import shutil
    FFMPEG = shutil.which("ffmpeg")

rng = np.random.default_rng(2003)


def note_hz(semitones_from_a4):
    return 440.0 * 2 ** (semitones_from_a4 / 12.0)


def env_ad(n, attack, decay, curve=3.0):
    a = int(attack * SR)
    d = max(1, n - a)
    at = np.linspace(0, 1, max(1, a)) ** 0.6
    dc = np.exp(-curve * np.linspace(0, 1, d))
    return np.concatenate([at, dc])[:n]


def bell(freq, dur, amp=0.2, detune=0.0, bright=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for k, (harm, g) in enumerate([(1, 1.0), (2.01, 0.42 * bright), (3.0, 0.22 * bright),
                                   (4.98, 0.12 * bright), (7.1, 0.05 * bright)]):
        ph = 2 * np.pi * freq * harm * (1 + detune) * tt
        sig += g * np.sin(ph) * np.exp(-tt * (2.6 + 2.1 * k))
    return sig * env_ad(n, 0.004, dur) * amp


def pad(freqs, dur, amp=0.12):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for det in (-0.004, 0.0, 0.005):
            sig += np.sin(2 * np.pi * f * (1 + det) * tt + rng.uniform(0, 6.28)) / 3.0
    # slow chorusy amplitude movement
    lfo = 0.72 + 0.28 * np.sin(2 * np.pi * 0.09 * tt + 1.1)
    sig *= lfo
    e = np.ones(n)
    a = int(1.2 * SR)
    e[:a] = np.linspace(0, 1, a) ** 1.6
    r = int(1.4 * SR)
    e[-r:] = np.linspace(1, 0, r) ** 1.3
    return sig * e * amp


def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


# --------------------------------------------------------------- harmony ---
# 4 chords, 4 bars per chord, 72 bpm -> 3.33 s per bar
BPM = 72.0
BEAT = 60.0 / BPM
BAR = BEAT * 4

# A minor 9 -> F maj7 -> C/G -> G  (classic wistful loop)
CHORDS = [
    ([-12, 0, 3, 7, 10], [-12, 0]),      # Am9  (A, C, E, G, B)
    ([-16, -4, 0, 3, 7], [-16, -4]),     # Fmaj7 (F, A, C, E)
    ([-21, -9, -5, -2, 2], [-21, -9]),   # C/G
    ([-14, -2, 2, 5, 9], [-14, -2]),     # G
]

pad_bus = np.zeros(N)
bell_bus = np.zeros(N)
bass_bus = np.zeros(N)

bar_i = 0
pos = 0.0
while pos < DUR + 1:
    ch = CHORDS[bar_i % len(CHORDS)]
    chord = ch[0]
    root = ch[1][0]
    p = pad([note_hz(s) for s in chord], BAR * 1.12, amp=0.085)
    place(pad_bus, p, pos)
    b = pad([note_hz(root)], BAR * 1.1, amp=0.10)
    place(bass_bus, b, pos)

    # arpeggio: 8th-note bells on chord tones, sparse at the start
    steps = [0, 2, 3, 1, 4, 3, 2, 1]
    for k in range(8):
        if bar_i < 2 and k % 2 == 1:
            continue
        f = note_hz(chord[steps[k] % len(chord)] + 12 * (1 if k % 3 else 2))
        place(bell_bus, bell(f, 1.9, amp=0.085, detune=rng.uniform(-0.002, 0.002)),
              pos + k * BEAT / 2, gain=0.9)
    pos += BAR
    bar_i += 1


def lowpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x)


def highpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR / 2), btype="high", output="sos")
    return signal.sosfilt(sos, x)


# ---------------------------------------------------------------- texture ---
# vinyl crackle + faint tape hiss
noise = rng.normal(0, 1, N)
hisss = lowpass(highpass(noise, 900), 5200) * 0.006
crack = np.zeros(N)
for _ in range(int(DUR * 26)):
    i = rng.integers(0, N - 400)
    ln = rng.integers(40, 360)
    crack[i:i + ln] += rng.normal(0, 1, ln) * np.exp(-np.linspace(0, 5, ln)) * rng.uniform(0.02, 0.07)
crack = highpass(crack, 700)

# ------------------------------------------------------------- whooshes ---
# a breath of wind right where the camera "falls" into the next framing
whoosh = np.zeros(N)


def add_whoosh(at, length=1.7, amp=0.16):
    n = int(length * SR)
    tt = np.arange(n) / SR
    nz = rng.normal(0, 1, n)
    sweep = lowpass(highpass(nz, 300), 3500)
    e = np.exp(-((tt - length * 0.45) ** 2) / (2 * (length * 0.22) ** 2))
    place(whoosh, sweep * e * amp, at - length * 0.35)


for st in (9.6, 17.2, 25.6, 35.4):
    add_whoosh(st, 1.9, 0.13)

# a soft low "thud" when she lands on the sledge (17.2 s)
land = np.zeros(N)
n = int(0.5 * SR)
tt = np.arange(n) / SR
place(land, np.sin(2 * np.pi * 58 * tt) * np.exp(-tt * 9) * 0.16, 17.2)

# ------------------------------------------------------------------ mix ----
music = pad_bus * 0.95 + bell_bus * 0.9 + bass_bus + hisss + crack + whoosh + land

# gentle overall shape: intro swell, lift in the middle, calm resolve at the end
shape = np.ones(N)
a = int(1.6 * SR)
shape[:a] = np.linspace(0.15, 1.0, a) ** 1.3
tail = int(2.6 * SR)
shape[-tail:] = np.linspace(1.0, 0.0, tail) ** 1.4
shape *= 1.0 + 0.10 * np.sin(np.linspace(0, math.pi, N))
music *= shape

# ------------------------------------------------------------- the voice ---
VO = [
    ("vo/vo1.mp3", 0.90),
    ("vo/vo2.mp3", 9.90),
    ("vo/vo3.mp3", 17.50),
    ("vo/vo4.mp3", 25.90),
    ("vo/vo5.mp3", 35.90),
]

voice = None
for rel, at in VO:
    path = os.path.join(HERE, rel)
    tmp = os.path.join(HERE, "vo", "_tmp.wav")
    subprocess.run([FFMPEG, "-y", "-loglevel", "error", "-i", path,
                    "-ac", "1", "-ar", str(SR), tmp], check=True)
    with wave.open(tmp) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if voice is None:
        voice = np.zeros(N, np.float32)
    i = int(at * SR)
    # tiny fade in/out so each line breathes
    f = int(0.03 * SR)
    if len(data) > 2 * f:
        data[:f] *= np.linspace(0, 1, f)
        data[-f:] *= np.linspace(1, 0, f)
    j = min(N, i + len(data))
    voice[i:j] += data[: j - i] * 1.0
os.remove(os.path.join(HERE, "vo", "_tmp.wav"))

voice = lowpass(voice, 11000)
# light warmth + presence
voice = voice + 0.18 * lowpass(voice, 220)

# duck the music while the voice speaks
envelope = np.abs(voice)
env = lowpass(envelope, 6.0)  # smoothed follower (cheap)
env = signal.sosfilt(signal.butter(1, 4.0 / (SR / 2), btype="low", output="sos"), env)
duck = 1.0 - 0.55 * np.clip(env / (np.max(env) + 1e-9) * 3.2, 0, 1)

music = music * duck

mix = music * 0.34 + voice * 1.0

# --------------------------------------------------------------- mastering -
mix = highpass(mix, 30)
# look-ahead style RMS normalisation, then a soft limiter that only shaves peaks
rms = np.sqrt(np.mean(mix ** 2))
mix = mix / (rms + 1e-9) * 10 ** (-14.5 / 20.0)
mix = np.tanh(mix * 1.35) / 1.35
peak = np.max(np.abs(mix))
mix = mix / peak * 0.95
# de-ess / tame the very top so the voice sits warm on phone speakers
mix = lowpass(mix, 16500)
stereo = np.stack([mix, np.roll(mix, 60)], axis=1)  # 1.25 ms width, keeps mono safe
stereo[:, 0] *= 0.99

pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
out = os.path.join(HERE, "vo", "mix.wav")
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("audio ->", out, f"{DUR:.1f}s")
