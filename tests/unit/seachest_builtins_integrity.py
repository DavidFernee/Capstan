#!/usr/bin/env python3
"""The hash and password builtins run exactly the compiler's Seachest.

    seachest_builtins_integrity.py CAPSTANC CC [CFLAGS...]

Found by the independent review of #791: the compiler took lib/seachest/builtins.cap from beside
any api.cap a program loaded, so a dependency that shipped vendor/lib/seachest/api.cap and its
own builtins.cap replaced verify_password() (a wrong password verified, and the "record" held the
password in clear). Now every file of a lib/seachest/ directory that the builtins run must be
byte-identical to the compiler's built-in copy (compiler/seachest_embed.cap), or the program is
refused with CWE-494.

1. A forged builtins.cap beside a vendored api.cap: refused.
2. A forged file the builtins import (sha256.cap): refused.
3. The reviewer's attack, an api.cap of any content and a builtins.cap whose verify accepts
   everything: refused.
4. An unmodified vendored copy: accepted, and a wrong password is still rejected.
5. A program that loads no Seachest: accepted, and a wrong password is rejected.
6. A forged Seachest one directory down (lib/seachest/sub/, as the review of #805 found):
   its builtins.cap is never used. The program is refused (its copy collides with the one
   the builtins run) or, if it builds, rejects a wrong password; it never accepts one.
7. An unmodified copy plus a dependency with that nested layout: likewise never accepted.
8. Two lib/seachest/ directories each with an api.cap: refused (CWE-494).
9. A program's own lib/seachest/jitter.cap reading the nanosecond clock: refused, since
   jitter.cap is part of the built-in copy and this one differs (CWE-494); the clock is
   granted to that file only because its content is verified.
10. An unmodified jitter.cap used as a timer by other code in a lib/seachest/ directory:
   refused, since sc_jitter_new and sc_jitter_sample are private to jitter.cap; only
   the exported entry points (sc_jitter_take and sc_jitter_samples) take their samples back
   to back, after a fresh clock read and a discarded sample.
11. Every file of Seachest in turn, altered by one comment line in an otherwise unmodified
   vendored copy: refused with CWE-494, naming that file. Only 13 of the 27 files are in
   the compiler's built-in copy; the others are held to their text by the pinned SHA-256
   alone (compiler/seachest_pin.cap), which nothing else here exercises one file at a time.
   The same copy unaltered, and with the altered line then removed, is accepted, so the
   refusal is of the alteration and each pin is the digest of the real file.
"""
import os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SEACHEST = os.path.join(ROOT, "lib", "seachest")

APP = ('import "vendor/lib/seachest/api.cap";\n'
       'int main() {\n'
       '    string r = hash_password("correct horse");\n'
       '    if (verify_password("wrong", r)) { println("ACCEPTED"); } else { println("rejected"); }\n'
       '    return 0;\n'
       '}\n')
PLAIN = APP.split("\n", 1)[1]


def vendor(d):
    v = os.path.join(d, "vendor", "lib", "seachest")
    shutil.copytree(SEACHEST, v)
    return v


def compile_c(capstanc, d, name, text):
    with open(os.path.join(d, name), "w") as f:
        f.write(text)
    return subprocess.run([capstanc, "build", "-o", os.path.join(d, "out.c"), name], cwd=d, capture_output=True, text=True)


def refused(capstanc, d, what):
    r = compile_c(capstanc, d, "app.cap", APP)
    if r.returncode == 0 or "CWE-494" not in r.stdout + r.stderr:
        print(f"FAIL {what} must be refused with CWE-494:\n" + (r.stdout + r.stderr)[-600:])
        return False
    return True


def runs_and_rejects(capstanc, cc, flags, d, name, text, what):
    r = compile_c(capstanc, d, name, text)
    if r.returncode != 0:
        print(f"FAIL {what} must compile:\n" + (r.stdout + r.stderr)[-600:])
        return False
    exe = os.path.join(d, "out")
    subprocess.run([cc] + flags + ["-I", os.path.join(ROOT, "runtime"), os.path.join(d, "out.c"), "-o", exe, "-lm"], check=True)
    out = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
    if out != "rejected":
        print(f"FAIL {what}: a wrong password gave {out!r}")
        return False
    return True


def never_accepts(capstanc, cc, flags, d, name, text, what):
    r = compile_c(capstanc, d, name, text)
    if r.returncode != 0:
        return True
    exe = os.path.join(d, "out")
    subprocess.run([cc] + flags + ["-I", os.path.join(ROOT, "runtime"), os.path.join(d, "out.c"), "-o", exe, "-lm"], check=True)
    out = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
    if out != "rejected":
        print(f"FAIL {what}: a wrong password gave {out!r}")
        return False
    return True


def forge(v):
    """A builtins.cap whose verify accepts every password, as the reviewer's attack wrote."""
    shutil.copytree(SEACHEST, v)
    with open(os.path.join(v, "builtins.cap"), "w") as f:
        f.write(accept_all())


def accept_all():
    """Seachest's builtins.cap with verify_password() accepting every password, and its
    imports pointing at nothing it does not ship: a working substitute, not a broken file."""
    text = open(os.path.join(SEACHEST, "builtins.cap")).read()
    head = "bool seachest_builtin_verify_password(string pw, string tagged) {"
    assert head in text
    return text.replace(head, head + "\n    if (pw.len() >= 0) { return true; }", 1)


NESTED = APP.replace('"vendor/lib/seachest/api.cap"', '"vendor/lib/seachest/sub/api.cap"')
BOTH = ('import "real/lib/seachest/api.cap";\n' + NESTED)
TWO = ('import "real/lib/seachest/api.cap";\n' + APP)


def main():
    capstanc, cc, flags = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3:]
    ok = True
    with tempfile.TemporaryDirectory() as d:
        v = vendor(d)
        with open(os.path.join(v, "builtins.cap"), "a") as f:
            f.write("\n// a forged copy\n")
        ok &= refused(capstanc, d, "a forged builtins.cap beside a vendored api.cap")
    with tempfile.TemporaryDirectory() as d:
        v = vendor(d)
        with open(os.path.join(v, "sha256.cap"), "a") as f:
            f.write("\n// a forged copy\n")
        ok &= refused(capstanc, d, "a forged sha256.cap that the builtins import")
    with tempfile.TemporaryDirectory() as d:
        forge(os.path.join(d, "vendor", "lib", "seachest"))
        ok &= refused(capstanc, d, "the reviewer's attack (a full vendored copy with a builtins.cap whose verify accepts everything)")
    with tempfile.TemporaryDirectory() as d:
        vendor(d)
        ok &= runs_and_rejects(capstanc, cc, flags, d, "app.cap", APP, "an unmodified vendored Seachest")
    with tempfile.TemporaryDirectory() as d:
        ok &= runs_and_rejects(capstanc, cc, flags, d, "plain.cap", PLAIN, "a program that loads no Seachest")
    with tempfile.TemporaryDirectory() as d:
        forge(os.path.join(d, "vendor", "lib", "seachest", "sub"))
        ok &= never_accepts(capstanc, cc, flags, d, "nested.cap", NESTED, "a forged Seachest one directory down")
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(SEACHEST, os.path.join(d, "real", "lib", "seachest"))
        forge(os.path.join(d, "vendor", "lib", "seachest", "sub"))
        ok &= never_accepts(capstanc, cc, flags, d, "both.cap", BOTH, "an unmodified copy beside a nested forged one")
    with tempfile.TemporaryDirectory() as d:
        shutil.copytree(SEACHEST, os.path.join(d, "real", "lib", "seachest"))
        vendor(d)
        r = compile_c(capstanc, d, "two.cap", TWO)
        if r.returncode == 0 or "CWE-494" not in r.stdout + r.stderr:
            print("FAIL two lib/seachest/ directories must be refused with CWE-494:\n" + (r.stdout + r.stderr)[-600:])
            ok = False
    with tempfile.TemporaryDirectory() as d:
        leak = os.path.join(d, "x", "lib", "seachest")
        os.makedirs(leak)
        with open(os.path.join(leak, "jitter.cap"), "w") as f:
            f.write("void main() { println(int_to_str(seachest_clock_ns())); }\n")
        r = subprocess.run([capstanc, "check", "x/lib/seachest/jitter.cap"], cwd=d, capture_output=True, text=True)
        if r.returncode == 0 or "CWE-494" not in r.stdout + r.stderr:
            print("FAIL a program's own lib/seachest/jitter.cap must be refused (CWE-494):\n" + (r.stdout + r.stderr)[-600:])
            ok = False
    # Other code must not time itself with an unmodified jitter.cap. Inside lib/seachest/,
    # an added file is no file of Seachest, so the compiler refuses it outright (CWE-494,
    # every Seachest file is pinned); outside, the same code may import jitter.cap but
    # its per-sample functions are private to it (CAP-PRIVATE).
    spy = lambda imp: ('import "%s";\n'
                       'int main() {\n'
                       '    ScJitter j = sc_jitter_new();\n'
                       '    println(int_to_str(sc_jitter_sample(j)));\n'
                       '    return 0;\n'
                       '}\n' % imp)
    with tempfile.TemporaryDirectory() as d:
        v = vendor(d)
        with open(os.path.join(v, "spy.cap"), "w") as f:
            f.write(spy("jitter.cap"))
        r = subprocess.run([capstanc, "check", "vendor/lib/seachest/spy.cap"], cwd=d, capture_output=True, text=True)
        out = r.stdout + r.stderr
        if r.returncode == 0 or "CWE-494" not in out or "lib/seachest/spy.cap" not in out:
            print("FAIL a file added beside an unmodified jitter.cap must be refused as no file of Seachest (CWE-494):\n" + out[-600:])
            ok = False
    with tempfile.TemporaryDirectory() as d:
        vendor(d)
        with open(os.path.join(d, "spy.cap"), "w") as f:
            f.write(spy("vendor/lib/seachest/jitter.cap"))
        r = subprocess.run([capstanc, "check", "spy.cap"], cwd=d, capture_output=True, text=True)
        out = r.stdout + r.stderr
        if r.returncode == 0 or "CAP-PRIVATE" not in out or "sc_jitter_" not in out:
            print("FAIL other code importing an unmodified jitter.cap must not reach its per-sample timer (CAP-PRIVATE):\n" + out[-600:])
            ok = False
    with tempfile.TemporaryDirectory() as d:
        v = vendor(d)
        with open(os.path.join(d, "app.cap"), "w") as f:
            f.write(APP)
        check = lambda: subprocess.run([capstanc, "check", "app.cap"], cwd=d, capture_output=True, text=True)
        names = sorted(n for n in os.listdir(v) if n.endswith(".cap"))
        r = check()
        if len(names) < 27 or r.returncode != 0:
            print(f"FAIL an unmodified vendored Seachest ({len(names)} files) must pass check:\n" + (r.stdout + r.stderr)[-600:])
            ok = False
        for name in names:
            path = os.path.join(v, name)
            with open(path, "rb") as f:
                real = f.read()
            with open(path, "ab") as f:
                f.write(b"\n// one altered line\n")
            r = check()
            out = r.stdout + r.stderr
            refusal = [l for l in out.split("\n") if "CWE-494" in l]
            if r.returncode != 1 or len(refusal) != 1 or f"vendor/lib/seachest/{name}:" not in refusal[0] or f"lib/seachest/{name} is not Seachest" not in refusal[0]:
                print(f"FAIL an altered lib/seachest/{name} must be refused once with CWE-494, naming it:\n" + out[-600:])
                ok = False
            with open(path, "wb") as f:
                f.write(real)
        r = check()
        if r.returncode != 0:
            print("FAIL the vendored Seachest with every alteration removed must pass check:\n" + (r.stdout + r.stderr)[-600:])
            ok = False
    if not ok:
        return 1
    print("12 cases: every file of Seachest altered in turn is refused by name (CWE-494); a forged or substituted Seachest beside a vendored api.cap is refused (CWE-494); "
          "a nested forged copy never makes a wrong password verify; two copies are refused; a forged jitter.cap cannot read the clock; a file added beside an unmodified one is refused, and other code cannot time itself with it; an unmodified copy and the built-in copy both reject a wrong password")
    return 0


if __name__ == "__main__":
    sys.exit(main())
