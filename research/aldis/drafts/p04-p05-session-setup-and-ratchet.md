# Aldis: session setup and ratchet (P4, P5)

Status: draft, 7 December 2026.

## Conventions

This draft specifies P4, the Aldis Hybrid Handshake, and P5, the Aldis Ratchet, at the level needed
to model them in HOL4. Both fail closed: there is no classical-only fallback and no negotiation of
weaker algorithms.

**Primitives.** ECDH and ECDSA over P-384; ML-KEM-1024; ML-DSA-87; AES-256-GCM; SHA-384;
HMAC-SHA-384; HKDF-SHA-384. All come from Seachest.

**Security target.** Breaking any session must remain computationally infeasible for at least 20
years, against classical and quantum adversaries. ML-KEM-1024, ML-DSA-87 and AES-256 are at NIST's
highest security category, so the long-term guarantee rests on them; P-384 is a hedge in case a
post-quantum algorithm is weakened, not the source of long-term strength.

**Hybrid signature.** A hybrid signature is the pair (ECDSA-P384 signature, ML-DSA-87 signature)
over the same labelled message. It is valid only if both halves verify.

**Typed encodings.** Every value on the wire or in a derivation is encoded as tag ‖ length ‖ bytes.
Each algorithm and role has its own one-byte tag, so a P-384 point can never be read as an ML-KEM
key or ciphertext. This closes the key-confusion route found in PQXDH by construction.

**Validation.** Every received P-384 point is checked to lie on the curve and not be the identity.
Every ML-KEM-1024 encapsulation key passes the FIPS 203 input check. Any failure aborts.

**Labels.** Every HKDF and HMAC call carries a distinct ASCII label beginning `Aldis-v1-`.
In the formulas below a
label stands for the label with a suffix that says what the output is for:

```
label || "Seachest secret v1" || usage || length || index
```

The quoted text is 18 ASCII bytes. `usage` is one byte: 1 root key (SK and RK), 2 chain key,
3 header key, 4 message key, 6 AES-256 key, 7 media key for calls. `length` is the output's length in bytes, as two
bytes, big-endian. `index` is one byte: the output's place in the derivation, from 0. A derivation
with several outputs, such as (RK', CK), runs HKDF once for each, with the same salt and input. For
HMAC the suffix ends the message, with index 0. Anything appended to a label, such as SHA384(T),
comes before the suffix. So two derivations that differ in what the output is for never give the
same bytes, and an implementation without the suffix cannot talk to one that has it. The inputs DH1
to DH4 and ss come out of Seachest's own key-agreement derivations, described in
`docs/seachest/GUIDE.md`.
Notation: ‖ is concatenation; DH(a, B) is the P-384 shared secret of private key a and public key B.

## P4: keys and the prekey bundle

Each device holds four kinds of key. Signing and key agreement never share a key pair, so each key
has one job and one proof obligation.

| Key | Algorithm | Lifetime | Signed by |
| --- | --- | --- | --- |
| IKsig, identity signing key | ECDSA-P384 + ML-DSA-87 | Life of the identity | Published in key transparency (P3) |
| IKdh, identity agreement key | ECDH P-384 | Life of the identity | IKsig |
| IKkem, identity KEM key | ML-KEM-1024 | Life of the identity | IKsig |
| SPK, signed prekey | ECDH P-384 | Rotated weekly | IKsig |
| OPK, one-time prekeys | ECDH P-384 | Single use | IKsig |
| PQOPK, one-time KEM prekeys | ML-KEM-1024 | Single use | IKsig |
| PQLR, last-resort KEM prekey | ML-KEM-1024 | Rotated weekly | IKsig |

Unlike Signal, one-time elliptic-curve prekeys are signed as well, so a dishonest server cannot
inject keys of its own. Every signed message has the form label ‖ owner fingerprint ‖ key id ‖
expiry ‖ encoded key, so a signature on one key can never be replayed for another.

Bob uploads IKdh, IKkem, SPK, a batch of OPKs and PQOPKs, and PQLR, each with its signature. The
server hands Alice a bundle of: Bob's identity keys, SPK, one OPK if any remain, and one PQOPK, or
PQLR if none remain. The server deletes what it hands out.

At about 4.6 KB per ML-DSA-87 signature, a full bundle is roughly 30 KB. That is acceptable once per
new contact.

**Rotation.** The SPK and PQLR replaced by a rotation are no longer published, but go on answering
messages already on their way. Any prekey stops answering 30 days after its expiry, which is as long
as the server keeps a message, or up to 180 days in field mode; its private key is then erased,
used or not.

## P4: message flow

Bob stays offline throughout setup. The server only stores and relays.

1. Bob uploads his signed prekeys to the server.
2. Alice requests Bob's bundle; the server returns his identity keys and prekeys.
3. Alice verifies every signature and the key transparency log, derives SK, and erases her
   secrets.
4. Alice sends EK, the KEM ciphertext and the first encrypted message; the server relays it
   unchanged.
5. Bob derives SK, decrypts, and only then deletes the one-time keys used.
6. Bob's first reply encapsulates to Alice's IKkem; from then on Alice is authenticated
   post-quantum.

## P4: computation and rules

Alice derives the session key from four elliptic-curve secrets and one ML-KEM secret, bound to a
hash of everything both sides saw. The transcript hash is what defeats re-encapsulation: a
ciphertext moved to a different key or session changes the hash.

**Alice, on receiving the bundle:**

1. Verify every hybrid signature against IKsig, and check IKsig against key transparency (P3). Any
   failure aborts.
2. Generate an ephemeral P-384 key pair EK.
3. Compute DH1 = DH(IKdh_A, SPK_B), DH2 = DH(EK_A, IKdh_B), DH3 = DH(EK_A, SPK_B), and
   DH4 = DH(EK_A, OPK_B) if an OPK was supplied.
4. Compute (ct, ss) = ML-KEM-1024.Encaps(PQ_B), where PQ_B is the PQOPK or PQLR supplied.
5. Form the transcript and derive the session key:

   ```
   T  = enc("Aldis-v1-P4", IK_A, IK_B, SPK_B, OPK_B, PQ_B, EK_A, ct, key ids)
   SK = HKDF-SHA384(salt = 0^48, DH1 || DH2 || DH3 || DH4 || ss, "Aldis-v1-P4-SK" || SHA384(T))
   ```

6. Erase EK's private key and every DH output and ss.
7. Send the initial message: Alice's identity key ids, EK_A, ct, the ids of the keys used, and the
   first P5 message encrypted under SK with associated data SHA-384(T).

**Bob, on receiving it:**

1. Look up the named prekeys. An unknown or already-used one-time key id aborts.
2. Recompute T and SK, then decrypt the first message. A failed decryption aborts without deleting
   anything, so forged messages cannot burn Bob's prekeys.
3. Only after successful decryption, delete the OPK and PQOPK used.
4. If PQLR was used, record SHA-384(EK_A ‖ ct) and reject any repeat for as long as that PQLR answers,
   rotated or not. This blocks replay of initial messages when one-time keys run out.

There is no downgrade path. A bundle without a valid KEM prekey is refused; Alice does not fall back
to an elliptic-curve-only session.

## P4: properties to prove

Eight theorems define P4's claim; the last two rows are stated limits, written into the paper rather
than hidden.

| # | Property | Statement |
| --- | --- | --- |
| P4.1 | Session-key secrecy | SK is secret unless the adversary holds the private keys a matching X3DH-style compromise pattern requires |
| P4.2 | Harvest-now, decrypt-later | A passive adversary who later breaks every elliptic-curve key still learns nothing of SK, unless Bob's KEM prekey secret leaks |
| P4.3 | Bob authenticated to Alice | Only the holder of Bob's prekey secrets can compute SK; holds classically and post-quantum, since the KEM prekey is ML-DSA signed |
| P4.4 | Transcript agreement | If Bob accepts, he and Alice agree on every key, the ciphertext and the key ids in T |
| P4.5 | No re-encapsulation or key confusion | A ciphertext or key cannot be moved between sessions or roles without changing SK |
| P4.6 | Forward secrecy | After the one-time keys and ephemeral secrets are erased, later compromise of identity keys does not reveal SK |
| P4.7 | Replay rejection | An initial message is accepted at most once |
| P4.8 | Fail closed | No run of the protocol completes without an ML-KEM contribution to SK |
| Limit | Alice's post-quantum authentication | Within P4 alone Alice is authenticated only classically, as in PQXDH; P5's first reply adds post-quantum authentication |
| Limit | Deniability | P4 signs no message from Alice, so a transcript does not prove she sent it; a formal deniability proof is deferred |

## P5: state and the elliptic-curve ratchet

P5 is the Double Ratchet on P-384 with SHA-384 throughout, initialised from P4's SK. Each message
gets a fresh key that is erased after use; each change of speaker mixes in a fresh Diffie-Hellman
secret.

**State per session.** Root key RK (48 bytes); sending and receiving chain keys CKs and CKr; own
ratchet key pair DHs and the peer's ratchet key DHr; message counters Ns, Nr and previous-chain
length PN; the post-quantum state of the next section; and a bounded store of skipped message keys.

**Initialisation.** Alice sets RK = SK and takes Bob's SPK as DHr. Bob sets RK = SK and uses his SPK
pair as DHs until Alice's first ratchet key arrives.

**Symmetric chain.** Each message advances the chain once:

```
MK  = HMAC-SHA384(CK, 0x01 || "Aldis-v1-P5-MK")
CK' = HMAC-SHA384(CK, 0x02 || "Aldis-v1-P5-CK")
```

MK is expanded by HKDF into a 32-byte AES-256 key and a 12-byte nonce. Because each MK encrypts
exactly one message, the nonce is never reused, and that is proved, not assumed.

**Elliptic-curve step.** When a message arrives carrying a new peer ratchet key, the receiver steps
the root twice: once to derive the new receiving chain, once with a fresh DHs to derive the new
sending chain.

```
(RK', CK) = HKDF-SHA384(salt = RK, DH(DHs, DHr) || ss_pq, "Aldis-v1-P5-RK")
```

The term ss_pq is the post-quantum secret from the next section when one is due, and empty
otherwise. The old DHs private key and the old chain keys are erased at once.

## P5: post-quantum ratchet and first-reply authentication

An ML-KEM-1024 ratchet runs alongside the elliptic-curve one, so the session heals from compromise
even against a quantum adversary. It is sparse because ML-KEM keys and ciphertexts are about 1.6 KB
each.

**KEM epochs.** Each party keeps a current ML-KEM key pair and the peer's latest encapsulation key.
A party opens a new epoch on an elliptic-curve step when the last epoch is older than a set
threshold. It encapsulates to the peer's latest key, sends the ciphertext with a fresh encapsulation
key of its own, and mixes the secret into the root as ss_pq. The receiver decapsulates, mixes in the
same secret, and erases the old KEM private key.

**Threshold.** Each party opens a new epoch when it next starts to speak after holding the same
KEM key for 50 messages or 24 hours, whichever comes first. Each party counts for its own key: a
shared count would let one party open every epoch while the other's key was never replaced. The threshold does not change how hard the cryptography is to break; it
bounds how long a session stays exposed after a device is compromised. The proof must hold for any
threshold.

**First-reply authentication.** Bob's first reply opens an epoch by encapsulating to Alice's signed
identity KEM key IKkem. Only Alice can decapsulate it, so from Bob's first reply onwards Alice is
authenticated post-quantum as well. This closes the limit stated for P4 after one round trip.

**Fragmenting.** A later version may split KEM keys and ciphertexts across several messages, as
Signal's newer post-quantum ratchet does, to keep every message small. The first version sends them
whole, because it is simpler to prove.

## P5: headers, out-of-order messages and limits

Headers are encrypted, so the server cannot read ratchet keys or counters and cannot tell how a
conversation is flowing. This follows the Double Ratchet's header-encryption variant, with header
keys derived from the root alongside the chain keys.

**Header contents.** DHs public key, PN, Ns, and when an epoch opens, the KEM ciphertext and the
sender's new encapsulation key. Alice's initial message also carries her first ratchet
encapsulation key.

**Associated data.** Each message's AEAD associated data is SHA-384(T) from P4 followed by the
encoded header, so every message is tied to the handshake that started its session.

**Out-of-order delivery.** When a message arrives ahead of others, the receiver advances the chain
and stores the skipped message keys. Limits keep this bounded:

- At most 1,000 keys skipped in one chain; a larger gap is rejected.
- At most 2,000 stored skipped keys per session; the oldest is erased first.
- When Seachest's room for stored secrets runs out, fewer are kept: the oldest is erased first, and
  only once a message has authenticated. A step has its own room set aside, so it is never refused
  for lack of it.
- Skipped keys are erased after 30 days counted only while the device is online, so time spent
  offline in the field does not use up the window. After that, those messages cannot be read.
  Longer windows trade away forward secrecy: a seized device holds every stored skipped key.

**Field mode.** Thirty days is the default. Before going into the field, a user can switch on field
mode and give an expected return date, up to a cap of 180 days. Until then:

- skipped keys are kept until the return date, instead of 30 days;
- the server holds that user's queued messages until the same date, so nothing sent while they are
  away expires unread;
- the device uploads a larger batch of one-time prekeys before leaving, so new contacts can still
  reach it without falling back to the last-resort prekey;
- nothing tells contacts or the server why the window is longer, and the return date is never shown
  to anyone else.

Field mode ends automatically on the return date, or when the user switches it off, and the window
falls back to 30 days.

**Erasure.** A message key is erased as soon as its message is decrypted, and a stored skipped key
as soon as it is used. A message that fails to decrypt changes no state, so a forged message cannot
advance or corrupt the ratchet.

## P5: properties to prove

| # | Property | Statement |
| --- | --- | --- |
| P5.1 | Message secrecy | Each message is secret unless the adversary holds the state that encrypted or decrypted it |
| P5.2 | Integrity and authenticity | A message is accepted only if the peer sent it in this session, unchanged |
| P5.3 | Forward secrecy | Compromise of today's state reveals no earlier message whose key was erased |
| P5.4 | Classical post-compromise security | After a full compromise, secrecy returns once each side completes an elliptic-curve step the adversary did not observe actively |
| P5.5 | Post-quantum post-compromise security | The same holds against a quantum adversary after one complete KEM epoch |
| P5.6 | Post-quantum authentication of Alice | From Bob's first reply on, only the holder of Alice's IKkem secret can follow the session |
| P5.7 | Nonce uniqueness | No AES-GCM key and nonce pair is ever used twice |
| P5.8 | No state change on failure | Rejected messages leave the state exactly as it was |
| P5.9 | Bounded state | Stored keys never exceed the stated limits |
| P5.10 | Replay rejection | Each message is accepted at most once |

## Emergency wipe

A journalist who expects to be detained can wipe everything Aldis holds at any time; destroying the
wrapping key takes milliseconds, so the trigger is the only delay. The wipe belongs to P10 (storage
at rest) but is set out here because field mode makes it more important.

**How it works.** All of Aldis's data, including every session state and stored skipped key, is
encrypted under one wrapping key protected by the phone's security chip. Wiping destroys that key
first. From that instant everything is unreadable, however much data there is; the files are then
deleted in the background.

**Ways to trigger it:**

- a wipe button inside the app, held for one second so it cannot fire by accident;
- a hardware shortcut that works without opening the app, where the platform allows it: the Action
  Button or Back Tap on iPhone, a quick-settings tile on Android (to be confirmed against each
  platform's rules, including whether it can run while the phone is locked);
- a duress PIN: entering it at Aldis's own lock screen wipes silently and opens an empty, freshly
  installed-looking app;
- a field-mode check-in, off unless the journalist turns it on at setup: if the user has not checked
  in by a time they choose, the phone wipes itself;
- a remote wipe from another of the user's devices, also chosen at setup, which works only if the
  phone can still reach the network.

**After the wipe.** The user's other devices, or recovery (P11), can revoke the wiped phone's keys
in key transparency, so contacts stop sending to it and no one can pose as the user from it.

**Limits.** Aldis excludes its data from iCloud and Android backups, so a wipe leaves no copy there.
A wipe cannot help if spyware was already on the phone. In some countries, deleting data in front of
officials can itself be treated as an offence; that is for the journalist and their editor to weigh.

**Property to prove.** After a wipe completes its first step, no data Aldis held can be recovered
from the device without breaking AES-256.

## Modelling in HOL4 and open decisions

Each protocol becomes a HOL4 state machine: a record type for a device's state, and a transition
relation for each event (upload, fetch, send, receive, compromise). The theorems above are then
invariants or trace properties of that machine.

1. **Symbolic model first.** Messages as a free datatype of terms; the adversary as the inductive
   closure of what it can derive. P4.4, P4.5, P4.7, P4.8, P5.2, P5.8 and P5.10 are proved here.
2. **Computational model.** Secrecy and post-compromise theorems (P4.1 to P4.3, P4.6, P5.1, P5.3 to
   P5.6) as game-hopping proofs, once the HOL4 game framework exists.
3. **Code refinement.** The Capstan implementation is shown to refine the same state machine. P5.7
   and P5.9 are proved directly on the code.
4. **Quick attack search.** Before any HOL4 work, the same models go into Tamarin to catch design
   errors cheaply.

**Open decisions**

- [x] KEM epoch threshold: decided, 50 messages or 24 hours.
- [x] Skipped-key limits: 1,000 per chain and 2,000 per session; window 30 days of online time by
  default, with a field mode for extended absences. Field mode capped at 180 days (decided).
- [ ] Signed prekey rotation weekly, and how many one-time prekeys to upload at once?
- [ ] Header encryption from the first version, at the cost of a more complex proof?
- [ ] Formal deniability: prove it in this paper, or defer?
