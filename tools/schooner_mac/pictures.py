#!/usr/bin/env python3
"""Pack the pictures that Schooner's desktop is built with, as text that kernel/helm/plate.cap unpacks a few rows at a time.

usage: pictures.py DESIGN DOTS          writes Capstan source: `string plate_text(int which)` and `string harbour_words(int which)`
    DESIGN   examples/shroud/schooner; DOTS   pixels to a point of the screen

A picture is cut into squares of 16 by 16 pixels, and those into blocks of 8 by 8: four that say how light it is, two of
colour at half the size, and, if it is clear in places, four that say how solid it is. Each block is written as JPEG writes
one, as waves (a discrete cosine transform) rounded to steps, but every sign is one letter of 6 bits, so it can be read with
no bits left over. Its colours are multiplied by how solid it is.

    header   width, height, whether parts are clear, each step size: numbers of 2, 2, 1, 1 and 1 letters
    table    for each row of squares, where it starts after the table: 4 letters
    square   0: solid; 1: clear in places, so the last four blocks are there; n > 1: this and the next n - 2 are clear
    block    its mean, less the mean of the last such block in the row: a letter less 31, or 63 and two letters less 2048;
             then for each wave that is there: 0 ends; 1 + 6 * r + v skips r and has one of -3 -2 -1 1 2 3; 61 has a letter
             of how many to skip, and two of its size plus 2048
"""
import pathlib
import sys

import numpy as np
from PIL import Image

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
WAVES = np.array([[np.cos((2 * x + 1) * u * np.pi / 16) * (np.sqrt(1 / 8) if u == 0 else 0.5) for x in range(8)] for u in range(8)])
ORDER = sorted(range(64), key=lambda i: (i // 8 + i % 8, i // 8 if (i // 8 + i % 8) % 2 else i % 8))


def number(n, letters):
    assert 0 <= n < 64 ** letters, n
    return "".join(LETTERS[n >> 6 * k & 63] for k in reversed(range(letters)))


def steps(first, colour):
    """How coarsely each wave is rounded, in its ORDER: the finer it is, the more coarsely."""
    return np.array([first + (i // 8 + i % 8) * (1 + colour) * first // 8 for i in ORDER])


def blocks_of(plane, by):
    """The waves of each block, rounded, as an array [row][column][64]."""
    h, w = plane.shape
    cut = plane.reshape(h // 8, 8, w // 8, 8).transpose(0, 2, 1, 3)
    return np.rint((WAVES @ cut @ WAVES.T).reshape(h // 8, w // 8, 64)[:, :, ORDER] / by).astype(int)


def block(waves, before):
    d = int(waves[0]) - before
    out = LETTERS[d + 31] if -31 <= d <= 31 else "/" + number(d + 2048, 2)
    last = 0
    for i in np.nonzero(waves[1:])[0] + 1:
        v, skip = int(waves[i]), int(i) - last - 1
        if abs(v) <= 3 and skip < 10:
            out += LETTERS[1 + 6 * skip + (v + 3 if v < 0 else v + 2)]
        else:
            out += LETTERS[61] + LETTERS[skip] + number(max(-2048, min(2047, v)) + 2048, 2)
        last = int(i)
    return out + LETTERS[0]


def pack(im, light=5, colour=8):
    w, h = im.size
    wide, high = (w + 15) // 16 * 16, (h + 15) // 16 * 16
    clear = np.asarray(im.getchannel("A")).astype(float) if im.mode == "RGBA" else None
    rgb = np.asarray(im.convert("RGB")).astype(float)
    if clear is not None:
        rgb = rgb * clear[:, :, None] / 255
    pad = ((0, high - h), (0, wide - w))
    r, g, b = (np.pad(rgb[:, :, k], pad, "edge") for k in range(3))
    y = 0.299 * r + 0.587 * g + 0.114 * b
    half = [((c - y) * k).reshape(high // 2, 2, wide // 2, 2).mean((1, 3)) for c, k in ((b, 0.564), (r, 0.713))]
    ys = blocks_of(y - 128, steps(light, 0))
    cs = [blocks_of(c, steps(colour, 1)) for c in half]
    if clear is not None:
        clear = np.pad(clear, pad, "edge")
        als = blocks_of(clear - 128, steps(light, 0))
    rows = []
    for j in range(high // 16):
        out, before, gone = "", [0, 0, 0, 0], 0
        for i in range(wide // 16):
            here = clear[16 * j:16 * j + 16, 16 * i:16 * i + 16] if clear is not None else None
            if here is not None and here.max() == 0:
                gone += 1
                if gone == 62:
                    out, gone = out + LETTERS[gone + 1], 0
                continue
            if gone:
                out, gone = out + LETTERS[gone + 1], 0
            solid = here is None or here.min() == 255
            out += LETTERS[0 if solid else 1]
            for k, l in [(0, ys)] + ([] if solid else [(3, als)]):
                for q in range(4):
                    e = l[2 * j + q // 2, 2 * i + q % 2]
                    out, before[k] = out + block(e, before[k]), int(e[0])
                if k == 0:
                    for c in range(2):
                        e = cs[c][j, i]
                        out, before[1 + c] = out + block(e, before[1 + c]), int(e[0])
        if gone:
            out += LETTERS[gone + 1]
        rows.append(out)
    text, at = number(w, 2) + number(h, 2) + number(clear is not None, 1) + number(light, 1) + number(colour, 1), 0
    for row in rows:
        text += number(at, 4)
        at += len(row)
    return text + "".join(rows)


def main():
    design, dots = pathlib.Path(sys.argv[1]), int(sys.argv[2])
    living, plates, words = design / "pilot/living", [], []
    # The photographs, and the pictures that stand for the harbours in the sheet where one is chosen: 0 to 6.
    for p in [design / f"pilot/keepsakes/photo-{n}.webp" for n in range(3)] + [living / f"{n}-print.webp" for n in range(4)]:
        im = Image.open(p).convert("RGB")
        w, h = min(im.width, im.height * 8 // 5), min(im.height, im.width * 5 // 8)
        im = im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width + w) // 2, (im.height + h) // 2))
        plates.append(pack(im.resize((400 * dots, 250 * dots), Image.LANCZOS)))
    # The harbours that move, from 16 on, 8 for each, with no more dots than the screen can show.
    texts = [(i, t) for i, t in enumerate(plates)]
    for n in range(4):
        lines, plate = (living / f"{n}.txt").read_text().splitlines(), 0
        for i, line in enumerate(lines):
            if not line.startswith("picture "):
                continue
            w, h, fine = map(int, line.split()[1:])
            im, now = Image.open(living / f"{n}-{plate}.webp"), min(fine, dots + 1)
            assert im.size == (w, h), (n, plate)
            w, h = w * now // fine, h * now // fine
            if (w, h) != im.size:
                im = im.convert("RGBa" if im.mode == "RGBA" else "RGB").resize((w, h), Image.BOX)
                im = im.convert("RGBA") if im.mode == "RGBa" else im
            texts.append((16 + 8 * n + plate, pack(im)))
            lines[i], plate = f"picture {w} {h} {now}", plate + 1
        words.append("\\n".join(lines) + "\\n")
    print("export string plate_text(int which) {")
    for i, t in texts:
        print(f'    if (which == {i}) {{ return "{t}"; }}')
    print('    return "";\n}\nexport string harbour_words(int which) {')
    for i, t in enumerate(words):
        print(f'    if (which == {i}) {{ return "{t}"; }}')
    print('    return "";\n}')


if __name__ == "__main__":
    main()
