#!/usr/bin/env python3
"""The native backend's benchmark limits: an append-only ledger that may only go down.

bench/native-limits.tsv records, for each benchmark and each C compiler family (gcc, clang), the
ratio of the native program's instruction count (cachegrind Ir) to the hand-written C program's,
and the limit set from it: 5% above the measured ratio, rounded up to a hundredth. The limit in
force is the last row for that benchmark and compiler. A new row is added when an optimisation
stage (docs/architecture/NATIVE-OPTIMISATION-TRACK.md) makes the native backend faster; a row is
never edited or removed, and a limit is never raised. `check` refuses a ledger that breaks
these rules, so a raised limit fails the test suite on every pull request:

  - the base ledger's rows (header included, comments ignored) must be an exact prefix of this
    one, so a row cannot be edited or removed;
  - no row may raise the limit in force for its benchmark and compiler;
  - each row's ratio and limit must follow from its own counts.

The base is the ledger at the merge base of HEAD and origin/main, or at CAPSTAN_LIMITS_BASE (a
revision) when that is set. In GitHub Actions, whose checkouts are shallow: on a pull request,
the first parent of the tested merge commit (fetched if absent); on main and on release tags,
the file itself; otherwise the tip of main, fetched. If no base can be read, the check fails.

  python3 -I bench/limits.py get BENCHMARK CC_FAMILY     prints the limit in force, or 0
  python3 -I bench/limits.py check                        validates the ledger
  python3 -I bench/limits.py row DATE COMMIT BENCHMARK CC_FAMILY NATIVE_IR C_IR
                                                          prints a new row for the ledger
"""
from __future__ import annotations

import math
import os
import re
import subprocess
import sys
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "native-limits.tsv"
ROOT = LEDGER.parent.parent
REL = "bench/native-limits.tsv"
COLUMNS = ["date", "commit", "benchmark", "cc", "native_ir", "c_ir", "ratio", "limit"]
FAMILIES = ("gcc", "clang")
MARGIN = 1.05


def ratio_of(native_ir: int, c_ir: int) -> str:
    return "%.3f" % (native_ir / c_ir)


def limit_of(ratio: str) -> str:
    # 5% above the ratio, rounded up to a hundredth. Integer arithmetic on thousandths keeps the
    # rounding exact: limit_hundredths = ceil(ratio_thousandths * 105 / 1000).
    thousandths = int(round(float(ratio) * 1000))
    return "%.2f" % (math.ceil(thousandths * 105 / 1000) / 100)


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
    last: dict[tuple[str, str], dict[str, str]] = {}
    last_date = ""
    for row in rows:
        at = f"line {row['line']} ({row['benchmark']}, {row['cc']})"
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
        if row["cc"] not in FAMILIES:
            errors.append(f"{at}: compiler family {row['cc']!r} is not one of {', '.join(FAMILIES)}")
        try:
            native_ir, c_ir = int(row["native_ir"]), int(row["c_ir"])
        except ValueError:
            errors.append(f"{at}: instruction counts must be whole numbers")
            continue
        if native_ir <= 0 or c_ir <= 0:
            errors.append(f"{at}: instruction counts must be positive")
            continue
        if row["ratio"] != ratio_of(native_ir, c_ir):
            errors.append(f"{at}: ratio {row['ratio']} is not native_ir / c_ir = {ratio_of(native_ir, c_ir)}")
        if row["limit"] != limit_of(row["ratio"]):
            errors.append(f"{at}: limit {row['limit']} is not 5% above the ratio, rounded up to a hundredth ({limit_of(row['ratio'])})")
        key = (row["benchmark"], row["cc"])
        prev = last.get(key)
        if prev is not None and float(row["limit"]) > float(prev["limit"]):
            errors.append(f"{at}: limit {row['limit']} is above the earlier {prev['limit']} (line {prev['line']}); native limits may only go down")
        last[key] = row
    for cap in sorted(LEDGER.parent.glob("*.cap")):
        for fam in FAMILIES:
            if (cap.stem, fam) not in last:
                errors.append(f"bench/{cap.name}: no native limit for {fam}; measure one and add a row")
    return errors


def get(benchmark: str, family: str) -> str | None:
    errors: list[str] = []
    limit = "0"
    for row in read(errors):
        if row["benchmark"] == benchmark and row["cc"] == family:
            limit = row["limit"]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return None
    return limit


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "get":
        limit = get(argv[1], argv[2])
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
        print(f"native benchmark limits: {len(rows)} ledger rows, each limit 5% above its measured Ir ratio and none raised")
        return 0
    if len(argv) == 7 and argv[0] == "row":
        date, commit, benchmark, family, native_ir, c_ir = argv[1:]
        ratio = ratio_of(int(native_ir), int(c_ir))
        print("\t".join([date, commit, benchmark, family, native_ir, c_ir, ratio, limit_of(ratio)]))
        return 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
