# Aldis core library

`lib/aldis/` is the cryptographic core of Aldis, the secure messenger written in Capstan. It
implements P4, the hybrid handshake, following the design record in `research/aldis/`
(`SPECIFICATION.md` and `drafts/p04-p05-session-setup-and-ratchet.md`), with HOL4 models in
`research/aldis/hol4/`. P5, the ratchet, follows in a later pull request.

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
| 7 | | Only if that succeeds: `aldis_p4_accept(store, pending)` → the new store |

Bob's side is split in two so that **a session exists only once its first message
authenticates**. A forged initial message changes nothing and cannot use up a one-time prekey.
The P5 pull request composes steps 5 to 7 into one function.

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
- **Fail closed:** with the library's own `agree.cap`, the handshake refuses.
