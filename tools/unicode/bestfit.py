#!/usr/bin/env python3
"""Derive the code points of decision D9 (SINK-TYPES-PATHS-V0.1) from Microsoft's published
Windows best-fit tables.

A Windows program that calls an "A" (ANSI code page) API converts a UTF-16 name with
WideCharToMultiByte, which by default maps a character the code page lacks to a "best fit": a
fullwidth solidus becomes '/', a yen sign '\\' in code page 932 (the WorstFit attack). A name that
holds one of them is then another path, or a drive or stream name, on such a program. Decision D9
refuses, in every name, each character that any of these tables maps to '/', '\\', '.' or ':', and
(as extended after review rv22) applies every other rule of a name to its best-fit image under
each code page: see gen_names.py.

The tables are https://www.unicode.org/Public/MAPPINGS/VENDORS/MICSFT/WindowsBestFit/bestfitN.txt
for the code pages below. Each file's WCTABLE lists, for a UTF-16 code unit, the code-page byte (or
byte pair) it converts to.

  python3 -I tools/unicode/bestfit.py DIR [--check]
      write (or check) tools/unicode/bestfit-map.txt, every conversion of a code point to an
      ASCII byte in DIR/bestfit*.txt, after checking each file's SHA-256. gen_names.py reads the
      map, so the tables themselves need not be in the repository.
"""
from __future__ import annotations

import hashlib
import os
import sys

# The files as published (the same bytes were obtained from two independent mirrors of
# unicode.org, which this session could not reach directly, on 10 December 2026).
SHA256 = {
    "874": "663f43ca662e037c4534cb16298b560f29ce29c27b49b3589601ec3d97dd89fd",
    "932": "2614cfea35c3c86c41d33198793a84ca44edee3cf0ee0013a61a43fba4ece331",
    "936": "e5070a2d6ad26619f5872ddbe64d3381c11620af5adbb04cda0f0abb1a91fdae",
    "949": "50e13b60ea8fda66a8223ecc85270e0f182303222244e2345d3d57f3e839d20a",
    "950": "cf8c23389a42a226ea707f7ec32c665556d1fc3364db25bd765ce64d54eaee2a",
    "1250": "cef9f171e67b09445bcb3f9ffccdc89418250ff825f1bd2d29a92d2074d7a53b",
    "1251": "59ec85612ff908d9da0e877893c935941e56b13a2882b4fb9c9599be3d1ce4e7",
    "1252": "72ea23c939c5b26fae7aded0207b327e2f3902d7d3c168d7087f5cfc38ee76a9",
    "1253": "ea80c442aff7f09b36da6335f85f8e527f51c146beeb9825ec00d1b6ca99a99e",
    "1254": "3d02512087634dc493b720992b590277736ffb2d5b0b665d69b6b9727e2c361a",
    "1255": "fdd4bdda74f6571d89171b0070ac052cd3714c395dc3d1799bcd5e4a4da6f83a",
    "1256": "745c447ada04a838da8bea406c13f446c7453b6371e8c6c7863a632443d56007",
    "1257": "b8c5d7f3b8c25c3d5625d44dd3d6ee7a06e652ddf77373d050282c1cb7517366",
    "1258": "5d52a9357b7d6b5b5014ed5a51be0ff9809b0c33625793d2a4feaf502e0682f1",
    "1361": "7dcda2d5d2cfc5ddf43757d589a0106e020ef0d9b84de47f08e18297ae0fe1ec",
}
# The code pages, in the order of the mask bits of BFMAP (bit k is CODEPAGES[k]).
CODEPAGES = ["874", "932", "936", "949", "950", "1250", "1251", "1252", "1253", "1254", "1255", "1256",
             "1257", "1258", "1361"]
MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bestfit-map.txt")


def derive(directory: str) -> dict[int, dict[int, set[str]]]:
    """{code point: {ASCII byte: {code pages}}} for every code point that a table converts to a
    byte below 0x80 other than itself."""
    found: dict[int, dict[int, set[str]]] = {}
    for cp, digest in SHA256.items():
        data = open(os.path.join(directory, f"bestfit{cp}.txt"), "rb").read()
        if hashlib.sha256(data).hexdigest() != digest:
            raise SystemExit(f"bestfit{cp}.txt: SHA-256 differs from the published file")
        state = ""
        for line in data.decode("latin-1").split("\n"):
            tok = line.split(";")[0].split()
            if not tok:
                continue
            if tok[0].upper() in ("CODEPAGE", "CPINFO", "MBTABLE", "DBCSRANGE", "DBCSTABLE", "WCTABLE", "ENDCODEPAGE"):
                state = tok[0].upper()
                continue
            if state == "WCTABLE" and len(tok) >= 2:
                u, b = int(tok[0], 16), int(tok[1], 16)
                if b < 0x80 and u != b:
                    found.setdefault(u, {}).setdefault(b, set()).add(cp)
    return found


def render(found: dict[int, dict[int, set[str]]]) -> str:
    out = ["# The Windows best-fit conversions to ASCII (decision D9), derived by tools/unicode/bestfit.py",
           "# from the published tables (SHA-256 in bestfit.py). One line per code point and byte:",
           "# code point, the byte it becomes, the code pages that convert it so. Do not edit."]
    for u in sorted(found):
        for b in sorted(found[u]):
            out.append(f"{u:04X} {b:02X} " + ",".join(c for c in CODEPAGES if c in found[u][b]))
    return "\n".join(out) + "\n"


def load() -> list[tuple[int, int, int]]:
    """(code point, byte, mask of CODEPAGES) from the pinned map."""
    rows = []
    for line in open(MAP, encoding="ascii"):
        if line.startswith("#") or not line.strip():
            continue
        u, b, cps = line.split()
        rows.append((int(u, 16), int(b, 16), sum(1 << CODEPAGES.index(c) for c in cps.split(","))))
    return rows


def main() -> int:
    """bestfit.py DIR: write tools/unicode/bestfit-map.txt from DIR/bestfit*.txt; --check: fail if
    the committed map differs."""
    text = render(derive(sys.argv[1]))
    if "--check" in sys.argv:
        if open(MAP, encoding="ascii").read() != text:
            print("bestfit: tools/unicode/bestfit-map.txt differs from the tables")
            return 1
        return 0
    open(MAP, "w", encoding="ascii").write(text)
    print(f"bestfit: {text.count(chr(10)) - 3} conversions written to tools/unicode/bestfit-map.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
