#!/usr/bin/env python3
"""Download and trim the known-answer vectors for stage L1b (SHA-384, SHA-512, HMAC,
HKDF, PBKDF2) into vectors/*.json, which check.py reads. Run by hand, with network:

    python3 -I tests/seachest/l1b-sha2-hmac-kdf/gen_vectors.py [ACVP-SERVER-REF]

Sources (all U.S. Government works or IETF test vectors):
- NIST ACVP-Server gen-val/json-files/<ALG>/internalProjection.json, at the commit
  below: SHA2-384, SHA2-512, HMAC-SHA2-256/384/512, KDA-HKDF-Sp800-56Cr2.
- RFC 4231 (HMAC-SHA-256/384/512) and RFC 5869 appendix A.1-A.3 (HKDF-SHA-256), as
  transcribed by pyca/cryptography's test-vector files (raw.githubusercontent.com; the
  RFC editor's site is not reachable from the build machines). pyca leaves out RFC
  4231 test case 5 (truncation); ACVP's HMAC vectors truncate to 80..160 bits instead.
- RFC 7914 §11, the two PBKDF2-HMAC-SHA-256 vectors, written out below.
- ACVP's PBKDF file covers only HMAC-SHA2-224, which Seachest does not offer, so the
  PBKDF2-HMAC-SHA-256/512 vectors with approved bounds (salt >= 16 bytes) are
  generated here from a fixed seed and computed with hashlib.

Every vector is cross-checked here against Python's hashlib/hmac and the
`cryptography` package, so a transcription or trimming mistake fails now rather than
in CI. check.py has no network and uses only the committed files.

Trimming (to keep the files small): SHA-384 keeps the AFT messages that are whole bytes
(ACVP also tests bit lengths, which Seachest does not accept) up to 16,384 bits plus the
four longest; SHA-512 keeps every eighth AFT message; HMAC keeps 25 of the 75 cases in
every group; HKDF keeps, for each SHA2-256/384/512 configuration, the six cases with
the smallest inputs and, for VAL, the two smallest that must fail. The Monte Carlo tests
are kept whole. The large-data tests (LDT, 8-16 GiB) are left out.
"""
import hashlib, hmac, json, os, random, sys, urllib.request

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

REF = sys.argv[1] if len(sys.argv) > 1 else "c719d09ba78c58c8a2083f0967c23fafb2e088bc"
FETCHED = "2026-12-02"
ACVP = "https://raw.githubusercontent.com/usnistgov/ACVP-Server/" + REF + "/gen-val/json-files/{}/internalProjection.json"
PYCA = "https://raw.githubusercontent.com/pyca/cryptography/main/vectors/cryptography_vectors/{}"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors")
HASH = {256: hashlib.sha256, 384: hashlib.sha384, 512: hashlib.sha512}
CHASH = {256: hashes.SHA256, 384: hashes.SHA384, 512: hashes.SHA512}
ALG = {"SHA2-256": 256, "SHA2-384": 384, "SHA2-512": 512}


def fetch(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return r.read()


def acvp(name):
    return json.loads(fetch(ACVP.format(name)))


def source(name):
    return {"url": ACVP.format(name), "acvp_server_commit": REF, "fetched": FETCHED}


def save(name, obj):
    with open(os.path.join(OUT, name), "w") as f:
        json.dump(obj, f, separators=(",", ":"))
        f.write("\n")


def check(cond, what):
    if not cond:
        raise SystemExit("cross-check failed: " + what)


def sha_mct(alg, seed, alternate, init_len):
    """ACVP SHA-2 Monte Carlo (standard and alternate), with hashlib."""
    out = []
    for _ in range(100):
        a = b = c = seed
        for _ in range(1000):
            msg = a + b + c
            if alternate:
                msg = msg[:init_len] if len(msg) >= init_len else msg + bytes(init_len - len(msg))
            md = HASH[alg](msg).digest()
            a, b, c = b, c, md
        out.append(md)
        seed = md
    return out


def sha2():
    doc = {"sources": [], "aft": [], "mct": []}
    for name, alg in (("SHA2-384-1.0", 384), ("SHA2-512-1.0", 512)):
        d = acvp(name)
        doc["sources"].append(source(name))
        for g in d["testGroups"]:
            if g["testType"] == "AFT":
                ts = [t for t in g["tests"] if t["len"] % 8 == 0]
                if alg == 384:
                    ts = [t for t in ts if t["len"] <= 16384] + sorted(ts, key=lambda t: t["len"])[-4:]
                else:
                    ts = ts[::8]
                for t in ts:
                    msg = bytes.fromhex(t["msg"])[: t["len"] // 8]
                    check(HASH[alg](msg).hexdigest() == t["md"].lower(), f"{name} tc {t['tcId']}")
                    doc["aft"].append([alg, t["tcId"], msg.hex(), t["md"].lower()])
            elif g["testType"] == "MCT":
                t = g["tests"][0]
                alternate = g["mctVersion"] == "alternate"
                seed = bytes.fromhex(t["msg"])
                mds = [r["md"].lower() for r in t["resultsArray"]]
                check([m.hex() for m in sha_mct(alg, seed, alternate, t["len"] // 8)] == mds, name + " MCT")
                doc["mct"].append([alg, t["tcId"], int(alternate), t["len"] // 8, seed.hex(), mds])
    save("sha2.json", doc)
    return len(doc["aft"]), len(doc["mct"])


def pyca_blocks(path):
    """KEY = VALUE records; a key seen again starts the next record."""
    blocks, cur = [], {}
    for line in fetch(PYCA.format(path)).decode().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        if k.strip() in cur:
            blocks.append(cur)
            cur = {}
        cur[k.strip()] = v.strip()
    if cur:
        blocks.append(cur)
    return blocks


def hmac_vectors():
    doc = {"sources": [], "cases": []}
    for alg in (256, 384, 512):
        path = f"HMAC/rfc-4231-sha{alg}.txt"
        doc["sources"].append({"url": PYCA.format(path), "what": "RFC 4231 test cases 1-4, 6, 7"})
        for b in pyca_blocks(path):
            key, msg, md = bytes.fromhex(b["Key"]), bytes.fromhex(b["Msg"]), b["MD"].lower()
            check(hmac.new(key, msg, HASH[alg]).hexdigest() == md, path)
            doc["cases"].append([alg, "rfc4231", key.hex(), msg.hex(), md])
    for alg in (256, 384, 512):
        name = f"HMAC-SHA2-{alg}-1.0"
        doc["sources"].append(source(name))
        for g in acvp(name)["testGroups"]:
            for t in g["tests"][::3]:
                key, msg = bytes.fromhex(t["key"]), bytes.fromhex(t["msg"])
                mac = t["mac"].lower()
                check(len(mac) * 4 == g["macLen"], name)
                check(hmac.new(key, msg, HASH[alg]).hexdigest().startswith(mac), f"{name} tc {t['tcId']}")
                doc["cases"].append([alg, "acvp-" + str(t["tcId"]), key.hex(), msg.hex(), mac])
    save("hmac.json", doc)
    return len(doc["cases"])


def hkdf_ref(alg, salt, ikm, info, length):
    return HKDF(CHASH[alg](), length, salt, info).derive(ikm)


def party_info(p):
    return bytes.fromhex(p["partyId"]) + bytes.fromhex(p.get("ephemeralData", ""))


def hkdf_size(t):
    p = t.get("kdfParameter") or t.get("kdfMultiExpansionParameter")
    return len(p["z"]) + len(p.get("t", "")) + len(json.dumps(t.get("fixedInfoPartyU", "")))


def hkdf_pick(groups):
    """Per configuration (algorithm, AFT or VAL, one or several expansions, salt method):
    the six cases with the smallest inputs, plus the two smallest that must fail (VAL)."""
    configs = {}
    for g in groups:
        cfg = g.get("kdfConfiguration") or g.get("kdfMultiExpansionConfiguration")
        if cfg["hmacAlg"] not in ALG:
            continue
        key = (cfg["hmacAlg"], g["testType"], g["multiExpansion"], cfg["saltMethod"])
        configs.setdefault(key, []).extend((g, t) for t in g["tests"])
    picked = []
    for key in sorted(configs):
        ts = sorted(configs[key], key=lambda gt: hkdf_size(gt[1]))
        bad = [gt for gt in ts if not gt[1].get("testPassed", True)]
        good = [gt for gt in ts if gt[1].get("testPassed", True)]
        picked += good[:6] + bad[:2]
    return sorted(picked, key=lambda gt: gt[1]["tcId"])


def hkdf_vectors():
    """Each case: alg, label, salt, ikm, info, L (bytes), expected OKM, expect match."""
    doc = {"sources": [], "cases": []}
    path = "KDF/rfc-5869-HKDF-SHA256.txt"
    doc["sources"].append({"url": PYCA.format(path), "what": "RFC 5869 appendix A.1-A.3"})
    for b in pyca_blocks(path):
        salt, ikm, info = (bytes.fromhex(b[k]) for k in ("salt", "IKM", "info"))
        length = int(b["L"])
        check(hkdf_ref(256, salt, ikm, info, length).hex() == b["OKM"].lower(), path)
        check(hmac.new(salt or bytes(32), ikm, hashlib.sha256).hexdigest() == b["PRK"].lower(), path + " PRK")
        doc["cases"].append([256, "rfc5869-" + b["COUNT"], salt.hex(), ikm.hex(), info.hex(), length, b["OKM"].lower(), 1])
    name = "KDA-HKDF-Sp800-56Cr2"
    doc["sources"].append(source(name))
    for g, t in hkdf_pick(acvp(name)["testGroups"]):
        cfg = g.get("kdfConfiguration") or g.get("kdfMultiExpansionConfiguration")
        alg = ALG[cfg["hmacAlg"]]
        passed = 1 if t.get("testPassed", True) else 0
        label = "acvp-" + str(t["tcId"])
        if g["multiExpansion"]:
            p = t["kdfMultiExpansionParameter"]
            runs = [(bytes.fromhex(it["fixedInfo"]), it["l"] // 8, dkm) for it, dkm in zip(p["iterationParameters"], t["dkms"])]
        else:
            p = t["kdfParameter"]
            check(p["fixedInfoPattern"] == "uPartyInfo||vPartyInfo||l" and p["fixedInputEncoding"] == "concatenation", label)
            info = party_info(t["fixedInfoPartyU"]) + party_info(t["fixedInfoPartyV"]) + p["l"].to_bytes(4, "big")
            runs = [(info, p["l"] // 8, t["dkm"])]
        # SP 800-56C Rev. 2 §2: a hybrid shared secret is Z' = Z || T.
        ikm = bytes.fromhex(p["z"]) + bytes.fromhex(p.get("t", ""))
        salt = bytes.fromhex(p["salt"])
        for i, (info, length, dkm) in enumerate(runs):
            got = hkdf_ref(alg, salt, ikm, info, length).hex()
            check((got == dkm.lower()) == bool(passed), f"{name} {label}")
            doc["cases"].append([alg, f"{label}.{i}", salt.hex(), ikm.hex(), info.hex(), length, dkm.lower(), passed])
    save("hkdf.json", doc)
    return len(doc["cases"])


def pbkdf2_vectors():
    """Each case: alg, label, password, salt, iterations, dkLen, expected DK."""
    doc = {"sources": [{"what": "RFC 7914 §11 (PBKDF2-HMAC-SHA-256)"},
                       {"what": "generated from random.Random(20261202), computed with hashlib.pbkdf2_hmac and cryptography's PBKDF2HMAC"}],
           "cases": []}
    rfc = [(b"passwd", b"salt", 1, 64, "55ac046e56e3089fec1691c22544b605f94185216dde0465e68b9d57c20dacbc49ca9cccf179b645991664b39d77ef317c71b845b1e30bd509112041d3a19783"),
           (b"Password", b"NaCl", 80000, 64, "4ddcd8f60b98be21830cee5ef22701f9641a4418d04c0414aeff08876b34ab56a1d425a1225833549adb841b51c9b3176a272bdebba1d078478f62b397f33c8d")]
    for i, (pw, salt, c, n, dk) in enumerate(rfc):
        check(hashlib.pbkdf2_hmac("sha256", pw, salt, c, n).hex() == dk, "RFC 7914")
        doc["cases"].append([256, f"rfc7914-{i + 1}", pw.hex(), salt.hex(), c, n, dk])
    rng = random.Random(20261202)
    shapes = [(1, 32), (2, 32), (1000, 32), (1, 1), (3, 65), (1, 1024), (4096, 64), (10000, 14), (50, 200), (2, 129)]
    for alg in (256, 512):
        for j, (c, n) in enumerate(shapes):
            pw = bytes(rng.randrange(256) for _ in range(rng.choice([0, 1, 8, 20, 64, 65, 128, 129, 256])))
            salt = bytes(rng.randrange(256) for _ in range(rng.choice([16, 17, 32, 64, 128, 1024])))
            dk = hashlib.pbkdf2_hmac(f"sha{alg}", pw, salt, c, n)
            check(PBKDF2HMAC(CHASH[alg](), n, salt, c).derive(pw) == dk, "PBKDF2 cross-check")
            doc["cases"].append([alg, f"gen-{alg}-{j}", pw.hex(), salt.hex(), c, n, dk.hex()])
    save("pbkdf2.json", doc)
    return len(doc["cases"])


def main():
    os.makedirs(OUT, exist_ok=True)
    print("sha2 (aft, mct):", sha2())
    print("hmac:", hmac_vectors())
    print("hkdf:", hkdf_vectors())
    print("pbkdf2:", pbkdf2_vectors())


if __name__ == "__main__":
    main()
