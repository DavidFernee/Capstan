#!/usr/bin/env python3
"""Aldis core library (lib/aldis/): known answers and the test programs.

    check.py [CAPSTAN]          CAPSTAN defaults to bin/capstan-test (the test toolchain)

1. Recomputes every KAT_ constant in tests/aldis/*_kat.cap from an independent model: the
   typed encoding, transcript, signed-record message and key schedule written again here in
   Python over hashlib and hmac (and pyca/cryptography's AES-GCM for P8's media), never through Seachest. A constant that differs fails.
2. Builds and runs each test program with `capstan-test test --strict --seachest-tests` against
   lib/seachest/api.cap, all of lib/aldis/ and tests/aldis/secrets_help.cap.
"""
import concurrent.futures, glob, hashlib, hmac, importlib.util, os, re, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))

# --- The independent model ---------------------------------------------------------------------

T_LABEL, T_ABSENT, T_IDENTITY, T_KEY_IDS = 0x01, 0x02, 0x03, 0x06
T_KEY_ID, T_EXPIRY, T_FP = 0x10, 0x11, 0x12
T_SPK_ID, T_OPK_ID, T_PQOPK_ID, T_PQLR_ID, T_IKDH_ID, T_IKKEM_ID = 0x14, 0x15, 0x16, 0x17, 0x18, 0x19
T_IK_SIG, T_IK_DH, T_IK_KEM, T_SPK, T_OPK, T_PQOPK, T_PQLR, T_EK, T_CT = range(0x20, 0x29)
KEY_LEN = {T_IK_SIG: 2688, T_IK_DH: 96, T_SPK: 96, T_OPK: 96, T_EK: 96, T_IK_KEM: 1568, T_PQOPK: 1568, T_PQLR: 1568, T_CT: 1568}
SIG_LEN = 4723


def pat(n, v):
    return bytes((v + 7 * i) & 0xFF for i in range(n))


def enc(tag, b):
    return bytes([tag]) + len(b).to_bytes(4, "big") + b


def u64(n):
    return n.to_bytes(8, "big")


def hkdf384(salt, ikm, info, length):
    prk = hmac.new(salt, ikm, hashlib.sha384).digest()
    out, t, i = b"", b"", 1
    while len(out) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha384).digest()
        out, i = out + t, i + 1
    return out[:length]


# Seachest binds what each derived secret is for into its derivation (lib/seachest/api.cap,
# seachest_part_info): after the caller's info, a label, the usage's code, the length and the
# position. These are the codes.
USE_ROOT, USE_CHAIN, USE_HEADER, USE_MESSAGE, USE_AES_KEY, USE_MEDIA = 1, 2, 3, 4, 6, 7


def part(info, code, length, index):
    return info + b"Seachest secret v1" + bytes([code]) + length.to_bytes(2, "big") + bytes([index])


def secrets(salt, ikm, info, parts):
    return [hkdf384(salt, ikm, part(info, code, length, i), length) for i, (code, length) in enumerate(parts)]


def step(ck, first, label, code):
    return hmac.new(ck, part(bytes([first]) + label, code, 48, 0), hashlib.sha384).digest()


def message_key(mk):
    return hkdf384(bytes(48), mk, part(b"Aldis-v1-P5-AEAD", USE_AES_KEY, 32, 0), 32)


def header_key(sk, label):
    return secrets(bytes(48), sk, label, [(USE_HEADER, 32)])[0]


# The AES-256 key each secret leads to (probe, in tests/aldis/secrets_help.cap): the tests cannot see
# a secret's bytes, so they compare these.
def probe_root(sk):
    return header_key(sk, b"probe").hex()


def probe_chain(ck):
    return message_key(step(ck, 1, b"Aldis-v1-P5-MK", USE_MESSAGE)).hex()


def rec(role, ident, v):
    return {"role": role, "id": ident, "key": pat(KEY_LEN[role], v)}


def identity(base):
    return {"sig": pat(KEY_LEN[T_IK_SIG], base), "dh": rec(T_IK_DH, base + 1, base + 2), "kem": rec(T_IK_KEM, base + 3, base + 4)}


def t_identity(i):
    return enc(T_IDENTITY, enc(T_IK_SIG, i["sig"]) + enc(T_IK_DH, i["dh"]["key"]) + enc(T_IK_KEM, i["kem"]["key"]))


def transcript(with_opk, pq_role):
    a, b = identity(10), identity(20)
    spk, opk, pq = rec(T_SPK, 101, 40), rec(T_OPK, 102, 50) if with_opk else None, rec(pq_role, 103, 60)
    t = enc(T_LABEL, b"Aldis-v1-P4") + t_identity(a) + t_identity(b) + enc(T_SPK, spk["key"])
    t += enc(T_OPK, opk["key"]) if opk else enc(T_ABSENT, b"")
    t += enc(pq_role, pq["key"]) + enc(T_EK, pat(96, 70)) + enc(T_CT, pat(1568, 80))
    ids = enc(T_IKDH_ID, u64(a["dh"]["id"])) + enc(T_IKKEM_ID, u64(a["kem"]["id"]))
    ids += enc(T_IKDH_ID, u64(b["dh"]["id"])) + enc(T_IKKEM_ID, u64(b["kem"]["id"])) + enc(T_SPK_ID, u64(spk["id"]))
    ids += enc(T_OPK_ID, u64(opk["id"])) if opk else enc(T_ABSENT, b"")
    ids += enc(T_PQLR_ID if pq_role == T_PQLR else T_PQOPK_ID, u64(pq["id"]))
    return t + enc(T_KEY_IDS, ids)


def record_message(fp, role, ident, expiry, key):
    return enc(T_LABEL, b"Aldis-v1-P4-prekey") + enc(T_FP, fp) + enc(T_KEY_ID, u64(ident)) + enc(T_EXPIRY, u64(expiry)) + enc(role, key)


def chain(ck, n):
    mks = []
    for _ in range(n):
        mks.append(step(ck, 1, b"Aldis-v1-P5-MK", USE_MESSAGE))
        ck = step(ck, 2, b"Aldis-v1-P5-CK", USE_CHAIN)
    return mks, ck


T_PN, T_N, T_KEM_TARGET, T_RATCHET_PUB, T_RATCHET_CT, T_RATCHET_EK = 0x1A, 0x1B, 0x1C, 0x29, 0x2A, 0x2B


def p5_header(dh, pn, n, target, ct, ek):
    return (enc(T_LABEL, b"Aldis-v1-P5") + enc(T_RATCHET_PUB, dh) + enc(T_PN, u64(pn)) + enc(T_N, u64(n))
            + enc(T_KEM_TARGET, target) + enc(T_RATCHET_CT, ct) + enc(T_RATCHET_EK, ek))


def seachest_model():
    """tests/seachest/secrets/check.py, whose model of media frames is checked against RFC 9605."""
    spec = importlib.util.spec_from_file_location("seachest_secrets", os.path.join(ROOT, "tests", "seachest", "secrets", "check.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def p8_frames():
    """One packet from the caller and one from the callee, under the keys of a call whose secrets,
    Offer and Accept are patterns. The key id and the number are this model's choice."""
    dh, ss, xk, offer, accept = pat(48, 20), pat(32, 21), pat(48, 22), pat(300, 23), pat(200, 24)
    info = b"Aldis-v1-P8-call" + hashlib.sha384(offer + accept).digest()
    keys = secrets(bytes(48), dh + ss + xk, info, [(USE_MEDIA, 48), (USE_MEDIA, 48)])
    sframe = seachest_model().frame
    metadata = enc(T_LABEL, b"Aldis-v1-P8-media")
    return ((b"\x01" + sframe(keys[0], 0x4142434445464748, 0, metadata + b"\x01", b"caller's voice")).hex(),
            (b"\x02" + sframe(keys[1], 0x5152535455565758, 9, metadata + b"\x02", b"callee's picture")).hex())


def expected():
    caller, callee = p8_frames()
    d = [pat(48, v) for v in (1, 2, 3, 4)]
    ss, th = pat(32, 5), pat(48, 6)
    mks, ck3 = chain(pat(48, 9), 3)
    _, ck1 = chain(pat(48, 9), 1)
    sk = lambda ikm: secrets(bytes(48), ikm, b"Aldis-v1-P4-SK" + th, [(USE_ROOT, 48)])[0]
    root = lambda ikm: secrets(pat(48, 1), ikm, b"Aldis-v1-P5-RK", [(USE_ROOT, 48), (USE_CHAIN, 48), (USE_HEADER, 32)])
    plain, epoch = root(pat(48, 2)), root(pat(48, 2) + pat(32, 3))
    return {
        "KAT_ENC": enc(42, bytes([10, 17, 24])).hex(),
        "KAT_P4_SK_OPK": probe_root(sk(b"".join(d) + ss)),
        "KAT_P4_SK_NO_OPK": probe_root(sk(b"".join(d[:3]) + ss)),
        "KAT_P5_MK": message_key(mks[0]).hex(),
        "KAT_P5_MK3": message_key(mks[2]).hex(),
        "KAT_P5_CK1": probe_chain(ck1),
        "KAT_P5_CK3": probe_chain(ck3),
        "KAT_TRANSCRIPT_OPK": hashlib.sha384(transcript(True, T_PQOPK)).hexdigest(),
        "KAT_TRANSCRIPT_NO_OPK": hashlib.sha384(transcript(False, T_PQLR)).hexdigest(),
        "KAT_P5_ROOT_RK": probe_root(plain[0]),
        "KAT_P5_ROOT_CK": probe_chain(plain[1]),
        "KAT_P5_ROOT_NHK": plain[2].hex(),
        "KAT_P5_ROOT_PQ_RK": probe_root(epoch[0]),
        "KAT_P5_ROOT_PQ_CK": probe_chain(epoch[1]),
        "KAT_P5_ROOT_PQ_NHK": epoch[2].hex(),
        "KAT_P5_MESSAGE_KEY": message_key(pat(48, 4)).hex(),
        "KAT_P5_HKA": header_key(pat(48, 5), b"Aldis-v1-P5-HKA").hex(),
        "KAT_P5_NHKB": header_key(pat(48, 5), b"Aldis-v1-P5-NHKB").hex(),
        "KAT_P5_KEM_TARGET": hashlib.sha384(enc(T_IK_KEM, pat(1568, 6))).hexdigest(),
        "KAT_P5_HEADER": hashlib.sha384(p5_header(pat(96, 10), 3, 1000, pat(48, 7), pat(1568, 8), pat(1568, 9))).hexdigest(),
        "KAT_P8_CALLER": caller,
        "KAT_P8_CALLEE": callee,
        "KAT_RECORD_MESSAGE": hashlib.sha384(record_message(pat(48, 90), T_SPK, 7, 1900000000, pat(96, 91))).hexdigest(),
    }


# --- Checks --------------------------------------------------------------------------------------

def check_kats(model):
    found, bad = 0, []
    for path in sorted(glob.glob(os.path.join(HERE, "*_kat.cap"))):
        for name, value in re.findall(r'^const string (KAT_[A-Z0-9_]+) = "([0-9a-f]*)";$', open(path).read(), re.M):
            found += 1
            want = model.get(name)
            if want is None:
                bad.append("%s: %s has no independent value in check.py" % (os.path.basename(path), name))
            elif want != value:
                bad.append("%s: %s is %s, the independent model gives %s" % (os.path.basename(path), name, value or '""', want))
    return found, bad


LIB = ["bytes", "encoding", "schedule", "agree", "validate", "prekeys", "contact_state", "invitation", "handshake", "ratchet", "contacts", "call_state", "call"]
PROGRAMS = ["p1_contacts.cap", "p4_agree.cap", "p4_kat.cap", "p4_handshake.cap", "p5_kat.cap", "p5_ratchet.cap", "p8_kat.cap", "p8_call.cap", "call_state_tests.cap"]


def run_program(capstan, prog):
    """(tests passed, None) or (0, why)."""
    files = [os.path.join(ROOT, "lib", "seachest", "api.cap")] + [os.path.join(ROOT, "lib", "aldis", f + ".cap") for f in LIB]
    files += [os.path.join(HERE, "secrets_help.cap"), os.path.join(HERE, prog)]
    # The test toolchain, with --seachest-tests: each program opens Seachest's known-answer-test
    # handle, a test service that only Seachest's pinned tests (these among them) may call.
    p = subprocess.run([capstan, "test", "--strict", "--seachest-tests"] + files, capture_output=True, text=True, timeout=1800)
    out = p.stdout + p.stderr
    m = re.search(r"(\d+) test\(s\), (\d+) failed", out)
    if p.returncode != 0 or not m or m.group(2) != "0":
        return 0, "%s:\n%s" % (prog, out[-3000:])
    return int(m.group(1)), None


def run_programs(capstan):
    with concurrent.futures.ThreadPoolExecutor(max_workers=os.cpu_count() or 1) as pool:
        done = list(pool.map(lambda prog: run_program(capstan, prog), PROGRAMS))
    return sum(n for n, _ in done), [why for _, why in done if why]


def main():
    capstan = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bin", "capstan-test")
    model = expected()
    found, bad = check_kats(model)
    if bad:
        print("FAIL aldis known answers:\n  " + "\n  ".join(bad))
        return 1
    total, failures = run_programs(capstan)
    if failures:
        print("FAIL aldis tests:\n" + "\n".join(failures))
        return 1
    print("aldis: %d known answers agree with an independent Python model; %d tests pass in %d programs" % (found, total, len(PROGRAMS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
