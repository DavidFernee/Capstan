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
# A policy's name in the generated program: no Capstan identifier begins with a digit, so no
# function, method or other declaration of the program can have it (a function called
# pol_CanEdit once was policy CanEdit's, and authorize CanEdit called that function).
POL = "0pol_"
FN_FILES = {}          # function or policy name -> (its file, whether it is exported)
# Ignored results (decision 5 of 11 December 2026): what each function and method returns, so
# that a call statement dropping a Result or another enum is refused here as the checker refuses
# it (error[CWE-252]). Each entry is a set of (head of the type, whether it is optional, whether
# the head is one of the declaration's type parameters).
FN_RET = {}            # function name -> set of return-type triples
METHOD_RET = {}        # method name -> set of return-type triples, one per declaring struct or impl
# Where else a declaration says LogText (see Parser): a string that meets one of these slots is
# encoded there, and fixed text is taken as written, as the checker's text_meets() arranges.
LOG_PARAMS = {}        # function -> positions of its LogText parameters
LOG_METHODS = {}       # method name -> set of position tuples, one per struct that declares it
LOG_FIELDS = {}        # struct -> names of its LogText fields
LOG_TFIELDS = {}       # generic struct -> {field: index of the type parameter that is its type}
LOG_FIELD_NAMES = set()   # every field name some struct declares as LogText
LOG_ENUMS = {}         # (enum, variant) -> positions of its LogText values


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
    # The same goes for every other slot a declaration types as LogText and that can be found
    # without types: a function's or a method's parameters, a struct's fields (the receiver's
    # class decides at run time), an enum's values, a local or parameter that is a
    # List<LogText>, a Map<LogText> or a function type, and a closure's own parameters and
    # result. Not followed: LogText reached only through an inferred type argument, a
    # collection that is a field or a call result, a method whose name two structs declare
    # with different LogText parameters, and a field of a generic struct assigned after it is
    # built. There computed text is still encoded when it is printed, so the bytes agree; fixed
    # text is encoded there too, which the compiled backends would write as it stands.
    cur_const = frozenset()
    log_vars = frozenset()
    loglist_vars = frozenset()   # locals and parameters declared List<LogText> or Map<LogText>
    logfn_vars = {}              # locals and parameters of a function type that names LogText
    type_params = ()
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
    # The name is returned; ty_elem_log says whether it was List<LogText> or Map<LogText>,
    # ty_fn_log gives the LogText parameter positions of a function type (else None), and
    # ty_fn_ret_log whether that function type returns LogText.
    def parse_type(self):
        name = self.ident()
        elem_log, fn_log, fn_ret_log = False, None, False
        if name == "fn" and self.at("("):
            self.p += 1
            pts = []
            while not self.at(")"):
                pts.append(self.parse_type())
                self.sep(")")
            self.eat(")"); self.arrow()
            fn_ret_log = self.parse_type() == "LogText"
            fn_log = tuple(i for i, t in enumerate(pts) if t == "LogText")
        elif name in GENERIC_WORDS and (name != "Html" or self.at("<")):
            self.eat("<"); inner = self.parse_type(); self.eat(">")
            elem_log = name in ("List", "Map") and inner == "LogText"
        elif self.at("<"):
            self.skip_type_args()
        opt = False
        if self.at("?"):
            self.p += 1
            opt = True
        self.ty_elem_log, self.ty_fn_log, self.ty_fn_ret_log = elem_log, fn_log, fn_ret_log
        self.ty_opt = opt      # whether the type just parsed is optional (`T?`)
        return name

    def note_slot(self, name, ty):
        """A local or parameter `name` was declared with the type just parsed."""
        if ty == "LogText":
            self.log_vars.add(name)
        if self.ty_elem_log:
            self.loglist_vars.add(name)
        if self.ty_fn_log is not None and (self.ty_fn_log or self.ty_fn_ret_log):
            self.logfn_vars[name] = (self.ty_fn_log, self.ty_fn_ret_log)

    # Generics are erased: stage 0 is untyped, so `Box<int>`, `first<int>(...)` and the type
    # parameters of `struct Box<T>` and `T first<T>(...)` are skipped (same rule as the parser).
    def skip_type_args(self):
        tk = self.eat("<")
        if self.at(">"):
            raise SystemExit(f"{tk.file}:{tk.line}: type arguments need at least one type between '<' and '>'")
        names = []
        while not self.at(">"):
            names.append(self.parse_type())
            self.sep(">")
        self.eat(">")
        self.type_args = names

    def skip_type_params(self):
        self.type_params = []
        if self.at("<"):
            self.p += 1
            if self.at(">"):
                tk = self.peek()
                raise SystemExit(f"{tk.file}:{tk.line}: a generic declaration needs at least one type parameter")
            while not self.at(">"):
                self.type_params.append(self.ident())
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
            tk = self.peek()
            exported = tk.kind == "id" and tk.text == "export"
            out.append(self.decl())
            # Every function body records its file, a method's (Type__m, from self.pending) that of
            # its struct or impl, so that a call in it is resolved against the names that file can
            # see. Top-level names are unique in a program, so a name says which file it is from;
            # a method is exported with an exported struct, as in compiler/parser.cap.
            for d in [out[-1]] + self.pending:
                if d[0] == "fn":
                    FN_FILES[d[1]] = (tk.file, exported)
            out += self.pending
            self.pending = []
        return out

    def params(self):
        self.eat("(")
        ps = []
        self.cur_const = set()
        self.log_vars = set()
        self.loglist_vars = set()
        self.logfn_vars = {}
        self.param_log = []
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
            self.fn_var(ty, self.peek())
            ps.append(self.ident())
            if const:
                self.cur_const.add(ps[-1])
            if ty == "LogText":
                self.param_log.append(len(ps) - 1)
            self.note_slot(ps[-1], ty)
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
                mret = (self.parse_type(), self.ty_opt, False)
                mname = self.ident()
                METHOD_RET.setdefault(mname, set()).add(mret)
                ps = self.params()
                # the receiver is the first parameter; a call passes the rest
                LOG_METHODS.setdefault(mname, set()).add(tuple(i - 1 for i in self.param_log if i > 0))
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
                    if self.at(")"):
                        raise SystemExit(f"{self.peek().file}:{self.peek().line}: a variant holds at least one value between '(' and ')'")
                    logs = []
                    while not self.at(")"):
                        if self.parse_type() == "LogText":
                            logs.append(n)
                        self.ident(); n += 1
                        self.sep(")")
                    self.eat(")")
                    if logs:
                        LOG_ENUMS[(name, v)] = tuple(logs)
                variants.append((v, n))
                self.sep("}")
            if not variants:
                tk = self.peek()
                raise SystemExit(f"{tk.file}:{tk.line}: an enum has at least one variant, and {name} has none")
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
            tparams = list(self.type_params)
            self.eat("{")
            fields = []
            while not self.at("}"):
                fty = self.parse_type()
                fopt = self.ty_opt
                fname = self.ident()
                if self.at("("):
                    METHOD_RET.setdefault(fname, set()).add((fty, fopt, fty in tparams))
                    if fty == "LogText":
                        self.next_ret_log = True
                    ps = ["self"] + self.params()
                    LOG_METHODS.setdefault(fname, set()).add(tuple(self.param_log))
                    self.pending.append(("fn", f"{name}__{fname}", ps, self.block()))
                    continue
                if fty == "LogText":
                    LOG_FIELDS.setdefault(name, set()).add(fname)
                    LOG_FIELD_NAMES.add(fname)
                elif fty in tparams:
                    LOG_TFIELDS.setdefault(name, {})[fname] = tparams.index(fty)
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
            return ("fn", POL + name, ps, self.block())
        if self.at("protected"):
            self.p += 1
            self.eat("("); self.ident(); self.eat(")")
        rt = self.parse_type()
        rt_opt = self.ty_opt
        name = self.ident()
        self.skip_type_params()
        FN_RET.setdefault(name, set()).add((rt, rt_opt, rt in self.type_params))
        if rt == "LogText":
            LOG_FNS.add(name)
            self.next_ret_log = True
        ps = self.params()
        if self.param_log:
            LOG_PARAMS[name] = tuple(self.param_log)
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
            ty_opt = self.ty_opt
            self.fn_var(ty, self.peek())
            name = self.ident()
            ty_slot = (self.ty_elem_log, self.ty_fn_log, self.ty_fn_ret_log)
            self.eat("=")
            e = self.expr()
            self.eat(end)
            self.ty_elem_log, self.ty_fn_log, self.ty_fn_ret_log = ty_slot
            self.note_slot(name, ty)
            if ty == "LogText":
                e = ("logwant", e)
            # The declared type's head and whether it is optional, for the ignored-results rule.
            return ("decl", name, e, ty, ty_opt)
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
            elif e[0] == "index" and e[1][0] == "var" and e[1][1] in self.loglist_vars and op in ("=", "+="):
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
                    a = self.args()
                    if e[0] == "var" and e[1] in self.loglist_vars and name in ("push", "insert", "set") and a:
                        a[-1] = ("logwant", a[-1])
                    e = ("method", e, name, a)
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
                self.eat("(")
                if name == "List" and not self.at(")"):
                    # new List<T>(n, v): n elements, each v (the size first).
                    n = self.expr(); self.eat(","); v = self.expr(); self.eat(")")
                    return ("newlist", n, v)
                self.eat(")")
                return ("lit", "[]" if name == "List" else "{}")
            targs = []
            if self.at("<"):
                self.skip_type_args()
                targs = self.type_args
            self.eat("{")
            inits = []
            while not self.at("}"):
                f = self.ident()
                self.eat(":")
                inits.append((f, self.expr()))
                self.sep("}")
            self.eat("}")
            return ("new", name, inits, tuple(i for i, t in enumerate(targs) if t == "LogText"))
        if self.at("|") or self.at("||"):
            params = []
            clo_log = set()
            if self.at("||"):
                self.p += 1
            else:
                self.p += 1
                while not self.at("|"):
                    pty = self.parse_type()
                    self.fn_var(pty, self.peek())
                    params.append(self.ident())
                    if pty == "LogText":
                        clo_log.add(params[-1])
                    self.sep("|")
                self.eat("|")
            # A closure is its own function: its returns meet its own return type, and its
            # LogText parameters are LogText in its body only.
            outer_log, self.log_vars = self.log_vars, set(self.log_vars) | clo_log
            outer_ret, self.ret_log = self.ret_log, False
            if self.at("-") and self.at(">", 1):
                self.arrow()
                self.ret_log = self.parse_type() == "LogText"
            if self.at("{"):
                body = self.block()
            else:
                body = [("return", self.expr())]
            self.ret_log = outer_ret
            self.log_vars = outer_log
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
                a = self.args()
                if tk.text in self.logfn_vars:
                    pos, ret = self.logfn_vars[tk.text]
                    a = [("logwant", v) if i in pos else v for i, v in enumerate(a)]
                    if ret:
                        return ("logwant", ("call", tk.text, a))
                return ("call", tk.text, a)
            return ("cvar" if tk.text in self.cur_const else "lvar" if tk.text in self.log_vars else "var", tk.text)
        raise SystemExit(f"{tk.file}:{tk.line}: unexpected {tk.text!r}")


BUILTINS = {
    "print", "println", "int_to_str", "char_str", "read_line",
    "args", "exit", "join", "assert", "validate_ident", "validate_int", "escape_c",
    "escape_html", "escape_log", "trust", "taint", "sql_query", "run", "secret_env",
    "secret_eq", "hash", "hash_verify", "hash_password", "verify_password", "needs_rehash", "os_random_bytes", "seachest_fail_closed", "seachest_process_flags", "seachest_code_block", "seachest_code_digest", "seachest_clock_ns", "seachest_jitter_steps",
    "escape_csv", "c_ident", "c_digits", "c_string", "validate_path", "validate_name", "path_join", "path_text", "validate_range", "to_text",
    "bytes", "bytes_of_text", "bytes_of_list", "byte_buffer", "text_of_bytes",
    "wrapping_add", "wrapping_sub", "wrapping_mul", "wrapping_shl", "read_bytes", "flush", "escape_json", "taint_char",
    "destroy", "html_lit", "url", "host_stdout", "stdout_write", "host_env", "env_get",
    "host_start_directory", "host_temp_directory", "host_arg_directory", "host_arg_parent", "arg_name", "host_close", "dir_sub", "dir_read", "dir_write", "dir_create", "dir_make", "dir_remove", "dir_write_html", "dir_write_log", "dir_write_csv", "dir_write_json", "dir_write_c", "json_text", "file_bytes", "path_name", "path_parent", "dir_remove_dir", "dir_write_png", "dir_write_bin", "dir_write_asm", "dir_write_cap", "dir_write_exec", "arg_write", "arg_write_c", "dir_list", "dir_error",
}

PRELUDE = r'''
import sys, re, hashlib, os, stat, codecs
sys.setrecursionlimit(200000)
I64MIN, I64MAX = -(1 << 63), (1 << 63) - 1
def _panic(msg, cwe):
    sys.stderr.write("runtime check failed: %s [%s prevented]\n" % (msg, cwe)); sys.exit(101)
def _new_list_filled(n, v):
    # The limit on n is 2^44, as in the C and native runtimes (CAP_LIST_FILL_MAX). Stage 0
    # has no heap limit of its own (E.2): a size within the limit that Python cannot hold
    # stops with CWE-400, as the compiled program stops at its heap limit.
    if n < 0 or n > (1 << 44): _panic("list size in new List<T>(n, v) is negative or exceeds the limit on one list", "CWE-789")
    try:
        return [v] * n
    except MemoryError:
        _panic("memory limit exceeded (raise it with CAPSTAN_MAX_HEAP)", "CWE-400")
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
    return v if isinstance(v, _Log) or v is None else b_escape_log(v)
def _aslog(v):
    # A value the checker has made LogText: its computed parts are encoded already.
    return v if isinstance(v, _Log) or not isinstance(v, str) else _Log(v)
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
    if isinstance(s, str):
        if i < 0 or i >= len(s): _panic("string index out of bounds", "CWE-125")
        return ord(s[i])
    # Bytes (Python bytes) or ByteBuffer
    if i < 0 or i >= len(s): _panic(("ByteBuffer" if isinstance(s, _ByteBuffer) else "Bytes") + " index out of bounds", "CWE-125")
    return s.b[i] if isinstance(s, _ByteBuffer) else s[i]
def _slice(s, a, b):
    if a < 0 or b < a or b > len(s): _panic(("string" if isinstance(s, str) else "Bytes") + " slice out of bounds", "CWE-125")
    return s[a:b]
# Bytes is Python bytes: packed, immutable, and not a str, so nothing that takes text takes it.
# ByteBuffer wraps a bytearray; push() is translated to .append(v) and set() to [i] = v.
_BYTES_MAX = 1 << 30
class _ByteBuffer:
    __slots__ = ("b",)
    def __init__(self): self.b = bytearray()
    def __len__(self): return len(self.b)
    def append(self, v):
        if v < 0 or v > 255: _panic("byte value outside 0..255", "CWE-704")
        if len(self.b) >= _BYTES_MAX: _panic("ByteBuffer length exceeds 2^30 bytes", "CWE-789")
        self.b.append(v)
    def __setitem__(self, i, v):
        if i < 0 or i >= len(self.b): _panic("ByteBuffer index out of bounds", "CWE-787")
        if v < 0 or v > 255: _panic("byte value outside 0..255", "CWE-704")
        self.b[i] = v
def _bb_append(buf, data):
    if len(data) > _BYTES_MAX - len(buf.b): _panic("ByteBuffer length exceeds 2^30 bytes", "CWE-789")
    buf.b += data
def _bb_freeze(buf):
    out = bytes(buf.b)
    buf.b = bytearray()
    return out
def b_bytes(s): return s.encode("latin-1")
def b_bytes_of_text(s): return s.encode("latin-1")
def b_bytes_of_list(l):
    if len(l) > _BYTES_MAX: _panic("bytes_of_list() list longer than 2^30", "CWE-789")
    if any(v < 0 or v > 255 for v in l): return None
    return bytes(l)
def b_byte_buffer(capacity):
    if capacity < 0 or capacity > _BYTES_MAX: _panic("byte_buffer() capacity outside 0..2^30", "CWE-789")
    return _ByteBuffer()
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
def _kept(v, where):
    # Ignored results (decision 5 of 11 December 2026): stage 0 could not tell from the
    # declarations whether this statement's call returns an enum, so it checks the value.
    # It stops before the statement's value could be dropped, as reject tests' expect-stage0 say.
    if isinstance(v, _Enum):
        _panic(where + ": the result is an enum and is ignored; match on it", "CWE-252")
    return v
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
    _logf = frozenset()    # the names of the struct's LogText fields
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
_HE_FS_FORMAT_MISMATCH = -25   # a typed write to a name of another format (S2)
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
# tests/fs/fs_names.py only, in a copy it writes with True: every directory may fold as Linux's
# utf8 casefolding does and cannot be listed, and the U+00AD probe fails as an I/O error would
# (the C runtime's CAP_FS_TEST_PROBE_FAIL). False here.
_FS_TEST_PROBE_FAIL = False
def _fs_may_fold(dirfd):
    # cap_fs_may_fold: 0 if the directory compares names by bytes; 1 if it may match another
    # spelling by rules not known here (listed, or refused); 2 if it may fold as Linux's utf8
    # casefolding does (listed where it can be, otherwise the Unicode rule); 3 if it may fold ASCII
    # case, xfs ascii-ci (listed where it can be, otherwise probed). As in the C runtime.
    if _FS_TEST_PROBE_FAIL: return 2
    if not sys.platform.startswith("linux"): return 1
    import ctypes, fcntl, array
    buf = ctypes.create_string_buffer(256)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.fstatfs(dirfd, buf) != 0: return 1
    t = int.from_bytes(buf.raw[:8], "little") & 0xFFFFFFFF
    if t in (0x9123683E, 0x9FA0, 0x62656572, 0x858458F6): return 0
    if t == 0x58465342:
        # xfs: the file system's ascii-ci flag (XFS_IOC_FSGEOMETRY_V1, flags at 92, DIRV2CI 0x1000).
        try: rfd = os.open(b".", _FS_DIR, dir_fd=dirfd)
        except OSError: return 3
        try:
            geom = bytearray(112)
            fcntl.ioctl(rfd, 0x80705864, geom, True)
        except OSError: return 3
        finally: os.close(rfd)
        return 3 if int.from_bytes(geom[92:96], "little") & 0x1000 else 0
    if t in (0xEF53, 0xF2F52010, 0x01021994, 0x794C7630):
        try: rfd = os.open(b".", _FS_DIR, dir_fd=dirfd)
        except OSError: return 2
        try:
            flags = array.array("i", [0])
            fcntl.ioctl(rfd, 0x80086601, flags, True)
        except OSError as e:
            import errno as E
            return 0 if e.errno in (E.ENOTTY, E.EOPNOTSUPP, E.EINVAL) else 2
        finally: os.close(rfd)
        return 2 if flags[0] & 0x40000000 else 0
    return 1
def _fs_ino(dirfd, name):
    # cap_fs_ino: the inode name reaches in dirfd (not through a link); None if nothing answers to
    # it (ENOENT, and only that); -1 if the lookup failed otherwise, which proves nothing.
    if _FS_TEST_PROBE_FAIL and b"\xc2\xad" in name: return -1
    try: return os.stat(name, dir_fd=dirfd, follow_symlinks=False).st_ino
    except FileNotFoundError: return None
    except OSError: return -1
def _fs_probe_misses(dirfd, probe, ino):
    # not cap_fs_probe_hits: the probe finds nothing, or another object (rv22 L2).
    got = _fs_ino(dirfd, probe)
    return got != ino and got != -1
def _fs_exact(dirfd, name, ino):
    # cap_fs_exact: True if name, which reached the object with inode ino in dirfd (None: nothing
    # yet), is the entry stored with exactly those bytes, or if nothing answers to it. Where the
    # directory cannot be listed, only a name that is provably exact (the C runtime says why).
    k = _fs_may_fold(dirfd)
    if k == 0: return True
    if ino is None:
        ino = _fs_ino(dirfd, name)
        if ino == -1: return False
        if ino is None: return True
    if len(name) > 255: return False
    try: lfd = None if _FS_TEST_PROBE_FAIL else os.open(b".", _FS_DIR, dir_fd=dirfd)
    except OSError: lfd = None
    if lfd is not None:
        try:
            with os.scandir(lfd) as it:
                return any(os.fsencode(ent.name) == name and ent.inode() == ino for ent in it)
        except OSError: return False
        finally: os.close(lfd)
    if k == 1: return False
    if k == 3:
        at = next((i for i, c in enumerate(name) if 0x61 <= (c | 0x20) <= 0x7A), None)
        if at is None:
            at = next((i for i, c in enumerate(name) if (0xC0 <= c <= 0xDE and c != 0xD7) or (0xE0 <= c <= 0xFE and c != 0xF7)), None)
        if at is None: return True
        return _fs_probe_misses(dirfd, name[:at] + bytes([name[at] ^ 0x20]) + name[at + 1:], ino)
    probe = _fs_fold_probe(name, False)
    if probe is not None: return _fs_probe_misses(dirfd, probe, ino)
    soft = _fs_fold_probe(name, True)
    if soft is None or not _fs_probe_misses(dirfd, soft, ino): return False
    return _fs_sole_spelling(name)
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
# Preopened directories (decision 18): cap_preopens_init in runtime/capstan_rt.h, the same
# decisions. No issuer opens a path from the command line; the launcher passes descriptors in
# CAPSTAN_PREOPENS (PID:DIGEST;I:K:F,...), read once here, before main, and then removed.
def _fs_siphash13(data):
    M = (1 << 64) - 1
    v = [0x736f6d6570736575, 0x646f72616e646f6d, 0x6c7967656e657261, 0x7465646279746573]
    def rotl(x, b): return ((x << b) | (x >> (64 - b))) & M
    def rounds(n):
        for _ in range(n):
            v[0] = (v[0] + v[1]) & M; v[1] = rotl(v[1], 13); v[1] ^= v[0]; v[0] = rotl(v[0], 32)
            v[2] = (v[2] + v[3]) & M; v[3] = rotl(v[3], 16); v[3] ^= v[2]
            v[0] = (v[0] + v[3]) & M; v[3] = rotl(v[3], 21); v[3] ^= v[0]
            v[2] = (v[2] + v[1]) & M; v[1] = rotl(v[1], 17); v[1] ^= v[2]; v[2] = rotl(v[2], 32)
    full = len(data) - len(data) % 8
    for i in range(0, full, 8):
        m = int.from_bytes(data[i:i + 8], "little")
        v[3] ^= m; rounds(1); v[0] ^= m
    m = ((len(data) & 0xFF) << 56) | int.from_bytes(data[full:], "little")
    v[3] ^= m; rounds(1); v[0] ^= m
    v[2] ^= 0xFF; rounds(3)
    return v[0] ^ v[1] ^ v[2] ^ v[3]
def _fs_preopens_parse(v):
    args = [os.fsencode(a) for a in sys.argv[1:]]
    def number(x): return int(x) if 0 < len(x) <= 9 and all("0" <= c <= "9" for c in x) else -1
    if not 0 < len(v) <= 65536 or ";" not in v: return []
    head, _, body = v.partition(";")
    pid, _, digest = head.partition(":")
    if number(pid) != os.getpid(): return []
    want = "%016x" % _fs_siphash13(b"".join(str(len(a)).encode() + b":" + a for a in args))
    if digest != want or body == "": return []
    tab = {}
    for entry in body.split(","):
        part = entry.split(":")
        if len(part) != 3 or part[1] not in ("d", "p"): return []
        pos, fd = number(part[0]), number(part[2])
        if pos < 0 or fd < 3 or pos >= len(args) or (pos, part[1]) in tab: return []
        try:
            if not stat.S_ISDIR(os.fstat(fd).st_mode): return []
        except OSError: return []
        tab[(pos, part[1])] = fd
    if len(set(tab.values())) > 1024: return []
    for fd in tab.values():
        try: os.set_inheritable(fd, False)
        except OSError: return []
    return tab
_FS_PREOPENS = {}
if "CAPSTAN_PREOPENS" in os.environ:
    _FS_PREOPENS = _fs_preopens_parse(os.environ["CAPSTAN_PREOPENS"]) or {}
    del os.environ["CAPSTAN_PREOPENS"]
def _fs_issue_preopen(i, kind, bits):
    if not _FS_OK or bits <= 0 or _fs_arg(i) is None: return None
    src = _FS_PREOPENS.get((i, kind))
    if src is None: return None
    try:
        if not stat.S_ISDIR(os.fstat(src).st_mode): return None
        return _fs_issue(os.dup(src), bits)
    except OSError: return None
def b_host_arg_directory(i, rights):
    return _fs_issue_preopen(i, "d", _fs_rights(rights))
def b_host_arg_parent(i, rights):
    a = _fs_arg(i)
    if a is None or _fs_arg_cut(a) < 0: return None
    return _fs_issue_preopen(i, "p", _fs_rights(rights))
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
    if isinstance(h, _Env): h.closed = True; return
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
def _fs_place_new(pdir, tmp, name):
    # cap_fs_place_new: give the temporary tmp in pdir the name name, which must not exist, never
    # replacing: renameat2(RENAME_NOREPLACE) on Linux, renameatx_np(RENAME_EXCL) on macOS; where
    # the file system lacks it, a hard link; where it has no hard links, refused (EOPNOTSUPP). tmp
    # is gone on return. Raises OSError.
    import ctypes, errno as E
    e = E.ENOSYS
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        p, q = os.fsencode(tmp), os.fsencode(name)
        if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
            if libc.renameat2(pdir, p, pdir, q, 1) == 0: return
            e = ctypes.get_errno()
        elif sys.platform == "darwin" and hasattr(libc, "renameatx_np"):
            if libc.renameatx_np(pdir, p, pdir, q, 0x4) == 0: return
            e = ctypes.get_errno()
        if e in (E.EINVAL, E.ENOSYS, E.EOPNOTSUPP):
            try:
                os.link(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir, follow_symlinks=False)
                e = 0
            except OSError as x:
                e = E.EOPNOTSUPP if x.errno in (E.EPERM, E.EOPNOTSUPP, E.ENOSYS) else x.errno
            except NotImplementedError: e = E.EOPNOTSUPP
    finally:
        try: os.unlink(tmp, dir_fd=pdir)
        except OSError: pass
    if e: raise OSError(e, "place")
def _fs_replace(pdir, tmp, name, may_create):
    # cap_fs_replace: tmp in place of the regular file name without ever creating name (Linux
    # renameat2 RENAME_EXCHANGE, macOS renameatx_np RENAME_SWAP); the same decisions as the C
    # runtime. Returns 0 or a host error; tmp is gone on return.
    import ctypes, errno as E
    e = E.ENOSYS
    swap = None
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        p, q = os.fsencode(tmp), os.fsencode(name)
        if sys.platform.startswith("linux") and hasattr(libc, "renameat2"):
            swap = lambda: libc.renameat2(pdir, p, pdir, q, 2)
        elif sys.platform == "darwin" and hasattr(libc, "renameatx_np"):
            swap = lambda: libc.renameatx_np(pdir, p, pdir, q, 0x2)
    except OSError: pass
    def drop():
        try: os.unlink(tmp, dir_fd=pdir)
        except OSError: pass
    # The temporary name is removed only while it holds this write's file (device and inode
    # taken before the exchange) or the regular file it replaced (as the C runtime).
    try: mine = os.stat(tmp, dir_fd=pdir, follow_symlinks=False)
    except OSError as x: drop(); return _fs_errno(x)
    if swap is not None:
        if swap() == 0:
            try: old = os.stat(tmp, dir_fd=pdir, follow_symlinks=False)
            except OSError: return 0          # the new content is in place
            if stat.S_ISREG(old.st_mode) and old.st_nlink == 1:
                drop(); return 0
            back = swap()
            try: now = os.stat(tmp, dir_fd=pdir, follow_symlinks=False)
            except OSError: now = None
            if back == 0 and now is not None and (now.st_dev, now.st_ino) == (mine.st_dev, mine.st_ino):
                drop(); return _HE_FS_NOT_REGULAR
            return _HE_PLATFORM            # both names left as they are
        e = ctypes.get_errno()
    if e == E.ENOENT:
        if not may_create:
            drop(); return _HE_FS_DENIED
        try: _fs_place_new(pdir, tmp, name); return 0
        except OSError as x: return _fs_errno(x)
    if e in (E.EINVAL, E.ENOSYS, E.EOPNOTSUPP, getattr(E, "ENOTSUP", E.EOPNOTSUPP)):
        if not may_create:
            drop(); return _HE_UNSUPPORTED
        try: os.rename(tmp, name, src_dir_fd=pdir, dst_dir_fd=pdir); return 0
        except OSError as x: drop(); return _fs_errno(x)
    drop()
    return _fs_errno(OSError(e, os.strerror(e)))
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
        # A file that was there is replaced by an exchange that never creates it; a new one is
        # placed by a rename that never replaces.
        if existed:
            rep = _fs_replace(pdir, tmp, name, bool(d.rights & 4))
            if rep: return _dir_fail(d, rep)
        else:
            try: _fs_place_new(pdir, tmp, name)
            except OSError as e: return _dir_fail(d, _fs_errno(e))
        try: os.fsync(pdir)
        except OSError as e: return _dir_fail(d, _fs_errno(e))   # fsync's own error
        d.err = 0
        return 0
    finally: os.close(pdir)
def _fs_ext_fits(rel, exts):
    # cap_fs_ext_fits: the last name has exactly one '.', followed by ASCII that is, without ASCII
    # case, one of exts; "!" is a name with no '.' (S2, rv27).
    last = rel.rsplit("/", 1)[-1]
    if exts == "!": return "." not in last
    if last.count(".") != 1: return False
    ext = last.rsplit(".", 1)[1]
    if any(ord(c) >= 0x80 for c in ext): return False
    return "".join(chr(ord(c) + 32) if "A" <= c <= "Z" else c for c in ext) in exts.split()
def _dir_write_as(d, rel, data, exts):
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not _fs_ext_fits(rel, exts): return _dir_fail(d, _HE_FS_FORMAT_MISMATCH)
    return b_dir_write(d, rel, data)
def b_dir_write_html(d, rel, data): return _dir_write_as(d, rel, data, "html htm")
def b_dir_write_log(d, rel, data): return _dir_write_as(d, rel, data, "log txt")
def b_dir_write_csv(d, rel, data): return _dir_write_as(d, rel, data, "csv")
def b_dir_write_json(d, rel, data): return _dir_write_as(d, rel, data, "json")
def b_dir_write_c(d, rel, data): return _dir_write_as(d, rel, data, "c h")
def b_dir_write_png(d, rel, data): return _dir_write_as(d, rel, data, "png")
def b_dir_write_bin(d, rel, data): return _dir_write_as(d, rel, data, "bin elf")
def b_dir_write_asm(d, rel, data): return _dir_write_as(d, rel, data, "s")
def b_dir_write_cap(d, rel, data): return _dir_write_as(d, rel, data, "cap")
def b_dir_write_exec(d, rel, data): return _dir_write_as(d, rel, data, "!")
def b_arg_write(i, data):
    # cap_arg_write: Bytes to the file the operator named as argument i.
    d = b_host_arg_parent(i, "write,create")
    n = b_arg_name(i)
    if d is None or n is None:
        if d is not None: b_host_close(d)
        return _HE_INVALID_ARGUMENT
    r = b_dir_write(d, n, data)
    b_host_close(d)
    return r
def b_arg_write_c(i, data):
    # cap_arg_write_c: CSource to the file the operator named, whose last extension is .c or .h.
    n = b_arg_name(i)
    if n is None: return _HE_INVALID_ARGUMENT
    if not (len(n) >= 2 and n[-2] == "." and n[-1] in "cChH"): return _HE_FS_FORMAT_MISMATCH
    return b_arg_write(i, data)
def b_json_text(t): return t
def b_file_bytes(t): return t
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
        # A rename that never replaces: the content is complete before the name appears.
        try: _fs_place_new(pdir, tmp, name)
        except OSError as e: return _dir_fail(d, _fs_errno(e))
        try: os.fsync(pdir)
        except OSError as e: return _dir_fail(d, _fs_errno(e))   # fsync's own error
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
def b_dir_remove_dir(d, rel):
    # cap_dir_remove_dir: the empty directory rel beneath d, never recursive.
    if _dir_live(d): return _dir_fail(d, _HE_INVALID_CAPABILITY)
    if not d.rights & 2: return _dir_fail(d, _HE_FS_DENIED)
    if not _fs_components_ok(rel, False): return _dir_fail(d, _HE_INVALID_ARGUMENT)
    try: pdir, name = _dir_open_parent(d, rel)
    except OSError as e: return _dir_fail(d, _fs_errno(e))
    try:
        exact = _fs_exact_last(pdir, name)
        if exact: return _dir_fail(d, exact)
        try:
            if not stat.S_ISDIR(_dir_lstat(pdir, name).st_mode): return _dir_fail(d, _HE_FS_NOT_REGULAR)
            os.rmdir(name, dir_fd=pdir)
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
# A status outside 0..255 is a failed run-time check (CWE-681): the environment would see only
# its low 8 bits, so 256 would report success. The same holds for the value main returns.
def b_exit(c):
    if not 0 <= c <= 255: _panic("exit status outside 0..255", "CWE-681")
    sys.stdout.flush(); sys.exit(c)
def _main_status(r):
    if not isinstance(r, int): return 0
    if not 0 <= r <= 255: _panic("main returned an exit status outside 0..255", "CWE-681")
    return r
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
# CSource constructors (docs/proposals/CSOURCE-V0.1.md): one C token each, or a stop.
_C_NAME = re.compile(r"[A-Za-z0-9_]+\Z")
def b_c_ident(prefix, name):
    if name == "": _panic("c_ident() name is empty", "CWE-94")
    if not _C_NAME.match(name): _panic("c_ident() name has a byte outside [A-Za-z0-9_]", "CWE-94")
    return prefix + name
def b_c_digits(v):
    if v < 0: _panic("c_digits() of a negative number", "CWE-94")
    return str(v)
def b_c_string(t):
    # one string literal, quotes included, from any bytes: escaping and quoting in one place;
    # a slash after a star and a star after a slash go in octal, so no comment ends or starts;
    # so does an apostrophe, which C23 and C++14 read as a digit separator after a number
    o = ['"']
    prev = ""
    for ch in t:
        c = ord(ch)
        if ch == "\\" or ch == '"' or ch == "?": o.append("\\" + ch)
        elif 32 <= c < 127 and ch != "'" and not (ch == "/" and prev == "*") and not (ch == "*" and prev == "/"): o.append(ch)
        else: o.append("\\%d%d%d" % (c >> 6, (c >> 3) & 7, c & 7))
        prev = ch
    o.append('"')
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
def b_text_of_bytes(b):
    # the text of bytes that are well-formed UTF-8 with no NUL; none otherwise (cap_text_of_bytes)
    i = 0
    while i < len(b):
        if b[i] == 0: return None
        if b[i] < 0x80: i += 1; continue
        n, _cp = _utf8_seq(b, i)
        if n == 0: return None
        i += n
    return bytes(b).decode("latin-1")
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
def _argnat(v):
    # a number in a value position of run() must not be negative (cap_arg_nat; decision S3a);
    # the checker lets nothing else be computed there, so anything else is fixed text
    if isinstance(v, int) and not isinstance(v, bool):
        if v < 0: _panic("run() argument number is negative", "CWE-88")
        return str(v)
    return b_to_text(v)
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
_UCD_ALLOWED = "AAAgAAB+AAChAACkAACoAACsAACuAACzAAC1AAC1AAC3AAC+AADAAAG/AAHBAAK5AAK7AAMNAAMPAAN3AAN6AAN/AAOEAAOKAAOMAAOMAAOOAAOhAAOjAAUvAAUxAAVWAAVZAAWIAAWKAAWKAAWNAAWPAAWRAAXHAAXQAAXqAAXvAAX0AAYGAAYbAAYdAAbcAAbeAAcNAAcQAAdKAAdNAAexAAfAAAf6AAf9AAgtAAgwAAg+AAhAAAhbAAheAAheAAhgAAhqAAhwAAiOAAiYAAjhAAjjAAmDAAmFAAmMAAmPAAmQAAmTAAmoAAmqAAmwAAmyAAmyAAm2AAm5AAm8AAnEAAnHAAnIAAnLAAnOAAnXAAnXAAncAAndAAnfAAnjAAnmAAn+AAoBAAoDAAoFAAoKAAoPAAoQAAoTAAooAAoqAAowAAoyAAozAAo1AAo2AAo4AAo5AAo8AAo8AAo+AApCAApHAApIAApLAApNAApRAApRAApZAApcAApeAApeAApmAAp2AAqBAAqDAAqFAAqNAAqPAAqRAAqTAAqoAAqqAAqwAAqyAAqzAAq1AAq5AAq8AArFAArHAArJAArLAArNAArQAArQAArgAArjAArmAArxAAr5AAr/AAsBAAsDAAsFAAsMAAsPAAsQAAsTAAsoAAsqAAswAAsyAAszAAs1AAs5AAs8AAtEAAtHAAtIAAtLAAtNAAtVAAtXAAtcAAtdAAtfAAtjAAtmAAt3AAuCAAuDAAuFAAuKAAuOAAuQAAuSAAuVAAuZAAuaAAucAAucAAueAAufAAujAAukAAuoAAuqAAuuAAu5AAu+AAvCAAvGAAvIAAvKAAvNAAvQAAvQAAvXAAvXAAvmAAv6AAwAAAwMAAwOAAwQAAwSAAwoAAwqAAw5AAw8AAxEAAxGAAxIAAxKAAxNAAxVAAxWAAxYAAxaAAxdAAxdAAxgAAxjAAxmAAxvAAx3AAyMAAyOAAyQAAySAAyoAAyqAAyzAAy1AAy5AAy8AAzEAAzGAAzIAAzKAAzNAAzVAAzWAAzdAAzeAAzgAAzjAAzmAAzvAAzxAAzzAA0AAA0MAA0OAA0QAA0SAA1EAA1GAA1IAA1KAA1PAA1UAA1jAA1mAA1/AA2BAA2DAA2FAA2WAA2aAA2xAA2zAA27AA29AA29AA3AAA3GAA3KAA3KAA3PAA3UAA3WAA3WAA3YAA3fAA3mAA3vAA3yAA30AA4BAA46AA4/AA5bAA6BAA6CAA6EAA6EAA6GAA6KAA6MAA6jAA6lAA6lAA6nAA69AA7AAA7EAA7GAA7GAA7IAA7OAA7QAA7ZAA7cAA7fAA8AAA9HAA9JAA9sAA9xAA+XAA+ZAA+8AA++AA/MAA/OAA/aABAAABDFABDHABDHABDNABDNABDQABJIABJKABJNABJQABJWABJYABJYABJaABJdABJgABKIABKKABKNABKQABKwABKyABK1ABK4ABK+ABLAABLAABLCABLFABLIABLWABLYABMQABMSABMVABMYABNaABNdABN8ABOAABOZABOgABP1ABP4ABP9ABQAABZ/ABaBABacABagABb4ABcAABcVABcfABc2ABdAABdTABdgABdsABduABdwABdyABdzABeAABfdABfgABfpABfwABf5ABgAABgNABgPABgZABggABh4ABiAABiqABiwABj1ABkAABkeABkgABkrABkwABk7ABlAABlAABlEABltABlwABl0ABmAABmrABmwABnJABnQABnaABneABobABoeABpeABpgABp8ABp/ABqJABqQABqZABqgABqtABqwABrOABsAABtMABtQABt+ABuAABvzABv8ABw3ABw7ABxJABxNAByIAByQABy6ABy9ABzHABzQABz6AB0AAB8VAB8YAB8dAB8gAB9FAB9IAB9NAB9QAB9XAB9ZAB9ZAB9bAB9bAB9dAB9dAB9fAB99AB+AAB+0AB+2AB/EAB/GAB/TAB/WAB/bAB/dAB/vAB/yAB/0AB/2AB/+ACAQACAnACAwACA7ACA9ACBDACBFACBeACBwACBxACB0ACCOACCQACCcACCgACCoACCqACDAACDQACDwACEAACGLACGWACGnACGpACIUACIYACIeACIgACIiACIkACI1ACI3ACMBACMDACMoACMrACQmACRAACRKACRgACWrACWtACWxACWzACW5ACW7ACW7ACW9ACXDACXFACXKACXMACXXACXaACY5ACY9ACY/ACZBACZBACZDACZfACZhACZiACZkACZkACZnACZpACZsACdXACdZACtzACt2ACuVACuXACzzACz5AC0lAC0nAC0nAC0tAC0tAC0wAC1nAC1vAC1wAC1/AC2WAC2gAC2mAC2oAC2uAC2wAC22AC24AC2+AC3AAC3GAC3IAC3OAC3QAC3WAC3YAC3eAC3gAC5dAC6AAC6ZAC6bAC7zAC8AAC/VAC/wAC//ADABADAHADAKADAcADAfADA/ADBBADCWADCZADD/ADEFADEvADExADGOADGQADHjADHvADIeADIgAKSMAKSQAKTGAKTQAKYrAKZAAKb3AKcAAKfKAKfQAKfRAKfTAKfTAKfVAKfZAKfyAKgsAKgwAKg5AKhAAKh3AKiAAKjFAKjOAKjZAKjgAKlTAKlfAKl8AKmAAKnNAKnPAKnZAKneAKn+AKoAAKo2AKpAAKpNAKpQAKpZAKpcAKrCAKrbAKr2AKsBAKsGAKsJAKsOAKsRAKsWAKsgAKsmAKsoAKsuAKswAKtrAKtwAKvtAKvwAKv5AKwAANejANewANfGANfLANf7APkAAPptAPpwAPrZAPsAAPsGAPsTAPsXAPsdAPs2APs4APs8APs+APs+APtAAPtBAPtDAPtEAPtGAPvCAPvTAP2PAP2SAP3HAP3PAP3PAP3wAP4ZAP4gAP5SAP5UAP5mAP5oAP5rAP5wAP50AP52AP78AP8BAP8BAP8DAP8JAP8LAP8NAP8QAP8ZAP8bAP8bAP8dAP8dAP8gAP87AP89AP9bAP9dAP++AP/CAP/HAP/KAP/PAP/SAP/XAP/aAP/cAP/gAP/mAP/oAP/uAP/8AP/9AQAAAQALAQANAQAmAQAoAQA6AQA8AQA9AQA/AQBNAQBQAQBdAQCAAQD6AQEAAQECAQEHAQEzAQE3AQGOAQGQAQGcAQGgAQGgAQHQAQH9AQKAAQKcAQKgAQLQAQLgAQL7AQMAAQMjAQMtAQNKAQNQAQN6AQOAAQOdAQOfAQPDAQPIAQPVAQQAAQSdAQSgAQSpAQSwAQTTAQTYAQT7AQUAAQUnAQUwAQVjAQVvAQV6AQV8AQWKAQWMAQWSAQWUAQWVAQWXAQWhAQWjAQWxAQWzAQW5AQW7AQW8AQYAAQc2AQdAAQdVAQdgAQdnAQeAAQeFAQeHAQewAQeyAQe6AQgAAQgFAQgIAQgIAQgKAQg1AQg3AQg4AQg8AQg8AQg/AQhVAQhXAQieAQinAQivAQjgAQjyAQj0AQj1AQj7AQkbAQkfAQk5AQk/AQk/AQmAAQm3AQm8AQnPAQnSAQoDAQoFAQoGAQoMAQoTAQoVAQoXAQoZAQo1AQo4AQo6AQo/AQpIAQpQAQpYAQpgAQqfAQrAAQrmAQrrAQr2AQsAAQs1AQs5AQtVAQtYAQtyAQt4AQuRAQuZAQucAQupAQuvAQwAAQxIAQyAAQyyAQzAAQzyAQz6AQ0nAQ0wAQ05AQ5gAQ5+AQ6AAQ6pAQ6rAQ6tAQ6wAQ6xAQ79AQ8nAQ8wAQ9ZAQ9wAQ+JAQ+wAQ/LAQ/gAQ/2ARAAARBNARBSARB1ARB/ARC8ARC+ARDCARDQARDoARDwARD5AREAARE0ARE2ARFHARFQARF2ARGAARHfARHhARH0ARIAARIRARITARJBARKAARKGARKIARKIARKKARKNARKPARKdARKfARKpARKwARLqARLwARL5ARMAARMDARMFARMMARMPARMQARMTARMoARMqARMwARMyARMzARM1ARM5ARM7ARNEARNHARNIARNLARNNARNQARNQARNXARNXARNdARNjARNmARNsARNwARN0ARQAARRbARRdARRhARSAARTHARTQARTZARWAARW1ARW4ARXdARYAARZEARZQARZZARZgARZsARaAARa5ARbAARbJARcAARcaARcdARcrARcwARdGARgAARg7ARigARjyARj/ARkGARkJARkJARkMARkTARkVARkWARkYARk1ARk3ARk4ARk7ARlGARlQARlZARmgARmnARmqARnXARnaARnkARoAARpHARpQARqiARqwARr4ARsAARsJARwAARwIARwKARw2ARw4ARxFARxQARxsARxwARyPARySARynARypARy2AR0AAR0GAR0IAR0JAR0LAR02AR06AR06AR08AR09AR0/AR1HAR1QAR1ZAR1gAR1lAR1nAR1oAR1qAR2OAR2QAR2RAR2TAR2YAR2gAR2pAR7gAR74AR8AAR8QAR8SAR86AR8+AR9ZAR+wAR+wAR/AAR/xAR//ASOZASQAASRuASRwASR0ASSAASVDAS+QAS/yATAAATQvATRAATRVAUQAAUZGAWgAAWo4AWpAAWpeAWpgAWppAWpuAWq+AWrAAWrJAWrQAWrtAWrwAWr1AWsAAWtFAWtQAWtZAWtbAWthAWtjAWt3AWt9AWuPAW5AAW6aAW8AAW9KAW9PAW+HAW+PAW+fAW/gAW/kAW/wAW/xAXAAAYf3AYgAAYzVAY0AAY0IAa/wAa/zAa/1Aa/7Aa/9Aa/+AbAAAbEiAbEyAbEyAbFQAbFSAbFVAbFVAbFkAbFnAbFwAbL7AbwAAbxqAbxwAbx8AbyAAbyIAbyQAbyZAbycAbyfAc8AAc8tAc8wAc9GAc9QAc/DAdAAAdD1AdEAAdEmAdEpAdFyAdF7AdHqAdIAAdJFAdLAAdLTAdLgAdLzAdMAAdNWAdNgAdN4AdQAAdRUAdRWAdScAdSeAdSfAdSiAdSiAdSlAdSmAdSpAdSsAdSuAdS5AdS7AdS7AdS9AdTDAdTFAdUFAdUHAdUKAdUNAdUUAdUWAdUcAdUeAdU5AdU7AdU+AdVAAdVEAdVGAdVGAdVKAdVQAdVSAdalAdaoAdfLAdfOAdqLAdqbAdqfAdqhAdqvAd8AAd8eAd8lAd8qAeAAAeAGAeAIAeAYAeAbAeAhAeAjAeAkAeAmAeAqAeAwAeBtAeCPAeCPAeEAAeEsAeEwAeE9AeFAAeFJAeFOAeFPAeKQAeKuAeLAAeL5AeL/AeL/AeTQAeT5AefgAefmAefoAefrAeftAefuAefwAef+AegAAejEAejHAejWAekAAelLAelQAelZAeleAelfAexxAey0Ae0BAe09Ae4AAe4DAe4FAe4fAe4hAe4iAe4kAe4kAe4nAe4nAe4pAe4yAe40Ae43Ae45Ae45Ae47Ae47Ae5CAe5CAe5HAe5HAe5JAe5JAe5LAe5LAe5NAe5PAe5RAe5SAe5UAe5UAe5XAe5XAe5ZAe5ZAe5bAe5bAe5dAe5dAe5fAe5fAe5hAe5iAe5kAe5kAe5nAe5qAe5sAe5yAe50Ae53Ae55Ae58Ae5+Ae5+Ae6AAe6JAe6LAe6bAe6hAe6jAe6lAe6pAe6rAe67Ae7wAe7xAfAAAfArAfAwAfCTAfCgAfCuAfCxAfC/AfDBAfDPAfDRAfD1AfEAAfGtAfHmAfICAfIQAfI7AfJAAfJIAfJQAfJRAfJgAfJlAfMAAfbXAfbcAfbsAfbwAfb8AfcAAfd2Afd7AffZAffgAffrAffwAffwAfgAAfgLAfgQAfhHAfhQAfhZAfhgAfiHAfiQAfitAfiwAfixAfkAAfpTAfpgAfptAfpwAfp8AfqAAfqIAfqQAfq9Afq/AfrFAfrOAfrbAfrgAfroAfrwAfr4AfsAAfuSAfuUAfvKAfvwAfv5AgAAAqbfAqcAArc5ArdAArgdArggAs6hAs6wAuvgAuvwAu5dAvgAAvodAwAAAxNKAxNQAyOvDgEADgHv"
_UCD_CCC = "AAMAAAMUDmAAMVAAMVDoAAMWAAMZDcAAMaAAMaDoAAMbAAMbDYAAMcAAMgDcAAMhAAMiDKAAMjAAMmDcAAMnAAMoDKAAMpAAMzDcAAM0AAM4ABAAM5AAM8DcAAM9AANEDmAANFAANFDwAANGAANGDmAANHAANJDcAANKAANMDmAANNAANODcAANQAANSDmAANTAANWDcAANXAANXDmAANYAANYDoAANZAANaDcAANbAANbDmAANcAANcDpAANdAANeDqAANfAANfDpAANgAANhDqAANiAANiDpAANjAANvDmAASDAASHDmAAWRAAWRDcAAWSAAWVDmAAWWAAWWDcAAWXAAWZDmAAWaAAWaDeAAWbAAWbDcAAWcAAWhDmAAWiAAWnDcAAWoAAWpDmAAWqAAWqDcAAWrAAWsDmAAWtAAWtDeAAWuAAWuDkAAWvAAWvDmAAWwAAWwAKAAWxAAWxALAAWyAAWyAMAAWzAAWzANAAW0AAW0AOAAW1AAW1APAAW2AAW2AQAAW3AAW3ARAAW4AAW4ASAAW5AAW6ATAAW7AAW7AUAAW8AAW8AVAAW9AAW9AWAAW/AAW/AXAAXBAAXBAYAAXCAAXCAZAAXEAAXEDmAAXFAAXFDcAAXHAAXHASAAYQAAYXDmAAYYAAYYAeAAYZAAYZAfAAYaAAYaAgAAZLAAZLAbAAZMAAZMAcAAZNAAZNAdAAZOAAZOAeAAZPAAZPAfAAZQAAZQAgAAZRAAZRAhAAZSAAZSAiAAZTAAZUDmAAZVAAZWDcAAZXAAZbDmAAZcAAZcDcAAZdAAZeDmAAZfAAZfDcAAZwAAZwAjAAbWAAbcDmAAbfAAbiDmAAbjAAbjDcAAbkAAbkDmAAbnAAboDmAAbqAAbqDcAAbrAAbsDmAAbtAAbtDcAAcRAAcRAkAAcwAAcwDmAAcxAAcxDcAAcyAAczDmAAc0AAc0DcAAc1AAc2DmAAc3AAc5DcAAc6AAc6DmAAc7AAc8DcAAc9AAc9DmAAc+AAc+DcAAc/AAdBDmAAdCAAdCDcAAdDAAdDDmAAdEAAdEDcAAdFAAdFDmAAdGAAdGDcAAdHAAdHDmAAdIAAdIDcAAdJAAdKDmAAfrAAfxDmAAfyAAfyDcAAfzAAfzDmAAf9AAf9DcAAgWAAgZDmAAgbAAgjDmAAglAAgnDmAAgpAAgtDmAAhZAAhbDcAAiYAAiYDmAAiZAAibDcAAicAAifDmAAjKAAjODmAAjPAAjTDcAAjUAAjhDmAAjjAAjjDcAAjkAAjlDmAAjmAAjmDcAAjnAAjoDmAAjpAAjpDcAAjqAAjsDmAAjtAAjvDcAAjwAAjwAbAAjxAAjxAcAAjyAAjyAdAAjzAAj1DmAAj2AAj2DcAAj3AAj4DmAAj5AAj6DcAAj7AAj/DmAAk8AAk8AHAAlNAAlNAJAAlRAAlRDmAAlSAAlSDcAAlTAAlUDmAAm8AAm8AHAAnNAAnNAJAAn+AAn+DmAAo8AAo8AHAApNAApNAJAAq8AAq8AHAArNAArNAJAAs8AAs8AHAAtNAAtNAJAAvNAAvNAJAAw8AAw8AHAAxNAAxNAJAAxVAAxVBUAAxWAAxWBbAAy8AAy8AHAAzNAAzNAJAA07AA08AJAA1NAA1NAJAA3KAA3KAJAA44AA45BnAA46AA46AJAA5IAA5LBrAA64AA65B2AA66AA66AJAA7IAA7LB6AA8YAA8ZDcAA81AA81DcAA83AA83DcAA85AA85DYAA9xAA9xCBAA9yAA9yCCAA90AA90CEAA96AA99CCAA+AAA+ACCAA+CAA+DDmAA+EAA+EAJAA+GAA+HDmAA/GAA/GDcABA3ABA3AHABA5ABA6AJABCNABCNDcABNdABNfDmABcUABcVAJABc0ABc0AJABfSABfSAJABfdABfdDmABipABipDkABk5ABk5DeABk6ABk6DmABk7ABk7DcABoXABoXDmABoYABoYDcABpgABpgAJABp1ABp8DmABp/ABp/DcABqwABq0DmABq1ABq6DcABq7ABq8DmABq9ABq9DcABq/ABrADcABrBABrCDmABrDABrEDcABrFABrJDmABrKABrKDcABrLABrODmABs0ABs0AHABtEABtEAJABtrABtrDmABtsABtsDcABttABtzDmABuqABurAJABvmABvmAHABvyABvzAJABw3ABw3AHABzQABzSDmABzUABzUABABzVABzZDcABzaABzbDmABzcABzfDcABzgABzgDmABziABzoABABztABztDcABz0ABz0DmABz4ABz5DmAB3AAB3BDmAB3CAB3CDcAB3DAB3JDmAB3KAB3KDcAB3LAB3MDmAB3NAB3NDqAB3OAB3ODWAB3PAB3PDcAB3QAB3QDKAB3RAB31DmAB32AB32DoAB33AB34DkAB35AB35DcAB36AB36DaAB37AB37DmAB38AB38DpAB39AB39DcAB3+AB3+DmAB3/AB3/DcACDQACDRDmACDSACDTABACDUACDXDmACDYACDaABACDbACDcDmACDhACDhDmACDlACDmABACDnACDnDmACDoACDoDcACDpACDpDmACDqACDrABACDsACDvDcACDwACDwDmACzvACzxDmAC1/AC1/AJAC3gAC3/DmADAqADAqDaADArADArDkADAsADAsDoADAtADAtDeADAuADAvDgADCZADCaAIAKZvAKZvDmAKZ0AKZ9DmAKaeAKafDmAKbwAKbxDmAKgGAKgGAJAKgsAKgsAJAKjEAKjEAJAKjgAKjxDmAKkrAKktDcAKlTAKlTAJAKmzAKmzAHAKnAAKnAAJAKqwAKqwDmAKqyAKqzDmAKq0AKq0DcAKq3AKq4DmAKq+AKq/DmAKrBAKrBDmAKr2AKr2AJAKvtAKvtAJAPseAPseAaAP4gAP4mDmAP4nAP4tDcAP4uAP4vDmAQH9AQH9DcAQLgAQLgDcAQN2AQN6DmAQoNAQoNDcAQoPAQoPDmAQo4AQo4DmAQo5AQo5ABAQo6AQo6DcAQo/AQo/AJAQrlAQrlDmAQrmAQrmDcAQ0kAQ0nDmAQ6rAQ6sDmAQ79AQ7/DcAQ9GAQ9HDcAQ9IAQ9KDmAQ9LAQ9LDcAQ9MAQ9MDmAQ9NAQ9QDcAQ+CAQ+CDmAQ+DAQ+DDcAQ+EAQ+EDmAQ+FAQ+FDcARBGARBGAJARBwARBwAJARB/ARB/AJARC5ARC5AJARC6ARC6AHAREAARECDmAREzARE0AJARFzARFzAHARHAARHAAJARHKARHKAHARI1ARI1AJARI2ARI2AHARLpARLpAHARLqARLqAJARM7ARM8AHARNNARNNAJARNmARNsDmARNwARN0DmARRCARRCAJARRGARRGAHARReARReDmARTCARTCAJARTDARTDAHARW/ARW/AJARXAARXAAHARY/ARY/AJARa2ARa2AJARa3ARa3AHARcrARcrAJARg5ARg5AJARg6ARg6AHARk9ARk+AJARlDARlDAHARngARngAJARo0ARo0AJARpHARpHAJARqZARqZAJARw/ARw/AJAR1CAR1CAHAR1EAR1FAJAR2XAR2XAJAR9BAR9CAJAWrwAWr0ABAWswAWs2DmAW/wAW/xAGAbyeAbyeABAdFlAdFmDYAdFnAdFpABAdFtAdFtDiAdFuAdFyDYAdF7AdGCDcAdGFAdGJDmAdGKAdGLDcAdGqAdGtDmAdJCAdJEDmAeAAAeAGDmAeAIAeAYDmAeAbAeAhDmAeAjAeAkDmAeAmAeAqDmAeCPAeCPDmAeEwAeE2DmAeKuAeKuDmAeLsAeLvDmAeTsAeTtDoAeTuAeTuDcAeTvAeTvDmAejQAejWDcAelEAelJDmAelKAelKAH"
_UCD_DECOMP = "AADAAABBAAMAAADBAABBAAMBAADCAABBAAMCAADDAABBAAMDAADEAABBAAMIAADFAABBAAMKAADHAABDAAMnAADIAABFAAMAAADJAABFAAMBAADKAABFAAMCAADLAABFAAMIAADMAABJAAMAAADNAABJAAMBAADOAABJAAMCAADPAABJAAMIAADRAABOAAMDAADSAABPAAMAAADTAABPAAMBAADUAABPAAMCAADVAABPAAMDAADWAABPAAMIAADZAABVAAMAAADaAABVAAMBAADbAABVAAMCAADcAABVAAMIAADdAABZAAMBAADgAABhAAMAAADhAABhAAMBAADiAABhAAMCAADjAABhAAMDAADkAABhAAMIAADlAABhAAMKAADnAABjAAMnAADoAABlAAMAAADpAABlAAMBAADqAABlAAMCAADrAABlAAMIAADsAABpAAMAAADtAABpAAMBAADuAABpAAMCAADvAABpAAMIAADxAABuAAMDAADyAABvAAMAAADzAABvAAMBAAD0AABvAAMCAAD1AABvAAMDAAD2AABvAAMIAAD5AAB1AAMAAAD6AAB1AAMBAAD7AAB1AAMCAAD8AAB1AAMIAAD9AAB5AAMBAAD/AAB5AAMIAAEAAABBAAMEAAEBAABhAAMEAAECAABBAAMGAAEDAABhAAMGAAEEAABBAAMoAAEFAABhAAMoAAEGAABDAAMBAAEHAABjAAMBAAEIAABDAAMCAAEJAABjAAMCAAEKAABDAAMHAAELAABjAAMHAAEMAABDAAMMAAENAABjAAMMAAEOAABEAAMMAAEPAABkAAMMAAESAABFAAMEAAETAABlAAMEAAEUAABFAAMGAAEVAABlAAMGAAEWAABFAAMHAAEXAABlAAMHAAEYAABFAAMoAAEZAABlAAMoAAEaAABFAAMMAAEbAABlAAMMAAEcAABHAAMCAAEdAABnAAMCAAEeAABHAAMGAAEfAABnAAMGAAEgAABHAAMHAAEhAABnAAMHAAEiAABHAAMnAAEjAABnAAMnAAEkAABIAAMCAAElAABoAAMCAAEoAABJAAMDAAEpAABpAAMDAAEqAABJAAMEAAErAABpAAMEAAEsAABJAAMGAAEtAABpAAMGAAEuAABJAAMoAAEvAABpAAMoAAEwAABJAAMHAAE0AABKAAMCAAE1AABqAAMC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ACIEACIDAAM4ACIJACIIAAM4ACIMACILAAM4ACIkACIjAAM4ACImACIlAAM4ACJBACI8AAM4ACJEACJDAAM4ACJHACJFAAM4ACJJACJIAAM4ACJgAAA9AAM4ACJiACJhAAM4ACJtACJNAAM4ACJuAAA8AAM4ACJvAAA+AAM4ACJwACJkAAM4ACJxACJlAAM4ACJ0ACJyAAM4ACJ1ACJzAAM4ACJ4ACJ2AAM4ACJ5ACJ3AAM4ACKAACJ6AAM4ACKBACJ7AAM4ACKEACKCAAM4ACKFACKDAAM4ACKIACKGAAM4ACKJACKHAAM4ACKsACKiAAM4ACKtACKoAAM4ACKuACKpAAM4ACKvACKrAAM4ACLgACJ8AAM4ACLhACJ9AAM4ACLiACKRAAM4ACLjACKSAAM4ACLqACKyAAM4ACLrACKzAAM4ACLsACK0AAM4ACLtACK1AAM4ACMpADAIAAAAACMqADAJAAAAACrcACrdAAM4ADBMADBLADCZADBOADBNADCZADBQADBPADCZADBSADBRADCZADBUADBTADCZADBWADBVADCZADBYADBXADCZADBaADBZADCZADBcADBbADCZADBeADBdADCZADBgADBfADCZADBiADBhADCZADBlADBkADCZADBnADBmADCZADBpADBoADCZADBwADBvADCZADBxADBvADCaADBzADByADCZADB0ADByADCaADB2ADB1ADCZADB3ADB1ADCaADB5ADB4ADCZADB6ADB4ADCaADB8ADB7ADCZADB9ADB7ADCaADCUADBGADCZADCeADCdADCZADCsADCrADCZADCuADCtADCZADCwADCvADCZADCyADCxADCZADC0ADCzADCZADC2ADC1ADCZADC4ADC3ADCZADC6ADC5ADCZADC8ADC7ADCZADC+ADC9ADCZADDAADC/ADCZADDCADDBADCZADDFADDEADCZADDHADDGADCZADDJADDIADCZADDQADDPADCZADDRADDPADCaADDTADDSADCZADDUADDSADCaADDWADDVADCZADDXADDVADCaADDZADDYADCZADDaADDYADCaADDcADDbADCZADDdADDbADCaADD0ADCmADCZADD3ADDvADCZADD4ADDwADCZADD5ADDxADCZADD6ADDyADCZADD+ADD9ADCZAPkAAIxIAAAAAPkBAGb0AAAAAPkCAI7KAAAAAPkDAIzIAAAAAPkEAG7RAAAAAPkFAE4yAAAAAPkGAFPlAAAAAPkHAJ+cAAAAAPkIAJ+cAAAAAPkJAFlRAAAAAPkKAJHRAAAAAPkLAFWHAAAAAPkMAFlIAAAAAPkNAGH2AAAAAPkOAHZpAAAAAPkPAH+FAAAAAPkQAIY/AAAAAPkRAIe6AAAAAPkSAIj4AAAAAPkTAJCPAAAAAPkUAGoCAAAAAPkVAG0bAAAAAPkWAHDZAAAAAPkXAHPeAAAAAPkYAIQ9AAAAAPkZAJFqAAAAAPkaAJnxAAAAAPkbAE6CAAAAAPkcAFN1AAAAAPkdAGsEAAAAAPkeAHIbAAAAAPkfAIYtAAAAAPkgAJ4eAAAAAPkhAF1QAAAAAPkiAG/rAAAAAPkjAIXNAAAAAPkkAIlkAAAAAPklAGLJAAAAAPkmAIHYAAAAAPknAIgfAAAAAPkoAF7KAAAAAPkpAGcXAAAAAPkqAG1qAAAAAPkrAHL8AAAAAPksAJDOAAAAAPktAE+GAAAAAPkuAFG3AAAAAPkvAFLeAAAAAPkwAGTEAAAAAPkxAGrTAAAAAPkyAHIQAAAAAPkzAHbnAAAAAPk0AIABAAAAAPk1AIYGAAAAAPk2AIZcAAAAAPk3AI3vAAAAAPk4AJcyAAAAAPk5AJtvAAAAAPk6AJ36AAAAAPk7AHiMAAAAAPk8AHl/AAAAAPk9AH2gAAAAAPk+AIPJAAAAAPk/AJMEAAAAAPlAAJ5/AAAAAPlBAIrWAAAAAPlCAFjfAAAAAPlDAF8EAAAAAPlEAHxgAAAAAPlFAIB+AAAAAPlGAHJiAAAAAPlHAHjKAAAAAPlIAIzCAAAAAPlJAJb3AAAAAPlKAFjYAAAAAPlLAFxiAAAAAPlMAGoTAAAAAPlNAG3aAAAAAPlOAG8PAAAAAPlPAH0vAAAAAPlQAH43AAAAAPlRAJZLAAAAAPlSAFLSAAAAAPlTAICLAAAAAPlUAFHcAAAAAPlVAFHMAAAAAPlWAHocAAAAAPlXAH2+AAAAAPlYAIPxAAAAAPlZAJZ1AAAAAPlaAIuAAAAAAPlbAGLPAAAAAPlcAGoCAAAAAPldAIr+AAAAAPleAE45AAAAAPlfAFvnAAAAAPlgAGASAAAAAPlhAHOHAAAAAPliAHVwAAAAAPljAFMXAAAAAPlkAHj7AAAAAPllAE+/AAAAAPlmAF+pAAAAAPlnAE4NAAAAAPloAGzMAAAAAPlpAGV4AAAAAPlqAH0iAAAAAPlrAFPDAAAAAPlsAFheAAAAAPltAHcBAAAAAPluAIRJAAAAAPlvAIqqAAAAAPlwAGu6AAAAAPlxAI+wAAAAAPlyAGyIAAAAAPlzAGL+AAAAAPl0AILlAAAAAPl1AGOgAAAAAPl2AHVlAAAAAPl3AE6uAAAAAPl4AFFpAAAAAPl5AFHJAAAAAPl6AGiBAAAAAPl7AHznAAAAAPl8AIJvAAAAAPl9AIrSAAAAAPl+AJHPAAAAAPl/AFL1AAAAAPmAAFRCAAAAAPmBAFlzAAAAAPmCAF7sAAAAAPmDAGXFAAAAAPmEAG/+AAAAAPmFAHkqAAAAAPmGAJWtAAAAAPmHAJpqAAAAAPmIAJ6XAAAAAPmJAJ7OAAAAAPmKAFKbAAAAAPmLAGbGAAAAAPmMAGt3AAAAAPmNAI9iAAAAAPmOAF50AAAAAPmPAGGQAAAAAPmQAGIAAAAAAPmRAGSaAAAAAPmSAG8jAAAAAPmTAHFJAAAAAPmUAHSJAAAAAPmVAHnKAAAAAPmWAH30AAAAAPmXAIBvAAAAAPmYAI8mAAAAAPmZAITuAAAAAPmaAJAjAAAAAPmbAJNKAAAAAPmcAFIXAAAAAPmdAFKjAAAAAPmeAFS9AAAAAPmfAHDIAAAAAPmgAIjCAAAAAPmhAIqqAAAAAPmiAF7JAAAAAPmjAF/1AAAAAPmkAGN7AAAAAPmlAGuuAAAAAPmmAHw+AAAAAPmnAHN1AAAAAPmoAE7kAAAAAPmpAFb5AAAAAPmqAFvnAAAAAPmrAF26AAAAAPmsAGAcAAAAAPmtAHOyAAAAAPmuAHRpAAAAAPmvAH+aAAAAAPmwAIBGAAAAAPmxAJI0AAAAAPmyAJb2AAAAAPmzAJdIAAAAAPm0AJgYAAAAAPm1AE+LAAAAAPm2AHmuAAAAAPm3AJG0AAAAAPm4AJa4AAAAAPm5AGDhAAAAAPm6AE6GAAAAAPm7AFDaAAAAAPm8AFvuAAAAAPm9AFw/AAAAAPm+AGWZAAAAAPm/AGoCAAAAAPnAAHHOAAAAAPnBAHZCAAAAAPnCAIT8AAAAAPnDAJB8AAAAAPnEAJ+NAAAAAPnFAGaIAAAAAPnGAJYuAAAAAPnHAFKJAAAAAPnIAGd7AAAAAPnJAGfzAAAAAPnKAG1BAAAAAPnLAG6cAAAAAPnMAHQJAAAAAPnNAHVZAAAAAPnOAHhrAAAAAPnPAH0QAAAAAPnQAJheAAAAAPnRAFFtAAAAAPnSAGIuAAAAAPnTAJZ4AAAAAPnUAFArAAAAAPnVAF0ZAAAAAPnWAG3qAAAAAPnXAI8qAAAAAPnYAF+LAAAAAPnZAGFEAAAAAPnaAGgXAAAAAPnbAHOHAAAAAPncAJaGAAAAAPndAFIpAAAAAPneAFQPAAAAAPnfAFxlAAAAAPngAGYTAAAAAPnhAGdOAAAAAPniAGioAAAAAPnjAGzlAAAAAPnkAHQGAAAAAPnlAHXiAAAAAPnmAH95AAAAAPnnAIjPAAAAAPnoAIjhAAAAAPnpAJHMAAAAAPnqAJbiAAAAAPnrAFM/AAAAAPnsAG66AAAAAPntAFQdAAAAAPnuAHHQAAAAAPnvAHSYAAAAAPnwAIX6AAAAAPnxAJajAAAAAPnyAJxXAAAAAPnzAJ6fAAAAAPn0AGeXAAAAAPn1AG3LAAAAAPn2AIHoAAAAAPn3AHrLAAAAAPn4AHsgAAAAAPn5AHySAAAAAPn6AHLAAAAAAPn7AHCZAAAAAPn8AItYAAAAAPn9AE7AAAAAAPn+AIM2AAAAAPn/AFI6AAAAAPoAAFIHAAAAAPoBAF6mAAAAAPoCAGLTAAAAAPoDAHzWAAAAAPoEAFuFAAAAAPoFAG0eAAAAAPoGAGa0AAAAAPoHAI87AAAAAPoIAIhMAAAAAPoJAJZNAAAAAPoKAImLAAAAAPoLAF7TAAAAAPoMAFFAAAAAAPoNAFXAAAAAAPoQAFhaAAAAAPoSAGZ0AAAAAPoVAFHeAAAAAPoWAHMqAAAAAPoXAHbKAAAAAPoYAHk8AAAAAPoZAHleAAAAAPoaAHllAAAAAPobAHmPAAAAAPocAJdWAAAAAPodAHy+AAAAAPoeAH+9AAAAAPogAIYSAAAAAPoiAIr4AAAAAPolAJA4AAAAAPomAJD9AAAAAPoqAJjvAAAAAPorAJj8AAAAAPosAJkoAAAAAPotAJ20AAAAAPouAJDeAAAAAPovAJa3AAAAAPowAE+uAAAAAPoxAFDnAAAAAPoyAFFNAAAAAPozAFLJAAAAAPo0AFLkAAAAAPo1AFNRAAAAAPo2AFWdAAAAAPo3AFYGAAAAAPo4AFZoAAAAAPo5AFhAAAAAAPo6AFioAAAAAPo7AFxkAAAAAPo8AFxuAAAAAPo9AGCUAAAAAPo+AGFoAAAAAPo/AGGOAAAAAPpAAGHyAAAAAPpBAGVPAAAAAPpCAGXiAAAAAPpDAGaRAAAAAPpEAGiFAAAAAPpFAG13AAAAAPpGAG4aAAAAAPpHAG8iAAAAAPpIAHFuAAAAAPpJAHIrAAAAAPpKAHQiAAAAAPpLAHiRAAAAAPpMAHk+AAAAAPpNAHlJAAAAAPpOAHlIAAAAAPpPAHlQAAAAAPpQAHlWAAAAAPpRAHldAAAAAPpSAHmNAAAAAPpTAHmOAAAAAPpUAHpAAAAAAPpVAHqBAAAAAPpWAHvAAAAAAPpXAH30AAAAAPpYAH4JAAAAAPpZAH5BAAAAAPpaAH9yAAAAAPpbAIAFAAAAAPpcAIHtAAAAAPpdAIJ5AAAAAPpeAIJ5AAAAAPpfAIRXAAAAAPpgAIkQAAAAAPphAImWAAAAAPpiAIsBAAAAAPpjAIs5AAAAAPpkAIzTAAAAAPplAI0IAAAAAPpmAI+2AAAAAPpnAJA4AAAAAPpoAJbjAAAAAPppAJf/AAAAAPpqAJg7AAAAAPprAGB1AAAAAPpsAkLuAAAAAPptAIIYAAAAAPpwAE4mAAAAAPpxAFG1AAAAAPpyAFFoAAAAAPpzAE+AAAAAAPp0AFFFAAAAAPp1AFGAAAAAAPp2AFLHAAAAAPp3AFL6AAAAAPp4AFWdAAAAAPp5AFVVAAAAAPp6AFWZAAAAAPp7AFXiAAAAAPp8AFhaAAAAAPp9AFizAAAAAPp+AFlEAAAAAPp/AFlUAAAAAPqAAFpiAAAAAPqBAFsoAAAAAPqCAF7SAAAAAPqDAF7ZAAAAAPqEAF9pAAAAAPqFAF+tAAAAAPqGAGDYAAAAAPqHAGFOAAAAAPqIAGEIAAAAAPqJAGGOAAAAAPqKAGFgAAAAAPqLAGHyAAAAAPqMAGI0AAAAAPqNAGPEAAAAAPqOAGQcAAAAAPqPAGRSAAAAAPqQAGVWAAAAAPqRAGZ0AAAAAPqSAGcXAAAAAPqTAGcbAAAAAPqUAGdWAAAAAPqVAGt5AAAAAPqWAGu6AAAAAPqXAG1BAAAAAPqYAG7bAAAAAPqZAG7LAAAAAPqaAG8iAAAAAPqbAHAeAAAAAPqcAHFuAAAAAPqdAHenAAAAAPqeAHI1AAAAAPqfAHKvAAAAAPqgAHMqAAAAAPqhAHRxAAAAAPqiAHUGAAAAAPqjAHU7AAAAAPqkAHYdAAAAAPqlAHYfAAAAAPqmAHbKAAAAAPqnAHbbAAAAAPqoAHb0AAAAAPqpAHdKAAAAAPqqAHdAAAAAAPqrAHjMAAAAAPqsAHqxAAAAAPqtAHvAAAAAAPquAHx7AAAAAPqvAH1bAAAAAPqwAH30AAAAAPqxAH8+AAAAAPqyAIAFAAAAAPqzAINSAAAAAPq0AIPvAAAAAPq1AId5AAAAAPq2AIlBAAAAAPq3AImGAAAAAPq4AImWAAAAAPq5AIq/AAAAAPq6AIr4AAAAAPq7AIrLAAAAAPq8AIsBAAAAAPq9AIr+AAAAAPq+AIrtAAAAAPq/AIs5AAAAAPrAAIuKAAAAAPrBAI0IAAAAAPrCAI84AAAAAPrDAJByAAAAAPrEAJGZAAAAAPrFAJJ2AAAAAPrGAJZ8AAAAAPrHAJbjAAAAAPrIAJdWAAAAAPrJAJfbAAAAAPrKAJf/AAAAAPrLAJgLAAAAAPrMAJg7AAAAAPrNAJsSAAAAAPrOAJ+cAAAAAPrPAihKAAAAAPrQAihEAAAAAPrRAjPVAAAAAPrSADudAAAAAPrTAEAYAAAAAPrUAEA5AAAAAPrVAlJJAAAAAPrWAlzQAAAAAPrXAn7TAAAAAPrYAJ9DAAAAAPrZAJ+OAAAAAPsdAAXZAAW0APsfAAXyAAW3APsqAAXpAAXBAPsrAAXpAAXCAPssAPtJAAXBAPstAPtJAAXCAPsuAAXQAAW3APsvAAXQAAW4APswAAXQAAW8APsxAAXRAAW8APsyAAXSAAW8APszAAXTAAW8APs0AAXUAAW8APs1AAXVAAW8APs2AAXWAAW8APs4AAXYAAW8APs5AAXZAAW8APs6AAXaAAW8APs7AAXbAAW8APs8AAXcAAW8APs+AAXeAAW8APtAAAXgAAW8APtBAAXhAAW8APtDAAXjAAW8APtEAAXkAAW8APtGAAXmAAW8APtHAAXnAAW8APtIAAXoAAW8APtJAAXpAAW8APtKAAXqAAW8APtLAAXVAAW5APtMAAXRAAW/APtNAAXbAAW/APtOAAXkAAW/ARCaARCZARC6ARCcARCbARC6ARCrARClARC6AREuARExAREnAREvAREyAREnARNLARNHARM+ARNMARNHARNXARS7ARS5ARS6ARS8ARS5ARSwARS+ARS5ARS9ARW6ARW4ARWvARW7ARW5ARWvARk4ARk1ARkwAdFeAdFXAdFlAdFfAdFYAdFlAdFgAdFfAdFuAdFhAdFfAdFvAdFiAdFfAdFwAdFjAdFfAdFxAdFkAdFfAdFyAdG7AdG5AdFlAdG8AdG6AdFlAdG9AdG7AdFuAdG+AdG8AdFuAdG/AdG7AdFvAdHAAdG8AdFvAvgAAE49AAAAAvgBAE44AAAAAvgCAE5BAAAAAvgDAgEiAAAAAvgEAE9gAAAAAvgFAE+uAAAAAvgGAE+7AAAAAvgHAFACAAAAAvgIAFB6AAAAAvgJAFCZAAAAAvgKAFDnAAAAAvgLAFDPAAAAAvgMADSeAAAAAvgNAgY6AAAAAvgOAFFNAAAAAvgPAFFUAAAAAvgQAFFkAAAAAvgRAFF3AAAAAvgSAgUcAAAAAvgTADS5AAAAAvgUAFFnAAAAAvgVAFGNAAAAAvgWAgVLAAAAAvgXAFGXAAAAAvgYAFGkAAAAAvgZAE7MAAAAAvgaAFGsAAAAAvgbAFG1AAAAAvgcApHfAAAAAvgdAFH1AAAAAvgeAFIDAAAAAvgfADTfAAAAAvggAFI7AAAAAvghAFJGAAAAAvgiAFJyAAAAAvgjAFJ3AAAAAvgkADUVAAAAAvglAFLHAAAAAvgmAFLJAAAAAvgnAFLkAAAAAvgoAFL6AAAAAvgpAFMFAAAAAvgqAFMGAAAAAvgrAFMXAAAAAvgsAFNJAAAAAvgtAFNRAAAAAvguAFNaAAAAAvgvAFNzAAAAAvgwAFN9AAAAAvgxAFN/AAAAAvgyAFN/AAAAAvgzAFN/AAAAAvg0AgosAAAAAvg1AHBwAAAAAvg2AFPKAAAAAvg3AFPfAAAAAvg4AgtjAAAAAvg5AFPrAAAAAvg6AFPxAAAAAvg7AFQGAAAAAvg8AFSeAAAAAvg9AFQ4AAAAAvg+AFRIAAAAAvg/AFRoAAAAAvhAAFSiAAAAAvhBAFT2AAAAAvhCAFUQAAAAAvhDAFVTAAAAAvhEAFVjAAAAAvhFAFWEAAAAAvhGAFWEAAAAAvhHAFWZAAAAAvhIAFWrAAAAAvhJAFWzAAAAAvhKAFXCAAAAAvhLAFcWAAAAAvhMAFYGAAAAAvhNAFcXAAAAAvhOAFZRAAAAAvhPAFZ0AAAAAvhQAFIHAAAAAvhRAFjuAAAAAvhSAFfOAAAAAvhTAFf0AAAAAvhUAFgNAAAAAvhVAFeLAAAAAvhWAFgyAAAAAvhXAFgxAAAAAvhYAFisAAAAAvhZAhTkAAAAAvhaAFjyAAAAAvhbAFj3AAAAAvhcAFkGAAAAAvhdAFkaAAAAAvheAFkiAAAAAvhfAFliAAAAAvhgAhaoAAAAAvhhAhbqAAAAAvhiAFnsAAAAAvhjAFobAAAAAvhkAFonAAAAAvhlAFnYAAAAAvhmAFpmAAAAAvhnADbuAAAAAvhoADb8AAAAAvhpAFsIAAAAAvhqAFs+AAAAAvhrAFs+AAAAAvhsAhnIAAAAAvhtAFvDAAAAAvhuAFvYAAAAAvhvAFvnAAAAAvhwAFvzAAAAAvhxAhsYAAAAAvhyAFv/AAAAAvhzAFwGAAAAAvh0AF9TAAAAAvh1AFwiAAAAAvh2ADeBAAAAAvh3AFxgAAAAAvh4AFxuAAAAAvh5AFzAAAAAAvh6AFyNAAAAAvh7Ah3kAAAAAvh8AF1DAAAAAvh9Ah3mAAAAAvh+AF1uAAAAAvh/AF1rAAAAAviAAF18AAAAAviBAF3hAAAAAviCAF3iAAAAAviDADgvAAAAAviEAF39AAAAAviFAF4oAAAAAviGAF49AAAAAviHAF5pAAAAAviIADhiAAAAAviJAiGDAAAAAviKADh8AAAAAviLAF6wAAAAAviMAF6zAAAAAviNAF62AAAAAviOAF7KAAAAAviPAqOSAAAAAviQAF7+AAAAAviRAiMxAAAAAviSAiMxAAAAAviTAIIBAAAAAviUAF8iAAAAAviVAF8iAAAAAviWADjHAAAAAviXAjK4AAAAAviYAmHaAAAAAviZAF9iAAAAAviaAF9rAAAAAvibADjjAAAAAvicAF+aAAAAAvidAF/NAAAAAvieAF/XAAAAAvifAF/5AAAAAvigAGCBAAAAAvihADk6AAAAAviiADkcAAAAAvijAGCUAAAAAvikAibUAAAAAvilAGDHAAAAAvimAGFIAAAAAvinAGFMAAAAAvioAGFOAAAAAvipAGFMAAAAAviqAGF6AAAAAvirAGGOAAAAAvisAGGyAAAAAvitAGGkAAAAAviuAGGvAAAAAvivAGHeAAAAAviwAGHyAAAAAvixAGH2AAAAAviyAGIQAAAAAvizAGIbAAAAAvi0AGJdAAAAAvi1AGKxAAAAAvi2AGLUAAAAAvi3AGNQAAAAAvi4AisMAAAAAvi5AGM9AAAAAvi6AGL8AAAAAvi7AGNoAAAAAvi8AGODAAAAAvi9AGPkAAAAAvi+AivxAAAAAvi/AGQiAAAAAvjAAGPFAAAAAvjBAGOpAAAAAvjCADouAAAAAvjDAGRpAAAAAvjEAGR+AAAAAvjFAGSdAAAAAvjGAGR3AAAAAvjHADpsAAAAAvjIAGVPAAAAAvjJAGVsAAAAAvjKAjAKAAAAAvjLAGXjAAAAAvjMAGb4AAAAAvjNAGZJAAAAAvjOADsZAAAAAvjPAGaRAAAAAvjQADsIAAAAAvjRADrkAAAAAvjSAFGSAAAAAvjTAFGVAAAAAvjUAGcAAAAAAvjVAGacAAAAAvjWAICtAAAAAvjXAEPZAAAAAvjYAGcXAAAAAvjZAGcbAAAAAvjaAGchAAAAAvjbAGdeAAAAAvjcAGdTAAAAAvjdAjPDAAAAAvjeADtJAAAAAvjfAGf6AAAAAvjgAGeFAAAAAvjhAGhSAAAAAvjiAGiFAAAAAvjjAjRtAAAAAvjkAGiOAAAAAvjlAGgfAAAAAvjmAGkUAAAAAvjnADudAAAAAvjoAGlCAAAAAvjpAGmjAAAAAvjqAGnqAAAAAvjrAGqoAAAAAvjsAjajAAAAAvjtAGrbAAAAAvjuADwYAAAAAvjvAGshAAAAAvjwAjinAAAAAvjxAGtUAAAAAvjyADxOAAAAAvjzAGtyAAAAAvj0AGufAAAAAvj1AGu6AAAAAvj2AGu7AAAAAvj3AjqNAAAAAvj4Ah0LAAAAAvj5Ajr6AAAAAvj6AGxOAAAAAvj7Ajy8AAAAAvj8AGy/AAAAAvj9AGzNAAAAAvj+AGxnAAAAAvj/AG0WAAAAAvkAAG0+AAAAAvkBAG13AAAAAvkCAG1BAAAAAvkDAG1pAAAAAvkEAG14AAAAAvkFAG2FAAAAAvkGAj0eAAAAAvkHAG00AAAAAvkIAG4vAAAAAvkJAG5uAAAAAvkKAD0zAAAAAvkLAG7LAAAAAvkMAG7HAAAAAvkNAj7RAAAAAvkOAG35AAAAAvkPAG9uAAAAAvkQAj9eAAAAAvkRAj+OAAAAAvkSAG/GAAAAAvkTAHA5AAAAAvkUAHAeAAAAAvkVAHAbAAAAAvkWAD2WAAAAAvkXAHBKAAAAAvkYAHB9AAAAAvkZAHB3AAAAAvkaAHCtAAAAAvkbAgUlAAAAAvkcAHFFAAAAAvkdAkJjAAAAAvkeAHGcAAAAAvkfAkOrAAAAAvkgAHIoAAAAAvkhAHI1AAAAAvkiAHJQAAAAAvkjAkYIAAAAAvkkAHKAAAAAAvklAHKVAAAAAvkmAkc1AAAAAvknAkgUAAAAAvkoAHN6AAAAAvkpAHOLAAAAAvkqAD6sAAAAAvkrAHOlAAAAAvksAD64AAAAAvktAD64AAAAAvkuAHRHAAAAAvkvAHRcAAAAAvkwAHRxAAAAAvkxAHSFAAAAAvkyAHTKAAAAAvkzAD8bAAAAAvk0AHUkAAAAAvk1Akw2AAAAAvk2AHU+AAAAAvk3AkySAAAAAvk4AHVwAAAAAvk5AiGfAAAAAvk6AHYQAAAAAvk7Ak+hAAAAAvk8Ak+4AAAAAvk9AlBEAAAAAvk+AD/8AAAAAvk/AEAIAAAAAvlAAHb0AAAAAvlBAlDzAAAAAvlCAlDyAAAAAvlDAlEZAAAAAvlEAlEzAAAAAvlFAHceAAAAAvlGAHcfAAAAAvlHAHcfAAAAAvlIAHdKAAAAAvlJAEA5AAAAAvlKAHeLAAAAAvlLAEBGAAAAAvlMAECWAAAAAvlNAlQdAAAAAvlOAHhOAAAAAvlPAHiMAAAAAvlQAHjMAAAAAvlRAEDjAAAAAvlSAlYmAAAAAvlTAHlWAAAAAvlUAlaaAAAAAvlVAlbFAAAAAvlWAHmPAAAAAvlXAHnrAAAAAvlYAEEvAAAAAvlZAHpAAAAAAvlaAHpKAAAAAvlbAHpPAAAAAvlcAll8AAAAAvldAlqnAAAAAvleAlqnAAAAAvlfAHruAAAAAvlgAEICAAAAAvlhAlurAAAAAvliAHvGAAAAAvljAHvJAAAAAvlkAEInAAAAAvllAlyAAAAAAvlmAHzSAAAAAvlnAEKgAAAAAvloAHzoAAAAAvlpAHzjAAAAAvlqAH0AAAAAAvlrAl+GAAAAAvlsAH1jAAAAAvltAEMBAAAAAvluAH3HAAAAAvlvAH4CAAAAAvlwAH5FAAAAAvlxAEM0AAAAAvlyAmIoAAAAAvlzAmJHAAAAAvl0AENZAAAAAvl1AmLZAAAAAvl2AH96AAAAAvl3AmM+AAAAAvl4AH+VAAAAAvl5AH/6AAAAAvl6AIAFAAAAAvl7AmTaAAAAAvl8AmUjAAAAAvl9AIBgAAAAAvl+AmWoAAAAAvl/AIBwAAAAAvmAAjNfAAAAAvmBAEPVAAAAAvmCAICyAAAAAvmDAIEDAAAAAvmEAEQLAAAAAvmFAIE+AAAAAvmGAFq1AAAAAvmHAmenAAAAAvmIAme1AAAAAvmJAjOTAAAAAvmKAjOcAAAAAvmLAIIBAAAAAvmMAIIEAAAAAvmNAI+eAAAAAvmOAERrAAAAAvmPAIKRAAAAAvmQAIKLAAAAAvmRAIKdAAAAAvmSAFKzAAAAAvmTAIKxAAAAAvmUAIKzAAAAAvmVAIK9AAAAAvmWAILmAAAAAvmXAms8AAAAAvmYAILlAAAAAvmZAIMdAAAAAvmaAINjAAAAAvmbAIOtAAAAAvmcAIMjAAAAAvmdAIO9AAAAAvmeAIPnAAAAAvmfAIRXAAAAAvmgAINTAAAAAvmhAIPKAAAAAvmiAIPMAAAAAvmjAIPcAAAAAvmkAmw2AAAAAvmlAm1rAAAAAvmmAmzVAAAAAvmnAEUrAAAAAvmoAITxAAAAAvmpAITzAAAAAvmqAIUWAAAAAvmrAnPKAAAAAvmsAIVkAAAAAvmtAm8sAAAAAvmuAEVdAAAAAvmvAEVhAAAAAvmwAm+xAAAAAvmxAnDSAAAAAvmyAEVrAAAAAvmzAIZQAAAAAvm0AIZcAAAAAvm1AIZnAAAAAvm2AIZpAAAAAvm3AIapAAAAAvm4AIaIAAAAAvm5AIcOAAAAAvm6AIbiAAAAAvm7AId5AAAAAvm8AIcoAAAAAvm9AIdrAAAAAvm+AIeGAAAAAvm/AEXXAAAAAvnAAIfhAAAAAvnBAIgBAAAAAvnCAEX5AAAAAvnDAIhgAAAAAvnEAIhjAAAAAvnFAnZnAAAAAvnGAIjXAAAAAvnHAIjeAAAAAvnIAEY1AAAAAvnJAIj6AAAAAvnKADS7AAAAAvnLAniuAAAAAvnMAnlmAAAAAvnNAEa+AAAAAvnOAEbHAAAAAvnPAIqgAAAAAvnQAIrtAAAAAvnRAIuKAAAAAvnSAIxVAAAAAvnTAnyoAAAAAvnUAIyrAAAAAvnVAIzBAAAAAvnWAI0bAAAAAvnXAI13AAAAAvnYAn8vAAAAAvnZAggEAAAAAvnaAI3LAAAAAvnbAI28AAAAAvncAI3wAAAAAvndAgjeAAAAAvneAI7UAAAAAvnfAI84AAAAAvngAoXSAAAAAvnhAoXtAAAAAvniAJCUAAAAAvnjAJDxAAAAAvnkAJERAAAAAvnlAocuAAAAAvnmAJEbAAAAAvnnAJI4AAAAAvnoAJLXAAAAAvnpAJLYAAAAAvnqAJJ8AAAAAvnrAJP5AAAAAvnsAJQVAAAAAvntAov6AAAAAvnuAJWLAAAAAvnvAEmVAAAAAvnwAJW3AAAAAvnxAo13AAAAAvnyAEnmAAAAAvnzAJbDAAAAAvn0AF2yAAAAAvn1AJcjAAAAAvn2ApFFAAAAAvn3ApIaAAAAAvn4AEpuAAAAAvn5AEp2AAAAAvn6AJfgAAAAAvn7ApQKAAAAAvn8AEqyAAAAAvn9ApSWAAAAAvn+AJgLAAAAAvn/AJgLAAAAAvoAAJgpAAAAAvoBApW2AAAAAvoCAJjiAAAAAvoDAEszAAAAAvoEAJkpAAAAAvoFAJmnAAAAAvoGAJnCAAAAAvoHAJn+AAAAAvoIAEvOAAAAAvoJApswAAAAAvoKAJsSAAAAAvoLAJxAAAAAAvoMAJz9AAAAAvoNAEzOAAAAAvoOAEztAAAAAvoPAJ1nAAAAAvoQAqDOAAAAAvoRAEz4AAAAAvoSAqEFAAAAAvoTAqIOAAAAAvoUAqKRAAAAAvoVAJ67AAAAAvoWAE1WAAAAAvoXAJ75AAAAAvoYAJ7+AAAAAvoZAJ8FAAAAAvoaAJ8PAAAAAvobAJ8WAAAAAvocAJ87AAAAAvodAqYAAAAA"
_UCD_COMP = "AAA8AAM4ACJuAAA9AAM4ACJgAAA+AAM4ACJvAABBAAMAAADAAABBAAMBAADBAABBAAMCAADCAABBAAMDAADDAABBAAMEAAEAAABBAAMGAAECAABBAAMHAAImAABBAAMIAADEAABBAAMJAB6iAABBAAMKAADFAABBAAMMAAHNAABBAAMPAAIAAABBAAMRAAICAABBAAMjAB6gAABBAAMlAB4AAABBAAMoAAEEAABCAAMHAB4CAABCAAMjAB4EAABCAAMxAB4GAABDAAMBAAEGAABDAAMCAAEIAABDAAMHAAEKAABDAAMMAAEMAABDAAMnAADHAABEAAMHAB4KAABEAAMMAAEOAABEAAMjAB4MAABEAAMnAB4QAABEAAMtAB4SAABEAAMxAB4OAABFAAMAAADIAABFAAMBAADJAABFAAMCAADKAABFAAMDAB68AABFAAMEAAESAABFAAMGAAEUAABFAAMHAAEWAABFAAMIAADLAABFAAMJAB66AABFAAMMAAEaAABFAAMPAAIEAABFAAMRAAIGAABFAAMjAB64AABFAAMnAAIoAABFAAMoAAEYAABFAAMtAB4YAABFAAMwAB4aAABGAAMHAB4eAABHAAMBAAH0AABHAAMCAAEcAABHAAMEAB4gAABHAAMGAAEeAABHAAMHAAEgAABHAAMMAAHmAABHAAMnAAEiAABIAAMCAAEkAABIAAMHAB4iAABIAAMIAB4mAABIAAMMAAIeAABIAAMjAB4kAABIAAMnAB4oAABIAAMuAB4qAABJAAMAAADMAABJAAMBAADNAABJAAMCAADOAABJAAMDAAEoAABJAAMEAAEqAABJAAMGAAEsAABJAAMHAAEwAABJAAMIAADPAABJAAMJAB7IAABJAAMMAAHPAABJAAMPAAIIAABJAAMRAAIKAABJAAMjAB7KAABJAAMoAAEuAABJAAMwAB4sAABKAAMCAAE0AABLAAMBAB4wAABLAAMMAAHoAABLAAMjAB4yAABLAAMnAAE2AABLAAMxAB40AABMAAMBAAE5AABMAAMMAAE9AABMAAMjAB42AABMAAMnAAE7AABMAAMtAB48AABMAAMxAB46AABNAAMBAB4+AABNAAMHAB5AAABNAAMjAB5CAABOAAMAAAH4AABOAAMBAAFDAABOAAMDAADRAABOAAMHAB5EAABOAAMMAAFHAABOAAMjAB5GAABOAAMnAAFFAABOAAMtAB5KAABOAAMxAB5IAABPAAMAAADSAABPAAMBAADTAABPAAMCAADUAABPAAMDAADVAABPAAMEAAFMAABPAAMGAAFOAABPAAMHAAIuAABPAAMIAADWAABPAAMJAB7OAABPAAMLAAFQAABPAAMMAAHRAABPAAMPAAIMAABPAAMRAAIOAABPAAMbAAGgAABPAAMjAB7MAABPAAMoAAHqAABQAAMBAB5UAABQAAMHAB5WAABSAAMBAAFUAABSAAMHAB5YAABSAAMMAAFYAABSAAMPAAIQAABSAAMRAAISAABSAAMjAB5aAABSAAMnAAFWAABSAAMxAB5eAABTAAMBAAFaAABTAAMCAAFcAABTAAMHAB5gAABTAAMMAAFgAABTAAMjAB5iAABTAAMmAAIYAABTAAMnAAFeAABUAAMHAB5qAABUAAMMAAFkAABUAAMjAB5sAABUAAMmAAIaAABUAAMnAAFiAABUAAMtAB5wAABUAAMxAB5uAABVAAMAAADZAABVAAMBAADaAABVAAMCAADbAABVAAMDAAFoAABVAAMEAAFqAABVAAMGAAFsAABVAAMIAADcAABVAAMJAB7mAABVAAMKAAFuAABVAAMLAAFwAABVAAMMAAHTAABVAAMPAAIUAABVAAMRAAIWAABVAAMbAAGvAABVAAMjAB7kAABVAAMkAB5yAABVAAMoAAFyAABVAAMtAB52AABVAAMwAB50AABWAAMDAB58AABWAAMjAB5+AABXAAMAAB6AAABXAAMBAB6CAABXAAMCAAF0AABXAAMHAB6GAABXAAMIAB6EAABXAAMjAB6IAABYAAMHAB6KAABYAAMIAB6MAABZAAMAAB7yAABZAAMBAADdAABZAAMCAAF2AABZAAMDAB74AABZAAMEAAIyAABZAAMHAB6OAABZAAMIAAF4AABZAAMJAB72AABZAAMjAB70AABaAAMBAAF5AABaAAMCAB6QAABaAAMHAAF7AABaAAMMAAF9AABaAAMjAB6SAABaAAMxAB6UAABhAAMAAADgAABhAAMBAADhAABhAAMCAADiAABhAAMDAADjAABhAAMEAAEBAABhAAMGAAEDAABhAAMHAAInAABhAAMIAADkAABhAAMJAB6jAABhAAMKAADlAABhAAMMAAHOAABhAAMPAAIBAABhAAMRAAIDAABhAAMjAB6hAABhAAMlAB4BAABhAAMoAAEFAABiAAMHAB4DAABiAAMjAB4FAABiAAMxAB4HAABjAAMBAAEHAABjAAMCAAEJAABjAAMHAAELAABjAAMMAAENAABjAAMnAADnAABkAAMHAB4LAABkAAMMAAEPAABkAAMjAB4NAABkAAMnAB4RAABkAAMtAB4TAABkAAMxAB4PAABlAAMAAADoAABlAAMBAADpAABlAAMCAADqAABlAAMDAB69AABlAAMEAAETAABlAAMGAAEVAABlAAMHAAEXAABlAAMIAADrAABlAAMJAB67AABlAAMMAAEbAABlAAMPAAIFAABlAAMRAAIHAABlAAMjAB65AABlAAMnAAIpAABlAAMoAAEZAABlAAMtAB4ZAABlAAMwAB4bAABmAAMHAB4fAABnAAMBAAH1AABnAAMCAAEdAABnAAMEAB4hAABnAAMGAAEfAABnAAMHAAEhAABnAAMMAAHnAABnAAMnAAEjAABoAAMCAAElAABoAAMHAB4jAABoAAMIAB4nAABoAAMMAAIfAABoAAMjAB4lAABoAAMnAB4pAABoAAMuAB4rAABoAAMxAB6WAABpAAMAAADsAABpAAMBAADtAABpAAMCAADuAABpAAMDAAEpAABpAAMEAAErAABpAAMGAAEtAABpAAMIAADvAABpAAMJAB7JAABpAAMMAAHQAABpAAMPAAIJAABpAAMRAAILAABpAAMjAB7LAABpAAMoAAEvAABpAAMwAB4tAABqAAMCAAE1AABqAAMMAAHwAABrAAMBAB4xAABrAAMMAAHpAABrAAMjAB4zAABrAAMnAAE3AABrAAMxAB41AABsAAMBAAE6AABsAAMMAAE+AABsAAMjAB43AABsAAMnAAE8AABsAAMtAB49AABsAAMxAB47AABtAAMBAB4/AABtAAMHAB5BAABtAAMjAB5DAABuAAMAAAH5AABuAAMBAAFEAABuAAMDAADxAABuAAMHAB5FAABuAAMMAAFIAABuAAMjAB5HAABuAAMnAAFGAABuAAMtAB5LAABuAAMxAB5JAABvAAMAAADyAABvAAMBAADzAABvAAMCAAD0AABvAAMDAAD1AABvAAMEAAFNAABvAAMGAAFPAABvAAMHAAIvAABvAAMIAAD2AABvAAMJAB7PAABvAAMLAAFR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AB9lAANFAB+lAB9mAANFAB+mAB9nAANFAB+nAB9oAAMAAB9qAB9oAAMBAB9sAB9oAANCAB9uAB9oAANFAB+oAB9pAAMAAB9rAB9pAAMBAB9tAB9pAANCAB9vAB9pAANFAB+pAB9qAANFAB+qAB9rAANFAB+rAB9sAANFAB+sAB9tAANFAB+tAB9uAANFAB+uAB9vAANFAB+vAB9wAANFAB+yAB90AANFAB/CAB98AANFAB/yAB+2AANFAB+3AB+/AAMAAB/NAB+/AAMBAB/OAB+/AANCAB/PAB/GAANFAB/HAB/2AANFAB/3AB/+AAMAAB/dAB/+AAMBAB/eAB/+AANCAB/fACGQAAM4ACGaACGSAAM4ACGbACGUAAM4ACGuACHQAAM4ACHNACHSAAM4ACHPACHUAAM4ACHOACIDAAM4ACIEACIIAAM4ACIJACILAAM4ACIMACIjAAM4ACIkACIlAAM4ACImACI8AAM4ACJBACJDAAM4ACJEACJFAAM4ACJHACJIAAM4ACJJACJNAAM4ACJtACJhAAM4ACJiACJkAAM4ACJwACJlAAM4ACJxACJyAAM4ACJ0ACJzAAM4ACJ1ACJ2AAM4ACJ4ACJ3AAM4ACJ5ACJ6AAM4ACKAACJ7AAM4ACKBACJ8AAM4ACLgACJ9AAM4ACLhACKCAAM4ACKEACKDAAM4ACKFACKGAAM4ACKIACKHAAM4ACKJACKRAAM4ACLiACKSAAM4ACLjACKiAAM4ACKsACKoAAM4ACKtACKpAAM4ACKuACKrAAM4ACKvACKyAAM4ACLqACKzAAM4ACLrACK0AAM4ACLsACK1AAM4ACLtADBGADCZADCUADBLADCZADBMADBNADCZADBOADBPADCZADBQADBRADCZADBSADBTADCZADBUADBVADCZADBWADBXADCZADBYADBZADCZADBaADBbADCZADBcADBdADCZADBeADBfADCZADBgADBhADCZADBiADBkADCZADBlADBmADCZADBnADBoADCZADBpADBvADCZADBwADBvADCaADBxADByADCZADBzADByADCaADB0ADB1ADCZADB2ADB1ADCaADB3ADB4ADCZADB5ADB4ADCaADB6ADB7ADCZADB8ADB7ADCaADB9ADCdADCZADCeADCmADCZADD0ADCrADCZADCsADCtADCZADCuADCvADCZADCwADCxADCZADCyADCzADCZADC0ADC1ADCZADC2ADC3ADCZADC4ADC5ADCZADC6ADC7ADCZADC8ADC9ADCZADC+ADC/ADCZADDAADDBADCZADDCADDEADCZADDFADDGADCZADDHADDIADCZADDJADDPADCZADDQADDPADCaADDRADDSADCZADDTADDSADCaADDUADDVADCZADDWADDVADCaADDXADDYADCZADDZADDYADCaADDaADDbADCZADDcADDbADCaADDdADDvADCZADD3ADDwADCZADD4ADDxADCZADD5ADDyADCZADD6ADD9ADCZADD+ARCZARC6ARCaARCbARC6ARCcARClARC6ARCrARExAREnAREuAREyAREnAREvARNHARM+ARNLARNHARNXARNMARS5ARSwARS8ARS5ARS6ARS7ARS5ARS9ARS+ARW4ARWvARW6ARW5ARWvARW7ARk1ARkwARk4"
_UCD_BFMAP = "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AKgACB2A2AKgACB3A3AKgACB4A4AKgACB/BuACAACCAAwACgACCBAwAIAACCBAxACgACCCAyACgACCDAzACgACCEA0AKgACCFA1AKgACCGA2AKgACCHA3AKgACCIA4AKgACCJA5AKgACCnBQACAACECBDAKgACEHBFAKgACEKBnAKgACELBIAKgACEMBIAKgACENBIAKgACEOBoAKgACEQBJAKgACERBJAKgACESBMAKgACETBsAKgACEVBOAKgACEYBQAKgACEZBQAKgACEaBRAKgACEbBSAKgACEcBSAKgACEdBSAKgACEkBaAKgACEoBaAKgACEqBLAKgACEsBCAKgACEtBDAKgACEuBlAKgACEvBlAKgACEwBFAKgACExBGAKgACEzBNAKgACE0BvAKgACISAtAKgACIaB2ADAACIeA4ACAACIpBuACAACI8B+AKgACUAAtAHAACUCAtAIgACUMAtANgACUUBMANgACUYAtANgACUsAtACAACUsBUANgACU0AtACAACVQAtACAACVSAtABAACVUAtAMgACVYBMABAACVZBMABAACVaBMANgACVbAtABAACVcAtABAACVdAtANgACVkAtACAACVkBUABAACVlAtACAACVlBUABAACVmAtACAACVmBUANgACVnAtACAACVoAtACAACVpAtACAACWAAtANgACWEAtANgACWIAtANgACWRAtANgACWSAtANgACWTAtANgAP8EAkD/hAP8NAtD/hAP8QAwD/hAP8RAxD/hAP8SAyD/hAP8TAzD/hAP8UA0D/hAP8VA1D/hAP8WA2D/hAP8XA3D/hAP8YA4D/hAP8ZA5D/hAP8hBBD/hAP8iBCD/hAP8jBDD/hAP8kBED/hAP8lBFD/hAP8mBGD/hAP8nBHD/hAP8oBID/hAP8pBJD/hAP8qBKD/hAP8rBLD/hAP8sBMD/hAP8tBND/hAP8uBOD/hAP8vBPD/hAP8wBQD/hAP8xBRD/hAP8yBSD/hAP8zBTD/hAP80BUD/hAP81BVD/hAP82BWD/hAP83BXD/hAP84BYD/hAP85BZD/hAP86BaD/hAP9BBhD/hAP9CBiD/hAP9DBjD/hAP9EBkD/hAP9FBlD/hAP9GBmD/hAP9HBnD/hAP9IBoD/hAP9JBpD/hAP9KBqD/hAP9LBrD/hAP9MBsD/hAP9NBtD/hAP9OBuD/hAP9PBvD/hAP9QBwD/hAP9RBxD/hAP9SByD/hAP9TBzD/hAP9UB0D/hAP9VB1D/hAP9WB2D/hAP9XB3D/hAP9YB4D/hAP9ZB5D/hAP9aB6D/hAP9eB+D/h"
# END GENERATED unicode-names
# The data of the exact-name rule on a directory that folds names (_fs_fold_key, _fs_exact).
# BEGIN GENERATED unicode-fold (tools/unicode/gen_names.py, UCD 15.1.0; do not edit)
_UCD_FOLD = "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ABDNAC0tAAAAAAAAABP4ABPwAAAAAAAAABP5ABPxAAAAAAAAABP6ABPyAAAAAAAAABP7ABPzAAAAAAAAABP8ABP0AAAAAAAAABP9ABP1AAAAAAAAAByAAAQyAAAAAAAAAByBAAQ0AAAAAAAAAByCAAQ+AAAAAAAAAByDAARBAAAAAAAAAByEAARCAAAAAAAAAByFAARCAAAAAAAAAByGAARKAAAAAAAAAByHAARjAAAAAAAAAByIAKZLAAAAAAAAAByQABDQAAAAAAAAAByRABDRAAAAAAAAABySABDSAAAAAAAAAByTABDTAAAAAAAAAByUABDUAAAAAAAAAByVABDVAAAAAAAAAByWABDWAAAAAAAAAByXABDXAAAAAAAAAByYABDYAAAAAAAAAByZABDZAAAAAAAAAByaABDaAAAAAAAAABybABDbAAAAAAAAABycABDcAAAAAAAAABydABDdAAAAAAAAAByeABDeAAAAAAAAAByfABDfAAAAAAAAABygABDgAAAAAAAAAByhABDhAAAAAAAAAByiABDiAAAAAAAAAByjABDjAAAAAAAAABykABDkAAAAAAAAABylABDlAAAAAAAAABymABDmAAAAAAAAABynABDnAAAAAAAAAByoABDoAAAAAAAAABypABDpAAAAAAAAAByqABDqAAAAAAAAAByrABDrAAAAAAAAABysABDsAAAAAAAAABytABDtAAAAAAAAAByuABDuAAAAAAAAAByvABDvAAAAAAAAABywABDwAAAAAAAAAByxABDxAAAAAAAAAByyABDyAAAAAAAAAByzABDzAAAAAAAAABy0ABD0AAAAAAAAABy1ABD1AAAAAAAAABy2ABD2AAAAAAAAABy3ABD3AAAAAAAAABy4ABD4AAAAAAAAABy5ABD5AAAAAAAAABy6ABD6AAAAAAAAABy9ABD9AAAAAAAAABy+ABD+AAAAAAAAABy/ABD/AAAAAAAAAB4AAB4BAAAAAAAAAB4CAB4DAAAAAAAAAB4EAB4FAAAAAAAAAB4GAB4HAAAAAAAAAB4IAB4JAAAAAAAAAB4KAB4LAAAAAAAAAB4MAB4NAAAAAAAAAB4OAB4PAAAAAAAAAB4QAB4RAAAAAAAAAB4SAB4TAAAAAAAAAB4UAB4VAAAAAAAAAB4WAB4XAAAAAAAAAB4YAB4ZAAAAAAAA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ACTDACTdAAAAAAAAACTEACTeAAAAAAAAACTFACTfAAAAAAAAACTGACTgAAAAAAAAACTHACThAAAAAAAAACTIACTiAAAAAAAAACTJACTjAAAAAAAAACTKACTkAAAAAAAAACTLACTlAAAAAAAAACTMACTmAAAAAAAAACTNACTnAAAAAAAAACTOACToAAAAAAAAACTPACTpAAAAAAAAACwAACwwAAAAAAAAACwBACwxAAAAAAAAACwCACwyAAAAAAAAACwDACwzAAAAAAAAACwEACw0AAAAAAAAACwFACw1AAAAAAAAACwGACw2AAAAAAAAACwHACw3AAAAAAAAACwIACw4AAAAAAAAACwJACw5AAAAAAAAACwKACw6AAAAAAAAACwLACw7AAAAAAAAACwMACw8AAAAAAAAACwNACw9AAAAAAAAACwOACw+AAAAAAAAACwPACw/AAAAAAAAACwQACxAAAAAAAAAACwRACxBAAAAAAAAACwSACxCAAAAAAAAACwTACxDAAAAAAAAACwUACxEAAAAAAAAACwVACxFAAAAAAAAACwWACxGAAAAAAAAACwXACxHAAAAAAAAACwYACxIAAAAAAAAACwZACxJAAAAAAAAACwaACxKAAAAAAAAACwbACxLAAAAAAAAACwcACxMAAAAAAAAACwdACxNAAAAAAAAACweACxOAAAAAAAAACwfACxPAAAAAAAAACwgACxQAAAAAAAAACwhACxRAAAAAAAAACwiACxSAAAAAAAAACwjACxTAAAAAAAAACwkACxUAAAAAAAAACwlACxVAAAAAAAAACwmACxWAAAAAAAAACwnACxXAAAAAAAAACwoACxYAAAAAAAAACwpACxZAAAAAAAAACwqACxaAAAAAAAAACwrACxbAAAAAAAAACwsACxcAAAAAAAAACwtACxdAAAAAAAAACwuACxeAAAAAAAAACwvACxfAAAAAAAAACxgACxhAAAAAAAAACxiAAJrAAAAAAAAACxjAB19AAAAAAAAACxkAAJ9AAAAAAAAACxnACxoAAAAAAAAACxpACxqAAAAAAAAACxrACxsAAAAAAAAACxtAAJRAAAAAAAAACxuAAJxAAAAAAAAACxvAAJQAAAAAAAAACxwAAJSAAAAAAAAACxyACxzAAAAAAAAACx1ACx2AAAAAAAAACx+AAI/AAAAAAAAACx/AAJAAAAAAAAAACyAACyBAAAAAAAAACyCACyDAAAAAAAAACyEACyFAAAAAAAAACyGACyHAAAAAAAAACyIACyJAAAAAAAAACyKACyLAAAAAAAAACyMACyNAAAAAAAAACyOACyPAAAAAAAAACyQACyRAAAAAAAAACySACyTAAAAAAAAACyUACyVAAAAAAAAACyWACyXAAAAAAAAACyYACyZAAAAAAAAACyaACybAAAAAAAAACycACydAAAAAAAAACyeACyfAAAAAAAAACygACyhAAAAAAAAACyiACyjAAAAAAAAACykACylAAAAAAAAACymACynAAAAAAAAACyoACypAAAAAAAAACyqACyrAAAAAAAAACysACytAAAAAAAAACyuACyvAAAAAAAAACywACyxAAAAAAAAACyyACyzAAAAAAAAACy0ACy1AAAAAAAAACy2ACy3AAAAAAAAACy4ACy5AAAAAAAAACy6ACy7AAAAAAAAACy8ACy9AAAAAAAAACy+ACy/AAAAAAAAACzAACzBAAAAAAAAACzCACzDAAAAAAAAACzEACzFAAAAAAAAACzGACzHAAAAAAAAACzIACzJAAAAAAAAACzKACzLAAAAAAAAACzMACzNAAAAAAAAACzOACzPAAAAAAAAACzQACzRAAAAAAAAACzSACzTAAAAAAAAACzUACzVAAAAAAAAACzWACzXAAAAAAAAACzYACzZAAAAAAAAACzaACzbAAAAAAAAACzcACzdAAAAAAAAACzeACzfAAAAAAAAACzgACzhAAAAAAAAACziACzjAAAAAAAAACzrACzsAAAAAAAAACztACzuAAAAAAAAACzyACzzAAAAAAAAAKZAAKZBAAAAAAAAAKZCAKZDAAAAAAAAAKZEAKZFAAAAAAAAAKZGAKZHAAAAAAAAAKZIAKZJAAAAAAAAAKZKAKZLAAAAAAAAAKZMAKZNAAAAAAAAAKZOAKZPAAAAAAAAAKZQAKZRAAAAAAAAAKZSAKZTAAAAAAAAAKZUAKZVAAAAAAAAAKZWAKZXAAAAAAAAAKZYAKZZAAAAAAAAAKZaAKZbAAAAAAAAAKZcAKZdAAAAAAAAAKZeAKZfAAAAAAAAAKZgAKZhAAAAAAAAAKZiAKZjAAAAAAAAAKZkAKZlAAAAAAAAAKZmAKZnAAAAAAAAAKZoAKZpAAAAAAAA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"
_UCD_IGNORE = "AACtAACtAANPAANPAAYcAAYcABFfABFgABe0ABe1ABgLABgPACALACAPACAqACAuACBgACBvADFkADFkAP4AAP4PAP7/AP7/AP+gAP+gAP/wAP/4AbygAbyjAdFzAdF6DgAADg//"
_UCD_FOLDCLASS = "AAA7AAA7BAAA8AAA+CAABBAABaBAABgAAB6BAACoAACoCAAC0AAC1BAAC3AAC3BAADAAADWBAADYAAD2BAAD4AAEwBAAEyAAE3BAAE5AAGMBAAGOAAGaBAAGcAAGpBAAGsAAG5BAAG8AAG9BAAG/AAG/BAAHEAAIgBAAIiAAIzBAAI6AAJUBAAJWAAJXBAAJZAAJZBAAJbAAJcBAAJgAAJhBAAJjAAJjBAAJlAAJmBAAJoAAJsBAAJvAAJvBAAJxAAJyBAAJ1AAJ1BAAJ9AAJ9BAAKAAAKABAAKCAAKDBAAKHAAKMBAAKSAAKSBAAKdAAKeBAAK5AAK5BAAK8AAK8CAAMAAAMBBAAMIAAMICAAMTAAMTBAANAAANBBAANDAANFBAANwAAN0BAAN2AAN3BAAN7AAN/BAAOFAAOKBAAOMAAOMBAAOOAAOhBAAOjAAPRBAAPSAAPSCAAPTAAP1BAAP3AAP7BAAP9AASBBAASKAAUvBAAUxAAVWBAAVhAAWHBAAXQAAXWCAAXYAAXcCAAXeAAXeCAAXgAAXhCAAXjAAXkCAAXmAAXqCAAXyAAXyCAAYiAAYmBAAYnAAYnCAAZIAAZICAAZKAAZKCAAbAAAbABAAbBAAbBCAAbCAAbCBAAbSAAbSCAAbTAAbTBAAbVAAbVCAAkVAAkXCAAkcAAkcCAAkhAAkiCAAkoAAkoCAAkpAAkpBAAkrAAkrCAAkvAAkwCAAkxAAkxBAAkzAAkzCAAk0AAk0BAAlYAAlfBAAmhAAmiCAAmvAAmvCAAnHAAnHCAAnLAAnMBAAncAAndBAAnfAAnfBAAoWAAoXCAAocAAocCAAorAAorCAAoyAAoyCAAozAAozBAAo2AAo2BAAo4AAo4CAApZAApbBAApeAApeBAAshAAsiCAAtHAAtHCAAtIAAtIBAAtLAAtMBAAtcAAtdBAAuSAAuSCAAuUAAuUBAAvGAAvHCAAvKAAvMBAAxGAAxGCAAxIAAxIBAAy/AAy/CAAzAAAzABAAzGAAzGCAAzHAAzIBAAzKAAzLBAA1GAA1HCAA1KAA1MBAA3ZAA3ZCAA3aAA3aBAA3cAA3eBAA9AAA9ACAA9CAA9CCAA9DAA9DBAA9MAA9MCAA9NAA9NBAA9RAA9RCAA9SAA9SBAA9WAA9WCAA9XAA9XBAA9bAA9bCAA9cAA9cBAA9pAA9pBAA9xAA9xCAA9zAA9zBAA91AA92BAA94AA94BAA+BAA+BBAA+QAA+QCAA+SAA+SCAA+TAA+TBAA+cAA+cCAA+dAA+dBAA+hAA+hCAA+iAA+iBAA+mAA+mCAA+nAA+nBAA+rAA+rCAA+sAA+sBAA+yAA+zCAA+5AA+5BABAlABAlCABAmABAmBABCgABDFBABDHABDHBABDNABDNBABDQABD6BABD9ABD/BABEAABESCABOgABP1BABP4ABP9BABsFABsFCABsGABsGBABsHABsHCABsIABsIBABsJABsJCABsKABsKBABsLABsLCABsMABsMBABsNABsNCABsOABsOBABsRABsRCABsSABsSBABs6ABs6CABs7ABs7BABs8ABs8CABs9ABs9BABs+ABs/CABtAABtBBABtCABtCCABtDABtDBAByAAByIBAByQABy6BABy9ABy/BAB15AB15BAB19AB19BAB2OAB2OBAB4AAB6bBAB6eAB6eBAB6gAB8VBAB8YAB8dBAB8gAB9FBAB9IAB9NBAB9QAB9XBAB9ZAB9ZBAB9bAB9bBAB9dAB9dBAB9fAB99BAB+AAB+0BAB+2AB+8BAB++AB++BAB+/AB+/CAB/BAB/EBAB/GAB/TBAB/WAB/bBAB/dAB/vBAB/yAB/0BAB/2AB/9BAB/+AB/+CACAAACADBACEmACEmBACEqACErBACEyACEyBACFOACFOBACFgACF/BACGDACGEBACGQACGQCACGSACGSCACGUACGUCACGaACGbBACGuACGuBACHNACHPBACHQACHQCACHSACHSCACHUACHUCACIDACIDCACIEACIEBACIIACIICACIJACIJBACILACILCACIMACIMBACIjACIjCACIkACIkBACIlACIlCACImACImBACI8ACI8CACJBACJBBACJDACJDCACJEACJEBACJFACJFCACJHACJHBACJIACJICACJJACJJBACJNACJNCACJgACJgBACJhACJhCACJiACJiBACJkACJlCACJtACJxBACJyACJzCACJ0ACJ1BACJ2ACJ3CACJ4ACJ5BACJ6ACJ9CACKAACKBBACKCACKDCACKEACKFBACKGACKHCACKIACKJBACKRACKSCACKiACKiCACKoACKpCACKrACKrCACKsACKvBACKyACK1CACLgACLjBACLqACLtBACMpACMqBACS2ACTpBACrcACrcBACrdACrdCACwAACxwBACxyACxzBACx1ACx2BACx+ACzjBACzrACzuBACzyACzzBAC0AAC0lBAC0nAC0nBAC0tAC0tBADAIADAJBADBGADBGCADBLADBLCADBMADBMBADBNADBNCADBOADBOBADBPADBPCADBQADBQBADBRADBRCADBSADBSBADBTADBTCADBUADBUBADBVADBVCADBWADBWBADBXADBXCADBYADBYBADBZADBZCADBaADBaBADBbADBbCADBcADBcBADBdADBdCADBeADBeBADBfADBfCADBgADBgBADBhADBhCADBiADBiBADBkADBkCADBlADBlBADBmADBmCADBnADBnBADBoADBoCADBpADBpBADBvADBvCADBwADBxBADByADByCADBzADB0BADB1ADB1CADB2ADB3BADB4ADB4CADB5ADB6BADB7ADB7CADB8ADB9BADCUADCUBADCdADCdCADCeADCeBADCmADCmCADCrADCrCADCsADCsBADCtADCtCADCuADCuBADCvADCvCADCwADCwBADCxADCxCADCyADCyBADCzADCzCADC0ADC0BADC1ADC1CADC2ADC2BADC3ADC3CADC4ADC4BADC5ADC5CADC6ADC6BADC7ADC7CADC8ADC8BADC9ADC9CADC+ADC+BADC/ADC/CADDAADDABADDBADDBCADDCADDCBADDEADDECADDFADDFBADDGADDGCADDHADDHBADDIADDICADDJADDJBADDPADDPCADDQADDRBADDSADDSCADDTADDUBADDVADDVCADDWADDXBADDYADDYCADDZADDaBADDbADDbCADDcADDdBADDvADDyCADD0ADD0BADD3ADD6BADD9ADD9CADD+ADD+BADSeADSeBADS5ADS5BADS7ADS7BADTfADTfBADUVADUVBADbuADbuBADb8ADb8BADeBADeBBADgvADgvBADhiADhiBADh8ADh8BADjHADjHBADjjADjjBADkcADkcBADk6ADk6BADouADouBADpsADpsBADrkADrkBADsIADsIBADsZADsZBADtJADtJBADudADudBADwYADwYBADxOADxOBAD0zAD0zBAD2WAD2WBAD6sAD6sBAD64AD64BAD8bAD8bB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"
_UCD_PARTNER = "AAA7AAN+AABgAB/vAABhAABBAABiAABCAABjAABDAABkAABEAABlAABFAABmAABGAABnAABHAABoAABIAABpAABJAABqAABKAABrAABLAABsAABMAABtAABNAABuAABOAABvAABPAABwAABQAABxAABRAAByAABSAABzAABTAAB0AABUAAB1AABVAAB2AABWAAB3AABXAAB4AABYAAB5AABZAAB6AABaAAC0AB/9AAC3AAOHAADmAADGAADwAADQAAD4AADYAAD+AADeAAERAAEQAAEnAAEmAAEzAAEyAAFAAAE/AAFCAAFBAAFLAAFKAAFTAAFSAAFnAAFmAAGDAAGCAAGFAAGEAAGIAAGHAAGMAAGLAAGSAAGRAAGVAAH2AAGZAAGYAAGeAAIgAAGjAAGiAAGlAAGkAAGoAAGnAAGtAAGsAAG0AAGzAAG2AAG1AAG5AAG4AAG9AAG8AAG/AAH3AAHGAAHEAAHJAAHHAAHMAAHKAAHdAAGOAAHlAAHkAAHzAAHxAAIdAAIcAAIjAAIiAAIlAAIkAAJTAAGBAAJUAAGGAAJWAAGJAAJXAAGKAAJZAAGPAAJbAAGQAAJgAAGTAAJjAAGUAAJoAAGXAAJpAAGWAAJvAAGcAAJyAAGdAAJ1AAGfAAKAAAGmAAKDAAGpAAKIAAGuAAKKAAGxAAKLAAGyAAKSAAG3AAK5AAN0AAMAAANAAAMBAANBAAMTAANDAAOxAAORAAOyAAOSAAOzAAOTAAO0AAOUAAO1AAOVAAO2AAOWAAO3AAOXAAO4AAOYAAO5AANFAAO6AAOaAAO7AAObAAO8AAC1AAO9AAOdAAO+AAOeAAO/AAOfAAPAAAOgAAPBAAOhAAPDAAOjAAPEAAOkAAPFAAOlAAPGAAOmAAPHAAOnAAPIAAOoAAPJAAOpAAPZAAPYAAPbAAPaAAPdAAPcAAPfAAPeAAPhAAPgAAPjAAPiAAPlAAPkAAPnAAPmAAPpAAPoAAPrAAPqAAPtAAPsAAPvAAPuAAQwAAQQAAQxAAQRAAQyAAQSAAQzAAQTAAQ0AAQUAAQ1AAQVAAQ2AAQWAAQ3AAQXAAQ4AAQYAAQ6AAQaAAQ7AAQbAAQ8AAQcAAQ9AAQdAAQ+AAQeAAQ/AAQfAARAAAQgAARBAAQhAARCAAQiAARDAAQjAAREAAQkAARFAAQlAARGAAQmAARHAAQnAARIAAQoAARJAAQpAARKAAQqAARLAAQrAARMAAQsAARNAAQtAAROAAQuAARPAAQvAARSAAQCAARUAAQEAARVAAQFAARWAAQGAARYAAQIAARZAAQJAARaAAQKAARbAAQLAARfAAQPAARhAARgAARjAARiAARlAARkAARnAARmAARpAARoAARrAARqAARtAARsAARvAARuAARxAARwAARzAARyAAR1AAR0AAR5AAR4AAR7AAR6AAR9AAR8AAR/AAR+AASBAASAAASLAASKAASNAASMAASPAASOAASRAASQAASTAASSAASVAASUAASXAASWAASZAASYAASbAASaAASdAAScAASfAASeAAShAASgAASjAASiAASlAASkAASnAASmAASpAASoAASrAASqAAStAASsAASvAASuAASxAASwAASzAASyAAS1AAS0AAS3AAS2AAS5AAS4AAS7AAS6AAS9AAS8AAS/AAS+AATEAATDAATGAATFAATIAATHAATKAATJAATMAATLAATOAATNAATVAATUAATZAATYAAThAATgAATpAAToAAUBAAUAAAUDAAUCAAUFAAUEAAUHAAUGAAUJAAUIAAULAAUKAAUNAAUMAAUPAAUOAAVhAAUxAAViAAUyAAVjAAUzAAVkAAU0AAVlAAU1AAVmAAU2AAVnAAU3AAVoAAU4AAVpAAU5AAVqAAU6AAVrAAU7AAVsAAU8AAVtAAU9AAVuAAU+AAVvAAU/AAVwAAVAAAVxAAVBAAVyAAVCAAVzAAVDAAV0AAVEAAV1AAVFAAV2AAVGAAV3AAVHAAV4AAVIAAV5AAVJAAV6AAVKAAV7AAVLAAV8AAVMAAV9AAVNAAV+AAVOAAV/AAVPAAWAAAVQAAWBAAVRAAWCAAVSAAWDAAVTAAWEAAVUAAWFAAVVAAWGAAVWACACACAAACADACABACFwACFgACFxACFhACFyACFiACFzACFjACF0ACFkACF1ACFlACF2ACFmACF3ACFnACF4ACFoACF5ACFpACF6ACFqACF7ACFrACF8ACFsACF9ACFtACF+ACFuACF/ACFvACTQACS2ACTRACS3ACTSACS4ACTTACS5ACTUACS6ACTVACS7ACTWACS8ACTXACS9ACTYACS+ACTZACS/ACTaACTAACTbACTBACTcACTCACTdACTDACTeACTEACTfACTFACTgACTGACThACTHACTiACTIACTjACTJACTkACTKACTlACTLACTmACTMACTnACTNACToACTOACTpACTPADAIACMpADAJACMqADSeAvgMADS5AvgTADS7AvnKADTfAvgfADUVAvgkADbuAvhnADb8AvhoADeBAvh2ADgvAviDADhiAviIADh8AviKADjHAviWADjjAvibADkcAviiADk6AvihADouAvjCADpsAvjHADrkAvjRADsIAvjQADsZAvjOADtJAvjeADudAvjnADwYAvjuADxOAvjyAD0zAvkKAD2WAvkWAD6sAvkqAD64AvksAD8bAvkzAD/8Avk+AEAIAvk/AEA5AvlJAEBGAvlLAECWAvlMAEDjAvlRAEEvAvlYAEICAvlgAEInAvlkAEKgAvlnAEMBAvltAEM0AvlxAENZAvl0AEPVAvmBAEPZAvjXAEQLAvmEAERrAvmOAEUrAvmnAEVdAvmuAEVhAvmvAEVrAvmyAEXXAvm/AEX5AvnCAEY1AvnIAEa+AvnNAEbHAvnOAEmVAvnvAEnmAvnyAEpuAvn4AEp2Avn5AEqyAvn8AEszAvoDAEvOAvoIAEzOAvoNAEztAvoOAEz4AvoRAE1WAvoWAE4NAPlnAE4yAPkFAE44AvgBAE45APleAE49AvgAAE5BAvgCAE6CAPkbAE6GAPm6AE6uAPl3AE7AAPn9AE7MAvgZAE7kAPmoAE9gAvgEAE+GAPktAE+LAPm1AE+uAPowAE+7AvgGAE+/APllAFACAvgHAFArAPnUAFB6AvgIAFCZAvgJAFDPAvgLAFDaAPm7AFDnAPoxAFFAAPoMAFFNAPoyAFFUAvgPAFFkAvgQAFFnAvgUAFFpAPl4AFFtAPnRAFF3AvgRAFGNAvgVAFGSAvjSAFGVAvjTAFGXAvgXAFGkAvgYAFGsAvgaAFG1AvgbAFG3APkuAFHJAPl5AFHMAPlVAFHcAPlUAFHeAPoVAFH1AvgdAFIDAvgeAFIHAPoAAFIXAPmcAFIpAPndAFI6APn/AFI7AvggAFJGAvghAFJyAvgiAFJ3AvgjAFKJAPnHAFKbAPmKAFKjAPmdAFKzAvmSAFLHAvglAFLJAPozAFLSAPlSAFLeAPkvAFLkAPo0AFL1APl/AFL6AvgoAFMFAvgpAFMGAvgqAFMXAPljAFM/APnrAFNJAvgsAFNRAPo1AFNaAvguAFNzAvgvAFN1APkcAFN9AvgwAFN/AvgxAFPDAPlrAFPKAvg2AFPfAvg3AFPlAPkGAFPrAvg5AFPxAvg6AFQGAvg7AFQPAPneAFQdAPntAFQ4Avg9AFRCAPmAAFRIAvg+AFRoAvg/AFSeAvg8AFSiAvhAAFS9APmeAFT2AvhBAFUQAvhCAFVTAvhDAFVjAvhEAFWEAvhFAFWHAPkLAFWZAvhHAFWdAPo2AFWrAvhIAFWzAvhJAFXAAPoNAFXCAvhKAFYGAPo3AFZRAvhOAFZoAPo4AFZ0AvhPAFb5APmpAFcWAvhLAFcXAvhNAFeLAvhVAFfOAvhSAFf0AvhTAFgNAvhUAFgxAvhXAFgyAvhWAFhAAPo5AFhaAPoQAFheAPlsAFioAPo6AFisAvhYAFjYAPlKAFjfAPlCAFjuAvhRAFjyAvhaAFj3AvhbAFkGAvhcAFkaAvhdAFkiAvheAFlIAPkMAFlRAPkJAFliAvhfAFlzAPmBAFnYAvhlAFnsAvhiAFobAvhjAFonAvhkAFpmAvhmAFq1AvmGAFsIAvhpAFs+AvhqAFuFAPoEAFvDAvhtAFvYAvhuAFvnAPlfAFvuAPm8AFvzAvhwAFv/AvhyAFwGAvhzAFwiAvh1AFw/APm9AFxgAvh3AFxiAPlLAFxkAPo7AFxlAPnfAFxuAPo8AFyNAvh6AFzAAvh5AF0ZAPnVAF1DAvh8AF1QAPkhAF1rAvh/AF1uAvh+AF18AviAAF2yAvn0AF26APmrAF3hAviBAF3iAviCAF39AviEAF4oAviFAF49AviGAF5pAviHAF50APmOAF6mAPoBAF6wAviLAF6zAviMAF62AviNAF7JAPmiAF7KAPkoAF7TAPoLAF7sAPmCAF7+AviQAF8EAPlDAF8iAviUAF9TAvh0AF9iAviZAF9rAviaAF+LAPnYAF+aAvicAF+pAPlmAF/NAvidAF/XAvieAF/1APmjAF/5AvifAGASAPlgAGAcAPmsAGCBAvigAGCUAPo9AGDHAvilAGDhAPm5AGFEAPnZAGFIAvimAGFMAvinAGFOAvioAGFoAPo+AGF6AviqAGGOAPo/AGGQAPmPAGGkAvitAGGvAviuAGGyAvisAGHeAvivAGHyAPpAAGH2APkNAGIAAPmQAGIQAviyAGIbAvizAGIuAPnSAGJdAvi0AGKxAvi1AGLJAPklAGLPAPlbAGLTAPoCAGLUAvi2AGL8Avi6AGL+APlzAGM9Avi5AGNQAvi3AGNoAvi7AGN7APmkAGODAvi8AGOgAPl1AGOpAvjBAGPFAvjAAGPkAvi9AGQiAvi/AGRpAvjDAGR3AvjGAGR+AvjEAGSaAPmRAGSdAvjFAGTEAPkwAGVPAPpBAGVsAvjJAGV4APlpAGWZAPm+AGXFAPmDAGXiAPpCAGXjAvjLAGYTAPngAGZJAvjNAGZ0APoSAGaIAPnFAGaRAPpDAGacAvjVAGa0APoGAGbGAPmLAGb0APkBAGb4AvjMAGcAAvjUAGcXAPkpAGcbAvjZAGchAvjaAGdOAPnhAGdTAvjcAGdeAvjbAGd7APnIAGeFAvjgAGeXAPn0AGfzAPnJAGf6AvjfAGgXAPnaAGgfAvjlAGhSAvjhAGiBAPl6AGiFAPpEAGiOAvjkAGioAPniAGkUAvjmAGlCAvjoAGmjAvjpAGnqAvjqAGoCAPkUAGoTAPlMAGqoAvjrAGrTAPkxAGrbAvjtAGsEAPkdAGshAvjvAGtUAvjxAGtyAvjzAGt3APmMAGufAvj0AGuuAPmlAGu6APlwAGu7Avj2AGxOAvj6AGxnAvj+AGyIAPlyAGy/Avj8AGzMAPloAGzNAvj9AGzlAPnjAG0WAvj/AG0bAPkVAG0eAPoFAG00AvkHAG0+AvkAAG1BAPnKAG1pAvkDAG1qAPkqAG13APpFAG14AvkEAG2FAvkFAG3LAPn1AG3aAPlNAG3qAPnWAG35AvkOAG4aAPpGAG4vAvkIAG5uAvkJAG6cAPnLAG66APnsAG7HAvkMAG7LAvkLAG7RAPkEAG8PAPlOAG8iAPpHAG8jAPmSAG9uAvkPAG/GAvkSAG/rAPkiAG/+APmEAHAbAvkVAHAeAvkUAHA5AvkTAHBKAvkXAHBwAvg1AHB3AvkZAHB9AvkYAHCZAPn7AHCtAvkaAHDIAPmfAHDZAPkWAHFFAvkcAHFJAPmTAHFuAPpIAHGcAvkeAHHOAPnAAHHQAPnuAHIQAPkyAHIbAPkeAHIoAvkgAHIrAPpJAHI1AvkhAHJQAvkiAHJiAPlGAHKAAvkkAHKVAvklAHLAAPn6AHL8APkrAHMqAPoWAHN1APmnAHN6AvkoAHOHAPlhAHOLAvkpAHOlAvkrAHOyAPmtAHPeAPkXAHQGAPnkAHQJAPnMAHQiAPpKAHRHAvkuAHRcAvkvAHRpAPmuAHRxAvkwAHSFAvkxAHSJAPmUAHSYAPnvAHTKAvkyAHUkAvk0AHU+Avk2AHVZAPnNAHVlAPl2AHVwAPliAHXiAPnlAHYQAvk6AHZCAPnBAHZpAPkOAHbKAPoXAHbnAPkzAHb0AvlAAHcBAPltAHceAvlFAHcfAvlGAHdKAvlIAHeLAvlKAHhOAvlOAHhrAPnOAHiMAPk7AHiRAPpLAHjKAPlHAHjMAvlQAHj7APlkAHkqAPmFAHk8APoYAHk+APpMAHlIAPpOAHlJAPpNAHlQAPpPAHlWAPpQAHldAPpRAHleAPoZAHllAPoaAHl/APk8AHmNAPpSAHmOAPpTAHmPAPobAHmuAPm2AHnKAPmVAHnrAvlXAHocAPlWAHpAAPpUAHpKAvlaAHpPAvlbAHqBAPpVAHrLAPn3AHruAvlfAHsgAPn4AHvAAPpWAHvGAvliAHvJAvljAHw+APmmAHxgAPlEAHySAPn5AHy+APodAHzSAvlmAHzWAPoDAHzjAvlpAHznAPl7AHzoAvloAH0AAvlqAH0QAPnPAH0iAPlqAH0vAPlPAH1jAvlsAH2gAPk9AH2+APlXAH3HAvluAH30APmWAH4CAvlvAH4JAPpYAH43APlQAH5BAPpZAH5FAvlwAH9yAPpaAH95APnmAH96Avl2AH+FAPkPAH+VAvl4AH+aAPmvAH+9APoeAH/6Avl5AIABAPk0AIAFAPpbAIBGAPmwAIBgAvl9AIBvAPmXAIBwAvl/AIB+APlFAICLAPlTAICtAvjWAICyAvmCAIEDAvmDAIE+AvmFAIHYAPkmAIHoAPn2AIHtAPpcAIIBAviTAIIEAvmMAIJvAPl8AIJ5APpdAIKLAvmQAIKRAvmPAIKdAvmRAIKxAvmTAIKzAvmUAIK9AvmVAILlAPl0AILmAvmWAIMdAvmZAIMjAvmcAIM2APn+AINTAvmgAINjAvmaAIOtAvmbAIO9AvmdAIPJAPk+AIPKAvmhAIPMAvmiAIPcAvmjAIPnAvmeAIPxAPlYAIQ9APkYAIRJAPluAIRXAPpfAITuAPmZAITxAvmoAITzAvmpAIT8APnCAIUWAvmqAIVkAvmsAIXNAPkjAIX6APnwAIYGAPk1AIYSAPogAIYtAPkfAIY/APkQAIZQAvmzAIZcAPk2AIZnAvm1AIZpAvm2AIaIAvm4AIapAvm3AIbiAvm6AIcOAvm5AIcoAvm8AIdrAvm9AId5Avm7AIeGAvm+AIe6APkRAIfhAvnAAIgBAvnBAIgfAPknAIhMAPoIAIhgAvnDAIhjAvnEAIjCAPmgAIjPAPnnAIjXAvnGAIjeAvnHAIjhAPnoAIj4APkSAIj6AvnJAIkQAPpgAIlkAPkkAImLAPoKAImWAPphAIqgAvnPAIqqAPlvAIrSAPl9AIrWAPlBAIrtAvnQAIr4APoiAIr+APldAIsBAPpiAIs5APpjAItYAPn8AIuAAPlaAIuKAvnRAIxIAPkAAIxVAvnSAIyrAvnUAIzBAvnVAIzCAPlIAIzIAPkDAIzTAPpkAI0IAPplAI0bAvnWAI13AvnXAI28AvnbAI3LAvnaAI3vAPk3AI3wAvncAI7KAPkCAI7UAvneAI8mAPmYAI8qAPnXAI84AvnfAI87APoHAI9iAPmNAI+eAvmNAI+wAPlxAI+2APpmAJAjAPmaAJA4APolAJB8APnDAJCPAPkTAJCUAvniAJDOAPksAJDxAvnjAJD9APomAJERAvnkAJEbAvnmAJFqAPkZAJG0APm3AJHMAPnpAJHPAPl+AJHRAPkKAJI0APmxAJI4AvnnAJJ8AvnqAJLXAvnoAJLYAvnpAJMEAPk/AJNKAPmbAJP5AvnrAJQVAvnsAJWLAvnuAJWtAPmGAJW3AvnwAJYuAPnGAJZLAPlRAJZNAPoJAJZ1APlZAJZ4APnTAJaGAPncAJajAPnxAJa4APm4AJbDAvnzAJbiAPnqAJbjAPpoAJb2APmyAJb3APlJAJcjAvn1AJcyAPk4AJdIAPmzAJdWAPocAJfgAvn6AJf/APppAJgLAvn+AJgYAPm0AJgpAvoAAJg7APpqAJheAPnQAJjiAvoCAJjvAPoqAJj8APorAJkoAPosAJkpAvoEAJmnAvoFAJnCAvoGAJnxAPkaAJn+AvoHAJpqAPmHAJsSAvoKAJtvAPk5AJxAAvoLAJxXAPnyAJz9AvoMAJ1nAvoPAJ20APotAJ36APk6AJ4eAPkgAJ5/APlAAJ6XAPmIAJ6fAPnzAJ67AvoVAJ7OAPmJAJ75AvoXAJ7+AvoYAJ8FAvoZAJ8PAvoaAJ8WAvobAJ87AvocAJ+NAPnEAJ+cAPkHAP9BAP8hAP9CAP8iAP9DAP8jAP9EAP8kAP9FAP8lAP9GAP8mAP9HAP8nAP9IAP8oAP9JAP8pAP9KAP8qAP9LAP8rAP9MAP8sAP9NAP8tAP9OAP8uAP9PAP8vAP9QAP8wAP9RAP8xAP9SAP8yAP9TAP8zAP9UAP80AP9VAP81AP9WAP82AP9XAP83AP9YAP84AP9ZAP85AP9aAP86AQQoAQQAAQQpAQQBAQQqAQQCAQQrAQQDAQQsAQQEAQQtAQQFAQQuAQQGAQQvAQQHAQQwAQQIAQQxAQQJAQQyAQQKAQQzAQQLAQQ0AQQMAQQ1AQQNAQQ2AQQOAQQ3AQQPAQQ4AQQQAQQ5AQQRAQQ6AQQSAQQ7AQQTAQQ8AQQUAQQ9AQQVAQQ+AQQWAQQ/AQQXAQRAAQQYAQRBAQQZAQRCAQQaAQRDAQQbAQREAQQcAQRFAQQdAQRGAQQeAQRHAQQfAQRIAQQgAQRJAQQhAQRKAQQiAQRLAQQjAQRMAQQkAQRNAQQlAgEiAvgDAgUcAvgSAgUlAvkbAgVLAvgWAgY6AvgNAggEAvnZAgjeAvndAgosAvg0AgtjAvg4AhTkAvhZAhaoAvhgAhbqAvhhAhnIAvhsAhsYAvhxAh0LAvj4Ah3kAvh7Ah3mAvh9AiGDAviJAiGfAvk5AiMxAviRAibUAvikAisMAvi4AivxAvi+AjAKAvjKAjK4AviXAjNfAvmAAjOTAvmJAjOcAvmKAjPDAvjdAjRtAvjjAjajAvjsAjinAvjwAjqNAvj3Ajr6Avj5Ajy8Avj7Aj0eAvkGAj7RAvkNAj9eAvkQAj+OAvkRAkJjAvkdAkOrAvkfAkYIAvkjAkc1AvkmAkgUAvknAkw2Avk1AkySAvk3Ak+hAvk7Ak+4Avk8AlBEAvk9AlDyAvlCAlDzAvlBAlEZAvlDAlEzAvlEAlQdAvlNAlYmAvlSAlaaAvlUAlbFAvlVAll8AvlcAlqnAvldAlurAvlhAlyAAvllAl+GAvlrAmHaAviYAmIoAvlyAmJHAvlzAmLZAvl1AmM+Avl3AmTaAvl7AmUjAvl8AmWoAvl+AmenAvmHAme1AvmIAms8AvmXAmw2AvmkAmzVAvmmAm1rAvmlAm8sAvmtAm+xAvmwAnDSAvmxAnPKAvmrAnZnAvnFAniuAvnLAnlmAvnMAnyoAvnTAn8vAvnYAoXSAvngAoXtAvnhAocuAvnlAov6AvntAo13AvnxApFFAvn2ApHfAvgcApIaAvn3ApQKAvn7ApSWAvn9ApW2AvoBApswAvoJAqDOAvoQAqEFAvoSAqIOAvoTAqKRAvoUAqOSAviPAqYAAvod"
_UCD_OLD = "AAAAAAIgAAIiAAIzAAJQAAKtAAKwAALuAAMAAANPAANgAANvAAN0AAN1AAN6AAN6AAN+AAN+AAOEAAOKAAOMAAOMAAOOAAOhAAOjAAPOAAPQAAP2AAQAAASGAASIAATOAATQAAT1AAT4AAT5AAUAAAUPAAUxAAVWAAVZAAVfAAVhAAWHAAWJAAWKAAWRAAWhAAWjAAW5AAW7AAXEAAXQAAXqAAXwAAX0AAYMAAYMAAYbAAYbAAYfAAYfAAYhAAY6AAZAAAZVAAZgAAbtAAbwAAb+AAcAAAcNAAcPAAcsAAcwAAdKAAeAAAexAAkBAAkDAAkFAAk5AAk8AAlNAAlQAAlUAAlYAAlwAAmBAAmDAAmFAAmMAAmPAAmQAAmTAAmoAAmqAAmwAAmyAAmyAAm2AAm5AAm8AAm8AAm+AAnEAAnHAAnIAAnLAAnNAAnXAAnXAAncAAndAAnfAAnjAAnmAAn6AAoCAAoCAAoFAAoKAAoPAAoQAAoTAAooAAoqAAowAAoyAAozAAo1AAo2AAo4AAo5AAo8AAo8AAo+AApCAApHAApIAApLAApNAApZAApcAApeAApeAApmAAp0AAqBAAqDAAqFAAqLAAqNAAqNAAqPAAqRAAqTAAqoAAqqAAqwAAqyAAqzAAq1AAq5AAq8AArFAArHAArJAArLAArNAArQAArQAArgAArgAArmAArvAAsBAAsDAAsFAAsMAAsPAAsQAAsTAAsoAAsqAAswAAsyAAszAAs2AAs5AAs8AAtDAAtHAAtIAAtLAAtNAAtWAAtXAAtcAAtdAAtfAAthAAtmAAtwAAuCAAuDAAuFAAuKAAuOAAuQAAuSAAuVAAuZAAuaAAucAAucAAueAAufAAujAAukAAuoAAuqAAuuAAu1AAu3AAu5AAu+AAvCAAvGAAvIAAvKAAvNAAvXAAvXAAvnAAvyAAwBAAwDAAwFAAwMAAwOAAwQAAwSAAwoAAwqAAwzAAw1AAw5AAw+AAxEAAxGAAxIAAxKAAxNAAxVAAxWAAxgAAxhAAxmAAxvAAyCAAyDAAyFAAyMAAyOAAyQAAySAAyoAAyqAAyzAAy1AAy5AAy+AAzEAAzGAAzIAAzKAAzNAAzVAAzWAAzeAAzeAAzgAAzhAAzmAAzvAA0CAA0DAA0FAA0MAA0OAA0QAA0SAA0oAA0qAA05AA0+AA1DAA1GAA1IAA1KAA1NAA1XAA1XAA1gAA1hAA1mAA1vAA2CAA2DAA2FAA2WAA2aAA2xAA2zAA27AA29AA29AA3AAA3GAA3KAA3KAA3PAA3UAA3WAA3WAA3YAA3fAA3yAA30AA4BAA46AA4/AA5bAA6BAA6CAA6EAA6EAA6HAA6IAA6KAA6KAA6NAA6NAA6UAA6XAA6ZAA6fAA6hAA6jAA6lAA6lAA6nAA6nAA6qAA6rAA6tAA65AA67AA69AA7AAA7EAA7GAA7GAA7IAA7NAA7QAA7ZAA7cAA7dAA8AAA9HAA9JAA9qAA9xAA+LAA+QAA+XAA+ZAA+8AA++AA/MAA/PAA/PABAAABAhABAjABAnABApABAqABAsABAyABA2ABA5ABBAABBZABCgABDFABDQABD4ABD7ABD7ABEAABFZABFfABGiABGoABH5ABIAABIGABIIABJGABJIABJIABJKABJNABJQABJWABJYABJYABJaABJdABJgABKGABKIABKIABKKABKNABKQABKuABKwABKwABKyABK1ABK4ABK+ABLAABLAABLCABLFABLIABLOABLQABLWABLYABLuABLwABMOABMQABMQABMSABMVABMYABMeABMgABNGABNIABNaABNhABN8ABOgABP0ABQBABZ2ABaAABacABagABbwABcAABcMABcOABcUABcgABc2ABdAABdTABdgABdsABduABdwABdyABdzABeAABfcABfgABfpABgAABgOABgQABgZABggABh3ABiAABipAB4AAB6bAB6gAB75AB8AAB8VAB8YAB8dAB8gAB9FAB9IAB9NAB9QAB9XAB9ZAB9ZAB9bAB9bAB9dAB9dAB9fAB99AB+AAB+0AB+2AB/EAB/GAB/TAB/WAB/bAB/dAB/vAB/yAB/0AB/2AB/+ACAAACBSACBXACBXACBfACBjACBqACBxACB0ACCOACCgACCxACDQACDqACEAACE6ACE9ACFLACFTACGDACGQACPOACQAACQmACRAACRKACRgACT+ACUAACYTACYWACYXACYZACZ9ACaAACaJACcBACcEACcGACcJACcMACcnACcpACdLACdNACdNACdPACdSACdWACdWACdYACdeACdhACeUACeYACevACexACe+ACfQACfrACfwACr/AC6AAC6ZAC6bAC7zAC8AAC/VAC/wAC/7ADAAADA/ADBBADCWADCZADD/ADEFADEsADExADGOADGQADG3ADHwADIcADIgADJDADJRADJ7ADJ/ADLLADLQADL+ADMAADN2ADN7ADPdADPgADP+ADQAAE21AE4AAJ+lAKAAAKSMAKSQAKTGAKwAANejAOAAAPotAPowAPpqAPsAAPsGAPsTAPsXAPsdAPs2APs4APs8APs+APs+APtAAPtBAPtDAPtEAPtGAPuxAPvTAP0/AP1QAP2PAP2SAP3HAP3wAP38AP4AAP4PAP4gAP4jAP4wAP5GAP5JAP5SAP5UAP5mAP5oAP5rAP5wAP50AP52AP78AP7/AP7/AP8BAP++AP/CAP/HAP/KAP/PAP/SAP/XAP/aAP/cAP/gAP/mAP/oAP/uAP/5AP/9AQMAAQMeAQMgAQMjAQMwAQNKAQQAAQQlAQQoAQRNAdAAAdD1AdEAAdEmAdEqAdHdAdQAAdRUAdRWAdScAdSeAdSfAdSiAdSiAdSlAdSmAdSpAdSsAdSuAdS5AdS7AdS7AdS9AdTAAdTCAdTDAdTFAdUFAdUHAdUKAdUNAdUUAdUWAdUcAdUeAdU5AdU7AdU+AdVAAdVEAdVGAdVGAdVKAdVQAdVSAdajAdaoAdfJAdfOAdf/AgAAAqbWAvgAAvodDgABDgABDgAgDgB/DwAAD//9EAAAEP/9"
# END GENERATED unicode-fold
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
def _fs_casefold(cp):
    # cap_fs_casefold: the full case folding of cp, [] if it folds to itself.
    i = _ucd_find(_UCD_FOLD, 16, cp, 4)
    if i < 0: return []
    return [x for x in (_ucd_val(_UCD_FOLD, i * 16 + 4 + 4 * k, 4) for k in range(3)) if x]
def _fs_key_cp(cp, strip, out):
    # cap_fs_key_cp: the fold key of cp (case folding, or else canonical decomposition, repeatedly;
    # with strip, nothing for a default-ignorable code point), appended to out.
    if strip and _ucd_range(_UCD_IGNORE, 8, cp) >= 0: return
    f = _fs_casefold(cp)
    if f:
        for x in f: _fs_key_cp(x, strip, out)
        return
    d = []
    _ucd_decompose(cp, d)
    if d == [cp]: out.append(cp); return
    for x in d: _fs_key_cp(x, strip, out)
def _fs_cps(b):
    # The code points of the bytes b, or None if they are not valid UTF-8.
    out, i = [], 0
    while i < len(b):
        if b[i] < 0x80: out.append(b[i]); i += 1; continue
        k, cp = _utf8_seq(b, i)
        if not k: return None
        out.append(cp); i += k
    return out
def _fs_fold_key(b, strip):
    # cap_fs_fold_key: the fold key of the name b in canonical order, or None.
    cps = _fs_cps(b)
    if cps is None: return None
    out = []
    for cp in cps: _fs_key_cp(cp, strip, out)
    for i in range(1, len(out)):
        j = i
        while j > 0 and _ucd_ccc(out[j]) != 0 and _ucd_ccc(out[j - 1]) > _ucd_ccc(out[j]):
            out[j], out[j - 1] = out[j - 1], out[j]; j -= 1
    return out
def _fs_sole_spelling(b):
    # cap_fs_sole_spelling: whether the name b is the only spelling of its fold key, ignorables aside.
    cps = _fs_cps(b)
    if cps is None: return False
    prev = 0
    for cp in cps:
        i = _ucd_range(_UCD_FOLDCLASS, 9, cp)
        f = _ucd_val(_UCD_FOLDCLASS, i * 9 + 8, 1) if i >= 0 else 0
        if f == 1 or (f == 2 and len(cps) > 1): return False
        cc = _ucd_ccc(cp)
        if cc and prev and cc != prev: return False
        prev = cc
    return True
def _fs_fold_probe(b, ignorable):
    # cap_fs_fold_probe: b with one code point replaced by a spelling every kernel folds together
    # with it, or (ignorable) with U+00AD after its first code point; None if none.
    i = 0
    while i < len(b):
        if b[i] < 0x80: k, cp = 1, b[i]
        else:
            k, cp = _utf8_seq(b, i)
            if not k: return None
        alt = []
        if ignorable: alt = [cp, 0xAD]
        elif _ucd_range(_UCD_OLD, 8, cp) >= 0:
            j = _ucd_find(_UCD_PARTNER, 8, cp, 4)
            if j >= 0: alt = [_ucd_val(_UCD_PARTNER, j * 8 + 4, 4)]
            else:
                key = []
                _fs_key_cp(cp, False, key)
                if 1 <= len(key) <= 3 and key != [cp] and all(x not in (0, 0x2F) and _ucd_range(_UCD_OLD, 8, x) >= 0 for x in key):
                    alt = key
        if alt:
            probe = b[:i] + "".join(chr(x) for x in alt).encode("utf-8") + b[i + k:]
            if len(probe) <= 255: return probe
            if ignorable: return None
        i += k
    return None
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
    return ascii_only or (_ucd_is_nfc(cps) and _bf_images_ok(b))
def _device_stem(w):
    # cap_device_stem: w (upper-cased ASCII bytes) is a Windows device name.
    if w in (b"CON", b"PRN", b"AUX", b"NUL", b"CONIN$", b"CONOUT$"): return True
    return len(w) >= 4 and w[:3] in (b"COM", b"LPT") and (
        (len(w) == 4 and 0x30 <= w[3] <= 0x39) or (len(w) == 5 and w[3] == 0xC2 and w[4] in (0xB9, 0xB2, 0xB3)))
def _bf_images_ok(b):
    # cap_bf_images_ok: under each code page of BFMAP, the name's best-fit image does not begin
    # with '-', is not a device name, and is not an 8.3 alias NAME~N.
    t, recs = _UCD_BFMAP, len(_UCD_BFMAP) // 9
    for k in range(15):
        img, i, changed = bytearray(), 0, False
        while i < len(b):
            if b[i] < 0x80: img.append(b[i]); i += 1; continue
            n, cp = _utf8_seq(b, i)
            if not n: return False
            lo, hi, at = 0, recs - 1, -1
            while lo <= hi:
                mid = (lo + hi) // 2
                v = _ucd_val(t, mid * 9, 4)
                if v < cp: lo = mid + 1
                else:
                    if v == cp: at = mid
                    hi = mid - 1
            byte = -1
            r = at
            while 0 <= r < recs and _ucd_val(t, r * 9, 4) == cp and byte < 0:
                if (_ucd_val(t, r * 9 + 6, 3) >> k) & 1: byte = _ucd_val(t, r * 9 + 4, 2)
                r += 1
            if byte >= 0: img.append(byte); changed = True
            else: img += b[i:i + n]
            i += n
        if not changed: continue
        img = bytes(img)
        if img[:1] == b"-": return False
        stem = img.split(b".")[0].rstrip(b" ")
        if _device_stem(bytes(c - 32 if 0x61 <= c <= 0x7A else c for c in stem)): return False
        dot = img.rfind(b".")
        base = img if dot < 0 else img[:dot]
        tilde = base.rfind(b"~")
        # Lengths in characters, not bytes: an unconvertible character becomes one default byte.
        chars = lambda bs: sum((c & 0xC0) != 0x80 for c in bs)
        if 1 <= tilde and chars(base[:tilde]) <= 6 and 2 <= len(base) - tilde <= 7 and (dot < 0 or chars(img[dot + 1:]) <= 3) and \
                0x31 <= base[tilde + 1] <= 0x39 and base[tilde + 1:].isdigit() and b"~" not in base[:tilde]:
            return False
    return True
def b_validate_name(t):
    return t if _name_ok(t) else None
def b_path_join(*ps): return "/".join(ps)
def b_path_text(p): return p
def b_path_name(p): return p.rsplit("/", 1)[-1]
def b_path_parent(p): return p.rsplit("/", 1)[0] if "/" in p else None
def b_validate_path(t):
    # one or more names joined by '/': never absolute, never empty, never up (CWE-22)
    if not t or len(t) > 4096: return None
    return t if all(_name_ok(seg) for seg in t.split("/")) else None
def b_validate_range(t, lo, hi):
    v = b_validate_int(t)
    return v if v is not None and lo <= v <= hi else None
def b_taint(s): return s
def b_sql_query(tmpl, *a): b_println("[sql] " + b_escape_log(tmpl) + "".join(" $%d=%s" % (i + 1, b_escape_log(x)) for i, x in enumerate(a)))
def b_run(prog, *a):
    # An int argument is an Arg too: the compiler converts it (sink types, S3).
    a = [b_int_to_str(x) if isinstance(x, int) else x for x in a]
    b_println("[run] " + b_escape_log(prog) + "".join(" argv[%d]=%s" % (i + 1, b_escape_log(x)) for i, x in enumerate(a)))
def b_secret_env(n, mx):
    # only a portable name: "A=X" would match the entry "A=X=...", the variable A (E8)
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", n): return None
    if mx < 0 or mx > (1 << 20): _panic("secret_env() limit outside 0..1 MiB", "CWE-789")
    if _env_secure_process(): return None
    value = os.environ.get(n)
    if value is not None and _filesystem_bytes_len(value) > mx:
        _panic("secret environment value exceeds explicit byte limit", "CWE-789")
    return value
# Environment (docs/proposals/ENV-CAPABILITY-V0.1.md), as cap_host_env and cap_env_get.
class _Env:
    __slots__ = ("names", "closed")
    def __init__(self, names): self.names, self.closed = names, False
def _env_names(r):
    out = r.split(",")
    if not 1 <= len(out) <= 32 or len(set(out)) != len(out): return None
    if not all(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,127}", w) for w in out): return None
    return out
def _env_secure_process():
    # AT_SECURE (23) from /proc/self/auxv, as the runtimes; true if it cannot be read. On
    # macOS, where the C runtime asks issetugid(), compare real and effective IDs.
    if sys.platform == "darwin": return os.getuid() != os.geteuid() or os.getgid() != os.getegid()
    try:
        with open("/proc/self/auxv", "rb") as f: a = f.read()
    except OSError: return True
    for i in range(0, len(a) - 15, 16):
        k, v = int.from_bytes(a[i:i + 8], "little"), int.from_bytes(a[i + 8:i + 16], "little")
        if k == 23: return v != 0
        if k == 0: break
    return False
def b_host_env(names):
    ns = _env_names(names)
    if ns is None: _panic("host_env() names refused at run time (the checker and the runtime disagree)", "CWE-732")
    if _env_secure_process(): return None
    return _Env(ns)
def b_env_get(e, n, mx):
    if not isinstance(e, _Env): _panic("host handle of the wrong kind", "CWE-843")
    if e.closed: _panic("env_get() on a closed Environment", "CWE-672")
    if n not in e.names: _panic("env_get() reads a variable this Environment does not grant", "CWE-862")
    if mx < 0 or mx > (1 << 20): _panic("env_get() limit outside 0..1 MiB", "CWE-789")
    value = os.environb.get(n.encode("latin-1"))
    if value is None: return None
    if len(value) > mx: _panic("environment value exceeds explicit byte limit", "CWE-789")
    return value.decode("latin-1")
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
    "append": lambda r, a: f"_bb_append({r}, {a[0]})",
    "freeze": lambda r, a: f"_bb_freeze({r})",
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


class Flow:
    """The checker's rules for results held in variables (compiler/checker.cap, "ignored results
    held in variables"), over stage 0's tree, in the order the checker visits it. A store is
    "certain" when stage 0 knows from the declarations that the value is an enum or an optional
    one (it refuses the program when such a store is lost), and "maybe" when it is a call whose
    type it cannot tell (it keeps a check after the store, Gen.guard). Lost means: its name's
    scope ends, or the name is stored to again in the same straight-line region, while the store
    is pending (no expression has read the name since). Branches and loops are treated as the
    checker treats them: a read anywhere after the store counts, a store in another block replaces
    the pending one without an error, and a loop's reads anywhere count after it."""

    def __init__(self, gen):
        self.g = gen
        self.region = 0

    def function(self, params, body):
        self.pending = {}       # name -> (certain, key, region, what)
        self.types = {}         # local -> the head of its declared type
        self.scopes = []        # [names declared, region]
        self.push()
        for p in params:
            self.scopes[-1][0].add(p)
        self.block(body)
        self.pop()

    def push(self, region=None):
        if region is None:
            self.region += 1
            region = self.region
        self.scopes.append([set(), region])

    def pop(self):
        names, _r = self.scopes.pop()
        for n in names:
            if n in self.pending:
                self.lost(n, "nothing reads it")

    def cur(self):
        return self.scopes[-1][1]

    def local(self, n):
        return any(n in sc[0] for sc in self.scopes)

    def lost(self, n, why):
        certain, key, _r, what = self.pending.pop(n)
        if certain:
            self.g.ignored(f"'{n}' holds {what}, and {why}, so the result is ignored")
        self.g.guards.add(key)

    def store(self, n, key, value, certain):
        if n.startswith("$"): return
        if n in self.pending and self.pending[n][2] == self.cur():
            self.lost(n, "this replaces it before anything reads it")
        self.pending.pop(n, None)
        if self.g.call_like(value):
            what = f"the value {self.g.call_text(value)} returned"
            self.pending[n] = (certain, key, self.cur(), what)

    def reads(self, x):
        for n in list(self.pending):
            if _reads_name(x, n):
                del self.pending[n]
        for clo in _closures(x):
            # A closure is a function of its own (the checker lowers it to one).
            saved = (self.pending, self.types, self.scopes)
            self.function(clo[1], clo[2])
            self.pending, self.types, self.scopes = saved

    def kind(self, x):
        return self.g.result_kind(x, self.local)

    def block(self, stmts, region=None):
        self.push(region)
        for st in stmts:
            self.stmt(st)
        self.pop()

    def stmt(self, st):
        k = st[0]
        if k == "block":
            self.block(st[1])
        elif k == "decl":
            self.reads(st[2])
            self.scopes[-1][0].add(st[1])
            self.types[st[1]] = st[3] if len(st) > 3 else None
            init = st[2]
            certain = self.g.call_like(init) and len(st) > 3 and st[3] in self.g.enums
            self.store(st[1], id(st), init, certain)
        elif k == "assign":
            tgt, op, rhs = st[1], st[2], st[3]
            if op == "=" and tgt[0] == "var" and self.local(tgt[1]):
                self.reads(rhs)
                certain = self.g.call_like(rhs) and (self.types.get(tgt[1]) in self.g.enums or self.kind(rhs) == "enum")
                self.store(tgt[1], id(st), rhs, certain)
            else:
                self.reads(tgt)
                self.reads(rhs)
        elif k in ("expr", "return"):
            if st[1] is not None:
                self.reads(st[1])
        elif k == "if":
            cond = st[1]
            if isinstance(cond, tuple) and cond[0] == "let":
                self.reads(cond[2])
                self.push()
                self.scopes[-1][0].add(cond[1])
                self.store(cond[1], id(st), cond[2], self.kind(cond[2]) == "enum")
                self.block(st[2])
                self.pop()
            else:
                self.reads(cond)
                self.block(st[2])
            if st[3] is not None:
                self.block(st[3])
        elif k == "while":
            self.reads(st[1])
            self.block(st[2])
            self.loop(st)
        elif k == "for":
            self.push()
            self.stmt(st[1])
            self.reads(st[2])
            here = self.scopes[-1][1]
            self.region += 1
            self.scopes[-1][1] = self.region     # the step: a region of its own
            self.stmt(st[3])
            self.scopes[-1][1] = here
            self.block(st[4])
            self.loop(st)
            self.pop()
        elif k == "match":
            self.reads(st[1])
            for ci, (v, binds, body) in enumerate(st[2]):
                if v is None:
                    self.block(body)
                    continue
                self.push()
                for i, b in enumerate(binds):
                    self.scopes[-1][0].add(b)
                    # The payload's type is not known here: a check, never a refusal.
                    self.store(b, (id(st), v, i), st[1], False)
                self.block(body)
                self.pop()

    def loop(self, st):
        for n in list(self.pending):
            if _reads_name(st, n):
                del self.pending[n]


def _reads_name(t, name):
    """Whether t reads the local `name`: any use but as the target of a plain `=` (the checker's
    reads_name)."""
    if isinstance(t, tuple):
        if not t: return False
        if t[0] in ("var", "lvar", "cvar") and len(t) >= 2 and t[1] == name:
            return True
        if t[0] == "assign" and len(t) == 4 and t[2] == "=" and isinstance(t[1], tuple) and t[1][:1] == ("var",):
            return _reads_name(t[3], name)
        return any(_reads_name(c, name) for c in t)
    if isinstance(t, list):
        return any(_reads_name(c, name) for c in t)
    return False


def _closures(t):
    """The closures written in an expression, outermost first (a closure's own closures are
    found when its body is analysed)."""
    out = []
    def walk(x):
        if isinstance(x, tuple):
            if x[:1] == ("closure",):
                out.append(x)
                return
            for c in x: walk(c)
        elif isinstance(x, list):
            for c in x: walk(c)
    walk(t)
    return out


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
        self.guards = set()     # stores the flow pass found lost unread, which may be enums (Flow)
        self.methods = set()
        self.out = [PRELUDE]
        self.tmp = 0
        self.loops = []
        self.scopes = [set()]   # names of locals in scope: a local may share an enum's name
        self.const_text = set() # constants whose value is fixed text
        self.fns = set()        # the program's functions and policies
        self.cur_file = None    # the file of the function being translated (None: a constant)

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

    def visible(self, name, file):
        """Whether a function or policy can be named from `file`: one of its own, or exported.
        Another file's private names are invisible, and a local may use one (decl.import)."""
        if name not in self.fns: return False
        home, exported = FN_FILES[name]
        return file is None or home == file or exported or _in_seachest(home)

    def held(self, name, file):
        """What a variable of a function type called `name`, declared in `file`, would take the
        place of, as the checker's declare() words it, or "" when the name is free."""
        if name in BUILTINS: return "a builtin function"
        if self.visible(name, file): return "a function"
        if self.visible(POL + name, file): return "a policy"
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
        if k == "newlist":
            return f"_new_list_filled({self.e(x[1])}, {self.e(x[2])})"
        if k == "lit":
            return x[1]
        if k == "var" or k == "cvar" or k == "lvar":
            if k == "var" and (POL + x[1]) in self.fns and not any(x[1] in sc for sc in self.scopes):
                # No named function is a value, and a policy must never be one: a value could
                # be called anywhere (decision 4 of 14 December 2026), as the checker refuses.
                raise SystemExit(f"{self.cur_file or '<constants>'}: error[CWE-862]: policy '{x[1]}' is not a value: "
                                 "a policy is evaluated only by authorize")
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
                vals = self.log_args(x[3], LOG_ENUMS.get((x[1][1], x[2]), ()))
                return f"_Enum({x[2]!r}, [{', '.join(self.e(a) for a in vals)}])"
            if x[2] in self.methods:
                # A user method's LogText parameters, where every struct that has a method of
                # this name agrees on them (the receiver's type is not known here).
                sigs = LOG_METHODS.get(x[2], set())
                if len(sigs) == 1 and x[2] not in METHODS:
                    x = (x[0], x[1], x[2], self.log_args(x[3], next(iter(sigs))))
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
            if x[2] not in METHODS:
                raise SystemExit(f"stage0: no function, method or builtin method '{x[2]}' for this call")
            return METHODS[x[2]](self.e(x[1]), [self.e(a) for a in x[3]])
        if k == "call" and x[1] == "$argnat":
            return f"_argnat({self.e(x[2][0])})"
        if k == "call" and x[1] == "run" and x[1] in BUILTINS and not any(x[1] in sc for sc in self.scopes):
            # Numbers in run() arguments (int_to_str() or an interpolation) are checked (S3a).
            def nat(t):
                if isinstance(t, tuple) and len(t) == 3 and t[0] == "call" and t[1] in ("int_to_str", "to_text") and isinstance(t[2], list) and len(t[2]) == 1:
                    return ("call", "$argnat", [t[2][0]])
                if isinstance(t, tuple):
                    return tuple(nat(c) for c in t)
                if isinstance(t, list):
                    return [nat(c) for c in t]
                return t
            return f"b_run({', '.join(self.e(a) if i == 0 else self.e(nat(a)) for i, a in enumerate(x[2]))})"
        if k == "call":
            if x[1] not in BUILTINS and not self.visible(x[1], self.cur_file) and any(x[1] in sc for sc in self.scopes):
                # A call through a local of function type. The checker gives no such local the
                # name of a builtin, or of a function or policy that its file can see, so a call
                # of one of those names is never this, whatever a local of another type is called
                # (a local `to_text` used to take over interpolation here too, and a string named
                # like a function was called). Another file's private function is invisible here,
                # so a local may have its name, and the call is the local's.
                return f"u_{x[1]}({', '.join(self.e(a) for a in x[2])})"
            if x[1] not in BUILTINS and (POL + x[1]) in self.fns:
                self.policy_call(x[1])
            fn = ("b_" if x[1] in BUILTINS else "fn_") + x[1]
            if x[1] in ("print", "println") and len(x[2]) == 1:
                return f"{fn}({self.log_enc(x[2][0])})"
            if x[1] == "write_log_file" and x[1] in BUILTINS and len(x[2]) == 2:
                # The log file is a LogText sink too: its text is encoded like a print() argument.
                return f"{fn}({self.e(x[2][0])}, {self.log_enc(x[2][1])})"
            vals = x[2] if x[1] in BUILTINS else self.log_args(x[2], LOG_PARAMS.get(x[1], ()))
            return f"{fn}({', '.join(self.e(a) for a in vals)})"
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
            # LogText fields: declared so, or declared as a type parameter this literal names LogText.
            logf = set(LOG_FIELDS.get(x[1], ()))
            logf |= {f for f, i in LOG_TFIELDS.get(x[1], {}).items() if i in x[3]}
            inits = [(f, ("logwant", v) if f in logf else v) for f, v in x[2]]
            return f"S_{x[1]}({', '.join('u_' + f + '=' + self.e(v) for f, v in inits)})"
        if k == "authorize":
            return f"_authorize(fn_{POL}{x[1]}, [{', '.join(self.e(a) for a in x[2])}])"
        raise SystemExit(f"stage0: cannot translate {k}")

    def policy_call(self, name):
        """A call of a policy: only authorize evaluates one (decision 4 of 14 December 2026, as
        corrected), so every call, in another policy too, is refused before any code runs, as
        the checker's check_call() refuses it. Stage 0 has no checker, so it refuses it here."""
        cur = getattr(self, "cur_fn", None)
        where = f"policy '{cur[len(POL):]}'" if cur and cur.startswith(POL) else (f"'{cur}'" if cur else "a constant's initialiser")
        raise SystemExit(f"{self.cur_file or '<constants>'}: error[CWE-862]: policy '{name}' is called in {where}"
                         f"{' (in a closure)' if getattr(self, 'in_closure', 0) else ''}; a policy is evaluated only by authorize")

    # print() and println() encode every computed part of their argument with escape_log() and
    # leave fixed text as written (the checker's log_encode). Stage 0 has no types, so the parts
    # it cannot tell statically are decided when they are evaluated: LogText and numbers pass,
    # other text is encoded.
    def log_args(self, args, positions):
        """The arguments of a call, those at LogText positions marked as meeting LogText."""
        if not positions:
            return args
        return [("logwant", a) if i in positions else a for i, a in enumerate(args)]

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

    # -- ignored results (decision 5 of 11 December 2026, error[CWE-252]) --
    # Stage 0 has no checker, but a program that drops a Result or another enum (or an optional
    # one) would run in the first compiler it builds, so it refuses what the checker refuses: a
    # call statement (check_stmt's N_EXPR), a match with no case (check_match), and a local,
    # parameter or binding that holds a call's result and is not read before it is lost (the
    # checker's "ignored results held in variables", by the same rules: see Flow below).
    # Without types, it knows what a call returns from the declarations: a function's, or every
    # method of that name. Where that is not enough (a method whose declarations disagree, a
    # generic result, a call of a function value, the value `e?` takes out of a Result, a case
    # binding), the program keeps a check that stops, with CWE-252, if the value is an enum's.
    # It never refuses or stops a program the checker accepts: what it refuses outright it knows
    # to be an enum, and only an enum (or an optional one) is an _Enum when the program runs.

    def ret_kind(self, sigs):
        """"enum" if every declaration returns an enum or an optional one, "no" if none can,
        else "maybe"."""
        kinds = {"maybe" if g else ("enum" if h in self.enums else "no") for h, o, g in sigs}
        if not kinds: return "no"
        return kinds.pop() if len(kinds) == 1 else "maybe"

    def result_kind(self, x, local=None):
        """What a call expression's value can be, for the ignored-results rule. `local` tells
        whether a name is a local (a call of it is a call of a function value)."""
        if not isinstance(x, tuple) or not x: return "no"
        if local is None:
            local = lambda n: any(n in sc for sc in self.scopes)
        if x[0] == "call":
            if x[1] == "_try": return "maybe"          # the Ok value of `e?`
            if local(x[1]): return "maybe"             # a function value
            if x[1] in BUILTINS: return "no"
            return self.ret_kind(FN_RET.get(x[1], set()))
        if x[0] == "method":
            if self.enum_ref(x[1]): return "no"        # a variant written as a value
            # What a built-in method returns (a List's pop) is an element, not an outcome, and
            # not the rule's; where a method of the program's has a built-in's name, the call
            # may be the built-in, so stage 0 leaves it to the checker.
            if x[2] not in self.methods or x[2] in METHODS: return "no"
            return self.ret_kind(METHOD_RET.get(x[2], set()))
        return "no"

    def call_text(self, x):
        if x[0] == "method": return f".{x[2]}()"
        return "?" if x[1] == "_try" else f"{x[1]}()"

    def ignored(self, what):
        raise SystemExit(f"{self.cur_file or '<constants>'}: error[CWE-252]: {what}; match on it")

    def call_like(self, x):
        """Whether x is a call whose value the checker counts as a call's result (holds_call_result):
        a call of a function or function value, a method call, or `e?`."""
        if not isinstance(x, tuple) or not x: return False
        if x[0] == "call": return x[1] not in BUILTINS or x[1] == "_try"
        return x[0] == "method" and not self.enum_ref(x[1]) and x[2] in self.methods and x[2] not in METHODS

    def guard(self, ind, key, name):
        """After a store the flow pass found to be lost unread: stop if it holds an enum."""
        if key in self.guards:
            where = f"{self.cur_file or '<constants>'}: '{name}'"
            self.emit(ind, f"_kept(u_{name}, {where!r})")

    def flow_fn(self, params, body):
        """Runs the checker's rules for results held in variables over one function body."""
        Flow(self).function(params, body)

    def kept(self, x):
        """The Python for an expression statement `x;` under the ignored-results rule."""
        k = self.result_kind(x)
        if k == "enum":
            self.ignored(f"the result of {self.call_text(x)} is an enum and is ignored")
        if k == "maybe":
            return f"_kept({self.e(x)}, {(self.cur_file or '<constants>') + ': ' + self.call_text(x)!r})"
        return self.e(x)

    def stmt(self, ind, s):
        self.cur_ind = ind
        k = s[0]
        if k == "block":
            self.scoped(ind, s[1]) if s[1] else None
        elif k == "decl":
            self.emit(ind, f"u_{s[1]} = {self.e(s[2])}")
            self.scopes[-1].add(s[1])
            self.guard(ind, id(s), s[1])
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
                # Fixed text keeps its mark, so that joined to a LogText field it stays as written.
                rv = self.e(s[3])
                self.emit(ind, f"{right} = {'_Fx(' + rv + ')' if op == '+=' and self.fixed_text(s[3]) else rv}")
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
                if tgt[2] in LOG_FIELD_NAMES and op == "=":
                    # Some struct declares this field LogText: the receiver's own type decides,
                    # when it runs, whether the value meets LogText here (fixed text as written,
                    # computed text encoded), so that a later += joins to LogText.
                    self.emit(ind, f"{receiver}.u_{tgt[2]} = {self.e(('logwant', s[3]))} if {tgt[2]!r} in getattr({receiver}, '_logf', ()) else {rhs}")
                else:
                    self.emit(ind, f"{receiver}.u_{tgt[2]} = {rhs}")
                return
            if tgt[0] == "index":
                self.emit(ind, f"_setidx({self.e(tgt[1])}, {self.e(tgt[2])}, {rhs})")
            else:
                self.emit(ind, f"{self.e(tgt)} = {rhs}")
                if tgt[0] == "var":
                    self.guard(ind, id(s), tgt[1])
        elif k == "expr":
            self.emit(ind, self.kept(s[1]))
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
                self.guard(ind + 1, id(s), cond[1])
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
            subj = s[1]
            if all(v is None for v, _b, _body in s[2]):
                # A match with no case never looks at its subject, which is always an enum
                # (checker: check_match, CWE-252), whatever the subject is.
                what = f"the result of {self.call_text(subj)}" if self.call_like(subj) else "its subject"
                self.ignored(f"this match has no case, so {what} is ignored")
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
                        self.guard(ind + 1, (id(s), v, i), b)
                self.scoped(ind + 1, body, binds or ())
                first = False
        else:
            raise SystemExit(f"stage0: cannot translate statement {k}")

    def program(self, decls):
        self.enums = {d[1] for d in decls if d[0] == "enum"}
        self.fns = {d[1] for d in decls if d[0] == "fn"}
        self.methods = {d[1].split("__", 1)[1] for d in decls if d[0] == "fn" and "__" in d[1]}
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
                if d[1] in LOG_FIELDS:
                    self.emit(1, f"_logf = frozenset({sorted(LOG_FIELDS[d[1]])!r})")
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
                self.cur_file = FN_FILES[d[1]][0]   # never None in a function body
                self.cur_fn = d[1]
                self.flow_fn(d[2], d[3])
                self.emit(0, f"def fn_{d[1]}({', '.join('u_' + p for p in d[2])}):")
                self.fn_body(1, d[3], d[2])
        self.cur_file = None
        self.cur_fn = None
        # After the functions, so constant initialisers may call them. A constant whose value is
        # an integer or Boolean literal has it from the start, as in the compiler's backends:
        # a function called by another constant's initialiser may read it wherever it is declared.
        # A negated integer literal that fits (-1, but not -0x8000000000000000) is one too.
        literal = lambda d: (d[2][0] == "int" or (d[2][0] == "lit" and d[2][1] in ("True", "False"))
                             or (d[2][0] == "neg" and d[2][1][0] == "int" and d[2][1][1] != I64MIN_T))
        for first in (True, False):
            for d in decls:
                if d[0] == "const" and literal(d) == first:
                    self.emit(0, f"u_{d[1]} = {self.e(d[2])}")
        self.emit(0, "if __name__ == '__main__':")
        self.emit(1, "_r = fn_main()")
        self.emit(1, "sys.stdout.flush()")
        self.emit(1, "sys.exit(_main_status(_r))")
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
    for name, (home, _exported) in FN_FILES.items():
        if name in SEACHEST_BUILTIN_TARGETS and home not in SEACHEST_FILES:
            raise SystemExit(f"{home}: error[CWE-494]: '{name}' is a name of Seachest's hash and password "
                             "builtins (lib/seachest/builtins.cap); only Seachest, as this compiler pins it, may declare it")
    with open(out_path, "w", encoding="latin-1") as f:
        try:
            text = Gen().program(decls)
        except RecursionError:
            raise SystemExit(f"{out_path}: nesting is too deep [CWE-674]")
        f.write(text)


if __name__ == "__main__":
    main()
