- Adopt the v1.0 severity gate (David, 23 December 2026; `docs/architecture/DECISIONS-2026-12-23.md`):
  any unresolved in-scope finding with a CVSS v4.0 Base score of 4.0 or higher blocks 1.0, with
  no waivers, and every in-scope finding has a recorded CVSS-B vector. The rule and its
  definitions live in `docs/assurance/V1-RELEASE-SCORECARD.md`, which drops approval with
  exceptions and gains a findings table and a CVSS calculator field. The design map, the CWE
  Top 25 plan, the remediation register, the security architecture assessment, the Media release
  gates, `SECURITY.md`, the threat model, `README.md` and `docs/STATUS.md` follow it.
