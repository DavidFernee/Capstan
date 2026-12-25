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
secret), comparing, ordering or printing secrets, reading or forging one; the independent
review's constant key schedule from a known-answer handle (refused at run time, or at compile
time once the handle is a test service); and a program file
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


# The binding of every derived secret (seachest_part_info, written again here from its
# specification in docs/seachest/GUIDE.md): info || "Seachest secret v1" || code || L (two
# bytes, big-endian) || index, with code 1 Root, 2 Chain, 3 Header, 4 Message, 6 an AES key.
CODE = {"Root": 1, "Chain": 2, "Header": 3, "Message": 4, "Aead": 6}


def suffix(usage, length, index):
    return b"Seachest secret v1" + bytes([CODE[usage], length >> 8, length & 255, index])


def parts(h, salt, ikm, info, wanted):
    """seachest_hkdf_secrets: one extract, one expand per (usage, length) part, each with its
    own suffix. hkdf() repeats the extract, which is the same for every part."""
    return [hkdf(h, salt, ikm, info + suffix(u, n, i), n) for i, (u, n) in enumerate(wanted)]


def step(h, key, msg, usage):
    """seachest_hmac_secret: HMAC over the message and the output's suffix (index 0)."""
    size = h().digest_size
    return hmac.new(key, msg + suffix(usage, size, 0), h).digest()


def message_key(mk):
    return hkdf(hashlib.sha384, b"", mk, b"Aldis-v1-P5-AEAD" + suffix("Aead", 32, 0), 32)


def bound_outputs():
    """The outputs of tests/seachest/secrets.cap's bound(): one input and one info, five
    requests. Each is distinct from every other, including two Header outputs that differ only
    in their position, and none is a prefix of another."""
    s, info = pattern(48, 19, 6), b"x"
    h0, h1 = parts(hashlib.sha384, b"", s, info, [("Header", 32), ("Header", 32)])
    c = parts(hashlib.sha384, b"", s, info, [("Chain", 32)])[0]
    m = parts(hashlib.sha384, b"", s, info, [("Message", 32)])[0]
    r = parts(hashlib.sha384, b"", s, info, [("Root", 32)])[0]
    return {"header-0": h0, "header-1": h1, "chain": c, "message": m, "root": r}


def known_keys():
    """The AES-256 key each sealing line of secrets.cap must have used, by its name."""
    s1, s2, root = pattern(48, 7, 1), pattern(32, 11, 2), pattern(48, 13, 3)
    rk, ck, hk = parts(hashlib.sha384, root, s1 + s2, b"Aldis-v1-P5-RK", [("Root", 48), ("Chain", 48), ("Header", 32)])
    mk1 = step(hashlib.sha384, ck, b"\x01Aldis-v1-P5-MK", "Message")
    ck2 = step(hashlib.sha384, ck, b"\x02Aldis-v1-P5-CK", "Chain")
    mk2 = step(hashlib.sha384, ck2, b"\x01Aldis-v1-P5-MK", "Message")
    h256 = parts(hashlib.sha256, b"", rk, b"Aldis-v1-P5-HKA", [("Header", 32)])[0]
    m32 = step(hashlib.sha256, pattern(32, 17, 4), b"step", "Message")
    b = bound_outputs()
    return {
        "header": hk,
        "message-1": message_key(mk1),
        "message-2": message_key(mk2),
        "header-sha256": h256,
        "message-sha256": message_key(m32),
        "message-1-copy": message_key(mk1),
        "header-other-module": h256,
        "bound-header-0": b["header-0"],
        "bound-header-1": b["header-1"],
        "bound-chain-message": message_key(step(hashlib.sha256, b["chain"], b"step", "Message")),
        "bound-message": message_key(b["message"]),
        "bound-root-header": parts(hashlib.sha384, b"", b["root"], b"x", [("Header", 32)])[0],
    }


# seachest_key_agree_secret, written again here from docs/seachest/GUIDE.md: the peers' private
# keys are this script's own, and pyca/cryptography does the elliptic-curve step.
PEERS = {"agree-low": (b"Aldis agree peer 386", 48), "agree-high": (b"Aldis agree peer 1114", 48), "agree-32": (b"Aldis agree peer 386", 32)}


def agreed_key(own_public, seed, length):
    """The header key secrets.cap's agree() must reach with the peer key made from seed."""
    from cryptography.hazmat.primitives.asymmetric import ec
    curve = ec.SECP384R1()
    d = ec.derive_private_key(int.from_bytes(hashlib.sha384(seed).digest(), "big"), curve)
    n = d.public_key().public_numbers()
    mine = n.x.to_bytes(48, "big") + n.y.to_bytes(48, "big")
    z = d.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(curve, b"\x04" + own_public))
    fixed = b"Seachest key agreement v1" + bytes([12, length >> 8, length & 255]) + min(mine, own_public) + max(mine, own_public) + b"Aldis-v1-P4-DH1"
    shared = hashlib.sha384((1).to_bytes(4, "big") + z + fixed).digest()[:length]
    return parts(hashlib.sha384, b"", shared, b"agree", [("Header", 32)])[0]


# Media frames, written again here from RFC 9605 (cipher suite 5, AES_256_GCM_SHA512_128).
def frame_keys(base, kid):
    """The key and salt of §4.4.2; hkdf() is an extract with an empty salt, then an expand."""
    return [hkdf(hashlib.sha512, b"", base, b"SFrame 1.0 Secret " + what + b" " + kid.to_bytes(8, "big") + bytes([0, 5]), n)
            for what, n in ((b"key", 32), (b"salt", 12))]


def frame_header(kid, ctr):
    """§4.3: one byte X || K || Y || C, then the key id and the counter where they are 8 or more."""
    def field(n):
        if n < 8:
            return n, b""
        b = n.to_bytes((n.bit_length() + 7) // 8, "big")
        return 8 | (len(b) - 1), b
    (k, kid_bytes), (c, ctr_bytes) = field(kid), field(ctr)
    return bytes([k << 4 | c]) + kid_bytes + ctr_bytes


def frame(base, kid, ctr, metadata, plaintext, header=None):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key, salt = frame_keys(base, kid)
    header = frame_header(kid, ctr) if header is None else header
    nonce = (int.from_bytes(salt, "big") ^ ctr).to_bytes(12, "big")
    return header + AESGCM(key).encrypt(nonce, plaintext, header + metadata)


# RFC 9605 Appendix C.3's vector for cipher suite 5. It has a short base key and key id, which
# Seachest does not take, so it checks this model, and the model checks Seachest.
RFC_9605 = (bytes(range(16)), 0x123, 0x4567, bytes.fromhex("4945544620534672616d65205747"),
            bytes.fromhex("64726166742d696574662d736672616d652d656e63"),
            "990123456794f509d36e9beacb0e261d99c7d1e972f1fed787d4049f17ca21353c1cc24d56ceabced279")
FRAME_BASE, FRAME_KID, FRAME_META, FRAME_TEXT = pattern(48, 23, 5), 0x4142434445464748, b"frame meta", b"from the model"


def model_frames():
    """The frames secrets.cap's frames() opens or refuses, which it holds as constants."""
    def one(ctr, kid=FRAME_KID, header=None):
        return frame(FRAME_BASE, kid, ctr, FRAME_META, FRAME_TEXT, header).hex()
    kid = FRAME_KID.to_bytes(8, "big")
    return {
        "FRAME_5": one(5), "FRAME_8": one(8), "FRAME_300": one(300), "FRAME_70000": one(70000), "FRAME_LAST": one(2**32 - 1),
        "FRAME_LONG_5": one(5, header=b"\xf8" + kid + b"\x05"),
        "FRAME_LONG_300": one(300, header=b"\xfa" + kid + b"\x00\x01\x2c"),
        "FRAME_NEXT": one(2**32), "FRAME_SHORT_KID": one(5, kid=0x123), "FRAME_OTHER_KID": one(5, kid=FRAME_KID + 1),
    }


def check_frames(lines):
    """None if the frames secrets.cap sealed open under this model, numbered from zero, and its
    two senders of one base key have different key ids; otherwise the failure."""
    kids = {}
    for sender in ("a", "b"):
        sealed = [bytes.fromhex(x.split(" ")[2]) for x in lines if x.startswith("frame-%s " % sender)]
        if len(sealed) != 260:
            return "FAIL %d frames from sender %s, expected 260" % (len(sealed), sender)
        kid = int.from_bytes(sealed[0][1:9], "big")
        kids[sender] = kid
        for ctr, blob in enumerate(sealed):
            want = frame(FRAME_BASE, kid, ctr, FRAME_META, b"frame " + str(ctr).encode())
            if blob != want:
                return "FAIL frame %d of sender %s is not RFC 9605's: %s, expected %s" % (ctr, sender, blob.hex(), want.hex())
    if kids["a"] == kids["b"]:
        return "FAIL two frame senders made from one secret have the same key id, and so the same nonces"
    return None


SESSION_FULL = ("the session is at its limit of 8192 live secrets: zeroise those no longer needed "
                "(seachest_secret_zeroise), or close the session (seachest_session_close)")
HANDLE_FULL = ("the module handle has none left of the 32768 live secrets its sessions share: zeroise those no longer needed "
               "(seachest_secret_zeroise), or close sessions (seachest_session_close)")
OPEN_FULL = "the module handle is at its limit of 1024 open sessions: close sessions no longer needed (seachest_session_close)"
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
    "full-session-hmac-room": SESSION_FULL,
    "session-full-again": SESSION_FULL,
    "hkdf-without-room": SESSION_FULL,
    "hmac-other-session": "the secret belongs to another session",
    "hkdf-input-other-session": "the secret belongs to another session",
    "hkdf-salt-other-session": "the secret belongs to another session",
    "copy-other-session": "the secret belongs to another session",
    "copy-after-session-close": "key has been zeroised",
    "import-after-session-close": "the session is closed",
    "header-after-session-close": "key has been zeroised",
    "after-module-zeroise": "zeroised",
    "copy-after-module-zeroise": "zeroised",
    "other-after-module-zeroise": "the key belongs to another module handle",
    "import-after-module-zeroise": "zeroised",
    "hmac-shared-key": "an HMAC chain step is keyed by a Chain secret, not Shared",
    "kem-16": "a Shared secret is 32 or 48 bytes",
    "agree-hmac-key": "an HMAC chain step is keyed by a Chain secret, not Shared",
    "agree-off-curve": "invalid public key: invalid public key",
    "agree-zero-point": "invalid public key: invalid public key",
    "agree-short-key": "public key has the wrong length for its kind",
    "agree-not-bytes": "public key has the wrong length for its kind",
    "agree-own-key": "the peer's public key is this key's own",
    "agree-16": "a Shared secret is 32 or 48 bytes",
    "agree-long-info": "info longer than 1024 bytes",
    "agree-p256": "key agreement takes an ECDH P-384 key",
    "agree-other-module": "the key belongs to another module handle",
    "agree-zeroised": "key has been zeroised",
    "agree-closed": "the session is closed",
    "frame-send-header-key": "media frames are keyed by a Media secret, not Header",
    "frame-receive-root-key": "media frames are keyed by a Media secret, not Root",
    "frame-aead-from-media": "an AES-256 key comes from a Header secret, not Media",
    "frame-hmac-media-key": "an HMAC chain step is keyed by a Chain secret, not Media",
    "frame-hkdf-media-input": "HKDF input keying material must be a Shared or Root secret, not Media",
    "frame-to-media": "an HMAC chain step gives a Chain or Message secret, not Media",
    "frame-long-meta": "frame metadata longer than 1024 bytes",
    "frame-open-long-meta": "frame metadata longer than 1024 bytes",
    "frame-too-long": "frame longer than 16 MiB",
    "frame-other-module": "the key belongs to another module handle",
    "frame-open-other-module": "the key belongs to another module handle",
    "frame-sender-zeroised": "key has been zeroised",
    "frame-receiver-zeroised": "key has been zeroised",
    "frame-secret-zeroised": "key has been zeroised",
    "frame-empty": "malformed frame",
    "frame-truncated": "malformed frame",
    "frame-not-bytes": "frame is not a list of bytes",
    "frame-long-number-5": "malformed frame",
    "frame-long-number-300": "malformed frame",
    "frame-number-2-32": "malformed frame",
    "frame-short-kid": "malformed frame",
    "frame-tampered": "the frame does not authenticate",
    "frame-other-meta": "the frame does not authenticate",
    "frame-replayed": "the frame was already received",
    "frame-replayed-later": "the frame was already received",
    "frame-too-old": "the frame is too old",
    "frame-other-sender": "the frame is from another sender",
    "wrap-secret-key": "a key made from a secret cannot be wrapped: it stays in the module, with its invocation count",
    "limit-over": "this module handle has sealed 2^32 times under keys made from secrets, the limit for any one of them",
    "limit-other-key": "this module handle has sealed 2^32 times under keys made from secrets, the limit for any one of them",
}
ACCEPTED = ["limit-last-seal", "other-session-while-full", "session-after-one-zeroised", "hkdf-with-room",
            "quiet-after-one-closed", "open-after-close"]
# The limits: 8,192 live secrets in a session; 65,536 on a handle, 32 of them set aside for each of the
# 1,024 sessions it can have, and 32,768 shared. "first" holds 8,185 and so takes 8,153 of those, which
# leaves 24,615: three sessions of 8,192 (8,160 each) and one of 167. One opened after that has its 32.
FIXED = ["session full after 8192 more: " + SESSION_FULL, "session live 8192", "handle full in session 4", "open-while-full accepted, live full after 32 more: " + HANDLE_FULL,
         "quiet room true false", "full room false", "room below none false false",
         "quiet full after 32 more: " + HANDLE_FULL, "quiet live 32", "closed live 0", "closed room false true",
         "sessions full after 1024: " + OPEN_FULL, "last full after 8192 more: " + SESSION_FULL,
         "kem agree " + b"both sides".hex(), "done",
         # Every AES key a handle makes from a secret counts on one count, whatever the route
         # to its bytes: the same secret and a copy (3 + 2 + 1 seals); HKDF derived twice (the
         # second key opens the first's seal); one ciphertext decapsulated twice; one HMAC step
         # taken twice.
         "count same-secret-and-copy 6", "count rederived-same-key true", "count rederived 2",
         "count decapsulated-twice 2", "count stepped-twice 2",
         "label ciphertexts-equal true",
         # Each side of one pair of keys reaches the same secret, and another info another one.
         "agree both-sides true", "agree other-info false",
         # The model's frames, in the order sent to one receiver.
         "frames opened 5", "frames own 260", "frames edge accepted"]

PROLOGUE = ("SeachestModule m = seachest_open(); match (seachest_session_open(m)) { case Error(w) { println(w); } case Ok(on, _o) { match (seachest_kem_key_generate(m, SEACHEST_MLKEM_1024)) { case Ok(k, _a) { "
            "match (seachest_kem_encapsulate_secret(on, SEACHEST_MLKEM_1024, seachest_kem_public_key(k), new List<Tainted int>(), 32)) { case Ok(ct, a, _b) { "
            "match (seachest_kem_decapsulate_secret(on, k, ct, new List<Tainted int>(), 32)) { case Ok(b, _c) { BODY } case Error(w) { println(w); } } } "
            "case Error(w) { println(w); } } } case Error(w) { println(w); } } } }")


TEST_HANDLE_REFUSAL = ("a known-answer test handle serves the secret services only in Seachest's tests (--seachest-tests): "
                       "its keys would be constants of the program")
CONSTANT_SCHEDULE = """void main() {
    SeachestModule m = seachest_open_known_answer_test(new List<Tainted int>(32, 7), new List<Tainted int>(16, 7));
    match (seachest_session_open(m)) { case Error(w) { println("open refused " + w); } case Ok(on, _o) {
    match (seachest_kem_key_generate(m, SEACHEST_MLKEM_1024)) {
        case Ok(kp, _a) {
            match (seachest_kem_encapsulate_secret(on, SEACHEST_MLKEM_1024, seachest_kem_public_key(kp), new List<Tainted int>(), 32)) {
                case Ok(_ct, s, _b) {
                    List<SeachestSecret> ikm = new List<SeachestSecret>();
                    ikm.push(s);
                    List<SeachestPart> hp = new List<SeachestPart>();
                    hp.push(new SeachestPart{usage: SeachestUsage.Header, length: 32});
                    match (seachest_hkdf_secrets(on, SEACHEST_SHA384, ikm, none, new List<Tainted int>(), hp)) {
                        case Ok(hs, _c) {
                            match (seachest_aead_key_from_secret(m, hs[0])) {
                                case Ok(k, _d) {
                                    match (seachest_aead_seal(m, k, new List<Tainted int>(), new List<Tainted int>(4, 1))) {
                                        case Ok(_x, _e) { println("constant key schedule completed"); }
                                        case Error(w) { println("seal refused " + w); }
                                    }
                                }
                                case Error(w) { println("aead key refused " + w); }
                            }
                        }
                        case Error(w) { println("hkdf refused " + w); }
                    }
                }
                case Error(w) { println("encapsulate refused " + w); }
            }
            match (seachest_kem_decapsulate_secret(on, kp, new List<Tainted int>(1568, 0), new List<Tainted int>(), 32)) {
                case Ok(_s2, _f) { println("decapsulate completed"); }
                case Error(w) { println("decapsulate refused " + w); }
            }
        }
        case Error(w) { println("generate refused " + w); }
    }
    } }
}
"""


def two(body):
    return "void main() { " + PROLOGUE.replace("BODY", body) + " }"


MUST_FAIL = {
    "import-in-production": ("void main() { SeachestModule m = seachest_open(); match (seachest_session_open(m)) { case Error(w) { println(w); } case Ok(on, _o) { match (seachest_secret_import_for_test(on, SeachestUsage.Root, new List<Tainted int>())) "
                             "{ case Ok(s, _a) { seachest_secret_zeroise(s); } case Error(w) { println(w); } } } } }",
                             "error[CWE-489]: seachest_secret_import_for_test() is for Seachest's own tests"),
    "preset-count-in-production": ("void main() { SeachestModule m = seachest_open(); seachest_preset_derived_seals_for_test(m, 0); }",
                                   "error[CWE-489]: seachest_preset_derived_seals_for_test() is for Seachest's own tests"),
    "compare-equal": (two("if (a == b) { println(\"same\"); }"), "error: cannot compare SeachestSecret with SeachestSecret"),
    "compare-unequal": (two("if (a != b) { println(\"differ\"); }"), "error: cannot compare SeachestSecret with SeachestSecret"),
    "order": (two("if (a < b) { println(\"less\"); }"), "error: '<' needs int operands"),
    "print": (two("println(to_text(a)); seachest_secret_zeroise(b);"), "error: SeachestSecret cannot be interpolated into text"),
    "interpolate": (two("println($\"{a}\"); seachest_secret_zeroise(b);"), "error: SeachestSecret cannot be interpolated into text"),
    "read-bytes": (two("List<Tainted int> x = a.cell.bytes; println(to_text(x.len())); seachest_secret_zeroise(b);"), "error[CAP-PRIVATE]: private field 'cell'"),
    "read-usage": (two("if (a.usage == SeachestUsage.Root) { println(\"root\"); } seachest_secret_zeroise(b);"), "error[CAP-PRIVATE]: private field 'usage'"),
    "forge": ("void main() { SeachestModule m = seachest_open(); SeachestSecret s = new SeachestSecret{usage: SeachestUsage.Root, cell: none, approved: true, session: none}; seachest_secret_zeroise(s); }",
              "error[CAP-PRIVATE]: opaque struct SeachestSecret may be constructed only within its defining module"),
}


def main():
    capstanc, cc, flags = sys.argv[1], sys.argv[2], sys.argv[3:]
    api, prog = os.path.join(ROOT, "lib/seachest/api.cap"), os.path.join(HERE, "secrets.cap")
    keys = known_keys()
    distinct = list(bound_outputs().values())
    if len(set(distinct)) != len(distinct) or any(a != b and (a.startswith(b) or b.startswith(a)) for a in distinct for b in distinct):
        print("FAIL the model's outputs for different usages, lengths or positions are not all distinct")
        return 1
    base, kid, ctr, metadata, plaintext, want = RFC_9605
    if frame(base, kid, ctr, metadata, plaintext).hex() != want:
        print("FAIL the frame model does not give RFC 9605's vector")
        return 1
    with open(prog) as f:
        source = f.read()
    for name, blob in model_frames().items():
        if 'const string %s = "%s";' % (name, blob) not in source:
            print("FAIL secrets.cap's %s is not the model's frame %s" % (name, blob))
            return 1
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
        # No file may drop a label, Seachest's own included, so a program file named like one of
        # them gains nothing by its name.
        for base in ("api.cap", "kdf.cap"):
            sub = os.path.join(d, "named-" + base[:-4])
            os.mkdir(sub)
            with open(os.path.join(sub, base), "w") as f:
                f.write("int drop(Tainted int x) {\n    int y = x;\n    return y;\n}\n\nint main() {\n    return drop(1);\n}\n")
            p = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(sub, "x.c"), os.path.join(sub, base)], capture_output=True, text=True)
            if p.returncode == 0 or "expected int, found Tainted int" not in p.stdout + p.stderr:
                print("FAIL a program file named %s dropped a label:\n%s" % (base, (p.stdout + p.stderr)[-800:]))
                return 1
        # The independent review's program: a known-answer handle from constant bytes, then a
        # KEM key, a Shared secret, a header key and a seal, built without --seachest-tests.
        # Every key it would make is a constant of the program (CWE-321). Until #1118 refuses
        # the handle itself at compile time (CWE-489), the secret services refuse it at run time;
        # either refusal passes, a completed key schedule fails.
        reviewer = os.path.join(d, "constant-schedule.cap")
        with open(reviewer, "w") as f:
            f.write(CONSTANT_SCHEDULE)
        p = subprocess.run([capstanc, "build", "--strict", "-o", os.path.join(d, "cs.c"), api, reviewer], capture_output=True, text=True)
        out = p.stdout + p.stderr
        if p.returncode == 0:
            subprocess.run([cc] + flags + [os.path.join(d, "cs.c"), "-o", os.path.join(d, "cs"), "-lm"], check=True)
            r = subprocess.run([os.path.join(d, "cs")], capture_output=True, text=True, timeout=600)
            want = ["encapsulate refused " + TEST_HANDLE_REFUSAL, "decapsulate refused " + TEST_HANDLE_REFUSAL]
            if r.stdout.splitlines() != want:
                print("FAIL a production program made a key schedule from a known-answer handle:\n" + r.stdout[-800:])
                return 1
        elif "error[CWE-489]" not in out:
            print("FAIL the constant key schedule program was refused, but not as a test service (CWE-489):\n" + out[-800:])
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
        bad = verify(what, [x for x in lines if not x.startswith(("frame-a ", "frame-b "))], keys) or check_frames(lines)
        if bad:
            print(bad)
            return 1
    sealed = len(keys) + len(PEERS)
    print("seachest secrets (%s): %d keys derived into handles match their known answers (HKDF-SHA-256/384 root steps, "
          "HMAC-SHA-256/384 chain steps, header and message keys, a copy, five requests from one input that differ only "
          "in usage or position, all distinct); every AES key a handle makes from a secret, by any route, counts on one invocation count; the secret KEM "
          "service's key differs from the byte service's for the same ciphertext; %d refusals of usage, length, lifetime, "
          "module and the registry bound; ML-KEM-1024 into Shared secrets agrees; ECDH P-384 agreement matches pyca/cryptography with the public keys in either order; media frames are RFC 9605's; %d programs that import a secret in "
          "production, compare, order, print, read or forge one are rejected; a program file named like a Seachest file "
          "may not drop a label; a production program's key schedule from a known-answer handle is refused" % (" and ".join(w for w, _ in outputs), sealed, len(REFUSED), len(MUST_FAIL)))
    return 0


def verify(what, lines, keys):
    """None if the program's output is as expected, otherwise the failure."""
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    seen = set()
    byte_key = None
    keys = dict(keys)
    for line in lines:
        if line.startswith("agree public "):
            own = bytes.fromhex(line.split(" ")[2])
            keys.update({name: agreed_key(own, seed, length) for name, (seed, length) in PEERS.items()})
            seen.add("agree public")
            continue
        if line.startswith("label byte-key "):
            byte_key = bytes.fromhex(line.split(" ")[2])
            seen.add("label byte-key")
            continue
        if line.startswith("label-header sealed "):
            label_sealed = bytes.fromhex(line.split(" ")[2])
            seen.add("label-header")
            continue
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
    missing = [n for n in list(keys) + list(REFUSED) + ACCEPTED + FIXED + list(PEERS) + ["label byte-key", "label-header", "agree public"] if n not in seen]
    if missing:
        return "FAIL " + what + ": missing lines: " + ", ".join(missing)
    # The two handles encapsulated with the same randomness, so the KEM secret is the same;
    # had the secret service used the byte service's algorithm identifier, its Shared secret
    # would be the byte service's key, and this header key would open its sealed text.
    as_if_same = parts(hashlib.sha384, b"", byte_key, b"label-test", [("Header", 32)])[0]
    try:
        AESGCM(as_if_same).decrypt(label_sealed[:12], label_sealed[12:], b"label-header")
        return "FAIL " + what + ": the secret service's Shared secret equals the byte service's key (same algorithm identifier)"
    except Exception:
        pass
    return None


if __name__ == "__main__":
    sys.exit(main())
