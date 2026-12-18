#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Soundtrack for «Помните это чувство?» — original winter waltz (3/4, D major).

Not a copy of «Три белых коня»: own melody, own harmony (D–Bm–G–A),
piano + pad + sleigh bells + vinyl + wind on scene changes.
For TikTok upload the track is fully original (business-safe); if you want
the official «Три белых коня» sound, replace it in the TikTok editor.

Output: vo/mix.wav (48 kHz, stereo, 33.5 s — matches video length)
Usage: python3 audio.py
"""

import math
import os
import wave

import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 33.5
N = int(SR * DUR)

rng = np.random.default_rng(2026)


def midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def env_ad(n, attack, decay, curve=3.0):
    a = int(attack * SR)
    d = max(1, n - a)
    at = np.linspace(0, 1, max(1, a)) ** 0.6
    dc = np.exp(-curve * np.linspace(0, 1, d))
    return np.concatenate([at, dc])[:n]


def piano(freq, dur, amp=0.22, bright=0.7):
    """Warm piano-ish tone: fundamental + soft harmonics, long decay."""
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for k, (harm, g) in enumerate([(1, 1.0), (2, 0.38 * bright), (3, 0.16 * bright),
                                   (4, 0.07 * bright)]):
        sig += g * np.sin(2 * np.pi * freq * harm * tt) * np.exp(-tt * (1.6 + 1.1 * k))
    return sig * env_ad(n, 0.006, dur) * amp


def bell(freq, dur, amp=0.12):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for k, (harm, g) in enumerate([(1, 1.0), (2.01, 0.35), (3.0, 0.18), (4.98, 0.09)]):
        sig += g * np.sin(2 * np.pi * freq * harm * tt) * np.exp(-tt * (3.2 + 2.0 * k))
    return sig * env_ad(n, 0.003, dur) * amp


def pad(freqs, dur, amp=0.10):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for det in (-0.003, 0.0, 0.004):
            sig += np.sin(2 * np.pi * f * (1 + det) * tt + rng.uniform(0, 6.28)) / 3.0
    lfo = 0.75 + 0.25 * np.sin(2 * np.pi * 0.08 * tt + 0.7)
    sig *= lfo
    e = np.ones(n)
    a = int(0.9 * SR)
    e[:a] = np.linspace(0, 1, a) ** 1.5
    r = int(1.1 * SR)
    e[-r:] = np.linspace(1, 0, r) ** 1.3
    return sig * e * amp


def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def lowpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR / 2), btype="low", output="sos")
    return signal.sosfilt(sos, x)


def highpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR / 2), btype="high", output="sos")
    return signal.sosfilt(sos, x)


# ------------------------------------------------------------------ waltz ---
BPM = 150.0          # quarter-note bpm
BEAT = 60.0 / BPM    # 0.4 s
BAR = BEAT * 3       # 1.2 s

# D major: D, Bm, G, A (MIDI roots + triads)
CHORDS = [
    dict(root=50, triad=[62, 66, 69]),   # D
    dict(root=47, triad=[59, 62, 66]),   # Bm
    dict(root=43, triad=[55, 59, 62]),   # G
    dict(root=45, triad=[57, 61, 64]),   # A
]

# Original melody (MIDI, start_beat_in_bar, length_beats) — 16 bars, stepwise winter line.
# Bar: (notes) — contour is original, not «Три белых коня».
MELODY = [
    # bars 0-3
    [(74, 0, 1.0), (73, 1, 0.5), (71, 1.5, 0.5), (69, 2, 1.0)],
    [(71, 0, 2.0), (69, 2, 1.0)],
    [(67, 0, 1.0), (69, 1, 1.0), (71, 2, 1.0)],
    [(69, 0, 3.0)],
    # bars 4-7
    [(74, 0, 1.0), (76, 1, 1.0), (78, 2, 1.0)],
    [(76, 0, 2.0), (74, 2, 1.0)],
    [(73, 0, 1.0), (74, 1, 1.0), (76, 2, 1.0)],
    [(74, 0, 3.0)],
    # bars 8-11 (variation, higher)
    [(78, 0, 1.0), (76, 1, 0.5), (74, 1.5, 0.5), (73, 2, 1.0)],
    [(71, 0, 2.0), (73, 2, 1.0)],
    [(74, 0, 1.0), (73, 1, 1.0), (71, 2, 1.0)],
    [(69, 0, 3.0)],
    # bars 12-15 (resolve)
    [(74, 0, 1.0), (76, 1, 1.0), (78, 2, 1.0)],
    [(76, 0, 1.5), (74, 1.5, 1.5)],
    [(73, 0, 1.0), (71, 1, 1.0), (69, 2, 1.0)],
    [(62, 0, 3.0)],
]

piano_bus = np.zeros(N)
pad_bus = np.zeros(N)
bass_bus = np.zeros(N)
bell_bus = np.zeros(N)

NBARS = 16
for bar in range(NBARS):
    ch = CHORDS[bar % 4]
    pos = bar * BAR
    # pad: triad + octave, whole bar
    p = pad([midi_hz(m) for m in ch["triad"]] + [midi_hz(ch["root"] + 12)], BAR * 1.15, amp=0.055)
    place(pad_bus, p, pos)
    # waltz oom-pah-pah: bass on 1, chord stabs on 2,3
    place(bass_bus, piano(midi_hz(ch["root"]), BAR * 0.9, amp=0.30), pos)
    for b in (1, 2):
        for m in ch["triad"]:
            place(piano_bus, piano(midi_hz(m + 12), BEAT * 1.4, amp=0.055), pos + b * BEAT)
    # melody
    for (midi, sb, lb) in MELODY[bar]:
        dur = lb * BEAT * 1.6
        place(piano_bus, piano(midi_hz(midi), dur, amp=0.20), pos + sb * BEAT)
        # soft octave shimmer
        place(piano_bus, piano(midi_hz(midi + 12), dur * 0.7, amp=0.045), pos + sb * BEAT)
    # sleigh bells: sparse, on offbeats, denser in bars 4-11
    density = 2 if 4 <= bar <= 11 else 1
    for k in range(density):
        at = pos + (0.5 + k * 1.1) * BEAT + rng.uniform(-0.02, 0.02)
        f = midi_hz(ch["triad"][k % 3] + 24)
        place(bell_bus, bell(f, 0.9, amp=0.055), at)

# final D chord ring into the black ending (bars 16-17)
pos = NBARS * BAR
for m in [50, 62, 66, 69, 74]:
    place(piano_bus, piano(midi_hz(m), 3.2, amp=0.10 if m < 60 else 0.07), pos)
place(pad_bus, pad([midi_hz(m) for m in [62, 66, 69, 74]], 3.4, amp=0.06), pos)

# ---------------------------------------------------------------- texture ---
noise = rng.normal(0, 1, N)
hisss = lowpass(highpass(noise, 900), 5200) * 0.005
crack = np.zeros(N)
for _ in range(int(DUR * 22)):
    i = rng.integers(0, N - 400)
    ln = rng.integers(40, 320)
    crack[i:i + ln] += rng.normal(0, 1, ln) * np.exp(-np.linspace(0, 5, ln)) * rng.uniform(0.015, 0.05)
crack = highpass(crack, 700)

# wind whooshes on scene changes (16.0 s, 29.0 s)
whoosh = np.zeros(N)


def add_whoosh(at, length=1.6, amp=0.11):
    n = int(length * SR)
    tt = np.arange(n) / SR
    nz = rng.normal(0, 1, n)
    sweep = lowpass(highpass(nz, 300), 3200)
    e = np.exp(-((tt - length * 0.45) ** 2) / (2 * (length * 0.22) ** 2))
    place(whoosh, sweep * e * amp, at - length * 0.35)


add_whoosh(16.0, 1.7, 0.12)
add_whoosh(29.0, 1.7, 0.12)

# ------------------------------------------------------------------ mix ----
music = piano_bus * 0.95 + pad_bus * 0.9 + bass_bus * 0.8 + bell_bus * 0.9 + hisss + crack + whoosh

shape = np.ones(N)
a = int(1.2 * SR)
shape[:a] = np.linspace(0.2, 1.0, a) ** 1.3
tail = int(3.2 * SR)
shape[-tail:] = np.linspace(1.0, 0.0, tail) ** 1.4
shape *= 1.0 + 0.08 * np.sin(np.linspace(0, math.pi, N))
music *= shape

mix = music
mix = highpass(mix, 30)
rms = np.sqrt(np.mean(mix ** 2))
mix = mix / (rms + 1e-9) * 10 ** (-14.5 / 20.0)
mix = np.tanh(mix * 1.35) / 1.35
peak = np.max(np.abs(mix))
mix = mix / peak * 0.95
mix = lowpass(mix, 16500)
stereo = np.stack([mix, np.roll(mix, 60)], axis=1)
stereo[:, 0] *= 0.99

pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
out = os.path.join(HERE, "vo", "mix.wav")
os.makedirs(os.path.dirname(out), exist_ok=True)
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("audio ->", out, f"{DUR:.1f}s")
