#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Two new music variants built around an ORIGINAL winter-estrada melody
in the festive style of Soviet New-Year songs (gallop rhythm, minor
verse -> bright chorus lift). The exact melody of "Три белых коня"
(Krylatov/Derbenyov, 1982) is copyrighted, so the tune here is original.
Output: out/samples/D_gallop_estrada.mp3, E_soft_musicbox.mp3
"""
import math, os, wave, subprocess, shutil
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 36.0
N = int(SR * DUR)
FFMPEG = shutil.which("ffmpeg") or "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"

def note_hz(semi): return 440.0 * 2 ** (semi/12)
def db(x): return 10**(x/20)

def place(buf, sig, at, gain=1.0):
    i = int(at*SR)
    if i >= N: return
    j = min(N, i+len(sig))
    if j <= 0: return
    s0 = max(0,-i)
    buf[max(0,i):j] += sig[s0:s0+(j-max(0,i))]*gain

def lowpass(x, c, order=2):
    c=min(c, SR/2-100); sos=signal.butter(order, c/(SR/2), btype='low', output='sos'); return signal.sosfiltfilt(sos,x)
def highpass(x, c, order=2):
    sos=signal.butter(order, c/(SR/2), btype='high', output='sos'); return signal.sosfiltfilt(sos,x)
def bandpass(x, lo, hi, order=2):
    return lowpass(highpass(x,lo,order),hi,order)

def bell(freq, dur, amp=0.1, bright=1.0, decay=2.4):
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for mult,g,d in [(1,1.0,decay),(2,0.42*bright,decay*1.3),(3,0.18*bright,decay*1.7),(4.2,0.10*bright,decay*2.2),(5.4,0.05*bright,decay*2.7)]:
        sig += g*np.sin(2*np.pi*freq*mult*tt)*np.exp(-tt*d)
    a=max(1,int(0.005*SR)); e=np.ones(n); e[:a]=np.linspace(0,1,a)**0.5
    return sig*e*amp

def pad(freqs, dur, amp=0.05, rng=None, bright=1.0):
    if rng is None: rng=np.random.default_rng(1)
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for f in freqs:
        for det,g in [(-0.004,0.3),(0.0,0.4),(0.005,0.3)]:
            sig += g*np.sin(2*np.pi*f*(1+det)*tt + rng.uniform(0,6.28))
    sig *= 0.78 + 0.22*np.sin(2*np.pi*0.11*tt+0.4)
    sig = sig*bright + lowpass(sig, 2500)*(1-bright)*0.3
    a=int(0.6*SR); r=int(1.2*SR); e=np.ones(n)
    e[:a]=np.linspace(0,1,a)**1.5; e[-r:]=np.linspace(1,0,r)**1.3
    return sig*e*amp

def kick(dur=0.32, amp=0.8, rng=None):
    n=int(dur*SR); tt=np.arange(n)/SR
    f=55+90*np.exp(-tt*40); phase=2*np.pi*np.cumsum(f)/SR
    body=np.sin(phase)*np.exp(-tt*18)
    click=np.sin(2*np.pi*1600*tt)*np.exp(-tt*120)*0.25
    return (body+click)*amp

def snare(dur=0.22, amp=0.32, rng=None):
    if rng is None: rng=np.random.default_rng(2)
    n=int(dur*SR); tt=np.arange(n)/SR
    noise=rng.normal(0,1,n); noise=bandpass(noise,1200,9000)
    tone=np.sin(2*np.pi*180*tt)*np.exp(-tt*30)*0.4
    return (noise*np.exp(-tt*18)*0.7 + tone*np.exp(-tt*18)) * amp

def hat(dur=0.07, amp=0.1, bright=True, rng=None):
    if rng is None: rng=np.random.default_rng(3)
    n=int(dur*SR); tt=np.arange(n)/SR
    noise=rng.normal(0,1,n); noise=bandpass(noise,5000,14000)
    return noise*np.exp(-tt*(55 if bright else 28))*amp

def sleigh(dur=0.16, amp=0.07, rng=None):
    if rng is None: rng=np.random.default_rng(4)
    n=int(dur*SR); tt=np.arange(n)/SR
    noise=rng.normal(0,1,n); noise=bandpass(noise,4000,14000)
    sig=noise*np.exp(-tt*22)*0.6
    for _ in range(5):
        f=rng.uniform(3500,9000)
        sig += np.sin(2*np.pi*f*tt)*np.exp(-tt*rng.uniform(35,70))*0.12
    return sig*amp

def bass_note(freq,dur,amp=0.25, cut=900):
    n=int(dur*SR); tt=np.arange(n)/SR
    sig=np.sin(2*np.pi*freq*tt)*0.8 + np.sin(2*np.pi*freq*2*tt)*0.25
    sig=np.tanh(sig*1.4)
    a=max(1,int(0.008*SR)); r=max(1,int(0.03*SR)); e=np.ones(n)
    e[:a]=np.linspace(0,1,a); e[-r:]=np.linspace(1,0,r)
    return lowpass(sig,cut)*e*amp

def finalize(music, name):
    shape=np.ones(N)
    fi=int(0.4*SR); fo=int(2.6*SR)
    shape[:fi]=np.linspace(0,1,fi)**1.5
    shape[-fo:]=np.linspace(1,0,fo)**1.8
    music = music*shape
    music = highpass(music,35)
    music = lowpass(music,14500)
    rms=np.sqrt(np.mean(music**2)); music = music/(rms+1e-9)*db(-14)
    music = np.tanh(music*1.25)/1.25
    peak=np.max(np.abs(music)); music = music/(peak+1e-9)*0.93
    left=music; right=np.roll(music,70)*0.98+music*0.02; right=right[:N]
    stereo=np.stack([left,right],axis=1); stereo=np.clip(stereo,-1,1)
    wav=os.path.join(HERE,'out/samples',name+'.wav')
    mp3=os.path.join(HERE,'out/samples',name+'.mp3')
    pcm=(stereo*32767).astype(np.int16)
    with wave.open(wav,'wb') as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR); wf.writeframes(pcm.tobytes())
    subprocess.run([FFMPEG,'-y','-loglevel','error','-i',wav,'-c:a','libmp3lame','-b:a','192k',mp3], check=True)
    os.remove(wav)
    print('made', mp3)

# ---------------- ORIGINAL melody (winter estrada style) ----------------
BPM = 120.0
BEAT = 60.0/BPM   # 0.5 s
BAR  = BEAT*4     # 2.0 s

# note names (A4 = 0)
A4,B4b,B4,C5,C5d,D5,E5b,E5,F5,G5b,G5,A5,B5b,B5,C6,D6 = 0,1,2,3,4,5,6,7,8,9,10,12,13,14,15,17
# chords per bar (18 bars): intro Dm A7 | verse Dm Bb F C Dm Bb Gm A7 | chorus F C Dm Bb F C Bb F
CHORDS = [
    [-7,-4,0],[0,4,7],                                     # intro
    [-7,-4,0],[-11,-7,-4],[-4,0,3],[-9,-5,-2],            # verse 1-4
    [-7,-4,0],[-11,-7,-4],[-2,1,5],[0,4,7],               # verse 5-8
    [-4,0,3],[-9,-5,-2],[-7,-4,0],[-11,-7,-4],            # chorus 1-4
    [-4,0,3],[-9,-5,-2],[-11,-7,-4],[-4,0,3],             # chorus 5-8
]
ROOTS = [-19,-24, -19,-22,-28,-21, -19,-22,-26,-24, -28,-21,-19,-22, -28,-21,-22,-28]
IS_MAJOR = [False,True, False,False,True,True, False,False,False,True, True,True,False,False, True,True,False,True]
CHORUS_BAR = 10  # bars 10..17 are chorus

# melody: (absolute beat, semitone, duration in beats)
MELODY = [
    # pickup
    (7, C5, 1),
    # verse (bars 2-9, beats 8-39)
    (8, A4, 1),(9, D5, 1),(10, F5, 1.5),(11.5, E5, 0.5),
    (12, D5, 2),(14, C5, 1),(15, D5, 1),
    (16, F5, 1.5),(17.5, E5, 0.5),(18, C5, 2),
    (20, E5, 1),(21, G5, 1),(22, E5, 2),
    (24, A4, 1),(25, D5, 1),(26, F5, 1.5),(27.5, A5, 0.5),
    (28, G5, 1.5),(29.5, F5, 0.5),(30, D5, 2),
    (32, G5, 1),(33, B5b, 1),(34, A5, 1),(35, G5, 1),
    (36, F5, 1),(37, E5, 1),(38, A4, 1),(39, C5, 1),
    # chorus (bars 10-17, beats 40-71)
    (40, A5, 1.5),(41.5, G5, 0.5),(42, F5, 1),(43, C5, 1),
    (44, E5, 1),(45, G5, 1),(46, E5, 2),
    (48, F5, 1),(49, A5, 1),(50, D5, 2),
    (52, F5, 1.5),(53.5, D5, 0.5),(54, B4b, 2),
    (56, A5, 1),(57, A5, 0.5),(57.5, G5, 0.5),(58, F5, 1),(59, E5, 1),
    (60, G5, 2),(62, E5, 1),(63, C5, 1),
    (64, D5, 1),(65, F5, 1),(66, A5, 1),(67, G5, 1),
    (68, F5, 4),
]

def make_d():
    """Festive gallop estrada: clip-clop bass, full drums, bright bells melody."""
    rng=np.random.default_rng(44)
    drums=np.zeros(N); bass_bus=np.zeros(N); bells_bus=np.zeros(N)
    pad_bus=np.zeros(N); extra=np.zeros(N)

    for bar in range(18):
        t0=bar*BAR
        ch=CHORDS[bar]; root=ROOTS[bar]; major=IS_MAJOR[bar]
        chorus = bar>=CHORUS_BAR
        # pad
        amp_pad = 0.05 if chorus else 0.038
        freqs=[note_hz(s) for s in ch]+[note_hz(ch[0]+12)]
        place(pad_bus, pad(freqs, BAR*1.1, amp_pad, rng), t0)
        # clip-clop bass: eighth + two sixteenths per beat
        fifth = root+7
        oct_ = root+12
        for b in range(4):
            tb=t0+b*BEAT
            place(bass_bus, bass_note(note_hz(root), 0.45*BEAT, 0.24 if not chorus else 0.27), tb)
            place(bass_bus, bass_note(note_hz(fifth), 0.22*BEAT, 0.14), tb+0.5*BEAT)
            place(bass_bus, bass_note(note_hz(root if b%2==0 else oct_), 0.22*BEAT, 0.12), tb+0.75*BEAT)
        # drums
        place(drums, kick(0.30, 0.80 if not chorus else 0.88, rng), t0+0*BEAT)
        place(drums, kick(0.26, 0.62, rng), t0+2*BEAT)
        if chorus and bar%2==1:
            place(drums, kick(0.20, 0.42, rng), t0+3.5*BEAT)
        place(drums, snare(0.20, 0.30 if not chorus else 0.38, rng), t0+1*BEAT)
        place(drums, snare(0.20, 0.32 if not chorus else 0.40, rng), t0+3*BEAT)
        for i in range(8):
            tt=t0+i*BEAT*0.5
            place(drums, hat(0.06, 0.085 if i%2==0 else 0.055, True, rng), tt)
            place(drums, sleigh(0.14, 0.055 if chorus else 0.038, rng), tt)
        # fill before chorus
        if bar==CHORUS_BAR-1:
            for i in range(4):
                place(drums, snare(0.12, 0.22+0.06*i, rng), t0+(2+i*0.5)*BEAT)
        # chorus brass-ish sparkle: chord stabs on offbeats
        if chorus:
            for b in [1,3]:
                for s in ch:
                    place(extra, bell(note_hz(s+12), 0.4*BEAT, 0.028, 0.7, decay=6.0), t0+b*BEAT)

    # melody on bright bells (+ lower octave warmth in chorus)
    for beat, semi, dur in MELODY:
        t=beat*BEAT
        if t>=DUR-0.1: continue
        amp = 0.12 if beat>=40 else 0.105
        place(bells_bus, bell(note_hz(semi), dur*BEAT*1.35, amp, 1.1, decay=2.6), t)
        if beat>=40 and dur>=1.0:
            place(bells_bus, bell(note_hz(semi-12), dur*BEAT*1.1, amp*0.30, 0.7, decay=3.2), t+0.006)

    music = drums*0.85 + bass_bus*0.95 + pad_bus*1.0 + bells_bus*1.0 + extra*1.0
    finalize(music, 'D_gallop_estrada')

def make_e():
    """Soft music-box version: half-time groove, celesta melody, warm strings."""
    rng=np.random.default_rng(55)
    drums=np.zeros(N); bass_bus=np.zeros(N); bells_bus=np.zeros(N)
    pad_bus=np.zeros(N); arp=np.zeros(N)

    for bar in range(18):
        t0=bar*BAR
        ch=CHORDS[bar]; root=ROOTS[bar]; chorus = bar>=CHORUS_BAR
        freqs=[note_hz(s) for s in ch]+[note_hz(ch[0]+12)]
        place(pad_bus, pad(freqs, BAR*1.15, 0.055 if chorus else 0.045, rng), t0)
        # long bass on 1 and 3
        place(bass_bus, bass_note(note_hz(root), 1.6*BEAT, 0.20, cut=700), t0)
        place(bass_bus, bass_note(note_hz(root+7), 1.2*BEAT, 0.15, cut=700), t0+2*BEAT)
        # half-time drums: kick 1, soft snare 3
        place(drums, kick(0.30, 0.55, rng), t0)
        place(drums, snare(0.24, 0.16, rng), t0+2*BEAT)
        for i in range(8):
            tt=t0+i*BEAT*0.5
            place(drums, sleigh(0.16, 0.05 if i%2==0 else 0.03, rng), tt)
            if chorus: place(drums, hat(0.05, 0.03, True, rng), tt)
        # celesta counter-arp: 8ths on chord tones
        tones = ch + [ch[0]+12, ch[2]+12]
        for i in range(8):
            s = tones[i % len(tones)]
            a = 0.030 if chorus else 0.022
            place(arp, bell(note_hz(s+12), 0.5*BEAT*1.1, a, 0.9, decay=4.5), t0+i*BEAT*0.5)

    # melody: music box (softer attack, longer tail)
    for beat, semi, dur in MELODY:
        t=beat*BEAT
        if t>=DUR-0.1: continue
        amp = 0.115 if beat>=40 else 0.10
        place(bells_bus, bell(note_hz(semi), dur*BEAT*1.5, amp, 1.0, decay=3.0), t)
        if beat>=40 and dur>=1.5:
            place(bells_bus, bell(note_hz(semi+12), dur*BEAT*1.0, amp*0.16, 1.2, decay=4.0), t+0.01)

    music = drums*0.6 + bass_bus*0.9 + pad_bus*1.15 + bells_bus*1.0 + arp*1.0
    finalize(music, 'E_soft_musicbox')

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE,'out/samples'), exist_ok=True)
    make_d(); make_e()
    print('done')
