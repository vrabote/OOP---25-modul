#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Energetic Christmas-pop music bed for the Sanki TikTok v2.
124 BPM, sleigh bells, punchy drums, bright bell melody, warm bass.
Original. Output: out/music.wav (48kHz stereo)
"""
import math, os, wave
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 32.0
N = int(SR * DUR)
rng = np.random.default_rng(20261225)

BPM = 124.0
BEAT = 60.0 / BPM
BAR = BEAT * 4

def note_hz(semi_from_a4): return 440.0 * 2 ** (semi_from_a4 / 12.0)
def db(x): return 10 ** (x/20)
def clamp01(x): return np.clip(x,0,1)

def place(buf, sig, at, gain=1.0):
    i = int(at * SR)
    if i >= N: return
    j = min(N, i + len(sig))
    if j <= 0: return
    s0 = max(0, -i)
    buf[max(0,i):j] += sig[s0:s0 + (j-max(0,i))] * gain

def env_exp(n, attack=0.005, decay=0.3, shape=4.0):
    a = max(1, int(attack*SR))
    e = np.ones(n)
    e[:a] = np.linspace(0,1,a)
    e[a:] = np.exp(-shape * np.linspace(0,1,n-a))
    return e

def lowpass(x, cutoff, order=2):
    cutoff = min(cutoff, SR/2 - 100)
    sos = signal.butter(order, cutoff/(SR/2), btype='low', output='sos')
    return signal.sosfiltfilt(sos, x)

def highpass(x, cutoff, order=2):
    sos = signal.butter(order, cutoff/(SR/2), btype='high', output='sos')
    return signal.sosfiltfilt(sos, x)

def bandpass(x, lo, hi, order=2):
    return lowpass(highpass(x, lo, order), hi, order)

# --- kick ---
def kick(dur=0.35, amp=0.9):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    # pitch sweep
    f = 55 + 90*np.exp(-tt*40)
    phase = 2*np.pi*np.cumsum(f)/SR
    body = np.sin(phase) * np.exp(-tt*18)
    click = np.sin(2*np.pi*1600*tt) * np.exp(-tt*120) * 0.25
    return (body + click) * amp

# --- snare/clap ---
def snare(dur=0.25, amp=0.35):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    noise = rng.normal(0,1,n)
    noise = bandpass(noise, 1200, 9000)
    tone = np.sin(2*np.pi*180*tt) * np.exp(-tt*30) * 0.4
    env = np.exp(-tt*18)
    # clap texture
    clap = np.zeros(n)
    for off in [0, 0.008, 0.016, 0.024]:
        i = int(off*SR)
        if i < n: clap[i:] += np.exp(-np.arange(n-i)/SR*60) * 0.25
    clap = bandpass(clap * rng.normal(0,1,n), 1500, 8000)
    return (noise*env*0.7 + tone*env + clap*0.5) * amp

# --- hat / sleigh jingle ---
def hat(dur=0.08, amp=0.12, bright=True):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    noise = rng.normal(0,1,n)
    hi = 6000 if bright else 4000
    noise = bandpass(noise, 5000, min(hi+6000, SR//2-200))
    return noise * np.exp(-tt*(55 if bright else 28)) * amp

def sleigh(dur=0.18, amp=0.08):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    noise = rng.normal(0,1,n)
    noise = bandpass(noise, 4000, 14000)
    # little metallic pings
    sig = noise * np.exp(-tt*22) * 0.6
    for _ in range(5):
        f = rng.uniform(3500, 9000)
        sig += np.sin(2*np.pi*f*tt) * np.exp(-tt*rng.uniform(35,70)) * 0.12
    return sig * amp

# --- bass ---
def bass_note(freq, dur, amp=0.28):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    sig = np.sin(2*np.pi*freq*tt)*0.8 + np.sin(2*np.pi*freq*2*tt)*0.25 + np.sin(2*np.pi*freq*3*tt)*0.08
    # slight saturation
    sig = np.tanh(sig*1.4)
    a = max(1,int(0.01*SR))
    r = max(1,int(0.04*SR))
    e = np.ones(n)
    e[:a] = np.linspace(0,1,a)
    e[-r:] = np.linspace(1,0,r)
    return lowpass(sig, 900) * e * amp

# --- bell / music box ---
def bell(freq, dur, amp=0.10, bright=1.0):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    sig = np.zeros(n)
    partials = [(1.0,1.0,2.4),(2.0,0.4*bright,3.2),(3.0,0.18*bright,4.2),(4.2,0.10*bright,5.5),(5.4,0.05*bright,6.5)]
    for mult,g,decay in partials:
        sig += g*np.sin(2*np.pi*freq*mult*tt)*np.exp(-tt*decay)
    a = max(1,int(0.006*SR))
    e = np.ones(n); e[:a] = np.linspace(0,1,a)**0.5
    return sig*e*amp

# --- pad ---
def pad(freqs, dur, amp=0.045):
    n = int(dur*SR)
    tt = np.arange(n)/SR
    sig = np.zeros(n)
    for f in freqs:
        for det,g in [(-0.004,0.3),(0.0,0.4),(0.005,0.3)]:
            sig += g*np.sin(2*np.pi*f*(1+det)*tt + rng.uniform(0,6.28))
    sig *= 0.75 + 0.25*np.sin(2*np.pi*0.12*tt + 0.4)
    a = int(0.8*SR); r = int(1.2*SR)
    e = np.ones(n)
    e[:a] = np.linspace(0,1,a)**1.5
    e[-r:] = np.linspace(1,0,r)**1.3
    return sig*e*amp

# ------------- build tracks -------------
drums = np.zeros(N)
bass_bus = np.zeros(N)
bells_bus = np.zeros(N)
pad_bus = np.zeros(N)

# Chords (C major upbeat): C, Am, F, G
# semitones from A4: C4=-9, D4=-7, E4=-5, F4=-4, G4=-2, A4=0, B4=2, C5=3
CHORDS = [
    [-9, -5, -2, 3],   # C
    [-12, -9, -5, 0],  # Am
    [-16, -12, -9, 0], # F
    [-14, -10, -7, -2],# G
]
BASS_ROOTS = [-21, -24, -28, -26] # C2, A1, F1, G1

# drums: 4 bars loop
total_bars = int(math.ceil(DUR / BAR)) + 2
for bar in range(total_bars):
    t0 = bar * BAR
    if t0 > DUR: break
    # kick on 1 and 3 (and a little pickup)
    place(drums, kick(0.32, 0.85), t0 + 0*BEAT)
    place(drums, kick(0.28, 0.72), t0 + 2*BEAT)
    # extra kick for energy on some bars
    if bar % 2 == 1:
        place(drums, kick(0.22, 0.45), t0 + 2.5*BEAT)
    # snare on 2 and 4
    place(drums, snare(0.22, 0.38), t0 + 1*BEAT)
    place(drums, snare(0.22, 0.40), t0 + 3*BEAT)
    # hats 8th notes
    for i in range(8):
        tt = t0 + i * BEAT * 0.5
        bright = (i % 2 == 0)
        place(drums, hat(0.07, 0.10 if bright else 0.07, bright=bright), tt)
    # sleigh bells on offbeats / 8ths (Christmas feel)
    for i in range(8):
        tt = t0 + i * BEAT * 0.5
        a = 0.065 if i % 2 == 1 else 0.035
        place(drums, sleigh(0.15, a), tt)

# bass: 8th-note pattern
for bar in range(total_bars):
    t0 = bar * BAR
    root = BASS_ROOTS[bar % 4]
    fifth = root + 7
    # bouncy pattern: root, root, fifth, root, root, root, fifth, root
    pattern = [root, root, fifth, root, root, root, fifth, root]
    durs =    [0.45, 0.20, 0.35, 0.25, 0.45, 0.20, 0.35, 0.25]
    for i,(p,d) in enumerate(zip(pattern,durs)):
        tt = t0 + i * BEAT * 0.5
        place(bass_bus, bass_note(note_hz(p), d*BEAT, 0.26), tt)

# pads
for bar in range(total_bars):
    t0 = bar * BAR
    ch = CHORDS[bar % 4]
    freqs = [note_hz(s) for s in ch] + [note_hz(ch[0]+12)]
    place(pad_bus, pad(freqs, BAR*1.05, amp=0.042), t0)

# melody - bright, catchy, Christmas-y
C5,D5,E5,F5,G5,A5,B5,C6 = 3,5,7,8,10,12,14,15
D6,E6 = 17,19
G4,A4,B4 = -2,0,2

melody = [
    # phrase A
    (0, E5, 0.5, 0.11), (0.5, E5, 0.5, 0.09), (1, G5, 0.75, 0.12), (1.75, A5, 0.25, 0.08),
    (2, G5, 0.5, 0.10), (2.5, E5, 0.5, 0.09), (3, C5, 1.0, 0.11),
    (4, D5, 0.5, 0.10), (4.5, E5, 0.5, 0.10), (5, D5, 0.5, 0.09), (5.5, C5, 0.5, 0.09),
    (6, D5, 1.0, 0.10), (7, G4, 1.0, 0.08),
    # phrase B
    (8, E5, 0.5, 0.11), (8.5, E5, 0.5, 0.09), (9, G5, 0.75, 0.12), (9.75, A5, 0.25, 0.08),
    (10, C6, 0.5, 0.12), (10.5, B5, 0.5, 0.10), (11, A5, 1.0, 0.11),
    (12, G5, 0.5, 0.10), (12.5, A5, 0.5, 0.10), (13, G5, 0.5, 0.09), (13.5, E5, 0.5, 0.09),
    (14, C5, 1.5, 0.11),
    # phrase A2
    (16, E5, 0.5, 0.11), (16.5, G5, 0.5, 0.10), (17, A5, 0.75, 0.12), (17.75, G5, 0.25, 0.08),
    (18, E5, 0.5, 0.10), (18.5, D5, 0.5, 0.09), (19, C5, 1.0, 0.11),
    (20, D5, 0.5, 0.10), (20.5, E5, 0.5, 0.10), (21, G5, 0.5, 0.10), (21.5, E5, 0.5, 0.09),
    (22, D5, 1.0, 0.10), (23, E5, 0.5, 0.08), (23.5, D5, 0.5, 0.07),
    # phrase C (ending lift)
    (24, C5, 0.5, 0.11), (24.5, D5, 0.5, 0.10), (25, E5, 0.5, 0.11), (25.5, G5, 0.5, 0.11),
    (26, A5, 0.75, 0.12), (26.75, G5, 0.25, 0.09), (27, E5, 1.0, 0.10),
    (28, G5, 0.5, 0.11), (28.5, A5, 0.5, 0.10), (29, C6, 1.0, 0.12),
    (30, G5, 0.5, 0.10), (30.5, E5, 0.5, 0.09), (31, C5, 1.5, 0.11),
]

# play melody twice (32 beats = 8 bars = ~15.5s at 124bpm, twice = 31s)
for repeat in range(2):
    offset_beats = repeat * 32
    for beat_off, semi, dur_beats, amp in melody:
        t_sec = (offset_beats + beat_off) * BEAT
        if t_sec > DUR - 0.2: continue
        dur_sec = dur_beats * BEAT * 0.92
        place(bells_bus, bell(note_hz(semi), dur_sec * 1.3, amp=amp, bright=1.15), t_sec)
        # octave sparkle on strong notes
        if dur_beats >= 0.75:
            place(bells_bus, bell(note_hz(semi+12), dur_sec*0.8, amp=amp*0.16, bright=0.9), t_sec+0.005)

# extra sparkle arpeggios
for bar in range(total_bars):
    t0 = bar * BAR
    ch = CHORDS[bar % 4]
    # light arpeggio
    for i in range(4):
        note = ch[i % len(ch)] + 12
        tt = t0 + i * BEAT
        place(bells_bus, bell(note_hz(note), BEAT*0.7, amp=0.03, bright=0.8), tt + BEAT*0.5)

# riser / whoosh into scene 1 (tiny) and a soft impact
impact = np.zeros(N)
n_imp = int(0.15*SR)
tt = np.arange(n_imp)/SR
place(impact, np.sin(2*np.pi*80*tt)*np.exp(-tt*30)*0.25, 0.05)

# --- mix ---
music = drums*0.85 + bass_bus*0.9 + pad_bus*1.0 + bells_bus*1.0 + impact

# shape
shape = np.ones(N)
fi = int(0.4*SR)
fo = int(2.2*SR)
shape[:fi] = np.linspace(0,1,fi)**1.5
shape[-fo:] = np.linspace(1,0,fo)**1.8
# energy arc
shape *= 0.90 + 0.10*np.sin(np.linspace(0, math.pi, N))
music *= shape

music = highpass(music, 35)
music = lowpass(music, 14500)

# normalize
rms = np.sqrt(np.mean(music**2))
music = music / (rms + 1e-9) * db(-14)
music = np.tanh(music*1.3) / 1.3
peak = np.max(np.abs(music))
music = music / (peak + 1e-9) * 0.94

# stereo
left = music
right = np.roll(music, 70) * 0.98 + music*0.02
right = right[:N]
stereo = np.stack([left,right], axis=1)
stereo = np.clip(stereo,-1,1)

os.makedirs(os.path.join(HERE,"out"), exist_ok=True)
out = os.path.join(HERE,"out","music.wav")
pcm = (stereo*32767).astype(np.int16)
with wave.open(out,'wb') as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes(pcm.tobytes())
print("music ->", out, f"{DUR:.1f}s")
