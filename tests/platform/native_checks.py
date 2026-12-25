"""The native runtime's ASLR and DEP checks on their own, and each one shown necessary.

The start-up check of lib/native/rt.cap (rt_platform_check) is built from functions that take
their input as a value: the personality, the contents of /proc/sys/kernel/randomize_va_space,
the program headers as (type, flags) lists, and the text of /proc/self/maps. A program cannot
call the runtime's functions (CWE-284), so this test builds a native program with a copy of
rt.cap in which rt_platform_check runs the vectors below instead and prints each verdict, and
compares the verdicts with the expected ones. Then each mutation removes one check from the
copy, and the vectors must then disagree: no check can be removed without this test failing.

Usage: python3 -I tests/platform/native_checks.py ROOT CAPSTANC WORKDIR
"""
import os, shutil, subprocess, sys

ROOT, CAPSTANC, WORK = sys.argv[1:4]
RT = os.path.join(ROOT, "lib", "native", "rt.cap")
CHECK = '''void rt_platform_check() {
    string why = rt_platform_problem();
    if (why != "") { rt_platform_refuse(why); }
}'''

OK_MAPS = ("00400000-00440000 r-xp 00000000 08:01 12 /tmp/prog\n"
           "10000000-10029000 rw-p 00043000 08:01 12 /tmp/prog\n"
           "7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0\n"
           "7ffd1e3a0000-7ffd1e3c1000 rw-p 00000000 00:00 0                          [stack]\n"
           "7ffd1e3fa000-7ffd1e3fc000 r-xp 00000000 00:00 0                          [vdso]\n")
# (name, Capstan expression giving "" or a reason, "" to accept or a word the reason must hold)
VECTORS = [
    ("personality 0", "rt_platform_personality_problem(0)", ""),
    ("personality UNAME26", "rt_platform_personality_problem(131072)", ""),
    ("personality unreadable", "rt_platform_personality_problem(-1)", "cannot be read"),
    ("setarch -R", "rt_platform_personality_problem(262144)", "ADDR_NO_RANDOMIZE"),
    ("setarch -X", "rt_platform_personality_problem(4194304)", "READ_IMPLIES_EXEC"),
    ("setarch -L", "rt_platform_personality_problem(2097152)", "not known"),
    ("setarch -Z", "rt_platform_personality_problem(1048576)", "not known"),
    ("setarch -3", "rt_platform_personality_problem(134217728)", "not known"),
    ("setarch -B", "rt_platform_personality_problem(8388608)", "not known"),
    ("PER_LINUX32", "rt_platform_personality_problem(8)", "not known"),
    ("va 2", 'rt_platform_va_problem("2\\n")', ""),
    ("va 2 without newline", 'rt_platform_va_problem("2")', ""),
    ("va 1", 'rt_platform_va_problem("1\\n")', "is \\\"1\\\", not 2"),
    ("va 0", 'rt_platform_va_problem("0\\n")', "not 2"),
    ("va 22", 'rt_platform_va_problem("22\\n")', "not 2"),
    ("va 2 space", 'rt_platform_va_problem("2 \\n")', "not 2"),
    ("va empty", 'rt_platform_va_problem("")', "not 2"),
    ("headers with DEP", "rt_platform_phdrs_problem(rt_t3(1, 1, 1685382481), rt_t3(5, 6, 6))", ""),
    ("headers W+X load", "rt_platform_phdrs_problem(rt_t3(1, 1, 1685382481), rt_t3(7, 6, 6))", "both writable and executable"),
    ("headers PT_DYNAMIC", "rt_platform_phdrs_problem(rt_t3(1, 2, 1685382481), rt_t3(5, 6, 6))", "would load libraries"),
    ("headers PT_INTERP", "rt_platform_phdrs_problem(rt_t3(1, 3, 1685382481), rt_t3(5, 6, 6))", "would load libraries"),
    ("headers executable stack", "rt_platform_phdrs_problem(rt_t3(1, 1, 1685382481), rt_t3(5, 6, 7))", "executable stack"),
    ("headers without PT_GNU_STACK", "rt_platform_phdrs_problem(rt_t3(1, 1, 4), rt_t3(5, 6, 4))", "no PT_GNU_STACK"),
    ("maps with DEP", "rt_platform_maps_problem(%s)", ""),
    ("maps W+X anonymous", 'rt_platform_maps_problem("7f00aa000000-7f00aa021000 rwxp 00000000 00:00 0\\n")',
     "both writable and executable at 7f00aa000000-7f00aa021000"),
    ("maps W+X file", 'rt_platform_maps_problem("00400000-00440000 rwxp 00000000 08:01 12 /tmp/prog\\n")', "(/tmp/prog)"),
    ("maps executable stack", 'rt_platform_maps_problem("7ffd1e3a0000-7ffd1e3c1000 r-xp 00000000 00:00 0 [stack]\\n")',
     "the stack is executable"),
    ("maps three permission characters", 'rt_platform_maps_problem("7f00aa000000-7f00aa021000 rwx 00000000 00:00 0\\n")',
     "cannot be parsed"),
    ("maps five permission characters", 'rt_platform_maps_problem("7f00aa000000-7f00aa021000 rw-pp 00000000 00:00 0\\n")',
     "cannot be parsed"),
    ("maps empty line", 'rt_platform_maps_problem("\\n")', "cannot be parsed"),
    ("maps empty", 'rt_platform_maps_problem("")', "is empty"),
    ("maps without final newline", 'rt_platform_maps_problem("7f00aa000000-7f00aa021000 rw-p 00000000 00:00 0")',
     "middle of a line"),
]

MUTATIONS = [
    ("personality ADDR_NO_RANDOMIZE", "    if ((p & 262144) != 0) {", "    if (false) {"),
    ("personality READ_IMPLIES_EXEC", "    if ((p & 4194304) != 0) {", "    if (false) {"),
    ("personality allow-list", "    if ((p & ~(131072 | 16777216 | 33554432 | 67108864)) != 0) {", "    if (false) {"),
    ("personality unreadable", '    if (p < 0) { return "the process\'s personality cannot be read', '    if (false) { return "the process\'s personality cannot be read'),
    ("randomize_va_space must be 2", '    if (v == "2\\n" || v == "2") { return ""; }', '    return "";'),
    ("a W+X PT_LOAD", "        if (kind == 1 && (f & 3) == 3) {", "        if (false) {"),
    ("PT_INTERP and PT_DYNAMIC", "        if (kind == 2 || kind == 3) {", "        if (false) {"),
    ("an executable PT_GNU_STACK", "            if ((f & 1) != 0) {", "            if (false) {"),
    ("a missing PT_GNU_STACK", "    if (!stack) { return \"the executable has no PT_GNU_STACK", "    if (false) { return \"the executable has no PT_GNU_STACK"),
    ("maps permissions of four characters", " || ends[1] - starts[1] != 4) {", ") {"),
    ("a W+X maps line", "    if (w && x) {", "    if (false) {"),
    ("an executable [stack]", "    if (is_stack && x) {", "    if (false) {"),
    ("maps ending in the middle of a line", "    if (rest.len() > 0) {", "    if (false) {"),
    ("an empty maps", "    if (lines == 0) {", "    if (false) {"),
]


def cap_string(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def driver():
    lines = ["List<int> rt_t3(int a, int b, int c) {",
             "    List<int> l = new List<int>();", "    l.push(a);", "    l.push(b);", "    l.push(c);",
             "    return l;", "}", "", "void rt_platform_check() {", "    List<string> out = new List<string>();"]
    for name, expr, _ in VECTORS:
        if "%s" in expr:
            expr = expr % cap_string(OK_MAPS)
        lines.append('    out.push(%s + "|" + %s);' % (cap_string(name), expr))
    lines += ['    rt_sys_write_err(join(out, "\\n") + "\\n");', "    rt_sys_exit(0);", "}"]
    return "\n".join(lines)


def verdicts(rt_text, d):
    os.makedirs(d)
    rt = os.path.join(d, "rt.cap")
    with open(rt, "w") as f:
        f.write(rt_text.replace(CHECK, driver()))
    src = os.path.join(d, "p.cap")
    with open(src, "w") as f:
        f.write("void main() { }\n")
    exe = os.path.join(d, "p")
    b = subprocess.run([CAPSTANC, "native", "-o", exe, "--rt", rt, src], capture_output=True, text=True)
    if b.returncode != 0:
        return None, "build failed: " + (b.stdout + b.stderr)[-600:]
    os.chmod(exe, 0o700)
    r = subprocess.run([exe], capture_output=True, text=True, timeout=60)
    got = {}
    for line in r.stderr.splitlines():
        if "|" in line:
            k, v = line.split("|", 1)
            got[k] = v
    return got, None


def wrong(got):
    bad = []
    for name, _, want in VECTORS:
        v = got.get(name)
        if v is None:
            bad.append("%s: no verdict" % name)
        elif want == "" and v != "":
            bad.append("%s: refused (%s)" % (name, v))
        elif want != "" and v != "" and "; to fix it, " not in v:
            bad.append("%s: the refusal does not say how to fix it (decision 12): %s" % (name, v))
        elif want != "" and (v == "" or want.replace('\\"', '"') not in v):
            bad.append("%s: %s" % (name, "accepted" if v == "" else "refused without %r: %s" % (want, v)))
    return bad


def main():
    if not sys.platform.startswith("linux") or os.uname().machine != "x86_64":
        print("native ASLR and DEP checks: skipped (the native backend targets Linux x86-64)")
        return 0
    shutil.rmtree(WORK, ignore_errors=True)
    os.makedirs(WORK)
    text = open(RT).read()
    if text.count(CHECK) != 1:
        print("FAIL rt_platform_check is not as this test expects it")
        return 1
    got, err = verdicts(text, os.path.join(WORK, "unmutated"))
    if err:
        print("FAIL " + err)
        return 1
    bad = wrong(got)
    if bad:
        for b in bad:
            print("FAIL " + b)
        return 1
    fails = []
    for k, (name, old, new) in enumerate(MUTATIONS):
        if text.count(old) != 1:
            fails.append("%s: the text to remove is not in rt.cap exactly once" % name)
            continue
        got, err = verdicts(text.replace(old, new), os.path.join(WORK, "m%d" % k))
        if err:
            fails.append("%s: %s" % (name, err))
        elif not wrong(got):
            fails.append("%s: removing it leaves every verdict right" % name)
    for f in fails:
        print("FAIL " + f)
    if fails:
        return 1
    print("native ASLR and DEP checks: %d vectors give the expected verdicts, and removing any of %d checks changes one"
          % (len(VECTORS), len(MUTATIONS)))
    return 0


sys.exit(main())
