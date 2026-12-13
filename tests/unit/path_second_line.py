#!/usr/bin/env python3
"""The runtimes' second line behind the RelPath type (SINK-TYPES-PATHS-V0.1 section 4.3).

No program can hand a dir_ operation a name that is not a RelPath, so the runtimes' own check of
the components is reached only by calling them directly. Each runtime must still refuse, before
any system call, every name no RelPath can hold: "../x", "/x", "a//b", ".", "", "a/./b", "x/..".

  - stage 0: its runtime functions (bootstrap/capstan0.py PRELUDE), called from Python;
  - the native runtime (Linux x86-64): a program built with a copy of lib/native/rt.cap whose
    issuer and dir_ functions are exported for this test only;
  - the C runtime: tests/unit/test_runtime.c (test_files) makes the same calls.

  python3 -I tests/unit/path_second_line.py ROOT CAPSTANC
"""
import os
import platform
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(sys.argv[1])
CAPSTANC = sys.argv[2]
BAD = ["../x", "/x", "a//b", ".", "", "a/./b", "x/.."]
INVALID = -1
fails = []

with tempfile.TemporaryDirectory() as tmp:
    tmp = os.path.realpath(tmp)
    work = os.path.join(tmp, "root")
    os.mkdir(work)
    with open(os.path.join(tmp, "x"), "w") as f:
        f.write("outside")

    # stage 0
    src = open(os.path.join(ROOT, "bootstrap", "capstan0.py"), encoding="utf-8").read()
    a = src.index("PRELUDE = r'''") + len("PRELUDE = r'''")
    ns = {"__name__": "stage0_runtime"}
    exec(src[a:src.index("\n'''", a)], ns)
    here = os.getcwd()
    os.chdir(work)
    try:
        d = ns["b_host_start_directory"]("read,write,create,list")
    finally:
        os.chdir(here)
    if d is None:
        fails.append("stage 0: no start directory")
    else:
        for r in BAD:
            got = [ns["b_dir_read"](d, r, 10) is None and ns["b_dir_error"](d), ns["b_dir_write"](d, r, "x"),
                   ns["b_dir_create"](d, r, "x"), ns["b_dir_make"](d, r), ns["b_dir_remove"](d, r),
                   ns["b_dir_sub"](d, r, "read") is None and ns["b_dir_error"](d)]
            if got != [INVALID] * 6:
                fails.append("stage 0: %r gives %r" % (r, got))
        ns["b_host_close"](d)

    # native
    native = 0
    if platform.system() == "Linux" and platform.machine() == "x86_64":
        # The native backend keeps the runtime's functions from program code (CWE-284), so the test's
        # main is appended to a copy of the runtime itself; the program file is empty.
        rt = open(os.path.join(ROOT, "lib", "native", "rt.cap"), encoding="utf-8").read()
        rt += """
int main() {
    if (let d = rt_host_start_directory("read,write,create,list")) {
        List<string> bad = new List<string>();
        %s
        for (int i = 0; i < bad.len(); i += 1) {
            string r = bad[i];
            int read = 0;
            if (let _t = rt_dir_read(d, r, 10, 0)) { read = 1; } else { read = rt_dir_error(d); }
            println(int_to_str(read) + " " + int_to_str(rt_dir_write(d, r, "x")) + " " + int_to_str(rt_dir_create(d, r, "x"))
                + " " + int_to_str(rt_dir_make(d, r)) + " " + int_to_str(rt_dir_remove(d, r)));
        }
    }
    return 0;
}
""" % " ".join('bad.push("%s");' % b for b in BAD)
        rt_copy = os.path.join(tmp, "rt.cap")
        open(rt_copy, "w", encoding="utf-8").write(rt)
        prog = os.path.join(tmp, "second.cap")
        open(prog, "w").write("// The test's main is in the runtime copy (tests/unit/path_second_line.py).\n")
        exe = os.path.join(tmp, "second")
        r = subprocess.run([CAPSTANC, "native", "-o", exe, "--rt", rt_copy, prog], capture_output=True, text=True)
        if r.returncode != 0:
            fails.append("native: does not build: " + (r.stdout + r.stderr)[-400:])
        else:
            os.chmod(exe, 0o700)
            out = subprocess.run([exe], cwd=work, capture_output=True, text=True, timeout=60).stdout.splitlines()
            for b, line in zip(BAD, out + ["<missing>"] * len(BAD)):
                if line != " ".join([str(INVALID)] * 5):
                    fails.append("native: %r gives %r" % (b, line))
            native = len(BAD)
    if os.listdir(work) or open(os.path.join(tmp, "x")).read() != "outside":
        fails.append("something was made or changed: %r" % os.listdir(work))

for f in fails[:20]:
    print("  " + f)
if fails:
    sys.exit(1)
print("runtime second line: %d names no RelPath can hold refused before any system call by stage 0%s (the C runtime: tests/unit/test_runtime.c)"
      % (len(BAD), " and the native runtime" if native else ""))
