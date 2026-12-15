#!/usr/bin/env python3
"""No Type is changed in place after checking (compiler/ast.cap, share_types).

usage: types_after_check.py ROOT [CAPSTANC_TEST]

After check_program, the compiler makes the nodes of the checked tree share one Type object
per distinct type (share_types, called by compile in compiler/main.cap before code
generation). That is sound only while nothing after it writes a field of a Type: a change to
one shared Type would change the type of every node that holds it (it could drop a Secret or
Tainted wrapper from all of them at once). Two checks make that assumption a rule.

Static (always):
1. Every top-level function of the compiler's files is read by brace depth, so a function on
   one line or with its signature split across lines is read like any other. The functions
   that run after share_types are those reached from the code generators' entry points
   (generate_lines, native_generate): a name of a function anywhere in a body counts as a
   reference (a call or a function value), and a method call `.m(` reaches every function
   named `X__m`.
2. None of them may write a field of a Type: an assignment to `.k`, `.name` or `.args` of any
   receiver this test cannot show is not a Type (a variable counts as one if any declaration
   of its name in the function, a shadowing one included, is not a known non-Type), an
   assignment to an element of `.args`, or a changing method called on `.args`.
3. A List<Type> may hold some Type's `.args`: every List<Type> parameter, and every List<Type>
   local given anything but `new List<Type>()`, is such an alias, and so is the result of any
   call; a changing method called on one, or an assignment to one of its elements, is
   reported.
4. struct Type has exactly the fields k, name and args, so a new field is noticed here.
5. Negative controls: planted writes in a function the generators reach, one of each kind,
   including a one-line function, a split signature, a List<Type> parameter changed in a
   helper, `.args` returned by a helper and pushed to, a shadowed name, and a function value.

Run time (with CAPSTAN_TEST, the test toolchain's compiler): a build by the test compiler
fingerprints every node's type after share_types and again after code generation, and stops
with an internal error if they differ (compiler/main.cap, test_toolchain()). This builds the
compiler's own sources and the accepted test programs with it, C and native.
"""
import glob
import os
import re
import subprocess
import sys
import tempfile

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FILES = ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
         "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/main.cap",
         "compiler/seachest_embed.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap",
         "lib/seachest/sha256.cap"]
ENTRIES = ["generate_lines", "native_generate"]
FIELDS = ("k", "name", "args")
MUTATORS = ("push", "pop", "clear", "set", "insert", "remove_at", "remove", "append", "fill", "sort", "reverse", "swap", "truncate")
MUT = "|".join(MUTATORS)
KEYWORDS = {"if", "while", "for", "return", "match", "else", "new", "let", "break", "continue"}


def blank(text):
    """The text with comments and the contents of string and character literals replaced by
    spaces, so that offsets and line numbers stay as they were."""
    out, i, n = list(text), 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            while i < n and text[i] != "\n":
                out[i] = " "
                i += 1
            continue
        if c in "\"'":
            q, i = c, i + 1
            while i < n and text[i] != q:
                if text[i] == "\\":
                    out[i] = " "
                    i += 1
                if i < n and text[i] != "\n":
                    out[i] = " "
                i += 1
            i += 1
            continue
        i += 1
    return "".join(out)


HEADER = re.compile(r"^\s*(?:export\s+)?(?P<ret>[A-Za-z_][\w<>?, ]*?)\s+(?P<name>[A-Za-z_]\w*)\s*\((?P<params>[^()]*)\)\s*$", re.S)


def split_params(params):
    out, depth, cur = [], 0, ""
    for ch in params:
        if ch == "<":
            depth += 1
        elif ch == ">":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur)
    res = []
    for p in out:
        m = re.match(r"\s*(.*\S)\s+([a-z_]\w*)\s*$", p, re.S)
        if m:
            res.append((re.sub(r"\s+", "", m.group(1)), m.group(2)))
    return res


def functions(sources):
    """name -> dict(path, line, ret, params, body)."""
    fns = {}
    for path, raw in sources.items():
        text = blank(raw)
        depth, start, i = 0, 0, 0
        while i < len(text):
            c = text[i]
            if c == "{":
                if depth == 0:
                    header = text[start:i]
                    j = i + 1
                    d = 1
                    while j < len(text) and d > 0:
                        if text[j] == "{":
                            d += 1
                        elif text[j] == "}":
                            d -= 1
                        j += 1
                    m = HEADER.match(header)
                    if m and m.group("ret").split()[0] not in ("struct", "enum", "interface", "impl"):
                        line = raw.count("\n", 0, start + len(header) - len(header.lstrip())) + 1
                        fns[m.group("name")] = {"path": path, "line": line, "ret": re.sub(r"\s+", "", m.group("ret").replace("export", "")),
                                                "params": split_params(m.group("params")), "body": text[i + 1:j - 1],
                                                "body_at": raw.count("\n", 0, i) + 1}
                    i = j
                    start = j
                    continue
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == ";" and depth == 0:
                start = i + 1
            i += 1
    return fns


def reached(fns):
    names = set(fns)
    by_method = {}
    for f in fns:
        if "__" in f:
            by_method.setdefault(f.split("__")[-1], []).append(f)
    seen, work = set(), [e for e in ENTRIES if e in fns]
    while work:
        f = work.pop()
        if f in seen:
            continue
        seen.add(f)
        body = fns[f]["body"]
        for tok in set(re.findall(r"\b([A-Za-z_]\w*)\b", body)):
            if tok in names and tok not in seen:
                work.append(tok)
        for m in set(re.findall(r"\.\s*([A-Za-z_]\w*)\s*\(", body)):
            for g in by_method.get(m, []):
                if g not in seen:
                    work.append(g)
    return seen, [e for e in ENTRIES if e not in fns]


DECL = re.compile(r"(?<![\w.])((?:[A-Z]\w*|int|bool|string)(?:<[\w<>, ?]*>)?\??)\s+([a-z_]\w*)\s*(?=[=;,)])")


def is_type(t):
    return t.rstrip("?") == "Type"


def is_type_list(t):
    t = t.rstrip("?")
    return t == "List<Type>" or t == "List<Type?>"


def writes(fns, names):
    found = []
    for f in sorted(names):
        fn = fns[f]
        body = fn["body"]
        decls = {}
        for t, v in fn["params"]:
            decls.setdefault(v, []).append(t)
        for t, v in DECL.findall(body):
            if t in KEYWORDS:
                continue
            decls.setdefault(v, []).append(t)
        # List<Type> names that may hold a Type's .args.
        aliases = {v for t, v in fn["params"] if is_type_list(t)}
        for v, ts in decls.items():
            if any(is_type_list(t) for t in ts):
                for m in re.finditer(r"\b" + v + r"\s*=(?!=)\s*([^;]*);", body):
                    if not re.fullmatch(r"\s*new\s+List<Type\??>\s*\(\s*\)\s*", m.group(1)):
                        aliases.add(v)

        def where(off):
            return f"{fn['path']}:{fn['body_at'] + body.count(chr(10), 0, off)} ({f})"

        for m in re.finditer(r"([A-Za-z_][\w.\[\]()]*?)\s*\.\s*(" + "|".join(FIELDS) + r")\s*(=(?!=)|\+=|-=)", body):
            recv = m.group(1)
            ts = decls.get(recv) if re.fullmatch(r"[a-z_]\w*", recv) else None
            if ts is None or any(is_type(t) or is_type_list(t) for t in ts) or recv in ("self",):
                found.append(f"{where(m.start())}: writes .{m.group(2)} of {recv}, which may be a Type")
        for m in re.finditer(r"\.\s*args\s*\[[^\]]*\]\s*(?:\.\s*\w+\s*)?=(?!=)", body):
            found.append(f"{where(m.start())}: writes an element of a Type's .args")
        for m in re.finditer(r"\.\s*args\s*\.\s*(" + MUT + r")\s*\(", body):
            found.append(f"{where(m.start())}: calls .args.{m.group(1)}() on a Type")
        for a in aliases:
            for m in re.finditer(r"(?<![\w.])" + a + r"\s*(?:\.\s*(" + MUT + r")\s*\(|\[[^\]]*\]\s*=(?!=))", body):
                found.append(f"{where(m.start())}: changes {a}, a List<Type> that may hold a Type's .args")
        for m in re.finditer(r"\)\s*\.\s*(" + MUT + r")\s*\(", body):
            found.append(f"{where(m.start())}: calls .{m.group(1)}() on a call's result, which may be a Type's .args")
    return found


def type_fields(sources):
    m = re.search(r"export struct Type \{(.*?)\n\}", sources["compiler/ast.cap"], re.S)
    if not m:
        return None
    return [mm.group(1) for mm in re.finditer(r"^\s*[\w<>?, ]+\s+(\w+);", m.group(1), re.M)]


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
    return problems, len(names), len(fns)


PLANTS = {
    "a Type's field written": ("", "    Type t0 = ty_of(s);\n    t0.k = 0;\n"),
    "an element of .args written": ("", "    ty_of(s).args[0] = mk_type(0);\n"),
    ".args changed": ("", "    ty_of(s).args.push(mk_type(0));\n"),
    "a one-line function": ("void tac_zap(Type t) { t.k = 0; }\n", "    tac_zap(ty_of(s));\n"),
    "a List<Type> parameter changed in a helper": ("void tac_grow(List<Type> xs) {\n    xs.push(mk_type(0));\n}\n", "    tac_grow(ty_of(s).args);\n"),
    ".args returned by a helper and pushed to": ("List<Type> tac_args(Type t) {\n    return t.args;\n}\n", "    tac_args(ty_of(s)).push(mk_type(1));\n"),
    ".args returned by a helper, kept and pushed to": ("List<Type> tac_args2(Type t) {\n    return t.args;\n}\n", "    List<Type> held = tac_args2(ty_of(s));\n    held.push(mk_type(1));\n"),
    "a shadowed name": ("", "    if (s.line == 7) { Node t9 = s; }\n    Type t9 = ty_of(s);\n    t9.k = 5;\n"),
    "a split signature": ("void tac_zap2(int a,\n             Type t) {\n    t.k = 0;\n}\n", "    tac_zap2(1, ty_of(s));\n"),
    "a function value": ("void tac_zap3(Type t) { t.name = \"x\"; }\n", "    apply_later(tac_zap3);\n"),
}


def static(sources):
    problems, n, total = check(sources)
    if problems:
        return problems, None
    head = "void emit_line(Gen g, Node s) {\n"
    text = sources["compiler/codegen.cap"]
    if head not in text:
        return [f"negative control: {head.strip()} not found in compiler/codegen.cap"], None
    for name, (helper, call) in PLANTS.items():
        planted = dict(sources)
        planted["compiler/codegen.cap"] = text.replace(head, helper + head + call, 1)
        got, _, _ = check(planted)
        if not got:
            return [f"negative control not detected: {name}"], None
    return [], f"{n} of {total} functions reached from {', '.join(ENTRIES)} write no field of a Type ({len(PLANTS)} planted writes detected)"


def dynamic(capstanc_test):
    """Build the compiler's sources and the accepted programs with the test compiler, whose
    compile() compares every node's type fingerprint before and after code generation."""
    srcs = [os.path.join(ROOT, f) for f in ["compiler/ast.cap", "compiler/lexer.cap", "compiler/parser.cap", "compiler/checker.cap",
            "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/seachest_embed.cap",
            "lib/seachest/sha256.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap",
            "build/privileged_table_test.cap", "compiler/authority_test.cap", "compiler/main.cap"]]
    runs, bad = 0, []
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [("build", srcs, os.path.join(tmp, "self.c")),
                ("native", ["--rt", os.path.join(ROOT, "lib", "native", "rt.cap")] + srcs, os.path.join(tmp, "self.x"))]
        for f in sorted(glob.glob(os.path.join(ROOT, "tests", "accept", "*.cap"))):
            jobs.append(("build", [f], os.path.join(tmp, "a.c")))
        for n, (mode, args, out) in enumerate(jobs):
            r = subprocess.run([capstanc_test, mode, "-o", out] + args, capture_output=True, text=True, timeout=600)
            runs += 1
            if "type fingerprint" in r.stdout + r.stderr:
                bad.append(f"{mode} {args[-1]}: {(r.stdout + r.stderr).strip()[-300:]}")
            elif n < 2 and (r.returncode != 0 or not os.path.exists(out)):
                bad.append(f"the test compiler did not {mode} its own sources: {(r.stdout + r.stderr).strip()[-300:]}")
    return bad, runs


def main():
    sources = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in FILES}
    problems, summary = static(sources)
    if problems:
        print("\n".join(problems))
        return 1
    if len(sys.argv) > 2:
        bad, runs = dynamic(sys.argv[2])
        if bad:
            print("\n".join(bad))
            return 1
        summary += f"; the test compiler's run-time fingerprint holds on {runs} builds"
    print("no Type is written after checking: " + summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
