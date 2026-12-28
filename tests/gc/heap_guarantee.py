#!/usr/bin/env python3
"""The heap a limit guarantees, in both runtimes (contract I04, decision G1-C10; matrix B6).

usage: heap_guarantee.py <capstanc> [--search]

programme/native-compiler/HEAP-GUARANTEE.md states, for each runtime, a heap limit within which a
program cannot stop for heap. Neither collector moves objects, so the number of live objects
counts as well as their size. With L the bytes of the live blocks, B their number and s the block
asked for, all just before an allocation, the allocation succeeds if CAPSTAN_MAX_HEAP is at least

  native    L + B * max(4088, s - 8) + s
  C         65536 * (pages with a live small object) + L of the large ones + max(s, 65536)

This test runs one program (PROGRAM) that carries out a list of allocations written as digits in
a string constant, which takes no heap. The same list is followed here by a model that works out
both bounds at every allocation, and the largest is the limit the program is run under. The
model takes every small object of the C runtime to be alone in its page, since where the
collector puts one is not part of the statement.

  1. Random lists, and lists made to waste space, run to the end at exactly that limit.
  2. Lists whose reachable size never passes a sixteenth of a limit stop at that limit with
     CWE-400: a bound on size alone, near the limit, is not a guarantee. The same lists run
     within the bound above, so what fails is the statement by size and not the runtime.

  3. With the full collection that precedes "heap exhausted" taken out of either runtime, the
     bound fails (CONTROLS), so the test can tell.

  4. The three facts the native bound rests on are checked inside the runtime, block by block, in
     a copy of rt.cap with CHECKS added: after each full collection every dead run is one block or
     under 4,096 bytes, no dead run is left at the end, and the blocks add up exactly; no block is
     given with more than 16 spare bytes; and wherever the program does stop, at limits below the
     one that guarantees it, L, B and s counted there are over the limit by the formula. Each
     check has a control: the runtime with that fact broken must be reported (BROKEN).

--search also prints the smallest limit at which each list runs, to show how close the bound is.

Not covered: actors' heaps (they have quotas), CAPSTAN_GC_VERIFY (it keeps dead blocks) and a
machine with less memory or address space than the limit (status 102).
"""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RT = os.path.join(ROOT, "lib/native/rt.cap")

SLOTS = 4096

# Each step is 16 digits: slot (4), length (8), times (4). It makes `times` lists of `length`
# numbers one after another and keeps the last in the slot. Length 0 empties the slot.
PROGRAM = """int number(string s, int from, int n) {
    int v = 0;
    for (int i = from; i < from + n; i += 1) { v = v * 10 + (s.at(i) - '0'); }
    return v;
}

int main() {
    string steps = "STEPS";
    List<int> empty = new List<int>();
    List<List<int>> keep = new List<List<int>>(4096, empty);
    int made = 0;
    for (int at = 0; at < steps.len(); at += 16) {
        int slot = number(steps, at, 4);
        int n = number(steps, at + 4, 8);
        int times = number(steps, at + 12, 4);
        if (n == 0) { keep[slot] = empty; }
        for (int i = 0; n > 0 && i < times; i += 1) {
            keep[slot] = new List<int>(n, slot + 1);
            made += 1;
        }
    }
    int total = 0;
    for (int i = 0; i < keep.len(); i += 1) {
        if (keep[i].len() > 0) { total += keep[i][0] + keep[i][keep[i].len() - 1]; }
    }
    println("made " + int_to_str(made) + " total " + int_to_str(total));
    return 0;
}
"""

# What the program holds besides the lists of the steps: `empty`, `keep`, the strings of the last
# line, what the runtime makes at the start, and lists that were just replaced but whose address
# is still in a register or on the stack (the C collector reads the stack without types).
OTHER_BLOCKS = 16
OTHER_BYTES = 2048

PAGE = 65536
NATIVE_LIST = 48            # a list's own block: header 16, four words
C_LIST = 32
C_SMALL = 2048              # the largest object the C runtime puts in a page with others
ABSTRACT_LIST = 16 + 8 * 2  # CCAM's reachable size: a record of two fields and an array


def up(n, to):
    return (n + to - 1) // to * to


def follow(steps):
    """The two bounds, the largest reachable size (CCAM's measure) and the last line."""
    live = {}
    keep_native, keep_c = 16 + 8 * SLOTS, up(8 * SLOTS, 16)
    l_native = keep_native + OTHER_BYTES
    b_native = 1 + OTHER_BLOCKS
    small, large = OTHER_BLOCKS, keep_c
    size = 16 + 8 * SLOTS
    need_native = need_c = most = made = 0
    replaced = [0, 0]                   # the last two lists replaced, still counted
    for slot, n, times in steps:
        if n == 0:
            old = live.pop(slot, 0)
            if old:
                l_native -= NATIVE_LIST + 16 + 8 * old + 16
                b_native -= 2
                small -= 1 + (8 * old <= C_SMALL)
                large -= 8 * old if 8 * old > C_SMALL else 0
                size -= ABSTRACT_LIST + 16 + 8 * old
                replaced = [replaced[1], old]
            continue
        for turn in range(min(times, 3)):       # the third and later turns are the same
            block = 16 + 8 * n
            ghost = sum(8 * g for g in replaced)
            l = l_native + NATIVE_LIST + ghost + 2 * (NATIVE_LIST + 32)
            b = b_native + 1 + 4
            need_native = max(need_native, l + b * max(4088, block - 8) + block)
            c_small = small + 1 + 4
            need_c = max(need_c, PAGE * c_small + large + ghost + max(8 * n, PAGE))
            old = live.get(slot, 0)
            if old:
                l_native -= NATIVE_LIST + 16 + 8 * old + 16
                b_native -= 2
                small -= 1 + (8 * old <= C_SMALL)
                large -= 8 * old if 8 * old > C_SMALL else 0
                size -= ABSTRACT_LIST + 16 + 8 * old
                replaced = [replaced[1], old]
            live[slot] = n
            l_native += NATIVE_LIST + block + 16    # a block may keep up to 16 spare bytes
            b_native += 2
            small += 1 + (8 * n <= C_SMALL)
            large += 8 * n if 8 * n > C_SMALL else 0
            size += ABSTRACT_LIST + 16 + 8 * n
            most = max(most, size + (ABSTRACT_LIST + 16 + 8 * old if old else 0))
        made += times
    total = sum(2 * (slot + 1) for slot in live)
    return need_native, need_c, most, f"made {made} total {total}\n"


def random_steps(seed, count):
    r = random.Random(seed)
    top = r.choice([40, 300, 1200])
    steps = []
    for _ in range(count):
        slot = r.randrange(top)
        kind = r.random()
        if kind < 0.25:
            steps.append((slot, 0, 1))
        elif kind < 0.75:
            steps.append((slot, r.randrange(1, 40), r.randrange(1, 200)))
        elif kind < 0.97:
            steps.append((slot, r.randrange(200, 1200), r.randrange(1, 40)))
        else:
            steps.append((slot, r.randrange(5000, 60000), 1))
    return steps


def doubling(rounds, width):
    """Fill with one size, keep every other list, go on with twice the size: each round's gaps
    are too small for the next one."""
    steps, n, slot = [], 2, 0
    for _ in range(rounds):
        first = slot
        for _ in range(width):
            steps.append((slot % SLOTS, n, 1))
            slot += 1
        for k in range(first, slot, 2):
            steps.append((k % SLOTS, 0, 1))
        n *= 2
    return steps


def pins_native(count, last):
    """A list of one number kept after each dead one of 4040 bytes: the gaps stay just under the
    4096 bytes from which the native sweep joins them, and none can hold the last request."""
    steps = []
    for k in range(count):
        steps.append((SLOTS - 1, 503, 1))
        steps.append((k, 1, 1))
    steps.append((SLOTS - 1, 0, 1))
    steps.append((SLOTS - 2, last, 1))
    return steps


def pins_c(count, last):
    """One small list kept in each page of small dead ones."""
    steps = []
    for k in range(count):
        steps.append((SLOTS - 1, 2, 2100))
        steps.append((k, 2, 1))
    steps.append((SLOTS - 1, 0, 1))
    steps.append((SLOTS - 2, last, 1))
    return steps


def pages_c(pages):
    """For each size of small object, `pages` pages of dead lists with one kept in each: a page is
    given back only when it is empty, and its room serves only its own size."""
    steps, slot = [], 0
    for size in (2048, 1536, 1024, 768, 512, 384, 256, 192, 128, 96, 64, 48, 32, 16):
        for _ in range(pages):
            steps.append((SLOTS - 1, size // 8, PAGE // size))
            steps.append((slot, size // 8, 1))
            slot += 1
    return steps


# name -> steps, each run at its bound in both runtimes
WITHIN = {
    "churn": [(k % 8, 3, 9999) for k in range(40)],
    "doubling": doubling(9, 256),
    "pins, native": pins_native(1000, 2000),
    "pins, C": pins_c(60, 2000),
}
WITHIN.update({f"random {seed}": random_steps(seed, 1500) for seed in range(6)})

# name -> (runtime, steps, limit): the reachable size stays under a sixteenth of the limit
BEYOND = {
    "small lists that pin 4 KiB each": ("native", pins_native(1000, 2000), 4000000),
    "one list kept in each page, size after size": ("C", pages_c(128), 64 << 20),
}


# runtime -> the edit that takes out the full collection made before the heap is reported
# exhausted. The bound must then fail for "churn": 27 MB of dead lists, a few hundred bytes live.
CONTROLS = {
    "native": ("lib/native/rt.cap", """    rt_gc_collect(frame, ret, sp, true);
    rt_quota_collected(size);
""", ""),
    "C": ("runtime/capstan_gc.h", """        if (!charged) {
            cap_gc_collect_kind(h, 1);
""", """        if (!charged) {
"""),
}


CHECK_CODE = """
// Added by tests/gc/heap_guarantee.py. what: 0 after a full collection, else the block asked for
// when the heap is about to be reported exhausted.
void rt_test_heap(int what) {
    int base = rt_word(RT_D_HEAP_BASE);
    int end = rt_word(RT_D_HEAP);
    int free = rt_word(RT_D_FREE_DESC);
    int live = 0;
    int blocks = 0;
    int run = 0;
    int pieces = 0;
    int p = base;
    if ((base & 7) != 0 || (end & 7) != 0) { rt_panic("TEST: the heap is not aligned", "CWE-787", 0); }
    while (p < end) {
        int size = rt_hword(p + 8);
        if (size < 24 || (size & 7) != 0 || size > end - p) { rt_panic("TEST: a block of a wrong size", "CWE-787", 0); }
        if (rt_hword(p) == free) {
            run += size;
            pieces += 1;
        } else {
            if (run >= 4096 && pieces != 1) { rt_panic("TEST: a long dead run in pieces", "CWE-787", 0); }
            run = 0;
            pieces = 0;
            live += size;
            blocks += 1;
        }
        p += size;
    }
    if (p != end) { rt_panic("TEST: the blocks do not add up", "CWE-787", 0); }
    if (run != 0) { rt_panic("TEST: a dead run left at the end", "CWE-787", 0); }
    if (live != rt_word(RT_D_LIVE)) { rt_panic("TEST: the live bytes do not add up", "CWE-787", 0); }
    if (what > 0) {
        int gap = 4088;
        if (what - 8 > gap) { gap = what - 8; }
        if (live + blocks * gap + what <= rt_word(RT_D_HEAP_END) - base) { rt_panic("TEST: stopped within the bound", "CWE-787", 0); }
    }
}

void rt_test_fit(int block, int size) {
    int spare = rt_hword(block + 8) - size;
    if (spare < 0 || spare > 16) { rt_panic("TEST: a block with more than 16 spare bytes", "CWE-787", 0); }
}

int rt_gc_alloc("""

# (text of rt.cap, how often it occurs, what the copy has instead)
CHECKS = [
    ("\nint rt_gc_alloc(", 1, CHECK_CODE),
    ("    if (b != 0) { return rt_init_block(b, rt_hword(b + 8), desc); }\n", 2,
     "    if (b != 0) { rt_test_fit(b, size); return rt_init_block(b, rt_hword(b + 8), desc); }\n"),
    ("    rt_heap_exhausted();\n    return 0;\n", 1, "    rt_test_heap(size);\n    rt_heap_exhausted();\n    return 0;\n"),
    ("    rt_sweep(rt_word(RT_D_GEN) == 0, near_limit);\n", 1,
     "    rt_sweep(rt_word(RT_D_GEN) == 0, near_limit);\n    if (full) { rt_test_heap(0); }\n"),
]

# what is broken -> (text of rt.cap, what replaces it, the check that must report it)
BROKEN = {
    "long runs stay in pieces": ("if (p - run >= 4096 || (merge", "if ((merge", "a long dead run in pieces"),
    "the last run stays": ("    if (run != 0) { rt_set_word(RT_D_HEAP, run); }\n",
                           "    if (run != 0) { rt_free_block(run, end - run); }\n", "a dead run left at the end"),
    "blocks are not cut": ("    if (got - size >= RT_MIN_BLOCK) {", "    if (got - size >= 65536) {",
                           "a block with more than 16 spare bytes"),
    "the search gives up": ("    while (best == 0 && cur != 0) {", "    while (best == 0 && cur != 0 && seen < 0) {",
                            "stopped within the bound"),
}


def holes(count):
    """One free block of 8 MB behind `count` smaller ones in the list the search walks."""
    steps = [(SLOTS - 1, 1000000, 1), (0, 1, 1)]
    for k in range(1, count):
        steps += [(k, 600, 1), (count + k, 1, 1)]
    steps += [(k, 0, 1) for k in range(1, count)] + [(SLOTS - 1, 0, 1), (SLOTS - 2, 4900, 1)]
    return steps


# Limits that leave the last request of holes() too little room above the blocks: only the 8 MB
# block can serve it, and by the formula it has to.
HOLES = range(8060000, 8360000, 30000)


def checked(capstanc, tmp, failures):
    """Part 4. Returns how many runs were checked, and how many of them stopped."""
    text = open(RT).read()
    for old, times, new in CHECKS:
        if text.count(old) != times:
            failures.append(f"checks: {old.strip()!r} occurs {text.count(old)} times in rt.cap, not {times}")
            return 0, 0
        text = text.replace(old, new)

    def runtime(name, content):
        copy = os.path.join(tmp, "rt " + name)
        shutil.copytree(os.path.dirname(RT), copy)
        path = os.path.join(copy, "rt.cap")
        with open(path, "w") as f:
            f.write(content)
        return path

    rt, runs, stops = runtime("checked", text), 0, 0
    cases = {**WITHIN, "holes": holes(40)}
    for name, steps in cases.items():
        need, _, most, want = follow(steps)
        exe, err = build(capstanc, tmp, "checked " + name, steps, rt=rt, only_native=True)
        if err:
            failures.append(f"checks, {name}: {err}")
            continue
        # From the limit that guarantees the program down to one that cannot hold what it reaches,
        # and odd ones, which are not a multiple of the 8 bytes blocks are.
        limits = {need, need - 1, most * 2 + 3, most * 3 // 2, most * 5 // 4 + 5, most, most // 2 + 1}
        for limit in sorted(limits.union(HOLES if name == "holes" else ())):
            rc, out, err = run(exe["native"], limit)
            stopped = rc == 101 and "CWE-400" in err
            if "TEST:" in err or not (stopped or (rc == 0 and out == want)) or (stopped and limit == need):
                failures.append(f"checks, {name} at {limit} bytes: status {rc}, {out!r} {err.strip()[-200:]!r}")
            runs += 1
            stops += stopped
    if not 0 < stops < runs:
        failures.append(f"checks: {stops} of {runs} runs stopped; some should and some should not")
    for name, (old, new, report) in BROKEN.items():
        if text.count(old) != 1:
            failures.append(f"broken, {name}: its text occurs {text.count(old)} times in rt.cap, not once")
            continue
        changed = runtime(name, text.replace(old, new))
        found = []
        for case in ("holes", "doubling", "random 0"):
            need = follow(cases[case])[0]
            exe, err = build(capstanc, tmp, "broken", cases[case], rt=changed, only_native=True)
            if err:
                found.append(err)
                break
            for limit in (*(HOLES if case == "holes" else ()), need, need // 2, need // 4):
                rc, _, err = run(exe["native"], limit)
                found.append(f"{rc} {err.strip()[-100:]}")
                if "TEST: " + report in err:
                    break
            else:
                continue
            break
        else:
            failures.append(f"broken, {name}: not reported as {report!r}: {found}")
            continue
        if "TEST: " + report not in found[-1]:
            failures.append(f"broken, {name}: {found[-1]}")
    return runs, stops


def build(capstanc, tmp, name, steps, rt=RT, runtime=os.path.join(ROOT, "runtime"), only_native=False):
    text = "".join(f"{s:04}{n:08}{t:04}" for s, n, t in steps)
    base = os.path.join(tmp, re.sub(r"\W+", "_", name))
    with open(base + ".cap", "w") as f:
        f.write(PROGRAM.replace("STEPS", text))
    cc = os.environ.get("CC", os.path.join(ROOT, "tools/capstan-cc"))
    commands = [[capstanc, "native", "-o", base + ".native", "--rt", rt, base + ".cap"],
                [capstanc, "build", "-o", base + ".c", base + ".cap"],
                [cc, "-O2", "-std=gnu11", "-w", "-I" + runtime, base + ".c", "-o", base + ".C"]]
    for cmd in commands[:1] if only_native else commands:
        b = subprocess.run(cmd, capture_output=True, text=True)
        if b.returncode != 0:
            return None, "build failed: " + (b.stdout + b.stderr)[:400]
    os.chmod(base + ".native", 0o700)
    return {"native": base + ".native", "C": base + ".C"}, None


def run(exe, limit):
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")}
    env["CAPSTAN_MAX_HEAP"] = str(limit)
    r = subprocess.run([exe], capture_output=True, text=True, timeout=300, env=env)
    return r.returncode, r.stdout, r.stderr


def smallest(exe, high):
    low = 0
    while high - low > 4096:
        mid = (low + high) // 2
        if run(exe, mid)[0] == 0:
            high = mid
        else:
            low = mid
    return high


def main():
    capstanc, search = sys.argv[1], "--search" in sys.argv[2:]
    failures, within, beyond = [], 0, []
    with tempfile.TemporaryDirectory() as tmp:
        cases = [(name, steps, None) for name, steps in WITHIN.items()]
        cases += [(name, steps, (kind, limit)) for name, (kind, steps, limit) in BEYOND.items()]
        for name, steps, stop in cases:
            need_native, need_c, most, want = follow(steps)
            exes, err = build(capstanc, tmp, name, steps)
            if err:
                failures.append(f"{name}: {err}")
                continue
            for kind, need in (("native", need_native), ("C", need_c)):
                rc, out, err = run(exes[kind], need)
                if rc != 0 or out != want:
                    failures.append(f"{name}, {kind}: stops within its bound of {need} bytes: status {rc}, {out!r} {err.strip()[-200:]!r}")
                else:
                    within += 1
                if search:
                    print(f"{name}, {kind}: reachable {most}, bound {need}, runs from {smallest(exes[kind], need)}")
            if stop:
                kind, limit = stop
                if most * 16 > limit:
                    failures.append(f"{name}: reaches {most} bytes, more than a sixteenth of {limit}")
                rc, out, err = run(exes[kind], limit)
                if rc != 101 or "CWE-400" not in err:
                    failures.append(f"{name}, {kind}: expected to stop at {limit} bytes: status {rc}, {out!r} {err.strip()[-200:]!r}")
                else:
                    beyond.append(f"{kind} {most} of {limit}")
        for kind, (path, old, new) in CONTROLS.items():
            text = open(os.path.join(ROOT, path)).read()
            if text.count(old) != 1:
                failures.append(f"control, {kind}: its text occurs {text.count(old)} times in {path}, not once")
                continue
            copy = os.path.join(tmp, "control " + kind)
            shutil.copytree(os.path.join(ROOT, os.path.dirname(path)), copy)
            changed = os.path.join(copy, os.path.basename(path))
            with open(changed, "w") as f:
                f.write(text.replace(old, new))
            steps = WITHIN["churn"]
            exes, err = build(capstanc, tmp, "control", steps, **({"rt": changed} if kind == "native" else {"runtime": copy}))
            if err:
                failures.append(f"control, {kind}: {err}")
                continue
            need = follow(steps)[0 if kind == "native" else 1]
            rc, out, err = run(exes[kind], need)
            if rc != 101 or "CWE-400" not in err:
                failures.append(f"control, {kind}: without the last full collection it should stop at {need} bytes: status {rc}, {out!r}")
        runs, stops = checked(capstanc, tmp, failures)
    if failures:
        print("\n".join(failures))
        return 1
    print(f"heap guarantee: {within} runs at exactly the limit that guarantees them; size alone does not ({', '.join(beyond)} bytes reachable, and stops); {runs} more with every block checked, {stops} of which stopped, each beyond the formula; {len(BROKEN)} broken runtimes reported")
    return 0


if __name__ == "__main__":
    sys.exit(main())
