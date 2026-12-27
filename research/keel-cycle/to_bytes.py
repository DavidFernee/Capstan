#!/usr/bin/env python3
"""Makes bytes of a rider or a bicycle that was written out, for a program that is not in Capstan. lib/written.cap gives the form.

    build/write_rider 5 1 60000 1500 8000 1000 | python3 -I to_bytes.py rider_60000.kfm rider_8000.kfm rider_1000.kfm
    build/write_bicycle 50 17 60000 | python3 -I to_bytes.py bicycle.kbk

The programs send their numbers as text, because a Capstan program may not send out bytes that it worked out. A Capstan program
reads that text as it is, with keel-athletes' lib/figures: `received(text)`, and `next(4)` for what this file calls four bytes.
"""
import sys

RIDER, SWELLS, BICYCLE = (int.from_bytes(name, "little") for name in (b"KFM1", b"KGV1", b"KBK1"))
BONES = 66


class Numbers:
    """The numbers in a text, taken in order and kept as bytes."""

    def __init__(self, text):
        self.all, self.at, self.out = [int(word) for word in text.split()], 0, bytearray()

    def take(self, *widths):
        """Keeps one number for each width, in bytes, and gives back the last."""
        for width in widths:
            if self.at >= len(self.all):
                sys.exit("to_bytes: this was cut short")
            number = self.all[self.at]
            self.out += number.to_bytes(width, "little")
            self.at += 1
        return number

    def named(self, *names):
        if self.take(4) not in names:
            sys.exit("to_bytes: this is not what write_rider or write_bicycle writes")
        return self.all[self.at - 1]

    def shape(self):
        corners, triangles = self.take(4), self.take(4)
        for _ in range(corners):
            self.take(3, 3, 3, 2, 2, 2, 4, *[1] * 9)
        for _ in range(triangles):
            self.take(3, 3, 3)

    def rider(self):
        poses = self.take(2)
        self.take(2, 2)
        for _ in range(poses):
            self.take(*[4] * (BONES * 12), 1, 3, 3, 3, 4, 4, 4)
        self.take(2)
        self.shape()
        self.named(SWELLS)
        things = self.take(2)
        for _ in range(poses * things):
            self.take(2)
        for _ in range(self.take(4)):
            self.take(3, 1, *[2] * 6)

    def bicycle(self):
        self.take(*[4] * 72)
        for _ in range(self.take(1)):
            self.take(1, 3, 3, 3, 4, 4, 4)
            self.shape()


def main(names):
    numbers = Numbers(sys.stdin.read())
    for name in names:
        numbers.out = bytearray()
        if numbers.named(RIDER, BICYCLE) == RIDER:
            numbers.rider()
        else:
            numbers.bicycle()
        with open(name, "wb") as file:
            file.write(numbers.out)
    if numbers.at != len(numbers.all):
        sys.exit("to_bytes: there is more than one file for each name")


main(sys.argv[1:])
