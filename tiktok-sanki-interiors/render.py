#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TikTok vertical video: "Помните это чувство?" / "Remember that feeling?"
Painting "Санки" shown in two interiors + close-ups of the artwork.

Output: 1080x1920, 30 fps, H.264 (silent) -> muxed with music by build.sh
"""

import math
import os
import subprocess
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 30

FFMPEG = shutil.which("ffmpeg") or "/usr/local/lib/python3.11/dist-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"

# ----------------------------------------------------------------- palette --
WHITE = (255, 252, 246)
CREAM = (245, 236, 220)
FROST = (196, 228, 248)
AMBER = (255, 190, 120)
SOFT  = (228, 236, 244)
DIM   = (210, 225, 238)
INK = (10, 18, 30)

FONTS = {
    "display": os.path.join(HERE, "fonts", "display.ttf"),   # Unbounded 700
    "head":    os.path.join(HERE, "fonts", "head.ttf"),      # Oswald 700
    "body":    os.path.join(HERE, "fonts", "body.ttf"),      # Montserrat 700
    "body6":   os.path.join(HERE, "fonts", "body6.ttf"),     # Montserrat 600
}
_font_cache = {}

def font(key, size):
    size = int(round(size))
    k = (key, size)
    if k not in _font_cache:
        from PIL import ImageFont
        _font_cache[k] = ImageFont.truetype(FONTS[key], size)
    return _font_cache[k]

# ------------------------------------------------------------------ utils ---
def clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)

def smoothstep(x):
    x = clamp(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)

def ease_out(x):
    x = clamp(x, 0.0, 1.0)
    return 1 - (1 - x) ** 2.4

def lerp(a, b, t):
    return a + (b - a) * t

# -------------------------------------------------------------- typography --
def parse_runs(line):
    # ~word~ marks accent (amber)
    parts = line.split("~")
    out = []
    for i, p in enumerate(parts):
        if p:
            out.append((p, i % 2 == 1))
    return out

def line_tokens(line):
    chars = []
    for run, acc in parse_runs(line):
        for ch in run:
            chars.append((ch, acc))
    words, cur = [], []
    for ch, acc in chars:
        if ch == " ":
            if cur:
                words.append(cur); cur = []
        else:
            cur.append((ch, acc))
    if cur:
        words.append(cur)
    return words

def word_width(tokens, fnt, tracking):
    return sum(fnt.getlength(ch) for ch, _ in tokens) + tracking * max(0, len(tokens) - 1)

def line_width(line, fnt, tracking):
    tokens = line_tokens(line)
    if not tokens:
        return 0
    return sum(word_width(w, fnt, tracking) for w in tokens) + fnt.getlength(" ") * max(0, len(tokens)-1)

def draw_line(draw, line, fnt, x_center, y_base, tracking, alpha, color, acc_color, stroke_w, stroke_a):
    tokens = line_tokens(line)
    if not tokens:
        return
    width = sum(word_width(w, fnt, tracking) for w in tokens) + fnt.getlength(" ") * max(0, len(tokens)-1)
    x = x_center - width / 2
    for w in tokens:
        i = 0
        n = len(w)
        while i < n:
            acc = w[i][1]
            j = i
            seg = ""
            while j < n and w[j][1] == acc:
                seg += w[j][0]
                j += 1
            col = acc_color if acc else color
            draw.text(
                (x, y_base), seg, font=fnt,
                fill=(col[0], col[1], col[2], int(alpha * 255)),
                anchor="ls",
                stroke_width=stroke_w,
                stroke_fill=(INK[0], INK[1], INK[2], int(alpha * stroke_a)),
            )
            x += fnt.getlength(seg) + tracking * len(seg)
            i = j
        x += fnt.getlength(" ")

def draw_bilingual_block(draw, t, spec):
    """Draw a bilingual block: Russian lines (bigger) + English lines (smaller) simultaneously."""
    t_in = spec["t_in"]
    t_out = spec["t_out"]
    if t < t_in or t > t_out:
        return
    a = 1.0
    fin = spec.get("fin", 0.35)
    fout = spec.get("fout", 0.35)
    if t < t_in + fin:
        a = smoothstep((t - t_in) / fin)
    if t > t_out - fout:
        a *= smoothstep((t_out - t) / fout)
    if a <= 0.01:
        return

    cx = spec.get("x", W/2)
    y = spec["y"]  # top of block
    ru_lines = spec.get("ru", [])
    en_lines = spec.get("en", [])

    ru_font_key = spec.get("ru_font", "body")
    ru_size = spec.get("ru_size", 62)
    en_font_key = spec.get("en_font", "body6")
    en_size = spec.get("en_size", 34)
    ru_tracking = spec.get("ru_tracking", 0)
    en_tracking = spec.get("en_tracking", 0)
    ru_gap = spec.get("ru_gap", 10)
    en_gap = spec.get("en_gap", 6)
    lang_gap = spec.get("lang_gap", 18)

    ru_heights = []
    for line in ru_lines:
        fnt = font(ru_font_key, ru_size)
        asc, desc = fnt.getmetrics()
        ru_heights.append((asc + desc) * spec.get("ru_lh", 1.05))
    en_heights = []
    for line in en_lines:
        fnt = font(en_font_key, en_size)
        asc, desc = fnt.getmetrics()
        en_heights.append((asc + desc) * spec.get("en_lh", 1.05))

    # draw RU
    for idx, line in enumerate(ru_lines):
        fnt = font(ru_font_key, ru_size)
        asc, desc = fnt.getmetrics()
        local = (t - t_in) - idx * spec.get("stagger", 0.12)
        la = smoothstep(local / 0.28) if local > 0 else 0.0
        if la > 0.001:
            dy = (1 - ease_out(local / 0.35)) * 18 if local > 0 else 18
            draw_line(draw, line, fnt, cx, y + asc*spec.get("ru_lh",1.05) + dy,
                      ru_tracking, a*la, spec.get("ru_color", WHITE), spec.get("acc", AMBER),
                      max(1, ru_size//28), 0.55)
        y += ru_heights[idx] + (ru_gap if idx < len(ru_lines)-1 else 0)

    # draw EN
    if en_lines:
        y += lang_gap
        for idx, line in enumerate(en_lines):
            fnt = font(en_font_key, en_size)
            asc, desc = fnt.getmetrics()
            local = (t - t_in) - 0.15 - idx * spec.get("stagger", 0.12) * 0.8
            la = smoothstep(local / 0.28) if local > 0 else 0.0
            if la > 0.001:
                dy = (1 - ease_out(local / 0.35)) * 12 if local > 0 else 12
                draw_line(draw, line, fnt, cx, y + asc*spec.get("en_lh",1.05) + dy,
                          en_tracking, a*la*spec.get("en_alpha", 0.82), spec.get("en_color", FROST), spec.get("acc", AMBER),
                          max(1, en_size//30), 0.45)
            y += en_heights[idx] + (en_gap if idx < len(en_lines)-1 else 0)

def measure_bilingual(spec):
    ru_lines = spec.get("ru", [])
    en_lines = spec.get("en", [])
    ru_font_key = spec.get("ru_font", "body")
    ru_size = spec.get("ru_size", 62)
    en_font_key = spec.get("en_font", "body6")
    en_size = spec.get("en_size", 34)
    ru_tracking = spec.get("ru_tracking", 0)
    en_tracking = spec.get("en_tracking", 0)
    ru_gap = spec.get("ru_gap", 10)
    en_gap = spec.get("en_gap", 6)
    lang_gap = spec.get("lang_gap", 18)

    total_h = 0
    max_w = 0
    for i, line in enumerate(ru_lines):
        fnt = font(ru_font_key, ru_size)
        asc, desc = fnt.getmetrics()
        total_h += (asc + desc) * spec.get("ru_lh", 1.05)
        max_w = max(max_w, line_width(line, fnt, ru_tracking))
        if i < len(ru_lines)-1: total_h += ru_gap
    if en_lines and ru_lines:
        total_h += lang_gap
    for i, line in enumerate(en_lines):
        fnt = font(en_font_key, en_size)
        asc, desc = fnt.getmetrics()
        total_h += (asc + desc) * spec.get("en_lh", 1.05)
        max_w = max(max_w, line_width(line, fnt, en_tracking))
        if i < len(en_lines)-1: total_h += en_gap
    return max_w, total_h

def make_scrim(w, h, alpha):
    pad = int(clamp(max(w, h) * 0.28, 70, 240))
    iw, ih = int(w + 100), int(h + 80)
    lw, lh = iw + pad*2, ih + pad*2
    layer = Image.new("L", (lw, lh), 0)
    d = ImageDraw.Draw(layer)
    d.rounded_rectangle((pad, pad, pad+iw, pad+ih), radius=int(ih*0.35), fill=int(255*alpha))
    blur = max(30, pad//2)
    layer = layer.filter(ImageFilter.GaussianBlur(blur))
    out = Image.new("RGBA", (lw, lh), (6, 12, 20, 0))
    out.putalpha(layer)
    return out

# ----------------------------------------------------------- image loading --
def enhance_painting(img):
    img = ImageEnhance.Contrast(img).enhance(1.04)
    img = ImageEnhance.Color(img).enhance(1.02)
    img = ImageEnhance.Brightness(img).enhance(1.01)
    r, g, b = img.split()
    r = r.point(lambda v: clamp(v * 1.02, 0, 255))
    b = b.point(lambda v: clamp(v * 0.985, 0, 255))
    return Image.merge("RGB", (r, g, b))

def enhance_interior(img):
    img = ImageEnhance.Contrast(img).enhance(1.03)
    img = ImageEnhance.Color(img).enhance(1.03)
    img = ImageEnhance.Sharpness(img).enhance(1.10)
    return img

def crop_zoom(img, out_w, out_h, zoom=1.0, focus_x=0.5, focus_y=0.5):
    """
    Crop img to fill out_w/out_h at given zoom and focus, then resize.
    zoom=1.0 = cover-fit. zoom>1 = zoom in.
    focus_x/y in 0..1 relative to source image.
    """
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
    x0 = cx - cw / 2
    y0 = cy - ch / 2
    x0 = clamp(x0, 0, sw - cw)
    y0 = clamp(y0, 0, sh - ch)
    box = (x0, y0, x0 + cw, y0 + ch)
    crop = img.resize((out_w, out_h), Image.LANCZOS, box=box)
    # If we upscaled a lot (small source), add a touch of sharpening
    scale_factor = out_w / cw
    if scale_factor > 1.6:
        crop = crop.filter(ImageFilter.UnsharpMask(radius=1.0, percent=55, threshold=2))
    return crop

# -------------------------------------------------------------- overlays ----
def make_vignette(strength=0.75):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W/2) / (W/2)
    ny = (yy - H/2) / (H/2)
    r = np.sqrt(nx*nx*0.75 + ny*ny*1.0)
    vig = np.clip((r - 0.45) / 0.95, 0, 1) ** 1.6
    top = np.clip((560 - yy) / 560.0, 0, 1) ** 1.5 * 0.28
    bot = np.clip((yy - (H - 760)) / 760.0, 0, 1) ** 1.3 * 0.62
    dark = np.clip((vig * 0.50 + top * 0.35 + bot) * strength, 0, 0.90)
    ov = np.zeros((H, W, 4), np.uint8)
    ov[..., 0:3] = (8, 12, 20)
    ov[..., 3] = (dark * 255).astype(np.uint8)
    return Image.fromarray(ov, "RGBA")

def make_grain():
    rng = np.random.default_rng(2026)
    n = rng.normal(0, 1, (H//2, W//2)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)
    g = np.zeros((H, W, 4), np.uint8)
    g[..., 0:3] = 255
    g[..., 3] = (np.clip(n * 9, 0, 255)).astype(np.uint8)
    gn = np.zeros((H, W, 4), np.uint8)
    gn[..., 3] = (np.clip(-n * 11, 0, 255)).astype(np.uint8)
    return Image.alpha_composite(Image.fromarray(gn, "RGBA"), Image.fromarray(g, "RGBA"))

# -------------------------------------------------------------- snow --------
SNOW = []
_rng = np.random.default_rng(77)
for layer in range(3):
    count = (18, 14, 9)[layer]
    for _ in range(count):
        SNOW.append(dict(
            x0=_rng.uniform(-60, W+60),
            y0=_rng.uniform(-H, H),
            r=(2.0, 3.6, 5.8)[layer],
            vy=(28, 52, 88)[layer],
            vx=(10, 22, 36)[layer],
            sway=_rng.uniform(14, 46),
            ph=_rng.uniform(0, math.pi*2),
            sp=_rng.uniform(0.5, 1.4),
            a=(0.18, 0.14, 0.10)[layer],
            z=layer,
        ))

def draw_snow(frame_rgba, t, strength=1.0, wind=0.8):
    if strength <= 0.01:
        return frame_rgba
    layer = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(layer)
    for f in SNOW:
        y = (f["y0"] + f["vy"] * t) % (H + 140) - 70
        x = f["x0"] + f["vx"] * wind * t + math.sin(t * f["sp"] + f["ph"]) * f["sway"]
        x = (x + 100) % (W + 200) - 100
        r = f["r"]
        alpha = int(f["a"] * 255 * strength)
        if alpha <= 0:
            continue
        d.ellipse((x - r*0.8, y - r*1.8, x + r*0.8, y + r*1.8), fill=(255,255,255,alpha))
        if f["z"] == 2:
            d.ellipse((x - r*2.2, y - r*2.4, x + r*2.2, y + r*2.4), fill=(255,255,255,int(alpha*0.35)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.8))
    return Image.alpha_composite(frame_rgba, layer)

# -------------------------------------------------------------- scene defs --
SCENES = [
    dict(
        name="s1_hook",
        src="painting",
        dur=4.2,
        cam=[(0.0, 1.55, 0.62, 0.43), (1.0, 1.85, 0.62, 0.41)],
        snow=0.85,
        vig=0.85,
    ),
    dict(
        name="s2_cheeks",
        src="painting",
        dur=4.8,
        cam=[(0.0, 1.20, 0.58, 0.50), (1.0, 1.42, 0.62, 0.44)],
        snow=0.9,
        vig=0.80,
    ),
    dict(
        name="s3_speed",
        src="painting",
        dur=5.2,
        cam=[(0.0, 1.05, 0.55, 0.52), (0.5, 1.18, 0.60, 0.56), (1.0, 1.30, 0.62, 0.48)],
        snow=1.0,
        vig=0.75,
    ),
    dict(
        name="s4_interior1",
        src="interior1",
        dur=4.8,
        cam=[(0.0, 1.0, 0.50, 0.50), (1.0, 1.18, 0.50, 0.40)],
        snow=0.0,
        vig=0.70,
    ),
    dict(
        name="s5_interior2",
        src="interior2",
        dur=4.8,
        cam=[(0.0, 1.0, 0.50, 0.52), (1.0, 1.16, 0.50, 0.40)],
        snow=0.0,
        vig=0.75,
    ),
    dict(
        name="s6_or_not",
        src="painting",
        dur=3.4,
        cam=[(0.0, 1.65, 0.63, 0.42), (1.0, 1.90, 0.62, 0.40)],
        snow=0.75,
        vig=0.85,
    ),
    dict(
        name="s7_winter",
        src="interior1",
        dur=3.8,
        cam=[(0.0, 1.12, 0.50, 0.42), (1.0, 1.02, 0.50, 0.48)],
        snow=0.0,
        vig=0.65,
    ),
    dict(
        name="s8_ending",
        src="painting",
        dur=4.8,
        cam=[(0.0, 1.08, 0.58, 0.50), (1.0, 1.30, 0.61, 0.44)],
        snow=0.50,
        vig=0.82,
    ),
]

def cam_at(keys, p):
    if p <= keys[0][0]:
        return keys[0][1], keys[0][2], keys[0][3]
    for a, b in zip(keys, keys[1:]):
        if p <= b[0]:
            t = smoothstep((p - a[0]) / max(1e-6, b[0]-a[0]))
            return lerp(a[1], b[1], t), lerp(a[2], b[2], t), lerp(a[3], b[3], t)
    return keys[-1][1], keys[-1][2], keys[-1][3]


# -------------------------------------------------------------- text specs --
TEXT = {
    0: [
        dict(t_in=0.55, t_out=3.85,
             y=1300,
             ru=["Помните это ~чувство~?"],
             en=["Remember that feeling?"],
             ru_font="body", ru_size=68, en_font="body6", en_size=38,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=12, lang_gap=20, stagger=0.0),
    ],
    1: [
        dict(t_in=0.35, t_out=4.45,
             y=1200,
             ru=["Когда мороз щиплет щёки,", "ветер развевает волосы,"],
             en=["When frost bites your cheeks,", "and the wind plays with your hair,"],
             ru_font="body6", ru_size=54, en_font="body6", en_size=32,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, en_gap=6, lang_gap=20, stagger=0.18),
    ],
    2: [
        dict(t_in=0.30, t_out=4.9,
             y=1150,
             ru=["а ты летишь с горки так быстро,", "что кажется — ~сейчас взлетишь!~"],
             en=["and you're flying downhill so fast", "you think you'll catch air any second!"],
             ru_font="body6", ru_size=52, en_font="body6", en_size=31,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, en_gap=6, lang_gap=20, stagger=0.18),
    ],
    3: [
        dict(t_in=0.40, t_out=4.45,
             y=1240,
             ru=["Только зима, снег, друзья", "и ощущение, что ~жизнь прекрасна!~"],
             en=["Just winter, snow, friends —", "and that feeling that life is beautiful!"],
             ru_font="body6", ru_size=52, en_font="body6", en_size=31,
             ru_color=WHITE, en_color=(210, 232, 248), acc=AMBER,
             ru_gap=10, en_gap=6, lang_gap=20, stagger=0.18),
    ],
    4: [
        dict(t_in=0.35, t_out=4.45,
             y=1180,
             ru=["Интересно, в какой момент", "мы перестали ~радоваться~", "~простым вещам?~"],
             en=["When did we stop", "finding joy in simple things?"],
             ru_font="body6", ru_size=52, en_font="body6", en_size=31,
             ru_color=WHITE, en_color=(210, 232, 248), acc=AMBER,
             ru_gap=8, en_gap=6, lang_gap=20, stagger=0.16),
    ],
    5: [
        dict(t_in=0.35, t_out=3.05,
             y=1320,
             ru=["Или ~не перестали?~)"],
             en=["Or did we?)"],
             ru_font="body", ru_size=66, en_font="body6", en_size=38,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, lang_gap=20, stagger=0.0),
    ],
    6: [
        dict(t_in=0.35, t_out=3.45,
             y=1240,
             ru=["И всё-таки ~прокатимся~", "этой зимой?"],
             en=["So... shall we go sledding", "this winter?"],
             ru_font="body", ru_size=62, en_font="body6", en_size=34,
             ru_color=WHITE, en_color=FROST, acc=AMBER,
             ru_gap=10, en_gap=6, lang_gap=20, stagger=0.18),
    ],
    7: [
        # Ending credit - structured like the reference: label, title, medium (bilingual)
        dict(t_in=0.55, t_out=4.45,
             y=1085,
             ru=["моя новая работа"],
             en=["my new work"],
             ru_font="head", ru_size=40, en_font="body6", en_size=28,
             ru_color=(220, 234, 244), en_color=(175, 205, 225), acc=AMBER,
             ru_gap=8, lang_gap=10, stagger=0.0, en_alpha=0.78,
             fin=0.45, fout=0.6),
        dict(t_in=0.95, t_out=4.45,
             y=1235,
             ru=["~«Санки»~"],
             en=["“Sledge”"],
             ru_font="display", ru_size=94, en_font="body6", en_size=38,
             ru_color=WHITE, en_color=(210, 230, 245), acc=AMBER,
             ru_gap=8, lang_gap=14, stagger=0.0, en_alpha=0.85,
             fin=0.45, fout=0.6),
        dict(t_in=1.35, t_out=4.45,
             y=1440,
             ru=["холст, масло"],
             en=["oil on canvas"],
             ru_font="body6", ru_size=36, en_font="body6", en_size=28,
             ru_color=(215, 228, 238), en_color=(170, 200, 220), acc=AMBER,
             ru_gap=8, lang_gap=10, stagger=0.0, en_alpha=0.75,
             fin=0.45, fout=0.6),
    ],
}

# --------------------------------------------------------------- rendering --
def render_scene_frame(sources, scene, local_t, global_t):
    src = sources[scene["src"]]
    p = local_t / max(0.001, scene["dur"])
    zoom, fx, fy = cam_at(scene["cam"], p)
    # gentle handheld drift
    drift_x = math.sin(global_t * 0.7 + 1.3) * 0.002
    drift_y = math.cos(global_t * 0.55 + 0.7) * 0.0015
    frame = crop_zoom(src, W, H, zoom=zoom, focus_x=fx + drift_x, focus_y=fy + drift_y)
    frame = frame.convert("RGBA")
    # snow
    frame = draw_snow(frame, global_t, strength=scene.get("snow", 0.0), wind=0.8)
    return frame

def build_vignette_cache():
    strengths = sorted(set(s.get("vig", 0.75) for s in SCENES))
    # quantize
    cache = {}
    for s in strengths:
        key = round(s * 20) / 20
        cache[key] = make_vignette(key)
    return cache

def get_vignette(cache, strength):
    key = round(strength * 20) / 20
    if key not in cache:
        cache[key] = make_vignette(key)
    return cache[key]

def composite_text(frame, scene_idx, local_t):
    specs = TEXT.get(scene_idx, [])
    if not specs:
        return frame
    # scrims
    for spec in specs:
        if local_t < spec["t_in"] or local_t > spec["t_out"]:
            continue
        a = 1.0
        fin = spec.get("fin", 0.35)
        fout = spec.get("fout", 0.35)
        if local_t < spec["t_in"] + fin:
            a = smoothstep((local_t - spec["t_in"]) / fin)
        if local_t > spec["t_out"] - fout:
            a *= smoothstep((spec["t_out"] - local_t) / fout)
        if a <= 0.01:
            continue
        mw, mh = measure_bilingual(spec)
        scrim = make_scrim(mw, mh, 0.32 * a)
        sx = int(W/2 - scrim.width/2)
        sy = int(spec["y"] - 40 - (scrim.height - (mh + 80))/2)
        frame.alpha_composite(scrim, (sx, sy))

    # text layer
    txt = Image.new("RGBA", (W, H), (0,0,0,0))
    d = ImageDraw.Draw(txt)
    for spec in specs:
        draw_bilingual_block(d, local_t, spec)

    # soft shadow
    shadow = txt.filter(ImageFilter.GaussianBlur(8))
    # tint shadow
    sh_alpha = shadow.split()[3].point(lambda v: int(v * 0.75))
    shadow = Image.merge("RGBA", [
        Image.new("L", (W,H), 6),
        Image.new("L", (W,H), 12),
        Image.new("L", (W,H), 22),
        sh_alpha
    ])
    frame.alpha_composite(shadow, (0, 6))
    frame.alpha_composite(txt)
    return frame


def main():
    os.makedirs(os.path.join(HERE, "out"), exist_ok=True)

    print("[render] loading sources...", flush=True)
    sources = {
        "painting": enhance_painting(Image.open(os.path.join(HERE, "painting.jpg")).convert("RGB")),
        "interior1": enhance_interior(Image.open(os.path.join(HERE, "interior1.jpg")).convert("RGB")),
        "interior2": enhance_interior(Image.open(os.path.join(HERE, "interior2.jpg")).convert("RGB")),
    }
    for k,v in sources.items():
        print(f"  {k}: {v.size}", flush=True)

    vign_cache = build_vignette_cache()
    grain = make_grain()

    total = sum(s["dur"] for s in SCENES)
    n_frames = int(round(total * FPS))
    starts = []
    acc = 0.0
    for s in SCENES:
        starts.append(acc)
        acc += s["dur"]

    print(f"[render] {n_frames} frames, {total:.2f}s, {len(SCENES)} scenes", flush=True)

    out_path = os.path.join(HERE, "out", "silent.mp4")
    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out_path,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    # precompute scene start frames for crossfade
    fade_dur = 0.45  # seconds
    last_pct = -1

    for fi in range(n_frames):
        t = fi / FPS
        # locate scene
        idx = 0
        for i, st in enumerate(starts):
            if t >= st:
                idx = i
        local = t - starts[idx]
        scene = SCENES[idx]

        frame = render_scene_frame(sources, scene, local, t)

        # cross-dissolve from previous scene
        if idx > 0 and local < fade_dur:
            prev = SCENES[idx - 1]
            # sample previous scene at its end + small overlap
            prev_local = prev["dur"] - (fade_dur - local) * 0.35
            prev_local = clamp(prev_local, 0, prev["dur"])
            prev_frame = render_scene_frame(sources, prev, prev_local, t)
            a = smoothstep(local / fade_dur)
            frame = Image.blend(prev_frame, frame, a)

        # vignette
        frame.alpha_composite(get_vignette(vign_cache, scene.get("vig", 0.75)))
        # grain
        frame.alpha_composite(grain)

        # text
        frame = composite_text(frame, idx, local)

        # global fades
        fade_in = 0.6
        fade_out = 0.8
        alpha_global = 1.0
        if t < fade_in:
            alpha_global = smoothstep(t / fade_in)
        remain = total - t
        if remain < fade_out:
            alpha_global *= smoothstep(remain / fade_out)

        rgb = frame.convert("RGB")
        if alpha_global < 0.999:
            rgb = Image.blend(Image.new("RGB", (W,H), (0,0,0)), rgb, alpha_global)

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

    # cover frame (a nice moment from ending)
    cover_t = starts[-1] + 2.0
    cidx = len(SCENES) - 1
    clocal = cover_t - starts[cidx]
    cf = render_scene_frame(sources, SCENES[cidx], clocal, cover_t)
    cf.alpha_composite(get_vignette(vign_cache, SCENES[cidx].get("vig", 0.75)))
    cf.alpha_composite(grain)
    cf = composite_text(cf, cidx, clocal)
    cf.convert("RGB").save(os.path.join(HERE, "out", "cover.jpg"), quality=94)
    print("[render] cover saved", flush=True)


if __name__ == "__main__":
    main()
