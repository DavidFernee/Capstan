- SipHash (map keys, C runtime): the six per-variable `cap_wipe` calls in `cap_siphash` are
  replaced by one clear at the end of the call, by David's decision of 10 December 2026 that this
  is done only if a test proves it leaves strictly less key material behind. The new
  `test_siphash_residue` unit test runs the hash on a stack it owns, captures the registers
  straight after, and counts key and state words: the old wipes left 131 across seven builds
  (GCC and Clang at `-O0`, `-O2`, `-O3`, and GCC with ASan), the new clear leaves none in any. The
  strings benchmark falls from 3,273 M to 2,451 M instructions (2.39× to 1.79× of C). See
  `docs/architecture/RUNTIME-PERFORMANCE-V04.md`.
