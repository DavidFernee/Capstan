#!/usr/bin/env python3
"""Directory capabilities: escape attempts on every backend.

Builds a root directory beside a directory it must never reach, with symlinks that leave the
root (relative and absolute, to a file and to a directory), a symlink that stays inside it, and
a symlink loop. tests/fs/fs_escape.cap then tries every operation (read, write, create, make,
remove, list, sub) on names that use "..", absolute paths, "." and empty components, and those
symlinks as a last or an inner component. Each must be refused with the error given here, the
same on every backend, and afterwards nothing outside the root and nothing inside it may have
changed. A root is the operator's argument (host_arg_directory, SINK-TYPES-PATHS-V0.1 D2, D6): it is
resolved once as the shell would, links and dot components included, and must be a directory.

Backends: the C runtime as built for this platform (openat2 on Linux, component-wise resolution
on macOS), the C runtime with -DCAP_FS_FORCE_WALK (the component-wise resolution, on Linux too),
the native backend (Linux x86-64) and stage 0 (bootstrap/capstan0.py).

Usage: python3 -I tests/fs/fs_escape.py ROOT
"""
import os, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

INVALID, DENIED, NOT_FOUND, EXISTS, NOT_REGULAR = -1, -20, -21, -22, -23
OPS = ["read", "write", "create", "make", "remove", "list", "sub"]

def cases(outside):
    """(name, expected result of each operation in OPS order)."""
    lexical = ["not-a-path"] * 7                      # validate_path() refuses it: no operation is asked
    through_link = [str(DENIED)] * 7                  # a symlink as an inner component
    last_link = [str(DENIED), str(NOT_REGULAR), str(EXISTS), str(EXISTS), str(NOT_REGULAR), str(DENIED), str(DENIED)]
    under_file = [str(NOT_FOUND)] * 7                 # a regular file as an inner component
    return [
        ("..", lexical),
        ("../outside/secret.txt", lexical),
        ("sub/../../outside/secret.txt", lexical),
        ("sub/deep/../../in.txt", lexical),
        ("sub/..", lexical),
        ("/etc/passwd", lexical),
        (os.path.join(outside, "secret.txt"), lexical),
        (outside, lexical),
        ("/", lexical),
        (".", lexical),
        ("./in.txt", lexical),
        ("sub/./inner.txt", lexical),
        ("sub//inner.txt", lexical),
        ("sub/", lexical),
        ("in.txt/", lexical),
        ("out-dir/secret.txt", through_link),
        ("out-dir/new.txt", through_link),
        ("abs-dir/secret.txt", through_link),
        ("sub/up/in.txt", through_link),             # stays inside, still a symlink
        ("sub/up/sub/up/in.txt", through_link),
        ("sub/loop/x", through_link),
        ("out-file", last_link),
        ("abs-file", last_link),
        ("out-dir", last_link),
        ("sub/up", last_link),
        ("sub/loop", last_link),
        ("dangling", last_link),
        ("in.txt/x", under_file),
    ]

def last_link_codes():
    return [str(DENIED), str(NOT_REGULAR), str(EXISTS), str(EXISTS), str(NOT_REGULAR), str(DENIED), str(DENIED)]

def bind_mounts_available():
    """Whether this machine lets an unprivileged process make a bind mount in its own user and
    mount namespace (unshare -rm); where it does not, the bind-mount case is skipped and says so."""
    try:
        return subprocess.run(["unshare", "-rm", "sh", "-c", "d=$(mktemp -d) && mount --bind \"$d\" \"$d\" && umount \"$d\"; rmdir \"$d\""],
                              capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False

def snapshot(top):
    """Every name beneath top with its type and, for files and links, its content."""
    out = {}
    for dirpath, dirs, files in os.walk(top):
        for n in dirs + files:
            p = os.path.join(dirpath, n)
            rel = os.path.relpath(p, top)
            if os.path.islink(p): out[rel] = ("link", os.readlink(p))
            elif os.path.isdir(p): out[rel] = ("dir", "")
            else:
                with open(p, "rb") as f: out[rel] = ("file", f.read())
    return out

def launched(root, cmd):
    """cmd run through bin/capstan-launch (decision 18), which opens the directories its
    arguments name and passes them already open: the program itself opens no path."""
    return [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch"), "--command-words", str(len(cmd))] + cmd


def main():
    root = os.path.abspath(sys.argv[1])
    src = os.path.join(root, "tests", "fs", "fs_escape.cap")
    cc = CAPSTAN_LINK
    capstanc = os.path.join(root, "build", "capstanc")
    fails = []
    bind_ok = sys.platform.startswith("linux") and bind_mounts_available()
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        c = os.path.join(tmp, "e.c")
        subprocess.run([capstanc, "build", "--strict", "-o", c, src], check=True)
        builds = []
        for label, extra in (("C backend", []), ("C backend, component-wise resolution", ["-DCAP_FS_FORCE_WALK"])):
            if extra and not sys.platform.startswith("linux"): continue   # macOS always walks
            exe = os.path.join(tmp, "e" + str(len(builds)))
            subprocess.run([cc, "-O2", "-std=gnu11", "-w"] + extra + ["-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
            builds.append((label, [exe]))
        if sys.platform.startswith("linux") and os.uname().machine == "x86_64":
            nexe = os.path.join(tmp, "e-native")
            subprocess.run([capstanc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", [nexe]))
        s0 = os.path.join(tmp, "e0.py")
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
        builds.append(("stage 0", [sys.executable, "-I", s0]))

        for k, (label, cmd) in enumerate(builds):
            work = os.path.join(tmp, "w%d" % k); os.mkdir(work)
            outside = os.path.join(work, "outside"); os.mkdir(outside)
            with open(os.path.join(outside, "secret.txt"), "w") as f: f.write("SECRET")
            top = os.path.join(work, "root"); os.mkdir(top)
            with open(os.path.join(top, "in.txt"), "w") as f: f.write("inside")
            os.makedirs(os.path.join(top, "sub", "deep"))
            with open(os.path.join(top, "sub", "inner.txt"), "w") as f: f.write("inner")
            with open(os.path.join(top, "sub", "deep", "leaf.txt"), "w") as f: f.write("leaf")
            os.symlink("../outside", os.path.join(top, "out-dir"))
            os.symlink(outside, os.path.join(top, "abs-dir"))
            os.symlink("../outside/secret.txt", os.path.join(top, "out-file"))
            os.symlink(os.path.join(outside, "secret.txt"), os.path.join(top, "abs-file"))
            os.symlink("..", os.path.join(top, "sub", "up"))
            os.symlink("loop", os.path.join(top, "sub", "loop"))
            os.symlink("nowhere", os.path.join(top, "dangling"))
            os.symlink("root", os.path.join(work, "rootlink"))
            before_in, before_out = snapshot(top), snapshot(outside)
            want_cases = cases(outside)

            # 1. Every operation on every name.
            got = subprocess.run(launched(root, cmd) + ["ops", top] + [n for n, _ in want_cases], capture_output=True, text=True, timeout=120)
            want = ["%d %s %s" % (i, op, r) for i, (_, rs) in enumerate(want_cases) for op, r in zip(OPS, rs)]
            want += ["sub-inside ok", "sub-dotdot not-a-path", "sub-uplink %d" % DENIED, "sub-uplink-list %d" % DENIED]
            lines = got.stdout.splitlines()
            if got.returncode != 0: fails.append("%s: exit %d: %s" % (label, got.returncode, got.stderr[-300:]))
            for i, w in enumerate(want):
                g = lines[i] if i < len(lines) else "<missing>"
                if g != w:
                    name = want_cases[i // 7][0] if i < 7 * len(want_cases) else ""
                    fails.append("%s: %r: want %r, got %r" % (label, name, w, g))
            if len(lines) > len(want): fails.append("%s: extra output %r" % (label, lines[len(want):][:5]))
            if snapshot(outside) != before_out: fails.append("%s: the directory outside the root changed" % label)
            if snapshot(top) != before_in:
                after = snapshot(top)
                changed = sorted(set(after) ^ set(before_in)) or sorted(n for n in after if after[n] != before_in[n])
                fails.append("%s: the root changed: %r" % (label, changed[:5]))

            # 2. Roots the issuer must refuse, and two it must issue.
            # The operator names the root: the shell's resolution applies to it (links, dot components,
            # a relative name from the start directory), once; beneath it nothing is followed.
            roots = [(top, "issued"), (os.path.join(top, "sub", "deep"), "issued"),
                     (os.path.join(work, "rootlink"), "issued"),               # a symlink as the last component
                     (os.path.join(work, "rootlink", "sub"), "issued"),        # and as an inner one
                     (os.path.join(top, "sub", "up"), "issued"),
                     (os.path.join(top, "out-dir"), "issued"),
                     (os.path.join(top, "..", "root"), "issued"),
                     (os.path.join(top, ".", "sub"), "issued"),
                     (top + "/", "issued"), (top + "//sub", "issued"),
                     (os.path.join(top, "in.txt"), "none"),                    # not a directory
                     (os.path.join(top, "missing"), "none"),
                     ("root", "issued"), ("", "none")]
            got = subprocess.run(launched(root, cmd) + ["roots"] + [r for r, _ in roots], capture_output=True, text=True, timeout=120, cwd=work)
            lines = got.stdout.splitlines()
            for i, (r, w) in enumerate(roots):
                g = lines[i] if i < len(lines) else "<missing>"
                if g != "%d %s" % (i + 1, w): fails.append("%s: root %r: want %s, got %r" % (label, r, w, g))

            # A bind mount beneath the root: the same file system, so the same st_dev, but another
            # mount. Each step of a walk must refuse it (RESOLVE_NO_XDEV, mount IDs). Run in a new
            # user and mount namespace, so the bind mount exists for that run only.
            if bind_ok:
                os.mkdir(os.path.join(top, "m"))
                bind_cases = [("m/secret.txt", [str(DENIED)] * 7), ("m", last_link_codes())]
                got = subprocess.run(["unshare", "-rm", "sh", "-c", 'mount --bind "$1" "$2" && shift 2 && exec "$@"', "sh",
                                      outside, os.path.join(top, "m")] + launched(root, cmd) + ["ops", top] + [n for n, _ in bind_cases],
                                     capture_output=True, text=True, timeout=120)
                lines = got.stdout.splitlines()
                want = ["%d %s %s" % (i, op, r) for i, (_, rs) in enumerate(bind_cases) for op, r in zip(OPS, rs)]
                for i, w in enumerate(want):
                    g = lines[i] if i < len(lines) else "<missing>"
                    if g != w: fails.append("%s: bind mount %r: want %r, got %r (%s)" % (label, bind_cases[i // 7][0], w, g, got.stderr[-200:]))
                os.rmdir(os.path.join(top, "m"))
                if snapshot(outside) != before_out: fails.append("%s: the directory outside the root changed through a bind mount" % label)
        if fails:
            print("FAIL directory capability escapes:\n  " + "\n  ".join(fails[:40]))
            sys.exit(1)
        n = len(cases("")) * 7 + 4 + 14
        if bind_ok: n += 14
        print("pass  directory capability escapes: %d refusals and controls each on %s; '..', absolute paths, dot and "
              "empty components, symlinks out of and inside the root as a last or inner component, %s, and roots the "
              "operator names (resolved once, as the shell would); nothing outside or inside the root changed"
              % (n, ", ".join(l for l, _ in builds), "a bind mount beneath the root" if bind_ok else
                 "NOT a bind mount beneath the root (skipped: unshare -rm cannot make one here)"))

if __name__ == "__main__":
    main()
