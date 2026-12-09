#!/usr/bin/env python3
"""Reader for spec/grammar.ebnf, and a recogniser built from it.

Used by tests/spec/grammar_test.py (which checks the grammar against the lexer's tables and
against the repository's test programs) and by tools/site/build.py (which typesets it).
Python standard library only.

The grammar file has two parts, separated by the pragmas (*! lexical *) and (*! syntactic *):

  - the lexical part is over bytes. Every production in it is regular (no recursion), and
    regex_for() turns one into a Python regular expression over bytes;
  - the syntactic part is over tokens. recognise() decides whether a token sequence can be
    derived from a nonterminal, for any grammar without left recursion: it computes, for each
    (nonterminal, position), the set of positions at which a derivation can end, so an
    ambiguous grammar is handled and nothing depends on the order of alternatives.

Tokenizer.tokens() follows clause 5 of the specification: the token rules come from the
lexical productions; the order in which they are tried, and the way a hole of an interpolated
string is delimited, are the two things written here by hand (5.2 and 5.9).
"""
import re
import sys

# ---- reading the file -----------------------------------------------------------------------

TOKEN = re.compile(r"""
    (?P<ws>\s+)
  | (?P<pragma>\(\*!\s*(?P<pragma_name>[a-z-]+)\s*\*\))
  | (?P<comment>\(\*.*?\*\))
  | (?P<special>\?[^?]*\?)
  | (?P<byte>\#x[0-9A-Fa-f]{2})
  | (?P<sq>'[^']+')
  | (?P<dq>"[^"]+")
  | (?P<name>[A-Za-z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)*)
  | (?P<range>\.\.)
  | (?P<punct>[=;|\[\]{}()\-])
""", re.X | re.S)


class GrammarError(Exception):
    pass


class Production:
    __slots__ = ("name", "expr", "part", "stable", "line", "text", "comment")

    def __init__(self, name, expr, part, stable, line, text, comment):
        self.name, self.expr, self.part, self.stable = name, expr, part, stable
        self.line, self.text, self.comment = line, text, comment


class Grammar:
    """productions: name -> Production, in file order. items: the file as a sequence of
    ("comment", text), ("pragma", name) and ("production", Production), for typesetting."""

    def __init__(self, text):
        self.productions = {}
        self.items = []
        self._read(text)

    def _read(self, text):
        toks, pos, line = [], 0, 1
        while pos < len(text):
            m = TOKEN.match(text, pos)
            if not m:
                raise GrammarError("line %d: cannot read %r" % (line, text[pos:pos + 20]))
            kind = m.lastgroup if m.lastgroup != "pragma_name" else "pragma"
            if m.group("pragma"):
                kind = "pragma"
            if kind != "ws":
                toks.append((kind, m.group(0), line, m.start(), m.end()))
            line += m.group(0).count("\n")
            pos = m.end()
        part, stable, i, pending = None, True, 0, None
        while i < len(toks):
            kind, s, ln, a, b = toks[i]
            if kind == "pragma":
                name = TOKEN.match(s).group("pragma_name")
                if name in ("lexical", "syntactic"):
                    part = name
                elif name == "not-yet-stable":
                    stable = False
                elif name == "stable":
                    stable = True
                else:
                    raise GrammarError("line %d: unknown pragma %s" % (ln, name))
                self.items.append(("pragma", name))
                i += 1
                continue
            if kind == "comment":
                body = s[2:-2].strip()
                self.items.append(("comment", body))
                pending = body
                i += 1
                continue
            if kind != "name" or i + 1 >= len(toks) or toks[i + 1][1] != "=":
                raise GrammarError("line %d: expected a production, found %s" % (ln, s))
            if part is None:
                raise GrammarError("line %d: production before (*! lexical *) or (*! syntactic *)" % ln)
            j = i + 2
            expr, j = self._alt(toks, j)
            if j >= len(toks) or toks[j][1] != ";":
                raise GrammarError("line %d: production %s does not end with ';'" % (ln, s))
            if s in self.productions:
                raise GrammarError("line %d: %s is defined twice" % (ln, s))
            p = Production(s, expr, part, stable, ln, text[a:toks[j][4]], pending)
            pending = None
            self.productions[s] = p
            self.items.append(("production", p))
            i = j + 1
        for p in self.productions.values():
            for ref in names_in(p.expr):
                if ref not in self.productions:
                    raise GrammarError("line %d: %s uses %s, which is not defined" % (p.line, p.name, ref))

    def _alt(self, toks, i):
        alts = []
        seq, i = self._seq(toks, i)
        alts.append(seq)
        while i < len(toks) and toks[i][1] == "|" and toks[i][0] == "punct":
            seq, i = self._seq(toks, i + 1)
            alts.append(seq)
        return (alts[0] if len(alts) == 1 else ("alt", alts)), i

    def _seq(self, toks, i):
        items = []
        while i < len(toks):
            kind, s = toks[i][0], toks[i][1]
            if kind == "comment":
                i += 1
                continue
            if kind == "punct" and s in ("|", ";", "]", "}", ")"):
                break
            item, i = self._item(toks, i)
            if i < len(toks) and toks[i][0] == "punct" and toks[i][1] == "-":
                other, i = self._item(toks, i + 1)
                item = ("diff", item, other)
            items.append(item)
        if not items:
            return ("seq", []), i
        return (items[0] if len(items) == 1 else ("seq", items)), i

    def _item(self, toks, i):
        if i >= len(toks):
            raise GrammarError("unexpected end of grammar")
        kind, s, ln = toks[i][0], toks[i][1], toks[i][2]
        if kind in ("sq", "dq"):
            node = ("lit", s[1:-1])
        elif kind == "byte":
            node = ("lit", chr(int(s[2:], 16)))
        elif kind == "name":
            return ("ref", s), i + 1
        elif kind == "special":
            return ("special", " ".join(s[1:-1].split())), i + 1
        elif kind == "punct" and s in "[{(":
            close = {"[": "]", "{": "}", "(": ")"}[s]
            inner, j = self._alt(toks, i + 1)
            if j >= len(toks) or toks[j][1] != close:
                raise GrammarError("line %d: missing %s" % (ln, close))
            return ({"[": ("opt", inner), "{": ("rep", inner), "(": inner}[s]), j + 1
        else:
            raise GrammarError("line %d: unexpected %s" % (ln, s))
        if i + 1 < len(toks) and toks[i + 1][0] == "range":
            hi_kind, hi = toks[i + 2][0], toks[i + 2][1]
            hi_ch = hi[1:-1] if hi_kind in ("sq", "dq") else chr(int(hi[2:], 16))
            if len(node[1]) != 1 or len(hi_ch) != 1:
                raise GrammarError("line %d: a range needs single bytes" % ln)
            return ("range", node[1], hi_ch), i + 3
        return node, i + 1


def names_in(expr):
    k = expr[0]
    if k == "ref":
        yield expr[1]
    elif k in ("alt", "seq"):
        for e in expr[1]:
            yield from names_in(e)
    elif k in ("opt", "rep"):
        yield from names_in(expr[1])
    elif k == "diff":
        yield from names_in(expr[1])
        yield from names_in(expr[2])


def literals_in(expr):
    k = expr[0]
    if k == "lit":
        yield expr[1]
    elif k in ("alt", "seq"):
        for e in expr[1]:
            yield from literals_in(e)
    elif k in ("opt", "rep"):
        yield from literals_in(expr[1])
    elif k == "diff":
        yield from literals_in(expr[1])
        yield from literals_in(expr[2])


def load(path):
    with open(path, encoding="utf-8") as f:
        return Grammar(f.read())


# ---- the lexical part: productions to regular expressions ------------------------------------

def byte_set(g, expr, seen=()):
    """The set of single bytes an expression denotes, or None if it is not a set of bytes."""
    k = expr[0]
    if k == "lit":
        return frozenset([ord(expr[1])]) if len(expr[1]) == 1 else None
    if k == "range":
        return frozenset(range(ord(expr[1]), ord(expr[2]) + 1))
    if k == "special":
        return None
    if k == "ref":
        if expr[1] == "any-byte":
            return frozenset(range(256))
        if expr[1] in seen:
            return None
        return byte_set(g, g.productions[expr[1]].expr, seen + (expr[1],))
    if k == "alt":
        out = set()
        for e in expr[1]:
            s = byte_set(g, e, seen)
            if s is None:
                return None
            out |= s
        return frozenset(out)
    if k == "diff":
        a, b = byte_set(g, expr[1], seen), byte_set(g, expr[2], seen)
        if a is None or b is None:
            raise GrammarError("'-' needs sets of single bytes on both sides")
        return a - b
    return None


def _class(s):
    return b"[" + b"".join(b"\\x%02x" % c for c in sorted(s)) + b"]"


def regex_for(g, expr, seen=()):
    """A regular expression (bytes) for an expression of the lexical part."""
    s = byte_set(g, expr, seen) if expr[0] in ("range", "diff", "alt", "ref") else None
    if s is not None:
        return _class(s)
    k = expr[0]
    if k == "lit":
        return b"".join(b"\\x%02x" % ord(c) for c in expr[1])
    if k == "ref":
        if expr[1] in seen:
            raise GrammarError("lexical production %s is recursive" % expr[1])
        p = g.productions[expr[1]]
        if p.part != "lexical":
            raise GrammarError("lexical production uses syntactic production %s" % expr[1])
        return regex_for(g, p.expr, seen + (expr[1],))
    if k == "seq":
        return b"".join(b"(?:" + regex_for(g, e, seen) + b")" for e in expr[1])
    if k == "alt":
        return b"(?:" + b"|".join(regex_for(g, e, seen) for e in expr[1]) + b")"
    if k == "opt":
        return b"(?:" + regex_for(g, expr[1], seen) + b")?"
    if k == "rep":
        return b"(?:" + regex_for(g, expr[1], seen) + b")*"
    raise GrammarError("no regular expression for %r" % (expr,))


class LexError(Exception):
    pass


class Tok:
    __slots__ = ("kind", "text", "start", "end")

    def __init__(self, kind, text, start, end):
        self.kind, self.text, self.start, self.end = kind, text, start, end

    def __repr__(self):
        return "%s(%r)" % (self.kind, self.text)


INT64_MAX = 2 ** 63 - 1


class Tokenizer:
    def __init__(self, g):
        self.g = g
        rx = lambda name: re.compile(regex_for(g, g.productions[name].expr), re.S)
        self.ws = rx("white-space")
        self.line_comment = rx("line-comment")
        self.block_comment = rx("block-comment")
        self.word = rx("word")
        self.decimal = rx("decimal-literal")
        self.hex = rx("hex-literal")
        self.string = rx("string-literal")
        self.char = rx("character-literal")
        self.interp_piece = rx("interp-piece")
        self.html_piece = rx("html-piece")
        self.keywords = set(literals_in(g.productions["keyword"].expr))
        puncts = sorted(literals_in(g.productions["punctuator"].expr), key=lambda s: -len(s))
        self.punct = re.compile(b"|".join(re.escape(p.encode()) for p in puncts))
        self.word_byte = re.compile(regex_for(g, ("alt", [("ref", "letter"), ("ref", "digit")])))

    def tokens(self, src):
        """The tokens of a whole source file (bytes)."""
        out = []
        self._run(src, 0, len(src), out)
        return out

    def _run(self, src, pos, end, out):
        while pos < end:
            m = self.ws.match(src, pos, end)
            if m:
                pos = m.end()
                continue
            if src.startswith(b"//", pos, end):
                pos = self.line_comment.match(src, pos, end).end()
                continue
            if src.startswith(b"/*", pos, end):
                m = self.block_comment.match(src, pos, end)
                if not m:
                    raise LexError("unterminated comment")
                pos = m.end()
                continue
            if src.startswith(b'html"', pos, end):
                pos = self._template(src, pos, end, out, 5, "html", self.html_piece)
                continue
            m = self.word.match(src, pos, end)
            if m:
                w = m.group(0).decode("ascii")
                if len(w) > 255:
                    raise LexError("identifier longer than 255 bytes")
                out.append(Tok("keyword" if w in self.keywords else "identifier", w, pos, m.end()))
                pos = m.end()
                continue
            c = src[pos:pos + 1]
            if c == b"0" and src[pos + 1:pos + 2] in (b"x", b"X") and pos + 1 < end:
                m = self.hex.match(src, pos, end)
                if not m or (m.end() < end and self.word_byte.match(src, m.end(), end)):
                    raise LexError("malformed hexadecimal literal")
                if len(m.group(0)[2:].lstrip(b"0")) > 16:
                    raise LexError("hexadecimal literal does not fit in 64 bits")
                out.append(Tok("hex-literal", m.group(0).decode(), pos, m.end()))
                pos = m.end()
                continue
            m = self.decimal.match(src, pos, end)
            if m:
                if int(m.group(0)) > INT64_MAX:
                    raise LexError("integer literal does not fit in 64 bits")
                out.append(Tok("decimal-literal", m.group(0).decode(), pos, m.end()))
                pos = m.end()
                continue
            if src.startswith(b'$"', pos, end):
                pos = self._template(src, pos, end, out, 2, "interp", self.interp_piece)
                continue
            if c == b'"':
                m = self.string.match(src, pos, end)
                if not m:
                    raise LexError("malformed string literal")
                out.append(Tok("string-literal", m.group(0).decode("latin-1"), pos, m.end()))
                pos = m.end()
                continue
            if c == b"'":
                m = self.char.match(src, pos, end)
                if not m:
                    raise LexError("malformed character literal")
                out.append(Tok("character-literal", m.group(0).decode("latin-1"), pos, m.end()))
                pos = m.end()
                continue
            m = self.punct.match(src, pos, end)
            if m:
                out.append(Tok("punctuator", m.group(0).decode(), pos, m.end()))
                pos = m.end()
                continue
            raise LexError("unexpected character (byte %d)" % src[pos])

    def _template(self, src, pos, end, out, skip, kind, piece):
        """An interpolated string (kind "interp") or an HTML literal (kind "html"): text pieces
        and holes. A hole runs from '{' to the first '}' that is at brace depth 0 and outside a
        string literal of the hole, on the same line (5.9)."""
        out.append(Tok(kind + "-open", src[pos:pos + skip].decode(), pos, pos + skip))
        pos += skip
        text_start = pos
        while True:
            if pos >= end or src[pos] == 0x0A:
                raise LexError("unterminated " + kind + " literal")
            c = src[pos]
            if c == 0x22:
                break
            m = piece.match(src, pos, end)
            if m:
                pos = m.end()
                continue
            if c != 0x7B:
                raise LexError("malformed text in " + kind + " literal")
            if pos > text_start:
                out.append(Tok(kind + "-text", "", text_start, pos))
            depth, j = 1, pos + 1
            while j < end and depth > 0:
                d = src[j]
                if d == 0x0A:
                    break
                if d == 0x22:
                    j += 1
                    while j < end and src[j] != 0x22 and src[j] != 0x0A:
                        if src[j] == 0x5C:
                            j += 1
                        j += 1
                elif d == 0x7B:
                    depth += 1
                elif d == 0x7D:
                    depth -= 1
                if depth > 0:
                    j += 1
            if depth != 0:
                raise LexError("unclosed { in " + kind + " literal")
            out.append(Tok("hole-open", "{", pos, pos + 1))
            self._run(src, pos + 1, j, out)
            out.append(Tok("hole-close", "}", j, j + 1))
            pos = j + 1
            text_start = pos
        if pos > text_start:
            out.append(Tok(kind + "-text", "", text_start, pos))
        out.append(Tok(kind + "-close", '"', pos, pos + 1))
        return pos + 1


# ---- the syntactic part: a recogniser ---------------------------------------------------------

TOKEN_CLASSES = ("identifier", "decimal-literal", "hex-literal", "character-literal", "string-literal",
                 "interp-open", "interp-text", "interp-close", "hole-open", "hole-close",
                 "html-open", "html-text", "html-close")


class Recogniser:
    """Decides whether tokens[0:] derives from a nonterminal of the syntactic part."""

    def __init__(self, g):
        self.g = g
        self.code = {}
        for p in g.productions.values():
            if p.part == "syntactic":
                self.code[p.name] = self._compile(p.expr)
        self._check_no_left_recursion()

    def _compile(self, e):
        k = e[0]
        if k == "lit":
            return ("lit", e[1])
        if k == "ref":
            name = e[1]
            if name == "no-space":
                return ("nospace",)
            if name in TOKEN_CLASSES:
                return ("class", name)
            if self.g.productions[name].part != "syntactic":
                raise GrammarError("syntactic production uses lexical production %s, which is not a token class" % name)
            return ("ref", name)
        if k == "seq":
            return ("seq", [self._compile(x) for x in e[1]])
        if k == "alt":
            return ("alt", [self._compile(x) for x in e[1]])
        if k in ("opt", "rep"):
            return (k, self._compile(e[1]))
        raise GrammarError("%s is not allowed in the syntactic part" % k)

    def _nullable_first(self, name, node, nullable):
        """(names that can start node, whether node can be empty)."""
        k = node[0]
        if k in ("lit", "class"):
            return set(), False
        if k == "nospace":
            return set(), True
        if k == "ref":
            return {node[1]}, node[1] in nullable
        if k == "seq":
            first = set()
            for x in node[1]:
                f, n = self._nullable_first(name, x, nullable)
                first |= f
                if not n:
                    return first, False
            return first, True
        if k == "alt":
            first, any_null = set(), False
            for x in node[1]:
                f, n = self._nullable_first(name, x, nullable)
                first |= f
                any_null = any_null or n
            return first, any_null
        f, _ = self._nullable_first(name, node[1], nullable)
        return f, True

    def _check_no_left_recursion(self):
        nullable, changed = set(), True
        while changed:
            changed = False
            for name, node in self.code.items():
                if name not in nullable and self._nullable_first(name, node, nullable)[1]:
                    nullable.add(name)
                    changed = True
        first = {name: self._nullable_first(name, node, nullable)[0] for name, node in self.code.items()}
        for name in self.code:
            seen, todo = set(), list(first[name])
            while todo:
                n = todo.pop()
                if n == name:
                    raise GrammarError("production %s is left-recursive" % name)
                if n not in seen:
                    seen.add(n)
                    todo.extend(first[n])

    def recognise(self, tokens, start="program"):
        """(accepted, furthest token index any derivation reached)."""
        memo = {}
        n = len(tokens)
        far = [0]
        code = self.code

        def run(node, i):
            k = node[0]
            if k == "lit":
                if i < n:
                    t = tokens[i]
                    if t.text == node[1] and t.kind in ("keyword", "punctuator", "identifier"):
                        if i + 1 > far[0]:
                            far[0] = i + 1
                        return (i + 1,)
                return ()
            if k == "class":
                if i < n and tokens[i].kind == node[1]:
                    if i + 1 > far[0]:
                        far[0] = i + 1
                    return (i + 1,)
                return ()
            if k == "ref":
                key = (node[1], i)
                r = memo.get(key)
                if r is None:
                    r = run(code[node[1]], i)
                    memo[key] = r
                return r
            if k == "seq":
                cur = (i,)
                for x in node[1]:
                    nxt = set()
                    for j in cur:
                        nxt.update(run(x, j))
                    if not nxt:
                        return ()
                    cur = tuple(nxt)
                return cur
            if k == "alt":
                out = set()
                for x in node[1]:
                    out.update(run(x, i))
                return tuple(out)
            if k == "opt":
                out = {i}
                out.update(run(node[1], i))
                return tuple(out)
            if k == "rep":
                out, todo = {i}, [i]
                while todo:
                    j = todo.pop()
                    for e in run(node[1], j):
                        if e not in out:
                            out.add(e)
                            todo.append(e)
                return tuple(out)
            if k == "nospace":
                if 0 < i < n and tokens[i - 1].end == tokens[i].start:
                    return (i,)
                return ()
            raise AssertionError(k)

        ends = run(("ref", start), 0)
        return n in ends, far[0]


def with_big_stack(fn):
    """Run fn() in a thread with a large stack: the recogniser recurses with the grammar."""
    import threading
    result = []
    sys.setrecursionlimit(200000)
    threading.stack_size(256 * 1024 * 1024)
    t = threading.Thread(target=lambda: result.append(fn()))
    t.start()
    t.join()
    if not result:
        raise RuntimeError("the worker thread failed")
    return result[0]
