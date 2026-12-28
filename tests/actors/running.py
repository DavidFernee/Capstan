#!/usr/bin/env python3
"""Actors that run (concurrency plan, step P4). Usage: tests/actors/running.py CAPSTANC

1. Every run_*.cap is built and run: on its own, under the runtime's own law checks with several
   scheduler seeds, and with a collection forced at every allocation and both heap checks on. The line
   `// run: STATUS [TEXT]` gives the exit status and text the error must contain, `// stdin: TEXT`
   standard input, which `open` leaves open and empty, and `// leaves: FILE...` what is then in the directory
   it ran in, where nothing was. Then, for one worker and with those collections, as the C compiler makes it
   without optimising and with the most (OTHER_WAYS): what is left on the stack differs, and must not matter.
2. The same seed gives the same trace; and not every seed gives the same one. programs with timers
   and input notice each runtime broken for them (OUTSIDE_MUTANTS).
3. The threads for files are looked at by ThreadSanitizer, and left out (THREAD_WAYS).
4. The runtime does random things (differential.c), and replay.cap checks every state it goes
   through against the reference machine, verification/actor_machine.cap. With one rule of the
   runtime broken (MUTANTS), it must find a state the machine does not allow.
"""

import concurrent.futures
import glob
import os
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
STDLIB = os.path.join(ROOT, "lib", "std")
CC = os.environ.get("CC", os.path.join(ROOT, "tools", "capstan-cc"))
HOST_CC = os.environ.get("HOST_CC", "cc")
FLAGS = ["-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime")]
OTHER_WAYS = ("-O0", "-O3")
SEEDS = range(1, 9)
VERIFY = {"CAPSTAN_SCHED_VERIFY": "1"}
STRESS = {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_GEN_VERIFY": "1"}
# Freed memory is poisoned and never used again, so a program that depends on its heap limit fails.
POISON = {"CAPSTAN_GC_VERIFY": "1"}
OPEN = object()
# These hold much in one handler: a collection at every allocation takes minutes.
FULL = ("run_fill", "run_quota")
LIMITED = ("run_fill", "run_files_limits", "run_quota", "run_refusals")
# What these expect holds when a handler ends before any other starts, as with one worker: that a mailbox
# is still full, or that an I/O slot is still in use. With more, all that can be asked is that they end.
ORDERED = ("run_files_limits", "run_moves", "run_refusals")
WORKERS = (2, 4, 16)
EPISODES = 60
# One rule each, broken by one change to runtime/capstan_actors.h.
MUTANTS = (
    ("a send spends no hop", "behaviour, me->hops - 1);", "behaviour, me->hops);"),
    ("a spawn spends no hop", "cap_message(CAP_MESSAGE_CALL, 0, me->hops - 1)", "cap_message(CAP_MESSAGE_CALL, 0, me->hops)"),
    ("an answer spends no hop", "return a->hops > 0 ? a->hops - 1 : 0;", "return a->hops;"),
    ("a released credit is lost", "        l->target->retired++;\n", ""),
    ("a stopped actor's budget is lost", "        a->budget->actors++;         /* itself */\n", ""),
    ("an actor nothing can reach stays", "            cap_actor_stop(a, 1);    /* and back on the list */\n", ""),
    ("an answer keeps its reply slot", "    if (m->slot) cap_slot_free(m->slot);\n    if (m->about)", "    if (m->about)"),
)
# The same for what comes from outside, which the machine does not have: the named program must notice.
OUTSIDE_MUTANTS = (
    ("run_timers", "timers fire in the order they start", "return a->due < b->due || (a->due == b->due && a->order < b->order);", "return a->order < b->order;"),
    ("run_timers", "of two timers due together the last fires first", "a->due == b->due && a->order < b->order", "a->due == b->due && a->order > b->order"),
    ("run_timers", "a timer needs no I/O slot", "me->pending >= me->type->io", "0"),
    ("run_timers", "a stopped actor's timers go on", "    cap_timers_cancel(a);\n", ""),
    ("run_timers", "a timer fires at once", "CapTimer t = {now + ms,", "CapTimer t = {now,"),
    ("run_timers", "a program ends with a timer running", "{ return cap_ntimers || cap_line_first || cap_filework.all || cap_nets; }", "{ return cap_nready && (cap_ntimers || cap_line_first || cap_filework.all); }"),
    ("run_input", "part of a line is given as a line", "    if (!end && !cap_in.ended) return false;\n", ""),
    ("run_input", "the last to ask gets the first line", "if (cap_line_last) cap_line_last->next = l; else cap_line_first = l;", "l->next = cap_line_first; cap_line_first = l;"),
    ("run_input_late", "a stopped actor still waits for lines", "    cap_lines_cancel(a);\n", ""),
    ("run_files", "an actor's file operations are done in any order", "waits = e->who == f->who;", "waits = 0;"),
    ("run_files", "a stopped actor's file operations are answered", "    cap_files_cancel(a);\n", ""),
    ("run_files", "a program ends with a file operation left", "{ return cap_ntimers || cap_line_first || cap_filework.all || cap_nets; }", "{ return cap_ntimers || cap_line_first; }"),
    ("run_files", "the room of written text is never given back", "        if (f->room) cap_heap_unpromise(a->heap, f->room);\n        CAP_TRACE", "        CAP_TRACE"),
    ("run_input_late", "a wait for input ignores the timers", "        if (rest && cap_ntimers && cap_timers[0].due - now < left) left = cap_timers[0].due - now;\n", ""),
)
# How the runtime is built to look at its threads: the program, what to change, and whether ThreadSanitizer
# looks. It, or a check of the runtime itself, must find what is wrong with each that is changed for it.
THREAD_DONE = "            pthread_mutex_lock(&cap_filework.lock);\n            *busy = 0;\n            cap_file_done(f);\n"
THREAD_WAYS = (
    ("run_files", "no thread can be had", "    if (cap_filework.wake[0] >= 0) return true;\n    int p[2];\n", "    return false;\n    int p[2];\n", False),
    ("run_files", "the runtime as it is", "", "", True),
    ("run_many", "the runtime as it is", "", "", True),
    ("run_timers", "the runtime as it is", "", "", True),
    ("run_handles", "the runtime as it is", "", "", True),
    ("run_copies", "the runtime as it is", "", "", True),
    ("run_files", "a thread hands in its work without the lock", THREAD_DONE, "            cap_file_done(f);\n            pthread_mutex_lock(&cap_filework.lock);\n            *busy = 0;\n", True),
    ("run_many", "a credit is given back without the lock", "    cap_lock();\n    cap_credit_return((CapLink *)credit);\n    cap_settle();\n    cap_unlock();\n", "    cap_credit_return((CapLink *)credit);\n    cap_settle();\n", True),
    ("run_many", "a message is copied after its receiver may have ended", "    if (!a->arriving) cap_actor_heap_end(a);\n", "    cap_actor_heap_end(a);\n", True),
    ("run_many", "two workers may run one actor", "    if (a->status == CAP_ACTOR_IDLE) cap_ready_add(a);\n", "    if (a->status != CAP_ACTOR_READY) cap_ready_add(a);\n", True),
)

def standard_input(path):
    """What `// stdin:` gives the program: text, a line of N bytes, or OPEN for input that never comes."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("// stdin: "):
                text = line[len("// stdin: "):].rstrip("\n")
                if text.startswith("long "):
                    return "x" * int(text[len("long "):]) + "\n"
                return OPEN if text == "open" else text.replace("\\n", "\n")
    return ""


def run_with(args, env, given, limit=300):
    """Runs args with that input, which arrives in three parts, in a new directory. Gives its status and
    output, and what it left in the directory."""
    with tempfile.TemporaryDirectory() as place:
        status, text = run_fed(args, env, given, limit, place)
        left = sorted(os.path.relpath(os.path.join(at, name), place) for at, _, names in os.walk(place) for name in names)
        return status, text, left


def run_fed(args, env, given, limit, place):
    out, into = os.pipe()
    with open(out, "rb") as end, open(into, "wb", buffering=0) as f:
        if given is OPEN:
            return run(args, env, end, limit, place)
        data = given.encode()
        f.write(data[:3])

        def rest():
            try:
                for part in (data[3:9], data[9:]):
                    time.sleep(0.01)
                    part = memoryview(part)
                    while part:    # one write to a pipe may take less than all of it
                        part = part[f.write(part):]
            except BrokenPipeError:
                pass    # the program ended without reading it
            f.close()
        writer = threading.Thread(target=rest)
        writer.start()
        try:
            return run(args, env, end, limit, place)
        finally:
            end.close()
            writer.join()


def run(args, env=None, stdin=None, limit=300, cwd=None):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False,
                       timeout=limit, cwd=cwd, env={**os.environ, "CAPSTAN_TEST_TOKEN": "open sesame", **(env or {})}, stdin=stdin)
    return p.returncode, p.stdout


def build(compiler, source, out):
    status, text = run([compiler, "build", "--stdlib", STDLIB, source, "-o", out + ".c"])
    if status == 0:
        status, text = run([CC, *FLAGS, out + ".c", "-o", out])
    return text if status else ""


def leaves(path):
    """The files that `// leaves:` says the program leaves in its directory."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("// leaves: "):
                return line[len("// leaves: "):].split()
    return []


def expected(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("// run: "):
                status, _, text = line[len("// run: "):].rstrip("\n").partition(" ")
                return int(status), text
    raise SystemExit(f"{path}: no '// run:' line")


def check_program(compiler, path, tmp):
    name = os.path.basename(path)[:-len(".cap")]
    exe = os.path.join(tmp, name)
    error = build(compiler, path, exe)
    if error:
        return [f"{name}: does not build\n{error}"]
    want, text = expected(path)
    failures = []
    # The work of a heap that is filled on purpose is too much to repeat with a collection each time.
    stressed = {} if name in FULL else dict(STRESS)
    if name not in LIMITED:
        stressed.update(POISON)
    ways = [{}, {**VERIFY, **stressed}]
    given = standard_input(path)
    # A seeded run waits for its input when the seed says that it comes, so there it must come.
    if given is not OPEN:
        ways += [{**VERIFY, "CAPSTAN_SCHED_SEED": str(seed)} for seed in SEEDS]
        ways.append({**VERIFY, **stressed, "CAPSTAN_SCHED_SEED": "9"})
    if name in ORDERED:
        ways = [{"CAPSTAN_WORKERS": "1", **env} for env in ways]
    for workers in WORKERS:
        ways += [{"CAPSTAN_WORKERS": str(workers), **env} for env in ({}, VERIFY, stressed)]
    for env in ways:
        status, out, left = run_with([exe], env, given)
        if name in ORDERED and env["CAPSTAN_WORKERS"] != "1" and status < 100 and "check failed" not in out:
            continue
        if status != want or text not in out or left != leaves(path) or out.count("check failed") > 1:
            failures.append(f"{name} with {env}: status {status}, expected {want}, and leaves {left}\n{out}")
    return failures


def check_seeds(tmp):
    exe = os.path.join(tmp, "run_moves")
    traces = []
    for seed in [1, 1, *range(2, 12)]:
        traces.append(run([exe], {"CAPSTAN_SCHED_TRACE": "1", "CAPSTAN_SCHED_SEED": str(seed)})[1])
    failures = []
    if traces[0] != traces[1]:
        failures.append("the same seed gave two different runs")
    if len(set(traces)) < 3:
        failures.append("the seed does not change the order of handlers")
    status, out = run([exe], {"CAPSTAN_SCHED_SEED": "one"})
    if status != 2 or "CAPSTAN_SCHED_SEED is not a number" not in out:
        failures.append(f"a seed that is not a number was accepted\n{out}")
    status, out = run([exe], {"CAPSTAN_WORKERS": "-1"})
    if status != 2 or "CAPSTAN_WORKERS is not a number" not in out:
        failures.append(f"a number of workers that is not a number was accepted\n{out}")
    return failures


def check_machine(compiler, tmp):
    source = os.path.join(tmp, "replay.cap")
    with open(source, "w", encoding="utf-8") as out:
        for part in (os.path.join(ROOT, "verification", "actor_machine.cap"), os.path.join(HERE, "replay.cap")):
            with open(part, encoding="utf-8") as f:
                out.write(f.read())
    replay = os.path.join(tmp, "replay")
    error = build(compiler, source, replay)
    if error:
        return [f"replay.cap: does not build\n{error}"], ""
    status, text = run_against(replay, os.path.join(ROOT, "runtime"), tmp, "whole")
    if status:
        return [f"the runtime and the reference machine differ\n{text}"], ""
    failures = []
    with open(os.path.join(ROOT, "runtime", "capstan_actors.h"), encoding="utf-8") as f:
        whole = f.read()
    for i, (what, old, new) in enumerate(MUTANTS):
        if whole.count(old) != 1:
            failures.append(f"mutant '{what}': its text is in the runtime {whole.count(old)} times")
            continue
        broken = os.path.join(tmp, f"broken{i}")
        os.mkdir(broken)
        with open(os.path.join(broken, "capstan_actors.h"), "w", encoding="utf-8") as out:
            out.write(whole.replace(old, new))
        status, found = run_against(replay, broken, tmp, f"mutant{i}")
        if status != 1:
            failures.append(f"with '{what}', no difference from the machine was found\n{found}")
    return failures, f"{text.strip()}; {len(MUTANTS)} broken runtimes found"


def check_outside(compiler, tmp):
    """Each program notices the runtimes broken for it, and without a seed timers take real time."""
    failures, sources = [], {}
    for name in sorted({m[0] for m in OUTSIDE_MUTANTS}):
        sources[name] = os.path.join(tmp, "outside_" + name)
        error = build(compiler, os.path.join(HERE, name + ".cap"), sources[name])
        if error:
            return [f"{name}: does not build\n{error}"]
    start = time.monotonic()
    status, text = run([sources["run_timers"]])
    if status or time.monotonic() - start < 0.02:
        failures.append(f"run_timers: status {status}, or it did not wait for its timers\n{text}")
    with open(os.path.join(ROOT, "runtime", "capstan_actors.h"), encoding="utf-8") as f:
        whole = f.read()
    for i, (name, what, old, new) in enumerate(OUTSIDE_MUTANTS):
        if whole.count(old) != 1:
            failures.append(f"mutant '{what}': its text is in the runtime {whole.count(old)} times")
            continue
        include, exe = os.path.join(tmp, f"broken_outside{i}"), sources[name] + str(i)
        os.mkdir(include)
        with open(os.path.join(include, "capstan_actors.h"), "w", encoding="utf-8") as f:
            f.write(whole.replace(old, new))
        status, text = run([CC, "-I" + include, *FLAGS, sources[name] + ".c", "-o", exe])
        if status:
            failures.append(f"mutant '{what}' does not build\n{text}")
            continue
        given = standard_input(os.path.join(HERE, name + ".cap"))
        ways = [{}] if given is OPEN else [{"CAPSTAN_SCHED_SEED": str(seed)} for seed in SEEDS] + [{}]
        if not any(notices(exe, {**VERIFY, **way}, given, leaves(os.path.join(HERE, name + ".cap"))) for way in ways):
            failures.append(f"with '{what}', {name} still passes")
    return failures


def check_threads(compiler, tmp, pool):
    """Without threads for files, as when none can be had, the scheduler does their work. With them, and with
    several workers, nothing is shared without a lock as ThreadSanitizer sees it, if the C compiler has it."""
    names = sorted({way[0] for way in THREAD_WAYS})
    # The sanitizer's library cannot be in a program that checks how it was started.
    entry = "\nCAP_PROGRAM_ENTRY\n"
    for name in names:
        exe = os.path.join(tmp, "threads_" + name)
        error = build(compiler, os.path.join(HERE, name + ".cap"), exe)
        if error:
            return [f"{name}: does not build\n{error}"]
        with open(exe + ".c", encoding="utf-8") as f:
            text = f.read()
        if text.count(entry) != 1:
            return ["check_threads: what it changes is not in the program once"]
        with open(exe + ".c", "w", encoding="utf-8") as f:
            f.write(text.replace(entry, "\n"))
    tsan = ["-O1", "-g", "-fsanitize=thread"]
    has_tsan = run([HOST_CC, *tsan, "-x", "c", "-", "-o", os.path.join(tmp, "threads")], stdin=subprocess.DEVNULL)[1].find("tsan") < 0
    ways = [way for way in THREAD_WAYS if has_tsan or not way[4]]
    return [f for found in pool.map(lambda i: check_way(i, ways[i], tmp, tsan), range(len(ways))) for f in found]


def check_way(i, way, tmp, tsan):
    name, what, old, new, sanitized = way
    with open(os.path.join(ROOT, "runtime", "capstan_actors.h"), encoding="utf-8") as f:
        whole = f.read()
    if old and whole.count(old) != 1:
        return [f"threads: '{what}': its text is in the runtime {whole.count(old)} times"]
    include, exe = os.path.join(tmp, f"threads{i}"), os.path.join(tmp, f"threads_{i}")
    os.mkdir(include)
    with open(os.path.join(include, "capstan_actors.h"), "w", encoding="utf-8") as f:
        f.write(whole.replace(old, new) if old else whole)
    status, text = run([HOST_CC, "-I" + include, *FLAGS, *(tsan if sanitized else []), os.path.join(tmp, "threads_" + name + ".c"), "-o", exe])
    if status:
        return [f"threads: '{what}' does not build\n{text}"]
    path = os.path.join(HERE, name + ".cap")
    # A race that a fault makes possible need not happen in a run, less so on a busy computer.
    for turn in range(60 if sanitized and old else 10):
        try:
            status, text, left = run_with([exe], {**VERIFY, "CAPSTAN_WORKERS": str(2 + turn % 3)}, standard_input(path), 60 if old else 300)
        except subprocess.TimeoutExpired:      # as in notices(): a broken runtime may never end
            status, text, left = "none: it did not end", "", []
        good = status == 0 and "data race" not in text and left == leaves(path)
        if not good:
            break
    if good != (sanitized and old != ""):
        return []
    return [f"threads: {name}, '{what}': status {status}, leaves {left}\n{text}"]


def notices(exe, env, given, files):
    """Whether a broken runtime makes the program fail, leave other files, or never end."""
    try:
        status, _, left = run_with([exe], env, given, 5)
        return status != 0 or left != files
    except subprocess.TimeoutExpired:
        return True


def run_against(replay, include, tmp, name):
    """The machine's word on every state of the random programs, with the runtime in `include`."""
    driver, states = os.path.join(tmp, name), os.path.join(tmp, name + ".states")
    status, text = run([HOST_CC, "-I" + include, *FLAGS, os.path.join(HERE, "differential.c"), "-o", driver])
    if status:
        return 2, "differential.c does not build\n" + text
    with open(states, "w", encoding="utf-8") as out:
        # The runtime's own checks may stop a broken one first: the states up to then are enough.
        p = subprocess.run([driver, "1", str(EPISODES)], stdout=out, stderr=subprocess.PIPE, text=True, check=False,
                           timeout=300)
    with open(states, encoding="utf-8") as f:
        status, text = run([replay], stdin=f)
    if p.returncode and name == "whole":
        return 2, p.stderr + text
    return status, text


def check_ways(compiler, path, tmp):
    name = os.path.basename(path)[:-4]
    failures = []
    for way in OTHER_WAYS if name not in FULL else ():
        exe = os.path.join(tmp, name + way)
        status, text = run([compiler, "build", "--stdlib", STDLIB, path, "-o", exe + ".c"])
        if status == 0:
            status, text = run([CC, *FLAGS, way, exe + ".c", "-o", exe])
        if status:
            failures.append(f"{name} {way}: does not build\n{text}")
            continue
        want, words = expected(path)
        status, text, left = run_with([exe], {**VERIFY, **STRESS, "CAPSTAN_WORKERS": "1"}, standard_input(path))
        if status != want or words not in text or left != leaves(path):
            failures.append(f"{name} {way}: status {status}, expected {want}, and leaves {left}\n{text}")
    return failures


def main():
    compiler = sys.argv[1]
    programs = sorted(glob.glob(os.path.join(HERE, "run_*.cap")))
    with tempfile.TemporaryDirectory() as tmp:
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            machine = pool.submit(check_machine, compiler, tmp)
            outside = pool.submit(check_outside, compiler, tmp)
            failures = [f for found in pool.map(lambda p: check_program(compiler, p, tmp), programs) for f in found]
            failures += [f for found in pool.map(lambda p: check_ways(compiler, p, tmp), programs) for f in found]
            failures += check_threads(compiler, tmp, pool)
            different, compared = machine.result()
        failures += different + outside.result()
        if not failures:
            failures += check_seeds(tmp)
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors: {len(programs)} programs run as expected, with {len(SEEDS) + 1} seeds and up to {max(WORKERS)} workers each; {compared}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
