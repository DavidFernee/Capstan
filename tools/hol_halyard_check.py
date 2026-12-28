#!/usr/bin/env python3
"""Reads Halyard's decoders and writes down everything that would have to be true for them never to fail.

    python3 -I tools/hol_halyard_check.py            write lib/hol/halyard_checks.cap
    python3 -I tools/hol_halyard_check.py --check    fail if that file is out of date
    python3 -I tools/hol_halyard_check.py --why      say what each statement is for

Every path through every function that a decoder can reach is followed with symbols for values. Each
operation that could stop a program (a place outside a list or its bytes, arithmetic that does not
fit, division by zero, a shift too far, a buffer too long) gives a statement of linear arithmetic
that says it cannot. So does every loop (what stays true, and what goes down), every call (what the
function called needs) and every return (what this one gives). This program looks for the few facts
each statement follows from, writes the statements into lib/hol/halyard_checks.cap, and trusts
nobody's word that they are true, its own included: lib/hol/halyard.cap proves each one in the HOL
kernel, and its test fails if one is not proved.

What is trusted here is the reading: that the statements are the right ones. The laws it uses for
products, division, remainders, shifts and bits are proved in lib/hol/halyard.cap in general form.
A form of code this program does not know is refused, never skipped. Python's own library only.

The lines it reads, just before what they are about:
    //! needs ...    true whenever the function is called
    //! gives ...    true when it returns; `result`, and was(x) for x when it was called
    //! yes ...      true when a function that answers yes or no answers yes
    //! always ...   (struct) true of every such value, between calls
    //! items x ...  (struct, a list as it is made, or a function's own lists and `result`) true of every `item`
                     that the list x ever holds
    //! keeps ...    (loop) true each time round; start(x) is x when the loop began
    //! falls ...    (loop) a number that goes down each time round and cannot go down for ever
    //! claims ...   (statement) true here
"""
import os
import re
import sys
from fractions import Fraction
from math import gcd

FILES = ["lib/halyard/picture.cap", "lib/halyard/inflate.cap", "lib/halyard/png_read.cap", "lib/halyard/jpeg_read.cap",
         "lib/halyard/gif_read.cap", "lib/halyard/still.cap",
         "lib/halyard/sound.cap", "lib/halyard/flac_read.cap", "lib/halyard/pack.cap", "lib/halyard/png_write.cap", "lib/halyard/flac_write.cap", "lib/halyard/jpeg_write.cap",
         "lib/halyard/rebuild.cap", "lib/halyard/video.cap", "lib/halyard/deep.cap", "lib/halyard/plain_bits.cap", "lib/halyard/vp9_tables.cap", "lib/halyard/vp9_bits.cap", "lib/halyard/vp9_head.cap",
         "lib/halyard/vp9_turn.cap", "lib/halyard/vp9_guess.cap", "lib/halyard/vp9_block.cap", "lib/halyard/vp9_smooth.cap", "lib/halyard/film_colour.cap", "lib/halyard/vp9_read.cap",
         "lib/halyard/av1_tables.cap", "lib/halyard/av1_bits.cap", "lib/halyard/av1_head.cap", "lib/halyard/av1_state.cap", "lib/halyard/av1_motion.cap", "lib/halyard/av1_modes.cap", "lib/halyard/av1_numbers.cap", "lib/halyard/av1_turn.cap",
         "lib/halyard/av1_guess.cap", "lib/halyard/av1_pairs.cap", "lib/halyard/av1_move.cap", "lib/halyard/av1_block.cap", "lib/halyard/av1_smooth.cap", "lib/halyard/av1_mend.cap", "lib/halyard/av1_restore.cap", "lib/halyard/av1_grain.cap", "lib/halyard/av1_read.cap",
         "lib/halyard/webm_read.cap", "lib/halyard/opus_tables.cap", "lib/halyard/opus_bits.cap", "lib/halyard/opus_shape.cap",
         "lib/halyard/opus_bands.cap", "lib/halyard/opus_share.cap", "lib/halyard/opus_turn.cap", "lib/halyard/opus_tones.cap",
         "lib/halyard/voice_tables.cap", "lib/halyard/voice_read.cap", "lib/halyard/voice_form.cap", "lib/halyard/voice_sound.cap", "lib/halyard/opus_mix.cap", "lib/halyard/opus_read.cap", "lib/halyard/pace.cap", "lib/halyard/film.cap"]
ENTRIES = ["halyard_inflate", "deadeye_png", "deadeye_jpeg", "deadeye_gif", "deadeye_still", "deadeye_still_size",
           "shanty_flac_open", "shanty_flac_next", "shanty_flac", "halyard_deflate", "deadeye_png_write", "halyard_rebuild_picture", "halyard_is_rebuilt",
           "shanty_flac_write", "halyard_rebuild_music", "halyard_is_rebuilt_music", "vp9_film", "vp9_packet", "vp9_film_width", "vp9_film_height", "vp9_film_rgba", "vp9_film_rgba_half",
           "av1_film", "av1_packet", "av1_stands_alone", "av1_film_width", "av1_film_height", "av1_film_rgba", "av1_film_rgba_half", "av1_film_plain",
           "webm_open", "webm_push", "webm_end", "webm_next", "webm_why", "webm_ready", "webm_has_picture", "webm_has_sound", "webm_width", "webm_height", "webm_length", "webm_packet", "webm_time", "webm_discard", "webm_sound_head", "webm_index_at", "webm_indexed", "webm_place_for", "webm_restart",
           "film_open", "film_push", "film_end", "film_next", "film_why", "film_width", "film_height", "film_rgba", "film_rgba_half", "film_rest", "film_time", "film_ready", "film_full_width",
           "film_full_height", "film_length", "film_index_at", "film_indexed", "film_place_for", "film_restart",
           "film_open_apart", "film_sound_push", "film_sound_end", "film_sound_index_at", "film_sound_indexed", "film_sound_place_for", "film_sound_restart",
           "film_sound_moments", "film_speakers", "film_sound", "film_sound_time", "film_has_sound", "film_sound_why",
           "opus_open", "opus_begin", "opus_restart", "opus_why", "opus_speakers", "opus_early", "opus_packet", "opus_moments", "opus_byte",
           "pace_open", "pace_took", "pace_size", "pace_half"]
OUT = "lib/hol/halyard_checks.cap"
INT_MAX = 2**63 - 1
INT_MIN = -(2**63)
BYTES_MAX = 2**30           # the runtime's limit for Bytes and ByteBuffer
SMALL = 16                  # multiples up to this are followed exactly; of larger ones only the size is


class Refused(Exception):
    pass


# ---- reading ------------------------------------------------------------------------------

TOKEN = re.compile(r"""
    (?P<ann>//![^\n]*) | (?P<skip>\s+|//[^\n]*) | (?P<hex>0x[0-9a-fA-F]+) | (?P<num>\d+)
  | (?P<char>'(?:\\.|[^'\\])') | (?P<str>"(?:\\.|[^"\\])*") | (?P<name>[A-Za-z_]\w*)
  | (?P<op>>>>|<<|>>|<=|>=|==|!=|&&|\|\||\+=|-=|\*=|/=|[-+*/%&|^!<>=(){}\[\];:,.?])
""", re.X)
LEVELS = [["||"], ["&&"], ["|"], ["^"], ["&"], ["==", "!="], ["<", "<=", ">", ">="], ["<<", ">>>", ">>"], ["+", "-"], ["*", "/", "%"]]
BITS = {"|", "^", "&", "<<", ">>>", ">>"}


def tokens(text, path):
    out, at, line = [], 0, 1
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise Refused(f"{path}:{line}: cannot read {text[at:at + 20]!r}")
        if m.lastgroup != "skip":
            out.append((m.lastgroup, m.group(), line))
        line += m.group().count("\n")
        at = m.end()
    out.append(("end", "", line))
    return out


class Parser:
    def __init__(self, toks, path):
        self.t, self.i, self.path = toks, 0, path

    def fail(self, why):
        raise Refused(f"{self.path}:{self.t[self.i][2]}: {why}, at {self.t[self.i][1]!r}")

    def peek(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)][1]

    def kind(self, k=0):
        return self.t[min(self.i + k, len(self.t) - 1)][0]

    def line(self):
        return f"{self.path}:{self.t[self.i][2]}"

    def next(self):
        self.i += 1
        return self.t[self.i - 1][1]

    def eat(self, s):
        if self.peek() != s or self.kind() == "str":
            self.fail(f"expected {s!r}")
        return self.next()

    def name(self):
        if self.kind() != "name":
            self.fail("expected a name")
        return self.next()

    def notes(self):
        got = {}
        while self.kind() == "ann":
            line, text = self.line(), self.next()[3:].strip()
            word, _, rest = text.partition(" ")
            if word == "items":
                of, _, rest = rest.partition(" ")
            if word not in ("items", "needs", "gives", "yes", "always", "keeps", "falls", "claims"):
                raise Refused(f"{line}: unknown note {word!r}")
            p = Parser(tokens(rest, line), line)
            es = [p.expr()]
            while p.peek() == ",":
                p.next()
                es.append(p.expr())
            if p.kind() != "end":
                p.fail("the note does not end here")
            if word == "items":
                if of in got.setdefault(word, {}):
                    raise Refused(f"{line}: two notes about the items of {of}")
                got[word][of] = es
            else:
                got.setdefault(word, []).extend(es)
        return got

    def only(self, notes, *allowed):
        for k in notes:
            if k not in allowed:
                self.fail(f"a note of kind {k!r} does not belong here")
        return notes

    def type(self):
        t = self.name()
        if t == "Tainted":
            t = self.name()
        if t == "List":
            self.eat("<")
            t = ("List", self.type())
            self.eat(">")
        elif t == "ByteInt":
            t = "int"
        if self.peek() == "?":
            self.next()
            t = ("maybe", t)
        return t

    def type_ahead(self):
        """Is this the start of `type name`?"""
        save = self.i
        try:
            self.type()
            return self.kind() == "name"
        except Refused:
            return False
        finally:
            self.i = save

    # expressions
    def expr(self, level=0):
        if level == len(LEVELS):
            return self.unary()
        a = self.expr(level + 1)
        while self.kind() == "op" and self.peek() in LEVELS[level]:
            line, op = self.line(), self.next()
            b = self.expr(level + 1)
            for side in (a, b):
                if side[0] == "bin" and (op in BITS or side[1] in BITS) and not (op == side[1] and op in "|^&"):
                    if op not in ("&&", "||") or side[1] in BITS:
                        raise Refused(f"{line}: put brackets round {side[1]!r} beside {op!r}")
            a = ("bin", op, a, b, line)
        # a <= b <= c is not Capstan
        return a

    def unary(self):
        if self.kind() == "op" and self.peek() in ("!", "-"):
            line, op = self.line(), self.next()
            return ("un", op, self.unary(), line)
        return self.postfix()

    def args(self, close=")"):
        out = []
        while self.peek() != close:
            out.append(self.expr())
            if self.peek() != close:
                self.eat(",")
        self.eat(close)
        return out

    def postfix(self):
        e = self.primary()
        while self.kind() == "op" and self.peek() in (".", "["):
            line = self.line()
            if self.next() == "[":
                e = ("index", e, self.expr(), line)
                self.eat("]")
            else:
                f = self.name()
                if self.peek() == "(":
                    self.next()
                    e = ("method", e, f, self.args(), line)
                else:
                    e = ("field", e, f, line)
        return e

    def primary(self):
        line, k = self.line(), self.kind()
        if k == "num":
            return ("num", int(self.next()), line)
        if k == "hex":
            return ("num", int(self.next(), 16), line)
        if k == "char":
            s = self.next()[1:-1]
            if len(s) != 1 or ord(s) > 126:
                self.fail("a character this reader does not know")
            return ("num", ord(s), line)
        if k == "str":
            s = self.next()[1:-1]
            if "\\" in s or not s.isascii():
                self.fail("a text this reader does not know")
            return ("str", s, line)
        if self.peek() == "(":
            self.next()
            e = self.expr()
            self.eat(")")
            return ("group", e, line)
        n = self.name()
        if n in ("true", "false"):
            return ("bool", n == "true", line)
        if n == "none":
            return ("none", line)
        if n == "new":
            t = self.type()
            if isinstance(t, tuple):
                self.eat("(")
                self.eat(")")
                return ("newlist", t, line)
            self.eat("{")
            fields = {}
            while self.peek() != "}":
                f = self.name()
                self.eat(":")
                fields[f] = self.expr()
                if self.peek() != "}":
                    self.eat(",")
            self.eat("}")
            return ("new", t, fields, line)
        if self.peek() == "(":
            self.next()
            return ("call", n, self.args(), line)
        return ("name", n, line)

    # statements
    def block(self):
        if self.peek() != "{":
            return [self.statement()]
        self.eat("{")
        out = []
        while self.peek() != "}":
            out.append(self.statement())
        self.eat("}")
        return out

    def simple(self):
        line = self.line()
        if self.type_ahead():
            t, n = self.type(), self.name()
            self.eat("=")
            return ("decl", t, n, self.expr(), None, line)
        e = self.expr()
        if self.peek() in ("=", "+=", "-=", "*=", "/="):
            op = self.next()
            if e[0] not in ("name", "field", "index"):
                raise Refused(f"{line}: cannot follow a change to this")
            return ("set", e, op[:-1], self.expr(), line)
        return ("expr", e, line)

    def statement(self):
        notes, line = self.notes(), self.line()
        w = self.peek()
        if w in ("for", "while"):
            self.only(notes, "keeps", "falls")
            self.next()
            self.eat("(")
            init = step = None
            if w == "for":
                init = self.simple()
                self.eat(";")
                cond = self.expr()
                self.eat(";")
                step = self.simple()
            else:
                cond = self.expr()
            self.eat(")")
            return ("loop", init, cond, step, self.block(), notes.get("keeps", []), notes.get("falls", []), line)
        self.only(notes, "claims", "items")
        if "items" in notes:
            s = self.simple()
            self.eat(";")
            if s[0] != "decl" or list(notes["items"]) != [s[2]] or s[3][0] != "newlist" or "claims" in notes:
                raise Refused(f"{line}: the note is not about the list made here")
            return s[:4] + (notes["items"][s[2]], line)
        if notes:
            return ("claims", notes["claims"], line)
        if w == "if":
            self.next()
            self.eat("(")
            if self.peek() == "let":
                self.next()
                n = self.name()
                self.eat("=")
                e = self.expr()
                self.eat(")")
                yes = self.block()
                no = self.other()
                return ("iflet", n, e, yes, no, line)
            c = self.expr()
            self.eat(")")
            yes = self.block()
            return ("if", c, yes, self.other(), line)
        if w == "return":
            self.next()
            e = None if self.peek() == ";" else self.expr()
            self.eat(";")
            return ("return", e, line)
        if w in ("break", "continue", "match", "switch", "do", "try"):
            self.fail("this reader does not follow")
        s = self.simple()
        self.eat(";")
        return s

    def other(self):
        if self.peek() != "else":
            return []
        self.next()
        return self.block()

    def skip_block(self):
        depth = 0
        while True:
            if self.kind() == "end":
                self.fail("the file ends inside a block")
            s, k = self.peek(), self.kind()
            self.next()
            if k == "op" and s == "{":
                depth += 1
            if k == "op" and s == "}":
                depth -= 1
                if depth == 0:
                    return


class Program:
    def __init__(self):
        self.structs, self.always, self.items, self.consts, self.functions = {}, {}, {}, {}, {}
        self.closed = set()

    def once(self, table, name, value, line):
        if name in table:
            raise Refused(f"{line}: {name} is there twice")
        table[name] = value

    def own(self, e):
        """What is always true of a struct speaks of its own parts and their lengths, no deeper."""
        if e[0] == "field":
            raise Refused(f"{e[-1]}: a part of a part")
        for x in e:
            if isinstance(x, tuple) and x:
                self.own(x)

    def read(self, path, text):
        p = Parser(tokens(text, path), path)
        while p.kind() != "end":
            notes, line = p.notes(), p.line()
            if p.peek() == "import":
                while p.next() != ";":
                    pass
                continue
            if p.peek() == "test":
                p.skip_block()
                continue
            if p.peek() == "export":
                p.next()
            closed = p.peek() == "opaque"       # only its own file can make or change one
            if closed:
                p.next()
            if p.peek() == "const":
                p.next()
                p.type()
                n = p.name()
                p.eat("=")
                self.once(self.consts, n, p.expr(), line)
                p.eat(";")
            elif p.peek() == "struct":
                p.only(notes, "always", "items")
                p.next()
                n = p.name()
                p.eat("{")
                fields = {}
                while p.peek() != "}":
                    t = p.type()
                    fields[p.name()] = t
                    p.eat(";")
                p.eat("}")
                self.once(self.structs, n, fields, line)
                if closed:
                    self.closed.add(n)
                self.always[n] = notes.get("always", [])
                self.items[n] = notes.get("items", {})
                for f in self.items[n]:
                    if fields.get(f) != ("List", "int"):
                        raise Refused(f"{line}: {f} is not a list of numbers")
                for e in self.always[n]:
                    self.own(e)
            else:
                p.only(notes, "needs", "gives", "yes", "items")
                t, n = p.type(), p.name()
                p.eat("(")
                params = []
                while p.peek() != ")":
                    pt = p.type()
                    params.append((p.name(), pt))
                    if p.peek() != ")":
                        p.eat(",")
                p.eat(")")
                for x in notes.get("items", {}):
                    if dict(params, result=t).get(x) != ("List", "int"):
                        raise Refused(f"{line}: {x} is not a list of numbers")
                body = p.block()
                self.once(self.functions, n, dict(name=n, type=t, params=params, body=body, notes=notes, line=line), line)


# ---- polynomials with whole-number coefficients: {(): 5, ("a",): 2, ("a", "b"): 1} ---------

def con(n):
    return {(): n} if n else {}


def add(p, q, k=1):
    r = dict(p)
    for m, c in q.items():
        c = r.get(m, 0) + k * c
        if c:
            r[m] = c
        else:
            r.pop(m, None)
    return r


def times(p, q):
    r = {}
    for m, c in p.items():
        for n, d in q.items():
            r = add(r, {tuple(sorted(m + n)): c * d})
    return r


def const_of(p):
    """The number p is, or None if it has symbols in it."""
    return p.get((), 0) if all(m == () for m in p) else None


# ---- the search for the facts a statement follows from -------------------------------------

def combine(facts, goal):
    """Multipliers k (at least 0) with goal = sum k*fact + c, c as large as can be: (c, {i: k}).

    None if there are none. Exact simplex method, two phases, Bland's rule.
    """
    rows = sorted({m for f in facts for m in f if m} | {m for m in goal if m})
    n = len(facts)
    tab, basis = [], []
    for i, m in enumerate(rows):
        b = Fraction(goal.get(m, 0))
        s = -1 if b < 0 else 1
        row = {j: Fraction(s * f[m]) for j, f in enumerate(facts) if m in f}
        row[n + i] = Fraction(1)
        row[-1] = b * s
        tab.append(row)
        basis.append(n + i)

    def run(cost, usable):
        # reduced costs
        z = dict(cost)
        for row, b in zip(tab, basis):
            c = cost.get(b, 0)
            if c:
                for j, v in row.items():
                    z[j] = z.get(j, 0) - c * v
        while True:
            enter = min((j for j, v in z.items() if v < 0 and 0 <= j < usable), default=None)
            if enter is None:
                return None
            best = None
            for r, row in enumerate(tab):
                v = row.get(enter, 0)
                if v > 0:
                    k = (row.get(-1, Fraction(0)) / v, basis[r], r)
                    if best is None or k < best:
                        best = k
            if best is None:
                return enter            # no end to it
            r = best[2]
            pivot = tab[r][enter]
            tab[r] = {j: v / pivot for j, v in tab[r].items()}
            for other in [t for q, t in enumerate(tab) if q != r] + [z]:
                v = other.get(enter, 0)
                if v:
                    for j, w in tab[r].items():
                        x = other.get(j, 0) - v * w
                        if x:
                            other[j] = x
                        else:
                            other.pop(j, None)
            basis[r] = enter

    run({n + i: Fraction(1) for i in range(len(rows))}, n)
    if any(b >= n and row.get(-1, 0) for row, b in zip(tab, basis)):
        return None
    for r in range(len(tab)):           # take the helpers out of the basis
        if basis[r] >= n:
            j = min((j for j, v in tab[r].items() if 0 <= j < n and v), default=None)
            if j is not None:
                pivot = tab[r][j]
                tab[r] = {q: v / pivot for q, v in tab[r].items()}
                for q, t in enumerate(tab):
                    v = t.get(j, 0)
                    if q != r and v:
                        for w, x in tab[r].items():
                            y = t.get(w, 0) - v * x
                            if y:
                                t[w] = y
                            else:
                                t.pop(w, None)
                basis[r] = j
    keep = [r for r in range(len(tab)) if basis[r] < n]
    tab[:] = [tab[r] for r in keep]
    basis[:] = [basis[r] for r in keep]
    endless = run({j: Fraction(f.get((), 0)) for j, f in enumerate(facts) if f.get((), 0)}, n)
    k = {b: row.get(-1, Fraction(0)) for row, b in zip(tab, basis)}
    if endless is not None:             # the facts contradict each other: go as far along as is needed
        way = {b: -row.get(endless, Fraction(0)) for row, b in zip(tab, basis)}
        way[endless] = Fraction(1)
        slope = -sum(v * facts[j].get((), 0) for j, v in way.items())
        now = goal.get((), 0) - sum(v * facts[j].get((), 0) for j, v in k.items())
        far = max(Fraction(0), -Fraction(now) / slope)
        for j, v in way.items():
            k[j] = k.get(j, 0) + far * v
    k = {j: v for j, v in k.items() if v}
    return goal.get((), 0) - sum(v * facts[j].get((), 0) for j, v in k.items()), k


def whole_names(facts):
    """The names that some fact says are at least 0."""
    out = set()
    for f in facts:
        ms = [m for m in f if m]
        if len(ms) == 1 and len(ms[0]) == 1 and f[ms[0]] > 0 and f.get((), 0) <= 0:
            out.add(ms[0][0])
    return out


class Fact(dict):
    """A polynomial that is at least 0, and the names in it."""

    def __init__(self, p):
        super().__init__(p)
        self.names = {a for m in p for a in m}


def fact_key(f):
    return tuple(sorted(f.items()))


class Solver:
    def __init__(self):
        self.seen = {}

    def near(self, facts, goal, wide, products):
        """The facts that share symbols with the goal, directly or through others."""
        want = {m for m in goal if m}
        names = {a for m in want for a in m}
        if not names:
            return [f for f, far in facts if wide or not far]
        out, left = [], list(facts)
        for _ in range(6):
            rest, more = [], False
            for f in left:
                if (wide or not f[1]) and not names.isdisjoint(f[0].names):
                    out.append(f[0])
                    more = True
                else:
                    rest.append(f)
            for f in out:
                names |= f.names
            left = rest
            if not more:
                break
        if products:
            out += self.products(out, goal)
        return out

    def products(self, facts, goal):
        """If f and a are at least 0, so is f*a. Tried for products the goal or the facts speak of."""
        plus = whole_names(facts)
        wanted = {m for f in facts + [goal] for m in f if len(m) > 1}
        out, done = [], set()
        for m in sorted(wanted):
            for i in range(len(m)):
                rest = m[:i] + m[i + 1:]
                if not all(a in plus for a in rest):
                    continue
                for f in facts:
                    if (m[i],) in f and len(f) <= 4 and all(len(x) <= 1 for x in f):
                        p = times(f, {rest: 1})
                        k = fact_key(p)
                        if k not in done:
                            done.add(k)
                            out.append(p)
        return out

    def solve(self, facts, goal, best=False):
        """(c, facts used with their multipliers), or None. With best, c is as large as can be."""
        n = const_of(goal)
        if n is not None and n >= 0 and not best:
            return Fraction(n), []
        order = {}

        def rename(f):
            return tuple(sorted((tuple(sorted(order.setdefault(a, len(order)) for a in m)), c) for m, c in f.items()))

        for wide, products in ((False, False), (False, True), (True, True)):
            use = self.near(facts, goal, wide, products)
            order.clear()
            key = (rename(goal), tuple(rename(f) for f in use))
            if key not in self.seen:
                self.seen[key] = combine(use, goal)
            got = self.seen[key]
            if got and (got[0] > -1 or best):
                return got[0], [(use[j], v) for j, v in sorted(got[1].items())]
        return None


# ---- writing a statement for the HOL kernel ------------------------------------------------

class Writer:
    """Statements  facts ==> conclusion  over natural numbers, each once."""

    def __init__(self):
        self.rows, self.whys = {}, {}

    def number(self, n, names):
        if n <= 1:                  # others become names, so that one proof serves many numbers
            return str(n)
        return names.setdefault(n, f"K{len(names)}")

    def side(self, terms):
        return " + ".join(terms) if terms else "0"

    def inequality(self, p, symbols, whole, names):
        """p >= 0 as  L <= R : everything with a minus sign on the left."""
        left, right = [], []
        for m, c in sorted(p.items(), key=lambda mc: (mc[0] != (), mc[0] not in symbols, symbols.get(mc[0], ""), len(mc[0]), mc[1], mc[0])):
            if m == ():
                (right if c > 0 else left).append(self.number(abs(c), names))
                continue
            if abs(c) > 64:
                raise Refused(f"a statement needs the multiple {c}")
            v = symbols.setdefault(m, f"x{len(symbols)}")
            times_ = "" if abs(c) == 1 else f"{abs(c)} * "
            (right if c > 0 else left).append(times_ + v)
            if not all(a in whole for a in m):          # a number that may be below 0 is x - y
                (left if c > 0 else right).append(times_ + v.replace("x", "y"))
        return f"{self.side(left)} <= {self.side(right)}"

    def add(self, goal, used, whole, why):
        size = 1
        for _, k in used:
            size = size * k.denominator // gcd(size, k.denominator)
        # A fact used very many times is used once, multiplied: LAW mul_most.
        ks = [(f, int(k * size)) if k * size <= SMALL else (times(f, con(int(k * size))), 1) for f, k in used]
        total = {}
        for f, k in ks:
            total = add(total, f, k)
        rest = add({m: c * size for m, c in goal.items()}, total, -1)
        slack = const_of(rest)
        if slack is None or slack + size < 1:
            raise Refused(f"{why}: the search was wrong")
        # What is true of every number x is true of 256 * x: a common factor goes into the name.
        shared = {}
        for f in [f for f, _ in ks] + [goal]:
            for m, c in f.items():
                shared[m] = gcd(shared.get(m, 0), abs(c))
        shared[()] = 1
        less = lambda f: {m: (c // shared[m] if shared[m] > 1 else c) for m, c in f.items()}
        ks, goal = [(less(f), k) for f, k in ks], less(goal)
        # In an order that depends on their form alone, so that like statements come out the same.
        ks.sort(key=lambda fk: (len(fk[0]), fk[1], sorted((len(m), c, all(a in whole for a in m)) for m, c in fk[0].items() if m),
                                fk[0].get((), 0)))
        # The numbers alone: size*goal0 + size = sum k*fact0 + slack + size, with every sign plus.
        names, symbols = {}, {}
        facts = [self.inequality(f, symbols, whole, names) for f, _ in ks]
        end = self.inequality(goal, symbols, whole, names)
        lhs, rhs = [], []
        for c, k in [(goal.get((), 0), size), (1, size)] + [(f.get((), 0), -k) for f, k in ks] + [(slack + size - 1, -1), (1, -1)]:
            if c * k:
                n = self.number(abs(c), names)
                (lhs if c * k > 0 else rhs).append(n if abs(k) == 1 else f"{abs(k)} * {n}")
        sums = f"{self.side(lhs)} = {self.side(rhs)}"
        row = (sums, " ==> ".join(facts + [end]), " ".join(str(n) for n in names))
        self.rows.setdefault(row, len(self.rows))
        self.whys.setdefault(row, []).append(why)
        return row


# ---- following the program -----------------------------------------------------------------
#
# A number is a polynomial. A yes-or-no is one of
#     ("T",) ("F",) ("ge", p): p >= 0   ("eq", p): p = 0   ("not", a) ("and", a, b) ("or", a, b)
#     ("some", name, truths): not known; the truths hold if it is yes
#     ("with", facts, a): a, where the facts were found on the way to it
# Anything else is ("obj", id, type), whose parts are in the state's heap, NONE, or ("maybe", type).

T, F, NONE = ("T",), ("F",), ("nothing",)
FIXED = ("Bytes", "string")
SIZED = ("Bytes", "string", "ByteBuffer")


def is_num(v):
    return isinstance(v, dict)


class State:
    def __init__(self):
        self.env, self.heap, self.facts, self.known, self.clean = {}, {}, [], {}, set()

    def copy(self):
        s = State()
        s.env, s.heap = dict(self.env), {k: dict(v) for k, v in self.heap.items()}
        s.facts, s.known, s.clean = list(self.facts), dict(self.known), set(self.clean)
        return s

    def learn(self, p, far=False):
        if const_of(p) is None and (p, far) not in self.facts[-30:]:
            self.facts.append((Fact(p), far))

    def same_place(self, o):
        return self.env == o.env and self.heap == o.heap


class Follower:
    def __init__(self, program):
        self.p, self.solver, self.writer = program, Solver(), Writer()
        self.names, self.quiet = 0, 0
        self.effects_seen, self.done, self.doing = {}, set(), []
        self.listed, self.changed = set(), set()
        self.rules = {}             # what is true of every item of a list, by the list
        self.kinds, self.grown = {}, set()
        self.count = {}

    # ---- making and proving

    def new_name(self, hint):
        self.names += 1
        return f"{hint}#{self.names}"

    def symbol(self, st, hint, low=INT_MIN, high=INT_MAX):
        a = {(self.new_name(hint),): 1}
        far = low == INT_MIN
        if low is not None:
            st.learn(add(a, con(low), -1), far)
        if high is not None:
            st.learn(add(con(high), a, -1), high == INT_MAX)
        return a

    def fresh(self, st, t, hint):
        if t == "int":
            return self.symbol(st, hint)
        if t == "bool":
            return ("some", self.new_name(hint), [])
        if isinstance(t, tuple) and t[0] == "maybe":
            return t
        i = self.new_name(hint)
        if t in SIZED or (isinstance(t, tuple) and t[0] == "List"):
            st.heap[i] = {"len": self.symbol(st, hint + ".len", 0, BYTES_MAX if t in ("Bytes", "ByteBuffer") else INT_MAX)}
        elif t in self.p.structs:
            st.heap[i] = {}
            for f, ft in self.p.structs[t].items():
                st.heap[i][f] = self.fresh(st, ft, f"{hint}.{f}")
                if f in self.p.items[t]:
                    self.rules[st.heap[i][f][1]] = self.rule(self.p.items[t][f])
            self.kinds[i] = t
            self.assume_always(st, i, t)
        else:
            raise Refused(f"a value of type {t!r}")
        return ("obj", i, t)

    def sized(self, st, t, length, hint):
        i = self.new_name(hint)
        st.heap[i] = {"len": length}
        return ("obj", i, t)

    # ---- the items of a list: a note about them holds for as long as the list does, since the one
    # way to write an item, here or in a function that is given the struct, has to show it

    def rule(self, notes):
        """The note as inequalities about `item`, in a form that can be compared."""
        s, out = State(), []
        s.env["item"] = {("item",): 1}
        for e in notes:
            b = self.eval(s, e, {})
            if b[0] != "ge" or not all(m in ((), ("item",)) for m in b[1]):
                raise Refused(f"{e[-1]}: a note about items may only set limits")
            out.append(fact_key(b[1]))
        return sorted(out)

    def item_rules(self, i, v):
        return [("ge", add(con(dict(k).get((), 0)), times(v, con(dict(k).get(("item",), 0))))) for k in self.rules.get(i, [])]

    def keep_item(self, st, o, v, line):
        """v is about to be an item of the list o."""
        t = o[2][1]
        if t in self.p.structs:
            if not isinstance(v, tuple) or v[0] != "obj" or v[2] != t:
                raise Refused(f"{line}: this is not a {t}")
            self.listed.add(t)
            self.show_always(st, v[1], t, line)
        elif t != "int":
            raise Refused(f"{line}: a list of {t}")
        for b in self.item_rules(o[1], v) if t == "int" else []:
            self.must(st, b, "what is true of every item is true of this one", line)

    def solve(self, st, p, why, best=False):
        got = self.solver.solve(st.facts, p, best)
        if got and got[0] > -1 and not best and any(v > 1000 for _, v in got[1]):
            none = self.solver.solve([(Fact(f), False) for f, _ in got[1]], con(-1))
            if none:                    # the facts contradict each other: that is the plainer thing to say
                p, got = con(-1), none
        if got and got[0] > -1 and not self.quiet and (const_of(p) or -1) < 0:
            self.writer.add(p, got[1], whole_names(f for f, _ in st.facts), why)
        return got

    def holds(self, st, b, why):
        """Is b true here? Only what can be shown by plain arithmetic."""
        k = b[0]
        if k == "T":
            return True
        if k == "ge":
            n = const_of(b[1])
            if n is not None and n >= 0:
                return True
            got = self.solve(st, b[1], why)
            return bool(got and got[0] > -1)
        if k == "eq":
            return self.holds(st, ("ge", b[1]), why) and self.holds(st, ("ge", times(b[1], con(-1))), why)
        if k == "and":
            return self.holds(st, b[1], why) and self.holds(st, b[2], why)
        if k == "some":
            return st.known.get(b[1]) is True
        if k == "F":
            got = self.solve(st, con(-1), why)
            return bool(got and got[0] > -1)
        return False

    def must(self, st, b, what, line):
        if self.quiet:
            return
        self.count[what] = self.count.get(what, 0) + 1
        if not self.holds(st, b, f"{line}: {what}"):
            self.quiet += 1
            impossible = self.holds(st, F, "")
            self.quiet -= 1
            if impossible and self.holds(st, F, f"{line}: {what} (never reached)"):
                return
            raise Refused(f"{line}: cannot show: {what}\n    wanted {b}\n    knowing " +
                          "\n            ".join(str(f) for f, far in st.facts[-40:] if not far))

    def fits(self, st, p, what, line):
        n = const_of(p)
        if n is not None:
            if not INT_MIN <= n <= INT_MAX:
                raise Refused(f"{line}: {n} does not fit")
            return p
        self.must(st, ("ge", add(p, con(INT_MIN), -1)), what + " is not too small", line)
        self.must(st, ("ge", add(con(INT_MAX), p, -1)), what + " is not too large", line)
        return p

    def bound(self, st, p, up, why):
        """A number that p never passes, going up (or down), or None."""
        n = const_of(p)
        if n is not None:
            return n
        s = -1 if up else 1
        self.quiet += 1
        got = self.solver.solve(st.facts, times(p, con(s)), True)
        self.quiet -= 1
        if got is None:
            return None
        c = got[0]                      # s*p >= c
        c = -((-c.numerator) // c.denominator)
        self.solve(st, add(times(p, con(s)), con(c), -1), why)
        return -c if up else c

    # ---- yes and no

    def assume(self, st, b, truth):
        """The states (none, one or several) in which b has this truth. st itself is used up."""
        k = b[0]
        if k in "TF":
            return [st] if (k == "T") == truth else []
        if k == "not":
            return self.assume(st, b[1], not truth)
        if k == "ge":
            p = b[1] if truth else add(times(b[1], con(-1)), con(1), -1)
            n = const_of(p)
            if n is not None and n < 0:
                return []
            st.learn(p)
            return [st]
        if k == "eq":
            n = const_of(b[1])
            if n is not None:
                return [st] if (n == 0) == truth else []
            if truth:
                st.learn(b[1])
                st.learn(times(b[1], con(-1)))
            return [st]
        if k == "some":
            if st.known.get(b[1], truth) != truth:
                return []
            if b[1] not in st.known:
                st.known[b[1]] = truth
                if truth:
                    out = [st]
                    for q in b[2]:
                        out = [y for x in out for y in self.assume(x, q, True)]
                    return out
            return [st]
        if k == "with":
            for f, far in b[1]:
                st.facts.append((f, far))
            return self.assume(st, b[2], truth)
        both = (k == "and") == truth
        if both:
            return [y for x in self.assume(st, b[1], truth) for y in self.assume(x, b[2], truth)]
        return self.assume(st.copy(), b[1], truth) + \
            [y for x in self.assume(st, b[1], not truth) for y in self.assume(x, b[2], truth)]

    def merged(self, states):
        """States that differ only in what is known become one, which knows what they all know."""
        out = []
        for s in states:
            for o in out:
                if s.same_place(o):
                    keys = {fact_key(f) for f, _ in s.facts}
                    o.facts = [(f, far) for f, far in o.facts if fact_key(f) in keys]
                    o.known = {k: v for k, v in o.known.items() if s.known.get(k) == v}
                    o.clean &= s.clean
                    break
            else:
                out.append(s)
        return out

    # ---- values

    def the_struct(self, st, v, line):
        if v[0] != "obj" or v[2] not in self.p.structs:
            raise Refused(f"{line}: this is not a struct")
        return v

    def place(self, st, v, i, line):
        if v[0] != "obj" or v[2][0] != "List":
            raise Refused(f"{line}: this is not a list")
        n = st.heap[v[1]]["len"]
        self.must(st, ("ge", i), "the place in a list is not below 0", line)
        self.must(st, ("ge", add(add(n, i, -1), con(1), -1)), "the place in a list is inside it", line)

    def eval(self, st, e, old=None):
        """The value of e. old is None in the program, and in a note the states was() and start() mean."""
        k, line = e[0], e[-1]
        note = old is not None
        if k == "group":
            return self.eval(st, e[1], old)
        if k == "num":
            return con(e[1])
        if k == "str":
            return self.sized(st, "string", con(len(e[1])), "text")
        if k == "bool":
            return T if e[1] else F
        if k == "none":
            return NONE
        if k == "name":
            if e[1] in st.env:
                return st.env[e[1]]
            if e[1] in self.p.consts:
                return self.eval(st, self.p.consts[e[1]], old)
            raise Refused(f"{line}: {e[1]} is not known here")
        if k == "field":
            v = self.the_struct(st, self.eval(st, e[1], old), line)
            return st.heap[v[1]][e[2]]
        if k == "index":
            v, i = self.eval(st, e[1], old), self.eval(st, e[2], old)
            if note:
                raise Refused(f"{line}: an item does not belong in a note")
            self.place(st, v, i, line)
            if v[2][1] in self.p.structs:
                self.listed.add(v[2][1])
            got = self.fresh(st, v[2][1], "item")
            for b in self.item_rules(v[1], got) if v[2][1] == "int" else []:
                self.assume(st, b, True)
            return got
        if k == "un":
            v = self.eval(st, e[2], old)
            if e[1] == "!":
                return ("not", v)
            r = times(v, con(-1))
            return r if note else self.fits(st, r, "the negative", line)
        if k == "bin":
            return self.binary(st, e, old)
        if k == "method":
            return self.method(st, e, old)
        if k == "call":
            return self.call(st, e, old)
        if note:
            raise Refused(f"{line}: this does not belong in a note")
        if k == "newlist":
            return self.sized(st, e[1], {}, "list")
        if k == "new":
            want = self.p.structs.get(e[1])
            if want is None or set(want) != set(e[2]):
                raise Refused(f"{line}: the parts of {e[1]} do not match")
            i = self.new_name(e[1])
            parts = {f: self.eval(st, x) for f, x in e[2].items()}
            held = [o for v in parts.values() for o in self.reach(st, v)]
            if len(held) != len(set(held)):
                raise Refused(f"{line}: one value in two places")
            for f, v in parts.items():
                if isinstance(want[f], tuple) and want[f][0] == "List":
                    note = self.p.items[e[1]].get(f)
                    if (self.rule(note) if note else None) != self.rules.get(v[1]):
                        raise Refused(f"{line}: the notes about the items of {f} are not the same here")
            st.heap[i] = parts
            self.kinds[i] = e[1]
            self.show_always(st, i, e[1], line)
            return ("obj", i, e[1])
        raise Refused(f"{line}: cannot follow {k}")

    def binary(self, st, e, old):
        _, op, l, r, line = e
        note = old is not None
        a = self.eval(st, l, old)
        if op in ("&&", "||"):
            here = st.copy()
            ways = self.assume(here, a, op == "&&")
            if not ways:
                return a
            got = []
            for w in ways:
                n, heap = len(w.facts), {k: dict(v) for k, v in w.heap.items()}
                b = self.eval(w, r, old)
                if any(w.heap[i] != heap[i] for i in heap):
                    raise Refused(f"{line}: a change on one side of {op}")
                st.heap.update({i: v for i, v in w.heap.items() if i not in heap})
                got.append(("with", w.facts[n:], b))
            b = got[0]
            if len(got) > 1:            # the same answer each way, if it says nothing new about the way
                plain = st.copy()
                self.quiet += 1
                b = self.eval(plain, r, old)
                self.quiet -= 1
                if len(plain.facts) != len(st.facts) or plain.heap != st.heap:
                    b = ("some", self.new_name("either"), [])
            return ("and" if op == "&&" else "or", a, b)
        b = self.eval(st, r, old)
        if op in ("==", "!="):
            same = ("eq", add(a, b, -1)) if is_num(a) and is_num(b) else ("some", self.new_name("same"), [])
            return same if op == "==" else ("not", same)
        if not is_num(a) or not is_num(b):
            raise Refused(f"{line}: {op} of what are not numbers")
        if op == "<=":
            return ("ge", add(b, a, -1))
        if op == "<":
            return ("ge", add(add(b, a, -1), con(1), -1))
        if op == ">=":
            return ("ge", add(a, b, -1))
        if op == ">":
            return ("ge", add(add(a, b, -1), con(1), -1))
        if op in "+-":
            p = add(a, b, 1 if op == "+" else -1)
            return p if note else self.fits(st, p, "the sum" if op == "+" else "the difference", line)
        x, y = const_of(a), const_of(b)
        if op == "*" and (note or (x is not None and y is not None)):
            return times(a, b) if note else self.fits(st, times(a, b), "the product", line)
        if note:
            if op == "<<" and x is not None and y is not None and x >= 0 and 0 <= y < 63:
                return con(x << y)
            raise Refused(f"{line}: {op} does not belong in a note")
        return self.law(st, op, a, b, line)

    def law(self, st, op, a, b, line):
        """Products, quotients and bits: what is known of the answer. Each is a law in lib/hol/halyard.cap."""
        x, y = const_of(a), const_of(b)
        low = lambda p: self.bound(st, p, False, f"{line}: the least of one side of {op}")
        high = lambda p: self.bound(st, p, True, f"{line}: the most of one side of {op}")
        if op == "*":
            p = times(a, b)
            if (x is not None and (abs(x) <= SMALL or len(b) == 1)) or (y is not None and (abs(y) <= SMALL or len(a) == 1)):
                return self.fits(st, p, "the product", line)
            la, ha, lb, hb = low(a), high(a), low(b), high(b)
            if None in (la, ha, lb, hb):
                raise Refused(f"{line}: a product of numbers that may be anything")
            if la < 0 or lb < 0:
                if x is not None or y is not None:
                    p = self.symbol(st, "product", None, None)
                most = max(-la, ha) * max(-lb, hb)
                st.learn(add(p, con(most)))                 # LAW mul_most, on the sizes of a and b
                st.learn(add(con(most), p, -1))
                return self.fits(st, p, "the product", line)
            if x is not None or y is not None:
                p = self.symbol(st, "product", None, None)
            st.learn(add(p, con(la * lb), -1))              # LAW mul_least
            st.learn(add(con(ha * hb), p, -1))              # LAW mul_most
            if len(p) == 1 and la * lb == 0:
                st.learn(p)
            return self.fits(st, p, "the product", line)
        if op in "/%":
            self.must(st, ("ge", add(b, con(1), -1)), "what is divided by is above 0", line)
            la = low(a)
            if la is None or la < 0:
                if op == "/":
                    return self.symbol(st, "quotient")      # it fits: the divisor is not -1
                r = self.symbol(st, "remainder", None, None)
                st.learn(add(add(r, b), con(1), -1))        # LAW mod_below, on the size of a
                st.learn(add(add(b, r, -1), con(1), -1))
                return r
            if op == "%":
                r = self.symbol(st, "remainder", 0, None)
                st.learn(add(add(b, r, -1), con(1), -1))    # LAW mod_below
                st.learn(add(a, r, -1))                     # LAW mod_most
                return r
            q = self.symbol(st, "quotient", 0, None)
            st.learn(add(a, q, -1))                         # LAW div_most
            if y is not None and y <= SMALL:
                st.learn(add(a, times(q, b), -1))           # LAW div_mul
                st.learn(add(add(times(q, b), con(y - 1)), a, -1))   # LAW div_next
            elif y is not None:
                h = high(a)
                if h is not None:
                    st.learn(add(con(h // y), q, -1))       # LAW div_mono
            else:
                st.learn(add(a, times(q, b), -1))           # LAW div_mul
            return q
        if op == "&":
            plus = [p for p in (a, b) if (low(p) or 0) >= 0 and low(p) is not None]
            if not plus:
                return self.symbol(st, "bits")
            r = self.symbol(st, "bits", 0, None)
            for p in plus:
                st.learn(add(p, r, -1))                     # LAW and_most (the 64 bits of the other side are a number)
            return r
        if op in "|^":
            la, lb, ha, hb = low(a), low(b), high(a), high(b)
            if None in (la, lb) or la < 0 or lb < 0:
                return self.symbol(st, "bits")
            return self.symbol(st, "bits", 0, 2 ** max(ha, hb).bit_length() - 1)       # LAW or_below, xor_below
        # shifts
        self.must(st, ("ge", b), "the shift is not below 0", line)
        self.must(st, ("ge", add(con(63), b, -1)), "the shift is not above 63", line)
        la, ln, hn = low(a), max(0, low(b) or 0), high(b)
        hn = 63 if hn is None else max(0, min(63, hn))
        if op == "<<":
            ha = high(a)
            if la is None or la < 0 or ha is None or ha * 2**hn > INT_MAX:
                raise Refused(f"{line}: a shift that may lose bits: {la} to {ha}, by {ln} to {hn}")
            if x is not None and y is not None:
                return con(x << y)
            if y is not None and 2**y <= SMALL:
                return times(a, con(2**y))
            return self.symbol(st, "shifted", la * 2**ln, ha * 2**hn)                  # LAW shl_least, shl_most
        if x is not None and y is not None and x >= 0:
            return con(x >> y)
        if op == ">>" and (la is None or la < 0):
            ha = high(a)
            if la is None or ha is None:
                return self.symbol(st, "shifted")
            return self.symbol(st, "shifted", la >> ln, ha >> ln if ha >= 0 else -1)   # LAW shr_mono, on a or on -a - 1
        if la is not None and la >= 0:
            r = self.symbol(st, "shifted", 0, high(a) >> ln)                           # LAW shr_mono
            st.learn(add(a, r, -1))                                                    # LAW shr_most
            return r
        if ln >= 1:
            return self.symbol(st, "shifted", 0, 2 ** (64 - ln) - 1)                   # LAW shr_mono, on the 64 bits
        return self.symbol(st, "shifted")

    def method(self, st, e, old):
        _, on, name, args, line = e
        v = self.eval(st, on, old)
        t = v[2] if v[0] == "obj" else None
        if t not in SIZED and not (isinstance(t, tuple) and t[0] == "List"):
            raise Refused(f"{line}: .{name} of something this reader does not know")
        n = st.heap[v[1]]["len"]
        if name == "len" and not args:
            return n
        if old is not None:
            raise Refused(f"{line}: .{name} does not belong in a note")
        xs = [self.eval(st, a) for a in args]
        byte = lambda x: self.must(st, ("and", ("ge", x), ("ge", add(con(255), x, -1))), "what is written is a byte", line)

        def inside(i):
            self.must(st, ("ge", i), "the place is not below 0", line)
            self.must(st, ("ge", add(add(n, i, -1), con(1), -1)), "the place is inside", line)
        if name == "at" and len(xs) == 1 and t in SIZED:
            inside(xs[0])
            return self.symbol(st, "byte", 0, 255)
        if name == "slice" and len(xs) == 2 and t == "Bytes":
            a, b = xs
            self.must(st, ("ge", a), "a part begins inside", line)
            self.must(st, ("ge", add(b, a, -1)), "a part ends after it begins", line)
            self.must(st, ("ge", add(n, b, -1)), "a part ends inside", line)
            return self.sized(st, "Bytes", add(b, a, -1), "part")
        if name == "push" and len(xs) == 1:
            if t == "ByteBuffer":
                byte(xs[0])
                self.must(st, ("ge", add(con(BYTES_MAX - 1), n, -1)), "there is room for one more byte", line)
            elif isinstance(t, tuple):
                self.keep_item(st, v, xs[0], line)
            else:
                raise Refused(f"{line}: .push")
            self.resize(st, v[1], add(n, con(1)))
            return NONE
        if name == "append" and len(xs) == 1 and t == "ByteBuffer":
            m = add(n, st.heap[xs[0][1]]["len"])
            self.must(st, ("ge", add(con(BYTES_MAX), m, -1)), "there is room for these bytes", line)
            self.resize(st, v[1], m)
            return NONE
        if name == "set" and len(xs) == 2 and t == "ByteBuffer":
            inside(xs[0])
            byte(xs[1])
            return NONE
        if name == "freeze" and not xs and t == "ByteBuffer":
            self.resize(st, v[1], {})   # the buffer hands its bytes over and is empty
            return self.sized(st, "Bytes", n, "frozen")
        raise Refused(f"{line}: .{name} is not something this reader knows")

    def resize(self, st, i, n):
        st.heap[i] = {"len": n}
        for s, parts in st.heap.items():
            if any(isinstance(v, tuple) and v[0] == "obj" and v[1] == i for v in parts.values()):
                st.clean.discard(s)
                self.grown.add(self.kinds[s])

    # ---- what is always true of a struct

    def always(self, st, i, t):
        self.names += 1
        inner = State()
        inner.env, inner.heap, inner.facts = st.heap[i], st.heap, st.facts
        return [self.eval(inner, e, {}) for e in self.p.always[t]]

    def assume_always(self, st, i, t):
        for b in self.always(st, i, t):
            if self.assume(st, b, True) != [st]:
                raise Refused(f"what is always true of {t} is not plain")
        st.clean.add(i)

    def show_always(self, st, i, t, line):
        if i in st.clean:
            return
        for b in self.always(st, i, t):
            self.must(st, b, f"what is always true of {t}", line)
        st.clean.add(i)

    def reach(self, st, v):
        """Every value that can change, in v or held by it."""
        if not isinstance(v, tuple) or v[0] != "obj" or v[2] in FIXED:
            return []
        out = [v[1]]
        if v[2] in self.p.structs:
            for w in st.heap[v[1]].values():
                out += self.reach(st, w)
        return out

    def structs_in(self, st, v):
        if not isinstance(v, tuple) or v[0] != "obj" or v[2] not in self.p.structs:
            return []
        return [(v[1], v[2])] + [x for w in st.heap[v[1]].values() for x in self.structs_in(st, w)]

    # ---- what a piece of program can change, read from its text

    def chain(self, e):
        if e[0] == "group":
            return self.chain(e[1])
        if e[0] == "name":
            return (e[1],)
        if e[0] == "field":
            c = self.chain(e[1])
            return c and c + (e[2],)
        return None

    def changes(self, x, out, inner):
        """Adds to out the (chain of names, what) that running x may change. inner: names it makes itself."""
        if isinstance(x, list):
            inner = set(inner)
            for y in x:
                self.changes(y, out, inner)
            return
        if isinstance(x, dict):
            for y in x.values():
                self.changes(y, out, inner)
            return
        if not isinstance(x, tuple) or not x:
            return
        k = x[0]
        if k == "decl":
            self.changes(x[3], out, inner)
            inner.add(x[2])
            return
        if k == "loop":
            mine = set(inner)
            for part in (x[1], x[2], x[4], x[3]):
                self.changes(part, out, mine)
            return
        if k == "iflet":
            self.changes(x[2], out, inner)
            self.changes(x[3], out, inner | {x[1]})
            self.changes(x[4], out, inner)
            return
        if k == "claims":
            return
        hit = None
        if k == "set":
            c = self.chain(x[1][1] if x[1][0] == "index" else x[1])
            hit = (c, "item" if x[1][0] == "index" else "it") if c else None
            if c is None:
                raise Refused(f"{x[-1]}: cannot tell what this changes")
        elif k == "method" and x[2] in ("push", "append", "freeze"):
            c = self.chain(x[1])
            hit = (c, "len") if c else None
            if c is None:
                raise Refused(f"{x[-1]}: cannot tell what this changes")
        elif k == "call" and x[1] in self.p.functions:
            f = self.p.functions[x[1]]
            for path, what in self.effects(f):
                c = self.chain(x[2][[n for n, _ in f["params"]].index(path[0])])
                if c is None:
                    raise Refused(f"{x[-1]}: cannot tell what this changes")
                if c[0] not in inner:
                    out.add((c + path[1:], what))
        if hit and hit[0][0] not in inner:
            out.add(hit)
        for y in x[1:]:
            if isinstance(y, (tuple, list, dict)):
                self.changes(y, out, inner)

    def effects(self, f):
        if f["name"] not in self.effects_seen:
            self.effects_seen[f["name"]] = set()        # a function that calls itself is refused elsewhere
            out = set()
            self.changes(f["body"], out, set())
            types = dict(f["params"])
            for path, what in out:
                if path[0] not in types:
                    raise Refused(f"{f['line']}: changes {path[0]}, which is not its own")
                if len(path) == 1 and what == "it" and types[path[0]] not in ("int", "bool"):
                    raise Refused(f"{f['line']}: puts another value in {path[0]}")
            self.effects_seen[f["name"]] = {(p, w) for p, w in out if (len(p) > 1 and w != "item") or w == "len" or (len(p) == 1 and w == "item")}
        return self.effects_seen[f["name"]]

    def find(self, st, path, line):
        v = st.env[path[0]]
        for f in path[1:]:
            v = st.heap[self.the_struct(st, v, line)[1]][f]
        return v

    def disturb(self, st, path, what, line, was=None):
        """This place now holds something not known."""
        if what == "len":
            i = self.find(st, path, line)[1]
            self.resize(st, i, self.symbol(st, ".".join(path) + ".len", 0, BYTES_MAX if self.find(st, path, line)[2] == "ByteBuffer" else INT_MAX))
            return
        old = self.find(st, path, line)
        if is_num(old):
            new = self.symbol(st, ".".join(path))
        elif old[0] == "obj" and old[2] in FIXED:
            new = self.fresh(st, old[2], ".".join(path))
        elif old[0] in ("T", "F", "some", "not", "and", "or", "with", "ge", "eq"):
            new = ("some", self.new_name(".".join(path)), [])
        else:
            raise Refused(f"{line}: {'.'.join(path)} may come to be another value")
        if len(path) == 1:
            st.env[path[0]] = new
        else:
            i = self.find(st, path[:-1], line)[1]
            st.heap[i][path[-1]] = new
            st.clean.discard(i)

    # ---- calls

    def call(self, st, e, old):
        _, name, args, line = e
        if old is not None:
            if name not in old or len(args) != 1:
                raise Refused(f"{line}: {name}() does not belong in this note")
            then = old[name]
            inner = State()
            inner.env, inner.heap, inner.facts = then.env, then.heap, st.facts
            return self.eval(inner, args[0], {})
        xs = [self.eval(st, a) for a in args]
        if name == "byte_buffer" and len(xs) == 1:
            self.must(st, ("and", ("ge", xs[0]), ("ge", add(con(BYTES_MAX), xs[0], -1))), "the size of a buffer is allowed", line)
            return self.sized(st, "ByteBuffer", {}, "buffer")
        if name == "bytes" and args[0][0] == "str":
            return self.sized(st, "Bytes", con(len(args[0][1])), "bytes")
        if name in ("wrapping_add", "wrapping_mul") and len(xs) == 2:
            return self.symbol(st, "wrapped")       # it never stops, and nothing is known of the answer
        if name == "wrapping_shl" and len(xs) == 2:
            self.must(st, ("and", ("ge", xs[1]), ("ge", add(con(63), xs[1], -1))), "the shift is allowed", line)
            return self.symbol(st, "wrapped")
        f = self.p.functions.get(name)
        if f is None or len(xs) != len(f["params"]):
            raise Refused(f"{line}: {name} is not a function this reader knows")
        self.function(name)
        params = [n for n, _ in f["params"]]
        for x in xs:
            for i, t in self.structs_in(st, x):
                self.show_always(st, i, t, line)
        inner = State()
        inner.env, inner.heap, inner.facts, inner.clean = dict(zip(params, xs)), st.heap, st.facts, st.clean
        for n in f["notes"].get("needs", []):
            self.must(st, self.eval(inner, n, {}), f"what {name} needs", line)
        for n, note in f["notes"].get("items", {}).items():
            if n != "result" and self.rule(note) != self.rules.get(xs[params.index(n)][1]):
                raise Refused(f"{line}: the notes about the items of {n} are not the same in {name}")
        for path, what in self.effects(f):
            x = xs[params.index(path[0])]
            if len(path) == 1 and what in ("len", "item") and x[1] in self.rules and path[0] not in f["notes"].get("items", {}):
                raise Refused(f"{line}: {name} may put anything in a list whose items have a note")
        effects = sorted((p, w) for p, w in self.effects(f) if w != "item")
        before = st.copy()
        before.env = inner.env
        if effects:
            held = [i for x in xs for i in self.reach(st, x)]
            for path, what in effects:
                i = self.find(inner, path if what == "len" else path[:-1], line)[1]
                if held.count(i) != 1:
                    raise Refused(f"{line}: {name} changes a value it is given twice")
            for path, what in effects:
                self.disturb(inner, path, what, line)
            for x in xs:
                for i, t in self.structs_in(st, x):
                    if i not in st.clean:
                        self.assume_always(st, i, t)
        result = NONE if f["type"] == "void" else self.fresh(st, f["type"], name)
        if "result" in f["notes"].get("items", {}):
            self.rules[result[1]] = self.rule(f["notes"]["items"]["result"])
        after = State()
        after.env, after.heap, after.facts = dict(inner.env, result=result), st.heap, st.facts
        for n in f["notes"].get("gives", []):
            b = self.eval(after, n, {"was": before})
            if self.assume(st, b, True) != [st]:
                raise Refused(f"{line}: what {name} gives is not plain")
        yes = [self.eval(after, n, {"was": before}) for n in f["notes"].get("yes", [])]
        if yes:
            result = ("some", result[1], yes)
        return result

    # ---- statements

    def run(self, states, body, out):
        """Follows body from each state. Gives the states after it, and adds (state, value) to out at each return."""
        outer = [set(s.env) for s in states]
        keep = set.intersection(*outer) if outer else set()
        for x in body:
            states = [y for s in states for y in self.step(s, x, out)]
            if len(states) > 1:
                states = self.merged(states)
            if len(states) > 400:
                raise Refused(f"{x[-1]}: too many ways through")
            if not states:
                break               # everything after a return on every path; the compiler refuses it
        for s in states:
            s.env = {k: v for k, v in s.env.items() if k in keep}
        return states

    def put(self, st, target, v, line):
        if target[0] == "index":
            o, i = self.eval(st, target[1]), self.eval(st, target[2])
            self.place(st, o, i, line)
            self.keep_item(st, o, v, line)
            return
        if isinstance(v, tuple) and v[0] == "obj" and v[2] not in FIXED:
            raise Refused(f"{line}: a value that can change, in two places")
        if target[0] == "name":
            if target[1] not in st.env:
                raise Refused(f"{line}: {target[1]} is not known here")
            st.env[target[1]] = v
        else:
            s = self.the_struct(st, self.eval(st, target[1]), line)
            self.changed.add(s[2])
            st.heap[s[1]][target[2]] = v
            st.clean.discard(s[1])

    def step(self, st, x, out):
        k, line = x[0], x[-1]
        if k == "decl":
            v = self.eval(st, x[3])
            if x[2] in st.env:
                raise Refused(f"{line}: {x[2]} hides another")
            if isinstance(v, tuple) and v[0] == "obj" and v[2] not in FIXED and x[3][0] not in ("new", "newlist", "call") and \
                    not (x[3][0] == "index" and v[2] in self.p.structs):        # what a list holds never changes: see frozen
                raise Refused(f"{line}: a second name for a value that can change")
            if x[4]:
                self.rules[v[1]] = self.rule(x[4])
            st.env[x[2]] = v
            return [st]
        if k == "set":
            v = self.eval(st, x[3])
            if x[2]:
                v = self.arith(st, x[2], self.eval(st, x[1]), v, line)
            self.put(st, x[1], v, line)
            return [st]
        if k == "expr":
            self.eval(st, x[1])
            return [st]
        if k == "claims":
            for e in x[1]:
                self.must(st, self.eval(st, e, {}), "what is claimed", line)
            return [st]
        if k == "return":
            out.append((st, NONE if x[1] is None else self.eval(st, x[1]), line))
            return []
        if k == "if":
            both = x[1]
            while both[0] == "group":
                both = both[1]
            if both[0] == "bin" and both[1] in ("&&", "||"):
                does = set()
                self.changes(both[3], does, set())
                if does:            # the right side changes something: the same as one question after another
                    then = [("if", both[3], x[2], x[3], line)]
                    return self.step(st, ("if", both[2], then, x[3], line) if both[1] == "&&" else ("if", both[2], x[2], then, line), out)
            b = self.eval(st, x[1])
            yes = self.run(self.merged(self.assume(st.copy(), b, True)), x[2], out)
            return yes + self.run(self.merged(self.assume(st, b, False)), x[3], out)
        if k == "iflet":
            v = self.eval(st, x[2])
            if x[1] in st.env:
                raise Refused(f"{line}: {x[1]} hides another")
            none = [] if v[0] == "obj" else [st.copy()]
            some = []
            if v != NONE:
                st.env[x[1]] = v if v[0] == "obj" else self.fresh(st, v[1], x[1])
                t = st.env[x[1]][2]
                if t not in FIXED and x[2][0] != "call":
                    if t not in self.p.structs:
                        raise Refused(f"{line}: a second name for a value that can change")
                    self.listed.add(t)      # a second name is harmless for a struct that nothing ever changes: see frozen
                some = self.run([st], x[3], out)
                for s in some:
                    s.env.pop(x[1])
            return some + self.run(none, x[4], out)
        if k == "loop":
            return self.loop(st, x, out)
        raise Refused(f"{line}: cannot follow {k}")

    def arith(self, st, op, a, b, line):
        if op in "+-":
            return self.fits(st, add(a, b, 1 if op == "+" else -1), "the sum" if op == "+" else "the difference", line)
        return self.law(st, op, a, b, line)

    # ---- loops

    def loop(self, st, x, out):
        _, init, cond, step, body, keeps, falls, line = x
        outside = set(st.env)
        if init:
            [st] = self.step(st, init, out)
        what = set()
        self.changes([cond, body, [step] if step else []], what, set())
        what = sorted((p, w) for p, w in what if w != "item")
        moved = [(p, w) for p, w in what if w == "len" or is_num(self.find(st, p, line))]
        whole = {i for p, w in what for i in ([self.find(st, p[:-1], line)[1]] if w == "it" and len(p) > 1 else
                                              [self.find(st, p, line)[1]] if w == "len" else [])}

        def touched(s):
            """The structs whose always may have changed."""
            seen = []
            for v in s.env.values():
                for i, t in self.structs_in(s, v):
                    parts = [w[1] for w in s.heap[i].values() if isinstance(w, tuple) and w[0] == "obj"]
                    if i in whole or any(w in whole for w in parts):
                        seen.append((i, t))
            return seen

        def value(s, p, w):
            v = self.find(s, p, line)
            return s.heap[v[1]]["len"] if w == "len" else v

        for i, t in touched(st):
            self.show_always(st, i, t, line)
        start = st.copy()
        for n in keeps:
            self.must(st, self.eval(st, n, {"start": start}), "what a loop keeps is true when it begins", line)
        first = {(p, w): value(st, p, w) for p, w in moved}
        guesses = []
        for p, w in moved:
            guesses += [(p, w, "whole"), (p, w, "up"), (p, w, "down")]

        def edges(c):
            """a < b going round means a <= b at the end of it, most often."""
            if c[0] == "group":
                return edges(c[1])
            if c[0] == "bin" and c[1] == "&&":
                return edges(c[2]) + edges(c[3])
            return [("bin", "<=", c[2], c[3], line)] if c[0] == "bin" and c[1] == "<" else []

        guesses += [(e, "", "edge") for e in edges(cond)]

        def guess(s, g):
            p, w, kind = g
            if kind == "edge":
                return self.eval(s, p, {})
            v = value(s, p, w)
            if kind == "whole":
                return ("ge", v)
            d = add(v, first[(p, w)], -1)
            return ("ge", d if kind == "up" else times(d, con(-1)))

        self.quiet += 1
        guesses = [g for g in guesses if self.holds(st, guess(st, g), "")]
        self.quiet -= 1

        def head():
            s = start.copy()
            for p, w in what:
                self.disturb(s, p, w, line)
            for g in guesses:
                self.assume(s, guess(s, g), True)
            for n in keeps:
                if self.assume(s, self.eval(s, n, {"start": start}), True) != [s]:
                    raise Refused(f"{line}: what a loop keeps is not plain")
            for i, t in touched(s):
                if i not in s.clean:
                    self.assume_always(s, i, t)
            return s

        def round_(returns):
            """Once round from a state that may be any: (the state, the ends, the states that leave)."""
            s = head()
            b = self.eval(s, cond)
            begin = s.copy()
            ends = self.run(self.merged(self.assume(s.copy(), b, True)), body, returns)
            if step:
                ends = [y for e in ends for y in self.step(e, step, returns)]
            return begin, ends, self.merged(self.assume(s, b, False))

        self.quiet += 1
        settled = None
        while guesses:
            returns = []
            settled = round_(returns)
            ends = settled[1]
            good = [g for g in guesses if all(self.holds(e, guess(e, g), "") for e in ends)]
            if good == guesses:
                break
            guesses = good
        self.quiet -= 1

        if self.quiet and guesses:      # nothing is written down, so the last round will do
            begin, ends, leave = settled
            out += returns
        else:
            begin, ends, leave = round_(out)
        if not self.quiet:
            for g in guesses:
                self.must(st, guess(st, g), "what a loop keeps is true when it begins", line)
            for e in ends:
                for g in guesses:
                    self.must(e, guess(e, g), "what a loop keeps stays true", line)
                for n in keeps:
                    self.must(e, self.eval(e, n, {"start": start}), "what a loop keeps stays true", line)
                for i, t in touched(e):
                    self.show_always(e, i, t, line)
                self.goes_down(begin, e, cond, falls, line)
        for s in leave:
            s.env = {k: v for k, v in s.env.items() if k in outside}
        return leave

    def goes_down(self, begin, end, cond, falls, line):
        tries = list(falls)

        def sides(c):
            if c[0] == "group":
                sides(c[1])
            elif c[0] == "bin" and c[1] == "&&":
                sides(c[2])
                sides(c[3])
            elif c[0] == "bin" and c[1] in ("<", "<="):
                tries.append(("bin", "-", c[3], c[2], line))
            elif c[0] == "bin" and c[1] in (">", ">="):
                tries.append(("bin", "-", c[2], c[3], line))
        if not falls:
            sides(cond)
        for m in tries:
            a, b = self.eval(begin, m, {}), self.eval(end, m, {})
            down = ("ge", add(add(a, b, -1), con(1), -1))
            for floor in (("ge", a), ("ge", b)):
                self.quiet += 1
                good = self.holds(end, ("and", down, floor), "")
                self.quiet -= 1
                if good:
                    self.must(end, ("and", down, floor), "the loop comes to an end", line)
                    return
        self.must(end, F, "the loop comes to an end", line)

    # ---- functions

    def function(self, name):
        if name in self.done:
            return
        if name in self.doing:
            raise Refused(f"{name} calls itself")
        self.doing.append(name)
        quiet, self.quiet = self.quiet, 0
        f = self.p.functions[name]
        st = State()
        for n, t in f["params"]:
            st.env[n] = self.fresh(st, t, n)
            if n in f["notes"].get("items", {}):
                self.rules[st.env[n][1]] = self.rule(f["notes"]["items"][n])
        given = dict(st.env)
        for n in f["notes"].get("needs", []):
            if self.assume(st, self.eval(st, n, {}), True) != [st]:
                raise Refused(f"{f['line']}: what it needs is not plain")
        before = st.copy()
        out = []
        ends = self.run([st], f["body"], out)
        if f["type"] == "void":
            out += [(s, NONE, f["line"]) for s in ends]
        elif ends:
            for s in ends:
                self.must(s, F, "the end is never reached without an answer", f["line"])
        for s, v, line in out:
            v = v if not (isinstance(v, tuple) and v[0] == "obj" and v[2] != f["type"] and ("maybe", v[2]) != f["type"]) else None
            if v is None:
                raise Refused(f"{line}: an answer of another type")
            if isinstance(v, tuple) and v[0] == "maybe" and v[1] not in FIXED:
                raise Refused(f"{line}: gives back what may be a part of another value")
            shared = {i for x in given.values() for i in self.reach(s, x)}
            if shared & set(self.reach(s, v)):
                raise Refused(f"{line}: gives back a part of what it was given")
            if isinstance(f["type"], tuple) and f["type"][0] == "List":
                note = f["notes"].get("items", {}).get("result")
                if (self.rule(note) if note else None) != self.rules.get(v[1]):
                    raise Refused(f"{line}: the notes about the items of the answer are not the same here")
            for x in list(given.values()) + [v]:
                for i, t in self.structs_in(s, x):
                    self.show_always(s, i, t, line)
            s.env = dict(given, result=v)
            for n in f["notes"].get("gives", []):
                self.must(s, self.eval(s, n, {"was": before}), f"what {name} gives", line)
            if f["notes"].get("yes"):
                for y in self.assume(s, v, True):
                    for n in f["notes"]["yes"]:
                        self.must(y, self.eval(y, n, {"was": before}), f"what a yes from {name} means", line)
        self.quiet = quiet
        self.doing.pop()
        self.done.add(name)

    def all(self, entries):
        for name in entries:
            if self.p.functions[name]["notes"].get("needs"):
                raise Refused(f"{name} is called from outside, so it may not need anything")
            for _, t in self.p.functions[name]["params"]:
                if self.p.always.get(t) and t not in self.p.closed or self.p.items.get(t) and t not in self.p.closed:
                    raise Refused(f"{name} is called from outside, where anyone may make a {t}")
            self.function(name)
        self.frozen()

    def frozen(self):
        """What a list of structs holds may have several names, so nothing may ever change it."""
        if self.listed & (self.changed | self.grown):
            raise Refused(f"a struct kept in a list is changed: {self.listed & (self.changed | self.grown)}")
        for t in self.listed:
            for f, ft in self.p.structs[t].items():
                if ft in self.p.structs or isinstance(ft, tuple) and ft[0] == "maybe":
                    raise Refused(f"a struct kept in a list holds another: {t}.{f}")


def in_full(x, short):
    """x with every short name written out: `T n = a.b;` for a value that can change makes n another
    name for a.b until its block ends. That is always the same value, because what can change is never
    put in a second place (see Follower.put), so writing a.b for n says the same."""
    if isinstance(x, list):
        out, short = [], dict(short)
        for y in x:
            y = in_full(y, short)
            if isinstance(y, tuple) and y and y[0] == "decl" and y[4] is None and y[3][0] == "field" and may_change(y[1]) and is_path(y[3]):
                if y[2] in short:
                    raise Refused(f"{y[-1]}: {y[2]} hides another")
                short[y[2]] = y[3]
            else:
                out.append(y)
        return out
    if isinstance(x, dict):
        return {k: in_full(y, short) for k, y in x.items()}
    if not isinstance(x, tuple):
        return x
    if len(x) == 3 and x[0] == "name" and x[1] in short:
        return short[x[1]]
    if x and x[0] in ("decl", "iflet") and x[2 if x[0] == "decl" else 1] in short:
        raise Refused(f"{x[-1]}: a second name is hidden by another")
    return tuple(in_full(y, short) for y in x)


def may_change(t):
    return isinstance(t, str) and t not in FIXED and t not in ("int", "ByteInt", "bool") or isinstance(t, tuple) and t[0] == "List"


def is_path(e):
    return e[0] == "name" or e[0] == "field" and is_path(e[1])


def read_all(texts):
    program = Program()
    for path, text in texts:
        program.read(path, text)
    for f in program.functions.values():
        f["body"] = in_full(f["body"], {})
    return program


HEADER = """// Every statement that must be true for Halyard's decoders never to fail, on any file.
//
// GENERATED by tools/hol_halyard_check.py from lib/halyard. Do not edit: run it again instead.
// Each line is  a sum of numbers | facts ==> what follows | the numbers K0, K1, ... stand for.
// x0, x1, ... (and y0, y1, ... below them, where a number may be less than 0) are any numbers at
// all. lib/hol/halyard.cap proves every one.

export List<string> halyard_checks() {
    List<string> c = new List<string>();
"""


def write_out(follower):
    # Those of one shape together: one proof, with different numbers put in, serves them all.
    lines = [f'    c.push("{a} | {b} | {k}");' for a, b, k in sorted(follower.writer.rows)]
    return HEADER + "\n".join(lines) + "\n    return c;\n}\n"


def follow(texts, first=()):
    f = Follower(read_all(texts))
    for name in first:
        f.function(name)
    f.all(ENTRIES)
    return f


def main(argv):
    sys.setrecursionlimit(20000)
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:
        texts = []
        for path in FILES:
            with open(path, encoding="utf-8") as f:
                texts.append((path, f.read()))
        f = follow(texts)
    except Refused as e:
        print(f"hol_halyard_check: {e}", file=sys.stderr)
        return 1
    text = write_out(f)
    said = f"{len(f.done)} functions, {sum(f.count.values())} things to show, {len(f.writer.rows)} different statements"
    if "--why" in argv:
        for row, why in f.writer.whys.items():
            print(row[1], "|", row[2])
            for w in sorted(set(why)):
                print("    " + w)
        return 0
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as g:
                same = g.read() == text
        except OSError:
            same = False
        if not same:
            print(f"hol_halyard_check: {OUT} is out of date: run python3 -I tools/hol_halyard_check.py", file=sys.stderr)
            return 1
        print(f"hol_halyard_check: {OUT} is up to date ({said})")
        return 0
    with open(OUT, "w", encoding="utf-8") as g:
        g.write(text)
    print(f"hol_halyard_check: wrote {OUT} ({said})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
