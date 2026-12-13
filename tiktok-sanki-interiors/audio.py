#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Christmas-y ambient music bed for the "Sanki" TikTok.
Original simple music-box melody + warm pad + sleigh bells + sparkle.
No voiceover.

Output: out/music.wav (48 kHz, stereo)
"""

import math, os, wave, subprocess, shutil
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 36.0
N = int(SR * DUR)
t = np.arange(N) / SR

rng = np.random.default_rng(1225)

def note_hz(semi_from_a4):
    return 440.0 * 2 ** (semi_from_a4 / 12.0)

def db(x):
    return 10 ** (x / 20.0)

def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= len(buf) or i < 0:
        return
    j = min(len(buf), i + len(sig))
    if j <= 0:
        return
    src_off = 0
    if i < 0:
        src_off = -i
        i = 0
    buf[i:j] += sig[src_off:src_off + (j-i)] * gain

def env(n, a=0.01, d=0.2, s=0.6, r=0.3):
    a_n = max(1, int(a * SR))
    d_n = max(1, int(d * SR))
    r_n = max(1, int(r * SR))
    total = a_n + d_n + r_n
    if n <= total:
        # scale down
        a_n = max(1, int(n * a / (a+d+r)))
        d_n = max(1, int(n * d / (a+d+r)))
        r_n = max(1, n - a_n - d_n)
    s_n = max(0, n - a_n - d_n - r_n)
    aa = np.linspace(0, 1, a_n)
    dd = np.linspace(1, s, d_n)
    ss = np.ones(s_n) * s
    rr = np.linspace(s, 0, r_n)
    return np.concatenate([aa, dd, ss, rr])[:n]

def bell(freq, dur, amp=0.12, bright=1.0):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    # bell-like partials
    partials = [(1.0, 1.0, 2.2), (2.0, 0.45*bright, 3.0), (3.0, 0.18*bright, 4.0),
                (4.2, 0.10*bright, 5.5), (5.4, 0.06*bright, 6.5), (6.8, 0.03*bright, 7.5)]
    for mult, g, decay in partials:
        sig += g * np.sin(2*math.pi*freq*mult*tt) * np.exp(-tt * decay)
    # gentle attack
    attack = max(1, int(0.008 * SR))
    e = np.ones(n)
    e[:attack] = np.linspace(0, 1, attack) ** 0.5
    return sig * e * amp

def soft_tone(freq, dur, amp=0.08):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = (np.sin(2*math.pi*freq*tt) * 0.7 +
           np.sin(2*math.pi*freq*2*tt) * 0.2 +
           np.sin(2*math.pi*freq*3*tt) * 0.06)
    a = int(0.02 * SR)
    r = int(min(0.6*SR, n*0.4))
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a)
    e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return sig * e * amp

def pad(freqs, dur, amp=0.06):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    sig = np.zeros(n)
    for f in freqs:
        for det, g in [(-0.004, 0.3), (0.0, 0.4), (0.005, 0.3)]:
            sig += g * np.sin(2*math.pi*f*(1+det)*tt + rng.uniform(0, 6.28))
    # slow movement
    sig *= 0.75 + 0.25 * np.sin(2*math.pi*0.08*tt + 0.5)
    a = int(1.8 * SR)
    r = int(2.0 * SR)
    e = np.ones(n)
    e[:a] = np.linspace(0, 1, a) ** 1.6
    e[-r:] = np.linspace(1, 0, r) ** 1.4
    return sig * e * amp

def lowpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR/2), btype='low', output='sos')
    return signal.sosfiltfilt(sos, x)

def highpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff / (SR/2), btype='high', output='sos')
    return signal.sosfiltfilt(sos, x)

# --- harmony (C major / A minor feel, warm & nostalgic) ---
# Chord progression, 4 bars each, ~84 BPM in 4/4 = 2.857s per bar
BPM = 84.0
BEAT = 60.0 / BPM
BAR = BEAT * 4

# semitones from A4: C4 = -9, D4=-7, E4=-5, F4=-4, G4=-2, A4=0, B4=2, C5=3
# Progression: Cmaj7 - Am7 - Fmaj7 - Gsus4/G (warm, nostalgic)
CHORDS = [
    [-9, -5, -2, 2],   # Cmaj7
    [-12, -9, -5, 0],  # Am7
    [-16, -12, -9, -5],# Fmaj7
    [-14, -9, -7, -2], # Gsus4/add9-ish
]

pad_bus = np.zeros(N)
bell_bus = np.zeros(N)
bass_bus = np.zeros(N)

pos = 0.0
bar_i = 0
while pos < DUR + 2:
    ch = CHORDS[bar_i % len(CHORDS)]
    root = ch[0]
    # pad
    freqs = [note_hz(s) for s in ch] + [note_hz(ch[0]+12)]
    place(pad_bus, pad(freqs, BAR*1.15, amp=0.055), pos)
    # soft bass
    place(bass_bus, soft_tone(note_hz(root-12), BAR*0.95, amp=0.07), pos)
    place(bass_bus, soft_tone(note_hz(root-12), BAR*0.95, amp=0.04), pos + BAR*0.5)
    bar_i += 1
    pos += BAR

# --- music-box melody (original, simple, Christmas-winter feel) ---
# Melody in C major, higher register
# Note names as semitones from A4: C5=3, D5=5, E5=7, F5=8, G5=10, A5=12, B5=14, C6=15
C5,D5,E5,F5,G5,A5,B5,C6 = 3,5,7,8,10,12,14,15
E6 = 19
G4 = -2
A4 = 0
B4 = 2

# (beat_offset_in_beats, semitone, duration_beats, amp)
melody = [
    # phrase 1 (bars 1-2) - gentle opening
    (0, E5, 1.0, 0.11), (1, G5, 1.0, 0.10), (2, A5, 1.5, 0.11), (3.5, G5, 0.5, 0.08),
    (4, E5, 1.0, 0.10), (5, D5, 1.0, 0.09), (6, C5, 2.0, 0.11),
    # phrase 2 (bars 3-4)
    (8, D5, 1.0, 0.10), (9, E5, 1.0, 0.10), (10, G5, 1.5, 0.11), (11.5, E5, 0.5, 0.08),
    (12, D5, 1.0, 0.09), (13, C5, 1.0, 0.09), (14, D5, 2.0, 0.09),
    # phrase 3 (bars 5-6) - lift
    (16, E5, 1.0, 0.11), (17, G5, 1.0, 0.11), (18, C6, 1.5, 0.12), (19.5, B5, 0.5, 0.09),
    (20, A5, 1.0, 0.10), (21, G5, 1.0, 0.10), (22, E5, 2.0, 0.11),
    # phrase 4 (bars 7-8) - answer
    (24, F5, 1.0, 0.10), (25, E5, 1.0, 0.09), (26, D5, 1.0, 0.09), (27, E5, 1.0, 0.09),
    (28, C5, 2.0, 0.11), (30, G4, 1.0, 0.07), (31, B4, 1.0, 0.07),
    # phrase 5 (bars 9-10) - repeat with variation
    (32, E5, 1.0, 0.11), (33, G5, 1.0, 0.10), (34, A5, 1.5, 0.11), (35.5, G5, 0.5, 0.08),
    (36, E5, 1.0, 0.10), (37, D5, 1.0, 0.09), (38, C5, 2.0, 0.11),
    # phrase 6 (bars 11-12)
    (40, D5, 1.0, 0.10), (41, E5, 1.0, 0.10), (42, G5, 1.0, 0.11), (43, A5, 1.0, 0.10),
    (44, G5, 1.0, 0.10), (45, E5, 1.0, 0.09), (46, D5, 2.0, 0.09),
    # phrase 7 (bars 13-14) - ending
    (48, C5, 1.0, 0.10), (49, E5, 1.0, 0.10), (50, G5, 2.0, 0.11),
    (52, A5, 1.0, 0.09), (53, G5, 1.0, 0.09), (54, E5, 2.0, 0.10),
    # phrase 8 (bars 15-16) - resolve
    (56, D5, 1.0, 0.09), (57, C5, 1.0, 0.09), (58, D5, 1.0, 0.08), (59, E5, 1.0, 0.08),
    (60, C5, 3.0, 0.10),
]

# Place melody twice? Or just once with a gentle repeat. 64 beats at 84 BPM = ~45s, enough.
for beat_off, semi, dur_beats, amp in melody:
    t_sec = beat_off * BEAT
    if t_sec > DUR - 0.5:
        continue
    dur_sec = dur_beats * BEAT * 0.95
    # music-box bell tone
    place(bell_bus, bell(note_hz(semi), dur_sec * 1.4, amp=amp, bright=1.1), t_sec)
    # soft octave shimmer for some notes
    if semi >= E5 and dur_beats >= 1.0:
        place(bell_bus, bell(note_hz(semi+12), dur_sec * 0.9, amp=amp*0.18, bright=0.8), t_sec + 0.01)

# --- sleigh bells / jingle texture (subtle) ---
jingle_bus = np.zeros(N)
# create a few jingle bursts
jingle_times = [0.5, 4.2, 9.0, 14.2, 19.0, 23.8, 27.2, 31.0, 33.5]
for jt in jingle_times:
    # short burst of high filtered noise
    n = int(0.35 * SR)
    tt = np.arange(n) / SR
    noise = rng.normal(0, 1, n)
    # bandpass-ish via highpass then lowpass
    burst = noise * np.exp(-tt * 10) * 0.03
    place(jingle_bus, burst, jt)
    # a couple of tiny metallic pings
    for k in range(3):
        f = rng.uniform(2500, 5500)
        ping_n = int(0.12 * SR)
        tt2 = np.arange(ping_n) / SR
        ping = np.sin(2*math.pi*f*tt2) * np.exp(-tt2 * 40) * 0.008
        place(jingle_bus, ping, jt + rng.uniform(0, 0.15))

# --- sparkle / shimmer ---
sparkle = np.zeros(N)
for _ in range(60):
    at = rng.uniform(0.5, DUR - 1.0)
    f = note_hz(rng.choice([C6, E5+12, G5+12, B5, D5+12, A5+12]))
    place(sparkle, bell(f, 0.8, amp=0.015, bright=1.3), at)

# --- soft wind/winter noise bed (very subtle) ---
noise = rng.normal(0, 1, N)
wind = lowpass(noise, 800) * 0.012
wind = highpass(wind, 80)
# gentle swell in middle
wind_shape = 0.6 + 0.4 * np.sin(np.linspace(0, math.pi, N))
wind *= wind_shape

# --- mix ---
music = pad_bus * 0.9 + bass_bus * 0.7 + bell_bus * 1.0 + jingle_bus * 0.55 + sparkle * 0.6 + wind

# overall shape: fade in, gentle presence, fade out
shape = np.ones(N)
fi = int(1.5 * SR)
fo = int(2.8 * SR)
shape[:fi] = np.linspace(0.0, 1.0, fi) ** 1.4
shape[-fo:] = np.linspace(1.0, 0.0, fo) ** 1.8
# slight swell toward middle
shape *= 0.88 + 0.12 * np.sin(np.linspace(0, math.pi, N))
music *= shape

# gentle stereo
music = highpass(music, 35)
music = lowpass(music, 14000)

# normalize
rms = np.sqrt(np.mean(music**2))
music = music / (rms + 1e-9) * db(-16)
# soft limit
music = np.tanh(music * 1.2) / 1.2
peak = np.max(np.abs(music))
music = music / (peak + 1e-9) * 0.92

# stereo with slight width
left = music
right = np.roll(music, 80) * 0.98 + music * 0.02
right = right[:N]
stereo = np.stack([left, right], axis=1)
stereo = np.clip(stereo, -1, 1)

os.makedirs(os.path.join(HERE, "out"), exist_ok=True)
out = os.path.join(HERE, "out", "music.wav")
pcm = (stereo * 32767).astype(np.int16)
with wave.open(out, 'wb') as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print("music ->", out, f"{DUR:.1f}s")
