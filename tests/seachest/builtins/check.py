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
7. The builtins' approved-service indicator (seachest_builtins_approved, third audit M-4).
   Natively it is false before any builtin has run and true after hash(); after
   hash_password() and verify_password() it is true only if the ACVP registration covers
   600,000 iterations; it is false (and stays false) after a password shorter than 8 bytes,
   a hash() input over 8,192 bytes, or a process-wide failure. In a C build it is always false.
   A failure can be caused only in a --seachest-tests build, where the indicator is always
   false; there seachest_builtins_approved_for_test() must follow the same path (true after
   hash(), false after the failure). The other cases build as ordinary programs.
   builtins.cap's registration constants must match tools/seachest/acvp/registration.json.
"""
import hashlib, json, os, platform, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(capstanc, files, out):
    return subprocess.run([capstanc, "build", "-o", out] + files, capture_output=True, text=True)


def registered_pbkdf_iterations():
    """The registered PBKDF iteration maximum for a 256-bit key, from the ACVP registration."""
    with open(os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json"), encoding="utf-8") as f:
        reg = json.load(f)
    best = 0
    for alg in reg["algorithms"] if isinstance(reg, dict) else reg:
        if alg.get("algorithm") != "PBKDF":
            continue
        for cap in alg["capabilities"]:
            if "SHA2-256" in cap["hmacAlg"] and any(k["min"] <= 256 <= k["max"] for k in cap["keyLen"]):
                best = max(best, max(r["max"] for r in cap["iterationCount"]))
    return best


def pinned_ranges():
    """The registration ranges builtins.cap marks against, read from its constants."""
    text = open(os.path.join(ROOT, "lib", "seachest", "builtins.cap"), encoding="utf-8").read()
    got = {}
    for name in ("SC_BUILTIN_REG_PASSWORD_MIN", "SC_BUILTIN_REG_PASSWORD_MAX", "SC_BUILTIN_REG_PBKDF2_ITER_MAX", "SC_BUILTIN_REG_SHA256_MAX_BYTES"):
        m = re.search(r"const int " + name + r" = (\d+);", text)
        got[name] = int(m.group(1)) if m else None
    return got


def indicator(capstanc, cc, flags):
    """Case 5: seachest_builtins_approved(), one process per case, in a C build and natively on
    Linux x86-64. builtins.cap's registration constants must match the ACVP registration."""
    with open(os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json"), encoding="utf-8") as f:
        reg = f.read()
    pins = pinned_ranges()
    iters = registered_pbkdf_iterations()
    if pins["SC_BUILTIN_REG_PBKDF2_ITER_MAX"] != iters or '"passwordLen": [{"min": %d, "max": %d' % (pins["SC_BUILTIN_REG_PASSWORD_MIN"] or -1, pins["SC_BUILTIN_REG_PASSWORD_MAX"] or -1) not in reg \
            or '"messageLength": [{"min": 0, "max": %d,' % ((pins["SC_BUILTIN_REG_SHA256_MAX_BYTES"] or -1) * 8) not in reg:
        return "FAIL builtins.cap's registration ranges %r do not match tools/seachest/acvp/registration.json (PBKDF iterations for a 256-bit key: %d)" % (pins, iters)
    # hash_password uses 600,000 iterations: inside the registration only if it allows that many.
    pbkdf_case = "true" if iters >= 600000 else "false"
    native_want = {
        "hash": ["before false", "hashed true", "after true"],
        "pbkdf2": ["before false", "verified true", "after " + pbkdf_case],
        "short": ["before false", "verified true", "after false"],
        "long": ["before false", "hashed true", "after false"],
    }
    # A process-wide failure can be caused only in a --seachest-tests build, which is never the
    # validated module: there the reported indicator is always false, and
    # seachest_builtins_approved_for_test() gives what a validated build would report.
    failed_want = ["before false false", "hashed true", "mid false true", "handle false", "after false false"]
    api = os.path.join(ROOT, "lib", "seachest", "api.cap")
    native = platform.system() == "Linux" and platform.machine() in ("x86_64", "AMD64")
    with tempfile.TemporaryDirectory() as d:
        def make(prog, tests, name):
            files = [api, os.path.join(HERE, prog)]
            t = ["--seachest-tests"] if tests else []
            out = [("C", os.path.join(d, name + "_c"))]
            r = subprocess.run([capstanc, "build"] + t + ["-o", os.path.join(d, name + ".c")] + files, capture_output=True, text=True)
            if r.returncode == 0:
                r = subprocess.run([cc] + flags + [os.path.join(d, name + ".c"), "-o", out[0][1], "-lm"], capture_output=True, text=True)
            if r.returncode != 0:
                return "FAIL %s does not build (C):\n%s" % (prog, (r.stdout + r.stderr)[-1500:])
            if native:
                exe = os.path.join(d, name + "_n")
                r = subprocess.run([capstanc, "native"] + t + ["-o", exe, "--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + files, capture_output=True, text=True)
                if r.returncode != 0:
                    return "FAIL %s does not build (native):\n%s" % (prog, (r.stdout + r.stderr)[-1500:])
                out.append(("native", exe))
            for _kind, exe in out:
                os.chmod(exe, 0o700)
            return out
        plain = make("indicator.cap", False, "ind")
        if isinstance(plain, str):
            return plain
        failing = make("indicator_failed.cap", True, "fail")
        if isinstance(failing, str):
            return failing
        for kind, exe in plain:
            for case, want in native_want.items():
                if kind == "C":
                    want = [w.replace("after true", "after false") for w in want]
                p = subprocess.run([exe, case], capture_output=True, text=True, timeout=600)
                if p.returncode != 0 or p.stdout.splitlines() != want:
                    return "FAIL %s build, case %s: the builtins' indicator printed %r, want %r" % (kind, case, p.stdout.splitlines(), want)
        for kind, exe in failing:
            want = failed_want if kind == "native" else [w.replace("mid false true", "mid false false") for w in failed_want]
            p = subprocess.run([exe], capture_output=True, text=True, timeout=600)
            if p.returncode != 0 or p.stdout.splitlines() != want:
                return "FAIL %s test build, case failed: the builtins' indicator (reported, validated build) printed %r, want %r" % (kind, p.stdout.splitlines(), want)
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
            f.write("export void peek() { println(to_text(os_random_bytes(16).len())); }\n")
        with open(os.path.join(d, "compiler", "peek.cap"), "w") as f:
            f.write("export void peek() { println(to_text(sc_sha256(new List<Tainted int>()).len())); }\n")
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
        # A file's location grants nothing (third audit, L-4): a directory named
        # tests/seachest/ or a file named compiler/native.cap does not reach the internals,
        # without --seachest-tests or with it. The flag grants them only to the texts the
        # compiler's build pins (compiler/checker.cap, seachest_internals_granted), and these
        # are not among them.
        for rel in ("elsewhere/tests/seachest/peek.cap", "elsewhere/compiler/native.cap"):
            path = os.path.join(d, rel)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write('import "../../real/lib/seachest/api.cap";\nvoid main() { println(to_text(sc_sha256(new List<Tainted int>()).len())); }\n'.replace('import "../../real/lib/seachest/api.cap";\n', ''))
            api_path = os.path.join(real, "api.cap")
            r = build(capstanc, [api_path, path], os.path.join(d, "t.c"))
            if r.returncode == 0 or "sc_sha256() is internal to Seachest" not in r.stdout:
                print("FAIL %s must not reach Seachest's internals without --seachest-tests:\n%s" % (rel, r.stdout[-800:]))
                return 1
            r = subprocess.run([capstanc, "build", "--seachest-tests", "-o", os.path.join(d, "t.c"), api_path, path], capture_output=True, text=True)
            if r.returncode == 0 or "sc_sha256() is internal to Seachest" not in r.stdout:
                print("FAIL %s must not reach Seachest's internals with --seachest-tests either (its text is not pinned):\n%s" % (rel, r.stdout[-800:]))
                return 1
    why = indicator(capstanc, cc, flags)
    if why:
        print(why)
        return 1
    print("seachest builtins: a program's own hash()/needs_rehash() is refused (CWE-694); a dependency cannot replace the builtins; hash() beside Seachest's API agrees with hashlib; the module boundary matches normalised paths; "
          "every Seachest file is pinned (a changed API, algorithm or self-test file, or an extra file, is refused however its path is spelt); a file's location grants no access to the internals, with --seachest-tests or without it; "
          "the builtins' indicator follows the integrity test, the registration and the error state, and is false in a --seachest-tests build (5 cases, C and native)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
