"""Check `capstanc check --const-reads` against the `// const-reads:` comments of a source file.

Usage: run.py CAPSTANC FILE.cap [LIBRARY.cap...]

Each `// const-reads: A; B` comment says which report lines its source line must have: every part
is a substring of exactly one of them, and the line has no report the comment does not name.
A source line of FILE without the comment must have no report. Library files are checked with
it (before it on the command line) and their own reports are ignored. Concurrency A5 (docs/SPEC.md,
"Concurrency: constants confined").
"""

import re
import subprocess
import sys


def main() -> int:
    if len(sys.argv) < 3:
        print("usage: run.py CAPSTANC FILE.cap [LIBRARY.cap...]", file=sys.stderr)
        return 2
    compiler, path, libraries = sys.argv[1], sys.argv[2], sys.argv[3:]
    want: dict[int, list[str]] = {}
    with open(path, encoding="utf-8") as src:
        for number, text in enumerate(src, 1):
            m = re.search(r"// const-reads: (.*)$", text)
            if m and not text.lstrip().startswith("//"):
                want[number] = [p.strip() for p in m.group(1).split(" ; ")]
    proc = subprocess.run([compiler, "check", "--const-reads", *libraries, path], capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        print(f"const-reads: {path} does not check:\n{proc.stdout}{proc.stderr}")
        return 1
    got: dict[int, list[str]] = {}
    for text in proc.stdout.splitlines():
        m = re.match(r"^(.*):(\d+): const-reads (.*)$", text)
        if m and m.group(1) == path:
            got.setdefault(int(m.group(2)), []).append(m.group(3))
    failures = []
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
        print("constants confined: the summaries differ:\n  " + "\n  ".join(failures))
        return 1
    print(f"constants confined: {len(want)} rows of {path.split('/')[-1]} as expected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
