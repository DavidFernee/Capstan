#!/usr/bin/env python3
"""The benchmark gate: Capstan's own deterministic counters, gated; timed runs, reported.

Run by bench/run.sh (tests/run.sh --full, nightly). It needs no valgrind, no debugger and nothing
that turns off ASLR or makes memory writable and executable: every program it measures runs as it
would for a user, with its start-up check in force (decision 12 of 15 December 2026).

For each bench/NAME.cap and its hand-written C equivalent bench/NAME.c:

  - Built: the C program with $CC -O2; the Capstan program with `bin/capstan build` (the C
    backend, the driver's own compiler and flags) and, on Linux x86-64 unless NATIVE=0,
    `bin/capstan native --x64` (the native backend).
  - Run RUNS times each (default 5). A run counts only if it exits with status 0 and prints
    exactly what the C program prints; otherwise the benchmark fails.
  - Collector counters, gated. Each Capstan run has CAPSTAN_GC_STATS=1 and a fixed
    CAPSTAN_MAX_HEAP (the collector's policy depends on the heap limit, which otherwise follows
    the machine's memory), and no other CAPSTAN_ variable. Its standard error must be exactly the
    runtime's one statistics line, in that runtime's own field order and ending in a newline, and
    nothing else (a benchmark prints nothing else there), so a program cannot add or forge one.
    The line gives the bytes allocated, the minor and full collections and the peak heap. These
    depend only on the program, the compiler, the runtime and (for the C backend, whose collector
    scans the stack conservatively) the C compiler family, never on the machine, its load or
    address randomisation, so every run must give the same figures: a counter that differs
    between runs fails the gate.
  - Native code size, gated: `code_bytes`, the executable segment's bytes in the benchmark's
    native executable less those in an empty program's (bench/base/empty.cap), so the runtime
    they share cancels out. Native executables are reproducible byte for byte, so it is exact.
  - Executed instructions, gated (native only): `instructions`. The benchmark is built again with
    `bin/capstan native --x64 --count-instructions`, an instrumented image that reports exactly
    the instructions it executed in its own image, the runtime and the collector included
    (docs/NATIVE-BACKEND.md, "Counting executed instructions"; ASLR and DEP on, no writable and
    executable memory; decision 13 of 15 December 2026). Each run has exactly the environment
    CAPSTAN_MAX_HEAP=1G and nothing else (the start-up code reads the environment, so its size
    would change the figure) and the executable's own directory as its working directory, and its
    standard error must be exactly the one line `count: instructions=N`, so a program cannot add
    or forge one. Every run must give the same N. It depends only on the program, the compiler
    and the runtime, never on the machine, its load, the C compiler or ASLR. It replaces the
    executed-instruction count the cachegrind gate measured.
  - Each counter is compared with its limit in bench/counter-limits.tsv (bench/limits.py), per
    benchmark and backend: `native`, or `c-gcc`/`c-clang`, the family of the compiler that built
    the C-backend executable (read from its .comment section, so a driver that compiles with its
    own compiler, such as musl-gcc, is keyed by that compiler, not by $CC). The limits are
    measured on Linux x86-64, and only Linux is gated; other systems report the counters.
  - Wall time, reported: the median of the RUNS runs, and the median absolute deviation (MAD) as
    a share of the median. Timing is never gated except by the C backend's long-standing limit
    (MAX_RATIO, default 5.0: the C backend's median over the C program's median), far above
    the noise.
  - Results are written as tab-separated rows to BENCH_RESULTS (default build/bench-results.tsv)
    for trend tracking; the nightly keeps them as an artifact. Comparing two runs is manual: with
    BENCH_BASELINE naming an earlier results file (for example one downloaded from an earlier
    night), a timing that moved by more than the noise tolerance is listed as a note, never as a
    failure. The tolerance is the larger of 10% and three times the MAD (as a share of the
    median) of either run.

For the C backend, whose collector scans the stack conservatively (so how much garbage it keeps
can vary slightly with what happens to be on the stack), each program is also run COUNTER_RUNS
more times (default 30), untimed: its gated figures must be the same in every one of those runs
too. The gate therefore tolerates no variation in a gated figure. Measured on 20 December 2026:
200 runs of each C benchmark with gcc and with clang gave identical gated figures; only the
ungated `live` moved (by 16 to 32 bytes, in at most 13 runs of 150).

Compiler work: the native-built compiler (built here from the Makefile's SRC, so its collector is
precise) compiling the compiler to C and natively, through bin/capstan-launch. Its figures are not
compared with limits (the compiler's own source grows with every change to it), but they must
agree in every run, and each run starts with its output removed. On systems without the native
backend it is not measured. Every "counters differ" message names each counter and both values.

  python3 -I bench/gate.py

Environment: CC, NATIVE (0 skips the native backend), RUNS, COUNTER_RUNS, MAX_RATIO, BENCH_RESULTS,
BENCH_BASELINE. The measuring functions are tested by tests/unit/bench_gate.py.
"""
from __future__ import annotations

import os
import platform
import re
import shlex
import statistics
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "bench"))
import limits  # noqa: E402

HEAP_LIMIT = "1G"
EMPTY = "bench/base/empty.cap"
# The statistics line of each runtime, field by field, in the order it prints them
# (runtime/capstan_gc.h cap_gc_report; lib/native/rt.cap rt_end).
GC_FORMATS = (
    ("collections", "total_allocated", "live", "heap", "peak_heap", "pages_released", "pages_reused", "minor", "full"),
    ("collections", "minor", "full", "total_allocated", "live", "heap", "peak_heap"),
)
# The `gc:` fields gated, by their name in the ledger. An allocation count would join them once
# the runtimes print one.
GATED = {"allocated_bytes": "total_allocated", "minor": "minor", "full": "full", "peak_heap": "peak_heap"}
COUNT_LINE = re.compile(r"count: instructions=(0|[1-9][0-9]{0,19})\n")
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


def parse_gc(stderr: str) -> dict[str, int]:
    """The fields of the runtime's statistics line, which must be the whole of standard error:
    `gc: ` and one runtime's fields in its own order, each a decimal number, then a newline."""
    if not stderr.startswith("gc: ") or not stderr.endswith("\n") or stderr.count("\n") != 1:
        raise Refused("standard error is not exactly one gc: statistics line")
    items = stderr[4:-1].split(" ")
    names = tuple(item.partition("=")[0] for item in items)
    if names not in GC_FORMATS:
        raise Refused(f"the gc: line's fields are not a runtime's: {' '.join(names)}")
    fields: dict[str, int] = {}
    for item in items:
        name, _, value = item.partition("=")
        if not re.fullmatch(r"0|[1-9][0-9]{0,19}", value):
            raise Refused(f"malformed gc: field {item!r}")
        fields[name] = int(value)
    return fields


def native_text_bytes(path: Path) -> int:
    """The bytes of an ELF executable's executable PT_LOAD segments (their file sizes)."""
    data = path.read_bytes()
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        raise Refused(f"{path.name} is not a 64-bit little-endian ELF file")
    phoff, = struct.unpack_from("<Q", data, 32)
    phentsize, phnum = struct.unpack_from("<HH", data, 54)
    if phentsize != 56 or phoff + phnum * 56 > len(data):
        raise Refused(f"{path.name}: malformed program headers")
    total, found = 0, False
    for i in range(phnum):
        p_type, p_flags, _, _, _, p_filesz = struct.unpack_from("<IIQQQQ", data, phoff + i * 56)
        if p_type == 1 and p_flags & 1:
            total += p_filesz
            found = True
    if not found:
        raise Refused(f"{path.name}: no executable segment")
    return total


def elf_comment(data: bytes) -> bytes | None:
    """The contents of a 64-bit little-endian ELF file's .comment section, or None if it has none."""
    if len(data) < 64 or data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        return None
    shoff, = struct.unpack_from("<Q", data, 40)
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 58)
    if shentsize != 64 or shoff + shnum * 64 > len(data) or shstrndx >= shnum:
        return None
    def section(i: int) -> tuple[int, int, int]:
        name, _, _, _, off, size = struct.unpack_from("<IIQQQQ", data, shoff + i * 64)
        return name, off, size
    _, stroff, strsize = section(shstrndx)
    for i in range(shnum):
        name, off, size = section(i)
        if data[stroff + name:stroff + name + 9] == b".comment\x00" and off + size <= len(data):
            return data[off:off + size]
    return None


def c_family_of(path: Path, cc: str) -> str | None:
    """The family of the compiler that built an executable, from its .comment section: clang if
    any entry names clang (a clang build also carries the C library's GCC entries), else gcc if
    one names GCC. Where there is no .comment (Mach-O), the family of $CC."""
    comment = elf_comment(path.read_bytes())
    if comment is None:
        return cc_family(cc)
    if b"clang version" in comment:
        return "clang"
    if b"GCC: (" in comment:
        return "gcc"
    return None


def count_env() -> dict[str, str]:
    """The whole environment of an instruction-counting run: the fixed heap limit, nothing else."""
    return {"CAPSTAN_MAX_HEAP": HEAP_LIMIT}


def parse_count(stderr: str) -> int:
    """The figure of an instrumented run, whose standard error must be exactly its count line:
    anything else there, or a second count line, is refused, so a program cannot print a figure
    of its own."""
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
    for i in range(runs):
        elapsed, err = run_once(cmd, expected, measured_env() if counted else None)
        times.append(elapsed)
        if counted:
            fields = parse_gc(err)
            these = {k: fields[v] for k, v in GATED.items()}
            if counters is None:
                counters = these
            elif these != counters:
                raise Refused(differences({GATED[k]: v for k, v in counters.items()},
                                          {GATED[k]: v for k, v in these.items()}, 1, i + 1))
    return {"times": times, "counters": counters}


def differences(a: dict[str, int], b: dict[str, int], run_a: int, run_b: int) -> str:
    """'' if the gated figures (by their gc: field names) of two runs agree; otherwise a message
    naming each counter that differs and both its values."""
    diff = [f"{k} {a[v]} in run {run_a}, {b[v]} in run {run_b}" for k, v in GATED.items() if a[v] != b[v]]
    return f"counters differ between runs, so they are not deterministic: {'; '.join(diff)}" if diff else ""


def agree(cmd: list[str], expected: bytes, runs: int, first: dict[str, int]) -> None:
    """Run a counted program RUNS more times, untimed: its gated figures must equal `first` in
    every run (Refused naming the counter and both values otherwise)."""
    want = {GATED[k]: v for k, v in first.items()}
    for i in range(runs):
        _, err = run_once(cmd, expected, measured_env())
        got = parse_gc(err)
        diff = differences(want, got, 1, i + 2)
        if diff:
            raise Refused(diff)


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
    counter_runs = int(os.environ.get("COUNTER_RUNS", "30"))
    max_ratio = float(os.environ.get("MAX_RATIO", "5.0"))
    native = os.environ.get("NATIVE", "1") != "0" and platform.system() == "Linux" and platform.machine() == "x86_64"
    if runs < 3:
        print("bench: RUNS must be at least 3 for a median and its deviation")
        return 1
    errors: list[str] = []
    limit_rows = limits.read(errors)
    if errors:
        print("\n".join(errors))
        return 1
    limit_of: dict[tuple[str, str, str], int] = {}
    for row in limit_rows:
        limit_of[(row["benchmark"], row["backend"], row["counter"])] = int(row["limit"])
    # The limits were measured on Linux; elsewhere the C backend's collections may differ (its
    # collector scans the stack conservatively), so the counters are reported there, not gated.
    gate_counters = platform.system() == "Linux"
    capstan = str(ROOT / "bin" / "capstan")
    results: list[list[str]] = []
    status = 0
    columns = list(GATED) + ["code_bytes", "instructions"]
    print(f"counters {'gated against bench/counter-limits.tsv' if gate_counters else 'reported, not gated (the limits are measured on Linux)'} "
          f"(CAPSTAN_MAX_HEAP={HEAP_LIMIT}); wall times are the median of {runs} runs, with the MAD as a share of it")
    print(f"{'benchmark':<12} {'backend':<8} {'ms':>9} {'MAD':>6} {'x C':>6} " + " ".join(f"{k:>15}" for k in columns))
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        empty_text = None
        if native:
            b = subprocess.run([capstan, "native", "--x64", "-o", str(t / "empty.native"), EMPTY], cwd=ROOT,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            try:
                if b.returncode != 0:
                    raise Refused(f"build failed: {(b.stdout.strip().splitlines() or ['(no message)'])[0]}")
                empty_text = native_text_bytes(t / "empty.native")
            except Refused as e:
                print(f"{EMPTY}: {e}")
                status = 1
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
            for kind in (["c"] + (["native"] if native else [])):
                exe = t / f"{n}.{kind}"
                if kind == "native":
                    build = [capstan, "native", "--x64", "-o", str(exe), str(src.relative_to(ROOT))]
                else:
                    build = [capstan, "build", "-o", str(exe), str(src)]
                b = subprocess.run(build, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                if b.returncode != 0:
                    first = (b.stdout.strip().splitlines() or ["(no message)"])[0]
                    print(f"{n:<12} {kind:<8} build failed: {first}")
                    status = 1
                    continue
                if kind == "native":
                    backend = "native"
                else:
                    fam = c_family_of(exe, cc)
                    if fam is None:
                        print(f"{n:<12} c        the C compiler that built it is neither gcc nor clang")
                        status = 1
                        continue
                    backend = f"c-{fam}"
                try:
                    m = measure([str(exe)], expected, runs, counted=True)
                    counters = dict(m["counters"])
                    if kind == "c":
                        # The C runtime's collector scans the stack conservatively, and minor, full
                        # and peak_heap depend on what it keeps: COUNTER_RUNS more runs must give
                        # the same figures, so no variation is tolerated that was not measured.
                        agree([str(exe)], expected, counter_runs, m["counters"])
                    if backend == "native":
                        if empty_text is None:
                            raise Refused(f"no code size: {EMPTY} was not measured")
                        counters["code_bytes"] = native_text_bytes(exe) - empty_text
                        # The same program, instrumented: its executed instructions, exactly.
                        ic = t / f"{n}.native.ic"
                        b = subprocess.run([capstan, "native", "--x64", "--count-instructions", "-o", str(ic),
                                            str(src.relative_to(ROOT))],
                                           cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
                        if b.returncode != 0:
                            raise Refused("instrumented build failed: " + (b.stdout.strip().splitlines() or ["(no message)"])[0])
                        counters["instructions"] = measure_instructions(ic, expected, runs)
                except Refused as e:
                    print(f"{n:<12} {backend:<8} not measured: {e}")
                    status = 1
                    continue
                med, mad = median_mad(m["times"])
                ratio = med / c_med if c_med > 0 else 0.0
                print(f"{n:<12} {backend:<8} {med * 1000:9.1f} {mad * 100:5.1f}% {ratio:5.2f}x "
                      + " ".join(f"{counters[k]:>15}" if k in counters else f"{'-':>15}" for k in columns))
                results.append([n, backend, f"{med:.6f}", f"{mad:.4f}", f"{ratio:.3f}"]
                               + [f"{k}={v}" for k, v in counters.items()])
                for k in (limits.COUNTERS[backend] if gate_counters else ()):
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

        # Compiler work: its figures must agree from run to run, measured with the native-built
        # compiler, whose collector is precise (the C runtime's scans the stack conservatively,
        # so how much garbage it keeps can vary slightly between runs: see the module notes).
        if not native:
            print("compiler work: measured with the native-built compiler, on Linux x86-64 only; not measured here")
        else:
            print("compiler work (the native-built compiler compiling the compiler; its figures must agree between runs)")
            srcs = makefile_src()
            compiler = t / "capstanc-native"
            b = subprocess.run([str(ROOT / "build" / "capstanc"), "native", "-o", str(compiler), "--rt", "lib/native/rt.cap", *srcs],
                               cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            if b.returncode != 0:
                print(f"  compiler: the native-built compiler failed to build: {(b.stdout.strip().splitlines() or ['(no message)'])[0]}")
                status = 1
            else:
                compiler.chmod(0o755)
            for route in (("build", "native") if b.returncode == 0 else ()):
                out = t / ("self.c" if route == "build" else "self")
                # Through the launcher, as the toolchain runs, so the files it names are passed open.
                cmd = [sys.executable, "-I", "-S", str(ROOT / "bin" / "capstan-launch"), str(compiler), route, "-o", str(out)]
                if route == "native":
                    cmd += ["--rt", "lib/native/rt.cap"]
                cmd += srcs
                try:
                    times, fields = [], None
                    for i in range(runs):
                        # Every run starts from the same state: the output is removed first (the
                        # compiler's work differs by a few hundred bytes when it already exists).
                        out.unlink(missing_ok=True)
                        start = time.perf_counter()
                        r = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=measured_env())
                        times.append(time.perf_counter() - start)
                        if r.returncode != 0:
                            raise Refused(f"exit status {r.returncode}")
                        these = parse_gc(r.stderr.decode("utf-8", "replace"))
                        if fields is not None:
                            diff = differences(fields, these, 1, i + 1)
                            if diff:
                                raise Refused(diff)
                        fields = these
                except Refused as e:
                    print(f"  compiler {route}: not measured: {e}")
                    status = 1
                    continue
                med, mad = median_mad(times)
                print(f"{'compiler':<12} {route:<8} {med * 1000:9.1f} {mad * 100:5.1f}% {'':>6} "
                      + " ".join(f"{fields[v]:>15}" for v in GATED.values()))
                results.append(["compiler", route, f"{med:.6f}", f"{mad:.4f}", ""]
                               + [f"{k}={fields[v]}" for k, v in GATED.items()])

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
