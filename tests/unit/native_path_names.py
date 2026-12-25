#!/usr/bin/env python3
"""Native executables do not depend on where the checkout is (#877).

`capstanc native` records each input's name for run-time check messages: path_text() of the
file's RelPath (SINK-TYPES-PATHS-V0.1 section 5.4). With `--root DIR` a source is a relative
path beneath DIR and is recorded in full; without it, and always for --rt, a file is opened
beside its parent and recorded by its last name. No absolute name can be recorded, because the
compiler never holds one as a path, so `--path-prefix-map` is gone. `capstan native --x64`
passes the current directory as --root, with absolute sources beneath it made relative. Checks:

1. The driver gives byte-identical executables from two checkouts at paths of different
   lengths, for a relative and an absolute spelling of the same source, and from a symlinked
   checkout.
2. `capstanc native --root` gives the driver's executable, from any working directory.
3. A failing run-time check names the recorded file, never the checkout's absolute path.
4. Without --root the last name is recorded; with it, the path beneath it.
5. A source that is not a relative path beneath --root (absolute, "..", "."), a missing or
   unopenable --root, and the removed --path-prefix-map are refused.

usage: native_path_names.py ROOT
"""
import hashlib, os, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAPSTANC = os.path.join(ROOT, "build", "capstanc")
SOURCE = """int f() {
    int a = 9223372036854775000;
    int b = %d;
    int s = a + b;
    if (s < 0) {
        return 1;
    }
    return 2;
}

int main() {
    return f();
}
"""

failures = []


def check(cond, what):
    if not cond:
        failures.append(what)


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def checkout(base):
    """The files `capstan native --x64` needs, laid out as in the repository."""
    # build/capstanc is a wrapper that runs build/capstanc.bin through bin/capstan-launch (decision 18).
    # tools/aslr_dep_check.py: the driver checks every executable it writes (decisions 4 and 5 of
    # 15 December 2026) and keeps none it cannot check.
    for rel in ("bin/capstan", "bin/capstan-launch", "build/capstanc", "build/capstanc.bin", "lib/native/rt.cap",
                "tools/aslr_dep_check.py"):
        os.makedirs(os.path.dirname(os.path.join(base, rel)), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, rel), os.path.join(base, rel))
    os.makedirs(os.path.join(base, "t"))
    for name, b in (("ok.cap", 800), ("overflow.cap", 900)):
        with open(os.path.join(base, "t", name), "w") as f:
            f.write(SOURCE % b)


with tempfile.TemporaryDirectory() as tmp:
    a = os.path.join(tmp, "a")
    b = os.path.join(tmp, "a much longer directory name", "and another level", "Capstan")
    checkout(a)
    checkout(b)

    # 1. The driver, from two checkouts and with two spellings.
    images = {}
    for label, base, src in (("a relative", a, "t/ok.cap"), ("b relative", b, "t/ok.cap"),
                             ("a absolute", a, os.path.join(a, "t/ok.cap")),
                             ("b absolute", b, os.path.join(b, "t/ok.cap"))):
        out = os.path.join(tmp, label.replace(" ", "-"))
        r = run([os.path.join(base, "bin/capstan"), "native", "--x64", src, "-o", out], base)
        check(r.returncode == 0, "driver build failed (%s): %s" % (label, r.stdout + r.stderr))
        if r.returncode == 0:
            images[label] = read(out)
    check(len(images) == 4 and len(set(images.values())) == 1,
          "driver executables differ: %s" % sorted((k, hashlib.sha256(v).hexdigest()[:16]) for k, v in images.items()))
    # From a symlinked checkout, with the source given by its physical path.
    link = os.path.join(tmp, "link")
    os.symlink(a, link)
    out = os.path.join(tmp, "via-link")
    r = subprocess.run([os.path.join(link, "bin/capstan"), "native", "--x64", os.path.join(a, "t/ok.cap"), "-o", out],
                       cwd=link, capture_output=True, text=True, env=dict(os.environ, PWD=link))
    check(r.returncode == 0 and read(out) == images.get("a relative"),
          "driver from a symlinked checkout differs: %s" % (r.stdout + r.stderr))
    for label, image in images.items():
        check(tmp.encode() not in image, "executable (%s) contains the checkout path" % label)

    # 2. capstanc with --root gives the driver's executable, from any working directory.
    cimages = []
    for args, cwd in ((["--rt", "lib/native/rt.cap", "--root", ".", "t/ok.cap"], a),
                      (["--rt", os.path.join(a, "lib/native/rt.cap"), "--root", a, "t/ok.cap"], tmp),
                      (["--rt", os.path.join(a, "lib/native/rt.cap"), "--root", a + "/", "t/ok.cap"], b)):
        out = os.path.join(tmp, "c%d" % len(cimages))
        r = run([CAPSTANC, "native", "-o", out] + args, cwd)
        check(r.returncode == 0, "capstanc %s failed: %s" % (args, r.stdout + r.stderr))
        cimages.append(read(out) if r.returncode == 0 else b"")
    check(len(set(cimages)) == 1, "capstanc --root spellings give different executables")
    check(images.get("a relative") == cimages[0], "the driver and capstanc --root differ")
    for k, image in enumerate(cimages):
        check(tmp.encode() not in image, "capstanc executable %d contains the checkout path" % k)

    # 3 and 4. What a failing check reports.
    def message(args, cwd=a):
        out = os.path.join(tmp, "m")
        r = run([CAPSTANC, "native", "-o", out] + args, cwd)
        if r.returncode != 0:
            return "build failed: " + r.stdout + r.stderr
        os.chmod(out, 0o700)
        p = run([out], cwd)
        return "%d %s" % (p.returncode, (p.stdout + p.stderr).strip())

    overflow = os.path.join(a, "t/overflow.cap")
    rt = ["--rt", os.path.join(a, "lib/native/rt.cap")]
    r = run([os.path.join(a, "bin/capstan"), "native", "--x64", overflow, "-o", os.path.join(tmp, "d")], a)
    p = run([os.path.join(tmp, "d")], a)
    check(p.returncode == 101 and (p.stdout + p.stderr).startswith("t/overflow.cap:4: runtime check failed"),
          "driver build reports %r" % (p.stdout + p.stderr))
    want = "101 %s:4: runtime check failed: integer overflow in + [CWE-190 prevented]"
    cases = [
        ("an absolute path without --root records its last name", rt + [overflow], want % "overflow.cap"),
        ("a relative path without --root records its last name", rt + ["t/overflow.cap"], want % "overflow.cap"),
        ("--root records the path beneath it", rt + ["--root", a, "t/overflow.cap"], want % "t/overflow.cap"),
        ("a deeper --root records less", rt + ["--root", os.path.join(a, "t"), "overflow.cap"], want % "overflow.cap"),
    ]
    for label, args, expected in cases:
        got = message(args)
        check(got == expected, "%s: expected %r, got %r" % (label, expected, got))

    # 5. Refusals: exit 2 and nothing written.
    refusals = (("an absolute source beneath --root", rt + ["--root", a, overflow]),
                ("a '..' segment", rt + ["--root", os.path.join(a, "t"), "../t/overflow.cap"]),
                ("a '.' segment", rt + ["--root", a, "./t/overflow.cap"]),
                ("--root without a directory", rt + ["t/overflow.cap", "--root"]),
                ("an empty --root", rt + ["--root", "", "t/overflow.cap"]),
                ("a missing --root", rt + ["--root", os.path.join(a, "missing"), "t/overflow.cap"]),
                ("a --root that is a file", rt + ["--root", overflow, "overflow.cap"]))
    for label, args in refusals:
        out = os.path.join(tmp, "refused")
        r = run([CAPSTANC, "native", "-o", out] + args, a)
        check(r.returncode == 2 and not os.path.exists(out), "%s not refused: %d %s" % (label, r.returncode, r.stdout))
    out = os.path.join(tmp, "removed")
    r = run([CAPSTANC, "native", "-o", out] + rt + ["--path-prefix-map", a + "=", overflow], a)
    check(r.returncode != 0 and not os.path.exists(out), "--path-prefix-map still accepted: %d %s" % (r.returncode, r.stdout))
    r = run([os.path.join(a, "bin/capstan"), "native", "--x64", os.path.join(tmp, "elsewhere.cap"), "-o", out], a)
    check(r.returncode == 2 and not os.path.exists(out), "driver accepted a source outside the current directory: %d" % r.returncode)

if failures:
    print("\n".join(failures))
    sys.exit(1)
print("native executables are location-independent: 2 checkouts and a symlinked one, 3 --root spellings, %d recorded-name cases, %d refusals" % (len(cases), len(refusals) + 2))
