#!/usr/bin/env python3
"""Makes bytes of the numbers that lib/sender wrote, for a program that is not ours, such as ffmpeg or a page in a browser.

    ../build/whistles 0 60000 0 0 | python3 -I bytes_of.py 2 > sound            (two bytes to a number, the least first)
    clips | python3 -I bytes_of.py 4 2:480 > clips.bin                          (four, but two for each of the last 480)
    skin ... | python3 -I bytes_of.py skin > somebody.kns                       (as lib/skins says how wide each is)
"""
import sys

BONES = 66      # lib/borne's
CORNER = (3,) * 3 + (2,) * 3 + (4, 1, 2, 2, 2, 1) + (1,) * 8      # what lib/skins sends for each corner


def widths(how, words):
    if how[0] != "skin":
        many = int(how[1].split(":")[1]) if len(how) > 1 else 0
        yield from (int(how[0]) for _ in range(len(words) - many))
        yield from (int(how[1].split(":")[0]) for _ in range(many))
        return
    yield from (4, 4, 4)
    yield from (3 for _ in range(BONES * 3))
    for _ in range(int(words[1])):
        yield from CORNER
    yield from (3 for _ in range(int(words[2]) * 3))


words = sys.stdin.read().split()
each = list(widths(sys.argv[1:], words))
if len(each) != len(words):
    sys.exit(f"bytes_of: {len(words)} numbers where {len(each)} were looked for")
sys.stdout.buffer.write(b"".join(int(word).to_bytes(n, "little") for word, n in zip(words, each)))
