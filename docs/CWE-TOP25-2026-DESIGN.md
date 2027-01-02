# 2026 CWE Top 25: versioned benchmark design

**Status:** proposal for review; design only. No Atlas verdicts, claims, generated files, or
assurance-plan targets are changed by this document.

**Purpose:** add MITRE's 2026 CWE Top 25 as a permanent, independently reproducible annual
benchmark while retaining the 2024 and 2025 editions and their historical results.

## 1. Source and scope

MITRE published the 2026 CWE Top 25 on 16 December 2026:

- [2026 CWE Top 25](https://cwe.mitre.org/top25/archive/2026/2026_cwe_top25.html)
- [2026 key insights](https://cwe.mitre.org/top25/archive/2026/2026_key_insights.html)
- [2026 methodology](https://cwe.mitre.org/top25/archive/2026/2026_methodology.html)

The 2026 dataset contains 81,550 CVE Records published from 1 October 2025 through
30 September 2026. MITRE refreshed the data on 2 December 2026. For the first time, the
scoring incorporates exploitation-related measures alongside prevalence and severity:
CISA Known Exploited Vulnerabilities (KEV) counts and average EPSS scores (using the
1 December 2026 EPSS snapshot). MITRE also removed a parent CWE mapping where a more
specific child mapping was present, affecting 6,087 CVE Records.

These methodological changes matter. A rank or score change between 2025 and 2026 is not,
by itself, evidence that the underlying weakness became more or less common, dangerous, or
well prevented by Capstan. The annual lists are prioritisation snapshots, not a stable
time-series measurement and not a substitute for the full CWE catalogue.

## 2. Immutable annual snapshots

Treat each published Top 25 as a versioned input:

- Keep the existing 2025 snapshot and its generated table unchanged.
- Add the 2026 snapshot as a separate ordered dataset, preserving MITRE's exact rank and
  CWE identifier.
- Retain future editions in the same way. Never replace an earlier list with the latest one.
- Record source URL, publication date, dataset window, dataset size, methodology reference,
  and any material methodology changes with each snapshot.
- Do not copy annual scores into the prevention verdict. Scores and ranks describe MITRE's
  prioritisation model; Atlas verdicts describe the result of Capstan's executable attempt.

The implementation should make the year explicit in identifiers (for example,
`TOP25_2025` and `TOP25_2026`) rather than maintaining one mutable `TOP25` constant.
The generated `docs/CWE-ATLAS.md` should render a distinct table for each year from those
source constants. The generated tables must not be hand-edited.

## 3. The 2026 ordered snapshot

The following is MITRE's 2026 order:

| Rank | CWE | Weakness |
|---:|---:|---|
| 1 | 79 | Improper Neutralization of Input During Web Page Generation |
| 2 | 78 | Improper Neutralization of Special Elements used in an OS Command |
| 3 | 89 | Improper Neutralization of Special Elements used in an SQL Command |
| 4 | 306 | Missing Authentication for Critical Functionality |
| 5 | 284 | Improper Access Control |
| 6 | 94 | Improper Control of Generation of Code |
| 7 | 22 | Improper Limitation of a Pathname to a Restricted Directory |
| 8 | 502 | Deserialization of Untrusted Data |
| 9 | 416 | Use After Free |
| 10 | 862 | Missing Authorization |
| 11 | 20 | Improper Input Validation |
| 12 | 787 | Out-of-bounds Write |
| 13 | 918 | Server-Side Request Forgery |
| 14 | 287 | Improper Authentication |
| 15 | 434 | Unrestricted Upload of File with Dangerous Type |
| 16 | 122 | Heap-based Buffer Overflow |
| 17 | 288 | Authentication Bypass Using an Alternate Path or Channel |
| 18 | 269 | Improper Privilege Management |
| 19 | 121 | Stack-based Buffer Overflow |
| 20 | 125 | Out-of-bounds Read |
| 21 | 200 | Exposure of Sensitive Information to an Unauthorized Actor |
| 22 | 863 | Incorrect Authorization |
| 23 | 693 | Protection Mechanism Failure |
| 24 | 77 | Improper Neutralization of Special Elements used in a Command |
| 25 | 98 | Improper Control of Filename for Include/Require Statement in PHP Program |

## 4. Delta from 2025

Twenty CWEs occur in both the 2025 and 2026 lists. Five enter the 2026 list and five leave
the Top 25:

| Change | CWE | Weakness | Existing Atlas record to review |
|---|---:|---|---|
| Enters | 287 | Improper Authentication | Currently classified `logic`: the existing note says authentication logic is a design decision and an authentication/session framework is on the roadmap. |
| Enters | 288 | Authentication Bypass Using an Alternate Path or Channel | Existing attempt is rejected with CWE-862: an unprotected alternate path to sensitive data is refused. Review whether this attempt covers the full alternate-channel scope of CWE-288. |
| Enters | 269 | Improper Privilege Management | Existing attempt is rejected with CWE-862: changing a sensitive record requires a grant. Review whether privilege lifecycle and management cases are covered, not just mutation of a sensitive field. |
| Enters | 693 | Protection Mechanism Failure | Existing attempt tests that the removed `trust()` escape cannot disable input protection. CWE-693 is broad; add or specify representative attempts for distinct protection-mechanism failures before making a broad claim. |
| Enters | 98 | Improper Control of Filename for Include/Require Statement in PHP Program | Existing attempt is classified `absent` because the language has no PHP include/require facility. Preserve the technology-specific scope; do not turn absence of PHP into a claim about every file-inclusion mechanism. |
| Leaves | 352 | Cross-Site Request Forgery (CSRF) | Retain its 2025 snapshot and all existing tests and work. |
| Leaves | 120 | Classic Buffer Overflow | Retain its 2025 snapshot and all existing tests and work. |
| Leaves | 476 | NULL Pointer Dereference | Retain its 2025 snapshot and all existing tests and work. |
| Leaves | 639 | Authorization Bypass Through User-Controlled Key | Retain its 2025 snapshot and all existing tests and work. |
| Leaves | 770 | Allocation of Resources Without Limits or Throttling | Retain its 2025 snapshot and all existing tests and work. |

The five entering CWEs already have records in `tests/cwe/atlas.py`. This proposal does not
assume that an existing record is sufficient evidence for a Top 25 claim. The CWE-specific
review must compare the attempt with the complete MITRE weakness definition, including its
scope, modes of introduction, consequences, and relevant child/parent relationships.

The five departing CWEs must not be deleted, weakened, or downgraded. Their 2025 benchmark
results remain part of the permanent regression history.

## 5. How the generated benchmark should report results

For each annual list, generate a table from the Atlas data with:

- MITRE rank and exact CWE identifier;
- the current weakest-attempt verdict, using the existing Atlas aggregation rule;
- the layer or layers recorded by the Atlas;
- a link to the underlying Atlas attempt(s);
- a clear indication where a verdict is conditional, not applicable, logic/design, or a gap.

Do not infer a stronger result from a related CWE. In particular, a test for a parent or
neighbouring weakness is not automatically evidence for a child weakness. A shared attempt
may support more than one CWE only where the record explains the mapping and the review
confirms that the attempt exercises the relevant weakness.

Keep two concepts separate in both code and prose:

1. **Benchmark membership:** whether MITRE included a CWE in a particular annual Top 25.
2. **Atlas standing:** what the current executable attempt demonstrates, under its stated
   assumptions and layer.

A CWE leaving the Top 25 does not remove its Atlas obligation. A CWE entering the Top 25
does not automatically change its Atlas verdict.

## 6. Validation and acceptance criteria for implementation

The implementation PR that follows this design should:

1. Add the 2026 list as an explicit, ordered, immutable dataset, sourced to MITRE.
2. Preserve the 2025 data and generated table byte-for-byte except for unavoidable formatting
   caused by rendering both years; do not change its membership or order.
3. Generate both annual tables from the executable Atlas data; no manually maintained
   standing or layer values.
4. Check that each snapshot has exactly 25 unique CWE identifiers, ranks 1–25 with no gaps,
   and no duplicate IDs.
5. Check the expected year-to-year membership delta: 20 shared, five entering
   (287, 288, 269, 693, 98), and five leaving (352, 120, 476, 639, 770).
6. Review all five entering records against the full MITRE definitions. Add or strengthen
   attempts where the existing one is too narrow; do not weaken existing tests.
7. Preserve the historical 2025 assurance plan and its tracking issue. Any new 2026 assurance
   target or deadline should be a separately agreed decision, not silently substituted for
   the existing 2025 programme.
8. Run the Atlas generator and its checks, confirm generated output is clean, and run the
   relevant test suite. Report exactly which commands and checks ran.

## 7. Out of scope

This design PR does not:

- change any Atlas verdict or claim that a newly listed CWE is prevented;
- remove any 2025 test or historical result;
- change the scope or deadline of issue #861 or
  `docs/CWE-TOP25-ASSURANCE-PLAN.md`;
- treat the 2026 scoring formula as a Capstan security metric;
- claim that passing the Top 25 demonstrates the absence of all vulnerabilities.

The governing principle remains: preserve the evidence, test the weakness itself, state the
assumptions, and make every annual benchmark reproducible.
