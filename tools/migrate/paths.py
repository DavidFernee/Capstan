#!/usr/bin/env python3
"""Rewrite string-path file operations into Directory and RelPath operations
(docs/proposals/SINK-TYPES-PATHS-V0.1.md, section 5.3 step 3).

The mechanical part of the migration, in the manner of tools/migrate/add_exports.py:

  - in `main` and in `test` blocks, `read_file("lit", n)` becomes `dir_read(cwd, "lit", n)` and
    `write_file("lit", data)` becomes `(dir_write(cwd, "lit", data) == 0)`, so a result used as a
    bool still is one, and `write_html_file`, `write_log_file` and `write_csv_file` likewise become
    `dir_write_html`, `dir_write_log` and `dir_write_csv`; the body is
    wrapped in one `if (let cwd = host_start_directory("RIGHTS")) { ... }` whose rights are those
    the rewritten calls need;
  - `host_directory(a[i], r)`, where `a` holds `args(...)`, becomes `host_arg_directory(i, r)`;
  - `read_file(a[i], n)` and `write_file(a[i], data)` become an operation on `arg_name(i)` beneath
    `host_arg_parent(i, ...)`, set up on the line before the statement. That moves the call, so it
    is done only where the call runs exactly when that line would: a whole statement, the
    initialiser of a declaration, or the value of an `if (let x = ...)` that begins a statement
    (not an `else if`, a loop condition, or an operand of `&&`, `||` or `?:`, where moving it would
    lose a condition or a short circuit); `a` must hold `args(...)` in the same function.

A literal is rewritten only if validate_path() accepts it (the same rule the compiler applies, taken
from stage 0). Everything else is listed, not changed: calls in helper functions (which need a
Directory parameter), computed paths, absolute literals, and the workspace_* builtins.

  python3 -I tools/migrate/paths.py [--write] [--list] FILE.cap...
"""
from __future__ import annotations

import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = open(os.path.join(ROOT, "bootstrap", "capstan0.py"), encoding="utf-8").read()
NS: dict = {}
exec(SRC[SRC.index("def _utf8_seq"):SRC.index("def _log_hostile")], NS)
exec(SRC[SRC.index("# BEGIN GENERATED unicode-names"):SRC.index("def b_validate_range")], NS)

READS = {"read_file"}
WRITES = {"write_file", "write_html_file", "write_log_file", "write_csv_file"}
OTHERS = {"host_directory", "workspace_open", "workspace_read_file", "workspace_close"}
NAMES = READS | WRITES | OTHERS
ESC = {"n": "\n", "t": "\t", "r": "\r", "0": "\0", "\\": "\\", '"': '"', "'": "'"}


def scan(text: str):
    """Yield (kind, start, end) for code outside strings and comments, tracking literals."""
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            i = n if j < 0 else j
            continue
        if text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if c == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            yield ("str", i, j + 1)
            i = j + 1
            continue
        if c == "'":
            j = i + 1
            while j < n and text[j] != "'":
                j += 2 if text[j] == "\\" else 1
            yield ("chr", i, j + 1)
            i = j + 1
            continue
        yield ("code", i, i + 1)
        i += 1


def code_mask(text: str) -> list[bool]:
    """True at each index that is code (not inside a string, char literal or comment)."""
    mask = [False] * len(text)
    for kind, a, b in scan(text):
        if kind == "code":
            mask[a] = True
    return mask


def call_args(text: str, mask: list[bool], open_paren: int):
    """The argument spans of the call whose '(' is at open_paren, and the index of its ')'."""
    depth, start, spans, i = 0, open_paren + 1, [], open_paren
    while i < len(text):
        c = text[i]
        if mask[i]:
            if c in "([{":
                depth += 1
            elif c in ")]}":
                depth -= 1
                if depth == 0:
                    if text[start:i].strip():
                        spans.append((start, i))
                    return spans, i
            elif c == "," and depth == 1:
                spans.append((start, i))
                start = i + 1
        i += 1
    return spans, len(text) - 1


def literal_value(s: str) -> str | None:
    s = s.strip()
    if not (len(s) >= 2 and s[0] == '"' and s[-1] == '"') or '"' in s[1:-1].replace('\\"', ""):
        return None
    out, i = [], 1
    while i < len(s) - 1:
        if s[i] == "\\":
            out.append(ESC.get(s[i + 1], "?"))
            i += 2
        else:
            out.append(s[i])
            i += 1
    return "".join(out)


def is_path(v: str) -> bool:
    b = v.encode("utf-8", "surrogateescape").decode("latin-1")
    return NS["b_validate_path"](b) is not None


FN_HEAD = re.compile(r"^(?:export\s+|private\s+|public\s+)*(?:[A-Za-z_][\w<>,?\s]*?)\s+([A-Za-z_]\w*)\s*\([^;{]*\)\s*\{|^test\s+\"[^\"]*\"\s*\{", re.M)


def functions(text: str, mask: list[bool]):
    """(name, body_open, body_close) of each top-level function or test block."""
    out = []
    for m in FN_HEAD.finditer(text):
        if not mask[m.start()]:
            continue
        brace = m.end() - 1
        depth, i = 0, brace
        while i < len(text):
            if mask[i] and text[i] == "{":
                depth += 1
            elif mask[i] and text[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        name = m.group(1) or "test"
        out.append((name, brace, i))
    return out


def migrate(path: str, write: bool):
    text = open(path, encoding="utf-8", errors="surrogateescape").read()
    mask = code_mask(text)
    fns = functions(text, mask)
    calls = []
    for m in re.finditer(r"\b(" + "|".join(sorted(NAMES)) + r")\s*\(", text):
        if not mask[m.start()] or (m.start() > 0 and (text[m.start() - 1] == "." or text[m.start() - 1].isalnum() or text[m.start() - 1] == "_")):
            continue
        spans, close = call_args(text, mask, m.end() - 1)
        fn = next((f for f in fns if f[1] < m.start() < f[2]), None)
        calls.append((m.group(1), m.start(), close, spans, fn))
    edits, notes, rights = [], [], {}
    def args_vars_in(fn) -> set[str]:
        # The variables that hold args(...) in this function, not anywhere in the file.
        if not fn:
            return set()
        return set(re.findall(r"\b([A-Za-z_]\w*)\s*=\s*args\s*\(", text[fn[1]:fn[2]]))

    def hoistable(start: int, close: int) -> bool:
        # The call runs exactly when the line before it would: it is a whole statement, a
        # declaration's initialiser, or the value of an `if (let x = ...)` beginning a statement.
        ls = text.rfind("\n", 0, start) + 1
        head = text[ls:start]
        before = text[:ls].rstrip()
        starts_statement = not before or before[-1] in ";{}"
        after = text[close + 1:].lstrip()
        if re.fullmatch(r"\s*", head) and starts_statement:
            return after.startswith(";")
        if re.fullmatch(r"\s*[A-Za-z_][\w<>?,\s]*?\s+[A-Za-z_]\w*\s*=\s*", head) and starts_statement:
            return after.startswith(";")
        if re.fullmatch(r"\s*if\s*\(\s*let\s+[A-Za-z_]\w*\s*=\s*", head) and starts_statement:
            return after.startswith(")")
        return False

    for name, start, close, spans, fn in calls:
        args_vars = args_vars_in(fn)
        line = text.count("\n", 0, start) + 1
        where = f"{os.path.relpath(path, ROOT)}:{line}"
        fname = fn[0] if fn else "?"
        in_root = fname in ("main", "test")
        if name == "host_directory" and spans:
            a0 = text[spans[0][0]:spans[0][1]].strip()
            m = re.fullmatch(r"([A-Za-z_]\w*)\[(\d+)\]", a0)
            if m and m.group(1) in args_vars and in_root:
                edits.append((start, spans[0][1], f"host_arg_directory({m.group(2)}"))
                continue
            notes.append(f"{where}: host_directory({a0}, ...): a literal or computed root; choose an issuer by hand")
            continue
        if name in OTHERS:
            notes.append(f"{where}: {name}(): retired; use host_arg_directory() and dir_read() by hand")
            continue
        if len(spans) != 2:
            notes.append(f"{where}: {name}() with {len(spans)} arguments")
            continue
        a0 = text[spans[0][0]:spans[0][1]]
        v = literal_value(a0)
        m = re.fullmatch(r"\s*([A-Za-z_]\w*)\[(\d+)\]\s*", a0)
        if v is None and m and m.group(1) in args_vars and in_root and not hoistable(start, close):
            notes.append(f"{where}: {name}({a0.strip()}, ...) in {fname}(): in a condition or an expression, where "
                         "setting it up on the line before would change when it runs; rewrite by hand")
            continue
        if v is None and m and m.group(1) in args_vars and in_root:
            # The operator's file argument: its directory and its name, by position.
            k = m.group(2)
            a1 = text[spans[1][0]:spans[1][1]].strip()
            ls = text.rfind("\n", 0, start) + 1
            indent = re.match(r"[ \t]*", text[ls:]).group(0)
            if name in READS:
                pre = (f"Tainted? arg_file_{k} = none;\n{indent}if (let arg_dir_{k} = host_arg_parent({k}, \"read\")) {{ "
                       f"if (let arg_name_{k} = arg_name({k})) {{ arg_file_{k} = dir_read(arg_dir_{k}, arg_name_{k}, {a1}); }} }}")
                use = f"arg_file_{k}"
            else:
                sink = {"write_file": "dir_write", "write_html_file": "dir_write_html", "write_log_file": "dir_write_log",
                        "write_csv_file": "dir_write_csv"}[name]
                pre = (f"int arg_wrote_{k} = -1;\n{indent}if (let arg_dir_{k} = host_arg_parent({k}, \"write,create\")) {{ "
                       f"if (let arg_name_{k} = arg_name({k})) {{ arg_wrote_{k} = {sink}(arg_dir_{k}, arg_name_{k}, {a1}); }} }}")
                use = f"(arg_wrote_{k} == 0)"
            if ls + len(indent) == start:
                # A whole statement: the set-up replaces it, through its ';'.
                semi = text.index(";", close + 1)
                edits.append((start, semi + 1, pre))
            else:
                edits.append((ls + len(indent), ls + len(indent), pre + "\n" + indent))
                edits.append((start, close + 1, use))
            continue
        if v is None:
            notes.append(f"{where}: {name}({a0.strip()}, ...) in {fname}(): a computed path; validate it or take a RelPath")
            continue
        if not is_path(v):
            kind = "an absolute literal" if v.startswith("/") else "a literal validate_path() refuses"
            notes.append(f"{where}: {name}({a0.strip()}, ...) in {fname}(): {kind}; choose a root by hand")
            continue
        if not in_root:
            notes.append(f"{where}: {name}({a0.strip()}, ...) in helper {fname}(): give it a Directory parameter")
            continue
        a1 = text[spans[1][0]:spans[1][1]]
        if name in READS:
            new = f"dir_read(cwd, {a0.strip()},{a1})"
            rights.setdefault(fn, set()).add("read")
        else:
            sink = {"write_file": "dir_write", "write_html_file": "dir_write_html", "write_log_file": "dir_write_log",
                    "write_csv_file": "dir_write_csv"}[name]
            # A call that is a statement of its own stays one: its result is not a value there.
            before = text[:start].rstrip()
            statement = (not before or before[-1] in ";{}") and text[close + 1:].lstrip().startswith(";")
            new = f"{sink}(cwd, {a0.strip()},{a1})" if statement else f"({sink}(cwd, {a0.strip()},{a1}) == 0)"
            rights.setdefault(fn, set()).update({"write", "create"})
        edits.append((start, close + 1, new))
    for fn, rs in rights.items():
        name, open_b, close_b = fn
        order = [r for r in ("read", "write", "create", "list") if r in rs]
        body = text[open_b + 1:close_b]
        indented = "\n".join(("    " + l) if l.strip() else l for l in body.split("\n"))
        fail = "assert(false);" if name == "test" else 'println("cannot open the start directory");\n        return 1;'
        head = f'\n    if (let cwd = host_start_directory("{",".join(order)}")) {{'
        tail = f"    }} else {{\n        {fail}\n    }}\n"
        edits.append((open_b + 1, close_b, ("@WRAP", head, indented, tail)))
    if not edits:
        return text, notes, 0
    # Apply from the end; a wrap contains call edits, so rewrite calls inside its body first.
    def apply(t: str, es, base: int) -> str:
        es = sorted(es, key=lambda e: e[0], reverse=True)
        for a, b, new in es:
            if isinstance(new, tuple):
                inner = [e for e in edits if not isinstance(e[2], tuple) and a <= e[0] and e[1] <= b]
                body = apply(text[a:b], [(x - a, y - a, z) for x, y, z in inner], 0)
                indented = "\n".join(("    " + l) if l.strip() else l for l in body.split("\n"))
                new = new[1] + indented.rstrip() + "\n" + new[3]
            t = t[:a - base] + new + t[b - base:]
        return t
    wraps = [e for e in edits if isinstance(e[2], tuple)]
    outer = [e for e in edits if not isinstance(e[2], tuple) and not any(w[0] <= e[0] and e[1] <= w[1] for w in wraps)]
    out = apply(text, wraps + outer, 0)
    if write and out != text:
        open(path, "w", encoding="utf-8", errors="surrogateescape").write(out)
    return out, notes, len(edits)


def main() -> int:
    write = "--write" in sys.argv
    files = [a for a in sys.argv[1:] if not a.startswith("--")]
    total, left = 0, []
    for f in files:
        _, notes, n = migrate(f, write)
        total += n
        left += notes
    for n in left:
        print(n)
    print(f"paths migration: {total} edits in {len(files)} files; {len(left)} sites left for hand migration")
    return 0


if __name__ == "__main__":
    sys.exit(main())
