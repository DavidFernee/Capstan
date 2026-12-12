#!/usr/bin/env python3
"""Aggregate the termination census (tools/termination/census.cap) into the tables of
docs/proposals/TERMINATION-V0.1.md.

Usage: python3 -I tools/termination/census.py census.out [--repo DIR] [--list CLASS]

census.out is the output of build/termination-census over every tracked .cap file (run.sh makes
it). This script adds what needs the whole program rather than one file: the call graph of each
program (a file and everything it imports, plus the compiler and language server, which the
Makefile builds by concatenating files) and its strongly connected components, the recursive
call-graph cycles.

Call resolution is by name and is an over-approximation, made three ways so that the tables show
how much each kind of edge contributes:
  direct   f(...) to a function named f in the same program;
  method   x.m(...) to every struct method X__m and every impl method m in the program (the parser
           alone does not know x's type, so this is class-hierarchy-style resolution by name);
  value    g(...) where g is a local variable or parameter (a function value) to every function in
           the program that contains a closure expression (closures are attributed to the
           function that contains them; a function value can only come from a closure, spec 11.3).
"""
import os
import re
import sys
from collections import Counter, defaultdict


def read_records(path):
    recs = defaultdict(list)
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            parts = line.rstrip("\n").split("|")
            recs[parts[0]].append(parts[1:])
    return recs


def area(path):
    top = path.split("/", 1)[0]
    if top in ("compiler", "lib", "tests", "tools", "examples", "spec", "verification"):
        if top == "lib":
            return "lib/" + path.split("/")[1]
        return top
    return "other"


def makefile_units(repo):
    units = {}
    try:
        text = open(os.path.join(repo, "Makefile"), encoding="utf-8").read()
    except OSError:
        return units
    for name in ("SRC", "LSP_SRC"):
        m = re.search(r"^%s\s*=\s*(.*)$" % name, text, re.M)
        if m:
            units["make:" + name] = m.group(1).split()
    return units


def resolve_import(frm, spec):
    if spec.startswith("std:"):
        return "lib/std/" + spec[4:] + ".cap"
    return os.path.normpath(os.path.join(os.path.dirname(frm), spec))


def tarjan(nodes, succ):
    """Iterative Tarjan: list of SCCs (lists of nodes)."""
    index, low, on, stack, out = {}, {}, set(), [], []
    counter = 0
    for root in nodes:
        if root in index:
            continue
        work = [(root, iter(succ.get(root, ())))]
        index[root] = low[root] = counter
        counter += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            advanced = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = counter
                    counter += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(succ.get(w, ()))))
                    advanced = True
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            if advanced:
                continue
            work.pop()
            if work:
                low[work[-1][0]] = min(low[work[-1][0]], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                out.append(comp)
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    repo = "."
    want = None
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    if "--list" in argv:
        want = argv[argv.index("--list") + 1]
    recs = read_records(argv[1])
    files = [r[0] for r in recs["F"]]
    failed = [r for r in recs["E"]]

    # ---- loops ---------------------------------------------------------------------------
    w_by = Counter()
    l_by = Counter()
    w_cls = Counter()
    l_cls = Counter()
    for f, line, fn, cls, why in recs["W"]:
        w_by[(area(f), cls)] += 1
        w_cls[(cls, why)] += 1
        if want and want in (cls + ":" + why, "W:" + cls + ":" + why):
            print("  W %s:%s %s" % (f, line, fn))
    for f, line, fn, cls, why in recs["L"]:
        l_by[(area(f), cls)] += 1
        l_cls[(cls, why)] += 1
        if want and want == "L:" + cls + ":" + why:
            print("  L %s:%s %s" % (f, line, fn))
    areas = sorted({a for a, _ in w_by} | {a for a, _ in l_by})

    print("Files parsed: %d; not parsed (deliberately malformed test inputs): %d" % (len(files), len(failed)))
    print()
    print("while loops by class and reason")
    for (cls, why), n in sorted(w_cls.items()):
        print("  %s %-28s %5d" % (cls, why, n))
    print("  total %31d" % sum(w_cls.values()))
    print()
    print("for loops by class and reason")
    for (cls, why), n in sorted(l_cls.items()):
        print("  %s %-28s %5d" % (cls, why, n))
    print("  total %31d" % sum(l_cls.values()))
    print()
    print("%-16s %6s %6s %6s %6s | %6s %6s %6s %6s" % ("area", "W:a", "W:b", "W:c", "W", "L:a", "L:b", "L:c", "L"))
    for a in areas:
        wa, wb, wc = (w_by[(a, c)] for c in "abc")
        la, lb, lc = (l_by[(a, c)] for c in "abc")
        print("%-16s %6d %6d %6d %6d | %6d %6d %6d %6d" % (a, wa, wb, wc, wa + wb + wc, la, lb, lc, la + lb + lc))
    print()

    # ---- call graph ------------------------------------------------------------------------
    defs = defaultdict(list)          # file -> [(name, kind, line)]
    for r in recs["D"]:
        f, line, name, kind = r[0], r[1], "|".join(r[2:-1]), r[-1]
        if kind != "const":
            defs[f].append((name, kind, line))
    calls = defaultdict(list)         # file -> [(caller, callee, kind, line, shape)]
    for r in recs["C"]:
        # A test's name may contain '|': the caller is everything between the file and the last
        # four fields.
        f, caller, callee, kind, line, shape = r[0], "|".join(r[1:-4]), r[-4], r[-3], r[-2], r[-1]
        calls[f].append((caller, callee, kind, line, shape))
    closures = defaultdict(set)       # file -> {fn containing a closure}
    for f, line, fn in recs["K"]:
        closures[f].add(fn)
    imports = defaultdict(list)
    for f, spec in recs["I"]:
        imports[f].append(resolve_import(f, spec))

    known = set(files)
    units = {}
    for f in files:
        seen, todo = [], [f]
        while todo:
            g = todo.pop()
            if g in seen or g not in known:
                continue
            seen.append(g)
            todo.extend(imports[g])
        units[f] = seen
    for name, srcs in makefile_units(repo).items():
        units[name] = [s for s in srcs if s in known]
        # The compiler's files are not programs on their own: they are concatenated.
        for s in srcs:
            units.pop(s, None)

    cycles = defaultdict(dict)        # layer -> frozenset of (file, fn) -> info
    for uname, ufiles in units.items():
        by_name = defaultdict(list)
        by_method = defaultdict(list)
        holders = []
        for f in ufiles:
            for name, kind, line in defs[f]:
                node = (f, name)
                by_name[name].append(node)
                if "__" in name:
                    by_method[name.split("__", 1)[1]].append(node)
                if kind == "impl":
                    by_method[name.split(":")[-1]].append(node)
            for fn in closures[f]:
                holders.append((f, fn))
        succ = {"direct": defaultdict(set), "method": defaultdict(set), "value": defaultdict(set)}
        shapes = defaultdict(list)    # (caller node, callee node) -> shapes
        for f in ufiles:
            for caller, callee, kind, line, shape in calls[f]:
                src = (f, caller)
                if kind in ("direct", "policy"):
                    targets, layer = by_name.get(callee, []), "direct"
                elif kind == "method":
                    targets, layer = by_method.get(callee, []), "method"
                else:
                    targets, layer = holders, "value"
                for t in targets:
                    succ[layer][src].add(t)
                    shapes[(src, t)].append(shape)
        nodes = [(f, n) for f in ufiles for n, _, _ in defs[f]]
        combined = defaultdict(set)
        for layer_set in (("direct",), ("direct", "method"), ("direct", "method", "value")):
            for v in nodes:
                combined[v] = set()
                for layer in layer_set:
                    combined[v] |= succ[layer][v]
            for comp in tarjan(nodes, combined):
                if len(comp) == 1 and comp[0] not in combined[comp[0]]:
                    continue
                key = frozenset(comp)
                info = cycles[layer_set[-1]].get(key)
                if info is None:
                    members = set(comp)
                    edge_shapes = []
                    for v in comp:
                        for w in combined[v]:
                            if w in members:
                                edge_shapes.extend(shapes[(v, w)])
                    info = {"layer": layer_set[-1], "size": len(comp), "shapes": edge_shapes, "members": sorted(comp)}
                    cycles[layer_set[-1]][key] = info

    # A library is also a program of its own, so the same cycle can appear smaller there than in a
    # program that imports it and adds methods of the same name: keep only maximal components.
    for layer in cycles:
        keys = sorted(cycles[layer], key=len, reverse=True)
        kept = []
        for k in keys:
            if not any(k < big for big in kept):
                kept.append(k)
        cycles[layer] = {k: cycles[layer][k] for k in kept}

    def shape_class(info):
        sh = info["shapes"]
        if sh and info["size"] == 1 and all(s == "same" for s in sh):
            return "same-args"
        if sh and all(s.startswith("fuel:") for s in sh):
            return "fuel"
        if sh and all(s.startswith("fuel:") or s.startswith("sub:") for s in sh):
            return "structural?"
        return "measure"

    print("Recursive call-graph cycles (strongly connected components), deduplicated across programs")
    print("%-8s %-12s %8s %10s" % ("layer", "kind", "cycles", "functions"))
    tally = Counter()
    funcs = Counter()
    by_area = Counter()
    for info in [i for layer in cycles.values() for i in layer.values()]:
        k = "self" if info["size"] == 1 else "mutual"
        tally[(info["layer"], k, shape_class(info))] += 1
        funcs[(info["layer"], k, shape_class(info))] += info["size"]
        by_area[(info["layer"], area(info["members"][0][0]))] += 1
        if want and want == "R:" + info["layer"]:
            print("  R %s %s %d %s" % (k, shape_class(info), info["size"], ", ".join("%s:%s" % m for m in info["members"][:8])))
    for key in sorted(tally):
        print("%-8s %-6s %-12s %6d %10d" % (key[0], key[1], key[2], tally[key], funcs[key]))
    print()
    print("cycles by area (each layer's graph includes the layers before it)")
    for key in sorted(by_area):
        print("  %-8s %-16s %5d" % (key[0], key[1], by_area[key]))
    calls_by_kind = Counter(r[-3] for r in recs["C"])
    print()
    print("call sites by kind: " + ", ".join("%s %d" % kv for kv in sorted(calls_by_kind.items())))
    print("closure expressions: %d" % len(recs["K"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
