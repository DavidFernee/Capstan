# Cryptographic policy

**Status:** Proposed policy for review; not a cryptographic certification  
**Applies to:** Capstan language builtins, standard library, runtime and future cryptographic providers  
**Owner:** Security architecture / standard-library workstream

## 1. Policy objectives

Capstan must use established cryptographic constructions, expose misuse-resistant APIs, bound attacker-influenced work, preserve algorithm agility and state its assumptions honestly. Cryptographic code is security-critical even when written in a memory-safe language: arithmetic, encoding, parameter parsing, nonce management, side channels and key lifecycle remain relevant.

This policy does not certify any implementation or provider. It is a normative direction pending review by the language, runtime, T1 standard-library and formal-verification owners.

## 2. Approved construction families

| Purpose | Construction | Policy |
|---|---|---|
| General-purpose collision-resistant digest | SHA-256 or stronger approved SHA-2/SHA-3 member | SHA-256 is acceptable for current integrity tagging and HMAC use. Do not use a bare digest as a MAC. |
| Message authentication | HMAC-SHA-256 or stronger approved HMAC | Prefer a reviewed provider where practical. Compare fixed-length tags without content-dependent early exit. |
| Password-based key derivation | None | Capstan has no passwords, so nothing stores one, checks one or derives a key from one (section 3). |
| Authenticated encryption | A reviewed AEAD construction such as AES-GCM or ChaCha20-Poly1305 | Not yet exposed as a Capstan standard API. Do not implement a bespoke mode or combine encryption and MAC ad hoc. |
| Randomness | Operating-system CSPRNG or reviewed provider interface | No PRNG, timestamp, process ID or map hash key may be repurposed as application cryptographic randomness. Fail closed on entropy failure. |

Algorithm selection must be revisited against the current Australian Government ISM/ASD guidance, relevant NIST publications and deployment requirements before a release claims approved-cryptography alignment. Algorithm names alone do not imply module validation.

## 3. No passwords

- Capstan has no passwords ([CRYPTOGRAPHIC-ADMISSIBILITY](architecture/CRYPTOGRAPHIC-ADMISSIBILITY.md) §1.2; [decision 7 of 13 December 2026](architecture/DECISIONS-2026-12-13.md)). The builtins `hash_password()`, `verify_password()` and `needs_rehash()` and Seachest's `seachest_pbkdf2()` were removed, with no replacement and no override.
- People sign in with a passkey or a security key. Shackle (`lib/shackle/`) is the library for it, and is not finished.
- Users of an older system move over by a one-time enrolment token, redeemed once to register a passkey. No password reaches Capstan.
- The compiler still refuses to hash a value that may be a password with `hash()` (CWE-916). It is a backstop: it cannot recognise a password in ordinary text.

## 4. Input and output limits

All public cryptographic entry points must define:

- maximum key length;
- maximum salt length and minimum salt entropy/length for the construction;
- exact output length or a small documented range;
- allowed iteration/cost range;
- maximum aggregate work and allocation;
- malformed input behaviour;
- concurrency/admission expectations where used in a service.

Reject invalid parameters before allocating large buffers or beginning expensive computation. Invalid parameters must return a distinguishable error under the agreed `Result<T,E>` model; an empty byte list must not ambiguously mean both a valid result and invalid request.

Byte-oriented interfaces must validate every element is in 0..255, or use a byte type that makes out-of-range values unrepresentable. Do not silently mask arbitrary integers into bytes at an API boundary.

## 5. Key and secret lifecycle

- Secret keys and intermediate key material must use secret-aware storage, not ordinary general-purpose collections, where the runtime can provide a meaningful isolation/wipe contract.
- Minimise copies and lifetime. Wipe temporary key material on all success and failure paths using a non-elidable primitive with platform/compiler evidence.
- Audit callee-local cryptographic scratch as well as caller-owned buffers. Wiping an outer HMAC state does not erase message schedules or working variables created inside the SHA-256 compression function. Verify wipe behaviour in optimised machine code for each claimed compiler/target.
- Garbage-collection-time wiping is a fallback for reclaimed secret allocations, not deterministic destruction. Do not promise when collection occurs.
- Document that environment variables may remain in the host process environment after copying into a Capstan Secret.
- Do not claim erasure from registers, compiler spills, swap, crash dumps, hibernation images, hardware caches or physical media without separate platform controls.
- Keep secret values out of logs, diagnostics, formatting, panic messages, serialization and error details.
- Secret comparisons must state whether length is observable. A fixed-length comparison does not become length-hiding merely because its byte loop is constant-work.

## 6. Randomness

- Use the operating system's cryptographically secure random source or an independently reviewed provider.
- Failure to obtain the requested number of bytes is a hard failure; never fall back to a time-seeded or predictable generator.
- Random API contracts must specify blocking behaviour, failure behaviour, platform coverage and whether output is suitable for keys, salts, nonces or identifiers.
- Salts need uniqueness/unpredictability appropriate to the KDF. AEAD nonces have construction-specific uniqueness requirements and must never be generated by an ad hoc counter without persistent uniqueness guarantees.
- Per-process SipHash keys protect hash-table collision resistance; they are not a general-purpose random API.

## 7. Authenticated encryption

No public `seal()`/`open()` API is currently established. Before introduction:

- choose an established AEAD construction and reviewed implementation/provider;
- bind algorithm/version, nonce, tag and associated-data semantics in a canonical envelope;
- require unique nonces per key where the construction requires it;
- define key separation, rotation, key identifiers and failure handling;
- reject truncated tags and malformed envelopes before releasing plaintext;
- ensure decryption does not expose unauthenticated plaintext;
- bound ciphertext, plaintext and associated-data sizes;
- test published vectors, tampering, truncation, nonce reuse handling, cross-version decoding and independent implementations.

Do not design a custom encryption mode or invent cryptographic primitives.

## 8. Provider and assurance requirements

For each implementation/provider, record:

- exact algorithm and parameter profile;
- implementation name, version, build options and platform;
- source and supply-chain provenance;
- published vectors and independent differential tests;
- fuzzing and malformed-input tests;
- side-channel/constant-time evidence and its target/compiler scope;
- key/temporary erasure evidence;
- known limitations and unsupported platforms;
- whether a validated cryptographic module is used.

FIPS 180-4 or RFC conformance is not FIPS 140-3 module validation. A self-implemented primitive, even with passing vectors, must not be described as validated or independently audited.

### Additional current implementation gaps

- The removed C `cap_sha256_block()` wiped its local scratch; whether Seachest's SHA-256 working state is erased has not been established, and optimised machine-code inspection would still be needed before claiming compiler/target-level erasure.

## 9. Current Capstan status

- The `hash()` and `hash_verify()` builtins run Seachest's code (`lib/seachest/builtins.cap`, embedded in the compiler) since #791; the C implementations in `runtime/capstan_rt.h` were removed.
- Seachest (`lib/seachest/`) implements SHA-256 and HMAC-SHA-256, among others, and is compared against Python `hashlib`/`hmac`, published examples and NIST ACVP vectors; `lib/crypto.cap` was retired in #791.
- The current test suite does not establish constant-time machine code, complete scratch erasure, a maximum-cost policy or cryptographic-module validation.
- There is no current public AEAD or general secure-random API in the language reference.

## 10. Required release gates

A cryptographic release must not pass solely because known-answer tests pass. Require:

1. reviewed algorithm and parameter policy;
2. strict, bounded input parsing and work limits;
3. published known-answer vectors;
4. independent implementation comparison;
5. malformed-input and mutation/fuzz tests;
6. boundary tests for every parameter and allocation limit;
7. concurrency and request-admission analysis for expensive operations;
8. secret-lifecycle and error-path review;
9. platform/compiler-specific side-channel claims, if any;
10. documented provider, dependency and trusted-base assumptions.

Any failed or unavailable gate must be recorded as an explicit limitation, not silently waived.
