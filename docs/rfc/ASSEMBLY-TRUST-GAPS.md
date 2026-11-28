# Machine-code trust: gaps in the assembly assurance argument

**Status:** proposed working-paper amendment to the v0.7 Working Standard. Documentation only. It records gaps; it does not claim that any of them is closed.
**Baseline:** `main` at `7b1eb4c` (29 November 2026).
**Scope:** the step from validated CCAM to the bytes the processor executes, under the C-free contract (`docs/C-FREE-BOOTSTRAP.md`) and RFC 0011–0013.

## 1. Why this note exists

The question was: with Capstan and the C-free compiler, can we guarantee the security of the generated assembly?

We reviewed every Markdown document on `main`. The repository already covers most of the argument:

| Layer | Already covered by |
|---|---|
| Per-compilation translation validation, fail-closed | native compiler requirement OPT09; CAP-COR-002; `docs/CAPSTAN-ONLY-FOUNDATION.md` |
| Verified compilation as a comparator (CompCert, CakeML) | DESIGN-MAP T9; `docs/research/ECE-RELATED-WORK-AND-NOVELTY-ASSESSMENT.md` |
| Proof-carrying code, certifying compilation, typed assembly | `ECE-RELATED-WORK-AND-NOVELTY-ASSESSMENT.md` sections 4–5 |
| Robust secure compilation, leakage preserved across passes | CAP-COR-003, CAP-CRY-003, CAP-ARI-003; `FORMALISATION-BRIDGE.md` |
| Speculative execution and speculative constant-time secrets | DESIGN-MAP K1.8 |
| Compiler tampering (Thompson) and diverse double-compiling | DESIGN-MAP section 6; BS09; CAP-BST-003 |
| Reproducible S0→S3 bootstrap | `docs/C-FREE-BOOTSTRAP.md` section 3 |
| Assembler, object writer and linker written in Capstan | CAP-BST-001 |
| Assembly boundary kept small and inventoried | `docs/C-FREE-BOOTSTRAP.md` section 5 |
| CPU, firmware and microcode models versioned | CAP-PLT-003 |

Four gaps remain. In each case the gap is in what the documents require, not in a test that fails. They are listed below with a proposed obligation and the evidence that would close it.

## 2. Gap A: no named machine semantics for the CCAM→native refinement

**What exists.** `FORMALISATION-BRIDGE.md` requires a simulation from CCAM to the native binary, covering memory, authority, traps and cost. CAP-COR-001 to CAP-COR-003 require target traces to refine source traces. The x86-64 encoder and its tests (`verification/ccam_research_native_x86_*.cap`, `verification/native_*.cap`) check its encodings against expectations written in this repository.

**What is missing.** No document names the semantics of the *target* side of that refinement. A refinement proof is only as good as its model of the processor. Hand-written expectations come from the same understanding of the instruction set as the encoder they check, so they cannot catch a shared misreading of the manual.

**Proposed obligation (CAP-ASM-001).** Each supported instruction-set architecture MUST name an authoritative, machine-readable semantics against which native refinement is stated and checked: for example Sail models (x86-64, RISC-V) or Arm's published Architecture Specification Language model (AArch64). Record the exact model version as a toolchain input. Until a proof against that model exists, the encoder MUST additionally be checked by differential testing against at least one decoder that does not share Capstan's source, such as Intel XED or a disassembler, for every instruction form the backend emits.

**Acceptance evidence.**
1. The model and its version are pinned and listed in the trusted-base inventory.
2. Differential decoding runs over every instruction form the backend can emit, including all register, immediate-width and addressing-mode combinations it uses, and agrees byte for byte.
3. A regression proves the check works: a deliberately wrong encoding is rejected by the independent decoder.

## 3. Gap B: the hand-written assembly boundary is reviewed, not proved

**What exists.** `C-FREE-BOOTSTRAP.md` section 5 allows "unavoidable assembly or OS-specific boundary" code if it is "small, documented, reviewed, and included in the trusted-base inventory." `docs/architecture/HELM-H0B-BAREMETAL-FEASIBILITY.md` requires the bare-metal kernel subset to "prove or explicitly scope the unproved assembly boundary." DESIGN-MAP T7 forbids an `unsafe` escape hatch in Capstan source.

**What is missing.** Outside Helm, no proof obligation covers this code. It includes process entry, system-call stubs, context switches, atomics, stack switching and collector root scanning. It is the one place where Capstan's guarantees are assumed rather than enforced. Under the project rule that no component is unsafe, it needs the strongest evidence in the system, not the weakest.

**Proposed obligation (CAP-ASM-002).** Every hand-written machine-code routine on a supported path MUST have:
- a written contract: preconditions, postconditions, registers and memory it may read or write, stack use, and the traps it may raise;
- a machine-checked proof that the routine meets that contract against the semantics named under CAP-ASM-001, or an explicit, reviewed exemption listed in the release scorecard with its residual risk;
- an entry in the trusted-base inventory giving its exact byte length and SHA-256, so the proved bytes and the shipped bytes are provably the same.

Prior art shows this is practical at this scale: AWS's s2n-bignum (HOL Light proofs of x86-64 and AArch64 code), Vale, and Islaris (Coq proofs against Sail and Arm models).

**Acceptance evidence.** An inventory listing every routine with its contract, proof artifact or exemption, and digest. A build that fails if a shipped routine's digest differs from the proved one.

## 4. Gap C: hardware memory safety is not a target or a backstop

**What exists.** `docs/assurance/MEMORY-SAFETY.md` mentions CHERI and Arm's Memory Tagging Extension (MTE) only as items the 2023 guidance names.

**What is missing.** Neither is a target or a defence-in-depth layer. Capability hardware enforces bounds and provenance in the processor itself, so a fault in the compiler, the runtime or the assembly boundary is still contained. That is exactly the residual risk Gaps A and B describe.

**Proposed obligation (CAP-ASM-003, research track, not a 1.0 gate).** Assess CHERI (Morello, CHERI-RISC-V) as a native target and MTE as a hardening mode on AArch64. The assessment should cover how CCAM references map to capabilities or tags, what the runtime and collector would need, and how much residual risk each removes. Record the decision and its reasons. Hardware enforcement is defence in depth, never a substitute for the language's own guarantees.

## 5. Gap D: physical fault attacks are outside every threat model

**What exists.** "Fault injection" appears throughout the repository, but always for *software* failures: allocation failure, short writes, interrupted calls and crash recovery. CAP-PLT-003 versions microcode and hardware models.

**What is missing.** No threat model says whether Rowhammer, voltage or clock glitching, laser fault injection or other induced bit flips are in scope. These attacks can break a correct program on correct hardware: a skipped bounds check or a flipped authority bit invalidates proofs that assume the machine executes faithfully.

**Proposed obligation (CAP-ASM-004).** `docs/assurance/THREAT-MODEL.md` MUST state explicitly whether physical fault attacks are in scope for each deployment profile. Where they are out of scope, say so as an assumption of every theorem. Where they are in scope (for example defence, smart-card or embedded profiles), specify countermeasures: redundant or duplicated security checks, control-flow integrity checks, and integrity protection on authority and capability data. Also state which platform protections are assumed, such as ECC memory or target row refresh.

## 6. Ownership and next steps

This note is the workstream's own document. It does not edit `docs/DESIGN-MAP.md`, `formal/`, `compiler/` or `verification/`, which other workstreams own (see `docs/rfc/README.md`). Integrating these obligations into those files, and adding them to `traceability.json`, is follow-up work to claim on coordination issue #25.

Gap A's differential-decoder check is the most concrete first step. It needs no proof tooling and would catch encoder errors today.
