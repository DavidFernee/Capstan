#!/usr/bin/env python3
"""Generate lib/hol/kernel_ops.cap: what each operation of kernel/helm/objects.cap does to the
kernel's record of authority, as HOL terms read from the source. lib/hol/authority_kernel.cap
proves its theorems about these terms, so no operation is copied by hand.

A state k is a table of numbers: `k Slot_serial s` is the `serial` of slot s. Every number is
stored one higher than the kernel has it, so that OBJ_NONE (-1) is 0. MODELLED names the fields a
state has. Those are all the fields that decide who holds what; the functions that decide it
(FACTS) are refused if they read any other.

An operation is any exported function that takes the kernel. Each is run on symbols, one path at a
time, and a path becomes one case of the operation:
  - `t = k`, where the path writes no modelled field;
  - the tests the path has passed and the writes it has made, in order; or
  - the tests alone, where the path has passed a test for a power (POWERS). What such a path goes on
    to do is not described: the state after it may be anything.
A test that cannot be written with modelled fields is left out. That only adds behaviour, so what is
proved of the terms holds of the kernel. A function that writes no modelled field and is not in
FACTS is not entered; its result may be anything.

What must be trusted here is this reading of the source: the subset of Capstan below, in which an
ObjPage or ObjSlot variable is a reference to a place in the kernel's lists. Whatever the subset
does not cover is an error, never a guess. Arithmetic that would overflow stops the kernel, so it
is not a case.

usage: hol_kernel_ops.py ROOT            write the file
       hol_kernel_ops.py ROOT --check    exit 1 if the file is not what this would write
"""
import glob
import os
import re
import sys

SOURCE = "kernel/helm/objects.cap"
OUTPUT = "lib/hol/kernel_ops.cap"
MODELLED = {
    "Slot": ["used", "serial", "object", "epoch", "rights", "badge", "parent", "parent_serial",
             "parent_withdrawn", "withdrawn"],
    "Page": ["epoch", "cnode", "cnode_epoch", "kind", "owner", "reclaimed", "pages"],
}
FIELDS = [f"{kind}_{f}" for kind in ("Slot", "Page") for f in MODELLED[kind]]
POWERS = ["MAY_GRANT", "MAY_FILL", "MAY_RETYPE", "MAY_RECLAIM", "MAY_CONFIGURE"]
# Read-only functions whose answers matter. `alive` and `slot_in` stay symbols, al and si, given
# only the fields they read; the rest are defined by their own source.
FACTS = {"alive": ["Page_kind", "Page_owner", "Page_reclaimed"], "slot_in": ["Page_pages"],
         "own_slot": None, "slot_works": None}
ENTERED = {"check", "object_in"}        # read-only, entered so that their tests are seen
REFS = {"ObjPage": "Page", "ObjSlot": "Slot"}


class Refused(Exception):
    pass


# ---- Reading the source ----

TOKEN = re.compile(r"\s+|//[^\n]*|(\d+|\w+|\+=|-=|==|!=|<=|>=|&&|\|\||[-+*/%<>=!&|.,;:?(){}\[\]])")


def tokens(text):
    out, at = [], 0
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise Refused(f"cannot read {text[at:at + 20]!r}")
        if m.group(1):
            out.append(m.group(1))
        at = m.end()
    return out


BINARY = [["||"], ["&&"], ["|"], ["&"], ["==", "!="], ["<", ">", "<=", ">="], ["+", "-"], ["*", "/", "%"]]


class Reader:
    """Statements and expressions of one function body, as tuples."""

    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self, n=0):
        return self.t[self.i + n] if self.i + n < len(self.t) else ""

    def take(self, want=None):
        got = self.peek()
        if want is not None and got != want:
            raise Refused(f"expected {want!r}, found {got!r} near {' '.join(self.t[max(0, self.i - 8):self.i + 4])}")
        self.i += 1
        return got

    def block(self):
        if self.peek() != "{":
            return [self.statement()]
        self.take("{")
        out = []
        while self.peek() != "}":
            out.append(self.statement())
        self.take("}")
        return out

    def statement(self):
        word = self.peek()
        if word == "if":
            self.take()
            self.take("(")
            cond = self.expr()
            self.take(")")
            then = self.block()
            other = []
            if self.peek() == "else":
                self.take()
                other = self.block()
            return ("if", cond, then, other)
        if word == "while":
            self.take()
            self.take("(")
            cond = self.expr()
            self.take(")")
            return ("loop", [], cond, [], self.block())
        if word == "for":
            self.take()
            self.take("(")
            first = self.simple()
            self.take(";")
            cond = self.expr()
            self.take(";")
            step = self.simple()
            self.take(")")
            return ("loop", [first], cond, [step], self.block())
        if word == "return":
            self.take()
            value = None if self.peek() == ";" else self.expr()
            self.take(";")
            return ("return", value)
        s = self.simple()
        self.take(";")
        return s

    def simple(self):
        if re.match(r"[A-Za-z]", self.peek()) and re.match(r"[A-Za-z_]", self.peek(1)):
            kind, name = self.take(), self.take()
            self.take("=")
            return ("let", kind, name, self.expr())
        target = self.expr()
        if self.peek() in ("=", "+=", "-="):
            op = self.take()
            return ("set", target, op, self.expr())
        if target[0] != "call":
            raise Refused(f"a statement that does nothing: {target}")
        return ("do", target)

    def expr(self, level=0):
        if level == len(BINARY):
            return self.unary()
        left = self.expr(level + 1)
        while self.peek() in BINARY[level]:
            op = self.take()
            right = self.expr(level + 1)
            if op in "|&" and any(x[0] == "bin" and x[1] in ("==", "!=", "<", ">", "<=", ">=") for x in (left, right)):
                raise Refused("a comparison beside & or | needs parentheses")
            left = ("bin", op, left, right)
        return left

    def unary(self):
        if self.peek() in ("!", "-"):
            return ("un", self.take(), self.unary())
        if self.peek() == "(":
            self.take()
            e = self.expr()
            self.take(")")
        elif self.peek().isdigit():
            e = ("num", int(self.take()))
        elif re.match(r"[A-Za-z_]", self.peek()):
            e = ("name", self.take())
        else:
            raise Refused(f"unexpected {self.peek()!r}")
        if e == ("name", "new"):
            raise Refused("an operation creates an object")
        while self.peek() in (".", "[", "("):
            mark = self.take()
            if mark == ".":
                e = ("field", e, self.take())
            elif mark == "[":
                e = ("at", e, self.expr())
                self.take("]")
            else:
                args = []
                while self.peek() != ")":
                    args.append(self.expr())
                    if self.peek() == ",":
                        self.take()
                self.take(")")
                e = ("call", e, args)
        return e


class Function:
    def __init__(self, exported, result, name, params, body):
        self.exported, self.result, self.name, self.params, self.text = exported, result, name, params, body
        self.read = None

    def body(self):
        if self.read is None:
            r = Reader(tokens(self.text))
            self.read = r.block()
            if r.peek():
                raise Refused(f"{self.name}: text after its end")
        return self.read


def functions(src):
    out = {}
    for m in re.finditer(r"^(export )?([\w<>?]+) (\w+)\(([^)]*)\) (\{[^\n]*\}$|\{$.*?^\})", src, re.S | re.M):
        params = [tuple(p.split()) for p in m.group(4).split(",")] if m.group(4).strip() else []
        if m.group(3) in out:
            raise Refused(f"two functions named {m.group(3)}")
        out[m.group(3)] = Function(bool(m.group(1)), m.group(2), m.group(3), params, m.group(5))
    declared = re.findall(r"^(?:export )?[\w<>?]+ (\w+)\(", src, re.M)
    if sorted(declared) != sorted(out):
        raise Refused("a function was missed: " + ", ".join(set(declared) ^ set(out)))
    return out


# ---- What a function may write ----

class Writes:
    """The fields each function writes, itself or through what it calls."""

    def __init__(self, fns):
        self.fns, self.known = fns, {}

    def of(self, name):
        if name not in self.known:
            self.known[name] = set()        # no recursion in the kernel: checked just below
            f = self.fns[name]
            scope = dict((n, t) for t, n in f.params)
            found = set()
            self.walk(f.body(), scope, found, name)
            self.known[name] = found
        return self.known[name]

    def walk(self, body, scope, found, name):
        for s in body:
            if s[0] == "let":
                if s[2] in scope and scope[s[2]] != s[1]:
                    raise Refused(f"{name}: {s[2]} has two types")
                scope[s[2]] = s[1]
                self.calls(s[3], found, name)
            elif s[0] == "set":
                self.calls(s[1], found, name)
                self.calls(s[3], found, name)
                found |= target_field(s[1], scope, name)
            elif s[0] == "if":
                self.calls(s[1], found, name)
                self.walk(s[2], scope, found, name)
                self.walk(s[3], scope, found, name)
            elif s[0] == "loop":
                self.walk(s[1], scope, found, name)
                self.calls(s[2], found, name)
                self.walk(s[4] + s[3], scope, found, name)
            elif s[1] is not None:
                self.calls(s[1], found, name)

    def calls(self, e, found, name):
        if not isinstance(e, tuple):
            return
        if e[0] == "call":
            if e[1][0] == "name":
                if e[1][1] not in self.fns:
                    raise Refused(f"{name} calls {e[1][1]}, which is not in the file")
                if e[1][1] == name:
                    raise Refused(f"{name} calls itself")
                found |= self.of(e[1][1])
            elif not (e[1][0] == "field" and e[1][2] == "len" and not e[2]):
                raise Refused(f"{name}: a method call other than len()")
            else:
                self.calls(e[1][1], found, name)
            for a in e[2]:
                self.calls(a, found, name)
            return
        for part in e[1:]:
            self.calls(part, found, name)


def kind_of(e, scope):
    """Page or Slot, if the expression is a reference to one."""
    if e[0] == "name":
        return REFS.get(scope.get(e[1]))
    if e[0] == "at" and e[1][0] == "field" and e[1][1] == ("name", "k"):
        return {"pages": "Page", "slots": "Slot"}.get(e[1][2])
    return None


def target_field(e, scope, name):
    if e[0] == "name":
        if REFS.get(scope.get(e[1])) or scope.get(e[1]) == "Kernel":
            raise Refused(f"{name} makes {e[1]} refer to something else")
        return set()
    if e[0] == "at" and e[1][0] == "field":
        e = e[1]                            # an element of a list field: X.words[i]
    kind = kind_of(e[1], scope) if e[0] == "field" else None
    if kind is None:
        raise Refused(f"{name}: cannot tell what is written: {e}")
    return {f"{kind}_{e[2]}"}


# ---- Running a function on symbols ----

class Path:
    """One way through: the tests passed, the writes made, and the variables."""

    def __init__(self):
        self.tests, self.writes, self.state, self.scope, self.types = [], [], "k", {}, {}
        self.power = False

    def copy(self):
        p = Path()
        p.tests, p.writes, p.state, p.power = list(self.tests), list(self.writes), self.state, self.power
        p.scope, p.types = dict(self.scope), dict(self.types)
        return p


# Values: ("n", text) a number; ("b", text) a boolean the model can state, or ("b", True/False);
# ("int", n) a known number; ("enum", name); ("ref", kind, text); ("and", a, b) for a & b;
# ("any",) anything at all.
ANY = ("any",)
NOTHING = ("nothing",)      # what a function without a result returns


def number(v):
    if v[0] == "int":
        if v[1] == -1:
            return "0"
        if not 0 <= v[1] <= 1:
            raise Refused(f"the number {v[1]} in a term")
        return "(SUC 0)" if v[1] == 0 else "(SUC (SUC 0))"
    return v[1] if v[0] == "n" else None


class Runner:
    def __init__(self, fns, consts, exact):
        self.fns, self.consts, self.exact = fns, consts, exact
        self.writes, self.fresh, self.vars = Writes(fns), 0, []

    def new(self, base="v"):
        self.fresh += 1
        self.vars.append(f"{base}{self.fresh}")
        return self.vars[-1]

    # -- booleans: a list of (path, True or False)

    def decide(self, p, e):
        if e[0] == "un" and e[1] == "!":
            return [(q, not b) for q, b in self.decide(p, e[2])]
        if e[0] == "bin" and e[1] in ("&&", "||"):
            out = []
            for q, b in self.decide(p, e[2]):
                out += self.decide(q, e[3]) if b == (e[1] == "&&") else [(q, b)]
            return out
        out = []
        for q, v in self.value(p, e):
            out += self.split(q, v)
        return out

    def split(self, p, v):
        if v[0] == "any":
            if self.exact:
                raise Refused("a definition depends on something that is not modelled")
            return [(p, True), (p.copy(), False)]
        if v[0] != "b":
            raise Refused(f"not a boolean: {v}")
        if v[1] in (True, False):
            return [(p, v[1])]
        yes, no = v[1], v[2] if len(v) > 2 else f"(~{v[1]})"
        for known, answer in ((yes, True), (no, False)):
            if known is not None and known in p.tests:
                return [(p, answer)]
        out = []
        for text, answer in ((yes, True), (no, False)):
            q = p.copy()
            if text is not None:
                q.tests.append(text)
            elif self.exact:
                raise Refused("a definition depends on something that is not modelled")
            if answer and len(v) > 3 and v[3]:
                q.power = True
            out.append((q, answer))
        return out

    # -- values: a list of (path, value)

    def value(self, p, e):
        if e[0] == "num":
            return [(p, ("int", e[1]))]
        if e[0] == "name":
            if e[1] in ("true", "false"):
                return [(p, ("b", e[1] == "true"))]
            if e[1] in p.scope:
                return [(p, p.scope[e[1]])]
            if e[1] in self.consts:
                return [(p, ("int", self.consts[e[1]]))]
            raise Refused(f"unknown name {e[1]}")
        if e[0] == "field":
            if e[1][0] == "name" and e[1][1][0].isupper():
                return [(p, ("enum", f"{e[1][1]}.{e[2]}"))]
            return [(q, self.field(q, r, e[2])) for q, r in self.value(p, e[1])]
        if e[0] == "at":
            kind = kind_of(e, p.types)
            out = []
            for q, i in self.value(p, e[2]):
                if kind is None:
                    out.append((q, ANY))            # an element of a message
                    continue
                index = number(i)
                if index is None:
                    index = self.new()
                out.append((q, ("ref", kind, index)))
            return out
        if e[0] == "un":
            if e[1] == "!":
                return [(q, ("b", b)) for q, b in self.decide(p, e)]
            return [(q, ("int", -v[1]) if v[0] == "int" else ANY) for q, v in self.value(p, e[2])]
        if e[0] == "bin":
            if e[1] in ("&&", "||"):
                return [(q, ("b", b)) for q, b in self.decide(p, e)]
            return [(r, self.binary(e[1], a, b)) for q, a in self.value(p, e[2]) for r, b in self.value(q, e[3])]
        if e[0] == "call":
            return self.call(p, e)
        raise Refused(f"cannot evaluate {e}")

    def field(self, p, r, name):
        if r[0] == "any" and name != "len":
            raise Refused(f"a field, {name}, of something unknown")
        if r[0] != "ref":
            raise Refused(f"a field, {name}, of {r}")
        if name not in MODELLED[r[1]]:
            return ANY
        text = f"({p.state} {r[1]}_{name} {r[2]})"
        if f"{r[1]}_{name}" == "Slot_used":
            return ("b", f"({text} = YES)")
        if f"{r[1]}_{name}" == "Page_kind":
            return ANY                              # only `alive`, a symbol here, depends on it
        return ("n", text)

    def binary(self, op, a, b):
        if op in ("==", "!="):
            v = self.equal(a, b)
            if op == "==" or v == ANY:
                return v
            if v[1] in (True, False):
                return ("b", not v[1])
            if len(v) > 3 and v[3]:
                return ("not", v)
            return ("b", v[2] if len(v) > 2 else f"(~{v[1]})", v[1])
        if op == "&" and a[0] != "int":
            return ("and", a, b)
        if a[0] == b[0] == "int":
            x, y = a[1], b[1]
            table = {"|": x | y, "&": x & y, "+": x + y, "-": x - y, "*": x * y}
            if op in table:
                return ("int", table[op])
            return ("b", {"<": x < y, ">": x > y, "<=": x <= y, ">=": x >= y}[op])
        return ANY

    def equal(self, a, b):
        if a[0] == "enum" and b[0] == "enum":
            return ("b", a[1] == b[1])
        if a[0] == "and":
            return self.rights(a[1], a[2], b)
        if ANY in (a, b) or "enum" in (a[0], b[0]):
            return ANY
        if a[0] == b[0] == "int":
            return ("b", a[1] == b[1])
        x, y = number(a), number(b)
        if x is None or y is None:
            raise Refused(f"cannot compare {a} with {b}")
        return ("b", f"({x} = {y})")

    def rights(self, held, asked, b):
        """(held & asked) == asked, or == 0. The model can say that a right is there, not that one is missing."""
        have = number(held)
        if have is None:
            return ANY
        if asked == b and asked[0] == "int":
            bits = [n for n, v in self.consts.items() if n.startswith("MAY_") and v & asked[1]]
            if sum(self.consts[n] for n in bits) != asked[1]:
                raise Refused(f"rights {asked[1]} have no names")
            return ("b", "(" + " /\\ ".join(f"(has {have} {n})" for n in bits) + ")", None, any(n in POWERS for n in bits))
        if asked == b and number(asked) is not None:
            return ("b", f"(!r. has {number(asked)} r ==> has {have} r)", None)
        if b == ("int", 0) and asked[0] == "int":
            bits = [n for n, v in self.consts.items() if n.startswith("MAY_") and v == asked[1]]
            if len(bits) == 1:
                return ("not", ("b", f"(has {have} {bits[0]})", None, bits[0] in POWERS))
        return ANY

    # -- calls

    def call(self, p, e):
        if e[1][0] == "field":                      # X.len()
            return [(p, ANY)]
        name = e[1][1]
        f = self.fns[name]
        if len(e[2]) != len(f.params):
            raise Refused(f"{name}: wrong number of arguments")
        paths = [(p, [])]
        for (kind, _), a in zip(f.params, e[2]):
            if kind == "Kernel":
                if a != ("name", "k"):
                    raise Refused(f"{name}: another kernel")
                paths = [(q, vs + [("kernel",)]) for q, vs in paths]
            else:
                paths = [(r, vs + [v]) for q, vs in paths for r, v in self.value(q, a)]
        out = []
        for q, vs in paths:
            out += self.enter(q, f, vs)
        return out

    def enter(self, p, f, vs):
        if f.name in FACTS:
            nums = [number(v) or self.new() for v in vs[1:]]
            if f.name == "alive":
                return [(p, ("b", f"(al {self.given(p, 'alive')} {nums[0]})"))]
            if f.name == "slot_in":
                return [(p, ("n", f"(si {self.given(p, 'slot_in')} {nums[0]} {nums[1]})"))]
            if f.name == "slot_works":
                return [(p, ("b", f"(SLOT_WORKS al {p.state} {nums[0]})"))]
            c = self.new("c")
            q = p.copy()
            q.tests.append(f"(OWN_SLOT al si {p.state} {nums[0]} {nums[1]} {c})")
            return [(q, ("n", c))]
        modelled = self.writes.of(f.name) & set(FIELDS)
        if not modelled and f.name not in ENTERED:
            return [(p, ANY)]
        inner = p.copy()
        inner.scope = {n: v for (_, n), v in zip(f.params, vs)}
        inner.types = {n: t for t, n in f.params}
        out = []
        for q, v in self.run(inner, f.body()):
            q.scope, q.types = dict(p.scope), dict(p.types)
            out.append((q, NOTHING if v is None else v))
        return merged(out)

    def given(self, p, name):
        return " ".join(f"({p.state} {f})" for f in FACTS[name])

    # -- statements: a list of (path, value returned, or None at the end)

    def run(self, p, body):
        live, done = [p], []
        for s in body:
            step = []
            for q in live:
                if q.power:
                    done.append((q, ANY))
                    continue
                for r, ended, v in self.step(q, s):
                    if ended:
                        done.append((r, v))
                    else:
                        step.append(r)
            live = [q for q, _ in merged([(q, ANY) for q in step])]
        return done + [(q, None) for q in live]

    def step(self, p, s):
        if s[0] == "let":
            out = []
            for q, v in self.value(p, s[3]):
                kind = REFS.get(s[1])
                if kind and not (v[0] == "ref" and v[1] == kind):
                    raise Refused(f"{s[2]} is not a {s[1]}")
                q = q.copy()
                q.scope[s[2]], q.types[s[2]] = v, s[1]
                out.append((q, False, None))
            return out
        if s[0] == "do":
            return [(q, False, None) for q, _ in self.value(p, s[1])]
        if s[0] == "return":
            if s[1] is None:
                return [(p, True, NOTHING)]
            return [(q, True, v) for q, v in self.value(p, s[1])]
        if s[0] == "if":
            out = []
            for q, b in self.decide(p, s[1]):
                if q.power:
                    out.append((q, True, ANY))
                    continue
                types = dict(q.types)
                for r, v in self.run(q, s[2] if b else s[3]):
                    ended = v is not None
                    r.types = types if not ended else r.types
                    out.append((r, ended, v))
            return out
        if s[0] == "set":
            return self.assign(p, s)
        # A loop. It may only change what is not modelled, and may not return.
        found = set()
        self.writes.walk([s], dict(p.types), found, "a loop")
        if found & set(FIELDS):
            raise Refused("a loop writes " + ", ".join(sorted(found & set(FIELDS))) + " without a power")
        if "return" in repr(s):
            raise Refused("a loop returns, in a function that is entered")
        q = p.copy()
        for name in names_set(s):
            if name in q.scope:
                q.scope[name] = ANY
        return [(q, False, None)]

    def assign(self, p, s):
        _, target, op, e = s
        out = []
        for q, v in self.value(p, e):
            q = q.copy()
            if target[0] == "name":
                if op != "=":
                    v = ANY
                q.scope[target[1]] = v
                out.append((q, False, None))
                continue
            field = next(iter(target_field(target, q.types, "an operation")))
            if field not in FIELDS:
                out.append((q, False, None))
                continue
            for r, ref in self.value(q, target[1]):
                here = f"({r.state} {field} {ref[2]})"
                if op == "+=" and v == ("int", 1):
                    text = f"(SUC {here})"
                elif op == "=" and v[0] == "b" and v[1] in (True, False):
                    text = "YES" if v[1] else "NO"
                elif op == "=" and number(v) is not None:
                    text = number(v)
                elif op == "=" and v[0] == "b" and re.fullmatch(r"\((\(\w+ Slot_used \w+\)) = YES\)", v[1]):
                    text = v[1][1:-len(" = YES)")]
                else:
                    raise Refused(f"cannot state what is written to {field}: {v}")
                r = r.copy()
                r.writes.append((r.state, field, ref[2], text))
                r.state = f"k{len(r.writes)}"
                out.append((r, False, None))
        return out


def names_set(s):
    out = set()
    if isinstance(s, (tuple, list)):
        if len(s) and s[0] == "set" and s[1][0] == "name":
            out.add(s[1][1])
        for x in s:
            out |= names_set(x)
    return out


def merged(paths):
    seen, out = set(), []
    for p, v in paths:
        key = repr((p.tests, p.writes, p.power, sorted(p.scope.items()), v))
        if key not in seen:
            seen.add(key)
            out.append((p, v))
    return out


# A value of the form ("not", b): split on b, with the answers exchanged.
_split = Runner.split


def split(self, p, v):
    if v[0] == "not":
        return [(q, not b) for q, b in _split(self, p, v[1])]
    return _split(self, p, v)


Runner.split = split


# ---- Writing the terms ----

def quantified(text, names):
    used = [n for n in names if re.search(rf"\b{n}\b", text)]
    return f"(?{' '.join(used)}. {text})" if used else text


def case_text(p, names):
    parts = list(dict.fromkeys(p.tests))
    states = []
    if p.power and p.writes:
        raise Refused("a modelled field is written before a power is tested")
    if not p.power:
        for i, (before, field, index, value) in enumerate(p.writes):
            after = "t" if i + 1 == len(p.writes) else f"k{i + 1}"
            if after != "t":
                states.append(after)
            parts.append(f"(WRITE {field} {index} {value} {before} {after})")
    return quantified("(" + " /\\ ".join(parts) + ")", names + states)


def operation(fns, consts, f):
    r = Runner(fns, consts, exact=False)
    p = Path()
    for kind, name in f.params:
        if name in ("t", "r", "s", "p", "n", "al", "si", "has") or re.fullmatch(r"[kvc]\d+", name):
            raise Refused(f"{f.name}: the parameter {name} has a name the terms use")
        p.types[name] = kind
        if kind == "Kernel":
            if name != "k":
                raise Refused(f"{f.name}: call the kernel k")
        elif kind == "int":
            r.vars.append(name)
            p.scope[name] = ("n", name)
        else:
            p.scope[name] = ANY
    cases = []
    for q, _ in r.run(p, f.body()):
        cases.append("(t = k)" if not q.writes and not q.power else case_text(q, r.vars))
    return ["(t = k)"] + [c for c in dict.fromkeys(cases) if c != "(t = k)"]


def own_slot(fns, consts):
    r = Runner(fns, consts, exact=True)
    p = Path()
    p.types = {n: t for t, n in fns["own_slot"].params}
    p.scope = {"me": ("n", "p"), "slot": ("n", "n")}
    out = []
    for q, v in r.run(p, fns["own_slot"].body()):
        out.append("(" + " /\\ ".join(q.tests + [f"(s = {number(v)})"]) + ")")
    return "\\al si k p n s. " + " \\/ ".join(out)


def slot_works(fns, consts):
    """The loop, as one round in terms of the rounds after it, and how many rounds there are."""
    f = fns["slot_works"]
    body = f.body()
    if [t for t, _ in f.params] != ["Kernel", "int"] or f.params[1][1] != "at" or len(body) != 3:
        raise Refused("slot_works has changed shape")
    first, loop, last = body
    rounds = ("loop", [("let", "int", "i", ("num", 0))], ("bin", "<=", ("name", "i"), ("name", "OBJ_MAX_DEPTH")),
              [("set", ("name", "i"), "+=", ("num", 1))])
    if first != ("let", "int", "here", ("name", "at")) or loop[:4] != rounds or last != ("return", ("name", "false")):
        raise Refused("slot_works has changed shape")
    r = Runner(fns, consts, exact=True)
    p = Path()
    p.types = {"k": "Kernel", "at": "int", "here": "int"}
    p.scope = {"at": ("n", "a"), "here": ("n", "s"), "i": ANY}
    out = []
    for q, v in r.run(p, loop[4]):
        if v is None:
            if q.scope["here"][0] != "n":
                raise Refused("slot_works: where it goes next")
            out.append("(" + " /\\ ".join(q.tests + [f"(g al k a {number(q.scope['here'])})"]) + ")")
        else:
            for w, b in r.split(q, v):
                if b:
                    out.append("(" + " /\\ ".join(w.tests) + ")")
    return "\\g n al k a s. " + " \\/ ".join(out), consts["OBJ_MAX_DEPTH"] + 1


def reads(fns, name, scope_types):
    """The fields a read-only function reads, for the symbols al and si."""
    found = set()

    def look(e, scope):
        if isinstance(e, list):
            for x in e:
                look(x, scope)
        elif isinstance(e, tuple):
            if e[0] == "let":
                scope[e[2]] = e[1]
            if e[0] == "call" and e[1][0] == "name":
                raise Refused(f"{name} calls {e[1][1]}")
            if e[0] == "field" and kind_of(e[1], scope):
                found.add(f"{kind_of(e[1], scope)}_{e[2]}")
            for x in e[1:]:
                look(x, scope)

    look(fns[name].body(), scope_types)
    return found


def quoted(s):
    return '"' + s.replace("\\", "\\\\") + '"'


def generate(root):
    src = open(os.path.join(root, SOURCE)).read()
    consts = {n: int(v) for n, v in re.findall(r"^export const int (\w+) = (-?\d+);", src, re.M)}
    fns = functions(src)
    writes = Writes(fns)
    if consts["OBJ_NONE"] != -1:
        raise Refused("OBJ_NONE is not -1")
    for name in FACTS:
        if writes.of(name):
            raise Refused(f"{name} writes")
    for name in ("alive", "slot_in"):
        got = reads(fns, name, {n: t for t, n in fns[name].params})
        if got != set(FACTS[name]):
            raise Refused(f"{name} reads {sorted(got)}")
    # Nothing but objects.cap may write the kernel's records, tests apart. plan_trace.cap is one: it
    # spoils a system on purpose, to see that the start's check notices.
    for path in sorted(glob.glob(os.path.join(root, "kernel", "**", "*.cap"), recursive=True)):
        if path.endswith(("_tests.cap", "/plan_trace.cap")) or os.path.samefile(path, os.path.join(root, SOURCE)):
            continue
        text = re.sub(r"//[^\n]*", "", open(path).read())
        names = "|".join(sorted({f for fields in MODELLED.values() for f in fields}))
        if re.search(rf"\.({names}|pages|slots)(\[[^;=]*\])?\s*([-+*/%|&^]|<<|>>)?=(?!=)|\.(pages|slots)\.(?!len\()\w+\(", text):
            raise Refused(f"{os.path.relpath(path, root)} may write the kernel's records")
    ops = [f for f in fns.values() if f.exported and f.params and f.params[0][0] == "Kernel" and f.name not in FACTS]
    one_round, rounds = slot_works(fns, consts)
    bits = sorted((v, n) for n, v in consts.items() if n.startswith("MAY_"))
    if [v for v, _ in bits] != [1 << i for i in range(len(bits))]:
        raise Refused("the rights are not one bit each")
    out = [f"// Generated by tools/hol_kernel_ops.py from {SOURCE}: do not edit.", "//",
           "// What each kernel operation does to the kernel's record of authority, as HOL terms. The tool's",
           "// first lines say how the source is read; lib/hol/authority_kernel.cap uses the terms.", "",
           'import "bool.cap";', ""]

    def listed(name, items, about):
        out.append(f"// {about}")
        out.append(f"export List<string> {name}() {{")
        out.append("    List<string> out = new List<string>();")
        out.extend(f"    out.push({quoted(i)});" for i in items)
        out.extend(["    return out;", "}", ""])

    listed("kernel_fields", FIELDS, "The fields of a state.")
    listed("kernel_rights", [n for _, n in bits], "The rights, the lowest bit first.")
    listed("kernel_powers", POWERS, "The rights that are powers.")
    out += ["// own_slot: s is the slot that thread p calls n, or 0.",
            f"export string kernel_own_slot() {{ return {quoted(own_slot(fns, consts))}; }}", "",
            "// slot_works: one round of its loop, at slot s, where g is the rounds after it.",
            f"export string kernel_works_round() {{ return {quoted(one_round)}; }}", "",
            f"export const int KERNEL_WORKS_ROUNDS = {rounds};", ""]
    listed("kernel_ops", [f.name for f in ops], "The operations, in the order of the source.")
    out += ["// The cases of an operation that takes state k to state t.",
            "export List<string> kernel_cases(string op) {", "    List<string> out = new List<string>();"]
    for f in ops:
        cases = operation(fns, consts, f)
        out.append(f'    if (op == "{f.name}") {{')
        out.extend(f"        out.push({quoted(c)});" for c in cases)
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
            print(f"{OUTPUT} is out of date: run python3 tools/hol_kernel_ops.py .")
            return 1
        print(f"{OUTPUT} is what {SOURCE} says")
        return 0
    open(path, "w").write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
