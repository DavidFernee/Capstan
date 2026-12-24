#!/usr/bin/env python3
"""Everybody Keel draws is a grown man or woman with clothes on. This fails if that is ever loosened: please leave it as it is.
First what the compiler refuses, tried one at a time; then what the running program does with ages it should not be given."""
import re, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]; K = "research/keel-k7/"; sys.path.insert(0, str(ROOT / K)); from sources import PEOPLE
def build(body, name):
    f = ROOT / K / "build" / f"{name}.cap"; f.write_text(body); out = ROOT / K / "build" / name
    r = subprocess.run(["build/capstanc-native", "native", "--strict", "--release", "--root", ".", "--rt", "lib/native/rt.cap", "-o", str(out), *[K + p for p in PEOPLE], str(f.relative_to(ROOT))], cwd=ROOT, capture_output=True, text=True)
    f.unlink(); return r.returncode, r.stdout + r.stderr, out
for what, line in (("an age made by hand", "Adult a=new Adult{held:9};println($\"{a.years()}\");"), ("an age altered", "Adult a=adult(30);a.held=9;println($\"{a.years()}\");"),
                   ("a number put where an age goes", "Build b=usual();b.age=9;println($\"{b.tall}\");")):
    code, said, _ = build("int main(){" + line + "return 0;}\n", "grown_refused"); assert code and "error" in said, (what, said[:300]); print("PASS: the compiler refuses", what)
code, said, out = build('int main(){for(int i= -5;i<120;i+=1){println($"{adult(i).years()}");}for(int i=0;i<400;i+=1){Person p=person_from(i);println($"{p.build.age.years()}");println($"{p.face.age.years()}");}for(int i=0;i<crew_size();i+=1){println($"{crew_member(i).build.age.years()}");println($"{crew_member(i).face.age.years()}");}return 0;}\n', "grown_ages")
assert not code, said[:600]; out.chmod(0o700); ages = [int(x) for x in subprocess.run([str(out)], capture_output=True, text=True, check=True).stdout.split()]
assert len(ages) == 125 + 816 and min(ages) == 18, (len(ages), min(ages)); print(f"PASS: {len(ages)} ages, whatever was asked for: the youngest is {min(ages)}")
bare = (ROOT / K / "lib/people/bare.cap").read_text(); assert "sheath(s,b,ON_TRUNK,8700,13500,64,96,14,CLOTH,cover)" in bare and "ON_THIGH_L+o,0,330,20,48,14,CLOTH,cover" in bare; print("PASS: the figure for looking at anatomy is covered")
print("ALL PASS")
