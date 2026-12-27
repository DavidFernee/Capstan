#!/usr/bin/env python3
"""Generate lib/hol/clearance_ops.cap: what each operation of kernel/robot/mine_clearance.cap does to one
find, and what it lets the motors be told, as HOL terms read from the source. lib/hol/mine_clearance.cap
proves its theorems about these terms, so no rule of the module is copied by hand.

The terms are about one find, any one that is in the list. A state k is a table of natural numbers:
`k Find_away 0 = YES` says that the robot has been 500 mm from it; Find_dealt, Find_leaving, Find_read and
Find_complete are its other flags, Find_x and Find_z its place, and `k Arm_at 0` is where the arm was last
told to be. A place, of the arm or of a find, is only a name here. What matters of it are two questions:
  close p x z   nearest(p, x, z) < KEEP_AWAY: some part of the robot is within 500 mm of the find
  low p         p.lowest < CLEAR_OF_GROUND: some part of the arm is lower than 50 mm
The other names are what an operation is given and answers:
  to            where a command would put the arm, by arm_place of the positions in it
  me            where the arm was measured to be
  idle          the gate has answered that the motors have no power
  o             what came of it: OUT_Moved, the gate took a command to go to `to`; OUT_Started, the gate was
                reset; OUT_Nothing, neither

Each exported function that takes the module's state is run on symbols, one path at a time, and a path
becomes one case: the tests it has passed, and the state t it leaves.
  - A test that cannot be written with these names is left out. That only adds behaviour, so what is
    proved of the terms holds of the module.
  - A loop over the finds does its body once for this find. For the others it may do anything that the
    body does, which never writes to this one; it may return at any of them, before this one or after.
  - Any other loop may write nothing that is modelled.

The tool refuses a source in which the list of finds is used in any way but to add one at its end, to
count them and to look at one; in which a command that reaches the gate could be for another place than
the one that was judged; or in which the module's state could be made or changed from outside.

What must be trusted here is this reading of the source: the subset of Capstan below. Whatever the subset
does not cover is an error, never a guess. That `arm_place` and `nearest` say where the arm is, is tested
and not proved (kernel/robot/mine_clearance_tests.cap).

usage: hol_clearance_ops.py ROOT            write the file
       hol_clearance_ops.py ROOT --check    exit 1 if the file is not what this would write
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_gate_ops import GateReader, without_strings  # noqa: E402
from hol_kernel_ops import Refused, functions, quoted, tokens  # noqa: E402

SOURCE = "kernel/robot/mine_clearance.cap"
OUTPUT = "lib/hol/clearance_ops.cap"
FLAGS = {"dealt_with": "Find_dealt", "away": "Find_away", "leaving": "Find_leaving", "read": "Find_read", "complete": "Find_complete"}
PLACE = {"x": "Find_x", "z": "Find_z"}
FIELDS = list(FLAGS.values()) + list(PLACE.values()) + ["Arm_at"]
OUTS = ["OUT_Nothing", "OUT_Started", "OUT_Moved"]
ARMS = ("at", "next", "seen")
LEAST = {"KEEP_AWAY": 500000, "CLEAR_OF_GROUND": 50000}         # what the theorems say in words
FREE = {"moved", "forces", "measured", "commands"}              # what else of the module may be written
# The gate's operations that the module uses, and what is said of each. The rest are refused.
QUIET = {"gate_tick", "gate_stop", "gate_people", "gate_sense", "gate_grant", "gate_measured", "person_close"}
ASKED = {"gate_reset": "OUT_Started", "gate_command": "OUT_Moved"}
ONLY_IN = {"gate_reset": "clearance_reset", "gate_grant": "clearance_reset", "gate_command": "clearance_command"}
# What clearance_command does between the judgement and the gate, word for word.
HANDED = """    arm_place(m.next, positions);
    string why = fault_of(m, now - m.moved);
    if (why != "") { return no(why); }
    for (int i = 0; i < ARM_JOINTS; i += 1) {
        JointCommand c = m.commands[i];
        c.position = positions[i];
        c.speed = speeds[i];
        c.torque = m.gate.joints[i].limits.torque;
    }
    GateAnswer a = gate_command(m.gate, now, badge, m.commands);
"""
ELSEWHERE = {"root_of", "arm_in_bounds", "arm_place", "new_place"}       # of clearing_arm.cap

ANY, NONE = ("any",), ("none",)


class ClearanceReader(GateReader):
    def unary(self):
        if self.peek() != "new" or self.peek(1) != "List":
            return super().unary()
        while self.take() != "(":
            pass
        while self.peek() != ")":
            self.expr()
            if self.peek() == ",":
                self.take()
        self.take(")")
        return ("new", "List", {})

    def statement(self):
        if self.peek() != "match":
            return super().statement()
        self.take()
        self.take("(")
        what = self.expr()
        self.take(")")
        self.take("{")
        cases = []
        while self.peek() != "}":
            self.take("case")
            name = self.take()
            holds = []
            if self.peek() == "(":
                self.take()
                while self.peek() != ")":
                    holds.append(self.take())
                    if self.peek() == ",":
                        self.take()
                self.take(")")
            cases.append((name, self.block(), holds))
        self.take("}")
        return ("match", what, cases)


def body(f):
    r = ClearanceReader(tokens(f.text))
    out = r.block()
    if r.peek():
        raise Refused(f"{f.name}: text after its end")
    return out


class Path:
    """One way through an operation. flags: what this find's fields were set to; arms: which place each
    of the module's three is, and codes: where each place is."""

    def __init__(self):
        self.tests, self.flags, self.out, self.births, self.env = [], {}, "OUT_Nothing", [], {}
        self.arms = {a: a for a in ARMS}
        self.codes = {"at": "(k Arm_at 0)", "next": None, "seen": None}
        self.pushed = False

    def copy(self):
        q = Path()
        q.tests, q.flags, q.out, q.births, q.env = list(self.tests), dict(self.flags), self.out, list(self.births), dict(self.env)
        q.arms, q.codes, q.pushed = dict(self.arms), dict(self.codes), self.pushed
        return q

    def modelled(self):
        return self.flags, self.out, self.births, self.arms, self.codes, self.pushed

    def with_test(self, text, yes):
        """This path with one more test passed, or None if it has passed the opposite."""
        want, other = (text, f"(~{text})") if yes else (f"(~{text})", text)
        if other in self.tests:
            return None
        q = self.copy()
        if want not in q.tests:
            q.tests.append(want)
        return q


class Runner:
    def __init__(self, fns, consts):
        self.fns, self.consts, self.quiet = fns, consts, {}
        self.bodies = {n: body(f) for n, f in fns.items()}
        self.inside = []

    # ---- What writes nothing ----

    def writes_nothing(self, name):
        if name not in self.quiet:
            self.quiet[name] = False            # a function that calls itself is not one of these
            f = self.fns[name]
            self.quiet[name] = self.still(self.bodies[name], {n for _t, n in f.params})
        return self.quiet[name]

    def still(self, stmts, given):
        """Whether these statements write to nothing but their own variables."""
        own = set()

        def asks(e):
            if not isinstance(e, (tuple, list)):
                return True
            if e and e[0] == "call":
                target = e[1]
                if target[0] == "name":
                    if target[1] in self.fns:
                        if not self.writes_nothing(target[1]):
                            return False
                    elif target[1] not in {"root_of", "arm_in_bounds", "person_close", "gate_measured"}:
                        return False
                elif not (target[0] == "field" and target[2] == "len"):
                    return False
                return all(asks(x) for x in e[2])
            return all(asks(x) for x in e)

        def walk(some):
            for s in some:
                if s[0] == "let":
                    own.add(s[2])
                if s[0] == "set" and not (s[1][0] == "name" and s[1][1] in own | given):
                    return False
                for part in s[1:]:
                    if isinstance(part, list) and part and isinstance(part[0], tuple) and s[0] in ("if", "loop"):
                        if not walk(part):
                            return False
                    elif not asks(part):
                        return False
            return True
        return walk(stmts)

    # ---- Values ----

    def value(self, p, e):
        """The values that e may have, each with the path on which it has it."""
        kind = e[0]
        if kind == "num":
            return [(p, ANY)]
        if kind == "name":
            n = e[1]
            if n in ("true", "false"):
                return [(p, ("bool", n == "true"))]
            if n.startswith("STR_"):
                return [(p, ("str", n == "STR_0"))]
            if n in p.env:
                return [(p, p.env[n])]
            if n in self.consts:
                return [(p, ("const", n))]
            raise Refused(f"what is {n}?")
        if kind == "un":
            if e[1] == "!":
                return [(q, ("bool", yes)) for q, yes in self.decide(p, e)]
            return [(q, ANY) for q, _v in self.value(p, e[2])]
        if kind == "bin":
            if e[1] in ("&&", "||", "==", "!=", "<", "<=", ">", ">="):
                return [(q, ANY if yes is None else ("bool", yes)) for q, yes in self.decide(p, e)]
            out = []
            for q, a in self.value(p, e[2]):
                for r, _b in self.value(q, e[3]):
                    out.append((r, ("last",) if e[1] == "-" and a == ("count",) and e[3] == ("num", 1) else ANY))
            return out
        if kind == "field":
            if e[1] == ("name", "GateAnswer"):
                return [(p, ("answer", e[2]))]
            return [self.field(q, v, e[2]) for q, v in self.value(p, e[1])]
        if kind == "at":
            return self.element(p, e)
        if kind == "call":
            return self.call(p, e)
        if kind == "new" and e[1] == "Find":
            return self.created(p, e[2])
        raise Refused(f"cannot read {e}")

    def field(self, p, v, name):
        if v == ("module",):
            if name in ARMS:
                return p, ("place", p.arms[name])
            if name == "finds":
                return p, ("finds",)
            if name == "gate":
                return p, ("gate",)
            if name in FREE or name == "controller":
                return p, ANY
            raise Refused(f"the module has no {name}")
        if v[0] == "place":
            return p, ("lowest", v[1]) if name == "lowest" else ANY
        if v == ("this",):
            if name in FLAGS:
                return p, p.flags.get(name, ("flag", FLAGS[name]))
            return p, ("spot", PLACE[name]) if name in PLACE else ANY
        if v in (("another",), ANY, ("gate",)) or v[0] == "newborn":
            return p, ANY
        raise Refused(f"cannot read .{name} of {v}")

    def element(self, p, e):
        out = []
        for q, of in self.value(p, e[1]):
            if of == ANY:
                out += [(r, ANY) for r, _i in self.value(q, e[2])]
                continue
            if of != ("finds",) or e[2][0] != "name":
                raise Refused(f"cannot read {e}")
            if q.pushed:
                raise Refused("the list is looked at after a find was added")
            i = e[2][1]
            at = q.env[i]
            if at[0] == "index":
                out.append((q, (at[1],)))
                continue
            # any find of the list: this one, or another
            for which in ("this", "another"):
                r = q.copy()
                r.env[i] = ("index", which, at)         # and still the number that it was
                out.append((r, (which,)))
        return out

    def created(self, p, fields):
        out = [(p, {})]
        for name, e in fields.items():
            out = [(r, {**had, name: v}) for q, had in out for r, v in
                   ([(q, ANY)] if e[0] == "new" else self.value(q, e))]
        born = []
        for q, had in out:
            for name in FLAGS:
                if had[name][0] != "bool":
                    raise Refused(f"a new find's {name} is not plain")
            born.append((q, ("newborn", tuple((n, had[n][1]) for n in FLAGS))))
        return born

    # ---- Tests ----

    def decide(self, p, e):
        """The ways that e may turn out: paths with True, False or, where nothing is known, both."""
        if e[0] == "un" and e[1] == "!":
            return [(q, not yes) for q, yes in self.decide(p, e[2])]
        if e[0] == "bin" and e[1] in ("&&", "||"):
            stop = e[1] == "||"
            out = []
            for q, yes in self.decide(p, e[2]):
                out += [(q, yes)] if yes == stop else self.decide(q, e[3])
            return out
        if e[0] == "bin" and e[1] in ("==", "!=", "<", "<=", ">", ">="):
            out = []
            for q, a in self.value(p, e[2]):
                for r, b in self.value(q, e[3]):
                    out += self.compared(r, e, a, b)
            return out
        out = []
        for q, v in self.value(p, e):
            out += self.settled(q, v)
        return out

    def settled(self, p, v):
        if v[0] == "bool":
            return [(p, v[1])]
        if v[0] == "flag":
            return self.tested(p, f"(k {v[1]} 0 = YES)")
        if v == ANY:
            return [(p, True), (p.copy(), False)]
        raise Refused(f"a test of {v}")

    @staticmethod
    def tested(p, text, turned=False):
        return [(q, yes != turned) for yes in (True, False) for q in [p.with_test(text, yes)] if q]

    def compared(self, p, e, a, b):
        op = e[1]
        if op in ("<", ">=") and b[0] == "const" and b[1] in LEAST:
            code = None
            if a[0] == "lowest" and b[1] == "CLEAR_OF_GROUND" and p.codes[a[1]]:
                code = f"(low {p.codes[a[1]]})"
            if a[0] == "nearest" and b[1] == "KEEP_AWAY" and p.codes[a[1]]:
                code = f"(close {p.codes[a[1]]} (k Find_x 0) (k Find_z 0))"
            if code:
                return self.tested(p, code, op == ">=")
        if op in ("==", "!=") and "str" in (a[0], b[0]):
            if b != ("str", True) or a[0] not in ("str", "any"):
                raise Refused("a text may only be asked whether it is empty")
            if a[0] == "str":
                return [(p, a[1] == (op == "=="))]
            out = []
            for empty in (True, False):
                q = p.copy()
                if e[2][0] == "name":
                    q.env[e[2][1]] = ("str", empty)
                out.append((q, empty == (op == "==")))
            return out
        for v in (a, b):
            if v[0] in ("flag", "bool", "this", "another", "place", "module"):
                raise Refused(f"a comparison of {v}")
        return [(p, True), (p.copy(), False)]

    # ---- Calls ----

    def call(self, p, e):
        target, args = e[1], e[2]
        if target[0] == "field":
            if target == ("field", ("name", "GateAnswer"), "Refused"):
                return [(p, ("answer", "Refused"))]
            out = []
            for q, of in self.value(p, target[1]):
                if target[2] == "len" and not args and of in (("finds",), ANY):
                    out.append((q, ("count",) if of == ("finds",) else ANY))
                elif target[2] == "push" and of == ("finds",):
                    for r, v in self.value(q, args[0]):
                        if v[0] != "newborn" or r.pushed:
                            raise Refused("only one new find may be added at a time")
                        r = r.copy()
                        r.births.append((tuple(r.tests), v[1]))
                        r.pushed = True
                        out.append((r, NONE))
                else:
                    raise Refused(f"cannot read {e}")
            return out
        name = target[1]
        if name in ONLY_IN and ONLY_IN[name] not in self.inside:
            raise Refused(f"{name} is called outside {ONLY_IN[name]}")
        ways = [(p, [])]
        for a in args:
            ways = [(r, had + [v]) for q, had in ways for r, v in self.value(q, a)]
        out = []
        for q, vs in ways:
            out += self.called(q, name, vs, args)
        return out

    def called(self, p, name, vs, args):
        if name == "arm_place":
            if vs[0][0] != "place":
                raise Refused("arm_place of what?")
            q = p.copy()
            given = args[1]
            if given == ("name", "positions") and self.inside == ["clearance_command"]:
                q.codes[vs[0][1]] = "to"
            elif given == ("field", ("name", "m"), "measured"):
                q.codes[vs[0][1]] = "me"
            else:
                raise Refused("arm_place of other positions")
            return [(q, NONE)]
        if name == "nearest":
            if vs[0][0] == "place" and vs[1:] == [("spot", "Find_x"), ("spot", "Find_z")]:
                return [(p, ("nearest", vs[0][1]))]
            return [(p, ANY)]
        if name == "gate_output":
            q = p.with_test("idle", True)
            r = p.with_test("idle", False)
            return [(w, ("answer", a)) for w, a in ((q, "Unpowered"), (r, "Halt"), (r, "Follow")) if w]
        if name in ASKED:
            q = p.copy()
            if q.out != "OUT_Nothing":
                raise Refused("two things are asked of the gate at once")
            q.out = ASKED[name]
            return [(q, ("answer", "Accepted")), (p, ("answer", "Refused"))]
        if name in QUIET:
            return [(p, ANY)]
        if name in ELSEWHERE:
            return [(p, ANY)]
        if name not in self.fns:
            raise Refused(f"{name} is not known")
        entered = name in ("fault_of", "no")
        if self.writes_nothing(name) and not entered:
            return [(p, ANY)]
        return self.entered(p, name, vs)

    def entered(self, p, name, vs):
        if name in self.inside:
            raise Refused(f"{name} calls itself")
        q = p.copy()
        q.env = {n: v for (_t, n), v in zip(self.fns[name].params, vs)}
        self.inside.append(name)
        ends = self.run(q, self.bodies[name])
        self.inside.pop()
        out = []
        for r, how in ends:
            r = r.copy()
            r.env = dict(p.env)
            out.append((r, how[1] if how else NONE))
        return out

    # ---- Statements ----

    def run(self, p, stmts):
        """The ways through: (path, None) at the end, or (path, ("return", value)) or (path, ("continue",))."""
        ways = [(p, None)]
        for s in stmts:
            ways = [w for q, how in ways for w in ([(q, how)] if how else self.step(q, s))]
        return self.fewer(ways)

    @staticmethod
    def fewer(ways):
        seen, out = set(), []
        for q, how in ways:
            key = repr((q.tests, sorted(q.env.items()), q.modelled(), how))
            if key not in seen:
                seen.add(key)
                out.append((q, how))
        return out

    def step(self, p, s):
        kind = s[0]
        if kind == "let":
            out = []
            for q, v in self.value(p, s[3]):
                q = q.copy()
                q.env[s[2]] = v
                out.append((q, None))
            return out
        if kind == "return":
            return [(p, ("return", NONE))] if s[1] is None else [(q, ("return", v)) for q, v in self.value(p, s[1])]
        if kind == "continue":
            return [(p, ("continue",))]
        if kind == "do":
            return [(q, None) for q, _v in self.value(p, s[1])]
        if kind == "if":
            return [w for q, yes in self.decide(p, s[1]) for w in self.run(q, s[2] if yes else s[3])]
        if kind == "match":
            out = []
            for q, v in self.value(p, s[1]):
                if v[0] not in ("answer", "any"):
                    raise Refused(f"a match on {v}")
                fits = [c for c in s[2] if v == ANY or c[0] == v[1]]
                if not fits:
                    raise Refused(f"no case for {v}")
                for _name, then, holds in fits:
                    r = q.copy()
                    r.env.update((n, ANY) for n in holds)
                    out += self.run(r, then)
            return out
        if kind == "set":
            return self.assign(p, s)
        if kind == "loop":
            return self.loop(p, s)
        raise Refused(f"cannot read {s}")

    def assign(self, p, s):
        target, op, e = s[1], s[2], s[3]
        out = []
        for q, v in self.value(p, e):
            if target[0] == "name":
                q = q.copy()
                q.env[target[1]] = v if op == "=" and target[1] in q.env else ANY
                out.append((q, None))
                continue
            if target[0] == "at":
                # an element of a list of numbers that is not modelled
                for r, of in self.value(q, target[1]):
                    if of != ANY:
                        raise Refused(f"writes to {target}")
                    out.append((r, None))
                continue
            for r, of in self.value(q, target[1]):
                out.append((self.write(r, of, target[2], op, v), None))
        return out

    @staticmethod
    def write(p, of, name, op, v):
        q = p.copy()
        if of == ("module",):
            if name in ARMS and op == "=" and v[0] == "place":
                q.arms[name] = v[1]
            elif name not in FREE:
                raise Refused(f"the module's {name} is written")
        elif of == ("this",):
            if name in PLACE:
                raise Refused("a find is moved")
            if name in FLAGS:
                if op != "=" or v[0] != "bool":
                    raise Refused(f"{name} is not set plainly")
                q.flags[name] = v
        elif of == ("another",):
            if name in PLACE:
                raise Refused("a find is moved")
        elif of[0] == "newborn":
            if name in FLAGS or name in PLACE:
                raise Refused("a new find is changed before it is added")
        elif of != ANY:
            raise Refused(f"writes to .{name} of {of}")
        return q

    def loop(self, p, s):
        first, cond, step, inside = s[1], s[2], s[3], s[4]
        if len(first) != 1 or first[0][0] != "let" or first[0][3] != ("num", 0) or step != [("set", ("name", first[0][2]), "+=", ("num", 1))]:
            raise Refused("a loop that does not count up from 0")
        i = first[0][2]
        self.loop_writes(inside, i)
        if cond[0] != "bin" or cond[1] not in ("<", "<=") or cond[2] != ("name", i):
            raise Refused("a loop with another condition")
        ends = self.value(p, cond[3])
        if len(ends) != 1:
            raise Refused("a loop whose end is not plain")
        end = ends[0][1]
        if end[0] == "index":
            end = end[2]
        over = (cond[1], end) in (("<", ("count",)), ("<=", ("last",)))

        def once(q, which):
            r = q.copy()
            r.env[i] = which
            ways = [(w, how) for w, how in self.run(r, inside)]
            return [(self.left(w, q), None if how == ("continue",) else how) for w, how in ways]

        if not over:
            out = [(p, None)]
            for q, how in once(p, ANY):
                if q.modelled() != p.modelled():
                    raise Refused("a loop over other things changes what is modelled")
                if how:
                    out.append((q, how))
            return out

        def others(q):
            """It returns at another find."""
            out = []
            for r, how in once(q, ("index", "another", ANY)):
                if r.modelled() != q.modelled():
                    raise Refused("a loop changes more than the find it is at")
                if how:
                    out.append((r, how))
            return out
        out = others(p)
        for q, how in once(p, ("index", "this", ANY)):
            out.append((q, how))
            if not how:
                out += others(q)
        return out

    @staticmethod
    def left(p, entry):
        q = p.copy()
        q.env = {n: p.env[n] if n in p.env else v for n, v in entry.env.items()}
        return q

    def loop_writes(self, stmts, i):
        """A loop's body may set only variables of its own."""
        own = set()

        def walk(some):
            for s in some:
                if s[0] == "let":
                    own.add(s[2])
                if s[0] == "set" and s[1][0] == "name" and s[1][1] not in own:
                    raise Refused(f"a loop sets {s[1][1]}")
                if s[0] == "if":
                    walk(s[2])
                    walk(s[3])
                if s[0] == "loop":
                    own.add(s[1][0][2])
                    walk(s[4])
                if s[0] == "match":
                    for _n, then, _holds in s[2]:
                        walk(then)
        walk(stmts)


def case(tests, p):
    parts = list(tests) + [f"(o = {p.out})"]
    if sorted(p.arms.values()) != sorted(ARMS):
        raise Refused("two of the module's places are one")
    for name, field in FLAGS.items():
        v = p.flags.get(name)
        parts.append(f"(t {field} 0 = {'k ' + field + ' 0' if v is None else 'YES' if v[1] else 'NO'})")
    parts += [f"(t {f} 0 = k {f} 0)" for f in PLACE.values()]
    parts.append(f"(t Arm_at 0 = {p.codes[p.arms['at']].strip('()')})")
    return tuple(parts)


def few(cases):
    """The cases without those that another covers: the same end, with fewer tests."""
    out = []
    for c in cases:
        if any(set(d) <= set(c) for d in out):
            continue
        out = [d for d in out if not set(c) <= set(d)] + [c]
    return ["(" + " /\\ ".join(c) + ")" for c in out]


def one_way(src, fns):
    """The module's state comes from clearance_new, empty, and nothing outside this file can write to it."""
    if "export opaque struct Clearance {" not in src:
        raise Refused("Clearance is not opaque")
    if src.count("new Clearance{") != 1 or "new Clearance{" not in fns["clearance_new"].text or "finds: new List<Find>()," not in fns["clearance_new"].text:
        raise Refused("a Clearance is made in another way")
    for name, f in fns.items():
        if f.exported and (re.search(r"\b(Find|Gate|ArmPlace)\b", f.result) or any(re.search(r"\b(Find|Gate|ArmPlace)\b", t) for t, _n in f.params)):
            raise Refused(f"{name} hands out or takes a part of the module")
    if src.count("new Find{") != 1:
        raise Refused("a find is made in another place")
    if HANDED not in fns["clearance_command"].text:
        raise Refused("what clearance_command judges and what it hands to the gate may differ")


def generate(root):
    text = open(os.path.join(root, SOURCE)).read()
    # clearance_new makes the state; one_way reads it as text
    fns = functions(text)
    one_way(text, fns)
    plain = functions(without_strings(text))
    maker = plain.pop("clearance_new")
    for name in ("turning", "rolling", "clearing_limits"):
        if any(name in f.text for f in plain.values() if f.name not in ("turning", "rolling", "clearing_limits")) or name + "(" in maker.text and name != "clearing_limits":
            raise Refused(f"{name} is used outside clearance_new")
        plain.pop(name)
    consts = {n: int(v) for n, v in re.findall(r"^(?:export )?const int (\w+) = (-?\d+);", text, re.M)}
    for name, least in LEAST.items():
        if consts[name] < least:
            raise Refused(f"{name} is under {least}")
    arm = open(os.path.join(root, "kernel/robot/clearing_arm.cap")).read()
    consts.update({n: int(v) for n, v in re.findall(r"^export const int (\w+) = (-?\d+);", arm, re.M)})
    run = Runner(plain, consts)
    ops, births = {}, []
    for f in plain.values():
        if not f.exported:
            continue
        if f.params[0] != ("Clearance", "m"):
            raise Refused(f"{f.name} is not about a Clearance")
        if run.writes_nothing(f.name):
            continue
        p = Path()
        p.env = {n: ANY for _t, n in f.params}
        p.env["m"] = ("module",)
        run.inside = [f.name]
        cases = []
        for q, _how in run.run(p, run.bodies[f.name]):
            cases.append(case(q.tests, q))
            for tests, flags in q.births:
                # of the tests, those about the arm: the others are about another find
                about = [t for t in tests if "Find_" not in t]
                born = [f"(k {FLAGS[n]} 0 = {'YES' if v else 'NO'})" for n, v in flags]
                births.append(tuple(about) + tuple(born))
        ops[f.name] = few(cases)
    lines = [f"// Generated by tools/hol_clearance_ops.py from {SOURCE}: do not edit.", "//",
             "// What each operation of the Mine Clearance module does to one find, as HOL terms. The tool's first lines",
             "// say how the source is read; lib/hol/mine_clearance.cap uses the terms.", ""]

    def listed(name, items, about):
        lines.extend([f"// {about}", f"export List<string> {name}() {{", "    List<string> out = new List<string>();"])
        lines.extend(f"    out.push({quoted(x)});" for x in items)
        lines.extend(["    return out;", "}", ""])
    listed("clearance_fields", FIELDS, "The fields of a state.")
    listed("clearance_outs", OUTS, "What may come of an operation.")
    listed("clearance_births", few(births), "The ways that a find is when it comes into the list.")
    listed("clearance_ops", ops, "The operations, in the order of the source.")
    lines.extend(["// The cases of an operation that takes state k to state t.", "export List<string> clearance_cases(string op) {", "    List<string> out = new List<string>();"])
    for name, cases in ops.items():
        lines.append(f"    if (op == {quoted(name)}) {{")
        lines.extend(f"        out.push({quoted(c)});" for c in cases)
        lines.append("    }")
    lines.extend(["    return out;", "}", ""])
    return "\n".join(lines), len(ops), sum(len(c) for c in ops.values())


def main():
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["--check"]):
        sys.exit(__doc__)
    path = os.path.join(sys.argv[1], OUTPUT)
    try:
        text, ops, cases = generate(sys.argv[1])
    except Refused as e:
        sys.exit(f"{SOURCE}: {e}")
    if sys.argv[2:]:
        if not os.path.exists(path) or open(path).read() != text:
            sys.exit(f"{OUTPUT} is not what {SOURCE} says: run tools/hol_clearance_ops.py")
    else:
        open(path, "w").write(text)
    print(f"{OUTPUT}: {ops} operations of the Mine Clearance module, {cases} cases")


if __name__ == "__main__":
    main()
