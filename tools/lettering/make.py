#!/usr/bin/env python3
"""Writes Capstan's typefaces as files.

    make.py OUT_DIR [PROGRAM]

PROGRAM is the built tools/lettering/lettering.cap (default build/lettering). For every
typeface it writes NAME.capfont and NAME.ttf. The drawing, both formats and every check are
Capstan's; this script only turns their hexadecimal into files.
"""
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LAUNCH = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]


def ask(program, *words):
    return subprocess.run(LAUNCH + [program, *words], capture_output=True, text=True, check=True).stdout


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    out = sys.argv[1]
    program = os.path.abspath(sys.argv[2] if len(sys.argv) == 3 else os.path.join(ROOT, "build", "lettering"))
    os.makedirs(out, exist_ok=True)
    for line in ask(program, "list").splitlines():
        number, _weight, letters, pairs, name = line.split(" ", 4)
        sizes = []
        for kind in ("capfont", "ttf"):
            data = bytes.fromhex(ask(program, kind, number))
            with open(os.path.join(out, name.replace(" ", "") + "." + kind), "wb") as f:
                f.write(data)
            sizes.append(f"{len(data):,} bytes as .{kind}")
        print(f"{name}: {letters} letters, {pairs} pairs, {', '.join(sizes)}")


if __name__ == "__main__":
    main()
