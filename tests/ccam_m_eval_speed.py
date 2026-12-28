#!/usr/bin/env python3
"""CCAM v0.2-M evaluator, migration plan step 2.2: the same machine, faster.

Step 2.2 changed how verification/ccam_m_eval.cap runs, not what it does: instructions are
dispatched on integer opcodes decoded once, the reachable size at an allocation is summed over
the objects marked (not over every object ever allocated), and a value just made is stored
without a second copy. This test checks that claim against the evaluator as it was before the
change, kept byte for byte in tests/ccam/eval-base/ccam_m_eval.cap.base (commit BASE_COMMIT,
checked by its SHA-256), and measures the speed of both.

1. Differential, generated programs: verification/ccam_m_eval_diff.cap (imported by
   verification/ccam_m_eval_bench.cap, so one -O2 build per evaluator serves this and the
   speed check) is built against each evaluator and every run is printed with
   verification/ccam_m_eval_dump.cap (outcome, steps, peak reachable size, heap, reclamation
   and wiping log, exit wiping, status and trace). The two outputs must be identical. The
   programs allocate in callees with live references in the frames below, use a globals
   record, boxes, variant groups and match_tag, and hold secret byte strings (exit wiping); a
   fixed program allocates at depth 2 at the edge of a 130- and 150-byte heap guarantee.
2. Differential, the existing vectors: the vector files VECTOR_FILES are built against each
   evaluator with the test kit's run_with printing every machine it runs; the tests must pass
   and the outputs must be identical.
3. Negative controls: each of MUTANTS is a deliberately wrong evaluator (a fast path that skips
   a failed admission or the peak, a collector that does not wipe, a wrong opcode, an envelope
   that ignores the frames below the top or the globals, a peak off by one at depth > 1, exit
   wiping miscounted). Each must be told apart from the old evaluator by the first 300
   generated programs and the shared ones (the binary given one argument).
4. Speed: verification/ccam_m_eval_bench.cap's fixed workloads, built with -O2 as bin/capstan
   builds, run in their own processes (best of RUNS), against both evaluators; each run repeats
   its workload in-process so that it lasts at least about 0.2 s. The new one must reach
   SPS_FLOOR steps per second and RATIO_FLOOR times the old one's speed on each workload; a
   miss is measured once more before it fails.

The old evaluator is compiled in a scratch copy of verification/ in which it replaces the new one;
nothing in the tree is changed. When a later step changes the evaluator's behaviour on purpose,
that step replaces the base copy (and BASE_COMMIT and BASE_SHA256) in the same pull request and
says why; the generated programs use only instructions both evaluators have.

Run: python3 -I tests/ccam_m_eval_speed.py (after make; it needs build/capstanc and
build/ccam_pins.cap). Prints one "pass" line per check, or the failures, and exits 1 on failure.
"""
import concurrent.futures
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
PINS = os.path.join(ROOT, "build", "ccam_pins.cap")
STDLIB = os.path.join(ROOT, "lib", "std")
CC = os.environ.get("CC", "cc")

BASE = os.path.join(ROOT, "tests", "ccam", "eval-base", "ccam_m_eval.cap.base")
BASE_COMMIT = "f54d8c67d035497d04bfe3155baea6577a078e9d"
BASE_SHA256 = "bdaee4bcfcaeacc64564306f7b8705432a6908e08a264c1137902309def2bafd"

VECTOR_FILES = ["ccam_m_eval_tests.cap", "ccam_m_heap_tests.cap", "ccam_m_g1_tests.cap"]

# (name, text in the new evaluator, replacement): each must be detected.
MUTANTS = [
    ("admission skipped", 'if (after > m.config.heap_guarantee) { return ccam_m_fault(m, "heap_exhausted"); }',
     'if (after > m.config.heap_guarantee && m.allocations % 3 != 0) { return ccam_m_fault(m, "heap_exhausted"); }'),
    ("peak skipped", "if (after > m.peak_reachable) { m.peak_reachable = after; }",
     "if (after > m.peak_reachable && m.allocations % 5 != 0) { m.peak_reachable = after; }"),
    ("reclaimed bytes not wiped",
     "            for (int k = 0; k < o.bytes.len(); k += 1) { o.bytes[k] = 0; }\n            bool wiped = true;",
     "            bool wiped = true;"),
    ("wrong opcode", 'if (op == "lt_i") { return CCAM_M_OP_LT_I; }', 'if (op == "lt_i") { return CCAM_M_OP_EQ_I; }'),
    # Review of #1213: the envelope at depth > 1 and with several held registers.
    ("frames below the top not marked",
     "    for (int d = 0; d < m.depth; d += 1) {\n        CCAMMFrame f = m.frames[d];\n        for (int r = 0; r < f.regs.len(); r += 1) {\n            if (!(d == m.depth - 1 && r == skip)) { ccam_m_mark_epoch(m, f.regs[r], work); }",
     "    for (int d = m.depth - 1; d < m.depth; d += 1) {\n        CCAMMFrame f = m.frames[d];\n        for (int r = 0; r < f.regs.len(); r += 1) {\n            if (!(d == m.depth - 1 && r == skip)) { ccam_m_mark_epoch(m, f.regs[r], work); }"),
    ("peak one too high at depth > 1", "if (after > m.peak_reachable) { m.peak_reachable = after; }",
     "if (after > m.peak_reachable) { m.peak_reachable = after; if (m.depth > 1) { m.peak_reachable = after + 1; } }"),
    # (Marking only the first `held` register is not among them: it cannot be told apart on a
    # valid program. A held register other than the destination is a root anyway, and the
    # destination can be a held operand only if a record's field, an array's element or a box's
    # value has the destination's own type, which no valid program can construct a first value
    # of.)
    ("globals not marked at an allocation", "    if (m.globals_obj >= 0) { ccam_m_mark_epoch(m, ccam_m_vref(m.globals_obj), work); }",
     "    if (m.globals_obj >= 0 && m.depth > 1) { ccam_m_mark_epoch(m, ccam_m_vref(m.globals_obj), work); }"),
    ("secret exit wiping miscounted", "            m.exit_wipes += 1;",
     "            m.exit_wipes += 1;\n            if (m.exit_wipes == 1) { m.exit_wipes += 1; }"),
]

# Workload number, name, and how many times each evaluator runs it in one process (so that a run
# of the new evaluator lasts about 0.2 s or more; the old one is slower on every workload).
WORKLOADS = [(1, "scalar", 1, 2), (2, "calls", 1, 2), (3, "alloc", 1, 16), (4, "alloc-collect", 1, 10)]
RUNS = 2
STRUCT = re.compile(r"^[a-z ]*\bstruct (\w+) \{\n.*?^\}", re.M | re.S)
# Set from the measurements in the pull request that added this test (x86-64, 2 cores): the new
# evaluator 24-31M, 16-22M, 1.9-3.8M and 1.3-2.1M steps per second, 1.5-2.0, 1.4-1.5, 5-12 and
# 5-6.5 times the old one; under load a reviewer saw 1.2 times on calls and about 3.2 on the
# allocation workloads. The scalar and call ratios only require that nothing got slower; the
# allocation ratios are the guard. The absolute floors leave room for slower CI machines.
SPS_FLOOR = {"scalar": 4000000, "calls": 3000000, "alloc": 400000, "alloc-collect": 300000}
RATIO_FLOOR = {"scalar": 1.0, "calls": 1.0, "alloc": 2.5, "alloc-collect": 2.5}


def fail(msg):
    print("FAIL " + msg)
    sys.exit(1)


def with_marks_of(old, new):
    """`old` with `public` before the struct fields that `new` marks. The base evaluator was written
    when fields were public unless marked `private`; since then a field another file uses is marked.
    Only the scratch copy gains the marks: the base file keeps its text and its SHA-256."""
    marked = {}
    for m in STRUCT.finditer(new):
        marked[m.group(1)] = set(re.findall(r"^    public ([^;=]+;)", m.group(0), re.M))

    def mark(m):
        fields = marked.get(m.group(1), set())
        return re.sub(r"^    ([^;=/]+;)", lambda f: "    " + ("public " if f.group(1) in fields else "") + f.group(1),
                      m.group(0), flags=re.M)

    return STRUCT.sub(mark, old)


def make_tree(top, name, evaluator):
    """A copy of verification/ with `evaluator` as ccam_m_eval.cap and the test kit's run_with
    printing each machine it ran."""
    d = os.path.join(top, name, "verification")
    os.makedirs(d)
    src = os.path.join(ROOT, "verification")
    for f in os.listdir(src):
        if f.endswith(".cap"):
            shutil.copy(os.path.join(src, f), os.path.join(d, f))
    with open(os.path.join(d, "ccam_m_eval.cap"), "w", encoding="utf-8") as f:
        f.write(evaluator)
    kit = os.path.join(d, "ccam_m_testkit.cap")
    with open(kit, encoding="utf-8") as f:
        text = f.read()
    old = "    CCAMMMachine m = start(p, c, input);\n    ccam_m_run(m);\n    return m;\n"
    if text.count(old) != 1 or text.count('import "ccam_m_eval.cap";\n') != 1:
        fail("the test kit's run_with is not as this test expects; update tests/ccam_m_eval_speed.py")
    text = text.replace(old, old.replace("    return m;\n", '    ccam_m_dump("vector", m);\n    return m;\n'))
    text = text.replace('import "ccam_m_eval.cap";\n', 'import "ccam_m_eval.cap";\nimport "ccam_m_eval_dump.cap";\n')
    with open(kit, "w", encoding="utf-8") as f:
        f.write(text)
    return d


def build(job):
    tree, source, opt, out = job
    c = out + ".c"
    r = subprocess.run([CAPSTANC, "test", "-o", c, "--stdlib", STDLIB, os.path.join(tree, source), PINS],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "capstanc " + source + ": " + r.stdout[-3000:]
    r = subprocess.run([CC, opt, "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), c, "-o", out],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    if r.returncode != 0:
        return "cc " + source + ": " + r.stdout[-3000:]
    return ""


def run(binary, args=()):
    r = subprocess.run([binary] + list(args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False)
    return r.returncode, r.stdout


def first_difference(a, b):
    la, lb = a.splitlines(), b.splitlines()
    for i in range(max(len(la), len(lb))):
        x = la[i] if i < len(la) else "<end>"
        y = lb[i] if i < len(lb) else "<end>"
        if x != y:
            return "line %d: old %r, new %r" % (i + 1, x, y)
    return ""


def measure(jobs):
    report = []
    bad = []
    for k, name, rep_base, rep_new in WORKLOADS:
        best = {}
        steps = {}
        for v, reps in (("base", rep_base), ("new", rep_new)):
            for _ in range(RUNS):
                t0 = time.perf_counter()
                rc, out = run(jobs[(v, "bench")][3], ["w" * k, "r" * reps])
                dt = time.perf_counter() - t0
                line = [x for x in out.splitlines() if x.startswith("bench " + name + " ")]
                if rc != 0 or not line:
                    fail("workload " + name + " under the " + v + " evaluator:\n" + out[-2000:])
                steps[v] = (int(line[0].split()[3]) * reps, line[0])
                best[v] = min(best.get(v, dt), dt)
        if steps["base"][1] != steps["new"][1]:
            fail("workload " + name + ": " + steps["base"][1] + " before, " + steps["new"][1] + " after")
        sb, sn = steps["base"][0] / best["base"], steps["new"][0] / best["new"]
        ratio = sn / sb
        report.append("%s %.2fM steps/s (before %.2fM, x%.1f; %.2f s)" % (name, sn / 1e6, sb / 1e6, ratio, best["new"]))
        if sn < SPS_FLOOR[name]:
            bad.append("%s: %.0f steps/s, floor %d" % (name, sn, SPS_FLOOR[name]))
        if ratio < RATIO_FLOOR[name]:
            bad.append("%s: %.2f times the old evaluator's speed, floor %.2f" % (name, ratio, RATIO_FLOOR[name]))
    return bad, report


def main():
    with open(BASE, "rb") as f:
        base = f.read()
    if hashlib.sha256(base).hexdigest() != BASE_SHA256:
        fail(BASE + " is not the evaluator of commit " + BASE_COMMIT)
    with open(os.path.join(ROOT, "verification", "ccam_m_eval.cap"), encoding="utf-8") as f:
        new = f.read()
    mutants = []
    for name, old, repl in MUTANTS:
        if new.count(old) != 1:
            fail("negative control '" + name + "' no longer applies to verification/ccam_m_eval.cap; update it")
        mutants.append((name, new.replace(old, repl)))

    top = tempfile.mkdtemp(prefix="ccam-eval-speed-")
    try:
        trees = {"new": make_tree(top, "new", new), "base": make_tree(top, "base", with_marks_of(base.decode("utf-8"), new))}
        for i, (name, text) in enumerate(mutants):
            trees["mutant%d" % i] = make_tree(top, "mutant%d" % i, text)
        jobs = {}
        for v in trees:
            if v in ("new", "base"):
                jobs[(v, "bench")] = (trees[v], "ccam_m_eval_bench.cap", "-O2", os.path.join(top, v + "-bench"))
            else:
                jobs[(v, "bench")] = (trees[v], "ccam_m_eval_diff.cap", "-O0", os.path.join(top, v + "-diff"))
        for v in ("new", "base"):
            for vf in VECTOR_FILES:
                jobs[(v, vf)] = (trees[v], vf, "-O0", os.path.join(top, v + "-" + vf))
        workers = max(1, min(8, os.cpu_count() or 1))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            errors = dict(zip(jobs, ex.map(build, jobs.values())))
        for k, e in errors.items():
            if e:
                fail("building " + "/".join(k) + ": " + e)

        # 1. Generated programs (the bench binary with no arguments).
        rb, ob = run(jobs[("base", "bench")][3])
        rn, on = run(jobs[("new", "bench")][3])
        if rb != 0:
            fail("the generated programs under the old evaluator:\n" + ob[-3000:])
        if rn != 0 or on != ob:
            fail("the new evaluator differs from the old on the generated programs: " + first_difference(ob, on))
        lines = on.splitlines()
        runs = sum(1 for line in lines if " outcome " in line)
        wiped = sum(1 for line in lines if " steps " in line and " exit_wipes 0 " not in line)
        deep = sum(1 for line in lines if line.startswith("deep.") and " outcome " in line)
        gen = [line for line in lines if line.startswith("generated ")]
        print("pass  v0.2-M evaluator differential, generated programs: %s, %d runs (%d with secrets wiped at exit, %d"
              " allocating at depth 2 at the heap guarantee's edge; outcome, steps, peak, heap, wiping log, trace), the"
              " same under the evaluator before step 2.2" % (gen[0] if gen else "?", runs, wiped, deep))

        # 2. The existing vectors through the test kit.
        total = 0
        for vf in VECTOR_FILES:
            rb, ob = run(jobs[("base", vf)][3])
            rn, on = run(jobs[("new", vf)][3])
            if rb != 0 or rn != 0:
                fail(vf + " fails under the " + ("old" if rb else "new") + " evaluator:\n" + (ob if rb else on)[-3000:])
            if on != ob:
                fail(vf + ": the new evaluator differs from the old: " + first_difference(ob, on))
            n = sum(1 for line in on.splitlines() if line.startswith("vector outcome "))
            if n == 0:
                fail(vf + ": no machine was run through the test kit")
            total += n
        print("pass  v0.2-M evaluator differential, existing vectors (%s): %d runs through the test kit, the same"
              " under the evaluator before step 2.2" % (", ".join(VECTOR_FILES), total))

        # 3. Negative controls.
        # Each on the first QUICK generated programs and the shared ones, against the old evaluator's.
        _, base_quick = run(jobs[("base", "bench")][3], ["quick"])
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            outs = list(ex.map(lambda i: run(jobs[("mutant%d" % i, "bench")][3], ["quick"])[1], range(len(mutants))))
        for (name, _), om in zip(mutants, outs):
            if om == base_quick:
                fail("negative control not detected: an evaluator with '" + name + "'")
        print("pass  v0.2-M evaluator differential negative controls: %s; each detected"
              % "; ".join(n for n, _ in mutants))

        # 4. Speed, measured once more before a miss fails.
        bad, report = measure(jobs)
        if bad:
            bad, report = measure(jobs)
        if bad:
            fail("v0.2-M evaluator speed (twice): " + "; ".join(bad) + "\n  " + "\n  ".join(report))
        print("pass  v0.2-M evaluator speed (best of %d, -O2): %s" % (RUNS, "; ".join(report)))
    finally:
        shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__":
    main()
