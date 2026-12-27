#!/usr/bin/env python3
"""Audited decoders (IMPLICIT-FLOW-V0.1 R1 and R7).

An audited decoder is a file whose text's SHA-256 is pinned in compiler/seachest_pin.cap
(decoder_pins). Only such a file, and the compiler's own pinned modules, may read untrusted text
byte by byte. This script checks, fail closed, that every pin names a file under lib/std/, lib/net/,
lib/shackle/, lib/shroud/, compiler/ or tools/, and that the file's text has exactly the pinned
SHA-256: a decoder edited without a reviewed re-pin is reported here, and the compiler stops
treating it as one.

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
ALLOWED = ("lib/std/", "lib/net/", "lib/shackle/", "lib/shroud/", "compiler/", "tools/")
PIN_RE = re.compile(r'pins\.push\("([0-9a-f]{64}) ([^"]+)"\);')


def pins():
    text = PINS.read_text(encoding="utf-8")
    start = text.index("export List<string> decoder_pins()")
    body = text[start:text.index("\n}\n", start)]
    return PIN_RE.findall(body)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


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
    if errors:
        for e in errors:
            print("decoder pins: FAIL: " + e)
        return 1
    print(f"decoder pins: {len(entries)} audited decoder(s) match their pins")
    return 0


if __name__ == "__main__":
    sys.exit(main())
