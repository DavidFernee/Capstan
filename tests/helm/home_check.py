#!/usr/bin/env python3
"""Check the reading of kernel/helm/home.cap that its proofs rely on: hold what `home_safe` answered of maps
of the kernel's own memory, and of the same maps spoiled in one or two places, against HOME_SAFE of
lib/hol/home_check.cap, worked out from the generated terms alone. What the bits of an entry are, which table
is which and where things lie are written again here, and HOME_WRITES and HOME_RUNS are held against them.

kernel/helm/home_check_trace.cap makes the maps and prints them with the answers. This is a test: it can show
the reading wrong, not prove it right.

usage: home_check.py ROOT TRACE
"""
import collections
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kernel_ops import spread  # noqa: E402
from space_check import parse  # noqa: E402

PAGE, NX, PXN, UXN = 4096, 1 << 63, 1 << 53, 1 << 54
# by use: code, constants, data, a large page of data, one of boxes, one of a device. x86: present 1, writable 2, uncached 24, large 128.
# ARM: a page 3 or a large page 1, ordinary memory 4, read only 128, shared 3 << 8, used 1 << 10, its map's own 1 << 11
ARM = 1 << 10 | UXN
BITS = {0: [1, 1 | NX, 3 | NX, 131 | NX, 129 | NX, 155 | NX],
        1: [ARM | 3 | 4 | 3 << 8 | 128, ARM | 3 | 4 | 3 << 8 | 128 | PXN, ARM | 3 | 4 | 3 << 8 | 1 << 11 | PXN, ARM | 1 | 4 | 3 << 8 | 1 << 11 | PXN, ARM | 1 | 4 | 3 << 8 | 128 | 1 << 11 | PXN, ARM | 1 | 1 << 11 | PXN]}
LEVELS = [3, 2, 1, 2] + [1] * 7 + [4] + [3, 2] * 4 + [3] + [2] * 9
NUMBERS = {"nt": 30, "es": 512, "bl": 512, "st": 11, "sh": 0, "wl": 30 * 512, "wn": 30 * 512}
PLACES = {"bo": 512, "cs": 1024, "ce": 4096, "ga": 4100, "cx": 4101, "sg": 4102, "ls": 4103, "ds": 16384}
DEVICES = {0: {"dv": 0, "ve": 0}, 1: {"dv": 32768, "ve": 37376}}


class Checks:
    """The terms of home_check.cap, made into functions of an environment."""

    def __init__(self, root):
        src = open(os.path.join(root, "lib", "hol", "home_check.cap")).read()
        self.world = re.search(r'HOME_WORLD = "(.*?)"', src).group(1).split()
        self.uses = {n: i for i, n in enumerate(re.findall(r'out\.push\("(HOME_\w+)"\)', src))}
        self.functions = {}
        for name, params, text in re.findall(r'new SpaceCheck\{name: "(\w+)", params: "(.*?)", says: "(.*?)"\}', src):
            self.functions[name] = (params.split(), self.made(parse(text)))
        for name, right in (("writes", [2, 3, 5]), ("runs", [0])):
            term = parse(re.search(rf'^export string home_{name}\(\) \{{ return "(.*)"; \}}$', src, re.M).group(1))
            says = self.made(term[3])
            assert [u for u in range(6) if says({"u": u})] == right, f"home_{name} says something else"

    def made(self, e):
        if e[0] == "bind":
            _, mark, (v,), inside = e
            join, within, body = inside
            assert join == {"!": "==>", "?": "/\\"}[mark] and within[0] == "<=" and within[1] == ("app", ("name", "SUC"), ("name", v)), e
            end, body, test = self.made(within[2]), self.made(body), all if mark == "!" else any
            return lambda env: test(body({**env, v: x}) for x in range(end(env)))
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
            if name in self.uses or name == "0":
                return lambda env, x=self.uses.get(name, 0): x
            return lambda env: env[name]
        if name in self.functions:
            params, f = self.functions[name]
            given = [(p, self.made(a)) for p, a in zip(params, args) if p not in self.world]
            assert len(params) == len(args) and all(a == ("name", p) for p, a in zip(params, args) if p in self.world), e

            def call(env):
                values = tuple(a(env) for _, a in given)
                if not values:
                    return f(env)
                key = (name, env["arm"], env["memory"], env["de"], env["nc"]) + values         # nothing else decides it but where things are
                if key not in env["known"]:
                    env["known"][key] = f({**env, **dict(zip([p for p, _ in given], values))})
                return env["known"][key]
            return call
        f = [self.made(a) for a in args]
        return {"SUC": lambda env: f[0](env) + 1,
                "en": lambda env: env["en"].get((f[0](env), f[1](env)), 0),
                "pg": lambda env: (f[0](env) >> 12) & ((1 << 40) - 1),
                "ta": lambda env: env["memory"] + 4104 + f[0](env),
                "lv": lambda env: LEVELS[f[0](env)],
                "bx": lambda env: env["start"] + f[0](env) * env["most"] + 512,
                "md": lambda env: f[0](env) % 512,
                "lt": lambda env: f[0](env) * PAGE + 3,
                "mk": lambda env: f[0](env) * PAGE + BITS[env["arm"]][f[1](env)]}[name]


def main():
    root, trace = sys.argv[1:]
    lines = open(trace).read().split("\n")
    assert lines[-2:] == ["end", ""], "the trace was cut short"
    checks = Checks(root)
    safe = checks.functions["HOME_SAFE"][1]
    asked, holes, known = collections.Counter(), 0, {}
    env, now, kind = {}, {}, ""
    for line in lines[:-2]:
        kind, *words = line.split() if not line.startswith("answer") else (kind, line.split()[1])
        numbers = [int(w) for w in words]
        if line.startswith("map"):
            arm, memory, most, start, cores = numbers
            env = {**NUMBERS, **{n: memory + p for n, p in PLACES.items()}, "de": memory + most, **DEVICES[arm], "arm": arm, "memory": memory, "start": start, "most": most, "nc": cores, "known": known, "en": {}}
            now = env
        elif line.startswith("set"):
            table, entry, value = numbers
            env["en"][(env["memory"] + 4104 + table, entry)] = value % (1 << 64)
        elif line.startswith(("try", "hole")):
            now = {**env, "en": dict(env["en"])}
            for i in range(0, len(numbers), 3):
                now["en"][(env["memory"] + 4104 + numbers[i], numbers[i + 1])] = numbers[i + 2] % (1 << 64)
        elif line.startswith("answer"):
            got, said = safe(now), numbers[0] == 1
            if got != said:
                print(f"home_safe answered {said} and its term says {got}: {kind}, {line}")
                return 1
            if said and kind == "hole" or not said and kind == "set":
                print("a map with a hole passes" if said else "a map as the kernel makes it is refused")
                return 1
            holes += kind == "hole"
            asked[said] += 1
        else:
            print(f"cannot read: {line}")
            return 1
    if asked[False] < 200 or asked[True] < 60 or holes < 40:
        print(f"too few maps of one kind: {dict(asked)}, {holes} holes")
        return 1
    print(f"the terms the proof about the kernel's own map is about answer as the source does: {sum(asked.values())} maps, {asked[False]} of them refused, "
          f"{holes} of those with a hole made on purpose")
    return 0


if __name__ == "__main__":
    sys.exit(main())
