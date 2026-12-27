# Decisions of 23 December 2026

David Fernée made these decisions in his conversation with the Claude review session on
23 December 2026 (times are Melbourne, UTC+11, and are those at which the decisions were recorded
on GitHub). This record covers the v1.0 severity gate; other decisions of the same day are recorded
in their own documents and may be added here by the docs lane.

The design principle behind all four is the one David has set for the language: every
vulnerability should be inexpressible.

1. **The v1.0 severity gate is adopted** (recorded on #1149 at 14:12, subject to an
   independent review, which was posted there at 14:19; confirmed on #1033 at 14:22). Any unresolved in-scope finding with a CVSS v4.0 Base score of
   4.0 or higher blocks the 1.0 release, with no waivers. This extends the v1.0 goal to exclude
   Medium findings as well as High and Critical ones. Every in-scope finding has a recorded CVSS-B
   vector. The rule and its definitions, from finding H1 of the review, are:
   - the score is CVSS-B under the pinned v4.0 specification and calculator; Threat,
     Environmental and combined scores (BT, BE, BTE) never clear a finding;
   - the compiler, runtime and standard library are scored as libraries, for the reasonable worst
     case, with the least restrictive exploitability any admitted program allows; "no application
     calls it" never scores 0;
   - findings that chain are scored as the chain;
   - where ratings are disputed, the highest defensible rating governs;
   - scope is frozen at the release candidate; changing it to clear a finding needs David's
     recorded decision and the feature's actual removal;
   - "mitigated", "documented", "accepted risk", "won't fix", deployment guidance and rescoring
     are not resolutions; "invalid" needs independent evidence.
2. **"In-scope" is the union of Capstan's deliverables and its language guarantees** (recorded on
   #1033 at 14:22). It is every vulnerability in Capstan's own deliverables (the compiler, CCAM,
   lowering, the native backend, the runtime, the host adapters, the standard library, the
   toolchain and the release artefacts), together with any failure of a language guarantee in a
   program the compiler admits. Application logic in user programs is out of scope. This settles
   finding H2 of the review: decision 7 of
   [14 December](DECISIONS-2026-12-14.md) defined the scope by language guarantees but framed the
   release question as Capstan's own deliverables, and the union covers both.
3. **The three-way split of #1149 is waived** (recorded on #1033 at 14:22). Decision 7 of
   14 December asked for #1149 to be split into the transaction-model results, the CVSS table
   proofs (kept out of CI) and the release-rule text. Instead, the CVSS tables and their proofs
   stay in CI, and the release-rule text moves to
   [V1-RELEASE-SCORECARD.md](../assurance/V1-RELEASE-SCORECARD.md#severity-gate), the single source
   of truth. [SEVERITY-BOUND.md](../../verification/lean/SEVERITY-BOUND.md) records the research
   and points to the scorecard.
4. **#1149 moves from Codex to the review session** (recorded on #1033 at 14:22). The review
   session finishes #1149 and writes the adoption pull request that puts the gate into the
   scorecard and the documents that depend on it.

**Superseded.** In decision 7 of 14 December, "It is a research goal, not a v1.0 release gate" no
longer holds for the release rule: the 4.0 gate above is a v1.0 release gate. SB-4 itself (every
in-scope finding scores 0.0, proved rather than observed) remains a research goal, and the order
of 14 December (the language and its proofs first) is unchanged. The split in the same decision is
replaced by decision 3 above.

**What the gate means in practice** (from the review). Any in-scope finding with a High impact on
the vulnerable system blocks 1.0, however hard it is to exploit. Under worst-case library scoring
any non-zero impact scores at least 6.9, so the gate is close to "no in-scope finding with any
impact". The gate is only as strong as the assessment's search: passing it means that no
unresolved finding at 4.0 or higher is known.

**Follow-up work** (CI lane): `scripts/release-check.sh` verifies the scorecard's findings table,
and `verification/lean/AxiomAudit.lean` fails CI on any new axiom.
