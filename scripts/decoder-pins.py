#!/usr/bin/env python3
"""Audited decoders (decision 10 of 13 December 2026; IMPLICIT-FLOW-V0.1 R7).

An audited decoder is a file whose text's SHA-256 is pinned in compiler/seachest_pin.cap
(decoder_pins). Only such a file may call unmark(), which turns a Tainted int or Tainted bool
into an int or bool. This script checks, fail closed:

  1. every pin names a file under lib/std/, lib/net/, lib/shackle/, lib/shroud/, compiler/ or tools/,
     and that file's text has exactly the pinned SHA-256 (a decoder edited without a reviewed
     re-pin is reported here, and the compiler stops granting it unmark());
  2. the number of unmark() call sites outside tests/ equals tests/unmark_ceiling.txt, so the
     count can rise only by a reviewed change to the ceiling.

  python3 -I scripts/decoder-pins.py           check (exit 1 on any failure)
  python3 -I scripts/decoder-pins.py --print   print the current SHA-256 of each pinned path
  python3 -I scripts/decoder-pins.py --update PATH...
                                               re-pin the given paths (or all pinned paths) to
                                               their current text, after review
"""
import hashlib
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
PINS = ROOT / "compiler" / "seachest_pin.cap"
CEILING = ROOT / "tests" / "unmark_ceiling.txt"
ALLOWED = ("lib/std/", "lib/net/", "lib/shackle/", "lib/shroud/", "compiler/", "tools/")
PIN_RE = re.compile(r'pins\.push\("([0-9a-f]{64}) ([^"]+)"\);')
STRING_RE = re.compile(r'"(?:\\.|[^"\\])*"')
CALL_RE = re.compile(r'(?<![A-Za-z0-9_])unmark\s*\(')


def pins():
    text = PINS.read_text(encoding="utf-8")
    start = text.index("export List<string> decoder_pins()")
    body = text[start:text.index("\n}\n", start)]
    return PIN_RE.findall(body)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unmark_sites():
    sites = []
    for f in sorted(ROOT.rglob("*.cap")):
        rel = f.relative_to(ROOT).as_posix()
        if rel.startswith(("tests/", "build/", ".git/")):
            continue
        for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            code = STRING_RE.sub('""', line).split("//", 1)[0]
            sites.extend(f"{rel}:{n}" for _ in CALL_RE.finditer(code))
    return sites


def main():
    entries = pins()
    if "--update" in sys.argv:
        want = sys.argv[sys.argv.index("--update") + 1:] or [rel for _, rel in entries]
        rels = [rel for _, rel in entries] + [w for w in want if w not in [r for _, r in entries]]
        lines = "".join(f'    pins.push("{sha(ROOT / rel)} {rel}");\n' for rel in rels)
        text = PINS.read_text(encoding="utf-8")
        start = text.index("export List<string> decoder_pins()")
        body_start = text.index("List<string> pins = new List<string>();\n", start) + len("List<string> pins = new List<string>();\n")
        body_end = text.index("    return pins;", body_start)
        PINS.write_text(text[:body_start] + lines + text[body_end:], encoding="utf-8")
        return 0
    if "--print" in sys.argv:
        for _, rel in entries:
            print(f"{sha(ROOT / rel)} {rel}")
        return 0
    errors = []
    for want, rel in entries:
        if not rel.startswith(ALLOWED) or ".." in rel.split("/"):
            errors.append(f"{rel}: an audited decoder lives only under {', '.join(ALLOWED)}")
            continue
        p = ROOT / rel
        if not p.is_file():
            errors.append(f"{rel}: pinned as a decoder but missing")
        elif sha(p) != want:
            errors.append(f"{rel}: its text no longer matches its decoder pin (SHA-256 {sha(p)}, pinned {want}); "
                          "review the change, then re-pin it in compiler/seachest_pin.cap (decoder_pins)")
    sites = unmark_sites()
    ceiling = int(CEILING.read_text(encoding="utf-8").split()[0])
    if len(sites) != ceiling:
        errors.append(f"{len(sites)} unmark() site(s) outside tests/, ceiling {ceiling} (tests/unmark_ceiling.txt): "
                      "a new site needs a reviewed raise of the ceiling, a removed one a lower ceiling; sites: "
                      + (", ".join(sites) or "none"))
    if errors:
        for e in errors:
            print("decoder pins: FAIL: " + e)
        return 1
    print(f"decoder pins: {len(entries)} audited decoder(s) match their pins; {len(sites)} unmark() site(s), ceiling {ceiling}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
