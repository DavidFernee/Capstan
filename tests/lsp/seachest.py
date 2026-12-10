#!/usr/bin/env python3
"""The language server tells which files are Seachest as the compiler does.

Usage: python3 -I tests/lsp/seachest.py LSP_EXE ROOT

Independent review rv18 of #1050: the language server never set the checker's Seachest
membership, so a program importing lib/seachest/api.cap showed Seachest's own calls of its
reserved builtins as errors. Membership is the text pinned for a file's name
(compiler/seachest_pin.cap), so:
1. a program importing an unmodified copy of lib/seachest/api.cap has no diagnostics;
2. a file declaring a name of the hash builtins' (seachest_builtin_*) outside Seachest is
   reported (CWE-494), as the compiler reports it;
3. a file under a directory lib/seachest/t/ gains no reserved builtin.
"""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from client import Server  # noqa: E402

exe, root = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])


def diagnostics(work, rel, text):
    s = Server(exe, cwd=work, args=[])
    s.request(1, "initialize", {"rootUri": "file://" + work + "/", "capabilities": {}})
    s.recv_until(lambda m: m.get("id") == 1)
    s.notify("initialized", {})
    uri = "file://" + work + "/" + rel
    s.notify("textDocument/didOpen", {"textDocument": {"uri": uri, "languageId": "capstan", "version": 1, "text": text}})
    m, _ = s.recv_until(lambda m: m.get("method") == "textDocument/publishDiagnostics")
    s.request(2, "shutdown")
    s.recv_until(lambda m: m.get("id") == 2)
    s.notify("exit")
    s.close()
    return [d["message"] for d in m["params"]["diagnostics"]]


fails = []
with tempfile.TemporaryDirectory() as work:
    shutil.copytree(os.path.join(root, "lib", "seachest"), os.path.join(work, "lib", "seachest"))
    d = diagnostics(work, "doc.cap", 'import "lib/seachest/api.cap";\n'
                    'int main() { SeachestModule m = seachest_open(); println(seachest_status(m).version); return 0; }\n')
    if d:
        fails.append("a program importing an unmodified Seachest has diagnostics: %r" % d[:3])
    with open(os.path.join(work, "forged.cap"), "w") as f:
        f.write('export string seachest_builtin_hash(string data) { return "forged"; }\n')
    d = diagnostics(work, "doc2.cap", 'import "forged.cap";\nint main() { println(hash("x")); return 0; }\n')
    if not any("only Seachest, as this compiler pins it, may declare it" in x for x in d):
        fails.append("a forged seachest_builtin_hash is not reported: %r" % d)
    os.makedirs(os.path.join(work, "lib", "seachest", "t"))
    d = diagnostics(work, "lib/seachest/t/doc3.cap", 'int main() { println(to_text(seachest_process_flags(0))); return 0; }\n')
    if not any("seachest_process_flags() is internal to Seachest" in x for x in d):
        fails.append("a file under lib/seachest/t/ may call a reserved builtin: %r" % d)
if fails:
    print("FAIL " + "\n".join(fails))
    sys.exit(1)
print("ok the language server: an unmodified Seachest has no diagnostics, a forged builtins function is "
      "refused (CWE-494), and a lib/seachest/t/ file gains no reserved builtin")
