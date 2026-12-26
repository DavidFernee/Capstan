# Formal verification obligation matrix

> **Direction update (30 November 2026).** [Amendment 2 of the native compiler architecture RFC](../architecture/NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles) makes the HOL kernel written in Capstan (`lib/hol/`) the proof of record. Lean's role is now to restate the key theorem statements independently, as a check on the specification; the executable CCAM models are the test oracle. This document is kept as written: where it names Lean as the primary proof environment, read it with that change.

**Status:** programme baseline; not a claim of complete language verification  
**Reviewed baseline:** mainline commit `3187b3adc3d9b2f5476c2d25ed410da1ec1c88ce` (2026-11-27)  
**Primary formalisation:** Lean 4.19.0, pinned by `verification/lean/lean-toolchain`  
**Normative machine document on this branch:** `docs/architecture/CCAM.md`

This matrix is the control document for formal-verification claims. A proof is counted only when (1) the theorem is checked on the exact recorded commit, (2) its assumptions and axiom dependencies are audited, (3) its model is traced to the normative specification, and (4) the implementation correspondence required by the claim is separately established. A green build alone is not evidence of specification or implementation correctness.

## Status vocabulary

- **Proved in model:** a named machine-checked theorem exists. This says nothing by itself about the adequacy of the model.
- **Partially proved:** a restricted fragment or conditional representation lemma is proved.
- **Specified, unproved:** the normative document states behaviour, but no adequate theorem establishes it.
- **Not modelled:** the current formal machine has no representation of the feature.
- **Blocked by specification dependency:** formalisation must wait for an authoritative semantic decision or a dependency to be integrated.

## Obligation matrix

| Area | Normative requirement / semantic object | Current Lean evidence | Status | Required closure evidence |
|---|---|---|---|---|
| Value domain | Disjoint signed-64 integer and boolean values | `Core.lean`: value/type definitions and signed-64 boundary theorems | Partially proved | Prove representation correspondence to the production runtime's integer and boolean encodings |
| Register typing | Fixed register type vector; uninitialised reads trap; writes preserve declared type | `Core.lean`: typed reads/writes and operation preservation | Partially proved | Connect the actual CCAM parser/validator and runtime register implementation to the formal register relation |
| Addition | Mathematical addition with signed-64 overflow trap | `checkedAdd_sound`, execution preservation and operand-error precedence | Partially proved | State and prove exact arithmetic equation and trap partition for all operands; establish runtime refinement |
| Subtraction/multiplication | Mathematical operation with signed-64 overflow trap | Generic checked-op preservation and result-range results | Partially proved | Prove full operation equations and exact overflow iff conditions; establish implementation correspondence |
| Division | Truncation toward zero; zero divisor and MIN/-1 trap | Zero-divisor and MIN/-1 trap results; result-range theorem | Partially proved | Prove quotient equation, sign/absolute-value laws, uniqueness, and equivalence to runtime primitive |
| Remainder | Remainder equation and remainder-by-zero behaviour | Formal model defines `MIN % -1` as zero | Partially proved | Prove the full remainder equation, sign and range properties; establish correspondence with the Capstan primitive and evaluator |
| Comparisons/boolean | Typed integer comparisons and boolean negation | Typed execution and preservation lemmas | Partially proved | Prove exact value-level equations and validator/runtime correspondence |
| Control-flow targets | Jumps and branches remain within function instruction bounds | `Fin`-indexed targets and bounded PC model; sequential-PC lemmas | Partially proved | Formalise raw decoded targets and prove validator rejection/soundness; cover every branch form |
| Single-frame step | Each instruction yields continuation, return, or explicit trap | `machineStep`, explicit outcome classification, functional determinism | Proved in restricted model | Establish adequacy against the full CCAM transition contract; include integrated calls and resource limits |
| Register preservation | Every successful transition preserves register typing | `machineStep_preserves_well_typed` and operation-level lemmas | Proved in restricted model | Lift from single frame to every frame and the complete stack invariant |
| Call depth | Bounded stack push/pop properties | Separate call-stack abstraction lemmas | Partially proved | Integrate stack into machine state and prove depth check, call transition, return transition, and stack invariant |
| Calls and arguments | Named function lookup; left-to-right argument reads; exact arity/type checks; frame initialisation | `MultiFunction.lean` proves typed signatures/argument and frame-initialisation contracts; `MultiFrame.lean` defines heterogeneous frames and stack-push facts. Open PR #549 specifies ordered register reads and first-failure precedence as a separate subtransition; it does not yet include function lookup or frame construction. `MachineInstr` still has no call constructor and these contracts are not integrated into dispatch | Protocol modelled; execution not modelled | Define validated function table and dependent signatures in the whole-machine state; prove call-site lookup, argument evaluation order, callee-frame construction and bounded push as one transition |
| Return semantics | Return type check; caller destination validation; atomic pop-and-write; entry return | `MultiFrame.lean` models typed return commit and void return checks. Open PR #547 adds an immutable abstract stack return commit/pop transition and depth-preservation lemmas, but it is not integrated into instruction dispatch or the machine step; terminal observations and budget accounting remain open | Protocol modelled; execution not modelled | Integrate return as one small-step transition; prove no successor on failure, exact caller restoration, entry-return outcome and one-step accounting |
| Instruction budget | Consume exactly one step per executed instruction; trap before overrun | Separate budget wrapper and accounting lemmas | Partially proved | Integrate budget into whole-machine transition and prove exact accounting for calls, returns, halts and traps |
| Structural validator | Reject malformed schemas, unknown functions, bad indices, invalid signatures and fall-through | PR #151 adds the Lean 4.19 single-frame program model; merged PR #163 adds a Capstan-native in-memory validator for the supported single-frame subset. Neither is connected to the other by a refinement theorem | Partially modelled; implementation not connected | Add raw-byte/JSON decoding and whole-program validation; prove validator soundness against the exact Lean `FiniteProgram` consumed by the evaluator, then establish implementation correspondence |
| Whole-program safety | Validated configurations preserve invariants and make progress, terminate, diverge or explicitly trap | No multi-function configuration | Not modelled | Prove whole-machine preservation, progress-or-explicit-trap, determinism, and trace-level safety |
| Runtime representation bridge | Production register-list representation corresponds to formal register file | `RuntimeBridge.lean`: conditional read/write correspondence under an explicit relation | Partially proved | Prove integer type-tag decoding, constructor paths, field-level mutations, dynamic bounds checks and all runtime operations establish/preserve the relation |
| Capstan-native CCAM evaluator | The normative evaluator is implemented in Capstan and matches the formal machine | PR #142 merged the restricted single-frame evaluator in `verification/ccam_core.cap`; merged PR #163 adds a typed in-memory validator for opcode operands/types, branch targets, return contracts and reachable fall-through. PR #151 adds a separate initial Lean single-frame program model. Calls/frames and Lean-to-implementation correspondence remain absent | Implemented in a restricted executable slice; partially modelled; not formally connected | Complete JSON/program validation, calls/frames and configuration semantics; prove validator soundness and evaluator refinement to the integrated Lean transition system |
| Source semantics | Source-language evaluation/lowering agrees with `LANGUAGE-CORE.md` | Source-level semantics are owned by the language-semantics workstream; no connected simulation theorem here | Blocked by specification/interface dependency | Freeze the source judgment and typed IR boundary; prove source-to-CCAM simulation |
| Derived IR / optimisations | Every transform preserves observable semantics | No connected optimisation proof chain | Not modelled | Define IR semantics and prove each pass simulation/refinement, including pass composition |
| Native code generation | Generated native code implements CCAM behaviour | No machine-code semantics or backend correctness theorem | Not modelled | Prove backend refinement to a documented ISA/ABI model; account for runtime calls and linking |
| Memory, heap, GC | Bounds, object validity, allocation and collection invariants | Excluded from CCAM v0.1 | Not modelled | Specify heap semantics and ownership/capability discipline; prove memory safety and collector correctness |
| Effects, IO, concurrency | Explicit effects, isolation, scheduling and observable traces | Excluded from CCAM v0.1 | Not modelled | Define effect/concurrency semantics; prove race freedom or the actual promised concurrency guarantees |
| Security properties | Confidentiality, integrity, capability isolation and non-interference where promised | Separate security/assurance documents; not implied by current integer/register theorems | Not modelled by this proof slice | Formal threat model, attacker model, property statements, and proofs/refinement for each guarantee |
| Injection provenance checker (retired: the analysis was replaced on 25 December 2026 by labelled types and `check_choices()`, which have no Lean model yet) | The former laundering analysis's transfer functions and prohibited byte reconstruction | `InjectionChecker.lean` restricted source-fragment model; `InjectionSinks.lean` protected-sink model; `InjectionValue.lean` separate value-level reference domain with strong local updates and scalar/aggregate/control-dependency transfers | Model fragments only; the value domain is not yet connected to the production checker; source correspondence is fixture-guarded, not semantic refinement; no alias-preserving heap or end-to-end injection theorem | Connect the value domain to checker AST/state, prove source transfer correspondence and summary/fixpoint behaviour, then add alias-preserving heap paths and complete sink coverage |
| Proof infrastructure | No unfinished proofs/local axioms; explicit dependency and TCB accounting | Pinned Lean 4.19.0 build, unfinished-proof/local-axiom scan, pinned `lean4checker` replay and explicit `#print axioms` audit. Exact PR #163 head `0e9800397c45359e216ec08c656bb9bed86cd8ef` passed formal run [45508852082](https://github.com/DavidFernee/Capstan/actions/runs/45508852082); selected CCAM declarations report `propext` and `Quot.sound`. Nanoda runs in the separate allocator/GC job, not the CCAM job | Exact-head build and pinned checker replay passed; model-only proof scope | Retain these gates on every change; archive full axiom output, record checker/tool versions and the complete trusted computing base; do not attribute allocator/GC Nanoda checks to CCAM |

## Remainder semantics alignment

The normative `docs/architecture/CCAM.md` and the formal remainder model now agree that `MIN % -1` returns zero, while `MIN / -1` traps with `integer_overflow`. The earlier matrix note describing a specification conflict was stale and has been removed.

This alignment does not establish implementation conformance: the formal remainder model still needs complete equation, sign and range proofs, and a correspondence argument to the Capstan primitive and evaluator. Do not infer evaluator correctness merely from a theorem about the formal definition.

## Research basis and proof architecture

The programme follows the strongest relevant patterns from:

1. **Mechanised WebAssembly semantics and type soundness** (Watt; Watt et al., FM 2021): executable formal semantics, validator/type soundness, and explicit progress/preservation.
2. **CompCert** (Leroy): semantic-preservation proofs across compiler passes, with a theorem connecting generated code to source semantics.
3. **CakeML** (Kumar et al., POPL 2014; subsequent verified backend work): composition of parsing, typing, compilation, runtime and machine-code correctness.
4. **Lean4Lean** (Carneiro, TYPES 2025): independent checking and formal analysis of proof-checker infrastructure as a way to reduce dependence on one trusted implementation.

These works are methodological references, not claims that Capstan currently has equivalent coverage.

## Proof acceptance rules

1. No theorem name or comment may imply a stronger property than its quantified statement proves.
2. No invariant carried as a field of a structure may be reported as a newly established transition theorem unless the transition relation is actually used in the proof.
3. Every conditional theorem must list its premises and identify which validator/runtime theorem establishes them.
4. Every arithmetic operation needs value equations and complete exceptional-case characterisation, not only a result-range theorem.
5. Every instruction constructor must be covered by transition preservation and progress arguments; use exhaustive case analysis.
6. Calls and returns must be proved as transitions over the same machine state as ordinary instructions, not as an unrelated stack abstraction.
7. A validator soundness theorem must connect accepted raw input to the exact formal configuration consumed by the evaluator.
8. Source-to-CCAM, IR-pass, and CCAM-to-native simulations must compose. A collection of disconnected local lemmas is not an end-to-end compiler proof.
9. Axiom audits must include all exported theorems and critical definitions. Report dependencies by exact commit; do not infer soundness from the absence of `sorry` alone.
10. Do not merge this work into `main` without the owner's explicit instruction and review of the stacked dependencies.

## Next execution order

1. Resolve the CCAM specification dependency, especially remainder and machine outcome/limit semantics, against the language-semantics owner.
2. Retain a passing exact-head Lean build and pinned `lean4checker` replay on every change; archive the exact axiom audit and resolve any newly observed dependency.
3. Prove the complete arithmetic equations and exceptional-case partitions.
4. Formalise the raw CCAM syntax and validator, then prove validator soundness.
5. Replace the disconnected stack abstraction with a validated multi-function machine and integrated calls/returns.
6. Prove whole-machine preservation, progress-or-explicit-trap and determinism.
7. Prove the merged Capstan-native validator and evaluator refine the formal machine.
8. Connect source semantics, typed IR, optimisations and native code generation with compositional simulation theorems.
9. Expand the machine model to memory, effects, security and concurrency guarantees before making claims in those domains.

## 2026-11-27 repository integration audit

The repository-wide inventory and target architecture are recorded in [INTEGRATED-FORMAL-ASSURANCE-ARCHITECTURE.md](INTEGRATED-FORMAL-ASSURANCE-ARCHITECTURE.md). The review distinguishes the 37 Lean modules at the pinned mainline baseline into scalar/single-frame semantics, function/frame protocols, register bridges, heap/GC models, security-policy models and the separate allocator/GC package. These models must not be described as one integrated execution proof.

One proof-coverage defect was identified: `NativeMachineBridge.lean` existed but was not imported by either `CapstanVerification.lean` or `AxiomAudit.lean`. It was therefore not in the explicit CCAM umbrella build or selected theorem axiom report. The correction is proposed in `formal/assurance-integration-review`: import the module into both roots and add `#print axioms` entries for its constructor, PC and fuel-admission theorems. Exact-head formal CI is required before this correction is accepted.

The existing `MultiFunction.lean` and `MultiFrame.lean` files do provide typed call/return protocol lemmas; PRs #547 and #549 add separate abstract subtransitions. The gap is not absence of all call-related formalisation; it is absence of a single multi-function transition relation that combines instruction dispatch, function lookup, argument reads, frame push/pop, return commit, budgets, output and terminal observations.

The integrated-machine architecture and closure order are normative for future proof work. No implementation-refinement status is upgraded by this audit.
