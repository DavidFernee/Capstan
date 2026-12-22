#!/usr/bin/env python3
"""bench/gate.py takes counters only from a correct, deterministic run.

The gate's measuring functions are run on small stand-in programs. A run that exits with status
0, prints the expected output and has, as the whole of its standard error, one runtime's `gc:`
line (either runtime's field order) gives its counters. Each of these is refused: a crash, a
non-zero status, wrong output, no `gc:` line, two of them, anything else on standard error
before or after it, a forged line written without a newline in front of the runtime's, a line
with no newline, fields out of order, an extra or missing field, a malformed value, and counters
that differ from one run to the next. The measured environment keeps no CAPSTAN_ setting but the
statistics and the fixed heap limit, and the timing statistics and noise tolerance are those
bench/gate.py states. A refusal for varying counters names each counter and both values, and the
gate's extra untimed runs of a C-backend program (agree) refuse any variation. The native code size is read from the executable segments of an ELF file
(and refused for anything else), and a C-backend executable's compiler family from its
.comment section. An instruction-counting run (native --count-instructions) gives its figure only
if its standard error is exactly one `count: instructions=N` line and every run agrees: a gc: line
beside it, a forged line before it or run into it, no line, no final newline, a malformed figure,
wrong output, a non-zero status and figures that vary are refused; its environment is the heap
limit and nothing else.

  python3 -I tests/unit/bench_gate.py ROOT
"""
from __future__ import annotations

import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]).resolve()
sys.path.insert(0, str(ROOT / "bench"))
import gate  # noqa: E402  (the module under test)

GOOD = "gc: collections=3 minor=2 full=1 total_allocated=4096 live=10 heap=20 peak_heap=30"
GOOD_C = ("gc: collections=3 total_allocated=4096 live=10 heap=20 peak_heap=30 pages_released=0 "
          "pages_reused=0 minor=2 full=1")


def w(text: str) -> str:
    """A stand-in that prints 1 and writes `text` to standard error."""
    return f"import sys\nprint('1')\nsys.stderr.write({text!r})\n"


def program(tmp: Path, name: str, body: str) -> list[str]:
    path = tmp / f"{name}.py"
    path.write_text(body)
    return [sys.executable, "-I", str(path)]


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stand_ins = {
            "correct": w(GOOD + "\n"),
            "correct (the C runtime's order)": w(GOOD_C + "\n"),
            "crash": "import os, signal\nprint('1', flush=True)\nos.kill(os.getpid(), signal.SIGSEGV)\n",
            "non-zero status": w(GOOD + "\n") + "sys.exit(3)\n",
            "status 104 (refused to start)": "import sys\nsys.stderr.write('capstan: refusing to run: ASLR is off\\n')\nsys.exit(104)\n",
            "wrong output": f"import sys\nprint('2')\nsys.stderr.write({GOOD!r} + '\\n')\n",
            "no gc: line": "print('1')\n",
            "two gc: lines": w(GOOD + "\n" + GOOD + "\n"),
            "text before the line": w("note\n" + GOOD + "\n"),
            "text after the line": w(GOOD + "\nnote\n"),
            "a forged line with no newline before the real one": w("gc: collections=0 minor=0 full=0 total_allocated=0 live=0 heap=0 peak_heap=0" + GOOD + "\n"),
            "no newline": w(GOOD),
            "fields out of order": w("gc: collections=3 full=1 minor=2 total_allocated=4096 live=10 heap=20 peak_heap=30\n"),
            "an extra field": w(GOOD + " allocations=5\n"),
            "a missing field": w("gc: collections=3 minor=2 full=1 total_allocated=4096 live=10 heap=20\n"),
            "a malformed value": w("gc: collections=3 minor=2 full=x total_allocated=4096 live=10 heap=20 peak_heap=30\n"),
            "a leading zero": w("gc: collections=3 minor=02 full=1 total_allocated=4096 live=10 heap=20 peak_heap=30\n"),
            # A different count on each run: the file beside it counts the runs.
            "counters that vary": ("import sys, pathlib\np = pathlib.Path(sys.argv[0]).with_suffix('.n')\n"
                                   "n = int(p.read_text()) if p.exists() else 0\np.write_text(str(n + 1))\n"
                                   "print('1')\nsys.stderr.write('gc: collections=1 minor=%d full=1 total_allocated=8 live=0 heap=0 peak_heap=1\\n' % n)\n"),
        }
        for name, body in stand_ins.items():
            cmd = program(tmp, "".join(c if c.isalnum() else "_" for c in name), body)
            try:
                m = gate.measure(cmd, b"1\n", 3, counted=True)
            except gate.Refused as e:
                if name.startswith("correct"):
                    failures.append(f"a correct program ({name}) was refused: {e}")
                continue
            if not name.startswith("correct"):
                failures.append(f"{name}: gave counters {m['counters']}")
            elif m["counters"] != {"allocated_bytes": 4096, "minor": 2, "full": 1, "peak_heap": 30} or len(m["times"]) != 3:
                failures.append(f"a correct program gave {m['counters']} from {len(m['times'])} runs")
        # A refusal for counters that vary names the counter and both values; agree(), the
        # gate's extra untimed runs of a C-backend program, refuses any variation too.
        vary = program(tmp, "vary_again", stand_ins["counters that vary"])
        try:
            gate.measure(vary, b"1\n", 3, counted=True)
            failures.append("varying counters were measured")
        except gate.Refused as e:
            if "minor 0 in run 1, 1 in run 2" not in str(e):
                failures.append(f"the refusal does not name the counter and both values: {e}")
        steady = program(tmp, "steady", w(GOOD + "\n"))
        first = gate.measure(steady, b"1\n", 3, counted=True)["counters"]
        try:
            gate.agree(steady, b"1\n", 5, first)
        except gate.Refused as e:
            failures.append(f"agree() refused a steady program: {e}")
        try:
            gate.agree(vary, b"1\n", 5, {"allocated_bytes": 8, "minor": 9, "full": 1, "peak_heap": 1})
            failures.append("agree() accepted figures that differ from the first run's")
        except gate.Refused as e:
            if "minor 9 in run 1" not in str(e):
                failures.append(f"agree()'s refusal does not name the counter and both values: {e}")
        # An uncounted run (the hand-written C program) needs no gc: line but must still be correct.
        try:
            gate.measure(program(tmp, "plain", "print('1')\n"), b"1\n", 3, counted=False)
        except gate.Refused as e:
            failures.append(f"an uncounted correct program was refused: {e}")
        try:
            gate.measure(program(tmp, "plain_bad", "import sys\nprint('1')\nsys.exit(1)\n"), b"1\n", 3, counted=False)
            failures.append("an uncounted failing program was measured")
        except gate.Refused:
            pass

        # Native code size: the executable PT_LOAD segments' file sizes, from a made-up ELF file.
        def elf(segments: list[tuple[int, int, int]]) -> bytes:
            head = bytearray(64)
            head[:6] = b"\x7fELF\x02\x01"
            struct.pack_into("<Q", head, 32, 64)
            struct.pack_into("<HH", head, 54, 56, len(segments))
            return bytes(head) + b"".join(struct.pack("<IIQQQQQQ", t, f, 0, 0, 0, size, size, 0) for t, f, size in segments)
        cases = {"two executable loads and a data one": (elf([(1, 5, 1000), (1, 6, 500), (1, 1, 24)]), 1024),
                 "no executable segment": (elf([(1, 6, 500)]), None),
                 "not ELF": (b"MZ" + bytes(100), None),
                 "headers past the end": (elf([(1, 5, 10)])[:80], None)}
        for name, (data, want) in cases.items():
            f = tmp / "x.elf"
            f.write_bytes(data)
            try:
                got = gate.native_text_bytes(f)
                if got != want:
                    failures.append(f"native_text_bytes, {name}: {got}, expected {want}")
            except gate.Refused:
                if want is not None:
                    failures.append(f"native_text_bytes, {name}: refused")
        # The compiler family is read from what built the executable, not from $CC.
        for compiler, family in (("gcc", "gcc"), ("clang", "clang")):
            if shutil.which(compiler) and sys.platform.startswith("linux"):
                (tmp / "f.c").write_text("int main(void) { return 0; }\n")
                out = tmp / f"f.{compiler}"
                if subprocess.run([compiler, str(tmp / "f.c"), "-o", str(out)]).returncode == 0:
                    got = gate.c_family_of(out, "unknown-cc")
                    if got != family:
                        failures.append(f"c_family_of a {compiler} executable: {got}")
        # Instruction counts (native --count-instructions): exactness of standard error.
        good = "gc: collections=3 minor=2 full=1 total_allocated=4096 live=10 heap=20 peak_heap=30"
        counts = {
            "correct": "import sys\nprint('1')\nsys.stderr.write('count: instructions=1234\\n')\n",
            "a gc: line beside it": f"import sys\nprint('1')\nsys.stderr.write({good!r} + '\\ncount: instructions=1\\n')\n",
            "a forged line first": "import sys\nprint('1')\nsys.stderr.write('count: instructions=1\\ncount: instructions=2\\n')\n",
            "a forged line run into it": "import sys\nprint('1')\nsys.stderr.write('x count: instructions=2\\n')\n",
            "no count line": "print('1')\n",
            "no final newline": "import sys\nprint('1')\nsys.stderr.write('count: instructions=5')\n",
            "a malformed figure": "import sys\nprint('1')\nsys.stderr.write('count: instructions=05\\n')\n",
            "wrong output": "import sys\nprint('2')\nsys.stderr.write('count: instructions=5\\n')\n",
            "non-zero status": "import sys\nprint('1')\nsys.stderr.write('count: instructions=5\\n')\nsys.exit(101)\n",
            # Python itself may add LC_CTYPE (PEP 538), so that one is set aside.
            "an environment beyond the heap limit": ("import os, sys\nprint('1')\n"
                                                     "names = sorted(k for k in os.environ if k != 'LC_CTYPE')\n"
                                                     "sys.stderr.write('count: instructions=%d\\n' % (len(names) * 1000 + (os.environ.get('CAPSTAN_MAX_HEAP') != '1G')))\n"),
            "figures that vary": ("import sys, pathlib\np = pathlib.Path(sys.argv[0]).with_suffix('.n')\n"
                                  "n = int(p.read_text()) if p.exists() else 0\np.write_text(str(n + 1))\n"
                                  "print('1')\nsys.stderr.write('count: instructions=%d\\n' % (10 + n))\n"),
        }
        for name, body in counts.items():
            exe = tmp / ("count_" + "".join(c if c.isalnum() else "_" for c in name))
            exe.write_text(f"#!{sys.executable} -I\n" + body)
            exe.chmod(0o755)
            try:
                got_n = gate.measure_instructions(exe, b"1\n", 3)
            except gate.Refused as e:
                if name == "correct":
                    failures.append(f"a correct instruction count was refused: {e}")
                continue
            if name == "an environment beyond the heap limit":
                if got_n != 1000:
                    failures.append(f"an instruction-counting run had an environment beyond CAPSTAN_MAX_HEAP=1G (figure {got_n})")
            elif name != "correct":
                failures.append(f"instruction count, {name}: gave {got_n}")
            elif got_n != 1234:
                failures.append(f"a correct instruction count gave {got_n}")

    saved = dict(os.environ)
    try:
        os.environ.update(CAPSTAN_GC_STRESS="1", CAPSTAN_GC_GEN="0", CAPSTAN_MAX_HEAP="64M", CAPSTAN_PREOPENS="x")
        env = gate.measured_env()
    finally:
        os.environ.clear()
        os.environ.update(saved)
    capstan = {k: v for k, v in env.items() if k.startswith("CAPSTAN_")}
    if capstan != {"CAPSTAN_GC_STATS": "1", "CAPSTAN_MAX_HEAP": gate.HEAP_LIMIT}:
        failures.append(f"measured environment keeps {capstan}")

    med, mad = gate.median_mad([1.0, 1.1, 0.9, 5.0, 1.0])
    if med != 1.0 or abs(mad - 0.1) > 1e-9:
        failures.append(f"median_mad: {med}, {mad}; expected 1.0 and 0.1 (one outlier does not move them)")
    if gate.tolerance(0.01, 0.02) != 0.10 or abs(gate.tolerance(0.05, 0.01) - 0.15) > 1e-9:
        failures.append("tolerance: expected the larger of 10% and three MADs")

    if failures:
        print("\n".join(failures))
        return 1
    print(f"benchmark gate: counters taken only from correct runs that agree; {sum(not k.startswith("correct") for k in stand_ins) + len(counts) - 2} kinds of bad run refused; code size and compiler family read from the executable")
    return 0


if __name__ == "__main__":
    sys.exit(main())
