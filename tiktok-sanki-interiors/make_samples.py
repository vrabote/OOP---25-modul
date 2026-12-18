#!/usr/bin/env python3
import math, os, wave, subprocess, shutil
import numpy as np
from scipy import signal

HERE = os.path.dirname(os.path.abspath(__file__))
SR = 48000
DUR = 22.0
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

def bell(freq, dur, amp=0.1, bright=1.0):
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for mult,g,decay in [(1,1.0,2.2),(2,0.42*bright,3.0),(3,0.18*bright,4.0),(4.2,0.1*bright,5.5),(5.4,0.05*bright,6.5)]:
        sig += g*np.sin(2*np.pi*freq*mult*tt)*np.exp(-tt*decay)
    a=max(1,int(0.006*SR)); e=np.ones(n); e[:a]=np.linspace(0,1,a)**0.5
    return sig*e*amp

def pad(freqs, dur, amp=0.05, rng=None):
    if rng is None: rng=np.random.default_rng(1)
    n=int(dur*SR); tt=np.arange(n)/SR; sig=np.zeros(n)
    for f in freqs:
        for det,g in [(-0.004,0.3),(0.0,0.4),(0.005,0.3)]:
            sig += g*np.sin(2*np.pi*f*(1+det)*tt + rng.uniform(0,6.28))
    sig *= 0.75 + 0.25*np.sin(2*np.pi*0.1*tt+0.4)
    a=int(1.0*SR); r=int(1.5*SR); e=np.ones(n)
    e[:a]=np.linspace(0,1,a)**1.5; e[-r:]=np.linspace(1,0,r)**1.3
    return sig*e*amp

def kick(dur=0.35, amp=0.8, rng=None):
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

def bass_note(freq,dur,amp=0.25):
    n=int(dur*SR); tt=np.arange(n)/SR
    sig=np.sin(2*np.pi*freq*tt)*0.8 + np.sin(2*np.pi*freq*2*tt)*0.25
    sig=np.tanh(sig*1.4)
    a=max(1,int(0.01*SR)); r=max(1,int(0.04*SR)); e=np.ones(n)
    e[:a]=np.linspace(0,1,a); e[-r:]=np.linspace(1,0,r)
    return lowpass(sig,900)*e*amp

def finalize(music, name):
    shape=np.ones(N)
    fi=int(0.6*SR); fo=int(2.5*SR)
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

C4,D4,E4,F4,G4,A4,B4 = -9,-7,-5,-4,-2,0,2
C5,D5,E5,F5,G5,A5,B5,C6 = 3,5,7,8,10,12,14,15

# ---------------- A: Cozy Music Box (nostalgic, warm) ----------------
def make_a():
    rng=np.random.default_rng(11)
    BPM=92.0; BEAT=60/BPM; BAR=BEAT*4
    pad_bus=np.zeros(N); bells_bus=np.zeros(N); bass_bus=np.zeros(N); perc=np.zeros(N)
    CHORDS=[[-9,-5,-2,2],[-12,-9,-5,0],[-16,-12,-9,-5],[-14,-10,-7,-2]] # Cmaj7 Am7 Fmaj7 G
    for bar in range(10):
        t0=bar*BAR; ch=CHORDS[bar%4]
        place(pad_bus, pad([note_hz(s) for s in ch]+[note_hz(ch[0]+12)], BAR*1.15, 0.055, rng), t0)
        place(bass_bus, bass_note(note_hz(ch[0]-12), BAR*0.8, 0.14), t0)
    # soft sleigh on 2 and 4
    for bar in range(10):
        t0=bar*BAR
        place(perc, sleigh(0.2,0.05,rng), t0+1*BEAT)
        place(perc, sleigh(0.2,0.05,rng), t0+3*BEAT)
        place(perc, hat(0.06,0.03,False,rng), t0+0*BEAT)
        place(perc, hat(0.06,0.03,False,rng), t0+2*BEAT)
    # melody
    mel=[(0,E5,1,0.10),(1,G5,1,0.10),(2,A5,1.5,0.11),(3.5,G5,0.5,0.08),
         (4,E5,1,0.09),(5,D5,1,0.08),(6,C5,2,0.11),
         (8,D5,1,0.09),(9,E5,1,0.10),(10,G5,1.5,0.11),(11.5,E5,0.5,0.08),
         (12,D5,1,0.08),(13,C5,1,0.08),(14,D5,2,0.09),
         (16,E5,1,0.10),(17,G5,1,0.10),(18,C6,1.5,0.12),(19.5,B5,0.5,0.09),
         (20,A5,1,0.10),(21,G5,1,0.10),(22,E5,2,0.11),
         (24,F5,1,0.09),(25,E5,1,0.09),(26,D5,1,0.08),(27,C5,1,0.08),
         (28,D5,2,0.09),(30,C5,2,0.10)]
    for b,s,d,a in mel:
        t=b*BEAT
        if t>DUR-0.5: continue
        place(bells_bus, bell(note_hz(s), d*BEAT*1.3, a, 1.0), t)
        if d>=1.0: place(bells_bus, bell(note_hz(s+12), d*BEAT*0.8, a*0.15, 0.8), t+0.01)
    music = pad_bus*1.0 + bells_bus*1.0 + bass_bus*0.8 + perc*0.6
    finalize(music, 'A_cozy_music_box')

# ---------------- B: Festive Pop (upbeat, cheerful) ----------------
def make_b():
    rng=np.random.default_rng(22)
    BPM=118.0; BEAT=60/BPM; BAR=BEAT*4
    drums=np.zeros(N); bass_bus=np.zeros(N); bells_bus=np.zeros(N); pad_bus=np.zeros(N)
    CHORDS=[[-9,-5,-2,3],[-12,-9,-5,0],[-16,-12,-9,0],[-14,-10,-7,-2]]
    BASS_ROOTS=[-21,-24,-28,-26]
    for bar in range(10):
        t0=bar*BAR
        place(drums, kick(0.3,0.8,rng), t0+0*BEAT)
        place(drums, kick(0.26,0.65,rng), t0+2*BEAT)
        if bar%2==1: place(drums, kick(0.2,0.4,rng), t0+2.5*BEAT)
        place(drums, snare(0.2,0.34,rng), t0+1*BEAT)
        place(drums, snare(0.2,0.36,rng), t0+3*BEAT)
        for i in range(8):
            tt=t0+i*BEAT*0.5
            place(drums, hat(0.06,0.09 if i%2==0 else 0.06, True, rng), tt)
            place(drums, sleigh(0.14,0.06 if i%2==1 else 0.03, rng), tt)
    for bar in range(10):
        t0=bar*BAR; root=BASS_ROOTS[bar%4]; fifth=root+7
        pattern=[root,root,fifth,root,root,root,fifth,root]
        for i,p in enumerate(pattern): place(bass_bus, bass_note(note_hz(p), 0.35*BEAT, 0.24), t0+i*BEAT*0.5)
    for bar in range(10):
        t0=bar*BAR; ch=CHORDS[bar%4]
        place(pad_bus, pad([note_hz(s) for s in ch]+[note_hz(ch[0]+12)], BAR*1.05, 0.04, rng), t0)
    mel=[(0,E5,.5,.11),(0.5,E5,.5,.09),(1,G5,.75,.12),(1.75,A5,.25,.08),(2,G5,.5,.10),(2.5,E5,.5,.09),(3,C5,1,.11),
         (4,D5,.5,.10),(4.5,E5,.5,.10),(5,D5,.5,.09),(5.5,C5,.5,.09),(6,D5,1,.10),(7,G4,1,.07),
         (8,E5,.5,.11),(8.5,E5,.5,.09),(9,G5,.75,.12),(9.75,A5,.25,.08),(10,C6,.5,.12),(10.5,B5,.5,.10),(11,A5,1,.11),
         (12,G5,.5,.10),(12.5,A5,.5,.10),(13,G5,.5,.09),(13.5,E5,.5,.09),(14,C5,1.5,.11),
         (16,C5,.5,.10),(16.5,D5,.5,.10),(17,E5,.5,.11),(17.5,G5,.5,.11),(18,A5,.75,.12),(18.75,G5,.25,.09),(19,E5,1,.10),
         (20,G5,.5,.11),(20.5,A5,.5,.10),(21,C6,1,.12),(22,G5,.5,.10),(22.5,E5,.5,.09),(23,C5,1.5,.11)]
    for b,s,d,a in mel:
        t=b*BEAT
        if t>DUR-0.5: continue
        place(bells_bus, bell(note_hz(s), d*BEAT*1.2, a, 1.1), t)
        if d>=0.75: place(bells_bus, bell(note_hz(s+12), d*BEAT*0.7, a*0.15,0.8), t+0.005)
    music = drums*0.85 + bass_bus*0.9 + pad_bus*0.9 + bells_bus*1.0
    finalize(music, 'B_festive_pop')

# ---------------- C: Cinematic Winter (emotional, building) ----------------
def make_c():
    rng=np.random.default_rng(33)
    BPM=100.0; BEAT=60/BPM; BAR=BEAT*4
    pad_bus=np.zeros(N); bells_bus=np.zeros(N); bass_bus=np.zeros(N); perc=np.zeros(N)
    CHORDS=[[-12,-9,-5,0],[-16,-12,-9,-5],[-9,-5,-2,2],[-14,-10,-7,-2]] # Am F C G
    for bar in range(10):
        t0=bar*BAR; ch=CHORDS[bar%4]
        place(pad_bus, pad([note_hz(s) for s in ch]+[note_hz(ch[0]+12), note_hz(ch[2]+12)], BAR*1.2, 0.06, rng), t0)
        place(bass_bus, bass_note(note_hz(ch[0]-12), BAR*0.9, 0.18), t0)
        place(bass_bus, bass_note(note_hz(ch[0]-12), BEAT*0.8, 0.10), t0+2*BEAT)
    # soft pulse
    for bar in range(10):
        t0=bar*BAR
        for i in range(4):
            place(perc, sleigh(0.18,0.04,rng), t0+i*BEAT)
        place(perc, kick(0.25,0.35,rng), t0)
        place(perc, kick(0.25,0.25,rng), t0+2*BEAT)
    # melody - longer, soaring
    mel=[(0,A4,1.5,0.09),(1.5,B4,0.5,0.07),(2,C5,2,0.10),
         (4,E5,1.5,0.11),(5.5,D5,0.5,0.08),(6,C5,2,0.10),
         (8,D5,1,0.09),(9,E5,1,0.10),(10,G5,2,0.12),
         (12,E5,1,0.10),(13,D5,1,0.09),(14,C5,2,0.10),
         (16,A5,1.5,0.11),(17.5,G5,0.5,0.09),(18,E5,2,0.11),
         (20,D5,1,0.09),(21,E5,1,0.10),(22,C5,2,0.10),
         (24,G5,1,0.10),(25,A5,1,0.10),(26,C6,2,0.12),
         (28,A5,1,0.10),(29,G5,1,0.09),(30,E5,2,0.11)]
    for b,s,d,a in mel:
        t=b*BEAT
        if t>DUR-0.5: continue
        place(bells_bus, bell(note_hz(s), d*BEAT*1.5, a, 1.0), t)
        place(bells_bus, bell(note_hz(s+12), d*BEAT*0.9, a*0.12, 0.8), t+0.01)
    music = pad_bus*1.1 + bells_bus*1.0 + bass_bus*0.75 + perc*0.45
    finalize(music, 'C_cinematic_winter')

if __name__ == '__main__':
    os.makedirs(os.path.join(HERE,'out/samples'), exist_ok=True)
    make_a(); make_b(); make_c()
    print('done')
