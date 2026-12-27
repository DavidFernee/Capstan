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
3. Signatures: until Seachest's ECDSA (stage L4), every check that needs one
   rejects at the "signature" step, which comes after every other check. A valid
   assertion therefore ends there. The sign count is checked only after a valid
   signature, so here a sign-count regression also ends at "signature"; the
   sign-count rule itself is tested directly in verify_sign_count.cap.
4. 3,000 seeded mutations of valid responses must each be accepted or rejected
   cleanly (also under UBSan in trap mode), and never accepted with a signature.
5. A Seachest module in its error state (zeroised) gives no digest: a valid
   registration and an assertion each reject at the "crypto" step.
"""
import base64, hashlib, json, os, random, subprocess, sys, tempfile, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LIB = ["lib/seachest/api.cap"] + sorted(os.path.join("lib/shackle", f) for f in os.listdir(os.path.join(ROOT, "lib/shackle")) if f.endswith(".cap"))
spec = importlib.util.spec_from_file_location("check_cbor", os.path.join(ROOT, "tests/shackle/check_cbor.py"))
cbor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cbor)
enc = cbor.enc

RP = "example.com"
ORIGIN = "https://example.com"


def b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def cose_key(alg=-7):
    size = 32 if alg == -7 else 48
    return enc(("map", [(("int", 1), ("int", 2)), (("int", 3), ("int", alg)), (("int", -1), ("int", 1 if alg == -7 else 2)),
                        (("int", -2), ("bytes", bytes(range(1, size + 1)))), (("int", -3), ("bytes", bytes(range(2, size + 2))))]))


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
        b = v.to_bytes(max(1, (v.bit_length() + 7) // 8), "big")
        return bytes([2, len(b)]) + (b"\x00" + b if b[0] >= 0x80 else b)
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


def assertion(challenge, ad=None, cdj=None, raw=b"\x22" * 16, sig=None, handle=b"user-1", envelope=None):
    ad = authdata(0x05, count=10) if ad is None else ad
    cdj = client_data("webauthn.get", challenge) if cdj is None else cdj
    o = {"id": b64(raw), "rawId": b64(raw), "type": "public-key",
         "response": {"clientDataJSON": b64(cdj), "authenticatorData": b64(ad), "signature": b64(der() if sig is None else sig),
                      "userHandle": b64(handle) if handle is not None else None},
         "authenticatorAttachment": "platform", "clientExtensionResults": {}}
    if envelope:
        envelope(o)
    return json.dumps(o).encode()


def stored(id_=b"\x22" * 16, alg=-7, count=5, be=0, handle=b"user-1"):
    return f"{id_.hex()}:{cose_key(alg).hex()}:{count}:{be}:{handle.hex()}"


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
    # Signatures: structurally valid statements stop at the signature step.
    R(1, registration(ch, fmt=b"packed", stmt=ps()), "signature")
    R(1, registration(ch, fmt=b"packed", stmt=ps(x5c=("array", [("bytes", b"cert")]))), "signature")
    R(1, registration(ch, fmt=b"fido-u2f", stmt=us()), "signature")
    # Assertion.
    cred = stored()
    G = lambda resp, step, uv=1, disc=0, creds=(cred,): c.append((get_line(uv, disc, ch, resp, list(creds)), "reject " + step))
    G(assertion(ch), "signature")                                                       # every other step passed
    G(assertion(ch, ad=authdata(0x01, count=10)), "signature", uv=0)                     # UV not required
    G(assertion(ch, ad=authdata(0x05, count=0)), "signature", creds=(stored(count=0),))  # no counter
    G(assertion(ch, ad=authdata(0x1D, count=10)), "signature", creds=(stored(be=1),))
    G(assertion(ch, handle=None), "signature")
    G(assertion(ch), "signature", disc=1)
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
    # An unsigned sign-count regression must not raise the "possibly cloned" flag:
    # anyone who knows a credential ID could otherwise lock it out.
    G(assertion(ch, ad=authdata(0x05, count=5)), "signature")
    G(assertion(ch, ad=authdata(0x05, count=4)), "signature")
    G(assertion(ch, ad=authdata(0x05, count=0)), "signature")
    G(assertion(ch, ad=authdata(0x05, count=0)), "signature", creds=(stored(id_=b"\x99" * 16), cred))
    G(assertion(ch, sig=b"\x30\x00"), "signature")
    G(assertion(ch, sig=der(r=0)), "signature")
    # A Seachest module in its error state gives no digest: a ceremony that would otherwise
    # pass (or reach the signature step) rejects at "crypto". The "z" prefix makes the driver
    # zeroise its module after the RP policy is built.
    c.append(("z" + reg_line(1, ch, registration(ch)), "reject crypto"))
    c.append(("z" + get_line(1, 0, ch, assertion(ch), [cred]), "reject crypto"))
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
    seeds = [("reg", registration(ch)), ("reg", registration(ch, fmt=b"packed", stmt=("map", [(("text", b"alg"), ("int", -7)), (("text", b"sig"), ("bytes", der()))]))),
             ("get", assertion(ch))]
    fuzz = []
    for _ in range(3000):
        kind, resp = rng.choice(seeds)
        m = mutate(resp, rng)
        fuzz.append(reg_line(1, ch, m) if kind == "reg" else get_line(1, 0, ch, m, [stored()]))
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
        # The program compares the values; it may not print what it computed. The last case is a wrong
        # expectation, which it must tell from a right one.
        wrong = next((l, w + "0") for l, w in fixed if w.startswith("ok "))
        asked = fixed + [(l, "-") for l in fuzz] + [wrong]
        r = subprocess.run([exe], cwd=ROOT, input="".join(f"{l}\n{w}\n" for l, w in asked), capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            sys.exit(f"verify: driver exit {r.returncode}:\n{r.stderr[-2000:]}")
        got = r.stdout.splitlines()
    if not got or not got.pop().startswith("ok "):
        sys.exit("verify: the program takes a wrong answer for the expected one")
    got = [w if out == "same" else out for (_, w), out in zip(asked, got)] if len(got) == len(lines) else got
    if len(got) != len(lines):
        sys.exit(f"verify: {len(got)} results for {len(lines)} inputs")
    # The sign-count rule is unreachable end to end until a signature can verify (Seachest
    # L4), so pin in the source that verify_assertion applies it, and only after the
    # signature check. Restore the end-to-end sign-count cases, including the second-candidate
    # "cloned=1" case, when L4 lands.
    src = open(os.path.join(ROOT, "lib/shackle/verify.cap"), encoding="utf-8").read()
    start = src.find("AssertionOutcome verify_assertion(")
    end = src.find("\n}\n", start)
    body = src[start:end] if start >= 0 and end > start else ""
    sig_at = body.find("shk_ecdsa_verify(")
    count_at = body.find("shk_sign_count_ok(a.sign_count, cred.sign_count)")
    if sig_at < 0 or count_at < 0 or body.count("shk_sign_count_ok(") != 1:
        sys.exit("verify: verify_assertion must verify the signature and apply shk_sign_count_ok exactly once")
    if count_at < sig_at:
        sys.exit("verify: the sign count must be checked after the assertion signature (WebAuthn L3 7.2 steps 20, 21)")
    steps = set()
    for i, ((line, want), out) in enumerate(zip(fixed, got)):
        if out != want:
            sys.exit(f"verify: case {i} ({line[:60]}…): want {want!r}, got {out!r}")
        if want.startswith("reject "):
            steps.add(want.split()[1])
    accepted = 0
    for line, out in zip(fuzz, got[len(fixed):]):
        if not (out.startswith("ok ") or out.startswith("reject ")):
            sys.exit(f"verify: mutant gave {out!r}")
        if out.startswith("ok "):
            accepted += 1
            if not out.startswith("ok none"):
                sys.exit(f"verify: a mutant was accepted without attestation 'none': {out!r}")
    print(f"{len(fixed)} cases: valid registrations accepted, {len(steps)} distinct rejection steps each triggered on their own "
          f"({', '.join(sorted(steps))}); signatures fail closed until Seachest L4; 3000 mutations handled cleanly ({accepted} still valid 'none' registrations)")


if __name__ == "__main__":
    main()
