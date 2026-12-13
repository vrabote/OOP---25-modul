#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TikTok vertical video v2: "Помните это чувство?" / "Remember that feeling?"
Energetic cut, camera moves INSIDE the interiors (push-in to painting / pull-back),
large bilingual text. 1080x1920, 30fps.
"""

import math, os, subprocess, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 30
FFMPEG = shutil.which("ffmpeg") or "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"

WHITE = (255, 252, 246)
FROST = (200, 228, 248)
AMBER = (255, 190, 110)
DIM   = (215, 228, 238)
INK   = (8, 14, 24)

FONTS = {
    "display": os.path.join(HERE, "fonts", "display.ttf"),
    "head":    os.path.join(HERE, "fonts", "head.ttf"),
    "body":    os.path.join(HERE, "fonts", "body.ttf"),
    "body6":   os.path.join(HERE, "fonts", "body6.ttf"),
}
_font_cache = {}
def font(key, size):
    size = int(round(size))
    k = (key, size)
    if k not in _font_cache:
        from PIL import ImageFont
        _font_cache[k] = ImageFont.truetype(FONTS[key], size)
    return _font_cache[k]

def clamp(v, lo, hi): return lo if v < lo else (hi if v > hi else v)
def lerp(a,b,t): return a + (b-a)*t
def smoothstep(x):
    x = clamp(x,0.0,1.0); return x*x*(3-2*x)
def ease_out(x):
    x = clamp(x,0.0,1.0); return 1 - (1-x)**2.6
def ease_inout(x):
    x = clamp(x,0.0,1.0)
    return 4*x*x*x if x < 0.5 else 1 - (-2*x+2)**3/2

# ---------------- typography ----------------
def parse_runs(line):
    parts = line.split("~")
    out = []
    for i,p in enumerate(parts):
        if p: out.append((p, i%2==1))
    return out

def line_tokens(line):
    chars = []
    for run, acc in parse_runs(line):
        for ch in run: chars.append((ch, acc))
    words, cur = [], []
    for ch, acc in chars:
        if ch == " ":
            if cur: words.append(cur); cur=[]
        else:
            cur.append((ch,acc))
    if cur: words.append(cur)
    return words

def word_width(tokens, fnt, tracking):
    return sum(fnt.getlength(ch) for ch,_ in tokens) + tracking*max(0,len(tokens)-1)

def line_width(line, fnt, tracking):
    toks = line_tokens(line)
    if not toks: return 0
    return sum(word_width(w,fnt,tracking) for w in toks) + fnt.getlength(" ")*max(0,len(toks)-1)

def draw_line(draw, line, fnt, x_center, y_base, tracking, alpha, color, acc_color, stroke_w, stroke_a):
    tokens = line_tokens(line)
    if not tokens: return
    width = sum(word_width(w,fnt,tracking) for w in tokens) + fnt.getlength(" ")*max(0,len(tokens)-1)
    x = x_center - width/2
    for w in tokens:
        i=0; n=len(w)
        while i < n:
            acc = w[i][1]; j=i; seg=""
            while j < n and w[j][1]==acc:
                seg += w[j][0]; j+=1
            col = acc_color if acc else color
            draw.text((x,y_base), seg, font=fnt,
                      fill=(col[0],col[1],col[2],int(alpha*255)), anchor="ls",
                      stroke_width=stroke_w,
                      stroke_fill=(INK[0],INK[1],INK[2],int(alpha*stroke_a)))
            x += fnt.getlength(seg) + tracking*len(seg)
            i=j
        x += fnt.getlength(" ")

def draw_bilingual_block(draw, t, spec):
    t_in, t_out = spec["t_in"], spec["t_out"]
    if t < t_in or t > t_out: return
    a = 1.0
    fin = spec.get("fin", 0.28)
    fout = spec.get("fout", 0.28)
    if t < t_in+fin: a = smoothstep((t-t_in)/fin)
    if t > t_out-fout: a *= smoothstep((t_out-t)/fout)
    if a <= 0.01: return
    cx = spec.get("x", W/2)
    y = spec["y"]
    ru_lines = spec.get("ru", [])
    en_lines = spec.get("en", [])
    ru_font_key = spec.get("ru_font","body")
    ru_size = spec.get("ru_size", 86)
    en_font_key = spec.get("en_font","body6")
    en_size = spec.get("en_size", 46)
    ru_tracking = spec.get("ru_tracking",0)
    en_tracking = spec.get("en_tracking",0)
    ru_gap = spec.get("ru_gap", 12)
    en_gap = spec.get("en_gap", 8)
    lang_gap = spec.get("lang_gap", 22)
    ru_lh = spec.get("ru_lh", 1.05)
    en_lh = spec.get("en_lh", 1.05)

    ru_heights=[]
    for line in ru_lines:
        fnt=font(ru_font_key,ru_size); asc,desc=fnt.getmetrics()
        ru_heights.append((asc+desc)*ru_lh)
    en_heights=[]
    for line in en_lines:
        fnt=font(en_font_key,en_size); asc,desc=fnt.getmetrics()
        en_heights.append((asc+desc)*en_lh)

    for idx,line in enumerate(ru_lines):
        fnt=font(ru_font_key,ru_size); asc,desc=fnt.getmetrics()
        local = (t - t_in) - idx*spec.get("stagger",0.10)
        la = smoothstep(local/0.22) if local>0 else 0.0
        if la > 0.001:
            dy = (1-ease_out(local/0.28))*22 if local>0 else 22
            sw = max(2, ru_size//22)
            draw_line(draw,line,fnt,cx, y + asc*ru_lh + dy, ru_tracking, a*la,
                      spec.get("ru_color",WHITE), spec.get("acc",AMBER), sw, 0.60)
        y += ru_heights[idx] + (ru_gap if idx < len(ru_lines)-1 else 0)

    if en_lines:
        y += lang_gap
        for idx,line in enumerate(en_lines):
            fnt=font(en_font_key,en_size); asc,desc=fnt.getmetrics()
            local = (t - t_in) - 0.12 - idx*spec.get("stagger",0.10)*0.8
            la = smoothstep(local/0.22) if local>0 else 0.0
            if la > 0.001:
                dy = (1-ease_out(local/0.28))*14 if local>0 else 14
                sw = max(1, en_size//22)
                draw_line(draw,line,fnt,cx, y + asc*en_lh + dy, en_tracking, a*la*spec.get("en_alpha",0.88),
                          spec.get("en_color",FROST), spec.get("acc",AMBER), sw, 0.50)
            y += en_heights[idx] + (en_gap if idx < len(en_lines)-1 else 0)

def measure_bilingual(spec):
    ru_lines=spec.get("ru",[]); en_lines=spec.get("en",[])
    ru_font_key=spec.get("ru_font","body"); ru_size=spec.get("ru_size",86)
    en_font_key=spec.get("en_font","body6"); en_size=spec.get("en_size",46)
    ru_tracking=spec.get("ru_tracking",0); en_tracking=spec.get("en_tracking",0)
    ru_gap=spec.get("ru_gap",12); en_gap=spec.get("en_gap",8); lang_gap=spec.get("lang_gap",22)
    ru_lh=spec.get("ru_lh",1.05); en_lh=spec.get("en_lh",1.05)
    total_h=0; max_w=0
    for i,line in enumerate(ru_lines):
        fnt=font(ru_font_key,ru_size); asc,desc=fnt.getmetrics()
        total_h += (asc+desc)*ru_lh
        max_w=max(max_w,line_width(line,fnt,ru_tracking))
        if i < len(ru_lines)-1: total_h += ru_gap
    if en_lines and ru_lines: total_h += lang_gap
    for i,line in enumerate(en_lines):
        fnt=font(en_font_key,en_size); asc,desc=fnt.getmetrics()
        total_h += (asc+desc)*en_lh
        max_w=max(max_w,line_width(line,fnt,en_tracking))
        if i < len(en_lines)-1: total_h += en_gap
    return max_w,total_h

def make_scrim(w,h,alpha):
    pad = int(clamp(max(w,h)*0.25, 70, 260))
    iw,ih = int(w+120), int(h+90)
    lw,lh = iw+pad*2, ih+pad*2
    layer = Image.new("L",(lw,lh),0)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((pad,pad,pad+iw,pad+ih), radius=int(ih*0.32), fill=int(255*alpha))
    blur = max(34, pad//2)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA",(lw,lh),(6,12,20,0))
    out.putalpha(layer)
    return out

# ---------------- image loading ----------------
def enhance_interior(img):
    img = ImageEnhance.Contrast(img).enhance(1.03)
    img = ImageEnhance.Color(img).enhance(1.04)
    img = ImageEnhance.Sharpness(img).enhance(1.10)
    # slight warmth
    r,g,b = img.split()
    r = r.point(lambda v: clamp(v*1.01, 0, 255))
    b = b.point(lambda v: clamp(v*0.99, 0, 255))
    return Image.merge("RGB",(r,g,b))

def prepare_interior(path):
    img = Image.open(path).convert("RGB")
    img = enhance_interior(img)
    # Upscale 2x for zoom headroom (LANCZOS + sharpen)
    w,h = img.size
    img = img.resize((w*2, h*2), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=1.2, percent=70, threshold=2))
    return img

def crop_zoom(img, out_w, out_h, zoom=1.0, focus_x=0.5, focus_y=0.5):
    sw, sh = img.size
    out_aspect = out_w / out_h
    base_w = sw
    base_h = sw / out_aspect
    if base_h > sh:
        base_h = sh
        base_w = sh * out_aspect
    cw = base_w / zoom
    ch = base_h / zoom
    cx = sw * focus_x
    cy = sh * focus_y
    x0 = clamp(cx - cw/2, 0, sw - cw)
    y0 = clamp(cy - ch/2, 0, sh - ch)
    box = (x0, y0, x0+cw, y0+ch)
    crop = img.resize((out_w, out_h), Image.LANCZOS, box=box)
    # extra sharpen when zooming hard
    scale_factor = out_w / cw
    if scale_factor > 1.2:
        crop = crop.filter(ImageFilter.UnsharpMask(radius=0.8, percent=40, threshold=2))
    return crop

# ---------------- overlays ----------------
def make_vignette(strength=0.75):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W/2) / (W/2)
    ny = (yy - H/2) / (H/2)
    r = np.sqrt(nx*nx*0.75 + ny*ny*1.0)
    vig = np.clip((r - 0.45) / 0.95, 0, 1) ** 1.6
    top = np.clip((520 - yy) / 520.0, 0, 1) ** 1.5 * 0.25
    bot = np.clip((yy - (H - 780)) / 780.0, 0, 1) ** 1.25 * 0.65
    dark = np.clip((vig * 0.45 + top * 0.30 + bot) * strength, 0, 0.90)
    ov = np.zeros((H,W,4), np.uint8)
    ov[...,0:3] = (8,12,20)
    ov[...,3] = (dark*255).astype(np.uint8)
    return Image.fromarray(ov,"RGBA")

def make_grain():
    rng = np.random.default_rng(2026)
    n = rng.normal(0,1,(H//2,W//2)).astype(np.float32)
    n = np.repeat(np.repeat(n,2,axis=0),2,axis=1)
    g = np.zeros((H,W,4), np.uint8); g[...,0:3]=255
    g[...,3] = (np.clip(n*8,0,255)).astype(np.uint8)
    gn = np.zeros((H,W,4), np.uint8)
    gn[...,3] = (np.clip(-n*10,0,255)).astype(np.uint8)
    return Image.alpha_composite(Image.fromarray(gn,"RGBA"), Image.fromarray(g,"RGBA"))

# ---------------- scenes ----------------
# Camera moves: zoom in interior toward the painting and back.
# focus point for painting in interior1: (0.50, 0.33) ; full room (0.50, 0.52)
# focus point for painting in interior2: (0.50, 0.35) ; full room (0.50, 0.52)

SCENES = [
    dict(
        name="s1_hook",
        src="interior1",
        dur=3.8,
        cam=[(0.0, 1.00, 0.50, 0.52), (1.0, 1.45, 0.50, 0.34)],
        vig=0.78,
    ),
    dict(
        name="s2_cheeks",
        src="interior1",
        dur=4.0,
        cam=[(0.0, 1.45, 0.50, 0.34), (1.0, 1.02, 0.50, 0.52)],
        vig=0.72,
    ),
    dict(
        name="s3_speed",
        src="interior2",
        dur=4.2,
        cam=[(0.0, 1.00, 0.50, 0.52), (1.0, 1.45, 0.50, 0.35)],
        vig=0.80,
    ),
    dict(
        name="s4_beautiful",
        src="interior2",
        dur=4.0,
        cam=[(0.0, 1.42, 0.50, 0.35), (1.0, 1.00, 0.50, 0.52)],
        vig=0.72,
    ),
    dict(
        name="s5_question",
        src="interior1",
        dur=3.8,
        cam=[(0.0, 1.02, 0.50, 0.50), (1.0, 1.45, 0.50, 0.34)],
        vig=0.80,
    ),
    dict(
        name="s6_ornot",
        src="interior2",
        dur=3.0,
        cam=[(0.0, 1.40, 0.50, 0.36), (1.0, 1.05, 0.50, 0.50)],
        vig=0.72,
    ),
    dict(
        name="s7_winter",
        src="interior1",
        dur=3.8,
        cam=[(0.0, 1.00, 0.50, 0.52), (1.0, 1.42, 0.50, 0.34)],
        vig=0.76,
    ),
    dict(
        name="s8_ending",
        src="interior2",
        dur=4.6,
        cam=[(0.0, 1.05, 0.50, 0.50), (1.0, 1.38, 0.50, 0.36)],
        vig=0.82,
    ),
]

def cam_at(keys, p):
    if p <= keys[0][0]: return keys[0][1], keys[0][2], keys[0][3]
    for a,b in zip(keys, keys[1:]):
        if p <= b[0]:
            t = ease_inout((p-a[0]) / max(1e-6, b[0]-a[0]))
            return lerp(a[1],b[1],t), lerp(a[2],b[2],t), lerp(a[3],b[3],t)
    return keys[-1][1], keys[-1][2], keys[-1][3]

# ---------------- text ----------------
# Larger text for TikTok/Reels. Bilingual (RU+EN) shown simultaneously.
TEXT = {
    0: [
        dict(t_in=0.30, t_out=3.45,
             y=1180,
             ru=["Помните это", "~чувство~?"],
             en=["Remember that feeling?"],
             ru_font="body", ru_size=96, en_font="body6", en_size=50,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=8, lang_gap=26, stagger=0.10),
    ],
    1: [
        dict(t_in=0.25, t_out=3.65,
             y=940,
             ru=["Когда мороз", "щиплет щёки,", "ветер развевает", "волосы,"],
             en=["When frost bites your cheeks,", "and the wind plays with your hair,"],
             ru_font="body6", ru_size=78, en_font="body6", en_size=42,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=8, en_gap=8, lang_gap=24, stagger=0.12),
    ],
    2: [
        dict(t_in=0.25, t_out=3.85,
             y=920,
             ru=["а ты летишь", "с горки так быстро,", "что кажется —", "~сейчас взлетишь!~"],
             en=["and you're flying downhill so fast", "you think you'll catch air any second!"],
             ru_font="body6", ru_size=74, en_font="body6", en_size=40,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=8, en_gap=8, lang_gap=24, stagger=0.10),
    ],
    3: [
        dict(t_in=0.25, t_out=3.65,
             y=940,
             ru=["Только зима,", "снег, друзья", "и ощущение, что", "~жизнь прекрасна!~"],
             en=["Just winter, snow, friends —", "and that feeling that life is beautiful!"],
             ru_font="body6", ru_size=74, en_font="body6", en_size=40,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=8, en_gap=8, lang_gap=24, stagger=0.10),
    ],
    4: [
        dict(t_in=0.25, t_out=3.45,
             y=940,
             ru=["Интересно,", "в какой момент мы", "перестали ~радоваться~", "~простым вещам?~"],
             en=["When did we stop", "finding joy in simple things?"],
             ru_font="body6", ru_size=72, en_font="body6", en_size=40,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=8, en_gap=8, lang_gap=24, stagger=0.10),
    ],
    5: [
        dict(t_in=0.20, t_out=2.7,
             y=1260,
             ru=["Или ~не перестали?~)"],
             en=["Or did we?)"],
             ru_font="body", ru_size=92, en_font="body6", en_size=50,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, lang_gap=24, stagger=0.0),
    ],
    6: [
        dict(t_in=0.25, t_out=3.45,
             y=1060,
             ru=["И всё-таки", "~прокатимся~", "этой зимой?"],
             en=["So... shall we go sledding", "this winter?"],
             ru_font="body", ru_size=90, en_font="body6", en_size=46,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, en_gap=8, lang_gap=24, stagger=0.12),
    ],
    7: [
        dict(t_in=0.45, t_out=4.25,
             y=1040,
             ru=["моя новая работа"],
             en=["my new work"],
             ru_font="head", ru_size=44, en_font="body6", en_size=32,
             ru_color=(225,236,245), en_color=(180,206,226), acc=AMBER,
             ru_gap=8, lang_gap=10, stagger=0.0, en_alpha=0.82,
             fin=0.40, fout=0.6),
        dict(t_in=0.80, t_out=4.25,
             y=1210,
             ru=["~«Санки»~"],
             en=["“Sledge”"],
             ru_font="display", ru_size=108, en_font="body6", en_size=44,
             ru_color=WHITE, en_color=(214,232,246), acc=AMBER,
             ru_gap=8, lang_gap=16, stagger=0.0, en_alpha=0.88,
             fin=0.40, fout=0.6),
        dict(t_in=1.15, t_out=4.25,
             y=1455,
             ru=["холст, масло"],
             en=["oil on canvas"],
             ru_font="body6", ru_size=40, en_font="body6", en_size=32,
             ru_color=(220,232,242), en_color=(175,200,220), acc=AMBER,
             ru_gap=8, lang_gap=10, stagger=0.0, en_alpha=0.78,
             fin=0.40, fout=0.6),
    ],
}

# ---------------- render ----------------
def render_scene_frame(sources, scene, local_t, global_t):
    src = sources[scene["src"]]
    p = local_t / max(0.001, scene["dur"])
    zoom, fx, fy = cam_at(scene["cam"], p)
    # tiny handheld drift
    drift_x = math.sin(global_t * 0.6 + 1.1) * 0.0015
    drift_y = math.cos(global_t * 0.5 + 0.7) * 0.001
    frame = crop_zoom(src, W, H, zoom=zoom, focus_x=fx+drift_x, focus_y=fy+drift_y)
    return frame.convert("RGBA")

def vignette_cache():
    strengths = sorted(set(round(s.get("vig",0.75)*20)/20 for s in SCENES))
    return {st: make_vignette(st) for st in strengths}

def get_vig(cache, strength):
    k = round(strength*20)/20
    if k not in cache: cache[k] = make_vignette(k)
    return cache[k]

def composite_text(frame, scene_idx, local_t):
    specs = TEXT.get(scene_idx, [])
    if not specs: return frame
    # scrims
    for spec in specs:
        if local_t < spec["t_in"] or local_t > spec["t_out"]:
            continue
        a = 1.0
        fin = spec.get("fin", 0.28); fout = spec.get("fout", 0.28)
        if local_t < spec["t_in"] + fin: a = smoothstep((local_t - spec["t_in"]) / fin)
        if local_t > spec["t_out"] - fout: a *= smoothstep((spec["t_out"] - local_t) / fout)
        if a <= 0.01: continue
        mw,mh = measure_bilingual(spec)
        scrim = make_scrim(mw, mh, 0.34 * a)
        sx = int(W/2 - scrim.width/2)
        sy = int(spec["y"] - 45 - (scrim.height - (mh + 90))/2)
        frame.alpha_composite(scrim, (sx,sy))

    txt = Image.new("RGBA",(W,H),(0,0,0,0))
    d = ImageDraw.Draw(txt)
    for spec in specs:
        draw_bilingual_block(d, local_t, spec)

    shadow = txt.filter(ImageFilter.GaussianBlur(10))
    sh_alpha = shadow.split()[3].point(lambda v: int(v*0.78))
    shadow = Image.merge("RGBA", [Image.new("L",(W,H),6), Image.new("L",(W,H),12), Image.new("L",(W,H),22), sh_alpha])
    frame.alpha_composite(shadow,(0,7))
    frame.alpha_composite(txt)
    return frame


def main():
    os.makedirs(os.path.join(HERE,"out"), exist_ok=True)
    print("[render] loading sources...", flush=True)
    sources = {
        "interior1": prepare_interior(os.path.join(HERE, "interior1.jpg")),
        "interior2": prepare_interior(os.path.join(HERE, "interior2.jpg")),
    }
    for k,v in sources.items():
        print(f"  {k}: {v.size}", flush=True)

    vigs = vignette_cache()
    grain = make_grain()

    total = sum(s["dur"] for s in SCENES)
    n_frames = int(round(total * FPS))
    starts=[]; acc=0.0
    for s in SCENES:
        starts.append(acc); acc+=s["dur"]
    print(f"[render] {n_frames} frames, {total:.2f}s, {len(SCENES)} scenes", flush=True)

    out_path = os.path.join(HERE, "out", "silent.mp4")
    cmd = [FFMPEG,"-y","-loglevel","error",
           "-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
           "-c:v","libx264","-preset","slow","-crf","18",
           "-pix_fmt","yuv420p","-movflags","+faststart", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    fade_dur = 0.38
    last_pct = -1

    for fi in range(n_frames):
        t = fi / FPS
        idx = 0
        for i,st in enumerate(starts):
            if t >= st: idx = i
        local = t - starts[idx]
        scene = SCENES[idx]

        frame = render_scene_frame(sources, scene, local, t)

        # cross-dissolve
        if idx > 0 and local < fade_dur:
            prev = SCENES[idx-1]
            prev_local = prev["dur"] - (fade_dur - local) * 0.35
            prev_local = clamp(prev_local, 0, prev["dur"])
            prev_frame = render_scene_frame(sources, prev, prev_local, t)
            a = smoothstep(local / fade_dur)
            frame = Image.blend(prev_frame, frame, a)

        frame.alpha_composite(get_vig(vigs, scene.get("vig",0.75)))
        frame.alpha_composite(grain)
        frame = composite_text(frame, idx, local)

        # global fades
        fade_in = 0.5
        fade_out = 0.9
        ag = 1.0
        if t < fade_in: ag = smoothstep(t/fade_in)
        remain = total - t
        if remain < fade_out: ag *= smoothstep(remain/fade_out)
        rgb = frame.convert("RGB")
        if ag < 0.999:
            rgb = Image.blend(Image.new("RGB",(W,H),(0,0,0)), rgb, ag)

        proc.stdin.write(rgb.tobytes())

        pct = int(100 * fi / n_frames)
        if pct != last_pct and pct % 5 == 0:
            print(f"[render] {pct}%", flush=True)
            last_pct = pct

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg failed with code {rc}")
    print(f"[render] done -> {out_path}", flush=True)

    # cover
    cover_t = starts[-1] + 2.0
    cidx = len(SCENES)-1
    clocal = cover_t - starts[cidx]
    cf = render_scene_frame(sources, SCENES[cidx], clocal, cover_t)
    cf.alpha_composite(get_vig(vigs, SCENES[cidx].get("vig",0.75)))
    cf.alpha_composite(grain)
    cf = composite_text(cf, cidx, clocal)
    cf.convert("RGB").save(os.path.join(HERE,"out","cover.jpg"), quality=94)
    print("[render] cover saved", flush=True)

if __name__ == "__main__":
    main()
