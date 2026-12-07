# RFC: a default password vault library, with a measurable bar against Apple Passwords

> **Amended 8 December 2026 (David; CRYPTOGRAPHIC-ADMISSIBILITY §1.2).** Capstan is passwordless,
> and PBKDF2, HKDF and standalone HMAC are withdrawn. The master password, its PBKDF2 unlock KDF
> (§4.1, P2, Q3) and HKDF in the key hierarchy are withdrawn: the vault unlocks with the
> compulsory hardware factor, keys are derived with the one-step SHA-384 KDF of SP 800-56C, and
> recovery uses approved key wrapping. FIDO2 `hmac-secret` remains admissible inside Shackle's CTAP2 implementation (Q18, answered 8 December), so the hardware factor stands. The
> sections named keep their first text until the vault owner rewrites them; this note governs
> where they differ.

**Status:** proposed, 2 December 2026, as a companion to
[AUTH-FORMS-RFC.md](AUTH-FORMS-RFC.md). Design only: this RFC adds no code. **It needs David's own
approval.**
**Requested by:** David (2 December 2026): a password vault as a Capstan library, "more secure than
Passwords in the Apple ecosystem", available in Anchor with one click.
**Author:** Claude (Worker 6, docs).

## 1. Summary

The proposed library is **Lazarette** (the name is open, Q1). It keeps every key on the client, and
its sync server sees only ciphertext.

- **Unlocking.** A memory-hard KDF over the master password is combined with a secret key bound to
  the device.
- **Items.** Each item is sealed with AES-256-GCM, and its metadata is authenticated.
- **Algorithms.** Only algorithms approved by NIST and/or ASD (D2, §4.12).
- **Hardware unlock factor.** Compulsory (D1).
- **Formats.** Formats and costs are versioned through a scheme table, as #754 does for password
  hashes.
- **Other features.** Origin-exact autofill, passkeys as items, breach checking that never sends a
  password or its full hash, and sharing to recipients' public keys.
- **Recovery.** No vendor backdoor.

"More secure than Apple Passwords" is **not used as a slogan**. Section 3 lists Apple's published
properties one by one. For each, it says what the vault does and how that is checked, and it shows
where Apple is stronger today. The comparison may be stated publicly only for the claims whose
gates have passed (section 9), and only after an independent review.

## 1a. Design principle: beyond best practice, easier than it (David, 2 December)

- **Best practice baseline:**
  - **Apple Passwords** (section 3);
  - NIST SP 800-63B-4 **AAL3** for the unlock: a hardware, phishing-resistant factor with
    non-exportable keys;
  - OWASP ASVS 5.0 **Level 3** for storage cryptography and secret handling.
- **The vault must exceed that baseline:** a compulsory hardware factor, hybrid post-quantum
  sharing and sync, no vendor escrow, and exact-origin autofill.
- **The vault must also be easier to use.** Measured targets, tested with scripted usability tests
  (at least 12 participants per round, instrumented, against Apple Passwords on the same tasks) and
  with action counts asserted in CI:

| Measure | Target |
|---|---|
| Daily unlock | One touch of the hardware key with UV (PIN or biometric); median under 3 seconds (N-V1) |
| Fill a login on a known origin | At most 2 actions |
| Create a vault, including hardware enrolment and the recovery kit | At least 95 % complete unaided; median under 3 minutes |
| Recover after losing the hardware key, with no support | At least 90 % succeed |
| Phishing look-alike origins filled | Zero |

## 1b. Novel mechanisms (approved by David, D5)

These follow AUTH-FORMS-RFC §3a. N1–N7 apply to the vault's sync sign-in. The vault-specific
mechanisms below are all approved, and are still bound by D2–D4: algorithms approved by NIST and/or
ASD, no SHA-1, and hybrid post-quantum.

| # | Mechanism | Security gain | Usability gain | Approved-algorithm status | Maturity and risk | Status |
|---|---|---|---|---|---|---|
| N-V1 | **Daily unlock by hardware key with UV**; the master password only on a new device, after recovery, or every 14 days | Still two factors (the key, plus its PIN or biometric); the PBKDF2 weakness matters less because the password is rarely the gate | No typing day to day | CTAP2 `hmac-secret` uses ECDH P-256, AES-256 and HMAC-SHA-256, all approved; conventional only (O1) | Depends on authenticator support for UV with `hmac-secret` | **Approved** (V3) |
| N-V2 | **Time-delayed recovery with a cancel window** (as N3), plus threshold recovery across the user's devices (N3b) | Stops a stolen recovery kit being used silently | No support desk needed | As N3 and N3b | As N3 and N3b | **Approved** (V6) |
| N-V3 | **Key transparency for sharing:** recipients' public keys published in an append-only, signed log that clients audit (in the style of CONIKS, or Apple's Contact Key Verification) | A server cannot substitute a recipient's key unnoticed | No manual fingerprint checks on the common path | Hybrid signatures (ECDSA P-384 plus ML-DSA-87) and SHA-384 Merkle trees | Research-grade in open source; operational cost of the log | **Approved** (V9) |
| N-V4 | **Compiler-enforced secret egress:** a decrypted item is a `Secret` that can reach only the autofill sink for its exact origin, the clipboard with expiry, or an export; any other flow is a compile error | Leaks through logs, accessibility or the wrong origin become impossible states | Nothing for the user to do | — | Needs checker support (native-path lead) | **Approved** (V2, with AUTH-FORMS-RFC A13) |

## 1c. Misuse inventory for the vault (D6)

The principle and method of AUTH-FORMS-RFC §3b apply: every mistake is either **(a)** rejected by
the compiler, with a reject test, or **(b)** decided by the library, with a no-bypass test. The rows
of §3b also apply (crypto choice, nonces, randomness, secrets in logs, deserialisation). The rows
below are specific to the vault.

| Area | How it is made impossible | CWE | Proof |
|---|---|---|---|
| Unlock without the hardware factor | (b) The unlock key needs the factor's output; no API accepts its absence (D1) | 308 | No-bypass: unlock fails with every combination that lacks the factor |
| KDF and costs | (b) From the scheme table only; the table test refuses entries below the floor | 916 | Table tests |
| Plaintext leaving the vault | (a) A decrypted item is a `Secret` that can reach only three sinks: exact-origin autofill, the clipboard with expiry, or export (N-V4, C2) | 200, 312, 532 | Reject: every other sink |
| Autofill to the wrong origin | (a) A fill takes an `Origin` value that only the canonical exact-match function produces | 346 | Reject: filling with a `string`. The phishing corpus |
| Export | (b) The export is sealed by default; a plaintext export needs the full second factor and an explicit confirmation through the library; no raw export API | 311 | No-bypass: the export API surface |
| Sharing | (b) Only hybrid sealing to verified recipient keys (N-V3); no API to share in plaintext or to an unverified key | 311, 322 | Reject: sharing a plain `Secret`. Key-substitution test |
| Sync | (b) The library verifies every manifest; no API accepts an unverified manifest | 345, 353 | Rollback and fork tests |
| Zeroisation | (b) Zeroisation on lock or drop belongs to the runtime and library (P7); apps cannot keep a decrypted copy outside a `Secret` (a) | 226, 244 | Memory-disclosure tests (V8) |

Residual risk: a user who exports in plaintext after confirming, or who shares with the wrong
person. The confirmation step and the required second factor are the mitigation.

## 2. Scope

**In scope:**
- the vault format;
- the key hierarchy;
- unlocking, items, autofill rules, passkeys, breach checking, sharing, recovery and export;
- a sync protocol that does not trust the server;
- the Shroud vault app that Anchor produces in one click.

**Out of scope for the first version:**
- browser extensions (Q4);
- enterprise administration.

## 3. Apple Passwords' published properties, and what the vault must do

Sources: Apple Platform Security guide, published 19 December 2024, section "Passcode and password
management". Below, "the guide" means that document. Apple's own wording governs; this table
summarises it.

| # | Apple's property (guide section) | The vault | How it is checked |
|---|---|---|---|
| A1 | Synced keychain items are encrypted end to end: only devices in the user's circle of trust can decrypt them, not Apple. Device syncing identities are P-384 keys ([Secure keychain syncing](https://support.apple.com/guide/security/secure-keychain-syncing-sec0a319b35f/web)) | Always end to end, with no opt-in tier. Keys never leave a client unwrapped. The server stores opaque blobs and a signed manifest (§4.7) | Server test double: after a full sync, the server's whole store is scanned for any key, plaintext item or password-derived value; none may appear. Protocol review against §8 |
| A2 | Keychain recovery escrows the keychain keys to HSM clusters. The iCloud security code is checked by SRP, so the code is not sent to Apple. 10 attempts, after which the record is destroyed ([Escrow security for iCloud Keychain](https://support.apple.com/guide/security/escrow-security-for-icloud-keychain-sec3e341e75d/web)) | **No escrow service.** Recovery uses a recovery kit or k-of-n social recovery, both held by the user (§4.9). Nothing on the server can open the vault | A test with a full server compromise (all data, all keys) cannot decrypt the vault. Code review: no recovery endpoint exists. **Trade-off:** the user can lose access permanently (stated in the app) |
| A3 | Password Monitoring checks a short on-device list first. Other passwords go through a private set intersection whose server sees a 15-bit prefix of a SHA-256 hash, in padded, scheduled batches ([Password Monitoring](https://support.apple.com/guide/security/password-monitoring-sec78e79fc3b/web)) | A local list first, then a k-anonymity range query. The prefix is at most 15 bits, queries are padded to a fixed batch size on a fixed schedule, and the password and full hash never leave the device (§4.6). PSI is a later stage | Network-capture test: only prefixes leave the device, the batch size is constant and the timing does not depend on vault use. **Apple's PSI hides more** than a plain range query today, so the vault does not claim parity on A3 until its PSI stage |
| A4 | Password AutoFill gives an app credentials directly only when the app is associated with the website; no credential reaches an app until the user consents ([Password AutoFill security](https://support.apple.com/guide/security/password-autofill-security-sec7aefe77c3/web)). The guide does not state the domain-matching rule for websites | **Exact-origin matching** (scheme, host, port). No subdomain, registrable-domain or look-alike matching; extra origins only by explicit user choice. HTTPS only. A user action is needed for each fill, and nothing fills into a cross-origin frame (§4.5) | Phishing corpus of near-miss origins (subdomain, sibling domain, IDN homograph, `http`, a different port, path tricks, `user@host`): zero fills. Origin parsing fuzzed |
| A5 | Automatic strong passwords: generated passwords ([Automatic strong passwords](https://support.apple.com/guide/security/automatic-strong-passwords-secc84c811c4/web)) | Generator from the CSPRNG, at least 128 bits of entropy by default, with per-site rules for character sets | Entropy computed from the rule set and asserted; statistical tests on output; the generator draws only from the CSPRNG builtin |
| A6 | Sending passwords: credentials sent to a nearby device ([Sending passwords](https://support.apple.com/guide/security/sending-passwords-sec8839a8de2/web)) | Sharing by public key, per recipient: each shared item's key is sealed to the recipient's X25519 key and signed with the sender's Ed25519 key. Fingerprints are verified out of band. Revoking access rotates the item key (§4.8) | Known-answer vectors; a test that a non-recipient cannot open; a test that after revocation the next version cannot be opened |
| A7 | Keychain items are protected on the device by Data Protection, with hardware-backed key protection (Secure Enclave), described in the guide's encryption and keychain sections | **A hardware unlock factor is compulsory (D1).** A FIDO2 security key's `hmac-secret` output, or a key sealed in the TPM or Secure Enclave, is mixed into the unlock key. A vault cannot be created without one | Tests: unlock fails without the hardware factor; there is no software-only path; the recovery path (§4.9) also needs two factors. Parity with Apple is claimed only once V2's hardware gate passes |
| A8 | Passkeys sync as keychain items (Apple Platform Security; [About the security of passkeys](https://support.apple.com/en-gb/102195)) | Passkeys are first-class items: P-256 private key, RP ID, user handle and signature counter, sealed like any item. Assertions are made only for an exact RP ID match (§4.4) | WebAuthn conformance vectors; RP ID mismatch tests |

**What "more secure" can mean, concretely.** The claim is the set of rows where the vault's
behaviour is strictly stronger and its gate has passed:

- **A1:** encryption end to end is unconditional;
- **A2:** no vendor-held escrow;
- **A4:** an exact-origin rule that is published and tested;
- **all items:** a documented open export format (§4.10).

The table also shows where Apple is stronger:
- **A3**, until a breach check approved by NIST or ASD exists (§4.6);
- **A7**, until the hardware gate in V2 passes;
- **the unlock KDF:** PBKDF2 is not memory-hard (§4.1).

A public statement must list them.

## 4. Design

### 4.1 Key hierarchy

- **Master password:** entered by the user, held as `Secret`.
- **Unlock key:**
  - stretched key = `PBKDF2-HMAC-SHA-512(master password, salt, c)`, with salt and `c` from the
    scheme table;
  - unlock key = `HKDF-SHA-512(stretched key || device secret key || hardware factor output,
    "lazarette unlock v1")`, a two-step key derivation per SP 800-56C;
  - the hardware factor output is a FIDO2 `hmac-secret` response, or a value unsealed by the TPM
    or Secure Enclave; it is compulsory (D1).
- **The KDF is not memory-hard, and that is a known weakness.** Argon2id is approved by neither
  NIST nor ASD, so D2 excludes it. PBKDF2 is approved in SP 800-132 and named in SP 800-63B-4, but
  it is cheap to attack with GPUs and ASICs compared with a memory-hard function.
  - **What compensates:** the compulsory hardware factor and the 128-bit device secret key. A
    stolen copy of the vault cannot be attacked by guessing passwords at all without both. A
    thief who has the device still lacks the hardware factor.
  - **The iteration floor:** `c` ≥ 1,000,000 with HMAC-SHA-512 (Q3). This is higher than the
    600,000 that #754 uses for sign-in passwords, because unlocking is rare.
- **Device secret key:** 128 random bits, created when the vault is created. It is stored on each
  enrolled device and printed in the recovery kit, never on the server. A stolen server copy of the
  vault therefore cannot be attacked by guessing the password alone.
- **Vault keyring:**
  - a random vault key, sealed by the unlock key;
  - a random key for each item, sealed by the vault key;
  - **hybrid key pairs (D3), sealed by the vault key:**
    - for sharing: ECDH P-384 together with ML-KEM-1024;
    - for signing: ECDSA P-384 together with ML-DSA-87.
- **Sync authentication:** a separate key derived from the unlock key with HKDF-SHA-512, so the server never
  sees anything that can decrypt the vault.

### 4.2 Scheme table: upgrades without lockout

This follows #754's model.

- **A table of accepted schemes, newest first.** Each entry fixes the KDF and its costs, the AEAD
  and the nonce size, for example `vault1$pbkdf2-sha512$1000000$aes256gcm`.
- **New vaults and every re-seal use the newest entry.** A record names its scheme, and a record is
  accepted only if its scheme is *exactly* a table entry.
- **Costs come from the table, never from the record**, so a forged header cannot lower or inflate
  them.
- **Upgrading:** on unlock, `needs_reseal` re-derives the unlock key under the newest entry. Old
  entries are retired one release later, as in #754.
- **Floors:** at least 1,000,000 iterations of PBKDF2-HMAC-SHA-512, and AES-256 only. The test
  refuses a table entry below either floor, or one using an algorithm outside §4.12.
- **Mandatory randomness:** salts (16 bytes) and GCM nonces (96 bits) come from the CSPRNG and are
  never supplied by the caller. Random 96-bit nonces stay within SP 800-38D's limit of 2^32
  encryptions per key, because every item has its own key and each re-seal of an item draws a
  fresh key. A record with a missing or short salt or nonce
  never parses. A fast hash (SHA-x, an unsalted KDF) can never appear in the table.

### 4.3 Items

- **Sealing:** each item is sealed with AES-256-GCM (SP 800-38D) under its own key, with a 128-bit
  tag.
- **Associated data:** vault id, item id, item version, scheme id and item type, so an item cannot
  be moved, rolled back within its history, or re-labelled without detection.
- **Encrypted inside the item:** origins, usernames, titles and notes. The server learns only
  opaque ids and sizes, padded to size buckets.
- **Types:** login (password, origins, username), passkey, secure note, TOTP seed, and card (later).

### 4.4 Passkeys

- **Stored as items:** passkeys are stored and synced like other items.
- **Signing:** assertions are signed in the client and only for an exact RP ID match. User
  verification is required by default, and the signature counter is kept.
- **Algorithms:** ES256 (ECDSA P-256) only, the WebAuthn algorithm approved by both NIST and ASD.
  EdDSA and RSA passkeys are not created.
- **Prerequisites:** P-256 ECDSA signing, and the bounded CBOR/COSE parser shared with
  AUTH-FORMS-RFC's WebAuthn stage.

### 4.5 Origin-bound autofill

- **Matching:** an item fills only where the page's origin exactly equals a stored origin, after
  canonicalisation (lower-case host, IDNA to A-labels, default port). There is no wildcard and no
  "same site" matching.
- **Mixed scripts:** IDN labels that mix scripts are shown to the user as A-labels.
- **Filling:** only on a user action, never on page load, and never into a cross-origin frame.
- **First target:** Shroud apps (an in-process API). Browser integration is Q4.

### 4.6 Breach checking

- **Local first:** check against a local list of common passwords.
- **Then a SHA-256 range query (D4):**
  - send a SHA-256 hash prefix of at most 15 bits, padded to a constant batch on a fixed schedule,
    and compare locally;
  - **no SHA-1 lookups.** The widely used public range API is keyed by SHA-1 (and NTLM) prefixes,
    so the vault does not use it;
  - the remote check ships when a SHA-256 range service exists, or when the project builds one;
  - until then only the local list is checked, and row A3 is reported as Apple stronger.
- **Never sent:** passwords, full hashes, and the number of items.
- **Later:** a PSI built on approved primitives (ECDH P-384 based) to close row A3.

### 4.7 Sync with an untrusted server

- **Storage:** the server stores sealed items and a **manifest** signed with the vault's hybrid key: ECDSA P-384 **and** ML-DSA-87, and both signatures must
verify.
- **Manifest contents:** a monotonic version, the hash of the previous manifest, and each item's id,
  version and ciphertext hash.
- **Client checks:**
  - each client remembers the highest manifest version it has seen;
  - it rejects any manifest that is older (rollback), that forks the hash chain, or whose items do
    not match their listed hashes;
  - a server that drops, reorders or replays items is detected.
- **Conflicts:** resolved on the client, keeping both versions and asking the user.
- **Signing in to sync:** the server stores a verifier derived from the sync authentication key.
  **Bosun's Locker rule applies** (AUTH-FORMS-RFC §7): that verifier is a `PasswordHash` record under
  the #754 scheme table, never a fast hash. Vault blobs are ciphertext columns, not password
  columns.

### 4.8 Sharing

- **Sealing, hybrid by default (D3):**
  - **key agreement:** the item key is sealed to each recipient with ECDH P-384 (SP 800-56A
    Rev. 3, one-pass, with the sender's ephemeral key) **and** ML-KEM-1024 (FIPS 203);
  - **combining:** the two shared secrets are joined as `Z′ = Z_ECDH ∥ K_ML-KEM` and fed to the
    two-step key derivation of SP 800-56C Rev. 2. The wrapping key therefore stays secret if
    either algorithm holds;
  - **wrapping:** with AES-256-GCM;
  - **signing:** the sender signs with ECDSA P-384 **and** ML-DSA-87, and both signatures must
    verify.
- **X25519 is not used:** it is not in SP 800-56A Rev. 3. NIST announced a revision on
  6 January 2026, but none is final.
- **Recipient keys:** trusted on first use, with a fingerprint comparison offered (a safety
  number).
- **Revocation:** re-seal the item under a new key for the remaining recipients. Revocation cannot
  take back what a recipient has already read; the app says so.

### 4.9 Recovery without a backdoor

| Option | Holds | Trade-off |
|---|---|---|
| Recovery kit (default) | Printed page or PNG (Shroud's PNG export) with the device secret key and a recovery code that opens a recovery-sealed copy of the vault key | Whoever holds the paper can open the vault; it must be stored like a key |
| Social recovery (optional) | The recovery secret is split k-of-n with Shamir sharing; each share is sealed to a trusted contact's public key | Contacts can collude (k of them); too few reachable contacts means loss |
| None | — | Forgetting the master password, or losing every device and the kit, means the data is lost. The app states this when the vault is created |

There is no server-side or vendor recovery, by design (row A2).

### 4.10 Memory, export and locking

- **Secrets:** every secret is `Secret`, and the vault holds plaintext only while unlocked.
- **Zeroisation:** keys and decrypted items are zeroised when the vault locks or a value is
  dropped. This needs runtime support (P7), because the collector and string copies can leave
  copies today. Until P7 lands, the vault documents that it cannot claim memory hygiene.
- **Locking:** automatic, after an idle period and when the system sleeps.
- **Clipboard:** copied secrets are cleared after 30 seconds.
- **Accessibility:** Shroud's secure field already keeps secrets out of the accessibility tree.
- **Export:** an open, documented format (a versioned JSON schema), sealed with a key derived from
  an export passphrase by default. A plaintext export requires explicit confirmation with a
  warning. Import accepts the common CSV formats and the vault's own format.

### 4.11 MFA and the vault (AUTH-FORMS-RFC D4)

MFA is required for all Capstan authentication. For the vault, the honest position is as follows.

- **Local unlock is genuine MFA (D1).** It takes the master password (something you know) and a
  compulsory hardware factor (something you have, kept apart from the vault file). The device
  secret key is a third input. On its own it would **not** count as a factor against a device
  thief, because it sits on the same device as the vault.
- **What the device key adds:** a copy of the vault taken from the sync server, a backup or an
  export is useless without it.
- **Anything that leaves the device requires full MFA.** Signing in to the sync server, enrolling
  a new device and accepting a share all require Gangway sign-in with both factors (TOTP or a
  passkey). A new device also needs the device secret key, either from the recovery kit or from an
  existing device, so it holds three proofs.
- **Hardware factors accepted:** a FIDO2 security key with `hmac-secret`, or a key sealed in the
  TPM or Secure Enclave. A software-only vault cannot be created. Enrolling a second hardware key is
  strongly encouraged at creation, because losing the only one means using the recovery kit.
- **Recovery never bypasses MFA:**
  - the recovery kit (something you have, on paper) plus the master password opens a
    recovery-sealed copy of the vault key;
  - the user must then enrol a new hardware factor before the vault opens normally;
  - restoring sync access also needs a Gangway factor or one of its recovery codes
    (AUTH-FORMS-RFC §4.6).

### 4.12 Approved algorithms (normative, D2)

Only algorithms approved by NIST and/or ASD may be used. The ASD sources are the ISM's *Guidelines
for cryptography* (September 2026) and its ASD-Approved Cryptographic Algorithms (AACA). Anything not
listed here is refused by the scheme tables' tests.

| Use | Algorithm | NIST | ASD (ISM) |
|---|---|---|---|
| Item encryption, key wrapping, export | AES-256-GCM, 96-bit random nonce, 128-bit tag | FIPS 197, SP 800-38D | AACA; AES-256 preferred (ISM-1769) |
| Password stretching | PBKDF2-HMAC-SHA-512, c ≥ 1,000,000, 16-byte salt | SP 800-132; named in SP 800-63B-4 | **Not listed.** Allowed under "and/or" |
| Key derivation | HKDF-SHA-512 (two-step) | SP 800-56C Rev. 2 | HMAC-SHA-2 is listed only inside protocols. Allowed under "and/or" |
| Hashing | SHA-512 / SHA-384 (SHA-256 only where an external format requires it) | FIPS 180-4 | AACA; SHA-384/512 preferred; SHA-256 not approved beyond 2030 (ISM-1766) |
| Signatures | ECDSA P-384 (vault keys); ECDSA P-256 (WebAuthn ES256, Secure Enclave) | FIPS 186-5, SP 800-186 | AACA; P-384 preferred; ECDSA not approved beyond 2030 (ISM-0475) |
| Key agreement | ECDH P-384 | SP 800-56A Rev. 3 | AACA; P-384 preferred; not approved beyond 2030 (ISM-0474) |
| Post-quantum | ML-KEM-1024, ML-DSA-87 (hedged) | FIPS 203, FIPS 204 | AACA; preferred sets (ISM-1995, ISM-1991, ISM-1992) |
| Random bits | OS CSPRNG | SP 800-90A/B/C conformance is a platform assumption | — |
| **Excluded** | Argon2id, ChaCha20 and XChaCha20-Poly1305, X25519, SHA-1 | Argon2id, ChaCha20 and XChaCha20: not approved. X25519: not in SP 800-56A Rev. 3. SHA-1: being retired by 2030 | None is in the AACA |

**Hybrid by default (D3).** Every asymmetric operation the vault controls runs a conventional
algorithm **and** a post-quantum one together:
- **key agreement:** ECDH P-384 plus ML-KEM-1024, combined through SP 800-56C Rev. 2 so the result
  is secure if either holds;
- **signatures:** ECDSA P-384 plus ML-DSA-87, and both must verify.

Each hybrid is **one entry** in the scheme table. Moving to post-quantum only, once the conventional
algorithm is deprecated and PQC is standard, is a table change: the hybrid entry goes from current,
to deprecated, to removed (§4.2).

- **Symmetric algorithms already suffice against quantum attack.** Grover's algorithm at best
  halves the effective strength of a symmetric key or a hash's preimage resistance. AES-256 keeps
  about 128 bits, and SHA-384 or SHA-512 keep at least that. NIST's transition plan (IR 8547,
  draft) and ASD's ISM-1917 both keep AES-256 and SHA-384/512 for after 2030.

**Approval of the post-quantum algorithms:**
- **NIST:** FIPS 203 (ML-KEM) and FIPS 204 (ML-DSA), published 13 August 2024.
- **ASD:** both are in the AACA in the ISM's *Guidelines for cryptography* (September 2026). The
  ISM accepts ML-KEM-768 or 1024 (1024 preferred, ISM-1995) and ML-DSA-65 or 87 (87 preferred,
  ISM-1991), with the hedged variant preferred (ISM-1992).

**Known limitation: hardware and passkeys are conventional only.** FIDO2 authenticators (including
`hmac-secret`), WebAuthn passkeys, and keys in the Secure Enclave or TPM offer only ECDSA and ECDH
today.
- **Effect:** the hardware unlock factor and passkeys are conventional-only until those platforms
  support post-quantum algorithms. This is open item O1, tracked in the scheme table.
- **Mitigation:** everything the project controls is hybrid (sharing, manifest signatures, sync).
  The hardware factor's output is one input to a symmetric key derivation together with the
  password and the device key, so a quantum attack on the factor's ECDH alone does not reveal the
  vault key.

**Ed25519** is NIST-approved (FIPS 186-5) but not in the AACA. It would be allowed under "and/or",
but the vault does not use it, so that one ECDSA family serves both lists.

**After 2030.** For products used beyond 2030, ISM-1917 requires support for ML-KEM-1024,
ML-DSA-87, SHA-384/512 and AES-256. ASD will stop approving ECDH and ECDSA after 2030. Because the hybrid
entries are already the defaults, that cut-off needs only a table change: add post-quantum-only
entries, then retire the hybrids without locking anyone out (§4.2).

## 5. Threat model

| Adversary | Defence | Residual risk |
|---|---|---|
| Stolen device, locked | Compulsory hardware factor (kept apart from the device), plus the password and device key; nothing decrypted at rest | A thief with both the device and the hardware key can guess offline at PBKDF2 cost, which is not memory-hard (§4.1) |
| Stolen password, no device | Device key needed locally; Gangway MFA needed for sync | — |
| Stolen device, unlocked | Auto-lock; re-entering the master password to reveal or export | Data visible while unlocked |
| Compromised sync server | Ciphertext only; signed, hash-chained manifest; rollback and fork detection; verifier as `PasswordHash` | Denial of service; metadata (timing, padded sizes, item count up to padding) |
| Malicious or phishing page | Exact-origin fill; user action; no cross-origin frames; passkeys bound to the RP ID | A compromised legitimate origin receives its own credential |
| Memory disclosure (core dump, swap, another process) | `Secret`, zeroisation (P7), short unlock window | Until P7: copies may remain; stated |
| Coerced unlock | No technical defence claimed. A duress or decoy vault is Q5 | Stated plainly |
| Recipient of a shared item | Sealed to them alone; revocation re-seals | Cannot revoke what was read |
| Malicious import file | Bounded parsers; `Tainted` input; size limits | — |
| Supply chain of the library | Capstan-only implementation, reviewed primitives, reproducible build | Trust in the compiler and runtime, as for all Capstan programs |

## 6. Missing prerequisites

| Id | Needed | Today |
|---|---|---|
| P1 | Secure random bytes for programs as `Secret` | Missing (AUTH-FORMS-RFC P2) |
| P2 | PBKDF2-HMAC-SHA-512 (SHA-512 is needed; `lib/crypto.cap` has SHA-256, HMAC-SHA-256 and PBKDF2-SHA-256) | SHA-512 missing |
| P3 | AES-256-GCM, constant-time (no table lookups) | Missing |
| P4 | HKDF-SHA-512 | Easy to build once SHA-512 exists |
| P5 | ECDH and ECDSA on P-384 (and P-256), **and** ML-KEM-1024 and ML-DSA-87, all needed from the start because hybrid is the default (D3) | Missing |
| P6 | CBOR/COSE parser; a FIDO2 (CTAP2) client for `hmac-secret`; a TPM or Secure Enclave interface | Owned by Shackle (SHACKLE-FIDO-RFC D5; Worker 4): its CBOR codec (SH1) and CTAP2.1 client with `hmac-secret`. Not yet complete; the hardware factor is compulsory, so these are V2 blockers |
| P7 | Runtime zeroisation of `Secret` buffers, and secrets kept out of collector copies | Missing |
| P8 | Shroud: list and detail views, clipboard with expiry, secure fields (present), PNG export (present), a native window (#725) | Partly present |
| P9 | Local storage: an atomic, durable file write for the vault file | To confirm (Q6) |
| P10 | Sync transport (HTTP client and server) and Bosun storage | Missing (AUTH-FORMS-RFC P4 and P7) |

## 7. Staged plan

| Stage | Work | Lane | Gate |
|---|---|---|---|
| V0 | This RFC approved | David; Worker 6 | Approval |
| V1 | P1, P2, P3, P4, P5: SHA-512, PBKDF2-SHA-512, AES-256-GCM, HKDF, ECDH and ECDSA, ML-KEM-1024, ML-DSA-87, random `Secret` | Worker 3 (crypto and runtime); native-path lead for builtins | NIST CAVP/ACVP vectors (AES-GCM, SHA-2, HMAC, ECDSA, ECDH, ML-KEM, ML-DSA); hybrid tests that fail when either half is altered; differential tests across runtimes; constant-time review; independent review of each primitive |
| V2 | Vault format, scheme table, key hierarchy, items, local file store, N-V4 checker-enforced secret egress (with AUTH-FORMS-RFC A13), **compulsory hardware factor** (P6: FIDO2 `hmac-secret` through Shackle, and/or TPM) | Worker 3; Shackle (Worker 4) for the hardware factor; platform interfaces with the native-path lead | Format tests: tamper, swap, rollback within history, missing or short salt or nonce, table floors, refusal of excluded algorithms, `needs_reseal`; no unlock without the hardware factor; negative compile tests: a decrypted item cannot reach any sink other than its exact-origin autofill, the clipboard with expiry, or export |
| V3 | N-V1 daily unlock by hardware key with UV (master password only on a new device, after recovery, or every 14 days); Shroud vault app: create, unlock, lock, items, generator, copy with expiry, recovery kit PNG, export and import | Worker 4 (Shroud) | Accessibility and secure-field tests; recovery-kit round trip; daily unlock in one touch with UV (CI action count); the master password is requested exactly when the N-V1 rules say |
| V4 | Anchor one-click: a working **local** vault app | Codex (Anchor) | A fresh project builds, runs and passes its generated tests |
| V5 | Origin-exact autofill for Shroud apps; breach checking (range query) | Worker 3 and Worker 4 | Phishing corpus (A4); network-capture test (A3) |
| V6 | Sharing (hybrid ECDH P-384 plus ML-KEM-1024); N-V2 time-delayed recovery with notices to every device and a cancel window, and threshold recovery (AUTH-FORMS-RFC A11); sync with a signed manifest, on P10; sync sign-in through Gangway with mandatory MFA | Worker 3; the coordinating session (Topsail and Bosun owner) | Server-compromise and rollback tests (A1); sharing tests (A6); recovery cannot finish inside the delay and any device can cancel it; k−1 shares reveal nothing |
| V7 | Passkeys (ES256); social recovery; approved PSI breach checking | Worker 3 | WebAuthn vectors (A8); PSI closes A3 |
| V8 | P7 zeroisation; post-quantum-only scheme entries, ready for the conventional algorithms' deprecation | Native-path lead and Worker 3 | Memory-disclosure tests |
| V9 | N-V3: key transparency for sharing keys (append-only log with SHA-384 Merkle trees and hybrid-signed heads; clients audit) | Coordinating session (server side); Worker 3 (client) | A substituted recipient key is detected by an auditing client; a log fork is detected; inclusion and consistency proof tests |
| — | Usability rounds against §1a targets, compared with Apple Passwords | Worker 4, with Worker 6 for reporting | Every §1a target met before a release claims it |
| — | Documentation and the comparison table kept current | Worker 6 | Docs train |

**What Anchor's one click produces (V4).** A Shroud desktop app that:
- creates a vault, which **requires a hardware factor** (a FIDO2 security key, or a TPM where
  present) and prints a recovery kit. Without a hardware factor, the app explains what is needed
  and creates nothing;
- unlocks and locks;
- adds, generates, edits and copies items;
- exports and imports.

It stores the vault locally, with no network. The settings Anchor shows are the scheme entry in use,
the auto-lock time and the clipboard timeout. Sync, sharing and passkeys arrive in later template
versions as V6 and V7 land.

## 8. Verification summary

Each row of section 3 has a named test gate. The project may say "more secure than Apple Passwords
on A1, A2 and A4" only when:
1. those gates pass on `main`;
2. the primitives under them have passed independent review;
3. an external security review of the vault has been done.

Row A3 must be reported as "Apple stronger" until an approved breach-check service exists (V7).
Row A7 is reported the same way until V2's hardware gate passes. Every statement must also say that
the unlock KDF is not memory-hard.

## 9. Open questions for David

- **Q1.** The name: Lazarette (a ship's locked stores compartment) or another?
- **Q3.** Is the PBKDF2-HMAC-SHA-512 floor of 1,000,000 iterations acceptable on the slowest
  supported device, or should it be higher?
- **Q4.** Browser autofill: a browser extension needs JavaScript, which conflicts with the
  Capstan-only rule. Options: a minimal extension that talks to a Capstan host over native
  messaging, or Shroud-only autofill.
- **Q5.** Should a duress or decoy vault be offered, given its usability and legal trade-offs?
- **Q6.** Is an atomic, durable file write available to programs today, or is it a prerequisite?
- **O1 (open item, tracked).** Post-quantum support in FIDO2, WebAuthn and the Secure Enclave or
  TPM. Adopt it as hybrid scheme entries when the platforms offer it.

### Decisions (David, 2 December 2026)

- **D1 (was Q7).** A hardware unlock factor is **compulsory**: FIDO2 `hmac-secret` or a key sealed
  in the TPM or Secure Enclave. It is not optional and not deferred.
- **D2.** Only algorithms approved by NIST and/or ASD (§4.12). This removed Argon2id (replaced by
  PBKDF2 with a stated weakness), XChaCha20-Poly1305 (replaced by AES-256-GCM, which also resolves
  the former Q2), X25519 and Ed25519 (replaced by ECDH and ECDSA on P-384), and SHA-1 breach
  checking.
- **D3.** Hybrid by default: every asymmetric operation runs a conventional algorithm and a
  post-quantum one together until the conventional one is deprecated and PQC is standard (§4.12).
- **D5.** The design principle and usability targets of §1a, and the mechanisms N-V1 to N-V4 of
  §1b, are approved, still bound by D2–D4.
- **D6.** Every security mistake an application programmer could make is made impossible (§1c; AUTH-FORMS-RFC §3b and D14).
- **D4.** No SHA-1 anywhere. Breach checking is SHA-256 based only, and the remote check ships
  when such a service exists or is built (§4.6).
