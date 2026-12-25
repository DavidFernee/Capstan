# The v1.0 severity ceiling

Filed under [#1081](https://github.com/DavidFernee/Capstan/issues/1081) and the decisions record of
[23 December 2026](../../docs/architecture/DECISIONS-2026-12-23.md). #1148 (declared workflow order)
is a separate language decision.

## Status: adopted on 23 December 2026

David adopted the release rule on 23 December 2026, after an independent review of this pull request
(#1149). Any unresolved in-scope finding with a CVSS v4.0 Base score of 4.0 or higher blocks the 1.0
release. There are no waivers. This extends the v1.0 goal to exclude Medium findings as well as High
and Critical ones. The design principle behind it is that every vulnerability should be inexpressible.

**The authoritative rule is the [v1.0 release scorecard](../../docs/assurance/V1-RELEASE-SCORECARD.md).**
This document records the research behind the rule and the Lean results. Its summary of the rule and
definitions below is for convenience; where the two differ, the scorecard governs.

The same decision waived the three-way split of this pull request recorded on 14 December
(decision 7 of [14 December](../../docs/architecture/DECISIONS-2026-12-14.md)). The score tables and
their proofs stay in CI, and the release-rule text lives in the scorecard alone. The decision of
23 December supersedes the statement in decision 7 that SB-4 is not a v1.0 release gate: the gate is
the 4.0 ceiling, and SB-4 (every in-scope finding scores 0.0) remains the research goal.

## The rule and its definitions

**The rule.** No in-scope finding with a CVSS v4.0 Base score of 4.0 or higher may be unresolved at
the 1.0 release. Every in-scope finding has a recorded CVSS-B vector. There are no exceptions or
waivers. An unscored finding, a missing assessment or a disputed rating that could reach 4.0 blocks
release until it is resolved. Resolution means remediation and an independent retest at the
candidate digest. Findings below 4.0 are recorded with an owner and a disposition.

**In-scope** is the union of two sets:

1. every vulnerability in Capstan's own deliverables: the compiler, CCAM, lowering, the native
   backend, the runtime, the host adapters, the standard library, the toolchain and the release
   artefacts; and
2. any failure of a language guarantee in a program the compiler admits, at any stage (checker,
   CCAM, lowering, native code, runtime or host adapters), including an instance of a weakness
   class Capstan claims to exclude, as the CWE atlas lists.

Application logic in user programs is out of scope: no language can bound the impact of a program
that does what its author wrote.

**Definitions** (review finding H1):

- **The score** is CVSS-B, the Base score under the pinned
  [FIRST CVSS v4.0 specification](https://www.first.org/cvss/v4.0/specification-document), computed
  with the calculator revision the scorecard records. Threat (BT), Environmental (BE) and combined
  (BTE) scores never clear a finding.
- **Library-style scoring.** The compiler, runtime and standard library are scored as libraries, for
  the reasonable worst case: use the least restrictive exploitability metrics that any admitted
  program allows. A finding never scores 0, or lower than that worst case, because no known
  application calls the affected code.
- **Chains.** Findings that can be chained are scored as the chain, and the chain's score applies
  to each finding in it.
- **Disputed ratings.** Where more than one rating is defensible, the highest defensible rating
  governs.
- **Scope is frozen at the release candidate.** Changing the scope to clear a finding requires
  David's recorded decision, and the affected feature must actually be removed from the
  deliverables.
- **What counts as a resolution.** A finding is resolved only when it is fixed and independently
  retested at the candidate digest, or shown to be invalid with independent evidence. "Mitigated",
  "documented", "accepted risk", "won't fix", deployment guidance and rescoring are not resolutions.

**Trusted base** (review finding M4). The rule and the Lean results below assume, without proof:
the operating-system kernel and the hardware; the bootstrap seed compiler; the Lean kernel and the
pinned lean4checker; FIRST's calculator at the pinned revision; and FIRST's specification itself. A
defect in any of these is outside what the proofs establish, although a vulnerability that Capstan's
deliverables introduce through them is still in scope.

**The rule is only as strong as the search.** A release passes the rule when no unresolved finding
at 4.0 or higher is known. That is a statement about the findings the assessment looked for and
found, not a proof that none exist. The Lean transfer theorem below shows what a proof would need;
until its obligations are discharged, the assurance comes from the breadth of the assessment, the
language guarantees and their proofs.

**Practical effect** (from the review). Any in-scope finding with a High impact on the vulnerable
system blocks 1.0 however hard it is to exploit. Under library-style scoring any non-zero impact
scores at least 6.9 at the worst case (see SB-2 below). The gate is therefore close to "no in-scope
finding with any impact", which is SB-4.

## The research claim

For every admitted program and supported environment, every possible in-scope finding has a
defensible rating, and all applicable ratings are below 4.0. Start with FIRST CVSS v4.0 Base in
integer tenths. Treat other scoring profiles separately. Keep unscored safety or policy risks in
their own assessment. A CWE number alone supplies no rating. Passing the release rule does not
establish this claim.

## What Lean checked

[SeverityBound.lean](CapstanVerification/SeverityBound.lean) uses abstract cases, properties and externally assigned scores. It does not implement the CVSS algorithm. The transfer theorem derives the ceiling from three independent obligations.

| Obligation | Required evidence for Capstan | Status |
|---|---|---|
| Rating coverage | For each possible in-scope case, supply at least one defensible rating, a reviewed vector, scoring version and reproducible calculation. Include all relevant disputed ratings. | Open |
| Impact coverage | Across the defined case universe, map every candidate outcome rated 4.0 or higher to a violation of a specified property. Include combinations of effects and observable differences across executions. | Open |
| Preservation | Prove no such protected property can be violated in any admitted execution, through source checking, CCAM, native lowering, runtime and deployment assumptions. | Open |

Before applying the theorem, justify that the universe contains every relevant program, execution, environment and finding. Do not define scope by the list of known findings. Demonstrate a nonempty supported profile, justify the model of possibility and check every rating against the scoring specification. An incomplete universe can make the theorem vacuous. A meaningful impact outside the property set requires revising the model or withdrawing the claim.

The abstract two-case countermodel proves that observing only 3.9 can coexist with an unobserved 4.0 even when all modelled properties hold. This establishes the need for impact coverage. Neither score describes a discovered Capstan defect.

The theorem is close to modus ponens (review finding M4), and Lean now checks two trivial
instantiations of it. `transfer_vacuous_scope` shows that the ceiling holds for any model with an
empty scope. `restated_cover_trivial` shows that if the property set merely restates the threshold
("violated" meaning "rated 4.0 or higher"), impact coverage holds for free and the preservation
obligation is the ceiling itself. Neither says anything about Capstan. The theorem adds value only
when the universe and the property set are justified independently of the ratings. The model also
has no notion of what has been *observed*: `possible` is an abstract predicate, and nothing here
formalises a search, an assessment or a set of observed findings (review finding L5). The
countermodel treats "observed" informally, as a subset of the possible cases.

## First concrete property

For a single transaction using the existing [transaction model](../../docs/architecture/TRANSACTION-TYPESTATE-FORMAL-MODEL.md), every successful trace beginning with commit starts in the commit-decided phase. Every finite sequence containing abort fails to complete successfully from that phase. A complete prepare, decide, commit, release trace succeeds. A failed trace here returns none, with no claim about rollback of external effects.

Next, establish which source operations correspond to this model, prove trace preservation through validated CCAM and the shipped native path, and independently review that mapping. This pilot supplies no CVSS rating or whole-class exclusion.

## Reproduce

From verification/lean with the pinned toolchain run `lake build CapstanVerification --wfail` and `lake env lean AxiomAudit.lean`. The root imports the module. The audit reports the axiom dependencies of every result in this pull request: 109 theorems (25 in the severity and scoring modules, 71 in the transaction pilot modules and 13 in the Bosun recovery fragment), among the other modules it covers. All of them use only `propext`, `Quot.sound` and `Classical.choice`, and the transfer theorem, SB-1, SB-2 and SB-4 use none. The audit prints its results and does not yet fail CI on a new axiom; that is CI-lane follow-up work. Reviewers should check the model boundaries separately from proof compilation.

## SB-1 • a sharp Base-score bound for an impact-restricted profile

SB-1 excludes Critical (score at least 9.0). The adopted 4.0 release rule is separate. This section uses the eleven CVSS v4.0 Base metrics, with all optional metrics undefined. It does not cover Threat or Environmental scoring.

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

Over 104,976 Base assignments, FIRST returned 144 None, 15,438 Low, 57,559 Medium, 29,278 High and 2,557 Critical. The largest observed Low score was 2.4. The release rule's boundary is 4.0, so a score of 3.9 or less passes it. These counts and extrema come from enumeration, not a Lean implementation of the scoring algorithm.

For an optional second check, pass a trusted clone of [Red Hat Product Security's calculator](https://github.com/RedHatProductSecurity/cvss-v4-calculator/tree/b0930b7646be5892492df16ba81cd8d8423eb49a) as the second directory argument to check-sb1.cjs. It executes the pinned Git object. 522 numeric scores differ. The independent review of 23 December 2026 characterised them, and check-sb1.cjs now asserts it when the second checkout is supplied: in every one of the 522 cases Red Hat's score is exactly 0.1 higher than FIRST's, and no difference changes the qualitative band (None, Low, Medium, High or Critical). All classifications at zero and below 4.0 and all 729 pairs of extrema agree. FIRST's calculator gives no Base score between 2.5 and 3.9, and every difference is 0.1, so no difference of this size can cross the 4.0 line. The root cause of the +0.1 differences has not been traced, so do not infer full equivalence of the calculators; FIRST's calculator at the pinned revision is the reference. The check needs local clones of both calculators and is not run in CI; it was last run with Node.js 22.23.5 on 23 December 2026.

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
| Conditional score bounds | 4/4 | SB-1 through SB-4 on the supplied Base-score tables |
| Capstan transfer obligations closed | 0/3 | Rating coverage, impact coverage and end-to-end preservation |
| Universal Capstan guarantees established | 0/4 | All four remain conditional |

The axiom audit covers 25 theorems in the severity and scoring modules, 71 in the transaction pilot modules and 13 in the Bosun recovery fragment. These counts measure checked work, not progress towards the release rule, which the scorecard measures. The first row says only that four table theorems are proved; it is not a share of any Capstan guarantee. The three transfer obligations share dependencies and have no effort weights, so the rows are closure counts, not percentages of the work.
