#!/usr/bin/env python3
"""Assumption A2 of docs/architecture/PROTECTED-BY-DEFAULT.md: Capstan has no network listener or
IPC endpoint except through a declared entry point.

Every builtin the checker knows (compiler/checker.cap, builtin_names) is listed, and none may name a
way to accept connections: listen, accept, bind, socket, serve, or a server or endpoint. A builtin
that does must come with an entry-point declaration (R1) and the R2 check, and this test changes with
it. The runtimes are searched for the system calls too.
"""
import os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORDS = re.compile(r"listen|accept|bind|socket|serve|server|endpoint|recvfrom", re.I)

src = open(os.path.join(ROOT, "compiler/checker.cap")).read()
m = re.search(r"List<string> builtin_names\(\) \{(.*?)\n\}", src, re.S)
if not m:
    print("builtin_names() not found in compiler/checker.cap")
    sys.exit(1)
names = re.findall(r'b\.push\("([a-z_0-9]+)"\)', m.group(1))
if len(names) < 50:
    print("found only %d builtins; the pattern no longer matches builtin_names()" % len(names))
    sys.exit(1)
bad = [n for n in names if WORDS.search(n)]
calls = []
for rel in ("runtime/capstan_rt.h", "lib/native/rt.cap"):
    text = open(os.path.join(ROOT, rel)).read()
    for call in ("listen(", "accept(", "accept4(", "bind("):
        if re.search(r"\b" + re.escape(call), text):
            calls.append("%s uses %s" % (rel, call[:-1]))
if bad or calls:
    print("a way to accept connections exists without an entry point: %s" % ", ".join(bad + calls))
    sys.exit(1)
print("no listener API: %d builtins checked, and neither runtime calls listen, accept or bind (assumption A2)" % len(names))
