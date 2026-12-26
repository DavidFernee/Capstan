#!/usr/bin/env python3
"""Check the reading of the motion gate that its proof relies on: run the gate, and hold what each request
did against the cases lib/hol/gate_ops.cap gives for it.

kernel/robot/motion_gate_trace.cap makes random gates and random requests, and prints the gate's power
state after each. For each request this works out, from the generated terms alone, whether some case of
that operation takes the state before to the state after with the arguments given and the answer that
came back. It is a test: it can show the reading wrong, not prove it right.

usage: gate_check.py ROOT TRACE
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_ops import Terms, spread, strings  # noqa: E402

LAST = 0x3FFFFFFFFFFFFFFF
FIELDS = ["Gate_state", "Gate_clock", "Gate_stop_began", "Gate_lowering", "Joint_speed", "Joint_torque"]
CHOICES = {"NO": 0, "YES": 1, "STATE_Off": 0, "STATE_Running": 1, "STATE_Stopping": 2, "OUT_Unpowered": 0, "OUT_Halt": 1, "OUT_Follow": 2}
OFF, RUNNING, STOPPING = 0, 1, 2
SPOILED_AT_LEAST = 15       # of each kind of change that no case may allow
KINDS = 8
CHANGERS = ("gate_grant", "gate_command", "gate_lower", "gate_take_over")      # the operations that write to joints

# What each operation must be seen to do: from which state to which, lowering before and after, and yes or
# no for the operations that may refuse.
SEEN = """
gate_tick 10>10 10>20 10>00 20>00 21>00 21>20 21>21
gate_stop 10>20 10>00 20>20 21>21
gate_people 10>10 10>20 21>21
gate_sense 10>10y 10>20y 10>20n 21>20y 21>20n 21>21y
gate_reset 00>10y 00>00n 20>10y 21>10y 20>20n 21>21n 10>10n
gate_grant 10>10y 10>10n 00>00n 20>20n
gate_release 10>10y 10>10n
gate_command 10>10y 10>10n 00>00n
gate_take_over 20>21y 10>21y 20>20n 21>21n
gate_lower 21>21y 21>21n 21>20n 21>00n
gate_output 00>00:0 10>10:1 10>10:2 20>20:1 21>21:2 21>00:0 21>20:1 20>00:0
"""


class Negative(Exception):
    """A term reads an argument that is below zero, so the case that says it does not hold."""


class GateTerms(Terms):
    """The same terms with +, which binds tighter than <=."""
    INFIX = Terms.INFIX + [("+",)]

    def __init__(self, text):
        self.t, self.i = re.findall(r"==>|<=|\\/|/\\|[\\?!~().=+]|\w+", text), 0


def parse(text):
    p = GateTerms(text)
    e = p.term()
    assert p.i == len(p.t), text
    return e


def parts(e):
    return parts(e[1]) + parts(e[2]) if e[0] == "/\\" else [e]


def value(e, env):
    kind = e[0]
    if kind == "name":
        x = e[1]
        if x in env:
            if isinstance(env[x], int) and env[x] < 0:
                raise Negative
            return env[x]
        if x in FIELDS:
            return x
        return CHOICES[x] if x in CHOICES else int(x)
    if kind == "~":
        return not value(e[1], env)
    if kind == "/\\":
        return value(e[1], env) and value(e[2], env)
    if kind == "\\/":
        return value(e[1], env) or value(e[2], env)
    if kind == "==>":
        return not value(e[1], env) or value(e[2], env)
    if kind == "=":
        return value(e[1], env) == value(e[2], env)
    if kind == "<=":
        return value(e[1], env) <= value(e[2], env)
    if kind == "+":
        return value(e[1], env) + value(e[2], env)
    if kind == "bind":
        assert e[1:3] == ("!", ["w"]), "only joints are quantified over"
        # One place past every list stands for all the places beyond: nothing is said to differ there.
        return all(value(e[3], {**env, "w": w}) for w in range(env["places"]))
    head, *args = spread(e)
    if head == ("name", "SUC"):
        return value(args[0], env) + 1
    of = value(head, env)
    v = [value(a, env) for a in args]
    cells = of[v[0]] if len(v) == 2 else of
    out = cells[v[-1]] if v[-1] < len(cells) else 0
    if out < 0:
        raise Negative
    return out


def holds(case, env):
    try:
        return all(value(p, env) for p in case)
    except Negative:
        return False


def numbers(word):
    return [int(x) for x in word.split(",")]


def spoils(op, before, after, env):
    """Changes to what the gate did that no case may allow, by name."""
    if before["Gate_state"][0] != RUNNING and op != "gate_reset":
        yield "running again", {**after, "Gate_state": [RUNNING]}, env
    if after["Gate_state"][0] == STOPPING:
        yield "a later stop", {**after, "Gate_stop_began": [after["Gate_stop_began"][0] + 7]}, env
    yield "another time", {**after, "Gate_clock": [after["Gate_clock"][0] + 7]}, env
    if op != "gate_take_over" and before["Gate_lowering"][0] == 0:
        yield "lowering", {**after, "Gate_lowering": [1]}, env
    if op not in CHANGERS:
        for field in ("Joint_speed", "Joint_torque"):
            yield "a joint's command", {**after, field: [after[field][0] + 7] + after[field][1:]}, env
    if op == "gate_output" and after["Gate_state"][0] == OFF:
        yield "power when off", after, {**env, "o": 1, "oq": 0}
    if op == "gate_output" and after["Gate_state"][0] == STOPPING and env["o"]:
        yield "more torque in a stop", after, {**env, "oq": env["oq"] + 7}
    if op == "gate_lower" and env["yes"]:
        yield "a lowering too fast", {**after, "Joint_speed": [env["ns"][0] + 1] + after["Joint_speed"][1:]}, {**env, "cs": [env["ns"][0] + 1] + env["cs"][1:]}


def main():
    root, trace = sys.argv[1:]
    src = open(os.path.join(root, "lib", "hol", "gate_ops.cap")).read()
    unquote = lambda s: s.replace("\\\\", "\\")     # noqa: E731
    assert [unquote(s) for s in re.findall(r'push\("(.*?)"\)', re.search(r"gate_fields\(\).*?^\}", src, re.S | re.M).group(0))] == FIELDS
    rules, begins = (parts(parse(strings(src, f)[0])) for f in ("gate_rules", "gate_start"))
    cases = {}
    for name, body in re.findall(r'if \(op == "(\w+)"\) \{(.*?)^    \}', src, re.S | re.M):
        cases[name] = [parts(parse(unquote(s))) for s in re.findall(r'push\("(.*?)"\)', body)]
    lines = open(trace).read().split("\n")
    assert lines[-2:] == ["end", ""], "the trace was cut short"
    seen, spoiled, asked, gates, used = collections.Counter(), collections.Counter(), 0, 0, set()
    state = limits = op = None
    for line in lines[:-2]:
        words = line.split()
        if words[0] == "gate":
            limits = {"st": int(words[1]), "ns": numbers(words[2]), "nt": numbers(words[3]), "ht": numbers(words[4]), "tm": LAST}
            limits["jn"], state = len(limits["ns"]), None
            gates += 1
            continue
        if words[0] == "op":
            op = words[1]
            env = {n: numbers(v) if n in ("cs", "ct") else int(v) for n, v in (w.split("=") for w in words[2:])}
            continue
        after = dict(zip(FIELDS, ([int(w)] if n < 4 else numbers(w) for n, w in enumerate(words[1:]))))
        if state is None:
            if not holds(rules + begins, {**limits, "k": after, "places": limits["jn"]}):
                print(f"a gate that the rules do not allow, or that starts otherwise: {limits}, {after}")
                return 1
            state = after
            continue
        asked += 1
        env = {**limits, "cs": [], "ct": [], "n": 0, "k": state, "t": after, "places": max(limits["jn"], len(env.get("cs", []))) + 1, **env}
        fits = [n for n, c in enumerate(cases[op]) if holds(c, env)]
        if not fits:
            print(f"no case of {op} allows what the gate did: {line}, from {state}, with {env}")
            return 1
        used.update((op, n) for n in fits)
        way = "{}{}>{}{}".format(*(s[f][0] for s in (state, after) for f in ("Gate_state", "Gate_lowering")))
        seen[f"{op} {way}" + ("yn"[1 - env["yes"]] if "yes" in env else f":{env['o']}" if "o" in env else "")] += 1
        if asked % 7 == 0:
            for name, wrong, given in spoils(op, state, after, env):
                if any(holds(c, {**given, "t": wrong}) for c in cases[op]):
                    print(f"{op}: {name} is allowed, from {state} to {wrong}")
                    return 1
                spoiled[name] += 1
        state = after
    want = [f"{line.split()[0]} {way}" for line in SEEN.strip().split("\n") for way in line.split()[1:]]
    missing = [w for w in want if not seen[w]]
    if missing or len(spoiled) != KINDS or min(spoiled.values()) < SPOILED_AT_LEAST:
        print(f"the trace never shows: {', '.join(missing)}; spoiled {dict(spoiled)}")
        return 1
    print(f"{asked} requests to {gates} motion gates did what the proof says they do; {sum(spoiled.values())} answers and "
          f"states, spoiled in {len(spoiled)} ways, were refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
