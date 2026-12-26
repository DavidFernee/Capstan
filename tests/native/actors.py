#!/usr/bin/env python3
"""Actors in native programs (concurrency steps N3 and N4).

1. Every tests/actors/run_*.cap, built without a C compiler, ends with the status, text and files it
   names: on its own, with several seeds under the runtime's own law checks, and with a collection forced
   at every allocation and the heap checks on.
2. With the same seed, it prints and leaves what the C runtime does, and its trace is the same: the same
   handlers, sends, refusals and answers in the same order. Between them they also give each a check that the
   other's own tests make: tests/actors/running.py compares the C runtime with the reference machine.
   With 2, 4 and 16 workers instead of a seed, where the order is nobody's to say, each still ends as it says.
3. Each of a few faults put into the native runtime is noticed (MUTANTS).
4. Nothing to spare: each place where the runtime sets something aside for an actor says no, once in every run,
   at each of its uses in turn (at most 40, spread over them). The program must go on or end as its own code decides,
   with nothing lost: tests/actors/stress.py does the same in C.
5. A program without actors contains nothing of this.

Usage: actors.py ROOT capstanc WORK
"""

import concurrent.futures
import glob
import os
import re
import resource
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "actors"))
import running  # noqa: E402  (tests/actors/running.py: how these programs are run)
import stress  # noqa: E402  (tests/actors/stress.py: which of them may stop when something is refused)
from running import LIMITED, OPEN, POISON, STRESS, VERIFY  # noqa: E402

SEEDS = range(1, 17)
TRACE = {"CAPSTAN_SCHED_TRACE": "1", **VERIFY}
# One worker: what some of the programs expect holds only then, in either runtime.
ONE = {"CAPSTAN_WORKERS": "1"}
# A fault in lib/native/rt.cap, and the programs of which one must notice it.
MUTANTS = (
    ("a send spends no hop", "rt_actor_message(behaviour, me.hops - 1);", "rt_actor_message(behaviour, me.hops);", ("run_hops",)),
    ("an answer spends no hop", "    if (a.hops > 0) { return a.hops - 1; }\n    return 0;", "    return a.hops;", ("run_calls", "run_hops", "run_moves")),
    ("a released credit is lost", "        l.target.retired += 1;\n", "", ("run_many",)),
    ("a stopped actor's budget is lost", "        b.actors += 1;                      // itself\n", "", ("run_moves",)),
    ("an answer keeps its reply slot", "    if (let r = m.slot) { rt_actor_slot_free(r); }\n    if (let l = m.about)", "    if (let l = m.about)", ("run_moves",)),
    ("an actor nothing can reach stays", "a.status == RT_ACT_IDLE && empty && a.notices == 0", "a.status == RT_ACT_IDLE && empty && a.notices < 0", ("run_reach",)),
    ("a message's room is never given back", "    if (m.parcel != 0) { rt_actor_unpromise(a.heap, m.bytes); }\n", "", ("run_fill",)),
    ("an object sent twice arrives as two", "    if (hdr < 0) { return -hdr | 1; }\n", "    if (hdr < 0) { hdr = rt_area_word(w.start - hdr - 16) & ~RT_HDR_BITS; }\n", ("run_copies",)),
    ("a string that is sent stays the sender's", "    if (v < rt_word(RT_D_HEAP_BASE) + 16 || v >= rt_word(RT_D_HEAP) || w.too_large) { return v; }",
     "    if (v < rt_word(RT_D_HEAP_BASE) + 16 || v >= rt_word(RT_D_HEAP) || w.too_large) { return v; }\n    if (rt_table(rt_hword(v - 16) & ~RT_HDR_BITS) == RT_KIND_ATOMIC) { return v; }", ("run_copies",)),
    ("an actor's quota is not looked at", "    return quota != 0 && rt_word(RT_D_LIVE)", "    return quota < 0 && rt_word(RT_D_LIVE)", ("run_quota",)),
    ("timers fire in the order they start", "    return due < other || (due == other && order <", "    return due < other - other || (true && order <", ("run_timers",)),
    ("a timer needs no I/O slot", "    if (me.pending >= rt_table(me.type + RT_ACT_T_IO)) {", "    if (me.pending < 0) {", ("run_timers",)),
    ("a stopped actor's timers go on", "    rt_actor_timers_cancel(w, a);\n", "", ("run_timers",)),
    ("a stopped actor still waits for lines", "    rt_actor_lines_cancel(w, a);\n", "", ("run_input_late",)),
    ("a stopped actor's file operations are answered", "    rt_actor_files_cancel(w, a);\n", "", ("run_files",)),
    ("part of a line is given as a line", "        if (!end && !w.ended) { return false; }\n", "", ("run_input",)),
    ("an actor's file operations are done in any order", "if (rt_actor_vec_get(who, i) == f.who) { waits = true; }", "if (rt_actor_vec_get(who, i) < 0) { waits = true; }", ("run_files",)),
    ("a request left without an answer goes unnoticed", "    rt_actor_check_answered(w);\n", "", ("run_unanswered",)),
    # With several threads (step N4).
    ("the lock on the world keeps nobody out", "        if (!have) { rt_sys_futex(lock, 128, 2); }\n", "        have = true;\n", ("run_many", "run_moves")),
    ("a handler cannot claim more of its heap", "    if (claim != 0 && claim < left) {\n", "    if (claim != 0 && claim < left - left) {\n", ("run_fill",)),
    ("the worker that waits for the outside is not woken", "    rt_actor_set(w.wake_word, 1);\n", "    if (w.wake >= 0) { return; }\n    rt_actor_set(w.wake_word, 1);\n", ("run_wake",)),
    ("workers that sleep are not woken", "    rt_sys_futex(work, 129, n);\n", "", ("run_many", "run_moves")),
    ("a worker keeps an actor's heap in use", "        rt_actor_heap_use(rest);\n        w.running -= 1;\n", "        w.running -= 1;\n", ("run_many", "run_moves")),
)

# Where something is set aside, and how it is refused.
FAULTS = (
    ("a credit", "    if (l.free > 0) {\n        l.free -= 1;", "    if (l.free > 0 && !rt_actor_fault()) {\n        l.free -= 1;"),
    ("part of a link", "    if (credits >= 1 && credits <= l.free) {", "    if (credits >= 1 && credits <= l.free && !rt_actor_fault()) {"),
    ("part of a budget", " && slots <= b.slots) {", " && slots <= b.slots && !rt_actor_fault()) {"),
    ("a reply slot", "    if (me.waiting >= ", "    if (rt_actor_fault() || me.waiting >= "),
    ("an I/O slot", "    if (me.pending >= ", "    if (rt_actor_fault() || me.pending >= "),
    ("room for a message", "        if (why == 0 && !rt_actor_promise(to, bytes))", "        if (why == 0 && (rt_actor_fault() || !rt_actor_promise(to, bytes)))"),
    ("room for an answer", "    bool fits = rt_actor_pack(record, to.limit);", "    bool fits = rt_actor_pack(record, to.limit) && !rt_actor_fault();"),
    ("a place for an actor", "    } else if (b.actors < 1 || ", "    } else if (rt_actor_fault() || b.actors < 1 || "),
    ("room for what a file gets", "    if (what >= RT_ACT_F_WRITE) { room = rt_actor_block_bytes(data.len() + 9); }\n    if (room > 0 && !rt_actor_promise(me, room)) {",
     "    if (what >= RT_ACT_F_WRITE) { room = rt_actor_block_bytes(data.len() + 9); }\n    if (room > 0 && (rt_actor_fault() || !rt_actor_promise(me, room))) {"),
    ("room for what comes from outside", "    if (fits && (more <= 0 || ", "    if (fits && !rt_actor_fault() && (more <= 0 || "),
    ("the count", "    int nready;                  //", "    int uses;\n    int fault_at;\n    int nready;                  //"),
    ("the setting", "    w.outside = rt_actor_heap_own(all);\n", "    w.fault_at = fault_at;\n    w.outside = rt_actor_heap_own(all);\n"),
    ("reading it", "    int seed = rt_actor_setting(\"CAPSTAN_SCHED_SEED\");\n", "    int seed = rt_actor_setting(\"CAPSTAN_SCHED_SEED\");\n    int fault_at = rt_actor_setting(\"CAP_FAULT_AT\");\n"),
    ("the report", "    return w.status;\n", "    if (w.fault_at == 0) { rt_sys_write_err(\"uses \"); rt_actor_say_number(w.uses); }\n    return w.status;\n"),
    ("asking", "int rt_actor_random(int n) {", "bool rt_actor_fault() {\n    RtWorld w = rt_actor_world();\n    w.uses += 1;\n    return w.uses == w.fault_at;\n}\n\nint rt_actor_random(int n) {"),
)


def build_native(compiler, rt, source, out):
    status, text = running.run([compiler, "native", "-o", out, "--rt", rt, "--stdlib", running.STDLIB, source])
    if status == 0:
        os.chmod(out, 0o700)
    return text if status else ""


def shown(env):
    return " ".join(f"{k}={v}" for k, v in env.items()) or "no settings"


def ways(name, given):
    # The work of a heap that is filled on purpose is too much to repeat with a collection each time.
    stressed = {} if name in running.FULL else dict(STRESS)
    if name not in LIMITED:
        stressed.update(POISON)
    yield {}
    yield {**VERIFY, **stressed}
    # A seeded run waits for its input when the seed says that it comes, so there it must come.
    if given is not OPEN:
        yield {**VERIFY, **stressed, "CAPSTAN_SCHED_SEED": "9"}


def differs(ours, theirs):
    """Where two runs differ, in a few lines."""
    if ours[0] != theirs[0] or ours[2] != theirs[2]:
        return f"status {ours[0]} and files {ours[2]}, in C {theirs[0]} and {theirs[2]}\n{ours[1][-600:]}\nin C:\n{theirs[1][-600:]}"
    a, b = ours[1].splitlines(), theirs[1].splitlines()
    for i in range(max(len(a), len(b))):
        if a[i:i + 1] != b[i:i + 1]:
            return f"line {i + 1}: {a[max(0, i - 3):i + 3]}\nin C: {b[max(0, i - 3):i + 3]}"
    return "" if ours == theirs else "the text differs"


def check(name, path, native, in_c, seeds, limit=300):
    given, want = running.standard_input(path), running.expected(path)
    for env in ways(name, given):
        status, out, left = running.run_with([native], {**ONE, **env}, given, limit)
        if status != want[0] or want[1] not in out or left != running.leaves(path) or out.count("check failed") > 1:
            return f"{name} with {shown(env)}: status {status}, expected {want}, and leaves {left}\n{out[-3000:]}"
    for workers in running.WORKERS:
        for env in ways(name, given):
            if "CAPSTAN_SCHED_SEED" in env:
                continue
            env = {**env, "CAPSTAN_WORKERS": str(workers)}
            status, out, left = running.run_with([native], env, given, limit)
            if name in running.ORDERED and status < 100 and "check failed" not in out:
                continue
            if status != want[0] or want[1] not in out or left != running.leaves(path) or out.count("check failed") > 1:
                return f"{name} with {shown(env)}: status {status}, expected {want}, and leaves {left}\n{out[-3000:]}"
    if given is OPEN:
        return ""
    for seed in seeds:
        env = {**ONE, **TRACE, "CAPSTAN_SCHED_SEED": str(seed)}
        found = differs(running.run_with([native], env, given, limit), running.run_with([in_c], env, given))
        if found:
            return f"{name} with seed {seed}: {found}"
    return ""


def main():
    # A broken runtime crashes, with some 80 GB of address space reserved. No core dump: a system that hands
    # the dump to a program (Ubuntu does) writes all of it out, for minutes. 1 is the limit that stops that too.
    resource.setrlimit(resource.RLIMIT_CORE, (1, 1))
    root, compiler, work = (os.path.abspath(a) for a in sys.argv[1:4])
    os.makedirs(work, exist_ok=True)
    only = sys.argv[4:]
    rt = os.path.join(root, "lib", "native", "rt.cap")
    paths = {os.path.basename(p)[:-len(".cap")]: p for p in sorted(glob.glob(os.path.join(root, "tests", "actors", "run_*.cap")))}
    if only:
        paths = {n: p for n, p in paths.items() if n in only}

    def program(name):
        native, in_c = os.path.join(work, name + ".native"), os.path.join(work, name + ".c.exe")
        error = build_native(compiler, rt, paths[name], native) or running.build(compiler, paths[name], in_c)
        if error:
            return f"{name}: does not build\n{error}"
        try:
            return check(name, paths[name], native, in_c, SEEDS)
        except subprocess.TimeoutExpired as e:
            return f"{name}: does not end: {e}"

    with open(rt, encoding="utf-8") as f:
        whole = f.read()

    def broken(k):
        """Why a fault was not noticed, or nothing."""
        what, old, new, names = MUTANTS[k]
        if whole.count(old) != 1:
            return f"the fault '{what}': its text is in the runtime {whole.count(old)} times"
        changed = os.path.join(work, f"broken{k}.cap")
        with open(changed, "w", encoding="utf-8") as f:
            f.write(whole.replace(old, new))
        for name in names:
            native = os.path.join(work, f"{name}.broken{k}")
            error = build_native(compiler, changed, paths[name], native)
            if error:
                return f"the fault '{what}' does not build\n{error}"
            try:
                if check(name, paths[name], native, os.path.join(work, name + ".c.exe"), SEEDS, 10):
                    return ""
            except subprocess.TimeoutExpired:
                return ""
        return f"nothing noticed that {what}"

    with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        failures = [f for f in pool.map(program, paths) if f]
        refused = 0
        if not failures and not only:
            failures = [f for f in pool.map(broken, range(len(MUTANTS))) if f] + without(compiler, rt, work)
            refused, more = refusals(compiler, whole, work, paths, pool)
            failures += more
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors: {len(paths)} programs do what they do in C, {len(SEEDS)} orders of handlers each; {refused} refusals; {len(MUTANTS)} faults in the runtime noticed")
    return 0


def refusals(compiler, whole, work, paths, pool):
    """How many uses were refused in turn, and what went wrong."""
    for what, old, new in FAULTS:
        if whole.count(old) != 1:
            return 0, [f"the place that sets aside {what} is in the runtime {whole.count(old)} times"]
        whole = whole.replace(old, new)
    changed = os.path.join(work, "refusing.cap")
    with open(changed, "w", encoding="utf-8") as f:
        f.write(whole)
    names = [name for name in paths if name not in stress.STOPS and running.expected(paths[name])[0] < 100]

    def prepare(name):
        exe = os.path.join(work, name + ".refusing")
        error = build_native(compiler, changed, paths[name], exe)
        given = running.standard_input(paths[name])
        if given is OPEN:
            given = ""    # a refused timer leaves the program waiting for its input, which must then end
        out = "" if error else running.run_with([exe], VERIFY, given)[1]
        uses = re.search(r"uses (\d+)", out)
        if not uses:
            return [f"{name} with places that refuse: {error or out}"], []
        n = int(uses.group(1))
        return [], [(name, exe, given, at) for at in range(1, n + 1, max(1, n // 40))]

    def refused(job):
        name, exe, given, at = job
        try:
            status, out, _ = running.run_with([exe], {**VERIFY, "CAP_FAULT_AT": str(at)}, given, 60)
        except subprocess.TimeoutExpired:
            status, out = -1, "it does not end"
        if 0 <= status < 100 and "check failed" not in out:
            return ""
        if status == 101 and name in stress.ALLOWED and stress.ALLOWED[name] in out and out.count("check failed") == 1:
            return ""
        return f"{name} with use {at} refused: status {status}\n{out[:2000]}"

    failures, jobs = [], []
    for bad, more in pool.map(prepare, names):
        failures += bad
        jobs += more
    return len(jobs), failures + [bad for bad in pool.map(refused, jobs) if bad]


def without(compiler, rt, work):
    """A program without actors has none of the actor runtime: its symbol map says so."""
    source, names = os.path.join(work, "plain.cap"), os.path.join(work, "plain.map")
    with open(source, "w", encoding="utf-8") as f:
        f.write('int main() {\n    println("done");\n    return 0;\n}\n')
    status, text = running.run([compiler, "native", "-o", os.path.join(work, "plain"), "--map", names, "--rt", rt, source])
    if status:
        return [f"a program without actors does not build\n{text}"]
    with open(names, encoding="utf-8") as f:
        found = [line for line in f if "rt_actor_" in line]
    return ["a program without actors contains " + found[0]] if found else []


if __name__ == "__main__":
    sys.exit(main())
