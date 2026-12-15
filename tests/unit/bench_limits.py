#!/usr/bin/env python3
"""bench/limits.py check refuses every way of raising a benchmark counter limit.

In a scratch git repository holding a copy of bench/limits.py, a base ledger is committed and
then changed. The check must accept an unchanged ledger and a ledger with a tighter row
appended, and refuse: a row edited in place (its figure rewritten, so its own limit still
agrees), a tighter later row deleted, a looser row appended, a limit that does not follow from
its figure (including a collection count given the 5% rounding of a byte count), a missing
counter, an unknown backend, a counter its backend does not have (code_bytes or instructions for
the C backend), and an unreadable base. The two rounding rules are checked at their edges; the
executed-instruction count (native only) has the collection counts' rule, n + n // 20.

  python3 -I tests/unit/bench_limits.py ROOT
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[2])
HEADER = "date\tcommit\tbenchmark\tbackend\tcounter\tvalue\tlimit"
COMMON = ("allocated_bytes", "minor", "full", "peak_heap")
COUNTERS = {"native": COMMON + ("code_bytes", "instructions"), "c-gcc": COMMON, "c-clang": COMMON}


def row(date: str, bench: str, backend: str, counter: str, value: int, limit: int | None = None) -> str:
    sys.path.insert(0, str(ROOT / "bench"))
    import limits  # noqa: E402  (the module under test, for its rounding rule)
    lim = limits.limit_of(counter, value) if limit is None else limit
    return "\t".join([date, "abcdef12", bench, backend, counter, str(value), str(lim)])


def main() -> int:
    base_rows = [HEADER]
    for backend, counters in COUNTERS.items():
        for counter in counters:
            base_rows.append(row("2026-12-13", "a", backend, counter, 1000))   # limit 1050
    base_rows.append(row("2026-12-14", "a", "native", "allocated_bytes", 800))  # limit 840, tighter
    n = len(base_rows)
    cases = {
        "unchanged": (base_rows, True),
        "a tighter row appended": (base_rows + [row("2026-12-15", "a", "native", "allocated_bytes", 700)], True),
        "a row edited in place": (base_rows[:n - 1] + [row("2026-12-14", "a", "native", "allocated_bytes", 900)], False),
        "a tighter later row deleted": (base_rows[:n - 1], False),
        "a looser row appended": (base_rows + [row("2026-12-15", "a", "native", "allocated_bytes", 820)], False),
        "a limit that does not follow from its figure": (base_rows + [row("2026-12-15", "a", "c-gcc", "minor", 900, 1000)], False),
        "an unknown backend": (base_rows + [row("2026-12-15", "a", "c-tcc", "minor", 900)], False),
        "an unknown counter": (base_rows + [row("2026-12-15", "a", "native", "cycles", 900)], False),
        "code_bytes for the C backend": (base_rows + [row("2026-12-15", "a", "c-gcc", "code_bytes", 900)], False),
        "a full count given the byte rounding": (base_rows + [row("2026-12-15", "a", "c-gcc", "full", 5, 6)], False),
        "a full count with its own rule": (base_rows + [row("2026-12-15", "a", "c-gcc", "full", 5)], True),
        "instructions for the C backend": (base_rows + [row("2026-12-15", "a", "c-clang", "instructions", 900)], False),
        "an instruction count given the byte rounding (1001: 1052, not 1051)": (base_rows + [row("2026-12-15", "a", "native", "instructions", 1001, 1052)], False),
        "a looser instruction count appended": (base_rows + [row("2026-12-15", "a", "native", "instructions", 1001)], False),
        "a tighter instruction count appended": (base_rows + [row("2026-12-15", "a", "native", "instructions", 999)], True),
    }
    failures = []
    sys.path.insert(0, str(ROOT / "bench"))
    import limits  # noqa: E402
    for counter, value, want in (("minor", 0, 0), ("full", 1, 1), ("full", 5, 5), ("minor", 19, 19),
                                 ("minor", 20, 21), ("minor", 39, 40), ("minor", 40, 42),
                                 ("allocated_bytes", 0, 0), ("allocated_bytes", 1, 2), ("peak_heap", 20, 21),
                                 ("code_bytes", 348, 366), ("allocated_bytes", 100, 105),
                                 ("instructions", 19, 19), ("instructions", 1001, 1051), ("instructions", 1015279273, 1066043236)):
        if limits.limit_of(counter, value) != want:
            failures.append(f"limit_of({counter}, {value}) = {limits.limit_of(counter, value)}, expected {want}")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_") and k != "CAPSTAN_LIMITS_BASE"}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "bench").mkdir()
        shutil.copy(ROOT / "bench" / "limits.py", repo / "bench" / "limits.py")
        (repo / "bench" / "a.cap").write_text("int main() { return 0; }\n")
        ledger = repo / "bench" / "counter-limits.tsv"

        def git(*args: str) -> str:
            return subprocess.run(["git", "-C", str(repo), *args], env=env, check=True, text=True,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE).stdout.strip()

        def check(base: str | None) -> subprocess.CompletedProcess:
            e = dict(env)
            if base is not None:
                e["CAPSTAN_LIMITS_BASE"] = base
            return subprocess.run([sys.executable, "-I", str(repo / "bench" / "limits.py"), "check"], env=e,
                                  text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        git("init", "-q", "-b", "main")
        ledger.write_text("# comment\n" + "\n".join(base_rows) + "\n")
        git("add", "-A")
        git("commit", "-q", "-m", "base")
        base = git("rev-parse", "HEAD")
        for name, (rows, accept) in cases.items():
            ledger.write_text("# comment, changed freely\n" + "\n".join(rows) + "\n")
            r = check(base)
            if (r.returncode == 0) != accept:
                failures.append(f"{name}: {'refused' if accept else 'accepted'}: {r.stdout.strip()}")
        ledger.write_text("# comment\n" + "\n".join(base_rows) + "\n")
        missing = [r for r in base_rows if "\tc-clang\tfull\t" not in r]
        ledger.write_text("\n".join(missing) + "\n")
        git("add", "-A")
        git("commit", "-q", "-m", "a counter missing")
        r = check(git("rev-parse", "HEAD"))
        if r.returncode == 0 or "no full limit for c-clang" not in r.stdout:
            failures.append(f"a missing counter: accepted or not named: {r.stdout.strip()}")
        ledger.write_text("# comment\n" + "\n".join(base_rows) + "\n")
        for name, b in (("a base that is not a commit", "0" * 40), ("no base and no origin/main", None)):
            r = check(b)
            if r.returncode == 0:
                failures.append(f"{name}: accepted")
        r = subprocess.run([sys.executable, "-I", str(repo / "bench" / "limits.py"), "get", "a", "native", "allocated_bytes"],
                           env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0 or r.stdout.strip() != "840":
            failures.append(f"get a native allocated_bytes: {r.returncode} {r.stdout.strip()!r}, expected 840")
        ledger.write_text(ledger.read_text() + "broken\trow\n")
        r = subprocess.run([sys.executable, "-I", str(repo / "bench" / "limits.py"), "get", "a", "native", "minor"],
                           env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode == 0:
            failures.append("get on a malformed ledger succeeded")
    if failures:
        print("\n".join(failures))
        return 1
    print(f"benchmark counter limits: {len(cases) + 3} ledger cases; edits, deletions, raises, a missing counter and an unreadable base are refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
