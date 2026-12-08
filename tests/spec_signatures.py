#!/usr/bin/env python3
"""SPEC.md's built-in signatures against the compiler.

For every signature written in the first column of SPEC's "Built-in functions" table, such as
`read_file(path, max)`, compile a call with that many arguments and fail if the compiler says the
built-in takes a different number. Argument types are not checked (a call with placeholder
arguments has type errors); only the count, which is where SPEC and the compiler have drifted.

  python3 -I tests/spec_signatures.py build/capstanc
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIG = re.compile(r"`([a-z_][a-z0-9_]*)\(([^`)]*)\)`")


def signatures(spec: str) -> list[tuple[str, int]]:
    start = spec.index("## Built-in functions")
    end = spec.index("\n## ", start + 1)
    out = []
    for line in spec[start:end].splitlines():
        if not line.startswith("| `"):
            continue
        first = line.split("|")[1]
        for name, params in SIG.findall(first):
            if "..." in params:
                continue  # variadic: sql_query, run
            params = params.strip()
            out.append((name, 0 if not params else params.count(",") + 1))
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: spec_signatures.py CAPSTANC", file=sys.stderr)
        return 2
    compiler = sys.argv[1]
    sigs = signatures((ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8"))
    if len(sigs) < 40:
        print(f"spec signatures: only {len(sigs)} signatures found; the table format changed", file=sys.stderr)
        return 1
    wrong = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, arity in sigs:
            src = Path(tmp) / "call.cap"
            args = ", ".join("0" for _ in range(arity))
            src.write_text(f"void main() {{\n    {name}({args});\n}}\n", encoding="utf-8")
            res = subprocess.run([compiler, "check", str(src)], capture_output=True, text=True, timeout=60)
            m = re.search(rf"\b{re.escape(name)} expects (\d+) argument\(s\), found {arity}\b", res.stdout + res.stderr)
            if m:
                wrong.append(f"{name}: SPEC shows {arity} argument(s), the compiler expects {m.group(1)}")
    if wrong:
        print("spec signatures: SPEC.md and the compiler disagree:", file=sys.stderr)
        for w in wrong:
            print("  " + w, file=sys.stderr)
        return 1
    print(f"spec signatures: {len(sigs)} built-in signatures in SPEC.md match the compiler's argument counts")
    return 0


if __name__ == "__main__":
    sys.exit(main())
