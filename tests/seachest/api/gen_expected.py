#!/usr/bin/env python3
"""Write tests/seachest/api/expected.txt after checking every line independently.

    gen_expected.py CAPSTANC CC [CFLAGS...]

Run by hand, never in CI (it needs the `cryptography` package). It builds api_test.cap
with lib/seachest/api.cap, runs it, and checks each output line:

- digests, HMAC, PBKDF2 and the one-step KDF against hashlib and hmac; HKDF against
  `cryptography`;
- the AES-256-GCM sealed text by decrypting it with `cryptography`;
- every ECDSA, ML-DSA-87 and hybrid signature by verifying it with `cryptography`
  (the hybrid's halves over the bound message, as lib/seachest/api.cap documents);
- every other line against the value it must have (refusals, error states, approved
  flags, tamper results).

Only if every line passes does it write expected.txt, which check.py compares with.
"""
import hashlib, hmac, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def counting(n, start):
    return bytes((start + i * 7) & 0xFF for i in range(n))


def run(capstanc, cc, flags):
    with tempfile.TemporaryDirectory() as d:
        c, exe = os.path.join(d, "a.c"), os.path.join(d, "a")
        subprocess.run([capstanc, "build", "--strict", "--seachest-tests", "-o", c, os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "api_test.cap")], check=True)
        subprocess.run([cc] + flags + [c, "-o", exe, "-lm"], check=True)
        return subprocess.run([exe], capture_output=True, text=True, check=True).stdout


def main():
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.asymmetric import ec, mldsa
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature

    out = run(sys.argv[1], sys.argv[2], sys.argv[3:])
    lines = out.splitlines()
    got = {}
    for ln in lines:
        k, _, v = ln.partition(" ")
        got[k] = v
    errors = []
    seen = set()

    def want(key, value):
        seen.add(key)
        if got.get(key) != value:
            errors.append(f"{key}: expected {value!r}, got {got.get(key)!r}")

    # The open handle is a C build here: not the validated module (no sealed image), so
    # its results are not approved; tests/seachest/integrity checks approval natively.
    want("open", "Seachest 0.3.0 operational=true approved=false random=true []")
    want("open-random", "16 false")
    want("open-digest", hashlib.sha3_256(b"abc").hexdigest() + " false")
    want("open-self-test", "true")
    want("open-hybrid-sign", "false false true false")
    want("open-hybrid-kem", "false false true")
    want("open-aead", "false false true")
    want("open-two-handles-differ", "true")
    want("open-after", "Seachest 0.3.0 operational=true approved=false random=true []")
    want("entropy-stuck", "Seachest 0.3.0 operational=false approved=false random=false [error state: entropy source failed its start-up health test: repetition count test failed] error error state: entropy source failed its start-up health test: repetition count test failed")
    names = ["SHA-256", "SHA-384/512", "SHA-3", "HMAC", "HKDF", "PBKDF2", "AES-256-GCM", "CTR_DRBG", "ECDSA", "ECDH", "ML-KEM", "ML-DSA",
             "AES-256-KW", "one-step KDF", "AES-256-CMAC", "RSA verification"]
    for i, n in enumerate(names):
        e = f"error state: {n} self-test failed"
        want(f"cast-fail-{i}", f"false [{e}] then error {e}")
    for which, what in (("sig", "signing key"), ("kem", "key-establishment key")):
        e = f"error state: {what} pairwise consistency test failed"
        want(f"pct-{which}", "error " + e)
        want(f"pct-{which}-after", f"Seachest 0.3.0 operational=false approved=false random=false [{e}]")
    want("fail-secrets-live", "1 then 0")
    want("owner-before", "32")
    want("owner-fail", "error error state: CTR_DRBG self-test failed")
    want("owner-key-on-own-handle", "error error state: CTR_DRBG self-test failed")
    want("owner-key-on-other-handle", "error the key belongs to another module handle")
    want("bound-same-handle", "29")
    want("bound-other-test-handle", "error the key belongs to another module handle")
    want("bound-real-handle", "error the key belongs to another module handle")
    want("zeroised", "Seachest 0.3.0 operational=false approved=false random=false [zeroised] error zeroised")
    want("kat-handle-short-entropy", "Seachest 0.3.0 operational=false approved=false random=false [error state: known-answer handle: entropy must be 32..4096 bytes and nonce 16..4096 bytes]")
    want("kat", "Seachest 0.3.0 operational=true approved=false random=true [test handle: not approved]")
    want("final", "Seachest 0.3.0 operational=true approved=false random=true [test handle: not approved]")

    msg = counting(200, 3)
    for key, h in (("digest-sha256", hashlib.sha256), ("digest-sha384", hashlib.sha384), ("digest-sha512", hashlib.sha512),
                   ("digest-sha3-256", hashlib.sha3_256), ("digest-sha3-512", hashlib.sha3_512)):
        want(key, h(msg).hexdigest() + " false")
    want("digest-unknown", "error unknown digest algorithm")
    want("digest-not-bytes", "error input is not a list of bytes")
    want("random-0", "error length must be 1..65536 bytes")
    want("random-70000", "error length must be 1..65536 bytes")
    want("random-32", "32")

    want("mac-import", "false")
    want("mac-sha512", hmac.new(counting(32, 9), b"Seachest MAC message", "sha512").hexdigest())
    want("mac-truncated-20", hmac.new(counting(32, 9), b"Seachest MAC message", "sha512").hexdigest()[:40])
    for k, v in (("mac-verify", "true false"), ("mac-verify-truncated-refused", "error tag is not the key's tag length"),
                 ("mac-verify-flipped", "false false"), ("mac-verify-other-msg", "false false"),
                 ("mac-truncated-verify", "true false"), ("mac-truncated-16-refused", "error tag is not the key's tag length"),
                 ("mac-truncated-15", "error tag length must be 16 bytes up to the hash's output length"),
                 ("mac-after-zeroise", "error key has been zeroised"), ("mac-short-key", "error HMAC key must be 14..1024 bytes"),
                 ("mac-generate", "32")):
        want(k, v)

    want("hkdf-sha256", HKDF(hashes.SHA256(), 42, counting(13, 0), counting(10, 240)).derive(counting(22, 11)).hex() + " false")
    want("hkdf-sha512", HKDF(hashes.SHA512(), 100, None, b"info").derive(counting(64, 1)).hex() + " false")
    want("hkdf-short", "error HKDF output length out of range")
    want("hkdf-empty-ikm", "error HKDF input out of range")

    def onestep(z, fixed, n):
        """SP 800-56C Rev. 2 §4.1 Option 1 with SHA-384, written out over hashlib."""
        out, c = b"", 1
        while len(out) < n:
            out += hashlib.sha384(c.to_bytes(4, "big") + z + fixed).digest()
            c += 1
        return out[:n]
    want("kdf-onestep", onestep(counting(48, 7), counting(20, 200), 100).hex() + " false")
    want("kdf-onestep-no-info", onestep(counting(32, 3), b"", 16).hex() + " false")
    want("kdf-short", "error KDF output length out of range")
    want("kdf-long", "error KDF output length out of range")
    want("kdf-empty-secret", "error KDF input out of range")
    want("kdf-long-info", "error KDF input out of range")
    pw = b"correct horse battery staple"
    want("pbkdf2-sha256", hashlib.pbkdf2_hmac("sha256", pw, counting(16, 5), 1000, 32).hex() + " false")
    want("pbkdf2-sha512", hashlib.pbkdf2_hmac("sha512", pw, counting(16, 5), 2000, 64).hex() + " false")
    want("pbkdf2-few-iterations", "error PBKDF2 needs at least 1000 iterations")
    want("pbkdf2-short-salt", "error PBKDF2 parameters out of range")
    want("pbkdf2-sha384", "error PBKDF2 hash must be SHA-256 or SHA-512")

    pt = b"Attack at dawn, said the Seachest test, in plain text."
    seen.add("aead-sealed")
    sealed = bytes.fromhex(got.get("aead-sealed", ""))
    try:
        if AESGCM(counting(32, 77)).decrypt(sealed[:12], sealed[12:], b"Seachest header") != pt:
            errors.append("aead-sealed: decrypts to the wrong plaintext")
    except Exception as e:
        errors.append(f"aead-sealed: cryptography cannot open it: {e!r}")
    want("aead-import", "false")
    want("aead-open", pt.hex() + " false")
    for k in ("aead-open-flipped-iv", "aead-open-flipped-ct", "aead-open-flipped-tag", "aead-open-other-aad"):
        want(k, "error authentication failed")
    want("aead-open-short", "error sealed text shorter than IV and tag")
    want("aead-fresh-iv", "true")
    want("aead-after-zeroise", "error key has been zeroised")
    want("aead-short-key", "error AES-256 key must be 32 bytes")
    want("aead-generated-roundtrip", pt.hex() + " false")

    # Key wrapping: the wrapped AES-256-GCM key unwraps with `cryptography` to the header
    # ("SC", format 1, type 1, four zero bytes) and the key.
    from cryptography.hazmat.primitives.keywrap import aes_key_unwrap
    seen.add("wrap-aead")
    wrapped, _, flag = got.get("wrap-aead", "").partition(" ")
    try:
        if aes_key_unwrap(counting(32, 11), bytes.fromhex(wrapped)) != b"SC\x01\x01\x00\x00\x00\x00" + counting(32, 77) or flag != "false":
            errors.append("wrap-aead: unwraps to the wrong payload")
    except Exception as e:
        errors.append(f"wrap-aead: cryptography cannot unwrap it: {e!r}")
    stored = b"stored message".hex()
    auth = "error authentication failed"
    want("wrap-key-import", "false")
    want("wrap-aead-deterministic", "true")
    want("wrap-aead-unwrap", f"false {stored} false")
    want("wrap-aead-flipped-first", auth)
    want("wrap-aead-flipped-last", auth)
    want("wrap-aead-short", "error wrapped key must be 48 bytes")
    want("wrap-aead-long", "error wrapped key must be 48 bytes")
    want("wrap-aead-as-wrap-key", "error wrapped key is not a key-wrapping key")
    want("wrap-aead-other-kek", auth)
    want("wrap-aead-other-handle", "error the key belongs to another module handle")
    want("wrap-hierarchy-generate", "false 48")
    want("wrap-hierarchy-unwrap", f"false false {stored} false")
    want("wrap-hierarchy-as-aead", "error wrapped key is not an AES-256-GCM key")
    want("wrap-aead-zeroised-key", "error key has been zeroised")
    want("wrap-open-only-seal", "error this key opens only: it came from seachest_kem_decapsulate_aead, and only its sender seals under it")
    want("wrap-open-only-open", b"for the receiver".hex() + " false")
    want("wrap-zeroised-kek", "error key has been zeroised")
    want("wrap-key-short", "error key-wrapping key must be 32 bytes")
    want("wrap-key-long", "error key-wrapping key must be 32 bytes")

    smsg, ctx = b"Seachest signs this message.", b"Seachest context"
    label = b"Seachest hybrid signature v2: ECDSA P-384 + ML-DSA-87"

    def ec_verify(curve, h, pk, sig, data):
        n = len(pk) // 2
        pub = ec.EllipticCurvePublicNumbers(int.from_bytes(pk[:n], "big"), int.from_bytes(pk[n:], "big"), curve).public_key()
        pub.verify(encode_dss_signature(int.from_bytes(sig[:n], "big"), int.from_bytes(sig[n:], "big")), data, ec.ECDSA(h))

    for name in ("p256", "p384", "mldsa87", "hybrid"):
        kg = got.get(f"sig-{name}-keygen", "")
        if not kg.startswith("false pk "):
            errors.append(f"sig-{name}-keygen: {kg[:80]!r}")
            continue
        pk = bytes.fromhex(kg[len("false pk "):])
        seen.update({f"sig-{name}-keygen", f"sig-{name}-signature"})
        sig = bytes.fromhex(got.get(f"sig-{name}-signature", ""))
        try:
            if name == "p256":
                ec_verify(ec.SECP256R1(), hashes.SHA256(), pk, sig, smsg)
            elif name == "p384":
                ec_verify(ec.SECP384R1(), hashes.SHA384(), pk, sig, smsg)
            elif name == "mldsa87":
                mldsa.MLDSA87PublicKey.from_public_bytes(pk).verify(sig, smsg, ctx)
            else:
                bound = label + hashlib.sha384(pk).digest() + bytes([len(ctx)]) + ctx + smsg
                ec_verify(ec.SECP384R1(), hashes.SHA384(), pk[:96], sig[:96], bound)
                mldsa.MLDSA87PublicKey.from_public_bytes(pk[96:]).verify(sig[96:], bound, ctx)
        except Exception as e:
            errors.append(f"sig-{name}: cryptography rejects the signature: {e!r}")
        want(f"sig-{name}-verify", "true false")
        for k in ("other-msg", "flipped-first", "flipped-last", "truncated", "other-key"):
            want(f"sig-{name}-{k}", "false false")
        want(f"sig-{name}-after-zeroise", "error key has been zeroised")
        if name in ("mldsa87", "hybrid"):
            want(f"sig-{name}-other-context", "false false")
    for k in ("hybrid-ecdsa-half-zeroed", "hybrid-mldsa-half-flipped", "hybrid-mldsa-half-alone"):
        want(k, "false false")
    want("sig-ecdsa-with-context", "error ECDSA takes no context")
    want("sig-unknown-kind", "error unknown signature kind")

    for name, size in (("p256", 64), ("p384", 96), ("mlkem1024", 1568), ("hybrid", 1664)):
        want(f"kem-{name}-keygen", f"false pk-bytes {size}")
        want(f"kem-{name}-encapsulate", f"false ct-bytes {size} key-bytes 32")
        want(f"kem-{name}-agree", "true")
        want(f"kem-{name}-other-info-differs", "true")
        want(f"kem-{name}-length-64", "64 differs true")
        if name in ("p256", "p384"):
            want(f"kem-{name}-tampered", "error invalid ephemeral public key: invalid public key")
        else:
            want(f"kem-{name}-tampered", "key-differs true")
        want(f"kem-{name}-short-ct", "error ciphertext has the wrong length for its kind")
        want(f"kem-{name}-length-15", "error derived key length must be 16..1024 bytes")
        want(f"kem-{name}-short-pk", "error public key has the wrong length for its kind")

    for k in got:
        if k not in seen:
            errors.append(f"{k}: line not checked by gen_expected.py")
    if len(lines) != len(got):
        errors.append("duplicate keys in the output")
    if errors:
        print("FAIL:\n  " + "\n  ".join(errors))
        return 1
    with open(os.path.join(HERE, "expected.txt"), "w") as f:
        f.write(out)
    print(f"wrote expected.txt: {len(lines)} lines, each checked independently")
    return 0


if __name__ == "__main__":
    sys.exit(main())
