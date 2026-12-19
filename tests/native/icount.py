#!/usr/bin/env python3
"""Exact instruction counting in the native backend (capstanc native --count-instructions).

An instrumented image reports, as the last line of its standard error, the number of
instructions it executed in its own image: `count: instructions=N` (docs/NATIVE-BACKEND.md,
"Counting executed instructions"). This test checks that figure against an independent count
and against its own definition:

  - stepi: the uninstrumented image of each program here is single-stepped with ptrace
    (tests/native/icount/stepi.c, ASLR left on), one step per instruction and per iteration of
    a rep-prefixed string instruction, the exit system call included. The instrumented image's
    figure must equal that count exactly: for straight-line code and loops, string copies and
    comparisons that stop early, the collector's minor and full collections, main's result,
    exit(), a failed run-time check, a bad exit status and a stack overflow.
  - hand-countable: a loop of n iterations counts exactly c + k*n for n = 0, 1, 10, 100, 1000.
  - the same: an instrumented image prints what the uninstrumented one prints, on both
    channels, with the same status; its standard error has exactly one count line, the last.
  - determinism: the same program and input give the same figure in every run (ASLR on), and the
    same build gives the same image.
  - no weakened protection (decision 19): an instrumented image keeps the map's random
    per-process hash key, so a map program's figure varies between runs; and a --release build
    can count.
  - refusals: --count-instructions with --kernel and for the C backend.

Usage: icount.py <root> <capstanc> <cc>
"""
import os
import re
import resource
import subprocess
import sys
import tempfile

COUNT = re.compile(rb"count: instructions=([0-9]+)\n")


def main():
    root, capstanc, cc = sys.argv[1], sys.argv[2], sys.argv[3]
    rt = os.path.join(root, "lib", "native", "rt.cap")
    here = os.path.join(root, "tests", "native", "icount")
    fails = []
    stepped = 0
    with tempfile.TemporaryDirectory() as tmp:
        stepi = os.path.join(tmp, "stepi")
        r = subprocess.run([cc, "-O2", "-o", stepi, os.path.join(here, "stepi.c")], capture_output=True, text=True)
        if r.returncode != 0:
            print("cannot build the stepper: " + r.stderr.strip())
            return 1

        def build(src, out, *flags):
            r = subprocess.run([capstanc, "native", "-o", out, "--rt", rt, *flags, src],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if r.returncode == 0:
                os.chmod(out, 0o755)
            return r

        def pair(src, name):
            plain, inst = os.path.join(tmp, name), os.path.join(tmp, name + ".ic")
            for out, flags in ((plain, ()), (inst, ("--count-instructions",))):
                r = build(src, out, *flags)
                if r.returncode != 0:
                    fails.append(f"{name}: build {' '.join(flags) or 'plain'} failed: {r.stdout.strip()[:300]}")
                    return None
            return plain, inst

        def run(cmd, env, small_stack):
            def limit():
                if small_stack:
                    resource.setrlimit(resource.RLIMIT_STACK, (1 << 20, 1 << 20))
            return subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, timeout=1200, preexec_fn=limit)

        def counted(name, exes, args=(), env=None, small_stack=False, step=True):
            """The instrumented figure, after checking it against the plain run (and stepi)."""
            nonlocal stepped
            plain, inst = exes
            env = {"CAPSTAN_MAX_HEAP": "64M", **(env or {})}
            p = run([plain, *args], env, small_stack)
            i = run([inst, *args], env, small_stack)
            what = f"{name} {' '.join(args)}".strip()
            m = COUNT.search(i.stderr)
            if not m or m.end() != len(i.stderr) or len(COUNT.findall(i.stderr)) != 1:
                fails.append(f"{what}: standard error does not end with exactly one count line: {i.stderr[-200:]!r}")
                return None
            if (i.returncode, i.stdout, i.stderr[:m.start()]) != (p.returncode, p.stdout, p.stderr):
                fails.append(f"{what}: the instrumented image does not behave as the plain one "
                             f"(status {i.returncode} vs {p.returncode})")
                return None
            n = int(m.group(1))
            if step:
                s = run([stepi, plain, *args], env, small_stack)
                # The stepper's figures are the last line of standard output, after the program's.
                got = (s.stdout.splitlines() or [b""])[-1].split()
                if s.returncode != 0 or len(got) != 2 or got[1] != str(p.returncode).encode():
                    fails.append(f"{what}: the stepper failed: {s.stderr.decode(errors='replace').strip()[:200]}")
                    return None
                if int(got[0]) != n:
                    fails.append(f"{what}: reported {n} instructions, single-stepping counted {int(got[0])}")
                    return None
                stepped += 1
            return n

        # Against the stepper.
        for name, env in (("strings", None), ("collect", {"CAPSTAN_GC_STRESS": "5", "CAPSTAN_GC_STATS": "1"})):
            if exes := pair(os.path.join(here, name + ".cap"), name):
                counted(name, exes, env=env)
        if exes := pair(os.path.join(here, "stops.cap"), "stops"):
            for way in ("0", "1", "2", "3"):
                counted("stops", exes, args=(way,))
        if exes := pair(os.path.join(here, "deep.cap"), "deep"):
            counted("deep", exes, small_stack=True)

        # A loop of n iterations: exactly c + k * n.
        figures = {}
        for n in (0, 1, 10, 100, 1000):
            src = os.path.join(tmp, f"loop{n}.cap")
            with open(src, "w") as f:
                f.write("int main() {\n    int s = 0;\n"
                        f"    for (int i = 0; i < {n}; i += 1) {{ s += 3; }}\n"
                        "    if (s < 0) { println(\"never\"); }\n    println(\"done\");\n    return 0;\n}\n")
            if exes := pair(src, f"loop{n}"):
                figures[n] = counted(f"loop{n}", exes)
        if len(figures) == 5 and None not in figures.values():
            k = figures[1] - figures[0]
            if k <= 0 or any(figures[n] != figures[0] + k * n for n in figures):
                fails.append(f"a loop of n iterations is not c + k*n: {figures}")

        # Determinism: three runs give one figure; and the same image twice.
        if exes := pair(os.path.join(here, "strings.cap"), "strings_again"):
            runs = {counted("strings", exes, step=False) for _ in range(3)}
            if len(runs) != 1:
                fails.append(f"strings: the figure differs between runs: {sorted(x for x in runs if x is not None)}")
            again = os.path.join(tmp, "strings.ic2")
            build(os.path.join(here, "strings.cap"), again, "--count-instructions")
            if open(again, "rb").read() != open(exes[1], "rb").read():
                fails.append("strings: two instrumented builds of the same program differ")

        # No weakened protection (decision 19). The map's hash key stays random per process in an
        # instrumented image (CWE-407), so a map program's probe sequences, and its figure, vary:
        # five runs that all agree would mean a fixed key (the chance with a random one is negligible).
        if exes := pair(os.path.join(here, "maps.cap"), "maps"):
            runs = [counted("maps", exes, step=False) for _ in range(5)]
            if None not in runs and len(set(runs)) == 1:
                fails.append(f"maps: five runs gave the same figure {runs[0]}: the hash key is not random per process")
        # A --release build counts too: counting weakens nothing a release build relies on.
        rel_src = os.path.join(here, "stops.cap")
        plain_r, inst_r = os.path.join(tmp, "stops_r"), os.path.join(tmp, "stops_r.ic")
        if build(rel_src, plain_r, "--release").returncode == 0 and \
                build(rel_src, inst_r, "--release", "--count-instructions").returncode == 0:
            counted("stops --release", (plain_r, inst_r), args=("1",))
        else:
            fails.append("--count-instructions with --release does not build")

        # Refusals.
        src = os.path.join(here, "strings.cap")
        for flags, why in ((("--count-instructions", "--kernel"), "--kernel"),):
            out = os.path.join(tmp, "refused")
            if os.path.exists(out):
                os.remove(out)
            r = build(src, out, *flags)
            if r.returncode == 0 or os.path.exists(out):
                fails.append(f"--count-instructions with {why} was not refused")
        r = subprocess.run([capstanc, "build", "-o", os.path.join(tmp, "c.c"), "--count-instructions", src],
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if r.returncode == 0 or "applies to native only" not in r.stdout:
            fails.append("--count-instructions for the C backend was not refused")

    if fails:
        print("\n".join(fails))
        return 1
    print(f"exact instruction counts: {stepped} programs and ways out agree exactly with single-stepping "
          f"(loop: {figures.get(0)} + {figures.get(1, 0) - figures.get(0, 0)} per iteration), deterministic, refusals hold")
    return 0


if __name__ == "__main__":
    sys.exit(main())
