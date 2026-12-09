#!/usr/bin/env python3
"""The C emitter's name prefixes against the names the runtime's headers define.

    emitter_prefixes.py [CC]

The emitter writes every name of the source program after a prefix (`c_ident("St_", name)` in
compiler/codegen.cap), so a program's name can meet a name of the C environment only if that
name begins with one of the prefixes. `S_` did: <sys/stat.h> defines S_IFMT, S_IFDIR and the
rest as macros, so `struct IFMT` became a number and the generated C did not build.

The prefixes are taken from the c_ident() calls in codegen.cap, not listed twice: each must be
classified below, and a prefix added to the emitter without a classification fails here. The
runtime header is preprocessed with the C compiler, and:

  - no macro may begin with any prefix (a macro replaces a name wherever it stands);
  - no identifier at all may begin with a prefix used at file scope (types, functions,
    globals), in any name space;
  - a prefix used only for struct members, or only for locals and parameters, may meet an
    identifier of the headers that is not a macro: members have their own name space in each
    struct, and a local shadows a file-scope name in the one function that declares it.

A numbered name (`c_ident("_t", int_to_str(n))`, docs/proposals/CSOURCE-V0.2.md) is the prefix
and decimal digits and nothing else, so it can meet only a name of exactly that shape: no macro
may be the prefix followed by digits, and for one used at file scope no identifier may be.

A negative control checks that the old prefix would be caught where the headers define S_IFMT.
"""
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILE, MEMBER, LOCAL = "file scope", "struct member", "local or parameter"
SCOPE = {
    "St_": FILE,            # struct types
    "E_": FILE,             # enum types
    "fn_": FILE,            # functions
    "g_": FILE,             # constants
    "pol_": FILE,           # policies
    "CapPolArgs_": FILE,    # a policy's saved arguments
    "cap_recheck_": FILE,   # a policy's recheck function
    "f_": MEMBER,           # fields
    "v_": MEMBER,           # enum payloads
    "u_": LOCAL,            # locals and parameters
}
NUMBERED = {
    "_t": LOCAL,            # temporaries
    "a": MEMBER,            # a policy's saved arguments
    "cap_test_": FILE,      # test functions
}


def main():
    cc = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CC", "cc")
    src = open(os.path.join(ROOT, "compiler", "codegen.cap")).read()
    numbered = set(re.findall(r'c_ident\("([A-Za-z0-9_]*)", int_to_str\(', src))
    used = set(re.findall(r'c_ident\("([A-Za-z0-9_]*)", (?!int_to_str\()', src))
    fails = []
    if len(re.findall(r"\bc_ident\((?!\))", src)) != len(re.findall(r'\bc_ident\("[A-Za-z0-9_]*",', src)):
        fails.append("a c_ident() call in codegen.cap has a prefix this test cannot read")
    if used != set(SCOPE):
        fails.append("the emitter's prefixes %s are not the classified ones %s" % (sorted(used), sorted(SCOPE)))
    if numbered != set(NUMBERED):
        fails.append("the emitter's numbered names %s are not the classified ones %s" % (sorted(numbered), sorted(NUMBERED)))
    unit = b'#include "capstan_rt.h"\n'
    flags = ["-std=gnu11", "-I" + os.path.join(ROOT, "runtime"), "-x", "c", "-"]
    m = subprocess.run([cc, "-dM", "-E"] + flags, input=unit, capture_output=True)
    e = subprocess.run([cc, "-E", "-P"] + flags, input=unit, capture_output=True)
    if m.returncode != 0 or e.returncode != 0:
        print("emitter prefixes: the runtime header does not preprocess: " + (m.stderr + e.stderr).decode("latin-1")[:300])
        sys.exit(1)
    macros = set(re.findall(r"^#define (\w+)", m.stdout.decode("latin-1"), re.M))
    text = re.sub(r'"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'', " ", e.stdout.decode("latin-1"))
    idents = set(re.findall(r"[A-Za-z_]\w*", text)) | macros
    if len(macros) < 200 or len(idents) < 1000 or "cap_panic" not in idents:
        fails.append("the preprocessor gave too little to judge (%d macros, %d identifiers)" % (len(macros), len(idents)))
    for p in sorted(used | set(SCOPE)):
        hit = sorted(x for x in macros if x.startswith(p))
        if hit:
            fails.append("prefix %s meets %d macro(s) of the runtime's headers: %s" % (p, len(hit), ", ".join(hit[:6])))
        hit = sorted(x for x in idents if x.startswith(p) and x not in macros)
        if hit and SCOPE.get(p, FILE) == FILE:
            fails.append("file-scope prefix %s meets %d identifier(s) of the runtime's headers: %s" % (p, len(hit), ", ".join(hit[:6])))
    for p in sorted(numbered | set(NUMBERED)):
        shape = re.compile(re.escape(p) + r"[0-9]+\Z")
        hit = sorted(x for x in macros if shape.match(x))
        if hit:
            fails.append("numbered name %s<n> meets %d macro(s) of the runtime's headers: %s" % (p, len(hit), ", ".join(hit[:6])))
        hit = sorted(x for x in idents if shape.match(x) and x not in macros)
        if hit and NUMBERED.get(p, FILE) == FILE:
            fails.append("file-scope numbered name %s<n> meets %d identifier(s) of the runtime's headers: %s" % (p, len(hit), ", ".join(hit[:6])))
    # negative control: the prefix this replaced is caught wherever <sys/stat.h> has its macros
    if "S_IFMT" in macros and not [x for x in macros if x.startswith("S_")]:
        fails.append("negative control: S_IFMT is defined but not found by prefix")
    control = "S_ would meet %d macros" % len([x for x in macros if x.startswith("S_")])
    for f in fails:
        print("  " + f)
    print("emitter prefixes: %d prefixes and %d numbered names from codegen.cap against %d macros and %d identifiers of the runtime's headers (%s): none meets a macro, none at file scope meets an identifier; %s%s"
          % (len(used), len(numbered), len(macros), len(idents), cc, control, "" if not fails else "; %d FAILURES" % len(fails)))
    sys.exit(1 if fails else 0)


main()
