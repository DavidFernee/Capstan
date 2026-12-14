# Seachest FIPS 140-3 Non-Proprietary Security Policy (draft)

> **Draft for review: not submitted.** This draft follows the section order of NIST SP
> 800-140B (ISO/IEC 19790:2012 Annex B). It describes Seachest 0.3.0 as built today.
> Bracketed items such as "[CAVP A-number]" are filled in when they exist. Section 13
> lists what must be resolved before a laboratory could submit it. Design rationale is in
> [SEACHEST-CRYPTO-MODULE.md](../architecture/SEACHEST-CRYPTO-MODULE.md); the programmer's
> view is in [GUIDE.md](GUIDE.md).

## 1. General

Seachest is the cryptographic module of the Capstan programming language. It is a
**software module**, written in Capstan and compiled by Capstan's native x86-64 backend
into the executable of every program that uses it.

| ISO/IEC 19790 area | Security level |
| --- | --- |
| 1 Cryptographic module specification | 1 |
| 2 Cryptographic module interfaces | 1 |
| 3 Roles, services and authentication | 1 |
| 4 Software/firmware security | 1 |
| 5 Operational environment | 1 |
| 6 Physical security | not applicable (software module) |
| 7 Non-invasive security | not applicable (no claim; see §8) |
| 8 Sensitive security parameter management | 1 |
| 9 Self-tests | 1 |
| 10 Life-cycle assurance | 1 |
| 11 Mitigation of other attacks | not applicable (no claim) |
| **Overall** | **1** |

## 2. Cryptographic module specification

### 2.1 Module and boundary

- **Name and version:** Seachest 0.3.0.
- **Type:** software; multi-chip standalone embodiment (the general-purpose computer that
  runs it).
- **Cryptographic boundary:** the machine code and constant data that Capstan's native
  backend emits for the source files in `lib/seachest/`. That is one contiguous code
  region and one contiguous data region of the program's executable, which the backend
  emits as a unit. The integrity test (§5) covers these regions, together with the ELF
  headers, the rest of the executable's code and its other build-time data (open item 3
  lists exactly what).
- **Tested operational environment's physical perimeter (TOEPP):** the general-purpose
  computer.
- **Outside the boundary:** the rest of the Capstan program, the Capstan runtime
  (allocation and collection, input/output), the operating system and its random-number
  interface, and every caller.

The module contains no non-approved algorithm (§2.3). It has two non-approved services: the
known-answer-test handle, `seachest_open_known_answer_test(entropy, nonce)`, which seeds
the DRBG from caller-supplied bytes so that tests are reproducible, and the handle-free
digest, `seachest_sha256_unapproved(msg)` (§4), which runs SHA-256's known-answer test but no
integrity test. Every result from the first reports `approved = false`; the second's result has
no approved field (§4). Whether a production
build may keep the known-answer-test handle is open item 8 in §13.

### 2.2 Approved algorithms

| Algorithm | Standard | Modes, sizes, use | CAVP |
| --- | --- | --- | --- |
| SHA-256, SHA-384, SHA-512 | FIPS 180-4 | digest; byte-oriented | [A-number] |
| SHA3-256, SHA3-512 | FIPS 202 | digest; byte-oriented | [A-number] |
| SHAKE128, SHAKE256 | FIPS 202 | inside ML-KEM and ML-DSA only | (with ML-KEM/ML-DSA) |
| AES-256-CMAC | FIPS 197, SP 800-38B | MAC; 256-bit keys; 128-bit tags | [A-number] |
| AES-GMAC (AES-256) | FIPS 197, SP 800-38D | MAC: GCM with no plaintext, under an AEAD key; the module's 96-bit IV; 128-bit tag | [A-number] |
| HMAC-SHA-256/384/512 | FIPS 198-1 | MAC (`seachest_mac_*`, withdrawn: see §13); keys of 112–8,192 bits; tags of 128 bits to full length | [A-number] |
| AES-256-GCM | FIPS 197, SP 800-38D | authenticated encryption; 96-bit IV generated inside the module from the DRBG (SP 800-38D §8.2.2); 128-bit tag | [A-number] |
| CTR_DRBG (AES-256) | SP 800-90A Rev. 1 | random bits; with the derivation function; reseed; prediction resistance available; seeded from Seachest's own entropy source (SP 800-90B, [ESV number]) | [A-number] |
| KDA, one-step (Option 1, H = SHA-384) | SP 800-56C Rev. 2 | key derivation (`seachest_kdf`); the key-establishment KDF, including the hybrid's Z ‖ T | [A-number] |
| KDA, HKDF (two-step) | SP 800-56C Rev. 2 | key derivation with HMAC-SHA-256/384/512 (`seachest_hkdf`, withdrawn: see §13) | [A-number] |
| PBKDF2 | SP 800-132 | HMAC-SHA-256/512; at least 1,000 iterations; salt at least 128 bits | [A-number] |
| ECDSA | FIPS 186-5 | P-256 with SHA-256, P-384 with SHA-384: key generation (testing candidates), public-key validation, signature generation and verification | [A-number] |
| RSA signature verification | FIPS 186-5 | verification only (no signing, key generation or encryption): PKCS#1 v1.5 and PSS with SHA-256/384/512; moduli of 2048 to 4096 bits, approved at 2048, 3072 and 4096; removed at the end of 2030 (ISM-0476) | [A-number] |
| KAS-ECC-SSC | SP 800-56A Rev. 3 | One-Pass Diffie-Hellman, C(1e, 1s), P-256 and P-384, with full public-key validation; the shared secret only ever enters the KDF | [A-number] |
| ML-KEM-1024 | FIPS 203 | key generation, encapsulation, decapsulation, encapsulation- and decapsulation-key checks | [A-number] |
| ML-DSA-87 | FIPS 204 | key generation; hedged signing and verification, pure, with a context of 0–255 bytes | [A-number] |

The algorithms and parameters above are those in Seachest's ACVP registration
([`tools/seachest/acvp/registration.json`](../../tools/seachest/acvp/registration.json));
how they were tested before any CAVP session is recorded in [ACVP.md](ACVP.md).

**Key establishment.** Two schemes, each in key-encapsulation form:

- **One-Pass DH** (P-256 or P-384) followed by the SP 800-56C KDF.
- **ML-KEM-1024** followed by the same KDF.
- **The default, a hybrid:** P-384 One-Pass DH and ML-KEM-1024. The ECDH shared secret is Z
  and the ML-KEM shared secret is T, both inputs to one SP 800-56C KDF (Z ‖ T). The KDF is
  the one-step KDF with SHA-384, with fixed info "Seachest key establishment v2" ‖ kind ‖
  L ‖ recipient public key ‖ ciphertext ‖ caller info (every kind uses SHA-384).

**Hybrid signatures.** The default signature is ECDSA P-384 together with ML-DSA-87.

- Both halves sign one bound message: a label ‖ SHA-384(public key) ‖ the context length
  ‖ the context ‖ the message.
- The composite verifies only if both halves do.

### 2.3 Non-approved algorithms

None. SipHash, used by the Capstan runtime for hash-table keys, is outside the boundary
and is not a security function.

## 3. Cryptographic module interfaces

The module is a library inside the calling program's process. Its interfaces are the
functions of [`lib/seachest/api.cap`](../../lib/seachest/api.cap), with these logical
roles:

| ISO/IEC 19790 interface | Seachest |
| --- | --- |
| Data input | the byte-list arguments of service calls: messages, plaintext, ciphertext, associated data, public keys, salts, info |
| Data output | the byte lists in `Ok` results: digests, tags, ciphertexts, signatures, plaintexts, derived keys, random bytes |
| Control input | the service called, the module handle, algorithm and key-kind constants, opaque key values, lengths |
| Status output | `Error(reason)` results, the approved-service indicator in every `Ok`, and `seachest_status` |
| Control output | none |

The language enforces the interfaces:

- **Results must be handled.** Every service result is an enum with an `Error` variant,
  and the checker rejects a `match` that does not handle every variant.
- **Internals are unreachable.** Only Seachest's public files, `lib/seachest/api.cap` and
  `lib/seachest/sha256_public.cap` (the handle-free digest), may be used from outside
  `lib/seachest/`. api.cap's helpers are `private`, and the checker rejects any call into the
  other files from outside (CWE-284), `sc_sha256` included.
- **Restricted builtins.** The ones that serve the module (`os_random_bytes` and the
  process-flag and integrity builtins) may be called only from `lib/seachest/`.

## 4. Roles, services and authentication

**Roles.** There is no operator authentication (Level 1). Two roles are implicit in the
call:

- the **Crypto Officer**, who builds and installs the program carrying the module, and
  may call the self-test and zeroise services;
- the **User**, who calls the cryptographic services.

**Approved-service indicator.** Every `Ok` result carries `approved: bool`. It is true when
all of the following hold:

- the algorithm is approved (all are);
- the handle came from `seachest_open()` or `seachest_open_digests()`, not a test
  constructor, and is operational (neither zeroised nor in the error state);
- the key, if any, was made or imported by that same handle;
- the integrity test has verified the sealed image (native build);
- the parameters are within those registered for CAVP testing: for the one-step KDF
  (`seachest_kdf`) and HKDF, 224 to 65,536 bits of shared secret and at most 2,048 bits of
  output;
  for PBKDF2 an 8–128-byte
  password, a 16–512-byte salt, at most 512 bytes of output, and at most 600,000 iterations
  for an output of up to 32 bytes or 37,500 for a longer one;
- for AES-GCM sealing, the key was made by the module and no copy of it can seal
  elsewhere, so the module counts its invocations against the 2^32 limit for random IVs
  (SP 800-38D §8.3, IG C.H). That covers keys from `seachest_aead_key_generate` and the
  sender's key from `seachest_kem_encapsulate_aead`. The receiver's key from
  `seachest_kem_decapsulate_aead` is the same key, so it cannot seal at all: only the
  sender's seals exist, and the sender's handle counts them. Its key is derived under its
  own label (algorithm identifier), so no service gives it out as bytes. An imported key may seal, but those
  results are not approved: the module cannot count seals made under other imports of the
  same key.

A C build, which carries no sealed image, could never be the validated module, so its
results always report `approved = false`. Nor could a build compiled with `--seachest-tests`
(Seachest's own tests, built only by the test compiler `build/capstanc-test`; the production
compiler has no such option): it may reach the module's internals and its test services, so
every result it reports, the builtins' indicator included, is `approved = false`. No other
build reaches the internals (see the compiler below). The compiler fixes this when it compiles the program (the
`seachest_test_build()` builtin becomes a constant), so no run-time setting changes it.
Seachest's tests read what a validated build would report through
`seachest_approved_for_test()` and `seachest_builtins_approved_for_test()`, which only such
a build may call (CWE-489).

*(Draft pending the review session's sign-off after independent review, #1033.)* **The handle-free digest.**
`seachest_sha256_unapproved(msg)`, in its own public file `lib/seachest/sha256_public.cap`,
gives a SHA-256 digest with no module handle: it needs no DRBG, no entropy source and no
integrity test, and it does not load `api.cap`. Before every digest it refuses if the module is
in the process-wide error state, runs SHA-256's known-answer test (the "abc" vector of the
SHA-256 CAST) and checks the input as `seachest_sha256` does (at most 64 MiB of bytes). A failed
known-answer test puts the module in the process-wide error state, as a handle's failed self-test
does. The digest is `sc_sha256`, the module's one SHA-256 implementation. Its result is never
approved: no integrity test vouches for the code that computed it, and its result type,
`SeachestUnapprovedDigest.Ok(digest)`, has no approved field to set. It is the one production
service that outputs data before the integrity test; the test handles do too, in test builds
only (§10, "Data output before the integrity test"; §13, item 10). (The
known-answer test runs before each digest, not once per process, because the process-wide flags
have no free bit.)

The Capstan compiler is an ordinary caller of the module: it hashes (pinning Seachest's files,
checking its privileged modules' pins, sealing native images) through
`seachest_sha256_unapproved`, and any refusal stops the build (decisions 12 and 13, 13 December
2026). It has no privilege to reach the internals; the former one (`PRIV_SEACHEST_INTERNAL`,
three compiler modules calling `sc_sha256`) was removed. The compiler's digests are build
bookkeeping (identifying pinned texts, sealing an image for the integrity test), not
cryptographic results it reports as approved.

**The digest-only handle.** `seachest_open_digests()` returns a handle for a caller that needs
only digests. Opening it runs the same pre-operational integrity test as `seachest_open()`, and
the digest self-tests run before each digest's first use, but it has no noise source and no
DRBG: nothing is seeded, so it costs neither the entropy source's start-up test nor its working
set. It serves `seachest_sha256` and `seachest_digest`, and the status, self-test and zeroise
services. Every other service returns `Error` on it, with the reason "digest-only handle", and
the module stays operational. The refusal is made where every service passes: the self-test
gate refuses, on such a handle, any algorithm but SHA-2 and SHA-3 (CTR_DRBG included), and the
one internal function that draws from the DRBG refuses the handle too, so a service added later
cannot serve it by omission. Its digests are approved on the same terms as `seachest_open()`'s.

**The builtins' indicator.** `hash()`, `hash_verify()`, `hash_password()`,
`verify_password()` and `needs_rehash()` take no handle and return plain values, so their
indicator is a call: `seachest_builtins_approved()`, made after the builtin. It is true when
the process runs the validated configuration (a native build whose integrity test has
verified, with the module not in the error state) and no builtin has served a request outside
the CAVP registration. Each builtin uses only approved algorithms, runs their self-tests and
the integrity test, and stops the program rather than return a result after any failure. A
request outside the registration (a password shorter than 8 or longer than 128 bytes, more
PBKDF2 iterations than registered for a 256-bit key, or a `hash()` input over 8,192 bytes) is
still served, so stored records keep verifying, but it sets a sticky process flag and the
indicator is false from then on. It is also false before any builtin or handle has run the
integrity test, and always false in a C build. The registration covers PBKDF2 at up to
600,000 iterations for a 256-bit key, so `hash_password()`'s 600,000 are within it.

| Service | Function | Approved security functions | SSPs (G generate, R read, W write, E execute, Z zeroise) |
| --- | --- | --- | --- |
| Open / pre-operational self-test | `seachest_open` | integrity test, DRBG instantiate | DRBG state: G; entropy input: G, Z |
| Open a digest-only handle / pre-operational self-test | `seachest_open_digests` | integrity test (SHA-256) | none (no DRBG, no keys) |
| Digest without a handle (non-approved) | `seachest_sha256_unapproved` | SHA-256 (its known-answer test before each digest) | none |
| Show status | `seachest_status`, `seachest_builtins_approved` | none | none |
| Self-test on demand | `seachest_self_test` | all CASTs, integrity test | none |
| Zeroise | `seachest_zeroise`, `seachest_*_key_zeroise` | none | DRBG state, keys: Z |
| Digest | `seachest_digest`, `hash()`, `hash_verify()` (indicator: `seachest_builtins_approved()`) | SHA-2, SHA-3 | none |
| Random bits | `seachest_random` | CTR_DRBG | DRBG state: E, W |
| CMAC key generate/import | `seachest_cmac_key_generate`, `_import` | CTR_DRBG | CMAC key: G or W |
| CMAC generate/verify | `seachest_cmac`, `seachest_cmac_verify` | AES-256-CMAC | CMAC key: E |
| GMAC generate/verify | `seachest_gmac`, `seachest_gmac_verify` | AES-GMAC, CTR_DRBG (IV) | AES key: E |
| MAC key generate/import (withdrawn) | `seachest_mac_key_generate`, `_import`, `_import_truncated` | CTR_DRBG | HMAC key: G or W |
| MAC generate/verify (withdrawn) | `seachest_mac`, `seachest_mac_verify` | HMAC | HMAC key: E |
| AEAD key generate/import | `seachest_aead_key_generate`, `_import` | CTR_DRBG | AES key: G or W |
| AEAD seal/open | `seachest_aead_seal`, `seachest_aead_open` | AES-256-GCM, CTR_DRBG (IV) | AES key: E |
| Key derivation | `seachest_kdf` | KDA one-step | shared secret: E (caller-held) |
| Key derivation (withdrawn) | `seachest_hkdf` | KDA HKDF | input keying material: E (caller-held) |
| Password-based derivation | `seachest_pbkdf2`, `hash_password()`, `verify_password()`, `needs_rehash()` (builtins' indicator: `seachest_builtins_approved()`) | PBKDF2, CTR_DRBG (salt) | password: E |
| Signing key generate | `seachest_signing_key_generate` | ECDSA, ML-DSA, CTR_DRBG, PCT | private keys, seeds: G |
| Sign | `seachest_sign` | ECDSA, ML-DSA, CTR_DRBG | private keys: E; ML-DSA rnd: G, Z |
| Verify | `seachest_verify` | ECDSA, ML-DSA | none (public keys) |
| RSA verify | `seachest_rsa_verify` | RSA signature verification, SHA-2 | none (public keys) |
| Key-establishment key generate | `seachest_kem_key_generate` | ECDSA key generation (ECC keys), ML-KEM, CTR_DRBG, PCT | private keys, seeds: G |
| Encapsulate | `seachest_kem_encapsulate` | KAS-ECC-SSC, ML-KEM, KDA one-step, CTR_DRBG | ephemeral key, Z, T: G, Z; derived key: G (output) |
| Decapsulate | `seachest_kem_decapsulate` | KAS-ECC-SSC, ML-KEM, KDA one-step | private keys: E; Z, T: G, Z; derived key: G (output) |
| Encapsulate to an AEAD key | `seachest_kem_encapsulate_aead` | KAS-ECC-SSC, ML-KEM, KDA one-step, CTR_DRBG | ephemeral key, Z, T: G, Z; AES key: G (stays in the module; seals) |
| Decapsulate to an AEAD key | `seachest_kem_decapsulate_aead` | KAS-ECC-SSC, ML-KEM, KDA one-step | private keys: E; Z, T: G, Z; AES key: G (stays in the module; opens only) |

## 5. Software/firmware security

- **Pinned source.** The compiler pins every file of `lib/seachest/` by its SHA-256 (or, for
  the files the hash and password builtins run, by an embedded copy). A file is part of the
  module only when its text is the text pinned for its name, never because of its directory or
  how its path is spelt, in the compiler, the native backend and stage 0 alike. The compiler
  refuses (CWE-494) a file in a `lib/seachest/` directory that is not Seachest (a modified,
  substituted or added file), and any file that Seachest would run (a file one of its files
  imports, or the `builtins.cap` beside its `api.cap`, even one the program imports itself)
  that is not Seachest, whatever its directory is called; only Seachest may declare the
  functions the hash and password builtins compile to. Stage 0 refuses the same files. So what the backend seals is always Seachest as released with that compiler, and
  the integrity test attests that.
- **Integrity test.** When Capstan's native backend builds a program, it computes a
  SHA-256 digest over the executable's code and Seachest's constant data, and seals the
  digest into a fixed data word of the executable. `seachest_open()` recomputes the digest
  through bounds-checked reads before it provides any service, and enters the error state
  if the two differ. A changed byte in the module's code is detected; the test suite
  checks this by flipping bytes in Seachest functions after the build.
- `seachest_self_test` reruns the integrity test.
- **The form of the code** is executable machine code produced by the Capstan compiler
  from the source in `lib/seachest/`; it is not modified after the build.

## 6. Operational environment

- **Type:** modifiable (a general-purpose operating system).
- **Tested configuration:** [operating system and version], x86-64 processor [model],
  Capstan native backend [compiler commit, pinned].
- **Single operator:** the module runs inside one process and serves only that process.
  Its error state is process-wide.
- **Who may use it:** only the process that contains it; other processes have no
  interface to it.

## 7. Physical security

Not applicable: Seachest is a software module.

## 8. Non-invasive security

No claim is made. For information:

- Seachest is written to execute in constant time with respect to secret data:
  - table-free AES (no secret-indexed lookups);
  - constant-time field arithmetic for P-256 and P-384, and a fixed-sequence scalar
    multiplication;
  - constant-time number-theoretic transforms for ML-KEM and ML-DSA;
  - constant-time comparisons for tags and keys.
- Statistical timing measurements (dudect's method, native build, with a positive control)
  found no dependence on the secret in AES-256, the GCM and HMAC tag checks, ECDH P-256
  and P-384, ECDSA P-384 signing, ML-KEM-1024 decapsulation or PBKDF2: the largest |t| was
  2.31, against 4.5 for evidence of a leak. See [TIMING.md](TIMING.md) for the method, the
  results and their limits.

## 9. Sensitive security parameter management

| SSP | Kind | Generated | Entered / output | Stored | Zeroised |
| --- | --- | --- | --- | --- | --- |
| Entropy input (raw noise samples, conditioned output) | CSP | Seachest's CPU-jitter noise source, health-tested, conditioned with SHA-512 | never output | transient | after seeding |
| DRBG state (Key, V) | CSP | SP 800-90A instantiate/reseed | never output | module handle | `seachest_zeroise`; process exit |
| AES-256 keys | CSP | DRBG; derived by the KDA from a key establishment (`seachest_kem_*_aead`); or imported | entered in plaintext by import; never output | opaque key value | `seachest_aead_key_zeroise` |
| CMAC keys | CSP | DRBG, or imported | entered in plaintext by import; never output | opaque key value | `seachest_cmac_key_zeroise` |
| HMAC keys | CSP | DRBG, or imported | entered in plaintext by import; never output | opaque key value | `seachest_mac_key_zeroise` |
| ECDSA and ECDH private keys | CSP | FIPS 186-5 A.4.2 from DRBG candidates | never output | opaque key value | `seachest_signing_key_zeroise`, `seachest_kem_key_zeroise` |
| ECDH ephemeral private keys | CSP | as above | never output | transient | after use |
| ML-KEM decapsulation key; seeds d, z; message m | CSP | DRBG | never output | opaque key value; seeds transient | zeroise service; seeds after use |
| ML-DSA private key; seed ξ; rnd | CSP | DRBG | never output | opaque key value; seed and rnd transient | zeroise service; seed and rnd after use |
| Shared secrets Z (ECDH) and T (ML-KEM) | CSP | key establishment | never output: only into the KDF | transient | after the KDF |
| Derived keys | CSP | KDF, HKDF, PBKDF2 | output to the caller | caller | caller's responsibility |
| Passwords and PBKDF2 intermediate values | CSP | entered by the caller | never output | transient | after use |
| Public keys (ECDSA, ECDH, ML-KEM, ML-DSA) | PSP | with their private keys | output | opaque key value | with the key |

- **Storage.** Keys live in `opaque` structs whose fields the language makes unreadable
  outside the module. The runtime clears every freed allocation, so copies that the
  collector frees are wiped too.
- **Zeroisation.** Explicit (`sc_ct_wipe`) for transient values and on every failure
  path. Each key has a zeroise service; `seachest_zeroise` wipes the DRBG state and puts
  the handle out of service.
- **Key binding.** A key is bound to the handle that made it (a random 16-byte handle
  identity) and is refused on any other handle.

## 10. Self-tests

**Pre-operational.** The integrity test (§5), when the module is opened.

**Conditional cryptographic algorithm self-tests (CASTs).** Each runs before its
algorithm's first use and is remembered on the handle. `seachest_self_test` reruns all of
them.

| CAST | Test |
| --- | --- |
| SHA-256 | known answer, FIPS 180-4 "abc" |
| SHA-384/512 | known answers |
| SHA-3 | SHA3-256 and SHA3-512 known answers |
| HMAC | HMAC-SHA-256/384/512 known answers |
| One-step KDF | known answer (SHA-384, two hash blocks) |
| HKDF | known answer (SHA-384) |
| PBKDF2 | HMAC-SHA-512 and HMAC-SHA-256 known answers |
| AES-256-GCM | encrypt and decrypt known answers (they cover GMAC, which is GCM with no plaintext) |
| AES-256-CMAC | NIST's sample (several blocks, so K2) and a one-block message (K1); a changed tag is refused |
| CTR_DRBG | instantiate, reseed, generate, generate; second output compared (SP 800-90A §11.3), from NIST's ctrDRBG sample (AES-256, derivation function) |
| ECDSA | P-384 with SHA-384 and P-256 with SHA-256: sign with a fixed k and compare; verify |
| RSA verification | a 2048-bit PKCS#1 v1.5 SHA-256 signature from NIST's SigVer sample verifies, and with one bit changed does not |
| ECDH | P-384 and P-256 shared-secret known answers |
| ML-KEM | ML-KEM-1024 key generation, encapsulation and decapsulation known answers |
| ML-DSA | ML-DSA-87 key generation, deterministic signature and verification known answers |

**Conditional pairwise-consistency tests (PCTs).** Every generated key pair is tested
before it is returned:

- signature keys: sign a fixed message and verify it;
- ECDH keys: recompute Q = dG;
- ML-KEM keys: encapsulate to the new key and decapsulate.

**Entropy-source health tests** (SP 800-90B §4.4), on the raw samples of Seachest's
CPU-jitter noise source, with min-entropy H = 3 bits per 8-bit sample and α = 2^-20. H was
assessed for the source's first, fixed 64-step definition only; the calibrated source
must be assessed again on each tested platform ([ENTROPY.md](ENTROPY.md)):

- repetition count test (cutoff 8);
- adaptive proportion test (window 1,024, cutoff 182);
- a start-up test over the first 1,024 samples;
- calibration when a source opens: a clock that does not move, or a timer too coarse
  for the walk at 65,536 steps, makes the noise source refuse to start, and the module
  enters the error state (there is no other source).

**Error state.** Any failure enters the error state, which is process-wide:

- every service on every handle returns `Error`;
- the `hash()` and password builtins stop the program;
- nothing leaves the error state except a new process, which repeats the pre-operational
  test.

`seachest_status` reports the reason.

**Finite-state model (summary).**

| State | Entered by | Services | Left by |
| --- | --- | --- | --- |
| Power-on / pre-operational | `seachest_open()`, `seachest_open_digests()` | none, **except** `seachest_sha256_unapproved` (see below) | integrity test passes, then (`seachest_open()` only) DRBG seeded: operational; any failure: error |
| Operational | the above | all (a digest-only handle: the digests, status, self-test and zeroise) | any self-test, PCT, health-test or integrity failure: error; `seachest_zeroise`: zeroised |
| Zeroised | `seachest_zeroise` | status only (every other service returns `Error`) | a new handle (`seachest_open()` or `seachest_open_digests()`) |
| Error | any failure | status only | process exit |
| Test (test toolchain only) | `seachest_open_known_answer_test()` (DRBG seeded from the caller's bytes), `seachest_open_for_failure_test()` (self-tests made to fail) | all, never approved; no integrity test is run | any failure: error (a failure the test caused on purpose stays the handle's own) |

**Data output before the integrity test.**
*(Draft pending the review session's sign-off after independent review, #1033.)* Two kinds of
service output data without the integrity test having passed, and neither is ever approved:

- **The test handles.** `seachest_open_known_answer_test` and `seachest_open_for_failure_test`
  never run the integrity test, yet serve every service (digests, DRBG output, keys,
  ciphertexts) with `approved = false`. They are test services (CWE-489): only pinned tests,
  built with `--seachest-tests` by the test toolchain, may open them, and a production compiler
  refuses every call. (The known-answer-test handle's gate is #1118, the companion pull request to this
  one; until it merges, any program can open that handle, which is item 8 of §13.)
- **The handle-free digest**, the one production service outside the requirement.
  `seachest_sha256_unapproved` (§4) runs SHA-256's known-answer test before every digest but not
the integrity test, so it can output a digest while the module is still pre-operational: before
any handle or builtin has run the integrity test in the process, or in a process that never runs
it. ISO/IEC 19790:2012 requires the pre-operational self-tests to pass before the module outputs
data through its data output interface (§7.10.2; the clause number is to be confirmed against
the standard's text). The digest is therefore never approved, and it is stated here as a
non-approved service outside that requirement (§13, item 10). Running the integrity test inside
it was measured on 13 December 2026: the Capstan compiler, the service's main caller, carries a
sealed Seachest block, and the runtime builds the sealed image as a list of 8-byte words
(`rt_seachest_code_block`), so the compiler's first digest would need 64 to 72 MiB of heap and
about 0.25 s, which breaks the compiler's 64 MiB self-compilation bound. That cost belongs to the
runtime, not to the test; once the runtime streams the integrity hash, the service should run
the integrity test (once per process, through the existing flag) and this exception should go.
The Capstan compiler computes with it the reference digest it seals into every native image
carrying Seachest, against which that image's own integrity test later compares: the reference
is produced by a non-approved digest of a module whose own integrity test has not run in the
compiler (only its SHA-256 known-answer test has). A wrong reference would make the program's
integrity test fail, closed, not pass.

## 11. Life-cycle assurance

- **Configuration management:** Git; every change is a reviewed pull request with
  continuous integration. The module's version is `SEACHEST_VERSION` in `api.cap`.
- **The pinned build:** the module submitted for validation would be the code the pinned
  Capstan native backend emits from `lib/seachest/` at the submitted version.
- **Delivery:** as source, compiled into each program. The integrity test checks the result.
- **Guidance:** [GUIDE.md](GUIDE.md) for Users; this document for the Crypto Officer.
- **Testing:**
  - known-answer and ACVP vectors in CI ([ACVP.md](ACVP.md));
  - error-state, boundary, integrity and process-wide tests in `tests/seachest/`.

## 12. Mitigation of other attacks

None claimed.

## 13. Open items before submission

These are known gaps, stated so a laboratory and NIST see them up front.

1. **CAVP certificates.** The ACVP harness and registration are ready (ACVP.md). NIST
   demo-server credentials, an upload client, and production runs through the laboratory
   remain.
2. **The entropy source.** Seachest has its own CPU-jitter noise source.
   - **Assessed so far:** with NIST's SP 800-90B tool on one development platform, giving
     3.58 bits per sample, for the first, fixed 64-step definition. The source is now
     calibrated to the timer, so that assessment no longer covers it: the calibrated source
     must be assessed afresh. The module uses H = 3.
   - **Still needed for an ESV certificate:**
     - the laboratory's collection on each tested platform;
     - the entropy justification;
     - the ESV submission itself.

   See [ENTROPY.md](ENTROPY.md).
   - **Withdrawn services (8 December 2026).** PBKDF2, HKDF and standalone HMAC are withdrawn
     (CRYPTOGRAPHIC-ADMISSIBILITY §1.2). The tables in §2 still list them because the code still
     has them; they leave the tables when they leave the code.
   - **No degraded mode** (David, 3 December 2026): if the noise source refuses to start, for
     example on a timer too coarse to calibrate, the module fails closed. It never falls back to an
     uncredited source.
   - **Each operational environment is assessed separately.** The source's behaviour depends on
     the timer: 100 ns (Hyper-V) and 41–42 ns (Apple silicon) timers behaved differently from a
     nanosecond timer before calibration was added, and macOS is not yet settled (ENTROPY.md).
     The assessment must name every environment it covers.
3. **The integrity technique.** The test compares a SHA-256 digest. It covers the ELF header
   and program headers, all of the executable's code, and all of the data fixed at build
   time: the one-byte strings, the file names, the fixed words that hold build-time pointers,
   and everything emitted after the constant slots (every literal, every frame and safepoint
   descriptor, and the collector's root list and safepoint table), whether it belongs to
   Seachest, the runtime or the program. It does not cover run-time state: the heap, the
   collector's state and settings, the stack limit, the process flags, the jitter
   calibration, the digest itself, and the constant slots, which are written at start-up.
   The test detects corruption or modification of the sealed image; it is not a defence
   against an attacker who rewrites the executable, since the digest is unkeyed. The
   laboratory should confirm whether that meets ISO/IEC 19790 §7.10.2 at Level 1 for this
   module, or whether an approved MAC (HMAC-SHA-256 with a build-time key) or a digital
   signature is needed. The native backend can seal either.
4. **CAST coverage of P-256.** Resolved: the ECDSA and ECDH CASTs test both P-384 and
   P-256, so the question of one curve per algorithm does not arise.
5. **Operational environment.** The tested OS, processor and pinned compiler version must
   be fixed and named (§6).
6. **Non-invasive evidence.** Statistical timing tests exist ([TIMING.md](TIMING.md)), on one
   machine. They should be repeated on the tested platform. The compile-time
   constant-time checker of the design (§8) is not yet built. No claim is made at Level 1.
7. **A third independent review** of the module, then a frozen candidate version.
8. **The known-answer-test handle.** It is a non-approved service (§2.1). The laboratory
   should confirm whether it may stay in a production build, reporting `approved = false`,
   or must be compiled out. The failure-test service (`seachest_open_for_failure_test`),
   which corrupts self-tests on purpose and can put the process in the error state, and the
   two `*_for_test` indicators can be called only from a build that passes
   `--seachest-tests` (CWE-489), which only the test toolchain accepts and whose results are
   never approved. The compiler recognises these test services by their declaration in
   `api.cap`. No production build reaches the module's internals or its test services, the
   compiler included: it uses the public handle-free digest (§4). The handle-free digest's
   failure-test service, `seachest_sha256_unapproved_for_failure_test`, declared in Seachest's
   other public file `lib/seachest/sha256_public.cap`, is gated the same way, and so is
   `seachest_ready_for_test` in `api.cap`. The compiler recognises test services by their
   declaration in either public file.
   The prototype drivers that `capstan native` builds without `--x64`
   (`tools/native_driver.cap`, `tools/native_aggregate_driver.cap`) load sources without the
   compiler's pins of Seachest's files. They are not the build intended for validation and
   are not part of the tested configuration. The build intended for validation is
   `capstan native --x64`, which runs the compiler itself (`capstanc native`), whose loader
   applies the pins.
9. **The key-establishment KDF's fixed info.** The KEM derivation is the one-step KDF with
   fixed info label ‖ kind ‖ L (2 bytes) ‖ recipient public key ‖ ciphertext ‖ caller info.
   The KDA OneStep registration's pattern is "uPartyInfo||vPartyInfo||l", which tests the
   KDF itself but not that encoding.
   The laboratory should confirm whether the KEM's encoding needs its own KDA registration,
   or a different fixed-info layout. The same question applies to the AEAD-key services
   (`seachest_kem_*_aead`), which use the same encoding under a different label, and to whether
   IG C.H accepts the sender-seals, receiver-opens split as the module's count of the key's
   invocations.
10. **The handle-free digest before the integrity test.** *(Draft pending the review session's
   sign-off after independent review, #1033.)* `seachest_sha256_unapproved`
   (`lib/seachest/sha256_public.cap`) outputs a non-approved digest without running the
   integrity test (§10, "Data output before the integrity test"). The laboratory should confirm whether a
   non-approved service may output data before the pre-operational integrity test passes
   (ISO/IEC 19790:2012 §7.10.2, to be confirmed), or whether the service must run the test, or
   must be outside the module boundary. The intended fix is to run the integrity test inside the
   service once the runtime builds the sealed image without materialising it as a word list.
