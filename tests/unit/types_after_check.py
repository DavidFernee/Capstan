#!/usr/bin/env python3
"""No Type is changed in place after checking (compiler/ast.cap, share_types).

usage: types_after_check.py [ROOT]

After check_program, the compiler makes the nodes of the checked tree share one Type object
per distinct type (share_types, called by compile in compiler/main.cap before code
generation). That is sound only while nothing after it writes a field of a Type: a change to
one shared Type would change the type of every node that holds it (it could drop a Secret or
Tainted wrapper from all of them at once). This test makes that assumption a checked rule.

1. The functions that run after share_types are found from the source: the code generators'
   entry points that compile calls after it (generate_lines, native_generate), and every
   function they call, transitively, in any file of the compiler (names are global).
2. None of them may write a field of a Type: an assignment to `.k`, `.name` or `.args` of a
   Type (or of any receiver this test cannot show is not a Type), an assignment to an
   element of `.args`, a mutating method called on `.args` (push, pop, clear, set, insert,
   remove_at, fill, sort, reverse), or `.args` kept in a variable that is then changed.
3. The Type struct still has exactly the fields k, name and args, so a new field is noticed
   here, not missed.
4. Negative controls: a copy of the sources with one such write planted in a reached function
   (each kind in turn) must be reported.
"""
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILES = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/main.cap",
         "compiler/seachest_embed.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap",
         "lib/seachest/sha256.cap"]
ENTRIES = ["generate_lines", "native_generate"]
FIELDS = ("k", "name", "args")
MUTATORS = ("push", "pop", "clear", "set", "insert", "remove_at", "fill", "sort", "reverse")
FN_RE = re.compile(r"^(?:export\s+)?(?!struct\b|enum\b|interface\b|const\b|import\b)[A-Za-z_][\w<>?, ]*?\s+([A-Za-z_]\w*)\s*\((.*)\)\s*\{\s*$")
DECL_RE = re.compile(r"(?:^|[(,{;]|\s)((?:[A-Z]\w*|int|bool|string)(?:<[\w<>, ?]*>)?\??)\s+([a-z_]\w*)\s*(?=[=;,)])")
CALL_RE = re.compile(r"\b([a-z_]\w*)\s*\(")


def strip(line):
    """The line without its comment and the text of its string literals."""
    out, i, q = [], 0, False
    while i < len(line):
        c = line[i]
        if q:
            if c == "\\":
                i += 2
                continue
            if c == '"':
                q = False
                out.append('"')
        elif c == '"':
            q = True
            out.append('"')
        elif line.startswith("//", i):
            break
        else:
            out.append(c)
        i += 1
    return "".join(out)


def functions(sources):
    """name -> (file, first line number, [stripped body lines], declared variables -> type)."""
    fns = {}
    for path, text in sources.items():
        lines = text.split("\n")
        i = 0
        while i < len(lines):
            m = FN_RE.match(lines[i])
            if m and not lines[i].startswith((" ", "\t")):
                name, start, body = m.group(1), i, []
                i += 1
                while i < len(lines) and lines[i] != "}":
                    body.append(strip(lines[i]))
                    i += 1
                decls = {}
                for text_ in [strip(lines[start])] + body:
                    for t, v in DECL_RE.findall(text_):
                        decls.setdefault(v, t)
                fns[name] = (path, start + 1, body, decls)
            i += 1
    return fns


def reached(fns):
    seen, work = set(), [e for e in ENTRIES if e in fns]
    missing = [e for e in ENTRIES if e not in fns]
    while work:
        f = work.pop()
        if f in seen:
            continue
        seen.add(f)
        for line in fns[f][2]:
            for callee in CALL_RE.findall(line):
                if callee in fns and callee not in seen:
                    work.append(callee)
    return seen, missing


def not_a_type(receiver, decls):
    """True only when the receiver is a plain variable declared with a type other than Type."""
    if not re.fullmatch(r"[a-z_]\w*", receiver):
        return False
    t = decls.get(receiver)
    return t is not None and t.rstrip("?") != "Type"


def writes(fns, names):
    found = []
    field = "|".join(FIELDS)
    assign = re.compile(r"([A-Za-z_][\w.\[\]()]*?)\.(" + field + r")\s*(?:=(?!=)|\+=|-=)")
    elem = re.compile(r"\.args\s*\[[^\]]*\]\s*(?:\.\w+\s*)?=(?!=)")
    mut = re.compile(r"\.args\s*\.\s*(" + "|".join(MUTATORS) + r")\s*\(")
    alias = re.compile(r"\b([a-z_]\w*)\s*=\s*[^=;]*\.args\s*;")
    for f in sorted(names):
        path, start, body, decls = fns[f]
        aliases = set()
        for n, line in enumerate(body):
            where = f"{path}:{start + 1 + n} ({f})"
            for recv, fld in assign.findall(line):
                if not not_a_type(recv, decls):
                    found.append(f"{where}: writes .{fld} of {recv}, which may be a Type")
            if elem.search(line):
                found.append(f"{where}: writes an element of a Type's .args")
            for m in mut.findall(line):
                found.append(f"{where}: calls .args.{m}() on a Type")
            for a in alias.findall(line):
                aliases.add(a)
            for a in aliases:
                if re.search(r"\b" + a + r"\s*(?:\.\s*(?:" + "|".join(MUTATORS) + r")\s*\(|\[[^\]]*\]\s*=(?!=))", line):
                    found.append(f"{where}: changes {a}, which holds a Type's .args")
    return found


def type_fields(sources):
    text = sources["compiler/ast.cap"]
    m = re.search(r"export struct Type \{(.*?)\n\}", text, re.S)
    if not m:
        return None
    return [re.match(r"\s*[\w<>?, ]+\s+(\w+);", l).group(1) for l in m.group(1).split("\n") if re.match(r"\s*[\w<>?, ]+\s+\w+;", l)]


def check(sources):
    problems = []
    tf = type_fields(sources)
    if tf != list(FIELDS):
        problems.append(f"struct Type has fields {tf}, not {list(FIELDS)}: update this test for the new fields")
    fns = functions(sources)
    names, missing = reached(fns)
    for e in missing:
        problems.append(f"entry point {e} not found")
    if len(names) < 200:
        problems.append(f"only {len(names)} functions reached from {ENTRIES}: the call graph was not read")
    problems += writes(fns, names)
    return problems, len(names)


def main():
    sources = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in FILES}
    problems, n = check(sources)
    if problems:
        print("\n".join(problems))
        return 1
    # Negative controls: one write of each kind, planted in a function the generators reach.
    target = "emit_line"
    plants = ["Type t0 = ty_of(s); t0.k = 0;", "ty_of(s).name = \"x\";", "Type t1 = ty_of(s); t1.args = new List<Type>();",
              "ty_of(s).args.push(mk_type(0));", "ty_of(s).args[0] = mk_type(0);", "List<Type> a2 = ty_of(s).args; a2.pop();"]
    for p in plants:
        planted = dict(sources)
        text = planted["compiler/codegen.cap"]
        head = "void emit_line(Gen g, Node s) {\n"
        if head not in text:
            print(f"negative control: {head.strip()} not found in compiler/codegen.cap")
            return 1
        planted["compiler/codegen.cap"] = text.replace(head, head + "    " + p + "\n", 1)
        got, _ = check(planted)
        if not got:
            print(f"negative control not detected: {p}")
            return 1
    print(f"no Type is written after checking: {n} functions reached from {', '.join(ENTRIES)} write no field of a Type ({len(plants)} planted writes detected)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
