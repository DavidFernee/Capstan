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
        v = os.path.join(d, "vendor", "lib", "seachest")
        os.makedirs(v)
        with open(os.path.join(v, "api.cap"), "w") as f:
            f.write("int seachest_unrelated() { return 0; }\n")
        with open(os.path.join(v, "builtins.cap"), "w") as f:
            f.write(open(os.path.join(SEACHEST, "builtins.cap")).read().replace("{", "{ if (true) { }", 1))
        ok &= refused(capstanc, d, "the reviewer's attack (any api.cap and a substituted builtins.cap)")
    with tempfile.TemporaryDirectory() as d:
        vendor(d)
        ok &= runs_and_rejects(capstanc, cc, flags, d, "app.cap", APP, "an unmodified vendored Seachest")
    with tempfile.TemporaryDirectory() as d:
        ok &= runs_and_rejects(capstanc, cc, flags, d, "plain.cap", PLAIN, "a program that loads no Seachest")
    if not ok:
        return 1
    print("5 cases: a forged or substituted Seachest beside a vendored api.cap is refused (CWE-494); "
          "an unmodified copy and the built-in copy both reject a wrong password")
    return 0


if __name__ == "__main__":
    sys.exit(main())
