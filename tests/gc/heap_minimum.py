#!/usr/bin/env python3
"""Minimum heaps of the native collector, for programs other than the compiler.

usage: heap_minimum.py <capstanc>

N5 checks that the compiler compiles itself within 64 MiB. A change to the collector's
placement policy can help the compiler and hurt other programs: merging every run of dead
blocks near the limit (an early version of #1163) let the compiler fit in 43 MiB but made the
first program below, which keeps one short string in three, need 54 MiB where it had needed
38 MiB. Each program here must run, with its expected output, within a heap only a little
larger than the smallest it needs with the collector of 15 December 2026:

  program                                   smallest heap   limit here
  one short string in 3 kept, 400 rounds    37.75 MiB       40 MiB
  one short string in 4 kept, 300 rounds    19.88 MiB       21 MiB
  one short string in 2 kept, 450 rounds    48.00 MiB       50 MiB

Negative control: with the policy above (every run of two or more dead blocks merged near the
limit, and the allocator growing the heap past the merged blocks), the first program must
stop with CWE-400 within its limit, so a check that could not tell the two policies apart
would fail here.
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RT = os.path.join(ROOT, "lib", "native", "rt.cap")

PROGRAM = """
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

# (rounds, one kept in, limit, expected output)
CASES = [(400, 3, "40M", "total 22600519\n"), (300, 4, "21M", None), (450, 2, "50M", None)]

POLICY = "(merge && nblk >= 2 && (p - run > 256 || p - run > 48 * nblk))"
MERGE_ALL = "(merge && nblk >= 2)"
FLAG = "if (p - run <= RT_SMALL_BLOCK) { merged = 1; }"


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
    failures, shown = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (rounds, keep, limit, expected) in enumerate(CASES):
            src = os.path.join(tmp, f"p{i}.cap")
            with open(src, "w") as f:
                f.write(PROGRAM.replace("ROUNDS", str(rounds)).replace("KEEP", str(keep)))
            exe = os.path.join(tmp, f"p{i}")
            err = build(capstanc, RT, src, exe)
            if err:
                failures.append(f"{rounds}/{keep}: {err}")
                continue
            # The output without a limit is the reference (the first case's is also fixed above).
            rc0, out0, err0 = run(exe, None)
            if rc0 != 0 or (expected and out0 != expected):
                failures.append(f"{rounds}/{keep}: without a limit: status {rc0}, {out0!r} {err0[-200:]!r}")
                continue
            rc, out, err = run(exe, limit)
            if rc != 0 or out != out0:
                failures.append(f"one string in {keep} kept, {rounds} rounds: does not run within {limit}: status {rc}, {err.strip()[-200:]!r}")
            else:
                shown.append(f"{rounds}/{keep} within {limit}")
        # Negative control: every run merged near the limit.
        if rt_text.count(POLICY) != 1 or rt_text.count(FLAG) != 1:
            failures.append(f"the merge rule's text occurs {rt_text.count(POLICY)} times and the merged flag's {rt_text.count(FLAG)} times in rt.cap, not once each")
        else:
            mutated = os.path.join(tmp, "rt_merge_all.cap")
            with open(mutated, "w") as f:
                f.write(rt_text.replace(POLICY, MERGE_ALL).replace(FLAG, ""))
            src = os.path.join(tmp, "p0.cap")
            exe = os.path.join(tmp, "m0")
            err = build(capstanc, mutated, src, exe)
            if err:
                failures.append(f"negative control: {err}")
            else:
                rc, out, err = run(exe, CASES[0][2])
                if rc == 0 or "CWE-400" not in err:
                    failures.append(f"negative control: with every run merged, the first program still ran within {CASES[0][2]} (status {rc}): the check does not tell the policies apart")
    if failures:
        print("\n".join(failures))
        return 1
    print("native minimum heaps: " + ", ".join(shown) + "; with every run merged near the limit and the merged blocks passed over, 400/3 stops with CWE-400 within 40M")
    return 0


if __name__ == "__main__":
    sys.exit(main())
