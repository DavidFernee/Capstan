# Capstan formal verification strategy

**Status:** current strategy as of 30 November 2026, set by [Amendment 2 of the native compiler architecture RFC](NATIVE-COMPILER-ARCHITECTURE-RFC.md#22-amendment-2-the-proof-route-one-semantics-three-verification-roles). Sections 1 to 8 below are the original strategy of the Lean proof programme, kept as a record; where they conflict with section 0, section 0 governs.  
**Semantic authority:** docs/SPEC.md and docs/architecture/CCAM.md

## 0. Current strategy

**Goal.** The compiler is formally proved correct, to the standard of CompCert and CakeML, and the native backend becomes the default only once it is (RFC §22, D8).

**Proof of record: HOL in Capstan.** Proofs are checked by `lib/hol/kernel.cap`, an LCF-style kernel for higher-order logic written in Capstan, and re-derived by the independent checker `lib/hol/replay.cap`, which shares no code with it. A release theorem has no hypotheses and uses no axioms beyond the kernel's three standard ones. See [HOL-KERNEL.md](HOL-KERNEL.md).

**Proof route.** The verified compiler is defined as functions in the logic and proved there. Its production code is produced from those definitions by a proof-producing translator, as in CakeML, rather than by proving the hand-written emitter in `compiler/native.cap` after the fact. Until the translated emitter replaces it, a byte comparison over a corpus links `native.cap` to the proved model compiler ([E2E-SLICE.md](E2E-SLICE.md), step 7).

**Source of the theorems: frozen CCAM.** End-to-end theorems run from a frozen, versioned CCAM profile (v0.1 first, then v0.2-M) to x86-64 machine code, so new surface features enter by lowering and never reopen proved theorems. The lowering from Capstan source to CCAM is validated per program first, then proved.

**Three methods, three roles.**

| Method | Role |
|---|---|
| HOL in Capstan (`lib/hol/`) | Proof of record |
| Lean 4 (`formal/`, `verification/lean/`) | Independent restatement of the key theorem statements, from the normative documents, as a check on the specification |
| Executable models (`tools/ccam_eval.cap`, `verification/ccam_*`) | Test oracle, run against the compiled binaries |

All three model the same normative semantics. A disagreement between any two is a defect, resolved against the normative text.

**Further goals.** The kernel proved sound against a semantics of HOL, as the Candle project did for HOL Light; and the compiler bootstrapped inside the logic, as CakeML is, so that no unverified compiler produces the verified one.

**Gate before the proofs grow.** Every release theorem must replay within CI resources; at present, building `cap_sem.cap` with proof logging needs more than the 7 GB available.

**Where it stands.** See [STATUS.md](../STATUS.md).

## 1. Current evidence and claims

The mainline snapshot initially had no machine-checked proof development. The normative CCAM v0.1 specification and Capstan-native arithmetic/register substrate originate in draft PR #81. The formal branch is stacked on #81; for the corrected remainder and machine-outcome rules it follows the dependent correction proposed in draft PR #132. The proof model must not be integrated ahead of that normative dependency. The CCAM Capstan source and its tests are executable semantics and conformance evidence, not proofs. The compiler bootstrap fixpoint establishes byte-for-byte reproducibility of generated output between bootstrap stages; it does not prove that the compiler implements the language specification. Conventional tests, fuzzing, sanitizers, self-hosting and reproducible builds must not be labelled formal verification.

The current CCAM specification is intentionally narrow: signed 64-bit integers, booleans, typed local registers, checked arithmetic, branches, direct calls/returns, explicit traps, and deterministic step/depth limits. Its exclusions (heap/GC, taint, secrets, grants, IO, concurrency and cryptography) remain outside the model.

## 2. Proof environment decision (superseded by section 0)

**Initial choice: Lean 4**, with a pinned toolchain and a small project under verification/lean/. Reassess after the first evaluator and simulation theorem; do not add Mathlib until a concrete theorem needs it.

| Criterion | Lean 4 | Isabelle/HOL |
|---|---|---|
| Expressiveness | Dependent types and inductive relations support typed syntax, machine states and invariants; propositions can be executable definitions where appropriate | Classical higher-order logic with mature inductive definitions and strong automation; highly expressive for operational semantics |
| Maintainability | Functional definitions and theorem statements can live beside executable specifications; tactic scripts need review and stable interfaces | Structured Isar proofs are readable and mature; Sledgehammer and simplifier reduce routine proof effort |
| Executable specifications | Lean definitions execute in the kernel/runtime; extraction/code generation is available but creates a separate extraction trust question | Code generation to functional languages is mature; generated code still has a toolchain boundary |
| Compiler verification | Suitable for syntax, typing, semantics, simulation and verified transformations; ecosystem less compiler-proof-specialised than Isabelle's | Long record of compiler verification and semantic preservation work; mature libraries and AFP material |
| Workflow | Lean toolchain can be pinned and built in CI with lake; natural fit for a small self-contained repository project | Isabelle sessions can be pinned and built in CI, but distribution/session setup is heavier |
| Long-term cost | Smaller initial surface and good integration with functional implementation; proof engineering discipline required to avoid tactic brittleness | Strong automation and mature proof style, but more specialised contributor knowledge and heavier project infrastructure |

Lean is selected as the first implementation environment, not declared universally superior. Isabelle remains a credible alternative, especially if the programme grows into large compiler-correctness proofs and its existing libraries materially reduce work. A future change of assistant must preserve theorem statements and the semantic contract, not merely translate syntax.

The first model intentionally uses Lean's standard library only. This keeps the initial dependency and trusted surface small. Any later Mathlib dependency must be pinned and included in the assurance inventory.

## 3. Layered proof plan

1. **Core definitions:** syntax, values, register types, initialisation, functions, frames, instruction semantics, outcomes and resource limits. Definitions must trace to the normative CCAM version.
2. **Local invariants:** register typing, valid PC, frame well-formedness, call destination/return-type agreement, and bounded counters.
3. **Safety:** preservation for each transition; progress-or-explicit-trap for well-formed states; arithmetic range and division preconditions; branch target validity; call/return stack invariants.
4. **Compiler boundary:** a typed IR with a typing judgement and a simulation relation to CCAM. Prove each lowering pass preserves observable outcomes, including explicit traps.
5. **Optimisations:** establish pass-specific forward simulation (or an appropriately justified bisimulation); prove check elimination only under the pass's stated preconditions.
6. **Native code:** define a target subset and ABI, then prove instruction selection/lowering or use translation validation against the formal IR semantics. Keep assembler, linker and hardware assumptions explicit.
7. **Security extensions:** add heap and object invariants, taint/validator semantics, secret observations and wiping contract, capability provenance/revalidation, resource bounds, then concurrency and non-interference.

Do not model every surface feature before the small core is coherent. New instructions or value types require specification changes, conformance vectors, and corresponding proof obligations.

## 4. Initial mechanised results

The initial Lean model is in verification/lean/CapstanVerification/Core.lean. Its value typing constrains integers to the signed-64 range; checked addition, subtraction and multiplication use mathematical integer operations followed by the CCAM range check. Division uses an explicit truncation-toward-zero quotient, and remainder is defined from that quotient as a - q*b. Division by zero and division MIN/-1 are explicit traps. Remainder by zero traps, while remainder MIN/-1 returns zero, following the CCAM correction proposed in dependent draft PR #132.

Current theorem statements:
- minI64_in_range and maxI64_in_range: the signed-64 endpoints are accepted by the executable range predicate.
- below_minI64_out_of_range and above_maxI64_out_of_range: the immediately adjacent out-of-range values are rejected.
- write_preserves_well_typed: updating a register with a value matching its declared type preserves the register-file typing invariant.
- readValue_success_well_typed: a successful general register read returns a value matching the register's declared type.
- executeMove_preserves_well_typed: a successful typed move with a destination type check preserves the register-file invariant.
- readInt_success_in_range: a successful read from a statically integer register yields a signed-64 value.
- executeAdd_left_read_error_precedence: a failed lhs read determines the instruction trap before the rhs read outcome.
- executeBranch_target_is_declared: a successful typed branch selects exactly one of its two statically declared `Fin` targets, making out-of-range targets unrepresentable.
- executeAdd_preserves_well_typed: a successful, statically typed integer-add instruction (with dynamic initialisation/type checks and checked overflow) preserves the register-file invariant.
- executeLt_preserves_well_typed and executeEq_preserves_well_typed: successful integer less-than and equality instructions write correctly typed booleans and preserve all other register typings.
- executeNot_preserves_well_typed: successful boolean negation preserves register-file typing.
- executeLt_left_read_error_precedence and executeEq_left_read_error_precedence: a failed left operand read determines the comparison trap before the right operand read.
- checkedAdd_sound, checkedSub_sound and checkedMul_sound: successful checked arithmetic returns a signed-64 result.
- checkedDiv_zero_traps and checkedRem_zero_traps: division/remainder by zero returns the explicit CCAM division trap.
- checkedDiv_min_neg_one_traps: signed-64 minimum divided by negative one returns the explicit overflow trap.
- checkedRem_min_neg_one_zero: signed-64 minimum remaindered by negative one returns zero, matching the corrected CCAM contract proposed in PR #132.

The core arithmetic, register and instruction fragment now contains 58 theorem declarations. The finite single-frame machine includes typed add, subtract, multiply, divide and remainder operations; generic checked binary-integer execution proves successful register-type preservation and left-read error precedence. Division and remainder wrap their mathematical results in the signed-64 checker, and successful-result range theorems are machine-checked. The budgeted machine wrapper consumes a step before executing an instruction, preserves the consumed budget on dynamic traps and halts, and traps with `instructionLimit` before execution when exhausted. Its proofs establish exact one-step consumption when budget is available, the budget upper bound, and register-type preservation. A separate non-empty bounded `CallStack` abstraction proves that pushes put the callee at the top, increment depth exactly once, preserve the configured maximum and trap before exceeding it. Nested-pop results prove caller restoration, exact depth reduction, preservation of the depth limit, and refusal to pop the entry frame. Control-flow lemmas characterize terminal instructions exactly as explicit control effects, establish the final program slot has such an effect, and prove the sequential PC advances by one before the final slot. The `RuntimeBridge` relates the Capstan-native list-of-register-records representation to the finite typed model; it proves integer and boolean read correspondence and that the relation implies the finite model's register-typing invariant. Its dynamic write abstraction proves list length preservation, the updated slot contains the replacement, and all other slots are unchanged, while preserving the declared-type check. An initialized runtime register's value projection is also proved. It does not yet prove the full representation relation is preserved by writes. The explicit target build, source scan and expanded axiom audit passed on proof commit `fa85a236cee6d4fb24cc85f30e950aa2a20cfab4` (Lean 4.19.0, formal-verification run `45353024276`). Of 58 theorem declarations, five have no axiom dependencies (four signed-64 boundary results and the PC-range theorem); the other 53 report `propext` only. The audit also checks 30 definitions: `machineStep`, `budgetedMachineStep`, `sequentialPC`, `initialCallStack`, `pushCallFrame`, `subIntOp`, `mulIntOp`, `divIntOp` and `remIntOp` depend on `propext` only; the other 21 have no axiom dependencies. No `Classical.choice`, `Quot.sound`, local axioms, `sorry` or `admit` dependencies were reported. This establishes only the listed results under their definitions and imports; it does not establish model-to-implementation correspondence beyond the stated register-read and list-write locality results or any unlisted property. It does not establish type preservation for arbitrary CCAM programs, progress, memory safety, call correctness, compiler correctness or native-code correctness. The arithmetic model uses mathematical integers and an explicit signed-64 predicate. `truncDiv` is defined using natural-number magnitudes and a sign correction, but its quotient/remainder laws and exact correspondence to the normative mathematical division/remainder equations are not yet proved. The signed-64 wrapper proves successful division/remainder results are in range; it does not yet prove that all valid signed-64 operand pairs (apart from specified trap cases) take the success branch rather than the defensive overflow branch. The runtime bridge does not yet prove the native constructor, mutable writes or dynamic index checks establish its representation relation. The link to Capstan's native integer representation and executable arithmetic remains to be proved and tested. The remainder model follows the correction proposed in dependent draft PR #132 (`MIN % -1` returns zero, while `MIN / -1` traps); PR #132 and its Capstan-native tests must be accepted into the CCAM foundation before PR #89 can merge.

## 5. Canonical CCAM and compiler proof architecture

The language-semantics workstream has decided that **CCAM is the canonical typed core IR and reference abstract machine**. The initial source compiler lowers the supported typed source subset directly into validated CCAM. Do not introduce a parallel primary instruction semantics.

The first compiler proof boundary is therefore:

- `SourceCore`: the normative, typed scalar/control-flow source subset.
- `ValidatedCCAM`: a finite immutable function table plus entry point, accepted by a total structural validator.
- `lowerSource : SourceCore → Except CompileError ValidatedCCAM`.
- A source evaluation relation and the CCAM small-step relation.
- A simulation/refinement theorem showing that lowering preserves returned values, explicit trap outcomes, evaluation order and observable effects.

The evaluator proof proceeds independently once a validated CCAM program is available: validator soundness; register and frame preservation; progress-or-explicit-trap; call/return invariants; deterministic resource accounting.

A later optimisation pipeline MAY introduce a typed SSA/CFG representation, but it is a derived representation rather than a second semantic authority. It must have a validator, a translation back to CCAM, a simulation/refinement argument, differential conformance tests, and pass-specific correctness theorems. Optimisations must preserve trap kind, trap-before-effect ordering, observable effects, and the approved resource-cost semantics. In particular, check elimination requires a proof that the removed trap is unreachable under the pass preconditions.

Worker 3 owns compiler/IR representation. I will not freeze additional IR constructors or duplicate CCAM semantics; theorem interfaces will follow the canonical contract in `docs/architecture/TYPED-IR.md` once that contract is integrated with the CCAM dependency branch.

**Integration dependency:** the formal model now uses the corrected `MIN % -1 == 0` semantics from dependent draft PR #132. The formal PR remains based on #81 for review isolation; PR #132 must be merged into #81 first, after its exact-head CI and semantic review, before #89 can be integrated. The Lean theorem proves the formal model's stated remainder branch, not equivalence to the Capstan implementation.

## 6. Trusted computing base and evidence labels

The proof assistant's kernel checks theorem terms, but the overall assurance claim also depends on the Lean executable/toolchain, imported axioms and definitions, project configuration, and the correspondence between the formal model and implementation.

| Component | Current status | Trust/evidence treatment |
|---|---|---|
| Lean kernel and pinned Lean distribution | External dependency | Trusted to check proof terms; pin and record version |
| Theorem and definition axiom dependencies | Printed by `AxiomAudit.lean` in run 45353024276 | Of 58 theorem declarations, five have no axiom dependencies; the other 53 depend on `propext` only. Thirty supporting definitions are audited: `machineStep`, `budgetedMachineStep`, `sequentialPC`, `initialCallStack`, `pushCallFrame`, `subIntOp`, `mulIntOp`, `divIntOp` and `remIntOp` depend on `propext` only; the other 21 have no axiom dependencies. No `Classical.choice`, `Quot.sound`, local axioms or unfinished proofs are reported. |
| CCAM normative specification | Human-authored specification | Review authority; model-to-spec correspondence is not yet proved |
| Lean CCAM model | Partial definitions | Inspect definitions; not a complete machine |
| Core, budgeted machine, call-stack, control-flow and runtime-register refinement | Machine-checked on Lean 4.19.0, run 45353024276, proof commit `fa85a236cee6d4fb24cc85f30e950aa2a20cfab4` | Explicit target build passed with `--wfail`; source scan passed; 58 theorem declarations and 30 supporting definitions audited |
| Capstan CCAM implementation | Executable Capstan source | Tests/conformance only; not proved equivalent to Lean |
| Existing bootstrap, generated C, C compiler/runtime | Current implementation dependencies | Outside the proof model and part of present TCB |
| Native backend, assembler, linker, OS, hardware | Future dependencies | Not yet modelled or verified |

No theorem in this programme should rely on sorry, admit, custom axioms, unchecked external proof or an unreviewed imported theorem. CI must build the Lean project from a clean checkout. A successful proof build establishes only the listed theorems under their definitions and imports.

## 7. Immediate coordination requirements

- Worker 1 (language architecture): confirm CCAM integer, trap, evaluation-order and control-flow semantics before the evaluator model is extended. Any ambiguity is a specification issue, not an invitation to silently choose a model.
- Worker 3 (compiler): provide the canonical CCAM compiler boundary and any proposed derived optimisation-IR representation; simulation theorems must map derived IR back to CCAM.
- This branch owns proof architecture and proof files. It does not change the normative CCAM or language specification without coordination.
- Keep this work separate from v0.6 runtime stabilisation. No direct changes to main.

## 8. Roadmap and exit criteria

| Stage | Evidence required |
|---|---|
| P0: environment | Complete on PR #89: pinned Lean 4.19.0, dependency-free Lake manifest, explicit theorem-target build, no-sorry/no-local-axiom scan and axiom audit |
| P1: core | Partial finite single-frame small-step semantics and typed-state preservation are machine-checked. Progress-or-explicit-trap for complete CCAM programs is not yet established. |
| P2: calls/control flow | Valid target and call graph invariants; return destination/type preservation; bounded stack |
| P3: compiler boundary | Source-to-validated-CCAM simulation; optional derived-IR-to-CCAM simulation |
| P4: optimisations | Pass-by-pass semantic preservation, including range-check elimination |
| P5: memory/security | Heap/GC invariants; taint and capability soundness; secret lifecycle/observation properties |
| P6: concurrency | Memory model, ownership/locking invariants, race freedom and explicitly scoped non-interference |
| P7: native | Target semantics, ABI model and code-generation correctness or translation validation |

A stage is complete only when the theorem source builds in CI, the theorem is stated precisely, assumptions are documented, and the implementation correspondence is separately evidenced. A proof assistant being installed is not a completed stage.
