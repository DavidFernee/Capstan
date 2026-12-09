#!/usr/bin/env python3
"""
capstan0 -- the stage-0 bootstrap for Capstan.

Grace Hopper's A-0 needed something to start from, and so does every
self-hosting compiler. This file is that starting point: a deliberately
small, unchecked translator from Capstan to Python. It performs *no* safety
analysis. Its only job is to run the real Capstan compiler (compiler/*.cap,
written in Capstan) for the first time. From then on the compiler compiles
itself, and this file can be thrown away.

Usage:  python3 capstan0.py out.py file1.cap [file2.cap ...]
"""
import os, sys, stat, codecs

MAX_SOURCE_BYTES = 16 * 1024 * 1024
MAX_IMPORT_FILES = 256
MAX_TOTAL_SOURCE_BYTES = 32 * 1024 * 1024
MAX_TOTAL_TOKENS = 500_000
MAX_TOTAL_AST_NODES = 250_000

KEYWORDS = {
    "struct", "const", "if", "else", "while", "for", "return", "break", "continue",
    "true", "false", "none", "new", "let", "protected", "policy", "public", "test",
    "authorize", "assert_denied", "assert_granted", "enum", "match", "case", "import", "sensitive", "route",
    "linear", "lockable", "locking", "lock_order", "opaque",
}
PUNCT = ["&&", "||", "==", "!=", "<=", ">=", "+=", "-=", "++", "--", "<<",
         "{", "}", "(", ")", "[", "]", ";", ",", ".", ":", "?", "<", ">", "=",
         "+", "-", "*", "/", "%", "!", "&", "|", "^", "~"]
TYPE_WORDS = {"int", "bool", "string", "void", "Tainted", "Secret", "Url"}
GENERIC_WORDS = {"List", "Map", "Grant", "Html"}
LOG_FNS = set()        # functions declared to return LogText (see Parser.log_vars)


class Tok:
    __slots__ = ("kind", "text", "line", "file", "pos")

    def __init__(self, kind, text, line, file, pos=-1):
        self.kind, self.text, self.line, self.file, self.pos = kind, text, line, file, pos

    def __repr__(self):
        return f"{self.file}:{self.line}:{self.kind}:{self.text!r}"


def decode_escapes(raw, where):
    out, i = [], 0
    while i < len(raw):
        c = raw[i]
        if c == "\\":
            i += 1
            e = raw[i]
            out.append({"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'"}.get(e))
            if out[-1] is None:
                raise SystemExit(f"{where}: bad escape \\{e}")
        else:
            out.append(c)
        i += 1
    return "".join(out)


class _BudgetedTokens(list):
    """Count emitted tokens once, including tokens from interpolated sub-lexers."""
    def __init__(self, budget, account):
        super().__init__()
        self.budget = budget
        self.account = account

    def append(self, token):
        if self.account and token.kind != "eof":
            if self.budget["tokens"] >= MAX_TOTAL_TOKENS:
                raise SystemExit(
                    f"{token.file}:{token.line}: import graph exceeds total token budget "
                    f"(limit {MAX_TOTAL_TOKENS}) [CWE-400]"
                )
            self.budget["tokens"] += 1
        super().append(token)

    def __iadd__(self, items):
        for item in items:
            self.append(item)
        return self


def lex(src, file, budget=None, account=True):
    if budget is None:
        budget = {"tokens": 0}
    toks, i, line, n = _BudgetedTokens(budget, account), 0, 1, len(src)
    while i < n:
        c = src[i]
        if c == "\n":
            line += 1; i += 1; continue
        if c in " \t\r":
            i += 1; continue
        if src.startswith("//", i):
            while i < n and src[i] != "\n":
                i += 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0:
                raise SystemExit(f"{file}:{line}: unterminated comment")
            line += src.count("\n", i, j)
            i = j + 2
            continue
        if src.startswith('html"', i):
            # html"..." (docs/HTML-TYPED-TREE.md): html_lit(piece, kind, hole, piece, ...), kind 0 for a
            # hole inside a tag (an attribute value), 1 for a child; only \" and \\ are escapes
            j, piece, in_tag, in_val = i + 5, [], False, False
            toks.append(Tok("id", "html_lit", line, file)); toks.append(Tok("op", "(", line, file))
            while src[j] != '"':
                ch = src[j]
                if ch == "\\" and src[j + 1] in '"\\':
                    piece.append(src[j + 1]); j += 2; continue
                if ch in "{}" and src[j + 1:j + 2] == ch:
                    piece.append(ch); j += 2; continue
                if ch == "{":
                    toks.append(Tok("str", "".join(piece), line, file)); piece = []
                    depth, e = 1, j + 1
                    while depth:
                        if src[e] == '"':
                            e += 1
                            while src[e] != '"':
                                e += 2 if src[e] == "\\" else 1
                        elif src[e] == "{": depth += 1
                        elif src[e] == "}": depth -= 1
                        e += 1 if depth else 0
                    toks += [Tok("op", ",", line, file), Tok("int", "0" if in_tag else "1", line, file), Tok("op", ",", line, file)]
                    toks += lex(src[j + 1:e], file, budget, False)[:-1]
                    toks.append(Tok("op", ",", line, file))
                    j = e + 1; continue
                if in_tag and ch == '"': in_val = not in_val
                elif ch == "<" and not in_tag and src[j + 1:j + 2].isalpha(): in_tag = True
                elif ch == ">" and in_tag and not in_val: in_tag = False
                piece.append(ch); j += 1
            toks.append(Tok("str", "".join(piece), line, file)); toks.append(Tok("op", ")", line, file))
            i = j + 1; continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            w = src[i:j]
            toks.append(Tok("kw" if w in KEYWORDS else "id", w, line, file))
            i = j; continue
        if src.startswith(("0x", "0X"), i):
            j = i + 2
            while j < n and src[j] in "0123456789abcdefABCDEF":
                j += 1
            if j == i + 2 or (j < n and (src[j].isalnum() or src[j] == "_")) or int(src[i + 2:j], 16) >= 1 << 64:
                raise SystemExit(f"{file}:{line}: malformed hexadecimal literal")
            v = int(src[i + 2:j], 16)
            toks.append(Tok("int", str(v - (1 << 64) if v >= 1 << 63 else v), line, file))
            i = j; continue
        if c.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            toks.append(Tok("int", src[i:j], line, file))
            i = j; continue
        if c == "'":
            j = i + 1
            while j < n and src[j] != "'":
                if src[j] == "\\":
                    j += 1
                j += 1
            ch = decode_escapes(src[i + 1:j].replace("\\'", "'"), f"{file}:{line}")
            if len(ch) != 1:
                raise SystemExit(f"{file}:{line}: bad character literal")
            toks.append(Tok("int", str(ord(ch)), line, file))
            i = j + 1; continue
        if c == "$" and src.startswith('$"', i):
            j, parts, k = i + 2, [], i + 2
            toks.append(Tok("op", "(", line, file)); toks.append(Tok("str", "", line, file))
            while src[j] != '"':
                if src[j] == "\\":
                    j += 2; continue
                if src[j] in "{}" and src[j + 1:j + 2] == src[j]:
                    if j + 1 > k:
                        toks.append(Tok("op", "+", line, file)); toks.append(Tok("str", decode_escapes(src[k:j + 1], file), line, file))
                    j += 2; k = j; continue
                if src[j] == "{":
                    if j > k:
                        toks.append(Tok("op", "+", line, file)); toks.append(Tok("str", decode_escapes(src[k:j], file), line, file))
                    depth, e = 1, j + 1
                    while depth:
                        if src[e] == '"':
                            e += 1
                            while src[e] != '"':
                                e += 2 if src[e] == "\\" else 1
                        elif src[e] == "{": depth += 1
                        elif src[e] == "}": depth -= 1
                        e += 1 if depth else 0
                    toks += [Tok("op", "+", line, file), Tok("id", "to_text", line, file), Tok("op", "(", line, file)]
                    toks += lex(src[j + 1:e], file, budget, False)[:-1]
                    toks.append(Tok("op", ")", line, file))
                    j = e + 1; k = j; continue
                j += 1
            if j > k:
                toks.append(Tok("op", "+", line, file)); toks.append(Tok("str", decode_escapes(src[k:j], file), line, file))
            toks.append(Tok("op", ")", line, file))
            i = j + 1; continue
        if c == '"':
            j = i + 1
            while j < n and src[j] != '"':
                if src[j] == "\\":
                    j += 1
                if src[j] == "\n":
                    raise SystemExit(f"{file}:{line}: newline in string literal")
                j += 1
            toks.append(Tok("str", decode_escapes(src[i + 1:j], f"{file}:{line}"), line, file))
            i = j + 1; continue
        for p in PUNCT:
            if src.startswith(p, i):
                toks.append(Tok("op", p, line, file, i))
                i += len(p)
                break
        else:
            raise SystemExit(f"{file}:{line}: unexpected character {c!r}")
    toks.append(Tok("eof", "", line, file))
    return toks


class Parser:
    # Stage 0 is untyped, but LogText is the one type that changes what a program prints: text
    # that meets it is encoded (the checker's log_encode). So the parser notes which locals,
    # parameters and functions are declared LogText, and marks the values assigned to them.
    cur_const = frozenset()
    log_vars = frozenset()
    ret_log = False
    next_ret_log = False
    def __init__(self, toks):
        self.t, self.p = toks, 0
        self.tmp = 0
        self.pending = []

    # -- helpers --
    def peek(self, k=0):
        return self.t[min(self.p + k, len(self.t) - 1)]

    def at(self, text, k=0):
        tk = self.peek(k)
        return tk.kind in ("op", "kw") and tk.text == text

    def eat(self, text):
        tk = self.peek()
        if not self.at(text):
            raise SystemExit(f"{tk.file}:{tk.line}: expected {text!r}, found {tk.text!r}")
        self.p += 1
        return tk

    def ident(self):
        tk = self.peek()
        if tk.kind != "id":
            raise SystemExit(f"{tk.file}:{tk.line}: expected identifier, found {tk.text!r}")
        self.p += 1
        return tk.text

    # -- types (stage 0 only needs to skip them) --
    def parse_type(self):
        name = self.ident()
        if name == "fn" and self.at("("):
            self.p += 1
            while not self.at(")"):
                self.parse_type()
                if not self.at(")"):
                    self.eat(",")
            self.eat(")"); self.eat("-"); self.eat(">")
            self.parse_type()
        elif name in GENERIC_WORDS and (name != "Html" or self.at("<")):
            self.eat("<"); self.parse_type(); self.eat(">")
        elif self.at("<"):
            self.skip_type_args()
        if self.at("?"):
            self.p += 1
        return name

    # Generics are erased: stage 0 is untyped, so `Box<int>`, `first<int>(...)` and the type
    # parameters of `struct Box<T>` and `T first<T>(...)` are skipped (same rule as the parser).
    def skip_type_args(self):
        self.eat("<")
        while not self.at(">"):
            self.parse_type()
            if not self.at(">"):
                self.eat(",")
        self.eat(">")

    def skip_type_params(self):
        if self.at("<"):
            self.p += 1
            while not self.at(">"):
                self.ident()
                if self.at(":"):           # constraints: T: I<T> + J
                    self.p += 1
                    self.parse_type()
                    while self.at("+"):
                        self.p += 1
                        self.parse_type()
                if not self.at(">"):
                    self.eat(",")
            self.eat(">")

    def type_args_end(self, off):
        if not self.at("<", off):
            return -1
        depth = 0
        i = off
        while i < off + 64:
            tk = self.peek(i)
            if tk.kind == "eof":
                return -1
            if self.at("<", i):
                depth += 1
            elif self.at(">", i):
                depth -= 1
                if depth == 0:
                    return i + 1
            elif not (self.at(",", i) or self.at("?", i) or (tk.kind == "id" and (tk.text in TYPE_WORDS or tk.text[:1].isupper()))):
                return -1
            i += 1
        return -1

    def is_decl_start(self):
        tk = self.peek()
        if tk.kind != "id":
            return False
        if tk.text in TYPE_WORDS:
            return True
        if tk.text in GENERIC_WORDS and self.at("<", 1):
            return True
        end = self.type_args_end(1)
        if end > 0 and (self.peek(end).kind == "id" or (self.at("?", end) and self.peek(end + 1).kind == "id")):
            return True
        if tk.text == "fn" and self.at("(", 1):
            depth, i = 0, 1
            while i < 128 and self.peek(i).kind != "eof":
                if self.at("(", i): depth += 1
                if self.at(")", i):
                    depth -= 1
                    if depth == 0:
                        return self.at("-", i + 1) and self.at(">", i + 2)
                i += 1
        nxt = self.peek(1)
        if nxt.kind == "id":
            return True
        if self.at("?", 1) and self.peek(2).kind == "id":
            return True
        return False

    # -- program --
    def program(self):
        out = []
        while self.peek().kind != "eof":
            out.append(self.decl())
            out += self.pending
            self.pending = []
        return out

    def params(self):
        self.eat("(")
        ps = []
        self.cur_const = set()
        self.log_vars = set()
        self.ret_log, self.next_ret_log = self.next_ret_log, False
        # `take` marks a consuming interface receiver; it changes only checking.
        if self.peek().kind == "id" and self.peek().text == "take" and self.peek(1).kind == "id" and not (self.at(",", 2) or self.at(")", 2)):
            self.p += 1
        while not self.at(")"):
            const = self.at("const")
            if const:
                # A constant parameter: a rule about its callers, with no run-time meaning. Its
                # uses in the body are marked, because print() leaves fixed text as written.
                self.eat("const")
            ty = self.parse_type()
            ps.append(self.ident())
            if const:
                self.cur_const.add(ps[-1])
            if ty == "LogText":
                self.log_vars.add(ps[-1])
            if not self.at(")"):
                self.eat(",")
        self.eat(")")
        return ps

    def decl(self):
        if self.at("lock_order"):
            # K1.4: a compile-time declaration only.
            self.p += 1
            self.ident()
            while self.at("<"):
                self.p += 1
                self.ident()
            self.eat(";")
            return ("lock_order",)
        if self.peek().kind == "id" and self.peek().text == "access" and self.peek(1).kind == "id" and self.at("(", 2):
            # access S (...) { action: cond; ... } (CWE-863): checked by the compiler; skipped here.
            while not self.at("{"):
                self.p += 1
            depth = 0
            while True:
                if self.at("{"): depth += 1
                if self.at("}"):
                    depth -= 1
                    if depth == 0:
                        self.p += 1
                        break
                self.p += 1
            return ("access",)
        if self.at("route"):
            # C1: checked by the compiler; stage 0 only parses it.
            self.p += 1
            self.ident()
            self.p += 1  # the path pattern
            if self.at("public"):
                self.p += 1
            self.eat("policy")
            self.ident()
            self.ident(); self.ident()   # load L
            self.ident(); self.ident()   # handle H
            self.eat(";")
            return ("route",)
        if self.at("import"):
            self.p += 1
            from_std = self.peek().text == "std" and self.peek().kind == "id"
            if from_std:
                self.p += 1
            path = self.peek().text
            self.p += 1
            self.eat(";")
            # T1: `import std "name";` is kept as "std:name", as compiler/parser.cap does.
            return ("import", "std:" + path if from_std else path)
        if self.at("public") and self.at("enum", 1):  # `public enum` (R3)
            self.p += 1
        tk0 = self.peek()
        if tk0.kind == "id" and tk0.text == "export" and self.peek(1).kind in ("id", "kw"):
            self.p += 1           # module visibility does not change what a program does
            return self.decl()
        if tk0.kind == "id" and tk0.text == "interface" and self.peek(1).kind == "id" and (self.at("<", 2) or self.at("{", 2)):
            self.p += 2
            self.skip_type_params()
            self.eat("{")
            while not self.at("}"):
                self.parse_type(); self.ident(); self.params(); self.eat(";")
            self.eat("}")
            return ("skip",)
        if tk0.kind == "id" and tk0.text == "impl" and self.peek(1).kind == "id":
            # Methods become fn_<type>__<method>; _mcall dispatches on the receiver's runtime type.
            self.p += 2
            if self.at("<"):
                self.skip_type_args()
            self.eat("for")
            target = self.parse_type()
            self.eat("{")
            while not self.at("}"):
                self.parse_type()
                mname = self.ident()
                ps = self.params()
                self.pending.append(("fn", f"{target}__{mname}", ps, self.block()))
            self.eat("}")
            return ("skip",)
        if self.at("enum"):
            self.p += 1
            name = self.ident()
            self.skip_type_params()
            self.eat("{")
            variants = []
            while not self.at("}"):
                v = self.ident()
                n = 0
                if self.at("("):
                    self.p += 1
                    while not self.at(")"):
                        self.parse_type(); self.ident(); n += 1
                        if not self.at(")"):
                            self.eat(",")
                    self.eat(")")
                variants.append((v, n))
                if not self.at("}"):
                    self.eat(",")
            self.eat("}")
            return ("enum", name, variants)
        # `public struct` (R3): skip `public` only when a struct declaration follows (`public policy` is below)
        if self.at("public") and any(self.at(m, 1) for m in ("struct", "sensitive", "linear", "lockable", "opaque")):
            self.p += 1
        while self.at("sensitive") or self.at("linear") or self.at("lockable") or self.at("opaque"):
            self.p += 1
        if self.at("struct"):
            self.p += 1
            name = self.ident()
            self.skip_type_params()
            self.eat("{")
            fields = []
            while not self.at("}"):
                self.parse_type()
                fname = self.ident()
                if self.at("("):
                    ps = ["self"] + self.params()
                    self.pending.append(("fn", f"{name}__{fname}", ps, self.block()))
                    continue
                fields.append(fname)
                self.eat(";")
            self.eat("}")
            return ("struct", name, fields)
        if self.at("const"):
            self.p += 1
            self.parse_type()
            name = self.ident()
            self.eat("=")
            e = self.expr()
            self.eat(";")
            return ("const", name, e)
        if self.at("test"):
            self.p += 1
            self.p += 1  # name string
            self.block()
            return ("skip",)
        if self.at("public"):
            self.p += 1
        if self.at("policy"):
            self.p += 1
            name = self.ident()
            ps = self.params()
            return ("fn", "pol_" + name, ps, self.block())
        if self.at("protected"):
            self.p += 1
            self.eat("("); self.ident(); self.eat(")")
        rt = self.parse_type()
        name = self.ident()
        self.skip_type_params()
        if rt == "LogText":
            LOG_FNS.add(name)
            self.next_ret_log = True
        ps = self.params()
        return ("fn", name, ps, self.block())

    # -- statements --
    def block(self):
        self.eat("{")
        body = []
        while not self.at("}"):
            body.append(self.stmt())
        self.eat("}")
        return body

    def stmt(self):
        if self.at("{"):
            return ("block", self.block())
        if self.at("match"):
            self.p += 1
            self.eat("(")
            e = self.expr()
            self.eat(")")
            self.eat("{")
            cases = []
            while not self.at("}"):
                if self.at("else"):
                    self.p += 1
                    cases.append((None, [], self.block()))
                    continue
                self.eat("case")
                v = self.ident()
                binds = []
                if self.at("("):
                    self.p += 1
                    while not self.at(")"):
                        binds.append(self.ident())
                        if not self.at(")"):
                            self.eat(",")
                    self.eat(")")
                cases.append((v, binds, self.block()))
            self.eat("}")
            return ("match", e, cases)
        if self.at("if"):
            self.p += 1
            self.eat("(")
            if self.at("let"):
                self.p += 1
                v = self.ident()
                self.eat("=")
                e = self.expr()
                self.eat(")")
                cond = ("let", v, e)
            else:
                cond = self.expr()
                self.eat(")")
            then = self.block()
            els = None
            if self.at("else"):
                self.p += 1
                els = [self.stmt()] if self.at("if") else self.block()
            return ("if", cond, then, els)
        if self.at("locking"):
            # K1.2: a critical section; with no threads yet the lock itself does nothing.
            self.p += 1
            self.eat("(")
            self.expr()
            self.eat(")")
            return ("block", self.block())
        if self.at("while"):
            self.p += 1
            self.eat("(")
            c = self.expr()
            self.eat(")")
            return ("while", c, self.block())
        if self.at("for"):
            self.p += 1
            self.eat("(")
            init = self.simple_stmt()
            c = self.expr()
            self.eat(";")
            step = self.simple_stmt(end=")")
            return ("for", init, c, step, self.block())
        if self.at("return"):
            self.p += 1
            e = None if self.at(";") else self.expr()
            self.eat(";")
            if self.ret_log and e is not None:
                e = ("logwant", e)
            return ("return", e)
        if self.at("break"):
            self.p += 1; self.eat(";"); return ("break",)
        if self.at("continue"):
            self.p += 1; self.eat(";"); return ("continue",)
        if self.at("assert_denied") or self.at("assert_granted"):
            self.p += 1
            self.ident()
            self.args()
            self.eat(";")
            return ("expr", ("lit", "None"))   # tests are not run by stage 0
        return self.simple_stmt()

    def simple_stmt(self, end=";"):
        if self.is_decl_start():
            ty = self.parse_type()
            name = self.ident()
            self.eat("=")
            e = self.expr()
            self.eat(end)
            if ty == "LogText":
                self.log_vars.add(name)
                e = ("logwant", e)
            return ("decl", name, e)
        e = self.expr()
        if self.at("++") or self.at("--"):
            op = "+=" if self.at("++") else "-="
            self.p += 1
            self.eat(end)
            return ("assign", e, op, ("int", 1))
        if self.at("=") or self.at("+=") or self.at("-="):
            op = self.peek().text
            self.p += 1
            rhs = self.expr()
            self.eat(end)
            if e[0] == "lvar":
                e = ("var", e[1])
                if op in ("=", "+="):
                    rhs = ("logwant", rhs)
            return ("assign", e, op, rhs)
        self.eat(end)
        return ("expr", e)

    # -- expressions --
    BIN = [["||"], ["&&"], ["==", "!="], ["<", "<=", ">", ">="], ["|"], ["^"], ["&"], ["<<", ">>", ">>>"],
           ["+", "-"], ["*", "/", "%"]]

    def op_here(self):
        """The operator at the cursor and how many tokens it spans: touching '>' tokens make >> and >>>."""
        t = self.peek()
        if t.kind != "op":
            return None, 0
        if t.text == ">":
            k = 1
            while k < 3 and self.peek(k).text == ">" and self.peek(k).pos == t.pos + k:
                k += 1
            return ">" * k, k
        return t.text, 1

    def expr(self, lvl=0):
        if lvl == len(self.BIN):
            return self.unary()
        e = self.expr(lvl + 1)
        while True:
            op, width = self.op_here()
            if op not in self.BIN[lvl]:
                return e
            self.p += width
            e = ("bin", op, e, self.expr(lvl + 1))

    def unary(self):
        if self.at("!"):
            self.p += 1
            return ("not", self.unary())
        if self.at("-"):
            self.p += 1
            return ("neg", self.unary())
        if self.at("~"):
            self.p += 1
            return ("bnot", self.unary())
        return self.postfix(self.primary())

    def args(self):
        self.eat("(")
        a = []
        while not self.at(")"):
            a.append(self.expr())
            if not self.at(")"):
                self.eat(",")
        self.eat(")")
        return a

    def postfix(self, e):
        while True:
            if self.at("."):
                self.p += 1
                name = self.ident()
                if self.at("("):
                    e = ("method", e, name, self.args())
                else:
                    e = ("field", e, name)
            elif self.at("["):
                self.p += 1
                i = self.expr()
                self.eat("]")
                e = ("index", e, i)
            elif self.at("?"):
                # Postfix ? on a Result: _try raises on Err and the function returns that Err.
                self.p += 1
                e = ("call", "_try", [e])
            else:
                return e

    def primary(self):
        tk = self.peek()
        if tk.kind == "int":
            self.p += 1
            return ("int", int(tk.text))
        if tk.kind == "str":
            self.p += 1
            return ("str", tk.text)
        if self.at("true"):
            self.p += 1; return ("lit", "True")
        if self.at("false"):
            self.p += 1; return ("lit", "False")
        if self.at("none"):
            self.p += 1; return ("lit", "None")
        if self.at("("):
            self.p += 1
            e = self.expr()
            self.eat(")")
            return e
        if self.at("new"):
            self.p += 1
            name = self.ident()
            if name in ("List", "Map"):
                self.eat("<"); self.parse_type(); self.eat(">")
                self.eat("("); self.eat(")")
                return ("lit", "[]" if name == "List" else "{}")
            if self.at("<"):
                self.skip_type_args()
            self.eat("{")
            inits = []
            while not self.at("}"):
                f = self.ident()
                self.eat(":")
                inits.append((f, self.expr()))
                if not self.at("}"):
                    self.eat(",")
            self.eat("}")
            return ("new", name, inits)
        if self.at("|") or self.at("||"):
            params = []
            if self.at("||"):
                self.p += 1
            else:
                self.p += 1
                while not self.at("|"):
                    self.parse_type()
                    params.append(self.ident())
                    if not self.at("|"):
                        self.eat(",")
                self.eat("|")
            if self.at("-") and self.at(">", 1):
                self.p += 2
                self.parse_type()
            if self.at("{"):
                body = self.block()
            else:
                body = [("return", self.expr())]
            return ("closure", params, body)
        if self.at("authorize"):
            self.p += 1
            name = self.ident()
            return ("authorize", name, self.args())
        if tk.kind == "id":
            self.p += 1
            end = self.type_args_end(0)
            if end > 0 and self.at(".", end):
                self.skip_type_args()
                return ("var", tk.text)
            if end > 0 and self.at("(", end):
                self.skip_type_args()
                return ("call", tk.text, self.args())
            if self.at("("):
                return ("call", tk.text, self.args())
            return ("cvar" if tk.text in self.cur_const else "lvar" if tk.text in self.log_vars else "var", tk.text)
        raise SystemExit(f"{tk.file}:{tk.line}: unexpected {tk.text!r}")


BUILTINS = {
    "print", "println", "int_to_str", "char_str", "read_line",
    "args", "exit", "join", "assert", "validate_ident", "validate_int", "escape_c",
    "escape_html", "escape_log", "trust", "taint", "sql_query", "run", "secret_env",
    "secret_eq", "hash", "hash_verify", "hash_password", "verify_password", "needs_rehash", "os_random_bytes", "seachest_fail_closed", "seachest_process_flags", "seachest_code_block", "seachest_code_digest", "seachest_clock_ns", "seachest_jitter_steps",
    "escape_csv", "validate_path", "validate_name", "path_join", "path_text", "validate_range", "to_text",
    "wrapping_add", "wrapping_sub", "wrapping_mul", "wrapping_shl", "read_bytes", "flush", "escape_json", "taint_char",
    "destroy", "html_lit", "url", "host_stdout", "stdout_write",
    "host_start_directory", "host_temp_directory", "host_arg_directory", "host_arg_parent", "arg_name", "host_close", "dir_sub", "dir_read", "dir_write", "dir_create", "dir_make", "dir_remove", "dir_write_html", "dir_write_log", "dir_write_csv", "dir_list", "dir_error",
}

PRELUDE = r'''
import sys, re, hashlib, os, stat, codecs
sys.setrecursionlimit(200000)
I64MIN, I64MAX = -(1 << 63), (1 << 63) - 1
def _panic(msg, cwe):
    sys.stderr.write("runtime check failed: %s [%s prevented]\n" % (msg, cwe)); sys.exit(101)
def _chk(v):
    if v < I64MIN or v > I64MAX: _panic("integer overflow", "CWE-190")
    return v
class _Fx(str):
    """Fixed text (a literal, a constant, a constant parameter) as a direct operand of `+`."""
def _plus(a, b):
    if isinstance(a, str):
        # Text joined to LogText is LogText: fixed text as written, computed text encoded, which
        # is what the checker arranges in the compiled backends.
        la, lb = isinstance(a, _Log), isinstance(b, _Log)
        if la or lb:
            if not la and not isinstance(a, _Fx): a = b_escape_log(a)
            if not lb and not isinstance(b, _Fx): b = b_escape_log(b)
            return _Log(str.__add__(a, b))
        return str.__add__(a, b)
    return _chk(a + b)
class _Log(str):
    """LogText: text encoded by escape_log(). print() writes it as it is."""
def _auto_log(v):
    # What the checker inserts around each computed part of a print() argument.
    return v if isinstance(v, _Log) else b_escape_log(v)
def _aslog(v):
    # A value the checker has made LogText: its computed parts are encoded already.
    return v if isinstance(v, _Log) else _Log(v)
def _auto_text(v):
    if isinstance(v, (bool, int)): return b_to_text(v)
    return _auto_log(v)
def _sub(a, b): return _chk(a - b)
def _mul(a, b): return _chk(a * b)
def _div(a, b):
    if b == 0: _panic("division by zero", "CWE-369")
    q = abs(a) // abs(b)
    return _chk(q if (a >= 0) == (b >= 0) else -q)
def _mod(a, b):
    if b == 0: _panic("division by zero", "CWE-369")
    return a - b * _div(a, b) if not (a == I64MIN and b == -1) else 0
def _neg(a): return _chk(-a)
def _signed(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v
def _count(n):
    if n < 0 or n > 63: _panic("shift count outside 0..63", "CWE-1335")
    return n
def _shl(a, n): return _chk(a << _count(n))
def _sar(a, n): return a >> _count(n)
def _shr(a, n): return _signed((a & ((1 << 64) - 1)) >> _count(n))
# destroy(r) ends a linear value (K1.1); the compiler removes the call, so it does nothing.
def b_destroy(r): return None
def b_wrapping_add(a, b): return _signed(a + b)
def b_wrapping_sub(a, b): return _signed(a - b)
def b_wrapping_mul(a, b): return _signed(a * b)
def b_wrapping_shl(a, n): return _signed(a << _count(n))
def _at(s, i):
    if i < 0 or i >= len(s): _panic("string index out of bounds", "CWE-125")
    return ord(s[i])
def _slice(s, a, b):
    if a < 0 or b < a or b > len(s): _panic("string slice out of bounds", "CWE-125")
    return s[a:b]
def _idx(l, i):
    if i < 0 or i >= len(l): _panic("list index out of bounds", "CWE-125")
    return l[i]
def _setidx(l, i, v):
    if i < 0 or i >= len(l): _panic("list index out of bounds", "CWE-787")
    l[i] = v
class _Propagate(Exception):
    def __init__(self, err): self.err = err
def fn__try(r):
    if r.v == "Err": raise _Propagate(r)
    return r.vals[0]
class _Enum:
    __slots__ = ("v", "vals")
    def __init__(self, v, vals): self.v, self.vals = v, vals
    def __eq__(self, o): return self.v == o.v and self.vals == o.vals
    def __ne__(self, o): return not self.__eq__(o)
def _pop(l): return l.pop() if l else None
def _insert(l, i, v):
    if i < 0 or i > len(l): _panic("list insert position out of bounds", "CWE-787")
    l.insert(i, v)
def _remove_at(l, i):
    if i < 0 or i >= len(l): _panic("list index out of bounds", "CWE-125")
    return l.pop(i)
_MISSING = object()
class _Struct:
    __slots__ = ()
def _mcall(recv, name, *args):
    if isinstance(recv, bool): owner = "bool"
    elif isinstance(recv, int): owner = "int"
    elif isinstance(recv, str): owner = "string"
    else: owner = type(recv).__name__[2:]
    return globals()["fn_" + owner + "__" + name](recv, *args)
class _Grant:
    def __init__(self, bound): self.bound = bound
def _authorize(pol, args):
    return _Grant(args) if pol(*args) else None
def b_print(s): sys.stdout.buffer.write(s.encode("latin-1"))
class _StandardOutput:
    """Standard output as a data channel: stdout_write() writes its bytes as given and flushes."""
def b_host_stdout(): return _StandardOutput()
def b_stdout_write(out, data):
    if getattr(out, "status", 0): return out.status
    try:
        b_print(data); sys.stdout.buffer.flush()
    except (OSError, ValueError):
        out.status = -16   # PLATFORM_FAILURE, and the handle stays failed, as in the runtimes
        return out.status
    return 0
def b_println(s): b_print(s + "\n")
def b_int_to_str(i): return str(i)
def b_char_str(c):
    if c < 0 or c > 255: _panic("char_str out of range", "CWE-704")
    return chr(c)
def b_read_line(mx):
    if mx < 0 or mx > (1 << 20): _panic("read_line() limit outside 0..1 MiB", "CWE-789")
    out = bytearray()
    while True:
        ch = sys.stdin.buffer.read(1)
        if not ch: break
        if ch == b"\n": break
        if len(out) >= mx: _panic("read_line() input exceeds explicit byte limit", "CWE-789")
        out.extend(ch)
    return None if not out and not ch else bytes(out).decode("latin-1")
def b_read_bytes(n):
    if n < 0 or n > (1 << 30): _panic("read_bytes() count outside 0..2^30", "CWE-789")
    if n == 0: return ""
    out = bytearray()
    while len(out) < n:
        got = sys.stdin.buffer.read1(min(n - len(out), 65536))
        if not got: break
        out.extend(got)
    return None if not out else bytes(out).decode("latin-1")
def b_flush(): sys.stdout.flush()
# Directory capabilities (std/fs): the decisions of runtime/capstan_rt.h, "Directory
# capabilities", made in the same order with the same errors. A name is resolved beneath its
# Directory one component at a time (_fs_walk), as the C runtime does on macOS, because Python
# has no openat2.
_FS_RIGHTS = {"read": 1, "write": 2, "create": 4, "list": 8}
_HE_INVALID_ARGUMENT, _HE_INVALID_CAPABILITY, _HE_LIMIT, _HE_UNSUPPORTED, _HE_PLATFORM = -1, -2, -8, -15, -16
_HE_FS_DENIED, _HE_FS_NOT_FOUND, _HE_FS_EXISTS, _HE_FS_NOT_REGULAR, _HE_FS_NAME_COLLISION = -20, -21, -22, -23, -24
_FS_OK = hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY") and all(
    f in os.supports_dir_fd for f in (os.open, os.stat, os.mkdir, os.unlink, os.rename, os.link)) and os.scandir in os.supports_fd
class _Dir:
    __slots__ = ("fd", "rights", "err", "parent", "tmp")
    def __init__(self, fd, rights, parent): self.fd, self.rights, self.err, self.parent, self.tmp = fd, rights, 0, parent, None
def _fs_rights(r):
    bits = 0
    for w in r.split(","):
        if w not in _FS_RIGHTS: return -1
        bits |= _FS_RIGHTS[w]
    return bits
def _fs_bytes(t):
    # Program text is one character per byte; a command-line argument Python decoded otherwise
    # goes back to the bytes it came from.
    try: return t.encode("latin-1")
    except UnicodeEncodeError: return os.fsencode(t)
def _fs_components_ok(t, absolute):
    # cap_workspace_components_ok: not empty, no NUL, no empty, "." or ".." component.
    if t == "" or "\0" in t: return False
    if absolute:
        if t[0] != "/": return False
        if t == "/": return True
        t = t[1:]
    elif t[0] == "/": return False
    return all(seg not in ("", ".", "..") for seg in t.split("/"))
def _fs_errno(e):
    import errno as E
    n = e.errno
    if n in (E.ENOENT, E.ENOTDIR): return _HE_FS_NOT_FOUND
    if n in (E.EEXIST, E.ENOTEMPTY): return _HE_FS_EXISTS
    if n in (E.EACCES, E.EPERM, E.EROFS): return _HE_FS_DENIED
    if n in (E.ELOOP, E.EXDEV, E.EAGAIN): return _HE_FS_DENIED
    if n in (E.ENOSYS, E.EOPNOTSUPP): return _HE_UNSUPPORTED
    if n in (E.EFBIG, E.ENOSPC, E.EDQUOT, E.ENAMETOOLONG): return _HE_LIMIT
    if n == E.EILSEQ: return _HE_FS_NAME_COLLISION   # _fs_walk: not the stored name
    return _HE_PLATFORM
def _fs_may_fold(dirfd):
    # cap_fs_may_fold: 0 if the directory compares names by bytes, 1 if it may match another
    # spelling (its entries are listed), 2 if it folds ASCII case only or its case-folding flag
    # cannot be read (the name is probed). By file-system type, as in the C runtime.
    if not sys.platform.startswith("linux"): return 1
    import ctypes, fcntl, array
    buf = ctypes.create_string_buffer(256)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.fstatfs(dirfd, buf) != 0: return 1
    t = int.from_bytes(buf.raw[:8], "little") & 0xFFFFFFFF
    if t in (0x9123683E, 0x9FA0, 0x62656572, 0x858458F6): return 0
    if t == 0x58465342: return 2
    if t in (0xEF53, 0xF2F52010, 0x01021994, 0x794C7630):
        try: rfd = os.open(b".", _FS_DIR, dir_fd=dirfd)
        except OSError: return 2
        try:
            flags = array.array("i", [0])
            fcntl.ioctl(rfd, 0x80086601, flags, True)
        except OSError as e:
            import errno as E
            return 0 if e.errno in (E.ENOTTY, E.EOPNOTSUPP, E.EINVAL) else 1
        finally: os.close(rfd)
        return 1 if flags[0] & 0x40000000 else 0
    return 1
def _fs_exact(dirfd, name, ino):
    # cap_fs_exact: True if name, which reached the object with inode ino in dirfd (None: nothing
    # yet), is the entry stored with exactly those bytes, or if nothing answers to it.
    k = _fs_may_fold(dirfd)
    if k == 0: return True
    if ino is None:
        try: ino = os.stat(name, dir_fd=dirfd, follow_symlinks=False).st_ino
        except OSError: return True
    if k == 1:
        try: lfd = os.open(b".", _FS_DIR, dir_fd=dirfd)
        except OSError: return False
        try:
            with os.scandir(lfd) as it:
                return any(os.fsencode(ent.name) == name and ent.inode() == ino for ent in it)
        except OSError: return False
        finally: os.close(lfd)
    if any(c >= 0x80 for c in name): return False
    sw = name.swapcase()
    if sw == name: return True
    try: return os.stat(sw, dir_fd=dirfd, follow_symlinks=False).st_ino != ino
    except OSError: return True
def _fs_exact_last(pdir, name):
    # cap_fs_exact_last: 0 if the last name may be acted on, or the error.
    return 0 if _fs_exact(pdir, name, None) else _HE_FS_NAME_COLLISION
def _fs_mount(fd):
    # The mount a descriptor is on, as a value two descriptors on one mount share. Linux: mnt_id
    # from /proc/self/fdinfo, which a bind mount of the same file system changes (st_dev does
    # not). macOS: the device, the file-system id and the mount-on path from fstatfs, as
    # cap_fs_same_mount in the C runtime: a second mount of the same volume (bindfs, nullfs, a
    # disk image mounted twice) has another mount-on path. Where the mount cannot be told, the
    # walk is refused (ENOSYS) rather than allowed to cross one unseen.
    import errno as E
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/self/fdinfo/%d" % fd, "rb") as f:
                for line in f:
                    if line.startswith(b"mnt_id:"): return int(line.split()[1])
        except OSError: pass
        raise OSError(E.ENOSYS, "mount id")
    if sys.platform == "darwin":
        import ctypes, platform
        # struct statfs (64-bit inodes): f_fsid at 48 (two int32), f_mntonname at 88
        # (MAXPATHLEN bytes); 2168 bytes in all. x86-64 needs the $INODE64 symbol for it.
        libc = ctypes.CDLL(None, use_errno=True)
        name = "fstatfs" if platform.machine() == "arm64" else "fstatfs$INODE64"
        fn = getattr(libc, name, None)
        if fn is None: raise OSError(E.ENOSYS, "fstatfs")
        buf = ctypes.create_string_buffer(2168)
        if fn(fd, buf) != 0: raise OSError(ctypes.get_errno() or E.EIO, "fstatfs")
        raw = buf.raw
        return (os.fstat(fd).st_dev, raw[48:56], raw[88:88 + 1024].split(b"\0", 1)[0])
    raise OSError(E.ENOSYS, "mount identity")
def _fs_walk(base, path, flags, same_dev):
    # cap_fs_walk. Open path (bytes) beneath the directory descriptor base. No component is
    # empty, "." or "..", and each is one name opened with O_NOFOLLOW relative to the descriptor
    # of the one before, which is a real directory: so every step goes down exactly one
    # directory entry, a symlink at any component (the last included) is refused, not followed,
    # and nothing is looked up from a path string twice. With same_dev a component on another
    # mount than base (a bind mount included) is refused, and each name must be the one its
    # directory stores. Raises OSError; ELOOP for any symlink. base stays open.
    import errno as E
    root = os.fstat(base)
    root_mount = _fs_mount(base) if same_dev else None
    cur, parts = base, path.split(b"/")
    try:
        for k, seg in enumerate(parts):
            last = k == len(parts) - 1
            if seg in (b"", b".", b".."): raise OSError(E.EINVAL, "component")
            if len(seg) > 255: raise OSError(E.ENAMETOOLONG, "component")
            try:
                fd = os.open(seg, (flags if last else _FS_HANDLE) | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=cur)
            except OSError as e:
                # Kernels disagree on the error for a refused symlink; report one.
                try: link = stat.S_ISLNK(os.stat(seg, dir_fd=cur, follow_symlinks=False).st_mode)
                except OSError: link = False
                if link: raise OSError(E.ELOOP, "symlink")
                raise e
            try:
                st = os.fstat(fd)
                if same_dev and (st.st_dev != root.st_dev or _fs_mount(fd) != root_mount): raise OSError(E.EXDEV, "mount")
                if not last and not stat.S_ISDIR(st.st_mode): raise OSError(E.ENOTDIR, "component")
                # Beneath a Directory (not an operator's root): the exact-name rule.
                if same_dev and not _fs_exact(cur, seg, st.st_ino): raise OSError(E.EILSEQ, "name")
            except OSError:
                os.close(fd); raise
            if cur != base: os.close(cur)
            cur = fd
        fd, cur = cur, base
        return fd
    finally:
        if cur != base: os.close(cur)
_FS_DIR = getattr(os, "O_RDONLY", 0) | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
# A Directory's descriptor, and each directory a walk passes through: O_PATH where there is one,
# so search permission is all a directory needs (as in the C and native runtimes).
_FS_HANDLE = getattr(os, "O_PATH", 0) | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0) if hasattr(os, "O_PATH") else _FS_DIR
def _dir_open_beneath(d, rel, flags):
    if rel == "": return os.open(b".", flags | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=d.fd)
    return _fs_walk(d.fd, _fs_bytes(rel), flags, True)
def _dir_open_parent(d, rel):
    # The directory part of rel, opened beneath d, and the last segment.
    b = _fs_bytes(rel)
    cut = b.rfind(b"/")
    if cut < 0: return os.open(b".", _FS_DIR | os.O_NOFOLLOW, dir_fd=d.fd), b
    return _fs_walk(d.fd, b[:cut], _FS_DIR, True), b[cut + 1:]
def _dir_live(d):
    if not isinstance(d, _Dir): _panic("host handle of the wrong kind", "CWE-843")
    h = d
    while h is not None:
        if h.fd < 0: return _HE_INVALID_CAPABILITY
        h = h.parent
    return 0
def _dir_fail(d, err):
    d.err = err
    return err
# Root issuers (SINK-TYPES-PATHS-V0.1 section 2): cap_host_start_directory and the rest of
# runtime/capstan_rt.h, the same decisions.
def _fs_secure_process():
    return os.getuid() != os.geteuid() or os.getgid() != os.getegid()
def _fs_issue(fd, bits):
    d = _Dir(fd, bits, None)
    d.tmp = None
    return d
def b_host_start_directory(rights):
    bits = _fs_rights(rights)
    if not _FS_OK or bits <= 0 or _fs_secure_process(): return None
    try: return _fs_issue(os.open(b".", _FS_HANDLE), bits)
    except OSError: return None
def _fs_arg(i):
    if i < 0 or i >= len(sys.argv) - 1 or _fs_secure_process(): return None
    a = _fs_bytes(sys.argv[i + 1])
    return a if 0 < len(a) <= 4096 else None
def _fs_arg_cut(a):
    cut = a.rfind(b"/") + 1
    return cut if _name_ok(a[cut:].decode("latin-1")) else -1
def b_arg_name(i):
    a = _fs_arg(i)
    if a is None or _fs_arg_cut(a) < 0: return None
    return a[_fs_arg_cut(a):].decode("latin-1")
def b_host_arg_directory(i, rights):
    bits, a = _fs_rights(rights), _fs_arg(i)
    if not _FS_OK or bits <= 0 or a is None: return None
    try: return _fs_issue(os.open(a, _FS_HANDLE), bits)
    except OSError: return None
def b_host_arg_parent(i, rights):
    bits, a = _fs_rights(rights), _fs_arg(i)
    if not _FS_OK or bits <= 0 or a is None: return None
    cut = _fs_arg_cut(a)
    if cut < 0: return None
    try: return _fs_issue(os.open(a[:cut] if cut else b".", _FS_HANDLE), bits)
    except OSError: return None
def b_host_temp_directory():
    if not _FS_OK: return None
    try:
        slash = os.open(b"/", _FS_DIR)
        try: base = _fs_walk(slash, b"private/tmp" if sys.platform == "darwin" else b"tmp", _FS_DIR, False)
        finally: os.close(slash)
    except OSError: return None
    for _ in range(16):
        name = b"capstan-" + os.urandom(12).hex().encode()
        try: os.mkdir(name, 0o700, dir_fd=base)
        except FileExistsError: continue
        except OSError: break
        try: fd = os.open(name, _FS_HANDLE | os.O_NOFOLLOW, dir_fd=base)
        except OSError:
            try: os.rmdir(name, dir_fd=base)
            except OSError: pass
            break
        st = os.fstat(fd)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.geteuid() or st.st_mode & 0o777 != 0o700:
            os.close(fd)
            try: os.rmdir(name, dir_fd=base)
            except OSError: pass
            break
        d = _fs_issue(fd, 15)
        d.tmp = (base, name)
        return d
    os.close(base)
    return None
def b_host_close(h):
    if h is None: return
    if not isinstance(h, _Dir): _panic("host handle of the wrong kind", "CWE-843")
    if h.fd >= 0:
        try: os.close(h.fd)
        except OSError: pass
        h.fd = -1
    if getattr(h, "tmp", None):   # host_temp_directory(): removed if empty
        base, name = h.tmp
        try: os.rmdir(name, dir_fd=base)
        except OSError: pass
        os.close(base)
        h.tmp = None
def b_dir_error(d):
    live = _dir_live(d)
    return live if live else d.err
def b_dir_sub(d, rel, rights):
    if _dir_live(d): _dir_fail(d, _HE_INVALID_CAPABILITY); return None
    bits = _fs_rights(rights)
    if bits <= 0: _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    if bits & ~d.rights: _dir_fail(d, _HE_FS_DENIED); return None   # attenuate only
    if not _fs_components_ok(rel, False): _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    try: fd = _dir_open_beneath(d, rel, _FS_HANDLE)
    except OSError as e: _dir_fail(d, _fs_errno(e)); return None
    d.err = 0
    return _Dir(fd, bits, d)
def b_dir_read(d, rel, mx):
    if mx < 0 or mx > (1 << 30): _panic("dir_read() limit outside 0..2^30", "CWE-789")
    if _dir_live(d): _dir_fail(d, _HE_INVALID_CAPABILITY); return None
    if not d.rights & 1: _dir_fail(d, _HE_FS_DENIED); return None
    if not _fs_components_ok(rel, False): _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    try: fd = _dir_open_beneath(d, rel, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    except OSError as e: _dir_fail(d, _fs_errno(e)); return None
    try:
        # The descriptor the walk opened is the one that is read: a FIFO, device, directory or
        # hard-linked file is refused, never read, and the inode must not change meanwhile.
        try: a = os.fstat(fd)
        except OSError: _dir_fail(d, _HE_PLATFORM); return None
        if not stat.S_ISREG(a.st_mode) or a.st_nlink != 1: _dir_fail(d, _HE_FS_NOT_REGULAR); return None
        if a.st_size > mx: _dir_fail(d, _HE_LIMIT); return None
        out = bytearray()
        try:
            while len(out) <= mx:
                got = os.read(fd, min(65536, mx + 1 - len(out)))
                if not got: break
                out.extend(got)
            b = os.fstat(fd)
        except OSError: _dir_fail(d, _HE_PLATFORM); return None
        if len(out) > mx or (a.st_dev, a.st_ino, a.st_nlink, a.st_size, a.st_mtime_ns, a.st_ctime_ns) != \
                (b.st_dev, b.st_ino, b.st_nlink, b.st_size, b.st_mtime_ns, b.st_ctime_ns):
            _dir_fail(d, _HE_PLATFORM); return None
        d.err = 0
        return bytes(out).decode("latin-1")
    finally: os.close(fd)
_FS_TEMP = [0]
def _dir_write_temp(pdir, data, mode):
    # data in a fresh, fsynced temporary file in pdir: (0, its name) or (error, None).
    import time
    fd, tmp = -1, None
    for attempt in range(16):
        _FS_TEMP[0] += 1
        tmp = (".capstan-%x-%x-%x" % (os.getpid(), _FS_TEMP[0] ^ (time.monotonic_ns() % 1000000000), attempt)).encode("ascii")
        try:
            fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode, dir_fd=pdir)
            break
        except FileExistsError: continue
        except OSError as e: return _fs_errno(e), None
    if fd < 0: return _HE_FS_EXISTS, None
    try:
        try:
            view = memoryview(data.encode("latin-1"))
            while len(view): view = view[os.write(fd, view):]
            os.fsync(fd)
        finally: os.close(fd)
    except OSError as e:
        try: os.unlink(tmp, dir_fd=pdir)
        except OSError: pass
        return _fs_errno(e), None
    return 0, tmp
def _dir_lstat(pdir, name):
    return os.stat(name, dir_fd=pdir, follow_symlinks=False)
def b_dir_write(d, rel, data):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
        exact = _fs_exact_last(pdir, name)
        if exact: return _dir_fail(d, exact)
        mode, existed = 0o644, False
        try:
            st = _dir_lstat(pdir, name)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1: return _dir_fail(d, _HE_FS_NOT_REGULAR)
            if not d.rights & 2: return _dir_fail(d, _HE_FS_DENIED)
            mode, existed = st.st_mode & 0o777, True
        except FileNotFoundError:
            if not d.rights & 4: return _dir_fail(d, _HE_FS_DENIED)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        err, tmp = _dir_write_temp(pdir, data, mode)
        if err: return _dir_fail(d, err)
        # A file that was there is replaced; a new one is linked, which never replaces.
        try:
            if existed: os.rename(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir)
            else: os.link(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir, follow_symlinks=False)
        except OSError as e:
            try: os.unlink(tmp, dir_fd=pdir)
            except OSError: pass
            return _dir_fail(d, _fs_errno(e))
        if not existed:
            try: os.unlink(tmp, dir_fd=pdir)
            except OSError: pass
        try: os.fsync(pdir)
        except OSError: return _dir_fail(d, _HE_PLATFORM)
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_write_html(d, rel, data): return b_dir_write(d, rel, data)
def b_dir_write_log(d, rel, data): return b_dir_write(d, rel, data)
def b_dir_write_csv(d, rel, data): return b_dir_write(d, rel, data)
def b_dir_create(d, rel, data):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not d.rights & 4: return _dir_fail(d, _HE_FS_DENIED)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
        exact = _fs_exact_last(pdir, name)
        if exact: return _dir_fail(d, exact)
        err, tmp = _dir_write_temp(pdir, data, 0o644)
        if err: return _dir_fail(d, err)
        # A link never replaces: the content is complete before the name appears.
        failed = None
        try: os.link(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir, follow_symlinks=False)
        except OSError as e: failed = _fs_errno(e)
        except NotImplementedError: failed = _HE_UNSUPPORTED
        try: os.unlink(tmp, dir_fd=pdir)
        except OSError: pass
        if failed: return _dir_fail(d, failed)
        try: os.fsync(pdir)
        except OSError: return _dir_fail(d, _HE_PLATFORM)
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_make(d, rel):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not d.rights & 4: return _dir_fail(d, _HE_FS_DENIED)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
        exact = _fs_exact_last(pdir, name)
        if exact: return _dir_fail(d, exact)
        try:
            os.mkdir(name, 0o755, dir_fd=pdir)
            os.fsync(pdir)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_remove(d, rel):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not d.rights & 2: return _dir_fail(d, _HE_FS_DENIED)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
        exact = _fs_exact_last(pdir, name)
        if exact: return _dir_fail(d, exact)
        try:
            if not stat.S_ISREG(_dir_lstat(pdir, name).st_mode): return _dir_fail(d, _HE_FS_NOT_REGULAR)
            os.unlink(name, dir_fd=pdir)
            os.fsync(pdir)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_list(d, rel, mx=None):
    if mx is None: rel, mx = "", rel   # dir_list(d, max): d itself
    if mx < 1 or mx > (1 << 20): _panic("dir_list() limit outside 1..2^20", "CWE-789")
    if _dir_live(d): _dir_fail(d, _HE_INVALID_CAPABILITY); return None
    if not d.rights & 8: _dir_fail(d, _HE_FS_DENIED); return None
    if rel != "" and not _fs_components_ok(rel, False): _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    try: fd = _dir_open_beneath(d, rel, _FS_DIR)
    except OSError as e: _dir_fail(d, _fs_errno(e)); return None
    try:
        names = []
        try:
            with os.scandir(fd) as it:
                for ent in it:
                    if len(names) == mx: _dir_fail(d, _HE_LIMIT); return None
                    names.append(os.fsencode(ent.name))
        except OSError as e: _dir_fail(d, _fs_errno(e)); return None
        d.err = 0
        return [n.decode("latin-1") for n in sorted(names)]
    finally: os.close(fd)

def _filesystem_bytes_len(value):
    # Count host argv/environment bytes incrementally; do not make a second
    # unbounded copy of a potentially oversized secret or command-line value.
    encoder = codecs.getincrementalencoder(sys.getfilesystemencoding())(
        errors=sys.getfilesystemencodeerrors()
    )
    total = 0
    for start in range(0, len(value), 4096):
        total += len(encoder.encode(value[start:start + 4096], final=False))
    total += len(encoder.encode("", final=True))
    return total


def b_args(max_count, max_arg_bytes, max_total_bytes):
    if not 0 <= max_count <= 4096 or not 0 <= max_arg_bytes <= (1 << 20) or not 0 <= max_total_bytes <= (1 << 24):
        _panic("args() bounds outside supported limits", "CWE-789")
    values = sys.argv[1:]
    if len(values) > max_count: _panic("command-line argument count exceeds explicit bound", "CWE-789")
    total = 0
    for value in values:
        size = _filesystem_bytes_len(value)
        if size > max_arg_bytes or size > max_total_bytes - total:
            _panic("command-line argument bytes exceed explicit bound", "CWE-789")
        total += size
    return list(values)
def b_exit(c): sys.stdout.flush(); sys.exit(c)
def b_join(l, sep): return sep.join(l)
def b_assert(c):
    if not c: _panic("assertion failed", "test")
_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
def b_url(t):
    if not 0 < len(t) <= 2048 or any(ord(c) <= 32 or ord(c) >= 127 or c in "\"'<>\\`" for c in t): return None
    m = re.match(r"[^:/?#]*:", t)
    if m and m.group(0)[:-1].lower() not in ("http", "https", "mailto"): return None
    return t
def b_validate_ident(t): return t if 0 < len(t) <= 255 and _ID.match(t) else None
def b_validate_int(t):
    # canonical decimal only: no leading zeros, no "-0" (CWE-1389)
    if not re.fullmatch(r"0|-?[1-9][0-9]*", t): return None
    v = int(t)
    return v if I64MIN <= v <= I64MAX else None
def b_escape_c(t):
    o = []
    for ch in t:
        c = ord(ch)
        if ch == "\\": o.append("\\\\")
        elif ch == '"': o.append('\\"')
        elif ch == "?": o.append("\\?")
        elif 32 <= c < 127: o.append(ch)
        else: o.append("\\%03o" % c)
    return "".join(o)
def b_escape_html(t):
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&#39;")
    return "".join("\xef\xbf\xbd" if (ord(ch) < 32 and ch not in "\t\n\f\r") or ord(ch) == 127 else ch for ch in t)
def _utf8_seq(b, i):
    c = b[i]
    if 0xC2 <= c <= 0xDF: n, lo, hi = 2, 0x80, 0xBF
    elif 0xE0 <= c <= 0xEF: n, lo, hi = 3, (0xA0 if c == 0xE0 else 0x80), (0x9F if c == 0xED else 0xBF)
    elif 0xF0 <= c <= 0xF4: n, lo, hi = 4, (0x90 if c == 0xF0 else 0x80), (0x8F if c == 0xF4 else 0xBF)
    else: return 0, 0
    if len(b) - i < n or not lo <= b[i + 1] <= hi or any(not 0x80 <= b[i + k] <= 0xBF for k in range(2, n)): return 0, 0
    return n, ord(bytes(b[i:i + n]).decode("utf-8"))
def _log_hostile(cp):
    return 0x80 <= cp <= 0x9F or cp in (0x061C, 0x200E, 0x200F, 0xFEFF) or 0x2028 <= cp <= 0x202E or 0x2066 <= cp <= 0x2069
def b_escape_log(t):
    if isinstance(t, _Log):
        return t   # already encoded: encoding is applied once
    b, out, i = t.encode("latin-1"), [], 0
    while i < len(b):
        c = b[i]
        if c == 0x5C:
            # every backslash is doubled, so no escape can form across a join (cap_escape_log)
            out.append("\\\\"); i += 1; continue
        if 32 <= c < 127:
            out.append(chr(c)); i += 1; continue
        n, cp = _utf8_seq(b, i) if c >= 0x80 else (0, 0)
        if n and not _log_hostile(cp):
            out.append(bytes(b[i:i + n]).decode("latin-1")); i += n; continue
        n = n or 1
        out.extend("\\x%02x" % b[i + k] for k in range(n)); i += n
    return _Log("".join(out))
def b_escape_json(t):
    b, out, i = t.encode("latin-1"), [], 0
    simple = {0x22: '\\"', 0x5C: "\\\\", 0x0A: "\\n", 0x09: "\\t", 0x0D: "\\r"}
    while i < len(b):
        c = b[i]
        if c in simple:
            out.append(simple[c]); i += 1; continue
        if c < 32 or c == 127 or c in (0x3C, 0x3E, 0x26):
            out.append("\\u%04x" % c); i += 1; continue
        if c < 128:
            out.append(chr(c)); i += 1; continue
        n, cp = _utf8_seq(b, i)
        if not n:
            out.append("\\ufffd"); i += 1; continue
        out.append("\\u%04x" % cp if cp in (0x2028, 0x2029) else bytes(b[i:i + n]).decode("latin-1")); i += n
    return "".join(out)
def b_taint_char(c):
    if c < 0 or c > 255: _panic("taint_char() byte outside 0..255", "CWE-704")
    return chr(c)
def b_trust(t, why): return t
class _Html(str):
    """A typed Html<C> value: joining two keeps the type, so a child hole can tell it from text."""
    def __add__(self, o):
        return _Html(str.__add__(self, o)) if isinstance(o, _Html) else str.__add__(self, o)
def b_html_lit(*xs):
    out = [xs[0]]
    for k in range(1, len(xs), 3):
        kind, v = xs[k], xs[k + 1]
        if kind == 1 and isinstance(v, _Html): out.append(str(v))
        elif isinstance(v, (bool, int)): out.append(b_to_text(v))
        else: out.append(b_escape_html(v))
        out.append(xs[k + 2])
    return _Html("".join(out))
def b_to_text(x):
    if isinstance(x, bool): return "true" if x else "false"
    return str(x) if isinstance(x, int) else x
def _csv_formula_prefix(t):
    i = 0
    while i < len(t) and t[i] == " ":
        i += 1
    if i >= len(t):
        return False
    c = ord(t[i])
    if c in (ord("="), ord("+"), ord("-"), ord("@"), 9, 10, 11, 12, 13):
        return True
    return len(t) - i >= 3 and ord(t[i]) == 0xEF and ord(t[i + 1]) == 0xBC and ord(t[i + 2]) in (0x9D, 0x8B, 0x8D, 0xA0)
def b_escape_csv(t):
    return '"' + ("'" if _csv_formula_prefix(t) else "") + t.replace('"', '""') + '"'
# Path names (SINK-TYPES-PATHS-V0.1, decision D4): cap_name_ok in runtime/capstan_rt.h, step for
# step. The tables are generated (tools/unicode/gen_names.py) and are the same text in the C
# runtime, the native runtime and the compiler.
# BEGIN GENERATED unicode-names (tools/unicode/gen_names.py, UCD 15.1.0; do not edit)
_UCD_VERSION = "15.1.0"
_UCD_ALLOWED = "AAAgAAB+AAChAACkAACmAACsAACuAACzAAC1AAN3AAN6AAN/AAOEAAOKAAOMAAOMAAOOAAOhAAOjAAUvAAUxAAVWAAVZAAWIAAWKAAWKAAWNAAWPAAWRAAXHAAXQAAXqAAXvAAX0AAYGAAYbAAYdAAbcAAbeAAcNAAcQAAdKAAdNAAexAAfAAAf6AAf9AAgtAAgwAAg+AAhAAAhbAAheAAheAAhgAAhqAAhwAAiOAAiYAAjhAAjjAAmDAAmFAAmMAAmPAAmQAAmTAAmoAAmqAAmwAAmyAAmyAAm2AAm5AAm8AAnEAAnHAAnIAAnLAAnOAAnXAAnXAAncAAndAAnfAAnjAAnmAAn+AAoBAAoDAAoFAAoKAAoPAAoQAAoTAAooAAoqAAowAAoyAAozAAo1AAo2AAo4AAo5AAo8AAo8AAo+AApCAApHAApIAApLAApNAApRAApRAApZAApcAApeAApeAApmAAp2AAqBAAqDAAqFAAqNAAqPAAqRAAqTAAqoAAqqAAqwAAqyAAqzAAq1AAq5AAq8AArFAArHAArJAArLAArNAArQAArQAArgAArjAArmAArxAAr5AAr/AAsBAAsDAAsFAAsMAAsPAAsQAAsTAAsoAAsqAAswAAsyAAszAAs1AAs5AAs8AAtEAAtHAAtIAAtLAAtNAAtVAAtXAAtcAAtdAAtfAAtjAAtmAAt3AAuCAAuDAAuFAAuKAAuOAAuQAAuSAAuVAAuZAAuaAAucAAucAAueAAufAAujAAukAAuoAAuqAAuuAAu5AAu+AAvCAAvGAAvIAAvKAAvNAAvQAAvQAAvXAAvXAAvmAAv6AAwAAAwMAAwOAAwQAAwSAAwoAAwqAAw5AAw8AAxEAAxGAAxIAAxKAAxNAAxVAAxWAAxYAAxaAAxdAAxdAAxgAAxjAAxmAAxvAAx3AAyMAAyOAAyQAAySAAyoAAyqAAyzAAy1AAy5AAy8AAzEAAzGAAzIAAzKAAzNAAzVAAzWAAzdAAzeAAzgAAzjAAzmAAzvAAzxAAzzAA0AAA0MAA0OAA0QAA0SAA1EAA1GAA1IAA1KAA1PAA1UAA1jAA1mAA1/AA2BAA2DAA2FAA2WAA2aAA2xAA2zAA27AA29AA29AA3AAA3GAA3KAA3KAA3PAA3UAA3WAA3WAA3YAA3fAA3mAA3vAA3yAA30AA4BAA46AA4/AA5bAA6BAA6CAA6EAA6EAA6GAA6KAA6MAA6jAA6lAA6lAA6nAA69AA7AAA7EAA7GAA7GAA7IAA7OAA7QAA7ZAA7cAA7fAA8AAA9HAA9JAA9sAA9xAA+XAA+ZAA+8AA++AA/MAA/OAA/aABAAABDFABDHABDHABDNABDNABDQABJIABJKABJNABJQABJWABJYABJYABJaABJdABJgABKIABKKABKNABKQABKwABKyABK1ABK4ABK+ABLAABLAABLCABLFABLIABLWABLYABMQABMSABMVABMYABNaABNdABN8ABOAABOZABOgABP1ABP4ABP9ABQAABZ/ABaBABacABagABb4ABcAABcVABcfABc2ABdAABdTABdgABdsABduABdwABdyABdzABeAABfdABfgABfpABfwABf5ABgAABgNABgPABgZABggABh4ABiAABiqABiwABj1ABkAABkeABkgABkrABkwABk7ABlAABlAABlEABltABlwABl0ABmAABmrABmwABnJABnQABnaABneABobABoeABpeABpgABp8ABp/ABqJABqQABqZABqgABqtABqwABrOABsAABtMABtQABt+ABuAABvzABv8ABw3ABw7ABxJABxNAByIAByQABy6ABy9ABzHABzQABz6AB0AAB8VAB8YAB8dAB8gAB9FAB9IAB9NAB9QAB9XAB9ZAB9ZAB9bAB9bAB9dAB9dAB9fAB99AB+AAB+0AB+2AB/EAB/GAB/TAB/WAB/bAB/dAB/vAB/yAB/0AB/2AB/+ACAQACAnACAwACBDACBFACBeACBwACBxACB0ACCOACCQACCcACCgACCoACCqACDAACDQACDwACEAACGLACGQACIUACIXACI1ACI3ACQmACRAACRKACRgACtzACt2ACuVACuXACzzACz5AC0lAC0nAC0nAC0tAC0tAC0wAC1nAC1vAC1wAC1/AC2WAC2gAC2mAC2oAC2uAC2wAC22AC24AC2+AC3AAC3GAC3IAC3OAC3QAC3WAC3YAC3eAC3gAC5dAC6AAC6ZAC6bAC7zAC8AAC/VAC/wAC//ADABADA/ADBBADCWADCZADD/ADEFADEvADExADGOADGQADHjADHvADIeADIgAKSMAKSQAKTGAKTQAKYrAKZAAKb3AKcAAKfKAKfQAKfRAKfTAKfTAKfVAKfZAKfyAKgsAKgwAKg5AKhAAKh3AKiAAKjFAKjOAKjZAKjgAKlTAKlfAKl8AKmAAKnNAKnPAKnZAKneAKn+AKoAAKo2AKpAAKpNAKpQAKpZAKpcAKrCAKrbAKr2AKsBAKsGAKsJAKsOAKsRAKsWAKsgAKsmAKsoAKsuAKswAKtrAKtwAKvtAKvwAKv5AKwAANejANewANfGANfLANf7APkAAPptAPpwAPrZAPsAAPsGAPsTAPsXAPsdAPs2APs4APs8APs+APs+APtAAPtBAPtDAPtEAPtGAPvCAPvTAP2PAP2SAP3HAP3PAP3PAP3wAP4ZAP4gAP5SAP5UAP5mAP5oAP5rAP5wAP50AP52AP78AP8BAP8NAP8QAP8ZAP8bAP87AP89AP++AP/CAP/HAP/KAP/PAP/SAP/XAP/aAP/cAP/gAP/mAP/oAP/uAP/8AP/9AQAAAQALAQANAQAmAQAoAQA6AQA8AQA9AQA/AQBNAQBQAQBdAQCAAQD6AQEAAQECAQEHAQEzAQE3AQGOAQGQAQGcAQGgAQGgAQHQAQH9AQKAAQKcAQKgAQLQAQLgAQL7AQMAAQMjAQMtAQNKAQNQAQN6AQOAAQOdAQOfAQPDAQPIAQPVAQQAAQSdAQSgAQSpAQSwAQTTAQTYAQT7AQUAAQUnAQUwAQVjAQVvAQV6AQV8AQWKAQWMAQWSAQWUAQWVAQWXAQWhAQWjAQWxAQWzAQW5AQW7AQW8AQYAAQc2AQdAAQdVAQdgAQdnAQeAAQeFAQeHAQewAQeyAQe6AQgAAQgFAQgIAQgIAQgKAQg1AQg3AQg4AQg8AQg8AQg/AQhVAQhXAQieAQinAQivAQjgAQjyAQj0AQj1AQj7AQkbAQkfAQk5AQk/AQk/AQmAAQm3AQm8AQnPAQnSAQoDAQoFAQoGAQoMAQoTAQoVAQoXAQoZAQo1AQo4AQo6AQo/AQpIAQpQAQpYAQpgAQqfAQrAAQrmAQrrAQr2AQsAAQs1AQs5AQtVAQtYAQtyAQt4AQuRAQuZAQucAQupAQuvAQwAAQxIAQyAAQyyAQzAAQzyAQz6AQ0nAQ0wAQ05AQ5gAQ5+AQ6AAQ6pAQ6rAQ6tAQ6wAQ6xAQ79AQ8nAQ8wAQ9ZAQ9wAQ+JAQ+wAQ/LAQ/gAQ/2ARAAARBNARBSARB1ARB/ARC8ARC+ARDCARDQARDoARDwARD5AREAARE0ARE2ARFHARFQARF2ARGAARHfARHhARH0ARIAARIRARITARJBARKAARKGARKIARKIARKKARKNARKPARKdARKfARKpARKwARLqARLwARL5ARMAARMDARMFARMMARMPARMQARMTARMoARMqARMwARMyARMzARM1ARM5ARM7ARNEARNHARNIARNLARNNARNQARNQARNXARNXARNdARNjARNmARNsARNwARN0ARQAARRbARRdARRhARSAARTHARTQARTZARWAARW1ARW4ARXdARYAARZEARZQARZZARZgARZsARaAARa5ARbAARbJARcAARcaARcdARcrARcwARdGARgAARg7ARigARjyARj/ARkGARkJARkJARkMARkTARkVARkWARkYARk1ARk3ARk4ARk7ARlGARlQARlZARmgARmnARmqARnXARnaARnkARoAARpHARpQARqiARqwARr4ARsAARsJARwAARwIARwKARw2ARw4ARxFARxQARxsARxwARyPARySARynARypARy2AR0AAR0GAR0IAR0JAR0LAR02AR06AR06AR08AR09AR0/AR1HAR1QAR1ZAR1gAR1lAR1nAR1oAR1qAR2OAR2QAR2RAR2TAR2YAR2gAR2pAR7gAR74AR8AAR8QAR8SAR86AR8+AR9ZAR+wAR+wAR/AAR/xAR//ASOZASQAASRuASRwASR0ASSAASVDAS+QAS/yATAAATQvATRAATRVAUQAAUZGAWgAAWo4AWpAAWpeAWpgAWppAWpuAWq+AWrAAWrJAWrQAWrtAWrwAWr1AWsAAWtFAWtQAWtZAWtbAWthAWtjAWt3AWt9AWuPAW5AAW6aAW8AAW9KAW9PAW+HAW+PAW+fAW/gAW/kAW/wAW/xAXAAAYf3AYgAAYzVAY0AAY0IAa/wAa/zAa/1Aa/7Aa/9Aa/+AbAAAbEiAbEyAbEyAbFQAbFSAbFVAbFVAbFkAbFnAbFwAbL7AbwAAbxqAbxwAbx8AbyAAbyIAbyQAbyZAbycAbyfAc8AAc8tAc8wAc9GAc9QAc/DAdAAAdD1AdEAAdEmAdEpAdFyAdF7AdHqAdIAAdJFAdLAAdLTAdLgAdLzAdMAAdNWAdNgAdN4AdQAAdRUAdRWAdScAdSeAdSfAdSiAdSiAdSlAdSmAdSpAdSsAdSuAdS5AdS7AdS7AdS9AdTDAdTFAdUFAdUHAdUKAdUNAdUUAdUWAdUcAdUeAdU5AdU7AdU+AdVAAdVEAdVGAdVGAdVKAdVQAdVSAdalAdaoAdfLAdfOAdqLAdqbAdqfAdqhAdqvAd8AAd8eAd8lAd8qAeAAAeAGAeAIAeAYAeAbAeAhAeAjAeAkAeAmAeAqAeAwAeBtAeCPAeCPAeEAAeEsAeEwAeE9AeFAAeFJAeFOAeFPAeKQAeKuAeLAAeL5AeL/AeL/AeTQAeT5AefgAefmAefoAefrAeftAefuAefwAef+AegAAejEAejHAejWAekAAelLAelQAelZAeleAelfAexxAey0Ae0BAe09Ae4AAe4DAe4FAe4fAe4hAe4iAe4kAe4kAe4nAe4nAe4pAe4yAe40Ae43Ae45Ae45Ae47Ae47Ae5CAe5CAe5HAe5HAe5JAe5JAe5LAe5LAe5NAe5PAe5RAe5SAe5UAe5UAe5XAe5XAe5ZAe5ZAe5bAe5bAe5dAe5dAe5fAe5fAe5hAe5iAe5kAe5kAe5nAe5qAe5sAe5yAe50Ae53Ae55Ae58Ae5+Ae5+Ae6AAe6JAe6LAe6bAe6hAe6jAe6lAe6pAe6rAe67Ae7wAe7xAfAAAfArAfAwAfCTAfCgAfCuAfCxAfC/AfDBAfDPAfDRAfD1AfEAAfGtAfHmAfICAfIQAfI7AfJAAfJIAfJQAfJRAfJgAfJlAfMAAfbXAfbcAfbsAfbwAfb8AfcAAfd2Afd7AffZAffgAffrAffwAffwAfgAAfgLAfgQAfhHAfhQAfhZAfhgAfiHAfiQAfitAfiwAfixAfkAAfpTAfpgAfptAfpwAfp8AfqAAfqIAfqQAfq9Afq/AfrFAfrOAfrbAfrgAfroAfrwAfr4AfsAAfuSAfuUAfvKAfvwAfv5AgAAAqbfAqcAArc5ArdAArgdArggAs6hAs6wAuvgAuvwAu5dAvgAAvodAwAAAxNKAxNQAyOvDgEADgHv"
_UCD_CCC = "AAMAAAMUDmAAMVAAMVDoAAMWAAMZDcAAMaAAMaDoAAMbAAMbDYAAMcAAMgDcAAMhAAMiDKAAMjAAMmDcAAMnAAMoDKAAMpAAMzDcAAM0AAM4ABAAM5AAM8DcAAM9AANEDmAANFAANFDwAANGAANGDmAANHAANJDcAANKAANMDmAANNAANODcAANQAANSDmAANTAANWDcAANXAANXDmAANYAANYDoAANZAANaDcAANbAANbDmAANcAANcDpAANdAANeDqAANfAANfDpAANgAANhDqAANiAANiDpAANjAANvDmAASDAASHDmAAWRAAWRDcAAWSAAWVDmAAWWAAWWDcAAWXAAWZDmAAWaAAWaDeAAWbAAWbDcAAWcAAWhDmAAWiAAWnDcAAWoAAWpDmAAWqAAWqDcAAWrAAWsDmAAWtAAWtDeAAWuAAWuDkAAWvAAWvDmAAWwAAWwAKAAWxAAWxALAAWyAAWyAMAAWzAAWzANAAW0AAW0AOAAW1AAW1APAAW2AAW2AQAAW3AAW3ARAAW4AAW4ASAAW5AAW6ATAAW7AAW7AUAAW8AAW8AVAAW9AAW9AWAAW/AAW/AXAAXBAAXBAYAAXCAAXCAZAAXEAAXEDmAAXFAAXFDcAAXHAAXHASAAYQAAYXDmAAYYAAYYAeAAYZAAYZAfAAYaAAYaAgAAZLAAZLAbAAZMAAZMAcAAZNAAZNAdAAZOAAZOAeAAZPAAZPAfAAZQAAZQAgAAZRAAZRAhAAZSAAZSAiAAZTAAZUDmAAZVAAZWDcAAZXAAZbDmAAZcAAZcDcAAZdAAZeDmAAZfAAZfDcAAZwAAZwAjAAbWAAbcDmAAbfAAbiDmAAbjAAbjDcAAbkAAbkDmAAbnAAboDmAAbqAAbqDcAAbrAAbsDmAAbtAAbtDcAAcRAAcRAkAAcwAAcwDmAAcxAAcxDcAAcyAAczDmAAc0AAc0DcAAc1AAc2DmAAc3AAc5DcAAc6AAc6DmAAc7AAc8DcAAc9AAc9DmAAc+AAc+DcAAc/AAdBDmAAdCAAdCDcAAdDAAdDDmAAdEAAdEDcAAdFAAdFDmAAdGAAdGDcAAdHAAdHDmAAdIAAdIDcAAdJAAdKDmAAfrAAfxDmAAfyAAfyDcAAfzAAfzDmAAf9AAf9DcAAgWAAgZDmAAgbAAgjDmAAglAAgnDmAAgpAAgtDmAAhZAAhbDcAAiYAAiYDmAAiZAAibDcAAicAAifDmAAjKAAjODmAAjPAAjTDcAAjUAAjhDmAAjjAAjjDcAAjkAAjlDmAAjmAAjmDcAAjnAAjoDmAAjpAAjpDcAAjqAAjsDmAAjtAAjvDcAAjwAAjwAbAAjxAAjxAcAAjyAAjyAdAAjzAAj1DmAAj2AAj2DcAAj3AAj4DmAAj5AAj6DcAAj7AAj/DmAAk8AAk8AHAAlNAAlNAJAAlRAAlRDmAAlSAAlSDcAAlTAAlUDmAAm8AAm8AHAAnNAAnNAJAAn+AAn+DmAAo8AAo8AHAApNAApNAJAAq8AAq8AHAArNAArNAJAAs8AAs8AHAAtNAAtNAJAAvNAAvNAJAAw8AAw8AHAAxNAAxNAJAAxVAAxVBUAAxWAAxWBbAAy8AAy8AHAAzNAAzNAJAA07AA08AJAA1NAA1NAJAA3KAA3KAJAA44AA45BnAA46AA46AJAA5IAA5LBrAA64AA65B2AA66AA66AJAA7IAA7LB6AA8YAA8ZDcAA81AA81DcAA83AA83DcAA85AA85DYAA9xAA9xCBAA9yAA9yCCAA90AA90CEAA96AA99CCAA+AAA+ACCAA+CAA+DDmAA+EAA+EAJAA+GAA+HDmAA/GAA/GDcABA3ABA3AHABA5ABA6AJABCNABCNDcABNdABNfDmABcUABcVAJABc0ABc0AJABfSABfSAJABfdABfdDmABipABipDkABk5ABk5DeABk6ABk6DmABk7ABk7DcABoXABoXDmABoYABoYDcABpgABpgAJABp1ABp8DmABp/ABp/DcABqwABq0DmABq1ABq6DcABq7ABq8DmABq9ABq9DcABq/ABrADcABrBABrCDmABrDABrEDcABrFABrJDmABrKABrKDcABrLABrODmABs0ABs0AHABtEABtEAJABtrABtrDmABtsABtsDcABttABtzDmABuqABurAJABvmABvmAHABvyABvzAJABw3ABw3AHABzQABzSDmABzUABzUABABzVABzZDcABzaABzbDmABzcABzfDcABzgABzgDmABziABzoABABztABztDcABz0ABz0DmABz4ABz5DmAB3AAB3BDmAB3CAB3CDcAB3DAB3JDmAB3KAB3KDcAB3LAB3MDmAB3NAB3NDqAB3OAB3ODWAB3PAB3PDcAB3QAB3QDKAB3RAB31DmAB32AB32DoAB33AB34DkAB35AB35DcAB36AB36DaAB37AB37DmAB38AB38DpAB39AB39DcAB3+AB3+DmAB3/AB3/DcACDQACDRDmACDSACDTABACDUACDXDmACDYACDaABACDbACDcDmACDhACDhDmACDlACDmABACDnACDnDmACDoACDoDcACDpACDpDmACDqACDrABACDsACDvDcACDwACDwDmACzvACzxDmAC1/AC1/AJAC3gAC3/DmADAqADAqDaADArADArDkADAsADAsDoADAtADAtDeADAuADAvDgADCZADCaAIAKZvAKZvDmAKZ0AKZ9DmAKaeAKafDmAKbwAKbxDmAKgGAKgGAJAKgsAKgsAJAKjEAKjEAJAKjgAKjxDmAKkrAKktDcAKlTAKlTAJAKmzAKmzAHAKnAAKnAAJAKqwAKqwDmAKqyAKqzDmAKq0AKq0DcAKq3AKq4DmAKq+AKq/DmAKrBAKrBDmAKr2AKr2AJAKvtAKvtAJAPseAPseAaAP4gAP4mDmAP4nAP4tDcAP4uAP4vDmAQH9AQH9DcAQLgAQLgDcAQN2AQN6DmAQoNAQoNDcAQoPAQoPDmAQo4AQo4DmAQo5AQo5ABAQo6AQo6DcAQo/AQo/AJAQrlAQrlDmAQrmAQrmDcAQ0kAQ0nDmAQ6rAQ6sDmAQ79AQ7/DcAQ9GAQ9HDcAQ9IAQ9KDmAQ9LAQ9LDcAQ9MAQ9MDmAQ9NAQ9QDcAQ+CAQ+CDmAQ+DAQ+DDcAQ+EAQ+EDmAQ+FAQ+FDcARBGARBGAJARBwARBwAJARB/ARB/AJARC5ARC5AJARC6ARC6AHAREAARECDmAREzARE0AJARFzARFzAHARHAARHAAJARHKARHKAHARI1ARI1AJARI2ARI2AHARLpARLpAHARLqARLqAJARM7ARM8AHARNNARNNAJARNmARNsDmARNwARN0DmARRCARRCAJARRGARRGAHARReARReDmARTCARTCAJARTDARTDAHARW/ARW/AJARXAARXAAHARY/ARY/AJARa2ARa2AJARa3ARa3AHARcrARcrAJARg5ARg5AJARg6ARg6AHARk9ARk+AJARlDARlDAHARngARngAJARo0ARo0AJARpHARpHAJARqZARqZAJARw/ARw/AJAR1CAR1CAHAR1EAR1FAJAR2XAR2XAJAR9BAR9CAJAWrwAWr0ABAWswAWs2DmAW/wAW/xAGAbyeAbyeABAdFlAdFmDYAdFnAdFpABAdFtAdFtDiAdFuAdFyDYAdF7AdGCDcAdGFAdGJDmAdGKAdGLDcAdGqAdGtDmAdJCAdJEDmAeAAAeAGDmAeAIAeAYDmAeAbAeAhDmAeAjAeAkDmAeAmAeAqDmAeCPAeCPDmAeEwAeE2DmAeKuAeKuDmAeLsAeLvDmAeTsAeTtDoAeTuAeTuDcAeTvAeTvDmAejQAejWDcAelEAelJDmAelKAelKAH"
_UCD_DECOMP = "AADAAABBAAMAAADBAABBAAMBAADCAABBAAMCAADDAABBAAMDAADEAABBAAMIAADFAABBAAMKAADHAABDAAMnAADIAABFAAMAAADJAABFAAMBAADKAABFAAMCAADLAABFAAMIAADMAABJAAMAAADNAABJAAMBAADOAABJAAMCAADPAABJAAMIAADRAABOAAMDAADSAABPAAMAAADTAABPAAMBAADUAABPAAMCAADVAABPAAMDAADWAABPAAMIAADZAABVAAMAAADaAABVAAMBAADbAABVAAMCAADcAABVAAMIAADdAABZAAMBAADgAABhAAMAAADhAABhAAMBAADiAABhAAMCAADjAABhAAMDAADkAABhAAMIAADlAABhAAMKAADnAABjAAMnAADoAABlAAMAAADpAABlAAMBAADqAABlAAMCAADrAABlAAMIAADsAABpAAMAAADtAABpAAMBAADuAABpAAMCAADvAABpAAMIAADxAABuAAMDAADyAABvAAMAAADzAABvAAMBAAD0AABvAAMCAAD1AABvAAMDAAD2AABvAAMIAAD5AAB1AAMAAAD6AAB1AAMBAAD7AAB1AAMCAAD8AAB1AAMIAAD9AAB5AAMBAAD/AAB5AAMIAAEAAABBAAMEAAEBAABhAAMEAAECAABBAAMGAAEDAABhAAMGAAEEAABBAAMoAAEFAABhAAMoAAEGAABDAAMBAAEHAABjAAMBAAEIAABDAAMCAAEJAABjAAMCAAEKAABDAAMHAAELAABjAAMHAAEMAABDAAMMAAENAABjAAMMAAEOAABEAAMMAAEPAABkAAMMAAESAABFAAMEAAETAABlAAMEAAEUAABFAAMGAAEVAABlAAMGAAEWAABFAAMHAAEXAABlAAMHAAEYAABFAAMoAAEZAABlAAMoAAEaAABFAAMMAAEbAABlAAMMAAEcAABHAAMCAAEdAABnAAMCAAEeAABHAAMGAAEfAABnAAMGAAEgAABHAAMHAAEhAABnAAMHAAEiAABHAAMnAAEjAABnAAMnAAEkAABIAAMCAAElAABoAAMCAAEoAABJAAMDAAEpAABpAAMDAAEqAABJAAMEAAErAABpAAMEAAEsAABJAAMGAAEtAABpAAMGAAEuAABJAAMoAAEvAABpAAMoAAEwAABJAAMHAAE0AABKAAMCAAE1AABqAAMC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ACIEACIDAAM4ACIJACIIAAM4ACIMACILAAM4ACIkACIjAAM4ACImACIlAAM4ACJBACI8AAM4ACJEACJDAAM4ACJHACJFAAM4ACJJACJIAAM4ACJgAAA9AAM4ACJiACJhAAM4ACJtACJNAAM4ACJuAAA8AAM4ACJvAAA+AAM4ACJwACJkAAM4ACJxACJlAAM4ACJ0ACJyAAM4ACJ1ACJzAAM4ACJ4ACJ2AAM4ACJ5ACJ3AAM4ACKAACJ6AAM4ACKBACJ7AAM4ACKEACKCAAM4ACKFACKDAAM4ACKIACKGAAM4ACKJACKHAAM4ACKsACKiAAM4ACKtACKoAAM4ACKuACKpAAM4ACKvACKrAAM4ACLgACJ8AAM4ACLhACJ9AAM4ACLiACKRAAM4ACLjACKSAAM4ACLqACKyAAM4ACLrACKzAAM4ACLsACK0AAM4ACLtACK1AAM4ACMpADAIAAAAACMqADAJAAAAACrcACrdAAM4ADBMADBLADCZADBOADBNADCZADBQADBPADCZADBSADBRADCZADBUADBTADCZADBWADBVADCZADBYADBXADCZADBaADBZADCZADBcADBbADCZADBeADBdADCZADBgADBfADCZADBiADBhADCZADBlADBkADCZADBnADBmADCZADBpADBoADCZADBwADBvADCZADBxADBvADCaADBzADByADCZADB0ADByADCaADB2ADB1ADCZADB3ADB1ADCaADB5ADB4ADCZADB6ADB4ADCaADB8ADB7ADCZADB9ADB7ADCaADCUADBGADCZADCeADCdADCZADCsADCrADCZADCuADCtADCZADCwADCvADCZADCyADCxADCZADC0ADCzADCZADC2ADC1ADCZADC4ADC3ADCZADC6ADC5ADCZADC8ADC7ADCZADC+ADC9ADCZADDAADC/ADCZADDCADDBADCZADDFADDEADCZADDHADDGADCZADDJADDIADCZADDQADDPADCZADDRADDPADCaADDTADDSADCZADDUADDSADCaADDWADDVADCZADDXADDVADCaADDZADDYADCZADDaADDYADCaADDcADDbADCZADDdADDbADCaADD0ADCmADCZADD3ADDvADCZADD4ADDwADCZADD5ADDxADCZADD6ADDyADCZADD+ADD9ADCZAPkAAIxIAAAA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"
_UCD_COMP = "AAA8AAM4ACJuAAA9AAM4ACJgAAA+AAM4ACJvAABBAAMAAADAAABBAAMBAADBAABBAAMCAADCAABBAAMDAADDAABBAAMEAAEAAABBAAMGAAECAABBAAMHAAImAABBAAMIAADEAABBAAMJAB6iAABBAAMKAADFAABBAAMMAAHNAABBAAMPAAIAAABBAAMRAAICAABBAAMjAB6gAABBAAMlAB4AAABBAAMoAAEEAABCAAMHAB4CAABCAAMjAB4EAABCAAMxAB4GAABDAAMBAAEGAABDAAMCAAEIAABDAAMHAAEKAABDAAMMAAEMAABDAAMnAADHAABEAAMHAB4KAABEAAMMAAEOAABEAAMjAB4MAABEAAMnAB4QAABEAAMtAB4SAABEAAMxAB4OAABFAAMAAADIAABFAAMBAADJAABFAAMCAADKAABFAAMDAB68AABFAAMEAAESAABFAAMGAAEUAABFAAMHAAEWAABFAAMIAADLAABFAAMJAB66AABFAAMMAAEaAABFAAMPAAIEAABFAAMRAAIGAABFAAMjAB64AABFAAMnAAIoAABFAAMoAAEYAABFAAMtAB4YAABFAAMwAB4aAABGAAMHAB4eAABHAAMBAAH0AABHAAMCAAEcAABHAAMEAB4gAABHAAMGAAEeAABHAAMHAAEgAABHAAMMAAHmAABHAAMnAAEiAABIAAMCAAEkAABIAAMHAB4iAABIAAMIAB4mAABIAAMMAAIeAABIAAMjAB4kAABIAAMnAB4oAABIAAMuAB4qAABJAAMAAADMAABJAAMBAADNAABJAAMCAADOAABJAAMDAAEoAABJAAMEAAEqAABJAAMGAAEsAABJAAMHAAEwAABJAAMIAADPAABJAAMJAB7IAABJAAMMAAHPAABJAAMPAAIIAABJAAMRAAIKAABJAAMjAB7KAABJAAMoAAEuAABJAAMwAB4sAABKAAMCAAE0AABLAAMBAB4wAABLAAMMAAHoAABLAAMjAB4yAABLAAMnAAE2AABLAAMxAB40AABMAAMBAAE5AABMAAMMAAE9AABMAAMjAB42AABMAAMnAAE7AABMAAMtAB48AABMAAMxAB46AABNAAMBAB4+AABNAAMHAB5AAABNAAMjAB5CAABOAAMAAAH4AABOAAMBAAFDAABOAAMDAADRAABOAAMHAB5EAABOAAMMAAFHAABOAAMjAB5GAABOAAMnAAFFAABOAAMtAB5KAABOAAMxAB5IAABPAAMAAADSAABPAAMBAADTAABPAAMCAADUAABPAAMDAADVAABPAAMEAAFMAABPAAMGAAFOAABPAAMHAAIuAABPAAMIAADWAABPAAMJAB7OAABPAAMLAAFQAABPAAMMAAHRAABPAAMPAAIMAABPAAMRAAIOAABPAAMbAAGgAABPAAMjAB7MAABPAAMoAAHqAABQAAMBAB5UAABQAAMHAB5WAABSAAMBAAFUAABSAAMHAB5YAABSAAMMAAFYAABSAAMPAAIQAABSAAMRAAISAABSAAMjAB5aAABSAAMnAAFWAABSAAMxAB5eAABTAAMBAAFaAABTAAMCAAFcAABTAAMHAB5gAABTAAMMAAFgAABTAAMjAB5iAABTAAMmAAIYAABTAAMnAAFeAABUAAMHAB5qAABUAAMMAAFkAABUAAMjAB5sAABUAAMmAAIaAABUAAMnAAFiAABUAAMtAB5wAABUAAMxAB5uAABVAAMAAADZAABVAAMBAADaAABVAAMCAADbAABVAAMDAAFoAABVAAMEAAFqAABVAAMGAAFsAABVAAMIAADcAABVAAMJAB7mAABVAAMKAAFuAABVAAMLAAFwAABVAAMMAAHTAABVAAMPAAIUAABVAAMRAAIWAABVAAMbAAGvAABVAAMjAB7kAABVAAMkAB5yAABVAAMoAAFyAABVAAMtAB52AABVAAMwAB50AABWAAMDAB58AABWAAMjAB5+AABXAAMAAB6AAABXAAMBAB6CAABXAAMCAAF0AABXAAMHAB6GAABXAAMIAB6EAABXAAMjAB6IAABYAAMHAB6KAABYAAMIAB6MAABZAAMAAB7yAABZAAMBAADdAABZAAMCAAF2AABZAAMDAB74AABZAAMEAAIyAABZAAMHAB6OAABZAAMIAAF4AABZAAMJAB72AABZAAMjAB70AABaAAMBAAF5AABaAAMCAB6QAABaAAMHAAF7AABaAAMMAAF9AABaAAMjAB6SAABaAAMxAB6UAABhAAMAAADgAABhAAMBAADhAABhAAMCAADiAABhAAMDAADjAABhAAMEAAEBAABhAAMGAAEDAABhAAMHAAInAABhAAMIAADkAABhAAMJAB6jAABhAAMKAADlAABhAAMMAAHOAABhAAMPAAIBAABhAAMRAAIDAABhAAMjAB6hAABhAAMlAB4BAABhAAMoAAEFAABiAAMHAB4DAABiAAMjAB4FAABiAAMxAB4HAABjAAMBAAEHAABjAAMCAAEJAABjAAMHAAELAABjAAMMAAENAABjAAMnAADnAABkAAMHAB4LAABkAAMMAAEPAABkAAMjAB4NAABkAAMnAB4RAABkAAMtAB4TAABkAAMxAB4PAABlAAMAAADoAABlAAMBAADpAABlAAMCAADqAABlAAMDAB69AABlAAMEAAETAABlAAMGAAEVAABlAAMHAAEXAABlAAMIAADrAABlAAMJAB67AABlAAMMAAEbAABlAAMPAAIFAABlAAMRAAIHAABlAAMjAB65AABlAAMnAAIpAABlAAMoAAEZAABlAAMtAB4ZAABlAAMwAB4bAABmAAMHAB4fAABnAAMBAAH1AABnAAMCAAEdAABnAAMEAB4hAABnAAMGAAEfAABnAAMHAAEhAABnAAMMAAHnAABnAAMnAAEjAABoAAMCAAElAABoAAMHAB4jAABoAAMIAB4nAABoAAMMAAIfAABoAAMjAB4lAABoAAMnAB4pAABoAAMuAB4rAABoAAMxAB6WAABpAAMAAADsAABpAAMBAADtAABpAAMCAADuAABpAAMDAAEpAABpAAMEAAErAABpAAMGAAEtAABpAAMIAADvAABpAAMJAB7JAABpAAMMAAHQAABpAAMPAAIJAABpAAMRAAILAABpAAMjAB7LAABpAAMoAAEvAABpAAMwAB4tAABqAAMCAAE1AABqAAMMAAHwAABrAAMBAB4xAABrAAMMAAHpAABrAAMjAB4zAABrAAMnAAE3AABrAAMxAB41AABsAAMBAAE6AABsAAMMAAE+AABsAAMjAB43AABsAAMnAAE8AABsAAMtAB49AABsAAMxAB47AABtAAMBAB4/AABtAAMHAB5BAABtAAMjAB5DAABuAAMAAAH5AABuAAMBAAFEAABuAAMDAADxAABuAAMHAB5FAABuAAMMAAFIAABuAAMjAB5HAABuAAMnAAFGAABuAAMtAB5LAABuAAMxAB5JAABvAAMAAADyAABvAAMBAADzAABvAAMCAAD0AABvAAMDAAD1AABvAAMEAAFNAABvAAMGAAFPAABvAAMHAAIvAABvAAMIAAD2AABvAAMJAB7PAABvAAMLAAFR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AB9lAANFAB+lAB9mAANFAB+mAB9nAANFAB+nAB9oAAMAAB9qAB9oAAMBAB9sAB9oAANCAB9uAB9oAANFAB+oAB9pAAMAAB9rAB9pAAMBAB9tAB9pAANCAB9vAB9pAANFAB+pAB9qAANFAB+qAB9rAANFAB+rAB9sAANFAB+sAB9tAANFAB+tAB9uAANFAB+uAB9vAANFAB+vAB9wAANFAB+yAB90AANFAB/CAB98AANFAB/yAB+2AANFAB+3AB+/AAMAAB/NAB+/AAMBAB/OAB+/AANCAB/PAB/GAANFAB/HAB/2AANFAB/3AB/+AAMAAB/dAB/+AAMBAB/eAB/+AANCAB/fACGQAAM4ACGaACGSAAM4ACGbACGUAAM4ACGuACHQAAM4ACHNACHSAAM4ACHPACHUAAM4ACHOACIDAAM4ACIEACIIAAM4ACIJACILAAM4ACIMACIjAAM4ACIkACIlAAM4ACImACI8AAM4ACJBACJDAAM4ACJEACJFAAM4ACJHACJIAAM4ACJJACJNAAM4ACJtACJhAAM4ACJiACJkAAM4ACJwACJlAAM4ACJxACJyAAM4ACJ0ACJzAAM4ACJ1ACJ2AAM4ACJ4ACJ3AAM4ACJ5ACJ6AAM4ACKAACJ7AAM4ACKBACJ8AAM4ACLgACJ9AAM4ACLhACKCAAM4ACKEACKDAAM4ACKFACKGAAM4ACKIACKHAAM4ACKJACKRAAM4ACLiACKSAAM4ACLjACKiAAM4ACKsACKoAAM4ACKtACKpAAM4ACKuACKrAAM4ACKvACKyAAM4ACLqACKzAAM4ACLrACK0AAM4ACLsACK1AAM4ACLtADBGADCZADCUADBLADCZADBMADBNADCZADBOADBPADCZADBQADBRADCZADBSADBTADCZADBUADBVADCZADBWADBXADCZADBYADBZADCZADBaADBbADCZADBcADBdADCZADBeADBfADCZADBgADBhADCZADBiADBkADCZADBlADBmADCZADBnADBoADCZADBpADBvADCZADBwADBvADCaADBxADByADCZADBzADByADCaADB0ADB1ADCZADB2ADB1ADCaADB3ADB4ADCZADB5ADB4ADCaADB6ADB7ADCZADB8ADB7ADCaADB9ADCdADCZADCeADCmADCZADD0ADCrADCZADCsADCtADCZADCuADCvADCZADCwADCxADCZADCyADCzADCZADC0ADC1ADCZADC2ADC3ADCZADC4ADC5ADCZADC6ADC7ADCZADC8ADC9ADCZADC+ADC/ADCZADDAADDBADCZADDCADDEADCZADDFADDGADCZADDHADDIADCZADDJADDPADCZADDQADDPADCaADDRADDSADCZADDTADDSADCaADDUADDVADCZADDWADDVADCaADDXADDYADCZADDZADDYADCaADDaADDbADCZADDcADDbADCaADDdADDvADCZADD3ADDwADCZADD4ADDxADCZADD5ADDyADCZADD6ADD9ADCZADD+ARCZARC6ARCaARCbARC6ARCcARClARC6ARCrARExAREnAREuAREyAREnAREvARNHARM+ARNLARNHARNXARNMARS5ARSwARS8ARS5ARS6ARS7ARS5ARS9ARS+ARW4ARWvARW6ARW5ARWvARW7ARk1ARkwARk4"
# END GENERATED unicode-names
def _ucd_val(t, i, w):
    v = 0
    for k in range(w):
        c = ord(t[i + k])
        v = v * 64 + (c - 65 if c <= 90 and c >= 65 else c - 71 if c >= 97 else c + 4 if c >= 48 else 62 if c == 43 else 63)
    return v
def _ucd_find(t, rec, key, keyw):
    # The index of the record whose first keyw letters encode key, or -1 (binary search).
    lo, hi = 0, len(t) // rec - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        v = _ucd_val(t, mid * rec, keyw)
        if v == key: return mid
        if v < key: lo = mid + 1
        else: hi = mid - 1
    return -1
def _ucd_range(t, rec, cp):
    # The index of the range record [lo, hi, ...] holding cp, or -1.
    lo, hi = 0, len(t) // rec - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if cp < _ucd_val(t, mid * rec, 4): hi = mid - 1
        elif cp > _ucd_val(t, mid * rec + 4, 4): lo = mid + 1
        else: return mid
    return -1
def _ucd_ccc(cp):
    i = _ucd_range(_UCD_CCC, 10, cp)
    return 0 if i < 0 else _ucd_val(_UCD_CCC, i * 10 + 8, 2)
def _ucd_decompose(cp, out):
    if 0xAC00 <= cp < 0xAC00 + 11172:
        s = cp - 0xAC00
        out.append(0x1100 + s // 588); out.append(0x1161 + (s % 588) // 28)
        if s % 28: out.append(0x11A7 + s % 28)
        return
    i = _ucd_find(_UCD_DECOMP, 12, cp, 4)
    if i < 0: out.append(cp); return
    _ucd_decompose(_ucd_val(_UCD_DECOMP, i * 12 + 4, 4), out)
    b = _ucd_val(_UCD_DECOMP, i * 12 + 8, 4)
    if b: _ucd_decompose(b, out)
def _ucd_compose(a, b):
    if 0x1100 <= a < 0x1113 and 0x1161 <= b < 0x1176:
        return 0xAC00 + ((a - 0x1100) * 21 + (b - 0x1161)) * 28
    if 0xAC00 <= a < 0xAC00 + 11172 and (a - 0xAC00) % 28 == 0 and 0x11A8 <= b < 0x11C3:
        return a + (b - 0x11A7)
    t = _UCD_COMP
    lo, hi = 0, len(t) // 12 - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        k = (_ucd_val(t, mid * 12, 4), _ucd_val(t, mid * 12 + 4, 4))
        if k == (a, b): return _ucd_val(t, mid * 12 + 8, 4)
        if k < (a, b): lo = mid + 1
        else: hi = mid - 1
    return -1
def _ucd_is_nfc(cps):
    # NFC(cps) == cps: decompose fully, put non-starters in canonical order, compose (UAX #15).
    d = []
    for cp in cps: _ucd_decompose(cp, d)
    for i in range(1, len(d)):
        j = i
        while j > 0 and _ucd_ccc(d[j]) != 0 and _ucd_ccc(d[j - 1]) > _ucd_ccc(d[j]):
            d[j - 1], d[j] = d[j], d[j - 1]; j -= 1
    if not d: return True
    res, starter = [d[0]], 0
    last = _ucd_ccc(d[0])
    if last != 0: last = 256   # no starter yet: nothing composes
    for ch in d[1:]:
        cc = _ucd_ccc(ch)
        if last == 0 or last < cc:
            c = _ucd_compose(res[starter], ch)
            if c >= 0 and last != 256:
                res[starter] = c
                continue
        if cc == 0: starter = len(res)
        last = cc
        res.append(ch)
    return res == list(cps)
def _name_ok(t):
    # cap_name_ok: one name, 1 to 255 bytes of UTF-8 in NFC, that is the same file on every target.
    n = len(t)
    if n == 0 or n > 255: return False
    b = t.encode("latin-1")
    if b[0] == 0x2D or b[0] == 0x20 or b[n - 1] == 0x20 or b[n - 1] == 0x2E: return False
    if b[0] == 0x2E and (n == 1 or b[1] == 0x2E or b[1] == 0x5F): return False
    cps, i, ascii_only = [], 0, True
    while i < n:
        c = b[i]
        if c < 0x80:
            if c < 0x20 or c == 0x7F or c in b'/\\:*?"<>|': return False
            cps.append(c); i += 1; continue
        k, cp = _utf8_seq(b, i)
        if not k or _ucd_range(_UCD_ALLOWED, 8, cp) < 0: return False
        cps.append(cp); i += k; ascii_only = False
    # A Windows device name, in any case, with or without an extension and trailing spaces.
    stem = 0
    while stem < n and b[stem] != 0x2E: stem += 1
    while stem > 0 and b[stem - 1] == 0x20: stem -= 1
    w = b[:stem].upper()
    if w in (b"CON", b"PRN", b"AUX", b"NUL", b"CONIN$", b"CONOUT$"): return False
    if len(w) >= 4 and w[:3] in (b"COM", b"LPT") and (
            (len(w) == 4 and 0x30 <= w[3] <= 0x39) or (len(w) == 5 and w[3] == 0xC2 and w[4] in (0xB9, 0xB2, 0xB3))):
        return False
    return ascii_only or _ucd_is_nfc(cps)
def b_validate_name(t):
    return t if _name_ok(t) else None
def b_path_join(*ps): return "/".join(ps)
def b_path_text(p): return p
def b_validate_path(t):
    # one or more names joined by '/': never absolute, never empty, never up (CWE-22)
    if not t or len(t) > 4096: return None
    return t if all(_name_ok(seg) for seg in t.split("/")) else None
def b_validate_range(t, lo, hi):
    v = b_validate_int(t)
    return v if v is not None and lo <= v <= hi else None
def b_taint(s): return s
def b_sql_query(tmpl, *a): b_println("[sql] " + b_escape_log(tmpl) + "".join(" $%d=%s" % (i + 1, b_escape_log(x)) for i, x in enumerate(a)))
def b_run(prog, *a): b_println("[run] " + b_escape_log(prog) + "".join(" argv[%d]=%s" % (i + 1, b_escape_log(x)) for i, x in enumerate(a)))
def b_secret_env(n, mx):
    if mx < 0 or mx > (1 << 20): _panic("secret_env() limit outside 0..1 MiB", "CWE-789")
    value = os.environ.get(n)
    if value is not None and _filesystem_bytes_len(value) > mx:
        _panic("secret environment value exceeds explicit byte limit", "CWE-789")
    return value
def b_secret_eq(a, b):
    import hmac; return hmac.compare_digest(a.encode("latin-1"), b.encode("latin-1"))
# Hash and password scheme tables (docs/SPEC.md), "<state>:<scheme>", as in both
# runtimes: the first and only "current" entry makes new hashes; "deprecated" entries
# still verify (needs_rehash); "removed" entries never verify.
HASH_SCHEMES = ["current:sha256"]
PASSWORD_SCHEMES = ["current:pbkdf2-sha256$600000"]
def _scheme(table, k):
    state, _, name = table[k].partition(":")
    if state not in ("current", "deprecated", "removed") or not name or (k == 0) != (state == "current"):
        _panic("malformed scheme table", "CWE-1188")
    return state, name
def b_hash(d): return "cap1$sha256$" + hashlib.sha256(d.encode("latin-1")).hexdigest()
def b_hash_verify(d, t):
    live = [_scheme(HASH_SCHEMES, k) for k in range(len(HASH_SCHEMES))]
    return any(st != "removed" and t.startswith("cap1$" + n + "$") for st, n in live) and b_secret_eq(b_hash(d), t)
def _pw_iter(k): return int(_scheme(PASSWORD_SCHEMES, k)[1].split("$")[1])
def b_os_random_bytes(n):
    if n < 1 or n > 256: _panic("os_random_bytes() count outside 1..256", "CWE-789")
    return list(os.urandom(n))
_SEACHEST_FLAGS = [0]
def b_seachest_process_flags(bits):
    if bits < 0 or bits > 7: _panic("seachest_process_flags() bits outside 0..7", "CWE-682")
    _SEACHEST_FLAGS[0] |= bits
    return _SEACHEST_FLAGS[0]
_SEACHEST_JITTER = [0]
def b_seachest_jitter_steps(steps):
    if steps != 0 and (steps < 1024 or steps > 65536 or steps & (steps - 1)):
        _panic("seachest_jitter_steps() is not a power of two from 1024 to 65536", "CWE-682")
    if _SEACHEST_JITTER[0] == 0: _SEACHEST_JITTER[0] = steps
    return _SEACHEST_JITTER[0]
def b_seachest_code_block():
    return []
def b_seachest_clock_ns():
    import time
    return time.monotonic_ns()
def b_seachest_code_digest():
    return []
def b_seachest_fail_closed(what, cwe):
    _panic(what, cwe)
def b_hash_password(p):
    s = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", p.encode("latin-1"), s, _pw_iter(0)).hex()
    return "cap1$%s$%s$%s" % (_scheme(PASSWORD_SCHEMES, 0)[1], s.hex(), dk)
def _pw_record(t):
    # The cost is the table's, never the record's: only an exact table entry is accepted.
    for k in range(len(PASSWORD_SCHEMES)):
        state, sch = _scheme(PASSWORD_SCHEMES, k)
        if state == "removed": continue
        head = "cap1$" + sch + "$"
        if len(t) == len(head) + 97 and t.startswith(head) and t[len(head) + 32] == "$":
            salt, want = t[len(head):len(head) + 32], t[len(head) + 33:]
            if all(c in "0123456789abcdef" for c in salt + want): return k, bytes.fromhex(salt), want
            return None
    return None
def b_verify_password(p, t):
    r = _pw_record(t)
    if r is None or len(p.encode("latin-1")) > 256: return False
    dk = hashlib.pbkdf2_hmac("sha256", p.encode("latin-1"), r[1], _pw_iter(r[0])).hex()
    return b_secret_eq(dk, r[2])
def b_needs_rehash(t):
    r = _pw_record(t)
    return r is None or r[0] != 0
'''

METHODS = {
    "len": lambda r, a: f"len({r})",
    "at": lambda r, a: f"_at({r}, {a[0]})",
    "slice": lambda r, a: f"_slice({r}, {a[0]}, {a[1]})",
    "push": lambda r, a: f"{r}.append({a[0]})",
    "get": lambda r, a: f"{r}.get({a[0]})",
    "set": lambda r, a: f"{r}.__setitem__({a[0]}, {a[1]})",
    "has": lambda r, a: f"({a[0]} in {r})",
    "keys": lambda r, a: f"list({r}.keys())",
    "pop": lambda r, a: f"_pop({r})",
    "clear": lambda r, a: f"{r}.clear()",
    "insert": lambda r, a: f"_insert({r}, {a[0]}, {a[1]})",
    "remove_at": lambda r, a: f"_remove_at({r}, {a[0]})",
    "sort": lambda r, a: f"{r}.sort()",
    "remove": lambda r, a: f"({r}.pop({a[0]}, _MISSING) is not _MISSING)",
}


def _uses_try(t):
    """Whether a body applies postfix ? itself; a ? inside a closure belongs to the closure."""
    if isinstance(t, tuple):
        if t[:1] == ("closure",):
            return False
        if t[:2] == ("call", "_try"):
            return True
    if isinstance(t, (tuple, list)):
        return any(_uses_try(c) for c in t)
    return False


class Gen:
    def __init__(self):
        self.enums = set()
        self.methods = set()
        self.out = [PRELUDE]
        self.tmp = 0
        self.loops = []
        self.scopes = [set()]   # names of locals in scope: a local may share an enum's name
        self.const_text = set() # constants whose value is fixed text

    def enum_ref(self, x):
        return x[0] == "var" and x[1] in self.enums and not any(x[1] in s for s in self.scopes)

    def scoped(self, ind, stmts, names=()):
        self.scopes.append(set(names))
        self.body(ind, stmts)
        self.scopes.pop()

    def fn_body(self, ind, stmts, params):
        """The body of a function or of a closure. Postfix ? returns from the innermost of
        these: _try raises on Err, and the body that wrote the ? returns that Err."""
        if _uses_try(stmts):
            self.emit(ind, "try:")
            self.scoped(ind + 1, stmts, params)
            self.emit(ind, "except _Propagate as _p:")
            self.emit(ind + 1, "return _p.err")
        else:
            self.scoped(ind, stmts, params)

    def fresh(self):
        self.tmp += 1
        return f"_t{self.tmp}"

    def e(self, x):
        k = x[0]
        if k == "int":
            return str(x[1])
        if k == "str":
            return ascii(x[1])
        if k == "lit":
            return x[1]
        if k == "var" or k == "cvar" or k == "lvar":
            return "u_" + x[1]
        if k == "logwant":
            return f"_aslog({self.log_enc(x[1])})"
        if k == "not":
            return f"(not {self.e(x[1])})"
        if k == "bnot":
            return f"(~{self.e(x[1])})"
        if k == "neg":
            return f"_neg({self.e(x[1])})"
        if k == "bin":
            if x[1] == "+" and self.is_log(x):
                return self.log_enc(x)       # text joined to LogText is encoded
            op, a, b = x[1], self.e(x[2]), self.e(x[3])
            if op == "+":
                if self.fixed_text(x[2]): a = f"_Fx({a})"
                if self.fixed_text(x[3]): b = f"_Fx({b})"
                return f"_plus({a}, {b})"
            if op == "-": return f"_sub({a}, {b})"
            if op == "*": return f"_mul({a}, {b})"
            if op == "/": return f"_div({a}, {b})"
            if op == "%": return f"_mod({a}, {b})"
            if op in ("&", "|", "^"): return f"({a} {op} {b})"
            if op == "<<": return f"_shl({a}, {b})"
            if op == ">>": return f"_sar({a}, {b})"
            if op == ">>>": return f"_shr({a}, {b})"
            if op == "&&": return f"({a} and {b})"
            if op == "||": return f"({a} or {b})"
            return f"({a} {op} {b})"
        if k == "field":
            if self.enum_ref(x[1]):
                return f"_Enum({x[2]!r}, [])"
            return f"{self.e(x[1])}.u_{x[2]}"
        if k == "index":
            return f"_idx({self.e(x[1])}, {self.e(x[2])})"
        if k == "method":
            if self.enum_ref(x[1]):
                return f"_Enum({x[2]!r}, [{', '.join(self.e(a) for a in x[3])}])"
            if x[2] in self.methods:
                recv = self.e(x[1])
                user = f"_mcall({recv}, {x[2]!r}{''.join(', ' + self.e(a) for a in x[3])})"
                if x[2] not in METHODS:
                    return user
                t = self.fresh()
                try:
                    builtin = METHODS[x[2]](t, [self.e(a) for a in x[3]])
                except IndexError:
                    # A user method sharing a built-in method's name with fewer arguments
                    # (`box.get()`): the receiver is always a struct, so the built-in arm is dead.
                    builtin = "None"
                return f"(_mcall({t}, {x[2]!r}{''.join(', ' + self.e(a) for a in x[3])}) if isinstance(({t} := {recv}), _Struct) else {builtin})"
            return METHODS[x[2]](self.e(x[1]), [self.e(a) for a in x[3]])
        if k == "call":
            if any(x[1] in sc for sc in self.scopes):
                # A call through a local of function type.
                return f"u_{x[1]}({', '.join(self.e(a) for a in x[2])})"
            fn = ("b_" if x[1] in BUILTINS else "fn_") + x[1]
            if x[1] in ("print", "println") and len(x[2]) == 1:
                return f"{fn}({self.log_enc(x[2][0])})"
            if x[1] == "write_log_file" and x[1] in BUILTINS and len(x[2]) == 2:
                # The log file is a LogText sink too: its text is encoded like a print() argument.
                return f"{fn}({self.e(x[2][0])}, {self.log_enc(x[2][1])})"
            return f"{fn}({', '.join(self.e(a) for a in x[2])})"
        if k == "closure":
            # Hoisted to a nested def before the statement; captures by value as leading
            # arguments, bound now (V0.5 section 7).
            params, body = x[1], x[2]
            used = set()
            def walk(t):
                if isinstance(t, tuple):
                    if len(t) >= 2 and t[0] in ("var", "call") and isinstance(t[1], str):
                        used.add(t[1])
                    for c in t:
                        walk(c)
                elif isinstance(t, list):
                    for c in t:
                        walk(c)
            walk(body)
            outer = set().union(*self.scopes) if self.scopes else set()
            caps = sorted(n for n in used if n in outer and n not in params)
            self.tmp += 1
            name = f"_clo{self.tmp}"
            # Emitting the body's statements moves cur_ind; a second closure in the same
            # statement must still be hoisted to this statement's level, not into this def.
            ind = self.cur_ind
            self.emit(ind, f"def {name}({', '.join('u_' + p for p in caps + params)}):")
            saved = self.scopes
            self.scopes = [set()]
            # In the compiled backends a closure body is its own function, where a captured
            # constant parameter is an ordinary value: print() encodes it there.
            self.in_closure = getattr(self, "in_closure", 0) + 1
            self.fn_body(ind + 1, body, caps + params)
            self.in_closure -= 1
            self.scopes = saved
            self.cur_ind = ind
            bound = "".join(f"u_{c}, " for c in caps)
            return f"(lambda *_a, _f={name}, _c=({bound}): _f(*_c, *_a))"
        if k == "new":
            return f"S_{x[1]}({', '.join('u_' + f + '=' + self.e(v) for f, v in x[2])})"
        if k == "authorize":
            return f"_authorize(fn_pol_{x[1]}, [{', '.join(self.e(a) for a in x[2])}])"
        raise SystemExit(f"stage0: cannot translate {k}")

    # print() and println() encode every computed part of their argument with escape_log() and
    # leave fixed text as written (the checker's log_encode). Stage 0 has no types, so the parts
    # it cannot tell statically are decided when they are evaluated: LogText and numbers pass,
    # other text is encoded.
    def fixed_text(self, x):
        k = x[0]
        if k == "str": return True
        if k == "cvar": return not getattr(self, "in_closure", 0)
        if k == "var": return x[1] in self.const_text and not any(x[1] in s for s in self.scopes)
        if k == "bin" and x[1] == "+": return self.fixed_text(x[2]) and self.fixed_text(x[3])
        return False

    def is_log(self, x):
        k = x[0]
        if k == "lvar" or k == "logwant": return True
        if k == "bin" and x[1] == "+": return self.is_log(x[2]) or self.is_log(x[3])
        if k == "call" and len(x[2]) == 1 and x[1] in BUILTINS and x[1] in ("escape_log", "to_text"):
            return x[1] == "escape_log" or self.is_log(x[2][0])
        return k == "call" and x[1] not in BUILTINS and x[1] in LOG_FNS

    def log_enc(self, x):
        k = x[0]
        if k == "logwant": return self.log_enc(x[1])
        if self.fixed_text(x): return self.e(x)
        if k == "bin" and x[1] == "+":
            def opnd(y):
                inner = y[1] if y[0] == "logwant" else y
                return f"_Fx({self.log_enc(y)})" if self.fixed_text(inner) else self.log_enc(y)
            return f"_plus({opnd(x[2])}, {opnd(x[3])})"
        if k == "call" and x[1] in ("int_to_str", "to_text") and x[1] in BUILTINS and len(x[2]) == 1:
            if x[1] == "to_text" and self.fixed_text(x[2][0]): return self.e(x)
            return f"_auto_text({self.e(x[2][0])})" if x[1] == "to_text" else self.e(x)
        return f"_auto_log({self.e(x)})"

    def emit(self, ind, s):
        self.out.append("    " * ind + s)

    def body(self, ind, stmts):
        if not stmts:
            self.emit(ind, "pass")
        for s in stmts:
            self.stmt(ind, s)

    def stmt(self, ind, s):
        self.cur_ind = ind
        k = s[0]
        if k == "block":
            self.scoped(ind, s[1]) if s[1] else None
        elif k == "decl":
            self.emit(ind, f"u_{s[1]} = {self.e(s[2])}")
            self.scopes[-1].add(s[1])
        elif k == "assign":
            tgt, op, rhs = s[1], s[2], self.e(s[3])
            if op != "=" and tgt[0] == "field":
                # Match the native backend: evaluate the field receiver once,
                # read the old value, then evaluate the RHS and write back.
                receiver = self.fresh()
                old = self.fresh()
                right = self.fresh()
                value = self.fresh()
                self.emit(ind, f"{receiver} = {self.e(tgt[1])}")
                self.emit(ind, f"{old} = {receiver}.u_{tgt[2]}")
                self.emit(ind, f"{right} = {self.e(s[3])}")
                fn = "_plus" if op == "+=" else "_sub"
                self.emit(ind, f"{value} = {fn}({old}, {right})")
                self.emit(ind, f"{receiver}.u_{tgt[2]} = {value}")
                return
            if op != "=":
                rhs = self.e(("bin", op[0], tgt, s[3]))
            if tgt[0] == "index":
                self.emit(ind, f"_setidx({self.e(tgt[1])}, {self.e(tgt[2])}, {rhs})")
            else:
                self.emit(ind, f"{self.e(tgt)} = {rhs}")
        elif k == "expr":
            self.emit(ind, self.e(s[1]))
        elif k == "return":
            self.emit(ind, "return" if s[1] is None else f"return {self.e(s[1])}")
        elif k == "break":
            self.emit(ind, "break")
        elif k == "continue":
            step = self.loops[-1] if self.loops else None
            if step is not None:
                self.stmt(ind, step)
            self.emit(ind, "continue")
        elif k == "if":
            cond = s[1]
            bound = ()
            if isinstance(cond, tuple) and cond[0] == "let":
                t = self.fresh()
                self.emit(ind, f"{t} = {self.e(cond[2])}")
                self.emit(ind, f"if {t} is not None:")
                self.emit(ind + 1, f"u_{cond[1]} = {t}")
                bound = (cond[1],)
            else:
                self.emit(ind, f"if {self.e(cond)}:")
            self.scoped(ind + 1, s[2], bound)
            if s[3] is not None:
                self.emit(ind, "else:")
                self.scoped(ind + 1, s[3])
        elif k == "while":
            self.emit(ind, f"while {self.e(s[1])}:")
            self.loops.append(None)
            self.scoped(ind + 1, s[2])
            self.loops.pop()
        elif k == "for":
            self.scopes.append(set())
            self.stmt(ind, s[1])
            self.emit(ind, f"while {self.e(s[2])}:")
            self.loops.append(s[3])
            self.scoped(ind + 1, s[4])
            self.loops.pop()
            self.stmt(ind + 1, s[3])
            self.scopes.pop()
        elif k == "match":
            t = self.fresh()
            self.emit(ind, f"{t} = {self.e(s[1])}")
            first = True
            for v, binds, body in s[2]:
                if v is None:
                    self.emit(ind, "else:" if not first else "if True:")
                else:
                    self.emit(ind, f"{'if' if first else 'elif'} {t}.v == {v!r}:")
                    for i, b in enumerate(binds):
                        self.emit(ind + 1, f"u_{b} = {t}.vals[{i}]")
                self.scoped(ind + 1, body, binds or ())
                first = False
        else:
            raise SystemExit(f"stage0: cannot translate statement {k}")

    def program(self, decls):
        self.enums = {d[1] for d in decls if d[0] == "enum"}
        self.methods = {d[1].split("__", 1)[1] for d in decls if d[0] == "fn" and "__" in d[1]}
        for d in decls:
            if d[0] == "struct":
                fs = d[2]
                self.emit(0, f"class S_{d[1]}(_Struct):")
                self.emit(1, f"__slots__ = ({', '.join(repr('u_' + f) for f in fs)}{',' if len(fs) == 1 else ''})")
                self.emit(1, f"def __init__(self, {', '.join('u_' + f for f in fs)}):")
                for f in fs:
                    self.emit(2, f"self.u_{f} = u_{f}")
                if not fs:
                    self.emit(2, "pass")
        changed = True
        while changed:          # a constant is fixed text if its value is made of literals and such constants
            changed = False
            for d in decls:
                if d[0] == "const" and d[1] not in self.const_text and self.fixed_text(d[2]):
                    self.const_text.add(d[1]); changed = True
        for d in decls:
            if d[0] == "fn":
                self.emit(0, f"def fn_{d[1]}({', '.join('u_' + p for p in d[2])}):")
                self.fn_body(1, d[3], d[2])
        for d in decls:   # after the functions, so constant initialisers may call them
            if d[0] == "const":
                self.emit(0, f"u_{d[1]} = {self.e(d[2])}")
        self.emit(0, "if __name__ == '__main__':")
        self.emit(1, "_r = fn_main()")
        self.emit(1, "sys.stdout.flush()")
        self.emit(1, "sys.exit(_r if isinstance(_r, int) else 0)")
        return "\n".join(self.out) + "\n"


def _read_source_bounded(path, limit):
    flags = os.O_RDONLY | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise SystemExit(f"{path}: cannot open source: {exc}")
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise SystemExit(f"{path}: stage-0 source must be a regular file [CWE-400]")
        with os.fdopen(fd, "rb") as source:
            fd = None
            data = source.read(limit + 1)
        if len(data) > limit:
            if limit < MAX_SOURCE_BYTES:
                raise SystemExit(f"{path}: source exceeds remaining import-graph byte budget ({limit}) [CWE-400]")
            raise SystemExit(f"{path}: source exceeds per-file byte limit ({MAX_SOURCE_BYTES}) [CWE-400]")
        return data.decode("latin-1")
    finally:
        if fd is not None:
            os.close(fd)


def _import_path_ok(spec):
    if len(spec) < 5 or spec.startswith("/") or not spec.endswith(".cap"):
        return False
    for segment in spec.split("/"):
        if segment in ("", ".", ".."):
            return False
        if any(not (ch.isascii() and (ch.isalnum() or ch in "_-.")) for ch in segment):
            return False
    return True


def _charge_ast_nodes(roots, budget, path):
    stack = list(roots)
    while stack:
        value = stack.pop()
        if isinstance(value, list):
            stack.extend(value)
        elif isinstance(value, tuple):
            if value and isinstance(value[0], str):
                budget["ast_nodes"] += 1
                if budget["ast_nodes"] > MAX_TOTAL_AST_NODES:
                    raise SystemExit(
                        f"{path}: import graph exceeds AST-node limit "
                        f"({MAX_TOTAL_AST_NODES}) [CWE-400]"
                    )
                stack.extend(value[1:])
            else:
                stack.extend(value)


def _std_name_ok(name):
    return (0 < len(name) <= 64 and "a" <= name[0] <= "z"
            and all(("a" <= ch <= "z") or ("0" <= ch <= "9") or ch == "_" for ch in name))


def main():
    argv = list(sys.argv[1:])
    # T1: the standard library is the lib/std beside this bootstrap, unless --stdlib names
    # another directory. Nothing is read from the environment.
    stdlib = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lib", "std")
    if "--stdlib" in argv:
        k = argv.index("--stdlib")
        if k + 1 >= len(argv):
            raise SystemExit("capstan0.py: --stdlib needs a directory")
        stdlib = argv[k + 1]
        del argv[k:k + 2]
    if len(argv) < 2:
        raise SystemExit("usage: capstan0.py [--stdlib DIR] out.py file.cap [file.cap ...]")
    out_path = argv[0]
    decls, queue, loaded = [], list(argv[1:]), set()
    budget = {"source_bytes": 0, "tokens": 0, "ast_nodes": 0}
    while queue:
        path = os.path.realpath(queue.pop(0))
        if path in loaded:
            continue
        if len(loaded) >= MAX_IMPORT_FILES:
            raise SystemExit(
                f"{path}: import graph exceeds file-count limit ({MAX_IMPORT_FILES}) [CWE-400]"
            )
        loaded.add(path)
        remaining = MAX_TOTAL_SOURCE_BYTES - budget["source_bytes"]
        file_limit = min(MAX_SOURCE_BYTES, remaining)
        src = _read_source_bounded(path, file_limit)
        budget["source_bytes"] += len(src)
        parsed = Parser(lex(src, path, budget)).program()
        _charge_ast_nodes(parsed, budget, path)
        for declaration in parsed:
            decls.append(declaration)
            if declaration[0] == "import" and declaration[1].startswith("std:"):
                name = declaration[1][4:]
                if not _std_name_ok(name):
                    raise SystemExit(f"{path}: a standard-library module name is lowercase "
                                     "letters, digits and '_' [CWE-22]")
                queue.append(os.path.join(stdlib, name + ".cap"))
            elif declaration[0] == "import":
                spec = declaration[1]
                if not _import_path_ok(spec):
                    raise SystemExit(
                        f"{path}: import path must be a relative .cap path inside the project "
                        "[CWE-22]"
                    )
                imported = os.path.join(os.path.dirname(path), spec)
                queue.append(imported)
    with open(out_path, "w", encoding="latin-1") as f:
        f.write(Gen().program(decls))


if __name__ == "__main__":
    main()
