#!/usr/bin/env python3
"""Shackle SH3: relying-party verification, one negative test per step.

    python3 tests/shackle/check_verify.py <capstanc> <cc> [cflags...]

Builds WebAuthn registration and assertion responses (PublicKeyCredential JSON,
clientDataJSON, attestation objects with none, packed and fido-u2f statements,
authenticator data) and runs tests/shackle/verify_dump.cap on them:

1. A valid registration with "none" attestation is accepted, with the right
   credential ID, algorithm, sign count and flags (ES256 and ES384).
2. Each verification step is failed on its own by a response that is otherwise
   valid, and must be rejected with that step's code.
3. Signatures: assertions and packed self-attestations signed with real P-256 and P-384
   keys are accepted, by a small ECDSA reference in this file that shares no code with
   Seachest. A signature by another key, over other bytes, with r and s swapped, or under
   a key that is not on the curve is rejected. An unsigned sign-count regression ends at
   "signature"; a signed one is reported as a possible clone.
4. The W3C's own WebAuthn Level 3 test vectors (w3c_vectors.json): every sign-in of a
   P-256 or P-384 credential is accepted, except those from inside another site's frame,
   which Shackle refuses, and every algorithm it does not allow is refused.
5. 3,000 seeded mutations of responses must each be accepted or rejected cleanly (also
   under UBSan in trap mode). A mutant of a wrongly signed response is never accepted. A
   mutant of a rightly signed one is accepted only with exactly the original's result.
6. A Seachest module in its error state (zeroised) gives no digest: a valid
   registration and an assertion each reject at the "crypto" step.
"""
import base64, functools, hashlib, json, os, random, subprocess, sys, tempfile, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = ["lib/seachest/api.cap"] + sorted(os.path.join("lib/shackle", f) for f in os.listdir(os.path.join(ROOT, "lib/shackle")) if f.endswith(".cap"))
spec = importlib.util.spec_from_file_location("check_cbor", os.path.join(ROOT, "tests/shackle/check_cbor.py"))
cbor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cbor)
enc = cbor.enc

# ECDSA, for the test only: affine arithmetic straight from FIPS 186-5 and SP 800-186.
P256 = dict(p=2**256 - 2**224 + 2**192 + 2**96 - 1, n=0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551,
            g=(0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296, 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5), size=32, h=hashlib.sha256)
P384 = dict(p=2**384 - 2**128 - 2**96 + 2**32 - 1, n=0xffffffffffffffffffffffffffffffffffffffffffffffffc7634d81f4372ddf581a0db248b0a77aecec196accc52973,
            g=(0xaa87ca22be8b05378eb1c71ef320ad746e1d3b628ba79b9859f741e082542a385502f25dbf55296c3a545e3872760ab7, 0x3617de4a96262c6f5d9e98bf9292dc29f8f41dbd289a147ce9da3113b5f0b8c00a60b1ce1d7e819d7a431d7c90ea0e5f), size=48, h=hashlib.sha384)
CURVE = {-7: P256, -35: P384}
SECRET = 0x1D0C0B0A09080706050403020100F0E0D0C0B0A0908070605040302010203040
OTHER_SECRET = SECRET + 1


def ec_add(c, a, b):
    if a is None or b is None:
        return b if a is None else a
    p = c["p"]
    if a[0] == b[0]:
        if (a[1] + b[1]) % p == 0:
            return None
        m = (3 * a[0] * a[0] - 3) * pow(2 * a[1], -1, p) % p
    else:
        m = (b[1] - a[1]) * pow(b[0] - a[0], -1, p) % p
    x = (m * m - a[0] - b[0]) % p
    return x, (m * (a[0] - x) - a[1]) % p


@functools.lru_cache(maxsize=None)
def ec_base(alg, k):
    """k times the curve's base point."""
    c, out, q = CURVE[alg], None, CURVE[alg]["g"]
    while k:
        if k & 1:
            out = ec_add(c, out, q)
        q, k = ec_add(c, q, q), k >> 1
    return out


def sign(message, alg=-7, secret=SECRET):
    """(r, s). The nonce is fixed by the inputs: good enough for a test key, never for a real one."""
    c = CURVE[alg]
    e = int.from_bytes(c["h"](message).digest(), "big")
    k = int.from_bytes(hashlib.sha512(b"%d %d " % (alg, secret) + message).digest(), "big") % (c["n"] - 1) + 1
    r = ec_base(alg, k)[0] % c["n"]
    return r, pow(k, -1, c["n"]) * (e + r * secret) % c["n"]


RP = "example.com"
ORIGIN = "https://example.com"


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def cose_key(alg=-7, secret=SECRET, point=None):
    size = CURVE[alg]["size"]
    x, y = (v.to_bytes(size, "big") for v in (point or ec_base(alg, secret)))
    return enc(("map", [(("int", 1), ("int", 2)), (("int", 3), ("int", alg)), (("int", -1), ("int", 1 if alg == -7 else 2)),
                        (("int", -2), ("bytes", x)), (("int", -3), ("bytes", y))]))


def authdata(flags, count=7, cred=b"\x11" * 16, key=None, rp=RP, ext=None):
    out = hashlib.sha256(rp.encode()).digest() + bytes([flags]) + count.to_bytes(4, "big")
    if flags & 0x40:
        out += bytes(16) + len(cred).to_bytes(2, "big") + cred + (cose_key() if key is None else key)
    if flags & 0x80:
        out += enc(("map", [(("text", b"credProtect"), ("int", 2))])) if ext is None else ext
    return out


def client_data(typ, challenge, origin=ORIGIN, **extra):
    m = {"type": typ, "challenge": b64(challenge), "origin": origin, "crossOrigin": False}
    m.update(extra)
    return json.dumps(m, separators=(",", ":")).encode()


def der(r=5, s=7):
    def i(v):
        b = v.to_bytes(v.bit_length() // 8 + 1, "big")        # a zero byte first if the top bit is set
        return bytes([2, len(b)]) + b
    body = i(r) + i(s)
    return bytes([0x30, len(body)]) + body


def att_object(fmt, stmt, ad):
    return enc(("map", [(("text", b"fmt"), ("text", fmt)), (("text", b"attStmt"), stmt), (("text", b"authData"), ("bytes", ad))]))


NONE_STMT = ("map", [])


def registration(challenge, ad=None, fmt=b"none", stmt=NONE_STMT, cdj=None, raw=b"\x11" * 16, id_=None, typ="public-key", ext=None, envelope=None):
    ad = authdata(0x45) if ad is None else ad
    cdj = client_data("webauthn.create", challenge) if cdj is None else cdj
    o = {"id": b64(raw) if id_ is None else id_, "rawId": b64(raw), "type": typ,
         "response": {"clientDataJSON": b64(cdj), "attestationObject": b64(att_object(fmt, stmt, ad)), "transports": ["usb"]},
         "authenticatorAttachment": "cross-platform", "clientExtensionResults": {} if ext is None else ext}
    if envelope:
        envelope(o)
    return json.dumps(o).encode()


def packed(challenge, alg=-7, secret=SECRET, signed=None, ad=None):
    """A registration with packed self-attestation, signed (over other bytes if signed is given)."""
    ad = authdata(0x45, key=cose_key(alg)) if ad is None else ad
    cdj = client_data("webauthn.create", challenge)
    sig = der(*sign(ad + hashlib.sha256(cdj).digest() if signed is None else signed, alg, secret))
    return registration(challenge, ad=ad, cdj=cdj, fmt=b"packed", stmt=("map", [(("text", b"alg"), ("int", alg)), (("text", b"sig"), ("bytes", sig))]))


def assertion(challenge, ad=None, cdj=None, raw=b"\x22" * 16, sig=None, handle=b"user-1", envelope=None, alg=-7, secret=SECRET):
    ad = authdata(0x05, count=10) if ad is None else ad
    cdj = client_data("webauthn.get", challenge) if cdj is None else cdj
    sig = der(*sign(ad + hashlib.sha256(cdj).digest(), alg, secret)) if sig is None else sig
    o = {"id": b64(raw), "rawId": b64(raw), "type": "public-key",
         "response": {"clientDataJSON": b64(cdj), "authenticatorData": b64(ad), "signature": b64(sig),
                      "userHandle": b64(handle) if handle is not None else None},
         "authenticatorAttachment": "platform", "clientExtensionResults": {}}
    if envelope:
        envelope(o)
    return json.dumps(o).encode()


def stored(id_=b"\x22" * 16, alg=-7, count=5, be=0, handle=b"user-1", key=None):
    return f"{id_.hex()}:{(key or cose_key(alg)).hex()}:{count}:{be}:{handle.hex()}"


def reg_line(uv, challenge, response):
    return f"reg {uv} {challenge.hex()} {response.hex()}"


def get_line(uv, disc, challenge, response, creds):
    return f"get {uv} {disc} {challenge.hex()} {response.hex()} " + " ".join(creds)


def cases():
    ch = bytes(range(32))
    other = bytes(range(1, 33))
    c = []
    # Registration: accepted.
    c.append((reg_line(1, ch, registration(ch)), f"ok none cred={'.'.join(['17'] * 16)} alg=-7 count=7 flags=69"))
    c.append((reg_line(1, ch, registration(ch, ad=authdata(0x45, key=cose_key(-35)))), f"ok none cred={'.'.join(['17'] * 16)} alg=-35 count=7 flags=69"))
    c.append((reg_line(0, ch, registration(ch, ad=authdata(0x41))), f"ok none cred={'.'.join(['17'] * 16)} alg=-7 count=7 flags=65"))
    c.append((reg_line(1, ch, registration(ch, ad=authdata(0x5D))), f"ok none cred={'.'.join(['17'] * 16)} alg=-7 count=7 flags=93"))
    # Registration: each step rejected.
    R = lambda uv, resp, step: c.append((reg_line(uv, ch, resp), "reject " + step))
    R(1, b"{", "parse")
    R(1, registration(ch, envelope=lambda o: o["response"].pop("attestationObject")), "parse")
    R(1, registration(ch, envelope=lambda o: o.__setitem__("authenticatorAttachment", 5)), "parse")
    R(1, registration(ch, envelope=lambda o: o.__setitem__("rawId", "AAE=")), "parse")
    R(1, registration(ch, typ="password"), "credential-type")
    R(1, registration(ch, id_=b64(b"\x12" * 16)), "credential-id")
    R(1, registration(ch, ext={"credProps": {"rk": True}}), "extensions")
    R(1, registration(ch, cdj=client_data("webauthn.get", ch)), "type")
    R(1, registration(ch, cdj=client_data("webauthn.create", other)), "challenge")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch[:31])), "challenge")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch, origin="https://evil.example")), "origin")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch, origin="https://sub.example.com")), "origin")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch, origin="http://example.com")), "origin")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch, crossOrigin=True)), "cross-origin")
    R(1, registration(ch, cdj=client_data("webauthn.create", ch, topOrigin="https://top.example")), "cross-origin")
    R(1, registration(ch, cdj=b'{"type":"webauthn.create"}'), "parse")
    R(1, registration(ch, fmt=b"tpm"), "format")
    R(1, registration(ch, fmt=b"apple"), "format")
    R(1, registration(ch, ad=authdata(0x45, rp="evil.example")), "rp-id")
    R(1, registration(ch, ad=authdata(0x44)), "user-present")
    R(1, registration(ch, ad=authdata(0x41)), "user-verified")
    R(1, registration(ch, ad=authdata(0x55)), "backup-flags")
    R(1, registration(ch, ad=authdata(0x05)), "parse")
    R(1, registration(ch, ad=authdata(0xC5)), "extensions")
    R(1, registration(ch, ad=authdata(0x45, cred=b"\x33" * 16)), "credential-id")
    R(2, registration(ch, ad=authdata(0x45, key=cose_key(-35))), "algorithm")
    R(1, registration(ch, ad=authdata(0x45, key=enc(("map", [(("int", 1), ("int", 3)), (("int", 3), ("int", -257))])))), "parse")
    R(1, registration(ch, stmt=("map", [(("text", b"alg"), ("int", -7))])), "attestation")
    ps = lambda alg=-7, sig=der(), x5c=None: ("map", [(("text", b"alg"), ("int", alg)), (("text", b"sig"), ("bytes", sig))] + ([] if x5c is None else [(("text", b"x5c"), x5c)]))
    R(1, registration(ch, fmt=b"packed", stmt=ps(alg=-35)), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=ps(alg=-257)), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=("map", [(("text", b"alg"), ("int", -7))])), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=ps(sig=b"\x30\x00")), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=ps(x5c=("array", []))), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=ps(x5c=("bytes", b"cert"))), "attestation")
    R(1, registration(ch, fmt=b"packed", stmt=("map", [(("text", b"alg"), ("int", -7)), (("text", b"sig"), ("bytes", der())), (("text", b"ecdaaKeyId"), ("bytes", b"x"))])), "attestation")
    us = lambda certs=1, sig=der(): ("map", [(("text", b"sig"), ("bytes", sig)), (("text", b"x5c"), ("array", [("bytes", b"cert")] * certs))])
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us(certs=2)), "attestation")
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us(certs=0)), "attestation")
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us(), ad=authdata(0x45, key=cose_key(-35))), "attestation")
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us(sig=b"\x30\x06\x02\x01\x00\x02\x01\x01")), "attestation")
    # Signatures: packed self-attestation is checked with the credential's own key. A statement
    # signed by a certificate waits for the certificate reader (SH7), so it is refused.
    O = lambda resp, alg: c.append((reg_line(1, ch, resp), f"ok packed-self cred={'.'.join(['17'] * 16)} alg={alg} count=7 flags=69"))
    O(packed(ch), -7)
    O(packed(ch, alg=-35), -35)
    R(1, packed(ch, secret=OTHER_SECRET), "signature")
    R(1, packed(ch, alg=-35, secret=OTHER_SECRET), "signature")
    R(1, packed(ch, signed=b"other bytes"), "signature")
    R(1, registration(ch, fmt=b"packed", stmt=ps()), "signature")
    R(1, registration(ch, fmt=b"packed", stmt=ps(x5c=("array", [("bytes", b"cert")]))), "signature")
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us()), "signature")
    # Assertion: accepted.
    cred = stored()
    A = lambda resp, count=10, which=0, uv=1, disc=0, creds=(cred,): c.append((get_line(uv, disc, ch, resp, list(creds)), f"ok credential={which} count={count}"))
    A(assertion(ch))
    A(assertion(ch, alg=-35), creds=(stored(alg=-35),))
    A(assertion(ch, ad=authdata(0x01, count=10)), uv=0)                                  # UV not required
    A(assertion(ch, ad=authdata(0x05, count=0)), count=0, creds=(stored(count=0),))      # no counter
    A(assertion(ch, ad=authdata(0x1D, count=10)), creds=(stored(be=1),))
    A(assertion(ch, handle=None))
    A(assertion(ch), disc=1)
    A(assertion(ch), which=1, creds=(stored(id_=b"\x99" * 16), cred))
    G = lambda resp, step, uv=1, disc=0, creds=(cred,): c.append((get_line(uv, disc, ch, resp, list(creds)), "reject " + step))
    # Assertion: the signature. Each response is otherwise valid.
    ad10, cdj = authdata(0x05, count=10), client_data("webauthn.get", ch)
    signed = ad10 + hashlib.sha256(cdj).digest()
    r_, s_ = sign(signed)
    A(assertion(ch, sig=der(r_, P256["n"] - s_)))                                        # the other s: allowed (RFC 5.3 step 10)
    G(assertion(ch, sig=der()), "signature")
    G(assertion(ch, sig=der(s_, r_)), "signature")
    G(assertion(ch, sig=der(r_, s_ - 1)), "signature")
    G(assertion(ch, secret=OTHER_SECRET), "signature")
    G(assertion(ch, sig=der(*sign(authdata(0x05, count=9) + signed[37:]))), "signature")  # other authenticator data
    G(assertion(ch, sig=der(*sign(signed[:37] + bytes(32)))), "signature")                # other client data
    G(assertion(ch, sig=der(*sign(hashlib.sha256(signed).digest()))), "signature")        # hashed twice
    G(assertion(ch), "signature", creds=(stored(alg=-35),))                               # a P-256 signature, a P-384 key
    gx, gy = ec_base(-7, SECRET)
    G(assertion(ch), "signature", creds=(stored(key=cose_key(point=(gx, gy ^ 1))),))      # not on the curve
    G(assertion(ch), "signature", creds=(stored(key=cose_key(point=(0, 0))),))
    G(b"[]", "parse")
    G(assertion(ch, envelope=lambda o: o["response"].pop("signature")), "parse")
    G(assertion(ch, envelope=lambda o: o["response"].__setitem__("userHandle", 7)), "parse")
    G(assertion(ch, handle=b""), "parse")
    G(assertion(ch, envelope=lambda o: o.__setitem__("type", "x")), "credential-type")
    G(assertion(ch, envelope=lambda o: o.__setitem__("id", b64(b"\x23" * 16))), "credential-id")
    G(assertion(ch, envelope=lambda o: o.__setitem__("clientExtensionResults", {"appid": True})), "extensions")
    G(assertion(ch, envelope=lambda o: o.__setitem__("clientExtensionResults", [])), "extensions")
    G(assertion(ch, raw=b"\x24" * 16), "credential-unknown")
    G(assertion(ch), "credential-unknown", creds=())
    G(assertion(ch, handle=None), "user-handle", disc=1)
    G(assertion(ch, handle=b"user-2"), "user-handle")
    G(assertion(ch, cdj=client_data("webauthn.create", ch)), "type")
    G(assertion(ch, cdj=client_data("webauthn.get", other)), "challenge")
    G(assertion(ch, cdj=client_data("webauthn.get", ch, origin="https://example.com:8443")), "origin")
    G(assertion(ch, cdj=client_data("webauthn.get", ch, crossOrigin=True)), "cross-origin")
    G(assertion(ch, ad=authdata(0x45)), "parse")
    G(assertion(ch, ad=authdata(0x05, count=10, rp="example.org")), "rp-id")
    G(assertion(ch, ad=authdata(0x04, count=10)), "user-present")
    G(assertion(ch, ad=authdata(0x01, count=10)), "user-verified")
    G(assertion(ch, ad=authdata(0x15, count=10)), "backup-flags")
    G(assertion(ch, ad=authdata(0x0D, count=10)), "backup-flags")                       # BE changed
    G(assertion(ch, ad=authdata(0x05, count=10)), "backup-flags", creds=(stored(be=1),))
    G(assertion(ch, ad=authdata(0x85, count=10)), "extensions")
    # A signed sign-count regression is a possible clone, reported with the credential.
    for count in (5, 4, 0):
        G(assertion(ch, ad=authdata(0x05, count=count)), "sign-count cloned=0")
    G(assertion(ch, ad=authdata(0x05, count=0)), "sign-count cloned=1", creds=(stored(id_=b"\x99" * 16), cred))
    # An unsigned one must not raise the flag: anyone who knows a credential ID could
    # otherwise lock it out.
    for count in (5, 4, 0):
        G(assertion(ch, ad=authdata(0x05, count=count), sig=der()), "signature")
    G(assertion(ch, sig=b"\x30\x00"), "signature")
    G(assertion(ch, sig=der(r=0)), "signature")
    # A Seachest module in its error state gives no digest: a ceremony that would otherwise
    # pass (or reach the signature step) rejects at "crypto". The "z" prefix makes the driver
    # zeroise its module after the RP policy is built.
    c.append(("z" + reg_line(1, ch, registration(ch)), "reject crypto"))
    c.append(("z" + get_line(1, 0, ch, assertion(ch), [cred]), "reject crypto"))
    return c + w3c_cases()


# What Shackle does with each W3C vector: (registration, sign-in). A certificate's signature waits
# for SH7 ("signature"); a sign-in with the same key is still checked. A sign-in is None where the
# registration's key is of a kind Shackle never stores.
W3C_WANT = {
    "none-es256": ("ok none", "ok credential=0 count=0"),
    "packed-self-es256": ("ok packed-self", "ok credential=0 count=0"),
    "none-es256-crossOrigin": ("reject cross-origin", "reject cross-origin"),
    "none-es256-topOrigin": ("reject cross-origin", "reject cross-origin"),
    "none-es256-long-credential-id": ("ok none", "ok credential=0 count=0"),
    "packed-es256": ("reject signature", "ok credential=0 count=0"),
    "packed-es384": ("reject signature", "ok credential=0 count=0"),
    "packed-es512": ("reject parse", None),
    "packed-rs256": ("reject parse", None),
    "packed-eddsa": ("reject parse", None),
    "packed-ed448": ("reject parse", None),
    "tpm-es256": ("reject format", "ok credential=0 count=0"),
    "android-key-es256": ("reject format", "ok credential=0 count=0"),
    "apple-es256": ("reject format", "ok credential=0 count=0"),
    "fido-u2f-es256": ("reject signature", "ok credential=0 count=0"),
}


def w3c_cases():
    """The W3C's published registrations and sign-ins (RP example.org: the driver's "w" prefix)."""
    with open(os.path.join(ROOT, "tests/shackle/w3c_vectors.json"), encoding="utf-8") as f:
        vectors = json.load(f)["vectors"]
    names = [v["section"].replace("sctn-test-vectors-", "") for v in vectors]
    if sorted(names) != sorted(W3C_WANT):
        sys.exit(f"verify: the W3C vectors are {names}, expected {list(W3C_WANT)}")
    c = []
    for name, v in zip(names, vectors):
        reg_want, get_want = W3C_WANT[name]
        x = {k: bytes.fromhex(h) for k, h in v["registration"].items()}
        y = {k: bytes.fromhex(h) for k, h in v["authentication"].items()}
        raw = x["credential_id"]
        env = lambda response: json.dumps({"id": b64(raw), "rawId": b64(raw), "type": "public-key", "response": response, "clientExtensionResults": {}}).encode()
        # The authenticator data starts with the RP ID's hash; the key follows the credential ID.
        ad = x["attestationObject"][x["attestationObject"].index(hashlib.sha256(b"example.org").digest()):]
        flags, key = ad[32], ad[55 + len(raw):]
        reg = env({"clientDataJSON": b64(x["clientDataJSON"]), "attestationObject": b64(x["attestationObject"])})
        if reg_want.startswith("ok"):
            reg_want += f" cred={'.'.join(str(b) for b in raw)} alg=-7 count=0 flags={flags}"
        c.append(("w" + reg_line(0, x["challenge"], reg), reg_want))
        if get_want is None:
            continue
        get = env({"clientDataJSON": b64(y["clientDataJSON"]), "authenticatorData": b64(y["authenticatorData"]), "signature": b64(y["signature"])})
        # An attestation object's members come in any order; the key ends where its map does.
        key = key[:77 if key[:5] == bytes.fromhex("a501020326") else 110]
        cred = f"{raw.hex()}:{key.hex()}:0:{flags >> 3 & 1}:{b'u'.hex()}"
        c.append(("w" + get_line(0, 0, y["challenge"], get, [cred]), get_want))
    return c


def mutate(data, rng):
    b = bytearray(data)
    op = rng.randrange(4)
    if op == 0:
        b[rng.randrange(len(b))] = rng.randrange(32, 127)
    elif op == 1:
        del b[rng.randrange(len(b)):]
    elif op == 2:
        at = rng.randrange(len(b) + 1)
        b[at:at] = bytes(rng.choice(b'{}[]":,0aA\\') for _ in range(rng.randrange(1, 4)))
    else:
        at = rng.randrange(len(b))
        del b[at:at + rng.randrange(1, 6)]
    return bytes(b)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    capstanc = os.path.abspath(sys.argv[1]) if os.path.exists(sys.argv[1]) else sys.argv[1]
    cc, cflags = sys.argv[2], sys.argv[3:]
    if not any(f.startswith("-O") for f in cflags):
        cflags = ["-O2"] + cflags
    fixed = cases()
    rng = random.Random(int(os.environ.get("SH3_SEED", "20261202")))
    ch = bytes(range(32))
    # (kind, response, the only acceptance a mutant may have). None: wrongly signed, so never.
    ok_reg = f"ok %s cred={'.'.join(['17'] * 16)} alg=-7 count=7 flags=69"
    seeds = [("reg", registration(ch), "none"), ("reg", packed(ch), ok_reg % "packed-self"), ("reg", packed(ch, secret=OTHER_SECRET), None),
             ("get", assertion(ch), "ok credential=0 count=10"), ("get", assertion(ch, secret=OTHER_SECRET), None)]
    fuzz, allowed = [], []
    for _ in range(3000):
        kind, resp, may = rng.choice(seeds)
        m = mutate(resp, rng)
        fuzz.append(reg_line(1, ch, m) if kind == "reg" else get_line(1, 0, ch, m, [stored()]))
        allowed.append(may)
    lines = [l for l, _ in fixed] + fuzz
    with tempfile.TemporaryDirectory() as tmp:
        c = os.path.join(tmp, "verify.c")
        exe = os.path.join(tmp, "verify")
        r = subprocess.run([capstanc, "build", "--strict", "-o", c] + LIB + ["lib/std/text.cap", "tests/shackle/verify_dump.cap"], cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"verify: capstanc failed:\n{r.stdout}{r.stderr}")
        r = subprocess.run([cc] + cflags + ["-I", os.path.join(ROOT, "runtime"), c, "-o", exe, "-lm"], capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"verify: {cc} failed:\n{r.stdout}{r.stderr}")
        r = subprocess.run([exe], cwd=ROOT, input="".join(l + "\n" for l in lines), capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            sys.exit(f"verify: driver exit {r.returncode}:\n{r.stderr[-2000:]}")
        got = r.stdout.splitlines()
    if len(got) != len(lines):
        sys.exit(f"verify: {len(got)} results for {len(lines)} inputs")
    steps = set()
    for i, ((line, want), out) in enumerate(zip(fixed, got)):
        if out != want:
            sys.exit(f"verify: case {i} ({line[:60]}…): want {want!r}, got {out!r}")
        if want.startswith("reject "):
            steps.add(want.split()[1])
    unsigned = signed_ok = 0
    for line, out, may in zip(fuzz, got[len(fixed):], allowed):
        if not (out.startswith("ok ") or out.startswith("reject ")):
            sys.exit(f"verify: mutant gave {out!r}")
        if out.startswith("ok "):
            if may == "none" and out.startswith("ok none "):
                unsigned += 1
            elif may is not None and out == may:
                signed_ok += 1
            else:
                sys.exit(f"verify: a mutant was accepted as {out!r}; allowed: {may!r}")
    print(f"{len(fixed)} cases, {2 * len(W3C_WANT) - sum(g is None for _, g in W3C_WANT.values())} of them the W3C's own: good P-256 and P-384 signatures accepted, "
          f"{len(steps)} distinct rejection steps each triggered on their own ({', '.join(sorted(steps))}); 3000 mutations: no wrongly signed one accepted, "
          f"and rightly signed ones only unchanged in meaning ({signed_ok}; and {unsigned} unsigned 'none' registrations)")


if __name__ == "__main__":
    main()
