- Seachest credits its CPU-jitter noise source with 2 bits of min-entropy per sample on macOS
  (Darwin, every architecture) and keeps 3 elsewhere, by David's decision of 14 December 2026:
  the weekly SP 800-90B assessment failed its restart sanity check on macOS far more often than
  chance, and two macOS runs measured 2.39 and 2.18 bits. `sc_entropy_h()` (selftest.cap)
  chooses between `SC_ENTROPY_H` (3) and `SC_ENTROPY_H_DARWIN` (2) from the new Seachest-only
  builtin `seachest_darwin()` (CWE-284 elsewhere), which the C runtime answers from the C
  compiler's macros (`__APPLE__`, `__MACH__`) and otherwise from `uname()` at run time, a
  failure counting as Darwin, and the native runtime (Linux only) always answers 0, so no
  program text can choose it. The health-test cutoffs (11 and 325 at H = 2) and the samples conditioned per
  64-byte block (288 at H = 2) follow from H as before; Linux is unchanged (8, 182 and 192). The
  operating system's uncredited randomness is still mixed into every DRBG instantiation.
  `tests/seachest/jitter/check.py` checks both platforms' tables against SP 800-90B and that the
  platform it runs on uses its own; ENTROPY.md, README.md and SECURITY-POLICY.md record the
  results and the conditions for macOS.
