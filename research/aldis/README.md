# Aldis

Status: design draft, 7 December 2026. P4, P5 and P8's calls between two people are implemented in
[lib/aldis/](../../lib/aldis/README.md) (25 December 2026) and not independently reviewed. There is
no app. No security claim is made beyond the machine-checked theorems in [THEOREMS.md](THEOREMS.md),
which are about the design and, for the call state machine, its code.

Aldis is a secure messenger written in Capstan for iOS and Android: messages, voice and video calls,
and file transfer, for journalists and the general public. It uses only ASD-approved cryptography
from Seachest, is hybrid post-quantum from the first message, and fails closed. Each protocol is to
be proved in higher-order logic before release and presented for academic review. The name comes
from the Aldis lamp, a ship's signal lamp.

## Contents

| File | What it holds |
| --- | --- |
| [SPECIFICATION.md](SPECIFICATION.md) | The thirteen protocols: threat model, cryptography, and each protocol in summary |
| [ROADMAP.md](ROADMAP.md) | The plan for going beyond the state of the art, and its milestones |
| [THEOREMS.md](THEOREMS.md) | The theorem register: 67 theorems, how each is to be proved, and its status |
| [hol4/](hol4/) | HOL4 sources for the 20 symbolic theorems and the computational framework, with what the models assume |
| [drafts/](drafts/) | The full working drafts, listed below |
| [reviews/](reviews/) | Monthly research and design reviews, starting December 2026 |

### Drafts

| File | What it holds |
| --- | --- |
| [protocol-suite-outline.md](drafts/protocol-suite-outline.md) | Purpose, threat model, lessons from Signal, the suite, proof plan, publication strategy |
| [p04-p05-session-setup-and-ratchet.md](drafts/p04-p05-session-setup-and-ratchet.md) | P4 and P5 in full, with field mode and the emergency wipe |
| [p02-p08-device-linking-and-calls.md](drafts/p02-p08-device-linking-and-calls.md) | P2 and P8 in full |
| [p06-p03-groups-and-key-transparency.md](drafts/p06-p03-groups-and-key-transparency.md) | P6 and P3 in full |
| [p01-p07-p09-p13-remaining-protocols.md](drafts/p01-p07-p09-p13-remaining-protocols.md) | P1, P7, P9, P10, P11, P12 and P13 in full |
| [computational-framework-plan.md](drafts/computational-framework-plan.md) | The plan for the game-based proof framework in HOL4 |

The drafts were written in order, so an earlier one can state something a later decision changed;
where they differ, [SPECIFICATION.md](SPECIFICATION.md) is current.

## Where things stand

- **Specified:** all thirteen protocols, P1 to P13, summarised in the specification and set out in
  full in the drafts.
- **Proved:** the 15 purely symbolic theorems, and the symbolic half of 5 more that also need a proof
  on the code. Checked in HOL4 (commit 30ccc21, Poly/ML 5.7.1) with no `cheat` and no hypotheses.
- **Computational:** all 33 computational theorems have machine-checked proofs, on a game-based
  framework built for them in HOL4, including the hybrid KEM combiner and P4 against active
  attackers over many sessions. Most are proved for the cryptographic step the protocol performs;
  see the register for which, and [hol4/README.md](hol4/README.md) for the limits.
- **Next:** active, many-session versions of the step-model theorems (P5, P6, P8), the classical
  active case of P4 without one-time prekeys, then the milestones
  in the [roadmap](ROADMAP.md).

## HOL4 and the Capstan HOL kernel

These proofs use HOL4. Capstan's proof of record is its own HOL kernel in `lib/hol/`
([docs/architecture/HOL-KERNEL.md](../../docs/architecture/HOL-KERNEL.md)), which implements the
same higher-order logic, and that document names HOL4 as a possible independent checker. As the
[roadmap](ROADMAP.md) sets out, `lib/hol/` is the proof of record, so that the protocol proofs
compose with the compiler proofs; the theories are developed in HOL4, carried into `lib/hol/`, and
checked in both.
