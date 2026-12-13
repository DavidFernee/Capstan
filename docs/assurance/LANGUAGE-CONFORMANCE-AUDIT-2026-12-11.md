# Capstan language conformance audit

**Baseline** `9574493a3a7d7d42984ba755e8075f06701ec026`, tree `3983191a31f9bca2e331d59c91d8204cfd5424ad`. Codex, 11 December 2026. Linux x86-64, GCC 14.2.0, Python 3.12.16. This pass covers all 54 areas of the repository’s conformance matrix through fixtures. Source inspection concentrated on the specification, name resolution, evaluation and the test oracles. It was not an exhaustive line review of the compiler, runtime, standard library or formal developments.

## Findings

### L1. Struct methods occupy user-declarable top-level names

The published core permits a struct `Note` with a method `value()` and a separate function `Note__value(Note n)`. Their source names and call forms differ. The front end reports a duplicate declaration before either backend runs. With the free function renamed to `note_value`, the same program checks, builds and produces the expected result. This is the converse of the existing Annex E.1.1 deviation, which records that the generated name can be called. It also causes well-formed source to be refused. [Identifier rules](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/spec/05-lexical.md#L76-L88) · [Struct methods](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/spec/07-declarations.md#L113-L137) · [Parser lowering](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/compiler/parser.cap#L1164) · [Generated-name convention](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/compiler/checker.cap#L4991-L5004)

**Acceptance criterion.** Give the lifted method an identity disjoint from source identifiers and resolve method calls through the owning type. Test coexistence with a free function of the old generated spelling. Check that each call reaches its own declaration. Address existing code that calls the Annex E alias as a compatibility decision.

### L2. The published reserved-name list lags the compiler

The pinned compiler rejected three independent one-variable programs naming a local integer `StandardOutput`, `Environment` or `NetAddress`, each with CWE-694. All three names occur in the implementation's host-type list and are absent from the explicit list in Annex C.4. The annex identifies its historical reference revision. A reader targeting current main cannot obtain the complete current vocabulary from that list. This is specification drift. The observed rejections implement the reserved-type rule. [Annex C.4](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/spec/annex-c-implementation-defined.md#L59-L74) · [Host types](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/compiler/ast.cap#L430-L435) · [Reservation check](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/compiler/checker.cap#L5409-L5413)

**Acceptance criterion.** Publish the current reserved set alongside its revision and compare the complete set with the front end in CI. Retain a nearby permitted identifier as a positive control.

### L3. The built-in signature test reports success with a nonfunctional compiler

The real compiler run reported 74 matching signatures. As a negative control, running the same test with `/bin/false` produced the same success message and exit status. The test looks for one arity-diagnostic pattern, and never requires a usable compiler or a recognized built-in. This directly weakens the evidence for the 74-signature claim. [Signature test](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/tests/spec_signatures.py#L39-L68)

**Acceptance criterion.** Require the compiler to accept a typed positive fixture for each documented signature where its mode and authority permit it. Check the expected failure and diagnostic on wrong-arity fixtures. A runner that fails every invocation must make the test fail.

### L4. The ordinary C conformance loop can miss a wrong exit status

The loop compares stdout against the golden file and the bootstrap output. It does not save or assert the program's exit status before moving to the comparison. An incorrect termination after writing the expected bytes could pass that check. The specification-example driver checks status explicitly. The audit independently required zero status as well as exact stdout for all 106 ordinary acceptance fixtures on both backends. All passed. This finding concerns the regression gate. [C conformance loop](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/tests/run.sh#L1458-L1470) · [Program completion](https://github.com/DavidFernee/Capstan/blob/9574493a3a7d7d42984ba755e8075f06701ec026/spec/15-execution.md#L9-L15)

**Acceptance criterion.** Assert the expected exit status separately for C and stage 0. Include a harmless fixture with correct stdout and a prescribed nonzero return to exercise the oracle.

## Coverage and execution results

| Surface | Fresh evidence at the audit pin |
|---|---|
| Bootstrap and backends | Both C and native fixpoints reproduced. Stage 2 and stage 3 generated C SHA-256 `e11daa3b26c2ae8437e1ff30839a732295398f42cb4d90f2aaf8b76408f57098`. |
| Lexing and grammar | 110 productions, 963 corpus programs accepted by the grammar, 104 syntax errors rejected. The grammar driver also compared its designated cases with the compiler. |
| Stable-core clauses 5–15 | 34 published programs met expected stdout and exit status on the C and direct-native backends. The C example driver also matched stage 0 on 32, with two documented exemptions for resource limits. All 23 published rejections produced the expected diagnostic. The existing Annex E.1.1 deviation remained present. |
| Types, declarations, generics, interfaces, Result, closures, control flow, expression order, built-ins and extensions | All 106 top-level acceptance programs produced expected stdout and exited zero on C and direct-native. All 533 rejection and 246 diagnostic fixtures returned status 1, contained their declared diagnostic and left no generated file. Each fixture used its declared flags. These corpora include extension features such as grants, linear values, contextual output, secrets, modules and host handles. |
| Runtime, collector and recovery | Direct-native matched the expected status 101 and diagnostic on all 60 runtime fixtures. All 3 GC programs matched golden stdout and exited zero. All 7 recovery fixtures produced their expected ordered diagnostics. The C runtime unit driver reported 375,674 checks and zero failures. |
| Range analysis and authorisation | The range driver reported 529 exact bound operations, 837,936 sound interval operations and 380,880 sound comparison facts for its tested cases. The grant reference model passed 59 self-checks. The sendability table matched on all 74 rows. |
| Tools and published contract | The formatter matched its golden layout. The language server matched compiler diagnostics on 885 programs, with 3,602 checks passing. The spec site passed its link and reproducibility check. |
| Coverage denominator | The inventory contains 932 tagged fixtures across 54 areas. Fixtures exercised in this pass span all 54. Area coverage measures breadth. It does not show that every clause, path or feature combination has been independently verified. |

The C and native backends share the front end. Agreement between them cannot detect a shared rejection such as L1. The source language and the C-free research machine also have different scopes. This report makes no production-correctness, universal CWE-exclusion or formal refinement claim. The earlier [evidence-freshness audit](EVIDENCE-FRESHNESS-AUDIT-2026-12-11.md) remains a separate review of the assurance gate.
