"""Adds up what players in one room give, and writes a sound file.     adds.py OUT.wav SOUND.txt ...

SOUND.txt: left and right by turns, 48,000 pairs a second, in millionths of a pascal, as rows_sound and piano_sound print them.
The loudest moment is set 1 dB under the most a file can hold; how loud each player is beside the others is never changed. Prints each player's loudness, and theirs together, in dB over 20 millionths of a pascal.
"""
import array, math, sys, wave


def loud(x):
    return 20 * math.log10(max(math.sqrt(sum(v * v for v in x) / max(len(x), 1)), 1e-9) / 20)


parts = []
for name in sys.argv[2:]:
    with open(name, encoding="ascii") as f:
        parts.append(array.array("q", map(int, f.read().split())))
both = array.array("q", bytes(8 * max(map(len, parts))))
for p in parts:
    for i, v in enumerate(p):
        both[i] += v
most = max(1, max(both), -min(both))
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(48000)
    w.writeframes(array.array("h", (round(v * 29204 / most) for v in both)).tobytes())
print("players", " ".join(f"{loud(p):.1f}" for p in parts), "together", f"{loud(both):.1f}", "dB;", f"{len(both) / 96000:.1f} seconds")
