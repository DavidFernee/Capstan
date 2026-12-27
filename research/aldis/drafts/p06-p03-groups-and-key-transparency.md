# Aldis: group messaging and key transparency (P6, P3)

Status: draft, 7 December 2026.

Groups are built on MLS, the IETF's standard for group messaging, so reviewers start from a design
they already trust. Key transparency makes it detectable if the server ever hands out a false key or
adds a device to someone's account.

## Choices to confirm

These were decided while drafting, so the work could continue; each can be changed.

- [ ] Ordinary group messages signed with ECDSA P-384 only until 2030, to avoid about 4.6 KB of
  ML-DSA signature per message; membership changes use hybrid signatures from the start.
- [ ] Only admins can add members by default.
- [x] No group invite links: an admin adds only people who are their contacts, and each agrees first
  (follows from P1, 27 December 2026).
- [ ] Labelled groups default to OFFICIAL: Sensitive, matching the Anchor classification default.
- [ ] Tree heads published hourly; apps require countersignatures from at least two independent
  auditors.
- [ ] Self-monitoring pauses in dark field mode and catches up on return.
- [x] Decided: build the log's privacy function from ASD-approved parts (P-384, SHA-384) with its own
  proof in HOL4, and ask ASD in parallel whether a VRF can be approved.

## P6: foundations

Aldis groups use MLS (RFC 9420) with its P-384 / AES-256-GCM / SHA-384 cipher suite, made
post-quantum by replacing its key encapsulation with a hybrid of P-384 and ML-KEM-1024. MLS keeps a
shared tree of keys, so adding, removing or refreshing a member costs work proportional to the
logarithm of the group size, and groups of thousands stay practical.

**Hybrid key encapsulation.** Every place MLS encrypts a path secret to a member uses both P-384 and
ML-KEM-1024, combined so an attacker must break both. This follows the IETF's work on hybrid KEMs
and post-quantum MLS; the exact combiner is chosen to match whichever is standardised first.

**Signatures.** Membership changes (commits and proposals) and members' credentials carry hybrid
ECDSA plus ML-DSA-87 signatures. Ordinary chat messages are signed with ECDSA P-384 only, because an
ML-DSA-87 signature would add about 4.6 KB to every message.

That split is safe for now: forging a message needs a quantum computer at the moment it is sent, and
none exists. By ASD's 2030 cut-off, messages switch to ML-DSA signatures and the size cost is
accepted, or a lighter post-quantum scheme is adopted if ASD approves one.

**Pairwise links.** Each member's device keys come from P2's signed device list and P3's log, so a
group can never contain a device its owner did not approve.

## P6: membership and classification labels

No one joins a group without a member's signed commit, and every change is shown in the chat where
no one can miss it. This answers the 2025 case of a journalist added in error to a group of
officials, and the 2025 attacks that used doctored group invite links.

**Adding members.** Only admins can add, by default, and only people who are their contacts (P1). The
person added sees the group's name and members and joins only if they agree; until then nothing said in
it reaches them. Being in a group together does not make two people contacts: what a member says appears
in the group and nowhere else, and they cannot write to or call another member directly. Each addition shows a full-width notice in the
chat naming the new member and whether their key has been verified in person. The server cannot add
anyone, because a commit without a valid member signature is rejected.

**Invite links.** None. A link lets whoever finds it ask to reach the group, which P1 rules out. An
admin invites the person as a contact first, with a one-time invitation.

**Classification labels.** A group may carry a label, following the classification model already
planned for Capstan's Anchor framework, with OFFICIAL: Sensitive as the default for a labelled
group. A label sets rules every member's app enforces:

| Label setting | Effect |
| --- | --- |
| Verified members only | No one can be added until an admin has verified their key in person (P3) |
| Organisation only | Only accounts certified by the newsroom's own key can be added |
| No forwarding | Messages cannot be forwarded or quoted outside the group |
| Disappearing messages | Messages are erased after a set time on every device |

**Removal** takes effect in the next epoch: the removed member's devices get no keys for anything
sent afterwards, and P6.5 proves it.

## P6: metadata towards the server

The server delivers group messages but should not learn who is in a group or who sent what. Plain
MLS lets the delivery server see group ids and members, so Aldis adds three measures.

- **Sealed sending.** Messages reach the server without a sender identity, as in P7. Members prove
  they may send to the group with anonymous credentials, an approach Signal also uses for groups, so
  the server can stop abuse without learning who sent.
- **Encrypted group state.** The member list, group name and label are stored only inside MLS,
  encrypted to members. The server holds an opaque group id and a set of mailboxes.
- **Padding.** Messages are padded to fixed size buckets, so length does not hint at content.

The server still sees which mailboxes receive a given message and when. Hiding that needs mixing or
cover traffic, which belongs to P7 and P12 and is stated as a limit here.

## P6: properties to prove

MLS already has published security analyses; the new work is proving the hybrid version, the labels
and the Aldis additions in HOL4.

| # | Property | Statement |
| --- | --- | --- |
| P6.1 | Group secrecy | Only current members can read messages sent in an epoch, classically and post-quantum |
| P6.2 | Membership agreement | All members who accept an epoch agree on exactly who is in it |
| P6.3 | Sender authentication | A message is accepted only if the named member sent it in that epoch |
| P6.4 | No server additions | No one becomes a member without a commit signed by an authorised member |
| P6.5 | Removal | A removed member learns nothing sent from the next epoch on |
| P6.6 | Post-compromise security | After a compromised member refreshes their keys, the group is secure again |
| P6.7 | Forward secrecy | Erased epoch secrets protect earlier messages after a later compromise |
| P6.8 | Label enforcement | No member's app accepts a commit that breaks the group's label rules |

## P3: the log

The key transparency log is a public, append-only record of every account's identity key and signed
device list. If the server shows anyone a false key, the change is in the log for the account's
owner and for independent auditors to see. This follows CONIKS and the IETF's key transparency work,
used today by WhatsApp and others.

**What it holds.** For each account: the identity signing key, the current signed device list from
P2, and the history of both. Entries are added, never edited.

**Structure.** A Merkle tree hashed with SHA-384. Every hour the server publishes a tree head signed
with a hybrid ECDSA plus ML-DSA-87 signature. Each new head must be provably an extension of the
last one.

**Privacy of the log.** The log must not become a public list of Aldis users. Each account appears
under a label that only someone who already knows the account can compute. The standard way to do
this is a verifiable random function (VRF), but no VRF is on ASD's approved list, so the function is
built from approved parts for now, and ASD has been asked whether a VRF can be approved.

**Fetching a key.** When Alice fetches Bob's keys, the server also returns a proof that they are in
the latest tree head. Alice's app refuses keys without a valid proof against a head that the
auditors have countersigned.

## P3: monitoring, auditors and in-person checks

Three independent checks together make a false key very hard to hide: the owner watches their own
entry, auditors watch the whole log, and people who meet can compare keys directly.

**Self-monitoring.** Each user's primary device checks its own entry at every new tree head it sees.
Any key or device it did not create raises an alarm on all the user's devices at once, with a
one-tap way to revoke it. In dark field mode this pauses, and resumes with a full check of
everything missed when the journalist reconnects.

**Independent auditors.** Organisations outside Aldis, for example universities and press-freedom
groups, each keep a copy of the tree heads and check that every new head extends the last. Each
countersigns the heads it has checked. An app accepts a head only with countersignatures from at
least two auditors, so the server cannot show different versions of the log to different people
without an auditor noticing.

**In-person verification.** Two people who meet can scan each other's codes to confirm their keys
directly. A verified contact gets a visible mark, and a later change to their key clears it and
warns everyone who had verified them. Labelled groups can require this (P6).

**When the server misbehaves.** A conflicting tree head, a missing proof or an unexplained change is
treated as an attack. The app stops sending to the affected account, tells the user plainly, and
keeps the evidence so it can be published.

## P3: properties to prove

| # | Property | Statement |
| --- | --- | --- |
| P3.1 | Append-only | No accepted tree head removes or changes an earlier entry |
| P3.2 | No split views | If one auditor is honest, two users cannot both accept heads that disagree |
| P3.3 | Owner detection | Any key or device added to an account without its primary device is reported to the owner at the next check |
| P3.4 | Proof before use | No app encrypts to a key that lacks a valid inclusion proof in a countersigned head |
| P3.5 | Label privacy | The log reveals no account name to someone who does not already know it |
| P3.6 | Verification warnings | A changed key always clears its verified mark and warns those who verified it |
