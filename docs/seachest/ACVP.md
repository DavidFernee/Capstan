# Seachest and NIST's Automated Cryptographic Validation Protocol (ACVP)

FIPS 140-3 validation of a module (CMVP) requires a CAVP certificate for every approved
algorithm it uses. CAVP certificates are earned by answering test vectors that NIST's ACVP
server sends. This document records what Seachest asks the server to test, how its harness
answers, and how far the answers have been checked before any session with NIST.

## What Seachest registers

[`tools/seachest/acvp/registration.json`](../../tools/seachest/acvp/registration.json) is
the capability registration. It claims only what Seachest's approved services use, within
the limits `lib/seachest/` enforces:

| Algorithm | Registered | Limit it follows |
| --- | --- | --- |
| SHA2-256, SHA2-384, SHA2-512 | byte-oriented messages, 0–65,536 bits; Monte Carlo test | `seachest_digest` |
| SHA3-256, SHA3-512 | byte-oriented messages, 0–65,536 bits; Monte Carlo test | `seachest_digest` |
| HMAC-SHA2-256/384/512 | key 112–8,192 bits; tag 128 bits to the full length | `SEACHEST_MIN_MAC_KEY`, `SEACHEST_MAX_MAC_KEY`, `SEACHEST_MIN_MAC_TAG` |
| ACVP-AES-GCM | AES-256, 96-bit IV made by the module (8.2.2), 128-bit tag; encrypt and decrypt | `sc_gcm_refusal`; the IV is never caller-chosen |
| ACVP-AES-KW | AES-256, forward cipher wrapping (`kwCipher` "cipher"), encrypt and decrypt; payload 128–4,096 bits in steps of 64 | `sc_kw_wrap_refusal`, `sc_kw_unwrap_refusal` (`SC_KW_MIN_PAYLOAD`, `SC_KW_MAX_PAYLOAD`); the wrap services' 320-bit payload (`SEACHEST_WRAPPED_KEY_BYTES` less one semiblock) lies within it |
| ctrDRBG (SP 800-90A r1) | AES-256 with the derivation function, with and without prediction resistance, reseed | `SC_DRBG_MIN_ENTROPY` (256 bits), `SC_DRBG_MIN_NONCE` (128 bits). The module's own instantiation uses 512 bits of entropy input and of nonce and a personalisation string of at most 512 bits (`SC_DRBG_MAX_PERSO`), all registered; `vectors/local` checks those lengths |
| PBKDF | HMAC-SHA2-256 and HMAC-SHA2-512; password 8–128 bytes, salt 128–4,096 bits; output 112–256 bits with 1,000–600,000 iterations (`hash_password()` uses 600,000), or 264–4,096 bits with 1,000–37,500 iterations | `seachest_pbkdf2`, `SEACHEST_PBKDF2_REG_*`; approved only in these ranges. The work limit (`SC_PBKDF2_MAX_WORK`) accepts more for some longer outputs (a SHA-512 output of 33–64 bytes is one block); those results are not approved |
| CMAC-AES (SP 800-38B) | AES-256, generate and verify, 128-bit tags, messages of 0–65,536 bits | `seachest_cmac`, `seachest_cmac_verify`; the key is 256 bits and the tag 128 (`SC_CMAC_KEY_BYTES`, `SC_CMAC_TAG_BYTES`) |
| ACVP-AES-GMAC (SP 800-38D) | AES-256, 96-bit IV made by the module, 128-bit tag, no payload; generate and verify | `seachest_gmac`, `seachest_gmac_verify` |
| KDA OneStep (SP 800-56C r2) | auxiliary function SHA2-384 only (Option 1, no salt); hybrid shared secret Z ‖ T; Z of 224–65,536 bits; L = 2,048 bits | `seachest_kdf` and the key-establishment services' derivation; approved only with 224–65,536 bits of shared secret and at most 2,048 bits of output (the same constants as HKDF) |
| KDA HKDF (SP 800-56C r2) | HMAC-SHA2-256/384/512, default or random salt, hybrid shared secret Z ‖ T; Z of 224–65,536 bits; L = 2,048 bits | `seachest_hkdf`; approved only with 224–65,536 bits of input (`SEACHEST_MIN_APPROVED_KDF_INPUT`, `SEACHEST_MAX_APPROVED_KDF_INPUT`) and at most 2,048 bits of output. The KEM's derivation uses its own fixed-info encoding (Security Policy §13, item 9) |
| ECDSA (FIPS 186-5) | keyGen by testing candidates, keyVer, sigGen and sigVer: P-256 with SHA2-256, P-384 with SHA2-384 | `seachest_sign`, `seachest_verify` |
| RSA sigVer (FIPS 186-5) | verification only: PKCS#1 v1.5 and PSS (MGF1, salt as long as the hash) with SHA2-256, SHA2-384 and SHA2-512; 2048-, 3072- and 4096-bit moduli; random public exponents | `seachest_rsa_verify`; until the end of 2030 (ISM-0476) |
| KAS-ECC-SSC (SP 800-56A r3) | One-Pass DH, C(1e, 1s): the module's ephemeral-static key establishment; P-256 and P-384, initiator (ephemeral key) and responder (static key) | `seachest_kem_*` (the ECDH kinds and the hybrid's ECDH half) |
| ML-KEM (FIPS 203) | ML-KEM-1024: keyGen, encapsulation, decapsulation, both key checks | `seachest_kem_*` |
| ML-DSA (FIPS 204) | ML-DSA-87: keyGen; hedged signing and verification, pure, with a context of 0–255 bytes | `seachest_sign`, `seachest_verify` |

Not registered, because Seachest does not offer them: SHA-1, SHA-224, SHA-512/t, SHA3-224
and SHA3-384, bit-oriented messages, large-data hash tests, AES-128/192, other GCM IV or tag
lengths, caller-chosen GCM IVs, AES-128/192 key wrapping, key wrapping with the inverse
cipher, KWP (implemented in `kw.cap` and self-tested, but offered by no service), PBKDF2 with SHA2-384, multi-expansion KDA, curves other than
P-256 and P-384, ECDSA with other hashes, ML-KEM-512/768, ML-DSA-44/65, deterministic or
HashML-DSA signing, and the ML-DSA internal interface. (The harness still answers several of
these, such as ML-KEM-512/768 and ML-DSA-44/65 and the internal interface, as extra evidence
that the shared code is right; they are not claimed. The same holds for ACVP-AES-KWP.)

## How the harness answers

- [`tests/seachest/acvp/runner.cap`](../../tests/seachest/acvp/runner.cap) is the module
  side: one request per line on standard input, one answer per line on standard output.
  Wherever an answer needs nothing secret, it goes through the public services in
  `lib/seachest/api.cap`, the code paths programs use. It calls the internals only where
  ACVP needs what the services rightly never give out or take in: a private key (ECDSA
  keyGen, KAS validation), caller-chosen randomness (the DRBG's entropy input, ML-KEM's
  seeds and m, ML-DSA's seed), or ML-DSA's internal interface; and for the parameter sets
  Seachest does not offer (ML-KEM-512/768, ML-DSA-44/65), which it answers as extra evidence
  that the shared code is right. It is a build of Seachest's own tests, so it is compiled
  by the test compiler (`build/capstanc-test`) with `--seachest-tests`.
- [`tools/seachest/acvp/acvp.py`](../../tools/seachest/acvp/acvp.py) turns an ACVP prompt
  into requests and assembles the ACVP response (`acvp.py answer RUNNER prompt.json
  response.json`). As in libacvp's harness for OpenSSL, the KDA's fixed info is assembled
  by the harness, because Seachest's KDF services take the fixed info ready-made. A
  hybrid's auxiliary secret T goes into the fixed info where the pattern names `t`, and is
  appended to Z otherwise (Z' = Z ‖ T). NIST's sample has no SHA2-384 one-step groups, so
  its SHA2-512 groups check the construction through the module's internal function (the
  runner's operation 20), and a local SHA2-384 set checks the service.
  Groups outside the registration are reported as skipped, with the reason, never as
  passed.
- `acvp.py check RUNNER DIR...` answers a vector set and compares the result with the
  expected results. Answers that depend on the module's own randomness (ECDSA keys and
  signatures, the GCM IV, KAS AFT, hedged ML-DSA) are checked with a second implementation,
  [pyca/cryptography](https://cryptography.io/), never with Seachest itself.

## Results before any NIST session

NIST publishes one sample vector set per algorithm (`gen-val/json-files` in
[usnistgov/ACVP-Server](https://github.com/usnistgov/ACVP-Server)). On 2 December 2026 the
native build, which is the build intended for validation (nothing is validated yet), answered every test in those samples that is
within Seachest's scope, and the local gap sets described below, with no failures:

| Vector set | Tests passed |
| --- | ---: |
| SHA2-256, SHA2-384, SHA2-512 (Monte Carlo included) | 513, 133, 1,025 |
| SHA3-256, SHA3-512 (Monte Carlo included) | 152, 87 |
| HMAC-SHA2-256, -384, -512 | 225, 150, 150 |
| ctrDRBG (AES-256 groups with the derivation function; 8 December 2026) | 30 |
| ECDSA keyGen, keyVer, sigGen, sigVer (P-256, P-384) | 6, 6, 40, 7 |
| ML-KEM keyGen, encapDecap (all three parameter sets) | 75, 165 |
| ML-DSA keyGen, sigGen, sigVer (all three parameter sets) | 75, 270, 135 |
| KDA HKDF (SHA2-256/384/512 groups) | 300 |
| KDA OneStep (SHA2-512 groups, through the internal function; 8 December 2026) | 50 |
| Local: AES-256-GCM, KAS-ECC-SSC One-Pass DH P-256/P-384, PBKDF2 SHA2-256/512 | 64, 48, 12 |
| Local: CTR_DRBG AES-256 at the module's own lengths (8 December 2026) | 48 |
| CMAC-AES (AES-256 groups, generate and verify; 8 December 2026) | 252 |
| Local: KDA OneStep SHA2-384, with and without a hybrid T (8 December 2026) | 24 |
| Local: AES-GMAC AES-256 with the module's IV, generate and verify (8 December 2026) | 48 |
| RSA sigVer (PKCS#1 v1.5 SHA2-256 groups at 2048 bits; 8 December 2026) | 18 |
| Local: RSA sigVer, PKCS#1 v1.5 SHA2-384/512 and PSS SHA2-256/384/512 at 2048, 3072 and 4096 bits (8 December 2026) | 90 |
| **Total** | **4,198** |

On 7 December 2026 the native and C builds also answered every AES-256 forward-cipher test
in NIST's ACVP-AES-KW-1.0 and ACVP-AES-KWP-1.0 samples (1,200 each, wrap and unwrap, the
unwrap cases that must fail included), with no failures; the other key sizes and the
inverse-cipher groups were skipped, as outside Seachest. These are not in the total above.

Hedged ML-DSA signing was run both ways: replaying NIST's rnd (the signature must match
exactly) and with the module drawing rnd from its DRBG (the signature verified by
pyca/cryptography, which rejects a corrupted signature).

NIST's sample draw happens to contain no AES-256-GCM, no PBKDF2 with SHA2-256 or SHA2-512
and no One-Pass DH ECDH on P-256 or P-384. [`local_vectors.py`](../../tools/seachest/acvp/local_vectors.py)
writes those sets in the ACVP layout from a fixed seed, with every answer computed by
pyca/cryptography, including tampered GCM ciphertexts, tags and AAD, and wrong shared
secrets. They are a cross-check, not NIST's vectors.

To repeat the run against the full samples:

```sh
git clone --depth 1 --filter=blob:none --sparse https://github.com/usnistgov/ACVP-Server.git
(cd ACVP-Server && git sparse-checkout set gen-val/json-files)
build/capstanc-test native --seachest-tests -o runner --rt lib/native/rt.cap lib/seachest/api.cap tests/seachest/acvp/runner.cap && chmod +x runner
cd ACVP-Server/gen-val/json-files
SEACHEST_ACVP_OWN_RANDOMNESS=1 python3 -I path/to/tools/seachest/acvp/acvp.py check path/to/runner SHA2-256-1.0 ...
```

`tests/seachest/acvp/check.py`, run by `tests/run.sh`, answers a subset of the samples
(cut by [`trim.py`](../../tools/seachest/acvp/trim.py)) and the local sets with the C and the
native build on every change.

## What remains for CAVP certificates

1. **ACVP credentials.** NIST issues demo-server access (certificate and TOTP seed) on
   request; production access goes through a CST laboratory.
2. **An upload client.** A session logs in, registers `registration.json`, downloads each
   vector set, runs `acvp.py answer`, and uploads the responses. libacvp, or a small client
   following the ACVP protocol, can do this; it is not yet written.
3. **Operational environment.** The certificates name the environment that ran the vectors
   (the native backend on Linux x86-64), so the session must run on the environment the
   Security Policy names.
