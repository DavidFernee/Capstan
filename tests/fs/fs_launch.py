"""Preopened directories (decision 18; SINK-TYPES-PATHS-V0.1 section 2.1), on every backend.

A program never opens a path taken from its command line. host_arg_directory(i) and
host_arg_parent(i) issue only directories that whatever launched the program opened and passed, by
descriptor number, in CAPSTAN_PREOPENS; bin/capstan-launch is that launcher. tests/fs/fs_names.cap
("roots") on the C runtime, the native backend (Linux x86-64) and stage 0:

  direct     run without the launcher: no Directory from any argument, whatever it names (the
             start and temporary directories are unaffected).
  by hand    descriptors another launcher opened itself and listed in CAPSTAN_PREOPENS, bound to
             the process and its arguments (PID:DIGEST;..., computed here by an independent
             SipHash-1-3), are issued exactly as the launcher's are.
  forged     what the runtimes refuse, each refusing the whole variable: a descriptor that is not
             a directory, one that is not open, one below 3, an argument listed twice, a position
             past the last argument, another process's ID, another command line's digest, and
             every malformed variable (a path, a trailing comma, an unknown kind, ten digits,
             spaces, another separator, no header).
  stale      a variable reaches no program the launcher did not run: one the launched program
             ran as a child, or ran by exec with other arguments, gets nothing; nor does a stage 0
             program launched with the wrong --command-words.
  limit      1024 distinct descriptors are accepted and 1025 refuse the variable, in every runtime.
  many       a launch with thousands of short arguments still passes its directory (the native
             runtime checks the variable on its start-up heap and computes the digest as a stream).
  parity     a digest computed by the C runtime's own cap_preopen_digest is accepted by every
             runtime for the same arguments.
  late       the variable is read once, before main: a descriptor the program opened itself
             (fs_preopen_late.cap: a read-only subdirectory) is never issued, with wider rights,
             as an argument's directory, and nothing is written.
  launcher   the refusals the runtimes made before decision 18, now made where the launcher
             opens: a missing parent, a missing directory, a directory argument that names a file,
             and a file argument whose last name is a symlink (never followed, -20); a symlink
             in the directory part is followed, as the operator's shell would. Its usage errors
             exit 126 without running anything.

The set-ID refusal is tested by tests/fs/fs_privilege.py (it needs root). tests/unit/no_path_opens.py
checks the runtimes' source: no issuer opens a path.

Usage: python3 -I tests/fs/fs_launch.py ROOT
"""
import os, resource, subprocess, sys, tempfile

# Every Capstan program is linked as it ships, by tools/capstan-cc (static-pie against musl on
# Linux, the hardened runtime on macOS): one linked any other way refuses to run. CC, if set,
# names the C compiler under it.
# CAPSTAN_TEST_LINK (tests/coverage.py) names a linker that itself goes through tools/capstan-cc.
CAPSTAN_LINK = os.environ.get("CAPSTAN_TEST_LINK") or os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "capstan-cc")

TAIL = ["arg-name-of-directory d", "start ok T", "temp-create 0", "temp-read ok temp", "temp-rmdir-file -23",
        "temp-remove 0", "temp-mkdir 0", "temp-file-in-sub 0", "temp-rmdir-full -22", "temp-rm-f 0", "temp-rmdir 0",
        "temp closed"]
ISSUED = ["arg-directory ok I", "arg-directory-of-file none", "arg-directory-out-of-range none",
          "arg-name file.txt", "arg-parent ok F"] + TAIL
NONE = ["arg-directory none", "arg-directory-of-file none", "arg-directory-out-of-range none", "arg-parent none"] + TAIL
DIR_ONLY = ISSUED[:3] + ["arg-parent none"] + TAIL


# SipHash-1-3 with key 0, written here independently of the launcher and the runtimes, and the
# digest of a command line's arguments (each as its length in decimal, ':', its bytes).
SIPHASH = r"""
def siphash13(data):
    mask = (1 << 64) - 1
    v0, v1, v2, v3 = 0x736f6d6570736575, 0x646f72616e646f6d, 0x6c7967656e657261, 0x7465646279746573
    def rotl(x, b): return ((x << b) | (x >> (64 - b))) & mask
    tail = len(data) % 8
    words = [int.from_bytes(data[i:i + 8], "little") for i in range(0, len(data) - tail, 8)]
    words.append(((len(data) & 0xFF) << 56) | int.from_bytes(data[len(data) - tail:], "little"))
    def sipround(v0, v1, v2, v3):
        v0 = (v0 + v1) & mask; v1 = rotl(v1, 13) ^ v0; v0 = rotl(v0, 32)
        v2 = (v2 + v3) & mask; v3 = rotl(v3, 16) ^ v2
        v0 = (v0 + v3) & mask; v3 = rotl(v3, 21) ^ v0
        v2 = (v2 + v1) & mask; v1 = rotl(v1, 17) ^ v2; v2 = rotl(v2, 32)
        return v0, v1, v2, v3
    for m in words:
        v3 ^= m
        v0, v1, v2, v3 = sipround(v0, v1, v2, v3)
        v0 ^= m
    v2 ^= 0xFF
    for _ in range(3):
        v0, v1, v2, v3 = sipround(v0, v1, v2, v3)
    return v0 ^ v1 ^ v2 ^ v3

def digest(args):
    return "%016x" % siphash13(b"".join(str(len(a)).encode() + b":" + a for a in args))
"""

# A launcher of its own, for the "by hand", "forged" and "late" cases: it puts its own process ID
# and the digest of the program's arguments in front of the entries it is given (or gets the part
# it is told to wrong), then execs the program, which keeps the process ID.
HAND = SIPHASH + r"""
import os, sys
spec, words, mode = sys.argv[1], int(sys.argv[2]), sys.argv[3]
cmd = sys.argv[4:]
d = digest([os.fsencode(a) for a in cmd[words:]])
pid = os.getpid()
if mode == "other-pid": pid += 1
if mode == "other-digest": d = "%016x" % (int(d, 16) ^ 1)
if mode.startswith("given:"): d = mode[6:]
os.environ["CAPSTAN_PREOPENS"] = spec if mode == "raw" else "%d:%s;%s" % (pid, d, spec)
os.execv(cmd[0], cmd)
"""


def launcher(root):
    return [sys.executable, "-I", "-S", os.path.join(root, "bin", "capstan-launch")]


def main():
    root = os.path.abspath(sys.argv[1])
    # The descriptor-limit cases pass 1,025 descriptors at once.
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    if soft < 4096 and (hard == resource.RLIM_INFINITY or hard >= 4096):
        resource.setrlimit(resource.RLIMIT_NOFILE, (4096, hard))
    elif soft < 2200:
        print("FAIL  the descriptor limit (%d, hard %d) is too low for the 1,025-descriptor case" % (soft, hard))
        sys.exit(1)
    src = os.path.join(root, "tests", "fs", "fs_names.cap")
    cc = CAPSTAN_LINK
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

        late_src = os.path.join(root, "tests", "fs", "fs_preopen_late.cap")
        lc = os.path.join(tmp, "late.c")
        subprocess.run([capstanc, "build", "-o", lc, late_src], check=True)
        subprocess.run([cc, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), lc, "-o", lc[:-2]], check=True)
        late = {"C backend": [lc[:-2]]}
        if any(b[0] == "native backend" for b in builds):
            subprocess.run([capstanc, "native", "--rt", os.path.join(root, "lib", "native", "rt.cap"), "-o", lc[:-2] + "-n", late_src], check=True)
            os.chmod(lc[:-2] + "-n", 0o700)
            late["native backend"] = [lc[:-2] + "-n"]
        subprocess.run([sys.executable, "-I", os.path.join(root, "bootstrap", "capstan0.py"), lc[:-2] + "0.py", late_src], check=True)
        late["stage 0"] = [sys.executable, "-I", lc[:-2] + "0.py"]
        hand_py = os.path.join(tmp, "hand.py")
        with open(hand_py, "w") as hf: hf.write(HAND)
        # The C runtime's digest of a command line (cap_preopen_digest), for the parity case.
        dtool = os.path.join(tmp, "cdigest")
        with open(dtool + ".c", "w") as df:
            df.write('#include "capstan_rt.h"\nint main(int argc, char **argv) {\n    cap_argc = argc; cap_argv = argv;\n'
                     '    char d[17];\n    if (!cap_preopen_digest(d)) return 1;\n    puts(d);\n    return 0;\n}\n')
        subprocess.run([cc, "-O1", "-std=gnu11", "-w", "-I" + os.path.join(root, "runtime"), dtool + ".c", "-o", dtool], check=True)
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
                ("not a directory", "1:d:%d,2:p:%d" % (f, f), "bound"),
                ("not open", "1:d:%d,2:p:%d" % (closed, d), "bound"),
                ("an argument listed twice", "1:d:%d,1:d:%d,2:p:%d" % (d, d, d), "bound"),
                ("a position past the last argument", "1:d:%d,2:p:%d,7:d:%d" % (d, d, d), "bound"),
                ("standard input", "1:d:0,2:p:%d" % d, "bound"),
                ("a path", "1:d:%s,2:p:%d" % (os.path.join(rr, "d"), d), "bound"),
                ("a trailing comma", "1:d:%d,2:p:%d," % (d, d), "bound"),
                ("an unknown kind", "1:x:%d,2:p:%d" % (d, d), "bound"),
                ("ten digits", "1:d:%010d,2:p:%d" % (d, d), "bound"),
                ("a space", "1:d:%d, 2:p:%d" % (d, d), "bound"),
                ("another separator", "1:d:%d;2:p:%d" % (d, d), "bound"),
                ("no entries", "", "bound"),
                ("another process's ID", "1:d:%d,2:p:%d" % (d, d), "other-pid"),
                ("another command line's digest", "1:d:%d,2:p:%d" % (d, d), "other-digest"),
                ("no header (the format before binding)", "1:d:%d,2:p:%d" % (d, d), "raw"),
            ]
            for label, cmd in builds:
                hand = [sys.executable, "-I", "-S", hand_py]
                check(label, "launched", launcher(root) + ["--command-words", str(len(cmd))] + cmd + ["roots", "d", "d/file.txt"], ISSUED)
                check(label, "direct", cmd + ["roots", "d", "d/file.txt"], NONE)
                check(label, "direct, absolute paths", cmd + ["roots", os.path.join(rr, "d"), os.path.join(rr, "d", "file.txt")], NONE)
                check(label, "by hand", hand + ["1:d:%d,2:p:%d" % (d, d), str(len(cmd)), "bound"] + cmd + ["roots", "d", "d/file.txt"],
                      ISSUED, None, (d,))
                check(label, "by hand, directory only", hand + ["1:d:%d" % d, str(len(cmd)), "bound"] + cmd + ["roots", "d", "d/file.txt"],
                      DIR_ONLY, None, (d,))
                for what, value, mode in forged:
                    check(label, "forged: " + what, hand + [value, str(len(cmd)), mode] + cmd + ["roots", "d", "d/file.txt"],
                          NONE, None, (d, f))
                # Stale: the launched program is a shell script that runs the program again.
                nodir = ["arg-directory none"] + NONE[1:4] + ["arg-name-of-directory nodir"] + TAIL[1:]
                for what, line, want in (("run by exec with other arguments", "exec %s roots nodir d/file.txt", nodir),
                                         ("run as a child with the same arguments", "%s roots d d/file.txt", NONE)):
                    script = os.path.join(tmp, "stale.sh")
                    with open(script, "w") as sf:
                        sf.write(line % " ".join("'%s'" % w for w in cmd) + "\n")
                    check(label, "stale: " + what, launcher(root) + ["--command-words", "2", "sh", script, "roots", "d", "d/file.txt"], want)
                if len(cmd) > 1:
                    check(label, "stale: wrong --command-words", launcher(root) + cmd + ["roots", "d", "d/file.txt"], NONE)
                # Late: a descriptor the program opened itself, named for argument 0.
                os.makedirs(os.path.join(rr, "sub"), exist_ok=True)
                os.makedirs(os.path.join(rr, "other"), exist_ok=True)
                lcmd = late[label]
                for n in range(3, 13):
                    check(label, "late: descriptor %d" % n, hand + ["0:d:%d" % n, str(len(lcmd)), "bound"] + lcmd + ["other"],
                          ["arg-directory none"])
                if os.path.exists(os.path.join(rr, "sub", "planted.txt")) or os.path.exists(os.path.join(rr, "other", "planted.txt")):
                    fails.append("%s late: a file was written" % label)
                check(label, "late, control: the launcher's descriptor", launcher(root) + ["--command-words", str(len(lcmd))] + lcmd + ["other"],
                      ["issued 0"])
                os.remove(os.path.join(rr, "other", "planted.txt"))
                # Many: thousands of short arguments through the launcher.
                many = ["x"] * 3000 + ["y" * 300] * 20
                check(label, "many: %d arguments through the launcher" % (1 + len(many)),
                      launcher(root) + ["--command-words", str(len(lcmd))] + lcmd + ["other"] + many, ["issued 0"])
                os.remove(os.path.join(rr, "other", "planted.txt"))
                # At most 1024 distinct descriptors, in every runtime: 1024 are accepted, 1025 refuse the
                # variable whole.
                for count, want in ((1024, ["issued 0"]), (1025, ["arg-directory none"])):
                    fds = [os.open(os.path.join(rr, "other"), dir_flags) for _ in range(count)]
                    try:
                        spec = ",".join("%d:d:%d" % (k, fd) for k, fd in enumerate(fds))
                        check(label, "%d distinct descriptors" % count,
                              hand + [spec, str(len(lcmd)), "bound"] + lcmd + ["other"] + ["x"] * (count - 1), want, None, tuple(fds))
                    finally:
                        for fd in fds: os.close(fd)
                    if want == ["issued 0"]: os.remove(os.path.join(rr, "other", "planted.txt"))
                if os.path.exists(os.path.join(rr, "other", "planted.txt")):
                    fails.append("%s: 1025 distinct descriptors wrote a file" % label)
                # Parity: the C runtime's digest of the same arguments, given by hand.
                pargs = ["other", "\u00e9 longer than eight bytes", "", "x" * 17] + ["a"] * 40
                cd = subprocess.run([dtool] + pargs, capture_output=True, text=True, check=True).stdout.strip()
                od = os.open(os.path.join(rr, "other"), dir_flags)
                try:
                    check(label, "parity: the C runtime's digest", hand + ["0:d:%d" % od, str(len(lcmd)), "given:" + cd] + lcmd + pargs,
                          ["issued 0"], None, (od,))
                    check(label, "parity: another digest is refused", hand + ["0:d:%d" % od, str(len(lcmd)), "given:%016x" % (int(cd, 16) ^ 2)] + lcmd + pargs,
                          ["arg-directory none"], None, (od,))
                finally:
                    os.close(od)
                os.remove(os.path.join(rr, "other", "planted.txt"))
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
        # The toolchain wrapper finds itself through a symlink: a link to build/capstanc runs
        # build/capstanc.bin, which reads the source the link's command line names.
        link = os.path.join(tmp, "capstanc-link")
        os.symlink(capstanc, link)
        got = subprocess.run([link, "check", src], capture_output=True, text=True, timeout=300)
        runs += 1
        if got.returncode != 0: fails.append("a symlink to build/capstanc: exit %d %s" % (got.returncode, (got.stdout + got.stderr)[-200:]))
    if fails:
        for line in fails[:30]: print("FAIL  " + line)
        sys.exit(1)
    print("pass  preopened directories (decision 18): %d runs on %s; without the launcher no argument gives a Directory; "
          "descriptors passed by hand, bound to the process and its arguments, are issued; non-directories, closed or "
          "standard descriptors, duplicates, positions past the arguments, another process's ID or command line's digest "
          "and malformed variables give none; a variable reaches no program the launcher did not run (a child, an exec with "
          "other arguments, a wrong --command-words); thousands of arguments still pass; the C runtime's digest is accepted by "
          "every runtime; a descriptor the program opened itself is never issued; the launcher refuses a missing parent or directory and a symlinked last name, follows a "
          "symlinked directory part as the shell does, and rejects bad usage" % (runs, ", ".join(b[0] for b in builds)))


if __name__ == "__main__":
    main()
