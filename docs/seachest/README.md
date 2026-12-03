# Seachest: status for reviewers

Seachest is the cryptographic module of the Capstan programming language. It is designed
for FIPS 140-3 validation at overall Security Level 1. **It is not validated.** It holds
no CAVP, ESV or CMVP certificate, and no laboratory has assessed it. This page says
plainly what has been done and what has not, so that a reviewer at NIST, a laboratory or
anywhere else knows where it stands. It describes Seachest 0.3.0 as of 3 December 2026,
with the third audit's fixes (#814) in place.

| Document | For |
| --- | --- |
| [Design](../architecture/SEACHEST-CRYPTO-MODULE.md) | why the module is built the way it is |
| [Programmer's guide](GUIDE.md) | using the module from Capstan |
| [Security Policy (draft)](SECURITY-POLICY.md) | the FIPS 140-3 view, in SP 800-140B order, with its open items |
| [ACVP](ACVP.md) | algorithm testing: the registration, the harness, the results |
| [Entropy](ENTROPY.md) | the noise source today, and the routes to an SP 800-90B claim |
| [Timing](TIMING.md) | statistical timing evidence for the secret-dependent code |

## Done

**The module.** It is written entirely in Capstan and lives in `lib/seachest/`. Its only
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
  - for a test handle, a C build, or a key made by another handle;
  - for HKDF or PBKDF2 outside the parameter ranges in the ACVP registration;
  - for AES-GCM sealing under an imported key, because the module can count its 2^32
    invocations only for keys it generated (IG C.H);
  - on a zeroised or failed handle.
- **Zeroisation** of keys and of the whole module.
- **Keys are opaque.** The language prevents callers from reading key bytes.
- **The module boundary is enforced at compile time:**
  - the compiler refuses calls to the module's internal functions from outside
    `lib/seachest/`;
  - it pins every file of `lib/seachest/` by SHA-256, so a modified, substituted or extra
    module file is refused however its path is written;
  - only a build that passes `--seachest-tests` may reach the internals, and then only
    from Seachest's own tests (`tests/seachest/`) and the compiler (`compiler/`). Of the
    module's services, the failure-test service is likewise only for such builds.
- **An integrity test.** At build time, the native backend seals a SHA-256 digest of the
  executable's code, the module's included. The module checks the digest before serving.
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
    documents overclaimed. All but two are fixed in #814, as described above; the two
    still open are listed under "Not done".
- **Continuous integration:** every check above runs on every change, against both the C
  build and the native build.

## Entropy: where it stands

- **Today's noise source is the operating system's**, used as an interim source:
  `getrandom` or `/dev/urandom`.
  - Seachest runs SP 800-90B start-up and continuous health tests on these bytes and
    conditions them with SHA-512 into the HMAC_DRBG's seed.
  - The health tests assume 4 bits of min-entropy per byte. **That figure is a
    placeholder, not a justified claim.** The kernel's output has already passed through
    the kernel's own DRBG, so testing it would measure that DRBG, not a noise source.
  - [ENTROPY.md](ENTROPY.md) describes the two routes to a justified claim: reuse an
    operating system's ESV certificate, or Seachest's own source.
- **Seachest's own CPU-jitter source is being repaired.**
  - It was merged (#804) and then reverted (#810) on 3 December. On GitHub's hosted
    runners, Linux and macOS arm64, it often refused to start or tripped its repetition
    count test.
  - NIST's SP 800-90B tool had given an earlier, fixed definition of the source 3.58 bits
    per sample on one development machine. **That definition is no longer in the module,
    and the figure does not apply to any shipped code.**
  - The repair is being measured on GitHub's runners with NIST's tool (#811 to #813).
    These are measurements of candidate designs, not an assessment of the module:
    - On AMD EPYC, a larger working set raises the estimate from 0.29 to about 5.5–6.0
      bits per sample.
    - On macOS, every candidate scored below 0.4 bits, because the C runtime's clock there
      ticks only once a microsecond. A finer clock is the next fix.

## Not done

**Certificates and laboratory work.**

- **No CAVP certificates.** Running the registration against NIST's ACVP demo and
  production servers needs credentials and an upload client.
- **No ESV certificate,** and no justified entropy figure yet (see above). An ESV
  certificate needs:
  - a chosen noise source;
  - data the laboratory collects on each platform the certificate names;
  - a written entropy justification;
  - the submission itself.
- **No CMVP validation.** No laboratory has been engaged yet: conversations with NIST and
  Teron Labs began on 2 December 2026. The Security Policy is a draft, and its §13 lists
  the open items.

**Technical gaps.**

- **Two findings from the third audit are still open,** and both are in progress:
  - The `hash()` and `hash_password()` builtins are approved services, but they report no
    approved-service indicator.
  - Some of the module's constant data (its version string and the DRBG's
    personalisation input) is outside the sealed region.
- **The integrity technique.** The integrity test compares a SHA-256 digest. Whether that
  meets ISO/IEC 19790 §7.10.2 at Level 1, or whether an HMAC or a signature is needed, is a
  question for the laboratory.
- **No compile-time constant-time checker.** The design includes a checker mode that
  would reject secret-dependent branches and indexing at compile time. It is not built
  yet, so the timing evidence is statistical only.
- **One assessed platform for timing.** The timing results come from one x86-64 virtual
  machine. Each tested platform needs its own runs.
- **The boundary trusts whoever runs the build.** `--seachest-tests` is a build option,
  so whoever controls the build can grant the internals to Seachest's tests and the
  compiler. Building without it is a matter for the operator's procedures. The pins
  stop a dependency in the same program from replacing or extending the module, but they
  are not a defence against a modified compiler.
- **Only the native build is the module meant for validation.** The C build works and
  agrees with it, but it can't run the integrity test, so it reports every result as not
  approved.
- **Features not offered:** deterministic ECDSA (RFC 6979), HashML-DSA, key export or
  wrapping, and any non-approved mode.
