- The HOL library has 32-bit words, `lib/hol/word32.cap`, the second layer of the proofs about
  Seachest's cryptography: SHA-256's operations (`AND32`, `OR32`, `XOR32`, `NOT32`, `SHR`,
  `ROTR`, `ADD32`), proofs that the bitwise operations and addition stay below 2^32, and
  evaluation in the kernel of `<`, `DIV`, `MOD` and subtraction on numerals and of the word
  operations, nested, such as `XOR32 (ROTR 2 a) (ROTR 13 a)` for a SHA-256 initial hash word.
