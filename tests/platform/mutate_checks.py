"""Every ASLR and DEP check has a test that fails without it (runtime/capstan_platform.h).

Each mutation below removes one check from a copy of the C runtime's platform header. The
harness tests/platform/test_platform.c, built against the copy, must then fail; built against
the unchanged header it must pass. A mutation that no longer applies (the text it removes has
changed) fails this test too, so the list is kept in step with the header.

Usage: python3 -I tests/platform/mutate_checks.py ROOT CC WORKDIR
"""
import os, shutil, subprocess, sys

ROOT, CC, WORK = sys.argv[1:4]
HEADER = os.path.join(ROOT, "runtime", "capstan_platform.h")
HARNESS = os.path.join(ROOT, "tests", "platform", "test_platform.c")

# (name, text in the header, replacement): each replacement removes one check.
LINUX = [
    ("randomize_va_space must be exactly 2",
     "if ((len == 1 || (len == 2 && buf[1] == '\\n')) && buf[0] == '2') return true;", "return true;"),
    ("a W+X line in /proc/self/maps", "            if (w && x) {", "            if (0 && w && x) {"),
    ("an executable [stack] line", "            if (stack && x) {", "            if (0 && stack && x) {"),
    ("a maps line whose permissions are not four characters",
     "if (st->plen != 4 || st->rlen == 0) {", "if (0) {"),
    ("an empty /proc/self/maps", "    if (st->lines == 0) {", "    if (0) {"),
    ("a maps file that ends in the middle of a line",
     "if (st->field != 0 || st->rlen || st->plen || st->in_field) {", "if (0) {"),
    ("a W+X PT_LOAD", "if (p->p_type == PT_LOAD && (p->p_flags & PF_W) && (p->p_flags & PF_X)) {", "if (0) {"),
    ("an executable PT_GNU_STACK", "            if (p->p_flags & PF_X) {", "            if (0) {"),
    ("a missing PT_GNU_STACK", "    if (!gnu_stack && !vdso) {", "    if (0) {"),
    ("an empty list of loaded objects", "    if (count == 0) {\n        cap_platform_say(why, n, \"the loaded objects cannot be listed, so none can be shown to have DEP\", NULL, NULL);",
     "    if (0) {\n        cap_platform_say(why, n, \"the loaded objects cannot be listed, so none can be shown to have DEP\", NULL, NULL);"),
    ("personality ADDR_NO_RANDOMIZE", "    if (p & CAP_ADDR_NO_RANDOMIZE) {", "    if (0) {"),
    ("personality READ_IMPLIES_EXEC", "    if (p & CAP_READ_IMPLIES_EXEC) {", "    if (0) {"),
    ("the personality allow-list", "    if (p & ~CAP_PER_ALLOWED) {", "    if (0) {"),
    ("a position-independent executable", "    if (eh.e_type != ET_DYN || !loaded || bias == 0) {", "    if (0) {"),
    ("the ELF header agreeing with AT_PHDR", "    if (at_phdr && at_phdr != (uintptr_t)(base + eh.e_phoff)) {", "    if (0) {"),
    ("no PT_INTERP in the program", "        if (ph.p_type == PT_INTERP) {", "        if (0) {"),
    ("no DT_NEEDED in the program", "                if (d.d_tag == DT_NEEDED) {", "                if (0) {"),
    ("relocation data still writable", "            if (st->relro_hi && w && lo < st->relro_hi && hi > st->relro_lo) {", "            if (0) {"),
]
# Checks of the program entry itself, shown with tests/platform/test_program.c, linked as a
# Capstan program is (tools/capstan-cc): (name, text, replacement, how the program must fail).
PROGRAM = [
    ("the program entry runs first among constructors (priority 101)",
     "__attribute__((constructor(101))) static void cap_platform_start", "__attribute__((constructor)) static void cap_platform_start",
     "setarch"),
    ("the relocation data made read-only", "    if (mprotect((void *)lo, hi - lo, PROT_READ) != 0) {", "    if (0) {", "run"),
]


def build_and_run(header_dir, out):
    b = subprocess.run([CC, "-O1", "-std=gnu11", "-w", "-fPIE", "-pie", "-I" + header_dir, HARNESS, "-o", out],
                       capture_output=True, text=True)
    if b.returncode != 0:
        return None, b.stderr[-400:]
    r = subprocess.run([out], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def main():
    if not sys.platform.startswith("linux"):
        print("platform check mutations: skipped (the mutated checks are Linux's)")
        return 0
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    fails = []
    code, out = build_and_run(os.path.join(ROOT, "runtime"), os.path.join(WORK, "unmutated"))
    if code != 0:
        print("FAIL the unmutated harness does not pass: %s" % out[-400:])
        return 1
    text = open(HEADER).read()
    for k, (name, old, new) in enumerate(LINUX):
        if text.count(old) != 1:
            fails.append("%s: the text to remove is not in the header exactly once" % name)
            continue
        d = os.path.join(WORK, "m%d" % k)
        os.makedirs(d)
        with open(os.path.join(d, "capstan_platform.h"), "w") as f:
            f.write(text.replace(old, new))
        code, out = build_and_run(d, os.path.join(d, "harness"))
        if code is None:
            fails.append("%s: the mutated harness does not build: %s" % (name, out))
        elif code == 0:
            fails.append("%s: removing it leaves tests/platform/test_platform.c passing" % name)
    program = os.path.join(ROOT, "tests", "platform", "test_program.c")
    capstan_cc = os.path.join(ROOT, "tools", "capstan-cc")
    setarch = shutil.which("setarch")
    for k, (name, old, new, how) in enumerate(PROGRAM):
        if text.count(old) != 1:
            fails.append("%s: the text to remove is not in the header exactly once" % name)
            continue
        if how == "setarch" and (not setarch or subprocess.run([setarch, os.uname().machine, "-R", "true"]).returncode):
            print("skip: %s: setarch -R is not available here" % name)
            continue
        d = os.path.join(WORK, "p%d" % k)
        os.makedirs(d)
        exe = os.path.join(d, "program")
        for header_dir in (os.path.join(ROOT, "runtime"), d):
            if header_dir == d:
                with open(os.path.join(d, "capstan_platform.h"), "w") as f:
                    f.write(text.replace(old, new))
            b = subprocess.run([capstan_cc, "-O1", "-std=gnu11", "-w", "-I" + header_dir, program, "-o", exe],
                               capture_output=True, text=True)
            if b.returncode != 0:
                fails.append("%s: the program does not build: %s" % (name, b.stderr[-300:]))
                break
            argv = [setarch, os.uname().machine, "-R", exe] if how == "setarch" else [exe]
            r = subprocess.run(argv, capture_output=True, text=True, timeout=60)
            good = (r.returncode == 104 and "constructor ran" not in r.stdout) if how == "setarch" else r.returncode == 0
            if header_dir != d and not good:
                fails.append("%s: tests/platform/test_program.c fails with the unchanged header: %s" % (name, (r.stdout + r.stderr)[-300:]))
                break
            if header_dir == d and good:
                fails.append("%s: removing it leaves tests/platform/test_program.c passing" % name)
    if fails:
        for f in fails:
            print("FAIL " + f)
        return 1
    print("platform check mutations: each of %d checks, removed, makes tests/platform/test_platform.c fail, and each of %d "
          "program-entry checks, removed, makes tests/platform/test_program.c fail" % (len(LINUX), len(PROGRAM)))
    return 0


sys.exit(main())
