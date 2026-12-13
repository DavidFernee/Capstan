"""Preopened directories (decision 18; SINK-TYPES-PATHS-V0.1 section 2.1), on every backend.

A program never opens a path taken from its command line. host_arg_directory(i) and
host_arg_parent(i) issue only directories that whatever launched the program opened and passed, by
descriptor number, in CAPSTAN_PREOPENS; bin/capstan-launch is that launcher. tests/fs/fs_names.cap
("roots") on the C runtime, the native backend (Linux x86-64) and stage 0:

  direct     run without the launcher: no Directory from any argument, whatever it names (the
             start and temporary directories are unaffected).
  by hand    descriptors a shell or another launcher opened itself and listed in CAPSTAN_PREOPENS
             are issued exactly as the launcher's are.
  forged     what the runtimes refuse: a descriptor that is not a directory, one that is not open,
             one below 3, an argument listed twice, and every malformed variable (a path, a
             trailing comma, an unknown kind, ten digits, spaces, another separator): a malformed
             variable gives no handle at all, even for its well-formed entries.
  launcher   the refusals the runtimes made before decision 18, now made where the launcher
             opens: a missing parent, a missing directory, a directory argument that names a file,
             and a file argument whose last name is a symlink (never followed, -20); a symlink
             in the directory part is followed, as the operator's shell would. Its usage errors
             exit 126 without running anything.

The set-ID refusal is tested by tests/fs/fs_privilege.py (it needs root). tests/unit/no_path_opens.py
checks the runtimes' source: no issuer opens a path.

Usage: python3 -I tests/fs/fs_launch.py ROOT
"""
import os, subprocess, sys, tempfile

TAIL = ["arg-name-of-directory d", "start ok T", "temp-create 0", "temp-read ok temp", "temp-rmdir-file -23",
        "temp-remove 0", "temp-mkdir 0", "temp-file-in-sub 0", "temp-rmdir-full -22", "temp-rm-f 0", "temp-rmdir 0",
        "temp closed"]
ISSUED = ["arg-directory ok I", "arg-directory-of-file none", "arg-directory-out-of-range none",
          "arg-name file.txt", "arg-parent ok F"] + TAIL
NONE = ["arg-directory none", "arg-directory-of-file none", "arg-directory-out-of-range none", "arg-parent none"] + TAIL
DIR_ONLY = ISSUED[:3] + ["arg-parent none"] + TAIL
PARENT_ONLY = NONE[:3] + ISSUED[3:5] + TAIL


def launcher(root):
    return [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch")]


def main():
    root = os.path.abspath(sys.argv[1])
    src = os.path.join(root, "tests", "fs", "fs_names.cap")
    cc = os.environ.get("CC", "cc")
    capstanc = os.path.join(root, "build", "capstanc")
    fails, runs = [], 0
    base_env = dict(os.environ)
    base_env.pop("CAPSTAN_PREOPENS", None)
    dir_flags = (os.O_PATH if hasattr(os, "O_PATH") else os.O_RDONLY) | os.O_DIRECTORY
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        c = os.path.join(tmp, "n.c")
        subprocess.run([capstanc, "build", "--strict", "-o", c, src], check=True)
        exe = os.path.join(tmp, "n-c")
        subprocess.run([cc, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds = [("C backend", [exe])]
        if sys.platform.startswith("linux") and os.uname().machine == "x86_64":
            nexe = os.path.join(tmp, "n-native")
            subprocess.run([capstanc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            os.chmod(nexe, 0o700)
            builds.append(("native backend", [nexe]))
        s0 = os.path.join(tmp, "n0.py")
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
        builds.append(("stage 0", [sys.executable, "-I", s0]))

        work = os.path.join(tmp, "w")
        rr = os.path.join(work, "rr")
        os.makedirs(os.path.join(rr, "d"))
        for rel, text in (("d/inner.txt", "I"), ("d/file.txt", "F"), ("start.txt", "T")):
            with open(os.path.join(rr, rel), "w") as f: f.write(text)
        os.symlink("file.txt", os.path.join(rr, "d", "link.txt"))
        os.symlink("d", os.path.join(rr, "dl"))

        def check(label, what, argv, want, env=None, fds=()):
            nonlocal runs
            got = subprocess.run(argv, capture_output=True, text=True, timeout=120, cwd=rr, env=env or base_env,
                                 pass_fds=fds)
            runs += 1
            lines = got.stdout.splitlines()
            if got.returncode != 0: fails.append("%s %s: exit %d %s" % (label, what, got.returncode, got.stderr[-200:]))
            if lines != want:
                for i, w in enumerate(want):
                    g = lines[i] if i < len(lines) else "<missing>"
                    if g != w: fails.append("%s %s: want %r, got %r" % (label, what, w, g))
                if len(lines) > len(want): fails.append("%s %s: extra output %r" % (label, what, lines[len(want):]))

        d = os.open(os.path.join(rr, "d"), dir_flags)
        f = os.open(os.path.join(rr, "d", "file.txt"), os.O_RDONLY)
        try:
            closed = 900
            while True:
                try: os.fstat(closed)
                except OSError: break
                closed += 1
            forged = [
                ("not a directory", "1:d:%d,2:p:%d" % (f, f), NONE),
                ("not open", "1:d:%d,2:p:%d" % (closed, closed), NONE),
                ("an argument listed twice", "1:d:%d,1:d:%d,2:p:%d" % (d, d, d), PARENT_ONLY),
                ("standard input", "1:d:0,2:p:%d" % d, NONE),
                ("a path", "1:d:%s,2:p:%d" % (os.path.join(rr, "d"), d), NONE),
                ("a trailing comma", "1:d:%d,2:p:%d," % (d, d), NONE),
                ("an unknown kind", "1:x:%d,2:p:%d" % (d, d), NONE),
                ("ten digits", "1:d:%010d,2:p:%d" % (d, d), NONE),
                ("a space", "1:d:%d, 2:p:%d" % (d, d), NONE),
                ("another separator", "1:d:%d;2:p:%d" % (d, d), NONE),
                ("empty", "", NONE),
            ]
            for label, cmd in builds:
                check(label, "launched", launcher(root) + ["--command-words", str(len(cmd))] + cmd + ["roots", "d", "d/file.txt"], ISSUED)
                check(label, "direct", cmd + ["roots", "d", "d/file.txt"], NONE)
                check(label, "direct, absolute paths", cmd + ["roots", os.path.join(rr, "d"), os.path.join(rr, "d", "file.txt")], NONE)
                by_hand = dict(base_env, CAPSTAN_PREOPENS="1:d:%d,2:p:%d,7:d:%d" % (d, d, d))
                check(label, "by hand", cmd + ["roots", "d", "d/file.txt"], ISSUED, by_hand, (d,))
                only_dir = dict(base_env, CAPSTAN_PREOPENS="1:d:%d" % d)
                check(label, "by hand, directory only", cmd + ["roots", "d", "d/file.txt"], DIR_ONLY, only_dir, (d,))
                for what, value, want in forged:
                    check(label, "forged: " + what, cmd + ["roots", "d", "d/file.txt"], want,
                          dict(base_env, CAPSTAN_PREOPENS=value), (d, f))
                via = launcher(root) + ["--command-words", str(len(cmd))] + cmd + ["roots"]
                check(label, "launcher: missing parent", via + ["d", "missing/file.txt"],
                      ISSUED[:3] + ["arg-parent none"] + TAIL)
                check(label, "launcher: missing directory", via + ["nodir", "d/file.txt"],
                      ["arg-directory none"] + ISSUED[1:5] + ["arg-name-of-directory nodir"] + TAIL[1:])
                check(label, "launcher: directory argument names a file", via + ["d/inner.txt", "d/file.txt"],
                      ["arg-directory none"] + ISSUED[1:5] + ["arg-name-of-directory inner.txt"] + TAIL[1:])
                check(label, "launcher: symlinked last name", via + ["d", "d/link.txt"],
                      ISSUED[:3] + ["arg-name link.txt", "arg-parent none -20"] + TAIL)
                check(label, "launcher: symlinked directory part, followed", via + ["dl", "dl/file.txt"],
                      ISSUED[:5] + ["arg-name-of-directory dl"] + TAIL[1:])
        finally:
            os.close(d)
            os.close(f)
        for argv in (launcher(root), launcher(root) + ["--command-words", "0", "true"],
                     launcher(root) + ["--command-words", "2", "true"], launcher(root) + [os.path.join(tmp, "missing")]):
            got = subprocess.run(argv, capture_output=True, text=True, timeout=60)
            runs += 1
            if got.returncode != 126 or not got.stderr.startswith("capstan-launch: "):
                fails.append("launcher usage %r: want exit 126 and a message, got %d %r" % (argv[4:], got.returncode, got.stderr[:200]))
    if fails:
        for line in fails[:30]: print("FAIL  " + line)
        sys.exit(1)
    print("pass  preopened directories (decision 18): %d runs on %s; without the launcher no argument gives a Directory; "
          "descriptors passed by hand are issued; non-directories, closed or standard descriptors, duplicates and malformed "
          "variables give none; the launcher refuses a missing parent or directory and a symlinked last name, follows a "
          "symlinked directory part as the shell does, and rejects bad usage" % (runs, ", ".join(b[0] for b in builds)))


if __name__ == "__main__":
    main()
