#!/usr/bin/env python3
"""Seachest never uses or offers the ECB mode of operation.

    check.py [CAPSTANC CC CFLAGS...]   (the arguments are accepted and ignored)

David's rule (8 December 2026): no ECB anywhere in Seachest, including its test oracles. ECB
encrypts equal blocks to equal ciphertext, and an oracle written with it is one copy away from
production code. Where a test needs the block cipher, it uses the mode the standard is written
in: CBC-MAC for CTR_DRBG's BCC, CBC for its derivation function's output chain, CTR for its
Update and Generate.

This fails if:
- any Python file in lib/seachest/, tests/seachest/ or tools/seachest/ uses ECB mode
  (pyca/cryptography's modes.ECB, PyCryptodome's MODE_ECB, or an OpenSSL ECB cipher name);
- the CAVP registration names an ECB algorithm;
- any function in lib/seachest/ has "ecb" in its name;
- any lib/seachest/ file other than those implementing an approved mode calls the raw AES
  block functions (sc_aes256_init, _encrypt, _encrypt_blocks, _decrypt_blocks). Only GCM,
  key wrap, CMAC and CTR_DRBG reach the block cipher, so no service, api.cap included, can
  encrypt the caller's blocks one by one. Programs outside Seachest cannot call these functions
  at all: the compiler refuses calls to Seachest's internals (CWE-284) and any lib/seachest/
  file whose text is not the pinned one.

NIST's ACVP-AES-ECB sample vectors stay in tests/seachest/l3-aes-gcm and kw as known
answers for the AES block cipher itself (FIPS 197): the Capstan code there encrypts single
blocks with the cipher that GCM, CMAC, KW and CTR_DRBG are built on, and the module offers
no ECB service and registers none.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SELF = os.path.abspath(__file__)
# Built from pieces so that this file does not match itself.
E = "E" + "CB"
MODE = re.compile(r"\bmodes\s*\.\s*" + E + r"\b|\bMODE_" + E + r"\b|\b" + E + r"Mode\b|\baes[-_]\d+[-_]" + E.lower() + r"\b", re.IGNORECASE)
# The files that implement an approved mode on the AES block cipher, and aes.cap itself.
BLOCK_CIPHER_USERS = {"aes.cap", "gcm.cap", "kw.cap", "cmac.cap", "drbg.cap"}
BLOCK_CALL = re.compile(r"\bsc_aes256_(?:init|encrypt|encrypt_blocks|decrypt_blocks)\s*\(")
FUNCTION = re.compile(r"^\s*(?:private\s+)?[A-Za-z_][A-Za-z0-9_<>?, ]*\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(", re.MULTILINE)


def main():
    problems = []
    scanned = 0
    for top in ("lib/seachest", "tests/seachest", "tools/seachest"):
        for d, _dirs, files in os.walk(os.path.join(ROOT, top)):
            for f in files:
                path = os.path.join(d, f)
                if not f.endswith(".py") or os.path.abspath(path) == SELF:
                    continue
                scanned += 1
                with open(path, encoding="utf-8") as fh:
                    for i, line in enumerate(fh, 1):
                        if MODE.search(line):
                            problems.append("%s:%d uses ECB mode: %s" % (os.path.relpath(path, ROOT), i, line.strip()))
    with open(os.path.join(ROOT, "tools", "seachest", "acvp", "registration.json")) as fh:
        for a in json.load(fh)["algorithms"]:
            name = a.get("algorithm", "") + " " + a.get("mode", "")
            if "ecb" in name.lower():
                problems.append("the CAVP registration names an ECB algorithm: %s" % name.strip())
    functions = 0
    for f in sorted(os.listdir(os.path.join(ROOT, "lib", "seachest"))):
        if f.endswith(".cap"):
            with open(os.path.join(ROOT, "lib", "seachest", f), encoding="utf-8") as fh:
                text = fh.read()
                if f not in BLOCK_CIPHER_USERS:
                    for i, line in enumerate(text.splitlines(), 1):
                        if BLOCK_CALL.search(line):
                            problems.append("lib/seachest/%s:%d calls the raw AES block cipher, which only GCM, KW, CMAC and CTR_DRBG may: %s"
                                            % (f, i, line.strip()))
                for name in FUNCTION.findall(text):
                    functions += 1
                    if "ecb" in name.lower():
                        problems.append("lib/seachest/%s defines %s" % (f, name))
    if problems:
        print("FAIL Seachest uses or offers ECB:\n  " + "\n  ".join(problems))
        return 1
    print("seachest no-ecb: no ECB mode in %d Python files, the CAVP registration or %d lib/seachest functions; "
          "only GCM, KW, CMAC and CTR_DRBG call the AES block cipher" % (scanned, functions))
    return 0


if __name__ == "__main__":
    sys.exit(main())
