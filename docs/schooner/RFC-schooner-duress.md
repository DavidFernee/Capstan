# RFC: Schooner's silent call for help

- **Status:** Draft. DU-D1 to DU-D4 are David's decisions; everything else is proposed. All of it,
  the decisions included, is current thinking and not final: David said on 27 December 2026 that usability
  has to be worked out and that this may change. **Not to be built until then.** Nothing here is
  implemented or proved.
- **Builds on:** [identity](RFC-schooner-identity.md), [phone sign-in](RFC-schooner-phone-signin.md),
  [session](RFC-schooner-session.md), [agents](RFC-schooner-agents.md), [audit](RFC-schooner-audit.md)

## 1. Summary

Somebody forced to open Schooner uses a signal they chose beforehand. Schooner opens as usual and quietly
alerts a person they trust. The attacker is assumed to have read this document. So the design has two
halves: nothing shows whether a signal was used, and forcing somebody gains little.

It applies wherever a person signs in. It gives no authority over a robot.

## 2. Decisions

| ID | Decision |
|---|---|
| DU-D1 | It is on by default for everyone, so finding it tells an attacker nothing. **David, 27 December 2026.** |
| DU-D2 | Only the person's own signal sends the alert. Capstan AI does not judge whether somebody is under duress. **David, 27 December 2026.** |
| DU-D3 | For now the alert goes to a chosen person, who rings Triple Zero. David may revisit this. **David, 27 December 2026.** |
| DU-D4 | The most valuable actions wait a day, for everyone (§5). **David, 27 December 2026.** |

## 3. The signal and the alert

- **At setup** everybody enrols at least three fingers where the machine reads fingers, and is asked for a
  signal and for one or two people to alert. Either can be left blank.
- **Two kinds of signal,** and a person can use both: a finger they never normally use, or an ordinary act soon
  after opening, such as opening a photo they chose. The second works with a face, the phone app or a
  security key.
- **The act is not a memorised factor** of the kind ID-D1 rules out: it opens nothing.
- **The alert** holds the person's name, the time and an address they typed beforehand. It says not to ring or
  message them, and to call Triple Zero. It holds no tracking.
- **A small fixed service sends it,** holding one capability: to send that one prepared message. It is not an
  agent, because every working agent is shown on the screen (agents RFC §8).
- **Who receives it** is kept apart from the signal and the opening, so DU-D3 can change without touching them.
- **After a signal,** what normally waits a day stays shut, and changes to the signal or the people alerted are
  ignored. The screen says what it always says. *Open:* how long this lasts.

## 4. What must look the same

| An attacker might | Rule |
|---|---|
| Ask to see the setting | One page, the same for everyone. It can be set again and never read back, even by its owner |
| Count fingers or look for a contact | No finger or contact is marked |
| Read a backup or the history | Every opening writes one sealed entry of one size |
| Watch the network | Every opening sends one sealed message of one size |
| Measure time or work done | Every opening does the same work |
| Ask Capstan AI | It is never told, and explains the feature in the same words to everyone |
| Force a second opening with another finger | It opens the same way, and one use of the signal is enough |

There is no switch and no practice button. A switch could be read, and practice could be started first so
that a real alert looked like a test. To test it, the owner warns their contact in person and uses the signal.

**Open:** where the network message goes when nobody was named. Schooner has no server of its own.

## 5. What waits a day

Under DU-D4 these take a day for everybody, whether or not a signal was used:

- adding a way to sign in, such as a phone, a security key or a finger
- making somebody an administrator
- copying everything out
- opening something its owner marked to be kept away

Making things tighter never waits: a lost phone or somebody's access is removed at once. The first enrolment,
by the installer, does not wait, because there is nothing yet to protect.

**Open:** recovery (identity RFC §6) puts a person's data on a new machine with two factors. If it does not
wait too, somebody who is made to hand over both could be robbed through it. If it does, a person whose
computer breaks loses a day.

**Open: a wait could make things worse.** An attacker might hold somebody for the whole day. A review of
carjacking research warns that remote kill switches and biometric ignition can expose victims "to more serious
violence or even abduction" once offenders know of them, which is its authors' judgement and not a measurement
([Jacobs and Cherbonneau][carjacking]). The closest example is Brazil, where in 2021 the central bank capped
night transfers and made requests for a higher limit wait at least 24 hours, after São Paulo reported 40% more
short kidnappings ([CNN Brasil][pix]). We found no study of what either did to the length or number of
kidnappings.

## 6. When the attacker lives with the person

- Each person sets their own signal and contacts. An administrator cannot see, change or remove them.
- Schooner never suggests a contact, and advises choosing somebody who lives elsewhere.
- After an ordinary opening, changing contacts works at once and the old contact is not told.

## 7. Living with it

Everybody pays for this feature, and few will ever need it. None of this has been tried with anyone.

**The day's wait** touches no ordinary work. It is felt with a new phone, a lost security key, a move to a new
computer, and anything marked to be kept away. Regular backups do not wait; setting up a new place for
them does. Gentler choices to compare:

| Choice | What it gives up |
|---|---|
| A day, or at once if a second person agrees from another place | An attacker may force that call, and some people have nobody to ask |
| An hour for everyone | An attacker may well stay an hour |
| No wait at home | Little is left, because home is where many people would be forced |
| A day only for things kept away | An attacker can add their own phone and come back later |

**Setup** asks for three fingers, a signal, one or two people and an address, at a moment when people are in a
hurry and somebody may be watching. Asking for the fingers only, and explaining the rest on a page to visit
later in private, is gentler, but fewer people would ever choose a signal. A ready-made signal would be
known to attackers.

**Forgetting:** one reminder a year, worded the same for everyone, could suggest choosing again.

*Proposed:* try the first gentler wait and the shorter setup on a mock-up with a few ordinary people.

## 8. What it cannot do

- **Prove that no signal was used.** An attacker may suspect anybody, including somebody who left it blank.
- **Hide what the person or their contact does.**
- **Beat an attacker who knows which finger is used every day,** except through the second kind of signal.
- **Send without a network.** The alert waits, and nothing says so.
- **Outlast somebody who stays for days, or promise that help comes.**

Schooner never refuses to open under a signal, because a refusal could get somebody hurt.

## 9. Before it is built

- The usability questions of §7 are settled with David.
- People who study robbery and kidnapping say whether a day's wait helps more than it harms.
- People who work with family violence review it.
- Somebody independent tries to tell a signalled opening from an ordinary one.
- A trial measures how often it goes off by accident.
- Triple Zero's operator is asked about automatic alerts. We found no public rule, and nobody has been contacted.

[carjacking]: https://doi.org/10.1146/annurev-criminol-030421-042141
[pix]: https://www.cnnbrasil.com.br/economia/seu-bolso/meu-dinheiro/pix-limite-em-valor-esta-entre-medidas-do-bc-para-aumentar-seguranca-do-sistema/
