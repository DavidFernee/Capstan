#!/usr/bin/env python3
"""Generate lib/hol/gate_ops.cap: what each operation of kernel/robot/motion_gate.cap does to the
gate's power state, as HOL terms read from the source. lib/hol/motion_gate.cap proves its theorems about
these terms, so no rule of the gate is copied by hand.

A state k is a table of natural numbers: `k Gate_clock 0` is the gate's clock, and `k Joint_speed w` the
speed of joint w's last accepted command. STATE names the fields. What never changes after `gate_new` is
not in the state but a symbol: st, the stop time; tm, the last time that a gate accepts; jn, the number
of joints; and for joint w, ns w and nt w, its most speed and torque with a person near, and ht w, its
torque when halted.

An operation is any exported function that takes the gate. Each is run on symbols, one path at a time,
and a path becomes one case: the tests it has passed, and the state t it leaves. The arguments are now,
the time; n, the number of commands sent; cs w and ct w, the speed and torque commanded for joint w; x,
the joint asked about; and for gate_output the answer: o its kind, os its speed and oq its torque.
  - A test that cannot be written with these names is left out. That only adds behaviour, so what is
    proved of the terms holds of the gate.
  - An argument may be negative, and a natural number cannot be. So a test that an argument is less than
    something waits until another has shown that it is not negative, and is left out if none does. A
    modelled field may be given an argument only after that.
  - A loop over all joints or all commands says what holds of each. Of any other loop that writes to
    joints, nothing is said about the joints after it.

The tool also refuses a source in which a joint could be driven, or a gate made or changed, in any other
way: `MotorOutput` answers come from gate_output alone, and gates from gate_new.

What must be trusted here is this reading of the source: the subset of Capstan below. Whatever the subset
does not cover is an error, never a guess. Arithmetic that would overflow stops the kernel, so it is not a
case. tests/helm/gate_check.py holds the terms against the running gate.

usage: hol_gate_ops.py ROOT            write the file
       hol_gate_ops.py ROOT --check    exit 1 if the file is not what this would write
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hol_kernel_ops import Reader, Refused, functions, quoted, tokens  # noqa: E402

SOURCE = "kernel/robot/motion_gate.cap"
OUTPUT = "lib/hol/gate_ops.cap"
STATE = {"state": "Gate_state", "clock": "Gate_clock", "stop_began": "Gate_stop_began", "lowering": "Gate_lowering"}
JOINT = {"speed": "Joint_speed", "torque": "Joint_torque"}
FIELDS = list(STATE.values()) + list(JOINT.values())
LIMITS = {"near_speed": "ns", "near_torque": "nt", "hold_torque": "ht"}
COMMAND = {"speed": "cs", "torque": "ct"}
STATES = ["Off", "Running", "Stopping"]
OUTPUTS = ["Unpowered", "Halt", "Follow"]
# Functions that are run where they are called. The rest must write nothing, and may answer anything.
ENTERED = {"begin_stop", "fault", "advance", "hold_here", "obey", "command_fault", "limits_valid"}
FIXED = {"limits", "joints", "times"}       # never assigned after gate_new
OTHERS = {"GateLease", "TouchLimits"}       # references to things that are not modelled
LAST = "GATE_MAX_TIME"                      # the last time a gate accepts, whose value is not used
LARGEST = 1 << 31                           # tests against larger numbers are left out

ANY, OTHER, NOTHING = ("any",), ("other",), ("nothing",)


class GateReader(Reader):
    def statement(self):
        if self.peek() in ("break", "continue"):
            word = self.take()
            self.take(";")
            return (word,)
        return super().statement()

    def simple(self):
        if self.peek() == "List" and self.peek(1) == "<" and self.peek(3) == ">":
            kind = f"List<{self.t[self.i + 2]}>"
            self.i += 4
            name = self.take()
            self.take("=")
            return ("let", kind, name, self.expr())
        return super().simple()

    def unary(self):
        if self.peek() != "new":
            return super().unary()
        self.take()
        name = self.take()
        if self.peek() == "<":
            self.take()
            name = f"{name}<{self.take()}>"
            self.take(">")
            self.take("(")
            self.take(")")
            return ("new", name, {})
        self.take("{")
        fields = {}
        while self.peek() != "}":
            field = self.take()
            self.take(":")
            if field in fields:
                raise Refused(f"{name}: {field} is given twice")
            fields[field] = self.expr()
            if self.peek() == ",":
                self.take()
        self.take("}")
        return ("new", name, fields)


def without_strings(src):
    """The source with each string as a name: STR_0 is the empty one."""
    known = {'""': "STR_0"}

    def name(m):
        return known.setdefault(m.group(0), f"STR_{len(known)}")
    lines = [re.sub(r'"(?:[^"\\]|\\.)*"', name, re.split(r'//(?=(?:[^"]*"[^"]*")*[^"]*$)', line)[0]) for line in src.split("\n")]
    return "\n".join(lines)


def body(f):
    r = GateReader(tokens(f.text))
    out = r.block()
    if r.peek():
        raise Refused(f"{f.name}: text after its end")
    return out


def numeral(n):
    return {0: "0", 1: "(SUC 0)"}.get(n, str(n))


class Path:
    """One way through. nat: the arguments known not to be negative, each with the loop it belongs to."""

    def __init__(self):
        self.tests, self.nat, self.scope, self.types = [], set(), {}, {}
        self.later = []             # tests passed that can be written once their arguments are known natural
        self.state = {f: ("start", f"(k {n} 0)") for f, n in STATE.items()}
        self.joints = "same"        # or "any", or what the loop over them says of each
        self.wrote = []             # to joints, in the loop being read

    def copy(self):
        p = Path()
        p.tests, p.nat, p.scope, p.types = list(self.tests), set(self.nat), dict(self.scope), dict(self.types)
        p.state, p.joints, p.wrote = dict(self.state), self.joints, list(self.wrote)
        p.later = list(self.later)
        return p

    def key(self):
        return repr((sorted(self.tests), sorted(self.nat), sorted(self.scope.items()), sorted(self.state.items()), self.joints, self.wrote, sorted(self.later)))

    def test(self, text):
        if text and text not in self.tests:
            self.tests.append(text)

    def natural(self, known):
        """These arguments are not negative, so the tests that waited for them can be written."""
        self.nat |= set(known)
        for needs, text in self.later:
            if set(needs) <= self.nat:
                self.test(text)
        self.later = [(needs, text) for needs, text in self.later if not set(needs) <= self.nat]


def merged(paths):
    seen, out = set(), []
    for p, *rest in paths:
        key = p.key() + repr(rest)
        if key not in seen:
            seen.add(key)
            out.append((p, *rest))
    return out


# Values: ("nat", text); ("raw", text, loop) an argument, which may be negative; ("natural", "?") one that
# is not known; ("int", n); ("diff", a, b) for a - b; ("bool", b); ("yes", text) a truth of the state; ("state", name);
# ("string", name); ("gate",), ("times",), ("joints",), ("commands",); ("joint", w), ("limits", w) and
# ("command", w, loop), where w is None if it is not known which; ("place", w, loop) an index;
# ("out", kind, speed, torque) an answer of gate_output; OTHER; ANY.

class Runner:
    def __init__(self, fns, consts):
        self.fns, self.consts = fns, consts
        for name, f in fns.items():
            if name not in ENTERED and not self.asks_only(f):
                if not f.exported:
                    raise Refused(f"{name} writes, and is not one of the functions this tool enters")

    def asks_only(self, f):
        """Whether a function writes to nothing but its own numbers, itself or through what it calls."""
        def look(e):
            if isinstance(e, dict):
                return all(look(x) for x in e.values())
            if isinstance(e, list):
                return all(look(x) for x in e)
            if not isinstance(e, tuple):
                return True
            if e[0] == "set" and e[1][0] != "name":
                return False
            if e[0] == "call" and e[1][0] == "field" and e[1][1] not in (("name", "GateAnswer"), ("name", "MotorOutput")) and e[1][2] != "len":
                return False
            if e[0] == "call" and e[1][0] == "name":
                if e[1][1] == f.name or e[1][1] not in self.fns or not self.asks_only(self.fns[e[1][1]]):
                    return False
            return all(look(x) for x in e[1:])
        return look(body(f))

    # -- tests: a list of (path, True or False)

    def decide(self, p, e):
        if e[0] == "un" and e[1] == "!":
            return [(q, not b) for q, b in self.decide(p, e[2])]
        if e[0] == "bin" and e[1] in ("&&", "||"):
            out = []
            for q, b in self.decide(p, e[2]):
                out += self.decide(q, e[3]) if b == (e[1] == "&&") else [(q, b)]
            return merged(out)
        out = []
        for q, v in self.value(p, e):
            out += self.split(q, v)
        return merged(out)

    def split(self, p, v):
        if v[0] == "bool":
            return [(p, v[1])]
        if v == ANY:
            return [(p, True), (p.copy(), False)]
        if v[0] == "yes":
            return self.either(p, v[1], f"(~{v[1]})")
        if v[0] == "le":
            return self.at_most(p, v[1], v[2], v[3])
        if v[0] == "same":
            return self.same(p, v[1], v[2], v[3])
        raise Refused(f"not a test: {v}")

    def either(self, p, yes, no, other=False):
        """Split on a test. `other` exchanges the answers."""
        out = []
        for text, against, answer in ((yes, no, True), (no, yes, False)):
            if text in p.tests:
                return [(p, answer != other)]
            if against in p.tests:
                continue
            q = p.copy()
            q.test(text)
            out.append((q, answer != other))
        return out

    def is_nat(self, p, v):
        return v[0] in ("nat", "natural") or (v[0] == "int" and v[1] >= 0) or (v[0] == "raw" and v[1:] in p.nat)

    def text(self, v):
        return numeral(v[1]) if v[0] == "int" else v[1]

    def at_most(self, p, a, b, other):
        """a <= b, with subtractions moved across."""
        left, right = [a], [b]
        if a[0] == "diff":
            left, right = [a[1]], [b, a[2]]
        elif b[0] == "diff":
            left, right = [a, b[2]], [b[1]]
        every = left + right
        if len(every) == 2 and a[0] == b[0] == "int":
            return [(p, (a[1] <= b[1]) != other)]
        if any(v[0] not in ("nat", "raw", "int") or (v[0] == "int" and abs(v[1]) >= LARGEST) for v in every):
            return [(p, True), (p.copy(), False)]
        if len(every) == 2 and a[0] == "int" and a[1] < 0 and self.is_nat(p, b):
            return [(p, not other)]
        if any(v[0] == "int" and v[1] < 0 for v in every):
            return [(p, True), (p.copy(), False)]
        text = "({} <= {})".format(*(self.text(s[0]) if len(s) == 1 else f"({self.text(s[0])} + {self.text(s[1])})" for s in (left, right)))
        out = []
        for low, high, fact, answer in ((left, right, text, True), (right, left, f"(~{text})", False)):
            q = p.copy()
            # low <= high (or <): if low is a natural number, so is high
            if all(self.is_nat(q, v) for v in low):
                if len(high) == 1 and high[0][0] == "raw":
                    q.natural({high[0][1:]})
                if all(self.is_nat(q, v) for v in high):
                    against = f"(~{text})" if answer else text
                    if fact in q.tests:
                        return [(q, answer != other)]
                    if against in q.tests:
                        continue
                    if not fact.startswith("(0 <= "):
                        q.test(fact)
            if not all(self.is_nat(q, v) for v in every) and all(v[0] == "raw" and v[2] == "" or self.is_nat(q, v) for v in every):
                q.later.append((tuple(sorted(v[1:] for v in every if v[0] == "raw")), fact))
            if fact == "(~(0 <= " + self.text(high[0]) + "))" or (not answer and left == [("int", 0)] and self.is_nat(p, right[0])):
                continue                # nothing natural is below 0
            out.append((q, answer != other))
        return out

    def same(self, p, a, b, other):
        text = f"({self.text(a)} = {self.text(b)})"
        out = []
        for answer in (True, False):
            q = p.copy()
            if answer and (self.is_nat(q, a) or self.is_nat(q, b)):
                q.natural({v[1:] for v in (a, b) if v[0] == "raw"})
            if self.is_nat(q, a) and self.is_nat(q, b):
                q.test(text if answer else f"(~{text})")
            out.append((q, answer != other))
        return out

    # -- values: a list of (path, value)

    def value(self, p, e):
        kind = e[0]
        if kind == "num":
            return [(p, ("int", e[1]))]
        if kind == "name":
            if e[1] in ("true", "false"):
                return [(p, ("bool", e[1] == "true"))]
            if e[1] in p.scope:
                return [(p, p.scope[e[1]])]
            if e[1] == LAST and self.consts[LAST] > 0:
                return [(p, ("nat", "tm"))]
            if e[1] in self.consts:
                return [(p, ("int", self.consts[e[1]]))]
            if e[1].startswith("STR_"):
                return [(p, ("string", e[1]))]
            raise Refused(f"unknown name {e[1]}")
        if kind == "field":
            if e[1] == ("name", "GateState"):
                return [(p, ("state", e[2]))]
            if e[1] == ("name", "GateAnswer"):
                return [(p, ANY)]
            if e[1] == ("name", "MotorOutput"):
                return [(p, ("out", e[2], ANY, ANY))]
            return [(q, self.field(q, v, e[2])) for q, v in self.value(p, e[1])]
        if kind == "at":
            return [(r, self.element(a, i)) for q, a in self.value(p, e[1]) for r, i in self.value(q, e[2])]
        if kind == "un":
            if e[1] == "!":
                return [(q, ("bool", b)) for q, b in self.decide(p, e)]
            return [(q, ("int", -v[1]) if v[0] == "int" else ANY) for q, v in self.value(p, e[2])]
        if kind == "bin":
            if e[1] in ("&&", "||"):
                return [(q, ("bool", b)) for q, b in self.decide(p, e)]
            return [(r, self.binary(e[1], a, b)) for q, a in self.value(p, e[2]) for r, b in self.value(q, e[3])]
        if kind == "call":
            return self.call(p, e)
        if kind == "new" and e[1] in OTHERS:
            out = [(p, OTHER)]
            for x in e[2].values():
                out = [(r, OTHER) for q, _ in out for r, _ in self.value(q, x)]
            return merged(out)
        raise Refused(f"cannot evaluate {e}")

    def field(self, p, v, name):
        if v[0] == "gate":
            if name in STATE:
                return self.current(p.state[name], name)
            return {"joints": ("joints",), "times": ("times",), "leases": OTHER, "touch": OTHER}.get(name, ANY)
        if v[0] == "times":
            return ("nat", "st") if name == "stop_time" else ANY
        if v[0] == "joint":
            if name == "limits":
                return ("limits", v[1])
            if name in JOINT and v[1] and p.joints == "same" and not p.wrote:
                return ("nat", f"(k {JOINT[name]} {v[1]})")
            return ANY
        if v[0] == "limits":
            if name not in LIMITS:
                return ANY
            return ("nat", f"({LIMITS[name]} {v[1]})") if v[1] else ("natural", "?")
        if v[0] == "command":
            return ("raw", f"({COMMAND[name]} {v[1]})", v[2]) if name in COMMAND and v[1] else ANY
        if v == OTHER:
            return ANY
        raise Refused(f"a field, {name}, of {v}")

    def current(self, v, name):
        if v[0] == "start":
            if name == "state":
                return ("state now", v[1])
            return ("yes", f"({v[1]} = YES)") if name == "lowering" else ("nat", v[1])
        return v

    def element(self, a, i):
        w, loop = None, None
        if i[0] == "place":
            w, loop = i[1:]
        elif i[0] == "raw":
            w = i[1]
        if a[0] == "joints":
            return ("joint", w)
        if a[0] == "commands":
            return ("command", w if loop else None, loop)
        if a == OTHER:
            return OTHER
        if a == ANY:
            return ANY
        raise Refused(f"an element of {a}")

    def binary(self, op, a, b):
        if op in ("==", "!="):
            return self.equal(a, b, op == "!=")
        if a[0] == b[0] == "int":
            x, y = a[1], b[1]
            table = {"+": x + y, "-": x - y, "*": x * y}
            if op in table:
                return ("int", table[op])
        if op in ("<=", ">=", "<", ">"):
            low, high, other = {"<=": (a, b, False), ">=": (b, a, False), "<": (b, a, True), ">": (a, b, True)}[op]
            return ("le", low, high, other)
        if op == "-" and a[0] in ("nat", "raw") and b[0] in ("nat", "raw"):
            return ("diff", a, b)
        return ANY

    def equal(self, a, b, other):
        kinds = {a[0], b[0]}
        if kinds == {"state"}:
            return ("bool", (a[1] == b[1]) != other)
        if kinds == {"state", "state now"}:
            now, name = (a, b) if a[0] == "state now" else (b, a)
            return ("which", now[1], name[1], other)
        if kinds == {"string"}:
            return ("bool", (a[1] == b[1]) != other)
        if kinds <= {"nat", "raw"}:
            return ("same", a, b, other)
        if kinds == {"int"}:
            return ("bool", (a[1] == b[1]) != other)
        if "gate" in kinds or "joint" in kinds:
            raise Refused(f"cannot compare {a} with {b}")
        if a[0] in ("nat", "int") and b[0] in ("nat", "int") and min(x[1] for x in (a, b) if x[0] == "int") >= 0:
            return ("same", a, b, other)
        return ANY

    # -- calls

    def call(self, p, e):
        if e[1][0] == "field":
            of, name = e[1][1], e[1][2]
            if of == ("name", "GateAnswer") or of == ("name", "MotorOutput"):
                paths = [(p, [])]
                for a in e[2]:
                    paths = [(r, vs + [v]) for q, vs in paths for r, v in self.value(q, a)]
                if of[1] == "GateAnswer":
                    return [(q, ANY) for q, _ in paths]
                return [(q, ("out", name, *self.told(name, vs))) for q, vs in paths]
            out = []
            for q, v in self.value(p, of):
                if name == "len" and not e[2]:
                    out.append((q, {"joints": ("nat", "jn"), "commands": ("nat", "n")}.get(v[0], ANY)))
                    if v[0] not in ("joints", "commands", "other", "any"):
                        raise Refused(f"the length of {v}")
                elif v == OTHER and name in ("clear", "push", "remove_at"):
                    paths = [q]
                    for a in e[2]:
                        paths = [s for r in paths for s, _ in self.value(r, a)]
                    out += [(r, OTHER) for r in paths]
                else:
                    raise Refused(f"cannot read the call {name} of {v}")
            return merged(out)
        name = e[1][1]
        if name not in self.fns:
            raise Refused(f"{name} is not in the file")
        f = self.fns[name]
        if len(f.params) != len(e[2]):
            raise Refused(f"{name}: wrong number of arguments")
        paths = [(p, [])]
        for (kind, _), a in zip(f.params, e[2]):
            paths = [(r, vs + [self.typed(kind, v)]) for q, vs in paths for r, v in self.value(q, a)]
        if name not in ENTERED:
            if not self.asks_only(f):
                raise Refused(f"{name} writes, and is called")
            return merged([(q, ANY) for q, _ in paths])
        out = []
        for q, vs in paths:
            inner = q.copy()
            inner.scope = {n: v for (_, n), v in zip(f.params, vs)}
            for r, how, v in self.run(inner, body(f)):
                if how in ("break", "continue"):
                    raise Refused(f"{name}: {how} outside a loop")
                r = r.copy()
                r.scope = dict(q.scope)
                out.append((r, NOTHING if how == "next" else v))
        return merged(out)

    @staticmethod
    def told(name, vs):
        """The speed and torque of an answer."""
        if name == "Halt" and len(vs) == 1:
            return ANY, vs[0]
        if name == "Follow" and len(vs) == 3:
            return vs[1], vs[2]
        raise Refused(f"MotorOutput.{name} has changed shape")

    @staticmethod
    def typed(kind, v):
        want = {"Gate": {"gate"}, "GateJoint": {"joint"}, "JointLimits": {"limits"}, "JointCommand": {"command"}, "GateTimes": {"times"},
                "List<JointCommand>": {"commands", "any"}, "GateLease": {"other"}, "TouchLimits": {"other"}}.get(kind)
        if want and v[0] not in want:
            raise Refused(f"a {kind} that is {v}")
        if not want and v[0] in ("gate", "joint", "limits", "times", "joints", "command", "commands", "other"):
            raise Refused(f"{v} becomes a {kind}")
        return v

    # -- statements: a list of (path, "next", "return", "break" or "continue", value returned)

    def run(self, p, stmts):
        live, done = [p], []
        for s in stmts:
            after = []
            for q in live:
                for r, how, v in self.step(q, s):
                    (after if how == "next" else done).append((r, how, v))
            live = [r for r, _, _ in merged(after)]
        return merged(done + [(q, "next", None) for q in live])

    def step(self, p, s):
        if s[0] == "let":
            out = []
            for q, v in self.value(p, s[3]):
                q = q.copy()
                q.scope[s[2]] = self.typed(s[1], v)
                out.append((q, "next", None))
            return out
        if s[0] == "do":
            return [(q, "next", None) for q, _ in self.value(p, s[1])]
        if s[0] in ("break", "continue"):
            return [(p, s[0], None)]
        if s[0] == "return":
            return [(p, "return", NOTHING)] if s[1] is None else [(q, "return", v) for q, v in self.value(p, s[1])]
        if s[0] == "if":
            return [x for q, b in self.decide(p, s[1]) for x in self.run(q, s[2] if b else s[3])]
        if s[0] == "set":
            return [(q, "next", None) for q in self.assign(p, s)]
        if s[0] == "loop":
            return self.loop(p, s)
        raise Refused(f"cannot read the statement {s}")

    def assign(self, p, s):
        _, target, op, e = s
        out = []
        for q, v in self.value(p, e):
            q = q.copy()
            if target[0] == "name":
                if target[1] not in q.scope or q.scope[target[1]][0] in ("gate", "joint", "limits", "command", "other"):
                    raise Refused(f"{target[1]} is made to refer to something else")
                q.scope[target[1]] = v if op == "=" else ANY
                out.append(q)
                continue
            if target[0] != "field":
                raise Refused(f"cannot tell what is written: {target}")
            for r, of in self.value(q, target[1]):
                out.append(self.write(r.copy(), of, target[2], op, v))
        return out

    def write(self, p, of, name, op, v):
        if name in FIXED or of[0] not in ("gate", "joint", "other"):
            raise Refused(f"{name} of {of} is written")
        if of[0] == "gate" and name in STATE:
            if op != "=":
                raise Refused(f"{name} is counted up")
            if name == "state" and v[0] == "state" or name == "lowering" and v[0] == "bool":
                p.state[name] = v
            elif name in ("clock", "stop_began") and self.is_nat(p, v):
                p.state[name] = ("nat", self.text(v))
            else:
                raise Refused(f"cannot state what is written to {name}: {v}")
        if of[0] == "joint" and name in JOINT:
            if op != "=" or not self.is_nat(p, v):
                raise Refused(f"a joint's {name} may become negative, or is not known: {v}")
            p.wrote.append((of[1], name, self.text(v)))
        return p

    # -- loops

    def loop(self, p, s):
        _, first, cond, step, inside = s
        entry = p.copy()
        for name in assigned(inside):
            if name in entry.scope:
                entry.scope[name] = ANY
        if p.wrote or len(first) != 1 or first[0][:2] != ("let", "int") or step != [("set", ("name", first[0][2]), "+=", ("num", 1))]:
            raise Refused("a loop that does not count up, or in a loop that writes")
        i = first[0][2]
        if i in p.scope or i in assigned(inside):
            raise Refused(f"the loop counter {i} is used twice")
        end = None
        if first[0][3] == ("num", 0) and cond[:3] == ("bin", "<", ("name", i)):
            ends = self.value(entry, cond[3])
            if len(ends) == 1 and ends[0][1][0] == "nat" and ends[0][1][1] in ("jn", "n"):
                end = ends[0][1][1]
        loop = end or repr(cond)
        entry.scope[i] = ("place", "w", loop) if end or first[0][3] == ("num", 0) else ("place", None, loop)
        outs = self.run(entry.copy(), inside)
        if any(q.state != entry.state for q, _, _ in outs):
            return self.around(p, entry, i, inside)
        if any(q.wrote for q, _, _ in outs):
            return self.each_joint(p, entry, end, outs)
        # Nothing modelled is written. Leaving early says nothing; going round says it of each.
        away = [(self.left(p, entry), "return", v) for _, how, v in outs if how == "return"]
        rounds = [q for q, how, _ in outs if how in ("next", "continue")]
        if any(how == "break" for _, how, _ in outs):
            away.append((self.left(p, entry), "next", None))
        after = self.left(p, entry)
        if rounds:
            new = [[t for t in q.tests if t not in entry.tests] for q in rounds]
            if end and all(new):
                each = " \\/ ".join("(" + " /\\ ".join(ts) + ")" if len(ts) > 1 else ts[0] for ts in new)
                after.test(f"(!w. ~({end} <= w) ==> {each})")
            after.natural({x for x in set.intersection(*(q.nat for q in rounds)) if x[1] == loop})
        away.append((after, "next", None))
        return merged(away)

    @staticmethod
    def left(p, entry):
        """The path after a loop of which nothing is said."""
        q = p.copy()
        q.scope = {n: entry.scope[n] for n in p.scope}
        return q

    def around(self, p, entry, i, inside):
        """A loop that writes the gate's own fields: every state that any number of rounds can reach."""
        start = entry.copy()
        start.scope[i] = ("place", None, "")
        reached, todo, ended = {start.key(): start}, [start], []
        while todo:
            for q, how, v in self.run(todo.pop().copy(), inside):
                if q.wrote:
                    raise Refused("a loop writes to the gate and to its joints")
                q = q.copy()
                q.scope = {n: start.scope[n] for n in start.scope}
                if how in ("return", "break"):
                    ended.append((q, "next" if how == "break" else how, v))
                elif q.key() not in reached:
                    reached[q.key()] = q
                    todo.append(q)
            if len(reached) > 200:
                raise Refused("a loop reaches too many states")
        out = []
        for q, how, v in ended + [(q, "next", None) for q in reached.values()]:
            q = q.copy()
            q.scope = {n: entry.scope[n] for n in p.scope}
            out.append((q, how, v))
        return merged(out)

    def each_joint(self, p, entry, end, outs):
        q = self.left(p, entry)
        if p.joints != "same":
            raise Refused("joints are written by two loops")
        known = all(w == "w" for r, _, _ in outs for w, _, _ in r.wrote)
        if len(outs) != 1 or outs[0][1] != "next":
            raise Refused("a loop that writes to joints and may leave early")
        if not end or not known:
            q.joints = "any"
            return [(q, "next", None)]
        last = {name: text for _, name, text in outs[0][0].wrote}
        says = []
        for name, field in JOINT.items():
            was = f"(t {field} w = k {field} w)"
            if name not in last:
                says.append(f"(!w. {was})")
            elif end == "jn":
                says.append(f"(!w. ~(jn <= w) ==> (t {field} w = {last[name]}))")
            else:
                says.append(f"(!w. {was} \\/ (~(n <= w) /\\ (t {field} w = {last[name]})))")
        q.joints = says
        return [(q, "next", None)]


# "k Gate_state 0 is this state", with what is already known of it
_split = Runner.split


def split(self, p, v):
    if v[0] != "which":
        return _split(self, p, v)
    _, now, name, other = v
    texts = {s: f"({now} = STATE_{s})" for s in STATES}
    for s in STATES:
        if texts[s] in p.tests:
            return [(p, (s == name) != other)]
    return self.either(p, texts[name], f"(~{texts[name]})", other)


Runner.split = split


def assigned(s):
    out = set()
    if isinstance(s, (tuple, list)):
        if len(s) and s[0] == "set" and s[1][0] == "name":
            out.add(s[1][1])
        for x in s:
            out |= assigned(x)
    return out


# ---- Writing the terms ----

def case_parts(p, out):
    parts = list(p.tests)
    if out:
        parts.append(f"(o = OUT_{out[1]})")
        for name, v in (("os", out[2]), ("oq", out[3])):
            if v[0] == "nat":
                parts.append(f"({name} = {v[1]})")
    for f, field in STATE.items():
        v = p.state[f]
        text = {"start": lambda: v[1], "nat": lambda: v[1], "state": lambda: "STATE_" + v[1], "bool": lambda: "YES" if v[1] else "NO"}[v[0]]()
        parts.append(f"(t {field} 0 = {text})")
    if p.joints == "same":
        parts += [f"(!w. t {f} w = k {f} w)" for f in JOINT.values()]
    elif p.joints != "any":
        parts += p.joints
    return parts


def fewer(cases):
    """The same cases, said more briefly: a case that says all that another says, and more, adds nothing;
    and two that differ only in one test, which one passes and the other fails, are one without it."""
    cases = [list(dict.fromkeys(c)) for c in cases]
    while True:
        kept = []
        for n, c in enumerate(cases):
            if not any(set(d) < set(c) or (m < n and set(d) == set(c)) for m, d in enumerate(cases)):
                kept.append(c)
        pair = next(((c, d, t) for c in kept for t in c for d in kept if f"(~{t})" in d and set(c) - {t} == set(d) - {f"(~{t})"}), None)
        if not pair:
            return ["(" + " /\\ ".join(c) + ")" for c in kept]
        c, d, t = pair
        cases = [[x for x in c if x != t] if k is c else k for k in kept if k is not d]


def operation(run, f):
    p = Path()
    for kind, name in f.params:
        p.scope[name] = {"Gate": ("gate",), "List<JointCommand>": ("commands",)}.get(kind, ANY)
        if (kind, name) == ("int", "now"):
            p.scope[name] = ("raw", "now", "")
        if (kind, name, f.name) == ("int", "i", "gate_output"):
            p.scope[name] = ("raw", "x", "")
        if kind in ("GateJoint", "JointLimits", "GateTimes"):
            raise Refused(f"{f.name} is given a part of a gate")
    if ("int", "now") not in f.params:
        raise Refused(f"{f.name} writes and is not told the time")
    cases = []
    for q, _, v in run.run(p, body(f)):
        out = v if f.name == "gate_output" else None
        if out is not None and out[0] != "out":
            raise Refused(f"{f.name} answers {out}")
        cases.append(case_parts(q, out))
    return fewer(cases)


def start(run, fns):
    """What gate_new makes: the tests that its limits have passed, and the state it starts in."""
    f = fns["gate_new"]
    if f.params != [("List<JointLimits>", "limits"), ("List<TouchLimits>", "touch"), ("GateTimes", "times")]:
        raise Refused("gate_new has changed shape")
    p = Path()
    p.scope = {"times": ("given times",), "limits": OTHER, "touch": OTHER}
    rules, made = [], None
    was = run.field

    def field(q, v, name):
        if v == ("given times",):
            return ("raw", "st", "") if name == "stop_time" else ANY
        if v == ("given limits",):
            return ("raw", f"({LIMITS[name]} w)", "jn") if name in LIMITS else ANY
        return was(q, v, name)
    run.field = field

    def passed(q, cond, stop):
        """The one path on which the gate is not refused."""
        if stop not in ([("return", ("name", "none"))],):
            raise Refused("gate_new: a test that does not refuse")
        on = [r for r, b in run.decide(q, cond) if not b]
        both = set.intersection(*(set(r.tests) for r in on))
        r = on[0]
        r.tests = [t for t in r.tests if t in both]
        r.nat = set.intersection(*(x.nat for x in on))
        return r
    stmts = body(f)
    for s in stmts[:-1]:
        if s[0] == "if" and not s[3]:
            p = passed(p, s[1], s[2])
        elif s[0] == "let" and s[3][0] == "new" and not s[3][2]:
            p.scope[s[2]] = OTHER
        elif s[0] == "loop" and s[2] == ("bin", "<", ("name", "i"), ("call", ("field", ("name", "limits"), "len"), [])):
            head, test, push = s[4] if len(s[4]) == 3 else (None, None, None)
            if made or head != ("let", "JointLimits", "l", ("at", ("name", "limits"), ("name", "i"))) or test is None or test[0] != "if" or test[3]:
                raise Refused("gate_new: the loop over the joints has changed shape")
            q = Path()
            q.scope = {"l": ("given limits",)}
            typed, run.typed = run.typed, lambda kind, v: v
            q = passed(q, test[1], test[2])
            run.typed = typed
            missing = [n for n, sym in LIMITS.items() if (f"({sym} w)", "jn") not in q.nat]
            if missing:
                raise Refused(f"gate_new: {missing} may be negative")
            rules = q.tests
            made = push
        elif s[0] == "loop" and s[2] == ("bin", "<", ("name", "i"), ("call", ("field", ("name", "touch"), "len"), [])):
            if "joints" in repr(s) or "limits'" in repr(s):
                raise Refused("gate_new: the loop over the touch sensors has changed shape")
        else:
            raise Refused(f"gate_new: cannot read {s}")
    run.field = was
    if ("st", "") not in p.nat:
        raise Refused("gate_new: the stop time may be negative")
    if made is None or made[0] != "do" or made[1][1] != ("field", ("name", "joints"), "push") or made[1][2][0][:2] != ("new", "GateJoint"):
        raise Refused("gate_new: how a joint is made")
    joint = made[1][2][0][2]
    copied = joint["limits"]
    if copied[:2] != ("new", "JointLimits") or any(v != ("field", ("name", "l"), n) for n, v in copied[2].items()):
        raise Refused("gate_new: the limits are not copied as they are")
    if any(joint[n] != ("num", 0) for n in JOINT):
        raise Refused("gate_new: a joint does not start at rest")
    last = stmts[-1]
    if last[0] != "return" or last[1][:2] != ("new", "Gate"):
        raise Refused("gate_new does not end by making a gate")
    gate = last[1][2]
    times = gate["times"]
    if times[:2] != ("new", "GateTimes") or any(v != ("field", ("name", "times"), n) for n, v in times[2].items()) or gate["joints"] != ("name", "joints"):
        raise Refused("gate_new: the times or joints are not those that were checked")
    values = {"state": {("field", ("name", "GateState"), s): f"STATE_{s}" for s in STATES}, "lowering": {("name", "true"): "YES", ("name", "false"): "NO"}}
    begins = []
    for n, field_name in STATE.items():
        text = values.get(n, {("num", 0): "0"}).get(gate[n])
        if text is None:
            raise Refused(f"gate_new: how {n} starts")
        begins.append(f"(k {field_name} 0 = {text})")
    begins += [f"(!w. k {n} w = 0)" for n in JOINT.values()]
    each = "(!w. ~(jn <= w) ==> " + " /\\ ".join(rules) + ")"
    return " /\\ ".join(p.tests + [each]), " /\\ ".join(begins)


def one_way(root, src):
    """Gates are made, and motors told what to do, in one place each, and no other file changes a gate."""
    if len(re.findall(r"\bnew Gate\{", src)) != 1 or len(re.findall(r"\bnew GateJoint\{", src)) != 1:
        raise Refused("a gate is made in more than one place")
    without = src.replace(re.search(r"^export MotorOutput gate_output\(.*?^\}", src, re.S | re.M).group(0), "")
    if "MotorOutput." in without:
        raise Refused("the motors are told what to do outside gate_output")
    names = "|".join(list(STATE) + ["joints", "limits", "times", "leases", "touch", "holder", "stop_time"] + list(LIMITS))
    for path in sorted(glob.glob(os.path.join(root, "kernel", "**", "*.cap"), recursive=True)):
        rel = os.path.relpath(path, root)
        if rel == SOURCE or path.endswith("_tests.cap"):
            continue
        text = re.sub(r"//[^\n]*", "", open(path).read())
        if "motion_gate.cap" not in text:
            continue
        if re.search(rf"\bnew Gate(Joint)?\{{|\bMotorOutput\.|\b(gate|g)\.({names})\b[^;={{}}]*(?:<<|>>|(?<![!<>]))=(?!=)|\.({names})\.(push|clear|remove_at)\(", text):
            raise Refused(f"{rel} may make or change a gate, or drive a motor without one")


def generate(root):
    raw = open(os.path.join(root, SOURCE)).read()
    src = without_strings(raw)
    for name, want in (("GateState", STATES), ("MotorOutput", OUTPUTS)):
        text = re.search(rf"^export enum {name} \{{(.*?)\}}$", src, re.S | re.M).group(1)
        if re.findall(r"(\w+)(?:\([^)]*\))?\s*(?:,|$)", text.strip()) != want:
            raise Refused(f"{name} has changed")
    consts = {n: int(v, 0) for n, v in re.findall(r"^(?:export )?const int (\w+) = (-?\w+);", src, re.M)}
    fns = functions(src)
    one_way(root, src)
    run = Runner(fns, consts)
    ops = [f for f in fns.values() if f.exported and any(k == "Gate" for k, _ in f.params) and not run.asks_only(f)]
    for f in fns.values():
        if f.exported and f not in ops and f.name != "gate_new" and (not run.asks_only(f) or "Gate" not in [k for k, _ in f.params]):
            raise Refused(f"{f.name} is exported and is not an operation")
    if {"gate_output", "gate_reset"} - {f.name for f in ops}:
        raise Refused("gate_output or gate_reset is missing")
    rules, begins = start(run, fns)
    out = [f"// Generated by tools/hol_gate_ops.py from {SOURCE}: do not edit.", "//",
           "// What each operation of the motion gate does to its power state, as HOL terms. The tool's first",
           "// lines say how the source is read; lib/hol/motion_gate.cap uses the terms.", "",
           "// What gate_new requires of a gate's limits.", f"export string gate_rules() {{ return {quoted(rules)}; }}", "",
           "// The state it starts in.", f"export string gate_start() {{ return {quoted(begins)}; }}", ""]

    def listed(name, items, about):
        out.append(f"// {about}")
        out.append(f"export List<string> {name}() {{")
        out.append("    List<string> out = new List<string>();")
        out.extend(f"    out.push({quoted(i)});" for i in items)
        out.extend(["    return out;", "}", ""])
    listed("gate_fields", FIELDS, "The fields of a state.")
    listed("gate_ops", [f.name for f in ops], "The operations, in the order of the source.")
    out += ["// The cases of an operation that takes state k to state t.",
            "export List<string> gate_cases(string op) {", "    List<string> out = new List<string>();"]
    for f in ops:
        out.append(f'    if (op == "{f.name}") {{')
        out.extend(f"        out.push({quoted(c)});" for c in operation(run, f))
        out.append("    }")
    out += ["    return out;", "}"]
    return "\n".join(out) + "\n"


def main():
    root = sys.argv[1]
    path = os.path.join(root, OUTPUT)
    try:
        text = generate(root)
    except Refused as why:
        print(f"{SOURCE}: {why}")
        return 1
    if "--check" in sys.argv:
        if not os.path.exists(path) or open(path).read() != text:
            print(f"{OUTPUT} is out of date: run python3 tools/hol_gate_ops.py .")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    open(path, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
