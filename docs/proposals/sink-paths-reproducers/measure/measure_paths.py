#!/usr/bin/env python3
"""Count call sites of every builtin that takes a path as a string, by directory and by the
shape of the path argument (a literal, a literal with a parent or absolute segment, computed)."""
import re, os, glob, collections, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("TREE", ".")
os.chdir(ROOT)
B0 = ["read_file", "write_file", "write_html_file", "write_log_file", "write_csv_file", "write_c_file", "host_directory", "workspace_open"]
B1 = ["workspace_read_file", "dir_sub", "dir_read", "dir_list", "dir_write", "dir_create", "dir_make", "dir_remove"]
pat = re.compile(r"(?<![A-Za-z0-9_.\"])(" + "|".join(B0 + B1) + r")\(")
def arg(s, i, k):
    depth = 0; start = i; n = 0; q = False; j = i
    while j < len(s):
        c = s[j]
        if q:
            if c == "\\": j += 1
            elif c == '"': q = False
        elif c == '"': q = True
        elif c in "([{": depth += 1
        elif c in ")]}":
            if depth == 0: return s[start:j].strip() if n == k else None
            depth -= 1
        elif c == "," and depth == 0:
            if n == k: return s[start:j].strip()
            n += 1; start = j + 1
        j += 1
    return None
by = collections.Counter(); shape = collections.Counter(); files = collections.defaultdict(set); perb = collections.Counter()
for p in glob.glob("**/*.cap", recursive=True):
    s = open(p, encoding="utf-8", errors="replace").read()
    s2 = re.sub(r"(?m)//.*$", lambda m: " " * len(m.group(0)), s)
    top = p.split("/")[0]
    for m in pat.finditer(s2):
        b = m.group(1); a = arg(s2, m.end(), 0 if b in B0 else 1)
        if a is None: continue
        if re.fullmatch(r'"(?:[^"\\]|\\.)*"', a):
            t = a[1:-1]
            if t.startswith("/"): sh = "literal, absolute"
            elif ".." in t.split("/") or "." in t.split("/"): sh = "literal, with . or .."
            elif t == "": sh = "literal, empty"
            else: sh = "literal, relative"
        else: sh = "computed"
        by[top] += 1; shape[(b in B0 and "ambient" or "beneath a Directory", sh)] += 1; files[top].add(p); perb[b] += 1
print("sites by directory:", dict(by), "total", sum(by.values()))
print("files by directory:", {k: len(v) for k, v in files.items()}, "total", sum(len(v) for v in files.values()))
print("per builtin:", dict(perb))
for k, n in sorted(shape.items()): print(n, k)
