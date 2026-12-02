# Seachest's entropy source: where it stands and the routes to an SP 800-90B claim

FIPS 140-3 requires the entropy behind an approved DRBG to be justified by an SP 800-90B
assessment, normally an **Entropy Source Validation (ESV) certificate** from NIST's CMVP.
This page records what Seachest does today, why testing its current input would prove
nothing, and the two routes to a defensible claim. The choice between them is David's,
with the laboratory's advice.

## Today

- `seachest_open()` reads 1,024 bytes from the operating system (`getrandom` or
  `/dev/urandom`, through the `os_random_bytes` builtin that only `lib/seachest/` may call).
- It runs SP 800-90B start-up and continuous health tests on them (repetition count and
  adaptive proportion, α = 2^-20) and conditions them with SHA-512 into the HMAC_DRBG's
  seed (`lib/seachest/entropy.cap`). The DRBG is reseeded the same way.
- The health tests assume **H = 4 bits of min-entropy per byte**. Nothing yet justifies
  that number: it is a placeholder chosen well below the 8 bits the kernel's output would
  appear to have.

**Why not just test the bytes?** The kernel's output has already passed through the kernel's
own DRBG. Any statistical estimator will score it near 8 bits per byte whatever the real
entropy behind it, so an SP 800-90B run on it measures the kernel's DRBG, not a noise
source. The assessment has to be of raw noise.

## Route A: rely on the operating system's certified entropy source

The Linux kernel's **CPU Time Jitter RNG** has been through ESV for several distributions.

- **Open for reuse:** certificate
  [E117](https://csrc.nist.gov/projects/cryptographic-module-validation-program/entropy-validations/certificate/117)
  (Rocky Linux 8 kernel, jitter RNG 2.2.0) is marked "Open for Reuse".
- **Vendor-only:** others, for example Oracle Linux 9's
  [E235](https://csrc.nist.gov/projects/cryptographic-module-validation-program/entropy-validations/certificate/235),
  restrict reuse to the vendor.
- **Other vendors:** Red Hat, SUSE, Canonical and Amazon hold certificates for their
  distributions.

What Route A would take:

1. **Choose the tested environment** to match a certificate that is open for reuse (or
   whose vendor agrees): the same OS release on one of the listed processors.
2. **Read entropy the way the certificate's Public Use Document says.** The certified
   output is the kernel's, behind its conditioning chain. Seachest would read it from that
   interface, treat it as the certificate states (for example, full entropy, or a stated
   entropy per output), and set its H from the certificate rather than assuming it.
3. **Name the certificate in the Security Policy** (§2, §13 item 2) and cite its caveat.

- **For:** fast and inexpensive; no assessment of our own.
- **Against:** a module validated this way would be tied to that OS release, and the claim
  is only as good as the reuse terms.

## Route B: Seachest's own noise source (the design's goal)

The design (`SEACHEST-CRYPTO-MODULE.md`, §12 L2, question 4) plans Seachest's own
CPU-jitter noise source in Capstan, with raw-sample capture and Seachest's own ESV
certificate.

1. **A high-resolution timer** that only `lib/seachest/` may read (a new restricted
   builtin: `rdtsc` or `clock_gettime`), and a noise source that times a
   memory-and-arithmetic loop, as the jitter RNG does.
2. **Raw-sample capture:** a test mode that writes 1,000,000 raw samples, plus the
   restart test's 1,000 × 1,000 matrix, as SP 800-90B §3.1 requires.
3. **NIST's assessment tool**
   ([SP800-90B_EntropyAssessment](https://github.com/usnistgov/SP800-90B_EntropyAssessment)),
   non-IID track, on each tested platform. Its min-entropy figure replaces H = 4, and the
   health-test cutoffs follow from it (`entropy.cap` already computes them for any H from 1
   to 8).
4. **An ESV submission** through the laboratory.

- **For:** the module's own claim, independent of any OS vendor, and portable to Helm.
- **Against:** weeks of work and an ESV fee; a CPU-jitter source needs careful
  justification of its noise model.

## Recommendation

Take **Route A first, for the first validation**, on a distribution and processor covered
by an ESV certificate that is open for reuse. Build **Route B alongside it** for the next
version. Both need the laboratory's view of the exact interface and the reuse terms. That
question belongs in the conversation with Teron.
