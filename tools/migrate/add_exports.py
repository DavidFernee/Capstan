#!/usr/bin/env python3
"""One-off migration for module visibility (V0.5-DESIGN.md section 6): add `export` to every
top-level declaration that another .cap file in the repository names, then to every type such
a declaration exposes in its signature, fields or payloads, until nothing changes.

It over-approximates (an identifier spelled like a declaration in another file counts), which
only ever exports more than needed. It leaves alone: lib/seachest/ (its own boundary, and its
files are SHA-pinned), declarations marked `private`, `main`, and the Lean fixture copy.

  python3 -I tools/migrate/add_exports.py [--check]
"""
from __future__ import annotations
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROVIDER_DIRS = {"compiler", "lib", "tools", "verification", "kernel"}
SKIP_DIRS = ("lib/seachest/", "verification/lean/fixtures/", "tests/diagnostics/visibility/", "verification/artifacts/", "build/", ".git/")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
MODS = {"public", "sensitive", "opaque", "linear", "lockable"}
TYPE_DECL = {"struct", "enum", "interface"}


def strip(src: str) -> str:
    """Comments, strings and char literals blanked (same length, newlines kept)."""
    out = []
    i, n = 0, len(src)
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i)); i = j
        elif src.startswith("/*", i):
            j = src.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append("".join(ch if ch == "\n" else " " for ch in src[i:j])); i = j
        elif c == '"' and i > 0 and src[i - 1] == "$":
            # Interpolated string: the code inside {...} names things too.
            j = i + 1
            buf = [" "]
            depth = 0
            while j < n and not (src[j] == '"' and depth == 0):
                ch = src[j]
                if ch == "\\" and depth == 0:
                    buf.append("  "); j += 2; continue
                if ch == "{": depth += 1; buf.append(" " if depth == 1 else ch)
                elif ch == "}" and depth > 0:
                    depth -= 1; buf.append(" " if depth == 0 else ch)
                else:
                    buf.append(ch if depth > 0 or ch == "\n" else " ")
                j += 1
            buf.append(" ")
            out.append("".join(buf)); i = min(j + 1, n)
        elif c in "\"'":
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == "\\" else 1
            j = min(j + 1, n)
            out.append(" " * (j - i)); i = j
        else:
            out.append(c); i += 1
    return "".join(out)


def top_level(code: str):
    """(start, end, header) of each top-level statement: header is the text before its first
    top-level '{' (or the whole statement)."""
    out = []
    depth, start, i, n = 0, None, 0, len(code)
    header_end = None
    while i < n:
        c = code[i]
        if depth == 0 and start is None and not c.isspace():
            start, header_end = i, None
        if c == "{":
            if depth == 0 and header_end is None:
                header_end = i
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0 and start is not None:
                # a struct/enum/fn body ends a declaration (unless more follows before ';')
                out.append((start, i + 1, code[start:header_end]))
                start = None
        elif c == ";" and depth == 0 and start is not None:
            out.append((start, i + 1, code[start:i]))
            start = None
        i += 1
    return out


def decl_info(header: str, body: str):
    """(kind, name, type_text) or None. type_text: where exposed type names may appear."""
    toks = IDENT.findall(header)
    if not toks:
        return None
    words = [t for t in toks]
    if words[0] in ("import", "route", "test", "impl", "lock_order", "export", "private"):
        return None
    k = 0
    while k < len(words) and words[k] in MODS:
        k += 1
    if k >= len(words):
        return None
    w = words[k]
    if w in TYPE_DECL and k + 1 < len(words):
        return (w, words[k + 1], body if w != "interface" else header + body)
    if w == "policy" and k + 1 < len(words):
        return ("policy", words[k + 1], header)
    if w == "const":
        m = re.search(r"const\s+(.*?)\s+([A-Za-z_][A-Za-z0-9_]*)\s*=", header, re.S)
        return ("const", m.group(2), m.group(1)) if m else None
    if w == "protected":
        header = re.sub(r"^\s*protected\s*\([^)]*\)", "", header)
    m = re.search(r"([A-Za-z_][A-Za-z0-9_]*)\s*(<[^()]*>)?\s*\(", header)
    if not m:
        return None
    return ("fn", m.group(1), header)


def main() -> int:
    check = "--check" in sys.argv
    files = sorted(p for p in ROOT.rglob("*.cap") if not any(str(p.relative_to(ROOT)).startswith(d) for d in SKIP_DIRS))
    src = {p: p.read_text(encoding="latin-1") for p in files}
    code = {p: strip(s) for p, s in src.items()}
    words_in = {p: set(IDENT.findall(c)) for p, c in code.items()}
    decls = {}   # path -> list of (start, kind, name, typetext, already_exported, private)
    for p, c in code.items():
        lst = []
        for (s0, e0, header) in top_level(c):
            body = c[s0 + len(header):e0]
            info = decl_info(header, body)
            if not info:
                continue
            kind, name, tt = info
            hw = IDENT.findall(header)
            lst.append((s0, kind, name, tt, hw[:1] == ["export"], "private" in hw[:2]))
        decls[p] = lst
    # names used in some other file
    users = {}
    for p, ws in words_in.items():
        for w in ws:
            users.setdefault(w, set()).add(p)
    # Files whose declarations other files can see: libraries compiled by explicit file lists,
    # and any file some other file imports. Standalone programs (most of tests/) provide nothing.
    providers = {p for p in files if str(p.relative_to(ROOT)).split("/")[0] in PROVIDER_DIRS}
    for p, s_ in src.items():
        for m in re.finditer(r'^\s*import\s+"([^"]+)"\s*;', s_, re.M):
            target = (p.parent / m.group(1)).resolve()
            if target in src:
                providers.add(target)
    want = {}
    for p, lst in decls.items():
        if p not in providers:
            continue
        for d in lst:
            s0, kind, name, tt, exported, private = d
            if exported or private or name == "main":
                continue
            if users.get(name, set()) - {p}:
                want[(p, s0)] = d
    # exposure fixpoint
    changed = True
    while changed:
        changed = False
        for p, lst in decls.items():
            if p not in providers:
                continue
            types_here = {d[2]: d for d in lst if d[1] in ("struct", "enum") and not d[4] and not d[5]}
            for d in lst:
                if not (d[4] or (p, d[0]) in want):
                    continue
                for w in set(IDENT.findall(d[3])):
                    t = types_here.get(w)
                    if t and (p, t[0]) not in want:
                        want[(p, t[0])] = t
                        changed = True
    by_file = {}
    for (p, s0) in want:
        by_file.setdefault(p, []).append(s0)
    if check:
        for p in sorted(by_file):
            print(f"{p.relative_to(ROOT)}: {len(by_file[p])}")
        print(f"{sum(len(v) for v in by_file.values())} declarations in {len(by_file)} files")
        return 0
    for p, starts in by_file.items():
        s = src[p]
        for s0 in sorted(starts, reverse=True):
            s = s[:s0] + "export " + s[s0:]
        p.write_text(s, encoding="latin-1")
    print(f"added export to {sum(len(v) for v in by_file.values())} declarations in {len(by_file)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
