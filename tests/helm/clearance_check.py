#!/usr/bin/env python3
"""Check the reading of the Mine Clearance module that its proof relies on: run the module, and hold what
each request did against the cases lib/hol/clearance_ops.cap gives for it.

tests/helm/clearance_trace.cap makes random finds, arms and requests, and prints what became of each find.
It runs beside a copy of kernel/robot in which the module's state is not opaque. For each request and each
find this works out, from the generated terms alone, whether some case of that operation takes the find
from what it was to what it is. It is a test: it can show the reading wrong, not prove it right.

usage: clearance_check.py ROOT WORK      WORK is a new directory
"""
import collections
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_ops import strings  # noqa: E402

FIELDS = ["Find_dealt", "Find_away", "Find_leaving", "Find_read", "Find_complete", "Find_x", "Find_z"]
VALUES = {"NO": 0, "YES": 1, "OUT_Nothing": 0, "OUT_Started": 1, "OUT_Moved": 2}
FILES = ["clearing_arm.cap", "clearing_reach.cap", "mine_clearance.cap", "motion_gate.cap"]
SPOILED_AT_LEAST = 20
# What each operation must be seen to do: the letters are the flags that changed, and 1 a start, 2 an order.
SEEN = """clearance_tick clearance_stop clearance_people clearance_sense clearance_mark clearance_output clearance_reset
clearance_reset:1 clearance_command clearance_command:2 clearance_command:2:away clearance_command:2:leaving
clearance_hand_over clearance_hand_over:complete clearance_read_next clearance_read_next:read clearance_dealt_with
clearance_dealt_with:dealt"""


def parts(text):
    """The parts of a case, (a) /\\ (b) /\\ ..., without the brackets round it."""
    out, depth, start, text = [], 0, 0, text[1:-1]
    for i, c in enumerate(text):
        depth += (c == "(") - (c == ")")
        if depth == 0 and text.startswith(" /\\ ", i):
            out.append(text[start:i])
            start = i + 4
    out.append(text[start:])
    return [p[1:-1] if p.startswith("(") else p for p in out]


def says(part, env):
    if part.startswith("~"):
        inner = part[1:]
        return not says(inner[1:-1] if inner.startswith("(") else inner, env)
    if part == "idle":
        return env["idle"]
    if part in ("low to", "low (k Arm_at 0)"):
        return env["low"] if part == "low to" else env["low_at"]
    if part == "close to (k Find_x 0) (k Find_z 0)":
        return env["close"]
    left, right = part.split(" = ")

    def number(word):
        m = re.fullmatch(r"([kt]) (\w+) 0", word)
        if m:
            return env[m.group(1)][m.group(2)]
        return VALUES[word] if word in VALUES else env[word]
    return number(left) == number(right)


def holds(case, env):
    return all(says(p, env) for p in case)


def spoils(op, env):
    """Changes to what became of a find that no case may allow, by name."""
    k, t = env["k"], env["t"]
    yield "moved", {**env, "t": {**t, "Find_x": t["Find_x"] + 7}}
    if not k["Find_dealt"] and op != "clearance_dealt_with":
        yield "dealt with by itself", {**env, "t": {**t, "Find_dealt": 1}}
    if k["Find_away"]:
        yield "not away after all", {**env, "t": {**t, "Find_away": 0}}
    if k["Find_complete"]:
        yield "handed over after all", {**env, "t": {**t, "Find_complete": 0}}
    if not k["Find_leaving"]:
        yield "leaving again", {**env, "t": {**t, "Find_leaving": 1}}
    if op == "clearance_command" and not k["Find_dealt"]:
        ordered = {**env, "o": 2, "t": {**k, "Arm_at": env["to"]}}
        if k["Find_away"]:
            yield "an order too near", {**ordered, "close": True}
        if not k["Find_leaving"]:
            yield "an order too low", {**ordered, "low": True}
    if op == "clearance_reset" and k["Find_complete"] and not k["Find_dealt"]:
        yield "a start while one waits", {**env, "o": 1, "t": {**k, "Arm_at": env["me"]}}
    if op == "clearance_dealt_with" and not k["Find_dealt"] and not (k["Find_read"] and env["idle"]):
        yield "dealt with too soon", {**env, "t": {**k, "Find_dealt": 1}}


def run_trace(root, work):
    os.makedirs(work)
    for name in FILES:
        shutil.copy(os.path.join(root, "kernel", "robot", name), work)
    path = os.path.join(work, "mine_clearance.cap")
    src = open(path).read()
    for old, new in (("export opaque struct Clearance {", "export struct Clearance {"), ("\nint nearest(", "\nexport int nearest(")):
        assert src.count(old) == 1, old
        src = src.replace(old, new)
    open(path, "w").write(src)
    shutil.copy(os.path.join(root, "tests", "helm", "clearance_trace.cap"), work)
    r = subprocess.run([os.path.join(root, "bin", "capstan"), "run", os.path.join(work, "clearance_trace.cap")], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    lines = r.stdout.split("\n")
    if r.returncode or lines[-2:] != ["end", ""]:
        sys.exit("the trace was cut short: " + r.stderr[-600:])
    return lines[:-2]


def main():
    root, work = sys.argv[1:]
    src = open(os.path.join(root, "lib", "hol", "clearance_ops.cap")).read()
    unquote = lambda s: s.replace("\\\\", "\\")     # noqa: E731
    assert strings(src, "clearance_fields") == FIELDS + ["Arm_at"]
    births = [parts(s) for s in strings(src, "clearance_births")]
    cases = {}
    for name, body in re.findall(r'if \(op == "(\w+)"\) \{(.*?)^    \}', src, re.S | re.M):
        cases[name] = [parts(unquote(s)) for s in re.findall(r'push\("(.*?)"\)', body)]
    places, seen, spoiled, used, asked, born = {}, collections.Counter(), collections.Counter(), set(), 0, 0
    code = lambda word: places.setdefault(word, len(places))        # noqa: E731
    for line in run_trace(root, work):
        w = line.split()
        if w[0] == "born":
            born += 1
            env = {"low_at": w[1] == "1", "k": dict(zip(FIELDS, map(int, w[2:])))}
            if sum(holds(c, env) for c in births) != 1:
                print(f"no birth allows this find: {line}")
                return 1
            continue
        op = w[1]
        k, t = dict(zip(FIELDS, map(int, w[9:16]))), dict(zip(FIELDS, map(int, w[16:23])))
        k["Arm_at"], t["Arm_at"] = code(w[6]), code(w[23])
        env = {"idle": w[2] == "1", "o": int(w[3]), "close": w[4] == "1", "low": w[5] == "1", "k": k, "t": t, "to": code(w[7]), "me": code(w[8])}
        asked += 1
        fits = [n for n, c in enumerate(cases[op]) if holds(c, env)]
        if not fits:
            print(f"no case of {op} allows what the module did: {line}")
            return 1
        used.update((op, n) for n in fits)
        seen[":".join([op] + ([w[3]] if w[3] != "0" else []))] += 1
        for f in FIELDS:
            if k[f] != t[f]:
                seen[":".join([op] + ([w[3]] if w[3] != "0" else []) + [f[5:]])] += 1
        for name, wrong in spoils(op, env):
            if any(holds(c, wrong) for c in cases[op]):
                print(f"{op}: {name} is allowed: {line}")
                return 1
            spoiled[name] += 1
    missing = [s for s in SEEN.split() if not seen[s]] + [f"case {n} of {op}" for op, cs in cases.items() for n in range(len(cs)) if (op, n) not in used]
    if missing or born < 50 or len(spoiled) != 9 or min(spoiled.values()) < SPOILED_AT_LEAST:
        print(f"the trace never shows: {', '.join(missing)}; {born} new finds; spoiled {dict(spoiled)}")
        return 1
    print(f"{asked} times, what a request to the Mine Clearance module did to a find is what the proof says; {sum(spoiled.values())} "
          f"answers and finds, spoiled in {len(spoiled)} ways, were refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
