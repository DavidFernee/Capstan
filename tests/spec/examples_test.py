#!/usr/bin/env python3
"""Every example in the specification is a real program, compiled and run here.

spec/examples/NAME.cap is an accepted program. Its standard output must equal NAME.out. A line
`// stops: ID` says that it stops: it must then exit with status 101 and name ID on standard
error ("[ID prevented]"); otherwise it must exit with status 0. `// env: NAME=VALUE` sets the
environment it runs in. It is run twice: compiled by the compiler given (C backend) and
translated by stage 0 (bootstrap/capstan0.py), and the two must agree on output and status,
unless a line `// stage0: differs (reason)` records a known difference (Annex E.2).

spec/examples/reject/NAME.cap is a program the compiler must refuse, with a diagnostic that
contains the text of its `// expect:` line.

spec/examples/deviations/NAME.cap is a program shown in Annex E: one the compiler accepts
although the specification does not allow it. These are only reported, never a failure.

Without a compiler only the bookkeeping is checked: every example is shown by a clause, every
`{{example: ...}}` in a clause names an example, every accepted example has its .out file, and
every test file the specification names exists.

Usage: examples_test.py [--update] [CAPSTANC CC RUNTIME_DIR]
--update writes the .out files from what the programs print (review the result before committing).
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = os.path.join(ROOT, "spec")
EX = os.path.join(SPEC, "examples")


def header(path, key):
    with open(path, encoding="utf-8") as f:
        m = re.search(r"^// %s: (.+)$" % re.escape(key), f.read(), re.M)
    return m.group(1).strip() if m else None


def bookkeeping(errors):
    shown = set()
    for md in sorted(glob.glob(os.path.join(SPEC, "*.md"))):
        text = open(md, encoding="utf-8").read()
        for name in re.findall(r"^\{\{example: ([^}]+)\}\}$", text, re.M):
            shown.add(name.strip())
            if not os.path.isfile(os.path.join(EX, name.strip())):
                errors.append("%s shows the example %s, which does not exist" % (os.path.basename(md), name))
        for path in re.findall(r"`((?:tests|compiler|runtime|bootstrap|docs)/[A-Za-z0-9_./-]+)`", text):
            if not os.path.exists(os.path.join(ROOT, path)):
                errors.append("%s names %s, which does not exist" % (os.path.basename(md), path))
    accepted = sorted(glob.glob(os.path.join(EX, "*.cap")))
    rejected = sorted(glob.glob(os.path.join(EX, "reject", "*.cap")))
    for path in accepted + rejected + sorted(glob.glob(os.path.join(EX, "deviations", "*.cap"))):
        rel = os.path.relpath(path, EX)
        if rel not in shown:
            errors.append("the example %s is shown by no clause" % rel)
    for path in rejected:
        if header(path, "expect") is None:
            errors.append("%s has no // expect: line" % os.path.relpath(path, EX))
    return accepted, rejected


def run(cmd, env=None, timeout=120):
    try:
        r = subprocess.run(cmd, capture_output=True, env=env, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return -1, b"", b"timed out"


def main():
    args = [a for a in sys.argv[1:] if a != "--update"]
    update = "--update" in sys.argv[1:]
    errors = []
    accepted, rejected = bookkeeping(errors)
    if not args:
        if not update:
            for path in accepted:
                if not os.path.isfile(path[:-4] + ".out"):
                    errors.append("%s has no .out file" % os.path.relpath(path, EX))
        for e in errors:
            print("  " + e)
        if not errors:
            print("spec examples: %d accepted and %d rejected examples, each shown by a clause (not run: no compiler given)"
                  % (len(accepted), len(rejected)))
        return 1 if errors else 0
    compiler, cc, runtime = args[0], args[1].split(), args[2]
    stage0 = os.path.join(ROOT, "bootstrap", "capstan0.py")
    differs = 0
    with tempfile.TemporaryDirectory() as tmp:
        for path in accepted:
            name = os.path.relpath(path, EX)
            stops, envs = header(path, "stops"), header(path, "env")
            env = dict(os.environ)
            if envs:
                k, v = envs.split("=", 1)
                env[k] = v
            c_file, exe = os.path.join(tmp, "e.c"), os.path.join(tmp, "e")
            code, out, err = run([compiler, "build", "-o", c_file, path])
            if code != 0:
                errors.append("%s: the compiler refuses it: %s" % (name, (out + err).decode("utf-8", "replace").strip().split("\n")[0]))
                continue
            code, out, err = run(cc + ["-O1", "-w", "-I", runtime, c_file, "-o", exe])
            if code != 0:
                errors.append("%s: the generated C does not compile" % name)
                continue
            code, out, err = run([exe], env=env)
            want_code = 101 if stops else 0
            if code != want_code:
                errors.append("%s: exit status %d, expected %d" % (name, code, want_code))
            if stops and ("[%s prevented]" % stops).encode() not in err:
                errors.append("%s: standard error does not name %s: %s" % (name, stops, err.decode("utf-8", "replace").strip()))
            out_file = path[:-4] + ".out"
            if update:
                with open(out_file, "wb") as f:
                    f.write(out)
            elif not os.path.isfile(out_file):
                errors.append("%s has no .out file" % name)
            elif open(out_file, "rb").read() != out:
                errors.append("%s: output differs from %s" % (name, os.path.basename(out_file)))
            if header(path, "stage0"):
                differs += 1
                continue
            py = os.path.join(tmp, "s0.py")
            c0, _, e0 = run([sys.executable, "-I", stage0, py, path])
            if c0 != 0:
                errors.append("%s: stage 0 does not translate it: %s" % (name, e0.decode("utf-8", "replace").strip().split("\n")[-1]))
                continue
            c0, o0, e0 = run([sys.executable, "-I", py], env=env)
            if c0 != code or o0 != out:
                errors.append("%s: stage 0 disagrees (status %d, not %d, or different output)" % (name, c0, code))
            elif stops and ("[%s prevented]" % stops).encode() not in e0:
                errors.append("%s: stage 0 stops without naming %s: %s" % (name, stops, e0.decode("utf-8", "replace").strip()))
        for path in rejected:
            name = os.path.relpath(path, EX)
            want = header(path, "expect")
            c_file = os.path.join(tmp, "r.c")
            if os.path.exists(c_file):
                os.remove(c_file)
            code, out, err = run([compiler, "build", "-o", c_file, path])
            text = (out + err).decode("utf-8", "replace")
            if code == 0 or os.path.exists(c_file):
                errors.append("%s: the compiler accepts it" % name)
            elif want and want not in text:
                errors.append("%s: the diagnostic does not contain %r: %s" % (name, want, text.strip().split("\n")[0]))
    # Annex E shows programs that the compiler accepts although the specification does not allow
    # them. One that is no longer accepted is good news, not a failure: its entry is out of date.
    deviations = sorted(glob.glob(os.path.join(EX, "deviations", "*.cap")))
    gone = []
    for path in deviations:
        code, out, err = run([compiler, "check", path])
        if code != 0:
            gone.append("%s (Annex %s)" % (os.path.basename(path), header(path, "deviation")))
    for e in errors:
        print("  " + e)
    if errors:
        return 1
    if gone:
        print("  note: no longer accepted by the compiler, so the entry in spec/annex-e-deviations.md can go: " + ", ".join(gone))
    print("spec examples: %d of %d known deviations (Annex E) are still accepted by the compiler" % (len(deviations) - len(gone), len(deviations)))
    print("spec examples: %d programs give the output and status the specification shows (%d also under stage 0); "
          "%d programs are refused with the diagnostic shown"
          % (len(accepted), len(accepted) - differs, len(rejected)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
