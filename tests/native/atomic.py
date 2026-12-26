#!/usr/bin/env python3
"""The native backend's atomic operations (concurrency step N1).

No program can reach them: only the runtime (lib/native/rt.cap) may call them. So a runtime with a self-check is linked into a program, which must

1. compute what lib/hol/x64atomic.cap says each instruction does,
2. contain exactly the bytes that lib/hol/x64atomic_tests.cap names, each as often as it is used,

while the same program with the runtime as it is, having no actors, contains the locked ones only where
IN_EVERY_PROGRAM says, and a program that calls one itself is refused. Where objdump exists, it must read the bytes as the instructions
the theorems are about.

Usage: atomic.py ROOT capstanc WORK
"""

import os
import re
import shutil
import subprocess
import sys

CHECK = """
void rt_atomic_check() {
    int a = rt_word(RT_D_HEAP_BASE);
    int kept = rt_peek(a);
    int other = rt_peek(a + 8);
    int low = -9223372036854775807 - 1;
    rt_poke(a, 7);
    if (rt_atomic_cas(a, 7, low) != 7 || rt_peek(a) != low) { rt_exit(41, 0); }
    if (rt_atomic_cas(a, 7, 9) != low || rt_peek(a) != low) { rt_exit(42, 0); }
    if (rt_atomic_add(a, -1) != low || rt_peek(a) != 9223372036854775807) { rt_exit(43, 0); }
    if (rt_atomic_swap(a, 5) != 9223372036854775807 || rt_peek(a) != 5) { rt_exit(44, 0); }
    rt_atomic_fence();
    // The operands are worked out in order, and may themselves be such operations.
    if (rt_atomic_add(a, rt_atomic_swap(a, 6) * 10) != 6 || rt_peek(a) != 56) { rt_exit(45, 0); }
    if (rt_peek(a + 8) != other) { rt_exit(46, 0); }
    rt_poke(a, kept);
}
"""
# In CHECK.
USES = {"LOCK_CMPXCHG": 2, "LOCK_XADD": 2, "XCHG": 2, "MFENCE": 1}
# In a program without actors: Seachest's two process-wide words, which every thread may set, and the one
# routine by which the thread that reports a failure stops the others (rt_only_thread).
IN_EVERY_PROGRAM = {"LOCK_CMPXCHG": 3, "LOCK_XADD": 0}
READS = {
    "LOCK_CMPXCHG": "lock cmpxchg QWORD PTR [rdx],rcx",
    "LOCK_XADD": "lock xadd QWORD PTR [rdx],rcx",
    "XCHG": "xchg QWORD PTR [rdx],rcx",
    "MFENCE": "mfence",
}
PROGRAM = 'int main() {\n    println("done");\n    return 0;\n}\n'
OWN = "int main() {\n    return rt_atomic_add(4096, 1);\n}\n"


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def build(capstanc, rt, src, out):
    r = subprocess.run([capstanc, "native", "-o", out, "--rt", rt, src], capture_output=True, text=True, check=False)
    return r.returncode, r.stdout + r.stderr


def occurrences(path, code):
    with open(path, "rb") as f:
        return f.read().count(bytes.fromhex(code))


def objdump_reads(work, codes):
    """What objdump makes of the bytes, or None without it."""
    objdump = shutil.which("objdump")
    if not objdump:
        return None
    path = os.path.join(work, "bytes")
    with open(path, "wb") as f:
        f.write(b"".join(bytes.fromhex(code) for code in codes))
    r = subprocess.run([objdump, "-D", "-b", "binary", "-mi386:x86-64", "-Mintel", "--no-show-raw-insn", path],
                       capture_output=True, text=True, check=False)
    return [" ".join(m.split()) for m in re.findall(r"^ +[0-9a-f]+:\t(.*)$", r.stdout, re.M)]


def main():
    root, capstanc, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(root, "lib", "hol", "x64atomic_tests.cap"), encoding="utf-8") as f:
        codes = dict(re.findall(r'^const string (\w+) = "([0-9a-f]+)";$', f.read(), re.M))
    if set(codes) != set(USES):
        return f"x64atomic_tests.cap names {sorted(codes)}, expected {sorted(USES)}"
    with open(os.path.join(root, "lib", "native", "rt.cap"), encoding="utf-8") as f:
        plain = f.read()
    start = "void rt_main_status(int code, int loc) {\n"
    if plain.count(start) != 1:
        return "rt_main_status is not where the self-check is put"
    src = write(os.path.join(work, "prog.cap"), PROGRAM)
    checking = write(os.path.join(work, "checking.cap"), plain.replace(start, CHECK + start + "    rt_atomic_check();\n"))
    as_it_is = write(os.path.join(work, "rt.cap"), plain)
    for rt, name in ((checking, "checked"), (as_it_is, "plain")):
        out = os.path.join(work, name)
        status, text = build(capstanc, rt, src, out)
        if status:
            return f"{name}: does not build\n{text[:2000]}"
        os.chmod(out, 0o700)
        r = subprocess.run([out], capture_output=True, text=True, check=False, timeout=60)
        if (r.returncode, r.stdout) != (0, "done\n"):
            return f"{name}: status {r.returncode} (41 to 46: the check that failed), {r.stdout!r} {r.stderr[:300]!r}"
    for name, code in codes.items():
        # The two shorter ones may also be data.
        before = occurrences(os.path.join(work, "plain"), code)
        after = occurrences(os.path.join(work, "checked"), code)
        if after - before != USES[name] or before != IN_EVERY_PROGRAM.get(name, before):
            return f"{name}: its bytes {code} occur {before} times without the check and {after} with it, expected {IN_EVERY_PROGRAM.get(name, before)} and {USES[name]} more"
    status, text = build(capstanc, as_it_is, write(os.path.join(work, "own.cap"), OWN), os.path.join(work, "own"))
    if status == 0:
        return "a program may use rt_atomic_add"
    reads = objdump_reads(work, [codes[name] for name in USES])
    if reads is not None and reads != [READS[name] for name in USES]:
        return f"objdump reads the bytes as {reads}"
    print("atomic operations: 6 results as the theorems say, their bytes those of lib/hol/x64atomic_tests.cap"
          f"{', which objdump reads as the same instructions' if reads else ''}; a program cannot use them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
