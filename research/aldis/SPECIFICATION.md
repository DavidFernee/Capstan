# Aldis protocol specification

Status: design draft, 7 December 2026.

Aldis is a secure messenger for journalists and the general public, offering messages, voice and
video calls, and file transfer on iOS and Android. It is written in Capstan, uses only ASD-approved
cryptography from the Seachest module, is post-quantum from the first message, and every protocol
is to be proved before release. This document summarises the thirteen protocols.

## Threat model and security target

The server is untrusted, and every guarantee must hold if its operator is compromised or compelled.
Breaking any session must remain computationally infeasible for at least 20 years against classical
and quantum adversaries.

| Adversary | In scope? | Main defence |
| --- | --- | --- |
| Network-level state actor, including censorship | Yes | Hybrid TLS, traffic disguise, dedicated relays (P12) |
| Dishonest or compelled server | Yes | Key transparency (P3), sealed sending (P7), end-to-end encryption throughout |
| Harvest now, decrypt later quantum adversary | Yes | Every key agreement hybrid with ML-KEM-1024 |
| Malicious contact or group member | Yes | Proved state machines and parsers; signed membership (P6, P8) |
| Social engineering: rogue device links, wrong group members | Yes | Linking only from settings, check phrase, 24-hour delay (P2); labelled groups (P6) |
| Seizure of a locked phone | Yes | Encrypted storage, emergency wipe (P10) |
| Coercion with the phone unlocked | Partly | Duress PIN, disappearing messages, field modes |
| Spyware already on the phone | No | Platform hardening and separate compromise detection |

Aldis is designed for ordinary people as much as for journalists. Wide everyday use gives
journalists cover, and makes a ban politically costly.

## Cryptography and conventions

Aldis uses only ASD-approved algorithms, so it cannot reuse Signal's X25519, Ed25519 or ChaCha20,
and it fails closed: there is no fallback to weaker settings anywhere.

| Purpose | Algorithm |
| --- | --- |
| Key agreement | ECDH P-384 together with ML-KEM-1024 |
| Signatures | ECDSA P-384 together with ML-DSA-87; valid only if both verify |
| Encryption | AES-256-GCM, nonces derived from state, never random |
| Hashing and key derivation | SHA-384, HMAC-SHA-384, HKDF-SHA-384 |
| Key wrapping | AES-256 key wrap; no secret sharing |

- **Typed encodings.** Every value carries a tag naming its algorithm and role, so one kind of key
  can never be read as another. This closes the key-confusion route the formal analysis of Signal's
  PQXDH found.
- **Transcript binding.** Every derived key depends on a hash of everything both sides saw, which
  defeats re-encapsulation attacks.
- **Domain separation.** Every derivation carries its own `Aldis-v1-` label.
- **2030.** ASD's cut-off for traditional public-key algorithms; the hybrid design lets the
  classical half be removed cleanly by then.

## Architecture

Four layers, each using only the layers below it, all resting on Seachest:

1. **What people use:** messages (P4, P5, P6), calls (P8), files (P9).
2. **Conversations:** sessions (P4 setup, P5 ratchet) and groups (P6, hybrid MLS).
3. **Who is who:** identity (P1), devices (P2), key transparency (P3).
4. **Delivery:** metadata minimisation (P7) and transport (P12).

Beside the whole stack sit the protections for a phone at risk: storage and wipe (P10), recovery
(P11) and newsroom sync (P13).

## Identity, devices and key transparency (P1, P2, P3)

**P1, identity.** An account is a key pair and nothing else: no phone number, email or address book.
To make mass sign-up expensive, each new phone solves a proof-of-work puzzle that runs quietly in the
background during setup; everyone solves it, with no invitation shortcut.

**Only people you accept can reach you.** This is a rule of the protocol, not a setting, so there is
nothing to turn off. Nobody can write to you, call you, add you to a group, or ask to, unless you
invited them.

- You hand one person an invitation: a square code to scan, or words to send some other way. It works
  once and ends after 7 days, or another time you choose up to 30, and you can take it back.
- It carries a random 16-byte id, a 32-byte secret, its end time and the fingerprint of your identity
  key. Your prekey bundle waits on the server sealed under that secret, so the server cannot tell whose
  it is, and whoever holds the invitation knows the keys inside are yours.
- Their first message is sealed under the same secret. Your phone tries nothing else on a message that
  belongs to no conversation: without an invitation it is dropped before its contents are parsed. You
  are shown nothing, not even a count, and the sender is told nothing.
- There is no directory. Nobody can look up a name, a username or a key to find out whether you use
  Aldis, and the server must give one answer to every message it does not deliver, whatever the reason.
- An invitation proves who had the code, not who they are. If it was copied on the way, whoever used it
  first got in and the right person finds it spent. So the two compare check words afterwards, and
  either can remove the other.

**P2, device linking.** Built to make the 2025 QR-code phishing against Signal impossible:

- linking starts only from the existing phone's settings screen, never from a code, link or message;
- the new device scans the existing phone's code, never the reverse;
- both screens show a six-word check phrase the user must confirm;
- only the primary phone holds the identity signing key;
- a new device waits 24 hours before receiving anything, while every existing device can cancel it.

**P3, key transparency.** A public, append-only log of every account's identity key and signed
device list, with hybrid-signed tree heads published hourly. Each user's phone watches its own entry
and raises an alarm at any change it did not make. Independent auditors countersign the heads, and
apps accept a key only with a proof against a head at least two auditors have checked. Account names
in the log are hidden by a privacy function built from approved parts; ASD has been asked whether a
standard VRF could be approved.

## Sessions (P4, P5)

**P4, session setup.** An asynchronous handshake like Signal's PQXDH, with its known problems
designed out. Bob publishes signed prekeys, including one-time and last-resort ML-KEM-1024 keys;
unlike Signal, every prekey is signed, so the server cannot inject its own. Alice combines four
P-384 secrets and one ML-KEM secret, bound to a hash of the whole exchange:

```
SK = HKDF-SHA384(salt = 0^48, DH1 || DH2 || DH3 || DH4 || ss, "Aldis-v1-P4-SK" || SHA384(T))
```

Every HKDF and HMAC label also carries a suffix naming the output's use, length and place; the P4 and
P5 draft gives it exactly. Rotated prekeys answer messages already on their way until 30 days after
they expire (180 at most, in field mode), and are then erased.

Bob deletes one-time keys only after a message decrypts, so forged messages cannot use them up, and
rejects replays. A bundle without a valid ML-KEM prekey is refused outright.

**P5, the ratchet.** A Double Ratchet over P-384 with SHA-384, plus a sparse ML-KEM-1024 ratchet
in which each side opens a new epoch when it next speaks after 50 messages or 24 hours with one key. Two
improvements over Signal:

- **Post-quantum authentication of the initiator.** Bob's first reply encapsulates to Alice's
  long-term ML-KEM key, so from then on both sides are authenticated against a quantum adversary.
- **Encrypted headers.** The server cannot read ratchet keys or message counters.

Keys for late messages are kept for 30 days of online time (time offline does not count), up to
1,000 per chain and 2,000 per session. Rejected messages leave the state unchanged.

Two rules answer the 2026 attacks on the Double Ratchet's forward secrecy (Cheval, Jacomme and
Richards), which exploited an uninitialised chain key and a weak initial session state:

- **No default keys.** Session state has no "none" or placeholder values. Every key field is
  either set or absent by type, and every derivation fails closed on an absent key, so no message
  key can ever be derived from a default.
- **A session exists only once its first message authenticates.** Bob creates session state only
  after the first message decrypts under the key derived from its own transcript, and each message's
  associated data carries that transcript's hash, so a message can never be processed by another
  session, even one built from the same signed prekey.

## Groups and calls (P6, P8)

**P6, groups.** MLS (RFC 9420) with its P-384 / AES-256-GCM / SHA-384 suite, made post-quantum with
a P-384 plus ML-KEM-1024 hybrid. Membership changes carry hybrid signatures; ordinary messages carry
ECDSA P-384 only until 2030, to avoid about 4.6 KB of ML-DSA signature on every message. Only admins
add members by default, every change is shown prominently, and the server cannot add anyone. A group
can carry a classification label, defaulting to OFFICIAL: Sensitive, that every member's app
enforces: verified members only, organisation only, no forwarding, or disappearing messages.

Healing reaches every group: when a device refreshes its keys after a suspected compromise, it
commits a key update in every group it belongs to, not just one. Cremers, Hale and Kohbrok (2021)
showed that healing in one group leaves the others exposed.

**P8, calls.** Built against the class of bug Project Zero found across calling apps, including
Signal's 2019 flaw that let a caller force a call to connect:

- the callee's phone makes no network connection and parses no media until the user taps Accept;
- every call state has a defined response to every message, and anything unexpected is dropped;
- every message is bound to one call by a random id;
- video starts off;
- every call, for every user, goes through dedicated relays, never through anyone's phone or
  computer.

Each call has fresh hybrid keys, mixed with the session, and media is encrypted end to end with
SFrame (RFC 9605) using AES-256-GCM. Group calls rekey whenever membership changes.

## Metadata, files and transport (P7, P9, P12)

**P7, metadata.** Messages are sealed so the server does not learn the sender, sent and fetched over
separate connections, and padded to fixed sizes (256 bytes to 64 KB). Profiles are encrypted for
contacts only. Push notifications carry no content. Read receipts, delivery receipts and typing
indicators are all off by default, cover traffic is optional, and the server keeps no IP logs.
Delivery receipts are off because Martiny and colleagues (NDSS 2021) showed that automatic receipts
let the server identify the sender of a sealed message after a few exchanges. Stated limit: the server still
sees which mailbox receives a message and when, and a global observer could match senders to
receivers by timing.

**P9, files.** Encrypted on the phone in 64 KiB AES-256-GCM chunks bound to their position, padded,
and uploaded through relays under a random id; the key travels in an ordinary encrypted message.
Location and camera data are stripped from photos and video by default, with a "send original"
option for evidence. Link previews are off by default.

**P12, transport.** TLS 1.3 with a hybrid P-384 and ML-KEM-1024 key exchange, made to look like
ordinary HTTPS, with Encrypted Client Hello. When that is blocked, Aldis tries unlisted relays,
relays disguised as ordinary websites, a random-looking transport, and organisations' own proxies.
Every relay is a dedicated server; no design routes traffic through volunteers' phones. If a censor
breaks the disguise, it learns only that Aldis is in use. Disguise is measured in the field, not
proved.

## Phones at risk (P10, P11, P13)

**P10, storage.** Everything is encrypted under one wrapping key protected by the phone's security
chip. The chips cannot hold P-384 or post-quantum keys, so those keys are encrypted under the
chip-protected key rather than stored inside the chip. The database key rotates weekly, so deleted
messages become unrecoverable. Aldis has its own app lock, blocks or blurs screenshots, hides
notification text, and stays out of cloud backups.

**Emergency wipe.** Destroying the wrapping key makes all data unreadable within milliseconds.
Triggers: a one-second hold in the app, a hardware shortcut where the platform allows it, a duress
PIN that wipes silently and shows a fresh-looking app, and, if chosen at setup, a missed field
check-in or a remote wipe.

**Field modes.** Field mode extends the late-message window and server holding time to a chosen
return date, up to 180 days. Dark field mode turns off everything that could reveal location: sync,
check-ins, remote wipe and push.

**P11, recovery.** A 24-word recovery code plus at least one second factor (a security key, a
trusted contact, or newsroom custodians), combined by approved key wrapping. Recovery is announced
in key transparency and waits 7 days, so an old device can cancel it.

**P13, newsroom sync.** Optional encrypted archives at a media desk, a secret-assignment laptop
synced only in person, and optionally a cloud account. Archives are write-once and hash-chained;
each entry has its own key, held in a separate key store, so custodians can make one entry
unreadable without altering the archive. A journalist's archive opens only if their chosen number of
custodians agree, after a chosen period out of contact. The release key is split by replicated
secret sharing: one share for each group of one fewer than the chosen number of custodians,
given to every custodian outside that group, so any chosen number of them hold every share and
fewer hold none of some. This suits the handful of custodians a newsroom has; the share count
grows quickly beyond about ten. Desks hold copies only: they never receive
live messages or speak for the journalist.

## Proof plan

The 67 theorems are listed in [THEOREMS.md](THEOREMS.md). Each protocol goes through four steps:

1. **Find attacks quickly** with Tamarin, as a filter before any proof work.
2. **Symbolic proof:** agreement, transcript binding, replay rejection, fail-closed behaviour.
   Done for all 20 symbolic theorems; see [hol4/](hol4/).
3. **Computational proof:** game-based reductions to ML-KEM, ECDH, ML-DSA and AES-GCM. HOL4 has no
   counterpart to Isabelle's CryptHOL, so building that framework is the largest single task.
4. **Refinement to the code:** the Capstan implementation is proved to follow the proved state
   machine, starting with device linking and calls, where Signal's real bugs were.

A composition theorem shows the protocols do not undermine each other through shared keys.
Censorship resistance (P12) is measured, not proved.

## Decisions and open questions

**Decided:** HOL-family proofs (HOL4 so far); ASD-approved algorithms only, with no downgrade path;
ML-KEM refresh every 50 messages or 24 hours; 30-day late-message window, with field mode up to 180
days; relays for every call; emergency wipe; write-once newsroom archives; custodian numbers chosen
by each journalist; background proof of work with no invitation shortcut; contact only by one-time
invitation, with no message requests and no way to look people up (27 December 2026).

**Open:**

- ASD's answer on an approved VRF for key transparency (asked 7 December 2026).
- Who runs the servers and relays, and in which jurisdiction.
- Activation delay and history transfer for new devices; whether contacts see a new device.
- Desktop clients at launch, or phones only.
- A trademark check on the name Aldis.
- Whether the proofs move onto Capstan's own HOL kernel (`lib/hol/`).
- Confirm delivery receipts off by default (proposed after the December 2026 research review).
- Check the third 2026 ratchet attack (replay through key mangling) against P4 and P5 once the full
  paper is readable; P4.7 and P5.10 already prove replay rejection in the model.

## Sources

- [Google Threat Intelligence: Russia-aligned actors targeting Signal (February 2025)](https://cloud.google.com/blog/topics/threat-intelligence/russia-targeting-signal-messenger)
- [Project Zero: The State of State Machines (January 2021)](https://projectzero.google/2021/01/the-state-of-state-machines.html)
- [Bhargavan, Jacomme, Kiefer, Schmidt: Formal verification of PQXDH, USENIX Security 2024](https://www.usenix.org/conference/usenixsecurity24/presentation/bhargavan)
