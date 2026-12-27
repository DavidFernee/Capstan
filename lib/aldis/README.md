# Aldis core library

`lib/aldis/` is the cryptographic core of Aldis, the secure messenger written in Capstan. It
implements P1's invitations, the only way anybody can reach a device, P4, the hybrid handshake, P5, the ratchet, and P8, calls between two people, following the design record in
`research/aldis/` (`SPECIFICATION.md` and `drafts/p04-p05-session-setup-and-ratchet.md`,
`drafts/p02-p08-device-linking-and-calls.md`), with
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
| `contact_state.cap` | P1: the life of an invitation, proved down to machine code ([ALDIS-CONTACT.md](../../docs/architecture/ALDIS-CONTACT.md)) |
| `invitation.cap` | P1: invitations, their codes and parcels, and the admission P4 needs |
| `contacts.cap` | P1, for apps: `aldis_contacts_invite`, `aldis_contacts_join`, `aldis_contacts_receive` |
| `handshake.cap` | P4: `aldis_p4_initiate`, `aldis_p4_init_message`, `aldis_p4_receive`, `aldis_p4_accept` |
| `ratchet.cap` | P5: sessions (`aldis_session_initiate`, `aldis_session_respond`), `aldis_encrypt`, `aldis_decrypt`, the root step, headers and the late-message window |
| `agree.cap` | ECDH P-384 key agreement, through Seachest |
| `call_state.cap` | P8: the call state machine, proved down to machine code |
| `call.cap` | P8: placing, answering and ending a call, its keys, and sealing its media |

Build a program with the files listed explicitly; Capstan imports cannot climb to
`lib/seachest/`:

```sh
bin/capstan test --strict lib/seachest/api.cap lib/aldis/*.cap your_program.cap
```

## How people meet

```
(invitation, code, parcel) = aldis_contacts_invite(contacts, now, lasts)        Bob; code goes to one person
(Alice's session, knock)   = aldis_contacts_join(m, alice, invited, parcel, now, plaintext)
Contact(Bob's session, Alice's identity, plaintext) = aldis_contacts_receive(contacts, knock, now, online)
```

`invited` is `aldis_invitation_read(m, code, now)`. `aldis_contacts_receive` gives `Nothing`, with no
reason, for anything that did not come under an invitation still out. An app uses these three; what
follows is what they are made of. `aldis_p4_receive` and `aldis_session_respond` take the
`AldisAdmission` that `aldis_invitation_open` makes, never bytes from the network (decision A26).

## How P4 runs

| Step | Alice | Bob |
| --- | --- | --- |
| 1 | | `aldis_identity_new`, `aldis_prekeys_new`; seals `aldis_bundle_from_store` in an invitation's parcel |
| 2 | Checks Bob's IKsig against key transparency (caller) | |
| 3 | `aldis_p4_initiate(m, alice, bundle, now)` → SK, th = SHA-384(T), public values | |
| 4 | `aldis_p4_init_message(pub, first)`, where `first` is the first P5 message | |
| 5 | | `aldis_p4_receive(m, store, admission, now)` → SK, th, pending. The store is unchanged |
| 6 | | The caller checks Alice's IKsig (`pending.pub.alice`) against key transparency, then decrypts `pending.first` |
| 7 | | Only if that succeeds: `aldis_p4_accept(store, pending)` → the new store; the old one is spent. Otherwise `aldis_p4_reject(pending)`, which wipes what the message made |

Bob's side is split in two so that **a session exists only once its first message
authenticates**. A forged initial message changes nothing and cannot use up a one-time prekey.
`aldis_session_respond` composes steps 5 to 7, and `aldis_session_initiate` composes steps 3 and 4
with the first P5 message.

## How P5 runs

```
(Alice's session, initial message) = aldis_session_initiate(m, alice, bundle, now, plaintext)
(store', Bob's session, Alice's identity, plaintext) = aldis_session_respond(m, store, admission, now, online)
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

## Key agreement

P4 and P5 need ECDH P-384 between key pairs that are used more than once: static-static (`DH1`),
one ephemeral key against three keys (`DH2` to `DH4`), and a ratchet key against each of the peer's
(`DH(DHs, DHr)`). Seachest's KEM services cannot express these, because they make and wipe the
ephemeral key themselves. `aldis_agree` calls `seachest_key_agree_secret`, which does ECDH between a
key pair the module holds and a peer's public key, and puts the result straight through a KDF
that binds both public keys into a `Shared` secret. It validates the peer's key fully and refuses
the caller's own public key, which is what a reflected message carries.

## How P8 runs

```
caller                                        callee
aldis_call_place(m, session) -> placed, Offer
                          Offer ------------> aldis_call_ring(m, session, offer) -> ringing
                                              the user taps Accept:
                          <----------- Accept aldis_call_accept(ringing) -> call, Accept
aldis_call_answered(placed, accept) -> call
aldis_call_connected(call)                    aldis_call_connected(call)       the relay path is up
aldis_call_send_audio(call, media)  <-------> aldis_call_receive(call, packet)
aldis_call_hang_up(call) -> End ------------> aldis_call_ended(call, end)      from either side
```

Offer, Accept and End are plaintexts of the conversation's P5 messages. P5 says who sent them,
hides them from the server and accepts each once; they must never travel any other way. The app
marks which of its plaintexts are signalling (`tests/net/aldis_phone.cap` puts one byte in front),
so that a text can never be taken for an Offer.

Each stage of a call is its own opaque type, and only `call.cap` can make one. So these cannot be
written:

- **Media before the user accepts.** A ringing call holds no keys, and no function that takes
  media takes a ringing call (P8.1, P8.2).
- **Two calls from one.** A placed or ringing call is used up by its answer, whatever the answer.
- **Video with the camera off.** `aldis_call_send_video` refuses until `aldis_call_camera(call,
  true)`, and every call starts with it off (P8.8).
- **A repeated nonce.** Seachest numbers the frames and draws each sender's key id.

The state of a call changes only through `call_next` in `call_state.cap`, whose machine code is
proved to do what the model does ([ALDIS-CALL-E2E.md](../../docs/architecture/ALDIS-CALL-E2E.md)).
`call.cap` itself is tested, not proved. What the types cannot see is the tap: the app must call
`aldis_call_accept` only from the user's own action.

| Step | Derivation |
| --- | --- |
| Export key | `xk = HKDF-SHA384(0^48, SK, "Aldis-v1-P5-export")`, 48 bytes, made when the conversation starts |
| Call secrets | `dh = aldis_agree` of the two calls' fresh P-384 keys (`"Aldis-v1-P8-DH"`); `ss` from ML-KEM-1024 to the caller's fresh key (`"Aldis-v1-P8-KEM"`) |
| Media keys | `(caller's, callee's) = HKDF-SHA384(0^48, dh || ss || xk, "Aldis-v1-P8-call" || SHA-384(Offer || Accept))`, 48 bytes each |
| Media | SFrame (RFC 9605), AES_256_GCM_SHA512_128, one direction per key; metadata `enc("Aldis-v1-P8-media") || kind` |

A packet is one byte of kind (1 audio, 2 video), then the SFrame frame. Frames may be lost, late or
out of order. A frame that is changed, repeated, reflected, more than 1,024 behind the newest, or
from another call is refused and changes nothing. A frame costs 25 to 29 bytes and the kind byte.
Sealing or opening 1,200 bytes took about 0.13 ms in a C build and 0.35 ms in a native build, on one
shared cloud machine.

## Decisions on points the specification leaves open

These are this library's readings. The Aldis specification's owner should confirm them or amend the
specification.

- **A1. Elliptic-curve inputs to SK.** The specification writes the raw shared secrets,
  `DH1 || DH2 || DH3 || DH4 || ss`. Seachest never gives out a raw secret, so each `DH_i` here is
  the 48-byte output of `aldis_agree`: Seachest's one-step KDF with SHA-384 over that secret and
  both public keys, the lesser first, with its own label
  `Aldis-v1-P4-DH1` to `-DH4` (decision A5). In the HOL4 model `dh` is abstract, so `p4_sk` keeps
  its shape with `dh` read as "KDF of the ECDH secret". The DDH-based reductions need that KDF to
  be modelled. This is the one change to the formula itself.
- **A2. The ML-KEM input `ss`.** `ss` is the 32-byte secret `seachest_kem_encapsulate_secret` derives:
  HKDF-SHA-384 over ML-KEM's shared secret K, with the encapsulation key, the ciphertext and the
  label `Aldis-v1-P4-KEM` bound in. Seachest does not release K itself. Binding the key and the
  ciphertext again is harmless, and T binds them anyway.
- **A3. No one-time prekey.** When the bundle had no OPK, `DH4` is left out of the input to HKDF,
  as in PQXDH. T records the absence explicitly with the `ABSENT` tag in both the key position and
  the key-id position, and each `DH_i` has a fixed length, so the shorter input cannot be confused
  with another. The same holds for the root step's input, 48 bytes without an epoch and 80 with
  one, so the number and lengths of the inputs are not written into HKDF's info as well.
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
  Alice's identity records. Bob's own prekeys answer for 30 days after they expire, and are
  then refused (A25).
- **A8. Replay under PQLR.** The specification records SHA-384(EK_A || ct). This library hashes
  the typed encodings, `SHA-384(enc(EK) || enc(ct))`, which carry the same information. A PQLR
  accepts at most 10,000 initial messages and must then be rotated (A25): a tag is never forgotten
  while its key can still answer.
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
    when the sender has had the same ratchet KEM key for 50 messages, sent and received, or for
    24 hours. Each side counts for its own key. With one count since the last epoch, whoever opened
    it, a side whose peer always opens the epochs would never replace its key, and would never heal
    from its theft (P5.5).
  - Healing needs both sides to speak. A side that never replies replaces no key, elliptic-curve or
    ML-KEM, and no rule for the sender can change that; an app could send an empty reply for it.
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
  - At most 2,000 are kept per session, from at most 200 chains; the oldest are erased first. Every
    stored chain's header key may be tried on each message, so the second limit bounds that work.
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
  to this one must add the same suffix. The P4 and P5 draft now gives it, byte for byte.
- **A20. A full allowance.** A step has room set aside for the secrets it makes, so it is not refused
  for lack of room. When there is none left to store keys for late messages, a conversation stores fewer
  and gives up the oldest first, as it does past 2,000 (P5.7); it does so only once a message has
  authenticated. If Seachest refuses a secret all the same, the operation fails with nothing changed.
- **A21. The export key.** The P8 draft says "an export key from the current P5 session" without
  defining it. Here it is derived from SK when the conversation starts and does not change, so that
  the two sides agree on it whatever messages are in flight. It ties a call to the conversation.
  The call's secrecy, forward secrecy and post-quantum secrecy come from its own fresh keys.
- **A22. Two media keys.** The draft names one call key. SFrame needs a key for each sender, so the
  same derivation gives two, the caller's and the callee's. A frame reflected to its sender does
  not open.
- **A23. SFrame's key id.** Seachest draws a random 62-bit key id for each sender, and SFrame binds
  it into the key. No two senders share a key, so no nonce repeats even if a call were set up twice
  from one secret. The receiver takes frames from the first sender that authenticates.
- **A24. Cancelling.** The state machine has no event for a caller who gives up while the phone
  rings. `aldis_call_cancelled` treats it as a timeout, which ends the call without connecting.
- **A25. Rotating prekeys.** The draft rotates SPK and PQLR weekly but does not say what happens to a
  message already on its way to the old ones.
  - `aldis_prekeys_rotate` makes a new SPK and PQLR, and any one-time keys asked for. The old pair is
    no longer published but still answers, and the old PQLR keeps its list of accepted messages, so
    a rotation never lets one be replayed. The new PQLR's list starts empty.
  - Every prekey stops answering 30 days after it expires, as long as the server keeps a message, or
    up to 180 days in field mode (`aldis_prekeys_set_late`). Bob checks this on each initial message,
    so a missed rotation does not stretch it.
  - The next rotation erases the private keys past that point, one-time keys nobody used included,
    and keeps at most 30 retired pairs. A longer time costs forward secrecy: a seized device holds
    the retired keys.
- **A26. Invitations.** David's rule of 27 December 2026 is that nobody can contact you unless you ask
  for it. The rest is our choice, open to review:
  - an invitation lasts 7 days unless another time is chosen, at most 30, and at most 100 are out at once;
  - the secret in the code is an AES-256 key used directly, for one parcel and the guest's knocks, with
    the label and the id as associated data, so a parcel cannot pass as a knock;
  - Seachest counts sealing under an imported key as working but not approved. An approved form needs a
    key made and handed over inside Seachest;
  - the guest is identified only by having had the code. Check words are left to the app until P3 exists;
  - somebody who copied a code and also sees the server's traffic can open the guest's knock and learn
    the guest's public keys, but not what was said: that is under P4 and P5;
  - open invitations are kept in memory. Saving them needs P10's storage.

## Tests

`python3 -I tests/aldis/check.py` (also run by `tests/run.sh`):

- **Known answers:** the typed encoding, both forms of `aldis_p4_kdf`, the chain step and
  `chain 3`, SHA-384 of two transcripts, and a signed record's message. `check.py` recomputes each
  one with its own Python model, using hashlib and hmac, never Seachest.
- **Invitations:** an invited person gets through once; a stranger with a perfect P4 message, one sealed
  under another invitation, a changed, withdrawn, late or repeated one are all `Nothing`; two messages
  under one invitation make one conversation; each invitation has one-time prekeys of its own.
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
- **Key agreement:** both sides reach one secret, each label gives another, and an invalid key, the
  key's own public key and a short key are refused.
- **Calls** (`p8_call.cap`, `p8_kat.cap`):
  - a call from offer to hang-up, and a second one with keys of its own;
  - accepting only once and only while ringing; decline, cancel and timeout;
  - a message for one call never affecting another;
  - the camera off until turned on, and off again in the next call;
  - lost, late, repeated, reflected and changed frames, every byte of a frame changed in turn;
  - an offer moved to another conversation giving no shared key;
  - malformed signalling and an invalid key;
  - known answers: Aldis opens packets that the Python model sealed under each side's key.
- **The call state machine:** `call_state_tests.cap`, and `call_state_corpus.py`, which compares it
  with the bodies the proofs are about.

`tests/net/aldis_phones.py` (also run by `tests/run.sh`) runs **two phones as separate processes**
on production Seachest, with TCP for messages and UDP for media, through a server that drops,
repeats, reorders and damages media. They meet, exchange texts, hold a call and hang up. The server
sees nothing they say. In two more runs it changes the Accept and replays the Offer, and the phone
that receives it refuses.

## What is not here yet

- **Group calls** (keys from the P6 epoch), and P6 itself.
- **Relays, codecs, the microphone and the camera.** This library seals and opens bytes.
- **Checking a contact's identity** against key transparency (P3). Until then a server that swaps a
  bundle at the first contact is not detected.
- **Refinement proofs** of `call.cap`, `handshake.cap` and `ratchet.cap` against the HOL4 models.
- **Moving off HKDF and HMAC**, which Seachest is withdrawing
  (`docs/architecture/CRYPTOGRAPHIC-ADMISSIBILITY.md`). SFrame's own derivation uses HKDF-SHA-512.
- An independent cryptographic review.
