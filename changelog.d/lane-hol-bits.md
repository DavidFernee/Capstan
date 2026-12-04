- The HOL library has a bits theory, `lib/hol/bits.cap`, the first layer of the proofs about
  Seachest's cryptography (`docs/architecture/HOL-CRYPTO.md`): `ODD`, and `BITW k f a b`,
  which combines the low `k` bits of two numbers with a boolean operation, with its
  recursion clauses, the numeral rules for `ODD` and `DIV _ 2`, `BITW k f a b < 2^k`, and an
  evaluator that proves results such as `0x6a09e667 XOR 0xbb67ae85 = 0xd16e48e2` in the
  kernel.
