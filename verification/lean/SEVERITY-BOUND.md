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
