#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TikTok vertical renderer for the painting "Sledge" (winter nostalgia piece).

Output: 1080x1920, 30 fps, H.264 + separate WAV soundtrack produced by audio.py
The whole thing is generated from a single source painting: camera moves are
crops inside the artwork, typography is drawn frame by frame.

Usage:
    python3 render.py            # writes video/silent.mp4
"""

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 30
TAU = math.pi * 2

FFMPEG = "/tmp/ffx/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2"
if not os.path.exists(FFMPEG):
    import shutil
    FFMPEG = shutil.which("ffmpeg") or FFMPEG

# ---------------------------------------------------------------- palette ---
WHITE = (255, 253, 248)
AMBER = (255, 178, 92)
FROST = (186, 231, 255)
INK = (16, 26, 42)

FONTS = {
    "display": os.path.join(HERE, "fonts", "display.ttf"),   # Unbounded 700
    "head": os.path.join(HERE, "fonts", "head.ttf"),         # Oswald 700
    "body": os.path.join(HERE, "fonts", "body.ttf"),         # Montserrat 700
    "body6": os.path.join(HERE, "fonts", "body6.ttf"),       # Montserrat 600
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
    return 1 - (1 - x) ** 2.2


def lerp(a, b, t):
    return a + (b - a) * t


def io_alpha(t, dur, fin=0.22, fout=0.22):
    """Fade in at the start and out at the end of a scene/block."""
    a = 1.0
    if t < fin:
        a = smoothstep(t / fin)
    if t > dur - fout:
        a *= smoothstep((dur - t) / fout)
    return clamp(a, 0.0, 1.0)


# -------------------------------------------------------------- typography --
def parse_runs(line):
    """`~word~` marks an accent (amber) fragment."""
    parts = line.split("~")
    out = []
    for i, p in enumerate(parts):
        if p:
            out.append((p, i % 2 == 1))
    return out


def line_tokens(line):
    """Split into words, keeping per-character accent flags."""
    chars = []
    for run, acc in parse_runs(line):
        for ch in run:
            chars.append((ch, acc))
    words, cur = [], []
    for ch, acc in chars:
        if ch == " ":
            if cur:
                words.append(cur)
                cur = []
        else:
            cur.append((ch, acc))
    if cur:
        words.append(cur)
    return words


def word_width(tokens, fnt, tracking):
    return sum(fnt.getlength(ch) for ch, _ in tokens) + tracking * max(0, len(tokens) - 1)


def draw_word(draw, word, fnt, x, y, tracking, alpha, color, acc_color, stroke_w, stroke_a):
    """Draw one word at baseline-left (x, y); accent characters use acc_color."""
    cx = x
    i = 0
    n = len(word)
    while i < n:
        acc = word[i][1]
        j = i
        seg = ""
        while j < n and word[j][1] == acc:
            seg += word[j][0]
            j += 1
        col = acc_color if acc else color
        draw.text(
            (cx, y), seg, font=fnt,
            fill=(col[0], col[1], col[2], int(alpha * 255)),
            anchor="ls",
            stroke_width=stroke_w,
            stroke_fill=(INK[0], INK[1], INK[2], int(alpha * stroke_a)),
        )
        cx += fnt.getlength(seg) + tracking * len(seg)
        i = j


def block_height(lines, gap):
    total = 0
    for i, ln in enumerate(lines):
        fnt = font(ln.get("f", "body"), ln.get("s", 60))
        asc, desc = fnt.getmetrics()
        total += (asc + desc) * ln.get("lh", 1.0)
        if i:
            total += gap
    return total


def text_bounds(lines, gap, x_center=W / 2):
    total = block_height(lines, gap)
    wmax = 0
    for ln in lines:
        fnt = font(ln.get("f", "body"), ln.get("s", 60))
        tracking = ln.get("tr", 0)
        tokens = line_tokens(ln["t"])
        w = sum(word_width(w2, fnt, tracking) for w2 in tokens) + \
            fnt.getlength(" ") * max(0, len(tokens) - 1)
        wmax = max(wmax, w)
    return wmax, total


def scrim_layer(lines, gap, anchor_y, alpha):
    """Very soft dark halo that keeps white type readable over snow."""
    wmax, total = text_bounds(lines, gap)
    pad = int(total * 0.75)
    iw, ih = int(wmax + 130), int(total + 110)
    lw, lh = iw + pad * 2, ih + pad * 2
    lay = Image.new("L", (lw, lh), 0)
    d = ImageDraw.Draw(lay)
    d.rounded_rectangle((pad, pad, pad + iw, pad + ih), int(ih * 0.45), fill=int(255 * alpha))
    lay = lay.filter(ImageFilter.GaussianBlur(pad * 0.62))
    out = Image.new("RGBA", (lw, lh), (4, 10, 20, 0))
    out.putalpha(lay)
    return out


def draw_block(draw, t, t_in, t_out, lines, anchor_y, align="center",
               gap=14, stagger=0.16, word_stagger=0.085, rise=30,
               color=WHITE, acc_color=AMBER, stroke=True, global_alpha=1.0,
               x_center=W / 2):
    """Reveal a paragraph line by line, word by word, then fade it out."""
    if t < t_in or t > t_out:
        return
    out_a = 1.0
    if t > t_out - 0.30:
        out_a = smoothstep((t_out - t) / 0.30)
    if out_a <= 0.001:
        return

    total = block_height(lines, gap)
    y = anchor_y - total / 2
    widx = 0
    for i, ln in enumerate(lines):
        fnt = font(ln.get("f", "body"), ln.get("s", 60))
        asc, desc = fnt.getmetrics()
        lh = (asc + desc) * ln.get("lh", 1.0)
        tracking = ln.get("tr", 0)
        line_alpha = 1.0
        t_line = t_in + stagger * i * 0.35 + widx * word_stagger
        tokens = line_tokens(ln["t"])
        width = sum(word_width(w, fnt, tracking) for w in tokens) + \
            fnt.getlength(" ") * max(0, len(tokens) - 1)
        if align == "center":
            x = x_center - width / 2
        elif align == "right":
            x = x_center - width
        else:
            x = x_center

        sw = max(1, int(ln.get("s", 60) // 34)) if stroke else 0
        cx = x
        for w in tokens:
            tt = t_in + stagger * i * 0.35 + widx * word_stagger
            widx += 1
            a = smoothstep((t - tt) / 0.26) if t >= tt else 0.0
            if a <= 0.001:
                cx += word_width(w, fnt, tracking) + fnt.getlength(" ")
                continue
            dy = rise * (1 - ease_out((t - tt) / 0.34))
            draw_word(draw, w, fnt, cx, y + lh * ln.get("base", 0.78) + dy,
                      tracking, a * out_a * global_alpha,
                      ln.get("c", color), ln.get("a", acc_color), sw, 0.62)
            cx += word_width(w, fnt, tracking) + fnt.getlength(" ")
        y += lh + gap


# ------------------------------------------------------------- source prep ---
def load_source():
    src = Image.open(os.path.join(HERE, "source.jpg")).convert("RGB")
    src = ImageEnhance.Color(src).enhance(0.94)
    src = ImageEnhance.Contrast(src).enhance(1.06)
    src = ImageEnhance.Brightness(src).enhance(1.03)
    # gentle warm film grade: lift the shadows toward blue, the highlights to cream
    lut = []
    for c in range(3):
        for v in range(256):
            x = v / 255.0
            if c == 0:
                y = x ** 0.97 * 1.012
            elif c == 1:
                y = x ** 1.0
            else:
                y = x ** 1.045 * 0.995
            lut.append(clamp(y, 0, 1))
    # build per-channel luts (R warm, B cool-ish)
    r = [clamp((v / 255.0) ** 0.96 * 1.02, 0, 1) * 255 for v in range(256)]
    g = [clamp((v / 255.0) ** 1.00 * 1.005, 0, 1) * 255 for v in range(256)]
    b = [clamp((v / 255.0) ** 1.05 * 0.985, 0, 1) * 255 for v in range(256)]
    src = Image.merge("RGB", [src.getchannel(0).point(r),
                              src.getchannel(1).point(g),
                              src.getchannel(2).point(b)])
    warm = Image.new("RGB", src.size, (255, 226, 190))
    src = Image.blend(src, warm, 0.045)
    return src


def build_backdrop(src):
    """Blurred, darkened copy of the painting for the 'photo card' scenes."""
    bg = src.copy()
    scale = max(W / bg.width, H / bg.height)
    bg = bg.resize((int(bg.width * scale) + 2, int(bg.height * scale) + 2), Image.LANCZOS)
    bx = (bg.width - W) // 2
    by = (bg.height - H) // 2
    bg = bg.crop((bx, by, bx + W, by + H))
    bg = bg.filter(ImageFilter.GaussianBlur(34))
    bg = ImageEnhance.Brightness(bg).enhance(0.46)
    bg = ImageEnhance.Color(bg).enhance(1.15)
    # cool it down a touch so the sharp artwork pops
    cool = Image.new("RGB", bg.size, (28, 44, 70))
    bg = Image.blend(bg, cool, 0.22)
    return bg


def build_overlays():
    """Static vignette + scanlines, and a few grain tiles."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx ** 2 * 0.75 + ny ** 2 * 0.9)
    vig = np.clip((r - 0.55) / 1.15, 0, 1) ** 1.5
    top = np.clip((260 - yy) / 260.0, 0, 1) ** 1.4 * 0.55
    bot = np.clip((yy - (H - 420)) / 420.0, 0, 1) ** 1.3 * 0.55
    dark = np.clip(vig * 0.72 + top + bot, 0, 0.92)
    ov = np.zeros((H, W, 4), np.uint8)
    ov[..., 0:3] = (8, 14, 24)
    ov[..., 3] = (dark * 255).astype(np.uint8)
    vignette = Image.fromarray(ov, "RGBA")

    # very light scanline texture -> "shot on a cheap phone in 2009"
    lines = np.zeros((H, W, 4), np.uint8)
    lines[::3, :, 0:3] = (255, 255, 255)
    lines[::3, :, 3] = 9
    scan = Image.fromarray(lines, "RGBA")

    # one static "paper" grain layer: cheap to encode, gives the print texture
    rng = np.random.default_rng(7)
    n = rng.normal(0.0, 1.0, (H // 2, W // 2)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)
    g = np.zeros((H, W, 4), np.uint8)
    g[..., 0:3] = 255
    g[..., 3] = (np.clip(n * 14, 0, 255)).astype(np.uint8)
    gn = np.zeros((H, W, 4), np.uint8)
    gn[..., 3] = (np.clip(-n * 17, 0, 255)).astype(np.uint8)
    grain = Image.alpha_composite(Image.fromarray(gn, "RGBA"), Image.fromarray(g, "RGBA"))
    return vignette, scan, grain


# ------------------------------------------------------------------ camera --
def crop_fullbleed(src, cx, cy, w, ratio=H / W):
    h = w * ratio
    if h > src.height:
        h = src.height
        w = h / ratio
    if w > src.width:
        w = src.width
        h = w * ratio
    x0 = clamp(cx - w / 2, 0, src.width - w)
    y0 = clamp(cy - h / 2, 0, src.height - h)
    return src.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def camera(keys, p):
    """keys = [(pos, cx, cy, w), ...] -> interpolated (cx, cy, w)."""
    if p <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if p <= b[0]:
            k = smoothstep((p - a[0]) / max(1e-6, b[0] - a[0]))
            return tuple(lerp(a[i], b[i], k) for i in (1, 2, 3))
    return keys[-1][1:]


# ------------------------------------------------------------- card scenes ---
CARD_W = 902
CARD_B = 24  # white border of the "printed photo"


def build_card(src):
    photo = src.resize((CARD_W, int(CARD_W * src.height / src.width)), Image.LANCZOS)
    card = Image.new("RGB", (photo.width + CARD_B * 2, photo.height + CARD_B * 2), (247, 242, 233))
    card.paste(photo, (CARD_B, CARD_B))
    # tiny uneven tone on the paper
    paper = Image.new("RGB", card.size, (226, 208, 182))
    card = Image.blend(card, paper, 0.06)
    sh = Image.new("RGBA", (card.width + 80, card.height + 80), (0, 0, 0, 0))
    mask = Image.new("L", sh.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (40, 40, 40 + card.width, 40 + card.height), 6, fill=120)
    sh.paste(Image.new("RGBA", sh.size, (4, 8, 16, 255)), (0, 0), mask.filter(ImageFilter.GaussianBlur(22)))
    return card.convert("RGBA"), sh


def paste_card(frame, card, shadow, cx, cy, scale, rot):
    w = int(card.width * scale)
    h = int(card.height * scale)
    c = card.resize((w, h), Image.LANCZOS).rotate(rot, Image.BICUBIC, expand=True)
    sh = shadow.resize((int(shadow.width * scale), int(shadow.height * scale)), Image.LANCZOS)
    sh = sh.rotate(rot, Image.BICUBIC, expand=True)
    frame.alpha_composite(sh, (int(cx - sh.width / 2), int(cy - sh.height / 2)))
    frame.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))


# ------------------------------------------------------------------- snow ---
SNOW = []
_rng = np.random.default_rng(2003)
for layer in range(3):
    count = (22, 18, 11)[layer]
    for _ in range(count):
        SNOW.append(dict(
            x0=_rng.uniform(-60, W + 60),
            y0=_rng.uniform(-H, H),
            r=(2.2, 4.0, 6.4)[layer],
            vy=(30, 58, 98)[layer],
            vx=(12, 24, 40)[layer],
            sway=_rng.uniform(16, 52),
            ph=_rng.uniform(0, TAU),
            sp=_rng.uniform(0.5, 1.5),
            a=(0.20, 0.16, 0.11)[layer],
            z=layer,
        ))


def draw_snow(frame, t, wind=1.0):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for f in SNOW:
        y = (f["y0"] + f["vy"] * t) % (H + 120) - 60
        x = f["x0"] + f["vx"] * wind * t + math.sin(t * f["sp"] + f["ph"]) * f["sway"]
        x = (x + 80) % (W + 160) - 80
        r = f["r"]
        # slight vertical smear = motion blur, reads as real snowfall, not dust
        d.ellipse((x - r * 0.85, y - r * 1.9, x + r * 0.85, y + r * 1.9),
                  fill=(255, 255, 255, int(f["a"] * 255)))
        if f["z"] == 2:  # near flakes, out of focus
            d.ellipse((x - r * 2.4, y - r * 2.6, x + r * 2.4, y + r * 2.6),
                      fill=(255, 255, 255, int(f["a"] * 45)))
    layer = layer.filter(ImageFilter.GaussianBlur(2.0))
    return Image.alpha_composite(frame, layer)


# ------------------------------------------------------------------ scenes ---
def scene1(src, bg, card, shadow, t, dur):
    p = t / dur
    cx, cy, w = camera([(0.0, 2130, 1010, 1250), (0.35, 2110, 940, 1180),
                        (1.0, 2065, 880, 1045)], p)
    cx += math.sin(t * 0.9) * 5
    img = crop_fullbleed(src, cx, cy, w).convert("RGBA")
    return img


def scene2(src, bg, card, shadow, t, dur):
    p = t / dur
    cx, cy, w = camera([(0.0, 2170, 1690, 1480), (0.5, 2190, 1620, 1360),
                        (1.0, 2160, 1560, 1250)], p)
    cx += math.sin(t * 1.6) * 3
    return crop_fullbleed(src, cx, cy, w).convert("RGBA")


def scene3(src, bg, card, shadow, t, dur):
    p = t / dur
    cx, cy, w = camera([(0.0, 1450, 1000, 1330), (0.55, 1420, 1080, 1470),
                        (1.0, 1520, 1180, 1610)], p)
    cy += math.sin(t * 0.7) * 4
    return crop_fullbleed(src, cx, cy, w).convert("RGBA")


def scene4(src, bg, card, shadow, t, dur):
    frame = bg.copy().convert("RGBA")
    scale = lerp(1.06, 1.0, ease_out(clamp(t / 1.8, 0, 1)))
    rot = lerp(-3.2, -1.7, ease_out(clamp(t / 2.2, 0, 1)))
    cy = 900 + math.sin(t * 0.55) * 6
    paste_card(frame, card, shadow, 540, cy, scale, rot)
    return frame


def scene5(src, bg, card, shadow, t, dur):
    p = t / dur
    cx, cy, w = camera([(0.0, 1500, 1250, 1950), (0.55, 1530, 1300, 1760),
                        (1.0, 1565, 1340, 1560)], p)
    cy += math.sin(t * 0.8) * 6
    return crop_fullbleed(src, cx, cy, w).convert("RGBA")



def shadow_from_alpha(img, strength=0.85, color=(6, 12, 22)):
    """Build a coloured shadow layer from the alpha channel of `img` (fast)."""
    a = np.asarray(img.getchannel("A"), dtype=np.uint16)
    out = np.empty((a.shape[0], a.shape[1], 4), dtype=np.uint8)
    out[..., 0] = color[0]
    out[..., 1] = color[1]
    out[..., 2] = color[2]
    out[..., 3] = np.clip(a * strength, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


_SCRIM_CACHE = {}


def composite_text(frame, idx, local):
    """Scrim + soft shadow + type for one scene, composited onto `frame`."""
    specs = TEXT.get(idx, [])
    if not specs:
        return frame
    # background scrims first (behind all type of this scene)
    for spec in specs:
        if spec.get("scrim", True) and spec["t_in"] <= local <= spec["t_out"]:
            a = 1.0
            if local < spec["t_in"] + 0.45:
                a = smoothstep((local - spec["t_in"]) / 0.45)
            if local > spec["t_out"] - 0.35:
                a *= smoothstep((spec["t_out"] - local) / 0.35)
            if a > 0.01:
                q = round(a * 20) / 20
                key = (id(spec), q)
                if key not in _SCRIM_CACHE:
                    _SCRIM_CACHE[key] = scrim_layer(spec["lines"], spec.get("gap", 12),
                                                    spec["anchor"],
                                                    spec.get("scrim_a", 0.34) * q)
                sc = _SCRIM_CACHE[key]
                frame.alpha_composite(sc, (int(W / 2 - sc.width / 2),
                                           int(spec["anchor"] - sc.height / 2)))
    tl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(tl)
    for spec in specs:
        draw_block(d, local, spec["t_in"], spec["t_out"], spec["lines"], spec["anchor"],
                   gap=spec.get("gap", 12), stagger=spec.get("stagger", 0.2),
                   word_stagger=spec.get("word_stagger", 0.08))
    b = tl.filter(ImageFilter.GaussianBlur(9))
    sh = shadow_from_alpha(b, 0.85, (6, 12, 22))
    frame.alpha_composite(sh, (0, 7))
    frame.alpha_composite(tl)
    return frame


SCENES = [
    dict(fn=scene1, dur=9.6),
    dict(fn=scene2, dur=7.6),
    dict(fn=scene3, dur=8.4),
    dict(fn=scene4, dur=9.8),
    dict(fn=scene5, dur=7.8),
]

# --------------------------------------------------------------- copy/text ---
TEXT = {
    0: [
        # top
        dict(t_in=0.35, t_out=4.55, anchor=330, lines=[
            dict(t="31 ДЕКАБРЯ", f="head", s=74, tr=7, c=FROST),
            dict(t="2003 ГОД", f="head", s=44, tr=5, c=(226, 240, 250)),
        ], gap=6, stagger=0.18, word_stagger=0.16),
        # bottom
        dict(t_in=4.55, t_out=9.35, anchor=1400, lines=[
            dict(t="тебе двенадцать,", f="body6", s=52, c=(232, 242, 250)),
            dict(t="и самое важное —", f="body6", s=52, c=(232, 242, 250)),
            dict(t="~успеть на горку~", f="body", s=76, c=WHITE),
            dict(t="до темноты", f="body", s=76, c=WHITE),
        ], gap=10, stagger=0.2, word_stagger=0.075),
    ],
    1: [
        dict(t_in=0.25, t_out=3.35, anchor=360, lines=[
            dict(t="~варежки~", f="display", s=92, c=WHITE),
            dict(t="не по размеру", f="head", s=58, tr=3, c=FROST),
        ], gap=10, stagger=0.24, word_stagger=0.13),
        dict(t_in=3.35, t_out=7.35, anchor=1355, lines=[
            dict(t="ледянка,", f="body", s=62, c=WHITE),
            dict(t="которую не отдаёт брат", f="body6", s=46, c=(230, 241, 250)),
            dict(t="и это чувство,", f="body6", s=46, c=(230, 241, 250)),
            dict(t="когда ~санки уже поехали~", f="body", s=56, c=WHITE),
        ], gap=9, stagger=0.2, word_stagger=0.07),
    ],
    2: [
        dict(t_in=0.2, t_out=3.15, anchor=345, lines=[
            dict(t="пять секунд —", f="body6", s=52, c=(230, 241, 250)),
            dict(t="и ты снова ~ребёнок~", f="body", s=68, c=WHITE),
        ], gap=12, stagger=0.2, word_stagger=0.08),
        dict(t_in=3.15, t_out=5.55, anchor=470, lines=[
            dict(t="~ветер~ в ушах", f="display", s=70, c=WHITE),
            dict(t="~снег~ в лицо", f="display", s=70, c=WHITE),
        ], gap=16, stagger=0.24, word_stagger=0.13),
        dict(t_in=5.55, t_out=8.2, anchor=1420, lines=[
            dict(t="и ты орёшь от счастья", f="body", s=60, c=WHITE),
            dict(t="на весь двор", f="body", s=60, c=WHITE),
        ], gap=10, stagger=0.22, word_stagger=0.08),
    ],
    3: [
        dict(t_in=0.3, t_out=3.4, anchor=250, lines=[
            dict(t="сколько бы ни было", f="body6", s=54, c=(230, 241, 250)),
            dict(t="~встреч~ и дедлайнов", f="body", s=58, c=WHITE),
        ], gap=8, stagger=0.22, word_stagger=0.08),
        dict(t_in=3.4, t_out=6.05, anchor=215, lines=[
            dict(t="и взрослых решений —", f="body", s=56, c=WHITE),
            dict(t="внутри всё равно", f="body6", s=52, c=(230, 241, 250)),
        ], gap=8, stagger=0.22, word_stagger=0.08),
        dict(t_in=5.95, t_out=9.55, anchor=1552, lines=[
            dict(t="хочется ~скатиться~", f="display", s=62, c=WHITE),
            dict(t="~с горки~", f="display", s=62, c=WHITE),
        ], gap=14, stagger=0.24, word_stagger=0.12),
    ],
    4: [
        dict(t_in=0.25, t_out=2.75, anchor=255, lines=[
            dict(t="снег ещё лежит", f="body6", s=50, c=(232, 242, 250)),
            dict(t="горка на месте", f="body6", s=50, c=(232, 242, 250)),
        ], gap=6, stagger=0.2, word_stagger=0.08),
        dict(t_in=2.6, t_out=7.72, anchor=1425, lines=[
            dict(t="~СКАТИСЬ.~", f="display", s=118, c=WHITE),
            dict(t="всё остальное подождёт", f="body6", s=46, c=(234, 243, 250)),
        ], gap=14, stagger=0.3, word_stagger=0.14),
    ],
}


# ------------------------------------------------------------------- video ---
def main():
    print("[render] preparing source…", flush=True)
    src = load_source()
    bg = build_backdrop(src)
    card, shadow = build_card(src)
    vignette, scan, grains = build_overlays()

    total = sum(s["dur"] for s in SCENES)
    n_frames = int(round(total * FPS))
    starts = []
    acc = 0.0
    for s in SCENES:
        starts.append(acc)
        acc += s["dur"]
    print(f"[render] {n_frames} frames, {total:.2f}s", flush=True)

    os.makedirs(os.path.join(HERE, "video"), exist_ok=True)
    out = os.path.join(HERE, "video", "silent.mp4")
    cmd = [
        FFMPEG, "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "fast", "-crf", "21",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    rng = np.random.default_rng(11)
    fade_in = 0.55
    fade_out = 0.75
    last_pct = -1

    for f in range(n_frames):
        t = f / FPS
        # locate scene
        idx = 0
        for i, st in enumerate(starts):
            if t >= st:
                idx = i
        local = t - starts[idx]
        cur = SCENES[idx]["fn"](src, bg, card, shadow, local, SCENES[idx]["dur"])

        # cross-dissolve at scene boundaries (first 0.42 s of a scene)
        TR = 0.42
        if idx > 0 and local < TR:
            prev = SCENES[idx - 1]
            plocal = prev["dur"] + local * 0.6
            prev_img = prev["fn"](src, bg, card, shadow, plocal, prev["dur"])
            a = smoothstep(local / TR)
            cur = Image.blend(prev_img, cur, a)

        # falling snow (gentle, only in the full-bleed scenes so the print stays clean)
        frame = draw_snow(cur, t, wind=0.7 + 0.5 * math.sin(t * 0.5))
        # grade: textures (static paper grain compresses far better than noise)
        frame.alpha_composite(grains)
        frame.alpha_composite(scan)

        # typography
        frame = composite_text(frame, idx, local)

        rgb = frame.convert("RGB")

        # global fades
        a = 1.0
        if t < fade_in:
            a = smoothstep(t / fade_in)
        remain = total - t
        if remain < fade_out:
            a *= smoothstep(remain / fade_out)
        if a < 0.999:
            rgb = Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), rgb, a)

        proc.stdin.write(rgb.tobytes())

        pct = int(100 * f / n_frames)
        if pct != last_pct and pct % 10 == 0:
            print(f"[render] {pct}%", flush=True)
            last_pct = pct

    proc.stdin.close()
    proc.wait()
    print("[render] done ->", out, flush=True)

    # cover frame for the TikTok thumbnail
    cover_t = 41.0
    cidx = 0
    for i, st in enumerate(starts):
        if cover_t >= st:
            cidx = i
    cf = SCENES[cidx]["fn"](src, bg, card, shadow, cover_t - starts[cidx], SCENES[cidx]["dur"])
    cf = draw_snow(cf, cover_t)
    cf = composite_text(cf, cidx, cover_t - starts[cidx])
    cf.alpha_composite(vignette)
    cf.convert("RGB").save(os.path.join(HERE, "video", "cover.jpg"), quality=92)


if __name__ == "__main__":
    main()
