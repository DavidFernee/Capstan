# Seachest timing evidence

Seachest's secret-dependent code is written to take the same time whatever the secret
(design §8). This page records the measurements that test that, using the method of dudect
(Reparaz, Balasch and Verbauwhede, "Dude, is my code constant time?", DATE 2017). The
Security Policy makes no non-invasive claim (§8 there); this is supporting evidence.

## Method

[`tests/seachest/timing/timing.cap`](../../tests/seachest/timing/timing.cap) times each
operation many times with two classes of secret input, chosen at random for each sample.
[`check.py`](../../tests/seachest/timing/check.py) applies Welch's t-test to the two timing
distributions, on all samples and cropped at the 50th, 75th, 90th, 95th and 99th
percentiles, and takes the largest |t|.

- **Thresholds:** dudect reads |t| > 4.5 as evidence of a leak and |t| > 10 as a definite one.
- **The timer:** `seachest_clock_ns()`, CLOCK_MONOTONIC in nanoseconds. Besides Seachest's
  verified `jitter.cap` (which exports only back-to-back samples), only Seachest's tests read
  it, and only in a build that passes `--seachest-tests`, which only the test toolchain accepts,
  and only the tests whose text the test toolchain pins (a file's location grants nothing). No
  production build reaches it or any other internal of Seachest, the compiler included: the
  compiler hashes through the public handle-free digest (`seachest_sha256_unapproved()`).
- **The build:** the native build, which is the build intended for validation (nothing is
  validated yet).
- **Preparation:** inputs are made a batch at a time before any is timed, so both classes
  do the same work between measurements.
- **The classes differ only in the secret.** Where the two classes would give different
  public results, such as a comparison that succeeds against one that fails, the
  measurement would show the code acting on its public output, not on the secret. So,
  for example, the tag tests compare a tag wrong in its first byte against one wrong in
  its last, and both fail.
- **A positive control,** an ordinary early-exit comparison outside Seachest, must show a
  leak. Without it a quiet result could mean only that the measurement is too coarse.

| Operation | Class 0 | Class 1 |
| --- | --- | --- |
| AES-256 block encryption | all-zero key | random key |
| AES-256-GCM decryption, wrong tag | tag wrong in its first byte | tag wrong in its last byte |
| HMAC-SHA-256 verification, wrong tag | wrong first byte | wrong last byte |
| Constant-time comparison, 64 bytes | differing in the first byte | differing in the last byte |
| ECDH P-256 and P-384 (scalar multiplication) | private key 1 | random private key |
| ECDSA P-384 signing | nonce k = 1 | random nonce k |
| ML-KEM-1024 decapsulation | valid ciphertext | random ciphertext (implicit rejection) |
| PBKDF2-HMAC-SHA-256 | fixed password | random password of the same length |
| Control: early-exit comparison, 1,024 bytes | differing in the first byte | differing in the last byte |

## Results

**What a quiet result means.** A t-test finds a leak only if it is large enough to show in
the samples taken. So each result below comes with the smallest shift in mean time between
the two classes that would have reached |t| = 4.5 in that run ("detectable"). A quiet
result says that no leak of at least that size was seen, nothing more. For the slow
operations that size is large, so their evidence is weak.

Native build, Linux x86-64, a shared cloud virtual machine, 3 December 2026: 8,000 samples
for each fast operation and 2,000 for each slow one (`--samples 8000`).

| Operation | Median time | Largest \|t\| | Detectable shift (about) |
| --- | ---: | ---: | ---: |
| AES-256 block | 33.7 µs | 1.84 | 152 ns |
| GCM decryption, wrong tag | 50.2 µs | 0.68 | 167 ns |
| HMAC verification, wrong tag | 37.5 µs | 0.78 | 409 ns |
| Constant-time comparison | 0.57 µs | 1.38 | 7 ns |
| ECDH P-256 | 12.7 ms | 2.31 | 0.31 ms |
| ECDH P-384 | 41.3 ms | 0.99 | 1.78 ms |
| ECDSA P-384 signing | 38.5 ms | 1.23 | 1.32 ms |
| ML-KEM-1024 decapsulation | 1.73 ms | 1.57 | 21 µs |
| PBKDF2-HMAC-SHA-256 (100 iterations) | 0.69 ms | 1.74 | 3.3 µs |
| **Control (early-exit comparison)** | 1.06 µs | **554** | 26 ns |

Every Seachest operation is below 4.5. The control shows that this machine and method see a
leak in a fast operation: its first-byte and last-byte classes differ by a few hundred
nanoseconds. That says nothing about leaks smaller than the detectable shift in the slow
operations. To narrow the elliptic-curve and ML-KEM results, a laboratory would need many
more samples on a quiet machine, or a per-operation analysis of the code. An earlier run of
40,000 and 10,000 samples (2 December) was also quiet, but did not record its detectable
shifts.

**A false start, recorded so the method can be judged.** The first long run showed |t| of
9.98 for the comparison and 5.14 for AES. Both came from flaws in the test, not in Seachest:

- **The comparison:** its classes were "equal" against "different", so the result itself
  differed between them.
- **AES:** each sample's inputs were made just before it was timed, and class 1 ran the
  DRBG there while class 0 did not.

With the classes and the batched preparation above, both fell to noise.

## Limits of this evidence

- **One machine, one compiler.** The measurements are of the native backend on one shared
  x86-64 virtual machine. A laboratory would repeat them on the tested platform, on a quiet
  machine, with more samples.
- **Coverage.**
  - Not measured:
    - key generation;
    - ML-KEM encapsulation;
    - the SHA-2 and SHA-3 cores, whose code has no secret-dependent branches or indexing
      by construction.
  - ML-DSA signing is not measured either. Its rejection loop runs a variable number of
    times by design (FIPS 204), and the count depends on the message and randomness, not
    in an exploitable way on the key.
- **Statistics, not proof.** A t-test finds leaks large enough to see in the samples taken.
  The design's constant-time checker mode (design §8), which would reject secret-dependent
  branches and indexing at compile time, is not yet built.

To repeat: `python3 -I tests/seachest/timing/check.py build/capstanc cc -O2 -Iruntime --samples 40000`.
In CI the same check runs with 1,500 samples. It fails if the control does not show
|t| > 10, or if any Seachest operation does.
