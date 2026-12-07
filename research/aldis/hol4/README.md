# Aldis proofs in HOL4

Machine-checked proofs of the 20 symbolic theorems in the Aldis theorem register
(15 purely symbolic theorems, and the symbolic half of 5 theorems that also need a
proof on the code), and of all 33 computational theorems, with the game-based
framework they are built on.

Checked on 7 December 2026 with HOL4 (GitHub master, commit 30ccc21) on Poly/ML 5.7.1.
No theorem uses `cheat`, and none has hypotheses.

## Building

```
cd research/aldis/hol4
<HOL>/bin/Holmake
```

The computational theories use HOL4's real numbers; the `Holmakefile` adds
`$(HOLDIR)/src/real` to the load path, which Holmake builds if needed.

## Files

| File | Theorems |
| --- | --- |
| `aldisDYScript.sml` | The shared attacker model (Dolev-Yao): messages, `derive`, `synth`, `parts`, and the main lemma `derive_synth_parts` |
| `aldisDevicesScript.sml` | P1.2, P2.1, P2.4, P2.5, P2.6 |
| `aldisLogScript.sml` | P3.1, P3.2, P3.3, P11.2 |
| `aldisHandshakeScript.sml` | P4.4, P4.5, P4.7, P4.8 |
| `aldisRatchetScript.sml` | P5.2, P5.8, P5.10 |
| `aldisGroupsScript.sml` | P6.2, P6.4 |
| `aldisCallsScript.sml` | P8.1, P8.4 |
| `aldisProbScript.sml` | The computational framework: finite sub-distributions, expectation, return and bind, the monad laws, reordering independent samples (`ex_swap`, `bind_comm`), uniform sampling, Shoup's difference lemma (`difference_lemma`) and the hybrid argument (`hybrid`) |
| `aldisKEMScript.sml` | Real-or-random IND-CPA games for a KEM, one-query PRF games, and the hybrid KEM combiner theorem for passive attackers (`hybrid_kem_combiner`) |
| `aldisLib.sml` | Proof tactics: reordering independent samples to match two games (`EXEQ_TAC`, and `EXS_TAC`, which searches over samples from the same distribution) |
| `aldisCCAScript.sml` | IND-CCA games, and the hybrid KEM combiner against active attackers, in both halves (`hybrid_kem_combiner_cca`, `hybrid_kem_combiner_cca2`); P8.5 |
| `aldisSigScript.sml` | Adaptive oracle adversaries (`runq`, with the simulation lemma `runq_sim`); EUF-CMA; hybrid signatures unforgeable if either half is (`hybrid_signature_unforgeable`); P6.3 |
| `aldisKDFScript.sml` | The key-derivation lemma (`kdf_one_secret`) and its Diffie-Hellman and KEM forms (`dh_secret`, `kem_secret`); DDH; ECDH as a KEM is IND-CPA exactly when DDH holds (`dhkem_ind_cpa`) |
| `aldisP4Script.sml` | P4's key schedule and five compromise scenarios: P4.1, P4.2, P4.3, P4.6 |
| `aldisChainScript.sml` | Forward secrecy of a symmetric ratchet over n steps, by a hybrid argument (`chain_forward_secrecy`) |
| `aldisStepsScript.sml` | Healing and epoch steps: P5.3 to P5.6, P6.1, P6.5 to P6.7, P6.9, P8.6, P8.7, P10.2 |
| `aldisUseScript.sml` | Using an indistinguishable key with one-time AEAD (`use_key`): P5.1, P7.2, P9.2, P10.1, P10.3, P13.3 |
| `aldisIntegrityScript.sml` | Hash-chain collisions (`head_collision`), chunk ordering (`accepts_only_sent`), the check-phrase bound: P2.3, P9.1, P13.1 |
| `aldisActiveScript.sml` | P4 against an active attacker over many sessions, post-quantum case (`P4_active_pq`) |
| `aldisODHScript.sml` | PRF-ODH; P4 against an active attacker over many sessions, classical case (`P4_active_classical`) |
| `aldisMultiScript.sml` | Many independent sessions from one (`many_sessions`), by a hybrid argument |
| `aldisRFScript.sml` | Random functions on a finite domain: uniform at one point, independent at two (`rfun_two`); C.1 |
| `aldisSharenScript.sml` | Sharing among any number of shares, all needed (`P13_2_all_custodians`) |
| `aldisThresholdScript.sml` | Replicated k-of-n sharing: fewer than k custodians learn nothing (`P13_2_threshold`), any k hold every share (`P13_2_release`): P13.2 |
| `aldisShareScript.sml` | Uniform sampling under a bijection (`ex_unif_bij`), two-factor secret sharing: P11.1, the two-custodian case of P13.2, P3.5, P7.1, P12.1, and the deterministic part of C.1 |

## The computational proofs

Every computational theorem gives an exact bound: the adversary's advantage is at most
a stated sum of advantages of explicitly defined adversaries against the primitives.
Nothing is asymptotic, and every reduction is a definition in the theories.

The main results:

- **P4 against an active attacker, many sessions** (`P4_active_pq`,
  `P4_active_classical`). The attacker opens any number of its own sessions to Bob,
  with any keys and transcripts it likes, and learns each of their keys; only the
  test session's own match is refused. Post-quantum case: the attacker holds every
  elliptic-curve secret and Bob reuses one ML-KEM prekey (the worst case); the test
  key stays secret if ML-KEM is IND-CCA and the KDF a PRF. Classical case: identity
  keys, signed prekey and ML-KEM secret all revealed, the one-time prekey not; the
  game is exactly the PRF-ODH game used in the TLS 1.3 analyses.
- **Hybrid KEM combiner, active attackers** (`hybrid_kem_combiner_cca`,
  `hybrid_kem_combiner_cca2`). The hybrid of ECDH P-384 and ML-KEM-1024 is IND-CCA
  secure if either component is IND-CCA secure and the combiner is a PRF keyed by that
  component's shared secret. Putting both ciphertexts into the combiner's context is
  what makes the proof work: a decapsulation query that reuses one challenge
  ciphertext must change the other, and so queries the PRF at a different point.
- **P4, five compromise scenarios** (`P4_dh1` to `P4_dh4`, `P4_kem`). For each
  pattern of leaked keys, the session key is indistinguishable from random, bounded by
  DDH (or ML-KEM's security, against a quantum adversary holding every
  elliptic-curve secret) plus the KDF's PRF security in the slot that stays secret.
- **Ratchet forward secrecy** (`chain_forward_secrecy`). An adversary who seizes the
  chain key after n steps learns nothing of the n earlier message keys; the loss is n
  times the PRG advantage, by a hybrid argument.
- **Hybrid signatures** (`hybrid_signature_unforgeable`). A forger of the ECDSA plus
  ML-DSA signature is, with at least the same success probability, a forger of each
  half, against adaptive chosen-message attack.
- **File and archive integrity** (`P9_1_file_integrity`, `P13_1_archive_integrity`).
  Any accepted file other than the sent one contains a chunk the sender never sealed;
  any altered archive with the same head yields a hash collision.

## What the computational proofs assume

These limits belong in any paper that cites the computational theorems.

- **Sessions.** P4 is proved against an active attacker over many sessions with one
  test session. Elsewhere, `many_sessions` lifts a one-session bound to n independent
  sessions at a cost of n times; sessions that share long-term keys (beyond P4) are not
  yet covered by it.
- **The classical active case of P4 needs a one-time prekey.** When Bob's one-time
  prekeys run out, classical security against an active attacker rests on the signed
  prekey, which Bob uses in many sessions; that needs a Gap Diffie-Hellman proof in the
  random-oracle model, not yet done. The post-quantum active case has no such gap.
- **"Step model" theorems.** The register marks theorems proved for the generic step the
  protocol performs (for example, a KEM to a fresh key followed by KDF with the old
  state). That Aldis performs exactly that step is argued in the drafts, not proved;
  the refinement proofs against the implementation are what will close that gap.
- **Assumptions on the primitives.** DDH on P-384 (the plan named Gap Diffie-Hellman;
  DDH is used instead), IND-CPA or IND-CCA for ML-KEM-1024, EUF-CMA for ECDSA and
  ML-DSA with deterministic signing, one-time security for AES-256-GCM with a fresh
  key per message, PRF security of HKDF in the input that stays secret (a dual PRF),
  for the CCA combiner and active P4, PRF security with a challenge point (implied by
  PRF security), and for classical active P4, PRF-ODH. KEMs are assumed perfectly correct; ML-KEM's decapsulation failure
  probability, about 2^-174, would add a term.
- **Finite distributions.** Every distribution is a finite list of weighted outcomes,
  which covers everything a KEM, a signature or a key derivation samples.
- **P13.2 uses replicated sharing.** One additive share per group of k - 1 custodians,
  held by everyone outside it. The proof assumes the share list includes every such
  group; that the implementation builds it so is for the code proofs.

## What the models assume

These limits belong in any paper that cites the proofs.

- **Perfect cryptography.** The models are symbolic: signatures cannot be
  forged without the key, hashes cannot be inverted, and a ciphertext can be
  opened only with its key. The computational theorems in the register, the
  ones marked "Computational", are what turn these assumptions into
  reductions to ML-KEM, ML-DSA, ECDH and AES-GCM.
- **A strong attacker.** The attacker is the network and the server: it
  delivers, drops, replays and forges any message it can derive. Compromised
  agents' keys are in its initial knowledge. `derive_synth_parts`
  over-approximates what it learns by treating every ciphertext as if it were
  open, which is sound for the secrecy and authentication arguments here.
- **The ratchet model covers one receiving chain.** The elliptic-curve step
  that starts a new chain is not yet modelled; per-message keys are derived
  from a chain whose root is the session secret from P4.
- **P3.2 and P3.3 assume an honest auditor** in the quorum of each client
  involved.
- **The call model separates user input from network input.** The network can
  never produce `UserAccept`. The code proofs (P8.2, P8.3) must show that the
  implementation keeps this separation.
- **Within P4 alone, Alice is authenticated only classically.** The ratchet's
  first reply adds post-quantum authentication (P5.6, computational).
