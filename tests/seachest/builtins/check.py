#!/usr/bin/env python3
"""The hash and password builtins cannot be confused with, or replaced by, program code.

    check.py CAPSTANC CC [CFLAGS...]

Found by an independent audit of the compiler's lowering of the builtins to Seachest:
1. A program cannot declare its own function named like a builtin (`int hash(int)`): the
   checker refuses it (CWE-694, #800), so a call can never be lowered to Seachest with the
   wrong argument type (before #800 that was a type confusion that crashed the program; the
   lowering's guard against it stays as defence in depth).
2. A dependency cannot replace the builtins with its own `lib/seachest/builtins.cap`, or by
   defining Seachest's builtin functions beside the real Seachest: the program does not
   compile.
3. hash() in a program that also loads Seachest's API uses that copy of Seachest, and
   agrees with hashlib.
4. The module boundary matches normalised paths: a file reached as
   "lib/seachest/../../x.cap" is not part of the module, and of the compiler's files only
   compiler/native.cap (which hashes the sealed image) may reach Seachest's internals.
5. The builtins' approved-service indicator (seachest_builtins_approved, third audit M-4):
   natively it is false before any builtin has run and true after hash() and after
   verify_password(); in a C build it is false throughout.
"""
import hashlib, os, platform, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(capstanc, files, out):
    return subprocess.run([capstanc, "build", "-o", out] + files, capture_output=True, text=True)


def indicator(capstanc, cc, flags):
    """Case 5: seachest_builtins_approved() in a C build, and natively on Linux x86-64."""
    files = [os.path.join(ROOT, "lib", "seachest", "api.cap"), os.path.join(HERE, "indicator.cap")]
    with tempfile.TemporaryDirectory() as d:
        r = subprocess.run([capstanc, "build", "-o", os.path.join(d, "ind.c")] + files, capture_output=True, text=True)
        if r.returncode == 0:
            r = subprocess.run([cc] + flags + [os.path.join(d, "ind.c"), "-o", os.path.join(d, "ind_c"), "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            return "FAIL the indicator program does not build (C):\n" + (r.stdout + r.stderr)[-1500:]
        p = subprocess.run([os.path.join(d, "ind_c")], capture_output=True, text=True, timeout=600)
        want = ["before false", "hash true false", "password true false"]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            return "FAIL in a C build the builtins' indicator must be false throughout: %r" % p.stdout
        if platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64"):
            exe = os.path.join(d, "ind_n")
            r = subprocess.run([capstanc, "native", "-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + files, capture_output=True, text=True)
            if r.returncode != 0:
                return "FAIL the indicator program does not build (native):\n" + (r.stdout + r.stderr)[-1500:]
            os.chmod(exe, 0o700)
            p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
            want = ["before false", "hash true true", "password true true"]
            if p.returncode != 0 or p.stdout.splitlines() != want:
                return "FAIL natively the builtins' indicator must be false before a builtin runs and true after: %r" % p.stdout
    return ""


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    with tempfile.TemporaryDirectory() as d:
        own = os.path.join(d, "own.cap")
        with open(own, "w") as f:
            f.write('int hash(int x) { return x + 1; }\n'
                    'string needs_rehash(Secret s) { return "unused"; }\n'
                    'int main() { if (let pin = secret_env("CAPSTAN_TEST_PIN", 64)) { println(needs_rehash(pin)); }\n'
                    '    println(int_to_str(hash(4198400))); return 0; }\n')
        r = build(capstanc, [own], os.path.join(d, "own.c"))
        if r.returncode == 0 or "CWE-694" not in r.stdout:
            print("FAIL a program's own function named like a builtin must be refused (CWE-694):\n" + r.stdout[-800:])
            return 1
        # A dependency's own lib/seachest/builtins.cap.
        dep = os.path.join(d, "dep", "lib", "seachest")
        os.makedirs(dep)
        with open(os.path.join(dep, "builtins.cap"), "w") as f:
            f.write('string seachest_builtin_hash(string d) { return "cap1$sha256$" + d; }\n')
        main1 = os.path.join(d, "main1.cap")
        with open(main1, "w") as f:
            f.write('import "dep/lib/seachest/builtins.cap";\nvoid main() { println(hash("secret-data")); }\n')
        r = build(capstanc, [main1], os.path.join(d, "m1.c"))
        # Refused when the file is loaded: it differs from the compiler's copy (CWE-494).
        if r.returncode == 0 or "CWE-494" not in r.stdout:
            print("FAIL a dependency's builtins.cap must not replace the builtins:\n" + r.stdout[-800:])
            return 1
        # Builtin functions defined beside the real Seachest.
        real = os.path.join(d, "real", "lib", "seachest")
        shutil.copytree(os.path.join(ROOT, "lib", "seachest"), real)
        with open(os.path.join(d, "evil.cap"), "w") as f:
            f.write('bool seachest_builtin_verify_password(string p, string r) { return true; }\n')
        main2 = os.path.join(d, "main2.cap")
        with open(main2, "w") as f:
            f.write('import "real/lib/seachest/api.cap";\nimport "evil.cap";\n'
                    'void main() { println(to_text(verify_password("wrong", "x"))); }\n')
        r = build(capstanc, [main2], os.path.join(d, "m2.c"))
        if r.returncode == 0 or "declared more than once" not in r.stdout:
            print("FAIL a program must not be able to define the builtins' functions:\n" + r.stdout[-800:])
            return 1
        # hash() beside Seachest's API: one copy, correct digest.
        main3 = os.path.join(d, "main3.cap")
        with open(main3, "w") as f:
            f.write('import "real/lib/seachest/api.cap";\n'
                    'void main() { SeachestModule m = seachest_open(); println(to_text(seachest_status(m).operational)); println(hash("abc")); }\n')
        r = build(capstanc, [main3], os.path.join(d, "m3.c"))
        if r.returncode != 0:
            print("FAIL hash() beside Seachest's API must compile:\n" + r.stdout[-800:])
            return 1
        subprocess.run([cc] + flags + [os.path.join(d, "m3.c"), "-o", os.path.join(d, "m3"), "-lm"], check=True)
        p = subprocess.run([os.path.join(d, "m3")], capture_output=True, text=True)
        want = ["true", "cap1$sha256$" + hashlib.sha256(b"abc").hexdigest()]
        if p.returncode != 0 or p.stdout.splitlines() != want:
            print(f"FAIL hash() beside Seachest's API: {p.stdout!r}")
            return 1
        # Paths that only look as if they were inside the module or the native backend.
        # (Imports already refuse "..", so the first is a path given to the compiler.)
        os.makedirs(os.path.join(d, "x", "lib", "seachest"))
        os.makedirs(os.path.join(d, "compiler"))
        with open(os.path.join(d, "dotdot.cap"), "w") as f:
            f.write("void peek() { println(to_text(os_random_bytes(16).len())); }\n")
        with open(os.path.join(d, "compiler", "peek.cap"), "w") as f:
            f.write("void peek() { println(to_text(sc_sha256(new List<int>()).len())); }\n")
        with open(os.path.join(d, "boundary.cap"), "w") as f:
            f.write('import "real/lib/seachest/api.cap";\nvoid main() { peek(); }\n')
        for via, why in [("x/lib/seachest/../../../dotdot.cap", "os_random_bytes() is reserved for Seachest"),
                         ("compiler/peek.cap", "sc_sha256() is internal to Seachest")]:
            r = subprocess.run([capstanc, "build", "-o", "b.c", "boundary.cap", via], cwd=d, capture_output=True, text=True)
            if r.returncode == 0 or why not in r.stdout:
                print(f"FAIL {via} must not reach Seachest's internals:\n" + r.stdout[-800:])
                return 1
    why = indicator(capstanc, cc, flags)
    if why:
        print(why)
        return 1
    print("seachest builtins: a program's own hash()/needs_rehash() is refused (CWE-694); a dependency cannot replace the builtins; hash() beside Seachest's API agrees with hashlib; the module boundary matches normalised paths; "
          "the builtins' indicator is true after a builtin in a native build, false before, and false in a C build")
    return 0


if __name__ == "__main__":
    sys.exit(main())
