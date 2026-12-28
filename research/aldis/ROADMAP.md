# Aldis roadmap: beyond the state of the art

Status: agreed with David, 7 December 2026.

## Where the state of the art is

Signal's post-quantum session setup (PQXDH) has symbolic and computational proofs (ProVerif and
CryptoVerif). Its post-quantum ratchet (SPQR, October 2025) was verified in ProVerif, and its Rust
code in F* through hax. Apple's PQ3 has a computational proof and a Tamarin analysis. These are
proofs of single protocols, and, for SPQR, of one component's source code. No deployed messenger
has a proof that runs from the protocol to the machine code, proved parsers for what arrives from
the network, one proof covering all its protocols together, or provable metadata privacy.

Aldis's design is about level with these systems. Its proofs are behind them: the 20 HOL4
theorems use simplified models (for example, one receiving chain in the ratchet), and the
computational and code proofs have not started.

## The goal

Five results, none of which a deployed messenger has today:

1. **Proof from protocol to machine code.** Computational proofs of the protocols; refinement
   proofs that the Capstan implementation meets them; a proof that the Capstan compiler preserves
   the meaning of that code; and proofs that Seachest's primitives meet their standards and run in
   constant time.
2. **Proved parsers for everything that arrives before the user acts.** Every format Aldis accepts
   from the network is parsed by Capstan code proved total and memory-safe, and nothing else is
   parsed before acceptance. This removes the class of zero-click exploit behind FORCEDENTRY,
   BLASTPASS and the 2019 WhatsApp call exploit.
3. **One proof for the whole system.** Session setup, the ratchet, multiple devices, key
   transparency, groups and calls proved secure when run together, sharing keys (C.1), including
   healing across groups (P6.9).
4. **Provable metadata privacy.** An optional high-risk mode, using cover traffic or mixing, in
   which the server provably cannot link a sender to a recipient.
5. **Two independent proof checkers.** Every theorem checked both in Capstan's HOL kernel
   (`lib/hol/`) and in HOL4.

The stock iPhone and Android operating systems and hardware remain trusted and unproved. Aldis
minimises what it trusts them with; removing them is possible only on Schooner, on hardware the
project controls.

## Which logic is the proof of record

Result 1 needs the protocol proofs and the compiler proofs in one logic, so that they compose.
The compiler proofs are in Capstan's HOL kernel ([HOL-KERNEL.md](../../docs/architecture/HOL-KERNEL.md),
[E2E-SLICE.md](../../docs/architecture/E2E-SLICE.md)), as are the SHA-256 proofs
([HOL-CRYPTO.md](../../docs/architecture/HOL-CRYPTO.md)). So `lib/hol/` is the proof of record for
Aldis too, and HOL4, which implements the same logic, is the independent checker (result 5). The
HOL4 theories are developed first, because HOL4's automation is faster to work in, and are then
carried into `lib/hol/`. This settles the open decision in [README.md](README.md).

## Milestones, in order

These are the proof milestones, Proof M0 to Proof M6. The app has its own, App M0 to App M5, in
[#920](https://github.com/DavidFernee/Capstan/pull/920) (`examples/shroud/ALDIS-MOBILE.md`). The two
meet at App M3, the protocol implementation, which is Proof M6: it depends on the P4 and P5
refinement proofs here.

| | Milestone | Results | Depends on |
| --- | --- | --- | --- |
| Proof M0 | Computational framework in HOL4: sub-distributions, games, the fundamental lemma, and the hybrid KEM combiner theorem ([plan](drafts/computational-framework-plan.md)). A paper draft for Eric Rescorla by the end of 2026 | 1 | |
| Proof M1 | Full symbolic models of P4 and P5: unbounded sessions, every receiving chain; P5.11 and P5.12; the third 2026 ratchet attack checked. Computational P4.1 to P4.3 | 1 | Proof M0 |
| Proof M2 | Parser inventory (every format reachable before acceptance), grammars, and new theorems: totality, memory safety, and no parsing before acceptance for messages as P8.2 has for calls | 2 | Capstan bounded-input work ([BOUNDED-INPUT-CONTRACT.md](../../docs/architecture/BOUNDED-INPUT-CONTRACT.md)) |
| Proof M3 | Multi-device and composition: C.1 and P6.9 on full models | 3 | Proof M1 |
| Proof M4 | High-risk mode: design, cost on battery and latency, and an unlinkability theorem | 4 | Proof M0 |
| Proof M5 | The HOL4 theories carried into `lib/hol/` and checked in both | 5 | Kernel features as needed |
| Proof M6 | P4 and P5 implemented in Capstan, with refinement proofs to Proof M1's models, compiled by the proved compiler, on proved Seachest primitives | 1 | Compiler and Seachest proof work in other lanes |

**Progress.** Proof M0 is done (7 December 2026): the framework, the hybrid KEM combiner for
passive and active attackers, ECDH P-384 as a KEM, and a first proof of every computational
theorem in the register, most of them for the step the protocol performs (see
[THEOREMS.md](THEOREMS.md)). Proof M1's computational part is begun: P4.1 to P4.3 are proved against
an active attacker over many sessions. Proof M6 has started: the aldis-core lane's P4 and P5
implementation is in #934 and #935. Since 25 December 2026 it runs on real key agreement, and P8's
calls between two people are implemented beside it ([lib/aldis/](../../lib/aldis/README.md)); their
refinement proofs have not started, except the call state machine's
([ALDIS-CALL-E2E.md](../../docs/architecture/ALDIS-CALL-E2E.md)).

Proof M0 to Proof M2 are for this lane now. Proof M5 and Proof M6 depend on other lanes' progress, and will be raised on
issue #25 when they start.
