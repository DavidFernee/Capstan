#!/usr/bin/env python3
"""Environment capabilities (docs/proposals/ENV-CAPABILITY-V0.1.md): build tests/env/env_ops.cap
with the C backend, the native backend (x86-64 Linux) and stage 0, run each under the same
environment, and check that all of them give the expected output and stop the same way.

The environment holds a variable whose name extends a granted one (CAP_ENV_SETX), which must not
be read in its place, and a value with bytes outside ASCII, which must come back unchanged.

Usage: python3 -I tests/env/env_ops.py ROOT [--native]
"""
import os, platform, subprocess, sys, tempfile

ENV = {b"CAP_ENV_SETX": b"wrong", b"CAP_ENV_SET": b"h\xc3\xa9llo", b"CAP_ENV_EMPTY": b"",
       b"CAP_ENV_BIG": b"12345", b"CAP_ENV_OTHER": b"other", b"PATH": b"/usr/bin:/bin"}

def expected():
    return {
        "": (0, None),
        "big": (101, "environment value exceeds explicit byte limit [CWE-789 prevented]"),
        "limit": (101, "env_get() limit outside 0..1 MiB [CWE-789 prevented]"),
        "closed": (101, "env_get() on a closed Environment [CWE-672 prevented]"),
        "other": (101, "env_get() reads a variable this Environment does not grant [CWE-862 prevented]"),
    }

def main():
    root = sys.argv[1]
    src = os.path.join(root, "tests", "env", "env_ops.cap")
    cc = os.path.join(root, "build", "capstanc")
    with tempfile.TemporaryDirectory() as tmp:
        c = os.path.join(tmp, "e.c"); cexe = os.path.join(tmp, "e")
        subprocess.run([cc, "build", "--strict", "-o", c, src], check=True)
        subprocess.run([os.environ.get("CC", "cc"), "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), c, "-o", cexe], check=True)
        builds = [("C", [cexe])]
        if "--native" in sys.argv:
            nexe = os.path.join(tmp, "e-native")
            subprocess.run([cc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native", [nexe]))
        s0 = os.path.join(tmp, "e0.py")
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
        builds.append(("stage 0", [sys.executable, "-I", s0]))
        outputs = {}
        for name, exe in builds:
            for mode, (code, msg) in expected().items():
                r = subprocess.run(exe + ([mode] if mode else []), capture_output=True, env=ENV, timeout=120)
                if r.returncode != code:
                    print("FAIL %s %r: exit %d, expected %d: %r" % (name, mode, r.returncode, code, r.stderr[-300:])); return 1
                if msg and msg.encode() not in r.stderr:
                    print("FAIL %s %r: expected %r in %r" % (name, mode, msg, r.stderr[-300:])); return 1
                outputs.setdefault(mode, {})[name] = r.stdout
        first = outputs[""]["C"].decode("latin-1").splitlines()
        if first != ["set 6 [h\xc3\xa9llo]", "empty 0 []", "unset none", "exact 5 [12345]", "zero 0 []"]:
            print("FAIL C: %r" % first); return 1
        for mode, got in outputs.items():
            if len(set(got.values())) != 1:
                print("FAIL %r: backends disagree: %r" % (mode, got)); return 1
        print("pass  environment capabilities: %s agree (%d cases; absent and empty distinct, bound, grant, close)"
              % (", ".join(n for n, _ in builds), len(outputs)))
        return 0

sys.exit(main())
