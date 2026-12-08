#!/usr/bin/env python3
"""Generate lib/seachest/core_kat.cap and cast_data.cap: the known answers for Seachest's self-tests (CASTs).

    gen_casts.py [ACVP_DIR]

Run by hand, never in CI (it needs the network and the `cryptography` package). Every
known answer comes from a source independent of Seachest:

- SHA-2, SHA-3, HMAC, PBKDF2 and the one-step KDF: Python's hashlib and hmac.
- HKDF, AES-256-GCM, AES-256 KW and KWP, AES-256-CMAC (one-block case), ECDH P-256 and P-384:
  the `cryptography` package.
- CTR_DRBG (AES-256, derivation function), AES-256-CMAC, ECDSA P-256 and P-384, ML-KEM-1024, ML-DSA-87: NIST ACVP-Server
  internalProjection.json files at commit ACVP_COMMIT, downloaded into ACVP_DIR
  (default /tmp/acvp) if missing. Long outputs are stored as their SHA-256.
"""
import hashlib, hmac, json, os, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ACVP_COMMIT = "c719d09ba78c58c8a2083f0967c23fafb2e088bc"
ACVP_URL = "https://raw.githubusercontent.com/usnistgov/ACVP-Server/" + ACVP_COMMIT + "/gen-val/json-files/{}/internalProjection.json"
ACVP_DIR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/acvp"


def acvp(name):
    path = os.path.join(ACVP_DIR, name + ".json")
    if not os.path.exists(path):
        os.makedirs(ACVP_DIR, exist_ok=True)
        urllib.request.urlretrieve(ACVP_URL.format(name), path)
    with open(path) as f:
        return json.load(f)


def sha256(b):
    return hashlib.sha256(b).hexdigest()


def main():
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives.asymmetric import ec

    v = {}
    abc = b"abc"
    v["sha384_abc"] = hashlib.sha384(abc).hexdigest()
    v["sha512_abc"] = hashlib.sha512(abc).hexdigest()
    v["sha3_256_abc"] = hashlib.sha3_256(abc).hexdigest()
    v["sha3_512_abc"] = hashlib.sha3_512(abc).hexdigest()

    # RFC 4231 test case 2.
    key, msg = b"Jefe", b"what do ya want for nothing?"
    v["hmac_key"], v["hmac_msg"] = key.hex(), msg.hex()
    for a in ("sha256", "sha384", "sha512"):
        v["hmac_" + a] = hmac.new(key, msg, a).hexdigest()

    # HKDF-SHA-384 (SP 800-56C two-step), fixed inputs.
    ikm, salt, info = bytes(range(32)), bytes(range(100, 116)), b"Seachest CAST"
    v["hkdf_ikm"], v["hkdf_salt"], v["hkdf_info"] = ikm.hex(), salt.hex(), info.hex()
    v["hkdf_sha384_48"] = HKDF(hashes.SHA384(), 48, salt, info).derive(ikm).hex()

    # The SP 800-56C one-step KDF with SHA-384 (Option 1), written out over hashlib: 64
    # bytes, two hash blocks, so the counter's increment is covered.
    kda_z = bytes((0x5A + 13 * i) & 0xFF for i in range(48))
    kda_fixed = b"Seachest one-step KDF known answer" + bytes(range(16))
    blocks = b"".join(hashlib.sha384(c.to_bytes(4, "big") + kda_z + kda_fixed).digest() for c in (1, 2))
    v["kda_z"], v["kda_fixed"] = kda_z.hex(), kda_fixed.hex()
    v["kda_sha384_64"] = blocks[:64].hex()

    # PBKDF2-HMAC-SHA-512.
    pw, psalt = b"Seachest password", b"sixteen byte slt"
    v["pbkdf2_password"], v["pbkdf2_salt"] = pw.hex(), psalt.hex()
    v["pbkdf2_sha512_2_64"] = hashlib.pbkdf2_hmac("sha512", pw, psalt, 2, 64).hex()
    v["pbkdf2_sha256_3_32"] = hashlib.pbkdf2_hmac("sha256", pw, psalt, 3, 32).hex()

    # AES-256-GCM.
    gkey, giv, gaad, gpt = bytes(range(32, 64)), bytes(range(12)), b"Seachest aad", b"Seachest known-answer plaintext."
    v["gcm_key"], v["gcm_iv"], v["gcm_aad"], v["gcm_pt"] = gkey.hex(), giv.hex(), gaad.hex(), gpt.hex()
    v["gcm_sealed"] = AESGCM(gkey).encrypt(giv, gpt, gaad).hex()

    # AES-256 key wrapping, KW (40 bytes: the services' wrapped-key payload size) and KWP
    # (20 bytes, so the padding is exercised).
    from cryptography.hazmat.primitives.keywrap import aes_key_wrap, aes_key_wrap_with_padding
    kkey, kpay, kpad = bytes(range(64, 96)), b"Seachest KW known-answer payload, 40 B..", b"Seachest KWP payload"
    assert len(kpay) == 40 and len(kpad) == 20
    v["kw_key"], v["kw_payload"], v["kwp_payload"] = kkey.hex(), kpay.hex(), kpad.hex()
    v["kw_wrapped"] = aes_key_wrap(kkey, kpay).hex()
    v["kwp_wrapped"] = aes_key_wrap_with_padding(kkey, kpad).hex()

    # AES-256-CMAC (SP 800-38B): NIST's CMAC-AES sample, a 256-bit key, a 128-bit tag and a
    # message of several blocks with an incomplete last block (K2), cross-checked with the
    # cryptography package; and a one-block message (K1), from the cryptography package.
    from cryptography.hazmat.primitives.cmac import CMAC
    from cryptography.hazmat.primitives.ciphers import algorithms as _alg

    def cmac(key, msg):
        c = CMAC(_alg.AES(key))
        c.update(msg)
        return c.finalize()
    cm = acvp("CMAC-AES-1.0")
    grp = next(g for g in cm["testGroups"] if g["direction"] == "gen" and g["keyLen"] == 256
               and g["macLen"] == 128 and g["msgLen"] % 128 != 0 and g["msgLen"] > 128)
    t = grp["tests"][0]
    ckey, cmsg = bytes.fromhex(t["key"]), bytes.fromhex(t["message"])
    assert cmac(ckey, cmsg).hex().upper() == t["mac"].upper(), "cryptography disagrees with NIST's CMAC sample"
    v["cmac_key"], v["cmac_msg"], v["cmac_tag"] = ckey.hex(), cmsg.hex(), t["mac"].lower()
    v["cmac_block"] = bytes(range(16)).hex()
    v["cmac_block_tag"] = cmac(ckey, bytes(range(16))).hex()

    # RSA signature verification: the first passing case of NIST's 2048-bit RSASSA-PKCS1-v1_5
    # SHA2-256 SigVer group, cross-checked with the cryptography package.
    from cryptography.hazmat.primitives.asymmetric import rsa as _rsa, padding as _pad
    from cryptography.hazmat.primitives import hashes as _h
    rv = acvp("RSA-SigVer-FIPS186-5")
    rg = next(g for g in rv["testGroups"] if g["sigType"] == "pkcs1v1.5" and g["modulo"] == 2048 and g["hashAlg"] == "SHA2-256")
    rt = next(t for t in rg["tests"] if t["testPassed"])
    rpub = _rsa.RSAPublicNumbers(int(rg["e"], 16), int(rg["n"], 16)).public_key()
    rpub.verify(bytes.fromhex(rt["signature"]), bytes.fromhex(rt["message"]), _pad.PKCS1v15(), _h.SHA256())
    v["rsa_n"], v["rsa_e"] = rg["n"].lower(), rg["e"].lower().lstrip("0")
    if len(v["rsa_e"]) % 2:
        v["rsa_e"] = "0" + v["rsa_e"]
    v["rsa_msg"], v["rsa_sig"] = rt["message"].lower(), rt["signature"].lower()

    # ECDH P-384: Z = x(d * Q).
    d1 = int("9BD46EC0F01B601562C72809EEECA710D05220A4E665E141A36F968E701C52EADA6C3842BFDC036D95C1D46B5EA4B08E", 16)
    d2 = int("3B5C1A8F2D4E6A7B8C9D0E1F2A3B4C5D6E7F8091A2B3C4D5E6F708192A3B4C5D6E7F8091A2B3C4D5E6F70819", 16)
    k1 = ec.derive_private_key(d1, ec.SECP384R1())
    k2 = ec.derive_private_key(d2, ec.SECP384R1())
    q2 = k2.public_key().public_numbers()
    v["ecdh_d"] = "%096x" % d1
    v["ecdh_qx"], v["ecdh_qy"] = "%096x" % q2.x, "%096x" % q2.y
    v["ecdh_z"] = k1.exchange(ec.ECDH(), k2.public_key()).hex()

    # ECDSA P-384 with SHA2-384: the first ACVP SigGen case of that group.
    sg = acvp("ECDSA-SigGen-FIPS186-5")
    grp = next(g for g in sg["testGroups"] if g["curve"] == "P-384" and g["hashAlg"] == "SHA2-384")
    t = grp["tests"][0]
    v["ecdsa_d"], v["ecdsa_qx"], v["ecdsa_qy"] = grp["d"].lower(), grp["qx"].lower(), grp["qy"].lower()
    v["ecdsa_msg"], v["ecdsa_k"], v["ecdsa_r"], v["ecdsa_s"] = t["message"].lower(), t["k"].lower(), t["r"].lower(), t["s"].lower()
    pub = ec.EllipticCurvePublicNumbers(int(grp["qx"], 16), int(grp["qy"], 16), ec.SECP384R1()).public_key()
    from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
    pub.verify(encode_dss_signature(int(t["r"], 16), int(t["s"], 16)), bytes.fromhex(t["message"]), ec.ECDSA(hashes.SHA384()))

    # ECDSA P-256 with SHA2-256: the first ACVP SigGen case of that group.
    grp = next(g for g in sg["testGroups"] if g["curve"] == "P-256" and g["hashAlg"] == "SHA2-256")
    t = grp["tests"][0]
    v["ecdsa256_d"], v["ecdsa256_qx"], v["ecdsa256_qy"] = grp["d"].lower(), grp["qx"].lower(), grp["qy"].lower()
    v["ecdsa256_msg"], v["ecdsa256_k"], v["ecdsa256_r"], v["ecdsa256_s"] = t["message"].lower(), t["k"].lower(), t["r"].lower(), t["s"].lower()
    pub = ec.EllipticCurvePublicNumbers(int(grp["qx"], 16), int(grp["qy"], 16), ec.SECP256R1()).public_key()
    pub.verify(encode_dss_signature(int(t["r"], 16), int(t["s"], 16)), bytes.fromhex(t["message"]), ec.ECDSA(hashes.SHA256()))

    # ECDH P-256: Z = x(d * Q).
    d1 = int("C88F01F510D9AC3F70A292DAA2316DE544E9AAB8AFE84049C62A9C57862D1433", 16)
    d2 = int("1B2C3D4E5F60718293A4B5C6D7E8F90A1B2C3D4E5F60718293A4B5C6D7E8F90A", 16)
    k1 = ec.derive_private_key(d1, ec.SECP256R1())
    k2 = ec.derive_private_key(d2, ec.SECP256R1())
    q2 = k2.public_key().public_numbers()
    v["ecdh256_d"] = "%064x" % d1
    v["ecdh256_qx"], v["ecdh256_qy"] = "%064x" % q2.x, "%064x" % q2.y
    v["ecdh256_z"] = k1.exchange(ec.ECDH(), k2.public_key()).hex()

    # CTR_DRBG AES-256 with the derivation function, without prediction resistance, with a reseed.
    dr = acvp("ctrDRBG-1.0")
    grp = next(g for g in dr["testGroups"] if g["mode"] == "AES-256" and g["derFunc"] and not g["predResistance"] and g["reSeed"])
    t = grp["tests"][0]
    other = t["otherInput"]
    assert [o["intendedUse"] for o in other] == ["reSeed", "generate", "generate"], other
    v["drbg_entropy"], v["drbg_nonce"], v["drbg_perso"] = t["entropyInput"].lower(), t["nonce"].lower(), t["persoString"].lower()
    v["drbg_reseed_entropy"], v["drbg_reseed_addl"] = other[0]["entropyInput"].lower(), other[0]["additionalInput"].lower()
    v["drbg_addl1"], v["drbg_addl2"] = other[1]["additionalInput"].lower(), other[2]["additionalInput"].lower()
    v["drbg_bytes"] = str(grp["returnedBitsLen"] // 8)
    v["drbg_returned"] = t["returnedBits"].lower()

    # ML-KEM-1024.
    kg = acvp("ML-KEM-keyGen-FIPS203")
    t = next(g for g in kg["testGroups"] if g["parameterSet"] == "ML-KEM-1024")["tests"][0]
    v["mlkem_d"], v["mlkem_z"] = t["d"].lower(), t["z"].lower()
    v["mlkem_keygen_sha256"] = sha256(bytes.fromhex(t["ek"]) + bytes.fromhex(t["dk"]))
    ed = acvp("ML-KEM-encapDecap-FIPS203")
    t = next(g for g in ed["testGroups"] if g["parameterSet"] == "ML-KEM-1024" and g["function"] == "encapsulation")["tests"][0]
    v["mlkem_ek"], v["mlkem_dk"], v["mlkem_m"] = t["ek"].lower(), t["dk"].lower(), t["m"].lower()
    v["mlkem_encaps_sha256"] = sha256(bytes.fromhex(t["c"]) + bytes.fromhex(t["k"]))
    v["mlkem_k"] = t["k"].lower()

    # ML-DSA-87.
    kg = acvp("ML-DSA-keyGen-FIPS204")
    t = next(g for g in kg["testGroups"] if g["parameterSet"] == "ML-DSA-87")["tests"][0]
    v["mldsa_xi"] = t["seed"].lower()
    v["mldsa_keygen_sha256"] = sha256(bytes.fromhex(t["pk"]) + bytes.fromhex(t["sk"]))
    sg = acvp("ML-DSA-sigGen-FIPS204")
    grp = next(g for g in sg["testGroups"] if g["parameterSet"] == "ML-DSA-87" and g["deterministic"]
               and g["signatureInterface"] == "external" and g["preHash"] == "pure")
    t = min(grp["tests"], key=lambda t: len(t["message"]) + len(t["context"]))
    v["mldsa_pk"], v["mldsa_sk"] = t["pk"].lower(), t["sk"].lower()
    v["mldsa_msg"], v["mldsa_ctx"] = t["message"].lower(), t["context"].lower()
    v["mldsa_sig_sha256"] = sha256(bytes.fromhex(t["signature"]))

    core = ("sha384_", "sha512_", "hmac_", "hkdf_", "pbkdf2_", "drbg_", "kda_")
    header = ["// Generated by tests/seachest/api/gen_casts.py; do not edit by hand. Sources:",
              "// hashlib/hmac (SHA-2, SHA-3, HMAC: RFC 4231 case 2, PBKDF2), the cryptography package",
              "// (HKDF, AES-256-GCM, AES-256 KW/KWP, ECDH P-256/P-384) and NIST ACVP-Server " + ACVP_COMMIT[:12],
              "// (CTR_DRBG, ECDSA P-256/P-384, ML-KEM-1024, ML-DSA-87). Long outputs are stored as SHA-256.",
              "// fmt: off",
              ""]
    files = {
        "core_kat.cap": ["// Seachest internal: known answers for the core self-tests in selftest.cap (SHA-2,",
                         "// HMAC, HKDF, PBKDF2, CTR_DRBG, one-step KDF), which the hash and password builtins also run."] + header,
        "cast_data.cap": ["// Seachest internal: known answers for the other self-tests (CASTs) in api.cap."] + header,
    }
    for name in sorted(v):
        dest = "core_kat.cap" if name.startswith(core) else "cast_data.cap"
        files[dest].append(f"string sc_kat_{name}() {{ return \"{v[name]}\"; }}")
    for dest, lines in files.items():
        with open(os.path.join(ROOT, "lib/seachest", dest), "w") as f:
            f.write("\n".join(lines) + "\n")
    print(f"wrote {len(v)} known answers to lib/seachest/core_kat.cap and lib/seachest/cast_data.cap")


if __name__ == "__main__":
    main()
