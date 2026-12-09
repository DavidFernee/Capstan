#!/usr/bin/env python3
"""Generate the Unicode tables of path names (SINK-TYPES-PATHS-V0.1, decision D4).

A PathName is valid UTF-8 in Normalization Form C whose code points are all allowed. The data
that decides it comes from one pinned version of the Unicode Character Database, UCD_VERSION
below, and is written as the same four encoded strings into each implementation of the
validator, between the markers "BEGIN GENERATED unicode-names" and "END GENERATED
unicode-names":

  runtime/capstan_rt.h     the C runtime (cap_validate_name, cap_validate_path)
  lib/native/rt.cap        the native runtime (rt_validate_name, rt_validate_path)
  bootstrap/capstan0.py    stage 0 (b_validate_name, b_validate_path)
  compiler/ast.cap         the compiler's own run of the validator on a whole literal

The tables, each a sequence of fixed-width records in a 64-letter alphabet (a code point is
four letters, 24 bits, most significant first; see enc()):

  ALLOWED  code-point ranges [lo, hi] a name may hold: every assigned code point except the
           general categories Cc, Cf, Cs, Co, Cn, Zl, Zp, and Zs other than U+0020
  CCC      ranges [lo, hi, class] of nonzero canonical combining class (class: two letters)
  DECOMP   [cp, a, b]: the canonical decomposition of cp, one step (b = 0 for a singleton);
           Hangul syllables are algorithmic and not listed
  COMP     [a, b, cp]: the primary composites, sorted by (a, b): DECOMP entries of two code
           points whose composite is not excluded from composition

ALLOWED also leaves out every character that a Windows best-fit ("A" API) conversion maps to
'/', '\\', '.' or ':' (decision D9, the WorstFit attack): BESTFIT below, derived from the
published tables by tools/unicode/bestfit.py.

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
# Decision D9: the characters a Windows best-fit conversion maps to '/', '\\', '.' or ':', from
# the best-fit tables Microsoft published at
# https://www.unicode.org/Public/MAPPINGS/VENDORS/MICSFT/WindowsBestFit/ (bestfit874, 932, 936,
# 949, 950, 1250 to 1258 and 1361.txt; tools/unicode/bestfit.py derives this list from them and
# lists their SHA-256).
BESTFIT = {
    0x00A5: "\\ (932)", 0x00B4: "/ (1253)", 0x0589: ": (1250, 1252, 1254)", 0x2044: "/ (1250, 1252, 1254)",
    0x20A9: "\\ (949, 1361)", 0x2215: "/ (1250, 1252, 1254)", 0x2216: "\\ (1250, 1252, 1254)",
    0x2236: ": (1250, 1252, 1254)", 0xFF0E: ". (874, 1250-1258)", 0xFF0F: "/ (874, 1250-1258)",
    0xFF1A: ": (874, 1250-1258)", 0xFF3C: "\\ (874, 1250-1258)",
}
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
        if cat not in ("Cc", "Cf", "Cs", "Co", "Cn", "Zl", "Zp") and not (cat == "Zs" and cp != 0x20) and cp not in BESTFIT:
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
    return {
        "ALLOWED": "".join(enc(lo) + enc(hi) for lo, hi in allowed),
        "CCC": "".join(enc(lo) + enc(hi) + enc(k, 2) for lo, hi, k in ccc),
        "DECOMP": "".join(enc(cp) + enc(a) + enc(b) for cp, a, b in decomp),
        "COMP": "".join(enc(a) + enc(b) + enc(cp) for a, b, cp in comp),
    }


BEGIN = "BEGIN GENERATED unicode-names"
END = "END GENERATED unicode-names"
HEAD = f"tools/unicode/gen_names.py, UCD {UCD_VERSION}; do not edit"


def block(kind: str, t: dict[str, str]) -> str:
    if kind == "c":
        lines = [f"/* {BEGIN} ({HEAD}) */"]
        lines += [f'static const char cap_ucd_{k.lower()}[] = "{v}";' for k, v in t.items()]
        lines += [f"/* {END} */"]
    elif kind == "rt":
        lines = [f"// {BEGIN} ({HEAD})"]
        lines += [f'const string RT_UCD_{k} = "{v}";' for k, v in t.items()]
        lines += [f"// {END}"]
    elif kind == "ast":
        lines = [f"// {BEGIN} ({HEAD})"]
        lines += [f'export const string UCD_{k} = "{v}";' for k, v in t.items()]
        lines += [f"// {END}"]
    else:
        lines = [f"# {BEGIN} ({HEAD})", f'_UCD_VERSION = "{UCD_VERSION}"']
        lines += [f'_UCD_{k} = "{v}"' for k, v in t.items()]
        lines += [f"# {END}"]
    return "\n".join(lines)


FILES = [("runtime/capstan_rt.h", "c"), ("lib/native/rt.cap", "rt"),
         ("bootstrap/capstan0.py", "py"), ("compiler/ast.cap", "ast")]


def splice(text: str, new: str) -> str | None:
    a = text.find(BEGIN)
    b = text.find(END)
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
    bad = 0
    for rel, kind in FILES:
        path = os.path.join(ROOT, rel)
        text = open(path, encoding="utf-8").read()
        out = splice(text, block(kind, t))
        if out is None:
            print(f"gen_names: {rel} has no {BEGIN} block")
            bad += 1
            continue
        if out != text:
            if check:
                print(f"gen_names: {rel} differs from the generator")
                bad += 1
            else:
                open(path, "w", encoding="utf-8").write(out)
    if not check:
        print("gen_names: " + ", ".join(f"{k} {len(v)} letters" for k, v in t.items()))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
