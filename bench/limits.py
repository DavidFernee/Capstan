#!/usr/bin/env python3
"""The native backend's benchmark limits: an append-only ledger that may only go down.

bench/native-limits.tsv records, for each benchmark and each C compiler family (gcc, clang), the
ratio of the native program's instruction count (cachegrind Ir) to the hand-written C program's,
and the limit set from it: 5% above the measured ratio, rounded up to a hundredth. The limit in
force is the last row for that benchmark and compiler. A new row is added when an optimisation
stage (docs/architecture/NATIVE-OPTIMISATION-TRACK.md) makes the native backend faster; a row is
never edited or removed, and a limit is never raised. `check` refuses a ledger that breaks
these rules, so a raised limit fails the test suite on every pull request.

  python3 -I bench/limits.py get BENCHMARK CC_FAMILY     prints the limit in force, or 0
  python3 -I bench/limits.py check                        validates the ledger
  python3 -I bench/limits.py row DATE COMMIT BENCHMARK CC_FAMILY NATIVE_IR C_IR
                                                          prints a new row for the ledger
"""
from __future__ import annotations

import math
import re
import sys
from pathlib import Path

LEDGER = Path(__file__).resolve().parent / "native-limits.tsv"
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


def read(errors: list[str]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    header_seen = False
    for n, line in enumerate(LEDGER.read_text(encoding="utf-8").splitlines(), 1):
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
    rows = read(errors)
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


def get(benchmark: str, family: str) -> str:
    errors: list[str] = []
    limit = "0"
    for row in read(errors):
        if row["benchmark"] == benchmark and row["cc"] == family:
            limit = row["limit"]
    return limit


def main(argv: list[str]) -> int:
    if len(argv) == 3 and argv[0] == "get":
        print(get(argv[1], argv[2]))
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
