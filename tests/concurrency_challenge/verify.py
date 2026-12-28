#!/usr/bin/env python3
"""Build and qualify the native concurrency challenge from a repository root, without changing
tracked files.

The workload (inventory.cap) and the reference model (oracle.py) were written by GPT (OpenAI) as
a handoff of 23 December 2026, and integrated into the suite after review (tests/run.sh, native
shard: --quick on every pull request, everything with tests/run.sh --full on the nightly and on
merge trains).

What it shows: the native executable (lib/watch/'s single-threaded event loop, built by both the
C-built and the natively built compiler, byte-identical) and the generated C agree exactly with an
independently written FIFO model on every four-action trace over a six-action alphabet (event by
event), on seeded 16,000-submission campaigns, under alternate collector settings and (--full) on
a million submissions and four independent processes; malformed command lines are refused; and
seven deliberate faults compile and are caught.

What it does not show: this is a single-threaded, cooperative Watch workload. It is not evidence
of parallel shared-memory correctness, and gives no data-race freedom, lock-free progress or
multi-core claim; the four processes share nothing. The large cases compare counters, final
balances and a non-cryptographic rolling digest, so a collision could hide a difference; only the
exhaustive corpus compares every event. Ownership checks are the application's, not compiler-
enforced capabilities. It is a baseline for future genuinely parallel concurrency, not a test of it.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import argparse
import hashlib
import os
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
# tests/run.sh runs Python with -I, which leaves the script's own directory off sys.path.
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True  # leave no __pycache__ in the tree
from oracle import ExecutionFailed, Mismatch, answers, expected, run  # noqa: E402

ROOT = HERE.parents[1]
SRC = HERE / "inventory.cap"
LIBS = ["lib/std/chronometer.cap", "lib/watch/watch.cap"]
# Decision 18: programs the suite runs with arguments go through bin/capstan-launch.
LAUNCH = [sys.executable, "-I", "-S", str(ROOT / "bin/capstan-launch")]
INVARIANT = "inventory invariant failed"


def cmd(argv, **kwargs):
    return subprocess.run([str(a) for a in argv], cwd=ROOT, check=True, **kwargs)


def rel(path):
    return str(path.relative_to(ROOT))


def check(binary, *args, **kwargs):
    return run(str(binary), *args, launch=LAUNCH, **kwargs)


def check_wrong_expectations(binary):
    """The program itself compares, so it must notice a wrong expectation: a changed event, a
    missing event, a changed count, and a changed digest, each in the second of two groups."""
    def answer(steps, change):
        records = [(list(r), list(e)) for r, e in expected(2, steps, 173)]
        change(*records[1])
        return answers(str(binary), 2, steps, 173, records, 60, launch=LAUNCH)

    def event(_record, events):
        events[-1] = (*events[-1][:-1], events[-1][-1] + 1)

    def missing(_record, events):
        del events[-1]

    def count(record, _events):
        record[1] += 1

    def digest(record, _events):
        record[-1] += 1

    assert answer(0, lambda _r, _e: None) == ["same", "same"]
    for change in (event, missing):
        assert answer(0, change) == ["same", "events differ"], change.__name__
    for steps in (0, 2000):
        for change in (count, digest):
            assert answer(steps, change) == ["same", "counts differ"], (steps, change.__name__)


def native(compiler, source, output, watch=LIBS[1]):
    cmd([compiler, "native", "--strict", "--release", "--root", ".", "--rt",
         "lib/native/rt.cap", "-o", rel(output), LIBS[0], watch, rel(source)])
    output.chmod(0o700)


def c_compiler():
    # Where the tree has tools/capstan-cc (static-pie against musl, with the start-up check that
    # refuses any other build), generated C is linked through it, as every shipped program is.
    linker = ROOT / "tools/capstan-cc"
    if linker.exists():
        return [str(linker)]
    return [os.environ.get("CC", "cc")]


def expect_mutant(compiler, tmp, name, source, old, new, watch=False, oracle_only=False):
    """The mutant must compile, run, and be caught by the oracle comparison or by the workload's
    own invariant check (oracle_only: by the oracle comparison alone). A compilation failure, or a
    program that fails for any other reason, is not a kill: it is reported as a failure."""
    original = source.read_text()
    assert original.count(old) == 1, (name, "mutation anchor drift")
    mutant = tmp / (name + ".cap")
    mutant.write_text(original.replace(old, new))
    binary = tmp / name
    if watch:
        native(compiler, SRC, binary, rel(mutant))
    else:
        native(compiler, mutant, binary)
    try:
        check(binary, 4, 2000, 173, 60, log=lambda _line: None)
    except Mismatch as e:
        how = "oracle"
        detail = str(e)
    except ExecutionFailed as e:
        if e.returncode != 1 or e.stderr or (e.stdout.splitlines()[-1:] or [""])[0] != INVARIANT:
            raise AssertionError(f"mutant {name} failed without being caught by the oracle or an invariant: {e}")
        how = "invariant"
        detail = "the workload's invariant check stopped it"
    else:
        raise AssertionError(f"SURVIVED {name}")
    if oracle_only and how != "oracle":
        raise AssertionError(f"mutant {name} should be caught by the oracle comparison alone, not: {detail}")
    print(f"KILLED {name} ({how}): {detail}")


def main():
    if not __debug__:
        sys.exit("verify.py checks with assert: run it without -O or PYTHONOPTIMIZE")
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="skip million-command and multiprocess campaigns")
    ap.add_argument("--native-compiler", default=str(ROOT / "build/capstanc-native"),
                    help="the natively built compiler (default build/capstanc-native, from make native)")
    ap.add_argument("--compiler", default=str(ROOT / "build/capstanc"),
                    help="the C-built compiler (default build/capstanc)")
    a = ap.parse_args()
    compiler = Path(a.native_compiler)
    bootstrap = Path(a.compiler)
    assert compiler.exists() and bootstrap.exists(), "run make bootstrap native first"
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    print("baseline", head.stdout.strip() or "(not a git checkout)")
    compiler_bin = compiler.parent / (compiler.name + ".bin")
    print("native compiler sha256", hashlib.sha256((compiler_bin if compiler_bin.exists() else compiler).read_bytes()).hexdigest())
    (ROOT / "build").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="inventory-verify-", dir=ROOT / "build") as d:
        tmp = Path(d)
        b = tmp / "native"
        b2 = tmp / "bootstrap"
        native(compiler, SRC, b)
        native(bootstrap, SRC, b2)
        assert b.read_bytes() == b2.read_bytes()
        print("PASS bootstrap/native compiler byte equality", hashlib.sha256(b.read_bytes()).hexdigest())
        print("Native four-action exhaustive corpus (exact event traces):")
        check(b, 1296, 0, 173, 120)
        print("Native seeded random corpus:")
        for seed in (1, 173, 20261223):
            check(b, 8, 2000, seed, 120)
        check_wrong_expectations(b)
        print("PASS six wrong expectations noticed")
        # Alternate collector configurations must not change outcomes.
        for name, value in (("CAPSTAN_GC_GEN", "0"), ("CAPSTAN_GC_GEN_VERIFY", "1")):
            previous = os.environ.get(name)
            os.environ[name] = value
            try:
                print(f"Collector configuration {name}={value}:")
                check(b, 8, 2000, 173, 180)
            finally:
                if previous is None: os.environ.pop(name, None)
                else: os.environ[name] = previous
        c = tmp / "challenge.c"
        cb = tmp / "cbin"
        cmd([bootstrap, "build", "--strict", "--release", "--root", ".", "-o", rel(c), *LIBS, rel(SRC)])
        cmd([*c_compiler(), "-O2", "-std=gnu11", "-Iruntime", rel(c), "-o", rel(cb)])
        print("Generated C comparison:")
        check(cb, 1296, 0, 173, 120)
        check(cb, 8, 2000, 173, 120)
        for args in ([], ["0", "1", "1"], ["1", "-1", "1"], ["1", "1", "0"], ["1", "x", "1"]):
            p = subprocess.run([*LAUNCH, str(b), *args], capture_output=True, timeout=5)
            assert p.returncode == 2 and not p.stdout and not p.stderr, (args, p.returncode, p.stderr[:300])
        print("PASS five invalid invocation cases")
        print("Deliberate faults (all must compile, then be detected):")
        expect_mutant(compiler, tmp, "missing_authority", SRC,
                      "if (target != client) { return false; }", "if (target < 0 || client < 0) { return false; }")
        expect_mutant(compiler, tmp, "over_reserve", SRC,
                      "if (free < q) { return false; }", "if (free < 0) { return false; }")
        expect_mutant(compiler, tmp, "double_release", SRC,
                      "s.held[client] = 0;", "s.held[client] = q;")
        expect_mutant(compiler, tmp, "cancel_keeps_hold", SRC,
                      "release_stock(s, client, false);\n            require_check(w.close_scope(scope));",
                      "require_check(w.close_scope(scope));")
        expect_mutant(compiler, tmp, "watch_keeps_cancelled", ROOT / LIBS[1],
                      "self.count = kept;", "self.count = kept + 1;", watch=True)
        # Two faults that keep every count and the stock balanced, so only the comparison with
        # the FIFO model can see them (added on integration): delivery out of order (newest
        # first), and cancelling one scope discarding every scope's queued messages.
        expect_mutant(compiler, tmp, "watch_lifo", ROOT / LIBS[1],
                      "WatchMsgSlot m = self.ring[self.head];\n            self.head = (self.head + 1) % self.capacity;",
                      "WatchMsgSlot m = self.ring[(self.head + self.count - 1) % self.capacity];",
                      watch=True, oracle_only=True)
        expect_mutant(compiler, tmp, "watch_cancel_drops_all", ROOT / LIBS[1],
                      "if (!self.scope_cancelled(m.scope)) {\n                self.ring[(self.head + kept) % self.capacity] = m;",
                      "if (m.scope < 0) {\n                self.ring[(self.head + kept) % self.capacity] = m;",
                      watch=True, oracle_only=True)
        if not a.quick:
            print("One million native transaction submissions (125 groups x 8 logical clients):")
            check(b, 125, 8000, 173, 600)
            print("Four concurrent independent native processes (not shared-memory actors):")
            with ThreadPoolExecutor(max_workers=4) as pool:
                logs = [[] for _ in range(4)]
                fs = [pool.submit(check, b, 10, 10000, seed, 600, log=logs[i].append)
                      for i, seed in enumerate((1, 173, 719, 20261223))]
                for f, lines in zip(fs, logs):
                    f.result()
                    print("\n".join(lines))
    extra = "" if a.quick else "; 1,000,000 submissions; four concurrent processes"
    print(f"ALL CHALLENGE CHECKS PASSED: 1,296 exhaustive traces; 3 seeded campaigns; 2 collector "
          f"settings; generated C; 5 invalid invocations; 7 mutants killed{extra}")


if __name__ == "__main__":
    main()
