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
| Health tests | SP 800-90B §4: start-up test over 1,024 samples; continuous repetition count test (cutoff 8) and adaptive proportion test (window 1,024, cutoff 182), α = 2^-20, at H = 3 | [`lib/seachest/entropy.cap`](../../lib/seachest/entropy.cap) |
| Conditioning | SHA-512, a vetted conditioning function (§3.1.5.1.1), over 192 samples per 64-byte output | `entropy.cap` |
| Use | the HMAC_DRBG's entropy input and nonce, at instantiation and every reseed; a health-test failure puts the module in the error state | [`lib/seachest/selftest.cap`](../../lib/seachest/selftest.cap), `api.cap` |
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

**On Linux** (the native build, the one intended for validation) the repaired source with the **16 MiB** walk assessed above is well above H = 3 on every runner measured. That evidence is for 16 MiB only; it is not evidence for the 64 MiB walk, whose assessment is pending. **On macOS** it is not settled, and one run measured **below the H = 3 the module assumes** (2.39 bits at 4,096 steps). Results swing between runs and the longer walks fail the restart test, plausibly from Apple's mix of performance and efficiency cores and its frequency scaling. A C build is never the validated module; macOS needs its own assessment before it is named as an environment. CI's gate is that 50 fresh starts of the module, each a new process, all succeed on every runner (`tests/seachest/jitter/check.py`); the full run 47042970372 passed it on Linux (gcc, clang) and macOS.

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
3.580. It sets the health-test cutoffs and the amount conditioned.

**In CI**, [`tests/seachest/jitter/check.py`](../../tests/seachest/jitter/check.py) collects
193,024 raw samples on every change. They must pass the module's own health tests at H = 3,
and their most-common-value estimate must be at least H, to guard against a regression
such as a coarse clock. The L2 test checks the health tests themselves with stuck, biased
and at-the-cutoff streams for every H.

## What remains for an ESV certificate

1. **Per-platform data, collected by the laboratory.** The assessment above is one
   development virtual machine. ESV needs data from each operating environment named on
   the certificate, under its normal and extreme conditions (load, frequency scaling,
   idle). Each must give H ≥ 3, or `SC_ENTROPY_H` is lowered.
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
