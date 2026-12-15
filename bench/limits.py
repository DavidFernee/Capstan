#!/usr/bin/env python3
"""The benchmark gate's counter limits: an append-only ledger whose limits may only go down.

bench/counter-limits.tsv records, for each benchmark, backend (`native`, or the C backend built by
a C compiler family: `c-gcc`, `c-clang`) and counter (bench/gate.py: allocated_bytes, minor,
full, and for the native backend only instructions), the figure measured and the limit set from
it: 5% above it, rounded up to a whole number (a figure of 0 has the limit 0); for instructions,
an exact count, n + n // 20 (5% rounded down, exact below 20). The limit in force is the last row
for that benchmark, backend and counter. A new row is added when a change makes a benchmark
allocate, collect or execute less; a row is never edited or removed, and a limit is never raised. `check` refuses a ledger that breaks these
rules, so a raised limit fails the test suite on every pull request:

  - the base ledger's rows (header included, comments ignored) must be an exact prefix of this
    one, so a row cannot be edited or removed;
  - no row may raise the limit in force for its benchmark, backend and counter;
  - each row's limit must follow from its own figure;
  - every benchmark has a limit for every backend and counter (instructions: native only, and
    refused for a C backend).

The base is the ledger at the merge base of HEAD and origin/main, or at CAPSTAN_LIMITS_BASE (a
revision) when that is set. In GitHub Actions, whose checkouts are shallow: on a pull request,
the first parent of the tested merge commit (fetched if absent); on main and on release tags,
the file itself; otherwise the tip of main, fetched. If no base can be read, the check fails.

  python3 -I bench/limits.py get BENCHMARK BACKEND COUNTER   prints the limit in force, or 0
  python3 -I bench/limits.py check                            validates the ledger
  python3 -I bench/limits.py row DATE COMMIT BENCHMARK BACKEND COUNTER VALUE
                                                              prints a new row for the ledger
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "counter-limits.tsv"
ROOT = LEDGER.parent.parent
REL = "bench/counter-limits.tsv"
COLUMNS = ["date", "commit", "benchmark", "backend", "counter", "value", "limit"]
BACKENDS = ("native", "c-gcc", "c-clang")
COUNTERS = ("allocated_bytes", "minor", "full", "instructions")
# Counters measured for the native backend only: executed instructions are counted by the native
# backend's instrumented build (capstan native --x64 --count-instructions).
NATIVE_ONLY = ("instructions",)


def limit_of(value: int, counter: str | None = None) -> int:
    if counter == "instructions":
        # An exact, deterministic count: 5% above it, rounded down, so a figure below 20 has no
        # margin at all.
        return value + value // 20
    # 5% above the figure, rounded up to a whole number, in integer arithmetic.
    return -(-value * 105 // 100)


def required(backend: str, counter: str) -> bool:
    return backend == "native" or counter not in NATIVE_ONLY


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], text=True, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=False)


def base_revision() -> tuple[str | None, str]:
    """The revision whose ledger this one must extend, or (None, why not)."""
    env = os.environ.get("CAPSTAN_LIMITS_BASE")
    if env:
        return env, "CAPSTAN_LIMITS_BASE"
    r = git("merge-base", "HEAD", "origin/main")
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip(), "the merge base with origin/main"
    if os.environ.get("GITHUB_ACTIONS") == "true":
        ref = os.environ.get("GITHUB_REF", "")
        if os.environ.get("GITHUB_EVENT_NAME") == "pull_request":
            head = git("cat-file", "-p", "HEAD")
            parents = re.findall(r"^parent ([0-9a-f]{40})$", head.stdout, re.MULTILINE)
            if head.returncode != 0 or len(parents) != 2:
                return None, "the tested pull-request commit is not a merge commit"
            first = parents[0]
            if git("cat-file", "-e", first + "^{commit}").returncode != 0:
                git("fetch", "--no-tags", "--quiet", "--depth=1", "origin", first)
            return first, "the pull request's base (first parent of the merge commit)"
        if ref == "refs/heads/main" or ref.startswith("refs/tags/"):
            return "HEAD", "the file itself on main"
        f = git("fetch", "--no-tags", "--quiet", "--depth=1", "origin", "refs/heads/main")
        tip = git("rev-parse", "FETCH_HEAD")
        if f.returncode == 0 and tip.returncode == 0:
            return tip.stdout.strip(), "the tip of main"
        return None, "could not fetch main"
    return None, "no origin/main to find a merge base with (fetch it, or set CAPSTAN_LIMITS_BASE)"


def base_text(errors: list[str]) -> str | None:
    """The base ledger's text; "" if the base has no ledger; None (with an error) if unreadable."""
    rev, why = base_revision()
    if rev is None:
        errors.append(f"cannot read the base ledger: {why}")
        return None
    if git("cat-file", "-e", rev + "^{commit}").returncode != 0:
        errors.append(f"cannot read the base ledger: {rev} ({why}) is not an available commit")
        return None
    listed = git("ls-tree", "--name-only", rev, "--", REL)
    if listed.returncode != 0:
        errors.append(f"cannot read the base ledger at {rev} ({why}): {listed.stderr.strip()}")
        return None
    if not listed.stdout.strip():
        return ""
    shown = git("show", f"{rev}:{REL}")
    if shown.returncode != 0:
        errors.append(f"cannot read the base ledger at {rev} ({why}): {shown.stderr.strip()}")
        return None
    return shown.stdout


def rows_of(text: str) -> list[str]:
    return [line for line in text.splitlines() if line.strip() and not line.startswith("#")]


def read(errors: list[str], text: str | None = None) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    header_seen = False
    if text is None:
        text = LEDGER.read_text(encoding="utf-8")
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        cells = line.split("\t")
        if not header_seen:
            if cells != COLUMNS:
                errors.append(f"line {n}: the header must be {' '.join(COLUMNS)} (tab-separated)")
            header_seen = True
            continue
        if len(cells) != len(COLUMNS):
            errors.append(f"line {n}: {len(cells)} cells, expected {len(COLUMNS)}")
            continue
        row = dict(zip(COLUMNS, cells))
        row["line"] = str(n)
        rows.append(row)
    if not header_seen:
        errors.append("no header row")
    return rows


def check() -> list[str]:
    errors: list[str] = []
    text = LEDGER.read_text(encoding="utf-8")
    base = base_text(errors)
    if base is not None:
        old, new = rows_of(base), rows_of(text)
        if new[:len(old)] != old:
            k = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
            errors.append(f"the ledger is append-only: row {k + 1} of the base ledger (the header is row 1) "
                          f"is changed or removed ({old[k]!r} -> {new[k] if k < len(new) else 'missing'!r})")
    rows = read(errors, text)
    last: dict[tuple[str, str, str], dict[str, str]] = {}
    last_date = ""
    for row in rows:
        at = f"line {row['line']} ({row['benchmark']}, {row['backend']}, {row['counter']})"
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"]):
            errors.append(f"{at}: date {row['date']!r} is not YYYY-MM-DD")
        elif row["date"] < last_date:
            errors.append(f"{at}: rows are appended in date order; {row['date']} follows {last_date}")
        else:
            last_date = row["date"]
        if not re.fullmatch(r"[0-9a-f]{8,40}", row["commit"]):
            errors.append(f"{at}: commit {row['commit']!r} is not a commit hash")
        if not re.fullmatch(r"[a-z_0-9]+", row["benchmark"]) or not (LEDGER.parent / (row["benchmark"] + ".cap")).is_file():
            errors.append(f"{at}: no benchmark bench/{row['benchmark']}.cap")
        if row["backend"] not in BACKENDS:
            errors.append(f"{at}: backend {row['backend']!r} is not one of {', '.join(BACKENDS)}")
        if row["counter"] not in COUNTERS:
            errors.append(f"{at}: counter {row['counter']!r} is not one of {', '.join(COUNTERS)}")
        elif not required(row["backend"], row["counter"]):
            errors.append(f"{at}: {row['counter']} is counted for the native backend only")
        if not re.fullmatch(r"0|[1-9][0-9]*", row["value"]) or not re.fullmatch(r"0|[1-9][0-9]*", row["limit"]):
            errors.append(f"{at}: the figure and the limit must be whole numbers")
            continue
        want = limit_of(int(row["value"]), row["counter"])
        if int(row["limit"]) != want:
            rule = "n + n // 20" if row["counter"] == "instructions" else "5% above the figure, rounded up"
            errors.append(f"{at}: limit {row['limit']} does not follow from its figure ({rule}: {want})")
        key = (row["benchmark"], row["backend"], row["counter"])
        prev = last.get(key)
        if prev is not None and int(row["limit"]) > int(prev["limit"]):
            errors.append(f"{at}: limit {row['limit']} is above the earlier {prev['limit']} (line {prev['line']}); limits may only go down")
        last[key] = row
    for cap in sorted(LEDGER.parent.glob("*.cap")):
        for backend in BACKENDS:
            for counter in COUNTERS:
                if required(backend, counter) and (cap.stem, backend, counter) not in last:
                    errors.append(f"bench/{cap.name}: no {counter} limit for {backend}; measure one and add a row")
    return errors


def get(benchmark: str, backend: str, counter: str) -> str | None:
    errors: list[str] = []
    limit = "0"
    for row in read(errors):
        if (row["benchmark"], row["backend"], row["counter"]) == (benchmark, backend, counter):
            limit = row["limit"]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return None
    return limit


def main(argv: list[str]) -> int:
    if len(argv) == 4 and argv[0] == "get":
        limit = get(argv[1], argv[2], argv[3])
        if limit is None:
            return 1
        print(limit)
        return 0
    if len(argv) == 1 and argv[0] == "check":
        errors = check()
        if errors:
            print("\n".join(errors))
            return 1
        rows = read([])
        print(f"benchmark counter limits: {len(rows)} ledger rows, each limit 5% above its measured figure and none raised")
        return 0
    if len(argv) == 7 and argv[0] == "row":
        date, commit, benchmark, backend, counter, value = argv[1:]
        print("\t".join([date, commit, benchmark, backend, counter, str(int(value)), str(limit_of(int(value), counter))]))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
