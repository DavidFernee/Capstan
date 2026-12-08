#!/usr/bin/env python3
"""The language server checks `import std "name";` against --stdlib, as capstanc does.

Usage: python3 -I tests/stdroot/lsp_std.py LSP_EXE ROOT
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lsp"))
from client import Server  # noqa: E402

exe, root = sys.argv[1], sys.argv[2]
lib = os.path.join(root, "tests", "stdroot", "lib")
src = open(os.path.join(root, "tests", "stdroot", "uses_std.cap")).read()
bad = open(os.path.join(root, "tests", "stdroot", "bad_name.cap")).read()


def diagnostics(args, text):
    s = Server(exe, cwd=root, args=args)
    s.request(1, "initialize", {"rootUri": "file://" + root + "/", "capabilities": {}})
    s.recv_until(lambda m: m.get("id") == 1)
    s.notify("initialized", {})
    uri = "file://" + root + "/tests/stdroot/doc.cap"
    s.notify("textDocument/didOpen", {"textDocument": {"uri": uri, "languageId": "capstan", "version": 1, "text": text}})
    m, _ = s.recv_until(lambda m: m.get("method") == "textDocument/publishDiagnostics")
    s.request(2, "shutdown")
    s.recv_until(lambda m: m.get("id") == 2)
    s.notify("exit")
    s.close()
    return [d["message"] for d in m["params"]["diagnostics"]]


fails = []
d = diagnostics(["--stdlib", lib], src)
if d:
    fails.append("with --stdlib, a program importing std modules has diagnostics: %r" % d)
d = diagnostics([], src)
if not any("import std needs the standard library" in x for x in d):
    fails.append("without --stdlib, import std is not reported: %r" % d)
d = diagnostics(["--stdlib", lib], bad)
if not any("standard-library module name" in x for x in d):
    fails.append("a bad module name is not refused: %r" % d)
if fails:
    print("FAIL " + "\n".join(fails))
    sys.exit(1)
print("ok the language server resolves import std through --stdlib, and refuses it without one")
