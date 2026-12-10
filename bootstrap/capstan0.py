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
import os, sys, stat, codecs, hashlib, re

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
I64MIN_T = -(1 << 63)   # the value stage 0's lexer gives 0x8000000000000000
LOG_FNS = set()        # functions declared to return LogText (see Parser.log_vars)
FN_VARS = []           # (name, file, line) of each parameter or variable with a written function type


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


# Letters and digits are the ASCII ones, as in compiler/lexer.cap (is_alpha, is_digit). Python's
# str.isalpha() and str.isdigit() also accept the Latin-1 letters and digits a source file decoded
# as Latin-1 may hold, so stage 0 read `caf\xe9` as an identifier, which the compiler refuses.
def _alpha(c): return ("a" <= c <= "z") or ("A" <= c <= "Z") or c == "_"
def _digit(c): return "0" <= c <= "9"


def _hole_end(src, j, where, what):
    """The index of the '}' closing the hole whose '{' is at j, as compiler/lexer.cap finds it:
    braces nest, a string literal inside the hole is skipped, and the hole ends on its line."""
    depth, e, n = 1, j + 1, len(src)
    while e < n and depth > 0:
        d = src[e]
        if d == "\n":
            break
        if d == '"':
            e += 1
            while e < n and src[e] != '"' and src[e] != "\n":
                e += 2 if src[e] == "\\" else 1
            if e >= n or src[e] == "\n":
                break
        elif d == "{":
            depth += 1
        elif d == "}":
            depth -= 1
        if depth > 0:
            e += 1
    if depth != 0:
        raise SystemExit(f"{where}: unclosed {{ in {what}")
    return e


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
            while True:
                if j >= n or src[j] == "\n":
                    raise SystemExit(f"{file}:{line}: unterminated HTML literal (it must end on the line it starts)")
                ch = src[j]
                if ch == '"':
                    break
                if ch == "\x01":
                    raise SystemExit(f"{file}:{line}: control character in HTML literal")
                if ch == "\\" and src[j + 1:j + 2] in ('"', "\\"):
                    piece.append(src[j + 1]); j += 2; continue
                if ch in "{}" and src[j + 1:j + 2] == ch:
                    piece.append(ch); j += 2; continue
                if ch == "{":
                    toks.append(Tok("str", "".join(piece), line, file)); piece = []
                    e = _hole_end(src, j, f"{file}:{line}", "HTML literal")
                    toks += [Tok("op", ",", line, file), Tok("int", "0" if in_tag else "1", line, file), Tok("op", ",", line, file)]
                    toks.append(Tok("op", "html{", line, file))     # a hole is one expression: see primary()
                    toks += lex(src[j + 1:e], file, budget, False)[:-1]
                    toks.append(Tok("op", "$}", line, file))
                    toks.append(Tok("op", ",", line, file))
                    j = e + 1; continue
                if ch == "}":
                    raise SystemExit(f"{file}:{line}: unmatched }} in HTML literal; write }}}} for a literal brace")
                if in_tag and ch == '"': in_val = not in_val
                elif ch == "<" and not in_tag and _alpha(src[j + 1:j + 2] or " ") and src[j + 1] != "_": in_tag = True
                elif ch == ">" and in_tag and not in_val: in_tag = False
                piece.append(ch); j += 1
            toks.append(Tok("str", "".join(piece), line, file)); toks.append(Tok("op", ")", line, file))
            i = j + 1; continue
        if _alpha(c):
            j = i
            while j < n and (_alpha(src[j]) or _digit(src[j])):
                j += 1
            w = src[i:j]
            toks.append(Tok("kw" if w in KEYWORDS else "id", w, line, file))
            i = j; continue
        if src.startswith(("0x", "0X"), i):
            j = i + 2
            while j < n and src[j] in "0123456789abcdefABCDEF":
                j += 1
            if j == i + 2 or (j < n and (_alpha(src[j]) or _digit(src[j]))) or int(src[i + 2:j], 16) >= 1 << 64:
                raise SystemExit(f"{file}:{line}: malformed hexadecimal literal")
            v = int(src[i + 2:j], 16)
            toks.append(Tok("int", str(v - (1 << 64) if v >= 1 << 63 else v), line, file))
            i = j; continue
        if _digit(c):
            j = i
            while j < n and _digit(src[j]):
                j += 1
            if int(src[i:j]) > (1 << 63) - 1:
                raise SystemExit(f"{file}:{line}: integer literal does not fit in 64 bits [CWE-190]")
            toks.append(Tok("int", src[i:j], line, file))
            i = j; continue
        if c == "'":
            j = i + 1
            while j < n and src[j] != "'":
                if src[j] == "\\":
                    j += 1
                j += 1
            ch = decode_escapes(src[i + 1:j].replace("\\'", "'"), f"{file}:{line}")
            if len(ch) != 1 or src[i + 1:j] == "\n":       # a line feed is written '\n', as in the compiler
                raise SystemExit(f"{file}:{line}: bad character literal")
            toks.append(Tok("int", str(ord(ch)), line, file))
            i = j + 1; continue
        if c == "$" and src.startswith('$"', i):
            j, parts, k = i + 2, [], i + 2
            toks.append(Tok("op", "(", line, file)); toks.append(Tok("str", "", line, file))
            while True:
                if j >= n or src[j] == "\n":
                    raise SystemExit(f"{file}:{line}: unterminated interpolated string")
                if src[j] == '"':
                    break
                if src[j] == "\\":
                    j += 2; continue
                if src[j] in "{}" and src[j + 1:j + 2] == src[j]:
                    if j + 1 > k:
                        toks.append(Tok("op", "+", line, file)); toks.append(Tok("str", decode_escapes(src[k:j + 1], file), line, file))
                    j += 2; k = j; continue
                if src[j] == "{":
                    if j > k:
                        toks.append(Tok("op", "+", line, file)); toks.append(Tok("str", decode_escapes(src[k:j], file), line, file))
                    e = _hole_end(src, j, f"{file}:{line}", "interpolated string")
                    # The hole's tokens go between two that no source can spell, and primary()
                    # reads exactly one expression there (compiler/lexer.cap, HOLE_OPEN).
                    toks += [Tok("op", "+", line, file), Tok("op", "${", line, file)]
                    toks += lex(src[j + 1:e], file, budget, False)[:-1]
                    toks.append(Tok("op", "$}", line, file))
                    j = e + 1; k = j; continue
                if src[j] == "}":
                    raise SystemExit(f"{file}:{line}: unmatched }} in interpolated string; write }}}} for a literal brace")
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
                if j >= n or src[j] == "\n":
                    raise SystemExit(f"{file}:{line}: newline in string literal")
                j += 1
            if j >= n:
                raise SystemExit(f"{file}:{line}: unterminated string literal")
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
        self.first_param_type = None   # of the parameter list read last (None if it has none)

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

    def sep(self, close):
        """Between two items of a list: a comma, and then another item (no trailing comma)."""
        if self.at(close):
            return
        tk = self.eat(",")
        if self.at(close):
            raise SystemExit(f"{tk.file}:{tk.line}: expected another item after ',' (a list has no trailing comma)")

    def arrow(self):
        """'->': a '-' and the '>' right after it."""
        tk = self.eat("-")
        if not (self.at(">") and self.peek().pos == tk.pos + 1):
            raise SystemExit(f"{tk.file}:{tk.line}: the arrow is written '->', with no space in it")
        self.p += 1

    def fn_var(self, ty, tk):
        """Note a parameter or variable declared with a function type: Gen.program() refuses one
        named like a function, policy or builtin, as the checker's declare() does (CWE-694)."""
        if ty == "fn":
            FN_VARS.append((tk.text, tk.file, tk.line))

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
                self.sep(")")
            self.eat(")"); self.arrow()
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
        tk = self.eat("<")
        if self.at(">"):
            raise SystemExit(f"{tk.file}:{tk.line}: type arguments need at least one type between '<' and '>'")
        while not self.at(">"):
            self.parse_type()
            self.sep(">")
        self.eat(">")

    def skip_type_params(self):
        if self.at("<"):
            self.p += 1
            if self.at(">"):
                tk = self.peek()
                raise SystemExit(f"{tk.file}:{tk.line}: a generic declaration needs at least one type parameter")
            while not self.at(">"):
                self.ident()
                if self.at(":"):           # constraints: T: I<T> + J
                    self.p += 1
                    self.parse_type()
                    while self.at("+"):
                        self.p += 1
                        self.parse_type()
                self.sep(">")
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
        self.first_param_type = None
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
            if not ps:
                self.first_param_type = ty
            self.fn_var(ty, self.peek())
            ps.append(self.ident())
            if const:
                self.cur_const.add(ps[-1])
            if ty == "LogText":
                self.log_vars.add(ps[-1])
            self.sep(")")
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
            # Module visibility does not change what a program does, but a private name belongs
            # to its file (scope_modules below), so the mark is kept. A struct's methods are
            # exported with it.
            self.p += 1
            exported = self.decl()
            for d in [exported] + self.pending:
                if isinstance(d[-1], dict):
                    d[-1]["export"] = True
            return exported
        if (tk0.kind == "id" and tk0.text == "private"
                and (self.at("const", 1) or (self.peek(1).kind == "id" and not self.at("(", 2)))):
            self.p += 1           # `private` says what a declaration without `export` already is
            return self.decl()
        if tk0.kind == "id" and tk0.text == "interface" and self.peek(1).kind == "id" and (self.at("<", 2) or self.at("{", 2)):
            iface_name = self.peek(1).text
            self.p += 2
            self.skip_type_params()
            self.eat("{")
            while not self.at("}"):
                self.parse_type(); self.ident(); self.params(); self.eat(";")
            self.eat("}")
            return ("interface", iface_name, {"export": False, "owner": None})
        if tk0.kind == "id" and tk0.text == "impl" and self.peek(1).kind == "id":
            # Methods become im_<type>__<method> (a prefix of their own: no function or method a
            # program writes can have that name); _mcall dispatches on the receiver's runtime type.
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
                self.pending.append(("impl", f"{target}__{mname}", ps, self.block(), {"export": False, "owner": target, "method": mname}))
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
                    if self.at(")"):
                        raise SystemExit(f"{self.peek().file}:{self.peek().line}: a variant holds at least one value between '(' and ')'")
                    while not self.at(")"):
                        self.parse_type(); self.ident(); n += 1
                        self.sep(")")
                    self.eat(")")
                variants.append((v, n))
                self.sep("}")
            if not variants:
                tk = self.peek()
                raise SystemExit(f"{tk.file}:{tk.line}: an enum has at least one variant, and {name} has none")
            self.eat("}")
            return ("enum", name, variants, {"export": False, "owner": None})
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
                    self.pending.append(("fn", f"{name}__{fname}", ps, self.block(), {"export": False, "owner": name}))
                    continue
                fields.append(fname)
                self.eat(";")
            self.eat("}")
            return ("struct", name, fields, {"export": False, "owner": None})
        if self.at("const"):
            self.p += 1
            self.parse_type()
            name = self.ident()
            self.eat("=")
            e = self.expr()
            self.eat(";")
            return ("const", name, e, {"export": False, "owner": None})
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
            return ("policy", name, ps, self.block(), {"export": False, "owner": None})
        if self.at("protected"):
            self.p += 1
            self.eat("("); self.ident(); self.eat(")")
        rt = self.parse_type()
        name = self.ident()
        self.skip_type_params()
        if rt == "LogText":
            self.next_ret_log = True
        ps = self.params()
        # A function written `Struct__method(Struct self, ...)` is a method of that struct, as
        # the checker reads it (method_struct()).
        owner = None
        first = self.first_param_type
        if ps and ps[0] == "self" and first and name.startswith(first + "__") and len(name) > len(first) + 2:
            owner = first
        return ("fn", name, ps, self.block(), {"export": False, "owner": owner, "log": rt == "LogText"})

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
                    if self.at(")"):
                        raise SystemExit(f"{self.peek().file}:{self.peek().line}: a case binds at least one name between '(' and ')'")
                    while not self.at(")"):
                        binds.append(self.ident())
                        self.sep(")")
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
            self.fn_var(ty, self.peek())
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
            self.sep(")")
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
                e = ("call", "?", [e])     # no function can be named "?"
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
        if self.at("${") or self.at("html{"):
            # A hole of an interpolated string or an HTML literal: exactly one expression. In an
            # interpolated string it is the builtin to_text of it (Gen.e never takes a builtin's
            # name for a local).
            interpolated = self.at("${")
            self.p += 1
            e = self.expr()
            if not self.at("$}"):
                raise SystemExit(f"{tk.file}:{tk.line}: a {{hole}} holds exactly one expression")
            self.p += 1
            return ("call", "to_text", [e]) if interpolated else e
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
                self.sep("}")
            self.eat("}")
            return ("new", name, inits)
        if self.at("|") or self.at("||"):
            params = []
            if self.at("||"):
                self.p += 1
            else:
                self.p += 1
                while not self.at("|"):
                    self.fn_var(self.parse_type(), self.peek())
                    params.append(self.ident())
                    self.sep("|")
                self.eat("|")
            if self.at("-") and self.at(">", 1):
                self.arrow()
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
    "print", "println", "int_to_str", "char_str", "read_file", "read_line", "write_file", "write_html_file", "write_log_file", "write_csv_file",
    "args", "exit", "join", "assert", "validate_ident", "validate_int", "escape_c",
    "escape_html", "escape_log", "trust", "taint", "sql_query", "run", "secret_env",
    "secret_eq", "hash", "hash_verify", "hash_password", "verify_password", "needs_rehash", "os_random_bytes", "seachest_fail_closed", "seachest_process_flags", "seachest_code_block", "seachest_code_digest", "seachest_clock_ns", "seachest_jitter_steps",
    "escape_csv", "validate_path", "validate_range", "to_text",
    "wrapping_add", "wrapping_sub", "wrapping_mul", "wrapping_shl", "read_bytes", "flush", "escape_json", "taint_char",
    "destroy", "html_lit", "url", "host_stdout", "stdout_write",
    "host_directory", "host_close", "dir_sub", "dir_read", "dir_write", "dir_create", "dir_make", "dir_remove", "dir_list", "dir_error",
}

PRELUDE = r'''
import sys, re, hashlib, os, stat, codecs
sys.setrecursionlimit(200000)
I64MIN, I64MAX = -(1 << 63), (1 << 63) - 1
def _panic(msg, cwe):
    sys.stderr.write("runtime check failed: %s [%s prevented]\n" % (msg, cwe)); sys.exit(101)
def _chk(v, op="+", cwe="CWE-190"):
    # The message and the identifier of the compiler's runtime (runtime/capstan_rt.h): the
    # identifier follows the operator, CWE-191 for binary - and CWE-190 for every other.
    if v < I64MIN or v > I64MAX: _panic("integer overflow in " + op, cwe)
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
def _sub(a, b): return _chk(a - b, "-", "CWE-191")
def _mul(a, b): return _chk(a * b, "*")
def _div(a, b):
    if b == 0: _panic("division by zero", "CWE-369")
    q = abs(a) // abs(b)
    return _chk(q if (a >= 0) == (b >= 0) else -q, "/")
def _mod(a, b):
    if b == 0: _panic("division by zero", "CWE-369")
    return a - b * _div(a, b) if not (a == I64MIN and b == -1) else 0
def _neg(a): return _chk(-a, "unary -")
def _signed(v):
    v &= (1 << 64) - 1
    return v - (1 << 64) if v >= 1 << 63 else v
def _count(n):
    if n < 0 or n > 63: _panic("shift count outside 0..63", "CWE-1335")
    return n
def _shl(a, n): return _chk(a << _count(n), "<<")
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
def _try(r):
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
def _owner(recv):
    if isinstance(recv, bool): return "bool"
    if isinstance(recv, int): return "int"
    if isinstance(recv, str): return "string"
    return type(recv).__name__[2:]
def _mcall(recv, name, *args):
    return _mcallm(_NO_OWN, recv, name, *args)
_NO_OWN = {}
def _mcallm(own, recv, name, *args):
    # A struct's own method (fn_Struct__name) if it has one, else the impl's (im_Type__name);
    # `own` holds the module-scoped impl methods of the file that wrote the call. A type with
    # both a method and an impl method of one name is refused when the program is translated.
    key = _owner(recv) + "__" + name
    f = globals().get("fn_" + key) if isinstance(recv, _Struct) else None
    if f is None: f = globals().get("im_" + own.get(key, key))
    if f is None:
        sys.stdout.flush()
        sys.exit("stage0: no method '%s' for %s that a call in this file can reach" % (name, _owner(recv)))
    return f(recv, *args)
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
def b_read_file(p, mx):
    if mx < 0 or mx > (1 << 30): _panic("read_file() limit outside 0..2^30", "CWE-789")
    if p == "" or "\0" in p: return None
    try:
        fd = os.open(p, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
    except OSError: return None
    try:
        with os.fdopen(fd, "rb") as f:
            if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): return None
            data = f.read(mx + 1)
            return None if len(data) > mx else data.decode("latin-1")
    except OSError: return None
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
def b_write_file(p, d):
    if p == "" or "\0" in p: return False
    try:
        with open(p, "wb") as f: f.write(d.encode("latin-1"))
        return True
    except OSError: return False
def b_write_html_file(p, d): return b_write_file(p, d)
def b_write_log_file(p, d): return b_write_file(p, d)
def b_write_csv_file(p, d): return b_write_file(p, d)

# Directory capabilities (std/fs): the decisions of runtime/capstan_rt.h, "Directory
# capabilities", made in the same order with the same errors. A name is resolved beneath its
# Directory one component at a time (_fs_walk), as the C runtime does on macOS, because Python
# has no openat2.
_FS_RIGHTS = {"read": 1, "write": 2, "create": 4, "list": 8}
_HE_INVALID_ARGUMENT, _HE_INVALID_CAPABILITY, _HE_LIMIT, _HE_UNSUPPORTED, _HE_PLATFORM = -1, -2, -8, -15, -16
_HE_FS_DENIED, _HE_FS_NOT_FOUND, _HE_FS_EXISTS, _HE_FS_NOT_REGULAR = -20, -21, -22, -23
_FS_OK = hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY") and all(
    f in os.supports_dir_fd for f in (os.open, os.stat, os.mkdir, os.unlink, os.rename, os.link)) and os.scandir in os.supports_fd
class _Dir:
    __slots__ = ("fd", "rights", "err", "parent")
    def __init__(self, fd, rights, parent): self.fd, self.rights, self.err, self.parent = fd, rights, 0, parent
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
    return _HE_PLATFORM
def _fs_walk(base, path, flags, same_dev):
    # cap_fs_walk. Open path (bytes) beneath the directory descriptor base. No component is
    # empty, "." or "..", and each is one name opened with O_NOFOLLOW relative to the descriptor
    # of the one before, which is a real directory: so every step goes down exactly one
    # directory entry, a symlink at any component (the last included) is refused, not followed,
    # and nothing is looked up from a path string twice. With same_dev a component on another
    # device than base is refused. Raises OSError; ELOOP for any symlink. base stays open.
    import errno as E
    root = os.fstat(base)
    cur, parts = base, path.split(b"/")
    try:
        for k, seg in enumerate(parts):
            last = k == len(parts) - 1
            if seg in (b"", b".", b".."): raise OSError(E.EINVAL, "component")
            if len(seg) > 255: raise OSError(E.ENAMETOOLONG, "component")
            try:
                fd = os.open(seg, (flags if last else os.O_RDONLY | os.O_DIRECTORY) | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=cur)
            except OSError as e:
                # Kernels disagree on the error for a refused symlink; report one.
                try: link = stat.S_ISLNK(os.stat(seg, dir_fd=cur, follow_symlinks=False).st_mode)
                except OSError: link = False
                if link: raise OSError(E.ELOOP, "symlink")
                raise e
            try:
                st = os.fstat(fd)
                if same_dev and st.st_dev != root.st_dev: raise OSError(E.EXDEV, "device")
                if not last and not stat.S_ISDIR(st.st_mode): raise OSError(E.ENOTDIR, "component")
            except OSError:
                os.close(fd); raise
            if cur != base: os.close(cur)
            cur = fd
        fd, cur = cur, base
        return fd
    finally:
        if cur != base: os.close(cur)
_FS_DIR = getattr(os, "O_RDONLY", 0) | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_CLOEXEC", 0)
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
def b_host_directory(root, rights):
    bits = _fs_rights(rights)
    if not _FS_OK or bits <= 0 or not _fs_components_ok(root, True): return None
    try:
        slash = os.open(b"/", _FS_DIR)
    except OSError: return None
    if root == "/": return _Dir(slash, bits, None)
    try:
        return _Dir(_fs_walk(slash, _fs_bytes(root)[1:], _FS_DIR, False), bits, None)
    except OSError: return None
    finally: os.close(slash)
def b_host_close(h):
    if h is None: return
    if not isinstance(h, _Dir): _panic("host handle of the wrong kind", "CWE-843")
    if h.fd >= 0:
        try: os.close(h.fd)
        except OSError: pass
        h.fd = -1
def b_dir_error(d):
    live = _dir_live(d)
    return live if live else d.err
def b_dir_sub(d, rel, rights):
    if _dir_live(d): _dir_fail(d, _HE_INVALID_CAPABILITY); return None
    bits = _fs_rights(rights)
    if bits <= 0: _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    if bits & ~d.rights: _dir_fail(d, _HE_FS_DENIED); return None   # attenuate only
    if not _fs_components_ok(rel, False): _dir_fail(d, _HE_INVALID_ARGUMENT); return None
    try: fd = _dir_open_beneath(d, rel, _FS_DIR)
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
        mode = 0o644
        try:
            st = _dir_lstat(pdir, name)
            if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1: return _dir_fail(d, _HE_FS_NOT_REGULAR)
            if not d.rights & 2: return _dir_fail(d, _HE_FS_DENIED)
            mode = st.st_mode & 0o777
        except FileNotFoundError:
            if not d.rights & 4: return _dir_fail(d, _HE_FS_DENIED)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        err, tmp = _dir_write_temp(pdir, data, mode)
        if err: return _dir_fail(d, err)
        try: os.rename(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir)
        except OSError as e:
            try: os.unlink(tmp, dir_fd=pdir)
            except OSError: pass
            return _dir_fail(d, _fs_errno(e))
        try: os.fsync(pdir)
        except OSError: return _dir_fail(d, _HE_PLATFORM)
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_create(d, rel, data):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not d.rights & 4: return _dir_fail(d, _HE_FS_DENIED)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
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
        try:
            if not stat.S_ISREG(_dir_lstat(pdir, name).st_mode): return _dir_fail(d, _HE_FS_NOT_REGULAR)
            os.unlink(name, dir_fd=pdir)
            os.fsync(pdir)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        d.err = 0
        return 0
    finally: os.close(pdir)
def b_dir_list(d, rel, mx):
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
    if not c: _panic("assertion failed", "CWE-617")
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
def b_validate_path(t):
    # each segment names exactly the file it spells on every target: see cap_path_segment_ok
    if not t or len(t) > 4096 or t[0] in ("/", "-"): return None
    for seg in t.split("/"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]{1,255}", seg) or seg == "." or seg.startswith(("..", "._")) or seg.endswith("."): return None
        if re.fullmatch(r"(?i:con|prn|aux|nul|com[0-9]|lpt[0-9])", seg.split(".")[0]): return None
    return t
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
        if t[:2] == ("call", "?"):
            return True
    if isinstance(t, (tuple, list)):
        return any(_uses_try(c) for c in t)
    return False


SEACHEST_BUILTIN_TARGETS = {"seachest_builtin_" + f for f in
                            ("hash", "hash_verify", "hash_password", "verify_password", "needs_rehash")}
SEACHEST_FILES = set()  # the loaded files that are part of Seachest (_seachest_member)
_SEACHEST_PINS = None


def _seachest_pins():
    """Seachest's pinned SHA-256 for each of its file names, read from the compiler's own table
    (compiler/seachest_embed.cap, seachest_pinned_sha256) beside this bootstrap."""
    global _SEACHEST_PINS
    if _SEACHEST_PINS is None:
        table = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                             "compiler", "seachest_embed.cap")
        try:
            with open(table, encoding="latin-1") as f:
                text = f.read()
        except OSError:
            text = ""
        body = text.split("export string seachest_pinned_sha256(string name) {", 1)[-1].split("\n}", 1)[0] if text else ""
        _SEACHEST_PINS = dict(re.findall(r'if \(name == "([a-z0-9_]+\.cap)"\) \{ return "([0-9a-f]{64})"; \}', body))
    return _SEACHEST_PINS


def _seachest_member(given, src):
    """compiler/seachest_pin.cap's seachest_member(): a file is part of Seachest when its text is
    exactly the text pinned for its name (the base name of the path it was given by), never
    because of the directory it is in or how its path is spelt."""
    pin = _seachest_pins().get(os.path.basename(given))
    return pin is not None and hashlib.sha256(src.encode("latin-1")).hexdigest() == pin


def _normal_path(path):
    """compiler/checker.cap's normal_path(): "." dropped, each ".." removing the segment before."""
    parts = []
    for i, seg in enumerate(path.split("/")):
        if seg == "..":
            if parts and parts[-1] not in ("..", ""):
                parts.pop()
            else:
                parts.append(seg)
        elif seg != "." and not (seg == "" and 0 < i < len(path.split("/")) - 1):
            parts.append(seg)
    return "/".join(parts)


def _seachest_claimed(written):
    """compiler/seachest_pin.cap's seachest_claimed(): the path, as written and normalised, lies
    directly in a directory lib/seachest/."""
    norm = _normal_path(written)
    k = ("/" + norm).rfind("/lib/seachest/")
    return k >= 0 and "/" not in ("/" + norm)[k + len("/lib/seachest/"):]


def _pin_refusal(written, why):
    return (f"{written}: error[CWE-494]: {_normal_path(written)} {why} but is not Seachest as this "
            "compiler pins it (its text differs from the compiler's copy or SHA-256, or it is no "
            "file of Seachest); a modified, substituted or added Seachest file is refused")


def _in_seachest(path):
    """compiler/checker.cap's file_in_seachest(): Seachest's functions are visible everywhere."""
    return path in SEACHEST_FILES


class Gen:
    def __init__(self):
        self.enums = set()
        self.methods = set()
        self.out = [PRELUDE]
        self.tmp = 0
        self.loops = []
        self.scopes = [set()]   # names of locals in scope: a local may share an enum's name
        self.const_text = set() # constants whose value is fixed text
        self.homes = {}         # ("fn" or "policy", name as emitted) -> (its file, whether it is exported)
        self.file_rens = {}     # file -> its module-scoped names (the `ren` of scope_modules)
        self.cur_file = None    # the file of the function or constant being translated
        self.ren = {}           # the file being translated: its module-scoped names (scope_modules)
        self.iren = {}          # and its module-scoped impl methods, `Type__method` -> name
        self.fn_names = set()   # every function's name as emitted

    def top(self, name):
        """The top-level name `name` means in the file being translated."""
        return self.ren.get(name, name)

    def mcall(self, method):
        """How a method call written in this file dispatches: by the receiver's type, through
        the file's own module-scoped impl methods of that name if it has any."""
        own = {k: v for k, v in sorted(self.iren.items()) if k.endswith("__" + method)}
        if not own:
            return "_mcall"
        return f"(lambda *a: _mcallm({own!r}, *a))"

    def is_local(self, name):
        return any(name in s for s in self.scopes)

    def enum_ref(self, x):
        return x[0] == "var" and not self.is_local(x[1]) and self.top(x[1]) in self.enums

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

    def visible(self, name, file, kind="fn"):
        """Whether a function (kind "fn") or policy ("policy") called `name` in `file` can be
        named from there: the file's own, an exported one or Seachest's. Another file's private
        names are invisible, and a local may use one (decl.import). The name is resolved as the
        file writes it (scope_modules): a name private to several files means the file's own."""
        home = self.homes.get((kind, self.file_rens.get(file, {}).get(name, name)))
        if home is None: return False
        return home[0] == file or home[1] or _in_seachest(home[0])

    def held(self, name, file):
        """What a variable of a function type called `name`, declared in `file`, would take the
        place of, as the checker's declare() words it, or "" when the name is free."""
        if name in BUILTINS: return "a builtin function"
        if self.visible(name, file): return "a function"
        if self.visible(name, file, "policy"): return "a policy"
        return ""

    def bind_check(self, ind, name):
        """A binding of if (let ...) or of a case has no written type, and stage 0 has none to
        work out, so a binding named like a function, policy or builtin is checked when it is
        bound: a function value there is the variable the checker refuses (CWE-694), and the
        program stops before a call of that name could mean either."""
        held = self.held(name, self.cur_file)
        if held:
            msg = f"'{name}' is {held}; a variable of a function type with that name would be called in its place"
            self.emit(ind, f"if callable(u_{name}): _panic({msg!r}, 'CWE-694')")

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
        if k == "var":
            return "u_" + (x[1] if self.is_local(x[1]) else self.top(x[1]))
        if k == "cvar" or k == "lvar":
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
                if not x[3]:
                    raise SystemExit(f"stage0: {x[1][1]}.{x[2]} holds no values: write it without '()'")
                return f"_Enum({x[2]!r}, [{', '.join(self.e(a) for a in x[3])}])"
            if x[2] in self.methods:
                recv = self.e(x[1])
                mcall = self.mcall(x[2])
                user = f"{mcall}({recv}, {x[2]!r}{''.join(', ' + self.e(a) for a in x[3])})"
                if x[2] not in METHODS:
                    return user
                t = self.fresh()
                try:
                    builtin = METHODS[x[2]](t, [self.e(a) for a in x[3]])
                except IndexError:
                    # A user method sharing a built-in method's name with fewer arguments
                    # (`box.get()`): the receiver is always a struct, so the built-in arm is dead.
                    builtin = "None"
                return f"({mcall}({t}, {x[2]!r}{''.join(', ' + self.e(a) for a in x[3])}) if isinstance(({t} := {recv}), _Struct) else {builtin})"
            if x[2] not in METHODS:
                raise SystemExit(f"stage0: no function, method or builtin method '{x[2]}' for this call")
            return METHODS[x[2]](self.e(x[1]), [self.e(a) for a in x[3]])
        if k == "call":
            if x[1] not in BUILTINS and not self.visible(x[1], self.cur_file) and any(x[1] in sc for sc in self.scopes):
                # A call through a local of function type. The checker gives no such local the
                # name of a builtin, or of a function or policy that its file can see, so a call
                # of one of those names is never this, whatever a local of another type is called
                # (a local `to_text` used to take over interpolation here too, and a string named
                # like a function was called). Another file's private function is invisible here,
                # so a local may have its name, and the call is the local's.
                return f"u_{x[1]}({', '.join(self.e(a) for a in x[2])})"
            if x[1] == "?":
                return f"_try({self.e(x[2][0])})"
            name = self.top(x[1])
            # a builtin, unless the program has a function of that name this file can mean (`run`)
            fn = ("b_" if name in BUILTINS and name not in self.fn_names else "fn_") + name
            if name in ("print", "println") and len(x[2]) == 1:
                return f"{fn}({self.log_enc(x[2][0])})"
            if name == "write_log_file" and len(x[2]) == 2:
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
            return f"S_{self.top(x[1])}({', '.join('u_' + f + '=' + self.e(v) for f, v in x[2])})"
        if k == "authorize":
            return f"_authorize(pol_{self.top(x[1])}, [{', '.join(self.e(a) for a in x[2])}])"
        raise SystemExit(f"stage0: cannot translate {k}")

    # print() and println() encode every computed part of their argument with escape_log() and
    # leave fixed text as written (the checker's log_encode). Stage 0 has no types, so the parts
    # it cannot tell statically are decided when they are evaluated: LogText and numbers pass,
    # other text is encoded.
    def fixed_text(self, x):
        k = x[0]
        if k == "str": return True
        if k == "cvar": return not getattr(self, "in_closure", 0)
        if k == "var": return self.top(x[1]) in self.const_text and not any(x[1] in s for s in self.scopes)
        if k == "bin" and x[1] == "+": return self.fixed_text(x[2]) and self.fixed_text(x[3])
        return False

    def is_log(self, x):
        k = x[0]
        if k == "lvar" or k == "logwant": return True
        if k == "bin" and x[1] == "+": return self.is_log(x[2]) or self.is_log(x[3])
        if k == "call" and len(x[2]) == 1 and x[1] in BUILTINS and x[1] in ("escape_log", "to_text"):
            return x[1] == "escape_log" or self.is_log(x[2][0])
        return k == "call" and not self.is_local(x[1]) and self.top(x[1]) not in BUILTINS and self.top(x[1]) in LOG_FNS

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
            if tgt[0] == "field":
                # The receiver, then the value, as both backends do (compiler/codegen.cap and
                # nx_assign in compiler/native.cap): Python alone would evaluate the right-hand
                # side of `a.f = e` first.
                receiver = self.fresh()
                self.emit(ind, f"{receiver} = {self.e(tgt[1])}")
                self.emit(ind, f"{receiver}.u_{tgt[2]} = {rhs}")
                return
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
                self.bind_check(ind + 1, cond[1])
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
                        self.bind_check(ind + 1, b)
                self.scoped(ind + 1, body, binds or ())
                first = False
        else:
            raise SystemExit(f"stage0: cannot translate statement {k}")

    def program(self, decls, files=None):
        rens = scope_modules(decls, files) if files is not None else [({}, {}) for _ in decls]
        if files is None:
            files = [None] * len(decls)
        # Stage 0 gives each kind of declaration a Python prefix of its own (S_ struct, fn_
        # function or method, pol_ policy, im_ impl method, u_ constant), so two declarations of
        # different kinds never share a Python name whatever they are called. Two of one kind
        # left with one name would silently become the later one, so that is refused: the
        # compiler has reported the error, or stage 0, which knows no types, cannot tell them
        # apart.
        prefix = {"struct": "S_", "enum": "S_", "fn": "fn_", "policy": "pol_", "impl": "im_", "const": "u_"}
        seen = set()
        for d in decls:
            if d[0] in prefix:
                key = prefix[d[0]] + d[1]
                if key in seen and d[0] == "impl":
                    raise SystemExit(f"stage0: two impls give {d[-1]['owner']} a method '{d[-1]['method']}'; "
                                     "stage 0 dispatches on the receiver alone and cannot tell them apart")
                if key in seen:
                    raise SystemExit(f"stage0: '{d[1]}' is declared more than once")
                seen.add(key)
        # A struct's own method and an impl's method of one name: the compiler calls the first
        # for `x.m()` on the struct and the second through a type parameter's bound. Stage 0
        # sees only the receiver, so it refuses the program rather than run the wrong one.
        structs = {d[1] for d in decls if d[0] == "struct"}
        for d in decls:
            if d[0] == "impl" and "fn_" + d[1] in seen and d[1][:len(d[1]) - len(d[-1]["method"]) - 2] in structs:
                raise SystemExit(f"stage0: '{d[-1]['method']}' is both a method of {d[-1]['owner']} and a method an impl "
                                 "gives it; stage 0 dispatches on the receiver alone and cannot tell them apart")
        self.fn_names = {d[1] for d in decls if d[0] == "fn"}
        self.enums = {d[1] for d in decls if d[0] == "enum"}
        # where each function and policy is declared, under the name it has now
        self.homes = {(d[0], d[1]): (f, d[-1]["export"]) for d, f in zip(decls, files) if d[0] in ("fn", "policy")}
        self.file_rens = {f: ren[0] for ren, f in zip(rens, files)}
        self.methods = {d[1].split("__", 1)[1] for d in decls if d[0] == "fn" and "__" in d[1]}
        self.methods |= {d[-1]["method"] for d in decls if d[0] == "impl"}
        # A parameter or variable of a function type is called in place of a function, policy or
        # builtin of the same name (the call `name(...)` above), so the checker refuses one with
        # such a name, a generic function's included: stage 0 refuses it too, rather than
        # calling the function where the compiled program would have called the variable.
        for name, file, line in FN_VARS:
            held = self.held(name, file)
            if held:
                raise SystemExit(f"{file}:{line}: error[CWE-694]: '{name}' is {held}; a variable of a "
                                 "function type with that name would be called in its place, so choose another name")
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
        # functions declared to return LogText, under the names they have now
        LOG_FNS.clear()
        LOG_FNS.update(d[1] for d in decls if d[0] == "fn" and d[-1].get("log"))
        changed = True
        while changed:          # a constant is fixed text if its value is made of literals and such constants
            changed = False
            for d, ren in zip(decls, rens):
                self.ren, self.iren = ren
                if d[0] == "const" and d[1] not in self.const_text and self.fixed_text(d[2]):
                    self.const_text.add(d[1]); changed = True
        for d, ren, f in zip(decls, rens, files):
            if d[0] in ("fn", "policy", "impl"):
                self.ren, self.iren = ren
                self.cur_file = f
                self.emit(0, f"def {prefix[d[0]]}{d[1]}({', '.join('u_' + p for p in d[2])}):")
                self.fn_body(1, d[3], d[2])
        # After the functions, so constant initialisers may call them. A constant whose value is
        # an integer or Boolean literal has it from the start, as in the compiler's backends:
        # a function called by another constant's initialiser may read it wherever it is declared.
        # A negated integer literal that fits (-1, but not -0x8000000000000000) is one too.
        literal = lambda d: (d[2][0] == "int" or (d[2][0] == "lit" and d[2][1] in ("True", "False"))
                             or (d[2][0] == "neg" and d[2][1][0] == "int" and d[2][1][1] != I64MIN_T))
        for first in (True, False):
            for d, ren, f in zip(decls, rens, files):
                if d[0] == "const" and literal(d) == first:
                    self.ren, self.iren = ren
                    self.cur_file = f
                    self.emit(0, f"u_{d[1]} = {self.e(d[2])}")
        self.ren, self.iren = {}, {}
        self.cur_file = None
        self.emit(0, "if __name__ == '__main__':")
        self.emit(1, "_r = fn_main()")
        self.emit(1, "sys.stdout.flush()")
        self.emit(1, "sys.exit(_r if isinstance(_r, int) else 0)")
        return "\n".join(self.out) + "\n"


# ---- module-scoped private names (compiler/checker.cap, scope_modules) --------------------
# A private top-level name belongs to its file. One declared in more than one file is renamed
# here, in its declaration and (while its file is translated, Gen.top) in its file's references,
# to `0<tag><name>`: no name a program can write starts with a digit, and the tag has a fixed
# length. The tag is the checker's: FNV-1a (64 bits) of the module's normalised path, each byte
# as three decimal digits (stage 0 resolves paths with realpath, so its tags are those of the
# resolved paths). Exported names, `main` and Seachest's names (_in_seachest: the files whose text
# is the pinned text, as file_in_seachest() in the compiler) keep their spelling; a method
# follows its struct. Stage 0 checks nothing else: the compiler reports every error.

def module_tag(path):
    h = 0xcbf29ce484222325
    for ch in _normal_path(path).encode("latin-1", "replace"):
        h = ((h ^ ch) * 1099511628211) & ((1 << 64) - 1)
    return "".join("%03d" % ((h >> (b * 8)) & 255) for b in range(7, -1, -1))


def scope_modules(decls, files):
    """Renames module-scoped declarations in place (decls is updated). The result is, for each
    declaration, two maps for its file: from the top-level names the file wrote to the names
    they have now, and the same for its impl methods (`Type__method`), which are a namespace of
    their own."""
    named = ("struct", "enum", "fn", "policy", "const", "interface")
    tags, by_tag = {}, {}
    for f in files:
        if f not in tags:
            tags[f] = module_tag(f)
            if tags[f] in by_tag:
                raise SystemExit(f"{f}: this module and {by_tag[tags[f]]} have the same identity "
                                 f"(the hashes of their paths collide: {tags[f]}); rename one of the files")
            by_tag[tags[f]] = f
    declaring, impl_declaring = {}, {}
    for d, f in zip(decls, files):
        if d[0] in named:
            declaring.setdefault(d[1], set()).add(f)
        elif d[0] == "impl":
            impl_declaring.setdefault(d[1], set()).add(f)
    rens = {f: {} for f in tags}
    irens = {f: {} for f in tags}
    out = list(decls)
    # everything that is not a method, then methods and impl methods after their structs
    for i, (d, f) in enumerate(zip(decls, files)):
        if d[0] not in named or d[-1]["owner"] is not None:
            continue
        written = d[1]
        if d[-1]["export"] or written in ("main", "self") or _in_seachest(f):
            continue
        # declared privately in several files, or under a builtin's name (`run`), which stays
        # the builtin's in every other file
        if len(declaring[written]) < 2 and written not in BUILTINS:
            continue
        rens[f][written] = "0" + tags[f] + written
        out[i] = (d[0], rens[f][written]) + d[2:]
    for i, (d, f) in enumerate(zip(decls, files)):
        if d[0] not in ("fn", "impl") or d[-1]["owner"] is None:
            continue
        owner = d[-1]["owner"]
        if owner in rens[f]:
            internal = rens[f][owner] + d[1][len(owner):]
            (rens if d[0] == "fn" else irens)[f][d[1]] = internal
        elif d[0] == "impl" and len(impl_declaring[d[1]]) > 1 and not _in_seachest(f):
            # an impl for a type that is not this file's own (`impl Show for int`), written
            # in more than one file: each file's calls find its own (Gen.mcall)
            internal = "0" + tags[f] + d[1]
            irens[f][d[1]] = internal
        else:
            continue
        out[i] = (d[0], internal) + d[2:]
    decls[:] = out
    return [(rens[f], irens[f]) for f in files]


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
    decls, files, queue, loaded = [], [], list(argv[1:]), set()
    budget = {"source_bytes": 0, "tokens": 0, "ast_nodes": 0}
    queue = [(q, q) for q in queue]
    required = []           # (real path, written path, why): files Seachest would run
    while queue:
        given, to_open = queue.pop(0)
        path = os.path.realpath(to_open)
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
        member = _seachest_member(given, src)
        if member:
            SEACHEST_FILES.add(path)
        elif _seachest_claimed(given):
            # The compiler's loader refuses a file that takes Seachest's place (CWE-494).
            raise SystemExit(_pin_refusal(given, "takes the place of a file of Seachest"))
        if member and os.path.basename(given) == "api.cap":
            beside = os.path.join(os.path.dirname(given), "builtins.cap")
            required.append((os.path.realpath(os.path.join(os.path.dirname(path), "builtins.cap")), beside,
                             f"is run by Seachest's {_normal_path(given)}"))
        try:
            parsed = Parser(lex(src, path, budget)).program()
        except RecursionError:
            # Stage 0 parses by recursion; the compiler stops at a nesting depth of 1000.
            raise SystemExit(f"{path}: nesting is too deep [CWE-674]")
        _charge_ast_nodes(parsed, budget, path)
        for declaration in parsed:
            decls.append(declaration)
            files.append(path)
            if declaration[0] == "import" and declaration[1].startswith("std:"):
                name = declaration[1][4:]
                if not _std_name_ok(name):
                    raise SystemExit(f"{path}: a standard-library module name is lowercase "
                                     "letters, digits and '_' [CWE-22]")
                queue.append((os.path.join(stdlib, name + ".cap"),) * 2)
            elif declaration[0] == "import":
                spec = declaration[1]
                if not _import_path_ok(spec):
                    raise SystemExit(
                        f"{path}: import path must be a relative .cap path inside the project "
                        "[CWE-22]"
                    )
                imported = os.path.join(os.path.dirname(path), spec)
                written = os.path.join(os.path.dirname(given), spec)
                queue.append((written, imported))
                if member:
                    required.append((os.path.realpath(imported), written, f"is run by Seachest's {_normal_path(given)}"))
    # As the compiler: a file Seachest would run must be Seachest, and only Seachest may declare
    # a name of the hash builtins' (seachest_builtin_*), wherever the file is (CWE-494).
    for real, written, why in required:
        if real in loaded and real not in SEACHEST_FILES:
            raise SystemExit(_pin_refusal(written, why))
    # Asked of every top-level name as written, private ones included (check_seachest_builtin_targets).
    for d, home in zip(decls, files):
        if d[0] in ("struct", "enum", "fn", "policy", "const", "interface") and d[1] in SEACHEST_BUILTIN_TARGETS and home not in SEACHEST_FILES:
            raise SystemExit(f"{home}: error[CWE-494]: '{d[1]}' is a name of Seachest's hash and password "
                             "builtins (lib/seachest/builtins.cap); only Seachest, as this compiler pins it, may declare it")
    with open(out_path, "w", encoding="latin-1") as f:
        try:
            text = Gen().program(decls, files)
        except RecursionError:
            raise SystemExit(f"{out_path}: nesting is too deep [CWE-674]")
        f.write(text)


if __name__ == "__main__":
    main()
