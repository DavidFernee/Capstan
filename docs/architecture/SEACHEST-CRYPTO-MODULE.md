# Seachest: Capstan's cryptographic module, designed for FIPS 140-3 validation

**Status:** design. Stages L1 to L6 (§12) are implemented on `main`, and L7's draft Security Policy exists; the module is not validated. For what has and has not been done towards validation, see [docs/seachest/README.md](../seachest/README.md). L8 (RSA verification) is planned.
**Owner:** Worker 3 (runtime and standard library), at David's request (2 December 2026).
**Related:** [#756](https://github.com/DavidFernee/Capstan/pull/756) (authentication and vault RFCs: the algorithm policy, hybrid by default), [#754](https://github.com/DavidFernee/Capstan/pull/754) (scheme tables), `docs/SPEC.md` ("Hash and password schemes"); [CRYPTOGRAPHIC-ADMISSIBILITY.md](CRYPTOGRAPHIC-ADMISSIBILITY.md) (#807, the approved-only policy and its theorem obligations); [docs/seachest/](../seachest/README.md) (status, programmer's guide, draft Security Policy, ACVP, entropy and timing evidence); [RFC-schooner-identity.md](../schooner/RFC-schooner-identity.md) ID-D7 (RSA verification). `lib/crypto.cap` has since been retired into the module.

A *sea chest* is a sailor's locked chest, the one place their valuables are kept. **Seachest** (`lib/seachest/`) is the one place in Capstan where cryptography is implemented. It is built so that a testing laboratory can take it to the NIST/CCCS Cryptographic Module Validation Program (CMVP) for a FIPS 140-3 certificate. The Australian ISM accepts FIPS 140-3 evaluated modules.

## 1. What validation is, and what it is not

These points shape the design, so they come first. David should read §1.1 and §1.2 before anything else.

### 1.1 Honest notes for David

- **NIST does not validate on request.** A module is tested by an accredited Cryptographic and Security Testing (CST) laboratory (NVLAP-accredited). The laboratory submits its report to the CMVP, and the CMVP reviews it, asks questions and issues a certificate. The project chooses and pays the laboratory, and the CMVP charges a cost-recovery fee per submission.
- **There are two stages, plus an optional third.**
  1. Every algorithm is tested first by the Cryptographic Algorithm Validation Program (CAVP), through the automated ACVP protocol. Each algorithm gets an algorithm certificate.
  2. The module is then tested as a whole against FIPS 140-3.
  3. An entropy source can be validated separately through the Entropy Source Validation (ESV) programme, against SP 800-90B, and receives its own certificate.
- **Time.** The CMVP review queue is long, and its length changes. I could not find an authoritative current figure. The CMVP's own page lists the queue states (Pending Review, Review, Coordination, Finalization) but gives no durations ([CMVP: Modules In Process](https://csrc.nist.gov/projects/cryptographic-module-validation-program/modules-in-process)). Ask the chosen laboratory for its current estimate. Plan in quarters, not weeks: laboratory testing, then the CMVP queue, then rounds of questions.
- **Cost.** The laboratory's fees plus the CMVP cost-recovery fee. Neither is published as a fixed figure; get a quote.
- **A certificate covers specific builds on specific platforms.** It lists the *tested operational environments* (operating system and processor). Other platforms can sometimes be added by vendor affirmation, with the limits the CMVP's Implementation Guidance sets, but the claim weakens.
- **Any change to the module after validation needs revalidation.** The CMVP has cheaper paths for changes that touch no security-relevant code, but every path costs time and money. So the boundary must be **small and stable**: only the cryptography, nothing that changes often.
- **The compiler is part of the story.** The module's tested image is the machine code the Capstan compiler produces. A compiler change that alters those bytes changes the module. Validated builds must therefore pin the compiler version (§3.3).
- **Validation is not proof.** A certificate says that a laboratory tested the module against the standard. It says nothing about the rest of an application. Capstan's own proofs (§9) are complementary to it.

### 1.2 Validation routes: FIPS 140-3 (CMVP) and the Australian route (AISEP)

**Route 1: FIPS 140-3 through the CMVP.**
- Testing must be done by a laboratory accredited under NIST's NVLAP Cryptographic and Security Testing (CST) Laboratory Accreditation Program: ISO/IEC 17025 accreditation, maintained for the CST programme ([NIST CSRC: Testing Laboratories](https://csrc.nist.gov/projects/testing-laboratories); [NIST Handbook 150-17](https://nvlpubs.nist.gov/nistpubs/hb/2022/NIST.HB.150-17e2022.pdf)).
- **NATA accreditation does not qualify.**
- The laboratory need not be in the United States: only the separate NPIVP scope requires a US-based laboratory (same page).

**Route 2: Common Criteria through ASD's AISEP**, if Capstan becomes a research language in Australia.
- **Who evaluates:** an Australian Information Security Evaluation Facility (AISEF), a commercial facility licensed by ASD and accredited by NATA.
- **Who certifies:** ASD's Australian Certification Authority (ACA).
- **Recognition abroad:** certificates are mutually recognised under the Common Criteria Recognition Arrangement (CCRA) ([AISEP](https://www.cyber.gov.au/resources-business-and-government/assessment-and-evaluation-programs/australian-information-security-evaluation-program); [AISEP FAQ](https://www.cyber.gov.au/australian-information-security-evaluation-program/frequently-asked-questions)).
- **Evaluation level:** where no suitable Protection Profile exists, AISEP caps EAL-based evaluations at EAL2 (same pages).
- **Which Protection Profile applies:**
  - No Protection Profile for a cryptographic *library* is on the ACA's list. The ACA endorses the Protection Profile for Application Software v1.4, and has the Functional Package for TLS v2.0 "under consideration"; other NIAP profiles are considered case by case ([AISEP: Protection Profiles](https://www.cyber.gov.au/australian-information-security-evaluation-program/protection-profiles)).
  - So there are two practical scopes:
    - **(a) Seachest alone:** an EAL2 evaluation against a Security Target whose security functions are the cryptographic ones (CC Part 2 class FCS: key generation, cryptographic operation, random bit generation) plus self-tests (FPT_TST). The ST would be written to the CCDB's [Specification of Functional Requirements for Cryptography (CCDB-018, 2025)](https://commoncriteriaportal.org/files/ccfiles/CCDB-018-v1.0-2025-Jan-31-Final-Specification_of_Functional_Requirements_for_Cryptography.pdf).
    - **(b) A Capstan application with Seachest inside it,** evaluated against the Application Software Protection Profile, its cryptography claimed through Seachest.
  - (b) is the usual route for a library and avoids the EAL2 cap.
  - NIAP-style profiles expect CAVP algorithm certificates for the claimed algorithms. Whether the ACA does the same must be confirmed with an AISEF.

**One set of artefacts for both routes.** The design keeps the following route-neutral:
- the defined boundary (§2);
- the self-tests and error state (§6);
- the key and secret management, and zeroisation (§7);
- the CAVP/ACVP algorithm certificates (§10), which the CMVP requires and Common Criteria evaluations rely on;
- the Security Policy (§11), which maps onto a Security Target's TOE summary specification;
- the pinned, reproducible build (§3.3), which serves Common Criteria's life-cycle (ALC) evidence as well.

Doing route 1 first gives route 2 most of its evidence.

### 1.3 Target security level: overall Level 1, with Level 2 practices where they cost little

FIPS 140-3 has four levels.

- **Why Level 1:** Seachest is a **software module** running on a general-purpose operating system.
  - Level 1 is the level software-only modules on general-purpose systems normally reach.
  - Level 2 adds role-based operator authentication and requirements on the operating environment that a portable library cannot meet by itself.
- **Level 2 practices we adopt anyway**, because they cost little:
  - a signature-based integrity test (§6.1);
  - an approved-service indicator on every service (§5);
  - documented roles (§5);
  - non-invasive design (constant-time code, §8).
- We can revisit Level 2 later, for example for a Helm kernel build where the platform is under our control.

## 2. The boundary

### 2.1 What is inside

Exactly these, all in Capstan, compiled by the native backend:

| Part | Standard |
|---|---|
| AES-256 block cipher, GCM mode | FIPS 197, SP 800-38D |
| SHA-256, SHA-384, SHA-512 | FIPS 180-4 |
| HMAC-SHA-256/384/512 | FIPS 198-1 |
| HKDF (extract-then-expand) | SP 800-56C Rev. 2, two-step key derivation |
| PBKDF2-HMAC-SHA-256/512 | SP 800-132 |
| ECDSA P-256, P-384 (key generation, signing, verification) | FIPS 186-5 |
| ECDH P-256, P-384 (shared-secret computation) | SP 800-56A Rev. 3 |
| ML-KEM-1024 | FIPS 203 |
| ML-DSA-87 | FIPS 204 |
| Hybrid key establishment ECDH P-384 + ML-KEM-1024 | both shared secrets as inputs to one SP 800-56C KDF |
| Hybrid signatures ECDSA P-384 + ML-DSA-87 | both must verify |
| Deterministic random bit generator: CTR_DRBG with AES-256 (or HMAC_DRBG with SHA-512, decided in stage L2) | SP 800-90A Rev. 1 |
| Entropy source, with health tests | SP 800-90B |
| Self-tests, error state, zeroisation, integrity test | FIPS 140-3, ISO/IEC 19790, SP 800-140 series |

### 2.2 What is outside

- Everything else, including:
  - SipHash for `Map` keys, which is not a security service and stays in the runtime;
  - the collector;
  - protocol code (TLS, WebAuthn, TOTP framing);
  - Gangway, the vault, and every caller.
- **No non-approved algorithm is inside the boundary at all.** That keeps the module approved-only: there is no non-approved mode, and no way to enter one. Anything that needs a non-approved algorithm (interoperability with a legacy system, say) lives outside and cannot claim the module's validation.

### 2.3 Everything goes through the module

- **Builtins.** `hash()`, `hash_verify()`, `hash_password()`, `verify_password()`, `needs_rehash()` and the random source for salts are re-implemented as calls into Seachest. The scheme tables of #754 become Seachest's tables.
- **Old copies retired.** `lib/crypto.cap` and the runtime's own copies (`rt_c_*` in `lib/native/rt.cap`, the C functions in `runtime/capstan_rt.h`) move into Seachest or are retired.
- **Enforcement:**
  - **A CI inventory test** (the one #756 asks for) fails if any `.cap` file outside `lib/seachest/` implements a cryptographic primitive. It recognises primitives by their round constants and characteristic operations, plus a list of names. This test can be built now.
  - **The checker:** an `import` of a Seachest internal file from outside the boundary is an error.
    - The language today has file-level `opaque` and `private` fields, but not private *functions*.
    - Stage L1 therefore needs either module-private functions (a small language feature, for the compiler owner to decide) or a checker rule that only `lib/seachest/api.cap` may be imported from outside.
    - I propose the checker rule first; it is smaller.
  - **Keys.** Keys and other critical security parameters (CSPs) are `opaque` structs defined in Seachest, so callers can hold them but never read their bytes (§7).

## 3. How a Capstan program carries a validated module

### 3.1 The problem

A FIPS 140-3 software module is a defined set of executable code that its integrity test can check. Today Capstan compiles a whole program, libraries included, into one executable. There is no shared library and no separate object file.

### 3.2 The approach (as BoringSSL's FIPS module does for C)

1. The native backend places all of Seachest's functions and constant tables in **one contiguous region** of the executable, in a fixed order, with no relocations that depend on the rest of the program. Calls from outside the region use a fixed entry table.
2. At build time, the compiler computes a signature over that region, or an HMAC under a published key; the standard allows either. It records the result in the executable.
3. Before the first cryptographic service, the module's pre-operational integrity test recomputes the value over the region in memory and compares it (§6.1).
4. Because the region's bytes do not depend on the application, every application built with the same compiler version contains **byte-identical module code**. That identical code is what the laboratory tests.

This needs native-backend work (a region, an entry table, a build-time digest). It belongs to the native-path lead's lane, so I will raise it on #25 when stage L6 starts. Until then the module can be developed and tested functionally.

### 3.3 Pinning

- A validated release names one compiler version and one Seachest version, and the tested operating environments (Linux x86-64 first).
- The C backend's build is not the validated module: the module's tested image is the native backend's output.
- Default builds would carry the module, but only native builds made with the pinned compiler can say "FIPS 140-3 validated module".

## 4. Algorithms and approved-mode rules

- **AES-256-GCM.**
  - The module generates IVs internally, as a 96-bit deterministic construction (a fixed field plus a counter) or 96 random bits from the DRBG, as the Implementation Guidance requires for GCM.
  - It enforces the per-key invocation limit, and caller-supplied IVs are not offered.
  - Tag length is 128 bits, and decryption returns no plaintext unless the tag verifies.
- **SHA-2 and HMAC.** HMAC keys must be at least 112 bits for any key-establishment or authentication use.
- **HKDF** is offered as the SP 800-56C two-step KDF with HMAC-SHA-256/384/512. The salt and the fixed info (context) are explicit parameters.
- **PBKDF2** (SP 800-132):
  - the salt is at least 128 bits, from the DRBG; Capstan's password scheme uses 16 bytes, as #754 already requires;
  - the iteration count is within the module's bound;
  - the password length is at most 256 bytes.
  - SP 800-132 approves PBKDF2 for deriving keys for storage applications, and the Security Policy states the password-verification use.
- **ECDSA and ECDH.**
  - Key generation is by the FIPS 186-5 method that tests candidates.
  - ECDH validates the peer's public key (full validation, SP 800-56A §5.6.2.3.3).
  - Shared secrets are only ever fed to a KDF, never returned raw.
- **ML-KEM-1024 and ML-DSA-87** follow FIPS 203 and FIPS 204. Seeds come from the DRBG, and internal randomness from the DRBG or the deterministic variants the standards allow, decided in stage L5.
- **Hybrids, the default (from #756):**
  - **Key establishment:** both ECDH P-384 and ML-KEM-1024 run, and the two shared secrets go together into one SP 800-56C KDF, with the ECDH secret as Z and the ML-KEM secret as the additional secret. SP 800-56C Rev. 2 allows this form, so the hybrid stays approved.
  - **Signatures:** one ECDSA P-384 and one ML-DSA-87 signature over the same message, and the composite verifies only if both do.
  - Each hybrid is one entry in a scheme table, in the #754 form (`current`/`deprecated`/`removed`).
- **Withdrawn, 8 December 2026 (CRYPTOGRAPHIC-ADMISSIBILITY §1.2):** PBKDF2, HKDF and standalone HMAC
  are removed as services. Planned replacements: the one-step KDF of SP 800-56C with SHA-384 (also
  for the hybrid KEM combiner), AES-CMAC and AES-GMAC; and the DRBG moves from HMAC_DRBG to
  CTR_DRBG with AES-256. HKDF and HMAC-SHA-2 remain only inside the
  TLS 1.3 key schedule, never as module services. (Since 20 December 2026 they also derive one *secret*
  from another, below; that is never reported approved.)
- **RSA signature verification only (planned, stage L8; David, 4 December 2026, ID-D7).** Entra ID, Google, Apple and Okta sign ID tokens with RS256 by default, and Schooner's federated recovery factor must be able to check them. Scope:
  - verification only: no RSA signing, key generation, encryption or key transport;
  - PKCS#1 v1.5 and PSS with SHA-2 (FIPS 186-5);
  - modulus at least 2048 bits for non-classified to PROTECTED (ISM-0476), and at least 3072 bits for SECRET and TOP SECRET (ISM-1765), as CLASSIFICATION-RFC §4.2 tabulates;
  - **sunset:** removed at the end of 2030, when its ASD approval ends (ISM-0476). It is allowed because David's standing rule is ASD-Approved Cryptographic Algorithms only, and RSA is one until then.
  - Mainmast does not use it to begin with (MAINMAST-BROWSER-RFC MM-D7).
- **Security strength.** The default hybrids give 192-bit classical strength (P-384) and NIST category 5 post-quantum strength. P-256 and SHA-256 are offered for interoperability, at 128-bit strength.

## 5. Roles, services and the approved-service indicator

- **Roles.** At Level 1 there is no operator authentication. FIPS 140-3 still requires the roles to be documented, and the Security Policy documents two:
  - the **Crypto Officer**, who installs the module and initiates self-tests;
  - the **User**, who calls cryptographic services.
- **Services.** The public API is one file, `lib/seachest/api.cap`, with one function per service. Each service returns its result together with an **approved-service indicator**.
  - Because the module contains no non-approved algorithm, the indicator is always "approved". The Implementation Guidance still requires the indicator, so it is part of the type: every result type carries `approved: bool`, set by the module.
  - There is also a status service returning the module's name, version and state (operational or error).

| Service | Inputs | Outputs |
|---|---|---|
| Digest (SHA-2) | bytes | digest |
| MAC (HMAC), generate and verify | key, bytes | tag, or ok |
| AEAD seal and open (AES-256-GCM) | key, plaintext or ciphertext, associated data | ciphertext with IV and tag, or plaintext / failure |
| Key derivation (HKDF) | secret, salt, info, length | key |
| Password hashing and verification (PBKDF2, scheme table) | password, record | record, or ok and needs-rehash |
| Key generation (ECDSA, ECDH, ML-KEM, ML-DSA, hybrids) | parameters | key pair (opaque) |
| Sign and verify (ECDSA, ML-DSA, hybrid) | key, message | signature, or ok |
| Key establishment (ECDH, ML-KEM, hybrid) | own key, peer key or ciphertext | derived key (never the raw shared secret) |
| Random bytes (DRBG) | length (bounded) | bytes |
| Zeroise | key or the whole module | none |
| Self-test on demand, status | none | status |

## 6. Self-tests and error states

### 6.1 Pre-operational

- **Integrity test.** Before the module provides any service, it verifies the signature or HMAC over its own code region (§3.2).
- If the integrity test fails, the module enters the error state and never leaves it in that process.

### 6.2 Conditional

- **Cryptographic algorithm self-tests (CASTs).** A known-answer test for each algorithm runs before the algorithm's first use:
  - AES-GCM: encrypt and decrypt;
  - SHA-256/384/512;
  - HMAC;
  - HKDF;
  - PBKDF2;
  - ECDSA: sign and verify;
  - ECDH: shared-secret computation;
  - ML-KEM: encapsulate and decapsulate;
  - ML-DSA: sign and verify;
  - the DRBG: instantiate, generate and reseed.

  Running them lazily, at first use, is allowed and keeps start-up fast. They can also all run at start-up in a "test everything" build.
- **Pairwise-consistency tests (PCTs)** on every key pair the module generates:
  - ECDSA and ML-DSA sign then verify;
  - ECDH and ML-KEM perform a consistency check of the pair.

  A failed PCT discards the pair and enters the error state.
- **Entropy-source health tests,** continuous, as SP 800-90B §4.4 requires: the repetition count test and the adaptive proportion test, plus a start-up test.
- **DRBG health checks** as SP 800-90A §11.3 requires.

### 6.3 The error state

- On any self-test failure the module enters an error state, and **no service returns cryptographic output**: every call returns the error.
- The status service reports the error. The only way out is to restart the process, which repeats the pre-operational tests.
- The error state is a module-wide flag checked at every service entry.
- Every service's result type is an `enum` with an error variant, so a caller that ignores the error is a checker error (Capstan already requires every `match` to handle every variant, CWE-478).

## 7. Keys, CSPs and zeroisation

- **CSPs** include secret and private keys, DRBG state, entropy input, PBKDF2 intermediate values and shared secrets.
  - They live only inside `opaque` structs defined in Seachest. Callers can pass them but cannot read them, print them, compare them with `==` or serialise them.
  - Export is a deliberate service (wrapping under another key) and is not offered in the first version.
- **Secrets and sessions.** What a key establishment gives, and what HKDF and HMAC derive from it, may stay in the module as a *secret*: an opaque value with one usage, which no service gives out as bytes. A secret belongs to a session (`seachest_session_open`), which bounds how many are live: 8,192 for a session, 65,536 for a handle, and 32 set aside for each of the 1,024 sessions a handle can have open. A full session refuses the next secret and changes nothing else. A conversation that needs no more than its 32 cannot be stopped by another (decision 21 of 20 December 2026); one that holds more can lose what is above them, which for Aldis is only the keys of late messages. Closing a session wipes its secrets.
- **Memory.**
  - CSP storage is a dedicated allocation kind: pointer-free, never moved, and wiped on free. The collector already wipes every freed block in the native runtime, and the C runtime has `cap_alloc_secret`.
  - Seachest also zeroises explicitly: every CSP has a `zeroise` service, and the module zeroises its internal state on error.
  - The design ties CSPs to the language's `Secret` type, so the checker's existing rules apply: no hashing, no printing, no writing out, comparison only through constant-time operations.
- **Zeroisation of the whole module** (the zeroise service with no argument) clears the DRBG state and every cached key, then enters a state that requires re-instantiation.

## 8. Implementation rules inside the boundary

- **Constant time.**
  - Secret-dependent branches and secret-dependent memory addresses are not allowed.
  - Table-free AES, bitsliced or with constant-time S-box evaluation, because hardware AES instructions are not available to Capstan yet.
  - Constant-time field arithmetic for P-256/P-384.
  - Constant-time NTT for ML-KEM/ML-DSA.
  - A Seachest-only checker mode (stage L1) rejects `if`, `while` and indexing whose condition or index depends on a `Secret`-typed value inside the boundary. This is the start of §9's formal work.
- **Bounds.** Every input has an explicit length bound, as Capstan builtins already do.
- **No allocation in hot paths** where it can be avoided, so that CSP copies are few and known.

## 9. Fit with Capstan's proofs (optional, later)

Two kinds of property can be proved in the HOL kernel:

1. **Functional correctness against the standard.** Write the FIPS 180-4 / FIPS 197 / FIPS 203 functions as HOL definitions, and prove that the Capstan code computes them. This is CakeML/HACL*-style work. A sensible order:
   1. SHA-256 compression;
   2. HMAC;
   3. HKDF;
   4. field arithmetic for P-256;
   5. the ML-KEM NTT.
2. **Constant time.** Prove that the compiled code's branches and memory addresses do not depend on `Secret` inputs. The x86-64 machine model in `lib/hol/x64m.cap` already makes branches and addresses explicit, so this is a property of traces over that model.

Proofs do not replace CMVP testing, which the certificate requires. They reduce the risk of a bug the laboratory's tests would not find. Worker 2 (proofs) would own any of this.

## 10. Test vectors in CI

- **CAVP/ACVP vectors** for every algorithm and mode in §2.1, from NIST's published ACVP JSON files (the `ACVP-Server` repository's generation/validation files) and the CAVP response files. Both are U.S. Government works.
  - Each algorithm's test reads the vectors and requires every answer to match.
  - The same harness will later drive the module through an ACVP client for the laboratory.
- **Negative tests:** wrong tags, malformed points, invalid public keys, out-of-range lengths, and every self-test failure (forced by a test build that corrupts a known answer) entering the error state.
- **Cross-checks** against Python's `hashlib`, `hmac` and `cryptography` packages where they implement the same algorithm, as `tests/crypto/check.py` does today.

## 11. Draft Security Policy: outline

FIPS 140-3 requires a non-proprietary Security Policy, in the format of SP 800-140B (ISO/IEC 19790 Annex B). Its sections, with the source in this design:

1. General: module name and version, overall Level 1 and the level per area (§1.3).
2. Cryptographic module specification: the boundary, tested operational environments, and approved algorithms with their CAVP certificate numbers (§2, §3, §4).
3. Cryptographic module interfaces: data input and output, control input, status output (§5).
4. Roles, services and authentication (§5).
5. Software/firmware security: the integrity technique (§6.1).
6. Operational environment: modifiable, with the tested platforms (§3.3).
7. Physical security: not applicable (software module).
8. Non-invasive security: constant-time design (§8). Not required at Level 1, and documented anyway.
9. Sensitive security parameter management: every CSP and public security parameter, its generation, storage, entry and output, and zeroisation (§7).
10. Self-tests (§6).
11. Life-cycle assurance: configuration management, the pinned build (§3.3), delivery and guidance.
12. Mitigation of other attacks: none claimed.

The full Security Policy is written in stage L7 from this outline.

## 12. Stages

Each stage is a pull request stacked on the one before:

| Stage | Content | Depends on |
|---|---|---|
| L0 | This design | review |
| L1 | `lib/seachest/` skeleton: the API file, the error state, the status service, the checker import rule, the CI inventory test; SHA-256/384/512, HMAC, HKDF, PBKDF2 moved in with ACVP vectors and CASTs; the builtins rerouted | L0 |
| L2 | The SP 800-90A DRBG and the entropy source: a CPU-jitter noise source in Capstan, with SP 800-90B health tests and raw-sample capture for an ESV submission. In the interim, `getrandom` serves as the noise source, with that dependency stated | L1 |
| L3 | AES-256-GCM, constant-time, with module-generated IVs | L2 |
| L4 | ECDSA and ECDH P-256/P-384, with PCTs | L2 |
| L5 | ML-KEM-1024 and ML-DSA-87, then the hybrids | L4 |
| L6 | The contiguous module region, the build-time digest and the integrity test. **Needs the native-path lead.** | L1 |
| L8 | RSA signature verification only (§4, ID-D7), with ACVP vectors and a CAST, after the stages in flight; removed at the end of 2030 | L1 |
| L7 | The full Security Policy, a gap assessment against FIPS 140-3 and the SP 800-140 series, choosing a CST laboratory and, if the Australian route is taken, an AISEF and the Security Target scope (§1.2). **Needs David:** cost and the choice of route and laboratory | L1–L6 |

## 13. Open questions for review

1. **The name.** Seachest. It was renamed from Lazarette, which is the vault's name in #756.
2. **Module-private functions:** a language feature or a checker rule (§2.3)? This is the compiler owner's call.
3. **CTR_DRBG (AES-256) or HMAC_DRBG (SHA-512)?** CTR_DRBG needs AES first (L3 before L2); HMAC_DRBG can come right after L1. I lean to HMAC_DRBG, for that ordering.
4. **The entropy source:** our own noise source, which means our own ESV certificate and more work, or relying on the operating system's source and stating that dependency? David asked to plan for ESV, so the plan is our own, with the operating system's as the interim.
5. **Validating the C build too?** The proposal is no: the validated module is the native build.
