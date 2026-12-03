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
   "lib/seachest/../../x.cap" is not part of the module.
5. Every file of Seachest is pinned by the compiler (third audit, M-1): a copy of
   lib/seachest/ with its API, an algorithm file or a self-test file changed, or with an
   extra file, is refused (CWE-494), however the path is spelt.
6. A file's location alone grants no access to the internals (third audit, L-4): files in a
   directory named tests/seachest/ or compiler/ reach them only with --seachest-tests.
"""
import hashlib, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(capstanc, files, out):
    return subprocess.run([capstanc, "build", "-o", out] + files, capture_output=True, text=True)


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
        # Every file of Seachest is pinned (third audit, M-1): a copy of lib/seachest/ with
        # its API, an algorithm file or an extra file changed is refused before it compiles,
        # however the path is spelt, so a modified module can never seal itself and report
        # approved.
        real = os.path.join(d, "real", "lib", "seachest")
        user = os.path.join(d, "user.cap")
        with open(user, "w") as f:
            f.write('void main() { SeachestModule m = seachest_open(); println(seachest_status(m).version); }\n')
        cases = [("api.cap", 'const string SEACHEST_VERSION = "0.3.0";', 'const string SEACHEST_VERSION = "9.9.9";', "api.cap"),
                 ("aes.cap", "// ", "//  ", "aes.cap"),
                 ("selftest.cap", "// ", "//  ", "selftest.cap")]
        for i, (name, old_text, new_text, refused) in enumerate(cases):
            copy = os.path.join(d, "tamper%d" % i, "lib", "seachest")
            shutil.copytree(real, copy)
            path = os.path.join(copy, name)
            with open(path) as f:
                text = f.read()
            if old_text not in text:
                print("FAIL test set-up: %r not in %s" % (old_text, name))
                return 1
            with open(path, "w") as f:
                f.write(text.replace(old_text, new_text, 1))
            for spelling in ("lib/seachest/api.cap", "lib/seachest/./api.cap"):
                api_path = os.path.join(d, "tamper%d" % i, spelling)
                r = build(capstanc, [api_path, user], os.path.join(d, "t.c"))
                if r.returncode == 0 or "error[CWE-494]" not in r.stdout or "lib/seachest/" + refused not in r.stdout:
                    print("FAIL a Seachest copy with %s changed, loaded as %s, must be refused (CWE-494):\n%s" % (name, spelling, r.stdout[-800:]))
                    return 1
        extra = os.path.join(d, "extra", "lib", "seachest")
        shutil.copytree(real, extra)
        with open(os.path.join(extra, "backdoor.cap"), "w") as f:
            f.write("int sc_backdoor() { return 1; }\n")
        r = build(capstanc, [os.path.join(extra, "api.cap"), os.path.join(extra, "backdoor.cap"), user], os.path.join(d, "t.c"))
        if r.returncode == 0 or "error[CWE-494]" not in r.stdout or "backdoor.cap" not in r.stdout:
            print("FAIL an extra file in lib/seachest/ must be refused (CWE-494):\n" + r.stdout[-800:])
            return 1
        # A file's location alone grants nothing (third audit, L-4): a directory named
        # tests/seachest/ or a file named compiler/native.cap reaches the internals only in a
        # build that passes --seachest-tests.
        for rel in ("elsewhere/tests/seachest/peek.cap", "elsewhere/compiler/native.cap"):
            path = os.path.join(d, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write('import "../../real/lib/seachest/api.cap";\nvoid main() { println(to_text(sc_sha256(new List<int>()).len())); }\n'.replace('import "../../real/lib/seachest/api.cap";\n', ''))
            api_path = os.path.join(real, "api.cap")
            r = build(capstanc, [api_path, path], os.path.join(d, "t.c"))
            if r.returncode == 0 or "sc_sha256() is internal to Seachest" not in r.stdout:
                print("FAIL %s must not reach Seachest's internals without --seachest-tests:\n%s" % (rel, r.stdout[-800:]))
                return 1
            r = subprocess.run([capstanc, "build", "--seachest-tests", "-o", os.path.join(d, "t.c"), api_path, path], capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL %s with --seachest-tests should build:\n%s" % (rel, r.stdout[-800:]))
                return 1
    print("seachest builtins: a program's own hash()/needs_rehash() is refused (CWE-694); a dependency cannot replace the builtins; hash() beside Seachest's API agrees with hashlib; the module boundary matches normalised paths; every Seachest file is pinned (a changed API, algorithm or self-test file, or an extra file, is refused however its path is spelt); a file's location alone grants no access to the internals")
    return 0


if __name__ == "__main__":
    sys.exit(main())
