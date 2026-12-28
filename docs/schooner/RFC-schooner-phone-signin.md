# RFC: Signing in to Schooner with a phone, and on machines without a keyboard

- **Status:** Draft. PH-D1 to PH-D5 are David's decisions; everything else is proposed. The exchange of §4 is implemented and tested in software, both ends ([`lib/schooner/phone.cap`](../../lib/schooner/phone.cap)). PH-O1 to PH-O6 are proved for a model of it, not for the code (§4.5). There is no radio or app
- **Date:** 27 December 2026
- **Programme:** Schooner
- **Amends:** [identity](RFC-schooner-identity.md) (§4 stages 2 and 4, §5, §6 factor R3, §8)
- **Builds on:** [session](RFC-schooner-session.md) §3 (trusted path), Shackle ([SHACKLE-FIDO-RFC](../architecture/SHACKLE-FIDO-RFC.md)),
  Seachest, [approved cryptography](../architecture/CRYPTOGRAPHIC-ADMISSIBILITY.md)

## 1. Summary

The identity RFC says how a person signs in to a computer with a security chip and a fingerprint reader.
It does not say what happens on a computer with no reader, on a television with only a remote, or on a
device with no screen, and its installer would refuse every Mac with Apple silicon. This RFC fills those
gaps and adds Schooner's own phone app.

The app is **an extra**. No machine needs it: everything it does, a security key can do too.

This covers PCs, Macs, televisions and other devices. It gives no authority over a robot. In particular,
the app cannot restart a stopped robot, whose reset belongs to a control a person touches.

## 2. Decisions

| ID | Decision |
|---|---|
| PH-D1 | Schooner has its own phone app for signing in, as an extra that no machine depends on. **David, 27 December 2026.** |
| PH-D2 | No PIN anywhere, including one that a security key checks inside itself. This answers the identity RFC's Q2: ID-D1 rules it out (§8). **David, 27 December 2026.** |
| PH-D3 | A television with nobody signed in plays broadcast channels, and shows nothing personal (§5). **David, 27 December 2026.** |
| PH-D4 | Whoever sets a machine up is its first administrator, and can make other people administrators with their own approval (§9a). **David, 27 December 2026.** |
| PH-D5 | Hardware we deploy has a face camera that a photo cannot fool, never only an ordinary webcam (§8a). **David, 27 December 2026.** |
| PH-P1 | *Proposed.* A key that can be copied to a cloud account is not a Schooner factor (§3). |
| PH-P2 | *Proposed.* A Mac's own security chip is accepted as a hardware root of trust, once Schooner can drive it (§7). |
| PH-P5 | *Proposed.* The face camera must measure depth, be built in, and match inside its own hardware. Infrared alone is not enough (§8a). |
| PH-P4 | *Proposed.* On a machine with no fingerprint reader, a security key with its own reader supplies the biometric (§8). This answers the identity RFC's Q1. |

## 3. Why not the phone's own passkeys

A passkey is a good factor when its key cannot leave the device. The passkeys that phones make by
default are copied between a person's devices through an Apple, Google or other account.

- **It breaks ID-D3 and ID-D6.** Whoever takes over that account may obtain the key, so an identity
  provider alone could supply a sign-in factor.
- **NIST draws the same line:** syncing "violates the non-exportability requirements of AAL3"
  ([SP 800-63B-4][syncable]).
- **Another app cannot offer an uncopyable one on an iPhone.** An Apple engineer wrote in June 2026 that
  "a device-bound credential is not a passkey and cannot be returned as part of a credential provider
  extension" ([Apple forums][apple]).

WebAuthn marks a copyable credential with its backup-eligible flag (BE). Under PH-P1, Schooner's sign-in
refuses to enrol a credential with BE set. The refusal is part of the sign-in service, with no setting.
Shackle already refuses a credential whose BE flag changes after it is enrolled.

An app of our own can create a key in the phone's secure hardware directly, limited to the face or
finger enrolled when it was made, with no passcode alternative ([Apple][flags]). The key is then
something the person has, released by something they are: two factors on one device.

It also helps with ASD's end date for ECDSA (ISM-0475, end of 2030). Apple's Secure Enclave offers
ML-DSA-87 to apps ([CryptoKit][enclave]), and Android 17's Keystore does too ([Google][android]).

## 4. The exchange between phone and machine

### 4.1 What each side holds

- **The machine** holds its device key (identity RFC §4 stage 3), and for each enrolled phone its public
  key, its name and the date it was enrolled.
- **The phone** holds one signing key per person per machine, in its secure hardware, and each machine's
  public key and name. A separate key for each machine means two machines cannot tell that they know the
  same phone.

### 4.2 Enrolment

A phone is enrolled only from a session that is already signed in with both factors, on the trusted
path, or by the installer. The machine shows a code holding its public key's digest and a one-time
secret. The phone scans it, so each side learns the other's key over a channel an attacker on the network
is not part of. The new phone then appears in the list of factors, and the event is recorded.

**The person confirms the new phone.** Somebody else in the room could read the code first and answer it
with their own phone. So the machine and the phone each show six digits, and nothing is added until the
person says on the trusted path that they are the same. The digits come from the statement the phone signed (§4.4) and
from a random number. The machine commits to that number in its signed message, and reveals it only after it
has taken the one answer it will accept. An attacker therefore cannot try answers until the digits match:
a wrong phone matches by chance, one time in a million. An unconfirmed phone is dropped after two minutes.

The digits are read, not remembered or typed, and they open nothing. They are neither a PIN nor a code
of the kind dropped on 8 December.

### 4.3 Sign-in

1. The machine draws a fresh 32-byte challenge and a one-time secret, and shows them as a code on the
   trusted path. The code lasts 60 seconds and works once.
2. The phone scans the code and answers over **Bluetooth Low Energy only**. There is no internet path and
   no relay server, so the phone must be within radio range.
3. The two agree on a session key with Seachest's hybrid key establishment (ECDH P-384 with ML-KEM-1024).
   The one-time secret and the machine's long-term key are bound into it. The phone's key is bound by
   the signed statement instead, because the machine learns which phone is answering only from the answer.
4. The machine signs its side. The phone checks that signature against the key it enrolled, and shows the
   machine's enrolled name with the request. The words come from the request's type, never from text
   the machine sends.
5. The person presents a face or finger. The phone signs the statement in §4.4.
6. The machine opens the answer, uses up the challenge, then checks the signature and every field. An
   answer that does not open changes nothing, so noise on the radio cannot use up a code. One that does
   open came from somebody who read the code, so the code is used up even if the signature is wrong.

A first enrolment cannot be mistaken for a sign-in, because the request's type is in the signed statement.

### 4.4 The signed statement

One fixed-length binary form, with no optional fields and no version negotiation:

| Field | Bytes | Stops |
|---|---|---|
| Label `schooner-phone-v1`, padded | 32 | a signature being used in another protocol |
| Request type (sign in, enrol, open a site; recover is not built) | 1 | one kind of approval serving as another |
| SHA-384 of the machine's public key | 48 | use at another machine |
| SHA-384 of the phone's public key | 48 | claiming another phone's approval |
| Challenge | 32 | replay |
| SHA-384 of what is approved: the site's name, or nothing for the other types | 48 | approval of one site serving for another |
| SHA-384 of the key-establishment transcript | 48 | a middleman joining two conversations |

It is signed with ML-DSA-87, with ECDSA P-384 beside it where the phone's hardware holds such a key.
**Open:** the Secure Enclave's only ECDSA curve is P-256, so a hybrid as Seachest defines it cannot be
made inside an iPhone's hardware. The choices are ML-DSA-87 alone, or beside P-256.

The library signs with ML-DSA-87 alone until this is settled.

### 4.5 Properties to prove

Over a model in which the attacker controls every message:

| ID | Property |
|---|---|
| PH-O1 | The machine accepts only if the enrolled phone signed this challenge, for this machine and this type of request. |
| PH-O2 | Each challenge is accepted at most once, including when two answers race. |
| PH-O3 | An attacker without the phone's key gains nothing by relaying, reordering or repeating messages. |
| PH-O4 | No sequence of messages leads to acceptance with fewer factors. The protocol has no message that asks for one. |
| PH-O5 | A phone is added only after the person confirms it, and a phone other than theirs shows the same six digits with a chance of at most one in a million for each attempt. |
| PH-O6 | The machine opens a site only if the enrolled phone's holder was shown that very site, for this challenge and at this machine. |

**Proved, for a model.** [`PhoneSignin.lean`](../../verification/lean/CapstanVerification/PhoneSignin.lean)
proves these in Lean, for any number of machines, phones, codes and approvals:

| Property | Theorem |
|---|---|
| PH-O1 | `signed_in_was_approved`, `accepted_was_approved` |
| PH-O2 | `code_taken_once`, `approval_taken_once` |
| PH-O3 | `approval_taken_once`, and `unread_code_is_safe` for a code nobody else read |
| PH-O4 | No theorem of its own: no message asks for fewer factors, and PH-O1 covers every answer that is taken |
| PH-O5 | `added_phone_is_own`, and `reveal_unknown` for the number behind the digits |
| PH-O6 | `opened_was_approved`; `approval_taken_once` says that the approval serves for no other site |

`sign_in_happens` and `opening_happens` show that the model is not empty: a phone can be added, then sign in or open a site. The attacker
reads and replaces every message, reads any code, and owns any number of other machines and phones.

**What the proof does not show:**

- **That the code matches the model.** `lib/schooner/phone.cap` is tested against §4, not proved.
- **That the cryptography is sound.** The model takes signatures, sealing and digests as ideal.
- **That six digits are enough.** The model compares the whole digest. One in a million follows from cutting
  it to six digits, with `reveal_unknown` ruling out a search beforehand. That step is argued, not proved.
- **Who is an administrator.** The model says whose phone approved. That the phone is an administrator's is a rule of the
  approver (§9a.1), which is tested.
- **That a face or finger was presented.** An approval in the model is the phone's holder approving.

`tests/schooner/phone_model.py` checks the same properties by search within small bounds, and shows that
six weakened exchanges are each broken.

**What no proof of messages can cover.** Being in radio range is a physical fact, not a property of messages: an
attacker with a radio near each person can still carry the signal between them. Showing the machine's
name, and asking for a face or finger each time, is the remaining protection.

### 4.6 What is left out

| Left out | Why |
|---|---|
| "Approve?" messages sent to the phone | People approve them out of habit. NIST does not count them as phishing-resistant ([SP 800-63B-4][auth]). The machine must start every sign-in, with a code on its own screen. |
| Typed codes | Dropped by David on 8 December 2026. |
| Moving the key to a new phone, or backing it up | It would then be a copyable key (§3). A new phone is enrolled afresh. |
| Remembering a phone so that no face or finger is needed | It would drop a factor. |
| A server of ours | It would be a party whose compromise matters (G3), and sign-in would need the internet (G4). |

The IETF's guidance on signing in across devices uses a television's code relayed to a victim elsewhere
as its first example of attack, and says that implementers should include proximity among the defences
([RFC 10027][rfc10027]).

**Why not FIDO's own phone protocol.** CTAP 2.3's hybrid transport is close to this and also checks
proximity by Bluetooth. It is not used because the phone's end is the phone maker's, so it offers
copyable passkeys on an iPhone; its fallback runs through a relay on the internet; and it needs
HMAC and HKDF beyond the exception David allowed for security keys. This is revisited if phones offer
uncopyable keys through it.

## 5. Each kind of machine

| Machine | Everyday sign-in | Without the app |
|---|---|---|
| PC with a fingerprint reader, or a face camera that passes §8a | The reader or camera, and the PC's root of trust (identity RFC §5) | unchanged |
| PC with neither, even if it has a webcam | The app, or a biometric security key | Biometric security key |
| Mac | A biometric security key or the app; Touch ID later (§7) | Biometric security key |
| Television | The app scans the television's code | Biometric security key in its USB port (§8) |
| Device with no screen | Nobody signs in on it (§6) | Enrol it from a Schooner computer |

**Televisions.** The remote is never used to enter anything about identity. The code is drawn by the
trusted-path domain. A television needs a hardware root of trust like any other machine.

*Nobody signed in (PH-D3).* A television stands in a shared room, and people expect it to turn on. That
state is a session with no person: it holds the tuner and the screen, and no capability to personal
data, purchases, messages, settings or the home network. So nothing is unlocked with fewer than two
factors, because nothing personal is reachable.

*What it costs.* The tuner's software reads broadcasts before anyone has signed in, so a hostile broadcast
can reach it. It must be a program of its own, holding the tuner and the screen and nothing else.

*Two people.* Each signs in as themselves, and a session ends when that person signs out, another person
signs in, or the television is off for a set time.

## 6. Devices with no screen

A lamp, a lock or a sensor has nobody at it to sign in. It obeys only machines its owner has enrolled.

- **It arrives with no account and no shared key.** Its root of trust makes its key at manufacture, and
  the box holds a label with that key's digest and a one-time secret.
- **Claiming it** takes the label and a press of a button on the device, from the app or a Schooner
  computer whose owner is signed in with both factors. The label works once.
- **After that** it accepts only its owner's enrolled machines. Orders are signed or arrive on an
  authenticated channel (NS5).
- **A factory reset** needs a long press. It erases the volume key first, so it never opens what the
  device held. The device can then be claimed again with its label.
- **For organisations** with many devices, the FIDO Alliance's Device Onboard protocol hands ownership over
  without anyone touching each one ([FIDO][fdo]). Whether to support it is left for later.

**Open:** a label that works again after a reset means that somebody who holds the device can take it
over. They gain a device, never its data. A recorded owner that survives a reset would stop resale
of stolen devices, but would also stop honest ones.

**Also open: several people in one home.** This section assumes one owner. A home needs equal owners,
residents who use a device without managing it, guests whose permission ends, and a safe way to remove a
person, because home technology is used to control partners. The home design proposes rules for these.

## 7. Macs

Identity RFC §4 stage 2 requires TPM 2.0 on ARM64. Macs with Apple silicon have none, so the installer
would refuse them all. Under PH-P2, stage 2 also accepts Apple's Secure Enclave once these are shown:

1. Schooner can make and use a non-exportable key in it.
2. The volume key can be released only to Schooner's own measured boot.
3. Touch ID's answer can be tied to the use of that key, and is not only a yes that software could forge.

None of the three is shown. The only Touch ID support outside macOS that we found is one person's work on
the 2020 MacBook Air, which reports matching inside the Enclave but does not say whether keys are tied to
the match ([PlumTouch][plumtouch]). Until then, Schooner on a Mac runs in a virtual machine for
development and is not a supported installation. A security key or phone does not remove the need for
a root of trust.

## 8. No PIN, on a security key or anywhere else

Under PH-D2 nothing in Schooner is memorised, with no exception. For a security key with a fingerprint
reader, that means:

- **Schooner never asks for a security key's PIN and never sends one.** It asks only for the check the
  key makes with its own reader. There is no setting for this.
- **A key that has a PIN set is refused at enrolment,** because the key itself would then accept the PIN
  in place of a finger. The key reports whether one is set (CTAP `clientPin`).
- **A key that falls back to a PIN later is refused too.** The person uses another factor or recovers.

Some keys allow this and some do not, from their makers' own pages. None has been tried with Schooner.

| Key | Without a PIN |
|---|---|
| Feitian BioPass | Its manual offers "Fingerprint Only" when the key is first set up ([Feitian][biopass]) |
| AuthenTrend ATKey.Pro | Enrols a finger on the key itself, "with no app, device, or internet connection required"; the page does not mention a PIN ([DigiKey][atkey]) |
| Yubico YubiKey Bio | Not usable: needs a PIN to enrol a finger, and asks for it after three failed touches ([Yubico][bio]) |

**What this costs.** Somebody who can use neither a fingerprint nor their face cannot sign in to Schooner.
NIST requires that an alternative to biometrics always be offered, so Schooner does not meet that
requirement. Two security keys used together would memorise nothing, but both are things a person has, so
they are one kind of factor and not two. That is recorded here and not proposed.

## 8a. Signing in with a face

An ordinary webcam sees a flat picture, so a photo can pass for a person. David decided that the hardware
we deploy will not rely on one (PH-D5). The same test applies to every machine. *Proposed (PH-P5),* a face
camera is accepted, for signing in and for administrator actions, only if all of these hold:

1. **It measures depth.** Printed and on-screen pictures have none, which is Apple's stated reason for using
   it ([Apple][faceid]).
2. **It matches inside its own hardware,** as identity RFC §4 stage 4 already requires. The answer is signed
   by that hardware and bound to the request, so ordinary software cannot forge a yes.
3. **It is built in.** A face camera plugged in by USB is never accepted.

Infrared alone fails the first test. In 2021 CyberArk signed in to Windows with a device that posed as a USB
camera and sent one captured infrared picture of the person's face, followed by a black one
([CyberArk][hello]).

**What it costs.** Many PCs sold with infrared face sign-in will not be able to use it in Schooner, and a depth
camera with matching of its own costs more to build in. On those PCs people use a fingerprint reader, a security
key with its own fingerprint reader, or the phone app. We have not chosen or priced a camera.

## 9. Recovery

The security key together with an enrolled phone is factors R1 and R3 of identity RFC §6, so the two recover
a machine without any outside account. Neither does it alone.

The phone may serve as factor R3, the second device of identity RFC §6. Everything there still holds:
any two of three recover, and no single one does.

| Lost | What still works | Next step |
|---|---|---|
| Phone | The machine's own sign-in and the security key | Remove the phone at once and enrol the new one, which takes a day |
| Security key | The machine's own sign-in and the phone | Remove the old key at once and enrol a new one, which takes a day |
| Machine | Its data stays locked | Recover onto a new one with the phone and the security key |
| Two at once | Usually nothing | The data may be lost for good; the installer says so |

A person whose only everyday factor is the phone, on a computer without a reader, must keep the security
key to hand. The installer makes the key compulsory already.

## 9a. Administrator actions

David asked on 27 December 2026 that opening a site off the browser's trusted list be "an admin action",
not easily done. This section says how such an action is approved. **PH-D4 is decided and the rest is
proposed. §9a.2 says what is built.**

- **An administrator is a mark, not an account.** It is kept with a person's enrolment on one machine and
  names the types of request they may approve. It gives no access to other people's data and no right that
  implies the rest. The person still works as themselves.
- **Every action is approved afresh,** with both factors, on the trusted path: the machine's own reader, a
  fingerprint security key or the phone. Being signed in is not enough, and an approval is not remembered.
- **Each kind of action is its own request type.** The first is *open an untrusted site*. An approval of one
  type never serves as another, as in §4.4.
- **The statement has a field for it,** 48 bytes, present for every type: SHA-384 of what is being approved.
  For a site it covers the exact host. David decided on 28 December 2026 that an approval is for one site,
  so there is no value that means "any site". For a sign-in it covers nothing.
- **The phone shows the host.** This is the one exception to the rule that no text from the machine is
  shown. The host is signed by the machine, sent in its ASCII form with a fixed longest length, and shown
  apart from the app's own words, so a site's name cannot pass as an instruction.
- **Closing the sheet closes the request,** so an approval that arrives late is refused. An approval of a site
  lasts as long as the untrusted window it opened, and no longer.
- **Who is first (PH-D4).** The person enrolled by the installer has the mark. They can give it to somebody
  else, which is itself an administrator action. The cost, which David accepted: if they are away and have
  given it to nobody, nobody can approve.
- **Adding a way to sign in, or an administrator, takes a day** (DU-D4, [silent call for help](RFC-schooner-duress.md) §5;
  current thinking, which usability may change).
  Removing one is immediate.
- **Changing a setting is an administrator action.** David said on 27 December 2026 that some settings may be
  made friendlier later, "but it'll be admins". *Proposed:* an administrator chooses only among settings
  Schooner ships, and every one of those has to be safe. None turns off a factor, adds a password or PIN, or
  lets the ordinary browser window open an unlisted site.
- **The last mark on a machine cannot be removed.** *Proposed.*

### 9a.1 How an approval reaches what it opens

**Proposed, agreed with the kernel's and the browser's designs, partly built (§9a.2).** It needs changes to the kernel's plan, which belong to the
robot edition's design (`RFC-schooner-robot.md`) and the network plan (`RFC-schooner-network-plan.md`, on its own branch).

*The problem.* In the first version of the browser's untrusted window, the desktop tells the network program
which site was approved. The desktop is a large program that draws everything. If it were taken over, it could
name a site that nobody approved.

*The answer.* The desktop only asks. A small program of its own, the **approver**, checks the person and is the
only one that can say yes.

| Step | Who | What |
|---|---|---|
| 1 | the desktop | asks the approver for one named action, such as *open this host*. This carries no authority |
| 2 | the approver | takes the whole screen, the keyboard and the pointer, shows the action and the exact host, and starts a new check |
| 3 | the person | uses the finger, face, security key or phone. A touch that began before step 2 does not count, and a face counts only after a press on the approver's screen, because looking is not agreeing |
| 4 | the approver | only after both factors pass, has the untrusted window started afresh and is told the start's number |
| 5 | the approver | sends the network program the host and that number |
| 6 | the network program | lets that one start reach that one host, and accepts approvals from nowhere else |

**What proves that the check happened** is where the message came from. The kernel marks every message with its
sender, which no program can choose, and the plan lets the approver alone use that door. Nothing passes through
the desktop that it could copy, keep or send again, so there is no token to steal. Inside the approver, the
function that sends an approval takes a value that only a passed check can make, as `PhoneSignedIn` is
made today, and uses it up.

Rules:

1. **One approver, and no other way.** A plan with something to approve and no approver is refused. So is one that links
   any other program to a door for approvals. The desktop loses its link to that door and its right to start the window afresh.
2. **While the approver asks, the whole screen and all input are its own.** It has a screen's worth of pages that no
   other program can write. The kernel shows those in place of the desktop's, and sends every key and pointer event to
   the approver alone. Otherwise a taken-over desktop could show one host and ask for another, or press the
   answer itself. The desktop comes back when the approver has finished or its 60 seconds are over. A plan whose approver has no screen is refused.
3. **One request at a time,** for 60 seconds at most, and one for each press that the kernel itself saw. The press that
   allows the window to start is one that the kernel gave to the approver. So the desktop cannot
   wear a person down with requests, and the kernel's rule of one start for each press stays.
   After two refusals in a row the approver takes no request for five minutes, because ordinary use gives a
   taken-over desktop many presses. *The two numbers are our choice.*
4. **Nothing counts in the first second.** A taken-over desktop could time its request so that the approver's screen appears just
   as the person presses or touches something else. So the kernel holds back all input for about a second after that screen
   is shown, and until every key and button is up. The approver holds the reader to the same rule.
   The second runs from when the picture is really on the display, so the board has to say when that is. Input
   from before a switch is dropped, and a key held across one counts for neither side, both on the way in and on the way back.
5. **One kind, one service.** Each kind of action has one service that carries it out, a door of its own to that
   service, and a message of its own form. A service refuses every other kind. Adding a kind means changing the plan's rules.
6. **What the approver keeps itself needs no message.** Enrolments and administrator marks are its own records.
   No other program can change them, and none can ask it to do so without a check.
7. **An approval is used once and is for one thing.** For a site, that is one start of the window. If the window has started again
   meanwhile, the number no longer matches and the approval is worth nothing.
8. **The desktop learns only yes or no.** It is not told which factor was used, or why something was refused.
9. **Taking away needs no check.** The desktop may ask the approver to close the window, which starts it afresh with no site.

What the approver shows, agreed with the browser's design:

- The whole host, however long, never cut short with dots, with the part that says who owns it in bold.
- If the untrusted window is already open, that agreeing replaces everything in it.
- To somebody who is not an administrator, who can approve, and nothing to agree to.
- A way out, always there, and the choice in focus.

After a no, or after 60 seconds, the browser goes back to its page for a site that is not on the list, without a reason.

| Kind of action | Carried out by | Says |
|---|---|---|
| Open a site that is on no list | the network program | the host, and the window's start |
| Make or remove an administrator | the approver itself | the person, on this machine |
| Add or remove a way to sign in | the approver itself | the key or phone, and whose |
| Change a setting | the program that keeps settings | the setting, and one of the safe values that Schooner ships |

**What this does not cover.**

- *A taken-over approver* could approve anything. It is kept small, never shows or opens anything from a
  site, and holds no network link.
  Having the network program check a signature as well would not help yet: with a built-in reader the approver
  itself asks the machine's chip to sign. It would help once every reader signs for itself. Until then the message has no field for a signature, because one that nothing checks would only mislead.
- *A person who approves without reading.* The host is always shown, but nobody can be made to look.
- *A taken-over desktop* can still refuse to ask, or ask for the wrong host and hope. The
  approver's screen and the phone then show the wrong host.
- *A look-alike.* The desktop can draw a copy of the approver's screen. It gains no approval by it: the copy cannot reach
  the finger or face reader, the security key or the door for approvals, and there is no password to type into it. It can
  still mislead somebody about what has happened. A strip that is always the approver's would show the
  difference, but takes screen from everybody all the time, and a thin one could not hold a long host. We leave it out.

- *Schooner in a window on a Mac.* There the picture, the keys and the switch pass through our program on the Mac and through
  macOS, and another Mac program could draw a window that looks like the approver. The promise holds only where Schooner runs the machine itself.

The cost is one more program, memory for a second screen (about 4 MiB at 1280 by 800, 16 MiB for the sharp picture on the Mac), a screen that is
taken over for a moment, and one more check by finger, face or key for each site.

Before it is called done, tests should show that a desktop which sends random requests never gets a site approved, that each
missing piece makes the plan refuse to start, and that an approval is refused when it is late, used twice, for another start or of another kind.

### 9a.2 What is built

| Part | Where | State |
|---|---|---|
| Opening one site, approved by phone | `lib/schooner/phone.cap` | both ends in software, tested; PH-O6 proved for the model |
| The approver's rules | `lib/schooner/approver.cap` | tested with a real exchange and a desktop that has been taken over |
| Its own screen and input, and the door for approvals | the kernel (`kernel/helm/attention.cap`, `RFC-schooner-robot.md` §9.5) | tested on emulated boards |
| The network program's side | `kernel/network_stack.cap` | tested with an approver of its own (`tests/helm/internet.py`), not yet in one image with this one |
| The approver as a program | `kernel/approver.cap`, and `kernel/helm/consent.cap` for the desktop | runs on the emulated ARM board (`tests/helm/approve.py`). **The person and both phones there are simulated,** the phones inside the approver's own memory, and the network program is a stand-in |
| Its picture, with the code to scan | `lib/schooner/approver_screen.cap`, `lib/schooner/scan_code.cap` | drawn and tested on an ordinary computer; not yet on the emulated board's screen, nor read by a real phone's camera |
| Finger and face readers, security keys, radio | nowhere | need drivers |
| Making or removing an administrator, settings | nowhere | each needs its own request type |

An administrator's mark is on a phone's key, not on the name it was given, so another phone added later under the same name
does not inherit it. The first mark goes to the first sign-in, once in the life of the machine. Neither the marks nor the phones are stored yet.

## 10. The app itself

- **Two apps,** for iPhone and Android, because each phone's secure hardware is reached through its
  maker's own interfaces. Capstan does not build phone apps yet. Until it does, a thin part in Swift and
  Kotlin calls the hardware and the camera, and everything that decides anything is Capstan.
- **The Swift and Kotlin parts are trusted code.** They are kept small and listed in the trusted base.
- **Phones too old** for hardware ML-DSA-87 are refused, not served with something weaker.
- **An update through an app store** could carry a harmful version. The key cannot be read even then, but a
  harmful app could misdescribe a request. Reproducible builds and a published log are the defence
  (boot and supply RFC §3).

## 11. Order of work

1. **PH-1** Signature checks in Shackle joined to Seachest, against the W3C's published examples.
2. **PH-2** The statement and exchange of §4 as a Capstan library, with both ends tested in software. *Done:
   `lib/schooner/phone.cap`, `tests/schooner/`. Recovery (§9) is not in it.*
3. **PH-3** Proofs of PH-O1 to PH-O6, and an outside review of the protocol. *Proved for a model (§4.5).
   No outside review yet, and no proof that the code matches the model.*
4. **PH-4** Sign-in on an emulated computer, with the root of trust and biometric simulated and labelled so.
5. **PH-5** Security keys over USB, when Schooner has USB.
6. **PH-6** The app, and Bluetooth in Schooner. The television's sign-in screen follows.

[syncable]: https://pages.nist.gov/800-63-4/sp800-63b/syncable
[auth]: https://pages.nist.gov/800-63-4/sp800-63b/authenticators
[apple]: https://developer.apple.com/forums/thread/829541
[flags]: https://developer.apple.com/documentation/security/secaccesscontrolcreateflags
[enclave]: https://developer.apple.com/documentation/cryptokit/secureenclave
[android]: https://blog.google/security/security-for-the-quantum-era-implementing-post-quantum-cryptography-in-android/
[rfc10027]: https://www.rfc-editor.org/rfc/rfc10027.html
[fdo]: https://fidoalliance.org/device-onboarding-overview/
[plumtouch]: https://github.com/B4nJuice/PlumTouch
[faceid]: https://support.apple.com/102381
[hello]: https://www.cyberark.com/resources/threat-research-blog/bypassing-windows-hello-without-masks-or-plastic-surgery
[biopass]: https://www.ftsafe.com/download/files/FIDO/Manual/BioPass%20FIDO2%20Manual.pdf
[atkey]: https://www.digikey.ca/en/product-highlight/a/authentrend/fido-biometric-security-keys
[bio]: https://docs.yubico.com/hardware/yubikey/yk-tech-manual/bio-specifics.html
