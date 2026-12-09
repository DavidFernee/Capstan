#!/usr/bin/env python3
"""Native executables do not depend on where the checkout is (#877).

`capstanc native` records each input's name for run-time check messages. The name is the
path normalised ("." and ".." resolved) with the longest `--path-prefix-map OLD=NEW` applied,
and `capstan native --x64` maps the runtime to lib/native/rt.cap and absolute source paths
relative to the current directory. Checks:

1. The driver gives byte-identical executables from two checkouts at paths of different
   lengths, and for a relative and an absolute spelling of the same source.
2. `capstanc native` gives one executable for "x", "./x", "a/../x" and an absolute path with
   a prefix map.
3. A failing run-time check names the recorded file, never the checkout's absolute path.
4. The longest matching prefix wins, whole segments only, and an empty NEW leaves the rest.
5. Malformed maps and maps outside native mode are refused.

usage: native_path_names.py ROOT [CAPSTANC]

With CAPSTANC, the checks of `capstanc native` (2 to 5) run that compiler instead of
ROOT/build/capstanc; the compiler mutation campaign passes each mutant (tests/mutate_compiler.py).
"""
import hashlib, os, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CAPSTANC = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.join(ROOT, "build", "capstanc")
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
    for rel in ("bin/capstan", "build/capstanc", "lib/native/rt.cap"):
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

    # 2. capstanc: spellings of one path give one executable.
    cimages = []
    for args in (["--rt", "lib/native/rt.cap", "t/ok.cap"],
                 ["--rt", "./lib/native/rt.cap", "./t/ok.cap"],
                 ["--rt", "t/../lib/native/rt.cap", "t/./ok.cap"],
                 ["--rt", os.path.join(a, "lib/native/rt.cap"), "--path-prefix-map", a + "=", os.path.join(a, "t/ok.cap")],
                 ["--rt", os.path.join(a, "lib/native/rt.cap"), "--path-prefix-map", a + "/=", os.path.join(a, "t/ok.cap")]):
        out = os.path.join(tmp, "c%d" % len(cimages))
        r = run([CAPSTANC, "native", "-o", out] + args, a)
        check(r.returncode == 0, "capstanc %s failed: %s" % (args, r.stdout + r.stderr))
        cimages.append(read(out) if r.returncode == 0 else b"")
    check(len(set(cimages)) == 1, "capstanc spellings give different executables")
    check(images.get("a relative") == cimages[0], "the driver and capstanc with relative paths differ")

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
        ("no map keeps the normalised path", rt + [overflow], want % overflow),
        ("empty NEW leaves the rest", rt + ["--path-prefix-map", a + "=", overflow], want % "t/overflow.cap"),
        ("NEW replaces OLD", rt + ["--path-prefix-map", a + "=/src", overflow], want % "/src/t/overflow.cap"),
        ("longest prefix wins", rt + ["--path-prefix-map", a + "=x", "--path-prefix-map", a + "/t=y", overflow], want % "y/overflow.cap"),
        ("longest prefix wins in either order", rt + ["--path-prefix-map", a + "/t=y", "--path-prefix-map", a + "=x", overflow], want % "y/overflow.cap"),
        ("whole segments only", rt + ["--path-prefix-map", a + "/t/over=z", overflow], want % overflow),
        ("an exact file", rt + ["--path-prefix-map", overflow + "=renamed.cap", overflow], want % "renamed.cap"),
        ("relative paths are normalised", rt + ["./t/../t/overflow.cap"], want % "t/overflow.cap"),
        ("a NEW that normalises to nothing gives '.'", rt + ["--path-prefix-map", overflow + "=t/..", overflow], want % "."),
        ("a trailing '/' in NEW is dropped", rt + ["--path-prefix-map", overflow + "=x/", overflow], want % "x"),
        ("of equal OLDs the last wins", rt + ["--path-prefix-map", a + "=first", "--path-prefix-map", a + "/=last", overflow], want % "last/t/overflow.cap"),
    ]
    for label, args, expected in cases:
        got = message(args)
        check(got == expected, "%s: expected %r, got %r" % (label, expected, got))

    # 5. Refusals.
    for label, cmd in (("no '='", ["native", "-o", "x"] + rt + ["--path-prefix-map", a, overflow]),
                       ("empty OLD", ["native", "-o", "x"] + rt + ["--path-prefix-map", "=y", overflow]),
                       ("no argument", ["native", "-o", "x"] + rt + [overflow, "--path-prefix-map"]),
                       ("build mode", ["build", "-o", "x.c", "--path-prefix-map", a + "=", overflow]),
                       ("check mode", ["check", "--path-prefix-map", a + "=", overflow])):
        r = run([CAPSTANC] + cmd, a)
        check(r.returncode == 2 and "--path-prefix-map" in r.stdout, "%s not refused: %d %s" % (label, r.returncode, r.stdout))

if failures:
    print("\n".join(failures))
    sys.exit(1)
print("native executables are location-independent: 2 checkouts and a symlinked one, 5 spellings, %d prefix-map cases, 5 refusals" % len(cases))
