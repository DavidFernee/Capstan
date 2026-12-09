#!/usr/bin/env python3
"""Module identity for module-scoped private names (compiler/checker.cap, scope_modules).

A module's identity is a hash of its normalised path. Checked here:
- the compiler and stage 0 compute the same tag for a path, and the tag is in the names the C
  backend emits for a private name declared in several modules (one name per module);
- two modules whose path hashes collide are refused, by the compiler and by stage 0 (the pair of
  file names in tests/unit/module_identity/ is a real 64-bit FNV-1a collision);
- one file loaded under two spellings of its path is refused;
- a path is normalised before it is hashed.

Usage: module_identity.py <capstanc> <work dir>
"""
import importlib.util
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "tests", "unit", "module_identity")
compiler = os.path.abspath(sys.argv[1])
work = os.path.join(os.path.abspath(sys.argv[2]), "module-identity")
os.makedirs(work, exist_ok=True)

spec = importlib.util.spec_from_file_location("capstan0", os.path.join(ROOT, "bootstrap", "capstan0.py"))
stage0 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage0)


def fail(message):
    print(message)
    sys.exit(1)


def run(args, cwd=HERE):
    r = subprocess.run([compiler] + args, cwd=cwd, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


A, B = "mb4229e583ce4969c.cap", "me33e8680a333e5c8.cap"

# The pair is a collision, and the published FNV-1a test vectors hold.
if stage0.module_tag(A) != stage0.module_tag(B) or A == B:
    fail("the colliding pair no longer collides: %s %s" % (stage0.module_tag(A), stage0.module_tag(B)))
vectors = {"": 0xcbf29ce484222325, "a": 0xaf63dc4c8601ec8c, "foobar": 0x85944171f73967e8}
for text, want in vectors.items():
    got = stage0.module_tag(text)
    digits = "".join("%03d" % ((want >> (b * 8)) & 255) for b in range(7, -1, -1))
    if got != digits:
        fail("stage 0 module_tag(%r) is %s, expected %s (FNV-1a 64)" % (text, got, digits))

# Paths are normalised before they are hashed.
same = ["lib/a.cap", "./lib/a.cap", "lib/./a.cap", "lib/x/../a.cap", "lib//a.cap"]
if len({stage0.module_tag(p) for p in same}) != 1:
    fail("spellings of one path have different tags: %r" % [stage0.module_tag(p) for p in same])
if stage0.module_tag("lib/a.cap") == stage0.module_tag("lib/b.cap"):
    fail("two paths have one tag")

# The compiler refuses two modules with one identity, naming both.
code, out = run(["check", "collide.cap"])
if code != 1 or "have the same identity" not in out or A not in out or B not in out:
    fail("colliding modules were not refused (exit %d): %s" % (code, out[:400]))

# So does stage 0.
decl = lambda name: ("fn", name, [], [], {"export": False, "owner": None})
try:
    stage0.scope_modules([decl("helper"), decl("helper")], [A, B])
    fail("stage 0 accepted two modules with one identity")
except SystemExit as stop:
    if "same identity" not in str(stop):
        fail("stage 0 refused the colliding modules for another reason: %s" % stop)

# One file under two spellings of its path is one module, and is refused as two.
code, out = run(["check", "two.cap", "./one.cap"])
if code != 1 or "two spellings of its path" not in out:
    fail("a file loaded under two spellings was not refused (exit %d): %s" % (code, out[:400]))

# The emitted names: one per module, each with the tag stage 0 computes for that module's path.
c_file = os.path.join(work, "two.c")
code, out = run(["build", "-o", c_file, "two.cap"])
if code != 0:
    fail("two.cap did not compile: %s" % out[:400])
with open(c_file) as fh:
    text = fh.read()
tags = set(re.findall(r"\bfn_0helper_S(\d{24})\b", text))
want = {stage0.module_tag(p) for p in ("two.cap", "one.cap", "sub/three.cap")}
if tags != want:
    fail("emitted helper names carry tags %s, expected %s" % (sorted(tags), sorted(want)))
if re.search(r"\bfn_helper\b", text):
    fail("a private helper declared in three modules was emitted under its bare name")

# The same program by another spelling of the entry path has the same identities.
code, out = run(["build", "-o", c_file, "./sub/../two.cap"])
with open(c_file) as fh:
    again = set(re.findall(r"\bfn_0helper_S(\d{24})\b", fh.read()))
if code != 0 or again != want:
    fail("identities changed with the spelling of the path: %s (exit %d)" % (sorted(again), code))

# Stage 0 gives each module its own helper too, and the program prints what the compiler's does.
py_file = os.path.join(work, "two.py")
r = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "bootstrap", "capstan0.py"), py_file, os.path.join(HERE, "two.cap")],
                   capture_output=True, text=True, timeout=120)
if r.returncode != 0:
    fail("stage 0 did not translate two.cap: %s" % (r.stdout + r.stderr)[:400])
with open(py_file) as fh:
    names = set(re.findall(r"^def (fn_0\d{24}helper)\(", fh.read(), re.M))
if len(names) != 3:
    fail("stage 0 emitted %d module-scoped helpers, expected 3: %s" % (len(names), sorted(names)))
r = subprocess.run([sys.executable, "-I", py_file], capture_output=True, text=True, timeout=120)
if r.stdout.strip() != "1110":
    fail("stage 0's program printed %r, expected 1110" % r.stdout)

print("module identity: tags agree between the compiler and stage 0; a real hash collision and a file under two spellings are refused")
