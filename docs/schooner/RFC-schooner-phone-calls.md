# RFC: who can ring a Schooner phone

- **Status:** draft. A design, its rules as a checked program and four still screens. There is no Schooner phone yet.
- **Author:** David Fernée (with Claude)
- **Date:** 27 December 2026
- **Related:** [identity](RFC-schooner-identity.md), [networking](RFC-schooner-networking.md), the
  [Aldis specification](../../research/aldis/SPECIFICATION.md), and Mainmast's list of trusted sites
- **Code:** `examples/shroud/schooner/phone` (`calls.cap` holds the rules, `calls_test.sh` checks them)

## 1. The rule

A phone rings only for a caller proved by a key whom the owner accepted. The number an ordinary phone call shows never
makes it ring by itself, whosever number it is.

| Who | What happens |
|---|---|
| A person the owner accepted, over Aldis | Rings, proved |
| An organization the owner chose from the trusted list, over Aldis or by a notice (section 3) | Rings, proved |
| Any ordinary phone call, whatever number it shows | Quiet: no sound, no count, no words from the caller. One line in a list the owner may open |
| A stranger on Aldis | Nothing at all, and the sender learns nothing |

Ringing back from the list uses the number the phone holds for that person or organization, never the number the call
showed. A number the phone doesn't know has no button.

Calls out always go. Calls to 000 and 112 are looked at before anything else, and nothing the phone holds can stop them.

## 2. Why a number isn't enough

- The caller's own system fills in the number, at a company's PBX or its internet phone provider.
- Australia's code (C661:2022) makes the caller's own telco check that they hold the number (4.2.1). Its note says the
  telcos that carry or deliver the call have no such duty for calls handed to them.
- Under the same code a call may not show a 13, 1300, 1800 or 1900 number (4.2.4), so most published numbers of banks
  and services never appear on a real call. The tax office says its calls show no number.
- Signed caller identity (STIR/SHAKEN) is not required in Australia. A draft telecommunications code under the Scams
  Prevention Framework has telcos mark calls they have checked; it was open for comment until 25 June 2026, and we
  have found no final text. If phones are ever given that mark, it can be shown, not trusted alone.

## 3. The notice: how an organization rings without being believed

David proposed a web service where organizations register. A signed notice beside each ordinary call would not be enough:
a faker who rings at the same moment as the real call can't be told from it, which RFC 8816, section 7.4, describes. So the
notice rings the phone, and the phone makes the call.

1. The owner chooses an organization from the list. That gives it an address of its own to write to, and to no one else.
2. To talk, the organization sends a signed notice to that address: who, one of a fixed set of reasons, a reference, and
   when it ends, at most two minutes later. There is no free text, link or phone number in it.
3. The phone checks the key against its list, that the notice is in time and hasn't been seen before, and rings.
4. Answer makes the phone ring the organization's listed number and give the reference, which puts the person through.

| Attack or failure | What happens |
|---|---|
| A faked number, at any moment | Quiet. Ordinary calls aren't looked at to decide |
| The same notice twice, or late | Refused: each works once and ends within two minutes |
| Someone else's notice | Refused: its key isn't on the list, or the owner didn't choose it |
| The organization's own key is stolen | Its notices would ring, but Answer still rings the listed number. The key is taken off the list |
| The service is broken into | It can hold notices back or see when an address gets one. It can't make one, because it has no organization's key |
| The service or the internet is down | No notices. Ordinary calls stay quiet, and calls out still work |
| The listed number itself is redirected | Not stopped. That takes an attack on the organization's own telephone line |
| The list is changed by an insider | Two people sign each change, and every version is published for anyone to compare |

**What the service learns.** It sees that an address got a notice, and when. The address isn't a phone number and differs for
each organization. Which organization wrote can be hidden from it by Aldis's sealed delivery (P7); where the phone connects
from is hidden only if a relay run by someone else stands between.

**Who proves an organization.** It must be on the public register for its group, control its listed web address, and answer
a call to its published number. Nobody gets on by filling in a form alone.

**What it costs.** An organization must join, and the owner must choose it first. None has joined. The person pays for the
call when their plan charges for it, and a slow switchboard is slow here too. Google's Verified Calls sent a notice beside an
ordinary call and was withdrawn, so getting organizations to join is the hard part.

**How it travels.** Running such a service is David's decision. It needs no new protocol: the notice is one more kind of
message inside an accepted Aldis conversation, which already proves the sender, keeps it secret and refuses repeats. Three
points, agreed with the Aldis work:

- Aldis accepts messages that arrive late, on purpose. So the notice carries its own end time and the phone refuses it after
  that, which makes the phone's clock something to protect.
- Choosing an organization makes the phone seal it a one-use invitation, to keys in its entry on the signed list. The phone
  opens the reply only if it comes from the listed identity, so a copied or stolen invitation lets nobody else in. Designed,
  not built: "Organizations" under P1 in `research/aldis/drafts/p01-p07-p09-p13-remaining-protocols.md` (draft #1475).
- The reference goes only over Aldis, works once, and tells the person who answers only that this is the expected call.

**What the list carries.** For each organization: its name, web address, published number, the fingerprint of its Aldis
identity key, and the signed address and keys that its invitations are sealed to. Each issue has a number and an end date.

- A phone refuses an issue older than the one it holds, or past its end date.
- When the issue a phone holds passes its end date, notices from organizations stay quiet until a new one arrives, because the
  phone can't know who has been taken off. The numbers stay, so ringing out still works.
- If an organization's identity key changes, the old conversation ends and the owner is asked to choose it again.

`calls.cap` doesn't read a list yet, so none of these three is in its checks.

Aldis's relays are specified, not built, so nothing travels through a real server yet.

## 4. What the owner can open

All are off to begin with. Each shows in the system's band while it is on, and one press closes them all.

| Opening | Whose finger or face | Ends |
|---|---|---|
| I'm expecting a call: any ordinary call rings | The owner's | When one is answered, or after 12 hours at most |
| A number the owner chooses, one at a time | The owner's | When the owner takes it back. It rings marked "Not proved" |
| Calls from anyone | The administrator's | After 1, 7 or 30 days |

So a parent with an ordinary phone doesn't ring through until their number is chosen, or they use Aldis. A face counts only
from a camera that measures depth or infrared, as David decided for administrator actions.

"Calls from anyone" never covers Aldis: there, an invitation is how the owner asks for contact.

## 5. Not settled: emergency services ringing back

Ambulance or police may ring back after a call to 000. The phone can't prove it's them: we found no public list of the
numbers they use, and RFC 7090 says the mark meant for such calls can be put on by anyone. David is waiting to see what can be
agreed with emergency services (27 December 2026). **No phone may be released on these rules until this is settled.** What
to ask them for, best first:

1. A signed notice when they ring back, sent to the phone that rang 000. The call to 000 is what accepts them.
2. The numbers they ring back from, kept up to date, with telcos made to refuse those numbers from anyone else.
3. How long after a call they may ring, and whether police or hospitals ring separately.

Two more questions come from the design for a silent call for help, and belong in the same conversation:

- May a computer or phone alert Triple Zero by itself, silently, with a prepared message? We found no written rule on
  automatic calls.
- Could a monitored alarm centre pass on an alert from a computer? One Victorian security firm says the top police category
  needs a fixed button in secured premises.

Nobody has been contacted, and nobody will be without David's yes.

For comparison, an iPhone turns its call screening off for 24 hours after an emergency call.

## 6. Decisions

David, 27 December 2026: calls only from trusted people and organizations; strangers can be allowed but never by default; no
ordinary call by default; calling 000 always works; opening up is for an administrator; section 5 waits.

Ours, open to change: every length of time; that an organization must be chosen first; the quiet list, and no message left in
it; one press to close; the notice ringing the phone and the phone making the call.

## 7. What a phone still needs

A modem and its driver, kept apart from the rest of Schooner; a screen, touch and power management on real hardware; the
Aldis app and its network; and text messages, which should follow this rule and aren't designed. An Australian telco must also
accept the phone. The equipment standard (AS/CA S042.1) requires calls to 000 and 112 with no SIM, while locked, and through
other companies' towers, and telcos must block phones that can't reach 000.

The rules in `calls.cap` are tested in every mixture of openings, not proved. They trust Aldis's answer about a key, and a
clock that doesn't go backwards.

## 8. Sources

Read on 27 December 2026.

- [C661:2022, Reducing Scam Calls and Scam SMs](https://www.austelco.org.au/wp-content/uploads/2025/06/C661_2022.pdf) and the
  [draft telecommunications code](https://storage.googleapis.com/files-au-treasury/treasury/p/prj3c72c6a97cd887188b1ff/page/c2026_765133_code_telecom.pdf)
- [The tax office on its calls](https://www.ato.gov.au/About-ATO/Contact-us/Phone-us/)
- [How one provider reads the caller's number](https://developers.telnyx.com/docs/voice/sip-trunking/configuration/caller-id-policy.md)
- [STIR/SHAKEN in Australia, August 2026](https://zian.ai/stir-shaken-ai-voice-agents-australia/), a company's article
- [RFC 8816](https://www.rfc-editor.org/rfc/rfc8816.html) and [RFC 7090](https://www.rfc-editor.org/rfc/rfc7090.html)
- [Google Verified Calls, withdrawn](https://support.telnyx.com/en/articles/5941652-google-verified-calls-faq)
- [iPhone call screening](https://support.apple.com/111106)
- [AS/CA S042.1:2025](https://www.austelco.org.au/wp-content/uploads/2026/06/S042-1_2025_incorporating_A1_2026.pdf) and
  [the rule on phones that can't reach 000](https://www.acma.gov.au/articles/2026-11/acma-updates-mobile-phone-blocking-rules-telcos)
