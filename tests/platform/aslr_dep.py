"""ASLR and DEP are mandatory (decisions 4 and 5 of 15 December 2026): the C runtime's start-up check.

Every Capstan program checks its process before main (CAP_PROGRAM_ENTRY, runtime/capstan_platform.h)
and refuses to run, with a diagnostic that says how to fix it and status 104, unless ASLR and DEP
hold and, on Linux, the program is static (decision 9 and the ruling on P2 of 20 December 2026: no
dynamic loader started it and no library ran before the check). Every program is linked by
tools/capstan-cc. This test builds a small Capstan program and runs it in each way the check must
refuse, and in the ways it must accept:

  accept      linked by tools/capstan-cc and run normally: prints its output, status 0
  program     tests/platform/test_program.c: the check runs before every other constructor, and
              the executable's relocation data is read-only once it has run
  setarch -R  ASLR turned off for the process (personality ADDR_NO_RANDOMIZE): refused, before
              any other constructor
  setarch -X  READ_IMPLIES_EXEC: refused (where the flag survives exec)
  no PIE      a static executable linked without PIE (ET_EXEC): refused
  execstack   linked with -z execstack: refused
  dynamic     linked dynamically against the system's C library: refused (PT_INTERP), also with a
              library in LD_PRELOAD, whether the library has DEP, asks for an executable stack,
              has a writable and executable segment or has no PT_GNU_STACK
  LD_PRELOAD  a library in LD_PRELOAD or LD_AUDIT never runs in a static program, which runs
  stack       a program that recurses without bound stops with CWE-674 (status 101), not a
              crash, under `ulimit -s 65536` too (musl's main-thread stack bound)
  harness     tests/platform/test_platform.c calls the check functions directly after making
              memory writable and executable, and after changing the personality, and on
              made-up ELF images (PT_INTERP, DT_NEEDED, ET_EXEC, AT_PHDR disagreeing)

On macOS the program is also started with ASLR disabled through posix_spawn
(_POSIX_SPAWN_DISABLE_ASLR, what lldb does): refused; and with a library in
DYLD_INSERT_LIBRARIES, which never runs. The Linux-only cases are reported as skipped there,
with the reason; a case is also skipped, with its reason, only where the system cannot set it up
at all (setarch missing or personality(2) not permitted, a linker that cannot produce the input).
Nothing is skipped silently: each skip is printed.

Usage: python3 -I tests/platform/aslr_dep.py ROOT COMPILER CC WORKDIR
CC is the system's C compiler, for the harness and the dynamic cases; programs are linked by
tools/capstan-cc (with CAPSTAN_MUSL_CC from the environment on Linux).
Prints one line per case and a summary; exits 1 if any case failed.
"""
import os, shutil, struct, subprocess, sys

ROOT, CAPSTANC, CC, WORK = sys.argv[1:5]
RUNTIME = os.path.join(ROOT, "runtime")
LINUX = sys.platform.startswith("linux")
DARWIN = sys.platform == "darwin"
STATUS = 104
NEEDLE = "capstan: refusing to run:"
LINK = os.path.join(ROOT, "tools", "capstan-cc")
HARDEN = ["-fstack-protector-strong", "-fPIE", "-fno-optimize-sibling-calls"]
if LINUX:
    HARDEN += ["-pie", "-Wl,-z,noexecstack", "-Wl,-z,relro", "-Wl,-z,now"]

passed, failed, skipped = [], [], []


def ok(name):
    passed.append(name)
    print("  pass  " + name)


def bad(name, why):
    failed.append(name)
    print("  FAIL  %s: %s" % (name, why))


def skip(name, why):
    skipped.append(name)
    print("  skip  %s: %s" % (name, why))


def run(argv, env=None):
    e = dict(os.environ)
    e.pop("LD_PRELOAD", None)
    e.pop("DYLD_INSERT_LIBRARIES", None)
    if env:
        e.update(env)
    return subprocess.run(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=e, timeout=120)


def cc(args, compiler=None):
    r = subprocess.run([compiler or CC] + args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    return r.returncode == 0, r.stderr.decode(errors="replace")


def link(args):
    """Link as every Capstan program is linked (tools/capstan-cc)."""
    return cc(args, LINK)


def expect_refused(name, r, needle):
    err = r.stderr.decode(errors="replace")
    if r.returncode != STATUS:
        bad(name, "status %d, not %d; stderr: %s" % (r.returncode, STATUS, err.strip()[:300]))
    elif NEEDLE not in err or needle not in err:
        bad(name, "the diagnostic does not say %r: %s" % (needle, err.strip()[:300]))
    elif r.stdout:
        bad(name, "the program ran: it wrote %r" % r.stdout[:60])
    else:
        ok(name)


def expect_ran(name, r):
    if r.returncode != 0 or r.stdout != b"platform ok\n":
        bad(name, "status %d, output %r, stderr %s" % (r.returncode, r.stdout[:60], r.stderr.decode(errors="replace").strip()[:300]))
    else:
        ok(name)


def elf_patch(path, change):
    """Rewrite the program headers of the ELF64 little-endian file at path: change(type, flags)
    returns the new (type, flags) or None to leave a header as it is."""
    data = bytearray(open(path, "rb").read())
    if data[:4] != b"\x7fELF" or data[4] != 2 or data[5] != 1:
        return False
    phoff, = struct.unpack_from("<Q", data, 0x20)
    phentsize, phnum = struct.unpack_from("<HH", data, 0x36)
    done = False
    for i in range(phnum):
        at = phoff + i * phentsize
        ptype, pflags = struct.unpack_from("<II", data, at)
        new = change(ptype, pflags)
        if new is not None:
            struct.pack_into("<II", data, at, new[0], new[1])
            done = True
    open(path, "wb").write(bytes(data))
    return done


def main():
    # A fresh work directory: nothing from an earlier run (a library, a built program) may stand
    # in for what this run builds.
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    src = os.path.join(WORK, "platform.cap")
    open(src, "w").write('void main() { print("platform ok\\n"); }\n')
    gen = os.path.join(WORK, "platform.c")
    r = subprocess.run([CAPSTANC, "build", "-o", gen, "--stdlib", os.path.join(ROOT, "lib", "std"), src],
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        bad("compile the test program", r.stderr.decode(errors="replace"))
        return
    base = ["-O2", "-std=gnu11", "-w", "-I" + RUNTIME]
    prog = os.path.join(WORK, "platform")
    good, err = link(base + [gen, "-o", prog])
    if not good:
        bad("build the test program", err)
        return
    expect_ran("a program linked by tools/capstan-cc runs", run([prog]))

    # The harness: the check called directly, after making what no program can.
    harness = os.path.join(WORK, "test_platform")
    good, err = cc(["-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I" + RUNTIME] + HARDEN
                   + [os.path.join(ROOT, "tests", "platform", "test_platform.c"), "-o", harness])
    if not good:
        bad("build tests/platform/test_platform.c", err)
    else:
        r = run([harness])
        out = r.stdout.decode(errors="replace")
        for line in out.splitlines():
            if line.startswith("skip: "):
                skip("check function: a case of tests/platform/test_platform.c", line[6:])
        if r.returncode == 0:
            ok("the check function refuses writable and executable memory and a changed personality (%s)" % out.splitlines()[-1])
        else:
            bad("the check function (tests/platform/test_platform.c)", r.stderr.decode(errors="replace").strip()[:600])

    # The program entry: the check runs before every other constructor, and leaves the
    # executable's relocation data read-only.
    entry = os.path.join(WORK, "test_program")
    good, err = link(["-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-I" + RUNTIME,
                      os.path.join(ROOT, "tests", "platform", "test_program.c"), "-o", entry])
    if not good:
        bad("build tests/platform/test_program.c", err)
    else:
        r = run([entry])
        if r.returncode == 0 and b"constructor ran" in r.stdout and b"program entry ok" in r.stdout:
            ok("the program entry runs its check first and leaves PT_GNU_RELRO read-only (tests/platform/test_program.c)")
        else:
            bad("tests/platform/test_program.c", "status %d: %s" % (r.returncode, (r.stdout + r.stderr).decode(errors="replace").strip()[:400]))

    if LINUX:
        stack_case()
        setarch = shutil.which("setarch")
        machine = os.uname().machine
        if not setarch:
            skip("setarch -R and -X", "setarch is not installed")
        else:
            probe = run([setarch, machine, "-R", "true"])
            if probe.returncode != 0:
                skip("setarch -R and -X", "personality(2) is not permitted here: %s" % probe.stderr.decode(errors="replace").strip()[:200])
            else:
                expect_refused("ASLR off (setarch -R) is refused", run([setarch, machine, "-R", prog]), "ADDR_NO_RANDOMIZE")
                if os.path.exists(entry):
                    expect_refused("ASLR off (setarch -R) is refused before any other constructor runs",
                                   run([setarch, machine, "-R", entry]), "ADDR_NO_RANDOMIZE")
                # The personality is an allow-list: every other flag setarch can set is refused.
                for flag, needle in (("-L", "not known"), ("-Z", "not known"), ("-3", "not known"), ("-B", "not known")):
                    kept = run([setarch, machine, flag, "cat", "/proc/self/personality"])
                    if kept.returncode != 0 or kept.stdout.decode().strip() in ("", "00000000"):
                        skip("setarch %s" % flag, "the flag does not reach the program here")
                        continue
                    expect_refused("a personality flag outside the allow-list (setarch %s) is refused" % flag,
                                   run([setarch, machine, flag, prog]), needle)
                # The kernel recomputes READ_IMPLIES_EXEC at exec from the executable (a binary
                # with a non-executable PT_GNU_STACK clears it on x86-64 since Linux 5.8); the
                # case applies only where the flag survives exec.
                kept = run([setarch, machine, "-X", "cat", "/proc/self/personality"])
                try:
                    survives = int(kept.stdout.decode().strip(), 16) & 0x0400000
                except ValueError:
                    survives = None
                if survives is None:
                    skip("READ_IMPLIES_EXEC (setarch -X)", "/proc/self/personality cannot be read under setarch -X")
                elif not survives:
                    skip("READ_IMPLIES_EXEC (setarch -X)", "this kernel clears READ_IMPLIES_EXEC at exec of a "
                         "non-executable-stack binary (the harness tests the flag directly)")
                else:
                    expect_refused("READ_IMPLIES_EXEC (setarch -X) is refused", run([setarch, machine, "-X", prog]), "READ_IMPLIES_EXEC")

        musl = shutil.which(os.environ.get("CAPSTAN_MUSL_CC", "musl-gcc"))
        nopie = os.path.join(WORK, "platform_nopie")
        if not musl:
            bad("a static program linked without PIE", "no musl C compiler (CAPSTAN_MUSL_CC; apt-get install musl-tools)")
        else:
            good, err = cc(base + ["-fno-PIE", "-no-pie", "-static", "-Wl,-z,noexecstack", gen, "-o", nopie], musl)
            if good:
                expect_refused("a static program linked without PIE is refused", run([nopie]), "not position-independent")
            else:
                bad("a static program linked without PIE", "musl's C compiler cannot link one: " + err.strip()[:200])

        es = os.path.join(WORK, "platform_execstack")
        good, err = link(base + ["-Wl,-z,execstack", gen, "-o", es])
        if good:
            expect_refused("a program with an executable stack is refused", run([es]), "executable stack")
        else:
            skip("a program with an executable stack", "the linker cannot make one: " + err.strip()[:200])

        # A program linked dynamically (against the system's C library, as a C compiler links by
        # default) is refused: a dynamic loader started it.
        dyn = os.path.join(WORK, "platform_dynamic")
        good, err = cc(base + HARDEN + [gen, "-o", dyn])
        if not good:
            bad("build a dynamically linked program", err.strip()[:300])
            dyn = None
        else:
            expect_refused("a dynamically linked program is refused", run([dyn]), "PT_INTERP")

        lib_c = os.path.join(WORK, "lib.c")
        open(lib_c, "w").write("int capstan_platform_test_lib(void) { return 1; }\n")
        libs = {}
        for name, flags in (("ok", ["-Wl,-z,noexecstack"]), ("execstack", ["-Wl,-z,execstack"]),
                            ("wx", ["-Wl,-z,noexecstack"]), ("nostack", ["-Wl,-z,noexecstack"])):
            path = os.path.join(WORK, "lib%s.so" % name)
            good, err = cc(["-shared", "-fPIC", "-O2", lib_c, "-o", path] + flags)
            if not good:
                bad("build a library to preload (%s)" % name, err.strip()[:200])
                continue
            libs[name] = path
        PT_LOAD, PT_GNU_STACK, PF_X, PF_W = 1, 0x6474E551, 1, 2
        if "wx" in libs and not elf_patch(libs["wx"], lambda t, f: (t, f | PF_W) if t == PT_LOAD and f & PF_X else None):
            bad("make a library with a writable and executable segment", "no executable PT_LOAD to patch")
            del libs["wx"]
        if "nostack" in libs and not elf_patch(libs["nostack"], lambda t, f: (0, 0) if t == PT_GNU_STACK else None):
            bad("make a library without PT_GNU_STACK", "no PT_GNU_STACK to remove")
            del libs["nostack"]
        # Each refused in a dynamically linked program, whatever the library: a dynamic loader
        # started the program. In a static program the library is never loaded: it runs.
        for name, what in (("ok", "with DEP"), ("execstack", "that asks for an executable stack"),
                           ("wx", "with a writable and executable segment"), ("nostack", "without PT_GNU_STACK")):
            if name not in libs:
                continue
            if dyn:
                expect_refused("a dynamically linked program with a library %s in LD_PRELOAD is refused" % what,
                               run([dyn], {"LD_PRELOAD": libs[name]}), "PT_INTERP")
            expect_ran("a static program with a library %s in LD_PRELOAD runs, without it" % what,
                       run([prog], {"LD_PRELOAD": libs[name]}))
    elif DARWIN:
        for name in ("setarch -R and -X", "no PIE", "-z execstack", "a dynamically linked program", "LD_PRELOAD", "ulimit -s"):
            skip(name, "Linux only; macOS is tested by the harness, the slide and the posix_spawn case")
        spawner_c = os.path.join(WORK, "noaslr.c")
        open(spawner_c, "w").write(r'''
#include <spawn.h>
#include <stdio.h>
#include <sys/wait.h>
#ifndef _POSIX_SPAWN_DISABLE_ASLR
#define _POSIX_SPAWN_DISABLE_ASLR 0x0100
#endif
extern char **environ;
int main(int argc, char **argv) {
    posix_spawnattr_t a; pid_t pid; int st;
    if (argc < 2 || posix_spawnattr_init(&a) || posix_spawnattr_setflags(&a, _POSIX_SPAWN_DISABLE_ASLR)) return 90;
    if (posix_spawn(&pid, argv[1], NULL, &a, argv + 1, environ)) return 91;
    if (waitpid(pid, &st, 0) != pid) return 92;
    return WIFEXITED(st) ? WEXITSTATUS(st) : 93;
}
''')
        spawner = os.path.join(WORK, "noaslr")
        good, err = cc(["-O2", spawner_c, "-o", spawner])
        if not good:
            bad("build the posix_spawn helper", err)
        else:
            r = run([spawner, prog])
            if r.returncode in (90, 91, 92, 93):
                skip("ASLR off (_POSIX_SPAWN_DISABLE_ASLR)", "posix_spawn with the flag failed (%d)" % r.returncode)
            else:
                expect_refused("ASLR off (_POSIX_SPAWN_DISABLE_ASLR) is refused", r, "not slid")
    else:
        skip("platform cases", "neither Linux nor macOS")

    driver(prog)
    print("%d passed, %d failed, %d skipped" % (len(passed), len(failed), len(skipped)))


def driver(prog):
    """bin/capstan builds every program so that nothing runs before its start-up check (decision
    9): static-pie against musl on Linux, signed with the hardened runtime on macOS. It refuses
    to produce an executable, or to run one, that lacks ASLR or DEP or would be started by a
    dynamic loader. The driver takes no linker options, so each refusal case is a C compiler
    (CAPSTAN_MUSL_CC) that adds one to every link, as a misconfigured or hostile toolchain could."""
    capstan = os.path.join(ROOT, "bin", "capstan")
    src = os.path.join(WORK, "platform.cap")
    r = run([sys.executable, "-I", "-S", os.path.join(ROOT, "tools", "aslr_dep_check.py"), "--self-test"])
    if r.returncode == 0:
        ok(r.stdout.decode().strip())
    else:
        bad("tools/aslr_dep_check.py --self-test", (r.stdout + r.stderr).decode(errors="replace").strip()[:400])
    musl = shutil.which(os.environ.get("CAPSTAN_MUSL_CC", "musl-gcc")) if LINUX else None
    if LINUX and not musl:
        bad("bin/capstan on Linux", "musl-gcc is not installed (apt-get install musl-tools): decision 9 needs it")
        return

    out = os.path.join(WORK, "driver-ok")
    r = run([capstan, "build", src, "-o", out])
    if r.returncode != 0 or not os.path.exists(out):
        bad("bin/capstan build with the driver's flags", r.stderr.decode(errors="replace").strip()[:300])
        return
    expect_ran("bin/capstan build produces a program that runs", run([out]))

    # Nothing is preloaded into a program the driver built: a library named in LD_PRELOAD or
    # DYLD_INSERT_LIBRARIES never runs, not even its constructor, and the program runs.
    marker_c = os.path.join(WORK, "marker.c")
    open(marker_c, "w").write('#include <unistd.h>\n__attribute__((constructor)) static void m(void) '
                              '{ (void)!write(1, "PRELOADED\\n", 10); }\n')
    if LINUX:
        marker = os.path.join(WORK, "libmarker.so")
        built, err = cc(["-shared", "-fPIC", "-O2", marker_c, "-o", marker, "-Wl,-z,noexecstack"])
        variables = ("LD_PRELOAD", "LD_AUDIT")
    else:
        marker = os.path.join(WORK, "libmarker.dylib")
        built, err = cc(["-dynamiclib", "-O2", marker_c, "-o", marker])
        variables = ("DYLD_INSERT_LIBRARIES",)
    if not built:
        bad("build a library to preload", err[:300])
    else:
        for var in variables:
            expect_ran("a library in %s never runs in a program the driver built" % var, run([out], {var: marker}))
    if not LINUX:
        skip("bin/capstan refusals", "Linux only: they use GNU linker options; macOS output is checked by every build")
        return
    readelf = run(["readelf", "-lW", out]).stdout.decode()
    if "INTERP" in readelf or "DYN" not in run(["readelf", "-hW", out]).stdout.decode():
        bad("the driver's executable is static-pie", readelf[:300])
    else:
        ok("the driver's executable is static-pie: no PT_INTERP, no dynamic loader")

    def wrapper(name, extra, dynamic=False):
        """A C compiler that adds extra to every link; with dynamic, one that also links
        dynamically (against the system's C library) whatever the driver asks."""
        path = os.path.join(WORK, "cc-" + name)
        with open(path, "w") as f:
            if dynamic:
                # It answers tools/capstan-cc's check that it is musl's (the preprocessor run)
                # with musl's headers, and links with the system's compiler.
                # The system compiler has its own C library's headers, so it leaves out the
                # vendored fortify-headers tools/capstan-cc adds for musl (they redefine fgets
                # against glibc's own _FORTIFY_SOURCE wrappers); what is tested is the link.
                f.write('#!/bin/sh\ncase " $* " in *" -E "*) exec "%s" "$@" ;; esac\n'
                        'skip=0; for a do shift; if [ $skip = 1 ]; then skip=0; case "$a" in *fortify-headers*) continue;; esac; set -- "$@" -isystem "$a"; continue; fi\n'
                        '[ "$a" = -isystem ] && { skip=1; continue; }\n'
                        'case "$a" in -D_FORTIFY_SOURCE=*|-U_FORTIFY_SOURCE) continue;; esac\n'
                        '[ "$a" = -static-pie ] && a=-pie; set -- "$@" "$a"; done\n'
                        'exec "%s" "$@" %s\n' % (musl, shutil.which(CC) or CC, " ".join("'%s'" % a for a in extra)))
            else:
                f.write('#!/bin/sh\nexec "%s" "$@" %s\n' % (musl, " ".join("'%s'" % a for a in extra)))
        os.chmod(path, 0o700)
        return path

    lib = os.path.join(WORK, "libdep.so")
    lib_ok, err = cc(["-shared", "-fPIC", "-O2", marker_c, "-o", lib, "-Wl,-z,noexecstack"])
    cases = [("no PIE", ["-no-pie"], "not static-pie", False),
             ("an executable stack", ["-Wl,-z,execstack"], "asks for an executable stack", False),
             ("a dynamically linked executable", [], "dynamic loader or load libraries", True)]
    if lib_ok:
        cases.append(("a library (DT_NEEDED)", ["-Wl,--no-as-needed", lib], "dynamic loader or load libraries", True))
    for i, (what, extra, needle, dynamic) in enumerate(cases):
        cc_path = wrapper(str(i), extra, dynamic)
        for cmd in ("build", "run"):
            o = os.path.join(WORK, "driver-bad-%d-%s" % (i, cmd))
            argv = [capstan, cmd, src] + (["-o", o] if cmd == "build" else [])
            r = run(argv, {"CAPSTAN_MUSL_CC": cc_path})
            err = r.stderr.decode(errors="replace")
            name = "bin/capstan %s refuses %s" % (cmd, what)
            if r.returncode == 0 or r.stdout:
                bad(name, "status %d, output %r" % (r.returncode, r.stdout[:60]))
            elif "capstan: refusing the executable:" not in err or needle not in err or "to fix it" not in err:
                bad(name, "the diagnostic does not say %r and how to fix it: %s" % (needle, err.strip()[:300]))
            elif cmd == "build" and os.path.exists(o):
                bad(name, "an executable was left at -o")
            else:
                ok(name)
    r = run([capstan, "build", src, "-o", os.path.join(WORK, "no-musl")], {"CAPSTAN_MUSL_CC": "/nonexistent/musl-gcc"})
    if r.returncode == 2 and "musl-tools" in r.stderr.decode(errors="replace"):
        ok("without a musl compiler the driver refuses and says how to install one")
    else:
        bad("the driver without musl", "status %d: %s" % (r.returncode, r.stderr.decode(errors="replace")[:300]))
    r = run([capstan, "build", src, "-o", os.path.join(WORK, "glibc")], {"CAPSTAN_MUSL_CC": shutil.which(CC) or CC})
    e = r.stderr.decode(errors="replace")
    if r.returncode == 2 and "does not compile against musl" in e and "musl-tools" in e and not os.path.exists(os.path.join(WORK, "glibc")):
        ok("a C compiler that is not musl's, named in CAPSTAN_MUSL_CC, is refused, saying how to fix it")
    else:
        bad("the driver with a glibc compiler in CAPSTAN_MUSL_CC", "status %d: %s" % (r.returncode, e[:300]))

    # The native backend's executable: a non-executable PT_GNU_STACK and no segment both
    # writable and executable (docs/NATIVE-BACKEND.md, "ASLR and DEP").
    if os.uname().machine != "x86_64":
        skip("the native backend's ELF", "the native backend targets x86-64 only")
        return
    native = os.path.join(WORK, "platform-native")
    r = subprocess.run([capstan, "native", "--x64", "platform.cap", "-o", native], cwd=WORK,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        bad("capstan native --x64", r.stderr.decode(errors="replace").strip()[:300])
        return
    data = open(native, "rb").read()
    phoff, = struct.unpack_from("<Q", data, 0x20)
    phentsize, phnum = struct.unpack_from("<HH", data, 0x36)
    heads = [struct.unpack_from("<II", data, phoff + i * phentsize) for i in range(phnum)]
    stacks = [f for t, f in heads if t == 0x6474E551]
    if len(stacks) != 1 or stacks[0] & 1:
        bad("the native ELF's PT_GNU_STACK", "%r" % heads)
    elif any(t == 1 and f & 2 and f & 1 for t, f in heads):
        bad("the native ELF has no writable and executable segment", "%r" % heads)
    elif any(t in (2, 3) for t, f in heads):
        bad("the native ELF loads nothing", "it has PT_INTERP or PT_DYNAMIC: %r" % heads)
    else:
        ok("the native ELF has a non-executable PT_GNU_STACK and no writable and executable segment")
    expect_ran("the native program runs", run([native]))
    setuid_case(prog, native)
    # The driver's check of a native executable (--native): one that would load libraries is
    # refused, whatever else it has.
    for kind, label in ((2, "PT_DYNAMIC"), (3, "PT_INTERP")):
        patched = os.path.join(WORK, "native-%s" % label)
        shutil.copyfile(native, patched)
        elf_patch(patched, lambda t, f, kind=kind: (kind, f) if t == 0x6474E551 else None)
        r = run([sys.executable, "-I", "-S", os.path.join(ROOT, "tools", "aslr_dep_check.py"), "--native", patched])
        err = r.stderr.decode(errors="replace")
        if r.returncode == 1 and "would load libraries" in err:
            ok("the driver refuses a native executable with %s" % label)
        else:
            bad("the driver refuses a native executable with %s" % label, "status %d: %s" % (r.returncode, err.strip()[:300]))

    # The native runtime's own start-up check (lib/native/rt.cap, rt_platform_check): ASLR off,
    # and copies of the executable patched to have a writable and executable code segment, an
    # executable stack, or no PT_GNU_STACK. No Capstan program can make any of these itself.
    setarch = shutil.which("setarch")
    if setarch and run([setarch, os.uname().machine, "-R", "true"]).returncode == 0:
        expect_refused("a native program with ASLR off (setarch -R) is refused",
                       run([setarch, os.uname().machine, "-R", native]), "ADDR_NO_RANDOMIZE")
    else:
        skip("a native program under setarch -R", "setarch is missing or personality(2) is not permitted here")
    PT_LOAD, PT_GNU_STACK = 1, 0x6474E551
    for name, change, needle in (
            ("a writable and executable code segment", lambda t, f: (t, f | 2) if t == PT_LOAD and f & 1 else None,
             "both writable and executable"),
            ("an executable stack", lambda t, f: (t, f | 1) if t == PT_GNU_STACK else None, "executable stack"),
            ("no PT_GNU_STACK", lambda t, f: (0, 0) if t == PT_GNU_STACK else None, "no PT_GNU_STACK")):
        patched = native + "-" + name.split()[-1].replace(" ", "-")
        shutil.copyfile(native, patched)
        os.chmod(patched, 0o700)
        if not elf_patch(patched, change):
            bad("patch the native executable for " + name, "no program header to patch")
            continue
        expect_refused("a native program with %s is refused" % name, run([patched]), needle)



def stack_case():
    """Unbounded recursion stops with CWE-674 (status 101), with the default stack limit and
    with `ulimit -s 65536`: musl does not report the main thread's whole stack (RLIMIT_STACK),
    and the runtime's bound must not be the smaller extent musl reports."""
    src = os.path.join(ROOT, "tests", "runtime", "stack_overflow.cap")
    gen = os.path.join(WORK, "stack.c")
    exe = os.path.join(WORK, "stack")
    r = subprocess.run([CAPSTANC, "build", "-o", gen, src], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    good, err = link(["-O2", "-std=gnu11", "-w", "-I" + RUNTIME, gen, "-o", exe]) if r.returncode == 0 else (False, r.stderr.decode(errors="replace"))
    if not good:
        bad("build tests/runtime/stack_overflow.cap", err.strip()[:300])
        return
    for limit in (None, "65536"):
        argv = [exe] if limit is None else ["sh", "-c", 'ulimit -s %s && exec "$0"' % limit, exe]
        r = run(argv)
        err = r.stderr.decode(errors="replace")
        name = "unbounded recursion stops with CWE-674" + ("" if limit is None else " under ulimit -s %s" % limit)
        if r.returncode == 101 and "CWE-674" in err:
            ok(name)
        elif limit and r.returncode != 101 and "ulimit" in err:
            skip(name, "the stack limit cannot be raised here: " + err.strip()[:200])
        else:
            bad(name, "status %d: %s" % (r.returncode, err.strip()[:300]))


def setuid_case(prog, native):
    """A set-user-ID program (to nobody, 65534) is checked as fully as any other and runs: the
    kernel makes such a process non-dumpable, so its /proc/self files that are mode 0400
    (personality, auxv) are root's and unreadable, and neither runtime may depend on them."""
    import tempfile
    sudo = []
    if os.geteuid() != 0:
        s = shutil.which("sudo")
        if not s or subprocess.run([s, "-n", "true"], capture_output=True).returncode != 0:
            skip("set-user-ID programs", "needs root or sudo -n to make a file set-user-ID to nobody")
            return
        sudo = [s, "-n"]
    d = tempfile.mkdtemp(prefix="capstan-setuid-", dir="/tmp")
    try:
        if os.statvfs(d).f_flag & os.ST_NOSUID:
            skip("set-user-ID programs", "/tmp is mounted nosuid")
            return
        # The directory stays this user's alone (mkdtemp makes it 0o700): this user runs the copies.
        # Each copy is private until sudo gives it to nobody and makes it set-user-ID 4711, so
        # others may execute it but not read it; no file here is ever readable by others.
        for label, exe in (("C", prog), ("native", native)):
            copy = os.path.join(d, label)
            shutil.copyfile(exe, copy)
            os.chmod(copy, 0o700)
            r = subprocess.run(sudo + ["chown", "65534:65534", copy], capture_output=True)
            r2 = subprocess.run(sudo + ["chmod", "4711", copy], capture_output=True)
            if r.returncode or r2.returncode:
                skip("a set-user-ID %s program" % label, "chown or chmod failed: %s" % (r.stderr + r2.stderr).decode(errors="replace").strip()[:200])
                continue
            expect_ran("a set-user-ID %s program is checked and runs" % label, run([copy]))
    finally:
        subprocess.run(sudo + ["rm", "-rf", d], capture_output=True)



main()
sys.exit(1 if failed else 0)
