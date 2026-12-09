- HOL: SHA-256's message schedule and compression function as kernel definitions
  (`lib/hol/sha256_compress.cap`), the rest of the specification layer of the proofs about
  Seachest's cryptography bar padding. The schedule `W256` is proved to be FIPS 180-4 §6.2.2's
  for every block: its first sixteen words are the block's, and each later word is the standard's
  sum of four earlier ones. The round and the compression are proved on explicit working
  variables. They are evaluated on numerals by proof, and one compression of the block of the
  standard's example "abc" from the initial hash value is proved equal to its published digest
  (`lib/hol/sha256_kat_tests.cap`). Padding and the hash of a whole message are still to do, and
  nothing here is about Seachest's own code yet.
- HOL: the evaluators for bits and 32-bit words (`lib/hol/bits.cap`, `lib/hol/word32.cap`)
  instantiate each theorem they use in one step instead of specialising it a quantifier at a
  time, and keep the truth tables and numeral rules they need with the theory. They prove the
  same theorems, and one SHA-256 compression now takes about a minute rather than not finishing
  in forty.
