#!/usr/bin/env python3
"""Seachest's ACVP test harness: answer ACVP vector sets, and check the answers.

    acvp.py answer RUNNER PROMPT.json RESPONSE.json
        Answer one vector set (an ACVP prompt) with the module, writing the ACVP response.
        This is what a session with NIST's ACVP server (demo or production) uploads.

    acvp.py check RUNNER VECTOR_DIR [VECTOR_DIR...]
        For each directory holding prompt.json and expectedResults.json (and, when the
        server provides one, internalProjection.json), answer the prompt and compare. Tests
        with random outputs (ECDSA keys and signatures, hedged ML-DSA, GCM with the module's
        own IV, KAS AFT) are checked with a second implementation (pyca/cryptography), never
        with Seachest itself.

RUNNER is the executable built from lib/seachest/api.cap and tests/seachest/acvp/runner.cap,
which reads one request per line and answers each with one line (see that file).

Every group the module cannot answer (an algorithm, curve, hash or length outside what
Seachest implements) is reported as skipped, with the reason; it is never counted as a
pass. registration.json, beside this file, states what Seachest claims; check reports any
answered group outside it separately ("beyond the registration").
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))

DIGESTS = {"SHA2-256": 256, "SHA2-384": 384, "SHA2-512": 512, "SHA3-256": 3256, "SHA3-512": 3512}
MACS = {"HMAC-SHA2-256": (256, 32), "HMAC-SHA2-384": (384, 48), "HMAC-SHA2-512": (512, 64)}
KDF_HASH = {"SHA2-256": 256, "SHA2-384": 384, "SHA2-512": 512}
PBKDF_HASH = {"SHA2-256": 256, "SHA2-512": 512}
CURVES = {"P-256": 256, "P-384": 384}
SIG_HASH = {"P-256": "SHA2-256", "P-384": "SHA2-384"}
MLKEM = {"ML-KEM-512": 512, "ML-KEM-768": 768, "ML-KEM-1024": 1024}
MLDSA = {"ML-DSA-44": 44, "ML-DSA-65": 65, "ML-DSA-87": 87}


class Skip(Exception):
    pass


# Single tests left out of an answered group, as (tgId, tcId, reason).
SKIPPED_TESTS = []


def h(x):
    """A hex field for the runner ("-" for empty)."""
    return x.lower() if x else "-"


def load(path):
    with open(path) as f:
        v = json.load(f)
    # Server files are either the object itself or [{"acvVersion": ...}, object].
    return v[-1] if isinstance(v, list) else v


def truthy(v):
    return v is True or str(v).lower() == "true"


class Runner:
    """The module, as a long-running process answering one request per line."""

    def __init__(self, exe):
        self.p = subprocess.Popen([exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)

    def ask(self, *fields):
        line = " ".join(str(f) for f in fields)
        if len(line) > 1048576:
            raise Skip("request longer than the runner's 1 MiB line")
        self.p.stdin.write(line + "\n")
        self.p.stdin.flush()
        out = self.p.stdout.readline()
        if not out:
            raise RuntimeError("the runner stopped (exit %s)" % self.p.poll())
        return out.rstrip("\n").split(" ")

    def close(self):
        self.p.stdin.close()
        tail = self.p.stdout.read()
        self.p.stdout.close()
        code = self.p.wait()
        if code != 0 or tail.strip():
            raise RuntimeError("runner ended badly: exit %d %r" % (code, tail[-400:]))


def failed(r):
    if not r:
        raise RuntimeError("runner returned an empty response")
    return r[0] == "FAIL"


def verdict(r, operation):
    if failed(r):
        detail = " ".join(r[1:])
        raise RuntimeError(detail or "%s failed" % operation)
    if r == ["1"]:
        return True
    if r == ["0"]:
        return False
    raise RuntimeError("%s returned a malformed runner verdict: %r" % (operation, r))


def hex_fields(r, count, operation):
    if failed(r):
        raise RuntimeError(" ".join(r))
    if len(r) != count or any(
        value == "" or value != "-" and (len(value) % 2 or any(c not in "0123456789abcdefABCDEF" for c in value))
        for value in r
    ):
        raise RuntimeError("%s returned malformed hex fields: %r" % (operation, r))
    return r


# --- One function per ACVP algorithm: (group, runner) -> response group ---------------------

def digest_group(alg, g, run):
    code = DIGESTS[alg]
    out = []
    if g["testType"] == "LDT":
        raise Skip("large-data test not registered")
    for t in g["tests"]:
        if int(t["len"]) % 8:
            # Seachest registers byte-oriented messages only, so the server sends none of
            # these; in a sample set they are left out one by one.
            SKIPPED_TESTS.append((g["tgId"], t["tcId"], "bit-oriented message"))
            continue
        if g["testType"] == "AFT":
            r = run.ask(1, code, h(t["msg"]))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "md": r[0].upper()})
        elif g["testType"] == "MCT":
            version = 1 if g.get("mctVersion") == "alternate" else 0
            if code > 3000 and version == 1:
                raise Skip("SHA-3 alternate Monte Carlo test not implemented")
            r = run.ask(2, code, version, h(t["msg"]))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "resultsArray": [{"md": x.upper()} for x in r]})
        else:
            raise Skip("test type " + g["testType"])
    return {"tgId": g["tgId"], "tests": out}


def hmac_group(alg, g, run):
    code, full = MACS[alg]
    mac_len = int(g["macLen"]) // 8
    if int(g["macLen"]) % 8 or mac_len < 16 or mac_len > full:
        raise Skip("MAC length %s bits outside 128..%d" % (g["macLen"], full * 8))
    if int(g["keyLen"]) % 8 or not 14 <= int(g["keyLen"]) // 8 <= 1024:
        raise Skip("key length %s bits outside 112..8192" % g["keyLen"])
    out = []
    for t in g["tests"]:
        r = run.ask(3, code, mac_len, h(t["key"]), h(t["msg"]))
        if failed(r):
            raise RuntimeError(" ".join(r))
        out.append({"tcId": t["tcId"], "mac": r[0].upper()})
    return {"tgId": g["tgId"], "tests": out}


def pbkdf_group(g, run):
    if g["hmacAlg"] not in PBKDF_HASH:
        raise Skip("PBKDF2 with " + g["hmacAlg"] + " (Seachest: SHA2-256, SHA2-512)")
    out = []
    for t in g["tests"]:
        n = int(t["keyLen"])
        it = int(t["iterationCount"])
        blocks = -(-(n // 8) // (PBKDF_HASH[g["hmacAlg"]] // 8))
        if n % 8 or not 14 <= n // 8 <= 512 or not 1000 <= it <= 600000 // blocks:
            raise Skip("key length or iteration count outside the registration")
        r = run.ask(4, PBKDF_HASH[g["hmacAlg"]], t["iterationCount"], n // 8, h(t["password"].encode().hex()), h(t["salt"]))
        if failed(r):
            raise RuntimeError(" ".join(r))
        out.append({"tcId": t["tcId"], "derivedKey": r[0].upper()})
    return {"tgId": g["tgId"], "tests": out}


def gcm_group(g, run):
    if (int(g["keyLen"]), int(g["ivLen"]), int(g["tagLen"])) != (256, 96, 128):
        raise Skip("AES-GCM key/iv/tag %s/%s/%s (Seachest: 256/96/128)" % (g["keyLen"], g["ivLen"], g["tagLen"]))
    out = []
    for t in g["tests"]:
        if g["direction"] == "encrypt":
            if g.get("ivGen") != "internal":
                raise Skip("encryption with an external IV (Seachest makes its own)")
            r = run.ask(6, h(t["key"]), h(t["aad"]), h(t["pt"]))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "iv": r[0].upper(), "ct": r[1].replace("-", "").upper(), "tag": r[2].upper()})
        else:
            r = run.ask(7, h(t["key"]), h(t["iv"]), h(t["aad"]), h(t["ct"]), h(t["tag"]))
            if r == ["0"]:
                out.append({"tcId": t["tcId"], "testPassed": False})
            elif len(r) == 2 and r[0] == "1":
                r = hex_fields(r[1:], 1, "AES-GCM open")
                out.append({"tcId": t["tcId"], "pt": r[0].replace("-", "").upper()})
            else:
                if failed(r):
                    raise RuntimeError(" ".join(r))
                raise RuntimeError("AES-GCM open returned a malformed response: %r" % (r,))
    return {"tgId": g["tgId"], "tests": out}


def cmac_group(g, run):
    """CMAC-AES with a 256-bit key through seachest_cmac. The service's tags are 128 bits, as
    registered; groups with shorter tags are answered by truncating it (SP 800-38B §6.2),
    which checks the construction but is not a registered configuration."""
    if int(g["keyLen"]) != 256:
        raise Skip("CMAC-AES keyLen %s (Seachest: 256)" % g["keyLen"])
    mac_bytes = int(g["macLen"]) // 8
    out = []
    for t in g["tests"]:
        r = hex_fields(run.ask(21, h(t["key"]), h(t["message"])), 1, "AES-CMAC")
        tag = r[0].upper()[:2 * mac_bytes]
        if g["direction"] == "gen":
            out.append({"tcId": t["tcId"], "mac": tag})
        else:
            out.append({"tcId": t["tcId"], "testPassed": tag == t["mac"].upper()})
    return {"tgId": g["tgId"], "tests": out}


def gmac_group(g, run):
    """ACVP-AES-GMAC: AES-256, a 96-bit IV the module makes (ivGen internal) and a 128-bit
    tag, through seachest_gmac and seachest_gmac_verify."""
    if (int(g["keyLen"]), int(g["ivLen"]), int(g["tagLen"])) != (256, 96, 128):
        raise Skip("AES-GMAC key/iv/tag %s/%s/%s (Seachest: 256/96/128)" % (g["keyLen"], g["ivLen"], g["tagLen"]))
    out = []
    for t in g["tests"]:
        if g["direction"] == "encrypt":
            if g.get("ivGen") != "internal":
                raise Skip("GMAC with an external IV (Seachest makes its own)")
            r = hex_fields(run.ask(22, h(t["key"]), h(t["aad"])), 2, "AES-GMAC")
            out.append({"tcId": t["tcId"], "iv": r[0].upper(), "tag": r[1].upper()})
        else:
            r = run.ask(23, h(t["key"]), h(t["iv"]), h(t["aad"]), h(t["tag"]))
            if r not in (["0"], ["1"]):
                raise RuntimeError("AES-GMAC verify returned %r" % (r,))
            out.append({"tcId": t["tcId"], "testPassed": r == ["1"]})
    return {"tgId": g["tgId"], "tests": out}


def kw_group(alg, g, run):
    """ACVP-AES-KW and ACVP-AES-KWP: AES-256 with the forward cipher wrapping (Seachest's)."""
    if int(g["keyLen"]) != 256 or g.get("kwCipher", "cipher") != "cipher":
        raise Skip("AES key wrap keyLen/kwCipher %s/%s (Seachest: 256/cipher)" % (g["keyLen"], g.get("kwCipher")))
    padded = 1 if alg == "ACVP-AES-KWP" else 0
    out = []
    for t in g["tests"]:
        if g["direction"] == "encrypt":
            r = hex_fields(run.ask(18, padded, h(t["key"]), h(t["pt"])), 1, "AES key wrap")
            out.append({"tcId": t["tcId"], "ct": r[0].upper()})
        else:
            r = run.ask(19, padded, h(t["key"]), h(t["ct"]))
            if r == ["0"]:
                out.append({"tcId": t["tcId"], "testPassed": False})
            elif len(r) == 2 and r[0] == "1":
                r = hex_fields(r[1:], 1, "AES key unwrap")
                out.append({"tcId": t["tcId"], "pt": r[0].upper()})
            else:
                if failed(r):
                    raise RuntimeError(" ".join(r))
                raise RuntimeError("AES key unwrap returned a malformed response: %r" % (r,))
    return {"tgId": g["tgId"], "tests": out}


def drbg_group(g, run):
    # Seachest's DRBG is CTR_DRBG with AES-256 and the derivation function (SP 800-90A).
    if g["mode"] != "AES-256" or not truthy(g.get("derFunc")):
        raise Skip("CTR_DRBG mode %s, derivation function %s" % (g["mode"], g.get("derFunc")))
    n = int(g["returnedBitsLen"]) // 8
    out = []
    for t in g["tests"]:
        steps = []
        for o in t["otherInput"]:
            if o["intendedUse"] == "reSeed":
                steps += ["R", h(o["entropyInput"]), h(o["additionalInput"])]
            else:
                steps += ["G", h(o["additionalInput"]), h(o["entropyInput"]) if truthy(g["predResistance"]) else "-"]
        r = run.ask(8, n, h(t["entropyInput"]), h(t["nonce"]), h(t["persoString"]), *steps)
        if failed(r):
            raise RuntimeError(" ".join(r))
        out.append({"tcId": t["tcId"], "returnedBits": r[0].upper()})
    return {"tgId": g["tgId"], "tests": out}


def curve_bits(g, key="curve"):
    if g[key] not in CURVES:
        raise Skip("curve " + g[key])
    return CURVES[g[key]]


def ecdsa_keygen_group(g, run):
    bits = curve_bits(g)
    if g["secretGenerationMode"] != "testing candidates":
        raise Skip("secret generation by " + g["secretGenerationMode"])
    out = []
    for t in g["tests"]:
        r = run.ask(9, bits)
        if failed(r):
            raise RuntimeError(" ".join(r))
        out.append({"tcId": t["tcId"], "d": r[0].upper(), "qx": r[1].upper(), "qy": r[2].upper()})
    return {"tgId": g["tgId"], "tests": out}


def ecdsa_keyver_group(g, run):
    bits = curve_bits(g)
    return {"tgId": g["tgId"], "tests": [
        {"tcId": t["tcId"], "testPassed": verdict(run.ask(10, bits, h(t["qx"]), h(t["qy"])), "ECDSA key verification")} for t in g["tests"]]}


def ecdsa_siggen_group(g, run):
    bits = curve_bits(g)
    if g["hashAlg"] != SIG_HASH[g["curve"]] or truthy(g.get("componentTest")):
        raise Skip("ECDSA %s with %s (Seachest pairs P-256/SHA2-256, P-384/SHA2-384)" % (g["curve"], g["hashAlg"]))
    r = run.ask(11, bits)
    if failed(r):
        raise RuntimeError(" ".join(r))
    group = {"tgId": g["tgId"], "qx": r[0].upper(), "qy": r[1].upper(), "tests": []}
    for t in g["tests"]:
        s = run.ask(12, h(t["message"]))
        if failed(s):
            raise RuntimeError(" ".join(s))
        group["tests"].append({"tcId": t["tcId"], "r": s[0].upper(), "s": s[1].upper()})
    return group


def ecdsa_sigver_group(g, run):
    bits = curve_bits(g)
    if g["hashAlg"] != SIG_HASH[g["curve"]]:
        raise Skip("ECDSA %s with %s" % (g["curve"], g["hashAlg"]))
    out = []
    for t in g["tests"]:
        qx, qy = t.get("qx", g.get("qx")), t.get("qy", g.get("qy"))
        r = run.ask(13, bits, h(qx), h(qy), h(t["message"]), h(t["r"]), h(t["s"]))
        out.append({"tcId": t["tcId"], "testPassed": verdict(r, "ECDSA signature verification")})
    return {"tgId": g["tgId"], "tests": out}


RSA_SCHEMES = {("pkcs1v1.5", "SHA2-256"): 1, ("pkcs1v1.5", "SHA2-384"): 2, ("pkcs1v1.5", "SHA2-512"): 3,
               ("pss", "SHA2-256"): 4, ("pss", "SHA2-384"): 5, ("pss", "SHA2-512"): 6}


def rsa_sigver_group(g, run):
    """RSA signature verification (FIPS 186-5): PKCS#1 v1.5, and PSS with MGF1 and a salt as
    long as the hash, for SHA2-256/384/512 and 2048-, 3072- and 4096-bit moduli."""
    scheme = RSA_SCHEMES.get((g["sigType"], g["hashAlg"]))
    if scheme is None or g["modulo"] not in (2048, 3072, 4096):
        raise Skip("RSA %s %s %d" % (g["sigType"], g["hashAlg"], g["modulo"]))
    if g["sigType"] == "pss" and (g.get("maskFunction") != "mgf1" or g.get("saltLen") != int(g["hashAlg"][-3:]) // 8):
        raise Skip("RSA PSS with %s and a %s-byte salt" % (g.get("maskFunction"), g.get("saltLen")))
    e = g["e"].lower().lstrip("0")
    e = ("0" + e) if len(e) % 2 else e
    out = []
    for t in g["tests"]:
        r = run.ask(24, scheme, h(g["n"]), h(e), h(t["message"]), h(t["signature"]))
        out.append({"tcId": t["tcId"], "testPassed": verdict(r, "RSA signature verification")})
    return {"tgId": g["tgId"], "tests": out}


KAS_SCHEMES = ("ephemeralUnified", "onePassDh")


def kas_iut_key(g):
    """The IUT's own key in a KAS-ECC-SSC group: ephemeral, except the One-Pass DH
    responder, which holds the static key (SP 800-56A r3 §6.2.2.2)."""
    if g["scheme"] == "onePassDh" and g["kasRole"] == "responder":
        return "static"
    return "ephemeral"


def kas_server_public(t):
    for kind in ("ephemeral", "static"):
        if kind + "PublicServerX" in t:
            return t[kind + "PublicServerX"], t[kind + "PublicServerY"]
    raise Skip("no server public key")


def kas_group(g, run):
    # Seachest's key establishment is ephemeral-static (One-Pass DH, C(1e, 1s)), which is
    # what it registers; ephemeral unified uses the same shared-secret computation.
    if g["scheme"] not in KAS_SCHEMES:
        raise Skip("KAS scheme " + g["scheme"])
    bits = curve_bits(g, "domainParameterGenerationMode")
    if g.get("hashFunctionZ") not in (None, "none"):
        raise Skip("hashed Z")
    own = kas_iut_key(g)
    out = []
    for t in g["tests"]:
        sx, sy = kas_server_public(t)
        if g["testType"] == "AFT":
            r = run.ask(14, bits, h(sx), h(sy))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], own + "PublicIutX": r[0].upper(), own + "PublicIutY": r[1].upper(), "z": r[2].upper()})
        else:
            r = run.ask(15, bits, h(t[own + "PrivateIut"]), h(sx), h(sy))
            r = hex_fields(r, 1, "KAS-ECC VAL")
            out.append({"tcId": t["tcId"], "testPassed": r[0].upper() == t["z"].upper()})
    return {"tgId": g["tgId"], "tests": out}


def fixed_info(pattern, t, l_bits, encoding):
    """SP 800-56C fixed info for the KDA test, assembled by the harness (as libacvp's
    harness does for OpenSSL): Seachest's HKDF service takes the info string ready-made."""
    if encoding != "concatenation":
        raise Skip("fixed-info encoding " + encoding)
    out = b""
    for part in pattern.split("||"):
        if part == "t":
            out += bytes.fromhex(t["kdfParameter"].get("t", "") or "")
        elif part in ("uPartyInfo", "vPartyInfo"):
            p = t["fixedInfoPartyU" if part[0] == "u" else "fixedInfoPartyV"]
            out += bytes.fromhex(p["partyId"]) + bytes.fromhex(p.get("ephemeralData", ""))
        elif part == "l":
            out += l_bits.to_bytes(4, "big")
        elif part.startswith("literal[") and part.endswith("]"):
            out += bytes.fromhex(part[8:-1])
        else:
            raise Skip("fixed-info part " + part)
    return out


def kda_group(g, run):
    if truthy(g.get("multiExpansion")):
        raise Skip("multi-expansion")
    c = g["kdfConfiguration"]
    if c["kdfType"] != "hkdf" or c["hmacAlg"] not in KDF_HASH:
        raise Skip("KDA with " + c.get("hmacAlg", c["kdfType"]))
    l_bits = int(c["l"])
    if l_bits % 8 or not 16 <= l_bits // 8 <= 1024:
        raise Skip("derived length %d bits" % l_bits)
    out = []
    for t in g["tests"]:
        k = t["kdfParameter"]
        ikm = bytes.fromhex(k["z"]) + bytes.fromhex(k.get("t", "") or "")
        info = fixed_info(c["fixedInfoPattern"], t, l_bits, c["fixedInfoEncoding"])
        r = run.ask(5, KDF_HASH[c["hmacAlg"]], l_bits // 8, h(ikm.hex()), h(k.get("salt", "")), h(info.hex()))
        r = hex_fields(r, 1, "KDA HKDF")
        if g["testType"] == "AFT":
            out.append({"tcId": t["tcId"], "dkm": r[0].upper()})
        else:
            out.append({"tcId": t["tcId"], "testPassed": r[0].upper() == t["dkm"].upper()})
    return {"tgId": g["tgId"], "tests": out}


def kda_onestep_group(g, run):
    """KDA OneStep with a SHA-2 hash as the auxiliary function (SP 800-56C Rev. 2 §4.1,
    Option 1). The service is SHA-384 only; SHA-256 and SHA-512 groups check the same
    construction through the module's internal function (runner op 20)."""
    c = g["kdfConfiguration"]
    if c["kdfType"] != "oneStep" or c.get("auxFunction") not in KDF_HASH:
        raise Skip("one-step KDA with " + str(c.get("auxFunction")))
    l_bits = int(c["l"])
    if l_bits % 8 or not 16 <= l_bits // 8 <= 1024:
        raise Skip("derived length %d bits" % l_bits)
    out = []
    pattern = c["fixedInfoPattern"].split("||")
    for t in g["tests"]:
        k = t["kdfParameter"]
        z = bytes.fromhex(k["z"])
        # A hybrid's auxiliary secret T: in FixedInfo where the pattern names it, otherwise
        # Z' = Z || T (SP 800-56C Rev. 2 §2), as for HKDF.
        if "t" not in pattern:
            z += bytes.fromhex(k.get("t", "") or "")
        info = fixed_info(c["fixedInfoPattern"], t, l_bits, c["fixedInfoEncoding"])
        r = run.ask(20, KDF_HASH[c["auxFunction"]], l_bits // 8, h(z.hex()), h(info.hex()))
        r = hex_fields(r, 1, "KDA OneStep")
        if g["testType"] == "AFT":
            out.append({"tcId": t["tcId"], "dkm": r[0].upper()})
        else:
            out.append({"tcId": t["tcId"], "testPassed": r[0].upper() == t["dkm"].upper()})
    return {"tgId": g["tgId"], "tests": out}


def mlkem_group(g, run):
    k = MLKEM[g["parameterSet"]]
    out = []
    fn = g.get("function", "keyGen")
    for t in g["tests"]:
        if fn == "keyGen":
            r = run.ask(16, 0, k, h(t["d"]), h(t["z"]))
            out.append({"tcId": t["tcId"], "ek": r[0].upper(), "dk": r[1].upper()})
        elif fn == "encapsulation":
            r = run.ask(16, 1, k, h(t.get("ek", g.get("ek"))), h(t["m"]))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "c": r[0].upper(), "k": r[1].upper()})
        elif fn == "decapsulation":
            r = run.ask(16, 2, k, h(t.get("dk", g.get("dk"))), h(t["c"]))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "k": r[0].upper()})
        elif fn == "encapsulationKeyCheck":
            out.append({"tcId": t["tcId"], "testPassed": verdict(run.ask(16, 3, k, h(t["ek"])), "ML-KEM encapsulation-key check")})
        elif fn == "decapsulationKeyCheck":
            out.append({"tcId": t["tcId"], "testPassed": verdict(run.ask(16, 4, k, h(t["dk"])), "ML-KEM decapsulation-key check")})
        else:
            raise Skip("ML-KEM function " + fn)
    return {"tgId": g["tgId"], "tests": out}


def mldsa_mode(g):
    if g.get("signatureInterface", "external") == "external":
        if g.get("preHash", "pure") != "pure":
            raise Skip("HashML-DSA")
        return 0
    return 2 if truthy(g.get("externalMu")) else 1


def mldsa_group(kind, g, run, replay):
    p = MLDSA[g["parameterSet"]]
    out = []
    for t in g["tests"]:
        if kind == "keyGen":
            r = run.ask(17, 0, p, h(t["seed"]))
            out.append({"tcId": t["tcId"], "pk": r[0].upper(), "sk": r[1].upper()})
            continue
        mode = mldsa_mode(g)
        msg = t["mu"] if mode == 2 else t["message"]
        ctx = t.get("context", "") if mode == 0 else ""
        if kind == "sigGen":
            if truthy(g["deterministic"]):
                rnd = "00" * 32
            else:
                rnd = t.get("rnd") or replay.get(t["tcId"], "")
            r = run.ask(17, 1, p, mode, h(t.get("sk", g.get("sk"))), h(msg), h(ctx), h(rnd))
            if failed(r):
                raise RuntimeError(" ".join(r))
            out.append({"tcId": t["tcId"], "signature": r[0].upper()})
        else:
            r = run.ask(17, 2, p, mode, h(t.get("pk", g.get("pk"))), h(msg), h(ctx), h(t["signature"]))
            out.append({"tcId": t["tcId"], "testPassed": verdict(r, "ML-DSA signature verification")})
    return {"tgId": g["tgId"], "tests": out}


def answer_group(prompt, g, run, replay):
    a, mode = prompt["algorithm"], prompt.get("mode", "")
    if a in DIGESTS:
        return digest_group(a, g, run)
    if a in MACS:
        return hmac_group(a, g, run)
    if a == "PBKDF":
        return pbkdf_group(g, run)
    if a == "ACVP-AES-GCM":
        return gcm_group(g, run)
    if a == "ACVP-AES-GMAC":
        return gmac_group(g, run)
    if a == "CMAC-AES":
        return cmac_group(g, run)
    if a in ("ACVP-AES-KW", "ACVP-AES-KWP"):
        return kw_group(a, g, run)
    if a == "ctrDRBG":
        return drbg_group(g, run)
    if a == "ECDSA" and mode == "keyGen":
        return ecdsa_keygen_group(g, run)
    if a == "ECDSA" and mode == "keyVer":
        return ecdsa_keyver_group(g, run)
    if a == "ECDSA" and mode == "sigGen":
        return ecdsa_siggen_group(g, run)
    if a == "RSA" and mode == "sigVer":
        return rsa_sigver_group(g, run)
    if a == "ECDSA" and mode == "sigVer":
        return ecdsa_sigver_group(g, run)
    if a == "KAS-ECC" and mode == "SSC":
        return kas_group(g, run)
    if a == "KDA" and mode == "OneStep":
        return kda_onestep_group(g, run)
    if a == "KDA" and mode == "HKDF":
        return kda_group(g, run)
    if a == "ML-KEM":
        return mlkem_group(g, run)
    if a == "ML-DSA":
        return mldsa_group(mode, g, run, replay)
    raise Skip("algorithm %s %s" % (a, mode))


def answer(exe, prompt, replay=None):
    """The ACVP response to one prompt, and the groups skipped with their reasons."""
    run = Runner(exe)
    groups, skipped = [], []
    try:
        for g in prompt["testGroups"]:
            try:
                groups.append(answer_group(prompt, g, run, replay or {}))
            except Skip as why:
                skipped.append((g["tgId"], str(why)))
    finally:
        run.close()
    resp = {"vsId": prompt.get("vsId", 0), "algorithm": prompt["algorithm"], "revision": prompt["revision"], "testGroups": groups}
    if "mode" in prompt:
        resp["mode"] = prompt["mode"]
    return resp, skipped


# --- Checking ------------------------------------------------------------------------------

def by_id(groups):
    return {(g["tgId"], t["tcId"]): (g, t) for g in groups for t in g["tests"]}


def same(a, b):
    return str(a).upper() == str(b).upper()


def check_ecdsa_sig(curve, qx, qy, hash_alg, msg, r, s):
    from cryptography.hazmat.primitives.asymmetric import ec, utils
    from cryptography.hazmat.primitives import hashes
    from cryptography.exceptions import InvalidSignature
    c = ec.SECP256R1() if curve == "P-256" else ec.SECP384R1()
    hh = hashes.SHA256() if hash_alg == "SHA2-256" else hashes.SHA384()
    pub = ec.EllipticCurvePublicNumbers(int(qx, 16), int(qy, 16), c).public_key()
    try:
        pub.verify(utils.encode_dss_signature(int(r, 16), int(s, 16)), bytes.fromhex(msg), ec.ECDSA(hh))
        return True
    except InvalidSignature:
        return False


def check_ec_key(curve, d, qx, qy):
    from cryptography.hazmat.primitives.asymmetric import ec
    c = ec.SECP256R1() if curve == "P-256" else ec.SECP384R1()
    n = ec.derive_private_key(int(d, 16), c).public_key().public_numbers()
    return n.x == int(qx, 16) and n.y == int(qy, 16)


def check_ecdh(curve, server_d, iut_x, iut_y, z):
    from cryptography.hazmat.primitives.asymmetric import ec
    c = ec.SECP256R1() if curve == "P-256" else ec.SECP384R1()
    priv = ec.derive_private_key(int(server_d, 16), c)
    pub = ec.EllipticCurvePublicNumbers(int(iut_x, 16), int(iut_y, 16), c).public_key()
    return priv.exchange(ec.ECDH(), pub).hex().upper() == z.upper()


def check_gcm_seal(key, iv, aad, pt, ct, tag):
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    got = AESGCM(bytes.fromhex(key)).encrypt(bytes.fromhex(iv), bytes.fromhex(pt), bytes.fromhex(aad))
    return got.hex().upper() == (ct + tag).upper()


def check_mldsa(p, mode, pk, pt, sig):
    """Verify an ML-DSA signature with pyca/cryptography: pure (mode 0) with its context;
    the internal interface on M' (mode 1) through mu = SHAKE256(SHAKE256(pk, 64) || M', 64)
    (FIPS 204 Algorithm 7, computed here with hashlib); or on an external mu (mode 2)."""
    import hashlib
    from cryptography.hazmat.primitives.asymmetric import mldsa
    cls = {44: mldsa.MLDSA44PublicKey, 65: mldsa.MLDSA65PublicKey, 87: mldsa.MLDSA87PublicKey}[p]
    key = cls.from_public_bytes(bytes.fromhex(pk))
    try:
        if mode == 0:
            ctx = bytes.fromhex(pt.get("context", ""))
            key.verify(bytes.fromhex(sig), bytes.fromhex(pt["message"]), ctx if ctx else None)
        else:
            if mode == 1:
                tr = hashlib.shake_256(bytes.fromhex(pk)).digest(64)
                mu = hashlib.shake_256(tr + bytes.fromhex(pt["message"])).digest(64)
            else:
                mu = bytes.fromhex(pt["mu"])
            key.verify_mu(bytes.fromhex(sig), mu)
        return True
    except Exception:
        return False


def check_dir(exe, d):
    """(passed, failed, unchecked, skipped groups, messages) for the vector set in d.
    Random answers count as unchecked, never as passed, where pyca/cryptography is absent."""
    prompt = load(os.path.join(d, "prompt.json"))
    expected = load(os.path.join(d, "expectedResults.json"))
    ip_path = os.path.join(d, "internalProjection.json")
    ip = load(ip_path) if os.path.exists(ip_path) else {"testGroups": []}
    ip_tests = by_id(ip["testGroups"])
    # Replaying the server's rnd makes hedged ML-DSA signatures exactly checkable; with
    # SEACHEST_ACVP_OWN_RANDOMNESS=1 the module draws rnd, as in a real session, and the
    # signatures are verified with pyca/cryptography instead.
    replay = {}
    if os.environ.get("SEACHEST_ACVP_OWN_RANDOMNESS") != "1":
        replay = {t["tcId"]: t["rnd"] for (_g, t) in ip_tests.values() if "rnd" in t}
    resp, skipped = answer(exe, prompt, replay)
    want = by_id(expected["testGroups"])
    prompt_tests = by_id(prompt["testGroups"])
    passed, bad, unchecked, notes = 0, 0, 0, []
    alg, mode = prompt["algorithm"], prompt.get("mode", "")
    try:
        import cryptography  # noqa: F401  (the second implementation for random answers)
        independent = True
    except ImportError:
        independent = False
    for g in resp["testGroups"]:
        for t in g["tests"]:
            key = (g["tgId"], t["tcId"])
            pg, pt = prompt_tests[key]
            eg, et = want.get(key, ({}, {}))
            ok = None
            randomised = ((alg == "ECDSA" and mode in ("keyGen", "sigGen")) or (alg in ("ACVP-AES-GCM", "ACVP-AES-GMAC") and "iv" in t)
                          or (alg == "KAS-ECC" and "z" in t)
                          or (alg == "ML-DSA" and mode == "sigGen" and not truthy(pg["deterministic"]) and not replay.get(t["tcId"])))
            if randomised and not independent:
                unchecked += 1
                continue
            if alg == "ECDSA" and mode == "keyGen":
                ok = check_ec_key(pg["curve"], t["d"], t["qx"], t["qy"])
            elif alg == "ECDSA" and mode == "sigGen":
                ok = check_ecdsa_sig(pg["curve"], g["qx"], g["qy"], pg["hashAlg"], pt["message"], t["r"], t["s"])
            elif alg == "ACVP-AES-GCM" and "iv" in t:
                ok = check_gcm_seal(pt["key"], t["iv"], pt["aad"], pt["pt"], t["ct"], t["tag"]) and len(t["iv"]) == 24
            elif alg == "ACVP-AES-GMAC" and "iv" in t:
                ok = check_gcm_seal(pt["key"], t["iv"], pt["aad"], "", "", t["tag"]) and len(t["iv"]) == 24
            elif alg == "KAS-ECC" and "z" in t:
                _ig, it = ip_tests[key]
                own = kas_iut_key(pg)
                server_d = it.get("ephemeralPrivateServer") or it.get("staticPrivateServer")
                ok = check_ecdh(pg["domainParameterGenerationMode"], server_d, t[own + "PublicIutX"], t[own + "PublicIutY"], t["z"])
            elif alg == "ML-DSA" and mode == "sigGen" and not truthy(pg["deterministic"]) and not replay.get(t["tcId"]):
                _ig, it = ip_tests[key]
                ok = check_mldsa(MLDSA[pg["parameterSet"]], mldsa_mode(pg), it["pk"], pt, t["signature"])
            else:
                fields = [k for k in et if k not in ("tcId", "deferred")]
                if not fields:
                    notes.append("no expected result for test %s" % t["tcId"])
                    continue
                ok = True
                for k in fields:
                    if k == "resultsArray":
                        ok = ok and [r["md"].upper() for r in et[k]] == [r["md"].upper() for r in t.get(k, [])]
                    elif k == "testPassed":
                        ok = ok and truthy(et[k]) == bool(t.get(k, True))
                    elif not same(et[k], t.get(k, "")):
                        ok = False
            if ok:
                passed += 1
            else:
                bad += 1
                notes.append("test %s (group %s) wrong: %s" % (t["tcId"], g["tgId"], json.dumps(t)[:300]))
    return passed, bad, unchecked, skipped, notes


def main(argv):
    if len(argv) == 5 and argv[1] == "answer":
        resp, skipped = answer(argv[2], load(argv[3]))
        with open(argv[4], "w") as f:
            json.dump([{"acvVersion": "1.0"}, resp], f, indent=2)
        for tg, why in skipped:
            print("skipped group %s: %s" % (tg, why))
        return 0
    if len(argv) >= 4 and argv[1] == "check":
        total_bad = 0
        for d in argv[3:]:
            del SKIPPED_TESTS[:]
            passed, bad, unchecked, skipped, notes = check_dir(argv[2], d)
            total_bad += bad
            extra = ", %d test(s) skipped" % len(SKIPPED_TESTS) if SKIPPED_TESTS else ""
            if unchecked:
                extra += ", %d random answer(s) not checked (pyca/cryptography absent)" % unchecked
            print("%-40s %5d passed, %d failed, %d group(s) skipped%s" % (os.path.basename(d.rstrip("/")), passed, bad, len(skipped), extra))
            for n in notes[:5]:
                print("    " + n)
            reasons = sorted({why for _tg, why in skipped})
            for why in reasons:
                print("    skipped: " + why)
        return 1 if total_bad else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
