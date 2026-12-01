# RFC: a default password vault library, with a measurable bar against Apple Passwords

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
- **Items.** Each item is sealed with an AEAD, and its metadata is authenticated.
- **Formats.** Formats and costs are versioned through a scheme table, as #754 does for password
  hashes.
- **Other features.** Origin-exact autofill, passkeys as items, breach checking that never sends a
  password or its full hash, and sharing to recipients' public keys.
- **Recovery.** No vendor backdoor.

"More secure than Apple Passwords" is **not used as a slogan**. Section 3 lists Apple's published
properties one by one. For each, it says what the vault does and how that is checked, and it shows
where Apple is stronger today. The comparison may be stated publicly only for the claims whose
gates have passed (section 9), and only after an independent review.

## 2. Scope

**In scope:**
- the vault format;
- the key hierarchy;
- unlocking, items, autofill rules, passkeys, breach checking, sharing, recovery and export;
- a sync protocol that does not trust the server;
- the Shroud vault app that Anchor produces in one click.

**Out of scope for the first version:**
- browser extensions (Q4);
- enterprise administration;
- hardware-key unlocking (planned later, stage V8).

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
| A7 | Keychain items are protected on the device by Data Protection, with hardware-backed key protection (Secure Enclave), described in the guide's encryption and keychain sections | On Linux there is no Secure Enclave. The device secret key sits in a file readable only by its owner, wrapped by the unlock key. A TPM or hardware-token binding is stage V8 | **Apple is stronger on hardware binding** until V8. No parity claim before then |
| A8 | Passkeys sync as keychain items (Apple Platform Security; [About the security of passkeys](https://support.apple.com/en-gb/102195)) | Passkeys are first-class items: P-256 private key, RP ID, user handle and signature counter, sealed like any item. Assertions are made only for an exact RP ID match (§4.4) | WebAuthn conformance vectors; RP ID mismatch tests |

**What "more secure" can mean, concretely.** The claim is the set of rows where the vault's
behaviour is strictly stronger and its gate has passed:

- **A1:** encryption end to end is unconditional;
- **A2:** no vendor-held escrow;
- **A4:** an exact-origin rule that is published and tested;
- **all items:** a documented open export format (§4.10).

The table also shows the rows where Apple is stronger today (**A3** until PSI, **A7** until V8). A
public statement must list both.

## 4. Design

### 4.1 Key hierarchy

- **Master password:** entered by the user, held as `Secret`.
- **Unlock key:**
  - stretched key = `Argon2id(master password, salt)`, with salt and costs from the scheme table;
  - unlock key = `HKDF-SHA256(stretched key || device secret key, "lazarette unlock v1")`.
- **Device secret key:** 128 random bits, created when the vault is created. It is stored on each
  enrolled device and printed in the recovery kit, never on the server. A stolen server copy of the
  vault therefore cannot be attacked by guessing the password alone.
- **Vault keyring:**
  - a random vault key, sealed by the unlock key;
  - a random key for each item, sealed by the vault key;
  - X25519 and Ed25519 key pairs for sharing and signing, sealed by the vault key.
- **Sync authentication:** a separate key derived from the unlock key with HKDF, so the server never
  sees anything that can decrypt the vault.

### 4.2 Scheme table: upgrades without lockout

This follows #754's model.

- **A table of accepted schemes, newest first.** Each entry fixes the KDF and its costs, the AEAD
  and the nonce size, for example `vault1$argon2id$m=65536,t=3,p=4$xchacha20poly1305`.
- **New vaults and every re-seal use the newest entry.** A record names its scheme, and a record is
  accepted only if its scheme is *exactly* a table entry.
- **Costs come from the table, never from the record**, so a forged header cannot lower or inflate
  them.
- **Upgrading:** on unlock, `needs_reseal` re-derives the unlock key under the newest entry. Old
  entries are retired one release later, as in #754.
- **Floor for the Argon2id costs:** RFC 9106's second recommended option (64 MiB, 3 passes,
  4 lanes). The test refuses a table entry below that floor.
- **Mandatory randomness:** salts (16 bytes) and nonces (24 bytes for XChaCha20-Poly1305) come from
  the CSPRNG and are never supplied by the caller. A record with a missing or short salt or nonce
  never parses. A fast hash (SHA-x, an unsalted KDF) can never appear in the table.

### 4.3 Items

- **Sealing:** each item is sealed with an AEAD under its own key.
- **Associated data:** vault id, item id, item version, scheme id and item type, so an item cannot
  be moved, rolled back within its history, or re-labelled without detection.
- **Encrypted inside the item:** origins, usernames, titles and notes. The server learns only
  opaque ids and sizes, padded to size buckets.
- **Types:** login (password, origins, username), passkey, secure note, TOTP seed, and card (later).

### 4.4 Passkeys

- **Stored as items:** passkeys are stored and synced like other items.
- **Signing:** assertions are signed in the client and only for an exact RP ID match. User
  verification is required by default, and the signature counter is kept.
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
- **Then a range query:** send only a hash prefix of at most 15 bits, padded to a constant batch on
  a fixed schedule, and compare locally.
- **Never sent:** passwords, full hashes, and the number of items.
- **Later:** a stage replaces the range query with PSI (Apple's approach) to close row A3.

### 4.7 Sync with an untrusted server

- **Storage:** the server stores sealed items and a **manifest** signed by the vault's Ed25519 key.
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

- **Sealing:** the item key is sealed to each recipient's X25519 public key, and the sender signs
  with Ed25519.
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

- **Local unlock combines a master password and the device secret key.** That is two secrets, but
  **not two independent factors against someone who holds the device.** The key file sits on the
  same device as the vault, so a thief with the device needs only the password; this unlock is
  effectively single-factor.
- **What the device key does give:** a copy of the vault taken from the sync server, a backup or
  an export is useless without it. Against that attacker it is a real second factor (something
  you have, alongside something you know).
- **Anything that leaves the device requires full MFA.** Signing in to the sync server, enrolling
  a new device and accepting a share all require Gangway sign-in with both factors (TOTP or a
  passkey). A new device also needs the device secret key, either from the recovery kit or from an
  existing device, so it holds three proofs.
- **Local unlock as genuine MFA** needs a second factor that is not stored with the vault: a
  hardware security key (FIDO2 `hmac-secret`) or a TPM-sealed key, mixed into the unlock key. That
  is stage V8. Until then the vault is described as "password plus device key", **not** as MFA for
  local unlock. Whether V8 makes the hardware factor compulsory is Q7.
- **Recovery never bypasses MFA:** the recovery kit holds the device key and a recovery code, and
  restoring sync access also needs a Gangway factor or one of its recovery codes (AUTH-FORMS-RFC
  §4.6).

## 5. Threat model

| Adversary | Defence | Residual risk |
|---|---|---|
| Stolen device, locked | Argon2id plus device key; nothing decrypted at rest; costs from the table | The device key travels with the device, so local unlock is effectively single-factor (§4.11): offline guessing at Argon2id cost until V8's hardware factor |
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
| P2 | Argon2id | Missing from `lib/crypto.cap` and the runtimes |
| P3 | AEAD: XChaCha20-Poly1305 (proposed), or AES-256-GCM | Missing |
| P4 | HKDF-SHA256 | Easy to build on `hmac_sha256` in `lib/crypto.cap` |
| P5 | X25519 and Ed25519 | Missing |
| P6 | P-256 ECDSA signing, and CBOR/COSE | Missing (shared with AUTH-FORMS-RFC M2) |
| P7 | Runtime zeroisation of `Secret` buffers, and secrets kept out of collector copies | Missing |
| P8 | Shroud: list and detail views, clipboard with expiry, secure fields (present), PNG export (present), a native window (#725) | Partly present |
| P9 | Local storage: an atomic, durable file write for the vault file | To confirm (Q6) |
| P10 | Sync transport (HTTP client and server) and Bosun storage | Missing (AUTH-FORMS-RFC P4 and P7) |

## 7. Staged plan

| Stage | Work | Lane | Gate |
|---|---|---|---|
| V0 | This RFC approved | David; Worker 6 | Approval |
| V1 | P1, P2, P3, P4: Argon2id, AEAD, HKDF, random `Secret` | Worker 3 (crypto and runtime); native-path lead for builtins | RFC 9106, RFC 8439 / XChaCha draft and RFC 5869 vectors; differential tests across runtimes; independent review of each primitive |
| V2 | Vault format, scheme table, key hierarchy, items, local file store | Worker 3 | Format tests: tamper, swap, rollback within history, missing or short salt or nonce, table floor, `needs_reseal` upgrade without lockout |
| V3 | Shroud vault app: create, unlock, lock, items, generator, copy with expiry, recovery kit PNG, export and import | Worker 4 (Shroud) | Accessibility and secure-field tests; recovery-kit round trip |
| V4 | Anchor one-click: a working **local** vault app | Codex (Anchor) | A fresh project builds, runs and passes its generated tests |
| V5 | Origin-exact autofill for Shroud apps; breach checking (range query) | Worker 3 and Worker 4 | Phishing corpus (A4); network-capture test (A3) |
| V6 | P5; sharing; sync with a signed manifest, on P10; sync sign-in through Gangway with mandatory MFA | Worker 3; HTTP and Bosun owners (unassigned) | Server-compromise and rollback tests (A1); sharing tests (A6) |
| V7 | P6; passkeys; social recovery; PSI breach checking | Worker 3 | WebAuthn vectors (A8); PSI closes A3 |
| V8 | P7 zeroisation; hardware binding (TPM or FIDO2 `hmac-secret` security key) as a genuine second factor for local unlock | Native-path lead and Worker 3; platform owner | Memory-disclosure tests; closes A7 |
| — | Documentation and the comparison table kept current | Worker 6 | Docs train |

**What Anchor's one click produces (V4).** A Shroud desktop app that:
- creates a vault, printing a recovery kit;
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

Rows A3 and A7 must be reported as "Apple stronger" until V7 and V8.

## 9. Open questions for David

- **Q1.** The name: Lazarette (a ship's locked stores compartment) or another?
- **Q2.** AEAD: XChaCha20-Poly1305 (large random nonces, simple constant-time code in Capstan) or
  AES-256-GCM (hardware acceleration, but needs constant-time AES without table lookups)?
  XChaCha20-Poly1305 is proposed.
- **Q3.** Is the default Argon2id cost (64 MiB, 3 passes, 4 lanes) acceptable on the slowest
  supported device, or should it be raised?
- **Q4.** Browser autofill: a browser extension needs JavaScript, which conflicts with the
  Capstan-only rule. Options: a minimal extension that talks to a Capstan host over native
  messaging, or Shroud-only autofill.
- **Q5.** Should a duress or decoy vault be offered, given its usability and legal trade-offs?
- **Q7.** Once V8 exists, should a hardware factor be compulsory for local unlock, which would make local unlock true MFA but means a lost key requires the recovery kit?
- **Q6.** Is an atomic, durable file write available to programs today, or is it a prerequisite?
