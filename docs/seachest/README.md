# Seachest: status for reviewers

Seachest is the cryptographic module of the Capstan programming language. It is designed
for FIPS 140-3 validation at overall Security Level 1. **It is not validated.** It holds
no CAVP, ESV or CMVP certificate, and no laboratory has assessed it. This page says
plainly what has been done and what has not, so that a reviewer at NIST, a laboratory or
anywhere else knows where it stands. It describes Seachest 0.3.0 as of 6 December 2026,
with the third audit's fixes (#841, which carried #814's changes) in place, the repaired
entropy source (#817) and its 64 MiB working set (#838) on main.

| Document | For |
| --- | --- |
| [Design](../architecture/SEACHEST-CRYPTO-MODULE.md) | why the module is built the way it is |
| [Programmer's guide](GUIDE.md) | using the module from Capstan |
| [Security Policy (draft)](SECURITY-POLICY.md) | the FIPS 140-3 view, in SP 800-140B order, with its open items |
| [ACVP](ACVP.md) | algorithm testing: the registration, the harness, the results |
| [Entropy](ENTROPY.md) | the noise source, its repair and its SP 800-90B data so far |
| [Timing](TIMING.md) | statistical timing evidence for the secret-dependent code |

## Done

**The module.** It is written entirely in Capstan and lives in `lib/seachest/`. Its only
public file is `api.cap`.

- **Algorithms:**
  - SHA-256/384/512 and SHA3-256/512;
  - RSA signature verification only (PKCS#1 v1.5 and PSS, 2048–4096 bits), until the end of 2030;
  - AES-256-CMAC and AES-GMAC for message authentication (HMAC-SHA-256/384/512 is withdrawn, and goes once Aldis has moved off it);
  - the SP 800-56C one-step KDF with SHA-384 (HKDF is withdrawn, and goes once Aldis has moved off it);
  - PBKDF2;
  - AES-256-GCM, with the IV made inside the module;
  - CTR_DRBG (AES-256);
  - ECDSA and ECDH on P-256 and P-384;
  - ML-KEM-1024 and ML-DSA-87;
  - hybrid signatures (ECDSA P-384 + ML-DSA-87) and hybrid key establishment (ECDH P-384
    + ML-KEM-1024), which are the defaults.
- **No non-approved algorithm** is inside the boundary.
- **The language's own builtins** go through the module: `hash()`, `hash_password()`
  and the rest. The old copies are gone. A CI inventory test fails if the constants of a
  cryptographic primitive appear in any other file, and its list of exceptions is empty.

**FIPS 140-3 mechanisms.**

- **Self-tests:**
  - a known-answer self-test for every algorithm before its first use, with P-256 and
    P-384 covered for ECDSA and ECDH;
  - pairwise-consistency tests on every generated key pair;
  - SP 800-90B start-up and continuous health tests on every noise sample.
- **The error state** is process-wide. Any self-test failure stops every service on every
  handle, and only a new process leaves it.
- **The approved-service indicator** is on every result of the module's API. It is false
  in these cases:
  - for a test handle, a C build, a build with `--seachest-tests`, or a key made by another handle;
  - for the one-step KDF, HKDF or PBKDF2 outside the parameter ranges in the ACVP registration, or for
    byte-returning key establishment above the registered output limit;
  - for AES-GCM sealing under an imported key, because the module can count its 2^32
    invocations only for keys it generated (IG C.H);
  - on a zeroised or failed handle.
- **KEM-derived AES-256-GCM keys stay within the module.** The sender gets a key with
  sealing invocations counted by the module. The receiver gets an open-only key.
- **The builtins report through `seachest_builtins_approved()`** (#819). It is false
  before the integrity test has run, in a C build or a build with `--seachest-tests`,
  after a process-wide failure, and from
  the first builtin request outside the registration onwards (for example, a password
  shorter than 8 bytes).
- **Zeroisation** of keys and of the whole module.
- **Keys are opaque.** The language prevents callers from reading key bytes.
- **The module boundary is enforced at compile time:**
  - the compiler refuses calls to the module's internal functions from outside
    `lib/seachest/`;
  - it pins every file of `lib/seachest/` by SHA-256, so a modified, substituted or extra
    module file is refused however its path is written (by the compiler and `capstan native
    --x64`; the prototype `capstan native` drivers without `--x64` do not apply the pins);
  - only the compiler modules that need them (by their pinned text, in every build) and
    Seachest's own tests (by their pinned text, only in a build of the test compiler,
    `build/capstanc-test`, that passes `--seachest-tests`; the production compiler has no
    such option) may reach the internals, identified by their text (the SHA-256 the compiler's build pins for them, never
    their path: `tests/seachest/evil.cap` is an ordinary program). Of the module's services,
    the failure-test service and the test-only indicators are limited to such builds, and to
    the pinned tests.
- **An integrity test.** At build time, the native backend seals a SHA-256 digest of the
  executable's code, the module's included, together with its ELF headers and its
  build-time data, the module's constants among them (#821). The module checks the digest
  before serving.
  A changed byte of code, a changed seal or a preset "already checked" flag all fail
  closed.

**Evidence.**

- **ACVP:** Seachest's ACVP registration and test harness are complete. The native build
  answers **all 3,698 tests** in NIST's published ACVP sample vector sets that fall within
  its scope, with no failures. It also passes locally generated sets for AES-256-GCM,
  PBKDF2 and One-Pass DH. Answers that depend on the module's own randomness are checked
  with an independent library.
- **Timing:** across nine secret-dependent operations, the largest |t| is 2.31, so no leak
  was seen. What each test could detect is limited: shifts from a few nanoseconds for the
  comparison up to 1.78 ms for ECDH P-384 ([TIMING.md](TIMING.md) gives the limit for
  each). A deliberately leaky control shows 554, so the method can see a leak in fast code.
- **Audits and reviews:**
  - Two independent code audits, each by a reviewer that had not seen the code. Their
    findings were fixed, including a type confusion in how the hash builtins were
    compiled, keys usable through another module handle, and an approved indicator that
    reported too generously.
  - Reviews of the pull requests on 2 and 3 December found a way for a dependency to
    substitute the builtins, ways to bypass the integrity test, and documents that
    overclaimed. These are fixed in #791, #792, #798, #799, #801 and #805.
  - **A third independent audit** (3 December) found no critical or high findings. The
    algorithms, the health tests and conditioning, the error state, key binding and the
    opaque-key rules all held up. It found 4 medium and 5 low findings, mostly about what
    the integrity test and the approved indicator attest to, and some places where the
    documents overclaimed. All are fixed: the builtins' indicator in #819, the sealed
    region in #821, and the rest in #841 (which carried #814's changes), as described above.
- **Continuous integration:** every check above runs on every change, against both the C
  build and the native build, except the timing evidence, of which CI runs only a short
  check.

## Entropy: where it stands

- **The noise source is Seachest's own CPU-jitter source** (`lib/seachest/jitter.cap`), the
  route David chose on 3 December 2026 ([ENTROPY.md](ENTROPY.md) gives the design and the
  data).
  - A raw sample is the time a walk of at least 1,024 steps takes. The source
    calibrates the walk once per process, and refuses to start, so the module fails
    closed, on a clock or machine where no walk up to 65,536 steps gives enough variation.
  - SP 800-90B start-up and continuous health tests run on every sample at the credited
    min-entropy H, and SHA-512 conditions the samples into the CTR_DRBG's entropy input and
    nonce. H is 3 bits per sample, or 2 on macOS (below); the cutoffs and the samples per
    conditioned block follow from it.
  - The operating system's randomness is mixed into the DRBG's personalisation string and
    never credited as entropy.
- **The source was repaired on 3 December.**
  - Its first version (a 64 KiB walk of 64 steps) was merged (#804) and reverted (#810):
    GitHub's hosted runners often refused it or tripped its repetition count test.
  - NIST's SP 800-90B tool had given that first version 3.58 bits per sample on one
    development machine. **That version is no longer in the module, and the figure does
    not apply to the shipped source.**
  - The repaired source (#817), with a 16 MiB walk, was measured with NIST's tool on
    GitHub's runners. On the AMD EPYC Linux runners, 1,024 steps or more gave 5.5 to 7.3
    bits per sample, with the restart test passed. The cached 64 KiB / 64-step walk had
    given about 0.3.
  - **Since 4 December the walk is 64 MiB on every platform (#838)**, after a macOS probe
    gave the 16 MiB walk 4.1 to 4.3 bits per sample at 16,384 steps and the 64 MiB walk 5.2
    and 6.0. The 16 MiB figures above are not an assessment of the shipped 64 MiB source,
    whose SP 800-90B assessment is pending. Opening a module now needs about 125 MiB of
    memory at peak ([GUIDE.md](GUIDE.md)).
  - On macOS, the C runtime's clock counted whole microseconds until #815, which reads the
    raw uptime clock instead (about 41 ns). Even with that clock, macOS results vary from
    run to run.
  - **Since 14 December 2026, macOS is credited with 2 bits per sample, and elsewhere 3**
    (David's decision; [ENTROPY.md](ENTROPY.md)).
    - The weekly SP 800-90B assessment failed its restart sanity check on macOS in 6 of 22
      assessments of the 16 MiB walk at 1,024 steps or more (3, 6 and 14 December). At most about
      1% per assessment is expected by chance, or about 15% for at least one failure in a
      week of 16 jobs.
    - Two macOS runs measured 2.39 and 2.18 bits, below the 3 then credited. Linux passed
      every assessment.
    - At H = 2 the cutoffs are 11 and 325, and each conditioned block takes 288 samples
      instead of 192, so it still carries 576 credited bits. The runtime decides: the C
      compiler's macros (`__APPLE__`, `__MACH__`) and, failing those, `uname()` at run time,
      with a failure counted as Darwin. No program text selects it.
    - The operating system's 256 bits, mixed into every seed and never credited, are what
      keep keys strong if the jitter estimate is wrong.
    - macOS stays at 2 bits until an assessment of the 64 MiB walk passes the non-IID and
      restart tests on repeated runs. If one measures below 2 bits, macOS becomes
      unsupported.
  - CI requires 50 fresh starts of the module, each in a new process, to succeed on every
    runner, Linux and macOS.

  These are measurements on shared CI machines, not an assessment of the module for
  validation.

## Not done

**Certificates and laboratory work.**

- **No CAVP certificates.** Running the registration against NIST's ACVP demo and
  production servers needs credentials and an upload client.
- **No ESV certificate,** and no assessment of the shipped source on any platform that
  would be named for validation (see above). An ESV certificate needs:
  - an SP 800-90B assessment of the repaired source on each such platform, at the shortest
    walk calibration can choose there (1,024 steps), for each build;
  - data the laboratory collects on each platform the certificate names;
  - a written entropy justification;
  - the submission itself.
- **No CMVP validation.** No laboratory has been engaged yet. The Security Policy is a
  draft, and its §13 lists the open items.

**Technical gaps.**

- **The integrity technique.** The integrity test compares a SHA-256 digest. Whether that
  meets ISO/IEC 19790 §7.10.2 at Level 1, or whether an HMAC or a signature is needed, is a
  question for the laboratory.
- **No compile-time constant-time checker.** The design includes a checker mode that
  would reject secret-dependent branches and indexing at compile time. It is not built
  yet, so the timing evidence is statistical only.
- **One assessed platform for timing.** The timing results come from one x86-64 virtual
  machine. Each tested platform needs its own runs.
- **The boundary trusts whoever runs the build.** `--seachest-tests` is an option of the
  test compiler only (CSOURCE-V0.2 section 12, option B), so whoever builds and runs the test
  toolchain can grant the internals to Seachest's tests (pinned by content in the test table,
  and so only to their reviewed texts); the production compiler cannot. Such builds report every service and builtin result as unapproved. The pins
  stop a dependency in the same program from replacing or extending the module. Integrity
  of the compiler itself is part of the trusted build boundary.
- **Only the native build is the module meant for validation.** The C build works and
  agrees with it, but it can't run the integrity test, so it reports every result as not
  approved.
- **Features not offered:** deterministic ECDSA (RFC 6979), HashML-DSA, key export or
  wrapping, and any non-approved mode.
