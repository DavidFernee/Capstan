# Proposed v1.0 severity ceiling

Decision requested under [#1148](https://github.com/DavidFernee/Capstan/issues/1148) and [#1081](https://github.com/DavidFernee/Capstan/issues/1081). Apply to a named release profile. This proposal does not change an existing release decision.

## Two separate decisions

1. Release rule. Block release for every unresolved in-scope Medium, High or Critical finding. No waiver at or above 4.0. An unscored finding, missing assessment or disputed rating that could reach the threshold blocks clearance. Require remediation and independent retest at the candidate digest. Record Low findings with ownership and disposition. If adopted, replace the conflicting exception language in both the mandatory assessment row and final checklist of the [release scorecard](../../docs/assurance/V1-RELEASE-SCORECARD.md). Do not infer a universal bound from passing this rule.
2. Research claim. For every admitted program and supported environment, every possible in-scope finding has a defensible rating, and all applicable ratings are below 4.0. Start with [FIRST CVSS v4.0 Base](https://www.first.org/cvss/v4.0/specification-document) in integer tenths. Treat other scoring profiles separately. Keep unscored safety or policy risks in their own assessment. A CWE number alone supplies no rating.

## What Lean checked

[SeverityBound.lean](CapstanVerification/SeverityBound.lean) uses abstract cases, properties and externally assigned scores. It does not implement the CVSS algorithm. The transfer theorem derives the ceiling from three independent obligations.

| Obligation | Required evidence for Capstan | Status |
|---|---|---|
| Rating coverage | For each possible in-scope case, supply at least one defensible rating, a reviewed vector, scoring version and reproducible calculation. Include all relevant disputed ratings. | Open |
| Impact coverage | Across the defined case universe, map every candidate outcome rated 4.0 or higher to a violation of a specified property. Include combinations of effects and observable differences across executions. | Open |
| Preservation | Prove no such protected property can be violated in any admitted execution, through source checking, CCAM, native lowering, runtime and deployment assumptions. | Open |

Before applying the theorem, justify that the universe contains every relevant program, execution, environment and finding. Do not define scope by the list of known findings. Demonstrate a nonempty supported profile, justify the model of possibility and check every rating against the scoring specification. An incomplete universe can make the theorem vacuous. A meaningful impact outside the property set requires revising the model or withdrawing the claim.

The abstract two-case countermodel proves that observing only 3.9 can coexist with an unobserved 4.0 even when all modelled properties hold. This establishes the need for impact coverage. Neither score describes a discovered Capstan defect.

## First concrete property

For a single transaction using the existing [transaction model](../../docs/architecture/TRANSACTION-TYPESTATE-FORMAL-MODEL.md), every successful trace beginning with commit starts in the commit-decided phase. Every finite sequence containing abort fails to complete successfully from that phase. A complete prepare, decide, commit, release trace succeeds. A failed trace here returns none, with no claim about rollback of external effects.

Next, establish which source operations correspond to this model, prove trace preservation through validated CCAM and the shipped native path, and independently review that mapping. This pilot supplies no CVSS rating or whole-class exclusion.

## Reproduce

From verification/lean with the pinned toolchain run `lake build CapstanVerification --wfail` and `lake env lean AxiomAudit.lean`. The root imports the module. The audit reports dependencies of all six results. Reviewers should check the model boundaries separately from proof compilation.

## SB-1 • a sharp Base-score bound for an impact-restricted profile

SB-1 excludes Critical (score at least 9.0). The original 3.9 goal remains separate. This section uses the eleven CVSS v4.0 Base metrics, with all optional metrics undefined. It does not cover Threat or Environmental scoring.

For a fixed pair of impact triples, allow **every** combination of the five remaining Base metrics. Under the checked table, the maximum is below 9.0 exactly when at least one of these statements holds.

1. None of vulnerable-system confidentiality, integrity or availability has High impact.
2. None of the three subsequent-system impacts is High, and vulnerable-system confidentiality and integrity are not both High.

The first condition alone caps the score at 7.9. Across the union the cap is 8.8 and is attained. Outside the union at least one assignment reaches 9.0 or above. That does not force a particular finding outside the union to be Critical. A more restrictive deployment may justify fewer metric assignments.

### Evidence and trust boundary

- [FIRST specification](https://www.first.org/cvss/v4.0/specification-document), Tables 22 and 24–30. The extraction uses [FIRST's calculator at c5b0d409](https://github.com/FIRSTdotorg/cvss-v4-calculator/tree/c5b0d409ae9f57c44264c6ce5f27d89298e1d32a). [check-sb1.cjs](check-sb1.cjs) enumerates 144 combinations per impact pair and checks each maximum against the embedded data. Of 104,976 assignments, 2,557 rate Critical. Of 729 impact pairs, 344 meet SB-1 uniformly. Counts describe a Cartesian product, not probabilities or observed Capstan findings.
- [SB1.lean](CapstanVerification/SB1.lean) indexes each triple by 9 × confidentiality + 3 × integrity + availability with None, Low and High encoded as 0, 1 and 2. The index of a pair is 27 × vulnerable + subsequent. Entry i occupies bits 7i through 7i+6 in a natural number and stores tenths. The Lean kernel checks the exact equivalence and bounds for the supplied table. The calculator, extraction and fidelity to FIRST are external dependencies. This is not a verified implementation of FIRST's scoring algorithm.
- The theorem sb1 transfers the bound to a model with complete ratings, faithful upper bounds and the proved impact restriction. The last premise is a new programme obligation. For a production claim, define the asset and system boundaries independently of the desired result. Derive the six impacts from permitted behaviour and justify completeness, including service loss, effects across boundaries and combinations. Prove the restriction through source, CCAM, native code, runtime and deployment. Do not delete cases from the universe merely because their impacts exceed the rule. If the restriction fails, use independently justified constraints on the other metrics or leave SB-1 open. Transaction ordering by itself does not imply these impact bounds.

### Reproduce the independent table check

From verification/lean, using Node.js and a trusted calculator checkout, run the following in addition to the Lean build and audit above. The script reads the pinned Git objects and executes the calculator code locally. It does not download code.

```sh
git clone https://github.com/FIRSTdotorg/cvss-v4-calculator.git /tmp/first-sb1
git -C /tmp/first-sb1 checkout --detach c5b0d409ae9f57c44264c6ce5f27d89298e1d32a
node check-sb1.cjs /tmp/first-sb1
```

## SB-2 • excluding High and Critical Base scores

[SB2.lean](CapstanVerification/SB2.lean) uses the same pinned table as SB-1. For each fixed pair of impact triples, **the maximum across all 144 remaining Base assignments is below 7.0 if and only if each of VC, VI, VA, SC, SI and SA is None or Low**. These levels describe individual impacts, distinct from overall severity.

| Impact profiles | Count | Maximum over the other five metrics |
|---|---:|---|
| All six None | 1 | 0.0 |
| Only None or Low, at least one Low | 63 | 6.9 for each profile |
| At least one High | 665 | At least 7.7 for each profile |

The 64 qualifying profiles span 9,216 assignments. Other profiles can still yield particular scores below 7.0. The calculator check over all 104,976 assignments found 29,278 High and 2,557 Critical. These are mathematical counts only. Reuse the reproduction commands above, including check-sb1.cjs, which checks both bounds.

The kernel checks the equivalence, tightness, an SB-1 profile outside SB-2, the conditional transfer and the implication from SB-2 to SB-1. The converse from a model's score ceiling to the six restrictions needs the additional assumption that the maximum is attainable for each case. That assumption may fail in a restricted deployment.

### Production obligations

1. Establish a complete case universe and faithful ratings, including every outcome of composed systems and multiple defensible ratings. Missing ratings must prevent certification.
2. For the vulnerable system prove separate upper bounds for confidentiality, integrity and availability. Derive them from independently specified assets, permitted disclosures, authorised state changes and service obligations. Do not treat a resource limit as a guarantee that a service remains available.
3. Repeat for subsequent systems. An unmodelled dependency cannot be assigned None by default. Provide an independent argument for each absent effect.
4. Prove these properties survive compilation and execution. If an impact may be High, justify a narrower range of other metrics and score those cases separately or leave SB-2 unresolved.

This is a score-table result and a conditional model theorem. It neither changes the language nor establishes a production Capstan ceiling. The earlier SB-1B design questions on #1149 remain open.
