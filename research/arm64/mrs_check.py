#!/usr/bin/env python3
"""A2 oracle: check the A0 encoder against Arm's own machine-readable specification.

Reads Arm's AARCHMRS `Instructions.json` (pinned below by release and sha256),
compiles oracle_dump.cap with the native Capstan compiler, and for every word the
encoder produces, decodes it with Arm's table of all A64 encodings:

  1. exactly one A64 instruction encoding matches the word, and it is the one
     intended (MOVZ_64_movewide, ADDS_64_addsub_shift, SUBS_64_addsub_shift,
     B_only_condbranch, RET_64R_branch_reg);
  2. every operand field, read at the position Arm's table gives it, holds the
     intended operand, and every other field holds the value the form requires.

A match is the instruction's fixed bits from every level of Arm's encoding
hierarchy, together with every `condition` expression on the way, evaluated in
three-valued logic: anything the checker cannot evaluate (a function such as a
feature test, an unknown identifier) is "maybe". The intended instruction must
match definitely; no other instruction may match even possibly. Unknown AST node
types stop the check rather than being guessed.

What Arm's package does not contain, and this check therefore does not cover:
the operand semantics in the decode pseudocode (imm19 is sign-extended and scaled
by 4; MOVZ shifts by hw*16; condition code 0110 is VS). Those are covered by the
LLVM and GNU oracle (oracle.py) and are stage L2 of PROOF-ROUTE.md.

Usage: python3 -I research/arm64/mrs_check.py --instructions PATH/Instructions.json
                                               [--capstanc build/capstanc-native] [--encoder FILE]
The data is untrusted input: its sha256 is compared with the pin before it is parsed, it is
parsed as JSON only, and it is never executed. A leaf of the A64 hierarchy that is not an
instruction or an alias (another spelling of an instruction's encoding, with none of its own)
stops the check rather than being skipped.
"""

import argparse
import copy
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, "research", "arm64")

# Pinned input (see mrs_fetch.sh, which downloads it from Arm and checks this digest).
MRS_RELEASE = "AARCHMRS_OPENSOURCE_A_profile_FAT-2026-09"
MRS_INSTRUCTIONS_SHA256 = "ef75f3ec02df1b9b9c0612f4ea259d6710ac3de686b097d8f9c83d1d97aa800a"
# Digest of Arm's archive itself, checked by mrs_fetch.sh. Both digests were first observed on a
# GitHub-hosted runner downloading directly from developer.arm.com over TLS (8 December 2026);
# Arm publishes no digest that this repository could check them against.
MRS_ARCHIVE_SHA256 = "d5bf3f538663fb18be081ba8e9f08b188ed06f81dd19d4aa2da5b2795103a4ec"

# Form -> (Arm encoding name, operand fields, fields with required fixed values).
FORMS = {
    "movz": ("MOVZ_64_movewide", ("Rd", "imm16", "hw"), {}),
    "adds": ("ADDS_64_addsub_shift", ("Rd", "Rn", "Rm"), {"shift": 0, "imm6": 0}),
    "subs": ("SUBS_64_addsub_shift", ("Rd", "Rn", "Rm"), {"shift": 0, "imm6": 0}),
    "bvs": ("B_only_condbranch", ("imm19",), {"cond": 0b0110, "o0": 0}),
    "ret": ("RET_64R_branch_reg", ("Rn",), {}),
}

# Exactly how many words of each form oracle_dump.cap produces. A dump that is cut short, or a
# form that silently stops being covered, fails the check instead of passing on fewer words.
# MOVZ: 4 shifts x (65,536 immediates for x0 + 30 registers x 5 immediates); ADDS/SUBS: 31^3
# register triples; B.VS: every multiple of 4 in -2^20 .. 2^20 - 4 except 0 (refused); RET: x0-x30.
EXPECTED_WORDS = {"movz": 262744, "adds": 29791, "subs": 29791, "bvs": 524287, "ret": 31}

TRUE, FALSE, MAYBE = 1, 0, 2


def and3(a, b):
    if a == FALSE or b == FALSE:
        return FALSE
    return TRUE if a == TRUE and b == TRUE else MAYBE


def or3(a, b):
    if a == TRUE or b == TRUE:
        return TRUE
    return FALSE if a == FALSE and b == FALSE else MAYBE


def not3(a):
    return a if a == MAYBE else 1 - a


class Unsupported(Exception):
    pass


def pattern(s):
    """A quoted bit pattern such as '01x' -> (width, mask, value)."""
    s = s.strip()
    if not (len(s) >= 2 and s[0] == "'" and s[-1] == "'"):
        raise Unsupported(f"value {s!r} is not a bit pattern")
    p = s[1:-1]
    mask = val = 0
    for ch in p:
        mask <<= 1
        val <<= 1
        if ch == "1":
            mask |= 1
            val |= 1
        elif ch == "0":
            mask |= 1
        elif ch != "x":
            raise Unsupported(f"bit pattern {s!r}")
    return len(p), mask, val


class Encoding:
    """One A64 instruction: merged fixed bits, field ranges, and conditions."""

    def __init__(self, chain):
        self.name = chain[-1]["name"]
        self.kind = chain[-1]["_type"]
        self.mask = self.val = 0
        self.levels = []  # per level: (fields visible at that level, condition)
        fields = {}
        for node in chain:
            enc = node.get("encoding") or {}
            for v in enc.get("values", []):
                if v["value"].get("_type") != "Values.Value":
                    raise Unsupported(f"{self.name}: encoding value {v['value'].get('_type')}")
                s, w = v["range"]["start"], v["range"]["width"]
                pw, pm, pv = pattern(v["value"]["value"])
                if pw != w:
                    raise Unsupported(f"{self.name}: pattern width {pw} != range width {w}")
                self.mask |= pm << s
                self.val |= pv << s
                if v["_type"] == "Instruction.Encodeset.Field":
                    fields[v["name"]] = (s, w)
                elif v["_type"] != "Instruction.Encodeset.Bits":
                    raise Unsupported(f"{self.name}: encodeset entry {v['_type']}")
            self.levels.append((dict(fields), node.get("condition")))
        self.fields = fields

    def field(self, word, name):
        s, w = self.fields[name]
        return (word >> s) & ((1 << w) - 1)

    def match(self, word):
        if (word & self.mask) != self.val:
            return FALSE
        r = TRUE
        for fields, cond in self.levels:
            if cond is not None:
                r = and3(r, self.cond(cond, word, fields))
                if r == FALSE:
                    return FALSE
        return r

    def cond(self, a, word, fields):
        t = a.get("_type")
        if t == "AST.Bool":
            return TRUE if a["value"] else FALSE
        if t == "AST.UnaryOp":
            if a["op"] != "!":
                raise Unsupported(f"unary {a['op']}")
            return not3(self.cond(a["expr"] if "expr" in a else a["value"], word, fields))
        if t == "AST.BinaryOp":
            op = a["op"]
            if op == "&&":
                l = self.cond(a["left"], word, fields)
                return FALSE if l == FALSE else and3(l, self.cond(a["right"], word, fields))
            if op == "||":
                l = self.cond(a["left"], word, fields)
                return TRUE if l == TRUE else or3(l, self.cond(a["right"], word, fields))
            if op in ("==", "!="):
                r = self.compare(a["left"], a["right"], word, fields)
                return r if op == "==" else not3(r)
            if op == "IN":
                return self.member(a["left"], a["right"], word, fields)
            raise Unsupported(f"binary {op}")
        if t == "AST.Function":
            return MAYBE  # e.g. IsFeatureImplemented(...): conservative
        raise Unsupported(f"condition node {t}")

    def operand(self, a, word, fields):
        """An identifier's field value as (width, value), or None if unknown."""
        if a.get("_type") == "AST.Identifier" and a["value"] in fields:
            s, w = fields[a["value"]]
            return w, (word >> s) & ((1 << w) - 1)
        return None

    def compare(self, l, r, word, fields):
        if r.get("_type") == "AST.Identifier" and l.get("_type") == "Values.Value":
            l, r = r, l
        x = self.operand(l, word, fields)
        if x is None or r.get("_type") != "Values.Value":
            if l.get("_type") in ("AST.Identifier", "AST.Function", "Values.Value") or \
               r.get("_type") in ("AST.Identifier", "AST.Function", "Values.Value"):
                return MAYBE
            raise Unsupported(f"comparison {l.get('_type')} with {r.get('_type')}")
        w, v = x
        pw, pm, pv = pattern(r["value"])
        if pw != w:
            raise Unsupported(f"{self.name}: comparison width {pw} with field width {w}")
        return TRUE if (v & pm) == pv else FALSE

    def member(self, l, r, word, fields):
        if r.get("_type") != "AST.Set":
            raise Unsupported(f"IN with {r.get('_type')}")
        out = FALSE
        for v in r["values"]:
            out = or3(out, self.compare(l, v, word, fields))
        return out


def load(path, allow_unpinned=False):
    """Hash the raw bytes and compare them with the pin before parsing anything.

    Returns (digest, meta, encodings); meta and encodings are None if the file is not the
    pinned release and allow_unpinned is not set, in which case it was never parsed."""
    with open(path, "rb") as f:
        raw = f.read()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != MRS_INSTRUCTIONS_SHA256 and not allow_unpinned:
        return digest, None, None
    data = json.loads(raw)
    encs = []
    unknown = {}

    def walk(node, chain):
        chain = chain + [node]
        t = node.get("_type")
        children = node.get("children") or []
        if t == "Instruction.Instruction":
            encs.append(Encoding(chain))
        elif t == "Instruction.InstructionAlias":
            # An alias is another assembler spelling of an instruction's encoding (for example
            # MOV for ORR); it defines no encoding of its own. One that carried encoding bits
            # would be a construct this checker does not know, so it stops the check.
            if (node.get("encoding") or {}).get("values") or children:
                raise Unsupported(f"alias {node.get('name')!r} with its own encoding or children")
        elif not children:
            # Any other leaf is a construct this checker does not know: an encoding hidden in it
            # would otherwise go unchecked, so the check stops rather than skipping it.
            unknown.setdefault(t, node.get("name"))
        for c in children:
            walk(c, chain)

    for s in data["instructions"]:
        if s.get("name") == "A64":
            walk(s, [])
    if unknown:
        raise Unsupported("leaf node type(s) in the A64 hierarchy: " +
                          ", ".join(f"{t} (e.g. {n!r})" for t, n in sorted(unknown.items(), key=str)))
    return digest, data.get("_meta", {}), encs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--instructions", required=True)
    ap.add_argument("--capstanc", default=os.path.join(ROOT, "build", "capstanc-native"))
    ap.add_argument("--encoder", default=os.path.join(HERE, "encoder.cap"),
                    help="encoder source to check (the CI self-test passes a seeded-broken copy)")
    ap.add_argument("--allow-unpinned", action="store_true",
                    help="development only: run against a different release, and say so")
    ap.add_argument("--self-test-truncate", type=int, default=None, metavar="N",
                    help="self-test only: keep the first N lines of the dump; the check must fail")
    ap.add_argument("--self-test-duplicate", choices=sorted(FORMS), default=None, metavar="FORM",
                    help="self-test only: add a second copy of FORM's encoding to Arm's table, so "
                         "that its words match two encodings; the check must fail")
    args = ap.parse_args()

    if args.allow_unpinned and (os.environ.get("CI") or os.environ.get("GITHUB_ACTIONS")):
        print("FAIL --allow-unpinned is for local development only and is refused in CI")
        return 1
    if not os.path.isfile(args.instructions):
        # A missing pinned input is a failure, never a skip: CI must not pass without the check.
        print(f"FAIL pinned input missing: {args.instructions} ({MRS_RELEASE}, "
              f"Instructions.json sha256 {MRS_INSTRUCTIONS_SHA256}); fetch it with mrs_fetch.sh")
        return 1
    digest, meta, encs = load(args.instructions, args.allow_unpinned)
    print(f"Instructions.json sha256: {digest}")
    if encs is None:
        print(f"FAIL Instructions.json is not the pinned {MRS_RELEASE} ({MRS_INSTRUCTIONS_SHA256}); "
              "it was not parsed")
        return 1
    print(f"AARCHMRS: {meta.get('version')}")
    print(f"licence: {meta.get('license')}")
    if digest != MRS_INSTRUCTIONS_SHA256:
        print("WARNING unpinned release (--allow-unpinned); results are not evidence for the pin")
    print(f"A64 encodings: {len(encs)}")
    byname = {e.name: e for e in encs}
    for form, (name, _, _) in FORMS.items():
        if name not in byname:
            print(f"FAIL Arm's table has no {name}")
            return 1
    if args.self_test_duplicate is not None:
        dup = copy.copy(byname[FORMS[args.self_test_duplicate][0]])
        dup.name += "_SELFTEST_DUPLICATE"
        encs.append(dup)
        print(f"SELF-TEST Arm's table given a second copy of {FORMS[args.self_test_duplicate][0]} "
              f"as {dup.name}")

    tmp = tempfile.mkdtemp(prefix="a64-mrs-")
    try:
        exe = os.path.join(tmp, "oracle_dump")
        subprocess.run([args.capstanc, "native", "-o", exe, "--rt",
                        os.path.join(ROOT, "lib", "native", "rt.cap"),
                        args.encoder, os.path.join(HERE, "oracle_dump.cap")],
                       check=True, capture_output=True, text=True)
        os.chmod(exe, 0o700)
        dump = subprocess.run([exe], check=True, capture_output=True, text=True).stdout.splitlines()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if args.self_test_truncate is not None:
        print(f"SELF-TEST dump truncated to its first {args.self_test_truncate} of {len(dump)} lines")
        dump = dump[:args.self_test_truncate]

    cases = []
    for line in dump:
        parts = line.split()
        if parts[-1] != "none":
            cases.append((parts[0], [int(x) for x in parts[1:-1]], int(parts[-1])))

    counts = {form: sum(1 for c in cases if c[0] == form) for form in FORMS}
    if counts != EXPECTED_WORDS or len(cases) != sum(EXPECTED_WORDS.values()):
        for form in FORMS:
            if counts[form] != EXPECTED_WORDS[form]:
                print(f"FAIL word count {form}: {counts[form]} words, expected {EXPECTED_WORDS[form]}")
        print(f"FAIL word count: {len(cases)} words in the dump, expected {sum(EXPECTED_WORDS.values())}")
        return 1

    # Per form, the candidates that could match any of its words: an encoding can only match
    # if it agrees with the form's fixed bits wherever both are fixed outside the operand bits.
    failures = 0
    for form, (name, operands, fixed) in FORMS.items():
        target = byname[name]
        ws = [c for c in cases if c[0] == form]
        varying = 0
        for _, _, w in ws:
            varying |= w ^ ws[0][2]
        base = ws[0][2]
        cands = [e for e in encs if (base & e.mask & ~varying) == (e.val & ~varying)]
        bad = 0
        for _, ops, w in ws:
            definite = [e for e in cands if e.match(w) == TRUE]
            maybe = [e for e in cands if e.match(w) == MAYBE]
            ok = definite == [target] and not maybe
            want = dict(zip(operands, expected_operands(form, ops)))
            want.update(fixed)
            for f, v in want.items():
                if target.field(w, f) != v:
                    ok = False
            if not ok:
                bad += 1
                if bad <= 5:
                    print(f"FAIL {form} {ops} {w:08x}: definite {[e.name for e in definite]}, "
                          f"maybe {[e.name for e in maybe]}, fields "
                          f"{ {f: target.field(w, f) for f in want} } want {want}")
        print(f"mrs/{form}: {len(ws) - bad}/{len(ws)} words decode uniquely to {name} "
              f"with the intended fields ({len(cands)} candidate encodings)")
        failures += bad

    if failures:
        print(f"mrs: {failures} disagreement(s) with Arm's specification")
        return 1
    print(f"mrs: encoder agrees with Arm's {MRS_RELEASE} encodings in every case")
    return 0


def expected_operands(form, ops):
    if form == "movz":
        rd, imm, shift = ops
        return [rd, imm, shift // 16]
    if form in ("adds", "subs"):
        return ops
    if form == "bvs":
        return [(ops[0] >> 2) & 0x7FFFF]
    if form == "ret":
        return ops
    raise ValueError(form)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Unsupported as e:
        print(f"FAIL unsupported construct in Arm's data: {e}")
        sys.exit(1)
