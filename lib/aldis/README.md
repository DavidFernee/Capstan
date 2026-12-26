# Aldis core library

`lib/aldis/` is the cryptographic core of Aldis, the secure messenger written in Capstan. It
implements P4, the hybrid handshake, and P5, the ratchet, following the design record in
`research/aldis/` (`SPECIFICATION.md` and `drafts/p04-p05-session-setup-and-ratchet.md`), with
HOL4 models in `research/aldis/hol4/`.

It is a pure library. There is no networking, no storage and no clock: every function maps state
and bytes to new state and bytes, the caller supplies the current time, and every failure is an
`Error` carrying no partial output. All cryptography comes from Seachest's public API
(`lib/seachest/api.cap`), using only ASD-approved algorithms: P-384 ECDH and ECDSA, ML-KEM-1024,
ML-DSA-87, AES-256-GCM, and SHA-384 with HMAC-SHA-384 and HKDF-SHA-384.

## Files

| File | Contents |
| --- | --- |
| `bytes.cap` | Byte helpers and `AldisBytes`, the result type |
| `encoding.cap` | Typed encodings: tags, `aldis_enc`, and a reader that fails closed |
| `schedule.cap` | The key schedule: `aldis_p4_kdf` (HOL4 `p4_sk`), `aldis_chain_step` and `aldis_chain` (HOL4 `chain`) |
| `validate.cap` | Validation of received P-384 points and ML-KEM-1024 encapsulation keys |
| `prekeys.cap` | Identities, signed key records, the prekey store, and bundles and their encoding |
| `handshake.cap` | P4: `aldis_p4_initiate`, `aldis_p4_init_message`, `aldis_p4_receive`, `aldis_p4_accept` |
| `ratchet.cap` | P5: sessions (`aldis_session_initiate`, `aldis_session_respond`), `aldis_encrypt`, `aldis_decrypt`, the root step, headers and the late-message window |
| `agree.cap` | ECDH P-384 key agreement. It fails closed until Seachest offers it (see below) |

Build a program with the files listed explicitly; Capstan imports cannot climb to
`lib/seachest/`:

```sh
bin/capstan test --strict lib/seachest/api.cap lib/aldis/*.cap your_program.cap
```

## How P4 runs

| Step | Alice | Bob |
| --- | --- | --- |
| 1 | | `aldis_identity_new`, `aldis_prekeys_new`; publishes `aldis_bundle_from_store` |
| 2 | Checks Bob's IKsig against key transparency (caller) | |
| 3 | `aldis_p4_initiate(m, alice, bundle, now)` → SK, th = SHA-384(T), public values | |
| 4 | `aldis_p4_init_message(pub, first)`, where `first` is the first P5 message | |
| 5 | | `aldis_p4_receive(m, store, msg, now)` → SK, th, pending. The store is unchanged |
| 6 | | The caller checks Alice's IKsig (`pending.pub.alice`) against key transparency, then decrypts `pending.first` |
| 7 | | Only if that succeeds: `aldis_p4_accept(store, pending)` → the new store; the old one is spent. Otherwise `aldis_p4_reject(pending)`, which wipes what the message made |

Bob's side is split in two so that **a session exists only once its first message
authenticates**. A forged initial message changes nothing and cannot use up a one-time prekey.
`aldis_session_respond` composes steps 5 to 7, and `aldis_session_initiate` composes steps 3 and 4
with the first P5 message.

## How P5 runs

```
(Alice's session, initial message) = aldis_session_initiate(m, alice, bundle, now, plaintext)
(store', Bob's session, Alice's identity, plaintext) = aldis_session_respond(m, store, message, now, online)
(session', message)   = aldis_encrypt(m, session, plaintext, now)
(session', plaintext) = aldis_decrypt(m, session, message, now, online)
```

`now` is wall-clock time, used for the 24-hour epoch rule. `online` counts seconds the device
has been online, used for the late-message window. The library has no clock, so the caller
supplies both.

On `Error` the session passed in is unchanged (P5.8). On `Ok` the returned session replaces it: the
one passed in is marked spent, and any later use of it is refused by name ("P5: this session has
been replaced by a newer one"). The same holds for the prekey store in `aldis_session_respond` and `aldis_p4_accept`: a store that was
replaced does not list the message that was accepted, and would accept it again.
When a conversation ends, `aldis_session_close(session)` wipes every key it holds.

### Where the keys are

No key of a conversation is ever in this library as bytes. SK, every root, chain, header and
message key, and every late-message key is a `SeachestSecret` handle, made and used inside
Seachest, with one usage each (`docs/seachest/GUIDE.md`, "Key schedules"). Everything that arrives
or leaves (messages, public keys, plaintexts) is `List<Tainted int>`: input stays labelled as input.

Each conversation has its own Seachest session (`aldis_p4_initiate` and `aldis_p4_receive` open it),
so it has its own allowance of 8,192 live secrets. The most a session keeps is 2,000 late-message
keys, a header key for each chain they come from, and the few it is using, so it never reaches that
allowance itself. A module handle holds 65,536 secrets: 32 are set aside for each of the 1,024
sessions it can have open, and the sessions share the rest. A conversation keeps room for its next step
set aside between steps (`ALDIS_STEP_ROOM`), and without late-message keys it needs fewer than its 32.
So when others have used all that is shared, new conversations still open and old ones go on: only
messages that arrive late from then on may be unreadable, since a conversation then stores fewer keys
for them and gives up the oldest first. It does that only once a message has authenticated.

A handshake that is refused, or rejected by the caller, closes its session again, so a flood of forged
initial messages leaves nothing behind. Accepted conversations are different: a handle has at most 1,024
sessions, and anyone can make an identity, so the caller must limit how many it accepts from people it
does not know.

| Step | Derivation |
| --- | --- |
| Root | `(RK', CK, NHK) = HKDF-SHA384(salt = RK, DH(DHs, DHr) [|| ss_pq], "Aldis-v1-P5-RK")`: 48 + 48 + 32 bytes (`aldis_root_step`) |
| Chain | `MK = HMAC(CK, 0x01 || "Aldis-v1-P5-MK")`, `CK' = HMAC(CK, 0x02 || "Aldis-v1-P5-CK")` (`aldis_chain_step`) |
| Message | AES-256 key `= HKDF-SHA384(0^48, MK, "Aldis-v1-P5-AEAD")`, 32 bytes (`aldis_message_key`) |
| Header keys | `HKA`, `NHKB` `= HKDF-SHA384(0^48, SK, "Aldis-v1-P5-HKA" / "-NHKB")`, 32 bytes each |
| KEM epoch | `ss_pq` from `seachest_kem_encapsulate_secret(ML-KEM-1024, peer key, "Aldis-v1-P5-KEM")`, 32 bytes |

Seachest adds its own suffix to every label and HMAC message above, 22 bytes that name the output's
usage, its length and its place in the call (decision A19).

A message is `enc(P5_HEADER, sealed header) || enc(P5_BODY, sealed body)`. The header is
`enc("Aldis-v1-P5") || enc(DHs) || enc(PN) || enc(N)`, followed, when a KEM epoch is open, by
`enc(target) || enc(ct) || enc(new ek)`, or, in Alice's first chain, by `enc(her ratchet ek)`.
It is sealed under the header key with associated data th. The body is sealed under the
message key with associated data `th || sealed header`.

## Key agreement: what is missing from Seachest

P4 needs ECDH P-384 in three patterns:

- **static-static:** `DH1 = DH(IKdh_A, SPK_B)`;
- **one ephemeral against three keys:** `DH2`, `DH3` and `DH4` all use `EK_A`;
- **ephemeral-ephemeral:** P5's ratchet step `DH(DHs, DHr)`.

Seachest offers ECDH only in KEM form. `seachest_kem_encapsulate` makes and wipes its own
ephemeral key on every call. `seachest_kem_decapsulate` against a peer's public key computes
ECDH, but it binds `own_pub || peer_pub` into its derivation, which is not symmetric, so the two
sides get different bytes. None of the three patterns can therefore be expressed, and Seachest
deliberately never releases a raw shared secret.

The Seachest lane has been asked on #25 for `seachest_key_agree(m, own, peer_public, info,
length)`. It would compute ECDH between a held key and a validated peer public key, then HKDF-SHA-384
with both public keys bound in canonical order. Until it exists:

- `aldis_agree` in `agree.cap` returns `ALDIS_AGREE_MISSING`, so every handshake refuses.
  `tests/aldis/p4_fail_closed.cap` checks this.
- The other tests link `tests/aldis/agree_double.cap` in its place. **It is a test double, not
  cryptography:** it hashes the two *public* keys, so anyone can compute it. It has exactly the
  property the state machines rely on, the HOL4 models' `dh y (pub x) = dh x (pub y)`. Everything
  else in those tests is real Seachest cryptography. The double lives only under `tests/`.

Wiring the service in will be a one-function change to `agree.cap`.

## Decisions on points the specification leaves open

These are this library's readings. The Aldis specification's owner should confirm them or amend the
specification.

- **A1. Elliptic-curve inputs to SK.** The specification writes the raw shared secrets,
  `DH1 || DH2 || DH3 || DH4 || ss`. Seachest never gives out a raw secret, so each `DH_i` here is
  the 48-byte output of `aldis_agree`: HKDF-SHA-384 over that secret, with its own label
  `Aldis-v1-P4-DH1` to `-DH4` (decision A5). In the HOL4 model `dh` is abstract, so `p4_sk` keeps
  its shape with `dh` read as "KDF of the ECDH secret". The DDH-based reductions need that KDF to
  be modelled. This is the one change to the formula itself.
- **A2. The ML-KEM input `ss`.** `ss` is the 32 bytes `seachest_kem_encapsulate` derives:
  HKDF-SHA-384 over ML-KEM's shared secret K, with the encapsulation key, the ciphertext and the
  label `Aldis-v1-P4-KEM` bound in. Seachest does not release K itself. Binding the key and the
  ciphertext again is harmless, and T binds them anyway.
- **A3. No one-time prekey.** When the bundle had no OPK, `DH4` is left out of the input to HKDF,
  as in PQXDH. T records the absence explicitly with the `ABSENT` tag in both the key position and
  the key-id position, and each `DH_i` has a fixed length, so the shorter input cannot be confused
  with another.
- **A4. What T contains.** T is
  `enc("Aldis-v1-P4") || IK_A || IK_B || enc(SPK) || enc(OPK) or ABSENT || enc(PQ) || enc(EK) || enc(ct) || key ids`.
  - Each `IK` is the three identity public keys (IKsig, IKdh, IKkem).
  - `PQ` carries the PQOPK or PQLR tag, so the same key presented in the other role changes T.
  - The key ids are those of Alice's IKdh and IKkem, Bob's IKdh and IKkem, and the SPK, OPK and
    PQ used, each under its own role's tag.
  - Signatures and expiry times are checked but not put in T. An ECDSA signature can be altered
    without the private key, so including it would only let a relay make the two sides disagree.
  - T follows the order the specification writes. HOL4's `p4_tr` tuple puts the ephemeral before
    the KEM key. Both are injective encodings of the same values, so the order makes no difference
    to the model.
- **A5. Labels.** Every derivation has its own `Aldis-v1-` label: `-P4` (T and the initial
  message), `-P4-SK`, `-P4-DH1` to `-P4-DH4`, `-P4-KEM`, `-P4-prekey` (signed records, also used
  as Seachest's signature context), `-P5-MK` and `-P5-CK` (the chain), and `-key-check`
  (validation, discarded).
- **A6. Alice's identity in the initial message.** The specification says Alice sends her
  "identity key ids". A pure library has no directory to look them up in, so the initial message
  carries her published identity: IKsig and the signed IKdh and IKkem records. Bob verifies the
  records under her IKsig. Checking IKsig against key transparency (P3) is the caller's job, for
  Alice's bundle and for Bob's pending session alike.
- **A7. Signed records.** Each record signs `enc(label) || enc(owner fingerprint) || enc(key id) ||
  enc(expiry) || enc(role tag, key)`. The owner fingerprint is SHA-384 of the encoded IKsig public
  key. Identity keys (IKdh, IKkem) are signed in the same way, with an id and an expiry. A record
  is valid only while `expiry > now`. Alice checks every record in the bundle, and Bob checks
  Alice's identity records. Bob does not check the expiry of his own prekeys, because retiring
  them is done by rotation.
- **A8. Replay under PQLR.** The specification records SHA-384(EK_A || ct). This library hashes
  the typed encodings, `SHA-384(enc(EK) || enc(ct))`, which carry the same information.
- **A9. "The first P5 message encrypted under SK."** This library reads it as the first message
  of a ratchet initialised from SK (RK = SK), with SHA-384(T) in its associated data, as the P5
  section describes. P4 carries that message as opaque bytes.
- **A10. Validating received keys.** Seachest has no separate validation call, but its
  encapsulation fully validates the public key first: SP 800-56A's full check for a P-384 point,
  and FIPS 203's input check for an ML-KEM key. Every received key is checked by encapsulating
  to it once and discarding the result (`validate.cap`).
- **A11. Bundle layout.** A bundle on the wire is identity, SPK, OPK or `ABSENT`, then exactly
  one ML-KEM record (PQOPK or PQLR). A bundle without it, or with any other key in that position,
  is refused when decoded.

- **A12. Nonces.** The specification derives a 12-byte nonce from MK, so that nonces are never
  random. Seachest never lets a caller choose a GCM IV: it draws a random 96-bit IV for every
  seal. So MK yields only the AES key, and each key seals exactly one message, which makes
  P5.7 (no key and nonce pair used twice) hold for each key on its own. The specification's
  "nonces derived from state, never random" should be amended, or Seachest asked for a
  deterministic single-use-key seal. A seal under an imported key also reports `approved = false`
  (`docs/seachest/GUIDE.md`). That is true of every key derived from shared state, so the library
  does not gate on it.
- **A13. Header encryption.** Following the Double Ratchet's header-encryption variant, each root
  step also yields the next header key, NHK, as 32 bytes of AES-256 key. The initial keys HKA
  (Alice's first sending chain) and NHKB (Bob's first) come from SK. The specification's
  "SHA-384(T) followed by the encoded header" is read as `th || the sealed header` for the body.
  The header itself is sealed with associated data th.
- **A14. When the sending step happens.** The textbook Double Ratchet does both root steps when a
  new peer key arrives. Here the receiving step happens then, and the sending step (a fresh DHs)
  waits until the next send. That makes the epoch rule, "at the first change of speaker", a
  decision made at sending time. The keys are the same as in the textbook; only when they are
  computed changes.
- **A15. KEM epochs.**
  - An epoch opens at a sending step when Bob's first reply is due (always, to Alice's IKkem), or
    when 50 messages, sent and received, have passed since the last epoch, or 24 hours.
  - The header names the key it encapsulated to by SHA-384 of its typed encoding, and carries the
    ciphertext and the sender's new ratchet encapsulation key.
  - The epoch fields go in **every** message of that sending chain, so the epoch survives the loss
    or reordering of the chain's first message. Each such message is about 3.2 KB larger.
  - The receiver keeps its previous KEM private key until the peer is seen to use the current one.
  - Alice's first chain announces her first ratchet encapsulation key in every message, until Bob
    answers.
- **A16. Bob's first reply.** It must open an epoch to Alice's IKkem. Until it has, Alice refuses
  any new chain that does not (P5.6).
- **A17. Keys a session does not own.** Bob's initial DHs is his SPK, which other sessions share,
  and Alice's IKkem is her identity key. The ratchet stops using them, but never zeroises them.
  Every key pair the ratchet generates is zeroised when it is replaced.
- **A18. Late messages.**
  - At most 1,000 keys are skipped in one chain; a larger gap is refused.
  - At most 2,000 are kept per session; the oldest is erased first.
  - Each key is kept for a window of online time: 30 days by default, or up to 180 days through
    `aldis_session_set_window` (field mode). Working out the window from a return date is the
    caller's job, as is ending field mode.
  - Expired keys are erased on each successful receive and by `aldis_session_expire`, never by a
    rejected message (P5.8).
- **A19. Seachest's suffix.** The specification writes plain HKDF and HMAC. Seachest's handle
  services append `"Seachest secret v1" || usage || length || index` to the info or the message, so
  that two derivations which differ in what the key is for can never give the same bytes. The
  specification's formulas hold with each label read as "label with that suffix"; the HOL4 models,
  where the labels are abstract distinct constants, are unchanged. An implementation that is to talk
  to this one must add the same suffix.
- **A20. A full allowance.** A step has room set aside for the secrets it makes, so it is not refused
  for lack of room. When there is none left to store keys for late messages, a conversation stores fewer
  and gives up the oldest first, as it does past 2,000 (P5.7); it does so only once a message has
  authenticated. If Seachest refuses a secret all the same, the operation fails with nothing changed.

## Tests

`python3 -I tests/aldis/check.py` (also run by `tests/run.sh`):

- **Known answers:** the typed encoding, both forms of `aldis_p4_kdf`, the chain step and
  `chain 3`, SHA-384 of two transcripts, and a signed record's message. `check.py` recomputes each
  one with its own Python model, using hashlib and hmac, never Seachest.
- **The handshake:**
  - round trips with and without an OPK, and under PQOPK and under PQLR;
  - deletion of the keys used, only on acceptance;
  - replay rejection;
  - forgeries (a changed ciphertext, a changed first message) that burn nothing;
  - every public value changing T;
  - a first message moved between two sessions from the same prekeys failing to open;
  - refusal of malformed, tampered, truncated, padded, expired, unknown-key, wrong-role,
    other-owner and invalid-key inputs;
  - no session without an ML-KEM contribution.
- **The ratchet:**
  - a conversation;
  - Bob's first reply opening an epoch to Alice's IKkem, and Alice refusing one that does not;
  - epochs after 50 messages and after 24 hours, and an epoch that survives losing its first
    message;
  - out-of-order delivery within and across chains;
  - replay, tampering and splicing between sessions all refused with the state unchanged;
  - nothing derived from an unset root, chain or message key;
  - the 1,000-key gap and the 2,000-key store;
  - the late-message window and field mode;
  - Bob's SPK still usable by other contacts after his first ratchet step;
  - a replaced session refused by name;
  - a conversation that fills its allowance refused by name, with no other conversation affected.
  P5 has its own known answers: the root step with and without an epoch, the message and header
  keys, the KEM target, and a header encoding.
- **Fail closed:** with the library's own `agree.cap`, the handshake refuses.
