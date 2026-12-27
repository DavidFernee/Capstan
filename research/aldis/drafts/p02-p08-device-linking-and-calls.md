# Aldis: device linking and calls (P2, P8)

Status: draft, 7 December 2026.

These two protocols are where Signal's real-world failures happened, so both are designed so the bad
state cannot be reached, and both are proved down to the Capstan code.

## P2: design rules

In 2025, attackers sent Signal users QR codes that, once scanned, linked an attacker's device to the
victim's account. Aldis makes that impossible by construction, with five rules.

1. **Linking starts only from the existing device's own settings screen.** No QR code, link,
   invitation or message can open the linking flow. The app registers no web or deep link for
   linking at all.
2. **The new device scans; the existing device never does.** The existing device displays the code
   and the new device reads it. A phishing page cannot show its code to the victim's phone, because
   the victim's phone never scans anything when linking.
3. **Both screens show a six-word check phrase.** It is derived from the whole linking exchange, and
   the user must confirm on the existing device that both phrases match.
4. **Only the primary device holds the identity signing key.** Linked devices get their own device
   keys, certified by it. A linked device can never link another device, and losing one never
   exposes the identity key.
5. **New devices wait 24 hours before activation.** During that time every existing device shows a
   notice and can cancel the link. The new device receives no messages or history until it
   activates.

## P2: protocol steps

D1 is the primary device; D2 is the device being linked. The exchange runs through the untrusted
server, which only relays.

1. On D1, the user opens Settings, then Add a device, and confirms with biometrics or PIN.
2. D1 generates a fresh P-384 key pair and ML-KEM-1024 key pair and displays a QR code holding a
   random link id, both public keys and a relay address. The code expires after two minutes.
3. D2 scans the code, generates its own P-384 ephemeral key and its long-term device keys,
   encapsulates to D1's ML-KEM key, and sends its ephemeral key, the ciphertext and its device
   public keys to D1 through the relay.
4. Both devices derive a link key and the check phrase from a hash of everything exchanged, with
   distinct labels, exactly as in P4.
5. Both screens show the six-word phrase. The user confirms on D1 that they match. A mismatch, a
   timeout or a cancel ends the run and erases everything.
6. D1 signs a new device list with the identity signing key: version number one higher, D2's device
   keys added, and an activation time 24 hours ahead. D1 publishes it to key transparency (P3).
7. During the wait, every existing device shows the pending device and can cancel it. Cancelling
   publishes a list without D2.
8. At activation, contacts' apps begin encrypting to D2. History is transferred only if the user
   chose it on D1, and only for a period they set.

**Removal** takes effect at once: any device can request it, D1 signs a list without the removed
device, and contacts stop encrypting to it as soon as they see the new list. If D1 itself is lost,
the account is restored through recovery (P11), not from a linked device.

## P2: properties to prove

| # | Property | Statement | Proved on |
| --- | --- | --- | --- |
| P2.1 | Consent | No device is added unless the user confirmed matching check phrases on the primary device | Model and code |
| P2.2 | No outside entry | The linking state is reachable only from the settings action, never from a scanned code, link or message | Code |
| P2.3 | No man in the middle | If the phrases match, D1 and D2 share the link key and the server learned nothing it can use | Model |
| P2.4 | Activation delay | No message or history reaches a new device before its activation time, and a cancel before then removes it | Model and code |
| P2.5 | Server cannot add devices | Contacts encrypt only to devices in a list signed by the identity key and present in key transparency | Model |
| P2.6 | Removal | After a removal list is published, no contact who has seen it encrypts to the removed device | Model |
| P2.7 | Identity key stays home | The identity signing key never leaves the primary device | Code |

## P8: design rules

In 2019 a modified Signal client could make the other person's phone answer a call without them
touching it, and Signal also processed incoming media packets before a video call was answered.
Project Zero found the same class of bug in most calling apps it examined. Aldis closes it with five
rules.

1. **Nothing is connected before the user accepts.** The callee's phone creates no media connection,
   gathers no network addresses and opens no port until the user taps Accept. So no incoming media
   packet can even reach the media code before then.
2. **Every state handles every message.** Each state of the call machine names its response to every
   possible message. Anything unexpected is dropped and changes nothing. This totality is proved,
   not tested.
3. **Messages are bound to one call.** Every signalling message carries a random call id and travels
   inside the P5 or P6 session. A message for another call, or out of order, is dropped.
4. **Camera off unless chosen.** Every call starts with video off; the camera turns on only when the
   user taps it, in that call.
5. **Relays by default.** Calls go through relays rather than directly between phones, so neither
   side learns the other's IP address.

The cost of rule 1 is about a second of extra connection time after answering. For journalists that
is plainly worth it.

## P8: the callee's state machine

States: Idle, Ringing, Connecting, Active, and Ended (keys erased).

- Idle → Ringing on an offer received.
- Ringing → Connecting only when the user taps Accept; Ringing → Ended on decline or timeout.
- Connecting → Active when the media path is up; Connecting → Ended if it fails.
- Active → Ended on hang-up.

No media connection exists, and no media packet is parsed, before Connecting. In every state an
unexpected message is dropped and the state does not change. Only the user's tap on Accept moves a
call out of Ringing; no message from the network can.

## P8: keys, media and relays

Each call gets its own fresh keys, so recording one call's traffic and later stealing a phone does
not open earlier calls.

**Call key.** The Offer carries the caller's fresh P-384 key and ML-KEM-1024 encapsulation key. The
Accept carries the callee's fresh P-384 key and an ML-KEM ciphertext. The call key is derived from
both secrets plus an export key from the current P5 session, with label `Aldis-v1-P8-call` and a
hash of the Offer and Accept. All of these are erased when the call ends. The implementation derives
one key for each direction, and says what its export key is (`lib/aldis/README.md`, A21 to A24).

**Media encryption.** Audio and video frames are encrypted end to end with SFrame (RFC 9605), cipher
suite AES-256-GCM with SHA-512. Relays see only encrypted frames and the sizes and timings of
packets.

**Group calls.** Keys come from the group's current P6 epoch. When someone joins or leaves, the epoch
changes and so does the call key, so a person who has left cannot follow the rest of the call.

**Relays.** Every call, for every user, goes through relays (decided). Relays are dedicated servers
run by the Aldis service or by vetted relay operators; a user's phone or computer never relays
anyone else's traffic, so a journalist's call can never be traced to an ordinary user's device.
Relays are reached through P12's transports where needed. A relay learns that a call is happening
between two relay connections, not who the parties are or what is said.

**Codecs.** Audio and video decoders are the largest remaining attack surface, because they parse
attacker-controlled data. They run only after acceptance, in a separate sandboxed process, and the
aim is to replace them with Capstan implementations over time.

## P8: properties to prove

| # | Property | Statement | Proved on |
| --- | --- | --- | --- |
| P8.1 | Consent before sound | No audio or video leaves a device before its user accepts the call | Model and code |
| P8.2 | Nothing parsed before acceptance | No media connection exists, and no media packet is processed, before acceptance | Code |
| P8.3 | Totality | Every state has a defined response to every message; unexpected messages change nothing | Code |
| P8.4 | Call binding | A message for one call can never affect another | Model and code |
| P8.5 | Call-key secrecy | Relays and the server learn nothing about the call key, classically or post-quantum | Model |
| P8.6 | Forward secrecy per call | After a call ends and its keys are erased, compromise of either phone reveals nothing of it | Model |
| P8.7 | Group rekeying | A member who leaves cannot decrypt media sent after the next epoch | Model |
| P8.8 | Camera consent | Video is sent only after the user turned the camera on in that call | Code |

## Decisions

- [ ] Activation delay for new devices: 24 hours, or longer for journalist accounts?
- [ ] History transfer to a new device: off by default, with a chosen period when switched on?
- [x] Relays for every call, including the general public's: decided yes, on dedicated servers only,
  never users' devices.
- [ ] Should contacts be told when someone adds a device? It warns them of a possible takeover, but
  reveals that the person has more than one device.
