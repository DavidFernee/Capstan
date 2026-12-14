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
RT = os.path.join(ROOT, "lib", "native", "rt.cap")

INJECTIONS = [
    ("field assignment", "        tpop(g, RDX);\n        store_heap(g, RDX, 8 * fi, RAX);",
     "        tpop(g, RDX);\n        store(g, RDX, 8 * fi, RAX);"),
    ("list element and map update (index store)", "store_heap_obj(g, RAX, 0, RDX, R9);", "store(g, RAX, 0, RDX);"),
    ("list push element", "store_heap_obj(g, RDX, 0, RCX, R9);", "store(g, RDX, 0, RCX);"),
    ("list push growth", "store_heap(g, R8, 16, RAX);", "store(g, R8, 16, RAX);"),
    ("grant arguments (nx_authorize)", "store_heap(g, RDX, 80, RAX);", "store(g, RDX, 80, RAX);", "grant_roots"),
]
PROGRAMS = ("generational", "grant_roots")


def compiler_from(native_src, capstanc, cc, tmp, tag):
    """A compiler whose native generator is native_src. Seachest's module boundary is
    decided by path, so the sources are copied into a tree of the repository's shape."""
    makefile = open(os.path.join(ROOT, "Makefile")).read()
    src = re.search(r"^SRC\s*=\s*(.*)$", makefile, re.M).group(1).split()
    tree = os.path.join(tmp, tag + "-tree")
    for d in ("compiler", "lib"):
        shutil.copytree(os.path.join(ROOT, d), os.path.join(tree, d))
    # The privileged table this build wrote (make), as the Makefile's SRC names it.
    os.makedirs(os.path.join(tree, "build"), exist_ok=True)
    shutil.copy(os.path.join(ROOT, "build", "privileged_table.cap"), os.path.join(tree, "build", "privileged_table.cap"))
    open(os.path.join(tree, "compiler", "native.cap"), "w").write(native_src)
    c = os.path.join(tmp, tag + ".c")
    exe = os.path.join(tmp, tag)
    # A changed native.cap is not pinned, so a variant compiler is a test of the compiler, built
    # by the test compiler with its sources named under --privileged-tests (CSOURCE-V0.2 §12, B).
    subprocess.run([capstanc, "build", "--privileged-tests", "-o", c] + src, check=True, capture_output=True, cwd=tree)
    subprocess.run([cc, "-O0", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", exe],
                   check=True, capture_output=True)
    return exe


def native_build(compiler, tmp, tag, prog="generational"):
    out = os.path.join(tmp, tag + ".n")
    src = os.path.join(ROOT, "tests", "gc", prog + ".cap")
    # Decision 18: a compiler built here reads its sources only through the directories
    # bin/capstan-launch opens and passes.
    launch = [sys.executable, "-I", "-S", os.path.join(ROOT, "bin", "capstan-launch")]
    subprocess.run(launch + [compiler, "native", "-o", out, "--rt", RT, src], check=True, capture_output=True)
    os.chmod(out, 0o700)  # owner-only: the binary lives in a private temp directory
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
        clean_compiler = compiler_from(native, capstanc, cc, tmp, "clean")
        for prog in PROGRAMS:
            clean = native_build(clean_compiler, tmp, "clean-" + prog, prog)
            expected = open(os.path.join(ROOT, "tests", "gc", prog + ".out"), "rb").read()
            for stress in (1, 3, 50):
                r = run(clean, stress)
                if r.returncode != 0 or r.stdout != expected:
                    raise SystemExit(f"FAIL native clean build of {prog} at CAPSTAN_GC_STRESS={stress}: status "
                                     f"{r.returncode} " + r.stderr.decode(errors="replace")[-500:])
        for i, inj in enumerate(INJECTIONS):
            what, old, new = inj[0], inj[1], inj[2]
            prog = inj[3] if len(inj) > 3 else "generational"
            if native.count(old) != 1:
                raise SystemExit(f"FAIL injection '{what}': expected one '{old}', found {native.count(old)}")
            exe = native_build(compiler_from(native.replace(old, new), capstanc, cc, tmp, f"inj{i}"), tmp, f"inj{i}", prog)
            r = run(exe, 1)
            err = r.stderr.decode(errors="replace")
            if r.returncode != 101 or "CWE-416" not in err or "CAPSTAN_GC_GEN_VERIFY" not in err:
                raise SystemExit(f"FAIL injection '{what}': verification mode did not stop it (status {r.returncode}): {err[-400:]}")
        print(f"native generational verification: clean builds pass, {len(INJECTIONS)} injected missing barriers stopped")


if __name__ == "__main__":
    main()
