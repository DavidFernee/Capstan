#!/usr/bin/env python3
"""Numbering tables that two files, or two branches, must agree on.

Two pull requests can each add an entry to one of these tables with the same number, on
different lines, and git merges them without a conflict. The result compiles and is wrong: two
syntax-node kinds the compiler cannot tell apart, or two kinds of host handle that the native
runtime's kind check treats as one (CWE-843). This test refuses that.

  1. compiler/ast.cap: the N_ (node kind) constants are pairwise distinct, and so are the TY_
     (type kind) constants.
  2. Host handle kinds: every RT_HK_ constant in lib/native/rt.cap has the value of the CAP_HK_
     enumerator of the same name in runtime/capstan_rt.h, and all are distinct.
  3. Every kind that a function rt_<name> in lib/native/rt.cap passes to rt_host_new or
     rt_host_kind (a constant or a number written in place) is a kind that its C twin
     cap_<name> passes to cap_host_new or cap_host_kind.

  python3 -I tests/unit/const_tables.py ROOT
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def distinct(names: dict[str, int], what: str, errors: list[str]) -> None:
    seen: dict[int, str] = {}
    for name, value in names.items():
        if value in seen:
            errors.append(f"{what}: {name} and {seen[value]} are both {value}")
        seen[value] = name


def c_enum(text: str) -> dict[str, int]:
    m = re.search(r"enum\s*\{\s*(CAP_HK_[^}]*)\}", text)
    if not m:
        return {}
    out: dict[str, int] = {}
    value = 0
    for item in m.group(1).split(","):
        item = item.strip()
        if not item:
            continue
        if "=" in item:
            name, v = (p.strip() for p in item.split("=", 1))
            value = int(v, 0)
        else:
            name = item
        out[name] = value
        value += 1
    return out


def functions(text: str, pattern: str) -> dict[str, str]:
    """name -> body, for top-level functions whose header matches pattern (one capture: name)."""
    out: dict[str, str] = {}
    heads = list(re.finditer(pattern, text, re.M))
    for i, h in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        out[h.group(1)] = text[h.end():end]
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: const_tables.py ROOT", file=sys.stderr)
        return 2
    root = Path(sys.argv[1])
    errors: list[str] = []

    ast = (root / "compiler" / "ast.cap").read_text(encoding="utf-8")
    counts = []
    for prefix in ("N_", "TY_"):
        table = {m.group(1): int(m.group(2))
                 for m in re.finditer(rf"^(?:export )?const int ({prefix}[A-Z0-9_]+) = (\d+);", ast, re.M)}
        if len(table) < 10:
            errors.append(f"compiler/ast.cap: only {len(table)} {prefix} constants found; the format changed")
        distinct(table, "compiler/ast.cap", errors)
        counts.append(len(table))

    c_text = (root / "runtime" / "capstan_rt.h").read_text(encoding="utf-8")
    rt_text = (root / "lib" / "native" / "rt.cap").read_text(encoding="utf-8")
    cap_hk = c_enum(c_text)
    if len(cap_hk) < 4:
        errors.append("runtime/capstan_rt.h: the CAP_HK_ enumeration was not found")
    distinct(cap_hk, "runtime/capstan_rt.h", errors)
    rt_hk = {m.group(1): int(m.group(2))
             for m in re.finditer(r"^(?:export )?const int (RT_HK_[A-Z0-9_]+) = (\d+);", rt_text, re.M)}
    for name, value in rt_hk.items():
        twin = "CAP_HK_" + name[len("RT_HK_"):]
        if twin not in cap_hk:
            errors.append(f"lib/native/rt.cap: {name} has no {twin} in runtime/capstan_rt.h")
        elif cap_hk[twin] != value:
            errors.append(f"lib/native/rt.cap: {name} is {value}, but {twin} is {cap_hk[twin]}")

    c_fns = functions(c_text, r"^static [A-Za-z0-9_ \*]*?\b(cap_[a-z0-9_]+)\([^;{]*\)\s*\{")
    rt_fns = functions(rt_text, r"^(?:export )?[A-Za-z<>?]+ (rt_[a-z0-9_]+)\([^;{]*\)\s*\{")
    c_use = re.compile(r"cap_host_(?:new|kind)\((?:[^,()]*,\s*)?(CAP_HK_[A-Z0-9_]+)\)")
    rt_use = re.compile(r"rt_host_(?:new|kind)\((?:[^,()]*,\s*)?(RT_HK_[A-Z0-9_]+|\d+)\)")
    checked = 0
    for name, body in rt_fns.items():
        kinds = rt_use.findall(body)
        if not kinds:
            continue
        twin = "cap_" + name[len("rt_"):]
        if twin not in c_fns:
            continue
        allowed = {cap_hk[k] for k in c_use.findall(c_fns[twin]) if k in cap_hk}
        if not allowed:
            continue
        for k in kinds:
            value = rt_hk.get(k) if k.startswith("RT_HK_") else int(k)
            if value is None:
                errors.append(f"lib/native/rt.cap: {name} uses {k}, which is not declared")
            elif value not in allowed:
                errors.append(f"lib/native/rt.cap: {name} uses host kind {value}, but {twin} uses "
                              f"{sorted(allowed)} in runtime/capstan_rt.h")
            checked += 1
    if checked < 8:
        errors.append(f"host kinds: only {checked} uses could be compared with the C runtime; the format changed")

    if errors:
        print("const tables: numbering tables disagree:", file=sys.stderr)
        for e in errors:
            print("  " + e, file=sys.stderr)
        return 1
    print(f"const tables: {counts[0]} node kinds and {counts[1]} type kinds are distinct; "
          f"{len(cap_hk)} host handle kinds agree between the C and native runtimes ({checked} uses compared)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
