# Cryptographic admissibility and approved-only policy

**Status:** normative architectural direction authorised 3 December 2026; implementation and theorem obligations remain open until accepted against an exact release. This is not a validation or proof claim.

Companion to [Seachest's module design](SEACHEST-CRYPTO-MODULE.md), its [draft Security Policy](../seachest/SECURITY-POLICY.md) and its [status for reviewers](../seachest/README.md). The approved list is the ISM's ASD-Approved Cryptographic Algorithms (AACA) only (David, 4 December 2026). An algorithm on it for a limited period is admitted with that end date in the release policy (§2): RSA signature *verification* only, until the end of 2030 (SEACHEST-CRYPTO-MODULE §4, RFC-schooner-identity ID-D7). Where that design permits legacy interoperability outside the module, this policy clarifies that such interoperability is not a trusted Capstan cryptographic service and cannot be presented as approved.

## 1. Mandatory policy

Capstan's trusted cryptographic services SHALL use Seachest's release-specific allowlist of approved algorithms, modes, parameter ranges, key types and permitted purposes. Approval refers to a named, versioned standards policy, not simply the presence of an algorithm in a standard. An approved primitive does not automatically make its composition, parameters or use approved.

- No obsolete or non-approved algorithm in the production cryptographic module; no legacy compatibility mode, insecure configuration flag or application-controlled downgrade.
- No bypass of the trusted interface through builtin shadowing, dependency substitution, foreign interfaces or internal entry points within the supported security profile.
- Hybrid post-quantum schemes are the default where appropriate, subject to review of the complete construction, binding, negotiation and approved-service classification. Neither constituent's approval establishes approval of the composite.
- Test-only deterministic entropy and other non-approved test services must be unavailable in production profiles, or explicitly isolated in non-production artifacts that cannot claim approved operation.
- All failures of policy admission, integrity, required self-tests or entropy health checks fail closed. No fallback to weaker services. Key lifecycle, nonce uniqueness, secret disposal and authorization constraints are enforced independently of algorithm selection.

### 1.1 Where the current tree does not yet conform

This policy is the target. These parts of Seachest as it stands on `main` (3 December 2026) do not yet meet it:

- **Test-only entropy ships in every build.** `seachest_open_known_answer_test()` and `seachest_open_for_failure_test()` are in every build today. Both report `approved = false`, and the Security Policy keeps whether they may remain as its open item 8. This policy answers that item: production profiles must not contain them. Builds do not yet conform; the planned change compiles them out of production builds.
- **Withdrawn services still in the tree.** PBKDF2, HKDF and standalone HMAC are withdrawn by §1.2 (8 December 2026) but are still in `lib/seachest/` and used by Gangway, the vault and Aldis designs. Removal is assigned to the owning lanes on #25.
- **Deprecated password schemes.** The password-scheme table can hold "deprecated" entries that still verify. They fit this policy only in one sense: a deprecated entry is still admitted by the release policy, kept so that existing records can be verified, and `needs_rehash()` is true for every record that uses it. An entry the policy no longer admits must be removed, not kept as deprecated. Today the table holds only the current entry.
- **The C build.** A C build runs Seachest's code without the integrity test. It always reports `approved = false` and is never the validated module. It belongs to no production profile: it is a non-production artifact in the sense of §1, for development and for checking the native build against.

### 1.2 The strict list (David, 8 December 2026)

Recorded from David's decisions of 8 December 2026 in his own conversation, which settle AUTH-FORMS-RFC Q17. They narrow §1.

- **The approved list is the ISM's ASD-Approved Cryptographic Algorithms and nothing else**, read strictly. In the December 2026 ISM that is SHA-2 for general-purpose hashing; AES in any mode except ECB; ECDH; ML-KEM; ECDSA; ML-DSA; and RSA, of which Capstan uses signature verification only, until the end of 2030 (ID-D7). DH is listed, but Capstan does not use it. SHA-3 and SHAKE are approved only inside ML-KEM and ML-DSA. The ISM lists no key-derivation function, no password hash and no standalone MAC.
- **Withdrawn as Seachest services:** PBKDF2, HKDF and standalone HMAC (including HMAC-SHA-2 for TOTP and `seachest_mac_*`). They are removed, not deprecated (§2), with no override.
- **Replacements.**
  - **Passwords: none, because Capstan is passwordless.** Sign-in is a passkey plus a hardware factor, and the vault unlocks with the hardware factor. Recovery uses approved key wrapping (AUTH-FORMS-RFC N3b, RFC-schooner-identity §6). No password store and no password-derived key exists anywhere in Capstan, and there is no legacy password path (David, 8 December 2026). This is enforced by what a password check can achieve, not by banning a name:
    - **Only Gangway can authenticate.** Only Gangway can create an authenticated principal, and a grant needs one (R1–R3, D1). A password check an application writes itself therefore grants nothing and unlocks no protected data. The checker rule that enforces this is to be proposed by the native-path lead.
    - **No password field exists.** Gangway's form definitions and Shroud have no password field type, and the typed `Html` refuses `<input type="password">`. Asking for a password means working round the system through `trust()`, where it is visible and audited.
    - **The CWE-916 provenance check stays as a backstop.**
    - **Legacy migration happens outside the production profile** (§2): the old system issues each user a one-time 256-bit enrolment token, which Gangway redeems once to register a passkey. It is stored only as a SHA-384 digest. No password reaches Capstan.
    - **Stated limit:** nothing stops a program from comparing a secret in plain code. The claim is that such a check never produces a grant.
  - **TOTP is dropped.** The second factor is a passkey or a hardware key.
  - **Key derivation:** the one-step KDF of SP 800-56C Rev. 2 with H = SHA-384, which uses only SHA-2. This replaces HKDF everywhere outside an approved protocol, including the hybrid KEM combiner.
  - **Message authentication:** AES-CMAC (SP 800-38B) or AES-GMAC (SP 800-38D).
  - **Random bits:** Seachest's DRBG is HMAC_DRBG, which is built on HMAC, so under this rule it
    becomes CTR_DRBG with AES-256 (SP 800-90A), the alternative the module design already named.
    The entropy source's SHA-512 conditioning is unaffected.
- **Exception: protocol-internal use inside an ASD-Approved Cryptographic Protocol only.** HKDF and HMAC-SHA-2 remain admissible inside the key schedule and record protection of TLS 1.3 (the ISM's TLS controls require SHA-2 for its HMAC and PRF) and of IPsec. They are implemented inside that protocol's own code and are never offered as a general Seachest service.
- **A second exception, Capstan's own: FIDO2 inside Shackle (David, 8 December 2026, answering Q18).** HMAC-SHA-256 and HKDF-SHA-256 are admissible only inside Shackle's CTAP2 implementation, in the PIN/UV auth protocol and in `hmac-secret` and WebAuthn PRF. They are never offered as a service. Without them a Capstan CTAP2 client could not handle PINs or derive a key from a security key. The vault would lose its hardware factor, and Schooner, which has no platform underneath to do CTAP2 for it, could not use PIN-protected security keys. Unlike TLS, CTAP2 is not an ASD-Approved Cryptographic Protocol. This exception is Capstan's own, and the papers say so. At TOP SECRET, where the ISM allows no P-256 and no SHA-256, the exception does not apply. Only P-384 or P-521 authenticators are accepted there, and the PIN protocol and `hmac-secret` are refused (CLASSIFICATION-RFC §4.2; David, 8 December 2026). At SECRET, P-256 keys are allowed, as the ISM allows.
- **Open consequences, not yet decided:**
  - Aldis's protocols and the HOL proofs in #917 use HKDF and HMAC, and need the replacements above.
  - Seachest's ACVP registrations, self-tests and draft Security Policy must follow the code as the withdrawn services leave.

## 2. Release policy and agility

Maintain a canonical, reviewable policy manifest for each release: standards references and revisions, algorithm and implementation identities, permitted services and parameters, minimum security strengths, key purposes, composition rules, effective dates and retirement dispositions. Bind its identity to compiler, module, executable and assurance evidence. Changes require security review, regression tests and reassessment of affected proofs and validation scope.

When an algorithm or parameter is withdrawn or no longer acceptable under the adopted policy, remove or disable it in subsequent production releases; do not offer an override. Migration is explicit and authenticated; legacy data requiring a retired algorithm must be handled outside the trusted production profile with separately assessed tooling. Do not silently downgrade or reinterpret stored records. Historical release evidence is retained, but must not be represented as current approval.

## 3. Target theorem: cryptographic admissibility

Let R be a pinned release, P_R its approved-service policy, H a supported execution environment, A the disclosed trust assumptions, and E an execution of an admitted production program. For every reachable cryptographic service event e in E, under A:

1. e is dispatched to the authenticated implementation identified by R and P_R;
2. its algorithm, mode, parameters, key class and declared service purpose are permitted by P_R;
3. its authorization and key-state preconditions hold;
4. required integrity and self-test checks have succeeded, with no intervening terminal error;
5. any failed precondition produces the specified refusal without a successful service result or weaker fallback.

Quantify over traces, including calls through dependencies, generated code and native lowering. Separate a complete-mediation theorem (every security-relevant cryptographic operation in the supported profile is represented by a service event) from service admissibility itself. Until complete mediation is established, the theorem covers only trusted interfaces, not arbitrary arithmetic, user-written algorithms, foreign code, external services or unsupported execution environments. The theorem does not by itself prove cryptographic strength, protocol correctness, entropy adequacy, side-channel resistance or application authorization correctness.

## 4. Proof and acceptance ledger

| ID | Required evidence | Initial disposition |
| --- | --- | --- |
| CA-01 | Closed policy schema, deterministic admission, rejection of unknown algorithms, modes and parameters | Open |
| CA-02 | Reserved builtin names, authenticated module and dependency identities, privileged operations bound to identity rather than paths | Open. Partly addressed: builtin shadowing is refused (#800, CWE-694), and a substituted or modified Seachest beside the builtins is refused (#805, CWE-494). The module boundary and the privileged builtins are still granted by path |
| CA-03 | Complete mediation and encapsulation across imports, dynamic dispatch, FFI and supported backends | Open |
| CA-04 | Key purpose, strength, lifecycle and service authorization invariants; no downgrade | Open |
| CA-05 | Fail-closed integrity, self-tests, entropy failures and error-state propagation | Open |
| CA-06 | Source/CCAM/native correspondence preserving policy and dispatch; pinned artifact provenance | Open |
| CA-07 | Independent algorithm and protocol-composition evidence, negative tests, platform entropy and leakage evidence | Open |
| CA-08 | Retirement and migration tests, release-policy identity and explicit validation scope | Open |

Each obligation requires exact release/commit identity, assumptions, implementation correspondence, negative witnesses and independent review. Machine-checked claims require named theorems and reproducible proof builds. Tests and CI are evidence but are not substitutes for proofs. Include attacks on builtin names, dependency identity, missing integrity metadata, non-approved test entry points and algorithm downgrade in regression coverage. Do not treat an inventory heuristic as proof of complete mediation.

## 5. Vulnerability-class exclusion

Trace CA obligations to CWE-327 (risky algorithms), CWE-326 (inadequate strength), CWE-328 (weak hash), CWE-330 (insufficient randomness), CWE-916 (insufficient password-hashing effort), CWE-494 (untrusted code identity), CWE-694 (multiple-source definition) and CWE-284 (improper access control). Scope each exclusion to its precise formal predicate, profile and assumptions; record remaining reachable cases and external dependencies. Do not claim whole-CWE exclusion solely from the algorithm inventory.

Password services require purpose-specific work factors, salt generation and migration policy beyond generic KDF parameter minima. Entropy health tests do not establish unpredictability on every platform. Constant-time source idioms and statistical leakage tests are not machine-code noninterference proofs.

## 6. Validation and disclosure

Distinguish approved algorithm specifications, internal vector results, algorithm certificates, entropy-source validation, module validation and formal assurance. FIPS 140-3 validation is a separate external process scoped to particular module versions and operational environments. No certificate, approval of a hybrid construction, or completed theorem is asserted here. Publish exact evidence and open obligations; the approved-service indicator must reflect actual policy admission and must not imply a certificate that has not been issued.
