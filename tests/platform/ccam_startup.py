"""The CCAM native routes start with the ASLR and DEP check (decision 17).

  - tools/ccam_startup_x64.hex is what runtime/capstan_startup_x64.s assembles to, and that code
    has no relocations (position-independent);
  - a program built by `capstan native` (the assembler route) and one built by
    `capstan-test native --direct` start with the check: they run and give their result, and
    under `setarch -R` they are refused with status 104 and the fix;
  - copies of the direct image patched to have a writable and executable segment, an executable
    PT_GNU_STACK, no PT_GNU_STACK, or a PT_DYNAMIC are refused by the check when they start;
  - the post-link check (tools/aslr_dep_check.py --ccam) refuses a CCAM executable whose entry
    point is not the check: one linked without it, and the direct image before it is wrapped.

Usage: python3 -I tests/platform/ccam_startup.py ROOT WORKDIR
"""
import os, platform, shutil, struct, subprocess, sys

ROOT, WORK = sys.argv[1:3]
passed, failed, skipped = [], [], []


def ok(n):
    passed.append(n); print("  pass  " + n)


def bad(n, why):
    failed.append(n); print("  FAIL  %s: %s" % (n, why))


def skip(n, why):
    skipped.append(n); print("  skip  %s: %s" % (n, why))


def run(argv, cwd=None):
    env = {k: v for k, v in os.environ.items() if k not in ("LD_PRELOAD", "LD_AUDIT")}
    return subprocess.run(argv, capture_output=True, cwd=cwd, env=env, timeout=120)


def refused(name, r, needle):
    err = r.stderr.decode(errors="replace")
    if r.returncode == 104 and "capstan: refusing to run:" in err and needle in err and "; to fix it, " in err:
        ok(name)
    else:
        bad(name, "status %d: %s" % (r.returncode, err.strip()[:300]))


def patch(path, change):
    data = bytearray(open(path, "rb").read())
    phoff, = struct.unpack_from("<Q", data, 32)
    phnum, = struct.unpack_from("<H", data, 56)
    done = False
    for i in range(phnum):
        t, f = struct.unpack_from("<II", data, phoff + 56 * i)
        new = change(t, f)
        if new:
            struct.pack_into("<II", data, phoff + 56 * i, *new)
            done = True
    open(path, "wb").write(bytes(data))
    return done


def main():
    if not sys.platform.startswith("linux") or platform.machine() != "x86_64":
        print("CCAM start-up check: skipped (Linux x86-64 only)")
        return 0
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    tool = os.path.join(ROOT, "tools", "ccam_startup.py")
    hexfile = os.path.join(WORK, "regenerated.hex")
    r = run([sys.executable, "-I", "-S", tool, "regenerate", hexfile])
    committed = os.path.join(ROOT, "tools", "ccam_startup_x64.hex")
    if r.returncode != 0:
        bad("the check assembles without relocations", r.stderr.decode(errors="replace")[:400])
    elif open(hexfile).read() != open(committed).read():
        bad("tools/ccam_startup_x64.hex is the source's machine code", "regenerate it with tools/ccam_startup.py")
    else:
        ok("tools/ccam_startup_x64.hex is what runtime/capstan_startup_x64.s assembles to, with no relocations")

    src = os.path.join(WORK, "r42.cap")
    open(src, "w").write("int main() { int s = 40; return s + 2; }\n")
    setarch = shutil.which("setarch")
    can_setarch = setarch and run([setarch, platform.machine(), "-R", "true"]).returncode == 0
    check = [sys.executable, "-I", "-S", os.path.join(ROOT, "tools", "aslr_dep_check.py"), "--ccam"]

    linked = os.path.join(WORK, "linked")
    r = run([os.path.join(ROOT, "bin", "capstan"), "native", "--root", WORK, src, "-o", linked], cwd=WORK)
    if r.returncode != 0:
        bad("capstan native (assembler route)", r.stderr.decode(errors="replace")[:300])
    else:
        r = run([linked])
        if r.returncode == 42 and not r.stderr:
            ok("a program of the assembler route starts with the check and runs")
        else:
            bad("the assembler route's program", "status %d %r" % (r.returncode, r.stderr[:200]))
        if can_setarch:
            refused("the assembler route's program with ASLR off is refused", run([setarch, platform.machine(), "-R", linked]),
                    "ADDR_NO_RANDOMIZE")
        # Linked without the check: the post-link check refuses it.
        obj = os.path.join(WORK, "p.o")
        bare = os.path.join(WORK, "bare")
        # A program of the same route linked with no check: ld with the program's own _start as entry.
        with open(os.path.join(WORK, "start.s"), "w") as f:
            f.write(".globl _start\n_start:\n movq $60, %rax\n xorl %edi, %edi\n syscall\n"
                    ".section .note.GNU-stack, \"\", @progbits\n")
        if run(["as", "--64", os.path.join(WORK, "start.s"), "-o", obj]).returncode == 0 and \
                run(["ld", "-z", "noexecstack", "-o", bare, obj]).returncode == 0:
            r = run(check + [bare])
            if r.returncode == 1 and "start-up check" in r.stderr.decode(errors="replace"):
                ok("the post-link check refuses a CCAM executable linked without the check")
            else:
                bad("the post-link check of a CCAM executable without the check", r.stderr.decode(errors="replace")[:300])
        else:
            skip("a CCAM executable without the check", "as or ld cannot build one here")

    direct = os.path.join(WORK, "direct")
    r = run([os.path.join(ROOT, "bin", "capstan-test"), "native", "--direct", "--root", WORK, src, "-o", direct], cwd=WORK)
    if r.returncode != 0:
        bad("capstan-test native --direct", r.stderr.decode(errors="replace")[:300])
        return
    sink = os.path.join(WORK, "result")
    r = run(["bash", "-c", 'exec "$1" 3>"$2"', "x", direct, sink])
    if r.returncode == 0 and open(sink, "rb").read() == struct.pack("<q", 42) and not r.stderr:
        ok("a --direct image starts with the check and gives its result")
    else:
        bad("the --direct image", "status %d %r" % (r.returncode, r.stderr[:200]))
    if can_setarch:
        refused("a --direct image with ASLR off is refused",
                run([setarch, platform.machine(), "-R", "bash", "-c", 'exec "$1" 3>/dev/null', "x", direct]), "ADDR_NO_RANDOMIZE")
    else:
        skip("--direct and the assembler route under setarch -R", "setarch is missing or personality(2) is not permitted")
    PT_LOAD, PT_DYNAMIC, PT_GNU_STACK = 1, 2, 0x6474E551
    for name, change, needle in (
            ("a writable and executable segment", lambda t, f: (t, f | 2) if t == PT_LOAD else None, "both writable and executable"),
            ("an executable PT_GNU_STACK", lambda t, f: (t, f | 1) if t == PT_GNU_STACK else None, "executable stack"),
            ("no PT_GNU_STACK", lambda t, f: (0, 0) if t == PT_GNU_STACK else None, "no PT_GNU_STACK"),
            ("a PT_DYNAMIC", lambda t, f: (PT_DYNAMIC, f) if t == PT_GNU_STACK else None, "would load libraries")):
        copy = os.path.join(WORK, "direct-" + name.split()[-1].lower().replace("_", "-"))
        shutil.copyfile(direct, copy)
        os.chmod(copy, 0o700)
        if not patch(copy, change):
            bad("patch the direct image for " + name, "no program header to patch")
            continue
        refused("a --direct image with %s is refused when it starts" % name,
                run(["bash", "-c", 'exec "$1" 3>/dev/null', "x", copy]), needle)

    # The direct image as the generator writes it, before the driver gives it the check.
    tools_dir = os.path.join(ROOT, "tools")
    sys.path.insert(0, tools_dir)
    import ccam_startup
    sys.path.pop(0)
    data = bytearray(open(direct, "rb").read())
    code, jump = ccam_startup.load()
    entry, = struct.unpack_from("<Q", data, 24)
    at = entry - 0x400000
    rel, = struct.unpack_from("<i", data, at + jump)
    original = entry + jump + 4 + rel
    struct.pack_into("<Q", data, 24, original)
    unwrapped = os.path.join(WORK, "unwrapped")
    open(unwrapped, "wb").write(bytes(data))
    r = run(check + [unwrapped])
    if r.returncode == 1 and "start-up check" in r.stderr.decode(errors="replace"):
        ok("the post-link check refuses a --direct image whose entry point is not the check")
    else:
        bad("the post-link check of a --direct image without the check", r.stderr.decode(errors="replace")[:300])

    print("%d passed, %d failed, %d skipped" % (len(passed), len(failed), len(skipped)))
    return 1 if failed else 0


sys.exit(main())
