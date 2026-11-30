#!/usr/bin/env python3
"""Translation validation for the end-to-end slice (docs/architecture/E2E-SLICE.md, theorem 7).

For each program in tests/native/e2e/, the bytes compiler/native.cap emits for its function f must
equal the model compiler's code for f, encoded as native.cap encodes it:

  * native side: capstanc native --map; f's bytes run from its address in the map to the next
    symbol's (the image is loaded at 0x400000, so a file offset is the address minus that);
  * model side: tools/e2e_tree.cap turns f's source into a cap_sem tree; lib/hol/e2e_model.cap
    proves |- FNC desc data lim so nv tree 0 = [instructions] in the HOL kernel and encodes the list.

Bytes the model leaves open ("??": the frame descriptor, data base and limit offset, the jump to the
stack-overflow stop, and the panic sequence's words and call offset) match anything; every other
byte must be equal, and the lengths must agree.

usage: e2e_tv.py ROOT CAPSTANC RUNTIME TMPDIR
"""
import os
import subprocess
import sys

BASE = 0x400000


def native_bytes(capstanc, rt, src, tmp, name):
    exe = os.path.join(tmp, name + ".n")
    mp = os.path.join(tmp, name + ".map")
    r = subprocess.run([capstanc, "native", "-o", exe, "--rt", rt, "--map", mp, src], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("native compile failed: " + (r.stdout + r.stderr)[:400])
    syms = []
    for line in open(mp):
        parts = line.split()
        if len(parts) >= 2:
            syms.append((int(parts[0], 16), parts[1]))
    start = [a for a, n in syms if n == "f"]
    if len(start) != 1:
        raise RuntimeError("no single symbol f in the map")
    after = sorted(a for a, n in syms if a > start[0])
    if not after:
        raise RuntimeError("no symbol after f")
    image = open(exe, "rb").read()
    return image[start[0] - BASE:after[0] - BASE].hex(" ").split()


def main():
    root, capstanc, rt, tmp = sys.argv[1:5]
    corpus = os.path.join(root, "tests", "native", "e2e")
    names = sorted(f[:-4] for f in os.listdir(corpus) if f.endswith(".cap"))
    native = {}
    trees = []
    for n in names:
        src = os.path.join(corpus, n + ".cap")
        native[n] = native_bytes(capstanc, rt, src, tmp, n)
        conv = [os.path.join(root, "bin", "capstan"), "run"] + [os.path.join(root, "compiler", m + ".cap") for m in ("ast", "lexer", "parser")]
        conv += [os.path.join(root, "tools", "e2e_tree.cap"), "--", src, "f"]
        r = subprocess.run(conv, capture_output=True, text=True)
        if r.returncode != 0:
            print("e2e_tv: " + n + ": " + r.stdout.strip()[-300:])
            return 1
        trees.append(n + "\t" + r.stdout.strip().splitlines()[-1])
    tf = os.path.join(tmp, "e2e_trees.txt")
    with open(tf, "w") as fh:
        fh.write("\n".join(trees) + "\n")
    r = subprocess.run([os.path.join(root, "bin", "capstan"), "run", os.path.join(root, "lib", "hol", "e2e_model.cap"), "--", tf], capture_output=True, text=True)
    model = {}
    for line in r.stdout.splitlines():
        if "\t" in line:
            k, v = line.split("\t", 1)
            if k in native:
                model[k] = v
    bad = 0

    def differs(mb, nb):
        return [i for i in range(max(len(mb), len(nb))) if i >= len(mb) or i >= len(nb) or (mb[i] != "??" and mb[i] != nb[i])]

    # The comparison must be able to fail: each model, set against another program's bytes, differs.
    for j, n in enumerate(names):
        o = names[(j + 1) % len(names)]
        if len(names) > 1 and n in model and not model[n].startswith("ERROR") and not differs(model[n].split(), native[o]):
            print("e2e_tv: the model of %s also matches %s; the comparison is not discriminating" % (n, o))
            bad += 1
    for n in names:
        m = model.get(n)
        if m is None or m.startswith("ERROR"):
            print("e2e_tv: " + n + ": the model gave no code: " + str(m)[:300])
            bad += 1
            continue
        mb = m.split()
        nb = native[n]
        wild = mb.count("??")
        diff = differs(mb, nb)
        if diff:
            i = diff[0]
            print("e2e_tv: %s: %d model bytes, %d native bytes; first difference at byte %d: model %s, native %s"
                  % (n, len(mb), len(nb), i, " ".join(mb[i:i + 8]), " ".join(nb[i:i + 8])))
            bad += 1
        else:
            print("e2e_tv: %s: %d bytes equal (%d left open by the model)" % (n, len(nb), wild))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
