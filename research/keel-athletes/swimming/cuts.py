#!/usr/bin/env python3
"""Writes lib/cuts.cap: the lines of the hair catalogue for the cuts that somebody can be given by
name in the hair's picker or the athletes' barber. `--check` writes nothing and fails if the file differs.
"""
import pathlib
import re
import sys

KEEL = pathlib.Path(__file__).resolve().parents[2]
CATALOGUE = KEEL / "keel-hair/lib/catalogue.cap"
GIVEN = [KEEL / "keel-hair/onto/picker.cap", KEEL / "keel-athletes/lib/barber.cap"]
OUT = pathlib.Path(__file__).resolve().parent / "lib/cuts.cap"
HEAD = """\
// Keel swimming: cuts. The cuts that a made person or an athlete is ever given, and no others: a
// drawn swimmer, with the water and all that they do, is more than the compiler takes when every
// style of the catalogue comes too. Load it in place of keel-hair/lib/catalogue.cap, from which each
// line is taken as it stands. A name that is not here gives a shaved head, as in the catalogue.
// Written by ../cuts.py: do not edit it by hand.
"""


def fewer():
    names = {n for f in GIVEN for n in re.findall(r'"([^"]*)"', f.read_text())}
    out, first = [], True
    for line in CATALOGUE.read_text().splitlines():
        cut = re.match(r'\s*l\.push\(cut\("([^"]*)"', line)
        if line.lstrip().startswith("//") or (cut and not first and cut[1] not in names):
            continue
        first = first and not cut  # the first is what an unknown name gives
        out.append(line)
    return HEAD + "\n".join(out) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--check"]:
        if OUT.read_text() != fewer():
            sys.exit("lib/cuts.cap is not what the hair catalogue says: run swimming/cuts.py")
    else:
        OUT.write_text(fewer())
