# Security policy

Capstan is a language designed to prevent security vulnerabilities, so a flaw in its
guarantees is a security issue in its own right. Reports are very welcome.

## What to report

- A program that Capstan accepts but that contains a weakness Capstan claims to prevent
  (see [docs/CWE-COVERAGE.md](docs/CWE-COVERAGE.md) and [docs/CWE-ATLAS.md](docs/CWE-ATLAS.md))
- Memory corruption, undefined behaviour or a crash in the compiler, runtime or generated code
- A way to bypass taint tracking, grants, policies, secret handling or other checks
- Problems in the cryptographic code
- Weaknesses in the build, bootstrap or release process

Known, documented gaps listed in the atlas are not new vulnerabilities, but a practical
exploit of one is still worth reporting.

Confirmed findings are credited in the hall of fame of the Capstan Challenge
([docs/CHALLENGE.md](docs/CHALLENGE.md)), a planned yearly prize for breaking Capstan's guarantees.
The challenge is a draft, subject to funding for a foundation to administer the language, and
offers no prize until that foundation announces it.

## Platform protections

Capstan and every program it compiles run only with address-space layout randomisation (ASLR)
and data execution prevention (DEP), and never load or call a library without DEP (decisions 4
and 5 of 15 December 2026). The driver builds every executable position-independent, with a
non-executable stack and no segment both writable and executable, and refuses to produce one, or
to link one against a library, that lacks them (`tools/aslr_dep_check.py`). Every program checks
its own process again before `main` and refuses to run, with status 104, when ASLR is off, when
any memory is both writable and executable, or when any loaded object lacks DEP; when it cannot
tell, it refuses (`runtime/capstan_platform.h`; [docs/SPEC.md](docs/SPEC.md), "Memory and
limits"). There is no switch to turn this off. A way to run a Capstan program, or to have one
call a library, without these protections is a vulnerability: please report it. Nothing runs before
that check: on Linux every program is static-pie against musl, with no dynamic loader and no
library, and refuses to run if it has either (so a program linked dynamically is refused, with a
library in `LD_PRELOAD` or not); on macOS it is signed with the hardened runtime, under which dyld
ignores `DYLD_INSERT_LIBRARIES`, and refuses to run unless the kernel reports the hardened runtime
and every other loaded image is a system one (in the dyld shared cache, or dyld). Every route
makes the check, the native backend's and the CCAM routes included (`runtime/capstan_startup_x64.s`
for the CCAM routes and `--direct`).

Known gaps, recorded in the specification's Annex E where they depart from it:

- The native backend's and the CCAM routes' executables are not yet position-independent (E.1.2;
  [docs/NATIVE-BACKEND.md](docs/NATIVE-BACKEND.md), "ASLR and DEP"): their code and data are at
  fixed addresses.
- On Linux the C runtime's check of loaded objects' program headers sees the executable only:
  musl's `dl_iterate_phdr` in a static program does not list the kernel's vDSO. The vDSO is
  covered by the check of every mapping instead (`/proc/self/maps`: nothing writable and
  executable), not by its program headers.
- The check runs as the program's first constructor, after the C library's own start-up code
  (musl's, linked into the program; on macOS, dyld and the system libraries in the shared cache),
  which it trusts. Code in a constructor of higher priority (1 to 100) would run before it; the
  compiler never generates one and the language cannot write one.

## How to report

Please use GitHub's private vulnerability reporting for this repository
(Security → Report a vulnerability). Do not open a public issue for an undisclosed vulnerability.

Include a minimal Capstan program or steps that show the problem, and the version
(`capstanc version`) and platform.

## What happens next

- Acknowledgement within 5 working days
- An assessment, with a CVSS v4.0 Base (CVSS-B) vector and score, and an expected timeline
  within 14 days
- A fix, a regression test that would have caught it, a security advisory, and credit
  for the reporter unless they prefer otherwise

Every in-scope finding is triaged with a CVSS-B vector. In scope are vulnerabilities in Capstan's
own deliverables (compiler, CCAM, lowering, native backend, runtime, host adapters, standard
library, toolchain and release artefacts) and any failure of a language guarantee in a program the
compiler accepts; bugs in an application's own logic are not. Version 1.0 is not released while any
in-scope finding scoring 4.0 or higher is unresolved, with no waivers: such a finding is fixed and
retested, not accepted or documented away. The rule and its definitions are in the
[release scorecard](docs/assurance/V1-RELEASE-SCORECARD.md#severity-gate).

## Verifying a release

Every release carries SBOMs (CycloneDX and SPDX), SLSA build provenance, a keyless Sigstore
signature for every file, and reports showing the compiler reproduced itself byte for byte on
every platform. `scripts/verify-release.sh vX.Y.Z` checks all of them; see
[docs/TESTING.md](docs/TESTING.md#verifying-a-release). A release that fails verification should
be reported as above.

## Supported versions

Until v1.0, security fixes are made in the latest release only.
