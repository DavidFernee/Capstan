# Aldis proofs in HOL4

Machine-checked proofs of the 20 symbolic theorems in the Aldis theorem register
(15 purely symbolic theorems, and the symbolic half of 5 theorems that also need a
proof on the code), and the first layer of the computational framework with its
first result, the hybrid KEM combiner.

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
| `aldisKEMScript.sml` | Real-or-random IND-CPA games for a KEM, one-query PRF games, and the hybrid KEM combiner theorem (`hybrid_kem_combiner`) |

## The hybrid KEM combiner

`hybrid_kem_combiner` concerns the KEM that runs two KEMs (for Aldis, ECDH P-384
and ML-KEM-1024) and derives the key with a combiner `H` from both shared secrets,
both public keys and both ciphertexts. For every adversary `A`, its advantage in
telling the hybrid key from random is at most

- the advantage of an explicit adversary against the first KEM, plus that of an
  explicit adversary against `H` as a PRF keyed by its first argument; and also
- the same with the second KEM and `H` keyed by its second argument.

So the key stays secret if either KEM is secure, given a combiner that is a PRF in
each argument (a dual PRF, the property assumed of HKDF and HMAC in the literature).
The bound is exact: no asymptotics, and the reductions are definitions in the
theory (`red_kem1`, `red_prf1`, `red_kem2`, `red_prf2`, `red_A`). The KEMs, key
spaces and adversary are arbitrary, and nothing is assumed about them.

Its limits, for any paper that cites it:

- **Passive security only (IND-CPA).** The adversary sees one public key, one
  ciphertext and one key; it has no decapsulation oracle. The CCA version, which
  is the one Aldis needs and which is why the ciphertexts go into `H`, needs
  oracles (layer 3 of the framework plan) and is next.
- **Distributions are finite.** That covers every distribution a KEM uses.
- **ECDH is not yet cast as a KEM.** A theorem that ECDH P-384 is an IND-CPA KEM
  under a Diffie-Hellman assumption is still to come.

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
