# RFC: default authentication, forms from one definition, and the Anchor one-click app

**Status:** proposed, 2 December 2026. Design only: this RFC adds no code. **David approves it once
the native-path lead has reviewed it and the lead's findings are addressed** (David, 2 December).
Decisions already taken are in §11.
**Amended:** 7 December 2026 (docs lane), for David's decisions of 3 and 4 December: sessions are
cookieless (MM-D1, §4.2, §4.4), threshold recovery uses approved key wrapping rather than Shamir
sharing (A11, N3b), and Shackle owns WebAuthn and `hmac-secret` (A9). See §12.
**Requested by:** David (2 December 2026).
**Author:** Claude (Worker 6, docs).
**Reviewers asked:** the native-path lead session (compiler and checker changes) and the Codex Anchor
session (section 6).
**Depends on:** #754, the hash and password scheme tables (open when this RFC was written);
`docs/architecture/PLATFORM-PROGRAMME.md` (BOSUN-4, TOPSAIL-0 to TOPSAIL-2).

## 1. Summary

Capstan should give every application safe defaults for four things:

- **Authentication.** A standard library, proposed name **Gangway**, covering accounts, sessions,
  CSRF protection, rate limiting, account recovery and audit events. **Multi-factor authentication
  is required for every account** (decision D4). There is no single-factor mode and no setting to
  turn MFA off. It is built on
  `authorize`, `Grant<P>` and `protected(P)`, so a handler that needs a signed-in user cannot be
  compiled without that proof.
- **Web forms.** Generated from a form definition, with server-side validation and output escaped
  for its context.
- **GUI windows.** The same form definition rendered as a Shroud window, using the same validation.
- **Anchor.** One click in Anchor produces a running app with sign-up, sign-in and an account page.

**There are no passwords** (Amendments 2 and 3, §12): sign-in is a passkey plus a hardware factor,
through Shackle, and Bosun's Locker has no password column (section 7 is withdrawn). Where the
sections below still describe a password step, the amendments govern.

A companion RFC, [VAULT-RFC.md](VAULT-RFC.md), proposes the third default: a password vault
library, also available in Anchor with one click.

## 1a. Design principle: beyond best practice, easier than it (David, 2 December)

**Security beyond current best practice.**
- **The baseline is:**
  - NIST SP 800-63B-4 at **AAL2** (MFA required) as the floor, and **AAL3** (a hardware-based,
    phishing-resistant authenticator with non-exportable keys) as the target wherever the platform
    allows it;
  - OWASP ASVS 5.0 **Level 3** for the authentication, session and cryptography chapters.
- **Going beyond it means:** a property the baseline leaves optional is compulsory and enforced
  by the compiler or library (MFA, hybrid post-quantum algorithms, no unsalted storage, no
  application override).
- **Where Gangway meets AAL3 and where it does not:**
  - synced passkeys and T2 software device keys are AAL2, not AAL3, because their keys can be
    exported;
  - hardware passkeys and T1 devices can reach AAL3.

**Usability better than best practice, measured.** These are targets, not opinions:

| Measure | Target | Baseline compared against |
|---|---|---|
| Common sign-in (passkey with UV, or password plus T1 device) | At most 2 user actions; median under 5 seconds | Password plus TOTP at AAL2 (typically 4 or more actions) |
| Fallback sign-in (password plus TOTP-SHA-256) | Median under 20 seconds | The same flow in a reference implementation |
| Sign-up including compulsory MFA enrolment | At least 95 % complete unaided; median under 2 minutes | Reference sign-up with TOTP enrolment |
| Recovery after losing a factor, with no support | At least 90 % succeed | No support desk exists (D4), so this must be met |
| User-error failures | At most 5 % of sign-in attempts; an incompatible TOTP app always caught at enrolment | — |
| Accessibility | Every flow completable by keyboard alone and by screen reader (Shroud accessibility tree); WCAG 2.2 AA | — |

**How the targets are tested.**
- **Scripted usability tests:** fixed tasks, at least 12 participants per round, timings and
  actions recorded by an instrumented harness, and the same tasks run against the baseline. The
  results go to David with the raw data.
- **Automated in CI:** the number of user actions in each flow is asserted, so a change that adds
  a step fails a test.

## 2. What exists today

| Piece | State on `main` | Used for |
|---|---|---|
| `hash_password`, `verify_password`, `needs_rehash` | Built in; PBKDF2-SHA256, 600,000 iterations, record `cap1$<scheme>$<salt>$<key>` | Password storage |
| Scheme table (#754, open) | One table per primitive, newest first, identical in the C runtime, native runtime and stage 0. A record verifies only if its scheme is exactly a table entry. The cost comes from the table, never from the record. Every record has exactly 16 bytes of salt from the OS CSPRNG | Upgrades without lockouts; the Bosun rule |
| `Secret`, `secret_eq`, `secret_env` | Cannot be printed, joined, compared with `==` or read; comparison independent of content for equal lengths | Passwords, tokens, keys |
| `Tainted` | Untrusted input; joins stay `Tainted`; printing it is CWE-117 | All request and form input |
| `Html`, `escape_html`, `LogText`, `escape_log` | Contextual output types; misuse is a compile error (CWE-79, CWE-116) | Web rendering, audit logs |
| `authorize P(args)` → `Grant<P>?`; `protected(P)` | A `Grant<P>` can only come from `authorize`, cannot be stored, and must be the first parameter of a `protected(P)` function | Compiler-enforced access checks |
| `lib/crypto.cap` | SHA-256, HMAC-SHA256, PBKDF2 in Capstan | CSRF token MAC, TOTP (HMAC-SHA-256) |
| Shroud | Views, layout, keyboard, accessibility tree; no password field (Amendment 3); first Wayland window (#725) | GUI forms |
| `lib/bosun/storage.cap` | BL1 prototype: bounded in-memory byte regions, generation-checked references. No schema, columns, files, WAL or transactions | Basis for the password column validator |
| HTTP server | **None.** Topsail (TOPSAIL-0 to 2) is planned, not started | Web forms need it |
| Random tokens for programs | **None.** The runtimes have a CSPRNG for salts, but no builtin gives programs random bytes | Session, CSRF and recovery tokens |
| Wall-clock time | **None** for programs; `host_clock()` is monotonic and callable only in `main` | Session expiry, audit timestamps |
| Mail | **None** | Account recovery |

The last four rows are prerequisites (section 9).

## 3. Goals and non-goals

**Goals.** Safe by default with no configuration. Hard to misuse, through types the checker
enforces. One form definition for web and GUI. Upgrades that never lock users out. Every security
choice visible in the generated code and in Anchor, as `docs/ANCHOR.md` asks for authentication
templates.

**Non-goals for the first version.**
- Federated identity: OAuth 2.0, OpenID Connect, SAML.
- SMS or e-mail one-time codes as a second factor.
- Multi-tenant administration.
- Bespoke cryptography. Gangway uses only Seachest's approved services (`lib/seachest/`, which
  replaced the runtime primitives and `lib/crypto.cap` that §2 describes).

## 3a. Novel mechanisms (approved by David, D13)

These go past standard practice while reducing friction. David approved all of them on
2 December. **Every one is still bound by D9 and D10:**
- only algorithms approved by NIST and/or ASD;
- SHA-256 or stronger, and no SHA-1;
- hybrid conventional plus post-quantum for asymmetric operations.

Where a mechanism cannot meet those rules yet, it is approved with adoption **gated** on a
conformant construction, and it never uses a non-approved primitive in the meantime. Stages and
acceptance tests are in §10.

| # | Mechanism | Security gain | Usability gain | Approved-algorithm status | Maturity and risk | Status |
|---|---|---|---|---|---|---|
| N1 | **Passkey plus trusted device as the default path; TOTP-SHA-256 only as fallback** | Phishing-resistant on the common path; AAL3 with hardware keys | One touch or one biometric; no codes | ES256 and ECDSA P-256 approved; passkeys are conventional only (O1), device proofs hybrid | Standard building blocks; risk in platform passkey support | **Approved**; the default flow from A9 (A10) |
| N2 | **Phishing-proof by construction:** every credential and proof bound to the origin; no typed codes on the common path; a code-entry page only after an explicit "use another method" | Removes real-time relay phishing from the common path | Fewer steps | No new algorithms | Low; TOTP stays phishable on the fallback | **Approved** (A4, A9) |
| N3 | **Time-delayed recovery:** a recovery request starts a waiting period (proposed 72 hours), notifies every enrolled device and the e-mail address, and any signed-in device can cancel it with one tap | An attacker who steals the recovery codes and the e-mail account is detected and stopped in the window | Recovery without a support desk; legitimate users wait but do nothing more | No new algorithms | Proven in some consumer services; the risk is users locked out while travelling | **Approved** (A6); the length of the delay is Q14 |
| N3b | **Threshold recovery:** a k-of-n threshold across the user's own devices and chosen contacts, built only from approved key wrapping (§12): for each qualifying k-subset, the recovery secret is wrapped in turn under every member's key | No single lost or stolen factor helps; no server ever holds enough | Recover with "any two of my devices" instead of a paper code | Approved only: hybrid ECDH P-384 plus ML-KEM-1024 sealing and AES-256 key wrap. Shamir sharing, which is not an approved algorithm, is not used (David, 4 December) | Stored copies grow as C(n,k), so n stays small (2-of-3 gives three copies); user-understanding risk | **Approved** (A11) |
| N4 | **Augmented PAKE (OPAQUE, RFC 9807):** the server never sees the password or stores anything password-equivalent | A server breach yields nothing to guess offline without an online OPRF query per guess | Invisible to the user | Its OPRF suites (RFC 9497) include P-256-SHA256 and P-384-SHA384. But the OPRF, hash-to-curve (RFC 9380) and OPAQUE's 3DH key exchange are **not NIST- or ASD-approved schemes**, and there is **no post-quantum OPAQUE**, so it cannot meet D10's hybrid rule | RFC since July 2025; few audited implementations | **Approved; adoption gated on a conformant construction** (A12, below) |
| N5 | **Compiler-enforced impossible states:** no session without two factor proofs (§4.3); no plaintext leaving a `Secret`; no unsalted password record type; single-use proofs as linear types (Q1b) | Whole bug classes become compile errors rather than test failures | Developers cannot get it wrong; nothing to configure | No new algorithms | Needs checker work (native-path lead); K1.1's linear types help | **Approved** (A13) |
| N6 | **Secure defaults that applications cannot weaken:** limits, lifetimes, algorithms and session-proof rules are library constants with bounded tuning only toward stricter values; the checker rejects attempts to loosen them | No insecure deployment by configuration | No security settings to understand; Anchor shows what is fixed | — | Some legitimate needs may be blocked; an escape hatch would need David's approval | **Approved** (A4, A13) |
| N7 | **Continuous session verification without prompts:** the session *is* a device key (§4.2, as amended): every request is signed with it, so device binding holds by construction and replaces periodic silent re-signing; risk signals (new network or ASN, impossible travel, a failing signature) trigger a step-up only when needed | A stolen session table or intercepted request is useless on another device; a forged request fails at once | No routine re-authentication prompts | Hybrid device signatures (ECDSA plus ML-DSA-87) | Emerging; risk signals raise privacy questions (what is logged, and for how long) | **Approved** (A14); which risk signals may be used is Q15 |

**N4 gate: the gap, and conformant paths.**
- **The gap:**
  - OPAQUE (RFC 9807) is built from an OPRF (RFC 9497) with hash-to-curve (RFC 9380) and a 3DH key
    exchange. None of the three is a NIST- or ASD-approved scheme, even over P-256 or P-384 with
    SHA-256 or SHA-384;
  - there is no standardised post-quantum or hybrid OPRF or aPAKE, so OPAQUE cannot meet D10.
- **Conformant paths, in order:**
  1. **Track** NIST and ASD for approval of an OPRF or PAKE, and the IETF and NIST for a hybrid
     post-quantum aPAKE. Adopt the first that is both approved and hybrid.
  2. **Meanwhile, the default sign-in avoids the server ever holding a password-equivalent:**
     passkey-first accounts (D8, N1) store only public keys. Hybrid device proofs (§4.7a) replace
     the code.
  3. **Interim for password accounts (conformant, but weaker than an aPAKE, as stated):**
     - the client stretches the password with PBKDF2-HMAC-SHA-512 under a per-account salt
       before sending it;
     - the server stores a #754 `PasswordHash` of that value, so it never receives the raw
       password, and password reuse across sites is not exposed by a server breach;
     - the stretched value **is still a password-equivalent** for this server. The gate stays open
       until path 1 is met.
- **Acceptance test for the gate:** a list of the primitives in use, checked against §4.9's
  table, fails CI if any non-approved primitive appears in Gangway.

## 3b. Misuse inventory: security mistakes made impossible (D14)

**Governing principle (David, 2 December): "Any area that a programmer could make a security
mistake should be impossible."** It applies to Gangway, to forms and windows, and to the vault
(VAULT-RFC §1c). Every place an application programmer could get security wrong is made impossible
in one of two ways:

- **(a) The compiler rejects it.** The mistake cannot be written: the type system cannot express it,
  or the checker refuses it. A *reject test*, a program containing the mistake, must fail to
  compile with the named CWE.
- **(b) The library decides it.** There is no API to change it. A *no-bypass test* proves there is
  no way round. Each library's public API surface is pinned (§10, A16): a new public function, type
  or parameter fails CI until it is reviewed. Tuning parameters accept only stricter values, and
  checker rule C13 rejects lowering them.

Checker rules C1–C14 are listed after the table.

| Area | How it is made impossible | CWE | Proof |
|---|---|---|---|
| Password storage | (a) Only `hash_password` can make a `PasswordHash`, and it has no constructor (C5). Bosun columns accept only that type (§7). (b) Scheme, cost and salt come from the table | 256, 759, 760, 916 | Reject: building a `PasswordHash` from a string, storing a password in a `string` column. No-bypass: the scheme tests (#754), B4-P |
| Password comparison | (a) A password is a `Secret`, which cannot be compared with `==` (already enforced); only `verify_password` compares, in constant time | 208, 697 | Reject: `==` on a `Secret`. Timing test on verification |
| Algorithm, key size, mode | (b) No API takes an algorithm, key size or mode. Each library uses its scheme table (§4.9, VAULT §4.12); the table test refuses non-approved entries | 326, 327 | No-bypass: API-surface pin; table test; inventory of the primitives in use |
| Nonce or IV | (a) `Nonce` values come only from the library's CSPRNG generator, are used once (linear, C3), and cannot be built from bytes (C4) | 323, 329 | Reject: building a `Nonce`, or using one twice |
| Randomness source | (a) Keys, tokens and salts are `Secret` values made only by `random_secret` (OS CSPRNG). No seedable or non-cryptographic generator can produce them (C4) | 330, 338 | Reject: making a key from `int`s or a non-cryptographic generator |
| Constant-time comparison | (a) Tokens and MACs are `Secret`; comparing them is possible only through `secret_eq` | 208 | Reject: `==` on tokens |
| Session creation and rotation | (a) Only `issue_session(FirstFactorPassed, SecondFactorPassed)` makes a session. The proofs are linear (C3) and rotation is part of issuing. (b) No session-id API | 287, 308, 384 | Reject: making a `Session` or a proof. No-bypass: the §4.3 acceptance tests |
| Expiry and clock | (a) `WallTime` and `MonotonicTime` are separate types (C10). (b) Expiry is computed and enforced only in the library, within fixed bounds | 613, 672 | Reject: mixing clock types. Expired-session tests |
| No authentication cookie | (b) Gangway has no API that sets an authentication cookie; sessions are request-signing keys (§4.2). CWE-614, 1004 and 1275 no longer apply to sessions | — | No-bypass: no response path sets a cookie for authentication; API-surface pin |
| CSRF | (a)(b) The browser never attaches credentials on its own: a protected route needs a valid per-request `Gangway-Proof` signature, so a forged cross-site request carries no authentication (§4.4). `Origin`/`Sec-Fetch-Site` and `frame-ancestors 'none'` stay as defence in depth. A `GET` handler cannot take a state-changing grant (C2, Q2) | 352 (prevented by construction) | Reject: a state-changing grant on `GET`. Requests with a missing, replayed or wrong signature are rejected |
| Output escaping | (a) Responses are `Html` only. `Tainted` values reach markup only through `escape_html`, and the existing context rules reject unsafe positions. Script and inline-style contexts cannot be expressed (C7) | 79, 116 | The existing CWE-79 reject tests, extended to the form renderer |
| Header injection | (a) Headers are built only from typed values; a raw header string with CR or LF cannot be written (C12) | 113 | Reject: a `Tainted` value in a header |
| Authorization on every route | (a) A route can be registered only with a `protected(P)` handler or an explicit `Public` policy; an unguarded handler does not compile (C1) | 862 | Reject: registering an unguarded handler |
| Authorization *rules* (business logic) | **Cannot be made fully impossible.** Whether a policy is *right* (who may edit which record) is application logic. Mitigations: policies must be total (C11); resource policies follow the `OwnsAccount` pattern; Anchor generates negative tests for every policy (another user, signed out, an expired session, a missing grant) | 639, 863 | Residual risk stated; generated negative tests are required for release |
| Secrets in logs, errors, telemetry | (a) A `Secret` cannot be printed, joined into text, serialised or put into an error or telemetry value (C2, which extends the existing CWE-532 rules) | 200, 209, 532 | Reject: each sink with a `Secret` |
| User enumeration | (b) The library writes the messages, status codes and timing for sign-in, sign-up and recovery; apps cannot change them | 203, 204, 208 | Uniform-response test; timing test with unknown and known accounts |
| Open redirect | (a) A redirect takes only a `LocalPath`, which can come only from validating a same-origin relative path (C6) | 601 | Reject: a redirect to a `string` or `Tainted` value |
| Rate limits | (b) Applied by the library before verification; tuning only toward stricter values (C13) | 307, 770 | Throttle tests; reject: loosening a limit |
| MFA and device-trust issuance | (a) Proofs and `DeviceProof` are linear and cannot be constructed (C3). (b) No API skips a factor | 287, 308 | The §4.3 and §4.7a acceptance tests |
| Recovery | (b) The recovery flow belongs to the library, with two proofs, the time delay and notices (N3). Apps can only start it | 640 | Recovery tests (A6); the absence of an override API |
| TLS and transport | (b) Topsail sets TLS versions and suites from the approved list, with no override; plain HTTP serves only loopback in development. (a) Only Topsail's server builtins can open listeners (C14) | 295, 319, 757 | No-bypass: a non-loopback plain listener is refused; downgrade tests |
| CORS | (b) Off by default; allowed origins only as exact `Origin` values, never `*` with credentials | 942 | Reject: wildcard with credentials (C13); preflight tests |
| Clickjacking | (b) `frame-ancestors 'none'` always set | 1021 | Header tests |
| Server-side validation | (b) Handlers receive only the output of `validate(form, ...)`; client-side hints never replace it | 602 | Reject: reading raw form input in a handler (C9) |
| Mass assignment | (b) Validation returns only the fields the form declares | 915 | Test: undeclared fields are dropped |
| Injection into storage | (a) Bosun queries are parameterised by type; a query cannot be built from `Tainted` text (BOSUN-4) | 89 | Reject: `Tainted` in query text |
| File upload and paths | (a) Uploads arrive as `Tainted` bytes with a library-made `SafeName` inside a capability directory; no path can be formed from `Tainted` text (C8). (b) Size and type limits | 22, 434 | Reject: a path from `Tainted` text. Traversal and oversize tests |
| Deserialising untrusted input | (a) No generic deserialisation; untrusted input is decoded only by schema-specific, bounded decoders into `Tainted` fields (C9). Capstan has no reflection | 502 | Reject: decoding into an arbitrary type. Fuzzed decoders |
| Vault export and sharing | See VAULT-RFC §1c | 200, 311 | — |
| WebAuthn, FIDO2 and U2F | Owned by Shackle: its 15 rows (challenges, RP ID and origin, user verification, algorithms, sign count, PIN handling, `hmac-secret` and others) are in SHACKLE-FIDO-RFC §6 and count as rows of this table | see there | see there |

**Known gaps in the password-provenance check (CWE-916)**, recorded at the runtime worker's request
(#755): the check does not follow a password stored in an aggregate (a list, a map, or a struct
field with an innocent name), nor into a call to another function. A password named inside the
argument is still caught. Struct methods are covered, since the parser lifts them to top-level
functions. Until those gaps close, the Password storage row above rests on C5 (only `hash_password`
makes a `PasswordHash`) rather than on provenance tracking.

**Residual risk that cannot be made impossible, stated plainly:**
- application authorization *rules* (above);
- what an application chooses to show to an authorised user;
- denial of service caused by application logic;
- social engineering of users;
- deployment outside the code (for example a reverse proxy's TLS);
- a compromised host, compiler or runtime.

**Checker rules this needs** (native-path lead's lane, stage A16):

| Rule | What it enforces |
|---|---|
| C1 | No route without a `protected(P)` handler or an explicit `Public` policy |
| C2 | `Secret` reaches no sink: print, joining into text, serialisation, error or telemetry; no state-changing grant on `GET` |
| C3 | Linear single-use values: factor proofs, `DeviceProof`, pending tokens, nonces (builds on K1.1) |
| C4 | Opaque crypto types (`Key`, `Nonce`, `Secret` from `random_secret` only); no construction from bytes or `int`s |
| C5 | `PasswordHash` and `LegacyCredential` can be made only by their library functions |
| C6 | `LocalPath` only from same-origin validation |
| C7 | No script or inline-style contexts in `Html` built from `Tainted` |
| C8 | `SafeName` and capability directories for file paths |
| C9 | Handlers receive only validated form output; no generic deserialiser |
| C10 | `WallTime` and `MonotonicTime` are distinct types |
| C11 | Policies are total: every path returns, and every case of an enum is handled |
| C12 | Typed header values; no CR or LF from `Tainted` |
| C13 | Library tuning parameters accept only stricter values: a bounded-literal check |
| C14 | Network listeners only through Topsail |

## 4. The authentication library (Gangway)

Proposed home: `lib/gangway/` ("Gangway" is the working name, D3). All of its public state is in `opaque struct` types, so callers
cannot forge accounts, sessions or grants. Storage goes through an interface (a "store adapter").
Bosun's Locker is the default store; an in-memory store is used for tests.

### 4.1 Accounts and passwords

- **Account:** an opaque id (128 random bits), a login identifier, a `PasswordHash`
  (section 7.1), status (`pending-mfa`, active, must-reset, disabled), created and updated times,
  and a list of enrolled factors that is never empty once the account is active (§4.7).
- **Login identifier:** an e-mail address by default. It is stored normalised: trimmed, and the
  domain lower-cased. The local part is kept as entered and compared case-insensitively
  (open question Q3). Input arrives as `Tainted` and becomes a trusted identifier only after
  validation.
- **Password rules**, following NIST SP 800-63B-4:
  - at least 12 characters by default, never configurable below 8. NIST's minimum is 8 when
    the password is one factor of MFA, and every Gangway account has MFA (D4);
  - accept at least 64 characters; reject more than 1,024 bytes before hashing, which bounds the
    PBKDF2 cost;
  - no composition rules and no forced periodic change;
  - check against a list of known-breached and common passwords, shipped with the library and
    updatable (Q4).
- **Hashing:** only `hash_password()`, which uses the newest scheme in the table. The library never
  chooses a scheme, cost or salt.
- **Sign-in:** call `verify_password()`. On success, if `needs_rehash()` is true, re-hash with the
  newest scheme and store the new record in the same transaction that records the sign-in. This is
  the upgrade path #754 provides; users are never locked out by a cost change.
- **Unknown identifier:** verify against a fixed dummy record of the newest scheme, so an unknown
  account takes the same time as a wrong password.
- **Hashing load:** expensive verification runs only after the rate limiter (4.5) admits the
  attempt. A concurrency cap on simultaneous PBKDF2 runs stops a flood of sign-ins from exhausting
  the CPU.

### 4.2 Sessions

*Amended 7 December 2026 for David's decision MM-D1 (3 December; MAINMAST-BROWSER-RFC): Capstan's
standard web authentication is **cookieless**. The session is a key pair, not a bearer token. The
token and cookie bullets of the first version are replaced by the first three bullets below.*

- **The session is a key pair.** At sign-in the client creates a session key that cannot be
  exported. The thumbprint of its public key goes into the WebAuthn challenge, so the passkey
  assertion binds the session key to the sign-in. The server stores only the public key and the
  session metadata, so a stolen session table yields nothing usable.
- **Every request is signed.** It carries a `Gangway-Proof` header: a signature over the method,
  origin and path, a digest of the body (Content-Digest, RFC 9530), a timestamp and a server-issued
  nonce, in the pattern of DPoP (RFC 9449) and HTTP Message Signatures (RFC 9421). Replays are
  refused through a nonce cache within a short window.
- **Two tiers.**
  - **Tier 1 (ordinary browsers):** a service worker installed by the app adds the proof to every
    same-origin request, including navigations and form posts. The key is a non-extractable
    WebCrypto ECDSA P-384 key in IndexedDB. It needs JavaScript; with JavaScript off, sign-in is
    refused rather than falling back to a cookie (no downgrade). Because page script can *use*,
    though not export, the Tier 1 key, Anchor enforces a strict CSP and Trusted Types as fixed
    defaults. Still to prototype in Chrome, Safari and Firefox: form-post navigations re-issued by
    the service worker; a hard reload, which bypasses service workers, getting a public bootstrap
    page that re-arms the worker; and private-browsing modes that restrict service workers.
  - **Tier 2 (Mainmast):** the browser signs every request itself with hybrid ECDSA P-384 plus
    ML-DSA-87, from a key in the hardware root of trust. No JavaScript is needed. Topsail routes can
    require Tier 2.
- **Creation:** only after **both** factors have been verified (§4.7), at sign-in, and at sign-up
  once the second factor is enrolled.
  - Between the password step and the factor step, the user holds a short-lived **pending
    token**: 5 minutes, single use, bound to the account, and good for nothing except the factor
    step.
  - **No pending or pre-authentication id is ever promoted:** a new session key is bound.
    This prevents session fixation.
- **Rotation:** a new key pair, and the old one revoked, on sign-in, privilege change (MFA added or
  removed, role change), password change and step-up re-authentication.
- **Expiry:** server-side. By default the idle timeout is 30 minutes and the absolute lifetime
  12 hours; both are configurable within fixed bounds. "Remember me" is off by default; when on, it
  allows at most 30 days and requires re-authentication for sensitive actions.
- **Revocation:**
  - sign-out revokes the current session;
  - the account page lists sessions (created, last used, coarse device description) and can revoke
    any one;
  - a password change or reset revokes every other session.
- **No cookie is set for authentication.** No `__Host-session` cookie exists. Session keys and
  proofs never appear in URLs, logs or audit events.

### 4.3 Access checks through the policy model

Gangway defines policies that applications use directly:

| Policy | Holds when |
|---|---|
| `SignedIn(session)` | the session is live (not expired, not revoked), the account is active, and the session records that both factors were verified |
| `RecentlyAuthenticated(session)` | `SignedIn`, and both factors were verified again within the last 10 minutes |
| `OwnsAccount(session, account)` | `SignedIn`, and the session's account is `account` |

Handlers are written as `protected(SignedIn) View account_page(Grant<SignedIn> g, ...)`. Because a
`Grant` cannot be constructed, stored or kept between requests, the checker guarantees that every
call to a protected handler follows a successful `authorize` in the same request. Changing the
password or e-mail, managing factors and deleting the account require `RecentlyAuthenticated`.

**MFA enforced by construction (D4).**
- **The only way to create a session** is
  `issue_session(FirstFactorPassed, SecondFactorPassed) → Session`.
- **Proof values:**
  - `FirstFactorPassed` and `SecondFactorPassed` are `opaque` proof values;
  - only Gangway's password check and factor check can create them, and only for the same account
    and the same pending token;
  - a proof cannot be stored and is used up once.
- **`Grant<SignedIn>`** can come only from a session made that way.
- **Acceptance test:**
  - every path in Gangway that writes to the session store is enumerated by a source check, and the
    test asserts that `issue_session` is the only one;
  - negative tests show that no request sequence produces a session or a `Grant<SignedIn>` after
    the password step alone: a skipped factor step, a replayed or expired pending token, a pending
    token from another account, sign-up without enrolment, and recovery (§4.6).
- **Question for the native-path lead (Q1b):** can the checker enforce single use of a proof value
  (an affine or linear type, as K1.1 proposes), or must the library check it at run time?

*Question for the native-path lead (Q1):* policies need to read the session store, which means
calling into a capability-holding adapter. Is that within what `authorize` may do today, or does the
policy model need an extension?

### 4.4 CSRF

*Amended 7 December 2026 (MM-D1).*

- **Prevented by construction.** The browser never attaches credentials on its own: authentication
  is the per-request `Gangway-Proof` signature (§4.2), which a cross-site page cannot compute. So a
  forged cross-site request carries no authentication. The synchroniser token and the reliance on
  `SameSite` of the first version are removed.
- **Defence in depth:** an `Origin` check on every state-changing request, falling back to
  `Sec-Fetch-Site` when `Origin` is absent; cross-site requests are rejected.
- **Method rule:** only `POST` changes state. `GET` handlers cannot take a `Grant` for a
  state-changing policy (Q2: can the checker enforce this, or only the router?).
- **Framing:** responses send `frame-ancestors 'none'` against clickjacking.

### 4.5 Rate limiting and lockout without user enumeration

- **Limits:** token buckets keyed by account, by client address (an IPv6 address is keyed by its
  /64) and globally. Defaults: 10 failures per account per 15 minutes, then exponential backoff
  capped at 15 minutes.
- **No permanent lockout:** an attacker must not be able to lock a victim out (DoS). Backoff
  applies to the attempts, not to the account's other sessions.
- **Second factors are limited separately** from passwords: 5 failed codes per pending token, after
  which the pending token is void and the password step must be repeated. On top of that, 10 failed
  factor checks per account per 15 minutes, with exponential backoff, and an audit event and a
  notice to the account after repeated failures. A correct password followed by failing codes
  indicates the password has leaked, so the notice says so.
- **The same response everywhere:** unknown account, wrong password and a throttled account return
  the same message, status code and (through 4.1's dummy check) the same timing. A throttled
  attempt does no PBKDF2 work, so it also returns the "try again later" response after the same
  minimum delay.
- **Sign-up:** when the identifier is taken, the page says "check your e-mail" as for a new
  account, and the existing owner gets a notice. The page never says "this address is
  registered".
- **Recovery:** always "if an account exists, we have sent a link".

### 4.6 Account recovery

- **The link:** e-mail only in the first version. It carries a single-use 256-bit token; only its
  hash is stored. It expires after 30 minutes. It is invalidated when used, when another link is
  issued and when the password changes.
- **After a reset:** every session is revoked, a notice goes to the account's address, and an audit
  event is written.
- **Not offered:** security questions, and hints of any kind.
- **Recovery never bypasses MFA (D4):**
  - **A forgotten password** is reset only after the e-mail link **and** a second factor (or one
    recovery code).
  - **A lost second factor** is re-enrolled only with a recovery code **and** proof through the
    e-mail link (or a second recovery code).
  - **The result:** re-enrolment revokes every session, invalidates every unused recovery code
    and issues new ones.
  - **Audit and notice:** every step is audited, and the account gets a notice.
  - **No override:** there is no support-desk or administrator path to disable or replace a factor.
- **Mail:** a `Mailer` interface. In development it writes to a local outbox that Anchor shows; in
  production it is an operator-configured SMTP submission (a prerequisite).

### 4.7 MFA: required for every account (D4)

**Required.**
- **Sign-up:** a new account is `pending-mfa` and can do nothing until it enrols a second factor
  and proves it with one valid code. The enrolment window is 15 minutes; after that, the pending
  account is deleted.
- **Sign-in:** every sign-in requires both factors.
- **No opt-out:** there is no single-factor mode, no setting to disable MFA, and no "remember this
  device" that skips a factor. A trusted device (§4.7a, D5) is a **possession factor**: it
  replaces the code, never the password.

**Factors in the first release.**
1. **TOTP** (RFC 6238):
   - **Parameters:** RFC 6238's **HMAC-SHA-256** mode (D9; no SHA-1 anywhere), 30-second steps,
     6 digits, one step of drift either way.
   - **Compatibility:** many authenticator apps implement only SHA-1, and some ignore the
     algorithm parameter and silently compute SHA-1 codes, which then never match. The enrolment
     URI and QR code therefore always state it (`otpauth://totp/...?algorithm=SHA256&digits=6&period=30`).
     Enrolment must succeed with one code before the factor is accepted, which catches an
     incompatible app at once, and the page tells the user to pick an app that supports SHA-256.
   - **Replay protection:** the last accepted time step is stored per factor. A code at or before
     it is rejected, so a code cannot be reused within its window.
   - **The secret:** 256 random bits (needs random bytes for programs, A1 blocker), shown once at
     enrolment as a QR code and as text. It is stored sealed with an AEAD (A1 blocker), never as
     plaintext. Checking it needs wall-clock time (A1 blocker).
   - **QR codes** need a QR encoder in Capstan (A1, for the Shroud template).
2. **Passkeys and WebAuthn**, the phishing-resistant option:
   - offered once P-256 verification and a bounded CBOR/COSE parser exist (stage A9);
   - RP ID and origin checks, user verification required, signature-counter handling;
   - **algorithm:** ES256 (ECDSA P-256) only. WebAuthn offers no post-quantum algorithm today, so
     passkeys are **conventional only**, a known limitation (§4.9, O1);
   - **passkey-only sign-in is allowed (D8)**, but only with user verification required
     (`userVerification: "required"`, with the UV flag checked in every assertion). The
     authenticator holds the key (something you have) and checks a biometric or PIN (something
     you are or know), so this is still two factors. An assertion without UV is never a sign-in
     on its own; it can count only as a second factor after a password.
3. **Recovery codes:**
   - ten single-use codes, each with at least 80 random bits, generated at enrolment and shown
     once;
   - each is stored as a `PasswordHash` record under the #754 scheme rules (salted, slow), and
     deleted when used;
   - a code replaces a second factor only within the recovery rules of §4.6.
4. **Not offered:** SMS and e-mail codes.

**Factor proofs.** `SecondFactorPassed` can come from TOTP, a passkey, a recovery code (within
§4.6), or a `DeviceProof` (§4.7a). Every second factor goes through the same `issue_session`.

**First template (D1, GUI-only):** it ships with **TOTP, enrolled by QR code** in the Shroud
window, plus recovery codes. Passkeys follow at A9.

### 4.8 Audit events

The library writes append-only events for: sign-up, sign-in success and failure, throttling,
sign-out, session revocation, password change, recovery requested and completed, MFA enrolled and
removed, `needs_rehash` upgrades, and account disabled or deleted.

- **Fields:** time, event type, account id (when known), session id hash, client address, outcome.
- **Never recorded:** passwords, tokens, `Secret` values, or the raw identifier of a failed sign-in.
  Enumeration through the logs is a risk, so a failed sign-in records a keyed hash of the
  identifier.
- **Rendering:** `Tainted` values go through `escape_log` (CWE-117).
- **Store:** Bosun's audit log (BOSUN-4).

### 4.7a Trusted devices (D5)

Gangway provides device verification itself; applications never write their own. A trusted device
is a possession factor bound to a key, not a cookie and not a bypass.

**Enrolment**
- **When:** only inside a session created with full MFA (password and second factor), and only
  under `RecentlyAuthenticated`.
- **The key pair** is generated on the device and is non-exportable. The server stores only the
  public key, an opaque device id, a user-visible label, the enrolment time, the last use, the
  expiry and the assurance tier.

| Tier | Key held in | Assurance |
|---|---|---|
| T1 hardware (**default whenever available**, D6) | Secure Enclave, TPM 2.0 or a platform authenticator; non-exportable by hardware. ECDSA P-256 (the Secure Enclave's only curve), plus a software-held ML-DSA-87 key sealed by the hardware where possible; both signatures must verify (D10) | Resists copying by malware without the hardware; recorded as the device's tier |
| T2 software (fallback only, 30-day cap) | A key file readable only by its owner, sealed under a key derived from the OS user's credentials where available. Hybrid ECDSA P-384 plus ML-DSA-87; both must verify | Malware running as the user, or a disk image taken while the device is unlocked, can copy it. Shown as "software key" on the account page |

**Tier choice (D6).** Both tiers ship. Gangway uses T1 whenever the platform offers it, and T2
only as a fallback, with its 30-day cap. The expiry bounds below are confirmed (D7).

**Verification:** `gangway_verify_device(pending, challenge_response) → DeviceProof?`.
- The server issues a fresh 256-bit nonce, single use, valid for 60 seconds, recorded with the
  pending token.
- The device signs `("gangway-device-v1", origin, account id, device id, pending token hash,
  nonce)`. The server checks the signature against the stored public key and consumes the nonce.
- **On success** it gives a `DeviceProof`, an opaque, single-use proof that counts as
  `SecondFactorPassed`.

**Rules**
- **Never the device alone:** `issue_session` still needs `FirstFactorPassed` from the password
  step. Password plus trusted device makes two factors; a device proof without the password step
  is rejected.
- **Expiry is set by the library, not the application.** The default is 30 days and the maximum is
  90 days for T1 and 30 days for T2. When a device expires, it must be enrolled again after full
  MFA.
- **Rotation:** the device key is replaced at each re-enrolment, and at least every 30 days for T1
  (signed by the old key, then the old key is revoked).
- **Revocation:** per device, or "revoke all" from the account page. Both are also automatic on a
  password change, a factor change and recovery.
- **Sensitive actions always need the full second factor** (TOTP, passkey or recovery code). A
  device proof is never accepted for them. They are: factor changes, password and e-mail changes,
  recovery, device enrolment, vault export (VAULT-RFC) and account deletion.
- **Rate limits:** device checks share the factor limits in §4.5, and a failed signature counts as
  a failed factor.
- **Audit events:** device enrolled, verified, failed, rotated, expired and revoked.
- **No cookie-only "remember me".** A cookie or token without the key signature never counts as a
  factor.
- **The only issuer:** `DeviceProof` and the device-trust record can be created only by this API.
  The source check that enforces `issue_session` (§4.3) covers it as well.

**Acceptance tests**
- no session from a device proof without the password step;
- revoked, expired and unknown devices are rejected;
- a replayed signature or nonce, a nonce from another pending token, a signature over another
  origin or account, and a late nonce are all rejected;
- sensitive actions refuse a device proof;
- "revoke all" takes effect immediately for every pending token.

### 4.9 Approved algorithms (normative, D10)

Gangway uses only algorithms approved by NIST and/or ASD. The ASD source is the ISM's *Guidelines
for cryptography* (September 2026), whose list is the ASD-Approved Cryptographic Algorithms (AACA).
Every asymmetric operation that Gangway controls is **hybrid**: conventional and post-quantum
together, until the conventional algorithm is deprecated and PQC is standard. Each hybrid is one
scheme-table entry, so moving to PQC only is a table change (current, then deprecated, then
removed).

| Use | Algorithm | NIST | ASD (ISM) |
|---|---|---|---|
| Password storage | PBKDF2-HMAC-SHA-256 under the #754 table; a SHA-512 entry to be added before 2030 | SP 800-132; named in SP 800-63B-4 | PBKDF2 not listed (allowed under "and/or"); SHA-256 not approved beyond 2030 (ISM-1766) |
| Session, recovery and pending token hashes; CSRF MAC; keyed identifier hash | SHA-256 and HMAC-SHA-256, moving to SHA-384 by table | FIPS 180-4, FIPS 198-1 | AACA; SHA-384/512 preferred |
| TOTP | HMAC-SHA-256 (RFC 6238 SHA256 mode) | FIPS 198-1 | HMAC-SHA-2 within protocols |
| TOTP secrets at rest | AES-256-GCM | FIPS 197, SP 800-38D | AACA, AES-256 preferred (ISM-1769) |
| Device-trust signatures | T1: ECDSA P-256 plus ML-DSA-87; T2: ECDSA P-384 plus ML-DSA-87; both must verify | FIPS 186-5, FIPS 204 | AACA (ISM-0475, ISM-1991) |
| Passkeys | ES256 (ECDSA P-256), **conventional only** | FIPS 186-5 | AACA |
| Any key agreement Gangway adds | ECDH P-384 plus ML-KEM-1024, combined as `Z′ = Z ∥ K` in SP 800-56C Rev. 2's two-step derivation, secure if either holds | SP 800-56A Rev. 3, FIPS 203, SP 800-56C Rev. 2 | AACA (ISM-0474, ISM-1995) |
| **Excluded** | SHA-1 (including HMAC-SHA-1 TOTP), Ed25519, X25519, ChaCha20, Argon2id | SHA-1 is being retired by 2030; X25519 is not in SP 800-56A Rev. 3 | Not in the AACA |

- **Ed25519** is NIST-approved (FIPS 186-5) but not in the AACA. It would be allowed under
  "and/or", but it is not used, so a single ECDSA family serves both lists.
- **Post-quantum approval:**
  - NIST: FIPS 203 (ML-KEM) and FIPS 204 (ML-DSA), published 13 August 2024;
  - ASD: ML-KEM-768/1024 (1024 preferred, ISM-1995) and ML-DSA-65/87 (87 preferred, ISM-1991,
    hedged variant preferred, ISM-1992).
- **Symmetric algorithms and hashes need no hybrid.** Grover's algorithm at best halves effective
  strength, so AES-256 and SHA-384 keep at least 128 bits. ISM-1917 keeps AES-256 and SHA-384/512
  for products used after 2030.
- **Known limitation O1.** WebAuthn passkeys and keys in the Secure Enclave or TPM are
  ECDSA-only today. These factors are conventional only until the platforms support PQC.
  - **Mitigation:** everything Gangway controls is hybrid. T1 device proofs also carry an
    ML-DSA-87 signature from a software-held key.
  - **Tracking:** O1 stays open until the platforms offer PQC, which will then be added as hybrid
    scheme entries.

## 5. Forms from one definition

### 5.1 The definition

A form is Capstan data: a name and a list of fields, built by library functions. The first version
needs no new syntax:

```
Form sign_up_form() {
    return form("sign_up", [
        email_field("email", "E-mail address", required()),
        submit("Create account")]);
}
```

- **Field kinds:** text (bounded length), e-mail, integer (range),
  choice (closed list), checkbox, and one-time code.
- **No hidden fields:** the CSRF token is the only hidden field, and the renderer adds it.
- **Validation:** `validate(form, Tainted input)` gives either a typed result or per-field errors.
  - Text fields stay `Tainted` until a validator for that field accepts them.
  - Password and code fields become `Secret` directly. This needs a builtin to move `Tainted`
    input into a `Secret` without exposing it (prerequisite P2).
  - Validation is the only path from input to typed values. Web and GUI submissions both go
    through it.

### 5.2 Web rendering

- **Escaping:** the renderer produces `Html` only through `escape_html`, so labels, values and
  errors cannot inject markup (CWE-79).
- **Markup:** each field has a `<label for>`, `autocomplete` values (`username`,
  `current-password`, `new-password`, `one-time-code`), `method="post"` and the CSRF token.
- **Hints only:** client-side attributes (`required`, `maxlength`) are hints. Server-side
  validation is authoritative.
- **Errors:** pages re-render with the errors and the entered non-secret values. Password fields
  are never echoed back.
- **Response headers:**
  - `Content-Security-Policy: default-src 'self'; form-action 'self'; frame-ancestors 'none'`,
    with no inline script;
  - `Cache-Control: no-store` on forms with secrets;
  - `Referrer-Policy: same-origin`.
- **Redirects:** the redirect after sign-in accepts only same-origin relative paths, preventing open
  redirects (CWE-601).

### 5.3 Shroud rendering

The same `Form` renders as a Shroud `View`:

- **Fields:** text fields. There is no password field (Amendment 3).
- **Labels and errors:** labels are tied to fields in the accessibility tree, and errors are
  announced.
- **Keyboard:** focus follows the definition's order, and Enter submits.
- **Validation:** submitting calls the same `validate` function.
- **Where the data goes:** two deployments, decided per app (Q5):
  - **Local app:** an in-process Gangway with a local Bosun store. There are no cookies, so CSRF
    does not apply. The session is an in-memory `Secret`.
  - **Remote client:** talks to a Gangway server over HTTPS. It uses a bearer session token held
    as `Secret`, never written to disk unencrypted. This needs an HTTPS client (prerequisite).

## 6. Anchor one-click app

Anchor belongs to the Codex Anchor session. This section states **what the click must produce**;
how Anchor presents it is Anchor's design.

**Decision D1 (David, 2 December):** the first template is **GUI-only**: a Shroud window with a
local, in-process Gangway and store, needing no HTTP. The web version follows once Topsail's HTTP
server exists (A5). The list below is the full target; the first template delivers the Shroud
window, the in-process store, recovery through the development outbox, and the generated tests that
do not need HTTP.

One click ("New app with accounts") produces a project that builds and runs with no further steps:

- **Source:** `main.cap`, the form definitions, the policies, a store configuration (Bosun's
  Locker, or the in-memory store until Bosun is durable) and a `server_key` generated into a local
  secrets file outside the source tree.
- **Pages:**
  - sign-up, with compulsory TOTP enrolment by QR code and recovery codes shown once;
  - sign-in (password, then code);
  - sign-out;
  - recovery (with the development outbox visible in Anchor);
  - an account page: change password and e-mail, manage factors, list and revoke sessions, delete
    account.
- **A Shroud window** with the same sign-in and account forms.
- **Generated tests,** including negative tests:
  - a missing or wrong CSRF token is rejected;
  - unknown and wrong-password responses are the same;
  - throttling engages;
  - a revoked session is refused;
  - no session is issued after the password step alone, and a TOTP code cannot be reused;
  - recovery cannot complete without two proofs;
  - a `needs_rehash` upgrade happens on sign-in;
  - Bosun refuses an unsalted import (section 7).
- **Run:** Anchor starts the development server on loopback only, and the window. Production use
  requires TLS, terminated by Topsail when it exists or by a reverse proxy, which the template
  documents.
- **Security choices listed in Anchor:** session lifetimes, password length, the throttling limits
  and the mail transport, each with its default and what changing it means. This is what
  `docs/ANCHOR.md` asks templates to show.

## 7. Bosun's Locker: no password database without salts

> **Withdrawn, 28 December 2026** (§12, Amendment 3): Capstan has no passwords, so there is no
> password column. The text below is kept as a record.

### 7.1 The `PasswordHash` column type

- **A dedicated type.** A password column is declared with type `PasswordHash`; it is not a string
  column.
- **Valid values:** a value is valid only if it parses as a password record **under the current
  password scheme table** (#754):
  - `cap1$<scheme>$<salt>$<key>`;
  - `<scheme>` exactly equal to an entry in the table (any accepted entry, including older ones
    that report `needs_rehash`, so users are not locked out). **Restore** also accepts entries
    retired from the table (D2);
  - a salt of exactly 16 bytes (32 lower-case hex digits);
  - a key of the length the scheme defines, in canonical lower-case hex.
- **One parser.** Validation uses the same parser as `verify_password`, called from Capstan, so
  Bosun and the runtimes cannot disagree about what is valid. If they must be separate
  implementations, a differential test keeps them equal.
- **No value operations:** values cannot be compared, ordered, indexed, searched with `LIKE`,
  grouped, or returned as text by a general query. Only the authentication library's store adapter
  can read them, through a capability-scoped handle (BOSUN-4).
- **No logging:** values never appear in Bosun's logs, error messages, query plans or audit
  entries.

### 7.2 What is rejected, and where

Every path that writes a `PasswordHash` checks it, all or nothing:

- insert and update;
- bulk import (CSV, JSON or any loader);
- restore from backup;
- schema migration, including converting an existing column to `PasswordHash`, where every row is
  checked and one failure aborts the whole migration;
- replication apply, when BOSUN-5 exists.

The following are rejected:

| Input | Why |
|---|---|
| Bare hex of 32, 40, 64 or 128 digits (unsalted MD5, SHA-1, SHA-256, SHA-512) | Fast and unsalted (CWE-759, CWE-916) |
| `cap1$sha256$…` | An integrity hash, not a password record |
| A PBKDF2 record with no salt, an empty salt, or a salt that is not exactly 16 bytes | Missing or short salt (CWE-759, CWE-760) |
| A scheme or cost not in the table, including a lower cost or a non-canonical cost (`02000`). A retired scheme is rejected on insert, update and import, but accepted on restore (D2) | The table is the only authority (#754) |
| Upper-case or malformed hex, or extra or missing fields | Not canonical |
| Other formats (`$1$`, `$2b$`, `$argon2id$`, `{SSHA}` and so on) | Not in the table; they can only come in through re-enrolment (7.3) |

**The error** names the column, the row or record number and the reason. It points to
re-enrolment and never echoes the value, which is a credential:

```
BOSUN-E-PWHASH: column users.password, record 1042: not a salted password record from the
scheme table (salt missing). Legacy password hashes can enter only through re-enrolment.
```

**Restore of retired schemes (decision D2, David, 2 December).** A restore keeps records whose
scheme has been retired from the table and marks them `needs_rehash`. Users can still sign in, and
are upgraded to the newest scheme at sign-in. The salt rule is unchanged: unsalted, fast-hash or
short-salt records are rejected on restore as everywhere else.

- **A retired-schemes list.** For this to work, the scheme table needs a list of retired entries
  that are still salted and slow. They are accepted only for verification followed by an immediate
  re-hash, and never for new hashes.
- **This changes #754's rule** that a retired entry's records stop verifying. It is a handoff to
  Worker 3, and a point for the native-path lead's review.
- **Rejected entries.** An entry that is unsalted or below the cost floor can never enter the
  retired list.

**No override:** there is no flag, pragma or administrator option that turns the check off.

### 7.3 Re-enrolment: the only way in for legacy data

- **Import into quarantine:** a legacy import loads the old values into a quarantine table of type
  `LegacyCredential`, never into a `PasswordHash` column. `LegacyCredential` values cannot be
  verified, compared or read back. The import marks each account `must-reset`.
- **Proving control:** the user proves control of the account through recovery (4.6) and sets a
  new password, which is hashed under the newest scheme. The legacy value is then deleted.
- **Expiry:** the quarantine expires after a configured period (default 90 days), after which the
  remaining legacy values are deleted.
- **Rejected alternatives:**
  - wrapping legacy hashes (for example PBKDF2 over a stored MD5);
  - verifying legacy hashes at sign-in.

  Both would make an unsalted or fast-hash value a working credential inside Bosun. David's rule
  excludes that.

### 7.4 Where this lands in `lib/bosun/`

`lib/bosun/storage.cap` today is a bounded in-memory byte store (BL1) with no schema or columns.
The requirement therefore lands in two steps:

1. **Now:** `lib/bosun/password_column.cap`, a validator (`password_hash_valid(bytes)` giving the
   reason on failure), used by Gangway's store adapter and by every Bosun write and import path as
   it is built. It comes with positive vectors from all three runtimes and the negative corpus
   above.
2. **With BOSUN-3 and BOSUN-4:** `PasswordHash` becomes a schema column type. The check runs in the
   storage layer, below the query engine, so no path can bypass it.

`PLATFORM-PROGRAMME.md` gains this requirement under BOSUN-4 and an acceptance gate, **B4-P**
(added in the same PR as this RFC).

## 8. Threat model

| Threat | Defence |
|---|---|
| Online guessing, credential stuffing | Mandatory MFA (4.7): a correct password alone gives no session; 4.5 rate limits; breached-password list |
| Second-factor guessing | Separate factor limits; pending token voided after 5 failures; TOTP replay rejected |
| Real-time phishing of a password and TOTP code | Passkeys (A9) are origin-bound; TOTP is not, so it is stated as phishable |
| Recovery used to bypass MFA | Recovery needs two independent proofs (4.6); no support override; audited |
| Stolen or cloned trusted-device key | Needs the password as well; T1 keys are non-exportable; expiry, rotation and revocation; sensitive actions need the full factor | A T2 key copied by malware running as the user, plus a phished password, gives a session until it is revoked |
| A path that issues a session after the password alone | `issue_session` needs both proofs; acceptance test (4.3) |
| Theft of the database | Salted PBKDF2 at the table's cost; Bosun refuses weaker records (7); session and recovery tokens stored only as hashes |
| Theft of a backup or an import file | The same; restore rejects weak records |
| Session fixation or hijacking | No promotion of pre-authentication ids; rotation; a non-exportable session key that signs every request, with no bearer token or cookie to steal (§4.2); server-side expiry and revocation |
| CSRF | SameSite, Origin check, synchroniser token (4.4) |
| XSS | `Html` type, CSP with no inline script and Trusted Types; the Tier 1 session key is non-extractable, so script can use it only while the page is open and never export it |
| User enumeration | 4.5; dummy verification; uniform recovery and sign-up responses; keyed identifier hash in failure logs |
| Timing side channels on comparison | `secret_eq`, constant-time key comparison (#754) |
| DoS through costly hashing | Rate limit before PBKDF2; concurrency cap; 1,024-byte password bound |
| Lockout DoS against a victim | Backoff only; no permanent lockout |
| Open redirect after sign-in | Same-origin relative paths only |
| Leaks through logs | `Secret` cannot be printed; audit fields exclude secrets; `escape_log` |
| An insider importing weak hashes | No override (7.2) |
| Clickjacking | `frame-ancestors 'none'` |

**Out of scope:**
- a compromised host or runtime;
- TLS configuration of a reverse proxy;
- compromise of the user's e-mail account (MFA reduces this);
- microarchitectural side channels beyond constant-time comparison;
- application-specific authorisation mistakes outside Gangway's policies.

## 9. Prerequisites

| Id | Needed | Owner (proposed) |
|---|---|---|
| P1 | #754 merged (scheme tables, 16-byte salts) | Worker 3 (runtime) |
| P2 | A builtin for CSPRNG bytes as `Secret` (`random_secret(n)`), and one moving `Tainted` input into `Secret` | Native-path lead (checker) with Worker 3 (both runtimes) |
| P3 | Wall-clock time for programs (expiry, audit) | Native-path lead and Worker 3 |
| P4 | A minimal HTTP/1.1 server with strict parsing (TOPSAIL-0 and 1) | Coordinating session (D11) |
| P5 | HMAC-SHA-256 TOTP, AES-256-GCM (TOTP secrets at rest), a QR encoder, ECDSA P-256 and P-384, and ML-DSA-87 (hybrid device trust; ML-KEM-1024 when key agreement is needed): **blockers at A1**, because MFA is required. Later: ECDSA P-256 and CBOR (WebAuthn, A9) | Worker 3; QR encoder with Worker 4 |
| P6 | Mail submission (development outbox first) | Worker 3 |
| P7 | Durable Bosun storage with schemas (BOSUN-1 to 4). Until then, the in-memory store plus the validator | Coordinating session (D11) |

## 10. Staged plan

| Stage | Work | Lane | Gate |
|---|---|---|---|
| A0 | This RFC approved | David; Worker 6 | David's approval |
| A1 | P1, P2 (random bytes as `Secret`), P3 (wall-clock time), and P5's MFA blockers: AES-256-GCM, QR encoder, ECDSA P-256/P-384, ML-DSA-87 | Worker 3; native-path lead; Worker 4 (QR) | Checker tests for the new builtins; both runtimes agree; RFC 2104, RFC 6238 and AEAD vectors |
| A2 | `lib/bosun/password_column.cap` and the B4-P vectors | Coordinating session (D11), with Worker 3 | B4-P negative corpus passes |
| A3 | Form definitions, validation, HTML renderer | Worker 3 | XSS and validation negative tests |
| A3s | Shroud form renderer | Worker 4 (Shroud) | Accessibility tree and secure-field tests |
| A4 | Gangway core: accounts, sessions, policies, CSRF, rate limits, audit, in-memory store, **TOTP, recovery codes and trusted devices (T2)** (MFA is required from the first release) | Worker 3; native-path lead for any policy-model change | Section 8 tests for each threat; the "no session after the password alone" acceptance test; RFC 6238 vectors; TOTP replay test |
| A5 | HTTP server (P4) and web wiring | Coordinating session (D11) | TOPSAIL T0 and T1 |
| A6 | Recovery and development outbox (P6), with N3's time delay: notices to every device and to e-mail, and a one-tap cancel | Worker 3 | Single-use, expiry and enumeration tests; recovery cannot finish before the delay; a cancel from any device stops it; no support override |
| A7 | Anchor one-click template, GUI-only first (D1) | Codex (Anchor) | A fresh project builds, runs and passes its generated tests |
| A9 | WebAuthn and passkeys, ES256, UV required (needs P-256 and CBOR); conventional only (O1). Implemented in Shackle (SHACKLE-FIDO-RFC), which Gangway calls | Shackle (Worker 4, SHACKLE D5) | Conformance vectors; origin and RP ID negative tests |
| A10 | N1: passkey plus trusted device as the default path; TOTP-SHA-256 offered only through "use another method" | Worker 3; Worker 4 (Shroud flow) | The common path has at most 2 user actions (asserted in CI); scripted usability round against §1a targets |
| A11 | N3b: threshold recovery from approved key wrapping only (for each qualifying k-subset, the secret wrapped in turn under every member's key: hybrid ECDH P-384 plus ML-KEM-1024 sealing, AES-256 key wrap; no Shamir sharing; matches the Schooner identity RFC §6) | Worker 3 | Any k factors recover; any k−1 recover nothing; a tampered wrapped copy is detected; hybrid sealing and key-wrap vectors |
| A12 | N4: aPAKE, gated. Until then, path 2 (passkey-first) and path 3 (client-side PBKDF2-SHA-512 pre-hash) | Worker 3; Worker 2 (proofs) to assess candidate constructions | The approved-primitive inventory test; the server never receives the raw password (test double); gate review when an approved hybrid construction exists |
| A13 | N5 and N6: checker rules for impossible states (session only from two proofs, single-use linear proofs, no plaintext out of `Secret`, no unsalted record type) and defaults that cannot be loosened | Native-path lead (checker); Worker 3 (library) | Negative compile tests for each impossible state; a test that every tunable default rejects looser values |
| A14 | N7 and §4.2 as amended: cookieless sessions, a session key per sign-in and a `Gangway-Proof` signature on every request (Tier 1 service worker, Tier 2 Mainmast); step-up on a risk signal | Worker 3; the Mainmast lane for Tier 2 | A request without a valid proof, a replayed proof or a proof from another key is rejected; no response sets an authentication cookie; the Tier 1 prototype questions of §4.2 answered in three browsers; no prompt on the clean path (CI action count) |
| A16 | §3b impossible-mistake rules: checker rules C1–C14; reject tests for every (a) row; no-bypass tests and a pinned public API surface for every (b) row; Anchor's generated negative tests for application policies | **Native-path lead** (C1–C14 in the checker); Worker 3 (library no-bypass tests and the API pin); Codex (Anchor generated tests); Worker 6 (keeping the inventory current) | Every row of §3b has a passing reject or no-bypass test; a new public symbol in `lib/gangway`, forms or the vault fails CI until reviewed |
| A15 | §1a usability programme: harness, scripts, baseline comparison | Worker 4 (Shroud), with Worker 6 for reporting | Published rounds meeting every §1a target before a release claims them |
| — | Documentation at each stage (SPEC, STATUS, this RFC's status) | Worker 6 | Docs train |

A2, A3 and A3s can proceed in parallel after A1. A4 needs A1 and can use the in-memory store
before Bosun is durable. A5 is the main blocker for the web half. A7 needs A4 only, because the
first template is GUI-only (D1). The web template needs A5.

## 11. Open questions for David

- **Q1.** Can policies call a capability-holding session store, or must the policy model be
  extended? (Native-path lead.)
- **Q2.** Should "only `POST` changes state" be enforced by the checker, or by the router alone?
- **Q3.** Should the local part of an e-mail address be compared case-insensitively? (The default
  proposed is yes, for sign-in only.)
- **Q4.** Which breached-password list ships with the library, how large is it, and how is it
  updated?
- **Q5.** Should the first Shroud deployment be local only, or also a remote client?
- **Q7.** Final names: "Gangway" for the authentication library (working name, D3), and
  `lib/forms/` or `lib/gangway/forms` for forms.
- **Q14.** The length of the recovery delay (N3): 72 hours is proposed.
- **Q15.** Continuous session checks (N7): which risk signals may be used, what is logged, and how
  long it is kept.
- **Q17 (answered by David, 8 December 2026).** Replace PBKDF2 by going passwordless, and remove HKDF and standalone HMAC too: see §12 Amendment 2 and CRYPTOGRAPHIC-ADMISSIBILITY §1.2.
- **O1 (open item, tracked).** Post-quantum support in WebAuthn and in Secure Enclave or TPM keys
  (§4.9).

### Decisions (David, 2 December 2026)

- **D1 (was Q8).** The first Anchor template is GUI-only: a Shroud window and a local store. The web
  version follows once Topsail's HTTP server exists.
- **D2 (was Q9).** A restore keeps records whose scheme has been retired, marked `needs_rehash`, so
  users can sign in and are upgraded at sign-in. Unsalted and fast-hash records are rejected
  regardless (§7.2).
- **D3 (part of Q7).** "Gangway" stays as the working name, pending David's final word.
- **D4.** MFA is required for every account. It is not a roadmap item and not opt-in, and there is
  no setting to turn it off. Recovery never bypasses it, and the library enforces it by construction
  (§4.3, §4.6, §4.7).
- **D5 (was Q10).** Trusted devices are allowed as a possession factor, and Gangway provides the
  verification function so applications never write their own. A device proof replaces the second
  factor, never the password, and never for sensitive actions (§4.7a).
- **D6 (was Q12).** Both device tiers ship. T1 (hardware) is the default whenever it is available;
  T2 is the fallback, with its 30-day cap.
- **D7 (was Q13).** The expiry bounds stay as drafted.
- **D8 (was Q11).** Passkey-only sign-in is allowed, only with user verification required, so it
  remains two factors.
- **D9.** No SHA-1 anywhere: TOTP uses HMAC-SHA-256. Breach checking (Q4's list aside) uses only a
  SHA-256-based design, as in VAULT-RFC §4.6.
- **D10.** Only algorithms approved by NIST and/or ASD, and hybrid (conventional plus PQC) by
  default for every asymmetric operation until the conventional one is deprecated (§4.9).
- **D12.** The design principle and usability targets of §1a: security beyond NIST SP 800-63B-4
  AAL2/AAL3 and OWASP ASVS 5.0 L3, and usability better than that baseline, measured.
- **D13 (was Q16).** All the novel mechanisms N1–N7 are approved, still bound by D9 and D10. N4
  (OPAQUE) is gated on a conformant construction (§3a).
- **D14.** "Any area that a programmer could make a security mistake should be impossible." It
  is the governing principle for Gangway, forms, windows and the vault. The misuse inventory is in
  §3b and VAULT-RFC §1c; the residual risk is stated there.
- **D11 (was Q6).** The coordinating Claude session owns Topsail (P4) and Bosun's Locker (P7).

## 12. Amendments

### Amendment 1 (7 December 2026): cookieless sessions, key-wrap recovery, Shackle

Recorded by the docs lane from requests on #25. Each change follows a decision of David's; the
sections named are edited in place, and this list is the record of what changed.

- **Cookieless sessions (MM-D1, 3 December; MAINMAST-BROWSER-RFC).** §4.2: the session is a
  non-exportable key pair bound to the sign-in through the passkey challenge, and every request
  carries a `Gangway-Proof` signature (Tier 1 through a service worker, Tier 2 in Mainmast). No
  authentication cookie exists. §4.4: CSRF is prevented by construction; the synchroniser token and
  the reliance on `SameSite` are removed, and the `Origin`/`Sec-Fetch-Site` check and
  `frame-ancestors 'none'` stay as defence in depth. N7 and A14: per-request signatures replace
  periodic silent re-signing; Q15 (risk signals) is unchanged. §3b: the cookie-flags row becomes
  "No authentication cookie", and CWE-352 is prevented by construction. The §8 threat-model rows
  follow.
- **Recovery by approved key wrapping (4 December; Schooner identity RFC §6).** N3b and A11: the
  k-of-n threshold is built only from approved key wrapping, not Shamir sharing. The number of
  stored copies grows as C(n,k), so n stays small.
- **Shackle owns WebAuthn (SHACKLE-FIDO-RFC D5, 2 December).** A9 is implemented in Shackle, which
  Gangway calls; Shackle's misuse rows (its §6) are part of §3b. VAULT-RFC P6 and V2 point to
  Shackle for `hmac-secret`.
- **Crypto module name.** The module the earlier text calls the runtime's reviewed primitives is
  now Seachest (`lib/seachest/`, SEACHEST-CRYPTO-MODULE.md); Lazarette remains the vault's name.
- **CWE-916 gaps (#755)** are recorded under §3b.
- **Algorithms.** D10's "NIST and/or ASD" has since been narrowed to ASD-Approved Cryptographic
  Algorithms only (David, 4 December; CRYPTOGRAPHIC-ADMISSIBILITY.md, MAINMAST-BROWSER-RFC,
  RFC-schooner-identity). §4.9 is read under that rule. One row conflicts with it: password
  storage uses PBKDF2, which §4.9 records as not listed in the AACA and allowed only under
  "and/or". David settled it on 8 December (Q17): see Amendment 2. Nothing else in §4.9 lies
  outside the AACA in its own name, but HKDF and standalone HMAC have the same standing and are
  withdrawn too.

### Amendment 2 (8 December 2026): passwordless; no PBKDF2, HKDF or standalone HMAC

David's decisions of 8 December, recorded in full in CRYPTOGRAPHIC-ADMISSIBILITY §1.2. For
Gangway they mean:

- **No passwords.** Sign-in is a passkey plus a hardware factor (path 2, now the only path).
  Password storage (`hash_password`, `verify_password`, `needs_rehash`, the `cap1$` record), the
  client-side PBKDF2 pre-hash (path 3) and the password rows of §4.1, §4.9, §8 and A12 are
  withdrawn. Recovery stays as N3b (approved key wrapping). There is no legacy password path:
  only Gangway can create an authenticated principal, so a password check an application writes
  itself grants nothing, and no password field type exists. Existing users migrate by a one-time
  enrolment token from the old system that Gangway redeems once to register a passkey
  (CRYPTOGRAPHIC-ADMISSIBILITY §1.2).
- **No TOTP.** The second factor is a passkey or a hardware key; the TOTP rows are withdrawn.
- **MACs and key derivation** inside Gangway (for example the nonce cache and token digests) use
  AES-CMAC or AES-GMAC, and the one-step SHA-384 KDF.
- **TLS 1.3 under Topsail** may still use HKDF and HMAC-SHA-2 inside its own key schedule.

The sections named above keep their first text until the Gangway owner rewrites them; this
amendment governs where they differ.

### Amendment 3 (28 December 2026): passwords removed from the code

David, 28 December: "we're not doing passwords", and Shackle is the mechanism for sign-in.
Amendment 2 withdrew passwords from the design; this one records that the code has followed.

- The builtins `hash_password`, `verify_password` and `needs_rehash` and Seachest's PBKDF2 no
  longer exist. Their names stay reserved, and using one is an error (CWE-309).
- Shroud has no password field, and `Html` refuses one.
- **§7 is withdrawn.** Bosun's Locker has no `PasswordHash` column type and no
  `lib/bosun/password_column.cap`: with no password records there is nothing for a column to hold.
  The rule it served, no password database without salts, becomes no password database. The
  `LegacyCredential` quarantine goes with it, since users move over by the one-time enrolment token
  of Amendment 2.
- `FirstFactorPassed` comes from a passkey checked by Shackle, never from a password step. Shackle's
  signature step does not accept anything yet, so no sign-in works until it does.
