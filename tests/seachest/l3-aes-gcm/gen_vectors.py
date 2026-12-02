#!/usr/bin/env python3
"""Download, trim and cross-check the AES-256 and AES-256-GCM vectors under vectors/.

    gen_vectors.py [ACVP_COMMIT]

Needs network and Python's `cryptography` package; check.py needs neither. Writes:

- vectors/acvp-aes-ecb-256.json: every 256-bit-key test group of NIST ACVP-Server's
  ACVP-AES-ECB-1.0 internalProjection.json: AFT encrypt and decrypt (a decrypt case is
  checked by enciphering its plaintext, since Seachest has no inverse cipher) and the
  encrypt Monte Carlo test (100 outer iterations). The decrypt MCT needs the inverse cipher
  and is left out.
- vectors/cavp-gcm-256.json: ACVP-AES-GCM-1.0's internalProjection.json has no 256-bit-key
  group (it has four AES-128 groups), so the GCM vectors are NIST CAVP's gcmtestvectors
  (CAVS 14.0, gcmEncryptExtIV256.rsp and gcmDecrypt256.rsp): every section with IVlen 96 and
  Taglen 128 (25 sections of 15 cases each, encrypt and decrypt, the decrypt cases
  including those whose tag must fail). csrc.nist.gov is not reachable from the machine
  that generated these, so the .rsp files are read from the byte-identical copy in pyca's
  cryptography repository (vectors/cryptography_vectors/ciphers/AES/GCM/).
- vectors/gcm-spec-and-crosscheck.json: test cases 13-16 (AES-256) of McGrew and Viega,
  "The Galois/Counter Mode of Operation (GCM)", revised 2005, and seal results from the
  `cryptography` package for lengths 0..80 and a few longer ones (inputs from a fixed seed),
  which exercise four-block CTR batches and partial last blocks beyond CAVP's 51 bytes.

NIST's ACVP and CAVP vectors are works of the U.S. Government. Every vector is also
recomputed with the `cryptography` package here, and generation stops on any mismatch.
"""
import hashlib, json, os, random, sys, urllib.request

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "vectors")
ACVP = "https://raw.githubusercontent.com/usnistgov/ACVP-Server/{commit}/gen-val/json-files/ACVP-AES-ECB-1.0/internalProjection.json"
CAVP = "https://raw.githubusercontent.com/pyca/cryptography/{commit}/vectors/cryptography_vectors/ciphers/AES/GCM/{name}"
ACVP_COMMIT = sys.argv[1] if len(sys.argv) > 1 else "c719d09ba78c58c8a2083f0967c23fafb2e088bc"  # master, 2026-12-01
PYCA_COMMIT = "c7eee4a82e8aaa7d835b894b3e0122d154a4254b"  # main, 2026-12-02


def fetch(url):
    with urllib.request.urlopen(url) as r:
        return r.read()


def aes(key, block):
    # The AES block function E_k(block), the reference for the ACVP single-block vectors:
    # the first CTR keystream block with initial counter `block`, applied to zeros.
    e = Cipher(algorithms.AES(key), modes.CTR(block)).encryptor()
    return e.update(bytes(16)) + e.finalize()


def ecb():
    raw = fetch(ACVP.format(commit=ACVP_COMMIT))
    d = json.loads(raw)
    aft, mct = [], []
    for g in d["testGroups"]:
        if g["keyLen"] != 256:
            continue
        for t in g["tests"]:
            if g["testType"] == "AFT":
                assert aes(bytes.fromhex(t["key"]), bytes.fromhex(t["pt"])) == bytes.fromhex(t["ct"])
                aft.append([g["tgId"], t["tcId"], g["direction"], t["key"].lower(), t["pt"].lower(), t["ct"].lower()])
            elif g["direction"] == "encrypt":
                key, pt = bytes.fromhex(t["key"]), bytes.fromhex(t["pt"])
                res = []
                for r in t["resultsArray"]:
                    assert (key.hex(), pt.hex()) == (r["key"].lower(), r["pt"].lower())
                    prev = None
                    for _ in range(1000):
                        prev, pt = pt, aes(key, pt)
                    assert pt.hex() == r["ct"].lower()
                    key = bytes(a ^ b for a, b in zip(key, prev + pt))
                    res.append([r["key"].lower(), r["pt"].lower(), r["ct"].lower()])
                mct.append({"tgId": g["tgId"], "tcId": t["tcId"], "key": t["key"].lower(), "pt": t["pt"].lower(), "results": res})
    return {"source": ACVP.format(commit=ACVP_COMMIT), "sha256": hashlib.sha256(raw).hexdigest(),
            "selection": "keyLen 256: AFT encrypt and decrypt, MCT encrypt", "aft": aft, "mct": mct}


def rsp(name):
    raw = fetch(CAVP.format(commit=PYCA_COMMIT, name=name))
    sections, head, case = [], {}, None
    for line in raw.decode().splitlines():
        line = line.strip()
        if line.startswith("["):
            k, v = line[1:-1].split(" = ")
            if k == "Keylen":
                head = {}
            head[k] = int(v)
        elif line.startswith("Count = "):
            case = {"head": dict(head)}
            sections.append(case)
        elif line == "FAIL":
            case["FAIL"] = True
        elif " = " in line or line.endswith(" ="):
            k, _, v = line.partition(" =")
            case[k] = v.strip()
    keep = [c for c in sections if c["head"]["Keylen"] == 256 and c["head"]["IVlen"] == 96 and c["head"]["Taglen"] == 128]
    return keep, hashlib.sha256(raw).hexdigest()


def gcm():
    enc, enc_sha = rsp("gcmEncryptExtIV256.rsp")
    dec, dec_sha = rsp("gcmDecrypt256.rsp")
    e_out, d_out = [], []
    for c in enc:
        k, iv, pt, aad = (bytes.fromhex(c[x]) for x in ("Key", "IV", "PT", "AAD"))
        assert AESGCM(k).encrypt(iv, pt, aad) == bytes.fromhex(c["CT"] + c["Tag"])
        e_out.append([c["Key"], c["IV"], c["AAD"], c["PT"], c["CT"] + c["Tag"]])
    for c in dec:
        k, iv, ct, aad, tag = (bytes.fromhex(c[x]) for x in ("Key", "IV", "CT", "AAD", "Tag"))
        try:
            pt = AESGCM(k).decrypt(iv, ct + tag, aad).hex()
        except InvalidTag:
            pt = None
        assert pt == (None if c.get("FAIL") else c["PT"])
        d_out.append([c["Key"], c["IV"], c["AAD"], c["CT"] + c["Tag"], pt])
    assert len(e_out) == 375 and len(d_out) == 375
    return {"source": [CAVP.format(commit=PYCA_COMMIT, name=n) for n in ("gcmEncryptExtIV256.rsp", "gcmDecrypt256.rsp")],
            "sha256": [enc_sha, dec_sha], "selection": "Keylen 256, IVlen 96, Taglen 128 (CAVS 14.0)",
            "encrypt": e_out, "decrypt": d_out}


# McGrew-Viega test cases 13-16: key, iv, aad, plaintext, ciphertext || tag.
K15 = "feffe9928665731c6d6a8f9467308308feffe9928665731c6d6a8f9467308308"
P15 = ("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a72"
       "1c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b391aafd255")
C15 = ("522dc1f099567d07f47f37a32a84427d643a8cdcbfe5c0c97598a2bd2555d1aa"
       "8cb08e48590dbb3da7b08b1056828838c5f61e6393ba7a0abcc9f662898015ad")
SPEC = [
    ["13", "00" * 32, "00" * 12, "", "", "530f8afbc74536b9a963b4f1c4cb738b"],
    ["14", "00" * 32, "00" * 12, "", "00" * 16, "cea7403d4d606b6e074ec5d3baf39d18" + "d0d1c8a799996bf0265b98b5d48ab919"],
    ["15", K15, "cafebabefacedbaddecaf888", "", P15, C15 + "b094dac5d93471bdec1a502270e3cc6c"],
    ["16", K15, "cafebabefacedbaddecaf888", "feedfacedeadbeeffeedfacedeadbeefabaddad2", P15[:120], C15[:120] + "76fc6ece0f4e1768cddf8853bb2d551b"],
]


def spec_and_crosscheck():
    for name, k, iv, aad, pt, sealed in SPEC:
        assert AESGCM(bytes.fromhex(k)).encrypt(bytes.fromhex(iv), bytes.fromhex(pt), bytes.fromhex(aad)).hex() == sealed, name
    rng = random.Random(20261202)
    cross = []
    for n in list(range(0, 81)) + [127, 128, 129, 255, 256, 1000, 4097]:
        k, iv = rng.randbytes(32), rng.randbytes(12)
        aad, pt = rng.randbytes(rng.choice([0, 1, 15, 16, 17, 33, n])), rng.randbytes(n)
        cross.append([k.hex(), iv.hex(), aad.hex(), pt.hex(), AESGCM(k).encrypt(iv, pt, aad).hex()])
    return {"spec": SPEC, "spec_source": "McGrew and Viega, The Galois/Counter Mode of Operation (GCM), revised 2005, test cases 13-16",
            "crosscheck": cross, "crosscheck_source": "Python cryptography AESGCM, random.Random(20261202)"}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, data in (("acvp-aes-ecb-256.json", ecb()), ("cavp-gcm-256.json", gcm()),
                       ("gcm-spec-and-crosscheck.json", spec_and_crosscheck())):
        with open(os.path.join(OUT, name), "w") as f:
            json.dump(data, f, separators=(",", ":"))
            f.write("\n")
        print(name, os.path.getsize(os.path.join(OUT, name)))


if __name__ == "__main__":
    main()
