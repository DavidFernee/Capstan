"""Root issuers under changed privilege (SINK-TYPES-PATHS-V0.1 section 2), on every backend.

tests/fs/fs_names.cap on the C runtime, the native backend (Linux x86-64) and stage 0:

  set-ID   the program run set-user-ID and set-group-ID to nobody (65534) by a process of another
           user. host_arg_directory, host_arg_parent, arg_name and host_start_directory carry the
           invoking user's choice, so in a set-ID process they give none; host_temp_directory
           names nothing of the invoker's and is still issued (owned by the effective user, 0700,
           and gone after host_close). The C and native executables are set-ID by their mode, as
           a set-ID program is installed (the kernel's AT_SECURE); stage 0 is a script, which no
           kernel runs set-ID, so it is run with only its effective IDs changed, the case its own
           check (real and effective IDs differ) sees.
  search   run as nobody, with no set-ID: a walk passes through a directory it may only search
           (0100: its owner, nobody, may search it and nothing else) but not list (-20), and that
           directory and a file in it are roots of their own (the runtimes hold directories with O_PATH).

Each set-ID run is checked against the same program run without set-ID, which gets every root.
Needs root, to make files owned by nobody and set-ID; run by a user who has `sudo -n`, the test
runs itself under sudo. Elsewhere it says it was skipped. Linux only (where nobody is 65534).

Usage: python3 -I tests/fs/fs_privilege.py ROOT
"""
import os, shutil, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

NOBODY = 65534
ROOTS = ["arg-directory ok I", "arg-directory-of-file none", "arg-directory-out-of-range none",
         "arg-name file.txt", "arg-parent ok F", "arg-name-of-directory d", "start ok T",
         "temp-create 0", "temp-read ok temp", "temp-rmdir-file -23", "temp-remove 0", "temp-mkdir 0", "temp-file-in-sub 0",
         "temp-rmdir-full -22", "temp-rm-f 0", "temp-rmdir 0", "temp closed"]
SETID = ["arg-directory none", "arg-directory-of-file none", "arg-directory-out-of-range none",
         "arg-parent none", "arg-name-of-directory none", "start none",
         "temp-create 0", "temp-read ok temp", "temp-rmdir-file -23", "temp-remove 0", "temp-mkdir 0", "temp-file-in-sub 0",
         "temp-rmdir-full -22", "temp-rm-f 0", "temp-rmdir 0", "temp closed"]
SEARCH = ["through-read ok F", "through-list none -20", "sub-read ok F", "arg-directory-read ok F",
          "arg-parent-read ok F"]


def as_nobody():
    os.setgroups([])
    os.setresgid(NOBODY, NOBODY, NOBODY)
    os.setresuid(NOBODY, NOBODY, NOBODY)


def effective_nobody():
    # Real IDs stay root's, effective IDs become nobody's: what a set-ID exec gives.
    os.setgroups([])
    os.setresgid(0, NOBODY, NOBODY)
    os.setresuid(0, NOBODY, NOBODY)


def temps():
    return set(n for n in os.listdir("/tmp") if n.startswith("capstan-") and len(n) == 32)


def launched(launcher, cmd):
    """cmd run through bin/capstan-launch (decision 18), which opens the directories its
    arguments name and passes them already open: the program itself opens no path. The launcher
    runs with the same IDs as the program would: preexec applies to it, and a set-ID program
    gains its privilege only at the launcher's exec. launcher is the test's own copy, which
    nobody can read (the checkout may not be readable to nobody)."""
    return [sys.executable, "-I", "-S", launcher, "--command-words", str(len(cmd))] + cmd


def main():
    root = os.path.abspath(sys.argv[1])
    if not sys.platform.startswith("linux"):
        print("pass  root issuers under changed privilege: skipped (Linux only)")
        return
    if os.geteuid() != 0:
        sudo = shutil.which("sudo")
        if sudo and subprocess.run([sudo, "-n", "true"], capture_output=True).returncode == 0:
            r = subprocess.run([sudo, "-n", "env", "CC=" + os.environ.get("CC", "cc"), sys.executable, "-I",
                                os.path.abspath(__file__), root], capture_output=True, text=True)
            sys.stdout.write(r.stdout)
            sys.stderr.write(r.stderr)
            sys.exit(r.returncode)
        print("pass  root issuers under changed privilege: skipped (needs root or sudo -n)")
        return
    src = os.path.join(root, "tests", "fs", "fs_names.cap")
    cc = CAPSTAN_LINK
    capstanc = os.path.join(root, "build", "capstanc")
    fails, runs = [], 0
    with tempfile.TemporaryDirectory() as tmp:
        tmp = os.path.realpath(tmp)
        # Owner-only modes throughout (CodeQL): what nobody must reach it owns; only ss/x, the
        # directory the search case is about, is search-only for its owner (0100).
        os.chown(tmp, NOBODY, NOBODY)
        os.chmod(tmp, 0o700)
        if os.statvfs(tmp).f_flag & os.ST_NOSUID:
            print("pass  root issuers under changed privilege: skipped (%s is mounted nosuid)" % tmp)
            return
        c = os.path.join(tmp, "n.c")
        subprocess.run([capstanc, "build", "--strict", "-o", c, src], check=True)
        builds = []
        exe = os.path.join(tmp, "n-c")
        subprocess.run([cc, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), c, "-o", exe], check=True)
        builds.append(("C backend", exe, None))
        if os.uname().machine == "x86_64":
            nexe = os.path.join(tmp, "n-native")
            subprocess.run([capstanc, "native", "--strict", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", nexe, src], check=True)
            builds.append(("native backend", nexe, None))
        s0 = os.path.join(tmp, "n0.py")
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), s0, src], check=True)
        # The launcher, copied where nobody can read it, owner-only like the program copies.
        launcher = os.path.join(tmp, "capstan-launch")
        shutil.copy(os.path.join(root, "bin", "capstan-launch"), launcher)
        os.chown(launcher, NOBODY, NOBODY)
        os.chmod(launcher, 0o600)
        os.chown(s0, NOBODY, NOBODY)
        os.chmod(s0, 0o600)
        builds.append(("stage 0", None, s0))

        # The trees: rr/d as in fs_names.py, and ss, all nobody's own; ss/x, which nobody may only search.
        work = os.path.join(tmp, "w")
        os.makedirs(os.path.join(work, "rr", "d"))
        for rel, text in (("rr/d/inner.txt", "I"), ("rr/d/file.txt", "F"), ("rr/start.txt", "T")):
            with open(os.path.join(work, rel), "w") as f: f.write(text)
        os.makedirs(os.path.join(work, "ss", "x"))
        with open(os.path.join(work, "ss", "x", "f.txt"), "w") as f: f.write("F")
        for dirpath, dirs, files in os.walk(work):
            os.chown(dirpath, NOBODY, NOBODY)
            os.chmod(dirpath, 0o700)
            for n in files:
                os.chown(os.path.join(dirpath, n), NOBODY, NOBODY)
                os.chmod(os.path.join(dirpath, n), 0o600)
        # Search only, for its owner (nobody) and no one else: no group or other bits.
        os.chmod(os.path.join(work, "ss", "x"), 0o100)

        def run(label, what, cmd, args, cwd, want, preexec):
            nonlocal runs
            before = temps()
            got = subprocess.run(launched(launcher, cmd) + args, capture_output=True, text=True, timeout=120, cwd=cwd, preexec_fn=preexec)
            runs += 1
            lines = got.stdout.splitlines()
            if got.returncode != 0: fails.append("%s %s: exit %d %s" % (label, what, got.returncode, got.stderr[-200:]))
            if lines != want:
                for i, w in enumerate(want):
                    g = lines[i] if i < len(lines) else "<missing>"
                    if g != w: fails.append("%s %s: want %r, got %r" % (label, what, w, g))
                if len(lines) > len(want): fails.append("%s %s: extra output %r" % (label, what, lines[len(want):]))
            left = temps() - before
            if left: fails.append("%s %s: temporary directory left behind: %s" % (label, what, sorted(left)))

        rr = os.path.join(work, "rr")
        ss = os.path.join(work, "ss")
        roots_args = ["roots", "d", "d/file.txt"]
        search_args = ["search", ss, os.path.join(ss, "x"), os.path.join(ss, "x", "f.txt")]
        for label, exe, script in builds:
            if exe is not None:
                os.chown(exe, NOBODY, NOBODY)
                os.chmod(exe, 0o700)
                run(label, "roots, no set-ID", [exe], roots_args, rr, ROOTS, None)
                run(label, "search as nobody", [exe], search_args, rr, SEARCH, as_nobody)
                # The tightest modes the kernel runs set-ID: set-group-ID needs the group's execute
                # bit (without it the bit means mandatory locking, not set-group-ID).
                for mode, what in ((0o4700, "set-user-ID"), (0o2710, "set-group-ID")):
                    os.chown(exe, NOBODY, NOBODY)   # chown clears the set-ID bits: set them after
                    os.chmod(exe, mode)
                    if os.stat(exe).st_mode & 0o7777 != mode: fails.append("%s: mode %o not kept" % (label, mode))
                    run(label, "roots, " + what, [exe], roots_args, rr, SETID, None)
                os.chmod(exe, 0o700)
            else:
                cmd = [sys.executable, "-I", script]
                run(label, "roots, no set-ID", cmd, roots_args, rr, ROOTS, None)
                run(label, "search as nobody", cmd, search_args, rr, SEARCH, as_nobody)
                run(label, "roots, effective IDs nobody", cmd, roots_args, rr, SETID, effective_nobody)
    if fails:
        for f in fails[:20]: print("FAIL  " + f)
        sys.exit(1)
    print("pass  root issuers under changed privilege: %d runs on %s; set-user-ID and set-group-ID programs get no "
          "operator root and still a temporary directory; a search-only (0100) directory is passed through and opened as nobody, not listed"
          % (runs, ", ".join(b[0] for b in builds)))


if __name__ == "__main__":
    main()
