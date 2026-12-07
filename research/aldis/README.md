# Aldis

Status: design draft, 7 December 2026. Nothing here is implemented yet, and no security claim is
made beyond the machine-checked theorems listed in [THEOREMS.md](THEOREMS.md).

Aldis is a secure messenger written in Capstan for iOS and Android: messages, voice and video calls,
and file transfer, for journalists and the general public. It uses only ASD-approved cryptography
from Seachest, is hybrid post-quantum from the first message, and fails closed. Each protocol is to
be proved in higher-order logic before release and presented for academic review. The name comes
from the Aldis lamp, a ship's signal lamp.

## Contents

| File | What it holds |
| --- | --- |
| [SPECIFICATION.md](SPECIFICATION.md) | The thirteen protocols: threat model, cryptography, and each protocol in summary |
| [THEOREMS.md](THEOREMS.md) | The theorem register: 64 theorems, how each is to be proved, and its status |
| [hol4/](hol4/) | HOL4 sources for the 20 symbolic theorems, with what the models assume |

## Where things stand

- **Specified:** all thirteen protocols, P1 to P13, in summary here; fuller working drafts exist
  and will be added as they are tidied.
- **Proved:** the 15 purely symbolic theorems, and the symbolic half of 5 more that also need a proof
  on the code. Checked in HOL4 (commit 30ccc21, Poly/ML 5.7.1) with no `cheat` and no hypotheses.
- **Next:** the game-based framework for the 32 computational theorems, starting with the hybrid
  key-encapsulation combiner; then the refinement proofs against the Capstan implementation.

## HOL4 and the Capstan HOL kernel

These proofs use HOL4. Capstan's proof of record is its own HOL kernel in `lib/hol/`
([docs/architecture/HOL-KERNEL.md](../../docs/architecture/HOL-KERNEL.md)), which implements the
same higher-order logic, and that document names HOL4 as a possible independent checker. Moving
these theories onto `lib/hol/`, or checking them in both, is an open decision.
