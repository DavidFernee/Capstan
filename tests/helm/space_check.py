#!/usr/bin/env python3
"""Check the reading of kernel/helm/space.cap that its proofs rely on: hold what `spaces_safe` answered
of real memory maps, and of the same maps spoiled in one or two places, against SPACES_SAFE of
lib/hol/space_check.cap, worked out from the generated terms alone. What the bits of an entry are is
written again here, and WRITES and RUNS are held against it.

kernel/helm/space_check_trace.cap makes the maps and prints them with the answers. This is a test: it can show
the reading wrong, not prove it right.

usage: space_check.py ROOT TRACE
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_ops import Terms, spread  # noqa: E402

FIELDS = ["kf", "ke", "ft", "tp", "pe", "me", "tf", "tn", "tk", "ni", "np", "us", "fi", "sz", "nr", "rt", "en", "ms", "mz"]
PAGE = 4096
NX, PXN, UXN, CLOSED = 1 << 63, 1 << 53, 1 << 54, 3 << 60
# by use: code, constants, data, registers, window, view. x86: present 1, writable 2, for programs 4, uncached 24.
# ARM: a page 3, for programs 64, read only 128, shared 3 << 8, used 1 << 10, its map's own 1 << 11, ordinary memory 4
LAST = {0: [5, 5 | NX, 7 | NX, 31 | NX, 7 | NX, 5 | NX],
        1: [b | 3 | 64 | 1 << 10 | 1 << 11 | PXN for b in (4 | 3 << 8 | 128, 4 | 3 << 8 | 128 | UXN, 4 | 3 << 8 | UXN, UXN, 4 | 3 << 8 | UXN, 4 | 3 << 8 | 128 | UXN)]}
LIMITS = {"es": 512, "hf": 256, "mp": 131072, "mq": 24, "mx": 1 << 28}


class Sums(Terms):
    INFIX = Terms.INFIX + [("+",)]

    def __init__(self, text):
        self.t, self.i = re.findall(r"==>|<=|\\/|/\\|[\\?!~().=+]|\w+", text), 0


def parse(text):
    p = Sums(text.replace("\\\\", "\\"))
    e = p.term()
    assert p.i == len(p.t), text
    return e


class Checks:
    """The terms of space_check.cap, made into functions of an environment."""

    def __init__(self, root):
        src = open(os.path.join(root, "lib", "hol", "space_check.cap")).read()
        self.world = re.search(r'SPACE_WORLD = "(.*?)"', src).group(1).split()
        self.uses = {n: i for i, n in enumerate(re.findall(r'out\.push\("(USE_\w+)"\)', src))}
        self.functions = {}
        for name, params, text in re.findall(r'new SpaceCheck\{name: "(\w+)", params: "(.*?)", says: "(.*?)"\}', src):
            self.functions[name] = (params.split(), self.made(parse(text)))
        for name, right in (("writes", [2, 3, 4]), ("runs", [0])):
            term = parse(re.search(rf'^export string space_{name}\(\) \{{ return "(.*)"; \}}$', src, re.M).group(1))
            says = self.made(term[3])
            assert [u for u in range(6) if says({"u": u})] == right, f"space_{name} says something else"

    def bound(self, e):
        """(!v. SUC v <= END ==> ...), or v <= END, or LOW <= v first; and the same with ? and /\\."""
        _, mark, (v,), inside = e
        assert inside[0] == {"!": "==>", "?": "/\\"}[mark], e
        within, body, low = inside[1], self.made(inside[2]), lambda env: 0
        if within[0] == "/\\":
            assert within[1][0] == "<=" and within[1][2] == ("name", v), e
            low, within = self.made(within[1][1]), within[2]
        assert within[0] == "<=" and within[1] in (("name", v), ("app", ("name", "SUC"), ("name", v))), e
        end, more = self.made(within[2]), int(within[1] == ("name", v))
        test = all if mark == "!" else any
        return lambda env: test(body({**env, v: x}) for x in range(low(env), end(env) + more))

    def made(self, e):
        if e[0] == "bind":
            return self.bound(e)
        if e[0] == "~":
            f = self.made(e[1])
            return lambda env: not f(env)
        if len(e) == 3 and e[0] != "app":
            f, g = self.made(e[1]), self.made(e[2])
            return {"/\\": lambda env: f(env) and g(env), "\\/": lambda env: f(env) or g(env), "==>": lambda env: not f(env) or g(env),
                    "=": lambda env: f(env) == g(env), "<=": lambda env: f(env) <= g(env), "+": lambda env: f(env) + g(env)}[e[0]]
        head, *args = spread(e)
        name = head[1]
        if not args:
            for known in (self.uses, {"0": 0}, LIMITS):
                if name in known:
                    return lambda env, x=known[name]: x
            return lambda env: env[name]
        if name in self.functions:
            params, f = self.functions[name]
            given = [(p, self.made(a)) for p, a in zip(params, args) if p not in self.world]
            assert len(params) == len(args) and all(a == ("name", p) for p, a in zip(params, args) if p in self.world), e
            return lambda env: f({**env, **{p: a(env) for p, a in given}})
        f = [self.made(a) for a in args]
        if len(f) == 2 and name in ("us", "fi", "sz", "en"):
            return lambda env: env[name].get((f[0](env), f[1](env)), 0)
        return {"SUC": lambda env: f[0](env) + 1,
                "pg": lambda env: (f[0](env) >> 12) & ((1 << 40) - 1),
                "lt": lambda env: f[0](env) * PAGE + (3 if env["arm"] else 7),
                "mk": lambda env: f[0](env) * PAGE + LAST[env["arm"]][f[1](env)],
                "np": lambda env: env["np"].get((f[0](env), 0), 0), "rt": lambda env: env["rt"].get((f[0](env), 0), 0)}[name]


def main():
    root, trace = sys.argv[1:]
    lines = open(trace).read().split("\n")
    assert lines[-2:] == ["end", ""], "the trace was cut short"
    c = Checks(root)
    safe = c.functions["SPACES_SAFE"][1]
    asked, told = collections.Counter(), collections.defaultdict(set)
    env, tried = {}, []

    def put(into, words):
        name, a, b, value = FIELDS[int(words[0])], int(words[1]), int(words[2]), int(words[3])
        if isinstance(into[name], dict):
            into[name] = {**into[name], (a, b): value % (1 << 64)}
        else:
            into[name] = value
        return name

    for line in lines[:-2]:
        words = line.split()
        if words[0] == "system":
            arm, table = int(words[1]), int(words[2])
            env = {f: {} if f in ("np", "us", "fi", "sz", "rt", "en") else 0 for f in FIELDS}
            env.update(arm=arm, lk=table * PAGE + (3 | CLOSED if arm else 3))
            now, tried = env, ["as it was built"]
        elif words[0] == "set":
            put(env, words[1:])
        elif words[0] == "try":
            now = dict(env)
            tried = [put(now, words[i:i + 4]) for i in range(1, len(words), 4)]
        elif words[0] == "answer":
            got, said = safe(now), words[1] == "1"
            if got != said:
                print(f"spaces_safe answered {said} and its term says {got}: {tried} changed, {line}")
                return 1
            asked[said] += 1
            if len(tried) == 1:
                told[said].add(tried[0])
        else:
            print(f"cannot read: {line}")
            return 1
    if asked[False] < 100 or asked[True] < 100 or "as it was built" not in told[True]:
        print(f"too few maps of one kind: {dict(asked)}")
        return 1
    alone = told[False] - {"as it was built"}
    print(f"the terms the proofs about memory maps are about answer as the source does: {sum(asked.values())} systems, {asked[False]} of them refused; "
          f"{len(alone)} of {len(FIELDS) - 3} things, spoiled alone, are enough to be refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
