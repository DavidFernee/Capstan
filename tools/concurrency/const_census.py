"""Count the repository's constants that are not Static (concurrency A5, decision D5).

Usage: python3 -I tools/concurrency/const_census.py build/capstanc   (from the repository root)

Each tracked .cap file that declares a constant is checked alone with `capstanc check
--const-reads`, which classifies its constants. A file that does not check alone (a reject test,
one file of a multi-file library) is classified from its declarations: `int`, `bool`, `int?`,
`bool?`, a string literal and an enum none of whose variants (declared in the same file) has a
payload are Static; everything else is counted as not Static, which can only over-count.
"""

import collections
import re
import subprocess
import sys

DECL = re.compile(r"^\s*(?:export |private |public )*const\s+(.+?)\s+([A-Za-z_]\w*)\s*=\s*(.*)$")


def main() -> int:
    compiler = sys.argv[1]
    files = subprocess.run(["git", "ls-files", "*.cap"], capture_output=True, text=True, check=True).stdout.split()
    total = collections.Counter()
    where = collections.Counter()
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as src:
            text = src.read()
        decls = [m for m in (DECL.match(line) for line in text.splitlines()) if m]
        if not decls:
            continue
        proc = subprocess.run([compiler, "check", "--const-reads", path], capture_output=True, text=True, timeout=300)
        classes = []
        if proc.returncode == 0:
            for line in proc.stdout.splitlines():
                m = re.match(r"^(.*?):\d+: const-reads constant \S+: .*: (Static|confined)$", line)
                if m and m.group(1) == path:
                    classes.append(m.group(2))
        else:
            plain = {m.group(1) for m in re.finditer(r"enum\s+(\w+)\s*\{([^}]*)\}", text) if "(" not in m.group(2)}
            for d in decls:
                kind, init = d.group(1), d.group(3)
                static = kind in ("int", "bool", "int?", "bool?") or kind in plain or (kind == "string" and re.match(r'^"[^"]*"\s*;', init))
                classes.append("Static" if static else "confined")
        total.update(classes)
        where[path.split("/")[0] + "/" + path.split("/")[1] if "/" in path else path] += classes.count("confined")
    print(f"{sum(total.values())} constants, {total['confined']} not Static")
    for area, n in sorted(where.items()):
        if n:
            print(f"  {area}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
