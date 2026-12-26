#!/usr/bin/env python3
"""The actor runtime under stress (concurrency plan, step P7).

- Every small program: the handlers do everything they could, in every order, up to a number of actions
  (differential.c), and the reference machine allows each state the runtime goes through.
- Every actor program under ThreadSanitizer with several workers, and with a collection at every allocation.
- Many seeds, with every collector check on.
- Nothing to spare: each place where the runtime sets something aside for an actor says no, once in every run,
  at each of its uses in turn. The program must go on or end as its own code decides, with nothing lost.

Usage: stress.py capstanc [--long]
"""
import concurrent.futures
import glob
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))    # python3 -I leaves it out
import running  # noqa: E402
from running import CC, FLAGS, HERE, HOST_CC, POISON, ROOT, STRESS, VERIFY  # noqa: E402

# Where something is set aside, and how it is refused.
FAULTS = (
    ("a credit", "bool some = l->free > 0;", "bool some = l->free > 0 && !cap_fault();"),
    ("part of a link", "if (credits >= 1 && credits <= l->free) {", "if (credits >= 1 && credits <= l->free && !cap_fault()) {"),
    ("part of a budget", "    if (actors <= b->actors && ", "    if (!cap_fault() && actors <= b->actors && "),
    ("a reply slot", "    if (me->waiting >= me->type->replies || ", "    if (cap_fault() || me->waiting >= me->type->replies || "),
    ("an I/O slot", "    if (me->pending >= me->type->io) ", "    if (cap_fault() || me->pending >= me->type->io) "),
    ("room for a message", "        int fits = w.too_large ? CAP_TOO_LARGE : cap_heap_promise(to->heap, w.bytes);\n        if (fits != CAP_FITS) why",
     "        int fits = w.too_large ? CAP_TOO_LARGE : cap_fault() ? CAP_HEAP_FULL : cap_heap_promise(to->heap, w.bytes);\n        if (fits != CAP_FITS) why"),
    ("room for an answer", "        fits = !w.too_large && ", "        fits = !w.too_large && !cap_fault() && "),
    ("a place for an actor", "    else if (b->actors < 1 || ", "    else if (cap_fault() || b->actors < 1 || "),
    ("room for what a file gets", "    if (room && cap_heap_promise(me->heap, room) != CAP_FITS) {\n        me->pending--;               /* its heap is collected after this handler */\n        cap_slot_free((CapReply *)reply);\n        return CAP_START_NO_ROOM;\n    }\n    CapFileJob",
     "    if (room && (cap_fault() || cap_heap_promise(me->heap, room) != CAP_FITS)) {\n        me->pending--;\n        cap_slot_free((CapReply *)reply);\n        return CAP_START_NO_ROOM;\n    }\n    CapFileJob"),
    ("room for what a file gave", "    if (f->result == CAP_FILE_TOO_LARGE || ", "    if (cap_fault() || f->result == CAP_FILE_TOO_LARGE || "),
    ("another worker", "        if (cap_worker_create(&cap_workers.thread", "        if (!cap_fault() && cap_worker_create(&cap_workers.thread"),
)
# In the runtime's place for its globals: which use is refused, and at the end how many there were.
FAULT = """
static int cap_fault_uses = 0;
static void cap_fault_report(void) { fprintf(stderr, "uses %d\\n", cap_fault_uses); }
static int cap_fault(void) {
    const char *at = getenv("CAP_FAULT_AT");
    int n = __atomic_add_fetch(&cap_fault_uses, 1, __ATOMIC_RELAXED);
    if (n == 1 && !at) atexit(cap_fault_report);
    return at && atoi(at) == n;
}
"""
FAULT_PLACE = "static CapReply cap_reply_none; "
# Programs that end for another reason than their own code. What they show is a stop, and they still must stop so.
STOPS = {"run_quota", "run_steps", "run_trap", "run_traps", "run_unanswered", "run_calls"}
# What a refusal may lead to in a program that expects none there. The next start_read_line() gets the line
# that was meant for the refused one, which may be too long. When the text of 100,000 bytes is refused, the
# one of 200,000 fits in its receiver, which has then no room left for a list.
ALLOWED = {
    "run_input": "a line of standard input is longer than start_read_line() allows",
    "run_refusals": "an actor needs more memory than its heap limit",
}


def programs():
    return sorted(os.path.basename(p)[:-len(".cap")] for p in glob.glob(os.path.join(HERE, "run_*.cap")))


def explore(replay, tmp, actions):
    driver, states = os.path.join(tmp, "every"), os.path.join(tmp, "every.states")
    status, text = running.run([HOST_CC, *FLAGS, os.path.join(HERE, "differential.c"), "-o", driver])
    if status:
        return "differential.c does not build\n" + text, ""
    with open(states, "w", encoding="utf-8") as out:
        p = subprocess.run([driver, "all", str(actions)], stdout=out, stderr=subprocess.PIPE, text=True, check=False)
    if p.returncode:
        return f"every small program: the runtime stopped\n{p.stderr}", ""
    with open(states, encoding="utf-8") as f:
        status, text = running.run([replay], stdin=f, limit=3000)
    if status:
        return f"every small program: the runtime and the machine differ\n{text}", ""
    steps = re.search(r"(\d+) steps", text).group(1)
    return "", f"every program of up to {actions} actions: {p.stderr.split()[0]} states, {steps} steps, each one the machine allows"


def ways_of(name, long):
    """The settings and builds that a program runs with: (build, settings)."""
    checked = {**VERIFY, **({} if name in running.FULL else STRESS), **({} if name in running.LIMITED else POISON)}
    for n in range(12 if long else 4):
        yield "tsan", {**VERIFY, "CAPSTAN_WORKERS": str((2, 3, 4, 8)[n % 4])}
    for n in range(12 if long else 4):
        yield "plain", {**checked, "CAPSTAN_WORKERS": str((2, 3, 4, 8)[n % 4])}
    if running.standard_input(os.path.join(HERE, name + ".cap")) is not running.OPEN:
        for seed in range(100, 1100 if long else 140):
            yield "plain", {**(checked if seed % 8 == 0 else VERIFY), "CAPSTAN_SCHED_SEED": str(seed)}


def go(tmp, name, build, env):
    path = os.path.join(HERE, name + ".cap")
    given = running.standard_input(path)
    if build == "fault" and given is running.OPEN:
        given = ""    # a refused timer leaves the program waiting for its input, which must then end
    try:
        return running.run_with([os.path.join(tmp, name + "." + build)], env, given, 120)
    except subprocess.TimeoutExpired:
        return -1, "it does not end", []


def one(tmp, name, build, env):
    path = os.path.join(HERE, name + ".cap")
    status, out, left = go(tmp, name, build, env)
    want, text = running.expected(path)
    loose = name in running.ORDERED and env.get("CAPSTAN_WORKERS", "1") != "1"
    good = "data race" not in out and out.count("check failed") <= 1
    good = good and (0 <= status < 100 and status != 66 if loose else status == want and text in out and left == running.leaves(path))
    return "" if good else f"{name} ({build}) with {env}: status {status}, expected {want}, and leaves {left}\n{out[:4000]}"


def faults(tmp, name, long, pool):
    """Refuses each use in turn; of a program with very many, some."""
    ways = [{**VERIFY, "CAPSTAN_WORKERS": "1"}]
    if running.standard_input(os.path.join(HERE, name + ".cap")) is not running.OPEN:
        ways.append({**VERIFY, "CAPSTAN_SCHED_SEED": "7"})
    ways.append({**VERIFY, "CAPSTAN_WORKERS": "4"})
    jobs = []
    for env in ways:
        uses = re.search(r"uses (\d+)", go(tmp, name, "fault", env)[1])
        n = int(uses.group(1)) if uses else 0
        step = 1 if long else max(1, n // 40)
        jobs += [{**env, "CAP_FAULT_AT": str(at)} for at in range(1, n + 1, step)]

    def refused(env):
        status, out, _ = go(tmp, name, "fault", env)
        if 0 <= status < 100 and "check failed" not in out:
            return ""
        if status == 101 and name in ALLOWED and ALLOWED[name] in out and out.count("check failed") == 1:
            return ""
        return f"{name} with {env}: status {status}\n{out[:2000]}"
    return len(jobs), [bad for bad in pool.map(refused, jobs) if bad]


def prepare(compiler, tmp, name, has_tsan):
    """Builds one program three ways: as it is, for ThreadSanitizer and with the places that refuse."""
    exe = os.path.join(tmp, name)
    status, text = running.run([compiler, "build", "--stdlib", running.STDLIB, os.path.join(HERE, name + ".cap"), "-o", exe + ".c"])
    if status:
        return f"{name}: does not build\n{text}"
    with open(exe + ".c", encoding="utf-8") as f:
        text = f.read()
    # The sanitizer's library cannot be in a program that checks how it was started.
    with open(exe + ".tsan.c", "w", encoding="utf-8") as f:
        f.write(text.replace("\nCAP_PROGRAM_ENTRY\n", "\n"))
    builds = [[CC, *FLAGS, exe + ".c", "-o", exe + ".plain"]]
    if name not in STOPS:
        builds.append([CC, "-I" + os.path.join(tmp, "fault"), *FLAGS, exe + ".c", "-o", exe + ".fault"])
    if has_tsan:
        builds.append([HOST_CC, *FLAGS, "-O1", "-g", "-fsanitize=thread", exe + ".tsan.c", "-o", exe + ".tsan"])
    for build in builds:
        status, text = running.run(build)
        if status:
            return f"{name}: does not build\n{text}"
    return ""


def main():
    compiler, long = os.path.abspath(sys.argv[1]), "--long" in sys.argv[2:]
    with open(os.path.join(ROOT, "runtime", "capstan_actors.h"), encoding="utf-8") as f:
        whole = f.read()
    for what, old, new in FAULTS:
        if whole.count(old) != 1:
            print(f"the place that sets aside {what} is in the runtime {whole.count(old)} times")
            return 1
        whole = whole.replace(old, new)
    at = whole.index("\n", whole.index(FAULT_PLACE)) + 1
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
        os.mkdir(os.path.join(tmp, "fault"))
        with open(os.path.join(tmp, "fault", "capstan_actors.h"), "w", encoding="utf-8") as f:
            f.write(whole[:at] + FAULT + whole[at:])
        with open(os.path.join(tmp, "replay.cap"), "w", encoding="utf-8") as out:
            for part in (os.path.join(ROOT, "verification", "actor_machine.cap"), os.path.join(HERE, "replay.cap")):
                with open(part, encoding="utf-8") as f:
                    out.write(f.read())
        error = running.build(compiler, os.path.join(tmp, "replay.cap"), os.path.join(tmp, "replay"))
        if error:
            print(f"replay.cap: does not build\n{error}")
            return 1
        every = pool.submit(explore, os.path.join(tmp, "replay"), tmp, 6 if long else 5)
        probe = running.run([HOST_CC, "-fsanitize=thread", "-x", "c", "-", "-o", os.path.join(tmp, "probe")], stdin=subprocess.DEVNULL)[1]
        has_tsan = "tsan" not in probe
        names = programs()
        failures = [e for e in pool.map(lambda name: prepare(compiler, tmp, name, has_tsan), names) if e]
        runs = 0
        if not failures:
            jobs = [(tmp, name, *way) for name in names for way in ways_of(name, long) if has_tsan or way[0] != "tsan"]
            runs = len(jobs)
            failures = [bad for bad in pool.map(lambda job: one(*job), jobs) if bad]
        refusals = 0
        for name in names:
            if failures or name in STOPS:
                continue
            n, bad = faults(tmp, name, long, pool)
            refusals += n
            failures += bad
        error, explored = every.result()
        if error:
            failures.append(error)
    if failures:
        print(f"{len(failures)} failures; the first:")
        print("\n".join(failures[:5]))
        return 1
    print(f"actors under stress: {explored}; {len(names)} programs in {runs} runs with seeds, collections and "
          f"{'ThreadSanitizer' if has_tsan else 'no ThreadSanitizer, which this compiler lacks'}; {refusals} runs with one thing refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
