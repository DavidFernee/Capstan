#!/usr/bin/env python3
"""Seachest inventory: no cryptographic primitive is implemented outside lib/seachest/.

    inventory.py [ROOT]

Design: docs/architecture/SEACHEST-CRYPTO-MODULE.md §2.3. Every tracked Capstan, C and
assembly file outside lib/seachest/ is searched for the constants that implementing a
primitive needs (round constants, initial values, S-boxes, curve parameters, NTT
moduli). A file that holds one implements, or is about to implement, that primitive.

The files that did so before Seachest existed are listed in inventory-legacy.txt. That
list only shrinks: a new file or a new primitive in a listed file fails, and so does a
listed entry that no longer matches, which must then be removed from the list.

Comments are not searched, so prose and references that name a constant are allowed;
test vectors are hex strings, not these constants, and do not match.

compiler/seachest_embed.cap, the compiler's built-in copy of the Seachest files the hash
and password builtins need, is part of the boundary, not outside it: it is accepted only
while tools/seachest/embed.py confirms it is exactly what lib/seachest/ generates.
"""
import os, re, subprocess, sys

ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEGACY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inventory-legacy.txt")
BOUNDARY = "lib/seachest/"
EMBEDDED_COPY = "compiler/seachest_embed.cap"
EXTENSIONS = (".cap", ".c", ".h", ".s", ".S")

# primitive -> patterns (case-insensitive) over source with comments removed
SIGNATURES = {
    "SHA-2": [r"0x428a2f98", r"0x6a09e667", r"0xcbbb9d5d"],
    "SHA-1": [r"0x5a827999", r"0x6ed9eba1"],
    "MD5": [r"0xd76aa478"],
    "Keccak/SHA-3": [r"0x800000000000808a", r"0x0000000000008082\b"],
    "AES": [r"0x63\s*,\s*0x7c\s*,\s*0x77\s*,\s*0x7b", r"0x52\s*,\s*0x09\s*,\s*0x6a\s*,\s*0xd5"],
    "ChaCha/Salsa": [r"0x61707865", r"expand 32-byte k"],
    "P-256": [r"0x5ac635d8", r"0xffffffff00000001\b"],
    "P-384": [r"0xb3312fa7", r"0xaa87ca22"],
    "ML-KEM": [r"\b1729\s*,\s*2580\s*,\s*3289"],
    "ML-DSA": [r"\b8380417\b"],
}


def strip_comments(text, ext):
    text = re.sub(r"/\*.*?\*/", " ", text, flags=re.S)
    text = re.sub(r"//[^\n]*", " ", text)
    if ext in (".s", ".S"):
        text = re.sub(r"#[^\n]*", " ", text)
    return text


def tracked_files():
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True, check=True).stdout
    return sorted(p for p in out.decode().split("\0")
                  if p.endswith(EXTENSIONS) and not p.startswith(BOUNDARY) and p != EMBEDDED_COPY)


def scan():
    hits = set()
    for path in tracked_files():
        full = os.path.join(ROOT, path)
        if not os.path.isfile(full):
            continue
        with open(full, encoding="latin-1") as f:
            text = strip_comments(f.read(), os.path.splitext(path)[1])
        for prim, pats in SIGNATURES.items():
            if any(re.search(p, text, re.I) for p in pats):
                hits.add((path, prim))
    return hits


def legacy():
    entries = set()
    with open(LEGACY) as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                path, prim = line.split(None, 1)
                entries.add((path, prim.strip()))
    return entries


# One snippet per primitive that its signatures must recognise, so a broken pattern fails
# here instead of silently matching nothing.
SAMPLES = {
    "SHA-2": "k.push(0x428A2F98);", "SHA-1": "uint32_t k = 0x5a827999;", "MD5": "a = 0xd76aa478;",
    "Keccak/SHA-3": "0x800000000000808A,", "AES": "{0x63, 0x7c, 0x77, 0x7b, 0xf2}",
    "ChaCha/Salsa": "s[0] = 0x61707865;", "P-256": "b = 0x5ac635d8aa3a93e7;", "P-384": "0xB3312FA7E23EE7E4",
    "ML-KEM": "zetas = {1, 1729, 2580, 3289, 2642}", "ML-DSA": "const int Q = 8380417;",
}


def main():
    for prim, pats in SIGNATURES.items():
        if not any(re.search(p, SAMPLES[prim], re.I) for p in pats):
            print(f"FAIL seachest inventory: the {prim} signatures do not recognise their sample")
            return 1
    embed = subprocess.run([sys.executable, "-I", os.path.join(ROOT, "tools/seachest/embed.py"), "--check"],
                           capture_output=True, text=True)
    if embed.returncode != 0:
        print("FAIL seachest inventory: " + EMBEDDED_COPY + " is not an exact copy of lib/seachest/:\n" + embed.stdout[-500:])
        return 1
    hits, allowed = scan(), legacy()
    errors = []
    for path, prim in sorted(hits - allowed):
        errors.append(f"  {path}: implements {prim} outside Seachest; use lib/seachest/api.cap instead")
    for path, prim in sorted(allowed - hits):
        errors.append(f"  {path}: no longer implements {prim}; remove '{path} {prim}' from tests/seachest/inventory-legacy.txt")
    for path, prim in sorted(allowed):
        if prim not in SIGNATURES:
            errors.append(f"  inventory-legacy.txt: unknown primitive '{prim}' for {path}")
    if errors:
        print("FAIL seachest inventory:\n" + "\n".join(errors))
        return 1
    print(f"seachest inventory: no primitive outside lib/seachest/ beyond the {len(allowed)} legacy entries, which only shrink")
    return 0


if __name__ == "__main__":
    sys.exit(main())
