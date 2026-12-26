#!/usr/bin/env python3
"""A heap for each actor in the native runtime (concurrency step N2).

The heaps are used here without the rest of the actor runtime (tests/native/actors.py runs that): a
runtime with a self-check is linked into a program without actors. It fills and collects two actors' heaps and the program's own in turn, and every object
must keep what it held. Then each of a few faults put into the runtime must be noticed (MUTANTS), and
a program with the runtime as it is must contain none of this.

Usage: actor_heaps.py ROOT capstanc WORK
"""

import os
import resource
import subprocess
import sys

CHECK = r"""
List<string> rt_check_fill(string name, int n) {
    List<string> l = new List<string>();
    for (int i = 0; i < n; i += 1) { l.push(name + int_to_str(i)); }
    return l;
}

// Changes some of it, and leaves garbage.
void rt_check_change(List<string> l, string name, int round) {
    for (int i = round % 7; i < l.len(); i += 7) { l[i] = name + int_to_str(i); }
    for (int i = 0; i < 40; i += 1) { rt_check_fill("garbage", 30); }
}

void rt_check_same(List<string> l, string name, int n, int status) {
    if (l.len() != n) { rt_exit(status, 0); }
    for (int i = 0; i < n; i += 1) {
        if (l[i] != name + int_to_str(i)) { rt_exit(status, 0); }
    }
}

int rt_check_new(int limit) {
    int h = rt_actor_heap_new(limit);
    if (h == 0) { rt_exit(41, 0); }
    return h;
}

void rt_actor_check() {
    string mode = "";
    if (let m = rt_env("HEAPS")) { mode = m; }
    rt_actor_start();
    int program = rt_area_word(rt_word(RT_D_ACTORS) + RT_A_PROGRAM);
    List<string> own = rt_check_fill("own", 500);
    if (rt_actor_heap_new(281474976710657) != 0 || rt_actor_heap_new(-1) != 0) { rt_exit(42, 0); }
    int a = rt_check_new(1048576);
    int b = rt_check_new(700001);
    rt_actor_heap_use(a);
    // The first object of a heap: a root of it, as an actor's fields are.
    int root_a = rt_word(RT_D_HEAP_BASE) + 16;
    List<string> in_a = rt_check_fill("a", 900);
    rt_actor_heap_use(b);
    int root_b = rt_word(RT_D_HEAP_BASE) + 16;
    List<string> in_b = rt_check_fill("b", 400);
    if (mode == "over") {
        while (true) { in_b.push(rt_check_fill("more", 100)[99]); }
    }
    for (int round = 0; round < 60; round += 1) {
        rt_check_change(in_b, "b", round);
        rt_actor_heap_rest(root_b, round % 16 == 5);
        rt_actor_heap_use(a);
        rt_check_change(in_a, "a", round);
        rt_actor_heap_rest(root_a, false);
        rt_check_same(in_b, "b", 400, 43);
        rt_actor_heap_use(program);
        rt_check_change(own, "own", round);
        rt_check_same(in_a, "a", 900, 44);
        // An actor that comes and goes, whose heap nothing keeps in the end.
        int c = rt_check_new(262144);
        rt_actor_heap_use(c);
        rt_check_same(rt_check_fill("c", 50), "c", 50, 45);
        rt_actor_heap_rest(0, true);
        if (rt_word(RT_D_LIVE) != 0) { rt_exit(46, 0); }
        rt_actor_heap_use(b);
        rt_actor_heap_end(c);
        rt_check_same(own, "own", 500, 47);
    }
    if (mode == "current") { rt_actor_heap_end(b); }
    rt_actor_heap_use(program);
    if (mode == "ended") { rt_actor_heap_end(a); rt_actor_heap_use(a); }
    rt_actor_heap_end(a);
    if (mode == "twice") { rt_actor_heap_end(a); }
    int before = rt_word(RT_D_FULL_TOTAL);
    rt_actor_heap_end(b);
    rt_actor_heap_totals();
    if (rt_word(RT_D_FULL_TOTAL) - before < 4) { rt_exit(48, 0); }
    rt_check_same(own, "own", 500, 49);
    // The records of the heaps that ended serve again.
    int area = rt_word(RT_D_ACTORS);
    int next = rt_area_word(area + RT_A_NEXT);
    if (next > area + 8192 || rt_check_new(4096) == 0 || rt_area_word(area + RT_A_NEXT) != next) { rt_exit(50, 0); }
}
"""
# CAPSTAN_GC_VERIFY never uses memory again, so it needs far more than these limits.
WAYS = ({}, {"CAPSTAN_GC_STRESS": "50"}, {"CAPSTAN_GC_GEN": "0"}, {"CAPSTAN_GC_GEN_VERIFY": "1", "CAPSTAN_GC_STRESS": "40"})
STOPS = (
    ("over", "an actor needs more memory than its heap limit [CWE-400"),
    ("current", "a heap in use has ended"),
    ("twice", "a heap that has ended has ended again"),
    ("ended", "a heap that has ended taken into use"),
)
MUTANTS = (
    ("a heap keeps another's mark stack", "    if (i < 71) { return RT_D_HEAP_BASE", "    if (i == 70) { return RT_D_STRESS_COUNT; }\n    if (i < 71) { return RT_D_HEAP_BASE"),
    ("a heap keeps another's free lists", "    if (i < 71) { return RT_D_HEAP_BASE", "    if (i > 9 && i < 60) { return RT_D_STRESS_COUNT; }\n    if (i < 71) { return RT_D_HEAP_BASE"),
    ("an actor's fields are no root", "    rt_mark_word(rt_word(RT_D_ROOT), stack);", ""),
    ("a heap's bitmap is too short", "    int bits = ((size + RT_PANIC_RESERVE) / 64 + 4103) & ~4095;", "    int bits = 0;"),
    ("a record is not wiped", "    rt_actor_wipe(r, wrapping_shl(1, rt_actor_record_size(r)));", ""),
)
PROGRAM = 'int main() {\n    println("done");\n    return 0;\n}\n'


def write(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def build(capstanc, rt, src, out):
    r = subprocess.run([capstanc, "native", "-o", out, "--rt", rt, src], capture_output=True, text=True, check=False)
    if r.returncode == 0:
        os.chmod(out, 0o700)
    return r.returncode, r.stdout + r.stderr


def run(exe, env):
    r = subprocess.run([exe], capture_output=True, text=True, check=False, timeout=120, env={**os.environ, **env})
    return r.returncode, r.stdout, r.stderr


def misused(exe):
    """The first misuse that is not stopped as it must be, or nothing."""
    for mode, message in STOPS:
        status, _, err = run(exe, {"HEAPS": mode})
        if status != 101 or message not in err:
            return f"{mode}: status {status}, expected 101 and {message!r}: {err[:300]!r}"
    return ""


def noticed(exe):
    """Whether a check fails with this broken runtime. One that does not end is noticed: without the fault, the same checks have just ended."""
    try:
        return any(run(exe, env)[0] != 0 for env in WAYS) or bool(misused(exe))
    except subprocess.TimeoutExpired:
        return True


def main():
    # A broken runtime crashes, with some 80 GB of address space reserved. No core dump: a system that hands
    # the dump to a program (Ubuntu does) writes all of it out, for minutes. 1 is the limit that stops that too.
    resource.setrlimit(resource.RLIMIT_CORE, (1, 1))
    root, capstanc, work = sys.argv[1:4]
    os.makedirs(work, exist_ok=True)
    with open(os.path.join(root, "lib", "native", "rt.cap"), encoding="utf-8") as f:
        plain = f.read()
    start = "void rt_main_status(int code, int loc) {\n"
    if plain.count(start) != 1:
        return "rt_main_status is not where the self-check is put"
    checking = plain.replace(start, CHECK + start + "    rt_actor_check();\n")
    src = write(os.path.join(work, "prog.cap"), PROGRAM)
    exe = os.path.join(work, "checked")
    status, text = build(capstanc, write(os.path.join(work, "checking.cap"), checking), src, exe)
    if status:
        return f"does not build\n{text[:2000]}"
    for env in WAYS:
        status, out, err = run(exe, env)
        if (status, out) != (0, "done\n"):
            return f"with {env}: status {status} (41 to 50: the check that failed), {out!r} {err[:300]!r}"
    wrong = misused(exe)
    if wrong:
        return wrong
    for what, old, new in MUTANTS:
        if checking.count(old) != 1:
            return f"the fault '{what}' no longer fits the runtime"
        bad = os.path.join(work, "mutant")
        status, text = build(capstanc, write(os.path.join(work, "mutant.cap"), checking.replace(old, new)), src, bad)
        if status:
            return f"the fault '{what}' does not build\n{text[:2000]}"
        if not noticed(bad):
            return f"nothing noticed that {what}"
    # What an ordinary program contains: none of it, so only the runtime's other functions change its size.
    names = [os.path.join(work, name) for name in ("as_it_is", "without")]
    first, last = plain.index("// INTRINSIC: n bytes of new memory"), plain.index("// ---- validators: the only ways out")
    needed = plain[plain.index("// A word of the area.\n"):plain.index("void rt_actor_set(")]
    for name, text in zip(names, (plain, plain[:first] + needed + plain[last:])):
        status, errors = build(capstanc, write(name + ".cap", text), src, name)
        if status:
            return f"{name}: does not build\n{errors[:2000]}"
    sizes = [os.path.getsize(name) for name in names]
    if sizes[0] != sizes[1]:
        return f"a program without actors contains the actor runtime: {sizes[0]} bytes, {sizes[1]} without it"
    print(f"actor heaps: 3 heaps and 60 short-lived ones, filled and collected in turn {len(WAYS)} ways; "
          f"{len(STOPS)} misuses stopped; {len(MUTANTS)} faults in the runtime noticed; none of it in a program without actors")
    return 0


if __name__ == "__main__":
    sys.exit(main())
