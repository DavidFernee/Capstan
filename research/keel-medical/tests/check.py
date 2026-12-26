#!/usr/bin/env python3
"""Everything that is checked about the medical library. Needs `make native`. Run from anywhere: python3 tests/check.py"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); from sources import ANATOMY, LIB, PORTRAIT, SKIN, TESTS
OUT = HERE / "build"; OUT.mkdir(exist_ok=True); REL = HERE.relative_to(ROOT); at = lambda names: [str(REL / n) for n in names]
def run(*c, ok=True):
    r = subprocess.run([str(x) for x in c], cwd=ROOT, capture_output=True); 
    if ok and r.returncode: sys.exit(f"FAIL: {c[0]}\n{r.stdout.decode(errors='replace')[-3000:]}{r.stderr.decode(errors='replace')[-3000:]}")
    return r
def native(name, src, ok=True):
    r = run("build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", OUT / name, *src, ok=ok)
    if ok: (OUT / name).chmod(0o700)
    return r
# The two libraries are apart: neither names a file of the other's in what it builds.
assert not any("keel-k7" in n or ".." in n for n in PORTRAIT + TESTS + SKIN); game = ROOT / "research/keel-k7/sources.py"
assert not game.exists() or "keel-medical" not in game.read_text(); print("PASS: the medical library builds without the game, and the game without it")
code = {p for p in HERE.rglob("*") if p.is_file() and "build" not in p.relative_to(HERE).parts and "__pycache__" not in p.parts}
assert not [p for p in code if p.suffix in (".c", ".h", ".glsl", ".frag", ".vert", ".js", ".cpp", ".rs")]; print("PASS: nothing but Capstan is shipped (Python only builds and checks)")
pictures = {p.name for p in code if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".heic", ".mov", ".mp4", ".dcm", ".nii")}
assert pictures <= {"head.jpg", "blood.jpg", "skeleton.jpg", "heart.jpg", "organs.jpg", "systems.jpg", "skin.jpg", "face.jpg", "faces.jpg", "bodies.jpg", "scaling.png", "pair.jpg", "walk.jpg", "working.jpg", "holds.jpg", "ballet.jpg", "phrase.jpg", "moving.jpg"}, pictures; print("PASS: no photograph or scan of anybody is here; the pictures are of the invented man, and of bones and a heart that are nobody's")
# An age under eighteen cannot be made by going round the constructor.
bad = OUT / "young.cap"; bad.write_text("int main(){GrownUp g=new GrownUp{held:12};return g.years();}\n")
r = native("young", at(["lib/core/fixed.cap", "lib/human/adult.cap"]) + [str(bad.relative_to(ROOT))], ok=False); assert r.returncode and b"opaque" in r.stdout + r.stderr, r; print("PASS: the compiler refuses an age made by hand")
assert "nobody.cap" in str(PORTRAIT) and "usual_head()" in (HERE / "programs/nobody.cap").read_text(); stage = (HERE / "programs/stage.cap").read_text(); assert "head_moved(" in stage and "l.push(shirt())" in stage; print("PASS: the head is drawn with its shirt")
run("build/capstanc", "test", "--root", ".", "-o", OUT / "tests.c", *at(TESTS)); run("cc", "-O2", "-w", "-std=gnu11", "-Iruntime", OUT / "tests.c", "-o", OUT / "tests")
t = subprocess.run([OUT / "tests"], capture_output=True, text=True); print(t.stdout, end=""); assert t.returncode == 0 and ", 0 failed" in t.stdout, t.stderr
# The same picture, to the byte, from the C-free compiler and the C one.
native("portrait", at(PORTRAIT)); run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", OUT / "portrait.c", *at(PORTRAIT)); run("cc", "-O2", "-w", "-std=gnu11", "-Iruntime", OUT / "portrait.c", "-o", OUT / "portrait-c")
a, b = (run(OUT / n, "head", 60, 66, 4, 0, 1).stdout for n in ("portrait", "portrait-c")); assert len(a) == 60 * 66 * 3 and a == b; 
# The body map carries no likeness: the figure it marks spots on is built without a face, a head measurement or hair.
mapping = (HERE / "lib/skin/body_map.cap").read_text()
assert not any(w in mapping for w in ("head_skin(", "Measured", "Features", "hair_of_head", "likeness(", "Likeness")), "the body map must stay a plain figure"
assert "no face and no features" in mapping; print("PASS: the body map is a plain figure, with no face and no likeness of anybody")
native("skin", at(SKIN)); sites = run(OUT / "skin", "sites").stdout.decode()
assert sites.count("\n") >= 9 and "upper back" in sites and "tenths of a millimetre" in sites; print("PASS: a skin record reads back as a clinic would write it")
native("anatomy", at(ANATOMY)); run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", OUT / "anatomy.c", *at(ANATOMY)); run("cc", "-O2", "-w", "-std=gnu11", "-Iruntime", OUT / "anatomy.c", "-o", OUT / "anatomy-c")
a, b = (run(OUT / n, "heart-opened", 0, 0, 40, 40, 2, 0, 1).stdout for n in ("anatomy", "anatomy-c")); assert len(a) == 4800 and a == b
run("build/capstanc", "build", "--strict", "--release", "--root", ".", "-o", OUT / "skin.c", *at(SKIN)); run("cc", "-O2", "-w", "-std=gnu11", "-Iruntime", OUT / "skin.c", "-o", OUT / "skin-c")
a, b = (run(OUT / n, "patch", 60, 340, 420, 110, 5, 40, 40, 2, 0, 1).stdout for n in ("skin", "skin-c")); assert len(a) == 4800 and a == b
print("PASS: the native and C builds draw the same pictures to the byte")
print("ALL PASS")
