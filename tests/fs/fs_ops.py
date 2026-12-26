#!/usr/bin/env python3
"""std/fs host operations: build a hostile directory tree, run tests/fs/fs_ops.cap
against it, and check its output and the files left behind.

The tree holds a symlink out of the root, a symlink to a file inside it, a symlink to a
directory, a FIFO with a writer attached that never writes (a read that blocked would hang),
a file with a second hard link, and a subdirectory. Everything the program must refuse it
must refuse without following, blocking or changing anything.

Usage: python3 -I tests/fs/fs_ops.py ROOT [--sanitize | --native | --stage0 | --big | --expect-unsupported] [--walk] [--no-rename2]

--walk builds the C runtime with -DCAP_FS_FORCE_WALK, which selects on Linux the component-wise
resolution that macOS always uses (runtime/capstan_rt.h, cap_fs_walk), so that code is run
against the same hostile tree on every platform.
"""
import os, subprocess, sys, tempfile, threading, time

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

WALK = ["-DCAP_FS_FORCE_WALK"] if "--walk" in sys.argv else []
# --no-rename2: the C runtime as on a file system with no rename that never replaces, so a new
# file is placed by the hard-link fallback of cap_fs_place_new (rv14 L3).
WALK += ["-DCAP_FS_TEST_NO_RENAME2"] if "--no-rename2" in sys.argv else []

# The C runtime under --no-rename2 cannot exchange, so a Directory without create rights is
# refused a replacement (fail closed); stage 0 and the native runtime ignore that switch.
NO_EXCHANGE = "--no-rename2" in sys.argv and "--native" not in sys.argv and "--stage0" not in sys.argv

HE = {"INVALID_ARGUMENT": -1, "INVALID_CAPABILITY": -2, "LIMIT": -8, "UNSUPPORTED": -15, "DENIED": -20,
      "NOT_FOUND": -21, "EXISTS": -22, "NOT_REGULAR": -23}

def launched(root, cmd):
    """cmd run through bin/capstan-launch (decision 18), which opens the directories its
    arguments name and passes them already open: the program itself opens no path."""
    return [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch"), "--command-words", str(len(cmd))] + cmd


def expected():
    e = HE
    return [
        "read-plain ok 5 hello",
        "read-nested ok 5 inner",
        "read-too-big none %d" % e["LIMIT"],
        "read-missing none %d" % e["NOT_FOUND"],
        "read-symlink-out none %d" % e["DENIED"],
        "read-symlink-in none %d" % e["DENIED"],
        "read-through-dirlink none %d" % e["DENIED"],
        "read-dotdot not-a-path",
        "read-absolute not-a-path",
        "read-fifo none %d" % e["NOT_REGULAR"],
        "read-hardlink none %d" % e["NOT_REGULAR"],
        "read-directory none %d" % e["NOT_REGULAR"],
        "write-replace 0",
        "read-replaced ok 8 replaced",
        "write-new 0",
        "write-through-symlink %d" % e["NOT_REGULAR"],
        "write-into-dirlink %d" % e["DENIED"],
        "create-new 0",
        "create-existing %d" % e["EXISTS"],
        "make-dir 0",
        "make-existing %d" % e["EXISTS"],
        "remove-file 0",
        "remove-dir %d" % e["NOT_REGULAR"],
        "remove-missing %d" % e["NOT_FOUND"],
        "list-root ok 10", "  dirlink", "  escape", "  fifo", "  hard.txt", "  link-to-plain",
        "  made.txt", "  newdir", "  plain.txt", "  secondlink", "  sub",
        "list-sub ok 1", "  inner.txt",
        "list-limit none %d" % e["LIMIT"],
        "sub-read ok 5 inner",
        "sub-write-denied %d" % e["DENIED"],
        "sub-list-denied none %d" % e["DENIED"],
        "sub-widen none %d" % e["DENIED"],
        "sub-after-parent-closed none %d" % e["INVALID_CAPABILITY"],
        "read-after-close none %d" % e["INVALID_CAPABILITY"],
        "missing argument root none",
        "readonly-write %d" % e["DENIED"],
        "readonly-create %d" % e["DENIED"],
        "readonly-list none %d" % e["DENIED"],
        "writeonly-replace %d" % (e["UNSUPPORTED"] if NO_EXCHANGE else 0),
        "writeonly-new %d" % e["DENIED"],
        "writeonly-over-dir %d" % e["NOT_REGULAR"],
    ]

def big(root):
    """3,000 names of random bytes (several getdents buffers, and a real sort), listed by both
    backends and compared with Python's own sorted listing; then one past a lower limit."""
    import random
    rnd = random.Random(20261208)
    with tempfile.TemporaryDirectory() as tmp:
        # A root must be named without symlinks, and on macOS the temporary directory is under
        # /var, which is a symlink to /private/var.
        tmp = os.path.realpath(tmp)
        top = os.path.join(tmp, "big"); os.mkdir(top)
        names = set()
        while len(names) < 3000:
            if sys.platform == "darwin":
                # APFS refuses names that are not UTF-8 and treats two spellings of one name as
                # the same file, so draw whole characters and no letter in both cases.
                n = b"".join(rnd.choice([b"a", b"b", b"c", b"X", b"Y", b"Z", b"0", b"1", b"9", b"_", b"-", b".", b"~", b"\xc3\xa9", b" "])
                             for _ in range(rnd.randrange(1, 40)))
            else:
                n = bytes(rnd.choice(b"abcXYZ019_-.~\xc3\xa9 ") for _ in range(rnd.randrange(1, 40)))
            if n not in (b".", b"..") and b"/" not in n: names.add(n)
        for n in names:
            open(os.path.join(top.encode(), n), "wb").close()
        want = [n.hex() for n in sorted(names)]
        src = os.path.join(root, "tests", "fs", "fs_list.cap")
        c = os.path.join(tmp, "l.c"); cexe = os.path.join(tmp, "l"); nexe = os.path.join(tmp, "ln")
        cc = os.path.join(root, "build", "capstanc")
        std = ["--stdlib", os.path.join(root, "lib", "std")]
        subprocess.run([cc, "build", "--strict"] + std + ["-o", c, src], check=True)
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w"] + WALK + ["-I" + os.path.join(root, "runtime"), c, "-o", cexe], check=True)
        builds = [("C, component-wise resolution" if WALK else "C", cexe)]
        if sys.platform.startswith("linux") and os.uname().machine == "x86_64" and not WALK:
            subprocess.run([cc, "native", "--strict"] + std + ["--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native", nexe))
        if not WALK:
            s0 = os.path.join(tmp, "l0.py")
            subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
            builds.append(("stage 0", [sys.executable, "-I", s0]))
        for name, exe in builds:
            exe = exe if isinstance(exe, list) else [exe]
            got = subprocess.run(launched(root, exe) + [top, "5000"], capture_output=True, text=True, timeout=120).stdout.splitlines()
            if got != want:
                print("FAIL %s backend: listing of 3,000 names differs from Python's (%d lines)" % (name, len(got)))
                sys.exit(1)
            over = subprocess.run(launched(root, exe) + [top, "2999"], capture_output=True, text=True, timeout=120).stdout.strip()
            if over != "none -8":
                print("FAIL %s backend: 3,000 names against a limit of 2,999 gave %r" % (name, over[:80]))
                sys.exit(1)
        print("pass  std/fs dir_list: 3,000 random names sorted by bytes exactly as Python sorts them, "
              "and refused one past the limit (%s)" % ", ".join(n if n == "stage 0" else n + " backend" for n, _ in builds))


def main():
    root = os.path.abspath(sys.argv[1])
    if "--big" in sys.argv:
        big(root)
        return
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        outside = os.path.join(tmp, "outside.txt")
        with open(outside, "w") as f: f.write("SECRET")
        top = os.path.join(tmp, "root"); os.mkdir(top)
        with open(os.path.join(top, "plain.txt"), "w") as f: f.write("hello")
        os.mkdir(os.path.join(top, "sub"))
        with open(os.path.join(top, "sub", "inner.txt"), "w") as f: f.write("inner")
        os.symlink(outside, os.path.join(top, "escape"))
        os.symlink("plain.txt", os.path.join(top, "link-to-plain"))
        os.symlink("sub", os.path.join(top, "dirlink"))
        with open(os.path.join(top, "hard.txt"), "w") as f: f.write("two links")
        os.link(os.path.join(top, "hard.txt"), os.path.join(top, "secondlink"))
        fifo = os.path.join(top, "fifo"); os.mkfifo(fifo)
        # A writer that holds the FIFO open and never writes: a blocking read would hang.
        holder = threading.Thread(target=lambda: (time.sleep(0), open(fifo, "w"), time.sleep(30)), daemon=True)
        holder.start()
        c = os.path.join(tmp, "p.c"); exe = os.path.join(tmp, "p")
        subprocess.run([os.path.join(root, "build", "capstanc"), "build", "--strict", "-o", c,
                        os.path.join(root, "tests", "fs", "fs_ops.cap")], check=True)
        subprocess.run([CAPSTAN_LINK, "-O2", "-std=gnu11", "-w"] + WALK + ["-I" + os.path.join(root, "runtime"),
                        c, "-o", exe], check=True)
        env = dict(os.environ)
        if "--stage0" in sys.argv:
            # The Python bootstrap (bootstrap/capstan0.py) makes the same decisions in its prelude.
            s0 = os.path.join(tmp, "p0.py")
            subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0,
                            os.path.join(root, "tests", "fs", "fs_ops.cap")], check=True)
            exe = [sys.executable, "-I", s0]
        elif "--native" in sys.argv:
            exe = exe + "-native"
            subprocess.run([os.path.join(root, "build", "capstanc"), "native", "--strict", "--rt",
                            os.path.join(root, "lib", "native", "rt.cap"), "-o", exe,
                            os.path.join(root, "tests", "fs", "fs_ops.cap")], check=True)
            os.chmod(exe, 0o700)
        elif "--sanitize" in sys.argv:
            san = exe + "-san"
            subprocess.run([CAPSTAN_LINK, "-O1", "-g", "-std=gnu11", "-w", "-fsanitize=undefined",
                            "-fsanitize-trap=undefined", "-fno-sanitize-recover=undefined"] + WALK + ["-I" + os.path.join(root, "runtime"), c, "-o", san], check=True)
            exe = san
            env["CAPSTAN_GC_STRESS"] = "1"
        got = subprocess.run(launched(root, exe if isinstance(exe, list) else [exe]) + [top], capture_output=True, text=True, timeout=120, env=env)
        lines = got.stdout.splitlines()
        if "--expect-unsupported" in sys.argv:
            # No confinement is implemented for this platform: the issuer must refuse, nothing else.
            if got.stdout.strip() != "no directory" or got.returncode != 1:
                print("FAIL host_arg_directory() should give none here: %r" % got.stdout[:300])
                sys.exit(1)
            print("pass  std/fs: host_arg_directory() gives none on a platform with no confinement implemented")
            return
        want = expected()
        fails = []
        if got.returncode != 0: fails.append("exit %d: %s" % (got.returncode, got.stderr[-500:]))
        for i, w in enumerate(want):
            g = lines[i] if i < len(lines) else "<missing>"
            if g != w: fails.append("line %d: want %r, got %r" % (i + 1, w, g))
        if len(lines) > len(want): fails.append("extra output: %r" % lines[len(want):])
        # What must be on disk afterwards.
        def text(p):
            with open(os.path.join(top, p)) as f: return f.read()
        if text("plain.txt") != "replaced": fails.append("plain.txt not replaced")
        if text("made.txt") != "made": fails.append("made.txt wrong")
        if text("sub/inner.txt") != ("inner" if NO_EXCHANGE else "write-only"): fails.append("sub/inner.txt: write without create")
        if os.path.exists(os.path.join(top, "sub", "wo-new.txt")): fails.append("a write without create created sub/wo-new.txt")
        if open(outside).read() != "SECRET": fails.append("the file outside the root changed")
        if os.path.exists(os.path.join(top, "sub", "new.txt")): fails.append("sub/new.txt not removed")
        if os.path.exists(os.path.join(top, "sub", "x.txt")): fails.append("wrote through a directory symlink")
        if not os.path.islink(os.path.join(top, "link-to-plain")): fails.append("a symlink was replaced")
        if not os.path.isdir(os.path.join(top, "newdir")): fails.append("newdir missing")
        if [n for n in os.listdir(top) if n.startswith(".capstan-")] or \
           [n for n in os.listdir(os.path.join(top, "sub")) if n.startswith(".capstan-")]:
            fails.append("a temporary file was left behind")
        if fails:
            print("FAIL std/fs host operations:\n  " + "\n  ".join(fails))
            sys.exit(1)
        mode = "C backend under UBSan (trap mode) with a collection at every allocation" if "--sanitize" in sys.argv else "C backend"
        if "--native" in sys.argv:
            mode = "native backend, system calls from lib/native/rt.cap"
        if "--stage0" in sys.argv:
            mode = "stage 0, the Python bootstrap"
        elif WALK or sys.platform == "darwin":
            mode += ", component-wise resolution"
        print("pass  std/fs host operations (%s): %d checks, symlinks, FIFO, hard link, "
              "traversal, rights, attenuation, revocation and write without create" % (mode, len(want) + 10))

if __name__ == "__main__":
    main()
