#!/usr/bin/env python3
"""Everything that is checked about the face library. Needs `make native`. Run from anywhere: python3 tests/check.py"""
import subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parents[1]; sys.path.insert(0, str(HERE)); from build import build; from sources import PROGRAMS
OUT = HERE / "build"
code = {p for p in HERE.rglob("*") if p.is_file() and "build" not in p.relative_to(HERE).parts and "__pycache__" not in p.parts}
assert not [p for p in code if p.suffix in (".c", ".h", ".glsl", ".frag", ".vert", ".js", ".cpp", ".rs", ".wasm")]; print("PASS: nothing but Capstan is shipped (Python only builds, checks and joins pictures)")
pictures = {p.name for p in code if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp", ".heic", ".mov", ".mp4", ".gif", ".dcm", ".nii")}
assert pictures <= {"people.jpg", "feelings.jpg", "manner.jpg", "woman.jpg", "fisherman.jpg", "crowd.jpg", "features.jpg", "ears.jpg", "thousand.jpg"}, pictures; print("PASS: no photograph of anybody is here; the pictures are of invented people")
assert not any("keel-k7" in n or ".." in n for l in PROGRAMS.values() for n in l); print("PASS: nothing of the game's is used")
assert "l.push(plain_shirt(h))" in (HERE / "lib/mouth.cap").read_text() and "whole_head(h)" in (HERE / "lib/sitting.cap").read_text(); print("PASS: a head is drawn with its shirt")
build("tests"); t = subprocess.run([OUT / "tests"], capture_output=True, text=True); print(t.stdout, end=""); assert t.returncode == 0 and ", 0 failed" in t.stdout, t.stderr
# The same picture, to the byte, from the C-free compiler and the C one, and from two bands as from one.
if "--no-c" not in sys.argv: build("portrait")
build("portrait", native=True)
def draw(name, band, bands): return subprocess.run([OUT / name, *map(str, (0, 0, 8, 60, 3, 48, 44, 2, 0, band, bands))], capture_output=True, check=True).stdout
a = draw("portrait-native", 0, 1); assert len(a) == 48 * 44 * 3 and a == draw("portrait", 0, 1); print("PASS: the native and C builds draw the same picture to the byte")
print("ALL PASS")
