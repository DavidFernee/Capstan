# Capstan Native Compiler Architecture RFC

**Status:** Proposed architecture baseline; subject to implementation and formal validation. Amendment 1 (§21) is proposed; Amendment 2 (§22, the proof route and verification roles) was approved in direction by the project owner on 30 November 2026.  
**Revision:** 1.0  
**Date:** 2026-11-27  
**Target:** C-free, self-hosting, optimising, resource-aware and independently auditable Capstan compiler  
**Authority:** Governs compiler-stage boundaries and dependencies. Does not silently amend the Capstan language specification or normative CCAM v0.1.

## 1. Decision and objective

Adopt a layered compiler architecture with explicit, versioned representations and independently checkable translation obligations:

```
Capstan source
  -> lexer / parser / resolver / checker
  -> checked source core (existing typed-core contract)
  -> CCAM (canonical typed core IR and abstract execution semantics)
  -> [optional] derived optimisation IR (e.g. typed SSA/CFG)
       -> validator + refinement back to CCAM
       -> validated CCAM
  -> target-specific native lowering
       -> optional implementation-only low-level/target IRs
       -> object writer / linker
  -> executable + assurance manifest
```

The generated-C compiler remains a temporary compatibility and differential-testing path. It is not part of the target production pipeline and must not become a dependency of the C-free compiler, runtime or generated programs.

The target is not a nominal 10/10 score. It is a compiler that meets measurable acceptance gates, reports every residual assumption and refuses to claim properties that have not been established.

## 2. Governing principles

1. **One source-language specification.** The language specification defines source semantics. No backend or IR invents alternative observable behaviour.
2. **One canonical abstract execution contract.** CCAM remains the machine-level semantic authority for supported execution profiles.
3. **Multiple representations, not multiple authorities.** Each IR has a defined purpose, validity predicate and translation relation.
4. **Fail closed.** Unsupported syntax, unknown effects, unbounded inputs, invalid certificates and unsupported target features are rejected or handled by a documented safe fallback.
5. **Preserve security distinctions.** Types, ownership, taint, secrecy, authority, effects, source provenance and resource obligations survive until their enforcement or proof point.
6. **Optimise only under a stated semantic relation.** Tests and differential execution are evidence, not substitutes for proof or validation.
7. **Keep proof claims scoped.** A theorem about a model is not a theorem about a concrete executable until implementation correspondence is established.
8. **Keep the trusted computing base explicit and small.** Producers may be complex; validators, loaders and certificate checkers should be independently reviewable.
9. **Version contracts.** Semantic changes require a new version/profile or compatibility decision, never an undocumented implementation extension.
10. **Measure quality.** Correctness, security, resource behaviour, compile time, runtime performance, code size, reproducibility and usability require reproducible tests.

## 3. Representation architecture

### 3.1 Frontend AST

The parser produces a syntax tree preserving source structure and exact source spans. AST nodes are not executable and are not a trusted typed representation.

The resolver assigns stable declaration identities. Names are never the sole identity after resolution. The frontend enforces bounded source size, import count/depth, token count, nesting, AST node count and diagnostic volume using a compilation-wide budget.

### 3.2 Checked source core and direct lowering

The initial C-free frontend contract is the checked source core defined by the language-semantics workstream and the existing typed-core proposal. The compiler must preserve stable binding identity, resolved types, explicit left-to-right sequencing, short-circuit behaviour, source spans, security classifications, effect/authority requirements and bounded compilation work.

Do not introduce a separate source-core instruction language or duplicate CCAM's value and operation semantics. The first vertical slice remains:

`source -> lexer/parser -> checker -> deterministic lowering -> complete CCAM validation -> CCAM evaluator`

The current mutable AST with optional type annotations is not automatically a trusted typed IR. The lowerer must consume only a successfully checked tree, independently enforce its accepted subset and fail closed on unsupported or inconsistent nodes. The compiler architecture workstream must coordinate any strengthening of the checked-source contract with the language-semantics owner.

### 3.3 CCAM — canonical typed core IR and abstract machine

CCAM is both the canonical typed core IR and the reference abstract execution machine for the initial C-free programme. It is the only semantic authority for the supported core. The compiler lowers the checked source subset directly into CCAM; the evaluator defines CCAM execution; native backends and derived optimisers must preserve CCAM outcomes.

- CCAM v0.1 remains frozen for its documented scalar profile, subject to the approved language-core semantic corrections. In particular, preserve the established remainder rule: remainder by zero traps, while `INT64_MIN % -1 == 0`; do not inherit host-language undefined behaviour.
- Experimental aggregate, memory, output and capability instructions are not v0.1 conformance.
- CCAM v0.2 (or separately versioned profiles) specifies typed references, object layouts, allocation, aggregate operations, strings/bytes, frame semantics, effects, traps and resource accounting before those features become normative.
- Strict decoding, duplicate-key rejection, exact integer parsing, closed schemas and whole-program validation are required before untrusted external CCAM documents are accepted.
- The internal multi-function side-table representation must have a specified, validated mapping to canonical call representation.
- Every extension defines validation, dynamic semantics, resource charges, failure atomicity, serialization and formal obligations.

The reference evaluator is an executable implementation of CCAM, not a replacement for its specification. Its concrete transition relation must be related to the Lean machine.

### 3.4 Derived optimisation IR (optional)

A typed SSA/CFG representation may be introduced only as a derived optimisation representation when a measured optimisation or analysis need justifies it. It is not a second semantic authority and is not required for the first native vertical slice.

The derived IR must:
- be constructed only from a fully validated CCAM program;
- define a closed schema, type/CFG verifier, dominance and use-def rules;
- represent traps, trap ordering, observable effects, memory dependencies and resource charges explicitly;
- retain source provenance and security metadata needed by later validation;
- provide a deterministic translation back to CCAM;
- validate the reconstructed CCAM before execution or native lowering;
- have a simulation/refinement argument to CCAM and differential conformance tests;
- give every optimisation pass a preservation contract.

The initial SSA choice (block arguments or phi nodes), memory/effect token design and resource-cost model remain deferred until a concrete prototype and proof interface are reviewed. Do not freeze additional constructors or semantics in parallel with CCAM.

No implicit undefined behaviour is introduced to simplify optimisation. Integer overflow, division by zero, invalid references, bounds violations and other language-defined failures retain their specified outcomes.

### 3.5 Native backend lowering forms (optional)

A backend may use one or more target-independent low-level representations internally, but these are implementation forms, not new semantic authorities or mandatory pipeline stages. The initial native prototype may lower validated CCAM directly to target instructions. If a reusable low-level IR is introduced, it must be explicitly versioned, bounded, validated, and connected to CCAM by a backend simulation or independently checkable translation relation. It may introduce:
- explicit machine-sized values and legalisation;
- virtual registers and register classes;
- explicit calling-convention-independent call/return operations;
- stack slots and frame objects;
- explicit loads/stores and alignment;
- safepoint/root-map operations;
- explicit trap and runtime-call ABI operations;
- target-neutral relocation and symbol intents;
- explicit resource-check operations where runtime enforcement remains necessary.

A low-level backend form does not contain unvalidated host pointers or assume a source reference is a native address. References remain opaque handles until a target/runtime lowering pass establishes their representation under the approved memory ABI.

### 3.6 Target-specific instruction representation

A target-specific instruction representation is optional and target-specific, versioned by architecture, ABI, object format and platform profile. It specifies:
- legal instruction encodings and operand constraints;
- register classes, reserved registers and calling convention;
- stack alignment and frame layout;
- register allocation and spill semantics;
- relocation kinds and range rules;
- section and segment permissions;
- symbol binding and visibility;
- unwind/trap metadata;
- stack maps and safepoint relocation;
- entry-point and runtime ABI;
- platform syscall/import boundary.

A target-specific instruction stream is valid only for its declared target profile. A target profile cannot be inferred from the build host.

## 4. Translation contracts

Every adjacent stage has a named translation and an acceptance relation.

| Translation | Required contract |
|---|---|
| Source/checker -> CCAM | Accepted-subset completeness, source semantic preservation, explicit sequencing and source-span mapping |
| CCAM -> derived optimisation IR | Validated conversion, CFG/SSA invariants and preservation of CCAM observables |
| Derived optimisation IR -> CCAM | Valid reconstruction, simulation/refinement, trap/effect/resource preservation |
| CCAM -> native target lowering (direct or through optional backend forms) | Machine-level simulation, value representation, memory and call semantics preserved |
| Optional backend form -> target-specific instruction stream | Instruction selection, register allocation, stack layout, relocations and ABI correctness, when such a form is used |
| Target-specific instruction stream -> object | Encoding validity, relocation correctness, section/permission correctness |
| object -> executable | Link/load integrity, symbol resolution, segment policy and manifest binding |

Each contract specifies:
1. source and target version/profile;
2. preconditions and accepted input subset;
3. observable behaviours being preserved;
4. permitted stuttering or administrative steps;
5. traps and error mapping;
6. resource accounting and permitted overhead;
7. security properties and authority boundaries;
8. failure behaviour;
9. proof or validation method;
10. residual assumptions and trusted components.

The top-level correctness argument is compositional. It is not acceptable to infer end-to-end correctness merely because each stage has unit tests.

## 5. Semantic preservation and observable behaviour

The observable semantics include, as applicable:
- returned values and program termination;
- output bytes and ordering;
- trap class, stable code and specified source location;
- externally visible state changes;
- capability acquisition, use and attenuation;
- information-flow policy outcomes;
- resource charges and quota failures;
- concurrency observations under the specified memory model.

The refinement relation states whether it is trace inclusion, forward simulation, backward simulation, bisimulation or a combination. It accounts for target stuttering and implementation steps without hiding observable effects.

The compiler must never convert a specified trap into wraparound, undefined behaviour, an arbitrary host exception or silent process termination.

For security properties such as noninterference, the programme uses relational proofs or other appropriate hyperproperty methods. A single-run trace theorem is insufficient to establish confidentiality. The assurance model distinguishes architectural functional correctness, language-level information-flow security, and microarchitectural/speculative leakage properties. A constant-time or speculative-noninterference profile requires an explicit attacker model, observable-event model and speculation assumptions. Register allocation, spills, instruction selection, scheduling and memory layout are included in that profile's proof/validation scope; source-level secret taint alone does not establish constant-time native execution.

## 6. Optimisation and translation validation

Optimisation is a first-class subsystem, not an informal collection of rewrites.

### 6.1 Initial optimisation order

1. Constant folding and exact constant evaluation.
2. Sparse conditional constant propagation.
3. Dead-code and unreachable-block elimination.
4. Copy propagation and canonicalisation.
5. Common-subexpression elimination with explicit memory/effect dependencies.
6. Range analysis and proof-backed bounds-check elimination.
7. Inlining under code-size and resource policies.
8. Loop-invariant code motion where effect and alias proofs permit.
9. Escape analysis and allocation/lifetime optimisation.
10. Tail-call and calling-convention transformations where semantics permit.
11. Instruction selection and register allocation.

The order is a dependency guide, not a requirement to implement every pass before useful native execution.

### 6.2 Validation policy

Every optimisation pass declares:
- stable pass identifier and version;
- input/output IR versions and canonical schemas;
- invariants it assumes and establishes;
- semantic relation and observable events;
- effect and memory model;
- proof/validator status and validator identity;
- targeted negative tests, adversarial corpus and pass-directed fuzzing strategy;
- deterministic resource limits and timeout policy.

The compiler emits a canonical compilation trace containing exact pre-pass and post-pass representations, pass identity/version, compiler build identity, target/profile and relevant analysis hints. The trace encoding has a bounded strict parser, canonical serialization and round-trip tests. A certificate is bound to the exact trace and final executable digest. Trace production/parsing is a small, explicit TCB boundary.

Where a pass is not formally verified, translation validation independently checks the individual result or the pass remains outside the assured profile. Validation failure rejects the transformed output. There is no permissive fallback that silently trusts the optimiser.

A translation validator is independently reviewable relative to the transformation producer wherever practical. It binds its result to canonical hashes of the exact input, output, semantic profile, validator version and policy.

Differential testing, fuzzing, mutation testing and compiler diversity supplement validation; none is mislabeled as proof.

## 7. Memory, references and garbage collection

Memory representation is a blocking architectural dependency and must be frozen before the production collector and aggregate native backend are completed.

### 7.1 Reference representation

The normative design uses opaque, non-forgeable-at-language-level references with:
- arena/heap identity;
- slot or object identity;
- generation or equivalent stale-reference detection;
- type/layout descriptor identity;
- bounds/extent where relevant;
- explicit nullability where supported.

A source-level reference is never assumed to equal a raw native pointer. Native handles are resolved through validated runtime tables or a formally specified target representation.

### 7.2 Memory domains

Keep distinct policies for:
- compiler-lifetime arena;
- ordinary managed heap;
- frame-scoped scratch regions;
- explicitly owned external resources;
- secret-bearing storage.

Each domain has allocation, lifetime, mutation, reclamation, zeroisation and quota rules. No domain silently inherits another domain's lifetime semantics.

### 7.3 Precise GC contract

The compiler/runtime contract specifies:
- object descriptors and pointer maps;
- frame layout and root slots;
- safepoint placement;
- live-reference computation;
- root publication and relocation;
- treatment of references in registers, spills and temporaries;
- collection during runtime helpers;
- frame unwind and trap cleanup;
- collector failure behaviour.

A proof obligation establishes that every live managed reference is discoverable at every collection point and that relocated references are used after a moving collection. If the initial collector is non-moving, document that choice and do not claim relocation correctness.

## 8. Resource semantics

Resource accounting is compositional and multidimensional. The initial abstract resource vector is:

[
R=(F,S,H,O,I,W)
]

where:
- F: execution fuel / abstract machine steps;
- S: stack and call-depth consumption;
- H: heap and temporary allocation;
- O: output volume;
- I: externally charged IO;
- W: compiler/validator work, including bounded parsing and analysis.

Every operation has a specified charge point and failure atomicity. Every function/module has a resource summary with one of:
- proved upper bound;
- statically derived conservative bound;
- runtime-enforced quota;
- unknown/unbounded, rejected in profiles requiring a bound.

Composition accounts for call multiplicity, recursion, loops, exceptional paths, allocations, output and host calls. A scalar instruction budget is not a substitute for memory, stack or IO limits.

The semantics distinguish resource exhaustion from semantic traps and OS-level failures. Accounting overhead itself is bounded and documented.

## 9. Effects, capabilities and information flow

The compiler preserves explicit authority and information-flow metadata across all IRs.

- Functions declare effects and required capabilities.
- Call sites satisfy callee authority requirements.
- Capabilities are explicit values/handles with defined attenuation, lifetime and revocation semantics where supported.
- No ambient filesystem, network, process, clock, randomness or device access is implicitly granted.
- External calls are explicit effectful operations with declared failure and resource behaviour.
- Taint/validation provenance is tracked by stable binding identity and typed access path, not variable spelling.
- Secret values have explicit permitted operations, storage rules and zeroisation obligations.
- Optimisations cannot remove checks, reorder effects or leak secrets unless the corresponding proof justifies it.

The native ABI does not erase capability identity or allow a forged integer/pointer to acquire authority.

## 10. Native object and toolchain architecture

The initial supported target remains Linux x86-64, System V AMD64, with other targets added as independent profiles.

The production toolchain progressively owns:
1. target instruction selection and encoding;
2. object-file section/symbol writer;
3. relocation application and validation;
4. deterministic linker;
5. executable layout and permission policy;
6. loader/manifest validation;
7. runtime entry and syscall adapter.

GNU assembler/linker may remain development tools during transition, but their use is declared. The final C-free claim distinguishes:
- C-free generated program;
- C-free compiler implementation;
- Capstan-native object/link pipeline;
- fully self-hosted bootstrap;
- independent bootstrap assurance.

No one milestone implies the others.

The native backend has a documented ABI for integer widths, booleans, aggregates, arguments, results, stack alignment, traps, runtime calls, root maps and external capabilities. Current register-only argument limitations are prototype constraints, not the final ABI.

### 10.1 Terminal-result and trap transport

The process ABI is not the CCAM result ABI. In particular, Linux process exit status exposes only the low eight bits and cannot represent arbitrary signed-64 return values. It must never be used as the general transport for `Halt(Int64)`.

The native result contract must distinguish:
- `Halt(Int64(value))` with the exact signed-64 value;
- `HaltVoid`;
- CCAM traps, preserving stable trap code, function identity, program counter, explicit-trap detail and instruction-step count;
- platform/transport failures, kept separate from CCAM traps;
- compile-time validation failures, which produce no executable result record.

The initial Linux profile should evaluate the existing bounded fd-3 result-record proposal in `research/native-bootstrap/NATIVE-RESULT-ABI.md`. If adopted, the launcher must supply a fresh bounded result sink as an explicit capability; the executable must not discover a path or silently fall back to stdout, stderr or exit status. The record parser must reject absent, partial, overlong, malformed, duplicate or inconsistent records. The producer must use a fixed-size buffer and bounded write/retry behaviour. The concrete wire format, code assignments and maximum size require a current review and a normative versioned decision before implementation.

The process exit code reports transport/process status only. A launcher must not infer a CCAM return or trap from an exit status, signal, timeout or partial record.

## 11. Formal assurance architecture

> **Amended (§22, D1 and D4):** the proof of record is the HOL kernel written in Capstan, `lib/hol/kernel.cap`, with independent replay. Lean restates the key theorem statements independently, and the executable models serve as the test oracle. The rest of this section stands, read with that change.

Use Lean 4 as the primary machine-checked proof environment, with an explicitly reviewed kernel and no unexamined axioms, unsafe declarations or trusted external oracles in release theorems.

The proof programme is layered. It should be complemented by an incremental certifier that checks individual compiler runs, rather than waiting for every production compiler pass to be proved before providing any machine-checkable assurance. The certifier consumes the canonical compilation trace and checks each pass against a formal translation relation; the soundness of each relation is separately proved. A failed, unknown, timed-out or over-budget check rejects certification.

The layered proof obligations are:
|---|---|
| Source core | Type soundness and source semantic properties |
| Checked source core | Source typing and accepted-subset preservation obligations |
| CCAM | Machine progress/determinism and safety for declared profiles |
| Derived optimisation IR (if present) | CFG/SSA invariants, effect/memory consistency and refinement back to CCAM |
| Concrete evaluator | Simulation/refinement to Lean CCAM |
| Memory | Reference validity, descriptor safety, lifecycle and root completeness |
| Optimisations | Pass correctness or independent translation validation |
| Native backend forms (if present) | Machine lowering and ABI simulation |
| Object/link | Encoding, relocation, image-policy validation |
| Runtime/host | Capability, resource and memory-boundary correctness |
| Certificate | Exact binding to source, semantics, target, policy and executable |

Every theorem states exact scope, assumptions and model correspondence. CI rejects theorem changes that introduce new axioms, sorry, unsafe trust or weakened hypotheses without explicit review and documented exception.

The executable implementation and Lean model share a canonical conformance corpus. The corpus includes positive, negative, boundary, mutation, adversarial and resource-exhaustion cases.

## 12. Evidence-carrying executable format

The eventual executable package binds:
- source manifest and source digests;
- compiler build identity and dependency closure;
- language and IR versions;
- CCAM profile and semantic version;
- target triple, ABI and object format;
- optimisation passes and validation records;
- capability/effect manifest;
- resource contract and residual runtime quotas;
- proof/certificate identifiers and checker version;
- executable and relevant section hashes;
- build provenance and reproducibility metadata.

The independent checker validates canonical encodings, hashes, policy and certificates. A signature authenticates a claim's origin; it does not prove semantic correctness. The manifest never implies stronger guarantees than the checked evidence establishes.

## 13. Bootstrap and trust separation

> **Amended (§22, D7):** the verified profile's bootstrap target is the compiler bootstrapped inside the logic. The S0–S3 plan below remains the bootstrap of the unverified native path.

Retain the S0-S3 bootstrap plan, with mandatory distinctions:

- S0 is an independently reviewed bootstrap seed, never a production dependency.
- S1 is the first native Capstan compiler for a declared subset.
- S2 compiles the same source and is compared against S1 under a canonical output relation.
- S3 and later stages establish reproducibility and self-hosting, not correctness by themselves.
- A diverse bootstrap path and independent clean-room build provide additional assurance.
- Production builds succeed with S0, Python, generated C and the C toolchain unavailable.
- Build manifests pin toolchain, dependencies, environment, options and inputs.
- Bootstrap trust assumptions remain disclosed; no fully verified bootstrap claim until the corresponding proof exists.

## 14. Concurrency and portability

The first assured compiler profile may be single-threaded. The architecture reserves explicit semantics for future concurrency:
- memory model and atomics;
- data-race policy;
- thread creation/join and cancellation;
- capability transfer;
- GC coordination;
- deterministic resource accounting;
- trap and unwind behaviour.

Do not claim thread safety merely because data structures are currently used by one thread.

Targets are independent assurance profiles. Linux x86-64 is the first target. AArch64, macOS and Windows require separate ABI, object, loader, syscall and runtime contracts plus their own conformance suites. Portability is not established by sharing a target-neutral IR.

## 15. Performance and engineering quality gates

A 10/10 verdict requires measured evidence, not adjectives.

The benchmark programme reports:
- compile-time throughput and peak memory;
- incremental build performance;
- executable size;
- runtime throughput and latency;
- allocation/GC throughput and pause behaviour;
- optimisation compile-time overhead;
- validation/certificate size and checking time;
- deterministic reproducibility;
- performance against clearly identified baselines;
- regressions with confidence intervals and reproducible workloads.

No performance claim is accepted without hardware, OS, compiler revision, flags, workload, warmup, repetitions and raw results. Security-critical optimisations do not bypass assurance gates for speed.

## 16. Release profiles and claim discipline

Define explicit profiles:
- **Experimental:** may include prototypes; no broad safety claim.
- **Conforming CCAM:** conforms to a named normative CCAM profile.
- **Assured scalar native:** exact scalar subset with validated native semantics and disclosed platform assumptions.
- **Assured managed native:** memory/aggregate profile with proven or independently checked runtime obligations.
- **C-free production:** no C compiler, generated C, C runtime or Python in the production compiler/program path as specifically defined.
- **Self-hosted:** compiler builds itself from Capstan source under a pinned bootstrap contract.
- **Certified:** exact executable has independently checked evidence for the named policy/profile.

A release claims only the highest profile whose gates it actually passes. Profiles are cumulative only where dependencies are satisfied.

## 17. Immediate implementation sequence

### A0 — Architecture freeze
- Review and merge this RFC.
- Add it to the design map and research register.
- Publish IR schemas and invariants.
- Inventory existing modules against the new boundaries.
- Mark incompatible prototypes experimental rather than deleting useful work.

### A1 — Semantic and memory contracts
- Reconcile normative CCAM v0.1 with Lean single-frame profile.
- Specify CCAM v0.2 aggregate/reference semantics.
- Specify canonical call encoding and strict decoder.
- Freeze handle/object/frame/root-map representation.
- Define resource vector and charge points.

### A2 — Executable foundations
- Strengthen the checked-source/lowering contract without introducing a competing semantic IR.
- Integrate aggregate semantics with the multi-frame evaluator only under a separately versioned normative CCAM profile.
- Establish one conformance corpus across evaluator, Lean and native prototype.
- Prototype a derived SSA/CFG optimiser only where justified; validate round-tripping to CCAM before adoption.

### A3 — Native foundations
- Freeze native ABI and trap ABI.
- Complete aggregate and memory lowering.
- Add validators for any selected low-level or target-specific backend representation; retain direct CCAM-to-native lowering if it is simpler and easier to assure.
- Implement object writer and relocation model.
- Add differential and adversarial native execution tests.

### A4 — Optimisation and assurance
- Add first validated optimisation passes.
- Prove or independently validate source-to-CCAM preservation for the accepted subset.
- Prove evaluator-to-Lean refinement.
- If a derived optimisation IR is adopted, prove or validate its refinement back to CCAM.
- Prove or validate CCAM-to-native simulation.
- Add certificate binding and independent checking.

### A5 — Bootstrap and release
- Compile actual compiler source through the native path.
- Demonstrate production builds with bootstrap-only dependencies absent.
- Complete diverse reproducible bootstrap.
- Publish benchmark, security and assurance reports.
- Release only under a profile whose acceptance evidence is complete.

## 18. Acceptance gates for the final 10/10 verdict

A final 10/10 verdict requires all of the following, with no unresolved critical issue:

1. **Language correctness:** normative source semantics and type-safety results are explicit and implementation-linked.
2. **IR integrity:** every representation has a closed schema, validator, invariants and versioned translation contract.
3. **CCAM conformance:** the concrete evaluator conforms to the normative declared profile; no undocumented semantic extensions.
4. **End-to-end correctness:** compositional proof or independently checked validation connects source to exact native executable.
5. **Memory safety:** references, bounds, object layouts, lifetimes, frames and GC roots are correctly enforced and evidenced.
6. **Security preservation:** authority, taint, secrets and effects survive compilation; residual host assumptions are explicit.
7. **Resource safety:** fuel, stack, heap, output, IO and compiler work are bounded or explicitly rejected as unknown under the selected profile.
8. **Optimisation integrity:** assured transformations are proved or independently validated; adversarial fuzzing and regression suites pass.
9. **Native toolchain integrity:** target ABI, exact full-width terminal-result/trap transport, encoding, relocations, object writer, linker, loader and runtime satisfy their contracts.
10. **Bootstrap integrity:** C-free self-hosting and independent reproducible bootstrap are demonstrated, with seed trust disclosed.
11. **Performance:** representative workloads meet published, reproducible performance and resource budgets against stated baselines.
12. **Portability and usability:** supported targets have independent conformance evidence; diagnostics, tooling and documentation are production quality.
13. **Supply-chain assurance:** exact source, build inputs, artefact, evidence and policy are cryptographically bound and independently verifiable.
14. **Governance:** every guarantee has an owner, status, tests, proof obligations, known limitations and a change-control policy.

A missing critical gate means the verdict is not 10/10. A design document alone cannot satisfy an implementation gate.

## 19. Explicit non-goals and safeguards

- Do not replace CCAM with an unreviewed second machine.
- Do not make SSA syntax normative language semantics.
- Do not introduce undefined behaviour to enable optimisation.
- Do not assume native pointers are safe references.
- Do not treat a passing test suite as a proof.
- Do not treat self-hosting or reproducibility as correctness.
- Do not treat signatures or provenance as semantic certificates.
- Do not make every research prototype a production dependency.
- Do not claim universal security, zero vulnerabilities or superiority to every language.
- Do not weaken assurance gates to accelerate PR merges.

## 20. Decision record

**Accepted architectural direction:** checked source core lowers directly to CCAM, the canonical typed core IR and abstract machine. Any SSA/CFG optimiser is derived, optional and must validate/refine back to CCAM. Native low-level representations are backend implementation forms with explicit simulation obligations.

**Accepted assurance direction:** compositional semantic preservation, translation validation for unverified transformations, independently checked evidence and explicit TCB.

**Accepted initial target:** Linux x86-64 freestanding native profile, with platform-specific assurance gates.

**Deferred decisions:** exact SSA encoding; moving versus non-moving initial collector; object format and linker staging; proof-certificate encoding; concurrency memory model; additional target ABIs. Each deferred decision is resolved before its dependent production feature is declared complete.

**Change policy:** any change to representation semantics, observable behaviour, memory/reference model, ABI or assurance profile requires an RFC amendment, migration plan, compatibility analysis and updated proof/test obligations.

## 21. Amendment 1: managed CCAM, independent label checking, per-program evidence

**Status:** proposed by the native-path lead, 29 November 2026; **approved by the project owner on 13 December 2026** ([DECISIONS-2026-12-13](DECISIONS-2026-12-13.md), decision 1). The migration plan of §21.3 is carried out before any native optimisation.

### 21.1 Changes

1. **CCAM v0.2-M, the managed profile** (`CCAM-V02-MANAGED.md`), becomes the normative target of source lowering for the whole language: records, fixed-length arrays, immutable byte strings, optionals, variant groups, effects through capabilities, and a heap whose collection is unobservable, bounded by a must-succeed/may-trap envelope (§7 of the profile). It resolves the open decisions in `C-FREE-COMPILER-FEATURE-CLOSURE.md` §9. The process arena of #458 is a conforming implementation of it, not a competing model. Root completeness, wiping of reclaimed secrets and the heap envelope become explicit native obligations, refining §7.3.
2. **Security labels are checked again in CCAM.** Byte strings carry a label (`trusted`, `tainted`, `secret`, `html`, `log`, `csv`, `sql`, `shell`), and the CCAM validator enforces the source rules on taint, secrets and sinks on the program actually lowered, with code independent of the source checker. This makes §9's "authority, taint, secrets and effects survive compilation" a validation property, not only a preservation argument (gate 6 of §18).
3. **Machine-code trust gaps** recorded in `docs/rfc/ASSEMBLY-TRUST-GAPS.md` (#679: CAP-ASM-001 to 004) become obligations of §10: an independent decoder check of the instruction encoder until an ISA-semantics proof exists, contracts and digests for hand-written machine-code routines, and an explicit statement of physical fault attacks in the threat model.
4. **Per-program evidence is the release gate for the Certified profile.** Each executable carries a certificate checked by a small, separately written checker (§12): even with an unproved compiler, a compilation the checker accepts is validated for that program.

### 21.2 Compatibility

CCAM v0.1 is unchanged and is a strict subset of v0.2-M (obligation M-SUB-01). The bounded scratch-region proposal remains a separate profile. The existing aggregate machine and heap prototypes (`verification/ccam_aggregate_*`, `ccam_heap.cap`) are inputs to the v0.2-M evaluator. The direct native backend (`compiler/native.cap`) remains the production native path, recorded as an experimental deviation in `docs/assurance/NATIVE-BACKEND-ASSURANCE.md` §2, until it lowers from validated v0.2-M.

### 21.3 Migration plan

1. v0.2-M validator and evaluator in Capstan, with conformance vectors, including the label checks.
2. Source lowering for the whole language; acceptance is the compiler itself running in the evaluator with output identical to the C and native builds.
3. `compiler/native.cap` retargeted to lower from validated v0.2-M, keeping its encoder, ELF writer, runtime and collector; per-program differential checks against the evaluator; the native fixpoint preserved.
4. Encoder checked against an independent decoder (CAP-ASM-001).
5. Lean model of v0.2-M and the obligations of its §12, then per-program certificates.

### 21.4 Obligations added

M-TYPE-01, M-PROG-01, M-LABEL-01, M-SECRET-01, M-GC-01, M-ENV-01, M-DET-01 and M-SUB-01 (profile §12), and the native obligations of profile §11.

## 22. Amendment 2: the proof route, one semantics, three verification roles

**Status:** approved in direction by the project owner on 30 November 2026; takes effect when the pull request that adds it is merged. It builds on Amendment 1 (§21), which is still proposed: where this amendment depends on CCAM v0.2-M, that dependency waits for Amendment 1's approval.

### 22.1 Context

The project owner has already decided that the compiler is to be formally proved correct, to the standard of CompCert and CakeML; that the compiler itself is proved, with the proofs done in Capstan by the HOL kernel `lib/hol/kernel.cap` ("option A", 29 November); and that the compiler is proved correct before the native backend becomes the default, with no shortcuts in the proofs (30 November). On `main` at the date of this amendment, the kernel, its libraries, a formal semantics of a first Capstan subset (`lib/hol/cap_sem.cap`) and theorems 4 and 5 of [E2E-SLICE.md](E2E-SLICE.md) (the model compiler is correct for every expression and every well-formed statement) are proved.

Five problems needed a decision before the proofs grow further:

1. **Two compilers.** The model compiler `COMPILE_E`/`COMPILE_S` is defined in the logic and proved; the emitter in `compiler/native.cap` is written by hand. Only a test (E2E-SLICE step 7) connects them, and a proof about `native.cap` as written would need a formal semantics of all of the Capstan it uses.
2. **A moving source language.** The slice is stated against a subset of Capstan's surface syntax, while the language is still gaining features (it has no generics or concurrency yet; both are on the roadmap). Each new feature would reopen the semantics and the theorems built on it.
3. **Three formal efforts with different subjects.** Lean models (`formal/`, `verification/lean/`), executable CCAM models (`verification/ccam_*`, `tools/ccam_eval.cap`) and the HOL work each model something different, so none checks the others. §11 still names Lean as the primary proof environment.
4. **Proof infrastructure.** With proof logging on, building `cap_sem.cap` needs more than the 7 GB available, so its theorems are not replayed by the independent checker. A whole-compiler proof will be orders of magnitude larger.
5. **Residual trust.** The kernel is trusted on inspection, and the bootstrap passes through unverified compilers.

### 22.2 Decisions

**D1. The proof of record is in Capstan HOL.** This replaces the first sentence of §11. A release theorem is one proved through `lib/hol/kernel.cap` and re-derived by the independent checker `lib/hol/replay.cap`, with no hypotheses and no axioms beyond the kernel's three standard ones. CI rejects a release theorem that fails replay, gains a hypothesis or weakens its statement without a recorded review.

**D2. The verified compiler is defined in the logic, and its production code is derived from that definition.** The verified passes (first CCAM to x86-64 machine code, including instruction encoding) are written as HOL function definitions and proved there. Their Capstan implementation is produced from those definitions by a proof-producing translator, as CakeML does: for each definition, the translator writes Capstan source in a declared *translation subset* together with a theorem that the code, under the formal semantics of that subset, computes the function. Consequently:

- the formal semantics needed is that of the translation subset (a small, mostly functional part of Capstan), not of everything `native.cap` is written in;
- the hand-written emitter in `compiler/native.cap` stays the production native path until the translated emitter replaces it, and is not proved after the fact;
- until then, the byte comparison of E2E-SLICE step 7 (the bytes `native.cap` emits against the encoding of the model compiler's output, over a corpus) runs in CI as the link between the two. A disagreement is a defect in one of them.

**D3. Proofs are stated from a frozen core language: CCAM.** The end-to-end theorem runs from validated CCAM to x86-64 machine code: CCAM v0.1 (scalar) first, then CCAM v0.2-M once Amendment 1 is approved. The lowering from Capstan source to CCAM is covered separately, first by the per-program validation of §21.1 item 4, then by proof. A CCAM profile is frozen once proofs are stated against it; changing it means a new profile version (§2, principle 9). New surface features (generics, concurrency and later ones) enter by lowering to existing or new versioned CCAM profiles, and never reopen theorems proved about existing profiles.

The current `cap_sem` subset is the slice's scaffolding. Before the slice extends to function calls, either its source semantics is re-based on CCAM v0.1's, or a proved correspondence between `cap_sem` and CCAM v0.1 is added. The native-path lead chooses which.

**D4. Three verification methods, each with its own role.** All three model the same normative semantics (`CCAM.md`, and `CCAM-V02-MANAGED.md` when approved), written down once.

| Method | Role | Scope | What it catches |
|---|---|---|---|
| HOL in Capstan (`lib/hol/`) | Proof of record | Everything claimed as proved | Invalid proofs; with replay, a bug in the kernel |
| Lean 4 (`formal/`, `verification/lean/`) | Independent restatement of the specification | Definitions and statements of the key theorems (the semantics of each CCAM profile, each compiler stage's correctness statement, the security theorems), written from the normative documents, not translated from the HOL files; proofs welcome but not required | A specification that does not say what was meant, which no checker of proofs can detect |
| Executable models (`tools/ccam_eval.cap`, `verification/ccam_*`) | Test oracle | At least what the proofs cover; may run ahead of them | A wrong definition, cheaply, by running it on many programs and comparing with the compiled binaries |

Rules: the key theorems are listed in one manifest, kept by the proof work; a disagreement between any two methods is recorded as a defect and resolved against the normative text, and when the text itself is wrong it is corrected by a versioned amendment. CI runs the oracle differential tests (`tests/native/ccam_fuzz.py` already does so for the scalar subset) and compares the Lean and HOL statements of the key theorems. Existing Lean theorems outside the key list are kept as reference and not extended.

**D5. Proof infrastructure is a gate.** The formal proof scope does not extend beyond theorem 6 until every release theorem replays within CI resources. Step 7's corpus-based translation validation may run before this gate; it does not extend the universal proof scope or satisfy the replay requirement. The measures are those listed in E2E-SLICE.md: share identical subterms in the records, let a theory drop the records of intermediate theorems once their consumers exist, and replay library by library with already-checked theorems as boundaries. Proof automation (rewriting, arithmetic, simplification) is engineering work in its own right, with build time and memory per theorem recorded in CI.

**D6. The kernel is proved sound.** As the Candle project did for HOL Light, `lib/hol/kernel.cap` (or its translated form, D2) is proved sound against a formal semantics of higher-order logic, in the logic itself. Until then the kernel is trusted on inspection, with independent replay (D1) as the mitigation.

**D7. The compiler is bootstrapped inside the logic.** As CakeML does, the verified compiler is applied, inside the logic, to its own translated definition, giving a theorem about the machine code of the verified compiler itself, so that no unverified compiler is needed to produce it. This is the bootstrap target of the verified profile; §13's S0–S3 plan remains the bootstrap of the unverified native path.

**D8. When the native backend becomes the default.** Only when all of these hold: the end-to-end theorem (D3) covers every CCAM profile that the compiler itself and the conformance corpus use; the lowering from source to CCAM for that language is proved; the production native emitter is the translated verified one (D2); and every release theorem replays (D1, D5). Until then, the generated-C path stays the default.

**D9. One current status page.** `docs/STATUS.md` is the single current statement of where the programme stands. Dated reviews, gate records and assessments are historical records once superseded and say so at the top. Documents that name Lean as the primary proof environment point to this amendment.

### 22.3 Compatibility

§§1–10 and §12 are unchanged. In §11, the first sentence is superseded by D1; the layered obligations and the incremental certifier stand, with "Lean model" read as the HOL model of record except where D4 gives Lean its role. §13 gains D7. In Amendment 1, item 5 of §21.3 ("Lean model of v0.2-M") reads as the HOL model of v0.2-M, with Lean restating its key statements. Work in progress on theorem 6 is unaffected; D3 applies before calls are added.

### 22.4 Sequence

1. Theorem 6 (the function), then E2E-SLICE step 7's byte comparison in CI.
2. D5: every release theorem replays within CI resources.
3. D3: the slice re-based on CCAM v0.1, or its correspondence proved.
4. D4: the key-theorem manifest; Lean restatements of CCAM v0.1's semantics and the slice's theorems; the CI statement comparison.
5. D2: a proof-producing translator for a first translation subset; the scalar emitter regenerated from the model compiler, shown byte-identical to `native.cap`'s output on the corpus, then substituted for it.
6. Calls, CCAM v0.2-M, memory and the collector, with Amendment 1.
7. D6 and D7.
8. D8: the switch of default.

### 22.5 Obligations added

| Id | Obligation |
|---|---|
| P-REC-01 | Every release theorem is proved by the kernel and replayed by the independent checker in CI, with no hypotheses and no further axioms (D1) |
| P-GEN-01 | The production native emitter is produced by proof-producing translation from the verified definitions; until then, the step-7 byte comparison runs in CI (D2) |
| P-CORE-01 | End-to-end theorems are stated from a frozen, versioned CCAM profile (D3) |
| P-SPEC-01 | The key theorems are listed in a manifest and restated independently in Lean, with the statements compared in CI (D4) |
| P-ORACLE-01 | The executable models run as a differential oracle against the compiler over at least the proved scope (D4) |
| P-INFRA-01 | Replay fits CI resources; build time and memory per theorem are recorded (D5) |
| P-KERNEL-01 | The kernel's soundness is proved against a formal semantics of HOL (D6) |
| P-BOOT-01 | The verified compiler is bootstrapped inside the logic (D7) |
| P-DEFAULT-01 | The default backend changes only under D8 |

### 22.6 Deferred decisions

The exact translation subset and the translator's design; whether `cap_sem` is re-based or related by proof (D3); the format of the key-theorem manifest and of the statement comparison (D4); and whether Lean restatements also carry proofs.

### 22.7 Assurance traceability and engineering acceptance

**Status:** approved by the project owner on 1 December 2026, as a clarification of D1–D9.

This clarification implements the existing security programme within D1–D9, rather than creating a competing specification or claim inventory. It does not promote existing test or model evidence to production proof.

**CWE traceability.** Reuse [the CWE catalogue](../CWE-CATALOGUE.md), [the prevention specification](../assurance/CWE-PREVENTION-SPEC.md), and the existing CAP-CWE-001/002 obligations in [the working standard](../rfc/Capstan-Working-Standard-v0.7.md). For each applicable catalogue entry, map the versioned weakness predicate to the normative property, relevant CCAM profile, adversary and environment assumptions, enforcement boundary, HOL theorem identifier and statement, Lean restatement (where key), implementation refinement chain, exact artifact/revision, replay result, positive and adversarial tests, and residual trust dependencies. Maintain this as an extension or cross-reference of existing claim records and the D4 theorem manifest, not a second CWE catalogue.

A formal exclusion claim quantifies over admitted programs and permitted executions under the stated profile and threat model, ruling out the named prohibited event. Static rejection, dynamic prevention, detection, containment, unavailable features, gaps, and out-of-scope risks remain distinct. An unavailable feature is not evidence about a future implementation. Catalogue coverage and passing examples are not universal exclusion proofs. A theorem about CCAM alone cannot establish exclusion in a production binary without the corresponding source, compiler, runtime and platform refinement evidence. Counterexamples or changed dependencies invalidate affected claims transitively. Unknown vulnerabilities and application-policy mistakes remain possible.

**Verified optimisation.** Apply the existing [typed IR contract](TYPED-IR.md) to every transformation on the verified path: prove semantic preservation or use a sound independently checked translation validator, with explicit preconditions and composition into the end-to-end theorem. Preserve observable results, defined traps and failure precedence, authority, security labels, permitted effects and normative resource accounting; distinguish logical resource charges from physical execution cost. Check removal or elision requires a proof that the check cannot fail in the admitted scope. Unsupported transformations remain outside the verified profile. Measure execution time, peak memory, code size and compilation time against pinned C-backed, native and verified baselines with published workloads, toolchain flags, hardware and variance. Report regressions and improvements separately from correctness; benchmark success is not a proof. Prioritise measured bottlenecks without compromising D8.

**Trust accounting.** Extend the maintained [threat model](../assurance/THREAT-MODEL.md) and existing assurance boundary records with a versioned, claim-linked inventory for each execution profile. Record component or assumption, exact version or artifact digest, affected claims, current evidence level, independent checker dependencies, owner, mitigation and exit criteria. Include foundational axioms, kernel and replay implementation, translator, lowering, encoder, linker/loader, runtime and GC, bootstrap and delivery chain, OS/ABI and hardware. Distinguish trusted components from verified components and explicit environmental assumptions. Removing a dependency from the trusted base requires reviewed evidence; a reproducible fixpoint alone does not defeat trusting trust. Retain historical evidence and invalidate dependent claims when trust assumptions or artifacts change.

**Replay scalability.** D5 remains a hard gate for expanding formal proof scope. Establish an exact-revision baseline of peak RSS, wall time, proof artifact size, proof steps and replay outcomes per library/theorem, with recorded runner capacity and enforced budgets. Prioritise shared term representations, safe lifetime management of intermediate records, and dependency-ordered replay. Library boundaries may reuse only independently checked statements bound to their exact definitions, axioms and proof identities; never silently introduce a new trusted axiom. Check malformed, truncated, stale and substituted certificates and enforce fail-closed resource limits. A release theorem is not accepted until independent replay succeeds within the declared CI budget; neither a skipped replay nor a larger runner alone demonstrates scalable proof infrastructure.

**Independent security statements.** D4 requires independently written Lean restatements of key security properties. Prioritise independent Lean proofs of high-impact invariants where feasible, especially when they can challenge the HOL specification or assumptions. This does not replace HOL as proof of record. Any disagreement is investigated against the normative specification; textual similarity alone is insufficient evidence of semantic equivalence.

| Clarification obligation | Acceptance evidence |
|---|---|
| P-CWE-01 | Existing CWE claim records link to the D4 manifest, scoped weakness predicates, exact implementation refinement and D1 replay; gaps remain explicit. |
| P-OPT-01 | Each verified optimisation has a compositional correctness argument or sound certificate checker, negative controls, and reproducible performance evidence. |
| P-TCB-01 | Existing threat/assurance records identify claim-linked residual assumptions and invalidate stale evidence; removals have reviewed justification. |
| P-INFRA-02 | Per-library/theorem resource baseline, bounded replay, checked dependency reuse and adversarial certificate tests; D5 is not waived. |
| P-SPEC-02 | Key security statements independently restated; priority independent Lean proof targets identified, with scope and disagreements recorded. |

Sequence: complete step 7 as test evidence; close D5 before enlarging the formal slice; establish the frozen CCAM correspondence and theorem manifest; attach the existing CWE and trust records to that manifest; prove the translated scalar emitter and its transformations, then extend by versioned profile. Benchmarking, trust inventory maintenance and counterexample testing can proceed in parallel without claiming formal gate completion.
