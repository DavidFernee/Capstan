# Aldis: remaining protocols (P1, P7, P9 to P13)

Status: draft, 7 December 2026.

This draft completes the suite: the seven protocols not set out in full in the other drafts.

## Choices to confirm

These were decided while drafting so the work could continue; each can be changed.

- [x] Proof of work, rather than a phone number or a blind-signature token, to slow spam
  registrations, since no blind-signature scheme is ASD-approved. Decided: it runs in the background
  during setup, and everyone solves it; an invitation does not let anyone skip it.
- [ ] Message size buckets of 256 bytes, 1 KB, 4 KB, 16 KB and 64 KB.
- [ ] Read receipts and typing indicators off by default; cover traffic optional.
- [ ] Photo and video location data stripped by default, with "send original" for evidence.
- [ ] Weekly rotation of the database key, so deleted messages become unrecoverable within a week.
- [ ] A 7-day waiting period for account recovery, which users can shorten at setup.
- [ ] Message history backup off by default.
- [x] Correction to the earlier drafts: identity keys are encrypted under a key the phone's security
  chip protects, not held inside the chip, because the chips cannot hold P-384 or post-quantum keys.

## P1: identity and registration

An Aldis account is a key pair and nothing else: no phone number, email address or address book is
ever asked for. The account id is the SHA-384 fingerprint of the identity signing key, shown to
users as a short word list and a QR code.

**Registration.**

1. The new phone generates the identity keys of P4 (IKsig, IKdh, IKkem) and stores them as P10
   describes.
2. It solves a proof-of-work puzzle based on SHA-384, tuned to take a few minutes on a phone. The
   puzzle runs quietly in the background while the user sets up their profile and writes down their
   recovery code, which takes about as long, so most people never wait for it. This makes mass
   registration of spam accounts expensive without asking for any identifying detail.
3. It sends its public keys, signed with IKsig, and the puzzle solution through P12's transport.
4. The server allocates a mailbox and adds the account to the key transparency log (P3). The phone
   confirms its own entry before the account is usable.

**Names.** The name a person goes by is part of their encrypted profile (P7), which only contacts can
read. There are no usernames to look up: an exact-match lookup tells anybody who tries a name whether
it is in use.

**Finding people.** Only by an invitation, handed over in person as a QR code or sent some other way.
The address book is never uploaded, so the Intel SGX contact-discovery service Signal relies on is not
needed.

**Strangers.** Decided by David on 27 December 2026: "You won't be able to be contacted by untrusted
people unless you specifically request." The invitation is the request. There are no message requests,
and no setting that allows them.

**Invitations** (`lib/aldis/invitation.cap`, `contacts.cap`). With `id` 16 random bytes and `s` 32:

```
code   = enc(INVITATION, "Aldis-v1-P1-invitation" || id || s || end time || SHA-384(IKsig))
parcel = AES-256-GCM(s, ad = "Aldis-v1-P1-parcel" || id, prekey bundle)      left with the server, under id
knock  = enc(KNOCK, id || AES-256-GCM(s, ad = "Aldis-v1-P1-knock" || id, P4 initial message))
```

1. The bundle in a parcel holds one-time prekeys that no other invitation has offered. If none are
   left the phone makes more; it never falls back to the last-resort key.
2. The guest refuses a parcel whose identity key does not have the fingerprint in the code, then checks
   the bundle as P4 says.
3. The inviter opens a knock only under an invitation that is still out. The invitation is used up when
   the knock's own first P5 message has opened, at the same moment as the one-time prekeys. A damaged
   or forged knock uses up nothing.
4. A knock that fails anywhere gives the app one answer, "nothing", with no reason to show or to leak.

**What the server must do** (not built: there is no server yet). Hold a parcel under its id until it is
fetched or ends. Accept a knock for any id at all and answer the same way whether or not it exists.
Never offer a bundle by account.

**What this does not hide.** Whoever holds a live invitation knows the inviter exists: that is its
purpose. The server sees that some id had a parcel, a fetch and a knock, and with P12's relays not whose
they were. A person with your phone, or a contact who tells others about you, is outside this.

**Organizations.** Designed, not built. An organization on Schooner's signed list can't write to anybody
because it is listed. The owner chooses it, and the phone then sends it an invitation that only it can use.

*In the list.* Each organization's entry carries the SHA-384 fingerprint of its IKsig, and a letterbox: its
address, an ECDH P-384 key and an ML-KEM-1024 key, a number for the pair and an end date, signed by that
IKsig. The letterbox takes invitations and nothing else. The list itself is signed by two people and every
issue is published. A phone refuses an issue that is older than the one it holds, or past its end date.

*Choosing.* With `F` the listed fingerprint and `n` the letterbox's number:

```
1. new identity keys, used for this organization only
2. code     = an ordinary invitation from those keys, kept on the phone as usable by F alone
3. dh       = ECDH(new ephemeral key E, letterbox ECDH key);   (ct, ss) = ML-KEM.Encap(letterbox KEM key)
   k        = HKDF-SHA384(salt = 0^48, dh || ss, "Aldis-v1-P1-letterbox" || F || n || E || ct)
   envelope = n || E || ct || AES-256-GCM(k, ad = "Aldis-v1-P1-letterbox" || F || n || E || ct, code)
4. the envelope goes to the letterbox, through P12's relays; every envelope has the same length
5. the organization opens it, checks the parcel as any guest does, and knocks
6. the phone opens the knock only if the identity that signed the initial message inside has fingerprint F
```

| Attack | What happens |
|---|---|
| Someone reads the envelope on its way, now or with a quantum computer later | They need both of the letterbox's private keys |
| The letterbox's keys are stolen | The thief can spoil an invitation or see that one was sent. They can't become the contact: step 6 needs the organization's IKsig |
| The organization passes the invitation on | Useless to anybody else, by step 6 |
| Two organizations compare the people who chose them | The keys share nothing. What a person tells them, or an address on the internet, still can |
| The server swaps the letterbox for its own | The entry is signed inside the list, so the phone refuses it |
| The organization's IKsig is stolen | The thief is the organization until the list drops it. Phones then end the conversation |
| The list gives an organization a new IKsig | Nothing moves over by itself: phones end the old conversation and ask the owner to choose again |

Step 6 is the difference from an invitation between people, which proves who had the code and not who they
are. Here the phone knows beforehand whose key to expect, so it refuses everybody else's.

*Removing it.* The owner takes it off, or the list does: the conversation ends, and so does an invitation
still out. It can't write again until the owner chooses it again. The keys of step 1 are erased.

*When the phone's list is past its end date*, after weeks offline for example, the phone can't know who has
been taken off. So nothing from an organization rings or is shown, and none can be chosen, until a newer
issue arrives. The conversations are kept, not ended: what came in the meantime is shown if the
organization is still listed, and a notice whose own end time has passed is not.

*What it does not do.* It doesn't tell the organization which customer this is; the owner says so in the
conversation, or not at all. Anybody can put an envelope in a letterbox, so an organization must stand being
flooded with them. The identity of step 1 is in no log (P3), since nobody but the organization has any use
for it, and the organization keeps the fingerprint its first invitation gave it.

*To settle when it is built.* How long a letterbox's keys last (proposed: 30 days, and erased after another
30, the longest an invitation lives). How the organization's own staff and machines share the conversation
(P2). A proof in the state machine that a knock from another key is the same event as noise.

**Closing an account.** The primary device publishes a signed closure entry in P3, so contacts' apps
stop sending to it and nobody can reuse the account.

## P7: metadata minimisation

The server should learn as little as possible about who talks to whom, when and how much.
Encryption hides content; P7 hides as much of the rest as can be hidden without a full anonymity
network, and states plainly what remains visible.

**Sealed sending.** The sender's identity travels only inside the encrypted envelope. To stop
anonymous spam, each account holds a delivery secret that it shares only with its contacts, inside
their encrypted sessions. The server keeps a SHA-384 hash of it and accepts an anonymous message
only with the matching secret. A knock (P1) is accepted for any invitation id, with one answer for all of
them. Removing a contact replaces the delivery secret and gives the new one to everybody else.

**Separate connections.** Phones fetch their own mail over one connection and send over a different,
unauthenticated one, both through P12's relays. The server cannot tie a sent message to the sender's
mailbox by connection.

**Encrypted profiles.** Names, photos and status are encrypted under a profile key shared only with
contacts. The server never sees them.

**Padding.** Every message is padded to one of a few fixed sizes: 256 bytes, 1 KB, 4 KB, 16 KB and
64 KB. Larger content goes through P9.

**Receipts and typing.** Delivery receipts are sealed like messages. Read receipts and typing
indicators are off by default.

**Notifications.** Push messages sent through Apple or Google carry no content and no sender, only a
signal to wake up and fetch. In dark field mode push is off entirely and the app fetches only when
opened.

**Cover traffic.** Optional: the app sends dummy messages to the server at random intervals,
indistinguishable from real ones, so the timing of real messages is harder to read.

**Server records.** No IP address logs. Messages are deleted once delivered; undelivered ones expire
after 30 days, or at the field-mode return date.

**What remains visible.** The server still sees which mailbox receives each message and when. An
adversary watching the whole internet could match senders to receivers by timing. Defeating that
needs a mix network, which is out of scope for version 1 and stated as a limit.

## P9: file transfer

Files are encrypted on the sender's phone, uploaded as opaque blobs, and the key travels inside an
ordinary encrypted message. The storage server never sees a key, a file name or a file type.

**Encryption.**

1. The sender generates a random 32-byte file key.
2. The file is split into 64 KiB chunks. Each chunk is encrypted with AES-256-GCM, with its index and
   a last-chunk flag in the associated data, so chunks cannot be reordered, dropped or the file cut
   short without detection.
3. The whole blob is padded so its size falls on one of a series of steps about 5% apart, hiding the
   exact size.
4. The blob is uploaded through P12's relays under a random id. Uploads resume chunk by chunk after a
   dropped connection.
5. A P5 or P6 message carries the blob id, the file key, the SHA-384 hash of the blob, and the file's
   real name, size and type.

**Receiving.** The recipient downloads the blob through relays, checks its hash, and decrypts chunk
by chunk. Any failed chunk or missing final chunk rejects the whole file.

**Location and identity in files.** By default, photos and videos have their hidden data stripped
before sending: GPS location, camera model, serial numbers and timestamps. This matters most for
journalists, since a single photo can reveal where it was taken. A journalist who needs the
original, for evidence, can choose "send original file", after a warning that names what it
reveals.

**Previews.** Thumbnails are made by the sender. Link previews are off by default, because fetching a
link reveals the fetcher's address to that site.

**Opening files.** Images and video are decoded in a separate sandboxed process, as in P8, with
Capstan decoders replacing platform ones over time.

**Storage.** A blob is deleted once every recipient has fetched it, or after 30 days (or the
field-mode return date), whichever comes first.

## P10: storage at rest

Everything Aldis stores is encrypted under one wrapping key, and that key is protected by the
phone's security hardware. A locked phone that is seized yields nothing readable.

**A hardware limit, stated honestly.** The iPhone's Secure Enclave and Android's StrongBox chip can
hold only certain key types, mostly P-256 and AES; neither can hold P-384, ML-KEM or ML-DSA keys. So
Aldis's identity keys cannot live inside the chip. Instead they are encrypted under a wrapping key
that the chip holds or protects, which is bound to that phone and to its passcode.

**Database.** Messages, contacts and session state sit in a database encrypted page by page with
AES-256-GCM, under a key derived from the wrapping key.

**Deleted means gone.** Flash storage does not reliably erase old data, so deleting a record is not
enough. Each message has its own key, and the database key is rotated every week: pages are
re-encrypted under a new key, and the old key is destroyed by replacing the wrapping key in the
security chip, which, unlike flash storage, can erase reliably. After the next rotation, a deleted
message cannot be recovered even from a copy of the raw storage.

**App lock.** Aldis has its own PIN or biometric lock, separate from the phone's, and locks again
after a set idle time. The duress PIN from the emergency wipe lives here.

**Leaks around the edges.**

- Notifications show no names or text by default.
- On Android, screenshots and screen recording of Aldis are blocked; on iPhone, where they cannot be
  blocked, the app's preview in the app switcher is blurred.
- Text fields ask the keyboard not to learn or store what is typed.
- Aldis data is excluded from iCloud and Google backups.

**Emergency wipe.** As set out in the P4 and P5 draft: destroying the wrapping key makes everything
unreadable within milliseconds.

## P11: backup and recovery

When a primary phone is lost, the user can restore their account on a new one, but no single party
can do it for them: not the Aldis service, not a cloud provider, not one trusted contact. This
follows the Schooner recovery decisions: approved key wrapping, several factors, and no secret
sharing.

**What is backed up.** Always: the identity keys, wrapped. Optionally, and off by default: message
history, as an encrypted blob.

**The factors.** At setup the user chooses a recovery code and at least one second factor:

- **Recovery code.** 256 random bits, shown once as 24 words for the user to write down. Never stored
  by Aldis.
- **Second factor**, one or more of: a hardware security key; a trusted contact's Aldis app, which
  holds a wrapping secret and releases it only when its owner approves; or, for journalists, the
  newsroom's custodians from P13.

**Wrapping.** The identity keys are wrapped with AES-256 key wrap under a key derived by
HKDF-SHA-384 from the recovery code together with every chosen factor's secret. Recovery needs all
of them; any one alone, including the stored blob, reveals nothing.

**Waiting period.** Starting a recovery publishes a notice in key transparency (P3) and alerts every
old device still online. The restore completes after 7 days unless an old device cancels it, so
someone who has stolen the recovery code can be stopped. A user can shorten the wait at setup,
accepting that risk.

**After recovery.** The identity key is restored, so contacts keep their verified marks, but every
device key is replaced and the old devices are revoked in P3. Contacts see a plain notice that the
account was recovered on a new phone.

**What cannot be recovered.** Without the recovery code and the second factor, the account is lost
for good. That is the price of no one else being able to take it over, and setup says so plainly.

## P12: transport and censorship resistance

P12 carries everything else, and has two jobs: protect the connection, and make Aldis hard to spot
and block. The security of messages never depends on P12; if a censor breaks the disguise, it learns
that Aldis is in use but still reads nothing.

**The connection.** TLS 1.3 with a hybrid key exchange of P-384 and ML-KEM-1024, and only algorithms
Seachest implements, consistent with the Mainmast decision. There is no fallback to weaker settings;
if a network blocks this, Aldis switches disguise, never cryptography.

**Looking ordinary.** By default the connection is ordinary HTTPS to a large content-delivery
network, with Encrypted Client Hello so the name of the site is hidden. All frames inside are padded
to fixed sizes.

**When that is blocked**, Aldis tries, in turn:

1. **Unlisted relays.** Servers whose addresses are not published, handed out a few at a time by
   email or in person, and replaced when blocked.
2. **A website disguise.** Relays that serve a real, ordinary website to anyone who visits, and
   reveal the Aldis service only to a client that proves it knows a secret. A censor probing the
   server sees just the website.
3. **A random-looking transport.** A stream that looks like random bytes, built from P-384 and AES
   only, with key encoding that makes P-384 public keys indistinguishable from random.
4. **Proxies run by trusted people**, as with Signal's proxies, set up by an organisation for its own
   staff.

**No one else's device.** Every relay is a dedicated server run by Aldis or a vetted operator.
Designs that route traffic through volunteers' phones or browsers are excluded, so a journalist's
traffic can never be traced to an ordinary user's device.

**Measuring, not proving.** Whether a disguise works depends on the censor, so it cannot be proved.
The paper reports measurements from the countries that matter, in partnership with
censorship-measurement projects, and proves only that P12 never weakens the protocols above it.

## P13: newsroom sync and legacy recovery

A journalist can keep an encrypted copy of chosen conversations and files with their newsroom,
synced only when they decide. This protects the work if the phone is lost, wiped or seized, and
gives a way to recover it if the journalist dies or disappears.

**Two archive tiers.**

- **Media desk.** The newsroom's main archive server, for everyday work.
- **Secret desk.** A single laptop kept for sensitive assignments, holding its keys in its own secure
  hardware and never connected to a cloud service.

**Archives, not devices.** A desk receives an encrypted, signed copy of what the journalist chooses
to sync, encrypted to the desk's hybrid key (ML-KEM-1024 with P-384). It is not a linked device: it
never receives live messages, cannot send as the journalist, and a compromised desk cannot read
anything sent after the last sync.

**Cloud storage (optional).** A journalist may also keep the archive in a cloud storage account they
choose. The provider holds only encrypted copies, but it can see when uploads happen and roughly how
large they are, and can be compelled to hand over those records. So cloud storage is opt-in, is
switched off in dark field mode, and is never used for the secret desk.

**Write once.** Every archive, at the desks and in the cloud, is append-only. Each sync adds new
encrypted entries, signed and chained by hash to the ones before; nothing already written can be
changed or deleted, including by the journalist, the newsroom or anyone who seizes the phone. Cloud
copies use the provider's immutable-object lock where it has one, and the hash chain shows any
tampering where it does not. When an entry must be made unreadable, for example to protect a source,
its own key is destroyed by the custodians: the encrypted entry stays, but no one can open it. By
default this needs as many custodians as releasing the archive; at setup the journalist can choose a
different number.

**Sync only when chosen, never by default in the field.** Contacting a newsroom server can reveal
where a journalist is, so in dark field mode every feature that could disclose location is off: no
sync, no check-ins, no remote wipe, no location data of any kind. Sync to the media desk resumes
only when the journalist turns it on, and always through P12's relays so the newsroom's address is
not visible on the local network. The secret desk syncs only in person, over a direct local
connection, once the journalist is back.

**Legacy recovery.** Each journalist names custodians in advance, for example their editor, the
newsroom's lawyer and a family member. At setup the journalist chooses how many custodians must
agree, anywhere from one to all of them, and how long they must be out of contact first, such as 90
days past their return date. This uses approved key wrapping (the archive key wrapped under the
combined keys of every group of custodians large enough to release it), not secret sharing,
consistent with the recovery decisions for Schooner. Up to five custodians keeps this to at most ten
wrapped copies of the key.

**Limit.** Anything written after the last sync exists only on the phone. If that phone is wiped, or
never found, it is gone. A phone found years later stays unreadable without its owner, by design.

### The mechanics

**Pairing a desk.** Done once, in person. The journalist's phone scans a code on the desk, and the
two run P2's exchange and six-word check. The desk's hybrid public key (P-384 and ML-KEM-1024) is
then pinned on the phone. A desk is never added remotely.

**An archive entry.**

1. The phone gives each entry (a conversation segment or a file) its own random AES-256 key and
   encrypts it with AES-256-GCM.
2. It wraps that entry key with AES-256 key wrap under the journalist's archive key.
3. It signs the entry with the identity key and links it to the previous entry by a SHA-384 hash
   chain.
4. It encrypts the bundle to the desk's public key and sends it.

**Two stores at each desk.** Encrypted entries go to write-once storage, which nothing can alter.
The wrapped entry keys go to a separate, small key store that can be changed. Destroying an entry's
key in the key store therefore makes that entry unreadable while the write-once store stays
untouched. The key store is itself backed up between the desks.

**The archive key.** Held on the phone, and also wrapped for the custodians: for every group of
custodians large enough to release the archive, a copy wrapped under a key derived from all of their
keys together. The wrapped copies sit in the key store.

**Release.** When the journalist has been out of contact past their chosen period, the desk lets
custodians begin a release. Enough custodians each approve on their own devices; together their keys
unwrap the archive key, which unwraps the entry keys. Every release and every key destruction is
recorded in the hash chain, signed by the custodians who approved it.

**Transport.** The media desk syncs through P12's relays, only when the journalist turns sync on.
The secret desk syncs only in person, over a cable, so it needs no network connection at all.

## Properties to prove

| # | Property | Statement |
| --- | --- | --- |
| P1.1 | No identifier required | Registration completes with nothing but key material and a proof of work |
| P1.3 | Contact only by invitation | Without the owner's own invitation, no sequence of messages makes anybody a contact or has a first message read |
| P1.4 | One invitation, one person | An invitation that was used, withdrawn or has ended lets nobody in |
| P1.2 | Account ownership | No entry for an account reaches the log without its identity key's signature |
| P7.1 | Sender anonymity | Given relayed connections, the server cannot link a sealed message to its sender's account |
| P7.2 | Size hiding | Messages of different lengths within one size bucket are indistinguishable to the server |
| P9.1 | File integrity | A file is accepted only whole, unaltered and in order |
| P9.2 | File secrecy | The storage server learns nothing but the padded size |
| P9.3 | Hidden data stripped | No photo or video leaves the phone with location data unless the user chose "send original" |
| P10.1 | Locked seizure | Nothing is readable from a locked phone without its passcode or the chip's cooperation |
| P10.2 | Deletion | A deleted message is unrecoverable after the next key rotation |
| P11.1 | No single recoverer | No party holding fewer than all chosen factors can restore an account |
| P11.2 | Visible recovery | Every recovery is announced in P3 at least the chosen waiting period before it completes |
| P12.1 | Transport neutrality | No choice of transport or disguise weakens any protocol above P12 |
| P13.1 | Archive integrity | No entry can be altered, removed or reordered without the hash chain showing it |
| P13.2 | Release threshold | No group of custodians smaller than the chosen number can open the archive |
| P13.3 | Destruction | Once an entry's key is destroyed in every key store, the entry cannot be opened |
