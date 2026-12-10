#!/usr/bin/env python3
"""Fault injection for the native backend's write barriers (GENERATIONAL-GC.md §5).

usage: gen_verify_native.py <capstanc (C backend)> <cc>

For each kind of store the native generator barriers, a copy of compiler/native.cap with
that one barrier removed is compiled (through the C backend) into a compiler, which builds
tests/gc/generational.cap natively. Under CAPSTAN_GC_STRESS=1 and CAPSTAN_GC_GEN_VERIFY=1
the program must stop with the verification mode's CWE-416 report. The unmodified
generator's build must print tests/gc/generational.out at several stress values.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROGRAM = os.path.join(ROOT, "tests", "gc", "generational.cap")
EXPECTED = open(os.path.join(ROOT, "tests", "gc", "generational.out"), "rb").read()
RT = os.path.join(ROOT, "lib", "native", "rt.cap")

INJECTIONS = [
    ("field assignment", "        tpop(g, RDX);\n        store_heap(g, RDX, 8 * fi, RAX);",
     "        tpop(g, RDX);\n        store(g, RDX, 8 * fi, RAX);"),
    ("struct literal field", "store_heap(g, RDX, 8 * field_index(g, e.s, init.s), RAX);",
     "store(g, RDX, 8 * field_index(g, e.s, init.s), RAX);"),
    ("enum payload", "store_heap(g, RDX, 8 * (1 + a), RAX);", "store(g, RDX, 8 * (1 + a), RAX);"),
    ("list element and map update (index store)", "store_heap_obj(g, RAX, 0, RDX, R9);", "store(g, RAX, 0, RDX);"),
    ("list push element", "store_heap_obj(g, RDX, 0, RCX, R9);", "store(g, RDX, 0, RCX);"),
    ("list push growth", "store_heap(g, R8, 16, RAX);", "store(g, R8, 16, RAX);"),
]


def compiler_from(native_src, capstanc, cc, tmp, tag):
    """A compiler whose native generator is native_src. Seachest's module boundary is
    decided by path, so the sources are copied into a tree of the repository's shape."""
    makefile = open(os.path.join(ROOT, "Makefile")).read()
    src = re.search(r"^SRC\s*=\s*(.*)$", makefile, re.M).group(1).split()
    tree = os.path.join(tmp, tag + "-tree")
    for d in ("compiler", "lib"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tree, d))
    open(os.path.join(tree, "compiler", "native.cap"), "w").write(native_src)
    c = os.path.join(tmp, tag + ".c")
    exe = os.path.join(tmp, tag)
    subprocess.run([capstanc, "build", "--seachest-tests", "-o", c] + src, check=True, capture_output=True, cwd=tree)
    subprocess.run([cc, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe],
                   check=True, capture_output=True)
    return exe


def native_build(compiler, tmp, tag):
    out = os.path.join(tmp, tag + ".n")
    subprocess.run([compiler, "native", "-o", out, "--rt", RT, PROGRAM], check=True, capture_output=True)
    os.chmod(out, 0o755)
    return out


def run(exe, stress):
    env = dict(os.environ, CAPSTAN_GC_STRESS=str(stress), CAPSTAN_GC_GEN_VERIFY="1")
    env.pop("CAPSTAN_GC_GEN", None)
    return subprocess.run([exe], capture_output=True, env=env, timeout=600)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    capstanc, cc = sys.argv[1], sys.argv[2]
    native = open(os.path.join(ROOT, "compiler", "native.cap")).read()
    with tempfile.TemporaryDirectory() as tmp:
        clean = native_build(compiler_from(native, capstanc, cc, tmp, "clean"), tmp, "clean")
        for stress in (1, 3, 50):
            r = run(clean, stress)
            if r.returncode != 0 or r.stdout != EXPECTED:
                raise SystemExit(f"FAIL native clean build at CAPSTAN_GC_STRESS={stress}: status {r.returncode} "
                                 + r.stderr.decode(errors="replace")[-500:])
        for i, (what, old, new) in enumerate(INJECTIONS):
            if native.count(old) != 1:
                raise SystemExit(f"FAIL injection '{what}': expected one '{old}', found {native.count(old)}")
            exe = native_build(compiler_from(native.replace(old, new), capstanc, cc, tmp, f"inj{i}"), tmp, f"inj{i}")
            r = run(exe, 1)
            err = r.stderr.decode(errors="replace")
            if r.returncode != 101 or "CWE-416" not in err or "CAPSTAN_GC_GEN_VERIFY" not in err:
                raise SystemExit(f"FAIL injection '{what}': verification mode did not stop it (status {r.returncode}): {err[-400:]}")
        print(f"native generational verification: clean build passes, {len(INJECTIONS)} injected missing barriers stopped")


if __name__ == "__main__":
    main()
