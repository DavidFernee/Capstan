#!/usr/bin/env python3
"""bench/limits.py check refuses every way of raising a native benchmark limit.

In a scratch git repository holding a copy of bench/limits.py, a base ledger is committed and
then changed. The check must accept an unchanged ledger and a ledger with a tighter row
appended, and refuse: a row edited in place (its counts rewritten, so its own ratio and limit
still agree), a tighter later row deleted, a looser row appended, and an unreadable base.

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
HEADER = "date\tcommit\tbenchmark\tcc\tnative_ir\tc_ir\tratio\tlimit"


def row(date: str, bench: str, cc: str, native_ir: int, c_ir: int) -> str:
    sys.path.insert(0, str(ROOT / "bench"))
    import limits  # noqa: E402  (the module under test, for its rounding rule)
    ratio = limits.ratio_of(native_ir, c_ir)
    return "\t".join([date, "abcdef12", bench, cc, str(native_ir), str(c_ir), ratio, limits.limit_of(ratio)])


def main() -> int:
    base_rows = [HEADER]
    for cc in ("gcc", "clang"):
        base_rows.append(row("2026-12-13", "a", cc, 1000, 100))   # 10.000 -> 10.50
    base_rows.append(row("2026-12-14", "a", "gcc", 800, 100))      # 8.000 -> 8.40, tighter
    cases = {
        "unchanged": (base_rows, True),
        "a tighter row appended": (base_rows + [row("2026-12-15", "a", "gcc", 700, 100)], True),
        "a row edited in place": ([base_rows[0], base_rows[1], base_rows[2], row("2026-12-14", "a", "gcc", 900, 100)], False),
        "a tighter later row deleted": (base_rows[:3], False),
        "a looser row appended": (base_rows + [row("2026-12-15", "a", "gcc", 950, 100)], False),
    }
    failures = []
    env = {k: v for k, v in os.environ.items() if not k.startswith("GITHUB_") and k != "CAPSTAN_LIMITS_BASE"}
    env.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@example.invalid", GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        (repo / "bench").mkdir()
        shutil.copy(ROOT / "bench" / "limits.py", repo / "bench" / "limits.py")
        (repo / "bench" / "a.cap").write_text("int main() { return 0; }\n")
        ledger = repo / "bench" / "native-limits.tsv"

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
        for name, b in (("a base that is not a commit", "0" * 40), ("no base and no origin/main", None)):
            r = check(b)
            if r.returncode == 0:
                failures.append(f"{name}: accepted")
        r = subprocess.run([sys.executable, "-I", str(repo / "bench" / "limits.py"), "get", "a", "gcc"], env=env,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode != 0 or r.stdout.strip() != "8.40":
            failures.append(f"get a gcc: {r.returncode} {r.stdout.strip()!r}, expected 8.40")
        ledger.write_text(ledger.read_text() + "broken\trow\n")
        r = subprocess.run([sys.executable, "-I", str(repo / "bench" / "limits.py"), "get", "a", "gcc"], env=env,
                           text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if r.returncode == 0:
            failures.append("get on a malformed ledger succeeded")
    if failures:
        print("\n".join(failures))
        return 1
    print(f"native benchmark limits: {len(cases) + 2} ledger cases; edits, deletions, raises and an unreadable base are refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
