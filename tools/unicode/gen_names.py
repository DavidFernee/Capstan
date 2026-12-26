#!/usr/bin/env python3
"""Generate the Unicode tables of path names (SINK-TYPES-PATHS-V0.1, decision D4).

A PathName is valid UTF-8 in Normalization Form C whose code points are all allowed. The data
that decides it comes from one pinned version of the Unicode Character Database, UCD_VERSION
below, and is written as the same encoded strings into each implementation of the
validator, between the markers "BEGIN GENERATED unicode-names" and "END GENERATED
unicode-names":

  runtime/capstan_rt.h     the C runtime (cap_validate_name, cap_validate_path)
  lib/native/rt.cap        the native runtime (rt_validate_name, rt_validate_path)
  bootstrap/capstan0.py    stage 0 (b_validate_name, b_validate_path)
  compiler/ast.cap         the compiler's own run of the validator on a whole literal
  verification/ccam_m_names.cap  the definition that the CCAM v0.2-M evaluator runs

The tables, each a sequence of fixed-width records in a 64-letter alphabet (a code point is
four letters, 24 bits, most significant first; see enc()):

  ALLOWED  code-point ranges [lo, hi] a name may hold: every assigned code point except the
           general categories Cc, Cf, Cs, Co, Cn, Zl, Zp, and Zs other than U+0020
  CCC      ranges [lo, hi, class] of nonzero canonical combining class (class: two letters)
  DECOMP   [cp, a, b]: the canonical decomposition of cp, one step (b = 0 for a singleton);
           Hangul syllables are algorithmic and not listed
  COMP     [a, b, cp]: the primary composites, sorted by (a, b): DECOMP entries of two code
           points whose composite is not excluded from composition

ALLOWED also leaves out every character that a Windows best-fit ("A" API) conversion turns into
a byte D4 refuses anywhere (decision D9, the WorstFit attack): BF_REFUSED below, from
tools/unicode/bestfit-map.txt, which tools/unicode/bestfit.py derives from the published tables.

  BFMAP    [cp, byte, mask]: cp becomes the ASCII byte (two letters) under the code pages of mask
           (three letters, bit k for BF_CODEPAGES[k]); the implementations check a name's image
           under each code page against the positional rules (no leading '-', no device name, no
           8.3 alias NAME~N)

A second block, "BEGIN GENERATED unicode-fold" ... "END GENERATED unicode-fold", is written into
the three runtimes only (the compiler does not look up names on a volume). It is the data of
the exact-name rule (decision D8) on a directory that folds names as Linux's utf8 casefolding
does (ext4, f2fs, tmpfs: fs/unicode, "nfdicf"): each code point is replaced by its full case
folding (CaseFolding.txt statuses C and F, which is str.casefold) or else its canonical
decomposition, repeatedly, and a Default_Ignorable_Code_Point by nothing; the result is put in
canonical order. Tables:

  FOLD       [cp, a, b, c]: the full case folding of cp, where it is not cp (c, b: 0 if absent)
  IGNORE     ranges [lo, hi] of Default_Ignorable_Code_Point (DerivedCoreProperties-15.1.0,
             IGNORABLE below), which the kernel's tables fold to nothing
  FOLDCLASS  ranges [lo, hi, f] (f one letter): f = 1 where a name holding cp is never the only
             spelling of its fold key (cp folds to something else, or another code point folds to
             exactly cp); f = 2 where another code point's key of two or more code points begins
             with cp, so a name of more than one code point holding it may not be. Ignorables are
             not counted here: the runtimes probe for a kernel that ignores them.
  PARTNER    [cp, m]: for a code point that another one folds to exactly (f = 1 above, key
             [cp]), the least such m, where both were assigned by Unicode 3.2
  OLD        ranges [lo, hi] of the code points Unicode 3.2 assigned (unicodedata.ucd_3_2_0)

A probe for whether a directory folds names replaces one code point of a name by another spelling
with the same key, its PARTNER or its own key, made only of code points in OLD: the decompositions
and case foldings of those are the same in every version since, so the kernel's tables (Unicode
12.1, or any later) fold the two spellings together, and a probe that misses proves the directory
does not fold.

Pinning: the data is generated from Python's unicodedata, so this script refuses to write, and
--check fails, unless that is UCD_VERSION (Python 3.13; CI pins it). The data in the four files is what the implementations use; it does not
change when Python's does. tests/unit/path_names_agree.py checks the four copies are identical,
regenerates them when the running Python has the pinned version, and runs the implementations
against each other and against unicodedata.

  python3 -I tools/unicode/gen_names.py          rewrite the four blocks
  python3 -I tools/unicode/gen_names.py --check  exit 1 if a block differs from the generator
"""
from __future__ import annotations

import os
import sys
import unicodedata

UCD_VERSION = "15.1.0"
# Decision D9: Windows best-fit. A program that converts a name with an "A" API turns a character
# its code page lacks into a "best fit" (the WorstFit attack). tools/unicode/bestfit-map.txt holds
# every conversion to an ASCII byte in Microsoft's published tables (tools/unicode/bestfit.py).
# BF_REFUSED: a name may not hold a character that any table turns into a byte D4 refuses
# anywhere in a name: a control (0x00 to 0x1F, 0x7F), '"', '*', '/', ':', '<', '>', '?', '\\',
# '|', and '.', which would add an extension or make ".." (D9 as decided named '/', '\\', '.'
# and ':'; review rv22 applied the same reasoning to every byte D4 refuses). The rules that
# depend on position (no leading '-', no Windows device name, and no 8.3 alias "NAME~N") are
# applied to the name's best-fit image under each code page, from BFMAP.
BF_BAD = set(range(0x20)) | {0x7F} | set(b'"*/:<>?\\|.')
BF_CODEPAGES = ["874", "932", "936", "949", "950", "1250", "1251", "1252", "1253", "1254", "1255", "1256",
                "1257", "1258", "1361"]


def bestfit_rows() -> list[tuple[int, int, int]]:
    rows = []
    for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "bestfit-map.txt"), encoding="ascii"):
        if line.startswith("#") or not line.strip():
            continue
        u, b, cps = line.split()
        rows.append((int(u, 16), int(b, 16), sum(1 << BF_CODEPAGES.index(c) for c in cps.split(","))))
    return rows


BF_REFUSED = {u for u, b, _ in bestfit_rows() if b in BF_BAD}


# Default_Ignorable_Code_Point in DerivedCoreProperties-15.1.0.txt (Python's unicodedata does not
# carry the property; this is the file's list, SHA-256
# 690404353f79ab8bf54008862f6f29ac4ba870daa31d547f8f528a984496649f).
IGNORABLE = [(0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
             (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
             (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
             (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF)]
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
SBASE, LBASE, VBASE, TBASE, LCOUNT, VCOUNT, TCOUNT = 0xAC00, 0x1100, 0x1161, 0x11A7, 19, 21, 28
NCOUNT, SCOUNT = VCOUNT * TCOUNT, LCOUNT * VCOUNT * TCOUNT


def enc(v: int, width: int = 4) -> str:
    return "".join(ALPHA[(v >> (6 * (width - 1 - k))) & 63] for k in range(width))


def tables() -> dict[str, str]:
    u = unicodedata
    allowed: list[list[int]] = []
    ccc: list[list[int]] = []
    decomp: list[tuple[int, int, int]] = []
    for cp in range(0x110000):
        c = chr(cp)
        cat = u.category(c)
        if cat not in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") and not (cat == "Zs" and cp != 0x20) and cp not in BF_REFUSED:
            if allowed and allowed[-1][1] == cp - 1:
                allowed[-1][1] = cp
            else:
                allowed.append([cp, cp])
        k = u.combining(c)
        if k:
            if ccc and ccc[-1][1] == cp - 1 and ccc[-1][2] == k:
                ccc[-1][1] = cp
            else:
                ccc.append([cp, cp, k])
        if SBASE <= cp < SBASE + SCOUNT:
            continue
        d = u.decomposition(c)
        if d and not d.startswith("<"):
            parts = [int(x, 16) for x in d.split()]
            assert 1 <= len(parts) <= 2, (hex(cp), d)
            decomp.append((cp, parts[0], parts[1] if len(parts) == 2 else 0))
    comp = sorted((a, b, cp) for cp, a, b in decomp if b and u.normalize("NFC", chr(cp)) == chr(cp))
    # BFMAP: [cp, byte, mask] for each allowed code point some code page turns into a letter, a
    # digit, '$', '-', ' ' or '~': all that the positional rules read in an image.
    keep = set(b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789$- ~")
    bfmap = sorted((cp, b, m) for cp, b, m in bestfit_rows() if cp not in BF_REFUSED and b in keep
                   and any(lo <= cp <= hi for lo, hi in allowed))
    return {
        "ALLOWED": "".join(enc(lo) + enc(hi) for lo, hi in allowed),
        "CCC": "".join(enc(lo) + enc(hi) + enc(k, 2) for lo, hi, k in ccc),
        "DECOMP": "".join(enc(cp) + enc(a) + enc(b) for cp, a, b in decomp),
        "COMP": "".join(enc(a) + enc(b) + enc(cp) for a, b, cp in comp),
        "BFMAP": "".join(enc(cp) + enc(b, 2) + enc(m, 3) for cp, b, m in bfmap),
    }


def canonical_decomposition(cp: int) -> list[int]:
    """One step of cp's canonical decomposition (Hangul algorithmically), or []."""
    if SBASE <= cp < SBASE + SCOUNT:
        s = cp - SBASE
        out = [LBASE + s // NCOUNT, VBASE + (s % NCOUNT) // TCOUNT]
        return out + [TBASE + s % TCOUNT] if s % TCOUNT else out
    d = unicodedata.decomposition(chr(cp))
    return [] if not d or d.startswith("<") else [int(x, 16) for x in d.split()]


def ignorable(cp: int) -> bool:
    return any(lo <= cp <= hi for lo, hi in IGNORABLE)


def fold_key(cps: list[int], strip: bool, memo: dict) -> list[int]:
    """The kernel's nfdicf of cps: each code point folded (C+F) or else decomposed, repeatedly,
    an ignorable dropped when strip, then canonical order (a stable sort of each run of
    non-starters by combining class)."""
    out: list[int] = []
    for cp in cps:
        key = memo.get((cp, strip))
        if key is None:
            if strip and ignorable(cp):
                key = []
            else:
                f = [ord(x) for x in chr(cp).casefold()] if not 0xD800 <= cp < 0xE000 else [cp]
                step = f if f != [cp] else canonical_decomposition(cp)
                key = [cp] if not step else fold_key(step, strip, memo)
            memo[(cp, strip)] = key
        out += key
    i = 0
    while i < len(out):
        if unicodedata.combining(chr(out[i])):
            j = i
            while j < len(out) and unicodedata.combining(chr(out[j])):
                j += 1
            out[i:j] = sorted(out[i:j], key=lambda c: unicodedata.combining(chr(c)))
            i = j
        else:
            i += 1
    return out


def fold_tables() -> dict[str, str]:
    u = unicodedata
    old = u.ucd_3_2_0
    memo: dict = {}
    fold: list[tuple[int, list[int]]] = []
    keys: dict[int, list[int]] = {}
    for cp in range(0x110000):
        if 0xD800 <= cp < 0xE000:
            continue
        f = [ord(x) for x in chr(cp).casefold()]
        if f != [cp]:
            assert len(f) <= 3, hex(cp)
            fold.append((cp, f))
        keys[cp] = fold_key([cp], False, memo)
    pre1: set[int] = set()
    prem: set[int] = set()
    by_key: dict[tuple[int, ...], list[int]] = {}
    for cp, k in keys.items():
        by_key.setdefault(tuple(k), []).append(cp)
        if k != [cp]:
            (pre1 if len(k) == 1 else prem).add(k[0])
    cls: list[list[int]] = []
    for cp in range(0x110000):
        if 0xD800 <= cp < 0xE000:
            continue
        f = 1 if keys[cp] != [cp] or cp in pre1 else 2 if cp in prem else 0
        if not f:
            continue
        if cls and cls[-1][1] == cp - 1 and cls[-1][2] == f:
            cls[-1][1] = cp
        else:
            cls.append([cp, cp, f])
    # A probe is certain only where both spellings were assigned by Unicode 3.2, whose
    # decompositions and case foldings every later version keeps (OLD).
    old_ranges: list[list[int]] = []
    for cp in range(0x110000):
        if 0xD800 <= cp < 0xE000 or old.category(chr(cp)) == "Cn":
            continue
        if old_ranges and old_ranges[-1][1] == cp - 1:
            old_ranges[-1][1] = cp
        else:
            old_ranges.append([cp, cp])
    def known(c: int) -> bool:
        return old.category(chr(c)) != "Cn" and c not in (0, 0x2F)
    partner: list[tuple[int, int]] = []
    for cp in sorted(pre1):
        same = [m for m in by_key.get((cp,), []) if m != cp and known(m)]
        if known(cp) and same:
            partner.append((cp, min(same)))
    pad = lambda xs: xs + [0] * (3 - len(xs))
    return {
        "FOLD": "".join(enc(cp) + "".join(enc(x) for x in pad(f)) for cp, f in fold),
        "IGNORE": "".join(enc(lo) + enc(hi) for lo, hi in IGNORABLE),
        "FOLDCLASS": "".join(enc(lo) + enc(hi) + enc(f, 1) for lo, hi, f in cls),
        "PARTNER": "".join(enc(cp) + enc(m) for cp, m in partner),
        "OLD": "".join(enc(lo) + enc(hi) for lo, hi in old_ranges),
    }


BEGIN = "BEGIN GENERATED unicode-names"
END = "END GENERATED unicode-names"
HEAD = f"tools/unicode/gen_names.py, UCD {UCD_VERSION}; do not edit"


def block(kind: str, t: dict[str, str], begin: str = BEGIN, end: str = END, version: bool = True) -> str:
    if kind == "c":
        lines = [f"/* {begin} ({HEAD}) */"]
        lines += [f'static const char cap_ucd_{k.lower()}[] = "{v}";' for k, v in t.items()]
        lines += [f"/* {end} */"]
    elif kind == "rt":
        lines = [f"// {begin} ({HEAD})"]
        lines += [f'const string RT_UCD_{k} = "{v}";' for k, v in t.items()]
        lines += [f"// {end}"]
    elif kind == "ast":
        lines = [f"// {begin} ({HEAD})"]
        lines += [f'export const string UCD_{k} = "{v}";' for k, v in t.items()]
        lines += [f"// {end}"]
    elif kind == "ccam":
        lines = [f"// {begin} ({HEAD})"]
        lines += [f'const string CCAM_M_UCD_{k} = "{v}";' for k, v in t.items()]
        lines += [f"// {end}"]
    else:
        lines = [f"# {begin} ({HEAD})"] + ([f'_UCD_VERSION = "{UCD_VERSION}"'] if version else [])
        lines += [f'_UCD_{k} = "{v}"' for k, v in t.items()]
        lines += [f"# {end}"]
    return "\n".join(lines)


FOLD_BEGIN = "BEGIN GENERATED unicode-fold"
FOLD_END = "END GENERATED unicode-fold"


FILES = [("runtime/capstan_rt.h", "c"), ("lib/native/rt.cap", "rt"),
         ("bootstrap/capstan0.py", "py"), ("compiler/ast.cap", "ast"),
         ("verification/ccam_m_names.cap", "ccam")]


def splice(text: str, new: str, begin: str = BEGIN, end: str = END) -> str | None:
    a = text.find(begin)
    b = text.find(end)
    if a < 0 or b < a:
        return None
    a = text.rfind("\n", 0, a) + 1
    b = text.find("\n", b)
    b = len(text) if b < 0 else b
    return text[:a] + new + text[b:]


def main() -> int:
    check = "--check" in sys.argv[1:]
    if unicodedata.unidata_version != UCD_VERSION:
        # Never a silent skip: the tables cannot be checked against another version's data.
        print(f"gen_names: Python's UCD is {unicodedata.unidata_version}, not the pinned {UCD_VERSION} (Python 3.13); "
              f"nothing {'checked' if check else 'generated'}")
        return 1 if check else 2
    t = tables()
    ft = fold_tables()
    bad = 0
    for rel, kind in FILES:
        path = os.path.join(ROOT, rel)
        text = open(path, encoding="utf-8").read()
        out = splice(text, block(kind, t))
        if out is None:
            print(f"gen_names: {rel} has no {BEGIN} block")
            bad += 1
            continue
        if kind not in ("ast", "ccam"):
            out = splice(out, block(kind, ft, FOLD_BEGIN, FOLD_END, False), FOLD_BEGIN, FOLD_END)
            if out is None:
                print(f"gen_names: {rel} has no {FOLD_BEGIN} block")
                bad += 1
                continue
        if out != text:
            if check:
                print(f"gen_names: {rel} differs from the generator")
                bad += 1
            else:
                open(path, "w", encoding="utf-8").write(out)
    if not check:
        print("gen_names: " + ", ".join(f"{k} {len(v)} letters" for k, v in {**t, **ft}.items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
