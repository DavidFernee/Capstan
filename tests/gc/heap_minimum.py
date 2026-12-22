#!/usr/bin/env python3
"""Minimum heaps of the native collector, for programs other than the compiler.

usage: heap_minimum.py <capstanc>

N5 checks that the compiler compiles itself within 64 MiB. A change to the collector's
placement near the limit can help the compiler and hurt other programs: merging every run of
dead blocks (an early version of #1163) let the compiler fit in 43 MiB but made a program
that keeps one short string in three need 54 MiB where it had needed 38 MiB. Near the limit
the collector now relies on three mechanisms (lib/native/rt.cap, rt_sweep): merging runs of
dead blocks, merging only runs of mixed or larger blocks (the merge rule), and the
RT_D_MERGED flag that makes the allocator split merged blocks before it grows the heap.

Each program below must run, with its output unchanged, within a limit a little above the
smallest it needs with the collector of 15 December 2026 (64 KiB resolution):

  program                                     needs    limit    fails within it when (needs then)
  short strings, 1 in 3 kept, 400 rounds      37.69M   40M      every run merged and flag off (53.19M)
  short strings, 1 in 4 kept, 300 rounds      19.81M   20.5M    every run merged (21.00M)
  short strings, 1 in 2 kept, 450 rounds      47.94M   50M      (a guard against regressions)
  records, then short strings (two phases)    25.94M   26.75M   flag off (27.50M); no merging (30.12M)
  records of two sizes, 1 in 3 then 1 in 4/5  36.81M   36.81M   (a known cost, held where it is)

The last program is a known cost of the policy: it needs 35.94M with the collector before
#1163 (no merging), 2.4% less. Runs of equal records larger than 48 bytes merge, and splitting
them for records of another size later wastes a little. Narrowing the rule to runs of mixed
sizes would remove part of that cost (36.19M) but give up much of the two-phase program's gain
(27.44M instead of 25.94M) and made other record programs worse, so the rule stays; the limit
is the smallest heap the program needs now, so that it can get no worse unnoticed.

The smallest heap is not always a threshold: with every run merged, a program can run at one
limit and stop at a slightly larger one, because blocks land in different places. Each limit
here was chosen from a scan in 128 KiB steps: the collector runs the program at every step
from its minimum up, and the control fails at every step from below the limit to above it.

Negative controls: a copy of rt.cap with each mechanism removed in turn must make the
program named for it stop with CWE-400 within its limit, so the check could tell.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RT = os.path.join(ROOT, "lib", "native", "rt.cap")

STRINGS = """
int main() {
    List<string> kept = new List<string>();
    int total = 0;
    for (int round = 0; round < ROUNDS; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            string s = "garbage " + int_to_str(i * round);
            if (i % KEEP == 0) { kept.push(s); }
            total += s.len();
        }
    }
    println("total " + int_to_str(total + kept.len()));
    return 0;
}
"""

PHASES = """
struct F { int a; int b; int c; int d; int e; }
int main() {
    List<F> kf = new List<F>();
    int total = 0;
    for (int round = 0; round < 150; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            F f = new F{a: i, b: round, c: 0, d: 0, e: 0};
            if (i % 3 == 0) { kf.push(f); }
            total += f.a;
        }
    }
    List<string> ks = new List<string>();
    for (int round = 0; round < 200; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            string s = "phase two " + int_to_str(i * round);
            if (i % 4 == 0) { ks.push(s); }
            total += s.len();
        }
    }
    println("total " + int_to_str(total + kf.len() + ks.len()));
    return 0;
}
"""


RECORDS = """
struct F { int a; int b; int c; int d; int e; }
struct G { int a; int b; int c; int d; int e; int f; int g; int h; }
int main() {
    List<F> kf = new List<F>();
    List<G> kg = new List<G>();
    int total = 0;
    for (int round = 0; round < 150; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            F f = new F{a: i, b: round, c: 0, d: 0, e: 0};
            if (i % 3 == 0) { kf.push(f); }
            total += f.a;
        }
    }
    for (int round = 0; round < 150; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            G x = new G{a: i, b: 0, c: 0, d: 0, e: 0, f: 0, g: 0, h: round};
            F y = new F{a: i, b: round, c: 0, d: 0, e: 0};
            if (i % 4 == 0) { kg.push(x); }
            if (i % 5 == 0) { kf.push(y); }
            total += x.a + y.b;
        }
    }
    println("total " + int_to_str(total + kf.len() + kg.len()));
    return 0;
}
"""


def strings(rounds, keep):
    return STRINGS.replace("ROUNDS", str(rounds)).replace("KEEP", str(keep))


# name -> (program, limit)
CASES = {
    "400/3": (strings(400, 3), "40M"),
    "300/4": (strings(300, 4), "20992K"),
    "450/2": (strings(450, 2), "50M"),
    "phases": (PHASES, "27392K"),
    "records": (RECORDS, "37696K"),
}

RULE = "(merge && nblk >= 2 && ((p - run > 256 && largest - smallest > 16) || p - run > 48 * nblk))"
FLAG = "if (p - run <= RT_SMALL_BLOCK) { merged = 1; }"
SWEEP = "    rt_sweep(rt_word(RT_D_GEN) == 0, near_limit);"
# name -> (replacements in rt.cap, the case that must then fail)
CONTROLS = {
    "every run merged, merged blocks passed over (the policy the review rejected)": ([(RULE, "(merge && nblk >= 2)"), (FLAG, "")], "400/3"),
    "every run merged (no merge rule)": ([(RULE, "(merge && nblk >= 2)")], "300/4"),
    "merged blocks passed over (no RT_D_MERGED)": ([(FLAG, "")], "phases"),
    "no merging near the limit": ([(SWEEP, "    rt_sweep(rt_word(RT_D_GEN) == 0, false);")], "phases"),
}


def build(capstanc, rt, src, exe):
    b = subprocess.run([capstanc, "native", "-o", exe, "--rt", rt, src], capture_output=True, text=True)
    if b.returncode != 0:
        return "build failed: " + (b.stdout + b.stderr)[:400]
    os.chmod(exe, 0o700)
    return None


def run(exe, limit):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")}
    if limit:
        env["CAPSTAN_MAX_HEAP"] = limit
    r = subprocess.run([exe], capture_output=True, text=True, timeout=300, env=env)
    return r.returncode, r.stdout, r.stderr


def main():
    capstanc = sys.argv[1]
    rt_text = open(RT).read()
    failures, shown, refs = [], [], {}
    with tempfile.TemporaryDirectory() as tmp:
        srcs = {}
        for name, (program, limit) in CASES.items():
            src = os.path.join(tmp, name.replace("/", "_") + ".cap")
            with open(src, "w") as f:
                f.write(program)
            srcs[name] = src
            exe = src[:-4]
            err = build(capstanc, RT, src, exe)
            if err:
                failures.append(f"{name}: {err}")
                continue
            rc0, out0, err0 = run(exe, None)
            if rc0 != 0 or not out0.startswith("total "):
                failures.append(f"{name}: without a limit: status {rc0}, {out0!r} {err0[-200:]!r}")
                continue
            refs[name] = out0
            rc, out, err = run(exe, limit)
            if rc != 0 or out != out0:
                failures.append(f"{name}: does not run within {limit}: status {rc}, {err.strip()[-200:]!r}")
            else:
                shown.append(f"{name} within {limit}")
        for cname, (edits, case) in CONTROLS.items():
            mutated = rt_text
            for old, new in edits:
                if rt_text.count(old) != 1:
                    failures.append(f"control '{cname}': its text occurs {rt_text.count(old)} times in rt.cap, not once")
                    break
                mutated = mutated.replace(old, new)
            else:
                rtm = os.path.join(tmp, "rt_control.cap")
                with open(rtm, "w") as f:
                    f.write(mutated)
                exe = os.path.join(tmp, "control")
                err = build(capstanc, rtm, srcs[case], exe)
                if err:
                    failures.append(f"control '{cname}': {err}")
                    continue
                rc, out, err = run(exe, CASES[case][1])
                if rc == 0 or "CWE-400" not in err:
                    failures.append(f"control '{cname}': {case} still ran within {CASES[case][1]} (status {rc}): the check does not need that mechanism")
    if failures:
        print("\n".join(failures))
        return 1
    print("native minimum heaps: " + ", ".join(shown) + f"; each of {len(CONTROLS)} mechanisms removed in turn makes its program stop with CWE-400")
    return 0


if __name__ == "__main__":
    sys.exit(main())
