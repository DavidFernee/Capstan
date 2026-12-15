#!/usr/bin/env python3
"""The benchmark gate: Capstan's own deterministic counters, gated; timed runs, reported.

Run by bench/run.sh (tests/run.sh --full, nightly). It needs no valgrind, no debugger and nothing
that turns off ASLR or makes memory writable and executable: every program it measures runs as it
would for a user, with its start-up check in force (decision 12 of 15 December 2026).

For each bench/NAME.cap and its hand-written C equivalent bench/NAME.c:

  - Built: the C program with $CC -O2; the Capstan program with `bin/capstan build` (the C
    backend, the driver's own flags) and, on Linux x86-64 unless NATIVE=0, `bin/capstan native
    --x64` (the native backend).
  - Run RUNS times each (default 5). A run counts only if it exits with status 0 and prints
    exactly what the C program prints; otherwise the benchmark fails.
  - Counters, gated. Each Capstan run has CAPSTAN_GC_STATS=1 and a fixed CAPSTAN_MAX_HEAP (the
    collector's policy depends on the heap limit, which otherwise follows the machine's memory),
    and no other CAPSTAN_ variable. Its `gc:` line gives the bytes allocated and the minor and
    full collections. These depend only on the program, the compiler, the runtime and (for the C
    backend, whose collector scans the stack conservatively) the C compiler family, never on the
    machine, its load or address randomisation, so every run must give the same figures: a
    counter that differs between runs fails the gate. Each is compared with its limit in
    bench/counter-limits.tsv (bench/limits.py: 5% above the measured figure, and limits only go
    down), per benchmark and backend (`native`, `c-gcc`, `c-clang`). The limits are measured on
    Linux x86-64, and only Linux is gated; other systems report the counters.
  - Executed instructions, gated (native only). The benchmark is built again with `bin/capstan
    native --x64 --count-instructions`, an instrumented image that reports the instructions it
    executed in its own image, exactly (docs/NATIVE-BACKEND.md, "Counting executed instructions";
    with ASLR and DEP on, no writable and executable memory, nothing but the program running).
    Each run has exactly the environment CAPSTAN_MAX_HEAP=1G and nothing else (the start-up code
    reads the environment, so its size would change the figure) and its own directory as the
    working directory, and its standard error must be exactly the one line
    `count: instructions=N`. Every run must give the same N; it is compared with the
    `instructions` limit in bench/counter-limits.tsv (5% above, n + n // 20, and only going down).
    It replaces the instruction ratio the cachegrind gate took. It depends only on the program,
    the compiler and the runtime, never on the machine, its load, the C compiler or ASLR.
  - Wall time, reported: the median of the RUNS runs, and the median absolute deviation (MAD) as
    a share of the median. Timing is never gated except by the C backend's long-standing limit
    (MAX_RATIO, default 5.0: the C backend's median over the C program's median), far above
    the noise.
  - Results are written as tab-separated rows to BENCH_RESULTS (default build/bench-results.tsv)
    for trend tracking. With BENCH_BASELINE naming an earlier results file, a timing that moved by
    more than the noise tolerance is listed as a note, never as a failure. The tolerance is the
    larger of 10% and three times the MAD (as a share of the median) of either run.

Compiler work, reported (not gated, because the compiler's own source grows with every change to
it): build/capstanc compiling the compiler (the Makefile's SRC) to C and natively, with the same
counters and its wall time.

  python3 -I bench/gate.py

Environment: CC, NATIVE (0 skips the native backend), RUNS, MAX_RATIO, BENCH_RESULTS,
BENCH_BASELINE. The measuring functions are tested by tests/unit/bench_gate.py.
"""
from __future__ import annotations

import os
import platform
import re
import shlex
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import limits  # noqa: E402

HEAP_LIMIT = "1G"
GC_LINE = re.compile(r"^gc: (.*)$")
COUNT_LINE = re.compile(r"count: instructions=(0|[1-9][0-9]*)\n")
# The `gc:` fields gated, by their name in the ledger. allocated_bytes is the runtime's
# total_allocated. An allocation count would join them once the runtimes print one.
GATED = {"allocated_bytes": "total_allocated", "minor": "minor", "full": "full"}
REPORTED = ("peak_heap",)
NOISE_FLOOR = 0.10
NOISE_MADS = 3.0


class Refused(Exception):
    """A run that cannot be measured: the reason is the message."""


def measured_env() -> dict[str, str]:
    """The environment of a measured run: no CAPSTAN_ setting but the statistics and heap limit."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("CAPSTAN_")}
    env["CAPSTAN_GC_STATS"] = "1"
    env["CAPSTAN_MAX_HEAP"] = HEAP_LIMIT
    return env


def count_env() -> dict[str, str]:
    """The whole environment of an instruction-counting run: the fixed heap limit, nothing else."""
    return {"CAPSTAN_MAX_HEAP": HEAP_LIMIT}


def parse_count(stderr: str) -> int:
    """The figure of an instrumented run, whose standard error must be exactly its count line:
    anything else on standard error, or a second count line, is refused, so a program cannot
    print a figure of its own."""
    m = COUNT_LINE.fullmatch(stderr)
    if not m:
        shown = stderr if len(stderr) <= 120 else stderr[:120] + "..."
        raise Refused(f"standard error is not exactly one count: instructions= line: {shown!r}")
    return int(m.group(1))


def measure_instructions(exe: Path, expected: bytes, runs: int) -> int:
    """The instructions an instrumented image executes, the same in each of RUNS runs."""
    figure: int | None = None
    for i in range(runs):
        _, err = run_once(["./" + exe.name], expected, count_env(), cwd=exe.parent)
        n = parse_count(err)
        if figure is not None and n != figure:
            raise Refused(f"instructions differ between runs 1 and {i + 1} ({figure} then {n}): not deterministic")
        figure = n
    assert figure is not None
    return figure


def parse_gc(stderr: str) -> dict[str, int]:
    """The fields of the one `gc:` line on standard error; Refused if there is not exactly one,
    or if a field is malformed or a gated or reported one is missing."""
    lines = [m.group(1) for m in (GC_LINE.match(line) for line in stderr.splitlines()) if m]
    if len(lines) != 1:
        raise Refused(f"expected one gc: statistics line on standard error, found {len(lines)}")
    fields: dict[str, int] = {}
    for item in lines[0].split():
        name, eq, value = item.partition("=")
        if not eq or not re.fullmatch(r"[a-z_]+", name) or not re.fullmatch(r"[0-9]+", value) or name in fields:
            raise Refused(f"malformed gc: field {item!r}")
        fields[name] = int(value)
    for name in list(GATED.values()) + list(REPORTED):
        if name not in fields:
            raise Refused(f"the gc: line has no {name}")
    return fields


def run_once(cmd: list[str], expected: bytes, env: dict[str, str] | None, timeout: float = 600,
             cwd: Path | None = None) -> tuple[float, str]:
    """Run cmd once; its wall time and standard error. Refused unless it exits with status 0
    and prints exactly `expected`."""
    start = time.perf_counter()
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout, cwd=cwd)
    except subprocess.TimeoutExpired:
        raise Refused(f"did not finish within {timeout:.0f} s") from None
    elapsed = time.perf_counter() - start
    err = r.stderr.decode("utf-8", "replace")
    if r.returncode != 0:
        why = f"killed by signal {-r.returncode}" if r.returncode < 0 else f"exit status {r.returncode}"
        first = err.strip().splitlines()[:1]
        raise Refused(why + (f": {first[0]}" if first else ""))
    if r.stdout != expected:
        raise Refused("the output is not the expected output")
    return elapsed, err


def measure(cmd: list[str], expected: bytes, runs: int, counted: bool) -> dict:
    """RUNS runs of cmd: their times, and for a Capstan program (counted) its counters, which
    must be the same in every run."""
    times: list[float] = []
    counters: dict[str, int] | None = None
    reported: dict[str, list[int]] = {k: [] for k in REPORTED}
    for i in range(runs):
        elapsed, err = run_once(cmd, expected, measured_env() if counted else None)
        times.append(elapsed)
        if counted:
            fields = parse_gc(err)
            these = {k: fields[v] for k, v in GATED.items()}
            if counters is None:
                counters = these
            elif these != counters:
                diff = ", ".join(f"{k} {counters[k]} then {these[k]}" for k in GATED if these[k] != counters[k])
                raise Refused(f"counters differ between runs 1 and {i + 1} ({diff}): not deterministic")
            for k in REPORTED:
                reported[k].append(fields[k])
    return {"times": times, "counters": counters, "reported": reported}


def median_mad(times: list[float]) -> tuple[float, float]:
    """The median, and the median absolute deviation as a share of the median."""
    m = statistics.median(times)
    mad = statistics.median(abs(t - m) for t in times)
    return m, (mad / m if m > 0 else 0.0)


def tolerance(mad_a: float, mad_b: float) -> float:
    """How far apart two medians may be and still count as noise (a share of the earlier one)."""
    return max(NOISE_FLOOR, NOISE_MADS * mad_a, NOISE_MADS * mad_b)


def cc_family(cc: str) -> str | None:
    try:
        v = subprocess.run(shlex.split(cc) + ["--version"], capture_output=True, text=True).stdout
    except OSError:
        return None
    if re.search("clang", v, re.I):
        return "clang"
    if re.search(r"gcc|free software foundation", v, re.I):
        return "gcc"
    return None


def makefile_src() -> list[str]:
    """The compiler's sources, as the Makefile's SRC lists them."""
    for line in (ROOT / "Makefile").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^SRC\s*=\s*(.*)$", line)
        if m:
            return m.group(1).split()
    raise SystemExit("bench: no SRC line in the Makefile")


def read_results(path: Path) -> dict[tuple[str, str], tuple[float, float]]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = line.split("\t")
        if len(cells) >= 5 and cells[0] != "benchmark":
            try:
                out[(cells[0], cells[1])] = (float(cells[2]), float(cells[3]))
            except ValueError:
                continue
    return out


def main() -> int:
    cc = os.environ.get("CC", "cc")
    runs = int(os.environ.get("RUNS", "5"))
    max_ratio = float(os.environ.get("MAX_RATIO", "5.0"))
    native = os.environ.get("NATIVE", "1") != "0" and platform.system() == "Linux" and platform.machine() == "x86_64"
    if runs < 3:
        print("bench: RUNS must be at least 3 for a median and its deviation")
        return 1
    fam = cc_family(cc)
    if fam is None:
        print(f"bench: the counter limits are per C compiler family (gcc, clang); {cc} is neither")
        return 1
    errors: list[str] = []
    limit_rows = limits.read(errors)
    if errors:
        print("\n".join(errors))
        return 1
    limit_of: dict[tuple[str, str, str], int] = {}
    for row in limit_rows:
        limit_of[(row["benchmark"], row["backend"], row["counter"])] = int(row["limit"])
    backends = [f"c-{fam}"] + (["native"] if native else [])
    # The limits were measured on Linux; elsewhere the C backend's collections may differ (its
    # collector scans the stack conservatively), so the counters are reported there, not gated.
    gate_counters = platform.system() == "Linux"
    capstan = str(ROOT / "bin" / "capstan")
    results: list[list[str]] = []
    status = 0
    print(f"counters {'gated against bench/counter-limits.tsv' if gate_counters else 'reported, not gated (the limits are measured on Linux)'} "
          f"(CAPSTAN_MAX_HEAP={HEAP_LIMIT}); "
          f"wall times are the median of {runs} runs, with the MAD as a share of it")
    print(f"{'benchmark':<12} {'backend':<8} {'ms':>9} {'MAD':>6} {'x C':>6} "
          + " ".join(f"{k:>16}" for k in GATED) + f" {'peak_heap':>12} {'instructions':>14}")
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for src in sorted((ROOT / "bench").glob("*.cap")):
            n = src.stem
            notes: list[str] = []
            try:
                cbin = t / f"{n}.c.bin"
                subprocess.run(shlex.split(cc) + ["-O2", "-w", str(ROOT / "bench" / f"{n}.c"), "-o", str(cbin)], check=True)
                expected = subprocess.run([str(cbin)], stdout=subprocess.PIPE, check=True).stdout
                c = measure([str(cbin)], expected, runs, counted=False)
            except (subprocess.CalledProcessError, Refused) as e:
                print(f"{n}: the hand-written C program failed: {e}")
                status = 1
                continue
            c_med, c_mad = median_mad(c["times"])
            print(f"{n:<12} {'C':<8} {c_med * 1000:9.1f} {c_mad * 100:5.1f}%")
            results.append([n, "C", f"{c_med:.6f}", f"{c_mad:.4f}", ""])
            for backend in backends:
                exe = t / f"{n}.{backend}"
                if backend == "native":
                    build = [capstan, "native", "--x64", "-o", str(exe), str(src.relative_to(ROOT))]
                else:
                    build = [capstan, "build", "-o", str(exe), str(src)]
                b = subprocess.run(build, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                if b.returncode != 0:
                    first = (b.stdout.strip().splitlines() or ["(no message)"])[0]
                    print(f"{n:<12} {backend:<8} build failed: {first}")
                    status = 1
                    continue
                try:
                    m = measure([str(exe)], expected, runs, counted=True)
                except Refused as e:
                    print(f"{n:<12} {backend:<8} not measured: {e}")
                    status = 1
                    continue
                med, mad = median_mad(m["times"])
                ratio = med / c_med if c_med > 0 else 0.0
                counters = dict(m["counters"])
                peak = max(m["reported"]["peak_heap"])
                gated = list(GATED)
                if backend == "native":
                    # The same program, instrumented: its executed instructions, exactly.
                    ic = t / f"{n}.{backend}.ic"
                    b = subprocess.run([capstan, "native", "--x64", "--count-instructions", "-o", str(ic), str(src.relative_to(ROOT))],
                                       cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                    try:
                        if b.returncode != 0:
                            raise Refused("instrumented build failed: " + (b.stdout.strip().splitlines() or ["(no message)"])[0])
                        counters["instructions"] = measure_instructions(ic, expected, runs)
                        gated.append("instructions")
                    except Refused as e:
                        print(f"{n:<12} {backend:<8} instructions not measured: {e}")
                        status = 1
                shown = f"{counters['instructions']:>14}" if "instructions" in counters else ""
                print(f"{n:<12} {backend:<8} {med * 1000:9.1f} {mad * 100:5.1f}% {ratio:5.2f}x "
                      + " ".join(f"{counters[k]:>16}" for k in GATED) + f" {peak:>12} {shown}".rstrip())
                results.append([n, backend, f"{med:.6f}", f"{mad:.4f}", f"{ratio:.3f}"]
                               + [f"{k}={counters[k]}" for k in gated] + [f"peak_heap={peak}"])
                for k in gated if gate_counters else ():
                    lim = limit_of.get((n, backend, k))
                    if lim is None:
                        notes.append(f"no limit for {n} {backend} {k} in bench/counter-limits.tsv")
                    elif counters[k] > lim:
                        notes.append(f"regression: {backend} {k} {counters[k]} is above its limit {lim}")
                if backend.startswith("c-") and ratio > max_ratio:
                    notes.append(f"regression: C backend median {ratio:.2f}x the C program's, above {max_ratio}x")
            for note in notes:
                print(f"  {n}: {note}")
                status = 1

        # Compiler work: reported only.
        print("compiler work (build/capstanc compiling the compiler; reported, not gated)")
        srcs = makefile_src()
        for route in ("build", "native"):
            if route == "native" and not native:
                continue
            out = t / ("self.c" if route == "build" else "self")
            cmd = [str(ROOT / "build" / "capstanc"), route, "-o", str(out)]
            if route == "native":
                cmd += ["--rt", "lib/native/rt.cap"]
            cmd += srcs
            try:
                times, fields = [], None
                for _ in range(runs):
                    start = time.perf_counter()
                    r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=measured_env())
                    times.append(time.perf_counter() - start)
                    if r.returncode != 0:
                        raise Refused(f"exit status {r.returncode}")
                    these = parse_gc(r.stderr.decode("utf-8", "replace"))
                    if fields is not None and any(these[v] != fields[v] for v in GATED.values()):
                        raise Refused("counters differ between runs: not deterministic")
                    fields = these
            except Refused as e:
                print(f"  compiler {route}: not measured: {e}")
                status = 1
                continue
            med, mad = median_mad(times)
            print(f"{'compiler':<12} {route:<8} {med * 1000:9.1f} {mad * 100:5.1f}% {'':>6} "
                  + " ".join(f"{fields[v]:>16}" for v in GATED.values()) + f" {fields['peak_heap']:>12}")
            results.append(["compiler", route, f"{med:.6f}", f"{mad:.4f}", ""]
                           + [f"{k}={fields[v]}" for k, v in GATED.items()] + [f"peak_heap={fields['peak_heap']}"])

    out_path = Path(os.environ.get("BENCH_RESULTS", str(ROOT / "build" / "bench-results.tsv")))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        f.write("benchmark\tbackend\tmedian_s\tmad_share\tratio_to_c\tcounters...\n")
        for row in results:
            f.write("\t".join(row) + "\n")
    print(f"results: {out_path}")
    baseline = os.environ.get("BENCH_BASELINE")
    if baseline:
        try:
            before = read_results(Path(baseline))
        except OSError as e:
            print(f"note: cannot read BENCH_BASELINE {baseline}: {e.strerror}")
            before = {}
        for row in results:
            key = (row[0], row[1])
            if key in before:
                (m0, d0), m1, d1 = before[key], float(row[2]), float(row[3])
                tol = tolerance(d0, d1)
                change = (m1 - m0) / m0 if m0 > 0 else 0.0
                if abs(change) > tol:
                    word = "slower" if change > 0 else "faster"
                    print(f"note: {key[0]} {key[1]} is {abs(change) * 100:.0f}% {word} than the baseline "
                          f"(beyond the noise tolerance of {tol * 100:.0f}%); timing is not gated")
    return status


if __name__ == "__main__":
    sys.exit(main())
