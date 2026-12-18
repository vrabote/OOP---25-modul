#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TikTok vertical renderer — «Помните это чувство?» (Алексей Бархович, картина «Санки» в двух интерьерах).

Output: 1080x1920, 30 fps, H.264 silent video (audio mixed separately by audio.py)
Structure: 2 interiors only (2 смены кадра) + black ending card.
  Scene 1 — светлый интерьер, медленный наезд (zoom in) на картину.
  Scene 2 — тёмный интерьер, отдаление (zoom out) от картины к комнате.
  Scene 3 — чёрный фон: «Художник Алексей Бархович / www.barhovich.ru».

Text: stacked bilingual pairs (RU крупно + EN мельче сразу под ним), как в референсе
«Smile Service Repeat». Появление пословно, акцент амбер на ключевых словах.

Usage: python3 render.py  -> video/silent.mp4
"""

import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1080, 1920
FPS = 30
TAU = math.pi * 2

import imageio_ffmpeg
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# ---------------------------------------------------------------- palette ---
WHITE = (255, 253, 248)
AMBER = (255, 178, 92)
FROST = (186, 231, 255)
EN_COLOR = (205, 224, 238)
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


# -------------------------------------------------------------- typography --
def parse_runs(line):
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


# -------------------------------------------------------------- interiors ---
def load_interior(path, warm=0.03):
    img = Image.open(path).convert("RGB")
    img = ImageEnhance.Color(img).enhance(1.02)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    img = ImageEnhance.Brightness(img).enhance(1.02)
    # upscale 2x for smooth crops (source ~510px wide)
    tw = 2160
    th = int(img.height * tw / img.width)
    img = img.resize((tw, th), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=65, threshold=2))
    if warm:
        wcol = Image.new("RGB", img.size, (255, 232, 200))
        img = Image.blend(img, wcol, warm)
    return img


def crop_vertical(src, cx, cy, w):
    """Crop a 9:16 window of width w centred at (cx, cy), resized to 1080x1920."""
    h = w * H / W
    if h > src.height:
        h = src.height
        w = h * W / H
    if w > src.width:
        w = src.width
        h = w * H / W
    x0 = clamp(cx - w / 2, 0, src.width - w)
    y0 = clamp(cy - h / 2, 0, src.height - h)
    return src.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))


def camera(keys, p):
    if p <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if p <= b[0]:
            k = smoothstep((p - a[0]) / max(1e-6, b[0] - a[0]))
            return tuple(lerp(a[i], b[i], k) for i in (1, 2, 3))
    return keys[-1][1:]


# painting centres (normalised) — same painting in both interiors
PAINT = (0.50, 0.36)


def scene1(src, t, dur):
    """Светлый интерьер: широкий кадр -> наезд на картину."""
    p = t / dur
    sw, sh = src.width, src.height
    pcx, pcy = PAINT[0] * sw, PAINT[1] * sh
    cx, cy, w = camera([
        (0.0, sw / 2, sh / 2, sw),
        (0.45, lerp(sw / 2, pcx, 0.55), lerp(sh / 2, pcy, 0.55), sw * 0.78),
        (1.0, pcx, pcy, sw * 0.60),
    ], p)
    cx += math.sin(t * 0.45) * 7
    cy += math.cos(t * 0.38) * 5
    return crop_vertical(src, cx, cy, w).convert("RGBA")


def scene2(src, t, dur):
    """Тёмный интерьер: крупный план картины -> отдаление, видна вся комната."""
    p = t / dur
    sw, sh = src.width, src.height
    pcx, pcy = PAINT[0] * sw, PAINT[1] * sh
    cx, cy, w = camera([
        (0.0, pcx, pcy, sw * 0.60),
        (0.55, lerp(pcx, sw / 2, 0.6), lerp(pcy, sh / 2, 0.6), sw * 0.80),
        (1.0, sw / 2, sh / 2, sw),
    ], p)
    cx += math.sin(t * 0.42 + 1.2) * 7
    cy += math.cos(t * 0.36 + 0.6) * 5
    return crop_vertical(src, cx, cy, w).convert("RGBA")


def scene3(t, dur):
    """Чёрный финал: имя художника + сайт, как в референсе."""
    return Image.new("RGBA", (W, H), (0, 0, 0, 255))


# --------------------------------------------------------------- overlays ---
def build_overlays():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W / 2) / (W / 2)
    ny = (yy - H / 2) / (H / 2)
    r = np.sqrt(nx ** 2 * 0.75 + ny ** 2 * 0.9)
    vig = np.clip((r - 0.55) / 1.15, 0, 1) ** 1.5
    top = np.clip((260 - yy) / 260.0, 0, 1) ** 1.4 * 0.45
    bot = np.clip((yy - (H - 420)) / 420.0, 0, 1) ** 1.3 * 0.45
    dark = np.clip(vig * 0.60 + top + bot, 0, 0.85)
    ov = np.zeros((H, W, 4), np.uint8)
    ov[..., 0:3] = (8, 14, 24)
    ov[..., 3] = (dark * 255).astype(np.uint8)
    vignette = Image.fromarray(ov, "RGBA")

    rng = np.random.default_rng(7)
    n = rng.normal(0.0, 1.0, (H // 2, W // 2)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, axis=0), 2, axis=1)
    g = np.zeros((H, W, 4), np.uint8)
    g[..., 0:3] = 255
    g[..., 3] = (np.clip(n * 12, 0, 255)).astype(np.uint8)
    gn = np.zeros((H, W, 4), np.uint8)
    gn[..., 3] = (np.clip(-n * 15, 0, 255)).astype(np.uint8)
    grain = Image.alpha_composite(Image.fromarray(gn, "RGBA"), Image.fromarray(g, "RGBA"))
    return vignette, grain


# ------------------------------------------------------------------- dust ---
DUST = []
_rng = np.random.default_rng(42)
for _ in range(26):
    DUST.append(dict(
        x0=_rng.uniform(-40, W + 40),
        y0=_rng.uniform(-H, H),
        r=_rng.uniform(1.2, 3.2),
        vy=_rng.uniform(8, 26),
        vx=_rng.uniform(-6, 6),
        sway=_rng.uniform(10, 30),
        ph=_rng.uniform(0, TAU),
        sp=_rng.uniform(0.3, 0.9),
        a=_rng.uniform(0.04, 0.11),
    ))


def draw_dust(frame, t):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for f in DUST:
        y = (f["y0"] + f["vy"] * t) % (H + 80) - 40
        x = f["x0"] + f["vx"] * t + math.sin(t * f["sp"] + f["ph"]) * f["sway"]
        x = (x + 60) % (W + 120) - 60
        r = f["r"]
        d.ellipse((x - r, y - r, x + r, y + r),
                  fill=(255, 250, 240, int(f["a"] * 255)))
    layer = layer.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(frame, layer)


# ------------------------------------------------------------------- text ---
# Stacked bilingual pairs: RU (body, крупно) + EN (body6, мельче, светлее) сразу под ним.
# ~слово~ = амбер-акцент.
TEXT = {
    0: [
        dict(t_in=0.40, t_out=4.30, anchor=1540, lines=[
            dict(t="Помните это ~чувство~?", f="body", s=58, c=WHITE),
            dict(t="Remember this feeling?", f="body6", s=36, c=EN_COLOR),
        ], gap=10, stagger=0.20, word_stagger=0.09, scrim_a=0.42),
        dict(t_in=4.50, t_out=9.10, anchor=1540, lines=[
            dict(t="Когда мороз щиплет щёки,", f="body", s=50, c=WHITE),
            dict(t="ветер развевает волосы,", f="body", s=50, c=WHITE),
            dict(t="When the frost nips your cheeks,", f="body6", s=33, c=EN_COLOR),
            dict(t="the wind tosses your hair,", f="body6", s=33, c=EN_COLOR),
        ], gap=8, stagger=0.20, word_stagger=0.075, scrim_a=0.42),
        dict(t_in=9.30, t_out=15.60, anchor=1540, lines=[
            dict(t="а ты летишь с ~горки~ так быстро,", f="body", s=50, c=WHITE),
            dict(t="что кажется — сейчас взлетишь", f="body", s=50, c=WHITE),
            dict(t="на ухабе", f="body", s=50, c=WHITE),
            dict(t="and you fly down the hill so fast,", f="body6", s=33, c=EN_COLOR),
            dict(t="it feels like you'll take off on the bump", f="body6", s=33, c=EN_COLOR),
        ], gap=8, stagger=0.20, word_stagger=0.07, scrim_a=0.42),
    ],
    1: [
        dict(t_in=0.30, t_out=4.10, anchor=1470, lines=[
            dict(t="Только ~зима~, снег, друзья", f="body", s=52, c=WHITE),
            dict(t="и ощущение, что жизнь прекрасна!", f="body", s=52, c=WHITE),
            dict(t="Just winter, snow, friends —", f="body6", s=34, c=EN_COLOR),
            dict(t="and the feeling that life is beautiful!", f="body6", s=34, c=EN_COLOR),
        ], gap=8, stagger=0.20, word_stagger=0.075, scrim_a=0.34),
        dict(t_in=4.30, t_out=8.60, anchor=1470, lines=[
            dict(t="Интересно, в какой момент мы", f="body", s=50, c=WHITE),
            dict(t="перестали так радоваться", f="body", s=50, c=WHITE),
            dict(t="простым вещам?", f="body", s=50, c=WHITE),
            dict(t="I wonder when we stopped", f="body6", s=33, c=EN_COLOR),
            dict(t="rejoicing in such simple things?", f="body6", s=33, c=EN_COLOR),
        ], gap=8, stagger=0.20, word_stagger=0.07, scrim_a=0.34),
        dict(t_in=8.80, t_out=12.70, anchor=1470, lines=[
            dict(t="или не перестали?)", f="body", s=54, c=WHITE),
            dict(t="и всё-таки ~прокатимся~", f="display", s=58, c=WHITE),
            dict(t="~этой зимой~?", f="display", s=58, c=WHITE),
            dict(t="or did we not stop?)", f="body6", s=34, c=EN_COLOR),
            dict(t="so... shall we ride this winter anyway?", f="body6", s=34, c=EN_COLOR),
        ], gap=8, stagger=0.20, word_stagger=0.08, scrim_a=0.34),
    ],
    2: [
        dict(t_in=0.30, t_out=4.20, anchor=960, lines=[
            dict(t="Художник", f="head", s=40, tr=8, c=(200, 214, 228)),
            dict(t="Алексей Бархович", f="display", s=72, c=WHITE),
            dict(t="www.barhovich.ru", f="body6", s=44, c=AMBER),
        ], gap=18, stagger=0.30, word_stagger=0.12, scrim_a=0.0),
    ],
}


def shadow_from_alpha(img, strength=0.85, color=(6, 12, 22)):
    a = np.asarray(img.getchannel("A"), dtype=np.uint16)
    out = np.empty((a.shape[0], a.shape[1], 4), dtype=np.uint8)
    out[..., 0] = color[0]
    out[..., 1] = color[1]
    out[..., 2] = color[2]
    out[..., 3] = np.clip(a * strength, 0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


_SCRIM_CACHE = {}


def composite_text(frame, idx, local):
    specs = TEXT.get(idx, [])
    if not specs:
        return frame
    for spec in specs:
        if spec.get("scrim", True) and spec.get("scrim_a", 0.34) > 0 and spec["t_in"] <= local <= spec["t_out"]:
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
    dict(fn="scene1", dur=16.0),
    dict(fn="scene2", dur=13.0),
    dict(fn="scene3", dur=4.5),
]


def get_frame(src1, src2, t):
    starts = [0.0, 16.0, 29.0]
    idx = 0
    for i, st in enumerate(starts):
        if t >= st:
            idx = i
    local = t - starts[idx]
    if idx == 0:
        cur = scene1(src1, local, 16.0)
    elif idx == 1:
        cur = scene2(src2, local, 13.0)
    else:
        cur = scene3(local, 4.5)
    # cross-dissolve at boundaries
    TR = 0.55
    if idx > 0 and local < TR:
        if idx == 1:
            prev_img = scene1(src1, 16.0 + local * 0.5, 16.0)
        else:
            prev_img = scene2(src2, 13.0 + local * 0.5, 13.0)
        a = smoothstep(local / TR)
        cur = Image.blend(prev_img, cur, a)
    return cur, idx, local


# ------------------------------------------------------------------- video ---
def main():
    print("[render] loading interiors…", flush=True)
    src1 = load_interior(os.path.join(HERE, "interior1.jpg"), warm=0.02)
    src2 = load_interior(os.path.join(HERE, "interior2.jpg"), warm=0.0)
    vignette, grain = build_overlays()

    total = sum(s["dur"] for s in SCENES)
    n_frames = int(round(total * FPS))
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

    fade_in = 0.55
    fade_out = 0.75
    last_pct = -1

    for f in range(n_frames):
        t = f / FPS
        cur, idx, local = get_frame(src1, src2, t)
        frame = draw_dust(cur, t)
        frame.alpha_composite(grain)
        # vignette only on interiors (not on black ending)
        if idx < 2:
            frame.alpha_composite(vignette)
        frame = composite_text(frame, idx, local)
        rgb = frame.convert("RGB")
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

    # cover: mid scene 1 with text
    cover_t = 11.5
    cf, cidx, clocal = get_frame(src1, src2, cover_t)
    cf = draw_dust(cf, cover_t)
    cf.alpha_composite(grain)
    cf.alpha_composite(vignette)
    cf = composite_text(cf, cidx, clocal)
    cf.convert("RGB").save(os.path.join(HERE, "video", "cover.jpg"), quality=92)
    print("[render] cover -> video/cover.jpg", flush=True)


if __name__ == "__main__":
    main()
