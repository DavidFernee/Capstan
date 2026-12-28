# RFC: Shackle, native FIDO2 and U2F for Capstan

**Status:** design (stage SH0), with David's decisions D1–D5 (§12). This document only; it ships no code.
**Owner:** Claude (Worker 4), at David's request of 2 December 2026.
**Library:** `lib/shackle/`. A shackle is the U-shaped fitting that locks with a pin, as a
security key locks with its PIN.
**Governing rules:** AUTH-FORMS-RFC (#756), especially D4 (MFA for every account), D8 (passkey-only
sign-in only with user verification), D10 (NIST and/or ASD algorithms only), D14 ("any area that a
programmer could make a security mistake should be impossible") and its misuse inventory (§3b);
VAULT-RFC D1 (a compulsory hardware unlock factor).

> **Amended 28 December 2026 (David): no passwords.** Capstan has none, so nothing can make the
> `PasswordVerified` record this RFC uses in §4.2, §5.3 and its threat table. A second factor
> (`begin_second_factor`) follows a passkey sign-in, and the record that names the account must come
> from that. The type's new name and definition are for Shackle's owner; until then, read
> `PasswordVerified` as "the account whose first factor, a passkey, was just checked".

## 1. Summary

Shackle gives Capstan programs both sides of FIDO, written in Capstan with no C library:

- **Relying party (RP):** it verifies WebAuthn registration and authentication ceremonies. Gangway
  uses this for passkeys and security keys, as AUTH-FORMS-RFC A9 describes.
- **Client (platform):** it talks to authenticators directly, with CTAP2.1 and CTAP1/U2F over USB
  HID first and NFC and BLE later. It implements PIN/UV auth protocol 2 and the `hmac-secret`
  extension that the vault uses for its hardware unlock (VAULT-RFC P6).

The library is **impossible to bungle** (D14):

- Applications see only whole operations: begin and finish registration, begin and finish
  authentication, enumerate authenticators, derive a vault secret, and reset with confirmation.
- There is no API for CBOR, COSE, raw authenticator data, signatures, challenges, algorithms or
  verification flags.
- Every check that WebAuthn and CTAP require is made by the library, always, in a fixed order.
- Every misuse in §6 is closed by the compiler (with a reject test) or by the library (with a
  no-bypass test).

## 2. Scope

**In scope, in order (§11):**
1. A bounded CBOR codec over `Tainted`, with CTAP2 canonical encoding for what Shackle sends.
2. COSE keys ES256 (P-256) and ES384 (P-384), parsing of authenticator data, and the attestation
   statement formats `none`, `packed` and `fido-u2f`.
3. RP verification of registration and assertion (WebAuthn Level 3, §7.1 and §7.2).
4. A software authenticator (CTAP2.1 and CTAP1) for CI, and CTAPHID framing.
5. The native client:
   - over USB HID: `authenticatorMakeCredential`, `authenticatorGetAssertion` and `GetInfo`;
   - `ClientPIN` with PIN/UV auth protocol 2, the `hmac-secret` extension and `authenticatorReset`;
   - CTAP1/U2F `REGISTER` and `AUTHENTICATE` for keys that have no CTAP2.
6. Integration with Gangway, the vault and Anchor's GUI template.

**Later:** NFC (ISO 7816 APDUs over PC/SC) and BLE (FIDO GATT); the `credProtect`,
`largeBlob` and `credBlob` extensions; credential management (`authenticatorCredentialManagement`)
behind the same high-level style; enterprise attestation.

**Not planned:** RSA (`RS256`), EdDSA (`Ed25519` is outside the ASD list, D10), any SHA-1, the hybrid
(caBLE) transport, and accepting attestation formats other than those listed (§5.4).

## 3. What exists and what Shackle needs

| Need | State | Owner |
|---|---|---|
| Untrusted bytes (`Tainted`) with bounded access | Exists | — |
| Linear single-use values (K1.1, #731) | In review | Kernel lane |
| SHA-256, HMAC-SHA-256 | Through Seachest's API (`seachest_sha256`), with the relying party's module handle (#791) | Worker 3 (#759) |
| ECDSA P-256 and P-384 verification; ECDSA P-256 signing (software authenticator only); ECDH P-256; HKDF-SHA-256; AES-256-CBC (PIN protocol 2 only); CSPRNG bytes | Missing; Seachest L1 and later | Worker 3 |
| A bounded JSON reader for `clientDataJSON` | Missing as a library (a CCAM design exists). Shackle needs only one strict object form, so it ships its own decoder of that form (§5.1). A general decoder can replace it later | This lane, now |
| X.509 DER parsing (for `x5c` attestation chains) | Missing. Needed only for the `trusted` attestation policy (§5.4) | This lane, stage SH7 |
| Typed web origins | Topsail, planned (TOPSAIL-0 to 2) | Coordinating session (D11) |
| USB HID access | Missing; builtins proposed in §8.3 | Native-path lead and the runtime lane |
| PIN entry and touch prompts in the GUI | Shroud has secure text fields; the prompts are new widgets in Shroud | This lane |

## 4. The public API

These are sketches. Names are final only after review, and the public surface is then pinned
(AUTH-FORMS-RFC A16), so adding to it fails CI until reviewed.

### 4.1 Types an application can hold

All of these are `opaque`, so an application cannot build, change or look inside one.

- **`RelyingParty`:** the RP ID and the allowed origins.
  - Made only from a Topsail `Origin` (`relying_party(origin)`). The RP ID is that origin's
    registrable domain, or the origin's host when the application has no web side.
  - Until Topsail exists, `relying_party_local(app_id)` makes one for in-process GUI apps from a
    string literal, and only in `main`. This follows the same issuer rule as `host_display`, so
    an RP ID can never be built from runtime text. A reject test covers a computed string.
- **`RegistrationRequest` and `AuthenticationRequest`:** the options to send to a browser as
  JSON, or to give to the native client. They carry the challenge. An application can serialise
  them only to the response body (as `Html` or JSON, through Topsail).
- **`PendingRegistration`, `PendingPasskeySignIn` and `PendingSecondFactor`:** **linear** (K1.1).
  - They are created only by their `begin_*` function and released only by the matching
    `finish_*` or `abandon_*`.
  - That makes the challenge single-use at compile time within one process.
  - The kind of authentication is fixed at `begin_*`, so it is a type, not a value: there is no
    kind parameter to get wrong, and `finish_*` for one kind cannot take the other's pending
    value.
- **`Credential`:** what to store for an account: credential ID, COSE public key, sign count,
  backup flags, transports and the user handle. It is made only by `finish_registration` and is
  stored only through Bosun's `Credential` column type. It has no constructor from bytes.
- **Factor proofs:** `PasskeySignIn` and `SecondFactorPassed`. These are Gangway's proofs (§4.7),
  linear, and minted only by `finish_passkey_sign_in` and `finish_second_factor` respectively.
  Each is returned on its own, as a linear optional (`T?`), never inside an enum or a struct:
  K1.1 (#731) lets linear values live only in locals, parameters, results and optionals.

### 4.2 Relying-party operations

```
PendingRegistration begin_registration(RelyingParty rp, AccountHandle user, Session s, CredentialList existing)
RegistrationRequest registration_request(PendingRegistration p)        // a method: borrows p
Credential? finish_registration(PendingRegistration p, Tainted response, Origin from, CredentialStore store)

PendingPasskeySignIn begin_passkey_sign_in(RelyingParty rp, Session s)
PasskeySignIn? finish_passkey_sign_in(PendingPasskeySignIn p, Tainted response, Origin from, CredentialStore store)

PendingSecondFactor begin_second_factor(RelyingParty rp, Session s, PasswordVerified account)
SecondFactorPassed? finish_second_factor(PendingSecondFactor p, Tainted response, Origin from, CredentialStore store)

AuthenticationRequest authentication_request(PendingPasskeySignIn p)   // methods: borrow p
AuthenticationRequest second_factor_request(PendingSecondFactor p)

void abandon_registration(PendingRegistration p)
void abandon_passkey_sign_in(PendingPasskeySignIn p)
void abandon_second_factor(PendingSecondFactor p)
```

- **Two kinds of authentication, two types.**
  - **Passkey sign-in:** user verification is required, and no password comes first. Only
    `finish_passkey_sign_in` can mint `PasskeySignIn`, and only when UV is set.
  - **Second factor:** user presence is enough, so U2F keys qualify. It can begin only for an
    account whose password was just checked: `PasswordVerified` is a non-linear opaque record
    that only Gangway makes, naming the account and the session. `finish_second_factor` mints
    only `SecondFactorPassed`. That proof is useless alone, because Gangway's `issue_session`
    needs it together with `FirstFactorPassed`.
  - There is no kind parameter and no flags parameter.
- **Results.** Each `finish_*` returns a linear optional: the proof on success, `none` on any
  rejection.
  - The reason never reaches the application. The library writes it to Gangway's audit log
    itself (AUTH-FORMS-RFC §4.8), and Gangway shows the user one uniform message.
  - **Why no result enum:** under K1.1 an enum cannot hold a linear value. An earlier draft
    returned `AuthenticationResult { SignedIn(PasskeySignIn), SecondFactor(SecondFactorPassed),
    Rejected(...) }`, which would not compile.
  - The native-path lead has proposed a K1.1 follow-up to the kernel lane: an enum with a linear
    payload is itself linear, and `match` releases it. If that lands, a single result enum
    could return, but this API does not depend on it.
- **Web flows: the ceremony store.** Web ceremonies cross requests, and linear values cannot live
  in collections.
  - Gangway's server-side ceremony store therefore holds a **plain, non-linear record**: the
    challenge, the RP, the session, the ceremony type and the expiry.
  - `begin_*` writes the record.
  - `take_pending_*(session)` **deletes the record and re-mints the linear pending value** from
    it, in one atomic delete-and-return in Bosun. Only Shackle can mint a pending value; there
    is no constructor.
  - A second `finish_*` for the same challenge therefore finds nothing.
  - Entries expire after 5 minutes (a library constant, which can only be lowered, by C13).
- **What linear types guarantee here.** They make the challenge single-use only within one
  process. Across processes or servers, single use rests on the store's atomic delete-and-return.
  A test runs two concurrent `finish_*` calls racing for one challenge, and exactly one may
  succeed.

### 4.3 What the library decides (no parameters)

| Decision | Value |
|---|---|
| Challenge | 32 bytes from the CSPRNG, one per ceremony, bound to the session and the RP, single-use |
| Algorithms offered (`pubKeyCredParams`) | ES256, then ES384. Nothing else is accepted at registration |
| User verification | `required` for passkey sign-in and for every registration of a passkey; `preferred` for the second factor, where an assertion with or without UV mints only `SecondFactorPassed` |
| Resident keys | `required` for passkeys, `discouraged` for second-factor keys |
| Attestation | `none` requested by default; verified per §5.4 if present |
| Timeout | 120 s for registration, 60 s for authentication (constants that can only be lowered) |
| Sign-count regression | When either count is non-zero and the received one is not greater: rejected, and the credential is flagged for review (§5.3, step 12). Both zero means no counter and is accepted |
| Excluded credentials | The account's existing credentials are always sent as `excludeCredentials` |

### 4.4 Client operations (native)

```
AuthenticatorList enumerate(UsbFido usb)                                   // UsbFido: an authority issued only in main (§8.3)
Credential? register_with(Authenticator a, PendingRegistration p, UserPrompt ui, CredentialStore store)
PasskeySignIn? sign_in_with(Authenticator a, PendingPasskeySignIn p, UserPrompt ui, CredentialStore store)
SecondFactorPassed? second_factor_with(Authenticator a, PendingSecondFactor p, UserPrompt ui, CredentialStore store)
VaultUnlock? derive_vault_secret(Authenticator a, VaultCredential c, VaultSalt salt, UserPrompt ui)
ResetOutcome reset(Authenticator a, ResetConfirmation confirm, UserPrompt ui)
```

- **In-process use** is the Anchor GUI template and the vault. The native client and the RP
  verifier run in the same process, and the client's output goes straight into the matching
  `finish_*`. The application cannot skip verification,
  because the client returns no credential or proof by itself.
- **`UserPrompt`** is Shroud's prompt surface. It asks for the PIN in a secure field, shows
  "touch your key", reports wrong-PIN retries and lock-out, and offers Cancel (which sends
  `CTAPHID_CANCEL`). The PIN is a `Secret`, never stored or cached, and it is gone when the
  operation ends.
- **`derive_vault_secret`** returns a `Secret` (the `hmac-secret` output) wrapped in the vault's
  `VaultUnlock` type. It always requires UV. Its salt is a `VaultSalt`, made only by the vault
  library.
- **`reset` needs a `ResetConfirmation`:**
  - It is linear, and is made only by a Shroud confirmation dialog in which the user types the
    authenticator's displayed name.
  - CTAP allows reset only within 10 s of power-up and with a touch. The library enforces both:
    it asks the user to re-insert the key and touch it.
  - Reset deletes every credential on the key, so no other path to `authenticatorReset` exists.

## 5. Relying-party verification

### 5.1 Parsing (all input `Tainted`, strict, bounded)

- **The response** is the JSON a browser sends (`PublicKeyCredential` JSON, WebAuthn L3
  `toJSON`). Shackle decodes it with a strict decoder for exactly that shape:
  - required members only;
  - unknown members ignored, up to a count;
  - base64url without padding;
  - a 64 KiB maximum.
- **`clientDataJSON`** is parsed as UTF-8 JSON with members `type`, `challenge`, `origin`,
  `crossOrigin` and `topOrigin`:
  - duplicate members are rejected;
  - the byte string, not a re-serialisation, is hashed for the signature.
- **CBOR** (`attestationObject`, extension outputs) follows RFC 8949 under CTAP2's limits:
  - definite lengths only;
  - nesting at most 4;
  - map keys of int or text only, and no duplicate keys;
  - no tags except where a format needs them (none here);
  - no floats;
  - lengths checked against the remaining input before any allocation;
  - total input at most 64 KiB.
  
  Decoding returns a typed tree whose byte strings and text strings are `Tainted` spans.
- **COSE_Key:**
  - `kty` 2 (EC2);
  - `alg` −7 (ES256) with `crv` 1 (P-256), or −35 (ES384) with `crv` 2 (P-384);
  - `x` and `y` of exactly the curve's length, and the point on the curve (checked by Seachest).
  
  Anything else is rejected.
- **Authenticator data:**
  - 32-byte `rpIdHash`, a flags byte, a 32-bit sign count;
  - then, if AT is set, the AAGUID, credential ID length (at most 1023), credential ID and
    COSE key;
  - then, if ED is set, an extensions CBOR map;
  - no trailing bytes.

### 5.2 Registration (WebAuthn L3 §7.1)

The lists in §5.2 and §5.3 are checklists: every step must pass. The implementation
(`lib/shackle/verify.cap`, SH3) runs the signature checks after every other step, with one
exception: an assertion's sign count (§5.3 step 12) is compared only after its signature has
verified, because an unsigned count is no evidence of cloning and must not raise the flag. The
expensive work then happens only for otherwise valid responses, and every other step can be
tested on its own while Seachest's ECDSA (stage L4) is pending; the sign-count rule is tested
directly until then. Until then the signature step always
rejects. Global uniqueness of a new credential ID (step 13) is checked by the credential store,
in SH4.

Each step has a negative test (`tests/shackle/reject_*`) that fails exactly that step.

1. The response parses (§5.1).
2. `clientData.type` is `webauthn.create`.
3. `clientData.challenge` equals the pending challenge, compared in constant time.
4. `clientData.origin` is one of the RP's origins, by exact match. `crossOrigin` is absent or
   false (no iframes in the first release).
5. The SHA-256 of `clientDataJSON` is computed.
6. `attestationObject` parses; `fmt` is a supported format.
7. `rpIdHash` equals SHA-256 of the RP ID.
8. UP is set.
9. UV is set where §4.3 requires it.
10. BE and BS are consistent (BS is never set without BE).
11. The credential's algorithm is one the RP offered.
12. Attestation is verified per §5.4.
13. The credential ID is at most 1023 bytes and is not registered to any account (global
    uniqueness, checked through the credential store).
14. The `Credential` is returned with its sign count, BE/BS, transports and AAGUID.

### 5.3 Authentication (WebAuthn L3 §7.2)

1. The response parses.
2. The credential ID is in `allowCredentials`. For a discoverable passkey, the user handle
   resolves to the account and the credential belongs to it.
3. `type` is `webauthn.get`.
4. Challenge (constant time).
5. Origin and `crossOrigin` (as in registration).
6. `rpIdHash`.
7. UP.
8. UV, which is required for `PasskeySignIn`.
9. BE/BS consistency, and BE must not change from its stored value.
10. The signature over `authenticatorData ‖ SHA-256(clientDataJSON)` verifies with the stored key
    (ECDSA, DER signature at most 72 or 104 bytes, low-S not required, as WebAuthn allows).
11. Extensions: only those requested may appear.
12. Sign count (WebAuthn L3 §7.2 step 21): if **either** the stored or the received count is
    non-zero and the received count is not greater than the stored one, the assertion is
    **rejected**. The credential is marked as possibly cloned and an audit event is written. Only
    when both are zero (an authenticator with no counter) is the count not compared. A key that
    had a counter and now reports zero is therefore rejected.
13. The new sign count and BS are stored.
14. The proof is minted:
    - by `finish_passkey_sign_in`, `PasskeySignIn`, and only if UV was set;
    - by `finish_second_factor`, `SecondFactorPassed`, for the account named by
      `PasswordVerified`. Gangway's `issue_session` still needs `FirstFactorPassed` as well.

### 5.4 Attestation policy

The policy is a library-defined enum on the `RelyingParty`. It is set once, in `main`.

- **`NoAttestation` (default):**
  - requests `none`;
  - a `packed` or `fido-u2f` statement that arrives anyway is verified (the signature must
    still check) but gives no trust claim.
- **`Trusted(roots)`** (stage SH7):
  - `packed` with `x5c` must chain to a configured root, with the AAGUID extension matching;
  - `fido-u2f` must chain to a configured root;
  - self-attestation and `none` are rejected.
  
  The roots are a typed `TrustAnchors` value, loaded from a file capability. FIDO MDS3 import
  comes later.
- **Formats:**
  - **`none`:** the statement is an empty map.
  - **`packed`:** a signature over `authData ‖ clientDataHash`, either by the credential key
    (self-attestation, with `alg` matching the credential) or by the `x5c` leaf. The certificate
    requirements of WebAuthn §8.2.1 are checked in `Trusted` mode.
  - **`fido-u2f`:** the credential key must be P-256. The verification data is
    `0x00 ‖ rpIdHash ‖ clientDataHash ‖ credentialId ‖ 0x04 ‖ x ‖ y`.
  - `apple`, `tpm` and `android-key` (D2): signatures are verified in full, and the device
    provenance is recorded as untrusted on the credential. They come after SH7 and are rejected,
    with a clear reason, until their parsers exist. `android-safetynet` (deprecated by Google) is
    rejected.

## 6. Misuse inventory (Shackle's rows for AUTH-FORMS-RFC §3b)

| Area | How it is made impossible | CWE | Proof |
|---|---|---|---|
| Challenge reuse or a predictable challenge | (a) Challenges exist only inside linear `Pending*` values made by `begin_*` from the CSPRNG; `finish_*` releases them; there is no challenge type or constructor (C3, C4). (b) Across requests, the ceremony store's atomic delete-and-return (§4.2) | 330, 294 | Reject: two `finish_*` with one pending value; building a pending value. Replay test: a second response to the same challenge is rejected. Race test: two concurrent `finish_*` for one challenge, exactly one succeeds |
| RP ID or origin from untrusted text | (a) `RelyingParty` is made only from Topsail's `Origin` or a literal in `main`; `finish_*` takes the request's `Origin`, typed by Topsail | 346, 1385 | Reject: a `RelyingParty` from a `string` or `Tainted`. Tests: wrong origin, wrong RP ID hash, cross-origin, a sub-domain |
| Skipping user verification for passkey sign-in | (a) The kind is a type (`PendingPasskeySignIn`); (b) only `finish_passkey_sign_in` mints `PasskeySignIn`, and only with UV set | 287, 308 | Reject: passing a `PendingSecondFactor` to `finish_passkey_sign_in`. Test: an assertion without UV gives `none` |
| U2F or a no-UV key as a single factor | (a) `begin_second_factor` needs Gangway's `PasswordVerified`; `finish_second_factor` mints only `SecondFactorPassed`, and `issue_session` needs `FirstFactorPassed` too | 308 | Reject: `begin_second_factor` without `PasswordVerified`; `issue_session` with only `SecondFactorPassed`. Test: no path from a U2F assertion to a session alone |
| Verification step skipped or reordered | (b) No partial API: one call does all steps | 347 | A test per step (§5.2, §5.3); API-surface pin |
| Accepting a weak or unexpected algorithm | (b) Only ES256 and ES384, from the scheme table; no algorithm parameter | 327 | Tests: RS256, EdDSA, `alg` and `crv` mismatch, a point not on the curve |
| Cloned authenticator (sign count) | (b) Regression always rejects and flags; no setting | 287 | Test: equal and lower counts rejected; zero counter accepted |
| Credential bound to the wrong account | (b) The user handle and credential ID are checked against the store; IDs are globally unique | 287, 639 | Tests: another account's credential; a duplicate ID at registration |
| Parsing attacker bytes | (a) All input is `Tainted`; (b) strict, bounded decoders with no generic deserialisation (C9) | 20, 400, 502, 674 | Fuzzing: CBOR, COSE, authenticator data, JSON; size and depth limits |
| PIN handling | (a) The PIN is a `Secret` from Shroud's secure field; it cannot be logged or stored (C2). (b) It is never cached; only the protocol-2 encrypted hash is sent | 256, 312, 532 | Reject: printing or storing the PIN. Test: no PIN bytes in the transcript |
| PIN protocol crypto | (b) The library runs protocol 2 alone (ECDH P-256, HKDF-SHA-256, AES-256-CBC, HMAC-SHA-256), with no options; protocol 1 is refused | 327 | Tests against the CTAP 2.1 examples; a key that offers only protocol 1 is refused for PIN operations |
| Token permissions | (b) `pinUvAuthToken`s are requested with only the needed permission (`mc` or `ga`) and the RP ID, used once, then dropped | 250, 269 | Test: each token's permissions and RP ID in the transcript |
| `hmac-secret` output leaking | (a) It is a `Secret` inside `VaultUnlock`, usable only by the vault (C2, C4) | 200, 532 | Reject: printing or comparing it with `==` |
| Accidental reset | (a) `reset` needs a linear `ResetConfirmation` made only by the confirmation dialog; (b) the 10 s and touch rules | 1188 | Reject: building a confirmation. Software-authenticator test of the timing rule |
| Device confusion or a hostile device | (a) Device reports are `Tainted`; (b) a channel ID per transaction, sequence checks, bounded message size, timeouts; an unexpected response ends the operation | 20, 400 | CTAPHID fuzzing with the software authenticator; malformed-frame tests |

## 7. CBOR and COSE design notes

- **Decoder:** a single pass over a `Tainted` slice into a fixed-capacity node array, with each
  node holding a kind, a length and a span. Limits: items at most 2,048, nesting at most 4, a text
  string at most 4 KiB and a byte string at most 16 KiB (attestation certificates), all within
  64 KiB.
  - Text strings must be valid UTF-8.
  - Integers must fit in 64-bit signed. Negative CBOR integers use the `−1 − n` rule with a
    checked range.
- **Encoder:** used only for what Shackle sends and for the software authenticator. It writes
  CTAP2 canonical form: shortest lengths, and map keys sorted by length, then bytes. The encoder
  is private to the library, and so is the decoder's tree.
- **COSE:** only the two EC2 keys above, plus the COSE algorithm identifiers from the scheme
  table. The ECDSA signatures that WebAuthn carries are ASN.1 DER `Ecdsa-Sig-Value`. Shackle
  ships a minimal DER reader for that one structure: two positive INTEGERs, each at most the
  curve size plus one, with no trailing bytes.

## 8. The client: CTAP over USB HID

### 8.1 CTAPHID framing (pure Capstan, fully testable without hardware)

- 64-byte reports; initialisation packets (`CMD | 0x80`, 2-byte length) and continuation
  packets (sequence 0..127); messages up to 7,609 bytes.
- `CTAPHID_INIT` with an 8-byte nonce from the CSPRNG gets a channel ID; the nonce must echo.
  Responses on another channel are ignored; a busy channel retries with a bounded back-off.
- Commands used: `INIT`, `CBOR`, `MSG` (CTAP1), `CANCEL`, `PING` (self-test), `WINK` (identify the
  key in the UI), `KEEPALIVE` handling (status `PROCESSING` or `UPNEEDED`, which drives the "touch
  your key" prompt), `ERROR`.
- Timeouts come from the host monotonic clock, never the device; there is an overall operation
  deadline. Cancel is always possible.

### 8.2 CTAP2.1 operations

- **`GetInfo`:** checks that `versions` contains `FIDO_2_0` or later, that `pinUvAuthProtocols`
  contains 2, and the extensions, options (`clientPin`, `uv`, `rk`) and `maxMsgSize`. The parsed
  info is `Tainted`-derived and used only to choose paths, never trusted for security decisions
  that the RP makes.
- **`MakeCredential` and `GetAssertion`:** with `pinUvAuthParam` (protocol 2) when UV is needed,
  or built-in UV (`uv` option or `getPinUvAuthTokenUsingUvWithPermissions`). The client side
  never decides whether a ceremony succeeded; that is the RP verifier's job (§4.4).
- **`ClientPIN`:** `getKeyAgreement`, `getPinUvAuthTokenUsingPinWithPermissions`, `setPIN` and
  `changePIN` (with Shroud's PIN dialog, enforcing the authenticator's `minPINLength` and at least
  4 Unicode code points), and `getPINRetries`.
- **`hmac-secret`:** one or two 32-byte salts, encrypted with the shared secret from protocol 2;
  the output is decrypted and authenticated, then wrapped as a `Secret`.
- **CTAP1/U2F fallback:** `U2F_REGISTER` and `U2F_AUTHENTICATE` (check-only and enforce) for keys
  that do not list `FIDO_2_0`. These keys can only be second-factor credentials (`PendingSecondFactor`).

### 8.3 USB HID host builtins (request to the native-path lead)

The pattern is the one agreed for the display and inbound-descriptor builtins:
- the issuer exists only in `main`;
- handles are opaque;
- all I/O is bounded, with `max` and `timeout_ms` as compile-time constants (as for the
  inbound-fd builtins), and the library also caps every timeout (`FIDO_MAX_TIMEOUT_MS`);
- everything read is `Tainted`;
- the runtime only enters the kernel.

| Builtin | Meaning |
|---|---|
| `host_usb_fido()` → `UsbFido` | An issuer, only in `main`. It grants access to FIDO HID devices only (usage page `0xF1D0`, usage 1) |
| `fido_devices(u, max)` → `List<FidoDevice>` | Enumerates matching devices, at most `max` (a constant). On Linux it scans `/dev/hidraw*`, reading each report descriptor with `ioctl(HIDIOCGRDESCSIZE)` and `ioctl(HIDIOCGRDESC)` and keeping those whose usage page is `0xF1D0` |
| `fido_open(d)` → `FidoHandle?` | Opens the device. **`FidoHandle` is linear (K1.1)** from the start and is released only by `host_close`. Isolation from other programs using the same key comes from CTAPHID channel allocation (`CTAPHID_INIT`, §8.1); `hidraw` has no exclusive open |
| `fido_write(h, report, timeout_ms)` → `bool` | Writes exactly one 64-byte output report. The runtime prepends report ID 0, so 65 bytes go to `hidraw`. A report that is not exactly 64 bytes, or a short write, poisons the handle, and the result is `false` |
| `fido_read(h, timeout_ms)` → `FidoRead` | `FidoRead` is an enum (not linear): `Report(Tainted)`, exactly 64 bytes; `Timeout`; or `Gone`. **Removing a key is a normal event** (`Gone`, from `POLLHUP` or `ENODEV`), not an error. An input report of any other length is a protocol violation and poisons the handle |
| `host_close(h)` | Releases a `FidoHandle` exactly once |

- **Native backend: Linux ELF only.** In native, the client is `hidraw` through direct system
  calls: `openat`, `ioctl` (`HIDIOCGRDESCSIZE` and `HIDIOCGRDESC`), `poll`, `read` and `write`.
- **macOS and Windows: C backend only for now.**
  - The macOS path (IOHIDManager) and the Windows path (`webauthn.dll`, D3) need framework calls,
    which the native backend has no route to.
  - So on those platforms the *client* side is available only through the C backend.
  - Relying-party verification is pure Capstan and runs everywhere.
- **Windows.** Since Windows 10 1903, unelevated programs cannot open FIDO HID devices; Windows
  routes them through `webauthn.dll`. The Windows client is therefore the platform WebAuthn API,
  through one narrow builtin whose shape is agreed with the native-path lead (D3).
- **macOS.** Access to FIDO HID devices through IOHIDManager works unprivileged.
- **Linux.** It needs the usual `udev` rule (shipped by most distributions, as for libfido2).

### 8.4 PIN/UV auth protocol 2 (CTAP 2.1 §6.5.7)

- **Key agreement:** ECDH P-256 with the authenticator's `getKeyAgreement` key (checked on the
  curve). The shared secret `Z` gives two keys with HKDF-SHA-256, both with a zero salt of 32
  bytes:
  - `HMAC-key = HKDF(Z, info "CTAP2 HMAC key")`;
  - `AES-key = HKDF(Z, info "CTAP2 AES key")`.
- **Encryption:** AES-256-CBC with a random IV, which is prepended. Authentication uses
  HMAC-SHA-256 truncated to 32 bytes.
- **Algorithms:** all of these are approved (AACA; FIPS 186-5, SP 800-56A, SP 800-56C,
  FIPS 197, SP 800-38A, FIPS 198-1). AES-CBC is used only because the protocol mandates it.
- **Lifetime:** the platform key pair is new for every operation and dropped after it.

## 9. Crypto: only through Seachest

Shackle calls these operations through Seachest's interface (#759) and never implements
cryptography itself:

- SHA-256;
- HMAC-SHA-256;
- HKDF-SHA-256;
- ECDSA verify P-256 and P-384 (DER signature, raw public point);
- ECDSA sign P-256 (software authenticator only, test builds);
- ECDH P-256 (ephemeral pair, shared `Z`);
- AES-256-CBC encrypt and decrypt with no padding (PIN protocol 2 only);
- CSPRNG bytes into `Secret` and `Nonce`;
- a P-256 and P-384 on-curve check.

Until Seachest provides them, Shackle's verification code is written against that interface and
tested with recorded vectors. The steps that need a signature check are marked in the tests and
become live when Seachest lands, so no stub ever accepts a signature in a release build.

## 10. Testing

- **Vectors:**
  - CBOR: RFC 8949 Appendix A (IETF Trust, BSD-style).
  - COSE: RFC 9053 examples.
  - WebAuthn: registration and authentication examples from the W3C specification (W3C
    Software and Document License).
  - CTAP: no FIDO Alliance example values unless their licence clearly permits it (D4); PIN
    protocol and CTAP vectors come from python-fido2 and libfido2, and from the software
    authenticator.
  - Vectors from python-fido2 and libfido2's regression tests (both BSD-2-Clause), recorded with
    attribution.
  
  The FIDO Alliance conformance tools are not redistributable, so they are used only manually,
  if at all.
- **Negative tests:** one per verification step (§5.2, §5.3) and one per misuse row (§6). Each
  reject test must fail to compile with its CWE.
- **Fuzzing:** seeded mutation of CBOR, COSE, authenticator data, `clientDataJSON` and CTAPHID
  frames, also under ASan and UBSan, as for the XKB reader (#735).
- **Software authenticator:**
  - `tests/shackle/soft_authenticator.cap` implements CTAP2.1 (with PIN protocol 2,
    `hmac-secret` and reset timing) and CTAP1 in Capstan.
  - It speaks CTAPHID over a scripted channel, so CI exercises the client end to end with no
    hardware and no USB.
  - It can be told to misbehave: wrong channel, bad sequence, oversized messages, a sign-count
    rollback, a wrong `rpIdHash`, UV not performed, a PIN-retries lock-out.
- **Cross-check where installed:** python-fido2's RP server verifying responses produced by the
  software authenticator, and the reverse. This is the same pattern as the libxkbcommon
  differential.
- **Hardware smoke test (manual, not CI):** a YubiKey 5 and a SoloKey on Linux and macOS.

## 11. Stages (stacked pull requests)

| Stage | Content | Waits on |
|---|---|---|
| SH0 | This document | Review |
| SH1 | CBOR decoder and canonical encoder over `Tainted`, with RFC 8949 vectors and fuzzing | — |
| SH2 | COSE keys, DER ECDSA signature reader, authenticator data, `clientDataJSON` and response decoder | SH1 |
| SH3 | RP verification (§5.2, §5.3, attestation `none`, `packed` self, `fido-u2f`) against vectors; signature checks through the Seachest interface, live when it lands | SH2; Seachest L1 for live signatures |
| SH4 | Linear `Pending*`, `RelyingParty`, the factor-proof types, the ceremony store's atomic take and reject tests | K1.1 (#731); Gangway's proof types; Bosun for the store |
| SH5 | CTAPHID framing and the software authenticator (CTAP2.1 and CTAP1) | SH1 |
| SH6 | Native client: `GetInfo`, `MakeCredential`, `GetAssertion`, ClientPIN protocol 2, `hmac-secret`, reset; Shroud prompts | SH5; HID builtins (§8.3); Seachest ECDH, HKDF, AES-CBC |
| SH7 | `Trusted` attestation policy: X.509 DER for `x5c`, trust anchors | SH3 |
| SH8 | Gangway and vault integration; Anchor GUI template passkeys | Gangway A9; vault V2; Topsail for the web path |
| Later | NFC (PC/SC), BLE, `credProtect`, `largeBlob`, credential management, MDS3 | — |

## 12. Decisions (David, 2 December 2026, 11:15)

> **Amended 8 December 2026 (David; CRYPTOGRAPHIC-ADMISSIBILITY §1.2).** Under the strict ASD
> list, HMAC and HKDF are withdrawn as general services. Shackle keeps HMAC-SHA-256 and
> HKDF-SHA-256 **inside its CTAP2 implementation only**: PIN/UV auth protocol 2 (§8.4) and
> `hmac-secret`/PRF. They are implemented within Shackle and never exported. §3's request for
> HKDF from Seachest is withdrawn accordingly. In a TOP SECRET project, only ES384 (or ES512)
> credentials are accepted, and the PIN protocol and `hmac-secret`, which use P-256 and
> SHA-256, are refused (CLASSIFICATION-RFC §4.2). At SECRET and below, ES256 stays.

These are David's decisions on the open questions of the first draft.

- **D1 (was Q1). Name:** Shackle (`lib/shackle/`).
- **D2 (was Q2). Platform attestation formats:** `apple`, `tpm` and `android-key` are accepted
  as **signature-verified but provenance-untrusted**:
  - their attestation signatures are checked in full;
  - only the device-provenance claim is untrusted;
  - the credential records that state.
  
  They arrive with their parsers, after SH7.
- **D3 (was Q3). Windows client:** it goes through `webauthn.dll`, by way of one narrow builtin
  whose shape is agreed with the native-path lead.
- **D4 (was Q4). Test vectors:** the FIDO Alliance CTAP example values are not reproduced unless
  their licence clearly permits it. Tests use W3C, IETF RFC and BSD-licensed (python-fido2,
  libfido2) vectors, plus values generated by the software authenticator.
- **D5 (was Q5). Ownership:** Shackle owns WebAuthn (AUTH-FORMS-RFC A9) and the `hmac-secret`
  client (VAULT-RFC P6). Gangway and the vault call it.
- **Crypto module name:** Worker 3's cryptographic module is Seachest (#759); Lazarette remains
  the vault's name.
  when it is announced.

### Review changes (native-path lead, 2 December)

- **No enum carries a linear proof.** Under K1.1, linear values live only in locals, parameters,
  results and optionals. Passkey sign-in and the second factor are now two types
  (`PendingPasskeySignIn`, `PendingSecondFactor`), each with its own `finish_*` returning its proof
  as a linear optional (§4.2). The proposed K1.1 follow-up (linear enums) is not needed.
- **The ceremony store** holds plain records, and `take_pending_*` re-mints the linear value in an
  atomic delete-and-return; there is a race test (§4.2).
- **USB HID builtins** (§8.3):
  - native is Linux `hidraw` only, and macOS and Windows clients are C-backend only;
  - `fido_read` returns `FidoRead { Report, Timeout, Gone }`;
  - writes are exactly 64 bytes (65 with the report ID) and return `bool`;
  - `max` and timeouts are constants with a library ceiling;
  - "exclusive" is dropped;
  - `FidoHandle` is linear.
- `relying_party_local` gets a reject test for a computed string.
- **Sign count (SH3):** it follows WebAuthn L3 §7.2 step 21. A regression is rejected when
  *either* count is non-zero, not only when both are, so a key that had a counter and now
  reports zero is rejected too. Both zero means no counter.
