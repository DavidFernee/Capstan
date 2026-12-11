#!/usr/bin/env python3
"""The examples in docs/seachest/GUIDE.md compile under --strict and do what it says.

    check.py CAPSTANC CC [CFLAGS...]

Extracts every ```capstan block, calls each example from the first block's main, builds
the program with --strict, runs it, and checks the output: the services succeed, and the
approved-service indicator is false in the C build, as the guide says.
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
GUIDE = os.path.join(ROOT, "docs", "seachest", "GUIDE.md")
CALLS = ["encrypt_example(m);", "sign_example(m);", "kem_example(m);", "kem_seal_example(m);", "wrap_example(m);", "mac_example(m);", "if (let pw = secret_env(\"APP_PASSWORD\", 256)) { password_example(pw); }"]
WANT = ["32 bytes, approved false", "round trip: 14 bytes", "valid: true", "agreed 32 bytes; sender has 32", "opened 14 bytes",
        "wrapped key: 48 bytes, unwrapped", "tag valid: true", "stored: 123 characters"]


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    with open(GUIDE) as f:
        blocks = re.findall(r"```capstan\n(.*?)```", f.read(), re.S)
    if len(blocks) < 9:
        print("FAIL expected the guide's 9 capstan blocks, found %d" % len(blocks))
        return 1
    tail = '        case Error(why) { println("Seachest refused: " + why); }\n    }\n}'
    if tail not in blocks[0]:
        print("FAIL the first example's main has changed; update this check")
        return 1
    first = blocks[0].replace(tail, tail[:-1] + "".join("    " + c + "\n" for c in CALLS) + "}")
    # The program imports "lib/seachest/api.cap", which resolves beside the importing file,
    # so the program is written at the repository root for the build and removed after.
    prog = os.path.join(ROOT, "seachest_guide_examples_%d.cap" % os.getpid())
    try:
        with open(prog, "w") as f:
            f.write(first + "\n" + "\n".join(blocks[1:]))
        with tempfile.TemporaryDirectory() as d:
            c = os.path.join(d, "g.c")
            r = subprocess.run([capstanc, "build", "--strict", "-o", c, prog], capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL the guide's examples do not compile:\n" + (r.stdout + r.stderr)[-2000:])
                return 1
            exe = os.path.join(d, "g")
            subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
            p = subprocess.run([exe], capture_output=True, text=True, env={"APP_PASSWORD": "correct-horse"}, timeout=300)
            if p.returncode != 0 or p.stdout.splitlines() != WANT:
                print("FAIL the guide's examples gave (exit %d):\n%s" % (p.returncode, p.stdout))
                return 1
    finally:
        if os.path.exists(prog):
            os.remove(prog)
    print("seachest guide: its %d examples compile under --strict and run as described (C build: approved = false)" % len(blocks))
    return 0


if __name__ == "__main__":
    sys.exit(main())
