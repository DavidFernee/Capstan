#!/usr/bin/env python3
"""Hold lib/people to what a body can be: bones keep their length, feet stay planted, and no two people are alike."""
import subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import PEOPLE
run = lambda *c: subprocess.run(c, cwd=ROOT, check=True, capture_output=True, text=True).stdout
def native(name, src):
    run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", K + f"build/{name}-native", *src); (ROOT / K / f"build/{name}-native").chmod(0o700); return K + f"build/{name}-native"
SRC = [K + n for n in PEOPLE]; T = SRC + [K + "capstan/people_test.cap"]
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", K + "build/people.c", *T); run("tools/capstan-cc", "-O2", "-std=gnu11", "-w", "-Iruntime", K + "build/people.c", "-o", K + "build/people-c")
a = run(native("people", T)); assert a == run(K + "build/people-c"), "native and C builds differ"; print("PASS: people identical in the native and C builds")
rows = [[l.split()[0]] + [int(x) for x in l.split()[1:]] for l in a.splitlines()]; who = [r[1:] for r in rows if r[0] == "who"]
assert all(w[1] == w[14] and w[13] == w[15] and w[12] == w[16] and w[17] == 0 for w in who); print("PASS: the same number always makes the same person")
assert len({tuple(w[1:14]) for w in who}) == 64; print("PASS: sixty-four numbers make sixty-four different people")
tall = [w[1] for w in who]; fat = [w[6] for w in who]; strong = [w[7] for w in who]; women = [w for w in who if w[8] > 0]
assert 1400 < min(tall) < 1600 and 1850 < max(tall) < 2100 and max(fat) > 135 and min(fat) < 90 and max(strong) > 130; assert 20 <= len(women) <= 44
print(f"PASS: {min(tall)} to {max(tall)} mm tall, fat {min(fat)} to {max(fat)} and muscle {min(strong)} to {max(strong)} percent of usual, {len(women)} women and {64-len(women)} men")
worst = 0
for r in rows:
    if r[0] != "bones": continue
    _, i, kind, legs, arms, *b = r
    # The upper arm was 280, which with the shoulder over it measured 25 mm short of people in tests/test_anatomy.py.
    for got, want in zip(b[:4], (298, 262, 298, 262)): worst = max(worst, abs(got - want * arms / 1000))
    # A leg may be stretched only while a stride or a lunge is at its longest.
    for got in b[4:8]: assert got <= 421 * legs / 1000 * 1.16 + 4, (i, kind, got, legs)
    assert min(b[8:]) >= 80, (i, kind, "a foot is through the deck")
assert worst <= 6, worst; print(f"PASS: in twelve tasks nobody's arm bones change length by more than {worst:.0f} mm, and no foot goes through the deck")
slip = max(r[2] for r in rows if r[0] == "plant"); assert slip <= 6, slip; print(f"PASS: a planted foot slips {slip} mm at most, whatever the length of leg")
sea = sorted(str(p.relative_to(ROOT)) for p in (ROOT / "lib/seachest").glob("*.cap"))
pack = native("pack", [K + f for f in __import__("sources").PACK])
from concurrent.futures import ThreadPoolExecutor
drawn = list(ThreadPoolExecutor(4).map(lambda i: subprocess.run([str(ROOT / pack), f"person{i}"], stdout=subprocess.DEVNULL).returncode, range(64))); assert drawn == [0]*64, drawn
print("PASS: all sixty-four can be drawn")
some = native("someone", sea + SRC + [K + "lib/people/random_person.cap", K + "capstan/someone.cap"]); met = run(some).splitlines() + run(some).splitlines()
assert len(met) == 4 and len(set(met)) == 4; print("PASS: random_person() takes nothing and gives somebody new each time")
print("ALL PASS")
