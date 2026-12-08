#!/usr/bin/env python3
"""ACVP-format vector sets for what NIST's published sample sets leave out.

    local_vectors.py OUT_DIR

NIST's sample vector sets (usnistgov/ACVP-Server, gen-val/json-files) are one random draw
per algorithm, and that draw has no AES-256-GCM, no PBKDF2 with SHA2-256 or SHA2-512 and no
ephemeral-unified ECDH on P-256 or P-384, all of which Seachest registers, and no CTR_DRBG
at the nonce and personalisation-string lengths the module itself uses. This writes those
sets, in the same layout (prompt.json, expectedResults.json, internalProjection.json), from
a fixed seed, with every answer computed by pyca/cryptography (CTR_DRBG: by the
SP 800-90A algorithm written out below over pyca's AES). They are a cross-check
against a second implementation, not NIST's vectors: the authority is the ACVP server's
own sessions.
"""
import hashlib, hmac, json, os, random, sys

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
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


# CTR_DRBG with AES-256 and the derivation function, SP 800-90A Rev. 1 §10.2.1 and §10.3.2,
# written from the standard over pyca/cryptography's AES in the modes CTR_DRBG is built from
# (CBC-MAC for BCC, CBC over zero blocks for the derivation function's output chain, CTR for
# Update and Generate; no ECB). Checked
# against all 30 of NIST's AES-256 derivation-function ctrDRBG sample cases (ACVP-Server
# c719d09ba78c) when it was written.
CTR_KEYLEN, CTR_OUTLEN = 32, 16
CTR_SEEDLEN = CTR_KEYLEN + CTR_OUTLEN


def ctr_bcc(key, data):
    """BCC (SP 800-90A §10.3.3): CBC-MAC with a zero IV."""
    e = Cipher(algorithms.AES(key), modes.CBC(bytes(CTR_OUTLEN))).encryptor()
    return (e.update(data) + e.finalize())[-CTR_OUTLEN:]


def ctr_keystream(key, counter, nbytes):
    """E(key, counter), E(key, counter + 1), ... (mod 2^128): CTR mode's keystream."""
    blocks = (nbytes + CTR_OUTLEN - 1) // CTR_OUTLEN
    e = Cipher(algorithms.AES(key), modes.CTR(counter)).encryptor()
    return (e.update(bytes(CTR_OUTLEN * blocks)) + e.finalize())[:nbytes]


def ctr_df(inp, nbytes=CTR_SEEDLEN):
    s = len(inp).to_bytes(4, "big") + nbytes.to_bytes(4, "big") + inp + b"\x80"
    while len(s) % CTR_OUTLEN:
        s += b"\x00"
    k = bytes(range(CTR_KEYLEN))
    temp, i = b"", 0
    while len(temp) < CTR_KEYLEN + CTR_OUTLEN:
        temp += ctr_bcc(k, i.to_bytes(4, "big") + bytes(CTR_OUTLEN - 4) + s)
        i += 1
    # X, E(X), E(E(X)), ...: CBC over zero blocks with X as the IV.
    k, x = temp[:CTR_KEYLEN], temp[CTR_KEYLEN:CTR_KEYLEN + CTR_OUTLEN]
    blocks = (nbytes + CTR_OUTLEN - 1) // CTR_OUTLEN
    e = Cipher(algorithms.AES(k), modes.CBC(x)).encryptor()
    return (e.update(bytes(CTR_OUTLEN * blocks)) + e.finalize())[:nbytes]


class CtrDrbg:
    def __init__(self, entropy, nonce, perso):
        self.key, self.v = bytes(CTR_KEYLEN), bytes(CTR_OUTLEN)
        self.update(ctr_df(entropy + nonce + perso))

    def inc(self):
        self.v = ((int.from_bytes(self.v, "big") + 1) % (1 << 128)).to_bytes(CTR_OUTLEN, "big")

    def keystream(self, nbytes):
        """Encrypt V+1, V+2, ... (CTR mode), leaving V at the last counter used."""
        self.inc()
        out = ctr_keystream(self.key, self.v, nbytes)
        blocks = (nbytes + CTR_OUTLEN - 1) // CTR_OUTLEN
        self.v = ((int.from_bytes(self.v, "big") + blocks - 1) % (1 << 128)).to_bytes(CTR_OUTLEN, "big")
        return out

    def update(self, provided):
        temp = self.keystream(CTR_SEEDLEN)
        temp = bytes(a ^ b for a, b in zip(temp[:CTR_SEEDLEN], provided))
        self.key, self.v = temp[:CTR_KEYLEN], temp[CTR_KEYLEN:]

    def reseed(self, entropy, addl):
        self.update(ctr_df(entropy + addl))

    def generate(self, n, addl):
        if addl:
            addl = ctr_df(addl)
            self.update(addl)
        else:
            addl = bytes(CTR_SEEDLEN)
        out = self.keystream(n)
        self.update(addl)
        return out


def drbg(out):
    """CTR_DRBG (AES-256, derivation function) at the lengths Seachest's own instantiation
    uses (lib/seachest/selftest.cap, sc_seed_drbg_started): 512 bits of entropy input and of
    nonce, a personalisation string of up to 512 bits (the label plus 32 bytes of the
    operating system's randomness), no additional input. Flow as ACVP's: instantiate,
    optionally reseed, generate twice; the answer is the second output."""
    rr = random.Random(20261208)

    def rbd(n):
        return bytes(rr.getrandbits(8) for _ in range(n))

    pg, eg = [], []
    tc = 1
    tg = 0
    for pr in (False, True):
        for reseed in (False, True):
            for perso_bits in (0, 368, 472, 512):
                tg += 1
                g = {"tgId": tg, "testType": "AFT", "mode": "AES-256", "derFunc": True, "predResistance": pr,
                     "reSeed": reseed, "entropyInputLen": 512, "nonceLen": 512, "persoStringLen": perso_bits,
                     "additionalInputLen": 0, "returnedBitsLen": 1024, "tests": []}
                e = {"tgId": tg, "tests": []}
                for _ in range(3):
                    ent, nonce, perso = rbd(64), rbd(64), rbd(perso_bits // 8)
                    d = CtrDrbg(ent, nonce, perso)
                    other = []
                    if reseed:
                        re_ = rbd(64)
                        d.reseed(re_, b"")
                        other.append({"intendedUse": "reSeed", "additionalInput": "", "entropyInput": H(re_)})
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
    base = {"vsId": 900004, "algorithm": "ctrDRBG", "revision": "1.0", "isSample": True}
    write(out, "LOCAL-ctrDRBG-AES-256", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def kda_onestep(out):
    """KDA OneStep with SHA2-384 (SP 800-56C Rev. 2 §4.1, Option 1), the configuration
    seachest_kdf and key establishment use and the registration names; NIST's sample has no
    SHA2-384 one-step groups. Answers from the definition written out over hashlib. Groups:
    derived lengths of 256, 1,024 and 2,048 bits, shared secrets of 224 to 8,192 bits, and
    hybrid groups whose auxiliary secret T is appended to Z (Z' = Z || T), as the harness
    does when the fixed-info pattern does not name T."""
    rr = random.Random(202612082)

    def rbd(n):
        return bytes(rr.getrandbits(8) for _ in range(n))

    def derive(z, fixed, n):
        o, c = b"", 1
        while len(o) < n:
            o += hashlib.sha384(c.to_bytes(4, "big") + z + fixed).digest()
            c += 1
        return o[:n]

    pg, eg = [], []
    tc, tg = 1, 0
    for l_bits in (256, 1024, 2048):
        for hybrid in (False, True):
            tg += 1
            cfg = {"kdfType": "oneStep", "l": l_bits, "fixedInfoPattern": "uPartyInfo||vPartyInfo||l",
                   "fixedInfoEncoding": "concatenation", "auxFunction": "SHA2-384"}
            g = {"tgId": tg, "testType": "AFT", "kdfConfiguration": cfg, "tests": []}
            e = {"tgId": tg, "tests": []}
            for zbytes in (28, 48, 97, 1024):
                z, u, v = rbd(zbytes), rbd(16), rbd(16)
                t = rbd(32) if hybrid else b""
                fixed = u + v + l_bits.to_bytes(4, "big")
                k = {"kdfType": "oneStep", "auxFunction": "SHA2-384", "z": H(z), "l": l_bits,
                     "fixedInfoPattern": cfg["fixedInfoPattern"], "fixedInputEncoding": "concatenation"}
                if hybrid:
                    k["t"] = H(t)
                g["tests"].append({"tcId": tc, "kdfParameter": k, "fixedInfoPartyU": {"partyId": H(u)},
                                   "fixedInfoPartyV": {"partyId": H(v)}})
                e["tests"].append({"tcId": tc, "dkm": H(derive(z + t, fixed, l_bits // 8))})
                tc += 1
            pg.append(g)
            eg.append(e)
    base = {"vsId": 900005, "algorithm": "KDA", "mode": "OneStep", "revision": "Sp800-56Cr2", "isSample": True}
    write(out, "LOCAL-KDA-OneStep-SHA2-384", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def gmac(out):
    """ACVP-AES-GMAC with AES-256, the module's own 96-bit IV and a 128-bit tag (NIST's
    sample has only AES-128 with external IVs). Encryption answers are checked by the harness
    with pyca/cryptography's AES-GCM; verification cases come from it, a third of them with a
    changed tag or message."""
    rr = random.Random(202612083)

    def rbd(n):
        return bytes(rr.getrandbits(8) for _ in range(n))

    pg, eg = [], []
    tc = 1
    for tg, (direction, aad_len) in enumerate([("encrypt", 0), ("encrypt", 16), ("encrypt", 77), ("encrypt", 600),
                                              ("decrypt", 0), ("decrypt", 16), ("decrypt", 77), ("decrypt", 600)], start=1):
        g = {"tgId": tg, "testType": "AFT", "direction": direction, "keyLen": 256, "ivLen": 96,
             "ivGen": "internal" if direction == "encrypt" else "external", "ivGenMode": "8.2.2", "payloadLen": 0,
             "aadLen": aad_len * 8, "tagLen": 128, "tests": []}
        e = {"tgId": tg, "tests": []}
        for i in range(6):
            key, iv, aad = rbd(32), rbd(12), rbd(aad_len)
            tag = AESGCM(key).encrypt(iv, b"", aad)
            if direction == "encrypt":
                g["tests"].append({"tcId": tc, "key": H(key), "aad": H(aad), "pt": ""})
                e["tests"].append({"tcId": tc})
            else:
                good = i % 3 != 2
                if not good:
                    if aad and i % 2:
                        aad = bytes([aad[0] ^ 1]) + aad[1:]
                    else:
                        tag = bytes([tag[0] ^ 0x80]) + tag[1:]
                g["tests"].append({"tcId": tc, "key": H(key), "iv": H(iv), "aad": H(aad), "ct": "", "tag": H(tag)})
                e["tests"].append({"tcId": tc, "testPassed": good})
            tc += 1
        pg.append(g)
        eg.append(e)
    base = {"vsId": 900006, "algorithm": "ACVP-AES-GMAC", "revision": "1.0", "isSample": True}
    write(out, "LOCAL-AES-256-GMAC", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def rsa_sigver(out):
    """RSA SigVer (FIPS 186-5) with SHA-2 for 2048-, 3072- and 4096-bit moduli: PKCS#1 v1.5
    with SHA2-384 and SHA2-512, and PSS (MGF1, salt as long as the hash) with all three
    (NIST's sample has PKCS#1 v1.5 with SHA2-256 only, and PSS only with SHA-3 and SHAKE).
    pyca/cryptography signs; per group two signatures are good, and the others have a changed
    message, a changed signature, another key's signature, or another hash (PKCS#1) or salt
    length (PSS)."""
    from cryptography.hazmat.primitives.asymmetric import rsa, padding
    from cryptography.hazmat.primitives import hashes
    algs = {"SHA2-256": hashes.SHA256, "SHA2-384": hashes.SHA384, "SHA2-512": hashes.SHA512}
    rr = random.Random(202612084)

    def rbd(n):
        return bytes(rr.getrandbits(8) for _ in range(n))

    def sign(key, sig_type, alg, msg, salt=None):
        hh = algs[alg]()
        if sig_type == "pkcs1v1.5":
            return key.sign(msg, padding.PKCS1v15(), hh)
        return key.sign(msg, padding.PSS(mgf=padding.MGF1(hh), salt_length=hh.digest_size if salt is None else salt), hh)

    pg, eg, tg, tc = [], [], 1, 1
    for modulo in (2048, 3072, 4096):
        for sig_type, names in (("pkcs1v1.5", ("SHA2-384", "SHA2-512")), ("pss", ("SHA2-256", "SHA2-384", "SHA2-512"))):
            for alg in names:
                key = rsa.generate_private_key(public_exponent=65537, key_size=modulo)
                other = rsa.generate_private_key(public_exponent=65537, key_size=modulo)
                pn = key.public_key().public_numbers()
                hl = algs[alg]().digest_size
                g = {"tgId": tg, "sigType": sig_type, "modulo": modulo, "hashAlg": alg, "saltLen": hl if sig_type == "pss" else 0,
                     "n": "%0*X" % (modulo // 4, pn.n), "e": "%06X" % pn.e, "maskFunction": "mgf1" if sig_type == "pss" else "none",
                     "testType": "GDT", "tests": []}
                e = {"tgId": tg, "tests": []}
                for kind in ("good", "good", "message", "signature", "key", "variant"):
                    msg = rbd(128)
                    sig = sign(key, sig_type, alg, msg)
                    if kind == "message":
                        msg = bytes([msg[0] ^ 1]) + msg[1:]
                    elif kind == "signature":
                        sig = sig[:-1] + bytes([sig[-1] ^ 1])
                    elif kind == "key":
                        sig = sign(other, sig_type, alg, msg)
                    elif kind == "variant":
                        if sig_type == "pss":
                            sig = sign(key, sig_type, alg, msg, salt=0)
                        else:
                            sig = sign(key, sig_type, "SHA2-256", msg)
                    g["tests"].append({"tcId": tc, "message": H(msg), "signature": H(sig)})
                    e["tests"].append({"tcId": tc, "testPassed": kind == "good"})
                    tc += 1
                pg.append(g)
                eg.append(e)
                tg += 1
    base = {"vsId": 900007, "algorithm": "RSA", "mode": "sigVer", "revision": "FIPS186-5", "isSample": True}
    write(out, "LOCAL-RSA-SigVer-SHA2", dict(base, testGroups=pg), dict(base, testGroups=eg), dict(base, testGroups=pg))


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    gcm(argv[1])
    pbkdf(argv[1])
    kas(argv[1])
    drbg(argv[1])
    kda_onestep(argv[1])
    gmac(argv[1])
    rsa_sigver(argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
