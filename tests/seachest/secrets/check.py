#!/usr/bin/env python3
"""Seachest's secret handles (SeachestSecret): known answers, refusals and reject tests.

secrets.cap derives keys through the handle services (seachest_hkdf_secrets,
seachest_hmac_secret, seachest_aead_key_from_secret, seachest_aead_key_derive) from secrets
imported with seachest_secret_import_for_test, and seals a known plaintext under each derived
AES-256 key. No derived key leaves the module, so this script computes each key itself (RFC
5869 HKDF and RFC 2104 HMAC over Python's hmac and hashlib) and opens the sealed text with
pyca/cryptography's AES-GCM: the tag verifies only under the right key, so the handle's
behaviour matches the known answer. Every refusal (usage, length, lifetime, module, registry
bound) must print exactly the reason given here.

Programs that must not compile against the API, without --seachest-tests: importing a
secret from a production program (CWE-489: no program can turn a hard-coded key into a
secret), comparing, ordering or printing secrets, reading or forging one; and a program file
named like a file on Seachest's transitional list (api.cap, kdf.cap) that drops a label.

Usage: check.py <capstanc> <cc> [cflags...]
"""
import hashlib
import hmac
import os
import platform
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PLAINTEXT = b"Aldis known answer"


def pattern(n, mul, add):
    return bytes((i * mul + add) & 255 for i in range(n))


def hkdf(h, salt, ikm, info, length):
    size = h().digest_size
    prk = hmac.new(salt or bytes(size), ikm, h).digest()
    okm, t, i = b"", b"", 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([i]), h).digest()
        okm += t
        i += 1
    return okm[:length]


def hmac384(key, msg):
    return hmac.new(key, msg, hashlib.sha384).digest()


def message_key(mk):
    return hkdf(hashlib.sha384, b"", mk, b"Aldis-v1-P5-AEAD", 32)


def known_keys():
    """The AES-256 key each sealing line of secrets.cap must have used, by its name."""
    s1, s2, root = pattern(48, 7, 1), pattern(32, 11, 2), pattern(48, 13, 3)
    okm = hkdf(hashlib.sha384, root, s1 + s2, b"Aldis-v1-P5-RK", 128)
    rk, ck, hk = okm[0:48], okm[48:96], okm[96:128]
    mk1 = hmac384(ck, b"\x01Aldis-v1-P5-MK")
    ck2 = hmac384(ck, b"\x02Aldis-v1-P5-CK")
    mk2 = hmac384(ck2, b"\x01Aldis-v1-P5-MK")
    h256 = hkdf(hashlib.sha256, b"", rk, b"Aldis-v1-P5-HKA", 32)
    m32 = hmac.new(pattern(32, 17, 4), b"step", hashlib.sha256).digest()
    return {
        "header": hk,
        "message-1": message_key(mk1),
        "message-2": message_key(mk2),
        "header-sha256": h256,
        "message-sha256": message_key(m32),
        "message-1-copy": message_key(mk1),
        "header-other-module": h256,
    }


REFUSED = {
    "hmac-header-key": "an HMAC chain step is keyed by a Chain secret, not Header",
    "hmac-root-key": "an HMAC chain step is keyed by a Chain secret, not Root",
    "hmac-to-header": "an HMAC chain step gives a Chain or Message secret, not Header",
    "hmac-to-root": "an HMAC chain step gives a Chain or Message secret, not Root",
    "aead-from-chain": "an AES-256 key comes from a Header secret, not Chain",
    "aead-from-shared": "an AES-256 key comes from a Header secret, not Shared",
    "derive-from-chain": "a message's AES-256 key is derived from a Message secret, not Chain",
    "derive-from-header": "a message's AES-256 key is derived from a Message secret, not Header",
    "hkdf-chain-input": "HKDF input keying material must be a Shared or Root secret, not Chain",
    "hkdf-header-input": "HKDF input keying material must be a Shared or Root secret, not Header",
    "hkdf-shared-salt": "an HKDF salt secret must be a Root secret, not Shared",
    "hkdf-to-shared": "a Shared secret comes only from key establishment, not from HKDF",
    "import-header-48": "a Header secret is an AES-256 key: exactly 32 bytes",
    "import-root-40": "a Root secret is 32 or 48 bytes",
    "import-chain-64": "a Chain secret is 32 or 48 bytes",
    "import-shared-16": "a Shared secret is 32 or 48 bytes",
    "hkdf-part-16": "a Chain secret is 32 or 48 bytes",
    "hkdf-header-48": "a Header secret is an AES-256 key: exactly 32 bytes",
    "hmac-truncated": "HMAC output length must be the hash length: nothing is truncated or padded",
    "hmac-padded": "HMAC output length must be the hash length: nothing is truncated or padded",
    "hmac-sha512": "an HMAC chain step uses SHA-256 or SHA-384, whose outputs are 32 and 48 bytes",
    "hkdf-nine-parts": "HKDF gives 1..8 output secrets",
    "hkdf-no-input": "HKDF takes 1..8 input secrets",
    "header-after-zeroise": "key has been zeroised",
    "copy-after-zeroise": "key has been zeroised",
    "other-module": "the key belongs to another module handle",
    "registry-full-again": "too many live secrets on this module handle: zeroise those no longer needed",
    "after-module-zeroise": "zeroised",
    "copy-after-module-zeroise": "zeroised",
    "other-after-module-zeroise": "the key belongs to another module handle",
    "import-after-module-zeroise": "zeroised",
    "hmac-shared-key": "an HMAC chain step is keyed by a Chain secret, not Shared",
    "kem-16": "a Shared secret is 32 or 48 bytes",
}
ACCEPTED = ["registry-after-one-zeroised", "registry-after-all-zeroised"]
# 13 secrets are live when the registry test starts; the bound is 65,536 per handle.
FIXED = ["registry full after 65523 more: too many live secrets on this module handle: zeroise those no longer needed",
         "kem agree " + b"both sides".hex(), "done"]

PROLOGUE = ("SeachestModule m = seachest_open(); match (seachest_kem_key_generate(m, SEACHEST_MLKEM_1024)) { case Ok(k, _a) { "
            "match (seachest_kem_encapsulate_secret(m, SEACHEST_MLKEM_1024, seachest_kem_public_key(k), new List<int>(), 32)) { case Ok(ct, a, _b) { "
            "match (seachest_kem_decapsulate_secret(m, k, ct, new List<int>(), 32)) { case Ok(b, _c) { BODY } case Error(w) { println(w); } } } "
            "case Error(w) { println(w); } } } case Error(w) { println(w); } }")


def two(body):
    return "void main() { " + PROLOGUE.replace("BODY", body) + " }"


MUST_FAIL = {
    "import-in-production": ("void main() { SeachestModule m = seachest_open(); match (seachest_secret_import_for_test(m, SeachestUsage.Root, new List<int>())) "
                             "{ case Ok(s, _a) { seachest_secret_zeroise(s); } case Error(w) { println(w); } } }",
                             "error[CWE-489]: seachest_secret_import_for_test() is for Seachest's own tests"),
    "compare-equal": (two("if (a == b) { println(\"same\"); }"), "error: cannot compare SeachestSecret with SeachestSecret"),
    "compare-unequal": (two("if (a != b) { println(\"differ\"); }"), "error: cannot compare SeachestSecret with SeachestSecret"),
    "order": (two("if (a < b) { println(\"less\"); }"), "error: '<' needs int operands"),
    "print": (two("println(to_text(a)); seachest_secret_zeroise(b);"), "error: SeachestSecret cannot be interpolated into text"),
    "interpolate": (two("println($\"{a}\"); seachest_secret_zeroise(b);"), "error: SeachestSecret cannot be interpolated into text"),
    "read-bytes": (two("List<int> x = a.cell.bytes; println(to_text(x.len())); seachest_secret_zeroise(b);"), "error[CAP-PRIVATE]: private field 'cell'"),
    "read-usage": (two("if (a.usage == SeachestUsage.Root) { println(\"root\"); } seachest_secret_zeroise(b);"), "error[CAP-PRIVATE]: private field 'usage'"),
    "forge": ("void main() { SeachestModule m = seachest_open(); SeachestSecret s = new SeachestSecret{usage: SeachestUsage.Root, cell: none, approved: true, owner: m}; seachest_secret_zeroise(s); }",
              "error[CAP-PRIVATE]: opaque struct SeachestSecret may be constructed only within its defining module"),
}


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "secrets.cap")
    keys = known_keys()
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "s.c"), os.path.join(d, "s")
        r = subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, api, prog], capture_output=True, text=True)
        if r.returncode != 0:
            print("FAIL build:\n" + (r.stdout + r.stderr)[-2000:])
            return 1
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        for name, (src, want) in MUST_FAIL.items():
            bad = os.path.join(d, name + ".cap")
            with open(bad, "w") as f:
                f.write(src + "\n")
            p = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, name + ".c"), api, bad], capture_output=True, text=True)
            if p.returncode == 0 or want not in p.stdout + p.stderr:
                print("FAIL %s: must be rejected with %r:\n%s" % (name, want, (p.stdout + p.stderr)[-800:]))
                return 1
        # The transitional list names Seachest's files, but only a file that is Seachest's by
        # pinned identity may drop a label: a program file of the same name may not.
        for base in ("api.cap", "kdf.cap"):
            sub = os.path.join(d, "named-" + base[:-4])
            os.mkdir(sub)
            with open(os.path.join(sub, base), "w") as f:
                f.write("int drop(Tainted int x) {\n    int y = x;\n    return y;\n}\n\nint main() {\n    return drop(1);\n}\n")
            p = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(sub, "x.c"), os.path.join(sub, base)], capture_output=True, text=True)
            if p.returncode == 0 or "expected int, found Tainted int" not in p.stdout + p.stderr:
                print("FAIL a program file named %s dropped a label: only Seachest's own files are on the transitional list:\n%s" % (base, (p.stdout + p.stderr)[-800:]))
                return 1
        runs = [("C build", exe)]
        if platform.machine() == "x86_64":
            nexe = os.path.join(d, "n")
            r = subprocess.run([capstanc, "native", "--seachest-tests", "-o", nexe, "--rt", os.path.join(ROOT, "lib/native/rt.cap"), api, prog],
                               capture_output=True, text=True)
            if r.returncode != 0:
                print("FAIL native build:\n" + (r.stdout + r.stderr)[-1500:])
                return 1
            os.chmod(nexe, 0o700)
            runs.append(("native build", nexe))
        outputs = []
        for what, path in runs:
            p = subprocess.run([path], capture_output=True, text=True, timeout=600)
            if p.returncode != 0:
                print("FAIL %s: secrets.cap exited %d: %s" % (what, p.returncode, p.stderr[-500:]))
                return 1
            outputs.append((what, p.stdout.splitlines()))
    for what, lines in outputs:
        bad = verify(what, lines, keys)
        if bad:
            print(bad)
            return 1
    sealed = len(keys)
    print("seachest secrets (%s): %d keys derived into handles match their known answers (HKDF-SHA-256/384 root steps, "
          "HMAC-SHA-256/384 chain steps, header and message keys, a copy); %d refusals of usage, length, lifetime, "
          "module and the registry bound; ML-KEM-1024 into Shared secrets agrees; %d programs that import a secret in "
          "production, compare, order, print, read or forge one are rejected; a program file named like a Seachest file "
          "may not drop a label" % (" and ".join(w for w, _ in outputs), sealed, len(REFUSED), len(MUST_FAIL)))
    return 0


def verify(what, lines, keys):
    """None if the program's output is as expected, otherwise the failure."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    seen = set()
    for line in lines:
        name, _, rest = line.partition(" ")
        if name in keys:
            word, _, tail = rest.partition(" ")
            if word != "sealed":
                return "FAIL " + what + ": %s: expected a sealed text, got %r" % (name, line)
            blob, approved = tail.split(" ")
            raw = bytes.fromhex(blob)
            try:
                pt = AESGCM(keys[name]).decrypt(raw[:12], raw[12:], name.encode())
            except Exception:
                return "FAIL " + what + ": %s: the sealed text does not open under the known-answer key" % name
            if pt != PLAINTEXT or approved != "false":
                return "FAIL " + what + ": %s: plaintext %r, approved %s (a known-answer handle is never approved)" % (name, pt, approved)
        elif name in REFUSED:
            if rest != "refused " + REFUSED[name]:
                return "FAIL " + what + ": %s: expected refused %r, got %r" % (name, REFUSED[name], rest)
        elif name in ACCEPTED:
            if rest != "accepted":
                return "FAIL " + what + ": %s: expected accepted, got %r" % (name, rest)
        elif line not in FIXED:
            return "FAIL " + what + ": unexpected line %r" % line
        seen.add(name if (name in keys or name in REFUSED or name in ACCEPTED) else line)
    missing = [n for n in list(keys) + list(REFUSED) + ACCEPTED + FIXED if n not in seen]
    if missing:
        return "FAIL " + what + ": missing lines: " + ", ".join(missing)
    return None


if __name__ == "__main__":
    sys.exit(main())
