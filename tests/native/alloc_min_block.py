#!/usr/bin/env python3
"""The native allocator never makes a block smaller than RT_MIN_BLOCK (review of #1163).

usage: alloc_min_block.py ROOT

emit_alloc (compiler/native.cap) turns a payload size into a block size and, on its fast
path, reads the free-list head at ND_FREE + block size with no check of its own. A request
with no payload would round to a 16-byte block, a bare header, which the heap never holds,
and the fast path would read ND_FREE + 16, a word no list uses, as a list head: if anything
were ever stored there, the allocator would take that value as a block. No code the compiler
emits asks for fewer than 8 payload bytes, so no program can reach this; the clamp makes it
impossible rather than unreached. This test checks, from the source:

1. emit_alloc clamps the block size to NX_MIN_BLOCK straight after rounding it, with nothing
   in between, and NX_MIN_BLOCK equals rt.cap's RT_MIN_BLOCK (24);
2. between the clamp and the fast path's list-head load, nothing else writes RDI;
3. no fixed word the runtime uses (RT_D_... in rt.cap, ND_... in native.cap) lies inside the
   free-list heads ND_FREE .. ND_FREE + NX_SMALL_BLOCK other than ND_FREE + 8 (the size-class
   bits, never read by the fast path because no block has 8 bytes) and the heads themselves,
   and RT_D_MERGED (the merged-runs flag) is a word of its own that native.cap and rt.cap agree on;
4. negative controls: each of a removed clamp, a clamp below 24, and the flag moved back
   to ND_FREE + 16 is reported.
"""
import os
import re
import sys

ROOT = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROUND = "    alu_ri(g, 4, RDI, -8);                      // block size: 16-byte header, rounded to 8\n"


def consts(text, prefix):
    return {m.group(1): int(m.group(2)) for m in re.finditer(r"^const int (" + prefix + r"\w+) = (-?\d+);", text, re.M)}


def body(text, name):
    m = re.search(r"^void " + name + r"\(NGen g\) \{\n(.*?)^\}", text, re.M | re.S)
    return m.group(1) if m else None


def check(native, rt):
    problems = []
    nd, nx, rd = consts(native, "ND_"), consts(native, "NX_"), consts(rt, "RT_")
    if nx.get("NX_MIN_BLOCK") != 24 or rd.get("RT_MIN_BLOCK") != 24:
        problems.append(f"NX_MIN_BLOCK is {nx.get('NX_MIN_BLOCK')} and RT_MIN_BLOCK {rd.get('RT_MIN_BLOCK')}, not 24 both")
    b = body(native, "emit_alloc")
    if b is None:
        return problems + ["emit_alloc not found in compiler/native.cap"]
    lines = b.split("\n")
    try:
        r = lines.index(ROUND.rstrip("\n"))
    except ValueError:
        return problems + ["emit_alloc's rounding of the block size not found"]
    code = [l.strip() for l in lines[r + 1:] if l.strip() and not l.strip().startswith("//")]
    want = ["int sized = new_label(g);", "alu_ri(g, 7, RDI, NX_MIN_BLOCK);", "jcc_l(g, CC_AE, sized);",
            "mov_ri(g, RDI, NX_MIN_BLOCK);", "bind(g, sized);"]
    if code[:len(want)] != want:
        problems.append("emit_alloc does not clamp the block size to NX_MIN_BLOCK straight after rounding it: " + " ".join(code[:5]))
    else:
        rest = code[len(want):]
        head = next((i for i, l in enumerate(rest) if "ND_FREE);" in l and "load(g, RAX, RDX" in l), None)
        if head is None:
            problems.append("the fast path's list-head load (load(g, RAX, RDX, ND_FREE)) not found")
        else:
            for l in rest[:head]:
                if re.search(r"\((?:g, )?(?:\d+, )?RDI\b", l) and not re.match(r"(op_rr\(g, 1, RDX, RDI\)|alu_ri\(g, 7, RDI,|rex\(g, 1, RDI, 0, R8\)|mem\(g, RDI, R8, ND_ALLOCATED\))", l):
                    problems.append(f"RDI may be written between the clamp and the list-head load: {l}")
    free, small = nd.get("ND_FREE"), nx.get("NX_SMALL_BLOCK")
    if free is None or small is None:
        return problems + ["ND_FREE or NX_SMALL_BLOCK not found"]
    for name, off in list(nd.items()) + [(k, v) for k, v in rd.items() if k.startswith("RT_D_")]:
        if name in ("ND_FREE", "RT_D_FREE", "RT_D_CLASSES"):
            continue
        if free < off <= free + small:
            problems.append(f"{name} = {off} lies inside the free-list heads ND_FREE .. ND_FREE + {small}, which the fast path reads by block size")
    if nd.get("ND_MERGED") is None or nd.get("ND_MERGED") != rd.get("RT_D_MERGED"):
        problems.append(f"ND_MERGED ({nd.get('ND_MERGED')}) and RT_D_MERGED ({rd.get('RT_D_MERGED')}) differ")
    if rd.get("RT_D_CLASSES") != free + 8:
        problems.append("RT_D_CLASSES is not ND_FREE + 8")
    if nd.get("ND_FIXED_END") != rd.get("RT_D_FIXED_END"):
        problems.append("ND_FIXED_END and RT_D_FIXED_END differ")
    return problems


def main():
    native = open(os.path.join(ROOT, "compiler", "native.cap"), encoding="utf-8").read()
    rt = open(os.path.join(ROOT, "lib", "native", "rt.cap"), encoding="utf-8").read()
    problems = check(native, rt)
    if problems:
        print("\n".join(problems))
        return 1
    controls = {
        "clamp removed": (native.replace("    mov_ri(g, RDI, NX_MIN_BLOCK);\n", "", 1), rt),
        "clamp to 16": (native.replace("const int NX_MIN_BLOCK = 24;", "const int NX_MIN_BLOCK = 16;", 1), rt),
        "flag at ND_FREE + 16": (re.sub(r"const int ND_MERGED = \d+;", "const int ND_MERGED = 4264;", native, count=1),
                                 re.sub(r"const int RT_D_MERGED = \d+;", "const int RT_D_MERGED = 4264;", rt, count=1)),
        "RDI written after the clamp": (native.replace("    bind(g, sized);\n", "    bind(g, sized);\n    mov_ri(g, RDI, 16);\n", 1), rt),
    }
    for name, (n2, r2) in controls.items():
        if (n2, r2) == (native, rt) or not check(n2, r2):
            print(f"negative control not detected: {name}")
            return 1
    print(f"native allocator: every block is at least 24 bytes (emit_alloc clamps after rounding), and no fixed word lies among the free-list heads; {len(controls)} planted faults detected")
    return 0


if __name__ == "__main__":
    sys.exit(main())
