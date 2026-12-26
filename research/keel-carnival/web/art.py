#!/usr/bin/env python3
"""The ghost train's painted pictures, all drawn here by rule, none taken from anywhere.   art.py OUTPUT.webp     eight squares one above another, as lib/ghosttrain's screen_ and picture_ number them (ART)
0 sooty brick   1 wallpaper with moths   2 a wood at night   3 the railway's poster   4 graves and hills by moonlight   5 stars   6 a portrait   7 the front's painted night"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

N, S = 512, 1024; luck = np.random.default_rng(1912); hue = lambda h: (h >> 16 & 255, h >> 8 & 255, h & 255)
def cloud(n, w=S, seed=0):                                                   # soft noise that meets itself at the edges, n lumps across
    r = np.random.default_rng(seed + n).random((n, n)); r = np.tile(r, (3, 3)); im = Image.fromarray((r * 255).astype('u1')).resize((w * 3, w * 3), Image.BICUBIC); return np.asarray(im.crop((w, w, w * 2, w * 2)), float) / 255
def noise(seed=0): return .5 * cloud(4, seed=seed) + .3 * cloud(11, seed=seed) + .2 * cloud(37, seed=seed)
def mix(a, b, k): return np.asarray(a, float) * (1 - k[..., None]) + np.asarray(b, float) * k[..., None]
def picture(a): return Image.fromarray(np.clip(a, 0, 255).astype('u1'))
def wash(im, seed, much=.35): a = np.asarray(im, float); return picture(a * (1 - much / 2 + much * noise(seed))[..., None])
def sky(top, low, power=1.0): k = np.linspace(0, 1, S)[:, None] ** power * np.ones((1, S)); return mix(hue(top), hue(low), k)
def font(size, slant=False): return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSerif{'-Bold'}.ttf", size)
def middle(d, y, text, size, fill, x=S / 2, wide=None):
    f = font(size); w = d.textlength(text, font=f)
    if wide and w > wide: f = font(int(size * wide / w)); w = d.textlength(text, font=f)
    d.text((x - w / 2, y), text, font=f, fill=fill)
def moon(im, x, y, r, face=True, wrap=False):
    glow = Image.new('L', im.size); ImageDraw.Draw(glow).ellipse((x - r * 1.7, y - r * 1.7, x + r * 1.7, y + r * 1.7), fill=110); im.paste(Image.new('RGB', im.size, hue(0xA8B8E0)), (0, 0), glow.filter(ImageFilter.GaussianBlur(r * .5)))
    d = ImageDraw.Draw(im); d.ellipse((x - r, y - r, x + r, y + r), fill=hue(0xF4ECC8)); q = r / 100; ink = hue(0x6A6480)
    if not face: return
    for e in (-1, 1): d.arc((x + e * 40 * q - 22 * q, y - 34 * q, x + e * 40 * q + 22 * q, y + 4 * q), 10, 170, fill=ink, width=max(2, int(6 * q)))
    d.line([(x + 4 * q, y - 20 * q), (x - 10 * q, y + 22 * q), (x + 6 * q, y + 24 * q)], fill=ink, width=max(2, int(5 * q))); d.arc((x - 40 * q, y + 4 * q, x + 40 * q, y + 60 * q), 20, 160, fill=ink, width=max(2, int(7 * q)))
def branch(d, x, y, turn, long, wide, fill, rng, deep=0, wrap=True):
    if deep > 8 or wide < 1: return
    u, v = x + long * np.sin(turn), y - long * np.cos(turn)
    for o in ((-S, 0, S) if wrap else (0,)): d.line([(x + o, y), (u + o, v)], fill=fill, width=max(1, int(wide))); d.ellipse((u + o - wide / 2, v - wide / 2, u + o + wide / 2, v + wide / 2), fill=fill)
    for _ in range(2 if deep else 1): branch(d, u, v, turn + rng.normal(0, .42), long * rng.uniform(.72, .92), wide * rng.uniform(.58, .76), fill, rng, deep + 1, wrap)
def brick():
    a = np.zeros((S, S, 3)); rows, cols = 32, 10; h, w = S / rows, S / cols; yy, xx = np.mgrid[:S, :S]; r = (yy // h).astype(int); x = xx + (r % 2) * w / 2; c = (x // w).astype(int) % cols; k = np.random.default_rng(5).random((rows, cols, 3)); own = k[r, c]; e = np.minimum(np.minimum(yy % h, h - yy % h), np.minimum(x % w, w - x % w)) + (noise(3) - .5) * 5; mortar = np.clip((3.6 - e) / 2, 0, 1)
    a = mix(hue(0x5A2C22), hue(0x7A4030), own[..., 0]) * (.62 + .5 * own[..., 1:2]); a = mix(a, hue(0x34302E), mortar); soot = np.clip(noise(8) * 2.2 - .75, 0, 1); a = mix(a, hue(0x120F10), soot * .75); a *= (.85 + .3 * cloud(150, seed=4))[..., None]; return picture(a)
def paper():
    im = wash(picture(np.ones((S, S, 3)) * hue(0x2C1A3A)), 21, .3); d = ImageDraw.Draw(im); gold, dim = hue(0x8E7038), hue(0x4E2E5E)
    def moth(cx, cy, r, c):
        for e in (-1, 1):
            up = [(cx, cy - r * .2), (cx + e * r * .5, cy - r * .85), (cx + e * r * 1.15, cy - r * .95), (cx + e * r * 1.05, cy - r * .3), (cx + e * r * .55, cy + r * .05), (cx, cy + r * .1)]; low = [(cx, cy), (cx + e * r * .7, cy + r * .1), (cx + e * r * .75, cy + r * .6), (cx + e * r * .35, cy + r * .95), (cx + e * r * .15, cy + r * .4)]
            for p in (up, low): d.polygon(p, fill=c); d.line(p + p[:1], fill=hue(0xC8A860), width=3)
            d.ellipse((cx + e * r * .72 - r * .15, cy - r * .7, cx + e * r * .72 + r * .15, cy - r * .4), fill=hue(0x2C1A3A), outline=hue(0xC8A860), width=3); d.arc((cx + (0 if e > 0 else -r * .5), cy - r * 1.2, cx + (r * .5 if e > 0 else 0), cy - r * .5), 180 if e > 0 else 270, 270 if e > 0 else 360, fill=hue(0xC8A860), width=4)
        d.ellipse((cx - r * .09, cy - r * .45, cx + r * .09, cy + r * .7), fill=hue(0xC8A860))
    for gx in (0, 1, 2):
        for gy in (0, 1, 2):
            for o in (0, 1):
                x, y = (gx + o * .5) * S / 2, (gy + o * .5) * S / 2
                for t in np.linspace(0, 2 * np.pi, 16, endpoint=False): u, v = x + 200 * np.cos(t), y + 215 * np.sin(t); d.ellipse((u - 9, v - 9, u + 9, v + 9), fill=dim); d.arc((u - 34, v - 34, u + 34, v + 34), np.degrees(t) - 60, np.degrees(t) + 90, fill=dim, width=6)
                moth(x, y, 96, gold)
    return im
def hills(a, seed, base, high, colour):
    im = picture(a); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); x = np.arange(0, S + 8, 8); y = sum(r.uniform(.3, 1) / k * np.sin(2 * np.pi * k * x / S + r.uniform(0, 6)) for k in range(1, 7)); y = base - high * y / abs(y).max(); d.polygon(list(zip(x, y)) + [(S, S), (0, S)], fill=hue(colour)); return im, np.interp(np.arange(S), x, y)
def stars(im, many, low, seed):
    d = ImageDraw.Draw(im); r = np.random.default_rng(seed)
    for _ in range(many):
        x, y, s = r.uniform(0, S), r.uniform(0, low), r.uniform(1, 3.4); d.ellipse((x - s, y - s, x + s, y + s), fill=hue(0xE6E8FF))
        if s > 3: d.line((x - 10, y, x + 10, y), fill=hue(0xC8D0FF), width=2); d.line((x, y - 10, x, y + 10), fill=hue(0xC8D0FF), width=2)
def wood():
    im = picture(sky(0x0A1030, 0x1E5A6A, 1.4)); stars(im, 60, 420, 3); r = np.random.default_rng(31)
    for layer, (c, n, w) in enumerate([(0x1C4658, 9, 26), (0x123040, 7, 44), (0x070D18, 5, 74)]):
        d = ImageDraw.Draw(im)
        for i in range(n): branch(d, (i + r.uniform(.2, .8)) * S / n, S + 10, r.normal(0, .08), 230 + layer * 20, w * r.uniform(.7, 1.1), hue(c), r)
        mist = Image.fromarray((np.clip(np.linspace(-.9, .8, S)[:, None] + noise(40 + layer) * .4, 0, 1) * (110 - layer * 25)).astype('u1')); im.paste(Image.new('RGB', im.size, hue(0x4A9AA0)), (0, 0), mist)
    d = ImageDraw.Draw(im)
    for _ in range(26):                                                      # eyes among the trees, in twos
        x, y, s, c = r.uniform(30, S - 30), r.uniform(420, 940), r.uniform(4, 11), hue(int(r.choice([0xFFE24A, 0xFF7A2A, 0x7CFFB0, 0xFF4A6A])))
        for e in (-1, 1): d.ellipse((x + e * s * 1.7 - s, y - s * .8, x + e * s * 1.7 + s, y + s * .8), fill=c); d.ellipse((x + e * s * 1.7 - s * .25, y - s * .7, x + e * s * 1.7 + s * .25, y + s * .7), fill=(5, 5, 10))
    return im
def graves():
    im = picture(sky(0x0C1238, 0x5A6AA8, 1.1)); stars(im, 110, 500, 9); moon(im, 730, 210, 92)
    for seed, base, high, c in [(2, 560, 70, 0x33457E), (6, 660, 60, 0x223064), (13, 770, 46, 0x141C40)]:
        im, y = hills(np.asarray(im, float), seed, base, high, c); d = ImageDraw.Draw(im); r = np.random.default_rng(seed); far = (base - 480) / 300
        for i in range(22):
            x = int(r.uniform(0, S)); b = y[x] + r.uniform(4, 40) * (1 + far); s = 9 + 22 * far * r.uniform(.7, 1.3); k = hue([0x7F92C8, 0x8FA6D0, 0xA4C0D8][min(2, int(far * 2.6))])
            for o in (-S, 0, S):
                if i % 4 == 0: d.rectangle((x + o - s * .16, b - s * 2.2, x + o + s * .16, b), fill=k); d.rectangle((x + o - s * .6, b - s * 1.7, x + o + s * .6, b - s * 1.38), fill=k)
                else: d.rectangle((x + o - s * .5, b - s, x + o + s * .5, b), fill=k); d.ellipse((x + o - s * .5, b - s * 1.5, x + o + s * .5, b - s * .5), fill=k)
        if seed == 6:                                                        # a chapel on the hill, one window lit
            b = y[250] + 14; d.rectangle((205, b - 80, 300, b), fill=hue(0x0A0E26)); d.polygon([(198, b - 80), (252, b - 130), (307, b - 80)], fill=hue(0x0A0E26)); d.rectangle((285, b - 150, 322, b), fill=hue(0x0A0E26)); d.polygon([(280, b - 150), (303, b - 250), (327, b - 150)], fill=hue(0x0A0E26)); d.ellipse((240, b - 62, 264, b - 38), fill=hue(0xFFC050)); d.rectangle((240, b - 50, 264, b - 18), fill=hue(0xFFC050))
    r = np.random.default_rng(77); branch(ImageDraw.Draw(im), 520, S + 20, .1, 200, 60, hue(0x05070F), r); return im
def poster():
    im = picture(sky(0x101A48, 0x6A4A90, 1.2)); stars(im, 60, 560, 14); moon(im, 512, 380, 200); d = ImageDraw.Draw(im)
    # The line goes up to it, on a trestle, with a train.
    p = [(1024 - 60 - 700 * t ** .8, 860 - 420 * t ** 1.6) for t in np.linspace(0, 1, 30)]
    for (x, y), (u, v) in zip(p, p[1:]): d.line((x, y, u, v), fill=hue(0xE8C060), width=9); d.line((x, y, x, 900), fill=hue(0x2A2050), width=6); d.line((x, y + 40, u, v + 100), fill=hue(0x2A2050), width=4)
    for i, c in enumerate([0x101010, 0xA02828, 0xA02828, 0xA02828]): x, y = p[17 - i * 3]; u, v = p[18 - i * 3]; t = np.array([u - x, v - y]) / np.hypot(u - x, v - y); q = np.array([t[1], -t[0]]) * (1 if t[1] > 0 else 1); q = np.array([-t[1], t[0]]); q = q if q[1] < 0 else -q; b = [tuple(np.array([x, y]) + t * a * 34 + q * h) for a, h in ((-1, 8), (1, 8), (1, 52), (-1, 52))]; d.polygon(b, fill=hue(c)); [d.ellipse((*(np.array([x, y]) + t * a * 18 + q * 32 - 7), *(np.array([x, y]) + t * a * 18 + q * 32 + 7)), fill=hue(0xFFE08A)) for a in (-1, 1)]
    d.rectangle((0, 0, S, 132), fill=hue(0x7A1A24)); middle(d, 18, 'LUNAR LINE', 92, hue(0xF6E6B8), wide=900); d.rectangle((0, 850, S, S), fill=hue(0xF0E2B8)); middle(d, 862, 'THE LAST TRAIN', 80, hue(0x7A1A24), wide=900); middle(d, 952, 'one way only, 31 October 1912', 44, hue(0x241A30), wide=860); d.rectangle((10, 10, S - 11, S - 11), outline=hue(0xF0E2B8), width=16)
    old = np.asarray(im, float) * np.array([1, .93, .78]); return wash(picture(old), 60, .5)
def sitter(who):                                                                 # one of four who hang in the sleeping car
    back, coat, hair, skin = [(0x4A3A2A, 0x14121A, 0x1A1416, 0x9AA08E), (0x24423E, 0x3A1428, 0xC8C4B8, 0xA8A498), (0x3C2442, 0x1E2A34, 0x6A2A18, 0x8E9C94), (0x4A2A22, 0x101010, 0x2A2A30, 0x8C8A7C)][who]; w = [1, .92, 1.1, .84][who]; ink, shade = hue(0x1A1416), tuple(int(v * .5) for v in hue(skin)); hair_ = hue(hair)
    yy, xx = np.mgrid[:S, :S] / S; far = np.hypot(xx - .5, (yy - .42) * .9); im = picture(mix(hue(back), hue(0x0C0A0A), np.clip(far * 2, 0, 1))); d = ImageDraw.Draw(im); X = lambda v: 512 + (v - 512) * w
    if who in (1, 2): d.ellipse((X(300), 130, X(724), 640), fill=hair_)
    d.polygon([(130, S), (220, 800), (400, 730), (624, 730), (804, 800), (894, S)], fill=hue(coat)); d.rectangle((X(450), 600, X(574), 770), fill=shade)
    if who in (1, 2): d.polygon([(400, 735), (624, 735), (512, 960)], fill=hue(skin)); [d.ellipse((512 + q * 26 - 11, 775 + 40 * (1 - (q / 4) ** 2) - 11, 512 + q * 26 + 11, 775 + 40 * (1 - (q / 4) ** 2) + 11), fill=hue(0xE8E0D0)) for q in range(-4, 5)]
    else: d.polygon([(420, 730), (604, 730), (512, 940)], fill=hue(0xC8C0AA)); d.polygon([(470, 760), (554, 760), (512, S)], fill=hue([0x5A1420, 0, 0, 0x2A3A5A][who]))
    d.ellipse((X(352), 215, X(672), 690), fill=hue(skin))
    if who != 3: d.pieslice((X(330), 170, X(694), 560), 180, 360, fill=hair_); d.ellipse((X(372), 285, X(652), 640), fill=hue(skin))
    if who == 0: [d.polygon([(X(512 + e * 182), 350), (X(512 + e * 127), 330), (X(512 + e * 132), 520), (X(512 + e * 167), 500)], fill=hair_) for e in (-1, 1)]
    if who == 3: d.rectangle((X(370), 60, X(654), 300), fill=ink); d.rectangle((X(290), 286, X(734), 318), fill=ink); d.rectangle((X(370), 246, X(654), 286), fill=hue(0x5A1420))
    for e in (-1, 1): x = 512 + e * 70; d.ellipse((x - 48, 372, x + 48, 452), fill=shade); d.ellipse((x - 30, 392, x + 30, 436), fill=hue(0xE8E2C8)); d.arc((x - 54, 338, x + 54, 420), 200, 340, fill=ink, width=14 if who in (0, 3) else 7)
    d.polygon([(504, 420), (486, 520), (540, 520)], fill=tuple(int(v * .8) for v in hue(skin)))
    if who == 0: d.polygon([(400, 556), (512, 536), (624, 556), (590, 580), (512, 562), (434, 580)], fill=ink); d.arc((452, 560, 572, 610), 190, 350, fill=hue(0x4A2A2A), width=10)
    elif who == 3: d.polygon([(X(380), 560), (X(644), 560), (X(600), 760), (512, 840), (X(424), 760)], fill=hue(0xB8B4A8)); d.ellipse((462, 580, 562, 616), fill=hue(0x3A1A1A))
    else: d.polygon([(456, 586), (512, 572), (568, 586), (512, 612)], fill=hue(0x6A1A24)); d.line((456, 588, 568, 588), fill=ink, width=5)
    im = im.filter(ImageFilter.GaussianBlur(4)); a = np.asarray(im, float); crack = np.abs(cloud(17, seed=9 + who) - .5) < .012; a[crack] *= .55; return wash(picture(a), 90 + who, .5)
def portrait():
    im = Image.new('RGB', (S, S)); [im.paste(sitter(k).resize((S // 2, S // 2), Image.LANCZOS), (k % 2 * S // 2, k // 2 * S // 2)) for k in range(4)]; return im
def night():
    im = picture(sky(0x1A1850, 0x9A5A98, 1.3)); stars(im, 130, 640, 23); r = np.random.default_rng(3); d = ImageDraw.Draw(im)
    for _ in range(9):
        x, y, s = r.uniform(80, 940), r.uniform(120, 520), r.uniform(14, 34)
        for e in (-1, 1): d.polygon([(x, y), (x + e * s, y - s * .6), (x + e * s * 2.2, y - s * .1), (x + e * s * 1.7, y + s * .15), (x + e * s * 1.2, y + s * .05), (x + e * s * .7, y + s * .4), (x + e * s * .3, y + s * .2), (x, y + s * .6)], fill=hue(0x0C0A20))
    for seed, base, high, c in [(4, 720, 70, 0x4A3A80), (9, 830, 60, 0x2C2458), (17, 930, 44, 0x140F2C)]: im, _ = hills(np.asarray(im, float), seed, base, high, c)
    d = ImageDraw.Draw(im); branch(d, 860, S, -.12, 190, 46, hue(0x0C0A1A), np.random.default_rng(8)); branch(d, 80, S, .15, 170, 38, hue(0x0C0A1A), np.random.default_rng(12)); return wash(im, 70, .3)
def heaven(): im = picture(sky(0x080A20, 0x141440)); stars(im, 200, S, 88); return im


if __name__ == '__main__':
    out = Image.new('RGB', (N, N * 8))
    for i, f in enumerate([brick, paper, wood, poster, graves, heaven, portrait, night]): out.paste(f().resize((N, N), Image.LANCZOS), (0, i * N))
    out.save(sys.argv[1], quality=84, method=6)
