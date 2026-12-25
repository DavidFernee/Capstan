#!/usr/bin/env python3
"""Actors that run (concurrency plan, step P4). Usage: tests/actors/running.py CAPSTANC

1. Every run_*.cap is built and run: on its own, under the runtime's own law checks with several
   scheduler seeds, and with a collection forced at every allocation and both heap checks on. The line
   `// run: STATUS [TEXT]` gives the exit status and text the error must contain.
2. The same seed gives the same trace; and not every seed gives the same one.
3. The runtime does random things (differential.c), and replay.cap checks every state it goes
   through against the reference machine, verification/actor_machine.cap. With one rule of the
   runtime broken (MUTANTS), it must find a state the machine does not allow.
"""

import concurrent.futures
import glob
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CC = os.environ.get("CC", os.path.join(ROOT, "tools", "capstan-cc"))
HOST_CC = os.environ.get("HOST_CC", "cc")
FLAGS = ["-O2", "-std=gnu11", "-w", "-I" + os.path.join(ROOT, "runtime")]
SEEDS = range(1, 9)
VERIFY = {"CAPSTAN_SCHED_VERIFY": "1"}
STRESS = {"CAPSTAN_GC_STRESS": "1", "CAPSTAN_GC_GEN_VERIFY": "1"}
# Freed memory is poisoned and never used again, so a program that depends on its heap limit fails.
POISON = {"CAPSTAN_GC_VERIFY": "1"}
LIMITED = ("run_quota", "run_refusals")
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
# The same for timers, which the machine does not have: run_timers.cap must notice.
TIMER_MUTANTS = (
    ("timers fire in the order they start", "return a->due < b->due || (a->due == b->due && a->order < b->order);", "return a->order < b->order;"),
    ("of two timers due together the last fires first", "a->due == b->due && a->order < b->order", "a->due == b->due && a->order > b->order"),
    ("a timer needs no I/O slot", "me->pending >= me->type->io", "0"),
    ("a stopped actor's timers go on", "    cap_timers_cancel(a);\n", ""),
    ("a timer fires at once", "CapTimer t = {now + ms,", "CapTimer t = {now,"),
    ("a program ends with a timer running", "    if (!cap_ntimers) return cap_ready_first != NULL;\n", "    if (!cap_ready_first) return 0;\n"),
)


def run(args, env=None, stdin=None):
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, check=False,
                       timeout=300, env={**os.environ, "CAPSTAN_TEST_TOKEN": "open sesame", **(env or {})}, stdin=stdin)
    return p.returncode, p.stdout


def build(compiler, source, out):
    status, text = run([compiler, "build", source, "-o", out + ".c"])
    if status == 0:
        status, text = run([CC, *FLAGS, out + ".c", "-o", out])
    return text if status else ""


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
    stressed = {} if name == "run_quota" else dict(STRESS)
    if name not in LIMITED:
        stressed.update(POISON)
    ways = [{}, {**VERIFY, **stressed}]
    ways += [{**VERIFY, "CAPSTAN_SCHED_SEED": str(seed)} for seed in SEEDS]
    ways.append({**VERIFY, **stressed, "CAPSTAN_SCHED_SEED": "9"})
    for env in ways:
        status, out = run([exe], env)
        if status != want or text not in out:
            failures.append(f"{name} with {env}: status {status}, expected {want}\n{out}")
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


def check_timers(compiler, tmp):
    """run_timers.cap notices every broken runtime, and without a seed it takes real time."""
    out = os.path.join(tmp, "timers")
    error = build(compiler, os.path.join(HERE, "run_timers.cap"), out)
    if error:
        return [f"run_timers.cap: does not build\n{error}"]
    failures = []
    start = time.monotonic()
    status, text = run([out])
    if status or time.monotonic() - start < 0.02:
        failures.append(f"run_timers.cap: status {status}, or it did not wait for its timers\n{text}")
    with open(os.path.join(ROOT, "runtime", "capstan_actors.h"), encoding="utf-8") as f:
        whole = f.read()
    for i, (what, old, new) in enumerate(TIMER_MUTANTS):
        if whole.count(old) != 1:
            failures.append(f"mutant '{what}': its text is in the runtime {whole.count(old)} times")
            continue
        broken = os.path.join(tmp, f"broken_timers{i}")
        os.mkdir(broken)
        with open(os.path.join(broken, "capstan_actors.h"), "w", encoding="utf-8") as f:
            f.write(whole.replace(old, new))
        status, text = run([CC, "-I" + broken, *FLAGS, out + ".c", "-o", out + str(i)])
        if status:
            failures.append(f"mutant '{what}' does not build\n{text}")
        elif not any(run([out + str(i)], {**VERIFY, "CAPSTAN_SCHED_SEED": str(seed)})[0] for seed in SEEDS):
            failures.append(f"with '{what}', run_timers.cap still passes")
    return failures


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


def main():
    compiler = sys.argv[1]
    programs = sorted(glob.glob(os.path.join(HERE, "run_*.cap")))
    with tempfile.TemporaryDirectory() as tmp:
        with concurrent.futures.ThreadPoolExecutor(os.cpu_count()) as pool:
            machine = pool.submit(check_machine, compiler, tmp)
            timers = pool.submit(check_timers, compiler, tmp)
            failures = [f for found in pool.map(lambda p: check_program(compiler, p, tmp), programs) for f in found]
            different, compared = machine.result()
        failures += different + timers.result()
        if not failures:
            failures += check_seeds(tmp)
    if failures:
        print("\n".join(failures))
        return 1
    print(f"actors: {len(programs)} programs run as expected, with {len(SEEDS) + 1} seeds each; {compared}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
