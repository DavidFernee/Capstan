#!/usr/bin/env python3
"""Check the reading of the kernel's source that its proofs rely on: run the kernel, and hold what each
request did against the case lib/hol/kernel_ops.cap gives for it.

kernel/helm/objects_trace.cap makes random requests and prints what each changed. For each request this
works out, from the generated terms alone, whether some case of that operation takes the state before to
the state after with the arguments given. It is a test: it can show the reading wrong, not prove it right.

usage: kernel_ops.py ROOT TRACE
"""
import collections
import os
import re
import sys

SAMPLES = 40        # changed states that are spoiled, to see that the terms refuse them


def strings(src, function):
    body = re.search(rf"^export \S+ {function}\([^)]*\) \{{(.*?)(?:^| )\}}$", src, re.S | re.M).group(1)
    return [s.replace("\\\\", "\\") for s in re.findall(r'"((?:[^"\\]|\\.)*)"', body)]


# ---- Terms, as tuples: ("name", x), ("app", f, x), ("bind", mark, names, body), and connectives

class Terms:
    INFIX = [("==>",), ("\\/",), ("/\\",), ("=", "<=")]

    def __init__(self, text):
        self.t, self.i = re.findall(r"==>|<=|\\/|/\\|[\\?!~().=]|\w+", text), 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ""

    def take(self):
        self.i += 1
        return self.t[self.i - 1]

    def term(self, level=0):
        if self.peek() in ("\\", "?", "!"):
            mark, names = self.take(), []
            while self.peek() != ".":
                names.append(self.take())
            self.take()
            return ("bind", mark, names, self.term())
        if level == len(self.INFIX):
            return self.applied()
        left = self.term(level + 1)
        if self.peek() in self.INFIX[level]:
            op = self.take()
            return (op, left, self.term(level if op not in ("=", "<=") else level + 1))
        return left

    def applied(self):
        if self.peek() == "~":
            self.take()
            return ("~", self.atom())
        f = self.atom()
        while self.peek() == "(" or re.match(r"\w", self.peek() or "."):
            f = ("app", f, self.atom())
        return f

    def atom(self):
        if self.peek() == "(":
            self.take()
            e = self.term()
            assert self.take() == ")"
            return e
        return ("name", self.take())


def parse(text):
    p = Terms(text)
    e = p.term()
    assert p.i == len(p.t), text
    return e


def spread(e):
    """A function applied to arguments, as a list."""
    args = []
    while e[0] == "app":
        args.append(e[2])
        e = e[1]
    return [e] + args[::-1]


def conjuncts(e):
    return conjuncts(e[1]) + conjuncts(e[2]) if e[0] == "/\\" else [e]


# ---- The meaning of a term in a state of the kernel, whose numbers are stored one higher

class Meaning:
    def __init__(self, src, slots):
        self.slots = slots
        self.fields = strings(src, "kernel_fields")
        self.rights = strings(src, "kernel_rights")
        self.own = parse(strings(src, "kernel_own_slot")[0])
        self.round = parse(strings(src, "kernel_works_round")[0])
        self.rounds = int(re.search(r"KERNEL_WORKS_ROUNDS = (\d+)", src).group(1))
        cases = re.search(r"^export List<string> kernel_cases.*?^\}", src, re.S | re.M).group(0)
        self.cases = {}
        for name, body in re.findall(r'if \(op == "(\w+)"\) \{(.*?)^    \}', cases, re.S | re.M):
            self.cases[name] = [parse(s.replace("\\\\", "\\")) for s in re.findall(r'push\("((?:[^"\\]|\\.)*)"\)', body)]

    def alive(self, kind, owner, reclaimed, o):
        """`alive` of objects.cap, written again: a term knows only that it reads these fields."""
        if kind.get(o, 0) == 1:
            return False
        up, nest = owner.get(o, 0), 0
        while up and nest <= 8:
            if reclaimed.get(up, 0):
                return False
            up, nest = owner.get(up, 0), nest + 1
        return not up

    def slot_in(self, pages, c, n):
        """`slot_in` of objects.cap, written again."""
        if not 1 <= n <= (pages.get(c, 0) - 1) * self.slots:
            return 0
        return (c - 1) * self.slots + n

    def value(self, e, env):
        if e[0] == "name":
            x = e[1]
            if x in env:
                return env[x]
            if x in self.fields:
                return x
            if x in self.rights:
                return self.rights.index(x)
            return {"0": 0, "NO": 0, "YES": 1}[x]
        if e[0] == "~":
            return not self.value(e[1], env)
        if e[0] == "/\\":
            return self.value(e[1], env) and self.value(e[2], env)
        if e[0] == "\\/":
            return self.value(e[1], env) or self.value(e[2], env)
        if e[0] == "==>":
            return not self.value(e[1], env) or self.value(e[2], env)
        if e[0] == "=":
            return self.value(e[1], env) == self.value(e[2], env)
        if e[0] == "bind":
            assert e[1] == "!" and e[2] == ["r"], "only rights are quantified over"
            return all(self.value(e[3], {**env, "r": r}) for r in range(len(self.rights)))
        head, *args = spread(e)
        v = [self.value(a, env) for a in args]
        name = head[1]
        if name == "SUC":
            return v[0] + 1
        if name == "has":
            return bool((v[0] - 1) >> v[1] & 1) if v[0] else False
        if name == "al":
            return self.alive(*v)
        if name == "si":
            return self.slot_in(*v)
        if name == "SLOT_WORKS":
            return self.works(self.rounds, v[1], v[2], v[2])
        if name == "g":
            return env["g"](v[2], v[3])
        if name == "OWN_SLOT":
            return self.value(self.own[3], dict(zip(self.own[2], v)))
        state = self.value(head, env)
        cells = state[v[0]]
        return cells if len(v) == 1 else cells.get(v[1], 0)

    def works(self, rounds, k, a, s):
        if rounds == 0:
            return False
        env = {"al": None, "k": k, "a": a, "s": s, "g": lambda b, c: self.works(rounds - 1, k, b, c)}
        return self.value(self.round[3], env)

    def holds(self, case, env, threads):
        """Whether the case holds, finding the values it says exist."""
        if case[0] == "bind" and case[1] == "?":
            return self.solve(conjuncts(case[3]), env, threads)
        return self.solve(conjuncts(case), env, threads)

    def solve(self, says, env, threads):
        if not says:
            return True
        e, rest = says[0], says[1:]
        head, *args = spread(e)
        if head == ("name", "OWN_SLOT"):
            p, n, s = args[3][1], args[4][1], args[5][1]
            for thread in [env[p]] if p in env else threads:
                for number in [env[n]] if n in env else range(self.slots + 2):
                    table = env["k"]["Page_cnode"].get(thread, 0)
                    for slot in {0, self.slot_in(env["k"]["Page_pages"], table, number)}:
                        more = {**env, p: thread, n: number, s: slot}
                        if env.get(s, slot) == slot and self.value(e, more) and self.solve(rest, more, threads):
                            return True
            return False
        if head == ("name", "WRITE"):
            field, place, value, before = (self.value(a, env) for a in args[:4])
            after = {**before, field: {**before[field], place: value}}
            name = args[4][1]
            if name in env:
                return same(env[name], after) and self.solve(rest, env, threads)
            return self.solve(rest, {**env, name: after}, threads)
        return bool(self.value(e, env)) and self.solve(rest, env, threads)


def same(x, y):
    return all(x[f] is y[f] or x[f] == y[f] for f in x)


def main():
    root, trace = sys.argv[1:]
    src = open(os.path.join(root, "lib", "hol", "kernel_ops.cap")).read()
    lines = open(trace).read().split("\n")
    assert lines[-2:] == ["end", ""], "the trace was cut short"
    pages, slots = (int(w) for w in lines[0].split()[1:])
    m = Meaning(src, slots)
    state = None
    used, changed, spoiled, asked = collections.Counter(), collections.Counter(), 0, 0
    i = 1
    while lines[i] != "end":
        words = lines[i].split()
        i += 1
        if words[0] == "start":     # a field that is not printed is 0, stored as 1, or false
            after = {f: dict.fromkeys(range(1, 1 + (pages if f.startswith("Page") else pages * slots)), int(f != "Slot_used"))
                     for f in m.fields}
        else:
            after = dict(state)
        fresh = set()
        while lines[i].startswith("set "):
            _, field, place, value = lines[i].split()
            if field not in fresh:
                after[field] = dict(after[field])
                fresh.add(field)
            after[field][int(place) + 1] = int(value) + (field != "Slot_used")
            i += 1
        if words[0] == "start":
            state = after
            threads = [p for p, kind in state["Page_kind"].items() if kind == 5]
            continue
        asked += 1
        env = {n: int(v) + 1 for n, v in (w.split("=") for w in words[2:])}
        env.update(k=state, t=after, al=None, si=None, has=None)
        cases = m.cases[words[1]]
        fits = [n for n, c in enumerate(cases) if m.holds(c, env, threads)]
        if not fits:
            print(f"no case of {words[1]} allows what the kernel did: {' '.join(words)}, changing {sorted(fresh)}")
            return 1
        if not (same(state, after) and 0 in fits):
            used.update((words[1], n) for n in fits)
            changed[words[1]] += all("WRITE" not in repr(cases[n]) for n in fits)
        # A change that is not under a power, spoiled in one place, must fit no case.
        exact = all("WRITE" in repr(cases[n]) for n in fits)
        if fresh and exact and spoiled < SAMPLES:
            for field in fresh:
                place = next(p for p, v in after[field].items() if state[field].get(p, 0) != v)
                wrong = {**after, field: {**after[field], place: after[field][place] + 7}}
                if any(m.holds(c, {**env, "t": wrong}, threads) for c in cases):
                    print(f"{words[1]}: a wrong {field} is allowed")
                    return 1
            spoiled += 1
        state = after
    writing = [(op, n) for op, cs in m.cases.items() for n, c in enumerate(cs) if "WRITE" in repr(c)]
    unused = [f"{op} case {n}" for op, n in writing if used[(op, n)] < 5]
    # A case that only tests a power need not say what changes; the operations that have one must have
    # changed something under it.
    powered = {op for op, cs in m.cases.items() if any(c != cs[0] and "WRITE" not in repr(c) for c in cs)}
    unused += [op for op in sorted(powered) if changed[op] < 5]
    if unused or spoiled < SAMPLES:
        print(f"the trace hardly takes: {', '.join(unused)}; {spoiled} changes spoiled")
        return 1
    print(f"{asked} requests to the kernel did what its proofs say they do; each of the {len(writing)} ways to change "
          f"authority without a power was taken, and each operation that needs one; {spoiled} changes, spoiled, were refused")
    return 0


if __name__ == "__main__":
    sys.exit(main())
