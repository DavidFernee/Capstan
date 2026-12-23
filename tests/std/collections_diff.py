#!/usr/bin/env python3
"""Differential test of lib/std/collections.cap against a Python model.

A random program of set operations (add, remove, has on a capacity-300 Set<int> over a key space
of 400, so it fills up, refuses and drains), queue operations (capacity 50), sorts of ints, stable
sorts of tagged records (keys from a small range, so ties are common and the tags show whether
equal keys kept their order), and lower_bound, find_sorted and dedup_sorted on sorted tagged
records runs through the Capstan driver; every result must equal the model's, and the set's
invariants (Set.valid()) are checked every 50 operations.

Usage: python3 -I tests/std/collections_diff.py [ROOT] [--ops N] [--seed S] [--native]
"""
import bisect, os, random, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

def show_recs(rs):
    return " ".join("%d:%d" % r for r in rs)

def model_dedup(ks):
    # coll_dedup_sorted on records with keys ks and tags 0, 1, ...: the first of each run of equal
    # keys, or none if some key is less than the one before it.
    out = []
    for t, k in enumerate(ks):
        if out and k < out[-1][0]: return "none"
        if not out or out[-1][0] < k: out.append((k, t))
    return show_recs(out)

def program(n, seed):
    rnd = random.Random(seed)
    ops, out = [], []
    s, q = set(), []
    for i in range(n):
        r = rnd.random()
        if r < 0.3:
            k = rnd.randrange(400); ops.append("a %d" % k)
            if k in s: out.append("0")
            elif len(s) == 300: out.append("-1")
            else: s.add(k); out.append("1")
        elif r < 0.5:
            k = rnd.randrange(400); ops.append("r %d" % k)
            out.append("1" if k in s else "0"); s.discard(k)
        elif r < 0.6:
            k = rnd.randrange(400); ops.append("h %d" % k); out.append("1" if k in s else "0")
        elif r < 0.75:
            k = rnd.randrange(-1000, 1000); ops.append("p %d" % k)
            if len(q) < 50: q.append(k); out.append("1")
            else: out.append("0")
        elif r < 0.82:
            ops.append("q"); out.append(str(q.pop(0)) if q else "none")
        elif r < 0.87:
            xs = [rnd.choice((rnd.randrange(-5, 5), rnd.randrange(-2**62, 2**62))) for _ in range(rnd.randrange(0, 40))]
            ops.append("s " + " ".join(map(str, xs)) if xs else "s"); out.append(" ".join(map(str, sorted(xs))))
        elif r < 0.93:
            # Python's sort is stable: records with equal keys keep their tags in order.
            ks = [rnd.randrange(-3, 4) for _ in range(rnd.randrange(0, 40))]
            ops.append("t " + " ".join(map(str, ks)) if ks else "t")
            out.append(show_recs(sorted(((k, t) for t, k in enumerate(ks)), key=lambda r: r[0])))
        else:
            ks = [rnd.randrange(-4, 5) for _ in range(rnd.randrange(0, 20))]
            # Usually sorted; a quarter are left unsorted, which dedup must refuse. lower_bound
            # and find_sorted are then still the same binary search as bisect_left's.
            if rnd.random() < 0.75: ks.sort()
            v = rnd.randrange(-6, 7)
            ops.append("l %d" % v + "".join(" %d" % k for k in ks))
            lb = bisect.bisect_left(ks, v)
            found = str(lb) if lb < len(ks) and not v < ks[lb] else "none"
            out.append("%d %s | %s" % (lb, found, model_dedup(ks)))
        if i % 50 == 49:
            ops.append("c"); out.append("1 %d: %s" % (len(s), " ".join(map(str, sorted(s)))))
    return ops, out

# Decision 18: a program reaches the file its command line names only through the directory
# bin/capstan-launch opens and passes.
LAUNCH = [sys.executable, "-I", "-S", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "capstan-launch")]

def main():
    argv = sys.argv[1:]
    root = os.path.abspath(argv[0]) if argv and not argv[0].startswith("--") else \
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    n = int(argv[argv.index("--ops") + 1]) if "--ops" in argv else 20000
    seed = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 20261208
    capstanc = os.path.join(root, "build", "capstanc")
    # The driver imports std "collections", which imports std "core".
    srcs = ["--stdlib", os.path.join(root, "lib", "std"),
            os.path.join(root, "tests", "std", "collections_diff.cap")]
    ops, want = program(n, seed)
    kinds = {}
    for o in ops: kinds[o[0]] = kinds.get(o[0], 0) + 1
    unsorted = sum(1 for o, w in zip(ops, want) if o[0] == "l" and w.endswith("| none"))
    print("operations: " + ", ".join("%s %d" % (k, kinds[k]) for k in sorted(kinds))
          + "; dedup refusals %d" % unsorted)
    # Every kind of operation must run (a misordered threshold once starved one).
    missing = [k for k in "arhpqstlc" if not kinds.get(k)]
    if missing and n >= 1000:
        print("FAIL no operations of kind " + " ".join(missing)); sys.exit(1)
    with tempfile.TemporaryDirectory() as tmp:
        data = os.path.join(tmp, "in.txt")
        with open(data, "w") as f:
            f.write("".join(o + "\n" for o in ops))
        builds = []
        c = os.path.join(tmp, "d.c"); exe = os.path.join(tmp, "d")
        subprocess.run([capstanc, "build", "--strict", "-o", c] + srcs, check=True)
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w",
                        "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds.append(("C backend", exe))
        if "--native" in argv:
            nexe = os.path.join(tmp, "dn")
            subprocess.run([capstanc, "native", "--strict", "-o", nexe, "--rt",
                            os.path.join(root, "lib", "native", "rt.cap")] + srcs, check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", nexe))
        failed = False
        for name, prog in builds:
            got = subprocess.run(LAUNCH + [prog, data], capture_output=True, text=True, timeout=600)
            lines = got.stdout.splitlines()
            if got.returncode != 0 or len(lines) != len(want):
                print("FAIL %s: exit %d, %d lines for %d operations\n%s" % (name, got.returncode,
                      len(lines), len(want), got.stderr[-2000:]))
                failed = True
                continue
            bad = [(o, w, g) for o, w, g in zip(ops, want, lines) if w != g]
            if bad:
                failed = True
                for o, w, g in bad[:10]:
                    print("FAIL %s: op %r\n  python  %s\n  capstan %s" % (name, o[:80], w[:200], g[:200]))
                print("%s: %d of %d operations differ" % (name, len(bad), len(ops)))
            else:
                print("pass  collections differential (%s): %d operations agree with the Python model" % (name, len(ops)))
        sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
