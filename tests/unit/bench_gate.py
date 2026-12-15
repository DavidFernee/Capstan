#!/usr/bin/env python3
"""bench/gate.py takes counters only from a correct, deterministic run.

The gate's measuring functions are run on small stand-in programs. A run that exits with status
0, prints the expected output and one well-formed `gc:` line gives its counters. Each of these is
refused: a crash, a non-zero status, wrong output, no `gc:` line, two of them, a malformed or
missing field, and counters that differ from one run to the next. The measured environment keeps
no CAPSTAN_ setting but the statistics and the fixed heap limit, and the timing statistics and
noise tolerance are those bench/gate.py states. An instruction-counting run gives its figure only
if its standard error is exactly one `count: instructions=N` line and every run agrees: anything
else on standard error, a second count line, a malformed figure, wrong output, a non-zero status
and figures that vary are refused; its environment is the heap limit and nothing else.

  python3 -I tests/unit/bench_gate.py ROOT
"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]).resolve()
sys.path.insert(0, str(ROOT / "bench"))
import gate  # noqa: E402  (the module under test)

GOOD = "gc: collections=3 minor=2 full=1 total_allocated=4096 live=10 heap=20 peak_heap=30"


def program(tmp: Path, name: str, body: str) -> list[str]:
    path = tmp / f"{name}.py"
    path.write_text(body)
    return [sys.executable, "-I", str(path)]


def main() -> int:
    failures: list[str] = []
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        stand_ins = {
            "correct": f"import sys\nprint('1')\nsys.stderr.write({GOOD!r} + '\\n')\n",
            "crash": "import os, signal\nprint('1', flush=True)\nos.kill(os.getpid(), signal.SIGSEGV)\n",
            "non-zero status": f"import sys\nprint('1')\nsys.stderr.write({GOOD!r} + '\\n')\nsys.exit(3)\n",
            "status 104 (refused to start)": "import sys\nsys.stderr.write('capstan: refusing to run: ASLR is off\\n')\nsys.exit(104)\n",
            "wrong output": f"import sys\nprint('2')\nsys.stderr.write({GOOD!r} + '\\n')\n",
            "no gc: line": "print('1')\n",
            "two gc: lines": f"import sys\nprint('1')\nsys.stderr.write({GOOD!r} + '\\n' + {GOOD!r} + '\\n')\n",
            "a malformed field": "import sys\nprint('1')\nsys.stderr.write('gc: minor=2 full=x total_allocated=1 peak_heap=1\\n')\n",
            "a missing field": "import sys\nprint('1')\nsys.stderr.write('gc: minor=2 total_allocated=1 peak_heap=1\\n')\n",
            "a field given twice": "import sys\nprint('1')\nsys.stderr.write('gc: minor=2 minor=2 full=1 total_allocated=1 peak_heap=1\\n')\n",
            # A different count on each run: the file beside it counts the runs.
            "counters that vary": ("import sys, pathlib\np = pathlib.Path(sys.argv[0]).with_suffix('.n')\n"
                                   "n = int(p.read_text()) if p.exists() else 0\np.write_text(str(n + 1))\n"
                                   "print('1')\nsys.stderr.write('gc: minor=%d full=1 total_allocated=8 peak_heap=1\\n' % n)\n"),
        }
        for name, body in stand_ins.items():
            cmd = program(tmp, name.replace(" ", "_").replace(":", "").replace("(", "").replace(")", ""), body)
            try:
                m = gate.measure(cmd, b"1\n", 3, counted=True)
            except gate.Refused as e:
                if name == "correct":
                    failures.append(f"a correct program was refused: {e}")
                continue
            if name != "correct":
                failures.append(f"{name}: gave counters {m['counters']}")
            elif m["counters"] != {"allocated_bytes": 4096, "minor": 2, "full": 1} or len(m["times"]) != 3:
                failures.append(f"a correct program gave {m['counters']} from {len(m['times'])} runs")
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

        # Instruction counts (native --count-instructions): exactness of standard error.
        counts = {
            "correct": "import sys\nprint('1')\nsys.stderr.write('count: instructions=1234\\n')\n",
            "also a gc: line": f"import sys\nprint('1')\nsys.stderr.write({GOOD!r} + '\\ncount: instructions=1\\n')\n",
            "a forged line first": "import sys\nprint('1')\nsys.stderr.write('count: instructions=1\\ncount: instructions=2\\n')\n",
            "a forged line run into it": "import sys\nprint('1')\nsys.stderr.write('x count: instructions=2\\n')\n",
            "no count line": "print('1')\n",
            "no final newline": "import sys\nprint('1')\nsys.stderr.write('count: instructions=5')\n",
            "a malformed figure": "import sys\nprint('1')\nsys.stderr.write('count: instructions=05\\n')\n",
            "wrong output": "import sys\nprint('2')\nsys.stderr.write('count: instructions=5\\n')\n",
            "non-zero status": "import sys\nprint('1')\nsys.stderr.write('count: instructions=5\\n')\nsys.exit(101)\n",
            "an environment beyond the heap limit": ("import os, sys\nprint('1')\n"
                                                     # Python itself may add LC_CTYPE (PEP 538), so that one is set aside.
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
                n = gate.measure_instructions(exe, b"1\n", 3)
            except gate.Refused as e:
                if name == "correct":
                    failures.append(f"a correct instruction count was refused: {e}")
                continue
            if name == "an environment beyond the heap limit":
                if n != 1000:
                    failures.append(f"an instruction-counting run had an environment beyond CAPSTAN_MAX_HEAP=1G (figure {n})")
            elif name != "correct":
                failures.append(f"instruction count, {name}: gave {n}")
            elif n != 1234:
                failures.append(f"a correct instruction count gave {n}")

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
    print(f"benchmark gate: counters taken only from correct runs that agree; {len(stand_ins) - 1 + len(counts) - 2} kinds of bad run refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
