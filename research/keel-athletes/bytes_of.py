#!/usr/bin/env python3
"""Makes bytes of the numbers that lib/sender wrote, for a program that is not ours, such as ffmpeg.

    ../build/whistles 0 60000 0 0 | python3 -I bytes_of.py 2 > sound     (two bytes to a number, the least first)
"""
import sys

each = int(sys.argv[1])
for line in sys.stdin:
    sys.stdout.buffer.write(b"".join(int(word).to_bytes(each, "little") for word in line.split()))
