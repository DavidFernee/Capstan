#!/usr/bin/env python3
"""ACVP-format vector sets for what NIST's published sample sets leave out.

    local_vectors.py OUT_DIR

NIST's sample vector sets (usnistgov/ACVP-Server, gen-val/json-files) are one random draw
per algorithm, and that draw has no AES-256-GCM, no PBKDF2 with SHA2-256 or SHA2-512 and no
ephemeral-unified ECDH on P-256 or P-384, all of which Seachest registers, and no HMAC_DRBG
at the nonce and personalisation-string lengths the module itself uses. This writes those
sets, in the same layout (prompt.json, expectedResults.json, internalProjection.json), from
a fixed seed, with every answer computed by pyca/cryptography (HMAC_DRBG: by the
SP 800-90A algorithm written out below over Python's hmac module). They are a cross-check
against a second implementation, not NIST's vectors: the authority is the ACVP server's
own sessions.
"""
import hashlib, hmac, json, os, random, sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

R = random.Random(20261202)


def rb(n):
    return bytes(R.getrandbits(8) for _ in range(n))


def H(b):
    return b.hex().upper()


def write(out, name, prompt, expected, projection):
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    for fname, v in (("prompt.json", prompt), ("expectedResults.json", expected), ("internalProjection.json", projection)):
        with open(os.path.join(d, fname), "w") as f:
            json.dump([{"acvVersion": "1.0"}, v], f, indent=1)


def gcm(out):
    pg, eg, ig = [], [], []
    tc = 1
    for tg, (direction, aad_len, pt_len) in enumerate([("encrypt", 0, 0), ("encrypt", 16, 32), ("encrypt", 20, 61),
                                                       ("encrypt", 90, 300), ("decrypt", 0, 0), ("decrypt", 16, 32),
                                                       ("decrypt", 33, 77), ("decrypt", 90, 300)], start=1):
        g = {"tgId": tg, "testType": "AFT", "direction": direction, "keyLen": 256, "ivLen": 96, "ivGen":
             "internal" if direction == "encrypt" else "external", "ivGenMode": "8.2.2", "payloadLen": pt_len * 8,
             "aadLen": aad_len * 8, "tagLen": 128, "tests": []}
        e = {"tgId": tg, "tests": []}
        for i in range(8):
            key, iv, aad, pt = rb(32), rb(12), rb(aad_len), rb(pt_len)
            sealed = AESGCM(key).encrypt(iv, pt, aad)
            ct, tag = sealed[:-16], sealed[-16:]
            if direction == "encrypt":
                g["tests"].append({"tcId": tc, "key": H(key), "aad": H(aad), "pt": H(pt)})
                e["tests"].append({"tcId": tc})
            else:
                bad = i % 3 == 2
                if bad:
                    # A changed tag, a changed ciphertext byte or a changed AAD byte.
                    which = i % 9
                    if which == 2 or not ct:
                        tag = bytes([tag[0] ^ 0x80]) + tag[1:]
                    elif which == 5:
                        ct = bytes([ct[0] ^ 1]) + ct[1:]
                    else:
                        aad = bytes([aad[0] ^ 1]) + aad[1:] if aad else aad
                        tag = tag if aad else bytes([tag[0] ^ 1]) + tag[1:]
                g["tests"].append({"tcId": tc, "key": H(key), "iv": H(iv), "aad": H(aad), "ct": H(ct), "tag": H(tag)})
                try:
                    got = AESGCM(key).decrypt(iv, ct + tag, aad)
                    e["tests"].append({"tcId": tc, "pt": H(got)})
                except InvalidTag:
                    e["tests"].append({"tcId": tc, "testPassed": False})
            tc += 1
        pg.append(g)
        eg.append(e)
    base = {"vsId": 900001, "algorithm": "ACVP-AES-GCM", "revision": "1.0", "isSample": True}
    write(out, "LOCAL-AES-256-GCM", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def pbkdf(out):
    pg, eg = [], []
    tc = 1
    algs = {"SHA2-256": hashes.SHA256, "SHA2-512": hashes.SHA512}
    for tg, name in enumerate(algs, start=1):
        g = {"tgId": tg, "testType": "AFT", "hmacAlg": name, "tests": []}
        e = {"tgId": tg, "tests": []}
        for i in range(6):
            key_len = R.choice([16, 32, 48, 64, 112])
            pw = "".join(R.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(R.randint(8, 64)))
            salt = rb(R.choice([16, 24, 32, 64]))
            iters = R.choice([1000, 1001, 1500, 2048])
            dk = PBKDF2HMAC(algorithm=algs[name](), length=key_len, salt=salt, iterations=iters).derive(pw.encode())
            g["tests"].append({"tcId": tc, "keyLen": key_len * 8, "salt": H(salt), "password": pw, "iterationCount": iters})
            e["tests"].append({"tcId": tc, "derivedKey": H(dk)})
            tc += 1
        pg.append(g)
        eg.append(e)
    base = {"vsId": 900002, "algorithm": "PBKDF", "revision": "1.0", "isSample": True}
    write(out, "LOCAL-PBKDF-SHA2", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def kas(out):
    """One-Pass DH (C(1e, 1s), SP 800-56A r3 §6.2.2.2), Seachest's ephemeral-static key
    establishment: the initiator has only an ephemeral key, the responder only a static one."""
    pg, eg, ig = [], [], []
    tc = 1
    tg = 0
    curves = {"P-256": (ec.SECP256R1(), 32), "P-384": (ec.SECP384R1(), 48)}
    for cname, (curve, n) in curves.items():
        for role in ("initiator", "responder"):
            own = "ephemeral" if role == "initiator" else "static"
            peer = "static" if role == "initiator" else "ephemeral"
            for ttype in ("AFT", "VAL"):
                tg += 1
                head = {"tgId": tg, "testType": ttype, "domainParameterGenerationMode": cname, "scheme": "onePassDh",
                        "kasRole": role, "hashFunctionZ": "none"}
                g, i_g = dict(head, tests=[]), dict(head, tests=[])
                e = {"tgId": tg, "tests": []}
                for i in range(6):
                    server = ec.derive_private_key(R.randrange(1, 1 << (8 * n - 1)), curve)
                    sp = server.public_key().public_numbers()
                    t = {"tcId": tc, peer + "PublicServerX": H(sp.x.to_bytes(n, "big")), peer + "PublicServerY": H(sp.y.to_bytes(n, "big"))}
                    it = dict(t, **{peer + "PrivateServer": H(server.private_numbers().private_value.to_bytes(n, "big"))})
                    if ttype == "AFT":
                        e["tests"].append({"tcId": tc})
                    else:
                        iut = ec.derive_private_key(R.randrange(1, 1 << (8 * n - 1)), curve)
                        ip = iut.public_key().public_numbers()
                        z = iut.exchange(ec.ECDH(), server.public_key())
                        good = i % 3 != 1
                        if not good:
                            z = bytes([z[0] ^ 1]) + z[1:]
                        t.update({own + "PrivateIut": H(iut.private_numbers().private_value.to_bytes(n, "big")),
                                  own + "PublicIutX": H(ip.x.to_bytes(n, "big")), own + "PublicIutY": H(ip.y.to_bytes(n, "big")),
                                  "z": H(z)})
                        it.update(t)
                        e["tests"].append({"tcId": tc, "testPassed": good})
                    g["tests"].append(t)
                    i_g["tests"].append(it)
                    tc += 1
                pg.append(g)
                eg.append(e)
                ig.append(i_g)
    base = {"vsId": 900003, "algorithm": "KAS-ECC", "mode": "SSC", "revision": "Sp800-56Ar3", "isSample": True}
    write(out, "LOCAL-KAS-ECC-SSC-P256-P384", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=ig))


class HmacDrbg:
    """HMAC_DRBG with SHA-512, SP 800-90A Rev. 1 §10.1.2, written from the standard (no
    derivation function; reseed counter not enforced, since a test never reaches it)."""

    def __init__(self, entropy, nonce, perso):
        self.k, self.v = b"\x00" * 64, b"\x01" * 64
        self.update(entropy + nonce + perso)

    def mac(self, key, data):
        return hmac.new(key, data, hashlib.sha512).digest()

    def update(self, data):
        self.k = self.mac(self.k, self.v + b"\x00" + data)
        self.v = self.mac(self.k, self.v)
        if data:
            self.k = self.mac(self.k, self.v + b"\x01" + data)
            self.v = self.mac(self.k, self.v)

    def reseed(self, entropy, addl):
        self.update(entropy + addl)

    def generate(self, n, addl):
        if addl:
            self.update(addl)
        out = b""
        while len(out) < n:
            self.v = self.mac(self.k, self.v)
            out += self.v
        self.update(addl)
        return out[:n]


def drbg(out):
    """HMAC_DRBG (SHA-512) at the lengths Seachest's own instantiation uses
    (lib/seachest/selftest.cap, sc_seed_drbg_started): 512 bits of entropy input and of
    nonce, a personalisation string of up to 512 bits (the label plus 32 bytes of the
    operating system's randomness), no additional input. Flow as ACVP's: instantiate,
    optionally reseed, generate twice; the answer is the second output."""
    rr = random.Random(20261203)

    def rbd(n):
        return bytes(rr.getrandbits(8) for _ in range(n))

    pg, eg = [], []
    tc = 1
    tg = 0
    for pr in (False, True):
        for reseed in (False, True):
            for perso_bits in (0, 368, 472, 512):
                tg += 1
                g = {"tgId": tg, "testType": "AFT", "mode": "SHA2-512", "derFunc": False, "predResistance": pr,
                     "reSeed": reseed, "entropyInputLen": 512, "nonceLen": 512, "persoStringLen": perso_bits,
                     "additionalInputLen": 0, "returnedBitsLen": 1024, "tests": []}
                e = {"tgId": tg, "tests": []}
                for _ in range(3):
                    ent, nonce, perso = rbd(64), rbd(64), rbd(perso_bits // 8)
                    d = HmacDrbg(ent, nonce, perso)
                    other = []
                    if reseed:
                        re = rbd(64)
                        d.reseed(re, b"")
                        other.append({"intendedUse": "reSeed", "additionalInput": "", "entropyInput": H(re)})
                    for _ in range(2):
                        pe = rbd(64) if pr else b""
                        if pr:
                            d.reseed(pe, b"")
                        bits = d.generate(128, b"")
                        other.append({"intendedUse": "generate", "additionalInput": "", "entropyInput": H(pe)})
                    g["tests"].append({"tcId": tc, "entropyInput": H(ent), "nonce": H(nonce), "persoString": H(perso),
                                       "otherInput": other})
                    e["tests"].append({"tcId": tc, "returnedBits": H(bits)})
                    tc += 1
                pg.append(g)
                eg.append(e)
    base = {"vsId": 900004, "algorithm": "hmacDRBG", "revision": "1.0", "isSample": True}
    write(out, "LOCAL-hmacDRBG-SHA2-512", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    gcm(argv[1])
    pbkdf(argv[1])
    kas(argv[1])
    drbg(argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
