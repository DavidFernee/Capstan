# Seachest: status for reviewers

Seachest is the cryptographic module of the Capstan programming language. It is designed
for FIPS 140-3 validation at overall Security Level 1. **It is not validated.** It holds
no CAVP, ESV or CMVP certificate, and no laboratory has assessed it. This page states
plainly what has been done and what has not, so that a reviewer at NIST, a laboratory or
anywhere else knows where it stands. It was last updated on 3 December 2026, for Seachest 0.3.0.

| Document | For |
| --- | --- |
| [Design](../architecture/SEACHEST-CRYPTO-MODULE.md) | why the module is built the way it is |
| [Programmer's guide](GUIDE.md) | using the module from Capstan |
| [Security Policy (draft)](SECURITY-POLICY.md) | the FIPS 140-3 view, in SP 800-140B order, with its open items |
| [ACVP](ACVP.md) | algorithm testing: the registration, the harness, the results |
| [Entropy](ENTROPY.md) | the noise source and its SP 800-90B assessment |
| [Timing](TIMING.md) | statistical timing evidence for the secret-dependent code |

## Done

**The module.** All of it is written in Capstan and lives in `lib/seachest/`; the only
public file is `api.cap`.

- **Algorithms:**
  - SHA-256/384/512 and SHA3-256/512;
  - HMAC-SHA-256/384/512;
  - HKDF;
  - PBKDF2;
  - AES-256-GCM, with the IV made inside the module;
  - HMAC_DRBG (SHA-512);
  - ECDSA and ECDH on P-256 and P-384;
  - ML-KEM-1024 and ML-DSA-87;
  - hybrid signatures (ECDSA P-384 + ML-DSA-87) and hybrid key establishment (ECDH P-384
    + ML-KEM-1024), which are the defaults.
- **No non-approved algorithm** is inside the boundary.
- **The language's own builtins:** `hash()`, `hash_password()` and the rest go through
  the module. The old copies are gone, and a CI inventory test fails if a cryptographic
  primitive appears anywhere else.

**FIPS 140-3 mechanisms.**

- **Self-tests:**
  - a known-answer self-test for every algorithm before its first use, with P-256 and
    P-384 covered for ECDSA and ECDH;
  - pairwise-consistency tests on every generated key pair;
  - SP 800-90B health tests on every raw noise sample.
- **The error state** is process-wide. Any self-test failure stops every service on every
  handle, and nothing but a new process leaves it.
- **The approved-service indicator** is on every result. It is never true for a test
  handle, a C build, or a key made by another handle.
- **Zeroisation** of keys and of the whole module.
- **Keys are opaque.** The language prevents callers from reading key bytes, and the
  compiler refuses calls to the module's internal functions from outside it. That boundary
  is drawn by file location: code in any directory named `lib/seachest/` counts as the
  module, and any file under a `tests/seachest/` path may also call its internals, so the
  rule keeps honest programs out rather than stopping a determined one.
- **An integrity test.** The native backend seals a SHA-256 digest of the executable's
  code and the module's constant data at build time, and the module checks it before
  serving. A changed byte of code, a changed seal or a preset "already checked" flag all
  fail closed. The ELF header and program headers are outside the sealed region.

**Entropy.**

- Seachest has its own CPU-jitter noise source, with SHA-512 conditioning.
- **NIST's SP 800-90B assessment tool**, run on one development platform, gave **3.58
  bits per 8-bit sample**. That covers the non-IID track on 1,000,000 samples and the
  restart tests on 1,000 × 1,000 samples, with the sanity check and validation passed.
  It assessed the source's first, fixed 64-step definition. The source is now calibrated
  to the timer (#804), so it has to be assessed again on each platform.
- The module uses **H = 3**. The operating system's randomness is mixed in, never
  credited.

**Evidence.**

- **ACVP:** Seachest's ACVP registration and test harness are complete. The native build
  answers **all 3,698 tests** in NIST's published ACVP sample vector sets that fall within
  its scope, plus locally generated sets for AES-256-GCM, PBKDF2 and One-Pass DH, with no
  failures. Answers that depend on the module's own randomness are checked with an
  independent library.
- **NIST's IID tests** reject the IID hypothesis for the noise source's samples, as
  expected for a timing source; Seachest makes no IID claim.
- **Timing:** the largest |t| across nine secret-dependent operations is 2.31, so no leak
  was seen. What each test could see is limited: from a few nanoseconds for the comparison
  to 1.78 ms for ECDH P-384 ([TIMING.md](TIMING.md) gives the limit for each). A positive
  control that leaks shows 554, so the method can see a leak in fast code.
- **Audits:** two independent code audits, each run by a separate reviewer that had not
  seen the code. Their findings were fixed, including:
  - a type confusion in how the hash builtins were compiled;
  - keys usable through another module handle;
  - an approved indicator reported too generously.

  A third review, on 2 and 3 December 2026, found a way for a dependency to substitute the
  builtins, integrity-test bypasses and overclaiming documents. Those are fixed in #791,
  #792, #798, #799, #801, #805 and this page. Its remaining notes are listed under
  "Not done".
- **Continuous integration:** every check above runs on every change, against both the C
  build and the native build.

## Not done

**Certificates and laboratory work.**

- **No CAVP certificates.** Running the registration against NIST's ACVP demo and
  production servers needs credentials and an upload client.
- **No ESV certificate.** It needs:
  - data collected by the laboratory on each platform the certificate names;
  - a written entropy justification;
  - the submission itself.
- **No CMVP validation.** No laboratory has been engaged yet: conversations with NIST and
  Teron Labs began on 2 December 2026. The Security Policy is a draft, and its §13 lists
  the open items.

**Technical gaps.**

- **No completed third audit.** It should finish, and its findings be dealt with,
  before a version is frozen for submission.
- **The integrity technique.** The integrity test compares a SHA-256 digest. Whether that
  meets ISO/IEC 19790 §7.10.2 at Level 1, or whether an HMAC or a signature is needed, is a
  question for the laboratory.
- **No compile-time constant-time checker.** The design's checker mode, which would reject
  secret-dependent branches and indexing at compile time, is not built; timing evidence is
  statistical only.
- **One assessed platform.** Entropy and timing were assessed on one x86-64 virtual
  machine. Each source calibrates its work to the timer when it opens; GitHub's hosted
  runners, for example, choose a far longer walk than the development machine. Where no
  amount of work within its limit is enough, the source refuses to start (after about
  0.8 s of calibration) and the module fails closed. A platform whose samples pass
  calibration and the health tests could still carry less entropy than H = 3 assumes, so
  each platform needs its own assessment, covering the smallest walk calibration chooses
  there, for each build. On a slow-jitter machine, calibration also adds about 0.2 to
  0.35 s to each `seachest_open()` and `hash_password()` call.
- **Path-based trust.** The module boundary and the module-only builtins
  (`os_random_bytes`, `seachest_fail_closed`) are granted by file location. That is enough
  to keep honest programs out, but not a security boundary against a malicious dependency in
  the same program. Two things are not granted by location alone: the builtins'
  own code is checked byte for byte against the compiler's copy, and the nanosecond clock
  is readable only by that copy's verified `jitter.cap` or by tests built with
  `--seachest-tests`.
- **Only the native build is the module meant for validation.** The C build works and
  agrees with it, but it can't run the integrity test, so it reports every result as not
  approved.
- **Features not offered:** deterministic ECDSA (RFC 6979), HashML-DSA, key export or
  wrapping, and any non-approved mode.
