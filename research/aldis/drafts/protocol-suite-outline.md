# Aldis: protocol suite outline

Status: draft, 7 December 2026. The purpose, the lessons taken from Signal, and the publication plan.

## Purpose and scope

The suite defines Aldis, a secure messenger for iOS and Android, written in Capstan on Seachest,
offering text messaging, voice and video calls, and file transfer. Every protocol is published with
machine-checked proofs before the app ships.

It serves two audiences. Journalists and their sources need protection against well-resourced state
adversaries. The general public provides cover: when ordinary people use it daily, its traffic is
common and a ban carries a real political cost.

"Proved" means three layers, each checked in higher-order logic:

1. **Protocol security.** Secrecy, authentication, forward secrecy and post-compromise security,
   proved against a stated adversary.
2. **Implementation correctness.** The Capstan code refines the HOL model of each protocol, so the
   proof covers what actually runs.
3. **Primitive correctness.** Seachest's algorithms match their standards (already planned for
   Seachest).

## Threat model

The server is untrusted: every guarantee must hold even if the operator is compromised or legally
compelled. The proofs state each adversary below explicitly.

| Adversary | Capabilities | Treatment |
| --- | --- | --- |
| Network-level state actor | Observes, delays, modifies and blocks all traffic; deep packet inspection | In scope: confidentiality, integrity, and traffic that resembles ordinary HTTPS |
| Server operator, or one compelled to cooperate | Sees all ciphertext and whatever metadata reaches the servers; can substitute keys | In scope: key transparency (P3) catches key substitution; sealed sender (P7) limits metadata |
| Harvest-now, decrypt-later quantum adversary | Records traffic today, breaks classical public-key cryptography later | In scope: every key agreement is hybrid post-quantum from day one |
| Malicious contact or group member | Sends crafted messages, files and call setups | In scope: parsers and call state machines are proved; group changes are signed and shown |
| Social engineering | Tricks a user into linking an attacker's device or adding the wrong person | In scope: designed against, not just warned about (P2, P6) |
| Seizure of a locked device | Border search, arrest, theft | In scope: keys encrypted under a key the phone's security chip protects; database encrypted at rest (P10) |
| Coercion with the device unlocked | User forced to open the app | Partly: disappearing messages and limits on retained history |
| Spyware on the device | Full control of the endpoint | Out of scope for the protocols; mitigated by platform hardening and compromise detection |

## Lessons from Signal

Signal's cryptography has held up well; its real failures have come from features around it: device
linking, call state machines, encodings, desktop storage, and people. Each lesson below becomes a
design rule and, where possible, a proved property.

| Issue | What happened | Design response |
| --- | --- | --- |
| Device-linking phishing | In February 2025 Google reported Russia-aligned groups crafting malicious QR codes that linked victims' accounts to attacker-controlled devices, including fake group invites ([Google Threat Intelligence](https://cloud.google.com/blog/topics/threat-intelligence/russia-targeting-signal-messenger)) | P2: linking can never start from a scanned code alone; the existing device shows who is linking and requires explicit approval, a delay, and a notice to all devices |
| Calls connected without consent | In 2019 a modified caller could send a "connect" message that made Signal for Android answer an incoming call unprompted (CVE-2019-17191) ([Project Zero](https://projectzero.google/2021/01/the-state-of-state-machines.html)) | P8: the call state machine is proved: no media leaves the device before the user accepts, and no media is parsed before then either |
| KEM re-encapsulation and key-encoding confusion | Formal analysis of PQXDH in ProVerif and CryptoVerif found the protocol needed an extra KEM binding property, and that loose key encodings allowed DH and KEM keys to be confused ([Bhargavan et al., USENIX Security 2024](https://www.usenix.org/conference/usenixsecurity24/presentation/bhargavan)) | P4: every public key and KEM ciphertext is bound into the transcript; encodings are typed and disjoint; the proof comes before the deployment |
| Phone-number identity | Accounts are anchored to phone numbers, exposing users to SIM swaps and linking identity to a number | P1: identity is a key; no phone number is required |
| Contact discovery on Intel SGX | Discovery relies on a trusted enclave with a long history of side-channel attacks | P1: no address-book upload; contacts are added only by a one-time invitation |
| Desktop HTML injection (2018) | Message rendering in the Electron desktop client allowed script injection | No web technology in the client; Capstan's native UI and protected-by-default output close the class |
| Desktop keys at rest | The desktop database key was stored readable on disk; state-linked groups later stole database files from Windows and Android | P10: keys encrypted under a key the phone's security chip protects; database encrypted under it |
| Wrong person in a group | In March 2025 a journalist was added in error to a US officials' group chat | P6: membership changes are prominent; groups may carry a classification label that warns about, or blocks, unverified members |

## Cryptographic primitives

The suite uses only ASD-approved algorithms, all supplied by Seachest, so it cannot reuse Signal's
X25519, Ed25519 or ChaCha20 and cannot interoperate with Signal. Every public-key step is hybrid:
classical and post-quantum together, so an attacker must break both.

| Purpose | Algorithm | Notes |
| --- | --- | --- |
| Key agreement (classical) | ECDH over P-384 | Approved until ASD's 2030 cut-off for traditional asymmetric cryptography |
| Key encapsulation (post-quantum) | ML-KEM-1024 | ML-KEM-768 is excluded by policy |
| Signatures (classical) | ECDSA over P-384 | Paired with ML-DSA in every signature |
| Signatures (post-quantum) | ML-DSA-87 | Large signatures (about 4.6 KB) shape prekey and group message sizes |
| Authenticated encryption | AES-256-GCM | Nonces derived deterministically from ratchet state, never random |
| Hashing and key derivation | SHA-384, HMAC-SHA-384, HKDF-SHA-384 | Every derivation carries a distinct domain-separation label |
| Key wrapping (backup) | AES-256 key wrap | Approved wrapping, not secret sharing, as already decided for recovery |

Two dependencies to confirm: that Seachest has, or will soon have, ML-KEM-1024 and ML-DSA-87; and the
exact list against the current ISM release before submission. By 2030 the suite needs a
post-quantum-only mode, so the hybrid design must let the classical half be removed cleanly.

## The protocol suite

Thirteen protocols, each specified, proved and published on its own, then composed. Where a good
published design exists it is adapted rather than reinvented, because reviewers trust what they
already know.

| # | Protocol | What it does | Starts from | Properties to prove |
| --- | --- | --- | --- | --- |
| P1 | Identity and registration | An account is a hybrid identity key pair; no username, phone number or address book | Signal usernames, Threema IDs | Uniqueness of identity; registration leaks no contacts |
| P2 | Device linking | Adds a device only after approval on an existing device, a waiting period and a notice to all devices; signed device list | Signal linked devices, with the phishing route removed | No device joins without an existing device's explicit consent |
| P3 | Key transparency | Public, append-only log of identity and device keys; clients audit it; in-person QR verification | CONIKS, WhatsApp and Google key transparency | A server that swaps a key is detected |
| P4 | Session setup | Asynchronous hybrid handshake: P-384 ECDH plus ML-KEM-1024, prekeys signed with ECDSA and ML-DSA | PQXDH, with its binding fixes built in | Secrecy, mutual authentication, forward secrecy, harvest-now-decrypt-later resistance |
| P5 | Pairwise ratchet | Double ratchet on P-384 plus a periodic ML-KEM ratchet | Double Ratchet; Signal's post-quantum ratchet work | Forward secrecy and post-compromise security, classical and post-quantum |
| P6 | Group messaging | Groups of any size; signed membership changes; optional classification label | MLS (RFC 9420) with its P-384 / AES-256-GCM / SHA-384 cipher suite, made hybrid | Group secrecy, agreement on membership, post-compromise security |
| P7 | Metadata minimisation | Server learns a recipient mailbox, not the sender; anonymous credentials for rate limits; padded sizes | Signal sealed sender, anonymous credentials | Sender anonymity towards the server, within stated limits |
| P8 | Voice and video calls | Signalling over P5/P6; frames end-to-end encrypted so relays see only ciphertext | SFrame (RFC 9605) over SRTP | No media sent or parsed before acceptance; call keys secret from relays |
| P9 | File transfer | Chunked encryption with a per-file key sent in a message; sizes padded to buckets; resumable | Signal attachments | Confidentiality and integrity per chunk and for the whole file |
| P10 | Storage at rest | Keys encrypted under a key the security chip protects; encrypted database; disappearing messages | Platform keystores | Nothing readable from a locked, seized device |
| P11 | Backup and recovery | Encrypted backup under approved key wrapping; several factors; no provider can recover alone | The Schooner recovery decisions | Backup secrecy without the user's factors |
| P12 | Transport and censorship resistance | Traffic shaped like ordinary HTTPS; pluggable transports; volunteer relays | TLS 1.3, Tor pluggable transports, Signal proxies | Integrity of all transport; resistance to blocking stated as goals, not proofs |
| P13 | Newsroom sync and legacy recovery | Optional write-once archives at a media desk, a secret-assignment laptop and optionally the cloud; custodian release | Approved key wrapping | Archive integrity, release threshold, destruction of single entries |

P12 is the one part that cannot be proved in the usual sense, because "looks like ordinary traffic"
depends on the censor. The paper should say so plainly and state what is measured instead. (Relays
were later decided to be dedicated servers only, never volunteers' devices.)

## Proof plan in higher-order logic

Proofs come in the order of risk: session setup and the ratchet first, because every other protocol
inherits their keys. Each protocol goes through four steps.

1. **Find attacks fast.** Model the protocol in Tamarin or ProVerif first. They find most design
   flaws in hours, as ProVerif did for PQXDH. This is a filter, not the proof.
2. **Symbolic proof in HOL.** Secrecy, injective agreement, forward secrecy and post-compromise
   security, using an inductive protocol model in HOL4, in the style of Paulson's inductive method.
3. **Computational proof in HOL.** Game-based reductions for P4, P5 and P6 to the security of ML-KEM,
   ECDH, ML-DSA and AES-GCM, in HOL4. HOL4 has no ready-made counterpart to Isabelle's CryptHOL, so a
   game-based proof framework must first be built on HOL4's probability library; this is the largest
   single proof-engineering task. This is what cryptographers will check most closely.
4. **Refinement to the code.** Prove that the Capstan implementation is a refinement of the HOL state
   machine, so the theorem covers the shipped app. Call and device-linking state machines (P2, P8)
   get this first, since that is where Signal's real bugs were.

A composition theorem then shows the protocols do not undermine each other when they share keys: all
derivations use distinct labels, and that fact is proved, not assumed.

## Publication strategy

Publish in stages, smallest proved piece first, so reviewers see a track record before the whole
suite. Deadlines need checking for the 2027 cycle.

| Stage | Content | Suitable venues |
| --- | --- | --- |
| 1 | P4 and P5: hybrid handshake and ratchet on ASD-approved algorithms, with HOL proofs | IEEE CSF (formal foundations), USENIX Security, ACM CCS |
| 2 | P2 and P8: device linking and call state machines proved down to the code | IEEE S&P, USENIX Security |
| 3 | P6 and P7: hybrid MLS groups and metadata minimisation | ACM CCS, PETS |
| 4 | P12: censorship resistance, measured in the field | PETS, USENIX FOCI |
| Throughout | Short talks on the design | Real World Crypto |

The HOL proof engineering itself, separate from the cryptography, suits ITP (Interactive Theorem
Proving) or CPP.

## Open questions

- [x] Name chosen: Aldis, after the ship's signalling lamp. Check for trademark clashes.
- [x] Proof assistant decided: HOL4, consistent with Capstan's other proofs. (Capstan's proof of
  record is its own HOL kernel in `lib/hol/`, which implements the same logic; see the README.)
- [ ] Desktop clients at launch, or iOS and Android only?
- [ ] Who runs the servers and relays, and under which jurisdiction?
- [ ] Does Seachest already have ML-KEM-1024 and ML-DSA-87?
- [x] Without phone numbers, spam control is harder. Decided 27 December 2026: contact is by one-time
  invitation only, with no message requests from strangers (P1).
- [ ] Is spyware detection part of this project, or kept separate?

## Sources

- [Google Threat Intelligence: Russia-aligned actors targeting Signal (Feb 2025)](https://cloud.google.com/blog/topics/threat-intelligence/russia-targeting-signal-messenger)
- [Project Zero: The State of State Machines (Jan 2021)](https://projectzero.google/2021/01/the-state-of-state-machines.html)
- [Bhargavan, Jacomme, Kiefer, Schmidt: Formal verification of PQXDH, USENIX Security 2024](https://www.usenix.org/conference/usenixsecurity24/presentation/bhargavan)
- [Cryspen: An Analysis of Signal's PQXDH](https://cryspen.com/post/pqxdh/)
