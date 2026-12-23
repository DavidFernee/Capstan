"""_FORTIFY_SOURCE in every Capstan program on Linux (David's decision of 20 December 2026 on #1171).

musl has no fortified functions, so tools/capstan-cc puts the vendored fortify-headers
(third_party/fortify-headers, Alpine's) before musl's headers with _FORTIFY_SOURCE=3. This test:

  pin        every vendored file has the sha256 its VENDORED.json records, and nothing else is there
  traps      a C harness that includes the runtime and its program entry, linked as a program by
             tools/capstan-cc, stops (SIGILL, a trap) on a memcpy, a memset and a read past a buffer
             whose size the compiler knows, and does not when the size fits; with each musl
             compiler here (musl-gcc, and tools/musl-clang where clang is installed)
  shipped    the C that the compiler generates for a program, compiled as tools/capstan-cc compiles
             it, takes string.h, unistd.h and stdio.h from fortify-headers with _FORTIFY_SOURCE 3;
             and the program that bin/capstan builds behaves the same

Usage: python3 -I tests/platform/fortify.py ROOT CAPSTANC WORKDIR
Linux only (macOS keeps its SDK's own _FORTIFY_SOURCE=2, added by tools/capstan-cc).
"""
import hashlib, json, os, shutil, subprocess, sys

ROOT, CAPSTANC, WORK = sys.argv[1:4]
LINK = os.path.join(ROOT, "tools", "capstan-cc")
VENDOR = os.path.join(ROOT, "third_party", "fortify-headers")
fails, passes = [], []


def ok(name):
    passes.append(name)


def bad(name, why):
    fails.append("%s: %s" % (name, why))


HARNESS = r'''
#include "capstan_rt.h"
CAP_PROGRAM_ENTRY
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
/* argv[1]: which call; argv[2]: how many bytes. The buffer is 16 bytes, which the compiler knows. */
int main(int argc, char **argv) {
    static char src[64];
    char buf[16];
    if (argc != 3) return 2;
    size_t n = (size_t)strtoul(argv[2], 0, 10);
    volatile char sink;
    if (strcmp(argv[1], "memcpy") == 0) memcpy(buf, src, n);
    else if (strcmp(argv[1], "memset") == 0) memset(buf, 'x', n);
    else if (strcmp(argv[1], "read") == 0) {
        int fd = open("/dev/zero", O_RDONLY);
        if (fd < 0 || read(fd, buf, n) < 0) return 3;
    } else return 2;
    sink = buf[0];
    (void)sink;
    if (write(1, "survived\n", 9) != 9) return 4;
    return 0;
}
'''


def pin():
    with open(os.path.join(VENDOR, "VENDORED.json")) as f:
        rec = json.load(f)
    found = {}
    for root, _, names in os.walk(VENDOR):
        for n in names:
            p = os.path.relpath(os.path.join(root, n), VENDOR)
            if p != "VENDORED.json":
                with open(os.path.join(root, n), "rb") as f:
                    found[p] = hashlib.sha256(f.read()).hexdigest()
    if found != rec["files"]:
        diff = sorted(set(found.items()) ^ set(rec["files"].items()))
        bad("the vendored fortify-headers", "differ from VENDORED.json: %r" % diff[:6])
    elif rec.get("version") != "3.0.2" or rec.get("license") != "0BSD" or len(rec.get("commit", "")) != 40:
        bad("the vendored fortify-headers", "VENDORED.json does not record the pinned release")
    else:
        ok("fortify-headers %s (%s, %s): %d files match VENDORED.json" % (rec["version"], rec["commit"][:12], rec["license"], len(found)))


def compilers():
    out = [("musl-gcc", "musl-gcc")]
    if shutil.which("clang"):
        out.append(("clang", os.path.join(ROOT, "tools", "musl-clang")))
    return out


def traps():
    src = os.path.join(WORK, "fortify_harness.c")
    with open(src, "w") as f:
        f.write(HARNESS)
    for label, musl in compilers():
        exe = os.path.join(WORK, "fortify_harness_" + label)
        env = dict(os.environ, CAPSTAN_MUSL_CC=musl)
        r = subprocess.run([LINK, "-O2", "-std=gnu11", "-Wall", "-Wextra", "-Werror", "-Wno-unused-function",
                            "-I" + os.path.join(ROOT, "runtime"), src, "-o", exe], env=env, capture_output=True, text=True)
        if r.returncode != 0:
            bad("build the fortify harness with %s" % label, r.stderr[-600:])
            continue
        for call in ("memcpy", "memset", "read"):
            fit = subprocess.run([exe, call, "16"], capture_output=True, text=True, timeout=30)
            over = subprocess.run([exe, call, "17"], capture_output=True, text=True, timeout=30)
            if fit.returncode != 0 or fit.stdout != "survived\n":
                bad("%s (%s) of 16 bytes into 16" % (call, label), "status %d: %s" % (fit.returncode, (fit.stdout + fit.stderr)[-300:]))
            elif over.returncode != -4 or "survived" in over.stdout:
                bad("%s (%s) of 17 bytes into 16" % (call, label),
                    "not stopped by a trap (status %d): %s" % (over.returncode, (over.stdout + over.stderr)[-300:]))
            else:
                ok("%s (%s): 16 bytes into 16 run, 17 stop with a trap" % (call, label))


def shipped():
    cap = os.path.join(WORK, "fortify_prog.cap")
    with open(cap, "w") as f:
        f.write('void main() { println("fortified"); }\n')
    gen = os.path.join(WORK, "fortify_prog.c")
    r = subprocess.run([CAPSTANC, "build", "-o", gen, cap], capture_output=True, text=True)
    if r.returncode != 0:
        bad("compile a program", r.stderr[-400:])
        return
    # The generated C, compiled (not just preprocessed: musl-gcc's preprocess-only mode puts musl's
    # headers first, its compile mode does not) as tools/capstan-cc compiles it, with -H to list
    # the headers it reads, followed by a check that fortify-headers is in effect at level 3.
    inc = os.path.join(VENDOR, "include")
    probe = os.path.join(WORK, "fortify_probe.c")
    with open(probe, "w") as f:
        f.write('#include "%s"\n#if !defined(_FORTIFY_HEADERS_H) || _FORTIFY_SOURCE != 3\n'
                '#error fortify-headers is not in effect at _FORTIFY_SOURCE 3\n#endif\n' % gen)
    for label, musl in compilers():
        env = dict(os.environ, CAPSTAN_MUSL_CC=musl)
        r = subprocess.run([LINK, "-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime"), "-H", "-c", probe,
                            "-o", os.path.join(WORK, "fortify_probe.o")], env=env, capture_output=True, text=True)
        read = {line.lstrip(". ").strip() for line in r.stderr.splitlines() if line.startswith(".")}
        missing = [h for h in ("string.h", "unistd.h", "stdio.h") if os.path.join(inc, h) not in read]
        if r.returncode != 0:
            bad("generated C (%s)" % label, r.stderr[-500:])
        elif missing:
            bad("generated C (%s)" % label, "does not take %s from fortify-headers" % ", ".join(missing))
        else:
            ok("generated C compiled by tools/capstan-cc (%s) takes string.h, unistd.h and stdio.h from fortify-headers, _FORTIFY_SOURCE 3" % label)
    exe = os.path.join(WORK, "fortify_prog")
    r = subprocess.run([os.path.join(ROOT, "bin", "capstan"), "build", cap, "-o", exe], capture_output=True, text=True)
    run = subprocess.run([exe], capture_output=True, text=True) if r.returncode == 0 else None
    if not run or run.returncode != 0 or run.stdout != "fortified\n":
        bad("bin/capstan build", (r.stderr + (run.stderr if run else ""))[-400:])
    else:
        ok("bin/capstan builds through tools/capstan-cc, and the program runs")


def main():
    if not sys.platform.startswith("linux"):
        print("fortify: Linux only (macOS keeps its SDK's _FORTIFY_SOURCE=2)")
        return 0
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    pin()
    traps()
    shipped()
    for f in fails:
        print("FAIL " + f)
    if fails:
        return 1
    print("fortify: %d checks: %s" % (len(passes), "; ".join(passes)))
    return 0


sys.exit(main())
