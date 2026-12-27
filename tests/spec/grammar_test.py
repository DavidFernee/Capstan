#!/usr/bin/env python3
"""The grammar in spec/grammar.ebnf is checked, not just written down.

  (a) The file parses: every production is defined once, everything it uses is defined, every
      production is used, the lexical part is regular and the syntactic part has no left
      recursion.
  (b) Its keyword and punctuator tables are exactly the ones in compiler/lexer.cap, every
      keyword and punctuator is used by the syntactic part, and every terminal of the syntactic
      part is a keyword, a punctuator or a declared contextual word.
  (c) A recogniser built from the grammar (tools/spec/ebnf.py) accepts every program the
      compiler's parser accepts in the repository's test corpus (tests/accept, tests/runtime,
      tests/gc, examples, the compiler's own source, and the tests under tests/reject and
      tests/diagnostics that are refused for a reason other than syntax), and rejects the
      programs the lexer or parser refuses (the tests whose expected message is one of the
      lexer's or parser's, tests/recovery, and the cases written below).

What it does not establish is listed by --report and in spec/annex-a-grammar.md: the limits
the parser applies by counting (nesting, type parameters, syntax errors), the rules it applies
by looking ahead (A.8), and that the grammar accepts nothing else the parser refuses.

Usage: grammar_test.py [--report] [CAPSTANC]
With a compiler, the cases written below are also run through `capstanc check`, to confirm that
the parser refuses each of the bad ones for its syntax and accepts the syntax of the good ones.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "spec"))
import ebnf  # noqa: E402

# Productions that nothing refers to, on purpose.
ROOTS = {"program", "white-space", "line-comment", "block-comment", "contextual-word", "identifier",
         "decimal-literal", "hex-literal", "character-literal", "string-literal", "punctuator",
         "interp-open", "interp-text", "interp-close", "hole-open", "hole-close", "no-space",
         "html-open", "html-text", "html-close", "keyword", "word"}

# Parser messages for rules that a context-free grammar does not express. A test that expects
# one of these is not used as a syntax-error case.
NOT_IN_GRAMMAR = {
    "nesting is too deep": "a limit (Annex C)",
    "a generic declaration takes at most 8 type parameters": "a limit (8.2)",
    "a struct may be either linear or lockable, once": "modifiers of a feature that is not yet stable",
    "a struct cannot be both public and sensitive": "modifiers of a feature that is not yet stable",
    "duplicate sensitive struct modifier": "modifiers of a feature that is not yet stable",
    "duplicate opaque struct modifier": "modifiers of a feature that is not yet stable",
    "duplicate open struct modifier": "modifiers of a feature that is not yet stable",
    "a sensitive, linear or lockable struct cannot be open": "modifiers of a feature that is not yet stable",
    "a sensitive, linear or lockable struct cannot extend another": "modifiers of a feature that is not yet stable",
    "every field of an opaque struct is private": "modifiers of a feature that is not yet stable",
    "unknown HTML content category": "a feature that is not yet stable",
    "import graph exceeds total token budget": "a limit (Annex C)",
}

# Programs the parser accepts (GOOD) and refuses (BAD), for rules the corpus does not exercise.
GOOD = [
    ("shift operators are adjacent '>'", "int main() { int a = 256; return (a >> 2) + (a >>> 3); }"),
    ("closing two type-argument lists", "int main() { List<List<int>> xs = new List<List<int>>(); return xs.len(); }"),
    ("else if chain", "int main() { int a = 1; if (a == 0) { return 1; } else if (a == 1) { return 0; } else { return 2; } }"),
    ("for with a call as its first clause", "void f() { }\nint main() { int i = 0; for (f(); i < 2; i++) { } return i; }"),
    ("function type and closure", "int main() { fn(int) -> int f = |int x| x + 1; fn() -> int g = || 2; return f(1) - g(); }"),
    ("leading zeros", "int main() { return 007 - 7; }"),
    ("hexadecimal with X", "int main() { return 0X0f - 15; }"),
    ("field marks", "struct P { public int x; private int y; int z; }\nint main() { P p = new P{x: 1, y: 2, z: -3}; return p.x + p.y + p.z; }"),
    ("inheritance", "open struct P { public int n; Self up() { self.n += 1; return self; } }\nstruct C extends P offering up { int m; }\nint main() { C c = new C{P: new P{n: 1}, m: 2}; return -(c.up() as P).n + c.m; }"),
    ("its words as names", "struct open { public int extends; }\nint offering(int as) { return as; }\nint main() { open o = new open{extends: 0}; return offering(o.extends); }"),
    ("comment forms", "/* a * b ** / */ int main() { // end\n return 0; } /**/"),
    ("interpolated string", "int main() { int n = 2; string s = $\"a{n}b{{c}}{n + 1}\"; return s.len() - 7; }"),
    ("character literals", "int main() { return 'a' - '\\'' - '\\\\' + '\"' ; }"),
]
BAD = [
    ("'>' '>' with a space is not a shift", "int main() { int a = 256; return a > > 2; }"),
    ("no '*=' operator", "int main() { int a = 2; a *= 2; return a; }"),
    ("declaration without initialiser", "int main() { int a; return 0; }"),
    ("braces are required", "int main() { if (true) return 0; return 1; }"),
    ("no conditional operator", "int main() { return true ? 1 : 0; }"),
    ("no prefix increment", "int main() { int a = 0; ++a; return a; }"),
    ("empty first clause of for", "int main() { for (; true; ) { } return 0; }"),
    ("statement at top level", "int x = 1;"),
    ("export and private together", "export private int f() { return 0; }\nint main() { return 0; }"),
    ("private struct", "private struct P { int x; }\nint main() { return 0; }"),
    ("public and private together on a field", "struct P { public private int x; }\nint main() { return 0; }"),
    ("exported impl", "interface I { int m(int self); }\nexport impl I for int { int m(int self) { return self; } }\nint main() { return 0; }"),
    ("field without ';'", "struct P { int x }\nint main() { return 0; }"),
    ("case without a block", "enum E { A }\nint main() { E e = E.A; match (e) { case A: return 0; } return 1; }"),
    ("unterminated block comment", "int main() { return 0; } /* open"),
    ("nested block comment", "/* a /* b */ c */ int main() { return 0; }"),
    ("string across lines", "int main() { string s = \"a\nb\"; return 0; }"),
    ("unknown escape", "int main() { string s = \"\\q\"; return 0; }"),
    ("empty character literal", "int main() { return ''; }"),
    ("hexadecimal without digits", "int main() { return 0x; }"),
    ("hexadecimal of 17 digits", "int main() { return 0x10000000000000000; }"),
    ("decimal out of range", "int main() { return 9223372036854775808; }"),
    ("a keyword as a name", "int main() { int match = 0; return match; }"),
    ("two parents", "open struct P { }\nopen struct Q { }\nstruct C extends P, Q { }\nint main() { return 0; }"),
    ("a member of `as` without parentheses", "open struct P { public int n; }\nstruct C extends P { public int m; }\nint f(C c) { return c as P.n; }\nint main() { return 0; }"),
    ("open enum", "open enum E { A, B }\nint main() { return 0; }"),
    ("stray character", "int main() { return 0 @ 1; }"),
    ("optional of optional", "int main() { int?? x = none; return 0; }"),
    ("unclosed hole", "int main() { string s = $\"{1\"; return 0; }"),
    ("lone closing brace in an interpolated string", "int main() { string s = $\"a}b\"; return 0; }"),
]


def lexer_tables():
    src = open(os.path.join(ROOT, "compiler", "lexer.cap"), encoding="utf-8").read()
    body = src.split("export bool is_keyword(string w) {", 1)[1].split("\n}\n", 1)[0]
    keywords = re.findall(r'kws\.push\("([a-z_]+)"\)', body)
    body = src.split("bool lex_op(Lexer lx) {", 1)[1].split("\n}\n", 1)[0]
    two = re.findall(r'two\.push\("([^"]+)"\)', body)
    one = re.search(r'string one = "([^"]+)";', body).group(1)
    if not keywords or not two or not one:
        raise SystemExit("could not read the token tables from compiler/lexer.cap")
    return keywords, two + list(one)


def syntax_messages():
    """The first string literal of every lex_error() and parse_fail() call, and expect()'s."""
    out = set()
    for name, call in (("lexer.cap", "lex_error(lx, "), ("parser.cap", "parse_fail(p, ")):
        src = open(os.path.join(ROOT, "compiler", name), encoding="utf-8").read()
        for m in re.finditer(re.escape(call) + r'"((?:[^"\\]|\\.)*)"', src):
            out.add(m.group(1).replace('\\"', '"').replace("\\\\", "\\"))
    out.discard("")
    # The lexer refuses a byte-order mark through its check for invisible characters, not through
    # lex_error(); the grammar has no byte-order mark either (5.1).
    out.add("source contains a byte-order mark at the start of the file")
    if len(out) < 30:
        raise SystemExit("could not read the syntax messages from the lexer and parser")
    return out


def expectation(path):
    """The expected message, without the position and the `error:` or `error[CWE-n]:` that a
    test may give before it (`// expect: 8:1: error: malformed character literal`)."""
    with open(path, encoding="latin-1") as f:
        m = re.search(r"^// expect: (.+)$", f.read(), re.M)
    if not m:
        return None
    want = m.group(1).strip()
    lead = re.match(r"(?:[0-9]+:[0-9]+: )?error(?:\[[A-Z]+-[0-9A-Z]+\])?: (.+)$", want)
    return lead.group(1) if lead else want


def check_structure(g, errors):
    used = set()
    for p in g.productions.values():
        used.update(ebnf.names_in(p.expr))
    for name, p in g.productions.items():
        if name not in used and name not in ROOTS:
            errors.append("production %s is never used" % name)
    for name in ROOTS:
        if name not in g.productions:
            errors.append("production %s is missing" % name)
    # every syntactic production is reachable from program
    reach, todo = set(), ["program"]
    while todo:
        n = todo.pop()
        if n in reach:
            continue
        reach.add(n)
        todo.extend(ebnf.names_in(g.productions[n].expr))
    for name, p in g.productions.items():
        if p.part == "syntactic" and name not in reach:
            errors.append("syntactic production %s cannot be reached from program" % name)


def check_tables(g, errors):
    keywords, puncts = lexer_tables()
    gk = list(ebnf.literals_in(g.productions["keyword"].expr))
    gp = list(ebnf.literals_in(g.productions["punctuator"].expr))
    if len(set(gk)) != len(gk) or len(set(gp)) != len(gp):
        errors.append("the grammar lists a keyword or punctuator twice")
    for w in sorted(set(keywords) - set(gk)):
        errors.append("keyword %s is in the lexer and not in the grammar" % w)
    for w in sorted(set(gk) - set(keywords)):
        errors.append("keyword %s is in the grammar and not in the lexer" % w)
    for w in sorted(set(puncts) - set(gp)):
        errors.append("punctuator %s is in the lexer and not in the grammar" % w)
    for w in sorted(set(gp) - set(puncts)):
        errors.append("punctuator %s is in the grammar and not in the lexer" % w)
    contextual = set(ebnf.literals_in(g.productions["contextual-word"].expr))
    for w in sorted(contextual & set(gk)):
        errors.append("contextual word %s is also a keyword" % w)
    terminals = set()
    for p in g.productions.values():
        if p.part == "syntactic":
            terminals.update(ebnf.literals_in(p.expr))
    for t in sorted(terminals - set(gk) - set(gp) - contextual):
        errors.append("terminal %r of the syntactic grammar is not a keyword, punctuator or contextual word" % t)
    for t in sorted((set(gk) | set(gp) | contextual) - terminals):
        errors.append("%r is a keyword, punctuator or contextual word that the syntactic grammar never uses" % t)
    return len(gk), len(gp), len(contextual)


def verdict(tokenizer, recogniser, src):
    """(accepted, reason)."""
    try:
        toks = tokenizer.tokens(src)
    except ebnf.LexError as e:
        return False, "lexical: %s" % e
    ok, far = recogniser.recognise(toks)
    if ok:
        return True, ""
    at = toks[far] if far < len(toks) else None
    where = "end of file" if at is None else "%r at line %d" % (at.text, src.count(b"\n", 0, at.start) + 1)
    return False, "syntax: no derivation continues past %s" % where


def corpus():
    accept, reject, skipped = [], [], []
    msgs = syntax_messages()
    # A test may expect only the code of a lexer or parser message ("// expect: CWE-457").
    codes = set()
    for name in ("lexer.cap", "parser.cap"):
        for line in open(os.path.join(ROOT, "compiler", name), encoding="utf-8"):
            if "lex_error(" in line or "parse_fail(" in line:
                codes.update(re.findall(r"\[(CWE-[0-9]+)\]", line))
    for pattern in ("tests/accept/*.cap", "tests/accept/lib/*.cap", "tests/runtime/*.cap", "tests/gc/*.cap",
                    "examples/*.cap", "compiler/*.cap", "lib/std/*.cap", "spec/examples/*.cap"):
        accept.extend(sorted(glob.glob(os.path.join(ROOT, pattern))))
    for pattern in ("tests/reject/*.cap", "tests/diagnostics/*.cap", "spec/examples/reject/*.cap"):
        for path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            want = expectation(path)
            if want is None:
                skipped.append((path, "no // expect: line"))
            elif any(want.startswith(k) for k in NOT_IN_GRAMMAR):
                skipped.append((path, [v for k, v in NOT_IN_GRAMMAR.items() if want.startswith(k)][0]))
            elif any(want.startswith(m) or m.startswith(want) for m in msgs) or want in codes:
                reject.append(path)
            else:
                accept.append(path)
    reject.extend(sorted(glob.glob(os.path.join(ROOT, "tests/recovery/*.cap"))))
    return accept, reject, skipped


def compiler_agrees(compiler, errors):
    """The parser refuses each BAD case for its syntax, and reports no syntax error for a GOOD one."""
    msgs = syntax_messages()
    with tempfile.TemporaryDirectory() as tmp:
        for kind, cases in (("good", GOOD), ("bad", BAD)):
            for name, text in cases:
                path = os.path.join(tmp, "case.cap")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text + "\n")
                r = subprocess.run([compiler, "check", path], capture_output=True, text=True, errors="replace")
                out = r.stdout + r.stderr
                syntax = [ln for ln in out.split("\n") if ": error: " in ln and
                          (", found '" in ln or any(ln.split(": error: ", 1)[1].startswith(m) for m in msgs))]
                if kind == "bad" and not syntax:
                    errors.append("the compiler does not refuse the syntax of the case %r" % name)
                if kind == "good" and (syntax or r.returncode != 0):
                    errors.append("the compiler refuses the case %r: %s" % (name, out.strip().split("\n")[0]))


def main():
    args = [a for a in sys.argv[1:] if a != "--report"]
    report = "--report" in sys.argv[1:]
    errors = []
    g = ebnf.load(os.path.join(ROOT, "spec", "grammar.ebnf"))
    check_structure(g, errors)
    nk, np_, nc = check_tables(g, errors)
    tokenizer, recogniser = ebnf.Tokenizer(g), ebnf.Recogniser(g)
    accept, reject, skipped = corpus()
    for path in accept:
        ok, why = verdict(tokenizer, recogniser, open(path, "rb").read())
        if not ok:
            errors.append("%s: the parser accepts this program and the grammar does not (%s)" % (os.path.relpath(path, ROOT), why))
    for path in reject:
        ok, _ = verdict(tokenizer, recogniser, open(path, "rb").read())
        if ok:
            errors.append("%s: the lexer or parser refuses this program and the grammar accepts it" % os.path.relpath(path, ROOT))
    for name, text in GOOD:
        ok, why = verdict(tokenizer, recogniser, text.encode("utf-8"))
        if not ok:
            errors.append("case %r should be accepted (%s)" % (name, why))
    for name, text in BAD:
        ok, _ = verdict(tokenizer, recogniser, text.encode("utf-8"))
        if ok:
            errors.append("case %r should be rejected" % name)
    if args:
        compiler_agrees(args[0], errors)
    if report:
        for path, why in skipped:
            print("  not used: %s (%s)" % (os.path.relpath(path, ROOT), why))
        for path in reject:
            print("  syntax error: %s" % os.path.relpath(path, ROOT))
    if errors:
        for e in errors[:60]:
            print("  " + e)
        if len(errors) > 60:
            print("  ... and %d more" % (len(errors) - 60))
        return 1
    print("spec grammar: %d productions; %d keywords, %d punctuators and %d contextual words agree with the lexer; "
          "%d programs accepted, %d syntax errors rejected%s"
          % (len(g.productions), nk, np_, nc, len(accept) + len(GOOD), len(reject) + len(BAD),
             "; cases confirmed with the compiler" if args else ""))
    return 0


if __name__ == "__main__":
    sys.exit(ebnf.with_big_stack(main))
