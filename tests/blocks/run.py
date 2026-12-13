"""Check `capstanc check --blocks` against the `// blocks:` comments of a source file and the class
of every builtin against tests/blocks/builtins.txt.

Usage: run.py CAPSTANC BUILTINS.txt FILE.cap [LIBRARY.cap...]

Each `// blocks: A ; B` comment says which report lines its source line must have: every part
is a substring of exactly one of them, and the line has no report the comment does not name.
A source line of FILE without the comment must have no report. Library files are checked with
it (before it on the command line) and their own reports are ignored. The builtin lines must
equal BUILTINS.txt (comments and blank lines aside), none may be unclassified, and a name
blocks_builtin does not know must count as blocking. Concurrency A6
(docs/SPEC.md, "Concurrency: the blocks effect").
"""

import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) < 4:
        print("usage: run.py CAPSTANC BUILTINS.txt FILE.cap [LIBRARY.cap...]", file=sys.stderr)
        return 2
    compiler, table, path, libraries = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
    with open(table, encoding="utf-8") as src:
        classes = [line.strip() for line in src if line.strip() and not line.startswith("#")]
    want: dict[int, list[str]] = {}
    with open(path, encoding="utf-8") as src:
        for number, text in enumerate(src, 1):
            m = re.search(r"// blocks: (.*)$", text)
            if m and not text.lstrip().startswith("//"):
                want[number] = [p.strip() for p in m.group(1).split(" ; ")]
    proc = subprocess.run([compiler, "check", "--blocks", *libraries, path], capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        print(f"blocks: {path} does not check:\n{proc.stdout}{proc.stderr}")
        return 1
    failures = []
    builtins = [t[len("blocks builtin "):] for t in proc.stdout.splitlines() if t.startswith("blocks builtin ")]
    for line in builtins:
        if "unclassified" in line:
            failures.append(f"builtin {line}: classify it in blocks_builtin and {table}")
    # A builtin added later without a class must count as waiting: the rule fails closed.
    if "blocks unclassified builtin: blocks" not in proc.stdout.splitlines():
        failures.append("a builtin blocks_builtin does not name does not count as blocking (the rule must fail closed)")
    if builtins != classes:
        extra = [b for b in builtins if b not in classes]
        missing = [c for c in classes if c not in builtins]
        failures.append(f"builtin classes differ from {table}: reported but not listed {extra}; listed but not reported {missing}")
    got: dict[int, list[str]] = {}
    for text in proc.stdout.splitlines():
        m = re.match(r"^(.*):(\d+): blocks (.*)$", text)
        if m and m.group(1) == path:
            got.setdefault(int(m.group(2)), []).append(m.group(3))
    for line in sorted(set(want) | set(got)):
        reports = list(got.get(line, []))
        parts = want.get(line, [])
        if len(parts) != len(reports):
            failures.append(f"line {line}: expected {parts}, got {reports}")
            continue
        for part in parts:
            hits = [r for r in reports if part in r]
            if len(hits) != 1:
                failures.append(f"line {line}: '{part}' matches {len(hits)} of {reports}")
                break
            reports.remove(hits[0])
    if failures:
        print("blocks effect differs:\n  " + "\n  ".join(failures))
        return 1
    print(f"blocks effect: {len(want)} rows of {path.split('/')[-1]} and {len(builtins)} builtins as expected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
