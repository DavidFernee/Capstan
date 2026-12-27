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
   one line, with its signature split across lines, or generic (`f<T>(...)`) is read like any
   other. The functions
   that run after share_types are those reached from the code generators' entry points
   (generate_lines, native_generate): a name of a function anywhere in a body counts as a
   reference (a call or a function value), and a method call `.m(` reaches every function
   named `X__m`.
2. None of them may write a field of a Type: an assignment to `.k`, `.name` or `.args` of any
   receiver this test cannot show is not a Type (a variable counts as one if any declaration
   of its name in the function, a shadowing one included, is not a known non-Type), an
   assignment to an element of `.args`, or a changing method called on `.args`.
3. Anything whose static type mentions Type, or a type parameter that may stand for it, at
   any depth (List<Type>, List<Type>?, List<List<Type>>, Map<List<Type>>, List<T>) may hold
   some Type's `.args`: every such parameter, every such local given anything but a new
   object, every name `let` binds from an expression that mentions one of them, `.args` or
   a call, and the result of any call, is an alias. A changing method called on an alias, an
   assignment to one of its elements, and a change to an element of a container of them
   (`s[0].push(x)`, `s[0][1] = x`) are reported.
4. struct Type has exactly the fields k, name and args, so a new field is noticed here.
5. Negative controls: planted writes in a function the generators reach, one of each kind,
   including a one-line function, a split signature, a List<Type> parameter changed in a
   helper, `.args` returned by a helper and pushed to, a shadowed name, a function value, a
   generic function, a nested list, an optional unwrapped by if-let, and a map.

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
         "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/native_arm.cap", "compiler/native_schooner.cap", "compiler/native_schooner_arm.cap", "compiler/native_mac.cap", "compiler/main.cap",
         "compiler/seachest_embed.cap", "compiler/seachest_pin.cap", "compiler/privileged_pin.cap",
         "lib/seachest/sha256.cap"]
ENTRIES = ["generate_lines", "native_generate", "native_program", "native_mac"]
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


HEADER = re.compile(r"^\s*(?:export\s+)?(?P<ret>[A-Za-z_][\w<>?, ]*?)\s+(?P<name>[A-Za-z_]\w*)\s*(?:<(?P<tparams>[\w\s,:+]*)>)?\s*\((?P<params>[^()]*(?:\([^()]*\)[^()]*)*)\)\s*$", re.S)


def split_params(params):
    out, depth, cur = [], 0, ""
    for ch in params:
        if ch in "<(":
            depth += 1
        elif ch in ">)":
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
                        tparams = [t.split(":")[0].strip() for t in (m.group("tparams") or "").split(",") if t.strip()]
                        fns[m.group("name")] = {"path": path, "line": line, "ret": re.sub(r"\s+", "", m.group("ret").replace("export", "")),
                                                "tparams": tparams,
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
        # Names that may hold a Type's .args, or a container holding one: every parameter and
        # variable whose type mentions Type (or a type parameter, which may stand for Type) at
        # any depth, optionals included, other than a Type itself; a local List<Type> only
        # ever given a new list is fresh. A name bound by `let` from an expression that
        # mentions such a name, `.args` or a call's result is one too.
        tps = fn.get("tparams", [])

        def holds_type(t):
            return bool(re.search(r"\bType\b", t)) or any(re.search(r"\b" + re.escape(tp) + r"\b", t) for tp in tps)

        def deep(t):
            # a container of containers that may hold a Type's .args (its elements may be aliases)
            return holds_type(t) and t.count("<") >= 2 or any(re.search(r"<\s*" + re.escape(tp) + r"\b", t) for tp in tps)

        aliases, containers = set(), set()
        for t, v in fn["params"]:
            if holds_type(t) and not is_type(t):
                aliases.add(v)
            if deep(t) or (holds_type(t) and t.startswith("Map<")):
                containers.add(v)
        for v, ts in decls.items():
            for t in ts:
                if not holds_type(t) or is_type(t):
                    continue
                if deep(t) or t.startswith("Map<"):
                    containers.add(v)
                for m in re.finditer(r"(?<![\w.])" + v + r"\s*=(?!=)\s*([^;]*);", body):
                    if not re.fullmatch(r"\s*new\s+[\w<>?, ]+\(\s*\)\s*", m.group(1)):
                        aliases.add(v)
        changed = True
        while changed:
            changed = False
            for m in re.finditer(r"\blet\s+([a-z_]\w*)\s*=\s*([^)]*(?:\([^()]*\)[^)]*)*)\)", body):
                v, rhs = m.group(1), m.group(2)
                if v in aliases:
                    continue
                names = set(re.findall(r"\b([a-z_]\w*)\b", rhs))
                if ".args" in rhs or names & (aliases | containers) or re.search(r"\w\s*\(", rhs):
                    aliases.add(v)
                    changed = True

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
                found.append(f"{where(m.start())}: changes {a}, which may hold a Type's .args")
        for c in containers | aliases:
            for m in re.finditer(r"(?<![\w.])" + c + r"\s*(?:\[[^\]]*\]\s*)+(?:\.\s*(" + MUT + r")\s*\(|=(?!=))", body):
                found.append(f"{where(m.start())}: changes an element of {c}, which may be a Type's .args")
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
    "a generic function": ("void tac_put<T>(List<T> xs, T v) { xs.push(v); }\n", "    tac_put(ty_of(s).args, mk_type(9));\n"),
    "a nested list": ("", "    List<List<Type>> stash = new List<List<Type>>();\n    stash.push(ty_of(s).args);\n    stash[0].push(mk_type(1));\n"),
    "an optional unwrapped with if-let": ("", "    List<Type>? oa = ty_of(s).args;\n    if (let la = oa) { la.push(mk_type(1)); }\n"),
    "a map": ("", "    Map<List<Type>> mm = new Map<List<Type>>();\n    mm.set(\"a\", ty_of(s).args);\n    if (let lb = mm.get(\"a\")) { lb.push(mk_type(1)); }\n"),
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
            "compiler/ranges.cap", "compiler/codegen.cap", "compiler/native.cap", "compiler/native_arm.cap", "compiler/native_schooner.cap", "compiler/native_schooner_arm.cap", "compiler/native_mac.cap", "compiler/seachest_embed.cap",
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
