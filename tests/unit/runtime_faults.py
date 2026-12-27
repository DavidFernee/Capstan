#!/usr/bin/env python3
"""The C runtime's answers when the operating system fails, with each failure made from outside
the program: the runtime is built exactly as it ships, and the program is run with a fault the
kernel itself returns.

  stdout       standard output is /dev/full: stdout_write() reports a negative HostError, and
               the program, which checks it, exits 3
  dir errors   unlinkat() fails, under a seccomp filter (SECCOMP_RET_ERRNO), with EEXIST, EACCES,
               ELOOP, ENOSYS, EFBIG, ENOSPC, EILSEQ and EIO: dir_remove() returns FS_EXISTS (-22),
               FS_DENIED (-20) twice, UNSUPPORTED (-15), LIMIT_EXCEEDED (-8) twice,
               FS_NAME_COLLISION (-24) and PLATFORM_FAILURE (-16)
  rename       renameat2() fails with EACCES: dir_write_log() of a new file returns FS_DENIED (-20)
               and nothing is left under the name (dir_remove() finds none, -21)
  no exchange  renameat2() fails with EINVAL, as on a file system without it: a new file is placed
               by a link and an existing one replaced by a rename, with the same results
  temp dir     mkdirat() fails with EACCES: host_temp_directory() gives none
  randomness   /dev is an empty tmpfs in a new mount namespace, so /dev/urandom is missing: the
               first Map stops the program with status 103 and says so, before it prints anything, and
               host_temp_directory(), which names the directory at random, gives none

Every injection is checked to have been set up: a launcher that cannot install its filter, or a
mount namespace that cannot be made (with `unshare -rm`, or as root through `sudo -n unshare -m`
where unprivileged user namespaces are restricted), is a failure, never a skip. Linux only.

Usage: python3 -I tests/unit/runtime_faults.py ROOT CAPSTANC CC [CFLAGS...]

CC links the Capstan programs (tests/run.sh passes tools/capstan-cc, which links them static-pie
against musl, as every program is). The seccomp launcher is a C harness, not a Capstan program, and
needs the kernel's headers (linux/audit.h, linux/filter.h, linux/seccomp.h), which musl's include
path does not have: it is built with CAPSTAN_HOST_CC if that is set (tests/run.sh sets it to its
HOST_CC, as for its other C harnesses), and with CC otherwise.
"""
import errno, glob, os, platform, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(sys.argv[1])
CAPSTANC = sys.argv[2]
CC = sys.argv[3]
CFLAGS = sys.argv[4:] or ["-O2", "-std=gnu11", "-w"]
HOST_CC = os.environ.get("CAPSTAN_HOST_CC") or CC

PROGRAMS = {
    "out": '''int main() {
    if (let o = host_stdout()) {
        if (stdout_write(o, "written\\n") < 0) { return 3; }
        return 0;
    }
    return 4;
}
''',
    "rm": '''int main() {
    if (let t = host_temp_directory()) {
        int w = dir_write_log(t, "fault.log", escape_log("x"));
        int r = dir_remove(t, "fault.log");
        println("write " + int_to_str(w) + " remove " + int_to_str(r));
        host_close(t);
    } else { println("no temporary directory"); }
    return 0;
}
''',
    "re": '''int main() {
    if (let t = host_temp_directory()) {
        int w = dir_write_log(t, "fault.log", escape_log("x"));
        int again = dir_write_log(t, "fault.log", escape_log("y"));
        Tainted int back = -1;
        if (let b = dir_read(t, "fault.log", 64)) { back = b.len(); }
        int r = dir_remove(t, "fault.log");
        println("write " + int_to_str(w) + " rewrite " + int_to_str(again) + " read " + escape_log(int_to_str(back)) + " remove " + int_to_str(r));
        host_close(t);
    } else { println("no temporary directory"); }
    return 0;
}
''',
    "map": '''int main() {
    Map<int> m = new Map<int>();
    m.set("a", 1);
    if (let v = m.get("a")) { println("map " + int_to_str(v)); }
    return 0;
}
''',
}

# A launcher that runs a program with one system call failing with one errno (seccomp,
# SECCOMP_RET_ERRNO); a system call of another architecture kills the program.
LAUNCHER = r"""
#include <errno.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#if defined(__x86_64__)
#define FAULT_ARCH AUDIT_ARCH_X86_64
#elif defined(__aarch64__)
#define FAULT_ARCH AUDIT_ARCH_AARCH64
#endif
int main(int argc, char **argv) {
    if (argc < 4) return 2;
    long nr = -1;
    if (strcmp(argv[1], "unlinkat") == 0) nr = __NR_unlinkat;
    if (strcmp(argv[1], "mkdirat") == 0) nr = __NR_mkdirat;
    if (strcmp(argv[1], "renameat2") == 0) nr = __NR_renameat2;
    if (nr < 0) { fprintf(stderr, "fault: unknown system call %s\n", argv[1]); return 125; }
    unsigned err = (unsigned)atoi(argv[2]);
    struct sock_filter f[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, arch)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, FAULT_ARCH, 1, 0),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS),
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(struct seccomp_data, nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, (unsigned)nr, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | (err & SECCOMP_RET_DATA)),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    struct sock_fprog prog = { (unsigned short)(sizeof f / sizeof f[0]), f };
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0) { perror("fault: no_new_privs"); return 125; }
    if (prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog) != 0) { perror("fault: seccomp"); return 125; }
    execv(argv[3], argv + 3);
    perror("fault: execv");
    return 125;
}
"""

DIR_ERRORS = [("EEXIST", -22), ("EACCES", -20), ("ELOOP", -20), ("ENOSYS", -15), ("EFBIG", -8),
              ("ENOSPC", -8), ("EILSEQ", -24), ("EIO", -16)]

fails = []


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=120, **kw)


def temps():
    return set(glob.glob("/tmp/capstan-*"))


def in_empty_dev(exe):
    """exe run with /dev an empty tmpfs in a new mount namespace; the result, or None if no
    namespace could be made."""
    inner = ["sh", "-c", 'mount -t tmpfs none /dev && exec "$0"', exe]
    for prefix in (["unshare", "-rm"], ["sudo", "-n", "unshare", "-m"]):
        if not shutil.which(prefix[0]):
            continue
        probe = run(prefix + ["sh", "-c", "mount -t tmpfs none /dev && test ! -e /dev/urandom"])
        if probe.returncode == 0:
            return run(prefix + inner)
    return None


def main():
    if platform.system() != "Linux" or platform.machine() not in ("x86_64", "aarch64"):
        sys.exit("runtime faults: Linux x86-64 or AArch64 only")
    if not os.path.exists("/dev/full"):
        sys.exit("FAIL  runtime faults: /dev/full is missing, so the stdout fault cannot be made")
    before = temps()
    with tempfile.TemporaryDirectory() as tmp:
        exes = {}
        for name, text in PROGRAMS.items():
            src, c, exe = os.path.join(tmp, name + ".cap"), os.path.join(tmp, name + ".c"), os.path.join(tmp, name)
            open(src, "w").write(text)
            r = run([CAPSTANC, "build", "-o", c, src])
            if r.returncode != 0:
                sys.exit(f"FAIL  runtime faults: {name}.cap does not compile: {r.stdout}{r.stderr}")
            r = run([CC] + CFLAGS + ["-I" + os.path.join(ROOT, "runtime"), c, "-o", exe])
            if r.returncode != 0:
                sys.exit(f"FAIL  runtime faults: {name}.c: C compiler failed: {r.stderr}")
            exes[name] = exe
        launcher = os.path.join(tmp, "fault")
        open(launcher + ".c", "w").write(LAUNCHER)
        r = run([HOST_CC, "-O2", "-w", launcher + ".c", "-o", launcher])
        if r.returncode != 0:
            sys.exit(f"FAIL  runtime faults: the seccomp launcher does not build: {r.stderr}")

        # stdout
        r = run([exes["out"]])
        if r.returncode != 0 or r.stdout != "written\n":
            fails.append(f"stdout control: exit {r.returncode} {r.stdout!r}")
        with open("/dev/full", "w") as full:
            r = subprocess.run([exes["out"]], stdout=full, stderr=subprocess.PIPE, timeout=120)
        if r.returncode != 3:
            fails.append(f"stdout to /dev/full: exit {r.returncode}, expected 3 (stdout_write() negative)")

        # directory errors
        r = run([exes["rm"]])
        if r.stdout != "write 0 remove 0\n":
            fails.append(f"dir control: {r.stdout!r} {r.stderr!r}")
        for name, want in DIR_ERRORS:
            r = run([launcher, "unlinkat", str(getattr(errno, name)), exes["rm"]])
            if r.returncode == 125:
                fails.append(f"unlinkat {name}: the fault could not be set up: {r.stderr.strip()}")
            elif r.stdout != f"write 0 remove {want}\n":
                fails.append(f"unlinkat {name}: {r.stdout!r} (exit {r.returncode}), expected remove {want}")
        # The new file cannot be put in place (EACCES from the rename that never replaces): the
        # write fails with FS_DENIED, nothing is left under the name, and its temporary is gone.
        r = run([launcher, "renameat2", str(errno.EACCES), exes["rm"]])
        if r.returncode == 125:
            fails.append(f"renameat2 EACCES: the fault could not be set up: {r.stderr.strip()}")
        elif r.stdout != "write -20 remove -21\n":
            fails.append(f"renameat2 EACCES: {r.stdout!r}, expected write -20 remove -21")
        # A file system that cannot exchange or rename without replacing (EINVAL): a new file is
        # placed by a link, and an existing one replaced by a rename, since the Directory may create.
        r = run([exes["re"]])
        if r.stdout != "write 0 rewrite 0 read 1 remove 0\n":
            fails.append(f"rewrite control: {r.stdout!r} {r.stderr!r}")
        r = run([launcher, "renameat2", str(errno.EINVAL), exes["re"]])
        if r.returncode == 125:
            fails.append(f"renameat2 EINVAL: the fault could not be set up: {r.stderr.strip()}")
        elif r.stdout != "write 0 rewrite 0 read 1 remove 0\n":
            fails.append(f"renameat2 EINVAL: {r.stdout!r}, expected the same as without the fault")
        r = run([launcher, "mkdirat", str(errno.EACCES), exes["rm"]])
        if r.returncode == 125:
            fails.append(f"mkdirat EACCES: the fault could not be set up: {r.stderr.strip()}")
        elif r.stdout != "no temporary directory\n":
            fails.append(f"mkdirat EACCES: {r.stdout!r}, expected no temporary directory")

        # randomness
        r = run([exes["map"]])
        if r.stdout != "map 1\n":
            fails.append(f"map control: {r.stdout!r}")
        r = in_empty_dev(exes["map"])
        if r is None:
            fails.append("randomness: no mount namespace could be made (unshare -rm, or sudo -n unshare -m)")
        elif r.returncode != 103 or "no secure randomness available" not in r.stderr or r.stdout:
            fails.append(f"randomness: exit {r.returncode} {r.stdout!r} {r.stderr!r}, expected 103 and no output")
        # The name of a new temporary directory is random too: without randomness there is none.
        r = in_empty_dev(exes["rm"])
        if r is None:
            fails.append("randomness (temporary directory): no mount namespace could be made")
        elif r.returncode != 0 or r.stdout != "no temporary directory\n":
            fails.append(f"randomness (temporary directory): exit {r.returncode} {r.stdout!r} {r.stderr!r}, expected no temporary directory")
    # The runs whose directory removal was made to fail leave their temporary directories, each
    # holding fault.log; only those are removed (another process may have temporaries of its own).
    for d in temps() - before:
        if os.path.exists(os.path.join(d, "fault.log")):
            shutil.rmtree(d, ignore_errors=True)
    if fails:
        for f in fails:
            print("FAIL  " + f)
        sys.exit(1)
    print(f"pass  runtime faults: stdout to /dev/full refused; dir_remove() maps {len(DIR_ERRORS)} injected unlinkat() errors; "
          "a write whose rename fails is refused (-20); host_temp_directory() gives none when mkdirat() fails; without /dev/urandom a Map stops the program (103) and no temporary directory is made")


if __name__ == "__main__":
    main()
