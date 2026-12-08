#!/usr/bin/env python3
"""std/fs host operations (C backend): build a hostile directory tree, run tests/fs/fs_ops.cap
against it, and check its output and the files left behind.

The tree holds a symlink out of the root, a symlink to a file inside it, a symlink to a
directory, a FIFO with a writer attached that never writes (a read that blocked would hang),
a file with a second hard link, and a subdirectory. Everything the program must refuse it
must refuse without following, blocking or changing anything.

Usage: python3 -I tests/fs/fs_ops.py ROOT
"""
import os, subprocess, sys, tempfile, threading, time

HE = {"INVALID_ARGUMENT": -1, "INVALID_CAPABILITY": -2, "LIMIT": -8, "DENIED": -20,
      "NOT_FOUND": -21, "EXISTS": -22, "NOT_REGULAR": -23}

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
        "read-dotdot none %d" % e["INVALID_ARGUMENT"],
        "read-absolute none %d" % e["INVALID_ARGUMENT"],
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
        "relative root none",
        "readonly-write %d" % e["DENIED"],
        "readonly-create %d" % e["DENIED"],
        "readonly-list none %d" % e["DENIED"],
    ]

def main():
    root = os.path.abspath(sys.argv[1])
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
        subprocess.run([os.environ.get("CC", "cc"), "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"),
                        c, "-o", exe], check=True)
        env = dict(os.environ)
        if "--sanitize" in sys.argv:
            san = exe + "-san"
            subprocess.run([os.environ.get("CC", "cc"), "-O1", "-g", "-std=gnu11", "-w", "-fsanitize=address,undefined",
                            "-fno-sanitize-recover=undefined", "-I" + os.path.join(root, "runtime"), c, "-o", san], check=True)
            exe = san
            env["CAPSTAN_GC_STRESS"] = "1"
        got = subprocess.run([exe, top], capture_output=True, text=True, timeout=120, env=env)
        lines = got.stdout.splitlines()
        if "--expect-unsupported" in sys.argv:
            # No openat2 confinement on this platform: the issuer must refuse, nothing else.
            if got.stdout.strip() != "no directory" or got.returncode != 1:
                print("FAIL host_directory() should give none here: %r" % got.stdout[:300])
                sys.exit(1)
            print("pass  std/fs: host_directory() gives none on a platform without openat2 confinement")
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
        mode = " under ASan+UBSan with a collection at every allocation" if "--sanitize" in sys.argv else ""
        print("pass  std/fs host operations (C backend%s): %d checks, symlinks, FIFO, hard link, "
              "traversal, rights, attenuation and revocation" % (mode, len(want) + 8))

if __name__ == "__main__":
    main()
