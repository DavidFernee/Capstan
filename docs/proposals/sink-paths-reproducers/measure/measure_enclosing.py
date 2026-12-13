#!/usr/bin/env python3
"""For each ambient-path call site, the enclosing declaration: main, a test, or another function
(which then needs a Directory parameter)."""
import re, os, glob, collections, sys
os.chdir(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TREE", "."))
pat = re.compile(r"(?<![A-Za-z0-9_.\"])(read_file|write_file|write_html_file|write_log_file|write_csv_file|write_c_file|workspace_open|host_directory)\(")
head = re.compile(r"^(?:export\s+|protected\([^)]*\)\s+)*(?:(test)\s+\"|[A-Za-z_][A-Za-z0-9_<>?, ]*\s+([A-Za-z_][A-Za-z0-9_]*)\s*\()")
c = collections.Counter(); helpers = collections.defaultdict(set)
for p in glob.glob("**/*.cap", recursive=True):
    cur = None
    for line in open(p, encoding="utf-8", errors="replace"):
        m = head.match(line)
        if m and not line.startswith((" ", "\t", "}", "//")): cur = "test" if m.group(1) else m.group(2)
        code = line.split("//")[0]
        for _ in pat.finditer(code):
            top = p.split("/")[0]
            kind = "main" if cur == "main" else "test" if cur == "test" else "helper"
            c[(top, kind)] += 1
            if kind == "helper": helpers[top].add((p, cur))
for k, n in sorted(c.items()): print(n, k)
print({k: len(v) for k, v in helpers.items()}, "helper functions that need a Directory parameter")
