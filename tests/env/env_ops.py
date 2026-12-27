#!/usr/bin/env python3
"""Environment capabilities (docs/proposals/ENV-CAPABILITY-V0.1.md): build tests/env/env_ops.cap
with the C backend, the native backend (x86-64 Linux) and stage 0, run each under the same
environment, and check that all of them give the expected output and stop the same way.

The environment holds a variable whose name extends a granted one (CAP_ENV_SETX), which must not
be read in its place, and a value with bytes outside ASCII, which must come back unchanged.

Usage: python3 -I tests/env/env_ops.py ROOT [--native]
"""
import os, platform, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

ENV = {b"CAP_ENV_SETX": b"wrong", b"CAP_ENV_SET": b"h\xc3\xa9llo", b"CAP_ENV_EMPTY": b"",
       b"CAP_ENV_BIG": b"12345", b"CAP_ENV_OTHER": b"other",
       b"CAP_ENV_SECRET": b"X=hunter2", b"PATH": b"/usr/bin:/bin"}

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
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), c, "-o", cexe], check=True)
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
        if first != ["set 6 [h\xc3\xa9llo]", "empty 0 []", "unset none", "exact 5 [12345]", "zero 0 []", "secret true"]:
            print("FAIL C: %r" % first); return 1
        for mode, got in outputs.items():
            if len(set(got.values())) != 1:
                print("FAIL %r: backends disagree: %r" % (mode, got)); return 1
        # The checker refuses a secret_env() name that is not portable; stage 0, which has no
        # checker, shows the runtime refusing it too: getenv("CAP_ENV_SECRET=X") would find the
        # entry CAP_ENV_SECRET=X=hunter2 (E8). The C runtime's half is in tests/unit/test_runtime.c.
        raw = os.path.join(tmp, "raw.cap"); raw0 = os.path.join(tmp, "raw0.py")
        with open(raw, "w") as f:
            f.write('int main() { if (let k = secret_env("CAP_ENV_SECRET=X", 64)) { println("read"); } else { println("none"); } return 0; }\n')
        r = subprocess.run([cc, "check", raw], capture_output=True, text=True)
        if r.returncode == 0 or "portable variable name" not in r.stdout + r.stderr:
            print("FAIL the checker accepted secret_env(\"CAP_ENV_SECRET=X\")"); return 1
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), raw0, raw], check=True)
        r = subprocess.run([sys.executable, "-I", raw0], capture_output=True, env=ENV, timeout=120)
        if r.stdout != b"none\n":
            print("FAIL stage 0 read secret_env(\"CAP_ENV_SECRET=X\"): %r" % r.stdout); return 1
        print("pass  environment capabilities: %s agree (%d cases; absent and empty distinct, bound, grant, close, secret; a non-portable secret_env name refused by the checker and stage 0)"
              % (", ".join(n for n, _ in builds), len(outputs)))
        return 0

sys.exit(main())
