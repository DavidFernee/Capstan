#!/usr/bin/env python3
"""Seachest membership is the module's pinned identity, never the spelling of a path.

    seachest_membership.py ROOT CAPSTANC CC [CFLAGS...]   (C backend and stage 0)
    seachest_membership.py --native ROOT                  (bin/capstan native --x64)

Found by the independent review rv16 of #1041: the compiler decided that a file was part of
Seachest from the path as written (a "lib/seachest/" component) and stage 0 from the real path,
so a project in some X/lib/seachest/t/ directory was Seachest to one and not to the other, and
the compiler refused the same file by absolute path (CWE-494) but accepted it by relative path.
Membership grants Seachest's privileges (its names visible everywhere, the reserved builtins),
so it is now decided by the text pinned for the file's name, the same in the compiler, the
native backend and stage 0.

1. A project under X/lib/seachest/t/, compiled by a relative and by an absolute path: the same
   outcome both ways, and the C build and stage 0 print the same thing.
2. There, a closure parameter of a function type named like another file's private function:
   accepted by the compiler and run by stage 0 (the private function is not visible, so the
   name is free), both ways.
3. There, a call of a builtin reserved for Seachest (seachest_process_flags) is refused both
   ways: the directory grants nothing.
4. The pinning refusal: a modified api.cap in a lib/seachest/ directory is refused (CWE-494)
   by relative and absolute path; a genuine copy of Seachest in a directory not called
   lib/seachest/ is Seachest (builds and hashes), and the same copy with sha256.cap modified
   is refused (CWE-494) because Seachest's api.cap would run it.
5. The #791 attack again (independent review rv18 of #1050): a genuine copy of Seachest in
   seachest/ with builtins.cap replaced by functions that accept every password, loaded by the
   program itself (directly, or through a dependency that imports api.cap and builtins.cap), or
   declared in a file elsewhere. Refused (CWE-494) by the compiler (C and native); before, the
   builds printed ACCEPTED. Stage 0 cannot read api.cap, so it is checked on what it can read:
   a declaration of a builtins name outside Seachest, and a modified file in a lib/seachest/
   directory, by relative and absolute path, refused (CWE-494) as the compiler refuses them.
"""
import os, shutil, subprocess, sys, tempfile

A = 'int helper(int x) { return x + 100; }\nexport int base() { return helper(1); }\n'
B = ('import "a.cap";\n'
     'int apply(fn(fn(int) -> int, int) -> int f) { return f(|int x| x * 2, 20); }\n'
     'int main() {\n'
     '    println(to_text(base()));\n'
     '    println(to_text(apply(|fn(int) -> int helper, int n| helper(n))));\n'
     '    return 0;\n'
     '}\n')
FLAGS = 'int main() { println(to_text(seachest_process_flags(0))); return 0; }\n'
FORGED = ('export string seachest_builtin_hash(string data) { return "forged"; }\n'
          'export bool seachest_builtin_hash_verify(string data, string tagged) { return true; }\n'
          'export string seachest_builtin_hash_password(string pw) { return "forged"; }\n'
          'export bool seachest_builtin_verify_password(string pw, string tagged) { return true; }\n'
          'export bool seachest_builtin_needs_rehash(string tagged) { return false; }\n')
ACCEPT = ('int main() { if (verify_password("wrong", hash_password("x"))) { println("ACCEPTED"); } '
          'else { println("rejected"); } return 0; }\n')
# (program file, its text, extra files): direct, dependency-shaped, and elsewhere.
FORGERIES = [("m1.cap", 'import "seachest/api.cap";\nimport "seachest/builtins.cap";\n' + ACCEPT, {}),
             ("m4.cap", 'import "seachest/zz.cap";\n' + ACCEPT,
              {"seachest/zz.cap": 'import "api.cap";\nimport "builtins.cap";\n'}),
             ("m5.cap", 'import "seachest/api.cap";\nimport "evil/builtins.cap";\n' + ACCEPT, {"evil/builtins.cap": FORGED})]


def forgery_dir(root, d):
    w = os.path.join(d, "forge")
    shutil.copytree(os.path.join(root, "lib", "seachest"), os.path.join(w, "seachest"))
    with open(os.path.join(w, "seachest", "builtins.cap"), "w") as f:
        f.write(FORGED)
    for name, text, extra in FORGERIES:
        with open(os.path.join(w, name), "w") as f:
            f.write(text)
        for rel, t in extra.items():
            os.makedirs(os.path.dirname(os.path.join(w, rel)), exist_ok=True)
            with open(os.path.join(w, rel), "w") as f:
                f.write(t)
    return w


HASH = ('import "seachest/api.cap";\n'
        'int main() { println(hash("abc")); return 0; }\n')


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def fail(msg, r=None):
    if r is not None:
        msg += "\n" + (r.stdout + r.stderr)[-800:]
    print("FAIL " + msg)
    sys.exit(1)


def c_output(capstanc, cc, flags, root, cwd, files, out):
    r = run([capstanc, "build", "-o", out + ".c"] + files, cwd)
    if r.returncode != 0:
        return None, r
    run([cc] + flags + ["-I", os.path.join(root, "runtime"), out + ".c", "-o", out, "-lm"], cwd).check_returncode()
    return run([out], cwd).stdout, r


def stage0_output(root, cwd, files, out):
    r = run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), out + ".py"] + files, cwd)
    if r.returncode != 0:
        return None, r
    return run([sys.executable, "-I", out + ".py"], cwd).stdout, r


def project(d):
    t = os.path.join(d, "X", "lib", "seachest", "t")
    os.makedirs(t)
    for name, text in (("a.cap", A), ("b.cap", B), ("flags.cap", FLAGS)):
        with open(os.path.join(t, name), "w") as f:
            f.write(text)
    return t


def c_and_stage0(root, capstanc, cc, flags):
    with tempfile.TemporaryDirectory() as d:
        t = project(d)
        seen = []
        for files in (["b.cap"], [os.path.join(t, "b.cap")]):
            out, r = c_output(capstanc, cc, flags, root, t, files, os.path.join(d, "c%d" % len(seen)))
            if out is None:
                fail("a project under X/lib/seachest/t/ must compile as an ordinary program (%s)" % files[0], r)
            s0, r0 = stage0_output(root, t, files, os.path.join(d, "s%d" % len(seen)))
            if s0 is None:
                fail("stage 0 must translate the project under X/lib/seachest/t/ (%s)" % files[0], r0)
            if out != "101\n40\n" or s0 != out:
                fail("C and stage 0 disagree under X/lib/seachest/t/ (%s): C %r, stage 0 %r" % (files[0], out, s0))
            seen.append(out)
        for files in (["flags.cap"], [os.path.join(t, "flags.cap")]):
            r = run([capstanc, "check"] + files, t)
            if r.returncode == 0 or "seachest_process_flags() is internal to Seachest" not in r.stdout:
                fail("a directory named lib/seachest/ must grant no reserved builtin (%s)" % files[0], r)
        # The pinning refusal, by relative and absolute path.
        vend = os.path.join(d, "v", "lib", "seachest")
        shutil.copytree(os.path.join(root, "lib", "seachest"), vend)
        with open(os.path.join(vend, "api.cap"), "a") as f:
            f.write("\n// modified\n")
        user = os.path.join(d, "v", "user.cap")
        with open(user, "w") as f:
            f.write('import "lib/seachest/api.cap";\nint main() { return 0; }\n')
        for files in (["user.cap"], [user], ["lib/seachest/api.cap"], [os.path.join(vend, "api.cap")]):
            r = run([capstanc, "check"] + files, os.path.join(d, "v"))
            if r.returncode == 0 or "error[CWE-494]" not in r.stdout or "lib/seachest/api.cap is not Seachest" not in r.stdout:
                fail("a modified lib/seachest/api.cap must be refused (CWE-494) (%s)" % files[0], r)
        # A genuine copy in a directory with another name is Seachest; with sha256.cap changed,
        # Seachest's api.cap would run it, so it is refused.
        other = os.path.join(d, "o")
        shutil.copytree(os.path.join(root, "lib", "seachest"), os.path.join(other, "seachest"))
        with open(os.path.join(other, "main.cap"), "w") as f:
            f.write(HASH)
        out, r = c_output(capstanc, cc, flags, root, other, ["main.cap"], os.path.join(d, "o1"))
        if out is None or "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad" not in out:
            fail("a genuine copy of Seachest in other/seachest/ must be Seachest and hash", r)
        with open(os.path.join(other, "seachest", "sha256.cap"), "a") as f:
            f.write("\n// modified\n")
        for files in (["main.cap"], [os.path.join(other, "main.cap")]):
            r = run([capstanc, "check"] + files, other)
            if r.returncode == 0 or "error[CWE-494]" not in r.stdout or "seachest/sha256.cap is run by Seachest's " not in r.stdout:
                fail("a modified sha256.cap that Seachest's api.cap imports must be refused (CWE-494) (%s)" % files[0], r)
        # The #791 attack: a forged builtins.cap the program loads itself.
        w = forgery_dir(root, d)
        for name, _text, _extra in FORGERIES:
            r = run([capstanc, "build", "-o", os.path.join(d, "fg.c"), name], w)
            if r.returncode == 0 or "error[CWE-494]" not in r.stdout:
                fail("a forged builtins.cap loaded by %s must be refused (CWE-494)" % name, r)
        # Stage 0 cannot translate api.cap (it is not the compiler's dialect), so it is checked on
        # what it can read: a declaration of a builtins name outside Seachest, a modified file in
        # a lib/seachest/ directory, and a modified file a file of Seachest imports.
        s0 = os.path.join(d, "s0")
        os.makedirs(os.path.join(s0, "evil"))
        with open(os.path.join(s0, "evil", "builtins.cap"), "w") as f:
            f.write(FORGED)
        with open(os.path.join(s0, "m6.cap"), "w") as f:
            f.write('import "evil/builtins.cap";\nint main() { println("x"); return 0; }\n')
        shutil.copytree(os.path.join(root, "lib", "seachest"), os.path.join(s0, "lib", "seachest"))
        with open(os.path.join(s0, "lib", "seachest", "ct.cap"), "a") as f:
            f.write("\n// modified\n")
        with open(os.path.join(s0, "m7.cap"), "w") as f:
            f.write('import "lib/seachest/ct.cap";\nint main() { println("x"); return 0; }\n')
        for name, why in (("m6.cap", "only Seachest, as this compiler pins it, may declare it"),
                          ("m7.cap", "lib/seachest/ct.cap")):
            for files in ([name], [os.path.join(s0, name)]):
                r0 = run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), os.path.join(d, "fg.py")] + files, s0)
                if r0.returncode == 0 or "CWE-494" not in r0.stdout + r0.stderr or why not in r0.stdout + r0.stderr:
                    fail("stage 0 must refuse %s (CWE-494)" % files[0], r0)
                r = run([capstanc, "check"] + files, s0)
                if r.returncode == 0 or "CWE-494" not in r.stdout or why not in r.stdout:
                    fail("the compiler must refuse %s (CWE-494)" % files[0], r)
    print("Seachest membership: a project under X/lib/seachest/t/ is an ordinary program by relative and absolute "
          "path (C and stage 0 agree, a private-function-named closure parameter is free, no reserved builtin); "
          "a modified lib/seachest/api.cap, a modified file Seachest imports and a forged builtins.cap "
          "(direct, through a dependency, elsewhere; C and stage 0) are refused (CWE-494)")


def native(root):
    cli = os.path.join(root, "bin", "capstan")
    with tempfile.TemporaryDirectory() as d:
        t = project(d)
        for files in (["b.cap"], [os.path.join(t, "b.cap")]):
            exe = os.path.join(d, "n")
            r = run([cli, "native", "--x64", "-o", exe] + files, t)
            if r.returncode != 0:
                fail("a project under X/lib/seachest/t/ must build natively (%s)" % files[0], r)
            out = run([exe], t).stdout
            if out != "101\n40\n":
                fail("native output under X/lib/seachest/t/ (%s): %r" % (files[0], out))
        for files in (["flags.cap"], [os.path.join(t, "flags.cap")]):
            r = run([cli, "native", "--x64", "-o", os.path.join(d, "f")] + files, t)
            if r.returncode == 0 or "seachest_process_flags() is internal to Seachest" not in r.stdout + r.stderr:
                fail("natively, a directory named lib/seachest/ must grant no reserved builtin (%s)" % files[0], r)
        w = forgery_dir(root, d)
        for name, _text, _extra in FORGERIES:
            r = run([cli, "native", "--x64", "-o", os.path.join(d, "fg")] + [name], w)
            if r.returncode == 0 or "CWE-494" not in r.stdout + r.stderr:
                fail("natively, a forged builtins.cap loaded by %s must be refused (CWE-494)" % name, r)
    print("Seachest membership (native): a project under X/lib/seachest/t/ builds and runs the same by relative and "
          "absolute path, and gains no reserved builtin; a forged builtins.cap is refused (CWE-494)")


if __name__ == "__main__":
    if sys.argv[1] == "--native":
        native(os.path.abspath(sys.argv[2]))
    else:
        c_and_stage0(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4:])
