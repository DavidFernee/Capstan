- HOL: SHA-256's functions and constants as kernel definitions (`lib/hol/sha256_spec.cap`),
  the start of the specification layer of the proofs about Seachest's cryptography. `CH`,
  `MAJ`, `BSIG0`, `BSIG1`, `SSIG0` and `SSIG1` are defined as in FIPS 180-4 §4.1.2. The round
  constants `K256` and initial hash words `H256` are defined as tables, each of the 64 and 8
  entries proved from the definition. The functions are evaluated on numerals by proof.
