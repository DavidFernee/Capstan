#!/usr/bin/env python3
"""The native collector's minor/full policy (GENERATIONAL-GC.md section 3), by its counts.

usage: gen_policy_native.py <capstanc>

Two programs are built natively and run with CAPSTAN_GC_STATS=1; the collector's policy is
deterministic for a given program and runtime, so the numbers of minor and full collections
are exact:

- rule 1 (after a minor collection the next comes after what is left of the budget
  B = L + max(L, M), not after a fixed L): a live set that grows to about 25 MiB;
- rule 2 (a collection started by an allocation that, with the old generation, would pass
  B is full): a small live set, then one list grown to 16 MiB, whose last growth is a block
  larger than B;
- the eighth rule (under a heap limit every collection is full once more than an eighth of
  it is bumped): the rule 1 program under CAPSTAN_MAX_HEAP=64M.

Each rule is also removed from a copy of lib/native/rt.cap, and the program that tests it
must then give different counts: a check that cannot tell the rule from its absence would
pass whatever the collector did.
"""
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RT = os.path.join(ROOT, "lib", "native", "rt.cap")

RULE1 = """
int main() {
    List<string> kept = new List<string>();
    int total = 0;
    for (int round = 0; round < 400; round += 1) {
        for (int i = 0; i < 4000; i += 1) {
            string s = "garbage " + int_to_str(i * round);
            if (i % 3 == 0) { kept.push(s); }
            total += s.len();
        }
    }
    println("total " + int_to_str(total + kept.len()));
    return 0;
}
"""

RULE2 = """
int main() {
    List<int> keep = new List<int>();
    for (int i = 0; i < 100000; i += 1) { keep.push(i); }
    int total = 0;
    for (int round = 0; round < 40; round += 1) {
        List<string> junk = new List<string>();
        for (int i = 0; i < 2000; i += 1) { junk.push("garbage " + int_to_str(i + round)); }
        total += junk.len();
    }
    List<int> big = new List<int>();
    for (int i = 0; i < 2000000; i += 1) { big.push(i); }
    println("total " + int_to_str(total + keep.len() + big.len()));
    return 0;
}
"""

# (name, program, its output, expected "minor=.. full=..", text in rt.cap, the rule removed[,
#  extra environment])
CASES = [
    ("rule 1 (young generation is what is left of the budget)", RULE1, "total 22600519\n",
     (10, 7),
     "        int room = rt_gc_budget() - rt_word(RT_D_LIVE);",
     "        int room = rt_word(RT_D_LIVE_AT_FULL);"),
    ("rule 2 (an allocation that would pass the budget gets a full collection)", RULE2,
     "total 2180000\n", (2, 4),
     "        rt_gc_collect(frame, ret, sp, rt_word(RT_D_LIVE) + size > rt_gc_budget());",
     "        rt_gc_collect(frame, ret, sp, false);"),
    # Near the limit the sweep also merges every run of dead blocks (rt_sweep): the blocks are
    # placed differently, and this run makes 13 full collections where it made 12 when each
    # dead block kept its size. Without the eighth rule it still makes 6 minor and 11 full.
    ("the eighth rule (under a heap limit every collection is full above an eighth of it)", RULE1,
     "total 22600519\n", (2, 13),
     "    bool near_limit = rt_word(RT_D_HEAP) - hbase > (rt_word(RT_D_HEAP_END) - hbase) / 8;",
     "    bool near_limit = rt_word(RT_D_HEAP) - hbase > (rt_word(RT_D_HEAP_END) - hbase) / 4;",
     {"CAPSTAN_MAX_HEAP": "64M"}),
]


def counts(capstanc, rt, src, exe, extra_env=None):
    b = subprocess.run([capstanc, "native", "-o", exe, "--rt", rt, src], capture_output=True, text=True)
    if b.returncode != 0:
        return None, None, "build failed: " + (b.stdout + b.stderr)[:400]
    os.chmod(exe, 0o700)
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")}
    env["CAPSTAN_GC_STATS"] = "1"
    env.update(extra_env or {})
    r = subprocess.run([exe], capture_output=True, text=True, timeout=120, env=env)
    m = re.search(r"minor=(\d+) full=(\d+)", r.stderr)
    if r.returncode != 0 or not m:
        return None, None, f"status {r.returncode}: {r.stderr[-300:]!r}"
    return (int(m.group(1)), int(m.group(2))), r.stdout, None


def main():
    capstanc = sys.argv[1]
    rt_text = open(RT).read()
    failures, report = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, program, output, expected, old, new, *rest) in enumerate(CASES):
            extra = rest[0] if rest else None
            src = os.path.join(tmp, f"p{i}.cap")
            with open(src, "w") as f:
                f.write(program)
            got, out, err = counts(capstanc, RT, src, os.path.join(tmp, f"p{i}"), extra)
            if err:
                failures.append(f"{name}: {err}")
                continue
            if out != output:
                failures.append(f"{name}: printed {out!r}, expected {output!r}")
            if got != expected:
                failures.append(f"{name}: minor={got[0]} full={got[1]}, expected minor={expected[0]} full={expected[1]}")
            if rt_text.count(old) != 1:
                failures.append(f"{name}: the rule's text occurs {rt_text.count(old)} times in rt.cap")
                continue
            mutated = os.path.join(tmp, f"rt{i}.cap")
            with open(mutated, "w") as f:
                f.write(rt_text.replace(old, new))
            without, _, err = counts(capstanc, mutated, src, os.path.join(tmp, f"m{i}"), extra)
            if err:
                failures.append(f"{name}, rule removed: {err}")
            elif without == got:
                failures.append(f"{name}: the counts are the same without the rule ({got}), so they do not test it")
            else:
                report.append(f"minor={got[0]} full={got[1]} (without it {without[0]}/{without[1]})")
    if failures:
        print("\n".join(failures))
        return 1
    print("native generational policy: rule 1 " + report[0] + ", rule 2 " + report[1]
          + ", eighth of a 64 MiB limit " + report[2])
    return 0


if __name__ == "__main__":
    sys.exit(main())
