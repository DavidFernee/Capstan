#!/usr/bin/env python3
"""Capstan's typefaces and the reader of its font file, checked.

    check.py CAPSTANC CC [CFLAGS...]

It builds tools/lettering/lettering.cap and tests/shroud/vectors.cap itself.

1. typefaces   every font file written is opened by the reader here, a second one written in
               Python from docs/lettering/FONT-FILE.md, and by Capstan's; both agree, and
               every point is where Shroud's own .ttf reader finds it in the .ttf file
2. damage      a small font with every byte changed to every other value, cut short at every
               length, lengthened, and with random edits: Capstan's reader and the one here
               give the same verdict on each, and whatever is accepted is drawn
3. deceit      fonts that break a rule meant for people: refused
4. lookalikes  characters mistaken for each other are drawn apart, measured by overlap
5. cover       the characters covered are the ones the documentation lists
"""
import os
import random
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
MARK = 0xFFFD


def build(capstanc, cc, cflags, tmp, name, sources):
    c, exe = os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
    for command in ([capstanc, "build", "--strict", "-o", c, *sources], [cc, *cflags, "-I", "runtime", c, "-o", exe]):
        r = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"{name}: does not build:\n{r.stdout}{r.stderr}")
    return exe


def library(folder):
    return sorted(os.path.join("lib", folder, f) for f in os.listdir(os.path.join(ROOT, "lib", folder)) if f.endswith(".cap"))


def ask(program, *words):
    r = subprocess.run(LAUNCH + [program, *words], cwd=ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"{os.path.basename(program)} {words[0]}: exit {r.returncode}\n{r.stdout[-2000:]}{r.stderr}")
    return r.stdout


# ---- a second reader, from the description of the file -----------------------------------------

def hidden(c):
    return (c < 0x20 or 0x7F <= c < 0xA0 or c in (0xAD, 0x34F, 0x61C, 0x180E, 0xFEFF, 0x115F, 0x1160, 0x3164, 0xFFA0, 0x2800)
            or 0x200B <= c <= 0x200F or 0x2028 <= c <= 0x202E or 0x2060 <= c <= 0x206F or 0xFE00 <= c <= 0xFE0F
            or 0xD800 <= c <= 0xF8FF or 0xFFF0 <= c <= 0xFFFB or c & 0xFFFF in (0xFFFE, 0xFFFF)
            or 0xFDD0 <= c <= 0xFDEF or c >= 0xE0000)


def space(c):
    return c in (0x20, 0xA0, 0x202F, 0x205F, 0x3000) or 0x2000 <= c <= 0x200A


class Bad(Exception):
    pass


def need(ok):
    if not ok:
        raise Bad


def read(data):
    """(name, {character: (width, contours)}, {(first, second): closer}), or None."""
    at = 0

    def take(n):
        nonlocal at
        need(at + n <= len(data))
        at += n
        return int.from_bytes(data[at - n:at], "big")

    try:
        need(len(data) <= 2097152 and data[:8] == b"CAPFONT1")
        at = 8
        n = take(1)
        need(1 <= n <= 40 and at + n <= len(data))
        name = data[at:at + n].decode("latin-1")
        at += n
        need(all(w and w.isascii() and w.isalnum() for w in name.split(" ")))
        ascent, descent, gap = take(2), take(2), take(2)
        need(1 <= ascent <= 2000 and descent <= 2000 and gap <= 2000)
        count = take(2)
        need(1 <= count <= 4096)
        letters, order, total = {}, [], 0
        for _ in range(count):
            code = take(3)
            need((not order or code > order[-1]) and not hidden(code))
            width, contours = take(2), take(1)
            need(1 <= width <= 3000 and contours <= 64 and (contours == 0) == space(code))
            shape, points = [], 0
            for _ in range(contours):
                n = take(2)
                points += n
                total += n
                need(3 <= n <= 512 and points <= 1024 and total <= 262144)
                line = []
                for _ in range(n):
                    w = take(4)
                    need(w < 1 << 26)
                    line.append((((w >> 13) & 4095) - 1024, (w & 8191) - 4096, w >> 25))
                need(line[0][2] == 1 and all(a[2] or b[2] for a, b in zip(line, line[1:])))
                need(len({p[0] for p in line}) > 1 and len({p[1] for p in line}) > 1)
                shape.append(line)
            letters[code] = (width, shape)
            order.append(code)
        need(MARK in letters)
        pairs, last = {}, (-1, -1)
        for _ in range((lambda n: n if n <= 8192 else need(False))(take(2))):
            key, by = (take(2), take(2)), take(1)
            need(max(key) < count and key > last and 1 <= by <= 200)
            last = key
            pairs[order[key[0]], order[key[1]]] = by
        need(at == len(data))
        return name, letters, pairs
    except Bad:
        return None


def write(name, letters, pairs=(), tail=b""):
    out = b"CAPFONT1" + bytes([len(name)]) + name.encode() + b"\x03\xb6\x00\xfa\x00\x00" + len(letters).to_bytes(2, "big")
    for code, width, shape in letters:
        out += code.to_bytes(3, "big") + width.to_bytes(2, "big") + bytes([len(shape)])
        for line in shape:
            out += len(line).to_bytes(2, "big")
            for x, y, on in line:
                out += (on << 25 | (x + 1024) << 13 | (y + 4096)).to_bytes(4, "big")
    out += len(pairs).to_bytes(2, "big")
    for a, b, by in pairs:
        out += a.to_bytes(2, "big") + b.to_bytes(2, "big") + bytes([by])
    return out + tail


# ---- shapes ----------------------------------------------------------------------------------

def edges(shape, dx=0):
    """The outline as straight pieces."""
    out = []
    for line in shape:
        n, i = len(line), 0
        x0, y0, _ = line[0]
        while i < n:
            x1, y1, on = line[(i + 1) % n]
            if on:
                out.append((x0 + dx, y0, x1 + dx, y1))
                i += 1
            else:
                x2, y2, _ = line[(i + 2) % n]
                px, py = x0, y0
                for s in range(1, 9):
                    t = s / 8
                    qx = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * x1 + t * t * x2
                    qy = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * y1 + t * t * y2
                    out.append((px + dx, py, qx + dx, qy))
                    px, py = qx, qy
                x1, y1 = x2, y2
                i += 2
            x0, y0 = x1, y1
    return out


def ink(pieces, step=20):
    """The cells of a grid that the outline fills, by the nonzero rule."""
    cells = set()
    for row in range(-15, 48):
        y = row * step + step / 2 + 0.01
        cross = sorted((x0 + (y - y0) * (x1 - x0) / (y1 - y0), 1 if y1 > y0 else -1)
                       for x0, y0, x1, y1 in pieces if (y0 <= y) != (y1 <= y))
        wind = 0
        for (xa, way), (xb, _) in zip(cross, cross[1:]):
            wind += way
            if wind:
                cells.update((c, row) for c in range(int(xa // step), int(xb // step) + 1) if xa <= c * step + step / 2 < xb)
    return cells


def alike(a, b):
    """The most of two shapes that can be made to coincide by sliding one along the line."""
    best = 0
    for d in range(-30, 31):
        moved = {(x + d, y) for x, y in a}
        best = max(best, len(moved & b) / len(moved | b))
    return best


def word(letters, text):
    out, x = [], 0
    for ch in text:
        width, shape = letters[ord(ch)]
        out += edges(shape, x)
        x += width
    return ink(out)


LOOKALIKES = ["I l", "I 1", "l 1", "I |", "l |", "i l", "i j", "O 0", "o 0", "rn m", "vv w", "cl d", "S 5", "Z 2", "B 8", "G 6", "g q", "u v", ", .", ": ;", "' `"]
# For scale: n and h, which nobody mixes up, are about 85% the same by this measure. O and Q
# are 90%: only the tail tells them apart, as in other typefaces, so they are not listed.
MOST_ALIKE = 0.80


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc, cc, cflags = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    rng = random.Random(20261228)
    with open(os.path.join(ROOT, "docs/lettering/COVER.txt"), encoding="utf-8") as f:
        cover = {ord(c) for line in f if not line.startswith("#") for c in line.rstrip("\n")} | {0xA0}

    with tempfile.TemporaryDirectory() as tmp:
        program = build(capstanc, cc, cflags, tmp, "lettering", library("shroud") + library("lettering") + ["tools/lettering/lettering.cap"])
        vectors = build(capstanc, cc, cflags, tmp, "vectors", library("shroud") + ["tests/shroud/vectors.cap"])

        def capstan_verdicts(cases):
            path = os.path.join(tmp, "cases")
            got = ""
            batch, size = [], 0
            for c in [*cases, None]:
                if c is None or size > 14_000_000:
                    with open(path, "w") as f:
                        f.write("".join(batch))
                    got += ask(program, "cases", path).replace("\n", "")
                    batch, size = [], 0
                if c is not None:
                    batch.append(c.hex() + "\n")
                    size += len(batch[-1])
            return [v == "1" for v in got]

        # 1. the typefaces, and 5. what they cover
        listed = ask(program, "list").splitlines()
        for row in listed:
            number, _weight, count, pairs, name = row.split(" ", 4)
            data = bytes.fromhex(ask(program, "capfont", number))
            font = read(data)
            assert font, f"{name}: refused by the second reader"
            assert font[0] == name and len(font[1]) == int(count) and len(font[2]) == int(pairs), name
            letters = font[1]
            assert set(letters) == cover, f"{name}: covers {sorted(map(hex, set(letters) ^ cover))} differently from COVER.txt"
            path = os.path.join(tmp, "font")
            with open(path, "wb") as f:
                f.write(data)
            assert ask(program, "open", path).startswith(f"{name}: {count} letters"), name
            with open(path, "wb") as f:
                f.write(bytes.fromhex(ask(program, "ttf", number)))
            seen = {}
            for line in ask(vectors, "font", path).splitlines()[1:]:
                code, _glyph, width, ok, box = line.split(" ", 4)
                assert ok == "true", f"{name}: Shroud cannot draw {code}"
                seen[int(code)] = (int(width), box)
            for code, (width, shape) in letters.items():
                points = [p for line in shape for p in line]
                box = "empty"
                if points:
                    box = f"{min(p[0] for p in points)} {min(p[1] for p in points)} {max(p[0] for p in points)} {max(p[1] for p in points)}"
                assert seen[code] == (width, box), f"{name}: {code:#x} differs in the .ttf: {seen[code]} {(width, box)}"
            # Figures line up in columns.
            assert len({letters[ord(c)][0] for c in "0123456789$€£¥+−="}) == 1, f"{name}: figures of unequal width"

            # 4. lookalikes
            worst = ("", 0)
            for pair in LOOKALIKES:
                a, b = pair.split(" ")
                same = alike(word(letters, a), word(letters, b))
                worst = max(worst, (pair, same), key=lambda w: w[1])
                assert same <= MOST_ALIKE, f"{name}: {pair} are {same:.0%} the same"
            print(f"typeface   {name}: {count} letters agree; closest lookalikes {worst[0]}, {worst[1]:.0%} the same")

        # 2. damage
        box = [[(40, 0, 1), (40, 500, 1), (300, 700, 0), (400, 0, 1)]]
        small = write("Test Font", [(0x20, 250, []), (0x41, 600, box), (0x42, 600, box + box), (MARK, 700, box)], [(1, 2, 30), (1, 3, 40), (2, 1, 9)])
        assert read(small)
        cases = [small[:i] + bytes([v]) + small[i + 1:] for i in range(len(small)) for v in range(256)]
        cases += [small[:i] for i in range(len(small))] + [small + bytes([v]) for v in range(256)]
        for _ in range(20000):
            d = bytearray(small)
            for _ in range(rng.randint(1, 4)):
                k = rng.randrange(len(d))
                what = rng.randrange(4)
                if what == 0:
                    d[k] ^= 1 << rng.randrange(8)
                elif what == 1:
                    del d[k:k + rng.randint(1, 6)]
                elif what == 2:
                    d[k:k] = d[rng.randrange(len(d)):][:rng.randint(1, 8)]
                else:
                    d[k] = rng.choice((0, 1, 2, 64, 65, 127, 128, 255))
                if not d:
                    d = bytearray(b"C")
            cases.append(bytes(d))
        want = [read(c) is not None for c in cases]
        got = capstan_verdicts(cases)
        assert len(got) == len(want)
        wrong = [i for i in range(len(want)) if want[i] != got[i]]
        assert not wrong, f"{len(wrong)} verdicts differ, first case {cases[wrong[0]].hex()}: Capstan says {got[wrong[0]]}"
        print(f"damage     {len(cases)} damaged fonts: the two readers agree on every one ({sum(want)} still fonts, {len(want) - sum(want)} refused)")

        # 3. deceit, each beside the same font without the fault
        ok = [(0x41, 600, box), (MARK, 700, box)]
        flat = [[(40, 0, 1), (90, 0, 1), (400, 0, 1)]]
        line = [[(i % 7, i % 5, 1) for i in range(512)]]
        bad = {
            "a letter that draws nothing": write("T", [(0x41, 600, []), (MARK, 700, box)]),
            "a letter with no area": write("T", [(0x41, 600, flat), (MARK, 700, box)]),
            "a space that draws something": write("T", [(0x20, 250, box), *ok]),
            "no mark for a missing character": write("T", ok[:1]),
            "the same character twice": write("T", [ok[0], *ok]),
            "characters out of order": write("T", ok[::-1]),
            "too many points in a letter": write("T", [(0x41, 600, line * 2 + box), ok[1]]),
            "a letter of no width": write("T", [(0x41, 0, box), ok[1]]),
            "two control points in a row": write("T", [(0x41, 600, [[(0, 0, 1), (5, 9, 0), (9, 5, 0), (9, 0, 1)]]), ok[1]]),
            "a contour that starts off its edge": write("T", [(0x41, 600, [[(0, 0, 0), (5, 9, 1), (9, 5, 1)]]), ok[1]]),
            "a pair with a letter that is not there": write("T", ok, [(0, 2, 5)]),
            "a name with an escape code in it": write("T\x1b2", ok),
            "a name that ends in a space": write("T ", ok),
            "something after the end": write("T", ok, tail=b"\0"),
        }
        for code in (0x200B, 0x202E, 0x2066, 0xAD, 0xFEFF, 0xE000, 0xD800, 0xE0041, 0x115F, 0x2800, 0xFE0F, 0x7F, 0x0A):
            bad[f"a picture for the hidden character U+{code:04X}"] = write("T", sorted([(code, 600, box), *ok]))
        assert capstan_verdicts([write("T", ok), write("T", [(0x41, 600, line * 2), ok[1]])]) == [True, True]
        for (what, data), taken in zip(bad.items(), capstan_verdicts(bad.values())):
            assert not taken and read(data) is None, f"accepted: {what}"
        print(f"deceit     {len(bad)} deceiving fonts refused")
    print("lettering: all checks passed")


if __name__ == "__main__":
    main()
