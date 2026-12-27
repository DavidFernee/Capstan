#!/usr/bin/env python3
"""Check the reading of kernel/helm/plan.cap that its proofs rely on: hold what `starts_safely`
answered of real systems, and of the same systems spoiled in one or two places, against STARTS_SAFELY
of lib/hol/plan_check.cap, worked out from the generated terms alone.

kernel/helm/plan_trace.cap makes the systems and prints them with the answers. This is a test: it can
show the reading wrong, not prove it right.

usage: plan_check.py ROOT TRACE
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_ops import Meaning, Terms, conjuncts, parse, spread  # noqa: E402

AFTER = ["ro", "th", "dr", "rg", "ed", "bal"]       # the fields after the kernel's
SPOTS = {"ins": "slots", "inp": "pages", "ing": "programs"}


class Checks:
    """The terms of plan_check.cap, made into functions of an environment."""

    def __init__(self, root):
        self.m = Meaning(open(os.path.join(root, "lib", "hol", "kernel_ops.cap")).read(), 0)
        src = open(os.path.join(root, "lib", "hol", "plan_check.cap")).read()
        self.world = re.search(r'PLAN_WORLD = "(.*?)"', src).group(1).split()
        self.numbers = {}
        for first, kind in ((0, "Edition"), (0, "Role"), (1, "Door")):
            names = re.findall(rf'out\.push\("({kind.upper()}_\w+)"\)', src)
            self.numbers.update((n, i + first) for i, n in enumerate(names))
        self.doors = [v for n, v in self.numbers.items() if n.startswith("DOOR_")]
        self.functions = {}
        for name in ("serves", "may_use"):
            text = re.search(rf'^export string plan_{name}\(\) \{{ return "(.*)"; \}}$', src, re.M).group(1)
            self.define(name.upper(), None, text)
        for name, params, text in re.findall(r'new PlanCheck\{name: "(\w+)", params: "(.*?)", says: "(.*?)"\}', src):
            self.define(name, params.split(), text)

    def define(self, name, params, text):
        term = parse(text.replace("\\\\", "\\"))
        if params is None:
            params, term = term[2], term[3]
        self.functions[name] = (params, self.made(term))

    def places(self, e):
        """What a bound number ranges over: `PLACE w v` or `IS_DOOR v`."""
        head, *args = spread(e)
        if head == ("name", "IS_DOOR"):
            return lambda env: self.doors
        assert head == ("name", "PLACE"), e
        where, *more = spread(args[0])
        if not more:
            return lambda env, w=SPOTS[where[1]]: range(1, env[w] + 1)
        table = self.made(more[1])
        assert where == ("name", "inn") and more[0] == ("app", ("name", "k"), ("name", "Page_pages")), e
        return lambda env: range(1, (env["k"]["Page_pages"].get(table(env), 0) - 1) * env["size"] + 1)

    def bound(self, e):
        _, mark, (v,), inside = e
        if mark == "?" and inside[0] == "/\\" and spread(inside[1])[0] == ("name", "OWN_SLOT"):
            _, _, _, _, thread, number, slot = spread(inside[1])
            assert slot == ("name", v)
            thread, number, rest = self.made(thread), self.made(number), self.made(inside[2])
            return lambda env: rest({**env, v: self.own_slot(env, thread(env), number(env))})
        if mark == "!" and spread(inside[1])[0] == ("name", "has"):
            within, body = (lambda env: range(len(self.m.rights))), self.made(inside)
        else:
            assert inside[0] == {"!": "==>", "?": "/\\"}[mark], e
            within, body = self.places(inside[1]), self.made(inside[2])
        if mark == "!":
            return lambda env: all(body({**env, v: x}) for x in within(env))
        return lambda env: any(body({**env, v: x}) for x in within(env))

    def own_slot(self, env, thread, number):
        """The one slot of which OWN_SLOT holds."""
        k = env["k"]
        table = k["Page_cnode"].get(thread, 0)
        fits = [s for s in {0, self.m.slot_in(k["Page_pages"], table, number)}
                if self.m.value(self.m.own[3], {"al": None, "si": None, "k": k, "p": thread, "n": number, "s": s})]
        assert len(fits) == 1, "own_slot has one answer"
        return fits[0]

    def made(self, e):
        if e[0] == "bind":
            return self.bound(e)
        if e[0] == "~":
            f = self.made(e[1])
            return lambda env: not f(env)
        if e[0] in ("/\\", "\\/", "==>", "=", "<="):
            f, g = self.made(e[1]), self.made(e[2])
            return {"/\\": lambda env: f(env) and g(env), "\\/": lambda env: f(env) or g(env),
                    "==>": lambda env: not f(env) or g(env), "=": lambda env: f(env) == g(env),
                    "<=": lambda env: f(env) <= g(env)}[e[0]]
        head, *args = spread(e)
        name = head[1]
        if not args:
            for known in (self.numbers, {"0": 0}, {r: i for i, r in enumerate(self.m.rights)}):
                if name in known:
                    return lambda env, x=known[name]: x
            return lambda env: env[name]
        if name in self.functions:
            params, f = self.functions[name]
            given = [(p, self.made(a)) for p, a in zip(params, args) if p not in self.world]
            assert len(params) == len(args) and all(a == ("name", p) for p, a in zip(params, args) if p in self.world), e
            return lambda env: f({**env, **{p: a(env) for p, a in given}})
        if name == "k":
            field, at = args[0][1], self.made(args[1])
            assert field in self.m.fields
            return lambda env: env["k"][field].get(at(env), 0)
        f = [self.made(a) for a in args if a not in (("name", "al"), ("name", "k"))]
        return {"SUC": lambda env: f[0](env) + 1,
                "pg": lambda env: (f[0](env) - 1) // env["size"] + 1,
                "has": lambda env: bool((f[0](env) - 1) >> f[1](env) & 1),
                "ro": lambda env: env["ro"][f[0](env)], "th": lambda env: env["th"][f[0](env)], "dr": lambda env: env["dr"][f[0](env)],
                "SLOT_WORKS": lambda env: self.m.works(self.m.rounds, env["k"], f[0](env), f[0](env))}[name]

    def passes(self, env):
        return self.functions["STARTS_SAFELY"][1](env)


def main():
    root, trace = sys.argv[1:]
    lines = open(trace).read().split("\n")
    assert lines[-2:] == ["end", ""], "the trace was cut short"
    c = Checks(root)
    fields = c.m.fields + AFTER
    asked, told = collections.Counter(), collections.defaultdict(set)
    env, tried = None, []

    def put(into, words):
        """Write one field, as the terms have it: numbers one higher, but not a choice or an answer."""
        name, at, value = fields[int(words[0])], int(words[1]) + 1, int(words[2])
        if name not in ("Slot_used", "ro", "ed", "bal"):
            value += 1
        if name in ("rg", "ed", "bal"):
            into[name] = value if name != "bal" else bool(value)
        elif name in ("ro", "th", "dr"):
            into[name] = {**into[name], at: value}
        else:
            into["k"] = {**into["k"], name: {**into["k"][name], at: value}}
        return name

    for line in lines[:-2]:
        words = line.split()
        if words[0] == "system":
            pages, size, programs = (int(w) for w in words[1:])
            c.m.slots = size
            k = {f: dict.fromkeys(range(1, 1 + (pages if f.startswith("Page") else pages * size)), int(f != "Slot_used")) for f in c.m.fields}
            env = {"k": k, "size": size, "slots": pages * size, "pages": pages, "programs": programs, "rg": 1, "ed": 0, "bal": False,
                   "ro": dict.fromkeys(range(1, programs + 1), 0), "th": dict.fromkeys(range(1, programs + 1), 1), "dr": dict.fromkeys(c.doors, 1)}
            now, tried = env, ["as it started"]
        elif words[0] == "set":
            put(env, words[1:])
        elif words[0] == "try":
            now = dict(env)
            parts = [w.split() for w in line[4:].replace(" try ", "\n").split("\n")]
            tried = [put(now, w) for w in parts]
        elif words[0] == "answer":
            got, said = c.passes(now), words[1] == "1"
            if got != said:
                print(f"starts_safely answered {said} and its term says {got}: {tried} changed, {line}")
                return 1
            asked[said] += 1
            if len(tried) == 1:
                told[said].add(tried[0])
        else:
            print(f"cannot read: {line}")
            return 1
    if asked[False] < 100 or asked[True] < 100:
        print("too few systems of one kind")
        return 1
    alone = sorted(told[False] - {"as it started"})
    print(f"the terms the start's proofs are about answer as the source does: {sum(asked.values())} systems, {asked[False]} of them refused; "
          f"{len(alone)} of {len(fields)} fields, spoiled alone, are enough to be refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
