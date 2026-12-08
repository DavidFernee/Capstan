# Aldis: HOL4 computational proof framework plan

Status: plan, 7 December 2026. Nothing in it is built yet.

The 32 computational theorems in the register need game-based proofs, and HOL4 has no counterpart to
Isabelle's CryptHOL. This plan builds a small, purpose-made framework in HOL4 first, proves one
self-contained result with it, and then works through the protocols in order of risk.

## Design choices

- **Discrete distributions only.** Probabilities are sub-distributions with finite support,
  represented as functions to the reals with a support list. This avoids HOL4's measure-theoretic
  probability library, which is general but heavy for this work.
- **Concrete security.** Every theorem gives an explicit bound: the adversary's advantage against
  Aldis is at most a stated sum of advantages against the primitives, plus collision terms. No
  asymptotic "negligible" statements, which reviewers of applied work prefer anyway.
- **Games as programs.** A game is a monadic program in the distribution monad. Adversaries are
  programs that may call oracles; the oracles are given as parameters, so one definition covers
  every game.
- **Separate from the symbolic proofs.** The symbolic and computational proofs are independent. No
  computational-soundness theorem linking them is claimed.

## Layers

| Layer | Contents |
| --- | --- |
| 1. Distributions | The sub-distribution type, return and bind, monad laws, uniform sampling from a finite set, probability of an event, statistical distance |
| 2. Game playing | The fundamental lemma (games identical until a bad event), the hybrid argument, bridging steps by rewriting, and up-to-bad reasoning |
| 3. Oracles and adversaries | Stateful oracles, adversaries with query bounds, and a random-oracle model for SHA-384 and HKDF |
| 4. Primitive assumptions | Security games for each primitive, stated once and reused |
| 5. Protocol proofs | Reductions for P4, P5, P6 and the rest, in order of risk |

## Primitive assumptions

| Primitive | Assumption used |
| --- | --- |
| ML-KEM-1024 | IND-CCA security, plus the binding property the PQXDH analysis showed is needed |
| ECDH P-384 | Gap Diffie-Hellman |
| ECDSA P-384 and ML-DSA-87 | Unforgeability (EUF-CMA); a hybrid signature is unforgeable if either half is |
| HKDF and HMAC SHA-384 | Pseudorandom function, or random oracle where a proof needs it |
| AES-256-GCM | IND-CPA and ciphertext integrity (INT-CTXT) |
| AES-256 key wrap | Deterministic authenticated encryption |

## Milestones

1. **Layers 1 and 2**, with the fundamental lemma proved. About 1 week.
2. **First result: the hybrid KEM combiner.** Prove that the key is secret if either P-384 or
   ML-KEM-1024 is secure. Short, self-contained, and the result every later proof relies on. About
   1 week.
3. **Layer 3 and the primitive games.** About 1 week.
4. **P4 handshake:** P4.1 session-key secrecy, P4.2 harvest now decrypt later, P4.3 authentication,
   P4.6 forward secrecy. About 2 to 3 weeks.
5. **P5 ratchet:** secrecy, forward secrecy and both post-compromise theorems. About 3 weeks.
6. **The rest:** groups, calls, files, storage, recovery, newsroom sync and composition. Several
   weeks more.

Milestones 1 and 2 together could be a short paper for ITP or CPP in their own right: a lightweight
game-playing framework for HOL4, with the hybrid KEM combiner as its case study.

## Risks

- **Real-number reasoning in HOL4 is laborious.** Bounds are kept as simple sums so most steps are
  rewriting rather than analysis.
- **Random oracles.** Some reductions need them; each use is flagged in the theorem statement so
  reviewers can see it.
- **Size.** Published game-based proofs of Signal-style protocols run to thousands of lines.
  Starting with the combiner tests the framework before committing to the large proofs.

## First working session

- [ ] Define the distribution type and monad, and prove the monad laws.
- [ ] Prove the fundamental lemma of game playing.
- [ ] State the IND-CCA KEM game and the Gap Diffie-Hellman game.
- [ ] Begin the hybrid KEM combiner proof.
