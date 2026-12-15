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

## SB-3 and SB-4 • when the bounds coincide

SB-3 means a CVSS v4.0 Base score below 4.0. This research note defines SB-4 as a Base score of 0.0 for every rated in-scope case. Neither missing evidence nor an unscored finding counts as zero. A score of zero does not establish absence of defects or safety in a particular deployment.

[SB34.lean](CapstanVerification/SB34.lean) uses SB-1's maximum table and a minimum table in the same encoding. Both are checked against FIRST by the same reproduction command. The kernel proves the following results over the extracted tables.

| Question for a fixed impact profile | SB-3 | SB-4 |
|---|---|---|
| Do **all** 144 assignments qualify? | Only when all six impacts are None | Only when all six impacts are None |
| Does **any** assignment qualify? | Exactly when the three vulnerable-system impacts are None or Low | Only when all six impacts are None |

There is one uniformly qualifying profile out of 729 for either target. Every other profile has a maximum of at least 6.9. For 215 additional profiles, some assignments meet SB-3 and others do not. A restricted case with the table minimum 1.0 and maximum 6.9 illustrates why proving SB-3 in a restricted model need not prove SB-4. A minimum alone provides no universal guarantee.

The implication chain is SB-4 → SB-3 → SB-2 → SB-1. The conditional SB-4 theorem requires rating coverage, a faithful score bound and all six impacts proved None. Conversely, the proof that SB-3 forces every impact to be None assumes the maximum can occur for each case. Keep that assumption explicit.

### Reproduction and limitations

Over 104,976 Base assignments, FIRST returned 144 None, 15,438 Low, 57,559 Medium, 29,278 High and 2,557 Critical. The largest observed Low score was 2.4. The policy boundary remains 3.9. These counts and extrema come from enumeration, not a Lean implementation of the scoring algorithm.

For an optional second check, pass a trusted clone of [Red Hat Product Security's calculator](https://github.com/RedHatProductSecurity/cvss-v4-calculator/tree/b0930b7646be5892492df16ba81cd8d8423eb49a) as the second directory argument to check-sb1.cjs. It executes the pinned Git object. With Node.js 24.24.0, 522 numeric scores differed. All classifications at zero and below 4.0 and all 729 pairs of extrema agreed. The cause of those numerical differences remains unverified. Do not infer full equivalence of the calculators.

The remaining Capstan obligation is to derive impact bounds from independently specified assets, permitted behaviour and service guarantees. In a restricted profile, justify every excluded metric assignment before calculating a conditional maximum. Never infer None from missing evidence. No production claim, acceptance policy or language feature changes here.

## SB-1B pilot • transaction observations

[TransactionObservations.lean](CapstanVerification/TransactionObservations.lean) models one in-memory transaction with private staged and committed natural numbers. The initial phase and operation sequence are provisionally public. The observer sees one acceptance bit per attempt and the final phase. Rejection preserves the cell and processing continues. The successful-trace theorem links the all-accepted case to the earlier fail-fast model.

| Property checked for finite sequences | Evidence still required |
|---|---|
| Equal initial phases and operation sequences yield equal response bits and final phase, even if payloads differ. A separate theorem shows the phase itself can be distinguished. | Decide whether phases and operation sequences are public. Account for timing, resource use and any additional output. |
| A committed-value change requires an accepted commit from the decision phase and publishes the staged value. Without a commit the committed value is unchanged. | Establish who may request operations, ownership, persistence and correspondence with actual effects. |
| Every finite request list produces exactly as many responses as requests. | Specify a workload and service deadline. The model has no scheduler, failures of external services or elapsed time. |

No subsequent system is modelled. All six impact classifications remain unassigned. This pilot does not establish a CVSS ceiling, authorise disclosure, change the language or bind CCAM to a new representation.

## SB-1B pilot • bounded replies

[TransactionOutput.lean](CapstanVerification/TransactionOutput.lean) adds a fixed public permission predicate for one principal and one resource. Each attempt costs one abstract output step and one byte, including rejection. A candidate cell becomes visible only when the reply advances. A trap preserves the current cell and ends the batch. Earlier successes remain visible.

* A committed value can change only on an allowed commit from the decision phase with a successful positive reply. Denying commit throughout preserves that value across the batch.
* A finite batch completes exactly when remaining steps and remaining bytes each cover the request count. Instruction exhaustion takes priority. Output exhaustion consumes one step. With four steps, write, prepare, decide and commit succeed with four bytes. Three bytes leave the old committed value and the decision pending.
* Equal public phase, operations, policy and initial output machine yield equal public outcomes across private payloads. A deterministic receiver folding those bytes from the same state agrees in both runs. Both runs may still cause effects.

These are model assumptions about visibility and publication. Deployment still requires authority provenance, persistence, real I/O and scheduling semantics, and a refinement proof for compiled transactions. No CVSS impact is assigned.

### Returning after the final reply

[TransactionReturn.lean](CapstanVerification/TransactionReturn.lean) specialises a known public operation list, phase and fixed policy to a list of reply bits. For arbitrary finite lists, emitting those bits and returning gives exactly the output state and trap behaviour of the transaction model followed by a void return. The return guard agrees with the signed integer admission function in NativeMachineBridge. That bridge omits output and uses mathematical integers. Machine code, real I/O and compilation of private state updates remain outside this result.

For **n** attempts, successful return requires and suffices to have **n + 1 remaining steps and n remaining bytes** in this fragment. The extra step is required even for zero attempts. With four steps and four bytes the example publishes the staged value and emits four positive replies, then traps on return. A caller cannot infer rollback from that trap. If the design requires completion after publication, reserving the return step before starting would cover this fragment. Real workloads also require bounds for all intervening instructions. No transaction semantics change is assumed.

### Evaluator comparison

From the repository root with Lean and the test compiler available, run in a clean checkout under Bash.

```bash
set -e
make -j3 build/capstanc-test
bin/capstan-test test verification/ccam_assurance_transition_tests.cap
(
  cd verification/lean
  lake build CapstanVerification --wfail
  lake env lean AxiomAudit.lean
  generated=$(mktemp ../reply_XXXXXXXX.cap)
  trap 'rm -f "$generated"' EXIT
  lake env lean --run TransactionOutputCheck.lean > "$generated"
  test "$(grep -c '^    assert(check_reply' "$generated")" = 2232
  ../../bin/capstan-test test "$generated"
)
```

The generator uses writes and out-of-phase commits to produce every binary reply sequence of length 0 through 4. For each of 31 sequences, fuel and capacity independently range from 0 through 5. Each case runs twice, once up to the return and once including it. All 2,232 comparisons passed for halt status, absence of a return value, trap, steps and exact bytes. The existing transition suite passed 55 tests including imports. The generated suite passed 83 including imports. Counts overlap. Only byte emissions and the trailing void return execute in the Capstan evaluator. The cell and policy remain in Lean.

### Proposed whole-batch admission

[TransactionAdmission.lean](CapstanVerification/TransactionAdmission.lean) checks the full budget before starting. This optional experiment assumes an exclusive snapshot of both counters and an external check whose own cost is excluded. It changes observable behaviour on short budgets, so adopting it needs a design decision.

| Four requests, four bytes free | Existing fragment | Proposed admission |
|---|---|---|
| Four steps free | Publishes, emits four replies, then traps on return | Rejects before the first operation |
| Five steps free | Publishes and returns | Same result and trace |

The gate accepts exactly when the original fragment can finish. Every trap under the gate preserves the entire initial cell, byte trace and counters. Insufficient steps take precedence at admission even if ordinary execution would reach a byte limit first. On success, the original batch determines the final cell. The trace extends the previous bytes by exactly the computed replies. A denied request still consumes a reply and can occur in a successfully returned batch.

For two successive batches of lengths **m** and **n**, after the first succeeds the second fits exactly when the original available budget covered **m + n + 2 steps** and **m + n bytes**. Even an empty batch needs its return step.

The evaluator comparisons above cover the original fragment. The gate exists only in Lean. Shared budgets, concurrent changes, additional instructions and external publication failures require separate treatment. No general rollback or severity claim follows.

### Successive batches under one policy

[TransactionSeries.lean](CapstanVerification/TransactionSeries.lean) carries the private cell and remaining budget from one admitted batch to the next. It records the phase and full output outcome after each batch and stops on the first budget rejection. A denied operation can still produce a negative reply within a successfully returned batch.

* For **N requests in B batches**, every batch returns exactly when **N + B steps and N bytes** are available initially. Empty batches count toward B. An empty series costs nothing.
* With equal initial phase, output state, policy, operations and batch boundaries, private payloads cannot change the recorded history. This includes the first trap, the counters and all intermediate traces. Timing and private cell contents are outside the observation.
* A fixed policy denying commit preserves the initial committed value throughout any finite series, since the preservation theorem applies to every prefix.
* Rejection preserves the state at the start of the rejected batch. For example, with five steps and four bytes, the four-request example commits and returns. A following empty batch cannot return and is rejected. The earlier value remains published and no later batch runs.

This is per-batch admission. A caller requiring all-or-nothing execution across batches needs a separate contract. Batch boundaries are public inputs because they determine return costs. Changing principals, changing permissions, concurrent writers and recovery after interruption remain outside the model.

### Revocation at batch boundaries

[TransactionRevocation.lean](CapstanVerification/TransactionRevocation.lean) takes a public sequence of permission predicates for one owner. Each batch uses its indexed predicate throughout. A constant schedule reproduces the earlier series exactly. Equal public histories still follow under the same schedule, starting index, phase, output state, batch boundaries and operation sequence.

After any prefix, denying commit for the following batches preserves the committed value throughout that interval. This holds even if earlier work exhausted the budget. For a cell already in `commitDecided`, the stronger result holds that the **entire cell** stays unchanged for every finite request sequence during denial. The output and counters can still change.

For example, write, prepare and decide in batch zero. Deny commit in batch one and restore permission in batch two. A fresh commit request in batch two publishes the staged value. The accumulated replies are 1, 1, 1, 0, 1. Restoring permission alone does not issue a request.

The [database history contract](../../docs/database/TRANSACTION-HISTORY-SEMANTICS.md) already distinguishes cancellation before and after a commit decision. A caller cannot cancel a recorded decision after that boundary. This proof concerns permission to perform an operation in the in-memory model. It establishes neither durability nor eventual completion by a recovery service. The schedule is external and fixed across compared runs. Mid-batch changes, multiple principals and authorisation of recovery remain separate obligations.

### Multiple callers and a fixed owner

[TransactionPrincipals.lean](CapstanVerification/TransactionPrincipals.lean) models one cell with an immutable owner and a trusted caller identity per batch. The proposed rule requires both ownership and a current operation grant. It assumes identity has already been authenticated. It does not implement identity checks, delegation, transfer or a recovery principal.

* Every finite sequence of non-owner batches leaves the whole cell unchanged, including its private staged value.
* For mixed callers, a changed final committed value implies an owner batch with a current commit grant. The witness identifies a batch where the committed value differs between the prefixes immediately before and after it.
* An admitted non-owner batch of N requests still consumes N + 1 steps and N bytes. Preserving the cell alone gives no per-caller availability guarantee.

### Independent resource transitions

[TransactionIndependence.lean](CapstanVerification/TransactionIndependence.lean) uses the existing [linear transaction context](../../docs/architecture/TRANSACTION-TYPESTATE-FORMAL-MODEL.md) directly. It adds no owner policy or admission gate. For any finite action list, swapping adjacent actions on distinct resource identities preserves the final checked context or rejection. The prefix and suffix are arbitrary. Every accepted trace starting with a linear context preserves linearity and the ordered resource identities.

This equality concerns the final optional context. It says nothing about diagnostic order, intermediate visibility, shared storage, I/O or resource contention. Two transaction identifiers can still refer to overlapping database data.

| Evidence level | Checked here | Dependency for stronger claims |
|---|---|---|
| Design | Seven checked theorems about the existing context and its transitions | Justify the correspondence of abstract identities to runtime resources |
| Executable reference models | Bosun protocol 13/13, storage assurance 46/46, WAL crash 6/6 and history 7/7 | Map the richer persistence and acknowledgement phases to the abstract protocol |
| Compiler and runtime | The typestate design identifies the model as separate from the compiler | Verify source ownership rules, branch joins, rejection fixtures, CCAM and native preservation, and concrete storage recovery |

Reference results are from the PR tree at `7bcff4a2`. Suites include imported tests and overlap. The protocol suite checks rejection of abort after the decision and rejection of acknowledgement before durability. Neither test establishes a refinement theorem. Reproduce from the repository root with the test compiler built.

```bash
set -e
for suite in bosuns_locker_protocol bosun_assurance_storage_tests bosun_wal_crash_tests bosuns_locker_history
do
  bin/capstan-test test "verification/$suite.cap"
done
```

### Bosun persistence and recovery fragment

[BosunRecovery.lean](CapstanVerification/BosunRecovery.lean) encodes the eight valid combinations of lifecycle phase, durability, visibility and acknowledgement in the [reference model](../bosuns_locker_protocol.cap). It covers persistence, acknowledgement and recovery only. Each failed operation retains the prior snapshot. Repeating recovery with the same evidence gives the same status and state. Once acknowledged, the state survives any finite sequence of these operations, including rejected operations. This does not imply that recovery always succeeds.

| Initial phase | Commit record found | No record found |
|---|---|---|
| Unstarted | Reject | Reject |
| Active, preparing, aborting or aborted | Reject | Resolve aborted |
| Commit decided | Resolve durable, unacknowledged | Resolve aborted |
| Durable or acknowledged | Retain state | Reject inconsistent evidence |

The reference model distinguishes crash resolution from caller cancellation. The result for a pending decision assumes the supplied log observation is authoritative. A failed read cannot be treated as proof of absence. The model has no representation of read failure or uncertain evidence.

For the same transaction, after recovery from a pending decision, acknowledgement succeeds exactly when the commit log position is positive and covered by the durable log position. The preservation result assumes a fixed commit position and a nondecreasing durable position. The single-commit storage model also caps the durable position at the commit position once a commit is appended. The proof does not establish that disk writes obey these premises or that the correct record was selected.

[The test generator](BosunRecoveryCheck.lean) compares all eight valid snapshots at budgets 0, 1 and 17 across four event choices. All 96 cases matched on status, resulting state and preservation of the input. A further 19 valid log snapshots, including the maximum signed 64-bit position, agreed on crash survival and both acknowledgement paths. All 128 tests passed including 13 imported tests. These comparisons omit error strings and malformed input. The implementation still needs a verified connection from storage and recovery code to the model.

Run from the repository root under Bash with the test compiler built.

```bash
set -e
cd verification/lean
lake build CapstanVerification --wfail
lake env lean AxiomAudit.lean
generated=$(mktemp ../bosun_XXXXXXXX.cap)
trap 'rm -f "$generated"' EXIT
lake env lean --run BosunRecoveryCheck.lean > "$generated"
test "$(grep -c '^test "Bosun ' "$generated")" = 115
../../bin/capstan-test test "$generated"
```

### Progress snapshot for this proposal

| Measure | Complete | Scope |
|---|---:|---|
| Conditional score bounds | 4/4 (100%) | SB-1 through SB-4 on the supplied Base-score tables |
| Capstan transfer obligations closed | 0/3 (0%) | Rating coverage, impact coverage and end-to-end preservation |
| Universal Capstan guarantees established | 0/4 (0%) | All four remain conditional |

The axiom audit covers 23 theorems in the severity and scoring modules, 71 in the transaction pilot modules and 13 in the Bosun recovery fragment. These counts measure checked work. The three transfer obligations share dependencies and have no estimated effort weights. The percentages report closure only.
