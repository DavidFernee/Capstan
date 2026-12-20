# Seachest's entropy source

FIPS 140-3 requires the entropy behind an approved DRBG to be justified by an SP 800-90B
assessment, and normally by an **Entropy Source Validation (ESV) certificate** from NIST's
CMVP. Seachest takes **route B**: its own CPU-jitter noise source, assessed with NIST's
tool, for an ESV certificate of its own (decided by David, 3 December 2026). This page
records the source, the assessment so far, and what remains. Route A, relying on an
operating system's certified source, is kept below for the record.

## The entropy source

| Part | What it is | Where |
| --- | --- | --- |
| Noise source | CPU execution-time jitter, non-physical, no IID claim. A raw sample is the low 8 bits of the time a piece of work takes, counted in the clock's quantum. The work is a walk through 64 MiB of memory (16 MiB until 4 December 2026) (larger than the last-level cache of the machines assessed) driven by a linear congruential generator, with arithmetic on each step. Its length is at least 1,024 steps, and calibration (below) may lengthen it. | [`lib/seachest/jitter.cap`](../../lib/seachest/jitter.cap) |
| Calibration | Each source, when opened, measures the clock's quantum from 4,096 back-to-back reads (the gcd of the deltas; a reported resolution is never trusted). It then doubles the walk from 1,024 steps until, in each of two consecutive blocks of 2,048 samples, no value occurs more than 64 times and no run of 5 identical values occurs, up to 65,536 steps. The first source to calibrate keeps its walk length for the process (`seachest_jitter_steps`, write-once, cleared at native start-up); later sources reuse it. A clock that never moves, or one still too concentrated at 65,536 steps, makes the source refuse to start. The module then fails closed: there is no other source. Calibration credits no entropy, and its rule is part of the noise source's definition. | `jitter.cap` |
| Timer | `seachest_clock_ns()`: nanoseconds from CLOCK_MONOTONIC, or on macOS the raw uptime clock (#815; macOS's CLOCK_MONOTONIC counts whole microseconds). Readable only by Seachest's `jitter.cap` and, in a `--seachest-tests` build, Seachest's tests | the C and native runtimes |
| Credited min-entropy | **H = 3 bits per sample everywhere except macOS, and H = 2 on macOS** (Darwin, every architecture), by David's decision of 14 December 2026 (below). `sc_entropy_h()` chooses it from `seachest_darwin()`, which the C runtime answers with 1 when the C compiler defines `__APPLE__` or `__MACH__`, and otherwise from `uname()` at run time: a system named `Darwin` counts, and a `uname()` failure counts as Darwin (the lower credit). So undefining the macros does not lift macOS to 3 bits. The native runtime targets only Linux and always answers 0. It takes no argument and reads no environment variable, and no program text selects it | [`lib/seachest/selftest.cap`](../../lib/seachest/selftest.cap), the C and native runtimes |
| Health tests | SP 800-90B §4: start-up test over 1,024 samples; continuous repetition count test and adaptive proportion test (window 1,024), α = 2^-20, with cutoffs derived from H: 8 and 182 at H = 3, 11 and 325 at H = 2 | [`lib/seachest/entropy.cap`](../../lib/seachest/entropy.cap) |
| Conditioning | SHA-512, a vetted conditioning function (§3.1.5.1.1), over ceil(576 / H) samples per 64-byte output: 192 at H = 3, 288 at H = 2, so every output carries the same 576 credited bits | `entropy.cap` |
| Use | the CTR_DRBG's entropy input and nonce, at instantiation and every reseed; a health-test failure puts the module in the error state | [`lib/seachest/selftest.cap`](../../lib/seachest/selftest.cap), `api.cap` |
| Operating-system randomness | `getrandom` / `/dev/urandom`, mixed into the DRBG's personalisation string, **never credited as entropy** | `selftest.cap` |

## The repair, 3 December 2026

The first version of the source walked 64 KiB (which stays in the cache) for a fixed 64 steps. Once it was on main (#804), GitHub's hosted runners regularly refused it or tripped its repetition count test, on Linux and on macOS, and it was reverted (#810). Three things were wrong, and the timer probe ([`tests/seachest/timer/`](../../tests/seachest/timer/), #809, #811, #812) and NIST's tool on the runners themselves ([`seachest-entropy`](../../.github/workflows/seachest-entropy.yml), #813) measured each:

- **Too little jitter in a cached walk.** NIST's tool gave the 64 KiB / 64-step walk 0.29 to 0.58 bits per sample on the AMD EPYC runners (7763, 9V45 and 9V74 models), and 3.2 on an Intel Xeon Platinum 8370C runner. A 16 MiB walk at 1,024 steps or more gave 5.5 to 7.3 bits on the AMD runners (5.54 and 6.04 at 1,024 steps in run 47036432581; 6.64 to 7.31 at 1,024, 4,096 and 16,384 steps in run 47040894958), with the restart test passed.
- **A coarse clock on macOS.** The C runtime read macOS's `CLOCK_MONOTONIC`, which counts whole microseconds there: every candidate scored under 0.4 bits. #815 reads the raw uptime clock instead (one tick of the 24 MHz counter, about 41 ns).
- **Calibration chose too short a walk by chance.** Every handle and builtin call calibrated afresh, and a marginal walk was sometimes accepted. Calibration now starts at the assessed 1,024 steps, applies a stricter bar (no value more than 1/32 of the time, and no run of 5), and runs once per process. It must also pass twice in a row: a process's first fraction of a second can time more variably than what follows, and on a simulated 100 ns clock 2 of 60 fresh starts passed one block at 1,024 steps and then tripped the repetition count test. With two blocks, 210 fresh starts chose 4,096 to 65,536 steps, none refused, and no later block came near the test's cutoff (at most 299 of 2,048 samples one value, runs of at most 6).

| Runner (seachest-entropy run 47040894958) | Walk | H_I (non-IID) | Restart test |
| --- | --- | --- | --- |
| Linux, AMD EPYC 7763 and 9V45, native | 16 MiB, 1,024 / 4,096 / 16,384 steps | 6.64 to 7.31 | passed |
| macOS, Apple silicon, C build, 41 ns clock | 16 MiB, 1,024 steps | 3.78, 4.68 (final 3.78, 4.42) | passed |
| macOS, Apple silicon, C build, 41 ns clock | 16 MiB, 4,096 steps | 2.39, 5.95 | one run failed |
| macOS, Apple silicon, C build, 41 ns clock | 16 MiB, 16,384 steps | 5.31, 6.64 | both runs failed |
| macOS, Apple silicon, C build, 41 ns clock | 64 MiB, 16,384 steps (probe, `lane/seachest/jitter-macos-probe`; not an assessment) | 6.0, 5.2 | |

**64 MiB from 4 December 2026.** David chose a 64 MiB working set on every platform, with no downgrade path, after the probe above. The figures for 64 MiB are the probe's; a fresh SP 800-90B assessment of the 64 MiB walk on every platform is still to be done, and until then the estimates in this document are for 16 MiB.

**Memory and start-up cost of 64 MiB.** Each open module has one noise source, and each source holds its own working set, so a process with several modules open at once needs that much memory for each. Measured on one Linux machine (2-core Intel Xeon at 2.10 GHz, gcc), 20 fresh starts of `tests/seachest/jitter/opens.cap` each (open, calibrate, start-up health test, seed, draw 32 bytes):

| Working set | Build | Start-up, median (range) | Peak resident memory |
|---|---|---|---|
| 16 MiB | native | 0.15 s (0.14 to 0.17) | 29 MiB |
| 16 MiB | C, `-O2` | 0.055 s (0.049 to 0.068) | 35 MiB |
| 64 MiB | native | 0.36 s (0.34 to 0.40) | 125 MiB |
| 64 MiB | C, `-O2` | 0.17 s (0.16 to 0.21) | 131 MiB |

Peak memory is about twice the working set because the list grows by doubling while it is filled; the language has no way to allocate a list at its final size. These figures are for this machine only: macOS, other processors and memory-constrained targets have not been measured, and the 64 MiB source's start-up there remains to be checked.

**On Linux** (the native build, the one intended for validation) the repaired source with the **16 MiB** walk assessed above is well above H = 3 on every runner measured. That evidence is for 16 MiB only; it is not evidence for the 64 MiB walk, whose assessment is pending. **On macOS** it was not settled, and one run measured **below the 3 bits then credited** (2.39 bits at 4,096 steps). Results swing between runs and the longer walks fail the restart test, plausibly from Apple's mix of performance and efficiency cores and its frequency scaling. Since 14 December 2026 macOS is credited with 2 bits (below). A C build is never the validated module; macOS needs its own assessment before it is named as an environment. CI's gate is that 50 fresh starts of the module, each a new process, all succeed on every runner (`tests/seachest/jitter/check.py`); the full run 47042970372 passed it on Linux (gcc, clang) and macOS.

## macOS at 2 bits per sample, 14 December 2026

The weekly [`seachest-entropy`](../../.github/workflows/seachest-entropy.yml) assessment kept failing the SP 800-90B restart sanity check (§3.1.4.3) on macOS. Each assessment's false-positive rate is at most about 1%. The check is calibrated to fail a sound source about 1% of the time, at the source's own H_I, and less when H_I underestimates. So a week of 16 jobs should still see at least one failure about 15% of the time (1 − 0.99^16). One failure is not a finding; macOS's rate is:

- **6 of 22** macOS assessments of the 16 MiB walk at 1,024 steps or more that produced a result failed the restart sanity check (3 December, run 47040894958: 3 of 6; 6 December, run 47717378266: 2 of 6; 14 December, run 49232978528: 1 of 6, at 4,096 steps, in a fresh capture made by the run's second attempt). At 1% each, 6 or more failures in 22 has a probability of about 6.5 × 10^-8.
- Two macOS runs measured H_I below 3 bits at 4,096 steps: **2.39** (3 December) and **2.18** (6 December).
- **Linux passed** every assessment of the 16 MiB walk at 1,024 steps or more, in every run: H_I 5.54 to 7.35 bits, restart sanity check passed.

| Runner | Run | Walk (16 MiB) | H_I (non-IID) | Restart sanity check (X_max) |
| --- | --- | --- | --- | --- |
| macOS, Apple silicon, C build | 6 Dec, 47717378266 | 1,024 steps | 4.42, 4.42 | passed (82); **failed** (85) |
| macOS, Apple silicon, C build | 6 Dec, 47717378266 | 4,096 steps | **2.18**, 5.96 | passed (191); **failed** (71) |
| macOS, Apple silicon, C build | 6 Dec, 47717378266 | 16,384 steps | 6.64, 6.64 | passed (27, 31) |
| macOS, Apple silicon, C build | 14 Dec, 49232978528 | 1,024 steps | 4.42, 4.86 | passed (68, 55) |
| macOS, Apple silicon, C build | 14 Dec, 49232978528 | 4,096 steps | 3.78, 6.12 | passed (106); **failed** (61 > cutoff 38) |
| macOS, Apple silicon, C build | 14 Dec, 49232978528 | 16,384 steps | 3.67, 7.11 | passed (118, 20) |
| Linux x86-64 (AMD EPYC and Intel Xeon), native | 6 and 14 Dec | 1,024, 4,096 and 16,384 steps | 5.95 to 7.35 | all passed |

On 14 December the 4,096-step run 2 capture was cancelled in the first attempt, so its assessment had no samples. The second attempt ("re-run failed jobs") ran the capture again, and the assessment of those fresh samples (job 151478117831, H_I 6.12) failed the sanity check: a genuine failure. The third attempt re-ran only the assessment, which re-read the same samples artifact and failed the same way; that is no new evidence.

**The decision** (David, 14 December 2026, 20:00 Melbourne time; `docs/architecture/DECISIONS-2026-12-14.md`, decision 5):

- **On macOS, Seachest credits 2 bits per sample; elsewhere it keeps 3.** Everything that depends on H follows from it, computed rather than written separately:
  - the repetition count cutoff is 1 + ceil(20 / H), so 11 at H = 2 (8 at H = 3);
  - the adaptive proportion cutoff is 1 + CRITBINOM(1024, 2^-H, 1 − 2^-20), so 325 at H = 2 (182 at H = 3). Exactly, P(X ≥ 325) = 7.2 × 10^-7 and P(X ≥ 324) = 1.0 × 10^-6 for X ~ Binomial(1024, 1/4), either side of 2^-20 = 9.5 × 10^-7;
  - each 64-byte conditioned block takes ceil(576 / H) samples, so 288 at H = 2 (192 at H = 3), and still carries the 576 credited bits that vetted conditioning needs for full entropy.
- **The choice is made by the runtime, not by the program.** A C build answers Darwin when the C compiler defines `__APPLE__` or `__MACH__`, and otherwise asks `uname()` at run time, counting a failure as Darwin. The native backend targets only Linux. No Capstan program text, argument or environment variable selects it.
- **The operating system's randomness stays mixed into every seed**, exactly as before: 256 bits from the operating system (`/dev/urandom` in the C runtime) in the personalisation string of every DRBG instantiation, never credited. A reseed updates that state rather than replacing it. If the program cannot read them, it stops. **That input is what keeps keys strong if the jitter estimate is wrong**: the credited claim on macOS was not supported, but no key depended on it alone.
- **macOS stays at 2 bits until an assessment of the 64 MiB walk passes the non-IID and restart tests on repeated runs.** No 90B run has yet assessed the shipped 64 MiB walk; the weekly workflow is being changed to do so, through the module's own sampling.
- **If an assessment measures below 2 bits on macOS, macOS becomes unsupported** for Seachest's entropy.
- The health tests at H = 2 still fail closed at run time if the source does worse than 2 bits.

**The assessment below is of the original 64 KiB / 64-step definition on the development machine.** It does not cover the repaired source, which must be assessed on every operating environment named for validation, at the smallest walk calibration can choose there (1,024 steps), for each build.

## The assessment, 3 December 2026 (64-step definition)

**Tool:** NIST's [SP800-90B_EntropyAssessment](https://github.com/usnistgov/SP800-90B_EntropyAssessment)
at commit `87c104d`, built locally. Its own self-test reproduces NIST's reference results
on all 11 reference datasets (largest difference 1.0 × 10^-13).

**Platform:** Ubuntu 24.04.5 LTS, Linux 6.18 x86-64, Intel Xeon @ 2.10 GHz, 2 virtual
CPUs, under a hypervisor; Capstan's native backend (the build intended for validation).

**Data:** collected by [`tests/seachest/jitter/collect.py`](../../tests/seachest/jitter/collect.py)
from [`capture.cap`](../../tests/seachest/jitter/capture.cap), which calls the module's
own noise-source code and holds samples in memory until collection ends.

| Data set | Size | SHA-256 |
| --- | --- | --- |
| Sequential (§3.1.1) | 1,000,000 samples from one source | `7bdcb6ca1359ca2bc5b41b9a67a7040920892d1d97402d21e4ab51cbc78e53cf` |
| Restart (§3.1.4) | 1,000 restarts (new processes) × 1,000 samples | `5fa50567a41e280f4ef6746ed34406fed1821e9efd16324214f6bc5617604cd8` |

**Results** (full tool output in [`entropy/`](entropy/)):

| Assessment | Command | Result |
| --- | --- | --- |
| Non-IID track, initial entropy (§3.1.3, §6.3) | `ea_non_iid -i -a -v sequential.bin 8` | H_original = 3.780 (MultiMMC and LZ78Y predictors); H_bitstring = 0.448 (compression estimate); **H_I = min(H_original, 8 × H_bitstring) = 3.580 bits per sample** |
| Restart tests (§3.1.4) | `ea_restart -n -v restart.bin 8 3.580450` | sanity check passed (X_max 120 < cutoff 129); validation test passed; H_r = 3.668, H_c = 5.918; **min(H_r, H_c, H_I) = 3.580** |
| IID tests (§5) | `ea_iid -i -a -v sequential.bin 8` | **IID rejected**: 15 of the 19 permutation-test statistics fail (10,000 permutations), as expected for a timing source whose successive samples are correlated. Seachest makes no IID claim; the non-IID figure above is the one that applies |
| Vetted conditioning (§3.1.5.1.2) | the Output_Entropy formula, exact arithmetic | n_in 1,536, n_out 512, nw 512, h_in 576: **h_out = 512.000 bits** (full entropy; also SP 800-90C's rule h_in ≥ n_out + 64) |

**The module's figure:** H = 3 bits per sample (`SC_ENTROPY_H`), the whole number below
3.580, everywhere except macOS, where it is 2 (`SC_ENTROPY_H_DARWIN`, since 14 December 2026).
It sets the health-test cutoffs and the amount conditioned.

**In CI**, [`tests/seachest/jitter/check.py`](../../tests/seachest/jitter/check.py) collects
1,024 + 1,000 blocks of raw samples on every change (193,024 at H = 3; 289,024 on macOS at
H = 2). They must pass the module's own health tests at the platform's H, and their
most-common-value estimate must be at least H, to guard against a regression such as a
coarse clock. It also checks both platforms' tables (H, both cutoffs, samples per block,
recomputed from SP 800-90B) and that the platform it runs on uses its own, so the macOS
runner of the main CI tests the macOS path. The L2 test checks the health tests themselves
with stuck, biased and at-the-cutoff streams for every H.

## What remains for an ESV certificate

1. **Per-platform data, collected by the laboratory.** The assessment above is one
   development virtual machine. ESV needs data from each operating environment named on
   the certificate, under its normal and extreme conditions (load, frequency scaling,
   idle). Each must give at least the H credited there (3 bits, or 2 on macOS), or the
   credit is lowered.
2. **The entropy justification.** A description of the noise source, why its timing
   varies, what could reduce the variation (a quiet single-tenant core, a fixed frequency,
   a coarse timer), and how the health tests would catch that. Drafting it is the next
   documentation step.
3. **The ESV submission** through the laboratory, with its Public Use Document.

**Known limit:** where the clock is coarse, the source's samples repeat and the health tests
fail, so `seachest_open()` and the `hash_password()` family fail closed. This is the
behaviour a validation requires, but it means Seachest needs a nanosecond-resolution
monotonic clock. Linux on x86-64 has one; other platforms are not yet characterised.

## Route A, for the record

Relying on the operating system's certified source was the alternative. The Linux kernel's
**CPU Time Jitter RNG** has been through ESV for several distributions:

- **Open for reuse:** certificate
  [E117](https://csrc.nist.gov/projects/cryptographic-module-validation-program/entropy-validations/certificate/117)
  (Rocky Linux 8) is marked "Open for Reuse".
- **Vendor-only:** others, such as
  [E235](https://csrc.nist.gov/projects/cryptographic-module-validation-program/entropy-validations/certificate/235)
  (Oracle Linux 9), restrict reuse to the vendor.

It is faster, but it ties the module to one OS release. Testing the kernel's output
directly would prove nothing: that output has already passed through the kernel's own DRBG,
so any estimator scores it near 8 bits per byte.
