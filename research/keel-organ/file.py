"""Adds up lists of millionths of a pascal and writes them as a sound file, as loud as it goes. No sound is made here."""
import array
import sys
import wave

out, *parts = sys.argv[1:]
total = None
for name in parts:
    with open(name, encoding="ascii") as f:
        one = array.array("q", map(int, f.read().split()))
    total = one if total is None else array.array("q", map(int.__add__, total, one))
most = max(1, max(total), -min(total))
with wave.open(out, "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(array.array("h", (v * 29000 // most for v in total)).tobytes())
print(f"{len(total) / 96000:.1f} seconds, at most {most / 1e6:.3f} pascals")
