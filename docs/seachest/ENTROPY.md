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
| Noise source | CPU execution-time jitter, non-physical, no IID claim. A raw sample is the low 8 bits of the time, in nanoseconds, that a fixed piece of work takes: a walk of 64 steps through 64 KiB of memory driven by a linear congruential generator, with arithmetic on each step. | [`lib/seachest/jitter.cap`](../../lib/seachest/jitter.cap) |
| Timer | `seachest_clock_ns()`: CLOCK_MONOTONIC in nanoseconds, readable only by Seachest and its tests | the C and native runtimes |
| Health tests | SP 800-90B §4: start-up test over 1,024 samples; continuous repetition count test (cutoff 8) and adaptive proportion test (window 1,024, cutoff 182), α = 2^-20, at H = 3 | [`lib/seachest/entropy.cap`](../../lib/seachest/entropy.cap) |
| Conditioning | SHA-512, a vetted conditioning function (§3.1.5.1.1), over 192 samples per 64-byte output | `entropy.cap` |
| Use | the HMAC_DRBG's entropy input and nonce, at instantiation and every reseed; a health-test failure puts the module in the error state | [`lib/seachest/selftest.cap`](../../lib/seachest/selftest.cap), `api.cap` |
| Operating-system randomness | `getrandom` / `/dev/urandom`, mixed into the DRBG's personalisation string, **never credited as entropy** | `selftest.cap` |

## The assessment, 3 December 2026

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
